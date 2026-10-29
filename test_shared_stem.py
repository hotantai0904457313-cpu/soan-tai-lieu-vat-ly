"""
test_shared_stem.py — bộ quy tắc CÂU GHÉP (core/shared_stem.py, Q1–Q6):
"Sử dụng dữ liệu sau để trả lời Câu 3 và Câu 4: …" → đoạn dữ liệu + hình chung
gắn vào câu ĐẦU nhóm, mọi câu trong nhóm cùng group_id; AI giải / nhận xét / xuất
Word-PDF đều kèm đoạn chung đúng 1 lần. Không gọi AI thật.
"""
import copy
import json
import os
import re
import shutil
import sys
import tempfile

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

from PIL import Image as PILImage
from core.document_model import Document, Section, Question, Image
from core.shared_stem import link_shared_stems, context_for, find_intro, parse_numbers, fix_markdown_stems
from core import ai_solver
from core.exporter import export_word, export_pdf
from core.db import get_settings
import docx
import pdfplumber

ok = fail = 0


def check(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print('  PASS', name)
    else:
        fail += 1
        print('  FAIL', name, extra)


def Q(n, t, opts=None, subs=None, imgs=None):
    return Question(number=n, text=t, options=opts or [], sub_items=subs or [],
                    images=[Image(filename=f) for f in (imgs or [])])


# hình thử cho phần xuất file — tự tạo, tự xoá
img_dir = os.path.join(APP, 'data', 'uploads', 'images')
os.makedirs(img_dir, exist_ok=True)
some_png = '_test_shared_stem_tmp.png'
PILImage.new('RGB', (240, 160), 'white').save(os.path.join(img_dir, some_png))
TMP = tempfile.mkdtemp(prefix='stem_')

try:
    print('== số câu / nhận diện')
    check('3 và Câu 4', parse_numbers('3 và Câu 4') == [3, 4])
    check('3-5', parse_numbers('3-5') == [3, 4, 5])
    check('3 đến 5', parse_numbers('3 đến câu 5') == [3, 4, 5])
    check('1, 2, 3', parse_numbers('1, 2, 3') == [1, 2, 3])
    check('không bắt hướng dẫn thí sinh', find_intro('Thí sinh trả lời từ câu 1 đến câu 18.') is None)
    check('không bắt câu thường', find_intro('Một vật rơi tự do cho câu trả lời đúng') is None)
    check('Dữ liệu cho Câu 1-2', find_intro('Dữ liệu cho Câu 1-2. Một thang máy') is not None)
    check('bold', find_intro('Sử dụng dữ liệu sau để trả lời Câu 2 và Câu 3: Đồ thị') is not None)
    check('đồ thị dùng cho', find_intro('Đồ thị sau dùng cho câu 7 và 8') is not None)
    check('vắt dòng', find_intro('Sử dụng dữ liệu sau để trả lời Câu 3 và')[2] is True)

    print('== ca 1: dính đuôi câu trước + hình chung ở câu trước')
    sec = Section(type='trac_nghiem_lua_chon', questions=[
        Q(2, 'Trường hợp nào vận tốc bằng 0? Sử dụng dữ liệu sau để trả lời Câu 3 và Câu 4: Một người chạy bộ trên đường thẳng. Độ dịch chuyển được mô tả trên đồ thị như hình vẽ.',
          ['A. a', 'B. b', 'C. c', 'D. d'], imgs=['graph.png']),
        Q(3, 'Tốc độ trong 3 s đầu là', ['A. 1', 'B. 2', 'C. 3', 'D. 4']),
        Q(4, 'Từ 3 s đến 5 s vật chuyển động thế nào? Sử dụng dữ liệu sau để trả lời Câu 5 và Câu 6: Độ dịch chuyển của vật chuyển động thẳng đều được mô tả trên đồ thị.',
          ['A.', 'B.', 'C.', 'D.'], imgs=['g2.png']),
        Q(5, 'Trong những đoạn nào vật đi theo chiều dương', ['A.', 'B.', 'C.', 'D.']),
        Q(6, 'Vận tốc trung bình là', ['A.', 'B.', 'C.', 'D.']),
        Q(7, 'Một vật ném thẳng đứng như hình bên', ['A.', 'B.', 'C.', 'D.'], imgs=['own7.png']),
    ])
    doc = Document(sections=[sec])
    n = link_shared_stems(doc)
    qs = sec.questions
    check('2 nhóm', n == 2, n)
    check('Câu 2 sạch', qs[0].text == 'Trường hợp nào vận tốc bằng 0?', qs[0].text)
    check('Câu 2 mất hình nhóm', qs[0].images == [])
    ctx, imgs, mem = context_for(sec, qs[2])
    check('Câu 4 có đề chung', 'Một người chạy bộ' in ctx and [m.number for m in mem] == [3, 4], ctx)
    check('hình chung nhóm 3-4', [i.filename for i in imgs] == ['graph.png'])
    ctx6, imgs6, mem6 = context_for(sec, qs[4])
    check('Câu 6 có đề chung', 'thẳng đều' in ctx6 and [m.number for m in mem6] == [5, 6])
    check('hình nhóm 5-6 lấy từ Câu 4', [i.filename for i in imgs6] == ['g2.png'] and qs[2].text.startswith('Từ 3 s'))
    check('Câu 7 giữ hình riêng', [i.filename for i in qs[5].images] == ['own7.png'] and not qs[5].group_id)
    before = json.dumps(doc.to_dict(), sort_keys=True)
    link_shared_stems(doc)
    check('idempotent', json.dumps(doc.to_dict(), sort_keys=True) == before)

    print('== ca 2: lời dẫn của phần')
    sec = Section(type='tra_loi_ngan', label='PHẦN III. Câu trắc nghiệm trả lời ngắn. Thí sinh trả lời từ câu 1 đến câu 6.',
                  intro='Dữ liệu cho Câu 1-2. Một thang máy mang một người từ tầng hầm lên lầu 3.',
                  questions=[Q(i, f'câu {i}') for i in range(1, 7)])
    link_shared_stems(Document(sections=[sec]))
    check('intro sạch', sec.intro == '', sec.intro)
    check('label giữ nguyên', 'Thí sinh trả lời từ câu 1 đến câu 6' in sec.label)
    c, _, m = context_for(sec, sec.questions[1])
    check('Câu 2 có đề thang máy', 'thang máy' in c and len(m) == 2)
    check('Câu 3 không nhóm', not sec.questions[2].group_id)

    print('== ca 3: dính ý d) Đúng-Sai / phương án D')
    sec = Section(type='trac_nghiem_lua_chon', questions=[
        Q(4, 'Câu bốn', ['A. 1', 'B. 2', 'C. 3', 'D. 4 Dùng thông tin sau cho câu 5 và câu 6: Một chất điểm chuyển động với x = 2 + t.']),
        Q(5, 'Tọa độ lúc 2 s', ['A.', 'B.', 'C.', 'D.']), Q(6, 'Vận tốc lúc 2 s', ['A.', 'B.', 'C.', 'D.'])])
    link_shared_stems(Document(sections=[sec]))
    check('phương án D sạch', sec.questions[0].options[3] == 'D. 4', sec.questions[0].options)
    check('Câu 6 có x = 2 + t', 'x = 2 + t' in context_for(sec, sec.questions[2])[0])

    print('== ca 4: câu dẫn vắt dòng sinh "Câu 4" giả')
    sec = Section(type='trac_nghiem_lua_chon', questions=[
        Q(2, 'Câu hai. Sử dụng dữ liệu sau để trả lời Câu 3 và', ['A.', 'B.', 'C.', 'D.']),
        Q(4, 'Một người chạy bộ trên đường thẳng như hình vẽ.', imgs=['run.png']),
        Q(3, 'Tốc độ 3 s đầu', ['A.', 'B.', 'C.', 'D.']),
        Q(4, 'Từ 3 s đến 5 s', ['A.', 'B.', 'C.', 'D.'])])
    link_shared_stems(Document(sections=[sec]))
    nums = [q.number for q in sec.questions]
    check('câu giả bị gộp', nums == [2, 3, 4], nums)
    c, im, m = context_for(sec, sec.questions[2])
    check('đề chung có nội dung câu giả', 'Một người chạy bộ' in c and [i.filename for i in im] == ['run.png'], c)

    print('== ca 5: AI đã tách sẵn shared_context, câu trước còn bản trùng')
    sec = Section(type='tra_loi_ngan', questions=[
        Q(1, 'Câu một. Sử dụng dữ liệu sau để trả lời Câu 2 và Câu 3: Đồ thị v-t như hình.'),
        Q(2, 'Tỉ số a1/a2'), Q(3, 'Quãng đường 0-20 s')])
    sec.questions[1].shared_context = 'Sử dụng dữ liệu sau để trả lời Câu 2 và Câu 3: Đồ thị v-t như hình.'
    link_shared_stems(Document(sections=[sec]))
    check('câu 1 bỏ bản trùng', sec.questions[0].text == 'Câu một.', sec.questions[0].text)
    check('nhóm 2-3', sec.questions[1].group_id and sec.questions[1].group_id == sec.questions[2].group_id)

    print('== ca 6: đoạn dẫn ở đầu đề câu đầu nhóm')
    sec = Section(type='trac_nghiem_lua_chon', questions=[
        Q(1, 'Câu một'),
        Q(2, 'Dùng thông tin sau cho câu 2 và câu 3: Một ô tô tăng tốc từ 4 m/s đến 8 m/s trong 10 s.\nGia tốc của xe là'),
        Q(3, 'Quãng đường xe đi được')])
    link_shared_stems(Document(sections=[sec]))
    check('đề riêng câu 2', sec.questions[1].text == 'Gia tốc của xe là', sec.questions[1].text)
    check('câu 3 có đề chung', '4 m/s' in context_for(sec, sec.questions[2])[0])

    print('== không sửa oan')
    sec = Section(type='trac_nghiem_lua_chon', questions=[
        Q(1, 'Đồ thị nào cho câu trả lời đúng về chuyển động?', ['A.', 'B.', 'C.', 'D.'], imgs=['x.png']),
        Q(2, 'Thông tin trên tàu hoả cho biết vận tốc 60 km/h. Tính quãng đường.')])
    link_shared_stems(Document(sections=[sec]))
    check('không nhóm', not any(q.group_id for q in sec.questions) and sec.questions[0].images)
    sec = Section(type='trac_nghiem_lua_chon', label='PHẦN I',
                  intro='Sử dụng dữ kiện sau để trả lời câu 1 đến câu 18',
                  questions=[Q(i, 'c') for i in range(1, 19)])
    link_shared_stems(Document(sections=[sec]))
    check('không nhóm cả phần', not any(q.group_id for q in sec.questions))

    print('== JSON vòng lặp')
    d2 = Document.from_dict(doc.to_dict())
    check('to/from_dict giữ nhóm', [q.group_id for q in d2.sections[0].questions] == [q.group_id for q in doc.sections[0].questions]
          and d2.sections[0].questions[1].shared_images[0].filename == 'graph.png')

    print('== markdown PDF→Word')
    md = ('**Câu 2.** Quãng đường? (làm tròn) Sử dụng thông tin sau cho câu 3 và câu 4: Một ô tô tăng tốc.\n\n'
          'Sử dụng dữ liệu sau để trả lời Câu 3 và\nCâu 4 : Một người chạy bộ.\n\n**Câu 3.** Tốc độ')
    out = fix_markdown_stems(md)
    print(out)
    check('tách đoạn dẫn khỏi Câu 2', '(làm tròn)\n\nSử dụng thông tin sau cho câu 3' in out)
    check('nối dòng vắt', 'trả lời Câu 3 và Câu 4 : Một người' in out)
    check('markdown idempotent', fix_markdown_stems(out) == out)
    print(f'{ok} PASS, {fail} FAIL')

    print('== ca 7: AI tách sẵn + hình chung bị gắn vào câu trước theo số câu')
    sec = Section(type='trac_nghiem_lua_chon', questions=[
        Q(4, 'Từ 3 s đến 5 s vật chuyển động thế nào?', ['A.', 'B.', 'C.', 'D.'], imgs=['g56.png']),
        Q(5, 'Đoạn nào vật đi theo chiều dương', ['A.', 'B.', 'C.', 'D.']),
        Q(6, 'Vận tốc trung bình', ['A.', 'B.', 'C.', 'D.']),
        Q(7, 'Biển báo bên dưới có ý nghĩa gì?', ['A.', 'B.', 'C.', 'D.'], imgs=['bien.png']),
        Q(8, 'Câu tám'), Q(9, 'Câu chín')])
    sec.questions[1].shared_context = 'Sử dụng dữ liệu sau để trả lời Câu 5 và Câu 6: Độ dịch chuyển được mô tả trên đồ thị như hình vẽ.'
    sec.questions[1]._shared_for = [5, 6]
    sec.questions[4].shared_context = 'Dùng đồ thị sau cho câu 8 và câu 9: đồ thị v-t.'
    link_shared_stems(Document(sections=[sec]))
    c, im, m = context_for(sec, sec.questions[2])
    check('hình g56 về nhóm 5-6', [i.filename for i in im] == ['g56.png'] and not sec.questions[0].images)
    c, im, m = context_for(sec, sec.questions[5])
    check('biển báo giữ ở câu 7', [i.filename for i in sec.questions[3].images] == ['bien.png'] and im == [], im)
    print(f'{ok} PASS, {fail} FAIL')

    print('== ca 8: đề thật — "nào sau đây" + hình nhóm sau dính câu cuối nhóm trước')
    sec = Section(type='trac_nghiem_lua_chon', questions=[
        Q(2, 'Trường hợp nào sau đây vật có thể có tốc độ khác 0 nhưng vận tốc bằng 0?',
          ['A. Vật chuyển động theo quỹ đạo tròn', 'B. b', 'C. c', 'D. d'], imgs=['chayBo.png']),
        Q(3, 'Tốc độ trong 3 s đầu', ['A.', 'B.', 'C.', 'D.']),
        Q(4, 'Từ 3 s đến 5 s vật chuyển động thế nào?', ['A.', 'B.', 'C.', 'D.'], imgs=['ABCDEFG.png']),
        Q(5, 'Đoạn nào chiều dương', ['A.', 'B.', 'C.', 'D.']),
        Q(6, 'Vận tốc trung bình', ['A.', 'B.', 'C.', 'D.'])])
    sec.questions[1].shared_context = 'Sử dụng dữ liệu sau để trả lời Câu 3 và Câu 4: Một người chạy bộ, độ dịch chuyển mô tả trên đồ thị như hình vẽ.'
    sec.questions[1]._shared_for = [3, 4]
    sec.questions[3].shared_context = 'Sử dụng dữ liệu sau để trả lời Câu 5 và Câu 6: Độ dịch chuyển mô tả trên đồ thị như hình vẽ.'
    sec.questions[3]._shared_for = [5, 6]
    link_shared_stems(Document(sections=[sec]))
    check('nhóm 3-4 = đồ thị chạy bộ', [i.filename for i in sec.questions[1].shared_images] == ['chayBo.png'],
          [i.filename for i in sec.questions[1].shared_images])
    check('nhóm 5-6 = đồ thị A..G', [i.filename for i in sec.questions[3].shared_images] == ['ABCDEFG.png'],
          [i.filename for i in sec.questions[3].shared_images])
    check('Câu 2, Câu 4 không còn hình', not sec.questions[0].images and not sec.questions[2].images)


    def make_doc():
        s1 = Section(type='trac_nghiem_lua_chon', label='PHẦN I', questions=[
            Question(number=1, text='Câu một?', options=['A. 1', 'B. 2', 'C. 3', 'D. 4']),
            Question(number=2, text='Câu hai? Sử dụng dữ liệu sau để trả lời Câu 3 và Câu 4: Một ô tô tăng tốc từ 4 m/s đến 8 m/s trong 10 s như đồ thị.',
                     options=['A. 1', 'B. 2', 'C. 3', 'D. 4'], images=[Image(filename=some_png)]),
            Question(number=3, text='Gia tốc của xe là', options=['A. 0,4 m/s2', 'B. 0,8', 'C. 1', 'D. 2']),
            Question(number=4, text='Quãng đường xe đi được là', options=['A. 40 m', 'B. 60 m', 'C. 80 m', 'D. 120 m']),
        ])
        s2 = Section(type='tra_loi_ngan', label='PHẦN III', intro='Dữ liệu cho Câu 1-2. Một vật rơi tự do từ độ cao 45 m, g = 10 m/s2.',
                     questions=[Question(number=1, text='Thời gian rơi (s)?'), Question(number=2, text='Vận tốc chạm đất (m/s)?'),
                                Question(number=3, text='Câu ba độc lập?')])
        d = Document(title='Thu cau ghep', sections=[s1, s2])
        link_shared_stems(d)
        return d

    d = make_doc()
    print('== prompt giải toàn đề')
    p, num_to_id = ai_solver._build_full_prompt(d)
    check('khối dữ liệu chung nhóm 3-4 (CÂU 3, CÂU 4 toàn cục)', '[DỮ LIỆU CHUNG cho CÂU 3, CÂU 4] (có hình)' in p, p)
    check('khối dữ liệu chung phần III (CÂU 5, CÂU 6)', '[DỮ LIỆU CHUNG cho CÂU 5, CÂU 6]' in p)
    check('in 1 lần', p.count('Một ô tô tăng tốc') == 1)
    check('dữ liệu đứng trước [CÂU 3]', p.index('Một ô tô tăng tốc') < p.index('[CÂU 3]'))
    check('Câu 2 không còn dữ liệu nhóm', 'Câu hai?\n' in p or 'Câu hai?' in p.split('[CÂU 2]')[1].split('[DỮ LIỆU')[0])
    q4 = d.sections[0].questions[3]
    p2, _ = ai_solver._build_full_prompt(d, only_ids={q4.id})
    check('giải bù chỉ Câu 4 vẫn có dữ liệu chung', 'Một ô tô tăng tốc' in p2 and '[CÂU 4]' in p2 and '[CÂU 3]' not in p2, p2)

    print('== câu có hình chung → Vision')
    iq = ai_solver.image_questions(d)
    check('Câu 3, 4 đi Vision (hình chung)', [x[0].number for x in iq] == [3, 4] and all(x[2] for x in iq), [x[0].number for x in iq])
    check('Câu 2 không còn hình', d.sections[0].questions[1].images == [])

    print('== nhận xét đề (prompt)')
    captured = {}
    orig = ai_solver._call_9router
    ai_solver._call_9router = lambda prompt, *a, **k: captured.setdefault('p', prompt) or 'ok'
    ai_solver.review_document(d, niner_key='x', model_review='ag/x')
    ai_solver._call_9router = orig
    check('nhận xét có dữ liệu chung', '[Dữ liệu chung cho Câu 3, 4]' in captured.get('p', '') and '[Dữ liệu chung cho Câu 1, 2]' in captured.get('p', ''))

    print('== xuất Word / PDF')
    out = TMP
    wp = os.path.join(out, 'cau_ghep.docx'); pp = os.path.join(out, 'cau_ghep.pdf')
    export_word(d, wp, show_solutions=False, settings=get_settings())
    paras = [p.text for p in docx.Document(wp).paragraphs]
    txt = '\n'.join(paras)
    i_ctx = next((i for i, t in enumerate(paras) if 'Một ô tô tăng tốc' in t), -1)
    i_c3 = next((i for i, t in enumerate(paras) if t.startswith('Câu 3.')), -1)
    check('Word: dữ liệu chung ngay trước Câu 3', 0 <= i_ctx < i_c3 and txt.count('Một ô tô tăng tốc') == 1, (i_ctx, i_c3))
    check('Word: Câu 2 sạch', any(t.startswith('Câu 2.') and 'ô tô' not in t for t in paras))
    check('Word: dữ liệu phần III trước Câu 1', txt.index('Một vật rơi tự do') < txt.index('Câu 1. Thời gian rơi'))
    pics = len(docx.Document(wp).inline_shapes)
    check('Word: hình chung có trong file', pics >= 1, pics)
    export_pdf(d, pp, show_solutions=False, settings=get_settings())
    with pdfplumber.open(pp) as pdf:
        ptxt = '\n'.join(pg.extract_text() or '' for pg in pdf.pages)
    check('PDF: dữ liệu chung 1 lần, trước Câu 3', ptxt.count('tăng tốc') == 1 and ptxt.index('tăng tốc') < ptxt.index('Câu 3.'))

    print('== mini-doc giải 1 câu (câu sau của nhóm, frontend gửi kèm dữ liệu)')
    q4d = d.sections[0].questions[3].to_dict()
    q4d.update(shared_context=d.sections[0].questions[2].shared_context, group_id='')
    mini = Document.from_dict({'sections': [{'type': 'khac', 'questions': [q4d]}]})
    p3, _ = ai_solver._build_full_prompt(mini)
    check('mini-doc có dữ liệu chung', 'Một ô tô tăng tốc' in p3 and '[DỮ LIỆU CHUNG cho CÂU 1]' in p3, p3)
finally:
    try:
        os.remove(os.path.join(img_dir, some_png))
    except OSError:
        pass
    shutil.rmtree(TMP, ignore_errors=True)

print(f'{ok} PASS, {fail} FAIL')
sys.exit(1 if fail else 0)
