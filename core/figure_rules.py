"""
core/figure_rules.py — BỘ QUY TẮC CẮT + GẮN HÌNH cho đề PDF có lớp chữ.
Dùng chung cho Nhập đề (core/importer.py) và PDF→Word (core/pdf_word_figures.py).

Bối cảnh (15/10/2026): đề của thầy hầu như KHÔNG đặt hình inline — hình NỔI bên
phải câu hỏi, ngang hàng với dòng "Câu N" (đỉnh hình có khi cao hơn dòng đó vài
dòng). Quy tắc cũ gắn hình vào "dòng chữ gần nhất phía trên TÂM hình" → hình cao
rơi vào phương án / câu trước / câu sau; đề dài (bộ nhiều đề, "Câu 5" lặp 8 lần)
còn bị ghép hình theo số câu nên hình đề sau đè hình đề trước.

CẮT HÌNH
  C1  Nguồn: ảnh nhúng (bỏ logo/watermark lặp, nền > 60 % trang, icon < 30 pt, ảnh
      trong bảng, ảnh bị chữ phủ), hình vẽ vector, "bảng" thực chất là đồ thị lưới.
      Bỏ phiếu tô trắc nghiệm / khung thông tin thí sinh (theo chữ, hoặc vùng cao
      > 55 % và rộng > 40 % trang — phiếu dạng ảnh chụp). Bảng đáp án cuối đề
      ("1.B 2.C …") không phải hình (importer._is_answer_key_rows).
  C2  Các mảnh chồng nhau (ảnh + trục vector vẽ đè) gộp thành 1 hình.
  C3  Hình làm PHƯƠNG ÁN (nhãn "A." "B."… sát bên/ngay trên/ngay dưới, ≥ 2 hình
      trong cùng câu) giữ riêng từng hình; các hình khác cùng hàng (H.1 … H.4)
      gộp thành 1 ảnh.
  C4  Cắt từ trang ở 216 DPI — lấy cả nhãn/chữ vẽ đè lên hình, không lấy ảnh gốc
      trơ (mất nhãn R1, E, trục…).

GẮN HÌNH VÀO CÂU (mốc = dòng "Câu N"/"Bài N" hoặc câu dẫn "Sử dụng … cho câu 4 và 5")
  G1  CÙNG HÀNG: có mốc nằm NGANG hàng hình (cạnh bên, tâm dòng trong dải cao của
      hình, cùng cột) → hình của mốc đó; nhiều mốc → mốc trên cùng, NHƯNG mốc trên
      cùng không nhắc "hình/đồ thị" mà mốc dưới có nhắc → mốc dưới (G1b). Mốc "Câu N"
      viết HOA đầu ("câu 3 bằng cách tô…" là dòng vắt của lời dẫn, không phải mốc).
  G2  Ngoại lệ G1 (không áp khi giữa 2 mốc có tiêu đề PHẦN):
      a) mốc ngang hàng chỉ chạm phần DƯỚI hình (> 60 % chiều cao) — hình nổi cạnh
         phương án của câu trên → câu trên, trừ khi CHỈ câu ngang hàng nhắc hình;
      b) ĐỈNH hình nằm cạnh chữ của câu trên (đoạn dữ liệu "Hình vẽ bên dưới…"),
         câu trên nhắc "hình/đồ thị/sơ đồ" còn câu ngang hàng thì không → câu trên.
  G3  Không có mốc ngang hàng → mốc gần nhất PHÍA TRÊN đỉnh hình (cùng cột, cùng
      trang); hình ở cột phải mà cột phải chưa có mốc → mốc cuối cột trái.
  G4  Phía trên chưa có mốc nào trên trang → hình của câu đang dở từ trang trước
      (trừ khi câu ngay dưới hình, sát hình, có nhắc hình → câu đó).
  G5  (ở importer) Ghép hình với kết quả AI theo THỨ TỰ câu trong file + độ giống
      chữ, KHÔNG theo số câu.
"""
from __future__ import annotations

from core.chu_viet import TEXT_ONLY, nfc
from core import pdf_page_memo as memo
import re
import unicodedata
from typing import List, Optional

try:
    import fitz  # PyMuPDF
except Exception:  # pragma: no cover
    fitz = None

# Mốc đầu câu. "Câu 1." / "Câu 1:" / "**Câu 1**" / "Bài 2" / "Ví dụ 3" — PHÂN BIỆT HOA
# THƯỜNG: dòng vắt "câu 3 bằng cách tô vào phiếu trả lời…" (lời dẫn phần) không phải
# đầu câu
QSTART_RE = re.compile(r'^\s*(?:\*\*)?\s*(?:Câu|CÂU|Bài|BÀI|Ví\s*dụ|VÍ\s*DỤ)\s*\d+(?!\s*[,/-]\s*\d)')
_PART_HEADER_RE = re.compile(r'^\s*(?:\*\*)?\s*(?:PHẦN|Phần)\s+(?:[IVX]+|\d+)\b')
# Vùng "hình" thực chất là phiếu tô trắc nghiệm / khung thông tin thí sinh
_NOT_FIGURE_RE = re.compile(r'phiếu\s*trả\s*lời|số\s*báo\s*danh|họ\s*(?:và\s*)?tên\s*thí\s*sinh',
                            re.IGNORECASE)
# Câu hỏi có nhắc tới hình — dùng cho G2/G4
MENTION_RE = re.compile(
    r'hình(?!\s*(?:thành|dạng|học|thức|ảnh\s+thu))|đồ\s*thị|sơ\s*đồ|minh\s*hoạ|minh\s*họa',
    re.IGNORECASE)
# Nhãn phương án đứng riêng ("A." "B)" "(C)") — dùng cho C3
_OPT_LABEL_RE = re.compile(r'\(?\s*([A-D])\s*[.):]\s*', re.UNICODE)

# Hình thuộc CÂU DẪN của câu ghép ("Sử dụng … cho câu 4 và 5") — tên file mang
# hậu tố này để core/shared_stem chuyển đúng hình đó vào nhóm (dấu đi theo tên
# file qua mọi bước: ghép kết quả AI, lưu tài liệu, xuất file)
STEM_IMG_SUFFIX = '_chung.png'

SIDE_LOWER_FRAC = 0.60   # G2: mốc ngang hàng nằm thấp hơn 60 % chiều cao hình
BIG_H_FRAC, BIG_W_FRAC = 0.55, 0.40   # vùng cao > 55 % và rộng > 40 % trang ≠ hình của câu
TOP_TOL = 4.0            # pt — đỉnh hình nhích lên trên dòng mốc chút ít vẫn tính
BELOW_NEAR = 40.0        # pt — G4: câu ngay dưới hình, cách ≤ ngưỡng
HEAD_BAND = 0.07         # G4: chữ trong 7 % trên cùng trang = tiêu đề trang, không tính
ZOOM = 3.0               # cắt ở 216 DPI


def _is_stem_intro(text: str) -> bool:
    try:
        from core.shared_stem import find_intro
        hit = find_intro(text or '')
        return bool(hit) and not hit[2]
    except Exception:
        return False


def is_anchor_text(text: str) -> bool:
    """Dòng là mốc đầu câu ("Câu N") hoặc câu dẫn của câu ghép."""
    t = (text or '').strip()
    if not t:
        return False
    return bool(QSTART_RE.match(t)) or _is_stem_intro(t)


def mentions_figure(text: str) -> bool:
    return bool(MENTION_RE.search(text or ''))


# ── Dòng chữ (hàng) của trang ────────────────────────────────────────────
# Định dạng hàng dùng chung: {'x0','y0','x1','y1','y','col','text'}

def page_rows(page) -> List[dict]:
    """Hàng chữ của trang (gộp các mảnh cùng hàng, nhận 2 cột) cho PDF→Word —
    đường Nhập đề dùng hàng của importer._page_text_lines (cùng định dạng)."""
    frags = []
    try:
        d = page.get_text('dict', flags=TEXT_ONLY)
    except Exception:
        return []
    for b in d.get('blocks', []):
        if b.get('type', 0) != 0:
            continue
        for ln in b.get('lines', []):
            spans = ln.get('spans', [])
            t = nfc(''.join(s.get('text', '') for s in spans)).strip()
            if not t:
                continue
            x0, y0, x1, y1 = ln.get('bbox', (0, 0, 0, 0))
            sz = max((s.get('size', 0) or 0) for s in spans) or (y1 - y0)
            frags.append({'x0': x0, 'y0': y0, 'x1': x1, 'y1': y1, 'sz': sz, 'text': t})
    if not frags:
        return []
    mid = page.rect.width / 2
    left = [f for f in frags if f['x1'] <= mid + 5]
    right = [f for f in frags if f['x0'] >= mid - 5]
    cross = [f for f in frags if f['x0'] < mid - 5 and f['x1'] > mid + 5]

    def _span(fs):
        return (max((f['y0'] + f['y1']) / 2 for f in fs)
                - min((f['y0'] + f['y1']) / 2 for f in fs)) if fs else 0
    min_h = 0.35 * page.rect.height
    two_col = (len(left) >= 8 and len(right) >= 8
               and len(left) >= 0.3 * len(frags) and len(right) >= 0.3 * len(frags)
               and _span(left) >= min_h and _span(right) >= min_h
               and len(cross) <= max(2, 0.05 * len(frags)))
    for f in frags:
        f['col'] = (1 if f['x0'] >= mid - 5 else 0) if two_col else 0
    rows_out = []
    for col in sorted({f['col'] for f in frags}):
        cf = sorted((f for f in frags if f['col'] == col), key=lambda f: (f['y0'], f['x0']))
        rows: List[List[dict]] = []
        for f in cf:
            for row in rows[-3:]:
                a = max(row, key=lambda r: r['sz'])
                ov = min(a['y1'], f['y1']) - max(a['y0'], f['y0'])
                if ov >= 0.4 * min(a['y1'] - a['y0'], f['y1'] - f['y0']):
                    row.append(f)
                    break
            else:
                rows.append([f])
        for row in rows:
            row.sort(key=lambda f: f['x0'])
            # "Câu N" mở đầu luồng chữ bên phải, cách xa phần bên trái → hàng riêng
            parts = [[row[0]]]
            for f in row[1:]:
                if QSTART_RE.match(f['text']) and f['x0'] - parts[-1][-1]['x1'] > 20:
                    parts.append([f])
                else:
                    parts[-1].append(f)
            for part in parts:
                a = max(part, key=lambda r: r['sz'])
                rows_out.append({'x0': min(f['x0'] for f in part), 'x1': max(f['x1'] for f in part),
                                 'y0': min(f['y0'] for f in part), 'y1': max(f['y1'] for f in part),
                                 'y': (a['y0'] + a['y1']) / 2, 'col': col,
                                 'text': ' '.join(f['text'] for f in part)})
    rows_out.sort(key=lambda r: (r['col'], round(r['y'], 1), r['x0']))
    return rows_out


def _two_col(rows) -> bool:
    return any(r.get('col', 0) == 1 for r in rows)


def _fig_col(rect, rows, page_w: float) -> int:
    if not _two_col(rows):
        return 0
    return 1 if (rect.x0 + rect.x1) / 2 >= page_w / 2 else 0


def _beside(row, rect) -> bool:
    """Hàng chữ nằm NGANG hàng hình: tâm dòng trong dải cao của hình và phần lớn
    dòng nằm ngoài hình theo chiều ngang (chữ quấn quanh hình nổi)."""
    if not (rect.y0 - 2 <= row['y'] <= rect.y1 + 2):
        return False
    w = max(1.0, row['x1'] - row['x0'])
    ov = max(0.0, min(row['x1'], rect.x1) - max(row['x0'], rect.x0))
    return ov < 0.5 * w


def _band_text(rows, i: int, anchors: set) -> str:
    """Chữ của khối câu bắt đầu ở hàng i (tới mốc kế tiếp cùng cột)."""
    out = [rows[i]['text']]
    col = rows[i].get('col', 0)
    for j in range(i + 1, len(rows)):
        if rows[j].get('col', 0) != col:
            continue
        if j in anchors:
            break
        out.append(rows[j]['text'])
    return ' '.join(out)


def _between(rows, a: int, b: int):
    col = rows[a].get('col', 0)
    return [j for j in range(a + 1, b) if rows[j].get('col', 0) == col]


def _header_between(rows, a: int, b: int) -> bool:
    """Có tiêu đề PHẦN nằm giữa 2 mốc → mốc trên thuộc phần khác, không xét G2."""
    return any(_PART_HEADER_RE.match(rows[j]['text']) for j in _between(rows, a, b))


def _band_beside_top(rows, p: int, top: int, rect) -> bool:
    """Chữ của câu p (giữa mốc p và mốc top) nằm cạnh phần ĐỈNH hình (35 % trên)."""
    lim = rect.y0 + 0.35 * rect.height
    return any(rect.y0 - 2 <= rows[j]['y'] <= lim and _beside(rows[j], rect)
               for j in [p] + _between(rows, p, top))


def owner_row(rect, rows: List[dict], page_w: float,
              anchors: Optional[set] = None, page_h: float = 0.0) -> Optional[int]:
    """Chỉ số hàng MỐC (đầu câu / câu dẫn) sở hữu hình theo G1–G4.
    None = hình thuộc câu đang dở từ trang trước (G4)."""
    if anchors is None:
        anchors = {i for i, r in enumerate(rows) if is_anchor_text(r['text'])}
    if not anchors:
        return None
    fcol = _fig_col(rect, rows, page_w)
    same = sorted((i for i in anchors if rows[i].get('col', 0) == fcol),
                  key=lambda i: rows[i]['y'])
    above = [i for i in same if rows[i]['y0'] <= rect.y0 + TOP_TOL]

    # G1 — mốc ngang hàng hình (mốc trên cùng)
    side = [i for i in same if _beside(rows[i], rect)]
    if side:
        top = side[0]
        if len(side) >= 2 and not mentions_figure(_band_text(rows, top, anchors)):
            # G1b — hình ngang hàng ≥ 2 câu: câu có nhắc "hình/đồ thị" thắng câu không nhắc
            hit = [i for i in side[1:] if mentions_figure(_band_text(rows, i, anchors))]
            if hit:
                top = hit[0]
        k = same.index(top)
        p = same[k - 1] if k > 0 else None
        if p is not None and not _header_between(rows, p, top):
            frac = (rows[top]['y'] - rect.y0) / max(rect.height, 1.0)
            pm = mentions_figure(_band_text(rows, p, anchors))
            sm = mentions_figure(_band_text(rows, top, anchors))
            # G2a — mốc ngang hàng chỉ chạm phần DƯỚI hình: phần lớn hình nằm cạnh câu
            # trên (hình nổi cạnh phương án của câu trên) → câu trên, trừ khi chỉ câu
            # ngang hàng nhắc tới hình
            if frac > SIDE_LOWER_FRAC and not (sm and not pm):
                return p
            # G2b — ĐỈNH hình nằm cạnh chữ của câu trên (đoạn dữ liệu "Hình vẽ bên dưới
            # là đồ thị…"), câu trên nhắc hình còn câu ngang hàng thì không → câu trên
            if pm and not sm and _band_beside_top(rows, p, top, rect):
                return p
        return top

    # G3 — mốc gần nhất phía trên đỉnh hình
    if above:
        return above[-1]
    if fcol == 1:
        left = sorted((i for i in anchors if rows[i].get('col', 0) == 0),
                      key=lambda i: rows[i]['y'])
        if left:
            return left[-1]

    # G4 — câu dở từ trang trước. Ngoại lệ: hình là thứ ĐẦU TIÊN của trang (không có
    # chữ nội dung nào phía trên / ngang hàng — chỉ có tiêu đề trang) và câu NGAY DƯỚI,
    # sát hình, có nhắc tới hình → câu đó. Có phương án/chữ của câu trước nằm cạnh
    # hình thì hình chắc chắn thuộc câu dở.
    below = [i for i in same if rows[i]['y0'] >= rect.y1 - 2]
    if below:
        b = below[0]
        head_lim = HEAD_BAND * page_h if page_h else 0.0
        content_before = any(
            r.get('col', 0) == fcol and r['y'] < rect.y1 and r['y0'] >= head_lim
            and (r['y'] < rect.y0 or _beside(r, rect))
            for r in rows)
        if not content_before and rows[b]['y0'] - rect.y1 <= BELOW_NEAR \
                and mentions_figure(_band_text(rows, b, anchors)):
            return b
    return None


# ── Nhãn phương án sát hình (C3) ─────────────────────────────────────────

def _option_labels(page) -> List[dict]:
    """Nhãn phương án ĐỨNG TRƠ (dòng PDF chỉ gồm "A." "B." … không kèm nội dung
    chữ) → [{'letter', 'rect'}]. Dòng "A. 2 cm" là phương án chữ — không tính."""
    out = []
    try:
        d = page.get_text('dict', flags=TEXT_ONLY)
    except Exception:
        return out
    for b in d.get('blocks', []):
        if b.get('type', 0) != 0:
            continue
        for ln in b.get('lines', []):
            spans = [s for s in ln.get('spans', []) if (s.get('text') or '').strip()]
            if not spans:
                continue
            text = nfc(''.join(s.get('text', '') for s in spans))
            rest = _OPT_LABEL_RE.sub('', text)
            if sum(ch.isalnum() for ch in rest) >= 3:
                continue
            for s in spans:
                for m in _OPT_LABEL_RE.finditer(s.get('text', '')):
                    x0, y0, x1, y1 = s['bbox']
                    n = max(1, len(s['text']))
                    # vị trí ký tự trong span (ước lượng tuyến tính)
                    cx0 = x0 + (x1 - x0) * m.start() / n
                    cx1 = x0 + (x1 - x0) * m.end() / n
                    out.append({'letter': m.group(1), 'rect': fitz.Rect(cx0, y0, cx1, y1)})
    return out


def _label_for(rect, labels: List[dict]) -> Optional[dict]:
    """Nhãn phương án sát hình: bên trái (cùng dải cao), ngay trên, hoặc ngay dưới."""
    best, best_d = None, 1e9
    for lb in labels:
        r = lb['rect']
        cy, cx = (r.y0 + r.y1) / 2, (r.x0 + r.x1) / 2
        d = None
        if r.x1 <= rect.x0 + 8 and rect.x0 - r.x1 <= 45 and rect.y0 - 8 <= cy <= rect.y1 + 8:
            d = rect.x0 - r.x1                                  # bên trái
        elif -4 <= rect.y0 - r.y1 <= 25 and rect.x0 - 25 <= r.x0 <= rect.x0 + 0.5 * rect.width:
            d = rect.y0 - r.y1                                  # ngay trên
        elif -4 <= r.y0 - rect.y1 <= 25 and rect.x0 - 10 <= cx <= rect.x1 + 10:
            d = r.y0 - rect.y1                                  # ngay dưới (chú thích)
        if d is not None and d < best_d:
            best, best_d = lb, d
    return best


def _row_of(rect, rows) -> Optional[int]:
    cx, cy = (rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2
    for i, r in enumerate(rows):
        if r['y0'] - 2 <= cy <= r['y1'] + 2 and r['x0'] - 2 <= cx <= r['x1'] + 2:
            return i
    return None


# ── Không phải hình: bảng Đúng-Sai, ảnh thương hiệu, trang bìa, trang trắng ──

# Dòng nhận định a) b) c) d) (chữ thường) — bảng Đúng-Sai đã thành nội dung câu
_SUBITEM_LINE_RE = re.compile(r'^\s*\(?[a-d]\s*[).]\s*\S')
_DS_HEAD_RE = re.compile(r'phát\s*biểu|nhận\s*định|mệnh\s*đề|nội\s*dung', re.IGNORECASE)
# Chữ quảng bá của tác giả / trang tài liệu nằm TRONG hoặc SÁT ảnh
_BRAND_RE = re.compile(
    r'https?://|www\.|\.(?:com|net|vn|edu|org)\b|facebook|fanpage|\bfb\b|zalo|youtube|'
    r'tiktok|\bgroup\b|hotline|tailieu|tài\s*liệu\s*ôn\s*thi|luyện\s*thi|kh(?:óa|oá)\s*học|'
    r'đăng\s*ký|liên\s*hệ\s*:?\s*\d|\b0\d{9}\b', re.IGNORECASE)
_ANCHOR_LINE_RE = re.compile(
    r'(?m)^\s*(?:Câu|CÂU|Bài|BÀI)\s*\d+|^\s*(?:PHẦN|Phần)\s+(?:[IVX]+|\d+)')
COVER_MAX_CHARS = 400     # trang bìa: trước trang có câu hỏi đầu tiên, ít chữ
BRAND_INNER_MAX = 120.0   # pt — ảnh mang chữ quảng bá bên trong chỉ là logo khi nhỏ
BRAND_SIDE_MAX = 200.0    # pt — ảnh có chữ quảng bá sát bên chỉ là logo khi không quá to
BLANK_MAX_ALNUM = 15      # trang trắng: gần như không chữ (chỉ logo chìm, số trang)
_FIRST_CONTENT_CACHE: dict = {}


def _lines_in(page, rect, frac: float = 0.6) -> List[str]:
    """Dòng chữ (lớp text) nằm phần lớn trong rect."""
    out = []
    try:
        d = page.get_text('dict', clip=rect, flags=TEXT_ONLY)
    except Exception:
        return out
    for b in d.get('blocks', []):
        for ln in b.get('lines', []):
            t = nfc(''.join(s.get('text', '') for s in ln.get('spans', []))).strip()
            if not t:
                continue
            lb = fitz.Rect(ln['bbox'])
            if lb.is_empty or (lb & rect).get_area() >= frac * lb.get_area():
                out.append(t)
    return out


def looks_like_ds_region(page, rect) -> bool:
    """Vùng là (một phần) bảng Đúng-Sai: ≥ 2 dòng nhận định a) b)…, hoặc có tiêu
    đề "Phát biểu | Đ | S". Bảng này đã thành các ý a)–d) dạng chữ → không cắt ảnh."""
    lines = _lines_in(page, rect)
    subs = [t for t in lines if _SUBITEM_LINE_RE.match(t)]
    if len(subs) >= 2:
        return True
    # Mẩu bảng Đ/S vắt sang trang sau (chỉ còn hàng "d) Mắt chúng ta không thể …"): 1 dòng
    # nhận định là CÂU VĂN dài — nhãn hình con "a)", "(b) Hình 2" không dài như vậy
    if any(sum(c.isalpha() for c in t) >= 20 for t in subs):
        return True
    cells = {t.strip() for t in lines}
    has_ds = bool(cells & {'Đ', 'Đúng', 'ĐÚNG'}) and bool(cells & {'S', 'Sai', 'SAI'})
    if not has_ds:
        return False
    return any(_DS_HEAD_RE.search(t) for t in lines) or len(lines) >= 3


def _looks_like_qr(page, rect) -> bool:
    """Mã QR: vuông, ảnh gần như chỉ đen/trắng, 3 góc có ô định vị đậm."""
    w, h = rect.width, rect.height
    if min(w, h) < 25 or max(w, h) > 260 or not (0.85 <= w / max(h, 1) <= 1.18):
        return False
    try:
        z = 72.0 / min(w, h)
        pix = page.get_pixmap(matrix=fitz.Matrix(z, z), clip=rect, colorspace=fitz.csGRAY,
                              alpha=False)
        W_, H_ = pix.width, pix.height
        px = pix.samples
    except Exception:
        return False
    n = W_ * H_
    if n < 400:
        return False
    dark = [1 if v < 110 else 0 for v in px]
    binary = sum(1 for v in px if v < 70 or v > 190) / n
    black = sum(dark) / n
    if binary < 0.85 or not (0.3 <= black <= 0.7):
        return False
    c = max(4, int(min(W_, H_) * 0.22))

    def frac(x0, y0):
        s = sum(dark[y * W_ + x] for y in range(y0, y0 + c) for x in range(x0, x0 + c))
        return s / float(c * c)
    corners = [frac(0, 0), frac(W_ - c, 0), frac(0, H_ - c)]
    if not all(0.45 <= f <= 0.9 for f in corners):
        return False
    # nhiều lần đổi đen↔trắng trên dòng giữa (mã QR) — hình vẽ thường rất ít
    mid = H_ // 2
    flips = sum(1 for x in range(1, W_) if dark[mid * W_ + x] != dark[mid * W_ + x - 1])
    return flips >= 12


def brand_reason(page, rect) -> str:
    """Ảnh THƯƠNG HIỆU tác giả / trang tài liệu (thầy không cần) → lý do, '' nếu không."""
    try:
        inner = page.get_textbox(rect) or ''
        # nhãn cạnh biểu tượng ("Facebook: …") thường đứng bên PHẢI, cùng dải cao
        band = page.get_textbox(fitz.Rect(rect.x0 - 60, rect.y0 + 2,
                                          rect.x1 + 160, rect.y1 - 2)) or ''
    except Exception:
        inner = band = ''
    side = max(rect.width, rect.height)
    # Chữ quảng bá TRONG ảnh lớn = chữ chìm vắt ngang hình thật ("TAILIEUONTHI.NET"
    # phủ lên đồ thị) → vẫn là hình. Chỉ ảnh NHỎ mang chữ đó mới là huy hiệu/logo.
    if _BRAND_RE.search(inner) and side <= BRAND_INNER_MAX:
        return 'chữ quảng bá'
    # Chữ quảng bá SÁT BÊN (biểu tượng cạnh "Facebook: …", logo cạnh tên tác giả)
    if _BRAND_RE.search(band) and not _BRAND_RE.search(inner) and side <= BRAND_SIDE_MAX:
        return 'chữ quảng bá'
    if _looks_like_qr(page, rect):
        return 'mã QR'
    return ''


def _meaningful_alnum(page) -> int:
    from core import pdf_word_figures as W
    return sum(sum(ch.isalnum() for ch in l['text']) for l in W._page_lines(page))


def first_content_page(doc) -> Optional[int]:
    """Trang đầu tiên có "Câu N" / "PHẦN I" ở đầu dòng (cache theo tài liệu)."""
    key = (id(doc), getattr(doc, 'name', ''), doc.page_count)
    if key in _FIRST_CONTENT_CACHE:
        return _FIRST_CONTENT_CACHE[key]
    out = None
    for i in range(doc.page_count):
        try:
            if _ANCHOR_LINE_RE.search(nfc(doc[i].get_text())):
                out = i
                break
        except Exception:
            continue
    if len(_FIRST_CONTENT_CACHE) > 8:
        _FIRST_CONTENT_CACHE.clear()
    _FIRST_CONTENT_CACHE[key] = out
    return out


def is_cover_page(page) -> bool:
    """Trang BÌA (ảnh tác giả, logo, tên bộ đề): nằm trong 2 trang đầu, TRƯỚC trang có
    câu hỏi đầu tiên, ít chữ. Giữ chữ (tiêu đề) nhưng không lấy hình."""
    try:
        doc = page.parent
        fc = first_content_page(doc)
        if fc is None or page.number >= fc or page.number > 1:
            return False
        return len((page.get_text() or '').strip()) < COVER_MAX_CHARS
    except Exception:
        return False


def is_blank_page(page) -> bool:
    """Trang TRẮNG: gần như không chữ (ngoài tiêu đề/chân trang lặp, số trang), không
    hình nội dung — chỉ có logo chìm / dải chân trang. Bỏ hẳn, không đọc AI, không
    chèn ảnh nguyên trang."""
    from core import pdf_word_figures as W
    try:
        if _meaningful_alnum(page) >= BLANK_MAX_ALNUM:
            return False
        area = page.rect.width * page.rect.height
        # Ảnh LỚN (≥ 25 % trang) → không phải trang trắng. Xét TRƯỚC bước dưới — cùng một
        # phép thử với vòng lặp ở cuối, chỉ đưa lên sớm: _raster_rects cần "ảnh trang trí
        # lặp" của CẢ tài liệu (sách scan 220 trang: 131 s), mà trang scan nào cũng dừng
        # ở phép thử này.
        if memo.any_big_image(page, 0.25):
            return False
        if W._raster_rects(page, [], W._page_lines(page)):
            return False                      # có ảnh nội dung
        decor = W._decor_xrefs(page.parent)
        for im in page.get_images(full=True):
            for r in memo.image_rects(page, im[0]):
                # Ảnh LỚN → không bao giờ là trang trắng, kể cả ảnh "lặp cùng vị trí":
                # ảnh nền trang SCAN nằm cùng chỗ trên mọi trang nên bị tính là trang
                # trí lặp (từng làm cả đề scan bị bỏ là "trang trắng")
                if r.width * r.height >= 0.25 * area:
                    return False
                if im[0] in decor or W.is_banner(r, page.rect.width, page.rect.height):
                    continue
        big = [d for d in page.get_drawings()
               if d['rect'].width * d['rect'].height > 0.01 * area
               and d['rect'].height > 4 and d['rect'].width > 4]
        return len(big) < 3
    except Exception:
        return False


def hide_decor_images(page) -> int:
    """Ẩn logo chìm / ảnh trang trí lặp của tác giả TRONG BỘ NHỚ (không ghi file) trước
    khi cắt hình — logo in mờ dưới đồ thị từng bị chụp lẫn vào hình. Chỉ ẩn ảnh nhỏ
    (< 30 % trang): ảnh nền trang scan cũng "lặp cùng vị trí" mọi trang, ẩn là mất
    trang. Chỉ gọi cho trang có lớp chữ. → số ảnh đã ẩn."""
    from core import pdf_word_figures as W
    try:
        decor = W._decor_xrefs(page.parent)
    except Exception:
        return 0
    area = page.rect.width * page.rect.height or 1.0
    n = 0
    for im in page.get_images(full=True):
        x = im[0]
        if x not in decor:
            continue
        try:
            rects = memo.image_rects(page, x)
            if any(r.width * r.height >= 0.30 * area for r in rects):
                continue
            memo.mark_mutated(page.parent)    # từ đây tài liệu này không dùng bản nhớ nữa
            page.delete_image(x)
            n += 1
        except Exception:
            continue
    return n


def is_brand_line(text: str) -> bool:
    """Dòng chữ CHỈ là quảng bá ("TAILIEUONTHI.NET", "Tài Liệu Ôn Thi Group",
    "Fanpage: …") — không phải nội dung đề."""
    t = (text or '').strip()
    # dòng chân/đầu trang ghép nhiều nhãn: "🌐 ipclass.edu.vn | Tài Liệu Ôn Thi Group | …"
    many = len(t) <= 130 and (t.startswith('🌐') or ('|' in t and len(_BRAND_RE.findall(t)) >= 2))
    if not t or (len(t) > 45 and not many) or QSTART_RE.match(t) or _PART_HEADER_RE.match(t):
        return False
    if re.match(r'^\s*\(?[A-Da-d]\s*[.)]', t):
        return False                      # phương án / ý
    return bool(_BRAND_RE.search(t))


def is_title_banner(page, rect) -> bool:
    """Dải tiêu đề tài liệu ("LTƯ │ ĐỒ THỊ KHÍ LÍ TƯỞNG CƠ BẢN - BT"): rộng ≥ 50 % trang
    và chứa dòng chữ IN HOA ≥ 12 chữ cái. Hình vật lý không bao giờ chứa câu in hoa dài
    — trước đây dải này thành "hình" của Câu 1."""
    try:
        if rect.width < 0.5 * page.rect.width:
            return False
    except Exception:
        return False
    for t in _lines_in(page, rect):
        letters = [c for c in t if c.isalpha()]
        if len(letters) >= 12 and sum(c.isupper() for c in letters) >= 0.9 * len(letters):
            return True
    return False


def not_figure_reason(page, rect) -> str:
    """Lý do một vùng KHÔNG được làm hình (dùng chung Nhập đề + PDF→Word)."""
    if looks_like_ds_region(page, rect):
        return 'bảng Đúng-Sai'
    if is_title_banner(page, rect):
        return 'dải tiêu đề'
    return brand_reason(page, rect)


def safe_clip(page, rect, avoid=(), margin: float = 2.0):
    """Khung cắt = hình + lề nhỏ, NHƯNG không lấn vào bảng sát bên (ảnh đặt sát mép
    bảng Đúng-Sai từng bị dính dải màu đầu bảng / vạch kẻ)."""
    clip = fitz.Rect(rect.x0 - margin, rect.y0 - margin,
                     rect.x1 + margin, rect.y1 + margin) & page.rect
    for t in avoid or ():
        t = fitz.Rect(t)
        if (clip & t).is_empty or (rect & t).get_area() > 0.2 * rect.get_area():
            continue
        if t.y0 >= rect.y1 - 3:
            clip.y1 = max(rect.y0 + 1, min(clip.y1, t.y0 - 0.6))
        elif t.y1 <= rect.y0 + 3:
            clip.y0 = min(rect.y1 - 1, max(clip.y0, t.y1 + 0.6))
        elif t.x0 >= rect.x1 - 3:
            clip.x1 = max(rect.x0 + 1, min(clip.x1, t.x0 - 0.6))
        elif t.x1 <= rect.x0 + 3:
            clip.x0 = min(rect.x1 - 1, max(clip.x0, t.x1 + 0.6))
    return clip


# ── API chính ────────────────────────────────────────────────────────────

def crop_png(page, rect, zoom: float = ZOOM, avoid=()) -> Optional[bytes]:
    try:
        clip = safe_clip(page, rect, avoid)
        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip, alpha=False)
        try:
            pix.set_dpi(int(72 * zoom), int(72 * zoom))
        except Exception:
            pass
        return pix.tobytes('png')
    except Exception:
        return None


def text_frame_rects(page) -> list:
    """Vùng các KHUNG CHỮ của trang (xem pdf_word_figures.is_text_frame_rows)."""
    from core import pdf_word_figures as W
    out = []
    try:
        for t in memo.tables(page):
            if not W.is_figure_like_table(t) and W.is_text_frame_table(t):
                out.append(fitz.Rect(t.bbox))
    except Exception:
        pass
    return out


def figure_rects(page, extra_tables=()) -> list:
    """C1–C2: vùng hình (đã gộp mảnh chồng nhau, CHƯA gộp hàng) của 1 trang có lớp
    chữ. extra_tables: vùng bảng mà bên gọi đã cắt riêng (không lấy lại thành hình)."""
    from core import pdf_word_figures as W
    try:
        if len((page.get_text('text') or '').strip()) < 50:
            return []
    except Exception:
        return []
    if is_cover_page(page) or is_blank_page(page):
        return []                         # trang bìa / trang trắng: không lấy hình
    lines = W._page_lines(page)
    tabs, grid = W._table_rects(page)
    H = page.rect.height
    grid = [r for r in grid
            if not (r.y1 < H * W.HEADER_FRAC or r.y0 > H * W.FOOTER_FRAC)
            # dải tiêu đề đóng khung đầu trang ("Vật lý 11 | GV …") không phải đồ thị
            and not (r.y0 < 0.05 * H and r.y1 < 0.20 * H)
            and W._text_cover(r, lines) < 0.35]
    all_tabs = list(tabs) + [fitz.Rect(t) for t in extra_tables or ()]
    # KHUNG CHỮ ("Ví dụ n" / "Câu n" đóng khung viền): NÉT VIỀN của khung không phải
    # hình. Mảnh vector trùm ≥ 80 % một khung mà bên trong là chữ → bỏ; sơ đồ nằm
    # TRONG khung (ảnh nhúng / cụm nét riêng) vẫn là hình của ví dụ đó.
    frames = text_frame_rects(page)
    vec = W._vector_rects(page, all_tabs, lines)
    if frames:
        vec = [v for v in vec
               if not any((v & f).get_area() >= 0.8 * f.get_area()
                          and W._text_cover(v, lines) >= 0.15 for f in frames)]
    raw = W._raster_rects(page, all_tabs, lines) + vec + grid
    raw = [r for r in raw if not W._mostly_inside(r, all_tabs, 0.5)]
    merged = W._merge_overlaps(raw) if raw else []
    out = []
    PW, PH = page.rect.width, page.rect.height
    for r in merged:
        if r.height > BIG_H_FRAC * PH and r.width > BIG_W_FRAC * PW:
            continue                      # phiếu tô dạng ảnh chụp / ảnh bìa (nửa trang)
        try:
            inner = page.get_textbox(r) or ''
        except Exception:
            inner = ''
        if _NOT_FIGURE_RE.search(inner):
            continue                      # phiếu tô trắc nghiệm / khung thông tin thí sinh
        if not_figure_reason(page, r):
            continue                      # bảng Đúng-Sai đã thành chữ / ảnh thương hiệu
        out.append(r)
    return out


def page_tables(page, extra_tables=()) -> list:
    """Mọi vùng bảng của trang (để khung cắt hình không lấn vào)."""
    from core import pdf_word_figures as W
    try:
        tabs, _ = W._table_rects(page)
    except Exception:
        tabs = []
    return list(tabs) + [fitz.Rect(t) for t in extra_tables or ()]


def page_figures(page, rows: List[dict], extra_tables=()) -> List[dict]:
    """Hình của 1 trang theo C1–C4 + chủ sở hữu theo G1–G4.
    rows: hàng chữ của trang (định dạng chung, thứ tự đọc).
    → [{'rect', 'png' (bytes), 'row' (chỉ số hàng đích | None = câu dở trang trước),
        'option': chữ cái | None}] theo thứ tự (y, x)."""
    from core import pdf_word_figures as W
    if fitz is None:
        return []
    rects = figure_rects(page, extra_tables)
    if not rects:
        return []
    W_, H_ = page.rect.width, page.rect.height
    avoid = page_tables(page, extra_tables)
    anchors = {i for i, r in enumerate(rows) if is_anchor_text(r['text'])}

    # C3 — hình phương án: ≥ 2 hình cùng câu, mỗi hình 1 nhãn khác nhau
    labels = _option_labels(page)
    info = []
    for r in rects:
        lb = _label_for(r, labels) if labels else None
        info.append({'rect': r, 'owner': owner_row(r, rows, W_, anchors, H_), 'label': lb})
    by_owner: dict = {}
    for k, it in enumerate(info):
        if it['label'] is not None:
            by_owner.setdefault(it['owner'], []).append(k)
    opt_idx = set()
    for owner, ks in by_owner.items():
        letters = {info[k]['label']['letter'] for k in ks}
        if len(ks) >= 2 and len(letters) == len(ks):
            opt_idx.update(ks)

    out = []
    for k in sorted(opt_idx):
        it = info[k]
        row = _row_of(it['label']['rect'], rows)
        png = crop_png(page, it['rect'], avoid=avoid)
        if png is None:
            continue
        out.append({'rect': it['rect'], 'png': png,
                    'row': row if row is not None else it['owner'],
                    'option': it['label']['letter'] if row is not None else None})

    # Hình còn lại: gộp CÙNG HÀNG (H.1 … H.4) rồi xét chủ sở hữu lần nữa
    rest = [info[k]['rect'] for k in range(len(info)) if k not in opt_idx]
    if rest:
        lines = W._page_lines(page)
        for r in W._group_rows(rest, lines):
            png = crop_png(page, r, avoid=avoid)
            if png is None:
                continue
            out.append({'rect': r, 'png': png, 'row': owner_row(r, rows, W_, anchors, H_),
                        'option': None})
    out.sort(key=lambda f: (f['rect'].y0, f['rect'].x0))
    return out


# ── G5: ghép câu AI ↔ câu đọc lớp chữ theo thứ tự + độ giống chữ ───────────

_LATEX_CMD_RE = re.compile(r'\\[A-Za-z]+')


def norm_text(s: str, n: int = 80) -> str:
    s = unicodedata.normalize('NFC', s or '')
    s = _LATEX_CMD_RE.sub(' ', s)
    s = s.casefold()
    s = re.sub(r'[^\w]+', ' ', s).replace('_', ' ')
    s = re.sub(r'\s+', ' ', s).strip()
    # bỏ nhãn đầu câu "câu 5" — so phần nội dung
    s = re.sub(r'^(?:câu|bài)\s*\d+\s*', '', s)
    return s[:n]


def align_order(a: List[tuple], b: List[tuple], min_sim: float = 0.45) -> dict:
    """Ghép 2 dãy câu CÙNG thứ tự đọc (a = kết quả AI, b = bản đọc lớp chữ), mỗi
    phần tử (số câu, chữ chuẩn hoá). Quy hoạch động kiểu LCS có trọng số: giữ thứ
    tự, mỗi câu ghép tối đa 1 câu, điểm = độ giống chữ (+0,15 nếu trùng số câu).
    → {chỉ số a: chỉ số b}."""
    from difflib import SequenceMatcher
    n, m = len(a), len(b)
    if not n or not m:
        return {}
    win = max(12, int(0.25 * max(n, m)))
    sim: dict = {}
    for i in range(n):
        ci = i * m / n
        for j in range(max(0, int(ci) - win), min(m, int(ci) + win + 1)):
            ta, tb = a[i][1], b[j][1]
            if not ta or not tb:
                continue
            sm = SequenceMatcher(None, ta, tb, autojunk=False)
            if sm.real_quick_ratio() < min_sim or sm.quick_ratio() < min_sim:
                continue
            r = sm.ratio()
            if r >= min_sim:
                sim[(i, j)] = r + (0.15 if a[i][0] == b[j][0] else 0.0)
    # DP
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        row, nxt = dp[i], dp[i + 1]
        for j in range(m - 1, -1, -1):
            best = max(nxt[j], row[j + 1])
            s = sim.get((i, j))
            if s is not None and s + nxt[j + 1] > best:
                best = s + nxt[j + 1]
            row[j] = best
    out, i, j = {}, 0, 0
    while i < n and j < m:
        s = sim.get((i, j))
        if s is not None and abs(dp[i][j] - (s + dp[i + 1][j + 1])) < 1e-9:
            out[i] = j
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            i += 1
        else:
            j += 1
    return out
