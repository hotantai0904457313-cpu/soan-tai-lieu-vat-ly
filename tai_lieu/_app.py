# -*- coding: utf-8 -*-
"""CỬA DUY NHẤT từ gói tai_lieu/ sang mã của app (core/…).

Bộ dàn trang không tự viết lại quy tắc nào của app: công thức đi qua prepare_word_math (CLAUDE.md mục
15.10, 15.11), đáp án + mức độ lấy đúng cách của bảng soát Azota, hình đi qua _raster_path. Khi đóng
gói thành skill (GĐ 3) chỉ cần thay file này — các file khác của gói không import core/ trực tiếp.
"""
import os

from core.question_kind import SAO  # noqa: F401  dấu sao của câu khó


def prepare_word_math(text: str) -> str:
    from core.latex_normalize import prepare_word_math as f
    return f(text)


def latex_to_plain(text: str) -> str:
    from core.latex_normalize import latex_to_plain as f
    return f(text)


def viet_hoa(text: str) -> str:
    from core.latex_normalize import viet_hoa as f
    return f(text)


def ten_khong_latex(text: str) -> str:
    from core.latex_normalize import ten_khong_latex as f
    return f(text)


def khoi_phuong_an(opt: str) -> list:
    """Phương án → [('text', chữ) | ('table', các hàng)]: phương án là một bảng số liệu thì tách bảng ra."""
    from core.exporter import _khoi_phuong_an
    return _khoi_phuong_an(opt, True)


def chia_dam(s: str) -> str:
    from core.exporter import chia_dam as f
    return f(s)


def du_dam(s: str) -> str:
    from core.exporter import du_dam as f
    return f(s)


def anh_bang(rows, tmp_dir: str, rong: float = 16) -> list:
    from core.exporter import _anh_bang
    return _anh_bang(rows, tmp_dir, rong)


def clean_ctrl(text: str) -> str:
    from core.azota_export import _clean_ctrl
    return _clean_ctrl(text)


def add_md_runs(para, text, size, set_font_fn):
    from core.exporter import _add_md_runs
    return _add_md_runs(para, text, size, set_font_fn)


def tach_bang_dai(text: str, chuan):
    from core.exporter import _tach_bang_dai
    return _tach_bang_dai(text, chuan)


def bang_word(sau, rows, ghi, chuan, co: float, rong: float, **kw):
    from core.exporter import _bang_word
    return _bang_word(sau, rows, ghi, chuan, co, rong, **kw)


def render_table_png(rows, tmp_dir: str):
    from core.exporter import _render_table_png
    return _render_table_png(rows, tmp_dir)


def duong_hinh(img, tmp_dir: str):
    """Đường dẫn file ảnh dùng được cho python-docx (WMF cũ → PNG tạm); không có → None."""
    from core.exporter import IMG_DIR, _raster_path
    return _raster_path(os.path.join(IMG_DIR, getattr(img, 'filename', '') or ''), tmp_dir)


def rong_hinh_giai(imgs) -> float:
    from core.exporter import rong_hinh_giai_cm
    return max(rong_hinh_giai_cm(im) for im in imgs)


def img_missing(img) -> bool:
    from core.azota_export import _img_missing
    return _img_missing(img)


def plan_question(sec, q, kind, n):
    from core.azota_export import _plan_question
    return _plan_question(sec, q, kind, n)


def section_kind(sec):
    from core.azota_export import _section_kind
    return _section_kind(sec)


def kind_for_level(sec, q):
    from core.azota_export import kind_for_level as f
    return f(sec, q)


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


# ── đường Word có sẵn (GĐ 4): dùng lại luật đọc Word và luật nhận dạng của bộ nhập đề ──────────────────

def iter_block_items_tc(phan_tu):
    """('p' | 'tbl', phần tử XML) theo đúng thứ tự trong thân bài hoặc một ô bảng (chui vào content control)."""
    from core.docx_walk import iter_block_items
    for kieu, x in iter_block_items(phan_tu):
        yield kieu, (x._p if kieu == 'p' else x._tbl)


def classify_table(cells, n_rows, n_cols):
    from core.docx_walk import classify_table as f
    return f(cells, n_rows, n_cols)


def la_bang_dap_an(rows) -> bool:
    from core.importer import _is_answer_key_rows as f
    return f(rows)


def match_question(line):
    from core.importer import match_question as f
    return f(line)


def detect_section_type(text):
    from core.importer import detect_section_type as f
    return f(text)


def la_vi_du(text):
    """(là ví dụ?, số | None, phần còn lại) — core/question_kind.py."""
    from core.question_kind import detect as f
    return f(text)


def la_phan_vi_du(label) -> bool:
    from core.question_kind import is_example_section as f
    return f(label)


def cau_dan_chung(text):
    """Câu dẫn của câu ghép → (match, [số câu], còn dở?) | None — core/shared_stem.py."""
    from core.shared_stem import find_intro as f
    return f(text)


def noi_cau_ghep(doc):
    from core.shared_stem import link_shared_stems as f
    return f(doc)


def nhac_hinh(text) -> bool:
    """Đề có nhắc tới hình / đồ thị / bảng / sơ đồ… của chính nó."""
    from core.shared_stem import _OWN_PIC_RE
    return bool(_OWN_PIC_RE.search(text or ''))


def ai_mcq(s):
    from core.azota_export import ai_mcq as f
    return f(s)


def ai_short(s):
    from core.azota_export import ai_short as f
    return f(s)


def tai_lieu_moi():
    """(Document, Section, Question) — mô hình tài liệu của app."""
    from core.document_model import Document, Section, Question
    return Document, Section, Question


# ── bản đọc sẵn (doc_san.py) ─────────────────────────────────────────────────

def cong_thuc_hong(latex: str) -> str:
    """Lý do một công thức LaTeX không hợp lệ; '' = ổn."""
    from core.page_gate import span_problem
    loi = span_problem(latex)
    return '' if 'dấu' in loi and 'chữ có' in loi else loi      # chữ Việt trong \text{} là hợp lệ khi hiển thị và khi gửi AI


def kho_doc_san():
    """Thư mục cất bản đọc sẵn của app; None khi chạy từ bản đóng gói (không có app)."""
    goc = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(goc, 'data', 'doc_san') if os.path.isfile(os.path.join(goc, 'app.py')) else None


def an_logo(page):
    from core.figure_rules import hide_decor_images
    hide_decor_images(page)


def cat_hinh(page, khung, ten: str):
    """Cắt một khung của trang PDF → dict Image của app (file nằm trong kho ảnh của app); hỏng → None."""
    import fitz
    from core import importer
    from core.figure_rules import crop_png
    r = fitz.Rect(*khung)
    b = crop_png(page, r)
    if not b:
        return None
    with open(os.path.join(importer.IMG_DIR, ten + '.png'), 'wb') as f:
        f.write(b)
    return {'filename': ten + '.png', 'width': round(r.width * 3), 'height': round(r.height * 3)}


def document_tu_dict(d: dict):
    from core.document_model import Document
    return Document.from_dict(d)
