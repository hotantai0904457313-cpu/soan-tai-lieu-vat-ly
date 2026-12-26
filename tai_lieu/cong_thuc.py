# -*- coding: utf-8 -*-
r"""CÔNG THỨC WORD → LaTeX, chỉ bằng quy tắc (không AI, không Pandoc, không cần cài MathType).

    mathtype_latex(blob)  → (dòng, ghi_chú)     blob = nội dung oleObjectN.bin của một công thức MathType / Equation 3.0
    omml_latex(phần_tử)   → (dòng, ghi_chú)     phần tử m:oMath của Equation trong Word

`dòng` là danh sách LaTeX không có dấu $ (công thức gõ nhiều dòng thì mỗi dòng một phần tử). `ghi_chú` khác rỗng nghĩa là
có chỗ KHÔNG CHẮC: bên gọi phải báo ra, không được dùng im lặng. Không đọc được thì ném LoiCongThuc.

C1  MathType: file OLE (CFB) → luồng "Equation Native" → 28 byte đầu → MTEF 5 (MathType) hoặc MTEF 3 (Equation 3.0).
C2  Chữ thẳng sau con số là đơn vị → \mathrm{}; tên hàm → \cos, \sin…; còn lại giữ chữ như thường.
C3  Mũi tên vectơ trên một chữ (kể cả chữ có chỉ số) → \vec{F}_{13}; trên nhiều chữ → \overrightarrow{AB}.
C4  Ngoặc nhọn trái ôm nhiều dòng → cases. Ngoặc thường chỉ dùng \left \right khi ruột cao (phân số, căn chứa phân số).
C5  Chữ Việt gõ bằng bảng mã VNI cũ được đổi về Unicode khi có DẤU HIỆU CHẮC CHẮN (chữ không có trong tiếng Việt như ñ, ø, ë,
    hoặc a / e đứng trước một nguyên âm có dấu). Không dựa vào tên phông: file thật của Thầy ghi Times New Roman.
C6  Mã TeX gõ dở trong MathType ("\circ") là lệnh quen thì hiểu như lệnh; không quen thì ghi chú.

Đối chứng 26/12/2026: xem test_doc_san.py (so với bộ dịch của chính MathType và với Pandoc trên file thật của Thầy).
"""
import re
import struct
import unicodedata

from lxml import etree

M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


class LoiCongThuc(Exception):
    pass


# ── ký tự dùng chung ─────────────────────────────────────────────────────────
HY_LAP = {
    'α': 'alpha', 'β': 'beta', 'γ': 'gamma', 'δ': 'delta', 'ε': 'varepsilon', 'ϵ': 'varepsilon', 'ζ': 'zeta', 'η': 'eta', 'θ': 'theta',
    'ϑ': 'vartheta', 'ι': 'iota', 'κ': 'kappa', 'λ': 'lambda', 'μ': 'mu', 'µ': 'mu', 'ν': 'nu', 'ξ': 'xi', 'π': 'pi', 'ρ': 'rho',
    'σ': 'sigma', 'ς': 'varsigma', 'τ': 'tau', 'υ': 'upsilon', 'φ': 'varphi', 'ϕ': 'phi', 'χ': 'chi', 'ψ': 'psi', 'ω': 'omega',
    'Γ': 'Gamma', 'Δ': 'Delta', '∆': 'Delta', 'Θ': 'Theta', 'Λ': 'Lambda', 'Ξ': 'Xi', 'Π': 'Pi', 'Σ': 'Sigma', 'Φ': 'Phi', 'Ψ': 'Psi',
    'Ω': 'Omega', '\u2126': 'Omega'}
QUAN_HE = {
    '≤': 'leq', '⩽': 'leq', '≥': 'geq', '⩾': 'geq', '≠': 'neq', '≈': 'approx', '≃': 'simeq', '≅': 'cong', '≡': 'equiv', '∼': 'sim', '≪': 'll', '≫': 'gg',
    '∝': 'propto', '→': 'rightarrow', '←': 'leftarrow', '↔': 'leftrightarrow', '⇒': 'Rightarrow', '⇐': 'Leftarrow',
    '⇔': 'Leftrightarrow', '⟹': 'Rightarrow', '⟶': 'rightarrow', '⟺': 'Leftrightarrow', '↑': 'uparrow', '↓': 'downarrow',
    '⇑': 'Uparrow', '⇓': 'Downarrow', '↗': 'nearrow', '↘': 'searrow', '⇌': 'rightleftharpoons', '∈': 'in', '∉': 'notin', '⊥': 'perp', '∥': 'parallel', '±': 'pm',
    '∓': 'mp', '×': 'times', '÷': 'div', '⋅': 'cdot', '·': 'cdot', '∙': 'cdot', '∴': 'therefore', '∵': 'because', '∪': 'cup', '∩': 'cap', '⊂': 'subset'}
THUONG = {'∞': 'infty', '∂': 'partial', '∇': 'nabla', 'ℏ': 'hbar', 'ℓ': 'ell', '∠': 'angle', '…': 'ldots', '⋯': 'cdots', '∀': 'forall',
          '∃': 'exists', '△': 'Delta'}
CACH = set(' \u00a0\u2009\u2002\u2003\u2004\u2005\u200a\u202f\u205f')
BO = set('\u2061\u200b\u2062\u2063\u2064\ufeff$')
THOAT = {'%': r'\%', '#': r'\#', '&': r'\&', '_': r'\_', '{': r'\{', '}': r'\}', '~': r'\sim ', '^': r'\wedge ', '\\': r'\backslash '}
HAM = ('arccos', 'arcsin', 'arctan', 'cosh', 'sinh', 'tanh', 'cos', 'sin', 'tan', 'cot', 'ln', 'log', 'lg', 'exp', 'lim', 'max', 'min')
HAM_KHAC = {'tg': 'tan', 'cotg': 'cot', 'cotan': 'cot', 'arctg': 'arctan'}
_DV = r'(?:[kmcdnpμMG]?(?:mol|rad|eV|Hz|Pa|Wb|m|g|s|A|V|W|J|N|C|F|H|T|K|l|L)|kg|h|min|u)'
DON_VI = re.compile(r'^%s(?:[./]%s)*$' % (_DV, _DV))
CAO = re.compile(r'\\frac|\\begin|\\sum|\\int')
NGOAC = {'(': '(', ')': ')', '[': '[', ']': ']', '{': r'\{', '}': r'\}', '|': '|', '‖': r'\|', '⟨': r'\langle ', '⟩': r'\rangle ',
         '〈': r'\langle ', '〉': r'\rangle ', '⌊': r'\lfloor ', '⌋': r'\rfloor ', '⌈': r'\lceil ', '⌉': r'\rceil ', '': '.'}


def _ky_tu(ch: str, ghi: list, trong_he=False) -> str:
    """Một ký tự Unicode trong công thức → LaTeX."""
    if ch in BO:
        return ''
    if ch in CACH:
        return ' '
    if ch in HY_LAP:
        return '\\' + HY_LAP[ch] + ' '
    if ch in QUAN_HE:
        return ' \\' + QUAN_HE[ch] + ' '
    if ch in THUONG:
        return '\\' + THUONG[ch] + ' '
    if ch in '°∘':
        return r'^\circ '
    if ch in '−–‐‑—':
        return '-'
    if ch in '′’ʹ':
        return "'"
    if ch in '″”':
        return "''"
    if ch in '∗﹡':
        return '*'
    if ch == '&' and trong_he:
        return '&'
    if ch in THOAT:
        return THOAT[ch]
    if ch in '=<>':
        return f' {ch} '
    if ord(ch) < 32:
        return ''
    if ord(ch) < 128:
        return ch
    if 0x1D400 <= ord(ch) <= 0x1D7FF:
        return _ky_tu(unicodedata.normalize('NFKC', ch), ghi)
    if 0xE000 <= ord(ch) <= 0xF8FF:
        ghi.append('ký tự riêng của phông U+%04X' % ord(ch))
        return ''
    if not ch.isalpha():
        ghi.append('ký tự lạ %s (U+%04X)' % (ch, ord(ch)))
    return ch


def _doi(s: str) -> str:
    """Bọc \\{…\\} quanh mũ / chỉ số; một ký tự thì để trần."""
    s = s.strip()
    if re.match(r'\^\\circ(?![A-Za-z])', s):              # mũ là ký hiệu độ: 30^\circ, không phải 30^{^\circ}
        s = s[1:]
    return s if re.fullmatch(r'[A-Za-z0-9]|\\[A-Za-z]+', s) else '{' + s + '}'


def _noi(manh) -> str:
    """Nối các mảnh; chèn dấu cách khi chữ đứng ngay sau tên lệnh."""
    ra = ''
    for p in manh:
        if p and ra and re.search(r'\\[A-Za-z]+$', ra) and re.match(r'[A-Za-z0-9]', p):
            ra += ' '
        ra += p
    return ra


def _vec(ruot: str) -> str:                                 # C3
    ruot = ruot.strip()
    if re.fullmatch(r'[A-Za-z]|\\[A-Za-z]+', ruot):
        return r'\vec{%s}' % ruot
    m = re.fullmatch(r'([A-Za-z]|\\[A-Za-z]+ ?)_(\{[^{}]*\}|[A-Za-z0-9])', ruot)
    return r'\vec{%s}_%s' % (m.group(1).strip(), m.group(2)) if m else r'\overrightarrow{%s}' % ruot if ruot else ''


def _om(trai: str, ruot: str, phai: str) -> str:            # C4
    ruot = ruot.strip()
    if CAO.search(ruot) or trai == '.' or phai == '.':
        return r'\left%s %s \right%s' % (trai.strip(), ruot, phai.strip())
    return trai + ruot + phai


def _he(dong: list) -> str:
    return r'\begin{cases} %s \end{cases}' % r' \\ '.join(x.strip() for x in dong if x.strip())


def _chu(s: str) -> str:
    """Mảnh gõ ở chế độ chữ (Text)."""
    dau, cuoi = (' ' if s[:1] in CACH and s else ''), (' ' if s[-1:] in CACH and s else '')
    s = ''.join(' ' if c in CACH else c for c in s if c not in BO).strip()
    if not s:
        return dau or cuoi
    if re.fullmatch(r"[0-9.,;:+\-−=()/' ]+", s):
        return dau + s.replace('−', '-') + cuoi
    if any(c in HY_LAP or c in QUAN_HE or c in '°∘' for c in s):
        return dau + ''.join(_ky_tu(c, []) if not c.isalpha() or c in HY_LAP else c for c in s) + cuoi
    return dau + r'\text{%s}' % ''.join(THOAT[c] if c in '%#&_{}' else c for c in s) + cuoi


def _don_vi(s: str) -> str:                                 # C2: \x01…\x02 = cụm chữ thẳng, quyết định khi đã thấy cả công thức
    def doi(m):
        w, truoc = m.group(1), s[:m.start()].rstrip()
        sau_so = bool(re.search(r'(?:[0-9]|\\circ|\\mu|\\pi|\)|\}|[./]\x02?|\x02)$', truoc))
        if w in HAM or w in HAM_KHAC:
            return '\\' + HAM_KHAC.get(w, w) + ' '
        if DON_VI.match(w.replace(r'\mu ', 'μ')) and sau_so:
            return r'\mathrm{%s}' % w
        return w if len(w) <= 3 and w.isascii() else r'\text{%s}' % w
    s = re.sub(r'\x02\x01', '', s)
    return re.sub('\x01([^\x01\x02]*)\x02', doi, s)


def _don(s: str) -> str:
    s = _don_vi(s)
    s = re.sub(r'(?<!\\)(\\mathrm\{[^{}]*\})([./])(?=\\mathrm)', r'\1\2', s)
    s = re.sub(r'\\mathrm\{([^{}]*)\}([./])\\mathrm\{([^{}]*)\}', r'\\mathrm{\1\2\3}', s)
    s = re.sub(r'(?<![A-Za-z\\])arc ?\\(cos|sin|tan)', r'\\arc\1', s)
    s = re.sub(r'[ \t]+', ' ', s).strip()
    s = re.sub(r'(?<![<>=]) = ?> ', r' \\Rightarrow ', s)
    s = re.sub(r' ?\\\\ ?', r' \\\\ ', s)
    s = re.sub(r'(?<!\\)\{ +', '{', s)
    s = re.sub(r' +\}', '}', s)
    s = re.sub(r'\( +', '(', s)
    s = re.sub(r' +([),;.^_])', r'\1', s)
    s = re.sub(r"(\^\{[^{}]*\}|\^[A-Za-z0-9])(?=\^)", r'\1{}', s)        # hai mũ liền nhau: KaTeX báo lỗi nếu không tách
    s = re.sub(r'(?<![A-Za-z0-9)\]}\'])([\^_])(?=\{|[A-Za-z0-9\\])', r'{}\1', s) if re.match(r'^[\^_](?!\\circ)', s) else s
    return re.sub(r' {2,}', ' ', s).strip()


# ══ C1. MathType ═════════════════════════════════════════════════════════════

def _luong_cong_thuc(d: bytes) -> bytes:
    """File OLE (CFB) → luồng "Equation Native"."""
    if d[:8] != b'\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1':
        raise LoiCongThuc('không phải đối tượng công thức')
    co, co_nho = (1 << x for x in struct.unpack_from('<HH', d, 0x1E))
    n_fat, muc_luc, _, nguong, nho_dau, n_nho, _, _ = struct.unpack_from('<8I', d, 0x2C)
    fat = []
    for s in struct.unpack_from('<109I', d, 0x4C)[:n_fat]:
        if s < 0xFFFFFFFC:
            fat += struct.unpack_from('<%dI' % (co // 4), d, (s + 1) * co)

    def day(s):
        ra, da = [], set()
        while s < len(fat) and s not in da:
            da.add(s)
            ra.append(d[(s + 1) * co:(s + 2) * co])
            s = fat[s]
        return b''.join(ra)
    ml, muc = day(muc_luc), {}
    for i in range(0, len(ml) - 127, 128):
        e = ml[i:i + 128]
        n = struct.unpack_from('<H', e, 0x40)[0]
        if e[0x42] and n >= 2:
            muc[e[:n - 2].decode('utf-16-le', 'replace') if e[0x42] != 5 else '/'] = struct.unpack_from('<II', e, 0x74)
    if 'Equation Native' not in muc or '/' not in muc:
        raise LoiCongThuc('đối tượng nhúng không chứa công thức')
    dau, dai = muc['Equation Native']
    if dai >= nguong:
        return day(dau)[:dai]
    kho_nho, b = day(muc['/'][0]), day(nho_dau) if n_nho else b''
    fat_nho = struct.unpack('<%dI' % (len(b) // 4), b)
    ra, da = [], set()
    while dau < len(fat_nho) and dau not in da:
        da.add(dau)
        ra.append(kho_nho[dau * co_nho:(dau + 1) * co_nho])
        dau = fat_nho[dau]
    return b''.join(ra)[:dai]


class _Doc:
    """MTEF → cây bản ghi. Mỗi bản ghi: (loại, dict). Hai phiên bản 5 và 3 dùng chung hình dạng cây."""

    def __init__(self, b: bytes):
        self.b, self.p = b, 0
        self.v = self.u8()
        if self.v == 5:
            self.p += 4
            self.chuoi()                                    # khoá ứng dụng ("DSMT7")
            self.u8()
            self.cay = self.ds5(True)
        elif self.v in (2, 3):
            self.p += 4
            self.cay = self.ds3()
        else:
            raise LoiCongThuc(f'phiên bản MathType lạ ({self.v})')

    def u8(self):
        if self.p >= len(self.b):
            raise LoiCongThuc('dữ liệu công thức bị cụt')
        self.p += 1
        return self.b[self.p - 1]

    def u16(self):
        return self.u8() | self.u8() << 8

    def so(self):
        v = self.u8()
        return self.u16() if v == 255 else v

    def chuoi(self):
        e = self.b.index(b'\0', self.p)
        s, self.p = self.b[self.p:e].decode('latin-1'), e + 1
        return s

    def dich(self):                                         # nudge: dời chỗ khi vẽ, không đổi nội dung
        if self.u8() == 128 and self.u8() == 128:
            self.p += 4

    def _dich(self, co):
        if co:
            x, y = self.b[self.p:self.p + 2]
            self.p += 2 + (4 if x == y == 128 else 0)

    def ds5(self, ngoai=False):
        ra = []
        while True:
            if self.p >= len(self.b) and ngoai:
                return ra
            t = self.u8()
            if t == 0:
                return ra
            x = self.ghi5(t)
            if x:
                ra.append(x)

    def thuoc(self):
        n = self.u8()
        self.p += 3 * n

    def ghi5(self, t):
        if t >= 100:                                        # bản ghi của phiên bản sau: có ghi độ dài để bỏ qua
            n = self.so()
            self.p += n
        elif t == 1:                                        # LINE
            o = self.u8()
            self._dich(o & 8)
            if o & 4:
                self.u16()
            if o & 2:
                self.thuoc()
            return 'dong', {'trong': bool(o & 1), 'c': [] if o & 1 else self.ds5()}
        elif t == 2:                                        # CHAR
            o = self.u8()
            self._dich(o & 8)
            d = {'mat': self.u8() - 128, 'ham': bool(o & 2), 'tex': bool(o & 0x80), 'ma': None if o & 0x20 else self.u16()}
            if o & 4:
                d['c8'] = self.u8()
            if o & 0x10:
                self.u16()
            d['dau'] = [x[1]['e'] for x in self.ds5() if x[0] == 'dau'] if o & 1 else []
            return 'ky', d
        elif t == 3:                                        # TMPL
            self._dich(self.u8() & 8)
            sel, v = self.u8(), self.u8()
            if v & 0x80:
                v = (v & 0x7F) | self.u8() << 8
            self.u8()
            return 'khuon', {'sel': sel, 'v': v, 'c': self.ds5()}
        elif t == 4:                                        # PILE
            o = self.u8()
            self._dich(o & 8)
            self.p += 2
            if o & 2:
                self.thuoc()
            return 'chong', {'c': self.ds5()}
        elif t == 5:                                        # MATRIX
            return self._ma_tran(self.u8() & 8, self.ds5)
        elif t == 6:
            self._dich(self.u8() & 8)
            return 'dau', {'e': self.u8()}
        elif t == 7:
            self.thuoc()
        elif t == 8:
            self.so()
            self.u8()
        elif t == 9:
            v = self.u8()
            self.p += 2 if v == 101 else 3 if v == 100 else 1
        elif t == 15:
            self.so()
        elif t == 16:
            o = self.u8()
            self.p += 8 if o & 1 else 6
            if o & 4:
                self.chuoi()
        elif t in (17, 19):                                 # tên phông, tên bảng mã
            if t == 17:
                self.so()
            self.chuoi()
        elif t == 18:                                       # EQN_PREFS
            self.u8()
            for _ in range(2):
                self._nua_byte(self.u8())
            for _ in range(self.u8()):
                if self.u8():
                    self.u8()
        elif t not in (10, 11, 12, 13, 14):
            raise LoiCongThuc(f'bản ghi MathType lạ ({t})')
        return None

    def _nua_byte(self, n):
        """Mảng n kích thước, mỗi kích thước gồm nhiều nửa byte và kết thúc bằng 0xF."""
        cho = []
        for _ in range(n):
            dem = 0
            while True:
                if not cho:
                    v = self.u8()
                    cho = [v >> 4, v & 15]
                x = cho.pop(0)
                dem += 1
                if x == 15 and dem > 1:
                    break

    def _ma_tran(self, dich, ds):
        self._dich(dich)
        self.p += 3
        h, c = self.u8(), self.u8()
        self.p += (2 * (h + 1) + 7) // 8 + (2 * (c + 1) + 7) // 8
        return 'ma_tran', {'hang': h, 'cot': c, 'c': ds()}

    def ds3(self):
        ra = []
        while self.p < len(self.b):
            x = self.u8()
            t, o = x & 15, x >> 4
            if t == 0:
                break
            d = 'bo'
            if t == 1:
                self._dich(o & 8)
                if o & 4:
                    self.u8()
                if o & 2:
                    self.u8()
                    self.thuoc()
                d = 'dong', {'trong': bool(o & 1), 'c': [] if o & 1 else self.ds3()}
            elif t == 2:
                self._dich(o & 8)
                mat, ma = self.u8() - 128, self.u16()
                d = 'ky', {'mat': mat, 'ham': False, 'tex': False, 'ma': ma, 'dau': [x[1]['e'] for x in self.ds3() if x[0] == 'dau'] if o & 2 else []}
            elif t == 3:
                self._dich(o & 8)
                sel, v, _ = self.u8(), self.u8(), self.u8()
                d = 'khuon', {'sel': sel, 'v': v, 'c': self.ds3()}
            elif t == 4:
                self._dich(o & 8)
                self.p += 2
                if o & 2:
                    self.u8()
                    self.thuoc()
                d = 'chong', {'c': self.ds3()}
            elif t == 5:
                d = self._ma_tran(o & 8, self.ds3)
            elif t == 6:
                self._dich(o & 8)
                d = 'dau', {'e': self.u8()}
            elif t == 7:
                self.thuoc()
            elif t == 8:
                self.p += 2
                self.chuoi()
            elif t == 9:
                v = self.u8()
                self.p += 2 if v == 101 else 3 if v == 100 else 1
            elif t > 14:
                raise LoiCongThuc(f'bản ghi Equation 3.0 lạ ({t})')
            if d != 'bo':
                ra.append(d)
        return ra


_NGOAC5 = {0: ('⟨', '⟩'), 1: '()', 2: '{}', 3: '[]', 4: '||', 5: ('‖', '‖'), 6: ('⌊', '⌋'), 7: ('⌈', '⌉')}
_LON5 = {15: 'int', 16: 'sum', 17: 'prod', 18: 'coprod', 19: 'bigcup', 20: 'bigcap'}
_DAU5 = {2: 'dot', 3: 'ddot', 8: 'tilde', 9: 'hat', 11: 'VEC', 17: 'overline'}
_VNI_NGUYEN = {'ù': 1, 'ø': 2, 'û': 3, 'õ': 4, 'ï': 5}
_VNI_MU = {'â': 0, 'á': 1, 'à': 2, 'å': 3, 'ã': 4, 'ä': 5}
_VNI_TRANG = {'ê': 0, 'é': 1, 'è': 2, 'ú': 3, 'ü': 4, 'ë': 5}
_THANH = ['', '\u0301', '\u0300', '\u0309', '\u0303', '\u0323']


_LA_VNI = re.compile('[ñÑöÖïÏøØåÅäÄëËüÜûÛîæ]|[aeAE][âáàãêéèúùõóò]')
_LENH_TEX = re.compile(r'\\(circ|alpha|beta|gamma|Delta|delta|omega|Omega|varphi|phi|lambda|mu|pi|rho|theta|times|cdot|approx|le|leq|ge|geq|ne|neq|pm|Rightarrow|rightarrow|infty|quad|,|;|%)(?![A-Za-z])|\\circ(?=[A-Z](?![A-Za-z]))')


def _vni(s: str) -> str:                                    # C5
    if not _LA_VNI.search(s):
        return s
    s = s.replace('ñ', 'đ').replace('Ñ', 'Đ')
    for a, b in (('æ', 'ỉ'), ('ó', 'ĩ'), ('ò', 'ị'), ('î', 'ỵ')):
        s = s.replace(a, b)
    ra = ''
    for c in s:
        k = c.lower()
        t = ra[-1:]
        if t.lower() in 'aeo' and t and k in _VNI_MU:
            ra = ra[:-1] + unicodedata.normalize('NFC', t + '\u0302' + _THANH[_VNI_MU[k]])
        elif t.lower() == 'a' and k in _VNI_TRANG:
            ra = ra[:-1] + unicodedata.normalize('NFC', t + '\u0306' + _THANH[_VNI_TRANG[k]])
        elif t and t.lower() in 'aeouyơư' and k in _VNI_NGUYEN:
            ra = ra[:-1] + unicodedata.normalize('NFC', t + _THANH[_VNI_NGUYEN[k]])
        elif k == 'ô':
            ra += 'Ơ' if c == 'Ô' else 'ơ'
        elif k == 'ö':
            ra += 'Ư' if c == 'Ö' else 'ư'
        else:
            ra += c
    return ra


class _MathType:
    def __init__(self, doc: _Doc):
        self.d, self.ghi = doc, []

    def ds(self, recs, trong_he=False) -> str:
        ra, i = [], 0
        while i < len(recs):
            t, d = recs[i]
            if t == 'ky' and (d['mat'] in (1, 12) or d['tex']) and d['ma'] and not d['dau']:
                s, tex = '', False
                while i < len(recs) and recs[i][0] == 'ky' and (recs[i][1]['mat'] in (1, 12) or recs[i][1]['tex']) and recs[i][1]['ma'] and not recs[i][1]['dau']:
                    tex = tex or recs[i][1]['tex']
                    s += chr(recs[i][1]['ma'])
                    i += 1
                if tex and '\\' in s:                       # C6
                    if '\\' in _LENH_TEX.sub('', s):
                        self.ghi.append('mã TeX gõ dở trong công thức: ' + s[:40])
                    s = re.sub(r'(?<!\^)(?<!\^\{)\\circ(?![a-z])', r'^\\circ ', s.replace('^{\\circ}', '\\circ').replace('^\\circ', '\\circ'))
                    ra.append(re.sub(r'(?<![\\A-Za-z])[A-Za-z]+(?:[./][A-Za-z]+)*', '\x01\\g<0>\x02', s))
                    continue
                s = _vni(unicodedata.normalize('NFC', s))
                lon = s.strip(' \u00a0')
                ra.append(('\x01%s\x02' % lon).join((s[:len(s) - len(s.lstrip(' \u00a0'))], s[len(s.rstrip(' \u00a0')):]))
                          if re.fullmatch(r'[A-Za-z]+(?:[./][A-Za-z]+)*', lon) else _chu(s))
                continue
            if t == 'ky' and d['mat'] == 2 and d['ma'] and chr(d['ma']).isalpha() and d['ma'] < 128 and not d['dau']:
                s = ''                                      # chữ thẳng (Function): tên hàm hoặc đơn vị
                while i < len(recs) and recs[i][0] == 'ky' and recs[i][1]['mat'] == 2 and recs[i][1]['ma'] and recs[i][1]['ma'] < 128 and \
                        chr(recs[i][1]['ma']).isalpha() and not recs[i][1]['dau'] and not (s and recs[i][1]['ham']):
                    s += chr(recs[i][1]['ma'])
                    i += 1
                ra.append('\x01%s\x02' % s)
                continue
            ra.append(self.mot(t, d, trong_he))
            i += 1
        return _noi(ra)

    def mot(self, t, d, trong_he=False) -> str:
        if t == 'ky':
            return self.ky(d)
        if t == 'dong':
            return '' if d['trong'] else self.ds(d['c'], trong_he)
        if t == 'khuon':
            return self.khuon(d) if self.d.v == 5 else self.khuon3(d)
        if t == 'chong':
            return r'\begin{matrix} %s \end{matrix}' % r' \\ '.join(self.cac_dong(d))
        if t == 'ma_tran':
            o = self.cac_dong(d)
            return r'\begin{matrix} %s \end{matrix}' % r' \\ '.join(' & '.join(o[k:k + d['cot']]) for k in range(0, len(o), d['cot'] or 1))
        return ''

    def cac_dong(self, d) -> list:
        return [self.mot(t, x, True).strip() for t, x in d['c'] if t in ('dong', 'chong', 'ma_tran', 'khuon')]

    def ky(self, d) -> str:
        ma = d['ma']
        if ma is None:
            self.ghi.append('ký tự không có mã Unicode')
            return ''
        if 0xEB00 <= ma <= 0xEFFF:                          # khoảng trắng, dấu canh cột của MathType
            return ' ' if 0xEF02 <= ma <= 0xEF0F else ''
        s = _ky_tu(chr(ma), self.ghi)
        for e in d['dau']:
            if e in (5, 6, 18):
                s = s.rstrip() + "'" * {5: 1, 6: 2, 18: 3}[e]
            elif e in _DAU5:
                s = _vec(s) if _DAU5[e] == 'VEC' else r'\%s{%s}' % (_DAU5[e], s.strip())
            else:
                self.ghi.append(f'dấu trên ký tự chưa hiểu ({e})')
        return s

    def _khe(self, d):
        o = [(t, x) for t, x in d['c'] if t in ('dong', 'chong', 'ma_tran')]
        return o, (lambda k: self.mot(*o[k]).strip() if k < len(o) else '')

    def _ngoac(self, trai, phai, o, g) -> str:
        if trai == '{' and phai == '' and o:                # C4
            nhom = o[0]
            if nhom[0] == 'dong' and len([x for x in nhom[1]['c'] if x[0] != 'ky' or x[1]['ma'] not in (32, 0xEF02)]) == 1:
                trong = next(x for x in nhom[1]['c'] if x[0] != 'ky' or x[1]['ma'] not in (32, 0xEF02))
                nhom = trong if trong[0] in ('chong', 'ma_tran') else nhom
            if nhom[0] == 'chong' or (nhom[0] == 'ma_tran' and nhom[1]['cot'] == 1):
                return _he(self.cac_dong(nhom[1]))
        return _om(NGOAC[trai], g(0), NGOAC[phai])

    def khuon(self, d) -> str:
        sel, v = d['sel'], d['v']
        o, g = self._khe(d)
        if sel in _NGOAC5:
            a, b = _NGOAC5[sel]
            return self._ngoac(a if v & 1 else '', b if v & 2 else '', o, g)
        if sel == 10:
            return r'\sqrt[%s]{%s}' % (g(1), g(0)) if v & 1 and g(1) else r'\sqrt{%s}' % g(0)
        if sel == 11:
            return '%s/%s' % (g(0), g(1)) if v & 2 else r'\frac{%s}{%s}' % (g(0), g(1))
        if sel in (12, 13):
            return r'\%s{%s}' % ('underline' if sel == 12 else 'overline', g(0))
        if sel in (27, 28, 29):
            s = '{}' if v & 1 else ''
            if sel != 28 and g(0):
                s += '_' + _doi(g(0))
            if sel != 27 and g(1):
                s += g(1) if not g(1).strip("'") else '^' + _doi(g(1))
            return s
        if sel == 31:
            if v & 3 == 2 and not v & 4:
                return _vec(g(0))
            self.ghi.append('mũi tên trên chữ kiểu lạ')
            return r'\overrightarrow{%s}' % g(0)
        if sel in (32, 33, 34):
            return r'\%s{%s}' % ({32: 'widetilde', 33: 'widehat', 34: 'widehat'}[sel], g(0))
        if sel == 24:
            return (r'\overbrace{%s}^{%s}' if v & 1 else r'\underbrace{%s}_{%s}') % (g(0), g(1))
        if sel == 37:                                       # khung viền chỉ là trình bày
            return g(0)
        if sel in _LON5:
            return self._lon('\\' + _LON5[sel], g(1), g(2), g(0))
        if sel in (21, 22):
            return self._lon(g(3), g(1), g(2), g(0))
        if sel == 23:
            return self._lon(g(0), g(1), g(2), '')
        self.ghi.append(f'khuôn công thức chưa hỗ trợ ({sel})')
        return ' '.join(g(k) for k in range(len(o)))

    @staticmethod
    def _lon(dau, duoi, tren, ruot) -> str:
        return dau.strip() + ('_' + _doi(duoi) if duoi else '') + ('^' + _doi(tren) if tren else '') + ' ' + ruot

    def khuon3(self, d) -> str:                             # Equation 3.0: bảng khuôn khác hẳn MathType
        sel, v = d['sel'], d['v']
        o, g = self._khe(d)
        if sel <= 5:
            a, b = _NGOAC5[sel]
            return self._ngoac(a if v in (0, 1) else '', b if v in (0, 2) else '', o, g)
        if sel == 13:
            return r'\sqrt[%s]{%s}' % (g(1), g(0)) if v == 1 and g(1) else r'\sqrt{%s}' % g(0)
        if sel == 14:
            return r'\frac{%s}{%s}' % (g(0), g(1))
        if sel == 15:
            return ('_' + _doi(g(0)) if g(0) else '') + ('^' + _doi(g(1)) if g(1) else '')
        if sel in (16, 17):
            return r'\%s{%s}' % ('underline' if sel == 16 else 'overline', g(0))
        self.ghi.append(f'khuôn Equation 3.0 chưa hỗ trợ ({sel})')
        return ' '.join(g(k) for k in range(len(o)))


def mathtype_latex(blob: bytes) -> tuple:
    try:
        s = _luong_cong_thuc(blob)
        if len(s) < 28:
            raise LoiCongThuc('luồng công thức rỗng')
        dau, _, _, dai = struct.unpack_from('<HIHI', s, 0)
        m = _MathType(_Doc(s[dau:dau + dai] if dai else s[dau:]))
        than = [x for x in m.d.cay if x[0] != 'dau']
        if len(than) == 1 and than[0][0] == 'chong':        # công thức gõ nhiều dòng
            dong = [m.mot(t, x) for t, x in than[0][1]['c'] if t == 'dong']
        else:
            dong = [m.ds(than)]
        return [x for x in map(_don, dong) if x], m.ghi
    except (struct.error, IndexError, ValueError, RecursionError) as e:
        raise LoiCongThuc(f'không đọc được dữ liệu công thức ({e.__class__.__name__})')


# ══ Equation của Word (OMML) ═════════════════════════════════════════════════

_SYMBOL = {0xF02D: '-', 0xF02B: '+', 0xF03D: '=', 0xF0B4: '×', 0xF0B1: '±', 0xF0B0: '°', 0xF0D7: '⋅', 0xF061: 'α', 0xF062: 'β',
           0xF067: 'γ', 0xF064: 'δ', 0xF065: 'ε', 0xF071: 'θ', 0xF06C: 'λ', 0xF06D: 'μ', 0xF070: 'π', 0xF072: 'ρ', 0xF073: 'σ',
           0xF074: 'τ', 0xF06A: 'φ', 0xF066: 'ϕ', 0xF077: 'ω', 0xF044: 'Δ', 0xF057: 'Ω', 0xF0AE: '→', 0xF0DE: '⇒', 0xF0DB: '⇔',
           0xF0A3: '≤', 0xF0B3: '≥', 0xF0B9: '≠', 0xF0BB: '≈', 0xF0A5: '∞', 0xF05E: '⊥', 0xF0AD: '↑', 0xF0AF: '↓'}
_DAU_WORD = {'\u20d7': 'VEC', '\u2192': 'VEC', '\u20d1': 'VEC', '\u0305': 'overline', '\u0304': 'overline', '\u00af': 'overline',
             '\u203e': 'overline', '\u0302': 'hat', '^': 'hat', '\u0303': 'tilde', '~': 'tilde', '\u0307': 'dot', '\u0308': 'ddot'}
_LON_WORD = {'∑': 'sum', '∏': 'prod', '∫': 'int', '∬': 'iint', '∮': 'oint', '⋃': 'bigcup', '⋂': 'bigcap'}
_HAM_LIEN = re.compile(r'(?<![A-Za-z])(arccos|arcsin|arctan|cos|sin|tan|cot|ln|log)(?=[\u2061(α-ωϕ\d]|$)')


def _bat(e, ten):
    v = _gt(e, ten)
    return v is not None and v not in ('0', 'off', 'false')


def _gt(e, ten, md=None):
    c = e.find(M + ten) if e is not None else None
    return md if c is None else c.get(M + 'val', '')


class _Omml:
    def __init__(self):
        self.ghi = []

    def con(self, e, trong_he=False) -> str:
        ra = []
        for c in e if e is not None else ():
            if not isinstance(c.tag, str):
                continue
            q = etree.QName(c)
            if '{%s}' % q.namespace == W:
                if q.localname in ('ins', 'hyperlink', 'smartTag', 'sdt', 'sdtContent', 'moveTo'):
                    ra.append(self.con(c, trong_he))
                continue
            if '{%s}' % q.namespace != M or q.localname.endswith('Pr'):
                continue
            f = getattr(self, 'e_' + q.localname, None)
            if f is None:
                self.ghi.append('phần tử Equation chưa hỗ trợ: ' + q.localname)
                f = self.con
            ra.append(self.e_r(c, trong_he) if q.localname == 'r' else f(c))
        return _noi(ra)

    def k(self, c, ten) -> str:
        return self.con(c.find(M + ten)).strip()

    def e_r(self, r, trong_he=False) -> str:
        s = ''
        for c in r:
            if c.tag == M + 't':
                s += c.text or ''
            elif c.tag == W + 'sym':
                ch = _SYMBOL.get(int(c.get(W + 'char', '0'), 16))
                if ch is None:
                    self.ghi.append('ký hiệu của phông %s chưa hiểu' % c.get(W + 'font'))
                s += ch or ''
        pr = r.find(M + 'rPr')
        if _bat(pr, 'nor'):
            return _chu(s)
        loi = s.replace('\u2061', '').strip()
        if loi in HAM or loi in HAM_KHAC:
            return '\\' + HAM_KHAC.get(loi, loi) + ' '
        ra, i = '', 0
        for m in list(_HAM_LIEN.finditer(s)) + [None]:
            manh = s[i:m.start() if m else len(s)]
            if _gt(pr, 'sty') in ('p', 'b'):                # chữ thẳng / đậm thẳng: có thể là đơn vị
                manh = re.sub(r'[A-Za-zμ]*[A-Za-z](?:[./][A-Za-z]+)*', lambda x: '\x01%s\x02' % x.group(0), manh)
            ra += ''.join(c if c in '\x01\x02' else _ky_tu(c, self.ghi, trong_he) for c in manh)
            if m:
                ra, i = ra + '\\' + m.group(1) + ' ', m.end()
        return ra

    def _de(self, c) -> str:
        b = self.con(c.find(M + 'e'))
        if not b.strip(' \x01\x02'):
            return '' if b else '{}'                        # đế là dấu cách: mũ bám vào số đứng trước
        if re.search(r'[\^_]', re.sub(r'\\[A-Za-z]+\{[^{}]*\}', '', b)) and not re.fullmatch(r'\([^()]*\)', b.strip()):
            return '{' + b.strip() + '}'
        return b.rstrip()

    def e_sSub(self, c):
        return self._de(c) + '_' + _doi(self.k(c, 'sub'))

    def e_sSup(self, c):
        mu = self.k(c, 'sup')
        return self._de(c) + (mu if mu and not mu.strip("'") else '^' + _doi(mu))

    def e_sSubSup(self, c):
        return self._de(c) + '_' + _doi(self.k(c, 'sub')) + '^' + _doi(self.k(c, 'sup'))

    def e_sPre(self, c):
        return '{}^' + _doi(self.k(c, 'sup')) + '_' + _doi(self.k(c, 'sub')) + self.con(c.find(M + 'e'))

    def e_f(self, c):
        t, a, b = _gt(c.find(M + 'fPr'), 'type', 'bar'), self.k(c, 'num'), self.k(c, 'den')
        return a + '/' + b if t == 'lin' else r'\begin{matrix} %s \\ %s \end{matrix}' % (a, b) if t == 'noBar' else r'\frac{%s}{%s}' % (a, b)

    def e_rad(self, c):
        bac = '' if _bat(c.find(M + 'radPr'), 'degHide') else self.k(c, 'deg')
        return (r'\sqrt[%s]' % bac if bac else r'\sqrt') + '{%s}' % self.k(c, 'e')

    def _dong(self, c):
        if c.tag == M + 'eqArr':
            return [self.con(e, True).strip().replace('&', '') for e in c.findall(M + 'e')]
        h = [mr.findall(M + 'e') for mr in c.findall(M + 'mr')]
        return [self.con(e[0], True).strip() for e in h] if all(len(e) == 1 for e in h) else None

    def e_d(self, c):
        pr, es = c.find(M + 'dPr'), c.findall(M + 'e')
        a, b, giua = _gt(pr, 'begChr', '('), _gt(pr, 'endChr', ')'), _gt(pr, 'sepChr', '|')
        trong = [k for k in es[0] if isinstance(k.tag, str) and not k.tag.endswith('Pr')] if len(es) == 1 else []
        if a == '{' and b == '' and len(trong) == 1 and trong[0].tag in (M + 'eqArr', M + 'm'):
            dong = self._dong(trong[0])
            if dong is not None:
                return _he(dong)
        for x in (a, b):
            if x not in NGOAC:
                self.ghi.append('dấu ngoặc lạ ' + x)
        return _om(NGOAC.get(a, a), (' %s ' % giua).join(self.con(e).strip() for e in es), NGOAC.get(b, b))

    def e_eqArr(self, c):
        return r'\begin{matrix} %s \end{matrix}' % r' \\ '.join(self._dong(c))

    def e_m(self, c):
        return r'\begin{matrix} %s \end{matrix}' % r' \\ '.join(
            ' & '.join(self.con(e).strip() for e in mr.findall(M + 'e')) for mr in c.findall(M + 'mr'))

    def e_acc(self, c):
        ch, ruot = _gt(c.find(M + 'accPr'), 'chr', '\u0302'), self.k(c, 'e')
        lenh = _DAU_WORD.get(ch)
        if lenh == 'VEC':
            return _vec(_don_vi(ruot))
        if lenh is None:
            self.ghi.append('dấu trên chữ chưa hiểu U+%04X' % ord(ch[:1] or ' '))
            return ruot
        if lenh in ('hat', 'tilde') and len(re.sub(r'\\[A-Za-z]+', 'x', ruot)) > 1:
            lenh = 'wide' + lenh
        return r'\%s{%s}' % (lenh, ruot)

    def e_bar(self, c):
        return (r'\overline{%s}' if _gt(c.find(M + 'barPr'), 'pos', 'bot') == 'top' else r'\underline{%s}') % self.k(c, 'e')

    def e_groupChr(self, c):
        ch, ruot = _gt(c.find(M + 'groupChrPr'), 'chr', '\u23df'), self.k(c, 'e')
        if ch in ('→', '\u20d7'):
            return _vec(ruot)
        if ch in ('\u23de', '\u23df'):
            return (r'\overbrace{%s}' if ch == '\u23de' else r'\underbrace{%s}') % ruot
        self.ghi.append('dấu ôm chữ chưa hiểu ' + ch)
        return ruot

    def e_nary(self, c):
        pr = c.find(M + 'naryPr')
        ch = _gt(pr, 'chr', '∫')
        if ch not in _LON_WORD:
            self.ghi.append('toán tử lớn chưa hiểu ' + ch)
        return _MathType._lon('\\' + _LON_WORD.get(ch, 'int'), '' if _bat(pr, 'subHide') else self.k(c, 'sub'),
                              '' if _bat(pr, 'supHide') else self.k(c, 'sup'), self.con(c.find(M + 'e')))

    def e_func(self, c):
        return _noi([_don_vi(self.k(c, 'fName')).strip() + ' ', self.con(c.find(M + 'e'))])

    def e_limLow(self, c):
        a, b = self.k(c, 'e'), self.k(c, 'lim')
        return a + '_' + _doi(b) if re.fullmatch(r'\\(?:lim|max|min)', a) else r'\underset{%s}{%s}' % (b, a)

    def e_limUpp(self, c):
        return r'\overset{%s}{%s}' % (self.k(c, 'lim'), self.k(c, 'e'))

    def e_box(self, c):
        return self.con(c.find(M + 'e'))

    e_borderBox = e_phant = e_box

    def e_oMath(self, c):
        return self.con(c)


def omml_latex(e) -> tuple:
    """e = m:oMath hoặc m:oMathPara."""
    o = _Omml()
    ds = e.findall(M + 'oMath') if e.tag == M + 'oMathPara' else [e]
    return [x for x in (_don(o.con(m)) for m in ds) if x], o.ghi
