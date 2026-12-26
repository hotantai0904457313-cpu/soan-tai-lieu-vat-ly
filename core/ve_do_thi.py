# -*- coding: utf-8 -*-
"""ĐỒ THỊ của bộ vẽ chung (core/ve_vecto.py): mô tả JSON → PNG kiểu SGK, rồi ĐỌC NGƯỢC chính ảnh vừa vẽ để chắc hình khớp số liệu.
Dùng khi tạo câu tương tự, đổi số liệu (docs/de-tuong-tu/KHUON.md mục 7).

    {"loai": "do_thi",
     "truc": [{"ten": "t", "dv": "s", "moc": [{"gt": 0.2, "chu": ""}], "o": 0.1},      trục hoành; "o": một ô lưới ứng với bao nhiêu
              {"ten": "x", "dv": "cm", "moc": [{"gt": 8, "chu": ""}]}],                 trục tung
     "duong": [{"kieu": "sin", "A": 8, "T": 0.4, "pha": 0, "tu": 0, "den": 1, "nhan": "(1)", "net": "dut", "mui_ten": true}],
     "diem": [{"ten": "M", "x": 0.2, "y": -8, "giong": true}]}                    điểm không ghi tên thì "ten": ""

Trục không bắt đầu từ 0 (nhiệt độ từ 240 K): "tai_O": 240 là giá trị ở chỗ hai trục gặp nhau; chỗ ấy phải có vạch ghi số.

Mọi con số trong mô tả đã ở đơn vị ghi trên trục. Các kiểu đường và tham số: xem KIEU.

    kiem(m, de)   → [lỗi]     mô tả có nghĩa, nhãn ghi đúng số, điểm nằm trên đường, đề nhắc điểm nào thì hình có điểm ấy
    xau(m)        → lí do     bộ số này cho hình khó đọc (vạch quá sát, số quá lẻ): lấy bộ khác
    ve(m, ra)     vẽ rồi đọc ngược; đọc ra khác tham số, hoặc nhãn không nằm cạnh vạch của nó, thì ném MoTaSai
"""
import math
import re

from core.ve_vecto import CAM, DEN, NAVY, NET, PHU, XANH, Giay, MoTaSai, Nhan, cong, gon_lenh, lenh_la, so, vn

KIEU = {                        # kiểu đường → {tham số: thứ nguyên (mũ của trục x, mũ của trục y)}; số mũ dùng để đổi đơn vị
    'gay': {},                                                                      # các đoạn thẳng nối các điểm "diem": [[x, y], …]
    'sin': {'A': (0, 1), 'T': (1, 0), 'pha': (0, 0), 'y0': (0, 1)},                 # y = y0 + A·cos(2πx/T + pha), pha tính bằng radian
    'hypebol': {'k': (1, 1)},                                                       # y = k/x
    'parabol': {'a': (-2, 1), 'b': (-1, 1), 'c': (0, 1)},                           # y = a·x² + b·x + c
    'mu': {'y0': (0, 1), 'T': (1, 0)},                                              # y = y0·2^(−x/T): phân rã, T là chu kì bán rã
}
MIEN = {'tu': (1, 0), 'den': (1, 0)}
MAU = (NAVY, CAM, XANH, '#2F6B4F')
LUOI = '#C3C9D4'
LE = .22
PI = r'(?:\\pi|π)'
_SO = r'\d+(?:[.,]\d+)?'
_CAN = r'(?:\\sqrt\s*\{?\s*(\d+)\s*\}?|√\s*\(?(\d+)\)?)'


# ── số và nhãn ───────────────────────────────────────────────────────────────
def _phan_so(s) -> str:
    """\\dfrac{\\sqrt{3}}{2} → √3/2, \\frac12 → 1/2; căn và phân số viết được trên một dòng."""
    s = re.sub(r'\\[dt]frac', r'\\frac', str(s or ''))
    s = re.sub(r'\\sqrt\s*(?:\{\s*(\w+)\s*\}|(\w))', lambda m: '√' + (m.group(1) or m.group(2)), s)
    s = re.sub(r'\\frac\s*(\d)\s*(\d)', r'\1/\2', s)
    return re.sub(r'\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}', r'\1/\2', s)


def gia_tri_nhan(s):
    """Chữ ghi ở vạch chia → trị số: "0,2" · "-8π" · "\\frac{1}{6}" · "3π/4" · "8π√2" · "2.10^{-3}". Nhãn bằng chữ (T/4, x_1, A) → None."""
    s = re.sub(r'\\(?:mathrm|text|,|;|!)|[${}\s]', lambda m: m.group(0) if m.group(0) in '{}' else '', _phan_so(s).replace('−', '-').replace('\\cdot', '.'))
    m = re.fullmatch(rf'([+-]?)({_SO})?(?:\.?10\^\{{?(-?\d+)\}}?)?({PI})?{_CAN}?({PI})?(?:/({_SO}))?', s)
    if not m or not any(m.group(i) for i in (2, 3, 4, 5, 6, 7)):
        return None
    dau, a, mu, pi1, c1, c2, pi2, mau = m.groups()
    v = float((a or '1').replace(',', '.')) * 10.0 ** int(mu or 0)
    v *= (math.pi if pi1 or pi2 else 1) * math.sqrt(int(c1 or c2 or 1)) / float((mau or '1').replace(',', '.'))
    return -v if dau == '-' else v


def chu_so(v) -> str:
    """Số ở vạch chia → chữ. Lẻ quá 4 chữ số có nghĩa thì không in được: phải ghi "chu" (8π, 1/6) hoặc lấy bộ số khác."""
    x = float(f'{v:.10g}')
    s = vn(x, 4)
    if abs(gia_tri_nhan(s) - x) > 1e-6 * max(abs(x), 1e-12):
        raise MoTaSai(f'số {x:.6g} ở vạch chia quá lẻ')
    return s


def _nhan_moc(z) -> str:
    return str(z.get('chu') or '').strip() or chu_so(so(z.get('gt'), 'vạch chia'))


# ── đường ────────────────────────────────────────────────────────────────────
def _ham(d):
    k = d['kieu']
    if k == 'sin':
        A, T, p, y0 = so(d.get('A'), 'biên độ A'), so(d.get('T'), 'chu kì T'), so(d.get('pha') or 0), so(d.get('y0') or 0)
        if A <= 0 or T <= 0:
            raise MoTaSai('đường hình sin: A và T phải dương')
        return lambda x: y0 + A * math.cos(2 * math.pi * x / T + p)
    if k == 'hypebol':
        c = so(d.get('k'), 'k của hypebol')
        return lambda x: c / x
    if k == 'parabol':
        a, b, c = so(d.get('a'), 'a của parabol'), so(d.get('b') or 0), so(d.get('c') or 0)
        if not a:
            raise MoTaSai('parabol phải có a khác 0')
        return lambda x: a * x * x + b * x + c
    y0, T = so(d.get('y0'), 'y0'), so(d.get('T'), 'T')
    if T <= 0:
        raise MoTaSai('đường mũ: T phải dương')
    return lambda x: y0 * 2 ** (-x / T)


def _cac_diem(d, n=121) -> list:
    """Các điểm của đường, theo chiều vẽ."""
    if d.get('kieu') not in KIEU:
        raise MoTaSai(f'kiểu đường lạ: {d.get("kieu")!r}')
    if d['kieu'] == 'gay':
        ps = [(so(p[0], 'x'), so(p[1], 'y')) for p in d.get('diem') or []]
        if len(ps) < 2 or any(a == b for a, b in zip(ps, ps[1:])):
            raise MoTaSai('đường gấp khúc cần ít nhất hai điểm khác nhau')
        return ps
    a, b = so(d.get('tu'), '"tu"'), so(d.get('den'), '"den"')
    if a == b or d['kieu'] == 'hypebol' and a * b <= 0:
        raise MoTaSai('miền vẽ "tu", "den" của đường không hợp lệ')
    f = _ham(d)
    if d['kieu'] == 'sin':
        if abs(b - a) > 20 * so(d['T']):
            raise MoTaSai('quá nhiều chu kì trên hình: kiểm lại đơn vị của "tu", "den" và chu kì')
        n = max(n, int(abs(b - a) / so(d['T']) * 48) + 1)
    return [(x, f(x)) for i in range(n) for x in (a + (b - a) * i / (n - 1),)]


class _Khung:
    """Miền số liệu và tỉ lệ (cm trên giấy cho một đơn vị của trục)."""

    def __init__(self, m):
        if len(m.get('truc') or []) != 2:
            raise MoTaSai('"truc" phải có đúng hai trục: hoành rồi tung')
        self.goc = [so(t.get('tai_O') or 0, 'giá trị ở gốc trục') for t in m['truc']]
        gx, gy = self.goc                                   # mọi toạ độ bên dưới tính từ chỗ hai trục gặp nhau
        self.duong = [[(x - gx, y - gy) for x, y in _cac_diem(d)] for d in m.get('duong') or []]
        if not self.duong:
            raise MoTaSai('đồ thị chưa có đường nào')
        self.moc = [list(dict.fromkeys((so(z.get('gt'), 'vạch chia') - g, _nhan_moc(z)) for z in t.get('moc') or [])) for t, g in zip(m['truc'], self.goc)]      # hai mốc trùng nhau là một vạch
        self.o = [abs(so(t.get('o') or 0)) for t in m['truc']]
        self.diem = [(str(z.get('ten') or ''), so(z.get('x'), 'x') - gx, so(z.get('y'), 'y') - gy, bool(z.get('giong'))) for z in m.get('diem') or []]
        ra = []
        for i in (0, 1):
            v = [0.0] + [p[i] for ds in self.duong for p in ds] + [x for x, _ in self.moc[i]] + [z[1 + i] for z in self.diem]
            if not all(map(math.isfinite, v)):
                raise MoTaSai('số liệu của đồ thị không hợp lệ')
            a, b = min(v), max(v)
            if a == b:
                raise MoTaSai('trục không có khoảng chia')
            if self.o[i]:                                   # lưới phủ kín đường
                a, b = self.o[i] * math.floor(a / self.o[i] + 1e-4), self.o[i] * math.ceil(b / self.o[i] - 1e-4)
            ra.append((a, b))
        (self.xa, self.xb), (self.ya, self.yb) = ra
        song = any(d.get('kieu') == 'sin' and abs(self.xb - self.xa) > .9 * so(d['T']) for d in m['duong'])
        self.W, self.H = (7.2, 3.7) if song else (5.6, 4.1)
        self.kx, self.ky = self.W / (self.xb - self.xa), self.H / (self.yb - self.ya)

    def cm(self, x, y):
        return x * self.kx, y * self.ky


# ── kiểm ─────────────────────────────────────────────────────────────────────
_TEN_DE = re.compile(r'(?:điểm|vị trí|trạng thái|đường(?: cong| thẳng)?(?: số)?|đồ thị|vật|chất|quá trình)\s+(?:số\s+)?(?:\$\s*)?(\(\d\)|\(I+\))|(?:điểm|vị trí|trạng thái)\s+(?:\$\s*)?([A-NP-Z](?![\w(]|\s*[–-]\s*[A-Z]))|(?:(?<!thời )điểm|vị trí|trạng thái)\s+(?:số\s+)?(\d)(?=\s*(?:$|[;:?!)–-]|[.,](?!\d)|(?:đến|sang|tới|và|hoặc|có|là|rồi|thì|trên|của|ở|qua|như|trong|bằng|được|lên|về|theo)(?!\w)))')      # "trạng thái 1 sang…"; "vị trí 4 cm", "6√2" là số đo


def ten_tren_hinh(m) -> set:
    return {_chu(z.get('ten')) for z in m.get('diem') or []} | {str(d.get('nhan') or '').strip() for d in m.get('duong') or []}


def thieu_ten(de, co) -> list:
    """Tên điểm, tên đường đề nhắc tới mà các hình của câu không có."""
    tran = lambda t: t.strip('()')  # noqa: E731 — "(1)" với "1" là một
    kieu = lambda t: 'so' if t.isdigit() else 'lama' if re.fullmatch(r'I+', t) else 'chu' if re.fullmatch(r'[A-Z]', t) else ''  # noqa: E731
    ten = dict.fromkeys(a or b or c for a, b, c in _TEN_DE.findall(de or ''))
    return [t for t in ten if tran(t) not in {tran(c) for c in co} and kieu(tran(t)) in {kieu(tran(c)) for c in co} - {''}]


def kiem(m, de=None, giai='') -> list:
    """→ [lỗi]; rỗng là được vẽ."""
    try:
        return _kiem(m, de)
    except Exception as e:  # noqa: BLE001 — mô tả do AI viết, sai kiểu dữ liệu nào cũng chỉ là "không vẽ được"
        return [f'mô tả đồ thị sai: {e}']


def _kiem(m, de) -> list:
    k, loi = _Khung(m), []
    for i, t in enumerate(m['truc']):
        ten = ('hoành', 'tung')[i]
        if not str(t.get('ten') or '').strip():
            loi.append(f'trục {ten} chưa ghi tên đại lượng')
        if k.goc[i] and not any(abs(v) < 1e-9 * abs(k.goc[i]) for v, _ in k.moc[i]):
            loi.append(f'trục {ten} không bắt đầu từ 0 mà ở gốc không ghi số')
        for v, chu in k.moc[i]:
            x, v = gia_tri_nhan(chu), v + k.goc[i]
            if x is not None and abs(x - v) > .006 * max(abs(v), 1e-9 * (k.xb - k.xa, k.yb - k.ya)[i]) + 1e-12:
                loi.append(f'trục {ten}: vạch ghi "{chu}" nhưng đặt ở {v:.4g}')
        if len({c for _, c in k.moc[i]}) < len(k.moc[i]):
            loi.append(f'trục {ten} có hai vạch cùng ghi một nhãn')
        if any(gia_tri_nhan(c) is not None and v for v, c in k.moc[i]) and not str(t.get('dv') or '').strip() and re.fullmatch(r'[xyvatspVTFWIUuiqEmQPdhlfB](?:_?\{?\w{1,3}\}?)?', str(t.get('ten') or '').strip()):
            loi.append(f'trục {ten} có số mà không ghi đơn vị')
        if k.o[i] and (k.xb - k.xa, k.yb - k.ya)[i] / k.o[i] > 32:
            loi.append(f'trục {ten}: quá nhiều ô lưới')
    for ten, x, y, _ in k.diem:
        if min(abs(x * k.kx), abs(y * k.ky)) > .02 and min(_cach(ds, x, y, k) for ds in k.duong) > .06:
            loi.append(f'điểm {ten or (x, y)} không nằm trên đường nào ("diem" chỉ dùng cho điểm của đồ thị; số ghi cạnh trục thì khai ở "moc")')
    for chu in [c for ds in k.moc for _, c in ds] + [t.get('ten') for t in m['truc']] + [t.get('dv') for t in m['truc']] + [z.get('ten') for z in m.get('diem') or []] + [d.get('nhan') for d in m['duong']]:
        if lenh_la(_chu(chu)) and lenh_la(_chu_dv(chu)):
            loi.append(f'chữ "{chu}" không in được trên hình: viết gọn lại')
    thieu = thieu_ten(de, ten_tren_hinh(m))
    if thieu:
        loi.append(f'đề nhắc tới {", ".join(thieu)} mà hình không có')
    return loi


def _cach(ds, x, y, k) -> float:
    """Khoảng cách trên giấy (cm) từ điểm (x, y) tới một đường gấp khúc."""
    p, ps = k.cm(x, y), [k.cm(*q) for q in ds]
    ra = 9e9
    for a, b in zip(ps, ps[1:]):
        u = (b[0] - a[0], b[1] - a[1])
        L = u[0] ** 2 + u[1] ** 2 or 1e-12
        t = min(1.0, max(0.0, ((p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1]) / L))
        ra = min(ra, math.hypot(p[0] - a[0] - t * u[0], p[1] - a[1] - t * u[1]))
    return ra


def xau(m) -> str:
    """Bộ số này cho hình khó đọc vì sao; '' là được."""
    try:
        k = _Khung(m)
    except MoTaSai as e:
        return str(e)
    for i, he in ((0, k.kx), (1, k.ky)):
        v = sorted(x * he for x, _ in k.moc[i] + [(0.0, 'O')] * all(x for x, _ in k.moc[i]))
        if any(0 < b - a < (.44, .36)[i] for a, b in zip(v, v[1:])):
            return 'hai vạch chia quá sát nhau'
    for i in (0, 1):                                    # đường dừng trước vạch chia (chu kì đổi mà miền vẽ để nguyên): học sinh không đọc được số nào
        v = sorted({round(x, 9) for x, _ in k.moc[i]} | {0.0})
        buoc = {round(b - a, 6) for a, b in zip(v, v[1:])}
        cho = {_nhan_moc(z) for z in m['truc'][i].get('moc') or [] if z.get('ngoai')}      # hình gốc vốn có vạch này ở ngoài đường (thang chia dài hơn đường)
        for x, chu in k.moc[i]:
            if x and chu not in cho and not trong_duong(k, i, x):
                gan = max([abs(q[i]) for ds in k.duong for q in ds if q[i] * x > 0] or [0])
                if len(v) < 4 or len(buoc) > 1 or abs(x) > gan + 1.01 * min(buoc):       # thang chia đều được thừa một vạch
                    return f'vạch "{_chu(chu)}" nằm ngoài đường vẽ'
    g = _dung(m, k)
    g._xep()
    return 'nhãn bị đè lên nét vẽ' if g.de else _nhan_lac(m, k, g)


def trong_duong(k, i, x) -> bool:
    """Vạch x của trục i có đường nào, điểm nào đi tới không."""
    return any(min(q[i] for q in ds) - .01 * abs(x) <= x <= max(q[i] for q in ds) + .01 * abs(x) for ds in k.duong) or any(abs(p[1 + i] - x) < 1e-6 * abs(x) for p in k.diem)


def _cat_truc(k) -> list:
    """Những chỗ các đường cắt trục hoành (cm trên giấy)."""
    return [(a[0] - a[1] * (b[0] - a[0]) / (b[1] - a[1])) * k.kx for ds in k.duong for a, b in zip(ds, ds[1:]) if a[1] * b[1] < 0]


def _nhan_lac(m, k, g) -> str:
    """Nhãn đã xếp chỗ nhưng dễ đọc nhầm: tên đường nằm gần đường khác hơn, số của trục hoành nằm dưới chỗ đường khác cắt trục."""
    cho = {}
    for s, r in g.dat:
        cho.setdefault(s, []).append(((r[0] + r[2]) / 2, (r[1] + r[3]) / 2))
    if len(k.duong) > 1:
        for i, d in enumerate(m['duong']):
            for x, y in cho.get(_ten_duong(d), [])[:1]:
                xa = [_cach(ds, x / k.kx, y / k.ky, k) for ds in k.duong]
                if xa[i] > min(xa[:i] + xa[i + 1:]) - .08:
                    return f'tên đường "{d["nhan"]}" nằm gần đường khác hơn'
    vach = [v * k.kx for v, _ in k.moc[0]]
    cat = [c for c in _cat_truc(k) if all(abs(c - v) > .1 for v in vach)]
    for v, chu in k.moc[0]:
        for x, _ in cho.get(_chu(chu), [])[:1]:
            if any(abs(x - c) < abs(x - v * k.kx) for c in cat):
                return f'số "{chu}" của trục hoành nằm lệch khỏi vạch'
    return ''


def _ten_duong(d) -> str:
    ten = str(d.get('nhan') or '').strip()
    return '' if not ten else ten if re.search(r'[_^\\]', ten) or len(ten) == 1 else '\\text{' + ten + '}'


# ── vẽ ───────────────────────────────────────────────────────────────────────
def _moc_giong(k, i, v):
    """Vạch v của trục i gióng tới đâu trên đường: điểm gần trục nhất có toạ độ ấy, hoặc None."""
    tot = None
    for ds in k.duong:
        for a, b in zip(ds, ds[1:]):
            lo, hi = sorted((a[i], b[i]))
            eps = 1e-7 * ((k.xb - k.xa), (k.yb - k.ya))[i]
            if not lo - eps <= v <= hi + eps:
                continue
            t = (v - a[i]) / (b[i] - a[i]) if abs(b[i] - a[i]) > eps else (0 if abs(a[1 - i]) < abs(b[1 - i]) else 1)
            w = a[1 - i] + min(1, max(0, t)) * (b[1 - i] - a[1 - i])
            if tot is None or abs(w) < abs(tot):
                tot = w
    return tot


def _dung(m, k) -> Giay:
    g = Giay()
    for i, (a, b, he) in enumerate(((k.xa, k.xb, k.kx), (k.ya, k.yb, k.ky))):
        if not k.o[i]:
            continue
        for j in range(round(a / k.o[i]), round(b / k.o[i]) + 1):
            v = j * k.o[i] * he
            p, q = ((v, k.ya * k.ky), (v, k.yb * k.ky)) if not i else ((k.xa * k.kx, v), (k.xb * k.kx, v))
            if abs(v) > 1e-9:
                g.duong(p, q, LUOI, .7, (3, 2), tranh=0, z=1)            # số ghi cạnh trục luôn ngang đúng vạch của nó, đè lên lưới thì lót nền trắng
                g.che_luoi = True
    # gióng từ điểm có tên và từ vạch chia tới đường
    doan = [((x, 0), (x, y)) for _, x, y, giong in k.diem if giong] + [((0, y), (x, y)) for _, x, y, giong in k.diem if giong]
    for i in (0, 1):
        for v, _ in k.moc[i]:
            w = _moc_giong(k, i, v)
            if w and v and not (k.o[i] and abs(v / k.o[i] - round(v / k.o[i])) < 1e-6):
                doan.append(((v, 0), (v, w)) if not i else ((0, v), (w, v)))
    da = []
    for p, q in doan:
        c = tuple(round(z, 4) for z in (*k.cm(*p), *k.cm(*q)))
        if math.dist(c[:2], c[2:]) > .05 and c not in da:
            da.append(c)
            g.duong(c[:2], c[2:], PHU, .85, (3.4, 2.4), tranh=.5, z=2)
    # trục
    x0, x1, y0, y1 = k.xa * k.kx, k.xb * k.kx + .75, k.ya * k.ky, k.yb * k.ky + .6
    if k.moc[0]:                                        # số của vạch cuối không được dính vào tên trục ("136,5 t (°C)")
        v, chu = max(k.moc[0])
        x1 = max(x1, v * k.kx + (Nhan(_chu(chu), 11).rong + Nhan(_ten_truc(m['truc'][0]), 12).rong) / 2 + .4)
    g.duong((x0 - (.25 if k.xa < 0 else 0), 0), (x1 - .12, 0), DEN, 1.0, z=3)
    g.dau((x1, 0), (1, 0), DEN, .22, 3)
    g.duong((0, y0 - (.25 if k.ya < 0 else 0)), (0, y1 - .12), DEN, 1.0, z=3)
    g.dau((0, y1), (0, 1), DEN, .22, 3)
    # đường biểu diễn
    for d, ds, mau in zip(m['duong'], k.duong, _mau(m)):
        ps = [k.cm(*p) for p in ds]
        dut = d.get('net') == 'dut'
        g.gay(ps, mau, 1.7, (5, 2) if dut else None, z=5)
        if d.get('mui_ten'):
            cac = list(zip(ps, ps[1:])) if d['kieu'] == 'gay' else [(ps[len(ps) // 2 - 1], ps[len(ps) // 2 + 1])]
            for a, b in cac:
                L = math.dist(a, b)
                u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
                g.dau(cong(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), u, .13), u, _gan(mau), .27, z=6)
        if _ten_duong(d):
            neo = []
            for f in (.97, .88, .78, .66, .5, .35, .22, .1):
                j = min(len(ps) - 2, int(f * (len(ps) - 1)))
                u = (ps[j + 1][0] - ps[j][0], ps[j + 1][1] - ps[j][1])
                p = ps[j] if len(ps) > 6 else cong(ps[j], u, f)
                L = math.hypot(*u) or 1
                for h in ((-u[1], u[0]), (u[1], -u[0])):
                    q = cong(p, h, .35 / L)                 # chỗ nhãn sẽ nằm: phải xa các đường khác
                    xa = min([_cach(x, q[0] / k.kx, q[1] / k.ky, k) for x in k.duong if x is not ds] or [9])
                    neo.append((p, h, xa))
            thoang = [(p, h) for p, h, xa in neo if xa > .6] or [(p, h) for p, h, xa in sorted(neo, key=lambda x: -x[2])[:4]]
            g.nhan(_ten_duong(d), thoang, None, _gan(mau), 12, uu=1)
    # vạch chia và nhãn
    cat = _cat_truc(k)
    for v, chu in k.moc[0]:
        x = v * k.kx
        if v or k.goc[0]:
            g.duong((x, -.1), (x, .1), DEN, 1.1, tranh=.3, z=6)
            gan = [c for c in cat if abs(c - x) > .1]
            g.nhan(_chu(chu), [((x, 0), (0, -1)), ((x, 0), (0, 1))], None, DEN, 11, uu=0, cach=.05,
                   phat=lambda c, x=x, gan=gan: .5 * abs(c[0] - x) + 4 * any(abs(c[0] - z) < abs(c[0] - x) + .02 for z in gan))
    for v, chu in k.moc[1]:
        y = v * k.ky
        if v or k.goc[1]:
            g.duong((-.09, y), (.09, y), DEN, 1.0, tranh=.3, z=4)
            g.nhan(_chu(chu), (0, y), (-1, 0), DEN, 11, uu=0, cach=.05)
    for ten, x, y, _ in k.diem:
        p = k.cm(x, y)
        g.tron(p, .065, DEN, DEN, .6, z=8)
        if ten:
            g.nhan('\\text{' + ten + '}', p, (.5, 1), DEN, 11.5, uu=0, cach=.05)
    if not any(k.goc):
        if not any(ten == 'O' and math.hypot(*k.cm(x, y)) < .1 for ten, x, y, _ in k.diem):          # AI đã khai O là một điểm thì không ghi hai lần
            g.nhan('O', (0, 0), (-1, -1), DEN, 11.5, uu=1)
    elif not k.goc[0] and any(not v for v, _ in k.moc[0]):
        g.nhan('0', (0, 0), (0, -1), DEN, 11, uu=1, cach=.05)
    elif not k.goc[1] and any(not v for v, _ in k.moc[1]):
        g.nhan('0', (0, 0), (-1, 0), DEN, 11, uu=1, cach=.05)
    for t, p, h in ((m['truc'][0], (x1, 0), (.2, -1)), (m['truc'][1], (0, y1), (1, .15))):
        g.nhan(_ten_truc(t), p, h, DEN, 12, uu=0, cach=.03)
    return g


def _ten_truc(t) -> str:
    dv = str(t.get('dv') or '').strip()
    return _chu(t.get('ten')) + (' \\text{(' + _chu_dv(dv) + ')}' if dv else '')


def _mau(m) -> list:
    """Màu từng đường. Đoạn nét đứt không tên là phần kéo dài của đường khác (V–T kéo về O): mắt thấy cùng màu xanh đậm, máy đọc vẫn tách được."""
    ra, n, mut = [], 0, []
    for d in m['duong']:
        ds = _cac_diem(d)
        hai = [ds[0], ds[-1]]
        noi = any(math.isclose(a[0], b[0], rel_tol=1e-6, abs_tol=1e-9) and math.isclose(a[1], b[1], rel_tol=1e-6, abs_tol=1e-9) for a in hai for b in mut)          # đoạn nối tiếp của cùng một quá trình
        mut += hai
        phu = (noi or d.get('net') == 'dut') and not str(d.get('nhan') or '').strip() and len(m['duong']) > 1 and len(ra) < 8
        ra.append(f'#1B3A{0x7D + 9 * len(ra):02X}' if phu else MAU[n % len(MAU)])
        n += not phu
    return ra


def _gan(mau) -> str:
    """Màu mắt thường thấy giống hệt nhưng khác mã: đầu mũi tên và nhãn của đường không bị đọc nhầm là điểm của đường khi đọc ngược."""
    return mau[:5] + f'{min(255, int(mau[5:], 16) + 4):02X}'


def _chu(s) -> str:
    return re.sub(r'^-', '−', _phan_so(gon_lenh(str(s or '').strip().strip('$'))))


def _chu_dv(s) -> str:
    """Đơn vị viết kiểu LaTeX → chữ in được: "$\\mathrm{m/s^2}$" → m/s², "10^{-3} m" → 10⁻³ m."""
    s = re.sub(r'\\(?:mathrm|text|rm)(?![A-Za-z])|\$|\\[,;:! ]', '', str(s or '').replace('−', '-'))
    s = re.sub(r'\^\s*\{?\s*\\?circ\s*\}?|\\circ', '°', s).replace('\\Omega', 'Ω').replace('\\mu', 'μ').replace('\\cdot', '.').replace('\\times', '×')
    s = re.sub(r'\^\s*(?:\{\s*(-?\d+)\s*\}|(-?\d+))', lambda m: (m.group(1) or m.group(2)).translate(str.maketrans('-0123456789', '⁻⁰¹²³⁴⁵⁶⁷⁸⁹')), s)
    return re.sub(r'(?<!_)\{([^{}]*)\}', r'\1', s).strip()


def ve(m, duong_ra, dpi=300) -> dict:
    """Vẽ, rồi đọc ngược ảnh. Ném MoTaSai nếu mô tả sai hoặc ảnh không khớp mô tả."""
    loi = kiem(m)
    if loi:
        raise MoTaSai('; '.join(loi))
    k = _Khung(m)
    g = _dung(m, k)
    ra = g.xuat(duong_ra, dpi, LE)
    loi = doc_nguoc(duong_ra, m, g, k, dpi)
    if loi:
        raise MoTaSai('đọc ngược hình vừa vẽ thấy lệch: ' + '; '.join(loi[:3]))
    ra.update(theo_ti_le=True, so={})
    return ra


# ── đọc ngược ────────────────────────────────────────────────────────────────
def _du(d, x, y, k):
    """Khoảng cách trên giấy (cm) từ các điểm (x, y) tới đường, tính thẳng từ PHƯƠNG TRÌNH, không dùng lại các điểm đã vẽ. x, y: mảng numpy."""
    import numpy as np
    if d['kieu'] == 'gay':
        P, tot = np.stack([x * k.kx, y * k.ky], 1), None
        ds = [k.cm(float(so(a)), float(so(b))) for a, b in d['diem']]
        for a, b in zip(ds, ds[1:]):
            a, u = np.array(a), np.array(b) - np.array(a)
            t = np.clip(((P - a) @ u) / (u @ u), 0, 1)
            e = np.hypot(*(P - a - t[:, None] * u).T)
            tot = e if tot is None else np.minimum(tot, e)
        return tot
    v = {a: so(d.get(a) or 0) for a in KIEU[d['kieu']]}
    if d['kieu'] == 'sin':
        w = 2 * np.pi / v['T']
        du, doc = y - v['y0'] - v['A'] * np.cos(w * x + v['pha']), v['A'] * w * np.sin(w * x + v['pha'])
    elif d['kieu'] == 'hypebol':
        du, doc = y - v['k'] / x, v['k'] / x ** 2
    elif d['kieu'] == 'parabol':
        du, doc = y - (v['a'] * x + v['b']) * x - v['c'], 2 * v['a'] * x + v['b']
    else:
        e = v['y0'] * np.exp(-x * np.log(2) / v['T'])
        du, doc = y - e, e * np.log(2) / v['T']
    return np.abs(du) * k.ky / np.sqrt(1 + (doc * k.ky / k.kx) ** 2)


def _diem_anh(im, mau, g, dpi):
    """Toạ độ (cm trên giấy) của mọi điểm ảnh có đúng màu này."""
    import numpy as np
    r = np.array([int(mau[i:i + 2], 16) for i in (1, 3, 5)])
    yy, xx = np.nonzero((np.abs(im - r) <= 2).all(axis=2))
    return (xx + .5) / dpi * 2.54 + g.x0 - LE, (im.shape[0] - yy - .5) / dpi * 2.54 + g.y0 - LE


def doc_nguoc(anh, m, g, k, dpi) -> list:
    """Đọc lại ảnh: (1) mọi điểm ảnh của đường phải thoả phương trình, và đường phải đủ từ đầu tới cuối; (2) con số GHI ở nhãn, đọc lại
    thành trị số, phải rơi đúng chỗ có vạch, và nhãn phải nằm cạnh vạch ấy; (3) tên trục, đơn vị, tên điểm có mặt đủ. → [chỗ lệch]"""
    import numpy as np
    from PIL import Image
    with Image.open(anh) as f:
        im = np.asarray(f.convert('RGB')).astype(int)
    loi, goc = [], [so(t.get('tai_O') or 0) for t in m['truc']]
    moi = [_diem_anh(im, mau, g, dpi) for mau in _mau(m)]
    for n, (d, (X, Y)) in enumerate(zip(m['duong'], moi)):
        ten = f'đường {d.get("nhan") or n + 1}'
        if len(X) < 40:
            loi.append(f'{ten} không thấy trên ảnh')
            continue
        with np.errstate(all='ignore'):
            du = _du(d, X / k.kx + goc[0], Y / k.ky + goc[1], k)
        if not np.isfinite(du).all() or np.percentile(du, 99) > .05:
            loi.append(f'{ten} lệch phương trình tới {np.nanpercentile(du, 99):.2f} cm')
        ps = np.array([k.cm(x - goc[0], y - goc[1]) for x, y in _cac_diem(d, 61)])
        if d['kieu'] == 'gay':                              # rải điểm đều trên từng đoạn
            ps = np.concatenate([a + (b - a) * np.linspace(0, 1, 25)[:, None] for a, b in zip(ps, ps[1:])])
        if len(moi) > 1:                                    # hai đường trùng nhau một đoạn (hai xe cùng xuất phát): đoạn ấy mang màu của đường vẽ sau
            X, Y = (np.concatenate(z) for z in zip(*moi))
        xa = np.array([np.min((X - a) ** 2 + (Y - b) ** 2) ** .5 for a, b in ps])
        che = np.array([min([math.dist(p, k.cm(x, y)) for _, x, y, _ in k.diem] or [9]) < .16 for p in ps])      # chấm tròn của điểm có tên che mất đường
        dut = d.get('net') == 'dut' or d.get('mui_ten') or len(m['duong']) > 1
        if (xa[~che] > (.42 if dut else .06)).any():
            loi.append(f'{ten} vẽ thiếu một đoạn')
    toi = im.sum(axis=2) < 560

    def co_muc(x, y) -> bool:
        i, j = im.shape[0] - 1 - int(round((y - g.y0 + LE) / 2.54 * dpi)), int(round((x - g.x0 + LE) / 2.54 * dpi))
        return bool(toi[max(0, i - 2):i + 3, max(0, j - 2):j + 3].any())
    for i in (0, 1):
        vach = [(v, chu) for v, chu in k.moc[i] if v or k.goc[i]]
        for v, chu in vach:
            x = gia_tri_nhan(chu)
            x = v if x is None else x - goc[i]
            he = (k.kx, k.ky)[i]
            if not all(co_muc(*((x * he, e) if not i else (e, x * he))) for e in (-.07, .07)):
                loi.append(f'không có vạch chia ở chỗ nhãn "{chu}" chỉ tới')
            tam = [((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, r) for s, r in g.dat if s == _chu(chu)]
            gan = [min(vach, key=lambda w: math.dist(c[:2], (w[0] * he, 0) if not i else (0, w[0] * he)))[1] for c in tam if _ria(c[2], (v * he, 0) if not i else (0, v * he)) < .6]
            if chu not in gan:
                loi.append(f'nhãn "{chu}" không nằm cạnh vạch của nó')
    co = [s for s, _ in g.dat]
    can = [_chu(t.get('ten')) for t in m['truc']] + ['(' + _chu_dv(str(t['dv']).strip()) + ')' for t in m['truc'] if str(t.get('dv') or '').strip()] + [str(z['ten']) for z in m.get('diem') or [] if z.get('ten')]
    loi += [f'thiếu chữ "{c}" trên hình' for c in can if not any(c in s for s in co)]
    if g.de:
        loi.append('có nhãn bị đè lên nét vẽ')
    lac = _nhan_lac(m, k, g)
    return loi + ([lac] if lac else [])


def _ria(r, p) -> float:
    """Khoảng cách từ điểm p tới mép khung chữ r."""
    return math.hypot(max(r[0] - p[0], 0, p[0] - r[2]), max(r[1] - p[1], 0, p[1] - r[3]))
