"""Test offline: Ví dụ ≠ Câu hỏi (core/question_kind.py), thứ tự câu dẫn khi xuất Word,
bù câu/ví dụ AI làm rơi, ảnh trang đọc song song. Không gọi AI.
Chạy: python test_question_kind.py"""
import io
import os
import sys
import tempfile
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

from core import question_kind as K
from core.document_model import Document, Section, Question, Image
from core import importer as I
from core.shared_stem import join_wrapped_intro
from core.exporter import _format_exam_text, export_word

ok = fail = 0


def check(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1
    else:
        fail += 1
        print(f'  ✗ {name} {extra}')


# ── K1: nhận nhãn ví dụ ─────────────────────────────────────────────
for text, want in [
    ('VÍ DỤ 1: Một lượng khí lí tưởng', (True, 1, 'Một lượng khí lí tưởng')),
    ('**Ví dụ 3.** Cho đồ thị', (True, 3, 'Cho đồ thị')),
    ('Ví dụ: Cho mạch điện', (True, None, 'Cho mạch điện')),
    ('VD 2) Tính công', (True, 2, 'Tính công')),
    ('Bài mẫu 2: Một vật', (True, 2, 'Một vật')),
    ('Minh họa 1. Hình bên', (True, 1, 'Hình bên')),
    ('vÍ Dụ 12 - Khi nung nóng', (True, 12, 'Khi nung nóng')),
]:
    got = K.detect(text)
    check(f'detect {text!r}', (got[0], got[1], got[2].strip()) == want, repr(got))
for text in ['Ví dụ về chuyển động thẳng đều là chuyển động…', 'Câu 1. Ví dụ 1 nói gì?',
             'Một vật ví dụ 2 kg', '', 'VÍ DỤ']:
    check(f'không phải ví dụ {text!r}', not K.detect(text)[0], repr(K.detect(text)))

for lab, want in [('VÍ DỤ', True), ('CÁC VÍ DỤ MINH HỌA', True), ('II. VÍ DỤ', True),
                  ('B. BÀI MẪU', True), ('Ví dụ minh hoạ:', True), ('PHẦN A: CƠ BẢN', False),
                  ('B. BÀI TẬP TÍNH TOÁN', False), ('I. Trắc nghiệm', False), ('', False)]:
    check(f'is_example_section {lab!r}', K.is_example_section(lab) == want)

check('label_of ví dụ', K.label_of({'kind': 'vi_du'}) == 'Ví dụ')
check('label_of câu', K.label_of(Question()) == 'Câu')

# ── Mô hình: kind lưu / nạp ─────────────────────────────────────────
q = Question(number=3, text='x', kind='vi_du')
check('to/from_dict giữ kind', Question.from_dict(q.to_dict()).kind == 'vi_du')
check('from_dict kind lạ → rỗng', Question.from_dict({'kind': 'abc'}).kind == '')
check('JSON cũ thiếu kind', Question.from_dict({'number': 1}).kind == '')
s0 = Section(images=[Image(filename='a.png')])
check('Section giữ hình lời dẫn', Section.from_dict(s0.to_dict()).images[0].filename == 'a.png')


# ── K5: phân nhóm lại ────────────────────────────────────────────────
def mk(*specs):
    """specs: (label, [text…]) → Document"""
    d = Document()
    for label, texts in specs:
        sec = Section(type='tu_luan', label=label)
        for k, t in enumerate(texts):
            sec.questions.append(Question(number=k + 1, text=t))
        d.sections.append(sec)
    return d


d = mk(('CHƯƠNG 2', ['VÍ DỤ 1: a', 'VÍ DỤ 2: b', 'VÍ DỤ 3: c']),
       ('VÍ DỤ', ['VÍ DỤ 4: d']), ('VÍ DỤ', []),
       ('PHẦN A: CƠ BẢN', ['Câu 1. x', 'Giản đồ trong hình vẽ']))
K.regroup(d)
check('ví dụ liền nhau gộp 1 phần', [len(s.questions) for s in d.sections] == [4, 2],
      [(s.label, len(s.questions)) for s in d.sections])
check('số ví dụ theo nhãn', [q.number for q in d.sections[0].questions] == [1, 2, 3, 4])
check('nhãn ví dụ đã bỏ khỏi đề', d.sections[0].questions[0].text == 'a')
check('phần câu hỏi giữ nhãn', d.sections[1].label == 'PHẦN A: CƠ BẢN')
check('câu hỏi không bị gắn ví dụ', all(q.kind == '' for q in d.sections[1].questions))

d = mk(('PHẦN A: CƠ BẢN', ['VÍ DỤ 5: e', 'VÍ DỤ 6: f', 'Giản đồ…', 'Một khối khí…']))
K.regroup(d)
check('phần lẫn ví dụ + câu → tách đúng thứ tự',
      [(s.label, [q.kind for q in s.questions]) for s in d.sections]
      == [('VÍ DỤ', ['vi_du', 'vi_du']), ('PHẦN A: CƠ BẢN', ['', ''])],
      [(s.label, [q.kind for q in s.questions]) for s in d.sections])

d = mk(('VÍ DỤ MINH HỌA', ['Một vật rơi tự do', 'Câu 1. Không phải ví dụ']))
K.regroup(d)
check('K2: trong phần ví dụ, mục không có nhãn "Câu" là ví dụ',
      d.sections[0].questions[0].kind == 'vi_du')
check('K2: "Câu 1." trong phần ví dụ vẫn là câu',
      any(q.kind == '' for s in d.sections for q in s.questions))

d = mk(('', ['VÍ DỤ 1: a']))
d.sections[0].is_theory = True
K.regroup(d)
check('phần ví dụ không nhãn → "VÍ DỤ", AI được giải', d.sections[0].label == 'VÍ DỤ'
      and not d.sections[0].is_theory)

# ── K4: gộp trang không khử trùng nhầm ví dụ với câu ────────────────
pages = [
    [{'type': 'tu_luan', 'label': 'CHƯƠNG 2', 'questions': [
        {'number': 1, 'text': 'VÍ DỤ 1: Một lượng khí lí tưởng trải qua các quá trình'},
        {'number': 2, 'text': 'VÍ DỤ 2: Cho đồ thị của khí lí tưởng trong hệ V-T'},
        {'number': 3, 'text': 'VÍ DỤ 3: Một lượng khí thực hiện quá trình khép kín'},
        {'number': 4, 'text': 'VÍ DỤ 4: Đồ thị biểu diễn sự biến thiên của thể tích'}]}],
    [{'type': 'dung_sai', 'label': 'VÍ DỤ', 'questions': [
        {'number': 4, 'text': 'VÍ DỤ 4: Đồ thị biểu diễn sự biến thiên của thể tích một khối',
         'sub_items': ['a) x', 'b) y']},
        {'number': 5, 'kind': 'vi_du', 'text': 'So sánh các thông số ở hai đẳng quá trình'}]},
     {'type': 'trac_nghiem_lua_chon', 'label': 'PHẦN A: CƠ BẢN', 'questions': [
         {'number': n, 'text': f'Câu hỏi bài tập số {n} về đồ thị khí lí tưởng'}
         for n in range(1, 6)]}],
]
merged = I._merge_vision_sections(pages, dedupe='last')
ex = [q['number'] for s in merged for q in s['questions'] if q.get('kind') == 'vi_du']
cau = [q['number'] for s in merged for q in s['questions'] if q.get('kind') != 'vi_du']
check('gộp trang: đủ ví dụ 1–5, ví dụ 4 chỉ 1 lần', ex == [1, 2, 3, 4, 5], ex)
check('gộp trang: câu 1–5 không bị khử vì trùng số ví dụ', cau == [1, 2, 3, 4, 5], cau)
check('gộp trang: bản ví dụ 4 dài hơn thắng',
      any(q.get('sub_items') for s in merged for q in s['questions'] if q['number'] == 4
          and q.get('kind') == 'vi_du'))
check('đếm câu bỏ ví dụ', I._section_counts(merged) == [5], I._section_counts(merged))

# ── Bù ví dụ / câu AI làm rơi ───────────────────────────────────────
page = [{'type': 'tu_luan', 'label': 'VÍ DỤ', 'questions': [
    {'number': 4, 'kind': 'vi_du', 'text': 'Đồ thị biểu diễn'}]},
    {'type': 'trac_nghiem_lua_chon', 'label': 'PHẦN A', 'questions': [
        {'number': 1, 'text': 'Giản đồ trong hình vẽ mô tả'}]}]
reg = [{'type': 'khac', 'label': '', 'questions': [
    {'number': 4, 'kind': 'vi_du', 'text': 'Đồ thị biểu diễn sự biến thiên'},
    {'number': 5, 'kind': 'vi_du', 'text': 'So sánh các thông số ở hai đẳng quá trình'},
    {'number': 6, 'kind': 'vi_du', 'text': 'Khi nung nóng một khối khí, sự thay đổi'}]}]
added = I._fill_missing_examples(page, reg)
check('bù ví dụ 5, 6', added == ['5', '6'], added)
check('ví dụ bù đứng sau ví dụ 4, trong phần ví dụ',
      [q['number'] for q in page[0]['questions']] == [4, 5, 6])
check('không chèn ví dụ vào phần câu hỏi', len(page[1]['questions']) == 1)

page = [{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': [
    {'number': n, 'text': f'Câu hỏi số {n} dài đủ để so'} for n in (8, 9, 10, 12)]}]
reg = [{'type': 'khac', 'label': '', 'questions': [
    {'number': 1, 'text': 'Đồ thị đường đẳng nhiệt (dòng lý thuyết)'},
    {'number': 11, 'text': 'Một chất khí lí tưởng được biến đổi theo các quá trình sau'}]}]
added = I._fill_missing_cau(page, reg, {8, 9, 10, 11, 12})
check('bù Câu 11 đúng chỗ', added == ['11'] and
      [q['number'] for q in page[0]['questions']] == [8, 9, 10, 11, 12],
      (added, [q['number'] for q in page[0]['questions']]))
check('dòng "1. …" lý thuyết không bị coi là câu',
      all(q['number'] != 1 for q in page[0]['questions']))
check('không có "Câu N" trong lớp chữ → không bù',
      I._fill_missing_cau(page, reg, set()) == [])

# ── Câu dẫn vắt dòng / không ngắt "Câu 29" khi xuất ─────────────────
check('nối câu dẫn vắt dòng',
      join_wrapped_intro('Sử dụng các thông tin sau cho Câu 28 và\nCâu 29: Đồ thị')
      == 'Sử dụng các thông tin sau cho Câu 28 và Câu 29: Đồ thị')
check('không nối khi dòng mới là câu thật',
      join_wrapped_intro('Đáp số: 5 m.\nCâu 2. Một vật') == 'Đáp số: 5 m.\nCâu 2. Một vật')
t = _format_exam_text('Sử dụng các thông tin sau cho Câu 28 và Câu 29: Đồ thị ở hình bên')
check('xuất Word: "…Câu 28 và Câu 29:" không ngắt dòng', '\n' not in t, repr(t))
t = _format_exam_text('Dữ kiện dùng cho câu 3, Câu 4: hình bên')
check('xuất Word: "câu 3, Câu 4:" không ngắt dòng', '\n' not in t, repr(t))
t = _format_exam_text('Tính vận tốc. Câu 2. Một vật rơi')
check('xuất Word: câu thật dính dòng trước vẫn xuống dòng', '\nCâu 2.' in t.replace('**', ''), repr(t))

# ── Xuất Word: "Ví dụ n." + hình lời dẫn ────────────────────────────
from PIL import Image as PILImage
img_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'uploads', 'images')
os.makedirs(img_dir, exist_ok=True)
fn = '_test_qk_intro.png'
PILImage.new('RGB', (120, 80), 'white').save(os.path.join(img_dir, fn))
try:
    d = Document(title='Thử ví dụ')
    s1 = Section(type='tu_luan', label='VÍ DỤ', images=[Image(filename=fn)])
    s1.questions = [Question(number=1, text='Một lượng khí', kind='vi_du')]
    s2 = Section(type='trac_nghiem_lua_chon', label='PHẦN A')
    s2.questions = [Question(number=1, text='Giản đồ', options=['A. a', 'B. b', 'C. c', 'D. d'])]
    d.sections = [s1, s2]
    out = os.path.join(tempfile.mkdtemp(), 'qk.docx')
    export_word(d, out, show_solutions=False)
    import docx
    D = docx.Document(out)
    texts = [p.text.strip() for p in D.paragraphs]
    check('Word in "Ví dụ 1."', any(t.startswith('Ví dụ 1.') for t in texts), texts[:6])
    check('Word in "Câu 1." cho bài tập', any(t.startswith('Câu 1.') for t in texts))
    i_lab = texts.index('VÍ DỤ')
    has_pic = [bool(p._p.xpath('.//*[local-name()="blip"]')) for p in D.paragraphs]
    i_pic = has_pic.index(True)
    i_vd = next(k for k, t in enumerate(texts) if t.startswith('Ví dụ 1.'))
    check('hình lời dẫn nằm giữa tiêu đề và Ví dụ 1', i_lab < i_pic < i_vd, (i_lab, i_pic, i_vd))
finally:
    try:
        os.remove(os.path.join(img_dir, fn))
    except OSError:
        pass

# ── Bộ đọc thường: "VÍ DỤ n:" là mục ────────────────────────────────
d = Document()
I._build_sections_from_items(d, [
    ('VÍ DỤ 1: Một lượng khí lí tưởng trải qua các quá trình', []),
    ('a. Gọi tên các quá trình', []), ('b. Tìm nhiệt độ cuối', []),
    ('PHẦN TRẮC NGHIỆM', []),
    ('Câu 1. Giản đồ trong hình vẽ mô tả quá trình nào?', []),
    ('A. Đẳng nhiệt.', []), ('B. Đẳng áp.', []), ('C. Đẳng tích.', []), ('D. Chưa biết.', [])])
allq = [q for s in d.sections for q in s.questions]
check('đọc thường: ví dụ là 1 mục kind vi_du', allq and allq[0].kind == 'vi_du'
      and allq[0].number == 1, [(q.kind, q.number, q.text[:20]) for q in allq])
check('đọc thường: ý a, b của ví dụ là sub_items', allq and len(allq[0].sub_items) == 2,
      allq[0].sub_items if allq else None)
check('đọc thường: Câu 1 vẫn là câu', len(allq) == 2 and allq[1].kind == '' and len(allq[1].options) == 4)

# ── Ảnh trang giải nén lười đọc song song (lỗi "unrecognized data stream") ──
buf = io.BytesIO()
PILImage.new('RGB', (1600, 2200), 'white').save(buf, 'PNG')
lazy = PILImage.open(io.BytesIO(buf.getvalue()))
errs = []


def worker():
    try:
        I._pil_to_jpeg_b64(lazy)
        I._page_with_next([lazy, lazy], 0)
    except Exception as e:
        errs.append(repr(e))


ts = [threading.Thread(target=worker) for _ in range(8)]
[t.start() for t in ts]
[t.join() for t in ts]
check('8 luồng cùng đọc 1 ảnh trang không lỗi', not errs, errs[:1])

# ── 02/01/2027: câu khó gắn dấu sao ("Câu 31*.") bị gom vào câu trước; "Bài 4. …" đứng giữa đề bị bỏ sót ──
SAO_CAU = ['Câu 31*. Một thanh', 'Câu 31(*). Một thanh', 'Câu 31*: Một thanh', '*Câu 31. Một thanh', 'Câu 31**. Một thanh', '**Câu 31*.** Một thanh', '31*. Một thanh AB dài 2 m', 'Câu *31. Một thanh',
           'Câu 31★. Một thanh', '(*) Câu 31. Một thanh', 'Câu 31 *. Một thanh', 'Câu 31.* Một thanh', 'Câu 31(*) Một thanh', 'Câu 31 (*): Một thanh', 'Câu 31.(*) Một thanh', 'CÂU 31＊. Một thanh']
sai = [(c, m and (m.group(1), m.group(2))) for c in SAO_CAU for m in [I.match_question(c)] if not m or m.group(1) != '31' or not m.group(2).lstrip('* ').startswith('Một thanh')]
check(f'{len(SAO_CAU)} cách ghi dấu sao ở nhãn câu đều ra câu 31', not sai, sai)
sai = [(c, m and m.groups()) for c, n in (('1.26* Một vật dao động điều hoà', '26'), ('1.26 (*). Một vật dao động điều hoà', '26'), ('Câu 31. Một vật', '31'), ('Câu hỏi 5*. Một vật', '5')) for m in [I.match_question(c)] if not m or m.group(1) != n]
check('số hai tầng có dấu sao; câu thường không đổi', not sai, sai)
check('dấu nhân, chữ in nghiêng của đề không bị coi là dấu sao', I.match_question('Câu 31. *Một thanh in nghiêng* dài').group(2).startswith('*Một') and '5* 3' in K.bo_sao('Lấy 5* 3 = 15'))
check('ví dụ có dấu sao', K.detect('Ví dụ 3*. Một thanh')[:2] == (True, 3) and K.detect('VD 3*: Một')[:2] == (True, 3), K.detect('Ví dụ 3*. Một thanh'))
MD = [('**Câu 31\\*.** Một', '**Câu 31.** Một'), ('**Câu 31**\\*. Một', None), ('**Câu 31.** *Một thanh* dài', '**Câu 31.** *Một thanh* dài'), ('Lấy 31 \\* 2 = 62', 'Lấy 31 \\* 2 = 62')]
sai = [(a, K.bo_sao_md(a)) for a, b in MD if (K.bo_sao_md(a) != b if b else '\\*' in K.bo_sao_md(a))]
check('Markdown của Word: bỏ sao ở nhãn câu, giữ chữ nghiêng và phép nhân', not sai, sai)
LA = ['Bài 4. Một thanh dầm dài L, nặng 50 kg. Nó được giữ nằm ngang', 'Bài 1: Tính moment của lực F.', 'Bài 2. Cho hai lực song song', 'Bài tập 5. Một xe chuyển động thẳng đều với v = 5 m/s', 'Bài 3* (VD). Một vật có m = 2 kg',
      'Bài 12. Ánh sáng là sóng điện từ có bước sóng bao nhiêu?']
KHONG = ['Bài 16. Lực tương tác giữa hai điện tích', 'BÀI 21. MOMENT LỰC. CÂN BẰNG CỦA VẬT RẮN', 'Bài 21. Moment lực. Cân bằng của vật rắn (Tiết 2)', 'Bài 5', 'Bài 7. Sóng ngang. Sóng dọc. Sự truyền năng lượng của sóng cơ',
         'Bài 2. Mô tả dao động điều hoà', 'Bài 18: Điện trường đều (2 tiết)', 'Bài 14. Định luật 1 Newton', 'Bài 9. Chuyển động thẳng biến đổi đều 1']
check('"Bài n. <đề bài>" là một câu', all(K.la_bai_tap(t) for t in LA), [t for t in LA if not K.la_bai_tap(t)])
check('"Bài n. <tên bài học của sách>" không phải là câu', not any(K.la_bai_tap(t) for t in KHONG), [t for t in KHONG if K.la_bai_tap(t)])


def doc_dong(*dong):
    d = Document()
    I._build_sections_from_items(d, [(x, []) for x in dong])
    return [(q.number, len(q.options), q.text[:30]) for s in d.sections for q in s.questions]


PA = ['A. 1 m.', 'B. 2 m.', 'C. 3 m.', 'D. 4 m.']
kq = doc_dong('Câu 30. Một thanh cứng AB dài 7 m.', *PA, 'Câu 31*. Một thanh dài 1 m.', *PA, 'Câu 32*. Một thanh AO.', *PA)
check('đọc lớp chữ: 30, 31*, 32* là ba câu, mỗi câu đủ bốn phương án', [x[:2] for x in kq] == [(30, 4), (31, 4), (32, 4)], kq)
kq = doc_dong('Bài 4. Một thanh dầm dài L, nặng 50 kg có trục quay. Tính lực căng.', 'III. LUYỆN TẬP', 'Câu 1. Moment lực là gì?', *PA)
check('"Bài 4" đứng trước phần trắc nghiệm là một câu riêng', [x[:2] for x in kq] == [(4, 0), (1, 4)], kq)
kq = doc_dong('Câu 29. Một người nâng tấm gỗ hợp với mặt đất một góc', '300. Giá trị của F gần giá trị nào nhất sau đây?', *PA, 'Câu 30. Một vật.', *PA)
check('dòng vắt mở bằng "30⁰." đọc ra "300." không thành Câu 300', [x[:2] for x in kq] == [(29, 4), (30, 4)], kq)
kq = doc_dong('Câu 6. Sóng truyền từ M đến N.', *PA, '11. Một sóng dọc truyền đi theo trục Ox.', *PA, '12. Trong hiện tượng truyền sóng cơ.', *PA)
check('câu trước đã đủ phương án thì số trần mở câu mới', [x[:2] for x in kq] == [(6, 4), (11, 4), (12, 4)], kq)

# ── Ca do người soát độc lập tìm ra (02/01/2027) ──
TEN = ['Từ trường của dòng điện thẳng', 'Từ thông. Cảm ứng điện từ', 'Tính tương đối của chuyển động', 'Hai loại điện tích', 'Ba định luật Newton', 'Đồ thị vận tốc - thời gian', 'Ném ngang', 'Từ trường đều', 'Ôn tập chương 3',
       'Kiểm tra 15 phút', 'Tính chất sóng của ánh sáng', 'Tìm hiểu chuyển động ném', 'Hai lực song song cùng chiều']
LT = ('Vận tốc có tính tương đối.', 'Quỹ đạo cũng có tính tương đối.', 'Câu 1. Chọn phát biểu đúng?', *PA)
sai = [t for t in TEN if K.la_bai_tap('Bài 5. ' + t, sau=LT) or len(doc_dong('Bài 5. ' + t, *LT)) != 1]
check('tên bài không có trong danh mục của sách: không thành câu giả, không nuốt đoạn lý thuyết', not sai, sai)
check('tên dạng toán rồi tới phương pháp: không phải là bài tập', not K.la_bai_tap('Bài toán 1: Viết phương trình dao động', sau=['Phương pháp: tìm A.', 'Câu 1. Một vật']) and not K.la_bai_tap('Bài toán 2. Xác định quãng đường', sau=['Câu 5. Một vật']))
kq = doc_dong('Bài 1. Một vật có khối lượng 2 kg. Tính trọng lượng.', 'Bài 2. Quả bóng được thả rơi tự do từ tầng cao', 'xuống đất mất 3 s. Tính độ cao.', 'Bài 3. Vật chuyển động thẳng đều trên đường ngang',
              'với vận tốc 5 m/s. Tính quãng đường.', 'Bài 4. Nêu định nghĩa moment lực', 'Bài 5. Viết biểu thức quy tắc moment')
check('bài tự luận có dòng đầu ngắn, số liệu nằm ở dòng dưới: vẫn là bài riêng', [x[0] for x in kq] == [1, 2, 3, 4, 5], kq)
kq = doc_dong('Bài 4: Một vật đi trên quỹ đạo giống hình. Độ dịch chuyển và', 'quãng đường vật đi được', '.' * 60, 'Bài 5: Quan hệ giữa độ dịch chuyển và quãng đường', '.' * 60)
check('bài tập có hàng chấm cho học sinh làm ở dưới', [x[0] for x in kq] == [4, 5], kq)
NGAN = ['Tính từ thông qua khung dây.', 'Tính năng lượng liên kết của hạt nhân.', 'Tính cảm ứng từ tại tâm vòng dây.', 'Đổi đơn vị: 36 km/h ra m/s', 'Vẽ các lực tác dụng lên vật.', 'Cho hai lực đồng quy. Tìm hợp lực']
sai = [t for t in NGAN if not K.la_bai_tap('Bài 6. ' + t, sau=['Bài 7. Một vật'])]
check('bài tập một dòng, không có số liệu', not sai, sai)
kq = doc_dong('Bài 1.', 'Một vật có khối lượng 2 kg. Tính trọng lượng.', 'Bài 2:', 'Một vật rơi 3 s. Tính độ cao.')
check('"Bài n." đứng riêng một dòng, đề ở dòng dưới', [(x[0], x[2][:6]) for x in kq] == [(1, 'Một vậ'), (2, 'Một vậ')], kq)


def doc_md(md):
    return [(q.number, q.text) for s in I._parse_markdown_as_document(md, 'x').sections for q in s.questions]


kq = doc_md('**PHẦN IV. TỰ LUẬN**\n\n**Bài 1 (1,5 điểm):** Một vật có khối lượng 2 kg. Tính trọng lượng.\n\n**Bài 2.** Một vật rơi 3 s. Tính độ cao.\n\n**Bài 3.**\n\nMột vật nặng 5 kg. Tính P.\n')
check('tệp Word: "**Bài 1 (1,5 điểm):**", "**Bài 3.**" đứng riêng, không dính dấu **', [x[0] for x in kq] == [1, 2, 3] and not any('*' in x[1] for x in kq) and kq[2][1].startswith('Một vật nặng'), kq)
m = I.match_question('Câu 5 (TH)*. Một vật rơi')
check('dấu sao sau nhãn mức độ không dính vào đề', m and m.group(1) == '5' and m.group(2) == '(TH). Một vật rơi', m and m.groups())
check('tệp Word: "**Câu 5 (TH)\\*.** Một"', K.bo_sao_md('**Câu 5 (TH)\\*.** Một') == '**Câu 5 (TH).** Một', K.bo_sao_md('**Câu 5 (TH)\\*.** Một'))
from tai_lieu.quet_word import _CAU as CAU_W
sai = [(t, t[m.end():] if (m := CAU_W.match(t)) else None) for t in ('*Câu 31. Một vật', '(*) Câu 31. Một vật', 'Câu 31*. Một vật', 'Câu 5 (TH)*. Một vật', 'Câu 31. Một vật')]
check('dựng lại file Word có sẵn: nhận dấu sao đứng trước chữ Câu và sau nhãn mức độ', all(x[1] == 'Một vật' for x in sai), sai)

print(f'\n{ok}/{ok + fail} ĐẠT')
sys.exit(1 if fail else 0)
