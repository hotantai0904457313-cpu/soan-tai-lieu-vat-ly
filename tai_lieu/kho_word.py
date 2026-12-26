# -*- coding: utf-8 -*-
"""KHO KHỐI NGUYÊN BẢN của đường Word có sẵn (GĐ 4): công thức MathType / Equation, hình, bảng số liệu.

Mỗi khối trong file nguồn được cất vào kho và thay bằng ĐÚNG MỘT ký tự đại diện (vùng ký tự riêng
U+F0100…) trong chuỗi chữ. Nhờ vậy mọi luật nhận dạng câu / phương án / câu ghép của app chạy thẳng trên
chuỗi như với chữ thường, còn khối thì không bao giờ bị sửa. Lúc ghi file, ký tự đại diện được đổi lại
thành bản CHÉP NGUYÊN khối XML, kèm đủ phần liên kết (ảnh xem trước, embeddings, biểu đồ…) với mã quan
hệ mới. KHÔNG vẽ lại công thức, KHÔNG đổi MathType sang LaTeX.

Loại khối ('loai'):
  'cong_thuc'  OLE (w:object), OMML (m:oMath, m:oMathPara), trường EQ
  'hinh'       w:drawing, w:pict, mc:AlternateContent chứa hình
  'chu'        chữ phải giữ kiểu riêng: chỉ số trên / dưới, chữ nâng – hạ, phông ký hiệu (Symbol)
  'bang'       cả một w:tbl

dau_van(el, part) — "dấu vân tay" các khối nằm trong một phần tử, đọc được từ file nguồn lẫn file ra:
bộ soát so hai bên để biết khối nào mất, thừa hay lạc sang câu khác.
"""
import copy
import hashlib
import re

from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from . import mau
from .khung import _PPR, _RPR, _TBLPR, chen, el as W

_NS_R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
_NS_M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
_NS_WP = '{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}'
_NS_A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
_NS_V = '{urn:schemas-microsoft-com:vml}'
_NS_O = '{urn:schemas-microsoft-com:office:office}'
_NS_MC = '{http://schemas.openxmlformats.org/markup-compatibility/2006}'

OLE, O_MATH, O_MATH_PARA = _NS_O + 'OLEObject', _NS_M + 'oMath', _NS_M + 'oMathPara'
W_OBJECT, W_DRAWING, W_PICT, W_TBL = qn('w:object'), qn('w:drawing'), qn('w:pict'), qn('w:tbl')
MC_ALT, MC_CHOICE, MC_FALLBACK = _NS_MC + 'AlternateContent', _NS_MC + 'Choice', _NS_MC + 'Fallback'
EMU_CM = 360000.0

# ── ký tự đại diện ───────────────────────────────────────────────────────────
KHOI_DAU, KHOI_CUOI = 0xF0100, 0xFFFF0
# Bật / tắt chữ đậm, nghiêng, gạch chân ngay trong chuỗi (thay cho ** và * vì nguồn hay có dấu * thật)
BAT = {'b': '\U000F0001', 'i': '\U000F0003', 'u': '\U000F0005'}
TAT = {'b': '\U000F0002', 'i': '\U000F0004', 'u': '\U000F0006'}
KIEU_RE = re.compile('[\U000F0001-\U000F0006]')
KHOI_RE = re.compile('[\U000F0100-\U000FFFF0]')
DAC_BIET_RE = re.compile('[\U000F0001-\U000F0006\U000F0100-\U000FFFF0]')


def la_khoi(c: str) -> bool:
    return KHOI_DAU <= ord(c) <= KHOI_CUOI


def bo_kieu(s: str) -> str:
    """Bỏ dấu bật / tắt đậm, nghiêng, gạch chân (giữ ký tự đại diện của khối)."""
    return KIEU_RE.sub('', s or '')


def chi_chu(s: str) -> str:
    """Chỉ còn chữ đọc được."""
    return DAC_BIET_RE.sub('', s or '')


def _ten(e) -> str:
    return e.tag.split('}')[1] if isinstance(e.tag, str) and '}' in e.tag else ''


def _bam(b: bytes) -> str:
    return hashlib.sha1(b or b'').hexdigest()[:16]


# ── dấu vân tay ──────────────────────────────────────────────────────────────

def _rid_trong(e) -> list:
    """Các mã quan hệ (r:id, r:embed, r:link, r:pict…) xuất hiện trong e, theo thứ tự."""
    ra = []
    for x in e.iter():
        if not isinstance(x.tag, str):
            continue
        for k, v in x.attrib.items():
            if k.startswith(_NS_R) and v:
                ra.append(v)
    return ra


def _blob(part, rid) -> bytes:
    try:
        return part.related_parts[rid].blob or b''
    except Exception:
        try:
            return str(part.rels[rid].target_ref).encode('utf-8')
        except Exception:
            return b''


def _van_omml(e) -> str:
    """Nội dung công thức Word: tên thẻ m:* + chữ, bỏ mọi định dạng (cỡ chữ, màu) — định dạng được phép đổi."""
    ra = []

    def di(x):
        for c in x:
            if not isinstance(c.tag, str) or not c.tag.startswith(_NS_M):
                continue
            t = _ten(c)
            if t == 't':
                ra.append(c.text or '')
            else:
                if t in ('chr', 'begChr', 'endChr', 'sepChr', 'type', 'val'):
                    ra.append(f'<{t}={c.get(_NS_M + "val")}>')
                else:
                    ra.append('<' + t + '>')
                di(c)
    di(e)
    return ''.join(ra)


def _la_ke_ngang(pict) -> bool:
    """Đường kẻ ngang trang trí (<v:rect o:hr="t">) do công cụ chuyển Word sinh ra — không phải hình."""
    return any(x.get(_NS_O + 'hr') in ('t', 'true', '1') for x in pict.iter() if isinstance(x.tag, str))


def _dem_ve(e) -> int:
    """Số nét vẽ (hình khối, đường) của một hình không có ảnh — không kể khuôn hình và thông tin đặt chỗ."""
    n = 0
    for c in e:
        if not isinstance(c.tag, str) or c.tag == _NS_V + 'shapetype':
            continue
        if c.tag.startswith((_NS_A, _NS_V)) or 'wordprocessingShape' in c.tag or 'wordprocessingGroup' in c.tag:
            n += 1
        n += _dem_ve(c)
    return n


def dau_van(e, part) -> list:
    """[(loại, dấu)] mọi công thức / hình trong e, theo thứ tự đọc. mc:AlternateContent chỉ lấy một nhánh."""
    ra = []

    def di(x):
        t = x.tag
        if not isinstance(t, str):
            return
        if t == O_MATH:
            ra.append(('cong_thuc', 'M:' + _bam(_van_omml(x).encode('utf-8'))))
            return
        if t == W_OBJECT:
            ole = x.find('.//' + OLE)
            if ole is not None:
                anh = [v.get(_NS_R + 'id') for v in x.iter(_NS_V + 'imagedata')]
                ra.append(('cong_thuc', 'O:' + _bam(_blob(part, ole.get(_NS_R + 'id')))
                           + ':' + _bam(b''.join(_blob(part, r) for r in anh if r))))
                return
        if t == qn('w:instrText'):              # công thức kiểu trường EQ (Word cũ)
            if re.match(r'\s*EQ\b', x.text or '', re.I):
                ra.append(('cong_thuc', 'E:' + _bam((x.text or '').strip().encode('utf-8'))))
            return
        if t == MC_ALT:
            nhanh = x.find(MC_CHOICE)
            nhanh = nhanh if nhanh is not None else x.find(MC_FALLBACK)
            for c in (nhanh if nhanh is not None else ()):
                di(c)
            return
        if t in (W_DRAWING, W_PICT, W_OBJECT):
            if t == W_PICT and _la_ke_ngang(x):
                return
            blobs = [_bam(_blob(part, r)) for r in _rid_trong(x)]
            ch = ''.join(y.text or '' for y in x.iter(qn('w:t')))
            ra.append(('hinh', 'H:' + (','.join(blobs) or f've{_dem_ve(x)}') + ':' + _bam(ch.encode('utf-8'))))
            for c in x:
                di(c)                           # công thức nằm trong khung chữ của hình
            return
        for c in x:
            di(c)
    di(e)
    return ra


# ── chép phần liên kết sang file đích ────────────────────────────────────────

class ChepPhan:
    """Chép các phần (ảnh, oleObject, biểu đồ…) từ gói nguồn sang gói đích, mỗi phần một lần."""

    def __init__(self, part_dich):
        self.dich = part_dich
        self.goi = part_dich.package
        self.da = {}                            # id(phần nguồn) → phần đích
        self.rel = {}                           # (id(phần nguồn), kiểu) → rId ở phần đích
        self.ten = {str(p.partname) for p in self.goi.iter_parts()}
        self.dem = {}

    def _ten_moi(self, goc) -> PackURI:
        s = str(goc.partname)
        dau, _, duoi = s.rpartition('.')
        if not dau:
            dau, duoi = s, 'bin'
        dau = re.sub(r'\d+$', '', dau)
        while True:
            self.dem[(dau, duoi)] = n = self.dem.get((dau, duoi), 0) + 1
            t = f'{dau}{n}.{duoi}'
            if t not in self.ten:
                self.ten.add(t)
                return PackURI(t)

    def phan(self, goc):
        if id(goc) in self.da:
            return self.da[id(goc)]
        moi = Part(self._ten_moi(goc), goc.content_type, goc.blob, self.goi)
        self.da[id(goc)] = moi
        for rid, r in getattr(goc, 'rels', {}).items():         # biểu đồ → bảng tính nhúng, SmartArt…
            if r.is_external:
                moi.rels.add_relationship(r.reltype, r.target_ref, rid, True)
            else:
                moi.rels.add_relationship(r.reltype, self.phan(r.target_part), rid)
        return moi

    def rid(self, part_nguon, rid: str):
        """Mã quan hệ mới ở file đích cho quan hệ `rid` của phần nguồn. None = nguồn hỏng (thiếu phần)."""
        try:
            r = part_nguon.rels[rid]
        except KeyError:
            return None
        if r.is_external:
            return self.dich.rels.get_or_add_ext_rel(r.reltype, r.target_ref)
        kh = (id(r.target_part), r.reltype)
        if kh not in self.rel:
            self.rel[kh] = self.dich.rels._next_rId
            self.dich.rels.add_relationship(r.reltype, self.phan(r.target_part), self.rel[kh])
        return self.rel[kh]


# ── một khối ─────────────────────────────────────────────────────────────────

class Khoi:
    __slots__ = ('ma', 'loai', 'ds', 'part', 'rong', 'cao', 'troi', 'y', 'chu', 'van', 'rpr', 'doc_lap', 'loai_bo')

    def __init__(self, ma, loai, ds, part, rong=0.0, cao=0.0, troi=False, y=0.0, chu='', van=None, rpr=None,
                 doc_lap=False):
        self.ma, self.loai, self.ds, self.part = ma, loai, ds, part
        self.rong, self.cao = rong, cao         # cm (bề rộng hiển thị ước lượng)
        self.troi, self.y = troi, y             # hình nổi (wp:anchor) + độ lệch dọc so với đoạn neo (cm)
        self.chu = chu                          # chữ đọc được trong khối (chỉ số, chữ của công thức)
        self.van = van or []                    # dau_van của khối
        self.rpr = rpr                          # w:rPr đã lọc của run chứa khối
        self.doc_lap = doc_lap                  # m:oMathPara — công thức đứng riêng một dòng
        self.loai_bo = False                    # cố ý không in (có lí do trong Kho.bo)


class Kho:
    """Kho khối của một file nguồn."""

    def __init__(self, part):
        self.part = part
        self.khoi = {}
        self.bo = []                            # [(loại, dấu, lí do)] khối cố ý không mang sang (báo Thầy)
        self.khuon_hinh = {}                    # id v:shapetype → phần tử (Word chỉ ghi ở đối tượng đầu tiên)
        for st in part.element.iter(_NS_V + 'shapetype'):
            self.khuon_hinh.setdefault(st.get('id'), st)

    def cat(self, loai, ds, **kw) -> str:
        """Cất các phần tử `ds` (danh sách) → ký tự đại diện."""
        ma = chr(KHOI_DAU + len(self.khoi))
        van = []
        for e in ds:
            van += dau_van(e, self.part)
        self.khoi[ma] = Khoi(ma, loai, ds, self.part, van=van, **kw)
        return ma

    def bo_khoi(self, e, ly_do: str, chi_dau: bool = False):
        """Ghi nhận một khối cố ý bỏ. chi_dau: chỉ tính chính nó, không tính công thức bên trong (khung chữ
        được trải thành dòng — công thức trong khung vẫn được cất riêng)."""
        van = dau_van(e, self.part)
        self.bo += [(l, v, ly_do) for l, v in (van[:1] if chi_dau else van)]

    def __getitem__(self, ma) -> Khoi:
        return self.khoi[ma]

    def doc_chu(self, s: str) -> str:
        """Chỉ phần chữ in ra thành chữ thường của đoạn (chỉ số, ký hiệu, chữ trong bảng) — không kể công thức, hình."""
        return KHOI_RE.sub(lambda m: self.khoi[m.group(0)].chu if m.group(0) in self.khoi and
                           self.khoi[m.group(0)].loai in ('chu', 'bang') else ' ', bo_kieu(s))

    def trong(self, s: str) -> list:
        """Các khối theo thứ tự xuất hiện trong chuỗi."""
        return [self.khoi[c] for c in KHOI_RE.findall(s or '')]

    def van(self, s: str) -> list:
        return [v for k in self.trong(s) for v in k.van]

    def doc(self, s: str) -> str:
        """Chuỗi cho người đọc: khối đổi thành chữ của nó, [CT], [HÌNH], [BẢNG]."""
        def f(m):
            k = self.khoi.get(m.group(0))
            if k is None:
                return ''
            return {'cong_thuc': f'[{k.chu}]' if k.chu else '[CT]', 'hinh': '[HÌNH]', 'bang': '[BẢNG]'}.get(k.loai, k.chu)
        return KHOI_RE.sub(f, bo_kieu(s))


# ── kích thước ───────────────────────────────────────────────────────────────

_DV_CM = {'pt': 2.54 / 72, 'in': 2.54, 'cm': 1.0, 'mm': 0.1, 'px': 2.54 / 96, '': 2.54 / 96, 'pc': 2.54 / 6}


def _style_cm(style: str, ten: str) -> float:
    m = re.search(r'(?:^|;)\s*' + ten + r'\s*:\s*(-?[\d.]+)\s*([a-z]*)', style or '', re.I)
    return float(m.group(1)) * _DV_CM.get(m.group(2).lower(), 0) if m else 0.0


def co_vml(e) -> tuple:
    for x in e.iter():
        if isinstance(x.tag, str) and x.tag.startswith(_NS_V) and _ten(x) in ('shape', 'rect', 'group', 'oval', 'line'):
            r, c = _style_cm(x.get('style'), 'width'), _style_cm(x.get('style'), 'height')
            if r or c:
                return r, c
    return 0.0, 0.0


def rong_omml(e) -> float:
    """Bề rộng ước lượng (mm) của công thức Word ở cỡ chữ 12."""
    t = _ten(e)
    if t == 't':
        return sum(4.9 if c in '=<>≤≥≈≠→⇒⇔' else 4.2 if c in '+-−±×' else 1.2 if c in ' .,;:' else
                   3.6 if c in 'mMwW' else 2.4 for c in (e.text or ''))
    con = [c for c in e if isinstance(c.tag, str) and c.tag.startswith(_NS_M)]
    if t == 'f':
        return max([rong_omml(c) for c in con if _ten(c) in ('num', 'den')] or [0]) * 0.85 + 1.5
    if t in ('sup', 'sub'):
        return sum(rong_omml(c) for c in con) * 0.7
    if t == 'rad':
        return sum(rong_omml(c) for c in con if _ten(c) == 'e') + 3
    if t == 'd':
        return sum(rong_omml(c) for c in con) + 3.5
    if t == 'm':
        return max([rong_omml(c) for c in con if _ten(c) == 'mr'] or [0])
    if t == 'eqArr':
        return max([rong_omml(c) for c in con if _ten(c) == 'e'] or [0])
    if t.endswith('Pr'):
        return 0.0
    return sum(rong_omml(c) for c in con)


def chu_omml(e) -> str:
    return ''.join(t.text or '' for t in e.iter(_NS_M + 't'))


# ── làm sạch bản chép ────────────────────────────────────────────────────────

_RPR_GIU = {'b', 'bCs', 'i', 'iCs', 'u', 'position', 'vertAlign', 'strike', 'noProof', 'rtl', 'cs'}
_PHONG_KY_HIEU = re.compile(r'symbol|wingdings|webdings|mt extra|zapf|marlett', re.I)


def phong_ky_hieu(rpr) -> bool:
    rf = rpr.find(qn('w:rFonts')) if rpr is not None else None
    return rf is not None and any(_PHONG_KY_HIEU.search(v or '') for k, v in rf.attrib.items()
                                  if k in (qn('w:ascii'), qn('w:hAnsi')))


def loc_rpr(rpr, giu=_RPR_GIU):
    """Bản sao w:rPr chỉ còn định dạng có nghĩa (đậm, nghiêng, chỉ số, nâng – hạ, phông ký hiệu): cỡ chữ,
    màu, phông của file nguồn bỏ đi để theo mẫu (và để màu tô đáp án không lọt sang Bản HS)."""
    ra = OxmlElement('w:rPr')
    if rpr is None:
        return ra
    ky_hieu = phong_ky_hieu(rpr)
    for c in rpr:
        t = _ten(c)
        if c.tag.startswith(qn('w:x')[:-1]) and (t in giu or (t == 'rFonts' and ky_hieu)):
            chen(ra, copy.deepcopy(c), _RPR)
    return ra


def _loc_omml(e):
    """Công thức Word: bỏ cỡ chữ + màu của file nguồn trong các w:rPr để công thức theo cỡ chữ của mẫu."""
    for rpr in list(e.iter(qn('w:rPr'))):
        for t in ('sz', 'szCs', 'color', 'highlight', 'shd', 'u'):
            for c in rpr.findall(qn('w:' + t)):
                rpr.remove(c)


def _bo_dau_trang(e):
    for t in ('bookmarkStart', 'bookmarkEnd', 'commentRangeStart', 'commentRangeEnd', 'commentReference',
              'proofErr', 'permStart', 'permEnd', 'lastRenderedPageBreak'):
        for x in list(e.iter(qn('w:' + t))):
            x.getparent().remove(x)


# ── hình: nổi → nằm trên dòng, thu vừa khổ ───────────────────────────────────

def _co_gian(e, k: float):
    """Thu hình theo tỉ lệ k (< 1): đổi mọi kích thước hiển thị, không đụng dữ liệu ảnh."""
    for x in e.iter(_NS_WP + 'extent'):
        for a in ('cx', 'cy'):
            x.set(a, str(max(1, round(int(x.get(a)) * k))))
    for goc in e.iter(_NS_A + 'graphicData'):
        for con in goc:                         # chỉ khung ngoài cùng (pic / wsp / wgp): hình con theo chExt
            for xf in con.iter(_NS_A + 'xfrm'):
                ext = xf.find(_NS_A + 'ext')
                if ext is not None:
                    for a in ('cx', 'cy'):
                        ext.set(a, str(max(1, round(int(ext.get(a)) * k))))
                break
    for x in e.iter():
        if isinstance(x.tag, str) and x.tag.startswith(_NS_V) and x.get('style') and \
                x.getparent() is not None and not x.getparent().tag.startswith(_NS_V):
            x.set('style', re.sub(r'((?:^|;)\s*(?:width|height)\s*:\s*)([\d.]+)',
                                  lambda m: f'{m.group(1)}{float(m.group(2)) * k:.2f}', x.get('style')))


def _len_dong(e):
    """Hình nổi (wp:anchor / VML position:absolute) → hình nằm trên dòng."""
    for a in list(e.iter(_NS_WP + 'anchor')):
        inl = OxmlElement('wp:inline')
        for k in ('distT', 'distB', 'distL', 'distR'):
            inl.set(k, '0')
        for ten in ('extent', 'effectExtent', 'docPr', 'cNvGraphicFramePr'):
            c = a.find(_NS_WP + ten)
            if c is not None:
                inl.append(c)
        g = a.find(_NS_A + 'graphic')
        if g is not None:
            inl.append(g)
        a.getparent().replace(a, inl)
    for x in list(e.iter()):
        if not isinstance(x.tag, str):
            continue
        if x.tag.startswith(_NS_V) and 'position:absolute' in (x.get('style') or '').replace(' ', ''):
            st = [s for s in x.get('style').split(';')
                  if s.strip() and not re.match(r'\s*(?:position|margin-left|margin-top|z-index|mso-position|mso-wrap|'
                                                r'mso-width|mso-height|left|top|visibility)', s)]
            x.set('style', ';'.join(st))
        elif _ten(x) == 'wrap' and 'office:word' in x.tag:
            x.getparent().remove(x)


class ButChep:
    """Đổi khối trong kho thành phần tử đã sẵn sàng đặt vào file đích."""

    RONG_TOI_DA, CAO_TOI_DA = 17.0, 10.0        # cm — hình lớn hơn thì thu vừa, nhỏ hơn thì giữ đúng cỡ gốc

    def __init__(self, kho: Kho, part_dich):
        self.kho, self.phan = kho, ChepPhan(part_dich)
        self.so_id = 5000                       # wp:docPr id
        self.loi = []

    def ty_le(self, k: Khoi, rong=None, cao=None) -> float:
        rong, cao = rong or self.RONG_TOI_DA, cao or self.CAO_TOI_DA
        return min(1.0, rong / k.rong if k.rong else 1.0, cao / k.cao if k.cao else 1.0)

    def _chep(self, e):
        """Bản sao có mã quan hệ mới, đủ khuôn hình VML, id hình không trùng."""
        c = copy.deepcopy(e)
        for x in c.iter():
            if not isinstance(x.tag, str):
                continue
            for a in [a for a in x.attrib if a.startswith(_NS_R)]:
                moi = self.phan.rid(self.kho.part, x.get(a)) if x.get(a) else None
                if moi is None:
                    if x.get(a):
                        self.loi.append(f'phần liên kết {x.get(a)} không có trong file nguồn')
                    del x.attrib[a]
                else:
                    x.set(a, moi)
            if x.tag == _NS_WP + 'docPr':
                self.so_id += 1
                x.set('id', str(self.so_id))
        co = {st.get('id') for st in c.iter(_NS_V + 'shapetype')}
        for sh in list(c.iter(_NS_V + 'shape')):        # khuôn #_x0000_t75 chỉ nằm ở công thức đầu file nguồn
            t = (sh.get('type') or '').lstrip('#')
            if t and t not in co and t in self.kho.khuon_hinh:
                sh.addprevious(copy.deepcopy(self.kho.khuon_hinh[t]))
                co.add(t)
        _bo_dau_trang(c)
        return c

    def vao_doan(self, p, k: Khoi, rong=None, cao=None):
        """Đặt khối (công thức, hình, chữ) vào cuối đoạn p. rong / cao: khung tối đa của hình (cm)."""
        P = p._p if hasattr(p, '_p') else p
        for e in k.ds:
            c = self._chep(e)
            if c.tag == O_MATH_PARA:
                _loc_omml(c)
                P.append(c)
            elif c.tag == O_MATH:
                _loc_omml(c)
                P.append(c)
            elif c.tag == qn('w:r'):            # chữ giữ kiểu riêng, trường EQ
                P.append(c)
            else:
                if k.loai == 'hinh':
                    _len_dong(c)
                    tl = self.ty_le(k, rong, cao)
                    if tl < 0.999:
                        _co_gian(c, tl)
                r = OxmlElement('w:r')
                rp = copy.deepcopy(k.rpr) if k.rpr is not None else OxmlElement('w:rPr')
                if k.loai == 'hinh':
                    for t in ('vertAlign', 'position'):
                        for x in rp.findall(qn('w:' + t)):
                            rp.remove(x)
                if len(rp):
                    r.append(rp)
                r.append(c)
                P.append(r)

    # ── bảng số liệu ─────────────────────────────────────────────────────────
    def bang(self, k: Khoi, ma_kieu: str, chi_gv: bool = False, thut_pt: float = 0.0):
        """Bản chép của cả bảng: giữ ô gộp, công thức, hình, chữ đậm – nghiêng; kẻ bảng theo màu của mẫu.
        chi_gv: bảng nằm trong lời giải → mọi đoạn trong ô mang kiểu chỉ-Bản-GV để bộ tách bỏ cả bảng."""
        c = self._chep(k.ds[0])
        for t in [c] + list(c.iter(W_TBL)):
            self._khung_bang(t, long=t is not c, thut_pt=thut_pt)
        for rpr in list(c.iter(qn('w:rPr'))):
            cha = rpr.getparent()
            if cha.tag.startswith(_NS_M) or any(a.tag.startswith(_NS_M) for a in rpr.iterancestors()
                                                if isinstance(a.tag, str)):
                continue
            cha.replace(rpr, loc_rpr(rpr))
        for m in c.iter(O_MATH):
            _loc_omml(m)
        for p in c.iter(qn('w:p')):
            ppr = p.find(qn('w:pPr'))
            jc = ppr.find(qn('w:jc')) if ppr is not None else None
            can = jc.get(qn('w:val')) if jc is not None else None
            moi = OxmlElement('w:pPr')
            chen(moi, W('pStyle', val=ma_kieu), _PPR)
            if chi_gv:                          # kiểu lời giải có thanh dọc + thụt lề: trong ô bảng thì tắt
                b = OxmlElement('w:pBdr')
                b.append(W('left', val='nil'))
                chen(moi, b, _PPR)
            chen(moi, W('ind', left=0, right=0, firstLine=0), _PPR)
            chen(moi, W('jc', val=can if can in ('center', 'right', 'left', 'both') else 'left'), _PPR)
            if ppr is not None:
                p.replace(ppr, moi)
            else:
                p.insert(0, moi)
        return c

    @staticmethod
    def _khung_bang(t, long: bool, thut_pt: float):
        tpr = t.find(qn('w:tblPr'))
        if tpr is None:
            tpr = OxmlElement('w:tblPr')
            t.insert(0, tpr)
        for ten in ('tblStyle', 'tblInd', 'tblpPr', 'tblOverlap', 'shd', 'tblLook', 'tblCaption', 'tblDescription'):
            for x in tpr.findall(qn('w:' + ten)):
                tpr.remove(x)
        span = [[int(x.get(qn('w:val')) or 1) if (x := tc.find(f'{qn("w:tcPr")}/{qn("w:gridSpan")}')) is not None else 1
                 for tc in tr.iterchildren(qn('w:tc'))] for tr in t.iterchildren(qn('w:tr'))]
        luoi = t.find(qn('w:tblGrid'))
        if span and all(s == span[0] for s in span) and max(span[0], default=1) > 1 and luoi is not None and len(luoi) == sum(span[0]):
            cu = [int(float(g.get(qn('w:w')) or 0)) for g in luoi]      # mọi hàng gộp cột y như nhau → bỏ cột ảo
            for g in list(luoi)[len(span[0]):]:
                luoi.remove(g)
            j = 0
            for g, n in zip(luoi, span[0]):
                g.set(qn('w:w'), str(sum(cu[j:j + n])))
                j += n
            for x in list(t.iter(qn('w:gridSpan'))):
                if next(a for a in x.iterancestors() if a.tag == W_TBL) is t:
                    x.getparent().remove(x)
        b = OxmlElement('w:tblBorders')
        for canh in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            b.append(W(canh, val='single', sz=4, space=0, color=mau.MUTED))
        chen(tpr, b, _TBLPR)
        if not long:
            chen(tpr, W('jc', val='center'), _TBLPR)
            luoi = t.find(qn('w:tblGrid'))
            cot = [int(float(g.get(qn('w:w')) or 0)) for g in luoi] if luoi is not None else []
            toi_da = round((mau.RONG_CHU_MM - 8) / 25.4 * 1440 - 2 * thut_pt * 20)
            tl = toi_da / sum(cot) if cot and sum(cot) > toi_da else 1.0
            if cot:
                if tl < 1:
                    for g, w in zip(luoi, cot):
                        g.set(qn('w:w'), str(round(w * tl)))
                    for w in t.iter(qn('w:tcW')):
                        if (w.get(qn('w:type')) or 'dxa') == 'dxa':
                            w.set(qn('w:w'), str(round(float(w.get(qn('w:w')) or 0) * tl)))
                chen(tpr, W('tblW', w=round(sum(cot) * tl), type='dxa'), _TBLPR)
        for tcpr in t.iter(qn('w:tcPr')):
            for ten in ('shd', 'tcBorders'):
                for x in tcpr.findall(qn('w:' + ten)):
                    tcpr.remove(x)


_RT_RUOT = (RT.IMAGE, RT.OLE_OBJECT, RT.PACKAGE, RT.CHART, RT.DIAGRAM_DATA, RT.DIAGRAM_LAYOUT,
            RT.DIAGRAM_COLORS, RT.DIAGRAM_QUICK_STYLE)


def anh_thua(d) -> int:
    """Số hình / công thức nhúng nằm trong gói file mà thân bài không dùng tới."""
    dung = set(_rid_trong(d.element))
    return sum(1 for rid, r in d.part.rels.items() if rid not in dung and r.reltype in _RT_RUOT)


def don_quan_he(d) -> int:
    """Bỏ quan hệ (ảnh, công thức nhúng…) mà thân bài không còn dùng — sau khi xoá lời giải, công thức của lời
    giải không được nằm lại trong gói Bản HS. → số quan hệ đã bỏ."""
    dung = set(_rid_trong(d.element))
    bo = [rid for rid, r in d.part.rels.items() if rid not in dung and r.reltype in _RT_RUOT]
    for rid in bo:
        del d.part.rels[rid]
    return len(bo)
