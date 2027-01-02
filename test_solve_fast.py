"""
test_solve_fast.py — Giải bài song song + tự chuyển khóa khi AI hết lượt (16/10/2026).
Không gọi AI thật: mọi lời gọi được thay bằng hàm giả.

Bảo vệ:
  - chia đề thành phần đều, số [CÂU n] toàn cục giữ nguyên, nhóm câu ghép không bị tách;
  - 9Router hết lượt GIỮA CHỪNG → phần đó + mọi phần còn lại sang khóa Gemini, có notice;
  - câu có hình đi Vision (không nằm trong prompt chữ), Vision hỏng → giải bù bằng chữ;
  - AI bỏ sót câu → giải bù; model chết trả HTTP 200 + câu thông báo → chuyển đường;
  - _call_9router báo ngay khi hết lượt (không chờ thử lại);
  - model_chain: looks_exhausted, cooldown_for, run_chain bỏ model hết lượt;
  - PDF→Word: mọi model 9Router đang hết lượt → đi thẳng khóa Gemini; _hedged.
"""
import os
import re
import sys
import time

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

from core.document_model import Document, Section, Question, Image
from core import ai_solver as A
from core import model_chain as MC

ok = fail = 0


def check(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print('  PASS', name)
    else:
        fail += 1
        print('  FAIL', name, extra)


def make_doc(n1=18, n2=4, n3=6, img_q=(), group=None):
    """Đề 3 phần; img_q = [(phần, số câu)] có hình; group = (phần, [số câu]) câu ghép."""
    secs = []
    for si, (typ, n) in enumerate((('trac_nghiem_lua_chon', n1), ('dung_sai', n2),
                                   ('tra_loi_ngan', n3))):
        qs = []
        for k in range(1, n + 1):
            q = Question(number=k, text=f'Đề P{si + 1} câu {k}',
                         options=['A. 1', 'B. 2', 'C. 3', 'D. 4'] if si == 0 else [])
            if (si, k) in img_q:
                q.images = [Image(filename='x.png')]
            qs.append(q)
        secs.append(Section(type=typ, label=f'PHẦN {si + 1}', questions=qs))
    if group:
        si, nums = group
        for k in nums:
            q = secs[si].questions[k - 1]
            q.group_id = 'g1'
        secs[si].questions[nums[0] - 1].shared_context = 'Dữ liệu chung: một vật rơi.'
    return Document(title='t', sections=secs)


def fake_answer(prompt, skip=()):
    """Trả lời đúng mọi [CÂU n] có trong prompt (trừ skip)."""
    nums = re.findall(r'^\[CÂU (\d+)\]', prompt, re.M)
    return '\n'.join(f'[CÂU {n}] Lời giải câu {n}' for n in nums if int(n) not in skip)


def run(doc, model='ag/test-model', gkey='AIzaTEST', nkey='sk-test', ckey=''):
    evs = list(A._solve_events(doc, model, gkey, ckey, nkey, 'http://x/v1'))
    done = [e for e in evs if e['type'] == 'done']
    return evs, (done[0]['solutions'] if done else None)


# ── giả lập lời gọi AI ─────────────────────────────────────────
CALLS = []


def patch(router=None, gemini=None, vision=None):
    MC.reset()
    CALLS.clear()

    def r(prompt, model, key, url='', **k):
        CALLS.append(('router', model, prompt))
        return (router or fake_answer)(prompt)

    def g(prompt, model, key):
        CALLS.append(('gemini', model, prompt))
        return (gemini or fake_answer)(prompt)

    def v(q, model, nk, nu, gk, scope, ctx, imgs, skip_router=False, claude_key='', notices=None, them=''):
        CALLS.append(('vision', model, q.text, skip_router, them))
        return vision(q) if vision else f'Vision giải {q.text}'

    A._call_9router, A._call_gemini, A._vision_solve_one = r, g, v


orig = (A._call_9router, A._call_gemini, A._vision_solve_one)
try:
    print('== chia phần')
    doc = make_doc()
    ids = [q.id for s in doc.sections for q in s.questions]
    ch = A._make_chunks(doc, ids, 4)
    check('28 câu, 4 luồng → 4 phần × 7', [len(c) for c in ch] == [7, 7, 7, 7], [len(c) for c in ch])
    check('giữ đúng thứ tự, không mất câu', sum(ch, []) == ids)
    check('1 câu → 1 phần', A._make_chunks(doc, ids[:1], 4) == [ids[:1]])
    ch10 = A._make_chunks(doc, ids[:10], 4)
    check('10 câu → 4 phần đều (3,3,2,2)', [len(c) for c in ch10] == [3, 3, 2, 2], [len(c) for c in ch10])
    big = make_doc(n1=60, n2=0, n3=0)
    bids = [q.id for s in big.sections for q in s.questions]
    check('60 câu → 8 phần ≤ 8 câu', len(A._make_chunks(big, bids, 4)) == 8
          and max(map(len, A._make_chunks(big, bids, 4))) <= 8)
    gdoc = make_doc(group=(0, [7, 8, 9]))
    gids = [q.id for s in gdoc.sections for q in s.questions]
    gch = A._make_chunks(gdoc, gids, 4)
    gset = {q.id for q in gdoc.sections[0].questions[6:9]}
    check('nhóm câu ghép 7–9 nằm trọn 1 phần', any(gset <= set(c) for c in gch), [len(c) for c in gch])

    print('== giải song song, số câu toàn cục')
    patch()
    doc = make_doc()
    evs, sols = run(doc)
    want = {q.id: f'Lời giải câu {i + 1}' for i, q in enumerate(q for s in doc.sections for q in s.questions)}
    check('28/28 lời giải, đúng câu (số toàn cục)', sols == want)
    check('4 lượt gọi 9Router', sum(1 for c in CALLS if c[0] == 'router') == 4)
    parts = [e for e in evs if e['type'] == 'partial']
    check('gửi từng phần (partial) về giao diện', len(parts) == 4 and parts[-1]['done'] == 28
          and parts[-1]['total'] == 28)
    check('câu Phần II số 1 = [CÂU 19]', any('[CÂU 19]\nĐề P2 câu 1' in c[2] for c in CALLS))

    print('== 9Router HẾT LƯỢT giữa chừng → khóa Gemini')
    n = [0]

    def router_quota(prompt):
        n[0] += 1
        if n[0] >= 2:
            raise RuntimeError('9Router lỗi 503: {"error":{"message":"All accounts unavailable '
                               '(reset after 2h 30m)"}}')
        return fake_answer(prompt)

    patch(router=router_quota)
    evs, sols = run(make_doc())
    check('vẫn đủ 28/28 lời giải', sols is not None and len(sols) == 28
          and not any('không giải được' in v for v in sols.values()))
    check('phần lỗi được giải lại bằng khóa Gemini', sum(1 for c in CALLS if c[0] == 'gemini') >= 3)
    notes = [e['text'] for e in evs if e['type'] == 'notice']
    check('báo thầy đã tự chuyển (1 lần)', len(notes) == 1 and 'đã hết lượt' in notes[0] and '{' not in notes[0]
          and 'khóa Gemini' in notes[0], notes)
    check('model được nhớ là hết lượt 30 phút (kẹp)', MC.is_dead('ag/test-model')
          and MC._dead['ag/test-model'][1] == MC.QUOTA_TTL_MAX)
    # lượt giải SAU: đi thẳng khóa Gemini, không gọi 9Router
    CALLS.clear()
    evs, sols = run(make_doc())
    check('lượt sau đi thẳng khóa Gemini', CALLS and all(c[0] == 'gemini' for c in CALLS)
          and len(sols) == 28)

    print('== model chết trả HTTP 200 + câu thông báo')
    patch(router=lambda p: 'Gemini 3.8 Flash is no longer available. Please switch to 3.9.')
    evs, sols = run(make_doc())
    check('chuyển khóa Gemini, đủ lời giải', len(sols) == 28 and all('Lời giải' in v for v in sols.values()))

    print('== không có khóa Gemini, 9Router hỏng hết → báo lỗi rõ')
    patch(router=lambda p: (_ for _ in ()).throw(RuntimeError('Không kết nối được 9Router')))
    evs, sols = run(make_doc(), gkey='')
    err = [e for e in evs if e['type'] == 'error']
    check('event error có lý do', sols is None and err and '9Router' in err[0]['text'], evs[-1])

    print('== model Gemini trực tiếp hết hạn mức → 9Router')
    patch(gemini=lambda p: (_ for _ in ()).throw(RuntimeError('429 Resource has been exhausted (quota)')))
    evs, sols = run(make_doc(), model='gemini-3.5-flash')
    check('chuyển sang 9Router, đủ 28', len(sols) == 28 and any(c[0] == 'router' for c in CALLS))

    print('== câu có hình → Vision; Vision hỏng → giải bù bằng chữ')
    patch()
    doc = make_doc(img_q={(0, 3), (2, 2)})
    evs, sols = run(doc)
    text_prompts = '\n'.join(c[2] for c in CALLS if c[0] == 'router')
    check('câu có hình KHÔNG nằm trong prompt chữ', 'Đề P1 câu 3' not in text_prompts
          and 'Đề P3 câu 2' not in text_prompts)
    check('2 câu có hình giải bằng Vision', sum(1 for c in CALLS if c[0] == 'vision') == 2
          and sols[doc.sections[0].questions[2].id] == 'Vision giải Đề P1 câu 3')
    them = {c[2]: c[4] for c in CALLS if c[0] == 'vision'}
    check('câu có hình ở phần trả lời ngắn được dặn đáp số là số thập phân, phần khác thì không',
          'số thập phân' in them['Đề P3 câu 2'] and not them['Đề P1 câu 3'], them)
    check('lời dặn số thập phân chỉ nằm ở phần trả lời ngắn', all(('số thập phân' in p) == ('Đề P3' in p) for p in
          (c[2] for c in CALLS if c[0] == 'router')))
    for cho in ('label', 'intro'):                      # cách làm tròn ghi ở tên phần hoặc lời dẫn: câu chữ, câu hình đều phải biết
        patch(router=lambda p: '\n'.join(f'[CÂU {n}] => Đáp số: $\\frac{{1}}{{3}}$ s' for n in range(1, 29)), vision=lambda q: r'=> Đáp số: $\frac{1}{3}$ s')
        doc = make_doc(img_q={(2, 2)})
        setattr(doc.sections[2], cho, 'PHẦN III. Trả lời ngắn, kết quả làm tròn đến hàng phần mười.')
        evs, sols = run(doc)
        check(f'làm tròn theo {cho} của phần, cả câu có hình', all(sols[q.id].endswith('\\approx 0,3$ s') for q in doc.sections[2].questions)
              and all('hàng phần mười' in c[4] for c in CALLS if c[0] == 'vision') and '0,3' not in sols[doc.sections[0].questions[0].id], sols[doc.sections[2].questions[1].id])
    patch(vision=lambda q: None)
    doc = make_doc(img_q={(0, 3)})
    evs, sols = run(doc)
    check('Vision hỏng → giải bù bằng chữ', sols[doc.sections[0].questions[2].id] == 'Lời giải câu 3')

    print('== AI bỏ sót câu → giải bù')
    first = [True]

    def drop_some(prompt):
        if first[0] and '[CÂU 5]' in prompt:
            first[0] = False
            return fake_answer(prompt, skip={5, 6})
        return fake_answer(prompt)

    patch(router=drop_some)
    evs, sols = run(make_doc())
    check('đủ 28 sau giải bù', len(sols) == 28 and not any('không giải được' in v for v in sols.values()))
    check('có thông báo giải bổ sung', any('bổ sung 2 câu' in e.get('text', '') for e in evs))

    print('== Vision bỏ qua 9Router khi đã chuyển khóa')
    n[0] = 0
    patch(router=router_quota)
    doc = make_doc(img_q={(2, 6)})
    evs, sols = run(doc)
    v_calls = [c for c in CALLS if c[0] == 'vision']
    check('có lời giải câu hình', bool(sols.get(doc.sections[2].questions[5].id)))
finally:
    A._call_9router, A._call_gemini, A._vision_solve_one = orig
    MC.reset()

print('== solve_document (không stream) dùng chung lõi')
patch()
try:
    doc = make_doc(n1=2, n2=0, n3=0)
    sols = A.solve_document(doc, gemini_key='AIza', niner_key='sk', model_theory='ag/m', model_exercise='ag/m')
    check('trả dict lời giải', sols == {doc.sections[0].questions[0].id: 'Lời giải câu 1',
                                         doc.sections[0].questions[1].id: 'Lời giải câu 2'}, sols)
    A._call_9router = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('9Router sập'))
    sols = A.solve_document(doc, gemini_key='', niner_key='sk', model_theory='ag/m', model_exercise='ag/m')
    check('lỗi → {"error": …}', 'error' in sols)
finally:
    A._call_9router, A._call_gemini, A._vision_solve_one = orig
    MC.reset()

print('== _call_9router báo NGAY khi hết lượt (không chờ thử lại)')
import requests


class _R:
    def __init__(self, code, text):
        self.status_code, self.text = code, text


_post = requests.post
try:
    requests.post = lambda *a, **k: _R(503, '{"error":"All accounts unavailable (reset after 45m)"}')
    t = time.time()
    try:
        A._call_9router('x', 'ag/m', 'k')
        raised = False
    except RuntimeError as e:
        raised = 'reset after' in str(e)
    check('ném lỗi có "reset after", < 1 s', raised and time.time() - t < 1, time.time() - t)
finally:
    requests.post = _post

print('== model_chain')
check('looks_exhausted: All accounts unavailable', MC.looks_exhausted('All accounts unavailable'))
check('looks_exhausted: 429 trơn KHÔNG phải hết lượt', not MC.looks_exhausted('429 Too Many Requests'))
check('looks_exhausted: lời giải dài có chữ "quota" không tính',
      not MC.looks_exhausted(text='quota ' * 100))
check('cooldown_for 2h 30m → kẹp 1800', MC.cooldown_for('x (reset after 2h 30m 5s)') == 1800)
check('cooldown_for 3m 10s → 190', MC.cooldown_for('reset after 3m 10s') == 190)
check('cooldown_for 5s → tối thiểu 60', MC.cooldown_for('reset after 5s') == 60)
check('cooldown_for không có → mặc định', MC.cooldown_for('quota exceeded') == MC.QUOTA_TTL_DEFAULT)
MC.reset()
seen = []


def _call(m):
    seen.append(m)
    if m == 'ag/a':
        raise RuntimeError('503 All accounts unavailable (reset after 10m)')
    return 'ok ' + m


MC._CONFIGURED = ['ag/a', 'ag/b']
check('run_chain bỏ model hết lượt, sang model kế', MC.run_chain(_call) == 'ok ag/b')
check('model hết lượt nhớ 10 phút', MC._dead['ag/a'][1] == 600)
check('lần sau model hết lượt xếp cuối', MC.vision_models() == ['ag/b', 'ag/a'])
MC.reset()
try:
    MC.run_chain(lambda m: (_ for _ in ()).throw(RuntimeError('quota exhausted')))
    check('hết lượt cả → ModelDead', False)
except MC.ModelDead:
    check('hết lượt cả → ModelDead', True)
check('404 bọc 503 "reset after" vẫn là CHẾT (10 phút)',
      MC.looks_dead('503 [404]: NOT_FOUND (reset after 2m)'))
MC.reset()

print('== PDF→Word: mọi model 9Router hết lượt → thẳng khóa Gemini; _hedged')
import core.pdf_to_word as P
MC.reset()
for m in MC.configured():
    MC.mark_dead(m, 'test', ttl=600)
seen = []
_one = P._vision_call_one
try:
    P._vision_call_one = lambda model, *a, **k: seen.append(model) or 'markdown'
    P.VISION_HEDGE_AFTER = 0
    out = P._vision_call('auto', b'img', 'p', 'u', 'k', gemini_api_key='AIza')
    check('không gọi 9Router, gọi model Gemini trực tiếp', out == 'markdown' and seen
          and all('/' not in m for m in seen), seen)
finally:
    P._vision_call_one = _one
    P.VISION_HEDGE_AFTER = 40
    MC.reset()

slow = [0]


def _slow():
    slow[0] += 1
    if slow[0] == 1:
        time.sleep(3)
        return 'chậm'
    return 'nhanh'


t = time.time()
check('_hedged: lần 1 chậm → lấy lần 2', P._hedged(_slow, 0.3) == 'nhanh' and time.time() - t < 2)
t = time.time()
_dem = []
MC.mark_router_down('thử')
check('_hedged: đang chạy bằng khóa Gemini trực tiếp → chậm cũng không gửi trùng',
      P._hedged(lambda: (_dem.append(1), time.sleep(0.5), 'xong')[2], 0.1) == 'xong' and len(_dem) == 1, _dem)
MC.reset()
check('_hedged: nhanh thì không gửi thêm', P._hedged(lambda: 'x', 5) == 'x' and time.time() - t < 1)
try:
    P._hedged(lambda: (_ for _ in ()).throw(ValueError('lỗi ngay')), 5)
    check('_hedged: lỗi sớm ném ngay', False)
except ValueError:
    check('_hedged: lỗi sớm ném ngay', True)

print('== PDF→Word: khóa Gemini trực tiếp có thời hạn + hết hạn mức NGÀY thì bỏ qua (20/12/2026)')
# Nguyên văn lỗi thật của khóa miễn phí (20 lượt/ngày/model)
DAY_429 = ('429 You exceeded your current quota, please check your plan and billing details. '
           '* Quota exceeded for metric: generativelanguage.googleapis.com/'
           'generate_content_free_tier_requests, limit: 20, model: gemini-3.6-flash, '
           'description: Generate content requests per day limit exceeded on Free Tier.\n'
           'Please retry in 55m27.80558629s. [violations { quota_id: '
           '"GenerateRequestsPerDayPerProjectPerModel-FreeTier" } , retry_delay { seconds: 3327 } ]')
check('_retry_seconds đọc "55m27.8s"', abs(P._retry_seconds(DAY_429) - 3327.8) < 0.1)
check('_retry_seconds đọc "23.5s"', P._retry_seconds('429 ... Please retry in 23.5s.') == 23.5)
check('_retry_seconds không có → 0', P._retry_seconds('503 high demand') == 0)
check('hết hạn mức NGÀY → nhớ 30 phút (kẹp)', P._direct_quota_cooldown(DAY_429) == MC.QUOTA_TTL_MAX)
check('giới hạn theo PHÚT → vẫn chờ rồi thử lại',
      P._direct_quota_cooldown('429 quota exceeded. Please retry in 23.5s.') == 0)
check('lỗi khác không phải hết hạn mức', P._direct_quota_cooldown('503 high demand') == 0)

import types
calls = []


class _FakeModel:
    def __init__(self, name):
        self.name = name

    def generate_content(self, parts, **kw):
        calls.append((self.name, kw.get('request_options')))
        raise RuntimeError(DAY_429)


_fake = types.ModuleType('google.generativeai')
_fake.configure = lambda **k: None
_fake.GenerativeModel = _FakeModel
import google
_real_mod = sys.modules.get('google.generativeai')
_real_attr = getattr(google, 'generativeai', None)
sys.modules['google.generativeai'] = _fake
google.generativeai = _fake
MC.reset()
try:
    t = time.time()
    try:
        P._vision_call_one('gemini-thu', b'img', 'p', gemini_api_key='AIza', max_retries=2)
        check('hết hạn mức ngày → báo lỗi', False)
    except Exception as e:  # noqa: BLE001
        check('hết hạn mức ngày → báo lỗi NGAY, không ngủ chờ', time.time() - t < 2, time.time() - t)
    check('chỉ gọi 1 lần, có đặt thời hạn', len(calls) == 1
          and calls[0][1] == {'timeout': P.GEMINI_DIRECT_TIMEOUT, 'retry': None}, calls)
    check('model hết hạn mức được nhớ lại', MC.is_dead('gemini-thu'))
    _gdm = P._GEMINI_DIRECT_MODELS
    P._GEMINI_DIRECT_MODELS = ('gemini-thu', 'gemini-con-luot')
    check('trang sau bỏ qua model hết hạn mức', P._direct_models() == ['gemini-con-luot'])
    P._GEMINI_DIRECT_MODELS = _gdm
finally:
    if _real_mod is not None:
        sys.modules['google.generativeai'] = _real_mod
    else:
        sys.modules.pop('google.generativeai', None)
    if _real_attr is not None:
        google.generativeai = _real_attr
    MC.reset()

# ── Nhận xét đề: 9Router bị chặn → khóa Gemini trực tiếp (25/12/2026) ──────────
print('== Nhận xét đề tự chuyển khóa')
_BLOCKED = '9Router lỗi 403: {"error":{"message":"[antigravity/gemini-3-flash] [403]: HTTP 403 (reset after 2m)"}}'
_o9, _og, _oc, _osleep = A._call_9router, A._call_gemini, A._call_claude, A.time.sleep
seen = []


def _r9_blocked(prompt, model, *a, **k):
    seen.append(('router', model))
    raise ValueError(_BLOCKED)


def _gem_ok(prompt, model, key, **k):
    seen.append(('gemini', model, key))
    return 'Câu 2 thiếu dữ kiện.'


try:
    d = make_doc(3, 0, 0)
    MC.reset()
    A._call_9router, A._call_gemini = _r9_blocked, _gem_ok
    nt = []
    out = A.review_document(d, gemini_key='AIza', niner_key='k', notices=nt)
    check('9Router 403 → nhận xét bằng khóa Gemini', out == 'Câu 2 thiếu dữ kiện.', out)
    check('đi 9Router 1 lần rồi khóa Gemini của Thầy',
          [s[0] for s in seen] == ['router', 'gemini'] and seen[-1][2] == 'AIza', seen)
    check('có câu báo đã tự chuyển', len(nt) == 1 and 'khóa Gemini của Thầy' in nt[0], nt)
    # Mọi model 9Router đang bị nhớ là hỏng → lần sau đi thẳng khóa Gemini, không gọi 9Router
    for m in MC.configured():
        MC.mark_dead(m, 'thử')
    seen.clear()
    nt2 = []
    out = A.review_document(d, gemini_key='AIza', niner_key='k', notices=nt2)
    check('lần sau đi thẳng khóa Gemini', [s[0] for s in seen] == ['gemini'] and not nt2, (seen, nt2))
    MC.reset()

    # 9Router còn tốt → không đụng khóa Gemini
    seen.clear()
    A._call_9router = lambda p, m, *a, **k: seen.append(('router', m)) or 'Đề thi không có lỗi rõ ràng.'
    out = A.review_document(d, gemini_key='AIza', niner_key='k')
    check('9Router tốt → vẫn dùng 9Router', out.startswith('Đề thi') and [s[0] for s in seen] == ['router'], seen)

    # Chỉ có khóa Gemini / không có khóa nào / ô Claude chứa khóa 9Router
    seen.clear()
    out = A.review_document(d, gemini_key='AIza')
    check('chỉ có khóa Gemini', out == 'Câu 2 thiếu dữ kiện.' and [s[0] for s in seen] == ['gemini'])
    check('không có khóa', A.review_document(d) == 'Chưa cấu hình API key.')
    A._call_claude = lambda *a, **k: seen.append(('claude',)) or 'x'
    seen.clear()
    A.review_document(d, gemini_key='AIza', claude_key='sk-bxxx')
    check('ô Claude không phải khóa Anthropic → không gọi Claude', ('claude',) not in seen, seen)

    # Mọi đường đều hỏng → báo "Lỗi:" (giao diện tô kiểu lỗi)
    A._call_9router = _r9_blocked

    def _gem_429(*a, **k):
        raise RuntimeError(DAY_429)
    A._call_gemini = _gem_429
    out = A.review_document(d, gemini_key='AIza', niner_key='k')
    check('mọi đường hỏng → "Lỗi: … thử lại sau"', out.startswith('Lỗi:') and 'thử lại sau' in out, out[:120])
    A._call_gemini = _og

    # Khóa trực tiếp: model quá tải 503 → thử model kế của cùng khóa
    used = []

    class _M503:
        def __init__(self, name, **k):
            self.name = name

        def generate_content(self, *a, **k):
            used.append(self.name)
            if self.name == 'gemini-ban':
                raise RuntimeError('503 This model is currently experiencing high demand.')
            return types.SimpleNamespace(text=' xong ')
    _fake.GenerativeModel = _M503
    _rm, _ra = sys.modules.get('google.generativeai'), getattr(google, 'generativeai', None)
    sys.modules['google.generativeai'] = _fake
    google.generativeai = _fake
    A.time.sleep = lambda s: None
    _gms, A.GEMINI_MODELS = A.GEMINI_MODELS, ['gemini-ban', 'gemini-ranh']
    try:
        r = A._call_gemini('p', 'gemini-ban', 'AIza')
    finally:
        A.time.sleep, A.GEMINI_MODELS = _osleep, _gms
        if _rm is not None:
            sys.modules['google.generativeai'] = _rm
        else:
            sys.modules.pop('google.generativeai', None)
        if _ra is not None:
            google.generativeai = _ra
    check('Gemini 503 → thử lại một lần rồi sang model kế', r == 'xong'
          and used == ['gemini-ban'] * 2 + ['gemini-ranh'], used)
finally:
    A._call_9router, A._call_gemini, A._call_claude = _o9, _og, _oc
    MC.reset()

# ── Khóa Claude trực tiếp: câu có hình + model mới có khối suy nghĩ (25/12/2026) ──
print('== Khóa Claude trực tiếp')
import tempfile
import anthropic
import config as C
from PIL import Image as PI

_NS = types.SimpleNamespace
_oa, _ud = anthropic.Anthropic, C.UPLOAD_DIR
sent = []


class _FakeClaude:
    def __init__(self, api_key=None, **k):
        self.messages = self

    def stream(self, **k):
        sent.append(k)
        return self

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get_final_message(self):
        return _NS(stop_reason='end_turn', usage=_NS(input_tokens=1, output_tokens=1),
                   content=[_NS(type='thinking', thinking=''), _NS(type='text', text='[CÂU 1]\nChọn B')])


_tmp = tempfile.mkdtemp(prefix='test_solve_fast_')
try:
    os.makedirs(os.path.join(_tmp, 'images'))
    PI.new('RGB', (40, 30), 'white').save(os.path.join(_tmp, 'images', 'x.png'))
    C.UPLOAD_DIR = _tmp
    anthropic.Anthropic = _FakeClaude
    check('_call_claude bỏ qua khối suy nghĩ, lấy đúng phần chữ',
          A._call_claude('p', 'claude-x', 'sk-ant-x') == '[CÂU 1]\nChọn B')
    check('chừa đủ chỗ cho phần suy nghĩ', sent[-1]['max_tokens'] >= 16000, sent[-1]['max_tokens'])
    check('lời dặn hệ thống được lưu đệm', sent[-1]['system'][0]['cache_control'] == {'type': 'ephemeral'}
          and sent[-1]['system'][0]['text'] == A.SYSTEM_PROMPT)
    try:
        A.claude_text(_NS(stop_reason='refusal', content=[]))
        check('Claude từ chối → báo lỗi rõ', False)
    except RuntimeError as e:
        check('Claude từ chối → báo lỗi rõ', 'từ chối' in str(e))
    q = make_doc(1, 0, 0, img_q={(0, 1)}).sections[0].questions[0]

    def _n_img(k):
        c = k['messages'][0]['content']
        return sum(1 for b in c if b['type'] == 'image') if isinstance(c, list) else 0

    sent.clear()
    out = A._vision_solve_one(q, 'claude-sonnet-thu', claude_key='sk-ant-x')
    check('chọn model Claude → câu có hình gửi KÈM HÌNH cho đúng model đó',
          out and 'Chọn B' in out and sent[0]['model'] == 'claude-sonnet-thu' and _n_img(sent[0]) == 1)

    # 9Router chết + không có khóa Gemini → Claude là đường cuối; khóa lạ thì không gọi
    for m in MC.configured():
        MC.mark_dead(m, 'thử')
    import openai
    _oo = openai.OpenAI
    openai.OpenAI = lambda **k: (_ for _ in ()).throw(RuntimeError('Connection error'))
    try:
        sent.clear()
        out = A._vision_solve_one(q, 'ag/a', niner_key='k', claude_key='sk-ant-x', skip_router=True)
        check('mọi đường khác hỏng → Claude đọc hình', out and len(sent) == 1
              and sent[0]['model'] == A.CLAUDE_MODEL_STRONG and _n_img(sent[0]) == 1, sent[:1])
        sent.clear()
        out = A._vision_solve_one(q, 'ag/a', niner_key='k', claude_key='sk-bxxx', skip_router=True)
        check('khóa không phải Anthropic → không gọi Claude', out is None and not sent)
    finally:
        openai.OpenAI = _oo
    MC.reset()

    # Còn khóa Gemini chạy được thì KHÔNG đụng khóa Claude trả tiền
    sent.clear()
    _fake.GenerativeModel = lambda *a, **k: _NS(generate_content=lambda *x, **y: _NS(text='[CÂU 1] Chọn C'))
    _rm, _ra = sys.modules.get('google.generativeai'), getattr(google, 'generativeai', None)
    sys.modules['google.generativeai'] = _fake
    google.generativeai = _fake
    try:
        out = A._vision_solve_one(q, 'ag/a', gemini_key='AIza', claude_key='sk-ant-x', skip_router=True)
    finally:
        if _rm is not None:
            sys.modules['google.generativeai'] = _rm
        else:
            sys.modules.pop('google.generativeai', None)
        if _ra is not None:
            google.generativeai = _ra
    check('Gemini còn chạy → không tốn tiền Claude', out and 'Chọn C' in out and not sent)
finally:
    anthropic.Anthropic, C.UPLOAD_DIR = _oa, _ud
    MC.reset()
    import shutil
    shutil.rmtree(_tmp, ignore_errors=True)

print(f'{ok} PASS, {fail} FAIL')
sys.exit(1 if fail else 0)
