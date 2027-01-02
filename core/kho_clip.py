# -*- coding: utf-8 -*-
"""Kho clip giải bài: nối câu trong app soạn đề với clip do VideoStudio dựng (Giai đoạn 4, bước 2).

Kho nằm ở D:\\VideoStudio\\clip_bai_tap, mỗi BÀI trong sách một thư mục dùng chung cho mọi phiếu, mọi năm:
  L10-B18_luc_ma_sat\\
    de.json                 đề, đáp án phiếu, lời giải tham khảo của từng clip      ← tệp này (app soạn đề) ghi
    <mã>.txt                kịch bản                                                ← viet.py viết, Thầy sửa ở app
    <mã>_hinh.png           hình của đề (nếu có)
    duyet.json              mã → băm kịch bản lúc Thầy duyệt; sửa lời là hết duyệt   ← app ghi
    _soat\\<mã>.json        lần máy soát gần nhất (mỗi clip một tệp: viet.py và app ghi cùng lúc không đè nhau)
    trang_thai_viet.json, nhat_ky_viet.json      ← viet.py ghi
    trang_thai_dung.json, video\\                 ← dung_lo.py ghi (video\\<mã>.mp4; bam_video: video đó theo bản kịch bản nào)
    youtube.json            mã → video trên kênh YouTube của Thầy, lần kiểm gần nhất, giờ dọn tệp trên máy   ← youtube.py và app ghi, nơi duy nhất giữ link
    _canh\\<mã>\\             hình từng cảnh để Thầy duyệt · _cu\\ các bản kịch bản trước khi Thầy sửa
Gốc kho: _viec_viet.json, _viec_dung.json (tiến trình viết, dựng gần nhất: pid, giờ tạo, các mã) và dấu Thầy đặt cho nó: xem đầu dung_lo.py

Quy tắc:
  - Mã clip L10-B18-C001 cấp MỘT lần cho một câu và không bao giờ dùng lại, kể cả khi bỏ câu đó.
  - Kho là nơi giữ sự thật. Trong tài liệu, Question.clip chỉ nhớ câu nào được tick và mã clip của nó; quên Lưu tài
    liệu thì lần sau app vẫn nhận ra câu trùng bằng NỘI DUNG (van_tay), không gọi AI.
  - Trùng hẳn (đề, số liệu, phương án đúng thứ tự, hình): dùng lại clip. Gần giống: nêu chỗ khác để Thầy chọn, không
    bao giờ tự dùng, vì clip đọc rõ "Chọn đáp án A" và từng con số.
  - Chỉ Thầy bấm Duyệt mới ghi vào duyet.json, và phải là đúng bản đang xem (băm)."""
import dataclasses
import hashlib
import importlib.util
import json
import os
import re
import shutil
import tempfile
import threading
import time
import unicodedata
from collections import Counter
from contextlib import contextmanager
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path

import config
from core import bai_sgk

MA_RE = re.compile(r'L1[0-2]-B\d{2}-C\d{3,4}')
DANG = {'mcq': 'Trắc nghiệm', 'tf': 'Đúng – Sai', 'short': 'Trả lời ngắn', 'essay': 'Tự luận'}
USD_MOT_CAU = 0.11                       # khi kho chưa có nhật ký; đo 30/12/2026 trên 5 câu
_KHOA = threading.RLock()
_NHO = threading.local()


# ── đường dẫn, đọc ghi ────────────────────────────────────────────
def goc() -> Path:
    return Path(config.VIDEO_STUDIO)


def kho() -> Path:
    return Path(config.KHO_CLIP)


def cong_cu(ten: str) -> Path:
    return goc() / 'ai_video_studio' / 'cong_cu' / 'clip_ai' / ten


def python_studio() -> Path:
    return goc() / 'ai_video_studio' / 'studio-env' / 'Scripts' / 'python.exe'


def san_sang() -> str:
    """'' nếu dùng được; không thì lí do."""
    if not cong_cu('viet.py').is_file() or not python_studio().is_file():
        return f'Chưa thấy VideoStudio ở {goc()}, nên chưa làm clip được.'
    return ''


def _nap(ten: str):
    x = importlib.util.spec_from_file_location('clip_ai_' + ten, cong_cu(ten + '.py'))
    m = importlib.util.module_from_spec(x)
    x.loader.exec_module(m)
    return m


@lru_cache(1)
def chung():
    """chung.py của công cụ clip_ai (chỉ dùng thư viện chuẩn): so đáp án, chụp hình cùng một cách với công cụ viết và máy soát."""
    return _nap('chung')


@lru_cache(1)
def youtube():
    """youtube.py của công cụ clip_ai (chỉ dùng thư viện chuẩn): đăng nhập kênh, hỏi lại YouTube, dọn tệp trên máy."""
    return _nap('youtube')


@contextmanager
def doc_mot_lan():
    """Trong khối này mỗi thư mục bài, mỗi tệp JSON chỉ đọc một lần: xem cả kho thì hàng trăm clip dùng chung vài tệp. Chỉ để đọc."""
    cu = getattr(_NHO, 'd', None)
    _NHO.d = {} if cu is None else cu
    try:
        yield
    finally:
        _NHO.d = cu


def _nho(khoa, tinh):
    d = getattr(_NHO, 'd', None)
    if d is None:
        return tinh()
    if khoa not in d:
        d[khoa] = tinh()
    return d[khoa]


def xem_khung(doc: bool):
    """Từ đây (trong luồng này) phần dựng video nói về khung nào: False = ngang 16:9, True = dọc 9:16. Hai khung có sổ và thư mục video riêng, không đụng nhau."""
    _NHO.doc = bool(doc)


def khung_doc() -> bool:
    return getattr(_NHO, 'doc', False)


def so_dung(ma: str, doc: bool) -> dict:
    return doc_json(thu_muc(ma) / ('trang_thai_dung_doc.json' if doc else 'trang_thai_dung.json'), {}).get(ma) or {}


def doc_json(tep: Path, mac_dinh):
    return _nho(str(tep), lambda: _doc_json(tep, mac_dinh))


SO_TAM = ('trang_thai_dung.json', 'trang_thai_dung_doc.json', 'trang_thai_viet.json', 'nhat_ky_viet.json', 'canh.json')      # sổ máy tự ghi: máy sập nguồn làm hỏng ruột thì coi như chưa có, làm lại được. Đề, dấu duyệt thì không: phải báo


def _doc_json(tep: Path, mac_dinh):
    for lan in range(5):                             # tiến trình viết / dựng có thể đang ghi đúng lúc này
        try:
            return json.loads(tep.read_text(encoding='utf-8'))
        except FileNotFoundError:
            return mac_dinh
        except (ValueError, PermissionError) as e:
            if lan == 4:
                if not isinstance(e, ValueError):
                    raise
                if tep.name.startswith('_') or tep.name in SO_TAM or tep.parent.name == '_soat':
                    return mac_dinh
                raise ValueError(f'Tệp {tep.name} trong thư mục {tep.parent.name} của kho clip bị hỏng ruột, app không đọc được') from e
            time.sleep(0.05 * (lan + 1))


def ghi_tep(tep: Path, chu: str):
    """Ghi nguyên tử: không bao giờ để lại tệp dở. Windows khoá tệp đang mở trong tích tắc nên thử lại."""
    tep.parent.mkdir(parents=True, exist_ok=True)
    tam = tep.with_name(f'{tep.name}.{os.getpid()}.{threading.get_ident()}.tmp')
    with open(tam, 'w', encoding='utf-8', newline='\n') as f:
        f.write(chu)
        f.flush()
        os.fsync(f.fileno())                         # máy sập nguồn ngay sau khi đổi tên: không ép xuống đĩa trước thì tên mới còn mà ruột toàn byte 0
    for lan in range(6):
        try:
            os.replace(tam, tep)
            return
        except PermissionError:
            if lan == 5:
                tam.unlink(missing_ok=True)
                raise
            time.sleep(0.05 * (lan + 1))


def ghi_json(tep: Path, x):
    ghi_tep(tep, json.dumps(x, ensure_ascii=False, indent=1))


def _slug(s: str) -> str:
    s = unicodedata.normalize('NFD', s.replace('đ', 'd').replace('Đ', 'D')).encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_').lower()


def thu_muc_bai(ma_bai: str, tao: bool = False):
    """Thư mục của một bài trong kho; chưa có thì None (tao=True: tạo)."""
    b = bai_sgk.bai(ma_bai)
    co = next((d for d in _nho('thu_muc', _cac_thu_muc) if d.name == ma_bai or d.name.startswith(ma_bai + '_')), None)
    if co or not tao:
        return co
    d = kho() / f"{ma_bai}_{_slug(b['nhan'])}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _cac_thu_muc() -> list:
    """Các thư mục bài trong kho (bỏ thư mục cũ không đặt theo mã bài)."""
    return [d for d in sorted(kho().iterdir()) if d.is_dir() and re.match(r'L1[0-2]-B\d{2}(?:_|$)', d.name)] if kho().is_dir() else []


def thu_muc(ma: str):
    if not MA_RE.fullmatch(ma or ''):
        raise ValueError('Mã clip không hợp lệ')
    return thu_muc_bai(ma[:7])


def _de(tm: Path) -> dict:
    return doc_json(tm / 'de.json', {'cau': []})


def cau(ma: str):
    """Mục của một clip trong kho, hoặc None."""
    tm = thu_muc(ma)
    return next((q for q in _de(tm)['cau'] if q['ma'] == ma), None) if tm else None


def moi_cau() -> list:
    """Mọi clip trong kho."""
    return [q for d in _nho('thu_muc', _cac_thu_muc) for q in _de(d)['cau'] if MA_RE.fullmatch(q.get('ma', ''))]


# ── câu trong app → đề của clip ───────────────────────────────────
_LEN, _XUONG = str.maketrans('0123456789-−+', '⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁻⁺'), str.maketrans('0123456789', '₀₁₂₃₄₅₆₇₈₉')
_VO_HINH = re.compile('[\u200b-\u200f\u2060\ufeff\u00ad]')              # kí tự vô hình của PDF, trang web
_SANG_CHU = {'le': '≤', 'leqslant': '≤', 'ge': '≥', 'geqslant': '≥', 'ne': '≠', 'to': '→', 'rightarrow': '→', 'longrightarrow': '→', 'implies': '⇒', 'll': '≪', 'gg': '≫',
             'ell': 'l', 'dots': '…', 'ldots': '…', 'cdots': '…', 'quad': ' ', 'qquad': ' ', 'displaystyle': '', 'uparrow': '↑', 'downarrow': '↓'}
_SANG_CHU_RE = re.compile(r'\\(%s)(?![A-Za-z])' % '|'.join(sorted(_SANG_CHU, key=len, reverse=True)))
_LENH_DON = (r'left|right|cdot|times|div|pm|mp|approx|sim|equiv|propto|neq|leq|geq|infty|circ|Rightarrow|Leftrightarrow|sin|cos|tan|cot|ln|log|'
             r'(?:var)?(?:epsilon|theta|phi)|rho|sigma|[pP]i|alpha|beta|[gG]amma|[dD]elta|zeta|eta|kappa|[lL]ambda|mu|nu|xi|chi|tau|[pP]si|[oO]mega|Phi|Theta|Sigma')
# Công thức một tầng (số, đơn vị, chữ Hi Lạp, mũ và chỉ số bằng số): in thành chữ được. Còn lại (phân số, căn, vectơ, F_{ms}, hạt nhân…) để video vẽ.
_MOT_TANG = re.compile(r'(?:\\(?:text|mathrm)\s*\{[^{}\\$]*\}|\\(?:%s)(?![A-Za-z])|\\[,;:!%% ]|[\^_]\s*(?:\{\s*(?:[-+−]?\d+|\\circ)\s*\}|\d|\\circ)|[^\\{}^_&$])+' % _LENH_DON)


def _don(x: str):
    """Ruột của $...$ → chữ Unicode một dòng; None nếu công thức nhiều tầng."""
    from core.latex_normalize import latex_to_plain
    x = _SANG_CHU_RE.sub(lambda m: _SANG_CHU[m.group(1)], x.replace('~', ' ').replace('{,}', ','))
    if not _MOT_TANG.fullmatch(x) or re.search(r'[\^_]\s*(?:\{[^{}]*\}|\S)\s*[\^_]', x):         # v_0^2, ^{235}_{92}U: mũ chồng lên chỉ số
        return None
    return latex_to_plain(re.sub(r'(?:(?<=\d)|(?<=\\pi)|(?<=\)))\s*(?:\\[,;:! ])*\s*(?=\\(?:mathrm|text)\s*\{(?!\\?%))', r'\\ ', x))


def chu_thuong(s: str) -> str:
    r"""Đề, lời giải trong app → chữ cho thẻ [de:], [y:], gom về một dòng: công thức một tầng thành chữ ($10\mathrm{kg}$ → 10 kg),
    công thức nhiều tầng giữ $...$ cho VideoStudio vẽ ($T = 2\pi\sqrt{\dfrac{l}{g}}$)."""
    from core.latex_normalize import _degree_forms, _std_cmds, has_latex, wrap_bare_latex
    s = _VO_HINH.sub('', unicodedata.normalize('NFC', s or '')).replace('$$', '$').replace('**', '')
    s = wrap_bare_latex(s) if has_latex(re.sub(r'\$[^$]+\$', '', s)) else s
    ra = []
    for i, x in enumerate(re.split(r'\$([^$]+)\$', s)):
        if i % 2:
            x = re.sub(r'(?<![\^{])\s*\\circ(?![a-z])\s*', r'^\\circ ', x)                                                    # 10\circC
            x = re.sub(r'\s+', ' ', _degree_forms(_std_cmds(re.sub(r'[\^_]\s*\{\s*\}', '', x))).replace('$', '')).strip()
            x = re.sub(r'\^\s*(?:\{\s*\\prime\s*\}|\\prime(?![A-Za-z]))', "'", re.sub(r"(?:\\[,;:! ]\s*|~)+(?=[\^'])", '', x))
            don = _don(x)
            ra.append('$' + re.sub(r'(?<=\d),(?=\d)', '{,}', re.sub(r'(?<!\\)%', r'\\%', x)) + '$' if don is None else re.sub(r'\s+', ' ', don))
        else:
            x = re.sub(r'(?<=[^\W\d_])_(?=[^\W_])', '', re.sub(r'\s+', ' ', x.replace('$', '')))                           # W_đ gõ tay → Wđ
            ra.append(re.sub(r'(?<=[\w)])\^\(?([-−+]?\d+)\)?', lambda m: m[1].translate(_LEN), re.sub(r'\s?\^o\^\s?', ' °', x)))    # 10^-7 → 10⁻⁷
    s = re.sub(r'\s+', ' ', ''.join(ra)).strip()
    return re.sub(r' (?=[.,;:?!](?:\s|$))', '', s)



_MOT_KI_HIEU = re.compile(r"\s*(?:[-−+]?[\d.,]+|(?:\\Delta\s*)?(?:\\[A-Za-z]+|[^\W\d_])(?:_\w+)?[₀-₉⁰¹²³⁴-⁹⁻′']*(?:\^\d)?)\s*")     # mẫu số một con số / một kí hiệu: khỏi ngoặc


def _phang(x: str) -> str:
    r"""LaTeX → chữ một dòng, giữ cấu trúc bằng ngoặc: \dfrac{F - F_{ms}}{m} → (F - Fms)/m. Để so hai câu và đặt tên, không đưa lên video."""
    from core.latex_normalize import latex_to_plain
    tu = lambda a: f'({a.strip()})' if re.search(r'\S\s*[-−+±/]', a) else a.strip()                                   # noqa: E731
    mau = lambda a: a.strip() if _MOT_KI_HIEU.fullmatch(a) else f'({a.strip()})'                                                    # noqa: E731
    x = re.sub(r'\\(?:left|right)(?![A-Za-z])|\\(?:begin|end)\s*\{[a-z*]+\}(?:\{[lcr| ]*\})?', '', x)
    x = _SANG_CHU_RE.sub(lambda m: _SANG_CHU[m.group(1)], x.replace('{,}', ','))
    x = re.sub(r'\s*\{\s*', '{', re.sub(r'\\\\|&', ' ', x))
    x = re.sub(r'\\([dtc]?frac)\s*([^\s{}\\])\s*([^\s{}\\])', r'\\\1{\2}{\3}', x)
    x = re.sub(r'\\sqrt\s*([^\s{}\\\[])', r'\\sqrt{\1}', x)
    for _ in range(40):
        y = re.sub(r'\\[dtc]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}', lambda m: f'{tu(m[1])}/{mau(m[2])}', x)
        y = re.sub(r'\\sqrt\s*(\[[^\]{}]*\])?\s*\{([^{}]*)\}', lambda m: f"√{m[1] or ''}{mau(m[2])}", y)
        y = re.sub(r'\\(?:vec|over(?:right|left)arrow)\s*\{([^{}]*)\}', '\\1\u20d7', y)
        y = re.sub(r'\\(?:over\w+|under\w+|bar|hat|dot|text\w*|math\w+|operatorname|boldsymbol|bm)\s*\{([^{}]*)\}', r'\1', y)
        y = re.sub(r'\^\s*\{([^{}]*)\}', lambda m: m[1].strip().translate(_LEN) if re.fullmatch(r'\s*[-−+]?\d+\s*', m[1]) else '^' + mau(m[1]), y)
        y = re.sub(r'_\s*\{([^{}]*)\}', lambda m: '_' + m[1].strip() if re.search(r'\D', m[1]) else m[1].translate(_XUONG), y)
        y = re.sub(r'(?<![}\]])(\\[A-Za-z]+)?\{([^{}]*)\}', lambda m: m[0] if m[1] else m[2], y)
        if y == x:
            break
        x = y
    return latex_to_plain(x).replace('_', '')


def chu_phang(s: str) -> str:
    """Chữ của đề, mọi công thức thành chữ thường: để so hai câu, để đặt tên clip."""
    return re.sub(r'\$([^$]+)\$', lambda m: _phang(m.group(1)), s or '')


def _bo_bang(chu: str, tmp: str):
    """Bảng số liệu Markdown trong đề → (đề bỏ bảng, ảnh các bảng, chữ trong bảng để so hai câu): thẻ [de:] chỉ nhận chữ."""
    from core.exporter import _render_table_png, _split_md_tables
    giu, anh, so = [], [], []
    for loai, x in _split_md_tables(chu or ''):
        p = _render_table_png(x, tmp) if loai == 'table' else None
        if p:
            anh.append(p)
            so.append(' / '.join(' | '.join(h) for h in x))
        elif loai == 'table':
            giu.append(' '.join(' '.join(h) for h in x))
        else:
            giu.append(x)
    return '\n'.join(giu), anh, chu_thuong(' // '.join(so))


def _phong(co: int):
    from PIL import ImageFont
    for p in (r'C:\Windows\Fonts\segoeuib.ttf', 'DejaVuSans-Bold.ttf'):
        try:
            return ImageFont.truetype(p, co)
        except OSError:
            continue
    return ImageFont.load_default()


def ghep_hinh(chinh: list, phuong_an: list, ra: Path) -> bool:
    """Mọi hình của câu → một PNG nền trắng: hình đề xếp dọc, hình phương án xếp lưới hai cột có chữ A, B, C, D.
    Chèn lề cho đủ khung 3:2 vì ô hình của VideoStudio cắt bớt ảnh khác tỉ lệ (thẻ [anh: hinh_de])."""
    from PIL import Image, ImageDraw

    def mo(p):
        with Image.open(p) as im:
            im = im.convert('RGBA')
            nen = Image.new('RGBA', im.size, 'white')
            nen.alpha_composite(im)
            im = nen.convert('RGB')
        if im.width > 1500:
            im = im.resize((1500, max(1, round(im.height * 1500 / im.width))), Image.LANCZOS)
        return im

    khoi, LE = [mo(p) for p in chinh], 24
    pa = [(chu, mo(p)) for chu, p in phuong_an]
    if pa:
        w = max(im.width for _, im in pa)
        co = max(26, min(48, w // 9))
        o = []
        for chu, im in pa:
            x = Image.new('RGB', (w + 2 * LE, im.height + co + LE), 'white')
            ImageDraw.Draw(x).text((4, 0), chu + '.', font=_phong(co), fill='#1b3a6b')
            x.paste(im, (LE + (w - im.width) // 2, co + 10))
            o.append(x)
        hang = [o[i:i + 2] for i in range(0, len(o), 2)]
        cao = [max(x.height for x in h) for h in hang]
        luoi = Image.new('RGB', (2 * (w + 2 * LE), sum(cao)), 'white')
        y = 0
        for h, c in zip(hang, cao):
            for i, x in enumerate(h):
                luoi.paste(x, (i * (w + 2 * LE), y))
            y += c
        khoi.append(luoi)
    if not khoi:
        return False
    rong, cao = max(x.width for x in khoi), sum(x.height for x in khoi) + LE * (len(khoi) - 1)
    khung = max(round(1.08 * rong), round(1.08 * cao * 1.5), 600)
    rong, y = khung, (round(khung / 1.5) - cao) // 2
    to = Image.new('RGB', (khung, round(khung / 1.5)), 'white')
    for x in khoi:
        to.paste(x, ((rong - x.width) // 2, y))
        y += x.height + LE
    ra.parent.mkdir(parents=True, exist_ok=True)
    to.save(ra)
    return True


def _muc_do(q) -> str:
    v = (q.levels or {}).get('chung') if isinstance(q.levels, dict) else None
    if isinstance(v, dict) and v.get('level'):
        return v['level']
    a = q.level_ai if isinstance(q.level_ai, dict) else {}
    return next((x.get('level') or '' for x in a.get('items') or [] if isinstance(x, dict) and x.get('item') == 'chung'), '')


def _dap_so(giai: str) -> str:
    """Đáp số bằng số ở cuối lời giải AI ("=> Đáp số: 1,9.10^5"). '' chưa có; '?' còn căn, π, phân số nên không lấy phần đầu con số."""
    from core.dap_so import doc_dap_so, norm_num
    d = doc_dap_so(giai)
    if not d:
        return ''
    if d.kieu == 'thang':
        return d.so
    return f'{norm_num(d.kh[0])}.10^{d.kh[1]}' if d.kh else '?'


def _thieu_du_kien(q) -> str:
    """Câu dùng số liệu, hình của câu khác mà chưa ghép nhóm: đứng một mình thì clip thiếu dữ kiện."""
    from core.de_tuong_tu import hinh_cau_khac
    from core.rut_khuon import nhac_cau
    dau = dataclasses.replace(q, sub_items=(q.sub_items or [])[:1])          # ý b) nói "như câu trên" là nói ý a) của chính câu này
    nhac = [x for so, x in nhac_cau(q) if so] + [x for so, x in nhac_cau(dau) if not so]
    if not nhac and hinh_cau_khac('\n'.join([q.text or '', *(q.options or []), *(q.sub_items or [])]), q.shared_context, bool(q.images or q.shared_images or q.group_id)):
        nhac = ['hình hoặc bảng ở trên']
    return f'đề nhắc tới "{nhac[0]}" nên đứng một mình thì thiếu dữ kiện: Thầy bấm ghép câu trước, hoặc viết đủ dữ kiện vào đề' if nhac else ''


def _bo_loi_dan(ctx: str) -> str:
    """Dữ liệu dùng chung: bỏ câu dẫn "Sử dụng dữ liệu sau cho câu 5 và câu 6:" (phiếu khác đánh số khác), giữ dữ liệu."""
    from core.shared_stem import find_intro
    m = find_intro(ctx)
    return (ctx[:m[0].start()] + re.sub(r'^[\s.:;*_]+', '', ctx[m[0].end():])).strip() if m else ctx.strip()


_CHO_DIEN = re.compile(r'(?:(?<=[?.!:;)\]])\s*\**\(?\s*(?:KQ|kết\s*quả|đáp\s*số|đáp\s*án|ĐS|trả\s*lời|điền\s*đáp\s*án)\s*:|\s*[.…_]{4})[\s.…_*)]*$', re.I)


def bam_anh(chinh, phuong_an) -> str:
    """Băm điểm ảnh của mọi hình trong câu (không có hình: ''). Hai hình chỉ khác một con số thì băm khác nhau."""
    from PIL import Image
    h = hashlib.sha1()
    for nhan, p in [('', p) for p in chinh] + list(phuong_an):
        with Image.open(p) as im:
            im = im.convert('RGBA')
            h.update(f'{nhan}|{im.size}|'.encode() + im.tobytes())
    return h.hexdigest()[:16] if chinh or phuong_an else ''


def doi_cau(sec, q, tmp: str) -> dict:
    """Câu trong app → mục của de.json. Khoá 'loi' (nếu có): vì sao chưa làm clip được, nói cho Thầy.
    'anh' = {'chinh': [...], 'phuong_an': [(chữ, đường dẫn)...]} — hình gốc, ghép lại khi cấp mã."""
    from core.azota_export import _plan_question, kind_for_level
    from core.exporter import IMG_DIR, _raster_path
    from core.importer import split_options_from_text
    loai = kind_for_level(sec, q)
    if loai is None:
        return {'loi': 'đoạn lý thuyết, không phải câu hỏi'}
    y = [x for x in (q.sub_items or []) if (x or '').strip()]
    if loai == 'essay' and len(y) > 1:
        return {'loi': 'câu tự luận nhiều ý, app chưa làm clip được'}
    # Câu trả lời ngắn hay bị nhập lẫn vào phần trắc nghiệm / đúng – sai (không có phương án nào): đáp số là con số thì vẫn làm được
    if loai == 'essay' or not (y or split_options_from_text(q.text, q.options)[1] or any(q.option_images or [])):
        loai = 'short'
    it = _plan_question(sec, q, loai, 1, co_muc=False, doi_so=sec.type == 'tra_loi_ngan')

    thieu = _thieu_du_kien(q)
    if thieu:
        return {'loi': thieu}
    chu, bang, so_bang = _bo_bang('\n'.join(x for x in (_bo_loi_dan(it['ctx'] or ''), (it['text'] or '').strip()) if x), tmp)
    de = chu_thuong(chu if loai != 'short' else _CHO_DIEN.sub('', chu))     # chỗ học sinh điền trên phiếu ("KQ: ......") không phải đề
    if len(de) < 8:
        return {'loi': 'câu không có nội dung đề'}
    nhac, thieu_hinh = [], []

    def duong(im):
        p = _raster_path(os.path.join(IMG_DIR, im.filename or ''), tmp) if im.filename else None
        if not p:
            thieu_hinh.append(im.filename or '?')
        return p

    chinh = [p for p in map(duong, list(it['ctx_imgs']) + list(q.images or [])) if p]
    pa = []
    nhan = 'ABCD' if loai == 'mcq' else 'abcd'
    dong = []
    for i, (x, ds) in enumerate(it['items'][:4] if loai in ('mcq', 'tf') else []):
        t = chu_thuong(x)
        anh = [p for p in map(duong, ds) if p]
        pa += [(nhan[i], p) for p in anh]
        t = t if re.search(r'[^\s.,;:()$]', t) else ('Hình ' + nhan[i] if anh else '')
        if not t:
            return {'loi': f"{'phương án' if loai == 'mcq' else 'ý'} {nhan[i]} để trống"}
        dong.append(f"{nhan[i]}{'.' if loai == 'mcq' else ')'} {t}")
    if loai in ('mcq', 'tf') and len(it['items']) != 4:
        return {'loi': f"có {len(it['items'])} {'phương án' if loai == 'mcq' else 'ý'}, cần đủ 4"}

    if loai == 'mcq' and not pa:
        cap = next((f'{a[0]} và {b[0]}' for i, a in enumerate(dong) for b in dong[i + 1:] if ''.join(a[2:].split()) == ''.join(b[2:].split())), '')
        if cap:
            return {'loi': f'phương án {cap} in ra giống hệt nhau: Thầy xem lại hai phương án này'}
    if loai == 'mcq':
        dap = it['answer'] or ''
    elif loai == 'tf':
        dap = '' if None in it['answer'][:4] else ', '.join(f"{c} {'Đ' if v else 'S'}" for c, v in zip('abcd', it['answer']))
    else:
        dap = it['answer'] if (q.correct_answer or '').strip() else _dap_so(q.ai_solution)
        dap = dap if re.search(r'\d', dap or '') or dap == '?' else ''
    if dap == '?':
        return {'loi': 'đáp số có căn, π hay phân số: Thầy sửa cuối lời giải thành con số, ví dụ "Đáp số: 56,6"'}
    if not dap:
        return {'loi': 'chưa có đáp số bằng số: Thầy bấm Giải lại ở câu này (câu hỏi vì sao, chứng minh thì app chưa làm clip được)'
                if loai == 'short' else 'chưa có đáp án: Thầy chọn đáp án, hoặc bấm Giải lại ở câu này'}
    if thieu_hinh:
        return {'loi': 'mất tệp hình của câu: Thầy thêm lại hình'}
    if '\\' in re.sub(r'\$[^$]+\$', '', de + ' '.join(dong)):
        nhac.append('đề còn công thức app chưa đổi được, Thầy xem kĩ cảnh Đọc đề')
    giai = '\n'.join(filter(None, (chu_thuong(x) for x in (q.ai_solution or '').splitlines())))[:3500]
    ngan = loai == 'mcq' and _muc_do(q) not in ('VD', 'VDC') and len(chu_phang(giai)) <= 480
    return {'dang': DANG[loai], 'muc': 'ngan' if ngan else 'du', 'dap_an': dap, 'de': '\n'.join([de] + dong), 'giai': giai,
            'anh': {'chinh': chinh + bang, 'phuong_an': pa}, 'bang': so_bang, 'hinh_bam': bam_anh(chinh, pa), 'nhac': nhac}


# ── nhận câu trùng bằng nội dung ──────────────────────────────────
_THANH = {'\u0300', '\u0301', '\u0303', '\u0309', '\u0323'}
_MU = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺', '0123456789-+')
_CHI = str.maketrans('₀₁₂₃₄₅₆₇₈₉₋₊', '0123456789-+')
_MOT_KIEU = {'µ': 'μ', '∆': 'Δ', '℃': '°C', 'º': '°', 'ℓ': 'l', '½': '1/2', '¼': '1/4', '¾': '3/4', '⅓': '1/3', '⅔': '2/3', '×': '.', '·': '.', '⋅': '.', '∙': '.', '•': '.',
             '−': '-', '–': '-', '—': '-', '\u2010': '-', '\u2011': '-', '\u2012': '-', '\uff0d': '-', '’': "'", '‘': "'", '′': "'", '″': "''", '_': '', '∼': '~', '⟶': '→'}


def _tu(w: str) -> str:
    """Một từ để so. Từ tiếng Việt: chữ thường, dấu thanh về cuối (hoà = hòa), i / y cuối từ như nhau (kì = kỳ).
    Kí hiệu một, hai chữ cái giữ hoa / thường: V khác v, T khác t, mW khác MW."""
    if len(w) <= 2 and not re.search(r'[À-ɏḀ-ỿ]', w):                  # chữ Việt có dấu; không gồm chữ Hi Lạp: ω khác Ω
        return w
    d = unicodedata.normalize('NFD', w.lower())
    thanh = ''.join(c for c in d if c in _THANH)
    than = unicodedata.normalize('NFC', ''.join(c for c in d if c not in _THANH))
    return re.sub(r'^([hklmst]|qu)y$', r'\1i', than) + thanh


def _chuan(s: str) -> list:
    """Chữ → danh sách từ để so: bỏ dấu câu, khoảng trắng, cách gõ mũ và chỉ số; con số giữ nguyên giá trị; mọi kí hiệu toán đều tính."""
    s = _VO_HINH.sub('', unicodedata.normalize('NFC', s or ''))
    s = re.sub('|'.join(map(re.escape, _MOT_KIEU)), lambda m: _MOT_KIEU[m.group(0)], s)
    s = re.sub(r'(?<=\d)\s*⁰(?![⁰¹²³⁴⁵⁶⁷⁸⁹])', '°', s)                                      # 27⁰C = 27°C
    s = re.sub(r'(?<=\d)(\s*)M(?=[A-Za-zΩ]{2,3}(?![^\W\d_]))', r'\1mega', s)              # MHz khác mHz (từ dài hơn hai chữ cái sẽ thành chữ thường)
    s = re.sub(r'[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+', lambda m: '^' + m.group(0).translate(_MU), s).translate(_CHI)
    s = re.sub(r'(?<=/)(s|m|cm|dm|mm|kg)([23])(?!\d)', r'\1^\2', s)                              # m/s2 = m/s²
    s = re.sub(r'\(\s*([^\W\d_]+(?:\s*[/.]\s*[^\W\d_]+(?:\^-?\d)?)*)\s*\)', r' \1 ', s)              # 5 (m/s) = 5 m/s; (v1 + v2)/2 thì giữ ngoặc
    s = re.sub(r'(?<![\d.,^])([1-9]\d{0,2})((?:\.\d{3})+)(?![\d^]|[.,]\d)', lambda m: m.group(1) + m.group(2).replace('.', ''), s)       # 1.500 = 1500
    s = re.sub(r'(?<=\d)\s*[.,]\s*(?=\d)', '.', s)
    s = re.sub(r'(?<=\d)[ \u00a0](?=\d{3}(?!\d))', '', s)                                      # 2 000 = 2000
    s = re.sub(r'(\d+\.\d*?)0+(?!\d)', r'\1', s)
    s = re.sub(r'(?<=\d)\.(?!\d)', '', s)
    return [_tu(x) if x[0].isalpha() else x for x in re.findall(r'\d+(?:\.\d+)*|[^\W\d_]+|[^\w\s.,;:?!"“”«»…*]', s)]


def _tach(de: str):
    """'đề\\nA. …\\nB. …' → (đề, [phương án / ý đã bỏ nhãn])."""
    dau, *y = re.split(r'\n(?=[A-Da-d][.)]\s)', de)
    return dau, [x[2:].strip() for x in y]


@lru_cache(4096)
def van_tay(de: str, bang: str = '') -> dict:
    """Kết quả dùng chung (nhớ đệm): không sửa."""
    dau, y = _tach(de)
    tu, ds = _chuan(chu_phang(dau)), [_chuan(chu_phang(x)) for x in y]
    return {'de': ''.join(tu), 'pa': [''.join(x) for x in ds], 'tu': tu, 'tu_pa': ds, 'bang': _chuan(chu_phang(bang))}


def _vt(muc: dict) -> dict:
    return van_tay(muc['de'], muc.get('bang') or '')


def bam(muc: dict) -> str:
    """Dấu nhận nội dung một câu: chữ của đề, phương án, bảng số liệu, điểm ảnh của hình. Đổi một thứ là khác."""
    v = _vt(muc)
    return hashlib.sha1(json.dumps([v['de'], v['pa'], v['bang'], muc.get('hinh_bam') or ''], ensure_ascii=False).encode()).hexdigest()[:16]


def _net(p):
    """Hình → (tỉ lệ khung, lưới 32×32 độ đậm nét), đã xén lề trắng. None: không mở được."""
    from PIL import Image, ImageChops, ImageFilter
    try:
        with Image.open(p) as im:
            im = ImageChops.invert(im.convert('L'))
        hop = im.point(lambda v: 255 if v > 60 else 0).getbbox()
        im = im.crop(hop) if hop else im
        ti_le = im.width / max(1, im.height)
        return ti_le, list(im.filter(ImageFilter.GaussianBlur(max(1, im.width // 100))).resize((32, 32)).tobytes())
    except Exception:                                                    # noqa: BLE001
        return None


def giong_hinh(a, b) -> float:
    x, y = _net(a), _net(b)
    if not x or not y or max(x[0], y[0]) > 1.25 * min(x[0], y[0]):
        return 0.0
    n = len(x[1])
    ma, mb = sum(x[1]) / n, sum(y[1]) / n
    tu = sum((p - ma) * (q - mb) for p, q in zip(x[1], y[1]))
    mau = (sum((p - ma) ** 2 for p in x[1]) * sum((q - mb) ** 2 for q in y[1])) ** 0.5
    return max(0.0, tu / mau) if mau else 0.0


_LA_SO = re.compile(r'\d')


def _khac_so(a: list, b: list) -> str:
    """Cùng câu chữ, chỉ khác con số → '8 → 6, 60 → 45'; khác cả chữ → ''."""
    if len(a) != len(b) or any(x != y and not (_LA_SO.match(x) and _LA_SO.match(y)) for x, y in zip(a, b)):
        return ''
    ra = []
    for x, y in zip(a, b):
        t = f"{x.replace('.', ',')} → {y.replace('.', ',')}"
        if x != y and t not in ra:
            ra.append(t)
    return ', '.join(ra[:4]) + (', …' if len(ra) > 4 else '')


def so_sanh(cu: dict, moi: dict) -> tuple:
    """(câu trong kho, câu đang xét) → ('trung' | 'gan' | '', chỗ khác, độ giống)."""
    phang = lambda v: v['tu'] + [t for x in v['tu_pa'] + [v['bang']] for t in ['||'] + x]      # noqa: E731
    if cu['de'] == moi['de'] and cu['pa'] == moi['pa'] and cu['bang'] == moi['bang']:
        return 'trung', '', 1.0
    if cu['de'] == moi['de'] and cu['bang'] == moi['bang'] and cu['pa'] and sorted(cu['pa']) == sorted(moi['pa']):
        return 'gan', 'chỉ đảo thứ tự phương án', 0.99
    so = _khac_so(phang(cu), phang(moi))
    if so:
        return 'gan', 'chỉ khác số liệu: ' + so, 0.98
    if cu['de'] == moi['de'] and (len(cu['tu']) >= 12 or cu['pa'] == moi['pa']):
        return 'gan', 'cùng lời đề, khác ' + ('phương án' if cu['pa'] != moi['pa'] else 'bảng số liệu'), 0.97
    a, b = Counter(cu['tu']), Counter(moi['tu'])
    if min(len(cu['tu']), len(moi['tu'])) < 8 or sum((a & b).values()) < 0.72 * max(sum(a.values()), sum(b.values())):
        return '', '', 0.0
    r = SequenceMatcher(None, cu['tu'], moi['tu'], autojunk=False).ratio()
    return ('gan', f'lời đề giống {r:.0%}', r) if r >= 0.86 else ('', '', r)


def _hinh_cua(q: dict) -> list:
    """Các băm hình nhận là hình của clip này: hình lúc cấp mã, và những bản Thầy đã xác nhận (cùng hình, khác cách cắt)."""
    return [q.get('hinh_bam') or ('' if not q.get('hinh') else '?'), *q.get('hinh_nhan', [])]


def tim_giong(muc: dict, ds: list = None) -> dict:
    """Câu đang xét có clip nào trong kho chưa → {'trung': mã | '', 'gan': [{'ma', 'ly_do'}…]} (tối đa 3 câu gần nhất).
    Trùng là giống hẳn: chữ, bảng, từng điểm ảnh của hình, cả đáp án. Chỉ hơi khác một chỗ thì để Thầy chọn."""
    v, gan, moi = _vt(muc), [], None
    anh = muc.get('anh') or {}
    for q in moi_cau() if ds is None else ds:
        kl, ly, r = so_sanh(_vt(q), v)
        if kl == 'trung':
            if (muc.get('hinh_bam') or '') not in _hinh_cua(q):
                ly, r = 'lời đề như nhau, một bên có hình', 0.98
                if q.get('hinh') and muc.get('hinh_bam'):
                    if moi is None:
                        fd, moi = tempfile.mkstemp(suffix='.png', prefix='kho_clip_')
                        os.close(fd)
                        ghep_hinh(anh['chinh'], anh['phuong_an'], Path(moi))
                    nhu = giong_hinh(thu_muc(q['ma']) / q['hinh'], moi) >= 0.9
                    ly, r = 'lời đề như nhau, hình ' + ('gần như nhau: Thầy so số trên hình' if nhu else 'khác nhau'), 0.992 if nhu else 0.985
            elif _chuan(q['dap_an']) != _chuan(muc['dap_an']):
                ly, r = f"cùng một đề nhưng đáp án khác: clip {q['dap_an']}, phiếu {muc['dap_an']}", 0.995
            else:
                if moi:
                    os.unlink(moi)
                return {'trung': q['ma'], 'gan': []}
            kl = 'gan'
        if kl == 'gan':
            gan.append((r, q['ma'], ly))
    if moi:
        os.unlink(moi)
    gan.sort(key=lambda x: (-x[0], x[1]))
    return {'trung': '', 'gan': [{'ma': m, 'ly_do': ly} for _, m, ly in gan[:3]]}


# ── cấp mã ────────────────────────────────────────────────────────
def so_ke_tiep(ma_bai: str) -> int:
    tm = thu_muc_bai(ma_bai)
    d = _de(tm) if tm else {'cau': []}
    return max([int(d.get('so_cuoi') or 0)] + [int(q['ma'].rsplit('C', 1)[1]) for q in d['cau'] if MA_RE.fullmatch(q.get('ma', ''))]) + 1


def them_cau(ma_bai: str, muc: dict, nguon: str) -> str:
    """Cấp mã cho một câu mới và ghi vào kho. Câu trùng hẳn đã có thì trả mã cũ (bấm hai lần không ra hai clip)."""
    with _KHOA:
        cu = tim_giong(muc)['trung']
        if cu:
            return cu
        b, tm = bai_sgk.bai(ma_bai), thu_muc_bai(ma_bai, tao=True)
        d, n = _de(tm), so_ke_tiep(ma_bai)
        ma = f'{ma_bai}-C{n:03d}'
        x = {'ma': ma, 'nhan': b['nhan'], 'dang': muc['dang'], 'muc': muc['muc'], 'dap_an': muc['dap_an'], 'de': muc['de'],
             'giai': muc['giai'], 'nguon': nguon, 'tao_luc': time.strftime('%Y-%m-%d %H:%M')}
        anh = muc.get('anh') or {}
        if (anh.get('chinh') or anh.get('phuong_an')) and ghep_hinh(anh['chinh'], anh['phuong_an'], tm / f'{ma}_hinh.png'):
            x['hinh'] = f'{ma}_hinh.png'
        x.update({k: muc[k] for k in ('bang', 'hinh_bam') if muc.get(k)})
        d.update(nguon=f"Kho clip {('Bài %d. ' % b['so']) if b['so'] else ''}{b['ten']} (Vật lí {b['lop']})", so_cuoi=n)
        d['cau'].append(x)
        ghi_json(tm / 'de.json', d)
        return ma


def cap_nhat_cau(ma: str, muc: dict):
    """Thầy sửa đáp án hay lời giải trong tài liệu: chép vào kho, để AI viết lại nhận bản đúng và phép đối chiếu tính theo đáp án mới. Đề phải là một."""
    with _KHOA:
        tm = thu_muc(ma)
        d = _de(tm)
        q = next(x for x in d['cau'] if x['ma'] == ma)
        if so_sanh(_vt(q), _vt(muc))[0] != 'trung':
            raise ValueError(f'Đề trong tài liệu khác đề của {ma}, app không chép đáp án sang')
        moi = {k: muc[k] for k in ('dap_an', 'giai') + (('muc',) if doc_kich_ban(ma) is None else ())}
        if any(q.get(k) != v for k, v in moi.items()):
            q.update(moi)
            ghi_json(tm / 'de.json', d)


def nhan_hinh(ma: str, muc: dict):
    """Thầy chọn dùng clip này cho câu cùng lời đề, hình cắt hơi khác: nhớ hình đó, lần sau gặp lại thì tự nhận."""
    with _KHOA:
        tm = thu_muc(ma)
        d = _de(tm)
        q = next(x for x in d['cau'] if x['ma'] == ma)
        b = muc.get('hinh_bam')
        if b and q.get('hinh') and b not in _hinh_cua(q) and so_sanh(_vt(q), _vt(muc))[0] == 'trung':
            q['hinh_nhan'] = q.get('hinh_nhan', []) + [b]
            ghi_json(tm / 'de.json', d)


# ── tình trạng một clip ───────────────────────────────────────────
def bam_kich_ban(vb: str) -> str:
    """Cùng cách tính với dung_lo.py: khác một dấu là phải duyệt lại."""
    return hashlib.md5(vb.encode()).hexdigest()


def doc_kich_ban(ma: str):
    f = thu_muc(ma) / f'{ma}.txt' if thu_muc(ma) else None
    return f.read_text(encoding='utf-8') if f and f.is_file() else None


def ten_clip(q: dict, vb=None) -> str:
    """Tên ngắn của clip: tiêu đề cảnh mở đầu; chưa có kịch bản thì vài chữ đầu của đề."""
    m = re.search(r'^#\s+(.+)$', vb or '', re.M)
    if m:
        return m.group(1).strip()
    dau = chu_phang(_tach(q['de'])[0])
    return dau if len(dau) <= 70 else dau[:70].rsplit(' ', 1)[0] + '…'


DANG_DUNG = {'cho': 'chờ tới lượt', 'giong': 'đang tạo giọng', 'co_giong': 'có giọng rồi, chờ dựng hình', 'dung': 'đang dựng hình', 'soat': 'máy đang soát video'}
DA_DUYET = ('da_duyet', 'dang_dung', 'dung_hong', 'da_dung')      # các bước sau khi Thầy duyệt: dựng, dựng lại được


def lo_dang_dung() -> dict:
    """Lô video đang dựng: {'ma': [...], 'luc': giờ bắt đầu, ...}; không có lô nào đang chạy → {}."""
    def doc():
        v = _doc_json(kho() / '_viec_dung.json', None)
        return v if v and chung().dang_chay(kho() / '_viec_dung.json') else {}
    return _nho('lo_dang_dung', doc)


def tep_video(ma: str) -> Path:
    return thu_muc(ma) / ('video_doc' if khung_doc() else 'video') / f'{ma}.mp4'


def _tinh_trang_dung(ma: str, ra: dict, b: str) -> dict:
    """Phần dựng video của tinh_trang, cho clip mà bản kịch bản b đã được duyệt. Thêm: uoc (giây phim dự kiến), dai, mb, la (điều máy thấy lạ trong video), loi_dung (lần dựng lại vừa rồi hỏng), mat_so (có tệp video mà sổ không ghi gì)."""
    tm, f, lo = thu_muc(ma), tep_video(ma), lo_dang_dung()
    x = so_dung(ma, khung_doc())
    co = bool(x) and chung().bam_video(x) == b and f.is_file()
    ra['uoc'] = x.get('dai') if co else doc_json(tm / '_canh' / ma / 'canh.json', {}).get('giay_uoc')
    if co:
        ra.update(dai=x.get('dai'), mb=round(f.stat().st_size / 1e6), la=x.get('soat') or [])
    buoc = x.get('trang_thai') if x.get('bam') == b else None              # lần dựng gần nhất là của đúng bản này
    if ma in lo.get('ma', ()) and bool(lo.get('doc')) == khung_doc():
        if x.get('luc', '') < lo['luc']:                                   # lô vừa bấm, máy dựng chưa kịp ghi gì
            buoc = 'cho'
        if buoc in DANG_DUNG:
            return {**ra, 'buoc': 'dang_dung', 'dung': buoc, 'pct': x.get('pct') or 0 if buoc in ('giong', 'dung') else 0, 'chu': DANG_DUNG[buoc]}
    y = doc_json(tm / 'youtube.json', {}).get(ma) or {}
    if not f.is_file() and not khung_doc() and y.get('xoa') and y.get('bam') == b and not (y.get('kiem') or {}).get('mat'):
        return {**ra, 'buoc': 'da_dung', 'da_don': True, 'dai': y.get('dai'), 'mb': 0, 'chu': 'đã lên YouTube, đã dọn tệp trên máy'}
    if co:
        if buoc == 'hong':
            ra['loi'] = ra['loi_dung'] = f"Lần dựng lại vừa rồi chưa được: {x.get('loi')}. Video cũ vẫn còn."        # khoá riêng: loi còn chứa cả lỗi của lần AI viết lại, dựng lại không chữa được
        return {**ra, 'buoc': 'da_dung', 'chu': 'đã có video'}
    if buoc == 'hong':
        return {**ra, 'buoc': 'dung_hong', 'chu': 'dựng chưa được', 'loi': x.get('loi', '')}
    if not x and f.is_file():                                              # sổ hỏng ruột hay bị xoá: không biết video là của bản kịch bản nào, không tự tick để dựng đè
        return {**ra, 'buoc': 'da_duyet', 'mat_so': True, 'chu': 'có video nhưng mất sổ, Thầy mở xem còn đúng không'}
    return {**ra, 'buoc': 'da_duyet', 'chu': 'đã duyệt, dựng dở chưa xong' if buoc in (*DANG_DUNG, 'do') else 'đã duyệt, chưa dựng video'}


def tinh_trang_yt(ma: str, lo: dict) -> dict:
    """Clip trên YouTube (luôn nói về bản ngang, kể cả khi đang xem khung dọc). lo: lô đăng đang chạy, không có thì {}.
    tt: chua | cho | dang | do (đăng dở) | hong | da_len; san: tệp trên máy là video của đúng kịch bản Thầy đã duyệt, đăng được; moi: tệp trên máy khác bản đã đăng;
    duoc: đăng được, xét theo đã có video trên kênh hay chưa chứ không theo tt, để không bao giờ đăng trùng."""
    tm, vb = thu_muc(ma), doc_kich_ban(ma)
    x, d, f = doc_json(tm / 'youtube.json', {}).get(ma) or {}, so_dung(ma, False), tm / 'video' / f'{ma}.mp4'
    dd, b = doc_json(tm / 'duyet.json', {}).get(ma) or {}, bam_kich_ban(vb) if vb else ''
    st = f.stat() if f.is_file() else None
    tt = x.get('trang_thai') or ''
    if tt in ('cho', 'dang') and ma not in lo.get('ma', ()):                # máy tắt giữa chừng
        tt = 'do' if x.get('phien') else ''
    ra = {'tt': tt or ('da_len' if x.get('id') else 'chua'), 'pct': x.get('pct') or 0, 'loi': x.get('loi', ''), 'id': x.get('id', ''), 'ten': x.get('ten', ''), 'luc': x.get('luc', ''), 'kiem': x.get('kiem'),
          'xoa': x.get('xoa', ''), 'xoa_mb': x.get('xoa_mb', 0), 'cu': x.get('cu') or [], 'mb': round(st.st_size / 1e6) if st else 0, 'dai': d.get('dai') or x.get('dai'),
          'san': bool(st and b and not dd.get('bo') and chung().bam_video(d) == b == dd.get('bam')), 'moi': bool(st and x.get('id') and (st.st_size, st.st_mtime_ns) != (x.get('byte'), x.get('mtime')))}
    k = ra['kiem'] or {}
    ra['duoc'] = ra['san'] and ra['tt'] not in ('cho', 'dang') and bool(not ra['id'] or ra['moi'] or k.get('mat'))
    ra['don'] = bool(st and ra['id'] and not ra['moi'] and k and not k['loi'] and not k['cho'])
    return ra


def tinh_trang(ma: str, dang_viet=(), q=None) -> dict:
    """{'ma', 'ten', 'bai', 'buoc', 'chu', 'loi'}; buoc: chua_viet | dang_viet | viet_hong | cho_duyet | da_sua | da_duyet |
    dang_dung | dung_hong | da_dung | da_bo. None: kho không có mã này. dang_viet: các mã tiến trình viết đang làm."""
    q = q or cau(ma)
    if not q:
        return None
    tm, vb = thu_muc(ma), doc_kich_ban(ma)
    tv = doc_json(tm / 'trang_thai_viet.json', {}).get(ma) or {}
    ra = {'ma': ma, 'ten': ten_clip(q, vb), 'bai': bai_sgk.bai(ma[:7])['ten'], 'dang': q['dang'], 'nguon': q.get('nguon', ''), 'loi': ''}
    if ma in dang_viet and tv.get('trang_thai') not in ('xong', 'hong'):
        return {**ra, 'buoc': 'dang_viet', 'lai': vb is not None and tv.get('trang_thai') != 'chup', 'chu': {'viet': 'AI đang viết', 'soat': 'máy đang soát', 'sua': 'AI đang sửa chỗ máy soát thấy',
                                                   'giai_lai': 'AI khác đang giải lại', 'chup': 'đang chụp từng cảnh'}.get(tv.get('trang_thai'), 'chờ tới lượt')}
    if vb is None:
        if tv.get('trang_thai') == 'hong':
            return {**ra, 'buoc': 'viet_hong', 'chu': 'viết chưa được', 'loi': tv.get('loi', '')}
        return {**ra, 'buoc': 'chua_viet', 'chu': 'bị dừng giữa chừng, chưa viết xong' if tv else 'chưa viết kịch bản'}
    if tv.get('trang_thai') == 'hong' and tv.get('luc', '') >= time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time() - 86400)):
        ra.update(lai_hong=True, loi=f"Lần viết lại vừa rồi chưa được: {tv.get('loi', '')}. App giữ nguyên bản cũ.")
    elif tv.get('trang_thai') == 'xong' and tv.get('loi') and not (tm / '_canh' / ma / 'canh.json').is_file():
        ra['loi'] = tv['loi']                                              # lần chụp đầu tiên hỏng: nói lí do ngay, không đợi Thầy bấm Chụp lại
    d = doc_json(tm / 'duyet.json', {}).get(ma) or {}
    b = bam_kich_ban(vb)
    if d.get('bo'):
        return {**ra, 'buoc': 'da_bo', 'chu': 'Thầy đã bỏ clip này'}
    if d.get('bam') != b:
        return {**ra, 'buoc': 'da_sua', 'chu': 'đã sửa lời, cần duyệt lại'} if d.get('bam') else {**ra, 'buoc': 'cho_duyet', 'chu': 'chờ Thầy duyệt'}
    return _tinh_trang_dung(ma, ra, b)


# ── duyệt và sửa kịch bản ─────────────────────────────────────────
def la_loi_doc(dong: str) -> bool:
    d = dong.strip()
    return bool(d) and not d.startswith(('//', '[', '#', '$$'))


def tach_canh(vb: str) -> list:
    """Kịch bản → [{'tieu_de', 'cau': [{'dong': số dòng trong tệp (từ 1), 'chu'}]}], đúng thứ tự cảnh của VideoStudio."""
    canh = []
    for i, d in enumerate(vb.split('\n'), 1):            # đếm dòng như sua_loi_doc
        t = d.strip()
        if t.startswith(('# ', '## ')):
            canh.append({'tieu_de': t.lstrip('#').strip(), 'cau': []})
        elif la_loi_doc(d):
            if not canh:
                canh.append({'tieu_de': '', 'cau': []})
            canh[-1]['cau'].append({'dong': i, 'chu': t})
    return canh


def bam_hinh(vb: str) -> str:
    """Băm phần quyết định HÌNH (tiêu đề, thẻ, công thức), cùng cách tính với chung.py của clip_ai: sửa lời đọc thì hình vẫn đúng."""
    return hashlib.md5('\n'.join(x for x in map(str.strip, vb.splitlines()) if x.startswith(('#', '[', '$$'))).encode()).hexdigest()


def thay_kich_ban(ma: str, nhap: Path):
    """AI viết lại xong: cất bản cũ vào _cu/ rồi mới thay. viet.py gọi; AI hỏng giữa chừng thì không tới đây, bản cũ và dấu duyệt còn nguyên.
    Không đụng duyet.json (tiến trình khác có thể đang ghi): dấu duyệt gắn băm của bản cũ nên tự hết hiệu lực."""
    with _KHOA:
        vb = doc_kich_ban(ma)
        if vb is not None:
            _luu_ban_cu(ma, vb)
        ghi_tep(thu_muc(ma) / f'{ma}.txt', Path(nhap).read_text(encoding='utf-8'))
        Path(nhap).unlink()


def _ban_truoc(ma: str):
    """Bản gần nhất trong _cu/ khác bản đang dùng, hoặc None."""
    vb, d = doc_kich_ban(ma), thu_muc(ma) / '_cu'
    return next((x for x in (f.read_text(encoding='utf-8') for f in sorted(d.glob(f'{ma}_*.txt'), reverse=True)) if x != vb), None) if d.is_dir() else None


def lay_ban_truoc(ma: str, bam_cu: str) -> str:
    """Quay về bản trước; bản đang dùng được cất lại, bấm lần nữa là đổi về."""
    cu = _ban_truoc(ma)
    if cu is None:
        raise ValueError('Clip này chưa có bản nào trước đó')
    return luu_kich_ban(ma, cu, bam_cu)


def _luu_ban_cu(ma: str, vb: str):
    d, luc = thu_muc(ma) / '_cu', time.time()
    while (f := d / f"{ma}_{time.strftime('%Y%m%d_%H%M%S', time.localtime(luc))}.txt").exists():          # sửa hai lần trong một giây: không đè nhau
        luc += 1
    ghi_tep(f, vb)
    cu = sorted(d.glob(f'{ma}_*.txt'))
    for f in cu[1:-15]:                               # giữ bản AI viết đầu tiên và 15 bản gần nhất
        f.unlink(missing_ok=True)


def luu_kich_ban(ma: str, moi: str, bam_cu: str) -> str:
    """Ghi bản sửa của Thầy. bam_cu: bản Thầy đang xem lúc sửa; tệp đã khác thì từ chối, không đè."""
    with _KHOA:
        vb = doc_kich_ban(ma)
        if vb is None:
            raise ValueError('Clip này chưa có kịch bản')
        if bam_kich_ban(vb) != bam_cu:
            raise ValueError('Kịch bản vừa được đổi ở chỗ khác, Thầy mở lại clip này rồi sửa')
        moi = '\n'.join(x.rstrip() for x in moi.replace('\ufeff', '').splitlines()).strip() + '\n'
        if moi != vb:
            _luu_ban_cu(ma, vb)
            ghi_tep(thu_muc(ma) / f'{ma}.txt', moi)
        return bam_kich_ban(moi)


def sua_loi_doc(ma: str, dong: int, chu: str, bam_cu: str, cu: str = None) -> str:
    """Sửa MỘT câu đọc theo số dòng; để trống là bỏ câu đó. cu: câu đang hiện trên màn hình, khác câu ở dòng ấy trong tệp thì từ chối, không đè nhầm câu."""
    vb = doc_kich_ban(ma) or ''
    ds = vb.split('\n')
    if bam_kich_ban(vb) != bam_cu or not 1 <= dong <= len(ds) or not la_loi_doc(ds[dong - 1]) or cu is not None and cu.split() != ds[dong - 1].split():
        raise ValueError('Kịch bản vừa được đổi ở chỗ khác, Thầy mở lại clip này rồi sửa')
    chu = re.sub(r'\s+', ' ', chu or '').strip()
    if chu and not la_loi_doc(chu):
        raise ValueError('Câu đọc không được bắt đầu bằng [ # // hay $$')
    if chu:
        ds[dong - 1] = chu
    else:
        del ds[dong - 1]
    return luu_kich_ban(ma, '\n'.join(ds), bam_cu)


def duyet(ma: str, bam_xem: str, bo: bool = False) -> dict:
    """Thầy duyệt (hoặc bỏ) đúng bản đang xem. Kịch bản app chưa đọc được thì không cho duyệt."""
    with _KHOA:
        vb = doc_kich_ban(ma)
        if vb is None or bam_kich_ban(vb) != bam_xem:
            raise ValueError('Kịch bản đã khác bản Thầy đang xem, Thầy mở lại clip này rồi duyệt')
        tm = thu_muc(ma)
        if not bo:
            s = doc_soat(ma)
            if s.get('bam') != bam_xem:
                raise ValueError('Máy chưa soát xong bản này, Thầy đợi vài giây')
            if s.get('hong'):
                raise ValueError('Kịch bản sai cú pháp, app chưa đọc được: ' + (s.get('loi') or [''])[0])
        d = doc_json(tm / 'duyet.json', {})
        d[ma] = {'bo': True, 'luc': time.strftime('%Y-%m-%d %H:%M')} if bo else {'bam': bam_xem, 'luc': time.strftime('%Y-%m-%d %H:%M')}
        ghi_json(tm / 'duyet.json', d)
        return d[ma]


def bo_duyet(ma: str):
    with _KHOA:
        tm = thu_muc(ma)
        d = doc_json(tm / 'duyet.json', {})
        if d.pop(ma, None) is not None:
            ghi_json(tm / 'duyet.json', d)


def doc_soat(ma: str) -> dict:
    return doc_json(thu_muc(ma) / '_soat' / f'{ma}.json', {})


def ghi_soat(ma: str, bam_vb: str, kq: dict) -> dict:
    x = {'bam': bam_vb, 'loi': kq.get('loi') or [], 'tin': kq.get('tin') or {}, 'hong': not kq.get('tin')}
    ghi_json(thu_muc(ma) / '_soat' / f'{ma}.json', x)
    return x


def ket_qua_viet(ma: str) -> dict:
    """Kết quả lần viết gần nhất của clip trong nhật ký (đáp án ba bên, điều AI nhắc)."""
    ra = {}
    for lan in doc_json(thu_muc(ma) / 'nhat_ky_viet.json', []):
        for c in lan.get('cau') or []:
            if c.get('ma') == ma and 'kich_ban' in c:
                ra = c
    return ra


def so_dap_an(dang: str, *ds):
    """Các đáp án (phiếu, kịch bản, AI giải lại) có như nhau không: True | False | 'gan' (chỉ hơn kém nhau ở chỗ làm tròn, Thầy nhìn lại) | None (chưa đủ hai bên)."""
    ds = [x for x in ds if (x or '').strip()]
    if len(ds) < 2:
        return None
    return chung().so_khop(dang, *ds) or ('gan' if chung().so_khop(dang, *ds, tran=1) else False)


def gia_mot_cau() -> float:
    """Tiền AI trung bình một kịch bản, theo nhật ký của kho."""
    ds = [c for f in (kho().glob('L1*/nhat_ky_viet.json') if kho().is_dir() else []) for lan in doc_json(f, []) for c in lan.get('cau') or [] if c.get('usd')]
    n = sum('kich_ban' in c for c in ds)
    return round(sum(c['usd'] for c in ds) / n, 3) if n >= 3 else USD_MOT_CAU

