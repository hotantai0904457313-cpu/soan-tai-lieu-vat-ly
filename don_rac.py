"""
don_rac.py — dọn file rác của app + rác các phiên làm việc (16/10/2026).

    python don_rac.py                 # chỉ XEM: liệt kê từng mục + dung lượng, không xoá
    python don_rac.py --chi-tiet      # xem kèm từng đường dẫn
    python don_rac.py --xoa           # xoá thật
    python don_rac.py --xoa --giu <mã phiên Claude>   # giữ thêm 1 thư mục phiên

Nên TẮT Flask trước khi --xoa. KHÔNG BAO GIỜ đụng: data/uploads/originals/ (kho đề test),
test_data/, data/documents.db, data/marker_out/_page_cache/, memory + kế hoạch của Claude.
Quy tắc tìm rác ở core/don_rac.py (app.py dùng chung khi khởi động).
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
sys.path.insert(0, str(APP))
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

import config                      # noqa: E402
from core import don_rac as R      # noqa: E402

ROOT = APP.parent
LOCAL = Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local'))
ROAMING = Path(os.environ.get('APPDATA', Path.home() / 'AppData' / 'Roaming'))
TEMP = LOCAL / 'Temp'              # không lấy %TEMP%: chay_kiem_tra.py đổi biến này cho test


def cac_muc(giu):
    data = Path(config.DATA_DIR)
    return [
        ('A1', 'Ảnh tạm Nhập đề / PDF→Word không tài liệu nào dùng (> 7 ngày)',
         R.anh_khong_dung(Path(config.UPLOAD_DIR) / 'images', config.DB_PATH)),
        ('A2', 'Thư mục làm việc PDF→Word cũ (marker_out, > 7 ngày)',
         R.marker_out_cu(data / 'marker_out')),
        ('A3', 'Thư mục lồng data/data, data/uploads/data', R.thu_muc_long(data)),
        ('A4', 'Log + file lẻ cũ ở dự án', R.file_ton_tai([
            APP / 'app_err.txt', APP / 'app_log.txt', data / 'test_img.jpg',
            data / 'bat-output.txt', data / 'run.log', data / 'start-debug.log',
            data / 'launcher.log', ROOT / 'server.log', ROOT / 'server_err.log'])),
        ('A5', 'Bộ cài Python manager + mã nguồn 9Router cũ', R.file_ton_tai([
            ROOT / 'python-manager-26.2.msix', ROOT / '9router-master.zip', ROOT / '9router-master'])),
        ('A6', 'Temp: thư mục test, hồ sơ trình duyệt headless, *.tmp (> 2 ngày)',
         R.temp_rac_phien(TEMP)),
        ('A7', 'Temp\\claude: thư mục phiên Claude cũ (> 7 ngày)',
         R.scratchpad_cu(TEMP / 'claude', giu=giu)),
        ('C2', 'Temp\\Diagnostics: log chẩn đoán Office', R.file_ton_tai([TEMP / 'Diagnostics'])),
        ('C3', 'Temp: mục khác cũ hơn 7 ngày', R.temp_cu(TEMP, bo_qua=('claude', 'Diagnostics'))),
        ('C5', 'Bản sao lưu 9Router trước khi nâng 0.5.99',
         R.file_ton_tai([ROAMING / '9router-saoluu-truoc-0.5.99'])),
    ]


def _npm():
    return shutil.which('npm.cmd') or shutil.which('npm')


def cache_goi():
    """(nhãn, thư mục cache, lệnh dọn) — C4."""
    out = [('pip', LOCAL / 'pip' / 'cache', [sys.executable, '-m', 'pip', 'cache', 'purge'])]
    npm = _npm()
    if npm:
        try:
            r = subprocess.run([npm, 'config', 'get', 'cache'], capture_output=True, text=True, timeout=30)
            thu_muc = Path(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else LOCAL / 'npm-cache'
        except Exception:
            thu_muc = LOCAL / 'npm-cache'
        out.append(('npm', thu_muc, [npm, 'cache', 'clean', '--force']))
    return out


def mb(b):
    return f'{b / 1048576:9.1f} MB'


def main():
    ap = argparse.ArgumentParser(description='Dọn file rác của app Soạn tài liệu Vật lý.')
    ap.add_argument('--xoa', action='store_true', help='xoá thật (mặc định chỉ xem)')
    ap.add_argument('--chi-tiet', action='store_true', help='in từng đường dẫn')
    ap.add_argument('--giu', action='append', default=[], help='mã phiên Claude cần giữ')
    a = ap.parse_args()

    muc = cac_muc(a.giu)
    da_thay = set()
    tong = 0
    print('XOÁ' if a.xoa else 'XEM (chưa xoá gì — thêm --xoa để xoá)')
    for ma, ten, items in muc:
        items = [(p, s) for p, s in items if p not in da_thay and not R.bi_bao_ve(p)]
        da_thay.update(p for p, _ in items)
        size = sum(s for _, s in items)
        tong += size
        if a.xoa and items:
            n, freed, sot = R.xoa(items)
            ghi = f'đã xoá {n}' + (f', còn {sot} mục đang bị khoá' if sot else '')
            print(f'  {ma} {mb(freed)}  {ghi:28s} {ten}')
        else:
            print(f'  {ma} {mb(size)}  {len(items):5d} mục{"":17s} {ten}')
        if a.chi_tiet:
            for p, s in sorted(items, key=lambda x: -x[1])[:40]:
                print(f'          {mb(s)}  {p}')
            if len(items) > 40:
                print(f'          … và {len(items) - 40} mục nữa')

    for ten, thu_muc, lenh in cache_goi():
        size = R.kich_thuoc(thu_muc) if thu_muc.exists() else 0
        tong += size
        if a.xoa:
            r = subprocess.run(lenh, capture_output=True, text=True, encoding='utf-8', errors='replace')
            con = R.kich_thuoc(thu_muc) if thu_muc.exists() else 0
            print(f'  C4 {mb(size - con)}  {"đã dọn" if r.returncode == 0 else "LỖI " + (r.stderr or r.stdout)[-80:]:28s} '
                  f'Cache tải gói {ten}')
        else:
            print(f'  C4 {mb(size)}  {"":27s} Cache tải gói {ten} ({thu_muc})')

    print(f'\nTổng {"đã chọn" if not a.xoa else "trước khi xoá"}: {tong / 1073741824:.2f} GB')


if __name__ == '__main__':
    main()
