"""Phát hiện & cắt HÌNH VẼ VECTƠ (đồ thị, sơ đồ) trong PDF ra ảnh PNG.

Bối cảnh: đề thi soạn bằng Word/LaTeX vẽ đồ thị bằng **đường vẽ vectơ** (paths),
KHÔNG phải ảnh bitmap nhúng → `page.get_images()` trả rỗng → hình bị mất khi
import. Module này gom các nét vẽ thành cụm (cluster), lọc bỏ khung trang /
gạch chân / bảng / đoạn văn đóng khung, rồi render từng cụm còn lại ra PNG.

Chỉ phụ thuộc: PyMuPDF (fitz) + stdlib. Không sửa file nào khác.
"""

from __future__ import annotations

from typing import Any, Iterable, List, Optional, Sequence, Tuple

try:  # fitz là bắt buộc, nhưng không được để lỗi import làm chết app
    import fitz  # type: ignore
except Exception:  # pragma: no cover
    fitz = None  # type: ignore


__all__ = ['extract_vector_figures', 'figure_anchor_line']

Box = Tuple[float, float, float, float]


# ── Tiện ích hình học (dùng tuple thay fitz.Rect để tránh bẫy "empty rect") ──
# LƯU Ý: fitz.Rect.intersects() trả False với rect suy biến (đường thẳng ngang
# có height = 0) → mọi phép giao/hợp ở đây tự cài bằng tuple số thực.

def _as_box(obj: Any) -> Optional[Box]:
    """Chuẩn hoá về (x0, y0, x1, y1). Nhận fitz.Rect, tuple/list 4 số,
    hoặc dict (khoá x0/y0/x1/y1, hoặc 'bbox', hoặc kiểu line dict của importer
    với 'x'/'x1'/'y')."""
    if obj is None:
        return None
    try:
        if isinstance(obj, dict):
            if 'bbox' in obj and obj['bbox'] is not None:
                return _as_box(obj['bbox'])
            if 'rect' in obj and obj['rect'] is not None:
                return _as_box(obj['rect'])
            if 'x0' in obj:
                return (float(obj['x0']), float(obj['y0']),
                        float(obj['x1']), float(obj['y1']))
            if 'x' in obj and 'y' in obj:
                x0 = float(obj.get('x', 0.0))
                x1 = float(obj.get('x1', x0))
                yc = float(obj.get('y', 0.0))
                h = float(obj.get('h', obj.get('height', 0.0)) or 0.0)
                y0 = float(obj['y0']) if 'y0' in obj else yc - h / 2.0
                y1 = float(obj['y1']) if 'y1' in obj else yc + h / 2.0
                return (x0, y0, x1, y1)
            return None
        # fitz.Rect / IRect / Quad-like
        if hasattr(obj, 'x0') and hasattr(obj, 'y1'):
            return (float(obj.x0), float(obj.y0), float(obj.x1), float(obj.y1))
        seq = list(obj)
        if len(seq) >= 4:
            return (float(seq[0]), float(seq[1]), float(seq[2]), float(seq[3]))
    except Exception:
        return None
    return None


def _norm(b: Box) -> Box:
    x0, y0, x1, y1 = b
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    return (x0, y0, x1, y1)


def _union(a: Box, b: Box) -> Box:
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def _area(b: Box) -> float:
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def _inter_area(a: Box, b: Box) -> float:
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return (w * h) if (w > 0 and h > 0) else 0.0


def _gap_xy(a: Box, b: Box) -> Tuple[float, float]:
    """Khoảng hở theo trục X và Y (0 nếu chồng nhau trên trục đó)."""
    gx = max(0.0, max(a[0], b[0]) - min(a[2], b[2]))
    gy = max(0.0, max(a[1], b[1]) - min(a[3], b[3]))
    return gx, gy


def _v_overlap_ratio(a: Box, b: Box) -> float:
    """Tỉ lệ chồng lấn theo phương DỌC so với chiều cao nhỏ hơn."""
    ov = min(a[3], b[3]) - max(a[1], b[1])
    if ov <= 0:
        return 0.0
    hmin = min(a[3] - a[1], b[3] - b[1])
    if hmin <= 0:
        return 1.0
    return ov / hmin


# ── Nhận diện CHỮ VẼ THÀNH ĐƯỜNG (glyph outline) ─────────────────────────
# Nhiều PDF đề thi (bản in ra PDF / chuyển từ ảnh) vẽ CHỮ bằng đường vectơ chứ
# không dùng font → mỗi con chữ là 1 path nhỏ dạng FILL. Cả đoạn văn khi đó gộp
# thành một "cụm" to đùng và bị nhầm là hình vẽ (đã gặp thật: 1692/1730 nét là
# glyph 3-12pt). Dấu hiệu: RẤT NHIỀU nét, gần như toàn bộ đều bé, không có nét
# dài làm khung/trục. Đồ thị thật luôn có trục/đường cong dài (nét lớn).
# Đo thực tế trên đề "text-as-outline": dải chữ n_rect=119..1335, tỉ lệ nét bé
# 0.95–0.99; còn đồ thị/sơ đồ thật chỉ 8–40 nét và LUÔN có trục/đường dài
# (tỉ lệ nét bé tụt hẳn xuống). Nên chốt: rất nhiều nét + gần như toàn nét bé.
_TINY_PT = 12.0           # nét "bé" = cả 2 chiều < 12pt (cỡ một con chữ)
_OUTLINE_MIN_RECTS = 60   # dưới ngưỡng này mẫu quá nhỏ, không đủ căn cứ
_OUTLINE_TINY_FRAC = 0.90


def _looks_like_text_outline(n_rect: int, n_tiny: int) -> bool:
    if n_rect < _OUTLINE_MIN_RECTS:
        return False
    return (n_tiny / float(n_rect)) >= _OUTLINE_TINY_FRAC


# ── Nét MỜ / VÔ HÌNH (watermark, chữ chìm) ───────────────────────────────
# Watermark "TÀI LIỆU..." chạy chéo cả trang: nếu tính vào cụm thì nó NỐI mọi
# hình rời rạc thành một khối to (đã gặp: 3 hình thật + văn bản dính làm một).
# Đo thực tế: watermark là fill đen `fill_opacity=0.10`, hoặc xám 0.75
# `fill_opacity=0.50` → độ sáng khi chồng lên nền trắng ≈ 0.88-0.90. Hình thật
# đậm hơn hẳn (nét đen ≈ 0, nền xanh nhạt của hình ≈ 0.82).
_LIGHT_CUTOFF = 0.85      # sáng hơn mức này (trên nền trắng) = coi như vô hình


def _luma(c) -> float:
    try:
        if not c:
            return 0.0
        v = list(c)
        if len(v) >= 3:
            return 0.2126 * float(v[0]) + 0.7152 * float(v[1]) + 0.0722 * float(v[2])
        return float(v[0])
    except Exception:
        return 0.0


def _is_faint(d) -> bool:
    """True nếu nét vẽ gần như không nhìn thấy trên nền trắng."""
    try:
        if not isinstance(d, dict):
            return False
        best = 1.0          # càng nhỏ càng đậm
        seen = False
        for ck, ok in (('color', 'stroke_opacity'), ('fill', 'fill_opacity')):
            c = d.get(ck)
            if not c:
                continue
            seen = True
            op = d.get(ok)
            op = 1.0 if op is None else max(0.0, min(1.0, float(op)))
            best = min(best, _luma(c) * op + (1.0 - op))   # trộn với nền trắng
        return seen and best >= _LIGHT_CUTOFF
    except Exception:
        return False


# ── Hình đơn giản vẽ bằng VÀI NÉT (thanh và các lực, tường và dây treo) ──────
# 02/01/2027: đề moment lực mất hình Câu 23 (thanh 114 pt, ba lực, cao 21 pt) và Câu 4 (tường gạch chéo, thanh, dây: 50 × 25 pt, chỉ 3 nét
# dài) vì bộ lọc đòi hình cao và rộng ≥ 40 pt, ≥ 4 nét. Hình loại này được nhận khi có nét CHÉO / cong / mũi tên đi với một nét dài,
# và không phải chữ, công thức, khung, gạch phân số.
_NHO_DAI, _NHO_HEP = 40.0, 12.0      # pt: cạnh dài, cạnh ngắn nhỏ nhất của hình đơn giản


def _net(d, box: Box) -> dict:
    """Đặc điểm một nét vẽ: cheo (độ dài đoạn chéo lớn nhất), cong, mui (đầu mũi tên tô đặc), chu (giống con chữ vẽ bằng nét), dai."""
    w, h = box[2] - box[0], box[3] - box[1]
    cheo = cong = doan = 0.0
    try:
        for it in d.get('items') or []:
            if it[0] == 'l':
                dx, dy = abs(it[1].x - it[2].x), abs(it[1].y - it[2].y)
                doan += 1
                if dx > 2.0 and dy > 2.0:
                    cheo = max(cheo, (dx * dx + dy * dy) ** 0.5)
            elif it[0] == 'c':
                cong += 1
            elif it[0] == 'qu':
                doan += 4
    except Exception:
        pass
    to = bool(d.get('fill')) and max(w, h) <= 16.0
    return {'box': box, 'dai': max(w, h), 'cheo': cheo, 'cong': cong, 'mui': to and not cong and cheo > 0 and 2 <= doan <= 9,
            'chu': to and (cong >= 2 or doan > 9) and max(w, h) < _TINY_PT + 2}


def _hinh_vai_net(box: Box, net: list, vun: list, chu: list) -> bool:
    """Cụm nét nhỏ này có phải một hình đơn giản không. vun: gạch CHÉO < 3 pt (mặt tường, mặt đất); chu: khung từng từ trên trang.
    Chỉ toàn nét ngang, nét dọc là khung, ô điền đáp án, mẩu bảng (viền bảng của Word còn kèm các chấm vuông ở góc): không phải hình."""
    w, h = box[2] - box[0], box[3] - box[1]
    if max(w, h) < _NHO_DAI or min(w, h) < _NHO_HEP:
        return False
    n_vun = sum(1 for v in vun if v[0] >= box[0] - 3 and v[2] <= box[2] + 3 and v[1] >= box[1] - 3 and v[3] <= box[3] + 3)
    if sum(1 for x in net if x['chu']) > 1 or not any(x['dai'] >= 20.0 for x in net):
        return False
    cheo = max((x['cheo'] for x in net if not x['chu']), default=0.0)
    if len(net) + n_vun < 4 and not (len(net) >= 3 and cheo >= 20.0):
        return False
    if not (cheo >= 8.0 or any(x['mui'] for x in net) or any(x['cong'] and not x['chu'] and x['dai'] >= 8.0 for x in net) or n_vun >= 6):
        return False
    if h <= 48 and not n_vun and not any(x['mui'] or x['cong'] and not x['chu'] for x in net):
        for g in net:                      # dấu căn vẽ bằng nhiều nét: gạch trên nối vào đầu trên của nét chéo, chữ nằm dưới gạch ấy
            a = g['box']
            if a[3] - a[1] < 3.0 and a[2] - a[0] >= 10.0 and any(x['cheo'] >= 8.0 and abs(x['box'][2] - a[0]) < 3.0 and abs(x['box'][1] - a[1]) < 3.0 for x in net) \
                    and any(a[0] <= (c[0] + c[2]) / 2 <= a[2] and a[1] - 1 <= (c[1] + c[3]) / 2 <= box[3] + 2 for c in chu):
                return False
    phu = sum(_inter_area(box, c) for c in chu)
    return phu <= 0.18 * _area(box)        # chữ nằm kín bên trong: công thức có căn, khung chữ


# ── Hàm chính ────────────────────────────────────────────────────────────

_RULE_W_FRAC = 0.45       # đường ngang dài ≥ 45 % trang và có ≥ 1 đường nữa thẳng hàng với nó
_RULE_W_ONE = 0.80        # một đường ngang lẻ dài ≥ 80 % trang
_BAR_W = 6.0              # vạch dọc mảnh ở mép trái cột chữ


def _layout_lines(prims, page_w: float, text_lines) -> set:
    """Chỉ số các nét DÀN TRANG, không phải hình vẽ: hàng kẻ chấm cho học sinh ghi bài, gạch dưới
    tiêu đề / đầu trang, vạch màu bên trái khối ví dụ. Chúng nằm sát nhau nên gộp thành một "hình"
    to bằng nửa trang, nuốt cả hình thật lẫn đề của 2 câu (đề Bài 16 của Thầy, 26/12/2026).
    Hình thật cũng có khi là các đường ngang song song (mức năng lượng, đường sức từ đều): chúng đứng
    giữa trang và có mũi tên / dây dẫn chạm vào → giữ. Trục tung sát lề trái chạm trục hoành → giữ."""
    doc = [b for b, _n, _t in prims if b[2] - b[0] < 3.0 and b[3] - b[1] >= 8.0]

    def vien_bang(b) -> bool:             # có nét dọc ở CẢ hai đầu: viền khung / bảng, để nguyên
        return all(any(abs(v[0] - x) < 3.0 and v[1] - 3.0 <= b[1] <= v[3] + 3.0 for v in doc) for x in (b[0], b[2]))
    ngang = [(k, b) for k, (b, _n, _t) in enumerate(prims)
             if b[3] - b[1] < 3.0 and b[2] - b[0] >= _RULE_W_FRAC * page_w and not vien_bang(b)]
    dai = [t for t in text_lines if t[2] - t[0] > 0.3 * page_w]
    le, ri = (min(t[0] for t in dai), max(t[2] for t in dai)) if dai else (0.0, page_w)
    la_ngang = {k for k, _b in ngang}
    vach = {k for k, (b, _n, _t) in enumerate(prims) if k not in la_ngang
            and 1.2 <= b[2] - b[0] <= _BAR_W and b[3] - b[1] >= 12.0 and b[2] <= le + 2.0} if dai else set()
    khac = [b for k, (b, _n, _t) in enumerate(prims) if k not in la_ngang and k not in vach]

    def cham(b) -> bool:                  # có nét vẽ khác chạm vào
        return any(p[0] <= b[2] + 1.0 and p[2] >= b[0] - 1.0 and p[1] <= b[3] + 1.0 and p[3] >= b[1] - 1.0 for p in khac)

    def thang_hang(b, c) -> bool:
        return abs(c[0] - b[0]) < 2.5 and abs(c[2] - b[2]) < 2.5
    bo = set()
    for k, b in ngang:
        if b[2] - b[0] >= _RULE_W_ONE * page_w:
            bo.add(k)
            continue
        nhom = [c for j, c in ngang if thang_hang(b, c)]
        if not any(abs(c[1] - b[1]) > 6.0 for c in nhom):
            continue
        if (b[0] <= le + 15.0 and b[2] >= ri - 15.0) or not any(cham(c) for c in nhom):
            bo.add(k)
    return bo | {k for k in vach if not cham(prims[k][0])}


def extract_vector_figures(page, table_rects=(), text_lines=None, zoom=3.0,
                           min_size=40.0, min_paths=4, max_area_frac=0.60,
                           gap=6.0, pad=2.0, drop_text_outlines=True,
                           drop_faint=True):
    """Tìm các vùng HÌNH VẼ VECTƠ trên `page` và render ra PNG.

    Trả về list dict: {'rect': fitz.Rect, 'png': bytes, 'n_paths': int,
                       'row': int, 'col': int}
    sắp xếp theo (row, col) — trên xuống dưới, rồi trái sang phải
    (một "row" là cụm các hình có dải Y chồng nhau ≥ 50%).

    `drop_text_outlines`: loại cụm là CHỮ VẼ THÀNH ĐƯỜNG (glyph outline) — xem
    _looks_like_text_outline. Đặt False để tắt (trả đúng thuật toán gốc).

    Không bao giờ raise: mọi lỗi → trả [].
    """
    out: List[dict] = []
    if page is None or fitz is None:
        return out
    try:
        page_rect = _as_box(page.rect) or (0.0, 0.0, 595.0, 842.0)
        page_area = max(_area(page_rect), 1e-6)

        # ── 1. Thu các nét vẽ ────────────────────────────────────────
        try:
            drawings = page.get_drawings() or []
        except Exception:
            drawings = []

        prims: List[Tuple[Box, int, int]] = []   # (bbox, số primitive, là nét bé?)
        net: List[dict] = []                     # đặc điểm từng nét, cùng thứ tự với prims
        vun: List[Box] = []                      # gạch chéo cụt < 3 pt
        for d in drawings:
            try:
                box = _as_box(d.get('rect') if isinstance(d, dict) else getattr(d, 'rect', None))
            except Exception:
                box = None
            if box is None:
                continue
            box = _norm(box)
            w, h = box[2] - box[0], box[3] - box[1]
            # bỏ chấm/điểm nhỏ (cả 2 chiều đều bé) — GIỮ đường mảnh (trục toạ độ)
            if w < 3.0 and h < 3.0:
                if w > 0.8 and h > 0.8 and isinstance(d, dict) and len(d.get('items') or []) == 1 and d['items'][0][0] == 'l':
                    vun.append(box)            # gạch chéo cụt
                continue
            # bỏ nét mờ/vô hình (watermark) — nếu không nó nối các hình lại làm một
            if drop_faint and isinstance(d, dict) and _is_faint(d):
                continue
            # KHUNG TRANG / clip path to bằng cả trang: phải loại NGAY (trước khi
            # gộp cụm) vì bbox của nó bao trùm mọi hình → gộp vào là mất sạch hình.
            if _area(box) > max_area_frac * page_area:
                continue
            try:
                items = d.get('items') if isinstance(d, dict) else None
                n = len(items) if items else 0
            except Exception:
                n = 0
            tiny = 1 if max(w, h) < _TINY_PT else 0
            prims.append((box, max(1, n), tiny))
            net.append(_net(d, box) if isinstance(d, dict) else {'box': box, 'dai': max(w, h), 'cheo': 0.0, 'cong': 0, 'mui': False, 'chu': False})

        bo = _layout_lines(prims, page_rect[2] - page_rect[0],
                           [t for t in (_as_box(t) for t in (text_lines or ())) if t])
        if bo:
            net = [x for k, x in enumerate(net) if k not in bo]
            prims = [p for k, p in enumerate(prims) if k not in bo]
        if not prims:
            return out

        # ── 2. Gộp cụm tham lam (fixpoint, tối đa 20 lượt) ───────────
        #    cluster = [bbox, n_primitive, n_rect, n_rect_bé, các nét]
        clusters: List[List[Any]] = [[b, n, 1, t, [x]] for (b, n, t), x in zip(prims, net)]
        for _ in range(20):
            merged_any = False
            i = 0
            while i < len(clusters):
                j = i + 1
                while j < len(clusters):
                    a, b = clusters[i][0], clusters[j][0]
                    gx, gy = _gap_xy(a, b)
                    if gx <= gap and gy <= gap:      # giao nhau HOẶC hở ≤ gap cả 2 trục
                        clusters[i][0] = _union(a, b)
                        clusters[i][1] += clusters[j][1]
                        clusters[i][2] += clusters[j][2]
                        clusters[i][3] += clusters[j][3]
                        clusters[i][4] += clusters[j][4]
                        clusters.pop(j)
                        merged_any = True
                    else:
                        j += 1
                i += 1
            if not merged_any:
                break

        # ── 3. Lọc cụm ───────────────────────────────────────────────
        tabs = [t for t in (_as_box(t) for t in (table_rects or ())) if t]
        tlines = [t for t in (_as_box(t) for t in (text_lines or ())) if t]

        keep: List[Tuple[Box, int]] = []
        nho: set = set()                       # hình đơn giản (_hinh_vai_net)
        tu: Optional[list] = None              # khung từng từ, chỉ lấy khi cần
        for box, n, n_rect, n_tiny, cac in clusters:
            w, h = box[2] - box[0], box[3] - box[1]
            if n < min_paths or w < min_size or h < min_size:
                # gạch chân / đường kẻ lẻ — trừ hình đơn giản vẽ bằng vài nét
                if max(w, h) < _NHO_DAI or min(w, h) < _NHO_HEP:
                    continue
                if tu is None:
                    tu = [x[:4] for x in page.get_text('words')]
                if not _hinh_vai_net(box, cac, vun, tu):
                    continue
                nho.add(box)
            a = _area(box)
            if a > max_area_frac * page_area:
                continue                       # khung viền trang
            if any(_inter_area(box, t) >= 0.5 * a for t in tabs):
                continue                       # đã xử lý như BẢNG
            if tlines and a > 0:
                cov = sum(_inter_area(box, t) for t in tlines)
                if min(cov, a) / a >= 0.60:
                    continue                   # đoạn văn đóng khung, không phải hình
            if drop_text_outlines and _looks_like_text_outline(n_rect, n_tiny):
                continue                       # chữ vẽ thành đường, không phải hình
            keep.append((box, n))

        if not keep:
            return out

        # ── 4. Sắp xếp theo hàng / cột rồi render PNG ────────────────
        keep.sort(key=lambda kv: (kv[0][1], kv[0][0]))
        rows: List[List[Tuple[Box, int]]] = []
        for item in keep:
            placed = False
            for row in rows:
                if any(_v_overlap_ratio(item[0], m[0]) >= 0.5 for m in row):
                    row.append(item)
                    placed = True
                    break
            if not placed:
                rows.append([item])
        rows.sort(key=lambda r: min(m[0][1] for m in r))

        for ri, row in enumerate(rows):
            row.sort(key=lambda kv: kv[0][0])
            for ci, (box, n) in enumerate(row):
                clip = fitz.Rect(max(box[0] - pad, page_rect[0]),
                                 max(box[1] - pad, page_rect[1]),
                                 min(box[2] + pad, page_rect[2]),
                                 min(box[3] + pad, page_rect[3]))
                try:
                    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom),
                                          clip=clip, alpha=False)
                    png = pix.tobytes('png')
                except Exception:
                    continue
                if not png:
                    continue
                out.append({'rect': fitz.Rect(box[0], box[1], box[2], box[3]),
                            'png': png, 'n_paths': int(n), 'nho': box in nho,
                            'row': ri, 'col': ci})
        return out
    except Exception:
        return []


def figure_anchor_line(rect, text_lines):
    """Chọn DÒNG TEXT làm mỏ neo cho một hình.

    `text_lines`: list dict kiểu importer — khoá 'y' (tâm dòng), 'x', 'x1', 'text'
    (cũng chấp nhận fitz.Rect / tuple 4 số).

    Ưu tiên: dòng gần nhất NẰM TRÊN đỉnh hình (y <= rect.y0) và có chồng lấn
    ngang với hình; nếu không có → dòng trên gần nhất; nếu không có nữa →
    dòng gần nhất theo |y - tâm hình|. Trả None khi text_lines rỗng.
    """
    try:
        if not text_lines:
            return None
        rb = _as_box(rect)
        if rb is None:
            return None
        rb = _norm(rb)
        rcy = (rb[1] + rb[3]) / 2.0

        info = []   # (idx, y_centre, x0, x1)
        for i, ln in enumerate(text_lines):
            y = x0 = x1 = None
            if isinstance(ln, dict):
                if 'y' in ln:
                    try:
                        y = float(ln['y'])
                    except Exception:
                        y = None
                try:
                    if 'x' in ln:
                        x0 = float(ln['x'])
                    if 'x1' in ln:
                        x1 = float(ln['x1'])
                except Exception:
                    pass
            if y is None or x0 is None:
                b = _as_box(ln)
                if b is None:
                    continue
                b = _norm(b)
                if y is None:
                    y = (b[1] + b[3]) / 2.0
                if x0 is None:
                    x0 = b[0]
                if x1 is None:
                    x1 = b[2]
            if x1 is None:
                x1 = x0
            info.append((i, float(y), float(x0), float(x1)))

        if not info:
            return None

        above = [t for t in info if t[1] <= rb[1]]
        if above:
            over = [t for t in above if t[3] > rb[0] and t[2] < rb[2]]
            pool = over or above
            # gần nhất từ trên xuống = y lớn nhất
            best = max(pool, key=lambda t: (t[1], -abs(t[1] - rb[1])))
            return best[0]
        return min(info, key=lambda t: abs(t[1] - rcy))[0]
    except Exception:
        return None
