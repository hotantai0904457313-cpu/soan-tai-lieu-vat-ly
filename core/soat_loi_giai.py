# -*- coding: utf-8 -*-
"""Soát PHÉP TÍNH trong lời giải của câu đổi số (core/rut_khuon.py). Không gọi AI.

Lời giải của câu mới là lời giải cũ thay số. AI viết khuôn mà quên một chỗ ("= 15 cm" để cứng) thì câu mới có đáp án
đúng nhưng lời giải sai. Ở đây đọc từng công thức $…$, tính mọi vế CHỈ CÓ SỐ rồi so các vế nối nhau bằng dấu bằng:

    lech(r'$F = \\frac{9.10^{9}.2}{3} = 5$')  →  ['9.10^{9}… = 6.10^{9} nhưng ghi 5']

Vế có chữ, có hàm lạ, đọc không chắc thì bỏ qua: thà không nói gì còn hơn báo oan.
"""
import math
import re

LECH = .03                      # các bước trung gian in 3 chữ số có nghĩa nên cộng dồn tới 1–2 %

_THE = re.compile(r'''\s+|\\[,;:!\ ]|\\(?:left|right|displaystyle|limits)\b(?![a-z])
    |(?P<so>\d+(?:,\d+)?)
    |(?P<dv>(?:\^\s*\{?\s*\\circ\s*\}?|°)\s*(?:\\(?:mathrm|text)\s*\{\s*[CKF]\s*\}|C\b)?|\\(?:mathrm|text|mathit|rm)\s*\{(?P<ten>[^{}]*)\}(?:\s*\^\s*\{?\s*-?\d\s*\}?)?(?:\s*/\s*\\(?:mathrm|text)\s*\{[^{}]*\}(?:\s*\^\s*\{?\s*-?\d\s*\}?)?)*)
    |(?P<ham>\\(?:frac|dfrac|tfrac|sqrt|sin|cos|tan|cot|pi|mu|Omega)(?![A-Za-z]))
    |(?P<nhan>\\cdot|\\times|[.·×*])
    |(?P<dau>[-+−–/:^(){}|\[\]])''', re.X)


class _Bo(Exception):
    """Vế này không đọc được chắc chắn."""


def _the(s):
    ra, i = [], 0
    while i < len(s):
        m = _THE.match(s, i)
        if not m:
            raise _Bo
        i = m.end()
        if m.lastgroup is None:
            continue
        if m.group('dv') is not None:
            ra.append(('dv', re.sub(r'\s+', '', m.group('dv'))))
        elif m.group('so'):
            ra.append(('so', float(m.group('so').replace(',', '.'))))
        elif m.group('ham'):
            ra.append(('ham', m.group('ham')[1:].replace('dfrac', 'frac').replace('tfrac', 'frac')))
        elif m.group('nhan'):
            ra.append(('dau', '*'))
        else:
            ra.append(('dau', {'−': '-', '–': '-', ':': '/'}.get(m.group('dau'), m.group('dau'))))
    return ra


class _Doc:
    """Bộ đọc đệ quy: tổng → tích → luỹ thừa → số."""

    def __init__(self, the):
        self.t, self.i, self.dv = the, 0, []

    def xem(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def lay(self, v=None):
        x = self.xem()
        if v is not None and x != ('dau', v):
            raise _Bo
        self.i += 1
        return x

    def tong(self):
        dau = 1
        while self.xem() in (('dau', '-'), ('dau', '+')):
            dau *= -1 if self.lay()[1] == '-' else 1
        v = dau * self.tich()
        while self.xem() in (('dau', '-'), ('dau', '+')):
            d = self.lay()[1]
            v = v - self.tich() if d == '-' else v + self.tich()
        return v

    def tich(self):
        v = self.mu()
        while True:
            k, x = self.xem()
            if (k, x) in (('dau', '*'), ('dau', '/')):
                self.lay()
                am = 1
                while self.xem() == ('dau', '-'):
                    self.lay()
                    am = -am
                y = am * self.mu()
                v = v * y if x == '*' else v / y
            elif k == 'ham' or (k, x) in (('dau', '('), ('dau', '{')):         # 2\sqrt{3}, 2(3 + 1): dấu nhân ẩn
                v *= self.mu()
            elif k == 'so':
                raise _Bo                                                     # hai số cạnh nhau: không hiểu
            elif k == 'dv':
                self.dv.append((self.i, x))
                self.lay()
            else:
                return v

    def mu(self):
        v = self.goc()
        while self.xem() == ('dau', '^'):
            self.lay()
            n = self.nhom()
            if abs(n) > 40:
                raise _Bo
            v = v ** n
            if isinstance(v, complex):
                raise _Bo
        return v

    def nhom(self):
        """{…} hoặc một thẻ đơn (kèm dấu trừ)."""
        if self.xem() == ('dau', '{'):
            self.lay()
            v = self.tong()
            self.lay('}')
            return v
        if self.xem() == ('dau', '-'):
            self.lay()
            return -self.nhom()
        k, x = self.lay()
        if k == 'so':
            return x
        raise _Bo

    def goc(self):
        k, x = self.lay()
        if k == 'so':
            return x
        if (k, x) in (('dau', '('), ('dau', '{'), ('dau', '|')):
            v = self.tong()
            self.lay({'(': ')', '{': '}', '|': '|'}[x])
            return abs(v) if x == '|' else v
        if k != 'ham':
            raise _Bo
        if x == 'pi':
            return math.pi
        if x == 'frac':
            a = self.nhom()
            b = self.nhom()
            if not b:
                raise _Bo
            return a / b
        if x == 'sqrt':
            n = 2
            if self.xem() == ('dau', '['):
                self.lay()
                n = self.tong()
                self.lay(']')
            v = self.nhom()
            if v < 0 or not n:
                raise _Bo
            return v ** (1 / n)
        if x in ('sin', 'cos', 'tan', 'cot'):
            n = 1
            if self.xem() == ('dau', '^'):
                self.lay()
                n = self.nhom()
            j = len(self.dv)
            v = self.nhom() if self.xem() == ('dau', '{') else self.goc()
            if self.xem()[0] == 'dv':
                self.dv.append((self.i, self.lay()[1]))
            do = [d for d in self.dv[j:] if '\\circ' in d[1] or '°' in d[1]]
            self.dv = self.dv[:j]
            a = math.radians(v) if do else v
            f = {'sin': math.sin, 'cos': math.cos, 'tan': math.tan}.get(x)
            y = f(a) if f else 1 / math.tan(a)
            return y ** n
        raise _Bo


def tinh_ve(s):
    """Một vế → (giá trị, hệ số đơn vị về SI hoặc None nếu không có / không rõ đơn vị). None nếu không phải vế toàn số."""
    from core.tuong_tu import DON_VI
    s = s.strip().rstrip('.;,').strip()
    s = re.sub(r'\\mu\s*(?=\\(?:mathrm|text)\s*\{)', lambda m: '', s) if not re.search(r'\d\s*\\mu', s) else re.sub(r'\\mu\s*\\(mathrm|text)\s*\{', r'\\\1{µ', s)
    s = re.sub(r'\\(Omega|mu)\b', '', s) if not re.search(r'\d\s*\\Omega', s) else re.sub(r'\\Omega\b', r'\\mathrm{Ω}', s)
    if not s:
        return None
    try:
        d = _Doc(_the(s))
        v = d.tong()
        if d.i != len(d.t) or not math.isfinite(v):
            return None
    except (_Bo, ZeroDivisionError, OverflowError, ValueError, RecursionError):
        return None
    if not d.dv:
        return v, None, False
    cuoi = d.dv[-1]
    if len(d.dv) > 1 or cuoi[0] != len(d.t) - 1:                                # đơn vị nằm giữa phép tính: chỉ so số
        return v, None, True
    ten = re.sub(r'\\(?:mathrm|text|mathit|rm)|[{}]', '', cuoi[1]).replace('^2', '²').replace('^3', '³').strip()
    return v, DON_VI.get(ten.strip('()')), True


def _bang(a, b) -> bool:
    """Hai vế nối nhau có khớp không, chịu được một bên ghi đơn vị, một bên không."""
    (x, hx, cx), (y, hy, cy) = a, b
    if not x and not y:
        return True

    def gan(p, q):
        return abs(p - q) <= LECH * max(abs(p), abs(q))
    if gan(x, y) or gan(abs(x), abs(y)) and x * y < 0 and min(abs(x), abs(y)) < 1e-300:
        return True
    if hx and hy:
        return gan(x * hx, y * hy)
    if (hx and gan(x * hx, y)) or (hy and gan(y * hy, x)):
        return True
    if cx or cy:                                                               # đơn vị không rõ: đổi đơn vị là lệch một luỹ thừa của 10, 60, 3,6…
        t = abs(x / y) if y else 0
        if t and x * y > 0 and any(gan(t, h) or gan(1 / t, h) for h in (3.6, 60, 3600, 273, *(10.0 ** n for n in range(1, 13)))):
            return True
    return False


_SPAN = re.compile(r'\$\$?([^$]+?)\$\$?')
_NOI = re.compile(r'\\approx|\\simeq|\\Rightarrow|\\Leftrightarrow|\\to(?![a-z])|\\quad|\\qquad|[=≈;]|,\s')


def _chuoi(ct):
    """Tách công thức thành các chuỗi đẳng thức: phẩy có dấu cách, chấm phẩy, mũi tên thì sang chuỗi mới."""
    ve, cu, ds = [], 0, []
    sau = 0
    for m in _NOI.finditer(ct):
        if ct.count('{', 0, m.start()) != ct.count('}', 0, m.start()):
            continue
        ve.append(ct[sau:m.start()])
        if m.group(0) not in ('=', '≈', '\\approx', '\\simeq'):
            ds.append(ve)
            ve = []
        sau = m.end()
    ve.append(ct[sau:])
    ds.append(ve)
    return ds


def _do_lam_tron(a, b, chu) -> bool:
    """"0,518 = 0,5": vế sau là một con số trơ, chỉ lệch vì làm tròn tới chữ số cuối."""
    m = re.match(r'\s*[-−]?\s*\d+(?:,(\d+))?(?![\d,]*\d)\s*(?:\\(?:mathrm|text|Omega|mu)|\\[,;: ]|\^\s*\{?\s*\\circ|°|$)', chu)
    if not m:
        return False
    tron = re.search(r'\d\d(0+)\b', re.sub(r'\\.*', '', chu)) if not m.group(1) else None          # "114 = 110": lấy hai chữ số có nghĩa
    buoc = 10.0 ** (len(tron.group(1)) if tron else -len(m.group(1) or ''))
    return abs(a - b) <= .51 * buoc and abs(a - b) <= (.1 if m.group(1) else .05) * max(abs(a), abs(b))


_SO_SANH = re.compile(r'\\(?:leq?|geq?)(?![A-Za-z])|[<>]')
_HON = re.compile(r'(\d+(?:,\d+)?)\s*([^\s\d.,;$]{1,6})?\$?\s*,?\s*(?:nên |thì |vẫn |lại |đã )?((?:lớn|cao|nhiều|nhanh|dài|nặng|mạnh|nhỏ|bé|thấp|ít|chậm|ngắn|nhẹ|yếu) hơn)\s+([^\d.;$]{6,60}?)\$?(\d+(?:,\d+)?)\s*([^\s\d.,;$]{1,6})?')


def trai_dau(giai: str) -> list:
    """Chỗ so sánh hai con số bị ngược: "$5 > 8$", "0,028 J lớn hơn thế năng 0,036 J"."""
    ra = []
    for m in _SPAN.finditer(giai or ''):
        ct = m.group(1)
        moc = [x for x in _SO_SANH.finditer(ct) if ct.count('{', 0, x.start()) == ct.count('}', 0, x.start())]
        for x in moc:
            trai = [y.end() for y in [*_NOI.finditer(ct), *moc] if y.end() <= x.start()]
            phai = [y.start() for y in [*_NOI.finditer(ct), *moc] if y.start() >= x.end()]
            a, b = tinh_ve(ct[max(trai, default=0):x.start()]), tinh_ve(ct[x.end():min(phai, default=len(ct))])
            if a and b and bool(a[2]) == bool(b[2]):
                p, q = (a[0] * a[1], b[0] * b[1]) if a[1] and b[1] else (a[0], b[0])
                lon = x.group(0)[-1:] == '>' or x.group(0).startswith('\\g')
                if (q - p if lon else p - q) > LECH * max(abs(p), abs(q)):
                    ra.append(f'"{ct.strip()[:80]}": dấu so sánh ngược với hai con số')
    for m in _HON.finditer(re.sub(r'\\(?:mathrm|text)\s*\{([^{}]*)\}|\$', lambda y: y.group(1) or '', giai or '')):
        a, b = (float(x.replace(',', '.')) for x in (m.group(1), m.group(5)))
        if m.group(2) == m.group(6) and (b - a if m.group(3).split()[0] in ('lớn', 'cao', 'nhiều', 'nhanh', 'dài', 'nặng', 'mạnh') else a - b) > LECH * max(abs(a), abs(b)):
            ra.append(f'"{m.group(0)[:80]}": chữ "{m.group(3)}" ngược với hai con số')
    return ra


def ket_qua_cung(mau: str, cho_phep) -> list:
    """Lời giải còn ô trống: chỗ "ω = √(k/m) = 20" gõ cứng kết quả. cho_phep(giá trị, có ghi đơn vị không) → số này được để cứng (hằng số, số không đổi)."""
    ra = []
    for m in _SPAN.finditer(mau or ''):
        for ds in _chuoi(m.group(1)):
            so = [(v, tinh_ve(v)) for v in ds if '{{' not in v]
            don = [(v, t) for v, t in so if t and re.fullmatch(r'\s*[-−]?\s*\d+(?:,\d+)?(?:\s*(?:\.|\\cdot|\\times)\s*10\s*\^\s*\{?\s*-?\d+\s*\}?)?(?:\\[,;: ]|\s)*(?:\^\s*\{?\s*\\circ\s*\}?|°)?(?:\\[,;: ]|\s)*(?:\\(?:mathrm|text|Omega|mu).*)?', v)]
            if len(ds) < 2 or not don or any(t and (v, t) not in don for v, t in so):          # không có vế chữ, hoặc có vế toàn số để lech() soát
                continue
            ra += [v.strip() for v, t in don if not cho_phep(abs(t[0]), t[2])]
    return ra


def lech(giai: str) -> list:
    """Các chỗ hai vế toàn số không bằng nhau trong lời giải."""
    from core.tuong_tu import in_so
    ra = []
    for m in _SPAN.finditer(giai or ''):
        ct = m.group(1)
        sau = re.match(r'\s*([^\s$.,;:()]{1,8})', giai[m.end():])               # "$x = 0,12$ m": đơn vị viết ngoài công thức
        if sau:
            from core.tuong_tu import DON_VI
            if sau.group(1) in DON_VI:
                ct += '\\mathrm{' + sau.group(1) + '}'
        for ds in _chuoi(ct):
            truoc = None
            for v in ds:
                t = tinh_ve(v)
                if t is None:
                    continue
                if truoc and not _bang(truoc[1], t) and not _do_lam_tron(truoc[1][0], t[0], v):
                    ra.append(f'"{truoc[0].strip()[:90]}" tính ra {in_so(truoc[1][0], "t")} nhưng vế sau ghi "{v.strip()[:60]}"')
                truoc = (v, t)
    return ra
