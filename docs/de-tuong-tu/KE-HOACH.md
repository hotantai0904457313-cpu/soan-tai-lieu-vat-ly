# Kế hoạch: tạo câu tương tự, đổi số liệu

> Lập 26/12/2026. Giai đoạn 0: Thầy đã DUYỆT (mục 13). Giai đoạn 1: Thầy đã DUYỆT (mục 14). Giai đoạn 2: Thầy đã DUYỆT (mục 15). Giai đoạn 3: Thầy đã DUYỆT (mục 16). Giai đoạn 4: Thầy đã DUYỆT (mục 17). Bảy câu ở mục 12 Thầy đã chốt.
> Số đo ở mục 1–10 lấy từ tài liệu Bài 16 của Thầy (140 câu) và một bản thử chạy ngoài app.
> Kí hiệu: **[đo]** đã chạy mã, **[đọc]** đọc mã nguồn hoặc nguồn web, **[ước]** ước tính hay suy đoán.

## 1. Kết luận

1. **App chưa có chức năng này.** Các mảnh dùng lại được thì có sẵn (mục 2).
2. **AI không được tự chọn số và tự tính đáp án.** AI chỉ đọc câu gốc và viết ra một *khuôn* (biến, công thức, lỗi sai điển hình). Mã chọn số, tính đáp án, vẽ hình và kiểm lại.
3. Trong Bài 16, **81/140 câu (58 %) đổi được số hoặc hệ số**; 58 câu (41 %) là câu định tính hay biểu thức chữ, không có số để đổi; 1 câu hỏng nguồn. App phải nói rõ câu nào giữ nguyên, không im lặng.
4. Bản thử trên 3 khuôn cho 653, 173 và 15 bộ số hợp lệ; hình vẽ lại đọc ngược ra đúng số liệu đã chọn. **[đo]**

## 2. App đang có gì

Tìm "tương tự, đổi số, biến thể, sinh đề, tạo đề, trộn đề" trong `app.py`, `core/`, `static/`, `templates/`: không có chức năng nào. 43 điểm cuối trong `app.py` không có cái nào tạo câu mới; bảng Công cụ chỉ có PDF sang Word, PDF sang Markdown, Tách hình, Tách bản. **[đọc]**

| Dùng lại được | Ở đâu | Để làm gì |
|---|---|---|
| Bộ tính biểu thức an toàn `tinh()`, đọc số trong phương án `so_cua()`, kiểm đáp án `kiem_mot()` | `skill/tong-hop-de-on/scripts/th_xuat.py:40, 56, 90` | tính và kiểm; phải thêm giới hạn luỹ thừa (`9**9**9` hiện không bị chặn) |
| So hai câu "chỉ khác số liệu" `so_cap()` | `th_loc.py:77` | xác nhận câu mới đúng là bản đổi số. Thử với ví dụ 1: trả về "chỉ khác số liệu" **[đo]** |
| Đường gọi AI tự chuyển khóa, prompt riêng, gửi kèm hình | `core/ai_solver.py` `_SolveRoute`; mẫu làm theo: `core/muc_do.py` `_LevelRoute` | rút khuôn, giải lại |
| Phạm vi đã học, băm nội dung câu | `core/muc_do.py` `context_block`, `content_hash` | khuôn không vượt chương trình; nhận ra câu đã có khuôn |
| Đọc đáp án trong lời giải AI | `core/azota_export.py` `ai_mcq`, `ai_tf`, `ai_short` | đối chiếu lần giải thứ hai |
| Vẽ bảng ra ảnh | `core/exporter.py:494` | bảng số liệu mới |
| Bộ vẽ hình lực / vectơ cho lời giải (`core/ve_vecto.py`) | có từ 26/12/2026 | **dùng chung**, chỉ thêm loại "đồ thị" và "bảng"; không viết bộ vẽ thứ hai |

Skill `tong-hop-de-on` có mục "câu soạn mới", nhưng Claude phải viết tay từng câu trong `kho/SM.json`, không có khuôn, không có khoảng giá trị.

## 3. Người khác làm thế nào

| Nguồn | Điều rút ra |
|---|---|
| Gierl & Lai, ba bước: mô hình kiến thức → khuôn câu → máy lắp [1] | tách "hiểu câu" khỏi "sinh số" |
| Chen 2025, ngân hàng bài Vật lí đẳng cấu [2] | lệnh đơn giản "viết 10 câu tương tự": phần lớn đáp án sai (đáp 140 kg, đúng 148,6 kg). Chia bước và tính bằng Python thì tốt, nhưng 6/20 bài vẫn sai công thức trong lời giải; bộ có hình có 3 bài mà phương án nhiễu trùng đáp án đúng |
| Liu, Chen 2026 [3] | 11/15 bộ (73 %) có độ khó đồng đều khi học sinh làm thật → đổi số vẫn có thể đổi độ khó |
| GSM-Symbolic [4] | mỗi khuôn phải thoả hai phép thử: số gốc thoả mọi ràng buộc, và khuôn tính ra đúng đáp án gốc; câu nào chưa đủ hai model giải đúng thì người xem lại |
| Numbas [5], STACK [6] | điều kiện trên bộ biến, bốc lại tới khi thoả; người dạy xem và loại từng biến thể **trước** khi giao |
| PrairieLearn [7] | cùng hạt giống ra cùng biến thể; hình vẽ từ chính bộ tham số của đề |
| R/exams [8] | thử 100 lần mỗi khuôn. Từng lộ lỗi: đáp án đúng không bao giờ là số lớn nhất hay nhỏ nhất, học sinh đoán được |

## 4. Soi tài liệu Bài 16

Đã đọc và phân loại cả 140 câu; 25 câu trong bảng dưới soi kĩ (số trong ngoặc là thứ tự câu trong tài liệu). Chủ đề khác sẽ có tỉ lệ khác.

| Nhóm | Số câu | Câu soi kĩ | Nhận xét |
|---|---|---|---|
| A. Có số, đổi được ngay | 63 (45 %) | 8, 12, 36, 67, 76, 88, 102, 107, 129, 137 | đáp án có khi là "10 cm tiến lại gần" (8) hay kèm hướng, dấu (12, 36): khuôn phải tính cả phần chữ |
| B. Có số và phải vẽ hình | 5 (4 %) | 10, 21, 34, 134 | số nằm **trong hình**, đề không nhắc: 54° ở câu 21; AI phải đọc hình mới rút được khuôn |
| C. Chỉ có hệ số tỉ lệ | 13 (9 %) | 73, 93, 138 | đổi hệ số được, nhưng ε = 81 phải là số chính phương |
| D. Biểu thức chữ | 9 (6 %) | 28, 40 | không có số; giữ nguyên |
| E. Định tính, phát biểu | 49 (35 %) | 4, 49, 64, 115, 127, 128 | giữ nguyên ở các giai đoạn đầu |
| Hỏng nguồn | 1 | (câu 83) | công thức thành ảnh, phải sửa đề trước |

- **Đúng–Sai:** 18 câu, 11 câu có số liệu. Trong một câu, ý tính được và ý phát biểu lẫn nhau, nên khuôn làm theo từng ý.
- **Đề gốc cũng sai.** Tính lại 32 câu trắc nghiệm nhóm A: 31 câu khớp đúng một phương án; câu 49 Dạng 2 ra 1,71 N mà phương án in 1,8 N. Ở câu 9, ý a tính ra 0,80 N còn ý c viết "vẫn bằng 1,6.10⁻⁴ N". Bài đúng–sai cuối ghi $q_1 = -2.10^{8}$ C (thiếu dấu trừ ở mũ). Vì vậy khuôn phải tính lại câu gốc trước khi sinh câu mới. **[đo]**
- **Số "chuẩn SGK" chưa chắc thực tế.** Không khí khô chịu tối đa khoảng 3 MV/m [9], nên quả cầu bán kính 1 cm giữ được chừng 33 nC, bán kính 2 cm chừng 0,13 µC. Trong 49 câu máy đọc được trị số điện tích, 35 câu vượt mức của quả cầu 2 cm. Đây là điều Thầy cần quyết (mục 12, câu 1). **[đo]**

## 5. Luồng xử lí

```
câu gốc (chữ + hình)
 → AI rút KHUÔN (JSON)                                    1 lượt AI cho khoảng 4 câu
 → MÃ thử khuôn: thay số gốc vào phải ra đúng đề gốc, đúng đáp án gốc; sai thì hỏi lại 1 lần rồi báo Thầy
 → MÃ chọn số: khoảng thực tế + ràng buộc + đáp án tròn + khác đề gốc     (0 lượt AI)
 → MÃ tính đáp án, phương án nhiễu, Đ/S từng ý, vẽ lại đồ thị / bảng / hình
 → AI giải lại từ đề mới, KHÔNG được thấy đáp án; mã đối chiếu
 → Thầy xem từng cặp cũ | mới, bấm nhận / đổi số khác / bỏ
```

**Khuôn** gồm: `bien` (tên, đại lượng, đơn vị, giá trị gốc) · `suy_ra` · `rang_buoc` · `de` có ô trống `{{r}}` · `dap_an` · `phuong_an` (biểu thức + lỗi sai) hoặc `y` (biểu thức đúng/sai từng ý) · `hinh` (loại + biến dùng) · `loi_giai` có ô trống · `giu_nguyen` (lí do không đổi được). Mọi biểu thức đi qua `tinh()`; khuôn không được chứa mã.

**Chọn số.** Thứ tự lọc: ràng buộc vật lí → khoảng trong kho đại lượng, tính cả đại lượng *suy ra* (chiều dài dây, góc lệch) → đáp án không quá 2–3 chữ số có nghĩa → ít nhất 2 biến khác gốc và đáp án khác gốc. Chọn đều theo *kiểu đáp án* trước, theo số sau. Bản thử cho thấy vì sao: ở khuôn 1, 589/653 bộ có đáp án đúng là số lớn hơn; chọn đều theo kiểu thì còn 48 %. Hạt giống lưu lại, bấm lại ra đúng bộ cũ.

**Phương án nhiễu.** Mỗi phương án gắn một lỗi cụ thể (quên bình phương, nhầm quãng dịch với khoảng cách mới, quên đổi cm). Mã loại bộ số làm hai phương án bằng nhau, nhiễu trùng đáp án đúng, hoặc nhiễu vô lí. Vị trí A–D xáo lại.

**Đúng–Sai.** Ý sai được sinh từ biểu thức của lỗi, không gõ số bừa. Mặc định giữ nguyên mẫu Đ/S của câu gốc. Ý phát biểu giữ nguyên chữ.

**Kiểm hai lần.** (1) Mã tính theo khuôn. (2) AI giải lại trên đề mới, dùng đường gọi khác đường đã rút khuôn nếu có. Hai bên lệch thì câu mang dấu đỏ, không vào đề. Hai lần kiểm không độc lập hoàn toàn: đề mơ hồ thì cả hai có thể cùng hiểu sai, nên Thầy vẫn là người duyệt cuối.

## 6. Kho đại lượng

File `core/kho_dai_luong.json` (đã có, bảng dưới là số liệu lúc lập kế hoạch), Thầy sửa được như `core/chuong_trinh.py`. Mỗi dòng: tên, đơn vị, khoảng, bước nhảy, chủ đề, nguồn, `da_doi_chieu`. Dòng chưa đối chiếu SGK thì câu mới mang ghi chú "khoảng giá trị ước lượng". Giai đoạn 0 cần khoảng 60 dòng; các dòng đã tra được:

| Đại lượng | Khoảng / giá trị | Bước | Nguồn |
|---|---|---|---|
| Điện tích quả cầu nhỏ (R ≈ 1 cm) | 1–30 nC | 1 hoặc bội của 1,6 nC | tính từ 3 MV/m [9] |
| Hằng số điện môi | parafin 2,3 · giấy 3,7 · thuỷ tinh 4–6 · mica 6 · nước 80 | theo chất | [9]; Bài 16 dùng parafin 2, nước 81, dầu hoả lúc 2 lúc 2,1 → theo bảng SGK Thầy dạy |
| e, k_B, ε₀ | 1,602176634.10⁻¹⁹ C · 1,380649.10⁻²³ J/K · 8,8541878188.10⁻¹² F/m | hằng số | CODATA 2022 [10]; trong đề làm tròn như SGK |
| Tốc độ ô tô | khu dân cư tối đa 50–60 km/h; ngoài khu dân cư xe con tối đa 80–90 km/h | 5 km/h | Thông tư 38/2024/TT-BGTVT [11] |
| Nhiệt dung riêng (J/kg.K) | nước 4200 · nước đá 2100 · sắt 440 · đồng 390 · chì 130 | theo chất | Bảng 4.1 SBT Vật lí 12 KNTT, xem qua trang giải bài [12] |
| Con lắc đơn | dài 0,2–2 m; góc lệch ≤ 10° | 5 cm | **[ước]**, cần đối chiếu SGK |
| Từ trường Trái Đất; máy MRI | 25–65 µT; 1,5–3 T | | nguồn thứ cấp [13] |
| Điện lưới | 50 Hz; 220 V | hằng số | Thông tư 39/2015/TT-BCT (tần số); TCVN 7995:2009 (220/380 V) [14] |
| Hệ số ma sát, điện trở suất, chu kì bán rã… | chưa có | | chưa tìm được bảng SGK trên mạng; nhập từ sách của Thầy |

Số liệu là *sự thật của vật cụ thể* (khoảng cách trong nguyên tử hiđrô, phân tử DNA, nhiệt nóng chảy của nước đá) thì **khoá**, chỉ đổi khi đổi cả vật theo bảng tra.

## 7. Làm mới đồ thị, bảng, hình

1. **Đồ thị** (đường thẳng, hình sin, hypebol, gấp khúc v–t, p–V, V–T): khuôn ghi loại đồ thị và tham số; mã vẽ trục, vạch chia, lưới, đường. Sau khi vẽ, mã đọc ngược ảnh rồi so với tham số. Bản thử vẽ 15 đồ thị a–x, sai lệch hệ số góc dưới 0,001 %. **[đo]** Phép đọc ngược không bắt được nhãn trục ghi sai, nên phải kiểm riêng danh sách nhãn.
2. **Bảng số liệu:** tính từng ô từ khuôn, có thể thêm sai số đo có hạt giống; ghi thành bảng Markdown như app đang dùng.
3. **Hình bố trí điện tích, lực, con lắc, mặt phẳng nghiêng, mạch điện đơn giản:** dùng bộ vẽ chung của phần lời giải.
4. **Hình minh hoạ không mang số** (thanh thuỷ tinh, DNA): ~~giữ nguyên hình cũ~~. Thầy yêu cầu đề mới không bao giờ đi với hình cũ,
   nên từ giai đoạn 0 mã cấm hẳn: câu loại này giữ nguyên câu gốc. Thầy chốt 27/12/2026: giữ như vậy, không mở ngoại lệ.
5. **Hình mang số mà chưa vẽ lại được** (ảnh cân điện tử, ảnh chụp dụng cụ): không sinh câu mới, ghi "giữ nguyên vì hình chứa số 45,3 g". Không bao giờ để đề mới đi với hình cũ.

## 8. Ba ví dụ đã kiểm

**Ví dụ 1, trắc nghiệm (Bài 16, Ví dụ 2 Dạng 1).** Gốc: 15 cm; F = 1,8.10⁻⁴ N; F′ = 16,2.10⁻⁴ N; đáp án A, 10 cm.
Mới: *Hai điện tích điểm $q_1$, $q_2$ đặt tại P và Q cách nhau **18 cm** trong không khí, đẩy nhau bằng lực $F = $ **1,2.10⁻⁴ N**. Giữ nguyên vị trí $q_1$, để lực đẩy là $F' = $ **10,8.10⁻⁴ N** thì phải dịch chuyển $q_2$ một đoạn*
- A. 12 cm tiến lại gần $q_1$ (đúng) · B. 6 cm tiến lại gần (nhầm khoảng cách mới với đoạn dịch) · C. 12 cm tiến ra xa (nhầm chiều) · D. 6 cm tiến ra xa (cả hai lỗi).
- Tính tay: F′/F = 9 nên r′ = 18/3 = 6 cm, dịch 18 − 6 = 12 cm. Nếu hai điện tích bằng nhau thì q = √(1,2.10⁻⁴ × 0,18² / 9.10⁹) ≈ 20,8 nC, quả cầu 1 cm giữ được. Python kiểm lần hai bằng phân số: F(6 cm) = 1,08.10⁻³ N, khớp.
- Mã tự loại F′ = 4F: khi đó r′ = r − r′, A trùng B.

**Ví dụ 2, đúng–sai (Bài 16, Phần II câu 2).** Gốc: 3,2 và −4,8 nC; 15 cm.
Mới: *Hai quả cầu nhỏ giống nhau tích điện $q_1 = $ **4,8.10⁻⁹ C** và $q_2 = $ **−8,0.10⁻⁹ C**, đặt trong chân không.*
- a) Quả cầu $q_1$ thiếu 3.10¹⁰ electron. **Đúng** (4,8.10⁻⁹ / 1,6.10⁻¹⁹).
- b) Quả cầu $q_2$ thừa 5.10¹⁰ electron. **Đúng.**
- c) Cho tiếp xúc, điện tích mỗi quả cầu là 1,6.10⁻⁹ C. **Sai** (lỗi quên dấu; đúng là −1,6.10⁻⁹ C).
- d) Sau đó đặt cách nhau 12 cm trong dầu hoả có ε = 2, lực bằng 8,0.10⁻⁷ N. **Đúng**: 9.10⁹ × (1,6.10⁻⁹)² / (2 × 0,12²) = 8,0.10⁻⁷ N.

**Ví dụ 3, trả lời ngắn có đồ thị (bộ đề ôn dao động, câu N2-III-04).** Gốc: đồ thị gia tốc theo li độ của con lắc đơn, x từ −8 đến 8 cm, a từ 2 đến −2 m/s²; tính ra 2,5.
Mới: *Hình bên là đồ thị gia tốc theo li độ của quả cầu con lắc đơn. Tính tần số của con lắc theo đơn vị $\frac{1}{\pi}$ Hz.* Hình mới: x từ **−10 đến 10 cm**, a từ **0,9 đến −0,9 m/s²**. **Đáp án: 1,5.**

![Đồ thị mới do mã vẽ](vd3-do-thi-a-x.png)

- Tính tay: a = −ω²x nên ω² = 0,9/0,1 = 9, ω = 3 rad/s, f = 3/(2π) = 1,5/π Hz.
- Máy đọc ngược ảnh ra ω = 3,00 rad/s.
- Kiểm thực tế: ℓ = 9,8/9 = 1,09 m, góc lệch lớn nhất 5,3°. Đề gốc ứng với ℓ = 0,39 m và góc lệch 11,7°, quá 10° nên không còn là góc nhỏ. Câu mới hợp lí hơn câu cũ.

Hình vectơ kiểu Phần II câu 7 cũng vẽ thử được với số mới ([vd-hinh-vecto.png](vd-hinh-vecto.png): −9, 32, 20 nC; 9 và 12 cm; F₁ = 2,0.10⁻⁴ N, F₂ = 4,0.10⁻⁴ N, F ≈ 4,5.10⁻⁴ N).

## 9. Dữ liệu, điểm cuối, giao diện

- **Bảng mới `khuon`** trong SQLite: băm nội dung câu gốc, khuôn, kết quả thử khuôn, model, ngày. Khoá theo **băm nội dung**, không theo tài liệu, vì Thư viện đang có 0 tài liệu; nhập lại đề cũ vẫn dùng lại khuôn, không tốn AI.
- **`Question.nguon_goc`** mới: id câu gốc, khuôn, hạt giống, bộ số. Phải thêm vào `to_dict` và `from_dict` (`core/document_model.py`), nếu không sẽ mất khi lưu. `Image` thêm `mo_ta` (tham số hình) và thêm vào `_KEYS`.
- **Mã:** `core/tuong_tu.py` (thử khuôn, chọn số, lắp câu), `core/bieu_thuc.py`, `core/kho_dai_luong.json` đã có từ giai đoạn 0; `core/rut_khuon.py` (prompt, bộ đọc JSON) ở giai đoạn 1.
- **Điểm cuối:** `POST /api/tuongtu/khuon` (rút khuôn, báo tiến độ), `POST /api/tuongtu/sinh` (sinh câu, không gọi AI), `POST /api/tuongtu/kiem` (giải lại), `GET/PUT /api/kho-dai-luong`.
- **Giao diện:** ngăn phải "Câu đang chọn" thêm nút **Tạo câu tương tự**; bảng Công cụ thêm **Tạo đề tương tự**. Hộp thoại hai cột: câu gốc | câu mới, số đổi được tô màu, dưới là phép tính và khoảng thực tế; mỗi câu có Nhận, Đổi số khác, Giữ câu gốc. Đầu hộp ghi "đổi 16 · giữ nguyên 11 · cần xem 1".
- Kết quả ra **tài liệu mới** "… – Đề 2" có sẵn đáp án, dùng ngay các đường xuất hiện có. File Word gốc có MathType: câu mới là LaTeX nên phải qua VPT hoặc AIOMT.

## 10. Kiểm thử và chi phí

`test_tuong_tu.py` không gọi AI: (a) mỗi khuôn mẫu tái tạo đúng đề và đáp án gốc; (b) 200 hạt giống mỗi khuôn, không vi phạm khoảng, không trùng phương án, không lặp đề; (c) đáp án đúng không luôn lớn nhất hay nhỏ nhất; (d) đọc ngược mọi loại đồ thị; (e) `so_cap` báo "chỉ khác số liệu"; (f) `page_gate.doc_problems` sạch; (g) biểu thức độc hại bị chặn. Công cụ đo AI thật `kiem_tra_tuong_tu.py`: 40 câu có khuôn chuẩn, đo tỉ lệ khuôn đúng.

| Việc cho đề 28 câu | Lượt / tiền |
|---|---|
| Rút khuôn (khoảng 4 câu một lượt) | 7 lượt Gemini, hoặc khoảng 0,3–0,8 USD bằng Sonnet 5.6 (2 USD vào, 10 USD ra mỗi triệu token [15]) **[ước]**, phải đo lại ở giai đoạn 1 |
| Sinh thêm đề 2, 3, 4… | 0 lượt |
| Giải lại mỗi đề mới | 4 lượt Gemini; hoặc 0,008 USD bằng Haiku 5.5 (đã đo 25/12), chừng 0,12 USD bằng Sonnet **[ước]** |

## 11. Chia giai đoạn (mỗi giai đoạn một phiên, dừng chờ Thầy duyệt)

| Giai đoạn | Làm gì | Nghiệm thu |
|---|---|---|
| 0 (xong, Thầy đã duyệt) | Kho đại lượng, bộ chọn số, bộ thử khuôn; 10 khuôn viết tay từ Bài 16. Không AI, chưa giao diện | 10/10 khuôn tái tạo đúng đề gốc; 200 bộ số mỗi khuôn, 0 lỗi; Thầy đọc 20 câu mới, không câu nào phi lí |
| 1 (xong, Thầy đã duyệt) | AI rút khuôn cho trắc nghiệm, trả lời ngắn, tự luận không hình; nút Tạo câu tương tự | 40 câu: ít nhất 90 % khuôn đúng ngay hoặc tự báo không làm được; **0 câu sai lọt qua** hai lần kiểm |
| 2 (xong, Thầy đã duyệt) | Đúng–sai, câu ghép, cả đề; tài liệu "Đề 2"; xuất Word, Azota | một đề 28 câu đi trọn đường; bộ soát sạch |
| 3 (xong, Thầy đã duyệt) | Đồ thị, bảng, hình bố trí (dùng chung bộ vẽ) | 20 câu có hình: hình khớp số 20/20; câu không vẽ được thì báo |
| 4 (xong, Thầy đã duyệt) | Đổi bối cảnh, biến thể câu lí thuyết, nhiều mã đề, bản skill | 0 câu sai lọt qua hai lần kiểm; mã đề nào cũng tự so lại với đề gốc; skill chạy trọn đường từ bản giải nén |

## 12. Rủi ro và bảy câu Thầy đã chốt

Rủi ro chính: khuôn hiểu sai đề (chặn bằng phép thử số gốc); đề gốc sai (báo, không tự sửa); số quen thuộc biến mất làm câu khó hơn (giữ đáp án tròn, giữ số bước); hình cũ đi với số mới (cấm bằng mã); đề có dòng "liên hệ tác giả trước khi sao chép" thì bản đổi số vẫn dựa trên câu của họ, app ghi nguồn để Thầy cân nhắc.

Thầy chốt 26/12/2026, cả bảy câu theo đề nghị:

1. **Số thực tế:** ưu tiên khoảng đo được (nC). Câu gốc theo kiểu SGK (µC) thì giữ cỡ của câu gốc và hiện nhãn "theo SGK".
2. **Câu định tính:** giữ nguyên tới giai đoạn 4. (27/12/2026: Thầy giao làm giai đoạn 4, nay AI soạn được, mặc định tắt khi làm cả đề.)
3. **Câu có hình chưa vẽ lại được:** giữ câu gốc trong đề mới, có đánh dấu.
4. **Mức độ nhận thức:** chép mức của câu gốc làm *đề xuất*, Thầy bấm duyệt cả loạt.
5. **Đúng–Sai:** có nút chọn; mặc định trộn lại khi tạo cả đề.
6. **Rút khuôn khi Gemini hết lượt:** tự dùng khóa Claude, có báo tính tiền, như chức năng Giải bài.
7. **Bảng số liệu:** theo bộ Kết nối tri thức.

## 13. Giai đoạn 0: đã làm gì (26/12/2026)

Không gọi AI lần nào, tốn 0 đồng. Chưa có gì hiện trên giao diện app.

| File | Nội dung |
|---|---|
| `core/tuong_tu.py` | thử khuôn, chọn số, lắp câu, vẽ lại hình, dựng lại câu đã sinh |
| `core/bieu_thuc.py` | bộ tính biểu thức an toàn. Viết riêng thay vì dùng `tinh()` của skill, vì bản đó chưa chặn `9**9**9` và skill phải chạy độc lập với app |
| `core/kho_dai_luong.json` | 57 đại lượng, 12 hằng số, 7 bảng tra (41 chất). Thầy sửa thẳng được, sai cú pháp thì app báo chỗ sai |
| `KHUON.md` | cách viết khuôn; nền cho lời dặn AI ở giai đoạn 1 |
| `test_data/tuong_tu/khuon_bai16.json` | 10 khuôn và nguyên văn 10 câu gốc (câu 8, 12, 36, 72, 88, 107, 129, 134, 137, 138 của Bài 16) |
| `test_tuong_tu.py` | 74 mục kiểm, khoảng 35 giây |
| `data/tuong_tu/20 câu mới Bài 16 (giai đoạn 0).pdf` | bản cho Thầy đọc: câu gốc, hai câu mới, lời giải, lỗi của từng phương án (không vào kho GitHub) |

**Nghiệm thu**

- 10/10 khuôn dựng lại đúng từng chữ đề gốc và đúng đáp án gốc. Ba lỗi gõ chữ của đề gốc được sửa và báo ra (ví dụ "Điện thích").
- Tám khuôn sinh thử 200 câu mới mỗi khuôn, 0 lỗi. Hai khuôn không đủ 200 bộ số (câu 107 có 69, câu 138 có 59) thì thử hết số câu lắp được.
  Đáp án được **giải lại bằng một chương trình khác**, chỉ đọc số in trên đề mới.
- 20 câu mới trong bản PDF: đáp số đã tính tay lại, khớp cả. Thầy duyệt 26/12/2026.
- `chay_kiem_tra.py`: 28/28 bộ đạt (lúc đó một phiên khác đang sửa phần nhập đề và PDF→Word trong cùng thư mục).

**Làm khác bản kế hoạch**

- Chọn kiểu đáp án theo căn bậc hai số bộ, không chọn đều: chọn đều thì kiểu hiếm lặp lại vài bộ số mãi.
- Thêm điều kiện: bộ số chỉ đổi chỗ hoặc đổi dấu số cũ thì bỏ; phương án lệch đáp án dưới 5 %, ý sai lệch dưới 10 % thì bỏ.
- Khuôn mà đáp án đúng luôn là số lớn nhất hoặc nhỏ nhất thì bị cảnh báo.

**Chưa kiểm, chưa làm**

- Kho: mới 3/57 đại lượng (tốc độ ô tô, điện tích quả cầu nhỏ, điện trường trong không khí) và 13/41 dòng bảng tra (nhiệt dung riêng, hằng số điện môi…,
  lấy từ tài liệu của Thầy) có nguồn. Phần còn lại là ước lượng, ghi "chưa đối chiếu", câu mới mang nhãn "ước lượng". Bảng của SGK Kết nối tri thức
  trên mạng chỉ có dạng ảnh nên không tra được; cần Thầy dò với sách.
- Hình mới vẽ được là hình điện tích và hình ba lực. Lời giải câu 36 (ba lực cùng phương thẳng đứng) chưa có hình; đồ thị và bảng để giai đoạn 3.
- Mới thử trên chủ đề điện tích. Khuôn chủ đề khác chưa viết.
- Câu mới chưa xuất thật ra Word / Azota (mới kiểm công thức bằng bộ soát); đường này thuộc giai đoạn 2.

**Nhiệt dung riêng:** Thầy chốt 26/12/2026 theo sách Kết nối tri thức (nước 4200, sắt 440, đồng 390); kho đã sửa.

**`khuon_bai16.json`** (nguyên văn 10 câu gốc): Thầy đồng ý đưa lên kho GitHub công khai, 26/12/2026.

## 14. Giai đoạn 1: đã làm gì (Thầy duyệt 26/12/2026)

**Dùng thế nào:** bấm vào một câu, ngăn phải có nút **Tạo câu tương tự**. Hộp thoại hiện câu gốc và câu mới cạnh nhau, số đổi được tô vàng, dưới là
kết quả AI giải lại, lời giải, lỗi của từng phương án sai, nguồn của con số. Nút **Nhận** chỉ bật khi AI giải lại ra đúng đáp án app tính.
Nhận thì chọn *Thêm dưới câu gốc* (mặc định) hoặc *Thay câu gốc*; đã thay vẫn lấy lại được bằng nút **Trả lại câu gốc** ở ngăn phải.

| File | Nội dung |
|---|---|
| `core/rut_khuon.py` | lời dặn AI, lắp khuôn, thử khuôn, sinh câu, giải lại, đối chiếu |
| `core/soat_loi_giai.py` | bấm lại từng phép tính "… = …" trong lời giải |
| `core/tuong_tu.py` | thêm dạng số `t` (mã tự chọn cách in), bỏ ngoặc thừa quanh số dương |
| `core/db.py` | bảng `khuon`: khuôn lưu theo băm nội dung câu, kèm kết quả giải lại |
| `core/document_model.py` | `Question.nguon_goc`: câu gốc, khuôn, bộ số |
| `app.py` | `/api/tuongtu/khuon` (trả dần từng bước), `/sinh`, `/kiem` |
| `test_rut_khuon.py` | 121 mục, AI giả, khoảng 5 giây |
| `kiem_tra_tuong_tu.py` | đo bằng AI thật; `--uoc` báo trước số tiền, `--lai` chấm lại không gọi AI |

**Quy tắc chính**

- AI không chép lại đề. Nó chỉ ra đoạn có số, mã đặt ô trống đúng chỗ, nên chữ của đề không thể bị AI sửa.
- Khuôn sai thì hỏi lại AI một lần kèm lỗi, vẫn sai thì báo Thầy và giữ câu gốc.
- Người giải lại chỉ thấy đề, phương án, hằng số. AI đưa phép tính, **máy bấm lại**, vì AI nhỏ hay bấm nhầm số (lần thử đầu 5/12 câu đúng bị báo lệch oan).
- Câu lệch được hỏi thêm một lượt bằng model mạnh hơn. Lần hai khớp thì cho nhận nhưng hiện cảnh báo vàng; vẫn lệch thì không nhận được.
- Khóa Gemini trước, hết lượt thì khóa Claude và có báo tính tiền. Claude: Sonnet viết khuôn, Haiku giải lại. Câu đã có khuôn thì mở lại không tốn lượt, kể cả lúc mất mạng.

**Nghiệm thu bằng AI thật** (40 câu: 15 điện tích, 9 dao động và sóng, 9 điện xoay chiều, 4 câu chủ đề khác, 3 câu bẫy)

| Tiêu chí | Kết quả |
|---|---|
| Khuôn đạt ngay lượt đầu | 29/40 |
| Đạt sau một lần máy tự hỏi lại | thêm 7 → 36/40 |
| Báo không làm được, giữ câu gốc | 4/40: cả ba câu bẫy (đề sai, thiếu dữ kiện, câu định tính) và TD12 (hai đáp số dạng a.10^n) |
| Đúng hoặc tự báo (kế hoạch đòi ít nhất 90 %) | 40/40 khi tính cả lần hỏi lại; 33/40 nếu chỉ tính lượt đầu |
| Câu sai lọt qua hai lần kiểm (kế hoạch đòi 0) | **0/144** câu mới |

Mỗi câu mới được chấm bằng công thức viết tay chỉ đọc chữ in trên đề: 143 câu máy chấm, 1 câu tính tay. Lượt chấm đầu báo sai 13 câu; xem lại thì
công thức chấm chưa đọc số ghi bằng chữ ("bậc hai", "sáu vân sáng", "cùng dấu") và đơn vị mN, app đúng cả 13. Đã sửa máy chấm rồi chấm lại toàn bộ.
Vì không câu nào sai nên lần đo này **chưa cho biết** bước giải lại bắt lỗi tốt tới đâu với AI thật; việc bắt câu sai mới kiểm bằng AI giả.

**Tiền:** cả phiên 1,35 USD (đo 40 câu 1,15). Một câu mới chừng 0,03 USD và 20–60 giây; đổi số khác trên câu đã có khuôn: 4 câu một lượt, dưới 0,001 USD.

`chay_kiem_tra.py`: 29/29 bộ đạt.

**Đã bấm thử trên trình duyệt** (bản sao app, AI giả): nhận thêm, nhận thay, trả lại, đổi số qua nhiều đợt, câu lệch, câu bị từ chối, thiếu khóa, lưu rồi mở lại, cửa sổ hẹp.

**Chưa kiểm, chưa làm**

- Khuôn do **Gemini** viết: mới thử được 1 câu (đạt), hôm đo cả hai khóa hết lượt. Lần đo 40 câu là bằng khóa Claude.
- 72 câu mới xuất Word và Azota: `soat_word.py` báo sạch, Azota nhận đủ đáp án. Chưa chạy VPT / AIOMT thật và chưa tải lên Azota.
- Câu có hình, bảng: app từ chối trước khi hỏi AI và nói lí do.
- Hai chỗ hở lúc đó (số là sự thật vật lí; câu Đúng–Sai, câu ghép) đã làm ở giai đoạn 2.

## 15. Giai đoạn 2: đã làm gì (Thầy DUYỆT 26/12/2026)

**Dùng thế nào.** Bảng Công cụ → **Tạo đề tương tự**. Hộp thoại báo trước câu nào giữ nguyên và vì sao, bao nhiêu lượt AI, chừng bao nhiêu tiền; bấm
Bắt đầu thì hiện dần từng câu. Đầu hộp ghi "đổi N · giữ nguyên N · cần xem N". Mỗi câu có Nhận, Đổi số khác, Giữ câu gốc; có Nhận hết các câu đã khớp, Dừng, Làm tiếp.
**Tạo Đề 2** lập tài liệu mới trong Thư viện, đề gốc không bị sửa. Nút Tạo câu tương tự ở ngăn phải nay nhận cả câu Đúng–Sai và câu ghép.

| File | Nội dung |
|---|---|
| `core/de_tuong_tu.py` (mới) | cả đề: xem trước, chạy song song, trả dần, Dừng, lập "Đề 2" |
| `core/nhom_tuong_tu.py` (mới) | câu ghép: cả nhóm một bộ số |
| `core/rut_khuon.py` | lời dặn và khuôn cho Đúng–Sai, câu ghép; khoá số là sự thật; cách làm tròn, hằng số ghi trong đề; chấm lại câu trả lời cũ của AI mà không gọi AI |
| `core/soat_loi_giai.py` | lời giải trái đáp án, so sánh ngược, tính sai với số mới |
| `core/tuong_tu.py`, `core/kho_dai_luong.json` | quy tắc Q7 và 30 dòng `su_that` |
| `app.py` | `/api/tuongtu/xem`, `/de` (trả dần), `/lap-de`; `/sinh` và `/kiem` nhận `mau_ds` |
| `test_de_tuong_tu.py` (mới) | 163 mục, AI giả, khoảng 20 giây |

**Quy tắc chính**

- **Đúng–Sai:** chọn *trộn lại* hay *giữ như câu gốc*. Tạo cả đề thì mặc định trộn lại, tạo một câu thì mặc định giữ. Đã trộn thì không bao giờ cả bốn ý cùng Đúng hay cùng Sai. Mỗi ý sai gắn một lỗi.
- **Câu ghép:** đổi số cả nhóm một lần. Câu trong nhóm không phụ thuộc số liệu thì giữ nguyên chữ, lời giải theo số mới. Nhận hay trả lại cũng theo cả nhóm.
- **Số là sự thật** (nguyên tử hiđrô, DNA, thiên thể, nhiệt nóng chảy, công thoát…): mã khoá theo danh sách `su_that`, không chỉ dặn AI. Mọi số đều bị khoá thì giữ câu gốc và nói lí do.
- **Câu dùng số liệu của câu khác** mà chưa ghép nhóm ("với lò xo ở Câu 1…") thì giữ cả hai và nhắc Thầy ghép nhóm.
- **Cách làm tròn, hằng số** ghi ở lời dẫn của phần được đưa vào khuôn và vào lượt giải lại.
- **Chữ cái đáp án** của các câu trắc nghiệm được rải đều A, B, C, D trong cả đề.
- **Máy chủ dựng lại câu từ khuôn và hạt giống** khi lập đề, không tin nội dung trình duyệt gửi lên; câu chưa giải lại khớp thì không vào đề.
- **Đề 3, Đề 4** dùng tiếp khuôn cũ với bộ số khác: 0 lượt viết khuôn, chỉ tốn lượt giải lại. Khuôn hết bộ số thì app báo câu này trùng câu của đề nào.
- Khuôn đã trả tiền thì lưu ngay, bấm Dừng hay đóng hộp cũng không mất.
- Câu giữ nguyên mang theo hình, đáp án, lời giải của đề gốc; đề gốc chưa giải thì app báo có mấy câu chưa có lời giải.

**Nghiệm thu: đề 28 câu (`de_chu_28cau.pdf`, chủ đề dao động) đi trọn đường nhập → Đề 2 → xuất, AI thật bằng khóa Claude**

| | Lượt 1, mã lúc đầu | Lượt 2, sau khi sửa |
|---|---|---|
| Lượt AI | 29 | 3 (dùng lại câu trả lời viết khuôn của lượt 1) |
| Số mục viết được khuôn | 6/13 | **13/13** |
| Câu đổi được số | 6 | **14/28** |
| Không đổi | 14 giữ nguyên, 8 cần xem vì khuôn hỏng | 14 giữ nguyên, có lí do: 10 câu không có số liệu, 1 câu hỏi bằng biểu thức chữ, 1 câu có bảng, 2 câu có hình |
| Tiền Claude | chừng 0,81 USD | 0,004 USD |

- Bảy mục hỏng ở lượt 1 phần lớn không phải lỗi của AI: bộ kiểm loại oan (làm tròn, hai chữ số thập phân, dấu độ, kết luận bằng chữ). Đã sửa, rồi chấm lại đúng câu trả lời cũ.
- **0 câu sai.** Hai lượt AI giải mù độc lập (không thấy đáp án) làm 42 câu mới lấy từ 13 khuôn ấy (39 câu khác nhau): một lượt khớp 42/42; lượt kia khớp 41, câu còn lại tính ra đúng 16 cm/s nhưng ghi nhầm chữ cái.
  Lượt thứ ba soát lời giải thấy một phép nhân lệch ở chữ số cuối (64 × 0,104 ghi 6,65, đáp số vẫn đúng) và vài chỗ dấu viết xấu ("= + 3π/4", "1.180°"); dấu đã sửa.
- Đề 2 xuất ra Word học sinh, Word đáp án, Azota, PDF; ba file Word qua `soat_word.py` đều sạch.

**Đã kiểm thêm**

- `chay_kiem_tra.py`: 30/30 bộ đạt.
- Bốn lượt soi mã độc lập (khuôn, cả đề, giao diện, xuất file) ra khoảng 35 lỗi; lỗi nào dựng lại được đều đã sửa và có ca kiểm.
- Bấm chuột thật trên bản sao app (AI giả): bấm đúp Bắt đầu và Dừng, Dừng rồi Làm tiếp, mất mạng giữa chừng, AI bận, câu lệch, đóng khi đang lập đề, cửa sổ 820 px, câu lẻ Đúng–Sai và nhóm câu ghép.
- Làm hỏng ngẫu nhiên câu trả lời của AI rồi chấm bằng công thức viết riêng: loại sai duy nhất còn lọt qua bước dựng lại câu gốc là công thức sai ở ý mà đề gốc vốn ghi Sai; bước giải lại bắt cả 8/8 câu loại này.
- Câu electron–proton trong nguyên tử hiđrô (chỗ hở của giai đoạn 1), đo lại bằng AI thật: nay giữ nguyên câu gốc kèm lí do.
- Sinh 2.454 câu từ 50 khuôn do AI thật viết: không câu nào hỏng công thức, trùng phương án hay lời giải trái đáp án.

**Tiền.** Cả giai đoạn 2 tốn chừng **1,05 USD** khóa Claude. App từng ghi thiếu khoảng một phần năm đến hai phần năm vì bỏ sót phí ghi bộ đệm; đã sửa, nên con số 1,35 USD của giai đoạn 1
cũng thấp hơn thật. Ước mới: câu thường 0,04 USD, câu Đúng–Sai hay nhóm câu ghép 0,08 USD; đề 28 câu lần đầu chừng 0,6–0,8 USD, đề kế tiếp từ khuôn cũ dưới 0,01 USD.

**Biết mà chưa sửa**

- Phương án nhiễu do AI chọn có khi lộ: li độ lớn hơn biên độ, tốc độ gấp 16 lần giá trị cực đại. Không sai, nhưng học sinh loại được ngay.
- Danh sách số là sự thật còn sót vài loại: vạch phổ hiđrô, tần số đài FM, bước sóng tia X, tần số siêu âm.

**Chưa kiểm**

- **Khuôn do Gemini viết:** cả hai khóa hết lượt `gemini-3.8-flash`, có lại khoảng 15 giờ ngày 27/12.
- Đề thuộc chủ đề khác đi trọn đường (mới thử dao động; câu lẻ thì đã thử điện tích, nhiệt, sóng, điện xoay chiều).
- VPT / AIOMT thật và tải lên Azota thật.
- Câu có hình, bảng, đồ thị vẫn giữ nguyên câu gốc: thuộc giai đoạn 3.

## 16. Giai đoạn 3: đã làm gì (Thầy DUYỆT 27/12/2026)

**Dùng thế nào.** Vẫn hai chỗ cũ: Tạo câu tương tự ở ngăn phải, Tạo đề tương tự ở bảng Công cụ. Câu có đồ thị, có bảng số liệu, có hình bố trí nay đổi số được:
app vẽ hình mới bằng đúng số mới, hiện hình cũ và hình mới cạnh nhau để Thầy so. Lượt viết khuôn AI được xem hình gốc; lượt giải lại AI chỉ thấy hình mới, không thấy đáp án hay tham số.

| File | Nội dung |
|---|---|
| `core/ve_do_thi.py` (mới) | vẽ gấp khúc, hình sin, hypebol, parabol, phân rã; nhiều đường, lưới, trục không bắt đầu từ 0; vẽ xong đọc ngược ảnh rồi so với tham số |
| `core/ve_bo_tri.py` (mới) | con lắc, lực, mặt nghiêng, ròng rọc, lò xo, thanh và dây, trục toạ độ, mạch một nguồn, bảng dạng ảnh |
| `core/hinh_khuon.py` (mới) | lời khai hình của AI thành khuôn; lượt AI soi hình vẽ lại cạnh hình gốc |
| `core/rut_khuon.py`, `nhom_tuong_tu.py`, `tuong_tu.py`, `de_tuong_tu.py` | hình và bảng ở câu lẻ, câu ghép, cả đề; số đo có sai số; "học sinh thiếu dữ kiện" |
| `core/exporter.py`, `azota_export.py`, `tai_lieu/dung.py`, `static/app.js` | hình app vẽ in đúng cỡ thật; PDF in bảng số liệu thành bảng (trước in nguyên dấu gạch đứng) |
| `test_hinh_tuong_tu.py`, `kiem_tra_hinh_tuong_tu.py` (mới) | 178 mục bằng AI giả; công cụ đo bằng AI thật |

**Quy tắc chính**

- **Đề mới không bao giờ mang hình cũ.** Hình không vẽ lại chắc chắn được thì giữ cả câu gốc và nói lí do. Câu khác đọc số trên hình ấy ("đồ thị trên", "Hình 1") mà chưa ghép nhóm thì giữ cả hai.
- **Ba lớp kiểm hình.** Máy so số ghi trên hình với chỗ nó đứng rồi đọc ngược ảnh; AI soi hình vẽ lại bằng số gốc cạnh hình gốc; AI khác giải lại chỉ với hình mới.
- **Số trên hình phải là biến.** Tên đường "T = 300 K" gõ cứng thì trả lại. Đường dừng trước vạch chia, nhãn đè nét, tên đường nằm gần đường khác hơn thì bỏ bộ số ấy.
- **Bảng số đo:** số mới quanh giá trị lí tưởng, đủ chữ số như bảng gốc; đáp án tính từ đúng các số in trong bảng, mã kiểm điều này.
- **Bốn phương án là bốn hình** thì giữ câu gốc: chưa làm chắc chắn được.
- **Hình không ghi số nào** mà app vẽ được (hộp bị kéo, bốn lực đồng quy) thì vẽ lại bình thường, không cần ngoại lệ.

**Nghiệm thu: 23 mục (20 câu có hình hoặc bảng, 3 câu bẫy mà app không vẽ được), AI thật bằng khóa Claude**

| | Lần đo đầu | Sau khi sửa bộ kiểm |
|---|---|---|
| Viết được khuôn | 13/20 | **20/20** |
| Câu mới | 52 | 80 |
| Hình khớp số (đọc ngược + xem bằng mắt) | 52/52 | **80/80** |
| AI giải lại khớp | 44/52 | **80/80** |
| Tự báo không vẽ được | 3/3 (sóng dừng, tranh con tàu, khối phổ kế) | 3/3 |

- Bảy câu hỏng lần đầu là do bộ kiểm loại oan (nhãn đè lưới, trục từ 240 K, "2,00" in thành "2"…), không phải AI đọc sai hình.
- **Hai lượt AI giải mù độc lập** (không dùng khóa của Thầy), chỉ được đưa đề và hình mới: cả hai đều khớp 80/80, **0 câu sai**.
- Hình chép từ Word lệch phông (mũi tên của chữ B rơi ra ngoài) từng làm AI vẽ thành một mũi tên chỉ hướng sai; lượt giải mù bắt được, nay mã chặn. Sửa xong, 32 câu có nét vẽ thay đổi được hai lượt AI khác giải mù lại: 32/32 và 32/32. Những lần chỉnh nét vẽ sau đó không đổi chữ, không đổi số của câu nào; đã so lại bằng mắt, không giải mù thêm.
- **Tiền:** cả phần đo tốn **2,36 USD** khóa Claude (90 lượt), trong mức 3 USD Thầy cho.

**Đã kiểm thêm**

- `chay_kiem_tra.py`: 31/31 bộ đạt.
- Bốn đợt nhờ AI khác soi mã ra 89 lỗi (33, 28, 21, 7), đều dựng lại được và đã sửa, phần lớn có ca kiểm riêng. Bảy lỗi đợt cuối là do lần sửa trước gây ra (dây rời ròng rọc, câu hỏi tiếp về "mạch điện trên" giữ số cũ, bảng T rồi T²…); đã sửa và thêm ca kiểm, chưa soi lại lần nữa.
- Bấm chuột thật trên bản sao app (AI giả): câu lẻ, câu ghép có hình chung, cả đề, lập Đề 2, xuất Word, PDF, Azota; không lỗi trình duyệt; `soat_word.py` sạch.
- Đã mở xem bằng mắt từng loại hình, cả khi in vào Word, PDF, Azota.

**Biết mà chưa sửa**

- Đề gốc vô lí thì câu mới cũng vậy: câu thanh gỗ 12 kg cho lực căng 40 N, chỉ đúng nếu thanh không đồng chất.
- Độ dài mũi tên lực không ghi số có thể không đúng tỉ lệ, chỉ đúng thứ tự dài ngắn (như hình gốc).
- Trang Xem trước của app chưa hiện dữ liệu và hình dùng chung của câu ghép, còn bảng số liệu hiện nguyên dấu gạch đứng (có từ trước). File xuất ra thì đủ.

**Chưa kiểm**

- Khuôn có hình do Gemini viết (hết lượt tới khoảng 15 giờ ngày 27/12).
- VPT / AIOMT thật và tải lên Azota thật; in ra giấy.
- Đề thật có nhiều hình đi trọn đường từ lúc nhập PDF: mới thử từng câu cắt từ đề thật.

**Thầy chốt 27/12/2026: giữ như cũ, không mở ngoại lệ.** Câu hỏi khi ấy: hình minh hoạ không ghi số nào mà app không vẽ lại được (thanh thuỷ tinh, DNA, khối phổ kế): có cho giữ nguyên hình cũ trong đề mới không?
App giữ nguyên cả câu gốc và nói lí do. Vì sao: mã không tự biết chắc trên hình không có số, và câu loại này ít. Sau này muốn mở thì kèm điều kiện Thầy bấm xác nhận từng câu "hình này không mang số liệu".

## 17. Giai đoạn 4: đã làm gì (Thầy DUYỆT 27/12/2026)

**Dùng thế nào**

- *Tạo câu tương tự* (ngăn phải): câu lí thuyết trắc nghiệm hoặc Đúng–Sai nay cũng ra câu mới, nhãn "AI soạn". Câu có số thì có thêm ô "Đổi thêm bối cảnh".
- *Tạo đề tương tự* (bảng Công cụ): hai ô "Làm thêm": câu lí thuyết, đổi bối cảnh. Mặc định tắt, app nhớ lựa chọn lần trước, số lượt và số tiền báo lại ngay khi đánh dấu.
- *Nhiều mã đề* (bảng Công cụ): từ đề đang mở ra 2–8 mã, mỗi mã một file, kèm `Bảng đáp án.xlsx`. Không cần AI, trừ khi chọn mỗi mã một bộ số mà bộ số chưa được giải lại.
- Skill `de-tuong-tu`: Claude làm trọn gói ở nơi không mở app. Đã đưa lên claude.ai 27/12/2026: `de-tuong-tu` 1.0.0, `tai-lieu-bai-tap-cong-cu` 1.4.0 (bộ máy nằm ở đây; sửa `core/` thì đóng gói và đưa lại cả gói này).

| File | Nội dung |
|---|---|
| `core/dinh_tinh.py` (mới) | câu lí thuyết: kho mệnh đề, xét lại độc lập, ghép câu |
| `core/boi_canh.py` (mới) | viết lại lời văn quanh các ô số; khuôn mới lưu riêng ở khoá `<băm>~1` |
| `core/ma_de.py`, `static/ma_de.js` (mới) | nhiều mã đề (quy tắc M1–M10 ở đầu tệp) |
| `core/rut_khuon.py`, `de_tuong_tu.py`, `app.py`, `static/app.js`, `templates/index.html` | móc hai việc trên vào câu lẻ và cả đề; hộp thoại Nhiều mã đề |
| `skill/de-tuong-tu/` (mới), `dong_goi_skill.py` | skill và cách đóng gói |
| `test_bien_the.py`, `test_ma_de.py`, `test_skill_tuong_tu.py` (mới) | 200, 260, 21 mục, AI giả |
| `kiem_tra_bien_the.py`, `test_data/tuong_tu/do_ly_thuyet.json` (mới) | công cụ đo bằng AI thật, 16 câu lí thuyết tự viết |

**Quy tắc chính**

- **Câu lí thuyết.** AI chỉ soạn kho mệnh đề có nhãn đúng / sai (hoặc vài bộ câu hỏi, đáp án, phương án sai). Một AI khác xét lại từng mệnh đề mà không thấy nhãn; hai bên lệch hay bên xét thấy mơ hồ thì bỏ mệnh đề ấy. Mã ghép câu, nên đáp án là do mã biết. Hai mệnh đề cùng một ý không bao giờ vào cùng một câu. Câu ghép xong vẫn phải qua lần giải lại, xét riêng từng phương án.
- **Câu gốc được xét lại trong cùng lượt**, không cho thấy đáp án. Lệch với đáp án của đề thì dừng và báo Thầy.
- **Đổi bối cảnh** chỉ là viết lại lời văn. Ô số, đơn vị sau ô, công thức, con số viết sẵn, cách làm tròn phải y như cũ, mã đối chiếu từng đoạn. AI phải xét hai đầu khoảng giá trị với vật mới và khai giới hạn; không vật nào hợp thì giữ lời văn cũ và nói lí do.
- **Nhiều mã đề** không sửa chữ của câu, trừ số câu và chữ cái đã đảo; dựng xong mã nào tự so mã ấy với đề gốc theo nội dung phương án đúng, sai là không xuất.
- Vẫn giữ câu gốc: câu lí thuyết dạng trả lời ngắn, tự luận, có hình, câu ghép. Câu có hình, có bảng, câu ghép chỉ đổi số, chưa đổi bối cảnh.

**Đo bằng AI thật (khóa Claude, tổng chừng 1,40 USD)**

| | Câu lí thuyết | Đổi bối cảnh |
|---|---|---|
| Câu gốc đưa vào | 15, thêm 1 câu ghi sai đáp án có chủ ý | 14 câu có tình huống |
| Đạt ngay lượt đầu | 15/15; câu ghi sai đáp án thì app báo | 14/14 |
| Câu mới | 124 | 56 |
| AI giải lại lệch | 0 | 0 |
| Người chấm mù độc lập ra cùng đáp án | 124/124 | 28/28 (hai câu đầu mỗi khuôn) |

Người chấm mù chê hai chỗ, đã sửa lời dặn rồi đo lại 3 câu lí thuyết và 8 câu bối cảnh: mệnh đề viết gượng, tự đúng vì câu chữ (nay người xét loại luôn loại ấy); bối cảnh có số liệu không thực, thí dụ sóng trong bể bơi chạy 7,2 m/s (nay hai câu như vậy được giữ lời văn cũ kèm lí do). Chừng 0,045 USD mỗi câu lí thuyết, dùng lại được cho Đề 3, Đề 4; chừng 0,015 USD mỗi câu đổi bối cảnh.

**Đã kiểm**

- Soi độc lập bốn lượt: ba người lượt đầu (30 lỗi), hai người lượt hai (27 lỗi, phần lớn do chính lần sửa trước sinh ra), hai người riêng cho phần nhiều mã đề (18 lỗi), hai người lượt chót trên bản đã gộp (19 lỗi, một lỗi nặng: skill vỡ khi đề có câu ghép). Đã sửa, có ca kiểm, trừ các điểm ghi ở "Biết mà chưa làm". Phần sửa sau lượt chót chỉ qua bộ kiểm và bấm thử, không soi thêm lượt nữa.
- Nhiều mã đề: sáu đề tự soạn (28 câu kiểu 2025, có hình, câu ghép, tự luận, thiếu đáp án), mở lại từng file Word, PDF, Excel đối chiếu từng câu: sạch. Một mã mở bằng Word thật: đúng bố cục.
- Phép soi "lời văn mới còn gọi vật của đề cũ" thử trên 62 cặp đề viết lại tự nhiên và 24 cặp hỏng cố ý: trả oan 0 (hai cặp bị trả lại vì tự thêm số), lọt 2.
- Mọi câu trả lời AI thật đã lưu (46 câu) chấm lại bằng bộ kiểm cuối cùng: không câu nào đang đạt bị loại.
- Giao diện: Chrome chạy ẩn trên bản sao app, AI giả, bấm thật từng nút của ba hộp thoại, không lỗi JS.
- Skill: giải nén bản đóng gói ra một chỗ không có app, chạy trọn đường tới Đề 2, Đề 3, ba mã đề, file Word qua bộ soát.

**CHƯA kiểm:** khuôn, kho mệnh đề do Gemini viết (hai khóa hết lượt lúc đo); VPT, AIOMT, Azota thật trên file nhiều mã; in giấy; skill chạy thật trên claude.ai; câu lí thuyết trên đề nhiều chủ đề của Thầy.

**Biết mà chưa làm**

- Đề mới còn sót tên vật của đề gốc trong phần đề ("đoàn tàu… gia tốc của ô tô"): app chỉ nhắc Thầy, không trả lại, vì nhiều khi hai vật cùng có mặt là đúng ("dây cao su, coi như lò xo").
- Lời giải ghi số trung gian đã làm tròn bằng dấu "=" (có từ giai đoạn 1): AI được dặn viết gộp phép tính, máy chỉ chặn khi lệch quá mức làm tròn.
- "Nhiều mã đề" với mỗi mã một bộ số: câu lí thuyết và câu chưa có khuôn dùng chung câu gốc ở mọi mã; app nói rõ câu nào.
- Đổi bối cảnh cho câu ghép, câu có hình, có bảng.

## Nguồn

[1] [Gierl & Lai, NCME Module 34](https://ncme.org/wp-content/uploads/2025/10/Module-34-Automated-Item-Generation-Gierl-Lai.pdf) · [2] [Chen, arXiv 2508.14755](https://arxiv.org/abs/2508.14755) · [3] [Liu, Chen và cộng sự, arXiv 2602.05114](https://arxiv.org/html/2602.05114v1) · [4] [GSM-Symbolic, arXiv 2410.05229](https://arxiv.org/html/2410.05229v1) · [5] [Numbas, variable testing](https://docs.numbas.org.uk/en/latest/question/reference.html) · [6] [STACK, deploying variants](https://docs.stack-assessment.org/en/STACK_question_admin/Deploying/) · [7] [PrairieLearn, server.py](https://docs.prairielearn.com/question/server/) · [8] [R/exams, stress testing](https://www.r-bloggers.com/2019/07/stress-testing-dynamic-r-exams-exercises/) · [9] [OpenStax, bảng 8.1](https://openstax.org/books/university-physics-volume-2/pages/8-5-molecular-model-of-a-dielectric) · [10] [CODATA 2022](https://arxiv.org/pdf/2409.03787) · [11] [Thông tư 38/2024/TT-BGTVT, LuatVietnam](https://luatvietnam.vn/tin-van-ban-moi/da-co-thong-tu-38-2024-tt-bgtvt-quy-dinh-toc-do-va-khoang-cach-an-toan-cua-xe-co-gioi-xe-may-chuyen-dung-186-100059-article.html) · [12] [SBT Vật lí 12 KNTT bài 4, Loigiaihay](https://loigiaihay.com/giai-sbt-vat-li-12-bai-4-nhiet-dung-rieng-trang-12-131-4-ket-noi-tri-thuc-a171352.html) · [13] [Wikipedia, độ lớn từ trường](https://en.wikipedia.org/wiki/Orders_of_magnitude_(magnetic_field)) · [14] [Thông tư 39/2015/TT-BCT](https://thuvienphapluat.vn/van-ban/thuong-mai/Thong-tu-39-2015-TT-BCT-he-thong-dien-phan-phoi-296868.aspx), [TCVN 7995:2009](https://thuvienphapluat.vn/TCVN/Dien-dien-tu/TCVN-7995-2009-Dien-ap-tieu-chuan-904377.aspx?tab=2) · [15] [Bảng giá Claude](https://platform.claude.com/docs/en/about-claude/pricing)

Mã bản thử: `ban-thu/thu_may_sinh.py` (chọn số, vẽ, đọc ngược).
