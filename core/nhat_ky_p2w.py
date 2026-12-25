# -*- coding: utf-8 -*-
"""
Nhật ký THỜI GIAN của PDF → Word: mỗi lần chuyển ghi MỘT dòng JSON vào
`data/p2w_thoi_gian.jsonl` (24/12/2026).

App chạy bằng pythonw nên không có cửa sổ log — trước đây không biết một lần chuyển chậm
là do AI trả chậm, do cổng chất lượng bắt đọc lại, hay do khâu gắn hình. Xem bằng:

    python xem_thoi_gian.py            (trong vatly-app/)

Mỗi dòng:
  luc, file, trang (dải trang Thầy chọn), cach (hybrid / gemini / odl), tong_s, loi
  buoc      {tên bước: giây}  — go_ma_hoa, khoi_dong_odl, phan_loai, doc_trang, gan_hinh,
                                dung_word, soat
  cho       {tên: giây}       — một luồng phải ĐỨNG CHỜ trong lúc luồng khác vẫn đọc trang
                                (nằm TRONG bước doc_trang, không cộng thêm vào tổng):
                                khoi_dong_odl = dải trang chữ chờ máy chủ ODL bật xong
  dem       {tên: số lần}     — gui_lai (trang AI trả chậm phải gửi thêm 1 lần)…
  trang_doc [{trang, s, nguon: 'ai' | 'dem' (dùng lại lần trước) | 'odl', scan,
              ket: 'dat' | 'ngo' | 'hong', ghi_chu,
              lan: [{model, s, kq}]}]   — từng lần đọc của trang đó và vì sao phải đọc lại

Quy ước: mọi hàm ở đây KHÔNG BAO GIỜ ném lỗi và không làm gì khi không có lần chuyển nào
đang mở — nhật ký chỉ để đo, không được làm hỏng việc chuyển. Tắt hẳn: đặt biến môi
trường P2W_NHAT_KY=0 (bộ test dùng).
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

LOG_PATH = Path(__file__).resolve().parent.parent / 'data' / 'p2w_thoi_gian.jsonl'
MAX_BYTES = 3_000_000           # quá cỡ → đổi tên thành .cu.jsonl (giữ 1 bản), ghi file mới

_LOCK = threading.RLock()
_cur = [None]


class _Lan:
    def __init__(self, info: dict):
        self.t0 = self.t_moc = time.time()
        self.info = dict(info)
        self.buoc: dict = {}
        self.dem: dict = {}
        self.cho: dict = {}
        self.trang: list = []


def bat() -> bool:
    return os.environ.get('P2W_NHAT_KY', '1') != '0'


def bat_dau(**info):
    """Mở nhật ký cho một lần chuyển. → đối tượng để đưa lại cho ket_thuc(), hoặc None
    (đang tắt, hoặc đã có một lần chuyển khác đang mở)."""
    try:
        if not bat():
            return None
        with _LOCK:
            if _cur[0] is not None:
                return None
            _cur[0] = _Lan(info)
            return _cur[0]
    except Exception:
        return None


def moc(ten: str) -> None:
    """Thời gian từ mốc trước tới lúc này tính cho bước `ten`."""
    try:
        with _LOCK:
            lan = _cur[0]
            if lan is None:
                return
            now = time.time()
            lan.buoc[ten] = round(lan.buoc.get(ten, 0.0) + now - lan.t_moc, 2)
            lan.t_moc = now
    except Exception:
        pass


def cho(ten: str, s: float) -> None:
    """Một luồng đã đứng chờ `s` giây trong lúc luồng khác vẫn làm việc. KHÔNG dời mốc của
    moc() — thời gian này vẫn nằm trong bước đang chạy (doc_trang)."""
    try:
        with _LOCK:
            lan = _cur[0]
            if lan is not None:
                lan.cho[ten] = round(lan.cho.get(ten, 0.0) + float(s), 2)
    except Exception:
        pass


def dem(ten: str, n: int = 1) -> None:
    try:
        with _LOCK:
            lan = _cur[0]
            if lan is not None:
                lan.dem[ten] = lan.dem.get(ten, 0) + n
    except Exception:
        pass


def trang(so: int, s: float, nguon: str, **them) -> None:
    """Ghi một trang đã đọc xong. `so` = số trang (từ 1)."""
    try:
        with _LOCK:
            lan = _cur[0]
            if lan is None:
                return
            rec = {'trang': so, 's': round(s, 1), 'nguon': nguon}
            rec.update({k: v for k, v in them.items() if v not in (None, '', [], False)})
            lan.trang.append(rec)
    except Exception:
        pass


def ket_thuc(lan, **them) -> None:
    """Đóng và ghi một dòng. Gọi trong `finally` — kể cả khi lần chuyển lỗi."""
    if lan is None:
        return
    try:
        with _LOCK:
            if _cur[0] is lan:
                _cur[0] = None
            rec = {'luc': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(lan.t0))}
            rec.update(lan.info)
            rec.update({k: v for k, v in them.items() if v not in (None, '')})
            rec['tong_s'] = round(time.time() - lan.t0, 1)
            rec['buoc'] = lan.buoc
            if lan.cho:
                rec['cho'] = lan.cho
            if lan.dem:
                rec['dem'] = lan.dem
            rec['trang_doc'] = sorted(lan.trang, key=lambda r: r.get('trang', 0))
            line = json.dumps(rec, ensure_ascii=False)
            LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            try:
                if LOG_PATH.exists() and LOG_PATH.stat().st_size > MAX_BYTES:
                    os.replace(LOG_PATH, LOG_PATH.with_suffix('.cu.jsonl'))
            except Exception:
                pass
            with open(LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(line + '\n')
    except Exception:
        pass


def doc_nhat_ky(n: int = 20) -> list:
    """n lần chuyển gần nhất (cũ → mới)."""
    try:
        lines = LOG_PATH.read_text(encoding='utf-8').splitlines()
    except Exception:
        return []
    out = []
    for ln in lines[-n:]:
        try:
            out.append(json.loads(ln))
        except Exception:
            continue
    return out
