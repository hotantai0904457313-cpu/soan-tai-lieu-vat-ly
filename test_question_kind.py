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

print(f'\n{ok}/{ok + fail} ĐẠT')
sys.exit(1 if fail else 0)
