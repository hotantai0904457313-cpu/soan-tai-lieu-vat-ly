# -*- coding: utf-8 -*-
"""Bộ test offline: nhiều khóa Gemini dùng luân phiên, khóa hết lượt thì sang khóa khác, tất cả hết lượt
thì sang khóa Claude — ở MỌI luồng (Giải bài, Nhập đề, PDF→Word / Markdown, trang Cài đặt).

Không gọi AI thật (Gemini, Claude, 9Router đều là hàm giả), không đụng cài đặt thật.

    python test_gemini_keys.py
"""
import base64
import io
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
from types import SimpleNamespace as NS

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)

from PIL import Image as PImage

import config
from core import ai_solver as A, claude_read as C, gemini_keys as G, importer as I
from core import model_chain as MC, pdf_to_word as P
from core.document_model import Document, Image, Question, Section

ok = fail = 0


def check(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print('  PASS', name)
    else:
        fail += 1
        print('  FAIL', name, extra)


def loi(fn, *a, **k):
    """Lỗi mà fn ném ra (None = không lỗi)."""
    try:
        fn(*a, **k)
    except Exception as e:  # noqa: BLE001
        return e


# Nguyên văn lỗi thật của Google
NGAY = ('429 You exceeded your current quota, please check your plan and billing details. * Quota exceeded for '
        'metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: 20, model: gemini-x\n'
        'Please retry in 55m27.8s. [violations { quota_id: "GenerateRequestsPerDayPerProjectPerModel-FreeTier" }]')
PHUT = ('429 You exceeded your current quota. * Quota exceeded for metric: generate_content_free_tier_requests, '
        'limit: 5, model: gemini-x\nPlease retry in 23.5s. [violations { quota_id: '
        '"GenerateRequestsPerMinutePerProjectPerModel-FreeTier" }]')
SAI = '400 API key not valid. Please pass a valid API key. [reason: "API_KEY_INVALID"]'
LO = "403 Your API key was reported as leaked. Please use another API key."
KHONG_CO = '404 This model models/gemini-x is no longer available to new users.'
BAN = '503 This model is currently experiencing high demand.'
K3 = 'AIzaMOT\nAQ.HAI\nAIzaBA'
sent = []           # (khóa, model) từng yêu cầu đã gửi
goc_send, goc_sleep = G._send, time.sleep


def tra(text='xong', reason='STOP'):
    return NS(text=text, candidates=[NS(finish_reason=NS(name=reason))])


def gia(rule):
    """Thay lời gọi Gemini: rule(khóa, model) → câu lỗi / response / None (= trả lời được)."""
    G.reset()
    MC.reset()
    sent.clear()

    def send(key, model, contents, system, cfg, timeout):
        sent.append((key, model))
        r = rule(key, model)
        if isinstance(r, str):
            raise RuntimeError(r)
        return r or tra()
    G._send = send


class _KhongNoi:
    """9Router đang tắt (mọi luồng gọi 9Router qua openai.OpenAI)."""

    def __init__(self, **k):
        self.chat = NS(completions=NS(create=self._c))

    def _c(self, **k):
        n9[0] += 1
        raise RuntimeError('Connection error.')


import openai  # noqa: E402
n9, openai.OpenAI = [0], _KhongNoi
TMP = tempfile.mkdtemp(prefix='test_gemini_keys_')
goc_img = I.IMG_DIR
try:
    print('A. Chuỗi khóa')
    st = {'gemini_api_key': ' AIzaMOT ', 'gemini_api_key_2': '***AQ.HAI', 'gemini_api_key_3': 'AIzaMOT',
          'claude_api_key': 'sk-ant-abc'}
    check('gộp 3 ô: bỏ khoảng trắng, dấu *** và khóa trùng', G.split(G.joined(st)) == ['AIzaMOT', 'AQ.HAI'])
    check('không xin Claude thì chuỗi không có khóa Claude', 'sk-' not in G.joined(st) and not G.claude_key(G.joined(st)))
    check('claude=True → kèm khóa Claude, không lẫn vào khóa Gemini',
          G.claude_key(G.joined(st, claude=True)) == 'sk-ant-abc' and len(G.split(G.joined(st, claude=True))) == 2)
    check('ô Claude chứa khóa 9Router → không coi là khóa Claude',
          not G.claude_key(G.joined({**st, 'claude_api_key': 'sk-bxyz'}, claude=True)))
    check('chưa có khóa nào → chuỗi rỗng', G.joined({}) == '' and G.joined({'gemini_api_key': '***'}) == '')
    check('dán hai khóa vào một ô vẫn tách được', G.split('AIzaA, AQ.B') == ['AIzaA', 'AQ.B'])

    print('B. Dùng luân phiên')
    gia(lambda k, m: None)
    for _ in range(6):
        G.generate(K3, 'gemini-x', 'p')
    check('6 lượt / 3 khóa → mỗi khóa 2 lượt', sorted(k for k, _ in sent) == sorted(G.split(K3) * 2), sent)
    cho, vao = threading.Barrier(3, timeout=5), []
    gia(lambda k, m: (vao.append(k), cho.wait(), None)[2])
    ths = [threading.Thread(target=G.generate, args=(K3, 'gemini-x', 'p')) for _ in range(3)]
    [t.start() for t in ths]
    [t.join() for t in ths]
    check('3 lượt cùng lúc → 3 khóa khác nhau', len(set(vao)) == 3, vao)

    print('C. Hết lượt')
    gia(lambda k, m: NGAY if k == 'AIzaMOT' and m == 'gemini-x' else None)
    for _ in range(4):
        G.generate(K3, 'gemini-x', 'p')
    check('khóa 1 hết lượt ngày → khóa khác gánh, chỉ thử khóa 1 một lần',
          [k for k, _ in sent].count('AIzaMOT') == 1 and len(sent) == 5, sent)
    sent.clear()
    for _ in range(3):
        G.generate(K3, 'gemini-y', 'p')
    check('hết lượt tính theo từng model: khóa 1 vẫn dùng cho model khác', 'AIzaMOT' in [k for k, _ in sent])
    gia(lambda k, m: PHUT if k == 'AIzaMOT' and len(sent) == 1 else None)
    G.generate(K3, 'gemini-x', 'p')
    G._rest = {k: (v[0] - 25, *v[1:]) for k, v in G._rest.items()}      # 25 giây trôi qua
    sent.clear()
    for _ in range(3):
        G.generate(K3, 'gemini-x', 'p')
    check('vướng giới hạn theo phút → hết giờ chờ là khóa dùng lại được', 'AIzaMOT' in [k for k, _ in sent])

    gia(lambda k, m: NGAY)
    e = loi(G.generate, K3, 'gemini-x', 'p')
    check('cả 3 khóa hết lượt ngày → HetLuot, mỗi khóa thử đúng 1 lần', isinstance(e, G.HetLuot) and len(sent) == 3, e)
    check('các chỗ đang đọc lỗi 429 vẫn hiểu', MC.looks_exhausted(e) and P._direct_quota_cooldown(str(e)) == 1800
          and 3300 < P._retry_seconds(str(e)) < 3330, e)
    loi(G.generate, K3, 'gemini-x', 'p')
    check('đã nhớ là hết → lượt sau không gửi yêu cầu nào', len(sent) == 3)
    G.reset()
    loi(G.generate, K3, 'gemini-x', 'p')
    check('lưu Cài đặt (reset) → thử lại ngay', len(sent) == 6)
    gia(lambda k, m: PHUT if k != 'AQ.HAI' else NGAY)
    e = loi(G.generate, K3, 'gemini-x', 'p')
    check('còn khóa chỉ vướng theo phút → báo chờ vài chục giây, không coi là hết ngày',
          P._direct_quota_cooldown(str(e)) == 0 and 0 < P._retry_seconds(str(e)) <= 25, e)

    print('D. Lỗi khác')
    gia(lambda k, m: SAI if k == 'AIzaMOT' else LO if k == 'AQ.HAI' else None)
    for m in ('gemini-x', 'gemini-y'):
        G.generate(K3, m, 'p')
    check('khóa sai / bị lộ → bỏ qua với MỌI model', [k for k, _ in sent].count('AIzaMOT') == 1
          and [k for k, _ in sent].count('AQ.HAI') == 1 and len(sent) == 4, sent)
    gia(lambda k, m: KHONG_CO if k != 'AIzaBA' else None)
    check('tài khoản mới không có model → khóa khác gọi được', G.generate(K3, 'gemini-x', 'p').text == 'xong')
    time.sleep = lambda s: None
    gia(lambda k, m: BAN if len(sent) == 1 else None)
    check('model quá tải → thử lại bằng khóa khác; trả lời được thì quên chuyện quá tải', G.generate(
        K3, 'gemini-x', 'p').text == 'xong' and len(sent) == 2 and sent[0][0] != sent[1][0] and not G._jam, sent)
    gia(lambda k, m: BAN)
    for _ in range(4):
        e = loi(G.generate, K3, 'gemini-x', 'p')
    check('ba lượt quá tải liền nhau → thôi gửi, các lượt kế đi đường khác ngay; khóa không bị phạt',
          len(sent) == 3 and '503' in str(e) and G.next_model_may_work(e) and not G._rest, sent)
    check('… chỉ riêng model đó', loi(G.generate, K3, 'gemini-y', 'p') and len(sent) == 5)
    G._jam['gemini-x'] = (3, time.time() - 1, time.time() - 1)
    loi(G.generate, K3, 'gemini-x', 'p')
    check('hết giờ nghỉ → thử đúng một lượt, còn hỏng thì nghỉ tiếp', len(sent) == 6)
    G._jam['gemini-x'] = (2, 0, time.time() - 3600)
    loi(G.generate, K3, 'gemini-x', 'p')
    check('hai lượt hỏng từ một giờ trước không tính là liền nhau → vẫn được thử lại', len(sent) == 8, len(sent))
    time.sleep = goc_sleep
    TREO = "HTTPSConnectionPool(host='x'): Read timed out. (read timeout=90)"
    gia(lambda k, m: None if len(sent) == 2 else TREO)
    loi(G.generate, K3, 'gemini-x', 'p')
    G.generate(K3, 'gemini-x', 'p')
    for _ in range(4):
        e = loi(G.generate, K3, 'gemini-x', 'p')
    check('treo thì không gửi lại ngay; ba lượt treo liền nhau → bỏ qua, trang chậm lẻ loi thì không',
          len(sent) == 5 and G.next_model_may_work(e), (len(sent), e))
    DUT = "('Connection aborted.', ConnectionResetError(10054, 'An existing connection was forcibly closed'))"
    gia(lambda k, m: DUT if len(sent) == 1 else None)
    G._clients['AIzaMOT'] = 'kết nối cũ'
    check('kết nối để lâu bị đóng → mở kết nối mới, gửi lại, không sang đường khác',
          G.generate('AIzaMOT', 'gemini-x', 'p').text == 'xong' and len(sent) == 2 and 'AIzaMOT' not in G._clients
          and not G._rest and not G._jam, sent)
    gia(lambda k, m: DUT)
    check('mạng đứt thật → gửi lại đúng một lần rồi báo', 'aborted' in str(loi(G.generate, 'AIzaMOT', 'gemini-x', 'p'))
          and len(sent) == 2, sent)
    check('hết lượt NGÀY mà Google ghi chờ ngắn → vẫn là hết ngày', G._reason(RuntimeError(
        '429 quota GenerateRequestsPerDayPerProjectPerModel. Please retry in 5s.')) == ('ngay', 60))
    gia(lambda k, m: f"403 Consumer 'api_key:{k}' has been suspended.")
    e = loi(G.generate, K3, 'gemini-x', 'p')
    check('câu lỗi không để lộ khóa', not any(k in str(e) for k in G.split(K3)) and 'suspended' in str(e), e)
    gia(lambda k, m: NGAY)
    check('chỉ có một khóa → giữ nguyên lỗi của Google', str(loi(G.generate, 'AIzaMOT', 'gemini-x', 'p')) == NGAY)
    check('không có khóa Gemini → báo rõ', 'Chưa có khóa Gemini' in str(loi(G.generate, 'sk-ant-abc', 'gemini-x', 'p')))

    print('E. Lần lượt model, chờ giới hạn theo phút')
    gia(lambda k, m: PHUT.replace('23', '59.87'))
    e = loi(G.generate, K3, 'gemini-x', 'p')
    check('Google bảo chờ gần một phút → vẫn là giới hạn phút (chờ), không coi là hết ngày (sang Claude)',
          G._reason(e)[0] == 'phut' and not P._direct_quota_cooldown(str(e)), e)
    MS = ['gemini-3.8', 'gemini-3.5']
    goi = lambda m: G.generate(K3, m, 'p').text                                     # noqa: E731
    gia(lambda k, m: NGAY if m == MS[0] else None)
    check('model chính hết lượt trên mọi khóa → model kế', G.first_model(MS, goi) == 'xong' and sent[-1][1] == MS[1])
    gia(lambda k, m: '400 đề hỏng')
    check('lỗi do nội dung → không thử model kế', loi(G.first_model, MS, goi) and len(sent) == 1)
    check('any_error → thử hết model', loi(G.first_model, MS, goi, any_error=True) and len(sent) == 3)
    ngu = []

    def _ngu(s):
        ngu.append(s)
        G._rest = {k: (v[0] - s - 1, *v[1:]) for k, v in G._rest.items()}
    time.sleep = _ngu
    gia(lambda k, m: PHUT if len(sent) <= 6 else None)
    check('mọi khóa, mọi model chỉ vướng theo phút → chờ rồi chạy tiếp, chưa bỏ cuộc',
          G.first_model(MS, goi) == 'xong' and len(ngu) == 1 and 20 < ngu[0] < 26, ngu)
    ngu.clear()
    gia(lambda k, m: PHUT)
    check('vướng theo phút mãi không hết → chịu chờ có hạn', isinstance(loi(G.first_model, MS, goi), G.HetLuot)
          and len(ngu) > 3 and 100 < sum(ngu) <= G.WAIT_MINUTE, ngu)
    ngu.clear()
    gia(lambda k, m: NGAY)
    check('hết lượt ngày → không ngồi chờ', isinstance(loi(G.first_model, MS, goi), G.HetLuot) and not ngu)
    time.sleep = goc_sleep

    print('F. Gắn khóa vào thư viện Gemini')
    G._send = goc_send
    import google.generativeai as genai
    goc_model, thay = genai.GenerativeModel, []

    class _M:
        def __init__(self, name, **k):
            self.name, self.k = name, k

        def generate_content(self, contents, **kw):
            thay.append((self._client, self.name, self.k, kw))
            return tra()
    genai.GenerativeModel = _M
    try:
        G.reset()
        for _ in range(4):
            G.generate('AIzaMOT\nAQ.HAI', 'gemini-x', 'p', system='S', config={'temperature': 0}, timeout=7)
    finally:
        genai.GenerativeModel = goc_model
    check('mỗi khóa một client riêng, dùng lại', len({id(c) for c, *_ in thay}) == 2 and thay[0][0] is thay[2][0])
    check('cả hai loại khóa AQ. và AIza đi đường REST', G._client('AQ.HAI').transport.kind == 'rest'
          and G._client('AIzaMOT').transport.kind == 'rest')
    check('đủ system, cấu hình, thời hạn; thư viện không âm thầm gọi lại', thay[0][1:] == (
        'gemini-x', {'system_instruction': 'S'},
        {'request_options': {'timeout': 7, 'retry': None}, 'generation_config': {'temperature': 0}}), thay[0][1:])
    daq = []
    goc_post = __import__('requests').Session.request
    __import__('requests').Session.request = lambda self, method, url, **k: (daq.append((url, k)), 1 / 0)
    try:
        G.reset()
        loi(G.generate, 'AQ.HAI', 'gemini-x', 'p')
    finally:
        __import__('requests').Session.request = goc_post
    check('khóa AQ. gửi trong tiêu đề x-goog-api-key, không nằm trên địa chỉ', len(daq) == 1 and 'AQ.' not in daq[0][0]
          and daq[0][1]['headers'].get('x-goog-api-key') == 'AQ.HAI', daq)
    dem = []
    G._clients['AIzaMOT'] = NS(count_tokens=lambda request, timeout, retry: dem.append((request['model'], retry)))
    G._clients['AQ.HAI'] = NS(count_tokens=lambda request, timeout, retry: 1 / 0)
    check('hỏi khóa đúng hay sai bằng lệnh đếm token (không tốn lượt)', G.accepted('AIzaMOT', 'gemini-x')
          and dem == [('models/gemini-x', None)] and not G.accepted('AQ.HAI', 'gemini-x')
          and hasattr(type(G._client('AIzaBA')), 'count_tokens'), dem)
    G._clients.clear()
    src = ''
    for goc, _, tep in os.walk(os.path.join(APP, 'core')):
        src += ''.join(open(os.path.join(goc, t), encoding='utf-8').read() for t in tep
                       if t.endswith('.py') and t != 'gemini_keys.py')
    src += open(os.path.join(APP, 'app.py'), encoding='utf-8').read()
    check('không nơi nào còn đặt khóa toàn cục genai.configure(', 'genai.configure(' not in src
          and 'GenerativeModel(' not in src)

    print('G. Giải bài: hết khóa Gemini → Claude')
    r2, r1 = (A._SolveRoute(config.GEMINI_DIRECT_MODELS[0], k) for k in (K3, 'AIzaMOT'))
    nq = [Question(number=i, text='x') for i in range(28)]
    de28 = Document(title='t', sections=[Section(type='tu_luan', label='I', questions=nq)])
    check('nhiều khóa: đề 28 câu chỉ tốn 4 lượt (một khóa: 6)', [len(A._make_chunks(
        de28, [q.id for q in nq], A._workers(r))) for r in (r2, r1)] == [4, 6])
    config.UPLOAD_DIR, goc_up = TMP, config.UPLOAD_DIR
    os.makedirs(os.path.join(TMP, 'images'))
    PImage.new('RGB', (40, 30), 'white').save(os.path.join(TMP, 'images', 'x.png'))
    claude, goc_claude = [], A._call_claude

    def _claude(prompt, model, key, system=None, images=None, **k):
        claude.append((model, key, len(images or [])))
        return '\n'.join(f'[CÂU {n}] Chọn A' for n in re.findall(r'^\[CÂU (\d+)\]', prompt, re.M)) or 'Đề ổn.'
    A._call_claude = _claude
    qs = [Question(number=i, text=f'Câu hỏi {i}', options=['A. 1', 'B. 2']) for i in range(1, 6)]
    qs[4].images = [Image(filename='x.png')]
    de = Document(title='t', sections=[Section(type='trac_nghiem_lua_chon', label='I', questions=qs)])

    def giai(ckey='sk-ant-abc'):
        claude.clear()
        evs = list(A._solve_events(de, A.GEMINI_MODELS[0], K3, ckey))
        return evs, (evs[-1].get('solutions') or {}) if evs[-1]['type'] == 'done' else None
    gia(lambda k, m: tra('\n'.join(f'[CÂU {n}] Chọn B' for n in range(1, 6))) if m == A.GEMINI_MODELS[0]
        and k == 'AIzaBA' else NGAY)
    evs, kq = giai()
    check('còn một khóa Gemini chạy được → không đụng khóa Claude', len(kq) == 5 and not claude
          and not any(e['type'] == 'notice' for e in evs), claude)
    gia(lambda k, m: NGAY)
    evs, kq = giai()
    bao = [e['text'] for e in evs if e['type'] == 'notice']
    check('mọi khóa Gemini hết lượt → Claude giải đủ 5 câu', len(kq) == 5 and all('Chọn A' in v for v in kq.values()), kq)
    check('câu có hình gửi Claude KÈM HÌNH', any(n == 1 for _, _, n in claude), claude)
    check('có câu báo đã sang Claude, nói rõ tính tiền', any('hết lượt' in b and 'Claude' in b and 'tính tiền' in b
          for b in bao), bao)
    ds_cau, de.sections[0].questions = qs, qs[4:]
    evs, kq = giai()
    de.sections[0].questions = ds_cau
    check('đề chỉ có câu có hình → vẫn báo đã dùng khóa Claude, đúng một lần', len(kq) == 1 and [
        'tính tiền' in e['text'] for e in evs if e['type'] == 'notice'] == [True], evs)
    _, kq = giai(ckey='')
    check('không có khóa Claude → báo lỗi, không treo', kq is None and not claude)
    gia(lambda k, m: NGAY)
    claude.clear()
    nt = []
    check('Nhận xét đề: hết khóa Gemini → Claude, có báo', A.review_document(de, K3, 'sk-ant-abc', notices=nt) == 'Đề ổn.'
          and len(claude) == 1 and 'Claude' in nt[-1], nt)
    A._call_claude, config.UPLOAD_DIR = goc_claude, goc_up

    import openai
    goc_oa, openai.OpenAI = openai.OpenAI, lambda **k: NS(chat=NS(completions=NS(create=lambda **k: NS(
        choices=[NS(message=NS(content=''), finish_reason='stop')]))))
    config.UPLOAD_DIR, A._call_claude = TMP, _claude
    MC.reset()
    gia(lambda k, m: NGAY)
    check('9Router đang chạy nhưng trả rỗng → câu có hình vẫn tới được khóa Claude', 'Chọn A' in str(A._vision_solve_one(
        qs[4], config.GEMINI_DIRECT_MODELS[0], 'k9', 'http://x/v1', K3, claude_key='sk-ant-abc')))
    openai.OpenAI, config.UPLOAD_DIR, A._call_claude = goc_oa, goc_up, goc_claude

    print('H. Nhập đề: hết khóa Gemini → Claude')
    I.IMG_DIR = os.path.join(TMP, 'images')
    doc_claude, goc_read = [], C.read

    def _read(prompt, images, key, viec):
        doc_claude.append((prompt, images, key, viec))
        C._calls[viec] = C.count(viec) + 1
        return json.dumps({'sections': [{'type': 'trac_nghiem_lua_chon', 'label': 'PHẦN I', 'questions': [
            {'number': 1, 'text': 'Đơn vị của lực là', 'options': ['A. N', 'B. J', 'C. W', 'D. Pa']}]}]}), False
    C.read = _read
    trang = [PImage.new('RGB', (80, 100), 'white')] * 2
    K3C = K3 + '\nsk-ant-abc'
    gia(lambda k, m: NGAY)
    out = I._call_gemini_vision_json(trang, K3C)
    check('ảnh trang: Claude nhận đúng lời dặn + đủ ảnh', '"sections"' in out and len(doc_claude) == 1
          and doc_claude[0][0] == I.VISION_JSON_PROMPT and len(doc_claude[0][1]) == 2
          and doc_claude[0][2:] == ('sk-ant-abc', 'nhap'), len(doc_claude))
    check('đã thử hết mọi khóa trước khi tốn tiền', set(sent) == {
        (k, m) for k in G.split(K3) for m in config.GEMINI_DIRECT_MODELS}, len(sent))
    doc_claude.clear()
    out = I._call_gemini_text_json('# Đề Word', K3C)
    check('file Word: Claude nhận chữ, không ảnh', '"sections"' in out and '# Đề Word' in doc_claude[0][0]
          and doc_claude[0][1] == [])
    doc_claude.clear()
    check('nơi gọi không kèm khóa Claude → báo lỗi, không tốn tiền',
          isinstance(loi(I._call_gemini_vision_json, trang, K3), RuntimeError) and not doc_claude)
    gia(lambda k, m: tra('', 'RECITATION'))
    check('Google chặn nội dung → không phải hết lượt → không gọi Claude',
          isinstance(loi(I._call_gemini_vision_json, trang, K3C), I.VisionBlocked) and not doc_claude and len(sent) == 1)

    gia(lambda k, m: tra('{"sections": [{"type": "khac"', 'MAX_TOKENS'))
    check('cả đề bị cắt giữa chừng → không giữ bản cụt, để đọc lại từng trang',
          isinstance(loi(I._call_gemini_vision_json, trang, K3C), I.VisionMalformed))
    check('… một trang bị cắt → vẫn dùng phần đọc được', '"sections"' in I._call_gemini_vision_json(trang[:1], K3C))
    gia(lambda k, m: NGAY)
    C.read = lambda *a: ('{"sections": [{"type": "khac"', True)
    check('… Claude đọc bị cắt cũng vậy', isinstance(loi(I._call_gemini_vision_json, trang, K3C), I.VisionMalformed))
    C.read = _read

    print('I. 9Router không chạy')
    DE = os.path.join(APP, 'test_data', 'model_bench', 'de_nhiet_4trang.pdf')
    goc_dai, I.LONG_DOC_PAGES = I.LONG_DOC_PAGES, 1              # ép đọc từng trang như đề dài
    gia(lambda k, m: tra(_read('', [], '', 'x')[0]))
    d = I.import_with_vision_9router(DE, 'k9', 'http://x/v1', gemini_key=K3C)
    I.LONG_DOC_PAGES = goc_dai
    check('đề dài: từng trang đọc bằng khóa Gemini (trước đây rơi về lớp chữ của PDF)', len(sent) >= 4
          and len({k for k, _ in sent}) == 3 and 'hỏng' not in (getattr(d, 'import_warning', '') or ''), len(sent))
    check('hình cắt ra nằm trong thư mục tạm, không vào kho ảnh của app', len(os.listdir(I.IMG_DIR)) > 1
          and I.IMG_DIR.startswith(TMP), os.listdir(I.IMG_DIR))
    doc_claude.clear()
    n9[0] = 0
    loi(I._call_9router_vision_json, trang, 'k9', 'http://x/v1')
    P._vision_call_chain('auto', b'img', 'p', 'http://x/v1', 'k9', K3)
    check('đã biết 9Router tắt → các lượt sau không thử nối lại', n9[0] == 0 and MC.router_down(), n9)
    MC.reset()
    P._vision_call_chain('auto', b'img', 'p', 'http://x/v1', 'k9', K3)
    check('PDF→Word: thử nối 9Router đúng 1 lần rồi nhớ', n9[0] == 1 and MC.router_down(), n9)
    r = A._SolveRoute('ag/gemini-x', K3, 'sk-ant-abc', 'k9').routes
    check('Giải bài: 9Router tắt → khóa Gemini trước, rồi Claude, 9Router cuối',
          [x[1] for x in r][:2] == ['gemini', 'claude'] and r[-1][1] == 'router', r)

    gia(lambda k, m: NGAY)
    r = A._SolveRoute(config.GEMINI_DIRECT_MODELS[0], K3, 'sk-ant-abc', 'k9')
    MC.mark_router_down('thử')
    han = MC._down_until
    goc_cl, A._call_claude = A._call_claude, lambda *a, **k: 'xong'
    try:
        kq = r.call('p')
    finally:
        A._call_claude = goc_cl
    check('9Router tắt → câu báo ghi không kết nối được, không ghi hết lượt', kq == 'xong' and [
        w in b for w, b in zip(('hết lượt', 'không kết nối được'), r.notices)] == [True, True], r.notices)
    check('không gia hạn lúc đang nhớ 9Router tắt → sau 5 phút tự thử nối lại', MC._down_until == han)

    CHU = os.path.join(APP, 'test_data', 'model_bench', 'de_chu_28cau.pdf')

    def de(*so):                                               # JSON đề có số câu từng phần như so
        return json.dumps({'sections': [{'type': t, 'label': f'PHẦN {i}', 'questions': [
            {'number': n, 'text': f'Phần {i} câu số {n} hỏi gì', 'options': ['A. 1', 'B. 2', 'C. 3', 'D. 4']}
            for n in range(1, k + 1)]} for i, (t, k) in enumerate(zip(
                ('trac_nghiem_lua_chon', 'dung_sai', 'tra_loi_ngan'), so))]})
    goc_mot, goi_mot = I._call_gemini_vision_json, []

    def nhap_ngan(*kq, tep=CHU, claude=False):
        """Nhập đề lúc 9Router tắt; kq: câu trả lời lần lượt của khóa trực tiếp (claude: khóa Claude đọc)."""
        goi_mot.clear()

        def gia_doc(imgs, keys, prompt=None, truoc=None, luot=None, chi_truoc=False):
            goi_mot.append(len(imgs))
            if claude and luot is not None:
                luot.nguon = 'claude'
            r = kq[min(len(goi_mot), len(kq)) - 1]
            if isinstance(r, Exception):
                raise r
            return r
        I._call_gemini_vision_json = gia_doc
        goc_luong = I.P2W_VISION_WORKERS, I.DIRECT_WORKERS
        I.P2W_VISION_WORKERS = I.DIRECT_WORKERS = 1                    # một luồng: câu trả lời thứ mấy là của trang mấy
        MC.reset(); MC.mark_router_down('thử')
        try:
            d = I.import_with_vision_9router(tep, 'k9', 'http://x/v1', gemini_key=K3C)
        finally:
            I._call_gemini_vision_json = goc_mot
            I.P2W_VISION_WORKERS, I.DIRECT_WORKERS = goc_luong
        return d, getattr(d, 'import_warning', '') or ''
    d, bao = nhap_ngan(de(18, 4, 6))
    check('đề ngắn, 9Router tắt: khóa trực tiếp đọc cả đề một lượt, đủ câu thì thôi', goi_mot == [4]
          and [len(s.questions) for s in d.sections] == [18, 4, 6] and not bao, (goi_mot, bao))
    MC.reset()
    goi_9r, goc_9r, goc_g = [], I._call_9router_vision_json, I._call_gemini_vision_json
    I._call_9router_vision_json = lambda *a, **k: goi_9r.append(1) or de(18, 4, 6)
    I._call_gemini_vision_json = lambda *a, **k: de(18, 4, 6)
    chu_cho = []
    try:
        d = I.import_with_vision_9router(CHU, '', 'http://x/v1', gemini_key=K3C, bao=chu_cho.append)
    finally:
        I._call_9router_vision_json, I._call_gemini_vision_json = goc_9r, goc_g
    check('không nhập khóa 9Router → đi thẳng khóa trực tiếp, vẫn báo tiến độ', not goi_9r and len(chu_cho) > 1
          and [len(s.questions) for s in d.sections] == [18, 4, 6], (goi_9r, chu_cho))
    d, bao = nhap_ngan(de(18, 4))
    check('AI đọc thiếu nhiều câu so với lớp chữ → đọc lại từng trang (trước đây không ai biết)',
          goi_mot == [4, 1, 1, 1, 1], goi_mot)
    d, bao = nhap_ngan(de(18, 4, 5))
    check('thiếu một câu → không đọc lại, bù đúng câu thiếu từ lớp chữ và báo Thầy', goi_mot == [4] and 'bỏ sót Câu 6' in bao and [len(s.questions) for s in d.sections] == [18, 4, 6],
          (goi_mot, bao, [len(s.questions) for s in d.sections]))
    nhap_ngan(I.VisionBlocked('RECITATION'))
    check('Google chặn cả đề → đọc từng trang, từng dải, không rơi thẳng về lớp chữ', goi_mot[:5] == [4, 1, 1, 1, 1]
          and len(goi_mot) > 5, goi_mot)
    d, bao = nhap_ngan(RuntimeError('503 quá tải'))
    check('không gọi được AI → đọc lớp chữ và báo Thầy', goi_mot == [4] and d.sections and 'lớp chữ' in bao, (goi_mot, bao))
    nhap_ngan(I.VisionMalformed('bị cắt giữa chừng'), de(18, 4, 6))
    check('cả đề bị cắt giữa chừng → đọc lại từng trang', goi_mot == [4, 1, 1, 1, 1], goi_mot)
    SCAN = os.path.join(APP, 'test_data', 'model_bench', 'de_scan_3trang.pdf')
    d, bao = nhap_ngan(I.VisionBlocked('RECITATION'), tep=SCAN)
    check('đề scan bị chặn hết → báo rõ, không trả đề trống im lặng; không gọi thêm vòng nữa',
          'chặn' in bao and len(goi_mot) == 1 + 3 + 9, (len(goi_mot), bao))
    goc_dai, I.LONG_DOC_PAGES = I.LONG_DOC_PAGES, 1
    d, bao = nhap_ngan(RuntimeError('429 hết lượt'), tep=SCAN)
    I.LONG_DOC_PAGES = goc_dai
    check('đề scan dài lúc hết lượt → nói đúng lý do', 'Không gọi được AI ở trang 1, 2, 3' in bao and goi_mot == [1, 1, 1],
          (goi_mot, bao))

    goc9, I._call_9router_vision_json = I._call_9router_vision_json, lambda *a, **k: (_ for _ in ()).throw(
        RuntimeError('401 Invalid API key'))
    MC.reset()

    # Đề scan không có lớp chữ để đối chiếu số câu: Claude đọc cả đề một lượt rồi đọc thêm từng trang để
    # bù (đo 25/12/2026, Haiku, đề 37 câu: cả đề dừng ở chữ "HẾT" còn 27, từng trang rơi câu vắt trang còn 36)
    HOI = ['Đơn vị của nhiệt dung riêng trong hệ SI là gì', 'Nhiệt kế thủy ngân hoạt động dựa trên hiện tượng nào',
           'Sóng vô tuyến tần số 91 MHz truyền với tốc độ $3.10^8$ m/s, bước sóng của nó là',
           'Chất nào sau đây là chất rắn vô định hình', 'Nội năng của một vật phụ thuộc vào những yếu tố nào',
           'Quá trình chuyển từ thể rắn sang thể hơi gọi là gì', 'Khi áp suất khí quyển giảm thì nước sôi ở nhiệt độ nào']

    def phan(*cac, typ='trac_nghiem_lua_chon'):                # cac = (số in trên đề, câu thứ mấy của HOI)
        return {'type': typ, 'label': '', 'questions': [{'number': n, 'text': HOI[k], 'options': [
            f'A. phương án một của {k}', f'B. phương án hai của {k}', 'C. 3', 'D. 4']} for n, k in cac]}
    js_ = lambda *p: json.dumps({'sections': list(p)})                              # noqa: E731
    xem = lambda d: [[q.number for q in s.questions] for s in d.sections]           # noqa: E731
    d, bao = nhap_ngan(js_(phan((1, 0), (2, 1), (3, 2))), js_(phan((1, 0), (2, 1))), js_(phan((2, 1), (4, 3))),
                       js_(phan((1, 4), (2, 5), typ='tra_loi_ngan')), tep=SCAN, claude=True)
    check('đề scan, Claude đọc cả đề bị sót → đọc thêm từng trang, bù đúng chỗ, báo Thầy', goi_mot == [3, 1, 1, 1]
          and xem(d) == [[1, 2, 3, 4], [1, 2]] and 'sót 3 câu (Câu 4, 1, 2)' in bao, (goi_mot, xem(d), bao))
    d, bao = nhap_ngan(js_(phan((1, 0), (2, 1), (3, 2))), js_(phan((1, 0), (2, 1))), js_(phan((3, 2))), js_(phan((3, 2))),
                       tep=SCAN, claude=True)
    check('… đọc đủ rồi thì không thêm, không báo', xem(d) == [[1, 2, 3]] and not bao, (xem(d), bao))
    d, bao = nhap_ngan(js_(phan((1, 0), (2, 1), (3, 2))), tep=SCAN)
    check('khóa Gemini đọc thì vẫn một lượt (tiết kiệm lượt miễn phí)', goi_mot == [3] and not bao, (goi_mot, bao))
    d, bao = nhap_ngan(js_(phan((1, 0), (2, 1), (4, 3))), tep=SCAN)
    check('đề scan nhảy cóc số câu → báo Thầy', 'không thấy Câu 3' in bao, bao)
    d, bao = nhap_ngan(de(18, 4, 6), claude=True)
    check('PDF có lớp chữ khớp số câu → không đọc thêm', goi_mot == [4] and not bao, (goi_mot, bao))
    ca = [phan((1, 0), (2, 1), (3, 2))]
    lai = json.loads(json.dumps(ca[0]).replace('3.10^8', '3\\\\cdot10^8'))
    check('cùng một câu viết công thức hai kiểu → không coi là câu mới', I._add_from_pages(ca, [[lai]]) == [], ca)
    check('mẩu câu cụt ở mép trang → bỏ', I._add_from_pages(ca, [[{'type': 'khac', 'questions': [
        {'number': 9, 'text': 'phụ thuộc vào'}]}]]) == [])
    hai = [phan((1, 0), (2, 1), (3, 2)), phan((1, 4), (2, 5), typ='tra_loi_ngan')]
    lap = phan((3, 6))                                         # Câu 3 của phần khác, chung hai phương án với Câu 3 ở trên
    lap['questions'][0]['options'][2:] = ca[0]['questions'][2]['options'][:2]
    check('hai câu cùng số ở hai phần, chung vài phương án → vẫn là hai câu', I._add_from_pages(
        hai, [[phan((1, 4), (2, 5)), lap]]) == ['3'] and [[q['number'] for q in s['questions']] for s in hai]
        == [[1, 2, 3], [1, 2], [3]], hai)
    Y = ['a) Độ dịch chuyển của vật từ A đến F là 45 m.', 'b) Từ A đến B thì độ dịch chuyển bằng quãng đường.',
         'c) Độ dịch chuyển từ A đến C hướng Đông Bắc.', 'd) Quãng đường vật đi được từ A đến F là 95 m.']
    ONG = ['a) Độ dày thành ống là 8,42 cm.', 'b) Độ dày thành ống là 0,52 cm.', 'c) Sai số tuyệt đối là 0,02 cm.', 'd) Sai số tỉ đối là 4 %.']
    ds = lambda n, y, t='Một vật di chuyển theo quỹ đạo giống hình bên dưới': {'number': n, 'text': t, 'sub_items': y}  # noqa: E731
    tl = lambda n, k: {'number': n, 'text': HOI[k] + ' (kết quả làm tròn đến hàng đơn vị)'}  # noqa: E731
    ca_de = [phan((1, 0)), {'type': 'dung_sai', 'questions': [ds(1, ONG, 'Bán kính trong và ngoài của một ống rỗng'),
                                                             ds(2, Y[:1]), tl(3, 4), tl(4, 2)]},
             {'type': 'tra_loi_ngan', 'questions': [tl(1, 4), tl(2, 2), tl(3, 5)]}]
    r = I._add_from_pages(ca_de, [[phan((1, 0)), {'type': 'dung_sai', 'questions': [
        ds(1, ONG, 'Bán kính trong và ngoài của một ống rỗng'), ds(2, Y), tl(3, 4)]}],
        [{'type': 'dung_sai', 'questions': [ds(1, Y, 'Hình vẽ')]}, {'type': 'tra_loi_ngan', 'questions': [tl(1, 4), tl(2, 2), tl(3, 5)]}]])
    check('ý a)–d) sang trang sau → bù đủ ý, không đẻ thêm câu', r == ['2'] and ca_de[1]['questions'][1]['sub_items'] == Y, (r, ca_de[1]))
    check('AI lấy câu của phần sau điền vào phần Đúng–Sai cho "đủ 4 câu" → bỏ',
          [[q['number'] for q in s['questions']] for s in ca_de] == [[1], [1, 2], [1, 2, 3]], ca_de)
    doi = [phan((6, 3), (8, 4))]
    check('hai câu chữ giống hệt chỉ khác hình (Câu 6, 7) → bù được Câu 7', I._add_from_pages(
        doi, [[phan((6, 3), (7, 3), (8, 4))]]) == ['7'] and [q['number'] for q in doi[0]['questions']] == [6, 7, 8], doi)
    check('bù câu đầu đề', I._add_from_pages(ca, [[phan((5, 5), (1, 0))]]) == ['5'] and ca[0]['questions'][0]['number'] == 5)

    def nhap_9loi(tep, kq):
        """9Router ĐANG chạy nhưng báo lỗi lạ (khóa sai, quá giờ)."""
        goi_mot.clear()
        I._call_gemini_vision_json = lambda imgs, keys, prompt=None, **_k: (
            goi_mot.append(len(imgs)), kq(imgs) if callable(kq) else kq)[1]
        try:
            d = I.import_with_vision_9router(tep, 'k9', 'http://x/v1', gemini_key=K3C)
        finally:
            I._call_gemini_vision_json = goc_mot
        return d, getattr(d, 'import_warning', '') or ''
    d, bao = nhap_9loi(CHU, de(18, 4, 6))
    check('9Router đang chạy nhưng báo lỗi → khóa Gemini đọc cả đề, không rơi về lớp chữ', goi_mot == [4]
          and [len(s.questions) for s in d.sections] == [18, 4, 6] and not bao, (goi_mot, bao))
    import fitz
    het = os.path.join(TMP, 'het.pdf')
    pd = fitz.open()
    for dong in ([f'Cau {n}. Cau hoi so {n} ve luc va chuyen dong co may phuong an?' for n in (1, 2, 3)],
                 ['Thi sinh khong duoc su dung tai lieu.', 'Can bo coi thi khong giai thich gi them.', 'HET']):
        pg = pd.new_page()
        for i, x in enumerate(dong):
            pg.insert_text((60, 80 + 40 * i), x, fontsize=13)
    pd.save(het)
    goc_dai, I.LONG_DOC_PAGES = I.LONG_DOC_PAGES, 1
    trang1 = json.dumps({'sections': [{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': [
        {'number': n, 'text': f'Cau hoi so {n} ve luc', 'options': ['A. 1', 'B. 2', 'C. 3', 'D. 4']} for n in (1, 2, 3)]}]})
    # trang 1 gửi kèm phần đầu trang sau nên ảnh cao hơn; hai trang đọc song song, không biết trang nào trước
    d, bao = nhap_9loi(het, lambda anh: trang1 if anh[0].size[1] > 2500 else '{"sections": []}')
    I.LONG_DOC_PAGES, I._call_9router_vision_json = goc_dai, goc9
    check('trang không có câu nào (chỉ ghi HẾT) → không đọc thêm ba dải, không báo hỏng', goi_mot == [1, 1]
          and 'hỏng' not in bao, (goi_mot, bao))

    print('K. Gemini im lặng → Claude chạy kèm')
    import threading as _th
    goc_cho = C._cho
    treo = _th.Event()

    def cham(kq='gemini'):
        treo.wait(20)
        return kq
    C._cho = 0.3
    C.reset_slow()
    t = time.time()
    check('quá hạn chờ → lấy bản của Claude, không đợi Gemini hết giờ', C.with_backup(cham, lambda: 'claude') == 'claude'
          and time.time() - t < 5 and C.gemini_slow(), time.time() - t)
    hoi = []
    check('… mấy phút sau đi thẳng Claude, không hỏi Gemini nữa', C.with_backup(lambda: hoi.append(1), lambda: 'c') == 'c' and not hoi)
    check('… Claude cũng lỗi thì quay lại Gemini', C.with_backup(lambda: 'g', lambda: 1 / 0) == 'g')
    C.reset_slow()
    goi_c = []
    check('Gemini trả lời kịp → không tốn tiền Claude', C.with_backup(lambda: 'g', lambda: goi_c.append(1)) == 'g'
          and not goi_c and not C.gemini_slow())
    check('Google chặn nội dung → không gọi Claude', isinstance(loi(C.with_backup, lambda: (_ for _ in ()).throw(
        I.VisionBlocked('RECITATION')), lambda: goi_c.append(1), (I.VisionBlocked,)), I.VisionBlocked) and not goi_c)
    check('Gemini báo lỗi → Claude ngay, không đợi hết hạn chờ', C.with_backup(lambda: 1 / 0, lambda: 'c') == 'c' and not C.gemini_slow())
    check('hỏi 9Router lâu cũng tính vào hạn chờ', C.with_backup(cham, lambda: 'c', luot=C.Luot(time.time() - 60)) == 'c')
    C.reset_slow()
    hang, luot, goi_c = _th.Event(), C.Luot(), []

    def xep_hang():                                             # đợi 1 giây mới tới lượt, trả lời trong 0,1 giây
        time.sleep(1)
        luot.vao()
        time.sleep(0.1)
        return 'g'
    check('còn xếp hàng thì chưa tính giờ chờ → Gemini khỏe không bị gọi Claude oan',
          C.with_backup(xep_hang, lambda: goi_c.append(1), luot=luot) == 'g' and not goi_c and luot.nguon == 'gemini')
    luot = C.Luot()
    C._nghi_luc = time.time()
    check('… trang khác vừa quá hạn thì trang đang xếp hàng khỏi chờ', C.with_backup(cham, lambda: 'c', luot=luot) == 'c'
          and luot.nguon == 'claude')
    check('… và lượt Gemini còn xếp hàng không gửi nữa', isinstance(loi(luot.vao), RuntimeError))
    C.reset_slow()
    check('cả đề một lượt mà lâu là bình thường → không kết luận Google chậm', C.with_backup(cham, lambda: 'c', trang=4) == 'c'
          and not C.gemini_slow() and C.ly_do(time.time() - 5) == 'Google trả lời chậm')
    C.reset_slow()
    goc_cl, C.CHO_CLAUDE = C.CHO_CLAUDE, 0.3
    C.set_mode({'doc_de': 'claude'})
    t = time.time()
    check('Claude là đường chính mà im lặng → hỏi kèm Gemini, không treo', C.with_backup(lambda: 'g', cham) == 'g' and time.time() - t < 5
          and C.ly_do(0) == 'Cài đặt đang để Claude đọc đề')
    C.CHO_CLAUDE = goc_cl
    C.set_mode({})
    C._cho = 0.3
    C.reset_slow()
    treo2 = _th.Event()
    _th.Timer(0.8, treo2.set).start()
    check('Claude hỏng giữa chừng → vẫn đợi được bản của Gemini', C.with_backup(
        lambda: (treo2.wait(20), 'g')[1], lambda: 1 / 0) == 'g')
    C.set_mode({'doc_de': 'claude'})
    check('Cài đặt "Claude đọc luôn"', C.gemini_slow() and C.with_backup(lambda: hoi.append(1), lambda: 'c') == 'c' and not hoi)
    C.set_mode({'doc_de': 'tiet_kiem'})
    treo3 = _th.Event()
    _th.Timer(0.6, treo3.set).start()
    check('Cài đặt "tiết kiệm": chờ Gemini tới cùng', C.with_backup(lambda: (treo3.wait(20), 'g')[1], lambda: 'c') == 'g')
    C.set_mode({})
    check('mặc định: chờ 20 giây', C._cho == C.CHO_GEMINI == 20)
    treo.set()
    C._cho = goc_cho
    C.reset_slow()
    MC.reset()
    # Thầy đổi Cài đặt giữa chừng: trang Claude đang đọc không bị vứt; đề sau tính giờ chờ lại từ đầu
    C.set_mode({'doc_de': 'nhanh'})
    C._cho = 0.3
    ket = []
    luong = threading.Thread(target=lambda: ket.append(C.with_backup(lambda: (time.sleep(2), None)[1], lambda: (time.sleep(.8), 'claude')[1])))
    luong.start()
    time.sleep(.6)
    C.set_mode({'doc_de': 'tiet_kiem'})
    luong.join(10)
    check('đổi Cài đặt lúc Claude đang đọc → lượt đang chạy vẫn xong', ket == ['claude'], ket)
    C._nghi_luc = time.time()
    C.set_mode({})
    check('bắt đầu đề mới → quên lượt chậm của đề trước', C._nghi_luc == 0.0, C._nghi_luc)
    truoc = C.count('nhap')
    goc_gui, C._gui = C._gui, lambda *a: (_ for _ in ()).throw(RuntimeError('400 credit balance is too low'))
    try:
        goc_read('x', [('image/png', 'AA==')], 'sk-ant-GIA', 'nhap')
        bao = ''
    except RuntimeError as e:
        bao = str(e)
    finally:
        C._gui = goc_gui
    check('khóa Claude hết tiền → không báo là có tính tiền', 'credit' in bao and C.count('nhap') == truoc, (bao, truoc, C.count('nhap')))
    # PDF→Word: trang kết thúc bằng công thức trông như bị cắt. Khóa trực tiếp có báo khi cắt thật nên không đọc lại
    from pathlib import Path as _P
    from PIL import Image as _I
    b = io.BytesIO()
    _I.new('RGB', (600, 800), 'white').save(b, 'PNG')
    md = ('**Câu 1.** Một vật dao động điều hoà với biên độ 4 cm và tần số góc 10 rad/s, viết phương trình.\n\nPhương trình '
          'dao động của vật nặng khi chọn gốc thời gian lúc vật ở biên dương là $x = 4\\cos(10t)$')
    luot_c, goc_doc, goc_ch = [], C.read_page, P._vision_call_chain
    C.read_page = lambda *a: (luot_c.append(1), (json.dumps({'markdown': md, 'figures': []}), False))[1]
    P._vision_call_chain = lambda *a, **k: (time.sleep(1.5), json.dumps({'markdown': md, 'figures': []}))[1]
    fig = _P(TMP) / 'fig_cut'
    fig.mkdir(exist_ok=True)
    try:
        for che_do in ('claude', 'nhanh'):
            luot_c.clear()
            C.reset_slow()
            C.set_mode({'doc_de': che_do})
            if che_do == 'nhanh':
                C._cho = 0.3
            r = P._read_page_checked(0, (b.getvalue(), 600, 800), fig, _P(CHU), True, 'auto', 'http://x', 'k9', K3C)
            check(f'PDF→Word, 9Router đang chạy mà Claude đọc (chế độ {che_do}) → một trang một lượt, không phải ba',
                  len(luot_c) == 1 and not r['failed'], (luot_c, r))
    finally:
        C.read_page, P._vision_call_chain = goc_doc, goc_ch
        C.set_mode({})
        C.reset_slow()
        MC.reset()
    cam = os.path.join(TMP, 'cam.json')
    L403 = "[antigravity/gemini] [403]: HTTP 403 (reset after 12s)"

    def bat_lai():                                              # như vừa khởi động lại app
        MC._dead.clear(); MC._lan_403.clear(); MC.remember_in(cam)
    MC.remember_in(cam)
    MC.mark_dead('m/cam', L403, ttl=MC.cooldown_for(L403))
    MC.mark_dead('m/het', '503 hết lượt', ttl=MC.cooldown_for('503 All accounts unavailable (reset after 12s)'))
    check('403 lần đầu → chỉ nghỉ 10 phút (9Router có thể còn tài khoản khác tốt)', MC._dead['m/cam'][1] == MC.BAN_FIRST)
    MC._lan_403['m/cam'] -= 400
    MC._ghi_cam()
    bat_lai()
    check('… khởi động lại thì hỏi lại', not MC.is_dead('m/cam'))
    MC.mark_dead('m/cam', L403, ttl=MC.cooldown_for(L403))
    bat_lai()
    check('… vài phút sau vẫn 403 → bị cấm thật: nghỉ dài, nhớ qua lần khởi động lại; chỉ hết lượt thì không nhớ',
          MC.is_dead('m/cam') and MC._dead['m/cam'][1] == MC.BANNED_TTL and not MC.is_dead('m/het'))
    MC._dead.clear()
    MC.mark_ok('m/cam')
    MC.mark_dead('m/cam', L403, ttl=MC.cooldown_for(L403))
    check('… gọi được một lần → xoá án, 403 sau tính lại từ đầu', MC._dead['m/cam'][1] == MC.BAN_FIRST)
    MC.reset()
    bat_lai()
    check('Lưu Cài đặt / Kiểm tra 9Router → quên, thử lại ngay', not MC.is_dead('m/cam') and not MC._lan_403)
    MC._so_cam = None

    goc_pd = I.find_pandoc, I.pandoc_docx_to_markdown, I.pandoc_docx_to_html
    I.find_pandoc, I.pandoc_docx_to_html = lambda: 'pandoc', lambda *a: None
    I.pandoc_docx_to_markdown = lambda *a: ('\n\n'.join(f'Câu {n}. Hỏi số {n}?\n\nA. một\n\nB. hai' for n in range(1, 6)), [], {})
    nhap_word = lambda: I.import_docx_pandoc(os.path.join(TMP, 'a', 'b', 'de.docx'), K3)[0]      # noqa: E731
    for ten, luat, y in (('không gọi được AI', lambda k, m: NGAY, 'Không gọi được AI'),
                         ('AI trả lời bị cắt', lambda k, m: tra('{"sections": [{"type": "khac"', 'MAX_TOKENS'), 'bị cắt')):
        gia(luat)
        d = nhap_word()
        check(f'file Word, {ten} → tự tách đủ câu và báo Thầy', sum(len(s.questions) for s in d.sections) == 5
              and y in getattr(d, 'import_warning', ''), getattr(d, 'import_warning', ''))
    I.find_pandoc, I.pandoc_docx_to_markdown, I.pandoc_docx_to_html = goc_pd

    print('J. PDF→Word: hết khóa Gemini → Claude')
    buf = io.BytesIO()
    PImage.new('RGB', (1786, 2526), 'white').save(buf, 'PNG')
    PNG = buf.getvalue()
    doc_claude.clear()

    def _read_trang(prompt, images, key, viec):
        doc_claude.append((prompt, images, key, viec))
        C._calls[viec] = C.count(viec) + 1
        w, h = PImage.open(io.BytesIO(base64.b64decode(images[0][1]))).size
        return ('{"markdown": "Trang {{FIGURE_1}}", "figures": [{"id": 1, "box_2d": [%d, %d, %d, %d]}, '
                '{"id": 2, "bbox": [%d, 0, %d, %d]}]}' % (h // 10, w // 5, h // 2, w, w // 4, w // 2, h)), False
    C.read = _read_trang
    gia(lambda k, m: NGAY)
    out = P._vision_call('auto', PNG, P._SCAN_PROMPT, gemini_api_key=K3C)
    check('Claude đọc trang đúng 1 lần', len(doc_claude) == 1 and doc_claude[0][2:] == ('sk-ant-abc', 'pdf'))
    w, h = PImage.open(io.BytesIO(base64.b64decode(doc_claude[0][1][0][1]))).size
    check('ảnh gửi đi vừa cỡ Claude nhìn thấy, đúng tỉ lệ', max(w, h) <= 2576 and abs(w / h - 1786 / 2526) < 0.002
          and -(-w // 28) * -(-h // 28) <= 4784 and w > 1500, (w, h))
    check('dặn ghi toạ độ bằng pixel, đúng cỡ ảnh', f'rộng {w} pixel, cao {h} pixel' in doc_claude[0][0])
    figs = json.loads(out)['figures']
    kh = [P._fig_bbox_pct(f) for f in figs]
    check('toạ độ pixel đổi đúng về đơn vị của bộ đọc trang',
          all(abs(a - b) < 0.3 for a, b in zip(kh[0], [20, 10, 100, 50]))
          and all(abs(a - b) < 0.3 for a, b in zip(kh[1], [25, 0, 50, 100])), kh)
    doc_claude.clear()
    P._vision_call('auto', PNG, P._NOTEBOOKLM_PROMPT, gemini_api_key=K3C)
    check('lời dặn không có toạ độ thì không thêm gì', doc_claude[0][0] == P._NOTEBOOKLM_PROMPT)
    doc_claude.clear()
    check('lượt đọc lại bằng model đích danh → không gọi Claude',
          loi(P._vision_call, config.GEMINI_DIRECT_MODELS[0], PNG, 'p', gemini_api_key=K3C) and not doc_claude)
    gia(lambda k, m: tra('', 'RECITATION'))
    check('Google chặn trang → không gọi Claude',
          isinstance(loi(P._vision_call, 'auto', PNG, 'p', gemini_api_key=K3C), P.VisionBlocked) and not doc_claude)
    cf, G._send = [], lambda k, m, c, system, config, timeout: (cf.append(config), tra('x'))[1]
    for loi_dan in (P._NOTEBOOKLM_PROMPT, P._SCAN_PROMPT):
        P._vision_call('auto', PNG, loi_dan, gemini_api_key=K3)
    check('PDF→Markdown không ép JSON (từng bị bọc {"page_content": …}); đọc trang cho Word vẫn ép',
          ['response_mime_type' in c for c in cf] == [False, True], cf)
    time.sleep, ngu[:] = _ngu, []
    gia(lambda k, m: PHUT if len(sent) <= 6 else tra('đọc bằng Gemini'))
    out = P._vision_call('auto', PNG, 'p', gemini_api_key=K3C)
    time.sleep = goc_sleep
    check('chỉ vướng giới hạn theo phút → chờ khóa Gemini, không tốn tiền Claude',
          out == 'đọc bằng Gemini' and not doc_claude and len(ngu) == 2, (out, ngu))
    gia(lambda k, m: NGAY)
    C.read = lambda *a: ('nửa chừng', True)
    e = loi(P._vision_call, 'auto', PNG, 'p', gemini_api_key=K3C)
    check('Claude bị cắt giữa chừng → đọc lại theo nửa trang như cũ', isinstance(e, P.VisionTruncated), e)

    print('K. Gọi Claude')
    import anthropic
    goc_anth, req = anthropic.Anthropic, []

    class _St:
        def __init__(self, kw):
            req.append(kw)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get_final_message(self):
            return NS(content=[NS(type='thinking', thinking=''), NS(type='text', text=' {"a": 1} ')],
                      stop_reason='end_turn', usage=NS(input_tokens=10, output_tokens=5))
    anthropic.Anthropic = lambda **k: NS(messages=NS(stream=lambda **kw: _St(kw)))
    C.read = goc_read
    try:
        n = C.count('nhap')
        out = C.read('LỜI DẶN', [('image/jpeg', 'QUJD')], 'sk-ant-abc', 'nhap')
        C.read('LỜI DẶN', [('image/jpeg', 'QUJD')] * 2, 'sk-ant-abc', 'nhap')
        C.read('LỜI DẶN', [('image/jpeg', 'QUJD')], 'sk-ant-abc', 'p2w')
    finally:
        anthropic.Anthropic = goc_anth
    c = req[0]['messages'][0]['content']
    check('đúng model trong config, ảnh trước lời dặn sau, bỏ khối suy nghĩ',
          out == ('{"a": 1}', False) and req[0]['model'] == config.CLAUDE_MODEL_READ
          and [x['type'] for x in c] == ['image', 'text'] and c[1]['text'].startswith('LỜI DẶN'), req)
    dan = [r['messages'][0]['content'][-1]['text'] for r in req]
    check('nhắc riêng cho Claude khi nhập đề: cả đề thì đọc quá chữ HẾT, một trang thì không nhắc; PDF→Word giữ nguyên',
          ['"HẾT"' in x for x in dan] == [False, True, False] and ['Chép nguyên văn' in x for x in dan] == [True, True, False]
          and dan[2] == 'LỜI DẶN', dan)
    check('đếm số lượt để báo Thầy', C.count('nhap') == n + 2)

    print('L. Trang Cài đặt')
    import app as APPM
    kho = {'gemini_api_key': 'AIzaCU', 'claude_api_key': 'sk-ant-abc', 'niner_router_key': '', 'save_dir': TMP,
           'onedrive_dir': '', 'gdrive_dir': '', 'niner_router_url': 'http://x/v1'}
    APPM.get_settings = lambda: dict(kho)
    APPM.update_settings = lambda d: kho.update({k: str(v) for k, v in d.items()})
    APPM.check_internet = lambda: True
    web = APPM.app.test_client()
    luu = lambda **k: web.put('/api/settings', json=k)                              # noqa: E731
    gia(lambda k, m: NGAY)
    loi(G.generate, 'AIzaCU', 'gemini-x', 'p')
    luu(gemini_api_key='***', gemini_api_key_2=' AQ.HAI \n', gemini_api_key_3='')
    check('thêm khóa 2: khóa 1 giữ nguyên, bỏ khoảng trắng thừa',
          (kho['gemini_api_key'], kho['gemini_api_key_2'], kho['gemini_api_key_3']) == ('AIzaCU', 'AQ.HAI', ''), kho)
    check('lưu xong → quên trạng thái hết lượt cũ', not G._rest)
    s = web.get('/api/settings').get_json()
    check('máy chủ không trả khóa ra ngoài', (s['gemini_api_key'], s['gemini_api_key_2'], s['gemini_api_key_3'])
          == ('***', '***', ''), s)
    luu(gemini_api_key='***AIzaMOI', gemini_api_key_2='')
    check('dán chèn vào ô đang hiện *** vẫn ra đúng khóa; ô trống = giữ khóa cũ',
          (kho['gemini_api_key'], kho['gemini_api_key_2']) == ('AIzaMOI', 'AQ.HAI'), kho)
    luu(gemini_api_key_2='', bo_khoa=['gemini_api_key_2', 'save_dir'])
    check('bấm Bỏ rồi Lưu → bỏ đúng khóa đó; không bỏ được trường khác', kho['gemini_api_key_2'] == '' and kho['save_dir'] == TMP)
    kho['gemini_api_key_2'] = 'AQ.HAI'

    thu = lambda **k: web.post('/api/settings/test-ai', json={'type': 'gemini', **k}).get_json()  # noqa: E731
    gia(lambda k, m: None)
    r = thu(key='***', field='gemini_api_key_2')
    check('Kiểm tra ô 2 dùng khóa đã lưu của ô 2', r['ok'] and sent == [('AQ.HAI', config.GEMINI_DIRECT_MODELS[0])]
          and r['message'] == 'Khóa 2 chạy tốt (gemini-3.8-flash).', (r, sent))
    thu(key=' AQ.MOI ', field='gemini_api_key_3')
    check('Kiểm tra khóa vừa dán, chưa lưu', sent[-1][0] == 'AQ.MOI' and 'AQ.MOI' not in kho.values())
    ds, config.GEMINI_DIRECT_MODELS = config.GEMINI_DIRECT_MODELS, [*config.GEMINI_DIRECT_MODELS, 'gemini-du-phong']
    gia(lambda k, m: NGAY if m == ds[0] else None)
    r = thu(key='***', field='gemini_api_key')
    check('có model dự phòng trong config: nói rõ đang tạm dùng model nào', r['ok'] and 'Khóa 1' in r['message']
          and 'gemini-du-phong' in r['message'], r)
    config.GEMINI_DIRECT_MODELS = ds
    nhan = []
    G.accepted = lambda k, m: (nhan.append((k, m)), k == 'AQ.DUNG')[1]
    gia(lambda k, m: BAN)
    r = thu(key='AQ.DUNG', field='gemini_api_key_2')
    check('Google quá tải nhưng khóa đúng → báo khóa đúng, chỉ gửi một lượt', r['ok'] and 'Khóa 2 đúng' in r['message']
          and nhan == [('AQ.DUNG', config.GEMINI_DIRECT_MODELS[0])] and len(sent) == 1, (r, nhan, sent))
    for cau, y in ((SAI, 'dán đủ ký tự'), (LO, 'bị lộ'), (NGAY, 'có lại'), (BAN, 'quá tải'), ('403 lạ', '403 lạ')):
        gia(lambda k, m: cau)
        r = thu(key='AIzaMOT', field='gemini_api_key')
        check(f'báo lỗi dễ hiểu: {y}', not r['ok'] and y in r['message'] and 'AIzaMOT' not in r['message'], r)

    kho.update(gemini_api_key='AIzaCU', gemini_api_key_2='', gemini_api_key_3='', claude_api_key='')
    gia(lambda k, m: None)
    MC.mark_dead(config.GEMINI_DIRECT_MODELS[0], 'khóa cũ hết lượt', ttl=1800)
    r = thu(key='AQ.HAI', field='gemini_api_key_2', luu=True)
    check('khóa vừa dán chạy tốt → lưu luôn, không đợi bấm Lưu', r.get('da_luu') and kho['gemini_api_key_2'] == 'AQ.HAI'
          and r['message'].endswith('Đã lưu.') and 'dung' not in r, r)
    check('… và PDF→Word dùng lại Gemini ngay, thôi bỏ qua', P._direct_models() == list(config.GEMINI_DIRECT_MODELS))
    r = thu(key='***', field='gemini_api_key_2', luu=True)
    check('kiểm tra khóa đã lưu → không ghi gì', 'da_luu' not in r and r['ok'], r)
    r = thu(key='AQ.HAI', field='gemini_api_key_3', luu=True)
    check('dán trùng khóa ở ô khác → báo, không lưu', not r['ok'] and 'trùng với Khóa 2' in r['message']
          and not kho['gemini_api_key_3'], r)
    gia(lambda k, m: NGAY)
    r = thu(key='AIzaBA', field='gemini_api_key_3', luu=True)
    check('khóa đúng nhưng đang hết lượt → vẫn lưu', r.get('da_luu') and kho['gemini_api_key_3'] == 'AIzaBA', r)
    gia(lambda k, m: SAI)
    r = thu(key='AIzaSAI', field='gemini_api_key', luu=True)
    check('khóa sai → giữ khóa cũ', 'da_luu' not in r and kho['gemini_api_key'] == 'AIzaCU', r)

    print('M. Báo Thầy khi đã dùng khóa Claude')
    kho.update(claude_api_key='sk-ant-abc')
    APPM.UPLOAD_DIR = APPM.EXPORT_DIR = TMP
    C.read = _read
    gia(lambda k, m: NGAY)
    buf = io.BytesIO()
    PImage.new('RGB', (60, 60), 'white').save(buf, 'PNG')
    nhap = lambda: web.post('/api/import', data={'file': (io.BytesIO(buf.getvalue()), 'de.png')},  # noqa: E731
                            content_type='multipart/form-data').get_json()
    r = nhap()
    check('Nhập đề bằng Claude → thông báo có tính tiền', r.get('success') and 'khóa Claude' in r['import_warning'], r)
    gia(lambda k, m: tra(_read('', [], '', 'x')[0]))
    r = nhap()
    check('Gemini đọc được → không báo gì', r.get('success') and r['import_warning'] == '', r.get('import_warning'))

    C.read = lambda p, im, k, v: (C._calls.__setitem__(v, C.count(v) + 1), ('Nội dung trang đọc bằng Claude.', False))[1]
    gia(lambda k, m: NGAY)
    dua = []       # luồng chuyển PDF của app lấy hàm một lần lúc khởi động → thay từ trước
    P.convert_pdf_to_word = lambda *a, **k: (dua.append(k.get('gemini_api_key')), 1 / 0)
    with open(os.path.join(APP, 'test_data', 'model_bench', 'de_chu_28cau.pdf'), 'rb') as f:
        j = web.post('/api/pdf-to-word', data={'files': (f, 'de.pdf'), 'output': 'markdown', 'page_range': '1-2'},
                     content_type='multipart/form-data').get_json()
    for _ in range(100):
        d = web.get('/api/pdf-to-word/status/' + j['job_id']).get_json()
        if d['all_done']:
            break
        time.sleep(0.2)
    f0 = d['files'][0]
    check('PDF: báo số lượt đọc bằng Claude', f0['status'] == 'done' and '2 lượt đọc bằng khóa Claude' in f0['tinh_tien']
          and 'tính tiền' in f0['tinh_tien'], f0)
    check('file ra có nội dung Claude đọc', 'đọc bằng Claude' in open(os.path.join(TMP, 'de.md'), encoding='utf-8').read())

    A._call_claude, APPM.save_ai_history = _claude, lambda *a, **k: None
    kho['model_theory'] = kho['model_exercise'] = config.GEMINI_DIRECT_MODELS[0]
    mot = Document(title='t', sections=[Section(type='khac', label='', questions=[
        Question(number=7, text='Đơn vị của lực là', options=['A. N', 'B. J'])])]).to_dict()
    giai1 = lambda: web.post('/api/ai/solve', json={'document': mot}).get_json()   # noqa: E731
    gia(lambda k, m: NGAY)
    r = giai1()
    check('giải MỘT câu bằng khóa Claude → cũng báo có tính tiền', len(r['solutions']) == 1
          and ['tính tiền' in x for x in r['notices']] == [True], r)
    gia(lambda k, m: tra('[CÂU 1] Chọn A'))
    check('… Gemini giải được thì không báo gì', giai1()['notices'] == [] and len(sent) == 1)
    kho.update(gemini_api_key='AIzaCU', gemini_api_key_2='AQ.HAI', gemini_api_key_3='', niner_router_key='')
    for ten, duong in (('Giải toàn đề', 'solve/stream'), ('Giải một câu', 'solve'), ('Nhận xét đề', 'review'),
                       ('Mức độ', 'levels')):
        claude.clear()
        gia(lambda k, m: NGAY)
        web.post('/api/ai/' + duong, json={'document': mot}).get_data()
        check(f'{ten}: hỏi đủ các khóa Gemini rồi mới sang khóa Claude', {k for k, _ in sent} == {'AIzaCU', 'AQ.HAI'}
              and claude and claude[0][1] == 'sk-ant-abc', (sent, claude))
    A._call_claude = goc_claude
    with open(CHU, 'rb') as f:
        j = web.post('/api/pdf-to-word', data={'files': (f, 'de.pdf'), 'output': 'word', 'allow_large': '1'},
                     content_type='multipart/form-data').get_json()
    for _ in range(100):
        if web.get('/api/pdf-to-word/status/' + j['job_id']).get_json()['all_done']:
            break
        time.sleep(0.1)
    check('PDF→Word nhận đủ các khóa Gemini kèm khóa Claude', dua and G.split(dua[0]) == ['AIzaCU', 'AQ.HAI']
          and G.claude_key(dua[0]) == 'sk-ant-abc')
    rq = __import__('requests')
    goc_get, rq.get = rq.get, lambda *a, **k: NS(status_code=200, json=lambda: {'data': []})
    MC.reset(); MC.mark_router_down('thử')
    web.get('/api/check-9router')
    rq.get = goc_get
    check('bấm Kiểm tra 9Router thấy đang chạy → dùng lại ngay', not MC.router_down())
    goc_post, rq.post = rq.post, lambda *a, **k: NS(status_code=200, text='{"choices": [{"message": {"content": "Vật lý"}}]}')
    MC.mark_router_down('thử')
    r = web.post('/api/settings/test-ai', json={'type': 'niner', 'key': 'k9'}).get_json()
    rq.post = goc_post
    check('… nút Kiểm tra cạnh ô khóa 9Router cũng vậy', r['ok'] and not MC.router_down(), r)
    import anthropic
    goc_an = anthropic.Anthropic
    for loi_cl, y in (("Error code: 400 - 'Your credit balance is too low to access the Anthropic API.'", 'hết tiền'),
                      ("Error code: 401 - {'type': 'authentication_error', 'message': 'invalid x-api-key'}", 'không nhận khóa')):
        anthropic.Anthropic = lambda **k: NS(messages=NS(create=lambda **k: (_ for _ in ()).throw(RuntimeError(loi_cl))))
        r = web.post('/api/settings/test-ai', json={'type': 'claude', 'key': 'sk-ant-abc', 'luu': True}).get_json()
        check(f'kiểm tra khóa Claude, báo lỗi dễ hiểu: {y}', not r['ok'] and y in r['message'], r)
    anthropic.Anthropic = goc_an

    print('N. Giao diện')
    html = open(os.path.join(APP, 'templates', 'index.html'), encoding='utf-8').read()
    js = open(os.path.join(APP, 'static', 'app.js'), encoding='utf-8').read()
    o = re.search(r'const KHOA_GEMINI = \[(.*?)\];', js, re.S).group(1)
    check('ô nhập trên trang khớp trường ở máy chủ', tuple(re.findall(r"'(gemini_api_key\w*)'", o)) == G.KEY_FIELDS
          and all(f'id="{i}"' in html for i in re.findall(r"'(set-gemini[-\d]*)'", o)))
    check('cả ba nút gọi AI giải / nhận xét / mức độ đều hiện câu báo tính tiền',
          js.count('(data.notices || []).forEach(t => showToast(t') == 2 and "event.type === 'notice'" in js
          and "ev.type === 'notice'" in js)
    check('hai bảng chuyển PDF đều hiện dòng có tính tiền', js.count('p2wTinhTien(list, f);') == 2 and 'f.tinh_tien' in js)
    check('danh sách chọn model có model chính của khóa trực tiếp',
          html.count(f'<option value="{config.GEMINI_DIRECT_MODELS[0]}">') == 2)
finally:
    G._send, time.sleep, I.IMG_DIR = goc_send, goc_sleep, goc_img
    shutil.rmtree(TMP, ignore_errors=True)

print(f'{ok} PASS, {fail} FAIL')
sys.stdout.flush()
os._exit(1 if fail else 0)      # luồng chuyển PDF của app chạy mãi, không chờ nó
