# -*- coding: utf-8 -*-
"""Sửa bộ máy đổi form (tai_lieu/doi_form.py) xong thì chạy file này: dựng lại các tài liệu Thầy đã nhận rồi so với bản đã giao.

    python so_form_da_duyet.py                  tài liệu nào giống, tài liệu nào khác và khác ở trang nào
    python so_form_da_duyet.py --ghi "<tên>"    lấy bản đang dựng làm mốc mới — CHỈ khi Thầy đã nhận bản đó

Danh sách: data/form_da_duyet/danh_sach.json, mỗi tài liệu một mục
    "Moment lớp 10": {"nguon": "C:/…/x.docx", "chinh": "data/doi_form_rieng/x.py" hoặc null, "tham_so": {"trang": [173, 188], "khoi": 10, …}}
Nằm trong data/ nên không lên kho (đường dẫn và tài liệu của Thầy). Cần Microsoft Word; khoảng 20 giây mỗi tài liệu, chạy ba cái một lúc.

Vì sao có: 29/12/2026 một chỗ sửa cho tài liệu mới làm trang 1 của Chủ đề 19 đã duyệt hở trắng, mà mọi bộ kiểm tra khác đều đạt.
Mã thoát 0 = giống hết, 1 = có tài liệu ra khác.
"""
import argparse
import hashlib
import json
import os
import re
import runpy
import shutil
import sys
import tempfile
import zipfile
from concurrent.futures import ProcessPoolExecutor

APP = os.path.dirname(os.path.abspath(__file__))
KHO = os.path.join(APP, 'data', 'form_da_duyet')
DS = os.path.join(KHO, 'danh_sach.json')


def _bam(b: bytes) -> str:
    return hashlib.md5(b).hexdigest()


def _doc(p) -> bytes:
    with open(p, 'rb') as f:
        return f.read()


def _pdf_moc(ten: str) -> str:
    return os.path.join(KHO, re.sub(r'[^\w\- ]', '', ten) + '.pdf')


def dung(ten: str, m: dict, thu_muc: str) -> dict:
    """Dựng lại một tài liệu → {'bam', 'pdf', 'so_trang', 'so_dong_ke', 'loi'} hoặc {'bo_qua': lí do}."""
    sys.path.insert(0, APP)
    if not os.path.isfile(m['nguon']):
        return {'bo_qua': 'không thấy file nguồn'}
    if m.get('bam_nguon') and _bam(_doc(m['nguon'])) != m['bam_nguon']:
        return {'bo_qua': 'Thầy đã sửa file nguồn sau khi giao, không so được'}
    from tai_lieu.doi_form import doi_form
    kw = dict(m['tham_so'])
    if m.get('chinh'):
        kw['sua'] = runpy.run_path(os.path.join(APP, m['chinh']))['sua']
    nguon = os.path.join(thu_muc, 'nguon.docx')             # Word không mở được đường dẫn có dấu tổ hợp
    shutil.copyfile(m['nguon'], nguon)
    bc = doi_form(nguon, thu_muc, ten='x', **kw)
    with zipfile.ZipFile(bc['docx']) as z:
        bam = _bam(z.read('word/document.xml'))
    return {'bam': bam, 'pdf': bc['pdf'], 'so_trang': bc['so_trang'], 'so_dong_ke': bc['so_dong_ke'], 'loi': bc['loi']}


def trang_khac(a: str, b: str) -> list:
    import fitz
    with fitz.open(a) as x, fitz.open(b) as y:
        anh = lambda d, i: d[i].get_pixmap(dpi=60).samples if i < len(d) else None
        return [i + 1 for i in range(max(len(x), len(y))) if anh(x, i) != anh(y, i)]


def main() -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('--ghi', action='append', default=[])
    a = ap.parse_args()
    if not os.path.isfile(DS):
        print('Chưa có danh sách:', DS)
        return 0
    with open(DS, encoding='utf-8') as f:
        ds = json.load(f)
    la = [t for t in a.ghi if t not in ds]
    if la:
        print('Không có trong danh sách:', ', '.join(la), '· đang có:', ', '.join(ds))
        return 1
    khac, tmp = 0, tempfile.mkdtemp(prefix='vatly_so_form_')
    try:
        viec = {}
        with ProcessPoolExecutor(max_workers=3) as nhom:
            for n, t in enumerate(a.ghi or ds):
                os.makedirs(os.path.join(tmp, str(n)))
                viec[t] = nhom.submit(dung, t, ds[t], os.path.join(tmp, str(n)))
        for t, v in viec.items():
            try:
                r = v.result()
            except Exception as e:                          # một tài liệu hỏng không che kết quả các tài liệu khác
                r = {'loi': [repr(e)], 'bam': '', 'pdf': None, 'so_trang': None, 'so_dong_ke': None}
            if 'bo_qua' in r:
                print(f'BỎ QUA  {t}: {r["bo_qua"]}')
            elif t in a.ghi and r['pdf'] and not r['loi']:
                shutil.copyfile(r['pdf'], _pdf_moc(t))
                ds[t].update(bam=r['bam'], bam_nguon=_bam(_doc(ds[t]['nguon'])), so_trang=r['so_trang'], so_dong_ke=r['so_dong_ke'])
                print(f'ĐÃ GHI  {t}: {r["so_trang"]} trang, {r["so_dong_ke"]} dòng kẻ')
            elif r['bam'] == ds[t].get('bam') and not r['loi']:
                print(f'GIỐNG   {t}: {r["so_trang"]} trang, {r["so_dong_ke"]} dòng kẻ')
            else:
                khac += 1
                o = trang_khac(_pdf_moc(t), r['pdf']) if r['pdf'] and os.path.isfile(_pdf_moc(t)) else []
                print(f'KHÁC    {t}: trước {ds[t].get("so_trang")} trang / {ds[t].get("so_dong_ke")} dòng kẻ, nay {r["so_trang"]} / {r["so_dong_ke"]}'
                      + (f' · trang khác: {o}' if o else ' · nhìn thì giống, chỉ khác bên trong file') + (f' · BỘ SOÁT: {r["loi"]}' if r['loi'] else ''))
        if a.ghi:
            with open(DS, 'w', encoding='utf-8') as f:
                json.dump(ds, f, ensure_ascii=False, indent=1)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 1 if khac else 0


if __name__ == '__main__':
    sys.exit(main())
