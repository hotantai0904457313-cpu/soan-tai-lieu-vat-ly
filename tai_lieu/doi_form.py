# -*- coding: utf-8 -*-
"""ĐỔI FORM một file Word có sẵn sang mẫu "Lớp lý Thầy Tài", GIỮ NGUYÊN NỘI DUNG và THỨ TỰ (lý thuyết, bảng, ví dụ, bài tập).

    bc = doi_form('CHƯƠNG 3_HS.docx', 'thu_muc', trang=(1, 28), khoi=11)
    bc['pdf'], bc['docx'], bc['so_trang_goc'], bc['so_trang'], bc['loi'], bc['ghi_chu'], bc['da_bo']

Khác tu_word.py: tu_word.py lọc file thành CÂU HỎI rồi dựng bộ ba HS / GV (bỏ phần nó không nhận ra, gọi mọi ví dụ là
"Ví dụ n"). Ở đây không lọc gì: từng khối của file gốc được chép lần lượt, chỉ thay phần trình bày. Dùng khi Thầy đưa
một chuyên đề đã soạn xong và chỉ muốn khoác mẫu mới, gọn trang hơn.

F1  Công thức MathType / Equation và hình chép NGUYÊN KHỐI trong cùng gói Word; không gọi AI, không qua LaTeX.
F2  SỐ DÒNG KẺ của từng câu đúng bằng bản gốc (Thầy đã ước lượng theo độ dài bài giải). Đếm trên bản PDF gốc, không đếm
    số đoạn trong Word: một đoạn nhiều tab hiện ra nhiều dòng. Chỗ gốc chừa trắng ≥ 2 dòng để làm bài → bấy nhiêu dòng kẻ.
F3  Hình nổi dồn sát lề phải, thu vừa chiều cao đề. Word KHÔNG tự kéo hình nổi sang trang, nên các đoạn nằm ngang hình
    phải buộc đi liền nhau (_giu_hinh), nếu không hình rớt xuống chân trang. Chỗ dày hình (một đoạn nhiều hình nổi, hoặc
    hình trên chưa hết đã tới hình dưới) thì xếp thành một hàng ngay dưới đoạn chữ (_xep_hinh_day), không để đè nhau.
F4  Bỏ đúng ba thứ và luôn liệt kê: nền / biểu tượng trang trí, chữ rác không nhìn thấy, khối rỗng.
F5  Chữ sai chính tả, nhãn phương án sai của file gốc: GIỮ, không tự sửa.
F7  Nội dung đọc từ FILE GỐC; bản Word lưu lại chỉ dùng để biết cắt ở khối nào (Word lưu lại thì đổi kiểu chữ trong
    Equation). Số tự động của danh sách đếm tiếp từ các trang đứng trước dải được chọn.
F6  Tự soát (soat_form.py): nội dung từng ký tự, từng khối; hình trên PDF; dòng kẻ. File gốc chỉ đọc.
"""
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL, WD_TAB_ALIGNMENT as TA, WD_TAB_LEADER as TL
import docx.text.paragraph
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

from . import khung, mau
from .doc_word import _SoTuDong
from .dung import _But
from .khung import _PPR, _RPR, _TBLPR, _TCPR, chen, chu, el
from .xuat_pdf import MO_WORD, chep_khong_nen, chep_nen, goi_word, xuat_pdf

MC = '{http://schemas.openxmlformats.org/markup-compatibility/2006}'
OM = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
WP = '{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}'
DA = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
VS = '{urn:schemas-microsoft-com:vml}'
R_PT = mau.RONG_CHU_MM / 25.4 * 72
GIAN_CHU = 1.0                              # giãn dòng của chữ khi cần gọn trang (dòng kẻ vẫn theo mẫu 1,15)
HINH_NHO_NHAT, HINH_TO_NHAT = 0.65, 0.9     # hình nổi được thu trong khoảng này
BIEU_TUONG_PT = 32                          # hình nổi nhỏ hơn chừng này nằm ngoài lề trái = biểu tượng trang trí

NHAN_CAU = re.compile(r'^\s*((?:Câu|CÂU|Bài|Ví dụ|VÍ DỤ|VD|Minh họa|Minh hoạ)\s*\d+\s*\*?)\s*([:.)])?\s*')
LA_VD = re.compile(r'^(?:Ví dụ|VÍ DỤ|VD|Minh h)')
NHAN_Y = re.compile(r'^\s*([a-d])\s*[.)]\s*')
LA_PA = re.compile(r'^\s*[A-D]\s*\.')
NGUON = re.compile(r'^\((?:[A-ZĐ]{2,6}\s?){1,4}\d*\)\s*:?\s*')
TIEU_MUC = re.compile(r'^\s*((?:DẠNG|Dạng)\s*\d+\s*[:.]|(?:PHẦN|Phần)\s+[IVX\d]+\s*[:.])\s*')
CHU_Y = re.compile(r'^\s*(?:Chú ý|Lưu ý|Nhận xét|Ghi nhớ|Mẹo\s*\d*|BÀI TOÁN|Bài toán|Phương pháp(?: giải)?)\s*\d*\s*:')
TEN_BAI = re.compile(r'^(?:BÀI|CHỦ ĐỀ|CHUYÊN ĐỀ|CHƯƠNG|Bài|Chủ đề|Chuyên đề|Chương)\s*\d+[.:]?$')
TEN_BAI_DU = re.compile(r'^\s*(?:BÀI|CHỦ ĐỀ|CHUYÊN ĐỀ|CHƯƠNG)\s*\d+\s*[.:]?\s+\S')
LA_MA = re.compile(r'^[IVX]{1,5}$')


# ── bước 1: Word cắt đúng dải trang + in bản gốc ra PDF để đếm dòng kẻ ────────
_CON = MO_WORD + r'''
import json, sys
vao, ra, pdf, a, b = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
kq = {'ok': False, 'loi': '', 'tong': None}
w = d = None
try:
    import pythoncom
    pythoncom.CoInitialize()
    w = mo_word(); w.Visible = False; w.DisplayAlerts = 0
    try: w.AutomationSecurity = 3
    except Exception: pass
    d = w.Documents.Open(vao, ConfirmConversions=False, ReadOnly=False, AddToRecentFiles=False, NoEncodingDialog=True)
    d.Repaginate(); n = int(d.ComputeStatistics(2)); kq['tong'] = n
    a = a or 1; b = min(b or n, n)
    if a > n: raise ValueError('file chi co %d trang' % n)
    if a > 1: d.Bookmarks.Add('TLCATDAU', d.GoTo(1, 1, a))
    if b < n: d.Bookmarks.Add('TLCATCUOI', d.GoTo(1, 1, b + 1))
    d.ExportAsFixedFormat(pdf, 17, False, 0, 3, a, b)
    if a > 1 or b < n: d.SaveAs2(ra, 12, AddToRecentFiles=False)
    kq['ok'] = True
except Exception as e:
    kq['loi'] = repr(e)[:300]
finally:
    try:
        if d is not None: d.Close(0)
    except Exception: pass
    try:
        if w is not None: w.Quit(0)
    except Exception: pass
    print(json.dumps(kq))
'''


_BAN_CAT = 2                                                # đổi cách cắt trang ở _CON thì tăng: bản đã cất hết dùng
_KHO_CAT = os.path.join(tempfile.gettempdir(), 'vatly_cat_trang')


def _kho_cat(nguon: str, trang) -> str:
    """Thư mục cất bản cắt trang của đúng nội dung file + dải trang: chỉnh hình rồi chạy lại khỏi chờ Word cắt lại (~20–40 giây)."""
    with open(nguon, 'rb') as f:
        khoa = hashlib.sha256(f.read() + f'|{trang}|{_BAN_CAT}'.encode()).hexdigest()[:24]
    try:                                                    # bản cất quá 7 ngày thì bỏ
        for x in os.scandir(_KHO_CAT):
            if time.time() - x.stat().st_mtime > 7 * 86400:
                shutil.rmtree(x.path, ignore_errors=True)
    except OSError:
        pass
    return os.path.join(_KHO_CAT, khoa)


def cat_trang(nguon: str, tmp: str, trang=None, thoi_han: int = 180) -> dict:
    """→ {'docx': file để đọc, 'pdf': PDF của đúng dải trang, 'tong': số trang cả file}. Không đụng file nguồn."""
    if os.name != 'nt':
        raise ValueError('Đổi form cần Microsoft Word trên Windows (để cắt đúng trang và đếm dòng kẻ của bản gốc).')
    tmp = os.path.abspath(tmp)                              # Word hiểu đường dẫn có "/" là địa chỉ web
    vao, ra, pdf = (os.path.join(tmp, t) for t in ('vao.docx', 'cat.docx', 'goc.pdf'))
    chep_khong_nen(os.path.abspath(nguon), vao)
    kho = _kho_cat(nguon, trang)
    ghi = os.path.join(kho, 'tong.json')
    try:
        with open(ghi, encoding='utf-8') as f:
            cu = json.load(f)
        if cu['tep'].get('goc.pdf') and all(os.path.getsize(os.path.join(kho, t)) == n for t, n in cu['tep'].items()):
            return {'docx': vao, 'cat': os.path.join(kho, 'cat.docx') if 'cat.docx' in cu['tep'] else None,
                    'pdf': os.path.join(kho, 'goc.pdf'), 'tong': cu['tong']}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass                                                # chưa có, hoặc thiếu / hỏng tệp: cắt lại
    a, b = trang or (0, 0)
    try:
        chu_ra = goi_word(_CON, [vao, ra, pdf, str(a), str(b)], thoi_han)
    except subprocess.TimeoutExpired:
        raise ValueError(f'Word không trả lời sau hai lần, mỗi lần {thoi_han} giây')
    try:
        kq = json.loads(chu_ra.splitlines()[-1])
    except Exception:
        raise ValueError('Không gọi được Word để đọc file: ' + chu_ra[-200:])
    if not kq['ok']:
        raise ValueError('Word báo lỗi khi đọc file: ' + kq['loi'])
    moi = f'{kho}.{os.getpid()}.{time.time_ns()}'
    try:                                                    # không cất được (đầy đĩa…) thì vẫn làm tiếp như thường
        shutil.rmtree(kho, ignore_errors=True)
        os.makedirs(moi)
        tep = {os.path.basename(x): os.path.getsize(x) for x in (ra, pdf) if os.path.exists(x)}
        for t in tep:
            shutil.copyfile(os.path.join(tmp, t), os.path.join(moi, t))
        with open(os.path.join(moi, 'tong.json'), 'w', encoding='utf-8') as f:
            json.dump({'tong': kq['tong'], 'tep': tep}, f)
        os.replace(moi, kho)                                # đổi tên một lần: không ai thấy bản cất dở dang
    except OSError:
        shutil.rmtree(moi, ignore_errors=True)
    return {'docx': vao, 'cat': ra if os.path.exists(ra) else None, 'pdf': pdf, 'tong': kq['tong']}


_KHONG_PHAI_KHOI = {qn('w:' + x) for x in ('sectPr', 'bookmarkStart', 'bookmarkEnd', 'proofErr', 'permStart', 'permEnd',
                                          'commentRangeStart', 'commentRangeEnd')}


def _khoi(body) -> list:
    return [e for e in body if isinstance(e.tag, str) and e.tag not in _KHONG_PHAI_KHOI]


def _khoi_trong_dai(body) -> tuple:
    """(số thứ tự khối đầu, khối cuối + 1) của phần nằm giữa hai dấu cắt TLCATDAU / TLCATCUOI."""
    ds = _khoi(body)

    def tim(ten):
        m = next((x for x in body.iter(qn('w:bookmarkStart')) if x.get(qn('w:name')) == ten), None)
        if m is None:
            return None, False
        goc = m
        while goc.getparent() is not body:
            goc = goc.getparent()
        truoc = False
        for x in goc.iter():
            if x is m:
                break
            truoc = truoc or x.tag in (qn('w:t'), qn('w:object'), qn('w:drawing'), OM + 't')
        while goc is not None and goc not in ds:            # dấu cắt nằm giữa hai khối: tính từ khối đứng sau
            goc = goc.getnext()
        return (ds.index(goc) if goc is not None else len(ds)), truoc
    dau, _ = tim('TLCATDAU')
    cuoi, giua = tim('TLCATCUOI')
    return dau or 0, len(ds) if cuoi is None else cuoi + (1 if giua else 0)


def _dau_khoi(body) -> list:
    return [(e.tag, ''.join(t.text or '' for t in e.iter(qn('w:t')))) for e in _khoi(body)]


# ── đếm dòng kẻ trên PDF gốc (F2) ────────────────────────────────────────────

def dem_dong_ke(pdf: str) -> list:
    """[[nhãn câu đứng trước, số dòng]…] theo thứ tự; hai cụm cách nhau bởi một dòng chữ là hai phần tử."""
    import fitz
    d = fitz.open(pdf)
    ra, nhan, trang = [], '', []
    for p in d:
        manh = []
        for b in p.get_text('dict')['blocks']:
            for l in b.get('lines', []):
                manh.append((l['bbox'][1], l['bbox'][0], ''.join(s['text'] for s in l['spans'])))
        manh.sort()
        hang, nhom = [], []
        for m in manh:
            if nhom and m[0] - nhom[0][0] >= 7:
                hang.append(nhom)
                nhom = []
            nhom.append(m)
        if nhom:
            hang.append(nhom)
        trang.append([(g[0][0] / p.rect.height, ''.join(x[2] for x in sorted(g, key=lambda z: z[1]))) for g in hang])
    d.close()
    lap = {}
    for h in trang:                                         # đầu / chân trang: hàng sát mép, lặp ở nhiều trang
        for y, t in h:
            if y < 0.08 or y > 0.9:
                lap[re.sub(r'\d+', '#', t.strip())] = lap.get(re.sub(r'\d+', '#', t.strip()), 0) + 1
    moi = True
    for h in trang:
        for y, t in h:
            s = re.sub(r'\s', '', t)
            if not s or ((y < 0.08 or y > 0.9) and not s.strip('.…') == '' and
                         (lap.get(re.sub(r'\d+', '#', t.strip()), 0) >= max(2, len(trang) / 2) or re.fullmatch(r'\W*\d+\W*', s))):
                continue
            if not s.strip('.…') and (s.count('.') + 3 * s.count('…')) > 60:
                if moi:
                    ra.append([nhan, 0])
                ra[-1][1] += 1
                moi = False
                continue
            moi = True
            m = NHAN_CAU.match(t) or re.match(r'^\s*(\d+\.\d+)\s', t)
            if m:
                nhan = re.sub(r'\s+', ' ', m.group(1)).strip()
    return ra


# ── hạt chữ: một ký tự / tab / xuống dòng / khối ─────────────────────────────

class Hat:
    __slots__ = ('k', 'v', 'r')

    def __init__(self, k, v, r=()):
        self.k, self.v, self.r = k, v, r


_GIU = ('b', 'i', 'u', 'vertAlign', 'position', 'strike')


def _rpr(rpr, dam_nen=False) -> tuple:
    m = {}
    for c in rpr if rpr is not None else ():
        n = c.tag.split('}')[1]
        if n in _GIU:
            m[n] = c.get(qn('w:val')) or '1'
        elif n == 'rFonts' and re.match(r'symbol|wingdings|webdings|mt extra', c.get(qn('w:ascii')) or '', re.I):
            m['font'] = c.get(qn('w:ascii'))
    if dam_nen and 'b' not in m:
        m['b'] = '1'
    for n in ('b', 'i', 'strike'):
        if m.get(n) in ('0', 'false'):
            m.pop(n)
    if m.get('u') == 'none':
        m.pop('u')
    return tuple(sorted(m.items()))


def dam(x) -> bool:
    return any(k == 'b' for k, _ in x.r)


def tx(h) -> str:
    return ''.join(x.v if x.k == 'c' else '\t' if x.k == 'tab' else '\n' if x.k == 'br' else '\ufffc' for x in h)


def got(h) -> list:
    a, b = 0, len(h)
    trang = lambda x: x.k in ('tab', 'br') or (x.k == 'c' and x.v in ' \u00a0\u2002\u2003')
    while a < b and trang(h[a]):
        a += 1
    while b > a and trang(h[b - 1]):
        b -= 1
    return h[a:b]


def _mot_cach(h) -> list:
    ra = []
    for x in h:
        if x.k == 'c' and x.v in ' \u00a0' and ra and ra[-1].k == 'c' and ra[-1].v in ' \u00a0':
            continue
        ra.append(x)
    return ra


def _co(x) -> tuple:
    """(rộng, cao) pt của một khối."""
    e = x.v.find('.//' + WP + 'extent')
    if e is not None:
        return int(e.get('cx')) / 12700, int(e.get('cy')) / 12700
    s = x.v.find('.//' + VS + 'shape')
    if s is not None:
        so = lambda n: next((float(m.group(1)) * {'in': 72, 'cm': 28.35}.get(m.group(2), 1)
                             for m in [re.search(n + r':([\d.]+)(pt|in|cm)?', s.get('style') or '')] if m), 0.0)
        return so('width'), so('height')
    return 0.0, 0.0


_FONT = {}


def rong(h) -> float:
    """Bề rộng (pt) của chuỗi hạt ở Times New Roman 12."""
    w = 0.0
    for x in h:
        if x.k == 'c':
            f = _FONT.get(dam(x))
            if f is None:
                try:
                    from PIL import ImageFont
                    f = ImageFont.truetype(r'C:\Windows\Fonts\%s.ttf' % ('timesbd' if dam(x) else 'times'), 200)
                except Exception:
                    f = False
                _FONT[dam(x)] = f
            w += (f.getlength(x.v) / 200 * 12 if f else 5.6) * (0.65 if any(k == 'vertAlign' for k, _ in x.r) else 1)
        elif x.k == 'el':
            w += _co(x)[0]
        elif x.k == 'x':
            w += 6.6 * sum(len(t.text or '') for t in x.v.iter(OM + 't'))
    return w


def _neo(x):
    return x.v.find('.//' + WP + 'anchor') if x.k == 'el' else None


def _bo_neo(h) -> list:
    return [x for x in h if _neo(x) is None]


def _co_anh(x) -> bool:
    return x.v.find('.//' + DA + 'blip') is not None or x.v.find('.//' + VS + 'imagedata') is not None


def _duoi_tab(h) -> bool:
    """Đoạn KẾT THÚC bằng tab: chỗ Word kéo hàng chấm tới lề. Có khai báo tab chấm mà không gõ tab thì không có hàng chấm."""
    for x in reversed(h):
        if x.k == 'tab':
            return True
        if x.k != 'br' and not (x.k == 'c' and x.v in ' \u00a0'):
            return False
    return False


def _la_hinh(x) -> bool:
    return x.k == 'el' and x.v.tag in (qn('w:drawing'), MC + 'AlternateContent', qn('w:pict'))


def _chu_khung(x) -> list:
    """Chữ của khối CHỈ có khung chữ (đề mục vẽ bằng shape); khối có ảnh bên trong → [] (là hình)."""
    goc = x.v.find(MC + 'Choice') if x.k == 'el' and x.v.tag == MC + 'AlternateContent' else x.v if x.k == 'el' else None
    if goc is None or goc.find('.//' + DA + 'blip') is not None:
        return []
    ra = [''.join(t.text or '' for t in k.iter(qn('w:t'))).strip() for k in goc.iter(qn('w:txbxContent'))]
    ra = [t for t in ra if t]
    return ra if ra and _co(x)[1] <= 48 and len(''.join(ra)) >= 4 else []


def _lech_len(x) -> bool:
    """Hình nổi đặt cao hơn đoạn neo của nó từ 20 pt trở lên."""
    a = _neo(x)
    v = a.find(WP + 'positionV') if a is not None else None
    o = v.find(WP + 'posOffset') if v is not None else None
    return o is not None and v.get('relativeFrom') in ('paragraph', 'line') and int(o.text or 0) < -20 * 12700


def _nhan_gon(s: str) -> str:
    """"PHẦN I Câu 05" → "câu 5": để Thầy gõ nhãn ngắn vẫn khớp."""
    m = re.search(r'((?:câu|bài|ví dụ|vd|minh h(?:ọa|oạ))\s*0*\d+)\s*\*?$', s.strip(), re.I)
    return re.sub(r'\s*0*(\d+)$', r' \1', (m.group(1) if m else s).lower().replace('hoạ', 'họa'))


def _vien_rong(x) -> bool:
    """Hình vẽ của Word chỉ là một khung chữ nhật, không có chữ, không có ảnh bên trong."""
    goc = x.v.find(MC + 'Choice') if x.v.tag == MC + 'AlternateContent' else x.v
    g = goc.find('.//' + DA + 'graphicData') if goc is not None else None
    if g is None or not (g.get('uri') or '').endswith('wordprocessingShape') or g.find('.//' + DA + 'blip') is not None:
        return False
    k = g.find('.//' + DA + 'prstGeom')
    return k is not None and re.match(r'(?:round|snip)?\d?(?:Same|Diag|Round)*Rect|rect|flowChart|plaque|bevel|frame', k.get('prst') or '') is not None and \
        not ''.join(t.text or '' for t in g.iter(qn('w:t'))).strip()


# ── bộ dựng ──────────────────────────────────────────────────────────────────

class _Dung:
    def __init__(self, duong, ke_goc, khoi, tieu_de=None, gian=GIAN_CHU, hinh=None, dong=None, ban_cat=None):
        """ban_cat = bản Word lưu lại, có hai dấu cắt trang (F7); None = cả file, hoặc dấu cắt nằm ngay trong `duong`."""
        self.d = d = docx.Document(duong)
        dai = None
        if ban_cat and os.path.abspath(ban_cat) != os.path.abspath(duong):
            bc = docx.Document(ban_cat).element.body
            if _dau_khoi(bc) == _dau_khoi(d.element.body):
                dai = _khoi_trong_dai(bc)
            else:                                           # Word đổi cấu trúc khi lưu: đành đọc bản Word lưu lại
                self.d = d = docx.Document(ban_cat)
        if any(s.name == mau.K_CAU for s in d.styles):
            raise ValueError('File này đã theo mẫu Lớp lý Thầy Tài rồi, không cần đổi form.')
        self.body = d.element.body
        self.sect = self.body.find(qn('w:sectPr'))
        a, b = dai or _khoi_trong_dai(self.body)
        ds = _khoi(self.body)
        self.nguon, self.so = ds[a:b], _SoTuDong(d.part)
        self.kieu_so = {}
        for x in d.styles.element.findall(qn('w:style')):   # kiểu đoạn → (đánh số của kiểu, kiểu cha)
            cha = x.find(qn('w:basedOn'))
            self.kieu_so[x.get(qn('w:styleId'))] = (x.find(qn('w:pPr') + '/' + qn('w:numPr')), cha.get(qn('w:val')) if cha is not None else None)
        for e in ds[:a]:                                    # danh sách đánh số tự động đếm tiếp từ các trang trước
            for p in e.iter(qn('w:p')):
                self._so_dau(p)
        self.ke_goc, self.tieu_de = ke_goc, tieu_de
        self.ep_hinh, self.ep_dong = dict(hinh or {}), dict(dong or {})
        self.da_bo, self.ghi_chu, self.cum_ke, self.da_ep, self.ma_bo = [], [], [], set(), []
        from .soat_form import dau_van_nguon
        self.dau = dau_van_nguon(d, self.nguon)              # chụp nội dung TRƯỚC khi đụng vào
        for e in list(self.body):
            if e is not self.sect:
                self.body.remove(e)
        for x in list(self.sect):
            if x.tag.split('}')[1] in ('headerReference', 'footerReference', 'titlePg', 'pgNumType', 'pgBorders', 'docGrid', 'cols', 'type'):
                self.sect.remove(x)
        for x in d.settings.element.findall(qn('w:evenAndOddHeaders')):
            d.settings.element.remove(x)
        s = khung.dat_trang(d)
        d.styles['Normal'].paragraph_format.line_spacing = gian
        for k in (mau.K_PHUONG_AN, mau.K_Y):
            d.styles[k].paragraph_format.space_before = Pt(0.5)
        khung.dau_trang(d, s, khoi)
        khung.chan_trang(d, s)
        self.gian, self.B = gian, _But(d, None)
        self.nhan = self.phan = ''
        self.trong_cau = self.la_mcq = self.co_ten = False
        self.no_dap_an = 0
        self.bot = self.thua = 0.0

    # ── đọc: khối Word → danh sách mục phẳng ─────────────────────────────────
    def _so_dau(self, p) -> str:
        """Số tự động của đoạn ("3.", "a)", "•"); '' = không đánh số. Đánh số có thể nằm ở kiểu đoạn chứ không ở chính đoạn."""
        num, st = p.find(qn('w:pPr') + '/' + qn('w:numPr')), p.find(qn('w:pPr') + '/' + qn('w:pStyle'))
        ma, tu_kieu, dem = st.get(qn('w:val')) if st is not None else None, num is None, 0
        while num is None and ma in self.kieu_so and dem < 12:
            num, cha = self.kieu_so[ma]
            ma, dem = (ma if num is not None else cha), dem + 1
        nid = num.find(qn('w:numId')) if num is not None else None
        if nid is None:
            return ''
        nid, lv = nid.get(qn('w:val')), num.find(qn('w:ilvl'))
        r = self.so.tiep(nid, int(lv.get(qn('w:val')) or 0) if lv is not None else self.so.cap_theo_kieu(nid, ma) if tu_kieu else 0)
        return r[0] if r and r[0] else ''

    def _hat(self, p, dam_nen=False, nen='') -> list:
        out = []
        so = self._so_dau(p)
        if so:
            nhan = '▪' if so == '•' else so
            out += [Hat('c', c, (('b', '1'),) if nhan != '▪' else ()) for c in nhan + ' ']
        for c in p:
            if c.tag in (qn('w:hyperlink'), qn('w:smartTag'), qn('w:ins')):
                rs = list(c)
            else:
                rs = [c]
            for r_ in rs:
                if r_.tag == qn('w:r'):
                    self._run(r_, out, dam_nen, nen)
                elif r_.tag.startswith(OM):
                    o = copy.deepcopy(r_)
                    for rp in o.iter(qn('w:rPr')):
                        for y in list(rp):
                            if y.tag.split('}')[1] in ('color', 'sz', 'szCs', 'highlight', 'shd'):
                                rp.remove(y)
                    out.append(Hat('x', o))
        return out

    def _run(self, r_, out, dam_nen, nen):
        rp = r_.find(qn('w:rPr'))
        r = _rpr(rp, dam_nen)
        if rp is not None:                                  # chữ rác: ẩn, cỡ ≤ 4 pt, hoặc trùng màu nền ô
            sz, mau_chu = rp.find(qn('w:sz')), rp.find(qn('w:color'))
            chu_ = ''.join(t.text or '' for t in r_.iter(qn('w:t'))).strip()
            an = rp.find(qn('w:vanish'))
            an = an is not None and (an.get(qn('w:val')) or '1') not in ('0', 'false', 'off')
            if chu_ and (an or (sz is not None and int(sz.get(qn('w:val')) or 24) <= 8) or
                         (nen not in ('', 'AUTO') and mau_chu is not None and (mau_chu.get(qn('w:val')) or '').upper() == nen)):
                self.da_bo.append(('chữ rác không nhìn thấy', chu_))
                return
        for x in r_:
            t = x.tag
            if t == qn('w:t'):
                out += [Hat('c', ch, r) for ch in (x.text or '')]
            elif t in (qn('w:tab'), qn('w:br')):
                if x.get(qn('w:type')) not in ('page', 'column'):
                    out.append(Hat('tab' if t == qn('w:tab') else 'br', None, r))
            elif t == qn('w:noBreakHyphen'):
                out.append(Hat('c', '\u2011', r))
            elif t in (qn('w:object'), qn('w:drawing'), qn('w:pict'), qn('w:sym'), MC + 'AlternateContent'):
                out.append(Hat('el', copy.deepcopy(x), r))

    def _muc_doan(self, p, dam_nen=False, trong_khung=False) -> list:
        h = self._hat(p, dam_nen)
        co_dan = any(t.get(qn('w:leader')) in ('dot', 'middleDot', 'underscore') for t in p.iterfind(qn('w:pPr') + '/' + qn('w:tabs') + '/' + qn('w:tab')))
        co_tab = any(x.k == 'tab' for x in h)
        dan = co_dan and _duoi_tab(h)
        shd = p.find(qn('w:pPr') + '/' + qn('w:shd'))
        nen = shd is not None and (shd.get(qn('w:fill')) or '').upper() not in ('', 'AUTO', 'FFFFFF')
        t = tx(h).strip()
        if not t:
            return [{'k': 'ke' if co_dan and co_tab else 'trong'}]
        if not t.strip('.…_ \t') and len(t) >= 25:
            return [{'k': 'ke'}]
        if not trong_khung:
            return [{'k': 'p', 'h': h, 'dan': dan, 'nen': nen}]
        ra, cur = [], []                                    # trong khung ví dụ: Shift+Enter là một dòng riêng
        for x in h:
            if x.k == 'br':
                ra.append(cur)
                cur = []
            else:
                cur.append(x)
        return [{'k': 'p', 'h': g, 'dan': co_dan and _duoi_tab(g), 'nen': False} for g in ra + [cur] if got(g)]

    def _doc(self) -> list:
        M = []
        for e in self.nguon:
            if e.tag == qn('w:p'):
                M += self._muc_doan(e)
            elif e.tag == qn('w:tbl'):
                M += self._muc_bang(e)
            elif e.tag == qn('w:sdt'):
                for p in e.iter(qn('w:p')):
                    M += self._muc_doan(p)
        return M

    def _muc_bang(self, t) -> list:
        hang = [r.findall(qn('w:tc')) for r in t.findall(qn('w:tr'))]
        chu_o = lambda c: ''.join(x.text or '' for x in c.iter(qn('w:t'))).strip()
        if len(hang) == 1 and len(hang[0]) == 1:
            c = hang[0][0]
            if NHAN_CAU.match(chu_o(c)):                    # khung một ô chứa "Minh họa n": trải thành các dòng của câu
                co_kieu = t.find(qn('w:tblPr') + '/' + qn('w:tblStyle')) is not None
                ra = [m for p in c.findall(qn('w:p')) for m in self._muc_doan(p, co_kieu, True)]
                while ra and ra[0]['k'] == 'trong':
                    ra.pop(0)
                if len(ra) > 1 and ra[0]['k'] == ra[1]['k'] == 'p' and re.fullmatch(
                        r'\s*' + NHAN_CAU.pattern[4:] + r'(?:\([^)]*\)\s*:?\s*)?', tx(_bo_neo(ra[0]['h']))):
                    ra[0]['h'] = got(ra[0]['h']) + [Hat('c', ' ')] + ra[1]['h']     # nhãn đứng riêng một dòng: nối với đề
                    ra.pop(1)
                return ra
        cot0 = [chu_o(r[0]) if r else '' for r in hang]
        if re.match(r'Đáp án\s*:?$', cot0[0] if cot0 else '') and len(hang) == 1 and len(hang[0]) >= 3:
            return [{'k': 'o_dap_an', 'troi': t.find(qn('w:tblPr') + '/' + qn('w:tblpPr')) is not None}]
        dau = [chu_o(c) for c in hang[0]] if hang else []
        ds = {x.lower() for x in dau[1:]} & {'đúng', 'sai', 'đ', 's'}
        y_cot = sum(1 for x in cot0 if re.match(r'^[a-d]\s*[.)]?(\s|$)', x))
        if ds and y_cot >= 2 or (y_cot >= 3 and y_cot == len(hang) and len(hang[0]) == 1):
            return [{'k': 'ds', 'hang': hang, 'o': bool(ds)}]
        return [{'k': 'bang', 't': t}]

    def _tra(self, ep: dict, bo=False):
        """Số Thầy ép cho câu đang mở: khớp nhãn đủ, không thì khớp nhãn ngắn ("Câu 5" cho "PHẦN I Câu 5")."""
        k = self.nhan if self.nhan in ep else next((x for x in ep if self.nhan and _nhan_gon(x) == _nhan_gon(self.nhan) and
                                                   not re.search(r'phần', x, re.I)), None)
        if k is None:
            return None
        self.da_ep.add(k)
        return ep.pop(k) if bo else ep[k]

    # ── ghi chữ ──────────────────────────────────────────────────────────────
    def ghi(self, p, h, mau_chu=None, ep=0):
        h, i = _mot_cach(h), 0
        while i < len(h):
            x = h[i]
            if x.k == 'x':
                p._p.append(x.v)
                i += 1
                continue
            m, run = dict(x.r), p.add_run()
            if 'b' in m:
                run.bold = True
            if 'i' in m:
                run.italic = True
            rpr = run._r.get_or_add_rPr()
            if 'font' in m:
                chen(rpr, el('rFonts', ascii=m['font'], hAnsi=m['font']), _RPR)
            for n in ('strike', 'u', 'vertAlign', 'position'):
                if n in m:
                    chen(rpr, el(n, val=m[n]), _RPR)
            if mau_chu:
                chu(run, mau_chu=mau_chu)
            if ep:
                chen(rpr, el('spacing', val=ep), _RPR)
            if x.k == 'c':
                j = i
                while j < len(h) and h[j].k == 'c' and h[j].r == x.r:
                    j += 1
                t = OxmlElement('w:t')
                t.text = ''.join(y.v for y in h[i:j])
                t.set(qn('xml:space'), 'preserve')
                run._r.append(t)
                i = j
            else:
                run._r.append(x.v if x.k == 'el' else OxmlElement('w:tab' if x.k == 'tab' else 'w:br'))
                i += 1

    # ── hình ─────────────────────────────────────────────────────────────────
    @staticmethod
    def _co_gian(x, k):
        g = x.v.find('.//' + DA + 'graphicData')
        if g is None or not len(g) or k == 1:
            return
        if 'picture' in g.get('uri'):
            xf = g[0].find('.//' + DA + 'xfrm/' + DA + 'ext')
        elif 'wordprocessingGroup' in g.get('uri'):
            xf = next(g[0].iter(DA + 'xfrm')).find(DA + 'ext')
        else:
            return
        for e in [*x.v.iter(WP + 'extent')] + ([xf] if xf is not None else []):
            for a in ('cx', 'cy'):
                e.set(a, str(round(int(e.get(a)) * k)))

    def _dat_neo(self, x, k, canh='right', y=3.0):
        self._co_gian(x, k)
        for a in x.v.iter(WP + 'anchor'):
            for ten, rel in (('positionH', 'margin' if canh == 'right' else 'column'), ('positionV', 'paragraph')):
                o = a.find(WP + ten)
                for c in list(o):
                    o.remove(c)
                o.set('relativeFrom', rel)
                c = OxmlElement('wp:align' if ten == 'positionH' else 'wp:posOffset')
                c.text = canh if ten == 'positionH' else str(round(y * 12700))
                o.append(c)
            w = next((c for c in a if 'wrap' in c.tag), None)
            q = OxmlElement('wp:wrapSquare')
            q.set('wrapText', 'bothSides')
            if w is not None:
                w.addprevious(q)
                a.remove(w)
            a.set('behindDoc', '0')
            for s, v in (('distL', 7), ('distR', 7), ('distT', 0), ('distB', 2)):
                a.set(s, str(v * 12700))
        for f in x.v.findall(MC + 'Fallback') if x.v.tag == MC + 'AlternateContent' else ():
            x.v.remove(f)

    def _tach_neo(self, h) -> tuple:
        """(hình nổi thật, phần còn lại). Biểu tượng trang trí ngoài lề trái: bỏ, có ghi lại (F4)."""
        neo, con = [], []
        for x in h:
            a = _neo(x)
            if a is None:
                con.append(x)
                continue
            w, c = _co(x)
            o = a.find(WP + 'positionH/' + WP + 'posOffset')
            if w <= BIEU_TUONG_PT and c <= BIEU_TUONG_PT and o is not None and int(o.text or 0) < 0:
                self.da_bo.append(('biểu tượng trang trí ngoài lề', x.v))
                continue
            neo.append(x)
        ma = [self._ma_anh(x) for x in neo]
        for x, m in zip(list(neo), ma):
            ly = 'khung trang trí lặp lại' if m and ma.count(m) >= 3 else '' if len(ma) < 2 else \
                'biểu tượng trang trí nằm chung với hình khác' if max(_co(x)) <= 1.2 * BIEU_TUONG_PT else \
                'khung rỗng bao quanh hình khác' if _vien_rong(x) or self._khung_rong(m) else ''
            if ly:                                          # khung, biểu tượng vẽ làm viền cho chữ và hình khác
                self.da_bo.append((ly, x.v))
                neo.remove(x)
        return neo, con

    def _khung_rong(self, ma) -> bool:
        """Ảnh chỉ có viền, bên trong một màu."""
        try:
            import io
            from PIL import Image
            blob = next(r.target_part.blob for r in self.d.part.rels.values() if not r.is_external and r.target_part.partname == ma)
            a = Image.open(io.BytesIO(blob)).convert('RGBA')
            a = Image.alpha_composite(Image.new('RGBA', a.size, 'white'), a).convert('L')
            w, h = a.size
            thap, cao_ = a.crop((round(w * .12), round(h * .15), round(w * .88), round(h * .85))).getextrema()
            return cao_ - thap < 12
        except Exception:
            return False

    def _ma_anh(self, x):
        b = [y.get(qn('r:embed')) for y in x.v.iter(DA + 'blip')]
        return self.d.part.rels[b[0]].target_part.partname if len(b) == 1 and b[0] in self.d.part.rels else None

    def _cao(self, muc: list, hep: float) -> float:
        """Chiều cao ước lượng (pt) của các mục chữ khi bề ngang bị hình chiếm `hep` pt."""
        cao = 0.0
        for h in muc:
            h = [x for x in h if _neo(x) is None]
            ct = max([_co(x)[1] for x in h if x.k == 'el'] or [0])
            cao += max(1, -(-rong(h) // max(120, R_PT - 20 - hep))) * max(13.8 * self.gian, min(ct, 40) + 1)
        return cao

    def _dat_hinh_cau(self, neo, muc) -> float:
        """Chọn tỉ lệ để hình không cao hơn phần chữ bên cạnh; trả phần còn thừa phải đệm trước dòng kẻ."""
        if not neo:
            return 0.0
        w, c = max(_co(x)[0] for x in neo), max(_co(x)[1] for x in neo)
        k = self._tra(self.ep_hinh)
        if k is None:
            k = min(HINH_TO_NHAT, 0.42 * R_PT / w if w else 1)
            while k > HINH_NHO_NHAT and c * k + 5 > self._cao(muc, w * k + 9):
                k -= 0.05
            k = max(k, HINH_NHO_NHAT) if 0.42 * R_PT >= w * HINH_NHO_NHAT else k
        for x in neo:
            self._dat_neo(x, k)
        self.bot = w * k + 9
        return max(0.0, c * k + 6 - self._cao(muc, w * k + 9))

    # ── các khối của mẫu ─────────────────────────────────────────────────────
    def _het_vd(self):
        self.B.vd = self.trong_cau = self.la_mcq = False
        self.bot, self.nhan = 0.0, ''

    def _ten_bai(self, t):
        self._het_vd()
        p = self.B.doan(mau.K_TIEU_DE)
        p.add_run(t)
        if not self.co_ten:
            p = self.B.doan(mau.K_HO_TEN)
            for a in ('Họ và tên:', ' Lớp:'):
                p.add_run(a)
                chu(p.add_run('\t'), mau_chu=mau.MUTED)
        self.co_ten = True

    def _muc(self, ten, so=None):
        self._het_vd()
        if so:
            self.B.muc_lon(so, ten)
            return
        p = self.B.doan(mau.K_MUC_LON)
        chu(p.add_run(ten), gian=0.4)
        chen(p.runs[0]._r.get_or_add_rPr(), el('caps'), _RPR)

    def _van(self, h, mau_dau=None, dan=False, truoc=1.5):
        neo, h = self._tach_neo(h)
        h = got(h)
        p = self.B.doan(mau.K_VAN_BAN)
        p.paragraph_format.space_before = Pt(3 if mau_dau else truoc)
        t, hep = tx(h), 0.0
        for x in neo:
            k = min(0.85, 0.42 * R_PT / max(1, _co(x)[0]))
            hep = max(hep, _co(x)[0] * k + 9)
            self._dat_neo(x, k)
            self.ghi(p, [x])
        if t.startswith('▪'):
            p.paragraph_format.left_indent = Pt(18)
        if dan:                                             # "Trong đó: ……": hàng chấm tới lề phải, hoặc tới mép hình
            p.alignment = AL.LEFT
            p.paragraph_format.tab_stops.add_tab_stop(Pt(R_PT - hep), TA.RIGHT, TL.DOTS)
            h = [Hat('c', ' ', x.r) if x.k == 'tab' else x for x in h] + [Hat('tab', None)]
        elif '…' * 8 in t or any(x.k == 'tab' for x in h):
            p.alignment = AL.LEFT
            g = []
            for x in h:
                if not (x.k == 'tab' and g and g[-1].k == 'tab'):
                    g.append(x)
            h, vt = g, [i for i, x in enumerate(g) if x.k == 'tab']
            if len(vt) == 1 and rong(h[:vt[0]]) + rong(h[vt[0] + 1:]) + 24 > R_PT - hep:
                h[vt[0]] = Hat('br', None)                  # hai vế không vừa một dòng: xuống dòng, không dồn chữ
            else:
                for i in range(1, len(vt) + 1):
                    p.paragraph_format.tab_stops.add_tab_stop(Pt((R_PT - hep) * i / (len(vt) + 1)))
        i = t.index(':') + 1 if mau_dau and ':' in t else 0
        self.ghi(p, h[:i], mau_chu=mau_dau)
        self.ghi(p, h[i:])
        return p

    def _mo_cau(self, h, sau=()):
        """Mở một câu / ví dụ: đặt hình nổi của nó (thu vừa chiều cao đề) rồi ghi dòng đầu."""
        neo, con = self._tach_neo(h)
        con = got(con)
        ten = re.sub(r'\s+', ' ', NHAN_CAU.match(tx(con)).group(1)).strip().rstrip('*').strip()
        self.bot = 0.0
        self.nhan = (self.phan + ' ' if self.phan and not LA_VD.match(ten) else '') + ten
        self.thua = self._dat_hinh_cau(neo, [con, *sau])
        self._cau(con, neo)

    def _ep(self, h, hep, them=0.0) -> int:
        """Dòng cuối chỉ lẻ một hai chữ → ép khít chữ 0,15 pt để bớt được một dòng."""
        w, r = rong(h) + them, max(120, R_PT - hep)
        return -3 if w > r and 0 < w % r < 0.13 * len(h) else 0

    def _cau(self, h, neo=()):
        t = tx(h)
        m = NHAN_CAU.match(t)
        ten = re.sub(r'\s+', ' ', m.group(1)).strip()
        vd = bool(LA_VD.match(ten))
        self.B.vd, self.trong_cau, self.la_mcq = vd, True, False
        self.nhan = (self.phan + ' ' if self.phan and not vd else '') + ten.rstrip('*').strip()
        p = self.B.doan(mau.K_CAU, dau_khung=True)
        for x in neo:
            self.ghi(p, [x])
        sau, mau_nhan, them = h[m.end():], mau.AMBT if vd else mau.NAVY, []
        m2 = NGUON.match(tx(sau)) if vd else None
        if m2:
            them, sau = got(sau[:m2.end()]), sau[m2.end():]
            while them and them[-1].v == ':':
                them.pop()
        chu(p.add_run(ten + ('' if them else '.')), dam=True, mau_chu=mau_nhan)
        if them:
            chu(p.add_run(' ' + tx(them) + '.'), dam=True, mau_chu=mau_nhan)
        p.add_run(' ')
        self.ghi(p, got(sau), ep=self._ep(sau, self.bot + (10 if vd else 0), 45 + rong(them)))
        while self.no_dap_an:
            self.B.o_dap_an()
            self.no_dap_an -= 1

    def _de(self, h):
        neo, h = self._tach_neo(h)
        for x in neo:
            self._dat_neo(x, 0.8)
        h, p = got(h), self.B.doan(mau.K_DE)
        self.ghi(p, neo)
        m = re.match(r'\d+\.\d+', tx(h)) if self.B.vd else None
        if m:
            chu(p.add_run(m.group(0)), dam=True, mau_chu=mau.AMBT)
            h = h[m.end():]
        elif not self.B.vd:
            p.paragraph_format.left_indent = Pt(mau.THUT_PA_PT)
        self.ghi(p, h)

    def _y(self, h, o=False, nhan=None, bot=0.0) -> float:
        neo, h = self._tach_neo(h)
        for x in neo:
            self._dat_neo(x, min(0.8, 0.3 * R_PT / max(1, _co(x)[0])))
        bot = max([bot] + [_co(x)[0] + 9 for x in neo])
        h = got(h)
        m = NHAN_Y.match(tx(h))
        if m:
            nhan, h = m.group(1), h[m.end():]
        p = self.B.doan(mau.K_Y)
        self.ghi(p, neo)
        chu(p.add_run(nhan + ')'), dam=True)
        p.add_run(' ')
        m2 = re.search(r'\t+\s*([a-d])\s*[.)]\s*', tx(h))
        if m2:                                              # hai ý trên một dòng
            self.ghi(p, got(h[:m2.start()]))
            p.paragraph_format.tab_stops.add_tab_stop(Pt(R_PT / 2.6))
            p.add_run('\t')
            chu(p.add_run(m2.group(1) + ')'), dam=True)
            p.add_run(' ')
            self.ghi(p, got(h[m2.end():]))
            return bot
        thua = R_PT - bot - 23 - rong(h) - 54
        self.ghi(p, [Hat('c', ' ', x.r) if x.k == 'tab' else x for x in h], ep=-5 if o and 0 <= thua < 9 else 0)
        if o:
            if bot:                                         # cạnh hình: ô Đ / S dừng trước mép hình, không bị hình che
                tb = OxmlElement('w:tabs')
                tb.append(el('tab', val='right', pos=round((R_PT - bot - 3) * 20)))
                tb.append(el('tab', val='clear', pos=round(R_PT * 20)))
                chen(p._p.get_or_add_pPr(), tb, _PPR)
            p.add_run('\t')
            for c in ('\u00a0Đ\u00a0\u00a0\u00a0', '\u00a0S'):
                chu(p.add_run(mau.O_VUONG), co=mau.CO_O_VUONG, mau_chu=mau.MUTED, phong=mau.PHONG_O)
                chu(p.add_run(c), co=mau.CO_O, mau_chu=mau.MUTED)
        return bot

    def _phuong_an(self, ds):
        h, neo = [], []
        for x in ds:
            n_, con = self._tach_neo(x)
            neo += n_
            h += [Hat('tab', None)] + con
        t = tx(h)
        vt = [m.start(1) for m in re.finditer(r'(?:^|[\t\n \u00a0])([A-D])(?=\s*\.)', t)]
        vt = [v for v in vt if dam(h[v]) or v == 0 or t[v - 1] in '\t\n']
        seg = [got(h[a:b]) for a, b in zip(vt, vt[1:] + [len(h)])]
        if got(h[:vt[0]] if vt else h):                     # chữ đứng trước nhãn đầu tiên: ghi ra như đề, không bỏ
            self._de(h[:vt[0]] if vt else h)
        k = self._tra(self.ep_hinh) or 0.8
        for x in neo:
            self._dat_neo(x, k)
            self.bot = max(self.bot, _co(x)[0] + 9)
        if not seg:
            if neo:
                self.ghi(self.B.doan(mau.K_DE), neo)
            return
        ky = ''.join(g[0].v for g in seg)
        if ky != 'ABCD':
            self.ghi_chu.append(f'{self.nhan}: nhãn phương án của file gốc là {", ".join(ky) or "không rõ"} — giữ nguyên, Thầy xem lại')
        moi = []
        for g in seg:
            m = re.match(r'[A-D]\s*\.\s*', tx(g))
            moi.append((g[0].v + '.', [Hat('c', ' ', x.r) if x.k == 'tab' else x for x in got(g[m.end():])]))
        thut = mau.THUT_PA_PT + (khung.thut_thanh() if self.B.vd else 0)
        w = R_PT - thut - self.bot
        mx = max([rong(r) for _, r in moi] or [0]) + 17
        n = 4 if mx <= w / 4 - 3 else 2 if mx <= w / 2 - 3 else 1
        for s in range(0, len(moi), n):
            p = self.B.doan(mau.K_PHUONG_AN)
            if not s:
                for x in neo:
                    self.ghi(p, [x])
            for k in range(1, n):
                p.paragraph_format.tab_stops.add_tab_stop(Pt(thut + k * w / n))
            for k in range(s, min(s + n, len(moi))):
                if k > s:
                    p.add_run('\t')
                chu(p.add_run(moi[k][0]), dam=True)
                p.add_run(' ')
                self.ghi(p, moi[k][1])
        self.la_mcq = True

    def _hinh(self, h):
        w = sum(_co(x)[0] for x in h if x.k == 'el')
        k = min(0.92, (R_PT - 30) / w if w else 1)
        for x in h:
            if x.k == 'el':
                self._co_gian(x, k)
        p = self.B.doan(mau.K_HINH)
        self.ghi(p, got(h))

    def _bang_ds(self, m):
        bot = 0.0
        for r in m['hang']:
            o = [[g for g in (self._hat(p) for p in c.findall(qn('w:p'))) if got(g)] for c in r]
            t0 = tx(got(_bo_neo(o[0][0]))).strip() if o and o[0] else ''
            if any(tx(got(g)).strip() in ('Nội dung', 'Phát biểu', 'Mệnh đề', 'Nhận định') for c in o for g in c):
                continue
            noi = lambda c: [y for i, g in enumerate(c) for y in ([Hat('c', ' ')] if i else []) + g]
            if NHAN_CAU.match(t0):
                self._mo_cau(noi(o[0]))
            elif re.fullmatch(r'[a-d]\s*[.)]?', t0) and len(o) > 1:
                bot = self._y(noi(o[1]), m['o'], t0[0], bot)
            elif t0:
                bot = self._y(noi(o[0]), m['o'], None, bot) if NHAN_Y.match(t0) else self._de(noi(o[0])) or bot

    def _bang(self, t):
        """Bảng lý thuyết / số liệu: giữ nguyên cấu trúc ô, đổi viền + nền sang màu mẫu, bỏ khoảng hở thừa."""
        self._het_vd()
        t = copy.deepcopy(t)
        pr = t.find(qn('w:tblPr'))
        for x in list(pr):
            if x.tag.split('}')[1] not in ('tblW',):
                pr.remove(x)
        luoi = t.find(qn('w:tblGrid'))
        W = [int(c.get(qn('w:w')) or 0) for c in luoi]
        hang = t.findall(qn('w:tr'))
        for r in hang:                                      # cột phải đủ rộng cho công thức dài nhất nằm trong nó
            tcs = r.findall(qn('w:tc'))
            if len(tcs) != len(W):
                continue
            for i, c in enumerate(tcs):
                ob = [_co(Hat('el', x))[0] for x in c.iter(qn('w:object'))]
                W[i] = max(W[i], round(max(ob or [0]) * 20) + 240)
        tl = min(1.0, (R_PT * 20 - 20) / max(1, sum(W)))
        W = [round(w * tl) for w in W]
        for c, w in zip(luoi, W):
            c.set(qn('w:w'), str(w))
        chen(pr, el('tblW', w=sum(W), type='dxa'), _TBLPR)
        chen(pr, el('jc', val='center'), _TBLPR)
        chen(pr, el('tblLayout', type='fixed'), _TBLPR)
        bd = OxmlElement('w:tblBorders')
        for n in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            bd.append(el(n, val='single', sz=6, space=0, color=mau.AZ))
        chen(pr, bd, _TBLPR)
        cm = OxmlElement('w:tblCellMar')
        for n, w in (('top', 20), ('left', 85), ('bottom', 20), ('right', 85)):
            cm.append(el(n, w=w, type='dxa'))
        chen(pr, cm, _TBLPR)
        for i, r in enumerate(hang):
            for x in r.findall(qn('w:trPr')) + r.findall(qn('w:tblPrEx')):
                r.remove(x)
            trp = OxmlElement('w:trPr')
            trp.append(el('cantSplit'))
            r.insert(0, trp)
            cot = 0
            for c in r.findall(qn('w:tc')):
                cp = c.find(qn('w:tcPr'))
                if cp is None:
                    cp = OxmlElement('w:tcPr')
                    c.insert(0, cp)
                gs = cp.find(qn('w:gridSpan'))
                rong_o = sum(W[cot: cot + int(gs.get(qn('w:val')) if gs is not None else 1)]) or 1000
                cot += int(gs.get(qn('w:val')) if gs is not None else 1)
                shd = cp.find(qn('w:shd'))
                nen = (shd.get(qn('w:fill')) or '').upper() if shd is not None else ''
                for n in ('shd', 'tcBorders', 'cnfStyle', 'tcMar'):
                    for x in cp.findall(qn('w:' + n)):
                        cp.remove(x)
                chen(cp, el('tcW', w=rong_o, type='dxa'), _TCPR)
                if nen not in ('', 'AUTO', 'FFFFFF'):
                    chen(cp, el('shd', val='clear', color='auto', fill=mau.TINT), _TCPR)
                chen(cp, el('vAlign', val='center'), _TCPR)
                self._o_bang(c, rong_o / 20 - 9, nen, i < len(hang) - 1 and (i == 0 or len(hang) <= 8))    # bảng ngắn: không gãy trang

        def khe(giu=False):
            q = self.d.add_paragraph(style='Normal')
            khung._dong_nho(q, 3)
            q.paragraph_format.keep_with_next = giu
        khe(True)
        self.body.insert(list(self.body).index(self.sect), t)
        khe()

    def _o_bang(self, c, rong_o, nen, hang_dau):
        ds = [(p, self._hat(p, nen=nen)) for p in c.findall(qn('w:p'))]
        giu = [p for p, h in ds if got(h)] or [p for p, _ in ds[:1]]
        for p, h in ds:
            jc = p.find(qn('w:pPr') + '/' + qn('w:jc'))
            q = self.d.add_paragraph(style=mau.K_VAN_BAN)
            q.paragraph_format.space_before = Pt(0)
            q.alignment = AL.CENTER if jc is not None and jc.get(qn('w:val')) == 'center' else AL.LEFT
            q.paragraph_format.keep_with_next = hang_dau or None
            if p in giu:
                m = re.search('…{15,}[….]*', tx(h))         # chỗ chấm điền khuyết dài quá bề rộng ô: cắt vừa một dòng
                if m:
                    h = h[:m.start() + max(8, int(rong_o // 13))] + h[m.end():]
                neo, h = self._tach_neo(h)
                for x in neo:
                    self._dat_neo(x, min(0.75, rong_o / max(1, _co(x)[0])), 'left' if got(h) else 'center', 0)
                    self.ghi(q, [x])
                for x in h:
                    if _la_hinh(x):
                        self._co_gian(x, min(0.8, rong_o / max(1, _co(x)[0])))
                        q.alignment, q.paragraph_format.line_spacing = AL.CENTER, 1.0
                self.ghi(q, [Hat('c', ' ', x.r) if x.k == 'tab' else x for x in got(h)])
                p.addprevious(q._p)
            else:
                q._p.getparent().remove(q._p)
            c.remove(p)

    def _ke(self, n):
        for _ in range(n):
            self.B.doan(mau.K_DONG_CHAM)

    def _dem(self, pt):
        if pt >= 3:
            khung._dong_nho(self.B.doan(mau.K_DE), round(pt))

    # ── đi tuần tự ───────────────────────────────────────────────────────────
    def dung(self):
        M = self._doc()
        self._gan_dong_ke(M)
        i = 0
        while i < len(M):
            i = self._mot_muc(M, i)
        if not self.co_ten:                                 # file không có tên bài: đặt ở đầu tài liệu
            cu = list(self.body)
            self._ten_bai(self.tieu_de or 'TÀI LIỆU BÀI TẬP')
            for k, e in enumerate([e for e in self.body if e not in cu]):
                self.body.remove(e)
                self.body.insert(k, e)
        self._xep_hinh_day()
        self._giu_hinh()
        for k in [*self.ep_hinh, *self.ep_dong]:
            if k not in self.da_ep:
                self.ghi_chu.append(f'Không thấy câu "{k}" để chỉnh (hình / dòng kẻ): ghi nhãn đúng như trong tài liệu, vd "PHẦN II Câu 5"')
        from .soat_form import ma_khoi
        self.ma_bo = [m for _, v in self.da_bo if not isinstance(v, str) for m in ma_khoi(self.d.part, v)]
        return self.d

    def _gan_dong_ke(self, M):
        """F2: cụm dòng kẻ thứ k của file Word ↔ cụm thứ k đếm trên PDF gốc; cụm chỉ có đoạn trống = chỗ chừa trắng."""
        i, cum = 0, []
        while i < len(M):
            if M[i]['k'] not in ('ke', 'trong'):
                i += 1
                continue
            j = i
            while j < len(M) and M[j]['k'] in ('ke', 'trong'):
                j += 1
            n = sum(1 for m in M[i:j] if m['k'] == 'ke')
            if n:
                cum.append((i, n))
            for m in M[i + 1: j]:
                m['k'] = 'qua'
            M[i] = {'k': 'cum_ke' if n else 'cum_trong', 'n': n or j - i}
            i = j
        if self.ke_goc is None:
            return
        if len(cum) == len(self.ke_goc):
            for (i, _), (_, n) in zip(cum, self.ke_goc):
                M[i]['n'] = n
        elif cum:
            self.ghi_chu.append(f'Số cụm dòng kẻ đọc trong Word ({len(cum)}) khác bản in ({len(self.ke_goc)}): số dòng kẻ lấy theo '
                                'số đoạn trong Word — phải đối chiếu tay với bản gốc')

    def _mot_muc(self, M, i) -> int:
        m = M[i]
        k = m['k']
        if k == 'cum_ke' or k == 'cum_trong':
            # chừa trắng chỉ tính khi đang ở trong một câu cần làm bài; một đoạn trống là khoảng cách, không phải chỗ làm bài
            n = m['n'] if k == 'cum_ke' else m['n'] if self.trong_cau and not self.la_mcq and 2 <= m['n'] <= 15 else 0
            n = n if (e := self._tra(self.ep_dong, bo=True)) is None else e
            if n:
                self._dem(getattr(self, 'thua', 0))
                self._ke(n)
                self.cum_ke.append((self.nhan, n, k == 'cum_trong'))
                self.bot = 0.0
            self.thua = 0
            return i + 1
        if k == 'qua':
            return i + 1
        if k == 'bang':
            self._bang(m['t'])
            return i + 1
        if k == 'ds':
            self._bang_ds(m)
            return i + 1
        if k == 'o_dap_an':
            if m['troi']:
                self.no_dap_an += 1                         # bảng nổi thuộc về đoạn đứng SAU nó
            else:
                self.B.o_dap_an()
            return i + 1
        return self._doan(M, i)

    def _doan(self, M, i) -> int:
        h = M[i]['h']
        manh = [t for x in h for t in _chu_khung(x)]
        if manh:                                            # đề mục vẽ bằng khung chữ
            h = [x for x in h if not _chu_khung(x)]
            for x in [x for x in h if _la_hinh(x) and (not _co_anh(x) or (
                    _neo(x) is None and _co(x)[1] <= 48 and _co(x)[0] > 0.6 * R_PT))]:
                self.da_bo.append(('nền, nét trang trí của đề mục', x.v))
                h.remove(x)
            bai, so = next((t for t in manh if TEN_BAI.match(t)), None), next((t for t in manh if LA_MA.match(t)), None)
            if bai:
                self._ten_bai(bai.rstrip('.: ') + '. ' + ' '.join(t for t in manh if t != bai))
            elif so:
                self._muc(' '.join(t for t in manh if t != so), so)
            elif '…' in ''.join(manh) or '...' in ''.join(manh):    # chỗ điền khuyết trong khung chú thích: là câu chữ, không phải đề mục
                self._het_vd()
                self._van([Hat('c', c, ()) for c in ' '.join(manh)])
            else:
                self._muc(' '.join(manh))
            if not got(h):
                return i + 1
            if all(_neo(x) is not None or x.k != 'el' for x in got(h)) and not tx(got(h)).strip('\ufffc \t'):
                for j in range(i + 1, len(M)):              # chỉ còn hình nổi: gắn vào đoạn chữ kế tiếp
                    if M[j]['k'] == 'p':
                        M[j]['h'] = [x for x in h if _neo(x) is not None] + M[j]['h']
                        return i + 1
        neo_dau = [x for x in h if _neo(x) is not None]
        chu_ = got([x for x in h if _neo(x) is None])
        t = tx(chu_).strip()
        if not t:
            neo, _ = self._tach_neo(neo_dau)
            if neo and self.trong_cau and all(_lech_len(x) for x in neo):   # hình kéo ngược lên ngang câu phía trên: của câu đó
                self._hinh(neo)
            elif neo:                                       # đoạn chỉ có hình nổi: gắn vào đoạn chữ kế tiếp, không thì in giữa trang
                for j in range(i + 1, len(M)):
                    if M[j]['k'] == 'p':
                        M[j]['h'] = neo + M[j]['h']
                        break
                    if M[j]['k'] not in ('cum_trong', 'qua'):
                        self._hinh(neo)
                        break
                else:                                       # hết tài liệu
                    self._hinh(neo)
            return i + 1
        if not t.strip('\ufffc \t.') and '\ufffc' in t:
            if rong(chu_) <= 8:
                self.da_bo.append(('khối rỗng', [x.v for x in chu_ if x.k == 'el']))
            else:
                self._hinh(h)
            return i + 1
        dam_het = all(dam(x) for x in chu_ if x.k == 'c' and x.v.strip()) and any(x.k == 'c' for x in chu_)
        ngan, co_khoi = len(t) <= 110, '\ufffc' in t
        hoa = sum(c.isupper() for c in t) > 0.8 * max(1, sum(c.isalpha() for c in t))

        mt = TIEU_MUC.match(t)
        if mt and (dam_het or M[i]['nen']):
            self._het_vd()
            self.B.tieu_muc(mt.group(1), t[mt.end():].strip())
            self.phan = mt.group(1).strip(' .:') if mt.group(1).upper().startswith('PHẦN') else self.phan if mt.group(1).startswith('Dạng') else ''
            return i + 1
        if dam_het and hoa and ngan and TEN_BAI_DU.match(t):
            self._ten_bai(t)
            return i + 1
        ml = re.match(r'^([IVX]{1,5})\s*[.:)]?\s+(\S.*)$', t)
        if ml and dam_het and ngan and not co_khoi and (hoa or len(t) < 60):
            self._muc(ml.group(2), ml.group(1))
            return i + 1
        nhan = NHAN_CAU.match(t)
        if nhan and (nhan.group(2) or dam(chu_[0])):
            sau = []
            for j in range(i + 1, len(M)):
                if M[j]['k'] != 'p' or NHAN_CAU.match(tx(got(_bo_neo(M[j]['h'])))):
                    break
                sau.append(M[j]['h'])
            self._mo_cau(h, sau)
            return i + 1
        if CHU_Y.match(t) and dam(chu_[0]):
            self._het_vd()
            p = self._van(h, mau.AMBT, M[i]['dan'])
            if not t.split(':', 1)[1].strip():
                p.paragraph_format.keep_with_next = True    # "Chú ý:" đứng một mình là tiêu đề: không để lẻ cuối trang
            return i + 1
        if M[i]['nen'] and dam_het and ngan and not co_khoi:
            self._het_vd()
            p = self.B.doan(mau.K_VAN_BAN)
            khung.dat_nen(p._p, mau.TINT)
            p.paragraph_format.space_before, p.paragraph_format.keep_with_next = Pt(3), True
            chu(p.add_run(t), dam=True, mau_chu=mau.AZT)
            return i + 1
        if dam_het and hoa and ngan and not co_khoi and len(t.split()) >= 2:
            self._muc(t)
            return i + 1
        if dam_het and ngan and not co_khoi and not LA_PA.match(t) and re.match(r'^(?:\d{1,2}|[a-zđ])\s*[.)]\s*\S', t):
            self._het_vd()
            neo, con = self._tach_neo(h)
            p = self.B.doan(mau.K_VAN_BAN)
            p.paragraph_format.space_before, p.paragraph_format.keep_with_next = Pt(3), True
            for x in neo:
                self._dat_neo(x, 0.85)
                self.ghi(p, [x])
            chu(p.add_run(tx(got(con))), dam=True, mau_chu=mau.NAVY)
            return i + 1
        if LA_PA.match(t) and self.trong_cau:
            ds = [h]
            while i + 1 < len(M) and M[i + 1]['k'] == 'p' and re.match(r'^\s*[B-D]\s*\.', tx(got(_bo_neo(M[i + 1]['h'])))):
                i += 1
                ds.append(M[i]['h'])
            self._phuong_an(ds)
            return i + 1
        if NHAN_Y.match(t) and self.trong_cau:
            self.bot = max(self.bot, self._y(h, bot=self.bot))
            return i + 1
        so_phu = re.match(r'^(\d+)\.\d+\s', t)
        noi_tiep = self.trong_cau and (M[i - 1]['k'] not in ('cum_ke', 'qua') if i else False)
        if self.trong_cau and not M[i]['dan'] and (noi_tiep or (so_phu and re.search(r' 0*%d$' % int(so_phu.group(1)), self.nhan))):
            self._de(h)
            return i + 1
        self._het_vd()
        self._van(h, None, M[i]['dan'])
        return i + 1

    def _xep_hinh_day(self):
        """F3: đoạn có từ hai hình nổi, hoặc hình nổi phía trên còn thò xuống ngang đoạn này → các hình của đoạn thành một hàng riêng ở dưới."""
        con, rong_tren = 0.0, 0.0                           # phần hình nổi phía trên còn thò xuống (pt), bề rộng của nó
        for e in list(self.body):
            if e.tag != qn('w:p'):
                con = 0.0
                continue
            p = docx.text.paragraph.Paragraph(e, self.d._body)
            noi = [a for a in e.iter(WP + 'anchor') if a.find(WP + 'wrapSquare') is not None]
            co = [tuple(int(a.find(WP + 'extent').get(k)) / 12700 for k in ('cx', 'cy')) for a in noi]
            if noi and (len(noi) > 1 or con > 25):
                self.B.vd = False
                moi = self.B.doan(mau.K_HINH)._p
                q = copy.deepcopy(moi)
                moi.getparent().remove(moi)
                vien, thut = (e.find(qn('w:pPr') + '/' + qn('w:' + t)) for t in ('pBdr', 'ind'))
                if vien is not None:                        # đoạn thuộc một ví dụ: hàng hình cũng có thanh vàng bên trái
                    for y in (vien, thut):
                        if y is not None:
                            for z in q.pPr.findall(y.tag):
                                q.pPr.remove(z)
                            chen(q.pPr, copy.deepcopy(y), _PPR)
                k = min(1.0, (R_PT - 14 - 8 * len(noi) - (rong_tren if con > 25 else 0)) / sum(w for w, _ in co))
                for a in noi:
                    r = a
                    while r.tag != qn('w:r'):
                        r = r.getparent()
                    il = OxmlElement('wp:inline')
                    for t in ('distT', 'distB', 'distL', 'distR'):
                        il.set(t, '0')
                    for t in (WP + 'extent', WP + 'docPr', WP + 'cNvGraphicFramePr', DA + 'graphic'):
                        if a.find(t) is not None:
                            il.append(a.find(t))
                    a.getparent().replace(a, il)
                    if len(q.findall(qn('w:r'))):
                        q.append(parse_xml('<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:t xml:space="preserve">  </w:t></w:r>'))
                    q.append(r)
                    self._co_gian(Hat('el', r), k)
                e.addnext(q)
                p.paragraph_format.keep_with_next = True    # đoạn chữ và hàng hình của nó đi cùng nhau
                con = max(0.0, con - 14 - max(c for _, c in co) * k)
                continue
            con = max([con] + [c + 6 for _, c in co])
            if noi:
                rong_tren = co[0][0] + 9
            cao = 17 if p.style.name == mau.K_DONG_CHAM else 14 * max(1, -(-len(p.text) * 5.6 // max(120, R_PT - 20 - (rong_tren if con else 0))))
            cao = max([cao] + [int(x.get('cy')) / 12700 for x in e.iter(WP + 'extent') if x.getparent().tag == WP + 'inline'])
            con = max(0.0, con - cao)

    def _giu_hinh(self):
        """F3: buộc các đoạn nằm ngang hình nổi đi liền nhau để hình không rớt xuống chân trang."""
        ps = list(self.d.paragraphs)
        for i, p in enumerate(ps):
            an = [a.find(WP + 'extent') for a in p._p.iter(WP + 'anchor') if a.find(WP + 'wrapSquare') is not None]
            if not an:
                continue
            truoc = ps[i - 1] if i else None
            if truoc is not None and truoc.paragraph_format.keep_with_next and truoc.style.name == mau.K_VAN_BAN \
                    and truoc._p.getnext() is p._p and truoc._p.find('.//' + WP + 'anchor') is None:
                # Tiêu đề một dòng đứng ngay trên ("Chú ý:"): Word giữ nó đi cùng CHỮ của đoạn sau, không đi cùng HÌNH của
                # đoạn sau, nên hình không vừa trang là tiêu đề nằm lại một mình → neo hình vào chính tiêu đề.
                for r in [r for r in p._p.findall(qn('w:r')) if r.find('.//' + WP + 'anchor') is not None]:
                    for o in r.iter(WP + 'posOffset'):
                        if o.getparent().tag == WP + 'positionV':
                            o.text = str(int(o.text) + 17 * 12700)
                    truoc._p.append(r)
                truoc.paragraph_format.keep_together = True
            can = max(int(a.get('cy')) for a in an) / 12700 + 8
            w, cao = max(int(a.get('cx')) for a in an) / 12700, 0.0
            while cao < can and i < len(ps):
                q = ps[i]
                q.paragraph_format.keep_together = True
                cao += 17 if q.style.name == mau.K_DONG_CHAM else 14 * max(1, -(-len(q.text) * 5.6 // (R_PT - w - 20)))
                if cao < can:
                    q.paragraph_format.keep_with_next = True
                i += 1


def _bo_lien_ket_thua(d):
    """Hình, đối tượng của các trang ngoài dải đã chọn không còn ai dùng → không lưu theo (file nhẹ đi nhiều lần)."""
    from lxml import etree
    xml = etree.tostring(d.element).decode()
    for rid, rel in list(d.part.rels.items()):
        if rel.reltype.split('/')[-1] in ('image', 'oleObject', 'hyperlink', 'header', 'footer', 'package', 'chart') and f'"{rid}"' not in xml:
            d.part.rels.pop(rid)


def _doan_khoi(nguon: str, d_text: str):
    for s in (os.path.basename(nguon), d_text, nguon):
        m = re.search(r'(?:Lớp|lớp|LỚP|Vật [lL][íý]|VL|Khối)[\s_]*(1[012])(?!\d)', s)
        if m:
            return int(m.group(1))
    return None


def doi_form(nguon: str, thu_muc: str = None, trang=None, khoi=None, tieu_de=None, ten=None, gian: float = GIAN_CHU,
             hinh=None, dong=None, luu_word: bool = True, bao=lambda buoc: None) -> dict:
    """trang = (đầu, cuối) hoặc None (cả file) · hinh = {'Minh họa 18': 0.8} · dong = {'PHẦN II Câu 2': 4} (chỉ khi Thầy yêu cầu)
    · bao(bước): nơi nhận lời báo tiến độ (app)."""
    from .doc_san import BanNhap, gan_doc_san
    from .soat_form import soat_hinh, soat_noi_dung
    from .xem_trang import trang_can_xem
    nguon = os.path.abspath(nguon)
    if not nguon.lower().endswith('.docx'):
        raise ValueError('Chỉ nhận file .docx (file .doc: mở bằng Word rồi lưu thành .docx).')
    if not zipfile.is_zipfile(nguon):
        raise ValueError('File này không mở được: hỏng, có mật khẩu, hoặc không phải .docx thật. Mở bằng Word rồi lưu lại thành .docx.')
    thu_muc = os.path.abspath(thu_muc or os.path.dirname(nguon))
    os.makedirs(thu_muc, exist_ok=True)
    tmp, nhap = tempfile.mkdtemp(prefix='vatly_form_'), None
    try:
        thieu = []
        try:
            bao('Word đang cắt trang và in bản gốc')
            c = cat_trang(nguon, tmp, trang)
            ke = dem_dong_ke(c['pdf'])
            import fitz
            with fitz.open(c['pdf']) as f:
                so_goc, dau_file = len(f), f[0].get_text()[:600]
        except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired) as e:
            if trang:
                raise ValueError(f'Chưa cắt được trang {trang[0]}–{trang[1]}: {e}')
            c, ke, so_goc, dau_file = {'docx': nguon, 'cat': None}, None, None, ''
            thieu.append(f'Không dùng được Word ({e}) nên số dòng kẻ lấy theo số đoạn trong file, CHƯA đối chiếu với bản in gốc')
        khoi = khoi or _doan_khoi(nguon, dau_file)
        b = _Dung(c['docx'], ke, khoi, tieu_de, gian, hinh, dong, c['cat'])
        bao('Đang dựng theo mẫu')
        d = b.dung()
        _bo_lien_ket_thua(d)
        moi = os.path.join(tmp, 'moi.docx')
        chep_khong_nen(d, moi)
        loi = soat_noi_dung(b.dau, moi, b.da_bo, b.ma_bo)
        bao('Word đang xuất PDF')
        nhap = BanNhap(moi)                                 # chạy nền, song song với lần xuất PDF ngay dưới
        r = xuat_pdf(moi, os.path.join(tmp, 'moi.pdf'))
        loi_hinh, luu_y = soat_hinh(os.path.join(tmp, 'moi.pdf')) if r['ok'] else ([], [])
        if not r['ok']:
            thieu.append('CHƯA xuất PDF nên CHƯA soát hình trên trang in: ' + r['loi'])
        goc_ten = ten or os.path.splitext(os.path.basename(nguon))[0] + (f' - trang {trang[0]}-{trang[1]}' if trang else '') + ' (Lớp lý Thầy Tài)'
        kq = {'pdf': None, 'docx': None, 'doc_san': None, 'can_xem': []}
        if r['ok']:
            bao('Đang soát hình, đính bản đọc sẵn')
            try:
                kq['can_xem'] = trang_can_xem(os.path.join(tmp, 'moi.pdf'))
            except Exception as e:                          # chỉ là gợi ý xem trang: hỏng thì vẫn giao file
                thieu.append(f'Chưa chọn được trang nên xem ({e.__class__.__name__}): Thầy lướt cả file')
            kq['doc_san'] = gan_doc_san(moi, os.path.join(tmp, 'moi.pdf'), khoi, nhap)   # app nhập PDF này khỏi cho AI đọc lại
            kq['pdf'] = _ten_trong(thu_muc, goc_ten, '.pdf')
            shutil.copyfile(os.path.join(tmp, 'moi.pdf'), kq['pdf'])
        if luu_word or not r['ok']:
            kq['docx'] = _ten_trong(thu_muc, goc_ten, '.docx')
            chep_nen(moi, kq['docx'])
        kq.update(khoi=khoi, so_trang_goc=so_goc, so_trang=r['so_trang'], loi=loi + loi_hinh, ghi_chu=thieu + b.ghi_chu + luu_y,
                  da_bo=[(ly, v if isinstance(v, str) else '') for ly, v in b.da_bo], cum_ke=b.cum_ke,
                  so_dong_ke=sum(n for _, n, _ in b.cum_ke))
        return kq
    finally:
        if nhap is not None:
            nhap.dong()
        shutil.rmtree(tmp, ignore_errors=True)


def _ten_trong(thu_muc, ten, duoi):
    """Không đè file có sẵn (Thầy có thể đã sửa tay trên đó): trùng tên → "(1)", "(2)"…"""
    p, i = os.path.join(thu_muc, ten + duoi), 0
    while os.path.exists(p):
        i += 1
        p = os.path.join(thu_muc, f'{ten} ({i}){duoi}')
    return p
