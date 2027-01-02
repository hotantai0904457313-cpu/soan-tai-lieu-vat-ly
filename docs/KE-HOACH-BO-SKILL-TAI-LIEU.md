# Kế hoạch: bộ skill + chức năng app soạn TÀI LIỆU BÀI TẬP – ĐỀ CƯƠNG kiểu trung tâm

> Lập 24/12/2026. Thầy đã duyệt kế hoạch cùng ngày. **Mỗi sản phẩm đưa ra phải dừng chờ Thầy duyệt và chốt rồi mới làm tiếp.**
> Mỗi giai đoạn làm ở một phiên riêng (quy ước tiết kiệm token).
>
> **(25–26/12/2026, làm xong, CHƯA DUYỆT) Việc phát sinh: đổi form cả chuyên đề Word (`tl_doi_form.py`) + PDF liên kết với app, nhập vào là có đề, AI không đọc lại — mục 15.**
>
> **✅ CẢ 5 GIAI ĐOẠN ĐÃ XONG VÀ ĐÃ DUYỆT (25/12/2026).** Việc còn treo: chạy VPT thật trên bộ đề ôn, in giấy, thử skill trên claude.ai; tuỳ chọn thêm nút trong app cho GĐ 4 và GĐ 5.
>
> **✅ GĐ 5 (SKILL `tong-hop-de-on`: NHIỀU PDF → BỘ ĐỀ ÔN) — THẦY DUYỆT 25/12/2026** (theo báo cáo, giữ các lựa chọn đề nghị). Đã làm gì, đã kiểm / CHƯA kiểm, các điểm đã chốt: `docs/GD5-TONG-HOP-DE-ON.md`. Bộ đề thử `docs/mau-tai-lieu/mau-de-on/` chỉ có trên máy Thầy, không lên kho (đề của người khác, kho công khai).
>
> **✅ GĐ 4 (WORD CÓ SẴN, GIỮ NGUYÊN MATHTYPE) — THẦY DUYỆT 25/12/2026** (theo báo cáo, giữ cả 6 lựa chọn ở mục 14.5). Đưa đề Word có sẵn → Bản gốc + Bản HS + Bản GV + PDF Bản HS, không cần VPT. File mẫu ở `docs/mau-tai-lieu/mau-word-mathtype/` (chỉ có trên máy Thầy, không lên kho). Đã làm gì, đã kiểm / CHƯA kiểm: **mục 14**.
>
> **✅ GĐ 3 (BỘ SKILL) — THẦY DUYỆT 25/12/2026, theo cả 5 lựa chọn đề nghị ở mục 13.4** (duyệt theo báo cáo; các mục ở 13.3 vẫn CHƯA kiểm). Hai skill mới `tai-lieu-bai-tap` + `tai-lieu-bai-tap-cong-cu` nằm ở `vatly-app/skill/`, zip để tải lên ở `skill/_xuat/`. Thầy tự tải zip lên claude.ai; đã commit `f886e71` (chưa push). Đã làm gì, đã kiểm / CHƯA kiểm: **mục 13**. GĐ 4 và GĐ 5 chỉ bắt đầu khi Thầy giao, mỗi giai đoạn một phiên mới.
>
> **✅ GĐ 2 (APP) — THẦY DUYỆT 24/12/2026 (khuya)** (duyệt theo báo cáo; các mục ở 12.5 Thầy CHƯA tự thử — vẫn treo). Việc kế: GĐ 3 (skill), phiên mới; việc giao diện app chạy ở phiên riêng "giao-dien-app". Đã làm gì, cách dùng, đã kiểm / CHƯA kiểm: **mục 12**. Thầy trả lời 4 điểm treo đầu phiên: giữ kiểu `Câu 1 (NB).`; chỉ 4 mức nhận thức; **trắc nghiệm 0 dòng kẻ**; **số câu căn cứ tài liệu gốc** (giữ số đang có). Chưa commit. Việc kế chỉ bắt đầu khi Thầy duyệt GĐ 2: GĐ 3 (skill) — phiên mới.
>
> **✅ GĐ 1 — THẦY DUYỆT 24/12/2026 (đêm)**, sau khi xem bản mẫu và chỉnh 2 điểm (dòng kẻ giãn 1,15 như Word; đề / phương án / dòng kẻ không cần cùng trang — xem đầu mục 11). Thầy duyệt bộ dàn trang + tách bản; các điểm ở mục 10.1 và 11.5 Thầy CHƯA trả lời riêng → đang giữ như bản mẫu, hỏi lại khi làm GĐ 2. Vẫn CHƯA kiểm: VPT thật trên file thử, in giấy (mục 11.4). Chưa commit. **Việc kế: GĐ 2 (app) ở phiên mới** — danh sách việc ở mục 11.6.
>
> **(Ghi lúc chờ duyệt) GĐ 1 XONG PHẦN MÃ (24/12/2026 đêm).** Gói `vatly-app/tai_lieu/` dựng được bản gốc 2-trong-1 và tách Bản HS / Bản GV; 3 file Word mẫu + file thử VPT + ảnh xem thử ở `docs/mau-tai-lieu/mau-word/`. Chi tiết, cách dùng, điều đã kiểm / CHƯA kiểm và các điểm chờ Thầy quyết: **mục 11**. Hai yêu cầu thêm của Thầy (mức độ trên từng câu; skill tổng hợp bộ đề ôn từ nhiều PDF = GĐ 5): **mục 10**. CHƯA làm GĐ 2 (app), chưa viết skill, chưa commit. Việc kế tiếp chỉ bắt đầu khi Thầy duyệt GĐ 1.
>
> **Tiến độ GĐ 0 (24/12/2026):** đã dựng 3 phương án mẫu A4 (mỗi phương án có Bản HS + Bản GV) trên canvas Claude Design
> "Mẫu tài liệu bài tập – đề cương (Thầy Hồ Tấn Tài)" — https://claude.ai/artifact/U8vjY2i9j2FxG5MdWXLjEM
> (slug `dbc21087-b241-4756-b1e1-ce884b1bafe6`; đã gắn bộ nhận diện vào `project/ds/htt/`). **ĐANG CHỜ THẦY CHỌN phương án A / B / C**
> và chốt 3 điểm ở mục 9. Chưa làm GĐ 1.
> Mẫu chỉ dùng thứ Word dựng lại được (kẻ, nền, bảng, 2 cột, tab dẫn chấm; không bo góc).
>
> **Thầy góp ý trên bản mẫu (24/12/2026) — đã sửa vào cả 3 phương án (bản 2), là yêu cầu cố định cho bộ máy dàn trang:**
> 1. Tài liệu thường mở đầu bằng **phần LÝ THUYẾT**; ví dụ có thể **lồng ngay trong lý thuyết** (ví dụ lồng cũng có dòng chấm ở Bản HS / lời giải ở Bản GV). Sau đó mới tới phần BÀI TẬP chia theo Dạng.
> 2. **Lề:** trái và phải 1 cm; trên và dưới hẹp hết mức — mẫu đặt 0,5 cm (dưới mức này đa số máy in cắt chữ).
> 3. Dòng định danh ghi **"Lớp lý Thầy Tài"** (đầu trang và chân trang), không ghi "Thầy Hồ Tấn Tài".
> 4. **Khoảng cách giữa hai câu: 1 mm.**
> 4b. **Đầu trang gọn:** chỉ logo + "Lớp lý Thầy Tài" + hình minh hoạ theo khối + tên môn/lớp ("Vật lí 11"); tiêu đề chủ đề nằm ở thân bài. KHÔNG ghi dòng "Chương …", KHÔNG ghi dòng "Vật lí THPT · Zalo …" (Zalo chỉ ở chân trang).
> 5. Ở bố cục hai cột, dòng chấm được phép chảy sang cột kế (như Word); đề bài của một câu thì giữ liền khối.
>
> **Thầy CHỐT PHƯƠNG ÁN A (một cột) — 24/12/2026.** Còn lại: Thầy muốn đổi **kiểu chữ + phong cách phần đầu trang**, giữ nguyên nội dung.
> 4 kiểu đầu trang thử lần đầu (`Dau-1…4`: Bahnschrift / Segoe UI / Palatino / Be Vietnam Pro) ĐÃ BỎ — Thầy gửi ảnh mẫu riêng và yêu cầu "học cách thiết kế này, dựng 3 header cho 3 khối, tuỳ chọn khi soạn tài liệu".
> **✅ GĐ 0 XONG — Thầy DUYỆT ĐẦU TRANG 24/12/2026 (tối).** Mẫu chốt = phương án A một cột + đầu trang thu gọn theo khối dưới đây. Việc kế tiếp: GĐ 1 (phiên mới, chỉ làm khi Thầy giao). Chưa đo "đề 40 câu: mẫu cũ X trang → mẫu mới Y trang" — đo ở GĐ 1 khi có bộ dàn trang. Hai trang B, C còn trên canvas (đầu trang cũ) chỉ để tham khảo.
> **Đầu trang theo KHỐI (24/12/2026 tối) — ĐÃ DUYỆT.** Thầy chốt phạm vi: **đầu trang CHỈ là dải trên cùng** = logo + "Lớp lý Thầy Tài" (Cambria đậm nghiêng) + hình minh hoạ + "VẬT LÍ nn" (Cambria đậm, giãn chữ) + kẻ navy bên dưới. **Thầy nhắc lần 2: THU GỌN HẾT MỨC, thu nhỏ cả logo lẫn hình trang trí** → bản hiện tại: logo rộng 29px (7,7 mm), hình cao 28px (7,4 mm), tên lớp 18px (13,5pt), "VẬT LÍ nn" 12px (9pt) — Thầy nhắc lần 4: chữ cũng thu nhỏ cho vừa với ảnh (trước đó 22px / 15px) —, kẻ 1,5px; **cả dải cao ~32px ≈ 8,5 mm** (bản đầu 68px ≈ 18 mm). **Thầy nhắc lần 3: hình trang trí đặt SÁT chữ "VẬT LÍ nn"** → bố cục: logo + tên lớp bên trái · khoảng trống · hình + "VẬT LÍ nn" dồn phải, cách nhau 8px. **Tên chủ đề và dòng Họ tên / Lớp thuộc phần THÂN**, không nằm trong đầu trang.
> Hình minh hoạ từng khối (vẽ vectơ, màu bộ nhận diện): khối 10 tên lửa bay theo quỹ đạo · khối 11 lăng kính tán sắc · khối 12 hạt nhân + quỹ đạo êlectron. Bản lưu: `docs/mau-tai-lieu/dau-trang/khoi-10|11|12.svg` + `ve_hinh.py` (script vẽ); trên canvas là asset `/_blob/d2bd6613…` (10), `/_blob/747e7afd…` (11), `/_blob/9bcc2c94…` (12).
> Trên canvas: 3 dải `Dau-K10 / Dau-K11 / Dau-K12` (794×60, cột phải hàng A); hai trang A (`Main`, `A-GV`) đã dùng đầu trang mới, có nút **Tweaks → Đầu trang → khoi (10/11/12)** để đổi khối. Version canvas `1798124401-ca7a`.
> Đã kiểm (ảnh chụp dựng trên máy, CHƯA mở canvas thật): 3 dải không tràn (60/60 px), trang A với cả 3 khối không tràn (dư 63px ≈ hơn 2 dòng chấm), ảnh xám in đen trắng vẫn rõ. Cambria có sẵn trong Windows/Office, đủ dấu tiếng Việt.
> Việc cho GĐ 1/2: `Document.grade` (10/11/12) → tự chọn đầu trang, có ô chọn tay trong hộp thoại Xuất tài liệu; Word cần PNG (python-docx không nhận SVG) → kết xuất SVG ra PNG ≥ 300 dpi một lần, lưu trong gói `tai_lieu/`.
> Phông KHÔNG dùng được vì thiếu chữ Việt (Ơ, Ư, Ầ, Ề, Ộ, Ớ, Ủ…): Arial Black, Impact, Georgia, Trebuchet, Segoe Script/Print, Gabriola.
> Mặc định mang sang GĐ 1 (Thầy chưa yêu cầu đổi): dòng chấm cao 6,9 mm, logo chìm đậm 7 %, không trang bìa.
> Nguồn mẫu đã duyệt để GĐ 1 lấy đúng kích thước: `docs/mau-tai-lieu/gen.py` + `gen2.py` + `gen4.py` (script sinh trang A; `gen4.py` chứa đầu trang đã duyệt: `CAO_HINH, RONG_LOGO, CO_TEN, CO_MON = 28, 29, 18, 12` px, 1px = 0,75pt), `docs/mau-tai-lieu/dau-trang/` (3 hình SVG + `ve_hinh.py`), ảnh `xem-thu-trang-A-khoi-11.png`.
>
> **Thầy yêu cầu THÊM (24/12/2026, lúc đang làm GĐ 1) — nguyên văn:** "thêm nữa hoàn thiện chức năng nhận diện mức độ năng lực vật lý trong từng câu; và bản GV và HS đều có; hoàn thiện skill tổng hợp đề/BT chủ đề từ nhiều nguồn PDF để xây dựng lại bộ đề ôn của riêng mình mà các câu hỏi không trùng lặp có sự phân hoá mức độ từ nhận biết – thông hiểu – vận dụng – vận dụng cao".
> Tôi hiểu thành 2 việc (chi tiết ở mục 10): (1) **mức độ NB / TH / VD / VDC in trên từng câu, ở CẢ Bản HS lẫn Bản GV** → làm ngay trong bộ dàn trang GĐ 1; ô mức độ trên thẻ câu của editor → GĐ 2. (2) **skill tổng hợp bộ đề ôn từ nhiều PDF, không trùng câu, phân hoá 4 mức** → giai đoạn riêng (GĐ 5), làm sau khi Thầy duyệt GĐ 1.
>
> Số đo trang 1 của bản 2 (Times New Roman 12pt, dòng chấm cao 6,9 mm, có phần lý thuyết + Ví dụ lồng): A chứa thêm 4 câu · B chứa thêm 7 câu · C chứa thêm 6 câu.

## 1. Thầy đã chốt (24/12/2026)

| Câu hỏi | Thầy chọn |
|---|---|
| "Số dòng lời giải" là gì | **Dòng chấm cho học sinh tự ghi.** Mỗi câu một số N riêng; N = 0 là bỏ. Bản giáo viên: đúng chỗ đó in lời giải |
| Nguồn nội dung | Cả ba: file Word có sẵn (giữ MathType/Equation) · đề đã nhập trong app · Claude soạn mới |
| Chỉnh ở đâu | **Trong app web**: ô "số dòng" trên mỗi thẻ câu + **đặt số dòng đồng loạt**, không phải chọn từng câu |
| Mẫu trình bày | Mẫu cũ thô, lề xấu, tốn giấy → **dựng lại bộ mới bằng Claude Design**. Logo và khẩu hiệu giữ nguyên |

## 2. Sản phẩm cuối cùng Thầy cầm trên tay

Từ một đề (bất kỳ nguồn nào), ra **ba file Word**:

1. **Bản gốc 2-trong-1** — mỗi câu có cả lời giải lẫn dòng chấm. Thầy chạy VPT/AIOMT **một lần** trên file này.
2. **Bản học sinh** — không lời giải, không đáp án; dưới mỗi câu có N dòng chấm.
3. **Bản giáo viên** — có lời giải, không dòng chấm.

Bản 2 và 3 được **tách tự động từ bản 1 sau khi đã chạy VPT** (chỉ xoá nguyên đoạn, không đụng công thức) → không phải chuyển công thức hai lần.

Mọi trang có **logo in chìm** giữa trang (nằm trong header của Word nên tự lặp ở mọi trang, in ra và lưu PDF đều còn).

## 3. Kiến trúc: một bộ máy dàn trang, ba cửa vào

```
 File Word có sẵn ──(quét, giữ nguyên MathType)──┐
 Đề trong app (JSON, công thức $…$) ─────────────┼──► BỘ MÁY DÀN TRANG ──► Bản gốc ──VPT──► tách ──► Bản HS + Bản GV
 Claude soạn mới (JSON, công thức $…$) ──────────┘     (tai_lieu/)
```

- **Bộ máy dàn trang** là một gói Python thuần (python-docx + Pillow), đặt trong repo app: `vatly-app/tai_lieu/`. Không gọi AI. Có bộ test riêng, thêm vào `chay_kiem_tra.py`.
- **App** gọi thẳng gói này (như `core/azota_export.py`).
- **Skill** dùng đúng gói này: lệnh `python dong_goi_skill.py` chép gói sang thư mục skill và nén zip; có test so hai bản giống nhau từng byte → không bao giờ có hai bộ quy tắc lệch nhau.
- Công thức dạng `$…$` đi qua `prepare_word_math` sẵn có (mục 15.10, 15.11 của CLAUDE.md) — không viết lại quy tắc công thức.

### Cách đánh dấu để tách bản

| Thành phần | Kiểu đoạn (style) trong Word | Bản HS | Bản GV |
|---|---|---|---|
| Lời giải, đáp án, dấu `*` | `TL-LoiGiai` | xoá | giữ |
| Dòng chấm | `TL-DongCham` | giữ | xoá |
| Bảng đáp án nhanh cuối tài liệu | `TL-BangDapAn` | xoá | giữ |

Dòng chấm = một đoạn chỉ có tab dẫn chấm tới lề phải, cao cố định (vừa chữ viết tay) → đổi lề hay cỡ giấy không vỡ.

**Rủi ro phải kiểm trước (GĐ 1):** VPT/AIOMT có giữ nguyên kiểu đoạn sau khi chuyển công thức không. Kiểm bằng cặp file Thầy đã có (bản app xuất + bản đã chạy VPT). Nếu VPT làm mất kiểu đoạn → đổi sang đánh dấu bằng dấu trang (bookmark) đầu–cuối mỗi khối.

## 4. Bộ skill (3 phần)

| Skill | Vai trò | Ghi chú |
|---|---|---|
| **`tai-lieu-bai-tap`** (mới) | Điều phối. Kích hoạt khi Thầy nói "soạn tài liệu / đề cương / phiếu bài tập chương X", "dựng lại file này theo mẫu tài liệu". Xác định nguồn → lập `tai-lieu.json` (tiêu đề, tóm tắt lý thuyết, dạng bài, ví dụ, bài tập theo 4 mức, lời giải, số dòng) → gọi công cụ dựng → soát → giao 3 file | Soạn mới: phối hợp `physics-edu-vn`, `soan-de-tu-notebooklm`; lời giải kiểm lại bằng Python như các skill đó đang làm |
| **`tai-lieu-bai-tap-cong-cu`** (mới) | Kho script: `tl_dung.py` (JSON → Word) · `tl_tu_word.py` (quét Word nguồn, chép nguyên khối XML của công thức + hình, cách làm của `de-azota`) · `tl_tach_ban.py` (tách HS/GV, đổi số dòng trên file đã có) · `tl_soat.py` (soát) | Là bản chép tự động của `vatly-app/tai_lieu/` |
| **`design-system-thay-tai`** (cập nhật) | Thêm đặc tả chế độ TÀI LIỆU bản mới: lề, thang chữ, logo chìm, khối lời giải, dòng chấm, thẻ ví dụ, tiêu đề dạng bài | Skill này là bản đồng bộ từ claude.ai → tôi xuất file zip, Thầy tải lên thay bản cũ (như đã làm với `de-azota` v2) |

`lam-slide-va-tai-lieu` sửa một dòng: phiếu bài tập / đề cương chuyển sang `tai-lieu-bai-tap`. Skill đó còn ghi "THPT chuyên Hùng Vương" trong khi design system ghi "THPT Hà Huy Tập" → thống nhất luôn ở GĐ 0.

## 5. Chức năng trong app (nơi Thầy chỉnh)

- **Mỗi thẻ câu:** ô nhỏ "✎ N dòng" (nút − / +, gõ số; 0 = không có dòng). Chưa đặt → theo mặc định của loại câu.
- **Thanh "Dòng chấm" đặt đồng loạt** (trên đầu editor):
  - Đặt theo loại: Trắc nghiệm / Đúng–Sai / Trả lời ngắn / Tự luận / Ví dụ — mỗi loại một số.
  - "Áp cho tất cả" · "Chỉ câu chưa đặt" · "Xoá hết dòng".
  - **"Tự ước theo lời giải"**: câu đã có lời giải thì N ≈ số dòng lời giải × hệ số chữ viết tay (không gọi AI).
- **Lời giải:** thêm / sửa / xoá từng câu đã có sẵn trong editor; thêm nút "Xoá lời giải cả đề" (có hỏi lại).
- **Nút "📘 Xuất tài liệu"** → hộp thoại: tiêu đề, dòng phụ (chương, lớp), logo chìm bật/tắt + độ đậm, trắc nghiệm 1 cột / 2 cột, có/không bảng đáp án nhanh, xuất Bản gốc / Bản HS / Bản GV.
- **Nút "✂ Tách bản HS / GV"**: chọn file Word đã chạy VPT → trả về 2 file.

Dữ liệu thêm: `Question.answer_lines` (số hoặc trống), `Document.answer_lines_default` (theo loại câu). Tài liệu cũ thiếu trường vẫn nạp được. Điểm cuối mới: `POST /api/export/tailieu/preview`, `/api/export/tailieu`, `/api/tailieu/tach-ban`.

## 6. Các giai đoạn

| GĐ | Việc | Xong khi |
|---|---|---|
| **0. Thiết kế (Claude Design)** | Dựng 2–3 phương án A4 trên canvas: trang đầu, trang trong, trang trắc nghiệm 2 cột, cặp Bản HS / Bản GV của cùng một trang; logo chìm ở 3 mức đậm; logo + khẩu hiệu giữ nguyên. Đề xuất lề hẹp, đầu trang lớn chỉ ở trang 1 (các trang sau một dòng mảnh), phương án A/B/C/D xếp 4–2–1 theo bề rộng | Thầy chọn một phương án. Có số đo "cùng một đề 40 câu: mẫu cũ X trang → mẫu mới Y trang". In thử đen trắng một trang vẫn đọc rõ chữ đè lên logo |
| **1. Bộ máy dàn trang + tách bản** — ✅ Thầy duyệt 24/12/2026 (mục 11) | `tai_lieu/` + test. Kiểm rủi ro VPT ở mục 3 | Test đạt; từ một đề JSON thật ra đủ 3 file; `soat_word.py` sạch; Bản HS không còn chữ nào của lời giải |
| **2. App** | Ô số dòng, thanh đặt đồng loạt, hộp thoại xuất, nút tách bản | Thử trên trình duyệt thật bằng một đề đã giải; Thầy chạy VPT trên bản gốc rồi tách bản |
| **3. Bộ skill** | 2 skill mới + cập nhật design system + `dong_goi_skill.py`. Đường "Claude soạn mới" | Giao một chủ đề → nhận 3 file đúng mẫu mà không mở app |
| **4. Nguồn Word giữ MathType** | `tl_tu_word.py`: quét đề Word, chép nguyên công thức và hình vào mẫu mới | 2–3 đề Word thật của Thầy: không mất công thức, không lệch hình; xuất được PDF Bản HS tự động (đường này không cần VPT) |
| **5. Skill tổng hợp bộ đề ôn từ nhiều PDF** (Thầy yêu cầu thêm 24/12/2026 — mục 10) | Nhiều PDF cùng chủ đề → kho câu → lọc trùng → gán mức độ → ma trận NB–TH–VD–VDC → giải → dàn trang bằng `tai_lieu/` | Từ 3–4 PDF thật của một chủ đề ra bộ đề ôn 3 file: không câu trùng, đủ 4 mức theo ma trận Thầy đặt, mỗi câu ghi được nguồn |

Thứ tự 2 trước 3 vì Thầy chọn chỉnh trong app; cả hai dùng chung bộ máy ở GĐ 1 nên đổi thứ tự được nếu Thầy muốn có skill trước.

## 7. Bộ soát tự động (bất biến của tài liệu)

1. Bản HS: 0 đoạn `TL-LoiGiai`, không còn "Chọn X", "Đáp án:", dấu `*`.
2. Số dòng chấm dưới mỗi câu = đúng N đã đặt (N = 0 → không có dòng nào).
3. Bản GV: mọi câu có lời giải trong bản gốc đều còn lời giải; 0 dòng chấm.
4. Logo chìm có ở mọi trang (mọi section của Word đều trỏ tới header có logo).
5. Thứ tự và số câu của 3 bản giống hệt nhau; số hình bằng nhau.
6. Công thức: thoả 12 bất biến B1–B12 đang có (`soat_word.py`).

## 8. Ngoài phạm vi / chưa làm

- Không tự chạy VPT/AIOMT (là add-in trong Word của Thầy).
- Không xuất PDF tự động cho đường công thức `$…$` (phải qua VPT trước) — Thầy "Lưu thành PDF" trong Word. Đường Word giữ MathType (GĐ 4) thì xuất PDF tự động được.
- Không đổi model AI, không sửa prompt.

## 9. Điểm Thầy quyết ở GĐ 0 (trên bản mẫu, không cần trả lời bây giờ)

- Dòng định danh trên tài liệu: thương hiệu cá nhân ("Thầy Hồ Tấn Tài – Vật lý", SĐT/Zalo) hay tên trường.
- Khổ dòng chấm (khoảng cách dòng cho chữ viết tay) và độ đậm logo chìm.
- Có trang bìa riêng không, hay vào bài ngay từ trang 1 để tiết kiệm giấy.

## 10. Yêu cầu thêm của Thầy (24/12/2026): mức độ trên từng câu + skill tổng hợp bộ đề ôn

### 10.1 Mức độ nhận thức in trên từng câu — có ở CẢ Bản HS lẫn Bản GV

- **GĐ 1 đã làm trong bộ dàn trang:** nhãn nhỏ màu xanh ngay sau số câu — `Câu 1 (NB).` … `Câu 11 (VDC).`; câu Đúng–Sai ghi theo từng ý `a) (NB) …`; cuối Bản GV có dòng "Mức độ: NB 3 · TH 6 · VD 4 · VDC 1 (đếm theo ý)". Mã in NB / TH / VD / VDC (app lưu B / H / VD / VDC).
- **Nguồn mức độ** = đúng dữ liệu của chức năng "AI nhận diện mức độ" đã có (`core/muc_do.py`, hộp thoại Xuất đề Azota). Mặc định CHỈ in mức Thầy đã duyệt và còn khớp bản đề (sửa đề → mức cũ không in nữa, như Azota). Tuỳ chọn `muc_do='ca_ai'` in cả đề xuất AI chưa duyệt; `'khong'` tắt hẳn.
- **Để lại cho GĐ 2 (app):** hiện mức độ + nút duyệt ngay trên thẻ câu của editor (hiện chỉ duyệt được trong hộp thoại Azota); nút "AI nhận diện mức độ" trong hộp thoại xuất tài liệu; ô chọn in / không in mức độ cho từng bản.
- **✅ Thầy đã trả lời (24/12/2026, đầu phiên GĐ 2):** (a) giữ kiểu in `Câu 1 (NB).` như bản mẫu; (b) Bản HS vẫn in mức độ; (c) "năng lực vật lí" = CHỈ 4 mức nhận thức, không in / không hiện riêng 3 thành phần năng lực (vẫn đọc được trong phần căn cứ ⓘ). Ghi chú cũ: (a) kiểu in `(NB)` sau số câu như bản mẫu hay kiểu khác (ký hiệu ●○, màu…); (b) Bản HS in mức độ — đang IN theo đúng lời Thầy; (c) "năng lực vật lí" tôi đang hiểu là 4 mức nhận thức. Nếu Thầy còn muốn cả 3 thành phần năng lực của CT 2018 (nhận thức vật lí · tìm hiểu thế giới tự nhiên · vận dụng kiến thức, kĩ năng) thì AI đã ghi thành phần này trong phần căn cứ, chỉ chưa in ra — cần Thầy nói rõ.

### 10.2 GĐ 5 (mới) — skill tổng hợp bộ đề ôn theo chủ đề từ NHIỀU nguồn PDF

Mục tiêu: Thầy đưa nhiều PDF (đề / bài tập cùng chủ đề) → nhận bộ đề ôn của riêng mình: **không câu trùng**, phân hoá NB → TH → VD → VDC, ra 3 file theo mẫu này. Phác luồng (dùng lại phần đã có, không viết lại):

1. **Đọc nguồn:** mỗi PDF qua Nhập đề của app (AI đọc + bộ quy tắc hình / câu ghép / ví dụ) → kho câu; mỗi câu ghi nguồn (file, trang, số câu gốc).
2. **Lọc trùng giữa các nguồn:** so chữ đã chuẩn hoá + số liệu + phương án (mở rộng `importer._same_question`). Trùng hẳn → giữ 1. Cùng dạng chỉ khác số liệu → gom thành "một dạng", giữ 1–2 câu / dạng. Ca nghi ngờ → đưa Thầy quyết, không tự bỏ.
3. **Gán mức độ:** `core/muc_do.py` (đã đo 51/51 trên bộ tình huống của Thầy), Thầy duyệt.
4. **Ma trận:** chủ đề con × dạng câu (TN / Đ-S / TLN / tự luận) × mức độ; Thầy đặt số câu mỗi ô hoặc tỉ lệ (vd 4-3-2-1). Chọn câu vào ô; ô thiếu thì BÁO thiếu — không tự bịa câu. Câu AI soạn mới chỉ khi Thầy cho phép và phải đánh dấu "soạn mới".
5. **Giải + kiểm đáp án** (Giải bài của app) → dàn trang bằng `tai_lieu/` → bản gốc, Bản HS, Bản GV (có mức độ từng câu).

Thầy cần chốt trước khi làm: làm trong app (thêm màn "kho câu") hay là skill cho Claude chạy ngoài app; có cho AI soạn câu mới bù ô thiếu không; ma trận mặc định; quan hệ với skill `soan-de-tu-notebooklm` đã có (nguồn là NotebookLM — có thể dùng chung bước lọc trùng + ma trận). Thứ tự đề xuất: GĐ 2 → GĐ 3 → GĐ 5; GĐ 4 độc lập.

## 11. GĐ 1 (✅ Thầy duyệt 24/12/2026) — đã làm gì, cách dùng, điều còn chờ Thầy quyết

> **Thầy chỉnh sau khi xem bản mẫu (24/12/2026 đêm) — ĐÃ SỬA, là yêu cầu cố định:** (1) dòng kẻ làm bài **không đặt cao cố định 6,9 mm nữa** mà là một dòng chữ 12 pt **giãn dòng 1,15 như Word** (đo trong Word: hai dòng kẻ cách nhau ~16,9 pt ≈ 5,9 mm); thân bài cũng 1,15 (trước 1,13); (2) **đề, phương án, dòng kẻ của một câu KHÔNG cần nằm cùng trang** → bỏ hết "giữ liền với đoạn sau" trong câu (`mau.GIU_LIEN_CAU = False`), chỉ tiêu đề mục / Dạng còn giữ liền. Bản mẫu sau khi đổi: Bản HS 3 → **2 trang**, Bản GV 2 trang, bản gốc 3 trang. Các con số "6,9 mm", "3 trang" và bảng số trang ở 11.3 bên dưới là số đo TRƯỚC khi đổi (chưa đo lại 2 đề 28 / 37 câu).

### 11.1 Gói `vatly-app/tai_lieu/` (Python thuần: python-docx + Pillow, KHÔNG gọi AI)

| File | Việc |
|---|---|
| `mau.py` | MỌI con số của mẫu đã duyệt (lề, màu, cỡ chữ, đầu / chân trang, logo chìm, dòng chấm 6,9 mm, tên kiểu đoạn `TL-*`, số dòng mặc định). Đổi mẫu = sửa file này |
| `noi_dung.py` | `lap_khoi(doc)`: `Document` của app → dãy khối (mục lớn I LÝ THUYẾT / II BÀI TẬP, Dạng, Phương pháp, câu, ví dụ). Loại câu, đáp án, mức độ lấy bằng chính quy tắc của Xuất đề Azota (Thầy chọn tay thắng AI, không đoán) |
| `khung.py` | Kiểu đoạn, đầu trang theo khối (bảng 4 ô: logo · "Lớp lý Thầy Tài" · hình khối · "VẬT LÍ nn"), logo chìm trong header (ảnh đã pha trắng 7 %, nằm sau chữ, có ở mọi trang), chân trang |
| `dung.py` | `dung_tai_lieu(doc, đường_ra, …)` → bản gốc 2-trong-1; `dung_bo_ba(doc, thư_mục)` → gốc + HS + GV |
| `tach.py` | `tach_ban(bản_gốc)` → Bản HS + Bản GV; `kiem_ban_goc(file)` soi file sau VPT; `giu_lien()` quy tắc giữ liền trang |
| `soat.py` | `soat_bo_ba(gốc, hs, gv)` — bất biến S1–S8 (mục 7) |
| `mau_thu.py`, `__main__.py` | Tài liệu mẫu + dòng lệnh |
| `tai_san/` | `logo.png`, `khoi-10/11/12.png` (1200×304, kết xuất từ SVG bằng `ket_xuat_hinh.py`) |
| `_app.py` | Cửa DUY NHẤT sang `core/` (công thức `prepare_word_math`, quy tắc Azota, hình, bảng Markdown) — gói không viết lại quy tắc nào của app |

Dòng lệnh (đứng ở `vatly-app/`, Python 3.14 của app):

```
python -m tai_lieu mau [thư mục]                 3 file Word mẫu
python -m tai_lieu thu-vpt [thư mục]             file NHỎ để chạy thử VPT
python -m tai_lieu kiem "<file>.docx"            soi file sau VPT: kiểu đoạn / dấu trang còn không
python -m tai_lieu tach "<file>.docx" [thư mục]  bản gốc (trước / sau VPT) → Bản HS + Bản GV
python -m tai_lieu soat "<gốc>" "<HS>" "<GV>"    soát bộ ba
```

### 11.2 Cách tách bản (đã cài đặt)

- **Chính:** theo TÊN kiểu đoạn (không theo mã kiểu — Word tiếng Việt từng đổi mã `BodyText` → `ThnVnban` nhưng giữ tên). Chỉ-HS: `TL-DongCham`, `TL-HoTen`, `TL-ODapAn`. Chỉ-GV: `TL-LoiGiai`, `TL-BangDapAn`, `TL-NhanGV`.
- **Dự phòng:** mỗi đoạn chỉ-HS / chỉ-GV còn được bọc một dấu trang ẩn `_TLH_nnnn` / `_TLG_nnnn`. Mất kiểu đoạn → tách theo dấu trang. Mất cả hai → `kiem` báo "thiếu N đoạn" và KHÔNG tách (không cho ra bản sai im lặng).
- **Bản GV tự tô đáp án** lúc tách (đọc từ dòng "Đáp án: …" của chính bản gốc → Thầy sửa đáp án trong Word rồi mới tách thì tô theo bản đã sửa): gạch chân chữ cái phương án đúng; ô ☐ Đ ☐ S đổi thành Đúng / Sai.
- Tên file ra tự bỏ đuôi `_MathType_…` của VPT và " - Bản gốc".

### 11.3 Đã kiểm

- `test_tai_lieu.py` **118 ca** (sau lần chỉnh dòng kẻ; lúc chạy cả bộ là 116) (dựng → tách → đọc ngược: lề, đầu / chân trang, logo chìm, kiểu đoạn, số dòng chấm đúng N kể cả N = 0, mức độ ở cả hai bản, HS không còn chữ nào của lời giải, GV không còn dòng chấm, `$` đủ cặp, đổi mã kiểu, mất kiểu đoạn → dấu trang, mất cả hai → báo thiếu, sửa đáp án trong Word rồi tách, hình + bảng Markdown, bộ soát bắt được lỗi cố ý). Đã thêm vào `chay_kiem_tra.py` — chạy cả bộ 24/12/2026 đêm: **21/21 đạt** (431 s).
- **Mở bằng Word thật** (qua COM, không gọi AI) cả 3 file mẫu + file thử VPT, xuất PDF: Bản HS 3 trang, Bản GV 2 trang, bản gốc 3 trang; bước dòng chấm đo được 19,5–19,9 pt ≈ 6,9 mm; tiêu đề cách mép trên 43 pt (= lề 5 mm + dải đầu trang ~8,5 mm). Ảnh trang: `docs/mau-tai-lieu/mau-word/xem-thu-*.png`.
- `soat_word.py` trên bản gốc: SẠCH.
- **Rủi ro VPT — mới có bằng chứng GIÁN TIẾP:** soi 22 cặp file (trước ↔ `_MathType_…` sau VPT) có sẵn trong Downloads của Thầy: 21/22 cặp giữ nguyên dãy kiểu đoạn; cặp còn lại chỉ đổi MÃ kiểu (tên giữ) → bộ tách vẫn chạy. Dấu trang giữ nguyên số lượng.
- **Số trang** (cùng một đề, đọc từ PDF mẫu bằng lớp chữ, lời giải lấy độ dài thật từ lịch sử AI; đếm bằng Word):

| Đề | Bản | Xuất Word hiện tại | Mẫu mới |
|---|---|---|---|
| 28 câu | học sinh (không dòng chấm) | 5 trang | 4 trang |
| 28 câu | đáp án / Bản GV | 7 trang | 6 trang |
| 28 câu | Bản HS có dòng chấm mặc định (60 dòng) | — | 5 trang |
| 37 câu | học sinh (không dòng chấm) | 7 trang | 6 trang |
| 37 câu | đáp án / Bản GV | 9 trang | 8 trang |
| 37 câu | Bản HS có dòng chấm mặc định (78 dòng) | — | 8 trang |

### 11.4 CHƯA kiểm — cần Thầy

1. **Chạy VPT thật trên file của gói mới.** Mở `docs/mau-tai-lieu/mau-word/Thu VPT - tai lieu bai tap - Bản gốc.docx` bằng Word → chạy VPT như mọi khi → lưu → `python -m tai_lieu kiem "<file VPT vừa tạo>"` rồi `python -m tai_lieu tach "<file đó>"`. Cần xem: kết luận `[kieu]` hay `[dau_trang]`; công thức trong dòng phương án (xếp bằng tab), trong ý Đúng–Sai, trong khối lời giải có thanh dọc có chuyển đủ không; đơn vị có ô đen không.
2. **In giấy / in đen trắng** một trang: logo chìm 7 % có vướng chữ không, nét chấm có đủ rõ để viết không.
3. Trước khi qua VPT, công thức còn ở dạng `$…$` nên dài hơn lúc đã chuyển → vài dòng phương án trông bị tràn / xuống dòng. Bề rộng được ước theo công thức ĐÃ chuyển (như Xuất đề Azota); phải nhìn lại sau VPT mới kết luận được.
4. Chưa thử trên một đề thật do Thầy nhập + giải trong app (bảng `documents` đang trống) — mới thử trên tài liệu mẫu và 2 đề đọc từ PDF mẫu.

**Phát hiện ngoài phạm vi GĐ 1 (✅ đã sửa 25/12/2026 cùng hai lỗi công thức nhặt được ở GĐ 5):** quy tắc công thức L1 (`../CLAUDE.md` mục 15.11) còn sót một ca — biên độ A đứng sau số mũ CÓ dấu cách bị hiểu là ampe: `$a_{max} = \omega^2 A$` → `\omega^2\mathrm{A}`, `$F = m\omega^2 A$` cũng vậy (viết liền `\omega^2A` thì đúng; `\omega^2 A^2` và `\omega^2 x` đúng). Tài liệu mẫu đang viết liền để tránh. Sửa thì làm ở `core/latex_normalize.py` + thêm ca vào `test_cong_thuc_gdpt.py`.

### 11.5 Điểm tôi tự chọn — chờ Thầy duyệt / đổi

| Điểm | Đang làm | Đổi ở đâu |
|---|---|---|
| Đánh số câu | **✅ Thầy chốt 24/12/2026: căn cứ tài liệu gốc** — in đúng số câu / số ví dụ đang có trong tài liệu (`'giu'`), câu thiếu số mới dùng số thứ tự. Số lặp giữa các phần → bảng đáp án ghi theo từng phần. (Bản GĐ 1: liền mạch cả tài liệu) | `mau.DANH_SO_MAC_DINH`; `danh_so='theo_phan'` / `'lien_tuc'` |
| Số dòng chấm mặc định | **✅ Thầy chốt 24/12/2026: TN 0** · Đ-S 3 · TLN 2 · tự luận 5 · ví dụ 3 (bản GĐ 1: TN 2) | `mau.SO_DONG_MAC_DINH`; cả tài liệu: `doc.answer_lines_default`; từng câu: `q.answer_lines` |
| Dòng chấm | Nét chấm là VIỀN của đoạn (tự co theo lề, không lệch khi đổi phông), không phải dãy dấu chấm gõ tay. Khổ dòng: giãn 1,15 (Thầy chốt) | `khung.vien_dong_cham`; `mau.DONG_CHAM_GIAN`, hoặc đặt `mau.DONG_CHAM_MM` để ép đúng số mm |
| Câu trả lời ngắn | Dòng "Đáp án:" + 4 ô (như phiếu 4 ô) rồi mới tới dòng chấm | `mau.SO_O_DAP_AN` |
| Câu Đúng–Sai | 4 dòng chữ, cuối dòng "☐ Đ ☐ S" (không kẻ bảng — bất biến B4) | `dung.cac_y` |
| Bản GV | Mỗi câu: "Đáp án: X. Lời giải. …" trong khối có thanh xanh; cuối tài liệu có BẢNG ĐÁP ÁN + dòng đếm mức độ | `bang_dap_an=False` |
| Mức độ | Chỉ in mức Thầy đã duyệt | `muc_do='ca_ai' / 'khong'` |
| Giữ liền trang | KHÔNG giữ liền trong câu (Thầy chốt): đề, phương án, dòng kẻ, lời giải ngắt trang tự do | `mau.GIU_LIEN_CAU`, `tach.giu_lien` |
| `Question.answer_lines` | ✅ GĐ 2 đã thêm vào `core/document_model.py` (cùng `Document.answer_lines_default`) | mục 12 |

### 11.6 Việc của GĐ 2 (chỉ làm khi Thầy duyệt GĐ 1)

Thêm `answer_lines` + `answer_lines_default` vào model; ô số dòng + ô mức độ trên thẻ câu; hộp thoại "Xuất tài liệu" (khối, tiêu đề, số dòng mặc định, in mức độ, bản nào); 3 điểm cuối `POST /api/export/tailieu/preview`, `/api/export/tailieu`, `/api/tailieu/tach-ban` gọi thẳng `tai_lieu.dung_bo_ba` / `tach_ban`; nút "Tách bản" nhận file Word đã chạy VPT.

## 12. GĐ 2 (✅ Thầy duyệt 24/12/2026) — tài liệu bài tập TRONG APP: đã làm gì, cách dùng, điều chưa kiểm

### 12.1 Thầy trả lời đầu phiên (24/12/2026) — đã áp vào mã

| Điểm | Thầy chọn | Áp ở đâu |
|---|---|---|
| Kiểu in mức độ | Giữ `Câu 1 (NB).`, Đúng–Sai theo ý `a) (NB)`; in ở cả Bản HS lẫn Bản GV | không đổi |
| "Năng lực vật lí" | Chỉ 4 mức NB – TH – VD – VDC | thẻ câu chỉ có 4 nút; thành phần năng lực vẫn đọc được ở căn cứ ⓘ |
| Số dòng kẻ mặc định | **TN 0** · Đ-S 3 · TLN 2 · tự luận 5 · ví dụ 3 | `mau.SO_DONG_MAC_DINH` |
| Đánh số câu | Lúc đầu chọn "từ 1 ở mỗi phần", ngay sau đó Thầy sửa: **"căn cứ chính vào tài liệu gốc"** → in đúng số câu / số ví dụ đang có trong editor; câu thiếu số mới dùng số thứ tự | `mau.DANH_SO_MAC_DINH = 'giu'`; hai cách còn lại chọn trong hộp thoại Xuất tài liệu (không nhớ giữa các lần xuất) |

Hệ quả trong bộ dàn trang: số câu lặp lại giữa các phần (đề 4 phần đều bắt đầu từ Câu 1) → **bảng đáp án cuối Bản GV ghi theo từng phần** ("Phần I:", "Dạng 2:" rồi mới tới dãy đáp án); số không lặp thì vẫn một dãy như bản mẫu. Tài liệu mẫu (`mau_thu.py`) nay tự đánh số 1…11 nên 3 file mẫu ở `docs/mau-tai-lieu/mau-word/` không đổi.

### 12.2 Đã làm

| File | Việc |
|---|---|
| `core/document_model.py` | `Question.answer_lines` (0…40, `None` = theo mặc định loại câu) + `Document.answer_lines_default` (`{mcq, tf, short, essay, vi_du}`); `clean_answer_lines*` lọc giá trị lạ; tài liệu cũ thiếu trường vẫn nạp được |
| `tai_lieu/noi_dung.py` | `so_dong_mac_dinh(doc, so_dong)` (mẫu ← mặc định của tài liệu ← tham số); `_so_goc` + `'giu'` cho cả ví dụ; `Cau.phan` (tên gọn của phần), `Cau.lv` / `Cau.nhan_goc` (thông tin mức độ cho app); **`xem_truoc(doc)`** — bảng xem trước không ghi file |
| `tai_lieu/dung.py` | Bảng đáp án ghi theo phần khi số câu lặp; báo cáo có `danh_so` |
| `app.py` | `POST /api/export/tailieu/preview` · `POST /api/export/tailieu` (dựng bộ ba trong thư mục tạm → `soat_bo_ba` → giao các bản Thầy tick vào `data/exports` + chép Downloads / OneDrive như Xuất Word; trả JSON có tên file, kết quả soát, ghi chú) · `POST /api/tailieu/tach-ban` (nhận .docx, trả kết luận `kiem_ban_goc` + 2 file; file lạ → 400 kèm kết luận `mat`, không cho ra bản sai) · `GET /api/tailieu/tai/<tên>` |
| `templates/index.html`, `static/app.js`, `static/style.css` | Thanh **"📘 Tài liệu bài tập"** dưới thanh định dạng của editor (thu gọn được, nhớ trên máy) · dòng **✎ số dòng + 🎯 mức độ** trên từng thẻ câu · hộp thoại **📘 Xuất tài liệu** · hộp thoại **✂ Tách bản HS / GV** · mục "📘 Xuất tài liệu bài tập" trong menu ▼ Đáp án |
| `test_tai_lieu_app.py` (mới, 60 ca) | Bộ thứ 22 của `chay_kiem_tra.py`: model, mặc định Thầy chốt, bảng đáp án theo phần, xem trước, 3 điểm cuối (thư mục + cài đặt tạm, không đụng Downloads), khớp id / hàm giữa index.html và app.js |

### 12.3 Cách dùng trong app (Ctrl+F5 một lần để nạp `app.js` mới)

1. **Số dòng kẻ từng câu:** dưới mỗi thẻ câu có `✎ − [N] + dòng kẻ`. Ô viền đứt, chữ xám = đang theo mặc định của loại câu; gõ số / bấm ± = đặt riêng (chữ đậm xanh), `↺ mặc định` để bỏ. `≈ n` = số dòng ước theo lời giải (bấm để dùng).
2. **Đặt đồng loạt** (hàng thứ hai của thanh Tài liệu bài tập): 5 ô TN / Đ–S / TLN / Tự luận / Ví dụ là mặc định CỦA TÀI LIỆU NÀY — đổi số là mọi câu chưa đặt riêng đổi theo. "Áp cho mọi câu" = bỏ hết số đặt riêng · "Tự ước theo lời giải" (không gọi AI; bỏ qua loại câu đang đặt 0 dòng) · "Xoá hết dòng" · "🗑 Xoá lời giải cả đề" (có hỏi lại).
3. **Mức độ từng câu:** 4 nút `NB TH VD VDC` ngay trên thẻ (Đúng–Sai: mỗi ý một bộ nút). Nền xanh đậm = Thầy đã duyệt (bấm lại để bỏ); viền đứt = AI đề xuất; "đề đã sửa — duyệt lại" = mức duyệt cho bản đề cũ, không in nữa. `🧠 AI nhận diện` → `✓ Theo AI` từng câu hoặc `✓ Duyệt theo AI (n ý)` cả đề + `↶ Hoàn tác`; `ⓘ` mở căn cứ AI. Cùng một dữ liệu với hộp thoại Xuất đề Azota (duyệt ở đâu cũng thấy ở chỗ kia).
4. **📘 Xuất tài liệu:** tiêu đề, khối (hình đầu trang), cách đánh số, in mức độ (đã duyệt / cả đề xuất AI / không in), logo chìm, bảng đáp án, chọn bản (gốc / HS / GV). Kết quả hiện ngay trong hộp thoại: nút tải từng bản, nơi đã lưu, kết luận bộ soát.
5. **✂ Tách bản HS / GV:** kéo thả file "… - Bản gốc.docx" đã chạy VPT → kết luận (kiểu đoạn còn nguyên / nhờ dấu trang / thiếu N đoạn / không phải bản gốc), số công thức MathType còn lại, 2 nút tải.

### 12.4 Đã kiểm

- `test_tai_lieu_app.py` **60/60** (chạy lại sau chỉnh cuối của `app.js`), `test_tai_lieu.py` **118/118**; `python chay_kiem_tra.py`: **22/22 bộ đạt** (431 s, gồm `test_digital_regression.py`).
- **Trình duyệt thật** (khung trình duyệt của app Claude, Flask đã restart) với tài liệu mẫu 11 câu + 1 ví dụ đã có lời giải, lưu vào Thư viện rồi mở lại: bấm + / gõ số / ↺ trên thẻ câu; đổi mặc định theo loại; Tự ước, Áp cho mọi câu, Xoá hết dòng; duyệt / bỏ duyệt mức độ (băm khớp máy chủ), sửa đề → cờ "duyệt lại"; Lưu → mở lại còn đủ số dòng + mặc định; hộp thoại Xuất → 3 file + "bộ soát sạch"; Tách bản từ bản gốc vừa xuất; file Word lạ và file hỏng bị từ chối có lời báo. Không lỗi JS.
- **Một lượt AI thật** cho "🧠 AI nhận diện" (11 câu, 72 s hôm nay): thẻ câu hiện đề xuất viền đứt, `✓ Theo AI`, `ⓘ` căn cứ, Duyệt theo AI 7 ý, Hoàn tác.
- Đọc ngược file xuất với "từ 1 ở mỗi phần": nhãn câu đúng, bảng đáp án có "Dạng 1:", "Dạng 2:".
- **Đề thật qua đúng luồng của Thầy** (`test_data/model_bench/de_chu_28cau.pdf`): Nhập đề bằng AI (21 s, 18 + 4 + 6 câu) → Giải toàn đề (30 s, 28/28 lời giải) → xem trước: 28 câu, 24 dòng kẻ (trắc nghiệm 0 dòng), đáp án 27/28 (Câu 4 Phần II lời giải AI không chốt Đúng/Sai → để trống, không đoán), số câu giữ như đề: Câu 1…18 / 1…4 / 1…6 → Xuất qua app 5,4 s, bộ soát sạch, hình 2/2. Đọc ngược 3 file Word: bảng đáp án Bản GV ghi "Phần I:", "Phần II:", "Phần III:"; `kiem_ban_goc` = còn nguyên kiểu đoạn; `soat_word.py` trên bản gốc: SẠCH. Mức độ: 0/40 ý (chưa duyệt nên không in — đúng thiết kế). File thử + bản PDF thử trong kho đề đã xoá.
- Đã dọn: tài liệu thử trong Thư viện, các file "[THỬ GĐ2]…" ở Downloads và `data/exports`.

### 12.5 CHƯA kiểm — cần Thầy (vẫn treo sau khi duyệt)

1. **Thầy tự bấm trên trình duyệt của Thầy** (Ctrl+F5 một lần): thanh "Tài liệu bài tập" dưới thanh công cụ, ô số dòng + mức độ trên thẻ câu, hộp thoại 📘 Xuất tài liệu, ✂ Tách bản. Tôi mới bấm trong khung trình duyệt của app Claude, chưa xem trên màn hình 14,5" của Thầy.
2. **VPT thật:** xuất "… - Bản gốc.docx" → chạy VPT trong Word → kéo vào ✂ Tách bản → xem kết luận (mong đợi "còn nguyên kiểu đoạn") và mở 2 bản. Đây vẫn là điểm treo từ GĐ 1 (mới có bằng chứng gián tiếp 21/22 cặp file cũ giữ kiểu đoạn).
3. **In giấy** Bản HS của một đề thật: độ giãn dòng kẻ, chỗ viết, logo chìm.
4. **Đếm trang bằng Word** cho đề thật xuất từ app (GĐ 1 đã đo bằng đề 28 / 37 câu dựng tay; lần này chưa mở Word đếm lại).
5. Đề thật có **ví dụ, câu ghép, hình ở phương án** nhập từ app rồi xuất tài liệu (đề thử 28 câu không có ba thứ này; tài liệu mẫu có ví dụ).
6. Bấm **nút ⬇ tải file** và **kéo-thả file thật** vào hộp Tách bản bằng chuột (tôi thử bằng lời gọi HTTP + gán file bằng mã, không phải thao tác chuột thật).
7. Mức độ in trên Bản HS / GV của một đề Thầy đã duyệt đủ mức (mới thử trên tài liệu mẫu 11 câu).

**Yêu cầu mới của Thầy (24/12/2026, trong lúc làm GĐ 2) — CHƯA làm, là việc riêng:** khảo sát cách các trang web giáo dục / phần mềm hỗ trợ dạy học sắp xếp bố cục và chức năng để thao tác dễ, không rối; cải thiện phần thị giác, nút bấm, biểu tượng của app qua Claude Design phối hợp Canva. Làm ở phiên riêng sau khi Thầy duyệt GĐ 2 (đụng cùng 3 file `index.html` / `app.js` / `style.css` nên không làm song song). Lưu ý cho phiên đó: connector Canva đang cần Thầy cấp quyền lại (lệnh `/mcp`).

### 12.6 Lệch so với mô tả ở mục 5 (để Thầy biết)

- Không có nút riêng "Chỉ câu chưa đặt": 5 ô mặc định đã tự áp cho mọi câu chưa đặt riêng.
- Hộp thoại xuất chưa có "độ đậm logo" và "trắc nghiệm 1 cột / 2 cột" (mẫu đã chốt một cột, logo 7 %); chỉ có bật / tắt logo.
- Chưa có ô "in / không in mức độ cho TỪNG bản" (Thầy chốt cả hai bản đều in).
- Xuất không tự tải 3 file về trình duyệt (trình duyệt hay chặn tải nhiều file) — file đã nằm sẵn ở Downloads, hộp thoại có nút tải từng bản.

## 13. GĐ 3 (✅ Thầy duyệt 25/12/2026) — BỘ SKILL

### 13.1 Đã làm

| File | Việc |
|---|---|
| `skill/tai-lieu-bai-tap/SKILL.md` | Skill điều phối: xác định nguồn → dàn bài (DỪNG) → `tai-lieu.json` → kiểm + trình mức độ (DỪNG) → dựng 3 file → soát → giao → tách lại sau VPT. Có định dạng JSON |
| `skill/tai-lieu-bai-tap-cong-cu/` | `SKILL.md` + `scripts/`: `tl_dung.py` (JSON → 3 file; nhận cả JSON tài liệu của app), `tl_tach_ban.py` (tách, soi, liệt kê câu, đổi số dòng), `tl_soat.py`, `tl_nap.py` (tìm bộ máy). Script chỉ gọi `tai_lieu/` + `core/`, không chứa quy tắc trình bày hay công thức |
| `tai_lieu/doi_dong.py` (mới) | `ds_cau`, `doi_dong`: thêm / bớt dòng kẻ trên file Word đã có, kể cả sau VPT; chưa nối vào app |
| `dong_goi_skill.py` (mới) | Chép 31 file bộ máy vào zip (nguyên từng byte, có băm) → `skill/_xuat/`. `--cap-nhat`: thêm zip `design-system-thay-tai` (đặc tả mẫu, số đo điền thẳng từ `mau.py`) và `lam-slide-va-tai-lieu` (một dòng chuyển hướng), vá trên bản sao |
| `test_tai_lieu.py` phần F, G | +28 ca: đổi số dòng, bản zip giống app từng byte, chạy ở thư mục không có app, 8 loại JSON sai bị chặn |

`tl_tu_word.py` (Word giữ MathType) ghi ở mục 4 thuộc GĐ 4 nên chưa làm; SKILL.md dặn Claude nói rõ là chưa làm được.

### 13.2 Đã kiểm

- **Đề thật** `test_data/model_bench/de_chu_28cau.pdf` (18 + 4 + 6 câu; có 2 đồ thị, 1 bảng số liệu, 1 nhóm câu ghép): chép thành JSON, giải cả 28 câu, các đáp số tính toán kiểm bằng Python, dựng 3 file: bộ soát SẠCH, `soat_word.py` bản gốc SẠCH. Mở bằng Word thật: Bản HS 4 trang, Bản GV 5 trang (công thức còn dạng `$…$`). File ở `data/exports/thu-skill-gd3/` (bản này in mức độ **đề xuất**, chưa ai duyệt).
- Bản zip chạy ở thư mục không có app, bằng Python 3.12 không có PyMuPDF: cùng đề trên, SẠCH.
- `test_tai_lieu.py` 146/146; đủ 22 bộ của `chay_kiem_tra.py`: **22/22 đạt** (213 s, chạy song song theo làn, không qua chính lệnh `python chay_kiem_tra.py`).

### 13.3 CHƯA kiểm

1. Chưa cài skill thật, nên chưa biết câu nói nào của Thầy làm nó tự kích hoạt; chưa chạy trên claude.ai.
2. Chưa đi trọn đường "giao một chủ đề → soạn mới", vì đường này phải dừng chờ Thầy duyệt dàn bài và mức độ. Mới thử đường đề có sẵn.
3. VPT thật vẫn treo từ GĐ 1; đổi số dòng mới thử trên bản chưa qua VPT.

### 13.4 ✅ Thầy chốt 25/12/2026: "Duyệt theo đề nghị" — cả 5 điểm theo cột "Thầy chốt"

| # | Điểm | Thầy chốt | Cách khác (không chọn) |
|---|---|---|---|
| 1 | Cài ở đâu | Thầy tải zip lên claude.ai như `de-azota`: dùng được cả trên web lẫn trên máy; đổi mẫu thì đóng gói và tải lại | Chỉ cài trên máy, ở `~/.claude/skills` (thư mục này tự sao lưu) |
| 2 | Mức độ khi Claude soạn | Trình bảng, Thầy duyệt rồi mới in | In luôn mức Claude đề xuất, Thầy sửa sau |
| 3 | Thầy chỉ đưa tên chủ đề | Claude hỏi số câu từng loại và tỉ lệ mức độ, trình dàn bài | Thầy cho một khung mặc định, Claude dựng luôn |
| 4 | Máy có app | Dùng thẳng bộ máy của app, zip chỉ dùng ở nơi không có app | Luôn dùng bản trong zip |
| 5 | Tên trường trong `lam-slide-va-tai-lieu` | Để nguyên: skill này ghi "THPT chuyên Hùng Vương", design system ghi "THPT Hà Huy Tập" | Sửa cho thống nhất. Tài liệu bài tập không in tên trường nên không bị ảnh hưởng |

## 14. GĐ 4 (✅ THẦY DUYỆT 25/12/2026) — FILE WORD CÓ SẴN, GIỮ NGUYÊN MATHTYPE / EQUATION

**Nói gọn:** đưa một đề Word có sẵn → ra Bản gốc, Bản HS, Bản GV theo mẫu của Thầy và PDF Bản HS. Công thức và hình chép nguyên khối, vẫn nhấp đúp sửa được bằng MathType, không qua LaTeX, không cần VPT. File của Thầy chỉ đọc.

### 14.1 Đã làm

| File | Việc |
|---|---|
| `tai_lieu/doc_word.py` | Đọc file Word thành từng dòng theo đúng thứ tự: đánh số tự động, chữ đậm / nghiêng / gạch chân, bảng phương án, bảng Đúng–Sai (kể cả gộp chung với bảng số liệu), khung chữ, trường |
| `tai_lieu/kho_word.py` | Cất từng công thức / hình / bảng thành một ký tự đại diện; khi ghi thì chép lại cả khối XML kèm ảnh xem trước và đối tượng nhúng, mã quan hệ mới. "Dấu vân tay" từng khối để đối chiếu |
| `tai_lieu/quet_word.py` | Nhận phần, câu, phương án, ý, lời giải, đáp án, mức độ, ví dụ, lý thuyết, câu ghép, phần đáp án cuối file, hình trôi (quy tắc W1–W8 ở đầu file). Luật nhận "Câu n", tên phần, ví dụ, câu ghép, đáp án trong lời giải gọi qua `_app.py`, không viết bản thứ hai |
| `tai_lieu/tu_word.py` | `dung_tu_word()`: quét → dựng bằng chính `lap_khoi` + `dung_tai_lieu` với cây bút `ButWord` → tách bản → soát → PDF |
| `tai_lieu/xuat_pdf.py` | Word thật chạy ẩn trong tiến trình con có thời hạn 180 s. Không có Word / pywin32: báo rồi bỏ qua, không lỗi |
| `tai_lieu/soat.py` | Thêm `soat_giu_nguyen` S9–S11: từng công thức, từng hình của file nguồn đối chiếu với cả ba bản (đủ, đúng câu, đúng thứ tự), chữ không mất, ruột file Bản HS không còn công thức của lời giải |
| `dung.py`, `noi_dung.py`, `tach.py`, `doi_dong.py` | Mở vài chỗ nối cho cây bút khác. Đường `$…$` của app và skill giữ nguyên kết quả |
| `skill/…-cong-cu/scripts/tl_tu_word.py` + hai `SKILL.md` + `dong_goi_skill.py` | Lệnh cho skill: `--xem` (in bảng câu trước) rồi dựng; phần bổ sung `bo-sung.json`. Zip mới ở `skill/_xuat/` |
| `test_tai_lieu.py` phần H | +48 ca: đề giả lập đủ kiểu, 5 ca cố tình phá để chắc bộ soát bắt được lỗi, 6 đề thật |

### 14.2 Cách dùng

```powershell
& "$HOME\AppData\Local\Python\pythoncore-3.14-64\python.exe" -m tai_lieu tu-word "<đề>.docx" "<thư mục ra>"
```

Nhiều tuỳ chọn hơn (tiêu đề, khối, số dòng kẻ, thêm đáp án, mức độ Thầy duyệt) dùng `tl_tu_word.py`, hướng dẫn ở đầu file. Trong app chưa có nút cho đường này.

### 14.3 Đã kiểm

- **25 đề Word thật** (từ `uploads/originals` và Downloads của Thầy; làm trên bản sao): 0–820 công thức mỗi đề, tổng hơn 3.500. Bộ soát SẠCH cả 25.
- **Hỏi Word thật** (chạy ẩn): đề `01b4f1e1` 14/14 và đề số 7 127/127 công thức vẫn là đối tượng `Equation.DSMT4`; Bản HS đề số 7 còn 67 (60 công thức của lời giải đã ra khỏi file). Dữ liệu MathType giống file nguồn từng byte.
- Xem ảnh trang của 15 đề, mỗi đề 1–4 trang. Nhờ vậy sửa được: bảng Đúng–Sai gộp trong bảng số liệu, phương án tràn dòng, ô Đ/S tràn lề, hình neo ở câu bên cạnh (đề số 7 Câu 5, `34f9` Câu 18, `f40d` Câu 2, `13d5` Câu 9).
- `test_tai_lieu.py` 194/194; `chay_kiem_tra.py` 24/24 đạt (463 s). Sau khi ghép GĐ 5: 196/196 và 25/25.
- Kiểm lại độc lập ở phiên giao việc: dựng lại 6 đề thật, so băm từng đối tượng công thức với file nguồn ở cả ba bản: không mất, không dư. Hình thiếu duy nhất là ảnh phiếu tô đáp án, bỏ có chủ đích (điểm 5 mục 14.5). Bản đã đóng gói cũng chạy sạch ở thư mục không có app.
- Mẫu để Thầy xem: `docs/mau-tai-lieu/mau-word-mathtype/` — ba đề: "Ôn tập Momen lực…" (MathType), "ÔN TẬP HK1… ĐỀ SỐ 7" (MathType, có lời giải), "KIỂM TRA THƯỜNG XUYÊN" (Equation, có bảng số liệu).

### 14.4 CHƯA kiểm

1. Chưa in giấy; chưa tự tay nhấp đúp mở một công thức bằng MathType trong file mới.
2. Chưa thử skill trên claude.ai (đã tải lên hay chưa: xem `CLAUDE.md` mục 16).
3. Hình chỉ được gắn câu theo vị trí và chữ của đề ("như hình vẽ", "đồ thị bên"). Đề đặt hình lạ vẫn có thể lệch: câu nào nhắc hình mà không có hình thì script báo `!`, nhưng hình gắn dư vào một câu không nhắc hình thì không báo.
4. File `.doc` cũ: script từ chối, nhờ Thầy lưu thành `.docx`.

### 14.5 Điểm tôi tự chọn — Thầy duyệt giữ cột "Đang làm" (25/12/2026)

| # | Điểm | Đang làm | Cách khác |
|---|---|---|---|
| 1 | Hình trôi bên phải của đề gốc | Đưa xuống dưới đề, căn giữa, giữ đúng cỡ | Giữ nổi bên phải: đỡ tốn chỗ nhưng dễ chạy lệch khi Thầy sửa file |
| 2 | Nhãn nguồn ở đầu câu, vd `(ID: 434940)`, `[0:123]` | Giữ như file gốc; `--bo-nhan` để bỏ | Luôn bỏ |
| 3 | Mức độ in sẵn trong file, vd `Câu 5 (TH)` | Không in, vì mức độ phải do Thầy duyệt; `--muc-do-goc` khi Thầy xác nhận | Coi mức in sẵn là đã duyệt |
| 4 | Lời giải ở cuối file không khớp câu nào | In riêng ở cuối Bản GV, có báo | Bỏ, chỉ báo |
| 5 | Phiếu tô đáp án, khung "Sở GD… Họ tên…" của đề gốc | Bỏ, có liệt kê | Giữ |
| 6 | Dùng ở đâu | Skill và lệnh; app chưa có nút | Thêm nút "Dựng từ Word có sẵn" trong app (phiên riêng) |

### 14.6 Thấy trong lúc làm, không sửa (ngoài phạm vi)

- Đường `$…$` hiện có: ý a)–d) dài vừa kín một dòng thì ô □ Đ □ S bị đẩy ra ngoài lề phải. Đường Word có sẵn đã chừa chỗ; đường cũ chưa đổi vì đó là mẫu Thầy đã duyệt.
- `prepare_word_math` (đường `$…$`): `$\Delta t = 1,5$ s $= 1,5T$` ra thừa một cặp `$$` ở cuối; `$2A\left(…\right)$` thành 2 ampe. Đã tái hiện lại, CHƯA sửa.
- Phần chung của GĐ 5 đã ghép, lỗi hình đứng của `tl_dung.py` đã sửa: `docs/GD5-TONG-HOP-DE-ON.md` mục 6.

---

## 15. ĐỔI FORM CẢ CHUYÊN ĐỀ + LIÊN KẾT PDF ↔ APP (25/12/2026, chiều – tối) — CHƯA DUYỆT

### 15.1 Việc phát sinh

Thầy đưa `CHƯƠNG 3_HS.docx` (119 trang, MathType) và bảo: xuất PDF trang 1–28 theo form Lớp lý Thầy Tài (đầu trang, khẩu ngữ, màu), không đổi nội dung, gọn trang được càng tốt. Bản đã giao: `CHƯƠNG 3_HS - Bài 16 (Lớp lý Thầy Tài).pdf` cùng thư mục, **21 trang**, dựng bằng script viết riêng cho file này. Trong lúc làm Thầy dặn ba điều, từ nay là quy tắc:

1. **Số dòng kẻ của từng câu giữ đúng bản gốc** (Thầy đã ước lượng theo độ dài bài giải).
2. **Phải soát hình lệch / rớt xuống chân trang.**
3. Rút kinh nghiệm vào skill để lần sau nhanh và tốt hơn; và **PDF đã đổi form phải liên kết với app** (mục 15.6).

### 15.2 Đã làm (phần đổi form)

- `tai_lieu/doi_form.py` (quy tắc F1–F6 ở đầu file), `tai_lieu/soat_form.py`, lệnh `python -m tai_lieu doi-form`, script `skill/tai-lieu-bai-tap-cong-cu/scripts/tl_doi_form.py`, mục "Đường đổi form" trong `skill/tai-lieu-bai-tap/SKILL.md`, dòng mới ở bảng 15.4 của `CLAUDE.md`.
- Cách chạy: Word chạy ẩn đánh dấu đúng dải trang và in bản gốc ra PDF → đếm dòng kẻ từng cụm trên PDF gốc → đọc từng khối Word thành "hạt" (ký tự, tab, khối công thức, hình) → nhận loại khối (tên bài, mục La Mã, DẠNG / PHẦN, đề mục vẽ bằng khung chữ, khung một ô "Minh họa n", câu, phương án, ý, bảng Đúng–Sai, ô "Đáp án", bảng lý thuyết, hình nổi) → ghi lại bằng kiểu đoạn `TL-*` → Word xuất PDF → soát.
- Bộ soát: nội dung từng ký tự + băm từng công thức / hình, đúng thứ tự (bỏ gì phải khai lí do); trên PDF: hình rớt chân trang, chạm đầu trang, lấn lề, đè chữ, đè hình khác (lỗi); dòng kẻ bị hình cắt ngắn, tiêu đề lẻ cuối trang (lời nhắc).

### 15.3 Đã kiểm

- `test_tai_lieu.py` 230/230 (phần I mới, 28 ca: nội dung không mất, số dòng kẻ theo bản in gốc, chỗ chừa trắng thành dòng kẻ, giữ tên "Minh họa", nhãn phương án sai của file gốc được giữ và báo, không tự thêm hàng chấm, hình nổi buộc liền đoạn, MathType giống từng byte, bộ soát bắt được mất công thức / mất chữ / hình rớt chân trang / hình đè chữ, không có Word thì báo rõ phần chưa soát).
- File thật trang 1–28: 90 giây, 28 → **22 trang**, 216 dòng kẻ, bộ soát sạch, hai lời nhắc đúng (Câu 17 và Câu 21 phần trắc nghiệm ghi sai nhãn phương án). Đã xem ảnh trang 2–5, 8–9, 19–22 của các lượt chạy.

### 15.4 CHƯA đạt / CHƯA kiểm

- Bản tự động 22 trang, bản làm tay 21 trang (bản tay thu thêm vài hình, ép vài dòng). Trang 2 bản tự động còn trống khoảng 1/5 trang.
- Thử nhanh hai chương khác (bản sao): `7. CHƯƠNG 4 (HS)` trang 1–14 ra 7 trang, bộ soát sạch, nhưng không đoán được khối lớp (thêm `--khoi`); `1. Chuong I_VL11` trang 1–12: lỗi hình đè nhau đã vá ngày 26/12 (mục 15.7).
- Chưa thử: file hai cột, trang ngang, khung chữ nhiều tầng, `.doc`.
- Thầy đồng ý ngày 26/12/2026: commit, đẩy GitHub, cập nhật skill `tai-lieu-bai-tap` và `tai-lieu-bai-tap-cong-cu` 1.3.0 lên claude.ai (`tong-hop-de-on` không đổi, giữ 1.1.0).

### 15.5 Lỗi có sẵn trong CHƯƠNG 3_HS trang 1–28 (đã giữ nguyên, đã báo Thầy một phần)

"trắc nhiệm" ở tiêu đề PHẦN I / II / III · Câu 17 phương án đầu ghi "B." · Câu 21 phương án thứ ba ghi "B." · Minh họa 20 "đătj" · BÀI TOÁN "qz" · PHẦN II Câu 2 "đúng sau", Câu 7 "sau là đây", "Điện thích", Câu 9 `q₁ = −2.10⁸ C` (thiếu dấu trừ ở số mũ) · Câu 14 "hat", "không khi" · Câu 36 "giảm nêu" · Câu 60 "trị trí", "Vi trí" · "hắng số" · thiếu Minh họa 9, thiếu ý b) ở Minh họa 3, thiếu Câu 4 PHẦN III.

### 15.6 Liên kết PDF ↔ app ("bản đọc sẵn") — XONG 26/12/2026, CHƯA DUYỆT

Yêu cầu của Thầy: PDF vừa đổi form, khi gửi vào app cho AI giải, app không phải đọc lại nội dung.

**Cách chạy.** Lúc tạo PDF, bộ máy đọc file Word theo mẫu (kiểu đoạn `TL-*`) thành từng câu rồi đính nội dung đó vào chính file PDF (tệp đính kèm `vatly-doc-san.json`, vài chục KB, trang in không đổi) và cất thêm một bản ở `data/doc_san/`. App nhập PDF thấy bản đọc sẵn thì dựng đề ngay, hình cắt từ PDF, không gọi AI; AI chỉ còn phải giải. PDF đã sửa, ghép, cắt trang thì bản đọc sẵn không khớp chữ trên trang nữa → bỏ, đọc bằng AI như cũ và báo lí do.

| File | Vai trò |
|---|---|
| `tai_lieu/cong_thuc.py` | MathType (MTEF 3, 5) và Equation → LaTeX, quy tắc C1–C6 ở đầu file |
| `tai_lieu/doc_san.py` | Word theo mẫu → từng câu; định vị hình; ghi / đọc PDF; dựng `Document`. Quy tắc D1–D6 ở đầu file |
| `app.py` `_nhap_doc_san` | Xem bản đọc sẵn TRƯỚC khi cắt trang (PDF con mất phần đính kèm); lỗi gì cũng quay về đường AI |
| `skill/…-cong-cu/scripts/tl_doc_san.py` | Đính cho cặp Word + PDF có sẵn; `--xem` để biết PDF đã liên kết chưa |

`doi_form()` và `dung_tu_word()` (PDF Bản HS) tự đính. Định vị hình: Word in một bản nháp trong đó mỗi hình là một ô màu mang mã riêng, chạy song song với lần xuất PDF thật.

**Đo trên PDF 21 trang đã giao (140 câu, 386 công thức, 47 hình):** nhập vào app 3,0 giây, 0 lượt AI; 569 công thức hiện trên màn hình không lỗi; ảnh in 21 trang giống hệt trước khi đính.

**Đủ 26 bộ kiểm tra đạt (26/12/2026).**

**Đã kiểm:** 4.161 công thức MathType so với chính MathType: không ca nào khác nghĩa (95 % giống từng ký tự, phần còn lại là cách viết khác hoặc chữ Việt mà bản của ta đúng hơn); 1.516 Equation so với Pandoc: 9 ca lệch, đều cùng nghĩa. `test_doc_san.py` (76 ca). Bốn tài liệu thật (Bài 16 bản tay và bản tự động, Chương I, Chương 4): đọc bằng mắt toàn bộ 140 câu của Bài 16, 72 câu của Chương 4, 35 câu của Chương I. Giải thử ba câu bằng AI thật.

**Giới hạn:** phải có file Word theo mẫu (PDF lấy ở nơi khác vẫn đọc bằng AI). Công thức dán dạng ẢNH trong Word (vd Câu 45) vẫn là ảnh, app để `[hình 1]`… tại chỗ và gửi ảnh cho AI. Thầy tự "Lưu thành PDF" từ Word (vd Bản HS sau VPT) thì chưa có phần đính kèm: chạy `tl_doc_san.py`. Nút PDF→Word của app chưa dùng bản đọc sẵn.

### 15.7 Vá phần đổi form (26/12/2026)

- **Nội dung đọc từ file gốc**, bản Word lưu lại chỉ để biết chỗ cắt trang: Word tự đổi kiểu chữ trong Equation khi lưu (công thức ở Minh họa 11 từng bị in đậm oan). Số tự động đếm tiếp từ các trang trước dải.
- **Chỗ dày hình:** một đoạn nhiều hình nổi, hoặc hình trên chưa hết đã tới hình dưới → xếp thành một hàng dưới đoạn chữ. Chương I trang 1–12: 11 chỗ đè nhau → 0, 12 trang → 9 trang. Khung vẽ rỗng, khung dán lặp, biểu tượng nằm chung với hình khác thì bỏ và liệt kê.
- Câu con `2.1`, `4.1` sau dòng kẻ của "Ví dụ 02" (số có 0 đứng đầu) nay đúng kiểu câu hỏi và phương án.
- Số tự động đặt ở kiểu đoạn (Heading, List Number…) nay được giữ; trước đây chỉ giữ số đặt ngay trong đoạn.
- Word chạy ẩn thỉnh thoảng treo (gặp thật một lần): quá hạn thì tắt đúng Word do lệnh mở, thử lại một lần (`xuat_pdf.goi_word`). Vài Word cùng mở thì Windows có khi từ chối: nghỉ rồi mở lại (`MO_WORD`); trước đó app báo oan "máy không có Word" và hình không vào được bản đọc sẵn.
- Bài 16 dựng lại: 22 trang, giống bản trước từng điểm ảnh trừ đúng chỗ công thức in đậm oan.

**Còn lại:** Chương I báo "số cụm dòng kẻ đọc trong Word khác bản in" (file này kẻ dòng bằng cách khác): phải đối chiếu tay. Xem ảnh 9 trang của Chương I: đọc được, hình đúng câu, nhưng còn mảng trang trí của mẫu cũ (dải xanh trang 1, khung bo tròn nằm trên hình trang 2, đốm tím mép phải trang 3) và chú thích dưới ảnh trang 1 bị cắt mép dưới; khi giao chương này phải xử lý. Chưa thử file hai cột, trang ngang.

### 15.8 Nhanh hơn, ít token hơn, và nút Đổi form trong app (26/12/2026) — CHƯA DUYỆT

Đo trên Bài 16 (28 trang, file 12 MB): **110 giây → 46 giây** lần đầu, **22 giây** khi chạy lại (chỉnh hình, đổi khối…). File Word giống từng byte, 22 trang PDF giống từng điểm ảnh so với bản trước khi sửa.

| Chỗ phí | Cách sửa |
|---|---|
| Windows quét virus mỗi file Word nén vừa ghi (5–12 giây/lần, 4–5 lần mỗi lượt) | File **tạm** ghi không nén (`xuat_pdf.chep_khong_nen`), file giao Thầy vẫn nén. Không đụng cài đặt bảo mật của Windows |
| So nội dung từng kí tự (13 giây) | `soat_form._op_neo`: neo bằng các đoạn chỉ có một lần, còn 0,3 giây. Thấy khác thì so lại bằng cách cũ để câu báo lỗi giữ nguyên |
| python-docx quét ~2.000 kiểu ở mỗi đoạn | `dung._But.doan` nhớ tên kiểu → mã kiểu |
| Word cắt trang lại từ đầu mỗi lượt | `doi_form._kho_cat`: cất theo băm nội dung file + dải trang, tự xoá sau 7 ngày. Đổi cách cắt thì tăng `_BAN_CAT` |

**Ít token:** trước đây Claude xem ảnh từng trang (~68.000 token cho 22 trang). Nay `tai_lieu/xem_trang.py` ghép một ảnh tổng (~4.000 token) và một ảnh các trang nên xem, kèm lí do máy chọn. `SKILL.md` tách phần định dạng JSON sang `dinh-dang-json.md`, chỉ đọc khi soạn mới.

**Trong app:** Công cụ → **Đổi form sang mẫu Lớp lý Thầy Tài**: chọn file Word, dải trang, khối; ra PDF (Word nếu Thầy tick), báo cáo, ảnh xem nhanh, nút **Nhập vào app để giải**. Không gọi AI. Chạy nền, mỗi lúc một việc dùng Word (`/api/doi-form`).

**Lỗi có từ trước, tìm ra khi soát chéo và đã sửa:** hình nổi neo ở dòng phương án làm rơi phương án đó cùng hình (có thật ở Chương I, Ví dụ 5); chữ trong ô bảng có màu "tự động" bị coi là chữ rác; hình nổi ở đoạn cuối file bị bỏ; hình kéo ngược lên ngang Câu n nhảy sang Câu n+1; bỏ một nét trang trí che được một hình bị mất; câu dời đi xa và dấu chấm thập phân bị mất mà không báo; ô thu nhỏ hình không nhận nhãn ngắn "Câu 5". Bài 16 và Chương 4 dựng lại giống từng byte.

**Chưa kiểm:** nút Đổi form khi Thầy đang mở Word sửa file khác; file hai cột, trang ngang; app do Windows tự bật lúc đăng nhập gọi Word (mới thử trên bản chạy tay).

**Chỗ phí token lớn nhất còn lại là hai file `CLAUDE.md`** (khoảng 220.000 token nạp vào đầu mỗi phiên, mỗi tác tử con lại nạp thêm một lần). Đề nghị: chuyển mục 16 (nhật ký) sang file riêng, tách mục 15 thành file quy tắc theo đường dẫn, không nạp CLAUDE.md của dự án quản lý lớp học khi làm app này. Ước còn 120.000–130.000 token. Đây là file hướng dẫn của Thầy nên phải Thầy đồng ý mới làm.

### 15.9 Hai lỗi lộ ra ở file dài (27/12/2026) — CHƯA DUYỆT

Thầy đưa `CHƯƠNG 3_VL12_HS…` (182 trang), lấy trang 165–171 (Bài 5). Bản tự động đầu tiên lấy lệch và rơi một hình.

- **Lệch dải trang.** Vừa mở file, Word dùng số trang đã lưu trong file (182 trang, số Thầy thấy); có lệnh đếm trang thì nó chia lại, còn 180. Mã cũ đánh dấu trang đầu theo cách đếm thứ nhất, trang cuối và bản in theo cách thứ hai. Có lúc Word còn mở ở chế độ đọc, đếm "trang" theo màn hình (287; báo cáo ghi oan "20 trang" cho PDF 8 trang). Nay quy tắc F8 ở đầu `doi_form.py`: ép chế độ trang in, lấy trang đầu trước mọi lệnh đếm, đo độ lệch, cắt và in trong cùng một cách đếm; không đoán được độ lệch thì giữ số trang và nhắc Thầy. Báo cáo (script và app) ghi dòng đầu, dòng cuối đã lấy.
- **Chốt `soat_form.soat_dai`:** phần cắt ra và bản in gốc phải cùng một dải trang. Tìm chữ trong cả tài liệu thì lọt (lý thuyết Bài 5 chép lại hai lần), nên so 10 đoạn đầu với hai trang đầu, 10 đoạn cuối với hai trang cuối.
- **Rơi hình** neo ở dòng đề mục (tên bài, mục La Mã, DẠNG, đề mục in hoa hoặc có nền): dời xuống đoạn chữ kế tiếp (`_Dung._day_hinh`).
- Bộ soát báo oan "MẤT … THỪA" khi tên bài và hình cạnh nó dời đi hai chỗ khác nhau: nay trừ hết các mẩu.

**Đã kiểm:** Bài 16, Chương I lớp 11, Chương 2 lớp 12 trang 40–50 cho file Word giống từng byte so với trước khi sửa; Chương 3 lớp 12 trang 165–171 ra đúng Bài 5, bộ soát sạch, đủ 18 hình.

**Đã sửa 28/12/2026 (mục 15.10); ghi chép lúc đó:** hình neo ở đoạn trước rồi kéo xuống ngang câu sau (Thầy hay đặt vậy) vẫn gắn vào câu trước mà bộ soát báo SẠCH; hình nổi đè nhẹ lên chú thích của hình trên. Bản Bài 5 giao Thầy được neo lại bằng tay: 5 hình. Hướng sửa: lấy vị trí hình trên bản in gốc (`goc.pdf`) để chọn đoạn neo.

### 15.10 Chủ đề 19 lớp 10: chủ của hình, bảng đúng/sai một ô, phương án một dòng (28/12/2026) — Thầy DUYỆT bản 9 trang

Thầy đưa `VL 10 mẫu 2025 chuyên đề 3 _chv_da sua.docx`, trang 173–183: 11 → 9 trang, 67 dòng kẻ, 52 câu, bộ soát sạch. Lệnh đã chạy: `--trang 173-183 --khoi 10 --phuong-an-doc "Dạng 2;Dạng 3" --hinh "Câu 2=1"`.

- **F9, hình và bảng nổi thuộc câu nào là theo bản in gốc** (`_BanIn`, `_chu_hinh`): tìm hình trên `goc.pdf` theo khổ hình. Dựng lại tám tài liệu cũ thì năm hình đổi câu, đối chiếu bản in gốc đúng cả năm.
- **F10, `--phuong-an-doc`:** Thầy chốt phần trắc nghiệm tính toán để mỗi phương án một dòng, nửa dòng phải là chỗ học sinh làm bài. Mặc định vẫn dồn 2–4 phương án một dòng.
- Bảng đúng/sai kiểu một ô vuông trống (dòng kẻ gõ ngay trong ô) → các ý của mẫu; bảng không viền chỉ để xếp chỗ → đoạn chữ + hình nổi; đề mục có số trong khung chữ; ký tự ẩn lẫn trong "Ví dụ 2"; danh sách hai cấp; màu của kiểu Normal không lan sang mẫu.
- Bộ soát báo LỖI khi bản mới ít dòng kẻ hơn bản in gốc (trước đó 18/67 dòng vẫn báo sạch).

**Chưa làm:** (29/12/2026: đã có ca kiểm tra cho F10; `--hinh` chỉ được đúng câu, vd `"III trả lời ngắn Câu 2=1"`) ca kiểm tra riêng cho F9; nhìn lại hai tài liệu dao động có đề mục số và thứ tự hình đổi; nút Đổi form trong app chưa có ô "mỗi phương án một dòng"; `--hinh "Câu 2=…"` trúng mọi Câu 2 khi tài liệu không chia "PHẦN".

### 15.11 Moment lực lớp 10: đánh số lại, thêm dòng kẻ, dồn trang (29/12/2026) — đã giao bản 12 trang

Thầy đưa `VL 10 mẫu 2025 chuyên đề 3 _HT-MOMENT.docx`, trang 173–188, cấu trúc lý thuyết – ví dụ – bài tập – luyện tập, đánh số lại theo từng dạng. Kết quả: 16 → 12 trang, 91 dòng kẻ (79 của bản gốc + 12 Thầy bảo thêm), 79 câu, bộ soát sạch. Lệnh đủ tham số nằm ở đầu file `data/doi_form_rieng/moment-lop10.py` (chỉ có trên máy Thầy).

**Thầy chốt trong lúc làm (áp dụng cho mọi tài liệu sau):**

- Hình to không chiếm riêng một hàng khi đứng cạnh chữ được. Câu đúng/sai: hình nổi cạnh các ý, cỡ chọn sao cho cả khối thấp nhất.
- Câu trắc nghiệm: đề được đứng cuối trang trước, phương án ở trang sau. Bốn phương án của câu tính toán vẫn cùng một trang vì cạnh đó là chỗ làm bài.
- Trả lời ngắn cần có dòng kẻ. Câu nào file gốc không có thì báo Thầy, đừng để Thầy tự thấy rồi nhắc. Riêng bản Moment, Thầy chốt 30/12/2026: để nguyên năm câu chưa có dòng kẻ (III Câu 1, IV Câu 1–4), đừng hỏi lại.
- Giao bản mới thì xoá bản cũ, máy Thầy chỉ còn một bản.

**Quy tắc, lệnh mới trong bộ máy:** F11 (bảng xếp chỗ, sơ đồ SmartArt), F12 (`--danh-so-lai`), `--cach-hinh`, `--chinh "<file>.py"` (hàm `sua(b, M)` đổi tên / thêm đề mục cho riêng một tài liệu). `--dong` giờ thêm được dòng cho câu chưa có dòng nào. Chỉ câu bằng lời: `"III trả lời ngắn Câu 3-6"`, `"IV đúng sai Câu 1"`; trùng nhiều câu thì báo, không đoán. Báo cáo tự liệt kê câu chưa có dòng kẻ và nhắc khi trang cuối gần trống. File cùng tên mà máy đã giao và Thầy chưa sửa thì được thay luôn (`_giao`, so mã băm); Thầy đã sửa tay thì giữ.

**Kinh nghiệm:**

1. **Sửa bộ máy cho tài liệu mới dễ làm hỏng tài liệu đã duyệt.** Một điều kiện thêm cho Moment làm trang 1 của Chủ đề 19 hở trắng, trong khi mọi bộ kiểm tra đều đạt. Sửa `doi_form.py` xong phải chạy `python so_form_da_duyet.py` (khoảng một phút, ba tài liệu); khác bản đã giao thì tìm lí do trên bản in gốc, rồi sửa hoặc hỏi Thầy.
2. **Hai nơi cùng quyết định "đoạn này là đề mục gì" thì sớm muộn cũng lệch nhau** (đánh số lại không nhận đề mục gõ chữ đậm). Nay cả hai dùng chung `_loai`.
3. **Muốn bớt trang thì tìm hai chỗ trước:** hình đứng riêng một hàng, và chân trang hở do buộc các đoạn đi liền nhau. Bản Moment bớt được một trang chỉ nhờ hai chỗ này, không đụng dòng kẻ.
4. **Thêm dòng kẻ là dồn mọi trang phía sau:** xem lại từ trang có thay đổi tới trang cuối, không chỉ trang Thầy nói.
5. **Word thỉnh thoảng hỏng ngang không kèm lí do;** chạy lại là được. `xuat_pdf` nay tự thử lại một lần. Báo cáo có dòng `CHƯA xuất PDF` thì chữ `SẠCH` chưa có nghĩa là xong.
6. **Nghi ngờ về trình bày (đậm, nghiêng, hình thuộc câu nào) thì hỏi bản in gốc, đừng suy từ khai báo trong file Word.** Khung câu hỏi khai kiểu đậm nhưng chỉ chữ không tự khai mới ăn theo; xét gộp cả khung từng làm mất chữ đậm của "a)" ở Bài 16 và "(SGK Chân trời sáng tạo):" ở Moment.
7. **Bộ kiểm tra không được ghi ra thư mục thật của Thầy.** Phần Đ của `test_tai_lieu_app.py` từng chép PDF giả vào Tải về ở mỗi lần chạy; đã bịt.

**Chưa làm:** nút Đổi form trong app chưa có các ô `--danh-so-lai`, `--cach-hinh`, `--dong`, `--phuong-an-doc`; chưa in giấy bản 12 trang.
