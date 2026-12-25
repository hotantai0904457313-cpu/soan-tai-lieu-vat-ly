# -*- coding: utf-8 -*-
"""ĐỌC file Word có sẵn → danh sách DÒNG theo đúng thứ tự tài liệu (bước 1 của đường GĐ 4).

    BoDoc(document).doc() → [Dong…]

Mỗi dòng là một `Chuoi`: chữ thường kèm định dạng từng ký tự (đậm, nghiêng, gạch chân, màu nhấn), trong đó
công thức / hình / bảng đã được cất vào kho (kho_word) và chỉ còn MỘT ký tự đại diện. Ở bước này chưa có
quyết định nào về "câu", "phương án" — chỉ đọc cho đúng những gì Word hiện ra:

R1  Số tự động của Word ("Câu %1.", "A.", "I.") không nằm trong chữ → tính theo numbering.xml và ghi vào đầu dòng.
R2  Dấu xuống dòng trong đoạn (Shift+Enter) tách thành các dòng riêng.
R3  Bảng: bảng phương án A–D, bảng Đúng–Sai, bảng 1 ô, bảng dàn trang (chia cột) → trải thành dòng; bảng
    đáp án → tách riêng; bảng số liệu → giữ NGUYÊN BẢNG; bảng trống (ô để học sinh điền) → bỏ, có báo.
R4  Hình nổi được nhớ riêng (dong.troi) vì chỗ neo của nó thường không phải chỗ nó hiện trên giấy.
R5  Khung chữ (text box) chỉ có chữ → trải thành dòng chữ.
R6  Chữ ẩn, chữ đã xoá trong chế độ theo dõi thay đổi, ghi chú lề: không đọc.
"""
import copy
import re
import unicodedata
from dataclasses import dataclass, field

from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from . import kho_word as kw, _app
from .kho_word import BAT, TAT, KHOI_RE, chi_chu, la_khoi

_DEN = {'', 'auto', '000000', '000001', '0D0D0D', '111111', '1A1A1A', '222222', '262626', '333333'}


class Chuoi:
    """Chữ có định dạng: t = chữ (khối là một ký tự đại diện), a = [(cờ 'b' 'i' 'u', màu nhấn)] từng ký tự."""
    __slots__ = ('t', 'a')

    def __init__(self, t='', a=None):
        self.t = t
        self.a = a if a is not None else [('', '')] * len(t)

    def __len__(self):
        return len(self.t)

    def __getitem__(self, s):
        return Chuoi(self.t[s], self.a[s])

    def __add__(self, o):
        return Chuoi(self.t + o.t, self.a + o.a)

    def them(self, t: str, tt=('', '')):
        """Nối chữ; dấu tiếng Việt tổ hợp rời (NFD) được ghép lại kể cả khi nằm ở hai mảnh chữ khác nhau."""
        for c in unicodedata.normalize('NFC', t):
            if self.t and unicodedata.combining(c):
                g = unicodedata.normalize('NFC', self.t[-1] + c)
                if len(g) == 1:
                    self.t = self.t[:-1] + g
                    continue
            self.t += c
            self.a.append(tt)

    def cat_2_dau(self):
        s = self.t
        i, j = 0, len(s)
        while i < j and s[i].isspace():
            i += 1
        while j > i and s[j - 1].isspace():
            j -= 1
        return self[i:j]

    def tach_dong(self) -> list:
        ra, dau = [], 0
        for m in re.finditer('\n', self.t):
            ra.append(self[dau:m.start()])
            dau = m.end()
        ra.append(self[dau:])
        return ra

    def het(self, co: str) -> bool:
        """Mọi chữ nhìn thấy (không kể khối, dấu câu lẻ) đều mang cờ `co`."""
        x = [a[0] for c, a in zip(self.t, self.a) if not c.isspace() and not la_khoi(c)]
        return bool(x) and all(co in y for y in x)

    def mau_chung(self) -> str:
        """Màu nhấn chung của cả dòng ('' nếu đen hoặc lẫn màu)."""
        x = {a[1] for c, a in zip(self.t, self.a) if not c.isspace() and not la_khoi(c)}
        return x.pop() if len(x) == 1 else ''

    def ra(self, bo: str = '') -> str:
        """Chuỗi gửi sang bộ dàn trang: đậm / nghiêng / gạch chân thành dấu bật – tắt. bo: cờ bỏ đi."""
        ra, dang = [], ''
        for c, (co, _m) in zip(self.t, self.a):
            muon = dang if c in ' \t\u00a0' else ''.join(x for x in 'biu' if x in co and x not in bo)
            if muon != dang:
                ra += [TAT[x] for x in dang if x not in muon] + [BAT[x] for x in muon if x not in dang]
                dang = muon
            ra.append(c)
        ra += [TAT[x] for x in dang]
        return ''.join(ra)


@dataclass
class Dong:
    c: Chuoi                                # chữ của dòng (hình nổi đã tách ra)
    i: int                                  # số thứ tự khối trong file nguồn
    troi: str = ''                          # các hình nổi neo ở dòng này
    dau_doan: bool = True                   # dòng đầu của một đoạn Word
    cap: int = 0                            # cấp tiêu đề (Heading 1 → 1), 0 = chữ thường
    giua: bool = False
    o_bang: bool = False                    # lấy ra từ một ô bảng
    loai: str = ''                          # '' | 'pa' | 'y' | 'bang' | 'bang_dap_an'
    ds: object = None                       # True / False — cột Đúng–Sai của bảng đã đánh dấu
    hang: list = field(default_factory=list)    # 'bang_dap_an': các hàng ô chữ

    @property
    def t(self) -> str:
        return self.c.t

    @property
    def chu(self) -> str:
        return re.sub(r'\s+', ' ', chi_chu(self.c.t)).strip()

    @property
    def dam(self) -> bool:
        return self.cap > 0 or self.c.het('b')


# ── số tự động ───────────────────────────────────────────────────────────────

def _la_ma(n: int) -> str:
    ra = ''
    for v, s in ((1000, 'M'), (900, 'CM'), (500, 'D'), (400, 'CD'), (100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'),
                 (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')):
        while n >= v:
            ra, n = ra + s, n - v
    return ra


def _chu_cai(n: int) -> str:
    return chr(64 + (n - 1) % 26 + 1) * ((n - 1) // 26 + 1) if n > 0 else ''


def _viet_so(n: int, kieu: str) -> str:
    return {'upperRoman': _la_ma(n), 'lowerRoman': _la_ma(n).lower(), 'upperLetter': _chu_cai(n),
            'lowerLetter': _chu_cai(n).lower(), 'decimalZero': f'{n:02d}', 'none': ''}.get(kieu, str(n))


class _SoTuDong:
    """R1: bộ đếm danh sách đánh số của Word."""

    def __init__(self, part):
        self.num, self.cap_cua, self.dem, self.da_ep = {}, {}, {}, set()
        try:
            goc = part.numbering_part.element
        except Exception:
            return
        W = qn('w:val')
        for a in goc.findall(qn('w:abstractNum')):
            self.cap_cua[a.get(qn('w:abstractNumId'))] = {
                int(l.get(qn('w:ilvl'))): l for l in a.findall(qn('w:lvl'))}
        for n in goc.findall(qn('w:num')):
            a = n.find(qn('w:abstractNumId'))
            ep, cap = {}, dict(self.cap_cua.get(a.get(W) if a is not None else '', {}))
            for o in n.findall(qn('w:lvlOverride')):
                i = int(o.get(qn('w:ilvl')) or 0)
                s = o.find(qn('w:startOverride'))
                if s is not None:
                    ep[i] = int(s.get(W) or 1)
                l = o.find(qn('w:lvl'))
                if l is not None:
                    cap[i] = l
            self.num[n.get(qn('w:numId'))] = (a.get(W) if a is not None else '', cap, ep)

    @staticmethod
    def _v(lvl, ten, md=''):
        x = lvl.find(qn('w:' + ten)) if lvl is not None else None
        return x.get(qn('w:val')) if x is not None and x.get(qn('w:val')) is not None else md

    def cap_theo_kieu(self, num_id, ma_kieu):
        for i, l in self.num.get(num_id, ('', {}, {}))[1].items():
            if self._v(l, 'pStyle') == ma_kieu:
                return i
        return 0

    def tiep(self, num_id: str, ilvl: int):
        """→ (chữ in ra, w:rPr của số) hoặc None."""
        if num_id not in self.num:
            return None
        a, cap, ep = self.num[num_id]
        lvl = cap.get(ilvl)
        if lvl is None:
            return None
        dem = self.dem.setdefault(a, {})
        if ilvl in ep and (num_id, ilvl) not in self.da_ep:
            self.da_ep.add((num_id, ilvl))
            dem.pop(ilvl, None)
            bd = ep[ilvl]
        else:
            bd = int(self._v(lvl, 'start', '1') or 1)
        dem[ilvl] = dem[ilvl] + 1 if ilvl in dem else bd
        for k in [k for k in dem if k > ilvl]:
            del dem[k]
        kieu = self._v(lvl, 'numFmt', 'decimal')
        mau_chu = self._v(lvl, 'lvlText', '')
        if kieu == 'bullet':
            return '•', None
        if kieu == 'none' and '%' not in mau_chu:
            return mau_chu, lvl.find(qn('w:rPr'))
        phap_ly = lvl.find(qn('w:isLgl')) is not None

        def so(m):
            k = int(m.group(1)) - 1
            l = cap.get(k)
            if k not in dem:
                dem[k] = int(self._v(l, 'start', '1') or 1) if l is not None else 1
            return _viet_so(dem[k], 'decimal' if phap_ly and k != ilvl else self._v(l, 'numFmt', 'decimal'))
        return re.sub(r'%(\d)', so, mau_chu), lvl.find(qn('w:rPr'))


# ── phông chữ cũ không phải Unicode ──────────────────────────────────────────
_PHONG_CU = re.compile(r'^(?:VNI[-\s]|\.Vn|VNtimes|\.VnTime|SVNtimes)', re.I)


class BoDoc:
    def __init__(self, d):
        self.d, self.part = d, d.part
        self.kho = kw.Kho(d.part)
        self.so = _SoTuDong(d.part)
        self.ghi_chu, self.bo = [], []          # bo: [(lí do, chữ)] những dòng bỏ ngay lúc đọc
        self.truong = []                        # chồng các trường (field) đang mở
        self.phong_cu = {}
        self.kieu = {s.get(qn('w:styleId')): s for s in d.styles.element.iter(qn('w:style'))}
        self.kieu_md = next((k for k, s in self.kieu.items()
                             if s.get(qn('w:type')) == 'paragraph' and s.get(qn('w:default')) in ('1', 'true')), None)
        self._nho = {}

    # ── định dạng thừa kế ────────────────────────────────────────────────────
    def _tra_kieu(self, ma, duong: str):
        """Phần tử đầu tiên theo `duong` trong chuỗi kiểu thừa kế (basedOn)."""
        kh = (ma, duong)
        if kh in self._nho:
            return self._nho[kh]
        ra, da = None, set()
        m = ma
        while m and m in self.kieu and m not in da:
            da.add(m)
            ra = self.kieu[m].find(duong)
            if ra is not None:
                break
            b = self.kieu[m].find(qn('w:basedOn'))
            m = b.get(qn('w:val')) if b is not None else None
        self._nho[kh] = ra
        return ra

    def _tt(self, rpr, ma_kieu) -> tuple:
        """Định dạng hiệu lực của một mảnh chữ → (cờ, màu nhấn)."""
        rs = rpr.find(qn('w:rStyle')) if rpr is not None else None
        ma_r = rs.get(qn('w:val')) if rs is not None else None

        def tim(ten):
            x = rpr.find(qn('w:' + ten)) if rpr is not None else None
            if x is None and ma_r:
                x = self._tra_kieu(ma_r, qn('w:rPr') + '/' + qn('w:' + ten))
            if x is None:
                x = self._tra_kieu(ma_kieu, qn('w:rPr') + '/' + qn('w:' + ten))
            return x

        def bat(x):
            return x is not None and (x.get(qn('w:val')) or '1') not in ('0', 'false', 'none')
        co = ('b' if bat(tim('b')) else '') + ('i' if bat(tim('i')) else '') + ('u' if bat(tim('u')) else '')
        m = tim('color')
        mau_chu = (m.get(qn('w:val')) or '').upper() if m is not None else ''
        mau_chu = '' if mau_chu in {x.upper() for x in _DEN} else mau_chu
        h = rpr.find(qn('w:highlight')) if rpr is not None else None
        if h is not None and h.get(qn('w:val')) not in (None, 'none', 'white'):
            mau_chu += '~' + h.get(qn('w:val'))
        s = rpr.find(qn('w:shd')) if rpr is not None else None
        if s is not None and (s.get(qn('w:fill')) or 'auto').upper() not in ('AUTO', 'FFFFFF'):
            mau_chu += '~' + s.get(qn('w:fill'))
        return co, mau_chu

    # ── một mảnh chữ (run) ───────────────────────────────────────────────────
    def _run(self, r, ra: Chuoi, ma_kieu, phu: list):
        rpr = r.find(qn('w:rPr'))
        for f in self.truong:
            f['run'].append(r)
        an = rpr.find(qn('w:vanish')) if rpr is not None else None
        an = an is not None and (an.get(qn('w:val')) or '1') not in ('0', 'false')       # R6
        tt = self._tt(rpr, ma_kieu)
        va = rpr.find(qn('w:vertAlign')) if rpr is not None else None
        va = va is not None and va.get(qn('w:val')) in ('superscript', 'subscript')
        ps = rpr.find(qn('w:position')) if rpr is not None else None
        nang = ps is not None and abs(int(ps.get(qn('w:val')) or 0)) >= 3
        ky_hieu = kw.phong_ky_hieu(rpr)
        rf = rpr.find(qn('w:rFonts')) if rpr is not None else None
        if rf is not None and _PHONG_CU.match(rf.get(qn('w:ascii')) or rf.get(qn('w:hAnsi')) or ''):
            n = len(''.join(t.text or '' for t in r.findall(qn('w:t'))).strip())
            if n:
                k = rf.get(qn('w:ascii')) or rf.get(qn('w:hAnsi'))
                self.phong_cu[k] = self.phong_cu.get(k, 0) + n

        def khoi_chu(c, chu):
            m = OxmlElement('w:r')
            rp = kw.loc_rpr(rpr, {'vertAlign', 'position'})
            if len(rp):
                m.append(rp)
            m.append(copy.deepcopy(c))
            ra.them(self.kho.cat('chu', [m], chu=chu, rong=len(chu) * 0.15), tt)

        for c in r:
            t = c.tag
            if t == qn('w:fldChar'):
                self._moc_truong(c.get(qn('w:fldCharType')), r, ra, tt)
            elif t == qn('w:instrText'):
                if self.truong:
                    f = self.truong[-1]
                    f['lenh'] += c.text or ''
                    f['eq'] = bool(re.match(r'\s*EQ\b', f['lenh'], re.I))
            elif any(f['eq'] or not f['ket_qua'] for f in self.truong):
                continue                                # mã lệnh của trường không phải chữ của tài liệu
            elif an and t != kw.W_OBJECT:
                continue
            elif t == qn('w:t'):
                s = c.text or ''
                if s.strip() and (va or ky_hieu or (nang and len(s.strip()) <= 6)):
                    khoi_chu(c, s)
                elif s:
                    ra.them(s.replace('\n', ' '), tt)
            elif t == qn('w:tab'):
                ra.them('\t', tt)
            elif t in (qn('w:br'), qn('w:cr')):
                ra.them('\n', tt)
            elif t == qn('w:noBreakHyphen'):
                ra.them('-', tt)
            elif t == qn('w:sym'):
                m = c.get(qn('w:char')) or ''
                khoi_chu(c, {'F0AE': '→', 'F0DE': '⇒', 'F0E0': '→', 'F0A3': '≤', 'F0B3': '≥', 'F0B1': '±',
                             'F0B0': '°', 'F0B4': '×', 'F0D7': '⋅', 'F0BB': '≈', 'F0B9': '≠'}.get(m.upper(), '•'))
            elif t in (kw.W_OBJECT, kw.W_DRAWING, kw.W_PICT, kw.MC_ALT):
                self._vat(c, rpr, tt, ra, phu, ma_kieu)

    def _moc_truong(self, kieu, r, ra, tt):
        """Trường (field) của Word: bỏ mã lệnh, giữ kết quả; riêng công thức EQ giữ nguyên cả chuỗi run."""
        if kieu == 'begin':
            self.truong.append({'lenh': '', 'eq': False, 'ket_qua': False, 'run': [r]})
        elif kieu == 'separate' and self.truong:
            self.truong[-1]['ket_qua'] = True
        elif kieu == 'end' and self.truong:
            f = self.truong.pop()
            if f['eq']:
                ds = []
                for x in f['run']:
                    x = copy.deepcopy(x)
                    rp = x.find(qn('w:rPr'))
                    if rp is not None:
                        x.replace(rp, kw.loc_rpr(rp))
                    ds.append(x)
                ra.them(self.kho.cat('cong_thuc', ds, rong=1.0), tt)

    def _vat(self, e, rpr, tt, ra: Chuoi, phu: list, ma_kieu):
        """Công thức OLE, hình, khung chữ nằm trong một run."""
        if e.tag == kw.W_PICT and kw._la_ke_ngang(e):
            return                                       # đường kẻ ngang trang trí
        if e.tag == kw.W_OBJECT:
            ole = e.find('.//' + kw.OLE)
            ct = ole is not None and re.match(r'Equation|MathType', ole.get('ProgID') or '', re.I)
            rong, cao = kw.co_vml(e)
            ra.them(self.kho.cat('cong_thuc' if ct else 'hinh', [e], rong=rong, cao=cao, rpr=kw.loc_rpr(rpr)), tt)
            return
        dong = self._khung_chu(e, ma_kieu)
        if dong is not None:                             # R5
            self.kho.bo_khoi(e, 'khung chữ — đã trải thành dòng chữ', chi_dau=True)
            phu += [(c, 2 if self._bang_ten(e) else 0) for c in dong]
            return
        rong = cao = y = 0.0
        x = e.find('.//' + kw._NS_WP + 'extent')
        neo = e.find('.//' + kw._NS_WP + 'anchor')
        if x is not None:
            rong, cao = int(x.get('cx') or 0) / kw.EMU_CM, int(x.get('cy') or 0) / kw.EMU_CM
        else:
            rong, cao = kw.co_vml(e)
        troi = neo is not None or any('position:absolute' in (v.get('style') or '').replace(' ', '')
                                      for v in e.iter() if isinstance(v.tag, str) and v.tag.startswith(kw._NS_V))
        if neo is not None:
            po = neo.find(kw._NS_WP + 'positionV/' + kw._NS_WP + 'posOffset')
            y = int(po.text) / kw.EMU_CM if po is not None and (po.text or '').lstrip('-').isdigit() else 0.0
        if troi and rong >= 17.5 and cao >= 24:
            self.kho.bo_khoi(e, 'hình nền cả trang')
            return
        if not rong and not cao and not kw._rid_trong(e):
            self.kho.bo_khoi(e, 'hình rỗng')
            return
        ra.them(self.kho.cat('hinh', [e], rong=rong, cao=cao, troi=troi, y=y, rpr=kw.loc_rpr(rpr)), tt)

    def _khung_chu(self, e, ma_kieu):
        """R5: hình chỉ gồm khung chữ → [Chuoi…]; có ảnh / nét vẽ thật → None."""
        goc = e
        if e.tag == kw.MC_ALT:
            goc = e.find(kw.MC_CHOICE)
            goc = goc if goc is not None else e.find(kw.MC_FALLBACK)
            if goc is None:
                return None
        nd = [x for x in goc.iter(qn('w:txbxContent'))
              if not any(a.tag == qn('w:txbxContent') for a in x.iterancestors())]
        if not nd:
            return None
        if any(True for _ in goc.iter(kw._NS_A + 'blip')) or any(True for _ in goc.iter(kw._NS_V + 'imagedata')
                                                                if not self._trong_khung(_)):
            return None
        hinh = [x for x in goc.iter() if isinstance(x.tag, str) and
                (x.tag.endswith('}wsp') or x.tag in (kw._NS_V + 'shape', kw._NS_V + 'rect', kw._NS_V + 'line',
                                                     kw._NS_V + 'oval', kw._NS_V + 'roundrect'))
                and not self._trong_khung(x)]
        co_chu = [x for x in hinh if any(True for _ in x.iter(qn('w:txbxContent')))]
        if len(hinh) > len(co_chu) + 1 and not self._bang_ten(e):
            return None                                  # hình vẽ có ghi chữ (mạch điện, đồ thị) → là hình
        chu = ''.join(t.text or '' for x in nd for t in x.iter(qn('w:t'))).strip()
        if len(co_chu) > 1 and len(chu) < 12:
            return None                                  # vài nhãn lẻ "A", "B" cạnh nét vẽ
        ra = []
        for x in nd:
            for p in x.iter(qn('w:p')):
                ra += self.chuoi_doan(p)[0].tach_dong()
        return [c for c in ra if c.t.strip()]

    @staticmethod
    def _bang_ten(e) -> bool:
        """Dải trang trí thấp có ghi tên mục ("Vận dụng", "DẠNG 3…"): chữ trong đó là tiêu đề."""
        x = e.find('.//' + kw._NS_WP + 'extent')
        if x is None or int(x.get('cy') or 0) > 1.7 * kw.EMU_CM or int(x.get('cx') or 0) < 3 * kw.EMU_CM:
            return False
        goc = e.find(kw.MC_CHOICE) if e.tag == kw.MC_ALT and e.find(kw.MC_CHOICE) is not None else e
        chu = ''.join(t.text or '' for t in goc.iter(qn('w:t'))).strip()
        return len(re.findall(r'[^\W\d_]{2,}', chu)) >= 2

    @staticmethod
    def _trong_khung(x) -> bool:
        return any(a.tag == qn('w:txbxContent') for a in x.iterancestors())

    # ── một đoạn ─────────────────────────────────────────────────────────────
    def chuoi_doan(self, p) -> tuple:
        """→ (Chuoi của đoạn kèm số tự động, [Chuoi các dòng lấy từ khung chữ], thông tin đoạn)."""
        ppr = p.find(qn('w:pPr'))
        ps = ppr.find(qn('w:pStyle')) if ppr is not None else None
        ma = ps.get(qn('w:val')) if ps is not None else self.kieu_md
        ra, phu = Chuoi(), []

        def di(cha):
            for c in cha:
                t = c.tag
                if not isinstance(t, str):
                    continue
                if t == qn('w:r'):
                    self._run(c, ra, ma, phu)
                elif t == kw.O_MATH:
                    ra.them(self.kho.cat('cong_thuc', [c], chu=kw.chu_omml(c), rong=kw.rong_omml(c) / 10))
                elif t == kw.O_MATH_PARA:
                    for m in c.findall(kw.O_MATH):
                        if ra.t and not ra.t.endswith('\n'):
                            ra.them('\n')
                        ra.them(self.kho.cat('cong_thuc', [m], chu=kw.chu_omml(m), rong=kw.rong_omml(m) / 10,
                                             doc_lap=True))
                        ra.them('\n')
                elif t in (qn('w:del'), qn('w:moveFrom'), qn('w:pPr')):
                    continue
                elif t == kw.MC_ALT:
                    self._vat(c, None, ('', ''), ra, phu, ma)
                elif t in (qn('w:hyperlink'), qn('w:ins'), qn('w:smartTag'), qn('w:sdt'), qn('w:sdtContent'),
                           qn('w:customXml'), qn('w:moveTo'), qn('w:fldSimple'), qn('w:dir'), qn('w:bdo')):
                    di(c)
        di(p)
        # R1
        so = None
        num = ppr.find(qn('w:numPr')) if ppr is not None else None
        tu_kieu = num is None
        if tu_kieu:
            num = self._tra_kieu(ma, qn('w:pPr') + '/' + qn('w:numPr'))
        if num is not None:
            nid, cap = num.find(qn('w:numId')), num.find(qn('w:ilvl'))
            if nid is None and not tu_kieu:
                x = self._tra_kieu(ma, qn('w:pPr') + '/' + qn('w:numPr'))
                nid = x.find(qn('w:numId')) if x is not None else None
            nid = nid.get(qn('w:val')) if nid is not None else '0'
            ilvl = int(cap.get(qn('w:val')) or 0) if cap is not None else \
                (self.so.cap_theo_kieu(nid, ma) if tu_kieu else 0)
            if ra.t.strip() or phu or re.search(r'c[âa]u|b[àa]i', self._mau_so(nid, ilvl), re.I):
                so = self.so.tiep(nid, ilvl)
        if so and so[0]:
            rp = so[1]
            if rp is None:
                rp = ppr.find(qn('w:rPr')) if ppr is not None else None
            dau = Chuoi()
            dau.them(so[0].strip() + ' ', self._tt(rp, ma))
            ra = dau + ra
        cap_td = 0
        ten = self.kieu[ma].find(qn('w:name')).get(qn('w:val')) if ma in self.kieu else ''
        m = re.match(r'(?:heading|đầu\s*đề|tiêu\s*đề)\s*(\d)', unicodedata.normalize('NFC', ten or ''), re.I)
        if m:
            cap_td = int(m.group(1))
        elif re.fullmatch(r'title|tên|tiêu đề', (ten or '').strip(), re.I):
            cap_td = 1
        jc = ppr.find(qn('w:jc')) if ppr is not None else None
        jc = jc if jc is not None else self._tra_kieu(ma, qn('w:pPr') + '/' + qn('w:jc'))
        return ra, phu, {'cap': cap_td, 'giua': jc is not None and jc.get(qn('w:val')) == 'center',
                         'muc_luc': bool(re.match(r'toc\s*\d|mục\s*lục', ten or '', re.I))}

    def _mau_so(self, nid, ilvl) -> str:
        l = self.so.num.get(nid, ('', {}, {}))[1].get(ilvl)
        return self.so._v(l, 'lvlText') if l is not None else ''

    def _dong_cua(self, p, i, o_bang=False) -> list:
        c, phu, tt = self.chuoi_doan(p)
        if tt['muc_luc']:
            if chi_chu(c.t).strip():
                self.bo.append(('mục lục', chi_chu(c.t).strip()))
            return []
        ra = []
        for n, x in enumerate(c.tach_dong()):
            troi = ''.join(k for k in x.t if la_khoi(k) and self.kho[k].loai == 'hinh' and self.kho[k].troi)
            if troi:
                giu = [j for j, k in enumerate(x.t) if k not in troi]
                x = Chuoi(''.join(x.t[j] for j in giu), [x.a[j] for j in giu])
            x = x.cat_2_dau()
            if x.t or troi:
                ra.append(Dong(x, i, troi, n == 0, tt['cap'], tt['giua'], o_bang))
        for x, cap in phu:
            x = x.cat_2_dau()
            if x.t:
                ra.append(Dong(x, i, '', True, cap, False, True))
        return ra

    # ── bảng (R3) ────────────────────────────────────────────────────────────
    def _o_cua(self, tbl) -> list:
        """[[ [Dong…] mỗi ô ] mỗi hàng]"""
        hang = []
        for tr in tbl.iterchildren(qn('w:tr'), qn('w:sdt')):
            if tr.tag == qn('w:sdt'):
                continue
            o = []
            for tc in tr.iter(qn('w:tc')):
                if next(a for a in tc.iterancestors() if a.tag == qn('w:tr')) is not tr:
                    continue                             # ô của bảng lồng bên trong
                o.append(tc)
            hang.append(o)
        return hang

    def _doc_o(self, tc, i) -> list:
        ra = []
        for kieu, x in _app.iter_block_items_tc(tc):
            if kieu == 'p':
                ra += self._dong_cua(x, i, o_bang=True)
            else:
                ra += self._bang(x, i)
        return ra

    def _bang(self, tbl, i) -> list:
        """Một bảng → các dòng. Đọc ô TRƯỚC khi quyết định, nên nếu giữ nguyên bảng thì trả lại kho như cũ."""
        n0, dem0 = len(self.kho.khoi), copy.deepcopy((self.so.dem, self.so.da_ep))
        bo0, van0 = len(self.bo), len(self.kho.bo)
        o = [[self._doc_o(tc, i) for tc in h] for h in self._o_cua(tbl)]
        o = [h for h in o if h]
        n_h, n_c = len(o), max((len(h) for h in o), default=0)
        if not n_c:
            return []
        phang = [x for h in o for c in h for x in c]

        def chu_o(c):
            return re.sub(r'\s+', ' ', ' '.join(x.t for x in c)).strip()

        def tra_lai():
            for ma in list(self.kho.khoi)[n0:]:
                del self.kho.khoi[ma]
            del self.bo[bo0:], self.kho.bo[van0:]

        if not phang:
            return []
        if n_h * n_c == 1 or (n_h == 1 and len([c for c in o[0] if c]) == 1):
            return phang                                 # bảng 1 ô = khung viền
        chu = [[chi_chu(chu_o(c)).strip() for c in h] for h in o]
        if _app.la_bang_dap_an(chu) or la_bang_dap_an_ngang(chu):
            return [Dong(Chuoi(), i, loai='bang_dap_an', hang=chu)]
        k = next((k for k in range(1, n_h - 1) if any(re.fullmatch(r'Đ|Đúng|ĐÚNG', self._chu_ds(c)) for c in o[k])
                  and any(re.fullmatch(r'S|Sai|SAI', self._chu_ds(c)) for c in o[k]) and re.match(r'\(?a\s*[.)]', chu[k + 1][0])), 0)
        if k:                                            # bảng số liệu và bảng Đúng–Sai gộp làm một → tách đôi
            tra_lai()
            self.so.dem, self.so.da_ep = dem0
            tren, duoi = copy.deepcopy(tbl), copy.deepcopy(tbl)
            for nua, giu in ((tren, lambda j: j < k), (duoi, lambda j: j >= k)):
                for j, tr in enumerate(list(nua.iterchildren(qn('w:tr')))):
                    if not giu(j):
                        nua.remove(tr)
            return self._bang(tren, i) + self._bang(duoi, i)
        if any(x.loai for x in phang if x.loai != 'bang'):
            return phang                                 # bảng lồng bảng có phương án → dàn trang

        pad = [h + [[]] * (n_c - len(h)) for h in o]
        cells = []
        for h in pad:
            for c in h:
                s = chu_o(c)
                hinh = [k for k in s if la_khoi(k) and self.kho[k].loai == 'hinh'] + [k for x in c for k in x.troi]
                cells.append({'text': ''.join(k for k in s if k not in hinh).strip(), 'images': hinh})
        loai = _app.classify_table(cells, n_h, n_c)
        nhan = sum(1 for x in phang if re.match(r'(?:câu|bài|ví dụ)\s*\d+\s*[.:)(\[]', x.t, re.I))
        if nhan or any(x.loai == 'bang' for x in phang):
            return phang                                 # đề dàn 2 cột bằng bảng
        if loai == 'option':
            ra = []
            for h in o:
                for c in h:
                    for k, x in enumerate(c):
                        if k == 0 or re.match(r'\*?\(?[A-D]\)?\s*[.):]', x.t):
                            x.loai = 'pa'
                        ra.append(x)
            return ra
        if loai == 'ds':
            y = self._bang_ds(o, i)
            if y is not None:
                return y
        co_chu = [c for h in chu for c in h if c]
        if not co_chu and not any(la_khoi(k) for x in phang for k in x.t + x.troi):
            return []
        if n_h == 1:                                     # chia cột: chữ | hình → trải ra; 2 cột chữ → giữ bảng
            if any(c['images'] for c in cells) and sum(1 for c in cells if c['text']) <= 1:
                return phang
        if sum(1 for x in phang if re.match(r'(?:lời\s*giải|hướng\s*dẫn|đáp\s*án)\b', x.chu, re.I)):
            return phang
        if re.search(r'SỞ\s+(?:GIÁO|GD)|TRƯỜNG\s+THPT|THÔNG TIN TRƯỜNG|THỜI GIAN LÀM BÀI|ĐỀ\s+(?:KIỂM|THI|CHÍNH)|MÃ\s*ĐỀ|HỌ\s+(?:VÀ\s+)?TÊN',
                     ' '.join(co_chu).upper()) and len(co_chu) <= 8:
            return phang                                 # khung đầu đề
        tra_lai()
        self.so.dem, self.so.da_ep = dem0
        so_khoi = self.kho.cat('bang', [tbl])
        self.kho[so_khoi].chu = ' '.join(co_chu)
        # số tự động trong bảng vẫn phải đếm tiếp cho phần sau của tài liệu
        for p in tbl.iter(qn('w:p')):
            self._dem_so(p)
        return [Dong(Chuoi(so_khoi), i, loai='bang', o_bang=True)]

    def _dem_so(self, p):
        num = p.find(qn('w:pPr') + '/' + qn('w:numPr'))
        if num is not None and num.find(qn('w:numId')) is not None:
            c = num.find(qn('w:ilvl'))
            self.so.tiep(num.find(qn('w:numId')).get(qn('w:val')), int(c.get(qn('w:val')) or 0) if c is not None else 0)

    _DAU_CHON = re.compile(r'^(?:x|X|✓|✔|√|v|V|\uf0fc|●|■|☑|☒|đ|Đ|s|S|đúng|sai|Đúng|Sai|ĐÚNG|SAI)$')

    def _chu_ds(self, c) -> str:
        """Chữ trong một ô của bảng Đúng–Sai; chữ Đ / S gõ bằng Equation cũng nhận."""
        t = ' '.join(x.t for x in c)
        s = chi_chu(t).strip()
        if not s and len(KHOI_RE.findall(t)) == 1:
            s = (self.kho[KHOI_RE.search(t).group(0)].chu or '').strip()
            s = s if re.fullmatch(r'Đ|Đúng|ĐÚNG|S|Sai|SAI', s) else ''
        return s

    def _bang_ds(self, o, i):
        """Bảng Đúng–Sai → mỗi nhận định một dòng 'a) …', kèm đáp án nếu cột đã đánh dấu."""
        cot_d = cot_s = None
        ra = []
        for h in o:
            chu = [self._chu_ds(c) for c in h]
            if cot_d is None and any(re.fullmatch(r'Đ|Đúng|ĐÚNG', x) for x in chu) and \
                    any(re.fullmatch(r'S|Sai|SAI', x) for x in chu):
                cot_d = next(k for k, x in enumerate(chu) if re.fullmatch(r'Đ|Đúng|ĐÚNG', x)) - len(chu)
                cot_s = next(k for k, x in enumerate(chu) if re.fullmatch(r'S|Sai|SAI', x)) - len(chu)
                if not any(re.match(r'\(?[a-h]\s*[.)]', x) for x in chu):
                    for ma in KHOI_RE.findall(' '.join(x.t for c in h for x in c)):     # chữ Đ / S gõ bằng Equation
                        self.kho.bo += [(l, v, 'hàng tiêu đề của bảng Đúng–Sai') for l, v in self.kho[ma].van]
                        self.kho[ma].loai_bo = True
                    continue                             # hàng tiêu đề "Phát biểu | Đ | S"
            nd, dau, ds = [], '', None
            for k, (c, s) in enumerate(zip(h, chu)):
                kc = k - len(chu)
                if not c:
                    continue
                if self._DAU_CHON.match(s) and k > 0:
                    if s.lower() in ('đ', 'đúng', 's', 'sai') and kc not in (cot_d, cot_s):
                        ds = s.lower().startswith('đ')
                    elif s.lower() in ('đ', 'đúng', 's', 'sai') and (cot_d is None or sum(
                            1 for t in chu[1:] if self._DAU_CHON.match(t)) == 1):
                        ds = s.lower().startswith('đ')
                    elif kc == cot_d and s.lower() not in ('đ', 'đúng'):
                        ds = True
                    elif kc == cot_s and s.lower() not in ('s', 'sai'):
                        ds = False
                    continue
                if re.fullmatch(r'\(?[a-h]\s*[.)]?', s) and not nd:
                    dau = s
                    continue
                nd += c
            if not nd:
                continue
            if dau:
                n = Chuoi()
                n.them(dau.strip('().') + ') ')
                nd[0].c = n + nd[0].c
            m = re.match(r'\s*\(?([a-h])\s*[.)]', nd[0].t)
            if not m and not ra:
                return None if cot_d is None else nd + self._con_lai_ds(o, h)
            if m:
                nd[0].loai, nd[0].ds = 'y', ds
            ra += nd
        return ra or None

    def _con_lai_ds(self, o, h) -> list:
        """Bảng có cột Đ | S nhưng nhận định không đánh chữ a) b)…: tự ghi chữ theo thứ tự hàng."""
        k = o.index(h)
        return [x for r in o[k + 1:] for c in r for x in c if not self._DAU_CHON.match(x.chu)]

    # ── cả tài liệu ──────────────────────────────────────────────────────────
    def doc(self) -> list:
        ra = []
        for i, (kieu, x) in enumerate(_app.iter_block_items_tc(self.d.element.body)):
            ra += self._dong_cua(x, i) if kieu == 'p' else self._bang(x, i)
        tong = sum(len(chi_chu(d.t)) for d in ra)
        cu = sum(self.phong_cu.values())
        if cu > 0.05 * max(tong, 1) and cu > 60:
            raise ValueError('File dùng phông chữ cũ không phải Unicode (' + ', '.join(sorted(self.phong_cu)[:3]) +
                             ') nên không đọc được chữ tiếng Việt. Thầy chuyển mã sang Unicode (UniKey: Ctrl+Shift+F9) '
                             'rồi đưa lại file.')
        if cu:
            self.ghi_chu.append(f'{cu} chữ còn dùng phông cũ ({", ".join(sorted(self.phong_cu)[:3])}) — có thể hiện sai dấu')
        return ra


_SO_CAU_O = re.compile(r'^(?:câu\s*)?\d{1,3}\.?$', re.I)


def la_bang_dap_an_ngang(chu: list) -> bool:
    """Bảng đáp án kiểu "Câu | 1 | 2 | 3 / Đáp án | 500 | 100 | 2,5" (hoặc xoay dọc)."""
    for h in (chu, [list(x) for x in zip(*chu)] if chu and len({len(h) for h in chu}) == 1 else []):
        if len(h) >= 2 and len(h[0]) >= 3 and re.match(r'^câu', h[0][0], re.I) and \
                re.match(r'^(?:đáp|đ/?a|chọn|trả\s*lời|[a-d]\b)', h[1][0], re.I) and \
                sum(bool(_SO_CAU_O.match(x)) for x in h[0][1:]) >= 0.8 * (len(h[0]) - 1):
            return True
    return False
