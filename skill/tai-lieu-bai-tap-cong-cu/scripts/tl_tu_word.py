# -*- coding: utf-8 -*-
"""Đề / tài liệu Word CÓ SẴN (công thức MathType hoặc Equation) → Bản gốc + Bản HS + Bản GV + PDF Bản HS.
Công thức và hình được chép NGUYÊN KHỐI, không vẽ lại, không qua LaTeX, không cần VPT. File nguồn chỉ đọc.

    python tl_tu_word.py "<đề>.docx" --xem                      chỉ đọc: bảng câu nhận được, chỗ cần Thầy xem
    python tl_tu_word.py "<đề>.docx" -o "<thư mục giao>"        dựng 3 file + PDF Bản HS, tự soát với file nguồn
        --tieu-de "Chủ đề 2. …"   --khoi 11                     (bỏ trống: lấy trong file)
        --bo-sung bo-sung.json                                  thêm đáp án / mức độ / số dòng / lời giải theo câu
        --muc-do-goc                                            Thầy XÁC NHẬN nhãn (NB)/(TH)… in sẵn là mức đã duyệt
        --so-dong essay=6,short=3    --dong 12=8,13=6           số dòng kẻ theo loại / theo thứ tự câu (cột stt)
        --danh-so theo_phan|lien_tuc|giu    --bo-nhan           đánh số câu; bỏ nhãn nguồn kiểu "(ID: 434940)"
        --khong-pdf    --chi-tiet                               không xuất PDF; in cả những gì đã bỏ của file nguồn

bo-sung.json: {"muc_do_da_duyet": true, "cau": [{"stt": 5, "dap_an": "B", "muc_do": "TH"},
               {"stt": 13, "dap_an": "ĐSĐS", "muc_do": {"a": "NB", "b": "TH"}, "so_dong": 4, "loi_giai": "…"}]}
Mã thoát 0 = SẠCH, 1 = có chỗ sai, 2 = gọi sai cách. Script này không chứa quy tắc nào — chỉ gọi bộ máy.
"""
import argparse
import json
import os
import sys

import tl_nap


def _cap(s: str, ten: str, la_so: bool) -> dict:
    ra = {}
    for x in filter(None, (s or '').split(',')):
        k, _, v = x.partition('=')
        k = k.strip()
        if not v.strip().isdigit() or k.isdigit() != la_so:
            raise SystemExit(f'{ten} sai: "{x}" (vd: {"12=8,13=6" if la_so else "essay=6,short=3"})')
        ra[int(k) if la_so else k] = int(v)
    return ra


def _in_bang(cau: list):
    for c in cau:
        them = ' '.join(x for x in ('LG' if c['loi_giai'] else '', f'{c["hinh"]} hình' if c['hinh'] else '',
                                    f'({c["muc_goc"]})' if c['muc_goc'] else '') if x)
        print(f'  {c["stt"]:>3}. {c["nhan"]:<9} {c["loai"]:<5} {c["dap_an"] or "—":<6} {them:<14} {c["de"][:80]}')


def _in_bo(bo: list, chi_tiet: bool):
    if not bo:
        return
    dem = {}
    for ly_do, chu in bo:
        dem.setdefault(ly_do, []).append(' '.join(str(chu).split()))
    print(f'ĐÃ BỎ của file nguồn ({len(bo)} dòng, có lí do):')
    for ly_do, ds in dem.items():
        print(f'  {len(ds):>3} × {ly_do}' + ('' if chi_tiet else f' — vd: {ds[0][:70]}'))
        if chi_tiet:
            for x in ds:
                print(f'        {x[:150]}')


def main(argv=None) -> int:
    tl_nap.utf8()
    ap = argparse.ArgumentParser(description='Word có sẵn (MathType / Equation) → tài liệu bài tập theo mẫu')
    ap.add_argument('file')
    ap.add_argument('-o', '--ra', default=None)
    ap.add_argument('--xem', action='store_true')
    ap.add_argument('--ten', default=None)
    ap.add_argument('--tieu-de', default=None)
    ap.add_argument('--khoi', type=int, default=None, choices=(10, 11, 12))
    ap.add_argument('--bo-sung', default=None)
    ap.add_argument('--muc-do-goc', action='store_true')
    ap.add_argument('--so-dong', default='')
    ap.add_argument('--dong', default='')
    ap.add_argument('--danh-so', default=None, choices=('theo_phan', 'lien_tuc', 'giu'))
    ap.add_argument('--bo-nhan', action='store_true')
    ap.add_argument('--khong-pdf', action='store_true')
    ap.add_argument('--chi-tiet', action='store_true')
    ap.add_argument('--bo-may', default=None, choices=('app', 'goi'))
    a = ap.parse_args(argv)
    nguon = os.path.abspath(a.file)
    theo_loai, theo_stt = _cap(a.so_dong, '--so-dong', False), _cap(a.dong, '--dong', True)
    print(tl_nap.dong_bo_may(tl_nap.nap(a.bo_may)))
    from tai_lieu import bang_cau, dung_tu_word, quet_file
    try:
        if a.xem:
            kq = quet_file(nguon)
            cau = bang_cau(kq)
            print(f'{len(cau)} câu · tiêu đề trong file: {kq.tieu_de or "(không có)"}')
            _in_bang(cau)
            _in_bo(kq.bo, a.chi_tiet)
            for x in kq.ghi_chu:
                print('  ! ' + x)
            if kq.lg_roi:
                print(f'  ! {len(kq.lg_roi)} dòng lời giải chưa ghép được vào câu nào (sẽ in ở cuối Bản GV)')
            return 0
        bs = {}
        if a.bo_sung:
            with open(a.bo_sung, encoding='utf-8-sig') as f:
                bs = json.load(f)
            bs = bs if isinstance(bs, dict) else {'cau': bs}
        if theo_stt:
            bs = {**bs, 'cau': list(bs.get('cau') or []) + [{'stt': k, 'so_dong': v} for k, v in theo_stt.items()]}
        kw = {k: v for k, v in (('so_dong', theo_loai), ('danh_so', a.danh_so)) if v}
        bc = dung_tu_word(nguon, os.path.abspath(a.ra) if a.ra else os.path.dirname(nguon), ten=a.ten, tieu_de=a.tieu_de,
                          khoi=a.khoi, muc_do_goc=a.muc_do_goc, bo_sung=bs, bo_nhan_nguon=a.bo_nhan,
                          pdf=not a.khong_pdf, **kw)
    except (ValueError, OSError) as e:
        print(f'[LỖI] {e}')
        return 1
    if a.chi_tiet:
        _in_bang(bc['cau'])
    print(f'{bc["so_cau"]} câu · {bc["cong_thuc"]} công thức · {bc["hinh"]} hình · khối {bc["khoi"] or "chưa rõ (thêm --khoi)"}')
    _in_bo(bc['bo'], a.chi_tiet)
    for x in bc['ghi_chu']:
        print('  ! ' + x)
    for ten, k in (('Bản gốc', 'goc'), ('Bản HS', 'hs'), ('Bản GV', 'gv')):
        print(f'  {ten}: {bc[k]}')
    if not a.khong_pdf:
        print(f'  PDF Bản HS: {bc["pdf_hs"]} ({bc["so_trang_hs"]} trang)' if bc['pdf_hs'] else f'  ! PDF: {bc["pdf_loi"]}')
        from tai_lieu.doc_san import dong_bao_cao
        for x in dong_bao_cao(bc.get('doc_san')):
            print('  ' + x)
    print('BỘ SOÁT: ' + ('SẠCH' if not bc['loi'] else f'{len(bc["loi"])} chỗ sai\n  ' + '\n  '.join(bc['loi'])))
    return 1 if bc['loi'] else 0


if __name__ == '__main__':
    sys.exit(main())
