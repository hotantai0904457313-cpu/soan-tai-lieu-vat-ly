# Giao diện mới cho app soạn tài liệu — hướng thiết kế Thầy ĐÃ DUYỆT 25/12/2026 · cả 4 đợt Thầy đã duyệt (đợt 4 duyệt 25/12/2026) · đã commit `9f98606`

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

## 13. Đợt 5 — nhóm A: chạy thật các chức năng ở vị trí mới (25/12/2026) — Thầy ĐÃ DUYỆT 25/12/2026 · đã commit

Bốn đợt trước chỉ kiểm bằng trình duyệt chạy ẩn với một đề đã giải sẵn. Đợt này bấm thật từng chức năng từ vị trí mới (Chrome chạy ẩn 1440 × 900, bấm chuột và gõ phím thật, máy chủ và AI thật), hỏng chỗ nào sửa chỗ đó. Bố cục không đổi.

**Tình trạng AI lúc thử (quan trọng — không phải lỗi giao diện):** cả hai tài khoản Antigravity trong 9Router (`hotantai…`, `phucluilum…`) đều bị Google trả **403** với `ag/gemini-3-flash` và `ag/gemini-3.8-flash-tiered`; lần gọi thành công cuối trong nhật ký 9Router là 23:27 ngày 24/12. Vì vậy mọi lượt AI sáng 25/12 (nhập đề, giải, mức độ, PDF→Word, PDF→Markdown) thực ra chạy bằng **khóa Gemini trực tiếp** của Thầy (app tự chuyển, có báo vàng "đã tự chuyển sang khóa Gemini của Thầy"). Hai việc không có đường dự phòng nên lỗi: **Nhận xét đề** (trả "Lỗi: 9Router lỗi 503 … 403") và phần AI của **Tách hình theo câu** (tự lùi về "nhận diện cục bộ"). Để khỏi đốt hạn mức ngày của khóa trực tiếp, hai công cụ PDF chỉ chạy 2 trang và 1 trang.

### 13.1 Đã chạy thật — kết quả

| Việc | Kết quả |
|---|---|
| **Nhập đề bằng nút Nhập đề (cột trái)** với `de_chu_28cau.pdf` | Chọn file → hộp chọn trang → nhập cả file: 64 s, **28 câu (18 + 4 + 6)**, đủ 4 phương án mọi câu trắc nghiệm, 2 hình, thông báo "Đã nhập … (28 câu)"; nút File gốc mở đúng PDF vừa nhập |
| **Lưu vào Thư viện** (nút Lưu → hộp Thông tin) | Có id, thanh trên đổi tên + "Đã lưu lúc hh:mm", huy hiệu Lớp 12; mở lại từ Thư viện bằng chuột được |
| **Kéo-thả file thật** vào màn hình bắt đầu (qua giao thức của Chrome, như kéo từ Explorer) | Vùng thả đổi kiểu khi rê; thả PDF → hộp chọn trang; tick "chọn trang" + gõ 1 → nhập thật riêng trang 1 (8 câu); thả file `.txt` → chỉ báo "Không nhận ra loại file" |
| **Giải toàn đề** | 37 s, **28/28 câu có lời giải**, không câu nào "không giải được", lời giải hiện dần ("đã xong 1 / 16 / 22 / 28 câu"), công thức dựng đủ |
| **Giải lại** một câu từ ngăn phải | 12 s; nút trên thẻ khoá trong lúc chạy; dòng trạng thái ngăn phải đổi "chưa có" → "có" |
| **Nhận xét đề** | Lời gọi chạy, nhưng 9Router trả 403 → chỉ thấy câu báo lỗi; **chưa thấy một bản nhận xét thật** (xem 13.3) |
| **AI nhận diện mức độ** (tab Cả tài liệu) | 47 s, 28 câu có đề xuất (40 ý: NB 10 · TH 30), nhãn đề xuất hiện trên thẻ |
| **Duyệt theo AI** → **Hoàn tác** → duyệt lại | 40/40 ý duyệt, nhãn chuyển sang đã duyệt, Hoàn tác trả về 0, duyệt lại được; câu Đúng–Sai ở ngăn phải hiện mức từng ý a)–d) |
| **Hộp thoại Xuất — đủ 5 kiểu** | Đề cho học sinh PDF (6 trang) + Word; Bản đáp án PDF (7 trang, không lộ LaTeX thô) + Word (`soat_word.py` sạch); Bảng đáp án Excel (32 hàng); Tài liệu bài tập qua bảng soát → 3 file (Bản gốc, Bản HS không còn lời giải, Bản GV), bộ soát bộ ba sạch, mức độ in 40 ý; Đề Azota qua bảng soát → `_Azota.docx` 28 câu, mức độ ghi 40/40 ý, `soat_word.py` sạch |
| **Tách bản HS / GV** (Công cụ) với Bản gốc vừa xuất | "Kiểu đoạn còn nguyên", ra Bản HS (bỏ 59 đoạn) + Bản GV (bỏ 31 đoạn), bộ soát ổn, tải về được |
| **Tách hình theo câu** với file Word bản đáp án | "Xong: 3 câu · 3 hình (nhận diện cục bộ — AI không dùng được)", tải được file |
| **PDF sang Word** (trang 1–2 của `de_chu_28cau.pdf`) | 37 s, hộp không còn báo "chưa có khóa", hàng trạng thái chạy đúng, "Máy đã soát công thức: không thấy lỗi", tải về được, `soat_word.py` sạch |
| **PDF sang Markdown** (trang 1 của `de_scan_3trang.pdf`) | 27 s, tải về được file `.md` — nhưng nội dung bị bọc trong JSON (xem 13.4) |
| **Cài đặt → Lưu mà không đổi gì** | Hai ô model hiện đúng model đang lưu, khóa hiện `***`; sau khi Lưu, bảng `settings` trong CSDL giống hệt từng giá trị (22 mục) |
| **Ngăn phải** với Ví dụ, câu ghép, Đúng–Sai | Đổi Ví dụ ↔ Câu từ ngăn phải; câu ghép chọn câu đầu / câu sau đúng; "Giải lại" câu sau của nhóm có gửi kèm dữ liệu + hình chung; xoá ý d) rồi thêm lại bằng nút "Ý d)" ở ngăn phải |
| **Phím Tab** | Thanh trên → cột trái → đầu ngăn → thanh AI → định dạng → thẻ câu; vào thẻ nào thì ngăn phải chọn câu đó |
| **Cửa sổ hẹp** 1100 / 1000 / 900 / 800 px | Không tràn ngang, nút Xuất còn trong màn hình; vùng soạn còn 716 / 616 / 516 / 416 px |

Kịch bản (lượt đầu, trước khi sửa): `a1.cjs` 11/11 · `a2.cjs` 10/12 (hai mục trượt là hai lỗi thật: giải xong vẫn ghi "Đã lưu", ô nhận xét không đóng được — đã sửa) · `a3.cjs` 9/10 và `a4.cjs` 8/10 (ba mục trượt đều do kịch bản kiểm sai: đếm hàng bảng Azota sai bộ chọn, file tải về trùng tên bị ghi đè, câu thông báo của PDF sang Markdown khác chữ — đã soát lại bằng tay, chức năng chạy đúng) · `a5.cjs` 11/16 → sau khi sửa **16/16** · `a6.cjs` (kiểm lại các chỗ đã sửa) **9/9**. Hồi quy: `dot2.cjs` 32/32, `dot3.cjs` 16/16, `dot4.cjs` 8/8. `node --check static/app.js`; `chay_kiem_tra.py` **22/22 bộ đạt (274 s)**. Không lỗi JS.

### 13.2 Lỗi nhặt được và ĐÃ SỬA

| Lỗi | Sửa |
|---|---|
| Nhập đề xong, thanh trên và ô tiêu đề ghi mã tạm 32 ký tự (`c970f2fe…`) thay cho tên tài liệu (có từ trước, nay lộ rõ vì thanh trên in tên to) | `handleFileImport`: tiêu đề là mã tạm → lấy tên file Thầy vừa chọn |
| **Giải toàn đề xong thanh trên vẫn ghi "Đã lưu"** (lời giải chưa nằm trong Thư viện; đóng app không được hỏi) — có từ trước | `solveAll` gọi `markUnsaved()` khi có lời giải mới |
| Ô **Nhận xét đề** không có nút đóng, không giới hạn chiều cao, mất xuống dòng, lỗi của AI hiện như một nhận xét bình thường | Ô có đầu đề + nút đóng, cao tối đa 26 % màn hình rồi cuộn riêng, giữ xuống dòng, dựng công thức; chữ "Lỗi: …" tô kiểu lỗi; mở tài liệu khác thì ô cũ tự đóng (`showAIReview`, `hideAIReview`, `.rv-*`) |
| **Xuất Word**: bản học sinh và bản đáp án lưu vào Downloads **cùng một tên** (`<tiêu đề>.docx` — bản sau đè bản trước), và thông báo không ghi nơi lưu | `app.py` `api_export_word`: tên có `_HocSinh` / `_DapAn` như đường PDF, trả `X-Saved-Dirs` |
| Câu trong nhóm ghép: ngăn phải ghi "Hình: không có" dù nhóm có hình chung; bấm vào khối dữ liệu dùng chung không chọn câu nào | Dòng Hình ghi "n hình dùng chung" + thêm dòng "Dữ liệu dùng chung: Câu 3, 4"; bấm / đặt con trỏ vào khối → chọn câu đầu nhóm |
| Phím Tab lạc vào Thư viện và ngăn File gốc đang đóng (9 điểm dừng không nhìn thấy) | Hai vùng đó `visibility: hidden` khi đóng; vào thẻ câu đầu tiên còn 27 lần Tab (trước 37) |
| Từ thẻ câu tới ngăn phải bằng Tab phải đi qua mọi câu phía sau (hơn 400 lần nhấn) | Phím **F6** nhảy giữa câu đang chọn và ngăn phải (`ctxJump`) |
| Ô lời dẫn của phần: không có viền khi đang gõ; sửa lời dẫn không báo "chưa lưu" | Lớp `.sec-intro` + `markUnsaved()` |
| Cửa sổ hẹp: đầu ngăn soạn xuống 2 dòng ("File gốc", "28 câu" gãy chữ) | Tên ngăn co lại bằng dấu …, huy hiệu và nút không xuống dòng (`.ph-title`) |
| Thông báo nổi nhận chuỗi như HTML (tên file / lỗi máy chủ có `<`, `&` có thể thành thẻ) | `showToast` ghi chữ thuần, vẫn giữ xuống dòng |
| Bảng soát Tài liệu bài tập còn chỉ nút đã gỡ ("bấm ✂ Tách bản HS / GV…") | Đổi thành "vào mục Công cụ (cột trái) → Tách bản HS / GV" |

File đổi: `static/app.js` (+66), `static/style.css` (+24), `templates/index.html` (2 dòng), `app.py` (đường xuất Word). Không đổi `id`, tên hàm cũ, `core/`, prompt, model.

### 13.3 CHƯA làm / CHƯA kiểm (nói thẳng)

- **Chưa thấy một bản Nhận xét đề thật**: 9Router 403 và việc này không có đường dự phòng sang khóa Gemini. Ô nhận xét mới chỉ kiểm với (a) câu báo lỗi thật và (b) một bản nhận xét mẫu 30 dòng do kịch bản trả thay máy chủ.
- **Chưa chạy lượt nào qua 9Router thành công** — mọi lượt AI đều đi khóa Gemini trực tiếp. Giải toàn đề qua 9Router có hiện chữ dần (stream) hay không: chưa thấy lại.
- PDF sang Word chỉ 2 trang, PDF sang Markdown chỉ 1 trang (giữ hạn mức ngày của khóa trực tiếp); nhánh **Word** và **ảnh** của nút Nhập đề chưa nhập thật (mỗi nhánh tốn thêm một lượt AI) — mới kiểm hàm nhận loại file.
- Ba chỗ sửa "tên tài liệu sau nhập", "báo chưa lưu sau khi giải", "ô nhận xét dài" được kiểm bằng cách cho kịch bản trả lời thay máy chủ (không tốn lượt AI); trước khi sửa thì đã thấy lỗi bằng lượt chạy thật.
- Kéo-thả: đã dùng lệnh kéo file của Chrome (gần với kéo thật), vẫn chưa phải bàn tay Thầy kéo từ Explorer. Chưa thử trên màn hình thật của Thầy (Ctrl+F5).
- Cửa sổ 800 px vùng soạn chỉ còn 416 px (ngăn phải chiếm 300 px) — dùng được nhưng chật; lời giải triệt để là ngăn phải thu gọn được (nhóm B).
- Ô "ⓘ" trong cột Mức độ của bảng soát Azota nằm dòng riêng dưới 4 nút mức (mỗi hàng cao gấp đôi) — có từ trước, chưa đụng.
- Chưa có ảnh "trước" của cửa sổ hẹp (ảnh bị chụp đè sau khi sửa).

### 13.4 Nhặt được nhưng NGOÀI phạm vi giao diện — chưa sửa, cần Thầy quyết

1. **9Router: hai tài khoản Antigravity đều 403** (xem đầu mục). Cần Thầy vào dashboard 9Router đăng nhập lại / kiểm tài khoản; cho tới lúc đó app chạy bằng khóa Gemini trực tiếp (chậm hơn, hạn mức ngày có hạn) và Nhận xét đề không dùng được.
2. **(ĐÃ SỬA 25/12/2026: chỉ ép trả JSON khi lời dặn xin JSON — `_vision_call_one` trong `core/pdf_to_word.py`)** **PDF sang Markdown qua khóa Gemini trực tiếp trả file bọc JSON** (`{"page_content": "## 3.2 …"}`) thay vì Markdown thuần — bộ đọc `convert_pdf_to_markdown` trong `core/pdf_to_word.py` không gỡ lớp bọc này. Mẫu thật đã lưu ở thư mục ghi chú chung của nhóm phiên (`mau-p2md-bi-boc-json-25-12.md`).
3. **(ĐÃ SỬA 25/12/2026: `_ReviewRoute` trong `core/ai_solver.py`, thử thật trên app — 9Router không gọi được thì tự sang khóa Gemini trực tiếp, có thông báo vàng)** Nhận xét đề không có đường dự phòng khi 9Router lỗi (`review_document` trả thẳng "Lỗi: …") — khác các luồng khác đã tự chuyển khóa. Nhặt thêm lúc thử thật, CHƯA sửa (phải đổi lời dặn AI): đề gửi đi chỉ có câu dẫn, không kèm phương án A–D / ý a–d, nên AI báo oan "thiếu các phương án lựa chọn".
4. **(ĐÃ SỬA 25/12/2026: mỗi lần xuất đúng một file — `send_export` trong `app.py`, `nhanFileXuat` trong `app.js`, `test_file_xuat.py`)** Xuất PDF / Word / Azota: máy chủ chép một bản vào Downloads VÀ trình duyệt cũng tải về một bản (trên Chrome thật của Thầy sẽ thành hai file, bản sau có đuôi "(1)") — hành vi có từ trước, đổi thì đổi cách dùng nên chưa đụng.

### 13.5 Ảnh và dọn dẹp

Ảnh ở `dot-5/`: `truoc-ten-tai-lieu-la-ma-tam.png` → `sau-ten-tai-lieu-theo-ten-file.png`; `truoc-o-nhan-xet-khong-dong-duoc.png` → `sau-o-nhan-xet-bao-loi.png`, `sau-o-nhan-xet-dai.png`; `truoc-giai-xong-van-ghi-da-luu.png`; `sau-cau-ghep-ngan-phai.png`; `sau-cua-so-900.png`, `sau-cua-so-800.png`; chín ảnh `chay-that-*.png` (kéo-thả, nhập xong + File gốc, mức độ Đúng–Sai, xuất tài liệu, bảng soát Azota, tách bản, tách hình, PDF sang Word, PDF sang Markdown).

Sau khi thử: Thư viện rỗng (5 tài liệu thử đã xoá), kho đề `data/uploads/originals` đúng 140 file, Downloads trở lại đúng 1516 file như lúc bắt đầu (15 file thử đã xoá), `data/exports` chỉ còn file có từ trước, ảnh / thư mục tải lên / bản sao lưu / bộ nhớ đệm trang / dòng nhật ký thời gian của các lượt thử đã xoá; bảng `settings` và `ai_history` giống hệt lúc đầu. Kịch bản `a1.cjs`–`a6.cjs` + `lib.cjs` ở thư mục tạm của phiên (`…\Temp\claude\s\174593397732\scratchpad\chup\`, có thể bị dọn).

**Việc kế (nhóm B — chỉ làm sau khi Thầy duyệt nhóm A):** ngăn phải thu gọn / mở lại được; gỡ `style=` ghi thẳng trong 11 hộp thoại; quét chữ không dấu và emoji trong thông báo lỗi hiếm gặp; trình Thầy phương án (kèm ảnh) cho việc gộp hai bảng soát vào luồng Xuất và tab File gốc trong ngăn phải.

## 14. Đợt 5 — nhóm B: ngăn phải thu gọn, hộp thoại một nhịp, chữ còn sót (25/12/2026) — Thầy ĐÃ DUYỆT 25/12/2026 · đã commit

### 14.1 Đã làm

| Việc | Kết quả |
|---|---|
| Ngăn phải thu gọn / mở lại | Nút ở cuối hàng tab. Thu gọn: ngăn 340 → 40 px, vùng soạn 1016 → 1316 px (màn hình 1440). Dải hẹp ghi câu đang chọn ("Câu 5"); bấm vào là mở lại. Nhớ lựa chọn qua lần mở sau (`localStorage ngan_phai_an`). F6 tự mở ngăn nếu đang thu gọn |
| Gỡ `style=` trong 11 hộp thoại | 130 chỗ → 0 (cả trang còn 21, đều ngoài hộp thoại). Thay bằng một bộ lớp chung cuối `style.css` (`.hop-tha`, `.ghi-chu`, `.goi-y`, `.hang`, `.o-tick`, `.luoi-2`, `.an-san`…). 7 hộp có lớp `.nhip`: mọi khối cách nhau 12 px (trước: 6–26 px, mỗi hộp một kiểu). Cỡ hộp còn 4 mức: 520 · 640 · 820 · 1100 (riêng hộp Xuất 780 như cũ) |
| Chữ không dấu | Quét hết `app.js`: không còn chuỗi nào |
| Ký hiệu / emoji | Bỏ "↶", "ⓘ" trong thông báo; chữ trạng thái máy chủ gửi về có ⏳ / ⚠️ được bỏ emoji khi hiện (không đụng `core/`) |
| Chỉ dẫn đã sai so với app hiện nay | Khởi động 9Router: `9router --no-browser` (trước chỉ vào thư mục đã xoá) ở Cài đặt và ở thông báo lỗi; tên model dự phòng ở Cài đặt; "nút Thông tin trên toolbar" → bấm vào tên tài liệu; "ngay trên thẻ câu" → ngăn phải |
| Lỗi có từ trước, nhặt được khi so ảnh | Bảng soát Tài liệu bài tập: 5 ô "Dòng kẻ mặc định" không nhìn thấy con số (lề trong che mất) → đã hiện đủ |

File đổi: `templates/index.html`, `static/app.js`, `static/style.css`, `static/icons.svg` (thêm `i-ngan-phai`). Không đổi `id`, tên hàm cũ, `core/`, prompt, model.

**Quy ước thêm:** không ghi `style=` trong `index.html`; hộp thoại mới dùng `<div class="modal-body nhip">` và các lớp trên. Khối ẩn sẵn dùng `.an-san`; phần tử mà JS hiện bằng `style.display = ''` thì phải dùng thuộc tính `hidden`.

### 14.2 Đã kiểm

- 22/22 bộ kiểm tra đạt (198 s, chạy hai luồng: `test_digital_regression.py` riêng, 21 bộ kia nối nhau; tiêu chí như `chay_kiem_tra.py`). Sau đó chỉ sửa thêm một luật CSS (ô dòng kẻ).
- Chrome chạy ẩn: thu gọn ngăn phải 8/8 (1440, 1100, 800 px; tải lại trang; F6; đang mở File gốc); 11 hộp thoại đều nằm trọn màn hình 1440 × 900, không cuộn ngang; ẩn / hiện các khối và chữ trạng thái 2/2; ô dòng kẻ 1/1. Hồi quy: đợt 2 32/32, đợt 3 16/16, đợt 4 8/8, ngăn phải + phím Tab 16/16.

### 14.3 CHƯA kiểm / CHƯA làm

- Không gọi AI lượt nào trong nhóm này; Nhận xét đề vẫn chưa thấy bản thật (9Router 403 — mục 13.4).
- Các cảnh báo trong hộp PDF sang Word (thiếu Java, thiếu khóa) chỉ kiểm lúc ẨN — máy này đủ điều kiện nên chúng không hiện.
- Chưa mở hộp thoại ở cửa sổ hẹp dưới 1440 px sau khi đổi cỡ hộp (luật "tối đa 95 % bề ngang" giữ nguyên).
- Một số lỗi máy chủ trả thẳng chữ tiếng Anh của Python (`str(e)` trong `app.py`) — chưa dịch.
- Chưa xem trên màn hình thật của Thầy (Ctrl+F5).

### 14.4 Hai phương án đã trình (Thầy chọn việc 1 = A "Một màn hình" ngày 25/12/2026, đã làm — mục 15; việc 2 giữ như hiện nay)

**Việc 1 — Gộp hai bảng soát (Azota, Tài liệu bài tập) vào hộp Xuất.** Hiện nay chọn kiểu ở hộp Xuất → bấm → hộp đó đóng, hộp soát khác mở ra; muốn đổi kiểu phải đóng và bấm Xuất lại (`pa-gop-0-hien-nay-buoc-1.png`, `-buoc-2.png`).

| | A. Một màn hình | B. Hai bước |
|---|---|---|
| Ảnh | `pa-gop-2-mot-man-hinh-azota.png`, `pa-gop-2-mot-man-hinh-tai-lieu.png` | `pa-gop-1-hai-buoc.png` |
| Cách dùng | Cột trái 5 kiểu, bên phải là tuỳ chọn / bảng soát của kiểu đang chọn, một nút Xuất | Như hiện nay, thêm dòng "1. Chọn kiểu › 2. Soát và xuất" và nút "Chọn kiểu khác" |
| Được | Đổi kiểu bằng một cái bấm; cả 5 kiểu dùng giống nhau | Sửa ít, bảng soát giữ nguyên bề ngang |
| Mất | Bảng soát Azota hẹp đi khoảng 110 px; sửa mã nhiều hơn | Vẫn hai màn hình nối nhau |

Khuyến nghị: **A**. Khi làm sẽ xếp ô thông tin của cột Mức độ lên cùng hàng với 4 nút mức, để mỗi câu thấp lại.

**Việc 2 — Tab File gốc trong ngăn phải.**

| | A. Giữ như hiện nay | B. Thành tab thứ ba của ngăn phải |
|---|---|---|
| Ảnh | `pa-file-goc-1b-ngan-trai-ngan-phai-thu-gon.png` (ngăn phải thu gọn), `pa-file-goc-1-ngan-trai-nhu-hien-nay.png` | `pa-file-goc-2-tab-ngan-phai-rong.png`; ở bề rộng 340 px chữ quá nhỏ: `pa-file-goc-2a-tab-ngan-phai-340.png` |
| Vùng soạn khi đang đối chiếu | 719 px (ngăn phải thu gọn) | 756 px (ngăn phải phải nở ra 600 px) |
| Được | Vừa xem file gốc vừa chỉnh mức độ / dòng kẻ được | Bớt một vùng và một nút |
| Mất | Màn hình có lúc ba vùng | Đang xem File gốc thì không thấy Câu đang chọn; ngăn nở / co mỗi lần đổi tab |

Khuyến nghị: **A, không đổi** — ngăn phải thu gọn được rồi thì chỗ soạn hai bên gần bằng nhau.

### 14.5 Ảnh và dọn dẹp

`dot-5/`: `b-ngan-phai-thu-gon.png`, `b-ngan-phai-thu-gon-800px.png`; `b-hop-thoai-truoc-sau-1..3.png` (trái = trước, phải = sau); `pa-*.png` (phương án). Thư viện rỗng, kho đề 140 file, Downloads 1516 file như lúc đầu; các bản sao lưu `data/backups/doc_*.bak.json` mang tên "[THỬ ĐỢT …]" đã xoá.

## 15. Đợt 5 — gộp hai bảng soát vào hộp Xuất, "một màn hình" (25/12/2026) — Thầy ĐÃ DUYỆT 25/12/2026 · đã commit

### 15.1 Cách dùng mới

Bấm **Xuất** → cột trái 5 kiểu, bên phải là tuỳ chọn hoặc bảng soát của kiểu đang chọn, một nút Xuất ở góc dưới. Đổi kiểu bằng một cái bấm; ô Thầy đã gõ giữ nguyên tới khi đóng hộp. App nhớ kiểu dùng lần trước nên lần sau vào thẳng bảng soát đó.

- **Tài liệu bài tập:** nút ghi "Xuất 3 bản / 2 bản / 1 bản" theo số bản đang tick; xuất xong hộp ở lại, danh sách file và kết quả bộ soát hiện ngay trong mục; có nút "Tách bản HS / GV…" ở chân hộp.
- **Đề Azota:** mỗi câu một hàng (37 px, trước 56 px) vì nút "Theo AI" và nút căn cứ đã lên cùng hàng với 4 mức. Cả mục cuộn một thanh, tiêu đề PHẦN dính trên đầu. Phần hướng dẫn dài gập lại ở "Cách dùng bảng soát này".
- Mức độ duyệt ở mục này thấy ngay ở mục kia. Đổi kiểu thì nút Hoàn tác của lần "Duyệt tất cả" bên Azota tắt (tránh hoàn tác đè lên mức vừa sửa ở mục khác).
- Khi hộp Xuất đang mở, thông báo nổi hiện ở góc TRÁI dưới (trước đè lên nút Xuất). Máy chủ báo lỗi thì hiện tại chỗ kèm nút Thử lại.
- Cửa sổ ≤ 1100 px: cột kiểu chỉ còn biểu tượng.

### 15.2 Cho người sửa mã

`#tl-modal` và `#azota-modal` không còn là hộp thoại mà là hai `<section class="xuat-muc">` trong `#xuat-modal` (giữ id cũ; bỏ `#tl-export-btn`, thay bằng `#xuat-go`). `openAzota()` / `openTL()` = `openXuat('azota' | 'tailieu')`. `xuatNap()` soát đề mỗi lần chọn kiểu rồi mới hiện mục; kết quả về muộn bị bỏ (`xuatLuot`); giá trị mặc định chỉ điền lần đầu trong một lần mở (`xuatDaNap`). `closeModal('xuat-modal')` vẽ lại thẻ câu khi đáp án / mức độ đã đổi, kể cả khi đóng bằng cách bấm ra ngoài (trước đây bấm ra ngoài thì editor không vẽ lại).

### 15.3 Đã kiểm / CHƯA kiểm

- Đã kiểm (Chrome chạy ẩn): luồng 5 kiểu 10/10, mức độ và đáp án 9/9, xuất thật 3 bản + Azota + bảng đáp án 4/4; hồi quy đợt 2 32/32, đợt 3 16/16, đợt 4 8/8, ngăn phải 16/16 + 8/8 (kịch bản đợt 2 và 4 đã đổi kỳ vọng theo hộp mới). 22 bộ kiểm tra: 22/22 đạt (307 s, chạy lúc máy đang bấm thử song song; sau đó chỉ sửa thêm CSS).
- Chưa kiểm: bấm "AI nhận diện mức độ" từ trong hộp mới bằng AI thật (hàm gọi AI không đổi; tránh tốn lượt); đề Azota có câu ghép / tự luận trong hộp mới; màn hình thật của Thầy (Ctrl+F5).

Ảnh: `dot-5/c-hop-xuat-*.png`.
