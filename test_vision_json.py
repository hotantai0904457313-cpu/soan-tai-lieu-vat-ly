"""
Nhập đề — bộ đọc JSON, lọc trùng câu, đối chiếu số câu, tự chuyển model.
Offline, 0 tốn API (mẫu trả lời THẬT của model lưu ở test_data/vision_json, lời gọi
AI được giả lập).

Chạy:  python test_vision_json.py

[1] Cứu JSON: Gemini 3.8 chèn chữ rác vào giữa JSON ('..."]} questionnaires"]},{…')
    → vẫn đọc đủ 18 + 4 + 6 câu; JSON lành và LaTeX backslash đơn không đổi kết quả.
[2] Mã \\uXXXX: không còn ra chữ 'M\\u1ed9t' khi phải sửa backslash LaTeX.
[3] Lọc trùng khi ghép trang: 2 câu nằm trong vùng chồng lấn chỉ còn 1 bản; câu cùng
    số nhưng khác nội dung (số câu đếm lại ở phần mới) không bị gộp.
[4] Đối chiếu số câu với lớp chữ PDF.
[5] Danh sách model: 404 / 503-bọc-404 / HTTP 200 "no longer available" → model kế;
    model chết được nhớ; lỗi khác không bị nuốt.
[6] import_with_vision_9router: model đầu lệch số câu / hỏng định dạng → dùng model kế;
    cả hai lệch → giữ bản model đầu + cảnh báo.
"""

import os
import sys
import tempfile
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8')

from core import importer as imp          # noqa: E402
from core import model_chain as mc        # noqa: E402

FIX = 'test_data/vision_json'
PDF28 = 'data/uploads/originals/da6065c9c212479dbc1056d8448229ff.pdf'   # 18 + 4 + 6 câu
SCAN = 'data/uploads/originals/21886883c1b94393b9907940f18bc4b8.pdf'    # 4 trang scan

fails, npass = [], 0


def check(cond, label, detail=''):
    global npass
    if cond:
        npass += 1
        print(f'  PASS  {label}')
    else:
        fails.append(f'{label} — {detail}')
        print(f'  FAIL  {label}  {detail}')


def raw(name):
    with open(os.path.join(FIX, name), encoding='utf-8') as f:
        return f.read()


def counts(data):
    return [len(s.get('questions') or []) for s in (data or {}).get('sections') or []]


# ── 1. Cứu JSON ─────────────────────────────────────────────────────
print('\n[1] Cứu JSON bị chèn chữ rác')
for name in ('hong_chen_rac_1.txt', 'hong_chen_rac_2.txt'):
    r = raw(name)
    check(imp._parse_json_strategies(r) is None, f'{name}: 5 chiến lược cũ đều chịu thua')
    d = imp._extract_and_parse_json(r)
    check(counts(d) == [18, 4, 6], f'{name}: cứu đủ 18 + 4 + 6 câu', str(counts(d)))
    check((d or {}).get('_salvaged') == 0, f'{name}: không mất câu nào', str((d or {}).get('_salvaged')))
    types_ = [s.get('type') for s in (d or {}).get('sections') or []]
    check(types_ == ['trac_nghiem_lua_chon', 'dung_sai', 'tra_loi_ngan'], f'{name}: đúng loại phần', str(types_))
    q1 = d['sections'][0]['questions'][0]
    check(len(q1.get('options') or []) == 4, f'{name}: câu 1 đủ 4 phương án')
    ds = d['sections'][1]['questions'][0]
    check(len(ds.get('sub_items') or []) == 4, f'{name}: câu Đúng–Sai đủ 4 ý')
    check(bool(d['sections'][0].get('label')), f'{name}: giữ được nhãn phần')
for name in ('dung_1.txt', 'dung_2.txt'):
    d = imp._extract_and_parse_json(raw(name))
    check(counts(d) == [18, 4, 6] and '_salvaged' not in d, f'{name}: JSON lành đọc như cũ', str(counts(d)))
# Model viết LaTeX với MỘT dấu \ : \frac \theta \rho \text trùng escape hợp lệ của JSON
# (trước 13/10/2026 ra 'rac{1}{2}' vì _has_latex_damage không phát hiện được gì)
d = imp._extract_and_parse_json(
    '{"sections":[{"type":"tu_luan","questions":[{"number":1,"text":"Dòng 1\\nDòng 2: $\\frac{1}{2}mv^2$, '
    'góc $\\theta$, $\\rho = 1\\text{g}$, $\\omega$, $\\beta$"}]}]}')
t = d['sections'][0]['questions'][0]['text']
check(all(k in t for k in ('\\frac{1}{2}', '\\theta', '\\rho', '\\text{g}', '\\omega', '\\beta')),
      'LaTeX 1 dấu \\ (\\frac \\theta \\rho \\text \\beta) giữ nguyên lệnh', repr(t))
check('Dòng 1\nDòng 2' in t, 'xuống dòng thật \\n vẫn là xuống dòng', repr(t))
check(not imp._has_latex_damage(d), 'không còn ký tự điều khiển trong kết quả')
check(imp._has_latex_damage({'a': ['x\x0cy']}) and not imp._has_latex_damage({'a': ['\\frac']}),
      '_has_latex_damage phát hiện được form feed, không báo nhầm chữ \\frac')
d = imp._extract_and_parse_json(
    '{"sections":[{"type":"tu_luan","questions":[{"number":1,"text":"$\\\\frac{a}{b}$ và $\\\\theta$\\nu = 220 V"}]}]}')
t = d['sections'][0]['questions'][0]['text']
check(t == '$\\frac{a}{b}$ và $\\theta$\nu = 220 V', 'JSON escape đúng chuẩn (\\\\frac) + dòng mới bắt đầu bằng "u" không đổi', repr(t))
check(imp._extract_and_parse_json('xin lỗi, tôi không đọc được ảnh') is None, 'không phải JSON → None')
check(imp._extract_and_parse_json('') is None, 'rỗng → None')
d = imp._extract_and_parse_json('rác đầu {"number":1,"text":"Câu hỏi một hai ba"} rác {"number":2,"text":"Câu hỏi bốn năm sáu"')
check(counts(d) == [1] and d.get('_salvaged') == 1, 'câu bị cụt giữa chừng được đếm là mất', str(d))

# ── 2. Mã \uXXXX ────────────────────────────────────────────────────
print('\n[2] Mã \\uXXXX')
r = '{"sections":[{"type":"khac","questions":[{"number":1,"text":"M\\u1ed9t v\\u1eadt c\\u00f3 $\\omega = 2$"}]}]}'
d = imp._extract_and_parse_json(r)
t = d['sections'][0]['questions'][0]['text']
check(t == 'Một vật có $\\omega = 2$', 'chữ Việt dạng \\uXXXX + LaTeX hỏng → ra đúng chữ', repr(t))
check(imp._repair_latex_backslashes('a\\u1ed9b\\omega') == 'a\\u1ed9b\\\\omega', '_repair giữ \\uXXXX, nhân đôi \\omega')
check(imp._repair_latex_backslashes('\\underline{x}') == '\\\\underline{x}', '\\underline không bị nhầm là \\uXXXX')
check(imp._decode_literal_unicode({'a': ['M\\u1ed9t', 3]}) == {'a': ['Một', 3]}, 'lưới an toàn giải mã chuỗi lồng nhau')
check(imp._decode_literal_unicode('$\\upsilon$ và \\underline{x}') == '$\\upsilon$ và \\underline{x}',
      'lệnh LaTeX bắt đầu bằng \\u không bị đụng')


# ── 3. Lọc trùng khi ghép trang ─────────────────────────────────────
print('\n[3] Lọc trùng khi ghép trang')


def q(n, text, opts=4):
    return {'number': n, 'text': text, 'options': [f'{c}. phương án {c} của câu {n}' for c in 'ABCD'][:opts]}


T = {8: 'Một vật dao động điều hòa với biên độ A và tần số góc omega',
     9: '[IP] Một chất điểm dao động điều hòa có phương trình li độ x',
     10: '[IP] Trong dao động điều hòa, gia tốc a và li độ x liên hệ với nhau',
     11: 'Trong dao động điều hòa, vận tốc biến đổi điều hòa'}
p1 = [{'type': 'trac_nghiem_lua_chon', 'label': 'PHẦN I', 'questions': [q(8, T[8]), q(9, T[9]), q(10, T[10], 2)]}]
p2 = [{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': [
    q(9, T[9].replace('[IP] ', '')), q(10, T[10]), q(11, T[11])]}]
m = imp._merge_vision_sections([p1, p2], dedupe='last')
nums = [x['number'] for x in m[0]['questions']]
check(nums == [8, 9, 10, 11], '2 câu trong vùng chồng lấn chỉ còn 1 bản', str(nums))
check(len(m[0]['questions'][2]['options']) == 4, 'giữ bản dài hơn (câu 10 đủ 4 phương án)')
# số câu đếm lại từ 1: cùng số nhưng khác nội dung, không phải câu cuối → KHÔNG gộp
a = [{'type': 'tra_loi_ngan', 'label': '', 'questions': [
    q(1, 'Một con lắc lò xo có độ cứng k dao động trên mặt phẳng ngang', 0),
    q(2, 'Một sóng cơ lan truyền trên sợi dây đàn hồi rất dài', 0),
    q(3, 'Hạt nhân nguyên tử được cấu tạo từ các nuclôn', 0)]}]
b = [{'type': 'tra_loi_ngan', 'label': '', 'questions': [
    q(2, 'Cường độ dòng điện trong mạch kín tỉ lệ thuận với suất điện động', 0)]}]
m = imp._merge_vision_sections([a, b], dedupe='last')
check([x['number'] for x in m[0]['questions']] == [1, 2, 3, 2], 'cùng số, khác nội dung → không gộp nhầm',
      str([x['number'] for x in m[0]['questions']]))
# hành vi cũ: trùng số với câu CUỐI (câu vắt trang, bản sau là phần đuôi) → vẫn gộp
a = [{'type': 'tu_luan', 'label': '', 'questions': [q(5, 'Một vật rơi tự do từ độ cao h so với mặt đất, lấy g = 10', 0)]}]
b = [{'type': 'tu_luan', 'label': '', 'questions': [q(5, 'tính thời gian rơi.', 0), q(6, 'Một xe chuyển động thẳng đều', 0)]}]
m = imp._merge_vision_sections([a, b], dedupe='last')
check([x['number'] for x in m[0]['questions']] == [5, 6], 'câu vắt trang (trùng số với câu cuối) vẫn gộp như cũ')
check(imp._same_question(q(9, T[9]), q(9, T[9].replace('[IP] ', ''))), 'nhãn [IP] đầu câu không làm lệch so sánh')
check(not imp._same_question(q(1, T[8]), q(1, T[11])), 'hai câu khác nhau → không coi là trùng')

# ── 4. Đối chiếu số câu với lớp chữ ─────────────────────────────────
print('\n[4] Đối chiếu số câu với lớp chữ')
runs = imp._text_layer_question_runs(PDF28)
check(runs == [18, 4, 6], 'đếm lớp chữ đề thật: 18 + 4 + 6', str(runs))
check(imp._text_layer_question_runs(SCAN) is None, 'PDF scan (không lớp chữ) → không đối chiếu')
S = lambda *ns: [{'type': 't', 'questions': [{}] * n} for n in ns]      # noqa: E731
check(imp._counts_match(S(18, 4, 6), [18, 4, 6]), 'khớp')
check(not imp._counts_match(S(18, 5, 6), [18, 4, 6]), 'thừa 1 câu → lệch')
check(not imp._counts_match(S(18, 6, 4), [18, 4, 6]), 'đúng tổng nhưng sai phần → lệch')
check(imp._counts_match(S(22, 6), [18, 4, 6]), 'AI gộp phần khác cách, đúng tổng → coi là khớp')
check(imp._counts_match(S(3, 3), None), 'không có số đối chiếu → không cảnh báo')
check('29' in imp._count_warning(S(18, 5, 6), [18, 4, 6]) and '28' in imp._count_warning(S(18, 5, 6), [18, 4, 6]),
      'câu cảnh báo nêu cả hai con số')

# ── 5. Danh sách model ──────────────────────────────────────────────
print('\n[5] Danh sách model + tự chuyển')
E404 = ('Error code: 503 - {"error": {"message": "[antigravity/gemini-3.7-flash-low] [404]: {\\n \\"error\\": '
        '{\\n \\"code\\": 404,\\n \\"message\\": \\"Requested entity was not found.\\",\\n \\"status\\": '
        '\\"NOT_FOUND\\"\\n }\\n}\\n (reset after 2m)"}}')
GONE = 'Gemini 3.5 Flash is no longer available. Please switch to Gemini 3.7 Flash in the latest version of Antigravity.'
mc._CONFIGURED = ['m/a', 'm/b']
mc.reset()
check(mc.vision_models() == ['m/a', 'm/b'] and mc.primary() == 'm/a', 'thứ tự theo cấu hình')
check(mc.vision_models('auto') == ['m/a', 'm/b'] and mc.vision_models('x/y') == ['x/y'], "'auto' = danh sách; model cụ thể = chỉ model đó")
check(mc.looks_dead(RuntimeError(E404)), 'nhận ra 503 bọc 404 của 9Router')
check(mc.looks_dead(text=GONE), 'nhận ra HTTP 200 "no longer available"')
check(not mc.looks_dead(RuntimeError('429 RESOURCE_EXHAUSTED rate limit')), '429 không phải model chết')
check(not mc.looks_dead(text='{"sections": []}' + ' no longer available' + 'x' * 500), 'văn bản dài có cụm đó → không nhầm')
calls = []


def fake(m):
    calls.append(m)
    if m == 'm/a':
        raise RuntimeError(E404)
    return 'kq-' + m


check(mc.run_chain(fake) == 'kq-m/b' and calls == ['m/a', 'm/b'], 'model đầu 404 → dùng model kế', str(calls))
check(mc.is_dead('m/a') and mc.vision_models() == ['m/b', 'm/a'] and mc.primary() == 'm/b', 'model chết được nhớ, xếp cuối')
calls.clear()
check(mc.run_chain(fake) == 'kq-m/b' and calls == ['m/b'], 'lượt sau không tốn công thử lại model chết', str(calls))
mc.reset()
try:
    mc.run_chain(fake, preferred='m/a')
    check(False, 'model cụ thể bị chết → báo ModelDead')
except mc.ModelDead:
    check(True, 'model cụ thể bị chết → báo ModelDead (không tự đổi model)')
mc.reset()


def boom(m):
    raise ValueError('mất mạng')


try:
    mc.run_chain(boom)
    check(False, 'lỗi khác phải được ném ra')
except ValueError:
    check(not mc.is_dead('m/a'), 'lỗi mạng: ném ra ngay, không đánh dấu model chết')


class Trunc(RuntimeError):
    pass


def trunc(m):
    raise Trunc('nội dung trang: the entry does not exist… not_found …')


try:
    mc.run_chain(trunc, passthrough=(Trunc,))
    check(False, 'passthrough phải ném ra')
except Trunc:
    check(not mc.is_dead('m/a'), 'lỗi mang nội dung trang (passthrough) không bị soi nhầm')

# _call_9router_vision_json với OpenAI giả: model đầu trả HTTP 200 + câu khai tử
import openai                                              # noqa: E402

seen = []


class FakeOpenAI:
    def __init__(self, **kw):
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self._create))

    def _create(self, model=None, **kw):
        seen.append(model)
        text = GONE if model == 'm/a' else '{"sections":[{"type":"khac","questions":[{"number":1,"text":"x"}]}]}'
        msg = types.SimpleNamespace(content=text)
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg, finish_reason='stop')])


_real_openai = openai.OpenAI
openai.OpenAI = FakeOpenAI
try:
    from PIL import Image
    mc.reset()
    out = imp._call_9router_vision_json([Image.new('RGB', (20, 20), 'white')], 'k', 'http://x/v1')
    check(seen == ['m/a', 'm/b'] and '"sections"' in out, 'Nhập đề: model đầu trả câu khai tử → tự gọi model kế', str(seen))
    check(mc.is_dead('m/a'), 'model trả câu khai tử được đánh dấu chết')
    seen.clear()
    mc.reset()
    try:
        imp._call_9router_vision_json([Image.new('RGB', (20, 20), 'white')], 'k', 'http://x/v1', model='m/a')
        check(False, 'chỉ định model chết → ModelDead')
    except mc.ModelDead:
        check(seen == ['m/a'], 'chỉ định model cụ thể → không tự đổi model', str(seen))
finally:
    openai.OpenAI = _real_openai

# ── 6. Luồng Nhập đề: thử model kế khi lệch số câu / hỏng định dạng ──
print('\n[6] import_with_vision_9router (giả lập lời gọi AI)')
_tmp = tempfile.mkdtemp(prefix='vj_')
imp.IMG_DIR = _tmp
_real_call = imp._call_9router_vision_json


def run(script):
    """script: {model: tên mẫu | 'RAC'} cho lượt đọc cả đề; trả (doc, danh sách model đã gọi)."""
    used = []

    def fake_call(page_images, niner_key, niner_url, model=None, max_retries=3, prompt=None):
        used.append((model, len(page_images)))
        name = script[model]
        return 'xin lỗi, không đọc được' if name == 'RAC' else raw(name)

    imp._call_9router_vision_json = fake_call
    mc._CONFIGURED = ['m/a', 'm/b']
    mc.reset()
    try:
        return imp.import_with_vision_9router(PDF28, 'k', 'http://x/v1'), used
    finally:
        imp._call_9router_vision_json = _real_call


def total(doc):
    return [len(s.questions) for s in doc.sections if s.questions]


doc, used = run({'m/a': 'dung_1.txt'})
check(total(doc) == [18, 4, 6] and [u[0] for u in used] == ['m/a'] and not getattr(doc, 'import_warning', ''),
      'model đầu đúng → 1 lượt gọi, không cảnh báo', f'{total(doc)} {used}')
doc, used = run({'m/a': 'lech_so_cau_18_5_6.txt', 'm/b': 'dung_2.txt'})
check(total(doc) == [18, 4, 6] and [u[0] for u in used] == ['m/a', 'm/b'] and not getattr(doc, 'import_warning', ''),
      'model đầu lệch số câu → lấy bản model kế, không cảnh báo', f'{total(doc)} {used}')
doc, used = run({'m/a': 'lech_so_cau_18_5_6.txt', 'm/b': 'lech_so_cau_18_5_6.txt'})
w = getattr(doc, 'import_warning', '') or ''
check(total(doc) == [18, 5, 6] and '29' in w and '28' in w and len(used) == 2,
      'cả hai lệch → giữ bản model đầu + cảnh báo số câu', f'{total(doc)} | {w[:90]}')
doc, used = run({'m/a': 'RAC', 'm/b': 'dung_1.txt'})
check(total(doc) == [18, 4, 6] and [u[0] for u in used] == ['m/a', 'm/b'] and all(u[1] > 1 for u in used),
      'model đầu trả rác → model kế đọc cả đề, KHÔNG phải đọc từng trang', f'{total(doc)} {used}')
doc, used = run({'m/a': 'hong_chen_rac_1.txt'})
check(total(doc) == [18, 4, 6] and len(used) == 1 and not getattr(doc, 'import_warning', ''),
      'JSON bị chèn rác → cứu được ngay, không gọi thêm lượt nào', f'{total(doc)} {used}')

# ── 7. Câu có dấu sao, câu AI gom, "Bài n." bị sót (02/01/2027) ──
print('\n[7] Câu có dấu sao, câu bị gom, "Bài n."')


def gon(secs):
    return [(imp.q_number(x.get('number')), x.get('kind') or '', len(x.get('options') or [])) for s in secs for x in s.get('questions') or []]


PA4 = '["A. 1 m.","B. 2 m.","C. 3 m.","D. 4 m."]'
r = imp._extract_and_parse_json('{"sections":[{"type":"trac_nghiem_lua_chon","label":"I","intro":"","questions":[{"number":30,"text":"Một thanh.","options":' + PA4 + '},{"number":31*,"text":"* Một thanh dài 1 m.","options":' + PA4
                                + '},{"number":"32(*)","text":"Câu 32(*). Một thanh AO.","options":' + PA4 + '}]}]}')['sections']
check(gon(r) == [(30, '', 4), (31, '', 4), (32, '', 4)] and [x['text'] for x in r[0]['questions'][1:]] == ['Một thanh dài 1 m.', 'Một thanh AO.'],
      'AI ghi "number": 31* không có nháy, "32(*)", chép cả nhãn vào đề → vẫn đủ ba câu, đề sạch', str(r)[:300])
r = imp._extract_and_parse_json('{"sections":[{"type":"trac_nghiem_lua_chon","label":"I","intro":"","questions":[{"number":30,"text":"Một thanh cứng AB.","options":["A. 1 m.","B. 2 m.","C. 3 m.","D. 4 m. Câu 31*. Một thanh dài 1 m",'
                                '"A. 6 N.","B. 5 N.","C. 4 N.","D. 3 N.\\nCâu 32*. Một thanh AO.","A. 20 N.","B. 10 N.","C. 15 N.","D. 25 N."]}]}]}')['sections']
check(gon(r) == [(30, '', 4), (31, '', 4), (32, '', 4)], 'AI dồn ba câu làm một → tách lại đủ, mỗi câu bốn phương án', str(gon(r)))
r = imp._extract_and_parse_json('{"sections":[{"type":"trac_nghiem_lua_chon","label":"I","intro":"","questions":[{"number":30,"text":"Dùng dữ liệu cho câu 30 và Câu 31: Một vật rơi. Như Câu 31: Một xe","options":' + PA4 + '}]}]}')['sections']
check(gon(r) == [(30, '', 4)], 'lời nhắc "cho câu 30 và Câu 31: …" không bị tách thành câu', str(gon(r)))
BAI4 = 'Một thanh dầm dài L, nặng 50 kg. Nó được giữ nằm ngang nhờ một sợi dây cáp. Tính lực căng của dây.'
cau_hoi = lambda n: {'number': n, 'text': f'Câu hỏi số {n} về moment lực là gì trong các câu sau đây', 'options': ['A. a', 'B. b'], 'sub_items': [], 'kind': ''}
reg = [{'type': 'khac', 'label': '', 'intro': '', 'questions': [{'number': 4, 'text': BAI4, 'options': [], 'sub_items': [], 'kind': '', 'bai': True}]},
       {'type': 'trac_nghiem_lua_chon', 'label': 'PHẦN I', 'intro': '', 'questions': [cau_hoi(n) for n in range(1, 6)]}]
for ten, dau in (('bị sót hẳn', []), ('nằm trong lời dẫn', 'intro'), ('bị ghi là ví dụ', [{'type': 'tu_luan', 'label': 'VÍ DỤ', 'intro': '', 'questions': [{'number': 4, 'kind': 'vi_du', 'text': BAI4}]}])):
    a = [{'type': 'trac_nghiem_lua_chon', 'label': 'PHẦN I', 'intro': 'Bài 4. ' + BAI4 if dau == 'intro' else '', 'questions': [cau_hoi(n) for n in (1, 2, 3, 5)]}]
    a = (dau if isinstance(dau, list) else []) + a
    imp._fill_missing_bai(a, reg)
    imp._fill_missing_cau(a, reg, {1, 2, 3, 4, 5})
    tat = [x for s in a for x in s['questions']]
    check(sum(x['text'].startswith('Một thanh dầm') for x in tat) == 1 and sum(x['text'].startswith('Câu hỏi số 4') for x in tat) == 1 and not any('Một thanh dầm' in (s.get('intro') or '') for s in a),
          f'"Bài 4" {ten}: thành đúng một câu, không lẫn với "Câu 4"', str(gon(a)))
a = [{'type': 'trac_nghiem_lua_chon', 'label': 'PHẦN I', 'intro': '', 'questions': [cau_hoi(n) for n in (1, 2, 3)]}]
imp._bu_cau_ca_de(a, reg, [5])
check([x[0] for x in gon(a) if x[0]][:5] == [1, 2, 3, 4, 5] or sorted(x[0] for x in gon(a)) == [1, 2, 3, 4, 5], 'đọc cả đề một lượt mà thiếu câu → bù đúng câu thiếu từ lớp chữ', str(gon(a)))

a = [{'type': 'tu_luan', 'label': '', 'intro': '', 'questions': [{'number': 1, 'text': r'Đổi đơn vị: $36\,\mathrm{km/h}$ ra $\mathrm{m/s}$; $54\,\mathrm{km/h}$ ra $\mathrm{m/s}$.', 'options': [], 'sub_items': []},
                                                               {'number': 2, 'text': r'Cho $F_1 = 3\,\mathrm{N}$, $F_2 = 4\,\mathrm{N}$. Tính $F$.', 'options': [], 'sub_items': []}]}]
reg = [{'type': 'khac', 'label': '', 'intro': '', 'questions': [{'number': 1, 'text': 'Đổi đơn vị: 36 km/h ra m/s; 54 km/h ra m/s.', 'options': [], 'sub_items': [], 'bai': True},
                                                               {'number': 2, 'text': 'Cho F1 = 3 N, F2 = 4 N. Tính F.', 'options': [], 'sub_items': [], 'bai': True}]}]
check(imp._fill_missing_bai(a, reg) == [] and len(a[0]['questions']) == 2, 'bài ngắn, toàn công thức mà AI đã đọc đúng: không bị chèn thêm bản thứ hai', str(gon(a)))
a = [{'type': 'ly_thuyet', 'label': 'I. Moment', 'intro': '1. Định nghĩa moment lực.\nBài 1. Một thanh dài 2 m. Tính moment.\n2. Quy tắc moment: tổng moment bằng không.\n3. Ngẫu lực là hệ hai lực song song ngược chiều.', 'questions': []}]
imp._bai_trong_loi_dan(a)
check([x['text'] for s in a for x in s['questions']] == ['Một thanh dài 2 m. Tính moment.'] and 'Quy tắc moment' in a[0]['intro'] and 'Ngẫu lực' in a[0]['intro'], 'bài mẫu nằm giữa lý thuyết: các mục lý thuyết đứng sau nó không bị kéo vào đề', str(a)[:500])
a = [{'type': 'tu_luan', 'label': '', 'intro': 'Bài 4. Một thanh AB dài 2 m, nặng 50 N.\n1. Tính moment của trọng lực.\n2. Tính lực căng dây.', 'questions': []}]
imp._bai_trong_loi_dan(a)
check('Tính lực căng' in a[0]['questions'][0]['text'] and not a[0]['intro'], 'mục con "1. Tính…", "2. Tính…" vẫn thuộc bài', str(a)[:400])
LT5 = 'Vận tốc có tính tương đối. Người đứng yên trên tàu vẫn chuyển động so với sân ga.'
a = [{'type': 'ly_thuyet', 'label': 'Bài 5. Tính tương đối của chuyển động', 'intro': LT5, 'questions': []}, {'type': 'trac_nghiem_lua_chon', 'label': '', 'intro': '', 'questions': [cau_hoi(1)]}]
reg = [{'type': 'khac', 'label': '', 'intro': '', 'questions': [{'number': 5, 'text': 'Tính tương đối của chuyển động ' + LT5, 'options': [], 'sub_items': [], 'kind': '', 'bai': True}, cau_hoi(1)]}]
check(imp._fill_missing_bai(a, reg) == [] and len(a) == 2, 'tên bài học và đoạn lý thuyết AI đã đọc đúng: không chèn lại thành câu', str(a)[:400])

# ── Tổng kết ────────────────────────────────────────────────────────
print(f'\n{"=" * 60}\n{npass} PASS, {len(fails)} FAIL')
for f in fails:
    print('  ✗', f)
sys.exit(1 if fails else 0)
