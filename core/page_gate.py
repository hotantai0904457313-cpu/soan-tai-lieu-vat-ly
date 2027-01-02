# -*- coding: utf-8 -*-
r"""CỔNG CHẤT LƯỢNG cho PDF→Word (17/12/2026) — hàm thuần, test được không cần AI.

Vì sao có file này: mọi quy tắc trước đây sửa chữ SAU KHI AI đã đọc đúng trang, không
chỗ nào kiểm tra "trang này đọc có ra hồn không". Tháng 12/2026 gemini-3-flash bắt đầu
CHÉP LẠI LỜI DẶN trước câu trả lời (≈ 40 % số trang); bộ tách JSON bắt nhầm, trang đọc
ĐÚNG bị vứt đi, thay bằng bản ODL bẹp công thức — mà app vẫn báo "Hoàn tất".

Ba chốt, theo thứ tự:
  1. strip_echo / page_payload  — lấy đúng phần trả lời, chịu mọi kiểu "bọc" thừa.
     Không lấy được → MalformedReply (đọc lại), KHÔNG BAO GIỜ trả chữ thô vào tài liệu.
  2. page_defects(md)           — trang còn dấu hiệu hỏng (JSON thô, công thức bẹp, LaTeX
     vỡ…) → đọc lại bằng cách khác; hết cách → chèn ảnh trang gốc + báo đích danh.
  3. math_problems / doc_problems — soát lần cuối mọi công thức của file Word vừa dựng,
     báo lên giao diện. soat_word.py dùng chung đúng các quy tắc này.
"""
from core.chu_viet import nfc
import html
import json
import re

# ── 1. Lấy phần trả lời thật của AI ──────────────────────────────────────────


class MalformedReply(RuntimeError):
    """AI có trả lời nhưng không đúng dạng, không tách được nội dung trang."""


_ECHO_BLOCK_RE = re.compile(r'\A\s*<(USER_REQUEST|user_request|SYSTEM|INSTRUCTIONS?)>[\s\S]*?</\1>\s*')
_ECHO_LINE_RE = re.compile(
    r'\A\s*(?:</?(?:USER_REQUEST|user_request|IMAGE|image)>|'
    r'<(IMAGE|image)>[^<\n]*</\1>|'
    r'!?\[?[^\s\[\]{}"]{0,40}(?:input_file|image)_?\d*\.(?:png|jpe?g|webp)\]?(?:\([^)\n]*\))?)[ \t]*(?:\n|\Z)',
    re.IGNORECASE)


def strip_echo(text: str, prompt: str = '') -> str:
    """Bỏ phần AI chép lại yêu cầu (khối <USER_REQUEST>, tên file ảnh, cả lời dặn)
    đứng TRƯỚC câu trả lời. Không có gì để bỏ → trả nguyên văn."""
    s = text or ''
    s0 = None
    while s != s0:
        s0 = s
        s = _ECHO_BLOCK_RE.sub('', s)
        s = _ECHO_LINE_RE.sub('', s)
    # Chép lại lời dặn mà không đóng thẻ: cắt sau dòng cuối lời dặn — CHỈ khi dòng đầu lời
    # dặn cũng có mặt phía trước (dòng cuối có thể là chữ của chính trang đề)
    long = [ln.strip() for ln in (prompt or '').splitlines() if len(ln.strip()) >= 20]
    if long:
        head, tail = s.find(long[0]), long[-1]
        k = s.find(tail, head + 1) if 0 <= head < 200 else -1
        if k > head >= 0 and s[k + len(tail):].strip():
            s = re.sub(r'\A\s*</?\w+>\s*', '', s[k + len(tail):])
    return s.strip() if s != (text or '') else (text or '')


_LATEX_B = (r'(?:text|times|tanh|tan|tau|theta|triangle|to|frac|forall|'
            r'nu|nabla|neq|ne|notin|not|rho|rightarrow|right|'
            r'beta|bar|boxed|binom|upsilon|underbrace|underline)')


def _repair(s: str) -> str:
    s = re.sub(r'(?<!\\)((?:\\\\)*)\\(?!["\\/bfnrtu])', r'\1\\\\', s)
    return re.sub(r'(?<!\\)((?:\\\\)*)\\(?=' + _LATEX_B + r'(?![a-z]))', r'\1\\\\', s)


_OBJ_START_RE = re.compile(r'\{\s*[“"](?:markdown|figures)[”"]\s*:')
_MD_FIELD_RE = re.compile(
    r'[“"]markdown[”"]\s*:\s*"([\s\S]*?)"\s*(?:,\s*"figures"\s*:|\}\s*(?:```)?\s*\Z)')


def page_payload(raw: str, prompt: str = ''):
    """(markdown, figures) của một trang. Nhận: JSON trần, bọc ```json, có lời dặn /
    tên file ảnh chép lại ở trước, LaTeX một dấu \\, JSON hỏng nhưng còn trường markdown,
    hoặc Markdown thuần. Không tách được → MalformedReply."""
    s = strip_echo(raw, prompt)
    starts = [m.start() for m in _OBJ_START_RE.finditer(s)]
    best = None
    for k, a in enumerate(starts):
        chunk = s[a:starts[k + 1] if k + 1 < len(starts) else len(s)]
        end = chunk.rfind('}')
        data = None
        if end > 0:
            for cand in (chunk[:end + 1], _repair(chunk[:end + 1])):
                try:
                    data = json.loads(cand, strict=False)
                    break
                except Exception:
                    try:        # có chữ thừa SAU khối JSON
                        data = json.JSONDecoder(strict=False).raw_decode(cand)[0]
                        break
                    except Exception:
                        data = None
        if not isinstance(data, dict) or not isinstance(data.get('markdown'), str):
            m = _MD_FIELD_RE.search(chunk)
            if not m:
                continue
            data = {'markdown': (m.group(1).replace('\\\\', '\x00').replace('\\n', '\n')
                                 .replace('\\"', '"').replace('\x00', '\\')),
                    'figures': []}
            fm = re.search(r'"figures"\s*:\s*(\[[\s\S]*\])', chunk)
            if fm:
                try:
                    data['figures'] = json.loads(fm.group(1), strict=False)
                except Exception:
                    pass
        md = data['markdown']
        if md.strip() in ('', '...', '…') and best is not None:
            continue
        if md.strip() in ('...', '…'):          # ví dụ mẫu trong lời dặn
            continue
        best = (md, data.get('figures') or [])
    if best is None:
        if starts or re.search(r'[“"]markdown[”"]\s*:', s) or s.lstrip().startswith('{'):
            raise MalformedReply('AI trả kết quả sai dạng (JSON hỏng)')
        # Model trả thẳng Markdown (không JSON), có thể bọc ```markdown … ```
        m = re.match(r'\s*```\w*[ \t]*\n([\s\S]+?)\n?```\s*\Z', s)
        best = ((m.group(1) if m else s), [])
    md, figures = best
    return _unescape(md), [f for f in figures if isinstance(f, dict)]


def _unescape(md: str) -> str:
    """Chuỗi bị thoát ký tự HAI lần: '\\n' nguyên chữ thay cho xuống dòng, '\\\\text'."""
    if md.count('\\n') >= 3 and md.count('\n') <= 2:
        md = re.sub(r'\\n(?=\\n|[^a-z]|$)', '\n', md)
    if '\\begin' not in md:
        md = re.sub(r'\\\\(?=[A-Za-z]{2,})', r'\\', md)
    return md


# ── 2. Trang có dấu hiệu hỏng không? ─────────────────────────────────────────

_SPAN = r'\$[^$\n]+\$'


class _JunkDisplay:
    """Khối $$…$$ RỖNG, chỉ có con số / dấu câu, hoặc mở bằng thêm một dấu $ ("$$ $$",
    "$$ 1,5 $$", "$$$x$$"). Ghép cặp $$ từ trái sang rồi mới xét RUỘT từng khối: hai công
    thức đứng liền nhau trên một dòng "$$u = …(3.5.3)$$ $$i = …(3.5.4)$$" KHÔNG phải rác.
    (Trước 20/12/2026 dò bằng regex "$$ rồi $$": báo oan đúng kiểu đó → trang đọc tốt bị
    đọc lại bằng mọi model, 1 trang mất 11 phút, và Thầy nhận cảnh báo sai.)"""
    _EMPTY = re.compile(r'[\d.,;:\s]*')

    @classmethod
    def search(cls, text):
        parts = (text or '').split('$$')
        bodies = parts[1::2]
        if len(parts) % 2 == 0:          # số $$ lẻ: khối cuối chưa đóng — luật khác lo
            bodies = bodies[:-1]
        return any(cls._EMPTY.fullmatch(b) or b.lstrip().startswith('$') for b in bodies)


class _DollarInDisplay:
    """Dấu $ đơn nằm TRONG một khối $$…$$ ("$$\\begin{aligned} u &= $U_0…$ \\end{aligned}$$"):
    bước chuẩn hoá theo dòng chèn $ vào giữa khối nhiều dòng — AIOMT / VPT không dịch được."""

    @staticmethod
    def search(text):
        parts = (text or '').split('$$')
        bodies = parts[1::2]
        if len(parts) % 2 == 0:
            bodies = bodies[:-1]
        return any(re.search(r'(?<!\\)\$', b) for b in bodies)


class _StrayDollar:
    """Còn dấu $ sau khi ghép cặp từ trái sang ("…= 1,5T$$$", "$$v = 5 m/s va $t$"). Số dấu
    vẫn CHẴN nên luật "số dấu $ lẻ" không thấy, mà AIOMT dịch lệch mọi công thức phía sau
    (25/12/2026). Hai công thức kề nhau "$a$$b$" và khối "$$…$$" không bị báo."""
    _PAIRS = re.compile(r'\$\$[^$]+\$\$|\$[^$\n]+\$')

    @classmethod
    def search(cls, text):
        text = (text or '').replace('\\$', ' ')
        return text.count('$') % 2 == 0 and '$' in cls._PAIRS.sub(' ', text)


_PAGE_RULES = [
    ('JSON / lời dặn của AI lọt vào bài', re.compile(
        r'[“"](?:markdown|figures|bbox)[”"]\s*:|</?USER_REQUEST|input_file_\d|'
        r'Trả về JSON THUẦN|QUY TẮC cho markdown', re.IGNORECASE)),
    ('ký tự "\\n" nguyên chữ', re.compile(r'\\n(?:\\n|\*\*|[A-ZĐ]\.|C[âa]u )')),
    ('ký hiệu phông hỏng', re.compile('[\ue000-\uf8ff]')),
    # ODL gặp phông lạ: "ộ t s ợ i d â y", "l c c ă n g" (chữ rời từng ký tự, rụng chữ)
    ('chữ bị tách rời trong từ', re.compile(r'(?:(?<![^\s])[^\W\d_] ){7,}')),
    ('khối $$ rác', _JunkDisplay),
]
# Công thức BẸP: phân số / mũ / chỉ số rơi thành con số đứng rời cạnh ký hiệu. Xét trên dòng
# đã thay mỗi $…$ bằng MỘT ký tự (§ = chỉ 1–2 ký hiệu trơ như $\omega$, ¤ = công thức trọn
# vẹn, số trơ $3$ → 3) — dò thẳng trên chữ có $ thì hay ghép nhầm dấu $ đóng với $ mở kế.
_FLAT_RULES = [
    re.compile(r'=\s*\d \d [A-Za-z§]'),                                   # W = 1 2 m …
    re.compile(r'§ \d(?!\d|[.,]\d)(?= ?(?:§|[=+−-]|\.\s*$|[a-zA-Z](?![A-Za-zÀ-ỹ])))'),  # § 2 § · § 2 =
    re.compile(r'(?<![\wÀ-ỹ§¤])[A-Za-z] \d(?= ?[=+−] ?\S|\s*\.\s*$)'),     # v 2 = … · "đến t 3 ."
    re.compile(r'[A-Za-z§0-9] ?=\s*(?:[.;]\s*)?$'),                       # "T § = ." mất vế phải
    re.compile(r'^\W*(?:[A-D][.)]\W*)?(?:[A-Za-z0-9§] ){3,}[A-Za-z0-9§=.]'),  # "1 g f . 2"
    re.compile(r'(?:cos|sin|tan)\s*\(?\s*\d*\s*§ ?[A-Za-z]?(?=\s*[+−)-]|\s*$)'),  # cos(§ t+§)
    re.compile(r'\(\s*\)\s*[A-Za-z]'),                                   # "( ) x Acos …"
    re.compile(r'(?<![\wÀ-ỹ])(?:m|cm|km) ?/ ?s \d\s*[.,]?\s*$'),          # –0,5 cm/s 2 .
    re.compile(r'(?:^|[\s(])[A-Za-z] ?= ?[A-Z]?(?:cos|sin)\s*\('),        # x=Acos( ngoài $
]
_LONE_RE = re.compile(r'\s*(?:\\[A-Za-z]+|[A-Za-z])(?:\s*(?:\\[A-Za-z]+|[A-Za-z]))?\s*')


def _tokenize(line: str) -> str:
    def _t(m):
        e = m.group(0).strip('$')
        if re.fullmatch(r'[\d.,\s]+', e):
            return e
        return '§' if _LONE_RE.fullmatch(e) else '¤'
    return re.sub(_SPAN, _t, line).replace('**', '')


def flat_math(md: str) -> list:
    """Các dòng có công thức bẹp (dấu hiệu của đọc bằng lớp chữ / ODL)."""
    out = []
    for ln in (md or '').splitlines():
        if ln.lstrip().startswith(('|', '![', '<!--')):
            continue
        t = _tokenize(ln)
        if any(r.search(t) for r in _FLAT_RULES):
            out.append(ln.strip())
    return out


def page_defects(md: str) -> list:
    """Lý do (tiếng Việt) khiến bản đọc một trang KHÔNG được đưa vào Word; [] = đạt."""
    md = re.sub(r'[ \t\u00a0]{2,}', ' ', md or '')    # "C I   C I" (ODL) cũng là chữ rời
    why = [name for name, rx in _PAGE_RULES if rx.search(md)]
    if len(flat_math(md)) >= 2:
        why.append('công thức bị bẹp')
    try:            # xét đúng thứ SẼ vào Word (sau chuẩn hoá), không phải bản thô
        from core.latex_normalize import prepare_word_math
        bad = math_problems(prepare_word_math(md or ''))
    except Exception:
        bad = math_problems(md)
    if len(bad) >= 3:
        why.append('nhiều công thức LaTeX vỡ')
    return why


_WORD_RE = re.compile(r'[^\W\d_]{2,}')


def coverage(md: str, page_text: str) -> float:
    """Tỉ lệ từ của lớp chữ PDF có mặt trong bản đọc (1.0 khi trang quá ít chữ).
    Bắt trường hợp AI bỏ dở nửa trang mà không báo."""
    from collections import Counter
    want = Counter(w.lower() for w in _WORD_RE.findall(nfc(page_text)))
    n = sum(want.values())
    if n < 60:
        return 1.0
    have = Counter(w.lower() for w in _WORD_RE.findall(nfc(md)))
    return sum(min(c, have[w]) for w, c in want.items()) / n


# ── 3. Soát công thức (dùng cho trang, cho file Word, cho soat_word.py) ──────

# Lệnh LaTeX mà VPT (MathJax 2) / AIOMT hiểu và app có thể sinh ra
_KNOWN = set('''
alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa lambda mu nu xi
pi varpi rho varrho sigma varsigma tau upsilon phi varphi chi psi omega Gamma Delta Theta Lambda
Xi Pi Sigma Upsilon Phi Psi Omega frac dfrac tfrac sqrt vec overrightarrow overleftarrow bar
overline underline hat widehat tilde widetilde dot ddot text mathrm mathbf mathit mathcal mathbb
mathsf boldsymbol bf rm it cos sin tan cot sec csc arccos arcsin arctan cosh sinh tanh log ln lg
exp max min lim sup inf det gcd times div pm mp cdot cdots ldots dots vdots ddots ast star circ
bullet le leq ge geq ne neq approx equiv sim simeq cong propto ll gg leqslant geqslant in notin
ni subset supset subseteq supseteq cup cap emptyset varnothing forall exists nexists to gets
rightarrow leftarrow leftrightarrow Rightarrow Leftarrow Leftrightarrow longrightarrow
longleftarrow Longrightarrow Longleftrightarrow implies iff uparrow downarrow updownarrow
rightleftharpoons xrightarrow xleftarrow mapsto infty int oint iint sum prod partial nabla hbar
ell Re Im angle measuredangle triangle perp bot parallel mid nmid degree prime left right big Big
bigg Bigg bigl bigr Bigl Bigr langle rangle lfloor rfloor lceil rceil lvert rvert lVert rVert
vert Vert quad qquad underbrace overbrace underset overset stackrel binom begin end hline not
displaystyle textstyle limits nolimits operatorname wedge vee neg oplus otimes odot therefore
because square Box blacksquare checkmark lbrace rbrace backslash space enspace thinspace
aligned cases array matrix pmatrix phantom hspace cancel boxed substack diamondsuit heartsuit
clubsuit spadesuit diamond bigstar blacktriangle circledast setminus colon pmod bmod
frown smile mathring
'''.split())
_CMD_RE = re.compile(r'\\([A-Za-z]+)')
_VN_CHAR_RE = re.compile(r'[à-ỹÀ-ỸđĐăĂơƠưƯ]')
_SPAN_RE = re.compile(r'\$\$([^$]+)\$\$|\$([^$\n]+)\$')


def span_problem(e: str) -> str:
    """Lý do công thức e (không kèm dấu $) sẽ hỏng khi chuyển bằng VPT/AIOMT; '' = ổn."""
    x = re.sub(r'\\[{}\\]', '', e)
    depth = 0
    for ch in x:
        depth += (ch == '{') - (ch == '}')
        if depth < 0:
            break
    if depth:
        return 'ngoặc {} không đủ cặp'
    for c in _CMD_RE.findall(e):
        if c not in _KNOWN:
            return f'lệnh lạ \\{c}'
    if len(re.findall(r'\\left(?![a-zA-Z])', e)) != len(re.findall(r'\\right(?![a-zA-Z])', e)):
        return '\\left và \\right không đủ cặp'
    if _VN_CHAR_RE.search(e):
        return 'chữ có dấu trong công thức'
    if re.search(r'\\text\{\s*\}', e):
        return '\\text{} rỗng (VPT vẽ ô đen)'
    if re.search(r'\\(?:frac|sqrt|vec)\s*(?:$|[=+,;)])|\\(?:sqrt|vec)\{\s*\}|\\frac\{[^{}]*\}\s*(?:$|[=+,;)])', e):
        return 'lệnh thiếu nội dung'
    if re.search(r'[\^_]\s*(?:$|[\^_=)])|_\s*\+|\^\s+\+|\^\s*(?:\{[^{}]*\}|\w)\s*\^',
                 re.sub(r'\^[+-](?=\s*(?:$|[\s,;.)}=+\-]|\\))', '^{s}', e.replace("'", ''))):
        return 'mũ / chỉ số hỏng'
    if re.search('[“”‘’…\ue000-\uf8ff⁰-⁹₀-₉]', e):
        return 'ký tự lạ trong công thức'
    return ''


def math_problems(text: str) -> list:
    """[(công thức, lý do)] của mọi $…$ có vấn đề."""
    out = []
    for m in _SPAN_RE.finditer(text or ''):
        e = m.group(1) or m.group(2)
        why = span_problem(e)
        if why:
            out.append((e, why))
    return out


_Q_RE = re.compile(r'^\s*((?:Câu|Bài|Ví dụ)\s*\d+(?:\.\d+)?)', re.IGNORECASE)


_VN = 'A-Za-zÀ-Ỹà-ỹ'
# Bất biến B1–B5 của CLAUDE.md 15.10 — soat_word.py dùng CHUNG danh sách này
_WORD_RULES = [
    ('mũ của đơn vị tách rời', re.compile(r'm ?/ ?s\}?\$? 2(?![0-9%s])|m ?/ ?s2(?![0-9])' % _VN)),
    ('công thức bị bẹp', re.compile(
        r'(?<![%s0-9])\d [a-z] \d(?![0-9])|2 g 10|(?<![%s])gt 2(?![0-9])' % (_VN, _VN))),
    ('chữ quảng bá của trang nguồn', re.compile(r'TAILIEUONTHI|🌐')),
    ('dấu ** hoặc | thừa', re.compile(r'\*\*|^\s*\|.*\|\s*$')),
    ('dấu $ lọt trong khối $$', _DollarInDisplay),
    ('dấu $ thừa', _StrayDollar),
    # AI đọc "NBScos(ωt)" thành "NBSC\text{os}", viết \text{cos} thay \cos (20/12/2026)
    ('tên hàm lượng giác viết sai', re.compile(
        r'\\(?:text|mathrm)\{(?:os|[Cc]os|[Ss]in|[Cc]ot)\}|(?<![0-9])\\(?:text|mathrm)\{[Tt]an\}')),
]
_PAIR_RE = re.compile(r'(?<![%s0-9_^{\\])([A-Za-z]) ([0-9])(?![0-9%s]|[.,][0-9])' % (_VN, _VN))
_KEY_LINE_RE = re.compile(r'(?:\d+\s*[.\-:]?\s*[A-D]\b\W*){3,}')       # "1.B 2.D 3.C" bảng đáp án


def _flat_pairs(t: str) -> bool:
    """Cùng một chữ mang ≥ 2 chỉ số rời ("t 1 … t 2") = chỉ số nằm ngang hàng."""
    seen = {}
    for m in _PAIR_RE.finditer(_KEY_LINE_RE.sub(' ', t)):
        seen.setdefault(m.group(1), set()).add(m.group(2))
    return any(len(v) >= 2 for v in seen.values())


def balance_bold(md: str) -> str:
    """Dòng có số dấu ** LẺ ("a.** Để xe…" — AI rơi dấu mở) → vá nhãn ý, còn lại bỏ dấu lẻ."""
    out = []
    for ln in md.split('\n'):
        if ln.count('**') % 2:
            fixed = re.sub(r'^([ \t]*)(\(?[A-Da-d][.)]|(?:Câu|Bài)[ \t]+\d+[.:])\*\*', r'\1**\2**', ln)
            if fixed == ln:
                i = ln.rfind('**')
                fixed = ln[:i] + ln[i + 2:]
            ln = fixed
        out.append(ln)
    return '\n'.join(out)


def doc_problems(paras: list) -> list:
    """Soát các đoạn của file Word → [(vị trí 'Câu n', lý do, đoạn trích)]."""
    out, where = [], 'Đầu đề'
    for t in paras:
        m = _Q_RE.match(t or '')
        if m:
            where = m.group(1)
        why = [name for name, rx in _PAGE_RULES if rx.search(t)]
        if flat_math(t):
            why.append('công thức bị bẹp')
        why += [name for name, rx in _WORD_RULES if name not in why and rx.search(t)]
        if _flat_pairs(t):
            why.append('chỉ số nằm ngang hàng')
        if t.count('$') % 2:
            why.append('số dấu $ lẻ')
        why += [w for _, w in math_problems(t)][:2]
        for w in why:
            out.append((where, w, t.strip()[:140]))
    return out


# ── Bảo vệ công thức khi qua Pandoc ──────────────────────────────────────────

_PUNCT_RE = re.compile(r'[!-/:-@\[-`{-~]')


def protect_math(md: str) -> str:
    r"""Thoát MỌI dấu ASCII trong $…$ để Pandoc (chạy -tex_math_dollars) trả lại y nguyên.
    Trước 17/12/2026 chỉ thoát '\' → Pandoc hiểu '^2A^' là chữ nhỏ phía trên và nuốt '^':
    $\omega^2A^2$ → $\omega2A2$, $v_0^2.v^2$ → $v_02.v2$; "V'" → "V’"; '*…*' mất dấu.
    Ngoài công thức: dấu chú "(*)", "(**)" của lời giải bị hiểu là chữ nghiêng và mất dấu *."""
    md = re.sub(r'(?<=\()(\*{1,4})(?=\))', lambda m: '\\*' * len(m.group(1)), md)
    return re.sub(_SPAN, lambda m: '\\$' + _PUNCT_RE.sub(lambda c: '\\' + c.group(0),
                                                       m.group(0)[1:-1]) + '\\$', md)


# ── Đối chiếu SỐ LIỆU từng câu với lớp chữ của PDF ───────────────────────────
# AI có thể viết công thức rất đẹp mà SAI ĐỀ (rơi một số mũ: ω²x² → ωx², 17/12/2026). Lớp
# chữ PDF tuy bẹp nhưng không thiếu chữ số nào → đếm chữ số trong từng câu để đối chiếu.

_Q_SPLIT_RE = re.compile(r'(?m)^[ \t>*#]*(C[âa]u|B[àa]i|V[íi]\s*d[ụu])[ \t]*(\d{1,3})\b')
_FOLD = {ord(c): str(i) for t in ('₀₁₂₃₄₅₆₇₈₉', '⁰¹²³⁴⁵⁶⁷⁸⁹') for i, c in enumerate(t)}
for _b in (0x1D7CE, 0x1D7D8, 0x1D7E2, 0x1D7EC, 0x1D7F6):        # chữ số Toán học Unicode
    _FOLD.update({_b + i: str(i) for i in range(10)})


def _blocks(text: str) -> list:
    ms = list(_Q_SPLIT_RE.finditer(text))
    return [((m.group(1)[0].upper(), int(m.group(2))),
             text[m.end():ms[k + 1].start() if k + 1 < len(ms) else len(text)])
            for k, m in enumerate(ms)]


def docx_texts(path) -> tuple:
    """(các đoạn văn, các ô bảng) của file Word — công thức trong bảng cũng phải soát."""
    import docx
    d = docx.Document(str(path))
    seen, cells = set(), []
    for t in d.tables:
        for row in t.rows:
            for c in row.cells:
                if c._tc not in seen:
                    seen.add(c._tc)
                    cells += [p.text for p in c.paragraphs]
    return [p.text for p in d.paragraphs], cells


def words_lost(md: str, texts: list) -> list:
    """Từ có trong bản đọc mà file Word không còn (Pandoc nuốt mất) — lưới bắt mọi kiểu
    mất chữ, kể cả kiểu chưa từng gặp."""
    from collections import Counter
    md = re.sub(r'!\[[^\]]*\]\((?:<[^>\n]*>|[^)\n]*)\)(?:\{[^}\n]*\})?|\]\([^)\n]*\)|<!--.*?-->|<[^>\n]+>', ' ',
                html.unescape(nfc(md)))
    have = Counter(_WORD_RE.findall(nfc(' '.join(texts))))
    return list((Counter(_WORD_RE.findall(md)) - have).elements())


def number_gaps(md: str, page_text: str) -> list:
    """Các câu mà bản đọc THIẾU chữ số so với lớp chữ PDF: [(số câu, 'thiếu 2,2')].
    Chỉ xét câu có mặt đúng một lần ở cả hai bên, bỏ câu cuối trang (dính chân trang),
    câu có hình/bảng (số nằm trong hình) và câu chênh quá nhiều (lớp chữ xếp lẫn câu)."""
    from collections import Counter
    text = nfc(page_text).translate(_FOLD)
    md = re.sub(r'!\[[^\]]*\]\([^)]*\)|<!--.*?-->', ' ', nfc(md).translate(_FOLD))
    a, b = _blocks(text), _blocks(md)
    ca, cb = Counter(k for k, _ in a), Counter(k for k, _ in b)
    mdb, out = dict(b), []
    for key, t in a[:-1]:
        if ca[key] != 1 or cb[key] != 1 or '{{FIGURE' in mdb[key]:
            continue
        miss = Counter(re.findall(r'\d', t)) - Counter(re.findall(r'\d', mdb[key]))
        # lớp chữ ghi dấu độ thành số 0: "900" = 90°
        miss -= Counter({'0': len(re.findall(r'\\circ|°', mdb[key]))})
        # AI sửa đúng "cách 0 một khoảng" → "cách O": không phải thiếu số
        miss -= Counter({'0': max(0, len(re.findall(r'\bO\b', mdb[key])) - len(re.findall(r'\bO\b', t)))})
        n = sum(miss.values())
        if n and n <= 6:
            out.append((key[1], 'thiếu chữ số ' + ', '.join(sorted(miss.elements()))))
    return out
