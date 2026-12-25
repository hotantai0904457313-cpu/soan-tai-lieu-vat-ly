# -*- coding: utf-8 -*-
"""Soát bộ ba file đã có (đọc ngược từ Word): bất biến S1–S8 + cổng chất lượng công thức của app.

    python tl_soat.py "<Bản gốc>.docx" "<Bản HS>.docx" "<Bản GV>.docx" [--sau-vpt]

--sau-vpt: file đã chạy VPT / AIOMT (công thức là MathType, không còn chữ $…$) → bỏ phần soi công thức.
Mã thoát 0 = SẠCH, 1 = có chỗ sai.
"""
import argparse
import sys

import tl_nap


def main(argv=None) -> int:
    tl_nap.utf8()
    ap = argparse.ArgumentParser(description='Soát bộ ba tài liệu bài tập')
    ap.add_argument('goc')
    ap.add_argument('hs')
    ap.add_argument('gv')
    ap.add_argument('--sau-vpt', action='store_true')
    ap.add_argument('--bo-may', default=None, choices=('app', 'goi'))
    a = ap.parse_args(argv)
    print(tl_nap.dong_bo_may(tl_nap.nap(a.bo_may)))
    from tai_lieu import soat_bo_ba
    vp = soat_bo_ba(a.goc, a.hs, a.gv, cong_thuc=not a.sau_vpt)
    print('BỘ SOÁT: ' + ('SẠCH' if not vp else f'{len(vp)} chỗ sai\n  ' + '\n  '.join(vp)))
    return 1 if vp else 0


if __name__ == '__main__':
    sys.exit(main())
