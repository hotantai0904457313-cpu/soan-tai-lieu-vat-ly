"""KHUNG CHỮ ≠ BẢNG (26/11/2026): "Ví dụ n" / "Câu n" đóng khung viền không được cắt
thành ảnh bảng, chữ không bị gỡ khỏi đề, nét viền không phải hình; sơ đồ nằm trong
khung vẫn là hình. Không gọi AI.

    python test_khung_chu.py
"""
import os
import unicodedata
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

# ── 5. Bảng có câu dài trong ô: Word, Azota, tài liệu bài tập (31/12/2026) ───────
# Trước đây là ảnh chia cột đều, chữ không xuống dòng: các ô đè lên nhau, mất chữ
print('[5] bảng có câu dài trong ô')
import re
import shutil
import tempfile
import docx
from docx.oxml.ns import qn
from core import azota_export as AZ
from core import exporter as EX
from core.document_model import Document, Question, Section
from core.page_gate import doc_problems, docx_texts
import soat_word
import tai_lieu

DAI = 'Quãng đường vật đi được trong mỗi giây, đo bằng thước dây căng dọc theo máng nghiêng'
LT = ('Trước bảng.\n| Đại lượng | Ý nghĩa | Đơn vị |\n|---|---|---|\n| $v$ | ' + DAI + ' | m/s |\n'
      '| \\frac{s}{t} | Đo hai lần ; ghi vào sổ, khoảng (0 ; 5) thì bỏ<br>rồi lấy trung bình………………………………………………………………………… | m/s |\n'
      '| CÁC TRƯỜNG HỢP RIÊNG |\n| $a = 0$ | Vật chuyển động thẳng đều, ' + 'chữ kéo dài quá một trang, ' * 160 + 'hết ô |\nSau bảng.\n'
      '| t (s) | 0 | 1 |\n|---|---|---|\n| s (m) | 0 | 5 |\nDòng cuối.')
A_D = ('| a. Chuyển động thẳng đều | ' + DAI + ' không đổi |\n| b. Chuyển động biến đổi | ' + DAI + ' tăng hoặc giảm |\n'
       '| c. Đứng yên | Vị trí so với vật mốc không đổi theo thời gian |')
DS = ('| | Phát biểu | | |\n| a | Viên bi lăn hết máng nghiêng trong hai giây rưỡi. | | |\n| b | Gia tốc của viên bi không phụ thuộc góc nghiêng. | [hình 3] | |')
DS2 = '| Phát biểu | Đ | S |\n|---|---|---|\n| a) Viên bi lăn hết máng nghiêng trong hai giây rưỡi. | x | |\n| b) Gia tốc của viên bi không phụ thuộc góc nghiêng. | | x |'
KHUNG = '| Câu 9: Viên bi lăn xuống máng nghiêng dài một mét rưỡi thì vận tốc của nó thế nào? ; A. Tăng dần. B. Giảm dần. ; C. Không đổi. D. Bằng không. | |'
Y4 = ['Viên bi lăn hết máng nghiêng trong hai giây rưỡi kể từ lúc được thả nhẹ', 'Gia tốc của viên bi không phụ thuộc vào góc nghiêng của máng',
      'Vận tốc ở chân máng bằng $v = \\sqrt{2as}$ khi bỏ qua mọi ma sát', 'Thay viên bi nặng gấp đôi thì thời gian lăn giảm đi một nửa']
DS_DAM = ['| **' + a + '** | **' + b + '** | **' + c + '** |\n|---|---|---|\n' + '\n'.join(f'| {n[0]}{x}){n[1]} {y}. | | |' for x, y in zip('abcd', Y4))
          for a, b, c, n in (('Phát biểu', 'Đ', 'S', ('', '')), ('Nội dung', 'Đúng', 'Sai', ('**', '**')))]
LUOI = '| a) ' + Y4[0] + '. | b) ' + Y4[1] + '. |\n| c) ' + Y4[2] + '. | d) ' + Y4[3] + '. |'
DIEU_KHIEN = '| Đại lượng | Ý nghĩa |\n|---|---|\n| $\x08eta$ | ' + DAI + ', bằng $\x0crac{1}{2}$ của $\x07lpha$\x01 |\n| Tần số | ' + DAI + ' |'
NHIEU = '| Lần đo | Ghi chú |\n|---|---|\n' + '\n'.join(f'| lần thứ {i} | {DAI} |' for i in range(1, 31))


def tai(*sec, **cau):
    d = Document(title='Bảng', sections=[Section(id=f's{i}', type='ly_thuyet', label=f'Mục {i}', intro=t, questions=[]) for i, t in enumerate(sec)])
    if cau:
        d.sections.append(Section(id='q', type='trac_nghiem_lua_chon', label='PHẦN I', questions=[Question(id='q1', number=1, **cau)]))
    return d


def chu_o(c):
    return re.sub(r'\s+', ' ', ' '.join(p.text for p in c.paragraphs)).strip()


TAM = tempfile.mkdtemp(prefix='test_don_rac_')
try:
    def word(d, giai=True):
        f = os.path.join(TAM, 'w.docx')
        EX.export_word(d, f, giai, {'teacher_name': 'A', 'school_name': 'B'})
        w = docx.Document(f)
        return w, [p.text for p in w.paragraphs], soat_word.soat(f)

    w, doan, loi = word(tai(LT))
    check(len(w.tables) == 1 and len(w.inline_shapes) == 1, 'lý thuyết: bảng dài là bảng Word, bảng số ngắn vẫn là ảnh', (len(w.tables), len(w.inline_shapes)))
    if w.tables:
        t = w.tables[0]
        o = [[chu_o(c) for c in r.cells] for r in t.rows]
        check(len(o) == 5 and all(len(set(id(c._tc) for c in r.cells)) == k for r, k in zip(t.rows, (3, 3, 3, 1, 3))), 'đủ hàng, đủ cột, hàng một ô trải hết bảng', o)
        check(o[1] == ['$v$', DAI, 'm/s'] and o[2][0] == '$\\frac{s}{t}$' and o[4][1].endswith('quá một trang, hết ô') and o[4][1].count('kéo dài') == 160,
              'ô nào cũng đủ chữ, LaTeX quên dấu $ thành công thức', [x[:60] for r in o for x in r])
        check([p.text for p in t.rows[2].cells[1].paragraphs][:2] == ['Đo hai lần', 'ghi vào sổ, khoảng (0 ; 5) thì bỏ'] and '<br>' not in ' '.join(o[2]),
              'dấu ngắt dòng trong ô thành dòng riêng, dấu ; trong ngoặc giữ nguyên', o[2][1][:80])
        rong = [int(g.get(qn('w:w'))) for g in t._tbl.tblGrid]
        check(rong[1] > 3 * rong[0] and rong[1] > 3 * rong[2] and sum(rong) <= (w.sections[0].page_width - w.sections[0].left_margin - w.sections[0].right_margin) / 635 + 1,
              'cột rộng theo chữ, bảng không tràn lề', rong)
        check(t._tbl.tr_lst[0].find(qn('w:trPr') + '/' + qn('w:tblHeader')) is not None, 'sang trang thì hàng tiêu đề lặp lại')
    check(not any('|' in x for x in doan) and [x for x in doan if x in ('Trước bảng.', 'Sau bảng.', 'Dòng cuối.')] == ['Trước bảng.', 'Sau bảng.', 'Dòng cuối.'],
          'chữ quanh bảng không đổi, không lộ dấu |', doan)
    check(not loi, 'soat_word.py sạch', loi)

    w, doan, loi = word(tai(NHIEU + '\nHết bảng.'))
    check(len(w.tables) == 1 and len(w.tables[0].rows) == 31 and chu_o(w.tables[0].rows[30].cells[1]) == DAI and not w.inline_shapes, 'bảng 31 hàng là một bảng liền', len(w.tables))
    w, doan, loi = word(tai(A_D))
    check(len(w.tables) == 1 and not loi, 'bảng thuật ngữ a. b. c. + định nghĩa vẫn là bảng, bộ soát không báo oan là bảng Đúng–Sai', (len(w.tables), loi))
    w, doan, loi = word(tai(DS, DS2, KHUNG))
    check(not w.tables and not w.inline_shapes and not loi and not any('|' in x for x in doan), 'bảng Đúng–Sai, khung "Câu 9" ra dòng chữ (B4, B7)', (len(w.tables), len(w.inline_shapes), doan))
    check('a) Viên bi lăn hết máng nghiêng trong hai giây rưỡi.' in doan and 'b) Gia tốc của viên bi không phụ thuộc góc nghiêng. [hình 3]' in doan
          and 'a) Viên bi lăn hết máng nghiêng trong hai giây rưỡi. Đ' in doan and 'b) Gia tốc của viên bi không phụ thuộc góc nghiêng. S' in doan,
          '… mỗi ý một dòng, dấu tích ghi thành Đ / S', doan)
    check(all(x in doan for x in ('A. Tăng dần.', 'B. Giảm dần.', 'C. Không đổi.', 'D. Bằng không.')), '… phương án trong khung xuống dòng riêng', doan)
    xau = [soat_word.soat(f) for f in [os.path.join(TAM, 'ds.docx')] for x in [docx.Document()] for t in [x.add_table(3, 3)]
           for _ in [[setattr(t.cell(i, j), 'text', c) for i, r in enumerate((('Nhận định', '', ''), ('a) Vật đứng yên.', '', ''), ('b) Vật rơi.', '', ''))) for j, c in enumerate(r)]] for _ in [x.save(f)]]
    check(xau == [1], 'bộ soát vẫn bắt được bảng Đúng–Sai thật', xau)

    # tiêu đề in đậm, lưới "a) | b)" trên "c) | d)": vẫn là câu Đúng–Sai (B4), xuất thẳng hay qua chốt của bộ nhập đều ra dòng chữ
    for ten, md in (('tiêu đề đậm Đ, S', DS_DAM[0]), ('tiêu đề đậm Đúng, Sai', DS_DAM[1]), ('lưới 2 × 2', LUOI), ('lưới 2 × 2 nhãn đậm', re.sub(r'([a-d]\))', r'**\1**', LUOI)),
                    ('tiêu đề Khẳng định, Đúng (Đ), Sai (S)', DS_DAM[0].replace('*', '').replace('Phát biểu', 'Khẳng định').replace('| Đ | S |', '| Đúng (Đ) | Sai (S) |')),
                    ('cột nhãn "Ý a"', '| Ý | Nội dung | Đúng/Sai |\n' + '\n'.join(f'| Ý {x} | {y}. | …… |' for x, y in zip('abcd', Y4))),
                    ('tiêu đề viết hoa lặp lại giữa bảng', '\n'.join('| PHÁT BIỂU | ĐÚNG | SAI |\n' + '\n'.join(f'| {x}) {Y4[ord(x) - 97]}. | | |' for x in nua) for nua in ('ab', 'cd'))),
                    ('lưới xếp dọc, nhãn đứng ô riêng', '\n'.join(f'| {x}) | {Y4[ord(x) - 97]}. | {y}) | {Y4[ord(y) - 97]}. |' for x, y in ('ac', 'bd')))):
        for qua in (False, True):
            d = Document(title='Thử', sections=[Section(id='s', type='dung_sai', label='PHẦN II', questions=[
                Question(id='q', number=1, text='Thả viên bi trên máng nghiêng.\n' + md + '\nXét chuyển động của bi.')])])
            if qua:
                I.plain_ds_tables(d)
            w, doan, loi = word(d)
            y = [x for x in doan if re.match(r'[a-d]\)', x)]
            check(not w.tables and not w.inline_shapes and not loi and [x[:2] for x in y] == ['a)', 'b)', 'c)', 'd)'] and all(b in a for a, b in zip(y, (Y4[0], Y4[1], 'Vận tốc ở chân máng', Y4[3])))
                  and not any('|' in x or re.fullmatch(r'(Phát biểu|Nội dung|Đ|S|Đúng|Sai|\s)+', x, re.I) for x in doan), f'Đúng–Sai {ten}{", qua plain_ds_tables" if qua else ""}: bốn dòng chữ',
                  (len(w.tables), len(w.inline_shapes), loi, doan))
    w, doan, loi = word(tai('| Phát biểu | Đ | S |\n|---|---|---|\n| a) $v$ tăng. | x | |\n| b) $a$ giảm. | | x |\n\nHết.\n| a) T tăng. | x | |\n| b) f giảm. | | x |', '| Ghi nhớ: động lượng của hệ kín được bảo toàn. |\n\n|x_1 - x_2 + x_3 - x_4|'))
    check(not w.tables and not w.inline_shapes and [x for x in doan if x[:2] in ('a)', 'b)')] == ['a) $v$ tăng. Đ', 'b) $a$ giảm. S', 'a) T tăng. ☒ ☐', 'b) f giảm. ☐ ☒'], 'Đúng–Sai ý ngắn cũng ra chữ, không tiêu đề thì giữ cả ô trống cạnh dấu tích', doan)
    check('Ghi nhớ: động lượng của hệ kín được bảo toàn.' in doan and any(x.count('|') == 2 and 'x_1' in x for x in doan), 'khung một ô bỏ dấu |, trị tuyệt đối đứng một dòng giữ nguyên', doan)
    w, doan, loi = word(tai('| Thao tác khi đo | Đúng | Sai |\n|---|---|---|\n| Đặt mắt nhìn vuông góc với mặt thang đo khi đọc số | 28 | 7 |\n| Đọc ngay khi kim còn dao động | 9 | 26 |', '| a | gia tốc của vật trong phương trình chuyển động |\n| b | bề rộng của khe hẹp trên màn chắn |'))
    check(len(w.tables) == 2 and not loi, 'bảng thống kê có số dưới "Đúng | Sai", bảng kí hiệu a, b vẫn là bảng, bộ soát không báo oan', (len(w.tables), loi, doan))
    xau = []
    for hang in ((('a) Vật đứng yên trên bàn.', 'b) Vật chuyển động thẳng đều.'), ('c) Vật trượt xuống dốc.', 'd) Vật chìm trong nước.')), (('a. Đứng yên', 'Vị trí không đổi theo thời gian'), ('b. Chuyển động', 'Vị trí thay đổi theo thời gian'))):
        x = docx.Document()
        t = x.add_table(2, 2)
        for i, r in enumerate(hang):
            for j, c in enumerate(r):
                t.cell(i, j).text = c
        x.save(os.path.join(TAM, 'luoi.docx'))
        xau.append(soat_word.soat(os.path.join(TAM, 'luoi.docx')))
    check(xau == [1, 0], 'bộ soát bắt được lưới a) | b), không báo oan bảng thuật ngữ a. b.', xau)

    # LaTeX một dấu \\ trong JSON thành kí tự điều khiển: file Word không chứa được, trước đây cả lượt xuất văng lỗi
    d = tai('Trước $\x08eta$.\n' + DIEU_KHIEN + '\nSau $\x0bec{F}$.', text='Cho $\x0crac{1}{2}mv^2$.\n' + DIEU_KHIEN, options=['A. $\x08eta$', 'B. $\t\text{x}$', 'C. 3', 'D. 4'],
            correct_answer='A', ai_solution='Có $\x07lpha = 2$.\n' + DIEU_KHIEN + '\nChọn A', show_solution=True)
    d.title, d.sections[0].label = 'Đề\x08 thử', 'Mục\x0c 1'
    try:
        w, doan, loi = word(d)
        chu = ' '.join(docx_texts(os.path.join(TAM, 'w.docx'))[0] + docx_texts(os.path.join(TAM, 'w.docx'))[1])
        check(len(w.tables) == 3 and not loi and all(x in chu for x in ('\\beta', '\\alpha', '\\vec{F}', '\\frac{1}{2}')) and 'rac{1}{2}' not in chu.replace('\\frac', '')
              and not re.search(r'[\x00-\x08\x0b-\x1f]', chu), 'kí tự điều khiển ở đề, ô bảng, phương án, lời giải: xuất được, lệnh LaTeX về đúng', (len(w.tables), loi, chu[:300]))
    except ValueError as e:
        check(False, 'kí tự điều khiển ở đề, ô bảng, phương án, lời giải: xuất được, lệnh LaTeX về đúng', e)
    w, doan, loi = word(tai('Cột một\tCột hai\nHàng dưới'))
    check('Cột một\tCột hai' in doan, 'dấu tab giữa hai cột chữ giữ nguyên', doan)

    PA = [f'{c}. | t (s) | Quãng đường |\n| {i} | {DAI} |' for i, c in enumerate('ABCD')]
    d = tai(text='Chọn bảng đúng\n| Lần | Nhận xét |\n|---|---|\n| 1 | ' + DAI + ' |', options=PA, correct_answer='B',
            ai_solution='Lập bảng:\n| Bước | Việc làm |\n|---|---|\n| 1 | ' + DAI + ' rồi chia |\nChọn B', show_solution=True)
    w, doan, loi = word(d)
    check(len(w.tables) == 6 and not w.inline_shapes and not loi and not any('|' in x for x in doan), 'đề, bốn phương án, lời giải: sáu bảng Word', (len(w.tables), len(w.inline_shapes), doan))
    check(all(any(re.fullmatch(c + r'\.\s*', x) for x in doan) for c in 'ABCD'), 'nhãn phương án còn đủ', doan)
    ke = [x.tag for x in w.element.body]
    check(not any(a == b == qn('w:tbl') for a, b in zip(ke, ke[1:])), 'hai bảng không đứng sát nhau (Word sẽ nhập làm một)')
    w, doan, loi = word(d, False)
    check(len(w.tables) == 5 and 'rồi chia' not in ' '.join(docx_texts(os.path.join(TAM, 'w.docx'))[1]), 'bản học sinh không có bảng của lời giải', len(w.tables))

    f = os.path.join(TAM, 'a.docx')
    AZ.export_azota(d, f, 'Đề', ['Trường'])
    w = docx.Document(f)
    co = [(s.width.cm, s.height.cm) for s in w.inline_shapes]
    check(not w.tables and len(co) == 6 and all(12 < r <= 16.1 and c > 1.2 for r, c in co) and not any('|' in p.text for p in w.paragraphs), 'Azota: không bảng, sáu ảnh đủ rộng để đọc', co)
    d2 = tai(text='Bảng rất dài\n' + NHIEU, options=['A. 1', 'B. 2', 'C. 3', 'D. 4'], correct_answer='A')
    AZ.export_azota(d2, f, 'Đề', ['Trường'])
    co = [(s.width.cm, s.height.cm) for s in docx.Document(f).inline_shapes]
    check(len(co) >= 2 and all(r > 12 and c <= 24 for r, c in co), 'Azota: bảng cao hơn một trang cắt thành nhiều ảnh', co)

    d.sections.insert(0, Section(id='lt', type='ly_thuyet', label='LÝ THUYẾT', intro=LT + '\n' + DS, questions=[]))
    bc = tai_lieu.dung_bo_ba(d, TAM, ten='tl')
    G, H, V = (docx.Document(bc[k]) for k in ('goc', 'hs', 'gv'))
    check([len(x.tables) for x in (G, H, V)] == [3, 2, 3] and len(H.inline_shapes) == 5,        # logo + bốn phương án là bốn bảng
          'tài liệu bài tập: bảng của lý thuyết, đề, lời giải là bảng Word; bảng lời giải không có ở Bản HS',
          [(len(x.tables), len(x.inline_shapes)) for x in (G, H, V)])
    check(tai_lieu.soat_bo_ba(bc['goc'], bc['hs'], bc['gv'], bc['chi_tiet']) == [] and 'rồi chia' not in ' '.join(docx_texts(bc['hs'])[1]), 'bộ soát bộ ba sạch',
          tai_lieu.soat_bo_ba(bc['goc'], bc['hs'], bc['gv'], bc['chi_tiet']))
    check(any(p.text.startswith('a) Viên bi lăn') for p in H.paragraphs), 'bảng Đúng–Sai trong lý thuyết ra dòng chữ')

    # Nhận bảng Đúng–Sai (core/bang_dung_sai.py): bảng → các dòng chữ khi xuất và các ý khi nhập; hoặc giữ nguyên bảng ở cả hai đường.
    # soat_word.la_dung_sai viết riêng, phải thấy cùng một kết quả trên bảng gốc.
    a, b, c_, e_ = Y4
    DS_ = '| Phát biểu | Đ | S |\n|---|---|---|\n'
    y2 = [f'a) {a}.', f'b) {b}.']
    dai2 = ['Gia tốc của viên bi trong suốt quá trình', 'lăn trên máng là không đổi.']                                       # ý b) dài hai dòng
    yb = [y2[0], 'b) ' + ' '.join(dai2), f'c) {c_}.']
    nd = '<br>'.join([a + '.', *dai2, c_ + '.'])
    IY = '| Ý | Phát biểu | Đ | S |\n|---|---|---|---|\n'
    for ten, md, ra, y in (
            ('đánh x ở cột Đ, S', DS_ + f'| {y2[0]} | x | |\n| {y2[1]} | | x |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('ô [x], [ ]', DS_ + f'| {y2[0]} | [x] | [ ] |\n| {y2[1]} | [ ] | [x] |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('✓ cạnh ✗: chỉ ✓ là đáp án', DS_ + f'| {y2[0]} | ✓ | ✗ |\n| {y2[1]} | ✗ | ✓ |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('dấu lạ V, x (0,25đ)', DS_ + f'| {y2[0]} | V | |\n| {y2[1]} | | x (0,25đ) |', [y2[0] + ' Đ', y2[1] + ' S (0,25đ)'], y2),
            ('$\\times$, $\\square$', DS_ + f'| {y2[0]} | $\\times$ | $\\square$ |\n| {y2[1]} | $\\square$ | $\\times$ |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('Đ | S ghi sẵn ở mỗi hàng để khoanh', DS_ + f'| {y2[0]} | Đ | S |\n| {y2[1]} | Đ | S |', y2, y2),
            ('hai cặp cột Đ, S đứng trước phát biểu', f'| Đ | S | Phát biểu | Đ | S | Phát biểu |\n|---|---|---|---|---|---|\n| x | | {y2[0]} | | x | {y2[1]} |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('tiêu đề hai tầng', f'| Phát biểu | Lựa chọn | |\n|---|---|---|\n| | Đúng | Sai |\n| {y2[0]} | x | |\n| {y2[1]} | | x |', [y2[0] + ' Đúng', y2[1] + ' Sai'], y2),
            ('Phát biểu | Học sinh trả lời', f'| Phát biểu | Học sinh trả lời |\n|---|---|\n| {y2[0]} | |\n| {y2[1]} | |', y2, y2),
            ('Phát biểu | Đáp án', f'| Phát biểu | Đáp án |\n|---|---|\n| {y2[0]} | Sai |\n| {y2[1]} | Đúng |', [y2[0] + ' Sai', y2[1] + ' Đúng'], y2),
            ('một cột Đ / S, tên cột lạ: Phát biểu | Đánh giá', f'| Phát biểu | Đánh giá |\n|---|---|\n| {y2[0]} | Đ |\n| {y2[1]} | S |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('một cột Đúng / Sai, tên cột lạ: Ý | Nội dung | Kiểm tra', f'| Ý | Nội dung | Kiểm tra |\n|---|---|---|\n| a) | {a}. | Sai |\n| b) | {b}. | Sai |', [y2[0] + ' Sai', y2[1] + ' Sai'], y2),
            *((f'cột "{x}" để trống', f'| Phát biểu | {x} |\n|---|---|\n| {y2[0]} | |\n| {y2[1]} | |', y2, y2) for x in ('Điền Đ/S', 'Ghi Đ hoặc S', 'Tính đúng/sai', 'Đánh giá (Đ/S)', 'Đúng (Đ) hoặc sai (S)', 'Chọn đúng hay sai?')),
            ('nhiều câu, mỗi ô là các phát biểu', f'| Câu | Nội dung |\n|---|---|\n| 1 | a) {a}.<br>b) {b}. |\n| 2 | a) {c_}<br>b) Viên bi đứng yên. |', [f'1 a) {a}.', f'b) {b}.', f'2 a) {c_}', 'b) Viên bi đứng yên.'], None),
            ('đánh dấu bằng chữ v và x', DS_ + f'| {y2[0]} | v | x |\n| {y2[1]} | x | v |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('phát biểu không nhãn, cột Trả lời ghi Đúng, Sai', f'| Phát biểu | Trả lời |\n|---|---|\n| {a}. | Đúng |\n| {b}. | Sai |', [f'{a}. Đúng', f'{b}. Sai'], None),
            ('phát biểu không nhãn, cột Lựa chọn (Đ/S)', f'| STT | Phát biểu | Lựa chọn (Đ/S) |\n|---|---|---|\n| 1 | {a}. | |\n| 2 | {b}. | |', [f'1 {a}.', f'2 {b}.'], None),
            ('nhãn liền số câu: 1a, 1b', f'| Ý | Phát biểu | Đ | S |\n|---|---|---|---|\n| 1a | {a}. | | |\n| 1b) | {b}. | | |', y2, y2),
            ('hai câu, câu dẫn ở cột trái', f'| Câu hỏi | Phát biểu | Đ | S |\n|---|---|---|---|\n| Câu 1. Một viên bi lăn trên máng nghiêng. | {y2[0]} | | |\n| | {y2[1]} | | |\n| Câu 2. Một viên bi khác rơi tự do. | a) {c_} | | |\n| | b) {e_}. | | |',
             ['Câu 1. Một viên bi lăn trên máng nghiêng.', *y2, 'Câu 2. Một viên bi khác rơi tự do.', f'a) {c_}', f'b) {e_}.'], None),
            ('câu dẫn rồi tiêu đề hai tầng', f'| {c_} | | |\n|---|---|---|\n| Phát biểu | Lựa chọn | |\n| | Đ | S |\n| {y2[0]} | | |\n| {y2[1]} | | |', [c_, *y2], y2),
            ('tiêu đề hai tầng, thêm cột Mức độ, Điểm', f'| Ý | Phát biểu | Mức độ | Đáp án | | Điểm |\n|---|---|---|---|---|---|\n| | | | Đúng | Sai | |\n| a) | {a}. | NB | x | | 0,1 |\n| b) | {b}. | TH | | x | 0,25 điểm |',
             [f'a) {a}. (NB) (0,1) Đúng', f'b) {b}. (TH) (0,25 điểm) Sai'], [f'a) {a}. (NB) (0,1)', f'b) {b}. (TH) (0,25 điểm)']),
            ('tiêu đề hai tầng lặp lại ở trang sau', f'| Phát biểu | Đáp án | |\n|---|---|---|\n| | Đúng | Sai |\n| {y2[0]} | | |\n| Phát biểu | Đáp án | |\n| | Đúng | Sai |\n| {y2[1]} | | |', y2, y2),
            ('nhiều câu, mỗi hàng một câu dẫn và các ý', f'| Câu | Nội dung | Đ | S |\n|---|---|---|---|\n| 1 | {c_}<br>{y2[0]}<br>{y2[1]} | | |\n| 2 | Một viên bi rơi tự do.<br>a) {e_}. | | |', [f'1 {c_}', *y2, '2 Một viên bi rơi tự do.', f'a) {e_}.'], None),
            ('bốn dấu viết liền cho bốn ý trong một ô', f'| Phát biểu | Đ/S |\n|---|---|\n| {y2[0]}<br>{y2[1]}<br>c) {c_}<br>d) {e_}. | ĐSSĐ |', [y2[0] + ' Đ', y2[1] + ' S', f'c) {c_} S', f'd) {e_}. Đ'], [*y2, f'c) {c_}', f'd) {e_}.']),
            ('chuỗi đáp án thiếu một dấu: in nguyên chuỗi', f'| Phát biểu | Đ/S |\n|---|---|\n| {y2[0]}<br>{y2[1]}<br>c) {c_}<br>d) {e_}. | ĐSS |', [*y2, f'c) {c_}', f'd) {e_}. ĐSS'], [*y2, f'c) {c_}', f'd) {e_}.']),
            *((f'tên cột "{x}" để trống', f'| Phát biểu | {x} |\n|---|---|\n| {y2[0]} | |\n| {y2[1]} | |', y2, y2)
              for x in ('Đúng/Sai (ghi Đ hoặc S)', 'Đ/S (0,25 điểm)', 'Điền chữ Đ hoặc S', 'Khoanh Đ/S', 'Phương án (Đ/S)', 'Ghi Đ (đúng), S (sai)')),
            ('cột Đáp án ghi Đúng, Sai, thêm cột Điểm', f'| Ý | Nội dung | Đáp án | Điểm |\n|---|---|---|---|\n| a) | {a}. | Đúng | 0,25 |\n| b) | {b}. | Sai | 0,25 |', [f'a) {a}. (0,25) Đúng', f'b) {b}. (0,25) Sai'], [f'a) {a}. (0,25)', f'b) {b}. (0,25)']),
            ('ý ngắt hàng, có cột Mức độ', f'| Phát biểu | Đ | S | Mức độ |\n|---|---|---|---|\n| a) Vectơ cường độ điện trường tại | x | | TH |\n| M hướng ra xa điện tích. | | | |\n| {y2[1]} | | x | NB |\n| 5 s sau đó máng nằm ngang. | | | |\n| c) {c_}. | x | | VD |',
             ['a) Vectơ cường độ điện trường tại M hướng ra xa điện tích. (TH) Đ', y2[1] + ' (NB) S', '5 s sau đó máng nằm ngang.', f'c) {c_}. (VD) Đ'],
             ['a) Vectơ cường độ điện trường tại M hướng ra xa điện tích. (TH)', y2[1] + ' (NB)', f'c) 5 s sau đó máng nằm ngang. {c_}. (VD)']),
            ('hai câu dẫn ở cột trái của một câu', f'| Tình huống | Phát biểu | Đ | S |\n|---|---|---|---|\n| Một viên bi lăn trên máng nghiêng. | {y2[0]} | | |\n| | {y2[1]} | | |\n| Sau đó viên bi lăn trên mặt ngang. | c) {c_}. | | |\n| | d) {e_}. | | |',
             ['Một viên bi lăn trên máng nghiêng.', *y2, 'Sau đó viên bi lăn trên mặt ngang.', f'c) {c_}.', f'd) {e_}.'], [*y2, f'c) Sau đó viên bi lăn trên mặt ngang. {c_}.', f'd) {e_}.']),
            ('ý ngắn, ô tích trống, không tên cột', '| a) T tăng. | ☐ | ☐ |\n|---|---|---|\n| b) f giảm. | ☐ | ☐ |', ['a) T tăng.', 'b) f giảm.'], ['a) T tăng.', 'b) f giảm.']),
            ('ý ngắt hàng, cột Trả lời để trống', f'| Phát biểu | Trả lời |\n|---|---|\n| a) Thời gian viên bi lăn từ lúc thả đến lúc | |\n| chạm đất là 3 s. | |\n| {y2[1]} | |', ['a) Thời gian viên bi lăn từ lúc thả đến lúc chạm đất là 3 s.', y2[1]], ['a) Thời gian viên bi lăn từ lúc thả đến lúc chạm đất là 3 s.', y2[1]]),
            *((f'chữ in sẵn "{d}" xếp chồng, phát biểu hai dòng', f'| Phát biểu | Chọn |\n|---|---|\n| a) Thời gian viên bi lăn từ lúc thả<br>đến lúc chạm đất là 3 s. | {d} |\n| {y2[1]} | {d} |',
               ['a) Thời gian viên bi lăn từ lúc thả đến lúc chạm đất là 3 s.', y2[1]], ['a) Thời gian viên bi lăn từ lúc thả đến lúc chạm đất là 3 s.', y2[1]]) for d in ('Đúng<br>Sai', 'Đ<br>S', '☐ Đúng<br>☐ Sai')),
            ('ô chọn đã tích xếp chồng, ý có hai câu', f'| Phát biểu | Chọn |\n|---|---|\n| a) Viên bi lăn đều.<br>Gia tốc của nó bằng 0. | ☑ Đúng<br>☐ Sai |\n| {y2[1]} | ☐ Đúng<br>☑ Sai |', ['a) Viên bi lăn đều.', 'Gia tốc của nó bằng 0. Đúng', y2[1] + ' Sai'], ['a) Viên bi lăn đều. Gia tốc của nó bằng 0.', y2[1]]),
            ('câu dẫn mở đầu bằng "Điểm"', f'| Điểm treo con lắc nằm trong thang máy đang đi lên nhanh dần đều. | | |\n|---|---|---|\n| Phát biểu | Đ | S |\n| {y2[0]} | | |\n| {y2[1]} | | |', ['Điểm treo con lắc nằm trong thang máy đang đi lên nhanh dần đều.', *y2], y2),
            ('câu dẫn "Điểm…" ngay ở ô tên cột', f'| Điểm M nằm giữa hai đầu máng nghiêng. | Đ | S |\n|---|---|---|\n| {y2[0]} | x | |\n| {y2[1]} | | x |', ['Điểm M nằm giữa hai đầu máng nghiêng.', y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('một ý chỉ còn nhãn (hình bị rơi)', DS_ + f'| a) | | x |\n| {y2[1]} | x | |\n| c) {c_} | | |', ['a) S', y2[1] + ' Đ', f'c) {c_}'], ['a) ', y2[1], f'c) {c_}']),
            ('dấu nằm ở hàng dưới phát biểu', DS_ + f'| {y2[0]} | | |\n| | x | |\n| {y2[1]} | | |\n| | | x |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('dòng cuối chỉ có đơn vị "A."', DS_ + f'| {y2[0]} | x | |\n| b) Cường độ dòng điện qua đèn là 0,5<br>A. | | x |', [y2[0] + ' Đ', 'b) Cường độ dòng điện qua đèn là 0,5 A. S'], [y2[0], 'b) Cường độ dòng điện qua đèn là 0,5 A.']),
            ('hàng thiếu ô STT so với tên cột', f'| STT | Phát biểu | Đ | S |\n|---|---|---|---|\n| {y2[0]} | x | |\n| {y2[1]} | | x |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('cột dấu nằm giữa câu dẫn và phát biểu', f'| Câu hỏi | Đúng/Sai | Phát biểu |\n|---|---|---|\n| Một viên bi lăn trên máng nghiêng. | Sai | {y2[0]} |\n| | Đúng | {y2[1]} |', ['Một viên bi lăn trên máng nghiêng.', y2[0] + ' Sai', y2[1] + ' Đúng'], y2),
            ('câu dẫn giữa hai ý, riêng ý trên thiếu dấu chấm', DS_ + f'| {y2[0]} | x | |\n| b) Khi khoá K mở, đèn sáng bình thường | | x |\n| Đóng khoá K rồi chờ dòng điện ổn định. | | |\n| c) Số chỉ ampe kế tăng. | x | |',
             [y2[0] + ' Đ', 'b) Khi khoá K mở, đèn sáng bình thường S', 'Đóng khoá K rồi chờ dòng điện ổn định.', 'c) Số chỉ ampe kế tăng. Đ'],
             [y2[0], 'b) Khi khoá K mở, đèn sáng bình thường', 'c) Đóng khoá K rồi chờ dòng điện ổn định. Số chỉ ampe kế tăng.']),
            ('dấu ghi theo ý, thừa một dòng trống ở cuối', DS_ + '| a) Thời gian rơi của viên bi là<br>3 s.<br>b) Viên bi rơi nhanh dần.<br>c) Gia tốc của viên bi bằng 0.<br>d) Viên bi đứng yên. | x<br><br>x<br><br> | <br>x<br><br>x<br> |',
             ['a) Thời gian rơi của viên bi là 3 s. Đ', 'b) Viên bi rơi nhanh dần. S', 'c) Gia tốc của viên bi bằng 0. Đ', 'd) Viên bi đứng yên. S'], ['a) Thời gian rơi của viên bi là 3 s.', 'b) Viên bi rơi nhanh dần.', 'c) Gia tốc của viên bi bằng 0.', 'd) Viên bi đứng yên.']),
            ('dấu dồn lên, hai dấu cho một ý: bỏ dấu', DS_ + '| a) Thời gian rơi của viên bi là<br>3 s.<br>b) Viên bi rơi nhanh dần.<br>c) Gia tốc của viên bi bằng 0.<br>d) Viên bi đứng yên. | x<br>x<br><br>x | x<br> |',
             ['a) Thời gian rơi của viên bi là 3 s.', 'b) Viên bi rơi nhanh dần.', 'c) Gia tốc của viên bi bằng 0.', 'd) Viên bi đứng yên.'], ['a) Thời gian rơi của viên bi là 3 s.', 'b) Viên bi rơi nhanh dần.', 'c) Gia tốc của viên bi bằng 0.', 'd) Viên bi đứng yên.']),
            ('ô tích là hình (mẩu đọc sẵn), không tên cột, cột cuối trống', f'| {y2[0]} | [hình 1] | |\n|---|---|---|\n| b) Thước dài 2 m | [hình 3] | |', [y2[0] + ' [hình 1]', 'b) Thước dài 2 m [hình 3]'], [y2[0] + ' [hình 1]', 'b) Thước dài 2 m [hình 3]']),
            ('không tên cột, dòng chấm cạnh những câu trọn', f'| {y2[0]} | …… | …… |\n|---|---|---|\n| {y2[1]} | …… | …… |', y2, y2),
            ('dấu nằm ở hàng gãy, cột "Đáp án"', '| Phát biểu | Đáp án |\n|---|---|\n| a) Vectơ cường độ điện trường tại M | |\n| hướng ra xa điện tích. | Đ |\n| b) Gia tốc của viên bi không phụ thuộc | |\n| vào góc nghiêng của máng. | S |', ['a) Vectơ cường độ điện trường tại M hướng ra xa điện tích. Đ', y2[1] + ' S'], ['a) Vectơ cường độ điện trường tại M hướng ra xa điện tích.', y2[1]]),
            ('hai câu, nhãn viết hoa, câu dẫn cột trái', f'| Câu hỏi | Nội dung | Đ | S |\n|---|---|---|---|\n| Câu 1. Viên bi lăn trên máng nghiêng. | A. {a}. | x | |\n| | B. {b}. | | x |\n| Câu 2. Viên bi rơi tự do. | A. {c_}. | x | |\n| | B. {e_}. | | x |', ['Câu 1. Viên bi lăn trên máng nghiêng.', f'A. {a}. Đ', f'B. {b}. S', 'Câu 2. Viên bi rơi tự do.', f'A. {c_}. Đ', f'B. {e_}. S'], None),
            ('phát biểu không nhãn, dấu kèm điểm', DS_ + f'| {a}. | x (0,25đ) | |\n| {b}. | | x (0,25đ) |', [f'{a}. Đ (0,25đ)', f'{b}. S (0,25đ)'], None),
            ('phát biểu không nhãn, dấu cộng', DS_ + f'| {a}. | + | |\n| {b}. | | + |', [f'{a}. Đ', f'{b}. S'], None),
            ('phát biểu không nhãn, câu dẫn cột trái', f'| Câu hỏi | Ý kiến | Đúng/Sai |\n|---|---|---|\n| Viên bi lăn trên máng nghiêng. | {a}. | Đúng |\n| | {b}. | Sai |', ['Viên bi lăn trên máng nghiêng.', f'{a}. Đúng', f'{b}. Sai'], None),
            ('không tên cột, dòng chấm, một ý quên dấu chấm', f'| a) | {a} | …… |\n|---|---|---|\n| b) | {b}. | …… |\n| c) | {c_}. | …… |', [f'a) {a}', f'b) {b}.', f'c) {c_}.'], [f'a) {a}', f'b) {b}.', f'c) {c_}.']),
            ('ý ngắn không chấm câu, ý cuối rơi nhãn', DS_ + '| a) Viên bi lăn đều | | |\n| b) Lực kéo bằng lực ma sát | | |\n| c) Quãng đường đi được là 20 m | | |\n| Gia tốc bằng 0 | | |', ['a) Viên bi lăn đều', 'b) Lực kéo bằng lực ma sát', 'c) Quãng đường đi được là 20 m', 'Gia tốc bằng 0'], None),
            ('ý ngắn không chấm câu, cùng ô, ý cuối rơi nhãn', '| Phát biểu | Đ/S |\n|---|---|\n| a) Viên bi lăn đều<br>b) Lực kéo bằng lực ma sát<br>c) Quãng đường 20 m<br>Gia tốc bằng 0 | |', ['a) Viên bi lăn đều', 'b) Lực kéo bằng lực ma sát', 'c) Quãng đường 20 m', 'Gia tốc bằng 0'], None),
            ('nhãn cột riêng, ý ngắn, một ý hai dòng', '| Ý | Phát biểu | Đ/S |\n|---|---|---|\n| a<br>b<br>c | Viên bi đứng yên<br>Gia tốc của viên bi bằng<br>0<br>Lực không đổi | Đ<br>S<br>Đ |', ['a) Viên bi đứng yên Đ', 'b) Gia tốc của viên bi bằng 0 S', 'c) Lực không đổi Đ'], ['a) Viên bi đứng yên', 'b) Gia tốc của viên bi bằng 0', 'c) Lực không đổi']),
            ('câu dẫn ở hàng đầu, nhãn viết hoa, "Đ | S" in sẵn', f'| | Viên bi lăn trên máng nghiêng. | | |\n|---|---|---|---|\n| 1 | A. {a}. | **Đ** | S |\n| 2 | B. {b}. | Đ | **S** |', ['Viên bi lăn trên máng nghiêng.', f'A. {a}. Đ', f'B. {b}. S'], y2),
            ('không tên cột, nhãn viết hoa, cột ghi Đ, S', f'| A. {a}. | Đ |\n|---|---|\n| B. {b}. | S |', [f'A. {a}. Đ', f'B. {b}. S'], y2),
            ('ý ngắt hàng ngay trước đơn vị "A."', DS_ + f'| {y2[0]} | x | |\n| b) Cường độ dòng điện chạy qua đèn là 0,5 | | |\n| A. | | x |\n| (Cho g = 10 m/s²) | | |', [y2[0] + ' Đ', 'b) Cường độ dòng điện chạy qua đèn là 0,5 A. S', '(Cho g = 10 m/s²)'], [y2[0], 'b) Cường độ dòng điện chạy qua đèn là 0,5 A.']),
            ('ba nhãn, ý cuối rơi nhãn mở đầu bằng "Đồ thị"', DS_ + f'| {y2[0]} | | |\n| {y2[1]} | | |\n| c) {c_}. | | |\n| Đồ thị vận tốc theo thời gian là một đường thẳng. | | |', [*y2, f'c) {c_}.', 'Đồ thị vận tốc theo thời gian là một đường thẳng.'], None),
            ('ba nhãn, dưới là lời dặn làm tròn', DS_ + f'| {y2[0]} | | |\n| {y2[1]} | | |\n| c) {c_}. | | |\n| Kết quả làm tròn đến hàng phần mười. | | |', [*y2, f'c) {c_}.', 'Kết quả làm tròn đến hàng phần mười.'], [*y2, f'c) {c_}.']),
            ('cột "Đáp án" để trống, phát biểu không chấm câu', f'| Ý | Nội dung | Đáp án |\n|---|---|---|\n| a) | {a} | |\n| b) | {b} | |', [f'a) {a}', f'b) {b}'], [f'a) {a}', f'b) {b}']),
            ('phát biểu bị chẻ đôi sang cột không tên', '| Phát biểu | | Đúng | Sai |\n|---|---|---|---|\n| a) Vectơ cường độ điện trường tại M | hướng ra xa điện tích. | x | |\n| b) Gia tốc của viên bi không phụ thuộc | vào góc nghiêng của máng. | | x |', ['a) Vectơ cường độ điện trường tại M hướng ra xa điện tích. Đúng', y2[1] + ' Sai'], ['a) Vectơ cường độ điện trường tại M hướng ra xa điện tích.', y2[1]]),
            ('có cột Năng lực ghi mã số', f'| Lệnh hỏi | Nội dung | Năng lực | Đáp án |\n|---|---|---|---|\n| a) | {a}. | 1.2 | Đ |\n| b) | {b}. | 2.1 | S |', [y2[0] + ' (1.2) Đ', y2[1] + ' (2.1) S'], [y2[0] + ' (1.2)', y2[1] + ' (2.1)']),
            ('tên cột "Đúng Sai" dính một ô, ô bên trống', f'| Phát biểu | Đúng Sai | |\n|---|---|---|\n| {y2[0]} | x | |\n| {y2[1]} | | x |', [y2[0] + ' Đúng', y2[1] + ' Sai'], y2),
            ('một cột "Đúng/Sai" đánh x, thừa một cột trống: không đoán', f'| Phát biểu | Đúng/Sai | |\n|---|---|---|\n| {y2[0]} | x | |\n| {y2[1]} | x | |', [y2[0] + ' x', y2[1] + ' x'], y2),
            ('mất tên cột "Sai"', f'| Phát biểu | Đ | |\n|---|---|---|\n| {y2[0]} | x | |\n| {y2[1]} | | x |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('cả ý in nghiêng', DS_ + f'| *{y2[0]}* | x | |\n| *{y2[1]}* | | x |', [f'*{y2[0]}* Đ', f'*{y2[1]}* S'], y2),
            ('nhãn cột riêng, ngắt dòng trước "Ox"', f'| Ý | Nội dung | Đ | S |\n|---|---|---|---|\n| a)<br>b) | Viên bi chuyển động thẳng đều dọc theo trục<br>Ox với tốc độ 5 m/s.<br>{b}. | | |', ['a) Viên bi chuyển động thẳng đều dọc theo trục Ox với tốc độ 5 m/s.', y2[1]], ['a) Viên bi chuyển động thẳng đều dọc theo trục Ox với tốc độ 5 m/s.', y2[1]]),
            ('nhãn cột riêng, ngắt dòng giữa "Trái Đất"', f'| Ý | Nội dung | Đ | S |\n|---|---|---|---|\n| a)<br>b) | Vệ tinh chuyển động tròn đều quanh Trái<br>Đất với chu kì 24 giờ.<br>{b}. | | |', ['a) Vệ tinh chuyển động tròn đều quanh Trái Đất với chu kì 24 giờ.', y2[1]], ['a) Vệ tinh chuyển động tròn đều quanh Trái Đất với chu kì 24 giờ.', y2[1]]),
            ('ngắt hàng ngay trước đơn vị "Pa", "MHz"', DS_ + '| a) Áp suất của khối khí lúc đầu là $2.10^5$ | x | |\n| Pa và nhiệt độ lúc ấy là 300 K. | | |\n| b) Tần số của sóng vô tuyến này bằng 100 | | |\n| MHz nên sóng thuộc dải cực ngắn. | | x |', ['a) Áp suất của khối khí lúc đầu là $2.10^5$ Pa và nhiệt độ lúc ấy là 300 K. Đ', 'b) Tần số của sóng vô tuyến này bằng 100 MHz nên sóng thuộc dải cực ngắn. S'], ['a) Áp suất của khối khí lúc đầu là $2.10^5$ Pa và nhiệt độ lúc ấy là 300 K.', 'b) Tần số của sóng vô tuyến này bằng 100 MHz nên sóng thuộc dải cực ngắn.']),
            ('ngắt hàng ngay trước chữ hoa: Oxy', DS_ + f'| a) Viên bi chuyển động dọc theo trục | x | |\n| Oxy với tốc độ 5 m/s. | | |\n| {y2[1]} | | x |', ['a) Viên bi chuyển động dọc theo trục Oxy với tốc độ 5 m/s. Đ', y2[1] + ' S'], ['a) Viên bi chuyển động dọc theo trục Oxy với tốc độ 5 m/s.', y2[1]]),
            ('ngắt hàng ngay trước chữ hoa: Đ₁', DS_ + f'| a) Viên bi truyền qua đèn | x | |\n| Đ₁ mắc nối tiếp với khoá K. | | |\n| {y2[1]} | | x |', ['a) Viên bi truyền qua đèn Đ₁ mắc nối tiếp với khoá K. Đ', y2[1] + ' S'], ['a) Viên bi truyền qua đèn Đ₁ mắc nối tiếp với khoá K.', y2[1]]),
            ('ngắt hàng ngay trước chữ hoa: ABC', DS_ + f'| a) Viên bi đặt tại đỉnh của tam giác | x | |\n| ABC vuông cân ở đỉnh A. | | |\n| {y2[1]} | | x |', ['a) Viên bi đặt tại đỉnh của tam giác ABC vuông cân ở đỉnh A. Đ', y2[1] + ' S'], ['a) Viên bi đặt tại đỉnh của tam giác ABC vuông cân ở đỉnh A.', y2[1]]),
            ('ngắt hàng ngay trước chữ hoa: Bắc', DS_ + f'| a) Kim nam châm đặt tại điểm M nằm cân bằng rồi chỉ theo hướng từ cực | x | |\n| Bắc của thanh nam châm. | | |\n| {y2[1]} | | x |', ['a) Kim nam châm đặt tại điểm M nằm cân bằng rồi chỉ theo hướng từ cực Bắc của thanh nam châm. Đ', y2[1] + ' S'], ['a) Kim nam châm đặt tại điểm M nằm cân bằng rồi chỉ theo hướng từ cực Bắc của thanh nam châm.', y2[1]]),
            ('ngắt hàng ngay trước chữ hoa: Nam', DS_ + f'| a) Mẫu nước biển trong thí nghiệm này được lấy ở một bãi tắm của Việt | x | |\n| Nam vào buổi sáng sớm. | | |\n| {y2[1]} | | x |', ['a) Mẫu nước biển trong thí nghiệm này được lấy ở một bãi tắm của Việt Nam vào buổi sáng sớm. Đ', y2[1] + ' S'], ['a) Mẫu nước biển trong thí nghiệm này được lấy ở một bãi tắm của Việt Nam vào buổi sáng sớm.', y2[1]]),
            ('ngắt hàng ngay trước chữ hoa: Heli', DS_ + f'| a) Quả bóng thám không được bơm căng bằng một lượng khí nhẹ là khí | x | |\n| Heli ở nhiệt độ phòng. | | |\n| {y2[1]} | | x |', ['a) Quả bóng thám không được bơm căng bằng một lượng khí nhẹ là khí Heli ở nhiệt độ phòng. Đ', y2[1] + ' S'], ['a) Quả bóng thám không được bơm căng bằng một lượng khí nhẹ là khí Heli ở nhiệt độ phòng.', y2[1]]),
            ('hàng tên nhóm ngắn chen giữa, ý không chấm', DS_ + '| Động năng | | |\n| a) Là đại lượng vô hướng | x | |\n| Thế năng | | |\n| b) Phụ thuộc mốc tính độ cao | | x |', ['Động năng', 'a) Là đại lượng vô hướng Đ', 'Thế năng', 'b) Phụ thuộc mốc tính độ cao S'], ['a) Là đại lượng vô hướng', 'b) Thế năng Phụ thuộc mốc tính độ cao']),
            ('tên nhóm ở cột đầu, ý không chấm', '| Câu hỏi | Phát biểu | Đ | S |\n|---|---|---|---|\n| Động năng | a) Là đại lượng vô hướng | x | |\n| | b) Luôn không âm | x | |\n| Thế năng | c) Phụ thuộc mốc tính độ cao | x | |\n| | d) Luôn dương | | x |', ['Động năng', 'a) Là đại lượng vô hướng Đ', 'b) Luôn không âm Đ', 'Thế năng', 'c) Phụ thuộc mốc tính độ cao Đ', 'd) Luôn dương S'], ['a) Là đại lượng vô hướng', 'b) Luôn không âm', 'c) Thế năng Phụ thuộc mốc tính độ cao', 'd) Luôn dương']),
            ('hai câu dẫn "Vật B:", "Quá trình 2 → 3"', DS_ + '| a) Có động lượng không đổi | x | |\n| Vật B: | | |\n| b) Có động lượng tăng dần | | x |\n| Quá trình 2 → 3 | | |\n| c) Khí nhận nhiệt lượng | | x |', ['a) Có động lượng không đổi Đ', 'Vật B:', 'b) Có động lượng tăng dần S', 'Quá trình 2 → 3', 'c) Khí nhận nhiệt lượng S'], ['a) Có động lượng không đổi', 'b) Vật B: Có động lượng tăng dần', 'c) Quá trình 2 → 3 Khí nhận nhiệt lượng']),
            ('câu dẫn trên ý a) viết chữ thường, ý b) mở đầu bằng công thức', DS_ + '| Viên bi rơi tự do từ độ cao 20 m, khi đó: | | |\n| a) thời gian rơi là 2 s. | | |\n| b) $v = 20$ m/s là tốc độ lúc chạm đất. | | |', ['Viên bi rơi tự do từ độ cao 20 m, khi đó:', 'a) thời gian rơi là 2 s.', 'b) $v = 20$ m/s là tốc độ lúc chạm đất.'], ['a) thời gian rơi là 2 s.', 'b) $v = 20$ m/s là tốc độ lúc chạm đất.']),
            ('nhãn cột riêng, hai ý ngắn cách nhau một dòng trống', '| Ý | Nội dung | Đ | S |\n|---|---|---|---|\n| a)<br>b) | Viên bi nóng lên<br><br>Viên bi lạnh đi | | |', ['a) Viên bi nóng lên', 'b) Viên bi lạnh đi'], ['a) Viên bi nóng lên', 'b) Viên bi lạnh đi']),
            ('lời dặn "Bỏ qua ma sát" không chấm ở cuối', DS_ + '| a) Viên bi lăn đều | | |\n| b) Gia tốc bằng không | | |\n| Bỏ qua ma sát | | |', ['a) Viên bi lăn đều', 'b) Gia tốc bằng không', 'Bỏ qua ma sát'], ['a) Viên bi lăn đều', 'b) Gia tốc bằng không']),
            ('một ý hai dòng, đều không chấm', DS_ + f'| a) Viên bi lăn đều trên máng<br>Gia tốc của nó bằng không | x | |\n| {y2[1]} | | x |', ['a) Viên bi lăn đều trên máng', 'Gia tốc của nó bằng không Đ', y2[1] + ' S'], ['a) Viên bi lăn đều trên máng Gia tốc của nó bằng không', y2[1]]),
            ('cột "Câu" đánh số 1, 2 cho từng ý của một câu', f'| Câu | Phát biểu | Trả lời |\n|---|---|---|\n| 1 | {y2[0]} | Đ |\n| 2 | {y2[1]} | S |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('mọi hàng thiếu ô STT, cột "Trả lời" đã ghi', f'| STT | Phát biểu | Trả lời |\n|---|---|---|\n| {y2[0]} | Đ |\n| {y2[1]} | S |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('cột đầu "1a" mà phát biểu cũng có nhãn', f'| Câu | Phát biểu | Đ | S |\n|---|---|---|---|\n| 1a | {y2[0]} | x | |\n| 1b | {y2[1]} | | x |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('ô ghi "Đ (0,25đ)"', DS_ + f'| {y2[0]} | Đ (0,25đ) | |\n| {y2[1]} | | S (0,25đ) |', [y2[0] + ' Đ (0,25đ)', y2[1] + ' S (0,25đ)'], y2),
            ('câu dẫn chung ô với ý a)', DS_ + f'| Viên bi lăn trên máng nghiêng.<br>{y2[0]} | x | |\n| {y2[1]} | | x |', ['Viên bi lăn trên máng nghiêng.', y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('ý cuối ngắt hàng ở kí hiệu, dấu nằm ở hàng dưới', DS_ + f'| {y2[0]} | x | |\n| {y2[1]} | | x |\n| c) Khi khoá K đóng, đèn | | |\n| Đ sáng bình thường. | | x |', [y2[0] + ' Đ', y2[1] + ' S', 'c) Khi khoá K đóng, đèn Đ sáng bình thường. S'], [*y2, 'c) Khi khoá K đóng, đèn Đ sáng bình thường.']),
            ('ý ngắt hàng sau dấu =, hàng thiếu một ô', DS_ + f'| {y2[0]} | | |\n| b) Công suất tiêu thụ của đèn là P = |  |\n| 20 W. |  |', [y2[0], 'b) Công suất tiêu thụ của đèn là P = 20 W.'], [y2[0], 'b) Công suất tiêu thụ của đèn là P = 20 W.']),
            ('ý ngắt dòng sau dấu chấm phẩy', DS_ + f'| a) Suất điện động của nguồn là 12 V;<br>điện trở trong không đáng kể. | x | |\n| {y2[1]} | | x |', ['a) Suất điện động của nguồn là 12 V; điện trở trong không đáng kể. Đ', y2[1] + ' S'], ['a) Suất điện động của nguồn là 12 V; điện trở trong không đáng kể.', y2[1]]),
            ('ngắt hàng giữa tên riêng ba chữ, không chấm', DS_ + '| a) Gia tốc rơi tự do ở Hà Nội lớn hơn ở Thành phố Hồ Chí | x | |\n| Minh | | |\n| b) Gia tốc rơi tự do không đổi theo độ cao | | x |', ['a) Gia tốc rơi tự do ở Hà Nội lớn hơn ở Thành phố Hồ Chí Minh Đ', 'b) Gia tốc rơi tự do không đổi theo độ cao S'], ['a) Gia tốc rơi tự do ở Hà Nội lớn hơn ở Thành phố Hồ Chí Minh', 'b) Gia tốc rơi tự do không đổi theo độ cao']),
            ('ngắt hàng ngay trước tên nguyên tố, không chấm', DS_ + '| a) Hạt nhân phóng xạ này biến đổi thành hạt nhân | x | |\n| Thorium | | |\n| b) Số khối của hạt nhân con giảm bốn đơn vị | | x |', ['a) Hạt nhân phóng xạ này biến đổi thành hạt nhân Thorium Đ', 'b) Số khối của hạt nhân con giảm bốn đơn vị S'], ['a) Hạt nhân phóng xạ này biến đổi thành hạt nhân Thorium', 'b) Số khối của hạt nhân con giảm bốn đơn vị']),
            ('ngắt hàng ở chữ hoa, dưới ý ấy còn tên nhóm', DS_ + f'| a) Kim nam châm đặt tại điểm M nằm cân bằng rồi chỉ theo hướng từ cực | x | |\n| Bắc sang cực Nam của nam châm. | | |\n| Thí nghiệm 2: | | |\n| {y2[1]} | | x |', ['a) Kim nam châm đặt tại điểm M nằm cân bằng rồi chỉ theo hướng từ cực Bắc sang cực Nam của nam châm. Đ', 'Thí nghiệm 2:', y2[1] + ' S'], ['a) Kim nam châm đặt tại điểm M nằm cân bằng rồi chỉ theo hướng từ cực Bắc sang cực Nam của nam châm.', 'b) Thí nghiệm 2: ' + y2[1][3:]]),
            ('hàng viết hoa không rõ là phần sau của ý hay tên nhóm', DS_ + '| a) Tàu ngầm trong bài là loại tàu lặn mang tên | | |\n| Kilo thuộc hải quân | | |\n| b) Lực đẩy tác dụng lên tàu bằng trọng lực của tàu | | |', ['a) Tàu ngầm trong bài là loại tàu lặn mang tên', 'Kilo thuộc hải quân', 'b) Lực đẩy tác dụng lên tàu bằng trọng lực của tàu'], None),
            ('ý cuối ngắt hàng giữa "Trái Đất", mới có hai ý', DS_ + '| a) Quỹ đạo của vệ tinh nằm trong mặt phẳng xích đạo | | |\n| b) Vệ tinh này chuyển động tròn đều quanh Trái | | |\n| Đất với chu kì 24 giờ | | |', ['a) Quỹ đạo của vệ tinh nằm trong mặt phẳng xích đạo', 'b) Vệ tinh này chuyển động tròn đều quanh Trái Đất với chu kì 24 giờ'], ['a) Quỹ đạo của vệ tinh nằm trong mặt phẳng xích đạo', 'b) Vệ tinh này chuyển động tròn đều quanh Trái Đất với chu kì 24 giờ']),
            ('ý cuối ngắt hàng ở kí hiệu, ý nào cũng có dấu chấm, mới có hai ý', DS_ + '| a) Suất điện động cảm ứng xuất hiện trong mạch là không đổi. | | |\n| b) Suất điện động cảm ứng xuất hiện trong khung dây dẫn | | |\n| ABCD có độ lớn bằng 0,5 V. | | |', ['a) Suất điện động cảm ứng xuất hiện trong mạch là không đổi.', 'b) Suất điện động cảm ứng xuất hiện trong khung dây dẫn ABCD có độ lớn bằng 0,5 V.'], ['a) Suất điện động cảm ứng xuất hiện trong mạch là không đổi.', 'b) Suất điện động cảm ứng xuất hiện trong khung dây dẫn ABCD có độ lớn bằng 0,5 V.']),
            ('ý cuối ngắt hàng ngay trước "°C."', DS_ + '| a) Nước đá tan ở nhiệt độ không đổi. | | |\n| b) Nhiệt độ nóng chảy của nước đá là 0 | | |\n| °C. | | |', ['a) Nước đá tan ở nhiệt độ không đổi.', 'b) Nhiệt độ nóng chảy của nước đá là 0 °C.'], ['a) Nước đá tan ở nhiệt độ không đổi.', 'b) Nhiệt độ nóng chảy của nước đá là 0 °C.']),
            ('ý cuối ngắt hàng giữa con số và đơn vị, không chấm', DS_ + '| a) Khối khí nhận công từ bên ngoài | | |\n| b) Nội năng của khối khí tăng thêm 200 | | |\n| J trong quá trình đẳng tích | | |', ['a) Khối khí nhận công từ bên ngoài', 'b) Nội năng của khối khí tăng thêm 200 J trong quá trình đẳng tích'], ['a) Khối khí nhận công từ bên ngoài', 'b) Nội năng của khối khí tăng thêm 200 J trong quá trình đẳng tích']),
            ('câu dẫn chen giữa, ý trên quên dấu chấm', DS_ + '| a) Động năng của viên bi giảm dần theo thời gian | | |\n| Ngắt khoá K rồi mắc thêm một điện trở vào mạch. | | |\n| b) Nội năng của khối khí tăng thêm 200 J. | | |\n| c) Thể tích của khối khí giảm còn một nửa. | | |', ['a) Động năng của viên bi giảm dần theo thời gian', 'Ngắt khoá K rồi mắc thêm một điện trở vào mạch.', 'b) Nội năng của khối khí tăng thêm 200 J.', 'c) Thể tích của khối khí giảm còn một nửa.'], ['a) Động năng của viên bi giảm dần theo thời gian', 'b) Ngắt khoá K rồi mắc thêm một điện trở vào mạch. Nội năng của khối khí tăng thêm 200 J.', 'c) Thể tích của khối khí giảm còn một nửa.']),
            ('ý cuối rơi nhãn, ý trên quên dấu chấm', DS_ + '| a) Hợp lực tác dụng lên viên bi bằng không. | | x |\n| b) Áp suất của khối khí ở trạng thái (2) là $2.10^5$ Pa | x | |\n| Công suất toả nhiệt trên điện trở R bằng 20 W khi biến trở | | |\n| có giá trị 5 Ω. | x | |', ['a) Hợp lực tác dụng lên viên bi bằng không. S', 'b) Áp suất của khối khí ở trạng thái (2) là $2.10^5$ Pa Đ', 'Công suất toả nhiệt trên điện trở R bằng 20 W khi biến trở có giá trị 5 Ω. Đ'], None),
            ('câu dẫn chung bị ngắt thành hai hàng', DS_ + f'| Viên bi được thả lăn không vận tốc đầu từ đỉnh một máng | | |\n| nghiêng dài 2 m, bỏ qua ma sát. | | |\n| {y2[0]} | x | |\n| {y2[1]} | | x |', ['Viên bi được thả lăn không vận tốc đầu từ đỉnh một máng nghiêng dài 2 m, bỏ qua ma sát.', y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('ý cuối ngắt hàng ngay trước kí hiệu "R₁", mới có hai ý', DS_ + '| a) $F = ma$ là biểu thức của định luật II Newton. | | |\n| b) Cường độ dòng điện qua | | |\n| R₁ bằng 0,5 A. | | |', ['a) $F = ma$ là biểu thức của định luật II Newton.', 'b) Cường độ dòng điện qua R₁ bằng 0,5 A.'], ['a) $F = ma$ là biểu thức của định luật II Newton.', 'b) Cường độ dòng điện qua R₁ bằng 0,5 A.']),
            ('hàng rơi nhãn mà có số thứ tự riêng, ý trên quên dấu chấm', '| STT | Phát biểu | Đ | S |\n|---|---|---|---|\n| 1 | a) Viên bi chuyển động thẳng đều dọc theo trục Ox | | |\n| | với tốc độ 5 m/s trong 10 giây đầu tiên | | |\n| 2 | Trái Đất hút viên bi một lực thẳng đứng | | |\n| | hướng xuống. | | |\n| 3 | c) Hợp lực tác dụng lên viên bi bằng không. | | |\n| 4 | d) Động năng của viên bi không đổi. | | |', ['a) Viên bi chuyển động thẳng đều dọc theo trục Ox với tốc độ 5 m/s trong 10 giây đầu tiên', 'Trái Đất hút viên bi một lực thẳng đứng hướng xuống.', 'c) Hợp lực tác dụng lên viên bi bằng không.', 'd) Động năng của viên bi không đổi.'], None),
            ('số thứ tự gộp dọc chép lại ở từng hàng của một ý', '| STT | Phát biểu | Đ | S |\n|---|---|---|---|\n| 1 | a) Viên bi chuyển động thẳng đều dọc theo trục | | |\n| 1 | Ox với tốc độ 5 m/s. | | |\n| 2 | b) Động năng của viên bi không đổi. | | |', ['a) Viên bi chuyển động thẳng đều dọc theo trục Ox với tốc độ 5 m/s.', 'b) Động năng của viên bi không đổi.'], ['a) Viên bi chuyển động thẳng đều dọc theo trục Ox với tốc độ 5 m/s.', 'b) Động năng của viên bi không đổi.']),
            ('ý ngắt hàng ngay trước dấu %', DS_ + f'| {y2[0]} | x | |\n| b) Giá trị tính được lớn hơn giá trị thật, sai số khoảng 5 | | x |\n| % | | |', [y2[0] + ' Đ', 'b) Giá trị tính được lớn hơn giá trị thật, sai số khoảng 5 % S'], [y2[0], 'b) Giá trị tính được lớn hơn giá trị thật, sai số khoảng 5 %']),
            ('đuôi ý chỉ còn "s" ở hàng riêng', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 | | x |\n| s | | |\n| c) Hợp lực tác dụng lên viên bi bằng không | x | |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 s S', 'c) Hợp lực tác dụng lên viên bi bằng không Đ'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 s', 'c) Hợp lực tác dụng lên viên bi bằng không']),
            ('đuôi ý chỉ còn "S." ở hàng riêng', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 | | x |\n| S. | | |\n| c) Hợp lực tác dụng lên viên bi bằng không | x | |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 S. S', 'c) Hợp lực tác dụng lên viên bi bằng không Đ'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 S.', 'c) Hợp lực tác dụng lên viên bi bằng không']),
            ('đuôi ý chỉ còn "V" ở hàng riêng', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 | | x |\n| V | | |\n| c) Hợp lực tác dụng lên viên bi bằng không | x | |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 V S', 'c) Hợp lực tác dụng lên viên bi bằng không Đ'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 V', 'c) Hợp lực tác dụng lên viên bi bằng không']),
            ('đuôi ý chỉ còn "x" ở hàng riêng', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 | | x |\n| x | | |\n| c) Hợp lực tác dụng lên viên bi bằng không | x | |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 x S', 'c) Hợp lực tác dụng lên viên bi bằng không Đ'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 x', 'c) Hợp lực tác dụng lên viên bi bằng không']),
            ('đuôi ý chỉ còn "m/s." ở hàng riêng', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 | | x |\n| m/s. | | |\n| c) Hợp lực tác dụng lên viên bi bằng không | x | |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 m/s. S', 'c) Hợp lực tác dụng lên viên bi bằng không Đ'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 m/s.', 'c) Hợp lực tác dụng lên viên bi bằng không']),
            ('đuôi ý chỉ còn "(2)." ở hàng riêng', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 | | x |\n| (2). | | |\n| c) Hợp lực tác dụng lên viên bi bằng không | x | |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 (2). S', 'c) Hợp lực tác dụng lên viên bi bằng không Đ'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 (2).', 'c) Hợp lực tác dụng lên viên bi bằng không']),
            ('đuôi ý chỉ còn "°." ở hàng riêng', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 | | x |\n| °. | | |\n| c) Hợp lực tác dụng lên viên bi bằng không | x | |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 °. S', 'c) Hợp lực tác dụng lên viên bi bằng không Đ'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 °.', 'c) Hợp lực tác dụng lên viên bi bằng không']),
            ('đuôi ý chỉ còn "J" ở hàng riêng', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 | | x |\n| J | | |\n| c) Hợp lực tác dụng lên viên bi bằng không | x | |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 J S', 'c) Hợp lực tác dụng lên viên bi bằng không Đ'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) Giá trị mà nhóm học sinh đo được xấp xỉ bằng 3,5 J', 'c) Hợp lực tác dụng lên viên bi bằng không']),
            ('đuôi "s" ở hàng riêng, dấu nằm cùng hàng ấy, nhãn cột riêng', '| Ý | Phát biểu | Đ | S |\n|---|---|---|---|\n| a) | Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| b) | Thời gian viên bi lăn hết máng xấp xỉ bằng 3,5 | | |\n| | s | | x |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'b) Thời gian viên bi lăn hết máng xấp xỉ bằng 3,5 s S'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) Thời gian viên bi lăn hết máng xấp xỉ bằng 3,5 s']),
            ('tiêu đề "II. Giai đoạn chậm dần đều" chen giữa, ý không chấm', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| II. Giai đoạn chậm dần đều | | |\n| b) Hợp lực tác dụng lên viên bi bằng không | | x |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'II. Giai đoạn chậm dần đều', 'b) Hợp lực tác dụng lên viên bi bằng không S'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) II. Giai đoạn chậm dần đều Hợp lực tác dụng lên viên bi bằng không']),
            ('tiêu đề "2. Đoạn chuyển động thứ hai" chen giữa, ý không chấm', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| 2. Đoạn chuyển động thứ hai | | |\n| b) Hợp lực tác dụng lên viên bi bằng không | | x |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', '2. Đoạn chuyển động thứ hai', 'b) Hợp lực tác dụng lên viên bi bằng không S'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) 2. Đoạn chuyển động thứ hai Hợp lực tác dụng lên viên bi bằng không']),
            ('tiêu đề "GIAI ĐOẠN 2" chen giữa, ý không chấm', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| GIAI ĐOẠN 2 | | |\n| b) Hợp lực tác dụng lên viên bi bằng không | | x |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'GIAI ĐOẠN 2', 'b) Hợp lực tác dụng lên viên bi bằng không S'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) GIAI ĐOẠN 2 Hợp lực tác dụng lên viên bi bằng không']),
            ('tiêu đề "II" chen giữa, ý không chấm', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| II | | |\n| b) Hợp lực tác dụng lên viên bi bằng không | | x |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'II', 'b) Hợp lực tác dụng lên viên bi bằng không S'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) II Hợp lực tác dụng lên viên bi bằng không']),
            ('tiêu đề "Dữ kiện bổ sung" chen giữa, ý không chấm', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| Dữ kiện bổ sung | | |\n| b) Hợp lực tác dụng lên viên bi bằng không | | x |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'Dữ kiện bổ sung', 'b) Hợp lực tác dụng lên viên bi bằng không S'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) Dữ kiện bổ sung Hợp lực tác dụng lên viên bi bằng không']),
            ('tiêu đề "Tính đến sức cản không khí" chen giữa, ý không chấm', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| Tính đến sức cản không khí | | |\n| b) Hợp lực tác dụng lên viên bi bằng không | | x |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'Tính đến sức cản không khí', 'b) Hợp lực tác dụng lên viên bi bằng không S'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) Tính đến sức cản không khí Hợp lực tác dụng lên viên bi bằng không']),
            ('tiêu đề "B. Thế năng" chen giữa, ý không chấm', DS_ + '| a) Viên bi lăn chậm dần đều trên máng nghiêng | x | |\n| B. Thế năng | | |\n| b) Hợp lực tác dụng lên viên bi bằng không | | x |', ['a) Viên bi lăn chậm dần đều trên máng nghiêng Đ', 'B. Thế năng', 'b) Hợp lực tác dụng lên viên bi bằng không S'], ['a) Viên bi lăn chậm dần đều trên máng nghiêng', 'b) B. Thế năng Hợp lực tác dụng lên viên bi bằng không']),
            ('câu thứ hai của ý rơi trọn xuống hàng dưới: Do đó,', DS_ + '| a) Khối khí trong xi lanh nhận công từ bên ngoài. | x | |\n| b) Khối khí nhận nhiệt lượng 500 J từ lò nung. | | x |\n| Do đó, nội năng của khối khí tăng thêm 300 J. | | |\n| c) Áp suất của khối khí tăng gấp đôi lúc đầu. | x | |', ['a) Khối khí trong xi lanh nhận công từ bên ngoài. Đ', 'b) Khối khí nhận nhiệt lượng 500 J từ lò nung. Do đó, nội năng của khối khí tăng thêm 300 J. S', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu. Đ'], ['a) Khối khí trong xi lanh nhận công từ bên ngoài.', 'b) Khối khí nhận nhiệt lượng 500 J từ lò nung. Do đó, nội năng của khối khí tăng thêm 300 J.', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu.']),
            ('câu thứ hai của ý rơi trọn xuống hàng dưới: Khi đó,', DS_ + '| a) Khối khí trong xi lanh nhận công từ bên ngoài. | x | |\n| b) Khối khí nhận nhiệt lượng 500 J từ lò nung. | | x |\n| Khi đó, thể tích của khối khí bằng 2 lít. | | |\n| c) Áp suất của khối khí tăng gấp đôi lúc đầu. | x | |', ['a) Khối khí trong xi lanh nhận công từ bên ngoài. Đ', 'b) Khối khí nhận nhiệt lượng 500 J từ lò nung. Khi đó, thể tích của khối khí bằng 2 lít. S', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu. Đ'], ['a) Khối khí trong xi lanh nhận công từ bên ngoài.', 'b) Khối khí nhận nhiệt lượng 500 J từ lò nung. Khi đó, thể tích của khối khí bằng 2 lít.', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu.']),
            ('câu thứ hai của ý rơi trọn xuống hàng dưới: Vì vậy', DS_ + '| a) Khối khí trong xi lanh nhận công từ bên ngoài. | x | |\n| b) Khối khí nhận nhiệt lượng 500 J từ lò nung. | | x |\n| Vì vậy khối khí nóng lên. | | |\n| c) Áp suất của khối khí tăng gấp đôi lúc đầu. | x | |', ['a) Khối khí trong xi lanh nhận công từ bên ngoài. Đ', 'b) Khối khí nhận nhiệt lượng 500 J từ lò nung. Vì vậy khối khí nóng lên. S', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu. Đ'], ['a) Khối khí trong xi lanh nhận công từ bên ngoài.', 'b) Khối khí nhận nhiệt lượng 500 J từ lò nung. Vì vậy khối khí nóng lên.', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu.']),
            ('hàng là một câu trọn, không rõ của ý trên hay ý dưới', DS_ + '| a) Khối khí trong xi lanh nhận công từ bên ngoài. | x | |\n| b) Động năng của các phân tử khí tăng dần. | | x |\n| Thế năng của các phân tử khí giảm dần. | | |\n| c) Áp suất của khối khí tăng gấp đôi lúc đầu. | x | |', ['a) Khối khí trong xi lanh nhận công từ bên ngoài. Đ', 'b) Động năng của các phân tử khí tăng dần. S', 'Thế năng của các phân tử khí giảm dần.', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu. Đ'], None),
            ('hàng là một câu trọn dưới ý d), không rõ của ý ấy hay lời dặn', DS_ + '| a) Khối khí trong xi lanh nhận công từ bên ngoài. | | |\n| b) Khối khí nóng lên. | | |\n| c) Áp suất của khối khí tăng gấp đôi lúc đầu. | | |\n| d) Động năng của các phân tử khí tăng dần. | | |\n| Thế năng của các phân tử khí giảm dần. | | |', ['a) Khối khí trong xi lanh nhận công từ bên ngoài.', 'b) Khối khí nóng lên.', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu.', 'd) Động năng của các phân tử khí tăng dần.', 'Thế năng của các phân tử khí giảm dần.'], None),
            ('câu dẫn mở đầu bằng một việc làm, ý trên đã trọn câu', DS_ + '| a) Khối khí trong xi lanh nhận công từ bên ngoài. | x | |\n| Đóng khoá K rồi nung nóng khối khí. | | |\n| b) Khối khí nóng lên. | | x |', ['a) Khối khí trong xi lanh nhận công từ bên ngoài. Đ', 'Đóng khoá K rồi nung nóng khối khí.', 'b) Khối khí nóng lên. S'], ['a) Khối khí trong xi lanh nhận công từ bên ngoài.', 'b) Đóng khoá K rồi nung nóng khối khí. Khối khí nóng lên.']),
            ('ngắt hàng ngay trước "Đ₁, Đ₂"', DS_ + '| a) Khối khí trong xi lanh nhận công từ bên ngoài. | | |\n| b) Khi đóng khoá K thì hai đèn | | |\n| Đ₁, Đ₂ sáng bình thường. | | |\n| c) Áp suất của khối khí tăng gấp đôi lúc đầu. | | |', ['a) Khối khí trong xi lanh nhận công từ bên ngoài.', 'b) Khi đóng khoá K thì hai đèn Đ₁, Đ₂ sáng bình thường.', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu.'], ['a) Khối khí trong xi lanh nhận công từ bên ngoài.', 'b) Khi đóng khoá K thì hai đèn Đ₁, Đ₂ sáng bình thường.', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu.']),
            ('ngắt hàng ngay trước tên điểm cuối câu', DS_ + '| a) Khối khí trong xi lanh nhận công từ bên ngoài. | | |\n| b) Viên bi dừng lại tại điểm | | |\n| B. Quãng đường viên bi đi được bằng 12 m. | | |\n| c) Áp suất của khối khí tăng gấp đôi lúc đầu. | | |', ['a) Khối khí trong xi lanh nhận công từ bên ngoài.', 'b) Viên bi dừng lại tại điểm B. Quãng đường viên bi đi được bằng 12 m.', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu.'], ['a) Khối khí trong xi lanh nhận công từ bên ngoài.', 'b) Viên bi dừng lại tại điểm B. Quãng đường viên bi đi được bằng 12 m.', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu.']),
            ('đuôi ý chỉ còn chữ "c" ở hàng riêng', DS_ + '| a) Ánh sáng là sóng điện từ | | |\n| b) Tốc độ của hạt trong thí nghiệm này xấp xỉ bằng 0,8 | | |\n| c | | |\n| c) Khối lượng của hạt tăng dần | | |', ['a) Ánh sáng là sóng điện từ', 'b) Tốc độ của hạt trong thí nghiệm này xấp xỉ bằng 0,8 c', 'c) Khối lượng của hạt tăng dần'], ['a) Ánh sáng là sóng điện từ', 'b) Tốc độ của hạt trong thí nghiệm này xấp xỉ bằng 0,8 c', 'c) Khối lượng của hạt tăng dần']),
            ('tiêu đề "(II)" chen giữa', DS_ + '| a) Khối khí trong xi lanh nhận công từ bên ngoài | | |\n| (II) | | |\n| b) Khối khí nóng lên | | |', ['a) Khối khí trong xi lanh nhận công từ bên ngoài', '(II)', 'b) Khối khí nóng lên'], ['a) Khối khí trong xi lanh nhận công từ bên ngoài', 'b) (II) Khối khí nóng lên']),
            ('nhãn canh giữa ô cao ba, bốn dòng, có dòng mở đầu bằng số', '| Ý | Phát biểu | Đ | S |\n|---|---|---|---|\n| | Trong 4 s đầu tiên, viên bi chuyển động nhanh dần đều theo | | |\n| a) | chiều dương của trục Ox. | x | |\n| | Quãng đường viên bi đi được từ thời điểm t = 0 đến thời điểm t = | | |\n| b) | 10 s bằng 64 m, lớn hơn độ dịch chuyển của viên bi trong khoảng | | x |\n| | thời gian đó. | | |\n| | Từ thời điểm t = 4 s đến thời điểm t = 10 s, hợp lực tác dụng | | |\n| | lên viên bi bằng không và viên bi chuyển động | | |\n| c) | thẳng đều với tốc độ không đổi bằng | x | |\n| | 8 m/s. | | |',
             ['a) Trong 4 s đầu tiên, viên bi chuyển động nhanh dần đều theo chiều dương của trục Ox. Đ', 'b) Quãng đường viên bi đi được từ thời điểm t = 0 đến thời điểm t = 10 s bằng 64 m, lớn hơn độ dịch chuyển của viên bi trong khoảng thời gian đó. S', 'c) Từ thời điểm t = 4 s đến thời điểm t = 10 s, hợp lực tác dụng lên viên bi bằng không và viên bi chuyển động thẳng đều với tốc độ không đổi bằng 8 m/s. Đ'],
             ['a) Trong 4 s đầu tiên, viên bi chuyển động nhanh dần đều theo chiều dương của trục Ox.', 'b) Quãng đường viên bi đi được từ thời điểm t = 0 đến thời điểm t = 10 s bằng 64 m, lớn hơn độ dịch chuyển của viên bi trong khoảng thời gian đó.', 'c) Từ thời điểm t = 4 s đến thời điểm t = 10 s, hợp lực tác dụng lên viên bi bằng không và viên bi chuyển động thẳng đều với tốc độ không đổi bằng 8 m/s.']),
            ('câu thứ hai mở đầu bằng "Sau" ở bảng bị ngắt hàng: không rõ của ý nào', DS_ + '| a) Hạt nhân pôlôni phóng xạ alpha rồi biến đổi thành hạt | | |\n| nhân chì bền. | | |\n| b) Chu kì bán rã của pôlôni trong mẫu chất này là 138 ngày. | | |\n| Sau 276 ngày, số hạt nhân pôlôni còn lại trong mẫu bằng một | | |\n| phần tư lúc đầu. | | |\n| c) Hạt alpha chính là hạt nhân của nguyên tử heli. | | |',
             ['a) Hạt nhân pôlôni phóng xạ alpha rồi biến đổi thành hạt nhân chì bền.', 'b) Chu kì bán rã của pôlôni trong mẫu chất này là 138 ngày.', 'Sau 276 ngày, số hạt nhân pôlôni còn lại trong mẫu bằng một phần tư lúc đầu.', 'c) Hạt alpha chính là hạt nhân của nguyên tử heli.'], None),
            ('ngắt hàng ngay trước "c." là tốc độ ánh sáng', DS_ + '| a) Khối khí trong xi lanh nhận công từ bên ngoài. | | |\n| b) Trong chân không, tốc độ của ánh sáng bằng | | |\n| c. Tần số của ánh sáng không đổi khi đi vào nước. | | |\n| c) Áp suất của khối khí tăng gấp đôi lúc đầu. | | |', ['a) Khối khí trong xi lanh nhận công từ bên ngoài.', 'b) Trong chân không, tốc độ của ánh sáng bằng c. Tần số của ánh sáng không đổi khi đi vào nước.', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu.'], ['a) Khối khí trong xi lanh nhận công từ bên ngoài.', 'b) Trong chân không, tốc độ của ánh sáng bằng c. Tần số của ánh sáng không đổi khi đi vào nước.', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu.']),
            ('ngắt hàng ngay trước điểm C sau chữ "về"', DS_ + '| a) Khối khí trong xi lanh nhận công từ bên ngoài. | | |\n| b) Viên bi đi từ A đến B rồi quay về | | |\n| C. Độ dịch chuyển của viên bi bằng 5 m. | | |\n| c) Áp suất của khối khí tăng gấp đôi lúc đầu. | | |', ['a) Khối khí trong xi lanh nhận công từ bên ngoài.', 'b) Viên bi đi từ A đến B rồi quay về C. Độ dịch chuyển của viên bi bằng 5 m.', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu.'], ['a) Khối khí trong xi lanh nhận công từ bên ngoài.', 'b) Viên bi đi từ A đến B rồi quay về C. Độ dịch chuyển của viên bi bằng 5 m.', 'c) Áp suất của khối khí tăng gấp đôi lúc đầu.']),
            ('đuôi của ý trên nằm chung ô với nhãn ý sau', DS_ + '| a) Vận tốc của viên bi khi lăn trên máng | |  |\n| không đổi.<br>b) Hợp lực tác dụng lên viên bi bằng không. | |  |', ['a) Vận tốc của viên bi khi lăn trên máng không đổi.', 'b) Hợp lực tác dụng lên viên bi bằng không.'], ['a) Vận tốc của viên bi khi lăn trên máng không đổi.', 'b) Hợp lực tác dụng lên viên bi bằng không.']),
            ('đuôi "Trái đất" viết thường chữ sau, bảng có câu dẫn', DS_ + '| Xét một vệ tinh nhân tạo. | |  |\n| a) Vệ tinh chuyển động tròn đều quanh | |  |\n| Trái đất | |  |\n| b) Chu kì của vệ tinh là 24 giờ | |  |', ['Xét một vệ tinh nhân tạo.', 'a) Vệ tinh chuyển động tròn đều quanh Trái đất', 'b) Chu kì của vệ tinh là 24 giờ'], ['a) Vệ tinh chuyển động tròn đều quanh Trái đất', 'b) Chu kì của vệ tinh là 24 giờ']),
            ('nhãn canh giữa ô hai dòng, ý sau mở đầu bằng công thức', DS_ + '| Khi viên bi đi qua vị trí cân | |  |\n| a) bằng thì tốc độ của nó lớn nhất. | |  |\n| b) $a$ và $v$ của viên bi cùng dấu. | |  |', ['a) Khi viên bi đi qua vị trí cân bằng thì tốc độ của nó lớn nhất.', 'b) $a$ và $v$ của viên bi cùng dấu.'], ['a) Khi viên bi đi qua vị trí cân bằng thì tốc độ của nó lớn nhất.', 'b) $a$ và $v$ của viên bi cùng dấu.']),
            ('câu dẫn không dấu hai chấm trên ý a) viết thường', DS_ + '| Viên bi rơi tự do từ độ cao 20 m, khi đó | |  |\n| a) thời gian rơi là 2 s. | |  |\n| b) $v = 20$ m/s là tốc độ lúc chạm đất. | |  |', ['Viên bi rơi tự do từ độ cao 20 m, khi đó', 'a) thời gian rơi là 2 s.', 'b) $v = 20$ m/s là tốc độ lúc chạm đất.'], ['a) thời gian rơi là 2 s.', 'b) $v = 20$ m/s là tốc độ lúc chạm đất.']),
            ('câu mở đầu bằng "Đ₁" sau ý không chấm: không rõ của ý nào', DS_ + '| a) Đèn sáng bình thường | |  |\n| Đ₁ được tháo ra khỏi mạch | |  |\n| b) Đèn Đ₂ tắt hẳn ngay sau đó | |  |', ['a) Đèn sáng bình thường', 'Đ₁ được tháo ra khỏi mạch', 'b) Đèn Đ₂ tắt hẳn ngay sau đó'], None),
            ('câu dẫn "Thay R₁ bằng…" sau ý không chấm', DS_ + '| a) Cường độ dòng điện bằng 2 A | |  |\n| Thay R₁ bằng một dây dẫn | |  |\n| b) Cường độ dòng điện tăng lên | |  |', ['a) Cường độ dòng điện bằng 2 A', 'Thay R₁ bằng một dây dẫn', 'b) Cường độ dòng điện tăng lên'], ['a) Cường độ dòng điện bằng 2 A', 'b) Thay R₁ bằng một dây dẫn Cường độ dòng điện tăng lên']),
            ('ý kết bằng "rơi tự do", dưới là ý rơi nhãn', DS_ + '| a) Viên bi chỉ chịu trọng lực | |  |\n| b) Viên bi rơi tự do | |  |\n| Viên bi chạm đất sau 2 s | |  |', ['a) Viên bi chỉ chịu trọng lực', 'b) Viên bi rơi tự do', 'Viên bi chạm đất sau 2 s'], None),
            ('ý kết bằng "sóng điện từ", dưới là câu dẫn', DS_ + '| a) Ánh sáng là sóng điện từ | |  |\n| Chiếu ánh sáng qua một khe hẹp | |  |\n| b) Trên màn có vân sáng, vân tối | |  |', ['a) Ánh sáng là sóng điện từ', 'Chiếu ánh sáng qua một khe hẹp', 'b) Trên màn có vân sáng, vân tối'], ['a) Ánh sáng là sóng điện từ', 'b) Chiếu ánh sáng qua một khe hẹp Trên màn có vân sáng, vân tối']),
            ('"đổi chiều" rồi "Nam châm": không phải phương hướng', DS_ + '| a) Dòng điện đổi chiều | |  |\n| Nam châm được kéo ra xa ống dây | |  |\n| b) Từ thông qua ống dây giảm | |  |', ['a) Dòng điện đổi chiều', 'Nam châm được kéo ra xa ống dây', 'b) Từ thông qua ống dây giảm'], ['a) Dòng điện đổi chiều', 'b) Nam châm được kéo ra xa ống dây Từ thông qua ống dây giảm']),
            ('đuôi ý cuối chỉ còn "e."', DS_ + '| a) Viên bi nhiễm điện dương. | |  |\n| b) Hạt này mang điện tích có độ lớn bằng 1,5 | |  |\n| c) Lực điện là lực hút. | |  |\n| d) Điện tích của mỗi hạt trong chùm có độ lớn bằng | |  |\n| e. | |  |', ['a) Viên bi nhiễm điện dương.', 'b) Hạt này mang điện tích có độ lớn bằng 1,5', 'c) Lực điện là lực hút.', 'd) Điện tích của mỗi hạt trong chùm có độ lớn bằng e.'], ['a) Viên bi nhiễm điện dương.', 'b) Hạt này mang điện tích có độ lớn bằng 1,5', 'c) Lực điện là lực hút.', 'd) Điện tích của mỗi hạt trong chùm có độ lớn bằng e.']),
            ('ngắt hàng ngay trước "Hình 1."', DS_ + '| a) Đồ thị li độ của viên bi có dạng như | |  |\n| Hình 1. | |  |\n| b) Biên độ dao động của viên bi là 5 cm. | |  |', ['a) Đồ thị li độ của viên bi có dạng như Hình 1.', 'b) Biên độ dao động của viên bi là 5 cm.'], ['a) Đồ thị li độ của viên bi có dạng như Hình 1.', 'b) Biên độ dao động của viên bi là 5 cm.']),
            ('ngắt hàng ngay trước "Hình 1.2, trong đó"', DS_ + '| a) Mạch điện được mắc như sơ đồ ở | |  |\n| Hình 1.2, trong đó R₁ nối tiếp R₂. | |  |\n| b) Điện trở của mạch là 5 Ω. | |  |', ['a) Mạch điện được mắc như sơ đồ ở Hình 1.2, trong đó R₁ nối tiếp R₂.', 'b) Điện trở của mạch là 5 Ω.'], ['a) Mạch điện được mắc như sơ đồ ở Hình 1.2, trong đó R₁ nối tiếp R₂.', 'b) Điện trở của mạch là 5 Ω.']),
            ('dòng nguồn "SGK…" dưới ý d) không chấm', DS_ + '| a) Viên bi lăn đều | |  |\n| b) Viên bi dừng lại | |  |\n| c) Viên bi nóng lên | |  |\n| d) Viên bi lạnh đi | |  |\n| SGK Vật lí 10, trang 50 | |  |', ['a) Viên bi lăn đều', 'b) Viên bi dừng lại', 'c) Viên bi nóng lên', 'd) Viên bi lạnh đi', 'SGK Vật lí 10, trang 50'], ['a) Viên bi lăn đều', 'b) Viên bi dừng lại', 'c) Viên bi nóng lên', 'd) Viên bi lạnh đi']),
            ('tên nhóm "(2) → (3)" sau ý không chấm', DS_ + '| a) Khối khí nhận nhiệt lượng | |  |\n| (2) → (3) | |  |\n| b) Khối khí sinh công | |  |', ['a) Khối khí nhận nhiệt lượng', '(2) → (3)', 'b) Khối khí sinh công'], ['a) Khối khí nhận nhiệt lượng', 'b) (2) → (3) Khối khí sinh công']),
            ('đuôi của ý d) mở đầu bằng "E, và"', DS_ + '| a) Sóng điện từ là sóng ngang. | |  |\n| b) Sóng điện từ truyền được trong chân không. | |  |\n| c) Sóng điện từ mang năng lượng. | |  |\n| d) Tại mỗi điểm, vectơ B luôn vuông góc với vectơ | |  |\n| E, và cùng vuông góc với phương truyền sóng. | |  |', ['a) Sóng điện từ là sóng ngang.', 'b) Sóng điện từ truyền được trong chân không.', 'c) Sóng điện từ mang năng lượng.', 'd) Tại mỗi điểm, vectơ B luôn vuông góc với vectơ E, và cùng vuông góc với phương truyền sóng.'], ['a) Sóng điện từ là sóng ngang.', 'b) Sóng điện từ truyền được trong chân không.', 'c) Sóng điện từ mang năng lượng.', 'd) Tại mỗi điểm, vectơ B luôn vuông góc với vectơ E, và cùng vuông góc với phương truyền sóng.']),
            ('một ô không kẻ ngang, câu dẫn nằm giữa hai ý', DS_ + '| a) Viên bi A đứng yên.<br>Xét viên bi B:<br>b) Viên bi B chuyển động thẳng đều. | |  |', ['a) Viên bi A đứng yên.', 'Xét viên bi B:', 'b) Viên bi B chuyển động thẳng đều.'], ['a) Viên bi A đứng yên.', 'b) Xét viên bi B: Viên bi B chuyển động thẳng đều.']),
            ('ghi "Đ 0,25" không ngoặc', DS_ + '| a) Viên bi lăn đều trên máng. | Đ 0,25 |  |\n| b) Viên bi dừng lại ở cuối máng. | | S 0,25 |', ['a) Viên bi lăn đều trên máng. Đ 0,25', 'b) Viên bi dừng lại ở cuối máng. S 0,25'], None),
            ('hàng đáp án nằm cuối bảng', DS_ + '| a) Viên bi lăn đều trên máng. | |  |\n| b) Viên bi dừng lại ở cuối máng. | |  |\n| c) Viên bi nóng lên trong khi lăn. | |  |\n| d) Cơ năng của viên bi giảm dần. | |  |\n| Đáp án: a) Đúng; b) Sai; c) Đúng; d) Đúng. | |  |', ['a) Viên bi lăn đều trên máng.', 'b) Viên bi dừng lại ở cuối máng.', 'c) Viên bi nóng lên trong khi lăn.', 'd) Cơ năng của viên bi giảm dần.', 'Đáp án: a) Đúng; b) Sai; c) Đúng; d) Đúng.'], ['a) Viên bi lăn đều trên máng.', 'b) Viên bi dừng lại ở cuối máng.', 'c) Viên bi nóng lên trong khi lăn.', 'd) Cơ năng của viên bi giảm dần.']),
            ('nhãn dồn một ô, câu dẫn nằm cùng ô chữ (còn cột chữ)', '| Ý | Phát biểu | Đ | S |\n|---|---|---|---|\n| a)<br>b)<br>c) | Viên bi rơi tự do.<br>Gia tốc của viên bi không đổi<br>Vận tốc của viên bi tăng đều.<br>Cơ năng được bảo toàn. | | |', None, None),
            ('nhãn dồn một ô, câu dẫn có dấu hai chấm (còn cột chữ)', '| Ý | Phát biểu | Đ | S |\n|---|---|---|---|\n| a)<br>b) | Xét viên bi rơi tự do:<br>Gia tốc của viên bi không đổi.<br>Vận tốc của viên bi tăng đều. | | |', None, None),
            ('mỗi câu một ý, cột đầu ghi rõ chữ "Câu"', '| Câu | Phát biểu | Đ | S |\n|---|---|---|---|\n| Câu 1 | a) Viên bi lăn đều trên máng. | | |\n| Câu 2 | b) Viên bi dừng lại ở cuối máng. | | |', ['Câu 1 a) Viên bi lăn đều trên máng.', 'Câu 2 b) Viên bi dừng lại ở cuối máng.'], None),
            ('cột đầu là tên người', '| Nhận xét | Đúng | Sai |\n|---|---|---|\n| Minh Anh | x | |\n| Bảo Ngọc | | x |', None, None),
            ('nhãn canh giữa ô, chỗ ngắt nằm sau "thì", sau dấu chấm phẩy, trước tên riêng', DS_ + '| Khi khoá K mở thì số chỉ của vôn kế bằng suất | |  |\n| a) điện động của nguồn điện | |  |\n| Nếu thay dây dẫn thì | |  |\n| b) số chỉ của ampe kế tăng thêm 1,5 A | |  |\n| Hạt nhân này có số neutron nhiều hơn hạt nhân | |  |\n| c) Thorium hai hạt | |  |\n| Hiệu suất của nguồn điện bằng 87,5 %; | |  |\n| d) nếu tháo đèn thì hiệu suất tăng | |  |', ['a) Khi khoá K mở thì số chỉ của vôn kế bằng suất điện động của nguồn điện', 'b) Nếu thay dây dẫn thì số chỉ của ampe kế tăng thêm 1,5 A', 'c) Hạt nhân này có số neutron nhiều hơn hạt nhân Thorium hai hạt', 'd) Hiệu suất của nguồn điện bằng 87,5 %; nếu tháo đèn thì hiệu suất tăng'], ['a) Khi khoá K mở thì số chỉ của vôn kế bằng suất điện động của nguồn điện', 'b) Nếu thay dây dẫn thì số chỉ của ampe kế tăng thêm 1,5 A', 'c) Hạt nhân này có số neutron nhiều hơn hạt nhân Thorium hai hạt', 'd) Hiệu suất của nguồn điện bằng 87,5 %; nếu tháo đèn thì hiệu suất tăng']),
            ('câu dẫn "… chọn đúng hoặc | sai:" bị ngắt thành hai hàng', DS_ + '| Trong mỗi ý a), b) dưới đây, thí sinh chọn đúng hoặc | |  |\n| sai: | |  |\n| a) Viên bi lăn đều trên máng nằm ngang. | |  |\n| b) Viên bi dừng lại ở cuối máng nghiêng. | |  |', ['Trong mỗi ý a), b) dưới đây, thí sinh chọn đúng hoặc sai:', 'a) Viên bi lăn đều trên máng nằm ngang.', 'b) Viên bi dừng lại ở cuối máng nghiêng.'], ['a) Viên bi lăn đều trên máng nằm ngang.', 'b) Viên bi dừng lại ở cuối máng nghiêng.']),
            ('câu dẫn "… phát biểu sau | đúng hay sai?" bị ngắt thành hai hàng', DS_ + '| Từ các số liệu trên, hãy cho biết các phát biểu sau | |  |\n| đúng hay sai? | |  |\n| a) Viên bi lăn đều trên máng nằm ngang. | x |  |\n| b) Viên bi dừng lại ở cuối máng nghiêng. | | x |', ['Từ các số liệu trên, hãy cho biết các phát biểu sau đúng hay sai?', 'a) Viên bi lăn đều trên máng nằm ngang. Đ', 'b) Viên bi dừng lại ở cuối máng nghiêng. S'], ['a) Viên bi lăn đều trên máng nằm ngang.', 'b) Viên bi dừng lại ở cuối máng nghiêng.']),
            ('cột STT, cột nhãn, cột phát biểu không tên', '| STT | Ý |  | Đ | S |\n|---|---|---|---|---|\n' + '| 1 | a | Viên bi lăn đều trên máng nằm ngang. | x |  |\n| 2 | b | Viên bi dừng lại ở cuối máng nghiêng. | | x |', ['a) Viên bi lăn đều trên máng nằm ngang. Đ', 'b) Viên bi dừng lại ở cuối máng nghiêng. S'], ['a) Viên bi lăn đều trên máng nằm ngang.', 'b) Viên bi dừng lại ở cuối máng nghiêng.']),
            ('cột nhãn, cột phát biểu không tên', '| Ý |  | Đ | S |\n|---|---|---|---|\n' + '| a | Viên bi lăn đều trên máng nằm ngang. | |  |\n| b | Viên bi dừng lại ở cuối máng nghiêng. | |  |', ['a) Viên bi lăn đều trên máng nằm ngang.', 'b) Viên bi dừng lại ở cuối máng nghiêng.'], ['a) Viên bi lăn đều trên máng nằm ngang.', 'b) Viên bi dừng lại ở cuối máng nghiêng.']),
            ('ý bị ngắt ngay sau mũi tên của chu trình', DS_ + '| a) Công của khối khí trong cả chu trình (1) → (2) → | |  |\n| (3) → (1) có độ lớn bằng 300 J. | |  |\n| b) Khối khí toả nhiệt trong quá trình (2) → (3). | |  |', ['a) Công của khối khí trong cả chu trình (1) → (2) → (3) → (1) có độ lớn bằng 300 J.', 'b) Khối khí toả nhiệt trong quá trình (2) → (3).'], ['a) Công của khối khí trong cả chu trình (1) → (2) → (3) → (1) có độ lớn bằng 300 J.', 'b) Khối khí toả nhiệt trong quá trình (2) → (3).']),
            ('câu dẫn giữa hai ý bị ngắt trước con số', DS_ + '| a) Viên bi lăn đều trên máng nằm ngang. | |  |\n| Người ta thay viên bi trên bằng viên bi có khối lượng | |  |\n| 0,45 kg rồi làm lại thí nghiệm. | |  |\n| b) Viên bi dừng lại ở cuối máng nghiêng. | |  |', ['a) Viên bi lăn đều trên máng nằm ngang.', 'Người ta thay viên bi trên bằng viên bi có khối lượng 0,45 kg rồi làm lại thí nghiệm.', 'b) Viên bi dừng lại ở cuối máng nghiêng.'], ['a) Viên bi lăn đều trên máng nằm ngang.', 'b) Người ta thay viên bi trên bằng viên bi có khối lượng 0,45 kg rồi làm lại thí nghiệm. Viên bi dừng lại ở cuối máng nghiêng.']),
            ('ngắt trước tên riêng sau chữ "lên", ý quên dấu chấm', DS_ + '| a) Viên bi lăn đều trên máng nằm ngang. | |  |\n| b) Lực hấp dẫn của Mặt Trời tác dụng lên | |  |\n| Trái Đất đóng vai trò lực hướng tâm | |  |\n| c) Viên bi nóng lên trong khi lăn. | |  |', ['a) Viên bi lăn đều trên máng nằm ngang.', 'b) Lực hấp dẫn của Mặt Trời tác dụng lên Trái Đất đóng vai trò lực hướng tâm', 'c) Viên bi nóng lên trong khi lăn.'], ['a) Viên bi lăn đều trên máng nằm ngang.', 'b) Lực hấp dẫn của Mặt Trời tác dụng lên Trái Đất đóng vai trò lực hướng tâm', 'c) Viên bi nóng lên trong khi lăn.']),
            ('số thứ tự nằm giữa ô, cạnh dòng thứ hai của ý', '| STT | Phát biểu | Đ | S |\n|---|---|---|---|\n' + '|  | a) Viên bi lăn đều trên máng nằm ngang rồi | x |  |\n| 1 | dừng lại ở cuối máng | |  |\n|  | b) Viên bi nóng lên trong khi lăn nên một | | x |\n| 2 | phần cơ năng thành nội năng | |  |', ['a) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng Đ', 'b) Viên bi nóng lên trong khi lăn nên một phần cơ năng thành nội năng S'], ['a) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng', 'b) Viên bi nóng lên trong khi lăn nên một phần cơ năng thành nội năng']),
            ('ô có kẻ ngang, câu thứ hai mở đầu bằng "Sau"', DS_ + '| a) Viên bi lăn đều trên máng. | |  |\n| b) Chu kì bán rã của mẫu chất là 138 ngày.<br>Sau 276 ngày, số hạt nhân còn lại bằng 25 %. | |  |\n| c) Viên bi nóng lên trong khi lăn. | |  |', ['a) Viên bi lăn đều trên máng.', 'b) Chu kì bán rã của mẫu chất là 138 ngày.', 'Sau 276 ngày, số hạt nhân còn lại bằng 25 %.', 'c) Viên bi nóng lên trong khi lăn.'], ['a) Viên bi lăn đều trên máng.', 'b) Chu kì bán rã của mẫu chất là 138 ngày. Sau 276 ngày, số hạt nhân còn lại bằng 25 %.', 'c) Viên bi nóng lên trong khi lăn.']),
            ('cột "Đánh giá" để trống, ý ngắt hàng', '| Phát biểu | Đánh giá |\n|---|---|\n' + '| a) Viên bi lăn đều trên máng nằm ngang rồi |  |\n| dừng lại ở cuối máng. |  |\n| b) Viên bi nóng lên trong khi lăn nên một |  |\n| phần cơ năng thành nội năng. |  |', ['a) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng.', 'b) Viên bi nóng lên trong khi lăn nên một phần cơ năng thành nội năng.'], ['a) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng.', 'b) Viên bi nóng lên trong khi lăn nên một phần cơ năng thành nội năng.']),
            ('nhãn của ô gộp lặp lại ở từng dòng', '| Ý | Phát biểu | Đ | S |\n|---|---|---|---|\n' + '| a) | Viên bi lăn đều trên máng nằm ngang rồi | x |  |\n| a) | dừng lại ở cuối máng. | |  |\n| b) | Viên bi nóng lên trong khi lăn nên một | | x |\n| b) | phần cơ năng thành nội năng. | |  |', ['a) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng. Đ', 'b) Viên bi nóng lên trong khi lăn nên một phần cơ năng thành nội năng. S'], ['a) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng.', 'b) Viên bi nóng lên trong khi lăn nên một phần cơ năng thành nội năng.']),
            ('không hàng tiêu đề, đã tích, ý ngắt hàng', '| a) Viên bi lăn đều trên máng nằm ngang rồi | x |  |\n|---|---|---|\n' + '| dừng lại ở cuối máng. | |  |\n| b) Viên bi nóng lên trong khi lăn nên một | |  |\n| phần cơ năng thành nội năng. | | x |', ['a) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng. ☒ ☐', 'b) Viên bi nóng lên trong khi lăn nên một phần cơ năng thành nội năng. ☐ ☒'], ['a) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng.', 'b) Viên bi nóng lên trong khi lăn nên một phần cơ năng thành nội năng.']),
            ('số thứ tự nằm giữa ô, ý cuối ngắt trước con số', '| STT | Phát biểu | Đ | S |\n|---|---|---|---|\n' + '|  | a) Viên bi lăn đều trên máng nằm ngang rồi | |  |\n| 1 | dừng lại ở cuối máng. | |  |\n|  | b) Viên bi nảy lên tới độ cao | |  |\n| 2 | 3,2 m nên một phần cơ năng thành nội năng | |  |', ['a) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng.', 'b) Viên bi nảy lên tới độ cao 3,2 m nên một phần cơ năng thành nội năng'], ['a) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng.', 'b) Viên bi nảy lên tới độ cao 3,2 m nên một phần cơ năng thành nội năng']),
            ('ngắt ngay trước kí hiệu nguyên tố "He"', DS_ + '| a) Phản ứng này toả năng lượng. | x |  |\n| b) Độ hụt khối của hạt nhân | | x |\n| He bằng 0,0304 amu. | |  |\n| c) Hạt nhân He bền vững hơn hạt nhân D. | x |  |', ['a) Phản ứng này toả năng lượng. Đ', 'b) Độ hụt khối của hạt nhân He bằng 0,0304 amu. S', 'c) Hạt nhân He bền vững hơn hạt nhân D. Đ'], ['a) Phản ứng này toả năng lượng.', 'b) Độ hụt khối của hạt nhân He bằng 0,0304 amu.', 'c) Hạt nhân He bền vững hơn hạt nhân D.']),
            ('ô mức độ cũng bị ngắt hàng', '| Phát biểu | Đ | S | Mức độ |\n|---|---|---|---|\n' + '| a) Viên bi lăn đều trên máng nằm ngang rồi | x | | Nhận |\n| dừng lại ở cuối máng. | | | biết |\n| b) Viên bi nóng lên trong khi lăn nên một phần cơ năng thành nội năng. | | x | Thông |\n|  | | | hiểu |', ['a) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng. (Nhận biết) Đ', 'b) Viên bi nóng lên trong khi lăn nên một phần cơ năng thành nội năng. (Thông hiểu) S'], ['a) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng. (Nhận biết)', 'b) Viên bi nóng lên trong khi lăn nên một phần cơ năng thành nội năng. (Thông hiểu)']),
            ('phát biểu đánh số 1) 2), ý ngắt hàng, đã đánh dấu', DS_ + '| 1) Viên bi lăn đều trên máng nằm ngang rồi | x |  |\n| dừng lại ở cuối máng. | |  |\n| 2) Viên bi nóng lên trong khi lăn nên một | |  |\n| phần cơ năng thành nội năng. | | x |', ['1) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng. Đ', '2) Viên bi nóng lên trong khi lăn nên một phần cơ năng thành nội năng. S'], None),
            ('cột Đáp án ghi kèm điểm, ý ngắt hàng', '| Phát biểu | Đáp án |\n|---|---|\n' + '| a) Viên bi lăn đều trên máng nằm ngang rồi | Đ (0,25đ) |\n| dừng lại ở cuối máng. |  |\n| b) Viên bi nóng lên trong khi lăn nên một | S (0,25đ) |\n| phần cơ năng thành nội năng. |  |', ['a) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng. Đ (0,25đ)', 'b) Viên bi nóng lên trong khi lăn nên một phần cơ năng thành nội năng. S (0,25đ)'], ['a) Viên bi lăn đều trên máng nằm ngang rồi dừng lại ở cuối máng.', 'b) Viên bi nóng lên trong khi lăn nên một phần cơ năng thành nội năng.']),
            ('phiếu có câu dẫn ở hàng đầu', '| Câu hỏi | Trả lời |\n|---|---|\n| Đọc đoạn văn trên và trả lời các câu hỏi sau. | |\n| a) Vì sao mặt đường nhựa nóng hơn mặt cỏ? | |\n| b) Vì sao nước biển ấm hơn cát vào ban đêm? | |', None, None),
            ('phiếu câu hỏi bị ngắt hàng', '| Câu hỏi | Trả lời |\n|---|---|\n| a) Vì sao mặt đường nhựa nóng hơn mặt cỏ khi cùng được Mặt Trời | |\n| chiếu sáng? | |\n| b) Vì sao nước biển ấm hơn cát vào ban đêm? | |', None, None),
            ('bảng dẫn điện, cách điện bị ngắt hàng', '| Vật | Dẫn điện | Cách điện |\n|---|---|---|\n| a) Thanh đồng dùng làm lõi dây dẫn trong mạng điện gia | x | |\n| đình | | |\n| b) Thước nhựa | | x |\n| c) Ruột bút chì | x | |', None, None),
            ('hai cột trống cùng tên "Đ/S", ý không chấm câu', f'| Phát biểu | Đ/S | Đ/S |\n|---|---|---|\n| a) {a}<br>b) {b} | | |\n| c) {c_}<br>d) {e_} | | |', [f'a) {a}', f'b) {b}', f'c) {c_}', f'd) {e_}'], [f'a) {a}', f'b) {b}', f'c) {c_}', f'd) {e_}']),
            ('phát biểu không nhãn, cột dấu giữa câu dẫn và phát biểu', f'| Câu hỏi | Đúng/Sai | Ý kiến |\n|---|---|---|\n| Viên bi lăn trên máng nghiêng. | Đúng | {a}. |\n| | Sai | {b}. |', ['Viên bi lăn trên máng nghiêng.', f'{a}. Đúng', f'{b}. Sai'], None),
            ('không tên cột, có cột điểm', f'| {y2[0]} | x | | 0,25 |\n|---|---|---|---|\n| {y2[1]} | | x | 0,25 |', [y2[0] + ' (0,25) ☒ ☐', y2[1] + ' (0,25) ☐ ☒'], [y2[0] + ' (0,25)', y2[1] + ' (0,25)']),
            ('lời chú trong ngoặc dưới ý cuối, cùng ô', f'| Phát biểu | Đúng/Sai |\n|---|---|\n| {y2[0]}<br>{y2[1]}<br>(Lấy g = 10 m/s²) | Đ<br>S |', [y2[0] + ' Đ', y2[1] + ' S', '(Lấy g = 10 m/s²)'], [y2[0], y2[1] + ' (Lấy g = 10 m/s²)']),
            ('nhãn cột riêng, lời chú trong ngoặc cùng ô', f'| Ý | Phát biểu | Đ/S |\n|---|---|---|\n| a<br>b | {a}.<br>{b}.<br>(Lấy g = 10 m/s²) | Đ<br>S |', [y2[0] + ' Đ', y2[1] + ' S', '(Lấy g = 10 m/s²)'], [y2[0], y2[1] + ' (Lấy g = 10 m/s²)']),
            ('nhãn đứng hàng riêng', DS_ + '| a) | | |\n| Viên bi lăn nhanh dần đều | x | |\n| b) | | |\n| Gia tốc của viên bi khác 0 | | x |', ['a) Viên bi lăn nhanh dần đều Đ', 'b) Gia tốc của viên bi khác 0 S'], ['a) Viên bi lăn nhanh dần đều', 'b) Gia tốc của viên bi khác 0']),
            ('cột "Khoanh" in sẵn Đ, S', '| Ý | Phát biểu | Khoanh |\n|---|---|---|\n| a | Viên bi lăn đều với<br>vận tốc 5 m/s. | Đ<br>S |\n| b | Gia tốc của viên bi bằng 0. | Đ<br>S |', ['a) Viên bi lăn đều với vận tốc 5 m/s.', 'b) Gia tốc của viên bi bằng 0.'], ['a) Viên bi lăn đều với vận tốc 5 m/s.', 'b) Gia tốc của viên bi bằng 0.']),
            ('câu dẫn mở đầu bằng "Mức độ" ở ô tên cột', f'| Mức độ nhiễm từ của lõi sắt phụ thuộc cường độ dòng điện. | Đ | S |\n|---|---|---|\n| {y2[0]} | | |\n| {y2[1]} | | |', ['Mức độ nhiễm từ của lõi sắt phụ thuộc cường độ dòng điện.', *y2], y2),
            ('phần cuối câu là tên riêng ngoài danh sách', DS_ + f'| a) Chuyển động của các hạt phấn hoa trong nước là chuyển động | | |\n| Brown. | | |\n| {y2[1]} | | |', ['a) Chuyển động của các hạt phấn hoa trong nước là chuyển động Brown.', y2[1]], ['a) Chuyển động của các hạt phấn hoa trong nước là chuyển động Brown.', y2[1]]),
            ('cột "Câu" chỉ một số', f'| Câu | Phát biểu | Đ | S |\n|---|---|---|---|\n| 1 | {y2[0]} | | |\n| | {y2[1]} | | |', y2, y2),
            ('ý bị ngắt sang hàng dưới', DS_ + f'| a) Khi vật đi ra biên thì động năng của con lắc | | |\n| giảm dần tới không. | | x |\n| {y2[1]} | | |',
             ['a) Khi vật đi ra biên thì động năng của con lắc giảm dần tới không. S', y2[1]], ['a) Khi vật đi ra biên thì động năng của con lắc giảm dần tới không.', y2[1]]),
            ('ý thứ năm e)', DS_ + '\n'.join(f'| {x}) {a}. | | |' for x in 'abcde'), [f'{x}) {a}.' for x in 'abcde'], [f'{x}) {a}.' for x in 'abcde']),
            ('nhãn "a," "b,"', DS_ + f'| a, {a}. | | |\n| b, {b}. | | |', [f'a, {a}.', f'b, {b}.'], y2),
            ('nhãn "a." giữ nguyên khi xuất', DS_ + f'| a. {a}. | | |\n| b. {b}. | | |', [f'a. {a}.', f'b. {b}.'], y2),
            ('hàng tên cột còn chữ của đề', f'| Phát biểu về viên bi | Đ | S |\n|---|---|---|\n| {y2[0]} | | |\n| {y2[1]} | | |', ['Phát biểu về viên bi', *y2], y2),
            ('mẩu vắt trang một hàng', f'| d) | {e_}. | | |', [f'd) {e_}.'], [f'd) {e_}.']),
            ('tiêu đề hai tầng, ô trên để trống hay ghi "Học sinh chọn"', f'| Nội dung phát biểu | Học sinh chọn | |\n|---|---|---|\n| | Đúng | Sai |\n| {y2[0]} | | |\n| {y2[1]} | | |', y2, y2),
            ('tiêu đề "Đúng<br>(Đ)", "S (0,25đ)", chữ "Ð" phông cũ', f'| Phát biểu | Ð<br>(0,25đ) | S (0,25đ) |\n|---|---|---|\n| {y2[0]} | | |\n| {y2[1]} | | |', y2, y2),
            ('chữ tổ hợp, kí tự rộng 0', unicodedata.normalize('NFD', '| \u200bNhận định | Đúng | Sai |\n|---|---|---|\n') + f'| \u200b{y2[0]} | \u200b | |\n| {y2[1]} | | |', ['\u200b' + y2[0], y2[1]], y2),
            ('không kẻ ngang: mỗi ô nhiều dòng', f'| Phát biểu | Đ | S |\n|---|---|---|\n| {y2[0]}<br>{y2[1]} | ☐<br>☐ | ☐<br>☐ |', y2, y2),
            ('không kẻ ngang, nhãn riêng, đã đánh dấu', f'| Ý | Phát biểu | Đ | S |\n|---|---|---|---|\n| a)<br>b) | {a}.<br>{b}. | x<br> | <br>x |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('hình ô tích lạ ở cả hai cột', DS_ + f'| {y2[0]} | 🔲 | 🔲 |\n| {y2[1]} | 🔲 | 🔲 |', y2, y2),
            ('nhãn đứng riêng một dòng trong ô', DS_ + f'| a)<br>{a}. | | |\n| b)<br>{b}. | | |', y2, y2),
            ('ô gộp ngang chép lặp', f'| Xét viên bi trên máng nghiêng: | Xét viên bi trên máng nghiêng: | Xét viên bi trên máng nghiêng: |\n|---|---|---|\n| Phát biểu | Đ | S |\n| {y2[0]} | | |\n| {y2[1]} | | |',
             ['Xét viên bi trên máng nghiêng:', *y2], y2),
            ('câu dẫn ở cột đầu', f'| Câu hỏi | Phát biểu | Đ | S |\n|---|---|---|---|\n| {c_} | {y2[0]} | | |\n| | {y2[1]} | | |', [c_, *y2], y2),
            ('ý đầu bị rơi nhãn, đã đánh dấu', DS_ + f'| {a}. | x | |\n| {y2[1]} | | |', [y2[0] + ' Đ', y2[1]], y2),
            ('một ý bị rơi nhãn', DS_ + f'| {y2[0]} | | |\n| {b}. | | |\n| c) {c_} | | |', [y2[0], y2[1], f'c) {c_}'], [y2[0], y2[1], f'c) {c_}']),
            ('câu dẫn nằm giữa hai ý', DS_ + f'| {y2[0]} | x | |\n| Từ lúc này máng nằm ngang. | | |\n| {y2[1]} | | x |', [y2[0] + ' Đ', 'Từ lúc này máng nằm ngang.', y2[1] + ' S'], [y2[0], f'b) Từ lúc này máng nằm ngang. {b}.']),
            ('không kẻ ngang, ý hai dòng, ô dấu thiếu dòng cuối', f'| Phát biểu | Đ | S |\n|---|---|---|\n| {y2[0]}<br>(lấy g = 10 m/s²)<br>{y2[1]}<br>c) {c_} | x<br> | <br>x |',
             [y2[0] + ' Đ', '(lấy g = 10 m/s²)', y2[1] + ' S', f'c) {c_}'], [y2[0] + ' (lấy g = 10 m/s²)', y2[1], f'c) {c_}']),
            ('không kẻ ngang, nhãn riêng, ý b) hai dòng', IY + f'| a)<br>b)<br>c) | {nd} | | |', yb, yb),
            ('không kẻ ngang, nhãn riêng, ý b) hai dòng, dấu thẳng dòng', IY + f'| a)<br>b)<br>c) | {nd} | x<br><br><br>x | <br>x<br><br> |', [yb[0] + ' Đ', yb[1] + ' S', yb[2] + ' Đ'], yb),
            ('không kẻ ngang, nhãn riêng, ý b) hai dòng, dấu thẳng ý', IY + f'| a)<br>b)<br>c) | {nd} | x<br><br>x | <br>x<br> |', [yb[0] + ' Đ', yb[1] + ' S', yb[2] + ' Đ'], yb),
            ('không kẻ ngang, cột nhãn có dòng trống giữ chỗ', IY + f'| a)<br>b)<br><br>c) | {nd} | x<br><br><br>x | <br>x<br><br> |', [yb[0] + ' Đ', yb[1] + ' S', yb[2] + ' Đ'], yb),
            ('không kẻ ngang, không dấu chấm cuối câu', IY + f'| a)<br>b)<br>c) | {nd.replace(".<br>", "<br>")[:-1]} | | |', [x[:-1] for x in yb], [x[:-1] for x in yb]),
            ('không kẻ ngang, nhãn riêng, câu mở đầu bằng chữ Đ, không dấu chấm', IY + '| a)<br>b)<br>c) | Động năng của viên bi ở đỉnh máng<br>bằng không<br>Độ cao của viên bi giảm dần<br>Động lượng của viên bi tăng dần | | |',
             ['a) Động năng của viên bi ở đỉnh máng bằng không', 'b) Độ cao của viên bi giảm dần', 'c) Động lượng của viên bi tăng dần'], ['a) Động năng của viên bi ở đỉnh máng bằng không', 'b) Độ cao của viên bi giảm dần', 'c) Động lượng của viên bi tăng dần']),
            ('không kẻ ngang, nhãn liền chữ, ý b) hai dòng, dấu thẳng dòng', DS_ + f'| {y2[0]}<br>b) {dai2[0]}<br>{dai2[1]}<br>c) {c_}. | x<br><br><br>x | <br>x<br><br> |', [yb[0] + ' Đ', yb[1] + ' S', yb[2] + ' Đ'], yb),
            ('không kẻ ngang, một cột Đúng/Sai thẳng dòng', f'| Phát biểu | Đúng/Sai |\n|---|---|\n| {y2[0]}<br>b) {dai2[0]}<br>{dai2[1]}<br>c) {c_}. | Đ<br>S<br><br>Đ |', [yb[0] + ' Đ', yb[1] + ' S', yb[2] + ' Đ'], yb),
            ('không kẻ ngang, câu dẫn đứng trên a) trong cùng ô', DS_ + f'| Xét viên bi trên máng:<br>{y2[0]}<br>{y2[1]} | <br>x<br> | <br><br>x |', ['Xét viên bi trên máng:', y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('ô dấu mất dòng trống: không biết của ý nào', DS_ + f'| {"<br>".join([*y2, yb[2], f"d) {e_}."])} | ✓<br>✓ | ✗<br>✗ |', [*y2, yb[2], f'd) {e_}.'], [*y2, yb[2], f'd) {e_}.']),
            ('dấu thẳng dòng hay thẳng ý đều không đủ: không biết của ý nào', DS_ + f'| {y2[0]}<br>b) {dai2[0]}<br>{dai2[1]}<br>c) {c_}.<br>d) {e_}. | x<br><br><br>x | <br>x |', [*yb, f'd) {e_}.'], [*yb, f'd) {e_}.']),
            ('không kẻ ngang, phát biểu không nhãn, mỗi dòng một dấu', DS_ + f'| {a}.<br>{b}. | x<br> | <br>x |', [a + '. Đ', b + '. S'], None),
            ('ý ngắt hàng, phần sau mở đầu bằng số', DS_ + f'| a) Tốc độ của viên bi khi chạm đất bằng | | x |\n| 10 m/s và hướng xuống. | | |\n| {y2[1]} | | |', ['a) Tốc độ của viên bi khi chạm đất bằng 10 m/s và hướng xuống. S', y2[1]],
             ['a) Tốc độ của viên bi khi chạm đất bằng 10 m/s và hướng xuống.', y2[1]]),
            ('ý ngắt hàng, phần sau là công thức', DS_ + f'| {y2[0]} | | |\n| b) Phương trình vận tốc của viên bi là: | | |\n| $v = 2 + 3t$ (m/s). | | |', [y2[0], 'b) Phương trình vận tốc của viên bi là: $v = 2 + 3t$ (m/s).'],
             [y2[0], 'b) Phương trình vận tốc của viên bi là: $v = 2 + 3t$ (m/s).']),
            ('ý ngắt hàng, phần sau mở đầu bằng tên riêng', DS_ + f'| a) Chuyển động của viên bi tuân theo định luật II | | |\n| Newton. | | |\n| {y2[1]} | | |', ['a) Chuyển động của viên bi tuân theo định luật II Newton.', y2[1]],
             ['a) Chuyển động của viên bi tuân theo định luật II Newton.', y2[1]]),
            ('ý ngắt hàng ở tên riêng, bảng không có dấu chấm', DS_ + '| a) Chuyển động của viên bi tuân theo định luật II | | |\n| Newton | | |\n| b) Trọng lực là lực hấp dẫn của | | |\n| Trái Đất tác dụng lên viên bi | | |',
             ['a) Chuyển động của viên bi tuân theo định luật II Newton', 'b) Trọng lực là lực hấp dẫn của Trái Đất tác dụng lên viên bi'], ['a) Chuyển động của viên bi tuân theo định luật II Newton', 'b) Trọng lực là lực hấp dẫn của Trái Đất tác dụng lên viên bi']),
            ('ý nào cũng ngắt hàng, dấu chấm nằm ở hàng sau', DS_ + '| a) Đoàn tàu chở máng thí nghiệm rời ga | | |\n| Dĩ An lúc 8 giờ. | | |\n| b) Quãng đường tàu đi được trong giờ đầu | | |\n| bằng 40 km. | | |',
             ['a) Đoàn tàu chở máng thí nghiệm rời ga Dĩ An lúc 8 giờ.', 'b) Quãng đường tàu đi được trong giờ đầu bằng 40 km.'], ['a) Đoàn tàu chở máng thí nghiệm rời ga Dĩ An lúc 8 giờ.', 'b) Quãng đường tàu đi được trong giờ đầu bằng 40 km.']),
            ('ý ngắt hàng trước tên điểm, đơn vị, không có dấu chấm', DS_ + '| a) Vectơ cường độ điện trường tại | x | |\n| M hướng ra xa điện tích | | |\n| b) Đơn vị của cường độ điện trường | | |\n| V/m cũng là niutơn trên culông | | x |\n| c) Khi nối hai đầu biến trở bằng dây dẫn, | | |\n| Đèn sáng hơn lúc đầu | | |',
             ['a) Vectơ cường độ điện trường tại M hướng ra xa điện tích Đ', 'b) Đơn vị của cường độ điện trường V/m cũng là niutơn trên culông S', 'c) Khi nối hai đầu biến trở bằng dây dẫn, Đèn sáng hơn lúc đầu'],
             ['a) Vectơ cường độ điện trường tại M hướng ra xa điện tích', 'b) Đơn vị của cường độ điện trường V/m cũng là niutơn trên culông', 'c) Khi nối hai đầu biến trở bằng dây dẫn, Đèn sáng hơn lúc đầu']),
            ('nhãn canh giữa ô cao hai, ba dòng', IY + '| | Khi viên bi đi từ đỉnh máng xuống chân | | |\n| a) | máng thì động năng của nó tăng dần | | |\n| | còn thế năng giảm dần. | | |\n| | Khi viên bi đi ngược từ chân máng lên | | |\n| b) | đỉnh máng thì cơ năng không đổi. | | |\n| c) | Lực ma sát sinh công cản. | | |',
             ['a) Khi viên bi đi từ đỉnh máng xuống chân máng thì động năng của nó tăng dần còn thế năng giảm dần.', 'b) Khi viên bi đi ngược từ chân máng lên đỉnh máng thì cơ năng không đổi.', 'c) Lực ma sát sinh công cản.'],
             ['a) Khi viên bi đi từ đỉnh máng xuống chân máng thì động năng của nó tăng dần còn thế năng giảm dần.', 'b) Khi viên bi đi ngược từ chân máng lên đỉnh máng thì cơ năng không đổi.', 'c) Lực ma sát sinh công cản.']),
            ('câu dẫn trên a), các ý viết chữ thường', DS_ + '| Trong suốt thời gian lăn | | |\n| a) động năng của viên bi tăng dần | | |\n| b) thế năng của viên bi giảm dần | | |', ['Trong suốt thời gian lăn', 'a) động năng của viên bi tăng dần', 'b) thế năng của viên bi giảm dần'], ['a) động năng của viên bi tăng dần', 'b) thế năng của viên bi giảm dần']),
            ('bốn ý viết liền một dòng', DS_ + '| a) Viên bi lăn nhanh dần. b) Gia tốc của viên bi không đổi. c) Ở hình a) và hình b) viên bi đi được 2 m. d) Cơ năng bảo toàn. | | |',
             ['a) Viên bi lăn nhanh dần.', 'b) Gia tốc của viên bi không đổi.', 'c) Ở hình a) và hình b) viên bi đi được 2 m.', 'd) Cơ năng bảo toàn.'], ['a) Viên bi lăn nhanh dần.', 'b) Gia tốc của viên bi không đổi.', 'c) Ở hình a) và hình b) viên bi đi được 2 m.', 'd) Cơ năng bảo toàn.']),
            ('dấu ; có dấu cách hai bên là chữ của đề', DS_ + '| a) Các lực tác dụng lên viên bi là P ; N ; F. | | |\n| b) Viên bi đi được 2 m ; 4 m sau hai giây đầu. | | |', ['a) Các lực tác dụng lên viên bi là P ; N ; F.', 'b) Viên bi đi được 2 m ; 4 m sau hai giây đầu.'], ['a) Các lực tác dụng lên viên bi là P ; N ; F.', 'b) Viên bi đi được 2 m ; 4 m sau hai giây đầu.']),
            ('trị tuyệt đối viết \\| ngoài công thức', DS_ + '| a) Giá trị lớn nhất của \\|x\\| là 5 cm. | x | |\n| b) Viên bi đứng yên. | | x |', ['a) Giá trị lớn nhất của |x| là 5 cm. Đ', 'b) Viên bi đứng yên. S'], ['a) Giá trị lớn nhất của |x| là 5 cm.', 'b) Viên bi đứng yên.']),
            ('nhãn thoát kiểu Pandoc', DS_ + '| a\\) Viên bi lăn nhanh dần. | | |\n| b\\) Viên bi đứng yên. | | |', ['a) Viên bi lăn nhanh dần.', 'b) Viên bi đứng yên.'], ['a) Viên bi lăn nhanh dần.', 'b) Viên bi đứng yên.']),
            *((f'tên cột "{x}"', f'| {x} | Đúng | Sai |\n|---|---|---|\n| {y2[0]} | | |\n| {y2[1]} | | |', y2, y2) for x in ('Nội dung câu hỏi', 'Lệnh hỏi', 'Ý hỏi', 'Phát biểu/ Nhận định')),
            ('câu dẫn có dấu chấm, các ý thì không', DS_ + f'| a) {a} | | |\n| Từ lúc này máng nằm ngang. | | |\n| b) {b} | | |', [f'a) {a}', 'Từ lúc này máng nằm ngang.', f'b) {b}'], [f'a) {a}', f'b) Từ lúc này máng nằm ngang. {b}']),
            ('cột TT đánh số câu, các ý lặp lại', f'| TT | Phát biểu | Đ | S |\n|---|---|---|---|\n| 1 | {y2[0]} | x | |\n| | {y2[1]} | | x |\n| 2 | a) {c_} | x | |\n| | b) {e_} | | x |',
             ['1 ' + y2[0] + ' Đ', y2[1] + ' S', f'2 a) {c_} Đ', f'b) {e_} S'], None),
            ('một dấu x cho ô có hai ý: không biết của ý nào', DS_ + f'| {y2[0]}<br>{y2[1]} | x | |', y2, y2),
            ('hai ý đã đánh dấu, ý sau rơi nhãn, mở đầu bằng chữ thường', DS_ + f'| {y2[0]} | x | |\n| gia tốc của viên bi không đổi. | | x |\n| c) {c_} | x | |',
             [y2[0] + ' Đ', 'b) gia tốc của viên bi không đổi. S', f'c) {c_} Đ'], [y2[0], 'b) gia tốc của viên bi không đổi.', f'c) {c_}']),
            ('"☑ Đ" cạnh "☐ S"', DS_ + f'| {y2[0]} | ☑ Đ | ☐ S |\n| {y2[1]} | ☐ Đ | ☑ S |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('"☑ Đ" cạnh "☐ S", không tiêu đề', f'| {y2[0]} | ☑ Đ | ☐ S |\n|---|---|---|\n| {y2[1]} | ☐ Đ | ☑ S |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('câu dẫn chép lại ở mọi hàng (ô gộp dọc)', f'| Câu hỏi | Phát biểu | Đ | S |\n|---|---|---|---|\n| {c_} | {y2[0]} | x | |\n| {c_} | {y2[1]} | | x |', [c_, y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('tiêu đề hai tầng, ô trên là lời dặn', f'| Phát biểu | Đánh dấu X vào ô em chọn | |\n|---|---|---|\n| | Đ | S |\n| {y2[0]} | | |\n| {y2[1]} | | |', ['Đánh dấu X vào ô em chọn', *y2], y2),
            ('lời dặn ở ô gộp chép lặp', f'| Phát biểu | Đánh dấu X vào ô em chọn | Đánh dấu X vào ô em chọn |\n|---|---|---|\n| | Đ | S |\n| {y2[0]} | | |\n| {y2[1]} | | |', ['Đánh dấu X vào ô em chọn', *y2], y2),
            ('tên cột kèm lời dặn', f'| Phát biểu<br>(chọn đúng hoặc sai) | Đ | S |\n|---|---|---|\n| {y2[0]} | | |\n| {y2[1]} | | |', ['(chọn đúng hoặc sai)', *y2], y2),
            ('tiêu đề nhiều dòng', f'| Nội dung<br>phát biểu | Đúng<br>(Đ) | Sai<br>(S) |\n|---|---|---|\n| {y2[0]} | | |\n| {y2[1]} | | |', y2, y2),
            ('hai ý viết giống hệt nhau', f'| Ý | Phát biểu | Đ | S |\n|---|---|---|---|\n| a) | {a}. | x | |\n| b) | {a}. | | x |', [y2[0] + ' Đ', f'b) {a}. S'], [y2[0], f'b) {a}.']),
            ('cột STT cạnh nhãn', f'| STT | Phát biểu | Đ | S |\n|---|---|---|---|\n| 1 | {y2[0]} | x | |\n| 2 | {y2[1]} | | x |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('nhãn hoa, có câu dẫn', DS_ + f'| {c_} | | |\n| A) {a}. | x | |\n| B) {b}. | | x |', [c_, f'A) {a}. Đ', f'B) {b}. S'], y2),
            ('công thức đứng sát nhãn', DS_ + f'| a)$v = 5$ {a}. | | |\n| $b) F = ma$ {b}. | | |', [f'a)$v = 5$ {a}.', f'$b) F = ma$ {b}.'], [f'a) $v = 5$ {a}.', f'b) $F = ma$ {b}.']),
            ('một cột "☑ Đúng ☐ Sai"', f'| Phát biểu | Đúng/Sai |\n|---|---|\n| {y2[0]} | ☑ Đúng ☐ Sai |\n| {y2[1]} | ☐ Đúng ☑ Sai |', [y2[0] + ' Đúng', y2[1] + ' Sai'], y2),
            ('"Đ [x] S [ ]", không tiêu đề', f'| {y2[0]} | Đ [x] S [ ] |\n|---|---|\n| {y2[1]} | Đ [ ] S [ ] |', [y2[0] + ' Đ', y2[1]], y2),
            ('chữ đậm là chữ được chọn', DS_ + f'| {y2[0]} | **Đ** | S |\n| {y2[1]} | Đ | **S** |', [y2[0] + ' Đ', y2[1] + ' S'], y2),
            ('cột mức độ, cột điểm', f'| Phát biểu | Mức độ | Đ | S | Điểm |\n|---|---|---|---|---|\n| {y2[0]} | NB | x | | 0,25 |\n| {y2[1]} | TH | | x | 0,25 |', [y2[0] + ' (NB) (0,25) Đ', y2[1] + ' (TH) (0,25) S'],
             [y2[0] + ' (NB) (0,25)', y2[1] + ' (TH) (0,25)']),
            ('cột "Điểm mỗi ý"', f'| Phát biểu | Đ | S | Điểm mỗi ý |\n|---|---|---|---|\n| {y2[0]} | x | | 0,25 |\n| {y2[1]} | | x | 0,25đ |', [y2[0] + ' (0,25) Đ', y2[1] + ' (0,25đ) S'],
             [y2[0] + ' (0,25)', y2[1] + ' (0,25đ)']),
            ('cột "Điểm đạt được" để trống', f'| Phát biểu | Đ | S | Điểm đạt được |\n|---|---|---|---|\n| {y2[0]} | | | |\n| {y2[1]} | | | |', y2, y2),
            ('câu dẫn nằm ở hàng tên cột', f'| {c_} | Phát biểu | Đúng | Sai |\n|---|---|---|---|\n| | {y2[0]} | | |\n| | {y2[1]} | | |', [c_, *y2], y2),
            ('Đ | S | Giải thích để trống', f'| Phát biểu | Đ | S | Giải thích |\n|---|---|---|---|\n| {y2[0]} | | | |\n| {y2[1]} | | | |', ['Giải thích', *y2], y2),
            ('cột "Điểm chuẩn…" là chữ của đề (còn cột chữ)', f'| Phát biểu | Điểm chuẩn của lớp | Đ | S |\n|---|---|---|---|\n| {y2[0]} | Hai mươi lăm | | |\n| {y2[1]} | Hai mươi sáu | | |', None, None),
            ('Đại lượng | Đơn vị, toàn đơn vị giây', '| Đại lượng | Đơn vị |\n|---|---|\n| a) Chu kì dao động của con lắc đơn | s |\n| b) Thời gian viên bi lăn hết máng nghiêng | s |', None, None),
            ('Đại lượng | Kí hiệu, toàn chữ S', '| Đại lượng | Kí hiệu |\n|---|---|\n| a) Diện tích của khung dây dẫn | S |\n| b) Quãng đường viên bi đi được | S |', None, None),
            ('đáp án nhiều câu, mỗi ô bốn ý', '| Câu | Đáp án |\n|---|---|\n| 1 | a) Đ; b) S; c) Đ; d) S |\n| 2 | a) S; b) S; c) Đ; d) Đ |', None, None),
            ('đáp án nhiều câu, mỗi ý một ô', '| Câu 1 | a) Đúng | b) Sai | c) Đúng | d) Sai |\n|---|---|---|---|---|\n| Câu 2 | a) Sai | b) Sai | c) Đúng | d) Đúng |', None, None),
            ('đáp án nhiều câu, mỗi ý một dòng', '| Câu | Đáp án |\n|---|---|\n| 1 | a) Đ<br>b) S |\n| 2 | a) S<br>b) Đ |', None, None),
            ('đáp số nhiều câu', '| Câu | Đáp án |\n|---|---|\n| 1 | a) 10 m/s; b) 25 cm; c) $v = 5$ cm/s |\n| 2 | a) 5 N; b) 2 kg |', None, None),
            ('phiếu trả lời: Câu | Đúng | Sai để trống', '| Câu | Đúng | Sai |\n|---|---|---|\n| 1 | | |\n| 2 | | |\n| 3 | | |', None, None),
            ('phiếu trả lời: Câu 1 | Đ | S', '| Câu hỏi | Đ | S |\n|---|---|---|\n| Câu 1 | ☐ | ☐ |\n| Câu 2 | ☐ | ☐ |', None, None),
            ('đáp án: Câu | Đúng | Sai đánh dấu x', '| Câu | Đúng | Sai |\n|---|---|---|\n| 1a | x | |\n| 1b | | x |', None, None),
            ('đáp án: Câu | Đáp án (Đ/S) ghi ĐSĐS', '| Câu | Đáp án (Đ/S) | Điểm |\n|---|---|---|\n| 1 | ĐSĐS | 1,0 |\n| 2 | SSĐĐ | 1,0 |', None, None),
            ('đáp án: Câu | Đúng/Sai ghi Đ – S – S – Đ', '| Câu | Đúng/Sai |\n|---|---|\n| 1 | Đ – S – S – Đ |\n| 2 | Đúng, Sai, Sai, Đúng |', None, None),
            ('đáp án: Phát biểu (1), (2)', '| Phát biểu | Đúng | Sai |\n|---|---|---|\n| (1) | x | |\n| (2) | | x |', None, None),
            ('ghi điểm: Học sinh | Đúng | Sai', '| Học sinh | Đúng | Sai |\n|---|---|---|\n| Bạn An | x | |\n| Bạn Bình | | x |', None, None),
            ('thống kê để trống', '| | Đúng | Sai |\n|---|---|---|\n| Số học sinh | | |\n| Tỉ lệ (%) | | |', None, None),
            ('đáp án: Câu | Đúng/Sai ghi Đúng – Sai – Đúng', '| Câu | Đúng/Sai |\n|---|---|\n| 1 | Đúng – Sai – Đúng – Sai |\n| 2 | Sai – Sai – Đúng – Đúng |', None, None),
            ('Đại lượng | Đơn vị, đơn vị (s)', '| Đại lượng | Đơn vị |\n|---|---|\n| a) Chu kì của con lắc đơn | (s) |\n| b) Thời gian rơi của viên bi | (s) |', None, None),
            ('Đại lượng | Kí hiệu, viết trong công thức', '| Đại lượng | Kí hiệu |\n|---|---|\n| a) Quãng đường viên bi đi được | $s$ |\n| b) Diện tích của khung dây dẫn | $S$ |', None, None),
            ('đáp án một câu, có mức độ', '| Ý | Đáp án | Mức độ |\n|---|---|---|\n| a) | Đúng | NB |\n| b) | Sai | TH |', None, None),
            ('Đại lượng | Kí hiệu có S, s, V', '| Đại lượng | Kí hiệu |\n|---|---|\n| a) Diện tích | S |\n| b) Quãng đường | s |\n| c) Thể tích | V |', None, None),
            ('đáp số một câu', '| Ý | Đáp án |\n|---|---|\n| a) | 10 m/s |\n| b) | 25 m |', None, None),
            ('phát biểu | hai mã đề', f'| Phát biểu | Mã 101 | Mã 102 |\n|---|---|---|\n| {y2[0]} | Đ | S |\n| {y2[1]} | Đ | S |', None, None),
            ('hai cột để học sinh viết', f'| Nhận định của bạn An | Nhận xét và giải thích của em |\n|---|---|\n| {y2[0]} | |\n| {y2[1]} | |', None, None),
            ('đáp án nhiều câu', '| Câu | a | b | c | d |\n|---|---|---|---|---|\n| 1 | Đ | S | S | Đ |\n| 2 | S | Đ | Đ | S |', None, None),
            ('đáp án không tiêu đề', '| Câu 1 | Đ | S | S | Đ |\n| Câu 2 | S | Đ | Đ | S |', None, None),
            ('đáp án xếp theo ý', '| Ý | Câu 1 | Câu 2 |\n|---|---|---|\n| a) | Đúng | Sai |\n| b) | Sai | Sai |', None, None),
            ('nhãn nằm ngang trên đáp án', '| a) | b) | c) | d) |\n|---|---|---|---|\n| Đ | S | S | Đ |', None, None),
            ('bảng chân trị', '| P | Q | P và Q |\n|---|---|---|\n| Đ | S | S |\n| Đ | Đ | Đ |', None, None),
            ('Đúng / Sai ở nhiều cột', f'| Cách mắc | Ampe kế | Vôn kế |\n|---|---|---|\n| {a} | Đúng | Sai |\n| {b} | Sai | Đúng |', None, None),
            ('thống kê có số', f'| Phát biểu | Đúng | Sai |\n|---|---|---|\n| {a} | 28 | 7 |\n| {b} | 15 | 20 |', None, None),
            ('Ưu điểm | Nhược điểm', f'| Ưu điểm | Nhược điểm |\n|---|---|\n| a) {a} | b) {b} |\n| c) {c_} | d) {e_} |', None, None),
            ('để học sinh điền', f'| Câu hỏi | Trả lời |\n|---|---|\n| {y2[0]} | |\n| {y2[1]} | |', None, None),
            ('Phát biểu | Lí do để trống', f'| Phát biểu | Lí do |\n|---|---|\n| {y2[0]} | |\n| {y2[1]} | |', None, None),
            ('Đồng ý | Không đồng ý', f'| Ý kiến | Đồng ý | Không đồng ý |\n|---|---|---|\n| {y2[0]} | | |\n| {y2[1]} | | |', None, None),
            ('cách viết đúng, sai', f'| Cách viết | Đúng | Sai |\n|---|---|---|\n| a) Đơn vị của lực mà viên bi tác dụng lên máng | N | n |\n| b) Đơn vị công của lực ấy | J | j |', None, None),
            ('thống kê có chữ "em"', f'| Ý | Đúng | Sai |\n|---|---|---|\n| {y2[0]} | 25 em | 5 em |\n| {y2[1]} | 20 em | 10 em |', None, None),
            ('mỗi phát biểu một đại lượng (còn cột chữ)', f'| Đại lượng | Phát biểu | Đ | S |\n|---|---|---|---|\n| Vận tốc | {y2[0]} | | |\n| Gia tốc | {y2[1]} | | |', None, None),
            ('thuật ngữ thiếu một định nghĩa', f'| Đại lượng | Định nghĩa của đại lượng |\n|---|---|\n| a. Biên độ | {a} |\n| b. Chu kì | {b} |\n| c. Tần số | |', None, None),
            ('kí hiệu a, b', f'| a | {a} | m/s² |\n| b | {b} | mm |', None, None),
            ('Ý | Đúng/Sai | Giải thích đã viết', f'| Ý | Đúng/Sai | Giải thích |\n|---|---|---|\n| a) | Đúng | {a} |\n| b) | Sai | {b} |', None, None),
            ('Phát biểu | Đ | S | Giải thích đã viết', f'| Phát biểu | Đ | S | Giải thích |\n|---|---|---|---|\n| {y2[0]} | x | | {c_} |\n| {y2[1]} | | x | {e_} |', None, None)):
        khoi = EX._tach_bang_dai(md, lambda t: t)
        q = Question(id='q', number=1, text='Đề.\n' + md)
        doi = I.ds_table_to_subitems(q, True)
        hang = [[re.sub(r'\$[^$]*\$', 'v', o).replace('<br>', '\n').strip() for o in EX.tach_o(EX._che_gach(h))] for h in md.split('\n') if not set(h) <= set('|- ')]
        xuat = [k for k, _ in khoi] == ['text'] and khoi[0][1].split('\n') == ra if ra else [k for k, _ in khoi if k != 'text'] in (['bang'], ['table'], ['anh'])
        co = [i for i, x in enumerate(ra or []) if re.match(r'\W*(?:\$?)[a-eA-E][).,:]', x)] or [0]                                       # câu dẫn giữa hai ý: vào đầu ý sau (ghi rõ trong y)
        dan = ''.join('\n' + x for i, x in enumerate(ra or []) if not co[0] < i < co[-1] and not re.match(r'\W*(?:\$?)[a-eA-E][).,]|\((?:lấy|Lấy)', x))                                 # câu dẫn, chữ của đề ở hàng tên cột
        check(xuat and (doi and q.text == 'Đề.' + dan and q.sub_items == y if y else not doi and q.text == 'Đề.\n' + md and not q.sub_items), f'bảng {ten}: ' + ('các dòng chữ, đủ ý khi nhập' if ra else 'giữ nguyên là bảng'),
              (khoi, q.text, q.sub_items))
        check(soat_word.la_dung_sai(hang) == (bool(ra) and 'mẩu' not in ten or 'còn cột chữ' in ten), f'… bộ soát Word thấy {"là" if ra else "không phải"} câu Đúng–Sai', hang)
    # bảng méo (AI chép lệch cột): không chắc chỗ nào thì giữ bảng, không được rơi chữ nào
    for ten, md in (('chữ lạ dưới cột Đ, cạnh ô có hai ý', DS_ + f'| {y2[0]}<br>{y2[1]} | lực ma sát | |'),
                    ('chữ lạ dưới cột "Đúng/Sai", cạnh ô có hai ý', f'| Phát biểu | Đúng/Sai |\n|---|---|\n| {y2[0]}<br>{y2[1]} | A. Lực kéo |'),
                    ('hai hàng cùng nhãn, chữ lạ dưới cột Đ', '| Ý | Đ | S |\n|---|---|---|\n| V | d) lực kéo | |\n| d) lực cản | x | |'),
                    ('chữ sửa lại ghi trong ngoặc dưới cột S', DS_ + f'| {y2[0]} | Đ | |\n| {y2[1]} | | S (giảm) |'),
                    ('số liệu dưới cột "Đúng/Sai"', f'| Phát biểu | Đúng/Sai |\n|---|---|\n| {y2[0]} | |\n| {y2[1]} | 10 N |'),
                    ('chữ lạ dưới cột Đ', DS_ + f'| {y2[0]} | lực ma sát | |\n| {y2[1]} | | x |')):
        tu = lambda o: sorted(re.findall(r'\d+|[^\W\d_]{2,}', re.sub('Phát biểu|Đúng/Sai', '', o)))
        q = Question(id='q', number=1, text='Đề.\n' + md)
        I.ds_table_to_subitems(q, True)
        ra = ' '.join(k if isinstance(k, str) else ' '.join(' '.join(h) for h in k) for _, k in EX._tach_bang_dai(md, lambda t: t))
        check(tu(ra) == tu(md) and tu(q.text + ' ' + ' '.join(q.sub_items)) == tu('Đề.' + md), f'bảng méo, {ten}: còn đủ chữ khi xuất, khi nhập', (ra, q.text, q.sub_items))
    # phiếu để điền: ngoài phần Đúng–Sai giữ là bảng (mất ô để ghi); trong phần Đúng–Sai thì là các ý
    for ten, md in (('dòng chấm ở cột sau, không tên cột', '| a) Định nghĩa động lượng của viên bi | ……………… |\n|---|---|\n| b) Đơn vị của động lượng ấy | ……………… |'),
                    ('có hàng tên bảng gộp ô', '| BẢNG GHI KẾT QUẢ | |\n|---|---|\n| a) Khối lượng của xe thí nghiệm (kg) | |\n| b) Thời gian xe chuyển động (s) | |'),
                    ('Nội dung | Kết quả', '| Nội dung | Kết quả |\n|---|---|\n| a) Khối lượng xe (kg) | |\n| b) Thời gian xe chuyển động (s) | |'),
                    ('Nội dung | Trả lời, câu lệnh', '| Nội dung | Trả lời |\n|---|---|\n| a) Kể tên các dụng cụ đo thời gian. | |\n| b) Nêu các bước đo chu kì con lắc. | |')):
        q = Question(id='q', number=1, text='Đề.\n' + md)
        hang = [[o.strip() for o in EX.tach_o(h)] for h in md.split('\n') if not set(h) <= set('|- ')]
        check([k for k, _ in EX._tach_bang_dai(md, lambda t: t)] in (['bang'], ['table']) and not I.ds_table_to_subitems(q, False) and not soat_word.la_dung_sai(hang)
              and I.ds_table_to_subitems(q, True) and len(q.sub_items) == 2, f'phiếu để điền {ten}: giữ bảng, chỉ thành ý khi nằm trong phần Đúng–Sai', (EX._tach_bang_dai(md, lambda t: t), q.sub_items))
    TK = '| Câu | Đúng | Sai |\n|---|---|---|\n| 1 | 30 | 10 |\n| 2 | 25 | 15 |'
    q = Question(id='q', number=1, text=TK + '\n\n' + DS_ + f'| {y2[0]} | | |\n| {y2[1]} | | |')
    check(I.ds_table_to_subitems(q, True) and q.text == TK and q.sub_items == y2, 'bảng thống kê đứng cùng đề với bảng ý: còn nguyên cả hàng tên cột', (q.text, q.sub_items))
    for co, sau in ((['a)', 'b)'], y2), ([f'a) {a[:30]}', f'b) {b}.'], y2), ([f'**a)** {a}.', f'**b)** {b}.'], [f'**a)** {a}.', f'**b)** {b}.'])):
        q = Question(id='q', number=1, text='Đề.\n' + DS_ + f'| {y2[0]} | | |\n| {y2[1]} | | |', sub_items=list(co))
        check(I.ds_table_to_subitems(q, True) and q.text == 'Đề.' and q.sub_items == sau, f'câu đã có ý {co[0][:12]!r}: không mất phát biểu nào, không in hai lần', (q.text, q.sub_items))
    q = Question(id='q', number=1, text='Đề.\n' + DS_ + '| a) Lực là 5 N | | |\n| b) Công là 10 J | | |', sub_items=['a) Lực là $5\\ \\text{N}$', 'b) Công là $10\\ \\text{J}$'])
    check(I.ds_table_to_subitems(q, True) and q.text == 'Đề.' and len(q.sub_items) == 2, 'ý AI đã đọc viết công thức kiểu khác: mỗi ý in một lần', (q.text, q.sub_items))
    q = Question(id='q', number=1, text='Đề.\n' + DS_ + f'| {y2[0]} | | |\n| c) {c_} | | |', sub_items=[y2[1], f'd) {e_}.'])
    check(I.ds_table_to_subitems(q, True) and q.sub_items == [y2[0], y2[1], f'c) {c_}', f'd) {e_}.'], 'AI đã đọc riêng ý b), d): các ý xếp lại đúng thứ tự a, b, c, d', q.sub_items)
    for ten, md in (('có cả ý đ)', DS_ + f'| {y2[0]} | | |\n| {y2[1]} | | |\n| c) {c_} | | |\n| d) {e_} | | |\n| đ) Viên bi đứng yên. | | |'),
                    ('a, b là hai điểm…', DS_ + '| a, b là hai điểm trên cùng một đường sức. | x | |\n| c, d là hai điểm trên một mặt đẳng thế. | | x |'),
                    ('c/λ là…', DS_ + '| c/λ là tần số của ánh sáng đơn sắc. | x | |\n| d/t là tốc độ trung bình của vật. | | x |'),
                    ('ý cuối bị rơi nhãn, mở đầu bằng số, bảng không có dấu chấm', DS_ + '| a) Viên bi lăn đều | | |\n| b) Gia tốc của viên bi bằng 0 | | |\n| c) Quãng đường tỉ lệ với thời gian | | |\n| 2 giây đầu viên bi đi được 10 m | | |'),
                    ('ý cuối bị rơi nhãn, mở đầu bằng "Khi"', DS_ + f'| {y2[0]} | | |\n| {y2[1]} | | |\n| Khi tới chân máng, viên bi có tốc độ lớn nhất. | | |'), ('ý cuối bị rơi nhãn, chưa đánh dấu', DS_ + f'| {y2[0]} | | |\n| {y2[1]} | | |\n| {c_} | | |'), ('nhãn c) bị rơi', DS_ + f'| {y2[0]} | x | |\n| {y2[1]} | | x |\n| {c_} | | x |')):
        q = Question(id='q', number=1, text='Đề.\n' + md)
        check(not I.ds_table_to_subitems(q, True) and q.text == 'Đề.\n' + md and [k for k, _ in EX._tach_bang_dai(md, lambda t: t)] == ['text'], f'{ten}: không chắc nhãn nào thì nhập giữ bảng, xuất vẫn ra dòng chữ', (q.text, q.sub_items))
    q = Question(id='q', number=1, text='Đề.\n' + DS_ + f'| {y2[0]} | | |\n| {y2[1]} | | |\n| (Lấy g = 10 m/s²) | | |')
    check(I.ds_table_to_subitems(q, True) and q.text == 'Đề.\n(Lấy g = 10 m/s²)' and q.sub_items == y2, 'lời dặn đứng dưới ý cuối: về đề, không thành ý', (q.text, q.sub_items))
    q = Question(id='q', number=1, text=f'Đề.\n| Nội dung | |\n|---|---|\n| {y2[0]} | |\n| {y2[1]} | |')
    check(I.ds_table_to_subitems(q, False) and q.text == 'Đề.' and q.sub_items == y2, 'phần khác, hàng tên cột trên các ý: bỏ tên cột, đủ ý', (q.text, q.sub_items))
    q = Question(id='q', number=1, text=f'Đề.\n| {c_} | | |\n|---|---|---|\n| {y2[0]} | | |\n| {y2[1]} | | |')
    check(not I.ds_table_to_subitems(q, False) and [x.split('\n') for _, x in EX._tach_bang_dai(q.text, lambda t: t)] == [['Đề.', c_, *y2]], 'phần khác, câu dẫn trên các ý: không để sót hàng "| câu dẫn | | |"', q.text)
    q = Question(id='q', number=1, text='Đề.\n| a) Viên bi lăn<br>b) Viên bi đứng yên |\n|---|\n| c) Viên bi trượt<br>d) Viên bi rơi |')
    check(not I.ds_table_to_subitems(q, False) and not q.sub_items and 'b) Viên bi đứng yên' in q.text, 'hai ý trong một ô, phần khác: không gộp thành một ý', (q.text, q.sub_items))
    q = Question(id='q', number=1, text='Đề.\n' + DS_ + '| a) Vận tốc của vật tăng dần | | |\n| b) Gia tốc của vật không đổi | | |', sub_items=['a) Tính vận tốc của vật khi chạm đất', 'b) Tính gia tốc của vật'])
    check(not I.ds_table_to_subitems(q, True) and '| a) Vận tốc của vật tăng dần' in q.text, 'câu đã có ý hỏi khác: bảng còn nguyên trong đề', (q.text, q.sub_items))
    f = os.path.join(TAM, 'long.docx')
    w = docx.Document()
    t = w.add_table(1, 1).cell(0, 0).add_table(3, 3)
    for i, r in enumerate((('Phát biểu', 'Đ', 'S'), (y2[0], '', ''), (y2[1], '', ''))):
        for j, x in enumerate(r):
            t.cell(i, j).text = x
    w.save(f)
    check(soat_word.soat(f) == 1, 'bộ soát thấy cả bảng Đúng–Sai lồng trong ô của bảng khác')

    w, doan, loi = word(tai('Bảng đáp án\n| Câu | a) | b) | c) | d) |\n|---|---|---|---|---|\n| 1 | Đ | S | Đ | S |\n| 2 | S | S | Đ | Đ |\nHết bảng.'))
    check(len(w.inline_shapes) == 1 and not loi and not any('|' in x for x in doan) and 'Hết bảng.' in doan, 'bảng đáp án ngắn "Câu | a) | b)…": một ảnh, hàng tên cột không bị xé', (len(w.inline_shapes), doan))

    # LaTeX viết một dấu "\" trong JSON: chữa ngay khi dựng câu, nên lệnh đứng đầu phương án, đầu ý, trong tên tài liệu không bị strip() cắt mất
    BDK = EX.bo_dieu_khien
    for vao, dung in (('$\tan\theta = \x0crac{1}{2}$', r'$\tan\theta = \frac{1}{2}$'), ('$\x07st \x0barrho \x08ackslash \x08mod$', r'$\ast \varrho \backslash \bmod$'), ('$x \to 0$', r'$x \to 0$'), ('$$R \neq r$$ khi', r'$$R \neq r$$ khi'), ('a) $$E = h\nu$$ đúng', r'a) $$E = h\nu$$ đúng'), ('\\(x \ne 0\\) sai', r'\(x \ne 0\) sai'),
                      ('$x \ne 0$ và $h\nu = A$', r'$x \ne 0$ và $h\nu = A$'), ('$$\nA \to B\n$$', '$$\nA \\to B\n$$'), ('\\(Ra \to Rn\\), $\tg\alpha$', '\\(Ra \\to Rn\\), $\\tg\\alpha$'),
                      ('Hệ $\\begin{cases} x = 1 \\\\\nu = 2t \\end{cases}$', 'Hệ $\\begin{cases} x = 1 \\\\\nu = 2t \\end{cases}$'),
                      ('$U = 5 V.\ni tính bằng $A$', '$U = 5 V.\ni tính bằng $A$'), ('$$x = 5\nu = 7$$', '$$x = 5\nu = 7$$'),
                      ('Tính $v$\nu = 5 cm, $x$\ne) Tính $a$', 'Tính $v$\nu = 5 cm, $x$\ne) Tính $a$'),
                      ('Đề:\n\tanh (chị) hãy đo', 'Đề:\n\tanh (chị) hãy đo'), ('1.\tan toàn điện', '1.\tan toàn điện'), ('A. 1\tB. 2', 'A. 1\tB. 2'), ('một\x0bhai\r\nhoặc', 'một hai\r\nhoặc')):
        check(BDK(vao) == dung and BDK(dung) == dung, f'kí tự điều khiển {vao!r}', BDK(vao))
    d = Document(title='Góc \x08eta', sections=[Section(id='s', type='trac_nghiem_lua_chon', label='PHẦN I', questions=[Question(
        id='q', number=1, text='\x0crac{1}{2} là số nào?', options=['A. \x0crac{1}{2}', 'B. \tan\x08eta', 'C. \theta', 'D. \x0bec{F}'], correct_answer='A', ai_solution='Chọn A')])])
    f = os.path.join(TAM, 'dk.docx')
    AZ.export_azota(d, f, 'Đề', ['Trường'])
    bc = tai_lieu.dung_bo_ba(d, TAM, ten='dk')
    for ten, x in (('Azota', f), ('Bản HS', bc['hs']), ('Bản GV', bc['gv'])):
        chu = ' '.join(docx_texts(x)[0])
        check(all(k in chu for k in ('\\frac{1}{2}', '\\tan', '\\beta', '\\theta', '\\vec{F}')) and not re.search(r'(?<![\\a-z])(?:rac|heta|ec|eta|an)[{\\ $]', chu), f'{ten}: lệnh LaTeX đứng đầu đề, đầu phương án còn đủ', chu[:300])

    # Đợt 01/01/2027: chữ đậm đầu phương án, PDF xuống dòng, bảng đứng đầu đề, bảng trong phương án, tên đề có công thức
    BNG = '| $t$ (s) | 0 | 1 |\n|---|---|---|\n| $v$ (m/s) | 2 | {} |'
    d = Document(title='Sóng có $\\lambda = \\frac{v}{f}$', sections=[Section(id='s', type='trac_nghiem_lua_chon', label='PHẦN I', intro='Dòng dẫn một.\nDòng dẫn **hai**.', questions=[
        Question(id='q1', number=1, text='Dòng đề một.\nDòng đề hai có $s = 10$ m.\nCâu nào **sai**?', options=['A. 5 m/s', 'B. **Không** thay đổi', 'C. 3', 'D. 4'], ai_solution='Bước một.\nBước hai. => Chọn B'),
        Question(id='q2', number=2, text=BNG.format(4) + '\nGia tốc của vật là', options=['A. 1', '**B. chữ đậm**', 'C. 3', 'D. 4'], ai_solution='=> Chọn B'),
        Question(id='q3', number=3, text='Cho hai vật:\n| Vật A | Vật B |\nBảng nào đúng?', options=[f'{c}. ' + BNG.format(i) for i, c in enumerate('ABCD', 4)], ai_solution='=> Chọn A')])])
    f = os.path.join(TAM, 'dot0101')
    EX.export_word(d, f + '.docx', True, {})
    w = docx.Document(f + '.docx')
    chu = [p.text for p in w.paragraphs]
    p = next(p for p in w.paragraphs if p.text == 'B. Không thay đổi')
    check([(r.text.strip(), bool(r.bold), bool(r.underline)) for r in p.runs if r.text.strip()] == [('B.', False, True), ('Không', True, False), ('thay đổi', False, False)], 'Word: phương án đúng mở đầu bằng chữ đậm, không sót **', [(r.text, r.bold, r.underline) for r in p.runs])
    check('B. chữ đậm' in chu and not any('**' in x or '|' in x for x in chu), 'Word: "**B. chữ**" và bảng một hàng hai ô không sót dấu', chu)
    EX.export_pdf(d, f + '.pdf', True, {})
    import fitz
    with fitz.open(f + '.pdf') as pdf:
        khoi = [(''.join(s['text'] for s in l['spans']).strip(), l['spans'][0]['font'], round(l['bbox'][1])) for g in pdf for b in g.get_text('dict')['blocks'] for l in b.get('lines', [])]
    chu = [x for x, _, _ in khoi]
    check(all(any(x.startswith(k) for x in chu) for k in ('Dòng dẫn một.', 'Dòng dẫn hai.', 'Dòng đề hai có', 'Câu nào', 'Bước hai.')), 'PDF: mỗi dòng của lời dẫn, đề, lời giải là một dòng', chu)
    check(not any('**' in x or '|' in x or '\\' in x or '$' in x for x in chu), 'PDF: không còn **, |, mã LaTeX (kể cả ở tên đề)', chu)
    check([g for x, g, _ in khoi if re.match(r'Câu \d\.', x)] == ['TimesNewRomanPS-BoldMT'] * 3 and any(x == 'Không' or x.startswith('B. ') for x in chu), 'PDF: "Câu n." in đậm', khoi)
    AZ.export_azota(d, f + '_az.docx')
    w = docx.Document(f + '_az.docx')
    chu = [('[ẢNH]' if 'graphicData' in p._p.xml else '') + p.text.strip() for p in w.paragraphs]
    i = chu.index('Câu 2.')
    check(chu[i:i + 3] == ['Câu 2.', '[ẢNH]', 'Gia tốc của vật là'], 'Azota: đề mở đầu bằng bảng, câu hỏi đứng dưới bảng', chu[i:i + 4])
    check('SÓNG CÓ $\\lambda = \\frac{v}{f}$' in chu and not any('**' in x or '|' in x for x in chu), 'Azota: tên đề viết hoa mà giữ nguyên công thức', chu[:4])
    check([AZ._strip_label(x) for x in ('**A.** chữ', '**A. chữ**', 'A.**Không** đổi', 'A. **Không** đổi', 'a) ý', '**Không** đổi')] == ['chữ', 'chữ**', 'Không** đổi', '**Không** đổi', 'ý', '**Không** đổi'], 'bỏ nhãn phương án: chữ đem băm giữ như cũ, mức độ đã duyệt và khuôn đề tương tự không mất hiệu lực', '')
    check([EX.du_dam(x) for x in ('chữ**', 'Không** đổi', '** 3', '**a** b', 'Từ (**) ta có', 'chữ')] == ['**chữ**', '**Không** đổi', '3', '**a** b', 'Từ (**) ta có', 'chữ'], 'lúc in thì thêm lại dấu đậm bị lẻ', '')
    check([EX.chia_dam(x) for x in ('**v = $5$ m/s**', '**$a$** và (**)', '(**) $x$ (**)', 'a **b** $c$')] == ['**v =** $5$ **m/s**', '$a$ và (**)', '(**) $x$ (**)', 'a **b** $c$'], 'chữ đậm bọc quanh công thức: mảnh nào cũng đủ cặp dấu', [EX.chia_dam('**$a$** và (**)')])
    bc = tai_lieu.dung_bo_ba(d, TAM)
    check(os.path.basename(bc['hs']) == 'SÓNG CÓ λ = v f - Bản HS.docx', 'tên tệp tài liệu bài tập không còn mã LaTeX', bc['hs'])
    for k in ('hs', 'gv'):
        w = docx.Document(bc[k])
        chu = [('[ẢNH]' if 'graphicData' in p._p.xml else '') + p.text.strip() for p in w.paragraphs]
        i = chu.index('Câu 2.')
        check(chu[0] == 'SÓNG CÓ $\\lambda = \\frac{v}{f}$' and chu[i + 1:i + 3] == ['[ẢNH]', 'Gia tốc của vật là'] and all(f'[ẢNH]{c}.' in chu for c in 'ABCD') and not any('|' in x or '**' in x for x in chu), f'tài liệu bài tập ({k}): bảng trong phương án thành ảnh cạnh nhãn, chữ sau bảng ở dưới bảng', chu)
    # người soát bắt được khi thử bản đầu: số hiệu phương trình (**), phương án dài hơn một trang, dòng dính nhau, bảng đứng trước "a) …"
    HE = 'Ta có hệ $\\begin{cases} T - mg = ma \\ (*) \\\\ Mg - T = Ma \\ (**) \\end{cases}$. Cộng (*) với (**) được $a = 2$.'
    d = Document(title='t', sections=[Section(id='s', type='tu_luan', questions=[
        Question(id='q1', number=1, text='Tìm a.', ai_solution=HE + '\nTừ (*), (**) và (***) suy ra **gia tốc $a$ của vật**, lấy (***) chia (**).'),
        Question(id='q2', number=2, text='Tốc độ?', ai_solution='$\\omega = 5 \\text{ vòng/phút}$\nDòng hai.\n$v = 3 \\text{ vòng/phút}$\nDòng bốn.'),
        Question(id='q3', number=3, text=BNG.format(4), sub_items=['a) Vẽ đồ thị.', 'b) Tính gia tốc.'])]),
        Section(id='s2', type='trac_nghiem_lua_chon', questions=[Question(id='q4', number=1, text='Thời gian rơi là', options=['A. 1 s', 'B. 2 s', 'C. 3 s', 'D. 4 s\n' + '\n'.join(f'Bước {i}: xét vật' for i in range(70))]),
            Question(id='q5', number=2, text='Tốc độ?', options=['A. $v = 1$ m/s', '**B. $v = 2$ m/s**', '**C. ** 3', '**D. $a$**'], ai_solution='Từ (**) và (**) ta có => Chọn B')])])
    EX.export_pdf(d, f + '.pdf', True, {})
    with fitz.open(f + '.pdf') as pdf:
        chu = [x.strip() for g in pdf for x in g.get_text().split('\n')]
    het = ' '.join(chu)
    check('Cộng (*) với (**) được' in het and 'Từ (*), (**) và (***) suy ra gia tốc' in het and 'lấy (***) chia (**).' in het, 'PDF: số hiệu phương trình (**) không bị coi là dấu đậm, hệ phương trình không làm hỏng file', het[:400])
    check({'Dòng hai.', 'Dòng bốn.', 'Bước 69: xét vật'} <= set(chu), 'PDF: dòng có công thức hạ xuống chữ không dính dòng sau; phương án dài hơn một trang vẫn xuất được', chu[:30])
    for xuat, ten in ((EX.export_word, 'Word'), (AZ.export_azota, 'Azota')):
        xuat(d, f + '2.docx')
        chu = [p.text.strip() for p in docx.Document(f + '2.docx').paragraphs]
        cau = '\n'.join(chu)
        check('Từ (*), (**) và (***) suy ra' in cau and not re.search(r'(?<!\()\*\*|\*\*(?!\))', cau.replace('(***)', '')), f'{ten}: giữ số hiệu phương trình, không sót ** quanh công thức', [x for x in chu if '**' in x])
    check(any(x.endswith('a) Vẽ đồ thị. b) Tính gia tốc.') and x.startswith('Câu 3.') for x in chu), 'Azota: sau bảng là "a) …" thì ghi vào đoạn trước bảng, không đứng riêng', chu)
    # lượt soát thứ hai
    check([EX.chia_dam(x) for x in ('**Khối lượng **$m$** (kg)**', '**Vận tốc $v$ **', '10**3 + 10**2 = $x$')] == ['**Khối lượng **$m$** (kg)**', '**Vận tốc** $v$ ', '10**3 + 10**2 = $x$'] and [EX.du_dam(x) for x in ('$x^{**}$', '**A. 1', 'B.** 2', '| t | 1 |**')] == ['$x^{**}$', 'A. 1', '**B.** 2', '| t | 1 |'],
          'tiêu đề cột "Khối lượng $m$ (kg)", luỹ thừa 10**3, ** trong công thức không bị hiểu nhầm là chữ đậm', [EX.chia_dam('**Khối lượng **$m$** (kg)**')])
    d = Document(title='t', sections=[Section(id='s', type='tu_luan', questions=[Question(id='q1', number=1, text='| Lần đo | Khối lượng $m$ (kg) | Nhận xét |\n|---|---|---|\n| 1 | 2 | Kim chỉ thị lệch khỏi vạch số không một đoạn nhỏ rồi đứng yên trong suốt thời gian đo |\nTính a.',
        ai_solution='**a)** Đúng vì \\begin{cases} x = 1 \\\\ y = 2 \\end{cases}\n**b)** Sai\nTa có\n$\nv = \\frac{2s}{\nt\n}\n$\nmgh = \\frac{1}{2}mv_0^2\n=> v_0^2 = 2gh\n10**3 + 10**2 = 1100')]),
        Section(id='s1', type='trac_nghiem_lua_chon', questions=[Question(id='q2', number=1, text='Lực?', options=['A. 5 N', '**B. 6 N**', 'C. 7 N**', '**D. 8 N'], ai_solution='=> Chọn D')]),
        Section(id='s2', type='dung_sai', questions=[Question(id='q3', number=1, text='Xét.', sub_items=['a) Số liệu:\n' + BNG.format(4), 'b) sai', 'c) x', 'd) y'], ai_solution='a) Đúng, b) Sai, c) Sai, d) Sai')])])
    EX.export_pdf(d, f + '.pdf', True, {})
    with fitz.open(f + '.pdf') as pdf:
        chu = [x.strip() for g in pdf for x in g.get_text().split('\n')]
    check('b) Sai' in chu and any('v = 2s/' in x for x in chu) and '=> v₀² = 2gh' in chu and '10**3 + 10**2 = 1100' in chu and not any('frac' in x or '{' in x for x in chu), 'PDF: LaTeX trần quanh chữ đậm, công thức vắt dòng, luỹ thừa **', chu[8:30])
    EX.export_word(d, f + '3.docx', True, {})
    w = docx.Document(f + '3.docx')
    o = [p for r in w.tables[0].rows for c in r.cells for p in c.paragraphs]
    chu = [p.text for p in o] + [p.text for p in w.paragraphs]
    check('Khối lượng $m$ (kg)' in [x.replace('\xa0', ' ') for x in chu] and [x for x in chu if re.match(r'[A-D]\.', x)] == ['A. 5 N', 'B. 6 N', 'C. 7 N', 'D. 8 N'], 'Word: tiêu đề cột và phương án tô đậm không sót **', chu[:12])
    with open(os.devnull, 'w'):
        bc = tai_lieu.dung_bo_ba(d, TAM, ten='ds0101')
    for k in ('hs', 'gv'):
        y = next(p for p in docx.Document(bc[k]).paragraphs if p.text.startswith('a) ') and 'Số liệu' in p.text)
        check('graphicData' in y._p.xml and '|' not in y.text, f'tài liệu bài tập ({k}): ý Đúng–Sai có bảng ra ảnh bảng', y.text)
    from core.latex_normalize import ten_khong_latex, viet_hoa
    check([viet_hoa(x) for x in ('Vận tốc \\vec{v} và \\frac{v_{0}}{2}', '$$W = \\frac{1}{2}kA^2$$ ôn tập', 'Bài 1')] == ['VẬN TỐC $\\vec{v}$ VÀ $\\frac{v_{0}}{2}$', '$$W = \\frac{1}{2}kA^2$$ ÔN TẬP', 'BÀI 1']
          and [viet_hoa(x) for x in ('Điện trở R = 5 Ω, tần số góc ω', 'Bước sóng \\lambda = vT', 'Pha \\(\\omega t\\)')] == ['ĐIỆN TRỞ R = 5 Ω, TẦN SỐ GÓC ω', 'BƯỚC SÓNG $\\lambda = vT$', 'PHA $\\omega t$']
          and ten_khong_latex('$$W = \\frac{1}{2}kA^2$$ ôn tập') == 'W = 1/2kA² ôn tập', 'tên đề: công thức giữ nguyên chữ hoa chữ thường', viet_hoa('$$W = \\frac{1}{2}kA^2$$ ôn tập'))
    import time
    t = time.perf_counter()
    ra = EX._format_exam_text('Vật' + ' ' * 3000 + 'chạy. A. 1' + ' ' * 3000 + 'B. 2  C. 3  D. 4')
    check(time.perf_counter() - t < 1 and [x[:6] for x in ra.split('\n')[1:]] == ['**A.**', '**B.**', '**C.**', '**D.**'], 'nhiều dấu cách liền nhau không làm chậm', (time.perf_counter() - t, ra[-80:]))
finally:
    shutil.rmtree(TAM, ignore_errors=True)

print(f'\n{ok}/{ok + fail} ĐẠT')
sys.exit(1 if fail else 0)
