"""
core/latex_normalize.py — Chuẩn hoá LaTeX + chuyển ký hiệu Unicode Vật lý sang
LaTeX $...$ trong văn bản trước khi xuất Word.

- normalize_latex(): sửa lỗi cú pháp $...$ (delimiter, khoảng trắng, $ lẻ...).
- unicode_to_latex(): chuyển ký hiệu Unicode (vectơ F⃗, nhiệt độ °C, chỉ số v₀,
  số mũ x², chữ Hy Lạp α β, ký hiệu × ÷ ±...) thành LaTeX $...$ để công cụ
  LaTeX trên Word tự chuyển. KHÔNG tạo Equation OMML — chỉ ra text $...$.

Thuần regex/mapping, offline, không gọi AI.
"""
import re
import unicodedata

# $...$ inline (non-greedy, không chứa $ bên trong)
MATH_INLINE_RE = re.compile(r'(?<!\$)\$(?!\$)([^$\n]+?)(?<!\$)\$(?!\$)')
# $$...$$ display — cho phép nhiều dòng nhưng KHÔNG vắt qua dòng trống hay qua
# dòng phương án "A. …" (một $$ lẻ ở đề từng ghép cặp với $$ trong phương án
# rồi gộp cả khối đề + phương án thành 1 dòng)
MATH_DISPLAY_RE = re.compile(
    r'\$\$((?:(?!\n[ \t]*\n)(?!\n[ \t]*\**[A-Da-d][.)][ \t]).)+?)\$\$', re.DOTALL)


def _strip_markdown_inside(expr: str) -> str:
    """Bỏ **đậm** / *nghiêng* lọt vào trong công thức."""
    expr = re.sub(r'\*\*([^*]+?)\*\*', r'\1', expr)
    expr = re.sub(r'(?<!\*)\*(?!\*)([^*]+?)(?<!\*)\*(?!\*)', r'\1', expr)
    return expr


def _clean_expr(expr: str) -> str:
    """Làm sạch nội dung 1 biểu thức (phần giữa các dấu $)."""
    # Gộp xuống dòng thành khoảng trắng (inline math không nên có \n)
    expr = re.sub(r'\s*\n\s*', ' ', expr)
    expr = _strip_markdown_inside(expr)
    # Bỏ khoảng trắng thừa đầu/cuối
    expr = expr.strip()
    # Gộp nhiều khoảng trắng
    expr = re.sub(r'[ \t]{2,}', ' ', expr)
    return expr


_VN_DIACRITIC = re.compile(
    r'[àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]',
    re.IGNORECASE)


def unwrap_pseudo_math(text: str) -> str:
    """
    Bỏ dấu $ / $$ bọc quanh đoạn KHÔNG phải công thức (đáp án 'A. ... B. ...',
    hay câu chữ tiếng Việt). Giữ nguyên $...$ là công thức thật.
    VD: '$$A. 15. B. 30. C. 32. D. 16.$$' → 'A. 15. B. 30. C. 32. D. 16.'
    """
    if not text or '$' not in text:
        return text

    def _is_real_math(inner: str) -> bool:
        # Có đáp án A./B. hoặc ý a)/b) → là text đáp án, KHÔNG phải công thức.
        # Chỉ khớp khi ký hiệu đứng ĐẦU chuỗi hoặc sau khoảng trắng — công thức
        # thật kiểu $f(a) = g(b)$ chứa "a) " sau dấu '(' không được tính.
        if re.search(r'(?:^|\s)(?:[A-D]\.|[a-d]\))\s', inner):
            return False
        # Có chữ tiếng Việt có dấu → là câu chữ, KHÔNG phải công thức
        if _VN_DIACRITIC.search(inner):
            return False
        return True

    def _u(m):
        inner = m.group(1)
        return m.group(0) if _is_real_math(inner) else inner

    # Khối $$…$$ xét riêng; $…$ chỉ dò ở phần NGOÀI khối. Dò chung thì "$$W = 5$$ với $m = 2$"
    # khớp nhầm "$ với $" (dấu đóng của khối + dấu mở kế tiếp) và gỡ mất hai dấu (25/12/2026)
    out = []
    for part in re.split(r'(\$\$.+?\$\$)', text, flags=re.DOTALL):
        if part.startswith('$$') and part.endswith('$$') and len(part) > 4:
            out.append(part if _is_real_math(part[2:-2]) else part[2:-2])
        else:
            out.append(re.sub(r'\$([^$\n]+?)\$', _u, part))
    return ''.join(out)


def normalize_latex(text: str) -> str:
    r"""
    Chuẩn hoá toàn bộ LaTeX trong 1 đoạn văn bản.

    - \(...\) -> $...$   ;   \[...\] -> $$...$$
    - $$ ... $$ : trim khoảng trắng trong, xoá nếu rỗng
    - $ ... $   : trim khoảng trắng trong, xoá nếu rỗng, bỏ markdown lọt vào
    - $x$ dính chữ hai bên -> thêm khoảng trắng ngoài: 'nếu$x$thì' -> 'nếu $x$ thì'
    """
    if not text or ('$' not in text and '\\(' not in text and '\\[' not in text):
        return text

    # 0) Gỡ $ bọc nhầm quanh đáp án / câu chữ tiếng Việt
    text = unwrap_pseudo_math(text)
    if '$' not in text and '\\(' not in text and '\\[' not in text:
        return text

    # 1) Đổi delimiter \(...\) và \[...\] sang dạng $
    text = re.sub(r'\\\((.+?)\\\)', lambda m: f'${m.group(1)}$', text, flags=re.DOTALL)
    text = re.sub(r'\\\[(.+?)\\\]', lambda m: f'$${m.group(1)}$$', text, flags=re.DOTALL)

    # Helper: thêm space NGOÀI delimiter nếu dính ký tự chữ/số (biết chính xác biên
    # qua m.start()/m.end() nên không bị nhầm khoảng giữa 2 công thức).
    def _wrap(m, e, delim):
        if not e:
            return ''
        s = m.string
        pre = s[m.start() - 1] if m.start() > 0 else ''
        post = s[m.end()] if m.end() < len(s) else ''
        lead = ' ' if pre and pre.isalnum() else ''
        trail = ' ' if post and post.isalnum() else ''
        return f'{lead}{delim}{e}{delim}{trail}'

    # 2) Display math $$...$$ — chỉ GIỮ $$ khi đứng riêng 1 dòng (hệ pt, ma trận);
    #    nếu nằm GIỮA dòng văn bản → hạ xuống $...$ (tránh AIOMT đẩy công thức
    #    xuống dòng/căn giữa làm vỡ bố cục câu).
    def _disp(m):
        e = _clean_expr(m.group(1))
        s = m.string
        before = s[:m.start()]
        after = s[m.end():]
        # phần cùng dòng 2 phía (từ \n trước → m.start, m.end → \n sau)
        left = before[before.rfind('\n') + 1:]
        nl = after.find('\n')
        right = after if nl < 0 else after[:nl]
        standalone = (left.strip() == '' and right.strip() == '')
        return _wrap(m, e, '$$' if standalone else '$')
    text = MATH_DISPLAY_RE.sub(_disp, text)

    # 3) Inline math $...$
    text = MATH_INLINE_RE.sub(lambda m: _wrap(m, _clean_expr(m.group(1)), '$'), text)

    # 3.5) Vá dòng có dấu $ lẻ — 1 dấu $ mồ côi làm AIOMT ghép cặp lệch
    #      TOÀN BỘ tài liệu phía sau (chữ bị nuốt vào equation → mất dấu
    #      tiếng Việt + mất khoảng trắng, công thức rơi ra ngoài thành text)
    text = fix_unbalanced_dollars(text)

    # 4) Dọn khoảng trắng thừa
    text = re.sub(r'[ \t]{2,}', ' ', text)
    return text


def count_unbalanced_dollars(text: str) -> int:
    """
    Đếm số dấu $ không tạo thành cặp (lẻ) — dùng để log cảnh báo.
    Bỏ qua $$ (mỗi $$ tính là 1 delimiter).
    Trả về 0 nếu cân bằng, >0 nếu có $ lẻ.
    """
    # Đếm $$ rồi $ đơn
    tmp = text.replace('$$', '')          # loại display delimiter
    single = tmp.count('$')
    display = text.count('$$')
    # single phải chẵn, display phải chẵn
    return (single % 2) + (display % 2)


# ── Vá dấu $ lẻ (mất cân bằng) ─────────────────────────────────────
# AIOMT ghép cặp $...$ tuần tự trên CẢ tài liệu: chỉ cần 1 dấu $ mồ côi
# là mọi cặp phía sau lệch hết — chữ giữa 2 công thức bị nuốt vào equation
# (Cambria Math không có tiếng Việt → thành '?', math mode bỏ khoảng trắng),
# còn công thức thật rơi ra ngoài thành text. Đã gặp thật 05/07/2026:
# Gemini trả '$T_1 >$ T_0$' (3 dấu $) → hỏng từ đó đến cuối file.

# Đóng $ ngay sau toán tử rồi mở lại: '$T_1 >$ T_0$' → '$T_1 > T_0$'
_ODD_MERGE_OP_END = re.compile(
    r'\$([^$\n]*?[=<>+\-±·×/]\s*)\$(\s*)([^$\n]+?)\$')
# Mảnh sau bắt đầu bằng toán tử: '$v_0$ = 360 km/h$' → '$v_0 = 360 km/h$'
_ODD_MERGE_OP_START = re.compile(
    r'\$([^$\n]+?)\$(\s*)([=<>+\-±·×][^$\n]*?)\$')


def _remove_nth_dollar(pieces: list, n: int) -> str:
    """Nối lại các mảnh (đã split theo '$'), bỏ đi dấu $ thứ n (1-based)."""
    head = '$'.join(pieces[:n]) + pieces[n]
    tail = '$'.join(pieces[n + 1:])
    return head + ('$' + tail if n + 1 < len(pieces) else '')


def fix_unbalanced_dollars(text: str) -> str:
    """
    Vá từng DÒNG có số dấu $ lẻ. Thứ tự thử:
    1. Gộp 2 span bị AI cắt đôi quanh toán tử (lỗi hay gặp nhất).
    2. Gỡ dấu $ mở ra span "không phải công thức" (chứa tiếng Việt có
       dấu hoặc dài bất thường >80 ký tự).
    3. Cùng đường: gỡ dấu $ cuối cùng của dòng — hỏng cục bộ 1 chỗ
       còn hơn lây ra cả tài liệu.
    Dấu $$ (display) được bảo vệ, không tính vào cân bằng $ đơn.
    """
    if '$' not in text:
        return text
    lines = text.split('\n')
    for i, line in enumerate(lines):
        if line.count('$$') == 1 and line.count('$') == 2:
            # $$ mồ côi — 2 dấu $ duy nhất của dòng (cặp $$ kia nằm ở dòng khác,
            # thường là dòng phương án). Đuôi trông như công thức → bọc $…$ inline;
            # không thì gỡ hẳn. ($a$$b$ — hai span dính nhau — có 4 dấu $, không dính.)
            k = line.find('$$')
            head, tail = line[:k], line[k + 2:]
            opt_like = re.match(r'\s*\**[A-Da-d][.)]\s', tail)
            if (tail.strip() and len(tail) <= 80 and not opt_like
                    and not _VN_DIACRITIC.search(tail) and _MATH_SIGNAL_RE.search(tail)):
                lines[i] = head + '$' + tail.strip() + '$'
            else:
                lines[i] = head + tail
            continue
        prot = line.replace('$$', '\x00\x00')   # che display delimiter
        if prot.count('$') % 2 == 0:
            continue

        def _merge(m):
            # Không gộp nếu sẽ nuốt chữ tiếng Việt vào công thức
            if _VN_DIACRITIC.search(m.group(1)) or _VN_DIACRITIC.search(m.group(3)):
                return m.group(0)
            return f'${m.group(1)}{m.group(2)}{m.group(3)}$'

        repaired = None
        for pat in (_ODD_MERGE_OP_END, _ODD_MERGE_OP_START):
            cand = pat.sub(_merge, prot, count=1)
            if cand != prot and cand.count('$') % 2 == 0:
                repaired = cand
                break
        if repaired is None:
            pieces = prot.split('$')
            bad = len(pieces) - 1               # mặc định: gỡ $ cuối dòng
            for k in range(1, len(pieces), 2):  # các span (vị trí lẻ)
                if _VN_DIACRITIC.search(pieces[k]) or len(pieces[k]) > 80:
                    bad = k
                    break
            repaired = _remove_nth_dollar(pieces, bad)
        lines[i] = repaired.replace('\x00\x00', '$$')
    return '\n'.join(lines)


# ── Unicode Vật lý → LaTeX ─────────────────────────────────────────

_SUP = {  # số mũ (superscript) → ^
    '⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5', '⁶': '6',
    '⁷': '7', '⁸': '8', '⁹': '9', '⁺': '+', '⁻': '-', '⁼': '=',
    '⁽': '(', '⁾': ')', 'ⁿ': 'n', 'ⁱ': 'i',
}
_SUB = {  # chỉ số dưới (subscript) → _
    '₀': '0', '₁': '1', '₂': '2', '₃': '3', '₄': '4', '₅': '5', '₆': '6',
    '₇': '7', '₈': '8', '₉': '9', '₊': '+', '₋': '-', '₌': '=',
    '₍': '(', '₎': ')', 'ₐ': 'a', 'ₑ': 'e', 'ₒ': 'o', 'ₓ': 'x', 'ₕ': 'h',
    'ₖ': 'k', 'ₗ': 'l', 'ₘ': 'm', 'ₙ': 'n', 'ₚ': 'p', 'ₛ': 's', 'ₜ': 't',
}
_GREEK = {
    'α': r'\alpha', 'β': r'\beta', 'γ': r'\gamma', 'δ': r'\delta',
    'ε': r'\varepsilon', 'ϵ': r'\epsilon', 'ζ': r'\zeta', 'η': r'\eta',
    'θ': r'\theta', 'ϑ': r'\vartheta', 'ι': r'\iota', 'κ': r'\kappa',
    'λ': r'\lambda', 'μ': r'\mu', 'ν': r'\nu', 'ξ': r'\xi', 'π': r'\pi',
    'ϖ': r'\varpi', 'ρ': r'\rho', 'σ': r'\sigma', 'ς': r'\varsigma',
    'τ': r'\tau', 'υ': r'\upsilon', 'φ': r'\varphi', 'ϕ': r'\phi',
    'χ': r'\chi', 'ψ': r'\psi', 'ω': r'\omega',
    'Γ': r'\Gamma', 'Δ': r'\Delta', 'Θ': r'\Theta', 'Λ': r'\Lambda',
    'Ξ': r'\Xi', 'Π': r'\Pi', 'Σ': r'\Sigma', 'Φ': r'\Phi',
    'Ψ': r'\Psi', 'Ω': r'\Omega',
}
_SYM = {
    '×': r'\times', '÷': r'\div', '±': r'\pm', '∓': r'\mp',
    '≥': r'\geq', '≤': r'\leq', '≠': r'\neq', '≈': r'\approx',
    '≡': r'\equiv', '∼': r'\sim', '∝': r'\propto',
    '→': r'\rightarrow', '←': r'\leftarrow', '↔': r'\leftrightarrow',
    '⇒': r'\Rightarrow', '⇐': r'\Leftarrow', '⇔': r'\Leftrightarrow',
    '∞': r'\infty', '∫': r'\int', '∮': r'\oint', '∑': r'\sum',
    '∏': r'\prod', '∂': r'\partial', '∇': r'\nabla', '√': r'\sqrt{}',
    '∈': r'\in', '∉': r'\notin', '⊂': r'\subset', '⊃': r'\supset',
    '∪': r'\cup', '∩': r'\cap', '∅': r'\emptyset',
    '⊥': r'\perp', '∥': r'\parallel', '∠': r'\angle', '△': r'\triangle',
    '·': r'\cdot', '∙': r'\cdot', '•': r'\cdot', '′': "'", '″': "''",
    '≅': r'\cong', '⩽': r'\leqslant', '⩾': r'\geqslant',
    'ℏ': r'\hbar', '∆': r'\Delta',
    '½': r'\frac{1}{2}', '¼': r'\frac{1}{4}', '¾': r'\frac{3}{4}',
    '⅓': r'\frac{1}{3}', '⅔': r'\frac{2}{3}',
}
# Ký tự "kích hoạt" chế độ toán: chắc chắn là ký hiệu toán/lý
_TRIGGER = set(_GREEK) | set(_SYM) | set(_SUP) | set(_SUB) | {'°', '⃗', '⃑', '→'}
# Glue giữa 2 cụm toán (chỉ khoảng trắng + toán tử ASCII) → gộp chung $...$
_GLUE_RE = re.compile(r'^[\s=+\-*/<>]*$')

# Đơn vị đo đi kèm số mũ bị mất định dạng khi trích PDF (vd m/s2 → m/s²).
# Token dài đặt trước token ngắn (alternation ăn token đầu khớp).
_SUP_DIGIT = {'2': '²', '3': '³'}
# Đơn vị GHÉP (có "/" hoặc ".") mang số mũ: luôn là đơn vị → m/s2, N/m2, kg.m/s2
_UNIT_EXP_COMPOUND_RE = re.compile(
    r'(?<![A-Za-zÀ-Ỹà-ỹ])'
    r'(m/s|km/h|rad/s|N/m|kg/m|J/kg|W/m|N\.m|kg\.m/s)'
    r'([23])(?![0-9A-Za-zÀ-Ỹà-ỹ])')
# Đơn vị ĐƠN mang số mũ: CHỈ khi đứng ngay sau một CON SỐ ("5 m2", "2,5cm2").
# "khối lượng m2", "m1 = 2 kg", "N1, N2" là CHỈ SỐ (khối lượng thứ 2, lực thứ 1) —
# trước đây bị đổi thành m², m¹ (mét vuông!). Mũ 1 không bao giờ là số mũ đơn vị.
_UNIT_EXP_AFTER_NUM_RE = re.compile(
    r'(?<![A-Za-zÀ-Ỹà-ỹ_^])(\d+(?:[.,]\d+)?[ \t]?)'
    r'(cm|mm|dm|km|nm|µm|m|s|N|J|W|Pa|Hz|Ω)'
    r'([23])(?![0-9A-Za-zÀ-Ỹà-ỹ])')
# "khối lượng m2", "vận tốc v1" → chỉ số dưới m₂, v₁ (đại lượng + ký hiệu + số)
_QTY_INDEX_RE = re.compile(
    r'((?:khối\s+lượng|vận\s+tốc|tốc\s+độ|nhiệt\s+độ|nhiệt\s+dung(?:\s+riêng)?|'
    r'thể\s+tích|áp\s+suất|chiều\s+dài|điện\s+tích|điện\s+trở|lực|quãng\s+đường|'
    r'độ\s+cao|năng\s+lượng|nhiệt\s+lượng|thời\s+gian|bán\s+kính|cường\s+độ|'
    r'gia\s+tốc|công\s+suất|chu\s+kì|chu\s+kỳ|tần\s+số|biên\s+độ)\s+)'
    r'([A-Za-z])([0-9])(?![0-9A-Za-zÀ-Ỹà-ỹ])', re.IGNORECASE)


def _fix_unit_exponents(text: str) -> str:
    """m/s2 → m/s² · 5 cm3 → 5 cm³ · 2 m2 → 2 m² (chèn superscript Unicode, để
    unicode_to_latex chuyển tiếp thống nhất như khi PDF có sẵn ²³). "khối lượng m2"
    → m₂ (chỉ số, KHÔNG phải mét vuông)."""
    if not text:
        return text
    text = _QTY_INDEX_RE.sub(lambda m: m.group(1) + m.group(2) + _SUB_OF[m.group(3)], text)
    text = _UNIT_EXP_COMPOUND_RE.sub(lambda m: m.group(1) + _SUP_DIGIT[m.group(2)], text)
    return _UNIT_EXP_AFTER_NUM_RE.sub(
        lambda m: m.group(1) + m.group(2) + _SUP_DIGIT[m.group(3)], text)


# Dấu độ ° trong nhiệt độ thường bị ODL trích thành chữ số 0 thường:
# "35°C" → "350C", "42°C" → "420C". Nhận <số ≥2 chữ số HOẶC số thập phân>0(C|F).
# Yêu cầu ≥2 chữ số để KHÔNG nhầm tên lớp "10C/11C/12C" (lớp 10C có 1 chữ số trước 0).
_DEG_ZERO_RE = re.compile(
    r'(?<![A-Za-zÀ-Ỹà-ỹ])(\d{2,}|\d+[.,]\d+)0([CF])(?![A-Za-zÀ-Ỹà-ỹ0-9])')

# Ngữ cảnh nhiệt độ — bắt buộc phải có gần match mới sửa, vì "200C" cũng có thể
# là điện tích 200 Coulomb (bài tĩnh điện) → đổi thành "20°C" là phá đề.
_TEMP_CTX_RE = re.compile(
    r'nhi[eệ]t|s[oô]i|n[oó]ng|l[aạ]nh|nung|đ[oộ]\s*C\b|°|℃|thermometer|temperature',
    re.IGNORECASE)


def _fix_degree_zero(text: str) -> str:
    """350C → 35°C · 420C → 42°C · 2,50C → 2,5°C (khôi phục dấu độ bị trích nhầm
    thành số 0). Bỏ qua tên lớp 10C/11C/12C (1 chữ số trước 0) và giá trị
    Coulomb (không có ngữ cảnh nhiệt độ trong vòng ±40 ký tự)."""
    if not text or ('C' not in text and 'F' not in text):
        return text

    def _sub(m):
        s = m.string
        lo = max(0, m.start() - 40)
        hi = min(len(s), m.end() + 40)
        if _TEMP_CTX_RE.search(s[lo:hi]):
            return m.group(1) + '°' + m.group(2)
        return m.group(0)

    return _DEG_ZERO_RE.sub(_sub, text)


# ── Số mũ / chỉ số bị "bẹp" khi trích PDF ────────────────────────────
# Text layer của PDF không giữ vị trí cao/thấp của ký tự: 10⁵ → "105",
# V₀ → "V 0", 3,3.10⁻³ → "3,3.10−3". Khôi phục về ký tự Unicode ⁵ ₀ ⁻³
# để scanner unicode_to_latex xử lý thống nhất như PDF giữ đúng định dạng.
_SUP_OF = {'0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴',
           '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹'}
_SUB_OF = {'0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄',
           '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉'}

# a) Khoa học số mũ ÂM: "3,3.10−3" / "1,6.10-19" → 3,3.10⁻³ (mantissa + chấm
#    nhân + 10 + dấu trừ DÍNH LIỀN chỉ có thể là số mũ — số thường không viết vậy)
_SCI_NEG_RE = re.compile(r'(?<=\d)\.10[−–‐-](\d{1,2})(?!\d)')
# b) Khoa học số mũ DƯƠNG: "2.105Pa" → 2.10⁵Pa — CHỈ khi ngay sau là đơn vị đo
#    (tránh phá số hiệu mục lục/hình: "Hình 2.104 mô tả..." giữ nguyên)
_SCI_POS_RE = re.compile(
    r'(?<=\d)\.10(\d{1,2})'
    r'(?= ?(?:N/m|mmHg\b|atm\b|[kM]?Pa\b|[kMG]?Hz\b|mol\b|gam\b|kg\b|g\b'
    r'|m[²³]|[ck]m\b|dm\b|mm\b|m\b|lít\b|[kM]?J\b|[kMG]?W\b|K\b|s\b|N\b'
    r'|[kMG]?eV\b|Bq\b|Ω|µ))')
# c) 10^x trần dính đơn vị áp suất: "105N/m2" → 10⁵N/m² (đề Vật lý luôn ghi
#    áp suất dạng 10^x N/m²; số đo thật hiếm khi dính liền không khoảng trắng)
_POW10_PRES_RE = re.compile(r'(?<![\d.,])10(\d)(?=N/m[²2³]|[kM]?Pa\b|mmHg\b|atm\b)')
# d) Chỉ số dưới trước dấu "=": "p 1 = 748" / "V0 =" → p₁ =, V₀ =
_SUB_EQ_RE = re.compile(r'(?<![A-Za-zÀ-Ỹà-ỹ0-9])([A-Za-z]) ?([0-9])(?=[ \t]*=)')
# e) Cặp biến trạng thái p/V/T: "p 1 V 1 = p 2 V 2" — chỉ nhận khi ngay sau là
#    dấu câu / hết dòng / một cặp p-V-T khác (KHÔNG ăn "V 2 lít khí")
_SUB_STATE_RE = re.compile(
    r'(?<![A-Za-zÀ-Ỹà-ỹ0-9])([pVT]) ([0-9])'
    r'(?=[ \t]*(?:[=.,;:)?!]|$|[pVT] ?[0-9]))', re.MULTILINE)


# f) CÙNG một chữ mang ≥ 2 chỉ số khác nhau trên 1 dòng: "m 1 < m 2", "v 1 và v 2",
#    "t 1 , t 2", "t1 > t2" → m₁ < m₂ … (26/11/2026 — đề "Rơi tự do": chỉ số nằm ngang
#    hàng). Một lần xuất hiện lẻ ("V 2 lít khí", "câu a 1 điểm") KHÔNG đủ căn cứ → giữ.
_SUB_PAIR_RE = re.compile(
    r'(?<![A-Za-zÀ-Ỹà-ỹ0-9_^{\\])([A-Za-z]) ?([0-9])(?![0-9A-Za-zÀ-Ỹà-ỹ]|[.,][0-9])')
# g) Mũ của đơn vị gia tốc bị tách rời: "m/s 2", "m/ s 2", "m/s2" → m/s²
_ACC_UNIT_RE = re.compile(r'(?<![A-Za-zÀ-Ỹà-ỹ])m ?/ ?s ?2(?![0-9A-Za-zÀ-Ỹà-ỹ]|[.,][0-9])')
_ACC_CTX_RE = re.compile(r'gia\s*t[oố]c|(?<![A-Za-zÀ-Ỹà-ỹ])[ga]\s*[=≈]|l[aấ]y\s+g', re.IGNORECASE)
_ACC_AFTER_OK_RE = re.compile(r'\s*(?:$|[.,;:)!?\]]|hoặc\b|và\b|thì\b|\()')


def _fix_pair_subscripts(line: str) -> str:
    if '|' in line[:3] or '![' in line:
        return line
    found = {}
    for m in _SUB_PAIR_RE.finditer(line):
        found.setdefault(m.group(1), set()).add(m.group(2))
    ok = {c for c, ds in found.items() if len(ds) >= 2}
    if not ok:
        return line
    return _SUB_PAIR_RE.sub(
        lambda m: (m.group(1) + _SUB_OF[m.group(2)]) if m.group(1) in ok else m.group(0),
        line)


def _fix_acc_unit(line: str) -> str:
    def _sub(m):
        if 's2' in m.group(0).replace(' ', '') and ' ' not in m.group(0):
            return 'm/s²'                       # "m/s2" dính liền: luôn là mũ
        before = line[max(0, m.start() - 40):m.start()]
        after = line[m.end():m.end() + 8]
        if _ACC_AFTER_OK_RE.match(after) or _ACC_CTX_RE.search(before):
            return 'm/s²'
        return m.group(0)
    return _ACC_UNIT_RE.sub(_sub, line)


def _fix_flattened_scripts(text: str) -> str:
    """Khôi phục số mũ/chỉ số bị mất định dạng cao/thấp khi trích text PDF:
    105N/m2 → 10⁵N/m² · 3,3.10−3m³ → 3,3.10⁻³m³ · p 1 = → p₁ ="""
    if not text:
        return text
    _sup = lambda ds: ''.join(_SUP_OF[d] for d in ds)
    text = _SCI_NEG_RE.sub(lambda m: '.10⁻' + _sup(m.group(1)), text)
    text = _SCI_POS_RE.sub(lambda m: '.10' + _sup(m.group(1)), text)
    text = _POW10_PRES_RE.sub(lambda m: '10' + _sup(m.group(1)), text)
    # Theo từng dòng (không xuyên xuống dòng): mũ đơn vị gia tốc + cặp chỉ số cùng chữ.
    # Chạy TRƯỚC EQ để "v 1 = v 2" còn đủ 2 lần xuất hiện cho quy tắc cặp.
    if 'm' in text or any(ch.isdigit() for ch in text):
        text = '\n'.join(_fix_pair_subscripts(_fix_acc_unit(ln)) for ln in text.split('\n'))
    # STATE chạy TRƯỚC EQ: "p 1 V 1 = ..." — nếu EQ đổi "V 1 =" → "V₁ =" trước
    # thì lookahead [pVT] [0-9] của STATE không còn khớp, sót "p 1" đầu chuỗi
    text = _SUB_STATE_RE.sub(lambda m: m.group(1) + _SUB_OF[m.group(2)], text)
    text = _SUB_EQ_RE.sub(lambda m: m.group(1) + _SUB_OF[m.group(2)], text)
    return text


_ROOT_ARG_RE = re.compile(r'[ \t]?(\([^()\n$]{1,40}\)|\{[^{}\n$]{1,40}\}|\d+(?:[.,]\d+)?|[A-Za-zα-ωΔ]{1,3}(?![A-Za-zÀ-ỹ]))')
# "0,6 μm", "5 µC": tiền tố micrô + đơn vị là MỘT đơn vị → nằm trọn trong công thức
# (trước: "$0,6 \mu$ m" — chữ m rơi ra ngoài)
_MICRO_RE = re.compile(
    r'(?<![\w$])(\d+(?:[.,]\d+)?)[ \t]?(?:[μµ]|\$\\mu\$)[ \t]?([mCFHAgsVWNTJ])(?![A-Za-zÀ-ỹ0-9²³])')
_MICRO_SPAN_RE = re.compile(r'(\\mu)\$[ \t]?([mCFHAgsVWNTJ])(?![A-Za-zÀ-ỹ0-9])')
_BULLET_LINE_RE = re.compile(r'(?m)^([ \t]*)(?:[·•∙▪●◦]|\$\\(?:cdot|bullet)\$)[ \t]+')
# $\sin$ trơ trong văn xuôi ("sóng hình sin")
_LONE_FUNC_RE = re.compile(r'(?<=hình )\$\\(sin|cos)\$')
# Từ tiếng Việt ở CUỐI công thức ("300\text{ tấn}", "3\text{ người}") là văn xuôi: đưa ra
# ngoài $, không bỏ dấu ("300 tan" = sai nghĩa). Chỉ số W_{\text{đ}} không dính (sau _ ^ {).
_VN_TAIL_RE = re.compile(
    r'(?<=[\d\s}])\\(?:text|mathrm)\{[ \t]*([^{}$]*[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợ'
    r'ùúủũụưừứửữựỳýỷỹỵđ][^{}$]*)\}[ \t]*\$', re.IGNORECASE)


# Hoạ tiết trang trí AI chép thành công thức ("$\\diamondsuit\\diamondsuit$", "$\\vcenter{\\hbox{❖❖}}$")
_DECOR_SPAN_RE = re.compile(
    r'\$(?=[^$\n]*\\(?:vphantom|vcenter|hbox|[a-z]+suit|bigstar|blacktriangle\w*)\b)([^$\n]*)\$')


def _drop_decor(m) -> str:
    rest = re.sub(r'\\[A-Za-z]+', '', m.group(1))
    return '' if not re.search(r'[A-Za-z0-9]', rest) else m.group(0)


def _tidy_spans(text: str) -> str:
    text = _DECOR_SPAN_RE.sub(_drop_decor, text)
    text = _BULLET_LINE_RE.sub(r'\1- ', text)
    text = _LONE_FUNC_RE.sub(r'\1', text)
    # CHỈ ngoài $…$: "$λ = 0,5 μm$" từng thành "$λ = $0,5\mu\text{m}$$" (bọc $ chồng $)
    if _MICRO_RE.search(text):
        text = '\n'.join(
            _sub_outside_math(_MICRO_RE, r'$\1\\mu\\text{\2}$', ln) if _MICRO_RE.search(ln) else ln
            for ln in text.split('\n'))
    text = _MICRO_SPAN_RE.sub(r'\1\\text{\2}$', text)
    text = _hoist_vn_text(text)

    def _tail(m):
        w = m.group(1).strip()
        if w.lower() in _VN_UNIT_MAP or '_' in m.string[max(0, m.start() - 2):m.start()]:
            return m.group(0)               # lít, phút, giây… có ký hiệu quốc tế
        return '$ ' + w
    return _VN_TAIL_RE.sub(_tail, text)


def unicode_to_latex(text: str) -> str:
    r"""
    Chuyển ký hiệu Vật lý dạng Unicode trong văn bản thành LaTeX $...$ (text).
      F⃗ → $\vec{F}$ · v₀ → $v_0$ · x² → $x^{2}$ · 30°C → $30^{\circ}C$
      α → $\alpha$ · ω×r → $\omega \times r$ · 10⁻³ → $10^{-3}$
    Không tạo Equation; chỉ ra $...$ để công cụ LaTeX trên Word chuyển tiếp.
    """
    if not text:
        return text

    # Khôi phục số mũ đơn vị (m/s2 → m/s²), dấu độ (350C → 35°C) và số mũ/chỉ số
    # bị bẹp (105N/m2 → 10⁵N/m², p 1 = → p₁ =) trước khi xử lý
    text = _fix_unit_exponents(text)
    text = _fix_degree_zero(text)
    text = _fix_flattened_scripts(text)

    units = []  # mỗi phần tử: {'s': str, 'math': bool}

    def _emit_text(s):
        if units and not units[-1]['math']:
            units[-1]['s'] += s
        else:
            units.append({'s': s, 'math': False})

    def _emit_math(s):
        units.append({'s': s, 'math': True})

    def _take_base():
        """Lấy định danh đứng ngay trước (chữ/số) để làm cơ sở cho ^ _ vec.
        Có thể lấy từ unit toán liền trước (vd chữ in nghiêng) hoặc đuôi unit text."""
        if not units:
            return ''
        last = units[-1]
        if last['math']:
            # vd chữ in nghiêng vừa emit: dùng làm base, gỡ ra
            if re.fullmatch(r'[A-Za-z0-9]+', last['s']):
                units.pop()
                return last['s']
            return ''
        m = re.search(r'[A-Za-z0-9]+$', last['s'])
        if m:
            base = m.group(0)
            last['s'] = last['s'][:m.start()]
            if not last['s']:
                units.pop()
            return base
        return ''

    i, n = 0, len(text)
    while i < n:
        ch = text[i]

        # Vectơ: combining arrow (U+20D7/20D1). Gộp nhiều mũi tên liên tiếp thành 1.
        if ch in ('⃗', '⃑'):
            j = i
            while j < n and text[j] in ('⃗', '⃑'):
                j += 1
            base = _take_base()
            if len(base) > 1 and not (len(base) == 2 and base.isupper()):
                _emit_text(base[:-1])           # "ma⃗": chỉ a mang mũi tên; "AB⃗" giữ cả hai
                base = base[-1]
            if base:
                _emit_math(r'\vec{%s}' % base)
            # base rỗng → bỏ mũi tên thừa (tránh \vec{} rỗng)
            i = j
            continue

        # Nhiệt độ ký tự đơn ℃ ℉ → ký tự ° thật + C/F (text, không LaTeX)
        if ch in ('℃', '℉'):
            _emit_text('°C' if ch == '℃' else '°F')
            i += 1
            continue

        # Superscript-zero ⁰ và ký tự ordinal º hầu như luôn là dấu ĐỘ trong đề
        # Vật lý (35⁰C, góc 45⁰). Dùng ký tự ° THẬT (Unicode) — KHÔNG dùng \circ
        # vì nhiều công cụ LaTeX trên Word không hiểu \circ. ° hiển thị đúng sẵn.
        if ch in ('⁰', 'º'):
            _emit_text('°')
            i += 1
            continue

        # Số mũ (gộp chuỗi liên tiếp)
        if ch in _SUP:
            j, buf = i, ''
            while j < n and text[j] in _SUP:
                buf += _SUP[text[j]]
                j += 1
            base = _take_base()
            _emit_math('%s^{%s}' % (base, buf))
            i = j
            continue

        # Chỉ số dưới
        if ch in _SUB:
            j, buf = i, ''
            while j < n and text[j] in _SUB:
                buf += _SUB[text[j]]
                j += 1
            base = _take_base()
            _emit_math('%s_{%s}' % (base, buf))
            i = j
            continue

        # Độ / nhiệt độ: giữ ký tự ° THẬT (text), KHÔNG bọc LaTeX \circ
        # (công cụ LaTeX trên Word của thầy không hiểu \circ → để nguyên ° là chuẩn nhất)
        if ch == '°':
            _emit_text('°')
            i += 1
            continue

        if ch in _GREEK:
            _emit_math(_GREEK[ch])
            i += 1
            continue
        if ch == '√':
            # √3, √2gh, √(a+b) → \sqrt{…}; trước đây luôn ra \sqrt{} rỗng + "3" rời ngoài $
            m = _ROOT_ARG_RE.match(text, i + 1)
            if m:
                arg = m.group(1)
                arg = arg[1:-1] if arg[0] in '({' else arg
                _emit_math((_take_base() if text[i - 1:i].isalnum() else '') + r'\sqrt{%s}' % ''.join(
                    (_GREEK[c] + ' ') if c in _GREEK else c for c in arg).strip())
                i = m.end()
                continue
        if ch in _SYM:
            _emit_math(_SYM[ch])
            i += 1
            continue

        # Chữ Toán in nghiêng/đậm Unicode (Latin hoặc Hy Lạp) → fold về chuẩn
        if ord(ch) >= 0x2100:
            nf = unicodedata.normalize('NFKC', ch)
            if len(nf) == 1 and nf in _GREEK:
                _emit_math(_GREEK[nf])
                i += 1
                continue
            if len(nf) == 1 and (('A' <= nf <= 'Z') or ('a' <= nf <= 'z')):
                _emit_math(nf)
                i += 1
                continue

        _emit_text(ch)
        i += 1

    # Gộp các cụm toán liền nhau (cho phép glue chỉ gồm khoảng trắng + toán tử)
    out = []
    k = 0
    while k < len(units):
        if units[k]['math']:
            buf = units[k]['s']
            k += 1
            while k < len(units):
                if units[k]['math']:
                    # nối trực tiếp 2 cụm toán. "\pi" + "t" phải có dấu cách: \pit là lệnh
                    # lạ, VPT/AIOMT bôi đỏ (17/12/2026 — phông Cambria Math: "cos 16𝜋𝑡")
                    if units[k]['s'][:1].isalpha() and re.search(r'\\[A-Za-z]+$', buf):
                        buf += ' '
                    buf += units[k]['s']
                    k += 1
                elif (k + 1 < len(units) and units[k + 1]['math']
                      and _GLUE_RE.match(units[k]['s']) and units[k]['s'] != ''):
                    buf += units[k]['s']   # glue (khoảng trắng/toán tử) giữa 2 cụm toán
                    k += 1
                else:
                    break
            out.append('$' + buf + '$')
        else:
            out.append(units[k]['s'])
            k += 1
    return ''.join(out)


# ── Chuẩn "file mẫu" (AIOMT) — to_mau_standard ─────────────────────
# Chuẩn đích rút từ `mẫu soạn latex.pdf` (chốt 04/07/2026, AIOMT V6.7 đã test PASS
# cả \circ lẫn \text{} — đảo ngược ghi chú 16/06 "AIOMT không hiểu \circ"):
#   - Đơn vị TRONG $...$ bọc \text{...}, số mũ đơn vị NGOÀI \text: $1,0\text{cm}^2$
#   - Nhiệt độ: $25^\circ\text{C}$  ·  Góc: $45^\circ$
#   - Ký hiệu khoa học: $2,0.10^5\text{Pa}$ (dấu chấm nhân, KHÔNG \cdot)
#   - Thập phân phẩy trần trong math: 0,460 (không {,})
#   - Số + đơn vị ĐƠN GIẢN (không mũ/độ/khoa học) giữ text thường, KHÔNG bọc $
# CHỈ dùng cho đường xuất WORD (AIOMT chuyển $...$); đường xuất PDF (matplotlib
# mathtext) KHÔNG dùng — mathtext không đảm bảo hỗ trợ \text{}.
# Gọi SAU unicode_to_latex + normalize_latex.

_MAU_UNITS = [
    # đơn vị ghép (dài trước — alternation ăn token khớp đầu tiên)
    'kJ/kg.K', 'J/kg.K', 'J/g.K', 'kg.m/s', 'g/cm', 'g/ml', 'kg/m',
    'rad/s', 'km/h', 'm/s', 'N.m', 'N/m', 'N/C', 'V/m', 'W/m', 'J/kg',
    'mmHg', 'kWh', 'Wh',
    # (23/12/2026) đơn vị ghép của CT 2018 từng bị cắt đôi: "20 cm/s" → \text{cm}/s
    'J/(kg.K)', 'kJ/(kg.K)', 'J/(mol.K)', 'J/mol.K', 'J/K', 'J/mol',
    'cm/s', 'mm/s', 'km/s', 'N/cm', 'g/mol', 'kg/mol', 'C/kg', 'kW.h', 'A.h', 'mAh',
    'MeV/c', 'MeV/nuclon', 'MeV/nucleon', 'J.s', 'Bq', 'Ci', 'fm', 'mJ', 'mW', 'GW', 'Nm',
    # đơn vị đơn
    'mm', 'cm', 'dm', 'km', 'nm', 'pm', 'µm', 'μm', 'm',
    'mg', 'kg', 'g',
    'ms', 'µs', 'μs', 'ns', 's', 'min', 'h',
    'kN', 'N', 'kJ', 'MJ', 'J', 'kW', 'MW', 'W',
    'kPa', 'MPa', 'Pa', 'atm', 'bar',
    'kHz', 'MHz', 'GHz', 'Hz',
    'kΩ', 'MΩ', 'Ω', 'kV', 'mV', 'V', 'mA', 'µA', 'μA', 'A',
    'mC', 'µC', 'μC', 'nC', 'pC', 'C',
    'mF', 'µF', 'μF', 'nF', 'pF', 'F',
    'mH', 'H', 'mT', 'T', 'Wb', 'K', 'mol', 'ml', 'mL', 'l', 'L',
    'keV', 'MeV', 'eV', 'dB', 'rad',
]
_MAU_UNIT_ALT = '|'.join(re.escape(u) for u in
                         sorted(set(_MAU_UNITS), key=len, reverse=True))
_MAU_UNIT_SET = set(_MAU_UNITS)

# Đơn vị tiếng Việt → ký hiệu (chỉ áp dụng bên trong \text{...} và bên trong
# $...$). AIOMT không chuyển được chữ có dấu; bỏ dấu suông cho ra \text{lit}
# (chữ l·i·t nghiêng) nên đổi hẳn sang ký hiệu SI. Thầy chốt 06/09/2026: lít → l.
_LIT_SYM = 'l'
_VN_UNIT_MAP = {
    'lít': _LIT_SYM, 'lit': _LIT_SYM,
    'phút': 'min', 'phut': 'min',
    'giây': 's', 'giay': 's',
    'giờ': 'h', 'gio': 'h',
}
_VN_UNIT_WORDS = '|'.join(sorted(_VN_UNIT_MAP, key=len, reverse=True))
_VN_UNIT_WORD_RE = re.compile(
    r'(?<![A-Za-zÀ-Ỹà-ỹ])(' + _VN_UNIT_WORDS + r')(?![A-Za-zÀ-Ỹà-ỹ])')
_TEXT_CMD_RE = re.compile(r'\\text\{([^{}]*)\}')
# Đơn vị tiếng Việt trần trong math: "2 lít" → "2\text{l}"; "lít/phút" → \text{l}/\text{min}
_VN_BARE_AFTER_NUM_RE = re.compile(
    r'([0-9}])[ \t]*(' + _VN_UNIT_WORDS + r')(?![A-Za-zÀ-Ỹà-ỹ])')
_VN_BARE_RE = re.compile(
    r'(?<![A-Za-zÀ-Ỹà-ỹ\\{])(' + _VN_UNIT_WORDS + r')(?![A-Za-zÀ-Ỹà-ỹ}])')


def normalize_vn_units(text: str) -> str:
    r"""\text{lít} → \text{l}, \text{lít/phút} → \text{l/min}, \text{km/giờ} → \text{km/h}."""
    if not text or '\\text{' not in text:
        return text
    return _TEXT_CMD_RE.sub(
        lambda m: '\\text{%s}' % _VN_UNIT_WORD_RE.sub(
            lambda u: _VN_UNIT_MAP[u.group(1)], m.group(1)),
        text)


# Vùng math (không chứa $ bên trong, không xuống dòng với inline)
_MAU_SPLIT = re.compile(r'(\$\$[^$]+?\$\$|\$[^$\n]+?\$)')
# Display math tách riêng để xử lý theo DÒNG phần còn lại
_MAU_DISPLAY_SPLIT = re.compile(r'(\$\$[^$]*\$\$)')

# MỌI khoảng trắng trong các regex gộp dưới đây là [ \t] — KHÔNG được xuyên \n:
# phương án "A. 2 s" / "C. 6 s" ở dòng dưới từng bị nuốt thành đơn vị Ampe/Coulomb
# ($h = 20\text{A}$. 2 s) → nội dung phương án "nhảy lên đề".

# Số đứng trước cụm math "đơn vị^mũ" do unicode_to_latex sinh: 1,0$cm^{2}$ /
# 1,$0cm^{2}$ (_take_base gộp chữ số vào base) / 10m/$s^{2}$ ('m/' rớt ngoài)
# → gộp lại 1 span. Nhóm: (số ngoài)(khoảng trắng)(đuôi đơn vị ngoài)
#   $(số lọt vào trong)(đơn vị)(mũ)(phần còn lại của span — phải bắt đầu bằng
#   toán tử hoặc lệnh LaTeX: "0,5 $m^3 \rightarrow \rho$")$
_MAU_MERGE_EXP = re.compile(
    r'(\d+(?:[.,]\d+)?[.,]?)?([ \t]*)([A-Za-zµμΩ/.]{0,7}?)'
    r'\$(\d*)([A-Za-zµμΩ/.]+)(\^\{?-?\d+\}?)'
    r'((?:[ \t]*(?:[=<>≤≥≈]|\\[A-Za-z]+)[^$\n]*)?)\$')

# Sau đơn vị không được dính thêm chữ (kể cả tiếng Việt có dấu: "5 sẽ" ≠ 5 giây)
_MAU_UNIT_END = r'(?![A-Za-zµμΩÀ-Ỹà-ỹ0-9])'

# Khoa học bị tách: 2,0.$10^{5}$Pa → $2,0.10^{5}\text{Pa}$ ;
# 3,3.$10^{-3} m^{3}$ (unicode_to_latex gộp mũ+đơn vị vào span) → kéo cả đuôi
_MAU_MERGE_SCI = re.compile(
    r'(\d+(?:,\d+)?)[ \t]*[.·][ \t]*\$10(\^\{?-?\d+\}?)([^$\n]*)\$[ \t]*'
    r'(' + _MAU_UNIT_ALT + r')?' + _MAU_UNIT_END)

# Span kết thúc bằng SỐ ĐỨNG RIÊNG hoặc mũ, theo sau là đơn vị trần: $1,5.10^{6}$ Hz
# → kéo vào \text{}. Span kết thúc bằng biến có chỉ số ($p_1V_1 = p_2V_2$) thì
# chữ theo sau là văn xuôi ("V là thể tích"), KHÔNG phải đơn vị Volt.
_MAU_MERGE_TRAIL_UNIT = re.compile(
    r'\$([^$\n]*?(?:(?<![A-Za-z_\\])\d+(?:[.,]\d+)?|\^\{?-?\d+\}?))\$[ \t]*'
    r'(' + _MAU_UNIT_ALT + r')' + _MAU_UNIT_END)

# Biến 1 chữ cái đứng trước span: g = $10\text{m/s}^2$ → $g = 10\text{m/s}^2$
_MAU_MERGE_VAR = re.compile(
    r'(?<![A-Za-zÀ-Ỹà-ỹ0-9])([A-Za-z])[ \t]*=[ \t]*\$([^$\n]+)\$')
# Span đứng trước " = số + đơn vị": $\lambda$ = 500nm → $\lambda = 500\text{nm}$
_MAU_MERGE_SPAN_EQ = re.compile(
    r'\$([^$\n]+)\$[ \t]*=[ \t]*(\d+(?:[.,]\d+)?)[ \t]*(' + _MAU_UNIT_ALT + r')' + _MAU_UNIT_END)
# Biến 1 chữ cái + " = số + đơn vị" thuần text: c = 0,460kJ/kg.K → $c = 0,460\text{kJ/kg.K}$
_MAU_VAR_EQ_UNIT = re.compile(
    r'(?<![A-Za-zÀ-Ỹà-ỹ0-9])([A-Za-z])[ \t]*=[ \t]*(\d+(?:[.,]\d+)?)[ \t]*'
    r'(' + _MAU_UNIT_ALT + r')' + _MAU_UNIT_END)

# Chữ đơn vừa là đơn vị (Ampe, Coulomb, Volt, Tesla…) vừa là chữ phương án A–D
# hoặc tên biến (V thể tích, T chu kỳ, A biên độ…).
_MAU_AMBIG = set('ACVFTNJWKHLSM')
_OPT_AFTER_RE = re.compile(r'[.)][ \t]')
_OPT_LATER_RE = re.compile(r'(?:^|\s)\**[B-D][.)][ \t]')
# Chữ đang được dùng làm BIẾN trong biểu thức: V_1, V', V = …, \Delta V
# (KHÔNG tính V^2 — "m^3" là đơn vị mét khối chứ không phải biến m mũ 3).
# Chỉ chặn với chữ HOA (V thể tích/Volt, T chu kỳ/Tesla, A biên độ/Ampe…);
# chữ thường m, s, g, h, l sau chữ số luôn là đơn vị (mét, giây, gam…).
_VAR_LETTER_RE = re.compile(
    r"(?<![A-Za-z\\])([A-Z])(?=[_']|[ \t]*=)|\\[Dd]elta[ \t]*([A-Z])")
# $A$ = $B$ → $A = B$ (hai vế cùng một phương trình bị tách 2 span)
_MAU_MERGE_SPAN_SPAN = re.compile(r'\$([^$\n]+)\$[ \t]*=[ \t]*\$([^$\n]+)\$')
# Hai span DÍNH nhau $10^5$$\text{N/m}^2$ (display đã tách riêng trước đó nên
# $$ giữa dòng chỉ có thể là 2 span inline kề nhau) → gộp 1 span
_MAU_MERGE_ADJ = re.compile(r'\$([^$\n]+)\$\$([^$\n]+)\$')


_MAU_MERGE_OPEN_END = re.compile(
    r'(?<!\$)\$([^$\n]*?(?:=|\\approx))[ \t]*\$[ \t]+\$(?!\$)[ \t]*([^$\n]+)\$(?!\$)')
_MAU_MERGE_OPEN_START = re.compile(
    r'(?<!\$)\$([^$\n]+)\$[ \t]+\$(?!\$)[ \t]*((?:=|\\approx(?![A-Za-z])|\\ne(?![A-Za-z])|\\le(?![A-Za-z])'
    r'|\\ge(?![A-Za-z])|<|>)[^$\n]*)\$(?!\$)')


# "$v =$ 5 m/s", "$t =$ 2 s": công thức dừng ở dấu "=", giá trị nằm ngoài → kéo giá trị vào
_MAU_MERGE_OPEN_NUM = re.compile(
    r'\$([^$\n]*[^$\n=<>!]=)[ \t]*\$[ \t]*(\d+(?:[.,]\d+)?)(?:[ \t]*(' + _MAU_UNIT_ALT + r'))?'
    + _MAU_UNIT_END + r'(?![.,]?\d|[ \t]*\^|\$)')


def _merge_open_num(m):
    head, num, unit = m.groups()
    if unit and (not _ambig_ok(unit, m.string, m.end()) or _eq_blocks_unit(head, unit)):
        return m.group(0)
    return '$%s %s%s$' % (head, num, '\\text{%s}' % unit if unit else '')


def _sub_open(rx, repl, text: str) -> str:
    """rx.sub, nhưng CHỈ nhận chỗ khớp có dấu $ đầu tiên là dấu MỞ công thức. Dò bằng
    regex thường thì chữ nằm GIỮA hai công thức cũng khớp "$…$" (dấu đóng của công thức
    trước + dấu mở của công thức sau): "$v =$ 5 m/s và $t$" → "$$v =  5 m/s va $t$",
    "$t = 6$ s $= 3T$" → thừa "$$" ở cuối — lệch mọi cặp $ phía sau (25/12/2026)."""
    out, pos, start = [], 0, 0
    while True:
        m = rx.search(text, start)
        if not m:
            return ''.join(out) + text[pos:]
        d = text.index('$', m.start())
        if text.count('$', 0, d) % 2:            # dấu đóng → tìm tiếp ngay sau nó
            start = d + 1
            continue
        out += [text[pos:m.start()], repl(m)]
        pos = start = m.end()


def _merge_adj(m):
    a, b = m.group(1), m.group(2)
    glue = '' if (b.startswith('\\text{') and re.search(r'[\d}]$', a)) else ' '
    return '$%s%s%s$' % (a, glue, b)


def _ambig_ok(unit: str, s: str, end: int) -> bool:
    """False khi 'đơn vị' 1 chữ A–D thực ra là chữ phương án của dòng chưa tách
    ("h = 20 A. 2 s B. 4 s")."""
    if unit not in _MAU_AMBIG:
        return True
    if unit in 'ABCD' and _OPT_AFTER_RE.match(s, end) and _OPT_LATER_RE.search(s, end):
        return False
    return True


def _norm_exp(exp: str) -> str:
    """Mũ theo mẫu: ^{2}→2 (dương 1 chữ số bỏ ngoặc); -3 / {-3} / 12 → {-3} / {12}."""
    e = exp.strip('{}')
    return e if re.fullmatch(r'\d', e) else '{%s}' % e


_WORD_SUB_RE = re.compile(
    r'(?<=[A-Za-z])_((?:[dt])?(?:max|min)|dh|đh|đàn|msn|mst|msl|ms|hd|hdn|ht|tb|td|tt|nc|lt|kk|kq|gh|cb|hl|bd|'
    r'dt|tp|th|tm|lk|ng|qt|hp|nhh|nh|cr|eq|in|out|tot|rms|hdg|sat|lkr|ci|nt|ss|dm|toa|thu|kt|[A-Z]{2})(?![A-Za-z{(])')


def _mau_fix_math_expr(expr: str) -> str:
    """Chuẩn hoá nội dung 1 biểu thức $...$ theo chuẩn file mẫu."""
    # {,} → , (thập phân phẩy trần)
    expr = expr.replace('{,}', ',')
    expr = _degree_forms(_std_cmds(expr))
    # \cdot / \times / × / · đứng trước 10^ → dấu chấm nhân
    expr = re.sub(r'\s*(?:\\cdot|\\times|[×·])\s*(?=10\s*\^)', '.', expr)
    # Nhiệt độ mọi biến thể → ^\circ\text{X}
    expr = re.sub(
        r'\^\s*\{?\s*\\circ\s*\}?\s*(?:\\text\{([CFK])\}|([CFK]))(?![A-Za-z])',
        lambda m: r'^\circ\text{%s}' % (m.group(1) or m.group(2)), expr)
    expr = re.sub(r'°\s*([CFK])(?![A-Za-z])', r'^\\circ\\text{\1}', expr)
    expr = expr.replace('°', r'^\circ')
    # Đơn vị tiếng Việt: \text{lít}→\text{l}; "2 lít"→2\text{l}; "lít/phút"→\text{l/min}
    expr = normalize_vn_units(expr)
    expr = _VN_BARE_AFTER_NUM_RE.sub(
        lambda m: '%s\\text{%s}' % (m.group(1), _VN_UNIT_MAP[m.group(2)]), expr)
    expr = _VN_BARE_RE.sub(lambda m: '\\text{%s}' % _VN_UNIT_MAP[m.group(1)], expr)
    expr = re.sub(r'\\text\{([^{}]+)\}/\\text\{([^{}]+)\}', r'\\text{\1/\2}', expr)
    # Đơn vị trần sau chữ số (hoặc sau ^{n}) → \text{...}
    # Lookahead chặn } (tránh re-wrap chữ cuối trong \text{...} sẵn có)
    # và chặn _ (biến có chỉ số dưới V_{2}, p_{1}... KHÔNG phải đơn vị Volt;
    # vẫn cho ^ vì đơn vị mang mũ m^{2}, cm^{3} phải được bọc).
    # Chữ đơn đang là BIẾN trong cùng biểu thức (V' = 2V, \Delta V = 2V) thì
    # KHÔNG phải đơn vị.
    # "630000 J = 630 kJ", "500 mA = 0,5 A": chữ sau "số + dấu cách" rồi "= số" là đổi đơn vị
    # (cả "0,05 N = 5.10^{-2} N": giá trị thứ hai viết dạng luỹ thừa của 10)
    probe = re.sub(r'(?<=\d)[ \t]+[A-Z](?=[ \t]*=[ \t]*[\d,.]+(?:\^\{?-?\d+\}?)?[ \t]*(?:\\text\{)?[A-Za-z\\])', ' ', expr)
    var_letters = {a or b for a, b in _VAR_LETTER_RE.findall(probe)}
    unit_rx = re.compile(r'([0-9}])\s*(' + _MAU_UNIT_ALT + r')(?![A-Za-zµμΩÀ-Ỹà-ỹ}_])')
    # (23/12/2026) "S = 4A", "t = 2T", "2g(h_1 - h_2)", "A^{1/3}": chữ sau con số là BIẾN.
    # Một chỗ đã là biến thì mọi chỗ "số + chữ đó" trong cùng công thức cũng là biến.
    bare = re.sub(r'(?<=\d)[ \t]+(?=[A-Z])', '', _TEXT_ARG_ANY_RE.sub(' ', expr))
    bare = re.sub(r'(10\^(?:\{-?\d+\}|-?\d))[ \t]+(?=[A-Z])', r'\1', bare)      # "2.10^{-3} A": ampe, không phải biến A
    var_letters |= {u for u in _AMBIG_UNIT_LETTERS if u.isupper() and _lone_var_re(u).search(bare)}
    for m0 in unit_rx.finditer(expr):
        if len(m0.group(2)) == 1 and _var_not_unit(expr, m0.start(), m0.end(), m0.group(2)):
            var_letters.add(m0.group(2))

    def _wrap_unit(m):
        unit = m.group(2)
        if len(unit) == 1 and unit in var_letters:
            return m.group(0)
        if not _ambig_ok(unit, m.string, m.end()):
            return m.group(0)
        if not _unit_context_ok(m.string, m.start(), unit):
            return m.group(0)
        return '%s\\text{%s}' % (m.group(1), unit)
    expr = unit_rx.sub(_wrap_unit, expr)
    expr = _units_after_symbols(expr)
    # Mũ 1 chữ số bỏ ngoặc cho khớp mẫu: ^{2} → ^2 (giữ ^{-3}, ^{10})
    expr = re.sub(r'\^\{([0-9])\}', r'^\1', expr)
    # Mũ ÂM thiếu ngoặc: 10^-2 / s^-1 → ^{-2} (không thì LaTeX hiện 10⁻ rồi số 2)
    expr = re.sub(r'\^\s*[-−–]\s*([0-9]+)', r'^{-\1}', expr)
    # Chỉ số nhiều chữ: x_max, W_dh, v_tb → x_{max} (không thì chỉ chữ đầu xuống dòng)
    # CHỈ các chỉ số quen thuộc: "\\mu_tN", "\\mu_tmg" là μ_t nhân N, mg — gộp thành
    # \\mu_{tN} là đẩy cả N xuống làm chỉ số (Thầy báo 17/12/2026 "chỉ số nhảy lung tung")
    expr = _WORD_SUB_RE.sub(r'_{\1}', expr)
    return _aiomt_safe(expr)


def _unit_context_ok(s: str, start: int, unit: str) -> bool:
    """Chữ đứng sau chữ số / dấu } có thật là ĐƠN VỊ không:
      - sau } của \\frac{..}{..}, \\sqrt{..} → là BIẾN nhân (\\frac{1}{2}m, \\frac{1}{2}kA):
        chỉ đơn vị NHIỀU chữ (cm, kg, m/s) mới bọc (5\\sqrt{2}cm);
      - sau SỐ MŨ của biến (\\omega^2A, x^{2}m) → là biến (A biên độ, m khối lượng);
        sau số mũ của 10 (10^5Pa, 10^{-3}m) vẫn là đơn vị;
      - sau chỉ số (x_2m) → biến."""
    ch = s[start]
    multi = len(unit) > 1
    if ch == '}':
        depth, o = 0, start
        while o >= 0:
            if s[o] == '}':
                depth += 1
            elif s[o] == '{':
                depth -= 1
                if depth == 0:
                    break
            o -= 1
        if o <= 0:
            return multi
        before = s[o - 1]
        if before == '^':
            return s[:o - 1].rstrip().endswith('10')
        if before == '_':
            return False
        return multi
    # "2m\\omega^2A^2", "4m\\pi": chữ ĐƠN đứng ngay trước một ký hiệu / chữ khác là biến nhân
    # tiếp (khối lượng m), không phải mét. Còn "5m \\Rightarrow", "2m = " vẫn là đơn vị.
    tail = s[start + 1:].lstrip()[len(unit):]
    if not multi and re.match(r'\\(?:alpha|beta|gamma|omega|lambda|pi|theta|varphi|phi|rho|Delta|ell)\b', tail):
        return False
    # chữ số: tìm đầu dãy số
    k = start
    while k > 0 and (s[k - 1].isdigit() or s[k - 1] in '.,'):
        k -= 1
    j = k - 1
    if j >= 0 and s[j] == '{' and j > 0 and s[j - 1] in '^_':
        j -= 1
    if j >= 0 and s[j] == '^':
        return s[:j].rstrip().endswith('10')
    if j >= 0 and s[j] == '_':
        return False
    return True


def _aiomt_safe(expr: str) -> str:
    r"""Lệnh LaTeX dễ làm AIOMT dịch hỏng → dạng cơ bản tương đương (idempotent):
      \dfrac \tfrac → \frac        \left( \right) → ( )
      % trần → \%   (trong LaTeX % là chú thích: nuốt mọi thứ phía sau)
      \text{ m/s} → \text{m/s}  (cách trắng đầu/cuối của đơn vị 1 cụm)
    """
    expr = re.sub(r'\\[dt]frac(?![A-Za-z])', r'\\frac', expr)
    if '\\begin{' not in expr:      # quanh mảng / hệ phương trình thì giữ: bỏ là mất ngoặc lớn
        expr = re.sub(r'\\(?:left|right)\s*\.', '', expr)          # \left. \right. vô hình
        expr = re.sub(r'\\(?:left|right|bigl|bigr|Bigl|Bigr|big|Big)\s*(?=[()\[\]|]|\\[{}])',
                      '', expr)
    expr = re.sub(r'(?<!\\)%', r'\\%', expr)

    def _trim_text(m):
        inner = m.group(1)
        core = inner.strip()
        # Từ nối (\text{ den }) cần cách trắng hai bên — math mode bỏ mọi dấu cách
        if core and ' ' not in core and core.lower() not in _VN_PLAIN_WORDS:
            return r'\text{%s}' % core
        return m.group(0)
    expr = re.sub(r'\\text\{([^{}]*)\}', _trim_text, expr)
    return expr


# Lưới an toàn cuối cho đoạn NGOÀI math: lệnh LaTeX trần (\text{m}^3, \frac{a}{b})
# còn sót → bọc $ (kèm số đứng ngay trước). Word không được nhận LaTeX trần.
_RAW_LATEX_RE = re.compile(
    r'(\d+(?:[.,]\d+)?)?([ \t]*)'
    r'(\\(?:text|frac|sqrt|vec|mathrm)\{[^{}\n]*\}(?:\{[^{}\n]*\})?(?:\^\{?-?\d+\}?)?)')
# Tiền tố "V = " tuỳ chọn cho các luật khoa học ở đoạn ngoài math
_MAU_VAR_PREFIX = r'(?:(?<![A-Za-zÀ-Ỹà-ỹ0-9])([A-Za-z])[ \t]*=[ \t]*)?'
_MAU_UNIT_EXP = r'(?:(' + _MAU_UNIT_ALT + r')(\^\{?-?\d+\}?)?)?' + _MAU_UNIT_END


def _sub_outside_math(pattern, repl, seg: str) -> str:
    """re.sub CHỈ trên phần ngoài $...$ — các luật ở _mau_fix_plain sinh span mới,
    luật sau không được đụng vào span luật trước vừa tạo (từng bọc $ chồng $)."""
    out = []
    for part in _MAU_SPLIT.split(seg):
        if not part:
            continue
        if part.startswith('$') and part.endswith('$') and len(part) > 2:
            out.append(part)
        else:
            out.append(re.sub(pattern, repl, part))
    return ''.join(out)


def _mau_fix_plain(seg: str) -> str:
    """Xử lý đoạn NGOÀI math: chỉ bọc $ khi có cấu trúc toán (độ, khoa học,
    phương trình var=số+đơn vị) — số+đơn vị đơn giản giữ text thường theo mẫu."""
    # 25°C → $25^\circ\text{C}$
    seg = _sub_outside_math(r'(\d+(?:[.,]\d+)?)\s*°\s*([CFK])(?![A-Za-zÀ-Ỹà-ỹ])',
                            r'$\1^\\circ\\text{\2}$', seg)
    # Góc 45° → $45^\circ$
    seg = _sub_outside_math(r'(\d+(?:[.,]\d+)?)\s*°(?!\s*[CFK])', r'$\1^\\circ$', seg)

    def _unit_tail(unit, uexp):
        if not unit:
            return ''
        out = r'\text{%s}' % unit
        if uexp:
            out += '^' + _norm_exp(uexp[1:])
        return out

    # Khoa học ASCII: V = 3,3.10^{-3} m^3 / 2,0.10^5 Pa / 3.10^-6
    # → $V = 3,3.10^{-3}\text{m}^3$ (mũ đơn vị đi CÙNG span, mũ âm giữ ngoặc)
    def _sci(m):
        var, num, exp, unit, uexp = m.groups()
        out = '$' + ('%s = ' % var if var else '')
        out += '%s.10^%s' % (num, _norm_exp(exp))
        return out + _unit_tail(unit, uexp) + '$'
    seg = _sub_outside_math(
        _MAU_VAR_PREFIX + r'(\d+(?:,\d+)?)[ \t]*[.·×][ \t]*10\^(\{?-?\d+\}?)[ \t]*'
        + _MAU_UNIT_EXP, _sci, seg)

    # Luỹ thừa 10 không có phần định trị: V = 10^{-3} m^3 → $V = 10^{-3}\text{m}^3$
    def _pow(m):
        var, exp, unit, uexp = m.groups()
        out = '$' + ('%s = ' % var if var else '') + '10^' + _norm_exp(exp)
        return out + _unit_tail(unit, uexp) + '$'
    seg = _sub_outside_math(
        _MAU_VAR_PREFIX + r'(?<![\d,.^{])10\^(\{?-?\d+\}?)[ \t]*' + _MAU_UNIT_EXP,
        _pow, seg)

    # c = 0,460kJ/kg.K (thuần text, không có gì kích hoạt math) → bọc chuẩn mẫu
    def _var_eq_unit(m):
        if not _ambig_ok(m.group(3), m.string, m.end()):
            return m.group(0)
        if re.search(r'\d[ \t]*$', m.string[:m.start()]):
            return m.group(0)
        if _lhs_blocks_unit(m.group(1), m.group(3)) or (
                len(m.group(3)) == 1 and _VAR_TAIL_RE.match(m.string, m.end())):
            return m.group(0)
        return '$%s = %s\\text{%s}$' % m.groups()
    seg = _sub_outside_math(_MAU_VAR_EQ_UNIT, _var_eq_unit, seg)

    # Lưới an toàn: LaTeX trần còn sót ngoài $ → bọc lại
    seg = _sub_outside_math(
        _RAW_LATEX_RE,
        lambda m: '%s$%s%s$' % ('' if m.group(1) else m.group(2),
                               m.group(1) or '', m.group(3)), seg)
    return seg


def _merge_exp(m):
    num_out, ws, pre, num_in, base, exp, tail = m.groups()
    unit = (pre or '') + base
    num = (num_out or '') + (num_in or '')
    # số ngoài kết thúc bằng . , thì phần số trong phải nối tiếp (vd "1," + "0")
    if num and num[-1] in '.,' and not num_in:
        return m.group(0)
    # Không có con số: chữ ĐƠN viết hoa (A biên độ, V thể tích, T chu kì) hoặc có
    # phương trình theo sau ($A^2 = x^2 + …$, $m^2 = …$) là BIẾN, không phải đơn vị
    # (từng ra \text{A}^2). "sang $m^3$" (chữ thường đứng riêng) vẫn là đơn vị.
    if not num and len(unit) == 1 and (unit.isupper() or (tail or '').strip()):
        return m.group(0)
    if unit in _MAU_UNIT_SET:
        # Không gộp số ngoài → ws là dấu cách TRƯỚC đơn vị, giữ lại ("sang $m^3$",
        # "là m/$s^2$" — từng ra "là$\text{m/s}^2$", chữ dính sát công thức).
        # Ngay sau 1 span ("$10^5$ N/$m^2$") thì bỏ để _MAU_MERGE_ADJ gộp 2 span.
        after_span = m.start() > 0 and m.string[m.start() - 1] == '$'
        lead = ws if not (num_out or after_span) else ''
        return '%s$%s\\text{%s}%s%s$' % (lead, num, unit, exp, tail or '')
    return m.group(0)


def _merge_sci(m):
    num, exp, tail, unit = m.groups()
    if unit and not _ambig_ok(unit, m.string, m.end()):
        return m.group(0)
    out = '$%s.10%s%s' % (num, exp, tail or '')
    if unit:
        out += r'\text{%s}' % unit
    return out + '$'


def _merge_trail(m):
    if not _ambig_ok(m.group(2), m.string, m.end()):
        return m.group(0)
    return '$%s\\text{%s}$' % (m.group(1), m.group(2))


def _merge_span_eq(m):
    if not _ambig_ok(m.group(3), m.string, m.end()):
        return m.group(0)
    if _eq_blocks_unit(m.group(1) + '=', m.group(3)):
        return m.group(0)
    return '$%s = %s\\text{%s}$' % (m.group(1).strip(), m.group(2), m.group(3))


def _merge_pass(text: str) -> str:
    """Các bước gộp span (1–3). Chạy trước VÀ sau bước chuẩn hoá từng vùng,
    vì bước 4 có thể sinh span mới cần kéo biến vào (V = $10^{-3}\\text{m}^3$)."""
    text = _sub_open(_MAU_MERGE_EXP, _merge_exp, text)                     # 1
    text = _sub_open(_MAU_MERGE_SCI, _merge_sci, text)                     # 2
    text = _sub_open(_MAU_MERGE_TRAIL_UNIT, _merge_trail, text)            # 2b
    text = _sub_open(_MAU_MERGE_VAR, lambda m: '$%s = %s$' % (m.group(1), m.group(2)), text)  # 3
    text = _sub_open(_MAU_MERGE_OPEN_NUM, _merge_open_num, text)
    text = _sub_open(_MAU_MERGE_SPAN_EQ, _merge_span_eq, text)
    text = _sub_open(_MAU_MERGE_SPAN_SPAN, lambda m: '$%s = %s$' % (m.group(1), m.group(2)), text)
    text = _sub_open(_MAU_MERGE_ADJ, _merge_adj, text)
    prev = None
    while prev != text:                 # "$v_{tb} =$ $\\frac{s}{t}$" · "$i = …$ $= 1,5\\text{mm}$"
        prev = text
        for rx in (_MAU_MERGE_OPEN_END, _MAU_MERGE_OPEN_START):
            text = _sub_open(rx, lambda m: '$%s %s$' % (m.group(1).rstrip(), m.group(2).lstrip()), text)
    return text


def _to_mau_line(text: str) -> str:
    """to_mau_standard cho MỘT dòng (không chứa \\n, không chứa $$ display)."""
    if not text:
        return text
    text = _merge_pass(text)
    out = []
    for part in _MAU_SPLIT.split(text):
        if not part:
            continue
        if part.startswith('$$') and part.endswith('$$') and len(part) > 4:
            out.append('$$' + _mau_fix_math_expr(part[2:-2]) + '$$')
        elif part.startswith('$') and part.endswith('$') and len(part) > 2:
            out.append('$' + _mau_fix_math_expr(part[1:-1]) + '$')
        else:
            out.append(_mau_fix_plain(part))
    return _merge_pass(''.join(out))


def to_mau_standard(text: str) -> str:
    r"""
    Đưa văn bản (đã qua unicode_to_latex + normalize_latex) về chuẩn file mẫu:
      1,0$cm^{2}$        → $1,0\text{cm}^2$
      2,0.$10^{5}$Pa     → $2,0.10^5\text{Pa}$
      g = $10\text{m/s}^2$ → $g = 10\text{m/s}^2$   (kéo biến vào span)
      25°C (text thường)  → $25^\circ\text{C}$
      $v = 5 m/s$        → $v = 5\text{m/s}$
      $2\text{lít}$      → $2\text{l}$
    Xử lý THEO TỪNG DÒNG (display $$…$$ nhiều dòng giữ nguyên khối) — regex gộp
    không được phép nuốt chữ phương án ở dòng dưới. Idempotent.
    CHỈ dùng cho đường xuất Word (AIOMT).
    """
    if not text:
        return text
    text = normalize_vn_units(text)
    out = []
    for chunk in _MAU_DISPLAY_SPLIT.split(text):
        if not chunk:
            continue
        if chunk.startswith('$$') and chunk.endswith('$$') and len(chunk) > 4:
            out.append('$$' + _mau_fix_math_expr(chunk[2:-2]) + '$$')
        else:
            out.append('\n'.join(_to_mau_line(line) for line in chunk.split('\n')))
    return ''.join(out)



# ── LaTeX → chữ Unicode đọc được (cho đường xuất PDF) ────────────────
# BẤT BIẾN: LaTeX $...$ CHỈ dành cho đường xuất WORD (add-in AIOMT chuyển
# thành công thức thật). Mọi đường khác — nhất là PDF — phải render thành
# hình hoặc hạ xuống ký tự đọc được; TUYỆT ĐỐI không để lọt \frac, \sqrt,
# \text vào file học sinh cầm trên tay.

_LATEX_TO_SYM = {}          # '\alpha' -> 'α'  (đảo _GREEK và _SYM)
for _u, _l in list(_GREEK.items()) + list(_SYM.items()):
    _LATEX_TO_SYM.setdefault(_l, _u)
_LATEX_TO_SYM[r'\circ'] = '°'
_LATEX_TO_SYM[r'\sqrt{}'] = '√'
_LATEX_TO_SYM[r'\ '] = ' '
_LATEX_TO_SYM[r'\,'] = ' '
_LATEX_TO_SYM[r'\;'] = ' '
_LATEX_TO_SYM[r'\!'] = ''
# Khớp lệnh DÀI trước (\varphi trước \phi, \Rightarrow trước \rightarrow)
_LATEX_SYM_RE = re.compile(
    '|'.join(re.escape(k) for k in sorted(_LATEX_TO_SYM, key=len, reverse=True)))
# Bảng đảo từ _SYM chỉ có MỘT tên lệnh cho mỗi ký hiệu. Mũi tên, dấu so sánh viết bằng tên khác mà thiếu ở
# đây thì bước 8 bỏ dấu \ rồi in ra chữ: "A \to B" → "A to B", "v \ge 1500" → "v ge 1500". Tên ngắn nên phải
# khớp trọn lệnh (\le không ăn đầu \left) → đổi NGAY đầu hàm, khi "\to\vec{F}" chưa bị gỡ thành "\toF⃗"
_TEN_KHAC = {'to': '→', 'longrightarrow': '→', 'uparrow': '↑', 'downarrow': '↓', 'le': '≤', 'ge': '≥', 'ne': '≠',
             'implies': '⇒', 'iff': '⇔', 'gg': '≫', 'll': '≪', 'rvert': '|', 'ell': 'ℓ', 'prime': '′',
             'dots': '…', 'ldots': '…', 'cdots': '…', 'quad': ' ', 'qquad': ' '}
_TEN_KHAC_RE = re.compile(r'\\(%s)(?![A-Za-zÀ-ỹ])' % '|'.join(_TEN_KHAC))

# CHỈ dùng chữ số và dấu — ký tự mũ/chỉ số dạng CHỮ (ₘ ₐ ₓ ⁿ) thiếu glyph
# trong Times New Roman → PDF hiện ô vuông. Chữ giữ dạng ^n / _max cho chắc.
_SUP_CHARS = {'0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵',
              '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹', '+': '⁺', '-': '⁻',
              '°': '°'}
_SUB_CHARS = {'0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄', '5': '₅',
              '6': '₆', '7': '₇', '8': '₈', '9': '₉', '+': '₊', '-': '₋'}

_GREEK_CHARS = set(_GREEK)      # {'α','β','Δ',...} — chữ cái, khác toán tử

# Ký tự đã là mũ/chỉ số — tính là "một hạng tử đơn" khi cân nhắc thêm ngoặc.
# ¹²³ nằm ở Latin-1 (U+00B9/B2/B3), TÁCH RỜI khối ⁰⁴-⁹ (U+2070+) → phải liệt kê.
# Gồm cả ^ _ vì bước phân số chạy TRƯỚC bước đổi mũ/chỉ số: lúc đó "v_0^2"
# vẫn còn dạng thô, thiếu chúng thì bị bọc ngoặc thừa → "(v₀²)/2g".
_SIMPLE_TERM = r'[0-9A-Za-zÀ-Ỹà-ỹ₀-₉⁰-⁹¹²³°.,⃗^_]+'
# Ngoặc của chỉ số / số mũ nằm trong \frac{}, \sqrt{}, \vec{} ("\frac{v}{t_{1}}") tạm viết bằng hai mã Unicode bỏ
# trống này, để luật "ruột không có ngoặc nhọn" khớp được từ trong ra ngoài
_MO, _DONG = '\ufdd0', '\ufdd1'
_NGOAC_MU_RE = re.compile(r'([\^_])\s*\{([^{}]*)\}')
# t_{khô}, 10^{-3}: vẫn là một hạng tử, khỏi thêm ngoặc; e^{-λt} thì không
_MU_GON_RE = re.compile('[\\^_]\ufdd0[-−+]?[0-9A-Za-zÀ-ỹ₀-₉⁰-⁹¹²³., ]*\ufdd1')
# Lệnh chỉ đổi kiểu chữ, đóng khung, đội mũ góc: chữ thường chỉ giữ phần ruột
_KIEU_CHU = (r'(?:text|textbf|textit|textrm|textsf|mbox|mathrm|mathbf|mathit|mathsf|mathcal|mathscr|mathbb|boldsymbol|bm|operatorname|'
             r'boxed|widehat)')
# Hệ / khối nhiều dòng: chữ thường không dựng được ngoặc lớn → viết trên một dòng
_HE_RE = re.compile(r'(?:\\left\s*(?:\\\{|\[|\.)\s*)?\\begin\s*\{(cases|array|[pbvBV]?matrix|aligned|align\*?|gathered|gather\*?|split|'
                    r'eqnarray\*?)\}\s*(?:\{[lcr| ]*\})?(.*?)\\end\s*\{\1\}(?:\s*\\right\s*(?:\\\}|\]|\.))?', re.S)


def _he_mot_dong(m) -> str:
    r"""\begin{cases} a \\ b \end{cases} → a; b. Khối chỉ để canh lề (aligned…) thì nối liền: dòng sau đã mở bằng dấu =."""
    hang = [re.sub(r'\s*(?<!\\)&\s*', ' ', h).strip() for h in re.split(r'\\\\(?:\s*\[[^\]]*\])?', m.group(2))]
    return (' ' if re.match(r'align|gather|split|eqn', m.group(1)) else '; ').join(h for h in hang if h)


# Có dấu hiệu LaTeX thật (lệnh \abc, ^{..}, _{..}) — dùng để biết đoạn text
# thường có lẫn LaTeX trần (AI đôi khi quên bọc $)
_HAS_LATEX_RE = re.compile(r'\\[A-Za-z]{2,}|\\[\[\]()]|[\^_]\{')


def has_latex(text: str) -> bool:
    """True nếu đoạn text còn lệnh LaTeX (kể cả khi không có dấu $)."""
    return bool(text) and bool(_HAS_LATEX_RE.search(text))


def _script_chars(s: str, table: dict) -> str | None:
    """Đổi chuỗi sang ký tự mũ/chỉ số Unicode; None nếu có ký tự không đổi được."""
    out = []
    for ch in s:
        if ch in table:
            out.append(table[ch])
        elif ch == ' ':
            continue
        else:
            return None
    return ''.join(out)


_NGOAC = r'\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}'             # {…} lồng tới ba tầng
_CT_TRONG_TEN_RE = re.compile(r'\$\$(.+?)\$\$|\$([^$]+)\$|\\[A-Za-z]+(?:\s*' + _NGOAC + r')*(?:\s*[_^]\s*(?:' + _NGOAC + r'|\w))*', re.S)


def viet_hoa(s: str) -> str:
    """Tên đề viết hoa, trừ công thức và chữ Hy Lạp: "Sóng có $\\lambda$" → "SÓNG CÓ $\\lambda$", "tần số góc ω" → "TẦN SỐ GÓC ω"
    (in hoa cả lệnh thì thành \\LAMBDA; in hoa ω thì thành Ω, là ôm)."""
    s = re.sub(r'\\\[(.+?)\\\]', r'$$\1$$', re.sub(r'\\\((.+?)\\\)', r'$\1$', s or ''))
    s = wrap_bare_latex(s) if '\\' in s else s
    hoa = lambda t: re.sub('[^\u0370-\u03ff\u00b5]+', lambda m: m.group().upper(), t)  # noqa: E731
    ra, cuoi = [], 0
    for m in _CT_TRONG_TEN_RE.finditer(s):
        ra += [hoa(s[cuoi:m.start()]), m.group(0)]
        cuoi = m.end()
    return ''.join(ra) + hoa(s[cuoi:])


def ten_khong_latex(s: str) -> str:
    """Tên đề dùng làm tên file: công thức thành chữ thường ("$\\lambda = \\frac{v}{f}$" → "λ = v/f")."""
    return _CT_TRONG_TEN_RE.sub(lambda m: latex_to_plain(m.group(1) or m.group(2) or m.group(0)), s or '')


def latex_to_plain(expr: str) -> str:
    r"""Hạ biểu thức LaTeX xuống chữ Unicode đọc được — lưới an toàn cho PDF.

    \frac{v_0^2}{2g} → v₀²/2g · \sqrt{2gh} → √(2gh) · \text{m/s} → m/s
    25^\circ\text{C} → 25°C · \vec{F} → F⃗ · \alpha → α · \times → ×
    """
    if not expr:
        return ''
    s = expr

    # 1) Bỏ delimiter còn sót; hệ nhiều dòng về một dòng
    s = s.replace('$$', '').replace('$', '')
    s = _HE_RE.sub(_he_mot_dong, s)
    s = re.sub(r'\\lvert(?![A-Za-z])\s*', '|', s)
    s = re.sub(r'\^\s*(?:\\prime(?![A-Za-z])|\{\s*\\prime\s*\})', '′', s)
    s = re.sub(r'\\[\[\]()]', '', s)
    #    \left \right \bigl… là ngoặc co giãn; \right ở đầu \rightarrow là tên lệnh khác, không được bỏ
    s = re.sub(r'\\(?:left|right|[bB]igg?[lrm]?)(?![A-Za-z])\s*', '', s)
    s = _TEN_KHAC_RE.sub(lambda m: _TEN_KHAC[m.group(1)], s)

    #    \frac12, \sqrt2, \vec P: viết đủ ngoặc cho các luật dưới
    s = re.sub(r'\\([dt]?frac)[ \t]*(\d)[ \t]*(\d)', r'\\\1{\2}{\3}', s)
    s = re.sub(r'\\([dt]?frac)[ \t]*(\d)[ \t]*(?=\{)', r'\\\1{\2}', s)
    s = re.sub(r'\\sqrt[ \t]*(\d)', r'\\sqrt{\1}', s)
    s = re.sub(r'\\(vec|overrightarrow|overline|bar|tilde|hat|sqrt|%s)[ \t]+([A-Za-z0])(?![A-Za-z0-9])' % _KIEU_CHU, r'\\\1{\2}', s)

    def _boc(x):                         # thêm ngoặc khi có nhiều hạng tử
        return x if re.fullmatch(_SIMPLE_TERM, _MU_GON_RE.sub('', x) or '0') else '(' + x + ')'

    def _vec(m):                         # \vec{F_{1}}: mũi tên nằm trên F, không nằm trên số 1
        goc = re.match(r'\s*([A-Za-z])(?=\s*_)', m.group(1))
        return goc.group(1) + '\u20d7' + m.group(1)[goc.end():] if goc else m.group(1) + '\u20d7'

    def _dau_tren(m):                    # \tilde{\nu} → ν̃; gạch trên TỪNG kí tự vì \overline{v^2} khác \overline{v}^2
        ruot = latex_to_plain(m.group(2).replace(_MO, '{').replace(_DONG, '}'))
        if m.group(1) in ('overline', 'bar') or not ruot:
            return re.sub(r'([^\s_^])', '\\1\u0305', ruot)
        return ruot[:1] + ('\u0303' if m.group(1) == 'tilde' else '\u0302') + ruot[1:]

    def _sqrt(m):
        return {'3': '∛', '4': '∜'}.get((m.group(1) or '').strip(), '√') + _boc(m.group(2))

    # 2–5) Gỡ từ TRONG ra ngoài, lặp tới khi hết (trước 31/12/2026 mỗi luật chỉ chạy một lượt nên "\frac{v}{t_{1}}"
    #      ra "fracvt₁", "\sqrt{\frac{a}{b}}" ra "sqrta/b")
    for _ in range(60):
        truoc = s
        s = _NGOAC_MU_RE.sub(lambda m: m.group(1) + _MO + m.group(2) + _DONG, s)
        # 2) lớp đổi kiểu chữ: \text{...} \mathrm{...} \mathcal{...}
        s = re.sub(r'\\' + _KIEU_CHU + r'\s*\{([^{}]*)\}', r'\1', s)
        # 3) vectơ: \vec{F} → F⃗ (dấu mũi tên tổ hợp); trung bình: \overline{T} → T̅
        s = re.sub(r'\\(?:vec|overrightarrow)\s*\{([^{}]*)\}', _vec, s)
        s = re.sub(r'\\(overline|bar|tilde|hat)\s*\{([^{}]*)\}', _dau_tren, s)
        s = re.sub(r'\\xrightarrow\s*(?:\[[^\]]*\]\s*)?\{([^{}]*)\}', r' →(\1) ', s)
        # 4) căn: \sqrt{2gh} → √2gh khi chỉ một hạng tử, nhiều hạng tử thì √(a + b); \sqrt[3]{x} → ∛x
        s = re.sub(r'\\sqrt\s*(?:\[([^\]]*)\])?\s*\{([^{}]*)\}', _sqrt, s)
        # 5) phân số: \frac{a}{b} → a/b
        s = re.sub(r'\\[dt]?frac\s*\{([^{}]*)\}(?:\s*\{([^{}]*)\}|(\d))',      # cả \frac{\pi}2
                   lambda m: _boc(m.group(1).strip()) + '/' + _boc((m.group(2) or m.group(3) or '').strip()), s)
        if s == truoc:                   # kẹt vì ngoặc nhọn thừa bên trong: 1{,}5 · {{v}_{0}} · {}^{14}_{6}C → bỏ ngoặc đó, làm tiếp
            if '\\' in s:
                s = re.sub(r'(\\[dt]?frac\s*|\}\s*)?(?<!\\)\{([^{}]*)\}', lambda m: m.group(0) if m.group(1) else m.group(2), s)
            if s == truoc:
                break
    s = s.replace(_MO, '{').replace(_DONG, '}')

    # 6) Ký hiệu & chữ Hy Lạp (khớp lệnh dài trước).
    #    Khoảng trắng sau lệnh là dấu KẾT THÚC TÊN LỆNH, không phải space thật:
    #    "\Delta U" nghĩa là ΔU chứ không phải "Δ U". Nhưng "\alpha + \beta"
    #    thì space quanh toán tử là thật → chỉ nuốt khi ký tự kế là chữ/số.
    def _sym(m):
        rep = _LATEX_TO_SYM[m.group(0)]
        nxt = m.string[m.end():]
        # CHỈ nuốt sau chữ cái Hy Lạp (\Delta U → ΔU). Toán tử thì space là
        # thật và phải giữ: "\times 10" → "× 10", "\geq 5" → "≥ 5"
        if rep in _GREEK_CHARS and nxt[:1] == ' ' and nxt[1:2].isalnum():
            return rep + '\x00'          # đánh dấu space cần nuốt
        return rep
    s = _LATEX_SYM_RE.sub(_sym, s)
    s = re.sub(r'\x00 ?', '', s)

    # 7) Mũ / chỉ số → ký tự Unicode; không đổi được thì giữ ^ _ cho dễ đọc.
    #    Ruột rỗng ("\vec{F}_{}", "v^{}" AI để sót) → bỏ cả dấu
    def _sup(m):
        body = m.group(1) if m.group(2) is None else m.group(2)
        if len(body) > 1 and body[0] not in '°(' and re.search(r'[-−+/·]', body) and not _script_chars(body, _SUP_CHARS):
            return '^(' + body + ')'     # 2^{-\frac{t}{T}} → 2^(-t/T); "2⁻t/T" đọc ra số khác
        return (_script_chars(body, _SUP_CHARS) or ('^' + body)) if body.strip() else ''
    def _sub(m):
        body = m.group(1) if m.group(2) is None else m.group(2)
        return (_script_chars(body, _SUB_CHARS) or ('_' + body)) if body.strip() else ''
    for _ in range(3):
        s2 = re.sub(r'\^\s*(?:\{([^{}]*)\}|([0-9A-Za-z+\-°]))', _sup, s)
        s2 = re.sub(r'_\s*(?:\{([^{}]*)\}|([0-9A-Za-z+\-]))', _sub, s2)
        if s2 == s:
            break
        s = s2

    # 8) Lệnh còn lại: bỏ dấu \ giữ tên (\sin → sin, \log → log)
    s = re.sub(r'\\([A-Za-z]+)', r'\1', s)
    s = s.replace('\\', '')

    # 9) Dọn ngoặc nhọn thừa + khoảng trắng
    s = s.replace('{', '').replace('}', '')
    s = re.sub(r'[ \t]{2,}', ' ', s)
    return s.strip()


def plain_if_latex(text: str) -> str:
    """Chỉ hạ xuống Unicode khi đoạn text thực sự còn LaTeX — text thường
    (kể cả có ký hiệu ° ² sẵn) giữ nguyên không đụng tới."""
    return latex_to_plain(text) if has_latex(text) else (text or '')


# ── Bỏ dấu tiếng Việt TRONG công thức (chỉ cho đường xuất Word/AIOMT) ─
# AIOMT không chuyển được chữ có dấu nằm trong $...$ ("v khí", "m_{đá}").
# Nặng hơn: quy tắc _is_real_math coi span có dấu tiếng Việt là "câu chữ" nên
# GỠ LUÔN dấu $ → AIOMT không hề thấy đó là công thức. Bỏ dấu trước khi chuẩn
# hoá vừa cứu được dấu $, vừa cho AIOMT chuyển trọn công thức.
# CHỈ đụng phần trong $...$ — văn xuôi ngoài công thức giữ nguyên dấu tiếng Việt.

# Dấu hiệu "đây là công thức thật": có lệnh LaTeX, chỉ số/số mũ, hoặc phép tính
# (lệnh LaTeX là r'\\[A-Za-z]+' — từng thiếu 1 dấu \ nên \text{lít} không được coi
#  là công thức → không bỏ dấu → unwrap_pseudo_math gỡ luôn $ → LaTeX thô trong Word)
_MATH_SIGNAL_RE = re.compile(r'\\[A-Za-z]+|[_^]|=\s*[-\d.,]|\d\s*[+\-*/]\s*\d')


def _deaccent_vn(s: str) -> str:
    """Bỏ dấu thanh/dấu phụ tiếng Việt: 'khí'→'khi', 'đá'→'da', 'nước'→'nuoc'.
    CHỈ bỏ dấu phụ Latin (U+0300–U+036F) — giữ nguyên mũi tên vectơ U+20D7
    và mọi ký hiệu toán khác."""
    out = unicodedata.normalize('NFD', s)
    out = ''.join(c for c in out if not ('\u0300' <= c <= '\u036f'))
    out = unicodedata.normalize('NFC', out)
    return out.replace('đ', 'd').replace('Đ', 'D')


def strip_accents_in_math(text: str, max_vn_words: int = 3) -> str:
    """Bỏ dấu tiếng Việt trong các span $...$ TRÔNG NHƯ CÔNG THỨC.

    Span là văn xuôi bị bọc nhầm $ (nhiều chữ có dấu, không có ký hiệu toán)
    thì GIỮ NGUYÊN dấu — để unwrap_pseudo_math gỡ $ như cũ, tránh đẩy cả câu
    tiếng Việt vào AIOMT và làm mất dấu văn bản.
    """
    if not text or '$' not in text:
        return text

    def _fix(m):
        whole = m.group(0)
        inner = m.group(1)
        if not _VN_DIACRITIC.search(inner):
            return whole
        # Đáp án 'A. ... B. ...' / ý 'a) ...' → là text, không đụng
        if re.search(r'(?:^|\s)(?:[A-D]\.|[a-d]\))\s', inner):
            return whole
        if not _MATH_SIGNAL_RE.search(inner):
            return whole
        vn_words = sum(1 for w in inner.split() if _VN_DIACRITIC.search(w))
        if vn_words > max_vn_words:
            return whole            # cả câu tiếng Việt → để nguyên cho unwrap
        # Đơn vị tiếng Việt trong \text{} đổi sang ký hiệu (lít→l, phút→min)
        # TRƯỚC khi bỏ dấu — tránh ra \text{lit} (chữ l·i·t nghiêng vô nghĩa)
        return whole.replace(inner, _deaccent_vn(normalize_vn_units(inner)))

    text = re.sub(r'\$\$(.+?)\$\$', _fix, text, flags=re.DOTALL)
    text = re.sub(r'\$([^$\n]+?)\$', _fix, text)
    return text


# ── LaTeX TRẦN (AI quên bọc $) → bọc $ quanh CẢ CỤM công thức ─────────
# Trước đây chỉ có lưới an toàn _RAW_LATEX_RE bọc TỪNG MẨU \text{}/\frac{} →
# "Q_{\text{toả}} < 0" thành "Q_{$\text{toả}$} < 0": công thức vỡ vụn, AIOMT
# không dịch được, chữ có dấu thoát khỏi bước bỏ dấu. Ở đây gom cả cụm token
# toán liền nhau (biến, số, toán tử, lệnh LaTeX) thành MỘT span.

# Từ tiếng Việt không dấu thường gặp — kết thúc cụm công thức
_VN_PLAIN_WORDS = {
    'va', 'la', 'hay', 'thi', 'nen', 'khi', 'voi', 'cua', 'co', 'ta', 'do',
    'neu', 'vi', 'tai', 'tu', 'den', 'ma', 'nay', 'hoac', 'con', 'cho', 'ra',
    'vao', 'theo', 'tren', 'duoi', 'sau', 'truoc', 'bang', 'nhu', 'mot', 'hai',
    'ba', 'bon', 'nam', 'tinh', 'chon', 'dung', 'sai', 'vay', 'suy', 'nhan',
    'xet', 'goi', 'lay', 'cung', 'it', 'and', 'or', 'the', 'is', 'of',
}
_BARE_STRONG_RE = re.compile(
    r'\\[A-Za-z]{2,}'
    r'|[A-Za-z0-9)}][_^]\{'                                  # x_{..}  x^{..}
    r'|(?<![A-Za-z_])[A-Za-z]_[A-Za-z0-9](?![A-Za-z0-9_])'  # v_0 t_1 3W_t (1 ký tự)
    r'|(?<![A-Za-z_0-9])[A-Za-z]_(?:[A-Z]{2}|[a-z]{2,4})(?![A-Za-z0-9_.])(?=[ \t]*[=/+\-;,)]|[ \t]*$)'  # U_MN = · W_lk/A
    r'|(?<![A-Za-z_])[A-Za-z]_[À-ỹđĐ][A-Za-zÀ-ỹđĐ]*'          # W_đ W_đmax (chỉ số chữ Việt)
    r'|[A-Za-z0-9)}]\^-?[0-9](?![A-Za-z0-9_])')              # x^2 10^-3
_BARE_ALLOWED_RE = re.compile(
    r"^[A-Za-z0-9\\{}_^=+\-*/()<>|.,'!:;\[\]~ΔΩαβγδεζηθλμνπρστφχψω"
    r"°⃗·×÷±≈≠≤≥→←⇒⇔∞√∫∑−′″]+$")
# Dòng bảng Markdown: mở bằng | VÀ (đóng bằng | hoặc có ' | ' ngăn ô). "|e_c| = N\left|…" là công thức.
_BARE_SKIP_LINE_RE = re.compile(r'^\s*(?:\|(?=.*(?:\|\s*$| \| ))|<!--|!\[)')


def _bare_tokens(seg: str) -> list:
    """Tách theo khoảng trắng ở mức ngoặc nhọn 0 (\text{toàn phần} là 1 token).
    → list (token, khoảng_trắng_theo_sau)."""
    out, cur, ws, depth = [], '', '', 0
    for ch in seg:
        if ch.isspace() and depth == 0:
            if cur:
                ws += ch
            elif out:
                out[-1][1] += ch
            else:
                out.append(['', ch])
            continue
        if ws:
            out.append([cur, ws])
            cur, ws = '', ''
        cur += ch
        if ch == '{':
            depth += 1
        elif ch == '}' and depth > 0:
            depth -= 1
    if cur or ws:
        out.append([cur, ws])
    return out


def _is_mathy(tok: str) -> bool:
    if not tok or '**' in tok or '](' in tok or tok in ('=>', '->', '<=>'):
        return False
    # Chỉ số / số mũ chứa chữ Việt hay chữ dài (W_đ, m_{nước}, Q_{toả}, v_{max}) vẫn là
    # công thức — trước đây ký tự "đ", "ư" làm cả cụm bị coi là văn xuôi, công thức
    # vỡ vụn: "W_đ $= 3W_t …$", phần còn lại (kA^2) nằm ngoài $ → AIOMT không dịch
    tok = re.sub(r'[_^](?:\{[^{}]*\}|[^\s{}\\$=+\-*/(),.;:<>|]+)', '_S', tok)
    core = re.sub(r'\\(?:text|mathrm|operatorname)\{[^{}]*\}', 'T', tok)   # chữ trong \text tuỳ ý
    core = re.sub(r'\\[A-Za-z]+', 'C', core)
    core = re.sub(r'\s+', '', core)      # dấu cách TRONG ngoặc nhọn: \frac{F - F_{ms}}{m}
    if not _BARE_ALLOWED_RE.match(core):
        return False
    # kí hiệu nguyên tố sau số khối ({}^{60}\text{Co}) không phải từ "co"
    plain = re.sub(r'(?<=_S)\\(?:text|mathrm)\{[A-Z][a-z]?\}', '', tok)
    for w in re.findall(r'[A-Za-z]+', re.sub(r'\\[A-Za-z]+', '', plain)):
        if len(w) > 3 or w.lower() in _VN_PLAIN_WORDS:
            return False
    return True


def _paren_trim(run: list) -> tuple:
    """Đẩy ngoặc ( ) lẻ và dấu câu ở hai đầu cụm ra ngoài span."""
    s = ''.join(t + w for t, w in run).rstrip()
    lead, trail = '', ''
    while True:
        changed = False
        if s and s[-1] in '.,;:':
            trail = s[-1] + trail
            s = s[:-1].rstrip()
            changed = True
        if s and s[0] in '.,;:':
            lead += s[0] + ' '
            s = s[1:].lstrip()
            changed = True
        if s.startswith('(') and s.count('(') > s.count(')'):
            lead += '('
            s = s[1:].lstrip()
            changed = True
        if s.endswith(')') and s.count(')') > s.count('('):
            trail = ')' + trail
            s = s[:-1].rstrip()
            changed = True
        # "F_ms = 2 N (" + "$\\mu = 0,2$)": ngoặc MỞ lẻ ở cuối cụm thuộc về lời chú đứng sau
        if s.endswith('(') and s.count('(') > s.count(')'):
            trail = ' (' + trail
            s = s[:-1].rstrip()
            changed = True
        if not changed:
            break
    return lead, s, trail


def _wrap_bare_segment(seg: str) -> str:
    toks = _bare_tokens(seg)
    out, i, n = [], 0, len(toks)
    while i < n:
        tok, ws = toks[i]
        if not _is_mathy(tok):
            out.append(tok + ws)
            i += 1
            continue
        j = i
        while j < n and _is_mathy(toks[j][0]):
            j += 1
        run = toks[i:j]
        text_run = ''.join(t + w for t, w in run)
        if _BARE_STRONG_RE.search(text_run):
            lead, body, trail = _paren_trim(run)
            tail_ws = text_run[len(text_run.rstrip()):]
            if body and _BARE_STRONG_RE.search(body):
                out.append('%s$%s$%s%s' % (lead, body, trail, tail_ws))
            else:
                out.append(text_run)
        else:
            out.append(text_run)
        i = j
    return ''.join(out)


def wrap_bare_latex(text: str) -> str:
    r"""Bọc $ quanh các CỤM LaTeX trần nằm ngoài $...$ (AI quên bọc):
      "Q_{\text{toả}} < 0 nên"        → "$Q_{\text{toả}} < 0$ nên"
      "(c \approx 2100\text{ J/kg})"  → "($c \approx 2100\text{ J/kg}$)"
    Chỉ bọc khi cụm có dấu hiệu LaTeX chắc chắn (\lệnh, x_{..}, x^{..}). Bỏ qua
    dòng bảng Markdown, ảnh, chú thích HTML. Idempotent."""
    if not text or not _BARE_STRONG_RE.search(text):
        return text
    lines = []
    for line in text.split('\n'):
        if _BARE_SKIP_LINE_RE.match(line) or not _BARE_STRONG_RE.search(line):
            lines.append(line)
            continue
        parts = []
        for part in _MAU_SPLIT.split(line):
            if part.startswith('$') and part.endswith('$') and len(part) > 2:
                parts.append(part)
            else:
                parts.append(_wrap_bare_segment(part))
        lines.append(''.join(parts))
    return '\n'.join(lines)


# VPT (MathvPT → MathType) dựng ảnh công thức bằng MathJax với mtextFont = Times
# New Roman: \text{} thành thẻ <text> rồi add-in tự đổi chữ thành hình — bước này
# hỏng ngẫu nhiên, chữ thành KHỐI ĐEN (29/10/2026: 72/167 công thức của 1 đề, mọi
# ô đen đều là chữ trong \text{}). \mathrm{} được MathJax vẽ bằng đường viền có
# sẵn như chữ số → không hỏng. AIOMT cũng hiểu \mathrm (tự đổi \text{ → \mathrm{).
# Các luật đơn vị bên trong vẫn làm việc với \text{}; chỉ đổi ở bước cuối.
_UPRIGHT_OK_RE = re.compile(r"(?:[A-Za-z0-9/().,:;'+|\[\] -]|\\%)+")
_TEXT_ARG_RE = re.compile(r'\\text\{([^{}]*)\}')
_MATHRM_SIMPLE_RE = re.compile(r"\\mathrm\{((?:[A-Za-z0-9/().,:;'+|\[\]-]|\\%)+)\}")


def _text_cmd_to_mathrm(m) -> str:
    inner = m.group(1)
    if not inner.strip() or not _UPRIGHT_OK_RE.fullmatch(inner):
        return m.group(0)               # còn chữ có dấu / lệnh lạ → giữ \text
    # Dấu cách trong \mathrm bị math mode bỏ; ~ và "\ " lại sinh <text> → dùng \;
    return r'\;'.join(r'\mathrm{%s}' % w if w else '' for w in re.split(r' +', inner))


def text_to_mathrm(text: str) -> str:
    r"""Trong $...$: \text{cm} → \mathrm{cm}, \text{ den } → \;\mathrm{den}\;.
    Idempotent; phần ngoài $ không đụng."""
    if not text or r'\text{' not in text:
        return text
    return ''.join(_TEXT_ARG_RE.sub(_text_cmd_to_mathrm, p) if p.startswith('$') else p
                   for p in _MAU_SPLIT.split(text))


# ── Khối $$…$$ nhiều dòng + tên hàm viết chữ thẳng (20/12/2026, EBOOK IPclass 12 tập 2) ──
_DISPLAY_BLOCK_RE = re.compile(r'\$\$(.+?)\$\$', re.S)
_ALIGN_ENV_RE = re.compile(
    r'^\s*\\begin\{(aligned|align\*?|gathered|gather\*?|split|eqnarray\*?)\}(.*)\\end\{\1\}\s*$',
    re.S)
_VN_ACCENT_CH_RE = re.compile(r'[À-ỹ]')


def flatten_display_blocks(text: str) -> str:
    r"""Khối $$…$$ viết trên NHIỀU DÒNG → mỗi phương trình một khối $$…$$ trên một dòng.

    Các bước sau làm việc theo TỪNG DÒNG nên không biết dòng giữa khối đã là công thức:
    wrap_bare_latex chèn thêm `$` vào → `$$\begin{aligned} u &= $U_0\cos…$ \end{aligned}$$`
    (AIOMT / VPT không dịch được, và cổng soát không thấy). Môi trường xếp hàng (aligned,
    gathered, split…) tách thành từng phương trình, bỏ dấu `&`; môi trường khác (cases,
    matrix…) chỉ gom về một dòng. Ruột có dòng trống / chữ có dấu = `$$` lệch cặp → để yên."""
    if '$$' not in (text or ''):
        return text

    def one(m):
        body = m.group(1)
        if '\n' not in body and '\\begin{' not in body:
            return m.group(0)
        if re.search(r'\n[ \t]*\n', body) or _VN_ACCENT_CH_RE.search(body) or len(body) > 2000:
            return m.group(0)
        env = _ALIGN_ENV_RE.match(body)
        if env:
            rows = [' '.join(re.sub(r'(?<!\\)&', '', r).split())
                    for r in re.split(r'\\\\(?:\[[^\]\n]*\])?', env.group(2))]
            rows = [r for r in rows if r]
            if rows:
                return '\n\n'.join(f'$${r}$$' for r in rows)
        return '$$' + ' '.join(body.split()) + '$$'

    return _DISPLAY_BLOCK_RE.sub(one, text)


_FUNC_TEXT_RE = re.compile(
    r'(?P<pre>.?)\\(?:text|mathrm|textrm|operatorname|mathit)\{\s*'
    r'(?P<fn>arcsin|arccos|arctan|sin|cos|tan|cot|ln|log)\s*\}(?=(?P<nxt>[A-Za-z])?)',
    re.I | re.S)
_COS_SPLIT_RE = re.compile(r'[Cc]\\(?:text|mathrm)\{os\}(?=([A-Za-z])?)')


def fix_func_names(text: str) -> str:
    r"""Tên hàm AI viết bằng chữ thẳng → lệnh LaTeX: `\text{cos}`, `\mathrm{Cos}` → `\cos`;
    "cos" bị đọc vỡ `NBSC\text{os}(\omega t)` → `NBS\cos(\omega t)`. Riêng `tan` ngay sau
    con số giữ nguyên (có thể là "tấn" đã bỏ dấu)."""
    if '{' not in (text or ''):
        return text

    def _fn(m):
        fn = m.group('fn').lower()
        if fn == 'tan' and m.group('pre').isdigit():
            return m.group(0)
        return m.group('pre') + '\\' + fn + (' ' if m.group('nxt') else '')

    text = _FUNC_TEXT_RE.sub(_fn, text)
    return _COS_SPLIT_RE.sub(lambda m: '\\cos' + (' ' if m.group(1) else ''), text)


# ══ Công thức Vật lí CT GDPT 2018 dễ hỏng (23/12/2026) ═══════════════════════════════════
# Đo bằng danh mục test_data/cong_thuc_gdpt2018.txt (lớp 10–12 + chuyên đề), mỗi công thức ở
# 4 dạng viết. Các LOẠI lỗi bịt ở đây — xem CLAUDE.md mục 15.11:
#   L1  biến bị hiểu là đơn vị      S = 4A (4 lần biên độ ≠ 4 ampe), t = 2T, 2g(h_1 - h_2), A^{1/3}
#   L2  kí hiệu độ                  27^0C, 27^oC, 30^0, 27\,^{\circ}C
#   L3  kí hiệu hạt nhân            ²³⁵₉₂U, ⁰₋₁e (⁰ từng thành dấu độ), ^{2}_{1}H đứng sau dấu +
#   L4  công thức gõ bằng Unicode   x = Acos(ωt + φ), W_đ = ½mv², $∆l$, $R = 10 Ω$
#   L5  đơn vị sau π, sau ), μ      20\pi cm/s, 5\cos(4\pi t) cm, 0,6\mu m, N.m^2/C^2
#   L6  lệnh AIOMT/VPT không hiểu   \mathscr, \tg, \SI{}{}, \tag, \left\{ \begin{array}…\right.
#   L7  chữ tiếng Việt giữa công thức  300\text{ vòng/phút} = 5\text{ vòng/s} (không bỏ dấu, đưa ra ngoài)
#   L8  dấu $ đóng bị hiểu là dấu mở  $v =$ 5 m/s và $t$ → "$$v = 5 m/s va $t$" (xem _sub_open)

_TEXT_ARG_ANY_RE = re.compile(r'\\(?:text|mathrm|operatorname|mathbf|textbf|mathcal)\{[^{}]*\}')
_AMBIG_UNIT_LETTERS = 'AT'
# Đơn vị 1 chữ CHỈ đi với vế trái nhất định: ampe ↔ I, tesla ↔ B, culông ↔ q, fara ↔ C,
# henry ↔ L, giờ ↔ t, lít ↔ V, gam ↔ m. Vế trái khác ("S = 4A", "t = 2T", "H = 2h") → là biến.
_UNIT_LHS_ONLY = {'A': 'Ii', 'T': 'B', 'C': 'qQe', 'F': 'C', 'H': 'L',
                  'h': 'tT', 'l': 'V', 'L': 'V', 'g': 'mM'}
# Đơn vị 1 chữ KHÔNG đi với vế trái này: "M = 2m", "S = 2s", "A = 2W" (2 lần cơ năng)
_UNIT_LHS_NOT = {'m': 'mM', 's': 'sSdx', 'W': 'AQEW'}
_AMBIG_SLASH = set('ATCFHVNWhlgsm')
_LHS_SYM_RE = re.compile(
    r"(?:\\(?:Delta|delta)\s*)?(?:\\(?:vec|overrightarrow|overline|bar)\{)?"
    r"(\\[A-Za-z]+|[A-Za-z])\}?(?:_\{[^{}]*\}|_[A-Za-z0-9]|'|\\prime)*")
_BIG_PAREN = r'\\(?:left|[bB]igg?l?)[ \t]*'
# Dính LIỀN sau chữ: 2g(h_1 - h_2), 2A\cos\varphi, 2A\left(1 - \cos\alpha\right). Có dấu cách thì KHÔNG
# phải: "s = 10 m (\Delta t = 2 s)", "P = 60 W (\cos\varphi = 1)", "100 N \cos 30^\circ" là đơn vị.
_VAR_TAIL_RE = re.compile(
    r'\(|\\(?:cos|sin|tan|cot|sqrt|frac|vec|overrightarrow|ln|log|lg|mu|varepsilon|Phi|sigma|tau|eta)(?![A-Za-z])')
_VAR_BIG_TAIL_RE = re.compile(_BIG_PAREN + r'[(\[]')
# Riêng BIÊN ĐỘ, con số viết liền "2A": 2A (1 - \cos\alpha), 2A \cos\varphi, 2A|\cos\varphi|
_AMP_TAIL_RE = re.compile(
    r'[ \t]*(?:' + _BIG_PAREN + r')?(?:\\(?:cos|sin)(?![A-Za-z])|\|[ \t]*\\(?:cos|sin)(?![A-Za-z])|'
    r'[(\[](?=[^$]*?\\(?:cos|sin|sqrt)(?![A-Za-z])))')
_NOTE_REL_RE = re.compile(
    r'[=<>≈≤≥≠⊥±:]|\\(?:approx|geq?|geqslant|leq?|leqslant|neq?|perp|parallel|pm|text|mathrm|to|rightarrow|Rightarrow)(?![A-Za-z])')


def _paren_note(s: str) -> bool:
    """Trong ngoặc mở ĐẦU TIÊN của s có dấu quan hệ hay chữ thường (\\text) → là lời chú
    "(\\alpha = 60^\\circ)", "(\\text{hiệu dụng})" chứ không phải thừa số nhân."""
    m = re.search(r'[(\[]', s)
    if not m:
        return False
    depth, i = 0, m.start()
    for i in range(m.start(), len(s)):
        depth += (s[i] in '([') - (s[i] in ')]')
        if depth == 0:
            break
    return bool(_NOTE_REL_RE.search(s[m.start():i]))


_UNIT_AFTER_SLASH_RE = re.compile(r'/\(?(?:' + _MAU_UNIT_ALT + r')(?![A-Za-z])')
_LONE_VAR_CACHE = {}


def _lone_var_re(u: str):
    if u not in _LONE_VAR_CACHE:
        _LONE_VAR_CACHE[u] = re.compile(r'(?<![A-Za-z\\0-9}.,_^{])%s(?![A-Za-z{])' % u)
    return _LONE_VAR_CACHE[u]


def _direct_lhs(expr: str, num_start: int):
    """Kí hiệu vế trái của "X = <số>…" (X đứng NGAY trước dấu =); None khi không phải dạng đó."""
    head = expr[:num_start].rstrip()
    if not head.endswith('='):
        return None
    head = head[:-1]
    cut = max(head.rfind(';'), head.rfind('='), head.rfind('$'), head.rfind(', ') + 1 if ', ' in head else -1)
    for sep in ('\\Rightarrow', '\\Leftrightarrow', '\\rightarrow', '\\to ', '\\quad', '=>'):
        p = head.rfind(sep)
        if p >= 0:
            cut = max(cut, p + len(sep) - 1)
    m = _LHS_SYM_RE.fullmatch(head[cut + 1:].strip())
    return m.group(1) if m else None


def _lhs_blocks_unit(lhs, unit: str) -> bool:
    if lhs is None or len(unit) != 1:
        return False
    if unit in _UNIT_LHS_ONLY:
        return lhs not in _UNIT_LHS_ONLY[unit]
    if unit in _UNIT_LHS_NOT:
        return lhs in _UNIT_LHS_NOT[unit]
    return False


_LINK_QTY_RE = re.compile(                           # mắt xích "số + đơn vị": 1,5\text{s} · 20 cm · 2000 cm^3
    # MỘT con số thôi: "q = 0,5.120 s = 60 C" là tích (dòng điện × thời gian), không phải thời gian
    r'[-+]?(?:0\.\d+|\d+(?:,\d+)?)(?:\.10\^\{?-?\d+\}?)?[ \t]*(?:\\text\{[ \t]*)?(' + _MAU_UNIT_ALT + r')[ \t]*\}?((?:\^\{?-?\d+\}?)?)')
_LEN_UNITS = {'m', 'cm', 'mm', 'dm', 'km', 'nm'}
_TIME_UNITS = {'s', 'ms', 'min', 'h'}
# Mắt xích loại nào thì chữ đứng sau chắc chắn là BIẾN: thời gian = …T (chu kì), độ dài = …A (biên độ),
# độ dài = …h (độ cao), …l (chiều dài). Gam, culông, fara, henry: không suy từ mắt xích ("2m = 400 g").
_LINK_VAR = {'T': _TIME_UNITS, 'A': _LEN_UNITS, 'h': _LEN_UNITS, 'l': _LEN_UNITS, 'L': _LEN_UNITS}
_CLAUSE_SPLIT_RE = re.compile(r'\\(?:Left)?[rR]ightarrow|\\q?quad|;')


def _eq_blocks_unit(head: str, unit: str) -> bool:
    """head kết thúc bằng "=" (ngay trước con số): chữ sau con số có phải BIẾN không.
    Dãy bằng nhau thì xét cả mắt xích "số + đơn vị" đứng trước, vì hai vế cùng một đại lượng:
      "Δt = 1,5 s = 1,5T", "20 cm = 4A"  → biến (thời gian ≠ tesla, độ dài ≠ ampe)
      "500 mA = 0,5 A", "7200 s = 2 h"   → đơn vị (cùng loại)
      "W = 0,5 J = 2A"                   → theo kí hiệu đầu dãy (công, không phải ampe)."""
    if len(unit) != 1 or unit not in _UNIT_LHS_ONLY:
        return _lhs_blocks_unit(_direct_lhs(head, len(head)), unit)
    head = head.rstrip()
    while head.endswith('='):
        body = head[:-1]
        cut = body.rfind('=')
        parts = _CLAUSE_SPLIT_RE.split(body[cut + 1:])
        link = _LINK_QTY_RE.fullmatch(parts[-1].strip())
        if not link:
            break
        prev, exp = link.groups()
        if prev[-1] == unit or (prev in _TIME_UNITS and unit == 'h'):
            return False
        if not exp and prev in _LINK_VAR.get(unit, ()):
            return True
        if cut < 0 or len(parts) > 1:                  # đầu công thức / mệnh đề mới: không còn gì để suy
            return False
        head = body[:cut + 1].rstrip()
    return _lhs_blocks_unit(_direct_lhs(head, len(head)), unit)


def _var_not_unit(expr: str, start: int, end: int, unit: str) -> bool:
    """Chữ đơn đứng sau con số là BIẾN chứ không phải đơn vị (L1)."""
    tail = expr[end:]
    if _VAR_TAIL_RE.match(tail):                       # 2g(h_1 - h_2), 2A\cos\varphi
        return True
    if _VAR_BIG_TAIL_RE.match(tail) and not _paren_note(tail):       # 2A\left(1 - \cos\alpha\right)
        return True
    if unit == 'A' and end - start == 2 and _AMP_TAIL_RE.match(tail) and not (
            re.match(r'[ \t]*(?:\\[A-Za-z]+[ \t]*)?[(\[]', tail) and _paren_note(tail)):
        k = re.search(r'[\d.,]*$', expr[:start + 1]).start()
        # "220V.2A \cos\varphi" (nhân hai đại lượng), "I = 2A \cos…" thì vẫn là ampe
        if not re.search(r'(?:[.·×]|\\cdot|\\times)[ \t]*$', expr[:k]) and _direct_lhs(expr, k) not in ('I', 'i'):
            return True
    if tail.startswith('^') and not re.match(r'\^\{?-?\d+\}?(?![/\d])', tail):
        return True                                    # A^{1/3}, A^{\frac{1}{3}}
    if tail.startswith('/') and unit in _AMBIG_SLASH and not _UNIT_AFTER_SLASH_RE.match(tail):
        return True                                    # 3T/4, 3s/t
    if expr[start] == '}':
        return False
    k = start
    while k > 0 and (expr[k - 1].isdigit() or expr[k - 1] in '.,'):
        k -= 1
    if tail.startswith(')') and expr[max(0, k - 2):k] == '/(':
        return True                                    # v_0^2/(2g), Q^2/(2C): mẫu số "2 × biến"
    if _inside_sqrt(expr, k):
        return True                                    # \sqrt{2h/g}, \sqrt{2gh}: trong căn không có đơn vị trần
    if _UNIT_PRODUCT_RE.match(tail):                   # 1 Wb = 1 T.m^2, 1 C = 1 A.1 s: tích các đơn vị
        return False
    return _eq_blocks_unit(expr[:k], unit)


_UNIT_PRODUCT_RE = re.compile(
    r'[ \t]*(?:\.|\\cdot)[ \t]*(?:1[ \t]*)?(?:\\text\{)?(?:' + _MAU_UNIT_ALT + r')(?![A-Za-z_(\\])')


def _inside_sqrt(expr: str, pos: int) -> bool:
    depth = 0
    for i in range(pos - 1, -1, -1):
        c = expr[i]
        if c == '}':
            depth += 1
        elif c == '{':
            if depth:
                depth -= 1
            elif re.search(r'\\sqrt(?:\[[^\]]*\])?[ \t]*$', expr[:i]):
                return True
    return False


_PI_UNITS = r'rad/s|rad|cm/s|mm/s|m/s|cm|mm|kHz|MHz|Hz'
_AFTER_PAREN_UNITS = r'cm/s|mm/s|m/s|rad/s|cm|mm|rad|mA|mV|kV|Wb'
_UNIT_CONT_SLASH_RE = re.compile(
    r'(\\text\{[^{}]+\}(?:\^\{?-?\d+\}?)?\)?[ \t]*/[ \t]*\(?)(' + _MAU_UNIT_ALT + r')(?![A-Za-zµμΩÀ-Ỹà-ỹ}_(])')
_UNIT_CONT_DOT_RE = re.compile(
    r'(\\text\{[^{}]+\}(?:\^\{?-?\d+\}?)?[ \t]*\.[ \t]*)(' + _MAU_UNIT_ALT + r')(?=\^\{?-?\d|\)|/)')


def _units_after_symbols(expr: str) -> str:
    r"""Đơn vị đứng sau kí hiệu chứ không sau chữ số (L5): 0,6\mu m · 20\pi cm/s ·
    5\cos(4\pi t) cm · \text{N.m}^2/C^2 · \text{J}/(kg.K)."""
    expr = re.sub(r'(\d)[ \t]*\\mu[ \t]*([mFCAHsTVWJgl])(?![A-Za-z_^{(\\])', r'\1\\mu\\text{\2}', expr)
    expr = re.sub(r'(\\pi(?:\^\{?\d\}?)?)[ \t]*(' + _PI_UNITS + r')(?![A-Za-z_}])', r'\1\\text{\2}', expr)
    expr = re.sub(r'\)[ \t]*(' + _AFTER_PAREN_UNITS + r')(?![A-Za-z_}(])', r')\\text{\1}', expr)
    if '=' in expr:                                    # R = 1,2.10^{-15}A^{1/3} m: đơn vị cuối công thức sau số mũ
        def _tail_unit(m):
            # a_{max} = \omega^2 A, W = \frac{1}{2}U^2 C: cơ số là KÍ HIỆU → chữ sau là biến.
            # Cơ số là con số (I = 10^{-3} A, m = 100.2^{-3} g) thì vẫn là đơn vị.
            u = m.group(2)
            if len(u) == 1 and u in _UNIT_LHS_ONLY and not re.search(r'\d$', expr[:m.start()]):
                if _direct_lhs(expr, expr.rindex('=') + 1) not in tuple(_UNIT_LHS_ONLY[u]):
                    return m.group(0)
            return r'%s\text{%s}' % (m.group(1), u)
        expr = re.sub(r'(\^(?:\{[^{}]*\}|\d))[ \t]+(' + _MAU_UNIT_ALT + r')[ \t]*$', _tail_unit, expr)
    if '=' in expr:                                    # x = 10 + 5t (m) · v = 5 + 2t (m/s)
        expr = re.sub(r'(?<=[A-Za-z0-9)}])[ \t]+\((' + _MAU_UNIT_ALT + r')\)[ \t]*$', r' \\text{(\1)}', expr)
    if re.search(r'\\(?:cos|sin)(?![A-Za-z])', expr):
        expr = re.sub(r'\)[ \t]+([VAmN])[ \t]*$', r')\\text{\1}', expr)
        expr = re.sub(r'\)[ \t]*\([ \t]*(cm|mm|m|V|A|mA|mV|rad|N|Wb)[ \t]*\)[ \t]*$', r')\\text{(\1)}', expr)
    m = re.search(r'(?:^|[;,][ \t]*)([A-Za-z])(?:_\{?\w+\}?)?[ \t]*=[^=;]*\\pi[ \t]+([A-Za-z])[ \t]*$', expr)
    if m and m.group(1) in _UNIT_LHS_ONLY.get(m.group(2), ''):
        expr = expr[:m.start(2)].rstrip() + r'\text{%s}' % m.group(2)
    expr = re.sub(r'(\\text\{[A-Za-z]+)\}[ \t]*\\cdot[ \t]*(' + _MAU_UNIT_ALT + r')(?![A-Za-zµμΩÀ-Ỹà-ỹ}_^(])',
                  r'\1.\2}', expr)
    prev = None
    while prev != expr:
        prev = expr
        expr = _UNIT_CONT_SLASH_RE.sub(r'\1\\text{\2}', expr)
        expr = _UNIT_CONT_DOT_RE.sub(r'\1\\text{\2}', expr)
    # \text{Wb}/\text{m}^2 → \text{Wb/m}^2 (trước đây chỉ gộp ở lần chạy thứ hai)
    return re.sub(r'\\text\{([^{}]+)\}/\\text\{([^{}]+)\}', r'\\text{\1/\2}', expr)


_THIN_SP = r'(?:\\[,;:!]|\\ |~|\\quad(?![A-Za-z])|\\(?:text|mathrm)\{[ \t]*\}|[ \t])*'
_DEG_C_RE = re.compile(
    r'(?<=\d)' + _THIN_SP + r'\^[ \t]*\{?[ \t]*(?:\\circ|\\(?:text|mathrm)\{o\}|o|0)[ \t]*\}?[ \t]*'
    r'(?:\\(?:text|mathrm)\{[ \t]*([CF])[ \t]*\}|([CF]))(?![A-Za-z_])')
_DEG_O_RE = re.compile(r'(?<=\d)' + _THIN_SP + r'\^[ \t]*\{?[ \t]*(?:\\(?:text|mathrm)\{o\}|o)[ \t]*\}?(?![A-Za-z0-9])')
_DEG_SP_RE = re.compile(r'(?<=\d)' + _THIN_SP + r'(?=\^[ \t]*\{?[ \t]*\\circ)')
_DEG_ZERO_EXP_RE = re.compile(r'(?<![\d.,^_{])(\d{1,3}(?:,\d+)?)\^\{?0\}?(?![\d,.A-Za-z{])')


def _degree_forms(expr: str) -> str:
    r"""Kí hiệu độ viết kiểu MathType / AI (L2): 27^0C · 27^oC · 27\,^{\circ}C · 27^{\text{o}}\text{C}
    → 27^\circ\text{C};  30^0 · 60^o → 30^\circ (trừ 10^0, 2^0)."""
    if '^' not in expr:
        return expr
    expr = _DEG_C_RE.sub(lambda m: r'^\circ\text{%s}' % (m.group(1) or m.group(2)), expr)
    expr = _DEG_O_RE.sub(lambda m: r'^\circ', expr)
    expr = _DEG_SP_RE.sub('', expr)
    return _DEG_ZERO_EXP_RE.sub(
        lambda m: m.group(0) if m.group(1) in ('10', '2') else m.group(1) + r'^\circ', expr)


_FN_ALIAS = {'tg': 'tan', 'cotg': 'cot', 'ctg': 'cot', 'arctg': 'arctan'}
_CASES_RE = re.compile(
    r'\\left[ \t]*\\\{[ \t]*\\begin\{(array|matrix|aligned|gathered)\}(?:\{[lcr| ]+\})?(.*?)'
    r'\\end\{\1\}[ \t]*\\right[ \t]*\.', re.S)
_PRESCRIPT_RE = re.compile(
    r'(^|[\s+=(,;])([\^_]\{?-?\d+\}?[\^_]\{?-?\d+\}?)(?=[ \t]*(?:\\(?:text|mathrm)\{)?[A-Za-z\\])')
_PRESCRIPT1_RE = re.compile(r'(^|[\s+=(,;])(\^\{?\d+\}?)(?=[ \t]*\\(?:text|mathrm)\{[A-Z])')
_THIN_BEFORE_UNIT_RE = re.compile(
    r'([\d}])[ \t]*(?:\\[,:!]|\\ |~|\\quad(?![A-Za-z]))+[ \t]*'
    r'(?=\\(?:text|mathrm)\{|\\mu(?![A-Za-z])|\\Omega(?![A-Za-z])|(?:' + _MAU_UNIT_ALT + r')(?![A-Za-zµμΩÀ-Ỹà-ỹ}_])'
    # "Q > 0\, A < 0": chữ đem so sánh là BIẾN (\, ở đây là dấu phẩy Pandoc thoát)
    r'(?![ \t]*(?:\\?[<>]|\\(?:le|ge|ne|leq|geq|neq)(?![A-Za-z]))))')


def _std_cmds(expr: str) -> str:
    r"""Lệnh AIOMT / VPT không hiểu hoặc hiểu sai → dạng chuẩn tương đương (L6). Idempotent."""
    if '\\' not in expr and '~' not in expr and 'Å' not in expr:
        return expr
    expr = re.sub(r'\\mathscr(?![A-Za-z])', r'\\mathcal', expr).replace('\u2212', '-')
    expr = re.sub(r'\\[dt]frac(?![A-Za-z])', r'\\frac', expr)
    expr = re.sub(r'\\(?:operatorname|text|mathrm)\{[ \t]*(cotg|ctg|arctg|tg)[ \t]*\}[ \t]*|\\(cotg|ctg|arctg|tg)(?![A-Za-z])[ \t]*',
                  lambda m: '\\' + _FN_ALIAS[m.group(1) or m.group(2)] + ' ', expr)
    expr = re.sub(r'\\operatorname\{[ \t]*(arcsin|arccos|arctan|sin|cos|tan|cot|ln|log|lg|max|min)[ \t]*\}[ \t]*',
                  r'\\\1 ', expr)
    # siunitx
    expr = re.sub(r'\\(?:si|unit)\{[ \t]*\\(celsius|degreeCelsius|ohm|degree|micro)[ \t]*\}', r'\\\1', expr)
    expr = re.sub(r'\\(?:celsius|degreeCelsius)(?![A-Za-z])', r'^\\circ\\text{C}', expr)
    expr = re.sub(r'\\(?:degree|textdegree)(?![A-Za-z])', r'^\\circ', expr)
    expr = re.sub(r'\\ohm(?![A-Za-z])', r'\\Omega', expr)
    expr = re.sub(r'\\micro(?![A-Za-z])', r'\\mu', expr)
    expr = re.sub(r'\\(?:SI|qty)\{([^{}]*)\}\{([^{}]*)\}',
                  lambda m: re.sub(r'^(\d+)\.(\d+)$', r'\1,\2', m.group(1).strip()) + ' ' + m.group(2).strip(), expr)
    expr = re.sub(r'\\(?:si|unit)\{([^{}]*)\}',
                  lambda m: m.group(1) if m.group(1).lstrip().startswith(('^', '\\')) else r'\text{%s}' % m.group(1).strip(), expr)
    # đánh số, chữ đậm
    tags = re.findall(r'\\tag\*?\{([^{}]*)\}', expr)
    if tags:
        expr = re.sub(r'\\tag\*?\{[^{}]*\}[ \t]*', '', expr).rstrip() + r' \quad (%s)' % tags[0]
    expr = re.sub(r'\\(?:label\{[^{}]*\}|nonumber(?![A-Za-z])|notag(?![A-Za-z]))[ \t]*', '', expr)
    expr = re.sub(r'\\(?:textbf|bm)(?=\{)', r'\\mathbf', expr)
    expr = re.sub(r'\\textit\{([^{}]*)\}', r'\1', expr)
    expr = re.sub(r'\\textrm(?=\{)', r'\\text', expr)
    # \triangle l (AI dùng tam giác thay Δ) — giữ \triangle ABC
    expr = re.sub(r'\\vartriangle(?![A-Za-z])', r'\\Delta', expr)
    expr = re.sub(r'\\triangle[ \t]*(?=(?:[A-Za-z]|\\ell|\\varphi|\\Phi)(?![A-Za-z]))', r'\\Delta ', expr)
    # \frac12 → \frac{1}{2}, \sqrt2 → \sqrt{2}
    expr = re.sub(r'\\frac[ \t]*(\d)[ \t]*(\d)', r'\\frac{\1}{\2}', expr)
    expr = re.sub(r'\\frac[ \t]*(\d)[ \t]*\{', r'\\frac{\1}{', expr)
    expr = re.sub(r'\\sqrt[ \t]*(\d)', r'\\sqrt{\1}', expr)
    # "~" trong \text / \mathrm → VPT sinh thẻ <text> (ô đen)
    expr = re.sub(r'\\(text|mathrm)\{[ \t]*~+[ \t]*', r'\\\1{', expr)
    expr = re.sub(r'\\text\{[ \t]*[ÅÅ][ \t]*\}|\\AA(?![A-Za-z])|[ÅÅ]', r'\\mathring{A}', expr)
    # hệ phương trình kiểu MathType → cases (không mất ngoặc nhọn lớn)
    expr = _CASES_RE.sub(lambda m: r'\begin{cases}%s\end{cases}' % m.group(2), expr)
    # kí hiệu hạt nhân đứng sau dấu + / mũi tên: thêm {} để chỉ số không bám vào dấu
    expr = _PRESCRIPT_RE.sub(r'\1{}\2', expr)
    expr = _PRESCRIPT1_RE.sub(r'\1{}\2', expr)
    # khoảng trắng mỏng giữa số và đơn vị: 10\,\text{m/s} · 10~\Omega · 300\,K
    return _THIN_BEFORE_UNIT_RE.sub(r'\1', expr)


# ── L4: kí hiệu Unicode → LaTeX ───────────────────────────────────────────────────────
_SCRIPT_CAP = {'ℰ': 'E', 'ℱ': 'F', 'ℋ': 'H', 'ℐ': 'I', 'ℒ': 'L', 'ℳ': 'M', 'ℛ': 'R', 'ℬ': 'B'}
_UNI_EXTRA = {'−': '-', 'µ': r'\mu', 'Ω': r'\Omega', 'ℓ': r'\ell', 'Å': r'\mathring{A}',
              '℃': r'^\circ\text{C}', '℉': r'^\circ\text{F}'}
_UNI_TRIG = (set(_GREEK) | set(_SYM) | set(_SUP) | set(_SUB) | set('⃗⃑√µΩℓ℃') | set(_SCRIPT_CAP)) - set('•∙')
_SUP_DIGITS = '⁰¹²³⁴⁵⁶⁷⁸⁹'
_SUB_DIGITS = '₀₁₂₃₄₅₆₇₈₉'
_NUC_SYM = r'([A-Z][a-z]?|[npeαβγν])(?![A-Za-zÀ-ỹ])'
_NUC_UNI_RE = re.compile(
    r'(?<![\w)\]}⁻⁺])(?:([%s]+)([₊₋]?[%s]+)|([₊₋]?[%s]+)([%s]+))[ \t]?%s'
    % (_SUP_DIGITS, _SUB_DIGITS, _SUB_DIGITS, _SUP_DIGITS, _NUC_SYM))
_NUC_UNI_A_RE = re.compile(
    r'(?<![\w)\]}⁻⁺%s])([%s]{1,3})([A-Z][a-z]?)(?![A-Za-zÀ-ỹ])' % (_SUP_DIGITS, _SUP_DIGITS))
_FN_NAMES = r'arcsin|arccos|arctan|sin|cos|tan|cot|ln|lg|log'
_FN_IN_RUN_RE = re.compile(r'(?<![a-z\\])(' + _FN_NAMES + r')(?=[(\\^\d\s]|$)')
_FN_TOKEN_RE = re.compile(r'^(?:' + _FN_NAMES + r')$')
_OPISH_RE = re.compile(r'^[=+\-−–*/<>≈≤≥≠⇒⇔→∼∝|(]+$')
_NUM_END_RE = re.compile(r'(?:\d|\\pi|\)|\})$')
_LAST_ATOM_RE = re.compile(r'(\\[A-Za-z]+ ?|[A-Z]{2}|[A-Za-z])$')


def _has_uni_trigger(s: str) -> bool:
    return any(c in _UNI_TRIG or 0x1D400 <= ord(c) <= 0x1D7FF for c in s)


def _nuclide_uni(e: str) -> str:
    r"""²³⁵₉₂U · ₉₂²³⁵U · ⁰₋₁e · ⁶⁰Co → {}^{235}_{92}\text{U} … (L3). Phải chạy TRƯỚC khi ⁰ bị
    hiểu là dấu độ."""
    def _d(s):
        return ''.join(_SUP.get(c) or _SUB.get(c) or c for c in s)

    def _sym(s):
        if s in _GREEK:
            return _GREEK[s]
        return r'\text{%s}' % s if s[0].isupper() else s

    def _full(m):
        a, z = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
        return '{}^{%s}_{%s}%s' % (_d(a), _d(z), _sym(m.group(5)))
    e = _NUC_UNI_RE.sub(_full, e)
    return _NUC_UNI_A_RE.sub(lambda m: '{}^{%s}%s' % (_d(m.group(1)), _sym(m.group(2))), e)


def _root_arg(e: str, i: int):
    """Đối số của dấu √ bắt đầu ở e[i] → (chuỗi đối số, vị trí kết thúc) hoặc None."""
    j = i + 1 if e[i:i + 1] in (' ', '\t') else i
    if e[j:j + 1] == '(':
        depth = 0
        for k in range(j, len(e)):
            depth += (e[k] == '(') - (e[k] == ')')
            if depth == 0:
                return e[j + 1:k], k + 1
        return None
    m = re.match(r'\d+(?:[.,]\d+)?', e[j:])
    if m:
        k = j + m.end()
        # √2gh, √3kT: chữ theo sau thuộc về căn — trừ đơn vị (5√2 cm) và tên hàm (220√2cos)
        w = re.match(r'[A-Za-z]{2,3}(?![A-Za-zÀ-ỹ(])', e[k:])
        if w and w.group(0) not in _MAU_UNIT_SET and not re.match(_FN_NAMES, w.group(0)):
            k += w.end()
        return e[j:k], k
    m = re.match(r'[A-Za-zα-ωΔ]{1,3}(?![A-Za-zÀ-ỹ])', e[j:])
    return (e[j:j + m.end()], j + m.end()) if m else None


def _uni_expr(e: str) -> str:
    r"""Kí hiệu Unicode trong MỘT biểu thức → lệnh LaTeX (không thêm dấu $):
    ω²A → \omega^2A · v₀ → v_0 · ½ → \frac{1}{2} · √(2gh) → \sqrt{2gh} · F⃗ → \vec{F}."""
    e = _nuclide_uni(e)
    out = []
    i, n = 0, len(e)

    def _wrap_last(cmd):
        buf = ''.join(out)
        m = _LAST_ATOM_RE.search(buf)
        if m:
            out[:] = [buf[:m.start()] + '%s{%s}' % (cmd, m.group(1).strip())]

    def _cmd(c):
        out.append(c)
        nxt = unicodedata.normalize('NFKC', e[i + 1]) if i + 1 < n else ''
        if c[-1:].isalpha() and c.startswith('\\') and nxt[:1].isascii() and nxt[:1].isalpha():
            out.append(' ')

    while i < n:
        ch = e[i]
        if ch in '⃗⃑':
            while i + 1 < n and e[i + 1] in '⃗⃑':
                i += 1
            _wrap_last(r'\vec')
        elif ch in '\u0304\u0305':
            _wrap_last(r'\overline')
        elif ch == '\u0303' and re.search(r'\\[A-Za-z]+ ?$', ''.join(out)):
            _wrap_last(r'\tilde')
        elif ch in _SUP or ch == 'º':
            j, buf = i, ''
            while j < n and e[j] in _SUP:
                buf += _SUP[e[j]]
                j += 1
            if ch == 'º':
                buf, j = 'o', i + 1
            if buf in ('0', 'o') and ''.join(out)[-1:].isdigit():
                out.append(r'^\circ')
            else:
                out.append('^{%s}' % buf)
            i = j - 1
        elif ch in _SUB:
            j, buf = i, ''
            while j < n and e[j] in _SUB:
                buf += _SUB[e[j]]
                j += 1
            out.append('_{%s}' % buf)
            i = j - 1
        elif ch == '√':
            arg = _root_arg(e, i + 1)
            if arg:
                out.append(r'\sqrt{%s}' % _uni_expr(arg[0]))
                i = arg[1] - 1
            else:
                out.append(ch)
        elif ch in _GREEK:
            _cmd(_GREEK[ch])
        elif ch in _SYM and ch not in '•∙':
            _cmd(_SYM[ch])
        elif ch in _UNI_EXTRA:
            _cmd(_UNI_EXTRA[ch])
        elif ch in _SCRIPT_CAP:
            out.append(r'\mathcal{%s}' % _SCRIPT_CAP[ch])
        elif 0x1D400 <= ord(ch) <= 0x1D7FF:
            nf = unicodedata.normalize('NFKC', ch)
            o = ord(ch)
            if (0x1D49C <= o <= 0x1D4B5 or 0x1D4D0 <= o <= 0x1D4E9) and nf.isalpha():
                out.append(r'\mathcal{%s}' % nf)          # 𝒫, 𝓔: chữ hoa viết tay
            elif nf in _GREEK:
                _cmd(_GREEK[nf])
            else:
                out.append(nf if len(nf) == 1 else ch)
        else:
            out.append(ch)
        i += 1
    return ''.join(out)


def _uni_in_spans(text: str) -> str:
    """Kí hiệu Unicode nằm SẴN trong $…$ (AI viết "$∆l$", "$R = 10 Ω$") → lệnh LaTeX.
    Trước đây bộ quét Unicode không biết đang ở trong $ nên bọc thêm $ → công thức vỡ."""
    if '$' not in text:
        return text

    def _fix(m):
        inner = m.group(1) if m.group(1) is not None else m.group(2)
        if not (_has_uni_trigger(inner) or '−' in inner):
            return m.group(0)
        d = '$$' if m.group(1) is not None else '$'
        return d + _uni_expr(inner) + d
    return re.sub(r'\$\$([^$]+)\$\$|\$([^$\n]+)\$', _fix, text)


def _uni_conv(tok: str) -> str:
    s = _FN_IN_RUN_RE.sub(lambda m: '\\' + m.group(1), _uni_expr(tok))
    # chỉ số bằng chữ: W_tp, R_tđ, v_max, U_MN (\mu_tN là μ_t nhân N → không gộp)
    return re.sub(r'(?<=[A-Za-z}])_([a-zà-ỹđ]{2,}|[A-Z]{2,})(?![A-Za-zÀ-ỹ{])', r'_{\1}', s)


def _uni_tok_ok(toks: list, convs: list, i: int) -> bool:
    tok = toks[i][0]
    if not tok or re.fullmatch(r'\(?[A-Da-d][.)]', tok) or not _is_mathy(convs[i]):
        return False
    core = tok.strip('.,;:()')
    if core.isascii() and core.isalpha():
        prev = toks[i - 1][0] if i else ''
        nxt = toks[i + 1][0] if i + 1 < len(toks) else ''
        if _FN_TOKEN_RE.match(core):
            return bool(nxt) and (nxt[0] in _GREEK or nxt[0].isdigit() or nxt[0] == '(')
        if core in _MAU_UNIT_SET and i and _NUM_END_RE.search(convs[i - 1].rstrip('.,;:')):
            return True
        if len(core) > 3:
            return False
        return bool(_OPISH_RE.match(prev) or _OPISH_RE.match(nxt))
    return True


def _uni_segment(seg: str) -> str:
    toks = _bare_tokens(seg)
    convs = [_uni_conv(t) for t, _ in toks]
    ok = [_uni_tok_ok(toks, convs, i) for i in range(len(toks))]
    out, i, n = [], 0, len(toks)
    while i < n:
        if not ok[i]:
            out.append(toks[i][0] + toks[i][1])
            i += 1
            continue
        j, depth = i, 0
        while j < n and ok[j]:
            depth += toks[j][0].count('(') - toks[j][0].count(')')
            j += 1
            if depth <= 0 and toks[j - 1][0][-1:] in ';,':
                break                                   # mỗi mệnh đề một công thức
        run = list(range(i, j))
        tail = []
        while len(run) > 1 and toks[run[-1]][0] in ('⇒', '⇔', '→'):
            tail.insert(0, run.pop())                   # mũi tên cuối cụm: công thức riêng
        raw = ''.join(toks[k][0] for k in run)
        if _has_uni_trigger(raw):
            lead, body, trail = _paren_trim([[convs[k], toks[k][1]] for k in run])
            body = _uni_expr(body)                      # √( … ) vắt qua nhiều token
            ws = toks[run[-1]][1]
            out.append('%s$%s$%s%s' % (lead, body, trail, ws) if body else raw + ws)
        else:
            out.append(''.join(toks[k][0] + toks[k][1] for k in run))
        out.extend(toks[k][0] + toks[k][1] for k in tail)
        i = j
    return ''.join(out)


def _uni_runs(text: str) -> str:
    r"""Công thức gõ bằng kí hiệu Unicode NGOÀI $ → gom CẢ CỤM thành một công thức (L4):
      "x = Acos(ωt + φ); v = −ωAsin(ωt + φ)" → "$x = A\cos(\omega t + \varphi)$; $v = …$"
      "W_đ = ½mv² = 100 J"                  → "$W_đ = \frac{1}{2}mv^2 = 100 J$"
    Trước đây mỗi kí hiệu một cặp $ ("x = Acos($\omega$ t + $\varphi$)") — không dịch được.
    Cụm không có kí hiệu Unicode nào thì KHÔNG đụng (đường ASCII giữ như cũ)."""
    if not text or not _has_uni_trigger(text):
        return text
    lines = []
    for line in text.split('\n'):
        if _BARE_SKIP_LINE_RE.match(line) or not _has_uni_trigger(line):
            lines.append(line)
            continue
        lines.append(''.join(
            p if (p.startswith('$') and p.endswith('$') and len(p) > 2) else _uni_segment(p)
            for p in _MAU_SPLIT.split(line)))
    return '\n'.join(lines)


_VN_TEXT_TOP_RE = re.compile(r'\\(?:text|mathrm)\{([^{}$]*)\}')


def _hoist_vn_text(text: str) -> str:
    r"""Chữ tiếng Việt nằm GIỮA công thức (L7): tách công thức tại đó, giữ nguyên dấu.
      $300\text{ vòng/phút} = 5\text{ vòng/s}$ → $300$ vòng/phút $= 5$ vòng/s
      $v = 5\text{ m/s với } t = 2\text{ s}$   → $v = 5\text{m/s}$ với $t = 2\text{ s}$
    Chỉ số (W_{\text{có ích}}), đơn vị có mũ (\text{năm}^{-1}) và lít / phút / giây / giờ không đụng."""
    if '$' not in text or '\\' not in text:
        return text

    def _span(m):
        inner = m.group(1)
        if not _VN_DIACRITIC.search(inner):
            return m.group(0)
        parts, pos = [], 0                      # ('m', công thức) | ('t', chữ)
        for t in _VN_TEXT_TOP_RE.finditer(inner):
            body = t.group(1)
            pre = inner[:t.start()]
            words = body.split()
            if (not _VN_DIACRITIC.search(body) or pre.count('{') != pre.count('}')
                    or re.search(r'[_^][ \t]*$', pre) or inner[t.end():t.end() + 1] in ('^', '_')
                    or all(w.lower() in _VN_UNIT_MAP for w in words)):
                continue
            k = 0
            while k < len(words) and not _VN_DIACRITIC.search(words[k]):
                k += 1
            keep = r'\text{%s}' % ' '.join(words[:k]) if k else ''
            parts.append(('m', inner[pos:t.start()] + keep))
            parts.append(('t', ' '.join(words[k:])))
            pos = t.end()
        if not parts:
            return m.group(0)
        parts.append(('m', inner[pos:]))
        out = [('$%s$' % s.strip() if kind == 'm' else s) for kind, s in parts if s.strip()]
        return ' '.join(out)
    return re.sub(r'(?<!\$)\$([^$\n]+)\$(?!\$)', _span, text)


# "chu kì $2T$", "sau thời gian $0,5T$": đứng một mình không có vế trái để xét (_lhs_blocks_unit), nhưng
# chữ ngay trước nói rõ T là chu kì, không phải tesla (đề Thầy nhập 26/12/2026 ra "chu kì 2 tesla")
_T_CHU_KI_RE = re.compile(
    r'((?:chu\s*k[ìỳ]|thời\s*(?:gian|điểm))(?:(?!từ\s*trường|cảm\s*ứng)[^$\n.]){0,20}\$\s*\d+(?:,\d+)?)\s*'
    r'\\mathrm\{T\}(?=\s*\$)', re.IGNORECASE)


# LaTeX viết MỘT dấu "\" trong JSON bị đọc thành kí tự điều khiển: \beta → \x08 + "eta", \frac → \x0c + "rac"… File Word (XML) không
# chứa được các kí tự đó: python-docx văng lỗi, hỏng cả lượt xuất. Tab và \r còn là khoảng trắng thật: ngoài $…$ chỉ nhận đuôi chắc chắn.
_HET_LENH = r'(?![A-Za-z])'
_DIEU_KHIEN_RE = re.compile(
    '\x07(?=(?:lpha|pprox(?:eq)?|ngle|rc(?:sin|cos|tan|cot)|rg|st|symp|cute|leph|malg)' + _HET_LENH + ')|'
    '\x08(?=(?:eta|ar|egin|oxed|ox|inom|igg?[lrm]?|ig(?:circ|cup|cap|oplus|otimes|star|triangle(?:up|down))|ullet|ot|m|f|oldsymbol|reve|ackslash|ecause|mod|'
    'etween|lack(?:square|triangle)|owtie|eth)' + _HET_LENH + ')|'
    '\x0b(?=(?:ec|ar(?:phi|epsilon|theta|nothing|rho|sigma|pi|kappa|propto|Delta)|dots|ert|ee|line|dash)' + _HET_LENH + ')|'
    '\x0c(?=(?:rac|orall|rown|box|lat|rak|allingdotseq)' + _HET_LENH + ')|'
    '\t(?=(?:ext(?:bf|it|rm|color)?|ilde|frac) *\\{|(?:imes|heta|au|riangle|herefore)(?![^\\W\\d_])|an *[\\\\({^\\d]|anh[\\\\({^\\d])|'
    '\r(?=ho(?![^\\W\\d_])|ight *[)\\]}|\\\\.]|ight(?:arrow|leftharpoons|harpoonup))')
_DIEU_KHIEN_TRONG_RE = re.compile('\t(?=(?:ext|ilde|frac|anh?|o|op|ag|binom|riangleq|hickapprox)' + _HET_LENH + '|g(?= *[\\\\({^α-ω]))|'
                                  '\r(?=(?:angle|ceil|floor|vert|brace|brack|m|oot|ight(?:leftharpoons)?)' + _HET_LENH + ')')      # trong $…$
_LENH_DAU = {'\x07': '\\a', '\x08': '\\b', '\x0b': '\\v', '\x0c': '\\f', '\t': '\\t', '\r': '\\r'}
_LA_RE = re.compile('[\x00-\x1f\x7f]')
_CONG_THUC_RE = re.compile(r'\$\$.+?\$\$|\$[^$\n]+\$|\\\(.+?\\\)|\\\[.+?\\\]', re.S)
_DUOI_N_RE = re.compile(r'(?:(e(?![).:])|u|i)|eq|abla|otin|ot|mid|earrow|warrow|exists)(?![^\W\d_])')          # \ne, \nu, \nabla… bị đọc thành xuống dòng
_DAU_CT_RE = re.compile(r'\\\$|\$\$|\$|\\[()\[\]]')


def _gay_giua_cong_thuc(truoc: str, sau: str) -> bool:
    r""""$x " ⏎ "e 0$": dòng trên còn một công thức chưa đóng, dòng dưới là phần đuôi của \ne, \neq, \nu… Chữ u, i, e đứng một mình có thể là biến thật."""
    m, dong = _DUOI_N_RE.match(sau), ''
    for t in _DAU_CT_RE.findall(truoc) if m else []:
        if not dong:
            dong = {'$': '$', '$$': '$$', '\\(': '\\)', '\\[': '\\]'}.get(t, '')                     # dấu sẽ đóng công thức ấy
        elif t == dong:
            dong = ''
    if not dong or dong not in sau:
        return False
    return not m.group(1) or not (truoc.rstrip().endswith('\\\\') or re.search('[À-ỹ]', sau[:sau.index(dong)])          # xuống dòng của hệ phương trình; lời văn
                                  or dong != '$' and re.match(r'\w\s*=', sau))


def bo_dieu_khien(text: str) -> str:
    """Kí tự điều khiển về đúng lệnh LaTeX nó vốn là; kí tự lạ thì bỏ. Tab, xuống dòng giữ nguyên. Chạy lại lần nữa ra y hệt."""
    if not text or not _LA_RE.search(text):
        return text or ''
    lenh = lambda m: _LENH_DAU[m.group(0)]  # noqa: E731
    dong = []
    for d in text.split('\n'):
        if dong and _gay_giua_cong_thuc(dong[-1], d):
            dong[-1] += '\\n' + d
        else:
            dong.append(d)
    text = '\n'.join(dong)
    for _ in range(4):                                                    # "\tan\theta": đổi \theta xong mới nhận ra \tan
        cu, text = text, _DIEU_KHIEN_RE.sub(lenh, text)
        text = _CONG_THUC_RE.sub(lambda m: _DIEU_KHIEN_TRONG_RE.sub(lenh, m.group(0)), text)
        if text == cu:
            break
    return re.sub('[\x00-\x08\x0e-\x1f\x7f]', '', re.sub('[\x0b\x0c]', ' ', text))


def prepare_word_math(text: str, split_fn=None) -> str:
    """Chuỗi chuẩn hoá công thức DÙNG CHUNG cho mọi đường xuất Word (AIOMT, VPT):
    bọc LaTeX trần → Unicode→LaTeX → gỡ $ bọc nhầm → [tách dòng] → bỏ dấu
    tiếng Việt trong công thức → chuẩn file mẫu → bỏ dấu lần cuối (span do
    to_mau_standard sinh thêm) → \\text{} thành \\mathrm{}."""
    # \mathrm{cm} đã có (AI viết, hoặc chạy lại lần 2) → \text{} để các luật đơn vị
    # xử lý thống nhất; bước cuối đổi lại
    text = _MATHRM_SIMPLE_RE.sub(r'\\text{\1}', bo_dieu_khien(text))
    # Khối $$ nhiều dòng về một dòng TRƯỚC mọi bước làm việc theo dòng; tên hàm chữ thẳng
    text = fix_func_names(flatten_display_blocks(text))
    # Khôi phục mũ / chỉ số bẹp TRƯỚC, rồi gom công thức Unicode thành cả cụm (L3, L4)
    text = _fix_flattened_scripts(_fix_degree_zero(_fix_unit_exponents(text)))
    text = _uni_runs(_uni_in_spans(text))
    # Bỏ dấu TRƯỚC unwrap: unwrap coi span có chữ có dấu là văn xuôi và gỡ $
    # (span văn xuôi thật thì strip_accents_in_math để nguyên dấu → vẫn được gỡ)
    # wrap_bare_latex có thể gom cả mũi tên Unicode vào công thức vừa bọc ("$v = \\frac{s}{t} ⇒$"):
    # đổi nó NGAY trong công thức, không thì unicode_to_latex bọc thêm $ vào giữa (25/12/2026)
    text = unicode_to_latex(_uni_in_spans(wrap_bare_latex(_tidy_spans(text))))
    text = unwrap_pseudo_math(strip_accents_in_math(text))
    if split_fn:
        text = split_fn(text)
    text = to_mau_standard(normalize_latex(strip_accents_in_math(text)))
    # \text{ } rỗng: MathJax của VPT sinh thẻ <text> → ô đen
    text = re.sub(r'\\(?:text|mathrm)\{\s*\}', r'\\;', text)
    text = text_to_mathrm(strip_accents_in_math(text))
    if '\u2212' in text or '^\\circ' in text:          # dấu trừ Unicode, "27 ^\circ" trong công thức
        text = ''.join(
            re.sub(r'(?<=\d)[ \t]+(?=\^\\circ)', '', p.replace('\u2212', '-'))
            if (p.startswith('$') and len(p) > 2) else p for p in _MAU_SPLIT.split(text))
    return _T_CHU_KI_RE.sub(r'\1T', text)
