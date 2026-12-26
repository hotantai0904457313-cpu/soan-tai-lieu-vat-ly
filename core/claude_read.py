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
import queue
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


# Google có lúc nhận bài mà im lặng: đo 26/12/2026, đề 7 trang mất 127 giây thì 94 giây là đứng chờ khóa
# Gemini hết giờ, sau đó Claude đọc xong cả 7 trang trong 19 giây. → quá CHO_GEMINI giây chưa có trả lời
# thì Claude chạy kèm, bản nào xong trước dùng bản đó (một trang ≈ 0,002 USD)
CHO_GEMINI = 20
NGHI_GEMINI = 600       # vừa chậm như vậy: 10 phút tới đi thẳng Claude, khỏi chờ lại ở từng trang
_cho = CHO_GEMINI       # None = tiết kiệm: chờ Gemini tới cùng, chỉ dùng Claude khi Gemini báo lỗi
CHO_CLAUDE = 90         # ngược lại, khi Claude là đường chính mà im lặng ngần này giây thì hỏi kèm Gemini
_cham_den = 0.0
_nghi_luc = 0.0         # lần gần nhất có MỘT TRANG quá hạn chờ: các trang còn đang xếp hàng khỏi chờ nữa
_qua_han = 0.0          # lần gần nhất có lượt bất kì quá hạn chờ (để nói lí do cho đúng)


def set_mode(settings: dict) -> None:
    """Theo Cài đặt → AI, doc_de: 'nhanh' = quá CHO_GEMINI giây thì Claude chạy kèm · 'claude' = Claude
    đọc luôn, Gemini là dự phòng · 'tiet_kiem' = chờ Gemini tới cùng."""
    global _cho, _nghi_luc
    _nghi_luc = 0.0         # mỗi đề tính lại từ đầu, đừng để đề trước làm đề sau tốn tiền
    _cho = {'tiet_kiem': None, 'claude': 0}.get((settings or {}).get('doc_de'), CHO_GEMINI)


def gemini_slow() -> bool:
    return _cho == 0 or (_cho is not None and time.time() < _cham_den)


def reset_slow() -> None:
    global _cham_den, _nghi_luc, _qua_han
    _cham_den = _nghi_luc = _qua_han = 0.0


def ly_do(tu: float) -> str:
    """Vì sao từ lúc tu tới giờ phải nhờ khóa Claude — cho câu báo có tính tiền."""
    if _cho == 0:
        return 'Cài đặt đang để Claude đọc đề'
    return ('Google trả lời chậm' if gemini_slow() or _qua_han >= tu
            else 'Các khóa Gemini không gọi được (hết lượt hoặc Google quá tải)')


class Luot:
    """Một lượt đọc. bat_dau: lúc yêu cầu thật sự được gửi đi (None = còn xếp hàng, chưa tính giờ chờ);
    xong: đã có bản đọc, lượt nào còn xếp hàng thì đừng gửi nữa; nguon: 'gemini' hay 'claude' đọc."""

    def __init__(self, bat_dau: float = None):
        self.bat_dau = bat_dau
        self.xong = threading.Event()
        self.nguon = ''

    def vao(self) -> None:
        """Gọi ngay trước khi gửi, sau khi đã qua hàng đợi."""
        if self.xong.is_set():
            raise RuntimeError('đã có bản đọc khác, không gửi nữa')
        if self.bat_dau is None:
            self.bat_dau = time.time()


def with_backup(gemini, claude, stop: tuple = (), luot: Luot = None, trang: int = 1):
    """gemini() là đường chính, claude() là đường dự phòng có tính tiền.
    Gemini lỗi → Claude. Gemini quá _cho giây (tính từ lúc gửi, không tính lúc xếp hàng) chưa xong → Claude
    chạy kèm, lấy bản xong trước. Đang nhớ là Google chậm, hoặc Cài đặt chọn Claude đọc luôn → ngược lại: Claude
    trước, quá CHO_CLAUDE giây thì hỏi kèm Gemini. Lỗi thuộc stop (Google chặn nội dung) → ném ra ngay.
    trang: số trang trong lượt (cả đề một lượt thì lâu là bình thường, đừng kết luận Google chậm)."""
    global _cham_den, _nghi_luc, _qua_han
    luot = luot or Luot(time.time())
    cho = _cho              # Thầy đổi Cài đặt giữa chừng thì lượt đang chạy vẫn theo mức cũ
    dao = gemini_slow()
    ham = {'gemini': gemini, 'claude': claude}
    chinh, phu = ('claude', 'gemini') if dao else ('gemini', 'claude')
    kq: queue.Queue = queue.Queue()
    dang: set = set()
    loi: dict = {}
    t_dau = time.time()

    def chay(ten):
        dang.add(ten)

        def _t():
            try:
                kq.put((ten, ham[ten](), None))
            except BaseException as e:  # noqa: BLE001 — chuyển lỗi về luồng gọi
                kq.put((ten, None, e))
        threading.Thread(target=_t, daemon=True).start()

    def con_cho() -> float:
        """Còn bao lâu nữa thì đường phụ chạy kèm (≤ 0 = ngay)."""
        if dao:
            return CHO_CLAUDE - (time.time() - t_dau)
        if luot.bat_dau is None:            # đang xếp hàng: chỉ thôi chờ khi trang khác vừa cho thấy Google chậm
            return 0.0 if gemini_slow() or time.time() - _nghi_luc < 60 else 0.5
        return cho - (time.time() - luot.bat_dau)

    chay(chinh)
    while True:
        han = None
        if phu not in dang and phu not in loi and (dao or cho is not None):
            han = con_cho()
            if han <= 0:
                if not dao:
                    _qua_han = time.time()
                    if trang <= 1 and luot.bat_dau is not None:
                        _nghi_luc = _qua_han
                    print(f'[Đọc đề] Gemini chưa trả lời sau {cho} giây → khóa Claude chạy kèm', flush=True)
                chay(phu)
                continue
        try:
            ten, r, e = kq.get(timeout=han)
        except queue.Empty:
            continue
        dang.discard(ten)
        if e is None:
            luot.nguon = ten
            luot.xong.set()
            if ten == 'claude' and 'gemini' in dang and not dao and \
                    time.time() - (luot.bat_dau or t_dau) > (cho or 0) + 12 * (max(1, trang) - 1):
                _cham_den = time.time() + NGHI_GEMINI
            return r
        loi[ten] = e
        if isinstance(e, stop) and not dang:
            raise e
        con_lai = phu if ten == chinh else chinh
        if con_lai not in dang and con_lai not in loi:
            print(f'[Đọc đề] {ten}: {str(e)[:160]} → {con_lai}', flush=True)
            chay(con_lai)
        elif not dang:
            raise next((x for x in loi.values() if isinstance(x, stop)), None) or loi.get('claude') or e


def count(viec: str) -> int:
    """Số lượt đã gọi cho một việc — app so trước / sau để báo Thầy lần này có tốn tiền Claude."""
    with _lock:
        return _calls.get(viec, 0)


def _gui(may, content: list, prompt: str):
    from config import CLAUDE_MODEL_READ
    with may.messages.stream(
            model=CLAUDE_MODEL_READ, max_tokens=MAX_TOKENS, output_config={'effort': EFFORT},
            messages=[{'role': 'user', 'content': content + [{'type': 'text', 'text': prompt}]}]) as s:
        return s.get_final_message()


def read(prompt: str, images: list, key: str, viec: str) -> tuple:
    """images: [(kiểu ảnh, base64)]. Trả (chữ, bị cắt giữa chừng)."""
    import anthropic
    from core.ai_solver import claude_text
    if viec == 'nhap':      # một ảnh = một trang / một dải: lời dặn bảo bỏ câu cụt ở mép, đừng nhắc ngược lại
        prompt += '\n\nNHẮC THÊM:' + (NHAC_CA_DE if len(images) != 1 else '') + NHAC_NGUYEN_VAN
    content = [{'type': 'image', 'source': {'type': 'base64', 'media_type': mt, 'data': d}}
               for mt, d in images]
    t = time.time()
    with _lock:             # đếm lúc GỬI: Gemini về trước thì lượt này vẫn tính tiền, và vẫn thuộc đề đang nhập
        _calls[viec] = _calls.get(viec, 0) + 1
    try:
        msg = _gui(anthropic.Anthropic(api_key=key, max_retries=2, timeout=240), content, prompt)
    except Exception:
        with _lock:         # hết tiền, sai khóa, quá tải: không đọc được chữ nào thì không báo là có tính tiền
            _calls[viec] -= 1
        raise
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
