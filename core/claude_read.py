"""Đường CUỐI CÙNG để ĐỌC đề: khóa Claude của Thầy (trả tiền theo lượt).

Thầy yêu cầu 25/12/2026: các khóa Gemini hết lượt thì tự chuyển sang Claude. Giải bài, Nhận xét
đề, Nhận diện mức độ đã có đường này (ai_solver._SolveRoute); file này là đường của Nhập đề,
PDF→Word, PDF→Markdown. Trang bị Google chặn nội dung (recitation) KHÔNG đi đường này: vẫn đọc
từng dải / lớp chữ như cũ, vì đó không phải là hết lượt.

Chỉ chạy khi chuỗi khóa có kèm khóa Claude thật (gemini_keys.joined(settings, claude=True)) →
bộ kiểm tra và công cụ đo model không đưa khóa này nên không bao giờ tốn tiền.
"""
import base64
import io
import math
import re
import threading
import time

MAX_TOKENS = 32000      # gồm cả phần suy nghĩ của model 5.x
EFFORT = 'low'          # chép lại trang đề, không phải giải bài

# Nhắc thêm riêng cho Claude khi Nhập đề (lời dặn chung với Gemini giữ nguyên). Đo 25/12/2026 với
# Haiku: đề 37 câu có chữ "HẾT" ở giữa chỉ đọc ra 27; file Word 38 câu bị thêm câu "Đánh giá các
# phát biểu sau" vào 6 câu vốn không có
NHAC_CA_DE = ('\n- Đọc tới hết ảnh cuối cùng (file chữ: tới dòng cuối cùng), kể cả phần nằm SAU chữ "HẾT", vì một '
              'file có thể gồm nhiều đề. Không bỏ sót câu nào.'
              '\n- Giữ đúng thứ tự câu trong đề. Không gom các câu cùng dạng ở xa nhau vào một phần: '
              'gặp câu khác dạng thì mở phần mới.')
NHAC_NGUYEN_VAN = ('\n- Chép nguyên văn. Không tự thêm câu dẫn, tên phần hay bất kỳ chữ nào không có trong đề, '
                   'không tả hình vẽ bằng lời.')

# Cỡ ảnh Claude thật sự nhìn thấy; to hơn thì bị thu nhỏ ngầm → toạ độ hình trả về lệch
_MAX_EDGE, _MAX_CELLS = 2576, 4784

_lock = threading.Lock()
_calls: dict = {}       # việc ('nhap' / 'pdf') → số lượt đã gọi


def count(viec: str) -> int:
    """Số lượt đã gọi cho một việc — app so trước / sau để báo Thầy lần này có tốn tiền Claude."""
    with _lock:
        return _calls.get(viec, 0)


def read(prompt: str, images: list, key: str, viec: str) -> tuple:
    """images: [(kiểu ảnh, base64)]. Trả (chữ, bị cắt giữa chừng)."""
    import anthropic
    from config import CLAUDE_MODEL_READ
    from core.ai_solver import claude_text
    if viec == 'nhap':      # một ảnh = một trang / một dải: lời dặn bảo bỏ câu cụt ở mép, đừng nhắc ngược lại
        prompt += '\n\nNHẮC THÊM:' + (NHAC_CA_DE if len(images) != 1 else '') + NHAC_NGUYEN_VAN
    content = [{'type': 'image', 'source': {'type': 'base64', 'media_type': mt, 'data': d}}
               for mt, d in images]
    t = time.time()
    with anthropic.Anthropic(api_key=key, max_retries=4, timeout=600).messages.stream(
            model=CLAUDE_MODEL_READ, max_tokens=MAX_TOKENS, output_config={'effort': EFFORT},
            messages=[{'role': 'user', 'content': content + [{'type': 'text', 'text': prompt}]}]) as s:
        msg = s.get_final_message()
    with _lock:
        _calls[viec] = _calls.get(viec, 0) + 1
    print(f'[Claude] đọc đề ({viec}): {len(images)} ảnh, {msg.usage.input_tokens} + '
          f'{msg.usage.output_tokens} token, {time.time() - t:.0f}s', flush=True)
    return claude_text(msg), msg.stop_reason == 'max_tokens'


def _fit(w: int, h: int) -> tuple:
    """Cỡ lớn nhất cùng tỉ lệ mà Claude không phải thu nhỏ."""
    def ok(a, b):
        return (max(a, b) <= _MAX_EDGE - 28
                and math.ceil(a / 28) * math.ceil(b / 28) <= _MAX_CELLS)
    if ok(w, h):
        return w, h
    lo, hi = 0.0, 1.0
    for _ in range(20):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ok(max(1, round(w * mid)), max(1, round(h * mid))) else (lo, mid)
    return max(1, round(w * lo)), max(1, round(h * lo))


_BOX_RE = re.compile(r'("(bbox|box_2d)"\s*:\s*\[)' + r'\s*(-?[\d.]+)\s*,' * 3 + r'\s*(-?[\d.]+)\s*\]')


def _boxes_to_prompt_units(text: str, w: int, h: int) -> str:
    """Toạ độ pixel Claude ghi → đơn vị mà bộ đọc trang đang dùng: bbox [x0, y0, x1, y1] theo %,
    box_2d [ymin, xmin, ymax, xmax] thang 0–1000."""
    def rep(m):
        a = [float(x) for x in m.groups()[2:]]
        size, scale = ((w, h), 100) if m.group(2) == 'bbox' else ((h, w), 1000)
        v = [min(scale, max(0, x / size[i % 2] * scale)) for i, x in enumerate(a)]
        return m.group(1) + ', '.join(f'{x:.1f}' for x in v) + ']'
    return _BOX_RE.sub(rep, text)


def read_page(img_bytes: bytes, prompt: str, key: str) -> tuple:
    """Đọc ảnh một trang bằng đúng lời dặn của luồng PDF. Trả (chữ, bị cắt giữa chừng).
    Claude ghi toạ độ chuẩn hoá (%, 0–1000) kém chính xác → bảo ghi pixel rồi tự đổi đơn vị."""
    from PIL import Image
    with Image.open(io.BytesIO(img_bytes)) as im:
        im = im.convert('RGB')
        w, h = _fit(*im.size)
        if (w, h) != im.size:
            im = im.resize((w, h), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, 'JPEG', quality=90)
    has_box = '"bbox"' in prompt or '"box_2d"' in prompt
    if has_box:
        prompt += (f'\n\nTOẠ ĐỘ HÌNH: ảnh này rộng {w} pixel, cao {h} pixel. Ghi các số trong bbox / box_2d '
                   'bằng PIXEL của ảnh, giữ đúng thứ tự số đã nêu ở trên (không theo %, không theo thang 0–1000).')
    text, cut = read(prompt, [('image/jpeg', base64.b64encode(buf.getvalue()).decode())], key, 'pdf')
    return (_boxes_to_prompt_units(text, w, h) if has_box else text), cut
