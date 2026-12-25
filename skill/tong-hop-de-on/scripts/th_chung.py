# -*- coding: utf-8 -*-
"""Phần dùng chung của skill tổng hợp đề ôn: đọc / ghi file, hằng số, tìm bộ máy, và CHUẨN HOÁ CÂU để so
trùng. Chỉ dùng thư viện chuẩn (so hình cần Pillow) — chạy được cả ở nơi không có app.

Thư mục việc (một bộ đề = một thư mục):
    nguon.json                danh mục nguồn          (th_doc.py ghi)
    N1/ …                     ảnh trang, lớp chữ, hình, bản nháp của nguồn N1   (th_doc.py ghi)
    kho/N1.json               kho câu của nguồn N1    (Claude chép từ ảnh trang)
    phan-loai.json            chủ đề con, dạng, mức độ đề xuất (Claude)
    quyet-dinh.json           Thầy quyết các cặp nghi trùng
    ma-tran.json              yêu cầu của bộ đề
    kho.json · loc.json · chon.json · duyet.json     (script ghi)
    giai.json                 đáp án, lời giải, phép kiểm (Claude)
    tai-lieu.json             đầu vào của tl_dung.py  (th_xuat.py ghi)
"""
import glob
import json
import os
import re
import sys
import unicodedata
from collections import Counter
from difflib import SequenceMatcher

MUC = ('NB', 'TH', 'VD', 'VDC')
LOAI = ('trac_nghiem', 'dung_sai', 'tra_loi_ngan', 'tu_luan')
TEN_LOAI = {'trac_nghiem': 'Trắc nghiệm', 'dung_sai': 'Đúng – sai', 'tra_loi_ngan': 'Trả lời ngắn', 'tu_luan': 'Tự luận'}
VIET_TAT = {'trac_nghiem': 'TN', 'dung_sai': 'Đ-S', 'tra_loi_ngan': 'TLN', 'tu_luan': 'TL'}
SOAN_MOI = 'SM'                     # mã nguồn của câu soạn mới (chỉ khi Thầy cho phép)
DAY = os.path.dirname(os.path.abspath(__file__))


def utf8():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding='utf-8')
        except Exception:
            pass


def nfc(s) -> str:
    return unicodedata.normalize('NFC', str(s or ''))


def doc_json(duong, mac_dinh=None):
    if not os.path.isfile(duong):
        return mac_dinh
    try:
        with open(duong, encoding='utf-8-sig') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise SystemExit(f'JSON hỏng: {duong}, dòng {e.lineno}, cột {e.colno}: {e.msg}\n'
                         r'  (hay gặp: LaTeX viết một dấu gạch chéo — trong JSON phải là \\frac, \\omega)')


def ghi_json(duong, x):
    os.makedirs(os.path.dirname(os.path.abspath(duong)), exist_ok=True)
    with open(duong, 'w', encoding='utf-8') as f:
        json.dump(x, f, ensure_ascii=False, indent=1)
        f.write('\n')


def ghi_chu(duong, s):
    os.makedirs(os.path.dirname(os.path.abspath(duong)), exist_ok=True)
    with open(duong, 'w', encoding='utf-8') as f:
        f.write(s)


def tim_cong_cu() -> str:
    """Thư mục scripts/ của skill tai-lieu-bai-tap-cong-cu (có tl_nap.py, tl_dung.py)."""
    nha = os.path.expanduser('~')
    ung = [os.environ.get('TL_CONG_CU', ''),
           os.path.join(DAY, '..', '..', 'tai-lieu-bai-tap-cong-cu', 'scripts')]
    def gio(d):                      # máy còn giữ bản cài cũ bên cạnh bản mới: bản có tl_dung.py mới hơn đứng trước
        try:
            return os.path.getmtime(os.path.join(d, 'tl_dung.py'))
        except OSError:
            return 0
    for mau in (os.path.join(nha, 'web soan tai lieu', 'vatly-app', 'skill', 'tai-lieu-bai-tap-cong-cu', 'scripts'),
                os.path.join(nha, '.claude', '**', 'tai-lieu-bai-tap-cong-cu', 'scripts'),
                '/mnt/skills/**/tai-lieu-bai-tap-cong-cu/scripts'):
        ung += sorted(sorted(glob.glob(mau, recursive=True)), key=gio, reverse=True) if '*' in mau else [mau]
    for d in ung:
        if d and os.path.isfile(os.path.join(d, 'tl_nap.py')):
            return os.path.abspath(d)
    return ''


def nap_app():
    """Đưa vatly-app vào sys.path để gọi core/ (cắt hình, nhận câu ghép). → thư mục app hoặc '' khi không có."""
    cc = tim_cong_cu()
    if not cc:
        return ''
    sys.path.insert(0, cc)
    import tl_nap
    app = tl_nap.tim_app()
    if app and app not in sys.path:
        sys.path.insert(0, app)
    return app or ''


# ── CHUẨN HOÁ ĐỂ SO TRÙNG ─────────────────────────────────────────────────────────────────────────
_THANH = {'\u0300', '\u0301', '\u0303', '\u0309', '\u0323'}              # huyền sắc ngã hỏi nặng
_HY_LAP = {'alpha': 'α', 'beta': 'β', 'gamma': 'γ', 'delta': 'δ', 'Delta': 'Δ', 'epsilon': 'ε', 'varepsilon': 'ε',
           'eta': 'η', 'theta': 'θ', 'lambda': 'λ', 'mu': 'μ', 'nu': 'ν', 'xi': 'ξ', 'pi': 'π', 'rho': 'ρ', 'sigma': 'σ',
           'tau': 'τ', 'phi': 'φ', 'varphi': 'φ', 'Phi': 'Φ', 'psi': 'ψ', 'omega': 'ω', 'Omega': 'Ω', 'ell': 'l',
           'le': '≤', 'leq': '≤', 'ge': '≥', 'geq': '≥', 'ne': '≠', 'neq': '≠', 'approx': '≈', 'pm': '±', 'infty': '∞',
           'circ': '°', 'cdot': '.', 'times': '.', 'to': '→', 'rightarrow': '→', 'Rightarrow': '→'}
_MU = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻', '0123456789+-')
_CHI_SO = str.maketrans('₀₁₂₃₄₅₆₇₈₉', '0123456789')
_DON_VI = r'(?:cm|mm|km|m|s|rad|Hz|kg|g|N|J|W)'
# Từ KHÔNG làm đổi nghĩa câu hỏi: khác nhau ở các từ này vẫn coi là cùng một câu. Từ nào không có ở đây
# mà lệch nhau thì script không bao giờ tự kết luận trùng.
VO_HAI = set('''một vật nhỏ chất điểm của là có với theo thì được bằng ở trên trục ox dọc thẳng quỹ đạo hãy tính xác định
tìm giá trị cho biết lấy này đó các những trong khi lúc vào tại và nào sau đây dưới dưới hình bên vẽ như làm tròn kết quả
đến hàng chữ số thập phân phần mười trăm đơn vị nguyên dao động điều hoà phương trình gốc đo giây s cm t x bao nhiêu
ta người đang đã sẽ mà rằng nhau về ra từ để do vậy câu hỏi thực hiện xét chọn phát biểu mô tả dạng
gồm hoặc hay lần lượt tương ứng dùng phép đường mệnh đề nhận xét kết luận khoảng tức cả mỗi mọi thấy
nằm phải đâu bởi trị nó chúng giữa centimet milimet mét'''.split()) | {'/', '=', '^', '°'}
# Từ chỉ kiểu hỏi: tính là khác nghĩa ("đúng" ≠ "sai"), nhưng tự nó không nói câu hỏi về cái gì
KIEU_HOI = {'đúng', 'sai', 'không', 'nói', 'chính', 'phù', 'hợp', 'nhất', 'về'}


def _quy_thanh(tu: str) -> str:
    """hoà = hòa, kì = kỳ, lí = lý: đưa dấu thanh về cuối từ, y cuối từ → i."""
    d = unicodedata.normalize('NFD', tu)
    goc = unicodedata.normalize('NFC', ''.join(c for c in d if c not in _THANH))
    thanh = ''.join(c for c in d if c in _THANH)
    if len(goc) >= 2 and goc[-1] == 'y' and goc[-2] in 'hklmstbv':
        goc = goc[:-1] + 'i'
    return goc + thanh


VO_HAI = {_quy_thanh(t) for t in VO_HAI}
KIEU_HOI = {_quy_thanh(t) for t in KIEU_HOI}


def _nhom(s: str, i: int):
    """Nội dung trong {…} bắt đầu ở s[i] == '{' → (nội dung, vị trí sau '}')."""
    sau, bat = 0, i
    for k in range(i, len(s)):
        if s[k] == '{':
            sau += 1
        elif s[k] == '}':
            sau -= 1
            if sau == 0:
                return s[bat + 1:k], k + 1
    return s[bat + 1:], len(s)


def bo_latex(s: str) -> str:
    """LaTeX / Unicode → một dạng chữ thường để SO (không dùng để in)."""
    s = nfc(s).replace('−', '-').replace('–', '-').replace('—', '-').replace('⋅', '.').replace('×', '.').replace('·', '.')
    s = unicodedata.normalize('NFC', ''.join(unicodedata.normalize('NFKC', c) if '\U0001D400' <= c <= '\U0001D7FF' else c for c in s))
    s = re.sub(r'\\(?:left|right|big|Big|displaystyle|limits)\b', '', s)
    s = re.sub(r'\\[,;:! ]|~|\\q?quad\b|\u2061', ' ', s)
    for _ in range(20):                                           # \frac{a}{b} → a/b, lồng nhau vẫn đúng
        m = re.search(r'\\[dt]?frac\s*(?=\{)', s)
        if not m:
            break
        a, i = _nhom(s, m.end())
        while i < len(s) and s[i] == ' ':
            i += 1
        b, j = _nhom(s, i) if i < len(s) and s[i] == '{' else (s[i:i + 1], i + 1)
        s = s[:m.start()] + f' {a}/{b} ' + s[j:]
    s = re.sub(r'\\sqrt\b', '√', s)
    s = re.sub(r'\\(?:text|mathrm|mathbf|mathit|mathcal|operatorname|vec|overrightarrow|overline)\b', ' ', s)
    s = re.sub(r'\\([A-Za-z]+)', lambda m: ' ' + _HY_LAP.get(m.group(1), m.group(1)) + ' ', s)
    s = re.sub(r'[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻]+', lambda m: '^' + m.group(0).translate(_MU), s).translate(_CHI_SO)
    s = re.sub(r'\^\s*\{?\s*°\s*\}?', '°', s)
    s = re.sub(r'(?<=\d),(?=\d)', '.', s)                         # 0,5 = 0.5
    return re.sub(r'[{}$*_\\]', ' ', s)


_TAG = re.compile(r'^\s*(?:(?:\[[^\]]{1,20}\]|\([^)]{0,18}(?:SBT|SGK|KNTT|CTST|CD|THPT|ĐH|CĐ)[^)]{0,18}\))\s*[:.]?\s*)+')
_TOK = re.compile(r'\d+(?:\.\d+)?|[Α-Ωα-ω]|[^\W\d_]+|[=+\-/^<>≤≥≠≈±√°→∞]')
_HAM = re.compile(r'(?<=[^\W_])(?=(?:cos|sin|tan|cot)(?![a-zà-ỹ]))|(?<=cos)(?=[^\W\d_])|(?<=sin)(?=[^\W\d_])', re.I)


_DE_DOC = {}


def tach_token(s: str) -> list:
    """Chuỗi → danh sách token chuẩn hoá. Số giữ nguyên giá trị; chữ cái đơn giữ hoa/thường (A ≠ a)."""
    s = bo_latex(_TAG.sub('', nfc(s)))
    s = _HAM.sub(' ', s)
    s = re.sub(rf'(?<=\d)(?={_DON_VI}\b)', ' ', s)
    ra = []
    for t in _TOK.findall(s):
        if t[0].isdigit():
            ra.append(re.sub(r'\.0+$', '', t))
        elif len(t) == 1:
            ra.append(t)
        else:
            q = _quy_thanh(t.lower())
            _DE_DOC.setdefault(q, t.lower())
            ra.append(q)
    # "li độ - thời gian": gạch nối giữa hai chữ, không phải dấu trừ
    return [t for i, t in enumerate(ra) if t != '-' or not (0 < i < len(ra) - 1 and _la_chu(ra[i - 1]) and _la_chu(ra[i + 1]))]


def de_doc(ds) -> str:
    """Danh sách token → chữ cho người đọc (token đã quy dấu thanh về cuối từ)."""
    return ' '.join(_DE_DOC.get(t, t) for t in ds)


def la_so(t: str) -> bool:
    return t[:1].isdigit()


def _la_chu(t: str) -> bool:
    return len(t) > 1 and t[0].isalpha() and t not in ('cos', 'sin', 'tan', 'cm', 'rad', 'Hz')


def van_tay(cau: dict, pho_bien=frozenset()) -> dict:
    """Phần của một câu dùng để so. Câu ghép tính cả dữ liệu chung của nhóm (đã trải ở kho.json).
    pho_bien: từ có ở quá nửa số câu trong kho ("dao động điều hoà" ở chủ đề dao động) — coi như từ vô hại."""
    de = tach_token((cau.get('du_lieu_chung') or '') + ' ' + (cau.get('de') or ''))
    muc = [re.sub(r'^\s*[A-Da-d]\s*[.)]\s*', '', nfc(x)) for x in (cau.get('phuong_an') or cau.get('y') or [])]
    muc = [tach_token(re.sub(r'^\s*\$?\s*[A-Za-z](?:_\{?\w+\}?)?\s*=\s*', '$' if '$' in x[:3] else '', x)
                      if cau.get('phuong_an') else x) for x in muc]
    if cau.get('loai') == 'dung_sai':               # "Xét tính đúng, sai của các nhận định sau": câu nào cũng có
        de = [t for t in de if t not in (_quy_thanh('đúng'), 'sai')]
    nghia = Counter(t for t in de if not la_so(t) and t not in VO_HAI and t not in pho_bien)
    return {'loai': cau.get('loai'), 'tok': de, 'thu_tu': [t for t in de if t in nghia and t not in KIEU_HOI], 'so': Counter(t for t in de if la_so(t)), 'nghia': nghia,
            'rieng': Counter({t: n for t, n in nghia.items() if t not in KIEU_HOI}),
            'muc': [' '.join(x) for x in muc],
            'hinh': (cau.get('hinh_chung') or []) + (cau.get('hinh') or []) + [a for b in cau.get('hinh_phuong_an') or [] for a in b]}


def tu_pho_bien(ds_cau: list, nguong: float = 0.5) -> frozenset:
    """Từ xuất hiện ở ≥ nửa số câu. Kho dưới 20 câu: không đủ để kết luận → rỗng."""
    if len(ds_cau) < 20:
        return frozenset()
    dem = Counter()
    for c in ds_cau:
        dem.update({t for t in tach_token((c.get('du_lieu_chung') or '') + ' ' + (c.get('de') or '')) if len(t) > 1 and not la_so(t)})
    return frozenset(t for t, n in dem.items() if n >= nguong * len(ds_cau) and t not in KIEU_HOI)


def _jac(a: Counter, b: Counter) -> float:
    hop = sum((a | b).values())
    return sum((a & b).values()) / hop if hop else 1.0


def giong_chuoi(a: list, b: list) -> float:
    if not a and not b:
        return 1.0
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


def lech(a: Counter, b: Counter) -> tuple:
    return sorted((a - b).elements()), sorted((b - a).elements())


# ── SO HÌNH ───────────────────────────────────────────────────────────────────────────────────────
def dac_hinh(duong: str):
    """Hình → lưới 32×32 độ đậm nét (đã xén lề trắng). None nếu không mở được."""
    try:
        from PIL import Image, ImageChops, ImageFilter
        im = Image.open(duong).convert('L')
        hop = ImageChops.invert(im).point(lambda v: 255 if v > 60 else 0).getbbox()
        if hop:
            im = im.crop(hop)
        ti_le = im.width / max(1, im.height)
        im = ImageChops.invert(im).filter(ImageFilter.GaussianBlur(max(1, im.width // 100))).resize((32, 32))
        return ti_le, [v / 255 for v in im.getdata()]
    except Exception:
        return None


def giong_hinh(a: str, b: str) -> float:
    """0…1: tương quan nét vẽ của hai hình. Khác tỉ lệ khung quá 25 % → 0."""
    x, y = dac_hinh(a), dac_hinh(b)
    if not x or not y or max(x[0], y[0]) / max(1e-6, min(x[0], y[0])) > 1.25:
        return 0.0
    n = len(x[1])
    ma, mb = sum(x[1]) / n, sum(y[1]) / n
    tu = sum((p - ma) * (q - mb) for p, q in zip(x[1], y[1]))
    mau = (sum((p - ma) ** 2 for p in x[1]) * sum((q - mb) ** 2 for q in y[1])) ** 0.5
    return max(0.0, tu / mau) if mau else 0.0
