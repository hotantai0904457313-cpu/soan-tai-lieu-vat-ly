# -*- coding: utf-8 -*-
"""Một đề → 2 đến 8 mã đảo câu, đảo phương án, kèm Bảng đáp án.xlsx. Không cần AI.

    python tt_ma_de.py de-2.json -o "<thư mục giao>" --ma 101,102,103,104 --gv "Hồ Tấn Tài" --truong "Lớp lý Thầy Tài"
Tuỳ chọn: --khong-dao-cau · --khong-dao-pa · --dao-y (đảo ý a–d câu Đúng–Sai) · --hat 2 (cách đảo khác) · --dap-an (thêm bản đáp án từng mã)
          --doi-so --viec "<thư mục việc của tt_chay.py>": dùng với ĐỀ GỐC (de-goc.json), từ mã thứ hai mỗi mã một bộ số đã giải lại khớp
Nhận JSON tài liệu của app (de-2.json) hoặc tai-lieu.json của skill tai-lieu-bai-tap. Quy tắc nằm ở core/ma_de.py của bộ máy.
"""
import argparse
import json
import os
import sys

import tt_chung as C


def main(argv=None) -> int:
    C.utf8()
    ap = argparse.ArgumentParser(description='Chia nhiều mã đề')
    ap.add_argument('de')
    ap.add_argument('-o', '--ra', required=True)
    ap.add_argument('--ma', required=True)
    ap.add_argument('--viec', default='')
    ap.add_argument('--gv', default='')
    ap.add_argument('--truong', default='Lớp lý Thầy Tài')
    ap.add_argument('--hat', type=int, default=1)
    for x in ('khong-dao-cau', 'khong-dao-pa', 'dao-y', 'doi-so', 'dap-an'):
        ap.add_argument('--' + x, action='store_true')
    a = ap.parse_args(argv)
    if a.doi_so and not a.viec:
        raise SystemExit('--doi-so cần --viec: thư mục việc của tt_chay.py, nơi có các bộ số đã giải lại')
    viec = os.path.abspath(a.viec or os.path.dirname(os.path.abspath(a.de)))
    C.nap(viec)
    try:
        from core import ma_de as M
    except ImportError as e:
        raise SystemExit(f'Bộ máy chưa có phần nhiều mã đề ({e}): cập nhật skill tai-lieu-bai-tap-cong-cu.')
    if os.path.isfile(os.path.join(viec, 'da-bo.json')):           # bộ số Thầy đã chê (--khac) thì mã nào cũng không dùng
        with open(os.path.join(viec, 'da-bo.json'), encoding='utf-8') as f:
            bo, mot = json.load(f), M._bo_mot

        def bo_mot(bam, can, mau_ds):
            che = bo.get(bam) or {}
            x = mot(bam, can + len(che), mau_ds)
            return x and {**x, 'bo': [b for b in x['bo'] if b['hat_giong'] not in che][:can]}
        M._bo_mot = bo_mot
    doc = C.mo_de(a.de, viec)
    os.makedirs(a.ra, exist_ok=True)
    try:
        ra = M.lap(doc, a.ma, a.hat, not a.khong_dao_cau, not a.khong_dao_pa, a.dao_y, a.doi_so)
        tep = M.xuat(ra, a.ra, {'teacher_name': a.gv, 'school_name': a.truong}, dap_an=a.dap_an)
    except M.LoiMa as e:
        raise SystemExit(f'Chưa chia được mã đề: {e}')
    print(f'Đã ghi vào {os.path.abspath(a.ra)}:\n  ' + '\n  '.join(tep))
    if ra['nhac']:
        print('Thầy xem các chỗ này:\n  ' + '\n  '.join(ra['nhac']).replace('Thầy vào Công cụ, Tạo đề tương tự để AI viết khuôn trước', 'chạy tt_chay.py trước để có khuôn').replace('(lí do từng câu: Công cụ, Tạo đề tương tự)', '(lí do từng câu: xem so-sanh)'))
    if ra['thieu']:
        ke = next(n for n in range(2, 99) if not os.path.isfile(os.path.join(viec, f'de-{n}.json')))
        print(f'{len(ra["thieu"])} câu chưa đủ bộ số đã giải lại nên vài mã dùng chung số: chạy tt_chay.py (cùng tuỳ chọn cũ) với --de {ke} --lap, rồi --de {ke + 1} --lap… '
              'Mỗi đề lập xong thêm một bộ số; đủ rồi chia lại.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
