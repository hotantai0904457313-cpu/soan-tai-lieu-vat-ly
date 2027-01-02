"""Phân biệt VÍ DỤ (bài mẫu / minh hoạ — thầy giải mẫu trên lớp) với CÂU HỎI / BÀI TẬP.

Tài liệu dạy học hay có dạng:
    VÍ DỤ 1: …   VÍ DỤ 2: …          ← ví dụ, đánh số riêng
    PHẦN A: CƠ BẢN
    Câu 1. …     Câu 2. …            ← bài tập, đánh số lại từ 1

Trước đây mọi mục đều thành "Câu n." khi xuất Word, và vì Ví dụ 1–6 trùng số với
Câu 1–6 nên bước gộp các trang khử trùng NHẦM (mất Ví dụ 5, 6). Quy tắc:

K1  Mục mở đầu bằng nhãn "VÍ DỤ n" / "Ví dụ n:" / "VD n" / "Bài mẫu n" / "Minh hoạ n"
    (phải có SỐ hoặc dấu ':' ngay sau nhãn) → kind='vi_du', number = n, bỏ nhãn khỏi đề.
K2  Mục trong phần có tiêu đề là nhãn ví dụ ("VÍ DỤ", "CÁC VÍ DỤ MINH HOẠ", "II. BÀI
    MẪU"…) mà không mở đầu bằng "Câu/Bài n" → kind='vi_du'.
K3  AI đã ghi "kind":"vi_du" → giữ, chỉ bỏ nhãn còn sót trong đề.
K4  Ví dụ và câu hỏi KHÔNG BAO GIỜ trùng nhau khi khử trùng (khoá = kind + số).
K5  Ví dụ liền nhau đứng chung 1 phần; phần lẫn ví dụ + câu hỏi được tách đúng thứ tự;
    phần chỉ có tiêu đề ví dụ mà rỗng đứng ngay sau dãy ví dụ → bỏ (AI tự thêm nhãn
    cho trang sau, từng làm tiêu đề "VÍ DỤ" in SAU các ví dụ).

Chỉ đổi nhãn in ra ("Ví dụ n." thay "Câu n."), không đổi cách giải / xuất Azota.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Optional, Tuple

VI_DU = 'vi_du'

_LABEL = (r'(?:v[íi]\s*d[ụu]|vd|b[àa]i\s*(?:t[ậa]p\s*)?m[ẫa]u'
          r'|(?:c[âa]u\s*)?minh\s*h[ọo]a|(?:c[âa]u\s*)?minh\s*ho[ạa]|b[àa]i\s*t[ậa]p\s*v[íi]\s*d[ụu]|v[íi]\s*d[ụu]\s*minh\s*h(?:[ọo]a|o[ạa]))')

# K1: nhãn + (số [dấu phân cách]) | nhãn + ':' ; ** / _ của Markdown chịu được
_HEAD_RE = re.compile(
    r'^\s*[*_]*\s*' + _LABEL +
    r'(?:\s*[*_]*\s*(\d{1,3})\s*[*_]*\s*[:.)\-–]?|\s*[*_]*\s*:)\s*[*_]*\s*',
    re.IGNORECASE)

# Tiêu đề PHẦN là nhãn ví dụ: "VÍ DỤ", "CÁC VÍ DỤ", "II. VÍ DỤ MINH HOẠ", "B. BÀI MẪU"
_SECTION_RE = re.compile(
    r'^\s*[*_#]*\s*(?:(?:[IVX]+|\d+|[A-D])\s*[.):\-]\s*)?(?:c[áa]c\s+)?' + _LABEL +
    r'(?:\s+(?:minh\s*h\S*|m[ẫa]u|tham\s*kh\S*|đi[ểe]n\s*h[ìi]nh))?\s*[:.]?\s*[*_]*\s*$',
    re.IGNORECASE)

_PART_HEAD_RE = re.compile(r'^\s*[*_#]*\s*(?:ph[ầa]n\b|[IVX]+\s*[.)]|[A-D]\s*[.):]|\d+\s*[.)])',
                           re.IGNORECASE)

_CAU_RE = re.compile(r'^\s*[*_]*\s*(?:c[âa]u|b[àa]i)\s*\d', re.IGNORECASE)

# ── Câu khó đánh dấu sao, bài tập "Bài n." (02/01/2027) ───────────────────────
# Thầy gắn * cho câu khó: "Câu 31*." "Câu 31(*):" "*Câu 31." "Câu *31." "Câu 31.*". Dấu ấy không thuộc số câu.
# Trước đây nhãn có * không được nhận nên chữ của cả câu dồn vào câu đứng trước.
SAO = r'(?:\(\s*\\?[*＊∗⁎✱✶★☆]{1,3}\s*\)|(?:\\?[*＊∗⁎✱✶★☆]){1,3})'
_SAO_RE = re.compile(
    r'^(?P<dau>\s*)(?:(?P<s1>' + SAO + r')\s*)?(?P<nhan>(?:C[âa]u(?:\s*hỏi)?|Bài(?:\s*(?:tập|toán|mẫu))?|Ví\s*dụ|VD|Minh\s*h(?:oạ|ọa))\s*)'
    r'(?:(?P<s2>' + SAO + r')\s*)?(?P<so>\d{1,3}(?:\.\d{1,3})?)(?:\s*(?P<s3>' + SAO + r'))?(?:(?P<muc>\s*[(\[][^()\[\]\n*★☆]{1,20}[)\]])\s*(?P<s5>' + SAO + r'))?(?P<cham>\s*[.:)])?(?:\s*(?P<s4>' + SAO + r')(?=\s))?', re.I)
_SAO_TRAN_RE = re.compile(r'^(\s*\d{1,3})\s*' + SAO + r'\s*([.)])(?=\s*\S)')            # "31*. Một thanh…"
_SAO_TANG_RE = re.compile(r'^(\s*\d{1,2}\.\d{1,3})\s*' + SAO + r'(?=\s*[.:)]?\s*[A-ZÀ-ỸĐ\[$"“(])')      # "1.26* Một thanh…"
# Markdown của Pandoc: dấu sao thật được viết "\\*", dấu * trần là in đậm / in nghiêng
_SAO_THAT = r'(?:\(\s*\\?[*★☆]{1,3}\s*\)|(?:\\\*|[＊∗⁎✱✶★☆]){1,3})'
_SAO_MD_RE = re.compile(
    r'(?m)^(?P<dau>[ \t>]*(?:\{\{IMG_\d+\}\}[ \t]*|!\[[^\]\n]*\]\([^)\n]*\)(?:\{[^}\n]*\})?[ \t]*)*\**[ \t]*)(?:(?P<s1>' + _SAO_THAT + r')[ \t]*)?'
    r'(?P<nhan>(?:(?:C[âa]u(?:[ \t]*hỏi)?|Bài(?:[ \t]*(?:tập|toán|mẫu))?|Ví[ \t]*dụ|VD|Minh[ \t]*h(?:oạ|ọa))[ \t]*)?)(?:(?P<s2>' + _SAO_THAT + r')[ \t]*)?'
    r'(?P<so>\d{1,3}(?:\.\d{1,3})?)(?P<muc>[ \t]*[(\[][^()\[\]\n*★☆]{1,20}[)\]](?=\**[ \t]*' + _SAO_THAT + r'))?(?P<dong1>\**)[ \t]*(?P<s3>' + _SAO_THAT + r')?(?P<dong2>\**)[ \t]*(?P<cham>\\?[.:)])?(?P<dong3>\**)(?:[ \t]*(?P<s4>' + _SAO_THAT + r')(?=\**[ \t]))?', re.I)


def bo_sao(line: str) -> str:
    """Dòng mở câu có dấu sao → cùng dòng ấy với nhãn thường ("Câu 31*. Một…" → "Câu 31. Một…"). Dòng khác: trả nguyên."""
    m = _SAO_RE.match(line or '')
    if m and (m['s1'] or m['s2'] or m['s3'] or m['s4'] or m['s5']):
        return m['dau'] + m['nhan'] + m['so'] + (m['muc'] or '') + (m['cham'] or ' ') + line[m.end():]
    return _SAO_TANG_RE.sub(r'\1', _SAO_TRAN_RE.sub(r'\1\2', line)) if line else line


def bo_sao_md(md: str) -> str:
    """Như bo_sao nhưng cho cả văn bản Markdown Pandoc đổi từ file Word ("**Câu 31\\*.** Một…"), chạy trước mọi bước khác."""
    def _doi(m):
        if not (m['s1'] or m['s2'] or m['s3'] or m['s4']) or not (m['nhan'] or m['cham']):
            return m.group(0)
        return m['dau'] + m['nhan'] + m['so'] + (m['muc'] or '') + m['dong1'] + m['dong2'] + (m['cham'] or ' ') + m['dong3']
    return _SAO_MD_RE.sub(_doi, md or '')


_BAI_DAU = r'^\s*(?:Bài|BÀI)(?:\s*(?:tập|toán|TẬP|TOÁN))?\s*(\d{1,3})\s*(\([^()\n]{1,40}\))?\s*'
_BAI_RE = re.compile(_BAI_DAU + r'[.:)]\s*(?=\S)(.+)', re.S)
_BAI_TRO_RE = re.compile(_BAI_DAU + r'[.:)]?\s*$')                                     # "Bài 1." đứng riêng một dòng, đề ở dòng dưới
# "Tính chất sóng", "Tính tương đối", "Tìm hiểu", "Nêu được": không phải lời yêu cầu; "Tính từ thông", "Tính năng lượng", "Tính cảm ứng từ" thì phải
_KHONG_TINH = r'(?!\s+(?:được|hiểu|tương\s*đối|chất|(?:hạt|sóng)\s+của|đàn\s*hồi|dẫn\s*(?:điện|nhiệt)|thuận\s*nghịch|bền\s*vững|phóng\s*xạ|toán|tuần\s*hoàn|quán\s*tính)(?!\w))'
_VIEC = r'(?:Tính|Tìm|Xác\s*định|Chứng\s*minh|Giải\s*thích|So\s*sánh|Vẽ|Viết|Nêu|Hãy|Biểu\s*diễn|Phát\s*biểu|Trình\s*bày|Đổi|Quan\s*sát|Kể|Phân\s*tích|Lập|Chỉ\s*ra|Chọn|Phân\s*biệt|Ước\s*lượng|Thiết\s*kế)'
_MO_VIEC_RE = re.compile(r'^(?:[a-e]\s*[.)]\s*)?' + _VIEC + _KHONG_TINH + r'(?!\w)')
_YEU_CAU_RE = re.compile(r'\?|(?<!\w)(?:' + _VIEC + r'|Hỏi)' + _KHONG_TINH + r'(?!\w)|(?<!\w)(?:bao\s*nhiêu|hãy)(?!\w)'
                         r'|(?:[,;:]|(?<!\w)(?:và|[a-e]\)))\s*(?:tính|tìm|hỏi|xác\s*định|chứng\s*minh|giải\s*thích|vẽ|viết)' + _KHONG_TINH + r'(?!\w)')
# Mở đầu một đề bài, không bao giờ là tên bài học ("Hai loại điện tích", "Từ trường đều", "Ném ngang", "Đồ thị vận tốc" thì có thể)
_VAT = (r'(?:vật|xe|ô\s*tô|người|em|bạn|học\s*sinh|quả|viên|hòn|chiếc|thanh|dây|sợi|lò\s*xo|con\s*lắc|tấm|khối|bình|ống|đoạn|bóng|đèn|nguồn|pin|acquy|tụ|điện\s*tích|điện\s*trở|hạt|chất\s*điểm|lực|địa\s*điểm|điểm|máy|tàu|đoàn'
        r'|thuyền|ca\s*nô|vệ\s*tinh|đĩa|bánh|vòng|khung|cuộn|sóng|lượng|mẫu|cốc|ấm|bếp|miếng|thỏi|cục|mảnh|bản|kiện|thùng|hộp)')
_MO_DANH_RE = re.compile(r'^(?:Một(?!\s+(?:số|vài|chiều)(?!\w))|(?:Hai|Ba|Bốn)\s+' + _VAT + r'|Cho|Người\s+ta|Từ\s+(?:độ\s*cao|một|đỉnh|mặt\s*đất|miệng|trên|điểm|vị\s*trí|trạng\s*thái|đồ\s*thị|hình|tầng|mái|[A-Z$\d]\S*)'
                         r'|Trong|Trên|Tại|Khi|Để|Nếu|Đặt|Treo|Thả|Dùng|Lúc|Em|Bạn|Ông|Bà|Cô|Chú|Biết|Hình\s+(?:bên|vẽ|dưới|ảnh|trên|\d\S*)|Đồ\s*thị\s+(?:bên|ở|dưới|trên|hình|sau|trong)'
                         r'|Ném\s+(?:một|vật|quả|ngang\s+(?:một|vật|quả|từ)|xiên\s+(?:một|vật|quả)|thẳng))(?!\w)')
_MO_CHAC_RE = re.compile(r'^(?:Một(?!\s+(?:số|vài|chiều)(?!\w))|Cho|Người\s+ta|Đặt|Treo|Thả|Trên|Tại|Nếu|Biết|Em|Bạn|Ông|Bà|Cô|Chú)\s+\S+\s+\S')     # không tên bài nào mở đầu như vậy
_SO_LIEU_RE = re.compile(r'\d\s*(?:°|%|⁰|º)|\d[\d.,]*\s*(?:\\[,; ]|~|\$)?\s*(?:\\(?:text|mathrm)\s*\{\s*)?(?:cm|dm|mm|km|nm|μm|µm|m|kg|g|mg|tấn|s|ms|h|phút|giây|giờ|ngày|năm|N|kN|J|kJ|MJ|W|kW|MW|V|kV|mV|A|mA|C|μC|µC|nC|pC|Ω|Hz|kHz|MHz|K|Pa|kPa'
                         r'|atm|bar|mmHg|lít|ml|l|mol|T|mT|Wb|H|F|μF|µF|pF|eV|MeV|u|rad|vòng|lần|dB)(?![^\W_])|[=≈]\s*[-−–]?\s*(?:\d|\$|\\)|\$[^$]*\d[^$]*\$')
_KHONG_BAI_RE = re.compile(r'^(?:Ôn\s*tập|Kiểm\s*tra|Đề\s*(?:kiểm|thi|số|cương|ôn|minh)|Luyện\s*tập|Bài\s*tập|Thực\s*hành|Tổng\s*kết|Chuyên\s*đề|Chủ\s*đề|Tìm\s*hiểu|L[ýí]\s*thuyết|Tóm\s*tắt|Hệ\s*thống|Phương\s*pháp|Giới\s*thiệu|Mở\s*đầu)(?!\w)', re.I)
# Dòng mở một khối khác: đề của bài đang xét dừng ở đây
_NHAN_KE_RE = re.compile(r'^\W*(?:(?:C[âa]u(?:\s*hỏi)?|Bài(?:\s*(?:tập|toán))?|BÀI|VD|Minh\s*h(?:oạ|ọa))\s*\d|Ví\s*dụ|VÍ\s*DỤ|PHẦN|Phần\s+[IVX\d]|Dạng\s*\d|DẠNG|CHỦ\s*ĐỀ|Chủ\s*đề|Phương\s*pháp|L[ýí]\s*thuyết|[IVX]{1,5}\s*[.)]\s|[A-D]\s*[.)]\s)')
_MUC_SO_RE = re.compile(r'^\W*\d{1,2}\s*[.)]\s+\S')


def co_viec(s: str) -> bool:
    """Chữ có lời yêu cầu của một đề bài (Tính…, Tìm…, ?)."""
    return bool(_YEU_CAU_RE.search(_nfc(s)))


def het_bai(line: str) -> bool:
    """Dòng này mở mục khác, đề của bài tập đứng trên đã hết: nhãn câu / ví dụ / phần, hoặc mục lý thuyết "2. Quy tắc moment" (mục con
    "2. Tính lực căng" thì vẫn là của bài)."""
    t = _nfc(re.sub(r'\*\*', '', line or ''))
    return bool(_NHAN_KE_RE.match(t) or _MUC_SO_RE.match(t) and not co_viec(t)
                or re.match(r'^\W*(?:Lời\s*giải|Hướng\s*dẫn|Chú\s*ý|Lưu\s*ý|Ghi\s*nhớ|Nhận\s*xét|Định\s*nghĩa|Kết\s*luận|Công\s*thức)(?!\w)', t))


def la_bai_tap(line: str, chac: bool = False, sau=(), truoc: int = None):
    """Dòng mở một bài tập "Bài 4. Một thanh dầm dài L, nặng 50 kg…" → (số, đề). Không phải: None.
    Tên bài học cũng viết "Bài 16. Lực tương tác giữa hai điện tích", "Bài 5. Tính tương đối của chuyển động": chỉ nhận khi có dấu hiệu
    của đề bài (số liệu, lời yêu cầu, câu dài, hết câu) ngay ở dòng ấy hoặc ở các dòng nối tiếp nó. Nhận nhầm tên bài thì cả đoạn lý thuyết
    bên dưới bị nuốt thành đề, nên không đủ dấu hiệu thì thôi.
    sau: các dòng đứng dưới. truoc: số của bài tập đang mở ngay trước (Bài 2 rồi tới Bài 3). chac: phải có lời yêu cầu (dò trong lời dẫn)."""
    dong = bo_sao(_nfc(line))
    m = _BAI_RE.match(dong) or _BAI_TRO_RE.match(dong)
    if not m:
        return None
    so_bai, de = int(m.group(1)), (m.group(3).strip() if m.re is _BAI_RE else '')
    than, ke, cho_lam = [], '', False
    for x in list(sau)[:8]:
        x = _nfc(re.sub(r'\*\*', '', str(x or ''))).strip()
        if x and het_bai(x):
            ke = x
            break
        if re.search(r'\w', x):
            than.append(x)
        elif re.fullmatch(r'[.…_\s]{8,}', x):             # hàng chấm cho học sinh làm bài: đứng trên nó là đề bài
            cho_lam = True
            break
    if not de and not than:
        return None
    tron = de or than.pop(0)
    while than and re.match(r'(?:[a-zà-ỹđ](?!\s*[.)])|\d[\d.,]*\s*(?:°|%|[a-zµμ]))', than[0]):      # dòng vắt: dòng dưới nối tiếp câu đang viết
        tron += ' ' + than.pop(0)
    tron = re.sub(r'\s*\((?:\d+\s*)?(?:tiết|phần|t)\s*[\dIV, –-]*\)\s*$', '', tron, flags=re.I)
    hoa = [c for c in tron if c.isalpha()]
    if len(hoa) < 4 or sum(c.isupper() for c in hoa) >= 0.8 * len(hoa) or tron[0].islower() or _KHONG_BAI_RE.match(tron):
        return None
    if len(tron) <= 110:
        from core.bai_sgk import la_ten_bai
        if la_ten_bai(tron):
            return None
    ra = so_bai, ((m.group(2) + ' ') if m.group(2) and de else m.group(2) or '') + de
    if chac:
        return ra if co_viec(' '.join([tron, *than])) else None
    danh, viec = bool(_MO_DANH_RE.match(tron)), bool(_MO_VIEC_RE.match(tron))
    het = re.search(r'[.;…!]$', tron)
    if cho_lam or _MO_CHAC_RE.match(tron) or '?' in tron or _SO_LIEU_RE.search(tron) or len(tron) >= 85 or het and (danh or viec or len(tron.split()) >= 10) or tron.endswith(':') and (danh or viec):
        return ra
    if truoc is not None and so_bai == truoc + 1 or not viec and co_viec(tron) or than and _MO_VIEC_RE.match(than[0]):
        return ra
    duoi = ' '.join(than)
    if danh and (co_viec(duoi) or _SO_LIEU_RE.search(duoi) or not than):
        return ra
    # "Nêu định nghĩa moment lực" mà dòng dưới đã là "Bài 4": một bài ngắn; "Bài toán 1: Viết phương trình dao động" rồi tới phương pháp: tên dạng
    return ra if viec and (k := _BAI_RE.match(ke)) and int(k.group(1)) == so_bai + 1 else None


def _nfc(s: str) -> str:
    return unicodedata.normalize('NFC', s or '')


def detect(text: str) -> Tuple[bool, Optional[int], str]:
    """K1 → (là ví dụ?, số ví dụ | None, đề đã bỏ nhãn)."""
    t = _nfc(text)
    m = _HEAD_RE.match(t)
    if not m:
        return False, None, text or ''
    rest = t[m.end():]
    if not rest.strip() and m.group(1) is None:
        return False, None, text or ''
    return True, (int(m.group(1)) if m.group(1) else None), rest


def is_example_section(label: str) -> bool:
    lab = _nfc(label).strip()
    return bool(lab) and len(lab) <= 60 and bool(_SECTION_RE.match(lab))


def label_of(q) -> str:
    """Chữ in trước số thứ tự: 'Ví dụ' | 'Câu'."""
    kind = q.get('kind') if isinstance(q, dict) else getattr(q, 'kind', '')
    return 'Ví dụ' if kind == VI_DU else 'Câu'


def _get(q, k, d=None):
    return q.get(k, d) if isinstance(q, dict) else getattr(q, k, d)


def _set(q, k, v):
    if isinstance(q, dict):
        q[k] = v
    else:
        setattr(q, k, v)


def tag_question(q, in_example_section: bool = False) -> bool:
    """K1–K3 cho 1 câu (dict JSON của AI hoặc Question). → câu có phải ví dụ."""
    text = _get(q, 'text', '') or ''
    is_ex, num, rest = detect(text)
    if is_ex:
        _set(q, 'kind', VI_DU)
        _set(q, 'text', rest.strip())
        if num is not None:
            _set(q, 'number', num)
        return True
    if (_get(q, 'kind') or '') == VI_DU:
        return True
    if in_example_section and not _CAU_RE.match(_nfc(text)):
        _set(q, 'kind', VI_DU)
        return True
    if _get(q, 'kind') not in ('', None, VI_DU):
        _set(q, 'kind', '')
    return False


def tag_dict_sections(sections) -> None:
    """K1–K3 trên JSON thô của AI (trước khi gộp trang — để K4 có hiệu lực)."""
    for sec in sections or []:
        if not isinstance(sec, dict):
            continue
        ex_sec = is_example_section(sec.get('label') or '')
        for q in sec.get('questions') or []:
            if isinstance(q, dict):
                tag_question(q, ex_sec)


def is_example_dict_section(sec: dict) -> bool:
    qs = [q for q in (sec.get('questions') or []) if isinstance(q, dict)]
    return bool(qs) and all(q.get('kind') == VI_DU for q in qs)


def regroup(doc) -> None:
    """K1–K3 + K5 trên Document (sửa tại chỗ). Không bao giờ ném lỗi."""
    try:
        _regroup(doc)
    except Exception as e:                       # không làm hỏng nhập đề
        print(f'[Ví dụ] bỏ qua: {e!r}', flush=True)


def _regroup(doc) -> None:
    from core.document_model import Section
    sections = list(getattr(doc, 'sections', None) or [])
    for sec in sections:
        ex_sec = is_example_section(sec.label)
        for q in sec.questions:
            tag_question(q, ex_sec)

    # K5a: tách phần lẫn ví dụ + câu hỏi thành các dãy liền nhau, giữ thứ tự
    out = []
    for sec in sections:
        qs = sec.questions
        kinds = [q.kind == VI_DU for q in qs]
        if not qs or all(kinds) or not any(kinds):
            out.append(sec)
            continue
        runs = []
        for q, ex in zip(qs, kinds):
            if runs and runs[-1][0] == ex:
                runs[-1][1].append(q)
            else:
                runs.append((ex, [q]))
        # Tiêu đề kiểu PHẦN/"I."/"A." mà dãy đầu là ví dụ → tiêu đề thuộc dãy câu hỏi
        # theo sau (AI gom ví dụ vào phần "PHẦN A: CƠ BẢN" đứng ngay dưới chúng)
        move_label = (runs[0][0] and len(runs) > 1 and bool(_PART_HEAD_RE.match(_nfc(sec.label)))
                      and not is_example_section(sec.label))
        for k, (ex, run) in enumerate(runs):
            if k == 0:
                sec.questions = run
                if move_label:
                    moved, sec.label = sec.label, 'VÍ DỤ'
                if ex and sec.type not in ('tu_luan', 'ly_thuyet', 'khac', 'dung_sai'):
                    sec.type = 'tu_luan'
                out.append(sec)
            else:
                lab = moved if (move_label and k == 1) else ''
                out.append(Section(type='tu_luan' if ex else sec.type, label=lab,
                                   questions=run))

    # K5b: gộp các phần ví dụ liền nhau; bỏ phần tiêu đề ví dụ rỗng ngay sau dãy ví dụ
    merged = []
    for sec in out:
        prev = merged[-1] if merged else None
        prev_ex = bool(prev and prev.questions and all(q.kind == VI_DU for q in prev.questions))
        cur_ex = bool(sec.questions) and all(q.kind == VI_DU for q in sec.questions)
        if prev_ex and not sec.questions and is_example_section(sec.label) and not sec.intro:
            continue
        if prev_ex and cur_ex and (not sec.label or is_example_section(sec.label)
                                   or is_example_section(prev.label)):
            prev.questions.extend(sec.questions)
            if sec.intro and not prev.intro:
                prev.intro = sec.intro
            continue
        merged.append(sec)

    # Dãy ví dụ bắt đầu ở phần chưa có tiêu đề ví dụ và cũng chưa có nhãn → "VÍ DỤ"
    for sec in merged:
        if sec.questions and all(q.kind == VI_DU for q in sec.questions):
            if not sec.label:
                sec.label = 'VÍ DỤ'
            sec.is_theory = False          # ví dụ cần lời giải mẫu — AI phải giải
    doc.sections = merged
