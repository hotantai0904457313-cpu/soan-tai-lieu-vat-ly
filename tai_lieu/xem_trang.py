# -*- coding: utf-8 -*-
"""Chọn trang NÊN NHÌN của một PDF vừa dựng, để khỏi phải xem ảnh từng trang.

    trang_can_xem('….pdf')          → [(2, ['trống 21% cuối trang']), …]
    ghep_anh('….pdf', ds, thu_muc)  → {'tong': '…/tong.png', 'can_xem': '…/can-xem.png' hoặc None}

Máy chỉ ĐO (khoảng trống, hình sát mép, nét màu lạ, cột bảng hẹp, chữ vượt lề) nên có thể sót: vẫn phải nhìn ảnh tổng.
Một ảnh tổng 22 trang tốn ~4.000 token, xem lần lượt 22 trang tốn ~68.000 (đo 26/12/2026).
"""
import collections
import os
import re

from . import mau

_MAU_CUA_MAU = [tuple(int(v.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)) for v in vars(mau).values()
                if isinstance(v, str) and re.fullmatch(r'#?[0-9A-Fa-f]{6}', v)]


def _mau_la(rgb) -> bool:
    """Màu không thuộc bảng màu của mẫu và không phải đen, trắng, xám."""
    if not rgb or len(rgb) < 3:
        return False
    r = [round(x * 255) for x in rgb[:3]]
    return max(r) - min(r) >= 30 and min(sum(abs(a - b) for a, b in zip(r, m)) for m in _MAU_CUA_MAU) > 40


def _xet(p, la_cuoi: bool) -> list:
    import fitz
    W, H = p.rect.width, p.rect.height
    chu = []
    for b in p.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans'])
            if t.strip():
                chu.append((fitz.Rect(l['bbox']), t))
    ve = p.get_drawings()
    chan = min([r.y0 for r, t in chu if r.y0 > .9 * H and (mau.ZALO in t or t.startswith(mau.TEN_LOP))] or [H * .94])
    dau = max([x['rect'].y1 for x in ve if x['rect'].width > .5 * W and x['rect'].y1 < 60 and x['type'] == 'f'] or [30])
    hinh = [fitz.Rect(i['bbox']) for i in p.get_image_info()]
    hinh = [r for r in hinh if not (r.width > .5 * W and r.height > .2 * H) and r.y1 > dau + 1]      # bỏ logo in chìm
    khoi = [(r.y0, r.y1) for r, _ in chu if dau < r.y0 < chan - 2] + [(r.y0, r.y1) for r in hinh if r.y0 < chan] + \
           [(x['rect'].y0, x['rect'].y1) for x in ve if x['rect'].width > 20 and dau < x['rect'].y0 < chan - 2 and x['rect'].height < .8 * H]
    ly, y, ho = [], dau, (0, 0)
    for a, b in sorted(khoi):
        ho, y = max(ho, (a - y, y)), max(y, b)
    if not khoi:
        return ['trang trắng']
    if ho[0] + ho[1] > chan - 25:                            # khoảng hở kéo tới sát chân trang (dưới nó chỉ còn nét kẻ chân trang)
        y, ho = ho[1], (0, 0)
    if not la_cuoi and chan - y > .12 * H:
        ly.append(f'trống {(chan - y) / H:.0%} cuối trang')
    if ho[0] > 45:
        ly.append(f'hở {ho[0]:.0f} pt giữa trang')
    than = [r for r, t in chu if dau < r.y0 < chan - 2 and re.search(r'[^\W\d_]{2}', t)]
    if la_cuoi and len(than) < 3:
        ly.append('trang cuối gần như chỉ có dòng kẻ')
    elif la_cuoi and y - dau < .25 * (chan - dau):
        ly.append(f'trang cuối chỉ dùng {(y - dau) / (chan - dau):.0%}: thử dồn cho bớt một trang')
    if any(r.height >= 30 and (r.x0 < 26 or r.x1 > W - 26 or 0 <= chan - r.y1 < 4) for r in hinh):
        ly.append('hình sát mép')
    s = collections.Counter()                               # trang trí còn sót của mẫu cũ
    for x in ve:
        c, r = (x.get('fill') if x['type'] != 's' else x.get('color')), x['rect']
        if _mau_la(c) and not any(h.contains(r.tl) for h in hinh):
            s[c] += max(1, r.width * r.height) if x['type'] != 's' else max(r.width, r.height)
    if sum(s.values()) > 150:
        ly.append('nét / mảng màu ngoài mẫu')
    for x in ve:
        r = x['rect']
        if r.width > 40 and r.height > 25 and any(
                h.height > 30 and (r & h).get_area() > .3 * h.get_area() and not h.contains(r) and r.get_area() < 4 * h.get_area() for h in hinh):
            ly.append('khung vẽ chạm hình')
            break
    if any(r.x1 > W - mau.LE_PHAI_MM / 25.4 * 72 + 4 and dau < r.y0 < chan - 2 for r, _ in chu):
        ly.append('chữ vượt lề phải')
    if len(ve) > 8:                                         # có thể có bảng: ô nhiều dòng mà mỗi dòng 1–2 từ
        for b in p.find_tables().tables:
            for hang in b.rows:
                for c in filter(None, hang.cells):
                    R = fitz.Rect(c)
                    d = [t for r, t in chu if R.contains((r.tl + r.br) / 2)] if R.width < 110 else []
                    if len(d) >= 5 and sum(len(t.split()) for t in d) / len(d) <= 1.7:
                        ly.append('cột bảng hẹp')
                        return list(dict.fromkeys(ly))
    return ly


def trang_can_xem(pdf: str) -> list:
    import fitz
    getattr(fitz, 'no_recommend_layout', lambda: None)()     # khỏi in lời mời cài thêm gói
    with fitz.open(pdf) as d:
        return [(i + 1, ly) for i, p in enumerate(d) if (ly := _xet(p, i == len(d) - 1))]


def ghep_anh(pdf: str, can_xem: list, thu_muc: str, toi_da: int = 6) -> dict:
    """Ảnh tổng mọi trang + ảnh các trang nên nhìn kĩ (tối đa `toi_da` trang, chữ đọc được)."""
    import fitz
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(thu_muc, exist_ok=True)

    def ghep(d, so, rong, cot, ten):
        co = ImageFont.load_default(size=max(12, rong // 22))
        o = [d[i - 1].get_pixmap(matrix=fitz.Matrix(rong / d[i - 1].rect.width, rong / d[i - 1].rect.width)) for i in so]
        cao = max(x.height for x in o) + rong // 14
        cot = min(cot, len(o))
        anh = Image.new('RGB', (cot * (rong + 8), -(-len(o) // cot) * (cao + 6)), (120, 126, 140))
        ve = ImageDraw.Draw(anh)
        for k, (i, x) in enumerate(zip(so, o)):
            a, b = (k % cot) * (rong + 8) + 4, (k // cot) * (cao + 6)
            anh.paste(Image.frombytes('RGB', (x.width, x.height), x.samples), (a, b + rong // 14))
            ve.text((a + 4, b + 1), f'trang {i}', fill='white', font=co)
        duong = os.path.join(thu_muc, ten)
        anh.save(duong)
        return duong
    with fitz.open(pdf) as d:
        so = [i for i, _ in can_xem][:toi_da]
        n = len(d)
        return {'tong': ghep(d, range(1, n + 1), 290 if n > 4 else 700, 8 if n > 4 else 2, 'tong.png'),
                'can_xem': ghep(d, so, 760, 3 if len(so) > 4 else 2, 'can-xem.png') if so and n > 4 else None}
