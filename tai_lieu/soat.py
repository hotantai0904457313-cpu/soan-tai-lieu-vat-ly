# -*- coding: utf-8 -*-
"""BỘ SOÁT bộ ba file (bản gốc · Bản HS · Bản GV) theo các bất biến ở mục 7 của
docs/KE-HOACH-BO-SKILL-TAI-LIEU.md. Không sửa gì — chỉ trả danh sách vi phạm (rỗng = sạch).

S1  Bản HS: không còn đoạn chỉ-GV; không còn chữ nào của lời giải / đáp án.
S2  Số dòng chấm dưới mỗi câu = đúng N đã đặt (N = 0 → không có dòng nào).
S3  Bản GV: đủ mọi đoạn lời giải của bản gốc, đúng thứ tự; không còn dòng chấm / ô đáp án / dòng họ tên.
S4  Logo in chìm có ở mọi trang (mọi phần của file đều trỏ tới header có ảnh nằm sau chữ).
S5  Thứ tự và số câu của 3 bản giống hệt nhau; số hình ở các đoạn dùng chung bằng nhau.
S6  Công thức: dấu $ đủ cặp; cổng chất lượng công thức của app (page_gate) sạch.
S7  Lề: trái / phải 1 cm, trên / dưới 0,5 cm, khổ A4.
S8  Mức độ in trên câu giống nhau ở Bản HS và Bản GV.
Riêng đường Word có sẵn (soat_giu_nguyen — so với FILE NGUỒN bằng "dấu vân tay" từng công thức, từng hình):
S9  Mọi công thức và hình của file nguồn đều có chỗ: đã vào một câu / tiêu đề / lời dẫn, hoặc nằm trong danh sách bỏ có lí do.
S10 Bản gốc, Bản HS, Bản GV có đúng những công thức và hình phải có, đúng câu, đúng thứ tự; Bản HS không có cái nào của
    lời giải (kể cả trong ruột gói file).
S11 Không mất chữ: mọi từ của file nguồn đều có trong bản gốc hoặc trong danh sách bỏ.
"""
import re
import unicodedata

from docx import Document as DocxDoc
from docx.oxml.ns import qn

from . import mau
from .tach import ten_kieu, kieu_cua, loai_doan, chu_doan, _chuan

_HINH = qn('w:drawing')
_NHAN = re.compile(r'^(Câu|Ví dụ|Bài)\s+(\d+(?:\.\d+)?)((?:\s*\((?:NB|TH|VD|VDC)\))?)')
_MUC_Y = re.compile(r'^([a-d])\)\s*\((NB|TH|VD|VDC)\)')
_DAP_AN_LO = re.compile(r'Đáp án:\s*(?:[A-D]\s*\.|[a-d]\)\s*(?:Đúng|Sai|Đ|S)(?![\wÀ-ỹ])|[-−]?\d)')


def doc_doan(duong: str) -> dict:
    """Đọc ngược một file: [{'kieu', 'loai', 'chu', 'hinh'}] theo thứ tự + thông tin trang."""
    d = DocxDoc(duong)
    tk = ten_kieu(d)
    doan = []
    for p in d.element.body.iter(qn('w:p')):
        loai, cach = loai_doan(p, tk)
        doan.append({'kieu': kieu_cua(p, tk), 'loai': loai, 'cach': cach,
                     'chu': unicodedata.normalize('NFC', chu_doan(p)),
                     'hinh': sum(1 for _ in p.iter(_HINH))})
    phan = []
    for s in d.sections:
        hdr = s.header._element
        chim = any(a.get('behindDoc') == '1' for a in hdr.iter(
            '{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}anchor'))
        phan.append({'rong': s.page_width.mm, 'cao': s.page_height.mm, 'trai': s.left_margin.mm,
                     'phai': s.right_margin.mm, 'tren': s.top_margin.mm, 'duoi': s.bottom_margin.mm,
                     'dau': s.header_distance.mm, 'chan': s.footer_distance.mm, 'logo_chim': chim,
                     'chu_dau': ' '.join(chu_doan(p) for p in hdr.iter(qn('w:p'))).strip(),
                     'chu_chan': ' '.join(chu_doan(p) for p in s.footer._element.iter(qn('w:p'))).strip()})
    return {'doan': doan, 'phan': phan, 'ten_kieu': set(tk.values())}


def _cac_cau(doan: list) -> list:
    """[(nhãn 'Câu 3', mức in ở nhãn, số dòng chấm, {ý: mức})] theo thứ tự."""
    k_cau, k_dc, k_y = _chuan(mau.K_CAU), _chuan(mau.K_DONG_CHAM), _chuan(mau.K_Y)
    ra = []
    for x in doan:
        if x['kieu'] == k_cau:
            m = _NHAN.match(x['chu'].strip())
            ra.append([f'{m.group(1)} {m.group(2)}' if m else x['chu'][:14],
                       re.sub(r'[\s()]', '', m.group(3)) if m else '', 0, {}])
        elif ra and x['kieu'] == k_dc:
            ra[-1][2] += 1
        elif ra and x['kieu'] == k_y:
            m = _MUC_Y.match(x['chu'].strip())
            if m:
                ra[-1][3][m.group(1)] = m.group(2)
    return [tuple(r) for r in ra]


def soat_bo_ba(goc: str, hs: str, gv: str, chi_tiet: list = None, cong_thuc: bool = True) -> list:
    """→ danh sách chuỗi vi phạm. chi_tiet = báo cáo['chi_tiet'] của dung_tai_lieu (để soát S2 theo N)."""
    loi = []
    G, H, V = doc_doan(goc), doc_doan(hs), doc_doan(gv)

    # S1
    n = sum(1 for x in H['doan'] if x['loai'] == 'gv')
    if n:
        loi.append(f'S1: Bản HS còn {n} đoạn chỉ dành cho giáo viên')
    chu_hs = '\n'.join(x['chu'] for x in H['doan'])
    lg = [x['chu'].strip() for x in G['doan'] if x['loai'] == 'gv' and len(x['chu'].strip()) >= 15]
    # lời giải nhắc lại nguyên văn một dòng của đề ("a) …", tên công thức) không phải là lộ
    chung = '\n'.join(x['chu'] for x in G['doan'] if x['loai'] is None)
    lo = [t for t in lg if t in chu_hs and t not in chung]
    if lo:
        loi.append(f'S1: Bản HS còn chữ của {len(lo)} đoạn lời giải, vd: {lo[0][:60]!r}')
    for x in H['doan']:
        t = x['chu'].strip()
        if t.startswith('Lời giải.') or _DAP_AN_LO.search(t):
            loi.append(f'S1: Bản HS lộ lời giải / đáp án: {t[:60]!r}')
            break

    from .kho_word import anh_thua
    thua = anh_thua(DocxDoc(hs))
    if thua:
        loi.append(f'S1: ruột file Bản HS còn {thua} hình / công thức mà trang in không dùng (hình của lời giải)')

    # S3
    n = sum(1 for x in V['doan'] if x['loai'] == 'hs')
    if n:
        loi.append(f'S3: Bản GV còn {n} đoạn chỉ dành cho học sinh')
    lg_goc = [x['chu'] for x in G['doan'] if x['loai'] == 'gv']
    lg_gv = [x['chu'] for x in V['doan'] if x['loai'] == 'gv']
    if lg_goc != lg_gv:
        loi.append(f'S3: Bản GV có {len(lg_gv)} đoạn lời giải / đáp án, bản gốc có {len(lg_goc)} (hoặc lệch thứ tự)')

    # S2 + S5 + S8
    cg, ch, cv = _cac_cau(G['doan']), _cac_cau(H['doan']), _cac_cau(V['doan'])
    if [c[0] for c in cg] != [c[0] for c in ch] or [c[0] for c in cg] != [c[0] for c in cv]:
        loi.append(f'S5: thứ tự / số câu lệch nhau — gốc {len(cg)}, HS {len(ch)}, GV {len(cv)}')
    if [(c[0], c[2]) for c in cg] != [(c[0], c[2]) for c in ch]:
        loi.append('S2: số dòng chấm của Bản HS khác bản gốc')
    if any(c[2] for c in cv):
        loi.append('S3: Bản GV còn dòng chấm')
    if chi_tiet is not None:
        mong = [(c['nhan'], c['so_dong']) for c in chi_tiet]
        co = [(c[0], c[2]) for c in ch]
        if mong != co:
            sai = [f'{a[0]}: đặt {a[1]}, có {b[1]}' for a, b in zip(mong, co) if a != b][:4]
            loi.append('S2: số dòng chấm không đúng N đã đặt — ' + ('; '.join(sai) or f'{len(mong)} ≠ {len(co)} câu'))
    if [(c[0], c[1], c[3]) for c in ch] != [(c[0], c[1], c[3]) for c in cv]:
        loi.append('S8: mức độ in ở Bản HS và Bản GV khác nhau')
    hinh = [sum(x['hinh'] for x in F['doan'] if x['loai'] is None) for F in (G, H, V)]
    if len(set(hinh)) != 1:
        loi.append(f'S5: số hình ở phần dùng chung lệch nhau — gốc {hinh[0]}, HS {hinh[1]}, GV {hinh[2]}')

    # S4 + S7
    co_chim = any(p['logo_chim'] for p in G['phan'])
    for ten, F in (('bản gốc', G), ('Bản HS', H), ('Bản GV', V)):
        for i, p in enumerate(F['phan'], 1):
            if co_chim and not p['logo_chim']:
                loi.append(f'S4: {ten} phần {i} không có logo in chìm')
            if mau.TEN_LOP not in p['chu_dau'] or 'VẬT LÍ' not in p['chu_dau']:
                loi.append(f'S4: {ten} phần {i} thiếu chữ đầu trang')
            sai = [k for k, v in (('rong', mau.TRANG_RONG_MM), ('cao', mau.TRANG_CAO_MM),
                                  ('trai', mau.LE_TRAI_MM), ('phai', mau.LE_PHAI_MM),
                                  ('tren', mau.LE_TREN_MM), ('duoi', mau.LE_DUOI_MM),
                                  ('dau', mau.LE_TREN_MM), ('chan', mau.LE_DUOI_MM))
                   if abs(p[k] - v) > 0.06]
            if sai:
                loi.append(f'S7: {ten} phần {i} sai khổ / lề: ' + ', '.join(f'{k}={p[k]:.1f}' for k in sai))

    # S6
    for ten, F in (('bản gốc', G), ('Bản HS', H), ('Bản GV', V)):
        le = [x['chu'] for x in F['doan'] if x['chu'].count('$') % 2]
        if le:
            loi.append(f'S6: {ten} có {len(le)} đoạn số dấu $ lẻ, vd: {le[0][:60]!r}')
    if cong_thuc:
        try:
            from ._app import doc_problems
            pr = doc_problems([x['chu'] for x in G['doan']])
            if pr:
                w, why, snip = pr[0]
                loi.append(f'S6: cổng chất lượng công thức báo {len(pr)} chỗ, vd [{w}] {why}: {snip[:70]}')
        except Exception as e:                      # không có app (chạy trong skill) → bỏ qua
            loi.append(f'S6: không chạy được cổng chất lượng công thức ({e!r})')
    return loi


# ── đường Word có sẵn: so với file nguồn ─────────────────────────────────────

_TU = re.compile(r'[^\W\d_]+|\d+', re.U)
# Chữ nhãn do bộ dàn trang tự ghi lại hoặc thay cách ghi ("Câu 5:" → "Câu 5.", "Lời giải:" → "Lời giải.")
_TU_NHAN = {'câu', 'hỏi', 'bài', 'tập', 'toán', 'ví', 'dụ', 'vd', 'lời', 'giải', 'hướng', 'dẫn', 'hd', 'hdg', 'chi', 'tiết', 'tham',
            'khảo', 'gợi', 'ý', 'đáp', 'án', 'số', 'chọn', 'phần', 'nb', 'th', 'vdc', 'a', 'b', 'c', 'd', 'đ', 's', 'đúng', 'sai', 'phát',
            'biểu', 'nội', 'dung', 'x', 'nhận', 'biết', 'thông', 'hiểu', 'vận', 'dụng', 'cao', 'dạng', 'i', 'ii', 'iii', 'iv', 'v'}


def _tu(s: str) -> list:
    return [w.lower() for w in _TU.findall(unicodedata.normalize('NFC', s or ''))]


def _chu_tach(p) -> str:
    """Chữ của một đoạn, công thức / hình / tab là chỗ ngắt từ (chữ hai bên một công thức không dính nhau)."""
    ra = []
    for e in p.iter():
        if e.tag == qn('w:t'):
            ra.append(e.text or '')
        elif e.tag in (qn('w:tab'), qn('w:br'), qn('w:object'), qn('w:drawing'), qn('w:pict')) or \
                (isinstance(e.tag, str) and e.tag.endswith('}oMath')):
            ra.append(' ')
    return ''.join(ra)


def _van_file(duong: str) -> tuple:
    """[(dấu)] mọi công thức + hình trong thân bài theo thứ tự, và các dấu của mọi phần liên kết trong gói."""
    from .kho_word import dau_van, _bam
    d = DocxDoc(duong)
    goi = set()
    for r in d.part.rels.values():
        if not r.is_external and 'image' in r.reltype or 'oleObject' in r.reltype or 'package' in r.reltype:
            goi.add(_bam(r.target_part.blob))
    return [v for _l, v in dau_van(d.element.body, d.part)], goi, d


def _mong_doi(kq, danh_so=None) -> tuple:
    """(chuỗi [(chỗ, dấu, chỉ GV?)] theo đúng thứ tự in, tập ký tự khối đã dùng)."""
    from .kho_word import KHOI_RE
    from .noi_dung import lap_khoi
    ra, dung = [], []

    def them(cho, s, gv=False):
        for ma in KHOI_RE.findall(s or ''):
            dung.append(ma)
            for _l, v in kq.kho[ma].van:
                ra.append((cho, v, gv))
    for kb in lap_khoi(kq.doc, danh_so=danh_so)['khoi']:
        if kb['loai'] == 'tieu_muc':
            them(f'tiêu đề "{kq.kho.doc(kb["ten"])[:40]}"', (kb['dau'] or '') + (kb['ten'] or ''))
        elif kb['loai'] in ('phuong_phap', 'van_ban'):
            them(f'đoạn chữ "{kq.kho.doc(kb["text"])[:40]}"', kb['text'])
        elif kb['loai'] == 'cau':
            c = kb['cau']
            ten = f'{c.phan}, {c.nhan}' if c.phan else c.nhan
            them(f'{ten} (dữ liệu chung)', c.du_lieu_chung)
            them(ten, c.de)
            for i, (t, _h) in enumerate(c.muc):
                them(f'{ten} ({"phương án " + "ABCD"[i] if c.kind == "mcq" else "ý " + "abcd"[i] + ")"})', t)
            them(f'{ten} (lời giải)', c.loi_giai, True)
    them('phần đáp án chưa ghép được', '\n'.join(kq.lg_roi), True)
    return ra, dung


def _lech(ten: str, mong: list, co: list) -> list:
    """So hai dãy dấu; khác nhau thì chỉ rõ từng chỗ."""
    from collections import Counter
    from difflib import SequenceMatcher
    if [v for _c, v in mong] == co:
        return []
    loi = []
    cm, cc = Counter(v for _c, v in mong), Counter(co)
    if cm == cc:
        for op, i1, i2, _j1, _j2 in SequenceMatcher(None, [v for _c, v in mong], co, autojunk=False).get_opcodes():
            if op != 'equal' and i1 < i2:
                loi.append(f'S10: {ten} — công thức / hình đủ số nhưng sai chỗ ở {mong[i1][0]}')
        return loi[:6] or [f'S10: {ten} — công thức / hình sai thứ tự']
    thieu = cm - cc
    cho = {}
    for c, v in mong:
        if thieu.get(v):
            thieu[v] -= 1
            cho[c] = cho.get(c, 0) + 1
    loi += [f'S10: {ten} THIẾU {n} công thức / hình ở {c}' for c, n in list(cho.items())[:12]]
    thua = sum((cc - cm).values())
    if thua:
        loi.append(f'S10: {ten} THỪA {thua} công thức / hình so với nội dung đã nhận')
    return loi


def soat_giu_nguyen(kq, d_nguon, goc: str, hs: str, gv: str, danh_so=None) -> list:
    """S9–S11: so FILE NGUỒN với ba bản. kq = quet_word.KetQua. → danh sách chuỗi vi phạm (rỗng = giữ đủ)."""
    from collections import Counter
    from .kho_word import dau_van
    loi = []
    kho = kq.kho
    nguon = Counter(v for _l, v in dau_van(d_nguon.element.body, d_nguon.part))
    trong = Counter(v for k in kho.khoi.values() if not k.loai_bo for _l, v in k.van)
    bo = Counter(v for _l, v, _r in kho.bo)
    mat = nguon - trong - bo
    if mat:
        loi.append(f'S9: {sum(mat.values())} công thức / hình của file nguồn không đọc được vào đâu')
    mong, dung = _mong_doi(kq, danh_so)
    dem = Counter(dung)
    for ma, k in kho.khoi.items():
        if k.loai_bo or not k.van:
            continue
        if dem[ma] != 1:
            noi = ''
            for t in kq.dong_nguon:
                if ma in t:
                    noi = kho.doc(t)[:60]
                    break
            loi.append(f'S9: {"mất" if dem[ma] == 0 else "lặp"} {"công thức" if k.loai == "cong_thuc" else "hình / bảng"} ở dòng nguồn "{noi}"')
    loi = loi[:12]

    vg, _gg, dg = _van_file(goc)
    vh, gh, _dh = _van_file(hs)
    vv, _gv, _dv = _van_file(gv)
    loi += _lech('bản gốc', [(c, v) for c, v, _x in mong], vg)
    loi += _lech('Bản HS', [(c, v) for c, v, x in mong if not x], vh)
    loi += _lech('Bản GV', [(c, v) for c, v, _x in mong], vv)
    rieng = {m for c, v, x in mong if x for m in re.findall(r'[0-9a-f]{16}', v)} - \
        {m for c, v, x in mong if not x for m in re.findall(r'[0-9a-f]{16}', v)}
    if rieng & gh:
        loi.append(f'S10: ruột file Bản HS còn {len(rieng & gh)} công thức / hình của lời giải')

    # S11
    co = Counter(w for p in dg.element.body.iter(qn('w:p')) for w in _tu(_chu_tach(p)))
    can = Counter(w for t in kq.dong_nguon for w in _tu(kho.doc_chu(t)))
    bo_chu = Counter(w for _r, c in kq.bo for w in _tu(c))
    thieu = Counter({w: n for w, n in (can - co - bo_chu).items() if w not in _TU_NHAN and not w.isdigit()})
    if thieu:
        loi.append(f'S11: bản gốc thiếu {sum(thieu.values())} chữ so với file nguồn, vd: ' + ', '.join(w for w, _n in thieu.most_common(12)))
    return loi
