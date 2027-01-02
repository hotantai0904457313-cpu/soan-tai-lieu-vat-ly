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
F8  Số trang là số Thầy nhìn thấy. Mở file ra, Word dùng số trang đã lưu trong file rồi mới tự chia lại, và hai cách đếm có
    thể lệch nhau vài trang ở file dài. Trang đầu lấy theo số đã lưu, đo độ lệch, rồi cắt và in trong CÙNG một cách đếm (_CON).
    Báo cáo luôn ghi dòng đầu, dòng cuối của phần đã lấy; phần cắt ra khác bản in là LỖI (soat_dai).
F9  Hình, bảng nổi thuộc câu nào là theo BẢN IN GỐC, không theo đoạn Word neo nó (_BanIn): Thầy hay neo hình ở câu trên rồi kéo
    xuống ngang câu dưới, và đặt bảng nổi trước dòng đề của nó. Nhiều hình một hàng thì xếp trái → phải như bản in.
F10 Phương án ngắn được dồn 2 hoặc 4 cái một dòng cho gọn trang. Phần bài tập tính toán không có dòng kẻ thì mỗi phương án một
    dòng (pa_doc): nửa dòng bên phải là chỗ học sinh làm bài (Thầy chốt 28/12/2026). Ghi cả phần ("Dạng 2") hoặc đúng câu
    ("III Câu 18-30": mục III của tài liệu, số câu là số IN RA).
F11 Bảng không viền chỉ để XẾP CHỖ (đề một ô, hình một ô, có khi nhiều câu một bảng, ô "Đáp án" là một hàng) → trải thành đoạn
    chữ + hình nổi (_xep_cho). Sơ đồ SmartArt "Bước 1 → …" → mấy dòng chữ của mẫu (_so_do).
F12 danh_so_lai: số Câu, Bài chạy lại từ 1 sau mỗi đề mục, số Ví dụ chạy suốt tài liệu. Chỉ làm khi Thầy bảo. Bảng số cũ → số
    mới nằm ở b.doi_so; dấu vân của file nguồn được đổi theo đúng bảng đó nên bộ soát vẫn so từng chữ số.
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
import unicodedata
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
CHU_Y = re.compile(r'^\s*(?:Chú ý|Lưu ý|Nhận xét|Ghi nhớ|Mẹo\s*\d*|BÀI TOÁN|Bài toán|Phương\s+pháp(?:\s+giải)?)\s*\d*\s*:')
TEN_BAI = re.compile(r'^(?:BÀI|CHỦ ĐỀ|CHUYÊN ĐỀ|CHƯƠNG|Bài|Chủ đề|Chuyên đề|Chương)\s*\d+[.:]?$')
TEN_BAI_DU = re.compile(r'^\s*(?:BÀI|CHỦ ĐỀ|CHUYÊN ĐỀ|CHƯƠNG)\s*\d+\s*[.:]?\s+\S')
LA_MA = re.compile(r'^(?:[IVX]{1,5}|[A-H])$')               # "I", "II"… hoặc "A", "B" trong ô đầu đề mục
SO_MUC = re.compile(r'^\d{1,2}[.)]?$')
DAU_LA_MA = re.compile(r'^([IVX]{1,5})\s*[.:)]?\s+(\S.*)$')
CHU_BAI = re.compile(r'^(?:BÀI|CHỦ ĐỀ|CHUYÊN ĐỀ|CHƯƠNG|Bài|Chủ đề|Chuyên đề|Chương)$')
NHAC_HINH = re.compile(r'hình|đồ thị|sơ đồ|bên dưới|như trên', re.I)
O_DAP_AN = re.compile(r'Đáp án\s*:?$')
DG = '{http://schemas.openxmlformats.org/drawingml/2006/diagram}'
KY_TU_AN = re.compile('[\u200b\u200c\u200d\u2060\ufeff]')      # không in ra, hay lẫn vào khi chép từ web / PDF: "Ví dụ 2" hết là nhãn câu


# ── bước 1: Word cắt đúng dải trang + in bản gốc ra PDF để đếm dòng kẻ ────────
_CON = MO_WORD + r'''
import json, sys
vao, ra, pdf = sys.argv[1:4]
a, b, luu = map(int, sys.argv[4:7])                         # luu = so trang ghi san trong file (Word cua Thay dem)
kq = {'ok': False, 'loi': '', 'tong': None, 'lech': 0}
def chia_trang():                                           # chia trang den khi so trang dung yen
    n = 0
    for _ in range(5):
        cu = n; d.Repaginate(); n = int(d.ComputeStatistics(2))
        if n == cu: break
    return n
def dau_trang(p): return int(d.GoTo(1, 1, p).Start)
w = d = None
try:
    import pythoncom
    pythoncom.CoInitialize()
    w = mo_word(); w.Visible = False; w.DisplayAlerts = 0
    try: w.AutomationSecurity = 3
    except Exception: pass
    d = w.Documents.Open(vao, ConfirmConversions=False, ReadOnly=False, AddToRecentFiles=False, NoEncodingDialog=True)
    try: w.ActiveWindow.View.Type = 3                       # trang in: o che do doc, Word dem trang theo man hinh
    except Exception: pass
    moc = dau_trang(a) if a > 1 else 0                      # PHAI truoc moi lenh dem trang: luc nay con la so trang da luu trong file
    n = chia_trang(); kq['tong'] = n
    if a > 1 and luu and luu != n:
        p = int(d.Range(moc, moc).Information(3))
        if min(0, luu - n) <= a - p <= max(0, luu - n) and dau_trang(p) == moc: kq['lech'] = a - p
    a, b = (a or 1) - kq['lech'], b - kq['lech'] if b else n
    b = min(b, n)
    if a > n: raise ValueError('file chi co %d trang' % n)
    for _ in range(3):
        dau, cuoi = dau_trang(a) if a > 1 else 0, dau_trang(b + 1) if b < n else 0
        if a > 1: d.Bookmarks.Add('TLCATDAU', d.Range(dau, dau))
        if b < n: d.Bookmarks.Add('TLCATCUOI', d.Range(cuoi, cuoi))
        d.ExportAsFixedFormat(pdf, 17, False, 0, 3, a, b)
        if (a == 1 or dau_trang(a) == dau) and (b == n or dau_trang(b + 1) == cuoi): break      # in xong trang khong nhay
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


_BAN_CAT = 3                                                # đổi cách cắt trang ở _CON thì tăng: bản đã cất hết dùng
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
    """→ {'docx': file để đọc, 'pdf': PDF của đúng dải trang, 'tong': số trang cả file, 'luu': số trang Word của Thầy đã lưu
    trong file (0 = không ghi), 'lech': trang Thầy thấy trừ trang bản in (F8)}. Không đụng file nguồn."""
    if os.name != 'nt':
        raise ValueError('Đổi form cần Microsoft Word trên Windows (để cắt đúng trang và đếm dòng kẻ của bản gốc).')
    tmp = os.path.abspath(tmp)                              # Word hiểu đường dẫn có "/" là địa chỉ web
    vao, ra, pdf = (os.path.join(tmp, t) for t in ('vao.docx', 'cat.docx', 'goc.pdf'))
    chep_khong_nen(os.path.abspath(nguon), vao)
    luu = _trang_da_luu(nguon)
    kho = _kho_cat(nguon, trang)
    ghi = os.path.join(kho, 'tong.json')
    try:
        with open(ghi, encoding='utf-8') as f:
            cu = json.load(f)
        if cu['tep'].get('goc.pdf') and all(os.path.getsize(os.path.join(kho, t)) == n for t, n in cu['tep'].items()):
            return {'docx': vao, 'cat': os.path.join(kho, 'cat.docx') if 'cat.docx' in cu['tep'] else None,
                    'pdf': os.path.join(kho, 'goc.pdf'), 'tong': cu['tong'], 'luu': luu, 'lech': cu['lech']}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass                                                # chưa có, hoặc thiếu / hỏng tệp: cắt lại
    a, b = trang or (0, 0)
    try:
        chu_ra = goi_word(_CON, [vao, ra, pdf, str(a), str(b), str(luu)], thoi_han)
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
            json.dump({'tong': kq['tong'], 'lech': kq.get('lech', 0), 'tep': tep}, f)
        os.replace(moi, kho)                                # đổi tên một lần: không ai thấy bản cất dở dang
    except OSError:
        shutil.rmtree(moi, ignore_errors=True)
    return {'docx': vao, 'cat': ra if os.path.exists(ra) else None, 'pdf': pdf, 'tong': kq['tong'],
            'luu': luu, 'lech': kq.get('lech', 0)}


def _trang_da_luu(nguon: str) -> int:
    """Số trang Word ghi vào file lần lưu gần nhất, tức số Thầy thấy trên màn hình. 0 = không ghi."""
    try:
        with zipfile.ZipFile(nguon) as z:
            m = re.search(rb'<Pages>(\d+)</Pages>', z.read('docProps/app.xml'))
        return int(m.group(1)) if m else 0
    except (KeyError, OSError, zipfile.BadZipFile):
        return 0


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


def _chu_khoi(e) -> str:
    """Chữ của một khối, không lặp phần dự phòng của khung vẽ; công thức, hình là một ký tự \\ufffc."""
    ra = []

    def di(x):
        for y in x:
            if not isinstance(y.tag, str) or y.tag == MC + 'Fallback':
                continue
            if y.tag == qn('w:t'):
                ra.append(y.text or '')
            elif y.tag in (qn('w:tab'), qn('w:br')):
                ra.append(' ')
            elif y.tag == qn('w:object') or y.tag.startswith(OM):
                ra.append('\ufffc')
            else:
                di(y)
                if y.tag == qn('w:p'):
                    ra.append(' ')
    di([e] if e.tag == qn('w:p') else e)
    return re.sub(r'\s+', ' ', ''.join(ra)).strip()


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


class _BanIn:
    """Bản in gốc: dòng chữ và hình của từng trang (F9). Hình tìm theo kích thước, vì Word giữ đúng khổ hình khi in ra PDF."""

    def __init__(self, pdf: str):
        import fitz
        self.trang, self.chu, self.la_dam = [], '', []
        with fitz.open(pdf) as d:
            for p in d:
                for z in (z for b in p.get_text('dict')['blocks'] for l in b.get('lines', []) for z in l['spans']):
                    c = ''.join(c for c in z['text'] if c.isalpha())
                    self.chu += c
                    self.la_dam += ['bold' in z['font'].lower()] * len(c)
                dong = [(*l['bbox'], KY_TU_AN.sub('', ''.join(s['text'] for s in l['spans'])).strip())
                        for b in p.get_text('dict')['blocks'] for l in b.get('lines', [])]
                self.trang.append((sorted((x for x in dong if x[4]), key=lambda x: (x[1], x[0])),
                                   sorted((tuple(m['bbox']) for m in p.get_image_info()), key=lambda r: (r[1], r[0]))))

    def tim_hinh(self, co: list) -> list:
        """[(rộng, cao) theo thứ tự trong Word] → [(trang, khung) hoặc None]. Mấy hình cùng khổ thì ghép theo thứ tự; số lượng
        hai bên khác nhau thì không đoán."""
        gan = lambda a, b: abs(a[0] - b[0]) <= 2.5 and abs(a[1] - b[1]) <= 2.5
        ds = [(n, r, (r[2] - r[0], r[3] - r[1])) for n, (_, h) in enumerate(self.trang) for r in h]
        ra = []
        for i, c in enumerate(co):
            in_ra, cung = [(n, r) for n, r, k in ds if gan(k, c)], [j for j, k in enumerate(co) if gan(k, c)]
            ra.append(in_ra[cung.index(i)] if len(in_ra) == len(cung) and min(c) >= 20 else None)
        return ra

    def cau_ngang(self, trang: int, r) -> tuple:
        """(nhãn câu đứng trên hình, nhãn câu nằm NGANG nửa trên của hình) ở bản in; None = không có."""
        tren = ngang = None
        for n in range(trang + 1):
            for x0, y0, _, _, t in self.trang[n][0]:
                m = NHAN_CAU.match(t)
                if m and x0 < r[0]:
                    if n < trang or y0 <= r[1] + 4:
                        tren = _nhan_gon(m.group(1))
                    elif ngang is None and y0 <= (r[1] + r[3]) / 2:
                        ngang = _nhan_gon(m.group(1))
        return tren, ngang

    def in_dam(self, t: str):
        """Mẩu chữ dài nhất của t in ra có đậm không; None = không tìm thấy trên bản in."""
        m = max((''.join(c for c in x if c.isalpha()) for x in t.split('\ufffc')), key=len, default='')[-24:]
        i = self.chu.find(m) if len(m) >= 8 else -1
        return None if i < 0 else sum(self.la_dam[i:i + len(m)]) * 2 > len(m)

    def dong_ngang(self, trang: int, r) -> str:
        """Dòng chữ bên trái, ngang mép trên của hình nhất."""
        ds = [x for x in self.trang[trang][0] if x[2] <= r[0] + 6 and len(x[4]) >= 6]
        return min(ds, key=lambda x: abs(x[1] - r[1]))[4] if ds else ''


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
            t = ''.join(t.text or '' for t in x.v.iter(OM + 't'))
            w += 6.6 * len(t) + 5.5 * sum(c in '=+−-<>≤≥±≠' for c in t) + 8 * sum(1 for _ in x.v.iter(OM + 'd'))     # khoảng hở quanh dấu phép tính, cặp ngoặc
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


def _dia_chi(k: str):
    """"III trả lời ngắn Câu 3-6, 8" → ('iii trả lời ngắn', 'câu', {3, 4, 5, 6, 8}); không chỉ tới câu nào ("Dạng 2") → None."""
    m = re.fullmatch(r'(?:(.+?) )?(câu|bài|ví dụ|vd|minh h(?:ọa|oạ)) (\d[\d ,–-]*)', _ten_gon(k))
    if m is None:
        return None
    so = set()
    for x in re.split(r'[ ,]+', re.sub(r' ?[–-] ?', '-', m.group(3)).strip(' ,-')):
        a, _, b = x.partition('-')
        so |= set(range(int(a), int(b or a) + 1))
    return m.group(1) or '', m.group(2).replace('hoạ', 'họa').replace('vd', 'ví dụ'), so


def _ten_gon(s: str) -> str:
    """"DẠNG 2." → "dạng 2"."""
    return re.sub(r'[\s.:]+', ' ', unicodedata.normalize('NFC', s)).strip().lower()


def _thu_tu_neo(neo: list) -> list:
    """Các hình nổi của một đoạn theo thứ tự NHÌN THẤY: hàng trên trước, trong một hàng thì trái → phải. Thiếu số đo thì giữ nguyên."""
    ds = []
    for x in neo:
        o = [_neo(x).find(WP + t + '/' + WP + 'posOffset') for t in ('positionH', 'positionV')]
        if any(k is None for k in o):
            return neo
        ds.append((int(o[1].text or 0) / 12700, int(o[0].text or 0) / 12700, _co(x)[1], x))
    ra, con = [], sorted(ds, key=lambda k: k[0])
    while con:
        y, _, c, _ = con[0]
        hang = [k for k in con if min(y + c, k[0] + k[2]) - max(y, k[0]) > 0.4 * min(c, k[2])] or con[:1]
        ra += sorted(hang, key=lambda k: k[1])
        con = [k for k in con if all(k is not h for h in hang)]
    return [k[3] for k in ra]


def _vao_dong(x):
    """Hình nổi → hình nằm trên dòng."""
    for a in list(x.v.iter(WP + 'anchor')):
        il = OxmlElement('wp:inline')
        for t in ('distT', 'distB', 'distL', 'distR'):
            il.set(t, '0')
        for t in (WP + 'extent', WP + 'docPr', WP + 'cNvGraphicFramePr', DA + 'graphic'):
            if a.find(t) is not None:
                il.append(a.find(t))
        a.getparent().replace(a, il)
    return x


def _thanh_noi(x):
    """Hình nằm trên dòng → hình nổi; chỗ đứng do _dat_neo đặt."""
    for i in list(x.v.iter(WP + 'inline')):
        a = parse_xml('<wp:anchor xmlns:wp="%s" distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="251659264" '
                      'behindDoc="0" locked="0" layoutInCell="1" allowOverlap="1"><wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="margin"/>'
                      '<wp:positionV relativeFrom="paragraph"/></wp:anchor>' % WP[1:-1])
        for t in (WP + 'extent', WP + 'effectExtent', None, WP + 'docPr', WP + 'cNvGraphicFramePr', DA + 'graphic'):
            c = OxmlElement('wp:wrapNone') if t is None else i.find(t)
            if c is None and t == WP + 'effectExtent':
                c = OxmlElement('wp:effectExtent')
                for k in 'ltrb':
                    c.set(k, '0')
            if c is not None:
                a.append(c)
        i.getparent().replace(i, a)
    return x


def _khong_vien(t) -> bool:
    """Bảng không kẻ viền: Word chỉ dùng để xếp chỗ, người đọc không thấy đó là bảng."""
    v = t.find(qn('w:tblPr') + '/' + qn('w:tblBorders'))
    rong = lambda b: all(x.get(qn('w:val')) in ('none', 'nil') for x in b)
    if v is None and t.find(qn('w:tblPr') + '/' + qn('w:tblStyle')) is not None:
        return False
    return (v is None or (len(v) >= 6 and rong(v))) and all(rong(b) for b in t.iterfind(qn('w:tr') + '/' + qn('w:tc') + '/' + qn('w:tcPr') + '/' + qn('w:tcBorders')))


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
    def __init__(self, duong, ke_goc, khoi, tieu_de=None, gian=GIAN_CHU, hinh=None, dong=None, ban_cat=None, ban_in=None, pa_doc=(),
                 danh_so_lai=False, sua=None, cach_hinh=False):
        """ban_cat = bản Word lưu lại, có hai dấu cắt trang (F7); None = cả file, hoặc dấu cắt nằm ngay trong `duong`.
        ban_in = PDF bản in gốc (F9); None = không có, hình để ở câu mà Word neo.
        pa_doc = các phần ("Dạng 2", "PHẦN I", '*' = cả tài liệu) có mỗi phương án một dòng: bài tính toán, chừa chỗ cho học sinh làm (F10).
        danh_so_lai: F12 · sua(self, M) = hàm chỉnh riêng cho một tài liệu (đổi tên, thêm đề mục), gọi trước khi đánh số lại; đổi chữ
        nào thì gọi self.doi_dau để bộ soát biết.
        cach_hinh: câu sau, đề mục sau bắt đầu DƯỚI hình của câu trước (mặc định chữ câu sau chạy vòng cạnh hình cho gọn trang)."""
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
        so_an = 0
        for t in (t for e in self.nguon for t in e.iter(qn('w:t')) if t.text):
            t.text, n = KY_TU_AN.subn('', t.text)
            so_an += n
        self.in_ = _BanIn(ban_in) if ban_in else None
        self.chu_nguon = [t for t in map(_chu_khoi, self.nguon) if t.strip('\ufffc ')]
        self.kieu_so = {}
        for x in d.styles.element.findall(qn('w:style')):   # kiểu đoạn → (đánh số của kiểu, kiểu cha)
            cha = x.find(qn('w:basedOn'))
            self.kieu_so[x.get(qn('w:styleId'))] = (x.find(qn('w:pPr') + '/' + qn('w:numPr')), cha.get(qn('w:val')) if cha is not None else None)
        for e in ds[:a]:                                    # danh sách đánh số tự động đếm tiếp từ các trang trước
            for p in e.iter(qn('w:p')):
                self._so_dau(p)
        self.ke_goc, self.tieu_de = ke_goc, tieu_de
        self.ep_hinh, self.ep_dong = dict(hinh or {}), dict(dong or {})
        self.pa_doc, self.dang, self.so_muc = {_ten_gon(x): x for x in pa_doc or ()}, '', ''
        self.cach_hinh, self.danh_so_lai, self.sua, self.doi_so, self.da_doi = cach_hinh, danh_so_lai, sua, [], []
        self.da_bo, self.ghi_chu, self.cum_ke, self.da_ep, self.ma_bo = [], [], [], set(), []
        if so_an:
            self.ghi_chu.append(f'Đã bỏ {so_an} ký tự ẩn (không in ra) lẫn giữa các chữ')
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
        self.nhan = self.phan = self.ten_muc = self.so_con = self.ten_con = ''
        self.cac_cau, self.cau_mo, self.doi_dong = [], None, []
        self.ep_con = {k: set(d[2]) for k in self.ep_dong if (d := _dia_chi(k))}     # các số câu của từng chỉ định còn chưa gặp
        self.cap = None                                     # cấp danh sách của đoạn vừa đọc
        self.trong_cau = self.la_mcq = self.co_ten = False
        self.no_dap_an = 0
        self.bot = self.thua = 0.0

    def _day_hinh(self, M, i, neo):
        """Hình nổi neo ở một dòng không giữ được hình (đề mục, dòng trống): gắn vào đoạn chữ kế tiếp, không có thì in giữa trang."""
        if not neo:
            return
        for j in range(i + 1, len(M)):
            if M[j]['k'] == 'p':
                M[j]['h'] = neo + M[j]['h']
                return
            if M[j]['k'] not in ('cum_trong', 'qua'):
                break
        self._hinh(neo)

    # ── đọc: khối Word → danh sách mục phẳng ─────────────────────────────────
    def _so_dau(self, p) -> str:
        """Số tự động của đoạn ("3.", "a)", "•"); '' = không đánh số. Đánh số có thể nằm ở kiểu đoạn chứ không ở chính đoạn."""
        num, st = p.find(qn('w:pPr') + '/' + qn('w:numPr')), p.find(qn('w:pPr') + '/' + qn('w:pStyle'))
        ma, tu_kieu, dem = st.get(qn('w:val')) if st is not None else None, num is None, 0
        while num is None and ma in self.kieu_so and dem < 12:
            num, cha = self.kieu_so[ma]
            ma, dem = (ma if num is not None else cha), dem + 1
        nid, self.cap = num.find(qn('w:numId')) if num is not None else None, None
        if nid is None:
            return ''
        nid, lv = nid.get(qn('w:val')), num.find(qn('w:ilvl'))
        lv = int(lv.get(qn('w:val')) or 0) if lv is not None else self.so.cap_theo_kieu(nid, ma) if tu_kieu else 0
        self.cap = self.so.num.get(nid, ('', {}, {}))[1].get(lv)
        r = self.so.tiep(nid, lv)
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
            m = {'k': 'p', 'h': h, 'dan': dan, 'nen': nen}
            if self.cap is not None and h[0].v == '▪':      # thụt trái ghi ở đoạn, không thì ở cấp danh sách
                lui = [x.get(qn('w:left')) or x.get(qn('w:start')) for g in (p, self.cap) for x in g.iterfind(qn('w:pPr') + '/' + qn('w:ind'))]
                m['lui'] = int(next((x for x in lui if x), 0))
            return [m]
        ra, cur = [], []                                    # trong khung ví dụ: Shift+Enter là một dòng riêng
        for x in h:
            if x.k == 'br':
                ra.append(cur)
                cur = []
            else:
                cur.append(x)
        return [{'k': 'p', 'h': g, 'dan': co_dan and _duoi_tab(g), 'nen': False} for g in ra + [cur] if got(g)]

    def _doc(self) -> list:
        M, cho = [], []                                     # cho = bảng nổi còn đợi dòng đề của nó
        for n, e in enumerate(self.nguon):
            if e.tag == qn('w:p'):
                M += self._muc_so_do(e) or self._muc_doan(e)
                if cho and M[-1]['k'] == 'p':
                    M, cho = M + cho, []
            elif e.tag == qn('w:tbl'):
                muc = self._muc_bang(e)
                if muc and muc[0]['k'] in ('ds', 'ds_o') and self._noi_duoi_de(e, self.nguon[n + 1:]):
                    cho += muc
                else:
                    M += muc
            elif e.tag == qn('w:sdt'):
                for p in e.iter(qn('w:p')):
                    M += self._muc_doan(p)
        lui = []
        for m in M:                                         # danh sách hai cấp: cấp trong thụt sâu hơn cấp ngoài
            if m['k'] == 'p':
                lui = lui + [m['lui']] if 'lui' in m else []
                if lui and m['lui'] > min(lui) + 100:
                    m['thut'] = 36
        return M + cho

    def _muc_so_do(self, p) -> list:
        """F11: đoạn chỉ có sơ đồ SmartArt dạng "nhãn → nội dung" (Bước 1 → …), có khi kèm hình đứng cạnh. [] = không phải."""
        from .soat_form import doc_so_do
        r = list(p.iter(DG + 'relIds'))
        y = doc_so_do(self.d.part, r[0]) if len(r) == 1 else []
        if not y or any(not a or not b for a, b in y) or _chu_khoi(p).strip('\ufffc '):
            return []
        return [{'k': 'so_do', 'y': y, 'anh': [x for x in self._hat(p) if _la_hinh(x) and _co_anh(x)]}]

    def _so_do(self, m):
        dong = [[Hat('c', c, (('b', '1'),)) for c in a + ': '] + [Hat('c', c) for c in b] for a, b in m['y']]
        anh, cao, c = [_thanh_noi(x) for x in m['anh']], 0.0, 0.0
        if len(anh) == 1:
            w, c = (HINH_NHO_NHAT * v for v in _co(anh[0]))
            cao = self._cao(dong, w + 9) + 1.5 * len(dong)
            dong[0], anh = anh + dong[0], []
        for h in dong:
            self._van(h, thut=12, cho=max(cao, 1.0) if c else 0.0)
        self._dem(c + 8 - cao if c else 0)
        if anh:
            self._hang_hinh(anh)

    @staticmethod
    def _noi_duoi_de(t, sau) -> bool:
        """F9: bảng nổi neo ở đoạn đứng SAU nó và đặt thấp hơn đầu đoạn ấy ít nhất một dòng → in ra dưới dòng đề "Câu n" đó."""
        v = t.find(qn('w:tblPr') + '/' + qn('w:tblpPr'))
        if v is None or v.get(qn('w:vertAnchor')) != 'text' or int(v.get(qn('w:tblpY')) or 0) < 240:
            return False
        p = next((x for x in sau if x.tag != qn('w:p') or _chu_khoi(x)), None)
        return p is not None and p.tag == qn('w:p') and NHAN_CAU.match(_chu_khoi(p)) is not None

    def _chu_hinh(self, M):
        """F9: hình nổi neo ở câu này nhưng bản in cho thấy nó nằm ngang câu liền trước / liền sau → chuyển sang câu đó."""
        if self.in_ is None:
            return
        ds = [(i, x) for i, m in enumerate(M) if m['k'] == 'p' for x in m['h'] if _neo(x) is not None and _co_anh(x)]
        noi = self.in_.tim_hinh([_co(x) for _, x in ds])
        nhan = [None] * len(M)
        for i, m in enumerate(M):
            c = NHAN_CAU.match(tx(got(_bo_neo(m['h']))).strip()) if m['k'] == 'p' else None
            nhan[i] = _nhan_gon(c.group(1)) if c else None
        de = [i for i, t in enumerate(nhan) if t]
        for (i, x), vt in zip(ds, noi):
            truoc = [j for j in de if j <= i]
            if vt is None or not truoc:
                continue
            tren, ngang = self.in_.cau_ngang(*vt)
            nay, sau = truoc[-1], next((j for j in de if j > i), None)
            nhac = lambda j: NHAC_HINH.search(' '.join(tx(m['h']) for m in M[j:next((q for q in de if q > j), len(M))] if m['k'] == 'p')) is not None
            moi = nay
            if sau is not None and ngang == nhan[sau] and ngang != nhan[nay] and (nhac(sau) or not nhac(nay)):
                moi = sau
            elif ngang is None and len(truoc) > 1 and tren == nhan[truoc[-2]] and tren != nhan[nay] and (nhac(truoc[-2]) or not nhac(nay)):
                moi = truoc[-2]
            if moi != nay:
                M[i]['h'] = [y for y in M[i]['h'] if y is not x]
                M[moi]['h'] = [x] + M[moi]['h']
                if moi == sau and not got(_bo_neo(M[i]['h'])):
                    continue                                # neo ở dòng trống ngay trên câu: chuyện thường, khỏi nhắc
                self.ghi_chu.append(f'Một hình nằm ngang {nhan[moi].capitalize()} trên bản in (file neo nó ở {nhan[nay].capitalize()}): đã đặt vào '
                                    f'{nhan[moi].capitalize()}')

    def _muc_bang(self, t) -> list:
        hang = [r.findall(qn('w:tc')) for r in t.findall(qn('w:tr'))]
        chu_o = lambda c: ''.join(x.text or '' for x in c.iter(qn('w:t'))).strip()
        o_co = lambda c: chu_o(c) or any(x.tag in (qn('w:object'), qn('w:drawing'), qn('w:pict'), OM + 'oMath') or (
            x.tag == qn('w:tab') and x.getparent().tag == qn('w:r')) for x in c.iter())
        day = [r for r in hang if any(o_co(c) for c in r)]  # hàng trống kẻ thêm ở đầu bảng để căn cột: không tính
        if not day and _khong_vien(t):
            return [{'k': 'trong'}]
        hang = day or hang
        if len(hang) == 1 and len(hang[0]) == 1:
            c = hang[0][0]
            if NHAN_CAU.match(chu_o(c)):                    # khung một ô chứa "Minh họa n": trải thành các dòng của câu
                co_kieu = t.find(qn('w:tblPr') + '/' + qn('w:tblStyle')) is not None
                theo = ''.join('\ufffc' if r.find(qn('w:rPr') + '/' + qn('w:b')) is not None else ''.join(x.text or '' for x in r.iter(qn('w:t')))
                               for r in t.iter(qn('w:r')))  # chỉ xét chữ không tự khai đậm / không đậm: đó là chữ ăn theo kiểu bảng
                if co_kieu and self.in_ and self.in_.in_dam(NHAN_CAU.sub('', theo)) is False:
                    co_kieu = False                         # kiểu bảng khai chữ đậm nhưng bản in không đậm
                ra = [m for p in c.findall(qn('w:p')) for m in self._muc_doan(p, co_kieu, True)]
                while ra and ra[0]['k'] == 'trong':
                    ra.pop(0)
                if len(ra) > 1 and ra[0]['k'] == ra[1]['k'] == 'p' and re.fullmatch(
                        r'\s*' + NHAN_CAU.pattern[4:] + r'(?:\([^)]*\)\s*:?\s*)?', tx(_bo_neo(ra[0]['h']))):
                    ra[0]['h'] = got(ra[0]['h']) + [Hat('c', ' ')] + ra[1]['h']     # nhãn đứng riêng một dòng: nối với đề
                    ra.pop(1)
                if ra and ra[0]['k'] == 'p':
                    ra[0]['cau'] = True
                return ra
        cot0 = [chu_o(r[0]) if r else '' for r in hang]
        if O_DAP_AN.match(cot0[0] if cot0 else '') and len(hang) == 1 and len(hang[0]) >= 3:
            return [{'k': 'o_dap_an', 'troi': t.find(qn('w:tblPr') + '/' + qn('w:tblpPr')) is not None}]
        dau = [chu_o(c) for c in hang[0]] if hang else []
        ds = {x.lower() for x in dau[1:]} & {'đúng', 'sai', 'đ', 's'}
        y_cot = sum(1 for x in cot0 if re.match(r'^[a-d]\s*[.)]?(\s|$)', x))
        if not ds and y_cot >= 2 and len(dau) >= 3 and {x.lower() for x in dau} & {'phát biểu', 'nội dung', 'mệnh đề', 'nhận định'} \
                and not any(o_co(c) for r in hang for c in r[2:]):
            ds = {'đ'}                                      # cột Đúng, Sai để trống tiêu đề
        if ds and y_cot >= 2 or (y_cot >= 3 and y_cot == len(hang) and len(hang[0]) == 1):
            return [{'k': 'ds', 'hang': hang, 'o': bool(ds)}]
        co_chu = lambda c: chu_o(c) or any(x.tag in (qn('w:object'), OM + 'oMath') for x in c.iter())
        if y_cot >= 3 and y_cot == len(hang) and not any(co_chu(c) for r in hang for c in r[1:]):
            return self._ds_mot_o(hang)
        dap = [bool(r) and len(r) >= 3 and O_DAP_AN.match(chu_o(r[0])) is not None for r in hang]
        co_cau = any(NHAN_CAU.match(_chu_khoi(p)) for r in hang for c in r for p in c.findall(qn('w:p')))
        if co_cau and (_khong_vien(t) or any(dap)) and all(k or sum(bool(chu_o(c)) for c in r) <= 1 for k, r in zip(dap, hang)):
            return self._xep_cho(hang, dap)
        if len(hang) == 1 and len(hang[0]) == 2 and _khong_vien(t) and bool(co_chu(hang[0][0])) != bool(co_chu(hang[0][1])):
            return self._trai_bang(*(hang[0] if co_chu(hang[0][0]) else hang[0][::-1]))
        return [{'k': 'bang', 't': t}]

    def _xep_cho(self, hang, dap) -> list:
        """F11: bảng xếp chỗ có câu hỏi bên trong → từng hàng: đoạn chữ của ô chữ, hình của các ô còn lại đứng cạnh câu ấy."""
        ra = []
        for r, la_dap in zip(hang, dap):
            if la_dap:
                ra.append({'k': 'o_dap_an', 'troi': False})
                continue
            chu_ = next((c for c in r if any(t.text for t in c.iter(qn('w:t')))), None)
            muc = []
            for e in chu_ if chu_ is not None else ():
                if e.tag == qn('w:p'):
                    muc += self._muc_doan(e)
                elif e.tag == qn('w:tbl'):
                    m = self._muc_bang(e)
                    sau = e.getnext()                       # bảng nổi neo ở đoạn đứng sau nó: đoạn ấy trống thì bảng nằm ngay tại đây
                    if m and m[0]['k'] == 'o_dap_an' and sau is not None and sau.tag == qn('w:p') and not _chu_khoi(sau):
                        m[0]['troi'] = False
                    muc += m
            muc = [m for m in muc if m['k'] != 'trong']     # đoạn trống trong ô chỉ để đẩy chữ cho ngang hình
            anh = self._anh_trong_o(c for c in r if c is not chu_)
            m = next((m for m in muc if m['k'] == 'p' and NHAN_CAU.match(tx(got(_bo_neo(m['h']))))), None) or next(
                (m for m in muc if m['k'] == 'p'), None)
            if m is not None:
                m['h'] = [_thanh_noi(x) for x in anh] + m['h']
            else:
                muc += [{'k': 'p', 'h': [x], 'dan': False, 'nen': False} for x in anh]
            ra += muc
        return ra

    def _ole_thanh_anh(self, x):
        """Hình vẽ Visio, Paint… nhúng trên dòng → ảnh (chính ảnh xem trước của nó), để đứng cạnh chữ được."""
        ve, ole = x.v.find('.//' + VS + 'imagedata'), next((o for o in x.v.iter() if str(o.tag).endswith('}OLEObject')), None)
        rid = ve.get(qn('r:id')) if ve is not None else None
        if rid is None or ole is None or (ole.get('ProgID') or '').startswith('Equation') or _co(x)[1] < 40:
            return x
        from .soat_form import ma_khoi
        cu = ma_khoi(self.d.part, x.v)
        w, c = (round(v * 12700) for v in _co(x))
        self.so_ole = getattr(self, 'so_ole', 0) + 1
        v = parse_xml(f'<w:drawing xmlns:w="{qn("w:p")[1:-2]}" xmlns:wp="{WP[1:-1]}" xmlns:a="{DA[1:-1]}" xmlns:r="{qn("r:id")[1:-3]}">'
                      f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{w}" cy="{c}"/><wp:docPr id="{9100 + self.so_ole}" '
                      f'name="Hinh {self.so_ole}"/><wp:cNvGraphicFramePr/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                      f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="0" name="Hinh"/><pic:cNvPicPr/>'
                      f'</pic:nvPicPr><pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/>'
                      f'<a:ext cx="{w}" cy="{c}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
                      '</wp:inline></w:drawing>')
        for a, b in zip([m for m in cu if m[0] == 'O'], [m for m in ma_khoi(self.d.part, v) if m[0] == 'H']):
            self.dau[self.dau.index(a)] = b                 # bộ soát đối chiếu ảnh thay cho đối tượng nhúng
        return Hat('el', v, x.r)

    def _anh_trong_o(self, cac_o) -> list:
        """Ảnh nằm trong các ô chỉ có hình, bỏ ô vuông vẽ để học sinh đánh dấu."""
        return [x for c in cac_o for p in c.iter(qn('w:p')) for x in (self._ole_thanh_anh(y) if y.k == 'el' and y.v.tag == qn('w:object') else y
                                                                       for y in self._hat(p)) if _la_hinh(x) and _co_anh(x) and max(_co(x)) > 24]

    def _ds_mot_o(self, hang) -> list:
        """Bảng đúng/sai không có cột Đ, S: mỗi ý một ô vuông trống, có khi thêm cột hình, và dòng kẻ gõ ngay trong ô → các ý của
        mẫu (ô ☐ Đ ☐ S), hình nổi cạnh các ý, dòng kẻ của câu."""
        anh, ra, y = self._anh_trong_o(c for r in hang for c in r[1:]), [], []
        for r in hang:
            ke, dong = 0, []
            for p in r[0].findall(qn('w:p')):
                cham = any(t.get(qn('w:leader')) in ('dot', 'middleDot', 'underscore') for t in p.iterfind(
                    qn('w:pPr') + '/' + qn('w:tabs') + '/' + qn('w:tab')))
                if cham and not _chu_khoi(p) and p.find(qn('w:r') + '/' + qn('w:tab')) is not None:
                    ke += 1
                else:
                    dong.append(self._hat(p))
            y.append([z for i, h in enumerate(h for h in dong if got(h)) for z in ([Hat('c', ' ')] if i else []) + h])
            if ke:
                ra += [{'k': 'ds_o', 'y': y, 'anh': []}] + [{'k': 'ke'} for _ in range(ke)]
                y = []
        ra += [{'k': 'ds_o', 'y': y, 'anh': []}] if y else []
        ra[0]['anh'] = anh
        if not any('một ô trống' in t for t in self.ghi_chu):
            self.ghi_chu.append('Bảng đúng/sai kiểu một ô trống cuối mỗi ý: đổi thành ô ☐ Đ ☐ S của mẫu')
        return ra

    def _trai_bang(self, o_chu, o_anh) -> list:
        """Bảng không viền, một bên chữ một bên hình: chỉ là cách xếp chỗ → trải thành đoạn chữ, hình nổi cạnh đúng dòng nó đứng
        ngang trên bản in. Để nguyên bảng thì cả khối không gãy trang được, trang trước bị hở."""
        ra = []
        for e in o_chu:
            if e.tag == qn('w:p'):
                thut = e.find(qn('w:pPr') + '/' + qn('w:ind'))
                thut = sum(int(thut.get(qn('w:' + k)) or 0) for k in ('left', 'start', 'firstLine')) / 20 if thut is not None else 0
                for m in self._muc_doan(e):
                    if m['k'] == 'p':
                        m['h'] = [Hat('c', ' ', x.r) if x.k == 'tab' else x for x in m['h']]
                        if thut >= 54:                      # "+ ρ: …" thụt cho thẳng dấu "+" đầu tiên của dòng "Trong đó: + F: …"
                            tr = next((y['h'] for y in reversed(ra) if y['k'] == 'p' and not y.get('thut')), [])
                            v = tx(tr).find(': +') + 2
                            m['thut'] = round(rong(tr[:v]), 1) if v >= 2 and 30 <= rong(tr[:v]) <= 120 else 54
                    ra.append(m)
            elif e.tag == qn('w:tbl'):
                o, r = e.findall(qn('w:tr') + '/' + qn('w:tc')), e.find(qn('w:tr'))
                if len(o) == 1 and not _chu_khoi(e):        # ô trống để điền công thức
                    so = lambda duong, k, mac: int((e.find(duong).get(qn('w:' + k)) if e.find(duong) is not None else None) or mac) / 20
                    ra.append({'k': 'o_trong', 'rong': so(qn('w:tblGrid') + '/' + qn('w:gridCol'), 'w', 2000),
                               'cao': so(qn('w:tr') + '/' + qn('w:trPr') + '/' + qn('w:trHeight'), 'val', 480),
                               'thut': so(qn('w:tblPr') + '/' + qn('w:tblInd'), 'w', 0)})
                else:
                    ra += self._muc_bang(e)
        cao_do = lambda x: int((_neo(x).findtext(WP + 'positionV/' + WP + 'posOffset') if _neo(x) is not None else None) or 0)
        anh = sorted(self._anh_trong_o([o_anh]), key=cao_do)
        doan = [m for m in ra if m['k'] == 'p']
        noi = self.in_.tim_hinh([_co(x) for x in anh]) if self.in_ else [None] * len(anh)
        chu_ = lambda s: ''.join(c for c in s.lower() if c.isalpha())
        for n, (x, vt) in enumerate(zip(anh, noi)):
            d = chu_(self.in_.dong_ngang(*vt))[:24] if vt else ''
            m = next((m for m in doan if len(d) >= 6 and d in chu_(tx(m['h']))), None) or doan[min(len(doan) - 1, n * len(doan) // len(anh))]
            m['h'] = [_thanh_noi(x)] + m['h']
        cho = 0.0
        for m in reversed(ra):                              # chỗ dọc cạnh mỗi hình: cao hơn là cắt vào đề mục đứng dưới
            cho += m['cao'] + 6 if m['k'] == 'o_trong' else self._cao([m['h']], 110) + 1.5 if m['k'] == 'p' else 0
            if m['k'] == 'p' and any(_neo(x) is not None for x in m['h']):
                m['cho'], cho = cho, 0.0
        return ra

    def _noi(self) -> dict:
        return {k: _ten_gon(getattr(self, k)) for k in ('so_muc', 'ten_muc', 'dang', 'phan', 'so_con', 'ten_con')}

    @staticmethod
    def _trung(k: str, nhan: str, noi: dict, so=None) -> bool:
        """Chỉ định `k` của Thầy có trỏ vào câu `nhan` không. Đứng trước chữ "Câu" có thể là: số La Mã của mục (III), Dạng 2, PHẦN II, vài chữ
        trong tên đề mục (trả lời ngắn), số đề mục con (III.3), hoặc ghép (III trả lời ngắn). so = các số câu còn chờ."""
        d, c = _dia_chi(k), re.search(r'((?:Câu|CÂU|Bài|Ví dụ|VÍ DỤ|VD|Minh h(?:ọa|oạ))) *(\d+)$', nhan)
        if d is None or c is None or d[1] != c.group(1).lower().replace('hoạ', 'họa').replace('vd', 'ví dụ') or int(c.group(2)) not in (d[2] if so is None else so):
            return False
        dau = d[0]
        if dau in ('', noi['so_muc'], noi['dang'], noi['phan']):
            return True
        m = re.match(r'([ivx]{1,5})(?: |$)', dau)
        if m:
            if m.group(1) != noi['so_muc']:
                return False
            dau = dau[m.end():]
        if re.fullmatch(r'(?:dạng|phần) \S+', dau):
            return dau in (noi['dang'], noi['phan'])
        if dau.isdigit():                                   # "III.3": số của đề mục con, không phải con số trong tên đề mục
            return dau == noi['so_con']
        return f' {dau} ' in f' {noi["ten_muc"]} {noi["ten_con"]} '

    def _tra(self, ep: dict, bo=False):
        """Số Thầy ép cho câu đang mở (tỉ lệ hình, số dòng kẻ). bo: dùng xong thì thôi, câu trùng nhãn ở phần sau không bị áp theo."""
        noi = self._noi()
        k = self.nhan if self.nhan in ep else next((x for x in ep if self._trung(x, self.nhan, noi, self.ep_con.get(x) if bo else None)), None)
        if k is None:
            return None
        self.da_ep.add(k)
        if not bo:
            return ep[k]
        con = self.ep_con.get(k, set())
        con.discard(int(re.search(r'(\d+)$', self.nhan).group(1)))
        return ep[k] if con else ep.pop(k)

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
        return _thu_tu_neo(neo), con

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

    def _cao(self, muc: list, hep: float, lui: float = 20) -> float:
        """Chiều cao ước lượng (pt) của các mục chữ khi bề ngang bị hình chiếm `hep` pt. lui = 0: ước lượng thấp nhất."""
        cao = 0.0
        for h in muc:
            h = [x for x in h if _neo(x) is None]
            ct = max([_co(x)[1] for x in h if x.k == 'el'] or [0])
            cao += max(1, -(-rong(h) // max(120, R_PT - lui - hep))) * max(13.8 * self.gian, min(ct, 40) + 1)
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
        return max(0.0, c * k + 6 - self._cao(muc, w * k + 9, 0))      # sát ranh giới số dòng: thà hở thêm còn hơn hình cắt dòng kẻ

    # ── các khối của mẫu ─────────────────────────────────────────────────────
    def _het_cau(self):
        """Khép câu đang mở: nhớ khối cuối của nó, để chèn dòng kẻ Thầy bảo thêm cho câu vốn không có dòng nào."""
        if self.cau_mo is not None:
            self.cau_mo.update(cuoi=[e for e in self.body if e is not self.sect][-1], thua=self.thua)
            self.cau_mo = None

    def _them_dong_ke(self):
        """Chỉ định số dòng còn lại sau khi đi hết tài liệu = câu không có dòng kẻ nào ở file gốc → thêm vào cuối câu (sau ô "Đáp án")."""
        for k, n in list(self.ep_dong.items()):
            for so in sorted(self.ep_con.get(k, ())):
                ung = [c for c in self.cac_cau if self._trung(k, c['nhan'], c['noi'], {so})]
                if len(ung) != 1:
                    self.ghi_chu.append(f'Thêm dòng kẻ "{k}": ' + (f'số {so} trùng {len(ung)} câu, ghi rõ mục, vd "III trả lời ngắn Câu {so}"' if ung else
                                                                 f'không thấy câu số {so}'))
                    self.da_ep.add(k)
                    continue
                c = ung[0]
                self.da_ep.add(k)
                if not n or c['ke']:
                    continue
                self.B.vd, cu = c['vd'], list(self.body)
                self._dem(c['thua'])
                self._ke(n)
                self.B.vd = False
                for e in reversed([e for e in self.body if e not in cu]):     # vừa ghi ở cuối tài liệu: dời về ngay sau câu
                    c['cuoi'].addnext(e)
                c['ke'] = n
                self.cum_ke.append((c['nhan'], n, False))
                self.doi_dong.append((self._ten_day(c), 0, n))

    def chua_ke(self) -> list:
        """Câu trả lời ngắn, tự luận không có dòng kẻ nào (file gốc cũng không có) → [(mục, 'Câu 1, 3, 4')], để hỏi Thầy có thêm không."""
        ra = {}
        for c in self.cac_cau:
            if not c['ke'] and not c['vd'] and (c['ngan'] or re.search('trả lời ngắn|tự luận', c['noi']['ten_con'] + ' ' + c['noi']['ten_muc'])):
                ra.setdefault(c['muc'], []).append(c['nhan'])
        return [(k, v[0] + ''.join(', ' + re.sub(r'^.*?(\d+)$', r'\1', x) for x in v[1:])) for k, v in ra.items()]

    @staticmethod
    def _ten_day(c) -> str:
        """Tên câu kèm mục, để đọc báo cáo biết đúng câu nào: "III · Câu trắc nghiệm trả lời ngắn · Câu 3"."""
        return ' · '.join(x for x in (c['muc'], c['nhan']) if x)

    def _het_vd(self):
        self._het_cau()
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
        self.dang, self.so_muc, self.ten_muc, self.so_con, self.ten_con = '', so or '', ten, '', ''
        if so:
            self.B.muc_lon(so, ten)
            return
        p = self.B.doan(mau.K_MUC_LON)
        chu(p.add_run(ten), gian=0.4)
        chen(p.runs[0]._r.get_or_add_rPr(), el('caps'), _RPR)

    def _van(self, h, mau_dau=None, dan=False, truoc=1.5, thut=0, cho=0.0):
        """thut = thụt trái (pt) · cho = chiều cao phần chữ nằm cạnh hình nổi (0 = không rõ)."""
        neo, h = self._tach_neo(h)
        h = got(h)
        p = self.B.doan(mau.K_VAN_BAN)
        p.paragraph_format.space_before = Pt(3 if mau_dau else truoc)
        t, hep = tx(h), 0.0
        for x in neo:
            k = min(0.85, 0.42 * R_PT / max(1, _co(x)[0]))
            if cho:
                k = min(k, max(HINH_NHO_NHAT, (cho - 5) / max(1, _co(x)[1])))
            hep = max(hep, _co(x)[0] * k + 9)
            self._dat_neo(x, k)
            self.ghi(p, [x])
        if t.startswith('▪') or thut:
            p.paragraph_format.left_indent = Pt(thut or 18)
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
        self._het_cau()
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
        self.cau_mo = {'nhan': self.nhan, 'noi': self._noi(), 'muc': ' '.join(x for x in (self.so_muc or self.ten_muc, self.dang, re.sub(r'\s*\(.*', '', self.ten_con)) if x),
                       'vd': vd, 'ke': 0, 'ngan': bool(self.no_dap_an), 'cuoi': None, 'thua': 0.0}
        self.cac_cau.append(self.cau_mo)
        p = self.B.doan(mau.K_CAU, dau_khung=True)
        for x in neo:
            self.ghi(p, [x])
        sau, mau_nhan, them = h[m.end():], mau.AMBT if vd else mau.NAVY, []
        sau = _mot_cach([Hat('c', ' ', x.r) if x.k == 'tab' else x for x in sau])
        m2 = NGUON.match(tx(sau)) if vd else None
        if m2:
            them, sau = got(sau[:m2.end()]), sau[m2.end():]
            while them and them[-1].v == ':':
                them.pop()
        while sau and sau[0].k == 'c' and sau[0].v in ': \u00a0':     # "Câu 21: :" gõ thừa dấu hai chấm sau nhãn
            sau = sau[1:]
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

    def _y(self, h, o=False, nhan=None, bot=0.0, co_hinh=None, le=False) -> float:
        """co_hinh = tỉ lệ thu hình nổi (None: tự chọn) · le = mọi dòng của ý dừng trước mép hình, để các ô Đ / S thẳng một cột."""
        neo, h = self._tach_neo(h)
        for x in neo:
            self._dat_neo(x, co_hinh or min(0.8, 0.3 * R_PT / max(1, _co(x)[0])))
        bot = max([bot] + [_co(x)[0] + 9 for x in neo])
        h = got(h)
        m = NHAN_Y.match(tx(h))
        if m:
            nhan, h = m.group(1), h[m.end():]
        p = self.B.doan(mau.K_Y)
        if le and bot:
            p.paragraph_format.right_indent = Pt(bot)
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

    def _doc_mot_dong(self) -> bool:
        """F10: phần này để mỗi phương án một dòng."""
        noi = self._noi()
        k = next((k for k in self.pa_doc if k == '*' or k in (noi['dang'], noi['phan']) or self._trung(k, self.nhan, noi)), None)
        self.da_ep.add(k)
        return k is not None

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
        mot = self._doc_mot_dong()
        n = 1 if mot else 4 if mx <= w / 4 - 3 else 2 if mx <= w / 2 - 3 else 1
        for s in range(0, len(moi), n):
            p = self.B.doan(mau.K_PHUONG_AN)
            if self.cach_hinh and mot and s + n < len(moi):
                p.paragraph_format.keep_with_next = True    # câu tính toán: bốn phương án và chỗ làm bài bên cạnh ở cùng một trang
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

    def _hang_hinh(self, neo):
        """Mấy hình đứng cạnh nhau → một hàng hình nằm trên dòng, đúng thứ tự trái → phải."""
        k = min(0.85, (R_PT - 14 - 8 * len(neo)) / max(1, sum(_co(x)[0] for x in neo)))
        p = self.B.doan(mau.K_HINH)
        for n, x in enumerate(neo):
            self._co_gian(_vao_dong(x), k)
            if n:
                p.add_run('  ')
            self.ghi(p, [x])

    def _o_trong(self, m):
        """Ô trống cho học sinh điền công thức: bảng một ô (đoạn có viền thì Word bỏ mất cạnh phải khi đứng cạnh hình nổi)."""
        rong_, thut = round(m['rong'] * 20), round(min(m['thut'], R_PT - m['rong'] - 160) * 20)     # 160 pt bên phải dành cho hình nổi
        t = self.d.add_table(1, 1)
        t.style = None
        t.cell(0, 0).paragraphs[0].style = mau.K_VAN_BAN
        t.cell(0, 0).paragraphs[0].paragraph_format.space_before = Pt(0)
        t.rows[0].height = Pt(m['cao'])
        t, pr = t._tbl, t._tbl.tblPr
        for x in list(pr):
            pr.remove(x)
        bd = OxmlElement('w:tblBorders')
        for n in ('top', 'left', 'bottom', 'right'):
            bd.append(el(n, val='single', sz=6, space=0, color=mau.AZ))
        for x in (el('tblW', w=rong_, type='dxa'), el('tblInd', w=thut, type='dxa'), bd, el('tblLayout', type='fixed')):
            chen(pr, x, _TBLPR)
        for x in [*t.iter(qn('w:gridCol')), *t.iter(qn('w:tcW'))]:
            x.set(qn('w:w'), str(rong_))
        truoc = t.getprevious()
        if truoc is not None and truoc.tag == qn('w:p'):
            docx.text.paragraph.Paragraph(truoc, self.d._body).paragraph_format.space_after = Pt(3)

    def _bang_ds_o(self, m):
        """Các ý của bảng một ô trống; hình của đề hoặc hình ở cột phải đứng cạnh, thu vừa chiều cao các ý (F3)."""
        anh, k = [_thanh_noi(x) for x in m['anh']], None
        if anh and (self.bot or len(anh) > 1):              # bên phải đã có hình của đề, hoặc nhiều hình: cho xuống một hàng riêng
            self._hang_hinh(anh)
            anh = []
        if anh:
            w, c = _co(anh[0])
            k = self._tra(self.ep_hinh)
            if k is None:
                k = min(HINH_TO_NHAT, 0.36 * R_PT / max(1, w))
                cao = lambda k: max(c * k + 5, self._cao(m['y'], w * k + 86))
                if self.cach_hinh:                          # hình to: chữ gãy dòng mà cả khối vẫn thấp → lấy cỡ to nhất trong các cỡ thấp nhất
                    co = [k - 0.05 * n for n in range(20) if k - 0.05 * n >= HINH_NHO_NHAT - 1e-6] or [k]
                    k = next(x for x in co if cao(x) <= min(map(cao, co)) + 3)
                while not self.cach_hinh and k > HINH_NHO_NHAT and c * k + 5 > self._cao(m['y'], w * k + 86):
                    k -= 0.05
            self.thua = max(0.0, c * k + 8 - self._cao(m['y'], w * k + 86))
        bot = self.bot
        if anh and self.cach_hinh:
            bot = w * k + 9
            bot += self._lui_o(m['y'], R_PT - bot - 23)
        for h in m['y']:
            bot, anh = self._y(anh + h, True, None, bot, k, True), []

    @staticmethod
    def _lui_o(y, rong_y) -> int:
        """Thu hẹp thêm bao nhiêu pt để không ý nào có ô Đ / S rơi xuống đứng lẻ một dòng, mà tổng số dòng không tăng."""
        def xep(b):
            dong = le = 0
            for r in (rong(got(h)) for h in y):
                n = max(1, -(-r // b))
                cuoi = r - (n - 1) * b
                chat = n > 1 and cuoi < 18                  # bề rộng chỉ là ước lượng: sát mép thì coi như chưa gãy dòng
                le += r + 54 > b and (cuoi + 54 > b or chat)
                dong += n + (cuoi + 54 > b)
            return dong, le
        dong0, le0 = xep(rong_y)
        return next((x for x in range(0, 70, 10) if xep(rong_y - x) <= (dong0, 0) and not xep(rong_y - x)[1]), 0) if le0 else 0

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

    def _dong_nen(self, t):
        self.so_con, self.ten_con = '', t
        p = self.B.doan(mau.K_VAN_BAN)
        khung.dat_nen(p._p, mau.TINT)
        p.paragraph_format.space_before, p.paragraph_format.keep_with_next = Pt(3), True
        chu(p.add_run(t), dam=True, mau_chu=mau.AZT)

    def _ke(self, n):
        for _ in range(n):
            self.B.doan(mau.K_DONG_CHAM)

    def _dem(self, pt):
        if pt >= 3:
            khung._dong_nho(self.B.doan(mau.K_DE), round(pt))

    # ── đi tuần tự ───────────────────────────────────────────────────────────
    def dung(self):
        M = self._doc()
        self._chu_hinh(M)
        self._gan_dong_ke(M)
        if self.sua:
            self.sua(self, M)
        if self.danh_so_lai:
            self._danh_so(M)
        i = 0
        while i < len(M):
            i = self._mot_muc(M, i)
        if not self.co_ten:                                 # file không có tên bài: đặt ở đầu tài liệu
            cu = list(self.body)
            self._ten_bai(self.tieu_de or 'TÀI LIỆU BÀI TẬP')
            for k, e in enumerate([e for e in self.body if e not in cu]):
                self.body.remove(e)
                self.body.insert(k, e)
        self._het_cau()
        self._them_dong_ke()
        self._xep_hinh_day()
        self._giu_hinh()
        for k in [*self.ep_hinh, *self.ep_dong]:
            if k not in self.da_ep:
                self.ghi_chu.append(f'Không thấy câu "{k}" để chỉnh (hình / dòng kẻ): ghi nhãn đúng như trong tài liệu, vd "PHẦN II Câu 5"')
        for k, ten in self.pa_doc.items():
            if k not in self.da_ep:
                self.ghi_chu.append(f'Không thấy câu trắc nghiệm nào trong phần "{ten}" để xếp mỗi phương án một dòng: ghi tên như đề mục, vd "Dạng 2"')
        from .soat_form import ma_khoi
        self.ma_bo = [m for _, v in self.da_bo if not isinstance(v, str) for m in ma_khoi(self.d.part, v)]
        return self.d

    def doi_dau(self, cu: str, moi: str, tu: int = 0) -> int:
        """Đổi `cu` thành `moi` trong dấu vân của file nguồn (chỗ đầu tiên kể từ hạt thứ `tu`); trả vị trí ngay sau, -1 = không thấy."""
        from .soat_form import _BO_QUA
        a, b = ([c for c in x if not _BO_QUA.match(c)] for x in (cu, moi))
        for i in range(tu, len(self.dau) - len(a) + 1):
            if self.dau[i] == a[0] and self.dau[i:i + len(a)] == a and not (a[-1].isdigit() and i + len(a) < len(self.dau) and
                                                                           self.dau[i + len(a)].isdigit()):
                self.dau[i:i + len(a)] = b
                return i + len(b)
        return -1

    def _danh_so(self, M):
        """F12: Câu, Bài chạy lại từ 1 sau mỗi đề mục; Ví dụ (Minh họa) chạy suốt tài liệu."""
        from .soat_form import _BO_QUA
        dem, vt = {}, 0
        for m in M:
            chu_ = got(_bo_neo(m['h'])) if m['k'] == 'p' else []
            t = tx(chu_).strip()
            loai = 'de_muc' if m['k'] == 'de_muc' or any(_chu_khung(x) for x in m.get('h', ())) else self._loai(m, chu_, t)
            if loai in ('de_muc', 'tieu_muc', 'ten_bai', 'la_ma', 'nen', 'hoa') or (loai == 'so' and t[0].isdigit()):
                dem = {k: n for k, n in dem.items() if LA_VD.match(k)}
                continue
            c = NHAN_CAU.match(t) if loai == 'cau' else None
            if c is None:
                if m['k'] == 'p' and re.search(r'(?:Câu|câu|Bài|bài|Ví dụ|ví dụ) \d+', t):
                    self.ghi_chu.append(f'Có chỗ nhắc số câu trong nội dung, chưa đổi theo số mới: "{t[:70]}"')
                continue
            loai, cu = re.match(r'(.+?)\s*(\d+)', c.group(1)).groups()
            khoa = 'Ví dụ' if LA_VD.match(loai) and not loai.startswith('Minh') else loai.capitalize()
            dem[khoa] = moi = dem.get(khoa, 0) + 1
            self.doi_so.append((f'{loai} {int(cu)}', f'{loai} {moi}'))
            h = m['h']
            i = next(i for i, x in enumerate(h) if x.k == 'c' and x.v.isdigit())
            j = i
            while j < len(h) and h[j].k == 'c' and h[j].v.isdigit():
                j += 1
            sau = ''                                        # "Câu 1: (14.7 CTST)": số của nhãn dính liền số của đề, phải dò kèm chữ sau
            for x in h[j:]:
                if x.k != 'c' or len(sau) >= 8 or (x.v == '.' and sau):
                    break
                sau += '' if _BO_QUA.match(x.v) else x.v
            k = self.doi_dau(loai + cu + sau, loai + str(moi) + sau, vt)
            if k < 0:
                self.ghi_chu.append(f'{loai} {int(cu)} → {moi}: không dò được trong file nguồn, đối chiếu tay')
            vt = max(vt, k)
            m['h'] = h[:i] + [Hat('c', c, h[i].r) for c in str(moi)] + h[j:]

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
            if n and (e := self._tra(self.ep_dong, bo=True)) is not None:
                self.doi_dong.append((self._ten_day(self.cau_mo or {'muc': '', 'nhan': self.nhan}), n, e))
                n = e
            if n:
                if self.cau_mo is not None:
                    self.cau_mo['ke'] += n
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
        if k == 'ds_o':
            self._bang_ds_o(m)
            return i + 1
        if k == 'so_do':
            self._so_do(m)
            return i + 1
        if k == 'de_muc':                                   # đề mục do self.sua đặt: cap 1 = mục La Mã, 2 = đề mục con, 3 = dòng nền nhạt
            self._het_vd()
            if m['cap'] == 1:
                self._muc(m['ten'], m['so'])
            elif m['cap'] == 2:
                self.B.tieu_muc(m['so'], m['ten'])
                self.so_con, self.ten_con = m['so'], m['ten']
            else:
                self._dong_nen(m['ten'])
            return i + 1
        if k == 'o_trong':
            self._het_vd()
            self._o_trong(m)
            return i + 1
        if k == 'o_dap_an':
            if m['troi']:
                self.no_dap_an += 1                         # bảng nổi thuộc về đoạn đứng SAU nó
            else:
                self.B.o_dap_an()
                if self.cau_mo is not None:
                    self.cau_mo['ngan'] = True
                self.thua = max(0.0, self.thua - 17)        # ô này đã đứng cạnh phần hình còn thừa: đừng chừa chỗ lần nữa
            return i + 1
        return self._doan(M, i)

    @staticmethod
    def _loai(m, chu_, t) -> str:
        """Đoạn chữ này là gì: 'tieu_muc' (Dạng n, PHẦN n) · 'ten_bai' · 'la_ma' · 'cau' · 'chu_y' · 'nen' (dòng nền màu) · 'hoa' (IN HOA) · 'so'
        ("1. …" in đậm) · '' = chữ thường. Dùng chung cho dựng (_doan) và đánh số lại (_danh_so): hai nơi phải hiểu như nhau."""
        if not t:
            return ''
        dam_het = all(dam(x) for x in chu_ if x.k == 'c' and x.v.strip()) and any(x.k == 'c' for x in chu_)
        gon = dam_het and len(t) <= 110
        hoa = sum(c.isupper() for c in t) > 0.8 * max(1, sum(c.isalpha() for c in t))
        nhan = NHAN_CAU.match(t)
        if TIEU_MUC.match(t) and (dam_het or m['nen']):
            return 'tieu_muc'
        if gon and hoa and TEN_BAI_DU.match(t):
            return 'ten_bai'
        gon = gon and '\ufffc' not in t
        if gon and DAU_LA_MA.match(t) and (hoa or len(t) < 60):
            return 'la_ma'
        if nhan and (nhan.group(2) or dam(chu_[0]) or m.get('cau')):
            return 'cau'
        if CHU_Y.match(t) and dam(chu_[0]):
            return 'chu_y'
        if gon and m['nen']:
            return 'nen'
        if gon and hoa and len(t.split()) >= 2:
            return 'hoa'
        if gon and not LA_PA.match(t) and re.match(r'^(?:\d{1,2}|[a-zđ])\s*[.)]\s*\S', t):
            return 'so'
        return ''

    def _doan(self, M, i) -> int:
        h = M[i]['h']
        manh = [t for x in h for t in _chu_khung(x)]
        if manh:                                            # đề mục vẽ bằng khung chữ
            h = [x for x in h if not _chu_khung(x)]
            for x in [x for x in h if _la_hinh(x) and (not _co_anh(x) or (
                    _neo(x) is None and _co(x)[1] <= 48 and _co(x)[0] > 0.6 * R_PT))]:
                self.da_bo.append(('nền, nét trang trí của đề mục', x.v))
                h.remove(x)
            ten, so_ = next((t for t in manh if CHU_BAI.match(t)), None), next((t for t in manh if SO_MUC.match(t)), None)
            if ten and so_:                                 # "Chủ đề" và "19" nằm ở hai khung riêng
                manh = [f'{ten} {so_}' if t == ten else t for t in manh if t != so_]
                so_ = None
            dang = next((t for t in manh if re.fullmatch('Dạng|DẠNG', t)), None) if so_ else None
            bai, so = next((t for t in manh if TEN_BAI.match(t)), None), next((t for t in manh if LA_MA.match(t)), None)
            if bai:
                self._ten_bai(bai.rstrip('.: ') + '. ' + ' '.join(t for t in manh if t != bai))
            elif so:
                self._muc(' '.join(t for t in manh if t != so), so)
            elif '…' in ''.join(manh) or '...' in ''.join(manh):    # chỗ điền khuyết trong khung chú thích: là câu chữ, không phải đề mục
                self._het_vd()
                self._van([Hat('c', c, ()) for c in ' '.join(manh)])
            elif dang:
                self._het_vd()
                self.dang = f'{dang} {so_.rstrip(".)")}.'
                self.so_con, self.ten_con = '', ' '.join(t for t in manh if t not in (dang, so_))
                self.B.tieu_muc(self.dang, self.ten_con)
            elif so_ and len(manh) > 1:                     # đề mục đánh số thường nằm dưới mục La Mã: kiểu đề mục con của mẫu
                self._het_vd()
                self.dang = ''
                self.so_con, self.ten_con = so_.rstrip('.)'), ' '.join(t for t in manh if t != so_)
                self.B.tieu_muc(self.so_con + '.', self.ten_con)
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
            elif len(neo) > 1 and not self.trong_cau and i + 1 < len(M) and M[i + 1]['k'] == 'cum_trong' \
                    and 14 * M[i + 1]['n'] > 0.5 * max(_co(x)[1] for x in neo):     # file gốc chừa chỗ ngay đây cho hàng hình
                self._hang_hinh(neo)
            else:
                self._day_hinh(M, i, neo)
            return i + 1
        if not t.strip('\ufffc \t.') and '\ufffc' in t:
            if rong(chu_) <= 8:
                self.da_bo.append(('khối rỗng', [x.v for x in chu_ if x.k == 'el']))
            else:
                self._hinh(h)
            return i + 1
        loai = self._loai(M[i], chu_, t)
        if loai == 'tieu_muc':
            mt = TIEU_MUC.match(t)
            self._het_vd()
            self.B.tieu_muc(mt.group(1), t[mt.end():].strip())
            self.so_con, self.ten_con = '', t[mt.end():]
            self.dang = mt.group(1)
            self.phan = mt.group(1).strip(' .:') if mt.group(1).upper().startswith('PHẦN') else self.phan if mt.group(1).startswith('Dạng') else ''
            self._day_hinh(M, i, self._tach_neo(h)[0])
            return i + 1
        if loai == 'ten_bai':
            self._ten_bai(t)
            self._day_hinh(M, i, self._tach_neo(h)[0])
            return i + 1
        if loai == 'la_ma':
            self._muc(*DAU_LA_MA.match(t).groups()[::-1])
            self._day_hinh(M, i, self._tach_neo(h)[0])
            return i + 1
        if loai == 'cau':
            sau = []
            for j in range(i + 1, len(M)):
                if M[j]['k'] == 'ds_o':
                    sau += M[j]['y']
                    continue
                if M[j]['k'] != 'p' or NHAN_CAU.match(tx(got(_bo_neo(M[j]['h'])))):
                    break
                sau.append(M[j]['h'])
            self._mo_cau(h, sau)
            return i + 1
        if loai == 'chu_y':
            self._het_vd()
            p = self._van(h, mau.AMBT, M[i]['dan'])
            if not t.split(':', 1)[1].strip():
                p.paragraph_format.keep_with_next = True    # "Chú ý:" đứng một mình là tiêu đề: không để lẻ cuối trang
            return i + 1
        if loai == 'nen':
            self._het_vd()
            self._dong_nen(t)
            self._day_hinh(M, i, self._tach_neo(h)[0])
            return i + 1
        if loai == 'hoa':
            self._muc(t)
            self._day_hinh(M, i, self._tach_neo(h)[0])
            return i + 1
        if loai == 'so':
            self._het_vd()
            self.so_con, self.ten_con = re.split(r'\s*[.)]\s*', t, maxsplit=1)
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
        self._van(h, None, M[i]['dan'], thut=M[i].get('thut', 0), cho=M[i].get('cho', 0))
        return i + 1

    @staticmethod
    def _cao_doan(p, hep) -> float:
        """Chiều cao (pt) của một đoạn đã ghi ra, kể cả công thức cao và khoảng hở; hep = bề ngang bị hình nổi chiếm."""
        if p.style.name == mau.K_DONG_CHAM:
            return 17.0
        f, k = p.paragraph_format, p.style.paragraph_format
        ho = sum(v.pt for v in (f.space_before if f.space_before is not None else k.space_before, f.space_after if f.space_after is not None
                                else k.space_after) if v is not None)
        if hasattr(f.line_spacing, 'pt'):                   # dòng đệm nhỏ: chiều cao ghi đúng bằng số
            return f.line_spacing.pt + ho
        khoi = [_co(Hat('el', x)) for x in p._p.iter(qn('w:object'))] + [
            tuple(int(x.get(a)) / 12700 for a in ('cx', 'cy')) for x in p._p.iter(WP + 'extent') if x.getparent().tag == WP + 'inline']
        t = p.text.split('\t')[0] if p.style.name == mau.K_Y else p.text      # ô Đ / S sau dấu tab nằm cùng dòng
        n = max(1, -(-(len(t) * 5.6 + sum(w for w, _ in khoi)) // max(120, R_PT - 20 - hep)))
        return 13.8 * (n - 1) + max([13.8] + [c + 2 for _, c in khoi]) + ho

    def _xep_hinh_day(self):
        """F3: đoạn có từ hai hình nổi, hoặc hình nổi phía trên còn thò xuống ngang đoạn này → các hình của đoạn thành một hàng riêng ở dưới."""
        con, rong_tren = 0.0, 0.0                           # phần hình nổi phía trên còn thò xuống (pt), bề rộng của nó
        for e in list(self.body):
            if e.tag != qn('w:p'):
                con = 0.0
                continue
            p = docx.text.paragraph.Paragraph(e, self.d._body)
            t = e.getprevious()
            if self.cach_hinh and con > 1 and p.style.name in (mau.K_CAU, mau.K_MUC_LON, mau.K_TIEU_MUC) and t is not None and t.tag == qn('w:p'):
                docx.text.paragraph.Paragraph(t, self.d._body).paragraph_format.space_after, con = Pt(round(con, 1)), 0.0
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
                    _vao_dong(Hat('el', r))
                    if len(q.findall(qn('w:r'))):
                        q.append(parse_xml('<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:t xml:space="preserve">  </w:t></w:r>'))
                    q.append(r)
                    self._co_gian(Hat('el', r), k)
                e.addnext(q)
                p.paragraph_format.keep_with_next = True    # đoạn chữ và hàng hình của nó đi cùng nhau
                con = max(0.0, con - 14 - max(c for _, c in co) * k)
                continue
            con = max([con] + [c + (10 if self.cach_hinh else 6) for _, c in co])
            if noi:
                rong_tren = co[0][0] + 9
            cao = 17 if p.style.name == mau.K_DONG_CHAM else 14 * max(1, -(-len(p.text) * 5.6 // max(120, R_PT - 20 - (rong_tren if con else 0))))
            cao = max([cao] + [int(x.get('cy')) / 12700 for x in e.iter(WP + 'extent') if x.getparent().tag == WP + 'inline'])
            cao = self._cao_doan(p, rong_tren if con else 0) if self.cach_hinh else cao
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
                cao += self._cao_doan(q, w) if self.cach_hinh else 17 if q.style.name == mau.K_DONG_CHAM else 14 * max(
                    1, -(-len(q.text) * 5.6 // (R_PT - w - 20)))
                if cao < can:
                    q.paragraph_format.keep_with_next = True
                    t = q._p.getnext()
                    if t is not None and t.tag == qn('w:tbl') and len(t.findall(qn('w:tr'))) == 1 and not _chu_khoi(t):
                        cao += max([int(x.get(qn('w:val')) or 0) for x in t.iter(qn('w:trHeight'))] or [280]) / 20 + 3
                        for z in t.iter(qn('w:p')) if cao < can else ():       # ô trống điền công thức nằm cạnh hình
                            docx.text.paragraph.Paragraph(z, self.d._body).paragraph_format.keep_with_next = True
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
             hinh=None, dong=None, luu_word: bool = True, bao=lambda buoc: None, pa_doc=(), danh_so_lai=False, sua=None,
             cach_hinh=False) -> dict:
    """trang = (đầu, cuối) hoặc None (cả file) · hinh = {'Minh họa 18': 0.8} · dong = {'PHẦN II Câu 2': 4} (chỉ khi Thầy yêu cầu)
    · pa_doc = ['Dạng 2', 'III Câu 18-30'] (F10) · danh_so_lai (F12), sua, cach_hinh: xem _Dung · bao(bước): nơi nhận lời báo tiến độ (app)."""
    from .doc_san import BanNhap, gan_doc_san
    from .soat_form import soat_dai, soat_hinh, soat_noi_dung
    from .xem_trang import trang_can_xem
    nguon, trang = os.path.abspath(nguon), tuple(trang) if trang else None      # [1, 28] và (1, 28) phải dùng chung một bản cắt đã cất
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
                so_goc, dau_file, chu_in = len(f), f[0].get_text()[:600], [p.get_text() for p in f]
            if trang and c['lech']:
                thieu.append(f'File lưu {c["luu"]} trang, Word in lại thành {c["tong"]}: đã lấy trang {trang[0]}–{trang[1]} theo số trang '
                             f'Thầy thấy khi mở file (ở bản in là {trang[0] - c["lech"]}–{trang[1] - c["lech"]})')
            elif trang and c['luu'] and c['luu'] != c['tong']:
                thieu.append(f'File lưu {c["luu"]} trang nhưng Word in lại thành {c["tong"]}: số trang có thể lệch so với màn hình của '
                             'Thầy, đối chiếu dòng đầu và dòng cuối đã lấy')
        except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired) as e:
            if trang:
                raise ValueError(f'Chưa cắt được trang {trang[0]}–{trang[1]}: {e}')
            c, ke, so_goc, dau_file, chu_in = {'docx': nguon, 'cat': None}, None, None, '', None
            thieu.append(f'Không dùng được Word ({e}) nên số dòng kẻ lấy theo số đoạn trong file, CHƯA đối chiếu với bản in gốc')
        khoi = khoi or _doan_khoi(nguon, dau_file)
        b = _Dung(c['docx'], ke, khoi, tieu_de, gian, hinh, dong, c['cat'], c.get('pdf'), pa_doc, danh_so_lai, sua, cach_hinh)
        bao('Đang dựng theo mẫu')
        d = b.dung()
        _bo_lien_ket_thua(d)
        moi = os.path.join(tmp, 'moi.docx')
        chep_khong_nen(d, moi)
        loi, nghi = soat_dai(b.chu_nguon, chu_in) if chu_in and trang else ([], [])
        thieu += nghi
        loi += soat_noi_dung(b.dau, moi, b.da_bo, b.ma_bo)
        so_in, so_ra = sum(n for _, n in ke or []), sum(n for _, n, _ in b.cum_ke)
        so_in += sum(m - c for _, c, m in b.doi_dong)       # Thầy bảo thêm, bớt dòng ở câu nào thì mốc so đổi theo đúng câu đó
        if so_ra < so_in:                                   # F2 là điều giữ cứng: thiếu là lỗi, không phải lời nhắc
            loi.append(f'THIẾU DÒNG KẺ: phải có {so_in} dòng, bản mới chỉ có {so_ra}')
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
            kq['pdf'] = _giao(os.path.join(tmp, 'moi.pdf'), thu_muc, goc_ten, thieu)
        if luu_word or not r['ok']:
            nen = os.path.join(tmp, 'giao.docx')
            chep_nen(moi, nen)
            kq['docx'] = _giao(nen, thu_muc, goc_ten, thieu)
        kq.update(khoi=khoi, so_trang_goc=so_goc, so_trang=r['so_trang'], loi=loi + loi_hinh, ghi_chu=thieu + b.ghi_chu + luu_y,
                  da_bo=[(ly, v if isinstance(v, str) else '') for ly, v in b.da_bo], cum_ke=b.cum_ke,
                  so_dong_ke=sum(n for _, n, _ in b.cum_ke), doi_so=[x for x in b.doi_so if x[0] != x[1]], da_doi=b.da_doi,
                  doi_dong=b.doi_dong, chua_ke=b.chua_ke(),
                  pham_vi=[x.replace('\ufffc', '…')[:90] for x in (b.chu_nguon[0], b.chu_nguon[-1])] if b.chu_nguon else [])
        return kq
    finally:
        if nhap is not None:
            nhap.dong()
        shutil.rmtree(tmp, ignore_errors=True)


def _bam(p: str) -> str:
    with open(p, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()


def _giao(nguon: str, thu_muc: str, ten: str, ghi_chu: list) -> str:
    """Lưu file giao Thầy → đường dẫn. Đã có file cùng tên mà đúng là bản máy giao lần trước, chưa ai sửa → THAY luôn, máy Thầy chỉ còn một bản
    (Thầy chốt 29/12/2026). Thầy đã sửa tay, đang mở, hoặc không rõ của ai → giữ nguyên, bản mới lưu thành "(1)"."""
    from . import _app
    duoi, kho = os.path.splitext(nguon)[1], _app.kho_doc_san()
    so_, da = os.path.join(os.path.dirname(kho), 'doi_form_da_giao.json') if kho else None, {}
    try:
        with open(so_, encoding='utf-8') as f:
            da = {k: v for k, v in json.load(f).items() if os.path.exists(k)}
    except (OSError, ValueError, TypeError):
        pass
    p = os.path.join(thu_muc, ten + duoi)
    if os.path.exists(p):
        if da.get(p) == _bam(p):
            try:
                shutil.copyfile(nguon, p)
                ghi_chu.append(f'Đã thay bản cũ cùng tên ({duoi[1:]}): bản máy giao lần trước, Thầy chưa sửa gì')
            except PermissionError:
                ghi_chu.append(f'Bản cũ ({duoi[1:]}) đang mở nên chưa thay được: bản mới lưu tên khác, Thầy đóng rồi xoá bản cũ')
                p = None
        else:
            ghi_chu.append(f'Đã có file {duoi[1:]} cùng tên mà Thầy đã sửa, hoặc không phải máy giao: giữ lại, bản mới lưu tên khác')
            p = None
    if p is None or not os.path.exists(p):
        p = _ten_trong(thu_muc, ten, duoi)
        shutil.copyfile(nguon, p)
    da[p] = _bam(p)
    try:
        with open(so_, 'w', encoding='utf-8') as f:
            json.dump(da, f, ensure_ascii=False, indent=1)
    except (OSError, TypeError):
        pass
    return p


def _ten_trong(thu_muc, ten, duoi):
    """Không đè file có sẵn (Thầy có thể đã sửa tay trên đó): trùng tên → "(1)", "(2)"…"""
    p, i = os.path.join(thu_muc, ten + duoi), 0
    while os.path.exists(p):
        i += 1
        p = os.path.join(thu_muc, f'{ten} ({i}){duoi}')
    return p
