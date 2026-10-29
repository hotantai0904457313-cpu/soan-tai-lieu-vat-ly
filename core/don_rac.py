"""
core/don_rac.py — tìm file rác của app và rác các phiên làm việc (16/10/2026).

Hàm THUẦN: mỗi hàm tìm trả list[(Path, byte)], CHƯA xoá gì. Xoá bằng `xoa()`.
Hai nơi dùng chung:
  - app.py `_cleanup_old_files()` mỗi lần bật app: anh_khong_dung() + marker_out_cu()
  - don_rac.py (dọn tay, `--xem` / `--xoa`): mọi mục

Tuổi của một THƯ MỤC = file mới nhất bên trong (ghi đè file cũ không đổi mtime thư mục).
`xoa()` từ chối mọi đường dẫn thuộc vùng bảo vệ (_BAO_VE): kho đề test `originals/`,
`test_data/`, bộ nhớ đệm trang `_page_cache/` (có cleanup_page_cache riêng),
`documents.db`, thư mục `.claude` (memory, kế hoạch).
"""
import fnmatch
import os
import re
import shutil
import sqlite3
import stat
import time
from pathlib import Path

DAY = 86400
_BAO_VE = {'originals', 'test_data', '_page_cache', 'documents.db', '.claude'}

# Thư mục tạm của tempfile.mkdtemp() (mặc định 'tmp' + 8 ký tự) và tiền tố do code dự án đặt
_TMP_DIR_RE = re.compile(r'^(tmp[a-z0-9_]{8}|stem_\w+|vj_\w+|ktm_\w+|vatly_(math|word)_\w+)$')
# Rác phiên test / trình duyệt headless trong %TEMP%
_TEMP_PATTERNS = ('scoped_dir*', 'playwright_chromiumdev_profile-*', 'puppeteer_dev_chrome_profile-*',
                  'claude_e2e*', '*.tmp', 'node-compile-cache')


def kich_thuoc(p: Path) -> int:
    """Số byte của file, hoặc tổng mọi file trong thư mục (bỏ qua file không đọc được)."""
    try:
        if p.is_file() or p.is_symlink():
            return p.lstat().st_size
        tong = 0
        for goc, _, files in os.walk(p):
            for f in files:
                try:
                    tong += os.lstat(os.path.join(goc, f)).st_size
                except OSError:
                    pass
        return tong
    except OSError:
        return 0


def moi_nhat(p: Path) -> float:
    """mtime mới nhất của file / của mọi thứ trong thư mục."""
    try:
        t = p.lstat().st_mtime
    except OSError:
        return time.time()          # không đọc được → coi như mới, không xoá
    if p.is_dir() and not p.is_symlink():
        for goc, dirs, files in os.walk(p):
            for f in dirs + files:
                try:
                    t = max(t, os.lstat(os.path.join(goc, f)).st_mtime)
                except OSError:
                    pass
    return t


def _cu(p: Path, days: float, now: float) -> bool:
    return now - moi_nhat(p) > days * DAY


def _muc(paths) -> list:
    return [(p, kich_thuoc(p)) for p in paths]


def chu_tai_lieu(db_path) -> str | None:
    """Toàn bộ content_json của tài liệu đã lưu, ghép thành 1 chuỗi.
    None nếu không đọc được DB → bên gọi KHÔNG được xoá ảnh."""
    try:
        uri = Path(db_path).resolve().as_uri() + '?mode=ro'
        conn = sqlite3.connect(uri, uri=True, timeout=10)
        try:
            rows = conn.execute('SELECT content_json FROM documents').fetchall()
        finally:
            conn.close()
        return '\n'.join(r[0] or '' for r in rows)
    except Exception:
        return None


def anh_khong_dung(img_dir, db_path, days: float = 7, now: float | None = None) -> list:
    """Ảnh trong uploads/images cũ hơn `days` ngày mà không tài liệu đã lưu nào dùng.
    Ngưỡng ngày giữ ảnh của đề đang mở dở trên trình duyệt (chưa bấm Lưu)."""
    now = now or time.time()
    img_dir = Path(img_dir)
    if not img_dir.is_dir():
        return []
    text = chu_tai_lieu(db_path)
    if text is None:
        return []
    return _muc(p for p in img_dir.iterdir()
                if p.is_file() and _cu(p, days, now) and p.name not in text)


def marker_out_cu(mo_dir, days: float = 7, now: float | None = None) -> list:
    """Thư mục làm việc + bản PDF đã gỡ mã hoá của PDF→Word, cũ hơn `days` ngày."""
    now = now or time.time()
    mo_dir = Path(mo_dir)
    if not mo_dir.is_dir():
        return []
    return _muc(p for p in mo_dir.iterdir()
                if p.name != '_page_cache' and p.suffix != '.log' and _cu(p, days, now))


def thu_muc_long(data_dir) -> list:
    """data/data/ và data/uploads/data/ — sinh ra khi app từng chạy sai thư mục làm việc."""
    data_dir = Path(data_dir)
    return _muc(p for p in (data_dir / 'data', data_dir / 'uploads' / 'data') if p.is_dir())


def file_ton_tai(paths) -> list:
    return _muc(Path(p) for p in paths if Path(p).exists())


def temp_rac_phien(temp_dir, days: float = 2, now: float | None = None) -> list:
    """Thư mục tạm của test, hồ sơ trình duyệt headless, file *.tmp trong %TEMP%."""
    now = now or time.time()
    temp_dir = Path(temp_dir)
    if not temp_dir.is_dir():
        return []
    out = []
    for p in temp_dir.iterdir():
        trung = (p.is_dir() and _TMP_DIR_RE.match(p.name)) or \
            any(fnmatch.fnmatch(p.name.lower(), pat) for pat in _TEMP_PATTERNS)
        if trung and _cu(p, days, now):
            out.append(p)
    return _muc(out)


def scratchpad_cu(claude_temp, days: float = 7, giu=(), now: float | None = None) -> list:
    """Thư mục phiên cũ trong %TEMP%\\claude\\<dự án>\\<phiên>, trừ phiên trong `giu`
    và phiên có thay đổi trong 1 giờ qua (phiên đang chạy). Kèm cache-break-state-*.json cũ."""
    now = now or time.time()
    claude_temp = Path(claude_temp)
    if not claude_temp.is_dir():
        return []
    giu = set(giu)
    out = []
    for proj in claude_temp.iterdir():
        if proj.is_file():
            if fnmatch.fnmatch(proj.name, 'cache-break-state-*.json') and _cu(proj, days, now):
                out.append(proj)
            continue
        for ses in proj.iterdir():
            if not ses.is_dir() or ses.name in giu:
                continue
            t = moi_nhat(ses)
            if now - t > days * DAY and now - t > 3600:
                out.append(ses)
    return _muc(out)


def temp_cu(temp_dir, days: float = 7, bo_qua=('claude',), now: float | None = None) -> list:
    """Mọi mục cấp 1 trong %TEMP% cũ hơn `days` ngày (trừ `bo_qua`)."""
    now = now or time.time()
    temp_dir = Path(temp_dir)
    if not temp_dir.is_dir():
        return []
    bo_qua = {b.lower() for b in bo_qua}
    return _muc(p for p in temp_dir.iterdir()
                if p.name.lower() not in bo_qua and _cu(p, days, now))


def bi_bao_ve(p: Path) -> bool:
    """Đường dẫn thuộc vùng bảo vệ, hoặc quá nông (ổ đĩa / thư mục người dùng)."""
    p = Path(p)
    return bool(_BAO_VE & {x.lower() for x in p.parts}) or len(p.parts) < 4


def _onexc(func, path, exc):
    # File chỉ-đọc (node_modules, .git) → bỏ cờ rồi xoá lại; file đang mở → bỏ qua
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception:
        pass


def xoa(muc) -> tuple:
    """Xoá các (Path, byte). Trả (số mục xoá hết, byte lấy lại, số mục còn sót).
    File đang bị chương trình khác mở thì bỏ qua, không dừng."""
    n_ok = n_sot = 0
    freed = 0
    for p, size in muc:
        p = Path(p)
        if bi_bao_ve(p) or not (p.exists() or p.is_symlink()):
            continue
        try:
            if p.is_dir() and not p.is_symlink():
                shutil.rmtree(p, onexc=_onexc)
            else:
                try:
                    p.unlink()
                except PermissionError:
                    os.chmod(p, stat.S_IWRITE)
                    p.unlink()
        except Exception:
            pass
        if p.exists():
            con = kich_thuoc(p)
            freed += max(0, size - con)
            n_sot += 1
        else:
            freed += size
            n_ok += 1
    return n_ok, freed, n_sot
