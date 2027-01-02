"""Nhận bảng của câu Đúng–Sai (bất biến B4: mỗi ý một dòng chữ, không bao giờ là bảng). Bộ xuất (exporter) và bộ nhập đề (importer)
dùng chung; soat_word.py cố ý KHÔNG dùng, để soát độc lập.

Là câu Đúng–Sai khi ngoài các phát biểu không còn chữ nào khác:
  - có một cột Đ và một cột S (hoặc một cột "Đúng/Sai"), dưới đó để trống hoặc đánh dấu; hoặc
  - mọi chữ đều là các ý a), b), c)…: một cột, lưới "a) … | b) …", nhãn đứng ô riêng, nhiều ý trong một ô.
KHÔNG phải, giữ là bảng: có chữ thật ở cột thứ hai (thuật ngữ | định nghĩa, "Đúng | Sai | Giải thích"), bảng đáp án "Câu | a | b | c | d",
bảng thống kê có số dưới cột Đúng / Sai, hai danh sách a) b) đứng cạnh nhau, bảng để học sinh điền ("Phát biểu | Lí do").
"""
import re
import unicodedata
from collections import Counter

_TICH = frozenset('xX✓✔✗✘☑☒✅❌❎■⬛●')                                             # đã đánh dấu
_TICH_SAI = frozenset('xX✗✘☒❌❎')
_O_TICH = '☐□▢◻◽⬜○◯⚪'                                                             # ô tích để trống
# Ô không mang chữ của riêng nó: trống, ô tích trống, dòng chấm, chữ Đ / S
_TRONG_RE = re.compile(r'(?:đúng|sai|hay|hoặc|đ|s|[' + _O_TICH + r';:/.…_?()\-–\s]|\[ ?\])*', re.I)
_CHU_DS_RE = re.compile(r'\W*(đúng|sai|đ|s)\W*', re.I)
_COT_RE = re.compile(r'(Đúng|Đ|Sai|S)(?:\s*\([^()]{1,12}\))?', re.I)                    # "Đúng (Đ)", "Đ (0,25đ)"
_COT_GOP_RE = re.compile(r'(?:(?:chọn|điền|ghi|viết|tính|trả lời|kết quả|đáp án|đánh giá|nhận xét|kết luận|lựa chọn|học sinh|em)\s+)*\(?(?:đúng|đ)(?:\s*\(đ\))?'
                         r'\s*(?:/|,|-|–|\s|hay|hoặc)\s*(?:sai|s)(?:\s*\(s\))?\)?\s*\??', re.I)                   # "Đúng/Sai", "Điền Đ hoặc S", "Đánh giá (Đ/S)"
_CO_DS_RE = re.compile(r'(?:^|\W)(?:đúng|đ)\W+(?:\w+\W+){0,2}(?:sai|s)(?:\W|$)', re.I)                    # tên cột khác có nhắc Đ, S: "Khoanh Đ/S", "Ghi Đ (đúng), S (sai)"
_COT_PHU_RE = re.compile(r'(?:mức độ|cấp độ|năng lực|thang điểm|điểm|ghi chú)\b.*', re.I)       # cột phụ cạnh Đ, S: ghi kèm trong ngoặc sau phát biểu
_TU_PHAT_BIEU = 'phát biểu|nhận định|nhận xét|mệnh đề|khẳng định|ý kiến'
_PHAT_BIEU_DAU_RE = re.compile(r'(?:các |những |nội dung )*(?:' + _TU_PHAT_BIEU + r')\b', re.I)
_PHAT_BIEU_RE = re.compile(_PHAT_BIEU_DAU_RE.pattern + r'(?: sau| sau đây| dưới đây)?\W*(?:tiếp(?: theo)?\W*)?', re.I)
_TU_TIEU_DE_RE = re.compile(r'(?:(?:các|những|nội dung|' + _TU_PHAT_BIEU + r'|phương án|đáp án|trả lời|kết quả|kết luận|đánh giá|lựa chọn|chọn|học sinh|hs|em|của|ý|câu|'
                            r'thứ tự|s?tt)(?=\W|$)\s*)*' + _TRONG_RE.pattern, re.I)
_TICH_DIEM_RE = re.compile(r'[xXvV√✓✔+]\s*(\([^()]{1,12}\))')                              # "x (0,25đ)"
_MUC_RE = re.compile(r'(?:NB|TH|VDC?|nhận biết|thông hiểu|vận dụng(?: cao)?|[01][.,]\d+\s*(?:đ|điểm)?)', re.I)                # mức độ, điểm của một ý
_TEN_COT_DS_RE = re.compile(r'(?:nội dung )?(?:câu|lệnh|ý) hỏi|(?:' + _TU_PHAT_BIEU + r')\s*[/,–-]\s*(?:' + _TU_PHAT_BIEU + r')|câu dẫn|đề(?: bài)?|tình huống|bài(?: toán)?|' + _COT_PHU_RE.pattern, re.I)    # tên cột chỉ gặp khi đã có cột Đ, S
_NHAN_RE = re.compile(r'[\s\-•]*(?:Ý\s+)?\(?([a-h])\s*(?:[.)]|/(?=\s))\s*')            # "a) …", "a. …", "(a) …", "a/ …", "Ý a) …"
# bảng có cột Đ, S: cả "A) …", "a, Vật…", "a: …", "a/Vật…"; không phải "a, b là hai điểm…", "c/λ là…"
_NHAN_DS_RE = re.compile(r'(?:[^\w°]|_)*(?:Ý\s+)?([a-hA-H])\s*(?:[.):]|,(?!\s*[a-hA-H]\b)|/(?=\s|[^\W\d_]{2}))\s*')
_NHAN_TRO_RE = re.compile(r'(?:[Ýý]\s+)?[\s(]*([a-h])[\s.):/]*')                       # ô chỉ có nhãn: "a", "a)", "Ý a"
_SO_NHAN_RE = re.compile(r'(?:câu\s*)?(\d{1,2})\s*[.\-]?\s*([a-h])\s*[.):]?', re.I)          # "1a", "Câu 2.b)": số câu liền nhãn ý
_LENH_RE = re.compile(r'(?:hãy|em hãy|tính|nêu|viết|kể|vẽ|xác định|giải thích|tìm|so sánh|cho biết|chứng minh|trình bày|mô tả|đo|ghi|điền|chọn|vì sao|tại sao)\b', re.I)
_STT_RE = re.compile(r'(?:câu\s*)?\d{1,3}\s*[.):]?', re.I)
_HET_CAU_RE = re.compile(r'[.?!;…][\W_]*$')                                              # câu đã trọn
# câu bị ngắt ở tên riêng ("… định luật II | Newton"); chữ hay mở đầu câu dẫn chen giữa hai ý ("Từ lúc này …", "Cho g = …")
_TEN_RIENG_RE = re.compile(r'(?:Newton|Niu-?tơn|Trái [Đđ]ất|Mặt [Tt]rời|Mặt [Tt]răng|Ohm|Ôm|Coulomb|Cu-?lông|Faraday|Lenz|Hooke|Húc|Archimedes|Kepler|Joule|Jun|Planck|'
                           r'Einstein|Brown|Boltzmann|Maxwell|Doppler|Huygens|Thomson|Curie|Oersted|Ampère|Ampe|Henry|Weber|Foucault|Torricelli|Young|Y-?âng|Boyle|Charles|Avogadro|Kelvin|Celsius|Lorentz|Pascal|Galile[io]|Rutherford|Bohr|Hertz|Watt|Volt|Tesla|'
                           r'Heli|Helium|Hiđrô|Hidro|Hydrogen|Oxi|Oxygen|Nitơ|Nitrogen|Neon|Argon|Urani|Uranium|Thori|Thorium|Radi|Radium|Radon|Poloni|Polonium|Plutoni|Plutonium|Cacbon|Carbon|'
                           r'Natri|Sodium|Iốt|Iodine|Coban|Cobalt|Triti|Tritium|Đơteri|Deuterium|Hà Nội|Hồ Chí Minh|Đà Nẵng|Việt Nam|Sao (?:Hoả|Hỏa|Mộc|Thổ|Kim|Thuỷ|Thủy|Bắc Đẩu)|(?:Hoả|Hỏa|Mộc|Thổ|Kim) tinh|Xích đạo|Clapeyron|Technetium|Cesium|Strontium|Iridium|'
                           r'He|Po|Cs|Rn|Sr|Na|Cl|Fe|Cu|Al|Pb|Au|Ag|Zn|Si|Th|Pu|Mg|Hg|Kr|Xe|Ne|Ar|Br|Cr|Mn|Pt)\b')
_TEN_GHEP_RE = re.compile(r'(?:cực|phía|hướng|phương|chiều|cực từ) (?:Bắc|Nam(?! châm)|Đông|Tây)\b|' + _TEN_RIENG_RE.pattern)        # tên riêng bị ngắt ở giữa: "Trái | Đất"
_TEN_NHOM_RE = re.compile(r'(?:quá trình|giai đoạn|thí nghiệm|trường hợp|trạng thái|lần|đoạn|vật|mạch|nhóm|bước|động năng|thế năng|cơ năng|lực|phần|câu)\b|.*:$', re.I)        # tên nhóm ý chen giữa bảng
_DON_VI_RE = re.compile(r'(?:O(?:x|y|z|xy)|[MG]?(?:Hz|Pa|eV|Wb|Bq|Ci|Gy|Sv))\b')         # trục, đơn vị viết hoa: không mở đầu một câu
_KI_HIEU_RE = re.compile(r"[A-ZĐΔΦΩ]{1,4}[\d₀-₉']*(?![^\W\d_]|[.):])")                      # "M hướng ra xa O", "V/m", "P = 20 W", "R₂ bị nối tắt"
_CHUA_HET_RE = re.compile(r'(?:[,(=+×→–]|\b(?:là|tại|bằng|của|với|và|hoặc|trong|ở|thì|theo|(?<!điện )(?<!ứng )(?<!lực )(?<!sức )từ|giữa|(?<!tự )do|mà|một|các|những|như))[\s*_]*$', re.I)      # câu dừng ở chữ phải có phần sau
# chữ hay mở đầu một câu (đếm trong đề thật): sau nó là câu mới, không phải phần còn lại của câu bị ngắt ở chữ viết hoa
_MO_DAU_RE = re.compile(r'(?:một|hai|ba|bốn|các|những|mỗi|cả|tất|có|không|khi|nếu|trong|ngoài|trên|dưới|giữa|tại|từ|do|vì|để|theo|với|về|sau|trước|lúc|đầu|cuối|vật|viên|quả|xe|tàu|con|người|thanh|'
                        r'tấm|dây|sợi|lò|đèn|bóng|máy|bếp|nồi|bình|cốc|ống|khung|cuộn|vòng|đĩa|hệ|bộ|lực|hợp|trọng|khối|thể|áp|nhiệt|nội|công|cơ|động|thế|năng|điện|dòng|hiệu|suất|cường|cảm|từ|độ|gia|'
                        r'vận|tốc|quãng|thời|chu|tần|pha|biên|li|bước|sóng|âm|tia|ánh|hạt|số|chất|khí|nước|không|đồ|đường|đoạn|điểm|chiều|phương|góc|khoảng|bán|mật|tỉ|tổng|giá|đại|đơn|biểu|kết|quá|sự|việc|'
                        r'hiện|thí|cho|biết|lấy|đặt|đo|dùng|đóng|mở|ngắt|tắt|bật|mắc|nối|thay|thả|kéo|đẩy|treo|nung|đun|tăng|giảm|giữ|tiếp|bỏ|xét|nhúng|đổ|rót|chọn|tính|dữ|bài|sử|phân|chuyển|quan|trường|'
                        r'tình|mô|phép|thực|phản|hằng|cân|ban|tác|truyền|tương|cấu|nguyên|hình|bảng|câu|chú|lưu|ghi|gợi|chiếu|đưa|gọi|coi|giả|so|nhận|phát|loại|bản|cặp|nguồn|chùm|màn|khe|vân|mặt|'
                        r'electron|êlectron|proton|prôtôn|neutron|nơtron|photon|phôtôn|ion|iôn|nam châm|kim|mômen|momen|moment|xác|ngẫu|cánh|sơ|ở|muốn|hãy|sạc|ta|đối|thiết|ứng|cách|định|điều|tạo|học|'
                        r'chiếc|khẳng|dạng|giải|vị|tay|thước|cần|thép|sắt|đây|đó|nó|thuyền|đồng|lớp|phải|cầu|môi|dựa|biến|hoàn|là|bên|vectơ|véctơ|vector|vùng|phạm|cột|mục|chênh|diện|như|quạt|hơi|liên|hầu|'
                        r'thông|kí|ký|ảnh|dung|cùng|rotor|stato|máng|nút|bụng|va|pit|pittông|piston|que|giọt|hòn|hộp|ấm|vệ tinh|đạn|mũi|bánh|ròng|tụ|máu|cây|lá|gió|không gian|toàn|nhiều|ít|phần)\b(?!(?-i: [A-ZĐ][a-zà-ỹđ]))', re.I)
_DAN_RE = re.compile(r'(?:từ|cho|biết|lấy|sau|tiếp|khi|xét|nếu|giả sử|trong|lúc|kể|tại|bây giờ|phần|câu|ghi chú|chú ý|lưu ý|gợi ý|hình|bảng|đồ thị|một|người ta)\b', re.I)
# hàng là một câu trọn nằm giữa hai ý: nói tiếp ý trên, hay là một việc làm dẫn sang ý dưới
_TIEP_Y_RE = re.compile(r'(?:khi đó|do đó|do vậy|vì vậy|vì thế|vì|do|bởi|nên|suy ra|như vậy|vậy|nhờ đó|từ đó|điều (?:này|đó)|kết quả (?:này|đó)|ngược lại|tức là|nghĩa là)\b', re.I)
_VIEC_RE = re.compile(r'(?:đóng|mở|ngắt|tắt|bật|mắc|nối|thay|đổi|thả|kéo|đẩy|treo|nung|đun|làm|tăng|giảm|giữ|bỏ|nhúng|đổ|rót|thêm|đặt|đưa|quay|cắt|chiếu|dùng|tiến hành|quá trình|giai đoạn|thí nghiệm|'
                       r'trường hợp|trạng thái|lần|đoạn|nhóm|bước|phần|bài|dữ (?:kiện|liệu))\b', re.I)
_CAN_KI_HIEU_RE = re.compile(r'\b(?:điểm|đỉnh|trục|khoá|khóa|đèn|đến|tới|về|qua|sang|lại|(?<!điện )(?<!ứng )(?<!lực )(?<!sức )từ|tại|là|bằng|của|với|và|giữa)$', re.I)       # câu trên dừng ở chữ phải có một kí hiệu theo sau: "… tại điểm | B."
_CAN_TEN_RE = re.compile(r'\b(?:lên|vào|ra|khỏi|quanh|cho|trên|dưới|đến|tới|về|qua|sang|bởi|gần|xa|hút|đẩy|khí|hạt nhân|nguyên tử|đồng vị|định luật|định lí|định lý|thuyết|bác học|vật lí|vật lý|hành tinh|'
                         r'bề mặt|mặt phẳng|chất|kim loại|tâm|hằng số|hiệu ứng|phương trình|công thức|thí nghiệm|mô hình|lực|thang|bằng khí)$', re.I)                         # "… tác dụng lên | Trái Đất"
_LOI_DAN_RE = re.compile(r'(?:sgk|sbt|đáp án|đáp số|lời giải|hướng dẫn|cho|biết|lấy|coi|xem|bỏ qua|(?:các )?kết quả (?:\w+ )?làm tròn|làm tròn|nguồn|trích|ghi chú|chú ý|lưu ý|gợi ý|theo (?:sgk|sách|nguồn|đề)|'
                         r'(?:hình|bảng|đồ thị|số liệu) (?:bên|trên|dưới|sau|vẽ|\d))\b', re.I)              # lời dặn đứng dưới ý cuối
_HINH_RE = re.compile(r'\[(?:hình \d+|công thức chưa đọc được)\]')                     # chỗ của thứ không chép sang chữ được (tai_lieu/doc_san.py)


# ── đọc một ô ──────────────────────────────────────────────────────────────

def tron(o: str) -> str:
    """Chữ trơn của một ô, chỉ để so: bỏ đậm nghiêng, vỏ LaTeX quanh chữ thường, kí tự rộng 0; chữ tổ hợp và "Ð" của phông cũ về chữ thường dùng;
    ô chỉ có $\\times$, $\\checkmark$, $\\square$, [x] thành dấu tương ứng."""
    o = unicodedata.normalize('NFC', re.sub('[\u200b-\u200f\u2060\ufeff]', '', o or '')).translate({0xd0: 'Đ', 0xf0: 'đ'})
    o = re.sub(r'\*|</?(?:b|i|u|em|strong)>|\\(?=[().\-_])', '', re.sub(r'\s*<br\s*/?>\s*|&nbsp;', ' ', o)).strip()
    if re.fullmatch(r'\[\s*[xXvV✓✔]\s*\]|\(\s*[xXvV✓✔]\s*\)', o):
        return 'x'
    m = re.fullmatch(r'\$\s*\\(times|checkmark|surd|square|Box|blacksquare)\s*\$', o)
    if m:
        return {'times': 'x', 'square': '☐', 'Box': '☐', 'blacksquare': '■'}.get(m.group(1), '✓')
    o = re.sub(r'\$\s*\\(?:textbf|textit|text|mathrm|mathbf)\s*\{([^{}]*)\}\s*\$', r'\1', o)
    return re.sub(r'\$\s*(\(?[a-h]\s*[.)])\s*\$', r'\1', o).strip()


def dong_trong_o(o: str, cau: bool = False) -> list:
    """Các dòng của một ô: bản đọc sẵn nối các đoạn bằng " ; " (tai_lieu/doc_san.py), AI nối bằng <br>. Dấu ; nằm trong công thức hay trong ngoặc là
    chữ của đề; trong một phát biểu (cau) thì cả dấu ; giữa câu chưa trọn: "P ; N ; F", "5 cm ; 10 cm"."""
    def ngat(m):
        truoc, sau = tron(o[:m.start()]), tron(o[m.end():])
        return '<br>' if not (cau and co_chu(truoc) and co_chu(sau)) or _HET_CAU_RE.search(truoc) or _NHAN_RE.match(sau) \
            or re.match(r'[^\W\d_]\w*(?: \w+){3}', sau) and sau[0].isupper() else m.group(0)
    o = re.sub(r'\$[^$]*\$|\([^()]*\)|\[[^\[\]]*\]', lambda m: m.group(0).replace(';', '\x01'), o or '')
    return [x.strip().replace('\x01', ';') for x in re.split(r'\s*<br\s*/?>\s*', re.sub(r'(?:^|\s);(?=\s|$)', ngat, o)) if x.strip()]


def _chuoi_dau(o: str) -> list:
    """"ĐSĐS", "Đ – S – S – Đ": đáp án của nhiều ý → từng dấu. "Đ / S" in sẵn để khoanh, một dấu, ô trống → []."""
    d = re.findall('đúng|sai|đ|s', o, re.I) if _TRONG_RE.fullmatch(o) else []
    return d if len(d) > 2 or len(d) == 2 and [c[0].upper() for c in d] != ['Đ', 'S'] else []


def o_trong(o: str) -> bool:
    return bool(_TRONG_RE.fullmatch(o)) and not _chuoi_dau(o)


def co_chu(o: str) -> bool:
    return not o_trong(o) and o not in _TICH


def la_hinh(o: str) -> bool:
    return bool(_HINH_RE.fullmatch(o))


def co_nhan(o: str) -> bool:
    return bool(_NHAN_RE.match(o) or _NHAN_TRO_RE.fullmatch(o))


def bo_nhan(d: str) -> str:
    """Bỏ nhãn ý ở đầu chữ gốc: "**a)** Vật…", "$a)$ Vật…", "**a) Vật…**". Công thức đứng sát nhãn ("a)$v$…", "$a) v = 5$…") còn đủ cặp $."""
    d = re.sub(r'^(?:[\s*_\-•\\\u200b\ufeff]|</?\w+>)*(\$?)\s*(?:Ý\s+)?[*(]*[a-hA-H]\s*\\?[.):,/](?:[*_]|</?\w+>)*(\$?)\s*',
               lambda m: '$' if m.group(1) != m.group(2) else '', d, count=1)
    d = d.replace('**', '', 1) if d.count('**') % 2 else d
    return re.sub(r'\*(\s*)$', r'\1', d) if d.count('*') % 2 else d                      # "*a) Vật rơi.*"


def la_cau(o: str, ngan: bool = False) -> bool:
    """Chữ là một phát biểu (từ năm chữ, hay ba chữ mà có dấu chấm; ngan: ba chữ là đủ), không phải số câu, tên nhóm, tên đại lượng."""
    chu = re.findall(r'[^\W\d_]+', re.sub(r'\$[^$]*\$', ' ', tron(o)))
    return len(chu) > (2 if ngan or tron(o)[-1:] in ('.', '!') else 4) or ngan and '$' in o


def tu_cua(cac_o) -> Counter:
    """Các từ trong nhiều ô, để soát không rơi chữ nào; không kể dấu Đ, S, số câu."""
    return Counter(w for o in map(tron, cac_o) if not _TRONG_RE.fullmatch(o) for w in re.findall(r'[^\W\d_]{2,}', o.lower()) if w not in ('đúng', 'sai', 'câu'))


def dau_la(o: str) -> bool:
    """Ô dưới cột Đ, S có số liệu, công thức ("10 N", "$x$"), không chỉ là dấu đã đánh: khi nhập đề không được bỏ."""
    return bool(re.search(r'\w|\$', re.sub(r'\(\s*[\d.,]+\s*(?:đ|điểm)?\s*\)|\b(?:đúng|sai|[đsxv]|[đs]{2,})\b', '', tron(o), flags=re.I)))


def co_loi(o: str) -> bool:
    """Ý có lời (ba chữ liền nhau trở lên), không chỉ là đáp án, đáp số ("a) Đ; b) S", "a) 10 m/s")."""
    o = re.sub(r'\$[^$]*\$|\b[a-h]\s*[.)]|\b(?:đúng|sai|đ|s)\b', ' . ', tron(o), flags=re.I)
    return bool(re.search(r'[^\W\d_]+(?:\s+[^\W\d_]+){2}', o))


# ── cột Đ, S và dấu đã đánh ────────────────────────────────────────────────

def _chon(o: str):
    """Ô ghi chữ Đúng, Sai kèm ô tích ("☑ Đúng ☐ Sai", "Đ [x] S [ ]", "☑ Đ") → chữ được tích, '' khi chưa tích; không phải dạng ấy, hay tích cả hai → None."""
    o = re.sub(r'\[\s*[xXvV✓✔]\s*\]', '☑', re.sub(r'\[\s*\]', '☐', o))
    m = re.findall(r'đúng|sai|đ|s|[' + _O_TICH + ''.join(_TICH) + ']', o, re.I)
    if len(m) not in (2, 4) or re.search(r'\w', re.sub('|'.join(map(re.escape, m)), '', o)):
        return None
    cap = [(a, b) if _CHU_DS_RE.fullmatch(b) else (b, a) for a, b in zip(m[::2], m[1::2])]
    if any(_CHU_DS_RE.fullmatch(a) or not _CHU_DS_RE.fullmatch(b) for a, b in cap):
        return None
    da = [b for a, b in cap if a in _TICH]
    return ''.join(da) if len(da) < 2 else None


def _dau(o: str, cot: str, tho: str) -> str:
    """Dấu đã đánh trong một ô của cột Đ, cột S (cot là tên cột) hay cột gộp "Đúng/Sai" (cot rỗng). tho: chữ gốc của ô, để thấy chữ in đậm."""
    if _chon(o) is not None:
        return _chon(o)
    if _chuoi_dau(o):
        return o
    if _TICH_DIEM_RE.fullmatch(o):
        return (cot + ' ' + _TICH_DIEM_RE.fullmatch(o).group(1)).strip()
    if o_trong(o):
        dam = re.findall(r'(?:\*\*|<[bu]>)\s*(đúng|sai|đ|s)\s*(?:\*\*|</[bu]>)', tho, re.I)
        return o if _CHU_DS_RE.fullmatch(o) else dam[0] if len(dam) == 1 else ''             # "**Đ** / S"
    if re.match(r'(?:đúng|sai|đ|s)\s*[(\d]', o, re.I):
        return o                                                                      # "Đ (0,25đ)"
    return cot if cot and (o in _TICH or re.fullmatch(r'[vV√•]|[^\w$]{1,2}', o)) else (cot + ' ' + o).strip()


def _dau_hang(x, r, ds) -> dict:
    """{cột: dấu đã đánh} trong một hàng. "Đ | S" in sẵn để khoanh, hai ô cùng một hình ô tích: chưa đánh dấu gì."""
    cot, ra = sorted(ds), {}
    for cap in [cot[i:i + 1 + bool(ds[cot[0]])] for i in range(0, len(cot), 1 + bool(ds[cot[0]]))]:
        o = {j: '✓' if x[j] in ('v', 'V') else x[j] for j in cap if j < len(x) and x[j]}
        if len(o) == 2:
            dam = [j for j in o if re.search(r'\*\*|<(?:b|u|strong)>', r[j])]
            sai = [j for j in o if o[j] in _TICH_SAI]
            if len(set(o.values())) == 1 or all(map(o_trong, o.values())):
                o = {j: o[j] for j in dam} if len(dam) == 1 else {}                       # "**Đ** | S": chữ đậm là chữ được chọn
            elif len(sai) == 1 and set(o.values()) <= _TICH:
                del o[sai[0]]                                                             # "✓ | ✗": chỉ ✓ là đáp án
        ra |= {j: _dau(o[j], ds[j], r[j]) for j in o}
    return ra


def _cot_ds(so):
    """(hàng tiêu đề, {cột: "Đ" | "S"…, hoặc cột gộp "Đúng/Sai": ""}); không phải bảng Đúng–Sai → (-1, {})."""
    def hop(x, j, cot):
        """Ô dưới cột Đ, cột S để trống hoặc là một dấu đã đánh."""
        o, d, co_y = x[j], cot[j], any(co_nhan(c) or _NHAN_DS_RE.match(c) for c in x)
        if o_trong(o):
            m = _CHU_DS_RE.fullmatch(o)                                                # "S" dưới cột Đ mà hàng ấy không phải một phát biểu: bảng đáp án
            return not (d and m and m.group(1)[0].upper() != d[0].upper()) or any(_NHAN_RE.match(c) and bo_nhan(c).strip() for c in x)
        # dấu lạ ("V", "x (0,25đ)"): hàng ấy là một ý a), b)… và ô bên kia để trống, hoặc cùng một hình ô tích. Số: bảng thống kê; "N | n": bảng so cách viết
        kia = [x[k] for k in cot if k != j and k < len(x)]
        co_y = co_y or not re.search(r'\w', o) and any(map(la_cau, x))                   # "+" cạnh một phát biểu không nhãn
        return o in _TICH or _TICH_DIEM_RE.fullmatch(o) or la_hinh(o) or _chon(o) is not None or not d and bool(_chuoi_dau(o)) or o in ('v', 'V') and set(kia) <= {'x', 'X'} or len(o) < 16 and not re.fullmatch(r'[\d\s.,%/]+', o) and co_y \
            and (all(map(o_trong, kia)) or not re.search(r'\w', o) and set(kia) == {o})
    for i, r in enumerate(so[:3] if sum(map(bool, so[0])) == 1 else so[:2]):            # hai hàng tên cột; ba hàng khi hàng đầu là câu dẫn
        if la_y(r):
            break                                                                     # "1 | A. … | Đ | S": in sẵn để khoanh, không phải tên cột
        cot = {j: m.group(1) for j, c in enumerate(r) for m in [_COT_RE.fullmatch(c)] if m}
        if not cot:
            cot = {j: '' for j, c in enumerate(r) if _COT_GOP_RE.fullmatch(c) or len(c) < 40 and _CO_DS_RE.search(c) and all(j >= len(x) or o_trong(x[j]) for x in so[i + 1:])}
        chu = [w for c in cot for w in re.findall('đúng|sai|đ|s', r[c], re.I)]
        j = min(cot, default=0) + (len(chu) > 0 and chu[0][0] in 'sS') * -1               # tên hai cột dính một ô, hay mất một tên: "Đúng Sai | ", "Đ | ", " | Sai"
        if len(cot) == 1 and len(chu) < 3 and 0 <= j < len(r) - 1 and not (r[j] and r[j + 1]) and any(x[k] in _TICH for x in so[i + 1:] for k in (j + len(chu) // 2, j + 1) if k < len(x)) \
                and all(o_trong(x[k]) and not _CHU_DS_RE.fullmatch(x[k]) or x[k] in _TICH for x in so[i + 1:] for k in (j, j + 1) if k < len(x)):
            dai = len(chu[0]) > 1
            cot = {j: 'Đúng' if dai else 'Đ', j + 1: 'Sai' if dai else 'S'}
        n = max(1, sum(bool(_PHAT_BIEU_RE.fullmatch(c)) for c in r))                   # "Phát biểu | Đ | S | Phát biểu | Đ | S": hai cặp
        if sorted(d[:1].upper() for d in cot.values()) not in (['S'] * n + ['Đ'] * n, ['']) or i and any(o and j not in cot for j, o in enumerate(r)) \
                and any(_CHU_DS_RE.fullmatch(o) or not _TU_TIEU_DE_RE.fullmatch(o) for o in [so[i - 1][j] for j in cot if j < len(so[i - 1])] if o):
            continue                                                                  # "1 | Đ | S | S | Đ", hàng dưới tên cột khác: hàng đáp án
        duoi = [x for x in so[i + 1:] if any(x) and _hoa(x) not in map(_hoa, so[:i + 1])]
        if duoi and all(hop(x, j, cot) for x in duoi for j in cot if j < len(x)):
            return i, cot
    # không có tiêu đề Đ, S mà cạnh các ý a), b)… có một cột ghi Đúng / Sai, hay hai cột "Đ | S", "☑ Đ | ☐ S"
    def la(o):
        o = re.sub(r'\s*\(\s*[\d.,]+\s*(?:đ|điểm)?\s*\)$', '', o)                              # "Đ (0,25đ)"
        return bool(_CHU_DS_RE.fullmatch(o)) or _chon(o) is not None or bool(re.fullmatch(r'\W*(?:đúng|đ)\W+(?:sai|s)\W*', o, re.I))
    than = [x for x in so if la_y(x)]
    if not than and any(map(_PHAT_BIEU_DAU_RE.match, so[0])):
        than = [x for x in so[1:] if any(x)]                                          # phát biểu không đánh chữ cái, cột "Trả lời" ghi Đúng, Sai
    if len(than) > 1 and not any(la(o) for x in than for o in x):
        than = [x for x in so[not la_y(so[0]):] if any(x) and _hoa(x) != _hoa(so[0])]        # ý ngắt sang hàng sau, dấu nằm ở hàng sau
    cot = sorted({j for x in than for j, o in enumerate(x) if la(o)})
    if len(than) > 1 and 0 < len(cot) < 3 and all(o_trong(x[j]) or la(x[j]) for x in than for j in cot if j < len(x)) \
            and (all(la(o) or _TU_TIEU_DE_RE.fullmatch(o) for o in [so[0][j] for j in cot if j < len(so[0])])
                 or len(cot) == 1 and any(la(o) and re.sub(r'\W', '', o) not in 'sS' for o in [x[cot[0]] for x in than if cot[0] < len(x)])):        # "Đánh giá | Đ, S"; "Đơn vị | s", "Kí hiệu | S": không
        chu = [{w[0].upper() for x in than if j < len(x) for w in re.findall('đúng|sai|đ|s', x[j], re.I)} for j in cot]
        if len(cot) == 1 or chu == [{'Đ'}, {'S'}]:
            return -1, dict(zip(cot, ['Đ', 'S'] if len(cot) == 2 else ['']))
    return -1, {}


# ── hàng của bảng ──────────────────────────────────────────────────────────

def la_y(x) -> bool:
    """Hàng của một ý: "a) …", "a", "A. Viên bi lăn đều trên máng ngang"."""
    return any(co_nhan(o) or _NHAN_DS_RE.match(o) and la_cau(bo_nhan(o)) for o in x)


def _hoa(x) -> list:
    return [o.upper() for o in x]


def _dau_cau(o: str) -> str:
    """Chữ trơn, bỏ ngoặc, gạch đầu dòng, để xem câu mở đầu bằng chữ gì."""
    return re.sub(r'^[\s*_("“\-–•]+', '', tron(o))


def thieu_nhan(y) -> bool:
    """Dưới ý cuối còn một câu không nhãn, không phải lời dặn ("(Lấy g = 10 m/s²)"), mà chưa đủ bốn ý: có thể là ý cuối bị rơi nhãn. Hay có
    ý "đ)"."""
    co = [v[1].split('<br>') for v in y if v[0]]
    if any(re.match(r'đ\s*[.)]', _dau_cau(v[1])) for v in y) or len(co) == 3 and any(la_cau(d, True) and not _LOI_DAN_RE.match(_dau_cau(d)) for d in co[-1][1:]):
        return True                                                                   # ba nhãn mà trong ô của ý c) còn một câu nữa
    n = max((i for i, v in enumerate(y) if v[0]), default=len(y))
    return sum(bool(v[0]) for v in y) < 4 and any(not la_hinh(tron(v[1])) and not _LOI_DAN_RE.match(_dau_cau(v[1])) for v in y[n + 1:])


def _la_tieu_de(o: str) -> bool:
    """Tiêu đề, tên nhóm chen giữa các ý: "II. Giai đoạn chậm dần", "2) Vật B", "GIAI ĐOẠN 2", "Vật B:", "II"."""
    o = _dau_cau(o)
    m = re.match(r'(?:\d{1,2}|[IVX]{1,4}|[A-H])\s*[.)/:]\s+(\w)', o)
    return bool(m and m.group(1).isupper() or o[:1].isupper() and o.endswith(':') or re.fullmatch(r'\d\)?(?:\s*(?:→|\$\\(?:to|rightarrow)\$|->)\s*\(?\d\)?)+\s*[:.]?', o) or re.fullmatch(r'(?:I{2,3}|IV|VI{1,3}|IX)\)?\.?', o)) \
        or len(o.split()) > 1 and all(t.isupper() and len(re.findall(r'[^\W\d_₀-₉]', t)) > 1 for t in o.split()[:2])


def _ngat_ten(truoc: str, sau: str) -> bool:
    """Chỗ ngắt nằm giữa một tên riêng, giữa con số và đơn vị: "… quanh Trái | Đất", "… Hồ Chí | Minh", "… tăng thêm 200 | J"."""
    cuoi = ' '.join(tron(truoc).split()[-3:])
    if cuoi[-1:].isdigit() and re.match(r'(?:[AVWJNKCFHTΩ]|°[CF]|[kMGmμµnp]?(?:Hz|Pa|eV|Wb|[WVAJNFΩCHT]))(?![\w₀-₉])', _dau_cau(sau)):
        return True
    return any(m.start() < len(cuoi) < m.end() for m in _TEN_GHEP_RE.finditer(cuoi + ' ' + ' '.join(_dau_cau(sau).split()[:3])))


def _noi_tiep(truoc: str, sau: str, co_cham: bool = False) -> int:
    """`sau` có phải phần còn lại của câu `truoc` bị ngắt dòng, ngắt hàng không. 2: chắc (mở đầu bằng chữ thường, ngắt giữa tên riêng hay giữa số và đơn vị,
    câu trên dừng ở chữ phải có phần sau, dấu chấm của ý nằm ở hàng dưới (co_cham)); 1: có vẻ (mở đầu bằng con số, công thức, kí hiệu, tên riêng: cũng có
    thể là một câu mới); 0: không."""
    sau, truoc = _dau_cau(sau), tron(truoc)
    if not sau or re.match(r'đ\s*[.)]', sau):                                            # "đ) …": ý sau d)
        return 0
    if _CAN_KI_HIEU_RE.search(truoc) and re.match(r"[A-ZĐΔΦΩ]{1,4}[\d₀-₉']*(?![^\W\d_])", sau) \
            or re.search(r'\b(?:như|ở|trong|theo|tại|từ|của|là|và|với|bởi|trên)$', truoc) and re.match(r'(?:hình|bảng|đồ thị|sơ đồ)\s*\d', sau, re.I):
        return 2
    if _la_tieu_de(sau) and not re.search(r'[=+×→–]$', truoc) and not re.search(r'\b(?:định luật|loại|phần|trạng thái|quá trình|giai đoạn|cuộn|vùng|nhóm)$', truoc):
        return 0
    if sau[0].islower() or _HET_CAU_RE.search(truoc):
        return 2 * sau[0].islower()
    if _ngat_ten(truoc, sau) or _TEN_RIENG_RE.match(sau) and (_CAN_TEN_RE.search(truoc) or re.fullmatch(_TEN_RIENG_RE.pattern + r'\W*', sau)) or re.search(r'[\d$]$', truoc) and ' ' not in sau or not _DAN_RE.match(sau) and not _LOI_DAN_RE.match(sau) and (co_cham or _CHUA_HET_RE.search(truoc)):
        return 2
    ten = re.match(r'[^\W\d_₀-₉]{2,} ([^\W\d_₀-₉]{2,})(?!\w)', sau)                       # "Dĩ An lúc 8 giờ"
    return int(not sau[0].isupper() or not _LOI_DAN_RE.match(sau) and bool(_TEN_RIENG_RE.match(sau) or _KI_HIEU_RE.match(sau) or _DON_VI_RE.match(sau) or ten and ten.group(1).istitle()))


def _ghep_dong(dong) -> str:
    """Các dòng của một ý trong ô: câu bị ngắt giữa chừng thì nối liền, dòng riêng ("(lấy g = 10 m/s²)") giữ <br>."""
    ra = ''
    for d in dong:
        ra += (' ' if not bo_nhan(ra).strip() or not re.search(r'[.?!][\W_]*$', tron(ra)) and _noi_tiep(ra, d, tron(dong[-1])[-1:] == '.' and not la_cau(d, True)) else '<br>') * bool(ra) + d
    return ra


def _tach_y_lien(o: str) -> str:
    """"a) …. b) …. c) …. d) …." viết liền một dòng → mỗi ý một dòng: các nhãn nối tiếp nhau, trước mỗi nhãn là một câu đã trọn."""
    m = _NHAN_RE.match(tron(o))
    for n in range(ord(m.group(1)) + 1, ord('i')) if m else ():
        t = re.search(r'(?<=[.;?!])\s+(?=[*_]*\(?' + chr(n) + r'\s*[.)]\s)', o)
        if not t:
            break
        o = o[:t.start()] + '<br>' + o[t.end():]
    return o


def _la_dau(o: str) -> bool:
    """Ô đã đánh dấu, đã ghi Đ / S."""
    return o in _TICH or bool(_CHU_DS_RE.fullmatch(o) or _chon(o) or re.fullmatch(r'[xXvV√]\s*(?:\([^()]{1,12}\))?', o))


def _tach_hang(r) -> list:
    """Bảng không kẻ ngang, mỗi ô gồm nhiều dòng ("a) …<br>b) … | x<br> | <br>x") → mỗi ý một hàng. Ý bắt đầu ở dòng có nhãn; nhãn đứng cột riêng thì canh theo
    dòng, hoặc theo câu khi số câu đúng bằng số nhãn. Dấu đã đánh có thể thẳng dòng hay thẳng ý, lại hay mất dòng trống: chỉ nhận khi đúng một cách canh cho mỗi ý
    một dấu, không chắc thì bỏ dấu chứ không đoán. Không chia được → để nguyên."""
    tho = [[d.strip() for d in re.split(r'<br\s*/?>', c)] if (c or '').strip() else [] for c in r]
    o = [[tron(d) for d in m] for m in tho]
    nhan = [[i for i, d in enumerate(m) if co_nhan(d)] for m in o]
    dai = [j for j, m in enumerate(o) if any('$' in d or len(re.findall(r'[^\W\d_]{2,}', d)) > 1 for d in m if not o_trong(d) and not _la_dau(d))]        # cột chữ
    if not dai or max(map(len, o)) < 2:
        return [r]
    for j, m in enumerate(o):                                                         # "ĐSĐS" cho bốn ý
        if len(m) == 1 and _chuoi_dau(m[0]):
            if len(_chuoi_dau(m[0])) != max(map(len, nhan)):
                return [r]
            tho[j] = o[j] = _chuoi_dau(m[0])
    cot = max(range(len(r)), key=lambda j: len(nhan[j]))
    chu = cot if cot in dai else max(dai, key=lambda j: sum(map(len, o[j])))
    n, ten = len(o[chu]), []                                                          # số dòng chữ; nhãn đứng cột riêng
    if len(nhan[cot]) == 1:
        return [r]                                                                    # cả ô là của một ý
    if len(nhan[cot]) < 2:
        cot, dau = None, list(range(n))                                               # phát biểu không nhãn: chỉ chia khi mỗi dòng được đúng một dấu
    elif cot == chu or len(o[cot]) == n:
        dau = nhan[cot]
    else:
        co = [i for i, d in enumerate(o[chu]) if d]
        for moi in (lambda i, d, t: not _noi_tiep(t, d), lambda i, d, t: _HET_CAU_RE.search(t) and not _dau_cau(d)[:1].islower(), lambda i, d, t: not o[chu][i - 1]):
            dau = [i for k, i in enumerate(co) if not k or moi(i, o[chu][i], o[chu][co[k - 1]]) and not re.fullmatch(r'\(.*\)\W*', o[chu][i])]
            nham = any(i not in dau and o[chu][i][:1] != '(' and _dau_cau(o[chu][i])[:1].isupper() and _MO_DAU_RE.match(_dau_cau(o[chu][i])) for i in co) or o[chu][co[0]].endswith(':')        # nuốt một câu mới; dòng đầu là câu dẫn
            if len(dau) == len(nhan[cot]) and not nham:
                break                                                                 # câu trên chưa trọn; câu trên có dấu chấm; cách nhau một dòng trống
        else:
            return [r]
        ten = [tho[cot][i] for i in nhan[cot]]
    khoi = list(zip(dau, dau[1:] + [n]))
    if dau[0]:                                                                        # câu dẫn đứng trên a) trong cùng ô
        khoi, ten = [(0, dau[0])] + khoi, [''] + ten if ten else []
    k, dan = len(khoi), int(bool(dau[0]))
    ra, o_dau = [[''] * len(r) for _ in khoi], {}
    for j, m in enumerate(tho):
        while len(m) > n and not m[-1]:
            m = m[:-1]
        if j == chu or not any(m):
            continue
        if j == cot and ten:
            for x, t in zip(ra, ten):
                x[j] = t
        elif all(o_trong(d) or _la_dau(d) or _chuoi_dau(d) for d in map(tron, m)):
            o_dau[j] = m
        elif len(m) == n:
            for x, (p, q) in zip(ra, khoi):
                x[j] = ' '.join(filter(None, m[p:q]))
        elif j in dai or len(m) > k:
            return [r]
        elif len(m) == 1 and _STT_RE.fullmatch(tron(m[0])):                             # số câu: đứng trước câu dẫn
            ra[0][j] = m[0]
        else:                                                                         # mức độ, điểm: ghi theo ý
            for x, t in zip(ra[dan * (len(m) <= k - dan):], m):
                x[j] = t
    for x, (p, q) in zip(ra, khoi):
        x[chu] = _ghep_dong([d for d in tho[chu][p:q] if d])

    def theo_dong():
        return {j: ['\n'.join(filter(None, m[p:q])) for p, q in khoi] for j, m in o_dau.items()} if all(len(m) <= n for m in o_dau.values()) else None

    def theo_y():
        cat = {j: m[:max((i for i, d in enumerate(m) if d), default=-1) + 1] for j, m in o_dau.items()}        # bỏ dòng trống thừa ở cuối
        return {j: ([''] * dan + m + [''] * k)[:k] for j, m in cat.items()} if all(len(m) <= k - dan for m in cat.values()) else None

    def dau_moi_y(x) -> int:
        """2: mỗi ý đúng một dấu ("✓ | ✗" là một); 1: có ý chưa có dấu; 0: có ý hai dấu, câu dẫn có dấu."""
        du = 2
        for i in range(k):
            co = [d for v in x.values() for d in map(tron, v[i].split('\n')) if _la_dau(d)]
            if len(co) > (i >= dan) and not (i >= dan and len(set(co)) == len(co) == 2 and set(co) <= _TICH and len(set(co) & _TICH_SAI) == 1):
                return 0
            du = min(du, 1 + (len(co) >= (i >= dan)))
        return du
    thang = all(len(m) == n for m in o_dau.values())                                  # ô dấu có đủ mọi dòng: chắc chắn thẳng dòng
    ro = all(len(m) >= k or not all(m) for m in o_dau.values())                       # ô thiếu dòng mà còn giữ dòng trống: vị trí tin được
    cach = [(dau_moi_y(x), x) for x in (theo_dong(), theo_y()) if x]
    cach = [cach[0][1]] if thang and cach and cach[0][0] else [x for d, x in cach if d == 2] or [x for d, x in cach if d and ro]
    in_san = any([tron(d)[:1].upper() for d in m if d] == ['Đ', 'S'] for m in o_dau.values())        # "Đúng ⏎ Sai" in sẵn để khoanh
    if cot is None and not (o_dau and thang and cach and dau_moi_y(cach[0]) == 2 and not in_san):
        return [r]
    if cach and all(x == cach[0] for x in cach):
        for j, v in cach[0].items():
            for x, d in zip(ra, v):
                x[j] = d
    return ra if tu_cua(r) == tu_cua(c for x in ra for c in x) else [r]


def _noi_manh(rows) -> list:
    """Đuôi của một ý rơi xuống hàng riêng mà chỉ còn một mẩu ("s", "V.", "%", "x", "(2)") → nối ngay vào ý trên: đứng một mình nó giống dấu Đ / S, số câu,
    ô trống. Dấu đã đánh ở hàng ấy đi theo."""
    def la_nhan(n, o) -> bool:
        """"c)" mở đầu một hàng là nhãn khi nối tiếp nhãn trên và hàng có nhãn kế tiếp không phải chính nó; "… bằng 0,8 | c", "… bằng | c. Tần số…" thì không."""
        m = _NHAN_TRO_RE.fullmatch(o) or _NHAN_RE.match(o)
        tren, duoi = next((c for c in reversed(nhan[:n]) if c), ''), next((c for c in nhan[n + 1:] if c), '')
        trong = bool(_NHAN_TRO_RE.fullmatch(o)) and (n + 1 == len(rows) or bool(nhan[n + 1]))        # dưới nó không còn chữ nào của ý ấy
        return bool(m) and not (tren and (duoi == m.group(1) or ord(m.group(1)) != ord(tren) + 1 or trong))
    ra, co_y = [], set()                                                              # co_y: các cột chữ đã gặp một ý có nhãn
    nhan = [next((m.group(1) for o in map(tron, r) for m in [_NHAN_RE.match(o)] if m and bo_nhan(o).strip()), '') for r in rows]
    for n, r in enumerate(rows):
        x = [tron(c) for c in r]
        if ra and sum(map(bool, x)) == 1:                                             # "… thí sinh chọn đúng hoặc | sai:", "… các phát biểu sau | đúng hay sai?"
            j = next(j for j, o in enumerate(x) if o)
            tren = tron(ra[-1][j]) if j < len(ra[-1]) else ''
            if re.fullmatch(r'(?:(?:đúng|sai|hay|hoặc)[\s,/]*)+[.:?…]*', x[j]) and len(tren.split()) > 3 and not _HET_CAU_RE.search(tren) and not _NHAN_RE.match(tren):
                ra[-1] = [c.rstrip() + ' ' + r[j].strip() if k == j else c for k, c in enumerate(ra[-1])]
                continue
        co_y |= {j for j, o in enumerate(x) if co_nhan(o) and bo_nhan(o).strip() or j and _NHAN_TRO_RE.fullmatch(x[j - 1]) and co_chu(o)}
        j = next((j for j, o in enumerate(x) if o), -1)
        if ra and j in co_y and j < len(ra[-1]) and not la_nhan(n, x[j]) and (len(x[j]) < 11 and re.fullmatch(r'\S*[\w%°‰]\S*', x[j]) and not _la_tieu_de(x[j]) or re.match(r'[b-h]\.\s', x[j])) \
                and all(o_trong(o) or _la_dau(o) for o in x[j + 1:]):
            tren = [tron(c) for c in ra[-1]]
            if re.search(r'[^\W\d_]{2}', tren[j]) and co_chu(tren[j]) and not _HET_CAU_RE.search(tren[j]) and not (any(map(_la_dau, x[j + 1:])) and any(map(_la_dau, tren[j + 1:]))):
                ra[-1] = [c.rstrip() + ' ' + r[j].strip() if k == j else r[k] if k > j and k < len(r) and x[k] and not tren[k] else c for k, c in enumerate(ra[-1])]
                continue
        ra.append(r)
    return ra


def _bo_o_lap(so) -> list:
    """Ô gộp mà mỗi ô (gộp ngang), mỗi hàng (gộp dọc) chép lại chữ một lần → chỉ giữ lần đầu."""
    ra = []
    for i, x in enumerate(so):
        lap = [j for j, o in enumerate(x) if co_chu(o)]
        if len(lap) > 1 and lap[-1] - lap[0] < len(lap) and len({x[j] for j in lap}) == 1 and ' ' in x[lap[0]]:
            x = [o if j == lap[0] or j not in lap else '' for j, o in enumerate(x)]
        elif i < 2:                                                                   # "Phát biểu | Điền dấu X… | Điền dấu X…": lời dặn trên cột Đ và cột S
            x = ['' if j and ' ' in o and o == x[j - 1] else o for j, o in enumerate(x)]
        ra.append(['' if i and len(o) > 15 and ' ' in o and o == dict(enumerate(so[i - 1])).get(j) and any(k != j and co_chu(c) and not _NHAN_TRO_RE.fullmatch(c) for k, c in enumerate(x)) else o
                   for j, o in enumerate(x)])
    return ra


def _cau_dan(dau, ds):
    """Hàng tên cột của các phát biểu ("Ý | Nội dung", "Phát biểu | Đ | S", "Phát biểu | Học sinh trả lời") → các cột mang chữ của đề nằm trong hàng ấy
    ("Phát biểu về chuyển động rơi", câu dẫn, "Câu 5", "Giải thích" để học sinh viết). Không phải hàng tên cột → None."""
    if not any(dau) or la_y(dau):
        return None
    def ten_ds(o):                                                                    # "Điểm treo con lắc nằm trong thang máy": câu dẫn, không phải cột Điểm
        cau = _COT_PHU_RE.fullmatch(o) and (o.endswith('.') or len(re.findall(r'[^\W\d_]+', o)) > (5 if re.match('điểm|ghi chú', o, re.I) else 8))
        return _TEN_COT_DS_RE.fullmatch(o) and not cau or _COT_RE.fullmatch(o) or _COT_GOP_RE.fullmatch(o)
    tu = [bool(_TU_TIEU_DE_RE.fullmatch(o) or _PHAT_BIEU_RE.fullmatch(o) or ds and ten_ds(o)) for o in dau]
    # "Ý kiến | Đồng ý | Không đồng ý", "Phát biểu | Lí do", "Nhận định của An | Nhận xét của em": bảng để điền
    if not ds and (all(map(o_trong, dau)) or not all(t or _PHAT_BIEU_DAU_RE.match(o) for t, o in zip(tu, dau)) or sum(bool(_PHAT_BIEU_DAU_RE.match(o)) for o in dau) > 1):
        return None
    return [j for j, t in enumerate(tu) if not t]


def _noi_hang(y) -> list:
    """Hàng không nhãn: số hàng vừa đúng số chữ cái thiếu (a, ?, c) → nhãn bị rơi, điền lại (ở đầu bảng phải có dấu đã đánh mới chắc là một ý);
    phần còn lại của một ý bị ngắt hàng → nối lại. Còn lại là câu dẫn, để riêng."""
    i = 0
    while i < len(y):
        j = next((n for n in range(i, len(y)) if y[n][0]), len(y))
        if i < j < len(y) and ord(y[j][0]) - (ord(y[i - 1][0]) if i else ord('a') - 1) == j - i + 1 and (i or all(v[2] for v in y[:j])):
            for n in range(i, j):
                nhan = chr(ord(y[j][0]) - j + n)
                y[n][:2] = [nhan, nhan + ') ' + y[n][1]]
        i = j + 1
    # nhãn canh giữa một ô cao hai, ba dòng: "Khi vật đi từ biên về vị trí cân" / "a) bằng thì …" → dòng trên nhãn là nửa đầu của ý ấy
    def hoa(v):
        return _dau_cau(bo_nhan(v[1]))[:1].isupper()

    def dau_o(n):
        """Hàng đầu của ô mà nhãn nằm ở hàng n; nhãn đã ở hàng đầu → None."""
        m = n - 1
        while m > 0 and not y[m][0] and not hoa(y[m]) and n - m < 3:
            m -= 1
        dut = any(re.search(r'(?:[.?!…:]|\b(?:khi đó|ta có|sau đây))[\W_]*$', tron(v[1]), re.I) for v in y[max(m, 0):n])        # câu dẫn, không phải nửa đầu của ý
        return m if m >= 0 and not y[m][0] and hoa(y[m]) and not dut else None

    def thuong(v):
        return _dau_cau(bo_nhan(v[1]))[:1].islower()
    tren = [(dau_o(n), n) for n in range(1, len(y)) if y[n][0] and (not hoa(y[n]) or not y[n - 1][0] and _noi_tiep(y[n - 1][1], bo_nhan(y[n][1])))]
    chac = [m is not None for m, n in tren if thuong(y[n])]                            # ý mở đầu bằng chữ thường phải có nửa đầu ở trên; mở đầu bằng số, công thức thì tuỳ
    tren = [(m, n) for m, n in tren if m is not None]
    if tren and all(chac) and (chac or len(tren) > 1) and not (y[0][0] and thuong(y[0])):
        for m, n in reversed(tren):
            cu = y[m:n + 1]
            y[n][1] = y[n][0] + ') ' + ' '.join([v[1] for v in cu[:-1]] + [bo_nhan(y[n][1])])
            y[n][2] = next((v[2] for v in reversed(cu) if v[2]), '')
            y[n][4] = ' '.join(filter(None, [y[n][4]] + [v[4] for v in cu[:-1]]))
            del y[m:n]
    so_y = [v for v in y if v[0]]
    mot_dau = bool(so_y) and not so_y[-1][2] and all(v[2] for v in so_y[:-1]) and sum(bool(v[2]) for v in y[next(i for i, v in enumerate(y) if v is so_y[-1]):]) == 1
    cham = [bool(_HET_CAU_RE.search(tron(v[1]))) for v in y]
    dau_y = [i for i, v in enumerate(y) if v[0]] + [len(y)]                             # hàng đầu của từng ý
    co_cham_y = [any(cham[p:q]) for p, q in zip(dau_y, dau_y[1:])]
    mot_dau_moi_y = all(sum(bool(w[2]) for w in y[p:q]) < 2 for p, q in zip(dau_y, dau_y[1:]))
    dai = [len(re.sub(r'\\[A-Za-z]+|[${}]', '', tron(v[1].split('<br>')[-1]))) for v in y]

    vo_dong = any(i and not v[0] and not cham[i - 1] and _dau_cau(v[1])[:1].islower() for i, v in enumerate(y))        # bảng chép theo từng dòng của trang in

    def roi_nhan(v):
        """Chưa đủ bốn ý mà dưới ý cuối là một câu trọn, không chắc là phần còn lại của ý ấy: có thể là một ý bị rơi nhãn. Các ý trên đều đã đánh
        dấu mà từ ý cuối trở xuống chỉ có một dấu: vẫn là một ý."""
        return len(so_y) < 4 and not (mot_dau and len(so_y) > 1) and ra[-1] is so_y[-1] and la_cau(v[1], True) and _dau_cau(v[1])[:1] != '$' and not _DON_VI_RE.match(_dau_cau(v[1])) and not _dau_cau(v[1])[:1].islower() and not _CHUA_HET_RE.search(tron(ra[-1][1]))
    so_moi_y = all(sum(bool(w[3]) for w in y[p:q]) == 1 for p, q in zip(dau_y, dau_y[1:]))        # số thứ tự có thể nằm cạnh dòng thứ hai của ý

    def xet(i, v) -> str:
        """Hàng không nhãn nằm dưới ý ra[-1]: 'nối' (phần còn lại của ý ấy), 'riêng' (tên nhóm, câu dẫn, lời dặn), '' (không rõ)."""
        tren, sau = ra[-1][1], _dau_cau(v[1])
        la = lambda *m: any(x.match(sau) for x in m)                                    # noqa: E731
        het_cot = dai[i - 1] + 1 + len((v[1].split() or [''])[0]) > .8 * max(dai)          # hàng trên kéo tới hết bề rộng cột
        p, q = max(k for k in dau_y if k <= i), next(k for k in dau_y if k > i)            # các hàng từ nhãn của ý này tới nhãn kế
        cham_ro = 2 * sum(co_cham_y) > len(co_cham_y) and any(cham[i:q]) and sum(bool(w[2]) for w in y[p:q]) < 2 and not la(_MO_DAU_RE)        # quá nửa các ý có dấu chấm, dấu chấm của ý này nằm ở dưới
        if not bo_nhan(tren).strip() or so_moi_y and v[3] and not ra[-1][3]:
            return 'nối'
        muc = _noi_tiep(tren, v[1], het_cot and cham_ro)
        if muc == 1 and v[2] and not ra[-1][2] and mot_dau_moi_y:                      # dấu của ý nằm ở hàng này
            return 'nối'
        if muc == 1 and (sau[0].isupper() and not cham_ro and not (het_cot and vo_dong) or roi_nhan(v) and not cham_ro):
            return ''
        if muc or cham[i - 1] and la(_TIEP_Y_RE) and la_cau(v[1]):                       # "… đẳng áp. | Do đó, nội năng tăng."
            return 'nối'
        if _la_tieu_de(v[1]) or la(_LOI_DAN_RE, _VIEC_RE) or not sau or cham[i - 1] and not la_cau(v[1]):
            return 'riêng'
        if cham[i - 1]:                                                                # một câu trọn dưới ý đã trọn câu: câu thứ hai của ý ấy hay câu dẫn của ý dưới
            return 'riêng' if not sau[0].isupper() or la(_DAN_RE) and not (het_cot and vo_dong) else ''
        return 'riêng' if la(_DAN_RE, _TEN_NHOM_RE, _MO_DAU_RE) else ''

    ra = []
    for i, v in enumerate(y):
        tren, kieu = ra[-1] if ra else None, 'riêng'
        if tren and not (v[0] or len(v) > 5 or v[3] and tren[3] and v[3] != tren[3] or tren[2] and v[2]):        # có nhãn, có số thứ tự hay dấu của riêng nó: đứng riêng
            if tren[0]:
                kieu = xet(i, v)
            elif (len(tren) < 6 if so_y else bool(tren[2]) != bool(v[2])) and _noi_tiep(tren[1], v[1]) > _dau_cau(v[1])[:1].isupper() and not re.search(r'[.?!;…:][\W_]*$', tron(tren[1])):
                kieu = 'nối'                                                          # câu dẫn, câu rơi nhãn bị ngắt thành hai hàng
        if kieu == 'nối':
            tren[1:4] = [tren[1].rstrip() + ' ' + v[1], tren[2] or v[2], tren[3] or v[3]]
            tren[4] = (tren[4] + ' ' + v[4]).strip()
            continue
        v[0] = v[0] or (None if kieu else '')                                          # '': không rõ của ý nào, khi nhập đề thì để nguyên bảng
        ra.append(v)
    return ra


# ── cả bảng ────────────────────────────────────────────────────────────────

def y_dung_sai(rows, phan_ds=None):
    """Các phát biểu của câu Đúng–Sai dựng thành bảng → [[nhãn "a"… hoặc None, chữ gốc (cả nhãn), dấu đã đánh, số câu], …] theo thứ tự ý; bảng khác
    → None. Nhãn None: phát biểu không đánh chữ cái, câu dẫn trong bảng. Các dòng của một ý nối bằng <br>. phan_ds: bảng nằm trong phần Đúng–Sai
    (True), phần khác (False: chỉ nhận bảng có cột Đ, S), không rõ (None: không nhận phiếu để điền "a) Khối lượng (kg) | ")."""
    chia = [_tach_hang([_tach_y_lien(c) for c in r]) for r in rows]
    da_chia = any(len(c) > 1 for c in chia)                                            # bảng không kẻ ngang giữa các ý
    rows = _noi_manh([h for c in chia for h in c])
    so = _bo_o_lap([[tron(c) for c in r] for r in rows])
    for i, x in enumerate(so):                                                        # hàng thiếu ô STT ở đầu: mọi ô lệch một cột
        c = next((j for j, o in enumerate(so[0]) if _PHAT_BIEU_DAU_RE.match(o) or o.lower() == 'nội dung'), 0)
        if i and c and len(x) == len(so[0]) - c and _NHAN_RE.match(x[0]) and bo_nhan(x[0]).strip():
            rows[i], so[i] = [''] * c + list(rows[i]), [''] * c + x
    for i in range(len(so) - 1, 0, -1):                                               # AI chép nhãn của ô gộp vào từng dòng: "a) | Khi khoá K mở…", "a) | động E = 12 V…"
        tren = so[i - 1]
        lap = {j for j, o in enumerate(so[i]) if o and _NHAN_TRO_RE.fullmatch(o) and o == dict(enumerate(tren)).get(j) and all(not c or c == dict(enumerate(tren)).get(k) for k, c in enumerate(so[i][:j]))}
        rows[i], so[i] = (['' if j in lap else c for j, c in enumerate(r)] for r in (rows[i], so[i]))
    i_dau, ds = _cot_ds(so)
    if phan_ds is False and not ds:
        return None
    k = max(i_dau, 0)
    ten = [o or (so[k - 1][j] if k and j < len(so[k - 1]) else '') for j, o in enumerate(so[k])] if i_dau >= 0 else []        # tên các cột, kể cả tiêu đề hai tầng
    if ds and i_dau < 0 and not la_y(so[0]):
        ten = so[0]
    ten_pb = any(_PHAT_BIEU_DAU_RE.match(o) for x in so[:k + 1] for o in x)
    bo = {i for i, x in enumerate(so) if not any(re.search(r'\w', o) or o in _TICH or co_chu(o) for o in x)}
    dau_bang = []                                                                     # chữ của đề nằm ở hàng tên cột
    for i in range(k + 1 if len(so) > k + 1 else 0):
        dan = _cau_dan(so[i], ds)
        if dan is not None:
            dan = [j for j in dan if j not in ds or i != max(i_dau, 0) or re.match(r'\w{1,2}\s*[.)]\s*\w', so[i][j]) or la_cau(so[i][j]) and not (_LENH_RE.match(so[i][j]) or _CO_DS_RE.search(so[i][j]))]        # tên lạ của cột Đ / S ("Đánh giá"): bỏ
            dau_bang += [[None, '<br>'.join(d for d in dong_trong_o(rows[i][j], True) if not _PHAT_BIEU_RE.fullmatch(tron(d))), '', ''] for j in dan]
            bo |= {n for n, x in enumerate(so) if _hoa(x) == _hoa(so[i])}                    # cả khi lặp lại ở đầu trang sau
    than = [(r, x) for i, (r, x) in enumerate(zip(rows, so)) if i not in bo]
    for j in range(1, len(ten)) if ds else ():                                        # AI chẻ một phát biểu sang cột không tên bên cạnh
        if not ten[j] and j not in ds:
            than = [([*r[:j - 1], r[j - 1] + ' ' + r[j], '', *r[j + 1:]], [*x[:j - 1], x[j - 1] + ' ' + x[j], '', *x[j + 1:]])
                    if j < len(x) and co_nhan(x[j - 1]) and not _NHAN_TRO_RE.fullmatch(x[j - 1]) and co_chu(x[j]) and not la_y([x[j]]) else (r, x) for r, x in than]
    phu = {j for j, o in enumerate(ten) if _COT_PHU_RE.fullmatch(o)
           and not any(j < len(x) and co_nhan(x[j]) for _, x in than) and not (o[:4].lower() == 'điểm' and any(re.search(r'[^\W\d_]{3}', re.sub('(?i)điểm', '', x[j])) for _, x in than if j < len(x)))}        # "Điểm chuẩn của lớp | hai mươi lăm": chữ của đề
    chuoi = ''.join(m.group(1).lower() for _, x in than for m in [next(filter(None, map(_NHAN_DS_RE.match, x)), None)] if m)
    nhan_re = _NHAN_DS_RE if ds and len(chuoi) > 1 and (chuoi in 'abcdefgh' or re.fullmatch('(?:abc?d?)+', chuoi)) else _NHAN_RE
    tich = set() if ds else {j for _, x in than for j, o in enumerate(x) if o in _TICH}        # đã tích mà không có tiêu đề: chép cả ô trống, không thì mất chỗ đã tích
    c_pb = next((j for j, o in enumerate(ten) if _PHAT_BIEU_DAU_RE.match(o) or o.lower() == 'nội dung'), 0)
    if tich and not ten:
        phu |= {j for j in range(max(map(len, so))) for v in [[x[j] for _, x in than if j < len(x) and x[j]]] if v and all(map(_MUC_RE.fullmatch, v))}
    thuong = any(co_nhan(o) for _, x in than for o in x)                              # nhãn viết thường: "A." đứng một mình là ampe
    y, tro, so_tt = [], '', []
    for h, (r, x) in enumerate(than):
        chu = [j for j, o in enumerate(x) if j not in ds and j not in phu and co_chu(o)]
        duoi_co_nhan = any(co_nhan(o) or _NHAN_TRO_RE.fullmatch(o) for _, t in than[h + 1:h + 2] for o in t)
        m = _SO_NHAN_RE.fullmatch(x[chu[0]]) if ds and len(chu) > 1 else None
        trung = bool(m) and any(t.group(1).lower() == m.group(2).lower() for t in [nhan_re.match(x[chu[1]])] if t)        # "1a | a) phát biểu"
        if m and not trung:                                                           # "1a | phát biểu"
            r, x = [[m.group(2).lower() + ')' if j == chu[0] else o for j, o in enumerate(v)] for v in (r, x)]
        so_cau = m.group(1) if m else x[chu[0]] if len(chu) > 1 and _STT_RE.fullmatch(x[chu[0]]) else ''
        stt = bool(so_cau) and not re.search('câu', so_cau + dict(enumerate(ten)).get(chu[0], ''), re.I)        # cột STT, không phải số câu
        chu = chu[bool(so_cau and (not m or trung)):]
        if not chu:
            if y and y[-1][0] and not any(co_chu(o) or _la_dau(o) for j, o in enumerate(x) if j not in phu) and any(j < len(x) and co_chu(x[j]) for j in phu):
                y[-1][4] = ' '.join(filter(None, [y[-1][4]] + [f'({x[j]})' for j in sorted(phu) if j < len(x) and co_chu(x[j])]))        # "Thông | hiểu": đuôi của ô mức độ
                continue
            d = ' '.join(filter(None, _dau_hang(x, r, ds).values())) if ds and y and y[-1][0] and not y[-1][2] else ''
            if not d:
                return None                                                           # hàng chỉ có Đ, S: bảng đáp án
            y[-1][2] = d                                                              # dấu của ý trên nằm ở hàng riêng
            continue
        dau, dan, muc, cho = len(y), [], {}, -1                                       # dan: từng ô chữ có mở đầu bằng nhãn không; cho: ô vừa rồi chỉ có nhãn
        nhieu = set()                                                                 # ô có nhiều ý
        for j in chu:
            truoc_o = len(y)
            t = _NHAN_TRO_RE.fullmatch(x[j] if thuong or not ds else x[j].lower())
            if la_hinh(x[j]) and len(y) > dau:
                y[-1][1] = (y[-1][1] + ' ' + x[j]).strip()
                cho = -1
            elif t:
                if cho >= 0:
                    return None                                                       # "a) | b) | c) | d)": hàng nhãn của bảng đáp án
                y.append([t.group(1), t.group(1) + ') ', '', so_cau if len(y) == dau else '', ''])
                dan.append(True)
                tro += x[j] if len(x[j]) == 1 else ''
                cho = j
            elif cho >= 0:
                if any(cho < i < j for i in ds) and not _PHAT_BIEU_RE.fullmatch(dict(enumerate(ten)).get(j, '')):
                    return None                                                       # "a) | Đúng | Vì …": bảng giải thích
                y[-1][1] += _ghep_dong(dong_trong_o(r[j], True))
                cho = -1
            else:
                hoa = None                                                            # nhãn trong ô viết hoa hay thường
                cac_dong = dong_trong_o(r[j], True)
                for i, d in enumerate(cac_dong):
                    m = nhan_re.match(tron(d))
                    if m and (m.group(1).isupper() and thuong or i and (hoa not in (None, m.group(1).isupper()) or not bo_nhan(d).strip())):
                        m = None                                                      # "… là 0,5 ⏎ A.": đơn vị, không phải nhãn
                    hoa = m.group(1).isupper() if m else hoa
                    dan_giua = i and not m and (any(nhan_re.match(tron(c)) for c in cac_dong[i + 1:]) or duoi_co_nhan and (da_chia or tron(d)[-1:] == ':')) and _dau_cau(d)[:1].isupper() \
                        and (_la_tieu_de(d) or _HET_CAU_RE.search(tron(y[-1][1])) and la_cau(d) and (_VIEC_RE.match(_dau_cau(d)) or _DAN_RE.match(_dau_cau(d)) and not _TIEP_Y_RE.match(_dau_cau(d))))
                    if m or not i or dan_giua:
                        y.append([m and m.group(1).lower(), d, '', so_cau if len(y) == dau else '', ''])
                        dan += [bool(m)] * (not i)
                    else:
                        y[-1][1] = _ghep_dong([y[-1][1], d])
            muc[j] = len(y) - 1
            nhieu |= {len(y) - 1} if sum(bool(v[0]) for v in y[truoc_o:]) > 1 else set()
        nhan = [v[0] for v in y[dau:] if v[0]]
        if nhan and not y[dau][0] and muc.get(chu[0]) == dau:
            y[dau].append('cùng hàng với một ý')                                      # tên nhóm, câu dẫn: không phải phần còn lại của ý trên
        so_tt += [v for v in y[dau:] if stt]
        khoanh = [_CHU_DS_RE.fullmatch(o).group(1)[0].upper() for j, o in enumerate(x) if j not in ds and _CHU_DS_RE.fullmatch(o)]
        cot_dan = bool(ds) and (nhan[:1] == ['a'] or not any(v[0] for v in y[:dau]) or any(any(map(co_nhan, o)) and not co_chu(dict(enumerate(o)).get(chu[0], '')) for _, o in than))    # "Câu hỏi | Phát biểu | Đ | S": câu dẫn ở cột đầu, ngang ý thứ nhất
        dan_pb = ds and len(chu) == 2 and chu[1] == c_pb and _TEN_COT_DS_RE.fullmatch(ten[chu[0]])        # "Câu hỏi | Ý kiến | Đ | S", không nhãn
        if len(dan) > 1 and not all(dan[cot_dan:]) and not dan_pb or len(set(nhan)) < len(nhan) or khoanh and khoanh != ['Đ', 'S'] * len(nhan):
            return None                                                               # chữ thật ở cột thứ hai; hai danh sách a) b) cạnh nhau; Đ, S ở nhiều cột: bảng đáp án
        co_tich = any(j < len(x) and x[j] in _TICH for j in tich)
        danh = _dau_hang(x, r, ds) if ds else {} if not co_tich else {j: '☐' if o not in _TICH else '☒' if o in _TICH_SAI else o for j in tich for o in [x[j] if j < len(x) else '']}
        truoc = any(j < chu[0] for j in ds or tich)                                   # cột đánh dấu đứng trước phát biểu
        for j in sorted(phu | set(ds) | tich):
            i = muc[next((i for i in chu if i > j), chu[-1]) if truoc else max([i for i in chu if i < j] or chu[:1])]
            v = y[i] if y[i][0] else next((v for v in y[dau:] if v[0]), y[-1 if dan_pb else i])           # dấu là của ý, không phải của câu dẫn cùng hàng
            if j in phu or j in ds and j < len(x) and la_hinh(x[j]):
                if j in phu:
                    v[4] = (v[4] + (f' ({x[j]})' if j < len(x) and co_chu(x[j]) else '')).strip()
                else:
                    v[1] += ' ' + x[j]
            elif j not in muc and (i not in nhieu or _chuoi_dau(danh.get(j, ''))):       # một dấu cho cả ô nhiều ý: không biết của ý nào
                v[2] = (v[2] + ' ' + danh.get(j, '')).strip()
    y = _noi_hang(y)
    for v in y:
        v[4] = v[4].replace(') (', ' ') if len(phu) == 1 else v[4]
        if tich and not v[2] and (v[0] or not any(w[0] for w in y)):
            v[2] = ' '.join('☐' for _ in tich)
    trong = sum(bool(v[0]) and not bo_nhan(v[1]).strip() for v in y)
    if trong and (not ds or 2 * trong >= sum(bool(v[0]) for v in y)):
        return None                                                                   # "a) | Đúng": bảng đáp án. Vài ý trống: hình, công thức của ý bị rơi
    for v in y:
        v[1:] = [(v[1] + ' ' + v[4]).strip() if v[4] else v[1], *v[2:4]]
    if not y:
        return None
    if ds and not any(v[0] for v in y) and not any(la_cau(v[1], ten_pb) or ten_pb and re.fullmatch(r'(?!(?:câu|ý|bạn|em|nhóm|tổ|phát|nhận|mệnh)\b)[^\W\d_]{2,} [^\W\d_]{2,}\.?', tron(v[1]), re.I) and not tron(v[1]).istitle() for v in y):
        return None                                                                   # "Câu 1 | ☐ | ☐", "Bạn An | x |": phiếu trả lời, bảng ghi điểm
    if phan_ds is None and not ds and not tich and not ten_pb and not any(_COT_RE.fullmatch(o) or _COT_GOP_RE.fullmatch(o) for o in so[0]):
        trong = [j for j in range(max(map(len, so))) if not any(j < len(x) and co_chu(x[j]) for _, x in than)]
        tich_trong = any(j < len(x) and re.fullmatch('[' + _O_TICH + r'\s]+', x[j]) for x in so for j in trong)
        ghi = bool(trong) and any(re.fullmatch(r'(?:bảng|phiếu)(?: [^\W_]+){1,7}', o, re.I) for o in so[0])        # hàng tên bảng: "BẢNG GHI KẾT QUẢ"
        cham = sum(bool(re.fullmatch(r'[\s.…_]*(?:…|\.{3}|_{3})[\s.…_]*', o)) for x in so for o in x) > 1
        cot_ghi = not tich_trong and not any(map(co_nhan, so[0])) and any(j < len(so[0]) and so[0][j] for j in trong)
        loi = [tron(bo_nhan(v[1])) for v in y if v[0]]                                # các ý đều là câu trọn, quá nửa có dấu chấm: vẫn là phát biểu
        cau = all(la_cau(o) and not _LENH_RE.match(o) and o[-1:] not in '?)' for o in loi) \
            and (2 * sum(o[-1:] == '.' for o in loi) >= len(loi) or not cham and all(re.fullmatch('trả lời|đáp án', so[0][j], re.I) for j in trong if j < len(so[0]) and so[0][j]))
        if ghi or (cham or cot_ghi) and not cau:
            return None                                                               # "Nội dung | Kết quả", cột sau để trống cho học sinh ghi
    if tu_cua(o for _, x in than for o in x) - tu_cua(o for v in y for o in v[1:]):
        return None                                                                   # bảng méo, còn chữ không biết đặt vào đâu: để nguyên, không được rơi
    y = dau_bang + y
    nhan = [v[0] for v in y if v[0]]
    if not ds and len(nhan) < (1 if len(rows) == 1 and any(map(o_trong, so[0])) else 2):
        return None
    if not ds and not any(co_loi(v[1]) for v in y if v[0]) and (any(v[3] for v in y) or any(re.fullmatch('đáp án|đáp số|kết quả|trả lời', o, re.I) for o in so[0])):
        return None                                                                   # "1 | a) Đ; b) S", "2 | a) 5 N", "a) | 10 m/s": bảng đáp án
    if tro and not ds and (not re.fullmatch('(?:abc?d?(?:efg?h?)?|bcd?|cd|acbd)+', tro) or not bo and max(map(len, so)) < 3):
        return None                                                                   # "a | gia tốc": bảng kí hiệu
    so_y = [v[3] for v in y if v[0]]
    tung_y = len(nhan) > 1 and all(so_y) and len(set(so_y)) == len(so_y) == len(set(nhan)) and not re.search('câu', ''.join(so_y), re.I)        # "1 | a) …", "2 | b) …": số thứ tự của ý
    lien = [v for u, v in zip(y, y[1:]) if u[3] and v[3] and int(re.search(r'\d+', v[3]).group()) == int(re.search(r'\d+', u[3]).group()) + 1]
    for v in y if nhan and (len({v[3] for v in y if v[3]}) < 2 or tung_y) else so_tt if len(set(nhan)) == len(nhan) else []:
        v[3] = '' if v[0] or (v in lien if tung_y else v not in so_tt) else v[3]                                 # cột "Câu" chỉ có một số, cột STT cạnh các nhãn khác nhau: thừa
    if len(set(nhan)) == len(nhan):                                                   # lưới xếp theo cột: a) c) trên b) d)
        xep = iter(sorted((v for v in y if v[0]), key=lambda v: v[0]))
        y = [next(xep) if v[0] else v for v in y]
    return y


def _kem_dau(chu: str, dau: str) -> str:
    """Dấu đứng ngay sau lời của ý, trước những dòng chú trong ngoặc ở dưới ("(Lấy g = 10 m/s²)")."""
    m = re.search(r'(?:<br>\s*[*_]*\((?:[^()]|\([^()]*\))*\)[\s.*_]*)+$', chu) if dau else None
    return f'{chu[:m.start()]} {dau}{chu[m.start():]}' if m else f'{chu} {dau}'


def dong_cua_y(y) -> list:
    """Kết quả của y_dung_sai → các dòng chữ để in."""
    return [re.sub(r'^([\s*_(]*[a-hA-H]\s*)\\(?=[.)])', r'\1', d) for _, chu, dau, so_cau in y for d in dong_trong_o(f'{so_cau} {_kem_dau(chu.strip(), dau)}'.strip(), True)]
