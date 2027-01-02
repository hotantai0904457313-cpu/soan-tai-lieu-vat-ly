# -*- coding: utf-8 -*-
"""Đáp số của câu TRẢ LỜI NGẮN. Azota chỉ nhận số nguyên hoặc số thập phân (Thầy chốt 01/01/2027), nên:

D1  Lời giải AI ghi "Đáp số: 62,8 cm/s" → lấy đúng con số ấy. "20π", "1/3", "2√2", "2,5.10^{-3}" → mã tính ra số thập phân,
    không bao giờ lấy phần đầu ("20", "1", "2") làm đáp án.
D2  Làm tròn theo đề ("làm tròn đến hàng phần mười"), chữ số 5 thì tăng lên, kể cả số AI đã ghi mà còn thừa chữ số; đề không
    nói thì giữ nhiều chữ số nhất mà vẫn vừa 4 ô của phiếu.
D3  Đề hỏi "x trong x.10^5" mà lời giải ra 1,33.10^5, 13,3.10^4 hay 133000 → đáp án là 1,33. Đề không hỏi thế → 133000.
D4  Đáp số không phải MỘT con số (biểu thức có biến, nhiều đại lượng, câu chữ, số quá lớn hay quá nhỏ) → để trống, báo Thầy nhập.
D5  Chỉ áp dụng cho câu trong PHẦN TRẢ LỜI NGẮN: đề đưa lên Azota Thầy đã chia sẵn bốn dạng, phần nào ra phần nấy, mã không
    chuyển câu sang phần khác. Tự luận, ví dụ vẫn ghi √2, π như thường.

Thuần, không gọi AI. Dùng ở: ai_solver (chốt lời giải vừa giải xong), azota_export, kho_clip, tai_lieu, ma_de.
"""
import math
import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from core.chu_viet import nfc

SO_O = 4                     # phiếu trả lời ngắn có 4 ô, tính cả dấu trừ và dấu phẩy
DAI_NHAT = 7                 # dài hơn thế này thì không ai điền dạng thập phân (3.10^8, 1,6.10^-19)
_MU_CHU = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺', '0123456789-+')
_MU = '⁰¹²³⁴⁵⁶⁷⁸⁹'

# ── yêu cầu làm tròn ghi trong đề ───────────────────────────────────
_CHU_SO = {'một': 1, 'hai': 2, 'ba': 3, 'bốn': 4, 'nhất': 1}
_HANG = {'đơn vị': '.0', 'phần mười': '.1', 'phần chục': '.1', 'phần trăm': '.2', 'phần nghìn': '.3', 'phần ngàn': '.3'}
# "số nguyên tử", "lấy đơn vị cm/s", "là số nguyên hoặc số thập phân" không phải yêu cầu làm tròn
_LAM_TRON = re.compile(r'(?:làm tròn|lấy|viết|ghi|tính)(?:(?![.?!;]\s)[^\n]){0,70}?(?:(?:đến|tới|ở|lấy)\s+(?:chữ số\s+)?(?:hàng\s+(đơn vị)(?!\w)|(đơn vị)(?=\s*(?:[.,;)\n]|$))|(?:hàng\s+)?(phần (?:mười|chục|trăm|nghìn|ngàn))(?!\w))'
                       r'|(số nguyên)(?!\s*(?:tử|tố|hoặc|hay|,|/|và))(?!\w)|(?:chữ số\s+)?thập phân\s+thứ\s+(nhất|hai|ba|[1-4])(?!\w)|(?:đến|tới)\s+(0,0{0,3}1)(?!\d)'
                       r'|(\d|một|hai|ba|bốn)\s+(?:chữ\s+)?số\s+(có nghĩa|sau dấu phẩy|(?:ở\s+)?(?:phần\s+)?thập phân))', re.I)


def lam_tron(chu) -> str:
    """Yêu cầu làm tròn ghi trong đề → dạng số ('.1', '~3'); '' nếu đề không nói. Nhiều chỗ thì lấy chỗ cuối."""
    ds = list(_LAM_TRON.finditer(re.sub(r'\$\s*(0?,?\d+)\s*\$', r'\1', nfc(chu))))
    if not ds:
        return ''
    dv1, dv2, hang, nguyen, thu_, buoc, n, loai = ds[-1].groups()
    if dv1 or dv2 or nguyen:
        return '.0'
    if hang:
        return _HANG[re.sub(r'\s+', ' ', hang.lower())]
    if thu_:
        return f'.{_CHU_SO.get(thu_.lower()) or int(thu_)}'
    if buoc:
        return f'.{len(buoc) - 2}'
    n = _CHU_SO.get(n.lower()) or int(n)
    return f'~{n}' if loai.lower() == 'có nghĩa' else f'.{n}'


# ── viết số ─────────────────────────────────────────────────────────
def norm_num(s: str) -> str:
    """'1.9' → '1,9' · '1.200' → '1200' (dấu chấm ngăn nghìn) · '−12' → '-12'."""
    s = (s or '').replace('−', '-').replace(' ', '')
    if '.' in s and ',' in s:
        return s.replace('.', '')
    if '.' in s:
        head, *tail = s.lstrip('-').split('.')
        if tail and head not in ('', '0') and all(len(t) == 3 for t in tail):
            return s.replace('.', '')
        return s.replace('.', ',')
    return s


def gia_tri(s: str):
    """'62,8' → 62.8; không phải số → None."""
    return float(s.replace(',', '.')) if re.fullmatch(r'-?\d+(?:,\d+)?', s or '') else None


def _tron(x: float, le: int) -> Decimal:
    """Làm tròn kiểu phổ thông: chữ số 5 thì tăng lên (0,125 → 0,13; Python mặc định ra 0,12)."""
    return Decimal(f'{x:.12g}').quantize(Decimal(1).scaleb(-le), ROUND_HALF_UP)


def _viet(x: float, le: int) -> str:
    s = f'{_tron(x, le):f}'
    s = s.rstrip('0').rstrip('.') if '.' in s else s
    return ('0' if s in ('-0', '') else s).replace('.', ',')


def _so_le(x: float, dang: str) -> int:
    """Số chữ số sau dấu phẩy mà yêu cầu làm tròn đòi (âm: làm tròn hàng chục trở lên)."""
    return int(dang[1:]) if dang[0] == '.' else int(dang[1:]) - 1 - math.floor(math.log10(abs(x)))


def viet_so(x: float, de: str = '') -> str:
    """Giá trị tính ra → số nguyên / thập phân (D2). '' khi không viết được cho ra hồn (D4)."""
    if not math.isfinite(x) or abs(x) > 1e15:
        return ''
    if abs(x) < 1e-300:
        return '0'
    dang, cap = lam_tron(de), math.floor(math.log10(abs(x)))
    if dang and cap > -8:
        s = _viet(x, _so_le(x, dang))
        if gia_tri(s):                                  # "đến hàng phần mười" mà ra 0,003: làm tròn thành 0 thì bỏ yêu cầu ấy
            return s if len(s) <= DAI_NHAT else ''
    if cap < -8:
        return ''
    dung = _viet(x, 12)
    if len(dung) <= SO_O:
        return dung
    for le in (2, 1, 0):
        s = _viet(x, le)
        if len(s) <= SO_O and abs(gia_tri(s) - x) <= .02 * abs(x) + 1e-12:
            return s
    if len(dung) <= DAI_NHAT and len(re.sub(r'^-?0,0*|\D', '', dung).rstrip('0')) <= 5:
        return dung                                     # 12500, 0,0025: viết đúng nguyên số, dài hơn 4 ô thì nơi gọi báo
    s = _viet(x, max(0, 2 - cap))
    return s if len(s) <= DAI_NHAT else ''


def tron_lai(so: str, de: str, dung: float = None) -> str:
    """Số lời giải đã ghi còn nhiều chữ số hơn đề yêu cầu → làm tròn theo đề ("62,8", đề bảo hàng đơn vị → "63"). dung: giá trị
    chưa làm tròn đứng trước nó ("20π ≈ 62,8"), có thì tính lại từ đó."""
    x, dang = gia_tri(so), lam_tron(de)
    if not x or not dang:
        return so
    le = _so_le(x, dang)
    if len(so.partition(',')[2]) <= max(0, le) and (le >= 0 or x == float(_tron(x, le))):
        return so
    moi = _viet(x if dung is None else dung, le)
    return moi if gia_tri(moi) else so


# ── đọc biểu thức số viết bằng LaTeX hoặc kí hiệu ─────────────────────
class _KhongPhaiSo(Exception):
    pass


_RAC = re.compile(r'(?:[\s$~]|\*\*|\\[,;:! ]|\\(?:left|right|displaystyle|q?quad)(?![A-Za-z]))*')
_KHOA_HOC = r'\s*(?:\^(?!\s*\{?\s*(?:\\circ|[°∘]))|[' + _MU + r'⁻])'
_NGAN = r'(?:[ ~\u00a0\u202f]|\\[,; ])'
_SO = re.compile(r'\d{1,3}(?:' + _NGAN + r'\d{3})+(?!\d)(?:(?:[.,]|\{[.,]\})\d+)?|\d+(?:(?:[.,]|\{[.,]\})(?!10' + _KHOA_HOC + r')\d+)*')
_DO = re.compile(r'\s*(?:\^\s*\{?\s*(?:\\circ|\\degree|[oO°∘](?![A-Za-z]))\s*\}?|\\degree(?![A-Za-z])|[°º˚])')
_PHUT = re.compile(r"[\s$]*(\d{1,2})\s*(?:'|′|\^\s*\{?\s*\\prime\s*\}?)(?!')(?:\s*(\d{1,2})\s*(?:''|″|\"))?")
_NHAN = re.compile(r'\\(?:cdot|times)(?![A-Za-z])|[·×∙⋅]|\*(?!\*)|\.(?=\s*10\s*[\^' + _MU + r'⁻]|\s*\\(?:pi|sqrt|[dt]?frac)|[√π(\d])|[xX](?=\s*10' + _KHOA_HOC + ')')


class _Doc:
    """Đọc đệ quy một biểu thức số từ vị trí i. Dừng ở chỗ đầu tiên không còn là số (đơn vị, chữ, dấu câu)."""

    def __init__(self, s: str, i: int = 0):
        self.s, self.i, self.phep, self.vo_ti, self.do_, self.kh = s, i, 0, False, False, None

    def bo(self):
        self.i = _RAC.match(self.s, self.i).end()

    def co(self, mau):
        """Khớp mẫu ở vị trí hiện tại (bỏ khoảng trắng trước) → đối tượng khớp, có dời vị trí."""
        cu = self.i
        self.bo()
        m = re.compile(mau).match(self.s, self.i)
        self.i = m.end() if m else cu
        return m

    def tong(self, trong=False) -> float:
        am = self.co(r'[-−–]')
        x = self.tich()
        x = -x if am else x
        if am and self.kh:                              # -5.10^{-9}: hệ số là -5
            self.kh = ('-' + self.kh[0], self.kh[1])
        while True:
            cu, luu = self.i, (self.phep, self.vo_ti, self.dau_so, self.het_so, self.kh)
            m = self.co(r'\+|[-−–]')
            if not m:
                return x
            try:
                y = self.tich()
            except _KhongPhaiSo:
                self.i, (self.phep, self.vo_ti, self.dau_so, self.het_so, self.kh) = cu, luu
                return x
            if not (trong or self.vo_ti):             # "15 - 20 cm" là khoảng, "3 + 2" là phép tính dở: không phải đáp số
                raise _KhongPhaiSo
            x, self.phep = x + (y if m.group() == '+' else -y), self.phep + 1

    def tich(self) -> float:
        x, dau = self.thua(), True
        so_dau = gon_so(self.s[self.dau_so:self.het_so])
        while True:
            cu, luu = self.i, (self.phep, self.vo_ti, self.dau_so, self.het_so, self.kh)
            chia, nhan = self.co(r'/|:(?=\s*\$?\s*\d)|÷'), None
            if chia and chia.group() == ':':
                raise _KhongPhaiSo                      # tỉ số 1 : 2
            if not chia:
                nhan = self.co(_NHAN.pattern)
            if not chia and not nhan:                   # viết liền: 20π, 2√2, 2(1 + √3)
                self.bo()
                if not re.match(r'\\pi(?![A-Za-z])|π|√|\\sqrt|\\[dt]?frac', self.s[self.i:]) and not (self.s[self.i:self.i + 1] == '(' and self.i == cu):
                    self.i = cu
                    return x
                if re.match(r'\\[dt]?frac', self.s[self.i:]):
                    raise _KhongPhaiSo                  # hỗn số 1½ hay tích 1 × 1/2: không rõ
            try:
                a = self.i
                y = self.thua(sau_nhan=bool(nhan))
            except _KhongPhaiSo:
                self.i, (self.phep, self.vo_ti, self.dau_so, self.het_so, self.kh) = cu, luu
                return x
            if chia and not y:
                raise _KhongPhaiSo
            kh = _KH.match(re.sub(r'[\s$~{}()]', '', self.s[a:self.i])) if nhan and dau and so_dau and not luu[0] else None
            self.kh = (so_dau, int(re.sub('[−–]', '-', (kh.group(1) or kh.group(2)).translate(_MU_CHU)))) if kh else None
            x, self.phep, dau = x / y if chia else x * y, self.phep + 1, False

    def thua(self, sau_nhan=False) -> float:
        x, la10 = self.goc(), self.het_so and self.s[self.dau_so:self.het_so] == '10'
        m = None if sau_nhan and la10 else _DO.match(self.s, self.i) or (None if la10 else re.compile(r'\s*\^\s*(?:0(?!\d)|\{\s*0\s*\})').match(self.s, self.i))
        if m:                                           # độ: 36,87^\circ, 36,87^0, 36°52'
            self.i, self.do_ = m.end(), True
            p = _PHUT.match(self.s, self.i)
            if p:
                self.i, self.phep = p.end(), self.phep + 1
                x += int(p.group(1)) / 60 + int(p.group(2) or 0) / 3600
            return x
        m = re.compile(r'[' + _MU + r'⁻]+').match(self.s, self.i)
        if m:
            self.i, n = m.end(), m.group().translate(_MU_CHU)
        elif self.co(r'\^'):
            m = self.co(r'\{\s*\(?\s*([-−–+]?\s*\d+)\s*\)?\s*\}|\(\s*[-−–]?\s*\d+\s*\)|([-−–]?\d+)')      # 10^{-19}, 10^(-3), 10^23
            if not m:
                raise _KhongPhaiSo
            n = re.sub(r'[\s{}()]', '', m.group()).replace('−', '-').replace('–', '-')
        else:
            return x
        if not re.fullmatch(r'[-+]?\d{1,2}', n) or not x and int(n) <= 0:
            raise _KhongPhaiSo
        self.phep += 1
        if la10 and not sau_nhan:
            self.kh = ('1', int(n))
        try:
            return x ** int(n)
        except OverflowError:
            raise _KhongPhaiSo from None

    dau_so = het_so = 0

    def goc(self) -> float:
        self.bo()
        s, i = self.s, self.i
        self.dau_so = self.het_so = 0
        m = _SO.match(s, i)
        if m:
            self.dau_so, self.het_so = i, m.end()
            self.i = m.end()
            return float(norm_num(gon_so(m.group())).replace(',', '.'))
        if self.co(r'\\pi(?![A-Za-z])|π'):
            self.phep, self.vo_ti = self.phep + 1, True
            return math.pi
        m = self.co(r'√|\\sqrt(?![A-Za-z])')
        if m:
            bac = self.co(r'\[\s*(\d)\s*\]')
            self.vo_ti = True
            x = self.nhom()
            self.phep, self.dau_so, self.het_so = self.phep + 1, 0, 0
            if x < 0:
                raise _KhongPhaiSo
            return x ** (1 / int(bac.group(1))) if bac and int(bac.group(1)) else math.sqrt(x)
        if self.co(r'\\[dtc]?frac(?![A-Za-z])'):
            a, b = self.nhom(), self.nhom()
            self.phep, self.dau_so, self.het_so = self.phep + 1, 0, 0
            if not b:
                raise _KhongPhaiSo
            return a / b
        if s[i:i + 1] in ('(', '{'):
            cu = self.phep
            x = self.nhom()
            if self.phep != cu:
                self.dau_so = self.het_so = 0
            return x
        raise _KhongPhaiSo

    def nhom(self) -> float:
        """{…}, (…) hoặc một chữ số trần (\\frac12, \\sqrt2, √2)."""
        m = self.co(r'[{(]')
        if m:
            x = self.tong(True)
            if not self.co(r'\}' if m.group() == '{' else r'\)'):
                raise _KhongPhaiSo
            return x
        if self.s[self.i - 1:self.i] == '√':
            m = self.co(_SO.pattern)
            if m:
                return float(norm_num(gon_so(m.group())).replace(',', '.'))
        m = self.co(r'\d')
        if m:
            return float(m.group())
        if self.co(r'\\pi(?![A-Za-z])|π'):
            self.vo_ti = True
            return math.pi
        raise _KhongPhaiSo


_KH = re.compile(r'10(?:\^([-−–+]?\d{1,2})|([' + _MU + r'⁻]+))$')


def gon_so(s: str) -> str:
    """'12\\,000' → '12000' · '0{,}75' → '0,75'."""
    return re.sub(_NGAN, '', re.sub(r'\{([.,])\}', r'\1', s))


# ── đọc đáp số trong lời giải ─────────────────────────────────────────
_NHAN_DS = re.compile(r'(?<!\w)(?i:đáp\s*số|đáp\s*án|đs)(?!\w)')
_DAU = re.compile(r'(?:[\s:$*}~]|=(?!>)|\\[,;:! ]|(?:là|bằng|khoảng|xấp\s*xỉ|gần\s*bằng|cỡ|≈|\\approx)(?![A-Za-zÀ-ỹ]))*')
# Nhãn thật có dấu ":" hoặc "=" ("Đáp án điền phiếu: 62,8"), chữ "là", hoặc con số đứng ngay sau
_CO_NHAN = re.compile(r'(?:[\s*}]|\([^()\n]*\)|\\[,;:! ])*(?:(?:[A-Za-zÀ-ỹ]+[ \t]+){0,3}[A-Za-zÀ-ỹ]*[\s*]*:|=(?!>)|là(?!\w)|(?=[\s$]*(?:[-−–]?\s*[\dπ√]|\\(?:d?frac|sqrt|pi)|[≈]|\\approx|[A-Za-z]\w{0,3}\s*(?:=|≈|\\approx))))')
# Lời kể đứng sau con số: có ít nhất hai "từ" cách nhau, không phải đơn vị viết rời
_LOI_KE = re.compile(r'\s*[A-Za-zÀ-ỹμΩ°%][\w/.²³⁻^°μΩ·()-]*\s+[A-Za-zÀ-ỹ\\]')
_HET = re.compile(r'=>|⇒|\\Rightarrow|\\Longrightarrow|→|\\to(?![A-Za-z])')
_QUAN_HE = re.compile(r'\\(?:approx|simeq|cong|sim)(?![A-Za-z])|[≈≃=]')
_LOI_KEM = re.compile(r'\s+(?:với|khi|lấy|nếu|tại|trong\s+đó|vì|do|ở)\s', re.I)
_VE_SAU = re.compile(r';|,(?=\s*(?:\$\s*)?(?:\\?[A-Za-zÀ-ỹ]))|\s(?:và|hoặc)\s|\.(?=\s+[A-ZÀ-Ỹ$])', re.I)
_HAM = re.compile(r'\\?(?<![A-Za-z])(?:cos|sin|tan|cot|ln|log)(?![A-Za-zÀ-ỹ])|\\(?:pm|mp)(?![A-Za-z])|[±∓]')
_DO_DANG = re.compile(r'.*?(?:[<>≤≥]|\\(?:ge|le)q?(?![A-Za-z]))|\s*(?:[\^_√π]|\\(?:sqrt|pi|[dt]?frac)(?![A-Za-z]))|.*?(?:\+|(?<!\^)(?<!\{)[-−–]\s*(?:\d|\\?sqrt|√|\\frac|[A-Za-z]\b))', re.S)
_DV = re.compile(r'(?:°[CFK]?|%|độ|rad|[kcmdnpμMGh]?(?:m|g|s|A|V|W|J|N|C|F|H|T|Hz|Pa|K|mol|e?V|Wb|Ω|l|L|B[qi]?|bar|atm|cal|u)|h|km|kWh|min|phút|giờ|giây|ngày|năm|vòng|lần|cmHg|mmHg|MeV/c)(?:\^?-?\d|[²³])?')
_GHEP_DV = re.compile(r'\s*(?:(?:giờ|h|phút|min|ngày|năm|độ|°)\s*|(?:m|km|kg)\s+)\d')


@dataclass
class DapSo:
    chu: str                    # nguyên văn phần sau "Đáp số:"
    kieu: str                   # 'thang' (đã là số nguyên / thập phân) | 'doi' (mã tính ra) | 'khong'
    so: str = ''                # kieu 'thang': con số đúng như lời giải ghi
    gia: float = None
    kh: tuple = None            # a.10^n: ('1,33', 5)
    don_vi: str = ''
    cho: int = 0                # vị trí ngay sau con số trong lời giải
    trong_ct: bool = False      # vị trí ấy nằm trong $…$
    ghi: tuple = ()             # điều Thầy nên biết
    dung: float = None          # "20π ≈ 62,8": giá trị chưa làm tròn đứng trước con số
    bien: str = ''              # "x = 3", "B = 0,03 T": chữ đứng trước dấu =

    def xet(self, de: str = '') -> tuple:
        """(đáp án điền vào phiếu theo yêu cầu của đề, lời nhắc) — '' nếu không ra số."""
        if self.kieu == 'khong':
            return '', ''
        n = so_mu_hoi(de)
        if n is not None:                                   # đề hỏi x trong x.10^n (D3)
            if self.kh and self.kh[1] == n:
                return tron_lai(norm_num(gon_so(self.kh[0])), de), ''
            q, v = self.gia / 10.0 ** n, abs(self.gia)
            vua = lambda t: .1 <= abs(t) < 1000  # noqa: E731
            la_x = self.bien and self.bien == _chu_he_so(de)    # lời giải ghi thẳng "x = 3"
            if vua(q) and (self.kh or not la_x and not vua(v)):
                return viet_so(q, de), f'đề hỏi x trong x.10^{n}'
            if vua(q) and vua(v) and not la_x and self.don_vi:
                return (tron_lai(self.so, de, self.dung) if self.kieu == 'thang' else viet_so(self.gia, de)), f'đề hỏi x trong x.10^{n}, Thầy xem đáp số đã là x chưa'
        if self.kieu == 'thang':
            return tron_lai(self.so, de, self.dung), ''
        return viet_so(self.gia, de), ''

    def cho_de(self, de: str = '') -> str:
        return self.xet(de)[0]


def _tach(s: str, mau) -> list:
    """Vị trí các chỗ khớp mẫu nằm ngoài mọi dấu ngoặc: "(lấy g = 10)" và "x_{t=0}" không tính."""
    sau, ra, i = 0, [], 0
    while i < len(s):
        c = s[i]
        if s.startswith(('\\{', '\\}'), i):
            i += 2
            continue
        if c in '([{':
            sau += 1
        elif c in ')]}':
            sau = max(0, sau - 1)
        elif not sau:
            m = mau.match(s, i)
            if m:
                ra.append(m)
                i = m.end()
                continue
        i += 1
    return ra


def _chu_don_vi(s: str) -> str:
    s = re.sub(r'\\(?:text|mathrm|rm)\s*|[\s${}~*]|\\[,;:! ]', '', s).replace('^\\circ', '°').replace('\\mu', 'μ').replace('\\Omega', 'Ω')
    return re.sub(r'\([^()]*\)$', '', s).strip('.,;:')


def _chu_tran(s: str) -> str:
    return re.sub(r'\\(?:text|mathrm|rm)(?![A-Za-z])|[${}*]|\\[,;:! ]|~', lambda m: ' ' if m.group()[0] in '\\~' and m.group()[1:2] in (',', ';', ':', '!', ' ', '') else '', s)


def _la_don_vi(s: str) -> bool:
    s = _chu_don_vi(s)
    return bool(s) and all(_DV.fullmatch(x) for x in re.split(r'[./·⋅*]', re.sub(r'[()]', '', s)))


def _doan_so(s: str, a: int, b: int):
    """Đoạn s[a:b] mở đầu bằng một con số → (bộ đọc, giá trị, phần còn lại); không phải → None."""
    d = _Doc(s[:b], _DAU.match(s, a, b).end())
    dau = d.i
    try:
        x = d.tong()
    except (_KhongPhaiSo, OverflowError, ZeroDivisionError, ValueError, RecursionError):
        return None
    con = s[d.i:b]
    tran = re.sub(r'\([^()]*\)|\^\s*\{[^{}]*\}|\^\s*[-−]?\d', '', con)
    if _HAM.search(con) or _DO_DANG.match(tran) or _GHEP_DV.match(re.sub(r'\\(?:text|mathrm)\s*|[${}~]', '', con)):
        return None                                       # "5cos(4πt)", "1,5 ± 0,1", "2 giờ 30 phút"
    d.dau = dau
    return d, x, con


def doc_dap_so(giai: str):
    """Đáp số cuối cùng của lời giải → DapSo, hoặc None nếu lời giải không ghi đáp số nào có số."""
    giai = giai or ''
    for m in reversed(list(_NHAN_DS.finditer(giai))):
        n = _CO_NHAN.match(giai, m.end())
        if not n:                                         # "làm tròn đáp án đến 1 chữ số", "đáp án được làm tròn…": câu dặn, không phải nhãn
            continue
        a = _DAU.match(giai, n.end()).end()
        b = giai.find('\n', a)
        b = len(giai) if b < 0 else b
        het = _tach(giai[a:b], _HET)
        b = a + het[0].start() if het else b
        if re.search(r'\d|π|√|\\pi|\\sqrt', giai[a:b]) and not re.match(r'(?:của\s+)?(?:câu|bài|ý)\s+\d', giai[a:b], re.I):
            return _doc_mot(giai, a, b)
    return None


def _doc_mot(giai: str, a: int, b: int) -> DapSo:
    chu = giai[a:b].strip()
    ghi, ve = [], _tach(giai[a:b], _VE_SAU) + _tach(giai[a:b], _LOI_KEM)
    cat = a + min((v.start() for v in ve), default=b - a)
    qh = _tach(giai[a:cat], _QUAN_HE)
    moc = [a] + [a + m.end() for m in qh]
    het = [a + m.start() for m in qh] + [cat]
    ds = [_doan_so(giai, i, j) for i, j in zip(moc, het)]
    # "4 lần đi qua vị trí x = 2 cm", "2 s kể từ lúc t = 0": con số rồi tới lời kể thì đáp số là con số ấy, dấu "=" sau đó là chuyện khác
    k = next((i for i, x in enumerate(ds) if x and _LOI_KE.match(_chu_tran(x[2]))), len(ds) - 1)
    if not ds[k]:                                         # vế cuối không phải số: "5 m/s = v", "x = 5cos(4πt)"
        return DapSo(chu, 'khong')
    d, x, con = ds[k]
    them = giai[het[k]:b]
    sau_phay = re.sub(r'^\s*[;,]', ' ', them)
    if not _LOI_KEM.match(sau_phay) and (re.match(r'\s*;.*\d|\s*(?:và|hoặc)\s*\$?\s*[-−]?\d', them, re.S) or re.match(r'\s*(?:,|và\s|hoặc\s)', them)
                                         and re.search(r'(?:=|≈|\\approx)\s*\$?\s*[-−]?\s*[\d√\\π]', re.sub(r'\([^()]*\)', '', them))):
        return DapSo(chu, 'khong')                        # "1; 3; 4", "p = 900; p_1 = 500", "t = 5 s và v = 10 m/s": nhiều đại lượng
    dv, dung = _chu_don_vi(con), None
    for y in filter(None, ds[:k]):                        # "0,5 m = 50 cm": hai giá trị; "20π ≈ 62,8" thì như nhau
        d2, x2, con2 = y
        gan = abs(x2 - x) <= .03 * max(abs(x), abs(x2))
        if gan and d2.phep and not _chu_tran(con2).strip():
            dung = x2
        elif not gan and _la_don_vi(con2) and _la_don_vi(con):
            ghi.append(f'đáp số ghi hai giá trị ({_chu_don_vi(giai[d2.dau:d2.i])} {_chu_don_vi(con2)} và {_chu_don_vi(giai[d.dau:d.i])} {dv}), đang lấy giá trị sau')
            break
    con_chu = re.sub(r'\((?!\s*(?:hoặc|hay))[^()]*\)|\^\s*\{?\s*[-−]?\d+\s*\}?|_\s*\{?\w+\}?|[A-Za-z]\d', '', con)
    if re.search(r'\d', con_chu) or re.match(r'\s*(?:,|và\s|=|≈|\\approx)', them) and re.search(r'\d', them) and not _LOI_KEM.match(sau_phay):
        ghi.append(f'đáp số còn ghi thêm "{_ngan(con_chu + them)}", đang lấy số đầu')
    trong = giai[:d.i].count('$') % 2 == 1
    bien = re.search(r'(?<![A-Za-z])([A-Za-z])\s*$', _chu_tran(giai[moc[k - 1]:het[k - 1]])) if k else None
    bien = bien.group(1) if bien else ''
    if d.phep:
        return DapSo(chu, 'doi', '', x, d.kh, dv, d.i, trong, tuple(ghi), None, bien)
    so = ('-' if x < 0 else '') + norm_num(gon_so(giai[d.dau_so:d.het_so]))
    return DapSo(chu, 'thang', so, x, None, dv, d.i, trong, tuple(ghi), dung, bien) if gia_tri(so) is not None else DapSo(chu, 'khong')


def _ngan(s: str, n=60) -> str:
    s = re.sub(r'[$*{}]|\\(?:text|mathrm)', '', s)
    s = re.sub(r'\s+', ' ', s).strip(' .;,')
    return s if len(s) <= n else s[:n - 1].rstrip() + '…'


_HOI_MU = re.compile(r'(?:(?<![A-Za-zÀ-ỹ\d\\])[A-Za-z]\s*(?:\\cdot|\\times|[.·×⋅])|(?:\.{2,}|…|_{2,})\s*(?:\\cdot|\\times|[.·×⋅])?'
                     r'|bao\s+nhiêu\s*\(?|đơn\s+vị\s*(?:là|:|của)?\s*\(?|theo\s*|lần\s*\(?)\s*10\s*\^\s*\(?\s*([-−–]?\s*\d{1,2})(?!\d)', re.I)


def _hoi_mu(de: str):
    de = re.sub(r'[${}\s~]|\\[,;:! ]|\\(?:left|right|text|mathrm)', ' ', nfc(de or ''))
    de = re.sub(r'10\s*([' + _MU + r'⁻]+)', lambda m: '10^' + m.group(1).translate(_MU_CHU), de)
    return (list(_HOI_MU.finditer(de)) or [None])[-1]


def so_mu_hoi(de: str):
    """Đề hỏi hệ số của 10^n ("bằng x.10^5 Pa, tìm x", "bao nhiêu 10^5 Pa", "theo đơn vị 10^5 Pa") → n; không → None."""
    m = _hoi_mu(de)
    return int(re.sub(r'\s', '', m.group(1)).replace('−', '-').replace('–', '-')) if m else None


def _chu_he_so(de: str) -> str:
    """Chữ đề dùng cho hệ số ấy: "x.10^5" → 'x'."""
    m = re.match(r'([A-Za-z])\s*(?:\\cdot|\\times|[.·×⋅])', _hoi_mu(de).group()) if _hoi_mu(de) else None
    return m.group(1) if m else ''


def chot(giai: str, de: str = '') -> str:
    """Lời giải câu trả lời ngắn: đáp số còn π, căn, phân số, a.10^n → ghi thêm số thập phân ngay sau
    ("20\\pi" → "20\\pi \\approx 62,8"). Đã là số thì giữ nguyên; chạy lại lần nữa không đổi gì."""
    d = doc_dap_so(giai)
    if not d or d.kieu != 'doi' or so_mu_hoi(de) is not None:            # đề hỏi x trong x.10^n: "1,33.10^5" đã là dạng đề cần
        return giai
    s = d.cho_de(de)
    if not s:
        return giai
    dung = abs(gia_tri(s) - d.gia) <= 1e-9 * abs(d.gia)
    truoc, sau = giai[:d.cho], giai[d.cho:]
    dau = ('=' if dung else '\\approx') if d.trong_ct else ('=' if dung else '≈')
    moi = f'{truoc.rstrip()} {dau} {s}{sau}'
    lai = doc_dap_so(moi)                                 # đọc lại phải ra đúng con số vừa ghi, không thì để nguyên lời giải
    return moi if lai and lai.kieu == 'thang' and lai.so == s else giai
