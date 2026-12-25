# -*- coding: utf-8 -*-
"""CỬA DUY NHẤT từ gói tai_lieu/ sang mã của app (core/…).

Bộ dàn trang không tự viết lại quy tắc nào của app: công thức đi qua prepare_word_math (CLAUDE.md mục
15.10, 15.11), đáp án + mức độ lấy đúng cách của bảng soát Azota, hình đi qua _raster_path. Khi đóng
gói thành skill (GĐ 3) chỉ cần thay file này — các file khác của gói không import core/ trực tiếp.
"""
import os


def prepare_word_math(text: str) -> str:
    from core.latex_normalize import prepare_word_math as f
    return f(text)


def latex_to_plain(text: str) -> str:
    from core.latex_normalize import latex_to_plain as f
    return f(text)


def clean_ctrl(text: str) -> str:
    from core.azota_export import _clean_ctrl
    return _clean_ctrl(text)


def add_md_runs(para, text, size, set_font_fn):
    from core.exporter import _add_md_runs
    return _add_md_runs(para, text, size, set_font_fn)


def split_md_tables(text: str):
    from core.exporter import _split_md_tables
    return _split_md_tables(text)


def render_table_png(rows, tmp_dir: str):
    from core.exporter import _render_table_png
    return _render_table_png(rows, tmp_dir)


def duong_hinh(img, tmp_dir: str):
    """Đường dẫn file ảnh dùng được cho python-docx (WMF cũ → PNG tạm); không có → None."""
    from core.exporter import IMG_DIR, _raster_path
    return _raster_path(os.path.join(IMG_DIR, getattr(img, 'filename', '') or ''), tmp_dir)


def img_missing(img) -> bool:
    from core.azota_export import _img_missing
    return _img_missing(img)


def plan_question(sec, q, kind, n):
    from core.azota_export import _plan_question
    return _plan_question(sec, q, kind, n)


def section_kind(sec):
    from core.azota_export import _section_kind
    return _section_kind(sec)


def split_options_from_text(text, options):
    from core.importer import split_options_from_text as f
    return f(text, options)


def manual_tf(s):
    from core.azota_export import manual_tf as f
    return f(s)


def ai_tf(s):
    from core.azota_export import ai_tf as f
    return f(s)


def group_leader(sec, q):
    from core.shared_stem import group_leader as f
    return f(sec, q)


def doc_problems(paras):
    """Cổng chất lượng công thức của app (core/page_gate.py) — dùng trong bộ soát."""
    from core.page_gate import doc_problems as f
    return f(paras)
