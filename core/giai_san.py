# -*- coding: utf-8 -*-
"""LỜI GIẢI, ĐÁP ÁN CÓ SẴN trong tệp Thầy nhập (Nhập đề). Thuần quy tắc, không gọi AI.

L1  Tệp có lời giải hay không là do LỚP CHỮ quyết định (nhãn "Lời giải:", "Hướng dẫn giải", "Đáp án: B"… có chữ thật đứng sau).
    Nhãn để trống ("Lời giải: ……", "Đáp án:" + ô trống) không tính. Tệp không có lời giải đi đúng đường cũ, không đổi một chữ nào.
L2  Lời giải của câu nào nằm ở Question.ai_solution của câu ấy, hình của nó ở solution_images. Không chữ nào của lời giải được ở lại
    trong đề, phương án, ý, lời dẫn: Bản học sinh in ra là lộ đáp án.
L3  Word: lời giải cắt thẳng từ chữ của tệp, AI không thấy và không chép lại. PDF: công thức là hình nên AI phải chép; app cắt ảnh
    trang theo mốc "Câu n" để mỗi câu cùng lời giải của nó nằm trọn trong MỘT lượt đọc, rồi đối chiếu với lớp chữ.
L4  Lời giải, bảng đáp án dồn cuối tệp ghép về câu theo đề + phần + số. Có hai chỗ ghép được như nhau thì không ghép, báo Thầy.
L5  Đáp án rút từ chính lời giải hoặc bảng đáp án bằng hàm của Xuất Azota. Lời giải không kết luận rõ → để trống, không đoán.
"""
import os
import functools
import re
from collections import Counter

from core.chu_viet import nfc

HINH_GIAI = '_giai.png'              # đuôi tên tệp của hình cắt ra từ vùng lời giải
MAX_MANH = 4                         # số ảnh tối đa của một lượt đọc (trang + phần nối tiếp ở các trang sau)

# ── Nhận một dòng ───────────────────────────────────────────────────
_RAC_DAU = re.compile(r'^[\s>~*_#•▪❖➢✓🡺\-–—.]*(?=\S)')
_MANH = (r'(?i:lời\s*giải|bài\s*giải|hướng\s*dẫn\s*(?:giải|chấm|chi\s*tiết|trả\s*lời|phân\s*tích)|giải\s*chi\s*tiết'
         r'|đáp\s*án\s*(?:và|\+|-|–|/|&)\s*(?:lời\s*giải|hướng\s*dẫn(?:\s*giải)?|giải(?:\s*thích)?))'
         r'(?i:\s*(?:chi\s*tiết|tham\s*khảo|tóm\s*tắt|vắn\s*tắt|ngắn\s*gọn|theo\s*quy\s*trình\s*\w+))?')
_MANH_RE = re.compile(r'(?:' + _MANH + r'|(?i:hướng\s*dẫn|hdg?)(?=\s*(?:\(|[:.]|$)))\s*(?:\([^()]{0,60}\))?\s*(?:[*_]*\s*[:.–-]\s*|(?=\s*$|\s+[$A-ZĐÀ-Ỹ=⇒]|\s*!\[|\s*\{\{IMG_))')
_GIAI_RE = re.compile(r'(?i:giải)\s*[*_]*\s*(?::\s*|$)')
# Bỏ "Đáp án A: đúng" (lời bàn từng phương án) và "Đáp án: ………"
_DAP_RE = re.compile(r'(?i:đáp\s*án(?:\s*đúng)?(?:\s*là)?)\s*[*_]*\s*[:.]?\s*[*_]*\s*(?:(?i:câu)\s*\d+\s*[:.]?\s*)?'
                     r'(?=[A-D](?![\wÀ-ỹ])(?!\s*[:=])|[-−–]?\s*\d|(?:[ĐS]\W{0,3}){4}(?![\wÀ-ỹ])|a\s*[).]\s*[*_]*(?i:đ|s))')
_SO_RE = re.compile(r'(?:(?i:đáp\s*số)|ĐS)\s*[*_]*\s*[:.]\s*[*_]*\s*(?=[^\s.…_])')
_CHON_RE = re.compile(r'(?:=>|⇒|→)?\s*(?i:chọn)\s*(?:(?i:đáp\s*án|phương\s*án|câu)\s*)?[*_]*\s*[A-D]\s*[*_]*\s*(?:$|[.,;:)])')
_CHAM = re.compile(r'[.…_]{2,}|\\?\.(?:\\?\.)+|[☐□]')
_NHAN_BO = re.compile(r'(?i:lời\s*giải|bài\s*giải|hướng\s*dẫn(?:\s*giải)?|giải|đáp\s*án|đáp\s*số|kết\s*quả|chi\s*tiết)')

_CAU_BANG = re.compile(r'^\W*(?:Câu(?:\s*(?:hỏi|số))?\s*:?\s*\d+\.?(?:\s+\d+\.?)+|\d{1,3}\.?(?:\s+\d{1,3}\.?){3,})\s*$', re.I)          # hàng số câu của bảng đáp án
_MOT_Y = re.compile(r'[A-D]|[-−]?\d+(?:[.,]\d+)?|[ĐS]{4}')
_Y_BANG = re.compile(r'^\W*Câu\s*(?:hỏi|số)?\s*:?\s*a\W*\s+b\W*\s+c\W*\s+d\W*\s*$', re.I)
_PHAN_RE = re.compile(r'^(?:(?:PHẦN|Phần)\s+(?:[IVX]+|\d+|[A-D])(?![\wÀ-ỹ])|(?:DẠNG|Dạng|CHỦ\s*ĐỀ|Chủ\s*đề|CHUYÊN\s*ĐỀ|Chuyên\s*đề|CHƯƠNG|Chương)\s*[\dIVX]+(?![\wÀ-ỹ])'
                      r'|(?:MÃ\s+)?ĐỀ\s+(?:SỐ|ÔN|THI|KIỂM|CHÍNH|\d)|[-–—\s]*(?:HẾT|Hết)[-–—.\s]*$)')
_MUC_RE = re.compile(r'^[IVX]{1,4}\s*[.)]\s*\S')
_MUC_HOA_RE = re.compile(r'^[A-E]\s*[.)]\s+[A-ZÀ-ỸĐ][A-ZÀ-ỸĐ\s,–-]{6,}')


def sach(t: str) -> str:
    """Dòng chữ để xét nhãn: bỏ dấu trích dẫn, in đậm, đầu dòng của Markdown."""
    t = re.sub(r'^(?:\s*>)+\s?', '', nfc(t or '')).replace('\\–', '–')
    t = re.sub(r'^\s*={2,}\s*(?=[A-ZĐ])', '', t)
    return _RAC_DAU.sub('', t).strip()


def nhan(t: str):
    """Dòng mở đầu một lời giải → (loại, phần nội dung trên cùng dòng), không phải → None.
    Loại: 'manh' (Lời giải, Hướng dẫn giải…) · 'dap' (Đáp án: B, Chọn B) · 'yeu' (Đáp số: 5 m — nhiều phiếu in sẵn cho học sinh tự dò,
    nên một mình nó chưa đủ để coi là tệp có lời giải)."""
    s = sach(t)
    for mau in (_MANH_RE, _GIAI_RE):
        m = mau.match(s)
        if m:
            return 'manh', s[m.end():].lstrip('*_ ').strip()
    if _DAP_RE.match(s) or _CHON_RE.match(s):
        return 'dap', s
    return ('yeu', s) if _SO_RE.match(s) else None


def that(chu: str) -> bool:
    """Phần sau nhãn có nội dung thật, không phải dòng chấm hay ô để học sinh điền."""
    chu = nfc(chu or '')
    if _DAP_RE.search(chu) or _CHON_RE.search(chu):
        return True
    s = _NHAN_BO.sub('', _CHAM.sub(' ', chu))
    return len(re.findall(r'[^\W\d_]', s)) >= 8 or bool(re.search(r'=>|⇒|[=≈]|\{\{IMG_|!\[', s))


# Chỗ HẾT lời giải khi dòng kế không phải "Câu n": tiêu đề không đánh số, đoạn dữ liệu cho mấy câu sau, câu để trần, lý thuyết.
# Nuốt nhầm các dòng ấy vào lời giải là câu sau mất dữ kiện mà không ai hay (tệp DINH LUAT III MA SAT, Câu 16, 17).
_TIEU_RE = re.compile(r'^(?:\d+\s*[.)–-]+\s*)?(?i:(?:phần\s+|câu\s+(?:hỏi\s+)?|bài\s+tập\s+|ví\s+dụ\s+)?(?:trắc\s+nghiệm|tự\s+luận|trả\s+lời\s+ngắn|điền\s+đáp\s+án'
                       r'|đúng\s*[-–/,]?\s*sai(?!\s*[-–,;]?\s*(?:đúng|sai)))|bài\s+tập|luyện\s+tập|ví\s+dụ\s*$)(?![\wÀ-ỹ])')
_DUNG_CHUNG_RE = re.compile(r'^(?i:sử\s+dụng|dùng|dựa\s+(?:vào|trên)|căn\s+cứ|đọc)\s.{0,70}(?i:thông\s+tin|dữ\s+liệu|dữ\s+kiện|đồ\s+thị|hình|bảng|đoạn).{0,70}'
                            r'(?i:cho|trả\s+lời|giải|làm)\s+(?:(?i:các|cả|những|hai|ba|bốn|\d)\s+)*(?i:câu|bài)(?![\wÀ-ỹ])')
_XONG_RE = re.compile(r'(?:Chọn\s+(?:(?i:đáp\s+án|phương\s+án)\s+)?[A-D]|Đáp\s*số\s*:.{1,160}|a\s*[).].*\bd\s*[).]\s*(?i:đúng|sai))[\s\W]*$')
_CON_RE = re.compile(r'^(?:[a-eA-E]?\s*[).]|\[|[$\\+=⇒→(|•*–-]|!\[|\{\{IMG_|[a-zà-ỹđ]|\d|[a-e]\s*[).]|(?i:lưu\s+ý|chú\s+ý|nhận\s+xét|ghi\s+chú|cách|vậy|do\s+đó|suy\s+ra|hay|hoặc|mà|vì|nên'
                     r'|khi\s+đó|ta|theo|áp\s+dụng|với|trong\s+đó|phương\s+(?:pháp|án|trình)|giải|kết\s+(?:luận|quả)|đáp\s+(?:án|số)|chọn|note|mẹo|hình\s+vẽ|ở\s+đây|thay|tương\s+tự'
                     r'|phát\s+biểu|mệnh\s+đề|ý|lời\s+giải|hướng\s+dẫn|đúng|sai|kq|đs)(?![\wÀ-ỹ]))')


def con_ket_luan(dong: list) -> list:
    """Với mỗi dòng: từ dòng ấy tới câu kế, tiêu đề kế, nhãn "Lời giải" kế còn một câu kết luận nữa không. Còn thì vẫn đang ở trong lời giải
    (bài nhiều ý: "=> Đáp số: 5 N" của ý a chưa phải là hết)."""
    from core.figure_rules import QSTART_RE
    ra, co = [False] * len(dong), False
    for i in range(len(dong) - 1, -1, -1):
        s = sach(dong[i]) if dong[i] else ''
        if s and (QSTART_RE.match(s) or nhan(s) and nhan(s)[0] == 'manh' or la_phan(s) or la_tieu_de(s) or _DUNG_CHUNG_RE.match(s)):
            co = False
        elif _XONG_RE.search(s):
            co = True
        ra[i] = co
    return ra


def la_tieu_de(s: str) -> bool:
    """Tiêu đề không đánh số đứng một mình: "Trắc nghiệm đúng sai", "BÀI TẬP VỀ NHÀ", "PHẦN ĐÚNG - SAI"."""
    s = s.rstrip('\\ ').strip()
    if re.search(r'[=$≈]|!\[|\{\{IMG_', s) or len(s) > 160:
        return False
    hoa = [c for c in s if c.isalpha()]
    if len(hoa) >= 5 and sum(c.isupper() for c in hoa) >= 0.9 * len(hoa) and re.search(r'[^\W\d_]{2,}', s) and not re.fullmatch(r'\W*(?:(?:ĐÚNG|SAI|CHỌN|ĐÁP|ÁN|SỐ|KQ|[A-DĐS])\W*)+', s):
        return True
    return bool(_TIEU_RE.match(s)) and len(s) <= 90 and not s.endswith(('?', ':')) and not re.search(r':\s*[-−–]?\s*(?:\d|[A-DĐS](?![\wÀ-ỹ]))', s)


def la_phan(t: str, dam: float = 0.0) -> bool:
    """Dòng mở phần mới (hết câu đang dở): "PHẦN II", "DẠNG 3", "ĐỀ SỐ 2", "II. Bài tập" in đậm, "B. TỰ LUẬN"."""
    s = sach(t)
    hoa = [c for c in s if c.isalpha()]
    return bool(_PHAN_RE.match(s)) or bool(_MUC_HOA_RE.match(s)) or bool(_MUC_RE.match(s) and _TIEU_RE.match(re.sub(r'^[IVX]+\s*[.)]\s*', '', s))) or bool(
        _MUC_RE.match(s) and len(s) < 160 and (dam >= 0.9 or sum(c.isupper() for c in hoa) >= 0.7 * max(1, len(hoa))))


class May:
    """Đọc lần lượt từng dòng, nói dòng ấy thuộc gì: 'cau' (mở câu mới) · 'phan' (mở phần / đoạn dữ liệu chung) · 'mo' (dòng mở lời giải) ·
    'tiep' (dòng tiếp theo của lời giải) · '' (đề). tran: tệp đánh số câu bằng số trần "1.", "2."."""

    def __init__(self, tran: bool = False):
        self.cau = self.trong = False
        self.so, self.tran = None, tran
        self.loai = self.phan = ''             # phan: dòng tiêu đề phần đang đứng
        self.khuc = []                         # các dòng đề kể từ mốc gần nhất: đề của câu không đánh số
        self.da, self.xong = 0, False          # lời giải đang đọc: số chữ đã có · đã tới câu kết luận
        self.ngo = False                       # dòng vừa rồi ra khỏi lời giải chỉ vì đứng sau câu kết luận (không phải tiêu đề, dữ liệu chung)

    def la_cau(self, s: str, dam: float):
        """Số câu nếu dòng mở một câu / bài / ví dụ."""
        from core.figure_rules import QSTART_RE, _is_lesson_title
        if _CAU_BANG.match(s) or _Y_BANG.match(s):
            return None
        m = QSTART_RE.match(s)
        if m and not _is_lesson_title(s):
            n = int(re.search(r'\d+', m.group(0)).group(0))
            # Trong lời giải, dòng vắt "Câu 3 ta có…" không phải câu mới
            if not self.trong or dam >= 0.5 or n == (self.so or 0) + 1 or re.match(r'\s*(?:\([^)]{1,14}\)|\[[^\]]{1,14}\])?\s*[*_]*\s*[.:)]', s[m.end():]):
                return n
            return None
        if self.tran:
            from core.importer import match_question
            q = match_question(s)
            if q and (not self.trong or int(q.group(1)) in (1, (self.so or 0) + 1)):
                return int(q.group(1))
        return None

    def _ket(self, s: str) -> None:
        """Câu kết luận đứng sau phần giải thì lời giải coi như trọn; "Đáp án đúng là: C" đứng ĐẦU thì phần giải thích còn ở dưới."""
        m = _XONG_RE.search(s)
        self.da += len(re.findall(r'[^\W_]', s[:m.start()] if m else s))
        self.xong = bool(m) and self.da >= 6

    def buoc(self, t: str, dam: float = 0.0, con_kl: bool = False) -> str:
        """con_kl: phía dưới còn một câu kết luận của cùng lời giải (con_ket_luan)."""
        from core.figure_rules import _is_stem_intro
        s, self.ngo = sach(t), False
        if not s:
            return 'tiep' if self.trong else ''
        n = self.la_cau(s, dam)
        if n is not None:
            self.cau, self.trong, self.so, self.khuc = True, False, n, []
            return 'cau'
        if la_phan(s, dam) or _is_stem_intro(s):
            self.cau = self.trong = False
            self.khuc = [] if la_phan(s, dam) else [t]
            self.phan = s if la_phan(s, dam) else self.phan
            return 'phan'
        if self.trong:
            ro = la_tieu_de(s) or _DUNG_CHUNG_RE.match(s)
            if not ro and (not self.xong or con_kl or _CON_RE.match(s)):
                self._ket(s)
                return 'tiep'
            self.ngo = not ro
            self.cau = self.trong = False      # hết lời giải, sang phần khác của đề
            if la_tieu_de(s):
                self.phan, self.khuc = s, []
            else:
                self.khuc = [t]
            return 'phan'
        nh = nhan(t)
        # Đề không có chữ "Câu n" (ví dụ để trần) nhưng có "Lời giải:" kèm nội dung ngay dưới: vẫn là một câu có lời giải
        if nh and (self.cau or nh[0] == 'manh' and (self.so is not None or re.match(r'(?i)lời|bài|hướng\s*dẫn\s*giải', s)) and that(nh[1])
                   and sum(map(len, self.khuc)) >= 40):
            self.trong, self.loai, self.da, self.xong = True, nh[0], 0, False
            self._ket(nh[1])
            return 'mo'
        self.khuc.append(t)
        return ''


def danh_dau(items: list, may: 'May' = None, bo_dau: bool = False) -> list:
    """Các mục (chữ, hình[, meta]) của bản đọc thường → gắn meta 'giai' cho dòng lời giải để nó không dính vào đề.
    may: trạng thái đầu vào (trang PDF mở đầu giữa chừng một câu); bo_dau: bỏ các dòng đứng trước câu đầu tiên."""
    may, ra = may or May(), []
    for it in items:
        b = may.buoc(it[0] or '', (it[2] if len(it) > 2 and it[2] else {}).get('dam', 0))
        bo_dau = bo_dau and b not in ('cau', 'phan')
        if not bo_dau:
            ra.append((it[0], it[1], {**(it[2] if len(it) > 2 and it[2] else {}), 'giai': b}) if b in ('mo', 'tiep') and (may.cau or b == 'tiep') else it)
    return ra


def co_giai_chu(dong: list) -> bool:
    """Các dòng chữ của tệp có lời giải dưới câu không (L1)."""
    may, khoi = May(), []
    for d in dong:
        b = may.buoc(d)
        if b == 'cau':
            khoi.append({'loai': '', 'giai': ''})
        elif b == 'mo' and khoi:
            khoi[-1].update(loai=may.loai, giai=nhan(d)[1])
        elif b == 'tiep' and khoi:
            khoi[-1]['giai'] += '\n' + d
    return _co([{**k, 'co': bool(k['loai']) and that(k['giai'])} for k in khoi])


# ── Cả tệp: câu nào có lời giải, lời giải dồn cuối tệp bắt đầu từ đâu ──
def _co(khoi: list) -> bool:
    """L1: ít nhất một lời giải có nhãn rõ, hoặc hai câu có dòng "Đáp án: B"."""
    return sum(k['co'] and k['loai'] == 'manh' for k in khoi) >= 1 or sum(k['co'] and k['loai'] == 'dap' for k in khoi) >= 2


_DAU_CUOI = re.compile(r'^(?:[IVX\d]+\s*[.)]\s*|[A-E]\s*[.)]\s*|(?i:phần)\s+)?(?i:(?:bảng\s*)?đáp\s*án|hướng\s*dẫn\s*(?:giải|chấm|chi\s*tiết)|(?:phần\s*)?lời\s*giải|giải\s*chi\s*tiết)(?![\wÀ-ỹ]).{0,90}$')


def _la_bang(s: str) -> bool:
    """Hàng của bảng đáp án: hàng số câu, hàng a b c d, hàng chữ cái, các cặp "1.A 2.B"."""
    return bool(_CAU_BANG.match(s) or _Y_BANG.match(s) or re.match(r'^(?:(?i:đáp\s*án|đa|kết\s*quả)\s*:?\s+)?(?:(?:[A-D]|Đ|S)(?:\s+|$)){4,}$', s)) or len(_cap_trong(s)) >= 3


def bang_giua(hang: list) -> list:
    """Bảng đáp án đặt ngay sau từng đề trong tệp nhiều đề: [(dòng đầu, dòng cuối + 1)]."""
    may, ra, i = May(), [], 0
    while i < len(hang):
        s = sach(hang[i][0])
        if may.buoc(*hang[i]) in ('cau', 'tiep') or not _DAU_CUOI.match(s) or _DAP_RE.match(s) or may.so is None:
            i += 1
            continue
        het, cuoi = i + 1, None
        m2 = May()
        while het < len(hang) and m2.la_cau(sach(hang[het][0]), hang[het][1]) is None:
            # hàng "Đáp án 6,25 0,8 …" ngay dưới hàng số câu cũng là bảng
            if _la_bang(sach(hang[het][0])) or cuoi is not None and het - cuoi <= 2 and re.match(r'(?i)^(?:đáp\s*án|đa|kết\s*quả)\s', sach(hang[het][0])):
                cuoi = het
            het += 1
        if cuoi is not None:
            ra.append((i, cuoi + 1))
            i = cuoi + 1
        else:
            i += 1
    return ra


def tim_cuoi(hang: list) -> int:
    """Chỗ bắt đầu phần lời giải / bảng đáp án dồn cuối tệp: chỉ số dòng, hoặc -1. hang: [(chữ, độ đậm)].
    Phải là dòng tiêu đề, số câu sau nó đánh lại từ đầu, và các khúc sau nó không phải là đề mới (không có A. B. C. D. lạ)."""
    may, moc = May(), []                       # moc: (dòng, số câu)
    for i, (t, dam) in enumerate(hang):
        if may.buoc(t, dam) == 'cau':
            moc.append((i, may.so))
    gon = lambda s: re.sub(r'\W+', '', s).lower()  # noqa: E731
    da_gap = Counter()
    for i, (t, dam) in enumerate(hang):
        s = sach(t)
        m = _DAU_CUOI.match(s)
        nh = nhan(t)
        if not m or _DAP_RE.match(s) or (nh and that(nh[1]) and not s.isupper() and not re.search(r'(?i)đề|phần|mã', nh[1])):
            continue
        da_gap[gon(s)] += 1
        truoc = [n for j, n in moc if j < i]
        sau = [(j, n) for j, n in moc if j > i]
        hoa = [c for c in s if c.isalpha()]
        if len(truoc) < 3 or da_gap[gon(s)] > 1 or not (dam >= 0.9 or sum(c.isupper() for c in hoa) >= 0.7 * len(hoa) or 'bảng' in s.lower()):
            continue
        ke = min((j for j, _ in sau), default=len(hang))
        if sum(1 for x, _ in hang[i + 1:] if gon(sach(x)) == gon(s)) >= 2:
            continue                           # nhãn lặp lại ở nhiều câu: là nhãn lời giải của từng câu
        giua = [sach(x) for x, d in hang[i + 1:ke]]
        bang = sum(_la_bang(sach(x)) for x, _ in hang[i + 1:])
        if not bang and sum(len(x) for x in giua if not la_phan(x)) > 200:
            continue                           # chữ dài ngay dưới nhãn: lời giải của câu đứng trước
        if not sau:
            if bang:
                return i
            continue
        if sau[0][1] > truoc[-1]:
            continue
        cuoi = [j for j, _ in sau[1:]] + [len(hang)]
        kho = {gon(sach(hang[j][0]))[:60] for j, _ in moc if j < i}
        la_de = 0                              # khúc có đủ phương án mà không phải chép lại câu ở trên
        for (j, n), k in zip(sau, cuoi):
            khuc = ' \n'.join(sach(x) for x, _ in hang[j:k])
            la_de += bool(re.search(r'(?:^|\s)A\s*[.)].*?\sB\s*[.)].*?\sC\s*[.)]', khuc, re.S)) and gon(sach(hang[j][0]))[:60] not in kho
        if la_de <= 0.3 * len(sau):
            return i
    return -1


# ── PDF: bố cục lời giải theo lớp chữ ────────────────────────────────
class BoCuc:
    """khoi: các câu theo thứ tự đọc [{'so','vd','trang','de','giai','loai','co'}] · co: tệp có lời giải dưới câu · cuoi: (trang, y) chỗ bắt đầu
    phần dồn cuối tệp hoặc None · hang_cuoi: các dòng của phần ấy · trang[i]: {'cao','cot2','dau','hang':[…],'moc': y dòng mở đầu tiên}."""

    def __init__(self):
        self.khoi, self.trang, self.hang_cuoi, self.cuoi, self.co = [], [], [], None, False
        self.sau = None                                    # bố cục của riêng phần dồn cuối tệp, để cắt ảnh như phần đề

    @property
    def can(self) -> bool:
        return self.co or self.cuoi is not None


def _dat_moc(bc: BoCuc, hang: list, khoi=None) -> None:
    """Đi qua các hàng (trang, hàng chữ): trang nào mở đầu giữa chừng một câu, câu mới đầu tiên của trang ở đâu; có khoi thì gom chữ từng câu."""
    from core.figure_rules import is_example_text
    from core.importer import detect_section_type
    may, truoc, con = May(), -1, con_ket_luan([r['text'] for _, r in hang])
    for (i, r), con_kl in zip(hang, con):
        if i != truoc:
            for j in range(max(truoc + 1, hang[0][0]), i + 1):     # kể cả trang chỉ có hình
                bc.trang[j].update(noi=may.cau or may.trong, noi_giai=may.trong)
            truoc = i
        b = may.buoc(r['text'], r['dam'], con_kl)
        if b in ('cau', 'phan') and bc.trang[i]['moc'] is None:
            bc.trang[i]['moc'] = r['y0']
        if khoi is None:
            continue
        if b == 'cau' or b == 'mo' and not may.cau:
            khoi.append({'so': may.so if b == 'cau' else 0, 'vd': is_example_text(sach(r['text'])), 'trang': i,
                         'de': r['text'] if b == 'cau' else '\n'.join(may.khuc), 'giai': '', 'loai': '', 'co': False, 'phan': detect_section_type(may.phan) or '', 'ten': may.phan,
                         'la_ma': _phan_cua(may.phan)})
        if b == 'mo':
            khoi[-1].update(giai=nhan(r['text'])[1], loai=may.loai, tu=(i, r['y0']))
        elif b == 'tiep':
            khoi[-1]['giai'] += '\n' + r['text']
        elif b == '' and may.cau:
            khoi[-1]['de'] += '\n' + r['text']


def quet_pdf(duong: str) -> BoCuc:
    """Đọc lớp chữ của PDF. Tệp scan (không có chữ) → bố cục rỗng, can = False."""
    import fitz
    from core.importer import _page_text_lines
    from core.pdf_word_figures import bo_chu_chay
    bc, hang = BoCuc(), []                                 # hang: (trang, hàng)
    with fitz.open(duong) as d:
        for i, p in enumerate(d):
            tho = _page_text_lines(p, lambda b: False)
            try:
                rs = bo_chu_chay(tho, d, p.rect.height)
            except Exception:                              # noqa: BLE001
                rs = tho
            con = {id(r) for r in rs}
            # số trang đứng riêng ở mép dưới không phải chữ của lời giải
            rs = [r for r in rs if not (r['y0'] > 0.9 * p.rect.height and re.fullmatch(r'[\W_]*(?:(?i:trang)\s*)?\d{1,3}(?:\s*/\s*\d{1,3})?[\W_]*', r['text']))]
            dau = max((r['y1'] for r in tho if id(r) not in con and r['y1'] < 0.15 * p.rect.height), default=0)
            bc.trang.append({'cao': p.rect.height, 'cot2': any(r['col'] for r in rs), 'dau': dau, 'hang': rs, 'moc': None, 'noi': False, 'noi_giai': False})
            hang += [(i, r) for r in rs]
    k = tim_cuoi([(r['text'], r['dam']) for _, r in hang])
    if k >= 0:
        bc.cuoi, bc.hang_cuoi = (hang[k][0], hang[k][1]['y0']), [(r['text'], r['dam']) for _, r in hang[k:]]
        bc.sau = BoCuc()
        bc.sau.trang = [{**t, 'hang': [r for j, r in hang[k:] if j == i]} for i, t in enumerate(bc.trang)]
        _dat_moc(bc.sau, hang[k:])
        bc.sau.trang[bc.cuoi[0]].update(noi=bc.cuoi[1] > bc.trang[bc.cuoi[0]]['dau'] + 30, moc=bc.cuoi[1])
        hang = hang[:k]
    for a, b in reversed(bang_giua([(r['text'], r['dam']) for _, r in hang])):
        bc.hang_cuoi = [(r['text'], r['dam']) for _, r in hang[a:b]] + bc.hang_cuoi
        del hang[a:b]
    _dat_moc(bc, hang, bc.khoi)
    for x in bc.khoi:
        x['co'] = bool(x['loai']) and that(x['giai'])
    bc.co = _co(bc.khoi)
    if bc.co:                                              # lời giải toàn công thức dạng hình: lớp chữ chỉ còn dấu phẩy
        with fitz.open(duong) as d:
            for x in bc.khoi:
                if x['loai'] == 'manh' and not x['co']:
                    i, y = x['tu']
                    het = min([r['y0'] for r in bc.trang[i]['hang'] if r['y0'] > y + 2 and May().la_cau(sach(r['text']), r['dam']) is not None], default=bc.trang[i]['cao'])
                    x['co'] = any(y - 6 <= im['bbox'][1] < het - 2 and im['bbox'][2] - im['bbox'][0] >= 8 and im['bbox'][3] - im['bbox'][1] < 60 for im in d[i].get_image_info())
    return bc


def _cat(anh, tren: float, duoi: float):
    """Cắt dải ngang của ảnh trang; tren, duoi tính theo phần của chiều cao (0…1)."""
    from core.importer import _rgb
    a, (w, h) = _rgb(anh), anh.size
    return a.crop((0, int(max(0, tren) * h), w, max(int(max(0, tren) * h) + 1, int(min(1, duoi) * h))))


def _y_cat(tr: dict) -> float:
    """Mép cắt ngay trên dòng mở đầu tiên của trang, lùi lên 12 pt nếu không đụng dòng phía trên."""
    tren = [r['y1'] for r in tr['hang'] if r['y1'] <= tr['moc'] + 2]
    return max(max(tren, default=0) + 1, tr['moc'] - 12)


def _co_chu_truoc(tr: dict, y: float) -> bool:
    return any(r['y0'] < y - 2 for r in tr['hang'])


def luot_doc(bc: BoCuc, anh: list, i: int):
    """Ảnh cho lượt đọc trang i: trang i kể từ câu đầu tiên mở ở trang ấy + phần nối tiếp của câu cuối nằm ở các trang sau.
    → danh sách ảnh; [] = trang này không còn gì để đọc (đã nằm trong lượt của trang trước); None = không cắt được (2 cột), đọc cách cũ."""
    if i >= len(bc.trang):
        return None
    tr = bc.trang[i]
    duoi = bc.cuoi[1] / tr['cao'] if bc.cuoi and bc.cuoi[0] == i else 1.0
    if bc.cuoi and i > bc.cuoi[0] or duoi < 0.02:
        return []
    if tr['cot2']:
        return None
    tren = 0.0
    if tr['noi']:
        if tr['moc'] is None:
            return []
        if not bc.trang[i - 1]['cot2'] and _co_chu_truoc(tr, tr['moc']):
            tren = _y_cat(tr) / tr['cao']                # câu mới mở ngay đầu trang thì giữ nguyên trang
    ra = [_cat(anh[i], tren, duoi)] if tren > 0 or duoi < 1 else [anh[i]]
    for j in range(i + 1, min(len(bc.trang), len(anh))):
        t2 = bc.trang[j]
        if not t2['noi'] or t2['cot2'] or len(ra) >= MAX_MANH or bc.cuoi and bc.cuoi[0] < j:
            break
        het = _y_cat(t2) if t2['moc'] is not None else t2['cao']
        if bc.cuoi and bc.cuoi[0] == j:
            het = min(het, bc.cuoi[1])
        if _co_chu_truoc(t2, het):                       # phần nối tiếp chỉ có hình thì khỏi gửi: hình đã được cắt riêng
            ra.append(_cat(anh[j], t2['dau'] / t2['cao'], het / t2['cao']))
        if t2['moc'] is not None or bc.cuoi and bc.cuoi[0] == j:
            break
    return ra


def anh_de(bc: BoCuc, anh: list) -> list:
    """Ảnh của phần đề khi đọc cả tệp một lượt: bỏ phần lời giải, đáp án dồn cuối tệp."""
    if not bc.cuoi:
        return anh
    i, y = bc.cuoi
    return anh[:i] + ([_cat(anh[i], 0, y / bc.trang[i]['cao'])] if y > bc.trang[i]['dau'] + 30 else [])


def manh_cau(bc: BoCuc, anh: list, i: int) -> list:
    """Trang bị Google chặn: cắt theo từng câu (câu + lời giải) thay vì theo ba dải đều nhau → [(y trên, y dưới tính bằng điểm ảnh, [ảnh])]."""
    from core.importer import _rgb
    tr = bc.trang[i]
    may, moc = May(), []
    may.cau = tr['noi']
    for r in tr['hang']:
        if may.buoc(r['text'], r['dam']) in ('cau', 'phan'):
            moc.append(r['y0'] - 4)
    h = anh[i].size[1]
    duoi = bc.cuoi[1] if bc.cuoi and bc.cuoi[0] == i else tr['cao']
    bien = [b for b in moc if b < duoi]
    if not bien:
        return []
    while len(bien) > 4:                                   # nhiều câu ngắn: gộp hai câu sát nhau nhất
        k = min(range(1, len(bien)), key=lambda n: (bien[n + 1] if n + 1 < len(bien) else duoi) - bien[n - 1])
        bien.pop(k)
    if not tr['noi']:
        bien[0] = 0
    ra = []
    for a, b in zip(bien, bien[1:] + [duoi]):
        y0, y1 = int(max(0, a) / tr['cao'] * h), int(b / tr['cao'] * h)
        ra.append((y0, y1, [_rgb(anh[i]).crop((0, y0, anh[i].size[0], max(y0 + 1, y1)))]))
    them = luot_doc(bc, anh, i)
    if them and len(them) > 1:
        ra[-1][2].extend(them[1:])
    return ra


# ── Lời dặn AI (chỉ thêm khi tệp có lời giải) ─────────────────────────
DAN_GIAI = (
    "LỜI GIẢI IN SẴN (tài liệu này có lời giải):\n"
    '- Dưới câu hỏi có "Lời giải", "Hướng dẫn giải", "Giải", "Đáp án: …", "Chọn B"… → chép NGUYÊN VĂN, đủ mọi dòng\n'
    '  và mọi công thức của lời giải vào trường "solution" của chính câu đó, kể cả dòng kết luận ("=> Chọn C",\n'
    '  "=> Đáp số: 12 N"). Bỏ nhãn "Lời giải:". Mỗi dòng cách nhau bằng \\n. Công thức viết LaTeX trong $ $ như ở đề.\n'
    '- TUYỆT ĐỐI KHÔNG để chữ nào của lời giải, đáp án trong "text", "options", "sub_items", "intro".\n'
    '- Câu không in lời giải thì KHÔNG có trường "solution". KHÔNG tự giải, không sửa, không tóm tắt, không viết thêm.\n'
    "- Hình nằm trong lời giải: bỏ qua, không tả bằng chữ.\n"
    '  Ví dụ: {"number":5,"text":"…","options":["A. …","B. …","C. …","D. …"],"solution":"Ta có $P = mg$.\\n=> Chọn D"}\n\n')
DAN_MANH = ("Các ảnh là những mảnh LIÊN TIẾP từ trên xuống của cùng một phần tài liệu: câu cuối của ảnh trước nối sang ảnh sau. "
            "Đọc như MỘT trang giấy dài, câu nào cũng ghi đủ.\n\n")
DAN_TIEP = ('- Ảnh mở đầu bằng phần còn lại của lời giải một câu ở trang trước (không thấy đề câu đó) → mục ĐẦU TIÊN là\n'
            '  {"number":null,"text":"","solution":"<phần còn lại>"}. Câu cuối ảnh bị cắt giữa lời giải → vẫn ghi câu đó, chép tới hết chỗ thấy được.\n\n')
DAN_CUOI = (
    "ĐÂY LÀ PHẦN LỜI GIẢI / ĐÁP ÁN Ở CUỐI TÀI LIỆU (đề đã có ở phần khác).\n"
    '- Mỗi câu ghi một mục {"number":<số câu>,"text":"","solution":"<lời giải nguyên văn>"}: "text" để rỗng, KHÔNG chép lại đề hay phương án.\n'
    '- Giữ đúng thứ tự. Mỗi phần (PHẦN I, PHẦN II…) là một section, "type":"khac", "label" là tiêu đề phần in trên giấy.\n'
    '- Bảng đáp án (chỉ có số câu và chữ cái) thì bỏ qua. KHÔNG tự giải, không viết thêm.\n\n')


def loi_dan(goc: str, cuoi: bool = False, tiep: bool = False) -> str:
    """Lời dặn đọc đề + phần dặn về lời giải, chèn trước quy tắc LaTeX. goc không bị sửa."""
    them = DAN_CUOI if cuoi else DAN_GIAI[:-1] + DAN_TIEP if tiep else DAN_GIAI
    moc = 'QUY TẮC LATEX'
    return goc.replace(moc, them + moc, 1) if moc in goc else them + goc


# ── Sau khi AI đọc ───────────────────────────────────────────────────
def _tu(s: str) -> list:
    """Chữ (không phải công thức) của một đoạn, để so hai lần đọc."""
    s = re.sub(r'\$[^$]*\$|\\[A-Za-z]+', ' ', nfc(s or ''))
    return [w for w in re.findall(r'[^\W\d_]{2,}', s.lower())]


def noi_giai(a: str, b: str) -> str:
    """Nối lời giải vắt trang; đoạn đầu của b đã có ở cuối a (vùng đọc hai lần) thì bỏ."""
    from difflib import SequenceMatcher
    a, b = (a or '').rstrip(), (b or '').strip()
    if not a or not b:
        return a or b
    ta = re.findall(r'\S+', a)[-160:]
    mb = list(re.finditer(r'\S+', b))[:160]
    ka, kb = [re.sub(r'\W+', '', x).lower() for x in ta], [re.sub(r'\W+', '', m.group()).lower() for m in mb]
    for n in range(min(len(ka), len(kb)), 2, -1):
        if sum(map(len, kb[:n])) >= 10 and SequenceMatcher(None, ka[-n:], kb[:n], autojunk=False).ratio() >= 0.85:
            b = b[mb[n - 1].end():].strip()
            break
    return a + ('\n' + b if b else '')


def giu_giai(thang: dict, thua: dict) -> None:
    """Hai bản đọc của cùng một câu: bản được giữ lấy lời giải dài hơn trong hai bản."""
    if len(str(thua.get('solution') or '')) > len(str(thang.get('solution') or '')):
        thang['solution'] = thua['solution']


def _rong(q: dict) -> bool:
    return not str(q.get('text') or '').strip() and not q.get('options') and not q.get('sub_items') and not q.get('shared_context')


def gom_manh(ds_trang: list) -> list:
    """Mục chỉ có lời giải, không có đề: mục đầu trang → nối vào câu cuối của trang trước; còn lại → trả ra để ghép như lời giải cuối tệp.
    ds_trang: [[phần…] của từng trang], sửa tại chỗ. → [{'phan': tên phần, 'so', 'giai'}]"""
    from core.importer import _int_or_none, _same_question
    ra, truoc = [], None                                   # truoc: câu cuối đã gặp
    for secs in ds_trang:
        cau = [q for s in secs or [] if isinstance(s, dict) for q in s.get('questions') or [] if isinstance(q, dict)]
        dau = next((q for q in cau if not _rong(q)), None)
        if truoc and dau and len(truoc) > 1 and _same_question(truoc[-1], dau):
            truoc = truoc[:-1]                             # trang trước đã đọc lấn sang câu đầu của trang này
        for s in secs or []:
            if not isinstance(s, dict):
                continue
            giu = []
            for q in s.get('questions') or []:
                if not isinstance(q, dict) or not _rong(q):
                    giu.append(q)
                    continue
                g, n = str(q.get('solution') or '').strip(), _int_or_none(q.get('number'))
                if not g:
                    continue
                if truoc and q is cau[0] and (n is None or n == _int_or_none(truoc[-1].get('number'))):
                    truoc[-1]['solution'] = noi_giai(truoc[-1].get('solution'), g)
                elif n is not None:
                    ra.append({'phan': str(s.get('label') or ''), 'so': n, 'giai': g})
            s['questions'] = giu
        co = [q for q in cau if not _rong(q)]
        truoc = co or truoc
    return ra


# ── Lời giải, bảng đáp án dồn cuối tệp ────────────────────────────────
_CAP = re.compile(r'(?:(?i:câu)\s*)?(\d{1,3})\s*[.:\-–)]?\s*[*_]*([A-D])[*_]*(?![\wÀ-ỹ])')
_DS4 = re.compile(r'^(?:(?:đúng|sai|đ|s)\W*){4}$', re.I)


def _cap_trong(s: str) -> list:
    """Dòng chỉ gồm các cặp "1.A 2.B 3-C" → [(1,'A'),…]; lẫn chữ khác → []."""
    cap = _CAP.findall(s)
    return [(int(a), b) for a, b in cap] if len(re.sub(r'[\W_]+', '', _CAP.sub('', s))) <= 2 else []


def _ds(s: str) -> str:
    """'Đ S Đ S', 'a) Đúng b) Sai…' → 'ĐSĐS'; không đủ bốn → ''."""
    t = re.findall(r'(?<![\wÀ-ỹ])(đúng|sai|đ|s)(?![\wÀ-ỹ])', re.sub(r'(?i)sai\s+số', ' ', s.lower()))
    return ''.join('Đ' if x[0] == 'đ' else 'S' for x in t) if len(t) == 4 else ''


def _phan_cua(s: str) -> str:
    """Số La Mã của phần, hoặc dạng câu đọc ở tên phần: 'I' · 'II' · '' nếu không rõ."""
    s = sach(s)
    m = re.match(r'(?i:phần)\s+([IVX]+|\d+)(?![\wÀ-ỹ])', s) or re.match(r'([IVX]+)\s*[.)]', s)
    if not m:
        return ''
    return {'1': 'I', '2': 'II', '3': 'III', '4': 'IV'}.get(m.group(1), m.group(1).upper())


def doc_cuoi(hang: list) -> list:
    """Các dòng của phần dồn cuối tệp [(chữ, độ đậm)] → các dãy [{'de','phan','muc':[{'so','dap','giai'}]}].
    Dãy mới khi sang đề mới, phần mới, hoặc số câu đánh lại từ đầu."""
    day, de, phan, tieu, dang = [], 0, '', None, None
    may = May()

    def them(so, dap='', giai=''):
        d = day[-1] if day else None
        if d is None or d['de'] != de or d['phan'] != phan or d['muc'] and so <= d['muc'][-1]['so']:
            d = {'de': de, 'phan': phan, 'muc': []}
            day.append(d)
        d['muc'].append({'so': so, 'dap': dap, 'giai': giai})
        return d['muc'][-1]

    tach = [(x, dam) for t, dam in hang for x in re.split(r'(?<=[.;,])\s+(?=Câu\s+\d+\s*[:.])', t)]      # "a) Sai. Câu 2: a) Đúng…" trên một dòng
    for t, dam in tach:
        s = re.sub(r'\s*\|\s*', ' ', sach(t)).replace('**', '').strip()
        if not s or re.fullmatch(r'[-\s=+:|]+', s):
            continue
        m = re.search(r'(?<![\wÀ-ỹ])(?:ĐỀ|Đề)\s*(?:(?i:số|ôn)\s*)?(\d{1,3})(?!\d)|(?i:mã\s*đề)\s*:?\s*(\d{3,4})', s)
        if m and (la_phan(s, dam) or _DAU_CUOI.match(s) or len(s) < 40):
            de, phan, dang, tieu = int(m.group(1) or m.group(2)), '', None, None
            if not re.match(r'(?i)câu', s):
                continue
        if _CAU_BANG.match(s):
            tieu, dang = [int(x) for x in re.findall(r'\d+', s)], None
            continue
        if _Y_BANG.match(s):
            tieu, dang = 'ds', None
            continue
        y = re.sub(r'^(?i:đáp\s*án|đa|đ/a|chọn|kết\s*quả|kq|đáp\s*số)\s*:?\s+', '', s).split()
        if isinstance(tieu, list):
            if len(y) == 4 * len(tieu) and all(x in ('Đ', 'S') for x in y):
                y = [''.join(y[j:j + 4]) for j in range(0, len(y), 4)]
            if len(y) == len(tieu) and any(_MOT_Y.fullmatch(x) for x in y):
                for n, x in zip(tieu, y):
                    them(n, x if _MOT_Y.fullmatch(x) else '')
                tieu = None
                continue
        m = re.match(r'^(?:(?i:câu)\s*)?(\d{1,3})\s*[.:)]?\s+((?:(?:[a-d]\s*[).:]?\s*)?(?i:đúng|sai|đ|s)[\s,;–-]*){4})$', s)
        if m and (tieu == 'ds' or _ds(m.group(2))):
            them(int(m.group(1)), _ds(m.group(2)))
            dang = None
            continue
        cap = _cap_trong(s)
        if len(cap) >= 2:
            for n, x in cap:
                them(n, x)
            dang = None
            continue
        if la_phan(s, dam) or (len(s) < 120 and re.match(r'(?i)phần\s', s)):
            p = _phan_cua(s)
            if p and not (re.match(r'[A-E]\s*[.)]', s)):
                phan = p
            dang, tieu, may.cau, may.trong = None, None, False, False
            continue
        may.trong = dang is not None                       # trong lời giải: dòng vắt "Câu 3 ta có" không mở câu mới
        n = may.la_cau(s, dam)
        if n is not None:
            may.so = n
            than = re.sub(r'^\W*(?i:câu(?:\s*hỏi)?|bài|ví\s*dụ)\s*\d+\s*(?:\([^)]{1,14}\)|\[[^\]]{1,14}\])?\s*[*_]*\s*[.:)]?\s*', '', s)
            dang = them(n, '', than)
            continue
        if dang is not None:
            nh = nhan(t)
            if nh and nh[0] == 'manh' and not dang.get('_mo'):
                dang['giai'], dang['_mo'] = nh[1], True    # phần trước nhãn là đề chép lại
            else:
                dang['giai'] += '\n' + t.strip()
    for d in day:
        for x in d['muc']:
            x.pop('_mo', None)
            g = x['giai'].strip()
            m = re.match(r'^[*_]*\s*([A-D])\s*[*_]*\s*(?:$|[.:]\s*$)', g) or re.match(r'^[*_]*([A-D])[*_]*\s*[.:]?\s*\n', g + '\n')
            if not x['dap'] and m:
                x['dap'] = m.group(1)
            if not x['dap'] and _DS4.match(g.replace('\n', ' ')):
                x['dap'] = _ds(g)
            x['giai'] = '' if re.fullmatch(r'[\W_]*(?:[A-D]|[-−]?\d+(?:[.,]\d+)?)?[\W_]*', g) or _DS4.match(g.replace('\n', ' ')) else g
            if not x['dap'] and not x['giai'] and re.fullmatch(r'[-−]?\d+(?:[.,]\d+)?', g):
                x['dap'] = g
    return [d for d in day if any(x['dap'] or x['giai'] for x in d['muc'])]


def moc_giai(ds_trang: list) -> list:
    """Mọi mục có lời giải AI đọc ở phần cuối tệp, theo thứ tự → [{'phan','so','giai'}]. AI chép kèm cả đề thì cũng chỉ lấy lời giải."""
    from core.importer import _int_or_none
    ra = []
    for secs in ds_trang:
        for s in secs or []:
            for q in (s.get('questions') or []) if isinstance(s, dict) else []:
                n, g = _int_or_none(q.get('number')) if isinstance(q, dict) else None, str((q or {}).get('solution') or '').strip()
                if g and n is None and ra:
                    ra[-1]['giai'] = noi_giai(ra[-1]['giai'], g)
                elif g and n is not None:
                    ra.append({'phan': str(s.get('label') or ''), 'so': n, 'giai': g})
    return ra


def day_tu_le(le: list) -> list:
    """Các mục lời giải lẻ do AI đọc (đề scan, không có lớp chữ) → các dãy như doc_cuoi."""
    day = []
    for x in le:
        p = _phan_cua(x['phan'])
        d = day[-1] if day else None
        if d is None or p != d['phan'] or x['so'] <= d['muc'][-1]['so']:
            d = {'de': 0, 'phan': p, 'muc': []}
            day.append(d)
        m = re.match(r'^\W*(?:(?i:chọn|đáp\s*án)\s*:?\s*)?([A-D])\W*$', x['giai'])
        d['muc'].append({'so': x['so'], 'dap': m.group(1) if m else _ds(x['giai']) if _DS4.match(x['giai']) else '', 'giai': '' if m else x['giai']})
    return day


def thay_giai(day: list, le: list) -> list:
    """Phần cuối tệp PDF: lớp chữ cho biết câu nào ở phần nào, AI chép đúng công thức → lấy chữ của AI đặt vào đúng mục.
    Mục AI không đọc được thì giữ lớp chữ nếu còn đọc được, không thì bỏ trống. → [câu thiếu]"""
    from core.figure_rules import align_order, norm_text
    from core.importer import _fill_gaps_by_number
    muc = [x for d in day for x in d['muc'] if x['giai']]
    a, b = [(x['so'], norm_text(x['giai'])) for x in le], [(x['so'], norm_text(x['giai'])) for x in muc]
    noi = {j: i for i, j in _fill_gaps_by_number(align_order(a, b), a, b).items()} if le and muc else {}
    thieu = []
    for j, x in enumerate(muc):
        if j in noi:
            x['giai'] = le[noi[j]]['giai']
        elif not _doc_duoc(x['giai']):
            x['dap'], x['giai'] = x['dap'] or _kl(x['giai']), ''
            thieu.append(f"Câu {x['so']}")
    return thieu


def _day_cau(doc, khoi: list = ()) -> list:
    """Các dãy câu của đề: số câu tăng dần trong một phần; đánh lại từ đầu, sang phần khác tên → dãy mới. 'de': thứ tự đề trong tệp.
    khoi: các câu theo chính tệp gốc (PDF có lớp chữ, Word) — tin hơn các phần AI chia, vì AI đọc từng trang hay tách vụn một phần.
    → [{'de', 'phan', 'cau': [(số, câu hoặc None)]}]"""
    if khoi:
        noi = _ghep(doc, khoi)
        ds = [(k['so'], k['la_ma'], noi.get(j)) for j, k in enumerate(khoi) if not k['vd'] and k['so']]
    else:
        ds = [(q.number, _phan_cua(s.label or ''), q) for s in doc.sections if not s.is_theory for q in s.questions if q.kind != 'vi_du']
    ra, de = [], 1
    for so, p, q in ds:
        d = ra[-1] if ra else None
        if d is None or so <= d['cau'][-1][0] or p and d['phan'] and p != d['phan']:
            de += bool(d is not None and p and any(x['phan'] == p and x['de'] == de for x in ra))
            ra.append({'de': de, 'phan': p or (d['phan'] if d and so > d['cau'][-1][0] else ''), 'cau': [(so, q)]})
        else:
            d['cau'].append((so, q))
    return ra


def _hop(x: dict, q) -> bool:
    """Đáp án trong bảng có hợp dạng câu không."""
    if not x['dap'] or q is None:
        return True
    if re.fullmatch('[A-D]', x['dap']):
        return len(q.options) >= 2 or not q.sub_items and not q.options
    if re.fullmatch('[ĐS]{4}', x['dap']):
        return len(q.sub_items) >= 2
    return len(q.options) < 2 and len(q.sub_items) < 3


def ghep_cuoi(doc, day: list, khoi: list = ()) -> tuple:
    """L4: ghép các dãy lời giải / đáp án cuối tệp vào câu. → (số câu ghép được, [chỗ không chắc])."""
    dc, n, hong = _day_cau(doc, khoi), 0, []
    nhieu_de = len({d['de'] for d in dc}) > 1

    def hop_day(d, c) -> bool:
        if d['phan'] and c['phan'] and d['phan'] != c['phan'] or nhieu_de and d['de'] and 0 < d['de'] < 100 and d['de'] != c['de']:
            return False
        so = dict(c['cau'])
        trung = [x for x in d['muc'] if x['so'] in so and _hop(x, so[x['so']])]
        # theo bố cục tệp gốc thì phần và số câu đã chắc, chỉ cần đa số câu hợp dạng (AI có thể đọc hỏng một câu)
        return len(trung) >= (0.7 if khoi else 0.9) * len(d['muc'])

    if nhieu_de and not khoi and len(dc) != len(day):      # nhiều đề trong một tệp mà không có bố cục gốc để dò: lệch một phần là sai cả đề sau
        return 0, [f"Câu {x['so']}" for d in day for x in d['muc']]
    ung = [[k for k, c in enumerate(dc) if hop_day(d, c)] for d in day]
    for i, d in enumerate(day):
        k = ung[i]
        if len(k) > 1:                                     # nhiều chỗ hợp: số dãy cùng kiểu bằng số chỗ thì ghép theo thứ tự
            bang = [j for j in range(len(day)) if ung[j] == k and bool(day[j]['muc'][0]['giai']) == bool(d['muc'][0]['giai'])]
            k = [k[bang.index(i)]] if len(bang) == len(k) else []
        if not k:
            hong += [(f"phần {d['phan']} " if d['phan'] else '') + f"Câu {x['so']}" for x in d['muc']]
            continue
        so = dict(dc[k[0]]['cau'])
        for x in d['muc']:
            q = so.get(x['so'])
            if q is None or not _hop(x, q):
                hong.append(f"Câu {x['so']}")
                continue
            if x['giai'] and not (q.ai_solution or '').strip():
                q.ai_solution = x['giai']
            if x['dap']:
                q._dap_san = x['dap']
            n += 1
    return n, hong


# ── Word: cắt lời giải khỏi Markdown trước khi đưa AI ──────────────────
_MATH = re.compile(r'(?<!\\)\$\$?(?:\\.|[^$\\])+?(?<!\\)\$\$?')
_ANH_MD = re.compile(r'!\[[^\]\n]*\]\(([^)\n]+?)(?:\s+"[^"]*")?\)(?:\{[^}\n]*\})?')
_ANH_DAU = re.compile(r'^[\s>*_~]*(?:' + _ANH_MD.pattern + r'\s*)+')
_DANH_DAU = re.compile(r'\[\s*\*{0,2}\s*([A-Da-d])\s*[.)]?\s*\*{0,2}\s*\]\{\.underline\}|(?:^|(?<=\s)|(?<=\*\*))\\\*\s*([A-Da-d])\s*\\?[.)]')


def go_md(s: str) -> str:
    """Chữ Markdown của Pandoc → chữ thường: gỡ dấu thoát, in đậm, trích dẫn; công thức $…$ thật giữ nguyên."""
    def tran(x):
        x = re.sub(r'\[((?:[^\[\]\n]|\[[^\[\]\n]*\])*)\]\{[^{}\n]*\}', r'\1', x)
        x = re.sub(r'(?<!\\)\*{1,3}|(?<![\\\w])_(?=\w)|(?<=\w)(?<!\\)_(?![\w{])', '', x)
        x = re.sub(r'(?<!-)--(?!-)', '–', x)
        return re.sub(r'\\([!-/:-@\[-`{-~])', r'\1', x)
    dong = [re.sub(r'^(?:\s*>)+\s?', '', d).rstrip() for d in (s or '').replace('\r', '').split('\n')]
    s, ra, i = '\n'.join(d for d in dong if d.strip() and not re.fullmatch(r'\s*[-+=\s|:]{4,}\s*', d)), [], 0
    for m in _MATH.finditer(s):
        ra += [tran(s[i:m.start()]), m.group()]
        i = m.end()
    return re.sub(r'[ \t]{2,}', ' ', ''.join(ra + [tran(s[i:])])).strip()


def tach_md(md: str) -> tuple:
    """Markdown của tệp Word → (phần đề để AI đọc, khoi, hang_cuoi). Không có lời giải → (md nguyên vẹn, [], []).
    khoi: [{'so','de','giai','dau'}] theo thứ tự câu; 'dau': chữ cái được gạch chân hoặc có dấu * đứng trước nhãn."""
    from core.figure_rules import is_example_text
    dong = md.replace('\r', '').split('\n')
    dam = [float(bool(re.match(r'^[\s>]*\*\*.+\*\*\s*$', d))) for d in dong]
    chu = [go_md(d) if d.strip() else '' for d in dong]
    may = May(tran=sum(bool(re.match(r'^(?:Câu|Bài|Ví dụ)\s*\d+', sach(c))) for c in chu) < 3)
    k = tim_cuoi([(c, d) for c, d in zip(chu, dam)])
    co_chu = [i for i, c in enumerate(chu) if c and (k < 0 or i < k)]
    giua = [(co_chu[a], co_chu[b - 1] + 1) for a, b in bang_giua([(chu[i], dam[i]) for i in co_chu])]
    giu, khoi, trong_bang = [], [], {i for a, b in giua for i in range(a, b)}
    con = con_ket_luan(chu)
    for i, (d, c) in enumerate(zip(dong, chu)):
        if 0 <= k <= i:
            break
        if i in trong_bang:
            continue
        # Hình đứng đầu dòng, liền trước "Câu 13." hay "Lời giải:": xét nhãn ở phần chữ sau hình
        hinh_dau = _ANH_DAU.match(c)
        chu_sau = c[hinh_dau.end():].strip() if hinh_dau else c
        if not c:
            b = 'tiep' if may.trong else ''
        else:
            b = may.buoc(chu_sau or c, dam[i], con[i])
            if may.ngo and khoi:
                khoi[-1]['ngo'] = True
        if b == 'cau':
            khoi.append({'so': may.so, 'de': c, 'giai': '', 'loai': '', 'dau': [], 'la_ma': _phan_cua(may.phan), 'vd': is_example_text(sach(c))})
        elif b == 'mo':
            if not may.cau:
                khoi.append({'so': 0, 'de': '\n'.join(may.khuc), 'giai': '', 'loai': '', 'dau': [], 'la_ma': '', 'vd': False})
            khoi[-1].update(loai=may.loai, giai=nhan(chu_sau or c)[1])
            if hinh_dau and chu_sau:
                giu.append(c[:hinh_dau.end()])             # hình nằm trước chữ "Lời giải" là hình của đề
        elif b == 'tiep':
            khoi[-1]['giai'] += '\n' + c
        elif may.cau and khoi:
            khoi[-1]['de'] += '\n' + c
        if b not in ('mo', 'tiep'):
            giu.append(d)
            if khoi and may.cau:
                khoi[-1]['dau'] += [a or b2 for a, b2 in _DANH_DAU.findall(d)]
    for x in khoi:
        x['giai'] = re.sub(r'\n{2,}', '\n', x['giai']).strip()
        x['co'] = bool(x['loai']) and that(x['giai'])
    hang_cuoi = [(chu[i], dam[i]) for a, b in giua + ([(k, len(chu))] if k >= 0 else []) for i in range(a, b)]
    if not _co(khoi):
        for x in khoi:
            x['co'] = False                                # nhãn để trống: không có gì để lấy, đề giữ nguyên
        if not hang_cuoi:
            return md, khoi if any(x['dau'] for x in khoi) else [], []
        return '\n'.join(d for i, d in enumerate(dong[:k] if k >= 0 else dong) if i not in trong_bang), khoi, hang_cuoi
    return '\n'.join(giu), khoi, hang_cuoi


def _ghep(doc, khoi: list) -> dict:
    """{chỉ số khối: câu} theo thứ tự + độ giống chữ (cùng cách ghép hình G5)."""
    from core.figure_rules import align_order, norm_text
    from core.importer import _fill_gaps_by_number
    cau = [q for s in doc.sections for q in s.questions]
    if not cau or not khoi:
        return {}
    a = [(q.number, norm_text(q.text or ' '.join(q.options))) for q in cau]
    b = [(k['so'], norm_text(k['de'])) for k in khoi]
    return {j: cau[i] for i, j in _fill_gaps_by_number(align_order(a, b), a, b).items()}


def gan_word(doc, khoi: list, ten_hinh: dict) -> list:
    """Gắn lời giải cắt từ tệp Word vào câu. ten_hinh: tên ảnh trong Word → tên ảnh đã lưu. → [câu có lời giải mà không ghép được].
    Lời giải có công thức MathType (ảnh nằm lẫn trong dòng chữ) thì chữ còn lại vô nghĩa: để trống, ghi vào doc._giai['anh']."""
    from core.document_model import Image
    noi, sot, anh = _ghep(doc, khoi), [], []
    for j, k in enumerate(khoi):
        q = noi.get(j)
        if q is None:
            if k.get('co'):
                sot.append(f"Câu {k['so']}")
            continue
        if k.get('co') and any(len(_ANH_MD.findall(d)) > 1 or _ANH_MD.search(d) and len(_tu(_ANH_MD.sub(' ', d))) >= 2 for d in k['giai'].split('\n')):
            anh.append(f"Câu {k['so']}")
            kl = _kl(_ANH_MD.sub(' ', k['giai']))
            if kl:
                q._dap_san = kl
        elif k.get('co'):
            def hinh(m, q=q):
                goc = os.path.basename(m.group(1).replace('\\', '/'))
                luu = ten_hinh.get(goc) or ten_hinh.get(os.path.splitext(goc)[0])
                if luu:
                    q.solution_images.append(Image(filename=luu))
                return ' '
            q.ai_solution = re.sub(r'[ \t]{2,}', ' ', _ANH_MD.sub(hinh, k['giai'])).strip()
        q._dau = k.get('dau') or []
    doc._giai = {**(getattr(doc, '_giai', None) or {}), 'anh': anh, 'khoi': khoi, 'ngo': [f"Câu {k['so']}" for k in khoi if k.get('ngo') and k.get('co')]}
    return sot


# ── Chốt: đối chiếu, dọn đề, điền đáp án ───────────────────────────────
def chuyen_hinh(doc) -> None:
    """Hình cắt từ vùng lời giải (đuôi _giai.png) → solution_images của câu; không để ở đề hay ở phần."""
    truoc = None
    for s in doc.sections:
        ra = [im for im in s.images or [] if im.filename.endswith(HINH_GIAI)]
        if ra:
            s.images = [im for im in s.images if im not in ra]
            if truoc is not None:
                truoc.solution_images = list(truoc.solution_images or []) + ra
        for q in s.questions:
            for ds in [q.images, q.shared_images, *(q.option_images or [])]:
                for im in [im for im in ds if im.filename.endswith(HINH_GIAI)]:
                    ds.remove(im)
                    q.solution_images.append(im)
            if re.search(r'(?:^|\n)[ \t]*\|[^\n]*\|[ \t]*\n[ \t]*\|', q.ai_solution or ''):       # bảng đã chép thành chữ
                q.solution_images = [im for im in q.solution_images if not re.search(r'_tbl\d+_giai\.png$', im.filename)]
            truoc = q


_RO_RE = re.compile(r'(?:^|\n|(?<=[.?!:])\s+)[*_\s]*(?i:lời\s*giải(?:\s*chi\s*tiết)?|hướng\s*dẫn\s*giải|giải\s*chi\s*tiết)\s*[*_]*\s*:')


_TIEU_DAP = re.compile(r'(?i)^\W*(?:bảng\s+)?đáp\s+án(?![\wÀ-ỹ])|^\W*(?:hướng\s+dẫn\s+giải|lời\s+giải)(?:\s+chi\s+tiết)?\W*$')


def _go_ro(q) -> bool:
    """Nhãn "Lời giải:" kẹt trong đề / phương án cuối / ý cuối → cắt từ đó, chuyển sang lời giải."""
    def cat(s):
        m = _RO_RE.search(s or '')
        return (s, '') if not m else (s[:m.start()].rstrip(), s[m.end():].strip())
    lay = []
    q.text, g = cat(q.text)
    lay.append(g)
    for ds in (q.options, q.sub_items):
        for i, x in enumerate(ds):
            ds[i], g = cat(x)
            lay.append(g)
    lay = [g for g in lay if g and that(g)]
    if lay and not (q.ai_solution or '').strip():
        q.ai_solution = '\n'.join(lay)
    return bool(lay)


def xuong_dong(giai: str) -> str:
    """AI hay dồn các dòng của lời giải làm một, hoặc giữ chỗ ngắt dòng vì hết bề rộng giấy. Chỉ đổi chỗ xuống dòng, không đổi chữ."""
    dong = []
    # nhãn nội bộ của app còn sót trong tệp xuất trước đây
    giai = re.sub(r'(?m)^\s*\[DỮ LIỆU CHUNG[^\]\n]*\]\s*\n?', '', re.sub(r'(?m)^\s*\[CÂU \d+ ([a-d])\]\s*$', r'\1)', giai or ''))
    dau = giai.lstrip().split('\n', 1)
    if dau[0] and (nhan(dau[0]) or ('',))[0] == 'manh':      # AI chép cả nhãn "Lời giải:"
        giai = '\n'.join([x for x in (nhan(dau[0])[1],) if x] + dau[1:])
    for d in giai.split('\n'):
        truoc, co, _ = d.partition('$')
        if d.count('$') % 2 and co and re.search(r'\\[a-zA-Z]{2,}|[\w)]\s*=', truoc) and not re.search(r'[à-ỹđ]{1}[a-zà-ỹđ]*\s', re.sub(r'\\[a-z]+\{[^{}]*\}', '', truoc.lower())):
            d = re.sub(r'^(\s*(?:[-+•]\s+|[a-d][).]\s+|=>\s*)?)', r'\1$', d, count=1)
        dong.append(d)
    s = re.sub(r'(=>|⇒)[ \t]*\n[ \t]*', r'\1 ', '\n'.join(dong))
    s = re.sub(r'(\$[^$\n]*=[^$\n]*\$)[ \t]+(?=\$[^$\n]*=[^$\n]*\$)', r'\1\n', s)
    return re.sub(r'((?:=>|⇒)\s*(?:Đúng|Sai)[.;,]?)[ \t]+(?=[b-d]\s*[).]\s)', r'\1\n', s)


def don_de(doc) -> None:
    """Chạy ngay sau khi đọc xong, chỉ cho tệp có lời giải: hình và chữ của lời giải ra khỏi đề (L2)."""
    chuyen_hinh(doc)
    # "BẢNG ĐÁP ÁN – ĐỀ SỐ 1" AI ghi thành một phần riêng: đáp án đã lấy từ tệp, phần này không phải đề
    doc.sections[:] = [s for s in doc.sections if s.questions or not _TIEU_DAP.match(sach(s.label or (s.intro or '').split('\n')[0]))]
    for s in doc.sections:
        for q in s.questions:
            _go_ro(q)
            q.ai_solution = xuong_dong(q.ai_solution)


def _kl(giai: str):
    """Chữ cái lời giải kết luận."""
    from core.azota_export import ai_mcq
    return ai_mcq(giai)


def _doc_duoc(s: str) -> bool:
    """Lời giải ở lớp chữ PDF còn đọc được (công thức là hình thì mất, chữ cụt câu): nhiều chữ, không có chỗ trống giữa hai dấu phẩy."""
    return len(_tu(s)) >= 8 and not re.search(r'[\ue000-\uf8ff]|[,;:]\s*[,;.]|\blà\s*[.,;(]|=\s*(?:[,;.]|$)', s)


def _lan(k: dict, de: str) -> bool:
    """Có cả một dòng lời giải (từ 6 từ) nằm trong đề AI chép mà đề in trên giấy không có. Lời giải hay nhắc lại vài từ của đề nên không xét mẩu ngắn hơn."""
    de, goc = ' '.join(_tu(de)), ' '.join(_tu(k['de']))
    dong = [' '.join(_tu(d)) for d in k['giai'].split('\n')]
    return any(d.count(' ') >= 5 and d in de and d not in goc for d in dong)


def _dang_phan(doc, khoi: dict) -> None:
    """Thấy lời giải dài, AI hay gọi câu trả lời ngắn là tự luận (trang sau không còn tiêu đề phần). Hai dạng này không phân biệt được bằng chữ
    của đề, nên theo tiêu đề in trên giấy; rồi nối lại các mảnh của cùng một phần. khoi: {id câu: câu ấy theo lớp chữ PDF}"""
    hai, ra = ('tra_loi_ngan', 'tu_luan'), []
    for s in doc.sections:
        co = [khoi[id(q)] for q in s.questions if id(q) in khoi]
        in_giay = {k['phan'] for k in co if k['phan']}
        if len(in_giay) == 1 and s.type in hai and in_giay <= set(hai) and not any(q.kind for q in s.questions):
            s.type = in_giay.pop()
            t = ra[-1] if ra else None
            cu = khoi.get(id(t.questions[-1])) if t is not None and t.questions else None
            if cu and t.type == s.type and cu['ten'] == co[0]['ten'] and not (s.intro or '').strip() and not s.images \
                    and (s.questions[0].number or 0) == (t.questions[-1].number or 0) + 1:
                t.questions += s.questions
                continue
        ra.append(s)
    doc.sections[:] = ra


def _tach_ngan(doc) -> None:
    """Tệp không có tiêu đề "trả lời ngắn": AI để luôn câu ấy vào phần trắc nghiệm hay Đúng – Sai đứng trước. Câu không phương án, không ý mà lời giải
    chốt bằng một con số là câu trả lời ngắn → tách ra, nối vào phần trả lời ngắn ngay sau nếu số câu liền nhau."""
    from core.azota_export import dap_so_ngan
    from core.document_model import Section
    ra = []
    for s in doc.sections:
        la = [s.type in ('trac_nghiem_lua_chon', 'dung_sai') and not q.options and not q.sub_items and not q.kind and bool((q.text or '').strip())
              and bool(dap_so_ngan(q.ai_solution or '', q.text)[0]) for q in s.questions]
        if not any(la):
            t = ra[-1] if ra else None
            if t is not None and getattr(t, '_tach', False) and s.type == 'tra_loi_ngan' and s.questions and not (s.intro or '').strip() and not s.images \
                    and s.questions[0].number == t.questions[-1].number + 1:
                s.questions[:0] = t.questions
                ra[-1] = s
            else:
                ra.append(s)
            continue
        nhom = []
        for q, x in zip(s.questions, la):
            if nhom and nhom[-1][0] == x:
                nhom[-1][1].append(q)
            else:
                nhom.append((x, [q]))
        loai, dau = s.type, s
        for x, qs in nhom:
            if dau is not None:
                dau.questions, dau.type, moi, dau = qs, 'tra_loi_ngan' if x else loai, dau, None
            else:
                moi = Section(type='tra_loi_ngan' if x else loai, questions=qs)
            moi._tach = x
            ra.append(moi)
    doc.sections[:] = ra


def doi_chieu(doc, bc: BoCuc) -> dict:
    """PDF có lớp chữ: so lời giải AI chép với lớp chữ. Câu không in lời giải mà AI có → AI tự giải → bỏ. Câu có in mà AI không chép → lấy lớp chữ
    nếu còn đọc được. → {'thieu': câu thiếu lời giải, 'lop_chu': lấy từ lớp chữ, 'ngan': có thể thiếu đoạn, 'ro': đề còn lẫn chữ lời giải, 'bo': AI tự thêm}"""
    kq = {'thieu': [], 'lop_chu': [], 'ngan': [], 'ro': [], 'bo': []}
    noi = _ghep(doc, bc.khoi)
    cum = lambda s: {tuple(w[i:i + 4]) for w in [_tu(s)] for i in range(len(w) - 3)}  # noqa: E731
    for j, k in enumerate(bc.khoi):
        q = noi.get(j)
        ten = f"{'Ví dụ' if k['vd'] else 'Câu'} {k['so']}"
        if q is None:
            if k['co']:
                kq['thieu'].append(ten)
            continue
        s, tu = (q.ai_solution or '').strip(), _tu(k['giai'])
        if not k['co']:
            if s and len(_tu(s)) >= 4 and len(cum(s) & cum(k['de'])) < 0.3 * max(1, len(cum(s))):
                q.ai_solution = ''
                kq['bo'].append(ten)
            continue
        if not s:
            if _doc_duoc(k['giai']):
                q.ai_solution = k['giai'].replace('\xa0', ' ').strip()
                kq['lop_chu'].append(ten)
            else:
                kq['thieu'].append(ten)
        elif len(tu) >= 8:
            co = Counter(_tu(s))
            if sum((Counter(tu) & co).values()) < 0.6 * len(tu):
                kq['ngan'].append(ten)
        kl, cu = _kl(k['giai']), _kl(q.ai_solution)
        if kl and not cu and len(q.options) >= 2:
            q.ai_solution = (q.ai_solution.rstrip() + f'\n=> Chọn {kl}').strip()
        elif kl and cu and kl != cu:
            q._dap_san = kl                                # lớp chữ in rõ chữ cái: tin lớp chữ
        if _lan(k, '\n'.join([q.text, *q.options, *q.sub_items])):
            kq['ro'].append(ten)
    return kq


_Y_RE = re.compile(r'(?<![\wÀ-ỹ$\\{(])([a-d])\s*[).](?=\s)')
_KL_RE = re.compile(r'(?:=>|⇒|→|\\(?:Long)?[Rr]ightarrow|ĐS\s*:|[Kk]ết luận\s*:)[\s$*:]*(?:[Pp]hát biểu\s*)?((?i:đúng|sai))(?!\s*số)(?![\wÀ-ỹ])')


def tf_tung_y(giai: str) -> str:
    """'a) … => Sai. b) … => Đúng …' → 'SĐ..'. Mỗi ý phải kết luận rõ và chỉ một kiểu, không thì '?'. Ý nào không thấy thì '?'."""
    moc = list(_Y_RE.finditer(giai or ''))
    dung = []
    for m in moc:                                          # chỉ nhận a, b, c, d lần lượt: "a)" nhắc lại giữa câu không mở ý mới
        if len(dung) < 4 and m.group(1) == 'abcd'[len(dung)]:
            dung.append(m)
    ra = ['?'] * 4
    for i, m in enumerate(dung):
        doan = giai[m.end():dung[i + 1].start() if i + 1 < len(dung) else len(giai)].strip()
        co = {x.group(1)[0].upper() for x in _KL_RE.finditer(doan)}
        dau = re.match(r'[\s*:–-]*((?i:đúng|sai))(?!\s*số)(?![\wÀ-ỹ])', doan)
        co |= {dau.group(1)[0].upper()} if dau else set()
        if co:
            ra[i] = co.pop() if len(co) == 1 else '!'       # một ý mà chỗ nói Đúng, chỗ nói Sai
    return ''.join(ra)


def _tf(giai: str) -> str:
    """Hai cách đọc bù nhau; một ý mà hai cách nói khác nhau thì '?'."""
    from core.azota_export import ai_tf, tf_str
    a, b = tf_str(ai_tf(giai)), tf_tung_y(giai)
    return ''.join(x if y in ('?', x) else y if x == '?' and y != '!' else '?' for x, y in zip(a, b))


def dien_dap_an(doc) -> dict:
    """L5: điền Question.correct_answer từ lời giải có sẵn, bảng đáp án, dấu gạch chân của Word. Hai nguồn nói khác nhau → để trống và báo.
    → {'giai': số câu có lời giải, 'dap': số câu có đáp án, 'lech': [câu]}"""
    from core.azota_export import ai_mcq, dap_so_ngan, kind_for_level, _section_kind
    from core.shared_stem import context_for
    kq = {'giai': 0, 'dap': 0, 'lech': []}
    for s in doc.sections:
        loai_phan = _section_kind(s)
        for q in s.questions:
            giai, bang, dau = q.ai_solution or '', getattr(q, '_dap_san', ''), getattr(q, '_dau', None) or []
            kq['giai'] += bool(giai.strip())
            loai = 'mcq' if len(q.options) >= 2 else 'tf' if len(q.sub_items) == 4 and 'tf' in (loai_phan, kind_for_level(s, q)) else loai_phan
            if loai_phan != 'tf' and loai == 'tf' and '?' in _tf(giai):
                loai = loai_phan                           # bốn ý a–d của bài tự luận, không phải câu đúng sai
            ung = []
            if loai == 'mcq':
                dau = {x.upper() for x in dau if x.isupper()}
                ung = [ai_mcq(giai), bang if re.fullmatch('[A-D]', bang) else '', dau.pop() if len(dau) == 1 else '']
            elif loai == 'tf':
                v = _tf(giai)
                if '?' in v:
                    m = re.match(r'\W*((?:[ĐS]\W{0,3}){4})(?![\wÀ-ỹ])', giai)       # "Hướng dẫn: S-S-S-Đ"
                    v = re.sub(r'[^ĐS]', '', m.group(1)) if m else v
                dau = {x for x in dau if x.islower()}
                ung = ['' if v == '????' else v, bang if re.fullmatch('[ĐS]{4}', bang) else '',
                       ''.join('Đ' if c in dau else 'S' for c in 'abcd') if dau else '']
            elif loai == 'short':
                ung = [dap_so_ngan(giai, '\n'.join(x for x in (s.label, s.intro, context_for(s, q)[0], q.text) if x))[0], bang]
            co = [x for x in ung if x and '?' not in x]
            if not co:
                continue
            if len({x.replace('.', ',') for x in co}) > 1:
                kq['lech'].append(f'Câu {q.number} ({" ≠ ".join(dict.fromkeys(co))})')
                continue
            q.correct_answer = co[0]
            kq['dap'] += 1
    return kq


def ke(ds: list, toi_da: int = 12) -> str:
    return ', '.join(ds[:toi_da]) + (f' và {len(ds) - toi_da} câu nữa' if len(ds) > toi_da else '')


def loi_bao(kq: dict, lech: list, sot: list = ()) -> str:
    """Câu báo cho Thầy, chỉ nói chỗ cần soát."""
    cau = []
    if kq.get('ro'):
        cau.append(f"{ke(kq['ro'])}: đề có thể còn lẫn chữ của lời giải")
    if kq.get('thieu'):
        cau.append(f"{ke(kq['thieu'])}: tệp có lời giải mà app chưa lấy được, đang để trống")
    if kq.get('lop_chu'):
        cau.append(f"{ke(kq['lop_chu'])}: lời giải lấy từ lớp chữ PDF, công thức có thể vỡ")
    if kq.get('ngan'):
        cau.append(f"{ke(kq['ngan'])}: lời giải có thể thiếu một đoạn")
    if sot:
        cau.append(f"{ke(list(sot))} ở phần lời giải cuối tệp: app không chắc thuộc câu nào nên để trống")
    if lech:
        cau.append(f"{ke(lech)}: lời giải và đáp án in sẵn không khớp nhau, đáp án đang để trống")
    return 'Lời giải có sẵn, THẦY XEM LẠI: ' + '; '.join(cau) + '.' if cau else ''


def _an_toan(ham):
    """Lỗi ở phần lời giải không được làm hỏng cả lượt nhập đề."""
    @functools.wraps(ham)
    def goi(doc):
        try:
            return ham(doc)
        except Exception as e:  # noqa: BLE001
            print(f'[lời giải có sẵn] {ham.__name__}: {e!r}', flush=True)
            return {'giai': 0, 'dap': 0, 'bao': 'Chưa lấy trọn được lời giải, đáp án có sẵn trong tệp, THẦY XEM LẠI từng câu.'}
    return goi


@_an_toan
def sau_doc(doc) -> None:
    """Gọi ngay khi có tài liệu, trước mọi bước chỉnh cấu trúc. Tệp không có lời giải: không đụng gì."""
    g = getattr(doc, '_giai', None)
    if not g:
        return
    don_de(doc)
    if g.get('bc') is not None:
        _dang_phan(doc, {id(q): g['bc'].khoi[j] for j, q in _ghep(doc, g['bc'].khoi).items()})
    g['kq'] = doi_chieu(doc, g['bc']) if g.get('bc') is not None and g['bc'].co else {}


@_an_toan
def chot(doc) -> dict:
    """Gọi sau khi cấu trúc phần đã xong: ghép lời giải cuối tệp, điền đáp án. → {'giai', 'dap', 'bao'}; {} nếu tệp không có lời giải."""
    g = getattr(doc, '_giai', None)
    if not g:
        return {}
    sot = list(g.get('sot') or [])
    if g.get('day'):
        sot += ghep_cuoi(doc, g['day'], g.get('khoi') or getattr(g.get('bc'), 'khoi', None) or [])[1]
    _tach_ngan(doc)
    dem = dien_dap_an(doc)
    kq = dict(g.get('kq') or {})
    kq['thieu'] = list(dict.fromkeys((kq.get('thieu') or []) + (g.get('thieu') or [])))
    bao = loi_bao(kq, dem['lech'], sot)
    if g.get('ngo'):
        bao += f" {ke(g['ngo'])}: sau lời giải có đoạn chữ không đánh số, app coi là phần đề, THẦY XEM LẠI câu ấy và câu kế."
    if g.get('anh'):
        bao += (f" {ke(g['anh'])}: lời giải có công thức MathType nên app chưa đọc được từ Word, đang để trống. "
                'Muốn lấy thì nhập lại tệp Word này và chọn trang (ví dụ 1-30), app sẽ đọc qua bản PDF.')
    return {'giai': dem['giai'], 'dap': dem['dap'], 'bao': bao.strip()}
