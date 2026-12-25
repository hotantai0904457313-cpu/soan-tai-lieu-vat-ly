# GĐ 5 — Skill `tong-hop-de-on`: tổng hợp bộ đề ôn từ nhiều PDF

> Làm ngày 25/12/2026, theo mục 10.2 của `KE-HOACH-BO-SKILL-TAI-LIEU.md`. **✅ THẦY DUYỆT 25/12/2026** (theo báo cáo; các mục ở phần 4 vẫn CHƯA kiểm).

## 1. Đã làm

| Sản phẩm | Ở đâu |
|---|---|
| Skill | `skill/tong-hop-de-on/SKILL.md`, `references/dinh-dang.md` (định dạng các file JSON) |
| 6 script, không gọi AI | `skill/tong-hop-de-on/scripts/`: `th_doc` (mở PDF), `th_kho` (kiểm kho câu), `th_loc` (lọc trùng), `th_chon` (mức độ, ma trận), `th_xuat` (kiểm lời giải, dựng Word), `th_chung` |
| Bộ test | `test_tong_hop_de.py` (≈ 17 giây) |
| Bộ đề thử | `docs/mau-tai-lieu/mau-de-on/`: Bản gốc, Bản HS, Bản GV, Bảng nguồn; dữ liệu trung gian trong `viec/` |

Claude đọc ảnh trang và hiểu câu hỏi. Script đếm câu, so trùng, chọn câu, tính lại đáp số. Dựng Word vẫn do `tl_dung.py` của skill `tai-lieu-bai-tap-cong-cu`, không viết lại.

**Hai chỗ DỪNG:** (1) bảng mức độ + cặp nghi trùng; (2) ma trận + danh sách câu + ô thiếu. Mức chỉ in khi Thầy đã duyệt đúng nội dung câu đó: sửa đề hay đổi mức sau khi duyệt thì riêng câu ấy phải duyệt lại.

## 2. Bộ đề thử: 4 PDF dao động điều hoà lớp 11

| Mã | File trong `data/uploads/originals/` | Câu | Vào đề |
|---|---|---|---|
| N1 | `3ca5818e….pdf` — đề ôn mã 005 | 22 | 7 |
| N2 | `a3e51af0….pdf` — đề có đáp án gạch chân | 22 | 7 |
| N3 | `da6065c9….pdf` — IPtest đề 03 | 28 | 7 |
| N4 | `b083929a….pdf` — IPTEST 04 | 28 | 7 |

- Đọc đủ 100/100 câu so với lớp chữ. Bỏ 3 câu trùng hẳn, còn 97.
- 28 câu: 18 trắc nghiệm + 4 đúng–sai + 6 trả lời ngắn.

| Mức (tính theo ý) | Cần | Chọn được | |
|---|---|---|---|
| NB | 16 | 16 | đạt |
| TH | 12 | 13 | đạt |
| VD | 8 | 8 | đạt |
| VDC | 4 | 3 | **thiếu 1** (cả kho chỉ có 3 ý VDC dùng được) |

- 28 lời giải: 17 câu tính lại bằng Python, 11 câu lí thuyết. Các câu có đáp án nguồn đều khớp.
- **Mức độ trong bộ thử là ĐỀ XUẤT, Thầy chưa duyệt.** File được in kèm mức (`--muc-do ca_ai`) chỉ để Thầy xem, không phát cho học sinh.
- 5 câu nguồn có lỗi, không đưa vào đề: N1-I-03 (hai đáp án), N1-I-11 (thiếu đơn vị), N2-II-04 (đáp án gạch chân không khớp hình), N2-III-03 (mất hình), N2-III-06 (tỉ số truyền ghi hai giá trị).

## 3. Đã kiểm

- `test_tong_hop_de.py`: 133 PASS, 0 FAIL. Gồm lọc trùng, rơi câu, ma trận, duyệt mức, kiểm lời giải, dựng Word từ đầu tới cuối, và chính bộ đề thử.
- Bộ soát của `tl_dung.py` và `soat_word.py`: sạch.
- Mở bằng Word thật, xem ảnh từng trang: Bản HS 5 trang, Bản GV 6, Bản gốc 7, Bảng nguồn 5.
- Mô phỏng máy không có app (thư mục người dùng giả + zip công cụ ngày 25/12): mở PDF và dựng đủ 4 file, sạch. Nơi đó hình phải cắt tay bằng `--cat`.
- Đóng gói thử ra thư mục tạm: zip 45 KB, mô tả 587 ký tự.
- Không thêm file nào vào `data/uploads/originals/`, không gọi AI của app, không dùng khóa Gemini.

## 4. CHƯA kiểm

- VPT / AIOMT thật trên Bản gốc của bộ này, và in giấy.
- Chạy skill thật trên claude.ai, hoặc trong một phiên mới chỉ đọc SKILL.md.
- PDF scan (máy không đếm được câu), bộ nguồn nhiều hơn 4 file hay trên 100 câu.
- Câu soạn mới và câu ghép trên đề thật: mới có trong test, vì 4 PDF này không có câu ghép.
- Lọc trùng ở chủ đề khác. Ngưỡng so hình đặt theo đúng 4 PDF này.

## 5. Thầy đã chốt (25/12/2026)

Thầy duyệt GĐ 5 theo báo cáo và giữ các lựa chọn đề nghị:

1. **Ô ma trận thiếu câu:** để thiếu và báo, không tự soạn bù. Bộ thử thiếu 1 ý VDC thì để nguyên.
2. **Cấu trúc mặc định khi Thầy không nói số câu:** 18 trắc nghiệm, 4 đúng–sai, 6 trả lời ngắn.
3. **Cặp nghi trùng:** giữ cả hai trong kho, không cùng vào một đề.
4. **Hai thư mục đề mẫu để ngoài kho GitHub** vì kho đang công khai: `docs/mau-tai-lieu/mau-de-on/` (N3, N4 của IPclass có dòng "Liên hệ với tác giả trước khi sao chép") và `docs/mau-tai-lieu/mau-word-mathtype/`. Đã ghi vào `.gitignore`; bản trên máy vẫn còn.

**Chưa duyệt:** mức độ từng câu của bộ thử (`viec/muc-do.md`) vẫn là đề xuất. Muốn phát bộ đề này thì Thầy phải duyệt mức trước, rồi dựng lại.

## 6. Đã ghép vào phần chung (25/12/2026)

- `dong_goi_skill.py`: đóng gói thêm `tong-hop-de-on` (zip 45 KB ở `skill/_xuat/`); phần G của `test_tai_lieu.py` tự kiểm luôn skill này.
- `chay_kiem_tra.py`: thêm `test_tong_hop_de.py`. Chạy đủ 25 bộ: đạt hết (258 s, chạy song song).
- `tl_dung.py`: đọc cỡ hình bằng Pillow. Trước đó hình nào cũng bị đặt rộng 8 cm (hình 200 × 800 cao 32 cm); nay vừa khung 8 × 5,5 cm như trong app, có ca kiểm.
- `skill/tai-lieu-bai-tap/SKILL.md`: có từ hai PDF đề trở lên thì chỉ sang skill này.
- Kế hoạch và `CLAUDE.md` (bảng 15.4, mục 16).
- **Khi commit GĐ 4 + GĐ 5:** `chay_kiem_tra.py` đang lẫn phần của phiên khác (dòng `test_gemini_keys.py` trong `TESTS`, và `_TMP_RE`), mà các file đó chưa vào git. Chỉ lấy dòng `test_tai_lieu.py` và `test_tong_hop_de.py`.

Kiểm lại độc lập ở phiên giao việc: tính lại tay 28 đáp án của bộ đề thử, khớp cả 28; xem ảnh trang cả bốn file. Nhãn trục cụt dấu ngoặc ở Phần III Câu 1 và Câu 5 là do hình trong PDF nguồn đã cụt sẵn.

## 7. Lỗi có sẵn nhặt được — đã sửa 25/12/2026 (Thầy giao sau khi duyệt)

`core/latex_normalize.prepare_word_math`, liên quan công thức ra Word. Chi tiết và chốt chặn: `../CLAUDE.md` mục 15.11 (L1 phần "25/12", L8).

- `$2A\left(1 - \cos\alpha\right)$`, `$a_{max} = \omega^2 A$`: biên độ không còn thành ampe.
- `$\Delta t = 1,5$ s $= 1,5T$`: chu kì không còn thành tesla, hết thừa `$$` ở cuối dòng.
- Cùng họ, vá luôn: `$v =$ 5 m/s và $t$` (từng hỏng cặp `$`, "và" thành "va"); khối `$$…$$` nằm cùng dòng với công thức thường; ngoặc mở bị kéo vào công thức; `\Rightarrow` rơi ra ngoài công thức.

`th_xuat.py` vẫn cảnh báo khi một biến thành đơn vị; lời giải trong bộ thử viết tránh từ trước nên không phải dựng lại.

**Còn lại, chưa sửa:**

- `$V = 10^{-3}$ m^3 ⇒ $p = 2$ atm`: m³ đứng trước mũi tên chưa thành đơn vị (ra `$m^3 \Rightarrow$`, đủ cặp `$` nhưng m in nghiêng).
- VPT chỉ đổi cặp `$…$`, nên khối `$$…$$` chuyển xong còn dư `$[công thức]$` (file IPclass 12 trang 71–88 có 7 đoạn).
- Nhãn đứng trước công thức gõ Unicode bị kéo vào công thức: `Hình 7: v = v₀ + at` → `Hình $7: v = …$`.
- Gói skill trong `skill/_xuat/` và bản trên claude.ai còn `latex_normalize.py` cũ. Đóng gói lại (`python dong_goi_skill.py --cap-nhat`) sau khi phần sửa dở của `core/` (khóa Gemini) đã xong, vì gói lấy cả các file đó.
