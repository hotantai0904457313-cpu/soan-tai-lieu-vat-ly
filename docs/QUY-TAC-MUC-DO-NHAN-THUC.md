# Bộ quy tắc nhận diện mức độ nhận thức — bản 1.1 (áp dụng trong app soạn đề)

**Ngày:** 01/11/2026 · **Dựa trên:** bản 1.0 của Thầy (`QUY_TAC_PHAN_LOAI_VAT_LY_THPT_V1.md`, cùng ngày) + hướng dẫn Azota "[Tạo mức độ nhận thức cho câu hỏi](https://docs.azota.vn/docs/huong-dan-su-dung/so-hoa-ngan-hang-cau-hoi/tao-muc-do-nhan-thuc-cho-cau-hoi/)".
**Mã nguồn:** `core/muc_do.py` (quy tắc + kiểm tra) · `core/azota_export.py` (ghi vào đề) · hộp thoại **📤 Xuất đề Azota**.
**Trạng thái:** đã chạy với AI thật trên bộ tình huống thiết kế; **chưa** kiểm định bằng bộ câu có nhãn của tổ chuyên môn (Giai đoạn E của bản 1.0).

## 1. Giữ nguyên từ bản 1.0

- **Yêu cầu bất biến:** ráp công thức KHÔNG tự động là Vận dụng. Bối cảnh thực tế, hình thí nghiệm, đồ thị, nhiều phép tính hay số xấu không tự nâng mức. Xếp VD phải chỉ ra được **quyết định vật lí** mà học sinh tự làm. Câu định tính vẫn có thể là VD/VDC.
- **Rubric 4 mức B – H – VD – VDC** và **15 quy tắc R01–R15**, giữ nguyên nội dung.
- **AI chỉ đề xuất, Thầy duyệt.** Phân loại theo từng ý. Thiếu dữ liệu thì trả mức null. Không đổi mức để đủ tỉ lệ. Không hiện "xác suất tin cậy".

## 2. Cải tiến trong bản 1.1

| # | Cải tiến | Vì sao |
|---|---|---|
| 1 | **R02/R03/R07 được kiểm bằng code, không chỉ dặn trong prompt.** Với mỗi ý, AI phải trả `cho_san_cach_giai` (đề đã cho sẵn quan hệ và cách xử lí chưa) và `quyet_dinh` (các quyết định vật lí học sinh phải tự làm). Code **từ chối** các trường hợp: VD/VDC mà `quyet_dinh` rỗng; VD/VDC mà AI tự nhận đề đã cho sẵn cách giải; VDC thiếu `bac_cao` (bằng chứng tự chủ / mô hình hoá / đánh giá). | Model có lúc bỏ qua lời dặn trong prompt. Kiểm bằng code thì đổi model không làm lỏng quy tắc. |
| 2 | **Sai thì hỏi lại đúng 1 lượt, gửi kèm lỗi.** Vẫn sai thì ý đó nhận trạng thái `loi` với mức null. Các ý hợp lệ khác của câu vẫn giữ. | Đúng mục 7.3: không gán mức mặc định để che lỗi. |
| 3 | **Dạy ranh giới bằng cặp đối chứng** (cùng dữ kiện, khác nhiệm vụ): T03/T04 (thêm chuyện kể vẫn H), T08/T09 (không cho công thức → VD; cho sẵn công thức → H), T07/T10/T11 (công dụng dụng cụ → chọn đại lượng đo → đánh giá và cải tiến phương án). | Cặp đối chứng dạy đúng chỗ dễ nhầm hơn ví dụ lẻ. |
| 4 | **Phạm vi đã học** lấy từ mục "Phạm vi kiến thức" của tài liệu (`ai_scope`, cùng chỗ đã dùng khi Giải bài), kèm **ghi chú của Thầy về dạng bài học sinh đã luyện** (`level_note`). Thầy chưa khai báo thì AI được dặn không tự cho rằng học sinh đã luyện dạng nào. | Bản 1.0 yêu cầu "mức quen thuộc phải căn cứ phạm vi giáo viên cung cấp". App đã có sẵn dữ liệu này. |
| 5 | **Nhãn gốc trong đề** ("Câu 3 (TH).") được tách ra lưu riêng (R13). Nhãn này **không gửi cho AI**, để AI không bị neo theo. | Bảng soát hiện "nhãn gốc: TH" để Thầy đối chiếu. |
| 6 | **Duyệt gắn với phiên bản đề:** mỗi ý duyệt lưu kèm mã băm nội dung câu. Sửa đề (chữ, phương án, ý, hình, dữ liệu chung) thì mức cũ thành "bản đề cũ" (viền đứt) và **không ghi vào file** nữa. Kết quả AI cũ cũng hết hiệu lực, nên lần bấm sau AI chỉ phân tích lại những câu đã sửa. | R15 / T17. |
| 7 | **Lời giải AI** chỉ gửi kèm tối đa 700 ký tự, có ghi "chưa được giáo viên xác minh". | Tránh để độ dài lời giải kéo mức lên (bản 1.0, mục 4). |
| 8 | **Chống chỉ dẫn lẫn trong đề:** nội dung đề được bọc trong thẻ `<de>…</de>`; thẻ đóng lẫn trong đề bị vô hiệu. | T15. |

## 3. Điều chỉnh vì app chạy cho một người dùng

| Bản 1.0 | Trong app |
|---|---|
| Tài khoản, quyền duyệt | Không có tài khoản. "Duyệt" là thao tác Thầy bấm trong hộp thoại Azota. **Không đường nào để kết quả AI tự ghi vào ô duyệt** (`q.levels`). |
| Kho yêu cầu cần đạt (YCCĐ) đã phê duyệt | Chưa có kho, nên **không gán mã YCCĐ** (không bịa). Phạm vi chỉ phân biệt *trong* / *ngoài* phạm vi đã học. Azota cần YCCĐ khi lập ma trận: Thầy chọn ngay trong Azota (nút "Áp dụng nhanh"). |
| Lịch sử mọi lần phân tích | Chỉ giữ **lần AI phân tích gần nhất**. Mức Thầy đã duyệt không bao giờ bị ghi đè. |
| Duyệt hàng loạt | **Thầy chốt (01/11/2026): duyệt cả đề một lần.** Nút **✓ Duyệt tất cả theo AI** chỉ duyệt các ý có đề xuất AI hợp lệ (đúng bản đề hiện tại, mức khác null) mà Thầy **chưa** duyệt; mức Thầy đã chọn tay giữ nguyên; ý thiếu dữ liệu / AI lỗi để trống và được liệt kê. Có **↶ Hoàn tác** (mất hiệu lực khi Thầy sửa tay sau đó). Vẫn là thao tác của Thầy: AI không tự ghi vào `q.levels`. Vì chưa kiểm định, sau khi duyệt hết nên tick **Chỉ hiện câu cần xem** (ý chưa duyệt, AI ghi "cần xem" / "thiếu dữ liệu" / "AI lỗi", mức khác nhãn gốc trong đề). Ý đã duyệt mà AI ghi "cần xem" vẫn giữ cờ mờ. |
| Tự luận nhiều phần | Phiên bản này xếp **1 mức cho cả câu tự luận**. Azota chỉ nhận mức theo câu, và đề 2025 không có phần tự luận. |

## 4. Ghi vào đề Azota

| Trong app | Ghi vào file | Ghi chú |
|---|---|---|
| B (Biết) | `(NB)` | |
| H (Hiểu) | `(TH)` | |
| VD (Vận dụng) | `(VD)` | |
| VDC (Vận dụng cao) | `(VD)` | Azota chỉ có 3 mức (theo Công văn 7991). App vẫn giữ VDC. |

- **Cú pháp** theo ví dụ của Azota: `**Câu 1 (NB).** Nội dung…`, in đậm cả cụm.
- **Chỉ ghi mức Thầy đã duyệt** cho đúng bản đề hiện tại. Đề xuất AI chưa duyệt không bao giờ được ghi vào file.
- **Câu Đúng–Sai:** Azota nói ghi được mức cho từng ý, nhưng chưa công bố cú pháp. Vì vậy mặc định **không ghi**. Có tuỳ chọn ghi thử dạng `a) (NB) …`; nên thử trước với một đề nhỏ trên Azota.
- **Bộ soát `azota_check.py` trong skill de-azota** hiện chỉ nhận dòng `Câu n.`. Muốn soát file có nhãn mức thì sửa regex `QST` thành `^\s*Câu\s*(\d+)\s*(?:\((?:NB|TH|VD|VDC)\))?\s*[.:]\s*(.*)$`.

## 5. Hợp đồng dữ liệu

```
Question.level_ai = {ruleset:"1.1", hash, model, at, solution:"ai_chua_xac_minh"|"khong_co",
                     status (nặng nhất trong các ý), items:[
  {item:"chung"|"a".."d", level:"B"|"H"|"VD"|"VDC"|null,
   status:"proposed"|"needs_review"|"insufficient_data"|"loi",
   cho_san, decisions[], high_order[], competencies["NTVL"|"THTN"|"VDKTKN"],
   context, out_of_scope, rationale, alternative, issues[]}]}
Question.levels   = {"chung"|"a".."d": {level, hash}}   ← CHỈ giao diện ghi, khi Thầy bấm
Document.level_note = "ghi chú dạng bài đã luyện"
```

Các mã NTVL / THTN / VDKTKN là **mã nội bộ**, không phải mã do Bộ ban hành. Năng lực VDKTKN khác với mức VD.

## 6. Kiểm thử

- **Xét mọi câu như nhau** (Thầy chốt 26/12/2026): ví dụ, minh hoạ, câu luyện tập đều được phân loại, kể cả ví dụ nằm trong phần lý thuyết. Đoạn lý thuyết thuần thì bỏ (`azota_export.kind_for_level`).
- **Một lần trục trặc không làm mất cả lượt** (26/12/2026): lỗi chỉ thuộc về một phần đề thì riêng phần đó đi đường khác rồi được hỏi lại với khối nhỏ hơn; giao diện gắn ngay phần đã xong (`/api/ai/levels/stream`); bấm lại chỉ gọi các câu còn thiếu. Khóa Claude trả theo khuôn JSON bắt buộc (`_khuon`).
- **Offline** (`test_muc_do.py`, nằm trong `chay_kiem_tra.py`): kiểm tra đầu ra AI (mục 7.3), từng ý Đúng–Sai, T12, T14, T15, T16, T17, T18, hỏi lại khi AI sai, ghi `Câu n (NB).`, VDC → (VD), tự chuyển sang khóa Gemini khi 9Router hết lượt.
- **Với AI thật** (`python kiem_tra_muc_do.py [--lan N] [--model …]`): bộ cố định `test_data/muc_do/tinh_huong.json` gồm T01, T03–T13, T15, T19 (17 ý). Đo ngày 01/11/2026:

| Model | Kết quả | Thời gian |
|---|---|---|
| `ag/gemini-3.8-flash-low` (9Router) | 3 lượt × 17 ý → **51/51** | ≈ 12 s/lượt |
| `gemini-3.5-flash` (khóa Gemini trực tiếp) | 1 lượt → **17/17** | 33 s |
| `claude-sonnet-5-6` (khóa Claude, 26/12/2026) | mức suy nghĩ `low` 2 lượt → **34/34**; `medium` 2 lượt → **34/34**. Chọn `low` (`EFFORT_CLAUDE`) vì rẻ hơn | ≈ 20–29 s/lượt |

Tài liệu thật 140 câu (Bài 16) bằng khóa Claude: 111 giây, khoảng 0,9 USD, đủ 140 câu có kết quả hợp lệ (11 câu phải hỏi lại sau khi thêm khuôn JSON).

Đây là **kỳ vọng thiết kế, chưa phải nhãn chuyên gia**. Kết quả này cho thấy AI không mắc 2 lỗi "ráp công thức thành VD" và "kể chuyện nâng mức" trên bộ thử. Nó **chưa** cho biết độ chính xác trên đề thật.
- **Còn phải làm:** kiểm định trên 300–500 câu/ý có nhãn độc lập của 2 giáo viên (bản 1.0, Giai đoạn E). Thống kê riêng 4 kiểu lỗi: ráp công thức bị gán VD; có thí nghiệm bị gán cao; VD bị đẩy lên VDC; VDC bị hạ vì ít phép tính.

## 7. Sửa quy tắc / đổi model

1. Sửa `SYSTEM_PROMPT` hoặc phần kiểm tra trong `core/muc_do.py`. Đổi quy tắc thì **tăng `RULESET_VERSION`**: các đề xuất cũ tự hết hiệu lực, mức Thầy đã duyệt vẫn giữ.
2. Chạy `python kiem_tra_muc_do.py --lan 3`. Không được thấp hơn số đo ở mục 6.
3. Chạy `python chay_kiem_tra.py`: tất cả phải ĐẠT.
4. **Không** sửa đề mẫu trong `tinh_huong.json`, để số đo các lần so được với nhau. Muốn thêm ca mới thì thêm vào cuối file.
