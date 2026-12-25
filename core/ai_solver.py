"""
AI Solver — 9Router (ưu tiên) + Claude + Gemini (fallback).
Gửi toàn bộ đề trong 1 request, stream kết quả về frontend qua SSE.
"""
import re, time, random
from typing import Generator
from core.document_model import Document, Question
from core.shared_stem import context_for

THEORY_TYPES  = {'trac_nghiem_lua_chon', 'dung_sai', 'ly_thuyet'}

# Hạn mức độ dài trả lời. Model 'thinking' (các model ag/gemini-…) tiêu tốn
# token cho cả phần suy nghĩ, nên mức cũ 8000 khiến đề dài bị cắt giữa chừng →
# các câu cuối không có [CÂU n] → thầy phải bấm giải lại từng câu.
MAX_TOKENS = 32000

SYSTEM_PROMPT = """Bạn là giáo viên Vật lý THPT Việt Nam giỏi. Lời giải MẠCH LẠC, TỐI GIẢN.
KHÔNG thêm bất kỳ text nào ngoài định dạng.

Mỗi câu bắt đầu bằng dòng riêng: [CÂU <số>]
Khối [DỮ LIỆU CHUNG cho CÂU a, CÂU b] là đề bài dùng chung cho các câu đó — giải
từng câu trong nhóm PHẢI dùng dữ liệu này; KHÔNG viết lời giải cho khối dữ liệu chung.
Sau đó tự nhận biết câu thuộc 1 trong 2 TRƯỜNG HỢP và trình bày đúng kiểu:

▶ TRƯỜNG HỢP 1 — BÀI TÍNH TOÁN / ĐỒ THỊ:
- KHÔNG viết phần lý giải cơ sở lý thuyết hay hiện tượng. Đi THẲNG vào phần giải.
- Ghi nhanh: thông số → công thức gốc → biểu thức thế số → kết quả cuối kèm ĐƠN VỊ.
- Viết thành các DÒNG BIỂU THỨC liên tục (mỗi biểu thức một dòng), KHÔNG dùng gạch đầu dòng,
  BỎ QUA các bước biến đổi đại số trung gian.
- Nếu là trắc nghiệm / trả lời ngắn: phần kết luận ("=> Chọn B" hoặc "=> Đáp số: 56 °C")
  phải viết NGAY CÙNG HÀNG với kết quả tính toán cuối cùng.

▶ TRƯỜNG HỢP 2 — LÝ THUYẾT / ĐỊNH TÍNH / ĐÚNG-SAI:
- Tập trung làm rõ bản chất vật lý / khái niệm cốt lõi, trả lời THẲNG vào câu hỏi.
- Trình bày MỘT ĐOẠN VĂN XUÔI liên tục, KHÔNG dùng gạch đầu dòng, nghiêm ngặt KHÔNG QUÁ 3 DÒNG.
- Dạng Đúng/Sai: phần kết luận từng ý ("a) Đúng, b) Sai, c) Đúng, d) Sai") ghi gọn ngay
  DÒNG CUỐI của đoạn giải thích.
- Trắc nghiệm lý thuyết: kết thúc bằng "=> Chọn X".

QUY TẮC CÔNG THỨC (BẮT BUỘC):
- Công thức toán bọc trong $...$ (inline). Ví dụ: $v = v_0 + at$, $\\frac{a}{b}$, $\\sqrt{x}$,
  $v^2$, $v_0$, $\\omega$, $\\lambda$, $\\pi$, $\\Delta$, $\\vec{v}$, $\\times$, $\\approx$, $\\pm$.
- ĐƠN VỊ trong công thức bọc \\text{...}, số mũ đơn vị ở NGOÀI \\text:
  $g = 10\\text{m/s}^2$, $1,0\\text{cm}^2$, $c = 0,460\\text{kJ/kg.K}$.
- NHIỆT ĐỘ: $25^\\circ\\text{C}$ (dùng ^\\circ, KHÔNG dùng ký tự °). Góc: $45^\\circ$.
- KÝ HIỆU KHOA HỌC: $2,0.10^5\\text{Pa}$ — dấu CHẤM nhân trước 10, KHÔNG dùng \\cdot hay \\times.
- Số thập phân dùng dấu PHẨY trần: $0,460$ (KHÔNG viết $0{,}460$).
- Số + đơn vị ĐƠN GIẢN (không mũ, không phân số) để text thường: 1,5J, 20N, 30 m — KHÔNG bọc $.
- THỂ TÍCH và mọi đơn vị có mũ LUÔN bọc $ với \\text{}: $V = 3,3.10^{-3}\\text{m}^3$, $20\\text{cm}^3$,
  $5\\text{dm}^3$, $\\rho = 4\\text{kg/m}^3$. Lít viết $V = 2\\text{l}$ — KHÔNG viết chữ "lít" trong $...$.
- TUYỆT ĐỐI KHÔNG dùng $$...$$ (chỉ $...$). Chữ thường KHÔNG bọc trong $."""


# Gợi ý ngắn theo loại phần — AI vẫn tự chọn TRƯỜNG HỢP 1/2 theo bản chất câu hỏi
_SECTION_FORMAT_HINT = {
    'trac_nghiem_lua_chon': 'Trắc nghiệm → kết luận "=> Chọn X" cùng hàng kết quả cuối',
    'dung_sai':             'Đúng/Sai → TRƯỜNG HỢP 2: đoạn văn ≤3 dòng, kết luận "a) Đúng, b) Sai,..." ở dòng cuối',
    'tra_loi_ngan':         'Trả lời ngắn → TRƯỜNG HỢP 1: kết luận "=> Đáp số: <số + đơn vị>" cùng hàng kết quả cuối',
    'tu_luan':              'Tự luận → TRƯỜNG HỢP 1: các dòng biểu thức liên tục, đáp số ở cuối',
}


def _build_full_prompt(doc: Document, only_ids: set = None) -> tuple[str, dict]:
    """Tạo prompt chứa toàn bộ đề. Trả về (prompt_text, {số_toàn_cục: q_id}).

    Đánh số [CÂU n] TOÀN CỤC liên tục qua mọi phần — số câu trong đề thi
    chuẩn reset về 1 ở đầu mỗi phần (Phần I câu 1-18, Phần II câu 1-4...)
    nên q.number trùng nhau giữa các phần, không dùng làm khóa map được.

    only_ids: chỉ IN RA các câu này (dùng cho lượt giải bù câu còn thiếu).
    Bộ đếm gnum VẪN chạy qua toàn bộ câu → câu số 7 ở lượt đầu vẫn là
    [CÂU 7] ở lượt giải bù, nên lời giải không bao giờ rơi nhầm câu.
    """
    from core.chuong_trinh import build_scope_prompt, REMINDER

    scope_text = build_scope_prompt(getattr(doc, 'ai_scope', None))
    lines = []
    if scope_text:
        lines.append(scope_text)
        lines.append('\n=== ĐỀ BÀI CẦN GIẢI ===')
    num_to_id = {}
    gnum = 0

    for section in doc.sections:
        if section.is_theory:
            continue
        sec_head = []
        if section.label:
            sec_head.append(f"\n== {section.label} ==")
        hint = _SECTION_FORMAT_HINT.get(section.type)
        if hint:
            sec_head.append(f"(Định dạng lời giải: {hint})")
        head_written = False
        printed_groups = set()
        first_gnum = gnum + 1                   # [CÂU n] của câu đầu phần
        for qi, q in enumerate(section.questions):
            gnum += 1
            num_to_id[str(gnum)] = q.id
            if only_ids is not None and q.id not in only_ids:
                continue          # bỏ qua phần in, KHÔNG bỏ qua bộ đếm
            if not head_written:
                lines.extend(sec_head)
                head_written = True
            # Câu ghép: in đoạn dữ liệu chung 1 lần trước câu đầu tiên của nhóm được in
            # (kể cả lượt giải bù chỉ in câu sau của nhóm — không thì câu đó thiếu đề)
            ctx, ctx_imgs, members = context_for(section, q)
            if ctx and q.group_id not in printed_groups:
                printed_groups.add(q.group_id)
                gnums = [first_gnum + section.questions.index(m) for m in members]
                tag = ', '.join(f'CÂU {n}' for n in gnums)
                lines.append(f"\n[DỮ LIỆU CHUNG cho {tag}]"
                             + (" (có hình)" if ctx_imgs else ""))
                lines.append(ctx)
            lines.append(f"\n[CÂU {gnum}]")
            lines.append(q.text)
            if q.options:
                oi = getattr(q, 'option_images', None) or []
                opts = []
                for i, o in enumerate(q.options):
                    if i < len(oi) and oi[i]:
                        mo = re.match(r'\s*\**\(?([A-D])', o)
                        o = f"{o} [HÌNH {mo.group(1) if mo else chr(65 + i)}]"
                    opts.append(o)
                lines.append("  " + "  ".join(opts))
            if q.sub_items:
                for sub in q.sub_items:
                    lines.append(f"  {sub}")

    if scope_text:
        lines.append(REMINDER)
    return "\n".join(lines), num_to_id


def _fill_missing(doc: Document, num_to_id: dict, solutions: dict,
                  call_fn, rounds: int = 2) -> dict:
    """Giải bù các câu chưa có lời giải (đề dài hay bị cắt giữa chừng vì chạm
    hạn mức độ dài — model 'thinking' còn tiêu tốn thêm cho phần suy nghĩ).

    call_fn(prompt) -> text. Giữ NGUYÊN số thứ tự câu: prompt giải bù dùng
    lại đúng con số toàn cục của lượt đầu (xem _build_full_prompt.only_ids).
    """
    for _ in range(max(0, rounds)):
        missing = {qid for qid in num_to_id.values() if qid not in solutions}
        if not missing:
            break
        try:
            prompt, _ = _build_full_prompt(doc, only_ids=missing)
            text = call_fn(prompt)
        except Exception as e:
            print(f'[AI] Giải bù thất bại: {e}', flush=True)
            break
        added = _parse_solutions(text, num_to_id)
        # chỉ nhận lời giải của đúng những câu đang thiếu
        added = {k: v for k, v in added.items() if k in missing}
        if not added:
            break                 # vòng này không thêm được gì → dừng sớm
        solutions.update(added)
        print(f'[AI] Giải bù thêm {len(added)} câu', flush=True)
    return solutions


# Chấp nhận [CÂU 1] / [Câu 1] / [câu 1] / **[CÂU 1]** / [CÂU 1]: — model qua
# 9Router hay trả về hoa/thường lẫn lộn, khớp cứng chữ hoa sẽ mất sạch lời giải.
_QMARKER_RE = re.compile(r'\*{0,2}\[\s*c[âa]u\s*(\d+)\s*\]\*{0,2}:?', re.IGNORECASE)


def _parse_solutions(text: str, num_to_id: dict) -> dict:
    """Parse response [CÂU X] ... thành {q_id: solution}."""
    solutions = {}
    parts = _QMARKER_RE.split(text)
    for i in range(1, len(parts) - 1, 2):
        num = parts[i].strip()
        sol = parts[i + 1].strip() if i + 1 < len(parts) else ''
        qid = num_to_id.get(num)
        if qid and sol:
            solutions[qid] = sol
    return solutions


# ── 9Router (ưu tiên — OpenAI-compatible local proxy) ────────────────

def _mm_content(prompt: str, images) -> list:
    """Nội dung user nhiều phần cho API kiểu OpenAI: chữ + [(nhãn, PNG bytes)]."""
    import base64
    content = [{'type': 'text', 'text': prompt}]
    for label, b in images or []:
        if label:
            content.append({'type': 'text', 'text': label})
        content.append({'type': 'image_url', 'image_url': {
            'url': 'data:image/png;base64,' + base64.b64encode(b).decode()}})
    return content


def _call_9router(prompt: str, model: str, api_key: str,
                  base_url: str = 'http://localhost:20128/v1',
                  system: str = None, images=None) -> str:
    """system/images: mặc định là lời giải bài (SYSTEM_PROMPT, chỉ chữ); Nhận diện mức độ
    (core/muc_do.py) truyền prompt riêng + hình của câu."""
    import requests
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json',
    }
    payload = {
        'model': model,
        'messages': [
            {'role': 'system', 'content': system or SYSTEM_PROMPT},
            {'role': 'user',   'content': _mm_content(prompt, images) if images else prompt},
        ],
        # Model 'thinking' (ag/...) tiêu tốn hạn mức cho cả phần suy nghĩ —
        # 8000 làm đề dài bị cắt giữa chừng, các câu sau mất lời giải
        'max_tokens': MAX_TOKENS,
        'stream': False,
    }
    from core.model_chain import looks_dead, looks_exhausted
    from core.page_gate import strip_echo       # AI chép lại lời dặn trước lời giải
    for attempt in range(3):
        try:
            r = requests.post(f'{base_url}/chat/completions',
                              json=payload, headers=headers, timeout=300)
            if r.status_code == 200:
                import json as _j
                raw = r.text.strip()
                # Some providers return SSE format even with stream=False — collect all chunks
                if raw.startswith('data:'):
                    parts = []
                    for line in raw.splitlines():
                        line = line.strip()
                        if not line.startswith('data:'):
                            continue
                        data = line[5:].strip()
                        if data == '[DONE]':
                            break
                        try:
                            content = _j.loads(data)['choices'][0]['delta'].get('content', '')
                            if content:
                                parts.append(content)
                        except Exception:
                            pass
                    return strip_echo(''.join(parts).strip(), prompt)
                # Standard JSON response
                return strip_echo(_j.loads(raw)['choices'][0]['message']['content'].strip(),
                                  prompt)
            elif r.status_code in (429, 503):
                body = f'9Router lỗi {r.status_code}: {r.text[:300]}'
                # HẾT LƯỢT ("All accounts unavailable … reset after 2h") / model chết →
                # chờ thử lại vô ích: báo ngay để _SolveRoute chuyển khóa Gemini của thầy
                if looks_exhausted(body) or looks_dead(body):
                    raise RuntimeError(body)
                time.sleep(1.5 * (attempt + 1) + random.uniform(0, 1))   # 429 theo phút
            else:
                raise ValueError(f'9Router lỗi {r.status_code}: {r.text[:300]}')
        except requests.exceptions.ConnectionError:
            raise RuntimeError('Không kết nối được 9Router tại ' + base_url +
                               ' (9Router chưa chạy?)')
        except requests.exceptions.Timeout:
            if attempt == 2: raise
            time.sleep(3)
    raise RuntimeError('9Router: quá nhiều yêu cầu (429), thử lại sau.')


def _stream_9router(prompt: str, model: str, api_key: str,
                    base_url: str = 'http://localhost:20128/v1') -> Generator[str, None, None]:
    """Stream từng text chunk từ 9Router qua SSE."""
    import requests, json as _json
    r = requests.post(
        f'{base_url}/chat/completions',
        headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'},
        json={
            'model': model, 'stream': True, 'max_tokens': MAX_TOKENS,
            'messages': [
                {'role': 'system', 'content': SYSTEM_PROMPT},
                {'role': 'user',   'content': prompt},
            ],
        },
        stream=True, timeout=120,
    )
    r.raise_for_status()
    for line in r.iter_lines():
        if line and line.startswith(b'data: '):
            data = line[6:]
            if data == b'[DONE]':
                break
            try:
                chunk = _json.loads(data)['choices'][0]['delta'].get('content', '')
                if chunk:
                    yield chunk
            except Exception:
                pass


# ── Claude ─────────────────────────────────────────────────────────

def claude_text(msg) -> str:
    """Phần CHỮ trong câu trả lời của Claude. Model 5.x luôn suy nghĩ → khối đầu tiên là
    'thinking' chứ không phải chữ, nên không đọc msg.content[0].text."""
    if getattr(msg, 'stop_reason', '') == 'refusal':
        raise RuntimeError('Claude từ chối trả lời nội dung này.')
    return ''.join(b.text for b in msg.content if getattr(b, 'type', '') == 'text').strip()


def _call_claude(prompt: str, model: str, api_key: str,
                 max_tokens: int = 16000, system: str = None, images=None) -> str:
    """max_tokens gồm cả phần suy nghĩ của model 5.x — đặt thấp thì hết hạn mức trước khi
    viết ra chữ nào."""
    import anthropic
    import base64
    client = anthropic.Anthropic(api_key=api_key)
    content = prompt
    if images:
        content = [{'type': 'text', 'text': prompt}]
        for label, b in images:
            if label:
                content.append({'type': 'text', 'text': label})
            content.append({'type': 'image', 'source': {
                'type': 'base64', 'media_type': 'image/png',
                'data': base64.b64encode(b).decode()}})

    for attempt in range(4):
        try:
            msg = client.messages.create(
                model=model,
                max_tokens=max_tokens,
                system=system or SYSTEM_PROMPT,
                messages=[{'role': 'user', 'content': content}]
            )
            return claude_text(msg)

        except anthropic.RateLimitError as e:
            wait = float(getattr(e.response, 'headers', {}).get('retry-after', 30))
            wait += random.uniform(0, 5)
            time.sleep(wait)

        except anthropic.APIStatusError as e:
            if e.status_code == 529:
                time.sleep((2 ** attempt) + random.uniform(0, 2))
            else:
                raise

    raise RuntimeError('Claude API không phản hồi sau 4 lần thử.')


def _stream_claude(prompt: str, model: str, api_key: str,
                   max_tokens: int = 8192) -> Generator[str, None, None]:
    import anthropic
    client = anthropic.Anthropic(api_key=api_key)

    for attempt in range(4):
        try:
            with client.messages.stream(
                model=model,
                max_tokens=max_tokens,
                system=SYSTEM_PROMPT,
                messages=[{'role': 'user', 'content': prompt}]
            ) as stream:
                for chunk in stream.text_stream:
                    yield chunk
            return

        except anthropic.RateLimitError as e:
            wait = float(getattr(e.response, 'headers', {}).get('retry-after', 30))
            wait += random.uniform(0, 5)
            time.sleep(wait)

        except anthropic.APIStatusError as e:
            if e.status_code == 529:
                time.sleep((2 ** attempt) + random.uniform(0, 2))
            else:
                raise

    # Hết 4 lần thử mà vẫn 429/529 — phải raise để frontend nhận event lỗi,
    # nếu return êm thì mọi câu thành "[AI không giải được]" không rõ nguyên nhân
    raise RuntimeError('Claude API quá tải — không phản hồi sau 4 lần thử.')


# ── Gemini (fallback) ─────────────────────────────────────────────

try:     # tên model khai báo DUY NHẤT ở config.py
    from config import GEMINI_DIRECT_MODELS, CLAUDE_MODEL_FAST, CLAUDE_MODEL_STRONG
except Exception:  # chạy lẻ ngoài app
    GEMINI_DIRECT_MODELS = ['gemini-3.5-flash', 'gemini-2.5-flash']
    CLAUDE_MODEL_FAST, CLAUDE_MODEL_STRONG = 'claude-haiku-5-5', 'claude-sonnet-5-6'
GEMINI_MODELS = list(GEMINI_DIRECT_MODELS)
GEMINI_TIMEOUT = 100    # giây; lúc Google không quá tải 3.8 trả lời sau 17–64 s (đo 25/12/2026)


def _default_9router_model() -> str:
    """Model 9Router mặc định LÚC NÀY: model còn sống đứng đầu config.VISION_MODELS
    (core/model_chain) — không ghi cứng tên model ở đây nữa."""
    from core.model_chain import primary
    return primary()


def _call_gemini(prompt: str, model: str, api_key: str,
                 system: str = None, images=None, json_mode: bool = False) -> str:
    """api_key: một hay nhiều khóa (core/gemini_keys). Model hết lượt trên mọi khóa / quá tải /
    bị gỡ → model kế trong config.GEMINI_DIRECT_MODELS."""
    from core import gemini_keys
    parts = prompt
    if images:
        parts = [prompt]
        for label, b in images:
            if label:
                parts.append(label)
            parts.append({'mime_type': 'image/png', 'data': b})
    gen_cfg = {'max_output_tokens': MAX_TOKENS}
    if json_mode:
        gen_cfg['response_mime_type'] = 'application/json'

    return gemini_keys.first_model(
        [model] + [m for m in GEMINI_MODELS if m != model],
        lambda m: gemini_keys.generate(api_key, m, parts, system=system or SYSTEM_PROMPT,
                                       config=gen_cfg, timeout=GEMINI_TIMEOUT).text.strip())


# ── Routing helper ────────────────────────────────────────────────

_9ROUTER_PREFIXES = ('if/', 'kr/', 'gh/', 'ag/', 'cc/', 'cx/', 'gc/', 'oc/', 'cu/', 'cl/')

def _is_9router_model(model: str) -> bool:
    """Model có prefix alias/  → route qua 9Router proxy."""
    return any(model.startswith(p) for p in _9ROUTER_PREFIXES)


# ── Vision solve cho câu CÓ HÌNH/ĐỒ THỊ (3 bước tư duy của thầy) ──────

VISION_PHYSICS_PROMPT = """Bạn là giáo viên Vật lý THPT Việt Nam giỏi. Câu hỏi kèm HÌNH/ĐỒ THỊ.
KHÔNG quét ảnh thụ động — DÙNG LOGIC VẬT LÝ DẪN ĐƯỜNG CHO MẮT và tự sửa lỗi thị giác, theo 3 BƯỚC:

BƯỚC 1 — "Bắt bài" hệ lưới bằng logic toán:
Xác định GIÁ TRỊ MỖI Ô LƯỚI (trục thời gian và trục đại lượng) bằng cách đối chiếu các mốc đặc biệt
(biên độ, chu kỳ, điểm cắt trục, cực đại/cực tiểu) với số ô đếm được. Nếu đọc ra số lẻ vô lý →
suy luận lại scale sao cho khớp giá trị vật lý hợp lý (T, A, ω thường là số tròn hoặc bội của π).

BƯỚC 2 — Hiểu bản chất đồ thị:
Xác định đồ thị loại gì (x–t, v–t, a–t...) và dùng QUAN HỆ pha: v sớm pha π/2 so với x;
a ngược pha x (a = −ω²x). Đồ thị điều hòa là sin/cos. Đối chiếu điểm xuất phát, chiều đi đầu tiên,
điểm cắt trục để suy ra pha ban đầu φ.

BƯỚC 3 — Quy trình HAI bước (bóc tách dữ liệu TRƯỚC, giải toán SAU):
(a) BÓC TÁCH từ đồ thị: biên độ A, chu kỳ T, ω = 2π/T, pha ban đầu φ, giá trị tại các mốc.
(b) Có đủ dữ liệu RỒI mới GIẢI TOÁN để ra đáp án.

CÂU "4 PHƯƠNG ÁN LÀ 4 ĐỒ THỊ/HÌNH": mỗi ảnh được gửi ngay sau nhãn "Phương án A/B/C/D (hình):".
Từ dữ kiện đề suy ra đồ thị/hình ĐÚNG phải có đặc điểm gì (dạng đường, dấu, độ dốc, giá trị
tại mốc), rồi đối chiếu TỪNG phương án, loại các phương án sai, kết luận "=> Chọn X".

Trả về ĐÚNG định dạng (KHÔNG thêm text ngoài, KHÔNG ghi <thinking>):
[CÂU <số>]
<Đây là bài ĐỒ THỊ/TÍNH TOÁN → trình bày kiểu TỐI GIẢN:
 - KHÔNG lý giải lý thuyết. Đi thẳng: bóc tách (A, T, ω, φ...) → công thức gốc → thế số → kết quả.
 - Viết các DÒNG BIỂU THỨC liên tục, KHÔNG gạch đầu dòng, bỏ qua biến đổi đại số trung gian.
 - Trắc nghiệm/trả lời ngắn: kết luận "=> Chọn X" (hoặc "=> Đáp số: <số + đơn vị>") viết
   NGAY CÙNG HÀNG với kết quả tính cuối.
 - Công thức bọc $...$ (CHỈ $...$, KHÔNG $$).>"""


def _q_has_images(q) -> bool:
    return bool(q.images) or any(bool(x) for x in (getattr(q, 'option_images', None) or []))


def image_questions(doc: Document) -> list:
    """Các câu cần giải bằng Vision → [(câu, đoạn dữ liệu chung, hình chung)].
    Câu trong nhóm câu ghép có HÌNH CHUNG cũng phải qua Vision (đồ thị nằm ở đoạn
    dữ liệu, không ở câu)."""
    out = []
    for s in doc.sections:
        if s.is_theory:
            continue
        for q in s.questions:
            ctx, ctx_imgs, _ = context_for(s, q)
            if _q_has_images(q) or ctx_imgs:
                out.append((q, ctx, ctx_imgs))
    return out


def _png_bytes(b: bytes) -> bytes | None:
    """Ảnh gửi AI phải là PNG/JPEG thật — file .wmf cũ (hoặc .png ruột WMF) → PNG."""
    try:
        from PIL import Image as PILImage
        import io as _io
        im = PILImage.open(_io.BytesIO(b))
        if im.format in ('PNG', 'JPEG'):
            return b
        try:
            im.load(dpi=300)
        except TypeError:
            im.load()
        if im.mode != 'RGB':
            im = im.convert('RGB')
        out = _io.BytesIO()
        im.save(out, 'PNG')
        return out.getvalue()
    except Exception:
        return None


def _vision_solve_one(q: Question, model: str,
                      niner_key: str = '', niner_url: str = 'http://localhost:20128/v1',
                      gemini_key: str = '', scope_text: str = '',
                      ctx_text: str = '', ctx_images: list = None,
                      skip_router: bool = False, claude_key: str = '',
                      notices: list = None) -> str | None:
    """Giải 1 câu CÓ HÌNH bằng Vision (gửi kèm ảnh). Hình của từng PHƯƠNG ÁN (câu
    "4 phương án là 4 đồ thị") gửi kèm nhãn "Phương án X:" ngay trước ảnh để model
    biết ảnh nào của phương án nào. Trả lời giải hoặc None.
    skip_router: lượt giải này đã biết 9Router hết lượt → đi thẳng khóa Gemini.
    claude_key: Thầy chọn model claude-* → dùng trước; không thì là đường CUỐI CÙNG
    (khóa trả tiền — chỉ dùng khi 9Router lẫn khóa Gemini đều không đọc được).
    notices: nhận câu báo khi đã dùng tới đường trả tiền."""
    from core.model_chain import (cooldown_for, is_dead, looks_dead, looks_down, looks_exhausted,
                                  mark_dead, mark_router_down, router_down, vision_models)
    import os, base64
    from config import UPLOAD_DIR
    img_dir = os.path.join(UPLOAD_DIR, 'images')

    def _read(fn):
        p = os.path.join(img_dir, fn)
        if not os.path.exists(p):
            return None
        try:
            with open(p, 'rb') as f:
                return _png_bytes(f.read())
        except Exception:
            return None

    labeled = []                          # (nhãn, bytes)
    for im in ctx_images or []:           # hình của đoạn dữ liệu chung (câu ghép)
        b = _read(im.filename)
        if b:
            labeled.append(('Hình của dữ liệu chung:', b))
    for im in q.images:
        b = _read(im.filename)
        if b:
            labeled.append(('', b))
    for i, lst in enumerate(getattr(q, 'option_images', None) or []):
        for im in lst or []:
            b = _read(im.filename)
            if b:
                labeled.append((f'Phương án {chr(65 + i)} (hình):', b))
    if not labeled:
        return None
    blobs = [b for _, b in labeled]

    qtext = f"[CÂU {q.number}]\n{q.text}"
    if q.options:
        qtext += "\n" + "\n".join(q.options)
    if q.sub_items:
        qtext += "\n" + "\n".join(q.sub_items)
    if ctx_text:
        qtext = ("[DỮ LIỆU CHUNG — đề bài dùng cho câu dưới đây, không giải riêng khối này]\n"
                 + ctx_text + "\n\n" + qtext)
    # Ràng buộc phạm vi phải đi kèm cả đường Vision — câu có đồ thị được giải
    # lại bằng Vision và ĐÈ lên đáp án text, bỏ sót là vỡ ràng buộc
    if scope_text:
        qtext = scope_text + '\n\n=== CÂU HỎI ===\n' + qtext

    def _via_router(mdl):
        from openai import OpenAI
        client = OpenAI(api_key=niner_key or '9router', base_url=niner_url,
                        timeout=180, max_retries=0)
        content = [{"type": "text", "text": qtext}]
        for label, b in labeled:
            if label:
                content.append({"type": "text", "text": label})
            content.append({"type": "image_url", "image_url": {
                "url": "data:image/png;base64," + base64.b64encode(b).decode()}})
        resp = client.chat.completions.create(
            model=mdl,
            max_tokens=8000,
            messages=[{"role": "system", "content": VISION_PHYSICS_PROMPT},
                      {"role": "user", "content": content}])
        return (resp.choices[0].message.content or '').strip()

    def _via_claude(mdl):
        try:
            out = _call_claude(qtext, mdl, claude_key, system=VISION_PHYSICS_PROMPT,
                               images=labeled)
            return _vision_clean(out, q.number) if out else None
        except Exception as e:  # noqa: BLE001
            print(f'[Giải bài] Claude không đọc được hình câu {q.number}: {str(e)[:200]}', flush=True)
            return None

    # 0) Thầy chọn đích danh model Claude trực tiếp
    chose_claude = model.startswith('claude-') and bool(claude_key)
    if chose_claude:
        out = _via_claude(model)
        if out:
            return out
    # 1) Model đã chọn nếu là 9Router (kr/claude, gc/gemini... đều hỗ trợ vision)
    if (_is_9router_model(model) and niner_key is not None
            and not skip_router and not is_dead(model)):
        try:
            out = _via_router(model)
            if looks_dead(text=out) or looks_exhausted(text=out):
                raise RuntimeError(out[:200])
            if out:
                return _vision_clean(out, q.number)
        except Exception as e:
            # Ghi nhận để các phần còn lại của lượt giải (và lượt sau) chuyển ngay
            if looks_dead(e):
                mark_dead(model, str(e))
            elif looks_exhausted(e):
                mark_dead(model, str(e), ttl=cooldown_for(e))
            elif looks_down(e):
                mark_router_down(e)
    # 2) Fallback Gemini API trực tiếp (luôn có vision)
    if gemini_key:
        from core import gemini_keys
        parts = [qtext]
        for label, b in labeled:
            if label:
                parts.append(label)
            parts.append({"mime_type": "image/png", "data": b})
        # Thầy chọn model Gemini trực tiếp thì đọc hình bằng chính model đó; model hết lượt
        # trên mọi khóa / quá tải → model kế trong config.GEMINI_DIRECT_MODELS
        cands = ([model] if model.startswith('gemini-') else []) + \
                [m for m in GEMINI_MODELS if m != model]
        try:
            out = gemini_keys.first_model(cands, lambda m: (gemini_keys.generate(
                gemini_key, m, parts, system=VISION_PHYSICS_PROMPT,
                timeout=GEMINI_TIMEOUT).text or '').strip())
            if out:
                return _vision_clean(out, q.number)
        except Exception as e:  # noqa: BLE001
            print(f'[Giải bài] khóa Gemini không đọc được hình câu {q.number}: {str(e)[:200]}', flush=True)
    # 3) Fallback: các model trong config.VISION_MODELS qua 9Router, model chết thì
    #    thử model kế (model chết có khi trả HTTP 200 + câu thông báo → phải đọc nội dung)
    for mdl in vision_models():
        if router_down():
            break
        try:
            out = _via_router(mdl)
        except Exception as e:
            if looks_dead(e):
                mark_dead(mdl, str(e))
                continue
            if looks_down(e):
                mark_router_down(e)
            break
        if looks_dead(text=out):
            mark_dead(mdl, out)
            continue
        if out:                                   # trả rỗng → model kế, rồi tới khóa Claude
            return _vision_clean(out, q.number)
    # 4) Đường cuối: khóa Claude thật của Thầy
    if _real_claude_key(claude_key) and not chose_claude:
        note = 'Câu có hình: khóa Gemini không gọi được → dùng khóa Claude của Thầy (có tính tiền).'
        if notices is not None and note not in notices:
            notices.append(note)
        return _via_claude(CLAUDE_MODEL_STRONG)
    return None


def _vision_clean(text: str, number: int) -> str:
    """Bỏ <thinking>...</thinking>, lấy phần sau [CÂU number]."""
    if not text:
        return text
    text = re.sub(r'<think(?:ing)?>.*?</think(?:ing)?>', '', text,
                  flags=re.DOTALL | re.IGNORECASE).strip()
    m = re.search(r'\[\s*c[âa]u\s*' + str(number) + r'\s*\]\s*:?\s*(.+)', text,
                  flags=re.DOTALL | re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return re.sub(r'^\*{0,2}\[\s*c[âa]u\s*\d+\s*\]\*{0,2}\s*:?\s*', '', text,
                  flags=re.IGNORECASE).strip()


def _solve_image_questions(doc: Document, model: str,
                           niner_key: str = '', niner_url: str = 'http://localhost:20128/v1',
                           gemini_key: str = '') -> dict:
    """Giải SONG SONG mọi câu có hình bằng Vision. Trả {q_id: solution}."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from core.chuong_trinh import build_scope_prompt

    img_qs = image_questions(doc)
    if not img_qs:
        return {}
    scope_text = build_scope_prompt(getattr(doc, 'ai_scope', None))
    results = {}

    def _work(item):
        q, ctx, ctx_imgs = item
        try:
            return q.id, _vision_solve_one(q, model, niner_key, niner_url,
                                           gemini_key, scope_text, ctx, ctx_imgs)
        except Exception:
            return q.id, None

    with ThreadPoolExecutor(max_workers=3) as ex:
        for fut in as_completed([ex.submit(_work, it) for it in img_qs]):
            qid, sol = fut.result()
            if sol:
                results[qid] = sol
    return results


# ── Giải bài NHANH: chia đề thành nhiều phần gọi SONG SONG + tự chuyển khóa ──────
#
# Trước 16/10/2026: cả đề 1 lượt gọi (tuần tự) → giải bù câu thiếu (tuần tự) → RỒI
# mới giải lại câu có hình bằng Vision (câu có hình bị giải 2 lần); 9Router hết lượt
# giữa chừng thì chờ thử lại ~15 s rồi báo lỗi, không dùng khóa Gemini của thầy.
# Giờ: câu chữ chia thành nhiều phần (giữ nguyên số [CÂU n] toàn cục + nhóm câu ghép
# không bị tách), câu có hình đi Vision NGAY, tất cả chạy cùng lúc; xong phần nào gửi
# về giao diện phần đó; đường gọi hỏng (hết lượt / sập / model chết) → mọi phần CÒN
# LẠI tự chuyển đường kế (_SolveRoute), câu chưa có lời giải được giải bù.

SOLVE_WORKERS = 4          # số lượt gọi cùng lúc qua 9Router
SOLVE_WORKERS_DIRECT = 3   # MỘT khóa Gemini trực tiếp: hạn mức theo phút thấp hơn
SOLVE_CHUNK_MAX = 8        # tối đa số câu / lượt gọi (nhiều hơn → chia thêm vòng)
SOLVE_CHUNK_MIN = 3        # ít câu quá thì gộp lại (mỗi lượt gọi tốn ~2–3 s khởi động)
SOLVE_FILL_ROUNDS = 2      # số vòng giải bù câu còn thiếu


def _real_claude_key(k: str) -> bool:
    """Ô "API key Claude" của thầy từng chứa khóa 9Router (sk-b…) → chỉ coi là khóa
    Anthropic thật khi đúng tiền tố, để không tự chuyển sang Claude rồi nhận 401."""
    return bool(k) and k.startswith('sk-ant')


class _SolveRoute:
    """Các đường gọi AI cho 1 lượt Giải bài, xếp theo ưu tiên. Đường đang dùng hỏng
    (9Router hết lượt / sập / model chết, khóa trực tiếp hết hạn mức…) → mọi phần CÒN
    LẠI tự chuyển đường kế; lý do ghi vào self.notices để báo thầy."""

    def __init__(self, model: str, gemini_key: str = '', claude_key: str = '',
                 niner_key: str = '', niner_url: str = 'http://localhost:20128/v1'):
        import threading
        from core.model_chain import is_dead
        self.keys = (gemini_key, claude_key, niner_key, niner_url)
        model = model or _default_9router_model()
        r = []

        def add(name, kind, mdl):
            if all((k, m) != (kind, mdl) for _, k, m in r):
                r.append((name, kind, mdl))

        if _is_9router_model(model):
            if niner_key:
                add(f'9Router ({model})', 'router', model)
        elif model.startswith('gemini-'):
            if gemini_key:
                add(f'khóa Gemini của Thầy ({model})', 'gemini', model)
        elif model.startswith('claude-'):
            if claude_key:
                add(f'Claude ({model})', 'claude', model)
        elif niner_key:                       # tên model lạ → thử qua 9Router
            add(f'9Router ({model})', 'router', model)
        # Dự phòng: khóa Gemini trực tiếp của thầy, rồi 9Router (khi model chính là
        # Gemini/Claude), rồi Claude thật
        if gemini_key:
            add(f'khóa Gemini của Thầy ({GEMINI_MODELS[0]})', 'gemini', GEMINI_MODELS[0])
        if niner_key:
            dm = _default_9router_model()
            add(f'9Router ({dm})', 'router', dm)
        if _real_claude_key(claude_key):
            add('khóa Claude của Thầy (có tính tiền)', 'claude', CLAUDE_MODEL_STRONG)
        # Model 9Router đang được nhớ là hết lượt / chết → xếp cuối (đi thẳng dự phòng)
        r.sort(key=lambda x: x[1] == 'router' and is_dead(x[2]))
        self.routes = r
        self.pos = 0
        self.notices = []
        self.last_error = ''
        self._lock = threading.Lock()

    def current(self):
        with self._lock:
            return self.routes[self.pos] if self.pos < len(self.routes) else None

    def router_off(self) -> bool:
        """Lượt giải này không còn dùng 9Router (đã chuyển đường / model hết lượt)."""
        from core.model_chain import is_dead
        cur = self.current()
        return cur is None or cur[1] != 'router' or is_dead(cur[2])

    def _invoke(self, kind: str, mdl: str, prompt: str) -> str:
        gemini_key, claude_key, niner_key, niner_url = self.keys
        if kind == 'router':
            return _call_9router(prompt, mdl, niner_key, niner_url)
        if kind == 'gemini':
            return _call_gemini(prompt, mdl, gemini_key)
        return _call_claude(prompt, mdl, claude_key)

    def _fail(self, i: int, err: Exception) -> None:
        from core.gemini_keys import overloaded
        from core.model_chain import (cooldown_for, looks_dead, looks_down, looks_exhausted,
                                      mark_dead, mark_router_down)
        name, kind, mdl = self.routes[i]
        msg = str(err).strip().replace('\n', ' ')
        with self._lock:
            if self.pos == i:                  # luồng khác chưa chuyển đường
                self.pos = i + 1
                self.last_error = f'{name}: {msg[:200]}'
                if self.pos < len(self.routes):
                    # Câu báo cho thầy ngắn gọn; chi tiết lỗi thô chỉ ghi log
                    if looks_dead(err):
                        why = 'không còn dùng được (model bị gỡ)'
                    elif looks_exhausted(err) or 'hết lượt' in msg:
                        why = 'đã hết lượt'
                    elif 'kết nối' in msg.lower():
                        why = 'không kết nối được'
                    elif kind == 'gemini' and overloaded(err):
                        why = 'đang quá tải'
                    else:
                        why = 'bị lỗi'
                    note = f'{name} {why} → đã tự chuyển sang {self.routes[self.pos][0]}.'
                    self.notices.append(note)
                    print(f'[Giải bài] {note} Chi tiết: {msg[:300]}', flush=True)
        # Ghi nhận toàn cục SAU khi chuyển đường (luồng khác thấy model hết lượt thì
        # đường đã chuyển, câu báo giữ đúng lý do gốc): lượt giải sau / PDF→Word / Nhập
        # đề cũng đi thẳng dự phòng
        if kind == 'router':
            if looks_dead(err):
                mark_dead(mdl, msg)
            elif looks_exhausted(err):
                mark_dead(mdl, msg, ttl=cooldown_for(err))
            elif looks_down(err):
                mark_router_down(err)

    def call(self, prompt: str) -> str:
        """Gọi AI cho 1 phần đề; đường hỏng thì tự chuyển đường kế và gọi lại phần đó."""
        from core.model_chain import is_dead, looks_dead, looks_exhausted, router_down
        while True:
            with self._lock:
                i = self.pos
            if i >= len(self.routes):
                raise RuntimeError(self.last_error or 'Chưa cấu hình API key. Vào Cài đặt → AI để nhập.')
            name, kind, mdl = self.routes[i]
            try:
                if kind == 'router' and is_dead(mdl) and i + 1 < len(self.routes):
                    raise RuntimeError('Không kết nối được 9Router' if router_down()
                                       else f'{mdl} đang hết lượt / không dùng được')
                text = self._invoke(kind, mdl, prompt) or ''
                if not text.strip():
                    raise RuntimeError('AI trả về rỗng')
                if looks_dead(text=text) or looks_exhausted(text=text):
                    raise RuntimeError(text.strip()[:200])
                return text
            except Exception as e:  # noqa: BLE001
                self._fail(i, e)


class _ReviewRoute(_SolveRoute):
    """Nhận xét đề: cùng thứ tự đường gọi như Giải bài, riêng Claude dùng model nhẹ."""

    def _invoke(self, kind: str, mdl: str, prompt: str) -> str:
        if kind == 'claude':
            return _call_claude(prompt, CLAUDE_MODEL_FAST, self.keys[1])
        return super()._invoke(kind, mdl, prompt)


def _workers(route) -> int:
    """Số lượt gọi cùng lúc. Từ hai khóa Gemini trở lên thì như 9Router: đề 28 câu chia 4 phần
    thay vì 6 → vừa xong trong một vòng, vừa đỡ tốn lượt (mỗi khóa chỉ 20 lượt/ngày)."""
    from core.gemini_keys import split
    cur = route.current()
    many = cur and (cur[1] == 'router' or (cur[1] == 'gemini' and len(split(route.keys[0])) > 1))
    return SOLVE_WORKERS if many else SOLVE_WORKERS_DIRECT


def _make_chunks(doc: Document, ids: list, workers: int) -> list:
    """Chia danh sách câu (đúng thứ tự đề) thành các phần gần BẰNG nhau, số phần là bội
    của số luồng (đề 28 câu, 4 luồng → 4 phần × 7 câu: 1 vòng, thay vì 5 phần × 6 = 2
    vòng). Nhóm câu ghép không bị tách (phần chứa câu đầu nhóm lấy cả nhóm)."""
    if not ids:
        return []
    group = {}
    for s in doc.sections:
        for q in s.questions:
            group[q.id] = getattr(q, 'group_id', '') or ''
    n = len(ids)
    rounds = -(-n // (workers * SOLVE_CHUNK_MAX))
    n_chunks = max(1, min(workers * rounds, -(-n // SOLVE_CHUNK_MIN)))
    sizes = [n // n_chunks + (1 if k < n % n_chunks else 0) for k in range(n_chunks)]
    chunks, cur, k = [], [], 0
    for idx, qid in enumerate(ids):
        cur.append(qid)
        nxt = ids[idx + 1] if idx + 1 < n else None
        same_group = nxt is not None and group.get(qid) and group.get(nxt) == group.get(qid)
        if len(cur) >= sizes[min(k, len(sizes) - 1)] and not same_group:
            chunks.append(cur)
            cur, k = [], k + 1
    if cur:
        chunks.append(cur)
    return chunks


def _solve_events(doc: Document, model: str, gemini_key: str = '', claude_key: str = '',
                  niner_key: str = '', niner_url: str = 'http://localhost:20128/v1',
                  vision_model: str = None) -> Generator:
    """Lõi Giải bài dùng chung cho solve_document và stream_solve_document. Yield:
      {'type': 'chunk', 'text': …}            thông báo tiến độ
      {'type': 'notice', 'text': …}           đã tự chuyển đường gọi AI
      {'type': 'partial', 'solutions': {…}, 'done': n, 'total': N}
      {'type': 'done', 'solutions': {…}}  hoặc  {'type': 'error', 'text': …}"""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from core.chuong_trinh import build_scope_prompt

    _, num_to_id = _build_full_prompt(doc)
    if not num_to_id:
        yield {'type': 'done', 'solutions': {}}
        return
    route = _SolveRoute(model, gemini_key, claude_key, niner_key, niner_url)
    if not route.routes:
        yield {'type': 'error', 'text': 'Chưa cấu hình API key. Vào Cài đặt → AI để nhập.'}
        return

    order = list(num_to_id.values())              # đúng thứ tự [CÂU n] toàn cục
    total = len(order)
    vision_model = vision_model or model
    img_items = {}
    if niner_key or gemini_key or _real_claude_key(claude_key):   # đường nào cũng đọc được hình
        img_items = {q.id: (q, ctx, imgs) for q, ctx, imgs in image_questions(doc)
                     if q.id in set(order)}
    scope_text = build_scope_prompt(getattr(doc, 'ai_scope', None))
    workers = _workers(route)
    solutions, errors, told = {}, [], [0]

    def _text_task(ids):
        prompt, _ = _build_full_prompt(doc, only_ids=set(ids))
        got = _parse_solutions(route.call(prompt), num_to_id)
        return {k: v for k, v in got.items() if k in ids}

    def _img_task(qid):
        q, ctx, imgs = img_items[qid]
        sol = _vision_solve_one(q, vision_model, niner_key, niner_url, gemini_key,
                                scope_text, ctx, imgs, skip_router=route.router_off(),
                                claude_key=claude_key, notices=route.notices)
        return {qid: sol} if sol else {}

    def _notices():
        out = []
        while told[0] < len(route.notices):
            out.append({'type': 'notice', 'text': route.notices[told[0]]})
            told[0] += 1
        return out

    def _run(jobs):
        """jobs: [(hàm, đối số)] → yield event theo phần xong trước."""
        with ThreadPoolExecutor(max_workers=max(1, min(len(jobs), workers + (2 if img_items else 0)))) as ex:
            futs = [ex.submit(fn, arg) for fn, arg in jobs]
            for fut in as_completed(futs):
                try:
                    got = fut.result()
                except Exception as e:  # noqa: BLE001
                    errors.append(str(e))
                    got = {}
                got = {k: v for k, v in got.items() if k not in solutions}
                solutions.update(got)
                yield from _notices()
                if got:
                    yield {'type': 'partial', 'solutions': got,
                           'done': len(solutions), 'total': total}

    text_ids = [qid for qid in order if qid not in img_items]
    chunks = _make_chunks(doc, text_ids, workers)
    msg = f'⏳ Đang giải {total} câu: chia {len(chunks)} phần chạy song song'
    if img_items:
        msg += f' + {len(img_items)} câu có hình đọc bằng Vision'
    yield {'type': 'chunk', 'text': msg + '…\n'}
    yield from _run([(_text_task, c) for c in chunks] +
                    [(_img_task, qid) for qid in order if qid in img_items])

    # Giải bù: câu bị AI bỏ sót / phần lỗi / câu có hình mà Vision không đọc được
    # (giải bằng chữ, có ghi chú [HÌNH A] — còn hơn để trống)
    for _ in range(SOLVE_FILL_ROUNDS):
        missing = [qid for qid in order if qid not in solutions]
        if not missing or route.current() is None:
            break
        yield {'type': 'chunk', 'text': f'⏳ Đang giải bổ sung {len(missing)} câu còn thiếu…\n'}
        before = len(solutions)
        yield from _run([(_text_task, c) for c in _make_chunks(doc, missing, workers)])
        if len(solutions) == before:
            break

    if not solutions:
        yield {'type': 'error',
               'text': errors[-1] if errors else (route.last_error or 'AI không trả lời được.')}
        return
    for qid in order:
        if qid not in solutions:
            solutions[qid] = '[AI không giải được câu này — thử lại]'
    yield {'type': 'done', 'solutions': solutions, 'notices': list(route.notices)}


# ── Public API ────────────────────────────────────────────────────

def solve_document(doc: Document,
                   gemini_key: str = '', claude_key: str = '',
                   niner_key: str = '', niner_url: str = 'http://localhost:20128/v1',
                   model_theory: str = None,
                   model_exercise: str = None, notices: list = None) -> dict:
    """Giải toàn đề (không stream — dùng cho giải 1 câu lẻ). Trả {q_id: lời giải}
    hoặc {'error': …}. Model: đề có tự luận / trả lời ngắn → model_exercise.
    notices: nhận câu báo khi tự chuyển khóa (có thể là khóa trả tiền)."""
    model_theory = model_theory or _default_9router_model()
    model_exercise = model_exercise or _default_9router_model()
    has_tu_luan = any(s.type in ('tu_luan', 'tra_loi_ngan')
                      for s in doc.sections if not s.is_theory)
    model = model_exercise if has_tu_luan else model_theory
    for ev in _solve_events(doc, model, gemini_key, claude_key, niner_key, niner_url,
                            vision_model=model_exercise):
        if ev['type'] == 'notice' and notices is not None:
            notices.append(ev['text'])
        if ev['type'] == 'done':
            return ev['solutions']
        if ev['type'] == 'error':
            return {'error': ev['text']}
    return {}


def stream_solve_document(doc: Document,
                          claude_key: str = '', gemini_key: str = '',
                          niner_key: str = '', niner_url: str = 'http://localhost:20128/v1',
                          model_exercise: str = None) -> Generator:
    """Generator event cho /api/ai/solve/stream (xem _solve_events): giao diện nhận
    lời giải từng phần ngay khi xong ('partial') và thông báo khi tự chuyển khóa."""
    yield from _solve_events(doc, model_exercise or _default_9router_model(),
                             gemini_key, claude_key, niner_key, niner_url)


def review_document(doc: Document,
                    gemini_key: str = '', claude_key: str = '',
                    niner_key: str = '', niner_url: str = 'http://localhost:20128/v1',
                    model_review: str = '', notices: list = None) -> str:
    """Nhận xét đề: tìm lỗi, thiếu dữ kiện. Đường gọi AI như Giải bài (_SolveRoute):
    9Router bị chặn / hết lượt / sập → tự chuyển khóa Gemini trực tiếp của Thầy, rồi Claude
    thật. notices (nếu truyền): nhận câu báo "đã tự chuyển sang …" để hiện lên giao diện."""
    # Câu ghép: in đoạn dữ liệu chung trước nhóm — thiếu thì AI báo oan "thiếu dữ kiện"
    questions = []
    for sec in doc.sections:
        if sec.is_theory:
            continue
        for q in sec.questions:
            ctx, _, mem = context_for(sec, q)
            if ctx and q is mem[0]:
                nums = ', '.join(str(m.number) for m in mem)
                questions.append(f'[Dữ liệu chung cho Câu {nums}]: {ctx}')
            questions.append(f'Câu {q.number}: {q.text}')
    if not questions:
        return 'Không có câu hỏi nào để nhận xét.'

    prompt = (
        'Bạn là giáo viên Vật lý THPT có nhiều kinh nghiệm ra đề.\n'
        'Xem xét đề thi sau và CHỈ chỉ ra vấn đề nếu có:\n'
        '- Câu nào thiếu dữ kiện?\n- Câu nào sai Vật lý?\n- Câu nào không rõ ràng?\n\n'
        + '\n'.join(questions)
        + '\n\nNhận xét (nếu đề ổn ghi: "Đề thi không có lỗi rõ ràng."):'
    )
    route = _ReviewRoute(model_review, gemini_key, claude_key, niner_key, niner_url)
    if not route.routes:
        return 'Chưa cấu hình API key.'
    try:
        return route.call(prompt)
    except Exception as e:  # noqa: BLE001 — mọi đường gọi đều hỏng
        from core.model_chain import looks_exhausted
        if looks_exhausted(e):
            return ('Lỗi: mọi đường gọi AI đều đang hết lượt hoặc bị chặn, Thầy thử lại sau. '
                    f'Chi tiết: {str(e)}')
        return f'Lỗi: {str(e)}'
    finally:
        if notices is not None:
            notices.extend(route.notices)
