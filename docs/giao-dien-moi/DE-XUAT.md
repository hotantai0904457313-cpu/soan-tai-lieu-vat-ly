# Giao diện mới cho app soạn tài liệu — hướng thiết kế Thầy ĐÃ DUYỆT 25/12/2026 · cả 4 đợt Thầy đã duyệt (đợt 4 duyệt 25/12/2026) · chưa commit

> Lập 25/12/2026 theo yêu cầu của Thầy (24/12): học cách các web giáo dục sắp xếp bố cục, làm lại phần thị giác, nút bấm, biểu tượng qua Claude Design phối hợp Canva.
> Thầy duyệt hướng thiết kế 25/12/2026 ("Duyệt, làm đợt 1") — bốn điểm ở mục 5 làm theo đề xuất. **Đợt 1 đã áp vào app (mục 8), đang chờ Thầy xem.** Đợt 2–4 chưa làm.

- Bản thiết kế trên Claude Design: https://claude.ai/artifact/1sp7LdzCyD2woPT9ty1BHw (3 khung + 3 ghi chú; riêng tư, chỉ Thầy xem được).
- Ảnh xem nhanh trong thư mục này: `de-xuat-1-man-hinh-soan-de.png`, `de-xuat-2-bo-nhan-dien.png`, `de-xuat-3-hop-thoai-xuat.png`; hiện trạng: `hien-trang-1440px.png`.
- Ảnh `de-xuat-*.png` dựng cục bộ từ mã của ba khung (logo Thầy không hiện trong ảnh vì app chưa có `static/logo.png`; trên canvas có).

## 1. Hiện trạng (đo trên app thật, cửa sổ 1440 × 900)

| Chỗ | Số đo |
|---|---|
| Thanh trên cùng | 18 nút một hàng, cần **2013 px**; ở 1440 px sáu mục cuối bị khuất (Xem trước, Bảng đáp án, Bản đáp án, Bản học sinh, đèn trạng thái, Cài đặt) |
| Trên vùng soạn | 4 tầng thanh (tiêu đề, định dạng, tài liệu bài tập 3 hàng) ≈ 200 px trước câu đầu tiên |
| Thẻ câu trắc nghiệm | ≈ 27 nút, phần lớn luôn hiện |
| Trùng chỗ | Xuất Azota (2 chỗ), Xuất tài liệu bài tập (2), AI nhận diện / duyệt mức độ (3), dòng kẻ mặc định (2), ẩn / hiện lời giải (2) |
| Thị giác | ≈ 37 emoji làm biểu tượng (tờ giấy mang 2 nghĩa, bức ảnh 3 nghĩa); 17 cỡ chữ; 9 lớp nút; 15 kiểu bo góc; 63 mã màu ghi rời + 162 `style=` trong HTML; hai màu "chính" khác nhau (`#0F3D8E` và `#1a6fc4`) |
| Nhãn | "Học sinh / Bản học sinh", "Đáp án / Bản đáp án / Bảng đáp án"; hộp thoại PDF→Word và PDF→Markdown còn chữ không dấu ("Bat dau chuyen", "Dong") |

## 2. Căn cứ từ khảo sát

| Nguyên tắc | Thấy ở | Nguồn |
|---|---|---|
| Thao tác trên câu chỉ hiện khi chọn / rê chuột; việc ít dùng vào menu ba chấm | Google Forms, Notion, Azota | support.google.com/docs/answer/2839737 · notion.com/help/writing-and-editing-basics · docs.azota.vn (sửa nội dung đề thi) |
| Trạng thái của câu thì luôn hiện, chỉ ẩn thao tác | Azota (biểu tượng lịch sử chỉnh sửa) | docs.azota.vn |
| Thanh thao tác đổi theo thứ đang chọn | Canva | canva.com/help (chỉ đọc được tóm tắt tìm kiếm) |
| Một nút kết thúc nổi bật cho cả bài | Wayground, Azota | help.wayground.com (chỉ đọc được tóm tắt tìm kiếm) |
| Biểu tượng phải kèm nhãn chữ luôn hiện | Nielsen Norman Group | nngroup.com/articles/icon-usability/ |

Chưa xác minh được: bố cục đầy đủ màn hình soạn của Wayground và Canva; Kahoot chưa tra. Con số "3–4 thao tác trên thẻ" là suy luận của tôi, không có nguồn.

## 3. Đề xuất bố cục — mọi chức năng đang có đi đâu

Không bỏ chức năng nào; chỉ đổi chỗ đặt và gộp chỗ trùng.

| Hiện nay | Chỗ mới |
|---|---|
| Thư viện | Cột trái |
| Ba nút Nhập (ảnh, PDF, Word) | Cột trái — một nút **Nhập đề**, tự nhận loại file |
| PDF sang Word, PDF sang Markdown, Tách hình theo câu, Tách bản HS / GV | Cột trái — **Công cụ** |
| Lưu, Xem trước | Thanh trên (bên phải) |
| Thông tin | Bấm vào tên tài liệu trên thanh trên |
| Đèn trạng thái | Cạnh tên tài liệu ("Đã lưu lúc…", "Chưa lưu") |
| Học sinh ▼, Đáp án ▼, Bảng đáp án, Xuất Azota, Xuất tài liệu bài tập | Một nút **Xuất** → hộp thoại 5 lựa chọn (khung 3) |
| Bản đáp án / Bản học sinh (ẩn hiện lời giải) | Công tắc "Lời giải: Hiện / Ẩn" trên thanh việc |
| Cài đặt | Cuối cột trái |
| Giải toàn đề, Nhận xét đề, Phạm vi (panel AI ở đáy) | Thanh việc ngay trên vùng soạn; Giải toàn đề là nút chính |
| Thanh định dạng (B I U, cỡ chữ, ký hiệu, căn lề, màu) | Chỉ hiện khi con trỏ đang ở trong một ô chữ |
| Thanh "Tài liệu bài tập" (dòng kẻ mặc định, AI nhận diện, duyệt mức độ) | Ngăn phải, tab **Cả tài liệu** |
| Hàng điều khiển dưới mỗi thẻ câu (dòng kẻ, mức độ, thêm câu, đổi Ví dụ, xoá…) | Ngăn phải, tab **Câu đang chọn**; trên thẻ chỉ còn 4 nút khi chọn (Giải lại, Thêm hình, Thêm câu, ba chấm) và một dòng trạng thái luôn hiện |
| Panel "File gốc" chiếm nửa màn hình | Mặc định ẩn; mở bằng "Đối chiếu file gốc" hoặc tab **File gốc** của ngăn phải |

## 4. Bộ nhận diện (khung 2) — lấy từ "Bộ nhận diện Thầy Hồ Tấn Tài"

- **Màu:** navy `#1B3A6B` (thanh trên, nút chính, mục đang chọn) · navy nhạt `#E3EAF4` · giấy `#F7F9FC` · mực `#1A2233` · xám chữ `#5A6880` · kẻ `#D2D9E4` · xanh lá `#1E874B` (đã lưu, đã duyệt, đáp án) · hổ phách nhạt `#FDF1D8` chữ `#A15C00` (chờ duyệt) · đỏ `#C0392B` (chỉ cho xoá, lỗi).
- **Chữ:** Be Vietnam Pro cho giao diện, 4 cỡ (16 / 14 / 14 / 12); Times New Roman cho nội dung đề như bản in.
- **Nút:** một lớp, bốn biến thể (chính, phụ, chữ, nguy hiểm) + nhóm "chọn một"; cao 36 px; bo góc chỉ 8 và 999.
- **Biểu tượng:** 20 hình nét 2 px bo tròn, luôn kèm chữ; tệp SVG đặt trong `static/` để chạy không cần mạng. Tôi tự vẽ đường nét, không lấy từ thư viện nào.
- **Canva:** đã tạo thử một hình minh hoạ nét cho màn hình trống (xem báo cáo của phiên); dùng hay không tuỳ Thầy.

## 5. Bốn điểm cần Thầy quyết

1. **Màu navy:** đổi app từ `#0F3D8E` sang `#1B3A6B` cho khớp bộ nhận diện của Thầy? (Đề xuất: đổi.)
2. **File gốc:** mặc định ẩn, mở khi cần đối chiếu — hay giữ chia đôi màn hình như hiện nay? (Đề xuất: ẩn; vùng soạn rộng gấp đôi.)
3. **Ngăn phải "Câu đang chọn":** dời số dòng kẻ, mức độ, đáp án, thao tác câu sang ngăn phải — hay vẫn muốn thấy ngay dưới từng thẻ câu? (Đề xuất: ngăn phải; thẻ câu chỉ giữ dòng trạng thái.)
4. **Phông giao diện:** Be Vietnam Pro (tôi tải file phông về `static/` để chạy offline) hay giữ Segoe UI có sẵn của Windows?

## 6. Nếu Thầy duyệt — làm theo 4 đợt nhỏ, mỗi đợt dừng cho Thầy xem

1. **Màu, chữ, nút, biểu tượng** — gom `style.css` về bộ biến, một lớp nút, thay emoji bằng SVG. Bố cục chưa đổi; rủi ro thấp nhất.
2. **Thanh trên + cột trái + hộp thoại Xuất gộp.**
3. **Thẻ câu gọn + ngăn phải theo ngữ cảnh.**
4. **Thống nhất các hộp thoại còn lại** (kèm sửa chữ không dấu).

Ràng buộc khi làm: giữ nguyên mọi `id` và tên hàm JS (`test_tai_lieu_app.py` phần E soát khớp); sau mỗi đợt chạy `node --check static/app.js`, `python chay_kiem_tra.py` (22/22), restart Flask, bấm thử trên trình duyệt, chụp trước / sau.

## 7. Việc nhặt được trong lúc kiểm kê (chưa xác minh trên app, chưa sửa)

- Panel AI khi thu gọn có `height: 0` mà nút mở lại nằm bên trong; panel trái cũng vậy (`width: 0`) — có thể không mở lại được.
- `#p2w-page-input` khai `display` hai lần nên có thể hiện sẵn dù chưa tick "chọn trang".
- (Đo 25/12/2026, có từ trước đợt 2) Khi mở một đề, `document.documentElement.scrollHeight` lên ~14.000 px dù khung trang vẫn đúng 900 px: phần chữ ẩn `.katex-mathml` của KaTeX định vị tuyệt đối mà `#editor-content` không phải khung chứa nên "thoát" ra ngoài vùng cuộn. Người dùng không cuộn được trang, nhưng lệnh `scrollIntoView` của app có thể đẩy cả trang trôi lên. Hướng sửa (chưa làm, chưa thử): `#editor-content { position: relative; }`.
- Sau đợt 2 còn ba nút trùng chức năng với hộp thoại Xuất và bảng Công cụ: "Xuất tài liệu" + "Tách bản HS / GV" trên thanh Tài liệu bài tập, "Xuất đề Azota" ở panel AI — gỡ ở đợt 3 khi dời hai thanh đó.

## 8. Đợt 1 (màu, chữ, nút, biểu tượng) — ✅ Thầy đã duyệt 25/12/2026

Bố cục CHƯA đổi (thanh trên vẫn 18 nút, thẻ câu vẫn đủ nút) — đó là việc của đợt 2 và 3.

| File | Việc đã làm |
|---|---|
| `static/fonts/` (mới) | Be Vietnam Pro bản cục bộ: 12 tệp woff2 (4 độ đậm × 3 bộ chữ), 185 KB, giấy phép SIL OFL; `be-vietnam-pro.css` khai `@font-face`. App không cần mạng để có phông |
| `static/icons.svg` (mới) | 43 biểu tượng nét 2 px, tôi tự vẽ. HTML: `<svg class="ic"><use href="/static/icons.svg#i-luu"></use></svg>`; JS: `ic('luu')` |
| `static/style.css` | Khối `:root` mới theo bộ nhận diện (navy `#1B3A6B`, 33 biến); 90 mã màu ghi rời → biến (ngoài `:root` không còn mã hex 6 số nào); cỡ chữ px từ 13 giá trị còn 8 (11 · 12 · 13 · 14 · 16 · 18 · 20 · 56); bo góc về 6 / 8 / 999 / 50%; nút chính = navy, nút phụ = nền trắng viền xám, nguy hiểm = chữ đỏ; viền focus; lớp `.ic` |
| `templates/index.html` | 117 emoji → biểu tượng nét (còn 1 dấu ⚠ là nguyên văn nội dung); 26 màu `style=` → biến; nút chỉ có hình đều có `title` + `aria-label`; ba nút panel AI bỏ màu tím / xanh ngọc. Số nút, `id`, `onclick` không đổi |
| `static/app.js` | Hàm `ic()`; 113 chỗ emoji → biểu tượng; 22 màu → biến; 18 `aria-label`. Sửa các chỗ từng ĐỌC emoji để biết trạng thái: `toggleSolution`, `toggleAllSolutions`, `solveOne` (giữ `innerHTML` của nút), `updateScopeChip` (lưu nhãn ở `dataset.label`), `tlToggleBar` |

**Đã kiểm:** `node --check` sạch; `test_tai_lieu_app.py` 60/60; `chay_kiem_tra.py`: 22/22 bộ đạt (384 s). Chrome chạy ẩn ở 1440 × 900 với một đề 28 câu đã giải: 772 nút đang hiện, 0 nút còn emoji, 0 nút thiếu tên, 630 biểu tượng đều vẽ được, phông mới đã nạp, không lỗi JS (chỉ có `favicon.ico` 404 có từ trước); ẩn / hiện lời giải cả đề và từng câu, thu / mở thanh tài liệu, nút Lưu, mở 4 hộp thoại (Xuất tài liệu, Azota, Cài đặt, PDF→Word); bấm thật "giải lại" một câu bằng AI — nút chuyển đồng hồ rồi trở lại, lời giải gắn đúng. Thanh trên rộng 2001 px (trước 2013 px). Ảnh trước / sau: thư mục `dot-1/`.

**CHƯA làm / CHƯA kiểm (nói thẳng):**
- Còn emoji ở 11 câu thông báo nổi (toast) và 2 dòng trạng thái "🔄 Đang soi… / Đang trích hình…" — cố ý chưa đổi ở đợt này.
- Chưa gộp 9 lớp nút thành một lớp; mới thống nhất màu, bo góc, phông. Chiều cao nút chưa về một cỡ (các thanh dày nút sẽ vỡ nếu đổi trước khi đổi bố cục). Khoảng 160 `style=` trong HTML vẫn còn.
- Chưa chạy thật: Nhập đề, Giải toàn đề, PDF→Word / PDF→Markdown / Tách hình (các hàng trạng thái của ba hộp thoại này đã đổi biểu tượng nhưng chưa thấy chúng chạy), Xuất file từ giao diện.
- Chưa xem trên màn hình thật của Thầy (cần Ctrl+F5); chưa xem ở cửa sổ hẹp hơn 1440 px.
- Vài chỗ trợ lý phải đoán biểu tượng: căn lề dùng chữ ← ↔ →; kéo-thả file dùng hình "nhập"; chip Phạm vi khi bật đổi từ xanh ngọc sang navy; bỏ ký hiệu ⚛ ở tên app.

## 9. Đợt 2 (thanh trên + cột trái + hộp thoại Xuất gộp + biểu tượng công cụ nhiều màu) — ✅ Thầy đã duyệt 25/12/2026

Thầy chọn làm tiếp đợt 2 (chuyển lời qua phiên GĐ 1). Giữa đợt Thầy gửi ghim Pinterest `pin/1090574866046171006` (bảng "15 Important Physics Formulas": mỗi ô một màu nền nhạt, biểu tượng viền đậm tô màu) và yêu cầu **biểu tượng công cụ phải nhiều màu như vậy** — thay cho quy ước "một màu navy" của bộ nhận diện ở những chỗ là công cụ.

**Đã đổi (chưa commit):**
- **Thanh trên** từ 18 nút còn: tên app · **tên tài liệu** (bấm → Thông tin tài liệu; vẫn là `#btn-doc-info`) · trạng thái lưu `#tb-save-state` ("Chưa lưu vào Thư viện" / "Có thay đổi chưa lưu" / "Đã lưu lúc hh:mm") · đèn Trực tuyến · **Xem trước · Lưu · Xuất**. Nút Lưu vẫn phải giữ lớp `tb-btn` + `onclick="saveDocument()"` (`updateUnsavedIndicator` tìm nó bằng bộ chọn đó).
- **Cột trái `#rail`** (84 px): Thư viện (bật / tắt cột danh sách như cũ) · **Nhập đề** (một nút, `#file-any` + `onFileSelectedAuto` → `fileKind` nhận ảnh / PDF / Word theo đuôi rồi gọi `onFileSelectedAny` cũ; ba ô `file-img/pdf/word` và ba hàm `triggerImport*` còn nguyên) · **Công cụ** (bảng `#rail-menu`: PDF sang Word, PDF sang Markdown, Tách hình theo câu, Tách bản HS / GV; đóng khi bấm ra ngoài / Esc) · Cài đặt ở đáy.
- **Hộp thoại Xuất `#xuat-modal`** (`openXuat`, `xuatChon`, `xuatDinhDang`, `xuatRender`, `doXuat`): 5 kiểu — Đề cho học sinh, Bản đáp án (chọn PDF / Word, xuất ngay bằng `exportAs` cũ), Tài liệu bài tập (→ `openTL`), Đề Azota (→ `openAzota`), Bảng đáp án (→ `exportAnswerTable`). Nhớ kiểu + định dạng vừa dùng trong `localStorage` (`xuat_kieu`, `xuat_fmt`). Hai bảng soát Tài liệu bài tập và Azota vẫn là hộp thoại riêng (gộp hẳn để đợt 4). Hộp `#export-modal` cũ và `toggleExportMenu` còn trong mã nhưng không còn nút nào gọi.
- **"Bản đáp án / Bản học sinh"** của thanh trên thành công tắc **Lời giải: Hiện | Ẩn** (`#sol-seg`) ở đầu ngăn soạn, vẫn gọi `toggleAllSolutions`.
- **Biểu tượng công cụ nhiều màu:** lớp `.ic-o` + `.mau-lam / luc / hong / tim / vang / cam` (ô nền nhạt 40 px, viền mực `--navy-dark`, phần thân tô màu). Trong `icons.svg`, phần thân của 12 hình có `style="fill:var(--ic-to,none)"` — đặt ngoài `.ic-o` thì vẫn là nét như cũ. Đang dùng ở: 4 nút cột trái, 4 mục bảng Công cụ, 5 kiểu trong hộp thoại Xuất. Các nút khác (thẻ câu, thanh định dạng, tiêu đề hộp thoại) vẫn một màu — chờ Thầy xem rồi mới áp rộng.
- Sửa kèm: đóng Thư viện còn hở vạch kẻ 1–2 px (`#sidebar.hidden { border-right: none }`); xoá tài liệu đang mở thì thanh trên về "Chưa mở tài liệu".

**Cải tiến tiếp theo góp ý ChatGPT Thầy gửi (25/12/2026, `chatgpt.com/s/t_6b2da6b26b508191819a8fbd8f7ee693` — nhận xét "đơn điệu": màu 6/10, biểu tượng 5/10, phân nhóm 5/10, nhận diện Vật lí 4/10):**
- **Màu theo nhóm chức năng** (biến trong `:root` thứ ba của `style.css`): navy = thương hiệu · tím `--ai` = AI (Giải toàn đề, Nhận xét đề, AI nhận diện, giải lại, hộp LỜI GIẢI AI, nhãn "Trợ lý AI") · xanh ngọc `--ly` = công cụ Vật lí (nút ∑ Ký hiệu, bảng ký hiệu) · xanh dương `--xuat` = xuất (nút Xuất, Xuất tài liệu, Tách bản, Xuất đề Azota, nút xuất trong hộp thoại) · lục = xong / đã duyệt · đỏ = xoá. Lớp gắn trong HTML: `nhom-ai`, `nhom-xuat`, `nhom-ly`. Màu chỉ ở biểu tượng, nút và trạng thái đang chọn.
- **Mức độ nhận thức mỗi mức một màu:** NB lục · TH xanh dương · VD hổ phách · VDC hồng đậm (nút `.az-lv-btn` có `data-lv`; đề xuất của AI viền đứt tím). Áp cả trên thẻ câu lẫn bảng soát Azota / Tài liệu bài tập.
- **Nền làm việc xám nhạt `--work`, thẻ câu trắng có bóng** (kiểu trang giấy); đầu hai ngăn nền trắng, có ô biểu tượng màu.
- **Bố cục:** hai ngăn mặc định **40 : 60**; nút **File gốc** (`#btn-doi-chieu`) ở đầu ngăn soạn để ẩn / hiện ngăn File gốc — ẩn thì vùng soạn rộng cả màn hình. Sửa luôn lỗi nghi ngờ ở mục 7: ngăn trái thu về 0 thì không mở lại được (nay mở lại bằng nút này; `.collapsed` thắng cả bề rộng do kéo thanh chia).
- **Màn hình bắt đầu** thay cho ô "Chưa có tài liệu": dấu nguyên tử (`i-nguyen-tu`, cũng đặt cạnh tên app), 4 thẻ việc (Nhập đề · Mở Thư viện · PDF sang Word · Tách bản HS / GV) và vùng **kéo-thả file** (`startDrop` → `beginImport`, tách ra từ `onFileSelectedAny`).
- **Nhãn nhóm công cụ:** "Soạn thảo" ở thanh định dạng, "Trợ lý AI" ở panel AI; biểu tượng trên các thanh 18 px.
- **KHÔNG lấy** từ góp ý: đổi navy sang `#17365D` (giữ `#1B3A6B` của bộ nhận diện); bộ Lucide Icons (giữ bộ tự vẽ, chạy offline); các chức năng app chưa có (vẽ mạch điện, đồ thị, tạo biến thể, tạo tài liệu mới từ trang trắng, soạn bài bằng AI, chế độ tối). **Để Thầy quyết ở đợt 3:** thanh công cụ dạng **tab kiểu Word** (Soạn thảo / Câu hỏi / Vật lí / Trợ lý AI) mà ChatGPT đề xuất — khác với hướng "ngăn phải theo ngữ cảnh" Thầy đã duyệt; và đầu thẻ câu có nhãn loại câu + trạng thái lời giải.

**Cỡ chữ khi làm việc (Thầy yêu cầu 25/12/2026: chữ + công thức ở đề, nhất là phương án, nhỏ lại để khỏi rớt dòng):** ba biến ở cuối `style.css` — `--doc-fs: 12pt` (đề, trước 14pt), `--doc-fs-s: 11pt` (phương án, ý Đúng–Sai, lời giải; trước 13pt), `--doc-katex: 1.04em` (công thức, trước 1.21em), giãn dòng 1,45–1,55 (trước 1,6–1,8). CHỈ là hiển thị trong app (cả ngăn soạn lẫn ngăn File gốc); file Word / PDF / Azota xuất ra không đổi. Đo trên đề 28 câu ở 1440 px (`coChu.cjs`): phương án rớt dòng ở ngăn File gốc 14 → 2 trên 72, ở ngăn soạn 1 → 0; tổng số dòng của phần đề 69 → 61 (soạn), 82 → 67 (gốc); vùng soạn ngắn đi 14 % (12.735 → 10.922 px). Còn rớt: phương án dài hơn nửa bề ngang thẻ (lưới 2 cột cố định) và đề dài hơn một dòng — không phải do cỡ chữ. Ảnh: `dot-2/truoc-co-chu-to.png`, `dot-2/sau-co-chu-nho.png`. Chưa thử trên màn hình thật của Thầy xem 12pt / 11pt có quá nhỏ không.

**Bẫy đã gặp:** trong chú thích của `icons.svg` không được viết hai gạch liền (`--`) — XML hỏng, MỌI biểu tượng của app biến mất mà không báo lỗi JS. Sửa `icons.svg` xong phải kiểm XML hợp lệ (`xml.dom.minidom.parse`) và chụp lại.

**Đã kiểm:** `node --check static/app.js`; `test_tai_lieu_app.py`; `chay_kiem_tra.py` 22/22 bộ đạt (235 s; chạy trước lần chỉnh cỡ chữ cuối — sau đó chạy lại node --check và test_tai_lieu_app.py 60/60); Chrome chạy ẩn 1440 × 900, bấm chuột thật, **32/32 mục** (kịch bản `dot2.cjs` ở scratchpad phiên): màn hình trống; Nhập đề chọn một PDF → mở đúng hộp chọn trang (KHÔNG nhập thật); Thư viện mở / đóng; bảng Công cụ mở, đóng bằng bấm ngoài và Esc, 4 mục mở đúng 4 hộp thoại; Cài đặt; Lời giải Ẩn / Hiện; trạng thái lưu đổi theo sửa → Lưu; bấm tên → Thông tin; gõ tên mới → thanh trên đổi theo; hộp thoại Xuất: 5 kiểu, nhãn nút đổi theo, nhớ lựa chọn, gọi đúng hàm cũ với đúng tham số, mở tiếp được bảng soát Tài liệu bài tập và Azota; **một lần xuất thật** Đề cho học sinh PDF (máy chủ trả 200, file đã xoá); cửa sổ 1100 px thanh trên không tràn; không lỗi JS ngoài `favicon.ico`. Thanh trên từ 2001 px (tràn) còn vừa khít 1440 px. Phần cải tiến theo góp ý: kịch bản `dot2b.cjs` **9/9 mục** (4 thẻ việc; thẻ Mở Thư viện; kéo-thả PDF giả → hộp chọn trang, file lạ → báo; tỉ lệ 40 : 60; nút File gốc ẩn / hiện, kể cả sau khi thu bằng nút ⇄ cũ; màu từng nhóm đo bằng `getComputedStyle`; duyệt / bỏ duyệt NB đổi màu).

**CHƯA làm / CHƯA kiểm:**
- Chưa nhập thật một đề bằng nút Nhập đề mới (chỉ tới bước chọn trang của PDF; nhánh Word và ảnh mới kiểm hàm nhận loại file). Chưa chạy thật Giải toàn đề, PDF→Word, PDF→Markdown, Tách hình sau khi đổi bố cục (các hộp thoại mở được, nội dung bên trong không đổi).
- Xuất thật mới thử một kiểu (HS · PDF); bốn kiểu kia chỉ kiểm tới lời gọi hàm cũ.
- Thầy chưa xem trên máy (Ctrl+F5); chưa thử cửa sổ nhỏ hơn 1100 px.
- Phép kiểm "mọi biểu tượng đều vẽ được" của đợt 1 hoá ra không đo được gì (kiểm sai thuộc tính); đợt 2 đã đo lại bằng `getBBox`: 542 biểu tượng đang hiện đều vẽ được, và mọi tên biểu tượng trong `index.html` / `app.js` đều có trong `icons.svg`.
- Kéo-thả mới thử bằng sự kiện giả trong trình duyệt chạy ẩn, chưa kéo file thật bằng chuột; chưa thử trên máy Thầy xem các màu mới có hợp mắt khi nhìn lâu không (độ tương phản chữ trắng trên tím / xanh dương đã chọn mức đọc được, chưa đo từng cặp).
- Hai thanh việc (Tài liệu bài tập, panel AI) và các nút trên thẻ câu mới đổi màu + nhãn, CHƯA sắp lại — thuộc đợt 3.
- CSS của nhóm nút nhập / xuất cũ (`.import-group`, `.export-group`, `.export-menu`) còn trong `style.css` dù không còn dùng.

**Ảnh:** `dot-2/truoc-man-hinh-soan.png` → `dot-2/sau-man-hinh-soan.png`, `sau-man-hinh-trong.png`, `sau-bang-cong-cu.png`, `sau-thu-vien-mo.png`, `sau-hop-thoai-xuat.png`, `sau-hop-thoai-xuat-word.png`, `sau-loi-giai-an.png`, `sau-an-file-goc.png`, `sau-cua-so-1100.png`. Bản sao ba tệp trước khi sửa: scratchpad phiên (`*.truoc-dot2.*`, `icons.truoc-mau.svg`) — thư mục tạm, có thể bị dọn.

## 10. Đợt 3 (ngăn phải theo ngữ cảnh + thẻ câu gọn + thanh AI lên trên) — ✅ Thầy đã duyệt 25/12/2026

Thầy bấm "Ổn, làm đợt 3" sau khi xem đợt 2. Thầy chưa trả lời câu "tab kiểu Word hay ngăn phải" → làm theo hướng đã duyệt từ đầu: **ngăn phải theo ngữ cảnh**.

**Đã đổi (chưa commit):**
- **Ngăn phải `#ctx`** (340 px; 300 px khi cửa sổ hẹp hơn 1200 px), hai tab:
  - **Câu đang chọn** — bấm hoặc đặt con trỏ vào thẻ nào thì chọn câu đó (`ctxSelect`, viền xanh `.sel`). Hiện: số câu + tên phần; ba dòng trạng thái (đáp án Thầy chọn, lời giải, hình); ba nút nhanh (Giải lại, Thêm hình, Ẩn / hiện lời giải — bấm hộ nút trên thẻ qua `ctxClick`); **ô số dòng kẻ + bốn nút mức độ** (đúng hàm `tlFillMeta` cũ, vẽ vào `#ctx-meta`); **thêm / đổi / xoá câu** (đúng hàm `buildEditBar` cũ).
  - **Cả tài liệu** — nguyên thanh "Tài liệu bài tập" `#tl-bar` chuyển vào đây (mọi `id` `tl-*` giữ nguyên): dòng kẻ mặc định theo loại câu, Áp cho mọi câu, Tự ước theo lời giải, Xoá hết dòng, AI nhận diện mức độ, Duyệt theo AI, Xoá lời giải cả đề.
- **Thẻ câu gọn:** hàng "Câu phía trên / Câu phía dưới / Đổi thành Ví dụ / Xoá câu" không còn trên thẻ; dòng số dòng kẻ + mức độ trên thẻ chỉ còn là **dòng trạng thái** (con số và các nhãn mức đã duyệt / AI đề xuất, không bấm được); nút hành động góc phải thẻ chỉ hiện khi rê chuột hoặc thẻ đang chọn; nút "thêm hình cho phương án" chỉ hiện ở thẻ đang chọn. Đề 28 câu: số nút đang hiện trên màn hình **764 → 193**. `card.appendChild(buildMetaBar(q))` vẫn còn (bài kiểm phần E đòi).
- **Thanh việc AI** (`#ai-panel`: Giải toàn đề · Nhận xét đề · Phạm vi) dời từ đáy lên ngay trên vùng soạn; bỏ nút thu gọn (lỗi nghi ngờ ở mục 7: thu về 0 thì không mở lại được).
- **Thanh định dạng** mờ đi khi con trỏ không nằm trong một ô chữ (`ctxFormatState`, lớp `idle`) — không ẩn hẳn để vùng soạn khỏi nhảy.
- **File gốc mặc định ẩn**; nút File gốc mở lại, lựa chọn của Thầy được nhớ (`localStorage file_goc_mo`). Khi mở, File gốc chiếm 45 % phần còn lại.
- **Gỡ ba nút trùng:** "Xuất tài liệu" + "Tách bản HS / GV" trên thanh Tài liệu bài tập, "Xuất đề Azota" ở thanh AI — đã có trong nút Xuất và mục Công cụ.
- Thêm câu mới thì câu mới được chọn sẵn; đổi lời giải / ẩn hiện thì dòng trạng thái ở ngăn phải cập nhật (`ctxStatusSoon`).

**Đã kiểm:** `node --check static/app.js`; `chay_kiem_tra.py` 22/22 bộ đạt (366 s); Chrome chạy ẩn, bấm chuột thật, kịch bản `dot3.cjs` **16/16 mục** (màn hình trống; thanh AI ở trên, một hàng; thẻ gọn; chọn câu 3 → ngăn phải; bấm + dòng kẻ và "mặc định"; duyệt / bỏ duyệt VD; ẩn / hiện lời giải; thêm câu phía dưới rồi xoá; tab Cả tài liệu đặt dòng kẻ mặc định TN = 2 rồi trả về 0; bấm câu khác tự về tab Câu đang chọn; File gốc mở, nhớ qua lần tải lại, đóng; cửa sổ 1100 px) và chạy lại kịch bản đợt 2 `dot2.cjs` **32/32** (không hồi quy); không lỗi JS ngoài `favicon.ico`.

**CHƯA làm / CHƯA kiểm:**
- Chưa chạy thật "AI nhận diện mức độ", "Duyệt theo AI", "Giải lại", "Giải toàn đề", "Nhận xét đề" từ vị trí mới (các nút chỉ đổi chỗ, hàm phía sau không đổi; ô kết quả Nhận xét đề nay bung ra ở PHÍA TRÊN vùng soạn — chưa xem thật).
- Chưa thử đề có ví dụ, câu ghép (khối dữ liệu chung), câu Đúng–Sai nhiều ý với ngăn phải; chưa thử chọn câu bằng phím Tab.
- Ngăn phải chưa thu gọn được; cửa sổ dưới 1100 px chưa thử. Kịch bản `dot2b.cjs` của đợt 2 không chạy lại được nguyên văn (File gốc nay mặc định ẩn).
- Chưa có tab "File gốc" trong ngăn phải như bản đề xuất ban đầu — File gốc vẫn là ngăn bên trái, bật bằng nút.
- Bảng soát của Azota và của Tài liệu bài tập (hai hộp thoại) vẫn dùng hàng nút cũ — đợt 4.
- Thầy chưa xem trên máy (Ctrl+F5).

**Ảnh:** `dot-3/sau-man-hinh-soan.png` (đang chọn câu 3), `sau-tab-ca-tai-lieu.png`, `sau-man-hinh-trong.png`, `sau-mo-file-goc.png`, `sau-cua-so-1100.png`; so với `dot-2/sau-man-hinh-soan.png`. Bản sao trước khi sửa: scratchpad phiên (`*.truoc-dot3.*`).

## 11. Đợt 4 (thống nhất hộp thoại, chữ có dấu, dọn mã thừa) — ✅ Thầy đã duyệt 25/12/2026

Thầy bấm "Ổn, làm đợt 4" sau khi xem đợt 3. Đây là đợt cuối của kế hoạch 4 đợt.

**Đã đổi (chưa commit):**
- **11 hộp thoại một kiểu** (chỉ bằng CSS chung, không sửa từng hộp): đầu nền trắng, tiêu đề 16 px, một biểu tượng trong ô màu, nút đóng 32 px; thân cuộn riêng (đầu và chân luôn thấy); chân nền xám nhạt; nút `.btn` cao 36 px; ô nhập trong `.form-group` cùng cỡ, cùng viền, cùng kiểu viền xanh khi đang gõ.
- **Chữ không dấu đã sửa** ở hộp thoại PDF sang Word và PDF sang Markdown (13 chỗ trong `index.html`: "Chon trang cu the", "Phuong phap chuyen doi", "Khuyen dung", "Dong", "Bat dau chuyen"…; 4 chuỗi trong `app.js`).
- **Thông báo nổi** có biểu tượng theo loại, giữ được xuống dòng (trước đây "\n" bị nuốt), nền cảnh báo đậm hơn cho đủ tương phản. Bỏ emoji còn sót trong 7 câu thông báo và 2 dòng trạng thái; sửa các câu còn chỉ chỗ cũ ("bấm 📤 Xuất đề Azota", "chọn mức trên từng thẻ câu") cho khớp bố cục mới.
- **Gỡ mã thừa:** hộp thoại xuất cũ `#export-modal` + `showExportDialog`, `doExport`, `toggleExportMenu`, `closeAllExportMenus`; CSS của nhóm nút nhập / xuất cũ (1.231 ký tự). Nút "Xuất" trong bản xem trước nay mở hộp thoại Xuất mới.
- **Ba lỗi có từ trước, sửa kèm:**
  1. Ô nhập số trang của PDF sang Word hiện sẵn dù chưa tick "Chọn trang cụ thể" (khai `display` hai lần).
  2. Chữ ẩn của KaTeX thoát khỏi vùng cuộn làm trang cao ~14.000 px (mục 7) → `#editor-content, #original-body { position: relative }`; đo lại: 900 px.
  3. **Hai hộp thoại PDF luôn báo "Chưa có Gemini API key … chỉ dùng ODL" dù Thầy đã có khóa:** máy chủ trả khóa đã lưu dưới dạng `***`, mã cũ lại coi `***` (hoặc chuỗi ngắn hơn 6 ký tự) là "chưa có". Nay: có `gemini_api_key` hoặc `niner_router_key` là có khóa. Chỉ sửa dòng ghi chú trên giao diện; phần chuyển đổi phía máy chủ không đổi. Dòng "Gemini Vision (gemini-2.5-flash)" ghi tên model cũ → đổi thành "AI Vision đọc" (tên model thật nằm ở `config.py`).

**Đã kiểm:** `node --check static/app.js`; `chay_kiem_tra.py` 22/22 bộ đạt (231 s); Chrome chạy ẩn, kịch bản `dot4.cjs` **8/8 mục** (mở lần lượt 11 hộp thoại: đủ đầu / thân / chân, nằm trọn màn hình 1440 × 900, không cuộn ngang, nút chân 36–40 px, không còn chữ không dấu, không còn emoji; ô số trang ẩn sẵn; thông báo nổi; bản xem trước → Xuất) và chạy lại `dot3.cjs` 16/16, `dot2.cjs` 32/32 (không hồi quy); đo riêng: hai ghi chú "chưa có khóa" không còn hiện khi đã có khóa.

**CHƯA làm / CHƯA kiểm:**
- Chưa gỡ ~150 chỗ `style=` ghi thẳng trong các hộp thoại (p2w 26, settings 28, p2md 17…): kiểu chung đã thống nhất, nhưng khoảng cách bên trong từng hộp vẫn theo style riêng của nó.
- Chưa gộp hai bảng soát (Azota, Tài liệu bài tập) vào hộp thoại Xuất — vẫn là hai hộp thoại mở tiếp sau nút "Tiếp tục".
- Chưa chạy thật một lượt PDF sang Word / PDF sang Markdown / Tách hình / Tách bản từ hộp thoại mới (chỉ mở và soát giao diện); chưa lưu thử Cài đặt.
- Chưa quét chữ không dấu ở các thông báo lỗi hiếm gặp ngoài 11 hộp thoại (chỉ quét phần chữ đang hiện khi mở từng hộp).
- Thầy đã xem và duyệt; các mục "chưa chạy thật" ở trên vẫn chưa chạy.

**Ảnh:** `dot-4/sau-p2w-modal.png`, `sau-settings-modal.png`, `sau-azota-modal.png`, `sau-tl-modal.png`, `sau-scope-modal.png`, `sau-save-meta-modal.png`, `sau-thong-bao.png`. Bản sao trước khi sửa: scratchpad phiên (`*.truoc-dot4.*`).

## 12. Sau 4 đợt — việc còn lại (chưa ai giao)

- Thầy dùng thật một buổi (nhập đề → giải → duyệt mức độ → xuất) rồi góp ý; mọi thứ ở trên mới kiểm bằng trình duyệt chạy ẩn.
- Thầy quyết: thanh công cụ dạng tab kiểu Word (góp ý ChatGPT) có cần không, sau khi đã dùng ngăn phải.
- Gỡ `style=` ghi thẳng, gộp các lớp nút còn lại (`tb-btn`, `tl-btn`, `ed-btn`, `q-act-btn`, `q-edit-btn`) về một lớp; ngăn phải thu gọn được; tab File gốc trong ngăn phải.
- Commit: toàn bộ 4 đợt + GĐ 2 tài liệu bài tập đang nằm chưa commit trong thư mục làm việc.
