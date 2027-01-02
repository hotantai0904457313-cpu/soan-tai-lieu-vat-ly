"""
chay_kiem_tra.py — chạy MỌI bộ kiểm tra offline (không gọi AI) của bộ quy tắc cố định.
Chạy sau BẤT KỲ thay đổi nào ở core/ (đổi model, sửa prompt, sửa quy tắc): đỏ là dừng.

    python chay_kiem_tra.py                  lần lượt (~10 phút)
    python chay_kiem_tra.py --song-song 4    4 bộ cùng lúc (~3 phút)
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

APP = os.path.dirname(os.path.abspath(__file__))
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

# (file, nội dung bảo vệ)
TESTS = [
    ('test_cong_chat_luong.py', 'CỔNG CHẤT LƯỢNG PDF→Word: lời dặn/JSON không lọt, công thức bẹp, số liệu khớp PDF, Pandoc giữ nguyên $…$'),
    ('test_figure_rules.py', 'cắt + gắn hình (cùng hàng, G5), Đúng-Sai, thương hiệu, trang bìa/trắng'),
    ('test_latex_mu.py', 'công thức xuất Word: số mũ, bình phương, chỉ số, đơn vị'),
    ('test_cong_thuc_gdpt.py', 'công thức GDPT 2018 dễ hỏng: biến ≠ đơn vị, độ, hạt nhân, Unicode, đơn vị dính chữ / sau π, lệnh lạ, chữ Việt'),
    ('test_vision_json.py', 'đọc JSON của AI (hỏng/LaTeX/\\u), lọc trùng, đổi model khi chết'),
    ('test_shared_stem.py', 'câu ghép: dữ liệu + hình chung, prompt giải, xuất Word/PDF'),
    ('test_solve_fast.py', 'giải song song, tự chuyển khóa Gemini khi 9Router hết lượt'),
    ('test_gemini_keys.py', 'nhiều khóa Gemini luân phiên, hết lượt thì đổi khóa, hết cả thì sang Claude — mọi luồng'),
    ('test_scan_detect.py', 'nhận diện trang scan (chống watermark)'),
    ('test_scan_pages_safety.py', 'PDF scan → Word không mất trang'),
    ('test_scan_figures.py', 'hình trang scan, toạ độ Gemini lẫn %/‰'),
    ('test_scan_large.py', 'sách scan lớn: cảnh báo, bộ nhớ đệm trang'),
    ('test_digital_regression.py', 'PDF chữ → Word không hồi quy'),
    ('test_don_rac.py', 'dọn file rác: không xoá ảnh tài liệu đang dùng, kho đề test'),
    ('test_dap_so.py', 'đáp số câu trả lời ngắn về số nguyên / thập phân: 20π, 1/3, a.10^n đổi ra số, làm tròn theo đề, không bao giờ cắt lấy phần đầu'),
    ('test_azota_export.py', 'xuất đề đã giải ra form Azota: đáp án *, Lời giải:, Đáp án:, đọc lại được'),
    ('test_muc_do.py', 'mức độ nhận thức: kiểm tra đầu ra AI, từng ý Đ/S, Thầy duyệt, "Câu n (NB)."'),
    ('test_p2w_cau_so.py', 'PDF→Word: "8." → Câu 8, tiêu đề A./B. ≠ phương án, nhãn trục OCR, phông lỗi, mốc hình số trần'),
    ('test_thu_tu_cau.py', 'Giữ thứ tự câu file gốc (2 câu cùng số, bù câu theo vị trí), bảng Đ/S → ý a)–d) thuần'),
    ('test_khung_chu.py', 'Khung chữ ≠ bảng: Ví dụ / Câu đóng khung giữ chữ, viền khung không phải hình'),
    ('test_question_kind.py','Ví dụ ≠ Câu hỏi, gộp trang không mất ví dụ, bù câu AI làm rơi, câu dẫn không đổi thứ tự'),
    ('test_toc_do_p2w.py', 'tăng tốc PDF→Word không đổi kết quả: dò bảng / vị trí ảnh 1 lần, ảnh trang trí lưu đĩa, nhật ký thời gian'),
    ('test_tai_lieu.py', 'tài liệu bài tập: dàn trang mẫu trung tâm, dòng chấm, mức độ, tách Bản HS / Bản GV (kể cả sau VPT); từ Word có sẵn giữ nguyên MathType'),
    ('test_file_xuat.py', 'mỗi lần xuất PDF / Word / Azota / bảng đáp án ra đúng một file, không đè file có sẵn'),
    ('test_tai_lieu_app.py', 'tài liệu bài tập trong app: số dòng từng câu, giữ số câu gốc, xem trước, xuất bộ ba, tách bản'),
    ('test_doc_san.py', 'PDF do bộ tài liệu bài tập tạo ra nhập vào app: đề lấy từ bản đọc sẵn, 0 lượt AI, hình đúng câu, chọn trang; MathType / Equation → LaTeX'),
    ('test_hinh_giai.py', 'hình vectơ của lời giải: AI chỉ khai dữ kiện, máy tính và vẽ; khai sai thì không vẽ; hình không lọt sang Bản HS'),
    ('test_dinh_huong.py', 'giải bài theo đúng bài học của sách Kết nối tri thức: nhận bài từng câu, công thức và phần chưa học gửi kèm, chỉ vẽ loại hình hợp với bài, hai lực song song không vẽ cùng giá (AI giả)'),
    ('test_tong_hop_de.py', 'skill tổng hợp đề ôn: không rơi câu, lọc trùng không gộp nhầm, ma trận báo ô thiếu, mức chỉ in khi duyệt, đáp số tính lại'),
    ('test_rut_khuon.py', 'tạo câu tương tự (GĐ 1): AI viết khuôn (AI giả) sai thì hỏi lại đúng một lần, giải lại không lộ đáp án, chỉ nhận câu khớp, câu lạ thì giữ câu gốc'),
    ('test_de_tuong_tu.py', 'tạo đề tương tự (GĐ 2): câu Đúng–Sai, câu ghép một bộ số, số là sự thật thì khoá, cả đề hiện dần và Dừng được, Đề 2 không mang hình cũ, ra Word và Azota sạch'),
    ('test_hinh_tuong_tu.py', 'tạo câu tương tự có đồ thị, hình bố trí, bảng số liệu (GĐ 3): vẽ rồi đọc ngược ảnh, hình khớp đáp án, soi hình, người giải lại chỉ thấy hình mới, đề mới không mang hình cũ'),
    ('test_bien_the.py', 'câu lí thuyết tương tự (kho mệnh đề, người xét độc lập, ghép câu) và đổi bối cảnh câu có số: không lọt câu sai, không mất câu trả lời đã trả tiền'),
    ('test_skill_tuong_tu.py', 'skill de-tuong-tu chạy trọn đường từ bản đóng gói: phiếu hỏi, câu trả lời, Đề 2, Đề 3, nhiều mã đề'),
    ('test_ma_de.py', 'nhiều mã đề: đảo câu, đảo phương án không lệch đáp án và lời giải, câu ghép đi liền, đáp án rải đều, mỗi mã một bộ số đã giải lại khớp, bảng đáp án Excel'),
    ('test_tuong_tu.py', 'tạo câu tương tự, đổi số (GĐ 0): 10 khuôn dựng lại đúng câu gốc, 200 bộ số mỗi khuôn giải lại khớp, số trong khoảng thực tế, đề mới không đi với hình cũ'),
    ('test_clip_bai.py', 'clip giải bài: mã theo bài trong sách, câu trùng dùng lại clip cũ, viết kịch bản (AI giả), sửa lời, duyệt đúng bản đang xem, dựng cả lô (giọng, bộ dựng giả, không tắt máy thật); công cụ VideoStudio không có trên máy thì bỏ qua phần đó'),
    ('test_clip_yt.py', 'clip giải bài, bước 4: đăng YouTube không công khai, đăng tiếp phần dở, kiểm, chỉ dọn tệp khi đủ điều kiện (máy chủ YouTube giả, kho tạm); không có VideoStudio thì bỏ qua'),
    ('test_phieu_web.py', 'phiếu đưa lên trang học sinh /de/<mã>: số câu theo bản in, đáp án không đoán, câu ghép, hình, đúng dạng Firestore'),
    ('test_chon_trang.py', 'nhập đề: chọn trang PDF và Word, gõ sai thì báo chứ không đọc cả tệp, hộp nhập đề và máy chủ xét như nhau'),
    ('test_giai_san.py', 'nhập đề: giữ lời giải, đáp án có sẵn trong tệp, không lẫn vào đề, không nuốt đề của câu sau; đề không có lời giải y như cũ'),
    ('test_web_lop.py', 'bước 5 mã QR: mỗi bản in một mã, số trang giấy, ảnh QR đúng cỡ, phiên đăng nhập, đưa phiếu và link clip lên web lớp (web giả trong bộ nhớ)'),
]
# Test dùng tempfile.mkdtemp mà không dọn → trước 16/10/2026 để lại hàng chục thư mục tmp*
# trong %TEMP%. Xoá thư mục tạm MỚI xuất hiện trong lúc chạy từng bộ. KHÔNG đổi biến TMP của
# test: máy chủ ODL (cổng 5002) do test bật còn sống sau đó và Flask dùng lại, nó phải giữ
# TMP thật. Bỏ qua tiền tố vatly_ (thư mục tạm của Flask khi xuất file, có thể đang chạy song song).
TEMP = tempfile.gettempdir()
_TMP_RE = re.compile(r'^(tmp[a-z0-9_]{8}|stem_\w+|vj_\w+|ktm_\w+|test_don_rac_\w+|test_muc_do_\w+|test_file_xuat_\w+|test_gemini_keys_\w+|test_tuong_tu_\w+|test_rut_khuon_\w+|test_hinh_tt_\w+|test_ma_de_\w+|test_bien_the_\w+|test_skill_tt_\w+|test_clip_bai_\w+|test_clip_yt_\w+|kiem_web_lop_\w+)$')


def _tmp_dirs():
    try:
        return {n for n in os.listdir(TEMP) if _TMP_RE.match(n)}
    except OSError:
        return set()


def main():
    py = sys.executable
    # P2W_NHAT_KY=0: test không ghi vào nhật ký thời gian thật (data/p2w_thoi_gian.jsonl)
    env = dict(os.environ, PYTHONIOENCODING='utf-8', P2W_NHAT_KY='0')
    t0, truoc = time.time(), _tmp_dirs()

    def mot(bo):
        fn, what = bo
        path, t = os.path.join(APP, fn), time.time()
        if not os.path.exists(path):
            print(f'  ??   {fn}: không có file', flush=True)
            return False
        r = subprocess.run([py, '-W', 'ignore', path], cwd=APP, env=env,
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        out = r.stdout + r.stderr
        ok = r.returncode == 0 and not re.search(r'^\s+FAIL\b', out, re.M)
        chi_tiet = [] if ok else [l.strip() for l in out.splitlines() if re.search(r'PASS,|TIÊU CHÍ|FAIL|Error', l)][-8:]
        print('\n        '.join([f'  {"ĐẠT " if ok else "LỖI "} {fn:28s} {time.time() - t:5.0f}s  {what}'] + chi_tiet), flush=True)
        return ok
    n = int(sys.argv[2]) if sys.argv[1:2] == ['--song-song'] else 1
    with ThreadPoolExecutor(max(1, min(n, 6))) as ex:
        fails = sum(not ok for ok in ex.map(mot, TESTS))
    for x in _tmp_dirs() - truoc:                           # dọn SAU CÙNG: chạy song song thì thư mục đang dùng là của bộ khác
        shutil.rmtree(os.path.join(TEMP, x), ignore_errors=True)
    print(f'\n{len(TESTS) - fails}/{len(TESTS)} bộ kiểm tra đạt ({time.time() - t0:.0f}s)')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
