# -*- coding: utf-8 -*-
"""Dùng từ dòng lệnh (đứng ở thư mục vatly-app):

    python -m tai_lieu mau [thư mục]                 dựng 3 file Word mẫu (bản gốc, Bản HS, Bản GV)
    python -m tai_lieu thu-vpt [thư mục]             dựng file NHỎ để Thầy chạy VPT / AIOMT
    python -m tai_lieu kiem "<file>.docx"            soi bản gốc sau VPT: kiểu đoạn / dấu trang còn không
    python -m tai_lieu tach "<file>.docx" [thư mục]  tách bản gốc (trước / sau VPT) → Bản HS + Bản GV
    python -m tai_lieu tu-word "<đề>.docx" [thư mục]  Word có sẵn (MathType / Equation) → bộ ba theo mẫu + PDF Bản HS
    python -m tai_lieu doi-form "<tài liệu>.docx" [thư mục] [1-28]   đổi form cả tài liệu, giữ nguyên nội dung + số dòng kẻ
    python -m tai_lieu soat "<gốc>" "<HS>" "<GV>"    soát bộ ba theo bất biến S1–S8
"""
import os
import sys

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main(argv):
    from tai_lieu import dung_bo_ba, dung_tai_lieu, tach_ban, kiem_ban_goc, in_kiem, soat_bo_ba
    from tai_lieu import mau_thu
    if not argv:
        print(__doc__)
        return 2
    lenh, a = argv[0], argv[1:]
    mac_dinh = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'exports')
    if lenh == 'mau':
        bc = dung_bo_ba(mau_thu.tai_lieu_mau(), a[0] if a else mac_dinh)
        for k in ('goc', 'hs', 'gv'):
            print(f'{k:4s} {bc[k]}')
        loi = soat_bo_ba(bc['goc'], bc['hs'], bc['gv'], bc['chi_tiet'])
        print('Bộ soát:', 'SẠCH' if not loi else '\n  '.join([''] + loi))
        return 1 if loi else 0
    if lenh == 'thu-vpt':
        ra = os.path.join(a[0] if a else mac_dinh, 'Thu VPT - tai lieu bai tap - Bản gốc.docx')
        bc = dung_tai_lieu(mau_thu.tai_lieu_thu_vpt(), ra)
        print(ra)
        print(f'Đoạn chỉ-HS: {bc["doan_chi_hs"]} · đoạn chỉ-GV: {bc["doan_chi_gv"]}')
        print('Thầy mở file này bằng Word, chạy VPT (hoặc AIOMT) như mọi khi, lưu lại, rồi chạy:')
        print('    python -m tai_lieu kiem "<file đã chạy VPT>.docx"')
        return 0
    if lenh == 'kiem' and a:
        k = kiem_ban_goc(a[0])
        print(in_kiem(k))
        return 0 if k['cach'] in ('kieu', 'dau_trang') else 1
    if lenh == 'tach' and a:
        kq = tach_ban(a[0], a[1] if len(a) > 1 else None)
        print(in_kiem(kq['kiem']))
        print('Bản HS:', kq['hs'], f'(bỏ {kq["hs_bc"]["da_xoa"]} đoạn)')
        print('Bản GV:', kq['gv'], f'(bỏ {kq["gv_bc"]["da_xoa"]} đoạn; tô đáp án {kq["gv_bc"]["to_dap_an"]})')
        loi = soat_bo_ba(a[0], kq['hs'], kq['gv'], cong_thuc=False)
        print('Bộ soát:', 'SẠCH' if not loi else '\n  '.join([''] + loi))
        return 1 if loi else 0
    if lenh == 'tu-word' and a:
        from tai_lieu import dung_tu_word
        bc = dung_tu_word(a[0], a[1] if len(a) > 1 else mac_dinh)
        for k in ('goc', 'hs', 'gv', 'pdf_hs'):
            print(f'{k:6s} {bc[k] or bc["pdf_loi"]}')
        print(f'{bc["so_cau"]} câu, {bc["cong_thuc"]} công thức, {bc["hinh"]} hình · Bộ soát:',
              'SẠCH' if not bc['loi'] else '\n  '.join([''] + bc['loi']))
        return 1 if bc['loi'] else 0
    if lenh == 'doi-form' and a:
        from tai_lieu import doi_form
        tr = tuple(int(x) for x in a[2].split('-')) if len(a) > 2 else None
        bc = doi_form(a[0], a[1] if len(a) > 1 else None, trang=tr)
        print(f'{bc["so_trang_goc"]} → {bc["so_trang"]} trang, {bc["so_dong_ke"]} dòng kẻ\n{bc["pdf"] or ""}\n{bc["docx"] or ""}')
        for x in bc['ghi_chu']:
            print('  ! ' + x)
        from tai_lieu.doc_san import dong_bao_cao
        print('\n'.join(dong_bao_cao(bc.get('doc_san'))))
        print('Bộ soát:', 'SẠCH' if not bc['loi'] else '\n  '.join([''] + bc['loi']))
        return 1 if bc['loi'] else 0
    if lenh == 'soat' and len(a) >= 3:
        loi = soat_bo_ba(a[0], a[1], a[2])
        print('SẠCH' if not loi else '\n'.join(loi))
        return 1 if loi else 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
