# Hình vectơ trong lời giải (26/12/2026, thêm loại "lực trên thanh" và định hướng theo sách 02/01/2027)

Yêu cầu của Thầy: lời giải các câu phân tích, tổng hợp lực, biểu diễn đại lượng vectơ phải tự có hình.

## Cách chạy

1. `core/dinh_huong.nhan_bai` xếp từng câu vào bài học của sách Kết nối tri thức (mã, không gọi AI), rồi `muc_hinh(đề, mã bài)` trả mức (2 = bắt buộc có hình, 1 = để AI quyết, 0 = không nhắc tới hình) **và các loại hình được phép** của câu đó. Câu lí thuyết, câu đọc đồ thị: mức 0.
2. Lời dặn `dan_ve` nối vào **cuối đề** gửi AI, kê đúng số `[CÂU n]` cần hình kèm loại hình, chỉ tả cú pháp các loại đó. `SYSTEM_PROMPT` của Giải bài giữ nguyên.
3. AI viết thêm một dòng `[HÌNH] {JSON}`: chỉ khai **dữ kiện** (loại hình, cạnh, điện tích, góc) và các độ lớn nó đã tính. AI không vẽ, không cho toạ độ hay hướng.
4. `core/ve_vecto.kiem` tính lại từ dữ kiện rồi đối chiếu: số liệu và dấu điện tích với đề, độ lớn với lời giải, tên điểm với đề, tên lực với lời giải. Lệch thì **không vẽ**, ghi lí do.
5. Đạt thì `ve_vecto.ve` vẽ PNG 300 dpi theo màu của bộ nhận diện, lưu `data/uploads/images/ve_<băm>.png`.
6. Câu bắt buộc mà thiếu hình hoặc khai sai: hỏi lại **đúng một lượt**, chỉ xin mô tả hình (`hoi_ve`), không giải lại. Vẫn hỏng thì app báo câu nào, vì sao. Đây cũng là dấu hiệu lời giải có thể sai.

Sáu loại hình: điện tích điểm (lực, cường độ điện trường), dây treo, mặt phẳng nghiêng, chuyển động ném, **các lực đặt ở nhiều điểm của một thanh** (`thanh`: hai lực song song, moment lực, ngẫu lực, đòn bẩy, thanh có bản lề), các vectơ chung gốc (`vecto`, kể cả giản đồ vectơ quay).

**Lực khác giá không bao giờ vẽ chung gốc.** `ve_vecto.nhieu_diem_dat(đề)` nhận ra bài có lực đặt ở nhiều điểm (song song, cùng chiều, cách nhau, moment, thanh, đòn gánh, bập bênh…); AI khai `vecto` với các vectơ cùng phương cho bài như vậy thì bị bác và được hỏi lại bằng loại `thanh`. Ở loại `thanh` AI chỉ khai độ lớn, vị trí `x` (cm hoặc m) và chiều; giá của hợp lực, cánh tay đòn, moment do mã tính.

## Trong app

- Giải toàn đề, Giải lại: hình hiện ngay dưới lời giải, có nút xoá. Giải lại thì thay hình app vẽ, giữ hình Thầy dán vào ô lời giải.
- Ngăn phải, nút **Vẽ hình lời giải**: vẽ cho lời giải đã có, không giải lại (`POST /api/ai/figures`).
- Hình nằm ở `Question.solution_images` (hình app vẽ có `mo_ta`). In ở: Word và PDF bản đáp án, Azota kèm lời giải, Bản GV, Xem trước. Bản HS không có, kể cả trong ruột file `.docx`: bộ soát bắt cả ảnh còn sót.
- Thêm bớt hình lời giải không đổi băm nội dung câu nên không làm mất mức độ đã duyệt.
- Skill `tai-lieu-bai-tap`: khai `"hinh_giai": [{…}]` trong `tai-lieu.json`, cùng định dạng, cùng bộ vẽ.

## Phép đối chiếu (chỗ dễ để lọt hình sai)

- **Dấu điện tích** quyết định chiều mà độ lớn không cho thấy: đọc dấu trong đề (kể cả gạch dài của Word, `Q` không chỉ số, "lần lượt là … và …"), không lấy trong ý và phương án vì đó có thể là phát biểu sai. Đề có tên q₁, q₂ thì AI phải khai `ten_q`.
- **Mặt nghiêng:** `chieu` là chiều chuyển động; lực F phải khai chiều riêng `chieu_F`; `dung_yen`, `deu` thì tổng lực dọc mặt phải bằng 0; đề nói "trượt lên" mà khai xuống thì bác.
- **Lực trên thanh:** chiều cùng / ngược phải khớp lời đề, trọng lực hướng xuống, khoảng cách phải có trong đề hoặc lời giải (đổi cm, m đều nhận), `can_bang` thì tổng moment (và tổng lực nếu không khai trục) phải bằng 0, `ngau_luc` thì hai lực bằng nhau và ngược chiều.
- **Ẩn phải tìm** (góc lệch, lực kéo, v₀) không có trong đề thì phải có trong lời giải.
- Trọng lực luôn hướng xuống; nhãn góc ghi số độ phải khớp góc trên hình; bài có số mà thiếu `kq` thì bác.
- AI khai sai kiểu dữ liệu nào cũng chỉ mất hình, không được mất lời giải.

## Số đo (26/12/2026, khóa Claude `claude-sonnet-5-6`)

22 câu của Bài 16 và 9 bài dạng khác (mặt nghiêng, dây treo, ném ngang, điện trường, hai dây treo đèn, hai lực đồng quy): cả 31 câu có hình, đã xem từng hình, đúng chiều và đúng tên lực. Khoảng 0,006–0,01 USD mỗi câu kể cả lời giải. Ba người soát độc lập tìm ra 24 lỗi, đã sửa và thêm ca kiểm tra.

**Chưa thử:** Gemini khai mô tả (lúc thử Google quá tải); in ra giấy.

## Sửa ở đâu

- Thêm kiểu câu vào diện cần hình: `_CHAC`, `_CO_THE` trong `core/hinh_giai.py`; bài nào được vẽ loại gì: cột thứ hai của `BAI_HOC` và `loai_hinh` trong `core/dinh_huong.py`.
- AI hay khai sai kiểu gì: sửa dòng của loại đó trong `DONG_LOAI`, hoặc bộ đọc trong `ve_vecto.tinh`. Không nới phép đối chiếu để cho qua.
- Đổi cách vẽ: tăng `ve_vecto.PHIEN_BAN` (tên ảnh theo băm mô tả + phiên bản).
- Kiểm tra: `test_hinh_giai.py`; mẫu mô tả đúng ở `test_data/hinh_giai/vi_du.json`.
