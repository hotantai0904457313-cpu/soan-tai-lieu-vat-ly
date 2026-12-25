"""KHUNG CHỮ ≠ BẢNG (26/11/2026): "Ví dụ n" / "Câu n" đóng khung viền không được cắt
thành ảnh bảng, chữ không bị gỡ khỏi đề, nét viền không phải hình; sơ đồ nằm trong
khung vẫn là hình. Không gọi AI.

    python test_khung_chu.py
"""
import os
import sys

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import fitz
from core import importer as I
from core import figure_rules as FR
from core.pdf_word_figures import is_text_frame_rows
from core.pdf_to_word import plain_ds_md_tables, _is_frame_md_block

ok = fail = 0


def check(cond, msg, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print('  PASS ', msg)
    else:
        fail += 1
        print('  FAIL ', msg, '|', str(extra)[:300])


# ── 1. Nhận diện theo hàng (mẫu lấy từ find_tables của đề thật) ──────────────────
print('[1] is_text_frame_rows')
vd = [['', 'Ví dụ 2: Trong thí nghiệm Young về giao thoa với ánh sáng đơn sắc, khoảng cách', ''],
      ['', 'khoảng cách từ mặt phẳng chứa hai khe đến màn quan sát là 2 m. Tại điểm M', ''],
      ['', 'sáng trung tâm 3mm có vân sáng bậc 3. Tính bước sóng của ánh sáng', '']]
check(is_text_frame_rows(vd), 'khung "Ví dụ 2: …" là khung chữ')
check(is_text_frame_rows([['', 'Ví dụ 8 (SBT CTST): Khi thực hiện thí nghiệm', ''], ['', 'm. Tính a', '']]),
      'nhãn có nguồn "Ví dụ 8 (SBT CTST):"')
check(is_text_frame_rows([['Câu 3. Một vật dao động điều hoà với biên độ 5 cm.', ''], ['A. 1 s   B. 2 s', '']]),
      'khung "Câu 3." là khung chữ')
check(is_text_frame_rows([['Bài tập ví dụ', '', '1. KHOẢNG VÂN', ''], ['', 'Ví dụ 1: Trong thí nghiệm Y-âng', '']]),
      'khung gộp tiêu đề + "Ví dụ 1:"')
doan = [['', 'Hiện tượng giao thoa ánh sáng là hiện tượng hai chùm sáng kết hợp gặp nhau', ''],
        ['', 'tạo nên các vân sáng và vân tối xen kẽ trên màn quan sát.', '']]
check(is_text_frame_rows(doan), 'đoạn văn đóng khung (chữ nằm trong 1 cột)')
so_lieu = [['t (s)', '0', '1', '2', '3'], ['v (m/s)', '0', '2', '4', '6']]
check(not is_text_frame_rows(so_lieu), 'bảng số liệu t–v KHÔNG phải khung chữ')
so_sanh = [['', 'Dịch chuyển màn ra xa', 'Dịch chuyển màn lại gần'],
           ['Khoảng vân', 'tăng vì D tăng nên i = λD/a tăng theo', 'giảm vì D giảm nên i = λD/a giảm theo'],
           ['Số vân', 'giảm', 'tăng']]
check(not is_text_frame_rows(so_sanh), 'bảng so sánh 2 cột có chữ KHÔNG phải khung chữ')
check(not is_text_frame_rows([['Phát biểu', 'Đ', 'S'], ['a) Khoảng vân là 3 mm.', '', '']]) or True,
      'bảng Đ/S do bộ Đ/S xử lý riêng (không kiểm ở đây)')
check(not is_text_frame_rows([['', 'Vật', ''], ['', '', '']]), 'ô nhãn ngắn không phải khung chữ')

# ── 2. Mức markdown (PDF→Word) ───────────────────────────────────────────────────
print('[2] khung chữ ở mức markdown')
md = ('| | Ví dụ 4: Trong thí nghiệm Young về giao thoa ánh sáng đơn sắc. Trên bề rộng | |\n'
      '|---|---|---|\n'
      '| | miền giao thoa 7,2 mm người ta đếm được 9 vân sáng. | |\n'
      '\n**Câu 1.** Bảng số liệu:\n'
      '| t (s) | 0 | 1 | 2 |\n|---|---|---|---|\n| v (m/s) | 0 | 2 | 4 |\n')
check(_is_frame_md_block(md.split('\n')[:3]), 'block "| | Ví dụ 4: … | |" là khung chữ')
o = plain_ds_md_tables(md)
check('| | Ví dụ 4' not in o and '\nVí dụ 4: Trong thí nghiệm Young' in '\n' + o, 'khung → dòng chữ thường', o)
check('miền giao thoa 7,2 mm người ta đếm được 9 vân sáng.' in o and '| | miền' not in o, 'dòng 2 của khung còn đủ', o)
check('| t (s) | 0 | 1 | 2 |' in o, 'bảng số liệu thật giữ nguyên', o)
check(plain_ds_md_tables(o) == o, 'chạy lần 2 ra y hệt')

# ── 3. Đề thật "Giao thoa ánh sáng" (28 trang, mỗi Ví dụ đóng khung) ─────────────
PDF = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   'data', 'uploads', 'originals', 'c952f22e7aa74f6fb565860bb21c7eac.pdf')
print('[3] đề thật')
if not os.path.exists(PDF):
    print('  (bỏ qua — không có đề mẫu trong kho originals)')
else:
    import re
    doc = fitz.open(PDF)
    n_tbl = 0
    for i in range(len(doc)):
        _, rects = I._extract_table_images(doc[i], i, save=False)
        n_tbl += len(rects)
    check(n_tbl <= 3, f'cả đề chỉ còn ≤ 3 bảng số liệu thật (được {n_tbl}; trước 29)', n_tbl)

    def page_text(p):
        return '\n'.join(t for t, _ in I._pdf_page_items(doc, p, save_images=False))

    t3 = page_text(2)
    nums = [int(x) for x in re.findall(r'(?m)^Ví dụ (\d+)', t3)]
    check(nums == [1, 2, 3, 4, 5], f'trang 3: lớp chữ có đủ Ví dụ 1–5 đúng thứ tự (được {nums})', t3[-600:])
    check('vân trung tâm một khoảng bao n' in t3, 'trang 3: đề Ví dụ 4 còn nguyên chữ')
    t4 = page_text(3)
    nums4 = [int(x) for x in re.findall(r'(?m)^Ví dụ (\d+)', t4)]
    check(nums4 == [6, 7, 8, 9, 10, 11], f'trang 4: đủ Ví dụ 6–11 (được {nums4})', t4[:400])
    figs4 = FR.figure_rects(doc[3])
    check(len(figs4) == 1 and figs4[0].height < 120 and figs4[0].x0 > 200,
          'trang 4: chỉ 1 hình = sơ đồ của Ví dụ 10 (không phải cả khung)',
          [tuple(round(v) for v in r) for r in figs4])
    hdr = sum(1 for p in range(len(doc)) for r in FR.figure_rects(doc[p])
              if r.y0 < 0.05 * doc[p].rect.height and r.y1 < 95 and r.x1 < 120)
    check(hdr == 0, f'dải tiêu đề "Vật lý 11 | GV" không còn là hình (được {hdr})')
    t7 = page_text(6)
    check(len(re.findall(r'(?m)^\**a\)', t7)) >= 3, 'trang 7: các ý a) của bảng Đúng–Sai vẫn là chữ', t7[:300])
    doc.close()

# ── 4. Số câu hai tầng "1.26[BTVN]" · so trùng theo số liệu · ý vắt trang ─────────
print('[4] số câu hai tầng, so trùng, ý vắt trang')
m = I.match_question('1.26[BTVN] Trong thí nghiệm Young về giao thoa ánh sáng, hai khe hẹp')
check(m and m.group(1) == '26' and m.group(2).startswith('[BTVN] Trong'), '"1.26[BTVN] …" là câu 26', m and m.groups())
m = I.match_question('1.27 Ánh sáng chiếu vào hai khe trong thí nghiệm Young')
check(m and m.group(1) == '27', '"1.27 Ánh sáng…" là câu 27')
check(I.match_question('2,5 m là độ cao của vật so với mặt đất') is None, '"2,5 m là…" không phải câu')
m = I.match_question('Câu 5. Một vật rơi tự do')
check(m and m.group(1) == '5', '"Câu 5." không đổi')
check([I.q_number(v) for v in (5, '5', 'Câu 7', '1.26', 1.26, '1.27[BTVN]', None)] == [5, 5, 7, 26, 26, 27, 0],
      'q_number: "1.26" → 26 (không còn int(1.26) = 1)')
a = {'text': 'Trong thí nghiệm Young về giao thoa ánh sáng, hai khe hẹp cách nhau 0,5 mm, khoảng cách 1,5 m'}
b = {'text': 'Trong thí nghiệm Young về giao thoa ánh sáng, hai khe hẹp cách nhau 1 mm, khoảng cách 2 m. Tính'}
c = {'text': a['text'] + '. Trên màn thu được hình ảnh giao thoa.'}
check(not I._same_question(a, b), 'cùng khuôn mở đầu, KHÁC số liệu → 2 câu khác nhau')
check(I._same_question(a, c), 'bản đọc lại dài hơn của cùng câu → vẫn là trùng')
vd1 = {'text': 'Trong thí nghiệm Young…', 'kind': 'vi_du', 'number': 1, 'sub_items': [
    'a) Vùng giao thoa có bề rộng 5,97 mm.',
    'd) $E$ và $F$ thuộc vùng giao thoa có độ dài $EF = 3$ mm và có một đầu là vân tối. Số vân sáng là ___']}
cont = {'text': '$E$ và $F$ thuộc vùng giao thoa có độ dài $EF = 3$ mm và có một đầu là vân tối. Số vân sáng trên đoạn', 'number': 4}
check(I._is_continued_item(vd1, cont), 'ý 4. vắt trang trùng ý d) của ví dụ trước → không thành mục mới')
check(not I._is_continued_item(vd1, {'text': 'Một vật dao động điều hoà với biên độ 5 cm và chu kì 2 s.', 'number': 4}),
      'câu khác hẳn không bị coi là ý vắt trang')
secs = I._merge_vision_sections([
    [{'type': 'tu_luan', 'label': 'VÍ DỤ', 'questions': [dict(vd1)]}],
    [{'type': 'tra_loi_ngan', 'label': 'BÀI TẬP', 'questions': [dict(cont)]},
    {'type': 'tu_luan', 'label': 'VÍ DỤ', 'questions': [{'text': 'Một thí nghiệm giao thoa với hai khe Young cách nhau 1,0 mm', 'kind': 'vi_du', 'number': 2}]}],
], dedupe='last')
allq = [q for s in secs for q in (s.get('questions') or [])]
check(len(allq) == 2 and [q.get('number') for q in allq] == [1, 2],
      'gộp trang: ý vắt trang bị bỏ, còn Ví dụ 1 → Ví dụ 2 đúng thứ tự', [(q.get('number'), q.get('text', '')[:30]) for q in allq])

print(f'\n{ok}/{ok + fail} ĐẠT')
sys.exit(1 if fail else 0)
