# -*- coding: utf-8 -*-
"""Nhập đề giữ lại LỜI GIẢI, ĐÁP ÁN có sẵn trong tệp (core/giai_san.py, quy tắc L1–L5). Không gọi AI: tệp Word, PDF dựng tại chỗ, AI là bản giả
chỉ "nhìn" được đúng phần ảnh app gửi cho nó. Mọi đề ở đây tự soạn.
Chạy: python test_giai_san.py
"""
import io
import json
import os
import re
import sys
import tempfile

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
import fitz

from core import giai_san as G
from core import importer
from core.document_model import Document, Image, Question, Section

dat = hong = 0


def ok(ten, dung, them=''):
    global dat, hong
    if dung:
        dat += 1
    else:
        hong += 1
        print('  HỎNG:', ten, str(them)[:600])


def Q(n, text='', options=(), sub=(), giai='', **k):
    return Question(number=n, text=text, options=list(options), sub_items=list(sub), ai_solution=giai, **k)


def S(loai, qs, label='', **k):
    return Section(type=loai, label=label, questions=list(qs), **k)


ABCD = ['A. 1 N.', 'B. 2 N.', 'C. 3 N.', 'D. 4 N.']
Y4 = ['a) Ý một.', 'b) Ý hai.', 'c) Ý ba.', 'd) Ý bốn.']

# ── [1] Nhận nhãn lời giải ─────────────────────────────────────────────
for t, loai in {'Lời giải: Ta có F = ma.': 'manh', '**Lời giải:** Ta có': 'manh', 'Hướng dẫn giải': 'manh', 'Giải chi tiết:': 'manh', 'Hướng dẫn: S-S-S-Đ': 'manh', 'Giải:': 'manh',
                'Đáp án: B': 'dap', 'Đáp án đúng là: C': 'dap', '=> Chọn D': 'dap', 'Đáp án: a) Đ b) S': 'dap', 'Đáp số: 12 N': 'yeu'}.items():
    r = G.nhan(t)
    ok(f'nhãn "{t}"', r and r[0] == loai, r)
for t in ('Lời giải nào sau đây đúng?', 'Chọn phát biểu sai.', 'Đáp án: ……………', 'Đáp án A: đúng vì lực cân bằng', 'Câu 3. Chọn câu đúng.', 'Giải thích vì sao vật rơi?', 'Hướng dẫn học sinh làm thí nghiệm'):
    ok(f'không phải nhãn: "{t}"', G.nhan(t) is None, G.nhan(t))
for t, co in {'……………………': False, '. . . . . .': False, '☐ ☐ ☐ ☐': False, '': False, 'Ta có $F = ma = 10$ N': True, 'Đáp án: B': True}.items():
    ok(f'nội dung thật "{t}"', G.that(t) == co)
for t in ('Trắc nghiệm đúng sai', 'PHẦN ĐÚNG - SAI', 'BÀI TẬP', 'Bài tập trả lời ngắn', 'Câu trắc nghiệm trả lời ngắn', '2. Trắc nghiệm đúng sai', 'Luyện tập', 'VÍ DỤ', 'Câu trắc nghiệm đúng sai (4 điểm)'):
    ok(f'tiêu đề không đánh số "{t}"', G.la_tieu_de(t))
for t in ('Đúng', 'SAI', 'ĐÚNG - SAI - ĐÚNG - SAI', 'Đ S Đ S', 'Trả lời ngắn: 19', 'Vận dụng công thức (1) ta có:', 'a) Đúng, b) Sai, c) Đúng, d) Sai', 'F = MA', 'Các phát biểu sau đúng hay sai?'):
    ok(f'không phải tiêu đề "{t}"', not G.la_tieu_de(t))


# ── [2] Lời giải hết ở đâu ─────────────────────────────────────────────
def chay(*dong):
    m = G.May()
    return [m.buoc(d) for d in dong]


CAU = ('Câu 1. Một vật nặng 2 kg trượt trên sàn nằm ngang.', 'A. 1 N.')
ok('dữ liệu chung cho hai câu sau, kể cả khi bản gốc gõ sai số câu, không bị nuốt vào lời giải',
   chay(*CAU, 'Lời giải: Ta có $F = ma = 2$ N => Chọn B', 'Sử dụng thông tin sau cho Câu 5 và Câu 16: Một vật 40 kg trượt trên sàn.', 'Câu 2. Tốc độ sau 5 s?')[2:] == ['mo', 'phan', 'cau'])
ok('"Dùng thông tin sau cho hai câu kế tiếp"', chay(*CAU, 'Lời giải: Theo định luật II.', 'Dùng thông tin sau cho hai câu kế tiếp: Một khung dây.')[-1] == 'phan')
ok('tiêu đề không đánh số', chay(*CAU, 'Lời giải: Ta có $F = 2$ N.', 'Trắc nghiệm đúng sai', 'Câu 1. Một vật.')[2:] == ['mo', 'phan', 'cau'])
ok('câu không ghi số đứng sau kết luận', chay(*CAU, 'Lời giải: Ta có $F = ma = 2$ N => Chọn B', 'Ba nam châm giống hệt nhau được thả đồng thời từ cùng độ cao.', 'A. 1 s.')[2:] == ['mo', 'phan', ''])
ok('đáp án ghi ĐẦU lời giải: phần giải thích ở dưới vẫn là lời giải', chay(*CAU, 'Hướng dẫn giải', 'Đáp án đúng là: C', 'Khi vật trượt thẳng đều, hợp lực bằng 0.', 'Lực kéo cân bằng lực ma sát.')[2:] == ['mo', 'tiep', 'tiep', 'tiep'])
ok('lưu ý, ý b), công thức sau kết luận vẫn là lời giải',
   chay(*CAU, 'Lời giải: a) Ta có lực ma sát là $F = 2$ N => Đáp số: 2 N', 'b) Gia tốc là $a = 1$', 'Lưu ý: bỏ qua lực cản.', '$v = at$', '- Thay số được 5 m/s.')[2:] == ['mo'] + ['tiep'] * 4)
NHIEU_Y = [*CAU, 'Lời giải: Lực ép là', '$N = mg = 529$ N => Đáp số: 529 N', 'Lực ma sát nghỉ cực đại bằng lực đẩy.', '$F = 108$ N => Đáp số: 108 N', 'Câu 2. Một vật khác.']
m = G.May()
ok('bài nhiều ý: còn câu kết luận ở dưới thì chưa hết lời giải (Ví dụ 2 tệp DINH LUAT III MA SAT từng lộ đáp số ra bản học sinh)',
   [m.buoc(d, 0.0, c) for d, c in zip(NHIEU_Y, G.con_ket_luan(NHIEU_Y))][2:] == ['mo', 'tiep', 'tiep', 'tiep', 'cau'])
ok('nhãn nội bộ cũ [CÂU 16 b] không cắt đôi lời giải', chay(*CAU, 'Lời giải: Ta có lực là $N = 529$ N => Đáp số: 529 N', '[CÂU 16 b]', '$F = 108$ N')[2:] == ['mo', 'tiep', 'tiep'])
ok('dòng vắt "Câu 3 ta có" trong lời giải không mở câu mới', chay(*CAU, 'Lời giải: Dùng kết quả của', 'Câu 3 ta có lực kéo bằng 5 N')[-1] == 'tiep')

# ── [3] Word: cắt lời giải khỏi Markdown ───────────────────────────────
MD = '''PHẦN I. TRẮC NGHIỆM

**Câu 1.** Một vật 2 kg có gia tốc 1 m/s². Lực tác dụng là

A. 1 N. B. 2 N. C. 3 N. D. 4 N.

**Lời giải:** Theo định luật II Newton

$F = ma = 2.1 = 2$ N => Chọn B

Trắc nghiệm đúng sai

**Câu 1.** Xét một vật rơi tự do. Các phát biểu sau đúng hay sai?

a) Gia tốc bằng g.

b) Vận tốc không đổi.

c) Quỹ đạo thẳng.

d) Lực cản rất lớn.

Lời giải: a) Gia tốc rơi tự do là g => Đúng.

b) Vận tốc tăng dần => Sai. c) Phương thẳng đứng => Đúng. d) Bỏ qua lực cản => Sai.

![](media/image1.png){width="1in" height="1in"}**Câu 2.** Hình trên là của câu hai.

![](media/image2.png){width="1in" height="1in"}

Lời giải: Từ hình vẽ ta có

![](media/image3.png){width="1in" height="1in"}

$v = 5$ m/s
'''
de, khoi, cuoi = G.tach_md(MD)
ok('Word: 3 câu, 3 lời giải', [(k['so'], k['co']) for k in khoi] == [(1, True), (1, True), (2, True)], khoi)
ok('Word: đề gửi AI không còn chữ nào của lời giải', not re.search(r'Lời giải|Newton|Chọn B|=>|image3|5\$ m/s', de), de)
ok('Word: đề còn đủ câu, phương án, ý, tiêu đề, hình của đề', all(x in de for x in ('**Câu 1.** Một vật 2 kg', 'D. 4 N.', 'Trắc nghiệm đúng sai', 'd) Lực cản rất lớn.', 'image1.png', '**Câu 2.**', 'image2.png')), de)
_, kh, _ = G.tach_md('**Câu 1.** Một vật nặng 2 kg.\n\nLời giải: Theo định luật II, $F = 2$ N => Chọn B\n\nBa nam châm giống hệt nhau được thả rơi từ cùng độ cao.\n\nLời giải: Rơi như nhau.\n\n**Câu 2.** Một vật.\n\nLời giải: Ta có.')
ok('Word: đoạn không đánh số sau kết luận thì báo Thầy', [bool(k.get('ngo')) for k in kh] == [True, False, False], kh)
ok('Word: lời giải đủ dòng', khoi[0]['giai'].split('\n') == ['Theo định luật II Newton', '$F = ma = 2.1 = 2$ N => Chọn B'] and 'image3' in khoi[2]['giai'], khoi[0]['giai'])
for ten, md in {'không có lời giải': re.sub(r'(?s)\*\*Lời giải.*?(?=Trắc)', '', MD).split('Lời giải:')[0], 'nhãn để trống': '**Câu 1.** Một vật rơi tự do từ độ cao 5 m.\n\nLời giải: ……………………\n\n……………………\n\n**Câu 2.** Một vật khác.\n\nĐáp án:\n',
                'phiếu có ô Đáp số để tự dò': '**Câu 1.** Một vật rơi tự do từ độ cao 5 m. Tính tốc độ.\n\nĐáp số: 10 m/s\n\n**Câu 2.** Một vật khác.\n\nĐáp số: 5 m/s\n'}.items():
    d, k, c = G.tach_md(md)
    ok(f'Word {ten}: đề giữ nguyên từng ký tự', d == md and not any(x.get('co') for x in k) and not c)

# ── [4] Bảng đáp án, lời giải dồn cuối tệp ─────────────────────────────
H = lambda s: [(x, 0.0) for x in s.strip().split('\n')]                                                        # noqa: E731
D = G.doc_cuoi(H('BẢNG ĐÁP ÁN\nPHẦN I.\nCâu 1 2 3 4 5\nĐáp án A B C D A\nPHẦN II.\nCâu 1 2\nĐáp án Đ S S Đ S S Đ Đ\nPHẦN III.\nCâu 1 2\nĐáp án 1,25 400'))
ok('bảng đáp án ba phần', [[x['dap'] for x in d['muc']] for d in D] == [list('ABCDA'), ['ĐSSĐ', 'SSĐĐ'], ['1,25', '400']], D)
ok('1.B 2.C 3.D', [x['dap'] for d in G.doc_cuoi(H('ĐÁP ÁN\n1.B 2.C 3.D 4.A')) for x in d['muc']] == list('BCDA'))
D = G.doc_cuoi(H('HƯỚNG DẪN GIẢI\nCâu 1. Ta có $F = ma = 2$ N. Chọn B.\nCâu 2. Theo đồ thị\nvận tốc tăng đều. Chọn A.'))
S31 = G.doc_cuoi(H('HƯỚNG DẪN GIẢI\nCâu 31*. Ta có $F = ma = 2$ N. Chọn B.\nCâu 32(*). Theo đồ thị\nvận tốc tăng đều. Chọn A.'))
ok('lời giải cuối tệp: câu khó gắn dấu sao vẫn là hai câu', [x['so'] for x in S31[0]['muc']] == [31, 32] and S31[0]['muc'][0]['giai'].endswith('Chọn B.'), S31)
ok('lời giải cuối tệp theo câu', [x['so'] for x in D[0]['muc']] == [1, 2] and 'tăng đều' in D[0]['muc'][1]['giai'], D)


def hai_de(vun=False):
    """Hai đề trong một tệp; vun: AI chia vụn phần trắc nghiệm của đề 1."""
    q = lambda: [Q(i, f'Câu hỏi {i} của đề về chuyển động số {i * 7}', ABCD) for i in range(1, 5)]                # noqa: E731
    a, b = q(), q()
    for x in b:
        x.text = x.text.replace('chuyển động', 'dao động điều hoà')
    ss = ([S('trac_nghiem_lua_chon', a[:2], 'PHẦN I. TRẮC NGHIỆM'), S('trac_nghiem_lua_chon', a[2:], 'PHẦN I. TRẮC NGHIỆM')] if vun else [S('trac_nghiem_lua_chon', a, 'PHẦN I')]) + [S('trac_nghiem_lua_chon', b, 'PHẦN I. TRẮC NGHIỆM')]
    kh = [{'so': x.number, 'de': f'Câu {x.number}. {x.text}', 'vd': False, 'la_ma': 'I'} for x in a + b]
    return Document(title='x', sections=ss), a, b, kh


DAY = [{'de': 1, 'phan': 'I', 'muc': [{'so': i, 'dap': c, 'giai': ''} for i, c in enumerate('ABCD', 1)]}, {'de': 2, 'phan': 'I', 'muc': [{'so': i, 'dap': c, 'giai': ''} for i, c in enumerate('DCBA', 1)]}]
for vun in (False, True):
    doc, a, b, kh = hai_de(vun)
    n, hg = G.ghep_cuoi(doc, DAY, kh)
    ok(f'hai đề một tệp, AI chia vụn={vun}: đáp án về đúng đề', not hg and ''.join(x._dap_san for x in a) == 'ABCD' and ''.join(x._dap_san for x in b) == 'DCBA', (n, hg))
doc, a, b, kh = hai_de(True)
doc.sections.insert(2, S('trac_nghiem_lua_chon', [Q(1, 'Câu lạc AI đọc thừa', ABCD)], 'PHẦN I'))
n, hg = G.ghep_cuoi(doc, DAY)
ok('không có bố cục tệp gốc mà số phần lệch: thà bỏ trống và báo', n == 0 and len(hg) == 8 and not any(hasattr(x, '_dap_san') for x in a + b), (n, hg))
doc = Document(title='x', sections=[S('trac_nghiem_lua_chon', [Q(1, 'Một', ABCD), Q(2, 'Hai', ABCD)], 'PHẦN I'), S('trac_nghiem_lua_chon', [Q(1, 'Ba', ABCD), Q(2, 'Bốn', ABCD)], 'PHẦN II')])
n, hg = G.ghep_cuoi(doc, [{'de': 0, 'phan': '', 'muc': [{'so': 1, 'dap': 'A', 'giai': ''}, {'so': 2, 'dap': 'B', 'giai': ''}]}])
ok('một dãy đáp án hợp cả hai phần: không ghép bừa', n == 0 and hg == ['Câu 1', 'Câu 2'], (n, hg))

# ── [5] Rút đáp án ─────────────────────────────────────────────────────
for t, kq in {'a) Đúng, b) Sai, c) Đúng, d) Sai': 'ĐSĐS', 'a) Lực kéo => Sai. b) $F = 2$ => Đúng c) Ta có ⇒ Đúng. d) Vậy => Sai': 'SĐĐS', 'a) ĐS: Sai (còn lực nâng). b) ĐS: Đúng ($F = 1$). c) ĐS: Đúng. d) ĐS: Sai': 'SĐĐS',
              'a) Sai, vì còn lực cản.\nb) $F = 25$ N => Sai.\nc) $a = 1$ => Đúng.\nd) $s = 2$ => Đúng.': 'SSĐĐ', 'a) Lực kéo là 5 N. b) Lực cản là 2 N. c) => Đúng d) => Sai': '??ĐS', 'a) Đúng. => Sai b) Đúng c) Đúng d) Đúng': '?ĐĐĐ'}.items():
    ok(f'Đúng – Sai từng ý: {t[:40]}', G._tf(t) == kq, G._tf(t))


def dap(loai, q, **k):
    d = Document(title='x', sections=[S(loai, [q], **k)])
    for x, y in k.items():
        setattr(d.sections[0], x, y)
    return G.dien_dap_an(d), q.correct_answer


ok('trắc nghiệm: lấy chữ cái lời giải kết luận', dap('trac_nghiem_lua_chon', Q(1, 'x', ABCD, giai='Ta có … => Chọn C'))[1] == 'C')
ok('trả lời ngắn: lấy đáp số', dap('tra_loi_ngan', Q(1, 'x', giai='$F = 1,8$ N => Đáp số: 1,8 N'))[1] == '1,8')
ok('không kết luận: để trống, không đoán', dap('trac_nghiem_lua_chon', Q(1, 'x', ABCD, giai='Lực ma sát ngược chiều chuyển động.'))[1] == '')
ok('tự luận: không ghi đáp án', dap('tu_luan', Q(1, 'x', giai='=> Đáp số: 5 N'))[1] == '')
q = Q(4, 'x', ABCD, giai='=> Chọn C')
q._dap_san = 'B'
kq, d = dap('trac_nghiem_lua_chon', q)
ok('lời giải và bảng đáp án nói khác nhau: để trống và báo', d == '' and kq['lech'] and 'Câu 4' in kq['lech'][0], kq)

# ── [6] Dọn sau khi AI đọc ─────────────────────────────────────────────
d = Document(title='x', sections=[S('dung_sai', [Q(7, 'Một ô tô.', sub=Y4, giai='a) Đúng, b) Sai, c) Sai, d) Sai')]), S('trac_nghiem_lua_chon', [Q(8, 'Lực ma sát là', ABCD, giai='=> Chọn B'), Q(13, 'Tính quãng đường.', giai='$S = 51$ m => Đáp số: 51 m')], 'Trắc nghiệm lựa chọn'),
                                  S('tra_loi_ngan', [Q(14, 'Tính tốc độ.', giai='=> Đáp số: 5 m/s')], 'Câu trả lời ngắn')])
d._giai = {}
d._giai = {'sot': []}
k = G.chot(d)
ok('câu trả lời ngắn lạc trong phần trắc nghiệm → sang phần trả lời ngắn', [(s.type, [q.number for q in s.questions]) for s in d.sections] == [('dung_sai', [7]), ('trac_nghiem_lua_chon', [8]), ('tra_loi_ngan', [13, 14])]
   and d.sections[2].label == 'Câu trả lời ngắn' and [q.correct_answer for s in d.sections for q in s.questions] == ['ĐSSS', 'B', '51', '5'], [(s.type, s.label, [q.number for q in s.questions]) for s in d.sections])
ok('đếm cho thông báo', k['giai'] == 4 and k['dap'] == 4 and not k['bao'], k)
d = Document(title='x', sections=[S('trac_nghiem_lua_chon', [Q(1, 'Lực ma sát là gì? Lời giải: Là lực cản trở chuyển động.', ABCD), Q(2, 'Câu hai', ABCD[:3] + ['D. 4 N.\nHướng dẫn giải: Ta có $F = 4$ N => Chọn D'])], ''), S('khac', [], 'BẢNG ĐÁP ÁN – ĐỀ SỐ 1')])
d.sections[0].questions[1].images = [Image(filename='ab_p1_fig0.png'), Image(filename='ab_p1_fig1_giai.png')]
G.don_de(d)
q1, q2 = d.sections[0].questions
ok('nhãn "Lời giải" kẹt trong đề, phương án → chuyển ra', q1.text == 'Lực ma sát là gì?' and 'cản trở' in q1.ai_solution and q2.options[3] == 'D. 4 N.' and 'Chọn D' in q2.ai_solution, (q1.text, q2.options))
ok('hình vùng lời giải sang hình lời giải', [i.filename for i in q2.images] == ['ab_p1_fig0.png'] and [i.filename for i in q2.solution_images] == ['ab_p1_fig1_giai.png'])
ok('bảng đáp án AI ghi thành một phần: bỏ khỏi đề', len(d.sections) == 1)
for t, kq in {'$a = 1$ $b = 2$ $c = 3$': '$a = 1$\n$b = 2$\n$c = 3$', 'Ta có $m = 5$ kg =>\nĐúng': 'Ta có $m = 5$ kg => Đúng', r'a = \frac{2s}{t^2} = 0,8$ (m/s$^2$) => Sai': r'$a = \frac{2s}{t^2} = 0,8$ (m/s$^2$) => Sai',
              '[DỮ LIỆU CHUNG cho CÂU a, CÂU b]\n$m = 5$ kg\n[CÂU 16 a]\n$N = 50$ N': '$m = 5$ kg\na)\n$N = 50$ N',
              '**Lời giải:** Ta có $F = 5$ N\n=> Chọn B': 'Ta có $F = 5$ N\n=> Chọn B', 'Lời giải:\nTa có $F = 5$ N': 'Ta có $F = 5$ N',
              'Giá tiền là 5$ mỗi kg': 'Giá tiền là 5$ mỗi kg', 'Lực $F = 5$ N và $m$': 'Lực $F = 5$ N và $m$'}.items():
    ok(f'xuống dòng, vá dấu $: {t[:30]}', G.xuong_dong(t) == kq, repr(G.xuong_dong(t)))
ok('một bước lỗi không làm hỏng cả lượt nhập', G.chot(type('D', (), {'_giai': {'day': 5}, 'sections': None})()).get('bao'))

# ── [7] PDF: dựng tệp, AI giả chỉ thấy phần ảnh được gửi ───────────────
FONT = next(f for f in (r'C:\Windows\Fonts\times.ttf', r'C:\Windows\Fonts\arial.ttf') if os.path.exists(f))


def dung_pdf(duong, cau, co_giai=True, dong_trang=34, dau_trang='Phiếu luyện tập Vật lí'):
    """cau: [(số, [dòng đề], [dòng lời giải])]. Mỗi dòng có một ô màu ở lề trái mang mã (câu, đề hay lời giải, dòng): AI giả đọc bằng các ô ấy."""
    d, n, pg = fitz.open(), 99, None
    for i, (so, de, giai) in enumerate(cau):
        for loai, ds in ((1, de), (2, giai if co_giai else [])):
            for j, t in enumerate(ds):
                if n >= dong_trang:
                    pg, n = d.new_page(width=595, height=842), 0
                    pg.insert_font(fontname='F', fontfile=FONT)
                    pg.insert_text((60, 40), dau_trang, fontname='F', fontsize=10)
                y = 80 + 21 * n
                pg.insert_text((60, y), t, fontname='F', fontsize=12)
                pg.draw_rect(fitz.Rect(20, y - 9, 26, y - 1), color=None, fill=(i / 255, loai * 100 / 255, j / 255))
                n += 1
    d.save(duong)
    d.close()


CHU = ('chiếu lên phương ngang', 'thay giá trị khối lượng', 'viết phương trình cân bằng', 'suy ra gia tốc', 'đổi đơn vị về mét', 'bỏ qua lực cản', 'xét chiều dương hướng lên',
       'lập tỉ số hai vế', 'nhân chéo', 'rút gọn biểu thức', 'so sánh với dữ kiện')         # dòng giống nhau ở đầu mọi trang bị coi là chữ chạy đầu trang


def soan(n, dai=4):
    ra = []
    for i in range(1, n + 1):
        de = [f'Câu {i}. Vật thứ {i} có khối lượng {i} kg trượt trên sàn nằm ngang nhẵn, lực kéo là'] + [f'{c}. {i + k} N.' for k, c in enumerate('ABCD')]
        ra.append((i, de, ['Lời giải: Áp dụng định luật hai cho vật này'] + [f'Bước {j} của bài số {i}: {CHU[(i * 5 + j * 7) % len(CHU)]} rồi {CHU[(i * 3 + j) % len(CHU)]}' for j in range(1, dai if i % 3 else dai * 4)] + [f'=> Chọn {"ABCD"[i % 4]}']))
    return ra


def ai_gia(cau, goi):
    def doc(parts, keys, timeout, *a, **k):
        anh = [p for p in parts if not isinstance(p, str)]
        goi.append((parts[0], [a.size for a in anh]))
        thay = []
        for a in anh:
            a = a.convert('RGB')
            w, h = a.size
            x, truoc = int(23 / 595 * w), None
            for y in range(h):
                r, g, b = a.getpixel((x, y))
                ma = (r, g // 100, b) if g in (100, 200) else None
                if ma and ma != truoc and ma not in thay:
                    thay.append(ma)
                truoc = ma
        qs = []
        for i, loai, j in thay:
            so, de, giai = cau[i]
            if loai == 1:
                if not qs or qs[-1]['number'] != so:
                    qs.append({'number': so, 'text': '', 'options': []})
                if j:
                    qs[-1]['options'].append(de[j])
                else:
                    qs[-1]['text'] = re.sub(r'^Câu \d+\. ', '', de[0])
            elif 'solution' in parts[0]:                   # chỉ chép lời giải khi được dặn
                if not qs or qs[-1]['number'] not in (so, None):
                    qs.append({'number': None, 'text': ''})
                qs[-1]['solution'] = (qs[-1].get('solution', '') + '\n' + re.sub('^Lời giải: ', '', giai[j])).strip()
        return json.dumps({'sections': [{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': qs}] if qs else []}, ensure_ascii=False)
    return doc


with tempfile.TemporaryDirectory(prefix='kiem_giai_san_', ignore_cleanup_errors=True) as TMP:
    importer.IMG_DIR = os.path.join(TMP, 'images')
    os.makedirs(importer.IMG_DIR)
    goc_ai = importer._gemini_json

    def nhap(cau, ten, **k):
        f, goi = os.path.join(TMP, ten), []
        dung_pdf(f, cau, **k)
        importer._gemini_json = ai_gia(cau, goi)
        out = sys.stdout
        try:
            sys.stdout = io.StringIO()
            doc = importer.import_with_vision_9router(f, '', 'http://x', gemini_key='AIzaGIA')
            G.sau_doc(doc)
            kq = G.chot(doc)
        finally:
            sys.stdout = out
            importer._gemini_json = goc_ai
        return f, doc, kq, goi

    for n, ten in ((5, 'ngắn (đọc cả đề một lượt)'), (16, 'dài (đọc từng trang)')):
        cau = soan(n)
        f, doc, kq, goi = nhap(cau, f'de{n}.pdf')
        qs = [q for s in doc.sections for q in s.questions]
        with fitz.open(f) as d:
            so_trang = len(d)
        ok(f'PDF {ten}: {so_trang} trang, đủ câu đúng thứ tự', [q.number for q in qs] == list(range(1, n + 1)), [q.number for q in qs])
        ok(f'PDF {ten}: lời giải vắt trang nối đủ, đúng câu, đúng thứ tự dòng', all(q.ai_solution.split('\n') == [re.sub('^Lời giải: ', '', x) for x in c[2]] for q, c in zip(qs, cau)),
           next(((q.number, q.ai_solution) for q, c in zip(qs, cau) if q.ai_solution.split('\n') != [re.sub('^Lời giải: ', '', x) for x in c[2]]), ''))
        ok(f'PDF {ten}: đề không lẫn lời giải', not any(re.search('Lời giải|Bước|định luật hai|Chọn', q.text + ' '.join(q.options)) for q in qs))
        ok(f'PDF {ten}: đáp án khớp lời giải', [q.correct_answer for q in qs] == ['ABCD'[i % 4] for i in range(1, n + 1)] and kq == {'giai': n, 'dap': n, 'bao': ''}, kq)
        ok(f'PDF {ten}: không tốn hơn một lượt AI mỗi trang', len(goi) <= so_trang, (len(goi), so_trang))

    # AI bỏ sót lời giải: lấy lớp chữ nếu còn đọc được; AI tự giải câu không in lời giải: bỏ
    cau = soan(5)
    f, doc, kq, goi = nhap(cau, 'sot.pdf')
    doc._giai = {'bc': G.quet_pdf(f)}
    qs = doc.sections[-1].questions if len(doc.sections) == 1 else [q for s in doc.sections for q in s.questions]
    qs[1].ai_solution = ''
    G.sau_doc(doc)
    ok('AI bỏ sót lời giải: bù từ lớp chữ và báo', 'Bước 1 của bài số 2' in qs[1].ai_solution and 'Câu 2' in G.chot(doc)['bao'], qs[1].ai_solution)
    cau = soan(5)
    cau[3] = (4, cau[3][1], [])
    f, doc, kq, goi = nhap(cau, 'tu_giai.pdf')
    qs = [q for s in doc.sections for q in s.questions]
    qs[3].ai_solution = 'Theo định luật bảo toàn động lượng, hệ hai vật có tổng động lượng không đổi nên chọn phương án cuối cùng.'
    doc._giai = {'bc': G.quet_pdf(f)}
    G.sau_doc(doc)
    ok('câu tệp không in lời giải mà AI tự giải: bỏ', qs[3].ai_solution == '' and qs[2].ai_solution, qs[3].ai_solution)

    # Đề không có lời giải: lời gọi AI và kết quả y như khi chưa có phần này
    for n in (5, 40):
        cau = soan(n)
        f, doc, kq, goi = nhap(cau, f'khong{n}.pdf', co_giai=False)
        qs = [q for s in doc.sections for q in s.questions]
        ok(f'đề không lời giải {n} câu: không dặn gì thêm về lời giải', goi and all(p in (importer.VISION_JSON_PROMPT, importer._STRIP_HINT + importer.VISION_JSON_PROMPT) for p, _ in goi))
        ok(f'đề không lời giải {n} câu: đủ câu, không có lời giải, đáp án', len(qs) == n and not any(q.ai_solution or q.correct_answer or q.solution_images for q in qs) and kq == {} and not getattr(doc, '_giai', None), (len(qs), kq))
        anh = importer._render_pdf_pages(f)
        ok(f'đề không lời giải {n} câu: ảnh gửi AI như cũ', [s for _, s in goi] == ([[a.size for a in anh]] if len(goi) == 1 else [[importer._page_with_next(anh, i).size] for i in range(len(anh))]), [s for _, s in goi])

    # Nhãn để trống cho học sinh viết: không phải tệp có lời giải
    cau = [(i, de, ['Lời giải: ' + '.' * 60, '.' * 70]) for i, de, _ in soan(5)]
    f, doc, kq, goi = nhap(cau, 'trong.pdf')
    ok('phiếu để trống chỗ làm bài: coi như không có lời giải', kq == {} and 'solution' not in goi[0][0], kq)

    # Phần lời giải dồn cuối tệp: cắt khỏi ảnh gửi AI đọc đề, đáp án ghép về câu
    cau = [(i, de, []) for i, de, _ in soan(5)] + [(99, ['BẢNG ĐÁP ÁN', 'Câu 1 2 3 4 5', 'Đáp án B C D A B'], [])]
    f, doc, kq, goi = nhap(cau, 'cuoi.pdf')
    qs = [q for s in doc.sections for q in s.questions]
    ok('bảng đáp án cuối tệp: vào đúng câu', [q.correct_answer for q in qs] == list('BCDAB'), [(q.number, q.correct_answer) for q in qs])
    ok('bảng đáp án cuối tệp: AI đọc đề không thấy', 99 not in [q.number for q in qs] and not any('ĐÁP ÁN' in (s.label + (s.intro or '')) for s in doc.sections))

    # ── [8] Đường nhập thật của app: Word qua Pandoc, báo số lời giải ────
    import app as A
    import docx
    A.UPLOAD_DIR = os.path.join(TMP, 'uploads')
    os.makedirs(A.UPLOAD_DIR)
    A.get_settings = lambda: {'niner_router_key': '', 'gemini_api_key': 'k', 'claude_api_key': ''}
    A.check_internet = lambda: True
    gui = []

    def ai_word(parts, keys, timeout, *a, **k):
        gui.append(parts if isinstance(parts, str) else parts[0])
        qs = []
        for d in gui[-1].split('\n'):
            d = d.replace('*', '').strip()
            m = re.match(r'Câu (\d+)\. (.+)', d)
            if m:
                qs.append({'number': int(m[1]), 'text': m[2], 'options': []})
            elif re.match(r'[A-D]\. ', d) and qs:
                qs[-1]['options'].append(d)
        return json.dumps({'sections': [{'type': 'trac_nghiem_lua_chon', 'label': 'PHẦN I', 'questions': qs}]}, ensure_ascii=False)

    def gui_word(co):
        w = docx.Document()
        for so, de, giai in soan(6):
            for t in de + (giai if co else []):
                w.add_paragraph(t)
        b = io.BytesIO()
        w.save(b)
        gui.clear()
        importer._gemini_json = ai_word
        out = sys.stdout
        try:
            sys.stdout = io.StringIO()
            return A.app.test_client().post('/api/import', data={'file': (io.BytesIO(b.getvalue()), 'de.docx')}).get_json()
        finally:
            sys.stdout = out
            importer._gemini_json = goc_ai

    if importer.find_pandoc():
        r = gui_word(True)
        qs = [q for s in (r.get('document') or {}).get('sections', []) for q in s['questions']]
        ok('app, Word: 6 câu, 6 lời giải, 6 đáp án', r.get('so_loi_giai') == 6 and r.get('so_dap_an') == 6 and len(qs) == 6, {k: v for k, v in r.items() if k != 'document'})
        ok('app, Word: chữ gửi AI không có lời giải', gui and not re.search('Bước|Áp dụng định luật hai|Chọn [A-D]', gui[0].split(importer.MARKDOWN_JSON_PROMPT[-200:])[-1]))
        ok('app, Word: lời giải đúng câu, giữ nguyên chữ', all(f'Bước 1 của bài số {q["number"]}' in q['ai_solution'] and q['correct_answer'] == 'ABCD'[q['number'] % 4] for q in qs))
        r = gui_word(False)
        ok('app, Word không lời giải: không báo gì thêm', r.get('so_loi_giai') == 0 and r.get('so_dap_an') == 0 and not r.get('import_warning'), {k: v for k, v in r.items() if k != 'document'})
    else:
        ok('máy có Pandoc', False, 'không thấy Pandoc')

js = io.open(os.path.join(APP, 'static', 'app.js'), encoding='utf-8').read()
ok('giao diện báo số lời giải, đáp án lấy được', 'data.so_loi_giai' in js and 'data.so_dap_an' in js)
ok('AI giải cả đề phải hỏi trước khi thay lời giải của tệp', js.index('state.giaiSan?.so') < js.index("fetch('/api/ai/solve/stream'"))

print(f'ĐẠT {dat}, HỎNG {hong}')
sys.exit(1 if hong else 0)
