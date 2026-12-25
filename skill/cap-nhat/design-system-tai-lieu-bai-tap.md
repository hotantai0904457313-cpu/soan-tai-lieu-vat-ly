# Tài liệu bài tập – đề cương (mẫu Thầy duyệt 24/12/2026)

Mẫu riêng của chế độ TÀI LIỆU, dùng cho tài liệu bài tập / đề cương phát ở lớp. Dựng bằng skill `tai-lieu-bai-tap`, không dựng tay. File này được sinh tự động từ `vatly-app/tai_lieu/mau.py`; đổi mẫu thì sửa ở đó.

## Khác quy tắc chung của design system

| Điểm | Quy tắc chung | Tài liệu bài tập |
|---|---|---|
| Lề in | trên, dưới, phải 2 cm; trái 3 cm | trái, phải {LE_TRAI_MM:g} mm; trên, dưới {LE_TREN_MM:g} mm |
| Định danh | Thầy Hồ Tấn Tài – GV Vật lý, tên trường | chỉ "{TEN_LOP}"; không tên trường |
| Banner | `banner_header_phieu.png` | không banner; dải mảnh vẽ bằng bảng của Word |
| Khẩu hiệu | tối đa một lần | ở chân mọi trang, chữ nhỏ nghiêng |
| Logo | cao 96–110 px ở đầu trang | rộng {LOGO_RONG_MM:g} mm ở đầu trang, thêm logo in chìm |

## Số đo

- **Phông:** thân bài {PHONG} {CO_THAN:g} pt, giãn dòng {GIAN_DONG:g}; tiêu đề {CO_TIEU_DE:g} pt; mục lớn và Dạng {CO_MUC:g} pt; đầu trang {PHONG_DAU} đậm.
- **Đầu trang:** logo, "{TEN_LOP}" ({CO_TEN_LOP:g} pt) bên trái; hình theo khối cao {HINH_CAO_MM:g} mm và "VẬT LÍ nn" ({CO_MON:g} pt) sát nhau bên phải; kẻ navy bên dưới. Khối 10 tên lửa, khối 11 lăng kính, khối 12 hạt nhân.
- **Logo in chìm:** rộng {LOGO_CHIM_RONG_MM:g} mm, đậm {dam_logo:g} %, nằm sau chữ, có ở mọi trang.
- **Câu:** hai câu cách nhau {CACH_CAU_MM:g} mm; đề, phương án, dòng kẻ ngắt trang tự do; phương án xếp 4–2–1 cột theo bề rộng.
- **Dòng kẻ cho học sinh:** nét chấm màu muted, giãn {DONG_CHAM_GIAN:g}. Mặc định: {so_dong}.
- **Khối lời giải (Bản GV):** thanh dọc azure bên trái, nhãn "Đáp án", "Lời giải" màu navy; phương án đúng gạch chân.
- **Ví dụ:** thanh dọc amber, nhãn "Ví dụ n." màu amber-700.
- **Mức độ:** `Câu 1 (NB).`, đúng–sai ghi theo ý `a) (NB)`; bốn mã NB, TH, VD, VDC; in ở cả Bản HS lẫn Bản GV.

Màu lấy đúng bảng lõi (§3.1); không dùng accent theo chương.
