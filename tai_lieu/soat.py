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
"""
import re
import unicodedata

from docx import Document as DocxDoc
from docx.oxml.ns import qn

from . import mau
from .tach import ten_kieu, kieu_cua, loai_doan, chu_doan, _chuan

_HINH = qn('w:drawing')
_NHAN = re.compile(r'^(Câu|Ví dụ)\s+(\d+)((?:\s*\((?:NB|TH|VD|VDC)\))?)')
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
    lo = [t for t in lg if t in chu_hs]
    if lo:
        loi.append(f'S1: Bản HS còn chữ của {len(lo)} đoạn lời giải, vd: {lo[0][:60]!r}')
    for x in H['doan']:
        t = x['chu'].strip()
        if t.startswith('Lời giải.') or _DAP_AN_LO.search(t):
            loi.append(f'S1: Bản HS lộ lời giải / đáp án: {t[:60]!r}')
            break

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
