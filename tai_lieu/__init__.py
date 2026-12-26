# -*- coding: utf-8 -*-
"""BỘ MÁY DÀN TRANG tài liệu bài tập – đề cương kiểu trung tâm (GĐ 1 của docs/KE-HOACH-BO-SKILL-TAI-LIEU.md).

    from tai_lieu import dung_bo_ba, dung_tai_lieu, tach_ban, kiem_ban_goc, soat_bo_ba

    bc = dung_bo_ba(doc, thu_muc)            # Document của app → bản gốc + Bản HS + Bản GV
    kq = tach_ban('…Bản gốc_MathType_….docx') # bản gốc ĐÃ chạy VPT → Bản HS + Bản GV
    print(in_kiem(kiem_ban_goc(duong)))       # soi kiểu đoạn / dấu trang sau VPT

File          Việc
mau.py        số đo + tên kiểu đoạn của MẪU ĐÃ DUYỆT (đổi mẫu chỉ sửa ở đây)
noi_dung.py   Document → khối: nhóm lý thuyết / bài tập, loại câu, đáp án, số dòng chấm, mức độ (N1–N9)
khung.py      khổ giấy, kiểu đoạn TL-*, đầu trang theo khối, chân trang, logo in chìm
dung.py       ghi file Word bản gốc 2-trong-1
tu_word.py    file Word CÓ SẴN → bộ ba theo mẫu, giữ nguyên MathType / Equation và hình (GĐ 4); dùng doc_word.py (đọc
              file), kho_word.py (cất + chép khối XML), quet_word.py (nhận phần, câu, phương án, lời giải: W1–W8)
doi_form.py   ĐỔI FORM cả một tài liệu Word có sẵn (lý thuyết + bảng + ví dụ + bài tập): chép lần lượt từng khối, chỉ thay
              trình bày; số dòng kẻ từng câu đếm trên bản in gốc và giữ nguyên (F1–F6). soat_form.py: soát nội dung từng
              ký tự / từng khối, và soát hình ngay trên trang PDF (rớt chân trang, đè chữ, cắt ngắn dòng kẻ)
xuat_pdf.py   Word → PDF bằng Word thật chạy ẩn (không có Word thì báo, không lỗi)
tach.py       tách Bản HS / Bản GV theo kiểu đoạn (dự phòng: dấu trang), soi bản gốc sau VPT
soat.py       bộ soát bất biến S1–S8; đường Word có sẵn thêm S9–S11 (so với file nguồn)
_app.py       cửa duy nhất sang mã của app (công thức, đáp án, mức độ, hình)
tai_san/      logo + 3 hình đầu trang (PNG kết xuất từ SVG đã duyệt)

Không gọi AI. Không tự chạy VPT / AIOMT. Bộ test: test_tai_lieu.py (có trong chay_kiem_tra.py).
"""
from .dung import dung_tai_lieu, dung_bo_ba, ten_file
from .tach import tach_ban, tach_mot, kiem_ban_goc, in_kiem
from .soat import soat_bo_ba, doc_doan
from .tu_word import dung_tu_word, quet_file, bang_cau
from .xuat_pdf import xuat_pdf
from .doi_form import doi_form
from .noi_dung import lap_khoi, uoc_so_dong, so_dong_mac_dinh, khoi_cua, tieu_de_cua, xem_truoc

__all__ = ['dung_tai_lieu', 'dung_bo_ba', 'ten_file', 'tach_ban', 'tach_mot', 'kiem_ban_goc', 'in_kiem',
           'dung_tu_word', 'quet_file', 'bang_cau', 'xuat_pdf', 'doi_form', 'soat_bo_ba', 'doc_doan', 'lap_khoi', 'uoc_so_dong', 'so_dong_mac_dinh', 'khoi_cua', 'tieu_de_cua', 'xem_truoc']
