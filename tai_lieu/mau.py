# -*- coding: utf-8 -*-
"""Số đo của MẪU ĐÃ DUYỆT — phương án A một cột + đầu trang thu gọn theo khối (Thầy duyệt 24/12/2026).

Nguồn: docs/mau-tai-lieu/gen.py · gen2.py · gen4.py (đơn vị px, 1 px = 0,75 pt = 0,2646 mm) và ảnh
docs/mau-tai-lieu/xem-thu-trang-A-khoi-11.png. ĐỔI MẪU = sửa file này (và chỉ file này), rồi chạy lại
test_tai_lieu.py; Thầy phải duyệt lại bản in thử.
"""

# ── Trang giấy ───────────────────────────────────────────────────────────────
TRANG_RONG_MM, TRANG_CAO_MM = 210.0, 297.0
LE_TRAI_MM = LE_PHAI_MM = 10.0          # trái / phải 1 cm
LE_TREN_MM = LE_DUOI_MM = 5.0           # trên / dưới 0,5 cm (dưới mức này đa số máy in cắt chữ)
RONG_CHU_MM = TRANG_RONG_MM - LE_TRAI_MM - LE_PHAI_MM   # 190 mm

# ── Màu (bộ nhận diện design-system-thay-tai) ────────────────────────────────
NAVY9, NAVY, AZ, AZT = '102140', '1B3A6B', '2E8BC0', '1F6FA8'
AMB, AMBT = 'F4A300', 'A15C00'
MUTED, LINE, INK, TINT = '5A6880', 'D2D9E4', '1A2233', 'E7F2F9'

# ── Chữ ──────────────────────────────────────────────────────────────────────
PHONG = 'Times New Roman'
PHONG_DAU = 'Cambria'                   # có sẵn trong Windows / Office, đủ dấu tiếng Việt
CO_THAN = 12.0                          # 16 px
CO_TIEU_DE = 14.0                       # 19 px
CO_MUC = 13.0                           # 17 px — "LÝ THUYẾT", "Dạng 1. …"
CO_SO_MUC = 10.5                        # 14 px — ô số La Mã
CO_HO_TEN = 11.0                        # 15 px
CO_CHAN = 9.5                           # 13 px
CO_O = 9.5                              # 13 px — "□ Đ   □ S"
CO_MUC_DO = 10.0                        # nhãn mức độ "(NB)"
CO_TEN_LOP = 13.5                       # 18 px — "Lớp lý Thầy Tài"
CO_MON = 9.0                            # 12 px — "VẬT LÍ 11"
GIAN_DONG = 1.15                        # giãn dòng chuẩn của Word (Thầy chốt 24/12/2026; mẫu ban đầu 1,13)

# ── Đầu trang / chân trang ───────────────────────────────────────────────────
TEN_LOP = 'Lớp lý Thầy Tài'
ZALO = 'Zalo 0929144013'
KHAU_HIEU = 'Kỷ luật sẽ đưa bạn đến nơi mà động lực không có làm được.'
LOGO_RONG_MM = 7.7                      # 29 px
HINH_CAO_MM = 7.4                       # 28 px
HINH_TI_LE = 300 / 76                   # viewBox của 3 hình khối
KHE_MM = 2.1                            # 8 px — khe giữa logo–tên lớp và hình–tên môn
KE_DAU_PT = 1.125                       # 1,5 px navy
KE_CHAN_PT = 0.75                       # 1 px
MO_TA_HINH = {10: 'Tên lửa bay theo quỹ đạo cong', 11: 'Lăng kính tán sắc ánh sáng',
              12: 'Hạt nhân nguyên tử và quỹ đạo êlectron'}
KHOI_MAC_DINH_HINH = 12                 # tài liệu chưa ghi lớp: hình nguyên tử, chữ "VẬT LÍ"

# ── Logo in chìm ─────────────────────────────────────────────────────────────
LOGO_CHIM_RONG_MM = 116.4               # 440 px
LOGO_CHIM_TAM = 0.54                    # tâm logo ở 54 % chiều cao trang
LOGO_CHIM_DAM = 0.07                    # đậm 7 %

# ── Thân bài ─────────────────────────────────────────────────────────────────
CACH_CAU_MM = 1.0                       # hai câu cách nhau 1 mm (Thầy dặn)
CACH_KHOI_PT = 5.25                     # 7 px giữa các khối lớn
CACH_TRONG_PT = 2.25                    # 3 px trong một câu
THUT_PA_PT = 9.0                        # 12 px — phương án, ý, ô đáp án
DONG_CHAM_GIAN = 1.15                   # dòng kẻ làm bài: một dòng chữ 12 pt giãn 1,15 như Word (Thầy chốt 24/12/2026)
DONG_CHAM_MM = None                     # đặt một số (vd 6.9) → dòng kẻ cao ĐÚNG chừng đó mm, bỏ qua DONG_CHAM_GIAN
GIU_LIEN_CAU = False                    # False: đề, phương án, dòng kẻ của một câu được ngắt sang trang tự do (Thầy chốt)
DONG_CHAM_KE_PT = 1.0                   # nét chấm
THANH_PT = 2.25                         # 3 px — thanh dọc bên trái (ví dụ, lời giải, phương pháp)
THANH_CACH_PT = 8                       # ≈ 10 px từ thanh tới chữ
SO_O_DAP_AN = 4                         # phiếu trả lời ngắn có 4 ô
O_VUONG, PHONG_O, CO_O_VUONG = '☐', 'Segoe UI Symbol', 10.0     # ô tích Đ / S (Times New Roman không có ô đủ to)

# ── Kiểu đoạn (style) — tên là HỢP ĐỒNG với bộ tách bản, không đổi tuỳ tiện ──
K_TIEU_DE = 'TL-TieuDe'
K_HO_TEN = 'TL-HoTen'                   # chỉ Bản HS
K_NHAN_GV = 'TL-NhanGV'                 # chỉ Bản GV: "Bản giáo viên — có lời giải"
K_MUC_LON = 'TL-MucLon'                 # "I  LÝ THUYẾT"
K_TIEU_MUC = 'TL-TieuMuc'               # "Dạng 1. …", "PHẦN I. …"
K_PHUONG_PHAP = 'TL-PhuongPhap'
K_VAN_BAN = 'TL-VanBan'                 # lý thuyết, lời dẫn
K_CAU = 'TL-Cau'                        # dòng đầu của câu / ví dụ ("Câu 1. …")
K_DE = 'TL-De'                          # các dòng tiếp theo của đề, dữ liệu chung
K_PHUONG_AN = 'TL-PhuongAn'
K_Y = 'TL-Y'                            # ý a) b) c) d)
K_HINH = 'TL-Hinh'
K_O_DAP_AN = 'TL-ODapAn'                # chỉ Bản HS: "Đáp án: □□□□"
K_DONG_CHAM = 'TL-DongCham'             # chỉ Bản HS
K_LOI_GIAI = 'TL-LoiGiai'               # chỉ Bản GV
K_BANG_DAP_AN = 'TL-BangDapAn'          # chỉ Bản GV

KIEU_CHI_HS = (K_DONG_CHAM, K_HO_TEN, K_O_DAP_AN)
KIEU_CHI_GV = (K_LOI_GIAI, K_BANG_DAP_AN, K_NHAN_GV)
# Dấu trang ẩn bọc từng đoạn chỉ-HS / chỉ-GV: phương án DỰ PHÒNG khi một công cụ làm mất kiểu đoạn
DAU_TRANG_HS, DAU_TRANG_GV = '_TLH_', '_TLG_'

# ── Mặc định nội dung ────────────────────────────────────────────────────────
# Thầy chốt 24/12/2026 (GĐ 2): câu trắc nghiệm KHÔNG có dòng kẻ; số câu CĂN CỨ TÀI LIỆU GỐC (giữ số đang có)
SO_DONG_MAC_DINH = {'mcq': 0, 'tf': 3, 'short': 2, 'essay': 5, 'vi_du': 3}
DANH_SO_MAC_DINH = 'giu'                # 'giu' (số của tài liệu gốc) | 'theo_phan' | 'lien_tuc'
SO_DONG_TOI_DA = 40
MA_MUC_DO = {'B': 'NB', 'H': 'TH', 'VD': 'VD', 'VDC': 'VDC'}    # tài liệu in đủ 4 mức (Azota chỉ có 3)
TEN_MUC_DO = {'NB': 'Nhận biết', 'TH': 'Thông hiểu', 'VD': 'Vận dụng', 'VDC': 'Vận dụng cao'}
NHAN_GV = 'Bản giáo viên — có lời giải'
SO_LA_MA = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII']
PHIEN_BAN = 'TL1'                       # ghi vào thuộc tính file bản gốc
