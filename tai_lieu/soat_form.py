# -*- coding: utf-8 -*-
"""BỘ SOÁT của đường đổi form (doi_form.py): nội dung không mất, hình không lệch.

    soat_noi_dung(dau_nguon, 'moi.docx', da_bo) → [chỗ sai]      so từng ký tự, từng công thức, từng hình, đúng thứ tự
    soat_hinh('moi.pdf') → ([chỗ sai], [lưu ý])                   nhìn trên trang in: rớt chân trang, lấn lề, đè chữ, đè nhau;
                                                                 dòng kẻ bị hình cắt ngắn; tiêu đề nằm lẻ cuối trang

Số trang giảm mà bộ soát chưa chạy thì chưa kết luận được gì: hình rớt chân trang không hiện ra khi đọc ngược file Word.
"""
import bisect
import collections
import difflib
import hashlib
import re

import docx
from docx.oxml.ns import qn

from . import mau

_MC = '{http://schemas.openxmlformats.org/markup-compatibility/2006}'
_OM = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
_RI = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
_BO_QUA = re.compile(r'[\s\u00a0\u2002\u2003.…:;()\u2060▪•☐_]')
# chữ do mẫu thêm vào hoặc thay thế: tiêu đề cột bảng Đúng–Sai ↔ ô Đ / S, ô "Đáp án", dòng họ tên
_MAU = re.compile(r'(?:Họvàtên|Lớp|Đápán|Nộidung|Phátbiểu|Mệnhđề|Nhậnđịnh|Đúng|Sai|ĐS|DS|Đ|S|D|TÀILIỆUBÀITẬP)*')


def _dau(part, goc, so=None) -> list:
    ra = []

    def bam(rid):
        try:
            return hashlib.sha1(part.rels[rid].target_part.blob).hexdigest()[:10]
        except Exception:
            return '?'

    def di(e):
        for x in e:
            t = x.tag
            if not isinstance(t, str) or t in (_MC + 'Fallback', qn('w:pPr'), qn('w:rPr')):
                continue
            if t in (qn('w:p'), qn('w:tab'), qn('w:br')):
                ra.append('\n')                              # chỉ để biết chỗ ngắt, lọc bỏ ở cuối
            if t == qn('w:p') and so is not None:
                num = x.find(qn('w:pPr') + '/' + qn('w:numPr'))
                nid = num.find(qn('w:numId')) if num is not None else None
                if nid is not None:
                    lv = num.find(qn('w:ilvl'))
                    r = so.tiep(nid.get(qn('w:val')), int(lv.get(qn('w:val')) or 0) if lv is not None else 0)
                    ra.extend(r[0] if r else '')
            if t in (qn('w:t'), _OM + 't'):
                ra.extend(x.text or '')
            elif t.endswith('}OLEObject') and x.get(_RI + 'id'):
                ra.append('O' + bam(x.get(_RI + 'id')))
            elif t.endswith('}blip') and x.get(_RI + 'embed'):
                ra.append('H' + bam(x.get(_RI + 'embed')))
            di(x)
    di(goc)
    return [c for i, c in enumerate(ra) if len(c) > 1 or not _BO_QUA.match(c) or (c == '.' and _dau_thap_phan(ra, i))]


def _dau_thap_phan(ra, i) -> bool:
    """Dấu chấm giữa hai chữ số (1.5 A) là nội dung; dấu chấm sau nhãn "Câu 1." thì không."""
    if not (0 < i < len(ra) - 1 and ra[i - 1].isdigit() and ra[i + 1].isdigit()):
        return False
    j = i - 1
    while j >= 0 and ra[j].isdigit():
        j -= 1
    return not re.search(r'(?:câu|bài|dụ|họa|hoạ|vd|dạng)\s*$', ''.join(x if len(x) == 1 else ' ' for x in ra[max(0, j - 6):j + 1]), re.I)


def ma_khoi(part, v) -> list:
    """Mã của từng công thức, từng ảnh nằm trong một khối (hoặc danh sách khối) đã khai bỏ."""
    return [c for c in _dau(part, v if isinstance(v, list) else [v]) if len(c) > 1]


def dau_van_nguon(d, khoi: list) -> list:
    """Chụp nội dung các khối của file nguồn TRƯỚC khi đổi form (số tự động của Word tính ra chữ)."""
    from .doc_word import _SoTuDong
    so, ra = _SoTuDong(d.part), []

    class _Gom(list):
        pass
    for e in khoi:
        ra += _dau(d.part, _Gom([e]), so)
    return ra


def _noi(ds) -> str:
    return ''.join(ds)


def _op_neo(a: list, b: list, k: int = 16) -> list:
    """So hai dãy như SequenceMatcher.get_opcodes nhưng neo trước bằng các đoạn k hạt chỉ có MỘT lần ở cả hai bên rồi chỉ
    so kĩ phần nằm giữa hai neo: 34.000 hạt 13 giây → 0,3 giây."""
    def mot_lan(s):
        v = {}
        for i in range(len(s) - k + 1):
            x = hash(tuple(s[i:i + k]))
            v[x] = -1 if x in v else i
        return v
    va, vb = mot_lan(a), mot_lan(b)
    cap = sorted((i, vb[x]) for x, i in va.items() if i >= 0 and vb.get(x, -1) >= 0)
    duoi, vt, cha = [], [], [-1] * len(cap)                 # dãy tăng dài nhất: các neo không bắt chéo nhau
    for n, (_, j) in enumerate(cap):
        p = bisect.bisect_left(duoi, j)
        cha[n] = vt[p - 1] if p else -1
        duoi[p:p + 1], vt[p:p + 1] = [j], [n]
    neo, n = [], vt[-1] if vt else -1
    while n >= 0:
        neo.append(cap[n])
        n = cha[n]
    ra, x, y = [], 0, 0

    def giua(i, j):
        for op, p, q, r, s in difflib.SequenceMatcher(None, a[x:i], b[y:j], autojunk=False).get_opcodes():
            ra.append((op, p + x, q + x, r + y, s + y))
    for i, j in reversed(neo):
        if i < x or j < y:
            continue
        giua(i, j)
        e = 0
        while i + e < len(a) and j + e < len(b) and a[i + e] == b[j + e]:
            e += 1
        ra.append(('equal', i, i + e, j, j + e))
        x, y = i + e, j + e
    giua(len(a), len(b))
    return ra


XA = 1500                       # hai chỗ cách nhau quá chừng này kí tự (khoảng nửa trang) thì không còn là dời trong một câu


def soat_noi_dung(nguon: list, duong_moi: str, da_bo=(), ma_bo=None) -> list:
    """ma_bo: mã các công thức, ảnh nằm trong những khối đã khai bỏ (ma_khoi). Bỏ một nét trang trí không được che một hình bị mất."""
    d = docx.Document(duong_moi)
    moi = _dau(d.part, d.element.body)
    # so nhanh thấy sạch thì xong; thấy lỗi thì so lại từ đầu để câu báo chỉ đúng chỗ
    return _soat(nguon, moi, da_bo, ma_bo, _op_neo(nguon, moi)) and _soat(
        nguon, moi, da_bo, ma_bo, difflib.SequenceMatcher(None, nguon, moi, autojunk=False).get_opcodes())


def _soat(nguon: list, moi: list, da_bo, ma_bo, cac_op) -> list:
    bo_chu = {re.sub(_BO_QUA, '', v) for _, v in da_bo if isinstance(v, str)}
    mat, them = [], []
    for op, i1, i2, j1, j2 in cac_op:
        if op == 'equal':
            continue
        a, b = _noi(nguon[i1:i2]), _noi(moi[j1:j2])
        for x in bo_chu:
            a = a.replace(x, '')
        for x, ds, truoc in ((a, mat, nguon[max(0, i1 - 14):i1]), (b, them, moi[max(0, j1 - 14):j1])):
            if x and not _MAU.fullmatch(x):
                ds.append([x, _noi(c if len(c) == 1 else '◻' for c in truoc), j1])
    doi_cho = []
    # đổi chỗ trong phạm vi một câu (tên bài, hình nổi, ô đáp án): cùng một mẩu vừa mất vừa thêm
    for x in list(mat):
        y = min((y for y in them if y[0] == x[0]), key=lambda y: abs(y[2] - x[2]), default=None)
        if y is not None and abs(y[2] - x[2]) > XA and len(re.sub(r'[OH][0-9a-f]{10}', '◻', x[0])) >= 12:
            doi_cho.append(f'ĐỔI CHỖ sang phần khác: "{re.sub(r"[OH][0-9a-f]{10}", "◻", x[0])[:80]}", vốn đứng sau "…{x[1]}"')
        if y is None:                                       # mẩu lớn chứa mẩu nhỏ: trừ đi phần chung
            y = next((y for y in them if x[0] in y[0] or y[0] in x[0]), None)
            if y is None:
                continue
            if x[0] in y[0]:
                y[0] = y[0].replace(x[0], '', 1)
                mat.remove(x)
            else:
                x[0] = x[0].replace(y[0], '', 1)
                them.remove(y)
            continue
        mat.remove(x)
        them.remove(y)
    khoi_mat = collections.Counter(m for x, *_ in mat for m in re.findall(r'[OH][0-9a-f]{10}', x))
    if ma_bo is None:
        ma_bo = list(khoi_mat.elements())[:sum(1 for _, v in da_bo if not isinstance(v, str))]
    con_mat = khoi_mat - collections.Counter(ma_bo)
    loi = doi_cho
    for x, tr, _ in mat:
        chu_ = re.sub(r'[OH][0-9a-f]{10}', '', x)
        if chu_ and not _MAU.fullmatch(chu_):
            loi.append(f'MẤT chữ sau "…{tr}": {chu_[:80]}')
    if con_mat:
        loi.append(f'MẤT {sum(con_mat.values())} khối công thức / hình; chỗ đầu tiên: sau "…{next(t for x, t, _ in mat if any(m in x for m in con_mat))}"')
    for x, tr, _ in them:
        if x and not _MAU.fullmatch(x):
            loi.append(f'THỪA sau "…{tr}": {x[:80]}')
    return loi


def soat_hinh(duong_pdf: str) -> tuple:
    import fitz
    loi, luu_y = [], []
    d = fitz.open(duong_pdf)
    le_phai = mau.LE_PHAI_MM / 25.4 * 72
    nhan_mau = {int(mau.NAVY, 16), int(mau.AZT, 16), int(mau.AMBT, 16)}
    for n, p in enumerate(d, 1):
        W, H = p.rect.width, p.rect.height
        chu_, chan = [], H
        for b in p.get_text('dict')['blocks']:
            for l in b.get('lines', []):
                t = ''.join(s['text'] for s in l['spans']).strip()
                if t:
                    chu_.append((fitz.Rect(l['bbox']), t, l['spans']))
        for r, t, _ in chu_:
            if r.y0 > 0.9 * H and (mau.ZALO in t or t.startswith(mau.TEN_LOP)):
                chan = min(chan, r.y0 - 4)
        ve = p.get_drawings()
        dau = max([x['rect'].y1 for x in ve if x['rect'].width > 0.5 * W and x['rect'].y1 < 60 and x['type'] == 'f'] or [30])
        for x in ve:                                        # dòng kẻ = nét đứt nằm ngang
            r = x['rect']
            if x['type'] == 's' and r.height < 1 and r.width > 150 and (x.get('dashes') or '[] 0') != '[] 0' and r.x1 < W - le_phai - 12:
                luu_y.append(f'Trang {n}: một dòng kẻ bị hình cắt ngắn (còn {r.width / 72 * 2.54:.0f} cm) ở y = {r.y0:.0f} pt')
        hinh = []
        for im in p.get_image_info():
            r = fitz.Rect(im['bbox'])
            if (r.width > 0.5 * W and r.height > 0.2 * H) or r.y1 <= dau + 1:
                continue                                    # logo in chìm / dải đầu trang
            if r.height < 30:                               # mảnh của công thức MathType: chỉ xét chân trang
                if r.y1 > chan + 1:
                    loi.append(f'Trang {n}: công thức rớt xuống chân trang')
                continue
            hinh.append(r)
        for r in hinh:
            e = []
            if r.y1 > chan:
                e.append(f'RỚT XUỐNG CHÂN TRANG {r.y1 - chan:.0f} pt')
            if r.y0 < dau - 1:
                e.append('chạm đầu trang')
            if r.x0 < 22 or r.x1 > W - 22:
                e.append('lấn lề')
            de = next((t for q, t, _ in chu_ if (q & r).width > 6 and (q & r).height > 0.45 * q.height), None)
            if de:
                e.append(f'đè chữ "{de[:30]}"')
            if any(q is not r and (q & r).get_area() > 0.15 * min(q.get_area(), r.get_area()) for q in hinh):
                e.append('đè hình khác')
            if e:
                loi.append(f'Trang {n}: hình {r.width:.0f}×{r.height:.0f} pt ở y = {r.y0:.0f}: ' + '; '.join(e))
        than = [x for x in chu_ if dau < x[0].y0 < chan - 2]
        if than and n < len(d):
            y = max(x[0].y0 for x in than)
            cuoi = [s for r, _, sp in than if r.y0 > y - 4 for s in sp if s['text'].strip()]
            if cuoi and all(s['color'] in nhan_mau and s['flags'] & 16 for s in cuoi) and not any(q.y1 > y + 14 for q in hinh):
                luu_y.append(f'Trang {n}: tiêu đề "{"".join(s["text"] for s in cuoi)[:40]}" nằm lẻ ở cuối trang')
    d.close()
    return loi, luu_y
