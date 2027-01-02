---
name: "tai-lieu-bai-tap-cong-cu"
description: "Kho script Python (dựng Word từ JSON, dựng lại file Word có sẵn giữ nguyên MathType, đổi form cả tài liệu giữ nguyên nội dung, tách Bản HS / Bản GV, đổi số dòng kẻ, soát) của skill tai-lieu-bai-tap; dùng khi tai-lieu-bai-tap cần script, hoặc khi Thầy chỉ muốn tách bản, đổi số dòng kẻ hay soát nhanh một tài liệu bài tập đã có."
---

# Công cụ của skill tài liệu bài tập

Quy trình soạn và định dạng JSON nằm ở skill `tai-lieu-bai-tap`. Ở đây chỉ có công cụ. Mỗi script có hướng dẫn ở đầu file; chạy với `-h` để xem tham số.

| Script | Việc |
|---|---|
| `scripts/tl_dung.py` | `tai-lieu.json` → Bản gốc + Bản HS + Bản GV, tự soát. `--kiem`: chỉ kiểm JSON |
| `scripts/tl_tu_word.py` | File Word có sẵn (MathType / Equation) → Bản gốc + Bản HS + Bản GV + PDF Bản HS, giữ nguyên công thức và hình, tự soát với file nguồn. `--xem`: chỉ đọc, in bảng câu |
| `scripts/tl_doi_form.py` | Chuyên đề Word có sẵn (lý thuyết + ví dụ + bài tập) → PDF + Word theo mẫu, giữ nguyên nội dung, thứ tự và số dòng kẻ từng câu. `--trang 1-28` chọn trang · `--hinh`, `--dong` chỉnh đúng câu (`"III trả lời ngắn Câu 3-6=3"`) · `--danh-so-lai`, `--cach-hinh`, `--phuong-an-doc` khi Thầy bảo. Giao lại thì thay bản cũ nếu Thầy chưa sửa. Tự soát nội dung và soát hình trên trang in. Cần Microsoft Word |
| `scripts/tl_doc_san.py` | Đính nội dung từng câu vào PDF để nhập vào app không phải cho AI đọc lại (`tl_doi_form.py`, `tl_tu_word.py` tự làm; lệnh này cho cặp Word + PDF có sẵn). `--xem "<file>.pdf"` cho biết PDF đã liên kết chưa |
| `scripts/tl_tach_ban.py` | Bản gốc (trước hoặc sau VPT) → Bản HS + Bản GV. `--kiem` soi file · `--ds` liệt kê câu · `--dong 12=8,essay=6` đổi số dòng kẻ |
| `scripts/tl_soat.py` | Soát lại bộ ba đã có. File đã qua VPT, hoặc dựng từ Word có sẵn, thì thêm `--sau-vpt` |
| `scripts/tl_nap.py` | Tìm và nạp bộ máy; các script trên tự gọi |

## Bộ máy lấy ở đâu

- **Máy Thầy có app:** dùng thẳng `vatly-app` (bản đang chạy trong app). Chạy bằng Python 3.14 của app: `~/AppData/Local/Python/pythoncore-3.14-64/python.exe`.
- **Nơi không có app (claude.ai):** dùng thư mục `goi/` cạnh `scripts/`, là bản chép nguyên từng byte của app. Cần `python-docx`, `lxml`, `pillow`; tài liệu có bảng số liệu cần thêm `matplotlib`. Xuất PDF chỉ làm được trên Windows có Microsoft Word và `pywin32`; nơi khác script báo rồi bỏ qua.

Dòng đầu báo cáo ghi rõ đang dùng bản nào. Ép một bản: `--bo-may app` hoặc `--bo-may goi`.

**Không sửa file trong `goi/`.** Quy tắc trình bày sửa ở `vatly-app/tai_lieu/`, rồi chạy `python dong_goi_skill.py` để tạo lại zip.

Mã thoát: 0 = sạch · 1 = có chỗ sai phải xử lý · 2 = gọi sai cách. Script không ghi đè file nguồn và không gọi AI.
