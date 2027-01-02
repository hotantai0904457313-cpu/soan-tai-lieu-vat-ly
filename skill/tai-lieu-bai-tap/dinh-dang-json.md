# Định dạng `tai-lieu.json`

```json
{
  "tieu_de": "Chủ đề 2. Phương trình dao động điều hoà",
  "khoi": 11,
  "muc_do_da_duyet": false,
  "phan": [
    {"loai": "ly_thuyet", "nhan": "LÝ THUYẾT",
     "loi_dan": "1. Phương trình: $x = A\\cos(\\omega t + \\varphi)$\n2. Chu kì: $T = \\frac{2\\pi}{\\omega}$",
     "cau": [{"vi_du": true, "so": 1, "de": "…", "loi_giai": "…", "so_dong": 3}]},
    {"loai": "bai_tap", "nhan": "Dạng 1. Đọc các đại lượng", "loi_dan": "Phương pháp. So sánh với…",
     "cau": [
       {"so": 1, "de": "…", "phuong_an": ["2 cm.", "4 cm.", "8 cm.", "$2\\pi$ cm."],
        "dap_an": "B", "loi_giai": "… Chọn B.", "muc_do": "NB"}]},
    {"loai": "dung_sai", "nhan": "Dạng 2. Xét đúng – sai",
     "cau": [
       {"so": 2, "de": "…", "y": ["…", "…", "…", "…"], "dap_an": "ĐSĐĐ",
        "loi_giai": "a) Đúng. b) Sai: … c) Đúng. d) Đúng.",
        "muc_do": {"a": "NB", "b": "TH", "c": "TH", "d": "VD"}, "hinh": ["do-thi-2.png"]}]}
  ]
}
```

| Trường | Ghi chú |
|---|---|
| `loai` (phần) | `ly_thuyet` · `bai_tap` (lẫn nhiều loại câu) · `trac_nghiem` · `dung_sai` · `tra_loi_ngan` · `tu_luan` · `khac`. Phần có câu đúng–sai cần mức từng ý thì dùng `dung_sai` |
| `nhan`, `loi_dan` | `Dạng 1. …` được tô đầu mục; `loi_dan` mở đầu bằng "Phương pháp" thành khung phương pháp |
| `so` | Số câu in ra. Đề có sẵn: đúng số của tài liệu gốc |
| `vi_du` | `true` → in `Ví dụ n.`, có thể nằm ngay trong phần lý thuyết; mức độ đề xuất và in như câu luyện tập |
| `phuong_an` / `y` | 4 phương án A–D hoặc 4 ý a–d, không cần gõ nhãn. Mỗi câu chỉ dùng một trong hai |
| `dap_an` | `"B"` · `"ĐSĐĐ"` · `"2,5"`. Tự luận để trống |
| `so_dong` | Bỏ trống = mặc định Thầy đã chốt (trắc nghiệm 0). Ở cấp tài liệu: `{"essay": 6}` đổi mặc định theo loại (`mcq`, `tf`, `short`, `essay`, `vi_du`) |
| `hinh`, `hinh_phuong_an` | Tên file trong `hinh/`; `hinh_phuong_an` là 4 danh sách theo thứ tự A–D |
| `hinh_giai` | Hình của lời giải, chỉ in ở Bản GV: tên file, hoặc **mô tả hình vectơ** để máy tự tính và vẽ (mục dưới) |
| `nhom`, `du_lieu_chung`, `hinh_chung` | Câu ghép: các câu cùng mã `nhom`; dữ liệu chung chỉ ghi ở câu đầu nhóm |
| `nguon`, `ghi_chu`, `kiem` | Để Claude và Thầy đối chiếu, không in ra |

- Công thức LaTeX nằm trong `$…$`, trong JSON phải gõ **hai** gạch chéo: `\\frac`. Script báo lỗi khi gõ một gạch.
- Bảng số liệu: gõ bảng Markdown (`| t (s) | 0 | 0,25 |`) trong `de`, mỗi hàng một dòng.
- Hình cắt từ PDF: kết xuất đúng vùng hình ở 216 dpi trở lên, lưu PNG. Hình vẽ mới theo quy ước của `design-system-thay-tai`.

## Hình vectơ của lời giải

Câu phải tổng hợp hoặc phân tích lực, vẽ cường độ điện trường, lực căng dây, mặt phẳng nghiêng, chuyển động ném: ghi `"hinh_giai": [{…}]` với một mô tả dưới đây. **Không tự vẽ, không tự tính toạ độ hay hướng**: máy tính từ dữ kiện, đối chiếu với đề và với độ lớn trong lời giải, lệch thì báo `[LỖI]` thay vì vẽ hình sai.

- Điện tích điểm: `{"loai":"dien","ve":"F","canh":{"AB":50,"AC":30,"BC":40},"dv":"cm","q":{"A":2.7e-7,"B":6.4e-7,"C":-1e-7},"tai":"C","ten_q":{"A":"q_1","B":"q_2","C":"q_3"},"ten":{"A":"F_{13}","B":"F_{23}"},"kq":{"F_{13}":2.7e-3,"F_{23}":3.6e-3,"F":4.5e-3}}`. `"ve":"E"` cho cường độ điện trường; trên 3 điểm thì thay `canh` bằng `"diem":{"A":[0,10],…}`; bài chữ thêm `"tuong_trung":true,"nhan_canh":{"AB":"2a"}`, bỏ `kq`.
- Dây treo: `{"loai":"treo","goc":30,"P":0.02,"luc":"F","lech":"phai","kq":{"F":0.0115,"T":0.0231}}`
- Mặt nghiêng: `{"loai":"nghieng","goc":30,"m":2,"g":10,"mu":0.2,"chieu":"xuong","kq":{"N":17.3,"F_{ms}":3.46}}`. `chieu` là chiều chuyển động (`len` / `xuong`); lực dọc mặt dốc thêm `"F":…,"chieu_F":"len"` (lực căng thêm `"ten_F":"T"`); đứng yên: `"dung_yen":true`; chạy đều: `"deu":true`.
- Ném: `{"loai":"nem","v0":20,"goc":0,"h":45,"g":10,"t":2,"kq":{"t":3,"L":60}}`
- Lực đặt ở nhiều điểm của một thanh (hai lực song song, moment lực, ngẫu lực, đòn bẩy): `{"loai":"thanh","dv":"cm","luc":[{"ten":"F_1","do_lon":18,"x":0,"chieu":"len"},{"ten":"F_2","do_lon":6,"x":30,"chieu":"len"}],"tong":"F","kq":{"F":24,"d_1":7.5,"d_2":22.5}}`. `x` là vị trí điểm đặt dọc thanh; có trục quay thì thay `tong` bằng `"truc":{"ten":"O","x":20},"can_bang":true`; ngẫu lực: `"ngau_luc":true`; lực xiên thay `chieu` bằng `"huong":120`; tên điểm: `"diem":{"A":0,"B":30}`. **Hai lực khác giá không bao giờ khai bằng `vecto`.**
- Vectơ chung gốc (các lực cùng đặt vào một điểm): `{"loai":"vecto","vt":[{"ten":"F_1","do_lon":6,"huong":60},{"ten":"F_2","do_lon":8,"huong":0}],"tong":"F","kq":{"F":12.2}}`; ba lực cân bằng thêm `"can_bang":true`, bỏ `tong`.

`kq` là các độ lớn đã tính trong lời giải (đơn vị SI, riêng cạnh theo `dv`). Tên lực, tên điểm viết đúng như trong lời giải và trong đề.
