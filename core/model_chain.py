"""Danh sách model Vision qua 9Router theo thứ tự ưu tiên + tự chuyển khi model chết.

Vì sao có file này: nhà cung cấp Antigravity khai tử model không báo trước (3.5 →
13/08/2026, 3.6 + 3.7 → 11/10/2026), mỗi lần phải sửa tên model ở ~22 chỗ. Giờ tên
model chỉ khai báo ở config.VISION_MODELS; nơi gọi AI lấy danh sách qua vision_models()
và chạy qua run_chain() — model chết thì tự thử model kế, không phải sửa code.

Ba kiểu "model chết" đã gặp thật:
  - HTTP 404 "Requested entity was not found"
  - 9Router bọc 404 đó thành HTTP 503 "... [404]: ... NOT_FOUND ... (reset after 2m)"
  - HTTP 200 kèm câu "Gemini 3.5 Flash is no longer available. Please switch to ..."
    thay cho nội dung (không có lỗi HTTP — phải đọc NỘI DUNG mới biết)
"""
import re
import threading
import time

try:
    from config import VISION_MODELS as _CONFIGURED
except Exception:  # chạy lẻ ngoài app
    _CONFIGURED = None

# CHỈ dùng khi chạy lẻ ngoài app (không nạp được config) — danh sách thật ở config.py
_FALLBACK = ['ag/gemini-3-flash', 'ag/gemini-3.8-flash-low']

# Giá trị "để app tự chọn theo danh sách" cho các tham số model
VISION_AUTO = 'auto'

DEAD_TTL = 600          # nhớ model chết 10 phút: không tốn ~3 s thử lại ở mỗi lượt gọi
DOWN_TTL = 300          # 9Router KHÔNG CHẠY: nhớ 5 phút (mỗi lần nối hỏng mất 4–13 s, đo 25/12/2026)
_down_until = 0.0
_dead: dict = {}        # model -> (thời điểm đánh dấu, số giây nhớ)
_lock = threading.Lock()

_DEAD_MARKS = ('requested entity was not found', 'not_found', 'no longer available',
               'model not found', 'model_not_found', 'unknown model')

# HẾT LƯỢT (quota) — tạm thời, nhưng thử lại ngay cũng vô ích. 9Router báo kiểu
# "All accounts unavailable … (reset after 2h 30m 5s)" (HTTP 503/429). 429 trơn
# (giới hạn theo phút) KHÔNG nằm đây — nơi gọi tự chờ vài giây rồi thử lại.
_QUOTA_MARKS = ('reset after', 'all accounts unavailable', 'no more accounts',
                'quota', 'exhausted', 'insufficient', 'credit', 'capacity')
QUOTA_TTL_DEFAULT = 300     # không đọc được "reset after" → nhớ 5 phút
QUOTA_TTL_MAX = 1800        # nhớ tối đa 30 phút rồi thử lại 9Router (tài khoản khác có thể đã hồi)
BANNED_TTL = 6 * 3600       # nhà cung cấp CẤM tài khoản (403): 9Router ghi "reset after 12s" nhưng hỏi lại vẫn 403,
                            # mỗi lần mất 10–33 giây (đo 26/12/2026). Nhưng một lần 403 chưa chắc: 9Router có nhiều
                            # tài khoản, ghép mã lỗi của tài khoản bị cấm với giờ hồi của tài khoản còn tốt. → lần
                            # đầu nghỉ BAN_FIRST, hỏi lại vẫn 403 mới nghỉ BANNED_TTL. Nhớ qua lần khởi động lại;
                            # gọi được một lần, Lưu Cài đặt hoặc "Kiểm tra 9Router" thì quên
BAN_FIRST = 600
_403_RE = re.compile(r'\[403\]|HTTP 403\b')
_lan_403: dict = {}         # model → lúc gặp 403 lần đầu
_so_cam = None              # file nhớ các model bị cấm (app đặt lúc khởi động; bộ kiểm tra không dùng)


class ModelDead(RuntimeError):
    """Model không còn được nhà cung cấp phục vụ (khác với lỗi mạng / hết hạn mức)."""


def configured() -> list:
    models = [m for m in (_CONFIGURED or _FALLBACK) if m]
    return models or list(_FALLBACK)


def primary() -> str:
    """Model sẽ được thử đầu tiên lúc này (model còn sống đứng trước nhất)."""
    return vision_models()[0]


def router_off() -> bool:
    """Mọi model 9Router đang tắt / hết lượt / chết → các luồng đọc đề đang chạy bằng khóa trực
    tiếp: API luôn báo bản trả lời có bị cắt hay không, và mỗi lượt đều đáng tiền."""
    return all(is_dead(m) for m in vision_models())


def is_auto(model) -> bool:
    return not model or model == VISION_AUTO


def looks_down(err) -> bool:
    """Không nối được tới 9Router (chưa bật / đã tắt) — khác với model chết hay hết lượt."""
    low = str(err or '')[:400].lower()
    return any(k in low for k in ('connection error', 'không kết nối được', 'connection refused'))


def router_down() -> bool:
    return time.time() < _down_until


def mark_router_down(err='') -> None:
    """Mọi model 9Router (tên có '/') nghỉ 5 phút → các trang / lượt sau đi thẳng khóa trực tiếp.
    Lưu Cài đặt hoặc bấm "Kiểm tra 9Router" thấy đang chạy thì quên ngay (reset)."""
    global _down_until
    if router_down():
        return              # tính từ lần nối hỏng đầu, không gia hạn → 5 phút sau tự thử nối lại
    print(f'[Model] 9Router không chạy ({str(err)[:100]}) → dùng khóa trực tiếp', flush=True)
    _down_until = time.time() + DOWN_TTL


def is_dead(model: str) -> bool:
    """Model đang bị đánh dấu chết HOẶC hết lượt (còn trong thời gian nhớ), hoặc là model
    9Router trong lúc 9Router không chạy."""
    if '/' in (model or '') and router_down():
        return True
    with _lock:
        rec = _dead.get(model)
        if rec is None:
            return False
        t, ttl = rec
        if time.time() - t > ttl:
            _dead.pop(model, None)
            return False
        return True


def remember_in(path: str) -> None:
    """App gọi lúc khởi động: nạp lại các model đang bị cấm từ file, và từ nay ghi vào đó."""
    global _so_cam
    import json
    _so_cam = path
    try:
        with open(path, encoding='utf-8') as f:
            cu = json.load(f)
        with _lock:
            for m, d in cu.items():
                if time.time() - d['dau'] < 86400:
                    _lan_403[m] = d['dau']
                if 0 < d.get('den', 0) - time.time() <= BANNED_TTL:
                    _dead[m] = (d['den'] - BANNED_TTL, BANNED_TTL)
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        pass


def _ghi_cam() -> None:
    if not _so_cam:
        return
    import json
    try:
        with _lock:
            so = {m: {'dau': t, **({'den': _dead[m][0] + BANNED_TTL} if _dead.get(m, (0, 0))[1] == BANNED_TTL else {})}
                  for m, t in _lan_403.items()}
        with open(_so_cam, 'w', encoding='utf-8') as f:
            json.dump(so, f)
    except OSError:
        pass


def _nghi_403(model: str, why: str, ttl: int) -> int:
    """403: lần đầu nghỉ BAN_FIRST; ≥ 5 phút sau hỏi lại vẫn 403 (trong vòng một ngày) → bị cấm thật."""
    if not _403_RE.search(why or ''):
        return ttl
    now = time.time()
    dau = _lan_403.get(model, 0)
    if now - dau >= 86400:
        dau = _lan_403[model] = now
    return BANNED_TTL if now - dau >= 300 else max(ttl, BAN_FIRST)


def mark_ok(model: str) -> None:
    """Vừa gọi được → không phải bị cấm."""
    if _lan_403.pop(model, None) is not None:
        _ghi_cam()


def mark_dead(model: str, why: str = '', ttl: int = None) -> None:
    """ttl: số giây nhớ (mặc định DEAD_TTL). Hết lượt dùng cooldown_for(lỗi)."""
    ttl = _nghi_403(model, why, int(ttl or DEAD_TTL))
    with _lock:
        first = model not in _dead
        _dead[model] = (time.time(), ttl)
    if model in _lan_403:
        _ghi_cam()
    if first:
        print(f'[Model] {model} không dùng được ({(why or "").strip()[:140]}) '
              f'→ chuyển đường kế, thử lại sau {max(1, round(ttl / 60))} phút', flush=True)


def looks_exhausted(err=None, text=None) -> bool:
    """Lỗi / nội dung trả về có phải dấu hiệu HẾT LƯỢT (quota) không."""
    low = ''
    if err is not None:
        low = str(err)[:800].lower()
    elif text is not None:
        t = (text or '').strip()
        # Câu báo hết lượt luôn ngắn; lời giải / đề thi dài hơn nhiều
        low = t.lower() if 0 < len(t) < 400 else ''
    return bool(low) and any(k in low for k in _QUOTA_MARKS)


def cooldown_for(err) -> int:
    """Số giây nên tránh model sau lỗi err: đọc "reset after 2h 30m 5s" của 9Router,
    kẹp trong [60 s, QUOTA_TTL_MAX]; không đọc được → QUOTA_TTL_DEFAULT. (403: _nghi_403 lo tiếp.)"""
    m = re.search(r'reset after\s+((?:\d+\s*[hms]\s*)+)', str(err or ''), re.I)
    if not m:
        return QUOTA_TTL_DEFAULT
    sec = 0
    for n, u in re.findall(r'(\d+)\s*([hms])', m.group(1).lower()):
        sec += int(n) * {'h': 3600, 'm': 60, 's': 1}[u]
    return max(60, min(QUOTA_TTL_MAX, sec))


def reset() -> None:
    global _down_until
    _down_until = 0.0
    with _lock:
        _dead.clear()
        _lan_403.clear()
    _ghi_cam()


def vision_models(preferred=None) -> list:
    """Danh sách model để thử lần lượt.
    preferred là tên model cụ thể → CHỈ model đó (người gọi đã chọn đích danh).
    preferred rỗng / 'auto' → danh sách cấu hình, model đang bị đánh dấu chết xếp cuối
    (vẫn thử khi mọi model khác đều hỏng, để không bao giờ trả về danh sách rỗng)."""
    if not is_auto(preferred):
        return [preferred]
    models = configured()
    return [m for m in models if not is_dead(m)] + [m for m in models if is_dead(m)]


def looks_dead(err=None, text=None) -> bool:
    """Lỗi / nội dung trả về có phải dấu hiệu model đã bị khai tử không."""
    if err is not None:
        low = str(err)[:600].lower()
        if any(k in low for k in _DEAD_MARKS):
            return True
    if text is not None:
        t = (text or '').strip()
        # Thông báo khai tử luôn ngắn; đề thi dài hơn nhiều và không chứa cụm này
        if 0 < len(t) < 400 and 'no longer available' in t.lower():
            return True
    return False


def run_chain(call, preferred=None, passthrough: tuple = ()):
    """Gọi call(model) lần lượt theo vision_models(preferred).
    Model chết (ModelDead hoặc lỗi khớp looks_dead) → đánh dấu rồi thử model kế.
    9Router không chạy → ModelDead ngay (nơi gọi chuyển khóa Gemini trực tiếp).
    Lỗi khác (mạng, 429, bị Google chặn…) → ném ra ngay cho nơi gọi xử lý như cũ.
    passthrough: các lớp lỗi mang NỘI DUNG trang (vd. VisionTruncated) — không soi
    nội dung của chúng để khỏi nhận nhầm chữ trong đề là dấu hiệu model chết."""
    last = None
    for m in vision_models(preferred):
        if router_down():
            raise ModelDead('9Router không chạy')
        try:
            r = call(m)
            mark_ok(m)
            return r
        except Exception as e:  # noqa: BLE001
            if passthrough and isinstance(e, passthrough):
                raise
            if looks_down(e):
                mark_router_down(e)
                raise ModelDead('9Router không chạy') from e
            # Thứ tự xét quan trọng: 9Router bọc 404 (chết) thành 503 "... reset after 2m"
            # → xét "chết" trước, rồi mới tới "hết lượt" (cũng có "reset after")
            if looks_dead(e):
                mark_dead(m, str(e))
                last = e
                continue
            if looks_exhausted(e):
                # Hết lượt: thử model kế; hết cả → ModelDead để nơi gọi chuyển khóa Gemini
                mark_dead(m, str(e), ttl=cooldown_for(e))
                last = ModelDead(str(e)[:300])
                continue
            if isinstance(e, ModelDead):
                mark_dead(m, str(e))
                last = e
                continue
            raise
    if isinstance(last, ModelDead):
        raise last
    raise ModelDead(str(last) if last else 'Không có model Vision nào dùng được')
