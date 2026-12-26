# -*- coding: utf-8 -*-
"""HÌNH BỐ TRÍ mang số của bộ vẽ chung (core/ve_vecto.py), dùng khi tạo câu tương tự, đổi số liệu (docs/de-tuong-tu/KHUON.md mục 7).
Hình của ĐỀ: chỉ vẽ cái đề cho, không vẽ kết quả.

1. "bo_tri": con lắc, vật treo, thanh và dây, điện tích, mặt nghiêng, lò xo, trục toạ độ… ghép từ điểm, nét, góc, lực. Toạ độ tính bằng MÉT.
    {"loai": "bo_tri",
     "diem": [{"ten": "O", "x": 0, "y": 0, "kieu": "rong", "nhan": "O"}, {"ten": "B", "x": 0.25, "y": -0.43, "kieu": "vat", "nhan": "m"}],
     "net":  [{"tu": "O", "den": "B", "kieu": "day", "nhan": "50 cm"}],
     "goc":  [{"dinh": "O", "tu": "H", "den": "B", "nhan": "30°"}],
     "luc":  [{"tai": "B", "ten": "F_1", "do_lon": 3, "huong": 0, "nhan": "3 N"}],
     "khoi": [["A", "C", "D"]]}                                                        mặt nghiêng, nêm: đa giác tô nhạt
2. "mach": mạch điện một nguồn, các linh kiện mắc nối tiếp (nt) và song song (//).
    {"loai": "mach", "mach": "R1 nt (R2 // R3) nt K", "nguon": "E = 12 V, r = 1 Ω", "hai_dau": ["A", "B"],
     "linh_kien": [{"ten": "R1", "kieu": "tro", "nhan": "R_1 = 3 Ω"}, …]}
3. "bang": bảng số liệu mà đề gốc để dạng ảnh. {"loai": "bang", "hang": [["Lần đo", "1", "2"], ["T (s)", "2,01", "2,03"]]}

Số ghi trên hình phải khớp hình: đoạn ghi "30 cm" thì hai đầu cách nhau đúng 0,3 m; góc ghi "30°" thì hai cạnh hợp nhau đúng 30°.
"""
import re

from core.ve_do_thi import _chu_dv, _phan_so, gia_tri_nhan
from core.ve_vecto import DEN, NAVY, NET, PHU, Giay, MoTaSai, Nhan, cong, cuc, dai, goc_cua, gon_lenh, lenh_la, so, tru, vn

KIEU_DIEM = ('rong', 'cham', 'vat', 'hop', 'hop_treo', 'q+', 'q-', 'moc', 'rong_roc', 'ra', 'vao')
KIEU_NET = ('doan', 'dut', 'day', 'thanh', 'lo_xo', 'truc', 'gia', 'kich_thuoc')
LINH_KIEN = ('tro', 'bien_tro', 'den', 'A', 'V', 'tu', 'khoa', 'hop')
LUC = {'': 1, 'N': 1, 'kN': 1e3, 'mN': 1e-3, 'µN': 1e-6, 'μN': 1e-6}
DAI = {'km': 1e3, 'm': 1, 'dm': .1, 'cm': .01, 'mm': 1e-3, 'µm': 1e-6, 'μm': 1e-6, 'nm': 1e-9}
RONG, CAO = 6.2, 4.2                      # khổ hình trên giấy (cm)
TO = '#D5DEEC'
_SO_DV = re.compile(r'([-−]?\d+(?:,\d+)?(?:\.10\^\{?[-−]?\d+\}?)?)\s*(°|[a-zA-ZµμΩ][\wµμΩ/.²³]*)?')


def _do(s) -> str:
    """60^0, 60^{o}, 60^\\circ, 60º → 60°; căn và phân số viết trên một dòng."""
    return re.sub(r'\^\s*\{\s*(?:0|o|\\circ)\s*\}|\^\s*(?:\\circ|(?:0|o)(?!\w))|\\circ|º', '°', _phan_so(gon_lenh(s)))


def _doc(nhan) -> tuple:
    """Con số cuối cùng trong nhãn và đơn vị của nó: "l = 30 cm" → (30.0, 'cm'); "F_1" → (None, '')."""
    s = re.sub(r'\\(?:mathrm|text)\s*|[${}]', '', re.sub(r'\\[,;: ]', ' ', re.sub(r'_\{[^}]*\}|_\w', '', _do(nhan))))
    can = re.search(r'(?<![\w√/])(-?(?:\d+(?:,\d+)?)?√\d+(?:/\d+)?)\s*(°|[A-Za-zµμΩ][\wµμΩ/.²³]*)?\s*$', s)
    if can and gia_tri_nhan(can.group(1)) is not None:      # 5√2 cm, √3/2 m
        return gia_tri_nhan(can.group(1)), can.group(2) or ''
    ds = [m for m in _SO_DV.finditer(s)                     # bỏ số nằm trong tên (Đ1, α1), trong l/2, a√2, và hệ số của kí hiệu (5λ, 2α)
          if not re.search(r"(?:[^\W\d_]['′]?|[/√]\s*)$", s[:m.start()])
          and not re.match(r'[α-λν-ω]', m.group(2) or '') and not (not m.group(2) and re.match(r'\s*[/√\\α-λν-ω]', s[m.end():]))]
    return (so(ds[-1].group(1).replace('−', '-')), ds[-1].group(2) or '') if ds else (None, '')


# ── 1. bố trí ────────────────────────────────────────────────────────────────
class _BoTri:
    def __init__(self, m):
        self.P, self.d, self.mep = {}, {}, {}
        for z in m.get('diem') or []:
            t = str(z.get('ten') or '')
            if not t or t in self.P:
                raise MoTaSai(f'tên điểm "{t}" trống hoặc bị trùng')
            if (z.get('kieu') or 'rong') not in KIEU_DIEM:
                raise MoTaSai(f'điểm {t}: kiểu lạ "{z.get("kieu")}"')
            self.P[t], self.d[t] = (so(z.get('x'), f'x của {t}'), so(z.get('y'), f'y của {t}')), z
        if not self.P:
            raise MoTaSai('hình chưa có điểm nào')
        self.net = [dict(z, kieu=z.get('kieu') or 'doan') for z in m.get('net') or []]
        self.goc, self.luc, self.khoi = m.get('goc') or [], m.get('luc') or [], m.get('khoi') or []
        can = [(z.get(a), 'nét') for z in self.net for a in ('tu', 'den')] + [(z.get(a), 'góc') for z in self.goc for a in ('dinh', 'tu', 'den')]
        for t, gi in can + [(z.get('tai'), 'lực') for z in self.luc] + [(t, 'khối') for x in self.khoi for t in x]:
            if t not in self.P:
                raise MoTaSai(f'{gi} nhắc tới điểm "{t}" chưa khai')
        for z in self.net:
            if z['kieu'] not in KIEU_NET:
                raise MoTaSai(f'nét {z["tu"]}{z["den"]}: kiểu lạ "{z["kieu"]}"')
            if self.dai(z) <= 0:
                raise MoTaSai(f'nét {z["tu"]}{z["den"]}: hai đầu trùng nhau')
        self.mat = {t: self._mat_do(t) for t, z in self.d.items() if z.get('kieu') == 'hop'}
        x, y = zip(*self.P.values())
        w, h = max(x) - min(x), max(y) - min(y)
        if not w and not h:
            if not self.luc:
                raise MoTaSai('các điểm trùng nhau')
            w = 1.0
        self.k = min(RONG / w if w else 9e99, CAO / h if h else 9e99)
        self.Q = {t: ((p[0] - min(x)) * self.k, (p[1] - min(y)) * self.k) for t, p in self.P.items()}
        self.ban_kinh = {}
        for r in [t for t, z in self.d.items() if z.get('kieu') == 'rong_roc']:       # dây thòng xuống từ mép ròng rọc, vật treo thẳng dưới mép ấy
            treo = [c for z in self.net if z['kieu'] == 'day' and r in (z['tu'], z['den']) for c in (z['tu'], z['den'])
                    if c != r and self.d[c].get('kieu') in ('hop_treo', 'vat') and abs(self.Q[c][0] - self.Q[r][0]) < .35 * abs(self.Q[c][1] - self.Q[r][1])]
            len_tren = sum(z['kieu'] in ('day', 'doan') and r in (z['tu'], z['den']) and self.Q[z['tu'] if z['den'] == r else z['den']][1] > self.Q[r][1] + .1 for z in self.net)
            self.ban_kinh[r] = R = .42 if len(treo) == 2 else .3
            con_day = any(z['kieu'] == 'day' and r in (z['tu'], z['den']) and (c := z['tu'] if z['den'] == r else z['den']) not in treo and self.Q[c][1] <= self.Q[r][1] + .1 for z in self.net)
            if len(treo) == 1 and len_tren >= 2 and not con_day:      # ròng rọc động: vật treo ở trục; còn dây khác vắt qua thì là ròng rọc cố định gắn giá
                continue
            khac = [q[0] for t, q in self.Q.items() if t != r and t not in treo]
            ben = [-1, 1] if len(treo) == 2 else [1 if not khac or sum(khac) / len(khac) <= self.Q[r][0] else -1]
            for c, s in zip(sorted(treo, key=lambda c: self.Q[c][0]), ben):
                dx, keo, con = self.Q[r][0] + s * R - self.Q[c][0], {c}, [c]
                while con:                                  # cái gì nối thẳng đứng bên dưới vật (dây xuống vật thứ hai, đường ghi độ cao) thì đi theo
                    t = con.pop()
                    for z in self.net:
                        if t in (z['tu'], z['den']):
                            k = z['tu'] if z['den'] == t else z['den']
                            if k != r and k not in keo and abs(self.P[k][0] - self.P[t][0]) < 1e-9 * max(1, abs(self.P[t][0])) and self.P[k][1] < self.P[t][1]:
                                keo.add(k)
                                con.append(k)
                for t in keo:
                    self.Q[t] = (self.Q[t][0] + dx, self.Q[t][1])
                self.mep[c, r] = self.mep[r, c] = (self.Q[r][0] + s * R, self.Q[r][1])
        self.G = (sum(q[0] for q in self.Q.values()) / len(self.Q), sum(q[1] for q in self.Q.values()) / len(self.Q))

    def _mat_do(self, t):
        """Khối hộp ở điểm t tựa vào mặt nào → góc của mặt (pháp tuyến góc + 90° hướng ra phía có khối). Không có mặt nào thì theo số khai."""
        p, ds, khai = self.P[t], [], self.d[t].get('goc')
        khai = None if khai in (None, '') else so(khai)
        for x in self.khoi:
            q = [self.P[a] for a in x]
            s = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1])) > 0 else -1
            ds += [(a, b, goc_cua(tru(a, b) if s > 0 else tru(b, a))) for a, b in zip(q, q[1:] + q[:1])]      # pháp tuyến hướng ra ngoài nêm
        for z in self.net:
            if z['kieu'] in ('gia', 'doan', 'thanh') and t not in (z['tu'], z['den']):
                a, b = self.P[z['tu']], self.P[z['den']]
                u = tru(b, a)
                ds.append((a, b, self._ben_co_khoi(t, goc_cua(u if u[0] > 0 or (u[0] == 0 and u[1] < 0) else tru(a, b)), khai)))
        for a, b, g in ds:
            u, v = tru(b, a), tru(p, a)
            L = dai(u)
            f = (u[0] * v[0] + u[1] * v[1]) / (L * L or 1)
            if L and 0 < f < 1 and abs(u[0] * v[1] - u[1] * v[0]) / L < .012 * L:
                return g
        return khai or 0

    def _ben_co_khoi(self, t, g, khai) -> float:
        """Sàn, tường là một nét: khối ở phía nào? Theo góc AI khai; không khai thì mặt nằm nghiêng để khối ở trên, tường đứng thì xem lực ép và các điểm khác."""
        lech = lambda a: abs((a + 180) % 360 - 180)  # noqa: E731
        if khai is not None:
            return g if lech(khai - g) <= lech(khai - g - 180) else g + 180
        n = cuc(1, g + 90)
        if abs(n[1]) > .25:
            return g
        canh = {z[x] for z in self.goc if z['dinh'] == t for x in ('tu', 'den')}       # điểm chỉ dùng để vẽ góc của lực thì không tính
        lo = sum((q[0] - self.P[t][0]) * n[0] + (q[1] - self.P[t][1]) * n[1] for a, q in self.P.items() if a not in canh)
        if abs(lo) > 1e-9 * max(1, *(abs(a) for q in self.P.values() for a in q)):       # các điểm khác của hình nằm bên nào thì khối ở bên ấy
            return g if lo > 0 else g + 180
        ep = sum(so(z.get('do_lon')) * sum(x * y for x, y in zip(cuc(1, so(z.get('huong'))), n)) for z in self.luc if z.get('tai') == t)
        return g + 180 if ep > 1e-9 else g

    def dai(self, z):
        return dai(tru(self.P[z['den']], self.P[z['tu']]))

    def goc_that(self, z):
        a, b = (tru(self.P[z[x]], self.P[z['dinh']]) for x in ('tu', 'den'))
        if not dai(a) or not dai(b):
            raise MoTaSai(f'góc tại {z["dinh"]}: cạnh có độ dài 0')
        return abs((goc_cua(a) - goc_cua(b) + 180) % 360 - 180)


def _tren(a, b, p) -> bool:
    u, v = tru(b, a), tru(p, a)
    return abs(u[0] * v[1] - u[1] * v[0]) < .02 * dai(u) ** 2


def _moc(b) -> list:
    """[(số ghi, vị trí, tên)] của các vạch trên trục; chữ O là số 0."""
    ra = [(0. if str(z.get('nhan') or '').strip(' $') == 'O' else _doc(z.get('nhan'))[0], b.P[t], t) for t, z in b.d.items()
          if z.get('kieu') == 'moc' or (str(z.get('nhan') or '').strip(' $') == 'O' and any(n['kieu'] == 'truc' and _tren(b.P[n['tu']], b.P[n['den']], b.P[t]) for n in b.net))]
    return [x for x in ra if x[0] is not None] if any(b.d[x[2]].get('kieu') == 'moc' for x in ra) else []


def _kiem_bo_tri(m) -> list:
    b, loi = _BoTri(m), []
    for z in b.net:
        v, dv = _doc(z.get('nhan'))
        if v is None:
            continue
        ten = f'{z["tu"]}{z["den"]}'
        if dv in DAI:
            if abs(v * DAI[dv] - b.dai(z)) > .012 * b.dai(z):
                loi.append(f'đoạn {ten} ghi {vn(v)} {dv} mà toạ độ cho {vn(b.dai(z) / DAI[dv])} {dv}')
        elif not dv:
            loi.append(f'nhãn "{z["nhan"]}" của đoạn {ten} có số mà không có đơn vị')
    for z in b.goc:
        v, dv = _doc(z.get('nhan'))
        that = b.goc_that(z)
        if v is not None and (dv != '°' or abs(v - that) > .6):
            loi.append(f'góc tại {z["dinh"]} ghi "{z["nhan"]}" mà toạ độ cho {vn(that)}°')
    for z in b.luc:
        L = so(z.get('do_lon'), f'độ lớn {z.get("ten")}')
        so(z.get('huong'), f'hướng của {z.get("ten")}')
        v, dv = _doc(z.get('nhan'))
        v = v and v * LUC.get(dv, 1)
        if L <= 0:
            loi.append(f'lực {z.get("ten")} phải có độ lớn dương')
        elif v is not None and abs(abs(v) - L) > .012 * L:
            loi.append(f'lực {z.get("ten")} ghi "{z["nhan"]}" mà "do_lon" là {vn(L)}')
    for z in b.net:                                     # trên mỗi trục toạ độ, số ghi phải tăng theo chiều mũi tên
        if z['kieu'] == 'truc':
            u = tru(b.P[z['den']], b.P[z['tu']])
            ds = sorted((v, (p[0] * u[0] + p[1] * u[1])) for v, p, t in _moc(b) if _tren(b.P[z['tu']], b.P[z['den']], p))
            if any(c[1] <= a[1] for a, c in zip(ds, ds[1:]) if c[0] > a[0]):
                loi.append('số ghi trên trục phải tăng dần theo chiều mũi tên')
    cac = [[(v, p) for v, p, _ in _moc(b) if _tren(b.P[z['tu']], b.P[z['den']], p)] for z in b.net if z['kieu'] == 'truc'] or [[(v, p) for v, p, _ in _moc(b)]]
    for moc in cac:
        if len(moc) < 2:
            continue                                    # các mốc trên một trục phải cách đều theo đúng con số ghi
        (v0, p0), (v1, p1) = min(moc), max(moc)
        for v, p in moc:
            f = (v - v0) / (v1 - v0) if v1 != v0 else 0
            if dai(tru(p, cong(p0, tru(p1, p0), f))) > .012 * dai(tru(p1, p0)):
                loi.append(f'mốc {vn(v)} đặt sai chỗ trên trục')
    return loi


def _xau_bo_tri(m) -> str:
    b = _BoTri(m)
    hien = [t for t, z in b.d.items() if (z.get('kieu') or 'rong') != 'rong']
    for i, a in enumerate(hien):
        for c in hien[i + 1:]:
            if 0 < dai(tru(b.Q[a], b.Q[c])) < .62:
                return f'{a} và {c} quá sát nhau'
    for z in b.net:
        if z.get('nhan') and b.dai(z) * b.k < .7:
            return f'đoạn {z["tu"]}{z["den"]} quá ngắn'
    for z in b.goc:
        if b.goc_that(z) < 9:
            return 'góc quá nhỏ'
    L = [so(z['do_lon']) for z in b.luc]
    return 'các lực chênh nhau quá nhiều' if L and max(L) > 6 * min(L) else ''


def _lo_xo(g, a, b):
    u = tru(b, a)
    L = dai(u)
    u = (u[0] / L, u[1] / L)
    n, dau, vong = (-u[1], u[0]), min(.3, L * .15), 9
    ps = [a, cong(a, u, dau)]
    for i in range(vong * 2):
        ps.append(cong(cong(a, u, dau + (L - 2 * dau) * (i + .5) / (vong * 2)), n, .17 if i % 2 else -.17))
    g.gay(ps + [cong(b, u, -dau), b], NET, 1.1)


def _gach(g, a, b, xa):
    """Giá đỡ, mặt đất: đường đậm có gạch chéo ở phía không có vật."""
    u = tru(b, a)
    L = dai(u)
    u = (u[0] / L, u[1] / L)
    n = (-u[1], u[0])
    s = -1 if (xa[0] - a[0]) * n[0] + (xa[1] - a[1]) * n[1] > 0 else 1
    g.duong(a, b, NET, 1.6, z=4)
    for i in range(int(L / .26)):
        p = cong(a, u, .13 + i * .26)
        g.duong(p, cong(cong(p, n, .17 * s), u, .13), NET, .8, tranh=.3)


def _ngang_truc(b, t) -> tuple:
    """Hướng vuông góc với trục toạ độ đi qua vạch t."""
    for z in b.net:
        if z['kieu'] == 'truc' and _tren(b.Q[z['tu']], b.Q[z['den']], b.Q[t]):
            u = tru(b.Q[z['den']], b.Q[z['tu']])
            return (-u[1] / dai(u), u[0] / dai(u))
    return (0, 1)


def _phia_co_vat(b, z):
    """Một điểm ở phía có vật của giá đỡ z: gạch chéo vẽ ở phía kia."""
    p, q = b.Q[z['tu']], b.Q[z['den']]
    for t, f in b.mat.items():
        if _tren(p, q, b.Q[t]):
            return cong(b.Q[t], cuc(1, f + 90))
    L, n = dai(tru(q, p)), (p[1] - q[1], q[0] - p[0])
    if abs(sum((b.G[i] - p[i]) * n[i] for i in (0, 1))) > .02 * L:
        return b.G
    treo = any(x.get('kieu') == 'hop_treo' for x in b.d.values())
    return cong(p, n if (n[1] > 0) != treo else (-n[0], -n[1]))


def _ve_bo_tri(m) -> Giay:
    b, g = _BoTri(m), Giay()
    Q, G = b.Q, b.G
    for x in b.khoi:
        g.da_giac([Q[t] for t in x], '#EEF1F6', NET, 1.2, z=1)
    canh = {t: [] for t in Q}
    giua_khoi = {t: cong(Q[t], cuc(1, f + 90), .31) for t, f in b.mat.items()}         # khối hộp: dây, lò xo, lực đều đặt ở giữa khối
    tam, theo, dung_yen = {**Q, **giua_khoi}, {}, set()
    canh_goc = [{c['dinh'], x} for c in b.goc for x in (c['tu'], c['den'])]            # đoạn là cạnh của một góc có ghi trên hình

    def tu_do(y):
        """Đầu dây không buộc vào đâu: không tên, không nằm trên trần, tường hay khối nào."""
        if (b.d[y].get('kieu') or 'rong') != 'rong' or b.d[y].get('nhan') or sum(y in (c['tu'], c['den']) for c in b.net) != 1:
            return False
        doan = [(c['tu'], c['den']) for c in b.net if c['kieu'] in ('gia', 'doan', 'thanh', 'truc') and y not in (c['tu'], c['den'])] + [(x[i], x[(i + 1) % len(x)]) for x in b.khoi for i in range(len(x))]
        gan = lambda a, c: _tren(a, c, Q[y]) and -.02 <= sum(u * v for u, v in zip(tru(Q[y], a), tru(c, a))) / max(dai(tru(c, a)) ** 2, 1e-12) <= 1.02  # noqa: E731
        return not any(gan(Q[a], Q[c]) for a, c in doan)
    for z in b.net:
        p, q, k = Q[z['tu']], Q[z['den']], z['kieu']
        if k in ('day', 'lo_xo', 'thanh', 'doan', 'dut') and (z['tu'] in b.mat or z['den'] in b.mat):
            for x, y in ((z['tu'], z['den']), (z['den'], z['tu'])):
                if x in b.mat and y not in b.mat:
                    n = cuc(1, b.mat[x] + 90)
                    cao = sum((Q[y][i] - Q[x][i]) * n[i] for i in (0, 1))
                    neo = [a for c in b.goc if c['dinh'] == x and y in (c['tu'], c['den']) for a in (c['tu'], c['den'])
                           if a != y and any({c2['tu'], c2['den']} == {x, a} and c2['kieu'] != 'dut' for c2 in b.net) and not tu_do(a)]        # cạnh kia của góc là dây đã buộc
                    xa = b.d[y].get('kieu') == 'rong_roc' and abs(.31 - cao) > .8 * b.ban_kinh[y]      # san ngang thì dây rời khỏi ròng rọc
                    if k == 'dut' and neo:                          # nét đứt và dây chung đỉnh góc
                        tam = {**tam, x: Q[x]}
                    elif not xa and abs(cao) < (.02 if {x, y} in canh_goc else .25) * dai(tru(Q[y], Q[x])):        # dây, lò xo song song mặt đỡ: đầu kia ngang với giữa khối
                        tam = {**tam, y: cong(Q[y], n, .31 - cao)}
                        if any(f['tai'] == y for f in b.luc) and (b.d[y].get('kieu') or 'rong') == 'rong':      # lực kéo đặt ở đầu dây đi theo dây
                            theo[y] = tam[y]
                    elif tu_do(y):                                  # đầu dây tự do: dời cả dây, góc không đổi
                        tam = {**tam, y: cong(Q[y], n, .31)}
                        theo[y] = tam[y]
                    elif {x, y} in canh_goc:                        # góc có ghi trên hình: giữ đúng góc, dây buộc ở chỗ khai
                        tam = {**tam, x: Q[x]}
                        dung_yen.add(x)
                    elif k == 'dut':                                # đường cao, đường gióng: giữ nguyên hướng
                        tam = {**tam, x: Q[x]}
            p, q = tam[z['tu']], tam[z['den']]
            tam = {**tam, **{t: theo.get(t, Q[t]) for t in (z['tu'], z['den']) if t not in b.mat}, **{t: giua_khoi[t] for t in (z['tu'], z['den']) if t in b.mat}}
        if (z['tu'], z['den']) in b.mep:
            p, q = (b.mep[z['tu'], z['den']] if b.d[t].get('kieu') == 'rong_roc' else Q[t] for t in (z['tu'], z['den']))
        canh[z['tu']].append(tru(q, p))
        canh[z['den']].append(tru(p, q))
        u, L = tru(q, p), dai(tru(q, p))
        u = (u[0] / L, u[1] / L)
        n = (-u[1], u[0])
        giua = cong(p, u, L / 2)
        ngoai = n if (giua[0] - G[0]) * n[0] + (giua[1] - G[1]) * n[1] > 1e-6 else (-n[0], -n[1])
        if abs((giua[0] - G[0]) * n[0] + (giua[1] - G[1]) * n[1]) < 1e-3:
            ngoai = n if n[1] > 0 else (-n[0], -n[1])
        if k != 'kich_thuoc' and (z['tu'] in b.mat or z['den'] in b.mat):         # nhãn của dây, lò xo nằm phía trên mặt đỡ
            nn = cuc(1, b.mat.get(z['tu'], b.mat.get(z['den'])) + 90)
            ngoai = n if n[0] * nn[0] + n[1] * nn[1] > 0 else (-n[0], -n[1])
        if k == 'lo_xo':
            _lo_xo(g, p, q)
        elif k == 'gia':
            _gach(g, p, q, _phia_co_vat(b, z))
        elif k == 'truc':
            q2 = cong(q, u, .55)
            g.duong(p, cong(q2, u, -.14), DEN, 1.0, z=2)
            g.dau(q2, u, DEN, .22, 3)
            if z.get('nhan'):
                g.nhan(_c(z['nhan']), q2, (0, -1) if abs(u[1]) < .5 else (1, 0), DEN, 12)
            continue
        elif k == 'kich_thuoc':
            a, c = cong(p, ngoai, .62), cong(q, ngoai, .62)
            for x, y in ((p, a), (q, c)):
                g.duong(cong(x, ngoai, .12), cong(y, ngoai, .08), PHU, .7, tranh=.3)
            g.duong(cong(a, u, .15), cong(c, u, -.15), DEN, .8)
            g.dau(a, (-u[0], -u[1]), DEN, .2, 3)
            g.dau(c, u, DEN, .2, 3)
            giua = cong(giua, ngoai, .62)
        else:
            g.duong(p, q, PHU if k == 'dut' else NET, {'thanh': 3.2, 'dut': .95}.get(k, 1.2), (4, 2.6) if k == 'dut' else None, z=3)
        if z.get('nhan'):
            neo = [giua] + ([cong(giua, u, L * f) for f in (-.14, .14, -.27, .27)] if L > 1.5 else [])
            g.nhan(_c(z['nhan']), [(x, ngoai) for x in neo] + [(x, (-ngoai[0], -ngoai[1])) for x in neo], None, DEN, 11.5, uu=2, cach=.08 if k == 'lo_xo' else 0)
    for i, z in enumerate(b.goc):
        a, c = (tru(Q[z[x]], Q[z['dinh']]) for x in ('tu', 'den'))
        lech = b.goc_that(z)
        r = max(.38, min(1.15 if lech < 40 else .75, .5 * min(dai(a), dai(c)))) + .18 * sum(y['dinh'] == z['dinh'] for y in b.goc[:i])
        g.cung(Q[z['dinh']] if z['dinh'] in dung_yen else tam[z['dinh']], goc_cua(a), goc_cua(c), r, _c(z.get('nhan')) if z.get('nhan') and not abs(lech - 90) < .3 else None)
    for t, z in b.d.items():
        p, k = Q[t], z.get('kieu') or 'rong'
        if k in ('q+', 'q-'):
            g.dien_tich(p, 1 if k == 'q+' else -1)
        elif k == 'vat':
            g.tron(p, .18, '#C9D3E2', NAVY, 1.1)
        elif k == 'rong_roc':
            g.tron(p, b.ban_kinh.get(t, .3), 'white', NET, 1.2)
            g.tron(p, .05, DEN, DEN, .5, z=8)
        elif k == 'cham':
            g.tron(p, .06, DEN, DEN, .6)
        elif k in ('ra', 'vao'):                            # vectơ vuông góc với mặt phẳng hình: ⊙ hướng ra, ⊗ hướng vào
            g.tron(p, .2, 'white', DEN, 1.1)
            if k == 'ra':
                g.tron(p, .06, DEN, DEN, .5, z=8)
            else:
                for f in (45, 135):
                    g.duong(cong(p, cuc(.19, f)), cong(p, cuc(.19, f + 180)), DEN, 1.1, z=8)
        elif k == 'moc':
            n = _ngang_truc(b, t)
            g.duong(cong(p, n, -.1), cong(p, n, .1), DEN, 1.1, tranh=.3, z=4)
        elif k in ('hop', 'hop_treo'):
            f = b.mat[t] if k == 'hop' else so(z.get('goc') or 0)
            u, n = cuc(1, f), cuc(1, f + 90)
            w, h = (1.0, .62) if k == 'hop' else (.56, .5)
            o = cong(p, u, -w / 2) if k == 'hop' else cong(cong(p, u, -w / 2), n, -h)
            hop = [o, cong(o, u, w), cong(cong(o, u, w), n, h), cong(o, n, h)]
            g.da_giac(hop, TO, NAVY, 1.2, z=5, tranh=False)
            tam[t] = cong(p, n, h / 2 if k == 'hop' else -h / 2)
            xs, ys = zip(*hop)
            g.hop.append((min(xs), min(ys), max(xs), max(ys)))
    if b.luc:
        kv = 2.0 / max(so(z['do_lon']) for z in b.luc)
        for z in b.luc:
            v = cuc(max(so(z['do_lon']) * kv, .6), so(z['huong']))
            canh[z['tai']].append(v)
            g.vecto(tam[z['tai']], v, NAVY, 1.8)
            chu = _nhan_luc(z.get('ten'), z.get('nhan'))
            if chu:
                n = (-v[1], v[0])
                g.nhan(chu, [(cong(tam[z['tai']], v), v), (cong(tam[z['tai']], v, .8), n), (cong(tam[z['tai']], v, .8), (-n[0], -n[1]))], None, NAVY, 12.5, uu=0)
    for t, z in b.d.items():
        if not z.get('nhan'):
            continue
        k = z.get('kieu') or 'rong'
        ds = [(v[0] / dai(v), v[1] / dai(v)) for v in canh[t]]
        h = (-sum(v[0] for v in ds), -sum(v[1] for v in ds))
        if k == 'moc':
            h = _ngang_truc(b, t)
            h = (0, -1) if abs(h[1]) > .7 else (-1, 0)
        elif dai(h) < .25:
            h = tru(Q[t], G) if dai(tru(Q[t], G)) > .3 else (0, 1)
            h = (0, 1) if ds and all(abs(v[1]) < .1 for v in ds) else h
        if k == 'hop':                                      # nhãn khối đặt phía trên hoặc hai bên, tránh hướng có dây, có lực
            u, n = cuc(1, b.mat[t]), cuc(1, b.mat[t] + 90)
            ds2 = [w for w in (n, u, (-u[0], -u[1]), cong(n, u), cong(n, u, -1)) if all((w[0] * v[0] + w[1] * v[1]) / dai(w) < .8 for v in ds)]
            if ds2:
                g.nhan(_c(z['nhan'], True), [(tam[t], w) for w in ds2], None, DEN, 12, uu=1, cach=.34)
                continue
        g.nhan(_c(z['nhan'], True), tam[t] if k.startswith('hop') else Q[t], h, DEN, 12, uu=1,
               cach={'q+': .17, 'q-': .17, 'vat': .16, 'rong_roc': b.ban_kinh.get(t, .3) - .02, 'hop': .34, 'hop_treo': .34, 'moc': .08, 'ra': .2, 'vao': .2}.get(k, .05))
    return g


def _ten_luc(s) -> str:
    """F1, F_{1}, $F_1$ → F_1 · F_ms, F_{ms} → F_{ms}; không phải tên lực thì ''."""
    s = re.sub(r'\\vec\{((?:[^{}]|\{[^{}]*\})*)\}|\\(?:text|mathrm)\{([^{}]*)\}', lambda m: m.group(1) or m.group(2) or '', re.sub(r'[\s$]', '', gon_lenh(s)))
    m = re.fullmatch(r"([^\W\d_]{1,2}?)(?:_(?:\{(\w+)\}|(\w+))|(\d*))(['′]?)", s)
    if not m:
        return ''
    chi = m.group(2) or m.group(3) or m.group(4) or ''
    return m.group(1) + (f'_{{{chi}}}' if len(chi) > 1 else f'_{chi}' if chi else '') + m.group(5)


def _nhan_luc(ten, ghi) -> str:
    """Chữ cạnh mũi tên lực: tên có mũi tên trên đầu, số đề cho trong ngoặc. Nhãn chỉ nhắc lại tên thì ghi một lần."""
    t = _ten_luc(ten) or str(ten or '').strip()
    ghi = '' if _ten_luc(ghi) and _ten_luc(ghi) == t else str(ghi or '').strip()
    truoc = re.match(r'\s*\$?([^=]+?)\s*=\s*(.+)$', ghi)
    if t and truoc and _ten_luc(truoc.group(1)) == t:       # "F_1 = 3 N" cạnh lực F_1
        ghi = truoc.group(2)
    return (f'\\vec{{{t}}}' if t else '') + (f' ({_c(ghi)})' if t and ghi else _c(ghi))


def _c(s, ten=False) -> str:
    """Nhãn → chữ cho bộ vẽ: đơn vị đứng thẳng, tên điểm là chữ in hoa thì đứng thẳng như SGK."""
    s = re.sub(r'\\[,;: ]', ' ', _do(str(s or '').strip().replace('$', '')))
    s = re.sub(r'\\(?:mathrm|text)\s*\{([^{}]*)\}', r'\1', s)
    s = re.sub(r'^([^\W\d_])(\d)(?=$|\s*=)', r'\1_\2', s)
    if ten and re.fullmatch(r"[A-Z]['′]?", s):
        return '\\text{' + s + '}'
    s = re.sub(r'(?<![\w,.)}])-(?=\d)', '−', re.sub(r'\((k?m|[dcmµμn]m|m?[NVA]|k?g|s)\)$', r'(\\text{\1})', s))
    s = re.sub(r'(\^\{−?\d+\})\s*([A-Za-zµμΩ][\wµμΩ/.²³]*)', r'\1 \\text{\2}', s)
    return re.sub(r'(?<=\d)(\s*)([A-Za-zµμΩ][\wµμΩ/.²³]*)', r' \\text{\2}', s)


# ── 2. mạch điện ─────────────────────────────────────────────────────────────
def _phan_tich(s) -> tuple:
    """"R1 nt (R2 // R3)" → ('nt', ['R1', ('//', ['R2', 'R3'])])"""
    tk = re.findall(r'//|[()]|[A-Za-zĐđ][\wĐđ]*|\S', str(s or ''))
    i = 0

    def mot():
        nonlocal i
        if i >= len(tk):
            raise MoTaSai('sơ đồ mạch bị cụt')
        t = tk[i]
        i += 1
        if t == '(':
            r = day()
            if i >= len(tk) or tk[i] != ')':
                raise MoTaSai('sơ đồ mạch thiếu dấu ngoặc')
            i += 1
            return r
        if t in ('nt', '//', ')') or not re.match(r'[A-Za-zĐđ]', t):
            raise MoTaSai(f'sơ đồ mạch: "{t}" đặt sai chỗ')
        return t

    def nhanh(dau, con):
        nonlocal i
        ds = [con()]
        while i < len(tk) and tk[i] == dau:
            i += 1
            ds.append(con())
        return ds[0] if len(ds) == 1 else (dau, ds)

    def day():
        return nhanh('nt', lambda: nhanh('//', mot))
    r = day()
    if i < len(tk):
        raise MoTaSai(f'sơ đồ mạch: không hiểu từ chỗ "{tk[i]}"')
    return r


def _la(cay) -> list:
    return [cay] if isinstance(cay, str) else [x for c in cay[1] for x in _la(c)]


_HAI_DIEM = re.compile(r'(?:hai điểm|hai đầu|giữa|đoạn mạch|các điểm)\s+\$?([A-Z])\$?\s*(?:,|và)\s*\$?([A-Z])\$?(?![\w])')


def _kiem_mach(m, de=None) -> list:
    la, lk = _la(_phan_tich(m.get('mach'))), {str(z.get('ten')): z for z in m.get('linh_kien') or []}
    loi = [f'linh kiện {t} có trong sơ đồ mà chưa khai' for t in la if t not in lk] + [f'linh kiện {t} khai mà không có trong sơ đồ' for t in lk if t not in la]
    if len(set(la)) < len(la) or len(lk) < len(m.get('linh_kien') or []):
        loi.append('một linh kiện xuất hiện hai lần')
    for t, z in lk.items():
        if z.get('kieu') not in LINH_KIEN:
            loi.append(f'linh kiện {t}: kiểu lạ "{z.get("kieu")}"')
        v, dv = _doc(z.get('nhan'))
        if v is not None and not dv:
            loi.append(f'nhãn "{z["nhan"]}" có số mà không có đơn vị')
    cap = _HAI_DIEM.search(de or '')
    if cap and not set(cap.groups()) <= {re.sub(r'[\s$]', '', str(x)) for x in m.get('hai_dau') or []}:
        loi.append(f'đề nhắc tới hai điểm {cap.group(1)}, {cap.group(2)} mà hình không có')
    if len(m.get('hai_dau') or []) not in (0, 2):
        loi.append('"hai_dau" phải có đúng hai tên')
    if not str(m.get('nguon') or '').strip() and len(m.get('hai_dau') or []) != 2:
        loi.append('mạch phải có nguồn, hoặc tên hai đầu mạch ở "hai_dau"')
    return loi


class _Mach:
    def __init__(self, m):
        self.lk, self.g = {z['ten']: z for z in m['linh_kien']}, Giay()

    def co(self, c) -> tuple:
        """→ (rộng, cao phía trên dây, cao phía dưới dây)"""
        if isinstance(c, str):
            n = _c(self.lk[c].get('nhan'))
            return max(1.35, (Nhan(n, 11.5).rong if n else 0) + .4), .74 if n else .34, .32
        ds = [self.co(x) for x in c[1]]
        if c[0] == 'nt':
            return sum(d[0] for d in ds), max(d[1] for d in ds), max(d[2] for d in ds)
        cao = sum(d[1] + d[2] for d in ds)
        giua = ds[0][1] + (cao - ds[0][1] - ds[-1][2]) / 2
        return max(d[0] for d in ds) + .7, giua, cao - giua

    def ve(self, c, x, y, w):
        """Vẽ cụm c trên dây nằm ngang từ (x, y) dài w."""
        g = self.g
        if isinstance(c, str):
            return self.mot(self.lk[c], x, y, w)
        ds = [self.co(z) for z in c[1]]
        if c[0] == 'nt':
            them = (w - sum(d[0] for d in ds)) / len(ds)
            for z, d in zip(c[1], ds):
                self.ve(z, x, y, d[0] + them)
                x += d[0] + them
            return
        a, b, tren = x + .2, x + w - .2, y + self.co(c)[1]
        ys = []
        for z, d in zip(c[1], ds):
            yy = tren - d[1]
            self.ve(z, a, yy, b - a)
            ys.append(yy)
            tren -= d[1] + d[2]
        for u in (a, b):
            g.duong((u, ys[0]), (u, ys[-1]), NET, 1.1)
            g.tron((u, y), .05, DEN, DEN, .5)
        g.duong((x, y), (a, y), NET, 1.1)
        g.duong((b, y), (x + w, y), NET, 1.1)

    def mot(self, z, x, y, w):
        g, k, c = self.g, z['kieu'], (x + w / 2, y)
        r = {'tro': .5, 'bien_tro': .5, 'hop': .45, 'tu': .07, 'khoa': .32}.get(k, .27)
        g.duong((x, y), (c[0] - r, y), NET, 1.1)
        g.duong((c[0] + r, y), (x + w, y), NET, 1.1)
        if k in ('tro', 'bien_tro', 'hop'):
            h = .15 if k != 'hop' else .24
            g.da_giac([(c[0] - r, y - h), (c[0] + r, y - h), (c[0] + r, y + h), (c[0] - r, y + h)], 'white', NET, 1.2, z=5)
            if k == 'bien_tro':
                g.duong((c[0] - .38, y - .3), (c[0] + .3, y + .24), NET, 1.0, z=6)
                g.dau((c[0] + .38, y + .3), (1, .8), NET, .2, 6)
        elif k == 'tu':
            for s in (-1, 1):
                g.duong((c[0] + s * r, y - .26), (c[0] + s * r, y + .26), NET, 1.6)
        elif k == 'khoa':
            for s in (-1, 1):
                g.tron((c[0] + s * r, y), .05, DEN, DEN, .5)
            g.duong((c[0] - r, y), (c[0] + r * .8, y + .26), NET, 1.2)
        else:
            g.tron(c, r, 'white', NET, 1.2)
            if k == 'den':
                for s in (-1, 1):
                    g.duong(cong(c, (-.19, -.19 * s)), cong(c, (.19, .19 * s)), NET, 1.0, tranh=0, z=8)
            else:
                n = Nhan('\\text{' + k + '}', 12)
                g.lenh.append(lambda ax: n.ve(ax, c[0] - n.rong / 2, c[1] - n.cao / 2, DEN))
        if z.get('nhan'):
            g.nhan(_c(z['nhan']), (c[0], y + .02), (0, 1), DEN, 11.5, uu=0, cach=.24 if k in ('tro', 'hop') else .3)


def _ve_mach(m) -> Giay:
    cay, v = _phan_tich(m['mach']), _Mach(m)
    g = v.g
    w, _, duoi = v.co(cay)
    w = max(w, 2.6)
    if w > 15:
        raise MoTaSai('mạch quá dài')
    v.ve(cay, 0, 0, w)
    ng = str(m.get('nguon') or '').strip()
    if not ng:
        for x, s, t in ((0, -1, m['hai_dau'][0]), (w, 1, m['hai_dau'][1])):
            g.duong((x, 0), (x + s * .35, 0), NET, 1.1)
            g.tron((x + s * .42, 0), .07, 'white', NET, 1.1)
            g.nhan(_c(t, True), (x + s * .42, 0), (s, 0), DEN, 12.5, cach=.06)
        return g
    y, c = -duoi - .75, w / 2
    for a, b in (((-.3, 0), (0, 0)), ((-.3, 0), (-.3, y)), ((-.3, y), (c - .07, y)), ((w, 0), (w + .3, 0)), ((w + .3, 0), (w + .3, y)), ((w + .3, y), (c + .07, y))):
        g.duong(a, b, NET, 1.1)
    g.duong((c - .07, y - .32), (c - .07, y + .32), NET, 1.1)                 # bản dài: cực dương
    g.duong((c + .07, y - .17), (c + .07, y + .17), NET, 2.4)
    g.nhan('+', (c - .16, y), (-.6, 1), DEN, 11, uu=1, cach=.02)
    g.nhan('−', (c + .16, y), (.6, 1), DEN, 11, uu=1, cach=.02)
    g.nhan(_c(ng), (c, y), (0, -1), DEN, 11.5, uu=0, cach=.32)
    for x, t in zip((0, w), m.get('hai_dau') or []):
        g.tron((x, 0), .06, DEN, DEN, .6, z=8)
        g.nhan(_c(t, True), (x, 0), (-.4 if not x else .4, 1), DEN, 12.5, cach=.06)
    return g


# ── 3. bảng số liệu ──────────────────────────────────────────────────────────
def _kiem_bang(m) -> list:
    h = m.get('hang') or []
    if len(h) < 2 or len(h[0]) < 2 or any(len(x) != len(h[0]) for x in h):
        return ['bảng phải có ít nhất hai hàng, hai cột, các hàng dài bằng nhau']
    return ['bảng quá rộng'] if len(h[0]) > 12 or len(h) > 14 else []


def _o_chu_bang(x) -> str:
    """Chữ đem vẽ của một ô: "T (s)" có kí hiệu nghiêng, đơn vị đứng; "Lần đo" chữ đứng."""
    a, dv = re.fullmatch(r'(.*?)\s*(\([^()]*\))?', str(x).replace('$', '').strip()).groups()
    a = _c(a) if re.search(r'\d|_|\^|\\', a) or len(a) < 2 else '\\text{' + a + '}'
    return a + (' \\text{' + _chu_dv(dv) + '}' if dv else '')


def _ve_bang(m) -> Giay:
    g = Giay()
    o = [[Nhan(s, 11.5) if (s := _o_chu_bang(x)) else None for x in h] for h in m['hang']]
    rong = [max([.9] + [n.rong + .4 for n in cot if n]) for cot in zip(*o)]
    cao, w, h = .62, sum(rong), .62 * len(o)
    for i in range(len(o) + 1):
        g.duong((0, -i * cao), (w, -i * cao), NET, .9)
    x = 0
    for j in range(len(rong) + 1):
        g.duong((x, 0), (x, -h), NET, .9)
        for i, hang in enumerate(o):
            if j < len(rong) and hang[j]:
                n, a = hang[j], x + (rong[j] - hang[j].rong) / 2
                g.lenh.append(lambda ax, n=n, a=a, y=-(i + .5) * cao - .11: n.ve(ax, a, y + n.duoi, DEN))      # các ô cùng hàng chung một chân chữ
        x += rong[j] if j < len(rong) else 0
    return g


# ── cổng chung (ve_vecto gọi) ────────────────────────────────────────────────
_KIEM, _VE = {'mach': _kiem_mach, 'bang': _kiem_bang, 'bo_tri': _kiem_bo_tri}, {'mach': _ve_mach, 'bang': _ve_bang, 'bo_tri': _ve_bo_tri}


def _chu_hong(m) -> list:
    """Nhãn còn mã LaTeX bộ vẽ không hiểu thì in ra chữ rác."""
    ds = [z.get('nhan') for a in ('diem', 'net', 'goc', 'linh_kien') for z in m.get(a) or []] + [m.get('nguon'), *(m.get('hai_dau') or [])] + [_nhan_luc(z.get('ten'), z.get('nhan')) for z in m.get('luc') or []]
    o = [str(x) for h in m.get('hang') or [] for x in h]
    return [f'chữ "{x}" không in được trên hình: viết gọn lại' for x in ds if x and lenh_la(_c(x))] + [f'ô bảng "{x}" không in được trên hình: viết gọn lại' for x in o if lenh_la(_o_chu_bang(x))]


def kiem(m, de=None, giai='') -> list:
    try:
        return (_kiem_mach(m, de) if m['loai'] == 'mach' else _KIEM[m['loai']](m)) + _chu_hong(m)
    except Exception as e:  # noqa: BLE001 — mô tả do AI viết, sai kiểu dữ liệu nào cũng chỉ là "không vẽ được"
        return [f'mô tả hình bố trí sai: {e}']


def xau(m) -> str:
    try:
        vi = _xau_bo_tri(m) if m['loai'] == 'bo_tri' else ''
        if vi or m['loai'] == 'bang':
            return vi
        g = _VE[m['loai']](m)
        g._xep()
        return 'nhãn bị đè lên nét vẽ' if g.de else ''
    except MoTaSai as e:
        return str(e)


def ve(m, duong_ra, dpi=300) -> dict:
    loi = kiem(m)
    if loi:
        raise MoTaSai('; '.join(loi))
    g = _VE[m['loai']](m)
    ra = g.xuat(duong_ra, dpi)
    if g.de:
        raise MoTaSai('hình chật quá, có nhãn bị đè lên nét vẽ')
    ra.update(theo_ti_le=True, so={})
    return ra


