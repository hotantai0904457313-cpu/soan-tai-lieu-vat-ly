"""
chay_kiem_tra.py — chạy MỌI bộ kiểm tra offline (không gọi AI) của bộ quy tắc cố định.
Chạy sau BẤT KỲ thay đổi nào ở core/ (đổi model, sửa prompt, sửa quy tắc): đỏ là dừng.

    python chay_kiem_tra.py
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

APP = os.path.dirname(os.path.abspath(__file__))
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

# (file, nội dung bảo vệ)
TESTS = [
    ('test_figure_rules.py', 'cắt + gắn hình (cùng hàng, G5), Đúng-Sai, thương hiệu, trang bìa/trắng'),
    ('test_latex_mu.py', 'công thức xuất Word: số mũ, bình phương, chỉ số, đơn vị'),
    ('test_vision_json.py', 'đọc JSON của AI (hỏng/LaTeX/\\u), lọc trùng, đổi model khi chết'),
    ('test_shared_stem.py', 'câu ghép: dữ liệu + hình chung, prompt giải, xuất Word/PDF'),
    ('test_solve_fast.py', 'giải song song, tự chuyển khóa Gemini khi 9Router hết lượt'),
    ('test_scan_detect.py', 'nhận diện trang scan (chống watermark)'),
    ('test_scan_pages_safety.py', 'PDF scan → Word không mất trang'),
    ('test_scan_figures.py', 'hình trang scan, toạ độ Gemini lẫn %/‰'),
    ('test_scan_large.py', 'sách scan lớn: cảnh báo, bộ nhớ đệm trang'),
    ('test_digital_regression.py', 'PDF chữ → Word không hồi quy'),
    ('test_don_rac.py', 'dọn file rác: không xoá ảnh tài liệu đang dùng, kho đề test'),
    ('test_azota_export.py', 'xuất đề đã giải ra form Azota: đáp án *, Lời giải:, Đáp án:, đọc lại được'),
]
# Test dùng tempfile.mkdtemp mà không dọn → trước 16/10/2026 để lại hàng chục thư mục tmp*
# trong %TEMP%. Xoá thư mục tạm MỚI xuất hiện trong lúc chạy từng bộ. KHÔNG đổi biến TMP của
# test: máy chủ ODL (cổng 5002) do test bật còn sống sau đó và Flask dùng lại, nó phải giữ
# TMP thật. Bỏ qua tiền tố vatly_ (thư mục tạm của Flask khi xuất file, có thể đang chạy song song).
TEMP = tempfile.gettempdir()
_TMP_RE = re.compile(r'^(tmp[a-z0-9_]{8}|stem_\w+|vj_\w+|ktm_\w+|test_don_rac_\w+)$')


def _tmp_dirs():
    try:
        return {n for n in os.listdir(TEMP) if _TMP_RE.match(n)}
    except OSError:
        return set()


def main():
    py = sys.executable
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    fails = 0
    t0 = time.time()
    for fn, what in TESTS:
        path = os.path.join(APP, fn)
        if not os.path.exists(path):
            print(f'  ??   {fn}: không có file')
            fails += 1
            continue
        t = time.time()
        truoc = _tmp_dirs()
        r = subprocess.run([py, '-W', 'ignore', path], cwd=APP, env=env,
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        for n in _tmp_dirs() - truoc:
            shutil.rmtree(os.path.join(TEMP, n), ignore_errors=True)
        out = r.stdout + r.stderr
        n_fail = len(re.findall(r'^\s+FAIL\b', out, re.M))
        ok = r.returncode == 0 and n_fail == 0
        fails += not ok
        tail = [l for l in out.splitlines() if re.search(r'PASS,|TIÊU CHÍ|FAIL', l)]
        print(f'  {"ĐẠT " if ok else "LỖI "} {fn:28s} {time.time() - t:5.0f}s  {what}')
        if not ok:
            for l in tail[-8:]:
                print('        ' + l.strip())
    print(f'\n{len(TESTS) - fails}/{len(TESTS)} bộ kiểm tra đạt ({time.time() - t0:.0f}s)')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
