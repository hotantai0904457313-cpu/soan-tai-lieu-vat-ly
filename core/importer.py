"""
Import PDF / Word → Document model.
Pipeline DOCX: Pandoc → Markdown (LaTeX $...$) → Gemini text → JSON  (công thức giữ nguyên 100%)
Pipeline PDF: Gemini Vision → JSON
Fallback: regex parser thông thường
"""
from core.chu_viet import nfc
import os, re, uuid, json, sys, subprocess, unicodedata, shutil as _shutil
from difflib import SequenceMatcher
from typing import List, Tuple, Optional
from PIL import Image as PILImage, ImageFilter, ImageEnhance
import io
import threading
import time

from core.document_model import Document, Section, Question, Image
from core import giai_san as _giai
from core import question_kind as _qkind
from core.bang_dung_sai import _NHAN_RE, _TU_TIEU_DE_RE, bo_nhan, co_chu, co_nhan, dau_la, dong_trong_o, thieu_nhan, tron, y_dung_sai

IMG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'uploads', 'images')
PDF_MIN_IMG_PX = 30    # ảnh nhúng PDF nhỏ hơn ngưỡng này (px) coi là rác (icon, bullet)
try:
    os.makedirs(IMG_DIR, exist_ok=True)
except OSError:
    # Trong app: không có chỗ lưu ảnh thì phải báo lỗi ngay, nếu không nhập đề sẽ mất hình mà im lặng.
    # Bản đóng gói trong skill (goi/, không có app.py) có thể nằm ở nơi chỉ cho đọc: bộ dàn trang chỉ mượn
    # các hàm thuần của file này, không lưu ảnh vào IMG_DIR, nên nạp module không được chết ở đây (25/12/2026).
    if os.path.isfile(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'app.py')):
        raise

# ── Nhận diện cấu trúc (dùng cho import thông thường) ────────────

SECTION_PATTERNS = [
    ('trac_nghiem_lua_chon', re.compile(
        r'ph[àầa]n\s*i[^iv]|tr[áắa]c\s*nghi[eệe]m\s*l[uựua]\s*ch[oọo]n'
        r'|tr[áắa]c\s*nghi[eệe]m\b|trac\s*nghiem',
        re.IGNORECASE | re.UNICODE)),
    ('dung_sai', re.compile(
        r'ph[àầa]n\s*ii[^i]|[dđd][úuu]ng\s*[–—-]\s*sai|[dđd][úuu]ng\s*sai'
        r'|dung\s*[-–]\s*sai|dung\s*sai',
        re.IGNORECASE | re.UNICODE)),
    ('tra_loi_ngan', re.compile(
        r'ph[àầa]n\s*iii|tr[ảaa]\s*l[oờo]i\s*ng[aắa]n'
        r'|[dđd][eềe][nne]\s*s[oốo]|tra\s*loi\s*ngan',
        re.IGNORECASE | re.UNICODE)),
    ('tu_luan', re.compile(
        r'ph[àầa]n\s*iv|t[ựuu]\s*lu[aậa]n|tu\s*luan',
        re.IGNORECASE | re.UNICODE)),
    ('ly_thuyet', re.compile(
        r'l[yýy]\s*thuy[eếe]t|ki[eếe]n\s*th[uứu]c\s*c[oơo]\s*b[aảa]n'
        r'|t[oóo]m\s*t[aắa]t|ly\s*thuyet',
        re.IGNORECASE | re.UNICODE)),
]

# Có tiền tố "Câu" → chấp nhận mọi dấu phân cách. KHÔNG có tiền tố → lookahead
# bắt buộc số theo sau bởi . hoặc ) — nếu cho cả ':' và khoảng trắng thì dòng
# nối tiếp kiểu "10 m/s là vận tốc..." bị tách nhầm thành câu hỏi mới số 10.
# Số trần còn phải có CHỮ theo sau: mẫu số phân số "2)" đứng một mình không phải
# câu 2. "Câu N." đứng một mình (nội dung ở dòng kế) vẫn là câu → (.*) cho phép rỗng.
QUESTION_PATTERN = re.compile(
    r'^(?=c[aâ]u\s*\d|\d+\s*[.)]\s*\S)(?:c[aâ]u\s*)?(\d+)\s*(?:[.):\s]|(?=\[))\s*(.*)',     # "Câu 1[HTT]: …"
    re.IGNORECASE | re.UNICODE | re.DOTALL)

_CAU_PREFIX_RE = re.compile(r'\s*c[aâ]u\s*\d', re.IGNORECASE)
# "Câu hỏi 06: Một anten…" — phải viết hoa và có dấu sau số: "các / câu hỏi 5 và 6: Một xe…" là dòng vắt
_CAU_HOI_RE = re.compile(r'^\s*(?:Câu\s*hỏi|CÂU\s*HỎI)\s*(?=\d+\s*[.:])')


# Số câu HAI TẦNG "1.26", "1.27[BTVN] Ánh sáng…" (chủ đề.số — tài liệu chuyên đề): số
# của câu là phần SAU dấu chấm. Phần còn lại phải mở đầu bằng chữ hoa / nhãn [..] / $
# và đủ dài → "1.26 m là…" (số thập phân kiểu Anh) không bị coi là câu.
TWO_LEVEL_Q_RE = re.compile(
    r'^\s*\**(\d{1,2})\.(\d{1,3})\**\s*((?:\[[^\]\n]{1,14}\])?)\s*[.:)]?\s*(?=[A-ZÀ-ỸĐ\[$"“(])(.{12,})',
    re.UNICODE | re.DOTALL)


def two_level_number(line: str):
    """→ (số câu, phần đề còn lại) nếu dòng mở đầu bằng số hai tầng, ngược lại None."""
    m = TWO_LEVEL_Q_RE.match(line or '')
    if not m:
        return None
    rest = ((m.group(3) + ' ') if m.group(3) else '') + m.group(4)
    return int(m.group(2)), rest


def q_number(v, default: int = 0) -> int:
    """Số câu từ JSON của AI: 5 · "5" · "Câu 5" → 5; "1.26" · 1.26 · "1.26[BTVN]" → 26
    (số hai tầng: lấy phần sau dấu chấm — int(1.26) từng cho mọi câu thành "Câu 1")."""
    if isinstance(v, bool) or v is None:
        return default
    if isinstance(v, int):
        return v
    s = str(v).strip()
    m = re.match(r'^\D{0,6}(\d{1,3})\.(\d{1,3})(?!\d)', s)
    if m:
        return int(m.group(2))
    m = re.search(r'\d+', s)
    return int(m.group(0)) if m else default


def match_question(line: str):
    """QUESTION_PATTERN + lưới an toàn cho số TRẦN (không có chữ 'Câu'): phần sau số phải
    là câu chữ thật — ≥ 12 ký tự và không bắt đầu bằng chữ thường. '2) cm.' (mẫu số
    phân số rớt dòng), '6 s.' không phải câu; '3. Tính quãng đường…' là câu."""
    line = _qkind.bo_sao(line)              # câu khó đánh dấu sao "Câu 31*.": bỏ dấu sao rồi xét như mọi câu
    tl = two_level_number(line)
    if tl:
        return QUESTION_PATTERN.match(f'Câu {tl[0]}. {tl[1]}')
    line = _CAU_HOI_RE.sub('Câu ', line)
    m = QUESTION_PATTERN.match(line)
    if not m:
        return None
    if not _CAU_PREFIX_RE.match(line):
        # "2.10–6 C và 3.10–6 C…", "1.5 m, …": con số ở đầu dòng vắt, không phải câu ("5.200 g nước ở 20 °C" là câu 5)
        if re.match(r'\s*\d+\s*\.\s*10\s*[–−\-^]?\s*\d|\s*\d+\.\d+\s*[^\W\d]{1,4}\s*(?:và\b|[,;.]|$)', line):
            return None
        rest = (m.group(2) or '').lstrip('*_ ').strip()
        if len(rest) < 12 or rest[0].islower():
            return None
    return m

# Dấu phương án A–D, chịu được: 'A.', 'A)', 'A:', 'A-', '(A)', '**A.**', 'A\.'
# (Pandoc escape dấu chấm đầu dòng để không thành list). Nhóm 1 = chữ cái.
# Dòng không khớp sẽ bị NỐI VÀO ĐỀ → phương án "nhảy lên đề" — nên phải rộng.
_TRUOC_NHAN = r'(?:(?<![A-ZĐΔ])|(?<=\d [A-Z])|(?<=\d[A-Z]))'
_OPT_MARK = r'\*{0,2}\(?([A-D])\*{0,2}(?:\)|\s*\\?[.):\-])\*{0,2}'
OPTION_PATTERN = re.compile(
    r'^' + _OPT_MARK + r'\s*(.*)', re.UNICODE | re.DOTALL)   # (.*): "A." trần + hình

SUB_ITEM_PATTERN = re.compile(
    r'^([a-d])\s*\\?[.)]\s*(.+)', re.UNICODE | re.DOTALL)  # \\? handles Pandoc \)

MULTI_OPTION_PATTERN = re.compile(
    # chữ A–D đứng sau một chữ HOA khác là kí hiệu ("A. UAD = UAB + UBC."), không phải nhãn phương án
    # ("5 NB. 10 NC." là số + đơn vị một chữ + nhãn dính liền thì vẫn là nhãn)
    _TRUOC_NHAN + _OPT_MARK + r'\s*((?:(?!' + _TRUOC_NHAN + r'\*{0,2}\(?[A-D]\*{0,2}(?:\)|\s*\\?[.):\-])).)*)',
    re.UNICODE)


def _ascending(letters: List[str]) -> bool:
    """A,B,C,D / C,D … liên tiếp tăng dần (chặn tách nhầm 'điểm B. … điểm A.')."""
    return all(ord(b) == ord(a) + 1 for a, b in zip(letters, letters[1:]))


def split_multi_options(line: str) -> List[str]:
    matches = list(MULTI_OPTION_PATTERN.finditer(line))
    if len(matches) < 2:
        return [line]
    letters = [m.group(1).upper() for m in matches]
    if not _ascending(letters):
        return [line]
    opts = []
    for i, m in enumerate(matches):
        letter = letters[i]
        start = m.start(2)
        end = matches[i+1].start() if i+1 < len(matches) else len(line)
        text = line[start:end].strip()
        opts.append(f'{letter}. {text}')
    return opts


def split_options_from_text(text: str, options) -> Tuple[str, List[str]]:
    """THUẦN (không ghi đè): nếu câu chưa có phương án mà đề chứa khối A./B./C./D.
    tăng dần từ A → trả (đề đã cắt, danh sách phương án). Ngược lại trả nguyên."""
    options = list(options or [])
    if len(options) >= 2 or not text:
        return text, options
    matches = list(MULTI_OPTION_PATTERN.finditer(text))
    if len(matches) < 2:
        return text, options
    letters = [m.group(1).upper() for m in matches]
    if letters[0] != 'A' or not _ascending(letters):
        return text, options
    first = matches[0]
    # Chữ A phải đứng đầu chuỗi hoặc sau khoảng trắng/xuống dòng
    if first.start() > 0 and not text[first.start() - 1].isspace():
        return text, options
    opts = split_multi_options(text[first.start():])
    if len(opts) < 2:
        return text, options
    return text[:first.start()].rstrip(), opts


def rescue_options_from_text(q) -> bool:
    """Ghi đè lên q: cứu phương án bị nuốt vào q.text. Trả True nếu có sửa."""
    text, opts = split_options_from_text(q.text, q.options)
    if text == q.text and opts == list(q.options):
        return False
    q.text, q.options = text, opts
    return True


_SECTION_PRIORITY = ('dung_sai', 'tra_loi_ngan', 'tu_luan', 'ly_thuyet', 'trac_nghiem_lua_chon')


def detect_section_type(text: str) -> Optional[str]:
    """Loại ĐẶC THÙ xét trước loại chung: "PHẦN II - CÂU TRẮC NGHIỆM ĐÚNG SAI" phải là
    dung_sai dù có chữ "trắc nghiệm" (trước đây khớp trac_nghiem_lua_chon trước →
    các ý a)/b)/c)/d) không thành sub_items mà dính hết vào đề)."""
    pats = dict(SECTION_PATTERNS)
    for stype in _SECTION_PRIORITY:
        pat = pats.get(stype)
        if pat and pat.search(text):
            return stype
    return None


def sharpen_image(img_bytes: bytes, filename: str) -> str:
    out_path = os.path.join(IMG_DIR, filename)
    try:
        img = PILImage.open(io.BytesIO(img_bytes))
        img.save(out_path, 'PNG')
    except Exception:
        with open(out_path, 'wb') as f:
            f.write(img_bytes)
    return filename


def save_image_bytes(img_bytes: bytes, stem: str) -> Optional[str]:
    """Lưu ảnh (mọi định dạng PIL mở được — kể cả WMF/EMF trên Windows) thành PNG
    '<stem>.png' trong IMG_DIR, nền trong suốt → trắng. Trả tên file, hoặc None nếu
    không giải mã được. KHÔNG ghi file giữ đuôi gốc: trình duyệt không hiện .wmf và
    python-docx add_picture(.wmf) ném lỗi → hình "mất luôn" khi xuất."""
    fname = re.sub(r'[^A-Za-z0-9_.-]', '_', stem) + '.png'
    out_path = os.path.join(IMG_DIR, fname)
    try:
        img = PILImage.open(io.BytesIO(img_bytes))
        try:
            img.load(dpi=300)          # WMF/EMF: render nét (mặc định 72 dpi rất mờ)
        except TypeError:
            img.load()
        if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
            img = img.convert('RGBA')
            bg = PILImage.new('RGB', img.size, (255, 255, 255))
            bg.paste(img, mask=img.split()[-1])
            img = bg
        elif img.mode != 'RGB':
            img = img.convert('RGB')
        img.save(out_path, 'PNG')
        return fname
    except Exception as e:
        print(f'[save_image_bytes] bỏ ảnh {stem}: {e}', flush=True)
        return None


def _clean_option_text(t: str) -> str:
    """Phần chữ của phương án chỉ còn dấu câu (hình đã tách ra) → rỗng."""
    t = (t or '').strip()
    return '' if re.fullmatch(r'[\s.:;,\-–_]*', t) else t


# Placeholder hình trong markdown (đường Pandoc): ![...](media/image1.wmf){...} → {{IMG_n}}
# để Gemini/regex parser GIỮ hình đúng vị trí (trước đây prompt bảo "bỏ qua ![...]"
# → hình của phương án mất, hình dư bị dồn vào câu cuối).
_MD_IMG_RE = re.compile(r'!\[[^\]\n]*\]\(([^)\n]+?)(?:\s+"[^"]*")?\)(\{[^}\n]*\})?')
_IMG_PH_RE = re.compile(r'\{\{IMG_(\d+)\}\}')


def _inject_img_placeholders(md: str, name_map: dict) -> Tuple[str, dict]:
    """Trả (md đã thay ảnh bằng {{IMG_n}}, {n: tên file đã lưu})."""
    ph_map: dict = {}

    def _rep(m):
        base = os.path.basename(m.group(1).replace('\\', '/'))
        saved = name_map.get(base) or name_map.get(os.path.splitext(base)[0])
        if not saved:
            return ' '
        n = len(ph_map) + 1
        ph_map[n] = saved
        return ' {{IMG_%d}} ' % n
    return _MD_IMG_RE.sub(_rep, md), ph_map


def _gemini_direct_models() -> list:
    """Model Gemini dùng bằng khóa TRỰC TIẾP — khai báo DUY NHẤT ở config.py."""
    try:
        from config import GEMINI_DIRECT_MODELS
        return list(GEMINI_DIRECT_MODELS)
    except Exception:
        return ['gemini-3.5-flash', 'gemini-2.5-flash']


def _strip_img_placeholders(q: Question) -> None:
    """Gỡ thẻ {{IMG_n}} còn sót (AI bắt chước ví dụ trong lời nhắc ở đường đọc PDF —
    không có ảnh tương ứng) khỏi đề / phương án / ý / dữ liệu chung."""
    def _c(s):
        return re.sub(r'[ \t]{2,}', ' ', _IMG_PH_RE.sub(' ', s or '')).strip() \
            if s and '{{IMG_' in s else s
    q.text = _c(q.text)
    q.options = [_c(o) for o in q.options]
    q.sub_items = [_c(x) for x in q.sub_items]
    q.shared_context = _c(q.shared_context)


def _hinh_loi_dan(sec: Section, ph_map: dict) -> None:
    """Thẻ {{IMG_n}} nằm trong tiêu đề / lời dẫn / lý thuyết của phần → hình của phần (trước đây thẻ in nguyên ra chữ, hình dồn
    xuống câu cuối)."""
    sec.images = list(sec.images or [])
    for k in ('label', 'intro'):
        v = getattr(sec, k) or ''
        if '{{IMG_' in v:
            sec.images += [Image(filename=ph_map[int(n)]) for n in _IMG_PH_RE.findall(v) if int(n) in ph_map]
            setattr(sec, k, re.sub(r'[ \t]{2,}', ' ', _IMG_PH_RE.sub(' ', v)).strip())


def _looks_like_logo_file(fname: str) -> bool:
    """Ảnh nhỏ (≤ 260 px mỗi cạnh) hoặc dải ngang dẹt (≥ 4:1) — dạng logo/biểu ngữ."""
    try:
        with PILImage.open(os.path.join(IMG_DIR, fname)) as im:
            w, h = im.size
    except Exception:
        return False
    return max(w, h) <= 260 or (h and w / h >= 4)


def _resolve_img_placeholders(q: Question, ph_map: dict) -> set:
    """Thay {{IMG_n}} trong text / options / sub_items bằng Image thật:
    trong phương án → option_images[i]; chỗ khác → q.images. Trả tập filename đã gắn."""
    used: set = set()

    def _take(s, sink):
        def _r(m):
            fn = ph_map.get(int(m.group(1)))
            if fn:
                sink.append(Image(filename=fn))
                used.add(fn)
            return ' '
        return _IMG_PH_RE.sub(_r, s or '')

    imgs: List[Image] = []
    q.text = re.sub(r'[ \t]{2,}', ' ', _take(q.text, imgs)).strip()
    q.ensure_option_images()
    for i, opt in enumerate(q.options):
        oi: List[Image] = []
        opt = _take(opt, oi)
        mo = OPTION_PATTERN.match(opt)
        if mo:
            opt = (f'{mo.group(1).upper()}. {_clean_option_text(mo.group(2))}').rstrip()
        q.options[i] = re.sub(r'[ \t]{2,}', ' ', opt).strip()
        q.option_images[i].extend(oi)
    for i, sub in enumerate(q.sub_items):
        q.sub_items[i] = re.sub(r'[ \t]{2,}', ' ', _take(sub, imgs)).strip()
    q.images.extend(imgs)
    return used


def _giu_hinh_ly_thuyet(doc: Document, fallback_doc) -> int:
    """Lưới cuối: hình của mục lý thuyết trong bản đọc lớp chữ mà chưa nằm ở đâu trong tài liệu → đưa vào phần
    lý thuyết đầu tiên (không có thì phần đầu), để không hình nào mất im lặng. → số hình cứu được."""
    co = {im.filename for s in doc.sections for im in list(s.images or []) + [
        x for q in s.questions for x in list(q.images) + list(q.shared_images or []) + [y for lst in q.option_images or [] for y in lst or []]]}
    thieu = [im for s in getattr(fallback_doc, 'sections', None) or [] for im in s.images or [] if im.filename not in co]
    if any(_MD_TABLE_RE.search(s.intro or '') for s in doc.sections):
        thieu = [im for im in thieu if not _TBL_IMG_RE.search(im.filename)]
    if thieu and doc.sections:
        s = next((s for s in doc.sections if s.type == 'ly_thuyet'), doc.sections[0])
        s.images = list(s.images or []) + thieu
    return len(thieu)


def _collect_fallback_images(fallback_doc: Document):
    """Ảnh từ bản import thường (nguồn pixel cho Vision). Khoá chính (loại phần, số câu)
    — số câu reset mỗi PHẦN nên khoá theo số trần bị ghi đè/nhân đôi (chỉ giữ khi duy nhất).
    Giá trị: (images, option_images) để giữ hình theo phương án."""
    img_by_qnum: dict = {}
    img_by_order: List = []
    img_by_key: dict = {}
    # Số câu "duy nhất" phải xét MỌI câu (kể cả câu không hình): trước đây chỉ đếm câu
    # có hình → Phần III Câu 1 có hình, Phần I Câu 1 không → số 1 bị coi là duy nhất →
    # hình của Phần III gắn nhầm vào Phần I Câu 1 (mỗi khi khoá (loại phần, số) không có)
    from collections import Counter
    counts = Counter(q.number for sec in fallback_doc.sections for q in sec.questions)
    for sec in fallback_doc.sections:
        for qi, q in enumerate(sec.questions):
            if not q.has_images():
                continue
            val = (list(q.images), [list(x) for x in (q.option_images or [])])
            img_by_key[(sec.type, q.number)] = val
            img_by_qnum[q.number] = val if counts[q.number] == 1 else None
            img_by_order.append((sec.type, qi, val))
    return img_by_qnum, img_by_order, img_by_key


def _apply_fallback_images(q: Question, val) -> None:
    """val = (images, option_images) hoặc list Image (dạng cũ)."""
    if isinstance(val, tuple):
        images, opt_imgs = val
    else:
        images, opt_imgs = list(val or []), []
    q.images = list(images)
    if opt_imgs and len(opt_imgs) == len(q.options) and any(opt_imgs):
        q.option_images = [list(x) for x in opt_imgs]
    elif opt_imgs:
        # Số phương án AI đọc ra khác bản đọc lớp chữ → không chia được theo phương
        # án, giữ hình ở câu (không làm rơi)
        q.images += [im for lst in opt_imgs for im in (lst or [])]


def _ai_question_seq(sections: list):
    """Câu AI theo thứ tự trong JSON → (vị trí [(si, qi)], dãy [(số câu, chữ chuẩn hoá)],
    số phương án từng câu)."""
    from core.figure_rules import norm_text
    pos, seq, n_opts = [], [], []
    for si, sd in enumerate(sections or []):
        for qi, qd in enumerate(sd.get('questions') or []):
            try:
                num = q_number(qd.get('number'), 0)
            except (ValueError, TypeError):
                num = 0
            txt = (qd.get('text') or '').strip() or ' '.join(map(str, qd.get('options') or []))
            pos.append((si, qi))
            seq.append((num, norm_text(txt)))
            n_opts.append(len(qd.get('options') or []))
    return pos, seq, n_opts


def _fill_gaps_by_number(match: dict, a_seq: list, b_seq: list) -> dict:
    """Sau khi ghép theo chữ: câu chưa ghép nằm GIỮA 2 cặp đã ghép mà trùng số câu
    → ghép (mốc "Câu 2. [T]" chỉ có vài chữ, AI đọc ra cả câu dài)."""
    out = dict(match)
    pairs = sorted(out.items())
    bounds = [(-1, -1)] + pairs + [(len(a_seq), len(b_seq))]
    for (ia, ib), (ja, jb) in zip(bounds, bounds[1:]):
        free_b = list(range(ib + 1, jb))
        for i in range(ia + 1, ja):
            for j in free_b:
                if a_seq[i][0] and a_seq[i][0] == b_seq[j][0]:
                    out[i] = j
                    free_b = [k for k in free_b if k > j]
                    break
    return out


_SO_MUC_RE = re.compile(r'^(?:[ivx]{1,4}|\d{1,2}|[a-hđ]|dạng \d+)\s+(?=\S)')


def _theory_home(anchor: dict, sections: list, s0: int, s1: int) -> Optional[int]:
    """Phần nào của bản AI đọc chứa mục lý thuyết này. Trong khoảng [s0, s1] (giữa hai câu đứng kề): phần mang
    đúng tiêu đề đó → phần có dòng mở đầu bằng tiêu đề → phần nhiều chữ chung nhất → phần lý thuyết duy nhất.
    Ngoài khoảng: chỉ khi tiêu đề trùng khít và cả đề có đúng một phần tên đó ("Phương pháp giải" lặp ở mỗi dạng
    thì không). None = AI đã bỏ mất mục này."""
    from core.figure_rules import norm_text

    def gon(x, n=10 ** 6):
        return norm_text(str(x or ''), n).replace(' ', '')          # "q0" và "$q_0$" chỉ khác dấu cách
    dau = _SO_MUC_RE.sub('', norm_text(anchor.get('head') or '', 60)).strip().replace(' ', '')[:28]
    gan = [i for i in range(max(0, s0), min(len(sections) - 1, s1) + 1)]

    def nhan(i):
        return _SO_MUC_RE.sub('', norm_text(str(sections[i].get('label') or ''), 200)).strip().replace(' ', '')
    if len(dau) >= 5:
        for i in gan:
            if nhan(i).startswith(dau):
                return i
        for i in gan:
            if sections[i].get('type') == 'ly_thuyet' and any(
                    _SO_MUC_RE.sub('', norm_text(d, 200)).strip().replace(' ', '').startswith(dau)
                    for d in str(sections[i].get('intro') or '').split('\n')
                    + [q.get('text') or '' for q in sections[i].get('questions') or [] if isinstance(q, dict)]):
                return i
        xa = [i for i in range(len(sections)) if i not in gan and nhan(i).startswith(dau)]
        if len(xa) == 1:
            return xa[0]
    tu = {w for w in norm_text(anchor.get('text') or '', 400).split() if len(w) >= 2}
    lt = [i for i in gan if sections[i].get('type') == 'ly_thuyet']
    if len(tu) >= 5 and lt:
        chung = {i: len(tu & set(norm_text(' '.join([str(sections[i].get('label') or ''), str(sections[i].get('intro') or '')]
                                                    + [str(q.get('text') or '') for q in sections[i].get('questions') or []
                                                       if isinstance(q, dict)]), 10 ** 6).split())) / len(tu) for i in lt}
        i = max(lt, key=lambda k: chung[k])
        if chung[i] >= 0.6:
            return i
    return lt[0] if len(lt) == 1 and len(dau) < 5 else None


_BO_LT_RE = re.compile(r'đáp\s*án|(?:hướng\s*dẫn|lời)\s*giải|họ\s*(?:và\s*)?tên|kiểm\s*tra|\bđề\s*(?:thi|ôn|số|cương)'
                       r'|sở\s*giáo|\btrường\s*(?:thpt|thcs|đại)|\blớp\s*:', re.IGNORECASE)


def _don_dong_lt(intro: str) -> List[str]:
    """Chữ của mục lý thuyết trong lớp chữ PDF, dọn cho đọc được: bỏ dòng công thức vỡ (kí tự riêng của phông),
    dòng chỉ có chấm; hàng chấm dài rút gọn; dòng bị ngắt giữa câu nối lại."""
    out: List[str] = []
    for d in (intro or '').split('\n'):
        d = re.sub(r'[.…_]{8,}', '…………', ' '.join(d.split()))
        if re.search(r'[\ue000-\uf8ff]', d) or not re.search(r'[^\W\d_]{2}', d):
            continue
        do = bool(out) and not re.search(r'[.:;!?…]$', out[-1])                 # dòng trên chưa hết câu
        if do and not re.match(r'[-•*+▪➢✓]|\(?[a-zđ0-9]{1,2}[.)]\s', d) and (d[0].islower() or out[-1].endswith(',')):
            out[-1] += ' ' + d
        elif len(re.findall(r'[^\W\d_]{2,}', d)) >= 2:
            out.append(d)
    return out


def _fill_missing_theory(sections: list, fallback_doc) -> List[str]:
    """Mục lý thuyết nằm giữa các ví dụ mà AI đọc sót cả mục → chèn bản lớp chữ của PDF vào đúng chỗ.
    Chỉ bù khi gần như KHÔNG cụm 4 từ nào của mục có trong bản AI đọc: AI viết lại công thức nên không
    đòi giống hết, còn đã có một phần thì để nguyên (tránh in hai lần). → tên các mục đã bù."""
    from core.figure_rules import align_order, norm_text, theory_kind
    if fallback_doc is None or not getattr(fallback_doc, '_fig_meta', None) or not sections:
        return []

    def tu(s) -> list:
        # chỉ so CHỮ: công thức thì AI viết LaTeX, lớp chữ PDF viết ωAsin(ωt + φ), không bao giờ giống nhau
        return [w for w in norm_text(re.sub(r'[.…_]{3,}', ' ', str(s or '')), 10 ** 7).split()
                if len(w) >= 2 and w.isalpha() and not re.search(r'[α-ωΑ-Ω]', w)]

    def cum(s: str) -> list:
        w = tu(s)
        return [' '.join(w[i:i + 4]) for i in range(len(w) - 3)]

    def chu_ai(s: dict) -> str:
        qs = [q for q in s.get('questions') or [] if isinstance(q, dict)]
        return ' '.join(w for x in [s.get('label'), s.get('intro')] + [
            y for q in qs for y in [q.get('text'), q.get('shared_context')] + list(q.get('options') or []) + list(q.get('sub_items') or [])]
            for w in tu(x))

    def gon(x) -> str:
        return _SO_MUC_RE.sub('', norm_text(str(x or ''), 200)).strip().replace(' ', '')

    def cung_tieu_de(nhan: str) -> list:
        """Các phần của AI mang đúng tiêu đề này ("Chú ý", "Phương pháp giải" lặp nhiều nơi thì không kết luận được)."""
        d = gon(nhan)[:28]
        if len(d) < 8:
            return []
        return [s for s in sections if any(gon(x).startswith(d) for x in [s.get('label')] + str(s.get('intro') or '').split('\n'))]

    them: List[str] = []
    goc = [chu_ai(s) for s in sections]            # chữ AI đọc, không tính những mục sắp bù ("Mẹo 2" giống "Mẹo 1")
    fb_q = [q for s in fallback_doc.sections for q in s.questions]
    n_cau = 0
    truoc = None                                   # mục lý thuyết ngay trước đang ở phần nào (None: đứng trước là câu)
    for sec in fallback_doc.sections:
        if sec.type != 'ly_thuyet' or not sec.is_theory:
            if sec.questions:
                n_cau += len(sec.questions)
                truoc = None
            continue
        dong = _don_dong_lt(sec.intro)
        c = cum(' '.join(dong))
        # Dòng in hoa không đánh số thường là tên đề, tên trường: AI bỏ qua là đúng
        if len(c) < 6 or theory_kind({'text': sec.label or '', 'dam': 1}) in ('', 'hoa') \
                or _BO_LT_RE.search((sec.label or '') + ' ' + (dong[0] if dong else '')):
            continue
        # Xét trên cả bản AI đọc (AI hay chia một mục dài thành nhiều phần nhỏ). Đo trên đề thật: mục AI đã đọc
        # trùng từ 0,78 trở lên; mục đọc sót từ 0,23 trở xuống (các ví dụ dùng chung lời văn với lý thuyết).
        trung = cung_tieu_de(sec.label or '')
        toan_cong_thuc = sum(map(len, tu(' '.join(dong)))) < 0.5 * len(re.sub(r'\s', '', ' '.join(dong)))
        if sum(any(x in t for t in goc) for x in c) / len(c) >= 0.3 or (
                toan_cong_thuc and any(len(str(s.get('intro') or '')) >= 40 for s in trung)):
            co = [sum(x in t for x in c) for t in map(chu_ai, sections)]
            k = co.index(max(co))
            if co[k] and not sections[k].get('questions'):      # trùng lời văn với một câu hỏi thì không phải chỗ của mục
                truoc = k
            continue
        moi = {'type': 'ly_thuyet', 'label': ' '.join((sec.label or '').split()), 'intro': '\n'.join(dong), 'questions': []}
        rong = [s for s in trung if gon(s.get('label')) and not str(s.get('intro') or '').strip() and not s.get('questions')]
        if rong:                                   # AI chép tiêu đề mà bỏ trống phần thân → điền thân vào đó
            rong[0]['intro'] = moi['intro']
            truoc = next(i for i, s in enumerate(sections) if s is rong[0])
            them.append(moi['label'][:60])
            continue
        if truoc is not None:
            sections.insert(truoc + 1, moi)
            truoc += 1
        else:
            ai_pos, ai_seq, _ = _ai_question_seq(sections)
            fb_seq = [(q.number, norm_text(q.text or ' '.join(q.options))) for q in fb_q]
            ghep = {j: i for i, j in _fill_gaps_by_number(align_order(ai_seq, fb_seq), ai_seq, fb_seq).items()} if ai_seq else {}
            k = [j for j in ghep if j < n_cau]
            if n_cau and not k:
                continue                           # không biết đặt vào đâu
            _open_theory_sections(sections, [(ai_pos[ghep[max(k)]] if k else None, moi)])
            truoc = next(i for i, s in enumerate(sections) if s is moi)
        them.append(moi['label'][:60])
    return them


_KHONG_CAT = ('trac_nghiem_lua_chon', 'dung_sai', 'tra_loi_ngan')


def _open_theory_sections(sections: list, cho: list) -> None:
    """AI bỏ mất mục lý thuyết → mở một phần lý thuyết ngay sau câu đứng trước nó (tách phần đang chứa câu đó nếu
    cần), để hình không rơi vào ví dụ. Phần trắc nghiệm / Đúng–Sai / trả lời ngắn không bị tách (xuất Azota
    sẽ thành hai PHẦN, đánh số lại từ 1): mục mới đứng sau cả phần.
    cho: [((phần, câu) đứng trước | None, tiêu đề hoặc cả phần lý thuyết)]."""
    for vt, _, k in sorted(((v or (-1, -1), k, k) for k, (v, _d) in enumerate(cho)), reverse=True):
        dau = cho[k][1]
        moi = dau if isinstance(dau, dict) else {'type': 'ly_thuyet', 'label': dau, 'intro': '', 'questions': []}
        if vt == (-1, -1):
            sections.insert(0, moi)
            continue
        si, qi = vt
        qs = sections[si].get('questions') or []
        them = [moi]
        cam = sections[si].get('type') in _KHONG_CAT and not all((q or {}).get('kind') == 'vi_du' for q in qs)
        if qi + 1 < len(qs) and not cam:
            them.append({**sections[si], 'label': '', 'intro': '', 'questions': qs[qi + 1:]})
            sections[si] = {**sections[si], 'questions': qs[:qi + 1]}
        sections[si + 1:si + 1] = them


def _align_fallback_images(sections: list, fallback_doc, _lai: bool = True) -> Optional[dict]:
    """Quy tắc G5 (core/figure_rules): hình của bản đọc lớp chữ → câu do AI đọc,
    ghép theo THỨ TỰ câu trong file + độ giống chữ (+ lấp chỗ trống theo số câu),
    KHÔNG theo số câu đơn thuần. Đề dài (bộ nhiều đề, "Câu 5" lặp 8 lần) từng bị
    ghép theo (loại phần, số câu) → hình đề sau đè hình đề trước, phần còn lại dồn
    xuống câu cuối.
    PDF: ghép với MỐC CÂU trên trang (vị trí thật của hình, import_pdf ghi vào
    doc._fig_meta). Nguồn khác: ghép với câu của bản đọc thường.
    → {(chỉ số phần, chỉ số câu) trong JSON: (images, option_images)}, hoặc None
    khi không ghép được câu nào (bên gọi dùng cách ghép cũ)."""
    if fallback_doc is None:
        return None
    try:
        from core.figure_rules import align_order, norm_text
    except Exception:
        return None
    fb = [q for sec in fallback_doc.sections for q in sec.questions]
    if not any(q.has_images() or q.shared_images for q in fb) and not any(s.images for s in fallback_doc.sections):
        return None
    ai_pos, ai_seq, ai_nopt = _ai_question_seq(sections)
    images = {im.filename: im for q in fb for im in
              list(q.images) + list(q.shared_images or [])
              + [x for lst in (q.option_images or []) for x in (lst or [])]}
    images.update({im.filename: im for s in fallback_doc.sections for im in (s.images or [])})
    out: dict = {}

    def _chi_lt() -> Optional[dict]:
        """Không ghép được câu nào (phiếu chỉ có lý thuyết, đề đánh số trần): hình của mục lý thuyết vẫn phải về
        phần lý thuyết — có đúng mục thì vào mục đó, không thì vào phần lý thuyết gần nhất phía trước."""
        m = getattr(fallback_doc, '_fig_meta', None) or {}
        si = next((i for i, s in enumerate(sections) if s.get('type') == 'ly_thuyet'), 0 if sections else None)
        if si is None:
            return None
        kq: dict = {}
        for k, a in enumerate(m.get('anchors') or []):
            if a['kind'] != 'lt':
                continue
            nha = _theory_home(a, sections, si, len(sections) - 1)
            si = si if nha is None else nha
            ims = [images[f] for f, o in m['fig_owner'].items() if o == k and f in images]
            if ims:
                kq.setdefault(('sec', si), ([], []))[0].extend(ims)
        dau = [images[f] for f, o in (m.get('fig_owner') or {}).items() if o < 0 and f in images]
        if dau and kq:
            kq[('pre', 0)] = (dau, [])
        return kq or None
    if not ai_seq:
        return _chi_lt()

    def _add(i, im, letter=None):
        key = ai_pos[i]
        imgs, opts = out.get(key, ([], [[] for _ in range(ai_nopt[i])]))
        k = (ord(letter) - 65) if letter else -1
        if 0 <= k < len(opts):
            opts[k].append(im)
        else:
            imgs.append(im)
        out[key] = (imgs, opts)

    meta = getattr(fallback_doc, '_fig_meta', None)
    if meta and meta.get('anchors') and meta.get('fig_owner'):
        anchors = meta['anchors']
        q_idx = [k for k, a in enumerate(anchors) if a['kind'] == 'q']
        if q_idx:
            b_seq = [(anchors[k]['num'], norm_text(anchors[k]['text'])) for k in q_idx]
            match = _fill_gaps_by_number(align_order(ai_seq, b_seq), ai_seq, b_seq)
            if match:
                b_to_ai = {j: i for i, j in match.items()}
                matched = sorted(b_to_ai)
                # mốc bất kỳ → mốc câu. Mốc câu dẫn "Sử dụng … cho câu 4 và 5" → câu
                # ĐẦU NHÓM ngay sau nó (AI hay bỏ mất câu dẫn → không lập được nhóm thì
                # hình vẫn ở câu dùng dữ liệu; lập được nhóm thì bước câu ghép chuyển hình
                # _chung.png vào hình chung)
                pos_in_q = {}
                last = -1
                for k, a in enumerate(anchors):
                    if a['kind'] == 'q':
                        last = q_idx.index(k)
                        pos_in_q[k] = last
                    elif a['kind'] == 'lt':
                        pos_in_q[k] = last          # câu đứng ngay TRƯỚC mục lý thuyết
                    else:
                        nxt = [q_idx.index(j) for j in q_idx if j > k]
                        pos_in_q[k] = nxt[0] if nxt else last
                cho_mo: dict = {}                   # mục lý thuyết AI bỏ mất → phải mở phần mới
                for fname, owner in meta['fig_owner'].items():
                    im = images.get(fname)
                    if im is None:
                        continue
                    if owner >= 0 and anchors[owner]['kind'] == 'lt':
                        # G6: hình của mục lý thuyết → phần lý thuyết đó, không phải ví dụ đứng trước
                        j = pos_in_q[owner]
                        truoc = [b_to_ai[k] for k in matched if k <= j]
                        sau = [b_to_ai[k] for k in matched if k > j]
                        s0 = ai_pos[truoc[-1]][0] if truoc else 0
                        s1 = ai_pos[sau[0]][0] if sau else len(sections) - 1
                        si = _theory_home(anchors[owner], sections, s0, s1)
                        if si is None and _lai:
                            cho_mo[owner] = (ai_pos[truoc[-1]] if truoc else None, anchors[owner].get('head') or '')
                            continue
                        out.setdefault(('sec', s0 if si is None else si), ([], []))[0].append(im)
                        continue
                    if owner < 0:
                        # hình đứng TRƯỚC mọi mốc câu/ví dụ của tài liệu = hình của lời
                        # dẫn / phần kiến thức đầu tài liệu → hình của phần, không phải
                        # của câu đầu tiên (trục toạ độ trống từng bị gắn vào Ví dụ 1)
                        out.setdefault(('pre', 0), ([], []))[0].append(im)
                        continue
                    j = pos_in_q.get(owner, -1)
                    if j < 0:
                        j = 0
                    if j in b_to_ai:
                        i = b_to_ai[j]
                        letter = meta['fig_option'].get(fname)
                    else:
                        prev = [k for k in matched if k < j]
                        i = b_to_ai[prev[-1]] if prev else b_to_ai[matched[0]]
                        letter = None
                    _add(i, im, letter)
                if cho_mo:
                    _open_theory_sections(sections, list(cho_mo.values()))
                    return _align_fallback_images(sections, fallback_doc, _lai=False)
                return out

    # Không có mốc (DOCX / tài liệu không đánh "Câu N") → ghép với câu bản đọc thường
    fb_seq = [(q.number, norm_text(q.text or ' '.join(q.options))) for q in fb]
    match = _fill_gaps_by_number(align_order(ai_seq, fb_seq), ai_seq, fb_seq)
    if not match:
        return _chi_lt()
    out.update(_chi_lt() or {})
    fb_to_ai = {j: i for i, j in match.items()}
    matched = sorted(fb_to_ai)
    for j, q in enumerate(fb):
        if not q.has_images():
            continue
        if j in fb_to_ai:
            i = fb_to_ai[j]
            for im in q.images:
                _add(i, im)
            for L, lst in enumerate(q.option_images or []):
                for im in lst or []:
                    _add(i, im, chr(65 + L))
        else:
            # Câu đọc thường không ghép được (thường là mẩu tách nhầm của câu trước:
            # "2) cm.", phân số vỡ dòng) → câu AI của câu đọc thường gần nhất phía trước
            prev = [k for k in matched if k < j]
            i = fb_to_ai[prev[-1]] if prev else fb_to_ai[matched[0]]
            for im in list(q.images) + [x for lst in (q.option_images or []) for x in (lst or [])]:
                _add(i, im)
    return out


def _parse_pages_1indexed(page_range: str, total: int) -> List[int]:
    """Parse '1-3', '1,3,5', '2', '1-3,5' (đếm từ 1) → list index 0-indexed hợp lệ."""
    pages = set()
    for part in (page_range or '').replace(' ', '').split(','):
        if not part:
            continue
        if '-' in part:
            a, b = part.split('-', 1)
            try:
                pages.update(range(int(a) - 1, int(b)))
            except ValueError:
                pass
        else:
            try:
                pages.add(int(part) - 1)
            except ValueError:
                pass
    return sorted(p for p in pages if 0 <= p < total)


def dai_trang(page_range: str, tong: int) -> str:
    """Dải trang Thầy gõ khi nhập đề ('5-12', '1–3; 7', '5 đến 12') → viết gọn '5-12' / '1-3,7'; cả tệp hoặc để trống → ''.
    Gõ sai hay vượt quá tệp thì ValueError nói rõ: im lặng bỏ qua là app đọc cả tệp, vừa lâu vừa tốn lượt AI."""
    s = re.sub(r'\s*(?:–|—|−|->|đến|tới)\s*', '-', (page_range or '').strip().lower())
    chon = set()
    for m in [x for x in re.split(r'[,;]|(?<=\d)\s+(?=\d)', s) if x.strip()]:
        k = re.fullmatch(r'\s*(?:trang\s*)?(\d{1,5})(?:\s*-\s*(\d{1,5}))?\s*', m)
        if not k:
            raise ValueError(f'Không hiểu "{m.strip()[:20]}". Thầy gõ số trang như 5-12 hoặc 1-3, 7')
        a, b = int(k[1]), int(k[2] or k[1])
        if a > b:
            raise ValueError(f'Dải {a}-{b} bị ngược, Thầy gõ trang nhỏ trước')
        if a < 1 or b > tong:
            raise ValueError(f'Tệp có {tong} trang, không có trang {a if a < 1 or a > tong else b}')
        chon.update(range(a, b + 1))
    if not chon or len(chon) == tong:
        return ''
    ra, ds = [], sorted(chon)
    for x in ds:
        if ra and x == ra[-1][1] + 1:
            ra[-1][1] = x
        else:
            ra.append([x, x])
    return ','.join(f'{a}-{b}' if a < b else str(a) for a, b in ra)


def subset_pdf(src_path: str, dst_path: str, page_range: str) -> bool:
    """Tạo PDF mới chỉ gồm các trang được chọn. True nếu tạo được (page_range hợp lệ)."""
    import fitz
    src = fitz.open(src_path)
    out = None
    try:
        idxs = _parse_pages_1indexed(page_range, len(src))
        if not idxs or len(idxs) == len(src):
            return False   # rỗng hoặc chọn tất cả → khỏi cần cắt
        out = fitz.open()
        for i in idxs:
            out.insert_pdf(src, from_page=i, to_page=i)
        # số trang thật của từng trang: trang 6 không phải bìa dù nay đứng đầu tệp (figure_rules.is_cover_page)
        out.set_metadata({'keywords': 'vatly-trang-goc:' + ','.join(str(i + 1) for i in idxs)})
        out.save(dst_path)
        return True
    finally:
        if out is not None:
            try:
                out.close()
            except Exception:
                pass
        src.close()


# ── Import Word (.docx) ───────────────────────────────────────────

def import_docx(filepath: str) -> Document:
    """Import DOCX bằng python-docx qua core.docx_walk — duyệt ĐÚNG THỨ TỰ tài liệu,
    lấy ảnh inline/anchor/VML (WMF của MathType)/textbox/nhóm và cả ảnh TRONG Ô BẢNG;
    bảng 2×2 mà mỗi ô là "A." + hình → phương án kèm hình của phương án đó.
    (Bản cũ chỉ duyệt doc.paragraphs + a:blip → file toàn VML ra 0 hình, bảng bị bỏ.)"""
    from docx import Document as DocxDoc
    from core.docx_walk import walk_docx, table_option_cells

    docx_obj = DocxDoc(filepath)
    doc = Document()
    doc.title = os.path.splitext(os.path.basename(filepath))[0]

    saved_by_rid: dict = {}

    def _save(img) -> Optional[str]:
        rid = img.get('rid') or ''
        if rid in saved_by_rid:
            return saved_by_rid[rid]          # cùng rId (ảnh dùng lặp) → dùng lại file
        blob = img.get('blob')
        fn = save_image_bytes(blob, f'{uuid.uuid4().hex[:8]}_{rid or "img"}') if blob else None
        saved_by_rid[rid] = fn
        return fn

    def _files(imgs) -> List[str]:
        return [f for f in (_save(im) for im in (imgs or [])) if f]

    _DS_MARK = re.compile(r'^\s*(Đ|S|Đúng|Sai|Đ/S)\s*$', re.IGNORECASE)
    counters: dict = {}   # (numId, ilvl) → số thứ tự đang đếm của danh sách tự động
    items: list = []
    for it in walk_docx(docx_obj):
        if it['kind'] == 'p':
            text = (it['text'] or '').strip()
            imgs = _files(it['images'])
            num = it.get('num')
            # Đánh số tự động của Word: chữ số/chữ cái không nằm trong text → tự thêm
            # "N. " (câu) hoặc "A. " (phương án đánh chữ) để các regex phía sau nhận ra
            if num and text and num[2] != 'bullet' and not QUESTION_PATTERN.match(_qkind.bo_sao(text)) \
                    and not OPTION_PATTERN.match(text) and not SUB_ITEM_PATTERN.match(text) \
                    and not detect_section_type(text):
                key = (num[0], num[1])
                counters[key] = counters.get(key, 0) + 1
                k = counters[key]
                if num[2] in ('upperLetter', 'lowerLetter') and k <= 4:
                    text = f'{chr(64 + k)}. {text}'
                elif num[2] not in ('upperLetter', 'lowerLetter', 'upperRoman', 'lowerRoman'):
                    text = f'{k}. {text}'
            if text or imgs:
                items.append((text, imgs))
            continue
        kind = it.get('table')
        if kind == 'option':
            cells = table_option_cells(it)
            items.append(('', [], {
                'option_letters': [L for L, _, _ in cells],
                'option_texts': [t for _, t, _ in cells],
                'option_images': [_files(ims) for _, _, ims in cells],
            }))
        elif kind == 'data':
            # Bảng số liệu → bảng Markdown trong text (exporter render thành ảnh)
            rows = ['| ' + ' | '.join((c['text'] or '').replace('\n', ' ').strip()
                                     for c in row) + ' |' for row in it['cells']]
            if len(rows) >= 2:
                rows.insert(1, '|' + '---|' * it['n_cols'])
            items.append(('\n'.join(rows), []))
        else:
            # Đúng-Sai (bỏ ô Đ/S trống) hoặc bảng thường: từng ô là một dòng
            for row in it['cells']:
                for c in row:
                    text = (c['text'] or '').strip()
                    imgs = _files(c['images'])
                    if kind == 'ds' and _DS_MARK.match(text) and not imgs:
                        continue
                    if text or imgs:
                        items.append((text, imgs))

    _build_sections_from_items(doc, items)
    return doc


# ── Import PDF ────────────────────────────────────────────────────

def _is_ds_table_rows(rows) -> bool:
    """Bảng CÂU HỎI ĐÚNG-SAI (format 2025): có cột Đ/S (hoặc Đúng/Sai) ở hàng đầu,
    hoặc ≥2 hàng mà ô đầu bắt đầu bằng nhận định a)/b)/c)/d). Bảng này phải giữ
    TEXT (nhận định là nội dung câu hỏi), KHÔNG được cắt thành ảnh.
    (Mirror pdf_to_word._is_ds_table_rows — giữ 2 bản đồng bộ.)"""
    if not rows:
        return False
    for r in rows[:2]:
        cells = [str(c or '').strip() for c in (r or [])]
        if (('Đ' in cells or 'Đúng' in cells) and ('S' in cells or 'Sai' in cells)):
            return True
    n = sum(1 for r in rows
            if r and re.match(r'^\s*\**[a-d][.)]', str(r[0] or '')))
    return n >= 2


_ANSWER_CELL_RE = re.compile(r'^\s*(?:Câu\s*)?\d{1,3}\s*[.):]?\s*(?:[A-D]|[ĐS]{1,4})?\s*$',
                             re.IGNORECASE)


def _is_answer_key_rows(rows) -> bool:
    """Bảng đáp án: ≥ 6 ô có chữ, ≥ 80 % ô dạng "1.B" / "12. C" / "3 ĐSĐS"."""
    cells = [str(c).strip() for r in rows for c in (r or []) if str(c or '').strip()]
    if len(cells) < 6:
        return False
    ok = sum(1 for c in cells if _ANSWER_CELL_RE.match(c))
    has_letter = sum(1 for c in cells if re.search(r'[A-DĐS]\s*$', c))
    return ok >= 0.8 * len(cells) and has_letter >= 0.5 * len(cells)


def _extract_table_images(page, page_num: int, save: bool = True):
    """Phát hiện bảng có kẻ ô trên trang (PyMuPDF find_tables) và cắt bảng SỐ LIỆU
    thành ảnh PNG (scale 3x cho nét) — để bảng dữ kiện thí nghiệm đi theo câu hỏi
    dưới dạng hình thay vì text vỡ / mất hẳn.

    Bỏ qua: bảng Đúng-Sai (là câu hỏi — giữ text), bảng toàn ô trống (khung điền
    đáp án), "bảng" chiếm gần cả trang (thực chất là khung viền trang).

    Returns: (table_imgs: [{'y0': float, 'fname': str}], table_rects: [fitz.Rect])
    """
    import fitz
    table_imgs, table_rects = [], []
    try:
        from core import pdf_page_memo as _memo
        tables = _memo.tables(page)             # dò bảng 1 lần / trang (dùng chung với bước cắt hình)
    except Exception:
        return table_imgs, table_rects

    page_area = max(page.rect.width * page.rect.height, 1e-6)
    for ti, t in enumerate(tables):
        try:
            rows = t.extract() or []
        except Exception:
            rows = []
        # Cần tối thiểu 2 hàng × 2 cột và ≥2 ô có nội dung — tránh khung trang,
        # khung trống điền đáp án
        filled = sum(1 for r in rows for c in (r or []) if str(c or '').strip())
        if len(rows) < 2 or max((len(r or []) for r in rows), default=0) < 2 or filled < 2:
            continue
        if _is_ds_table_rows(rows):
            continue   # bảng Đúng-Sai = nội dung câu hỏi → giữ text
        if _is_answer_key_rows(rows):
            # Bảng đáp án cuối đề ("1.B  2.B …") — không phải hình của câu nào; vẫn
            # tính là vùng bảng để chữ trong bảng không lẫn vào đề câu cuối
            try:
                table_rects.append(fitz.Rect(t.bbox))
            except Exception:
                pass
            continue
        try:
            from core.pdf_word_figures import is_figure_like_table, is_text_frame_rows
            if is_figure_like_table(t):
                continue   # đồ thị có lưới ô vuông — là HÌNH (core/figure_rules cắt)
            if is_text_frame_rows(rows):
                continue   # KHUNG CHỮ của "Ví dụ n" / "Câu n" / đoạn văn — giữ CHỮ
            from core.figure_rules import looks_like_ds_region
            if looks_like_ds_region(page, fitz.Rect(t.bbox)):
                continue   # bảng Đúng-Sai mà ô bị xẻ vụn (dính khung đầu trang) — vẫn là chữ của câu
        except Exception:
            pass
        try:
            bbox = fitz.Rect(t.bbox)
            # Dải tiêu đề đóng khung ở đầu trang ("Vật lý 11 – GV …") không phải bảng
            if bbox.y0 < 0.05 * page.rect.height and bbox.y1 < 0.20 * page.rect.height:
                continue
            if not save:
                table_rects.append(bbox)   # chỉ cần vùng bảng, không ghi ảnh ra đĩa
                continue
            if bbox.width * bbox.height > 0.7 * page_area:
                continue   # to bất thường — khả năng là viền trang
            # Nới 2pt mỗi phía cho khỏi cắt mất viền bảng
            clip = fitz.Rect(max(bbox.x0 - 2, page.rect.x0),
                             max(bbox.y0 - 2, page.rect.y0),
                             min(bbox.x1 + 2, page.rect.x1),
                             min(bbox.y1 + 2, page.rect.y1))
            if clip.width < 40 or clip.height < 15:
                continue
            pix = page.get_pixmap(matrix=fitz.Matrix(3, 3), clip=clip)
            fname = sharpen_image(pix.tobytes('png'),
                                  f'{uuid.uuid4().hex[:8]}_p{page_num}_tbl{ti}.png')
            table_imgs.append({'y0': bbox.y0, 'fname': fname, 'rect': bbox})
            table_rects.append(bbox)
        except Exception:
            pass
    return table_imgs, table_rects


# Font Symbol (MathType/Word cũ) ghi ký tự Hy Lạp/toán vào vùng PUA U+F000+mã ASCII:
# \uf077 = ω, \uf06a = φ, \uf070 = π … → đổi về Unicode để đọc được và để
# unicode_to_latex xử lý như ký tự thường
_SYMBOL_PUA = {0xF000 + ord(k): v for k, v in {
    'a': 'α', 'b': 'β', 'g': 'γ', 'd': 'δ', 'e': 'ε', 'f': 'φ', 'j': 'φ', 'h': 'η',
    'l': 'λ', 'm': 'μ', 'n': 'ν', 'p': 'π', 'q': 'θ', 'r': 'ρ', 's': 'σ', 't': 'τ',
    'w': 'ω', 'x': 'ξ', 'k': 'κ', 'c': 'χ', 'y': 'ψ', 'z': 'ζ', 'u': 'υ',
    'D': 'Δ', 'W': 'Ω', 'F': 'Φ', 'S': 'Σ', 'P': 'Π', 'L': 'Λ', 'Q': 'Θ', 'G': 'Γ', 'Y': 'Ψ',
}.items()}
_SYMBOL_PUA.update({0xF0B1: '±', 0xF0B4: '×', 0xF0B8: '÷', 0xF0B9: '≠', 0xF0BB: '≈',
                    0xF0A3: '≤', 0xF0B3: '≥', 0xF0A5: '∞', 0xF0AE: '→', 0xF0D6: '√',
                    0xF0F2: '∫', 0xF0B0: '°', 0xF0B7: '·', 0xF0D1: '∇', 0xF0B6: '∂',
                    0xF0E5: '∑', 0xF0A4: '/', 0xF0BC: '…', 0xF0AD: '↑', 0xF0AF: '↓',
                    0xF0DE: '⇒', 0xF0DB: '⇔', 0xF02D: '−', 0xF02B: '+', 0xF03D: '='})


def _symbol_pua_to_unicode(text: str) -> str:
    return text.translate(_SYMBOL_PUA) if any(0xF000 <= ord(c) <= 0xF0FF for c in text) else text


def _row_fragments_to_text(frags: List[dict]) -> str:
    """Ghép các mảnh chữ CÙNG HÀNG (đã sắp theo x) thành 1 dòng.
    Phân số xếp chồng (tử nhỏ phía trên, mẫu ngay dưới, cùng cột x) → 'tử/mẫu':
    'A. x = 5cos(5πt −' + 'π' (trên) + '2) cm.' (dưới) → 'A. x = 5cos(5πt − π/2) cm.'
    Trước đây mỗi mảnh là 1 dòng riêng → '2) cm.' bị coi là Câu 2, 'Câu 1.' đứng
    một mình không khớp QUESTION_PATTERN nên cả câu 1–7 dính vào phần dẫn."""
    if len(frags) == 1:
        return frags[0]['text']
    main_sz = max(f['sz'] for f in frags)
    used = [False] * len(frags)
    parts = []
    for i, f in enumerate(frags):
        if used[i]:
            continue
        piece = f['text']
        fh = f['y1'] - f['y0']
        fw = f['x1'] - f['x0']
        if f['sz'] < 0.85 * main_sz:
            fc = (f['y0'] + f['y1']) / 2
            # tìm MẪU SỐ: mảnh khác nằm dưới tử, gần cùng cột x (tử căn giữa trên mẫu)
            for j in range(i + 1, len(frags)):
                if used[j]:
                    continue
                g = frags[j]
                gc = (g['y0'] + g['y1']) / 2
                if gc <= fc + 0.5 * fh:
                    continue
                if abs(g['x0'] - f['x0']) > max(6.0, 0.5 * fw):
                    continue
                ov = min(f['x1'], g['x1']) - max(f['x0'], g['x0'])
                if ov < 0.5 * min(fw, g['x1'] - g['x0']):
                    continue
                piece = f"{f['text']}/{g['text']}"
                used[j] = True
                break
        used[i] = True
        parts.append(piece)
    return re.sub(r'[ \t]{2,}', ' ', ' '.join(p for p in parts if p)).strip()


_QSTART_FRAG_RE = re.compile(r'^\s*(?:' + _qkind.SAO + r'\s*)?(?:Câu(?:\s*hỏi)?|CÂU(?:\s*HỎI)?)\s*\d+\s*(?:' + _qkind.SAO + r')?\s*[.:]')


def _page_text_lines(page, inside_table) -> List[dict]:
    """Dòng chữ của trang theo ĐÚNG thứ tự đọc: bbox từng DÒNG (get_text('dict')),
    sắp theo (cột, y, x). Các MẢNH cùng hàng (chồng lấn theo chiều dọc với mảnh
    chữ lớn nhất của hàng) được gộp thành 1 dòng — PDF từ Word tách 'Câu 1.' và
    nội dung câu, mỗi ký hiệu công thức, tử/mẫu phân số thành mảnh riêng.
    Trước đây sắp theo y-tâm-của-cả-block → đề 2 cột bị trộn và mọi dòng trong
    1 block chung 1 y (phương án nhảy lên trên đề)."""
    from core.figure_rules import bold_chars, bold_first, bold_frac
    frags = []
    try:
        d = page.get_text('dict')
    except Exception:
        d = {'blocks': []}
    for b in d.get('blocks', []):
        if b.get('type', 0) != 0:
            continue
        for ln in b.get('lines', []):
            spans = ln.get('spans', [])
            text = nfc(''.join(sp.get('text', '') for sp in spans)).strip()
            if not text:
                continue
            x0, y0, x1, y1 = ln.get('bbox', (0, 0, 0, 0))
            if inside_table((x0, y0, x1, y1)):
                continue   # đã thành ảnh bảng — bỏ text vỡ
            sz = max((sp.get('size', 0) or 0) for sp in spans) or (y1 - y0)
            frags.append({'x0': x0, 'y0': y0, 'x1': x1, 'y1': y1, 'sz': sz,
                          'text': _symbol_pua_to_unicode(text), 'dam': bold_chars(spans),
                          'dam0': bold_first(spans)})
    if not frags:
        return []
    # Đề 2 cột: mỗi nửa có ≥8 mảnh nằm trọn, chiếm ≥30% số mảnh và phủ ≥35%
    # chiều cao trang — lưới phương án "A. … B. …" 2 cái/dòng chỉ có vài dòng
    # bên phải, KHÔNG phải 2 cột
    mid = page.rect.width / 2
    left = [f for f in frags if f['x1'] <= mid + 5]
    right = [f for f in frags if f['x0'] >= mid - 5]

    def _span(fs):
        return (max((f['y0'] + f['y1']) / 2 for f in fs)
                - min((f['y0'] + f['y1']) / 2 for f in fs)) if fs else 0
    # 2 cột THẬT có rãnh giữa: gần như không mảnh nào vắt ngang giữa trang. Đề 1 cột
    # với lưới phương án "A. … B. …" + công thức vỡ mảnh bên phải từng bị nhận nhầm
    # 2 cột (trang có 23/118 mảnh vắt ngang) → phương án B/D bị đẩy xuống cuối trang
    cross = [f for f in frags if f['x0'] < mid - 5 and f['x1'] > mid + 5]
    min_h = 0.35 * page.rect.height
    two_col = (len(left) >= 8 and len(right) >= 8
               and len(left) >= 0.3 * len(frags) and len(right) >= 0.3 * len(frags)
               and _span(left) >= min_h and _span(right) >= min_h
               and len(cross) <= max(2, 0.05 * len(frags)))
    for f in frags:
        f['col'] = (1 if f['x0'] >= mid - 5 else 0) if two_col else 0

    # Gộp hàng: mảnh chồng lấn dọc ≥ 40% chiều cao (so với mảnh lớn nhất hàng)
    lines = []
    for col in sorted({f['col'] for f in frags}):
        cf = sorted((f for f in frags if f['col'] == col), key=lambda f: (f['y0'], f['x0']))
        rows: List[List[dict]] = []
        for f in cf:
            placed = False
            for row in rows[-3:]:          # chỉ cần dò vài hàng gần nhất
                a = max(row, key=lambda r: r['sz'])
                ov = min(a['y1'], f['y1']) - max(a['y0'], f['y0'])
                if ov >= 0.4 * min(a['y1'] - a['y0'], f['y1'] - f['y0']):
                    row.append(f)
                    placed = True
                    break
            if not placed:
                rows.append([f])
        for row in rows:
            row.sort(key=lambda f: f['x0'])
            # "Câu N" mở đầu một luồng chữ BÊN PHẢI, cách xa phần chữ bên trái (câu
            # đặt cạnh bảng Đúng-Sai của câu trước) → hàng riêng, không thì mất mốc
            # "Câu N" và hình của câu đó rơi sang câu trước
            parts = [[row[0]]]
            for f in row[1:]:
                if _QSTART_FRAG_RE.match(f['text']) and f['x0'] - parts[-1][-1]['x1'] > 20:
                    parts.append([f])
                else:
                    parts[-1].append(f)
            for part in parts:
                a = max(part, key=lambda r: r['sz'])
                x0 = min(f['x0'] for f in part)
                lines.append({'y': (a['y0'] + a['y1']) / 2, 'x': x0, 'x0': x0,
                              'x1': max(f['x1'] for f in part), 'col': col,
                              'y0': min(f['y0'] for f in part), 'y1': max(f['y1'] for f in part),
                              'dam': bold_frac(part), 'dam0': part[0]['dam0'], 'manh': [f['text'] for f in part],
                              'text': _row_fragments_to_text(part), 'imgs': []})
    lines.sort(key=lambda l: (l['col'], round(l['y'], 1), l['x']))
    return lines


def _pdf_page_items(pdf_doc, page_num: int, save_images: bool = True,
                    y_range=None, meta: dict = None) -> list:
    """Items (text, [ảnh]) của MỘT trang PDF theo thứ tự đọc — dùng chung cho
    import_pdf (cả file) và đọc-bù từng trang khi Gemini Vision bị chặn.
    save_images=False: chỉ lấy chữ (ảnh đã được trích ở lượt import_file trước đó).
    meta (import_pdf truyền): ghi thêm MỐC CÂU theo thứ tự đọc + hình thuộc mốc nào
    — để ghép hình với kết quả AI theo vị trí thật (quy tắc G5), không qua cấu trúc
    câu của bản đọc thường (trang bố cục lạ có thể dựng sai câu)."""
    import fitz  # noqa: F401 — giữ import cục bộ như import_pdf
    page = pdf_doc[page_num]
    page_h = page.rect.height
    items: list = []

    # Logo chìm của tác giả (ảnh trang trí lặp) không được lẫn vào ảnh bảng/hình cắt ra
    if save_images:
        try:
            if len((page.get_text('text') or '').strip()) >= 50:
                from core.figure_rules import hide_decor_images
                hide_decor_images(page)
        except Exception:
            pass

    # Bảng số liệu → ảnh; text ruột bảng sẽ bị loại khỏi luồng text
    table_imgs, table_rects = _extract_table_images(page, page_num, save=save_images)

    # Vùng HÌNH theo bộ quy tắc chung (core/figure_rules C1–C2) — chữ nằm TRONG hình
    # (nhãn trục "x(cm)", "t(s)", "O", nhãn R1/E…) thuộc về hình, bỏ khỏi luồng chữ
    fig_rects: list = []
    try:
        from core.figure_rules import figure_rects
        fig_rects = figure_rects(page, extra_tables=table_rects)
    except Exception as e:
        print(f'[figure_rules] trang {page_num + 1}: {e}', flush=True)

    def _inside(b, rects, frac):
        bx0, by0, bx1, by1 = b[0], b[1], b[2], b[3]
        area = max((bx1 - bx0) * (by1 - by0), 1e-6)
        for tr in rects:
            iw = max(0.0, min(bx1, tr.x1) - max(bx0, tr.x0))
            ih = max(0.0, min(by1, tr.y1) - max(by0, tr.y0))
            if iw * ih > frac * area:
                return True
        return False

    def _inside_table(b):
        return (bool(table_rects) and _inside(b, table_rects, 0.5)) or \
               (bool(fig_rects) and _inside(b, fig_rects, 0.6))

    text_blocks = _page_text_lines(page, _inside_table)
    cuoi = (meta or {}).get('giai_cuoi')         # lời giải, bảng đáp án dồn cuối tệp: không phải đề
    if cuoi and page_num >= cuoi[0]:
        y_cuoi = cuoi[1] - 2 if page_num == cuoi[0] else 0
        text_blocks = [tb for tb in text_blocks if tb['y0'] < y_cuoi]
        table_imgs = [t for t in table_imgs if t.get('rect') is not None and t['rect'].y0 < y_cuoi]
    else:
        y_cuoi = None
    # Chữ CHẠY của tác giả ở mép trang (tiêu đề/chân trang lặp nhiều trang) → bỏ
    try:
        from core.pdf_word_figures import bo_chu_chay
        text_blocks = bo_chu_chay(text_blocks, pdf_doc, page.rect.height)
        # Dòng CHỈ là quảng bá ("TAILIEUONTHI.NET" chìm giữa trang, "Fanpage: …")
        from core.figure_rules import is_brand_line
        text_blocks = [tb for tb in text_blocks if not is_brand_line(tb['text'])]
    except Exception:
        pass

    if not save_images:
        if y_range:
            text_blocks = [tb for tb in text_blocks if y_range[0] <= tb['y'] < y_range[1]]
        return [(tb['text'], []) for tb in text_blocks]

    # ── BỘ QUY TẮC GẮN HÌNH (core/figure_rules G1–G4): hình thuộc câu có dòng
    # "Câu N" NGANG HÀNG hình, không thì câu gần nhất phía trên đỉnh hình; phía
    # trên chưa có câu nào → câu đang dở từ trang trước. Hình của câu dẫn "Sử dụng
    # … cho câu 4 và 5" được đánh dấu để bước câu ghép chuyển đúng hình vào nhóm.
    from core.figure_rules import (page_figures, owner_row, is_anchor_text, theory_rows, STEM_IMG_SUFFIX, QSTART_RE, _band_text)
    anchors = {i for i, tb in enumerate(text_blocks) if is_anchor_text(tb['text'])}
    # G6: đang ở lý thuyết / ví dụ / câu hỏi mang từ trang này sang trang sau; đầu tài liệu chưa có câu nào = lý thuyết
    tt = (meta if meta is not None else {}).setdefault('_tt', {'o': 'lt', 'pa': False, 'dam': False})
    theory = theory_rows(text_blocks, anchors, tt, page_h)
    # Lời giải in sẵn: hàng nào là lời giải, hình nào nằm trong vùng lời giải (đuôi _giai.png → solution_images)
    may = (meta or {}).get('giai_may')
    dong_giai: dict = {}                         # hàng → 'mo' | 'tiep'
    chu_giai: list = []                          # (y, hàng của câu | None) mỗi lần ĐỔI trạng thái, để biết một hình nằm trong lời giải của câu nào
    if may is not None:
        cau = None
        if may.trong:
            chu_giai.append((0.0, None, True))
        for i, tb in enumerate(text_blocks):
            b = may.buoc(tb['text'], tb['dam'])
            if b in ('mo', 'tiep') and (may.cau or b == 'tiep'):
                dong_giai[i] = b
                if b == 'mo':
                    chu_giai.append((tb['y0'], cau, True))
            elif b in ('cau', 'phan'):
                cau = i
                chu_giai.append((tb['y0'], i, False))
        anchors -= set(dong_giai)
        theory -= set(dong_giai)

    def _trong_giai(rect):
        """Hình nằm dưới dòng "Lời giải" của câu nào: (True, hàng mở câu | None = câu dở từ trang trước); không phải → (False, None)."""
        if may is None or any(tb['col'] for tb in text_blocks):
            return False, None
        cuoi_ = [x for x in chu_giai if x[0] <= rect.y0 + 8]
        return (True, cuoi_[-1][1]) if cuoi_ and cuoi_[-1][2] else (False, None)
    anchor_rows = sorted(anchors | theory)      # text_blocks đã theo thứ tự đọc
    doc_has_anchors = bool(anchors) or bool((meta or {}).get('doc_has_anchors'))
    head_imgs: List[str] = []          # hình của câu dở từ trang trước (G4)
    img_x: dict = {}                   # x0 từng hình → hình cùng dòng sắp trái → phải
    base = (meta or {}).get('_base', 0)

    def _is_stem_row(row) -> bool:
        return row is not None and row in anchors and not QSTART_RE.match(text_blocks[row]['text'])

    def _owner_global(row) -> int:
        """Chỉ số mốc (toàn tài liệu) sở hữu hình đặt ở hàng row; -1 = trước mọi mốc."""
        if row is None:
            return base - 1
        ks = [k for k, ar in enumerate(anchor_rows) if ar <= row]
        return base + ks[-1] if ks else base - 1

    def _place(fname, row, option=None):
        if row is None or not text_blocks:
            head_imgs.append(fname)
        else:
            text_blocks[row]['imgs'].append(fname)
        if meta is not None:
            meta['fig_owner'][fname] = _owner_global(row)
            if option:
                meta['fig_option'][fname] = option

    def _fallback_row(rect):
        """Tài liệu KHÔNG có mốc "Câu" (phiếu lý thuyết, đề đánh số "1." "2."…):
        như cũ — dòng gần nhất phía trên hình. Tài liệu CÓ mốc mà trang này không có
        câu nào bắt đầu → hình của câu đang dở (None)."""
        if doc_has_anchors or not text_blocks:
            return None
        above = [i for i, tb in enumerate(text_blocks) if tb['y'] <= rect.y0 + 4]
        return max(above, key=lambda i: text_blocks[i]['y']) if above else 0

    for tinfo in table_imgs:
        r = tinfo.get('rect')
        fname = tinfo['fname']
        la_giai, hang_cau = _trong_giai(r) if r is not None else (False, None)
        if la_giai:
            ten = fname[:-4] + _giai.HINH_GIAI
            try:
                os.replace(os.path.join(IMG_DIR, fname), os.path.join(IMG_DIR, ten))
                fname = ten
            except OSError:
                pass
            _place(fname, hang_cau)
            continue
        if anchors or theory:
            row = owner_row(r, text_blocks, page.rect.width, anchors, page.rect.height, theory)
        else:
            row = _fallback_row(r)
        if _is_stem_row(row):
            stem_name = fname[:-4] + STEM_IMG_SUFFIX
            try:
                os.replace(os.path.join(IMG_DIR, fname), os.path.join(IMG_DIR, stem_name))
                fname = stem_name
            except OSError:
                pass
        _place(fname, row)

    try:
        figs = page_figures(page, text_blocks, extra_tables=table_rects, theory=theory)
    except Exception as e:
        print(f'[figure_rules] trang {page_num + 1}: {e}', flush=True)
        figs = []
    for k, fig in enumerate(figs):
        if y_cuoi is not None and fig['rect'].y0 >= y_cuoi:
            continue                             # hình của phần lời giải cuối tệp: chưa biết thuộc câu nào
        row = fig['row']
        la_giai, hang_cau = _trong_giai(fig['rect'])
        if la_giai:
            row = hang_cau
        elif row is None and not anchors:
            row = _fallback_row(fig['rect'])
        # Hình thuộc câu dẫn "Sử dụng … cho câu 4 và 5" → tên đuôi _chung.png để
        # bước câu ghép (shared_stem) chuyển đúng hình này vào nhóm
        suffix = _giai.HINH_GIAI if la_giai else STEM_IMG_SUFFIX if _is_stem_row(row) else '.png'
        fname = f'{uuid.uuid4().hex[:8]}_p{page_num}_fig{k}{suffix}'
        try:
            with open(os.path.join(IMG_DIR, fname), 'wb') as fh:
                fh.write(fig['png'])
        except Exception:
            continue
        img_x[fname] = fig['rect'].x0
        _place(fname, row, None if la_giai else fig.get('option'))

    if meta is not None:
        for ar in anchor_rows:
            t = text_blocks[ar]['text'].strip()
            m = QSTART_RE.match(t)
            lt = ar in theory
            num = int(re.search(r'\d+', m.group(0)).group(0)) if m and not lt else 0
            meta['anchors'].append({'num': num, 'kind': 'lt' if lt else 'q' if m else 'stem', 'head': ' '.join(t.split())[:120],
                                    'text': _band_text(text_blocks, ar, anchors | theory)[:200]})
        meta['_base'] = base + len(anchor_rows)

    if head_imgs:
        head_imgs.sort(key=lambda f: img_x.get(f, -1))
        items.append(('', head_imgs))
    for i, tb in enumerate(text_blocks):
        tb['imgs'].sort(key=lambda f: img_x.get(f, -1))
        items.append((tb['text'], tb['imgs'], {'ly_thuyet': True}) if i in theory else
                     (tb['text'], tb['imgs'], {'giai': dong_giai[i]}) if i in dong_giai else (tb['text'], tb['imgs']))
    return items


def _quet_giai(duong: str):
    """Bố cục lời giải in sẵn của PDF (core/giai_san), None nếu tệp không có lời giải, đáp án."""
    try:
        bc = _giai.quet_pdf(duong)
        return bc if bc.can else None
    except Exception as e:  # noqa: BLE001
        print(f'[lời giải có sẵn] {e!r}', flush=True)
        return None


def import_pdf(filepath: str) -> Document:
    import fitz

    doc = Document()
    doc.title = os.path.splitext(os.path.basename(filepath))[0]
    items: List[Tuple[str, List[str]]] = []

    pdf_doc = None
    # Mốc câu + chủ sở hữu từng hình (core/figure_rules) — Vision dùng để ghép hình (G5)
    meta = {'anchors': [], 'fig_owner': {}, 'fig_option': {}, '_base': 0}
    bc = _quet_giai(filepath)
    if bc is not None:
        meta.update(giai_cuoi=bc.cuoi, **({'giai_may': _giai.May()} if bc.co else {}))
        doc._giai = {'bc': bc, 'day': _giai.doc_cuoi(bc.hang_cuoi)}
    try:
        pdf_doc = fitz.open(filepath)
        try:
            meta['doc_has_anchors'] = any(
                re.search(r'(?m)^\s*(?:Câu(?:\s*hỏi)?|Bài)\s*\d+', nfc(pdf_doc[i].get_text()))
                for i in range(len(pdf_doc)))
        except Exception:
            meta['doc_has_anchors'] = False
        for page_num in range(len(pdf_doc)):
            items.extend(_pdf_page_items(pdf_doc, page_num, meta=meta))
        doc._fig_meta = meta
    except Exception:
        # Lỗi giữa chừng → thử fallback pdfplumber, bỏ items dở của fitz
        items.clear()
        try:
            import pdfplumber
            with pdfplumber.open(filepath) as pdf:
                for page in pdf.pages:
                    text = page.extract_text() or ''
                    for line in text.split('\n'):
                        if line.strip():
                            items.append((line.strip(), []))
        except Exception:
            pass
    finally:
        # Đóng cả khi exception — handle mở giữ file trên Windows, chặn xoá uploads/
        if pdf_doc is not None:
            try:
                pdf_doc.close()
            except Exception:
                pass

    _build_sections_from_items(doc, items)
    return doc


def _pdf_pages_sections(pdf_path: str, page_nums: List[int], y_range=None, bc=None) -> list:
    """Đọc THƯỜNG (lớp chữ) các trang chỉ định → list section dict cùng dạng JSON
    Vision, để thay thế trang bị Gemini chặn (finish_reason 'recitation').
    Ảnh không lấy lại ở đây — _json_to_document gắn lại từ bộ ảnh của import_file.
    Trang scan không có lớp chữ → [].
    bc: bố cục lời giải in sẵn — dòng lời giải không được dính vào đề, phần đuôi của câu trang trước bỏ."""
    import fitz
    items: list = []
    meta = {'giai_cuoi': bc.cuoi} if bc is not None else None
    pdf_doc = None
    try:
        pdf_doc = fitz.open(pdf_path)
        for pn in page_nums:
            if 0 <= pn < len(pdf_doc):
                them = _pdf_page_items(pdf_doc, pn, save_images=False, y_range=y_range, meta=meta)
                if bc is not None and bc.co:
                    noi = bc.trang[pn]['noi'] and not (y_range and y_range[0] > 0)
                    may = _giai.May()
                    may.cau, may.trong = noi, noi and bc.trang[pn]['noi_giai']
                    them = _giai.danh_dau(them, may, bo_dau=noi and len(page_nums) == 1)
                items.extend(them)
    except Exception as e:
        print(f'[đọc thường trang {page_nums}] {e}', flush=True)
        return []
    finally:
        if pdf_doc is not None:
            try:
                pdf_doc.close()
            except Exception:
                pass
    if not any((it[0] or '').strip() for it in items):
        return []
    tmp = Document()
    _build_sections_from_items(tmp, items)
    out = []
    for sec in tmp.sections:
        qs = [{'number': q.number, 'text': q.text, 'options': list(q.options),
               'sub_items': list(q.sub_items), 'kind': q.kind, **({'bai': True} if getattr(q, '_bai', False) else {})} for q in sec.questions]
        if qs or (sec.intro or '').strip():
            out.append({'type': sec.type, 'label': sec.label, 'intro': sec.intro or '',
                        'questions': qs})
    return out


# ── Xây dựng sections từ danh sách items (dùng cho import thông thường) ──

def _build_sections_from_items(doc: Document, items):
    """items: [(text, [img_filename...])] hoặc [(text, imgs, meta)].
    meta = {'option_texts': [...], 'option_images': [[...], ...]} cho BẢNG PHƯƠNG ÁN
    (lưới 2×2 trong Word) — mỗi ô một phương án + hình của ô đó.
    Hình ở dòng phương án → option_images (câu "4 phương án là 4 đồ thị"); hình chưa
    có câu đích (đứng trước "Câu 1", dòng dẫn) → chờ gắn vào câu kế tiếp, không bỏ."""
    current_section: Optional[Section] = None
    current_question: Optional[Question] = None
    q_number = 1
    nhan_cau = False                       # câu đang dở mở bằng chữ "Câu n" (không phải số trần)
    pending_imgs: List[str] = []

    def flush_question():
        nonlocal current_question
        if current_question and current_section and (
                current_question.text or current_question.options
                or current_question.has_images()):
            rescue_options_from_text(current_question)
            current_question.ensure_option_images()
            current_section.questions.append(current_question)
            current_question = None

    def flush_section():
        nonlocal current_section, q_number
        flush_question()
        if current_section and (current_section.questions or current_section.intro or current_section.images
                                or (current_section.is_theory and current_section.label)):
            doc.sections.append(current_section)
        current_section = None
        q_number = 1

    # Mục lý thuyết xen giữa các ví dụ (G6) → phần riêng; hình của nó ở lại đó, không chờ câu sau
    muc_lt: Optional[Section] = None
    loai_truoc = 'khac'

    def trong_lt() -> bool:
        return muc_lt is not None and current_section is muc_lt and current_question is None

    def attach_images(img_filenames, target):
        for fname in img_filenames or []:
            if target is not None:
                target.images.append(Image(filename=fname))
            else:
                pending_imgs.append(fname)

    def add_options(q, texts, img_lists=None):
        q.ensure_option_images()
        for i, t in enumerate(texts):
            q.options.append(t)
            files = (img_lists[i] if img_lists and i < len(img_lists) else []) or []
            q.option_images.append([Image(filename=f) for f in files])

    def dong_duoi(i):
        """Chữ của mấy dòng đứng dưới dòng thứ i, tới mục lý thuyết / lời giải / bảng phương án thì dừng."""
        ra = []
        for it in items[i + 1:i + 9]:
            mt = it[2] if len(it) > 2 and it[2] else {}
            if mt.get('giai') or mt.get('ly_thuyet') or mt.get('option_texts'):
                return ra + ['PHẦN']
            ra.append((it[0] or '').strip())
        return ra

    for i_dong, item in enumerate(items):
        raw_text, img_list = item[0], list(item[1] or [])
        meta = item[2] if len(item) > 2 and item[2] else {}
        line = (raw_text or '').strip()

        # Dòng thuộc lời giải in sẵn (core/giai_san): về lời giải của câu, không dính vào đề
        if meta.get('giai'):
            if current_question is not None:
                current_question.ai_solution += ('\n' if current_question.ai_solution else '') + (
                    (_giai.nhan(line) or ('', line))[1] if meta['giai'] == 'mo' else line)
                current_question.solution_images += [Image(filename=f) for f in img_list]
            continue

        # Bảng phương án (ô = "A." + hình) thuộc câu hiện tại
        if meta.get('option_texts'):
            if current_section is None:
                current_section = Section(type='khac', label='')
            if current_question is None:
                current_question = Question(number=q_number, text='')
            letters = meta.get('option_letters') or 'ABCD'
            texts = [f'{L}. {_clean_option_text(t)}'.rstrip()
                     for L, t in zip(letters, meta['option_texts'])]
            add_options(current_question, texts, meta.get('option_images'))
            continue

        if not line and img_list:
            if trong_lt():
                muc_lt.images += [Image(filename=f) for f in img_list]
            else:
                attach_images(img_list, current_question)
            continue
        if not line:
            continue

        stype = detect_section_type(line)
        if stype and len(line) < 120:
            flush_section()
            current_section = Section(type=stype, label=line,
                                      is_theory=(stype == 'ly_thuyet'))
            q_number = 1
            pending_imgs.extend(img_list)
            continue

        if meta.get('ly_thuyet'):
            if not trong_lt() or muc_lt.intro or muc_lt.images:
                if current_section is not None and current_section is not muc_lt:
                    loai_truoc = 'khac' if current_section.type == 'ly_thuyet' else current_section.type
                flush_section()
                current_section = muc_lt = Section(type='ly_thuyet', label=line, is_theory=True)
            else:
                muc_lt.label += ' ' + line             # hai dòng tiêu đề liền nhau
            muc_lt.images += [Image(filename=f) for f in img_list]
            continue

        if current_section is None:
            current_section = Section(type='khac', label='')

        m_q = match_question(line)
        co_nhan_cau = bool(_CAU_PREFIX_RE.match(_qkind.bo_sao(line)))
        if m_q and not co_nhan_cau and nhan_cau and current_question is not None \
                and int(m_q.group(1)) not in (1, current_question.number + 1) \
                and len(current_question.options) < 2 and len(current_question.sub_items) < 4:
            m_q = None                    # đề đánh "Câu n" mà dòng vắt mở bằng con số lạc dãy: "…góc 30⁰. Giá trị của F" đọc ra "300. Giá trị…"
                                          # (câu đang dở đã đủ phương án thì con số ấy mở câu mới thật)
        bai = None if m_q or not re.match(r'\W*b[àa]i\b', line, re.I) else _qkind.la_bai_tap(
            line, sau=dong_duoi(i_dong), truoc=current_question.number if getattr(current_question, '_bai', False) else None)
        ex_hit = None if m_q or bai else _qkind.detect(line)
        if ex_hit is not None and not ex_hit[0]:
            ex_hit = None
        if m_q or bai or ex_hit:
            if trong_lt():
                if muc_lt.intro or muc_lt.images:
                    flush_section()
                    current_section = Section(type=loai_truoc, label='')
                else:                                  # "DẠNG 1: …" rồi tới câu ngay: chỉ là tên phần
                    muc_lt.type, muc_lt.is_theory = loai_truoc, False
                muc_lt = None
            flush_question()
            nhan_cau = co_nhan_cau
            if m_q:
                q_number = int(m_q.group(1))
                current_question = Question(number=q_number, text=m_q.group(2).strip())
            elif bai:
                q_number = bai[0]
                current_question = Question(number=q_number, text=bai[1])
                current_question._bai = True        # "Bài n." đánh số riêng, không so với dãy "Câu n."
            else:
                q_number = ex_hit[1] if ex_hit[1] is not None else q_number
                current_question = Question(number=q_number, text=ex_hit[2].strip(),
                                            kind=_qkind.VI_DU)
            if pending_imgs:              # hình đứng TRƯỚC dòng "Câu N" thuộc câu này
                attach_images(list(pending_imgs), current_question)
                pending_imgs.clear()
            attach_images(img_list, current_question)
            continue

        if current_question:
            m_opt = OPTION_PATTERN.match(line)
            multi = split_multi_options(line)
            if m_opt or (len(multi) >= 2 and all(OPTION_PATTERN.match(p) for p in multi)):
                parts = multi if len(multi) >= 2 else [line]
                texts = []
                for part in parts:
                    mo = OPTION_PATTERN.match(part)
                    if mo:
                        texts.append(
                            f'{mo.group(1).upper()}. {_clean_option_text(mo.group(2))}'.rstrip())
                if img_list and len(img_list) == len(texts):
                    # "A. .B. .C. .D. ." + 4 hình trong cùng đoạn → mỗi phương án 1 hình
                    add_options(current_question, texts, [[f] for f in img_list])
                elif img_list and len(texts) == 1:
                    add_options(current_question, texts, [img_list])
                else:
                    add_options(current_question, texts)
                    attach_images(img_list, current_question)
                continue

            m_sub = SUB_ITEM_PATTERN.match(line)
            if m_sub and (current_section.type in ('dung_sai', 'khac')
                          or current_question.kind == _qkind.VI_DU):
                current_question.sub_items.append(
                    f'{m_sub.group(1)}. {m_sub.group(2).strip()}')
                attach_images(img_list, current_question)
                continue

            # Hàng bảng Markdown nối bằng \n để giữ cấu trúc bảng
            sep = '\n' if (line.startswith('|') or current_question.text.rstrip().endswith('|')) else ' '
            current_question.text = (current_question.text + sep + line) if current_question.text else line
            attach_images(img_list, current_question)
        else:
            if trong_lt():
                muc_lt.intro += ('\n' + line if muc_lt.intro else line)
                muc_lt.images += [Image(filename=f) for f in img_list]
                continue
            current_section.intro += (' ' + line if current_section.intro else line)
            pending_imgs.extend(img_list)

    flush_section()
    if pending_imgs:                      # hết tài liệu mà còn hình → câu cuối
        last_q = next((sc.questions[-1] for sc in reversed(doc.sections) if sc.questions), None)
        if last_q:
            attach_images(list(pending_imgs), last_q)
        pending_imgs.clear()

    if not doc.sections:
        sec = Section(type='khac', label='Nội dung')
        sec.intro = '\n'.join((t[0] or '') for t in items[:50])
        doc.sections.append(sec)

    _infer_doc_type(doc)


def _infer_doc_type(doc: Document):
    types = {s.type for s in doc.sections}
    if 'trac_nghiem_lua_chon' in types or 'dung_sai' in types:
        doc.doc_type = 'de_thi'
    elif 'ly_thuyet' in types:
        doc.doc_type = 'phieu_bai_tap'
    else:
        doc.doc_type = 'khac'


def _build_sections_from_lines(doc: Document, lines: List[str], image_map: dict):
    items = [(line, []) for line in lines if line]
    _build_sections_from_items(doc, items)


# ── Gemini Vision → JSON import ───────────────────────────────────
#
# Thay vì: ảnh → free text → regex parser (brittle)
# Làm:     ảnh → Gemini Vision → JSON có cấu trúc → Document
#
# Lợi ích: không còn regex parser, không còn chuyện nhảy sai câu/mất đáp án.

# Câu ghép: 1 đoạn dữ liệu dùng cho 2–3 câu liên tiếp. AI tách sẵn vào
# "shared_context" của câu ĐẦU nhóm; core/shared_stem.py vẫn chạy sau để bắt
# các trường hợp AI để đoạn dữ liệu dính đuôi câu trước.
_SHARED_STEM_RULE = (
    "CÂU GHÉP (1 đoạn dữ liệu dùng chung cho nhiều câu liên tiếp), ví dụ:\n"
    '  "Sử dụng dữ liệu sau để trả lời Câu 5 và Câu 6: Độ dịch chuyển của một vật… như hình vẽ."\n'
    '  "Dùng thông tin sau cho câu 3 và câu 4: …"   "Dữ liệu cho Câu 1-2. …"\n'
    '- Đặt NGUYÊN VĂN cả đoạn đó (kể cả câu "Sử dụng dữ liệu sau…") vào trường\n'
    '  "shared_context" của câu ĐẦU nhóm (Câu 5), kèm "shared_for": [5, 6].\n'
    '- "text" của Câu 5 CHỈ là câu hỏi riêng của Câu 5. Câu 6 KHÔNG cần lặp lại đoạn dữ liệu.\n'
    "- TUYỆT ĐỐI KHÔNG gắn đoạn dữ liệu vào đuôi câu đứng trước (Câu 4), vào phương án D\n"
    '  hay ý d) của câu trước, và KHÔNG bỏ đoạn đó. Hình/bảng của đoạn dữ liệu cũng thuộc\n'
    '  "shared_context" (ký hiệu {{IMG_n}} nếu có thì để trong shared_context).\n\n'
)

# Ví dụ / bài mẫu ≠ câu hỏi (core/question_kind.py). AI phải giữ đủ MỌI ví dụ: ví dụ
# chỉ có hình + ý a, b, c (không có A/B/C/D) từng bị bỏ sót cả 2 ví dụ cuối trang.
_EXAMPLE_RULE = (
    "VÍ DỤ / BÀI MẪU (khác với câu hỏi bài tập):\n"
    '- Mục mở đầu bằng "VÍ DỤ n", "Ví dụ n:", "Bài mẫu n", "Minh họa n" là VÍ DỤ: ghi thành 1 mục\n'
    '  riêng có "kind":"vi_du", "number": n (số của ví dụ), "text" KHÔNG lặp lại nhãn "VÍ DỤ n:".\n'
    '  Ý a., b., c. của ví dụ đưa vào "sub_items". Câu "Câu n." bình thường KHÔNG có trường kind.\n'
    '- Các ví dụ liền nhau đặt chung 1 phần (type tu_luan, label "VÍ DỤ" nếu đề không có tiêu đề).\n'
    '- Ý 1., 2., 3. (hoặc a., b.) của một ví dụ VẮT SANG TRANG SAU vẫn là ý của ví dụ đó:\n'
    '  KHÔNG ghi thành ví dụ / câu mới.\n'
    '- Câu đánh số HAI TẦNG "1.26", "1.27[BTVN]" (chủ đề.số): "number" ghi NGUYÊN chuỗi "1.26"\n'
    '  (trong dấu nháy), "text" không lặp lại số; nhãn nguồn [BTVN] giữ ở đầu text.\n'
    "- KHÔNG BỎ SÓT ví dụ nào, kể cả ví dụ chỉ gồm hình + các ý a, b, c (không có A/B/C/D).\n"
    '- Câu có dấu sao "Câu 31*.", "Câu 32(*):", "*Câu 33." (câu khó) là MỘT CÂU RIÊNG như mọi câu:\n'
    '  "number": 31, bỏ dấu sao. TUYỆT ĐỐI KHÔNG gộp vào câu đứng trước.\n'
    '- "Bài 4. Một thanh…", "Bài tập 2: …" là một câu riêng ("number": 4), kể cả khi đứng ở đầu trang,\n'
    '  trước tiêu đề PHẦN hay trước "Câu 1": ghi vào "questions" của một phần type tu_luan đặt ĐÚNG CHỖ\n'
    '  của nó, KHÔNG chép vào "intro", KHÔNG bỏ.\n'
    '- Tiêu đề lớn như "A. LÝ THUYẾT", "B. BÀI TẬP TÍNH TOÁN", "PHẦN A: CƠ BẢN" là "label" của\n'
    "  phần mới, TUYỆT ĐỐI không phải phương án A/B của câu đứng trước.\n\n"
)

VISION_JSON_PROMPT = (
    "Bạn là OCR chuyên đề thi Vật lý THPT Việt Nam. Hãy đọc toàn bộ nội dung trong ảnh.\n"
    "Trả về JSON hợp lệ DUY NHẤT — KHÔNG có text, markdown, hay ```json``` bên ngoài.\n\n"
    "Schema bắt buộc:\n"
    '{"sections":[{"type":"<loại>","label":"<tiêu đề phần>","intro":"<lý thuyết/dẫn đề nếu có>","questions":'
    '[{"number":<int>,"text":"<nội dung câu hỏi>","options":["A. ...","B. ...","C. ...","D. ..."],'
    '"sub_items":["a) ...","b) ...","c) ...","d) ..."]}]}]}\n\n'
    "Giá trị hợp lệ cho type: trac_nghiem_lua_chon | dung_sai | tra_loi_ngan | tu_luan | ly_thuyet | khac\n"
    '"options": chỉ có khi câu hỏi có lựa chọn A/B/C/D — điền đủ 4 đáp án, không bỏ qua.\n'
    'Phương án A/B/C/D PHẢI nằm trong "options", TUYỆT ĐỐI không để trong "text".\n'
    "Bảng/lưới 2×2 mà mọi ô bắt đầu bằng A./B./C./D. là BẢNG PHƯƠNG ÁN (không phải bảng số liệu)\n"
    '→ tách từng ô thành 1 phần tử của "options".\n'
    'Nếu 4 phương án là 4 HÌNH/ĐỒ THỊ (ô chỉ có chữ cái và hình): "options": ["A.","B.","C.","D."]\n'
    'và thêm "options_are_figures": true vào câu đó.\n'
    '"sub_items": chỉ có khi câu hỏi có mục a/b/c/d (phần đúng-sai) — điền đủ.\n\n'
    + _EXAMPLE_RULE + _SHARED_STEM_RULE +
    "QUY TẮC BẢNG SỐ LIỆU (KHÔNG ĐƯỢC BỎ BẢNG — mất bảng là mất dữ kiện đề):\n"
    "Câu hỏi có BẢNG (bảng số liệu thí nghiệm, bảng giá trị đo, bảng dữ kiện cho đề):\n"
    '- Chép ĐẦY ĐỦ mọi hàng/ô thành bảng Markdown ngay trong "text" của câu đó,\n'
    "  mỗi hàng bảng là 1 dòng, xuống dòng bằng \\n trong JSON string. Ví dụ:\n"
    '  "text": "Kết quả đo được cho trong bảng:\\n| F (N) | 1,0 | 2,0 | 3,0 |\\n| a (m/s2) | 0,5 | 1,0 | 1,5 |"\n'
    "- Ô bảng ghi số/chữ trần, KHÔNG bọc $...$ trong ô bảng.\n"
    "- NGOẠI LỆ: bảng có cột Đ/S (Đúng/Sai) KHÔNG phải bảng số liệu — đó là câu hỏi\n"
    '  đúng-sai: đưa từng nhận định vào "sub_items", bỏ cột Đ/S trống.\n\n'
    "QUY TẮC LATEX (QUAN TRỌNG NHẤT):\n"
    "Tất cả công thức, ký hiệu toán học → LaTeX bọc trong $ $\n"
    "TRONG CHUỖI JSON, mọi dấu backslash \\ phải viết THÀNH \\\\\\\\ (hai dấu):\n"
    '  Đúng:  "text": "Vật có khối lượng $m = 2$ kg, tốc độ $v_0 = 3$ m/s"\n'
    '  Đúng:  "text": "Gia tốc $a = \\\\frac{F}{m}$, quãng đường $S = \\\\frac{v^2 - v_0^2}{2a}$"\n'
    '  Đúng:  "options": ["A. $v = \\\\sqrt{2aS}$", "B. $\\\\frac{1}{2}mv^2$", "C. 6 m/s", "D. 8 m/s"]\n'
    '  SAI:   "text": "\\frac{a}{b}"  ← thiếu backslash thứ hai → JSON lỗi\n\n'
    "Ký hiệu hay dùng (nhớ viết double-backslash):\n"
    "  Phân số: \\\\frac{tử}{mẫu}  Căn: \\\\sqrt{x}  Mũ: x^2  Chỉ số: v_0  x_{12}\n"
    "  Chữ Hy Lạp: \\\\alpha \\\\beta \\\\gamma \\\\delta \\\\theta \\\\lambda \\\\mu \\\\omega \\\\Omega\n"
    "  \\\\Delta \\\\Phi \\\\Psi  Vector: \\\\vec{v} \\\\vec{F}  Điểm chấm: \\\\cdot\n"
    "  Tích phân: \\\\int  Tổng: \\\\sum  Pi: \\\\pi  Vô cực: \\\\infty\n"
    "  Dấu ×: \\\\times  Dấu ÷: \\\\div  Dấu ±: \\\\pm  Dấu ≈: \\\\approx\n\n"
    "Đơn vị giữ nguyên NGOÀI $ $: m, kg, s, N, J, W, Hz, Ω, μF, kV, cm, mm, rad, mol, K\n\n"
    "Ví dụ đúng:\n"
    '{"sections":[\n'
    '{"type":"trac_nghiem_lua_chon","label":"PHẦN I. TRẮC NGHIỆM LỰA CHỌN","intro":"","questions":[\n'
    '{"number":1,"text":"Một vật có khối lượng $m = 2$ kg chuyển động với $v_0 = 3$ m/s. Sau khi đi quãng đường $S = 4$ m thì dừng lại. Lực ma sát có độ lớn:","options":["A. 1,5 N","B. 2,25 N","C. 3 N","D. 4,5 N"],"sub_items":[]},\n'
    '{"number":2,"text":"Gia tốc rơi tự do $g = 10$ m/s$^2$. Thời gian rơi từ độ cao $h = 20$ m:","options":["A. $\\\\sqrt{2}$ s","B. 2 s","C. $2\\\\sqrt{2}$ s","D. 4 s"],"sub_items":[]}\n'
    ']},\n'
    '{"type":"dung_sai","label":"PHẦN II. ĐÚNG – SAI","intro":"","questions":[\n'
    '{"number":1,"text":"Cho vật dao động điều hòa với $\\\\omega = 10$ rad/s, biên độ $A = 5$ cm.","options":[],"sub_items":["a) Chu kỳ $T = \\\\frac{2\\\\pi}{\\\\omega} = 0,628$ s","b) Vận tốc cực đại $v_{max} = \\\\omega A = 0,5$ m/s","c) Gia tốc cực đại $a_{max} = \\\\omega^2 A = 5$ m/s$^2$","d) Năng lượng dao động $E = \\\\frac{1}{2}m\\\\omega^2 A^2$"]}\n'
    ']}\n'
    "]}\n\n"
    "Trả về JSON hợp lệ, không có gì khác:"
)


_PIL_LOAD_LOCK = threading.Lock()


def _rgb(img: PILImage.Image) -> PILImage.Image:
    """img.convert('RGB') an toàn đa luồng. Ảnh trang mở từ PNG nén được GIẢI NÉN LƯỜI;
    đọc từng trang chạy song song mà trang i còn ghép dải đầu trang i+1
    (_page_with_next) → 2 luồng cùng giải nén 1 ảnh → PIL hỏng luồng đọc
    ("unrecognized data stream contents") → trang đó rơi về lớp chữ, mất câu."""
    with _PIL_LOAD_LOCK:
        img.load()
    return img.convert('RGB')


def _render_pdf_pages(pdf_path: str, max_pages: int = 16, dpi: int = 200) -> List[PILImage.Image]:
    """Render từng trang PDF thành PIL Image. DPI cao hơn = nhận diện công thức tốt hơn."""
    import fitz
    images = []
    pdf_doc = None
    try:
        pdf_doc = fitz.open(pdf_path)
        scale = dpi / 72
        for i in range(min(len(pdf_doc), max_pages)):
            page = pdf_doc[i]
            mat = fitz.Matrix(scale, scale)
            pix = page.get_pixmap(matrix=mat)
            pil_img = PILImage.open(io.BytesIO(pix.tobytes('png')))
            images.append(pil_img)
    except Exception:
        pass
    finally:
        if pdf_doc is not None:
            try:
                pdf_doc.close()
            except Exception:
                pass
    return images


def gemini_keys_claude(keys: str) -> bool:
    """Chuỗi khóa có kèm khóa Claude không."""
    from core import gemini_keys
    return bool(gemini_keys.claude_key(keys or ''))


_GEMINI_SEM = threading.BoundedSemaphore(6)      # khóa miễn phí giới hạn lượt mỗi phút; Claude không tính vào đây


def _gemini_json(parts, keys: str, timeout: int, page_images: list = (), truoc=None, luot=None, chi_truoc: bool = False) -> str:
    """Xin JSON bằng khóa trực tiếp. truoc(): đường hỏi trước (9Router), hỏng thì mới tới khóa Gemini
    (chi_truoc: chỉ hỏi đường đó, hỏng thì ném lỗi cho nơi gọi); thời gian của nó cũng tính vào hạn chờ trước
    khi Claude chạy kèm. luot: claude_read.Luot để nơi gọi biết ai đã đọc. keys: một hay nhiều khóa Gemini
    (core/gemini_keys), có thể kèm khóa Claude. Thử lần lượt config.GEMINI_DIRECT_MODELS (không ghi cứng model ở đây);
    mọi khóa Gemini đều không gọi được → khóa Claude đọc bằng đúng lời dặn đó.
    Google chặn nội dung → VisionBlocked ngay (model khác cũng chặn y hệt, và không phải
    hết lượt nên không chuyển sang Claude)."""
    from core import claude_read, gemini_keys

    def _tron(text, cut):
        # Cả đề trong một lượt mà bị cắt giữa chừng → nơi gọi đọc lại từng trang (file Word: đọc theo
        # cách thường). Đề scan, đề Word không có gì để đối chiếu số câu: giữ bản cụt là mất câu mà
        # không ai biết
        if cut and len(page_images) != 1:
            raise VisionMalformed('bị cắt giữa chừng')
        return text

    def _one(model_name):
        with _GEMINI_SEM:
            luot.vao()
            return _one_in(model_name)

    def _one_in(model_name):
        for use_mime in (True, False):
            cfg = {'max_output_tokens': 32768, 'temperature': 0.1}
            if use_mime:
                cfg['response_mime_type'] = 'application/json'
            try:
                resp = gemini_keys.generate(keys, model_name, parts, config=cfg, timeout=timeout)
            except Exception as e:
                if use_mime and ('mime' in str(e).lower() or 'unsupported' in str(e).lower()):
                    continue  # thử lại không có mime_type
                raise
            cand = resp.candidates[0] if getattr(resp, 'candidates', None) else None
            fr = getattr(cand, 'finish_reason', None)
            fr_name = str(getattr(fr, 'name', fr) or '').upper()
            if fr_name in ('RECITATION', 'SAFETY', 'BLOCKLIST', 'PROHIBITED_CONTENT') or fr == 4:
                raise VisionBlocked(fr_name or str(fr))
            text = resp.text
            if text and len(text.strip()) > 10:
                return _tron(text, fr_name == 'MAX_TOKENS')
        raise RuntimeError('Gemini trả rỗng')

    def _gemini():
        if truoc is not None:
            try:
                return truoc()
            except VisionBlocked:
                raise
            except Exception as e:  # noqa: BLE001
                # 9Router hết lượt / model chết / không chạy, hay lỗi khác (khóa 9Router sai, quá giờ…) →
                # khóa trực tiếp của thầy cho trang này, đừng rơi về lớp chữ PDF (mất công thức)
                if chi_truoc:
                    raise
                print(f'[9Router Vision] {str(e)[:120]} → khóa trực tiếp', flush=True)
        return gemini_keys.first_model(_gemini_direct_models(), _one, stop=(VisionBlocked,), any_error=True)

    def _claude():
        prompt = parts if isinstance(parts, str) else parts[0]
        return _tron(*claude_read.read(prompt, [('image/jpeg', _pil_to_jpeg_b64(im)) for im in page_images],
                                       ck, 'nhap'))
    ck = gemini_keys.claude_key(keys)
    luot = luot or claude_read.Luot()
    if truoc is not None:
        luot.bat_dau = time.time()
    if ck:
        so_trang = len(page_images) or max(1, len(str(parts)) // 3000)       # file Word: chừng 3.000 ký tự một trang
        return claude_read.with_backup(_gemini, _claude, stop=(Exception,) if chi_truoc else (VisionBlocked,),
                                       luot=luot, trang=so_trang)
    try:
        return _gemini()
    except VisionBlocked:
        raise
    except Exception as e:
        raise RuntimeError(f'Gemini thất bại: {e}')


def _call_gemini_vision_json(page_images: List[PILImage.Image], gemini_key: str,
                             prompt: str = None, truoc=None, luot=None, chi_truoc: bool = False) -> str:
    """Đọc ảnh trang → JSON bằng khóa trực tiếp.
    prompt: mặc định VISION_JSON_PROMPT (đọc từng trang truyền prompt có _STRIP_HINT)."""
    return _gemini_json([prompt or VISION_JSON_PROMPT] + page_images, gemini_key,
                        150 if len(page_images) > 1 else 90, page_images, truoc, luot, chi_truoc)


_HEX4_RE = re.compile(r'[0-9a-fA-F]{4}')
_LITERAL_U_RE = re.compile(r'\\u([0-9a-fA-F]{4})')


def _decode_literal_unicode(obj):
    """Lưới an toàn: chuỗi còn chứa mã '\\uXXXX' dạng CHỮ (model tự escape 2 lần, hoặc
    bước sửa backslash làm hỏng) → đổi về ký tự thật. Đi hết dict/list lồng nhau."""
    if isinstance(obj, str):
        if '\\u' not in obj:
            return obj
        return _LITERAL_U_RE.sub(lambda m: chr(int(m.group(1), 16)), obj)
    if isinstance(obj, list):
        return [_decode_literal_unicode(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _decode_literal_unicode(v) for k, v in obj.items()}
    return obj


def _repair_latex_backslashes(text: str) -> str:
    # Sửa backslash trong JSON string khi Gemini viết \frac thay vì \\frac.
    # Vấn đề: \f \n \r \t \b là JSON escape ĐỒNG THỜI là prefix LaTeX phổ biến.
    # Chiến lược: double ALL single backslashes (kể cả trong \"...\").
    # - \" → \\" (đây là vấn đề — sẽ break string delimiter)
    # - \\ → \\\\ (OK)
    # Cách an toàn: chỉ double backslash TRONG string values, giữ nguyên structural chars.
    # Simplified approach: replace ALL \ not followed by \ with \\,
    # EXCEPT \" (escaped quote — must keep) and \\ (already doubled).
    result = []
    i = 0
    while i < len(text):
        c = text[i]
        if c == '\\':
            if i + 1 < len(text):
                next_c = text[i + 1]
                if next_c == '\\':
                    # Already doubled backslash → keep as \\
                    result.append('\\\\')
                    i += 2
                elif next_c == '"':
                    # Escaped quote → keep as \"
                    result.append('\\"')
                    i += 2
                elif next_c == 'u' and _HEX4_RE.match(text, i + 2):
                    # \uXXXX là mã Unicode HỢP LỆ của JSON (model có khi trả chữ Việt
                    # dạng này) — nhân đôi dấu \ sẽ biến "Một" thành chữ "Một"
                    result.append(text[i:i + 6])
                    i += 6
                else:
                    # All other: single backslash → double it
                    # This covers \frac \nu \rho \tau \begin \n \t \r \f \b etc.
                    # For physics text: all these are LaTeX, not actual control chars
                    result.append('\\\\')
                    i += 1
            else:
                result.append('\\\\')
                i += 1
        else:
            result.append(c)
            i += 1
    return ''.join(result)


def _has_latex_damage(data: dict) -> bool:
    """Kiểm tra kết quả JSON có chứa control chars do LaTeX bị decode sai không.
    Ví dụ: \frac → form_feed + rac, \nu → newline + u (đều vô nghĩa trong text Vật lý).
    Các chars đáng ngờ: form_feed (0x0C), backspace (0x08), vertical tab (0x0B).
    """
    # Soi thẳng từng chuỗi. Bản cũ soi json.dumps(data) — nhưng json.dumps tự đổi
    # form feed thành 2 ký tự '\f' nên KHÔNG BAO GIỜ thấy hỏng (13/10/2026).
    if isinstance(data, str):
        return '\x0c' in data or '\x08' in data or '\x0b' in data
    if isinstance(data, dict):
        return any(_has_latex_damage(v) for v in data.values())
    if isinstance(data, list):
        return any(_has_latex_damage(v) for v in data)
    return False


# Lệnh LaTeX viết với MỘT dấu \ mà trùng escape hợp lệ của JSON (\t \f \n \r \b):
# json.loads đọc "thành công" nhưng \theta thành TAB + 'heta', \rho thành CR + 'ho'.
# Cố ý KHÔNG đưa \nu, \ne, \not, \to vào: xuống dòng + 'u = 220cos…' là văn bản thật.
_LATEX_AMBIG_RE = re.compile(
    r'(?<!\\)\\(?=(?:text|times|tanh|tan|tau|theta|triangle|frac|forall|flat|'
    r'nabla|neq|notin|rho|rightarrow|right|'
    r'beta|bar|boxed|binom|begin|bigg|big|bullet|bot)(?![a-zA-Z]))')
_JSON_BAD_ESC_RE = re.compile(r'(?<!\\)\\(?!["\\/bfnrtu])')


def _repair_latex_targeted(text: str) -> str:
    """Nhân đôi dấu \\ CHỈ ở lệnh LaTeX (trùng escape JSON theo danh sách + escape không
    hợp lệ như \\omega \\pi). Giữ nguyên \\n xuống dòng thật và mã \\uXXXX — khác
    _repair_latex_backslashes (nhân đôi tất cả, làm \\n thành chữ)."""
    return _JSON_BAD_ESC_RE.sub(r'\\\\', _LATEX_AMBIG_RE.sub(r'\\\\', text))


_SALV_Q_RE = re.compile(r'\{\s*"number"\s*:')
_SALV_SEC_RE = re.compile(r'\{\s*"type"\s*:\s*"([a-z_]+)"')
_SALV_FIELD_RE = re.compile(r'"(label|intro)"\s*:\s*"((?:[^"\\]|\\.)*)"')


def _json_object_end(text: str, i: int) -> int:
    """text[i] là '{' → vị trí ngay sau dấu '}' khớp (có tính đến chuỗi), không có → -1."""
    depth, in_str, esc = 0, False, False
    for j in range(i, len(text)):
        c = text[j]
        if in_str:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return j + 1
    return -1


# Câu khó: AI ghi "number": 31* (không nháy, hỏng JSON) hoặc "31*", đề mở đầu bằng "* Một thanh…", "(*). Một…"
_SO_SAO_JSON_RE = re.compile(r'("number"\s*:\s*)(\d+(?:\.\d+)?)\s*' + _qkind.SAO + r'(?=\s*[,}\n])')
_SAO_DAU_DE_RE = re.compile(r'^\s*' + _qkind.SAO + r'(?:\s*[.:)]\s*|\s+)(?=\S)')
_NHAN_LAP_RE = re.compile(r'^\s*\**\s*(?:Câu|Bài(?:\s*(?:tập|toán))?)\s*(\d+)\s*\**\s*[.:)]\s*\**\s*(?=\S)', re.IGNORECASE)
# Nhãn câu KẾ nằm giữa chữ của câu trước ("… D. 4 m. Câu 31*. Một thanh…") = AI dồn hai câu làm một
_NHAN_GIUA_RE = re.compile(r'(?:(?<=\s)|(?<=[.?!;)])|(?<=\*\*))(?:' + _qkind.SAO + r'\s*)?Câu\s*(?:' + _qkind.SAO + r'\s*)?(\d{1,3})\s*(?:'
                           + _qkind.SAO + r')?\s*[.:](?:\s*' + _qkind.SAO + r'(?=\s))?\s+(?=[A-ZĐÀ-Ỹ\[(“"$])')
_NHAC_CAU_RE = re.compile(r'(?:(?<!\w)(?:và|hoặc|hay|đến|tới|cho|từ|với|các|câu|ở|trong|của|xem|như|theo|sang|lại|giống|so)|[,–:(/-])\s*$', re.IGNORECASE)


def _tach_cau_dinh(q: dict) -> list:
    """Một câu AI đọc ra mà giữa đề / phương án / ý của nó có nhãn câu kế ("Câu 31*. Một…") → các câu riêng, giữ thứ tự.
    Chỉ tách khi đúng là số KẾ TIẾP và không phải lời nhắc tới câu khác ("dữ liệu cho câu 30 và Câu 31: …")."""
    try:
        so = q_number(q.get('number'), 0)
        cho = [('text', None)] + [(k, i) for k in ('options', 'sub_items') for i in range(len(q.get(k) or []))]
    except Exception:  # noqa: BLE001
        return [q]
    for k, i in cho if so else ():
        s = str((q.get(k) if i is None else q[k][i]) or '')
        for m in _NHAN_GIUA_RE.finditer(s):
            if int(m.group(1)) != so + 1 or m.start() < 3 or _NHAC_CAU_RE.search(s[:m.start()]):
                continue
            truoc, sau = s[:m.start()].rstrip(' *'), s[m.end():].strip()
            moi = {'number': so + 1, 'text': sau, 'options': [], 'sub_items': []}
            cu = {**q, 'options': list(q.get('options') or []), 'sub_items': list(q.get('sub_items') or [])}
            if i is None:                      # phương án, ý đứng sau đề → của câu sau
                cu['text'], moi['options'], moi['sub_items'], cu['options'], cu['sub_items'] = truoc, cu['options'], cu['sub_items'], [], []
            elif k == 'options':
                moi['options'], cu['options'] = cu['options'][i + 1:], cu['options'][:i] + [truoc]
                moi['sub_items'], cu['sub_items'] = cu['sub_items'], []
            else:
                moi['sub_items'], cu['sub_items'] = cu['sub_items'][i + 1:], cu['sub_items'][:i] + [truoc]
            return [cu] + _tach_cau_dinh(moi)
    return [q]


def _don_nhan_cau(data) -> None:
    """Dọn nhãn câu trong kết quả AI (sửa tại chỗ): số "31*" → 31; đề bỏ dấu sao, bỏ nhãn "Câu 31*." chép lặp; câu bị dồn thì tách."""
    for sec in (data.get('sections') or []) if isinstance(data, dict) else []:
        qs = sec.get('questions') if isinstance(sec, dict) else None
        if not isinstance(qs, list):
            continue
        ra = []
        for q in qs:
            if not isinstance(q, dict):
                continue
            if isinstance(q.get('number'), str):
                q['number'] = re.sub(_qkind.SAO, '', q['number']).strip() or q['number']
            t = q.get('text')
            if isinstance(t, str) and t.strip():
                t = _SAO_DAU_DE_RE.sub('', _qkind.bo_sao(t))
                m = _NHAN_LAP_RE.match(t)
                q['text'] = t[m.end():] if m and int(m.group(1)) == q_number(q.get('number'), -1) else t
            ra += _tach_cau_dinh(q)
        sec['questions'] = ra


def _salvage_sections(raw: str) -> Optional[dict]:
    """Cứu từng câu khi cả khối JSON hỏng.
    Gemini 3.8 hay chèn chữ 'suy nghĩ' vào GIỮA JSON, thường ở ranh giới sau một phần
    (đo 13/10/2026: '..."]} questionnaires"]},{...', '..."]}Field 'd)' is correct:').
    Một mẩu rác làm json.loads bỏ cả đề, trong khi từng câu vẫn nguyên vẹn. Ở đây
    KHÔNG giữ trạng thái chuỗi từ đầu văn bản (mẩu rác có dấu " lẻ làm đảo trạng
    thái) mà tìm từng '{"number":' rồi quét ngoặc riêng cho câu đó; phần chứa câu =
    dấu '{"type":"…"' gần nhất đứng trước. Trả {'sections': …, '_salvaged': số câu
    không đọc được} hoặc None nếu không cứu được câu nào."""
    if not raw or '"number"' not in raw:
        return None
    marks = [(m.start(), 's', m) for m in _SALV_SEC_RE.finditer(raw)] + \
            [(m.start(), 'q', m) for m in _SALV_Q_RE.finditer(raw)]
    marks.sort(key=lambda x: x[0])
    q_starts = [p for p, kind, _ in marks if kind == 'q']
    secs: list = []
    cur = None
    lost = 0
    skip_until = -1
    for pos, kind, m in marks:
        if pos < skip_until:
            continue
        if kind == 's':
            nxt_q = next((p for p in q_starts if p > pos), pos + 800)
            cur = {'type': m.group(1), 'label': '', 'intro': '', 'questions': []}
            for fm in _SALV_FIELD_RE.finditer(raw[pos:min(nxt_q, pos + 1500)]):
                try:
                    cur[fm.group(1)] = json.loads('"' + fm.group(2) + '"')
                except Exception:
                    cur[fm.group(1)] = fm.group(2)
            secs.append(cur)
            continue
        end = _json_object_end(raw, pos)
        obj = _parse_json_strategies(raw[pos:end]) if end > 0 else None
        if not isinstance(obj, dict) or 'number' not in obj:
            lost += 1
            continue
        skip_until = end
        if cur is None:
            cur = {'type': 'khac', 'label': '', 'intro': '', 'questions': []}
            secs.append(cur)
        cur['questions'].append(obj)
    secs = [s for s in secs if s['questions']]
    if not secs:
        return None
    return {'sections': secs, '_salvaged': lost}


def _extract_and_parse_json(raw: str) -> Optional[dict]:
    """Parse JSON từ response Gemini: 5 chiến lược repair → không được thì cứu từng câu
    (_salvage_sections). Kết quả cứu có khoá '_salvaged' (số câu không đọc được)."""
    data = _parse_json_strategies(raw)
    if data is None or (isinstance(data, dict) and not data.get('sections')
                        and raw and _SALV_Q_RE.search(raw)):
        salvaged = _salvage_sections(raw)
        if salvaged:
            print(f"[JSON] khối JSON hỏng — đã cứu từng câu "
                  f"({sum(len(s['questions']) for s in salvaged['sections'])} câu, "
                  f"mất {salvaged['_salvaged']})", flush=True)
            data = salvaged
    data = _decode_literal_unicode(data) if data is not None else None
    try:
        _don_nhan_cau(data)
    except Exception as e:  # noqa: BLE001
        print(f'[JSON] dọn nhãn câu: {e!r}', flush=True)
    return data


def _parse_json_strategies(raw: str) -> Optional[dict]:
    """
    Parse JSON từ response Gemini với 5 chiến lược repair.
    Phát hiện LaTeX bị decode sai (control chars) và thử repair lại.
    """
    if not raw or not raw.strip():
        return None
    raw = _SO_SAO_JSON_RE.sub(r'\1\2', raw)

    # Bỏ wrapper ```json ... ``` nếu có
    m = re.search(r'```(?:json)?\s*([\s\S]+?)\s*```', raw)
    text = m.group(1) if m else raw

    # Tìm { ... } ngoài cùng
    start, end = text.find('{'), text.rfind('}')
    if start == -1 or end == -1:
        # Fallback: thử toàn bộ text
        start, end = raw.find('{'), raw.rfind('}')
        if start == -1 or end == -1:
            return None
        text = raw[start:end + 1]
    else:
        text = text[start:end + 1]

    # --- Chiến lược 1: Parse trực tiếp ---
    # Bỏ qua khi thấy lệnh LaTeX 1 dấu \ trùng escape JSON (\theta, \rho, \text…):
    # parse sẽ "thành công" mà công thức hỏng âm thầm → để chiến lược 1b sửa trước.
    if not _LATEX_AMBIG_RE.search(text):
        try:
            result = json.loads(text)
            # Kiểm tra nếu parse thành công nhưng có LaTeX bị hỏng
            if not _has_latex_damage(result):
                return result
            # Có damage → thử repair (fall through)
        except json.JSONDecodeError:
            pass

    # --- Chiến lược 1b: Sửa có chọn lọc (giữ \n xuống dòng thật, giữ \uXXXX) ---
    try:
        result = json.loads(_repair_latex_targeted(text))
        if not _has_latex_damage(result):
            return result
    except json.JSONDecodeError:
        pass

    # --- Chiến lược 2: Full repair (double ALL single backslashes) ---
    # Xử lý đúng các trường hợp: \frac \nu \rho \tau \begin \n \t \r \f \b
    try:
        fixed_full = _repair_latex_backslashes(text)
        result = json.loads(fixed_full)
        if not _has_latex_damage(result):
            return result
    except (json.JSONDecodeError, Exception):
        pass

    # --- Chiến lược 3: Regex repair (an toàn hơn, không sửa \f \n \r \t \b) ---
    try:
        fixed_regex = re.sub(r'(?<!\\)\\(?!["\\/bfnrtu])', r'\\\\', text)
        result = json.loads(fixed_regex)
        if not _has_latex_damage(result):
            return result
    except json.JSONDecodeError:
        pass

    # --- Chiến lược 4: Full repair + strip control chars ---
    try:
        cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '',
                         _repair_latex_backslashes(text))
        result = json.loads(cleaned)
        if result:
            return result
    except (json.JSONDecodeError, Exception):
        pass

    # --- Chiến lược 5: Strip control chars từ text gốc ---
    try:
        cleaned_orig = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
        result = json.loads(cleaned_orig)
        if result:
            return result
    except json.JSONDecodeError:
        return None

    return None


# Bảng Markdown trong text câu: ≥2 dòng liên tiếp dạng | ... |
_MD_TABLE_RE = re.compile(r'(?:^|\n)[ \t]*\|[^\n]*\|[ \t]*\n[ \t]*\|[^\n]*\|')
# Ảnh bảng cắt từ PDF (đặt tên trong _extract_table_images)
_TBL_IMG_RE = re.compile(r'_tbl\d+\.png$')


def _json_to_document(data: dict, title: str,
                      img_by_qnum: dict, img_by_order: List,
                      ph_map: dict = None, img_by_key: dict = None,
                      hinh_roi: dict = None, img_by_pos: dict = None) -> Document:
    """Chuyển JSON dict từ Gemini thành Document model.
    hinh_roi: hình mà AI làm RƠI thẻ {{IMG_n}} → chỗ của nó (_cho_hinh_roi). Hình còn thẻ thì thẻ nằm đâu hình nằm đó,
    không câu nào khác được nhận nữa.
    img_by_pos: {(chỉ số phần, chỉ số câu) trong JSON: (images, option_images)} — hình
    đã ghép theo THỨ TỰ + độ giống chữ (_align_fallback_images, quy tắc G5); có thì
    KHÔNG ghép theo số câu nữa (đề dài số câu lặp lại → hình đề sau đè đề trước)."""
    doc = Document()
    doc.title = data.get('title', title)
    attached = set()   # filename ảnh đã gắn vào câu (để biết ảnh nào còn sót)
    roi = hinh_roi or {}

    for si, sec_data in enumerate(data.get('sections') or []):
        sec = Section(
            type=sec_data.get('type', 'khac'),
            label=sec_data.get('label', ''),
            intro=sec_data.get('intro', '') or '',
            is_theory=(sec_data.get('type') == 'ly_thuyet'),
        )
        if ph_map:
            _hinh_loi_dan(sec, ph_map)
            sec.images += [Image(filename=fn) for fn in roi.get(('sec', si), [])]
            attached |= {im.filename for im in sec.images}
        for qi, q_data in enumerate(sec_data.get('questions') or []):
            try:
                q = Question(
                    number=q_number(q_data.get('number'), qi + 1) or (qi + 1),
                    text=(q_data.get('text') or '').strip(),
                    options=[str(o) for o in (q_data.get('options') or [])],
                    sub_items=[str(s) for s in (q_data.get('sub_items') or [])],
                    kind='vi_du' if q_data.get('kind') == 'vi_du' else '',
                    ai_solution=str(q_data.get('solution') or '').strip() if data.get('co_giai') else '',
                )
            except (ValueError, TypeError):
                continue
            # Câu ghép: AI tách sẵn đoạn dữ liệu chung vào câu đầu nhóm
            shared = (q_data.get('shared_context') or '').strip()
            if shared:
                q.shared_context = shared
                try:      # số câu AI báo — link_shared_stems ưu tiên dùng (không lưu file)
                    q._shared_for = [int(x) for x in (q_data.get('shared_for') or [])]
                except (ValueError, TypeError):
                    pass
                if ph_map:
                    tmp = Question(text=shared)
                    attached |= _resolve_img_placeholders(tmp, ph_map)
                    q.shared_context, q.shared_images = tmp.text, list(tmp.images)
            for fn in roi.get((si, qi, 'chung'), []):
                q.shared_images.append(Image(filename=fn))
                attached.add(fn)
            if not q.text and not q.options and not q.shared_context:
                continue
            rescue_options_from_text(q)
            used = _resolve_img_placeholders(q, ph_map) if ph_map else set()
            _strip_img_placeholders(q)       # thẻ AI tự bịa / không có ảnh tương ứng
            attached |= used
            if hinh_roi is not None:
                q.images += [Image(filename=fn) for fn in roi.get((si, qi), [])]
            elif not used and img_by_pos is not None:
                val = img_by_pos.get((si, qi))
                if val is not None:
                    _apply_fallback_images(q, val)
            elif not used:
                # Gắn ảnh: (loại phần, số câu) → số câu (khi duy nhất) → thứ tự trong phần
                val = (img_by_key or {}).get((sec.type, q.number))
                if val is None and img_by_qnum.get(q.number) is not None:
                    val = img_by_qnum[q.number]
                if val is None:
                    for (stype, order, imgs) in img_by_order:
                        if stype == sec.type and order == qi:
                            val = imgs
                            break
                if val is not None:
                    _apply_fallback_images(q, val)
            # "4 phương án là 4 hình": AI báo cờ và số hình khớp số phương án → chia 1:1
            q.ensure_option_images()
            if (q_data.get('options_are_figures') and q.images and q.options
                    and len(q.images) == len(q.options) and not any(q.option_images)):
                q.option_images = [[im] for im in q.images]
                q.images = []
            # Chống trùng bảng: AI đã trả bảng Markdown trong text → bỏ ảnh bảng
            # cắt từ PDF của câu này (đánh dấu attached để không rơi vào leftovers)
            if q.images and _MD_TABLE_RE.search(q.text):
                kept = []
                for im in q.images:
                    if _TBL_IMG_RE.search(im.filename):
                        attached.add(im.filename)
                    else:
                        kept.append(im)
                q.images = kept
            for im in q.images:
                attached.add(im.filename)
            for lst in q.option_images:
                for im in lst:
                    attached.add(im.filename)
            sec.questions.append(q)
        doc.sections.append(sec)

    # Ảnh đã trích từ PDF nhưng KHÔNG khớp câu nào (AI đánh số/chia phần khác bộ trích ảnh)
    # → KHÔNG để mất: đưa xuống cuối (giống hành vi cũ "ảnh ở chân trang").
    leftovers, seen = [], set()
    # File Word: ảnh đứng TRƯỚC mọi câu hỏi (vùng tiêu đề/bìa) mà trông như logo
    # (nhỏ hoặc dải ngang) → ảnh thương hiệu tác giả, bỏ — trước đây dồn xuống câu cuối
    pre_logo = set(roi.get('bo', []))
    if ph_map:
        used_idx = [i for i, fn in ph_map.items() if fn in attached]
        first = min(used_idx) if used_idx else None
        for i, fn in ph_map.items():
            if fn not in attached and (first is None or i < first) and _looks_like_logo_file(fn):
                pre_logo.add(fn)
    pools = []
    for val in list(img_by_qnum.values()) + list((img_by_key or {}).values()) \
            + [v for k, v in (img_by_pos or {}).items() if k[0] not in ('pre', 'sec')]:
        if isinstance(val, tuple):
            pools.append(list(val[0]) + [im for lst in val[1] for im in lst])
        elif val:
            pools.append(list(val))
    pools.append([Image(filename=fn) for fn in (ph_map or {}).values()])
    for imgs in pools:
        for im in imgs:
            if im.filename not in attached and im.filename not in seen \
                    and im.filename not in pre_logo:
                seen.add(im.filename)
                leftovers.append(im)
    # hình của mục lý thuyết (G6) đi theo phần lý thuyết
    cua_phan = {k[1]: v[0] for k, v in (img_by_pos or {}).items() if k[0] == 'sec'}
    for si, imgs in cua_phan.items():
        if si < len(doc.sections):
            da = {im.filename for im in imgs}
            if _MD_TABLE_RE.search(doc.sections[si].intro or ''):       # AI đã chép bảng thành chữ → bỏ ảnh của bảng đó
                imgs = [im for im in imgs if not _TBL_IMG_RE.search(im.filename)]
            doc.sections[si].images = list(doc.sections[si].images or []) + list(imgs)
            leftovers = [im for im in leftovers if im.filename not in da]
    # hình đứng trước mọi câu đi theo phần đầu (cuối hàm này), không gắn thêm vào câu cuối nữa
    pre = (img_by_pos or {}).get(('pre', 0))
    if pre and pre[0] and doc.sections:
        da = {im.filename for im in pre[0]}
        leftovers = [im for im in leftovers if im.filename not in da]
    if leftovers:
        last_q = next((s.questions[-1] for s in reversed(doc.sections) if s.questions), None)
        if last_q:
            last_q.images = list(last_q.images) + leftovers
        else:
            extra = Section(type='khac', label='Hình ảnh trong đề')
            extra.questions.append(Question(number=1, text='(Hình minh hoạ)', images=leftovers))
            doc.sections.append(extra)

    if not doc.sections or not any(s.questions or s.intro for s in doc.sections):
        raise ValueError('JSON không có nội dung hợp lệ')
    if pre and pre[0] and doc.sections:
        doc.sections[0].images = list(doc.sections[0].images or []) + list(pre[0])

    _infer_doc_type(doc)
    return doc


def import_with_vision(filepath: str, gemini_key: str) -> Document:
    """
    Import dùng Gemini Vision → JSON structured output.
    Không dùng regex parser — Gemini trực tiếp trả cấu trúc JSON.
    Fallback sang import thông thường nếu JSON parse thất bại.
    """
    title = os.path.splitext(os.path.basename(filepath))[0]

    # Bước 1: Import thông thường để lấy ảnh (để gắn lại sau)
    img_by_qnum: dict = {}
    img_by_order: List = []
    img_by_key: dict = {}
    fallback_doc: Optional[Document] = None
    try:
        fallback_doc = import_file(filepath)
        img_by_qnum, img_by_order, img_by_key = _collect_fallback_images(fallback_doc)
    except Exception:
        pass

    # Bước 2: Render pages thành PIL Images
    work_path = filepath
    tmp_pdf: Optional[str] = None
    if filepath.lower().endswith(('.docx', '.doc')):
        try:
            from docx2pdf import convert
            tmp_pdf = os.path.join(IMG_DIR, f'tmp_{uuid.uuid4().hex[:8]}.pdf')
            convert(filepath, tmp_pdf)
            if os.path.exists(tmp_pdf) and os.path.getsize(tmp_pdf) > 0:
                work_path = tmp_pdf
        except Exception:
            pass

    page_images = _render_pdf_pages(work_path)
    if tmp_pdf and os.path.exists(tmp_pdf):
        try: os.remove(tmp_pdf)
        except Exception: pass

    if not page_images:
        if fallback_doc:
            return fallback_doc
        raise RuntimeError('Không thể render file thành ảnh.')

    # Bước 3: Gọi Gemini Vision → nhận JSON
    raw_response = _call_gemini_vision_json(page_images, gemini_key)

    # Bước 4: Parse JSON → Document
    data = _extract_and_parse_json(raw_response)
    if data is None:
        if fallback_doc:
            return fallback_doc
        raise RuntimeError('Không parse được JSON từ Gemini.')

    try:
        try:
            img_by_pos = _align_fallback_images(data.get('sections') or [], fallback_doc)
        except Exception as e:
            print(f'[ghép hình G5] {e}', flush=True)
            img_by_pos = None
        kq = _json_to_document(data, title, img_by_qnum, img_by_order, img_by_key=img_by_key,
                               img_by_pos=img_by_pos)
        _giu_hinh_ly_thuyet(kq, fallback_doc)
        return kq
    except Exception:
        if fallback_doc:
            return fallback_doc
        raise


# ── Import qua 9Router (Gemini qua Antigravity) ──
# Lượt 1 gọi CẢ ĐỀ trong 1 request (giữ liền mạch câu vắt trang). Chỉ khi Google chặn
# 'recitation' mới chia từng trang (song song P2W_VISION_WORKERS luồng) → dải → lớp chữ.
DIRECT_WORKERS = 10       # đọc bằng khóa trực tiếp: Gemini vẫn ≤ 6 lượt cùng lúc (_GEMINI_SEM), còn lại là Claude
P2W_VISION_WORKERS = 6    # số trang gọi song song ở lượt 2. Đo 16/10/2026 đề 19 trang: 3 luồng 118 s, 6 luồng 91 s, không lỗi 429
LONG_DOC_PAGES = 8        # đề > 8 trang → đọc từng trang ngay (gửi cả đề bị cắt cụt)
LONG_DOC_QUESTIONS = 45   # hoặc lớp chữ > 45 câu (đề 37 câu / 4 trang vẫn đọc trọn 1 lượt)
LONG_DOC_GIAI = 4         # tệp có lời giải in sẵn: bản trả lời dài gấp đôi, gấp ba → quá 4 trang là đọc từng trang
SHORT_READ_FRAC = 0.85    # AI đọc < 85 % số câu lớp chữ = bị cắt → đọc từng trang
MAX_IMPORT_PAGES = 80     # số trang tối đa đọc bằng AI trong 1 lần nhập (đọc từng trang)


def _pil_to_jpeg_b64(img: PILImage.Image, max_side: int = 2000, quality: int = 85) -> str:
    """PIL → JPEG base64 (nhẹ hơn PNG nhiều → upload nhanh, ít chạm giới hạn 9Router)."""
    import base64
    im = _rgb(img)
    w, h = im.size
    if max(w, h) > max_side:
        scale = max_side / max(w, h)
        im = im.resize((int(w * scale), int(h * scale)), PILImage.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format='JPEG', quality=quality)
    return base64.b64encode(buf.getvalue()).decode()


class VisionBlocked(RuntimeError):
    """Model trả RỖNG vì bộ lọc của Google (finish_reason 'recitation' — đề trùng nguyên
    văn nội dung phổ biến trên mạng — hoặc safety). Không phải lỗi mạng: retry cùng
    ảnh/cùng model là vô ích, phải đổi cách (chia dải ảnh, đọc lớp chữ)."""


class VisionMalformed(VisionBlocked):
    """Model CÓ trả lời nhưng không đọc ra được câu nào (JSON hỏng tới mức không cứu
    được). Khác 'bị Google chặn': đổi sang model khác thường đọc được. Kế thừa
    VisionBlocked để các chỗ đang bắt VisionBlocked (chia dải, đọc lớp chữ) vẫn xử lý."""


_BLOCK_REASONS = ('recitation', 'content_filter', 'safety', 'blocklist', 'prohibited_content')
_KHONG_CAU = 'AI nói trang này không có câu nào'

_TEXT_Q_LINE_RE = re.compile(r'(?m)^[ \t]*(?:' + _qkind.SAO + r'[ \t]*)?C[âa]u\s+(?:' + _qkind.SAO + r'[ \t]*)?(\d+)\s*(?:' + _qkind.SAO + r')?\s*[.:]')


def _text_layer_question_runs(pdf_path: str) -> Optional[List[int]]:
    """Số câu của từng phần đếm thẳng từ LỚP CHỮ của PDF: các dòng 'Câu N.' phải tạo
    thành những dãy 1,2,3… liền mạch (mỗi lần về 1 là một phần mới) → [18, 4, 6].
    Dãy không liền mạch / dưới 5 câu / PDF scan → None (không đủ tin để đối chiếu).
    Dùng để phát hiện AI đọc thừa/thiếu câu — chỉ để cảnh báo và thử lại, không sửa đề."""
    try:
        import fitz
        with fitz.open(pdf_path) as d:
            txt = nfc('\n'.join(p.get_text() for p in d))
    except Exception:
        return None
    return _question_runs([int(m.group(1)) for m in _TEXT_Q_LINE_RE.finditer(txt)])


def _question_runs(nums: List[int]) -> Optional[List[int]]:
    if len(nums) < 5:
        return None
    runs: List[int] = []
    prev = None
    for n in nums:
        if n == 1:
            runs.append(1)
        elif runs and prev is not None and n == prev + 1:
            runs[-1] += 1
        else:
            return None
        prev = n
    return runs


def _section_counts(sections: list) -> List[int]:
    """Số CÂU HỎI mỗi phần (bỏ ví dụ và bài tập "Bài n." — lớp chữ chỉ đếm dòng 'Câu N.')."""
    out = []
    for s in (sections or []):
        if not isinstance(s, dict):
            continue
        n = sum(1 for q in (s.get('questions') or [])
                if isinstance(q, dict) and q.get('kind') != 'vi_du' and not q.get('bai'))
        if n:
            out.append(n)
    return out


def _counts_match(sections: list, runs: Optional[List[int]]) -> bool:
    """Số câu AI đọc có khớp lớp chữ không. Không có số đối chiếu → coi như khớp."""
    if not runs:
        return True
    got = _section_counts(sections)
    if sum(got) != sum(runs):
        return False
    return got == runs if len(got) == len(runs) else True


def _count_warning(sections: list, runs: List[int]) -> str:
    got = _section_counts(sections)
    return (f"AI đọc ra {sum(got)} câu ({' + '.join(map(str, got))}) nhưng lớp chữ của PDF có "
            f"{sum(runs)} câu ({' + '.join(map(str, runs))}) — THẦY KIỂM TRA LẠI số câu từng phần.")

# Nhắc khi gửi MỘT DẢI của trang (trang bị chặn recitation → chia 3 dải): câu cụt ở mép
# thì bỏ, dải kế (chồng lấn 1/3) sẽ có trọn câu đó
_STRIP_HINT = ("LƯU Ý: ảnh này chỉ là MỘT PHẦN của trang. Câu nào bị cắt cụt ở mép trên hoặc mép "
               "dưới ảnh (thiếu đầu câu hoặc thiếu phương án) → BỎ QUA hoàn toàn, không đưa vào "
               "JSON. Chỉ ghi các câu nhìn thấy TRỌN VẸN.\n\n")


def _call_9router_vision_json(page_images: List[PILImage.Image], niner_key: str,
                              niner_url: str = 'http://localhost:20128/v1',
                              model: str = None,
                              max_retries: int = 3, prompt: str = None) -> str:
    """Gọi Gemini qua 9Router (OpenAI-compatible) với ảnh base64 → trả raw text JSON.
    model rỗng/'auto' → thử lần lượt config.VISION_MODELS, model chết thì tự chuyển
    model kế (core/model_chain); model cụ thể → chỉ dùng đúng model đó.
    Retry/backoff khi gặp 429. Trả rỗng / finish_reason recitation → VisionBlocked
    (KHÔNG retry — 3 lần thử cùng ảnh đều bị chặn y hệt, chỉ tốn 5–10s)."""
    import time as _t
    from openai import OpenAI
    from core.model_chain import ModelDead, looks_dead, looks_exhausted, run_chain
    from core.page_gate import strip_echo
    client = OpenAI(api_key=niner_key or '9router', base_url=niner_url,
                    timeout=180, max_retries=0)
    content = [{"type": "text", "text": prompt or VISION_JSON_PROMPT}]
    for img in page_images:
        content.append({"type": "image_url", "image_url": {
            "url": "data:image/jpeg;base64," + _pil_to_jpeg_b64(img)}})

    def _one(mdl: str) -> str:
        last_err = None
        for attempt in range(max_retries):
            try:
                resp = client.chat.completions.create(
                    model=mdl,
                    messages=[{"role": "user", "content": content}],
                    temperature=0.1, max_tokens=16000)
                ch = resp.choices[0]
                # gemini-3-flash hay chép lại cả lời dặn trước câu trả lời (17/12/2026)
                text = strip_echo((ch.message.content or '').strip(), prompt or VISION_JSON_PROMPT)
                reason = (getattr(ch, 'finish_reason', '') or '').lower()
                if reason in _BLOCK_REASONS or not text:
                    raise VisionBlocked(reason or 'empty')
                if looks_dead(text=text):
                    # Model bị khai tử trả HTTP 200 + câu thông báo thay cho nội dung
                    raise ModelDead(text[:160])
                return text
            except (VisionBlocked, ModelDead):
                raise
            except Exception as e:
                last_err = e
                es = str(e).lower()
                if looks_dead(e) or looks_exhausted(e):
                    # Chết / HẾT LƯỢT ('reset after 2h…') → thử lại vô ích, để run_chain
                    # chuyển model kế rồi khóa Gemini trực tiếp
                    raise
                if '429' in es or 'rate' in es or 'quota' in es or 'resource' in es:
                    _t.sleep(2 ** attempt + 1)   # 2s, 3s, 5s
                    continue
                raise
        raise RuntimeError(f'9Router Vision thất bại sau {max_retries} lần: {last_err}')

    return run_chain(_one, preferred=model, passthrough=(VisionBlocked,))


def _q_len(q: dict) -> int:
    return len(q.get('text') or '') + sum(len(o) for o in (q.get('options') or [])) \
        + sum(len(s) for s in (q.get('sub_items') or []))


_DEDUPE_WINDOW = 4      # số câu cuối của phần được so khi ghép trang (dedupe='last')
_Q_TAG_RE = re.compile(r'^\s*(?:\[[^\]]{1,10}\]\s*)+')


def _q_key(q: dict) -> str:
    """Nội dung câu rút gọn để so trùng: bỏ nhãn nguồn đầu câu ([IP], [VNA] — model lúc
    giữ lúc bỏ), bỏ dấu câu/khoảng trắng/ký hiệu LaTeX, lấy 80 ký tự đầu."""
    t = _Q_TAG_RE.sub('', q.get('text') or '').lower()
    return re.sub(r'[^0-9a-zà-ỹ]+', '', t)[:80]


def _q_numbers(q: dict) -> set:
    """Các con số (số liệu) trong đề của câu — để phân biệt 2 câu cùng khuôn chữ."""
    t = _Q_TAG_RE.sub('', q.get('text') or '')
    return set(re.findall(r'\d+(?:[.,]\d+)?', t))


def _is_continued_item(prev: dict, q: dict) -> bool:
    """q là bản đọc lại MỘT Ý của câu/ví dụ đứng trước (ý 4., 5. vắt sang trang sau bị AI
    ghi thành mục mới): không phương án / ý riêng và đề của nó nằm trong 1 ý của prev."""
    if q.get('options') or q.get('sub_items') or not prev.get('sub_items'):
        return False
    k = re.sub(r'[^0-9a-zà-ỹ]+', '', (q.get('text') or '').lower())[:60]
    if len(k) < 20:
        return False
    for s in prev['sub_items']:
        if k[:40] in re.sub(r'[^0-9a-zà-ỹ]+', '', str(s).lower()):
            return True
    return False


def _same_question(a: dict, b: dict) -> bool:
    """Hai bản ghi có phải CÙNG một câu (đọc 2 lần ở vùng chồng lấn 2 trang) không."""
    ka, kb = _q_key(a), _q_key(b)
    if len(ka) < 12 or len(kb) < 12:
        # Đề quá ngắn để so (câu chỉ có hình/công thức) → so cả phương án
        ka += ''.join(re.sub(r'\W+', '', o.lower()) for o in (a.get('options') or []))[:80]
        kb += ''.join(re.sub(r'\W+', '', o.lower()) for o in (b.get('options') or []))[:80]
        if len(ka) < 12 or len(kb) < 12:
            return False
    short, long_ = sorted((ka, kb), key=len)
    if short in long_:
        return True
    # Đề chuyên đề: hàng chục câu cùng mở đầu "Trong thí nghiệm Young về giao thoa ánh
    # sáng…" — 25 ký tự đầu giống nhau KHÔNG đủ kết luận trùng (26/11/2026: các câu 1.x
    # bị gộp mất). Số liệu trong đề khác nhau → hai câu khác nhau.
    na, nb = _q_numbers(a), _q_numbers(b)
    if na and nb and not (na <= nb or nb <= na):
        return False
    from difflib import SequenceMatcher
    i = long_.find(short[:25])
    if i >= 0:
        return SequenceMatcher(None, short, long_[i:i + len(short)]).ratio() >= 0.8
    return SequenceMatcher(None, ka, kb).ratio() >= 0.6


def _parts_key(q: dict) -> set:
    """Phương án / ý a-d đã chuẩn hoá (bỏ nhãn "A." "a)", bỏ dấu câu) — đủ dài để so."""
    out = set()
    for s in list(q.get('options') or []) + list(q.get('sub_items') or []):
        s = re.sub(r'^\s*\(?[A-Da-d]\s*[).:]\s*', '', str(s)).lower()
        s = re.sub(r'[^0-9a-zà-ỹ]+', '', s)
        if len(s) >= 6:
            out.add(s)
    return out


def _likely_same(a: dict, b: dict) -> bool:
    """Hai bản ghi CÙNG SỐ có phải cùng một câu đọc 2 lần (vùng chồng lấn trang/dải)?
    Giống nội dung đề, HOẶC chung ≥ 1 phương án/ý (bản đọc lại chỉ còn đuôi câu), HOẶC
    một bản gần như rỗng (mẩu cụt). Đề có 2 câu khác nhau trùng số ("Câu 03" hai lần
    liền nhau — đề ghép từ nhiều nguồn) → KHÔNG phải trùng: giữ cả hai, đúng thứ tự."""
    if _same_question(a, b):
        return True
    if _parts_key(a) & _parts_key(b):
        return True
    for x in (a, b):
        bare = not x.get('options') and not x.get('sub_items')
        t = _Q_TAG_RE.sub('', x.get('text') or '').lstrip(' *_-–—.,;:…"“(')
        # mẩu đuôi câu vắt trang: viết tiếp bằng chữ thường ("tính thời gian rơi."),
        # hoặc ngắn mà không có phương án/ý
        if t[:1].islower() or (bare and len(_q_key(x)) < 25):
            return True
    return False


def _norm_label(s: str) -> str:
    return re.sub(r'[^0-9a-zà-ỹ]+', '', (s or '').lower())


_PART_ID_RE = re.compile(r'ph[àầa]n\s*([ivx]+|\d+)\b', re.IGNORECASE)


def _part_id(label: str) -> str:
    m = _PART_ID_RE.search(label or '')
    return m.group(1).lower() if m else ''


def _khoa_dong(d: str) -> str:
    """Dòng để so trùng: bỏ khoảng trắng và dấu đầu dòng, GIỮ lệnh LaTeX (công thức có \\varepsilon khác công
    thức không có)."""
    return re.sub(r'\s+', '', re.sub(r'^\s*[-•*+]+\s*', '', str(d or ''))).casefold()


def _cung_dong(a: str, b: str) -> bool:
    """Hai lần AI đọc cùng một dòng: giống ≥ 90 %, hoặc một bên bị cụt ở mép trang."""
    from difflib import SequenceMatcher
    x, y = _khoa_dong(a), _khoa_dong(b)
    if not x or not y:
        return False
    if x == y:
        return True
    if min(len(x), len(y)) < 12:
        return False
    return x.startswith(y) or y.startswith(x) or SequenceMatcher(None, x, y).ratio() >= 0.9


def _add_theory(merged: list, sec: dict, chong_lan: bool = False) -> None:
    """Thêm phần lý thuyết không có câu: mục nào đứng riêng mục nấy, đúng thứ tự. (Trước 26/12/2026 hai phần
    lý thuyết liền nhau bị coi là một và chữ của phần sau bị bỏ: đề Bài 16 mất trọn mục Định luật Coulomb.)
    chong_lan: đang ở chỗ giáp hai trang / hai dải, nơi một mục có thể được đọc hai lần. Chỉ ở đó mới ghép:
    mục cùng tên có dòng trùng, hoặc không tên thì nối tiếp mục ngay trước, và chỉ bỏ đúng dòng trùng."""
    sec = {**sec, 'intro': '\n'.join(map(str, sec['intro'])) if isinstance(sec.get('intro'), list) else str(sec.get('intro') or ''),
           'questions': []}
    if not chong_lan:
        merged.append(sec)
        return
    dong = [d for d in sec['intro'].split('\n') if d.strip()]
    ten = _norm_label(sec.get('label'))
    dich = None
    for s in reversed(merged[-4:]):
        if s.get('type') != 'ly_thuyet' or s.get('questions'):
            continue
        cu = [d for d in str(s.get('intro') or '').split('\n') if d.strip()]
        trung = any(_cung_dong(a, b) for a in dong for b in cu)
        if ten and _norm_label(s.get('label')) == ten and (trung or not dong or not cu):
            dich = s
            break
        if not ten and s is merged[-1]:
            dich = s
            break
        if ten and dong and all(any(_cung_dong(a, b) for b in cu + [str(s.get('label') or '')]) for a in dong) \
                and any(_cung_dong(sec.get('label'), b) for b in cu):
            return                                  # cả tiêu đề lẫn nội dung đã nằm trong mục trên
    if dich is None:
        merged.append(sec)
        return
    cu = [d for d in str(dich.get('intro') or '').split('\n') if d.strip()]
    for d in dong:
        k = next((k for k, c in enumerate(cu) if _cung_dong(c, d)), None)
        if k is None:
            cu.append(d)
        elif len(_khoa_dong(d)) > len(_khoa_dong(cu[k])):
            cu[k] = d                               # dòng cụt ở mép trang trên, trang dưới đọc được trọn
    dich['intro'] = '\n'.join(cu)


_PHAN_TRAN = ('tra_loi_ngan', 'tu_luan')      # hai dạng mà câu chỉ có lời đề, AI hay ghi lẫn nhau


def _cau_tran(q: dict) -> bool:
    return not (q.get('options') or q.get('sub_items'))


def _co_tieu_de(chu: str, label: str, stype: str) -> bool:
    """Trang có in tiêu đề này, hay một dòng tiêu đề khác của dạng này, không."""
    if (n := _norm_label(label)) and n in _norm_label(chu):
        return True
    return any(len(d) < 120 and not match_question(d) and detect_section_type(d) == stype for d in map(str.strip, chu.split('\n')) if d)


def _bo_phuong_an_mo_coi(merged: list, sections: list) -> list:
    """Bốn phương án của câu cuối trang trước rớt sang đầu trang này: AI bịa ra một câu để chứa chúng (đề moment, 02/01/2027).
    Câu đầu trang có đúng các phương án của câu cuối ở một trong ba phần gần nhất (ảnh trang trước có kèm đầu trang này nên
    sau câu ấy có khi đã là câu Đúng–Sai của phần mới), mà số không phải số kế tiếp → bỏ."""
    gon = lambda q: [re.sub(r'\W+', '', str(o)).lower() for o in q.get('options') or []]
    k = next((k for k, s in enumerate(sections) if isinstance(s, dict) and s.get('questions')), None)
    if k is None:
        return sections
    dau = sections[k]['questions'][0]
    b = _int_or_none(dau.get('number'))
    so = [_int_or_none(s['questions'][-1].get('number')) for s in merged[-3:] if s.get('questions') and gon(s['questions'][-1]) == gon(dau)]
    if len(gon(dau)) < 3 or b is None or not so or any(a is None or b in (a, a + 1) for a in so):
        return sections
    con = {**sections[k], 'questions': sections[k]['questions'][1:]}
    return [*sections[:k], *([con] if con['questions'] or con.get('intro') else []), *sections[k + 1:]]


def _so_cau_noi_tiep(truoc: dict, sec: dict, chu) -> int:
    """Trang sau không có tiêu đề nên AI tự đặt tên và dạng ("Bài tập tự luận") cho mấy câu còn lại của phần Trả lời ngắn
    ở trang trước → số câu đầu của sec thuộc về phần trước. Chỉ nhận khi tiêu đề phần trước ghi rõ dạng câu, trang này
    không in tiêu đề mới (chu: chữ của trang, None là không biết nên không đụng), và số câu chạy tiếp."""
    a, b = truoc.get('type'), sec.get('type')
    qs = truoc.get('questions') or []
    if (chu is None or a == b or a not in _PHAN_TRAN or b not in _PHAN_TRAN or not qs or sec.get('intro')
            or detect_section_type(truoc.get('label') or '') != a or _co_tieu_de(chu, sec.get('label') or '', b)):
        return 0
    cuoi, n = _int_or_none(qs[-1].get('number')), 0
    if cuoi is None or not _cau_tran(qs[-1]) or qs[-1].get('kind'):
        return 0
    for q in sec.get('questions') or []:
        so = _int_or_none(q.get('number'))
        if so is None or not _cau_tran(q) or q.get('kind'):
            break
        if so == cuoi + 1:
            cuoi = so
        elif not (so <= cuoi and any(str(x.get('number')) == str(q.get('number')) and _likely_same(x, q) for x in qs[-_DEDUPE_WINDOW:])):
            break
        n += 1
    return n


def _merge_vision_sections(section_lists: List[list], dedupe: str = '', chu_trang: list = None) -> list:
    """Gộp sections từ nhiều batch (theo thứ tự trang/dải). Nối phần cùng type khi:
    không nhãn, nhãn trùng, hoặc nhãn này là dạng rút gọn của nhãn kia ("PHẦN I" vs
    "PHẦN I - CÂU TRẮC NGHIỆM…" — AI tự đặt nhãn cho trang không có tiêu đề); phần
    'khac' KHÔNG nhãn đứng sau phần khác = phần tiếp nối.
    dedupe='any': các dải chồng lấn của 1 trang → câu trùng số ở BẤT KỲ đâu trong phần
    → giữ bản dài hơn. dedupe='last': ghép các trang → so với câu CUỐI (câu vắt trang
    xuất hiện 2 lần liền nhau) và với _DEDUPE_WINDOW−1 câu trước nó khi trùng số VÀ
    giống nội dung — vùng chồng lấn giữa 2 trang (_page_with_next) có thể chứa ≥ 2
    câu: [..., 9, 10] + [9, 10, 11...] trước đây để lọt cả 2 bản (đề 28 câu thành 30).
    Phải giống nội dung vì số câu đếm lại từ 1 khi sang phần mới.
    Ví dụ và câu hỏi không bao giờ trùng nhau (khoá = loại + số — question_kind K4);
    phần toàn ví dụ nối với phần toàn ví dụ liền trước dù AI đặt type khác nhau.
    chu_trang: chữ của từng trang, cùng thứ tự với section_lists (_so_cau_noi_tiep)."""
    from core.question_kind import tag_dict_sections, is_example_dict_section
    for _secs in section_lists or []:
        tag_dict_sections(_secs)
    merged: list = []

    def _qk(q: dict) -> str:
        return f"{q.get('kind') or ''}:{q.get('number')}"

    def _eff(sec: dict) -> str:
        return 'vi_du' if is_example_dict_section(sec) else (sec.get('type') or 'khac')

    def _cung_so(a: dict, b: dict) -> bool:
        """Trùng loại + số. "Bài 4." ở chỗ giáp trang: một lần đọc AI ghi ví dụ, lần kia ghi câu → nguyên văn dài trùng nhau thì vẫn là một."""
        return _qk(a) == _qk(b) or (str(a.get('number')) == str(b.get('number')) and min(len(_q_key(a)), len(_q_key(b))) >= 40
                                    and _same_question(a, b))

    def _add_q(sec: dict, q: dict):
        qs = sec.setdefault('questions', [])
        if dedupe:
            # ý 4., 5. của ví dụ trước vắt sang trang sau (AI ghi thành mục / phần mới)
            prevs = list(qs[-2:])
            for other in merged[-3:]:
                if other is not sec and (other.get('questions') or []):
                    prevs.append(other['questions'][-1])
            if any(_is_continued_item(p, q) for p in prevs):
                if q.get('solution'):
                    _giai.giu_giai(next(p for p in prevs if _is_continued_item(p, q)), q)
                return
        if dedupe and qs:
            if dedupe == 'any':
                cands = range(len(qs))
            else:
                cands = range(len(qs) - 1, max(-1, len(qs) - 1 - _DEDUPE_WINDOW), -1)
            for k in cands:
                if not _cung_so(qs[k], q):
                    continue
                if dedupe == 'last' and k != len(qs) - 1:
                    if not _same_question(qs[k], q):
                        continue
                elif not _likely_same(qs[k], q):
                    continue        # cùng số nhưng là câu KHÁC (đề có 2 "Câu 03") → giữ cả hai
                if _q_len(q) > _q_len(qs[k]):
                    old, qs[k] = qs[k], q
                    # bản thắng thiếu đoạn dữ liệu câu ghép mà bản cũ có → giữ lại
                    for key in ('shared_context', 'shared_for'):
                        if old.get(key) and not q.get(key):
                            q[key] = old[key]
                    _giai.giu_giai(q, old)
                elif q.get('shared_context') and not qs[k].get('shared_context'):
                    qs[k]['shared_context'] = q['shared_context']
                    qs[k]['shared_for'] = q.get('shared_for')
                _giai.giu_giai(qs[k], q)
                return
        qs.append(q)

    def _dup_elsewhere(q: dict, stype: str, skip_last: bool) -> bool:
        """dedupe='last': câu đã có ở 1 trong 3 PHẦN gần nhất cùng loại (trùng số +
        giống nội dung) → giữ bản dài hơn tại chỗ cũ, bỏ bản mới. Chỗ giáp 2 trang AI
        hay đọc lại vùng chồng lấn thành các phần lẻ ("PHẦN II" [1] → "PHẦN I" [18]
        → "PHẦN II" [1..4]) — chỉ so trong phần cuối thì lọt câu trùng."""
        recent = merged[-3:-1] if skip_last else merged[-3:]
        for sec in reversed(recent):
            if (sec.get('type') or 'khac') != stype and not (
                    q.get('kind') == 'vi_du' and is_example_dict_section(sec)) and (
                    not _cau_tran(q) or len(_q_key(q)) < 40 or (sec.get('type') not in ('tu_luan', 'khac') and not (
                        stype in ('tu_luan', 'khac') and sec.get('type') == 'tra_loi_ngan'))):
                continue
            qs = sec.get('questions') or []
            for k in range(len(qs) - 1, max(-1, len(qs) - 1 - _DEDUPE_WINDOW), -1):
                if _cung_so(qs[k], q) and _same_question(qs[k], q):
                    if _q_len(q) > _q_len(qs[k]):
                        for key in ('shared_context', 'shared_for'):
                            if qs[k].get(key) and not q.get(key):
                                q[key] = qs[k][key]
                        _giai.giu_giai(q, qs[k])
                        qs[k] = q
                    else:
                        _giai.giu_giai(qs[k], q)
                    return True
        return False

    for i_trang, sections in enumerate(section_lists):
        chu = chu_trang[i_trang] if chu_trang and i_trang < len(chu_trang) else None
        if dedupe == 'last' and merged:
            sections = _bo_phuong_an_mo_coi(merged, sections or [])
        n_truoc, lt_moi = len(merged), False       # lt_moi: trang này đã có mục lý thuyết mới → qua khỏi chỗ giáp
        for k_sec, sec in enumerate(sections or []):
            if not isinstance(sec, dict):
                continue
            stype = sec.get('type') or 'khac'
            label = (sec.get('label') or '').strip()
            if stype == 'ly_thuyet' and not (sec.get('questions') or []):
                # chỗ giáp trang: mấy phần đầu của trang mới có thể đã được đọc ở cuối trang trước
                _add_theory(merged, sec, chong_lan=bool(dedupe) and bool(merged) and k_sec < 3 and not lt_moi)
                lt_moi = lt_moi or len(merged) > n_truoc
                continue
            if dedupe == 'last' and merged and (n_noi := _so_cau_noi_tiep(merged[-1], sec, chu)):
                for q in sec['questions'][:n_noi]:
                    if not _dup_elsewhere(q, merged[-1]['type'], skip_last=True):
                        _add_q(merged[-1], q)
                if n_noi == len(sec['questions']):
                    continue
                sec = {**sec, 'questions': sec['questions'][n_noi:]}
            cont = False
            if merged:
                pl, nl = _norm_label(merged[-1].get('label')), _norm_label(label)
                same_type = stype == merged[-1].get('type') or (
                    _eff(sec) == 'vi_du' and _eff(merged[-1]) == 'vi_du')
                pid, nid = _part_id(merged[-1].get('label')), _part_id(label)
                # Đề VN mỗi loại chỉ có 1 phần → 2 phần cùng type liền nhau = 1 phần bị
                # cắt (trang/dải); AI hay tự đặt nhãn ngắn ("TRẮC NGHIỆM", "PHẦN I") cho
                # trang không có tiêu đề. Chỉ tách khi 2 nhãn ghi số PHẦN khác nhau.
                cont = (same_type and (not nl or nl == pl or not pid or not nid or pid == nid)) \
                    or (stype == 'khac' and not nl)
            if cont:
                for q in (sec.get('questions') or []):
                    if dedupe == 'last' and _dup_elsewhere(q, stype, skip_last=True):
                        continue
                    _add_q(merged[-1], q)
                if sec.get('intro') and not merged[-1].get('intro'):
                    merged[-1]['intro'] = sec['intro']
                if len(label) > len(merged[-1].get('label') or ''):
                    merged[-1]['label'] = label
            else:
                new_sec = dict(sec)
                new_sec['questions'] = []
                for q in (sec.get('questions') or []):
                    if dedupe == 'last' and _dup_elsewhere(q, stype, skip_last=False):
                        continue
                    _add_q(new_sec, q)
                # phần lẻ chỉ gồm câu trùng (vùng chồng lấn giữa 2 trang) → bỏ hẳn
                if new_sec['questions'] or not sec.get('questions'):
                    merged.append(new_sec)
    return merged


def _page_with_next(page_images: List[PILImage.Image], i: int, frac: float = 0.22) -> PILImage.Image:
    """Ảnh trang i + dải TRÊN của trang i+1 (22 % chiều cao): câu/ý a-b-c-d vắt trang
    được thấy trọn trong 1 ảnh (chỉ xảy ra khi phải đọc từng trang; gọi cả đề thì
    AI thấy mọi trang). Phần đuôi cụt ở ảnh trang i+1 sẽ bị bỏ theo _STRIP_HINT và
    bản trùng được dedupe 'last' loại."""
    img = page_images[i]
    if i + 1 >= len(page_images):
        return img
    nxt = page_images[i + 1]
    w, h = img.size
    nh = int(nxt.size[1] * frac)
    if nh <= 0:
        return img
    tail = _rgb(nxt).crop((0, 0, nxt.size[0], nh))
    if tail.size[0] != w:
        tail = tail.resize((w, int(nh * w / max(tail.size[0], 1))))
    out = PILImage.new('RGB', (w, h + tail.size[1]), 'white')
    out.paste(_rgb(img), (0, 0))
    out.paste(tail, (0, h))
    return out


def _page_strips(img: PILImage.Image, n: int = 3):
    """Chia ảnh trang thành n dải ngang chồng lấn 1/3 dải (câu cụt ở dải này sẽ trọn ở
    dải kế). Trả [(y0_px, y1_px, ảnh cắt)]."""
    img = _rgb(img)
    w, h = img.size
    sh = h / n
    ov = int(sh / 3)
    out = []
    for i in range(n):
        y0 = max(0, int(i * sh) - ov)
        y1 = min(h, int((i + 1) * sh) + ov)
        out.append((y0, y1, img.crop((0, y0, w, y1))))
    return out


def _section_numbers(sections: list) -> set:
    return {str(q.get('number')) for sec in (sections or []) for q in (sec.get('questions') or [])}


def _int_or_none(v):
    """Số câu, hoặc None. AI tách Câu 61 thành "61a", "61b" thì vẫn là câu 61 (từng bị coi là đọc sót → in hai lần)."""
    if isinstance(v, int):
        return v
    n = q_number(v, -1)
    return n if n >= 0 else None


def _fill_missing_examples(page_secs: list, regex_secs: list) -> list:
    """VÍ DỤ có trong lớp chữ của trang mà AI bỏ sót (ví dụ chỉ có hình + ý a, b, c hay bị
    rơi) → chèn bản đọc thường vào phần ví dụ của trang, đúng thứ tự số. → số đã chèn."""
    from core.question_kind import tag_dict_sections, VI_DU
    tag_dict_sections(page_secs)
    have = {str(q.get('number')) for sec in page_secs for q in (sec.get('questions') or [])
            if isinstance(q, dict) and q.get('kind') == VI_DU}
    miss = [q for sec in (regex_secs or []) for q in (sec.get('questions') or [])
            if q.get('kind') == VI_DU and str(q.get('number')) not in have
            and len((q.get('text') or '').strip()) >= 10]
    if not miss:
        return []
    dest = next((sec for sec in page_secs
                 if any(q.get('kind') == VI_DU for q in (sec.get('questions') or []))), None)
    if dest is None:
        first_reg = next((q for sec in regex_secs for q in (sec.get('questions') or [])), None)
        dest = {'type': 'tu_luan', 'label': 'VÍ DỤ', 'intro': '', 'questions': []}
        if first_reg is not None and first_reg.get('kind') == VI_DU:
            page_secs.insert(0, dest)
        else:
            page_secs.append(dest)
    qs = dest.setdefault('questions', [])
    added = []
    for q in miss:
        n = _int_or_none(q.get('number'))
        idx = len(qs)
        if n is not None:
            for k, x in enumerate(qs):
                xn = _int_or_none(x.get('number'))
                if x.get('kind') == VI_DU and xn is not None and xn > n:
                    idx = k
                    break
            else:
                # sau ví dụ cuối cùng (không chen vào sau câu hỏi thường)
                last_ex = max((k for k, x in enumerate(qs) if x.get('kind') == VI_DU),
                              default=len(qs) - 1)
                idx = last_ex + 1
        qs.insert(idx, dict(q))
        added.append(str(q.get('number')))
    return added


def _chu_cum(q: dict) -> set:
    """Các cụm 3 từ của một câu, chỉ lấy chữ (AI viết công thức bằng LaTeX, lớp chữ thì không)."""
    t = re.sub(r'\$[^$]*\$|\\[A-Za-z]+', ' ', nfc(' '.join(str(x) for x in [q.get('text')] + list(q.get('options') or []) + list(q.get('sub_items') or []))))
    w = [x for x in re.findall(r'[^\W\d_]+', t.lower()) if len(x) >= 2]
    return {' '.join(w[i:i + 3]) for i in range(len(w) - 2)}


def _chu_tron(s) -> str:
    """Cả chữ, số và công thức của một đoạn, viết phẳng để so: "$F_1 = 3\\,\\mathrm{N}$" và "F1 = 3 N" ra như nhau."""
    from core.latex_normalize import latex_to_plain
    t = unicodedata.normalize('NFKC', latex_to_plain(re.sub(r'\\[,;:! ]|~', ' ', nfc(str(s or '')).replace('$', ' '))))
    return re.sub(r'[\W_]+', '', t.casefold())


def _khop_bai(secs: list, regex_secs: list) -> list:
    """Ghép một–một các bài "Bài n. …" của lớp chữ với câu AI đọc ra, theo NỘI DUNG chứ không theo số ("Bài 4" và "Câu 4" là hai
    câu). Câu khớp được đánh dấu 'bai' để không đếm vào dãy "Câu n.". → các bài AI chưa có."""
    bai = [q for sec in (regex_secs or []) for q in (sec.get('questions') or []) if q.get('bai')]
    co = [(q, _chu_cum(q)) for sec in secs or [] for q in (sec.get('questions') or []) if isinstance(q, dict)]
    if not bai:
        return []
    diem, tron = [], [_chu_tron(q.get('text'))[:240] for q, _ in co]
    for i, b in enumerate(bai):
        cb, tb = _chu_cum(b), _chu_tron(b.get('text'))[:240]
        for j, (q, cq) in enumerate(co):
            d = len(cb & cq) / max(1, min(len(cb), len(cq)))
            if d < 0.5 and min(len(cb), len(cq)) < 6 and tb and tron[j]:       # đề ngắn, toàn công thức: ít chữ để so thì so cả số và kí hiệu
                d = SequenceMatcher(None, tb, tron[j], autojunk=False).ratio() - .1
                if d >= .35 and not q.get('options') and q_number(q.get('number'), 0) == q_number(b.get('number'), -1):
                    d = max(d, .5)
            if d >= 0.5:
                diem.append((d + 0.1 * (q_number(q.get('number'), 0) == q_number(b.get('number'), -1)), i, j))
    xong_b, xong_q = set(), set()
    for _, i, j in sorted(diem, key=lambda x: -x[0]):
        if i not in xong_b and j not in xong_q:
            xong_b.add(i)
            xong_q.add(j)
            co[j][0]['bai'] = True
    # dòng ấy nằm sẵn trong tên phần hay lời dẫn AI đọc ra (tên bài học, đoạn lý thuyết): không phải câu bị sót
    dan = _chu_tron(' '.join(f"{sec.get('label') or ''} {sec.get('intro') if isinstance(sec.get('intro'), str) else ''}" for sec in secs or [] if isinstance(sec, dict)))
    return [b for i, b in enumerate(bai) if i not in xong_b and len((b.get('text') or '').strip()) >= 25 and _chu_tron((b.get('text') or '')[:60])[:24] not in dan]


def _bai_trong_loi_dan(secs: list) -> list:
    """AI chép cả bài tập "Bài 4. Một thanh… Tính…" vào lời dẫn của phần → rút ra thành câu, sửa tại chỗ. Phần tự luận: thành câu đầu phần ấy;
    phần khác (trắc nghiệm, lý thuyết…): một phần tự luận riêng đứng trước nó, sau nó nếu là lý thuyết. → số các bài đã rút."""
    ra, them = [], []
    for sec in secs or []:
        dong = str(sec.get('intro') or '').split('\n') if isinstance(sec, dict) and not isinstance(sec.get('intro'), list) else []
        moc = [i for i, d in enumerate(dong) if _qkind.la_bai_tap(re.sub(r'\*\*', '', d), sau=dong[i + 1:])]
        bai = []
        for i, j in zip(moc, moc[1:] + [len(dong)]):
            so, de = _qkind.la_bai_tap(re.sub(r'\*\*', '', dong[i]), sau=dong[i + 1:])
            j = next((k for k in range(i + 1, j) if _qkind.het_bai(dong[k])), j)      # mục lý thuyết đứng dưới bài mẫu ở lại lời dẫn
            de = '\n'.join([de] + dong[i + 1:j]).strip()
            if _qkind.la_bai_tap('Bài 1. ' + de.replace('\n', ' '), chac=True):
                bai.append((i, j, {'number': so, 'text': de, 'options': [], 'sub_items': [], 'bai': True}))
        if not bai:
            ra.append(sec)
            continue
        bo = {k for i, j, _ in bai for k in range(i, j)}
        cau = [b for _, _, b in bai]
        sec = {**sec, 'intro': '\n'.join(d for k, d in enumerate(dong) if k not in bo).strip()}
        them += [str(b['number']) for b in cau]
        if sec.get('type') in ('tu_luan', 'khac'):
            ra.append({**sec, 'questions': cau + list(sec.get('questions') or [])})
            continue
        rieng = {'type': 'tu_luan', 'label': '', 'intro': '', 'questions': cau}
        ra += [sec, rieng] if sec.get('type') == 'ly_thuyet' and not sec.get('questions') else [rieng, sec]
    secs[:] = ra
    return them


def _fill_missing_bai(page_secs: list, regex_secs: list) -> list:
    """Bài tập đánh "Bài n. …" (hay đứng trước tiêu đề PHẦN, trước "Câu 1") mà AI bỏ sót hoặc chép vào lời dẫn → thành câu riêng đúng chỗ.
    Trước 02/01/2027 cả bài mất tên, hình của nó rơi xuống câu trắc nghiệm đứng sau. → số các bài đã thêm."""
    _bai_trong_loi_dan(page_secs)
    added, thieu = [], _khop_bai(page_secs, regex_secs)
    order = [q for sec in (regex_secs or []) for q in (sec.get('questions') or [])]
    for b in thieu:
        k = next(i for i, x in enumerate(order) if x is b)
        q = {**b, 'kind': ''}
        sau = next((v for x in order[k + 1:] if (v := _locate_q(page_secs, x))), None)
        truoc = next((v for x in reversed(order[:k]) if (v := _locate_q(page_secs, x))), None)
        rieng = {'type': 'tu_luan', 'label': '', 'intro': '', 'questions': [q]}
        for sec, i in ([(truoc[0], truoc[1] + 1)] if truoc else []) + ([sau] if sau else []):
            if sec.get('type') in ('tu_luan', 'khac') and not all(x.get('kind') == 'vi_du' for x in sec['questions']):
                sec['questions'].insert(i, q)
                break
        else:
            if sau and sau[1] == 0:
                page_secs.insert(next(i for i, s in enumerate(page_secs) if s is sau[0]), rieng)
            elif truoc:
                page_secs.insert(next(i for i, s in enumerate(page_secs) if s is truoc[0]) + 1, rieng)
            else:
                page_secs.append(rieng)
        order[k] = q
        added.append(f"Bài {b.get('number')}")
    return added


def _bu_cau_ca_de(sections: list, regex_secs: list, runs: Optional[List[int]]) -> list:
    """AI đọc cả đề một lượt mà thiếu câu so với lớp chữ (hay rơi câu khó có dấu sao) → chèn bản lớp chữ của đúng những câu thiếu, đúng
    chỗ. Chỉ làm khi số câu không ghép được BẰNG ĐÚNG số câu thiếu (ghép theo thứ tự + độ giống chữ); không chắc thì để nguyên
    cho phần cảnh báo nói. → số các câu đã bù."""
    from core.figure_rules import align_order, norm_text

    def la_cau(q):
        return isinstance(q, dict) and q.get('kind') != 'vi_du' and not q.get('bai')

    def day(qs):
        return [(q_number(q.get('number'), 0), norm_text(str(q.get('text') or '') or ' '.join(map(str, q.get('options') or [])))) for q in qs]
    thieu = sum(runs or []) - sum(_section_counts(sections))
    tep = [q for sec in regex_secs or [] for q in (sec.get('questions') or []) if la_cau(q)]
    if thieu <= 0 or len(tep) != sum(runs):
        return []
    ai = [(sec, q) for sec in sections for q in (sec.get('questions') or []) if la_cau(q)]
    a, b = day([q for _, q in ai]), day(tep)
    ve = {j: i for i, j in _fill_gaps_by_number(align_order(a, b), a, b).items()}
    sot = [j for j in range(len(tep)) if j not in ve]
    if len(sot) != thieu:
        return []
    cho = {j: ai[i] for j, i in ve.items()}
    for j in sot:
        truoc = next((cho[k] for k in range(j - 1, -1, -1) if k in cho), None)
        sau = next((cho[k] for k in range(j + 1, len(tep)) if k in cho), None)
        sec, moc, d = (sau[0], sau[1], 0) if sau and (truoc is None or b[j][0] == 1) else (truoc[0], truoc[1], 1)
        q = dict(tep[j])
        sec['questions'].insert(next(n for n, x in enumerate(sec['questions']) if x is moc) + d, q)
        cho[j] = (sec, q)
    return [str(tep[j].get('number')) for j in sot]


def _cat_phuong_an_lap(secs: list) -> None:
    """Câu có A B C D A B C D… mà bộ phương án sau đã là của câu khác (AI dồn câu, lớp chữ đã bù câu ấy) → chỉ giữ bộ đầu."""
    tat = [q for sec in secs or [] for q in (sec.get('questions') or []) if isinstance(q, dict)]
    for q in tat:
        o = [str(x) for x in q.get('options') or []]
        k = next((i for i in range(2, len(o)) if re.match(r'\s*\(?A\s*[.):]', o[i])), None)
        if k and any(x is not q and len(_parts_key({'options': o[k:]}) & _parts_key(x)) >= 2 for x in tat):
            q['options'] = o[:k]


def _fill_missing_cau(page_secs: list, regex_secs: list, cau_nums: set) -> list:
    """Trang AI đọc ĐƯỢC nhưng làm rơi câu: câu có dòng 'Câu N.' trong lớp chữ của trang
    (cau_nums) mà không có trong kết quả AI → chèn bản đọc thường (_fill_missing_from_regex).
    Chỉ xét số thuộc cau_nums: dòng '1. Đồ thị đường đẳng nhiệt' của phần lý thuyết không
    bao giờ bị coi là câu. Trang có ≥ 2 dãy câu (số lặp) → bỏ qua (không đủ tin)."""
    if not cau_nums or not page_secs:
        return []
    # "Bài 4." đánh số riêng: không so với dãy "Câu n." (_khop_bai đã đánh dấu câu của AI)
    regex_secs = [dict(sec, questions=[q for q in (sec.get('questions') or []) if not q.get('bai')]) for sec in regex_secs or []]
    if not any((q.get('kind') or '') != 'vi_du' and _int_or_none(q.get('number')) in cau_nums
               for sec in page_secs for q in (sec.get('questions') or [])):
        return []                 # AI không đọc ra câu nào của trang → không đối chiếu được
    nums_reg = [_int_or_none(q.get('number')) for sec in (regex_secs or [])
                for q in (sec.get('questions') or []) if (q.get('kind') or '') != 'vi_du']
    if len([n for n in nums_reg if n in cau_nums]) != len({n for n in nums_reg if n in cau_nums}):
        return []
    cand = []
    for sec in regex_secs or []:
        qs = [q for q in (sec.get('questions') or [])
              if (q.get('kind') or '') != 'vi_du' and _int_or_none(q.get('number')) in cau_nums]
        if qs:
            cand.append(dict(sec, questions=qs))
    if not cand:
        return []
    have = {_int_or_none(q.get('number')) for sec in page_secs
            for q in (sec.get('questions') or []) if (q.get('kind') or '') != 'vi_du' and not q.get('bai')}
    cand = [dict(sec, questions=[q for q in sec['questions']
                                 if _int_or_none(q.get('number')) not in have]) for sec in cand]
    cand = [sec for sec in cand if sec['questions']]
    if not cand:
        return []
    # đích: chỉ phần CÂU HỎI (không chèn vào phần ví dụ)
    targets = [sec for sec in page_secs
               if not all(q.get('kind') == 'vi_du' for q in (sec.get('questions') or []) or [{}])]
    if not targets:
        return []
    # thứ tự ĐẦY ĐỦ của lớp chữ (cả câu AI đã đọc) để chèn câu thiếu đúng vị trí
    order = [q for sec in (regex_secs or []) for q in (sec.get('questions') or [])
             if (q.get('kind') or '') != 'vi_du']
    return _fill_missing_from_regex(targets, cand, full_order=order)


def _so_y(moi: str, cu: str) -> str:
    """So một ý trong bảng với ý cùng chữ cái AI đã đọc ra: 'cung' | 'cut' (bản cũ trống hoặc bị ngắt giữa chừng) | 'khac'."""
    from difflib import SequenceMatcher
    from core.latex_normalize import latex_to_plain
    a, b = (re.sub(r'[^0-9a-zà-ỹđ]+', '', latex_to_plain(bo_nhan(x)).lower()) for x in (moi, cu))          # AI viết "5 N" ở bảng, "$5\\ \\text{N}$" ở ý
    if a != b and a.startswith(b):
        return 'cut'
    return 'cung' if b.startswith(a) or SequenceMatcher(None, a, b).ratio() >= 0.8 else 'khac'


def ds_table_to_subitems(q, is_ds_section: bool = False) -> bool:
    """Bảng Đúng-Sai mà AI/lớp chữ chép thành bảng Markdown trong đề ("| a) … | | |")
    → các ý a)–d) VĂN BẢN THUẦN (sub_items), bỏ khung bảng + cột Đ/S trống. Hàng số
    liệu của bảng thật (Câu 7: "| Tia X | 3.10^16 đến … |") giữ nguyên. → có đổi không."""
    text = q.text or ''
    if '|' not in text:
        return False
    from core.exporter import _che_gach, khoi_bang, tach_o
    co = {m.group(1): i for i, s in enumerate(q.sub_items or []) for m in [_NHAN_RE.match(tron(s))] if m}      # ý AI đã đọc ra
    stmts, keep, header_idx = [], [], []

    def lay(ds_y) -> bool:                                                                       # chữ khác hẳn ý đã có: bảng là thứ khác (chú thích hình…), để nguyên trong đề
        ds_y = [(nhan, re.sub(r'\s*<br\s*/?>\s*', ' ', chu).strip()) for nhan, chu in ds_y]
        so = {nhan: _so_y(chu, q.sub_items[co[nhan]]) for nhan, chu in ds_y if nhan in co}
        if 'khac' in so.values() or len({nhan for nhan, _ in ds_y}) < len(ds_y):
            return False
        for nhan, chu in ds_y:
            stmts.append((nhan, chu, so.get(nhan)))
        return True
    for nhom, hang in khoi_bang(text):
        # phần khác: lưới "a) … | b) …" có thể là chú thích hình, chỉ nhận bảng có cột Đ, S
        y = hang and y_dung_sai(hang, phan_ds=is_ds_section)
        nhan = ''.join(sorted({v[0] for v in y or [] if v[0]} | set(co)))
        # hàng không nhãn mà có dấu đã đánh, hay còn thiếu nhãn: có thể là một ý bị rơi nhãn → để nguyên bảng, bộ xuất in theo đúng thứ tự hàng
        chac = y and nhan and not any(v[0] == '' or v[3] or v[2] and (not v[0] or dau_la(v[2])) for v in y) and not thieu_nhan(y) and (all(v[0] for v in y) or 'abcdefgh'.startswith(nhan))
        gom, dan, dau_de = [], [], []                                                             # câu dẫn trên ý đầu, dưới ý cuối: về đề; giữa hai ý: đứng đầu ý sau
        for v in y if chac else ():
            if not v[0]:
                dan += [d for d in dong_trong_o(v[1], True) if not re.fullmatch(r'câu\s*\d+\W*', tron(d), re.I)]          # số câu đã có ở thẻ câu
            else:
                dau_de = dau_de if gom else dan
                gom.append((v[0], ' '.join(dan * bool(gom) + [bo_nhan(v[1])])))
                dan = []
        if gom and lay(gom):
            keep += dau_de + dan
            continue
        # bảng số liệu có lẫn hàng nhận định: chỉ rút những hàng mà ngoài một ý ra không còn chữ nào
        o_dong = [[c.replace('\x00', '|') for c in tach_o(_che_gach(ln))] for ln in nhom] if hang and not y else []
        ke = {k for k, r in enumerate(o_dong) if all(re.fullmatch(r':?-{2,}:?', c.strip()) or not c.strip() for c in r)}
        chu = {k: [c for c in r if co_chu(tron(c)) or re.search(r'…|\.{3}|_{3}', c)] for k, r in enumerate(o_dong) if k not in ke}        # dòng chấm: chỗ để điền
        rut = {k: _NHAN_RE.match(tron(v[0])).group(1) for k, v in chu.items() if len(v) == 1 and _NHAN_RE.match(tron(v[0])) and bo_nhan(v[0]).strip()
               and not any(_NHAN_RE.match(tron(d)) for d in dong_trong_o(v[0])[1:])}                # hai ý trong một ô: để bộ xuất chia dòng
        khac = [k for k in chu if k not in rut]
        ten_cot = {k for k in khac if all(_TU_TIEU_DE_RE.fullmatch(tron(c)) for c in o_dong[k])}                 # "Phát biểu | Đ | S"
        # hàng khác cũng mang nhãn, hay chỉ còn một hàng tên cột: bảng thật có ô thiếu, bảng để học sinh điền; hàng khác chỉ có một ô chữ: bộ xuất chia dòng
        dang_do = any(len(chu[k]) == 1 and max((n for n in chu if n < k), default=-1) in rut for k in khac)        # hàng một ô chữ ngay dưới một ý: có thể là phần còn lại của ý ấy
        if not rut or dang_do or any(co_nhan(tron(c)) for k in khac for c in chu[k]) or 0 < max((len(chu[k]) for k in khac if k not in ten_cot), default=0) < 2 or sum(len(chu[k]) > 1 for k in khac) == 1 or not lay([(n, bo_nhan(chu[k][0])) for k, n in rut.items()]):
            keep += nhom
            continue
        for k, ln in enumerate(nhom):
            sau = next((n for n in range(k + 1, len(nhom)) if n not in ke), None)
            if k in rut or sau in rut and k in ten_cot and chu[k]:
                continue
            header_idx += [len(keep)] * (k in ke)                                                # dòng kẻ |---| — xử lý sau
            keep.append(ln)
    if not stmts or not (is_ds_section or len(stmts) >= 2 or q.sub_items):
        return False
    # dòng kẻ |---| còn lại không thuộc bảng nào (bảng Đ/S đã bỏ) → bỏ
    out = []
    for k, ln in enumerate(keep):
        if k in header_idx:
            prev_tab = k > 0 and keep[k - 1].strip().startswith('|')
            nxt_tab = k + 1 < len(keep) and keep[k + 1].strip().startswith('|')
            if not (prev_tab and nxt_tab):
                continue
        out.append(ln)
    q.text = re.sub(r'\n{3,}', '\n\n', '\n'.join(out)).strip()
    q.sub_items = list(q.sub_items or [])
    for nhan, chu, so in stmts:
        if so == 'cut':
            q.sub_items[co[nhan]] = f'{nhan}) {chu}'
        elif so is None:
            q.sub_items.append(f'{nhan}) {chu}')
    nhan = [m and m.group(1) for m in map(_NHAN_RE.match, map(tron, q.sub_items))]
    if all(nhan) and len(set(nhan)) == len(nhan):                                                # AI đã đọc riêng ý d): xếp lại a, b, c, d
        q.sub_items = [x for _, x in sorted(zip(nhan, q.sub_items))]
    return True


def plain_ds_tables(doc) -> int:
    """Chốt chung sau MỌI đường nhập: bảng Đúng-Sai → ý a)–d) văn bản thuần."""
    n = 0
    for sec in doc.sections:
        for q in sec.questions:
            try:
                n += ds_table_to_subitems(q, sec.type == 'dung_sai')
            except Exception as e:
                print(f'[bảng Đ/S] câu {q.number}: {e!r}', flush=True)
    return n


_ABCD_RE = re.compile(r'[\s(*]*[A-D][\s*]*[.):]')


def split_mixed_sections(doc) -> int:
    """Chốt chung sau MỌI đường nhập: một phần lẫn nhiều dạng câu thì tách ở chỗ đổi dạng, giữ nguyên
    thứ tự câu. Đề không có tiêu đề PHẦN (chuyên đề, phiếu bài tập) hay bị AI dồn trắc nghiệm, Đúng–Sai,
    trả lời ngắn vào một phần rồi ghi một dạng cho cả phần → xuất Azota mất phương án (25/12/2026).
    Cả phần đều có A–D mà AI ghi "tự luận" cũng sửa lại. Tiêu đề đã ghi rõ dạng câu thì tin tiêu đề.
    → số phần tách thêm."""
    out, before = [], len(doc.sections)
    for sec in doc.sections:
        if (sec.type not in ('trac_nghiem_lua_chon', 'dung_sai', 'tra_loi_ngan', 'tu_luan')
                or detect_section_type(sec.label or '') or not sec.questions):
            out.append(sec)
            continue
        runs = []
        for q in sec.questions:
            typ = sec.type
            if len(q.options) >= 3 and not q.sub_items and all(_ABCD_RE.match(str(o)) for o in q.options):
                typ = 'trac_nghiem_lua_chon'
            elif len(q.sub_items) == 4 and not q.options and typ != 'tu_luan':
                typ = 'dung_sai'                # tự luận có ý a) b) c) d) là bình thường
            if runs and (typ == runs[-1][0] or (q.group_id and q.group_id == runs[-1][1][-1].group_id)):
                runs[-1][1].append(q)           # câu ghép dùng chung dữ liệu thì không cắt đôi
            else:
                runs.append((typ, [q]))
        sec.type, sec.questions = runs[0]
        out += [sec] + [Section(type=t, questions=qs) for t, qs in runs[1:]]
    doc.sections = out
    return len(out) - before


def _locate_q(page_secs: list, ref: dict):
    """(phần, chỉ số) của câu ref trong page_secs: cùng loại + số; nhiều bản trùng số →
    bản giống nội dung. Không chắc → None."""
    key = (ref.get('kind') or '', str(ref.get('number')))
    hits = [(s, k) for s in page_secs for k, x in enumerate(s.get('questions') or [])
            if isinstance(x, dict) and ((x.get('kind') or ''), str(x.get('number'))) == key]
    if len(hits) == 1:
        return hits[0]
    for s, k in hits:
        if _same_question(s['questions'][k], ref):
            return s, k
    return None


def _neighbor_slot(page_secs: list, order: list, q: dict):
    """Chỗ chèn câu q theo thứ tự lớp chữ `order`: sau câu gần nhất phía TRƯỚC đã có
    trong page_secs, không có thì trước câu gần nhất phía SAU. → (phần, chỉ số) | None."""
    j = next((i for i, x in enumerate(order) if x is q), None)
    if j is None:
        return None
    for p in range(j - 1, -1, -1):
        loc = _locate_q(page_secs, order[p])
        if loc is not None:
            return loc[0], loc[1] + 1
    for p in range(j + 1, len(order)):
        loc = _locate_q(page_secs, order[p])
        if loc is not None:
            return loc
    return None


def _fill_missing_from_regex(page_secs: list, regex_secs: list,
                             full_order: list = None) -> list:
    """Câu có trong lớp chữ (đọc thường) nhưng Vision (dải) làm rơi → chèn bản đọc thường
    vào đúng phần, đúng thứ tự số. Phần đích: cùng type (PHẦN II → phần dung_sai của
    trang); phần 'khac' của lớp chữ = phần tiếp nối đầu trang → phần ĐẦU của trang;
    không có → phần cuối. Lưới an toàn cuối cùng để không mất câu — công thức bản
    đọc thường có thể vỡ nhưng còn hơn mất."""
    added = []
    for rsec in (regex_secs or []):
        rtype = rsec.get('type') or 'khac'
        rqs = [q for q in (rsec.get('questions') or [])
               if len((q.get('text') or '').strip()) >= 15]
        if not rqs:
            continue
        target = None
        if rtype != 'khac':
            target = next((s for s in page_secs if (s.get('type') or 'khac') == rtype), None)
        elif page_secs:
            target = page_secs[0]
        if target is None and page_secs:
            target = page_secs[-1]
        if target is None:
            page_secs.append({'type': rtype, 'label': rsec.get('label') or '',
                              'intro': rsec.get('intro') or '', 'questions': list(rqs)})
            added += [str(q.get('number')) for q in rqs]
            continue
        ttype = target.get('type') or 'khac'
        peers = [s for s in page_secs
                 if ttype == 'khac' or (s.get('type') or 'khac') == ttype] or [target]
        have = {str(x.get('number')) for s in peers for x in (s.get('questions') or [])}
        allq = list(full_order) if full_order is not None else list(rsec.get('questions') or [])
        for q in rqs:
            num = str(q.get('number'))
            if num in have:
                continue
            n = _int_or_none(num)
            # 1) Theo VỊ TRÍ THẬT trong file: chèn ngay sau câu đứng TRƯỚC nó trong lớp chữ
            #    (hoặc ngay trước câu đứng SAU nó). Đề không đánh số liền mạch ("… 57, 42,
            #    58" — câu chèn từ nguồn khác) mà chèn theo số thì câu bị đảo chỗ.
            # 2) Không tìm được láng giềng → phần đang chứa câu N−1 / N+1, rồi theo số.
            dest, idx = target, None
            loc = _neighbor_slot(page_secs, allq, q)
            if loc is not None:
                dest, idx = loc
            if idx is None and n is not None:
                for s in peers:
                    nums = [_int_or_none(x.get('number')) for x in (s.get('questions') or [])]
                    if (n - 1) in nums:
                        dest, idx = s, len(nums) - 1 - nums[::-1].index(n - 1) + 1
                        break
                    if (n + 1) in nums:
                        dest, idx = s, nums.index(n + 1)
                        break
            qs = dest.setdefault('questions', [])
            if idx is None:
                idx = len(qs)
                if n is not None:
                    for k, x in enumerate(qs):
                        xn = _int_or_none(x.get('number'))
                        if xn is not None and xn > n:
                            idx = k
                            break
            qs.insert(idx, q)
            have.add(num)
            added.append(num)
    return added


def _add_from_pages(sections: list, page_lists: List[list]) -> List[str]:
    """Đối chiếu bản AI đọc CẢ ĐỀ một lượt với các bản đọc TỪNG TRANG, sửa tại chỗ: bù câu thiếu và ý /
    phương án thiếu, bỏ câu bị chép nhầm sang phần khác. → số các câu đã bù.
    Hai cách đọc sai ở hai chỗ khác nhau (đo 25/12/2026 với Haiku, đề scan): đọc cả đề hay dừng ở chữ
    "HẾT" (27/37 câu), hoặc thấy "trả lời từ câu 1 đến câu 4" mà phần đó chỉ có 2 câu thì lấy câu của phần
    sau điền cho đủ; đọc từng trang hay rơi câu vắt trang (36/37)."""
    from difflib import SequenceMatcher

    def parts(q):
        return (q.get('options') or []) + (q.get('sub_items') or [])

    def num(q):
        return q_number(q.get('number'), 0)

    def key(q):
        return _src_key(' '.join(str(x) for x in [q.get('text')] + parts(q)))

    def long_parts(q):
        return {p for p in _parts_key(q) if len(p) >= 12}

    def every():
        return [(s, x) for s in sections for x in (s.get('questions') or [])]

    def overlap(x, q):
        """Phần chữ trùng nhau so với bản ngắn hơn. Đo trên hai lần đọc của hai đề thật: cùng câu từ 0,87;
        khác câu mà cùng số tối đa 0,52; khác số thì có khi giống hệt, chỉ khác hình."""
        a, b = key(x), key(q)
        short = max(1, min(len(a), len(b)))
        return sum(m.size for m in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()
                   if m.size >= min(8, short)) / short

    def find(q, top):
        for s, x in every():
            if num(q) and num(x) == num(q) and (overlap(x, q) >= 0.7 or (
                    long_parts(x) & long_parts(q) and _q_key(x)[:25] == _q_key(q)[:25])):
                return s, x
        if top:                         # đuôi câu ở đầu trang: chỉ còn các ý, số câu là AI đoán
            n, s, x = max(((len(long_parts(x) & long_parts(q)), s, x) for s, x in every()),
                          key=lambda t: t[0], default=(0, None, None))
            if n >= 2:
                return s, x
        return next(((s, x) for s, x in every() if not num(q) and overlap(x, q) >= 0.9), None)

    def twin(q, typ, among=None):
        """Câu này có nguyên văn ở một phần dạng khác."""
        return len(key(q)) >= 40 and any(
            x is not q and (s.get('type') or 'khac') != typ and (among is None or id(x) in among)
            and overlap(x, q) >= 0.85 for s, x in every())

    added, seen, last = [], set(), None     # last: câu gần nhất phía trước đã có, dạng (phần, câu)
    for i, secs in enumerate(page_lists):
        page = [(s.get('type') or 'khac', s.get('label') or '', q) for s in (secs or []) if isinstance(s, dict)
                for q in (s.get('questions') or []) if isinstance(q, dict)]
        for j, (typ, label, q) in enumerate(page):
            same = find(q, i > 0 and j == 0)
            if same:
                last, x = same, same[1]
                seen.add(id(x))
                if len(parts(x)) < len(parts(q)) <= 4:      # ý a)–d) sang trang sau, bản cả đề đọc thiếu
                    x['options'], x['sub_items'] = q.get('options') or [], q.get('sub_items') or []
                    added.append(str(x.get('number')))
                continue
            if (len(parts(q)) < 2 and len(_q_key(q)) < 40) or twin(q, typ):
                continue                # mẩu câu cụt ở mép trang; câu chép nhầm từ phần khác
            sec, prev = last or (None, None)
            if sec and (sec.get('type') or 'khac') == typ and not 0 < num(q) <= num(prev):
                qs = sec['questions']
                k = next(n for n, x in enumerate(qs) if x is prev) + 1
                while num(prev) and k < len(qs) and num(prev) < num(qs[k]) < num(q):
                    k += 1              # câu ở giữa mà trang này cũng đọc sót: đứng trước câu đang bù
                qs.insert(k, q)
            else:                       # khác dạng, hoặc đánh số lại từ đầu → phần mới
                new = {'type': typ, 'label': label, 'intro': '', 'questions': [q]}
                sections.insert(next((n for n, s in enumerate(sections) if s is sec), -1) + 1, new)
                sec = new
            last = (sec, q)
            seen.add(id(q))
            added.append(str(q.get('number')))
    for s in sections:                  # nguyên văn là câu của phần khác, mà chỉ bản cả đề có hoặc Đúng–Sai không có ý nào
        typ = s.get('type') or 'khac'
        s['questions'] = [x for x in (s.get('questions') or [])
                          if (id(x) in seen and (parts(x) or typ != 'dung_sai')) or not twin(x, typ, seen)]
    return added


def _skipped_numbers(sections: list) -> List[str]:
    """Số câu bị nhảy cóc (… 6, 8 → '7'), đi liền qua các phần; về lại số nhỏ = phần mới."""
    nums = [n for s in (sections or []) for q in (s.get('questions') or [])
            if q.get('kind') != 'vi_du' and (n := q_number(q.get('number'), 0))]
    return [str(x) for a, b in zip(nums, nums[1:]) if 1 < b - a <= 5 for x in range(a + 1, b)]


def import_with_vision_9router(filepath: str, niner_key: str,
                               niner_url: str = 'http://localhost:20128/v1',
                               model: str = None,
                               gemini_key: str = '', bao=None) -> Document:
    """Import PDF/DOCX bằng Gemini qua 9Router.
    bao(chữ): báo tiến độ cho màn hình chờ.
    model rỗng → theo config.VISION_MODELS (model chết tự chuyển model kế).
    Lượt 1: cả đề trong 1 lần gọi (giữ liền mạch câu vắt trang, nhanh nhất). Kết quả
    hỏng định dạng, hoặc lệch số câu so với lớp chữ của PDF → thử model kế 1 lần.
    Bị Google chặn 'recitation' (đề trùng nguyên văn nội dung phổ biến — chặn cả
    phản hồi dù chỉ 1 đoạn trùng) → lượt 2: từng trang song song; trang bị chặn →
    3 dải chồng lấn; dải bị chặn → đọc lớp chữ của PDF vùng đó; câu còn thiếu so với
    lớp chữ → chèn bản đọc thường. Ghi doc.import_warning để UI báo thầy kiểm tra.
    Fallback lỗi khác: Gemini API trực tiếp (nếu có key) → import_file."""
    from concurrent.futures import ThreadPoolExecutor
    from core import claude_read
    from core.model_chain import ModelDead, router_off, vision_models
    title = os.path.splitext(os.path.basename(filepath))[0]
    bao = bao or (lambda chu: None)
    bao('Đang mở file…')

    def khong_9r() -> bool:
        """Không nhập khóa 9Router, hoặc 9Router đang tắt / hết lượt / bị khóa → đi thẳng khóa trực tiếp."""
        return bool(gemini_key) and (not niner_key or router_off())

    # Bước 1: import thường để lấy ảnh (gắn lại sau). Dò bảng, hình mất 5–11 giây nên chạy SONG SONG
    # với lúc AI đọc; chỗ nào cần tới lớp chữ / hình thì gọi _thuong() để chờ nó xong (PyMuPDF không
    # chịu được nhiều luồng cùng dò bảng, nên trong lúc nó chạy không ai khác đụng tới file PDF)
    def _doc_thuong():
        try:
            return import_file(filepath)
        except Exception as e:  # noqa: BLE001
            print(f'[Nhập đề] bản đọc thường: {e!r}', flush=True)
            return None
    _nen: list = []

    def _thuong() -> Optional[Document]:
        if not _nen:
            _nen.append(ThreadPoolExecutor(max_workers=1).submit(_doc_thuong))
        return _nen[0].result()
    if not filepath.lower().endswith('.pdf'):
        _thuong()

    # Bước 2: render pages → PIL (giữ PDF tạm của DOCX tới cuối để đọc-bù lớp chữ)
    work_path = filepath
    tmp_pdf: Optional[str] = None
    if filepath.lower().endswith(('.docx', '.doc')):
        try:
            from docx2pdf import convert
            tmp_pdf = os.path.join(IMG_DIR, f'tmp_{uuid.uuid4().hex[:8]}.pdf')
            convert(filepath, tmp_pdf)
            if os.path.exists(tmp_pdf) and os.path.getsize(tmp_pdf) > 0:
                work_path = tmp_pdf
        except Exception:
            pass

    def _cleanup():
        if tmp_pdf and os.path.exists(tmp_pdf):
            try: os.remove(tmp_pdf)
            except Exception: pass

    # Trước 15/10/2026 chỉ dựng 16 trang đầu (mặc định của _render_pdf_pages) → đề
    # dài hơn mất phần cuối không báo, hình các trang đó dồn xuống câu cuối
    page_images = _render_pdf_pages(work_path, max_pages=MAX_IMPORT_PAGES)
    if not page_images:
        _cleanup()
        fallback_doc = _thuong()
        if fallback_doc:
            return fallback_doc
        raise RuntimeError('Không render được file thành ảnh.')
    pdf_is_text = work_path.lower().endswith('.pdf')
    notes: List[str] = []
    try:
        import fitz
        with fitz.open(work_path) as _d:
            n_total = len(_d)
    except Exception:
        n_total = len(page_images)
    if n_total > len(page_images):
        notes.append(f'File có {n_total} trang — chỉ đọc {len(page_images)} trang đầu. '
                     f'Hãy chia file (mỗi lần ≤ {MAX_IMPORT_PAGES} trang) rồi nhập tiếp phần sau.')

    def _call(imgs, prompt=None, mdl=None, luot=None, kem_claude=True):
        """mdl: đúng một model 9Router; None = 9Router rồi tới khóa trực tiếp; '' = khóa trực tiếp.
        kem_claude=False: lượt này đừng nhờ Claude nữa (Claude vừa đọc rồi, hoặc vừa hỏng)."""
        if mdl is None and model is None and khong_9r():
            mdl = ''                       # 9Router đang tắt / bị khóa: khỏi hỏi lại ở từng trang
        router = (lambda: _call_9router_vision_json(imgs, niner_key, niner_url, mdl or model, prompt=prompt))
        # mdl cụ thể = lượt thử của cả đề: hỏng thì vòng ngoài tự chuyển. Có khóa Claude thì 9Router im lặng
        # quá lâu Claude cũng đọc kèm
        kem = bool(mdl) and kem_claude and model is None and gemini_keys_claude(gemini_key)
        if not kem and (mdl or not gemini_key):
            raw = router()
        else:
            raw = _call_gemini_vision_json(imgs, gemini_key, prompt=prompt, truoc=None if mdl == '' else router,
                                           luot=luot, chi_truoc=bool(mdl))
        data = _extract_and_parse_json(raw)
        secs = (data or {}).get('sections') or []
        if not secs:
            raise VisionMalformed(_KHONG_CAU if data and data.get('sections') == [] else 'hỏng định dạng')
        return secs

    def _bai_tep() -> list:
        """Các bài "Bài n. …" trong lớp chữ của tệp (bản đọc thường), cùng dạng với _pdf_pages_sections."""
        d = _thuong() if pdf_is_text else None
        return [{'questions': [{'number': q.number, 'text': q.text, 'options': list(q.options), 'sub_items': list(q.sub_items), 'bai': True}
                               for s in d.sections for q in s.questions if getattr(q, '_bai', False)]}] if d else []

    # Số câu từng phần theo lớp chữ của PDF — để phát hiện AI đọc thừa/thiếu câu
    text_runs = _text_layer_question_runs(work_path) if pdf_is_text else None
    # Lời giải, đáp án in sẵn (core/giai_san): chỉ tệp có lời giải mới xin thêm trường "solution" và cắt ảnh theo câu
    bc = _quet_giai(work_path) if pdf_is_text else None
    if bc is not None and bc.cuoi:                 # phần lời giải cuối tệp đánh số lại từ đầu: không đếm vào số câu của đề
        text_runs = _question_runs([k['so'] for k in bc.khoi if not k['vd'] and re.match(r'\W*C[âa]u', k['de'])])
    dan_de = _giai.loi_dan(VISION_JSON_PROMPT) if bc is not None and bc.co else VISION_JSON_PROMPT
    scan_ids: set = set()               # trang scan: không có lớp chữ để đối chiếu, để bù câu
    try:
        import fitz
        from core.pdf_scan import boilerplate_lines, page_is_scan
        with fitz.open(work_path) as _d:
            boiler = boilerplate_lines(_d)
            scan_ids = {i for i in range(min(len(_d), len(page_images))) if page_is_scan(_d[i], boiler)}
    except Exception as e:
        print(f'[Nhập đề] không xét được trang scan: {e!r}', flush=True)
    # Đề DÀI (bộ nhiều đề): gửi cả đề 1 lần thì bản trả lời bị CẮT giữa chừng (đo
    # 15/10/2026: bộ 19 trang / 167 câu → AI chỉ đọc được 38 câu, cả 2 model, mất
    # 114 s) → đọc TỪNG TRANG song song ngay từ đầu
    long_doc = (len(page_images) > LONG_DOC_PAGES
                or (text_runs is not None and sum(text_runs) > LONG_DOC_QUESTIONS)
                or (bc is not None and bc.co and len(page_images) > LONG_DOC_GIAI))
    if long_doc:
        print(f'[9Router Vision] đề dài ({len(page_images)} trang, lớp chữ '
              f'{sum(text_runs) if text_runs else "?"} câu) → đọc từng trang', flush=True)

    # Trang TRẮNG (chỉ logo chìm / chân trang của tác giả) → không gửi AI (từng ra
    # cảnh báo "AI trả kết quả hỏng ở trang 23" cho một trang không có gì)
    blank_pages: set = set()
    if pdf_is_text:
        try:
            import fitz
            from core.figure_rules import is_blank_page
            with fitz.open(work_path) as _bd:
                blank_pages = {i for i in range(min(len(_bd), len(page_images))) if is_blank_page(_bd[i])}
        except Exception:
            blank_pages = set()
    if not _nen:                           # từ đây file PDF là của bản đọc thường cho tới khi _thuong() trả về
        _nen.append(ThreadPoolExecutor(max_workers=1).submit(_doc_thuong))

    def _page_cau_numbers(i) -> set:
        """Số các dòng 'Câu N.' thật trong lớp chữ của trang i."""
        _thuong()
        try:
            import fitz
            with fitz.open(work_path) as _d:
                return {int(m.group(1)) for m in _TEXT_Q_LINE_RE.finditer(nfc(_d[i].get_text()))}
        except Exception:
            return set()

    def _regex_page(i, y_px=None):
        if not pdf_is_text:
            return []
        _thuong()
        y_range = None
        if y_px is not None:
            try:
                import fitz
                with fitz.open(work_path) as _d:
                    ph = _d[i].rect.height
                scale = page_images[i].size[1] / ph
                y_range = (y_px[0] / scale, y_px[1] / scale)
            except Exception:
                y_range = None
        return _pdf_pages_sections(work_path, [i], y_range=y_range, bc=bc)

    def _anh_trang(i) -> tuple:
        """(các ảnh gửi AI để đọc trang i, lời dặn). Tệp có lời giải: cắt theo mốc câu để lời giải vắt trang nằm trọn
        trong lượt của câu đó; ([], '') = trang đã nằm hết trong lượt của trang trước."""
        imgs = _giai.luot_doc(bc, page_images, i) if bc is not None else None
        if imgs is None:
            return ([_page_with_next(page_images, i)], _STRIP_HINT + (
                _giai.loi_dan(VISION_JSON_PROMPT, tiep=True) if bc is not None and bc.co else VISION_JSON_PROMPT))
        return imgs, (_giai.DAN_MANH if len(imgs) > 1 else '') + dan_de

    # ── Lượt 1: cả đề ────────────────────────────────────────────
    section_lists: Optional[List[list]] = None
    doc_dedupe = ''
    mismatched: Optional[list] = None      # bản đọc được nhưng lệch số câu (giữ bản đầu)
    all_dead: Optional[Exception] = None   # lỗi khi CHƯA model nào trả lời được
    responded = False                      # đã có model trả lời (dù hỏng / bị chặn / lệch)
    # Thử tối đa 2 model: kết quả hỏng định dạng / lệch số câu / model chết → model kế.
    # Bị Google chặn (recitation) thì KHÔNG đổi model — chặn theo nội dung, model Gemini
    # nào cũng bị y hệt (đã đo 10/09/2026) → đi thẳng lượt 2.
    # '' = 9Router không gọi được → khóa trực tiếp của Thầy đọc cả đề, rồi vẫn qua đủ các bước
    # bên dưới. Trước 25/12/2026 đường này không đối chiếu gì: đọc thiếu 10/37 câu mà không báo,
    # bị Google chặn thì cả đề rơi về lớp chữ PDF
    # Đang nhớ Google chậm / Cài đặt chọn Claude đọc luôn → khóa trực tiếp trước, 9Router là đường cuối khi
    # khóa trực tiếp không gọi được (trước đó bỏ hẳn 9Router: đề scan mất sạch câu dù 9Router đang chạy tốt)
    thu_9r = [] if model is None and khong_9r() else vision_models(model)[:2]
    truc_tiep_truoc = model is None and gemini_keys_claude(gemini_key) and claude_read.gemini_slow()
    da_nho_claude = truc_tiep_truoc
    for mdl in ([] if long_doc else [''] + thu_9r if truc_tiep_truoc else thu_9r + ([''] if gemini_key else [])):
        if responded and (mdl == '') != truc_tiep_truoc:
            break
        luot = claude_read.Luot()
        bao(f'AI đang đọc cả đề ({len(page_images)} trang)…')
        try:
            secs = _call(page_images if bc is None else _giai.anh_de(bc, page_images), prompt=None if bc is None else dan_de,
                         mdl=mdl, luot=luot, kem_claude=not da_nho_claude)
            da_nho_claude = da_nho_claude or luot.nguon == 'claude'
        except ModelDead as e:
            if not responded:
                all_dead = e
            continue
        except VisionMalformed as e:
            responded, all_dead = True, None
            print(f'[9Router Vision] {mdl}: cả đề {e} → thử model kế / đọc từng trang', flush=True)
            continue
        except VisionBlocked as e:
            responded, all_dead = True, None
            print(f'[9Router Vision] cả đề bị chặn ({e}) → đọc từng trang', flush=True)
            break
        except Exception as e:
            if not responded:
                all_dead = e
            continue
        responded, all_dead = True, None
        if text_runs is None and len(page_images) > 1 and luot.nguon == 'claude':
            # Không có lớp chữ để đối chiếu số câu mà Claude vừa đọc cả đề một lượt → đọc thêm từng
            # trang rồi bù câu thiếu (Haiku: khoảng 0,007 USD cho đề 4 trang)
            def _one_page(i):
                try:
                    return _call([_page_with_next(page_images, i)], prompt=_STRIP_HINT + VISION_JSON_PROMPT, mdl='')
                except Exception as e:  # noqa: BLE001
                    print(f'[Nhập đề] đối chiếu trang {i + 1}: {e}', flush=True)
                    return []
            with ThreadPoolExecutor(max_workers=P2W_VISION_WORKERS) as ex:
                added = _add_from_pages(secs, list(ex.map(_one_page, range(len(page_images)))))
            if added:
                notes.append(f"AI đọc cả đề một lượt bị sót {len(added)} câu (Câu {', '.join(added)}), app đã đọc "
                             "lại từng trang để bù: THẦY KIỂM TRA LẠI các câu này.")
        _bai_trong_loi_dan(secs)
        _khop_bai(secs, _bai_tep())
        if _counts_match(_merge_vision_sections([secs]), text_runs):
            section_lists, mismatched = [secs], None
            break
        print(f'[9Router Vision] {mdl or "khóa trực tiếp"}: '
              f'{_section_counts(_merge_vision_sections([secs]))} câu, '
              f'lớp chữ có {text_runs} → thử model kế', flush=True)
        if mismatched is None:
            mismatched = secs
    if section_lists is None and mismatched is not None:
        got = sum(_section_counts(_merge_vision_sections([mismatched])))
        if text_runs and got < SHORT_READ_FRAC * sum(text_runs):
            # AI đọc THIẾU hẳn (bản trả lời bị cắt) → đọc từng trang thay vì giữ bản cụt
            print(f'[9Router Vision] AI chỉ đọc {got}/{sum(text_runs)} câu → đọc từng trang',
                  flush=True)
        else:
            # Không model nào khớp lớp chữ → giữ bản đầu (model ưu tiên), bù câu thiếu từ lớp chữ, không bù được thì báo thầy
            bu = []
            if text_runs and got < sum(text_runs):
                try:
                    _thuong()
                    bu = _bu_cau_ca_de(mismatched, _pdf_pages_sections(work_path, list(range(len(page_images))), bc=bc), text_runs)
                    _cat_phuong_an_lap(mismatched)
                except Exception as e:  # noqa: BLE001
                    print(f'[bù câu cả đề] {e!r}', flush=True)
            section_lists = [mismatched]
            notes.append(f"AI bỏ sót Câu {', '.join(bu)}, app đã bù bằng lớp chữ của PDF, công thức ở đó có thể thiếu: THẦY KIỂM TRA LẠI."
                         if bu else _count_warning(_merge_vision_sections([mismatched]), text_runs))
    if section_lists is None and all_dead is not None:
        # 9Router lẫn khóa trực tiếp đều không gọi được → bản đọc thường
        print(f'[9Router Vision fallback] {all_dead}', flush=True)
        _cleanup()
        fallback_doc = _thuong()
        if fallback_doc:
            fallback_doc.import_warning = (
                'Không gọi được AI (khóa hết lượt hoặc Google quá tải) nên đề này đọc bằng lớp chữ '
                'của PDF: công thức và hình dễ sai, THẦY KIỂM TRA LẠI.')
            return fallback_doc
        raise all_dead

    # ── Lượt 2: từng trang → dải → lớp chữ ───────────────────────
    if section_lists is None:
        n_trang, da_xong, khoa = len(page_images) - len(blank_pages), [0], threading.Lock()
        bao(f'AI đang đọc {n_trang} trang…')

        def _page(i):
            if i in blank_pages:
                return [], 'ok'
            try:
                return _page_in(i)
            finally:
                with khoa:
                    da_xong[0] += 1
                    bao(f'AI đã đọc xong {da_xong[0]}/{n_trang} trang…')

        def _page_in(i):
            img = page_images[i]
            reason = 'blocked'          # vì sao trang này không đọc được trong 1 lượt
            imgs, dan = _anh_trang(i)
            if not imgs:
                return [], 'ok'
            try:
                secs = _call(imgs, prompt=dan)
                if pdf_is_text:
                    try:
                        reg = _regex_page(i)
                        added = _fill_missing_examples(secs, reg) + _fill_missing_bai(secs, reg)
                        added += _fill_missing_cau(secs, reg, _page_cau_numbers(i))
                        _cat_phuong_an_lap(secs)
                        if added:
                            print(f'[9Router Vision] trang {i + 1}: AI bỏ sót '
                                  f'{", ".join(added)} → bù từ lớp chữ', flush=True)
                            return secs, 'ok:fill+' + ','.join(added)
                    except Exception as e:
                        print(f'[bù câu] trang {i + 1}: {e!r}', flush=True)
                return secs, 'ok'
            except VisionMalformed as e:
                if str(e) == _KHONG_CAU and i not in scan_ids and not any(
                        s.get('questions') for s in _regex_page(i)):
                    return [], 'ok'     # bìa, bảng đáp án, "HẾT": đừng tốn thêm 3 lượt đọc từng dải
                reason = 'malformed'
            except VisionBlocked:
                pass
            except Exception as e:
                print(f'[9Router Vision] trang {i + 1} lỗi: {e}', flush=True)
                return _regex_page(i), 'error'
            # tệp có lời giải: chia theo từng câu (câu + lời giải), không chia ba dải đều nhau
            theo_cau = bc is not None and bc.co and not bc.trang[i]['cot2'] and _giai.manh_cau(bc, page_images, i)
            strips = theo_cau or _page_strips(img, 3)

            def _strip(st):
                y0, y1, crop = st
                try:
                    if theo_cau:
                        return _call(crop, prompt=(_giai.DAN_MANH if len(crop) > 1 else '') + dan_de)
                    return _call([crop], prompt=_STRIP_HINT + VISION_JSON_PROMPT)
                except Exception as e:      # VisionBlocked hoặc lỗi khác → lớp chữ vùng đó
                    print(f'[9Router Vision] trang {i + 1} dải {y0}-{y1} bị chặn/lỗi: {e}', flush=True)
                    return None

            # 3 dải gọi CÙNG LÚC (trước đây lần lượt: trang bị chặn tốn ~3 lượt gọi nối đuôi)
            with ThreadPoolExecutor(max_workers=len(strips)) as ex_s:
                got: List[Optional[list]] = list(ex_s.map(_strip, strips))
            n_ok = sum(g is not None for g in got)
            if n_ok == 0:
                return _regex_page(i), reason
            for k, (y0, y1, _) in enumerate(strips):
                if got[k] is None:
                    # vùng lớp chữ KHÔNG lấy phần chồng lấn (dải kế đã có)
                    h = img.size[1]
                    yy0 = 0 if k == 0 else int(k * h / 3)
                    yy1 = h if k == len(strips) - 1 else int((k + 1) * h / 3)
                    got[k] = _regex_page(i, (y0, y1) if theo_cau else (yy0, yy1))
            page_secs = _merge_vision_sections(got, dedupe='' if theo_cau else 'any')
            added = _fill_missing_from_regex(page_secs, _regex_page(i))
            return page_secs, reason + (':strips+' + ','.join(added) if added else ':strips')

        with ThreadPoolExecutor(max_workers=DIRECT_WORKERS if gemini_keys_claude(gemini_key) and khong_9r()
                                else P2W_VISION_WORKERS) as ex:
            results = list(ex.map(_page, range(len(page_images))))
        section_lists = [secs for secs, _ in results]
        doc_dedupe = 'last'
        # Tách 2 nguyên nhân: Google chặn (đổi model vô ích) ≠ AI trả kết quả hỏng/lỗi gọi
        blocked = [i + 1 for i, (_, st) in enumerate(results) if st.startswith('blocked')]
        garbled = [i + 1 for i, (_, st) in enumerate(results) if st.startswith('malformed')]
        no_ai = [i + 1 for i, (_, st) in enumerate(results) if st == 'error']
        empty = [i + 1 for i, (secs, st) in enumerate(results) if st != 'ok' and not secs]
        if blocked:
            notes.append(
                f"AI Vision bị Google chặn ở trang {', '.join(map(str, blocked))} "
                "(bộ lọc 'trích dẫn nguyên văn' — nội dung đề trùng tài liệu phổ biến trên mạng). "
                "Đã đọc bù bằng lớp chữ của PDF: THẦY KIỂM TRA LẠI công thức/phương án các trang này.")
        if garbled:
            notes.append(
                f"AI trả kết quả hỏng ở trang {', '.join(map(str, garbled))} (lỗi của model, "
                "không phải do Google chặn). Đã đọc lại theo từng dải và bù bằng lớp chữ của PDF: "
                "THẦY KIỂM TRA LẠI các trang này.")
        if no_ai:
            notes.append(
                f"Không gọi được AI ở trang {', '.join(map(str, no_ai))} (khóa hết lượt hoặc Google "
                "quá tải) nên đọc bằng lớp chữ của PDF: THẦY KIỂM TRA LẠI các trang này.")
        filled = [(i + 1, st.split('+', 1)[1]) for i, (_, st) in enumerate(results)
                  if st.startswith('ok:fill+')]
        if filled:
            notes.append(
                "AI bỏ sót " + '; '.join(f"trang {pg}: {nums}" for pg, nums in filled)
                + " (số = Câu / Ví dụ). Đã bù bằng lớp chữ của PDF — có thể thiếu phương án, "
                "công thức hoặc dòng nằm ở trang sau: THẦY KIỂM TRA LẠI các câu này.")
        if empty:
            notes.append(f"Trang {', '.join(map(str, empty))} không có lớp chữ (bản scan) nên "
                         "bị trống — hãy nhập lại riêng trang đó dạng ảnh.")

    giai = None
    if bc is not None:
        # lời giải không kèm đề: đuôi vắt trang → nối về câu trước; lời giải dồn cuối tệp → ghép sau, khi đã có đủ câu
        le, day = _giai.gom_manh(section_lists), _giai.doc_cuoi(bc.hang_cuoi)
        thieu = []
        if bc.sau is not None and any(x['giai'] for d in day for x in d['muc']):
            bao('AI đang đọc phần lời giải cuối tệp…')
            dan_cuoi = _giai.loi_dan(VISION_JSON_PROMPT, cuoi=True)

            def _trang_cuoi(i):
                imgs = _giai.luot_doc(bc.sau, page_images, i)
                if imgs is None:
                    imgs = [page_images[i]]
                try:
                    return _call(imgs, prompt=(_giai.DAN_MANH if len(imgs) > 1 else '') + dan_cuoi) if imgs else []
                except Exception as e:  # noqa: BLE001
                    print(f'[lời giải cuối tệp] trang {i + 1}: {e}', flush=True)
                    return []
            with ThreadPoolExecutor(max_workers=P2W_VISION_WORKERS) as ex:
                doc_cuoi = list(ex.map(_trang_cuoi, range(bc.cuoi[0], len(page_images))))
            thieu = _giai.thay_giai(day, _giai.moc_giai(doc_cuoi))
        giai = {'bc': bc, 'day': day or _giai.day_tu_le(le), 'thieu': thieu}

    fallback_doc, chu_trang = _thuong(), None
    if doc_dedupe == 'last' and pdf_is_text:
        try:                                               # chữ của trang i và đầu trang i+1, đúng phần ảnh AI được xem
            import fitz
            with fitz.open(work_path) as _d:
                _chu = [nfc(p.get_text()) for p in _d]
            chu_trang = [None if i in scan_ids else '\n'.join(_chu[i:i + 2]) for i in range(len(section_lists))]
        except Exception as e:  # noqa: BLE001
            print(f'[tiêu đề trang] {e!r}', flush=True)
    _cleanup()
    bao('Đang ghép hình vào từng câu…')
    img_by_qnum, img_by_order, img_by_key = ({}, [], {}) if fallback_doc is None else _collect_fallback_images(fallback_doc)
    merged_sections = _merge_vision_sections(section_lists, dedupe=doc_dedupe, chu_trang=chu_trang)
    if doc_dedupe != 'last' and pdf_is_text and merged_sections:
        # Đọc cả đề 1 lượt: bài tập "Bài n.", ví dụ AI bỏ sót → bù từ lớp chữ (ví dụ: chỉ khi số không lặp)
        try:
            reg = _pdf_pages_sections(work_path, list(range(len(page_images))), bc=bc)
            if them := _fill_missing_bai(merged_sections, reg):
                notes.append(f"AI bỏ sót {', '.join(them)}, app đã bù bằng lớp chữ của PDF: THẦY KIỂM TRA LẠI.")
            nums = [str(q.get('number')) for sec in reg for q in (sec.get('questions') or [])
                    if q.get('kind') == 'vi_du']
            if nums and len(nums) == len(set(nums)):
                added = _fill_missing_examples(merged_sections, reg)
                if added:
                    print(f'[9Router Vision] AI bỏ sót ví dụ {", ".join(added)} → bù từ lớp chữ',
                          flush=True)
        except Exception as e:
            print(f'[bù ví dụ] {e!r}', flush=True)
    if doc_dedupe == 'last' and merged_sections and not _counts_match(merged_sections, text_runs):
        notes.append(_count_warning(merged_sections, text_runs))
    if scan_ids and (skipped := _skipped_numbers(merged_sections)):
        notes.append(f"Đề scan: số câu nhảy cóc, không thấy Câu {', '.join(skipped[:12])}: THẦY KIỂM TRA LẠI.")
    if not merged_sections:
        if gemini_key and not khong_9r():      # đang chạy bằng khóa trực tiếp thì vừa thử hết rồi
            try:
                return import_with_vision(filepath, gemini_key)
            except Exception:
                pass
        if fallback_doc:
            fallback_doc.import_warning = ' '.join(notes) or 'AI không đọc được câu nào, THẦY KIỂM TRA LẠI.'
            return fallback_doc
        raise RuntimeError('9Router Vision không trả nội dung hợp lệ.')

    try:
        if pdf_is_text and (sot := _fill_missing_theory(merged_sections, fallback_doc)):
            notes.append(f"AI bỏ sót phần lý thuyết: {'; '.join(sot[:6])}{'…' if len(sot) > 6 else ''}. "
                         'App đã bù bằng lớp chữ của PDF, công thức ở đó có thể thiếu.')
    except Exception as e:  # noqa: BLE001
        print(f'[bù lý thuyết] {e!r}', flush=True)
    try:
        img_by_pos = _align_fallback_images(merged_sections, fallback_doc)
    except Exception as e:
        print(f'[ghép hình G5] {e}', flush=True)
        img_by_pos = None
    try:
        doc = _json_to_document({'title': title, 'sections': merged_sections, 'co_giai': bc is not None},
                                title, img_by_qnum, img_by_order, img_by_key=img_by_key,
                                img_by_pos=img_by_pos)
    except Exception:
        if fallback_doc:
            return fallback_doc
        raise
    if giai is not None:
        doc._giai = giai
    _giu_hinh_ly_thuyet(doc, fallback_doc)
    if notes:
        doc.import_warning = ' '.join(notes)
    return doc


# ── Import ảnh trực tiếp → Gemini Vision → JSON ──────────────────

def import_image_file(filepath: str, gemini_key: str = '') -> 'Document':
    """Import file ảnh (JPG/PNG/...) bằng Gemini Vision → JSON → Document.
    Ảnh được gửi thẳng tới Vision API, không cần convert.
    """
    title = os.path.splitext(os.path.basename(filepath))[0]
    try:
        with PILImage.open(filepath) as _im:
            img = _im.convert('RGB')   # convert tạo bản copy — đóng file gốc ngay
        raw = _call_gemini_vision_json([img], gemini_key)
        data = _extract_and_parse_json(raw)
        if data:
            # Lưu ảnh gốc vào IMG_DIR để hiển thị trong editor
            with open(filepath, 'rb') as f:
                raw_bytes = f.read()
            ext = os.path.splitext(filepath)[1].lstrip('.')
            fname = sharpen_image(raw_bytes, f'{uuid.uuid4().hex[:8]}.png')
            # Gắn ảnh vào câu đầu tiên nếu chưa có
            doc = _json_to_document(data, title, {}, [])
            if doc.sections and doc.sections[0].questions:
                q0 = doc.sections[0].questions[0]
                if not q0.images:
                    q0.images.append(Image(filename=fname))
            return doc
    except Exception as e:
        print(f'[import_image_file] {e}', flush=True)
    return import_image_as_document(filepath)


def import_image_as_document(filepath: str) -> 'Document':
    """Fallback: tạo document chứa ảnh (không dùng AI)."""
    title = os.path.splitext(os.path.basename(filepath))[0]
    doc = Document()
    doc.title = title
    sec = Section(type='khac', label='Nội dung từ ảnh')
    try:
        with open(filepath, 'rb') as f:
            fname = sharpen_image(f.read(), f'{uuid.uuid4().hex[:8]}.png')
        q = Question(number=1, text='(Nhấn [Giải toàn đề] để AI nhận diện nội dung ảnh)')
        q.images.append(Image(filename=fname))
        sec.questions.append(q)
    except Exception:
        sec.intro = f'[Ảnh: {title}]'
    doc.sections.append(sec)
    return doc


# ── Pandoc pipeline: DOCX → Markdown → Gemini text → JSON ────────
#
# Pandoc chuyển .docx → .md với công thức OMML/MathType → LaTeX $...$
# Gemini text API (không phải Vision) phân tích markdown → JSON
# Lợi ích: không mất công thức, không dùng ảnh, rẻ hơn Vision ~10x

PANDOC_CANDIDATES = ['pandoc']
if sys.platform == 'win32':
    _user = os.environ.get('USERNAME', '')
    PANDOC_CANDIDATES += [
        fr'C:\Users\{_user}\AppData\Local\Pandoc\pandoc.exe',
        r'C:\Program Files\Pandoc\pandoc.exe',
        r'C:\Program Files (x86)\Pandoc\pandoc.exe',
    ]


def find_pandoc() -> Optional[str]:
    """Tìm pandoc. Return đường dẫn executable hoặc None."""
    for cmd in PANDOC_CANDIDATES:
        try:
            r = subprocess.run([cmd, '--version'], capture_output=True, timeout=5,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            if r.returncode == 0:
                return cmd
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
            pass
    return None


def pandoc_docx_to_markdown(docx_path: str, pandoc_cmd: str) -> Tuple[str, List[str], dict]:
    """Dùng Pandoc convert DOCX → Markdown. Trích xuất ảnh ra IMG_DIR (mọi ảnh, kể cả
    WMF/EMF, đều chuyển sang PNG qua PIL — trước đây copy nguyên .wmf → không hiện,
    không xuất được).
    Returns: (markdown_text, [saved_filenames_in_order], {tên gốc/stem → tên đã lưu})
    """
    work_dir = os.path.join(IMG_DIR, f'pandoc_{uuid.uuid4().hex[:8]}')
    os.makedirs(work_dir, exist_ok=True)
    md_path = os.path.join(work_dir, 'doc.md')

    try:
        r = subprocess.run([
            pandoc_cmd, docx_path,
            '-f', 'docx',
            '-t', 'markdown+tex_math_dollars',
            '--wrap=none',
            '--extract-media', work_dir,
            '-o', md_path,
        ], capture_output=True, timeout=120, text=True, encoding='utf-8',
           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))

        if r.returncode != 0:
            raise RuntimeError(f'Pandoc lỗi: {r.stderr[:400]}')

        with open(md_path, encoding='utf-8') as f:
            md_content = f.read()
    finally:
        if os.path.exists(md_path):
            try: os.remove(md_path)
            except Exception: pass

    # Ảnh extract → PNG trong IMG_DIR (giữ map tên gốc để khớp ![](media/imageN.ext) trong md)
    img_names: List[str] = []
    name_map: dict = {}
    media_sub = os.path.join(work_dir, 'media')
    if os.path.isdir(media_sub):
        for fname in sorted(os.listdir(media_sub)):
            src = os.path.join(media_sub, fname)
            if not os.path.isfile(src):
                continue
            stem = os.path.splitext(fname)[0]
            with open(src, 'rb') as fh:
                saved = save_image_bytes(fh.read(), f'{uuid.uuid4().hex[:8]}_{stem}')
            if saved:
                img_names.append(saved)
                name_map[fname] = saved
                name_map[stem] = saved

    try: _shutil.rmtree(work_dir)
    except Exception: pass

    return md_content, img_names, name_map


_KATEX_INJECT = """
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.10/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.10/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.10/dist/contrib/auto-render.min.js"
  onload="renderMathInElement(document.body,{delimiters:[
    {left:'$$',right:'$$',display:true},
    {left:'$',right:'$',display:false},
    {left:'\\\\(',right:'\\\\)',display:false},
    {left:'\\\\[',right:'\\\\]',display:true}
  ]})"></script>
<style>
  body{font-family:'Times New Roman',serif;font-size:14pt;line-height:1.6;
       max-width:860px;margin:0 auto;padding:16px 24px;color:#111;}
  h1,h2,h3{color:#0f3d8e;} table{border-collapse:collapse;width:100%;}
  td,th{border:1px solid #ccc;padding:4px 8px;}
  img{max-width:100%;height:auto;}
</style>
"""


def pandoc_docx_to_html(docx_path: str, pandoc_cmd: str, out_dir: str) -> Optional[str]:
    """Convert DOCX → HTML để hiển thị panel trái. Inject KaTeX CDN để render công thức."""
    out_name = f'{uuid.uuid4().hex}.html'
    out_path = os.path.join(out_dir, out_name)

    # Thử 3 bộ tham số theo thứ tự ưu tiên giảm dần
    arg_sets = [
        [pandoc_cmd, docx_path, '-f', 'docx', '-t', 'html5',
         '--standalone', '--embed-resources', '-o', out_path],
        [pandoc_cmd, docx_path, '-f', 'docx', '-t', 'html5',
         '--standalone', '--self-contained', '-o', out_path],
        [pandoc_cmd, docx_path, '-f', 'docx', '-t', 'html5',
         '--standalone', '-o', out_path],
    ]

    for args in arg_sets:
        try:
            r = subprocess.run(args, capture_output=True, timeout=120,
                               text=True, encoding='utf-8',
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            if r.returncode == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 0:
                _inject_katex(out_path)
                return out_name
        except Exception:
            pass

    return None


def _inject_katex(html_path: str):
    """Chèn KaTeX CDN + charset UTF-8 vào <head> của file HTML nếu chưa có."""
    try:
        with open(html_path, encoding='utf-8') as f:
            html = f.read()
        # Thêm charset nếu thiếu
        if '<meta charset' not in html.lower():
            html = html.replace('<head>', '<head>\n<meta charset="utf-8">', 1)
        # Thêm lang vi nếu thiếu
        if 'lang=' not in html[:200].lower():
            html = html.replace('<html', '<html lang="vi"', 1)
        if 'katex' in html.lower():
            return  # Đã có KaTeX
        html = html.replace('</head>', _KATEX_INJECT + '</head>', 1)
        if '</head>' not in html:
            html = '<head><meta charset="utf-8">' + _KATEX_INJECT + '</head>' + html
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)
    except Exception:
        pass


MARKDOWN_JSON_PROMPT = (
    "Bạn phân tích nội dung đề thi Vật lý THPT từ Markdown đã convert bằng Pandoc.\n"
    "Công thức LaTeX ĐÃ có dạng $...$ đúng chuẩn, KHÔNG cần thay đổi gì.\n\n"
    "Trả về JSON hợp lệ DUY NHẤT, KHÔNG có text hay ```json``` bên ngoài.\n\n"
    'Schema:\n'
    '{"sections":[{"type":"<loại>","label":"<tiêu đề phần>","intro":"<lý thuyết nếu có>","questions":['
    '{"number":<int>,"text":"<nội dung câu, GIỮ NGUYÊN LaTeX $...$>","options":["A. ...","B. ...","C. ...","D. ..."],'
    '"sub_items":["a) ...","b) ...","c) ...","d) ..."]}]}]}\n\n'
    "type: trac_nghiem_lua_chon | dung_sai | tra_loi_ngan | tu_luan | ly_thuyet | khac\n"
    "options: chỉ điền khi có A/B/C/D. sub_items: chỉ điền khi có a/b/c/d\n"
    'Phương án A/B/C/D PHẢI nằm trong "options", TUYỆT ĐỐI không để trong "text".\n'
    "Bảng Markdown mà mọi ô bắt đầu bằng A./B./C./D. là BẢNG PHƯƠNG ÁN → tách từng ô\n"
    'thành 1 phần tử "options" (không phải bảng số liệu).\n\n'
    "BẢNG SỐ LIỆU: câu hỏi có bảng Markdown (các dòng | ... |) → GIỮ NGUYÊN bảng\n"
    'trong "text" của câu, mỗi hàng bảng 1 dòng (dùng \\n) — KHÔNG bỏ bảng, KHÔNG\n'
    "gộp bảng thành 1 dòng chữ. Bảng có cột Đ/S (Đúng/Sai) là câu đúng-sai → đưa\n"
    "từng nhận định vào sub_items thay vì giữ bảng.\n\n"
    "QUY TẮC QUAN TRỌNG cho JSON:\n"
    "- LaTeX trong text: backslash PHẢI viết DOUBLE trong JSON string\n"
    "- Ví dụ: $\\\\frac{F}{m}$ (hai backslash trong JSON → một backslash trong giá trị)\n"
    "- Ví dụ: $\\\\sqrt{2aS}$  $\\\\omega$  $\\\\Delta$  $\\\\vec{v}$\n"
    "- ĐÚNG: \"text\": \"Gia toc $a = \\\\frac{F}{m}$, $v^2 = v_0^2 + 2aS$\"\n"
    "- SAI:  \"text\": \"Gia toc $a = \\frac{F}{m}$\"  ← một backslash → JSON lỗi\n\n"
    "HÌNH: ký hiệu {{IMG_n}} là một hình trong đề — GIỮ NGUYÊN {{IMG_n}} đúng vị trí:\n"
    "  hình nằm trong phương án → để trong phương án đó (\"A. {{IMG_3}}\"), hình của đề → để\n"
    "  trong \"text\". TUYỆT ĐỐI KHÔNG bỏ, KHÔNG gộp, KHÔNG đổi số n.\n"
    "Bỏ qua: header trường, tên đề, mã đề, ngày tháng\n\n"
    + _EXAMPLE_RULE + _SHARED_STEM_RULE +
    "Nội dung Markdown:\n"
)


def _call_gemini_text_json(md_content: str, gemini_key: str) -> str:
    """Gọi Gemini TEXT API (không phải Vision) để parse markdown → JSON.
    Nhanh hơn, rẻ hơn, không bị giới hạn ảnh.
    """
    # Giới hạn độ dài markdown (Gemini flash hỗ trợ 1M tokens nhưng để an toàn)
    max_chars = 80000
    if len(md_content) > max_chars:
        md_content = md_content[:max_chars] + '\n\n[... nội dung còn lại bị cắt bớt ...]'

    return _gemini_json(MARKDOWN_JSON_PROMPT + md_content + '\n\nTrả về JSON:', gemini_key, 200)


# Hình neo ngay đầu dòng "Câu n." là hình của chính câu n → thẻ hình đứng trước nhãn vẫn nhận ra câu
_SRC_Q_RE = re.compile(r'(?m)^[ \t>]*(?:(?:\**[ \t]*\{\{IMG_\d+\}\}[ \t>]*)*\**[ \t]*(C[âa]u|B[àa]i|V[íi][ \t]*d[ụu])[ \t]+(\d+)'
                       r'|\**[ \t]*(\d{1,3})[.)](?=[ \t]))')
_SRC_ANSWERS_RE = re.compile(r'(?im)^\W*(?:hướng dẫn (?:giải|chấm|chi tiết)|lời giải|giải chi tiết|(?:bảng )?đáp án)'
                             r'\b.{0,40}$')


def _src_key(s) -> str:
    """Chữ để dò một câu trong file gốc: chỉ còn chữ cái và chữ số, bỏ lệnh LaTeX, thẻ hình."""
    s = re.sub(r'\{\{IMG_\d+\}\}|\\[A-Za-z]+', ' ', nfc(str(s or '')))
    return re.sub(r'[\W_]+', '', s).lower()


def _src_khuc(src: str, marks: list) -> Tuple[list, list]:
    """(mốc cắt, chữ dò của từng khúc): khúc 0 = phần trước câu đầu, khúc k = từ câu thứ k tới câu kế."""
    cuts = [0] + [m.start() for m in marks] + [len(src)]
    return cuts, [_src_key(src[a:b]) for a, b in zip(cuts, cuts[1:])]


def _src_manh(s, step=12, size=24) -> List[str]:
    k = _src_key(s)[:400]
    return [k[i:i + size] for i in range(0, max(1, len(k) - size + 1), step)] if len(k) >= 10 else []


def _khuc_cua(whole: str, blocks: list, prev: int) -> Optional[int]:
    """Câu AI đọc ra nằm ở khúc nào của file gốc; None = không dò được."""
    ps = _src_manh(whole)
    hit = [sum(p in b for p in ps) for b in blocks]
    best = max(hit, default=0)
    if not best:
        return None
    same = [k for k, n in enumerate(hit) if n == best]
    return next((k for k in same if k >= prev), same[0])        # hai câu giống hệt nhau: lấy câu kế


def _cho_hinh_roi(sections: list, src: str, ph_map: dict) -> dict:
    """Hình mà AI làm RƠI thẻ {{IMG_n}} → chỗ của nó, tìm theo đoạn chữ đứng sát hình trong file gốc:
    {(phần, câu): [tên tệp], (phần, câu, 'chung'): dữ liệu chung, ('sec', phần): lời dẫn / lý thuyết, 'bo': logo đầu đề}.
    KHÔNG đếm thứ tự câu: AI thêm hay bớt một mục, hoặc đề có "Ví dụ n", là hình nhảy sang câu khác (02/01/2027: tệp ma sát có 8
    trên 10 hình hiện ở hai câu)."""
    sections = sections or []
    nha, con = [], set()                # [(chỗ, chữ dò, khúc, số câu)] · thẻ còn trong bản AI trả
    marks = list(_SRC_Q_RE.finditer(src))
    cuts, blocks = _src_khuc(src, marks)
    prev = 0
    for si, sec in enumerate(sections):
        o = [(('sec', si), f"{sec.get('label') or ''} {sec.get('intro') or ''}")]
        for qi, q in enumerate(sec.get('questions') or []):
            chu = ' '.join([str(q.get('text') or '')] + [str(x) for x in (q.get('options') or []) + (q.get('sub_items') or [])])
            o += [((si, qi, 'chung'), str(q.get('shared_context') or '')), ((si, qi), chu)]
        for cho, chu in o:
            con |= {int(n) for n in _IMG_PH_RE.findall(chu)}
            k = _khuc_cua(chu, blocks, prev)
            prev = prev if k is None else k         # câu quá ngắn để dò: coi như đi liền câu trước nó
            so = q_number(sec['questions'][cho[1]].get('number'), None) if len(cho) == 2 and cho[0] != 'sec' else None
            if k is not None or so is not None:
                nha.append((cho, _src_key(chu), prev, so))
    so_goc = [None] + [int(m.group(2) or m.group(3)) for m in marks]

    def _gan(x):        # nhiều câu cùng có đoạn chữ ấy: gần khúc của hình, rồi đúng số câu in trong tệp
        xa = abs(x[2] - b)
        return xa > 3, x[3] != so_goc[b], xa
    ra: dict = {}
    for m in _IMG_PH_RE.finditer(src):
        n = int(m.group(1))
        if n in con or n not in ph_map:
            continue
        b = max(k for k, c in enumerate(cuts[:-1]) if c <= m.start())
        dau = marks[b - 1].end() if b else 0
        truoc, ke = _src_key(src[dau:m.start()]), _src_key(src[max(m.end(), dau):cuts[b + 1]])
        cho = None
        for d in (60, 40, 25, 15):
            for manh, du in ((truoc[-d:], len(truoc) >= d), (ke[:d], len(ke) >= d)):
                co = [x for x in nha if du and manh in x[1]]
                if co:
                    cho = min(co, key=_gan)[0]
                    break
            if cho:
                break
        if cho is None:                             # AI viết lại hay bỏ hẳn câu ấy: câu của khúc này, không có thì câu liền trước
            cau = [x for x in nha if x[0][0] != 'sec' and x[2] <= b and b]
            cho = (min([x for x in cau if x[3] == so_goc[b] and b - x[2] <= 3], key=_gan, default=None)
                   or max(cau, key=lambda x: x[2], default=(None,)))[0]
        if cho is None:
            cho = 'bo' if marks and _looks_like_logo_file(ph_map[n]) else ('sec', 0)
        ra.setdefault(cho, []).append(ph_map[n])
    return ra


def _order_like_source(sections: list, src: str) -> Tuple[list, List[str]]:
    """File Word: xếp các câu AI đọc ra về ĐÚNG THỨ TỰ của file gốc, kèm danh sách câu AI bỏ sót.
    Thầy yêu cầu 14/11/2026: giữ nguyên thứ tự câu. AI hay gom câu theo dạng (25/12/2026, Haiku:
    Câu 15–22 ở cuối file bị kéo lên ngay sau Câu 14 ở đầu file). Mỗi câu AI đọc ra được dò theo
    nội dung xem nằm ở khúc "Câu n" nào của file; không dò được thì coi như đi liền câu trước nó."""
    marks = list(_SRC_Q_RE.finditer(src))
    if not marks or not sections:
        return sections, []
    cuts, blocks = _src_khuc(src, marks)

    items, prev = [], 0
    for si, sec in enumerate(sections):
        for q in (sec.get('questions') or [None]):
            whole = (' '.join([str(q.get('text') or '')] + [str(x) for x in (q.get('options') or [])
                                                            + (q.get('sub_items') or [])])
                     if q else str(sec.get('intro') or ''))
            k = _khuc_cua(whole, blocks, prev)
            prev = prev if k is None else k
            items.append((prev, si, q))

    # ── câu có trong file mà không thấy ở bản AI đọc ─────────────
    read = _src_key(' '.join(str(x) for sec in sections for x in [sec.get('intro'), sec.get('label')] + [
        y for q in (sec.get('questions') or []) for y in [q.get('text'), q.get('shared_context')]
        + (q.get('options') or []) + (q.get('sub_items') or [])]))
    used, lost = {k for k, _, q in items if q}, []
    for k, m in enumerate(marks, 1):
        ps = _src_manh(src[m.end():cuts[k + 1]])
        # nhiều câu cùng mở đầu "Một vật dao động điều hòa…" → xét phần lớn nội dung, không xét một mẩu
        if k not in used and len(ps) >= 2 and sum(p in read for p in ps) < 0.6 * len(ps):
            lost.append(k)
    num = [int(m.group(2) or m.group(3)) for m in marks]
    for h in _SRC_ANSWERS_RE.finditer(src):         # phần lời giải cuối file (đánh số lại từ đầu): AI bỏ là đúng
        after = [k for k, m in enumerate(marks, 1) if m.start() > h.start()]
        if after and (after[0] == 1 or num[after[0] - 1] <= num[after[0] - 2]) and (
                sum(k in lost for k in after) * 2 > len(after)):
            lost = [k for k in lost if k < after[0]]
            break
    missing = [f"{marks[k - 1].group(1) or 'Câu'} {num[k - 1]}" for k in lost]

    order = [k for k, _, _ in items]
    if order == sorted(order):
        return sections, missing
    out, seen, whole_src = [], set(), ''.join(blocks)
    for _, si, q in sorted(items, key=lambda x: x[0]):
        sec = sections[si]
        if _src_key(sec.get('label')) not in whole_src:
            sec = {**sec, 'label': ''}             # tên phần AI tự đặt, nay phần đã dời chỗ → bỏ
        if q is None:
            out.append({**sec, 'questions': []})
            continue
        again = si in seen
        if out and out[-1]['questions'] and (out[-1]['_si'] == si or (
                again and out[-1].get('type') == sec.get('type'))):
            out[-1]['questions'].append(q)
            out[-1]['_si'] = si
            continue
        out.append({**sec, 'questions': [q], '_si': si, **({'label': '', 'intro': ''} if again else {})})
        seen.add(si)
    for sec in out:
        sec.pop('_si', None)
    print('[Nhập đề Word] AI đổi thứ tự câu → xếp lại theo file gốc', flush=True)
    return out, missing


def import_docx_pandoc(filepath: str, gemini_key: str = '') -> Tuple[Document, Optional[str]]:
    """Import DOCX dùng Pandoc pipeline:
    1. Pandoc: .docx → markdown (LaTeX giữ nguyên) + HTML (để hiển thị)
    2. Gemini text API: markdown → JSON → Document
    Returns: (Document, html_filename_for_display)
    """
    pandoc_cmd = find_pandoc()
    if not pandoc_cmd:
        raise RuntimeError('Pandoc chưa được cài đặt. Vào Cài đặt để xem hướng dẫn.')

    title = os.path.splitext(os.path.basename(filepath))[0]
    orig_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(filepath))),
                            'data', 'uploads', 'originals')
    os.makedirs(orig_dir, exist_ok=True)

    # Bước 1: Pandoc → markdown + images
    md_content, img_names, name_map = pandoc_docx_to_markdown(filepath, pandoc_cmd)

    if not md_content.strip():
        raise ValueError('Pandoc không trích xuất được nội dung từ file.')

    md_goc = md_content = _qkind.bo_sao_md(md_content)          # "**Câu 31\\*.**" → "**Câu 31.**"
    # Span thuộc tính của Pandoc "**[A.]{.underline}**" → "**A.**" (regex phương án mới nhận được)
    md_content = re.sub(r'\[([^\[\]\n]*)\]\{[^{}\n]*\}', r'\1', md_content)

    # Lời giải, đáp án in sẵn: cắt ra khỏi phần đề TRƯỚC khi AI đọc (core/giai_san L3) — AI không thấy nên không thể để lẫn vào đề
    try:
        md_de, khoi, hang_cuoi = _giai.tach_md(md_goc)
    except Exception as e:  # noqa: BLE001
        print(f'[lời giải có sẵn] {e!r}', flush=True)
        md_de, khoi, hang_cuoi = md_goc, [], []
    if khoi or hang_cuoi:
        md_content = re.sub(r'\[([^\[\]\n]*)\]\{[^{}\n]*\}', r'\1', md_de)

    def _gan_giai(doc):
        if khoi or hang_cuoi:
            try:
                sot = _giai.gan_word(doc, khoi, name_map)
                doc._giai = {**doc._giai, 'day': _giai.doc_cuoi(hang_cuoi), 'sot': sot}
            except Exception as e:  # noqa: BLE001
                print(f'[lời giải có sẵn] {e!r}', flush=True)
        return doc

    # Hình → {{IMG_n}} giữ đúng vị trí (trong phương án → hình của phương án đó)
    md_content, ph_map = _inject_img_placeholders(md_content, name_map)

    # Bước 2: Pandoc → HTML để hiển thị panel trái
    html_name = pandoc_docx_to_html(filepath, pandoc_cmd, orig_dir)

    # Bước 3: Gemini text → JSON → Document
    vi_sao = ''
    if gemini_key:
        vi_sao = 'AI trả kết quả hỏng'
        try:
            raw_json = _call_gemini_text_json(md_content, gemini_key)
            data = _extract_and_parse_json(raw_json)
            if data:
                data['sections'], thieu = _order_like_source(data.get('sections') or [], md_content)
                doc = _json_to_document(data, title, {}, [], ph_map=ph_map,
                                        hinh_roi=_cho_hinh_roi(data['sections'], md_content, ph_map))
                if thieu:
                    doc.import_warning = (f"AI bỏ sót {len(thieu)} câu của file Word ({', '.join(thieu[:12])}"
                                          f"{'…' if len(thieu) > 12 else ''}): THẦY KIỂM TRA LẠI và bổ sung.")
                return _gan_giai(doc), html_name
        except Exception as e:
            print(f'[Gemini text fallback] {e}', flush=True)
            vi_sao = ('Đề dài, AI trả lời bị cắt giữa chừng' if isinstance(e, VisionMalformed) else
                      'Không gọi được AI (khóa hết lượt hoặc Google quá tải)')

    # Fallback: parse markdown trực tiếp bằng regex
    doc = _gan_giai(_parse_markdown_as_document(md_content, title, ph_map))
    if vi_sao:
        doc.import_warning = f'{vi_sao} nên app tự tách câu từ file Word: THẦY KIỂM TRA LẠI số câu và phương án.'
    return doc, html_name


def _md_table_cells(block: List[str]) -> List[str]:
    """Ô của bảng Markdown (bỏ dòng kẻ |---|), theo thứ tự đọc."""
    cells = []
    for row in block:
        r = row.strip().strip('|')
        if re.fullmatch(r'[\s:|\-]+', r):
            continue
        cells.extend(c.strip() for c in r.split('|'))
    return cells


def _md_tables_to_lines(lines: List[str]) -> List[str]:
    """Bảng Markdown mà MỌI ô không rỗng là phương án A./B./C./D. (lưới 2×2 trong
    Word) → mỗi phương án 1 dòng; bảng khác giữ nguyên các dòng '|…|'."""
    out, i = [], 0
    while i < len(lines):
        if lines[i].strip().startswith('|'):
            j = i
            while j < len(lines) and lines[j].strip().startswith('|'):
                j += 1
            block = lines[i:j]
            cells = [c for c in _md_table_cells(block) if c]
            if 2 <= len(cells) <= 4 and all(OPTION_PATTERN.match(c) for c in cells):
                letters = [OPTION_PATTERN.match(c).group(1).upper() for c in cells]
                if _ascending(sorted(letters)) and len(set(letters)) == len(letters):
                    out.extend(c for _, c in sorted(zip(letters, cells)))
                    i = j
                    continue
            out.extend(block)
            i = j
        else:
            out.append(lines[i])
            i += 1
    return out


def _parse_markdown_as_document(md: str, title: str, ph_map: dict = None) -> Document:
    """Parse pandoc markdown → Document model (không cần Gemini).
    Dùng khi Gemini không khả dụng.
    """
    doc = Document()
    doc.title = title

    # Xoá header trường/đề
    lines = md.splitlines()

    current_sec: Optional[Section] = None
    current_q: Optional[Question] = None
    dau: List[str] = []

    SECTION_HEADER_RE = re.compile(
        r'(?:PH[ÀẦầà]N|ph[àầ]n|Phan|phan|PHAN)\s*[IVXivx1-9]+|'
        r'TR[ÁẮắá]C\s*NGHI[EỆệe]M|tr[áắ]c\s*nghi[eệ]m|TRAC\s*NGHIEM|trac\s*nghiem|'
        r'[ĐD][ÚU]NG.*SAI|[đd][úu]ng.*sai|DUNG.*SAI|dung.*sai|'
        r'T[ỰU]\s*LU[ẬA]N|t[ựu]\s*lu[aậ]n|TU\s*LUAN|tu\s*luan|'
        r'TR[ẢA]\s*L[ỜO]I\s*NG[ẮA]N|tra\s*loi\s*ngan',
        re.IGNORECASE | re.UNICODE
    )
    QUESTION_RE = re.compile(
        r'^(?:\*{1,2})?(?:C[ÂÂâ]u|Cau|cau)\s*(\d+)[\s.):]*\*{0,2}\s*(.*)',
        re.IGNORECASE | re.UNICODE
    )
    # Đề đánh số bằng danh sách Word ("1.  Hãy tìm…" — Pandoc xuất "N." + 2 khoảng
    # trắng), không có chữ "Câu" → trước đây 0 câu, mọi hình thành thừa
    NUM_Q_RE = re.compile(r'^(\d{1,3})\.[ \t]+(\S.*)')
    # Bullet '- '/'* ' phía trước (chữ * của **A.** không phải bullet vì không có space)
    OPTION_RE = re.compile(
        r'^(?:\s*[-*+]\s+)?' + _OPT_MARK + r'\s*(.*)',
        re.UNICODE
    )
    SUBITEM_RE = re.compile(
        r'^(?:\s*[-*]\s*)?([a-d])\s*\\?[.)]\s*(.*)',  # \\? handles Pandoc-escaped \)
        re.UNICODE
    )

    def flush_question():
        nonlocal current_q
        if current_q and current_sec:
            rescue_options_from_text(current_q)
            if ph_map:
                _resolve_img_placeholders(current_q, ph_map)
            current_q.ensure_option_images()
            current_sec.questions.append(current_q)
        current_q = None

    def flush_section():
        nonlocal current_sec
        if current_sec and ph_map:
            _hinh_loi_dan(current_sec, ph_map)
        if current_sec and (current_sec.questions or current_sec.intro or current_sec.images):
            doc.sections.append(current_sec)
        current_sec = None

    lines = _md_tables_to_lines(lines)

    for i_dong, raw_line in enumerate(lines):
        # Pandoc bọc phương án thụt lề trong blockquote "> **A.** …" → bỏ dấu >;
        # gỡ escape markdown của Pandoc: \[HTT\] → [HTT], a\) → a), 10\. → 10.
        line = re.sub(r'^(?:\s*>)+\s?', '', raw_line).strip()
        line = re.sub(r'\\([\[\]()*_#>~.])', r'\1', line)
        # hình neo đầu dòng "Câu n." → đưa ra sau để nhận được câu
        line = re.sub(r'^((?:\{\{IMG_\d+\}\}\s*)+)(\**\s*(?:C[âa]u|Bài)\s*\d.*)$', r'\2 \1', line, flags=re.I).strip()
        # Bỏ qua dòng ảnh (![...](...)  )
        if re.match(r'!\[.*?\]\(.*?\)', line):
            continue
        # Bỏ qua dòng trống hoàn toàn
        if not line:
            continue
        # Bỏ đầu/cuối dấu ** markdown
        clean = _qkind.bo_sao(re.sub(r'^\*{1,2}|\*{1,2}$', '', line).strip())
        # Bỏ dấu # header
        clean_no_hash = re.sub(r'^#+\s*', '', clean).strip()

        # Section header? (ngắn, KHÔNG phải dòng câu hỏi — đề Đúng-Sai dài chứa
        # "…đúng hay sai" từng bị coi là tiêu đề phần → câu + hình rơi vào intro)
        if SECTION_HEADER_RE.search(clean_no_hash) and len(clean_no_hash) < 120 \
                and not QUESTION_RE.match(clean) and not NUM_Q_RE.match(line):
            flush_question()
            flush_section()
            stype = detect_section_type(clean_no_hash) or 'khac'
            current_sec = Section(type=stype, label=clean_no_hash)
            continue

        # Câu hỏi? ("Câu N" hoặc danh sách đánh số "N.  …")
        m = QUESTION_RE.match(clean) or NUM_Q_RE.match(line)
        bai = None if m or not re.match(r'\W*b[àa]i\b', clean, re.I) else _qkind.la_bai_tap(
            re.sub(r'^(\s*Bài(?:\s*(?:tập|toán))?\s*\d{1,3}\s*(?:\([^()\n]{1,40}\))?\s*[.:)]?)\s*\*{1,2}', r'\1', clean, flags=re.I),
            sau=[re.sub(r'^\W*(?=\w)', '', re.sub(r'\\([\[\]()*_#>~.])', r'\1', x)) for x in lines[i_dong + 1:i_dong + 14]],
            truoc=current_q.number if getattr(current_q, '_bai', False) else None)
        if m or bai:
            flush_question()
            if current_sec is None:
                current_sec = Section(type='khac', label='Nội dung')
            qnum = bai[0] if bai else int(m.group(1))
            qtext = bai[1] if bai else m.group(2).strip()
            current_q = Question(number=qnum, text=qtext)
            current_q._bai = bool(bai)
            continue

        # Đáp án A/B/C/D? (một dòng có thể chứa 2–4 phương án)
        m = OPTION_RE.match(line)
        if m and current_q is not None:
            body = line[m.start(1) - (1 if line[m.start(1) - 1:m.start(1)] == '(' else 0):]
            parts = split_multi_options(body)
            if len(parts) >= 2:
                current_q.options.extend(parts)
            else:
                letter = m.group(1).upper()
                opt_text = m.group(2).strip()
                current_q.options.append(f'{letter}. {opt_text}')
            continue

        # Sub-item a/b/c/d?
        m = SUBITEM_RE.match(line)
        if m and current_q is not None and not current_q.options:
            letter = m.group(1).lower()
            sub_text = m.group(2).strip()
            current_q.sub_items.append(f'{letter}) {sub_text}')
            continue

        # Tiếp nối nội dung câu hỏi (hàng bảng Markdown nối bằng \n để giữ bảng)
        if current_q is not None:
            sep = '\n' if clean.startswith('|') or current_q.text.endswith('|') else ' '
            if current_q.text:
                current_q.text += sep + clean
            else:
                current_q.text = clean
            continue

        # Intro section
        if current_sec is not None and clean:
            current_sec.intro = (current_sec.intro + ' ' + clean).strip() if current_sec.intro else clean
        elif ph_map:                            # hình đứng trước phần đầu tiên: logo thì bỏ, còn lại giữ
            dau += [ph_map[int(n)] for n in _IMG_PH_RE.findall(line) if int(n) in ph_map]

    flush_question()
    flush_section()
    dau = [fn for fn in dau if not _looks_like_logo_file(fn)]
    if dau and doc.sections:
        doc.sections[0].images = [Image(filename=fn) for fn in dau] + list(doc.sections[0].images or [])

    if not doc.sections:
        sec = Section(type='khac', label='Nội dung')
        sec.intro = md[:2000]
        if ph_map:
            _hinh_loi_dan(sec, ph_map)
        doc.sections.append(sec)

    _infer_doc_type(doc)
    return doc


# ── Entry point ───────────────────────────────────────────────────

def import_file(filepath: str) -> Document:
    ext = os.path.splitext(filepath)[1].lower()
    if ext == '.pdf':
        return import_pdf(filepath)
    elif ext in ('.docx', '.doc'):
        return import_docx(filepath)
    else:
        raise ValueError(f'Định dạng không hỗ trợ: {ext}')
