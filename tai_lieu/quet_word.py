# -*- coding: utf-8 -*-
"""NHẬN DẠNG đề / tài liệu trong file Word có sẵn → Document của app (bước 2 của đường GĐ 4).

    kq = quet(document)      # docx.Document → KetQua(doc, kho, …)

Công thức, hình, bảng chỉ là ký tự đại diện trong chữ (kho_word), nên Document này đi qua đúng khâu lập khối
(noi_dung.lap_khoi) như tài liệu soạn trong app. Luật nhận câu / phương án / phần / ví dụ / câu ghép lấy của
bộ nhập đề qua _app.py; ở đây chỉ có những gì riêng của Word:

W1  CÂU: "Câu n", "Bài n", "Ví dụ n" (gõ tay hoặc số tự động). Số trần "1." chỉ là câu khi cả file không có
    chữ "Câu n". Số câu giữ đúng như file gốc, kể cả số hai tầng "Câu 1.5".
W2  PHƯƠNG ÁN: A–D theo đúng thứ tự, mỗi dòng 1 / 2 / 4 phương án; chữ cái không phải chữ đang chờ thì không phải
    phương án ("A. Dòng điện xoay chiều" đứng sau một câu đã đủ A–D là tiêu đề mục). Câu có hơn 4 ý a) b)… thì
    các ý nằm nguyên trong đề — không bỏ ý nào.
W3  ĐÁP ÁN có sẵn: nhãn gạch chân / dấu * / màu khác hẳn các nhãn còn lại; bảng đáp án cuối file; dòng "Chọn B",
    "Đáp án: 2,5" trong lời giải. Các nguồn trái nhau → lấy theo thứ tự đó và GHI CHÚ. Không suy đoán thêm.
W4  LỜI GIẢI: từ dòng "Lời giải", "Hướng dẫn giải", "Giải", "Chọn B"… tới câu / tiêu đề kế tiếp. Phần "HƯỚNG DẪN
    GIẢI CHI TIẾT / ĐÁP ÁN" ở cuối file được ghép về từng câu theo phần + số câu; đề chép lại ở đó thì bỏ. Mẩu
    không ghép được vào câu nào vẫn giữ, nhưng CHỈ in ở Bản GV.
W5  AN TOÀN CHO BẢN HS: chữ có dấu hiệu là lời giải mà không rõ thuộc đâu → coi là lời giải. Màu, gạch chân, in
    đậm cả phương án (dấu vết đánh đáp án) không được mang sang.
W6  KHÔNG IM LẶNG BỎ GÌ: mọi dòng bị bỏ đều vào kq.bo kèm lí do (khung đầu đề, "HẾT", dòng chấm cũ, đề chép lại).
W7  HÌNH NỔI neo ở phương án cuối của câu trước nhưng câu sau mới nhắc "hình bên" → thuộc câu sau.
W8  MỨC ĐỘ in sẵn "(NB)", "(TH)" trong file gốc: ghi lại để đối chiếu, KHÔNG tự coi là mức Thầy đã duyệt.
"""
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from . import _app
from .doc_word import BoDoc, Chuoi, Dong
from .kho_word import KHOI_RE, chi_chu, la_khoi
from .noi_dung import _DANG_RE, _PP_RE, _CHI_BAI_TAP, _CHI_LY_THUYET, _Y_LA_CAU_HOI, _SO_RE

# ── nhãn câu ─────────────────────────────────────────────────────────────────
_SAO = _app.SAO                 # câu khó: "Câu 31*.", "Câu *31.", "Câu 31.* …" — dấu sao không thuộc số câu, không dính vào đề
_CAU = re.compile(r'^(?:' + _SAO + r'\s*)?(câu(?:\s*hỏi)?|bài(?:\s*(?:tập|toán))?)\s*(?:' + _SAO + r'\s*)?(\d{1,3}(?:\.\d{1,3})?)\s*(?:' + _SAO + r'\s*)?'
                  r'((?:[(\[][^)\]\n]{1,40}[)\]]\s*)*)(?:' + _SAO + r'\s*)?([.:)\-–]*)\s*(?:' + _SAO + r'(?=\s)\s*)?', re.I)
_MUC_TRONG = re.compile(r'^\(?\[?\s*(NB|TH|VDC|VD|NB-TH|nhận biết|thông hiểu|vận dụng cao|vận dụng)\s*\]?\)?$', re.I)
_MA_MUC = {'nhận biết': 'NB', 'thông hiểu': 'TH', 'vận dụng': 'VD', 'vận dụng cao': 'VDC'}
_MUC_DAU_DE = re.compile(r'^[(\[]\s*(NB|TH|VDC|VD|NB-TH)\s*[)\]]\s*[.:]?\s*', re.I)
_NHAN_NGUON = re.compile(r'^\(?\[?\s*(?:ID|Mã|\d+:\d+)\b[^)\]]*[)\]]?\s*', re.I)

# ── phương án, ý ─────────────────────────────────────────────────────────────
_NHAN_PA = re.compile(r'(\*?)(\(?)([A-D])\s*(\)|[.:])(?!\d)')
_NHAN_Y = re.compile(r'^(\*?)\(?([a-h])\s*([.)])\s*')

# ── lời giải ─────────────────────────────────────────────────────────────────
_LG = re.compile(r'^\W{0,3}(lời\s*giải(?:\s*(?:chi\s*tiết|tham\s*khảo))?|hướng\s*dẫn\s*(?:giải|chấm|trả\s*lời)(?:\s*chi\s*tiết)?'
                 r'|hướng\s*dẫn|hdg|hd|bài\s*giải|giải(?:\s*chi\s*tiết)?|gợi\s*ý(?:\s*(?:giải|trả\s*lời|đáp\s*án))?)\s*(?:[:.]+|$)\s*', re.I)
_LG_LONG = re.compile(r'^(?:lời\s*giải|hướng\s*dẫn\s*giải)\s+(?=chọn|đáp|ta\s|[A-ZĐ])', re.I)
_LG_GIU = re.compile(r'^\W{0,3}(?:cách\s*giải|phương\s*pháp(?:\s*giải)?|giải\s*thích|phân\s*tích)\s*(?:[:.]|$)', re.I)
_LG_GIUA = re.compile(r'(?:^|\s)(lời\s*giải(?:\s*chi\s*tiết)?|hướng\s*dẫn\s*giải(?:\s*chi\s*tiết)?|hdg)\s*:\s*', re.I)
_CHON = re.compile(r'^\W{0,4}(?:vậy\s*)?(?:chọn\s*(?:đáp\s*án|phương\s*án|câu|ý)?|đáp\s*án(?:\s*đúng)?(?:\s*là)?'
                   r'(?:\s*câu\s*\d+)?)\s*[:.]?\s*([A-D])(?![\wÀ-ỹ])', re.I)
_DAP = re.compile(r'^\W{0,3}(?:đáp\s*(?:án|số)|đs)\s*(?:(?:đúng|là)\s*)?[:=.]?\s*(.*)$', re.I | re.S)
_TF_LG = re.compile(r'(?<!\w)([a-d])\s*[.)]?\s*[:\-–]?\s*(đúng|sai|Đ|S)(?![\wÀ-ỹ])', re.I)
_NHU_LG = re.compile(r'=>|⇒|\bta\s*có\b|\bsuy\s*ra\b|\bvậy\b|\bchọn\s+[A-D]\b|\báp\s*dụng\b|\btheo\s*(?:đề|công\s*thức)\b|\bđáp\s*(?:án|số)\b', re.I)
_AI_CHUA = re.compile(r'^\[?\s*AI\s+không\s+giải\s+được', re.I)

# ── bỏ có lí do ──────────────────────────────────────────────────────────────
# đề nói rõ có hình đi kèm ("như hình vẽ", "đồ thị bên"…) — chặt hơn _app.nhac_hinh, chỉ dùng để nhắc Thầy
_CAN_HINH = re.compile(r'(?:như|ở|trong|theo|trên|từ)\s+(?:các\s+)?hình\b(?!\s*(?:sin|tròn|thức|dạng|học))|hình\s*(?:vẽ|bên|dưới|sau|\d|[a-d]\b)|'
                       r'(?:đồ\s*thị|sơ\s*đồ|bảng(?:\s*số\s*liệu)?|biểu\s*đồ)\s*(?:bên|dưới|sau|kèm)', re.I)
_HET = re.compile(r'^[\W_]*(?:hết|the\s*end)[\W_]*$', re.I)
_CHAM_CU = re.compile(r'^[\s.…_\-–—·•*]{6,}$')
_O_TRONG = re.compile(r'^[\s.…_□☐\[\]|\-–]*$')
_TRANG = re.compile(r'^\W*trang\s*\d+\s*(?:/\s*\d+)?(?:\s*[-–]\s*mã\s*đề.*)?\W*$', re.I)
_HANH_CHINH = re.compile(
    r'^\W*(?:sở\s*(?:giáo|gd)|bộ\s*giáo\s*dục|trường\s*(?:thpt|thcs|đh|đại|trung)|thpt\s|trung\s*tâm|tổ\s*(?:vật|lý|lí|khtn)'
    r'|đề\s*(?:chính\s*thức|tham\s*khảo|minh\s*h|dự\s*phòng)|\(?\s*đề\s*(?:thi\s*)?(?:có|gồm)\b|họ\s*(?:và\s*|,\s*)?(?:chữ\s*lót\s*)?tên'
    r'|số\s*báo\s*danh|sbd|mã\s*đề|thời\s*gian|môn(?:\s*thi)?\b\s*[:.]?|năm\s*học|ngày\s*(?:thi|soạn|dạy|kiểm)|lớp\s*[:.]|điểm\s*(?:[:.]|$)|lời\s*phê'
    r'|\(?\s*không\s*kể\s*thời\s*gian|giám\s*thị|cán\s*bộ\s*coi|thí\s*sinh\s*không|học\s*sinh\s*không|khối\s*[:.]|\(?\d+\s*câu\b)', re.I)
_SO_TRANG = re.compile(r'^[•\-–—|]\s*\d{1,3}\s*[\-–—|]$')
_QUANG_CAO = re.compile(r'trang\s*\d|tổng\s*đài|hotline|www\.|https?:|\.(?:vn|com|net)\b|facebook|fanpage|zalo|khóa\s*học|nền\s*tảng'
                        r'|top\s*class|học\s*là|trung\s*tâm|biên\s*soạn', re.I)
_UUID = re.compile(r'^[0-9a-f]{8,}[0-9a-f_\-]*$', re.I)
_CHO_BIET = re.compile(r'^\W*(?:cho\s*(?:biết)?\s*[:.]?|biết\s*[:.]?|lấy\s)', re.I)

# ── tiêu đề ──────────────────────────────────────────────────────────────────
_PHAN = re.compile(r'^ph[ầa]n\s+(?:thứ\s+)?([ivx]{1,5}|\d{1,2}|[a-d]|một|hai|ba|bốn)(?![\wÀ-ỹ])\s*[.:)\-–]*\s*', re.I)
_LA_MA = re.compile(r'^([IVX]{1,5})\s*(?:[.)\-–:/]|$)\s*')
_CHU_MUC = re.compile(r'^([A-H])\s*[.)/]\s*(?=\S)')
_SO_MUC = re.compile(r'^(\d{1,2}(?:\.\d{1,2}){0,2})\s*[.)/]?\s+(?=\S)')
_TU_KHOA = re.compile(r'^(?:câu\s*hỏi\b|bài\s*tập|luyện\s*tập|vận\s*dụng|trắc\s*nghiệm|tự\s*luận|l[ýí]\s*thuyết|tóm\s*tắt|kiến\s*thức'
                      r'|(?:các\s*)?ví\s*dụ\s*(?:minh|mẫu|$)|(?:các\s*)?dạng\b|đề\s*(?:số|ôn|kiểm|thi)|chủ\s*đề|chuyên\s*đề|chương|mức\s*độ)', re.I)
_TEN_TAI_LIEU = re.compile(r'(?:đề\s*(?:kiểm|thi|ôn|cương|số|khảo|giữa|cuối)|kiểm\s*tra|chủ\s*đề|chuyên\s*đề|chương\s*\w+|bài\s*\d+\s*[.:]'
                           r'|phiếu\s*(?:học|bài)|ôn\s*tập|bài\s*tập|buổi\s*\d+)', re.I)
_DS_LIEN = re.compile(r'^[ĐS](?:\s*[,;.\-–]?\s*[ĐS]){1,7}$')
_DUOI_DAP_AN = re.compile(r'^\W*(?:phần\s*)?(?:bảng\s*)?(?:hướng\s*dẫn\s*(?:giải|chấm)|đáp\s*án|lời\s*giải)(?:\s*(?:chi\s*tiết|và|,|&|-|–|tham\s*khảo'
                          r'|hướng\s*dẫn|giải|chấm|đáp\s*án|lời|thang\s*điểm|biểu\s*điểm|đề\b.*|phần\b.*|trắc\s*nghiệm))*\W*$', re.I)
_CAP_DAP = re.compile(r'(?<![\w.])(\d{1,3})\s*[.\-:)]?\s*([A-D])(?![\wÀ-ỹ])')
_LA_MA_SO = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7, 'VIII': 8, 'IX': 9, 'X': 10,
             'MỘT': 1, 'HAI': 2, 'BA': 3, 'BỐN': 4, 'A': 1, 'B': 2, 'C': 3, 'D': 4}


def _hoa(s: str) -> bool:
    ch = [c for c in chi_chu(s) if c.isalpha()]
    return len(ch) >= 4 and sum(c.isupper() for c in ch) >= 0.8 * len(ch)


def _la_dau_lg(t: str, chu: str) -> bool:
    """Dòng mở đầu lời giải / đáp án của một câu."""
    return bool(_LG.match(t) or _LG_LONG.match(t) or _LG_GIU.match(t) or _CHON.match(chu) or _LG_GIUA.search(t) or
                re.match(r'\W{0,3}(?:đáp\s*(?:án|số)|đs)\s*[:=]', t, re.I) or _AI_CHUA.match(chu))


def _gon(s: str) -> str:
    return re.sub(r'[\W_]+', ' ', chi_chu(s)).strip().lower()


@dataclass
class Muc:
    """Một câu / bài / ví dụ đang đọc."""
    vi_du: bool = False
    tien_to: str = 'Câu'
    so: int = 0
    so_in: str = ''                          # số in nguyên văn ("1.5"); '' = in theo so
    muc_goc: str = ''                        # nhãn mức độ in sẵn trong file
    de: list = field(default_factory=list)   # [Chuoi]
    pa: list = field(default_factory=list)   # [[chữ cái, Chuoi, dấu]]
    y: list = field(default_factory=list)    # [[chữ cái, [Chuoi], dấu, Đ/S từ bảng]]
    lg: list = field(default_factory=list)   # [Chuoi]
    co_lg: bool = False
    dap_lg: str = ''                         # đáp án ghi trong lời giải ("Đáp án: 144")
    dap_bang: str = ''                       # từ bảng đáp án
    hinh: str = ''                           # hình nổi → in cuối đề
    chung: list = field(default_factory=list)
    chung_so: list = field(default_factory=list)
    phan: int = 0

    @property
    def ten(self) -> str:
        return ('Ví dụ' if self.vi_du else self.tien_to) + ' ' + (self.so_in or str(self.so))


@dataclass
class Phan:
    label: str = ''
    loi_dan: list = field(default_factory=list)      # [Chuoi]
    ds: list = field(default_factory=list)           # [Muc]
    ly_thuyet: bool = False
    loai: str = ''                                   # loại phần theo app ('trac_nghiem_lua_chon'…)
    ma: int = 0                                      # số thứ tự "PHẦN n" (0 = không ghi)
    noi_tiep: bool = False                           # chữ nằm giữa hai câu của cùng một phần


@dataclass
class KetQua:
    doc: object
    kho: object
    tieu_de: str
    phan: list
    muc: list                                        # mọi Muc theo thứ tự in, song song với các câu của doc
    lg_roi: list                                     # [chuỗi] lời giải không ghép được — chỉ in ở Bản GV
    bo: list                                         # [(lí do, chữ)]
    ghi_chu: list
    dong_nguon: list = field(default_factory=list)   # chữ từng dòng của file nguồn (kèm ký tự khối) — cho bộ soát


# ── tách phương án trong một dòng ────────────────────────────────────────────

def tach_pa(c: Chuoi, cho: str = 'A'):
    """→ (phần chữ đứng trước nhãn đầu, [[chữ cái, Chuoi, dấu]]) hoặc None nếu dòng không có phương án `cho`."""
    t = c.t
    ung = []
    for m in _NHAN_PA.finditer(t):
        i = m.start()
        truoc = t[i - 1] if i else ''
        if i and not (truoc.isspace() or la_khoi(truoc) or (truoc in '.;,' and i > 1 and la_khoi(t[i - 2]))):
            continue
        ung.append(m)
    ds = []
    can = cho
    dam = kieu = None
    for m in ung:
        if m.group(3) != can:
            continue
        vt = m.start(3)
        d = 'b' in c.a[vt][0]
        k = m.group(2) + m.group(4)
        if ds:
            cach = t[:m.start()]
            xa = bool(re.search(r'(?:\t|[ \u00a0]{2,})$', cach)) or la_khoi(cach.rstrip(' .;,')[-1:] or ' ')
            if (dam and not d and not xa) or (k != kieu and not (xa or d)):
                continue
        else:
            dam, kieu = d, k
        ds.append(m)
        if can == 'D':
            break
        can = chr(ord(can) + 1)
    if not ds:
        return None
    ra = []
    for m, sau in zip(ds, ds[1:] + [None]):
        nd = c[m.end():sau.start() if sau else len(c)].cat_2_dau()
        if sau is None and nd.t.endswith('*') and False:
            nd = nd[:-1]
        co, mau_chu = c.a[m.start(3)]
        dau = {'sao': bool(m.group(1)), 'u': 'u' in co, 'b': 'b' in co, 'mau': mau_chu,
               'mau_nd': nd.mau_chung(), 'b_nd': nd.het('b'), 'u_nd': nd.het('u')}
        ra.append([m.group(3), nd, dau])
    return c[:ds[0].start()].cat_2_dau(), ra


def _mot_khac(vals: list):
    """Chỉ số của phần tử DUY NHẤT khác các phần tử còn lại (các phần tử kia phải giống nhau); không có → None."""
    for i, v in enumerate(vals):
        kia = vals[:i] + vals[i + 1:]
        if len(kia) >= 2 and len(set(kia)) == 1 and v != kia[0]:
            return i
    return None


def dap_an_danh_dau(pa: list) -> tuple:
    """W3: đáp án đánh dấu ngay trên phương án → ('B', 'gạch chân') | ('', '')."""
    if len(pa) < 2:
        return '', ''
    d = [x[2] for x in pa]
    for khoa, ten in (('sao', 'dấu *'), ('u', 'gạch chân'), ('u_nd', 'gạch chân'), ('mau', 'màu khác'),
                      ('mau_nd', 'màu khác'), ('b_nd', 'in đậm')):
        v = [x[khoa] for x in d]
        i = _mot_khac(v) if len(v) > 2 else (v.index(True) if v.count(True) == 1 else None)
        if i is None or v[i] is False:
            continue
        if khoa in ('mau', 'mau_nd') and not v[i]:
            continue                                # ba phương án có màu, một phương án đen: không kết luận
        return pa[i][0], ten
    return '', ''


# ── bộ quét ──────────────────────────────────────────────────────────────────

class _Quet:
    def __init__(self, bo_doc: BoDoc, dong: list):
        self.b, self.kho = bo_doc, bo_doc.kho
        self.dong = dong
        self.bo = [tuple(x) for x in bo_doc.bo]
        self.ghi_chu = list(bo_doc.ghi_chu)
        self.phan = [Phan()]
        self.q = None                               # câu đang đọc
        self.tt = 'dau'                             # dau | phan | chung | de | pa | y | lg
        self.chung, self.chung_so = [], []
        self.tieu_de = ''
        self.duoi = False                           # đang ở phần đáp án cuối file
        self.duoi_phan = 0
        self.muc_duoi, self.bang_duoi, self.lg_roi = [], [], []
        self.ung_tieu_de = ''
        self.q_cuoi = None                          # câu mở gần nhất — lời giải lạc chỗ quay về đây
        dem = {}
        for x in dong:
            k = re.sub(r'\d+', '#', x.chu)
            dem[k] = dem.get(k, 0) + 1
        self.lap = {k for k, n in dem.items() if n >= 2 and len(k) >= 6 and _QUANG_CAO.search(k)}
        self.cho_xet = []                           # hình chưa rõ thuộc câu trước hay câu sau
        n_cau = sum(1 for x in dong if re.match(r'câu\s*\d', x.t, re.I))
        n_bai = sum(1 for x in dong if re.match(r'bài(?:\s*tập|\s*toán)?\s*\d', x.t, re.I) and not _hoa(x.chu))
        self.co_cau, self.co_bai = n_cau >= 2, n_bai >= 2
        self.mot_cau = n_cau == 1

    # ── nhãn câu ─────────────────────────────────────────────────────────────
    def nhan_cau(self, x: Dong):
        """→ (Muc mới, phần chữ còn lại) nếu dòng mở đầu một câu / bài / ví dụ."""
        t = x.t
        k = 0
        while k < len(t) and (t[k].isspace() or t[k] in '•*' or (la_khoi(t[k]) and self.kho[t[k]].loai == 'hinh')):
            k += 1                                  # hình đặt trước chữ "Câu n" trong cùng đoạn
        dau_hinh = ''.join(c for c in t[:k] if la_khoi(c))
        c = x.c[k:]
        m = _CAU.match(c.t)
        if m:
            con = c.t[m.end():]
            tu = m.group(1).lower()
            la_bai = tu.startswith('bài')
            nhom = m.group(3).strip()
            sep = m.group(4)
            hop = bool(sep or nhom or 'b' in c.a[0][0] or not con or con[0].isupper() or la_khoi(con[0]) or con[0] in '"“[(')
            if hop and re.match(r'(?:và|đến|tới|,|;|hoặc)(?!\w)', con, re.I):
                hop = False
            if hop and la_bai:
                hop = (self.co_bai or not self.co_cau) and not _hoa(con) and not (x.cap or x.giua)
            if hop and self.tt == 'lg' and not self.duoi and not sep and not nhom:
                hop = False
            if hop:
                q = Muc(tien_to='Bài' if la_bai else 'Câu')
                self._ghi_so(q, m.group(2))
                nguon = Chuoi()
                for g in re.finditer(r'[(\[][^)\]]*[)\]]', m.group(3)):
                    md = _MUC_TRONG.match(g.group(0))
                    if md:
                        q.muc_goc = _MA_MUC.get(md.group(1).lower(), md.group(1).upper())
                    else:
                        nguon.them(g.group(0) + ' ')
                con = nguon + c[m.end():]
                q.hinh += dau_hinh
                return q, con
        vd, so, _con = _app.la_vi_du(c.t)
        if vd and (so is not None or self._co_giai_phia_sau(x)):
            nd = c.t
            # la_vi_du trả phần chữ còn lại sau khi chuẩn hoá: lấy lại đúng đoạn có định dạng
            con = c[len(nd) - len(_con):] if nd.endswith(_con) else c
            if not (self.tt == 'lg' and so is None):
                q = Muc(vi_du=True, tien_to='Ví dụ')
                q.so = so or 0
                q.hinh += dau_hinh
                return q, con.cat_2_dau()
        if not self.co_cau and not self.co_bai and not self.phan[-1].ly_thuyet and not x.dam and not x.cap:
            m = _app.match_question(c.t)
            if m and not re.match(r'câu', c.t, re.I) and self._giong_cau_hoi(x):
                q = Muc()
                q.so = int(m.group(1))
                q.hinh += dau_hinh
                m2 = re.match(r'\d+(?:\.\d+)?\s*[.)]?\s*', c.t)
                return q, c[m2.end():]
        return None

    @staticmethod
    def _ghi_so(q: Muc, s: str):
        if '.' in s:
            q.so_in, q.so = s, int(s.split('.')[1])
        else:
            q.so = int(s)

    def _sau(self, x: Dong, n: int = 12) -> list:
        i = self.vt + 1
        return self.dong[i:i + n]

    def _co_giai_phia_sau(self, x: Dong) -> bool:
        for y in self._sau(x, 15):
            if _LG.match(y.t):
                return True
            if _CAU.match(y.t) or _app.la_vi_du(y.t)[0]:
                return False
        return False

    def _giong_cau_hoi(self, x: Dong) -> bool:
        if x.t.rstrip().endswith('?') or tach_pa(x.c):
            return True
        for y in self._sau(x, 14):
            if y.loai == 'pa' or re.match(r'\*?\(?A\s*[.)]', y.t) or _LG.match(y.t):
                return True
            if _app.match_question(y.t):
                break
        return bool(re.search(r'(?:\bbao nhiêu|\btính\b|\bhãy\b|\bxác định|\btìm\b|\bnào\b|\bgì\b)', x.chu, re.I))

    # ── phương án ────────────────────────────────────────────────────────────
    def la_pa(self, x: Dong):
        """W2 → kết quả tach_pa nếu dòng là phương án đang chờ của câu hiện tại."""
        q = self.q
        if q is None or self.tt == 'lg':
            return None
        cho = 'ABCD'[len(q.pa)] if len(q.pa) < 4 else ''
        if not cho:
            return None
        r = tach_pa(x.c, cho)
        if not r:
            return None
        truoc, ds = r
        if truoc.t:                                 # nhãn nằm giữa dòng: đề + phương án chung một dòng
            if len(ds) + len(q.pa) < 4 and not (len(ds) >= 2 and ds[0][2]['b'] and not truoc.het('b')):
                return None
            return r
        if x.loai == 'pa' or len(ds) >= 2 or q.pa:
            return r
        # chỉ có "A. …" một mình: phải thấy "B." ở các dòng sau, trước câu / tiêu đề kế tiếp
        for y in self._sau(x, 12):
            if _CAU.match(y.t):
                return None
            if y.loai == 'pa' or re.match(r'\*?\(?B\s*[.):]', y.t):
                return r
        return None

    # ── tiêu đề ──────────────────────────────────────────────────────────────
    def la_tieu_de(self, x: Dong):
        """→ None | (loại, nhãn Chuoi, lời dẫn Chuoi | None, mã phần). loại: phan | dang | muc | so | yeu"""
        t = x.t.strip()
        chu = x.chu
        if not chu or x.loai in ('bang', 'pa', 'y'):
            return None
        if _la_dau_lg(t, chu):
            return None                             # "Lời giải: …" in đậm cả dòng không bao giờ là tiêu đề (W5)
        noi = x.dam or x.cap > 0 or _hoa(chu) or bool(x.c.mau_chung()) or (x.o_bang and len(chu) < 120)
        lg = self.tt == 'lg'
        dai = len(chu)
        m = _PHAN.match(t)
        if m and (noi or dai <= 200 or x.c[:m.end()].het('b')):
            ma = m.group(1).upper()
            ma = int(ma) if ma.isdigit() else _LA_MA_SO.get(ma, 0)
            return ('phan',) + self._tach_nhan(x.c, m.end()) + (ma,)
        if _DANG_RE.match(chu) and (noi or (dai <= 140 and not lg and not chu.endswith('?'))):
            return ('dang',) + self._tach_nhan(x.c, 8) + (0,)
        if not noi or dai > 170:
            m = _LA_MA.match(t)
            if not lg and dai <= 110 and not chu.endswith(('?', ':')) and self._xong() and self._sau_la_cau(x):
                m2 = _SO_MUC.match(t)
                if (m2 and '.' in m2.group(1)) or _CHU_MUC.match(t):
                    return 'muc', x.c, None, 0          # tiêu đề không in đậm, đứng ngay trước một câu
            if m and not lg and dai <= 120 and (_TU_KHOA.match(chi_chu(t[m.end():]).strip()) or _hoa(t[m.end():])):
                return 'muc', x.c, None, _LA_MA_SO.get(m.group(1), 0)
            return None
        if x.cap and not _CAU.match(t) and sum(c.isalpha() for c in chu) >= 3:
            return 'muc', x.c, None, 0
        m = _LA_MA.match(t)
        if m and (t[m.end():].strip() or dai <= 5):
            return 'muc', x.c, None, _LA_MA_SO.get(m.group(1), 0)
        m = _CHU_MUC.match(t)
        if m and not self._co_b_phia_sau(m.group(1)) and not (lg and not _hoa(chu)):
            return 'muc', x.c, None, 0
        if _TU_KHOA.match(chu) and dai <= 140 and not lg and not chu.endswith(('?', ':')) :
            return 'muc', x.c, None, 0
        if _TU_KHOA.match(chu) and dai <= 140 and _hoa(chu):
            return 'muc', x.c, None, 0
        m = _SO_MUC.match(t)
        if m and (self.co_cau or self.co_bai) and (not lg or self.phan[-1].ly_thuyet or '.' in m.group(1)):
            return 'so', x.c, None, 0
        if _HANH_CHINH.match(chu):
            return None
        return ('yeu', x.c, None, 0) if x.dam and dai <= 110 and len(chu.split()) >= 2 and not chu.endswith(':') else None

    def _xong(self) -> bool:
        """Không có câu nào đang đọc dở (chưa mở câu, hoặc câu trước đã đủ 4 phương án / 4 ý)."""
        q = self.q
        return q is None or (self.tt in ('pa', 'y') and (len(q.pa) >= 4 or len(q.y) >= 4))

    def _sau_la_cau(self, x) -> bool:
        """Trong 3 dòng kế tiếp có một câu mới (cho phép xen tiêu đề khác, hình)."""
        for y in self._sau(x, 4):
            if _CAU.match(y.t) or _app.la_vi_du(y.t)[0]:
                return True
            if y.t and not (_SO_MUC.match(y.t) or _CHU_MUC.match(y.t) or not chi_chu(y.t).strip() or len(y.chu) <= 110):
                return False
        return False

    def _tach_nhan(self, c: Chuoi, tu: int):
        """"PHẦN I. Câu trắc nghiệm…. Thí sinh trả lời từ câu 1 đến câu 18." → (nhãn, lời dẫn | None)."""
        m = re.search(r'[.:]\s+(?=(?:thí\s*sinh|học\s*sinh|mỗi\s|trong\s*mỗi|\())', c.t[tu:], re.I)
        if m:
            return c[:tu + m.start() + 1].cat_2_dau(), c[tu + m.end():].cat_2_dau()
        return c, None

    def _co_b_phia_sau(self, chu_cai: str) -> bool:
        """"A. …" có "B. …" theo sau trước câu kế tiếp, và cả hai cùng trong một câu hỏi → là phương án."""
        if self.q is None or self.tt == 'lg' or chu_cai != 'A' or self.q.pa:
            return False
        for y in self._sau(None, 8):
            if _CAU.match(y.t):
                return False
            if re.match(r'\*?\(?B\s*[.)]', y.t):
                return True
        return False

    # ── thao tác ─────────────────────────────────────────────────────────────
    def _bo(self, ly_do, chu, khoi=''):
        self.bo.append((ly_do, self.kho.doc(chu).strip() if isinstance(chu, str) else self.kho.doc(chu.t).strip()))
        for k in KHOI_RE.findall(khoi or (chu if isinstance(chu, str) else chu.t)):
            for e in self.kho[k].ds:
                self.kho.bo_khoi(e, ly_do)
            self.kho[k].loai_bo = True

    def _mo_cau(self, q: Muc, con: Chuoi):
        if self.chung:
            q.chung, q.chung_so = self.chung, self.chung_so
            self.chung, self.chung_so = [], []
        if self.duoi:
            if self.duoi_phan and self.muc_duoi and q.so == 1 and self.muc_duoi[-1].so > 1 and \
                    self.muc_duoi[-1].phan == self.duoi_phan:
                self.duoi_phan += 1                     # số câu quay về 1 mà không có tiêu đề phần
            q.phan = self.duoi_phan
            self.muc_duoi.append(q)
        else:
            p = self.phan[-1]
            if p.ly_thuyet and not q.vi_du:
                self.phan.append(Phan())
                p = self.phan[-1]
            q.phan = len(self.phan) - 1
            p.ds.append(q)
        self.q, self.tt = q, 'de'
        self.q_cuoi = q
        con = con.cat_2_dau()
        m = re.match(r'[\s.:]+(?=\S)', con.t)
        con = con[m.end():] if m else con
        md = _MUC_DAU_DE.match(con.t)
        if md and not q.muc_goc:
            q.muc_goc = md.group(1).upper()
            con = con[md.end():]
        if con.t:
            self._vao_cau(Dong(con, self.dong[self.vt].i, dau_doan=False))

    def _mo_phan(self, nhan: Chuoi, dan, ma=0, ly_thuyet=None):
        lab = nhan.cat_2_dau()
        p = Phan(label=lab.t, ma=ma)
        chu = chi_chu(lab.t).strip()
        khong_so = _PHAN.sub('', chu)
        khong_so = _LA_MA.sub('', khong_so) if khong_so == chu else khong_so
        p.loai = _app.detect_section_type(khong_so) or ''
        if not p.loai and _PHAN.match(chu):
            p.loai = ''
        truoc = self.phan[-1]
        p.ly_thuyet = bool(_CHI_LY_THUYET.match(chu)) or p.loai == 'ly_thuyet'
        if not p.ly_thuyet and truoc.ly_thuyet and not (_CHI_BAI_TAP.match(chu) or p.loai or _DANG_RE.match(chu) or
                                                        _PHAN.match(chu) or _app.la_phan_vi_du(chu) or
                                                        re.search(r'bài\s*tập|luyện\s*tập|vận\s*dụng|trắc\s*nghiệm|câu\s*hỏi', chu, re.I)):
            p.ly_thuyet = True                          # "II. Các đại lượng…" nằm trong phần lý thuyết
        if re.fullmatch(r'(?:[IVX]{1,5}|\d{1,2})[.):]?', chi_chu(truoc.label).strip()) and not truoc.loi_dan and not truoc.ds:
            self._bo('số thứ tự phần đứng rời một dòng', truoc.label)
            self.phan.pop()                             # "II" ⏎ "PHẦN II: …"
        self.phan.append(p)
        self.q, self.tt = None, 'phan'
        if dan is not None and dan.t:
            p.loi_dan.append(dan)

    def _vao_cau(self, x: Dong):
        """Một dòng thuộc câu đang mở: phương án, ý, lời giải hay chữ của đề."""
        q = self.q
        c = x.c
        if self.tt != 'lg':
            m = _LG_GIUA.search(c.t)                    # "… D. 5 m/s. Lời giải: …" chung một dòng
            if m and m.start() > 0:
                self._vao_cau(Dong(c[:m.start()].cat_2_dau(), x.i, x.troi, x.dau_doan, loai=x.loai))
                self._vao_cau(Dong(c[m.start(1):], x.i, dau_doan=False))
                return
            if self._bat_dau_lg(x):
                return
        if self.tt == 'lg':
            self._them_lg(c)
            return
        r = self.la_pa(x)
        if r:
            truoc, ds = r
            if truoc.t:
                (q.de if not q.pa else [q.pa[-1][1]]).append(truoc) if not q.pa else self._noi_pa(truoc)
            q.pa += ds
            self.tt = 'pa'
            return
        if self._pa_lap(x):
            return
        m = _NHAN_Y.match(c.t)
        if m and self._y_lap(m, x):
            return
        if (m or x.loai == 'y') and (not q.pa or (len(q.pa) >= 2 and not _NHU_LG.search(x.chu))):
            if m and m.group(2) == 'abcdefgh'[len(q.y)]:
                co, mau_chu = c.a[c.t.index(m.group(2), 0, m.end())]
                nd = c[m.end():].cat_2_dau()
                md = _MUC_DAU_DE.match(nd.t)
                muc = md.group(1).upper() if md else ''
                nd = nd[md.end():] if md else nd
                q.y.append([m.group(2), [nd], {'sao': bool(m.group(1)), 'u': 'u' in co, 'mau': mau_chu, 'muc': muc}, x.ds])
                self.tt = 'y'
                return
        if self.tt == 'pa':
            if KHOI_RE.sub('', c.t).strip() and (len(q.pa) < 4 or self._noi_cau(q.pa[-1][1], x)):
                self._noi_pa(c)
            elif not KHOI_RE.sub('', c.t).strip():      # dòng chỉ có hình / công thức sau phương án
                if any(self.kho[k].loai in ('hinh', 'bang') for k in c.t if la_khoi(k)):
                    self.cho_xet.append((c.t, q, 0.0))
                else:
                    self._noi_pa(c)
            else:
                self._chu_roi(x)
        elif self.tt == 'y':
            if not KHOI_RE.sub('', c.t).strip() and any(self.kho[k].loai in ('hinh', 'bang') for k in c.t if la_khoi(k)):
                self.cho_xet.append((c.t, q, 0.0))
            elif len(q.y) >= 4 and not self._noi_cau(q.y[-1][1][-1], x):
                self._chu_roi(x)
            else:
                q.y[-1][1].append(c)
        elif q.de and x.dau_doan and not any(self.kho[k].loai in ('hinh', 'bang') or self.kho[k].doc_lap
                                             for k in KHOI_RE.findall(q.de[-1].t + c.t)) and self._noi_cau(q.de[-1], x):
            cach = Chuoi()                              # file nguồn ngắt đoạn giữa câu: nối lại
            cach.them(' ')
            q.de[-1] = q.de[-1] + cach + c
        else:
            q.de.append(c)

    def _noi_pa(self, c: Chuoi):
        x = self.q.pa[-1]
        cach = Chuoi()
        cach.them(' ')
        x[1] = x[1] + cach + c if x[1].t else c

    @staticmethod
    def _noi_cau(truoc: Chuoi, x: Dong) -> bool:
        """Dòng x nối tiếp câu chữ đang dở của `truoc` (xuống dòng trong đoạn, hoặc câu trước chưa kết thúc)."""
        if not x.dau_doan:
            return True
        chu = re.sub(r'^\W+', '', chi_chu(x.t))
        return bool(chu) and chu[0].islower() and not re.search(r'[.!?;:]\s*$', truoc.t)

    def _y_lap(self, m, x: Dong) -> bool:
        """Dãy ý a)–d) chép lặp lại ngay dưới câu đã đủ ý → bỏ (có báo)."""
        for a, cs, _d, _x in self.q.y:
            if a == m.group(2) and len(self.q.y) >= 2 and _gon(' '.join(c.t for c in cs)) == _gon(x.c.t[m.end():]):
                self._bo('ý chép lặp lại', x.c)
                return True
        return False

    def _pa_lap(self, x: Dong) -> bool:
        """Khối A–D chép lặp lại y hệt ngay dưới câu đã đủ phương án → bỏ (có báo)."""
        q = self.q
        if len(q.pa) < 2 or self.tt != 'pa':
            return False
        m = _NHAN_PA.match(x.t)
        if not m:
            return False
        r = tach_pa(x.c, m.group(3))
        co = {a: _gon(nd.t) + '|' + '|'.join(v[1] for k in self.kho.trong(nd.t) for v in k.van) for a, nd, _ in q.pa}
        if r and all(a in co and co[a] == _gon(nd.t) + '|' + '|'.join(v[1] for k in self.kho.trong(nd.t) for v in k.van)
                     for a, nd, _ in r[1]):
            self._bo('phương án chép lặp lại', x.c)
            return True
        return False

    def _chu_roi(self, x: Dong):
        """Chữ đứng sau một câu đã đủ phương án mà không phải câu mới, không phải tiêu đề."""
        if _NHU_LG.search(x.chu):                       # W5
            self.ghi_chu.append(f'{self.q.ten}: dòng "{x.chu[:60]}" không có chữ "Lời giải" ở trước nhưng giống lời giải '
                                '→ chỉ in ở Bản GV')
            self.tt = 'lg'
            self.q.co_lg = True
            self.q.lg.append(x.c)
            return
        self.phan.append(Phan(noi_tiep=True, loai=self.phan[-1].loai, ma=self.phan[-1].ma))
        self.phan[-1].loi_dan.append(x.c)
        self.q, self.tt = None, 'phan'

    def _bat_dau_lg(self, x: Dong) -> bool:
        c, q = x.c, self.q
        t = c.t
        m = _LG.match(t) or _LG_LONG.match(t)
        if m and not (re.match(r'\W*giải', t, re.I) and len(t[m.end():].strip()) == 0 and False):
            self.tt = 'lg'
            q.co_lg = True
            self._them_lg(c[m.end():].cat_2_dau())
            return True
        co_kq = bool(q.pa) or bool(q.y)
        if _LG_GIU.match(t) and (co_kq or self.duoi or q.vi_du or not q.de):
            self.tt = 'lg'
            q.co_lg = True
            self._them_lg(c)
            return True
        if _CHON.match(x.chu) and (co_kq or self.duoi):
            self.tt = 'lg'
            q.co_lg = True
            self._them_lg(c)
            return True
        m = _DAP.match(t)
        if m and re.match(r'\W{0,3}(?:đáp\s*(?:án|số)|đs)\s*[:=.]', t, re.I):
            if _O_TRONG.match(m.group(1)):
                self._bo('ô ghi đáp án của file gốc (mẫu đã có ô riêng)', c)
                return True
            self.tt = 'lg'
            q.co_lg = True
            self._them_lg(c)
            return True
        if re.match(r'^\W*điền\s*đáp\s*án\s*[:.]?', t, re.I) and _O_TRONG.match(re.sub(r'^\W*điền\s*đáp\s*án\s*[:.]?', '', t, flags=re.I)):
            self._bo('ô ghi đáp án của file gốc (mẫu đã có ô riêng)', c)
            return True
        if _AI_CHUA.match(x.chu):
            self._bo('dòng "AI không giải được"', c)
            self.tt = 'lg'
            return True
        return False

    def _them_lg(self, c: Chuoi):
        q = self.q
        if not c.t:
            return
        if _AI_CHUA.match(chi_chu(c.t).strip()):
            self._bo('dòng "AI không giải được"', c)
            return
        if _CHAM_CU.match(c.t):
            self._bo('dòng chấm của file gốc', c)
            return
        m = _DAP.match(c.t)
        if m and re.match(r'\W{0,3}(?:đáp\s*(?:án|số)|đs)\s*[:=.]?', c.t, re.I):
            gt = m.group(1).strip().rstrip('.').strip()
            if gt and (_SO_RE.match(gt.replace(' ', '')) or _DS_LIEN.match(gt)):
                q.dap_lg = re.sub(r'[^ĐS]', '', gt) if _DS_LIEN.match(gt) else gt
                self._bo('dòng "Đáp án: …" (đã in ở đầu lời giải)', c)
                return
            if _O_TRONG.match(m.group(1)):
                self._bo('ô ghi đáp án của file gốc (mẫu đã có ô riêng)', c)
                return
        m = _CHON.match(chi_chu(c.t).strip())
        if m and not KHOI_RE.search(c.t) and re.fullmatch(r'\W*', chi_chu(c.t).strip()[m.end():]):
            q.dap_lg = m.group(1)
            self._bo('dòng "Chọn …" (đáp án đã in ở đầu lời giải)', c)
            return
        q.lg.append(c)

    # ── đuôi đáp án (W4) ─────────────────────────────────────────────────────
    def _la_duoi(self, x: Dong) -> bool:
        """Dòng tiêu đề "HƯỚNG DẪN GIẢI / ĐÁP ÁN" mở phần đáp án của cả file (không phải của riêng một câu)."""
        if self.duoi or not _DUOI_DAP_AN.match(x.chu) or not any(p.ds for p in self.phan):
            return False
        if x.chu.rstrip().endswith(':') and not _hoa(x.chu):
            return False                                # "Đáp án:" của riêng một câu
        so = self.q_cuoi.so if self.q_cuoi else 10 ** 6
        co_ma = max((p.ma for p in self.phan if p.ds), default=0)
        for y in self._sau(x, 60):
            if y.loai == 'bang_dap_an' or len(_CAP_DAP.findall(chi_chu(y.t))) >= 3:
                return True
            m = _PHAN.match(y.t.strip())
            if m or (_LA_MA.match(y.t) and (y.dam or _hoa(y.chu))):
                ma = (m or _LA_MA.match(y.t)).group(1).upper()
                ma = int(ma) if ma.isdigit() else _LA_MA_SO.get(ma, 0)
                return 0 < ma <= co_ma
            m = _CAU.match(y.t)
            if m:
                n = int(m.group(2).split('.')[-1])
                return n <= so
        return False

    def _dong_dap_an(self, x: Dong) -> bool:
        """Dòng "1.B 2.C 3.A …" → bảng đáp án."""
        cap = _CAP_DAP.findall(chi_chu(x.t))
        if len(cap) < 3 or re.sub(r'[\d\s.\-:)A-D|,;]', '', chi_chu(x.t)):
            return False
        self.bang_duoi.append((self.duoi_phan, [(int(a), b) for a, b in cap]))
        self._bo('bảng đáp án của file gốc (đã ghép vào từng câu)', x.c)
        return True

    # ── vòng chính ───────────────────────────────────────────────────────────
    def chay(self):
        for self.vt, x in enumerate(self.dong):
            self._mot_dong(x)
        self._chia_hinh()
        self._ghep_duoi()

    def _mot_dong(self, x: Dong):
        chu = x.chu
        if x.loai == 'bang_dap_an':
            self.bang_duoi.append((self.duoi_phan, doc_bang_dap_an(x.hang)))
            self._bo('bảng đáp án của file gốc (đã ghép vào từng câu)', ' '.join(' '.join(h) for h in x.hang))
            return
        co_khoi = bool(KHOI_RE.search(x.t))
        if not co_khoi and not x.troi:
            if _HET.match(chu) and len(chu) <= 30:
                return self._bo('dòng "HẾT"', x.c)
            if _CHAM_CU.match(x.t):
                return self._bo('dòng chấm / đường kẻ của file gốc', x.c)
            if _TRANG.match(chu):
                return self._bo('số trang gõ tay', x.c)
            if re.fullmatch(r'(?:phát\s*biểu|nội\s*dung|nhận\s*định|mệnh\s*đề)\W*(?:đúng|đ)\W*(?:sai|s)\W*', chu, re.I):
                return self._bo('hàng tiêu đề của bảng Đúng–Sai', x.c)
            if _UUID.match(chu):
                return self._bo('mã tên file', x.c)
            if _SO_TRANG.match(chu) or re.sub(r'\d+', '#', chu) in self.lap:
                return self._bo('chữ đầu / chân trang gõ lẫn trong bài', x.c)
            if self.q_cuoi is None and self.tt == 'phan' and _HANH_CHINH.match(chu) and not _CHO_BIET.match(chu):
                return self._bo('khung đầu đề của file gốc (thay bằng đầu trang của mẫu)', x.c)
        if self.duoi and self._dong_dap_an(x):
            return
        if not self.duoi and x.t and self._la_duoi(x):
            self.duoi, self.duoi_phan, self.q, self.tt = True, 0, None, 'phan'
            return self._bo('tiêu đề phần đáp án cuối file', x.c)

        # 1. câu mới
        r = self.nhan_cau(x) if x.t and not x.loai else None
        if r and self._cau_trong_de(x, r[0]):
            self.q.de.append(x.c)
            if x.troi:
                self.q.hinh += x.troi
            return
        if r:
            self._mo_cau(*r)
            if x.troi:
                self.q.hinh += x.troi
            return
        # 2. câu dẫn của câu ghép
        if x.t and self._cau_dan(x):
            return
        if x.t and not x.troi and self.q is not None and self._pa_lap(x):
            return
        # 3. tiêu đề (trừ khi là phương án đang chờ)
        if x.t and not (self.q is not None and self.la_pa(x)):
            td = self.la_tieu_de(x)
            if td and self._nhan_tieu_de(x, td):
                if x.troi:
                    self.cho_xet.append((x.troi, None, 1.0))
                return
        # lời giải đứng sau một dòng chữ xen giữa: trả về câu gần nhất, không để rơi vào phần chữ chung (W5)
        if self.q is None and not self.duoi and self.tt == 'phan' and x.t and _la_dau_lg(x.t, chu) and \
                (self.phan[-1].noi_tiep or not self.phan[-1].ly_thuyet) and self.q_cuoi is not None and \
                not _PP_RE.match(chu):
            self.q, self.tt = self.q_cuoi, 'pa' if self.q_cuoi.pa else 'y' if self.q_cuoi.y else 'de'
            if not self.q.pa and not self.q.y:
                self.q.co_lg = True
        # 4. phần đầu file
        if self.tt == 'dau':
            return self._dau_file(x)
        # 5. nội dung
        if self.tt == 'chung':
            if x.t:
                self.chung.append(x.c)
            if x.troi:
                self.chung.append(Chuoi(x.troi))
            return
        if self.q is None:
            if self.duoi:
                if x.t or x.troi:
                    self.lg_roi.append((x.c + Chuoi(x.troi)).ra())
                return
            if x.t:
                self.phan[-1].loi_dan.append(x.c)
            if x.troi:
                self.cho_xet.append((x.troi, None, 0.0))
            return
        q, tt = self.q, self.tt
        if x.t:
            self._vao_cau(x)
        if x.troi:
            y = max(self.kho[k].y for k in x.troi)
            if self.q is None:
                self.cho_xet.append((x.troi, q, y))
            elif self.tt == 'lg':
                (self.cho_xet.append((x.troi, q, y)) if tt in ('pa', 'y') else self.q.lg.append(Chuoi(x.troi)))
            elif self.tt == 'de':
                self.q.hinh += x.troi
            else:
                self.cho_xet.append((x.troi, self.q, y))

    def _cau_trong_de(self, x: Dong, moi: Muc) -> bool:
        """"Cho các phát biểu sau." / "Câu 1. …" / "Câu 2. …" / "Số phát biểu đúng là": các dòng "Câu n" ở giữa là chữ
        của đề, không phải câu mới (file nguồn gõ nhầm (1), (2) thành Câu 1, Câu 2)."""
        q = self.q
        if q is None or self.tt != 'de' or moi.vi_du:
            return False
        de = [chi_chu(c.t) for c in q.de]
        if not de or not re.search(r'(?:phát\s*biểu|nhận\s*định|mệnh\s*đề|ý\s*kiến|yếu\s*tố)\b[^.?]{0,25}\b(?:sau|dưới)\b\W*(?:đây)?\W*$', de[0], re.I):
            return False
        if moi.so != sum(1 for t in de[1:] if _CAU.match(t)) + 1:
            return False
        for y in self._sau(x, 9):
            if re.match(r'\W*(?:số|có\s*bao\s*nhiêu|trong\s*(?:các|số))\b.{0,40}(?:phát\s*biểu|nhận\s*định|mệnh\s*đề|ý\s*kiến|yếu\s*tố|đúng|sai)', y.chu, re.I):
                return True
            if _NHAN_PA.match(y.t):
                return False
        return False

    def _cau_dan(self, x: Dong) -> bool:
        """"Sử dụng dữ liệu sau để trả lời Câu 5 và Câu 6: …" → dữ liệu dùng chung của câu 5."""
        t = x.t
        hit = _app.cau_dan_chung(t)
        if not hit:
            return False
        m, so, do_dang = hit
        if do_dang or len(so) < 2 or (self.q is not None and so[0] <= self.q.so and self.q.phan == len(self.phan) - 1):
            return False
        if len(so) > 8:
            return False
        if m.start() > 3 and self.q is not None:        # câu dẫn dính đuôi câu trước, chung một dòng
            self._vao_cau(Dong(x.c[:m.start()].cat_2_dau(), x.i, loai=x.loai))
            x = Dong(x.c[m.start():], x.i, x.troi)
        elif m.start() > 40:
            return False
        self.chung, self.chung_so = [x.c], so
        if x.troi:
            self.chung.append(Chuoi(x.troi))
        self.tt, self.q = 'chung', None
        return True

    def _nhan_tieu_de(self, x: Dong, td) -> bool:
        """Có thật sự mở phần mới ở đây không (tuỳ đang đọc tới đâu)."""
        loai, nhan, dan, ma = td
        chu = x.chu
        if self.duoi:
            if loai in ('phan', 'muc') and ma:
                self.duoi_phan, self.q, self.tt = ma, None, 'phan'
                self._bo('tiêu đề trong phần đáp án cuối file', x.c)
                return True
            if loai in ('phan', 'dang', 'muc') and self.tt != 'lg':
                self._bo('tiêu đề trong phần đáp án cuối file', x.c)
                self.q = None
                return True
            return False
        if self.tt == 'dau':
            if _HANH_CHINH.match(chu) or re.match(r'\W*(?:chuyên\s*đề|chủ\s*đề|đề)\b', chu, re.I):
                return False
            if loai == 'phan' and re.search(r'\d+\s*(?:câu|điểm)', chu) and any(_PHAN.match(y.t) for y in self._sau(x, 1)
                                                                                + self.dong[max(0, self.vt - 1):self.vt]):
                self._bo('bảng cấu trúc đề ở đầu file', x.c)
                return True
            if loai == 'yeu' and not self._sau_la_cau(x):
                return False
            if loai == 'muc' and not ma and _TEN_TAI_LIEU.search(chu) and not self.tieu_de and not _CHU_MUC.match(chu):
                return False                            # tên đề, tên bài
            if loai == 'muc' and (_CHO_BIET.match(chu) or not (
                    ma or _CHU_MUC.match(chu) or _TU_KHOA.match(chu) or x.cap or re.match(r'\d+\.\d', chu))):
                return False
        ly_thuyet = self.phan[-1].ly_thuyet
        if loai == 'so':
            if ly_thuyet and self.q is None:
                self.phan[-1].loi_dan.append(x.c)       # "1. Khái niệm" trong lý thuyết: dòng chữ đậm
                return True
            if self.tt == 'de' and self.q is not None and self.q.de and not self.q.vi_du:
                return False
        if loai == 'yeu':
            if self.tt == 'lg':
                sau = self._sau(x, 1)
                if not (x.c.mau_chung() and not KHOI_RE.search(x.t) and sau and _CAU.match(sau[0].t)
                        and not re.search(r'chọn|đáp|vậy|cách\s*\d|đúng|sai|kết\s*luận|[=⇒]', chu, re.I)):
                    return False
                self.ghi_chu.append(f'Dòng "{chu[:60]}" sau lời giải của {self.q.ten} được hiểu là tiêu đề mục (in cả ở Bản HS)')
            elif self.tt in ('phan', 'dau'):
                if ly_thuyet or not self._sau_la_cau(x) or (self.tt == 'phan' and self.phan[-1].label):
                    return False
            elif not (self.tt in ('pa', 'y') and self.q is not None and len(self.q.pa or self.q.y) >= 4):
                return False
        if loai == 'muc' and self.tt == 'de' and self.q is not None and not self.q.vi_du and not (ma or _hoa(chu) or x.cap):
            return False
        self._mo_phan(nhan, dan, ma)
        return True

    def _dau_file(self, x: Dong):
        chu = x.chu
        if x.t:
            if x.loai == 'bang':
                self.tt = 'phan'
                self.phan[-1].loi_dan.append(x.c)
                return
            so_muc = _SO_MUC.match(x.t) or _LA_MA.match(x.t)
            if _HANH_CHINH.match(chu) and not _CHO_BIET.match(chu):
                self._bo('khung đầu đề của file gốc (thay bằng đầu trang của mẫu)', x.c)
            elif self.tieu_de and re.match(r'\W*(?:chuyên\s*đề|chủ\s*đề|đề)\b', chu, re.I) and len(chu) <= 120 and not KHOI_RE.search(x.t):
                self._bo('khung đầu đề của file gốc (thay bằng đầu trang của mẫu)', x.c)
            elif not self.tieu_de and not so_muc and _TEN_TAI_LIEU.search(chu) and len(chu) <= 160 and (x.dam or x.giua or x.cap or _hoa(chu)):
                self.tieu_de = chu
                self._bo('tên tài liệu (đã đưa lên tiêu đề)', x.c)
            elif (x.giua or _hoa(chu)) and not so_muc and len(chu) <= 90 and not _CHO_BIET.match(chu) and not KHOI_RE.search(x.t) \
                    and self.vt < 25 and not re.search(r'[.;]\s*$', chu):
                self.ung_tieu_de = self.ung_tieu_de or (chu if len(chu.split()) >= 3 and '{' not in chu else '')
                self._bo('khung đầu đề của file gốc (thay bằng đầu trang của mẫu)', x.c)
            else:
                self.phan[-1].loi_dan.append(x.c)
        if x.troi:
            nho = all(self.kho[k].cao <= 3.2 for k in x.troi) and self.vt < 12
            if nho:
                self._bo('logo / hình ở khung đầu đề', x.troi)
            else:
                self.cho_xet.append((x.troi, None, 2.0))        # 2.0 = nằm ở đầu đề

    # ── hình chưa rõ chủ (W7) ────────────────────────────────────────────────
    def _chia_hinh(self):
        ds = [q for p in self.phan for q in p.ds]
        vt = {id(q): i for i, q in enumerate(ds)}
        for n, (hinh, q, y) in enumerate(self.cho_xet):
            i = vt.get(id(q), None) if q is not None else None
            sau = None
            if q is None:                               # hình neo ở tiêu đề / lời dẫn → câu đầu tiên sau đó
                sau = self._cau_sau_hinh(hinh, ds)
            elif i is not None and i + 1 < len(ds):
                sau = ds[i + 1]
            chu_q = ' '.join(c.t for c in q.de) if q is not None else ''
            chu_s = ' '.join(c.t for c in sau.de) if sau is not None else ''
            co_q = q is not None and (bool(q.hinh) or any(self.kho[k].loai == 'hinh' for c in q.de for k in c.t if la_khoi(k)))
            co_s = sau is not None and (bool(sau.hinh) or any(self.kho[k].loai == 'hinh' for c in sau.de for k in c.t if la_khoi(k)))
            co_s = co_s or (sau is not None and any(q2 is sau for _h, q2, _y in self.cho_xet[n + 1:]))
            if q is None and y == 2.0 and not _app.nhac_hinh(chi_chu(chu_s)):
                self._bo('hình ở khung đầu đề', hinh)
                self.ghi_chu.append('Hình lớn ở đầu đề (thường là phiếu tô đáp án) đã bỏ vì câu đầu tiên không nhắc tới hình')
                continue
            nhac_q, nhac_s = _app.nhac_hinh(chi_chu(chu_q)), _app.nhac_hinh(chi_chu(chu_s))
            if q is None:
                chu = sau
            elif sau is None:
                chu = q
            elif nhac_s and not co_s and (not nhac_q or co_q):
                chu = sau
            elif nhac_q and not co_q:
                chu = q if not (nhac_s and not co_s and y > 0.3) else sau
            else:
                chu = q
            if chu is None:
                self.phan[-1].loi_dan.append(Chuoi(hinh))
            else:
                chu.hinh = (hinh + chu.hinh) if chu is sau else chu.hinh + hinh
                if q is not None and chu is sau:
                    self.ghi_chu.append(f'{sau.ten}: hình neo ở cuối {q.ten} trong file gốc được đưa về {sau.ten} '
                                        f'(đề {sau.ten} nhắc tới hình)')

        # hình đứng riêng ngay trên tiêu đề, câu kế tiếp nhắc tới hình mà chưa có → của câu đó
        co = lambda m: bool(m.hinh) or any(self.kho[k].loai in ('hinh', 'bang') for c in m.de + [p[1] for p in m.pa]
                                           for k in KHOI_RE.findall(c.t))
        # hình (+ dòng chú thích) đứng riêng ở cuối đề của câu KHÔNG nhắc tới hình, câu kế nhắc mà chưa có → của câu kế
        for q, sau in zip(ds, ds[1:]):
            if q.pa or q.y or q.lg or len(q.de) < 2 or co(sau) or not _CAN_HINH.search(chi_chu(' '.join(c.t for c in sau.de))):
                continue
            k = len(q.de)
            la_hinh = lambda c: KHOI_RE.search(c.t) and not chi_chu(c.t).strip() and \
                all(self.kho[x].loai == 'hinh' for x in KHOI_RE.findall(c.t))
            if k > 2 and not la_hinh(q.de[-1]) and la_hinh(q.de[-2]) and len(chi_chu(q.de[-1].t)) <= 110 and '?' not in q.de[-1].t:
                k -= 1
            while k > 1 and la_hinh(q.de[k - 1]):
                k -= 1
            if any(la_hinh(c) for c in q.de[k:]) and not _app.nhac_hinh(chi_chu(' '.join(c.t for c in q.de[:k]))):
                sau.de += q.de[k:]
                del q.de[k:]
                self.ghi_chu.append(f'{sau.ten}: hình đứng ngay trên {sau.ten} trong file gốc được đưa về {sau.ten} '
                                    f'(đề {sau.ten} nhắc tới hình, {q.ten} thì không)')
        # hình TRÔI neo ở câu không nhắc tới hình, câu kế (hoặc câu trước) nhắc mà chưa có; hoặc một câu neo hai hình cách
        # xa nhau theo chiều dọc mà câu kế đang thiếu → hình thấp hơn là của câu kế
        can = lambda m: not co(m) and bool(_CAN_HINH.search(chi_chu(' '.join(c.t for c in m.de))))
        for i, q in enumerate(ds):
            noi = [k for k in q.hinh if la_khoi(k) and self.kho[k].loai == 'hinh' and self.kho[k].troi]
            sau, truoc = ds[i + 1] if i + 1 < len(ds) else None, ds[i - 1] if i else None
            if not noi:
                continue
            chu_q = chi_chu(' '.join(c.t for c in q.de))
            dich, di = None, noi
            if not _app.nhac_hinh(chu_q):
                dich = sau if sau is not None and can(sau) else truoc if truoc is not None and can(truoc) else None
            elif len(noi) >= 2 and sau is not None and can(sau) and not re.search(r'(?:các|hai|những)\s+hình|hình\s*2', chu_q, re.I):
                xep = sorted(noi, key=lambda k: self.kho[k].y)
                if self.kho[xep[-1]].y - self.kho[xep[-2]].y >= 2.5:
                    dich, di = sau, xep[-1:]
            if dich is not None:
                q.hinh = ''.join(k for k in q.hinh if k not in di)
                dich.hinh += ''.join(di)
                self.ghi_chu.append(f'{dich.ten}: hình neo ở {q.ten} trong file gốc được đưa về {dich.ten} (đề {dich.ten} nhắc tới '
                                    f'hình mà chưa có)')
        for i, p in enumerate(self.phan):
            sau = next((r for r in self.phan[i:] if r.ds or r.ly_thuyet), None)
            if p.ly_thuyet or sau is None or not sau.ds or any(r.loi_dan for r in self.phan[i + 1:self.phan.index(sau) + 1]):
                continue
            m = sau.ds[0]
            duoi = []
            while p.loi_dan and KHOI_RE.search(p.loi_dan[-1].t) and not chi_chu(p.loi_dan[-1].t).strip() and \
                    all(self.kho[k].loai == 'hinh' for k in KHOI_RE.findall(p.loi_dan[-1].t)):
                duoi.insert(0, p.loi_dan.pop())
            if duoi and _CAN_HINH.search(chi_chu(' '.join(c.t for c in m.de))) and not co(m):
                m.hinh = ''.join(c.t.strip() for c in duoi)
                self.ghi_chu.append(f'{m.ten}: hình đứng trước tiêu đề trong file gốc được đưa về {m.ten} (đề nhắc tới hình)')
            else:
                p.loi_dan += duoi

    def _cau_sau_hinh(self, hinh, ds):
        """Câu đầu tiên đứng sau vị trí của hình trong file."""
        i0 = next((x.i for x in self.dong if hinh and hinh[0] in x.troi), None)
        for x in self.dong:
            if i0 is not None and x.i >= i0 and _CAU.match(x.t):
                so = int(_CAU.match(x.t).group(2).split('.')[-1])
                for q in ds:
                    if q.so == so and q.de and any(q.de[0].t and q.de[0].t in y.t for y in self.dong if y.i == x.i):
                        return q
                break
        return None

    # ── ghép phần đáp án cuối file ───────────────────────────────────────────
    def _ghep_duoi(self):
        ds = [q for p in self.phan for q in p.ds]
        ma = {id(q): p.ma for p in self.phan for q in p.ds}

        # bảng đáp án: theo phần + số câu, đáp án phải hợp dạng câu
        thieu = 0
        for phan, cap in self.bang_duoi:
            for so, gt in cap:
                ung = [q for q in ds if q.so == so and not q.vi_du and not q.dap_bang and self._hop_dap_an(q, gt)]
                q = next((q for q in ung if phan and ma[id(q)] == phan), None) or (ung[0] if ung else None)
                if q is None:
                    thieu += 1
                else:
                    q.dap_bang = gt
        if thieu:
            self.ghi_chu.append(f'{thieu} đáp án trong bảng đáp án của file gốc không khớp câu nào')

        # lời giải: cùng phần + cùng số; trùng số thì lấy bản có đáp án khớp bảng đáp án / đề giống hơn
        con = list(self.muc_duoi)
        cap = {}
        for i, q in enumerate(ds):
            ung = [r for r in con if r.so == q.so and r.vi_du == q.vi_du and
                   (not r.phan or not any(m == r.phan for m in ma.values()) or ma[id(q)] == r.phan)]
            if not ung:
                continue
            if len(ung) > 1:
                cung_so = [x for x in ds if x.so == q.so and x.vi_du == q.vi_du and x is not q and id(x) not in cap]
                if len({r.phan for r in ung}) == 1 and not cung_so:
                    ung.sort(key=lambda r: -(2 * bool(q.dap_bang and self._dap_cua(r) == q.dap_bang) + self._giong_de(q, r)))
            cap[id(q)] = ung[0]
            con.remove(ung[0])
        # bản dư nằm lọt giữa hai lời giải đã khớp, đúng một câu ở giữa còn thiếu → câu đó (đánh nhầm số)
        vt = {id(cap[id(q)]): i for i, q in enumerate(ds) if id(q) in cap}
        for r in list(con):
            k = self.muc_duoi.index(r)
            t = vt.get(id(self.muc_duoi[k - 1])) if k else -1
            s = vt.get(id(self.muc_duoi[k + 1])) if k + 1 < len(self.muc_duoi) else len(ds)
            if t is not None and s is not None and s - t == 2 and id(ds[t + 1]) not in cap:
                q = ds[t + 1]
                cap[id(q)] = r
                vt[id(r)] = t + 1
                con.remove(r)
                self.ghi_chu.append(f'Phần đáp án cuối file ghi "{r.ten}" ở chỗ của {q.ten} → ghép vào {q.ten}, Thầy xem lại')
        for q in ds:
            if id(q) in cap:
                self._ghep_mot(q, cap[id(q)])
        for r in con:
            self.lg_roi += [f'{r.ten} (phần đáp án của file gốc):'] + [c.ra() for c in r.de] + \
                [f'{a}. ' + c.ra() for a, c, _ in r.pa] + [f'{a}) ' + '\n'.join(c.ra() for c in cs) for a, cs, _d, _x in r.y] + \
                [c.ra() for c in r.lg] + ([r.hinh] if r.hinh else []) + ([f'Đáp án: {r.dap_lg}.'] if r.dap_lg else [])
            self.ghi_chu.append(f'Lời giải "{r.ten}" ở phần đáp án cuối file không khớp câu nào → in riêng ở cuối Bản GV')

    @staticmethod
    def _dap_cua(r: Muc) -> str:
        lg = '\n'.join(chi_chu(c.t) for c in r.lg)
        return r.dap_lg or _app.ai_mcq(lg) or _app.ai_short(lg)[0]

    @staticmethod
    def _giong_de(q: Muc, r: Muc) -> float:
        a, b = _gon(' '.join(c.t for c in q.de)), _gon(' '.join(c.t for c in r.de))
        if not a or not b:
            return 0.0
        return 1.0 if a[:40] == b[:40] else SequenceMatcher(None, a[:300], b[:300], autojunk=False).ratio()

    def _ghep_mot(self, q: Muc, r: Muc):
        """Nội dung của một câu ở phần đáp án cuối file → lời giải của câu q; đề chép lại thì bỏ."""
        if self._giong_de(q, r) >= 0.7:
            for c in r.de:
                self._bo('đề chép lại ở phần đáp án cuối file', c)
            for a, c, _ in r.pa:
                self._bo('phương án chép lại ở phần đáp án cuối file', c)
            for a, cs, _d, _x in r.y:
                for c in cs:
                    self._bo('ý chép lại ở phần đáp án cuối file', c)
            if r.hinh:
                self._bo('hình chép lại ở phần đáp án cuối file', r.hinh)
            if not q.dap_bang:
                q.dap_bang = dap_an_danh_dau(r.pa)[0]
            them = r.lg
        else:
            them = r.de + [self._nhan(f'{a}. ') + c for a, c, _ in r.pa] + \
                [(self._nhan(f'{a}) ') + c if k == 0 else c) for a, cs, _d, _x in r.y for k, c in enumerate(cs)] + r.lg
            if r.hinh:
                them = them + [Chuoi(r.hinh)]
        giu, self.q = self.q, q
        for c in them:
            self._them_lg(c)
        self.q = giu
        q.dap_lg = q.dap_lg or r.dap_lg
        q.co_lg = q.co_lg or bool(q.lg)

    @staticmethod
    def _nhan(s: str) -> Chuoi:
        c = Chuoi()
        c.them(s, ('b', ''))
        return c

    @staticmethod
    def _hop_dap_an(q: Muc, gt: str) -> bool:
        if re.fullmatch(r'[A-D]', gt):
            return bool(q.pa) or not q.y
        if re.fullmatch(r'[ĐS?]{2,8}', gt):
            return bool(q.y)
        return not q.pa and not q.y


def doc_bang_dap_an(hang: list) -> list:
    """Các hàng ô chữ của bảng đáp án → [(số câu, đáp án)]."""
    ra = []
    ds = {'đ': 'Đ', 'đúng': 'Đ', 's': 'S', 'sai': 'S'}
    # "Câu | 1 | 2 …" trên, "Đáp án | …" dưới (có thể nhiều cặp hàng); hoặc hàng a b c d
    i = 0
    while i < len(hang):
        h = hang[i]
        so = [re.match(r'^(?:câu\s*)?(\d{1,3})\.?$', x, re.I) for x in h]
        if sum(bool(m) for m in so) >= 2:
            j = i + 1
            cot = {k: [] for k, m in enumerate(so) if m}
            while j < len(hang) and not sum(bool(re.match(r'^(?:câu\s*)?\d{1,3}\.?$', x, re.I)) for x in hang[j][:1]):
                if re.match(r'^câu', hang[j][0], re.I):
                    break
                for k in cot:
                    if k < len(hang[j]) and hang[j][k]:
                        cot[k].append(hang[j][k])
                j += 1
            for k, v in cot.items():
                gt = ''.join(ds.get(x.lower(), x) for x in v) if len(v) > 1 else (v[0] if v else '')
                if gt:
                    ra.append((int(so[k].group(1)), re.sub(r'\s+', '', gt)))
            i = max(j, i + 1)
            continue
        i += 1
    if ra:
        return ra
    for h in hang:
        k = 0
        while k < len(h):
            x = h[k]
            m = re.match(r'^(?:câu\s*)?(\d{1,3})\s*[.):\-]?\s*([A-D]|[ĐS]{2,8})$', x, re.I)
            if m:
                ra.append((int(m.group(1)), m.group(2).upper()))
            else:
                m = re.match(r'^(?:câu\s*)?(\d{1,3})\.?$', x, re.I)
                if m and k + 1 < len(h):
                    sau = [ds[y.lower()] for y in h[k + 1:k + 5] if y.lower() in ds]
                    if len(sau) >= 2:
                        ra.append((int(m.group(1)), ''.join(sau)))
                        k += len(sau)
                    elif h[k + 1]:
                        ra.append((int(m.group(1)), re.sub(r'\s+', '', h[k + 1])))
                        k += 1
            k += 1
    return ra


# ── Muc → Question của app ───────────────────────────────────────────────────

def _dinh_dang(c: Chuoi, sach: bool) -> str:
    """W5: bỏ định dạng phủ kín cả dòng (đánh dấu đáp án, đề in đậm hết); định dạng một phần thì giữ."""
    if not sach:
        return c.ra()
    a = list(c.a)
    for co in 'biu':                            # định dạng chỉ phủ dấu câu ("hợp lực**.**") → bỏ
        i = 0
        while i < len(a):
            j = i
            while j < len(a) and (co in a[j][0]) == (co in a[i][0]):
                j += 1
            if co in a[i][0] and not any(x.isalnum() for x in chi_chu(c.t[i:j])):
                a[i:j] = [(k.replace(co, ''), m) for k, m in a[i:j]]
            i = j
    c = Chuoi(c.t, a)
    return c.ra(''.join(k for k in 'biu' if c.het(k)))


def _chan_pa(s: str) -> str:
    """Đề tự luận có chữ "… điểm A. … điểm B. …": chèn ký tự nối vô hình để khâu lập khối không cắt nhầm."""
    if _app.split_options_from_text(s, [])[0] == s:
        return s
    return re.sub(r'([A-D])(?=\s*[.):])', '\\1\u2060', s)


class _Dung:
    """Dựng Document từ kết quả quét."""

    def __init__(self, z: _Quet):
        self.z, self.kho = z, z.kho
        self.D, self.S, self.Q = _app.tai_lieu_moi()
        self.nhom_so = set()                    # số các câu của nhóm câu ghép gần nhất (hình nằm ở câu đầu nhóm)

    def _kieu(self, m: Muc, p: Phan) -> str:
        if len(m.pa) >= 2:
            return 'mcq'
        if len(m.y) >= 2:
            de = ' '.join(chi_chu(c.t) for c in m.de)
            if len(m.y) > 4:
                return 'essay'
            if p.loai == 'dung_sai' or any(x[3] is not None for x in m.y) or re.search(r'đúng\s*(?:,|/|hay|hoặc|[-–])\s*(?:là\s*)?sai', de, re.I) \
                    or re.fullmatch(r'[ĐS?]{2,4}', m.dap_bang or '') or re.fullmatch(r'[ĐS]{2,4}', m.dap_lg or ''):
                return 'tf'
            if p.loai == 'tu_luan':
                return 'essay'
            if any(x[2]['u'] or x[2]['sao'] for x in m.y) and not all(x[2]['u'] for x in m.y):
                return 'tf'
            lg = '\n'.join(chi_chu(c.t) for c in m.lg)
            if len({a.lower() for a, _ in _TF_LG.findall(lg)}) >= 3:
                return 'tf'
            loi = sum(1 for x in m.y if len(re.findall(r'[^\W\d_]{2,}', chi_chu(x[1][0].t))) >= 2)
            if len(m.y) == 4 and loi >= 3 and not any(_Y_LA_CAU_HOI.search(chi_chu(x[1][0].t)) for x in m.y):
                return 'tf'
            return 'essay'
        if p.loai == 'tra_loi_ngan' or (not m.vi_du and p.loai != 'tu_luan' and
                                        _SO_RE.match((m.dap_lg or m.dap_bang).replace(' ', '') or 'x')):
            return 'short'
        return 'essay'

    def cau(self, m: Muc, p: Phan):
        q = self.Q(number=m.so or 1, kind='vi_du' if m.vi_du else '')
        kieu = self._kieu(m, p)
        q.kieu_quet = kieu
        if m.so_in:
            q.so_in = m.so_in
        if m.tien_to == 'Bài':
            q.tien_to = 'Bài'
        de = [_dinh_dang(c, True) for c in m.de]
        gc = self.z.ghi_chu
        if kieu == 'mcq':
            for a, cs, _d, _x in m.y:                       # các nhận định a) b) c) đứng trước A–D
                de += [f'{a}) ' + _dinh_dang(cs[0], True)] + [_dinh_dang(c, True) for c in cs[1:]]
            q.options = [f'{a}. ' + _dinh_dang(c, True) for a, c, _ in m.pa]
        elif m.pa:                                          # chỉ có một nhãn "A." lẻ → vẫn là chữ của đề
            de += [f'{a}. ' + _dinh_dang(c, True) for a, c, _ in m.pa]
        if kieu == 'tf':
            hinh_y = ''
            for a, cs, _d, _x in m.y:
                s = ' '.join(_dinh_dang(c, True) for c in cs)
                lon = ''.join(k for k in KHOI_RE.findall(s) if self.kho[k].loai == 'bang' or
                              (self.kho[k].loai == 'hinh' and self.kho[k].cao > 1.2))
                for k in lon:
                    s = s.replace(k, '')
                hinh_y += lon
                q.sub_items.append(f'{a}) ' + re.sub(r'[ \t]+', ' ', s).strip())
            m.hinh += hinh_y
        elif kieu != 'mcq':
            for a, cs, _d, _x in m.y:
                de += [f'{a}) ' + _dinh_dang(cs[0], True)] + [_dinh_dang(c, True) for c in cs[1:]]
        co_hinh = m.hinh or any(k.loai in ('hinh', 'bang') for x in de + q.options for k in self.kho.trong(x))
        if not co_hinh and _CAN_HINH.search(' '.join(chi_chu(x) for x in de)):
            trong = [c for c in m.lg if any(self.kho[k].loai == 'hinh' for k in KHOI_RE.findall(c.t))]
            if trong and not any(re.search(r'[^\W\d_]{3,}', re.sub(r'(?i)đáp\s*(?:án|số)|lời\s*giải', '', chi_chu(c.t))) for c in m.lg):
                m.lg = [c for c in m.lg if c not in trong]      # "Lời giải" gõ nhầm lên trên hình của đề
                m.hinh = ''.join(c.t.strip() for c in trong)
                gc.append(f'{m.ten}: hình nằm dưới chữ "Lời giải" trong file gốc được chuyển lên đề (đề nhắc tới hình, lời giải '
                          'chỉ có đáp số)')
        if m.hinh:
            de.append(m.hinh)
        q.text = '\n'.join(x for x in de if x)
        if kieu != 'mcq':
            q.text = _chan_pa(q.text)
        self._bo_nhan_thua(m)
        q.ai_solution = '\n'.join(x for x in (c.ra() for c in m.lg) if x)
        if m.muc_goc:
            q.muc_goc = m.muc_goc
        q.muc_goc_y = {x[0]: x[2]['muc'] for x in m.y if x[2].get('muc')}
        if m.chung:
            q.shared_context = '\n'.join(x for x in (c.ra() for c in m.chung) if x)
            q._shared_for = list(m.chung_so)
        self._dap_an(m, q, kieu, gc)
        q.muc = m
        if m.chung_so:
            self.nhom_so = set(m.chung_so)
        tat = '\n'.join([q.text, *q.options, *q.sub_items])
        if _CAN_HINH.search(chi_chu(q.text)) and not any(k.loai in ('hinh', 'bang') for k in self.kho.trong(tat)) and \
                m.so not in self.nhom_so:
            gc.append(f'{m.ten}: đề nhắc tới hình nhưng file gốc không có hình nào ở câu này → Thầy xem lại')
        return q

    def _bo_nhan_thua(self, m: Muc):
        """"Phương pháp:" / "Cách giải:" đứng trơ (không có nội dung theo sau, hoặc mở đầu lời giải)."""
        la = lambda c, ten: re.fullmatch(ten + r'\s*:?', chi_chu(c.t).strip(), re.I) and not KHOI_RE.search(c.t)
        while m.lg and la(m.lg[-1], r'(?:phương\s*pháp|cách\s*giải)'):
            self.z._bo('nhãn "Phương pháp / Cách giải" đứng trơ', m.lg.pop())
        if len(m.lg) > 1 and la(m.lg[0], r'phương\s*pháp') and la(m.lg[1], r'cách\s*giải'):
            self.z._bo('nhãn "Phương pháp / Cách giải" đứng trơ', m.lg.pop(0))
        if m.lg and la(m.lg[0], r'cách\s*giải'):
            self.z._bo('nhãn "Phương pháp / Cách giải" đứng trơ', m.lg.pop(0))

    def _dap_an(self, m: Muc, q, kieu: str, gc: list):
        """W3."""
        lg = '\n'.join(chi_chu(c.t) for c in m.lg)
        nguon = []
        if kieu == 'mcq':
            a, cach = dap_an_danh_dau(m.pa)
            nguon = [(a, f'nhãn {cach}'), (m.dap_bang if re.fullmatch(r'[A-D]', m.dap_bang or '') else '', 'bảng đáp án'),
                     (m.dap_lg if re.fullmatch(r'[A-D]', m.dap_lg or '') else '', 'lời giải'), (_app.ai_mcq(lg), 'lời giải')]
        elif kieu == 'tf':
            n = len(m.y)
            v = [x[3] for x in m.y]
            s1 = ''.join('?' if x is None else 'Đ' if x else 'S' for x in v) if any(x is not None for x in v) else ''
            u = [x[2]['sao'] or x[2]['u'] for x in m.y]
            mau_y = [x[2]['mau'] for x in m.y]
            s2 = ''.join('Đ' if x else 'S' for x in u) if any(u) and not all(u) else ''
            if not s2 and len(set(mau_y)) == 2 and '' in mau_y:
                s2 = ''.join('Đ' if x else 'S' for x in mau_y)
            t = {}
            for a, k in _TF_LG.findall(lg):
                t[a.lower()] = 'Đ' if k[0].lower() == 'đ' else 'S'
            s3 = ''.join(t.get('abcd'[i], '?') for i in range(n)) if len(t) >= 2 else ''
            nguon = [(s1, 'bảng Đúng–Sai'), (s2, 'nhãn ý được đánh dấu'),
                     (m.dap_bang if re.fullmatch(r'[ĐS?]{2,8}', m.dap_bang or '') else '', 'bảng đáp án'),
                     (m.dap_lg if re.fullmatch(r'[ĐS?]{2,8}', m.dap_lg or '') else '', 'lời giải'), (s3, 'lời giải')]
        elif kieu == 'short':
            x = m.dap_bang if m.dap_bang and _SO_RE.match(m.dap_bang) else ''
            a, mu = _app.ai_short(lg)
            nguon = [(x, 'bảng đáp án'), (m.dap_lg if _SO_RE.match((m.dap_lg or 'x').replace(' ', '')) else '', 'lời giải'),
                     ('' if mu else a, 'lời giải')]
        nguon = [(a, b) for a, b in nguon if a]
        if not nguon:
            return
        a = nguon[0][0]
        for b, noi in nguon[1:]:
            khac = a.replace('.', ',') != b.replace('.', ',') if kieu != 'tf' else \
                any(x != y and '?' not in (x, y) for x, y in zip(a, b))
            if khac:
                gc.append(f'{m.ten}: đáp án theo {nguon[0][1]} là {a}, theo {noi} là {b} — đang dùng {a}, Thầy xem lại')
                break
        if kieu == 'tf':
            a = (a + '????')[:4]
        q.correct_answer = a

    def tai_lieu(self) -> tuple:
        z = self.z
        doc = self.D(title=z.tieu_de or '')
        ds_muc = []
        truoc = None
        for p in z.phan:
            if not (p.label or p.loi_dan or p.ds):
                continue
            s = self.S(type=p.loai or 'bai_tap', label=p.label, is_theory=p.ly_thuyet)
            dan = [_dinh_dang(c, bool(re.match(r'\W*(?:thí\s*sinh|học\s*sinh|mỗi\s*câu|trong\s*mỗi)', c.t, re.I))) for c in p.loi_dan]
            if dan and _PP_RE.match(chi_chu(p.loi_dan[0].t)):
                dan[0] = p.loi_dan[0].ra('biu')
            s.intro = '\n'.join(x for x in dan if x)
            if p.noi_tiep:
                s.noi_tiep = True
            for m in p.ds:
                q = self.cau(m, p)
                s.questions.append(q)
                ds_muc.append(m)
            if not s.questions and s.type != 'ly_thuyet' and not p.ly_thuyet:
                s.type = 'khac'
            doc.sections.append(s)
            truoc = s
        _app.noi_cau_ghep(doc)
        return doc, ds_muc


def quet(d, ten_file: str = '') -> KetQua:
    """Quét một docx.Document đang mở (không sửa nó)."""
    b = BoDoc(d)
    dong = b.doc()
    dong_nguon = [x.t + x.troi + ' '.join(' '.join(h) for h in x.hang) for x in dong]
    z = _Quet(b, dong)
    z.chay()
    dg = _Dung(z)
    doc, muc = dg.tai_lieu()
    return KetQua(doc=doc, kho=b.kho, tieu_de=z.tieu_de or z.ung_tieu_de, phan=z.phan, muc=muc, lg_roi=z.lg_roi, bo=z.bo,
                  ghi_chu=z.ghi_chu, dong_nguon=dong_nguon)
