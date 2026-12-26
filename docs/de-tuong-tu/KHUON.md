# Khuôn câu hỏi: cách viết

> Đi kèm `core/tuong_tu.py`. Mười khuôn mẫu đã đạt: `test_data/tuong_tu/khuon_bai16.json`.
> Khuôn là JSON, không chứa mã chạy được. Giai đoạn 0 viết tay; giai đoạn 1 AI viết, mã vẫn kiểm y như vậy.

Khuôn trả lời ba câu hỏi: số nào trong đề được đổi, đáp án tính từ các số ấy thế nào, học sinh hay sai ở đâu.
Chọn số, tính đáp án, vẽ hình, xáo phương án là việc của mã.

## 1. Ví dụ ngắn nhất

Câu gốc: *Nếu khoảng cách giữa hai điện tích điểm tăng 2 lần thì lực tương tác giảm bao nhiêu lần?*

```json
{
  "ma": "VD-1", "ten": "Đổi khoảng cách a lần", "kieu": "tra_loi_ngan",
  "bien": [{"ten": "a", "goc": 2, "don_vi": "lần", "gia_tri": [2, 3, 4, 5, 6]}],
  "suy_ra": [{"ten": "kq", "bt": "a**2"}],
  "de": "Nếu khoảng cách giữa hai điện tích điểm tăng {{a}} lần thì lực tương tác giảm bao nhiêu lần?",
  "dap_an": "{{kq}}",
  "loi_giai": "$F$ tỉ lệ nghịch với $r^2$ nên giảm ${{a}}^2 = {{kq}}$ lần."
}
```

## 2. Các mục của khuôn

| Mục | Bắt buộc | Nội dung |
|---|---|---|
| `ma`, `ten` | nên có | mã và tên ngắn để Thầy nhận ra câu |
| `kieu` | có | `trac_nghiem` · `dung_sai` · `tra_loi_ngan` · `tu_luan` · `nhom` (câu ghép, xem mục 6b) |
| `bien` | có | các số (hoặc chữ) được đổi, xem mục 3 |
| `hang_so` | khi dùng | `{"k": 9e9, "e": 1.6e-19, "g": 10}`; phải là giá trị có trong kho |
| `suy_ra` | khi dùng | đại lượng tính từ biến, theo thứ tự: `{"ten", "bt", "don_vi"}`. Thêm `"chu": ["tăng", "giảm"]` thì kết quả 0 / 1 in thành chữ |
| `rang_buoc` | nên có | các điều kiện phải đúng: `"abs(r1-r2)>=0.02"` |
| `thuc_te` | nên có | khoảng cho đại lượng **suy ra**: `{"dl": "dien_tich_qua_cau_nho", "bt": "sqrt(F*r**2/k)"}`. Bỏ `dl` thì chỉ giữ cỡ của câu gốc (từ 1/5 đến 5 lần) |
| `tron` | nên có | số chữ số có nghĩa tối đa: `{"F2": 2}` |
| `nhom` | nên có | biểu thức chia kiểu đáp án (lại gần / ra xa); mã chọn kiểu trước, chọn số sau |
| `de` | có | đề gốc, chỗ có số thay bằng ô trống |
| `phuong_an` | trắc nghiệm | xem mục 5 |
| `y` | đúng–sai | đúng 4 ý, xem mục 6 |
| `dap_an` | hai kiểu còn lại | trả lời ngắn: chỉ một số, tối đa 4 kí tự |
| `loi_giai` | trừ đúng–sai | lời giải có ô trống; mã tự thêm "=> Chọn B." |
| `hinh`, `hinh_giai` | khi có hình | mô tả hình của đề, hình của lời giải, xem mục 7 |
| `giu_so` | khi cần | số cố ý giữ và lí do: `{"60": "góc 60° làm tam giác thành đều"}` |
| `sua_chu` | khi cần | lỗi gõ trong đề gốc: `[["Điện thích", "Điện tích"]]`; không sửa được con số |
| `giu_nguyen` | thay cho tất cả | lí do câu này không đổi số được; khi đó không cần mục nào khác |

## 3. Khai biến

| Muốn | Viết |
|---|---|
| Lấy khoảng thực tế trong kho | `{"ten": "r", "dl": "khoang_cach_hai_qua_cau", "goc": 15, "don_vi": "cm"}` |
| Tự ghi các giá trị cho phép | thêm `"gia_tri": [10, 12, 15, 20]` (cùng đơn vị với `goc`) |
| Cho cả hai dấu | thêm `"dau": "hai_dau"` |
| Giữ nguyên số của câu gốc | `"khoa": "hằng số điện môi do đề cho"` |
| Các số đi thành bộ | `{"ten": "tg", "don_vi": {"AB": "cm", …}, "hang": [{"AB": 20, "AC": 12, "BC": 16}, …]}`; **hàng đầu là số của câu gốc** |
| Đổi chất theo bảng tra | `{"ten": "mt", "bang": "hang_so_dien_moi", "gia_tri": "eps", "goc": {"mt": "parafin", "eps": 2}, "chi_lay": ["parafin", "dầu hoả"]}` |

Không ghi `dl` lẫn `gia_tri` thì mã lấy các số đẹp từ 1/4 đến 4 lần số gốc.

**Mọi phép tính theo SI.** Khai `"don_vi": "cm"` thì trong biểu thức `r` đã là mét, in ra lại là cm. Vì vậy ràng buộc
"cách nhau ít nhất 2 cm" viết là `r>=0.02`. Góc để nguyên độ và dùng `sind`, `cosd`, `tand`, `atand`.

**Biểu thức** chỉ nhận `+ - * / **`, so sánh, `and or not`, và các hàm: sqrt, abs, min, max, round, floor, ceil, hypot, dau, exp, log, log10,
sin cos tan asin acos atan (radian), sind cosd tand asind acosd atand (độ). Muốn so bằng thì viết `bang(a, b)`; `==` bị chặn.

**Câu gốc ngoài khoảng thực tế** (điện tích cỡ µC): mã giữ cỡ của câu gốc và gắn nhãn "theo SGK", nêu cỡ ngoài đời bên cạnh.
Dòng kho chưa đối chiếu sách thì câu mang nhãn "ước lượng".

## 4. Ô trống

`{{ten}}` in đúng nguyên số; số lẻ quá thì mã bỏ bộ số đó chứ không tự làm tròn. Muốn làm tròn phải ghi rõ:

| Ô | Cách in |
|---|---|
| `{{x:t}}` | mã tự chọn cách in (số thường hoặc a.10^n, tối đa 3 chữ số có nghĩa khi không tròn); dùng cho lời giải |
| `{{x:~3}}` | làm tròn 3 chữ số có nghĩa (7,7298 → 7,73) |
| `{{x:.2}}` | 2 chữ số sau dấu phẩy |
| `{{x:e}}` | dạng a.10^n |
| `{{x:~2e}}` | vừa làm tròn vừa viết dạng a.10^n |
| `{{x:e-9}}` | ép số mũ −9 (11,2.10^{-9}) |
| `{{x:+e-6}}` | ghi cả dấu cộng |
| `{{x:|}}` | lấy độ lớn |
| `{{x:c}}` | viết bằng chữ: "hai dao động" |

Mã tự dọn dấu trong lời giải: "= + 3π/4" → "= 3π/4", "8^2.-0,1" → "8^2.(-0,1)", "1π" → "π".

## 5. Phương án nhiễu

```json
"phuong_an": {
  "mau": "{{F2}} N.",
  "nhieu": [
    {"F2": "F1*eps*t",    "loi": "quên bình phương khoảng cách"},
    {"F2": "F1*t**2",     "loi": "quên hằng số điện môi"},
    {"F2": "F1/eps*t**2", "loi": "chia cho hằng số điện môi thay vì nhân", "khi": "eps>1"}
  ]
}
```

- Mỗi nhiễu ghi giá trị mà học sinh **sẽ tính ra** khi mắc đúng một lỗi. Không gõ số bừa.
- Nên khai 5–7 nhiễu: mã bỏ nhiễu trùng nhau hoặc lệch đáp án dưới 5 %, rồi chọn 3.
- Phải có nhiễu lớn hơn và nhiễu nhỏ hơn đáp án. Nếu đáp án đúng luôn là số lớn nhất, `thu_khuon` cảnh báo.
- `khi`: chỉ dùng nhiễu này khi điều kiện đúng (tránh phương án vô lí như "tiến lại gần 24 cm" khi hai điện tích chỉ cách nhau 10 cm).

## 6. Ý đúng–sai

- **Ý tính toán:** `{"mau": "… bằng ${{v:~3}}\\mathrm{N}$", "don_vi": "N", "dung": "F", "goc": 7.73, "sai": [{"bt": "F13+F23", "loi": "…"}], "giai": "…"}`.
  `goc` là số đề gốc in (đúng hay sai do mã tự so). Giá trị sai lệch dưới 10 % bị bỏ.
- **Ý mà chỗ đổi là chữ:** thêm `"cac_chu": ["thiếu", "thừa"]`; `dung` cho số thứ tự 0 hoặc 1, `goc` là chữ in trong đề gốc.
- **Ý phát biểu:** `{"chu": "…", "dung": true, "giai": "…"}`; chữ giữ nguyên. Đúng hay sai tuỳ bộ số thì `dung` là biểu thức.
- Ô khẳng định viết `{{v}}` hay `{{KD}}` đều được; khuôn do AI viết dùng `{{KD}}`. Số dạng a.10^n đứng ngoài công thức thì mã tự bọc `$…$`.

`sinh(…, mau_ds='goc')` giữ mẫu Đ/S của câu gốc, `'tron'` trộn lại (không để cả bốn ý cùng Đúng hay cùng Sai).

## 6b. Câu ghép

Các mục chung (`bien`, `suy_ra`, `rang_buoc`…) như khuôn một câu, thêm `"kieu": "nhom"`, `"chung"` là đoạn dữ liệu có ô trống, `"cau"` là danh sách 2 đến 8 phần riêng
(`kieu`, `de`, `phuong_an` hoặc `y` hoặc `dap_an`, `loi_giai`). Câu không phụ thuộc số liệu: `{"kieu": "giu", "li_do": "…", "goc": {…}, "loi_giai": "…"}`; đề của nó có nhắc số liệu chung thì thêm `"thay"` để số ấy đổi theo.
Mở và sinh bằng `core/nhom_tuong_tu.py`; `rut_khuon.mo(khuon)` tự nhận ra loại nào.

## 7. Hình

**Đề mới không bao giờ đi với hình cũ.** `sinh()` không nhận hình nào từ bên ngoài. Câu gốc có hình mà khuôn không khai `hinh` thì bị trả lại;
khai mà vẽ không được, hoặc hình lệch với chữ của đề, thì không có câu mới.

`hinh` và `hinh_giai` dùng đúng cú pháp của bộ vẽ vectơ (`docs/HINH-LOI-GIAI.md`); chuỗi mở đầu bằng `=` là biểu thức:
`{"loai": "dien", "ve": "F", "canh": {"AB": "=AB*100", …}, "dv": "cm", "q": {"A": "=q1", …}, "tai": "C"}`.

## 8. Khi nào khuôn được coi là đạt

`thu_khuon(khuon, cau_goc)` không gọi AI, trả `dat`, `loi` hoặc `giu_nguyen` kèm lí do. Đạt khi:

1. Thay số gốc vào thì ra **đúng từng chữ** đề gốc (và 4 ý, nếu là đúng–sai).
2. Đáp án tính ra trùng đúng một phương án của đề gốc, và trùng đáp án gốc nếu có ghi. Không trùng nghĩa là khuôn sai hoặc **đề gốc sai**.
3. Đề không còn số nào nằm cứng mà chưa khai hằng số hay lí do.
4. Số gốc thoả mọi ràng buộc của chính khuôn.
5. Sinh thử 30 câu: lắp được, công thức sạch khi xuất Word, hình khớp chữ.

Khuôn do AI viết còn phải qua hai điều nữa (`core/rut_khuon.py`):

6. Không đổi số là **sự thật của một vật cụ thể**: danh sách `su_that` trong `core/kho_dai_luong.json`. Gặp loại mới thì thêm một dòng ở đó.
7. Đề hỏi "bao nhiêu kN" thì đáp án phải in theo kN.
8. Đề (hay lời dẫn của phần) ghi cách làm tròn, hằng số thì khuôn phải theo đúng: "làm tròn đến hàng phần mười" → đáp án in `:.1`, `g = 10`.
9. Đáp án in ra không được thô quá 2 % so với giá trị tính được.
10. Chữ kết luận đổi theo số ("thấp hơn", "nhanh dần", "hút nhau") phải là ô trống; viết cứng thì mã chỉ lấy những bộ số cho cùng kết luận.
11. Hằng số của chất (nhiệt dung riêng, hằng số điện môi…) phải trùng bảng trong kho.
12. Lời giải với số mới phải tính đúng từng dấu bằng (sai lệch do làm tròn chữ số cuối thì được) và không còn sót số cũ.

## 9. Dùng

```python
from core import tuong_tu as T
kq  = T.thu_khuon(khuon, cau_goc)              # cau_goc: dict như Question.to_dict()
cau = T.sinh(khuon, hat_giong=1)               # cùng hạt giống luôn ra cùng câu
ds  = T.sinh_nhieu(khuon, 4, mau_ds='tron')    # 4 câu, bộ số khác nhau
cu  = T.dung_lai(khuon, cau['nguon_goc'])      # dựng lại đúng câu đã lưu
```

Câu trả về có `text`, `options`, `sub_items`, `correct_answer`, `ai_solution`, `images`, `solution_images` như một câu trong app, thêm
`loi_nhieu` (lỗi ứng với từng phương án / ý), `doi` (số cũ, số mới), `nhan` (theo SGK / ước lượng) và `nguon_goc`.
