# -*- coding: utf-8 -*-
"""LIÊN KẾT một PDF đã có với app: ghi sẵn nội dung từng câu (chữ, công thức LaTeX, hình, số dòng kẻ) vào chính file PDF,
để khi Thầy nhập PDF đó vào app thì app lấy đề ra ngay, không cho AI đọc lại từ đầu.

    python tl_doc_san.py "<tài liệu>.docx" "<tài liệu>.pdf"        ghi vào PDF (trang in không đổi, thêm vài chục KB)
    python tl_doc_san.py --xem "<tài liệu>.pdf"                    PDF này đã liên kết chưa, có bao nhiêu câu

File Word phải THEO MẪU (do tl_doi_form / tl_tu_word / tl_dung tạo ra) và là file đã xuất ra đúng PDF đó. tl_doi_form.py và
tl_tu_word.py tự làm bước này; chỉ cần lệnh này cho cặp file cũ, hoặc khi Thầy tự lưu PDF từ Word. Cần Microsoft Word để
định vị hình. Sửa PDF sau khi liên kết thì liên kết mất hiệu lực, chạy lại lệnh. Lời giải và đáp án không bao giờ được ghi vào.
Mã thoát 0 = xong, 1 = chưa liên kết được, 2 = gọi sai cách. Script này không chứa quy tắc nào, chỉ gọi bộ máy.
"""
import os
import sys

import tl_nap


def main(argv=None) -> int:
    tl_nap.utf8()
    a = list(sys.argv[1:] if argv is None else argv)
    xem = '--xem' in a
    a = [x for x in a if x != '--xem']
    if len(a) != (1 if xem else 2) or not all(os.path.isfile(x) for x in a):
        print(__doc__)
        return 2
    print(tl_nap.dong_bo_may(tl_nap.nap(None)))
    from tai_lieu import doc_san
    if not xem:
        kq = doc_san.gan_doc_san(os.path.abspath(a[0]), os.path.abspath(a[1]))
        print('\n'.join(doc_san.dong_bao_cao(kq)))
        return 0 if kq['ok'] else 1
    ban, ly_do = doc_san.doc(os.path.abspath(a[0]))
    if ban is None:
        print('Chưa liên kết' + (f': {ly_do}' if ly_do else ' (PDF thường)'))
        return 1
    print(f'Đã liên kết ngày {ban["ngay"]}: {doc_san.so_cau(ban)} câu, {ban["so_cong_thuc"]} công thức, {ban["so_hinh"]} hình, {len(ban["trang"])} trang')
    for s in ban['tai_lieu']['sections']:
        if s['questions']:
            print(f'  {len(s["questions"]):3d} câu · {s["label"][:110]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
