# -*- coding: utf-8 -*-
"""Cổng chất lượng PDF→Word (core/page_gate.py + _read_page_checked) — không gọi AI.

Mẫu trong test_data/page_gate/ là câu trả lời THẬT của gemini-3-flash ngày 17/12/2026 (chép
lại lời dặn trước JSON) và lớp chữ thật của trang đề. Thêm kiểu hỏng mới = thêm mẫu ở đây.
"""
import os
import sys
import tempfile
import shutil
from pathlib import Path

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import docx
import fitz
from core import page_gate as G
from core import pdf_to_word as P
from core.latex_normalize import prepare_word_math

D = Path(__file__).parent / 'test_data' / 'page_gate'
ok = bad = 0


def check(name, cond, extra=''):
    global ok, bad
    ok, bad = ok + bool(cond), bad + (not cond)
    print(('  PASS  ' if cond else '  FAIL  ') + name + ('' if cond else f'   ← {extra}'))


print('[1] Lấy đúng phần trả lời của AI')
for f in sorted(D.glob('*gemini*.txt')):
    md, figs = G.page_payload(f.read_text(encoding='utf-8'), P._GEMINI_PROMPT)
    check(f'mẫu thật {f.stem}: đủ chữ, không lẫn lời dặn/JSON',
          len(md) > 700 and not G.page_defects(md) and 'THUẦN' not in md, G.page_defects(md))
J = '{"markdown": "**Câu 1.** $\\\\frac{1}{2}m\\\\omega^2A^2$\\nA. x", "figures": []}'
for name, raw in [
    ('tên file ảnh ở trước', 'input_file_0.png\n' + J),
    ('đường dẫn ảnh ở trước', '![](images/image_0.png)\n\n' + J),
    ('<USER_REQUEST> không đóng thẻ', '<USER_REQUEST>\n' + J),
    ('khối <USER_REQUEST> + thẻ ảnh', '<USER_REQUEST>\n<IMAGE>input_file_0.png</IMAGE>\n</USER_REQUEST>\n' + J),
    ('chép lời dặn không có thẻ', P._GEMINI_PROMPT + '\n' + J),
    ('bọc ```json', '```json\n' + J + '\n```'),
    ('chữ thừa phía sau', J + '\nHope this helps {ok}'),
    ('LaTeX một dấu \\', J.replace('\\\\', '\\')),
]:
    try:
        md = G.page_payload(raw, P._GEMINI_PROMPT)[0]
    except Exception as e:
        md = repr(e)
    check(name, md.startswith('**Câu 1.** $\\frac{1}{2}m\\omega^2A^2$'), md[:80])
check('dòng cuối lời dặn trùng chữ của trang → không cắt nhầm bài',
      'Câu 1' in G.page_payload(J.replace('A. x', 'A. vận tốc của vật cực đại khi'),
                                'Đây là lời dặn dài hơn hai mươi ký tự\nA. vận tốc của vật cực đại khi')[0])
for name, raw in [('JSON hỏng hẳn', '{"markdown": [1,2'), ('chỉ có mẫu "..."', '{"markdown": "...", "figures": []}')]:
    try:
        G.page_payload(raw)
        check(name + ' → báo hỏng, không trả chữ thô', False, 'không ném lỗi')
    except G.MalformedReply:
        check(name + ' → báo hỏng, không trả chữ thô', True)
check('Markdown thuần vẫn nhận', G.page_payload('**Câu 1.** abc')[0] == '**Câu 1.** abc')

print('[2] Nhận ra bản đọc hỏng, không báo oan')
for t in ['W = 1 2 m $\\omega$ 2 $x$ 2 + 1 2 m $v$ 2 .', 'A. 2 $\\pi$ T $\\omega$ = .',
          'B. cos($\\omega$ t+$\\varphi$)', '1 g f =', 'A. v max = A $\\omega$ 2 .',
          'với phương trình x=Acos($\\omega$ t+$\\varphi$)', 'D. 0 v v at. = +',
          'dao động điều hoà ( ) x Acos $\\omega$ t', 'gia tốc –0,5 cm/s 2 .', 'A. từ 0 đến t 3 .']:
    check(f'bẹp: {t}', G.flat_math(t))
for t in ['Sau $4$ chu kỳ biên độ còn $3\\text{cm}$.', 'b) Trong $8$ giây kể từ $t = 0$, vật đi $8$ lần.',
          'Thí sinh trả lời từ câu 1 đến câu 18.', '$\\lambda_1 = 600$ nm và $\\lambda_2 = 700$ nm.',
          'từ câu $1$ đến câu $3$', 'Cho hai lực $F_1$, $F_2$ có độ lớn 12 N và 16 N.',
          'Câu 5. Hai lớp A 2 và B 3 cùng thi.', 'Số vân sáng trên đoạn $MN$ là $8$.']:
    check(f'không oan: {t}', not G.flat_math(t), G.flat_math(t))
for e, w in [('\\pit', 'lệnh lạ'), ('\\frac{1}{2', 'ngoặc'), ('0,5\\text{ }\\mu', 'rỗng'),
             ('W_{đ}', 'có dấu'), ('\\sqrt{}', 'thiếu'), ('x^2^3', 'mũ'), ("P’", 'ký tự lạ')]:
    check(f'công thức hỏng {e}', w in G.span_problem(e), G.span_problem(e))
for e in ['\\frac{1}{2}m\\omega^2A^2\\sin^2(\\omega t)', "V' = 2V''", '25^\\circ\\mathrm{C}',
          '\\left( x \\right) \\Rightarrow y', 'v_0^2 - v^2 = 2ad', '0^\\circ < \\alpha < 90^\\circ']:
    check(f'công thức tốt {e}', not G.span_problem(e), G.span_problem(e))

print('[3] Đối chiếu số liệu với lớp chữ PDF')
text = (D / 'de04_trang1_lopchu.txt').read_text(encoding='utf-8')
md = G.page_payload((D / '1e8a1_1_gemini-3-flash.txt').read_text(encoding='utf-8'), P._GEMINI_PROMPT)[0]
check('AI rơi một số mũ ở Câu 5 (ω²x² → ωx²) → bị bắt',
      [q for q, _ in G.number_gaps(md, text)] == [5], G.number_gaps(md, text))
T = 'Câu 1. Góc 900, g = 10 m/s2.\nCâu 2. B\n'
check('900 = 90° không báo oan', not G.number_gaps('Câu 1. Góc $90^\\circ$, $g = 10\\text{m/s}^2$.\nCâu 2. B', T))
check('AI bỏ dở nửa trang → độ phủ thấp', G.coverage(' '.join(text.split()[:80]), text) < 0.55)

print('[4] Công thức qua Pandoc phải y nguyên từng ký tự')
tmp = Path(tempfile.mkdtemp(prefix='ktm_'))
SPANS = ['$\\frac{1}{2}m\\omega^2A^2\\sin^2(\\omega t)$', '$v_0^2.v^2 = 2ad$', "$V' = 2V''$",
         '$q_1~q_2~q_3$', '$^{A}_{Z}X$', '$15\\%$', '$\\{x|x<3\\}$', '$a--b...c$', '$F_1^2+F_2^2$']
(tmp / 'a.md').write_text('\n\n'.join(f'**Câu {i+1}.** Cho {s} là' for i, s in enumerate(SPANS)), encoding='utf-8')
P._run_pandoc(tmp / 'a.md', tmp / 'a.docx')
txt = '\n'.join(p.text for p in docx.Document(str(tmp / 'a.docx')).paragraphs)
for s in SPANS:
    check(f'Word giữ {s}', s in txt, txt[:0] or [ln for ln in txt.splitlines() if s[1:4] in ln][:1])

(tmp / 'b.md').write_text('**Câu 1.** Ô tô khối lượng $m = 2\\text{ tấn}$ bắt đầu chạy', encoding='utf-8')
P._run_pandoc(tmp / 'b.md', tmp / 'b.docx')
t = docx.Document(str(tmp / 'b.docx')).paragraphs[0].text
check('"2 tấn" không thành "2 tan" (qua cả luồng)', '$m = 2$ tấn' in t, t)

print('[5] Chuẩn hoá công thức')
for a, b in [('cos 16𝜋𝑡', '$\\cos 16\\pi t$'), ('2√3 cm', '$2\\sqrt{3}\\mathrm{cm}$'),('0,6 μm', '$0,6\\mu\\mathrm{m}$'),
             ('$300\\text{ tấn}$', '$300$ tấn'), ('$F = \\mu_tN$', '$F = \\mu_tN$'), ('$\\mu_tmg$', '$\\mu_tmg$'), ('$x_max$', '$x_{max}$'),
             ('• Gãy đàn', '- Gãy đàn'), ('$2m\\omega^2$', '$2m\\omega^2$'),
             ('$0,5\\text{ }\\mu\\text{m}$', '$0,5\\;\\mu\\mathrm{m}$')]:
    r = prepare_word_math(a)
    check(f'{a} → {b}', r == b and prepare_word_math(r) == r, r)

print('[6] Thang đọc trang: hỏng thì đọc lại, hết cách thì báo — không bao giờ lẳng lặng')
pdf = tmp / 'p.pdf'
d = fitz.open()
pg = d.new_page()
pg.insert_text((50, 60), 'Cau 1. x = 3cos(4t)')
d.save(str(pdf)); d.close()
img = P._PageRenderer(pdf, set())(0)
GOOD = '{"markdown": "**Câu 1.** Một vật dao động điều hoà theo phương trình $x = 3\\\\cos(4t)$ cm.", "figures": []}'
BENT = '**Câu 1.** Vật dao động có W = 1 2 m $\\omega$ 2 $x$ 2 .\n\n**A.** v 2 = A $\\omega$ 2 $x$ 2 .'
call0 = P._vision_call


def run(replies, odl=None, key=''):
    seq = list(replies)
    P._vision_call = lambda *a, **k: (seq.pop(0) if len(seq) > 1 else seq[0])
    try:
        return P._read_page_checked(0, img, tmp, pdf, False, 'auto', gemini_api_key=key, odl=odl)
    finally:
        P._vision_call = call0


r = run([GOOD])
check('đọc tốt → nhận, được lưu đệm', r['cache'] and not r['failed'])
r = run(['{"markdown": [', GOOD])
check('JSON hỏng → model kế đọc lại, ra bài đúng', '3\\cos' in r['md'] and not r['failed'], r)
r = run(['{"markdown": ['], odl=lambda: BENT)
check('AI hỏng hết + ODL bẹp → ảnh trang gốc + báo trang hỏng, KHÔNG đưa bản bẹp vào',
      r['failed'] and not r['cache'] and 'fullpage' in r['md'] and '1 2 m' not in r['md'], r)
r = run(['{"markdown": ['], odl=lambda: 'Câu 1. ' + 'Sóng ngang là sóng có phương dao động vuông góc. ' * 3)
check('AI hỏng hết + ODL sạch → dùng ODL nhưng KHÔNG lưu đệm, có ghi chú',
      not r['failed'] and not r['cache'] and r['note'], r)

print('[7] Trang có công thức không giao cho ODL')
d = fitz.open()
for s in ['Song ngang la song co cac phan tu dao dong vuong goc voi phuong truyen.', 'Vat dao dong x = 3cos(4t) cm']:
    d.new_page().insert_text((50, 60), s)
d.save(str(tmp / 'c.pdf')); d.close()
check('trang thuần chữ → ODL; trang có "x = 3cos(4t)" → AI',
      P._classify_pages(tmp / 'c.pdf', [0, 1]) == {1}, P._classify_pages(tmp / 'c.pdf', [0, 1]))

print('[8] Soát file Word vừa dựng')
dd = docx.Document()
for t in ['Câu 3. Đúng $x = 2$.', 'Câu 4. Sai $\\pit$', '{ “markdown”: “Câu 5', 'Câu 6. W = 1 2 m $\\omega$ 2 $x$ 2 .']:
    dd.add_paragraph(t)
dd.save(str(tmp / 's.docx'))
(tmp / 's.md').write_text('x', encoding='utf-8')
rv = P._review_docx(tmp / 's.docx', tmp / 's.md', {2: 'Câu 5 thiếu chữ số 2 so với PDF'})
check('chỉ đích danh từng chỗ', any('Câu 4' in x for x in rv) and any('JSON' in x for x in rv)
      and any('Câu 6' in x for x in rv) and any('Trang 2' in x for x in rv)
      and not any('Câu 3' in x for x in rv), rv)

tb = docx.Document()
tb.add_paragraph('Đáp án'); tb.add_table(1, 2).cell(0, 1).text = '$\\pit$'
tb.save(str(tmp / 't.docx')); (tmp / 't.md').write_text('Đáp án bỏ quên', encoding='utf-8')
rv = P._review_docx(tmp / 't.docx', tmp / 't.md')
check('soát cả công thức trong bảng', any('bảng' in x for x in rv), rv)
check('Word thiếu từ so với bản đọc → báo', any('từ bị mất' in x and 'quên' in x for x in rv), rv)
m = tmp / 'sao.md'
m.write_text('$\\vec{P} = m\\vec{a}$ (*) Chiếu (*) và (**) lên $Ox$ (**) được', encoding='utf-8')
got = docx.Document(str(P._run_pandoc(m, tmp / 'sao.docx'))).paragraphs[0].text
check('dấu (*) (**) trong lời giải không bị nuốt', '(*) Chiếu (*) và (**)' in got, got)
check('chữ rời cách nhau nhiều dấu cách cũng bị bắt',
      'chữ bị tách rời trong từ' in P.page_defects('#   C I C I   C I C I ÔN TẬP'))

fx = P._join_dangling_stems
P._join_dangling_stems = lambda *_: 1 / 0
m.write_text('**Câu 1.** Vật rơi', encoding='utf-8')
P._run_pandoc(m, tmp / 'sao.docx')
P._join_dangling_stems = fx
check('một bước quy tắc lỗi code → hiện lên bảng soát, không im lặng',
      any('câu ghép' in x for x in P._review_docx(tmp / 'sao.docx', m)))
m.write_text('**Câu 1.** Vật&nbsp;&nbsp;rơi', encoding='utf-8')
P._run_pandoc(m, tmp / 'sao.docx')
check('đường thường không bước nào lỗi', not P._review_docx(tmp / 'sao.docx', m))

check('"a.** …" AI rơi dấu mở → vá, không lòi dấu ** ra Word',
      P.balance_bold('a.** Để xe\nCâu **1\n**A.** x') == '**a.** Để xe\nCâu 1\n**A.** x', P.balance_bold('a.** Để xe\nCâu **1'))
from core.page_gate import doc_problems as dp
check('cổng bắt: ** thừa, quảng bá, mũ đơn vị rời, chỉ số ngang hàng',
      all(dp([x]) for x in ('a.** Để xe', '🌐 ipclass.edu.vn', 'g = 10 m/s 2', 'thời gian t 1 và t 2')))
check('không báo oan bảng đáp án', not dp(['PHẦN I. 1.B 2.D 3.C 4.A 5.C 6.D 7.D 8.B 9.A 10.D']),
      dp(['PHẦN I. 1.B 2.D 3.C 4.A 5.C 6.D 7.D 8.B 9.A 10.D']))
from core.figure_rules import is_brand_line as ib
check('dòng chân trang ghép nhiều nhãn là quảng bá; câu hỏi thì không',
      ib('🌐 ipclass.edu.vn | Tài Liệu Ôn Thi Group | IPclass – Luyện thi Vật lí 10, 11, 12 90')
      and not ib('Câu 3. Trang web www.abc.vn | nhóm zalo phát sóng ở tần số 100 MHz'))

print('[9] PDF lưu dấu tiếng Việt kiểu tổ hợp (bộ IPclass)')
import unicodedata
tv = 'Vật chuyển động thẳng đều với vận tốc không đổi, lực cản của chất lưu ngược hướng chuyển động. ' * 6
check('so từ không báo "thiếu chữ" oan', P.coverage(tv, unicodedata.normalize('NFD', tv)) == 1.0)
check('ra Word là chữ dựng sẵn', unicodedata.is_normalized('NFC', P.nfc(unicodedata.normalize('NFD', tv))))
h = tmp / 'h.md'
h.write_text('**A. PHẦN TRẮC NGHIỆM (7,0 ĐIỂM)**\n\nD. 4 s. Câu 11. Một vật rơi tự do', encoding='utf-8')
P._apply_bold_formatting(h)
t = h.read_text(encoding='utf-8')
check('tiêu đề "A. PHẦN TRẮC NGHIỆM" không bị ngắt đôi, "Câu 11." vẫn xuống dòng',
      'A. PHẦN TRẮC NGHIỆM' in t.replace('*', '') and '\n' in t.split('4 s.')[1].split('Câu 11')[0], t)

print('== 20/12/2026: khối $$ nhiều dòng, tên hàm chữ thẳng, cảnh báo "khối $$ rác" oan')
# Nguyên văn AI trả cho trang 71–72 EBOOK IPclass 12 tập 2
hai_pt = ('$$u = U_0\\cos(\\omega t + \\varphi_u) \\quad (3.5.3)$$ '
          '$$i = I_0\\cos(\\omega t + \\varphi_i) \\quad (3.5.4)$$')
check('hai công thức $$ liền nhau trên một dòng KHÔNG phải "khối $$ rác"',
      not G.page_defects(hai_pt) and not dp([hai_pt]), (G.page_defects(hai_pt), dp([hai_pt])))
check('"$$a$$ rồi $x$" cũng không phải rác', not G.page_defects('$$a = b$$ $x$ là li độ'))
for rac in ('$$ $$', 'có dạng $$ 1,5 $$ nhé', '$$$x = 1$$'):
    check(f'vẫn bắt khối rác thật: {rac}', 'khối $$ rác' in G.page_defects(rac), G.page_defects(rac))
aligned = ('có dạng:\n\n$$\\begin{aligned}\n'
           'u &= U_0 \\cos(\\omega t + \\varphi_u) \\quad (3.5.3)\\\\ \n'
           'i &= I_0 \\cos(\\omega t + \\varphi_i) \\quad (3.5.4)\n'
           '\\end{aligned}$$\n\nTrong đó:')
ra = prepare_word_math(aligned)
check('khối aligned nhiều dòng → mỗi phương trình một khối, không chèn $ vào giữa',
      '$$u = U_0 \\cos(\\omega t + \\varphi_u) \\quad (3.5.3)$$' in ra
      and '$$i = I_0 \\cos(\\omega t + \\varphi_i) \\quad (3.5.4)$$' in ra
      and 'aligned' not in ra and '&' not in ra and not dp(ra.split('\n')), ra)
check('chạy lại lần 2 ra y hệt', prepare_word_math(ra) == ra, prepare_word_math(ra))
cases = prepare_word_math('$$x = \\begin{cases}\n1 & t > 0 \\\\\n0 & t \\le 0\n\\end{cases}$$')
check('môi trường cases giữ nguyên, chỉ gom về một dòng',
      '\n' not in cases and '\\begin{cases}' in cases and '&' in cases
      and cases.count('$') == 4, cases)
lech = 'Cho $$a = 1$$ và đoạn văn\ncó dấu tiếng Việt $$\nb = 2\n$$'
check('$$ lệch cặp / ruột là văn xuôi → không gom nhầm chữ vào công thức',
      'và đoạn văn\ncó dấu' in prepare_word_math(lech), prepare_word_math(lech))
check('cổng bắt: dấu $ lọt trong khối $$',
      any('lọt trong khối' in w for _, w, _ in
          dp(['$$\\begin{aligned} u &= $U_0 \\cos(\\omega t)$ \\end{aligned}$$'])))
for vao, muon in ((r'$$\Phi = NBSC\text{os}(\omega t) \quad (3.5.1)$$', r'NBS\cos(\omega t)'),
                  (r'$e = \omega NBS\text{cos}\left(\omega t - \dfrac{\pi}{2}\right)$', r'NBS\cos(\omega t'),
                  (r'$e = 220\sqrt{2}\text{cos}(100\pi t)\text{ V}$', r'\sqrt{2}\cos(100\pi t)'),
                  (r'$x = A\mathrm{Cos}(\omega t)$', r'A\cos(\omega t)'),
                  (r'$\text{tan}\varphi = 1$ và $y = \text{sin}x$', r'\tan\varphi = 1$ và $y = \sin x')):
    r1 = prepare_word_math(vao)
    check(f'tên hàm chữ thẳng → lệnh LaTeX: {muon}', muon in r1 and prepare_word_math(r1) == r1
          and not dp([r1]), r1)
check('đơn vị sau con số không bị đụng', r'\mathrm{V}' in prepare_word_math(r'$U = 220\text{ V}$')
      and r'\cos' not in prepare_word_math(r'$m = 5\text{tan}$'))
check('\\bot (vuông góc) là lệnh quen, không báo oan', not dp([r'$\vec{a} \bot \vec{b}$']), dp([r'$\vec{a} \bot \vec{b}$']))
check('cổng bắt: tên hàm viết sai còn sót',
      any('tên hàm' in w for _, w, _ in dp([r'$\Phi = NBSC\mathrm{os}(\omega t)$'])))

shutil.rmtree(tmp, ignore_errors=True)
print(f'\n{ok} PASS, {bad} FAIL')
sys.exit(1 if bad else 0)
