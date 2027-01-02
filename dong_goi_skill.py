# -*- coding: utf-8 -*-
"""ĐÓNG GÓI bộ skill tài liệu bài tập: chép bộ máy của app vào skill công cụ rồi nén zip.

    python dong_goi_skill.py                 → skill/_xuat/: mỗi skill trong SKILL một file zip
    python dong_goi_skill.py --ra <thư mục>
    python dong_goi_skill.py --cap-nhat      thêm zip cập nhật design-system-thay-tai, lam-slide-va-tai-lieu
                                             (vá trên BẢN SAO của skill đang cài; không đụng bản đang cài)

Bộ máy trong zip (thư mục goi/) là bản CHÉP NGUYÊN TỪNG BYTE của tai_lieu/ và các file core/ mà nó cần —
không sửa tay bản chép; sửa trong app rồi chạy lại lệnh này. test_tai_lieu.py (phần F) đóng gói thử, so
từng byte và chạy bản đóng gói ở một thư mục KHÔNG có app.
"""
import argparse
import glob
import hashlib
import json
import os
import shutil
import sys
import zipfile
from datetime import date

APP = os.path.dirname(os.path.abspath(__file__))
NGUON = os.path.join(APP, 'skill')
SKILL = ('tai-lieu-bai-tap', 'tai-lieu-bai-tap-cong-cu', 'tong-hop-de-on', 'de-tuong-tu')
CONG_CU = 'tai-lieu-bai-tap-cong-cu'
# Phần của app mà gói tai_lieu và skill đề tương tự chạm tới (đo bằng danh sách mô-đun nạp khi chạy). Thiếu một file là
# phần G của test_tai_lieu.py hoặc test_skill_tuong_tu.py đỏ ngay.
CORE = ['config.py', 'core/__init__.py'] + [f'core/{m}.py' for m in (
    'ai_solver', 'azota_export', 'bai_sgk', 'bang_dung_sai', 'chu_viet', 'chuong_trinh', 'dap_so', 'dinh_huong', 'document_model', 'docx_walk', 'exporter', 'giai_san', 'hinh_giai', 'importer',
    'latex_normalize', 'model_chain', 'muc_do', 'page_gate', 'question_kind', 'shared_stem', 've_bo_tri', 've_do_thi', 've_vecto',
    'bieu_thuc', 'boi_canh', 'db', 'de_tuong_tu', 'dinh_tinh', 'hinh_khuon', 'ma_de', 'nhom_tuong_tu', 'rut_khuon', 'soat_loi_giai', 'tuong_tu')] + ['core/kho_dai_luong.json']


def tep_bo_may() -> list:
    ra = list(CORE)
    for goc, _, tep in os.walk(os.path.join(APP, 'tai_lieu')):
        if '__pycache__' in goc:
            continue
        ra += [os.path.relpath(os.path.join(goc, t), APP).replace(os.sep, '/') for t in tep
               if t.endswith(('.py', '.png'))]
    return sorted(ra)


def chep_goi(dich: str) -> dict:
    """Chép bộ máy vào <dich>/goi + ghi MANIFEST.json (băm từng file)."""
    sys.path.insert(0, APP)
    from tai_lieu import mau
    goi = os.path.join(dich, 'goi')
    bam = {}
    for t in tep_bo_may():
        nguon, ra = os.path.join(APP, *t.split('/')), os.path.join(goi, *t.split('/'))
        os.makedirs(os.path.dirname(ra), exist_ok=True)
        shutil.copyfile(nguon, ra)
        with open(nguon, 'rb') as f:
            bam[t] = hashlib.sha256(f.read()).hexdigest()
    mf = {'phien_ban': mau.PHIEN_BAN, 'ngay': date.today().strftime('%d/%m/%Y'), 'tep': bam}
    with open(os.path.join(goi, 'MANIFEST.json'), 'w', encoding='utf-8') as f:
        json.dump(mf, f, ensure_ascii=False, indent=1)
    return mf


def _nen(ra: str, ten: str) -> str:
    duong_zip = os.path.join(ra, ten + '.zip')
    with zipfile.ZipFile(duong_zip, 'w', zipfile.ZIP_DEFLATED) as z:
        for goc, _, tep in os.walk(os.path.join(ra, ten)):
            for t in sorted(tep):
                p = os.path.join(goc, t)
                z.write(p, os.path.relpath(p, ra).replace(os.sep, '/'))
    return duong_zip


def dong_goi(ra: str) -> dict:
    """→ {tên skill: đường dẫn zip}. Trong ra/ còn thư mục đã bung của từng skill."""
    kq = {}
    for ten in SKILL:
        dich = os.path.join(ra, ten)
        if os.path.isdir(dich):
            shutil.rmtree(dich)
        shutil.copytree(os.path.join(NGUON, ten), dich, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'goi'))
        if ten == CONG_CU:
            chep_goi(dich)
        kq[ten] = _nen(ra, ten)
    return kq


def dac_ta_mau() -> str:
    """Đặc tả mẫu cho design system, điền số đo thẳng từ mau.py (không chép tay con số nào)."""
    sys.path.insert(0, APP)
    from tai_lieu import mau
    ten = {'mcq': 'trắc nghiệm', 'tf': 'đúng–sai', 'short': 'trả lời ngắn', 'essay': 'tự luận', 'vi_du': 'ví dụ'}
    with open(os.path.join(NGUON, 'cap-nhat', 'design-system-tai-lieu-bai-tap.md'), encoding='utf-8') as f:
        khuon = f.read()
    return khuon.format(dam_logo=mau.LOGO_CHIM_DAM * 100,
                        so_dong=' · '.join(f'{ten[k]} {v}' for k, v in mau.SO_DONG_MAC_DINH.items()),
                        **{k: v for k, v in vars(mau).items() if k.isupper()})


# (skill, file, chữ cũ, chữ mới) — chữ cũ phải có đúng một lần, không thì dừng (skill đã đổi, phải xem lại tay)
VA = [
    ('design-system-thay-tai', 'SKILL.md',
     '| Cần mã màu, cỡ chữ, khoảng cách chính xác |',
     '| **Tài liệu bài tập, đề cương phát ở lớp** | `references/tai-lieu-bai-tap.md` — mẫu riêng; dựng bằng skill `tai-lieu-bai-tap` |\n'
     '| Cần mã màu, cỡ chữ, khoảng cách chính xác |'),
    ('design-system-thay-tai', 'SKILL.md',
     '- **Lề in (docx/pdf):** trên 2 cm, dưới 2 cm, trái 3 cm, phải 2 cm.',
     '- **Lề in (docx/pdf):** trên 2 cm, dưới 2 cm, trái 3 cm, phải 2 cm. Riêng tài liệu bài tập – đề cương: `references/tai-lieu-bai-tap.md`.'),
    ('lam-slide-va-tai-lieu', 'SKILL.md',
     '### 2. Phiếu học tập\n',
     '### 2. Phiếu học tập\n'
     '- **Tài liệu bài tập, đề cương, phiếu bài tập phát ở lớp:** chuyển sang skill `tai-lieu-bai-tap`.\n'),
]


def _skill_dang_cai(ten: str):
    ung = glob.glob(os.path.join(os.path.expanduser('~'), '.claude', 'plugins', 'synced', '*', ten, 'skills', ten))
    ung.append(os.path.join(os.path.expanduser('~'), '.claude', 'skills', ten))
    return next((d for d in ung if os.path.isfile(os.path.join(d, 'SKILL.md'))), None)


def cap_nhat_skill_cu(ra: str) -> dict:
    kq = {}
    for ten in dict.fromkeys(v[0] for v in VA):
        nguon = _skill_dang_cai(ten)
        if not nguon:
            print(f'  ! không thấy skill {ten} trên máy — bỏ qua')
            continue
        dich = os.path.join(ra, ten)
        if os.path.isdir(dich):
            shutil.rmtree(dich)
        shutil.copytree(nguon, dich, ignore=shutil.ignore_patterns('__pycache__'))
        for t, tep, cu, moi in VA:
            if t != ten:
                continue
            p = os.path.join(dich, tep)
            with open(p, encoding='utf-8', newline='') as f:
                s = f.read()
            if '\r\n' in s:
                cu, moi = cu.replace('\n', '\r\n'), moi.replace('\n', '\r\n')
            if s.count(cu) != 1:
                raise SystemExit(f'{ten}/{tep}: không thấy đúng một chỗ {cu[:50]!r} — skill đã đổi, xem lại bảng VA')
            with open(p, 'w', encoding='utf-8', newline='') as f:
                f.write(s.replace(cu, moi))
        if ten == 'design-system-thay-tai':
            with open(os.path.join(dich, 'references', 'tai-lieu-bai-tap.md'), 'w', encoding='utf-8', newline='\n') as f:
                f.write(dac_ta_mau())
        kq[ten] = _nen(ra, ten)
    return kq


def main(argv=None) -> int:
    if sys.stdout:
        sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Đóng gói bộ skill tài liệu bài tập')
    ap.add_argument('--ra', default=os.path.join(NGUON, '_xuat'))
    ap.add_argument('--cap-nhat', action='store_true')
    a = ap.parse_args(argv)
    ra = os.path.abspath(a.ra)
    os.makedirs(ra, exist_ok=True)
    kq = dong_goi(ra)
    if a.cap_nhat:
        kq.update(cap_nhat_skill_cu(ra))
    for ten, z in kq.items():
        print(f'{ten}: {z} ({os.path.getsize(z) / 1024:.0f} KB)')
    print(f'Bộ máy: {len(tep_bo_may())} file chép nguyên từ app.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
