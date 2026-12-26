"""Tiến độ của một lần Nhập đề: trang web hỏi mỗi giây để Thầy thấy app đang làm tới đâu."""
import threading
import time

_lock = threading.Lock()
_viec: dict = {}          # mã do trang web đặt → (chữ, lúc ghi)
GIU = 1800


def dat(ma: str, chu: str) -> None:
    if not ma:
        return
    now = time.time()
    with _lock:
        for k in [k for k, (_, t) in _viec.items() if now - t > GIU]:
            _viec.pop(k, None)
        _viec[ma] = (chu, now)


def lay(ma: str) -> str:
    with _lock:
        return _viec.get(ma, ('', 0))[0]


def xong(ma: str) -> None:
    with _lock:
        _viec.pop(ma, None)
