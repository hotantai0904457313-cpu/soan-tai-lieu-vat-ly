# Định dạng các file trong thư mục việc

| File | Ai ghi | Nội dung |
|---|---|---|
| `nguon.json` | `th_doc.py` | Danh sách nguồn. Thêm `"ten"` để bảng nguồn in tên dễ đọc thay tên file |
| `N1/trang-*.png`, `chu.txt`, `doi-chieu.json`, `hinh/`, `nhap.json` | `th_doc.py` | Chạy lại sẽ ghi đè, kể cả hình đã tẩy bằng `--tay`, `--xoa` |
| `kho/N1.json`… | Claude | Câu của từng nguồn |
| `kho/SM.json` | Claude | Câu soạn mới, chỉ khi Thầy cho phép |
| `kho.json` | `th_kho.py` | Kho gộp, có mã câu |
| `quyet-dinh.json` | Claude, theo ý Thầy | Quyết định về câu trùng |
| `loc.json`, `loc.md` | `th_loc.py` | Kết quả lọc trùng |
| `ma-tran.json` | Claude, theo ý Thầy | Chủ đề con, cấu trúc đề, tỉ lệ |
| `phan-loai.json` | Claude | Chủ đề con + mức độ từng câu |
| `muc-do.md`, `duyet.json` | `th_chon.py` | Bảng trình Thầy; mức Thầy đã duyệt |
| `ma-tran.md`, `chon.json` | `th_chon.py` | Ma trận, câu được chọn, ô thiếu |
| `giai.json` | Claude | Lời giải + phép tính kiểm |
| `tai-lieu.json`, `hinh/` | `th_xuat.py` | Đầu vào của `tl_dung.py`; không sửa tay |

Mã câu: `N1-I-05` = nguồn N1, phần I, câu 5 của nguồn. Câu soạn mới: `SM-I-01`.

## kho/N1.json

```json
{"nguon": "N1",
 "cau": [
  {"phan": "I", "so": 5, "trang": 2, "loai": "trac_nghiem",
   "de": "Vật dao động với phương trình $x = 4\\cos\\left(\\pi t\\right)$ cm. Biên độ là",
   "phuong_an": ["A. 2 cm.", "B. 4 cm.", "C. 8 cm.", "D. $4\\pi$ cm."],
   "dap_an_nguon": "B"},
  {"phan": "II", "so": 1, "trang": 3, "loai": "dung_sai", "de": "…", "y": ["a) …", "b) …", "c) …", "d) …"]},
  {"phan": "III", "so": 2, "trang": 4, "loai": "tra_loi_ngan", "de": "…", "hinh": ["N1_t4_h1.png"]}],
 "bo_qua": [{"phan": "I", "so": 9, "ly_do": "thuộc chương sóng"}]}
```

| Khoá | Ghi chú |
|---|---|
| `phan`, `so`, `trang` | Đúng như máy đếm trong `doi-chieu.json`: số câu quay lại 1 là sang phần mới |
| `loai` | `trac_nghiem` · `dung_sai` · `tra_loi_ngan` · `tu_luan` |
| `hinh`, `hinh_phuong_an` | Tên file trong `N1/hinh/`; `hinh_phuong_an` là 4 danh sách theo A–D |
| `nhom`, `du_lieu_chung`, `hinh_chung` | Câu ghép: các câu cùng `nhom`; dữ liệu chung ghi ở một câu của nhóm là đủ |
| `dap_an_nguon`, `loi_giai_nguon` | Đáp án in trong PDF: `"B"`, `"ĐSĐS"` (`?` nếu không rõ), `"2,5"` |
| `sua` | `[["chữ gốc", "chữ đã sửa"], …]`, in ở bảng nguồn |
| `loi_nguon` | Đề nguồn sai chỗ nào; câu không tự vào đề |
| `ghi_chu` | Lời nhắn cho Thầy, in ở bảng nguồn |

Công thức LaTeX trong `$…$`. Đơn vị trong công thức viết `\text{cm}`. Biến viết liền sau con số hay bị hiểu là đơn vị khi ra Word: khi đứng riêng (`$1,5T$`, `$6A$`), sau dấu trừ hoặc ± (`$x = -0,5A$`), sau một biểu thức (`$t_2 - t_1 = 1,5T$`). Cách chắc chắn là viết `1,5 \cdot T`. `th_xuat.py` có báo; nhưng chèn dấu cách hay `\,` giữa số và biến thì vẫn thành đơn vị mà máy không báo.

## quyet-dinh.json

```json
{"cap": {"N1-I-06|N4-I-18": "trung", "N2-I-01|N1-I-07": "khac", "N1-III-05|N3-III-03": "cung_dang"},
 "giu": ["N4-I-12"],
 "nghi_them": [["N2-I-02", "N4-I-08", "cùng hỏi định nghĩa chu kì"]]}
```

`cap`, `giu` ghi ý Thầy. `nghi_them` là cặp Claude nêu, lí do bắt buộc nói rõ.

## ma-tran.json

```json
{"ten_de": "Ôn tập chủ đề – Dao động điều hoà", "khoi": 11,
 "chu_de": [{"ma": "pt", "ten": "Phương trình li độ, pha"}, {"ma": "dt", "ten": "Đồ thị dao động"}],
 "cau_truc": {"trac_nghiem": 18, "dung_sai": 4, "tra_loi_ngan": 6, "tu_luan": 0},
 "ti_le": {"NB": 4, "TH": 3, "VD": 2, "VDC": 1},
 "toi_da_moi_dang": 2,
 "o": [{"chu_de": "dt", "loai": "tra_loi_ngan", "muc": "VD", "so": 1}],
 "ghim": [], "cam": [], "cho_soan_moi": false}
```

Chỉ `chu_de` là bắt buộc. `o` là ô Thầy đặt riêng, bỏ khoá nào thì khoá đó là "bất kì". `ghim` / `cam` là câu Thầy bắt buộc có / không dùng; câu có `loi_nguon` chỉ vào đề khi được ghim.

## phan-loai.json

```json
{"N1-I-05": {"chu_de": "pt", "muc": "NB"},
 "N1-II-01": {"chu_de": "pt", "muc": {"a": "NB", "b": "TH", "c": "NB", "d": "TH"}},
 "N2-III-05": {"chu_de": "dt", "muc": "VDC", "quyet_dinh": "tách 2,5 s = T/2 + 1 s, chọn khoảng vật đi chậm nhất",
               "bac_cao": "tự đọc biên độ và tần số góc từ elip a–v", "dang": "quang-duong-ngan-nhat"}}
```

Mỗi câu còn lại sau lọc trùng một mục. `dang` (tuỳ chọn) gom các câu cùng dạng mà máy không thấy. `tranh` (tuỳ chọn): lí do nên tránh, câu đó chỉ được lấy khi không còn câu khác.

## giai.json

```json
{"N2-I-10": {"dap_an": "B", "loi_giai": "… $v_{max} = \\omega A = 10\\pi$ cm/s. Chọn B.", "tinh": "A = 20*1/2; T = 2*1; 2*pi/T*A"},
 "N1-II-01": {"dap_an": "ĐSĐS", "loi_giai": "a) Đúng. b) Sai: … c) Đúng. d) Sai: …", "tinh": {"b": "abs(6*cos(2*pi*0.5 - pi/4) - 3*sqrt(2)) < 0.01"}},
 "N3-I-01": {"dap_an": "A", "loi_giai": "… Chọn A.", "kiem": "ly_thuyet"},
 "N2-I-07": {"dap_an": "C", "loi_giai": "…", "tinh": "…", "lech_nguon": "nguồn gạch chân A, quên đổi cm sang m"}}
```

`tinh`: biểu thức Python, các bước ngăn bằng `;`, bước cuối là kết quả. Dùng được số, phép tính, phép so, `sin cos tan asin acos atan sqrt exp log pi abs round min max floor ceil`.

| Loại câu | Bước cuối phải cho | Máy so với |
|---|---|---|
| trắc nghiệm | một số | phương án đã chọn, và không được khớp phương án khác |
| | `True` / `False` | phải là `True` (dùng khi phương án không phải một con số) |
| trả lời ngắn | một số | đáp án, sau khi làm tròn tới đúng số chữ số thập phân của đáp án |
| đúng–sai | từng ý một phép so | `Đ` / `S` của ý đó: phép so chép **đúng nhận định của đề**, nhận định sai thì ra `False` |
