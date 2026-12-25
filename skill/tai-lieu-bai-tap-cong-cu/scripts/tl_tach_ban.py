# -*- coding: utf-8 -*-
"""Bản gốc 2-trong-1 (trước hoặc SAU khi Thầy chạy VPT / AIOMT) → Bản HS + Bản GV; đổi số dòng kẻ.

    python tl_tach_ban.py "<… - Bản gốc ….docx>" [-o "<thư mục>"]     soi file rồi tách, tự soát
    python tl_tach_ban.py "<file>.docx" --kiem                        chỉ soi, không tách
    python tl_tach_ban.py "<file>.docx" --ds                          liệt kê câu + số dòng đang có
    python tl_tach_ban.py "<file>.docx" --dong 12=8,13=6              câu thứ 12 → 8 dòng, câu thứ 13 → 6 dòng
    python tl_tach_ban.py "<file>.docx" --dong essay=8,mcq=0          theo loại: mcq tf short essay vi_du

Với --dong: ghi ra file MỚI "<tên> (đổi dòng).docx", không ghi đè; là bản gốc thì tách lại luôn từ file mới.
Không đụng tới công thức: chỉ thêm / bớt / xoá nguyên đoạn.
"""
import argparse
import os
import sys

import tl_nap


def _doc_dong(s: str) -> tuple:
    stt, loai = {}, {}
    for x in filter(None, s.split(',')):
        k, _, v = x.partition('=')
        k = k.strip()
        if not v.strip().isdigit():
            raise SystemExit(f'--dong sai: "{x}" (vd: 12=8,13=6 hoặc essay=8,mcq=0)')
        (stt if k.isdigit() else loai)[int(k) if k.isdigit() else k] = int(v)
    return stt, loai


def _tach(goc, thu_muc) -> int:
    from tai_lieu import in_kiem, soat_bo_ba, tach_ban
    kq = tach_ban(goc, thu_muc)
    print(in_kiem(kq['kiem']))
    print(f'  Bản HS: {kq["hs"]}  (bỏ {kq["hs_bc"]["da_xoa"]} đoạn)')
    print(f'  Bản GV: {kq["gv"]}  (bỏ {kq["gv_bc"]["da_xoa"]} đoạn)')
    vp = soat_bo_ba(goc, kq['hs'], kq['gv'], cong_thuc=False)
    print('BỘ SOÁT: ' + ('SẠCH' if not vp else f'{len(vp)} chỗ sai\n  ' + '\n  '.join(vp)))
    if kq['kiem']['cach'] == 'thieu':
        print('  ! File thiếu đoạn so với lúc dựng — nhờ Thầy xem lại chỗ thiếu trước khi in.')
    return 1 if vp or kq['kiem']['cach'] == 'thieu' else 0


def main(argv=None) -> int:
    tl_nap.utf8()
    ap = argparse.ArgumentParser(description='Tách Bản HS / Bản GV, đổi số dòng kẻ')
    ap.add_argument('file')
    ap.add_argument('-o', '--ra', default=None)
    ap.add_argument('--kiem', action='store_true')
    ap.add_argument('--ds', action='store_true')
    ap.add_argument('--dong', default='')
    ap.add_argument('--bo-may', default=None, choices=('app', 'goi'))
    a = ap.parse_args(argv)
    goc = os.path.abspath(a.file)
    if not os.path.isfile(goc) or not goc.lower().endswith('.docx'):
        print(f'Không thấy file .docx: {goc}')
        return 2
    stt, loai = _doc_dong(a.dong)
    print(tl_nap.dong_bo_may(tl_nap.nap(a.bo_may)))
    from tai_lieu import in_kiem, kiem_ban_goc
    from tai_lieu.doi_dong import doi_dong, ds_cau
    try:
        if a.kiem:
            k = kiem_ban_goc(goc)
            print(in_kiem(k))
            return 0 if k['cach'] in ('kieu', 'dau_trang') else 1
        if a.ds:
            for c in ds_cau(goc):
                print(f'  {c["stt"]:>3}. {c["phan"][:28]:<28} {c["nhan"]:<10} {c["loai"]:<6} {c["so_dong"]:>2} dòng')
            return 0
        if stt or loai:
            t, e = os.path.splitext(os.path.basename(goc))
            ra = os.path.join(os.path.abspath(a.ra) if a.ra else os.path.dirname(goc), f'{t} (đổi dòng){e}')
            kq = doi_dong(goc, ra, theo_stt=stt, theo_loai=loai)
            for x in kq['doi']:
                print(f'  {x["nhan"]} ({x["phan"][:24]}): {x["cu"]} → {x["moi"]} dòng')
            print(f'  Đã đổi {len(kq["doi"])} câu, cả tài liệu {kq["tong"]} dòng: {ra}')
            if not kiem_ban_goc(ra)['chi_gv']:
                return 0                       # Bản HS: không có gì để tách
            return _tach(ra, a.ra)
        return _tach(goc, a.ra)
    except ValueError as e:
        print(f'[LỖI] {e}')
        return 1


if __name__ == '__main__':
    sys.exit(main())
