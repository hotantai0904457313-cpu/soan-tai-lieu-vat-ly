"""Nhiều khóa Gemini trực tiếp: dùng luân phiên, khóa nào hết lượt thì chuyển sang khóa khác.

Thầy nhập tối đa 3 khóa ở Cài đặt (KEY_FIELDS). Mọi luồng AI vẫn truyền MỘT chuỗi gemini_key
như trước: joined(settings) gộp các khóa vào chuỗi đó, generate() tách ra lúc gọi → chỗ nào
kiểm "có khóa Gemini không" bằng `if gemini_key` không phải sửa. Luồng ĐỌC ĐỀ gọi
joined(settings, claude=True): khóa Claude đi chung chuỗi làm đường cuối (core/claude_read.py).

KHÔNG dùng genai.configure(): đó là cấu hình TOÀN CỤC của thư viện, nhiều trang / nhiều phần
đề chạy song song bằng khóa khác nhau sẽ ghi đè khóa của nhau. Ở đây mỗi khóa có client riêng.

Lỗi nào thì đổi khóa:
  - 429 hết lượt           → khóa nghỉ với RIÊNG model đó (Google tính hạn mức theo dự án × model)
  - 401 / 403 / khóa sai   → khóa nghỉ với mọi model, ít phút (khóa mới tạo cần khoảng 1 phút)
  - 404                    → model cũ Google không mở cho tài khoản mới; khóa khác có thể gọi được
  - 503 model quá tải      → thử thêm một lần (khóa khác nếu có) rồi ném ra
  - kết nối cũ bị đóng     → mở kết nối mới, gửi lại một lần
  - treo quá giờ, bị chặn nội dung… là lỗi của model / đề bài, đổi khóa vô ích → ném ra ngay
Khóa miễn phí chỉ có 20 lượt/ngày/model (đo 25/12/2026, 15:00 giờ VN tính lại), lượt bị 503 cũng
bị trừ → không gửi thừa: BUSY_MAX lượt quá tải liền nhau (tính chung mọi luồng) thì nghỉ hẳn model
đó BUSY_REST giây, nơi gọi đi thẳng đường dự phòng. Đo 25/12/2026 lúc 3.8 quá tải mà cứ gửi: 20
lượt, 225 giây, chỉ giải được 3/10 câu.
Mọi khóa đều hết lượt → HetLuot. Câu lỗi giữ dạng "429 … quota … retry in Ns" để những chỗ đang
đọc lỗi (model_chain.looks_exhausted, pdf_to_word._direct_quota_cooldown) hiểu như lỗi của Google.
"""
import itertools
import re
import threading
import time

KEY_FIELDS = ('gemini_api_key', 'gemini_api_key_2', 'gemini_api_key_3')

REST_DAY_DEFAULT = 1800 # hết lượt NGÀY mà lỗi không ghi phải chờ bao lâu (thường Google ghi rõ)
REST_MINUTE = 30        # hết lượt PHÚT mà lỗi không ghi phải chờ bao lâu
REST_BAD_KEY = 120
REST_NO_MODEL = 3600
WAIT_MINUTE = 150       # chỉ vướng giới hạn theo PHÚT: chịu chờ tổng cộng bấy nhiêu, chưa sang khóa Claude
PAUSE_BUSY = (3,)       # nghỉ trước mỗi lần thử lại khi model quá tải
BUSY_MAX = 3
BUSY_REST = 120

_lock = threading.Lock()
_rest: dict = {}        # (khóa, model hoặc '*') → (nghỉ đến lúc, loại, câu lỗi)
_busy: dict = {}        # khóa → số lượt gọi đang chạy
_last: dict = {}        # khóa → thứ tự lần dùng gần nhất
_jam: dict = {}         # model → (số lượt quá tải / treo liền nhau, bỏ qua đến lúc, lượt hỏng gần nhất)
_clients: dict = {}
_tick = itertools.count(1)


class HetLuot(RuntimeError):
    """Mọi khóa Gemini đều hết lượt cho model này."""


def _parts(keys) -> list:
    # Dấu * là chữ che khóa cũ trong ô Cài đặt: dán chèn vào "***" thì phần sao không phải khóa
    return list(dict.fromkeys(k for k in re.split(r'[\s,;]+', str(keys or '').replace('*', ' ')) if k))


def split(keys) -> list:
    """Chuỗi chứa một hay nhiều khóa → danh sách khóa GEMINI, bỏ trùng, giữ thứ tự."""
    return [k for k in _parts(keys) if not k.startswith('sk-')]


def claude_key(keys) -> str:
    """Khóa Claude thật đi kèm trong chuỗi khóa ('' = nơi gọi không cho dùng Claude)."""
    return next((k for k in _parts(keys) if k.startswith('sk-ant')), '')


def joined(settings: dict, claude: bool = False) -> str:
    """Mọi khóa Gemini trong Cài đặt → một chuỗi truyền cho các luồng AI ('' = chưa có khóa).
    claude=True: kèm khóa Claude thật, chỉ dành cho luồng đọc đề."""
    ks = split('\n'.join(str(settings.get(f) or '') for f in KEY_FIELDS))
    return '\n'.join(ks + ([ck] if claude and (ck := claude_key(settings.get('claude_api_key'))) else []))


def reset(key: str = None) -> None:
    """Quên trạng thái nghỉ của một khóa (hoặc mọi khóa) — sau khi lưu Cài đặt / bấm Kiểm tra."""
    with _lock:
        _jam.clear()
        for k in [x for x in _rest if key is None or x[0] == key]:
            _rest.pop(k)


def retry_seconds(msg: str) -> float:
    """Số giây Google bảo chờ trong lỗi 429 ("Please retry in 55m27.8s" / "retry in 23s")."""
    m = re.search(r'retry in\s+(?:(\d+)h)?(?:(\d+)m)?([\d.]+)s', msg or '', re.I)
    if not m:
        return 0.0
    try:
        return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + float(m.group(3))
    except ValueError:
        return 0.0


def _code(e) -> int:
    try:
        c = int(getattr(e, 'code', 0) or 0)
    except (TypeError, ValueError):
        c = 0
    if not c:
        m = re.match(r'\s*(\d{3})\b', str(e))
        c = int(m.group(1)) if m else 0
    return c


def _reason(e) -> tuple:
    """(loại, số giây cho khóa nghỉ). Loại: 'ngay' / 'phut' hết lượt, 'khoa' khóa hỏng, 'model'
    tài khoản không có model này, '' = không phải lỗi của khóa."""
    msg, code = str(e), _code(e)
    low = msg.lower()
    if code == 429 or 'resource_exhausted' in low or 'exceeded your current quota' in low:
        sec = retry_seconds(msg)
        if 'perday' in low or 'per day' in low or sec > 60:
            return 'ngay', max(60, sec or REST_DAY_DEFAULT)
        return 'phut', sec + 1 if sec else REST_MINUTE
    if code in (401, 403) or 'api key not valid' in low or 'api key expired' in low:
        return 'khoa', REST_BAD_KEY
    if code == 404:
        return 'model', REST_NO_MODEL
    return '', 0


def _hang(e) -> bool:
    low = str(e).lower()
    return _code(e) == 504 or 'timed out' in low or 'deadline' in low


def overloaded(e) -> bool:
    """Google quá tải / treo: lỗi của model, không nói gì về khóa."""
    return _code(e) in (500, 502, 503) or _hang(e)


def _dropped(e) -> bool:
    """Kết nối giữ sẵn từ lượt trước đã bị đóng (để lâu, máy ngủ dậy, đổi mạng) — gửi lại là được."""
    low = str(e).lower()
    return any(k in low for k in ('connection aborted', 'connection reset', 'forcibly closed',
                                  'remote end closed', 'eof occurred'))


def next_model_may_work(e) -> bool:
    """Lỗi chỉ dính tới MODEL đang gọi (hết lượt, quá tải, treo, bị gỡ) → model khác còn chạy."""
    low = str(e).lower()
    return (_code(e) in (404, 429) or overloaded(e)
            or any(k in low for k in ('quota', 'rate limit', 'high demand', 'overloaded')))


def _client(key: str):
    with _lock:
        c = _clients.get(key)
    if c is None:
        import google.ai.generativelanguage as glm
        # REST, không dùng gRPC mặc định: khóa kiểu mới "AQ." đã chạy thật qua REST + tiêu đề
        # x-goog-api-key (web chấm bài của Thầy); và lúc model quá tải, REST báo 503 sau ~14 s
        # còn gRPC treo tới hết giờ (đo 25/12/2026)
        c = glm.GenerativeServiceClient(client_options={'api_key': key}, transport='rest')
        with _lock:
            c = _clients.setdefault(key, c)
    return c


def _send(key: str, model: str, contents, system, config, timeout):
    import google.generativeai as genai
    gm = genai.GenerativeModel(model, system_instruction=system) if system else genai.GenerativeModel(model)
    gm._client = _client(key)
    # retry=None: mặc định thư viện âm thầm gọi lại khi 503 cho tới hết giờ, Thầy chỉ thấy app đứng
    kw = {'request_options': {'timeout': timeout, 'retry': None}}
    if config:
        kw['generation_config'] = config
    return gm.generate_content(contents, **kw)


def _take(keys: list, model: str, tried: set):
    """Khóa rảnh nhất chưa thử trong lượt này; bằng nhau thì khóa lâu chưa dùng nhất."""
    now = time.time()
    with _lock:
        free = [k for k in keys if k not in tried
                and all(_rest.get((k, m), (0,))[0] <= now for m in ('*', model))]
        if not free:
            return None
        k = min(free, key=lambda x: (_busy.get(x, 0), _last.get(x, 0)))
        _rest.pop((k, model), None)                # đã hết giờ nghỉ
        _busy[k] = _busy.get(k, 0) + 1
        _last[k] = next(_tick)
        return k


def _hide(text: str, keys: list) -> str:
    for k in keys:
        text = text.replace(k, '***')
    return text


def _all_failed(keys: list, model: str, errs: dict) -> Exception:
    """Lỗi ném ra khi không còn khóa nào gọi được."""
    if len(keys) == 1 and errs:                    # một khóa: giữ nguyên lỗi của Google như trước
        e = errs[keys[0]]
        return e if keys[0] not in str(e) else RuntimeError(_hide(str(e), keys))
    with _lock:
        recs = [r for k in keys for m in ('*', model) if (r := _rest.get((k, m)))]
    quota = [r for r in recs if r[1] in ('ngay', 'phut')]
    if quota:
        until, kind, _ = min(quota)                # khóa hồi sớm nhất
        sec = max(1, round(until - time.time()))
        if kind == 'phut':
            sec = min(sec, 60)                     # quá 60 là _reason coi như hết lượt NGÀY
        who = f'cả {len(keys)} khóa Gemini đều' if len(keys) > 1 else 'khóa Gemini'
        return HetLuot(f'429 quota: {who} hết lượt {model}'
                       f'{" (PerDay)" if kind == "ngay" else ""}. Please retry in {sec}s.')
    return RuntimeError(_hide(recs[-1][2] if recs else 'Không khóa Gemini nào gọi được', keys))


def generate(keys: str, model: str, contents, *, system: str = None, config: dict = None,
             timeout: float = 300, pauses: tuple = None):
    """Gọi model bằng một trong các khóa, trả response của thư viện (như generate_content).
    Khóa hết lượt / hỏng thì tự thử khóa khác; lỗi không phải của khóa thì ném ra ngay.
    pauses: thay PAUSE_BUSY; () = model quá tải thì không thử lại."""
    ks = split(keys)
    if not ks:
        raise RuntimeError('Chưa có khóa Gemini. Vào Cài đặt → AI để nhập.')
    errs: dict = {}
    pauses = list(PAUSE_BUSY if pauses is None else pauses)
    noi_lai = 1
    while True:
        if time.time() < _jam.get(model, (0, 0))[1]:
            raise RuntimeError(f'503 {model} đang quá tải (vài lượt vừa rồi đều hỏng), tạm bỏ qua')
        k = _take(ks, model, set(errs))
        if k is None:
            raise _all_failed(ks, model, errs)
        try:
            r = _send(k, model, contents, system, config, timeout)
            _jam.pop(model, None)
            return r
        except Exception as e:  # noqa: BLE001
            kind, sec = _reason(e)
            if not kind:
                if noi_lai and _dropped(e):
                    noi_lai = 0
                    with _lock:
                        _clients.pop(k, None)
                    continue
                if overloaded(e):
                    with _lock:
                        n, _, luc = _jam.get(model, (0, 0, 0))
                        now = time.time()
                        n = n + 1 if now - luc < 2 * BUSY_REST else 1      # hỏng từ lâu rồi: đếm lại
                        _jam[model] = (n, now + BUSY_REST if n >= BUSY_MAX else 0, now)
                    if pauses and not _hang(e):
                        time.sleep(pauses.pop(0))
                        continue
                raise
            errs[k] = e
            with _lock:
                _rest[(k, '*' if kind == 'khoa' else model)] = (time.time() + sec, kind, str(e)[:600])
            print(f'[Gemini] khóa {ks.index(k) + 1}/{len(ks)} không gọi được {model} '
                  f'({_hide(str(e), ks)[:120]!r}) → nghỉ {round(sec)} giây', flush=True)
        finally:
            with _lock:
                _busy[k] -= 1


def first_model(models: list, call, stop: tuple = (), any_error: bool = False):
    """call(model) lần lượt cho tới khi có kết quả. Lỗi chỉ dính tới model đang gọi → model kế
    (any_error=True: lỗi nào cũng thử model kế); lớp lỗi trong stop → ném ra ngay. Chỉ vướng
    giới hạn theo PHÚT → chờ khóa hồi rồi chạy lại, tổng thời gian chờ không quá WAIT_MINUTE."""
    waited = 0
    while True:
        last = wait = None
        for m in models:
            try:
                return call(m)
            except stop:
                raise
            except Exception as e:  # noqa: BLE001
                if not any_error and not next_model_may_work(e):
                    raise
                last = e
                kind, sec = _reason(e)
                if kind == 'phut':
                    wait = min(sec, wait or sec)
        if wait is None or waited + wait > WAIT_MINUTE:
            raise last
        waited += wait
        time.sleep(wait)


def accepted(key: str, model: str) -> bool:
    """Google có nhận khóa này không. Hỏi bằng lệnh đếm token: không tốn lượt, và vẫn trả lời
    khi model đang quá tải."""
    try:
        _client(key).count_tokens(request={'model': f'models/{model}', 'contents': [
            {'parts': [{'text': 'Vật lý'}]}]}, timeout=20, retry=None)
        return True
    except Exception:  # noqa: BLE001
        return False


def key_ok(e) -> bool:
    """Lỗi cho biết khóa ĐÚNG, chỉ là đang hết lượt."""
    return _reason(e)[0] in ('ngay', 'phut')


def explain(e, key: str = '') -> str:
    """Lỗi khi bấm Kiểm tra một khóa → câu tiếng Việt cho Thầy."""
    raw = _hide(re.split(r'\s\[', str(e))[0], [key] if key else []).strip()
    low, kind = str(e).lower(), _reason(e)[0]
    if 'leaked' in low:
        return 'Google đã khóa khóa này vì bị lộ ra ngoài. Thầy tạo khóa mới rồi dán lại.'
    if kind == 'ngay':
        luc = time.strftime('%H:%M', time.localtime(time.time() + _reason(e)[1]))
        return f'khóa đúng nhưng đã hết lượt miễn phí hôm nay, khoảng {luc} có lại.'
    if kind == 'phut':
        return 'khóa đúng, đang vướng giới hạn mỗi phút. Thầy chờ một phút rồi thử lại.'
    if 'api key not valid' in low or 'api key expired' in low or _code(e) == 401:
        return ('Google không nhận khóa này. Thầy kiểm lại đã dán đủ ký tự chưa; '
                'khóa vừa tạo cần khoảng 1 phút mới chạy.')
    if overloaded(e):
        return 'Google đang quá tải nên chưa thử được. Thầy chờ ít phút rồi bấm Kiểm tra lại.'
    return f'gọi không được: {raw[:220]}'
