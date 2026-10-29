"""
test_don_rac.py — bộ tìm/xoá file rác (core/don_rac.py, 16/10/2026).
Dựng thư mục giả trong thư mục tạm, chỉnh mtime bằng os.utime — không đụng dữ liệu thật.

    python test_don_rac.py
"""
import json
import os
import sqlite3
import stat
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
from core import don_rac as R

npass = nfail = 0
NOW = time.time()
DAY = 86400


def check(cond, msg):
    global npass, nfail
    if cond:
        npass += 1
        print('  PASS  ' + msg)
    else:
        nfail += 1
        print('  FAIL  ' + msg)


def mk(p: Path, days_old: float, data=b'x' * 100):
    """Tạo file (cha tự tạo) với mtime lùi `days_old` ngày."""
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    t = NOW - days_old * DAY
    os.utime(p, (t, t))
    return p


def age(p: Path, days_old: float):
    """Lùi mtime của p và MỌI thứ bên trong (thư mục con tạo sau mang giờ hiện tại)."""
    t = NOW - days_old * DAY
    for goc, dirs, files in os.walk(p, topdown=False):
        for x in dirs + files:
            os.utime(os.path.join(goc, x), (t, t))
    os.utime(p, (t, t))


def names(items):
    return sorted(Path(p).name for p, _ in items)


ROOT = Path(tempfile.mkdtemp(prefix='test_don_rac_')) / 'a' / 'b' / 'c'   # đủ sâu cho bi_bao_ve
ROOT.mkdir(parents=True)

print('1) Ảnh tạm: chỉ xoá ảnh cũ mà không tài liệu nào dùng')
img = ROOT / 'images'
mk(img / 'ref_cu.png', 30)
mk(img / 'rac_cu.png', 30)
mk(img / 'moi.png', 1)
db = ROOT / 'documents.sqlite'
conn = sqlite3.connect(db)
conn.execute('CREATE TABLE documents (id INTEGER PRIMARY KEY, content_json TEXT)')
conn.execute('INSERT INTO documents (content_json) VALUES (?)',
             (json.dumps({'sections': [{'questions': [{'images': [{'filename': 'ref_cu.png'}]}]}]}),))
conn.commit()
conn.close()
got = R.anh_khong_dung(img, db, now=NOW)
check(names(got) == ['rac_cu.png'], f'chỉ rac_cu.png bị chọn (được: {names(got)})')
check(got and got[0][1] == 100, 'đo đúng dung lượng')
check(R.anh_khong_dung(img, ROOT / 'khong_co.db', now=NOW) == [], 'DB không mở được → không xoá ảnh nào')
bad = ROOT / 'hong.sqlite'
sqlite3.connect(bad).close()
check(R.anh_khong_dung(img, bad, now=NOW) == [], 'DB không có bảng documents → không xoá ảnh nào')
check(R.anh_khong_dung(ROOT / 'khong_co_thu_muc', db, now=NOW) == [], 'thư mục ảnh không có → rỗng')

print('2) marker_out: thư mục làm việc cũ, giữ _page_cache + log + mục mới')
mo = ROOT / 'marker_out'
mk(mo / 'job_cu' / 'x.md', 10); age(mo / 'job_cu', 10)
mk(mo / 'job_moi_ben_trong' / 'y.md', 1)
os.utime(mo / 'job_moi_ben_trong', (NOW - 10 * DAY, NOW - 10 * DAY))   # chỉ thư mục cũ, file trong mới
mk(mo / '_page_cache' / 'k' / 'p0001.md', 30); age(mo / '_page_cache', 30)
mk(mo / 'odl_server.log', 30)
mk(mo / '0_giai_ma.pdf', 9)
got = R.marker_out_cu(mo, now=NOW)
check(names(got) == ['0_giai_ma.pdf', 'job_cu'], f'chọn job_cu + PDF gỡ mã hoá cũ (được: {names(got)})')
check(all(p.name != 'job_moi_ben_trong' for p, _ in got),
      'thư mục cũ nhưng có file mới bên trong → giữ (tuổi = file mới nhất)')

print('3) Thư mục phiên Claude cũ trong Temp\\claude')
ct = ROOT / 'claude'
mk(ct / 'du-an' / 'phien-cu' / 'scratchpad' / 'a.js', 20); age(ct / 'du-an' / 'phien-cu', 20)
mk(ct / 'du-an' / 'phien-moi' / 'scratchpad' / 'b.js', 2)
mk(ct / 'du-an' / 'phien-giu' / 'c.js', 20); age(ct / 'du-an' / 'phien-giu', 20)
mk(ct / 'cache-break-state-1.json', 20)
mk(ct / 'cache-break-state-2.json', 1)
got = R.scratchpad_cu(ct, giu=['phien-giu'], now=NOW)
check(names(got) == ['cache-break-state-1.json', 'phien-cu'],
      f'chọn phiên cũ + cache-break cũ, giữ phiên mới / phiên --giu (được: {names(got)})')

print('4) Temp: rác test / trình duyệt headless, mọi mục cũ > 7 ngày')
tp = ROOT / 'Temp'
mk(tp / 'tmpab12cd_e' / 'de_gia.pdf', 3); age(tp / 'tmpab12cd_e', 3)
mk(tp / 'tmpzz99yy88' / 'a.pdf', 0.1)
mk(tp / 'scoped_dir123_456' / 'Default' / 'x', 5); age(tp / 'scoped_dir123_456', 5)
mk(tp / 'abc.tmp', 4)
mk(tp / 'quan_trong' / 'du_lieu.txt', 3); age(tp / 'quan_trong', 3)
mk(tp / 'claude' / 'p' / 's' / 'z', 30); age(tp / 'claude' / 'p' / 's', 30); age(tp / 'claude' / 'p', 30); age(tp / 'claude', 30)
mk(tp / 'Phan_mem_cu' / 'f', 30); age(tp / 'Phan_mem_cu', 30)
got = R.temp_rac_phien(tp, now=NOW)
check(names(got) == ['abc.tmp', 'scoped_dir123_456', 'tmpab12cd_e'],
      f'chọn thư mục test > 2 ngày, hồ sơ trình duyệt, *.tmp; bỏ thư mục lạ (được: {names(got)})')
got = R.temp_cu(tp, now=NOW)
check(names(got) == ['Phan_mem_cu'], f'mục > 7 ngày, bỏ qua claude\\ (được: {names(got)})')

print('5) Vùng bảo vệ + xoá thật')
for p in (Path(r'C:\x\y\data\uploads\originals\de.pdf'), Path(r'C:\x\y\vatly-app\test_data\a.pdf'),
          Path(r'C:\x\y\marker_out\_page_cache\k'), Path(r'C:\x\y\data\documents.db'),
          Path(r'C:\Users\a\.claude\projects\m'), Path('C:\\'), Path(r'C:\Users\a')):
    check(R.bi_bao_ve(p), f'bảo vệ: {p}')
check(not R.bi_bao_ve(Path(r'C:\Users\a\AppData\Local\Temp\tmpab12cd_e')), 'không bảo vệ nhầm thư mục Temp')

ro = mk(ROOT / 'xoa' / 'thu_muc' / 'chi_doc.txt', 30)
os.chmod(ro, stat.S_IREAD)
f1 = mk(ROOT / 'xoa' / 'le.bin', 30, b'y' * 500)
orig = mk(ROOT / 'xoa' / 'originals' / 'de.pdf', 30)
items = [(ROOT / 'xoa' / 'thu_muc', 100), (f1, 500), (orig, 100), (ROOT / 'xoa' / 'khong_ton_tai', 9)]
n, freed, sot = R.xoa(items)
check(not (ROOT / 'xoa' / 'thu_muc').exists(), 'xoá được thư mục có file chỉ-đọc')
check(not f1.exists(), 'xoá file lẻ')
check(orig.exists(), 'xoa() từ chối file trong originals/ dù được truyền vào')
check((n, freed, sot) == (2, 600, 0), f'đếm đúng (được: {n} mục, {freed} byte, sót {sot})')

print(f'\n{npass} PASS, {nfail} FAIL')
import shutil
shutil.rmtree(ROOT.parents[2], ignore_errors=True)
sys.exit(1 if nfail else 0)
