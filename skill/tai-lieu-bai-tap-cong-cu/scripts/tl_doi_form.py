# -*- coding: utf-8 -*-
"""ĐỔI FORM một tài liệu Word có sẵn (chuyên đề, đề cương: lý thuyết + bảng + ví dụ + bài tập) sang mẫu "Lớp lý Thầy
Tài": đầu trang, chân trang, khẩu hiệu, logo chìm, màu của mẫu. NỘI DUNG, THỨ TỰ và SỐ DÒNG KẺ của từng câu giữ nguyên;
công thức MathType / Equation và hình chép nguyên khối. Ra PDF + Word, kèm báo cáo soát. File nguồn chỉ đọc.

    python tl_doi_form.py "<tài liệu>.docx" -o "<thư mục giao>" --trang 1-28 --khoi 11
        --tieu-de "BÀI 16. …"            chỉ dùng khi file không có tên bài
        --hinh "Minh họa 18=0.8"         ép tỉ lệ hình nổi của một câu (nhãn in trong báo cáo); nhiều câu cách nhau dấu ;
        --dong "PHẦN II Câu 2=4"         ép số dòng kẻ của một câu — CHỈ khi Thầy bảo đổi
        --gian 1.15                      giãn dòng chữ (mặc định 1.0 cho gọn trang; dòng kẻ luôn theo mẫu)
        --khong-word                     chỉ giao PDF
        --chi-tiet                       in số dòng kẻ từng câu và mọi thứ đã bỏ của file nguồn

Cần Microsoft Word trên máy: cắt đúng trang, đếm dòng kẻ trên bản in của file gốc, xuất PDF để soát hình. Không có
Word (claude.ai) thì chỉ làm được cả file, ra Word, và báo rõ phần chưa soát.
Mã thoát 0 = bộ soát sạch, 1 = có chỗ phải sửa, 2 = gọi sai cách. Script này không chứa quy tắc nào — chỉ gọi bộ máy.
"""
import argparse
import hashlib
import os
import sys
import tempfile

import tl_nap


def _cap(s: str, ten: str, kieu) -> dict:
    ra = {}
    for x in filter(None, (y.strip() for y in (s or '').split(';'))):
        k, _, v = x.rpartition('=')
        try:
            ra[k.strip()] = kieu(v.replace(',', '.'))
        except ValueError:
            raise SystemExit(f'{ten} sai: "{x}" (vd: "Minh họa 18=0.8")')
        if not k.strip():
            raise SystemExit(f'{ten} sai: "{x}" thiếu nhãn câu')
    return ra


def main(argv=None) -> int:
    tl_nap.utf8()
    ap = argparse.ArgumentParser(description='Đổi form tài liệu Word có sẵn sang mẫu Lớp lý Thầy Tài, giữ nguyên nội dung')
    ap.add_argument('file')
    ap.add_argument('-o', '--ra', default=None)
    ap.add_argument('--trang', default=None)
    ap.add_argument('--khoi', type=int, default=None, choices=(10, 11, 12))
    ap.add_argument('--tieu-de', default=None)
    ap.add_argument('--ten', default=None)
    ap.add_argument('--hinh', default='')
    ap.add_argument('--dong', default='')
    ap.add_argument('--gian', type=float, default=None)
    ap.add_argument('--khong-word', action='store_true')
    ap.add_argument('--chi-tiet', action='store_true')
    ap.add_argument('--bo-may', default=None, choices=('app', 'goi'))
    a = ap.parse_args(argv)
    trang = None
    if a.trang:
        try:
            dau, _, cuoi = a.trang.partition('-')
            trang = (int(dau), int(cuoi or dau))
            assert 1 <= trang[0] <= trang[1]
        except (ValueError, AssertionError):
            print(f'--trang sai: "{a.trang}" (vd: 1-28)')
            return 2
    hinh, dong = _cap(a.hinh, '--hinh', float), _cap(a.dong, '--dong', int)
    print(tl_nap.dong_bo_may(tl_nap.nap(a.bo_may)))
    from tai_lieu.doi_form import doi_form
    kw = {'gian': a.gian} if a.gian else {}
    try:
        bc = doi_form(os.path.abspath(a.file), os.path.abspath(a.ra) if a.ra else None, trang=trang, khoi=a.khoi,
                      tieu_de=a.tieu_de, ten=a.ten, hinh=hinh, dong=dong, luu_word=not a.khong_word, **kw)
    except (ValueError, OSError) as e:
        print(f'[LỖI] {e}')
        return 1
    print(f'{bc["so_trang_goc"] or "?"} trang gốc → {bc["so_trang"] or "?"} trang · {bc["so_dong_ke"]} dòng kẻ · '
          f'khối {bc["khoi"] or "chưa rõ (thêm --khoi)"}')
    trang_goc = [(n, k) for n, k, t in bc['cum_ke'] if t]
    if trang_goc:
        print(f'  {len(trang_goc)} chỗ file gốc CHỪA TRẮNG để làm bài đã đổi thành dòng kẻ: ' +
              ', '.join(f'{n or "(lý thuyết)"}: {k}' for n, k in trang_goc))
    if a.chi_tiet:
        print('Dòng kẻ từng câu: ' + ' · '.join(f'{n or "(lý thuyết)"}: {k}' for n, k, _ in bc['cum_ke']))
    dem = {}
    for ly_do, chu in bc['da_bo']:
        dem.setdefault(ly_do, []).append(chu)
    if dem:
        print(f'ĐÃ BỎ của file nguồn ({len(bc["da_bo"])} thứ, có lí do): ' + ' · '.join(f'{len(v)} × {k}' for k, v in dem.items()))
        if a.chi_tiet:
            for k, v in dem.items():
                for x in filter(None, v):
                    print(f'      {k}: {x[:120]}')
    for x in bc['ghi_chu']:
        print('  ! ' + x)
    for ten, k in (('PDF', 'pdf'), ('Word', 'docx')):
        if bc[k]:
            print(f'  {ten}: {bc[k]}')
    from tai_lieu.doc_san import dong_bao_cao
    for x in dong_bao_cao(bc.get('doc_san')):
        print('  ' + x)
    if bc['pdf']:
        from tai_lieu.xem_trang import ghep_anh
        anh = ghep_anh(bc['pdf'], bc['can_xem'], os.path.join(tempfile.gettempdir(), 'vatly_xem', hashlib.md5(bc['pdf'].encode()).hexdigest()[:10]))
        print('  Trang nên xem kĩ: ' + ('; '.join(f'{n} ({", ".join(ly)})' for n, ly in bc['can_xem']) or 'không có'))
        print('  Ảnh mọi trang: ' + anh['tong'] + ('\n  Ảnh các trang nên xem: ' + anh['can_xem'] if anh['can_xem'] else ''))
    print('BỘ SOÁT: ' + ('SẠCH' if not bc['loi'] else f'{len(bc["loi"])} chỗ phải sửa\n  ' + '\n  '.join(bc['loi'])))
    return 1 if bc['loi'] else 0


if __name__ == '__main__':
    sys.exit(main())
