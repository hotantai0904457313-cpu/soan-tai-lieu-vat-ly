# -*- coding: utf-8 -*-
"""
Nhớ kết quả DÒ BẢNG và VỊ TRÍ ẢNH của từng trang PDF — để mỗi trang chỉ phải tính MỘT lần
trong một lần chuyển (24/12/2026).

Vì sao cần:
  • `page.find_tables()` tốn 0,1–0,5 s/trang và bị gọi ở 3–5 chỗ khác nhau cho cùng một
    trang (phân loại trang, vùng bảng, vùng Đúng-Sai, khung chữ, cắt ảnh bảng) — mỗi chỗ
    lại mở tài liệu riêng.
  • `page.get_image_rects(xref)` của PyMuPDF, MỖI lần gọi, giải nén + băm MD5 lại MỌI ảnh
    của trang rồi giải nén thêm ảnh `xref` — trang có N ảnh tốn N × (N + 1) lần giải nén.
    Sách scan 220 trang: 131 s chỉ để tìm "ảnh trang trí lặp" (pdf_word_figures._decor_xrefs).

Cách làm — KHÔNG đổi kết quả:
  • `tables(page)`      = `page.find_tables().tables`, mỗi bảng còn `.bbox` + `.extract()`.
    Nội dung ô được chép NGAY lúc dò: `Table.extract()` của PyMuPDF đọc biến toàn cục của
    lần `find_tables` GẦN NHẤT, gọi muộn (sau khi đã dò trang khác) là ra nội dung sai.
  • `image_rects(page, xref)` = `page.get_image_rects(xref)`: đúng công thức của PyMuPDF
    (so băm MD5 của ảnh `xref` với băm từng ảnh vẽ trên trang), chỉ khác là băm của trang
    và băm của từng ảnh được nhớ lại.
  • Khoá nhớ = (đường dẫn, kích thước, giờ sửa file) + số trang → dùng chung giữa các lần
    `fitz.open` của cùng một file; file bị ghi đè (0.pdf, 0_giai_ma.pdf) → khoá khác.
  • Tài liệu đã bị SỬA ẢNH TRONG BỘ NHỚ (figure_rules.hide_decor_images xoá logo chìm
    trước khi cắt hình) → `mark_mutated` → vị trí ảnh của bản đó hỏi thẳng PyMuPDF như
    cũ (bảng thì vẫn dùng bản nhớ — thay ruột ảnh không đổi kết quả dò bảng).
  • Tài liệu không có tên file (mở từ bộ nhớ) → không nhớ gì.

Kết quả "ảnh trang trí lặp" của tài liệu lớn còn được lưu ra đĩa theo BĂM NỘI DUNG file
(`decor_load` / `decor_save`) — chuyển dải trang kế tiếp của cùng quyển sách (mỗi lần tải
lên là một file 0.pdf mới) không phải quét lại.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
from pathlib import Path

_LOCK = threading.RLock()
_MAX_FILES = 6
_FILES: dict = {}        # khoá file → {'tab': {pno: […]}, 'info': {pno: […]}, 'dg': {xref: băm}, 'sha': str}
_DISABLED = [False]      # không gắn được cờ "đã sửa" lên tài liệu → tắt hẳn cho an toàn

DECOR_DIR = (Path(__file__).resolve().parent.parent / 'data' / 'marker_out'
             / '_page_cache' / '_decor')


# ── Khoá file ────────────────────────────────────────────────────────────────
def file_id(doc, even_mutated: bool = False):
    """Khoá nhận dạng file của tài liệu, hoặc None (không nhớ được: mở từ bộ nhớ, đã bị
    sửa trong bộ nhớ, file không còn)."""
    if _DISABLED[0]:
        return None
    try:
        if not even_mutated and getattr(doc, '_vl_mutated', False):
            return None
        fid = getattr(doc, '_vl_fid', None)
        if fid is not None:
            return fid or None
        name = getattr(doc, 'name', '') or ''
        fid = ()
        if name and os.path.isfile(name):
            st = os.stat(name)
            fid = (os.path.abspath(name), st.st_size, st.st_mtime_ns)
        try:
            doc._vl_fid = fid
        except Exception:
            pass
        return fid or None
    except Exception:
        return None


def mark_mutated(doc) -> None:
    """Gọi TRƯỚC khi xoá / thay ẢNH của tài liệu trong bộ nhớ. (Sửa kiểu khác — xoá
    trang, sửa nét vẽ, sửa chữ — thì KHÔNG được dùng module này cho tài liệu đó.)"""
    try:
        doc._vl_mutated = True
    except Exception:
        _DISABLED[0] = True
        with _LOCK:
            _FILES.clear()


def _entry(fid) -> dict:
    ent = _FILES.get(fid)
    if ent is None:
        while len(_FILES) >= _MAX_FILES:
            _FILES.pop(next(iter(_FILES)))
        ent = _FILES[fid] = {'tab': {}, 'info': {}, 'dg': {}, 'sha': None}
    return ent


def forget_all() -> None:
    with _LOCK:
        _FILES.clear()


# ── Bảng ─────────────────────────────────────────────────────────────────────
class Tab:
    """Bản chụp một bảng của find_tables: `.bbox` và `.extract()` như bảng thật."""
    __slots__ = ('bbox', '_rows', '_err')

    def __init__(self, bbox, rows, err):
        self.bbox, self._rows, self._err = bbox, rows, err

    def extract(self, **_kw):
        if self._err is not None:
            raise self._err
        if isinstance(self._rows, list):
            return [list(r) if isinstance(r, list) else r for r in self._rows]
        return self._rows


def tables(page) -> list:
    """= list(page.find_tables().tables) — dò một lần cho mỗi trang của mỗi file.
    Vẫn dùng bản nhớ cho tài liệu đã bị ẩn logo (mark_mutated): find_tables chỉ xét nét
    vẽ và chữ của trang, việc thay ruột một ảnh không đổi kết quả dò bảng."""
    fid = file_id(page.parent, even_mutated=True)
    if fid is None:
        return list(getattr(page.find_tables(), 'tables', None) or [])
    with _LOCK:
        ent = _entry(fid)
        got = ent['tab'].get(page.number)
        if got is None:
            got = []
            for t in (getattr(page.find_tables(), 'tables', None) or []):
                try:
                    rows, err = t.extract(), None
                except Exception as e:          # noqa: BLE001
                    rows, err = None, e
                got.append((tuple(t.bbox), rows, err))
            ent['tab'][page.number] = got
        return [Tab(b, r, e) for b, r, e in got]


# ── Vị trí ảnh ───────────────────────────────────────────────────────────────
def image_rects(page, xref: int) -> list:
    """= page.get_image_rects(xref) (không có transform)."""
    import fitz
    doc = page.parent
    fid = file_id(doc)
    if fid is None:
        return page.get_image_rects(xref)
    # Trang nào của BẢN MỞ này đã được PyMuPDF quét ảnh rồi. Lần đầu mỗi bản mở chạm
    # tới một trang vẫn phải quét thật 1 lượt dù đã có số nhớ từ bản mở khác: MuPDF
    # vẽ trang hơi khác nhau (vài điểm ảnh ở ảnh mờ / logo chìm) tuỳ ảnh của trang
    # đã được giải nén hay chưa — không quét thì hình CẮT ra sau đó lệch byte so với
    # trước đây (đo 24/12/2026 trên đề có logo chìm phủ 61 % trang).
    seen = getattr(doc, '_vl_seen', None)
    if seen is None:
        seen = set()
        try:
            doc._vl_seen = seen
        except Exception:
            pass
    with _LOCK:
        ent = _entry(fid)
        dg = ent['dg'].get(xref)
        if dg is None:
            pix = fitz.Pixmap(doc, xref)        # như PyMuPDF: băm MD5 của ảnh đã giải nén
            dg = pix.digest
            del pix
            ent['dg'][xref] = dg
        infos = ent['info'].get(page.number)
        if infos is None or page.number not in seen:
            raw = page.get_image_info(hashes=True)
            seen.add(page.number)
            if infos is None:
                infos = [(im['digest'], tuple(im['bbox'])) for im in raw]
                ent['info'][page.number] = infos
    return [fitz.Rect(b) for d, b in infos if d == dg]


def has_big_image(page, frac: float) -> bool:
    """Trang có ảnh nào phủ ≥ `frac` diện tích trang không — rẻ (không băm, không giải
    nén). Chỉ để quyết định có cần gọi image_rects hay không."""
    import fitz
    try:
        area = page.rect.width * page.rect.height
        for im in page.get_image_info():
            r = fitz.Rect(im['bbox'])
            if r.width * r.height >= frac * area:
                return True
    except Exception:
        return True                             # không chắc → để bên gọi xét kĩ
    return False


def any_big_image(page, frac: float) -> bool:
    """= any(r.width * r.height >= frac * diện tích trang
             for im in page.get_images(full=True) for r in page.get_image_rects(im[0]))
    nhưng xét ảnh TO trước và dừng ngay khi thấy — trang scan có 5–6 ảnh, chỉ cần giải
    nén ảnh nền là đủ biết. Ném lỗi như phép tính gốc nếu không ảnh nào đạt mà có ảnh
    không đọc được."""
    if not has_big_image(page, frac):
        return False
    area = page.rect.width * page.rect.height
    ims = sorted(page.get_images(full=True),
                 key=lambda im: -(int(im[2] or 0) * int(im[3] or 0)))
    err = None
    for im in ims:
        try:
            for r in image_rects(page, im[0]):
                if r.width * r.height >= frac * area:
                    return True
        except Exception as e:                  # noqa: BLE001
            err = err or e
    if err is not None:
        raise err
    return False


# ── "Ảnh trang trí lặp" lưu ra đĩa theo nội dung file ────────────────────────
def file_sha(doc):
    fid = file_id(doc, even_mutated=True)
    if fid is None:
        return None
    with _LOCK:
        ent = _entry(fid)
        if ent['sha'] is None:
            h = hashlib.sha1()
            with open(fid[0], 'rb') as f:
                for chunk in iter(lambda: f.read(1 << 20), b''):
                    h.update(chunk)
            ent['sha'] = h.hexdigest()[:24]
        return ent['sha']


def decor_load(doc, version):
    """→ set mã ảnh đã tính lần trước cho đúng nội dung file này, hoặc None."""
    try:
        sha = file_sha(doc)
        if not sha:
            return None
        p = DECOR_DIR / f'{sha}_v{version}.json'
        if not p.exists():
            return None
        data = json.loads(p.read_text(encoding='utf-8'))
        if data.get('pages') != doc.page_count:
            return None
        os.utime(DECOR_DIR)                     # còn dùng → chưa bị dọn
        return {int(x) for x in data.get('xrefs', [])}
    except Exception:
        return None


def decor_save(doc, version, xrefs) -> None:
    try:
        sha = file_sha(doc)
        if not sha:
            return
        DECOR_DIR.mkdir(parents=True, exist_ok=True)
        p = DECOR_DIR / f'{sha}_v{version}.json'
        tmp = p.with_suffix('.tmp')
        tmp.write_text(json.dumps({'pages': doc.page_count, 'xrefs': sorted(xrefs)}),
                       encoding='utf-8')
        os.replace(tmp, p)
    except Exception:
        pass
