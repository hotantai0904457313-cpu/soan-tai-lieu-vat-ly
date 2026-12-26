# -*- coding: utf-8 -*-
"""Phần dùng chung của skill đề tương tự: tìm bộ máy (qua skill tai-lieu-bai-tap-cong-cu), mở đề, và "đường gọi AI" bằng FILE.

Trong app, bộ máy gọi AI qua mạng. Ở đây Claude chính là AI: mỗi lần cần hỏi, script ghi một PHIẾU (hoi/<tên>.md, kèm hình nếu có) rồi dừng; Claude đọc phiếu,
ghi câu trả lời vào tra-loi/<tên>.json và chạy lại đúng lệnh cũ. Tên phiếu là băm của nội dung hỏi nên câu đã trả lời không bao giờ bị hỏi lại, và câu trả lời
cũ không bao giờ bị dùng nhầm cho một câu hỏi khác. File này không chứa quy tắc nào về khuôn, đáp án hay hình.
"""
import glob
import hashlib
import json
import os
import shutil
import sys

DAY = os.path.dirname(os.path.abspath(__file__))
TEN_VIEC = {'khuon': 'viet', 'soi': 'soi', 'kiem': 'giai', 'kiem2': 'giai'}


class ChuaTraLoi(BaseException):
    """Đã ghi phiếu hỏi, còn chờ câu trả lời. Không phải Exception: bộ máy không được coi là đường gọi AI bị hỏng."""


def utf8():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding='utf-8')
        except Exception:
            pass


def _cong_cu() -> str:
    """Thư mục scripts/ của skill tai-lieu-bai-tap-cong-cu: chỉ tay bằng TL_CONG_CU → cạnh skill này → bản trong app → bản đang cài, bản mới hơn trước."""
    nha, ten = os.path.expanduser('~'), os.path.join('tai-lieu-bai-tap-cong-cu', 'scripts')
    ung = [os.environ.get('TL_CONG_CU', ''), os.path.join(DAY, '..', '..', ten), os.path.join(nha, 'web soan tai lieu', 'vatly-app', 'skill', ten)]
    for goc in (os.path.join(nha, '.claude'), '/mnt/skills'):
        ung += sorted(glob.glob(os.path.join(goc, '**', ten), recursive=True), key=lambda d: -os.path.getmtime(d))
    d = next((d for d in ung if d and os.path.isfile(os.path.join(d, 'tl_nap.py'))), '')
    if not d:
        raise SystemExit('Không thấy skill tai-lieu-bai-tap-cong-cu (bộ máy nằm ở đó). Cài skill ấy, hoặc đặt biến TL_CONG_CU chỉ tới thư mục scripts của nó.')
    return os.path.abspath(d)


def nap(viec: str) -> dict:
    """Nạp bộ máy, trỏ mọi chỗ ghi file vào thư mục việc. → thông tin bộ máy của tl_nap."""
    sys.path.insert(0, _cong_cu())
    import tl_nap
    tt = tl_nap.nap()
    try:
        import core.de_tuong_tu  # noqa: F401
    except ImportError as e:
        raise SystemExit(f'Bộ máy ở {tt["thu_muc"]} chưa có phần đề tương tự ({e}): cập nhật skill tai-lieu-bai-tap-cong-cu, hoặc pip install thư viện còn thiếu.')
    os.makedirs(os.path.join(viec, 'images'), exist_ok=True)
    import config
    from core import db, exporter, hinh_giai, importer, muc_do  # noqa: F401
    config.DB_PATH = db.DB_PATH = os.path.join(viec, 'khuon.db')
    config.UPLOAD_DIR = viec
    for m in [m for t, m in sys.modules.items() if t.startswith('core.') and m]:
        for bien, dich in (('UPLOAD_DIR', viec), ('IMG_DIR', os.path.join(viec, 'images'))):
            if hasattr(m, bien):
                setattr(m, bien, dich)
    db.init_db()
    return tt


def mo_de(duong: str, viec: str):
    """Đề gốc → Document: JSON tài liệu của app, hoặc JSON của skill tai-lieu-bai-tap (tai-lieu.json, hình ở hinh/ cạnh nó)."""
    from core.document_model import Document
    try:
        with open(duong, encoding='utf-8-sig') as f:
            j = json.load(f)
    except json.JSONDecodeError as e:
        raise SystemExit(f'JSON hỏng: {duong}, dòng {e.lineno}, cột {e.colno}: {e.msg}. Hay gặp: LaTeX viết một dấu gạch chéo, trong JSON phải là hai')
    if 'sections' in j or 'document' in j:
        doc = Document.from_dict(j.get('document') or j)
    else:
        import tl_dung
        doc, loi, _ = tl_dung.json_thanh_tai_lieu(j, os.path.join(os.path.dirname(os.path.abspath(duong)), 'hinh'))
        if loi:
            raise SystemExit('Đề gốc còn lỗi:\n  ' + '\n  '.join(loi[:20]))
    for n, s in enumerate(doc.sections, 1):                      # mã câu cố định theo chỗ đứng: chạy lại vẫn là câu ấy
        for i, q in enumerate(s.questions, 1):
            q.id = f'{n}.{i}'
    for cu in ('hinh', 'images'):
        cu, dich = os.path.join(os.path.dirname(os.path.abspath(duong)), cu), os.path.join(viec, 'images')
        for t in os.listdir(cu) if os.path.isdir(cu) and os.path.abspath(cu) != os.path.abspath(dich) else []:
            if t.lower().endswith(('.png', '.jpg', '.jpeg')) and not os.path.exists(os.path.join(dich, t)):
                shutil.copyfile(os.path.join(cu, t), os.path.join(dich, t))
    return doc


class DuongFile:
    """Thay cho đường gọi AI của app: đọc câu trả lời trong tra-loi/, chưa có thì ghi phiếu ở hoi/."""

    def __init__(self, viec: str):
        self.viec, self.notices, self.cho = viec, [], []
        for t in ('hoi', 'tra-loi'):
            os.makedirs(os.path.join(viec, t), exist_ok=True)
        for t in glob.glob(os.path.join(viec, 'hoi', '*')):       # phiếu cũ: câu nào còn cần thì được ghi lại ngay sau đây
            os.remove(t)

    def used(self):
        return 'Claude'

    def call(self, p):
        loi_dan, chu, schema, _, viec, *anh = p
        anh = anh[0] if anh else []
        h = hashlib.sha1()
        for x in (loi_dan, chu, *(y for a in anh for y in a)):
            h.update(x if isinstance(x, bytes) else str(x).encode())
        ten = f'{TEN_VIEC[viec]}-{h.hexdigest()[:10]}'
        tra = os.path.join(self.viec, 'tra-loi', ten + '.json')
        if os.path.isfile(tra):
            with open(tra, encoding='utf-8-sig') as f:
                return f.read()
        dong = [f'# Phiếu {ten}', '', f'Ghi câu trả lời (chỉ một khối JSON) vào `tra-loi/{ten}.json`.', '', '## Lời dặn', '', loi_dan, '', '## Nội dung', '', chu, '']
        for i, (nhan, png) in enumerate(anh, 1):
            t = f'{ten}-{i}.png'
            with open(os.path.join(self.viec, 'hoi', t), 'wb') as f:
                f.write(png)
            dong.append(f'{nhan} xem file `hoi/{t}`')
        dong += ['', '## Khuôn JSON phải trả', '', '```json', json.dumps(schema, ensure_ascii=False), '```', '']
        with open(os.path.join(self.viec, 'hoi', ten + '.md'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(dong))
        if ten not in self.cho:
            self.cho.append(ten)
        raise ChuaTraLoi(ten)
