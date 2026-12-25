# -*- coding: utf-8 -*-
"""Quy chữ tiếng Việt về MỘT dạng Unicode (dựng sẵn — NFC).

Một số PDF (cả bộ IPclass — 7/112 file của Thầy) lưu dấu kiểu tổ hợp: "ề" = "ê" + dấu
huyền rời. Nhìn giống hệt nhưng so chuỗi thì khác: cổng chất lượng báo "thiếu chữ" oan,
quy tắc nhận "Bài", "Ví dụ", "Đúng/Sai" trượt. MỌI chỗ đọc lớp chữ PDF phải qua nfc()."""
import unicodedata

try:
    import fitz
    # get_text('dict') mặc định giải nén kèm MỌI ảnh của trang (chậm ~10 lần) — chỉ cần chữ
    TEXT_ONLY = fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES
except Exception:
    TEXT_ONLY = None


def nfc(text) -> str:
    return unicodedata.normalize('NFC', text or '')
