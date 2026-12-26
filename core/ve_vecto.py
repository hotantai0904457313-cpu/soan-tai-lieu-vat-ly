# -*- coding: utf-8 -*-
"""Bộ vẽ hình vectơ cho lời giải: mô tả JSON ngắn → số liệu vật lí → PNG kiểu SGK. Gọi qua core/hinh_giai.py.

Ba lớp tách rời, gọi lần lượt:
    tinh(mo_ta)          -> dict  : MÃ tự tính vị trí, độ lớn, HƯỚNG của mọi vectơ từ dữ kiện (AI không khai hướng)
    kiem(mo_ta, de_bai)  -> [lỗi] : đối chiếu kết quả AI khai ('kq') và dữ kiện với đề; có lỗi thì KHÔNG vẽ
    ve(mo_ta, duong_ra)  -> dict  : dựng hình (đơn vị cm trên giấy), đặt nhãn tự tránh đè, xuất PNG 300 dpi
Hình của ĐỀ (câu tương tự, đổi số liệu) ở hai module riêng, gọi qua cùng ba hàm kiem / ve / xau: do_thi → ve_do_thi.py, bo_tri, mach, bang → ve_bo_tri.py.

Không dùng pyplot, không đụng rcParams (app xuất / giải nhiều luồng cùng lúc). Không cần mạng.
"""
import json
import math
import os
import re
import unicodedata

from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.font_manager import FontProperties
from matplotlib.patches import PathPatch, Polygon, Circle
from matplotlib.lines import Line2D
from matplotlib.path import Path as MPath
from matplotlib.textpath import TextPath, text_to_path
from matplotlib.transforms import Affine2D

PHIEN_BAN = '5'                                  # đổi cách vẽ thì tăng: ảnh cũ theo băm sẽ được vẽ lại
NAVY, CAM, XANH = '#1B3A6B', '#C55A11', '#2E9BC6'
NET, PHU, DEN = '#3A3F47', '#8A909A', '#1F2328'
PT = 2.54 / 72                                  # 1 pt = 0,0353 cm
_F = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
_PHONG = {k: FontProperties(fname=os.path.join(_F, f)) if os.path.exists(os.path.join(_F, f))
          else FontProperties(family='STIXGeneral', style='italic' if k == 'i' else 'normal')
          for k, f in (('r', 'times.ttf'), ('i', 'timesi.ttf'), ('b', 'timesbd.ttf'))}
_HY = {'alpha': 'α', 'beta': 'β', 'gamma': 'γ', 'delta': 'δ', 'Delta': 'Δ', 'theta': 'θ', 'phi': 'φ', 'varphi': 'φ',
       'omega': 'ω', 'mu': 'μ', 'pi': 'π', 'lambda': 'λ', 'circ': '°', 'cdot': '·', 'approx': '≈', 'ell': 'l', 'infty': '∞',
       'nu': 'ν', 'psi': 'ψ', 'Psi': 'Ψ', 'Theta': 'Θ', 'Lambda': 'Λ', 'Sigma': 'Σ', 'zeta': 'ζ', 'chi': 'χ',
       'Omega': 'Ω', 'rho': 'ρ', 'xi': 'ξ', 'tau': 'τ', 'eta': 'η', 'epsilon': 'ε', 'varepsilon': 'ε', 'Phi': 'Φ', 'sigma': 'σ', 'pm': '±', 'times': '×', 'le': '≤', 'ge': '≥'}


def gon_lenh(s) -> str:
    """LaTeX hay gặp trong nhãn → dạng bộ vẽ hiểu: \\overrightarrow{B} → \\vec{B}, \\mathcal{E} → E, \\Omega → Ω, bỏ \\left \\right."""
    s = re.sub(r'\\(?:vec|overrightarrow)\s*(?:\{\s*((?:[^{}]|\{[^{}]*\})*?)\s*\}|([A-Za-z]))', lambda m: '\\vec{' + (m.group(1) or m.group(2)) + '}', str(s or ''))
    s = re.sub(r'([_^])\s*(?:\{\s*\\(?:text|mathrm|rm)\s*\{([^{}]*)\}\s*\}|\\(?:text|mathrm|rm)\s*\{([^{}]*)\})', lambda m: f'{m.group(1)}{{{m.group(2) or m.group(3)}}}', s)      # W_{\\text{đ}} → W_{đ}
    s = re.sub(r'\^\s*([-−]\d+|\d{2,})', r'^{\1}', s)                          # 10^-3, 10^12: cả số mũ nằm trên cao
    s = re.sub(r'\\(sin|cos|tan|cot|ln|log|max|min)(?![A-Za-z])\s*(?=(.?))', lambda m: (' ' if m.start() and m.string[m.start() - 1].isalnum() else '') + m.group(1) + (' ' if m.group(2) and (m.group(2).isalnum() or m.group(2) == '\\') else ''), s)
    s = re.sub(r'\\(?:mathcal|mathscr|mathbf|boldsymbol)\s*(?:\{([^{}]*)\}|([A-Za-z]))', lambda m: m.group(1) or m.group(2), s)
    s = re.sub(r'\\(?:left|right)(?![A-Za-z])', '', s).replace('\\%', '%').replace('\\_', '_')
    return re.sub(r'\\(Omega|rho|xi|tau|eta|epsilon|varepsilon|Phi|sigma|pm|times|le|ge|mu)(?![A-Za-z])\s*', lambda m: _HY[m.group(1)] + ' ' * (m.group(1) in ('pm', 'times', 'le', 'ge')), s)


def lenh_la(s) -> bool:
    """Nhãn đã dọn mà còn lệnh LaTeX bộ vẽ không hiểu thì in ra chữ rác."""
    s = re.sub(r'\\([A-Za-z]+)', lambda m: '' if m.group(1) in _HY or m.group(1) in ('vec', 'text', 'mathrm') else m.group(0), str(s or ''))
    return bool(re.search(r'\\|\$|frac|sqrt|mathcal|overright', s) or re.search(r'\^', re.sub(r'\^(?:\{[^{}]*\}|\w)', '', s)))


class MoTaSai(ValueError):
    """Mô tả thiếu / sai — không vẽ, báo lý do."""


HINH_DE = ('do_thi', 'bo_tri', 'mach', 'bang')
PHIEN_BAN_DE = '5'               # đổi cách vẽ hình của đề (ve_do_thi, ve_bo_tri) thì tăng số này, không thì hình vẽ kiểu cũ còn được dùng lại


def _rieng(m):
    """Module vẽ riêng của loại hình này, hoặc None."""
    loai = m.get('loai') if isinstance(m, dict) else None
    if loai not in HINH_DE:
        return None
    from core import ve_bo_tri, ve_do_thi
    return ve_do_thi if loai == 'do_thi' else ve_bo_tri


_DA_XEP = {}


def xau(m) -> str:
    """Vì sao bộ số này cho hình khó đọc ('' = được): vạch chia quá sát, góc quá nhỏ… Người gọi lấy bộ số khác."""
    r = _rieng(m)
    if not r:
        return ''
    khoa = json.dumps(m, sort_keys=True, ensure_ascii=False, default=str)      # xếp nhãn tốn 0,2 giây mỗi hình, mà một câu được dựng lại nhiều lần
    if khoa not in _DA_XEP:
        if len(_DA_XEP) > 3000:
            _DA_XEP.clear()
        _DA_XEP[khoa] = r.xau(m)
    return _DA_XEP[khoa]


# ── số ──────────────────────────────────────────────────────────────────────
def so(v, ten='', bat_buoc=True):
    """3e-8 · "3e-8" · "3.10^-8" · "2,5" → float."""
    if v is None and not bat_buoc:
        return None
    if isinstance(v, bool) or v is None:
        raise MoTaSai(f'thiếu số liệu {ten}')
    if isinstance(v, (int, float)):
        x = float(v)
    else:
        s = str(v).strip().replace('−', '-').replace(' ', '')
        s = re.sub(r'(?:\.|\*|×)10\^\{?([+-]?\d+)\}?', r'e\1', s)
        s = re.sub(r'^([+-]?)10\^\{?([+-]?\d+)\}?$', r'\g<1>1e\2', s).replace(',', '.')
        try:
            x = float(s)
        except ValueError:
            raise MoTaSai(f'{ten}: không đọc được số "{v}"')
    if not math.isfinite(x):
        raise MoTaSai(f'{ten}: số không hợp lệ')
    return x


def vn(x, n=3):
    """Số → chữ kiểu Việt Nam (dấu phẩy, tối đa n chữ số có nghĩa)."""
    s = f'{x:.{n}g}'
    if 'e' in s:
        a, b = s.split('e')
        return a.replace('.', ',') + '.10^{' + str(int(b)) + '}'
    return s.replace('.', ',').replace('-', '−')


# ── nhãn: mini-LaTeX ("F_1", "F_{ms}", "v_0", "α", "\vec{F}_1", "\text{30 cm}") ─────────────────────
def _tach(s):
    """→ [(chữ, kiểu 'i'|'r', mức 0|-1|+1, có mũi tên?)]"""
    ra, i = [], 0

    def nhom(j):
        if j < len(s) and s[j] == '{':
            sau, k = 1, j + 1
            while k < len(s) and sau:
                sau += (s[k] == '{') - (s[k] == '}')
                k += 1
            return s[j + 1:k - 1], k
        m = re.match(r'\\[A-Za-z]+|.', s[j:])
        return (m.group(0), j + m.end()) if m else ('', j + 1)

    def ghi(chu, muc, mt=False, dung=False):
        chu = re.sub(r'\\([A-Za-z]+)', lambda m: _HY.get(m.group(1), m.group(1)), chu)
        for m in re.finditer(r'[A-Za-zÀ-ỹα-ωΔđĐ]+|[^A-Za-zÀ-ỹα-ωΔđĐ]+', chu):
            t = m.group(0)
            nghieng = t[0].isalpha() and not dung and (len(t) == 1 or (muc == 0 and len(t) <= 2 and t.isupper()))
            ra.append((t, 'i' if nghieng else 'r', muc, mt))
    while i < len(s):
        c = s[i]
        if s.startswith('\\vec', i):
            g, i = nhom(i + 4)
            m = re.match(r'(.*?)_(\{.*\}|.)$', g)
            ghi(m.group(1) if m else g, 0, True)
            if m:
                ghi(m.group(2).strip('{}'), -1)
        elif s.startswith('\\text', i) or s.startswith('\\mathrm', i):
            g, i = nhom(i + (5 if s.startswith('\\text', i) else 7))
            ghi(g, 0, dung=True)
        elif c in '_^':
            g, i = nhom(i + 1)
            ghi(g, -1 if c == '_' else 1)
        elif c == '\\':
            g, i = nhom(i)
            ghi(g, 0)
        elif c in '{}$':
            i += 1
        else:
            m = re.match(r'[^\\_^{}$]+', s[i:])
            ghi(m.group(0), 0)
            i += m.end()
    return ra


class Nhan:
    """Một nhãn đã dàn: các nét chữ (cm, gốc = góc trái dưới của khung) + khung rộng × cao."""

    def __init__(self, s, co=12.5):
        self.net, self.mt = [], []              # [(TextPath, dx, dy)], [(x0, x1, y)]
        x, tren, duoi = 0.0, 0.0, 0.0
        for chu, kieu, muc, mt in _tach(s):
            c = co if muc == 0 else co * 0.68
            dy = 0 if muc == 0 else (-co * 0.2 if muc < 0 else co * 0.38)
            p = _PHONG[kieu]
            w, h, d = text_to_path.get_text_width_height_descent(chu, FontProperties(fname=p.get_file(), size=c), False)
            if chu.strip():                     # chữ toàn dấu cách không có nét nào: matplotlib báo lỗi
                tp = TextPath((0, 0), chu, size=c, prop=p)
                self.net.append((tp, x * PT, dy * PT))
                e = tp.get_extents()
                tren, duoi = max(tren, e.y1 + dy), min(duoi, e.y0 + dy)
                if mt and chu.strip("'′’"):
                    y = e.y1 + co * 0.17
                    self.mt.append(((x + e.x0 - co * .02) * PT, (max(x + e.x1, x + e.x0 + co * .62) + co * .06) * PT, y * PT))
                    tren = max(tren, y + co * 0.1)
            x += w + (co * 0.03 if kieu == 'i' and muc == 0 else 0)
        self.rong, self.tren, self.duoi = x * PT, tren * PT, duoi * PT
        self.cao = self.tren - self.duoi

    def ve(self, ax, x, y, mau):
        """x, y = góc trái dưới khung."""
        oy = y - self.duoi
        for tp, dx, dy in self.net:
            ax.add_patch(PathPatch(tp, transform=Affine2D().scale(PT).translate(x + dx, oy + dy) + ax.transData,
                                   fc=mau, ec='none', lw=0, zorder=9))
        for a, b, h in self.mt:
            Y, dau = oy + h, 0.085
            ax.add_line(Line2D([x + a, x + b - dau * .6], [Y, Y], color=mau, lw=.75, zorder=9, solid_capstyle='butt'))
            ax.add_patch(Polygon([(x + b, Y), (x + b - dau, Y + dau * .42), (x + b - dau * .72, Y), (x + b - dau, Y - dau * .42)],
                                 fc=mau, ec='none', zorder=9))


# ── hình học trên giấy ───────────────────────────────────────────────────────
def cong(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k)


def tru(a, b):
    return (a[0] - b[0], a[1] - b[1])


def dai(v):
    return math.hypot(*v)


def cuc(r, do):
    return (r * math.cos(math.radians(do)), r * math.sin(math.radians(do)))


def goc_cua(v):
    return math.degrees(math.atan2(v[1], v[0]))


def _trong(p, q, h):
    """Độ dài phần đoạn pq nằm trong hình chữ nhật h = (x0, y0, x1, y1)."""
    t0, t1, d = 0.0, 1.0, tru(q, p)
    for i in (0, 1):
        lo, hi = h[i], h[i + 2]
        if abs(d[i]) < 1e-9:
            if not lo <= p[i] <= hi:
                return 0.0
            continue
        a, b = sorted(((lo - p[i]) / d[i], (hi - p[i]) / d[i]))
        t0, t1 = max(t0, a), min(t1, b)
        if t0 >= t1:
            return 0.0
    return (t1 - t0) * dai(d)


class Giay:
    """Tờ giấy (cm). Vẽ hình trước, nhãn xếp sau cùng để tránh mọi nét và nhau."""

    def __init__(self):
        self.lenh, self.can, self.nhans, self.hop, self.dat = [], [], [], [], []     # hàm vẽ · đoạn cần tránh · nhãn chờ · khung đã chiếm · nhãn đã đặt
        self.x0 = self.y0 = 1e9
        self.x1 = self.y1 = -1e9
        self.de, self.che_luoi = 0, False                                              # số nhãn bị đè · có lưới: nhãn nằm trên lưới được lót nền trắng

    def bao(self, *ps):
        for x, y in ps:
            self.x0, self.x1 = min(self.x0, x), max(self.x1, x)
            self.y0, self.y1 = min(self.y0, y), max(self.y1, y)

    def duong(self, p, q, mau=NET, day=1.0, net=None, tranh=1.0, z=3):
        self.bao(p, q)
        if tranh:
            self.can.append((p, q, tranh))
        self.lenh.append(lambda ax: ax.add_line(Line2D([p[0], q[0]], [p[1], q[1]], color=mau, lw=day, zorder=z,
                                                       ls='-' if not net else (0, net), solid_capstyle='round', dash_capstyle='butt')))

    def gay(self, ps, mau=NET, day=1.0, net=None, z=3, tranh=1.0):
        self.bao(*ps)
        self.can += [(a, b, tranh) for a, b in zip(ps, ps[1:])]
        self.lenh.append(lambda ax: ax.add_line(Line2D([p[0] for p in ps], [p[1] for p in ps], color=mau, lw=day, zorder=z,
                                                       ls='-' if not net else (0, net), solid_joinstyle='round')))

    def dau(self, q, huong, mau, co=0.27, z=6):
        """Đầu mũi tên đặc, chóp tại q."""
        n = dai(huong) or 1
        u = (huong[0] / n, huong[1] / n)
        v = (-u[1], u[0])
        g = cong(q, u, -co)
        ps = [q, cong(g, v, co * .34), cong(q, u, -co * .8), cong(g, v, -co * .34)]
        self.bao(*ps)
        self.can += [(ps[1], ps[3], 1.0), (ps[0], ps[1], 1.0), (ps[0], ps[3], 1.0)]
        self.lenh.append(lambda ax: ax.add_patch(Polygon(ps, closed=True, fc=mau, ec=mau, lw=.3, joinstyle='miter', zorder=z)))

    def vecto(self, goc, v, mau=NAVY, day=1.7, nhan=None, z=5, net=None, uu_tien=None, giua=False):
        L = dai(v)
        if L < 0.05:
            return
        ngon = cong(goc, v)
        co = min(0.29, L * .45)
        self.duong(goc, cong(ngon, v, -co * .78 / L), mau, day, net, z=z)
        self.can.append((goc, ngon, 1.0))
        self.dau(ngon, v, mau, co, z=z + 1)
        if nhan:
            u, n = (v[0] / L, v[1] / L), (-v[1] / L, v[0] / L)
            neo = [(ngon, uu_tien or u, 0.0)]
            for f, ph in ((.92, .12), (.75, .25), (.55, .4)):
                for s in (1, -1):
                    neo.append((cong(goc, v, f), (n[0] * s, n[1] * s), ph if not giua else (.0 if f == .55 else .2)))
            if giua:
                neo[0] = (ngon, uu_tien or u, .5)
            self.nhans.append((0, '\\vec{' + nhan + '}', neo, mau, 13.0))

    def nhan(self, s, tai, huong, mau=DEN, co=12.0, uu=1, cach=0.0, phat=None):
        """tai: điểm neo, hoặc [(điểm neo, hướng)] theo thứ tự ưu tiên. phat(tâm nhãn): phạt thêm cho những chỗ dễ đọc nhầm."""
        neo = [(p, h, i * .3) for i, (p, h) in enumerate(tai)] if isinstance(tai, list) else [(tai, huong, 0.0)]
        self.nhans.append((uu, s, neo, mau, co, cach, phat))

    def tron(self, c, r, nen='white', vien=NET, day=1.1, z=7):
        self.bao((c[0] - r, c[1] - r), (c[0] + r, c[1] + r))
        self.hop.append((c[0] - r, c[1] - r, c[0] + r, c[1] + r))
        self.lenh.append(lambda ax: ax.add_patch(Circle(c, r, fc=nen, ec=vien, lw=day, zorder=z)))

    def da_giac(self, ps, nen, vien=NET, day=1.1, z=4, tranh=True):
        self.bao(*ps)
        if tranh:
            self.can += [(a, b, 1.0) for a, b in zip(ps, ps[1:] + ps[:1])]
        self.lenh.append(lambda ax: ax.add_patch(Polygon(ps, closed=True, fc=nen, ec=vien, lw=day, zorder=z, joinstyle='miter')))

    def dien_tich(self, c, q, r=0.19):
        """Vòng tròn có dấu: dương nền cam nhạt, âm nền xanh nhạt (in đen trắng vẫn đọc được nhờ dấu)."""
        d = q > 0
        self.tron(c, r, '#FBE6D8' if d else '#DDF0F8', CAM if d else XANH, 1.2)
        k = r * .55
        self.duong((c[0] - k, c[1]), (c[0] + k, c[1]), DEN, 1.25, tranh=0, z=8)
        if d:
            self.duong((c[0], c[1] - k), (c[0], c[1] + k), DEN, 1.25, tranh=0, z=8)

    def cung(self, dinh, a, b, r=0.6, nhan=None, mau=XANH, day=1.1):
        """Cung từ góc a tới góc b (độ), theo phía nhỏ hơn 180°. Góc 90° → ô vuông nhỏ."""
        d = (b - a + 180) % 360 - 180
        if abs(d) < 2:
            return
        if abs(abs(d) - 90) < .3 and not nhan:
            k = r * .62
            p, q = cuc(k, a), cuc(k, a + d)
            self.gay([cong(dinh, p), cong(cong(dinh, p), q), cong(dinh, q)], mau, 1.0)
            return
        ps = [cong(dinh, cuc(r, a + d * i / 24)) for i in range(25)]
        self.gay(ps, mau, day, z=4)
        if nhan:
            giua = a + d / 2
            self.nhan(nhan, [(cong(dinh, cuc(r, giua)), cuc(1, giua)), (cong(dinh, cuc(r, a + d * .3)), cuc(1, a + d * .3)),
                             (cong(dinh, cuc(r, a + d * .7)), cuc(1, a + d * .7))], None, mau, 11.5, uu=1)

    def _xep(self):
        """Đặt từng nhãn vào chỗ ít đè nhất: thử 24 hướng × 5 khoảng cách quanh từng điểm neo."""
        ra = []
        for muc in sorted(self.nhans, key=lambda x: x[0]):
            _, s, neo, mau, co = muc[:5]
            them = muc[5] if len(muc) > 5 else 0
            phat_them = muc[6] if len(muc) > 6 else None
            n = Nhan(s, co)
            tot = None
            for p, h, phat in neo:
                tam = n.rong + n.cao + them + .7        # chỉ xét các nét ở gần điểm neo
                gan = [c for c in self.can if min(c[0][0], c[1][0]) < p[0] + tam and max(c[0][0], c[1][0]) > p[0] - tam
                       and min(c[0][1], c[1][1]) < p[1] + tam and max(c[0][1], c[1][1]) > p[1] - tam]
                a0 = goc_cua(h) if h and dai(h) > 1e-6 else 90
                for k in range(24):
                    lech = ((k + 1) // 2) * 15 * (1 if k % 2 else -1)
                    u = cuc(1, a0 + lech)
                    for g in (.07, .13, .2, .3, .45):
                        ds = g + them + abs(u[0]) * n.rong / 2 + abs(u[1]) * n.cao / 2
                        c = cong(p, u, ds)
                        r = (c[0] - n.rong / 2, c[1] - n.cao / 2, c[0] + n.rong / 2, c[1] + n.cao / 2)
                        rr = (r[0] - .065, r[1] - .05, r[2] + .065, r[3] + .05)
                        cham = sum(w * (x + .12) for a, b, w in gan if (x := _trong(a, b, rr)) > 0)
                        chong = sum(max(0, min(rr[2], t[2]) - max(rr[0], t[0])) * max(0, min(rr[3], t[3]) - max(rr[1], t[1]))
                                    for t in self.hop)
                        gia = phat + g * 1.2 + .9 * (1 - math.cos(math.radians(lech))) + 9 * cham + 60 * chong + (phat_them(c) if phat_them else 0)
                        if tot is None or gia < tot[0] - 1e-9:
                            tot = (gia, r, cham, chong)
            _, r, cham, chong = tot
            if cham > .02 or chong > .002:
                self.de += 1
            self.hop.append(r)
            self.dat.append((s, r))
            self.bao((r[0], r[1]), (r[2], r[3]))
            ra.append((n, r, mau))
        return ra

    def xuat(self, duong_ra, dpi=300, le=0.22):
        nhans = self._xep()
        W, H = self.x1 - self.x0 + 2 * le, self.y1 - self.y0 + 2 * le
        fig = Figure(figsize=(W / 2.54, H / 2.54), facecolor='white')
        FigureCanvasAgg(fig)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(self.x0 - le, self.x1 + le)
        ax.set_ylim(self.y0 - le, self.y1 + le)
        ax.axis('off')
        for f in self.lenh:
            f(ax)
        for n, r, mau in nhans:
            if self.che_luoi:
                ax.add_patch(Polygon([(r[0] - .05, r[1] - .03), (r[2] + .05, r[1] - .03), (r[2] + .05, r[3] + .03), (r[0] - .05, r[3] + .03)], closed=True, fc='white', ec='none', zorder=1.5))
            n.ve(ax, r[0], r[1], mau)
        fig.savefig(duong_ra, dpi=dpi, facecolor='white', metadata={'Software': 'vatly-app'})
        return {'rong_cm': round(W, 2), 'cao_cm': round(H, 2), 'nhan_bi_de': self.de}


# ── TÍNH: dữ kiện → vectơ (đơn vị thật) ────────────────────────────────────────
def _vi_tri(m):
    """Toạ độ các điểm (đơn vị của đề). 'diem' {tên: [x, y]} hoặc 'canh' {"AB": 5, …}; đáy = hai điện tích nguồn."""
    q = m['q']
    if m.get('diem'):
        P = {k: (so(v[0], k), so(v[1], k)) for k, v in m['diem'].items()}
        for ten, L in (m.get('canh') or {}).items():
            if len(ten) == 2 and ten[0] in P and ten[1] in P and abs(dai(tru(P[ten[0]], P[ten[1]])) - so(L)) > .02 * so(L):
                raise MoTaSai(f'cạnh {ten} không khớp toạ độ')
        return P
    canh = {frozenset(k): so(v, k) for k, v in (m.get('canh') or {}).items() if len(k) == 2}
    if any(v <= 0 for v in canh.values()):
        raise MoTaSai('độ dài cạnh phải dương')
    tai = m['tai']
    nguon = [k for k in q if k != tai]
    if len(nguon) == 1:
        L = canh.get(frozenset((nguon[0], tai)))
        if not L:
            raise MoTaSai('thiếu khoảng cách')
        return {nguon[0]: (0, 0), tai: (L, 0)}
    if len(nguon) != 2:
        raise MoTaSai('hơn 2 điện tích nguồn thì phải khai "diem" (toạ độ)')
    a, b = nguon
    try:
        c, da, db = canh[frozenset((a, b))], canh[frozenset((a, tai))], canh[frozenset((b, tai))]
    except KeyError:
        raise MoTaSai('thiếu cạnh: cần đủ 3 khoảng cách')
    if c > (da + db) * 1.005 or abs(da - db) > c * 1.005:
        raise MoTaSai(f'ba khoảng cách {vn(c)}; {vn(da)}; {vn(db)} không lập được tam giác')
    x = (da * da - db * db + c * c) / (2 * c)
    y = math.sqrt(max(0.0, da * da - x * x))
    if y < .03 * c:
        y = 0.0
    return {a: (0.0, 0.0), b: (c, 0.0), tai: (x, y)}


def _chieu(v, ten) -> int:
    """1 = xuống dốc, −1 = lên dốc. Chữ lạ thì báo, không ngầm hiểu."""
    s = unicodedata.normalize('NFD', str(v).lower())
    s = ''.join(c for c in s if not unicodedata.combining(c))
    if ('len' in s) == ('xuong' in s):
        raise MoTaSai(f'"{ten}" phải là "len" hoặc "xuong"')
    return -1 if 'len' in s else 1


def _P_trong_kq(m):
    """AI hay ghi P ở "kq" mà quên khai ở dữ kiện: lấy luôn số đó, các lực còn lại vẫn được đối chiếu."""
    return None if m.get('m') else so((m.get('kq') or {}).get('P'), 'P', False)


def tinh(m):
    """→ {'vt': {tên: (Fx, Fy)}, 'so': {tên: độ lớn, 'goc…': độ}, …} — mọi HƯỚNG do định luật quyết định."""
    loai = m.get('loai')
    if loai == 'dien':
        q = {k: so(v, 'q ' + k) for k, v in (m.get('q') or {}).items()}
        tai, ve_gi = m.get('tai'), (m.get('ve') or 'F').upper()
        if ve_gi not in ('F', 'E'):
            raise MoTaSai('"ve" phải là "F" hoặc "E"')
        if ve_gi == 'E':
            q.pop(tai, None)
        elif not q.get(tai):
            raise MoTaSai('thiếu điện tích tại điểm xét')
        m = {**m, 'q': {**q, tai: q.get(tai, 1)} if ve_gi == 'E' else q}
        nguon = [k for k in q if k != tai]
        if not nguon or any(q[k] == 0 for k in nguon):
            raise MoTaSai('điện tích nguồn phải khác 0')
        P = _vi_tri(m)
        dv = {'m': 1, 'dm': .1, 'cm': .01, 'mm': .001}.get(m.get('dv', 'cm'))
        if dv is None:
            raise MoTaSai('đơn vị độ dài lạ')
        k, eps = so(m.get('k', 9e9)), so(m.get('eps', 1))
        ten = dict(m.get('ten') or {})
        cap = None
        if len(nguon) == 1 and ve_gi == 'F':        # tên cặp lực: F_{nguồn, vật chịu}; lời giải đặt tên nào thì theo tên đó
            a = nguon[0]
            i, j = (re.sub(r'[^0-9A-Za-z]', '', str((m.get('ten_q') or {}).get(x, ''))[1:]) for x in (a, tai))
            ten[a] = ten.get(a) or (f'F_{{{i}{j}}}' if i and j else 'F_{12}')
            x = re.match(r'(.*_\{?)(\w)(\w)(\}?)$', ten[a])
            cap = (ten[a], ten.get(tai) or (x.group(1) + x.group(3) + x.group(2) + x.group(4) if x else "F'"))
        vt = {}
        for i, a in enumerate(nguon, 1):
            r = tru(P[tai], P[a])
            R = dai(r)
            if R == 0:
                raise MoTaSai('điểm xét trùng điện tích')
            # luật Coulomb: tích dấu dương → đẩy (cùng chiều từ nguồn ra điểm xét), âm → hút
            do = k * q[a] * (q[tai] if ve_gi == 'F' else 1) / (eps * (R * dv) ** 2)
            vt[ten.get(a) or (f'{ve_gi}_{i}' if len(nguon) > 1 else ve_gi)] = (do * r[0] / R, do * r[1] / R)
        ds = list(vt.values())
        T = (sum(v[0] for v in ds), sum(v[1] for v in ds))
        ra = {'P': P, 'vt': vt, 'tong': T, 'ten_tong': m.get('tong') or ve_gi, 'q': q, 'nguon': nguon, 've': ve_gi,
              'so': {t: dai(v) for t, v in vt.items()}, 'cap': cap}
        if cap:
            ra['so'].update({cap[1]: dai(T), 'F': dai(T)})
        lon = max(dai(v) for v in ds)
        if len(ds) > 1:
            ra['so'][ra['ten_tong']] = dai(T) if dai(T) > 1e-9 * lon else 0.0
        if len(ds) == 2:
            ra['so']['goc'] = abs((goc_cua(ds[0]) - goc_cua(ds[1]) + 180) % 360 - 180)
        return ra
    if loai == 'treo':
        a = so(m.get('goc'), 'góc lệch')
        if not 0 < a < 80:
            raise MoTaSai('góc lệch phải trong khoảng 0–80°')
        P = so(m.get('P'), 'trọng lượng P', False) or _P_trong_kq(m)
        if P is None:
            P = so(m.get('m', 1), 'khối lượng') * so(m.get('g', 10)) if m.get('m') else 1.0
        phia = -1 if str(m.get('lech', 'phai')).startswith('tr') else 1
        qq = so(m.get('q'), 'q', False)
        if m.get('E') and qq and (1 if str(m['E']).startswith('ph') else -1) * (1 if qq > 0 else -1) != phia:
            raise MoTaSai('chiều lệch của dây trái với chiều lực điện (q và E)')
        F, T = P * math.tan(math.radians(a)), P / math.cos(math.radians(a))
        if m.get('hai') and qq and m.get('r'):       # lực làm lệch dây phải đúng bằng lực Coulomb giữa hai quả cầu
            Fc = 9e9 * qq * qq / (so(m.get('eps', 1)) * so(m['r']) ** 2)
            if abs(Fc - F) > .04 * F:
                raise MoTaSai(f'lực Coulomb {vn(Fc)} N không khớp P·tanα = {vn(F)} N')
        tF = m.get('luc', 'F')
        return {'vt': {'P': (0, -P), 'T': (-phia * T * math.sin(math.radians(a)), T * math.cos(math.radians(a))), tF: (phia * F, 0)},
                'so': {'P': P, 'T': T, tF: F}, 'phia': phia, 'goc': a, 'ten_luc': tF}
    if loai == 'nghieng':
        a = so(m.get('goc'), 'góc nghiêng')
        if not 0 < a < 75:
            raise MoTaSai('góc nghiêng phải trong khoảng 0–75°')
        P = so(m.get('P'), 'P', False) or _P_trong_kq(m) or so(m.get('m', 1)) * so(m.get('g', 10))
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        d, n = (-c, -s), (-s, c)                # xuống dốc (dốc hạ về bên trái) · pháp tuyến hướng ra
        yen, co_ms = bool(m.get('dung_yen')), bool(so(m.get('mu') or 0) or so(m.get('Fms') or 0))
        ten_F = str(m.get('ten_F') or 'F')
        if not yen and co_ms and not m.get('chieu'):
            raise MoTaSai('có ma sát thì phải khai "chieu" chuyển động ("len" / "xuong"), hoặc "dung_yen": true')
        chieu = _chieu(m.get('chieu') or 'xuong', 'chieu')
        vt, sl = {'P': (0, -P)}, {'P': P, 'P_x': P * s, 'P_y': P * c}
        N = P * c
        vt['N'] = (n[0] * N, n[1] * N)
        sl['N'] = N
        doc, cF = P * s, 0                      # tổng lực dọc mặt, chiều dương xuống dốc
        if m.get('F'):                          # lực dọc mặt nghiêng (kéo, đẩy, lực căng dây): chiều khai riêng
            if not m.get('chieu_F'):
                raise MoTaSai('có lực F thì phải khai "chieu_F": "len" hoặc "xuong"')
            F, cF = so(m['F']), _chieu(m['chieu_F'], 'chieu_F')
            vt[ten_F] = (d[0] * F * cF, d[1] * F * cF)
            sl['F'] = sl[ten_F] = F
            doc += F * cF
        if yen:                                 # đứng yên: ma sát nghỉ vừa đủ cân bằng
            f, cms = abs(doc), -1 if doc > 0 else 1
            if not co_ms and f > .03 * P:
                raise MoTaSai(f'khai đứng yên nhưng các lực dọc mặt nghiêng còn lệch {vn(f)} N')
            if m.get('Fms') is not None and abs(so(m['Fms']) - f) > .03 * P:
                raise MoTaSai(f'đứng yên thì ma sát nghỉ phải bằng {vn(f)} N, mô tả ghi {vn(so(m["Fms"]))} N')
            f = f if co_ms else 0
        else:
            f, cms = (so(m['Fms']) if m.get('Fms') is not None else so(m['mu']) * N if co_ms else 0), -chieu
            doc += f * cms
            if m.get('deu') and abs(doc) > .03 * P:
                raise MoTaSai(f'khai chuyển động đều nhưng các lực dọc mặt nghiêng còn lệch {vn(abs(doc))} N')
            sl['a'] = abs(doc) / P * so(m.get('g', 10))
        if f > .005 * P:                        # sai số làm tròn không phải là lực
            vt['F_{ms}'] = (d[0] * f * cms, d[1] * f * cms)      # trượt: luôn ngược chiều chuyển động
            sl['F_{ms}'] = f
        return {'vt': vt, 'so': sl, 'goc': a, 'd': d, 'n': n, 'Px': (d[0] * P * s, d[1] * P * s),
                'Py': (-n[0] * P * c, -n[1] * P * c), 'chieu': chieu, 'cF': cF, 'ten_F': ten_F}
    if loai == 'nem':
        v0, g, h, a = so(m.get('v0'), 'v0'), so(m.get('g', 10)), so(m.get('h', 0)), so(m.get('goc', 0))
        if v0 <= 0 or g <= 0 or h < 0 or not -80 < a < 90 or (h == 0 and a <= 0):
            raise MoTaSai('dữ kiện chuyển động ném không hợp lệ')
        vx, vy = v0 * math.cos(math.radians(a)), v0 * math.sin(math.radians(a))
        t = (vy + math.sqrt(vy * vy + 2 * g * h)) / g
        tM = so(m.get('t'), 't', False)
        tM = t * .55 if tM is None else tM
        if not 0 < tM <= t * 1.001:
            raise MoTaSai('thời điểm xét nằm ngoài thời gian bay')
        return {'v0': v0, 'g': g, 'h': h, 'a': a, 'vx': vx, 'vy0': vy, 'tM': tM, 'tc': t,
                'so': {'t': t, 'L': vx * t, 'H': h + max(vy, 0) ** 2 / (2 * g), 'v': math.hypot(vx, vy - g * tM),
                       'v_x': vx, 'v_y': abs(vy - g * tM), 'v_cham': math.hypot(vx, vy - g * t)}}
    if loai == 'vecto':
        vt = {}
        for x in m.get('vt') or []:
            L = so(x.get('do_lon'), x.get('ten', ''))
            if L <= 0:
                raise MoTaSai('độ lớn vectơ phải dương')
            vt[x['ten']] = cuc(L, so(x.get('huong', 0), 'hướng'))
        if not 1 <= len(vt) <= 6:
            raise MoTaSai('cần 1–6 vectơ')
        T = (sum(v[0] for v in vt.values()), sum(v[1] for v in vt.values()))
        ra = {'vt': vt, 'tong': T, 'ten_tong': m.get('tong'), 'so': {t: dai(v) for t, v in vt.items()}}
        lon = max(ra['so'].values())
        if m.get('can_bang') and dai(T) > .03 * lon:
            raise MoTaSai(f'khai cân bằng nhưng tổng các vectơ còn {vn(dai(T))} (lớn nhất {vn(lon)})')
        if m.get('tong'):
            ra['so'][m['tong']] = dai(T)
            ra['so']['huong'] = goc_cua(T)
        return ra
    raise MoTaSai(f'loại hình lạ: {loai!r}')


# ── KIỂM ─────────────────────────────────────────────────────────────────────
CO_ANH = '[đề có hình]'            # hinh_giai gắn vào đề của câu có ảnh: dữ kiện có thể nằm trong ảnh
CHO_CHON = '[ý và phương án]'     # phần sau dấu này là phát biểu, phương án: có thể sai, không lấy dấu điện tích và tên điểm ở đó
_GACH = str.maketrans(dict.fromkeys('−–—‒‐‑', '-') | dict.fromkeys('·⋅∙', '.'))
_SO_TRONG_DE = re.compile(r'(?<![\w.,])10\s*\^\s*\{?\s*([+-]?\s*\d+)\}?'
                          r'|(?<![\w.,])(\d+(?:,\d+|\.(?!10\s*\^)\d+)?)(?:\s*(?:\.|×|\\times|\\cdot)\s*10\s*\^\s*\{?\s*([+-]?\s*\d+)\}?)?')


def so_trong_de(de):
    """Tập trị tuyệt đối các số có trong đề (đã nhân 10^n)."""
    ra = set()
    for m in _SO_TRONG_DE.finditer((de or '').translate(_GACH)):
        d, a, b = m.groups()
        try:
            ra.add(abs(float((a or '1').replace(',', '.'))) * 10 ** int((b or d or '0').replace(' ', '')))
        except (ValueError, OverflowError):
            pass
    return ra


_CHUOI_Q = re.compile(r'((?:[+-]?q_?\w{0,2}=)+)([+-]?)(?:\d|10\^)')
_LAN_LUOT = re.compile(r'((?:q_?\w{0,2}(?:,|;|và))+q_?\w{0,2})[^.;=?]{0,80}lầnlượt(?:là|bằng|cógiátrị|cóđộlớn|mang)*(.{3,160})')
_MOT_SO = re.compile(r'([+-]?)(?:10\^[+-]?\d+|\d+(?:[.,](?!10\^)\d+)?(?:[.×]10\^[+-]?\d+)?)')


def dien_tich_trong_de(de):
    """'q1 = q2 = −q3 = 2.10^{-7} C', 'q1, q2 lần lượt là 6 μC và –2 μC' → {'q1': +, 'q2': +, 'q3': −} (chỉ lấy DẤU).
    Một điện tích được ghi hai dấu khác nhau (trước / sau tiếp xúc) thì bỏ, không kết luận."""
    s = (de or '').split(CHO_CHON)[0].translate(_GACH).replace('\\cdot', '.').replace('\\times', '×')
    s = re.sub(r'\\(?:mathrm|text)\b|\\[,;! ]|[${}\s\\]', '', s).replace('Q', 'q')
    ra = {}

    def ghi(ten, d):
        ten = ten.replace('_', '')
        ra[ten] = d if ra.get(ten, d) == d else 0
    for m in _CHUOI_Q.finditer(s):
        d = -1 if m.group(2) == '-' else 1
        for x in m.group(1).split('=')[:-1]:
            ghi(x.lstrip('+-'), d * (-1 if x.startswith('-') else 1))
    for m in _LAN_LUOT.finditer(s):
        ten = [x for x in re.split(r',|;|và', m.group(1)) if x]
        so_ = [-1 if x == '-' else 1 for x in _MOT_SO.findall(m.group(2))]
        if len(so_) >= len(ten):
            for x, d in zip(ten, so_):
                ghi(x, d)
    return {k: v for k, v in ra.items() if v}


def _co_trong(x, tap, ty=(1, 1e-6, 1e-9, 1e-3, 1e-2, 1e-1, 10, 100, 1000), lech=.005):
    x = abs(x)
    return any(abs(x - s * k) <= lech * max(x, 1e-300) for s in tap for k in ty)


def _ten(k) -> str:
    return re.sub(r'\\vec|[{}\s\\]', '', str(k))


def kiem(m, de=None, giai='', sai_so=.03):
    """→ [chuỗi lỗi]. Rỗng = được vẽ. (1) tính được không; (2) kết quả AI khai khớp kết quả mã tính; (3) dữ kiện có trong
    đề, hoặc là ẩn đã tìm ra trong lời giải; (4) dấu điện tích, chiều chuyển động đúng như đề."""
    if r := _rieng(m):
        return r.kiem(m, de, giai)
    try:
        return _kiem(m, de, giai, sai_so)
    except Exception as e:  # noqa: BLE001 — AI khai sai kiểu dữ liệu nào cũng chỉ mất hình, không được mất lời giải
        return [f'mô tả sai: {e}']


def _kiem(m, de, giai, sai_so):
    t = tinh(m)
    loai, loi, khop = m['loai'], [], 0
    if loai == 'vecto' and len(t['vt']) > 1 and not (m.get('tong') or m.get('can_bang') or m.get('truc')):
        return ['hai lực tác dụng lên hai vật khác nhau không được vẽ chung gốc; hai điện tích tương tác thì dùng '
                'loai "dien" với một cạnh, "tai" là một trong hai điện tích']
    biet = {_ten(k): v for k, v in t['so'].items()}
    for ten, v in (m.get('kq') or {}).items():
        ten = _ten(ten)
        if ten not in biet:                         # đại lượng hình không tính (công, thế năng…): bỏ qua
            continue
        khop += 1
        x, ma = so(v, ten), biet[ten]
        goc = max(abs(ma), max((abs(y) for k, y in biet.items() if not k.startswith(('goc', 'huong'))), default=0) * 1e-3)
        if ten in ('goc', 'huong'):
            sai = abs((x - ma + 180) % 360 - 180) > 2
        else:
            sai = abs(abs(x) - ma) > sai_so * goc
            if sai and ten == 'v' and loai == 'nem' and m.get('t') is None:      # không nói lúc nào thì có thể là lúc chạm đất
                sai = abs(abs(x) - biet['v_cham']) > sai_so * goc
        if sai:
            loi.append(f'{ten}: lời giải ghi {vn(x)}, tính từ dữ kiện của hình được {vn(ma)}')
    if loai == 'vecto':
        P = next((v for k, v in t['vt'].items() if _ten(k) == 'P'), None)
        if P and not m.get('truc') and abs((goc_cua(P) + 90 + 180) % 360 - 180) > 1:
            loi.append('trọng lực P phải hướng thẳng đứng xuống dưới ("huong": -90)')
        H = {**t['vt'], 'x': (1, 0), m.get('tong') or '': t['tong']}
        for c in m.get('cung') or []:
            so_do = re.match(r'\s*(\d+(?:[.,]\d+)?)\s*°', str(c[2])) if len(c) > 2 else None
            if so_do and c[0] in H and c[1] in H:
                that = abs((goc_cua(H[c[0]]) - goc_cua(H[c[1]]) + 180) % 360 - 180)
                if abs(that - so(so_do.group(1))) > 1:
                    loi.append(f'góc giữa {c[0]} và {c[1]} theo "huong" là {vn(that)}°, nhãn ghi {so_do.group(1)}°')
    if not de or m.get('tuong_trung'):
        return loi
    than = de.split(CHO_CHON)[0]
    if loai != 'vecto' and not khop:
        loi.append('thiếu "kq": ghi các độ lớn đã tính trong lời giải (' + ', '.join(k for k in list(biet)[:5]) + '…); bài chỉ có chữ thì thêm "tuong_trung":true')
    tap, tap_giai = so_trong_de(de), so_trong_de(giai)

    def co(v):
        return _co_trong(v, tap) or _co_trong(v, tap_giai, lech=.02)
    dau, dau_giai, can = dien_tich_trong_de(than), dien_tich_trong_de(giai), []

    def soi_dau(ten, v):
        d = dau.get(ten) or dau_giai.get(ten)
        if d and v * d < 0:
            loi.append(f'{ten}: {"đề" if dau.get(ten) else "lời giải"} cho điện tích {"dương" if d > 0 else "âm"}, mô tả ghi ngược dấu')
    if loai == 'dien':
        ten_q = {k: _ten(v).replace('_', '').replace('Q', 'q') for k, v in (m.get('ten_q') or {}).items()}
        if dau and not ten_q:
            loi.append('thiếu "ten_q": tên từng điện tích như trong đề')
        for k, v in m['q'].items():
            v = so(v)
            soi_dau(ten_q.get(k), v)
            # điện tích thử đặt tại điểm xét mà đề không cho (bài cân bằng) → không đòi có trong đề
            if (k != m.get('tai') or ten_q.get(k) in dau) and abs(abs(v) - 1.6e-19) > 1e-21:
                can.append(('q ' + k, v))
    elif loai == 'treo' and m.get('q'):
        soi_dau('q' if 'q' in dau or len(dau) != 1 else next(iter(dau)), so(m['q']))
    elif loai == 'vecto':
        can += [(_ten(x['ten']), so(x['do_lon'])) for x in m['vt']]
    elif loai == 'nghieng':
        len_ = re.search(r'(?:trượt|chuyển động|chạy|leo|lăn|kéo|đẩy|phóng|đi)[^.;?]{0,40}\blên\b', than, re.I)
        xuong = re.search(r'(?:trượt|chuyển động|chạy|lăn|đi|tuột)[^.;?]{0,40}\bxuống\b', than, re.I)
        if m.get('chieu') and bool(len_) != bool(xuong) and t['chieu'] != (-1 if len_ else 1):
            loi.append(f'đề nói vật đi {"lên" if len_ else "xuống"} dốc, mô tả ghi ngược "chieu"')
        if m.get('F') and re.search(r'lực[^.;?]{0,60}(?:nằm ngang|phương ngang)', than, re.I):
            loi.append('lực F nằm ngang: loại hình mặt nghiêng chỉ vẽ lực dọc mặt dốc')
    if loai not in ('dien', 'vecto'):
        can += [(k, so(m[k])) for k in ('goc', 'v0', 'h', 'P', 'm', 'mu', 'F') if m.get(k) not in (None, 0)]
    if CO_ANH not in de:
        thieu = [k for k, v in can if v and not co(v) and not (k == 'P' and any(co(v / g) for g in (9.8, 9.81, 10)))]
        if thieu:
            loi.append('dữ kiện không thấy trong đề và lời giải: ' + ', '.join(thieu))
    return loi


# ── VẼ ───────────────────────────────────────────────────────────────────────
def _ti_le(ds, lon, nho=.55):
    """Hệ số thu vectơ về giấy: dài nhất = lon (cm). Vectơ quá ngắn được kéo tới `nho` → hình không còn theo tỉ lệ."""
    L = [dai(v) for v in ds if dai(v) > 0]
    k = lon / max(L)
    meo = min(L) * k < nho
    return k, meo


def _keo(v, k, nho=.55):
    L = dai(v) * k
    if L == 0:
        return (0.0, 0.0)
    f = max(L, nho) / dai(v)
    return (v[0] * f, v[1] * f)


def _hbh(g, goc, a, b):
    c = cong(cong(goc, a), b)
    for x in (a, b):
        g.duong(cong(goc, x), c, PHU, .95, (4, 2.6), tranh=.7, z=3)


def ve(m, duong_ra, dpi=300):
    """Vẽ mô tả m ra PNG. Ném MoTaSai nếu mô tả sai. → {'rong_cm', 'cao_cm', 'nhan_bi_de', 'theo_ti_le', 'so'}"""
    if r := _rieng(m):
        return r.ve(m, duong_ra, dpi)
    t = tinh(m)
    g = Giay()
    meo = {'dien': _ve_dien, 'treo': _ve_treo, 'nghieng': _ve_nghieng, 'nem': _ve_nem, 'vecto': _ve_vecto}[m['loai']](g, m, t)
    ra = g.xuat(duong_ra, dpi)
    ra.update(theo_ti_le=not meo, so={k: float(f'{v:.4g}') for k, v in t['so'].items()})
    return ra


def _duong_bao(Q):
    """Tên các đỉnh của đường bao lồi, theo vòng."""
    ds = sorted(Q, key=lambda a: Q[a])

    def nua(thu):
        ra = []
        for a in thu:
            while len(ra) > 1:
                p, q, r = Q[ra[-2]], Q[ra[-1]], Q[a]
                if (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]) > 1e-3:
                    break
                ra.pop()
            ra.append(a)
        return ra[:-1]
    return nua(ds) + nua(ds[::-1])


def _tren_doan(p, a, b):
    return dai(tru(p, a)) + dai(tru(p, b)) - dai(tru(a, b)) < .02


def _ve_dien(g, m, t):
    P, tai, q, nguon = t['P'], m['tai'], t['q'], t['nguon']
    xs, ys = [p[0] for p in P.values()], [p[1] for p in P.values()]
    rong, cao = max(xs) - min(xs), max(ys) - min(ys)
    k = min(6.2 / rong if rong else 9e9, 4.0 / cao if cao else 9e9)
    Q = {a: ((p[0] - min(xs)) * k, (p[1] - min(ys)) * k) for a, p in P.items()}
    O = Q[tai]
    ds = list(t['vt'].items())
    thang = cao < .03 * (rong or 1)
    # các cạnh + độ dài
    nhan_canh = {frozenset(c): '\\text{' + vn(so(v)) + ' ' + m.get('dv', 'cm') + '}' for c, v in (m.get('canh') or {}).items() if len(c) == 2}
    for c in m.get('an_canh') or []:                # độ dài đề không cho (AI tự suy ra): dựng hình đúng nhưng không ghi số
        nhan_canh.pop(frozenset(c), None)
    if m.get('tuong_trung'):                        # bài chữ: số trong mô tả chỉ để dựng hình, không ghi ra
        nhan_canh = {}
    nhan_canh.update({frozenset(c): str(v) for c, v in (m.get('nhan_canh') or {}).items()})
    G = (sum(p[0] for p in Q.values()) / len(Q), sum(p[1] for p in Q.values()) / len(Q))
    ten = list(Q)
    canh = [(a, b) for i, a in enumerate(ten) for b in ten[i + 1:]]
    if len(ten) >= 4:                               # đường bao ngoài; điểm nằm trong / trên cạnh thì nối nét đứt tới các điện tích
        bao = _duong_bao(Q)
        canh = list(zip(bao, bao[1:] + bao[:1]))
        if tai not in bao:
            for a in nguon:
                if not any(_tren_doan(O, Q[x], Q[y]) and a in (x, y) for x, y in canh):
                    g.duong(O, Q[a], PHU, .9, (4, 2.6), z=2)
    if thang:
        thu = sorted(ten, key=lambda a: Q[a][0])
        canh = list(zip(thu, thu[1:]))
    if len(t['vt']) == 2 and not thang and m.get('trung_diem'):     # đường trung trực: hạ đường cao xuống trung điểm
        a, b = nguon
        H = ((Q[a][0] + Q[b][0]) / 2, (Q[a][1] + Q[b][1]) / 2)
        g.duong(O, H, PHU, .9, (6, 2.2, 1.2, 2.2), z=2)
        g.cung(H, 90, 180, .42, mau=PHU)
        g.nhan('\\text{' + m['trung_diem'] + '}', H, (0.3, -1), DEN, 12.5)
    for a, b in canh:
        g.duong(Q[a], Q[b], NET, 1.0, z=2)
        L = nhan_canh.get(frozenset((a, b)))
        if L is not None and thang:
            y, x0, x1 = -.98, min(Q[a][0], Q[b][0]), max(Q[a][0], Q[b][0])
            g.duong((x0 + .16, y), (x1 - .16, y), DEN, .8)
            g.dau((x0 + .02, y), (-1, 0), DEN, .2, 3)
            g.dau((x1 - .02, y), (1, 0), DEN, .2, 3)
            for x in (x0, x1):
                g.duong((x, y - .1), (x, -.28), PHU, .7, tranh=.3)
            g.nhan(L, ((x0 + x1) / 2, y), (0, -1), DEN, 11.5, uu=2)
        elif L is not None:
            M = ((Q[a][0] + Q[b][0]) / 2, (Q[a][1] + Q[b][1]) / 2)
            ra = (0, -1) if thang or abs(Q[a][1] - Q[b][1]) < 1e-6 else tru(M, G)
            if tai not in (a, b):
                ra = (0, -1)
            tai_ds = [(cong(Q[a], tru(Q[b], Q[a]), f), ra) for f in (.5, .38, .62, .3)]
            g.nhan(L, tai_ds, None, DEN, 11.5, uu=2, cach=.02 if not thang else 0)
    # vectơ tại điểm xét
    T = t['tong']
    tat = [v for _, v in ds] + ([T] if len(ds) > 1 and t['so'].get(t['ten_tong']) else [])
    kv, meo = _ti_le(tat, 2.7 if not thang else 2.5 if len(ds) > 1 else 1.7)
    if thang:                                       # cùng đường thẳng: vectơ không được đâm qua điện tích bên cạnh
        for v in tat:
            for a in nguon:
                r = tru(Q[a], O)
                if r[0] * v[0] > 0:
                    kv = min(kv, max(dai(r) - .42, .7) / dai(v))
        meo = min(dai(v) for v in tat) * kv < .55
    else:                                           # vectơ hướng thẳng tới một điện tích thì dừng trước điện tích đó
        for v in tat:
            for a in nguon:
                r = tru(Q[a], O)
                if r[0] * v[0] + r[1] * v[1] > .998 * dai(r) * dai(v):
                    kv = min(kv, max(dai(r) - .45, .7) / dai(v))
    if meo and len(ds) == 2:                         # tỉ lệ quá lệch: kéo vectơ ngắn rồi dựng lại tổng cho kín hình bình hành
        W = [_keo(v, kv, .8) for _, v in ds]
    else:
        W = [_keo(v, kv) for _, v in ds]
    TT = (sum(w[0] for w in W), sum(w[1] for w in W))
    cung_phuong = thang or all(abs(w[0] * W[0][1] - w[1] * W[0][0]) < .03 * dai(w) * dai(W[0]) for w in W)
    co_tong = len(W) > 1 and dai(TT) > .06
    if len(W) == 2 and not cung_phuong:
        _hbh(g, O, *W)
        a, b = goc_cua(W[0]), goc_cua(W[1])
        lech = abs((a - b + 180) % 360 - 180)
        nh = m.get('goc_ten') or (vn(round(lech)) + '°' if abs(lech - round(lech)) < .05 and abs(lech - 90) > .3 else None)
        if nh or abs(lech - 90) < .3:                # góc lẻ mà AI không đặt tên thì không ghi
            g.cung(O, a, b, .52, nh)
    if cung_phuong and len(W) > 1:                   # cùng giá: tách nhẹ lên / xuống để không chồng nét
        u = (W[0][0] / dai(W[0]), W[0][1] / dai(W[0]))
        n = (-u[1], u[0]) if u[0] >= 0 else (u[1], -u[0])
        cung_chieu = {}
        for i, ((nm, _), w) in enumerate(zip(ds, W)):
            s = 1 if w[0] * u[0] + w[1] * u[1] > 0 else -1
            j = cung_chieu.get(s, 0)
            cung_chieu[s] = j + 1
            g.vecto(cong(O, n, j * .2), w, NAVY, 1.7, nm, uu_tien=n)
        if co_tong:
            g.vecto(cong(O, n, -.24), TT, CAM, 2.1, t['ten_tong'], uu_tien=(-n[0], -n[1]))
    else:
        for (nm, _), w in zip(ds, W):
            g.vecto(O, w, NAVY, 1.7, nm)
        if co_tong:                                  # hai lực kia triệt tiêu: tổng trùng lực còn lại → tách ra cho thấy cả hai
            trung = next((w for w in W if abs(w[0] * TT[1] - w[1] * TT[0]) < .03 * dai(w) * dai(TT)
                          and w[0] * TT[0] + w[1] * TT[1] > 0), None) if len(W) > 2 else None
            n = (TT[1] / dai(TT) * .2, -TT[0] / dai(TT) * .2) if trung else (0, 0)
            g.vecto(cong(O, n), TT, CAM, 2.2, t['ten_tong'], uu_tien=n if trung else None)
    # điện tích + tên điểm
    ten_q = m.get('ten_q') or {}
    for a, p in Q.items():
        if a in q:
            g.dien_tich(p, q[a])
        else:
            g.tron(p, .06, DEN, DEN, .8)
        xa = tru(p, G)
        if a == tai:
            s = (sum(w[0] for w in W), sum(w[1] for w in W))
            xa = (-s[0], -s[1]) if dai(s) > .1 and not thang else (-.8 * math.copysign(1, s[0]), 1) if thang else (0, 1)
        elif thang:
            xa = (0, 1)
        elif abs(p[1]) < 1e-6 and O[1] > 0:
            xa = (-.6 if p[0] < G[0] else .6, -1) if False else (-1 if p[0] < G[0] else 1, -.25)
        nh = '\\text{' + a + '}' + (' (' + ten_q[a] + ')' if ten_q.get(a) else '')
        g.nhan(nh, p, xa, DEN, 12.5, uu=1, cach=.17 if a in q else .04)
    if len(nguon) == 1 and t['ve'] == 'F':           # hai điện tích: vẽ đủ cặp lực (định luật III Newton)
        cap = t['cap']
        g.nhans = [x for x in g.nhans if x[1] != '\\vec{' + ds[0][0] + '}']
        n, w = t['P'], W[0]
        g.nhan('\\vec{' + cap[0] + '}', cong(O, w, .75), (0, 1), NAVY, 13, uu=0, cach=.08)
        g.vecto(Q[nguon[0]], (-w[0], -w[1]), CAM, 1.7)
        g.nhan('\\vec{' + cap[1] + '}', cong(Q[nguon[0]], w, -.75), (0, 1), CAM, 13, uu=0, cach=.08)
    return meo


def _ve_treo(g, m, t):
    a, ph = t['goc'], t['phia']
    a0, a = a, max(a, 14.0)                          # góc rất nhỏ thì vẽ rộng ra cho nhìn được
    L = 4.4
    O = (0.0, 0.0)
    B = cong(O, cuc(L, -90 + ph * a))
    # giá treo
    g.duong((-.9, 0), (.9, 0), NET, 1.6, z=4)
    for i in range(7):
        x = -.78 + i * .26
        g.duong((x, 0), (x + .16, .17), NET, .8, tranh=.3)
    P, F, T = t['vt']['P'], t['vt'][t['ten_luc']], t['vt']['T']
    if a != a0:
        F = (ph * dai(P) * math.tan(math.radians(a)), 0)
        T = (-F[0], -P[1])
    kv, meo = _ti_le([P, F, T], 2.25)
    meo = meo or a != a0
    p, f, tt = _keo(P, kv), _keo(F, kv), _keo(T, kv)
    if meo:
        tt = (-p[0] - f[0], -p[1] - f[1])
    g.duong(O, (0, -L * 1.02), PHU, .9, (6, 2.2, 1.2, 2.2), z=2)
    g.duong(O, B, NET, 1.2, z=3)
    g.cung(O, -90, -90 + ph * a, 1.3 if a < 40 else .8, m.get('goc_ten') or vn(a0) + '°')
    if m.get('E'):                                   # điện trường đều nằm ngang
        s = 1 if str(m['E']).startswith('ph') else -1
        x0 = min(-1.3, B[0] - 1.6) - 1.55 if ph > 0 else max(1.3, B[0] + 1.6)
        for i, y in enumerate((-1.1, -2.1, -3.1)):
            d, c = ((x0, y), (1.5, 0)) if s > 0 else ((x0 + 1.5, y), (-1.5, 0))
            g.duong(d, cong(d, c, .9), XANH, 1.0, z=1)
            g.dau(cong(d, c), c, XANH, .22, z=2)
        g.nhan('\\vec{E}', (x0 + .75, -1.1), (0, 1), XANH, 13)
    _hbh(g, B, p, f)
    g.vecto(B, (p[0] + f[0], p[1] + f[1]), CAM, 2.0, m.get('hop', "P'"))
    g.vecto(B, tt, NAVY, 1.7, 'T')
    g.vecto(B, p, NAVY, 1.7, 'P')
    g.vecto(B, f, NAVY, 1.7, t['ten_luc'])
    q = so(m.get('q'), 'q', False)
    if m.get('hai'):
        B2 = (-B[0], B[1])
        g.duong(O, B2, NET, 1.2, z=3)
        g.vecto(B2, (-f[0], -f[1]), NAVY, 1.7, m.get('luc2', "F'"))
        y = B[1] - max(-p[1] - f[1], 0) - 1.0
        g.duong((B2[0] + .15, y), (B[0] - .15, y), DEN, .8)
        g.dau((B2[0], y), (-1, 0), DEN, .2, 3)
        g.dau((B[0], y), (1, 0), DEN, .2, 3)
        for x, yy in ((B2[0], B2[1] - .3), (B[0], y + .25)):
            g.duong((x, yy), (x, y - .1), PHU, .7, tranh=.3)
        g.nhan(m.get('r_ten', 'r'), (0, y), (0, -1), DEN, 12.5)
        g.dien_tich(B2, q or 1, .22) if q else g.tron(B2, .2, '#C9D3E2', NAVY, 1.1)
    if q:
        g.dien_tich(B, q, .22)
    else:
        g.tron(B, .2, '#C9D3E2', NAVY, 1.1)
    return meo


def _ve_nghieng(g, m, t):
    a, d, n = t['goc'], t['d'], t['n']
    day = min(6.4, 3.5 / math.tan(math.radians(a)))
    A, C = (0.0, 0.0), (day, 0.0)
    D = (day, day * math.tan(math.radians(a)))
    g.da_giac([A, C, D], '#EEF1F6', NET, 1.2, z=1)
    dai_doc = dai(D)
    M = cong(A, D, .56)
    w, h = 1.15, .72
    u = (-d[0], -d[1])                               # lên dốc
    goc = cong(M, u, -w / 2)
    hop = [goc, cong(goc, u, w), cong(cong(goc, u, w), n, h), cong(goc, n, h)]
    g.da_giac(hop, '#D5DEEC', NAVY, 1.2, z=2, tranh=False)
    G = cong(M, n, h / 2)
    ds = {k: v for k, v in t['vt'].items()}
    kv, meo = _ti_le(ds.values(), 2.55)
    px, py = (t['Px'][0] * kv, t['Px'][1] * kv), (t['Py'][0] * kv, t['Py'][1] * kv)
    if m.get('phan_tich', True):
        _hbh(g, G, px, py)
        g.vecto(G, px, XANH, 1.4, 'P_x')
        g.vecto(G, py, XANH, 1.4, 'P_y')
        g.cung(G, -90, goc_cua(py), .72, m.get('goc_ten') or 'α')
    ten_dv = {'P': CAM}
    lech, ten_F = {}, t['ten_F']
    ms = ds.get('F_{ms}')
    if ten_F in ds and (t['cF'] == 1 or ms and ms[0] * ds[ten_F][0] > 0):    # F cùng chiều Px hoặc ma sát: nâng nhẹ khỏi nó
        lech[ten_F] = .2
    for k, v in ds.items():
        g.vecto(cong(G, n, lech.get(k, 0)), _keo(v, kv, .7), ten_dv.get(k, NAVY), 1.8, k)
    g.tron(G, .05, DEN, DEN, .6, z=8)
    g.cung(A, 0, a, 1.0, (m.get('goc_ten') or 'α') + (' = ' + vn(a) + '°' if not m.get('goc_ten') else ''))
    if m.get('chieu') and not m.get('dung_yen'):      # chiều chuyển động
        c = t['chieu']
        s0 = cong(cong(hop[2] if c < 0 else hop[3], n, .55), d, .1 * c)
        g.vecto(s0, (d[0] * .95 * c, d[1] * .95 * c), PHU, 1.2, 'v')
    return meo


def _ve_nem(g, m, t):
    v0, G, h, a, tc, tM = t['v0'], t['g'], t['h'], t['a'], t['tc'], t['tM']
    L, H = t['so']['L'], t['so']['H']
    k = min(7.2 / L, 4.6 / H)
    f = lambda s: (t['vx'] * s * k, (h + t['vy0'] * s - G * s * s / 2) * k)
    O, X = f(0), f(tc)
    # mặt đất + gạch chéo
    x1 = X[0] + 1.3
    g.duong((-.5, 0), (x1, 0), NET, 1.2)
    for i in range(int((x1 + .4) / .32)):
        x = -.4 + i * .32
        g.duong((x, 0), (x - .13, -.14), NET, .7, tranh=.15)
    qd = [f(tc * i / 60) for i in range(61)]
    g.gay(qd, NAVY, 1.5, z=3)
    # trục
    if h > 0 and a == 0:
        g.duong(O, (X[0] + .9, O[1]), PHU, .9, z=2)
        g.dau((X[0] + 1.0, O[1]), (1, 0), PHU, .2, 2)
        g.nhan('x', (X[0] + 1.0, O[1]), (0, -1), DEN, 12)
        g.duong((0, O[1]), (0, .5), PHU, .9, z=2)
        g.dau((0, .02), (0, -1), PHU, .2, 2)
        g.nhan('y', (0, .15), (1, .3), DEN, 12)
        g.duong((0, .5), (0, .05), PHU, .9, z=2)
    else:
        g.duong((0, 0), (0, max(p[1] for p in qd) + .8), PHU, .9, z=2)
        g.dau((0, max(p[1] for p in qd) + .9), (0, 1), PHU, .2, 2)
        g.nhan('y', (0, max(p[1] for p in qd) + .9), (-1, 0), DEN, 12)
        g.dau((x1, 0), (1, 0), NET, .2, 4)
        g.nhan('x', (x1, 0), (0, -1), DEN, 12)
        if a:
            g.cung(O, 0, a, .8, m.get('goc_ten') or vn(a) + '°')
            if h > 0:
                g.duong(O, cong(O, (1.3, 0)), PHU, .8, (4, 2.6), z=2)
    g.nhan('\\text{O}', O, (-1, .4), DEN, 12.5, cach=.05)
    kv = 1.75 / max(v0, t['so']['v'])
    g.vecto(O, (t['vx'] * kv, t['vy0'] * kv), NAVY, 1.8, 'v_0', uu_tien=(0, 1) if a == 0 else None)
    # điểm M và vận tốc thành phần
    M = f(tM)
    w, z_ = (t['vx'] * kv, 0), (0, (t['vy0'] - G * tM) * kv)
    if dai(z_) > .25:
        _hbh(g, M, w, z_)
        g.vecto(M, w, XANH, 1.4, 'v_x')
        g.vecto(M, z_, XANH, 1.4, 'v_y')
        g.vecto(M, cong(w, z_), CAM, 2.0, 'v')
    else:
        g.vecto(M, w, CAM, 2.0, 'v')
    g.tron(O, .1, NAVY, NAVY)
    g.tron(M, .1, NAVY, NAVY)
    g.nhan('\\text{M}', M, (-1, -1), DEN, 12.5, cach=.05)
    # kích thước
    if h > 0:
        x = -.75
        g.duong((x, .22), (x, O[1] - .22), DEN, .8, tranh=1)
        g.dau((x, 0), (0, -1), DEN, .2, 3)
        g.dau((x, O[1]), (0, 1), DEN, .2, 3)
        g.duong((x - .15, O[1]), (-.12, O[1]), PHU, .7, tranh=.3)
        g.nhan('h', (x, O[1] / 2), (-1, 0), DEN, 12.5)
    y = -.5
    g.duong((.2, y), (X[0] - .2, y), DEN, .8)
    g.dau((0, y), (-1, 0), DEN, .2, 3)
    g.dau((X[0], y), (1, 0), DEN, .2, 3)
    g.duong((X[0], y - .12), (X[0], -.02), PHU, .7, tranh=.3)
    g.duong((0, y - .12), (0, -.02), PHU, .7, tranh=.3)
    g.nhan('L', (X[0] / 2, y), (0, -1), DEN, 12.5)
    if a > 0 and h == 0:
        i = max(range(61), key=lambda j: qd[j][1])
        g.duong((qd[i][0], 0), qd[i], PHU, .8, (4, 2.6), z=2)
        g.nhan('H', cong((qd[i][0], 0), (0, qd[i][1] * .3)), (1, 0), DEN, 12.5)
    return False


def _ve_vecto(g, m, t):
    ds = list(t['vt'].items())
    T = t['tong']
    tat = [v for _, v in ds] + ([T] if m.get('tong') and dai(T) else [])
    kv, meo = _ti_le(tat, 3.4 if not m.get('can_bang') else 2.6)
    O = (0.0, 0.0)
    W = {k: _keo(v, kv) for k, v in ds}
    if m.get('truc'):                                # giản đồ vectơ quay: trục Ox + góc pha từng vectơ
        r = max(dai(w) for w in list(W.values()) + [cong((0, 0), (T[0] * kv, T[1] * kv))])
        g.duong((-.4, 0), (r + .7, 0), PHU, 1.0, z=2)
        g.dau((r + .8, 0), (1, 0), PHU, .22, 3)
        g.nhan('x', (r + .8, 0), (0, -1), DEN, 12.5)
    vat = m.get('vat')
    if vat == 'hop':
        g.da_giac([(-.55, -.35), (.55, -.35), (.55, .35), (-.55, .35)], '#D5DEEC', NAVY, 1.1, z=2, tranh=False)
    if m.get('can_bang') and len(ds) == 3:           # dựng hợp lực của hai lực đầu = đối của lực thứ ba
        (k1, _), (k2, _), (k3, _) = ds
        _hbh(g, O, W[k1], W[k2])
        hop = m.get('hop') or ('F_{12}' if (_ten(k1), _ten(k2)) == ('F_1', 'F_2') else None)      # tên lạ với lời giải thì để trống
        g.vecto(O, cong(W[k1], W[k2]), CAM, 1.9, hop, net=(5, 2))
    elif m.get('tong') and len(ds) == 2:
        _hbh(g, O, *W.values())
    for k, w in W.items():
        g.vecto(O, w, NAVY, 1.8, k)
    if m.get('tong') and dai(T) * kv > .06:
        g.vecto(O, (sum(w[0] for w in W.values()), sum(w[1] for w in W.values())), CAM, 2.2, m['tong'])
    H = {**W, 'x': (1, 0), m.get('tong') or '': (T[0] or 1e-9, T[1])}
    for i, c in enumerate(m.get('cung') or []):       # [["F_1", "F_2", "60°"], …]
        if c[0] in H and c[1] in H:
            g.cung(O, goc_cua(H[c[0]]), goc_cua(H[c[1]]), .62 + .36 * i, c[2] if len(c) > 2 else None)
    g.nhan('\\text{' + m.get('diem', 'O') + '}', O, (-(T[0] or 1), -(T[1] or 1)) if m.get('tong') else (-1, -.6), DEN, 12.5, cach=.05, uu=2)
    if vat != 'hop':
        g.tron(O, .07, DEN, DEN, .6)
    return meo
