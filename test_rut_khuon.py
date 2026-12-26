# -*- coding: utf-8 -*-
"""Tạo câu tương tự, đổi số liệu — giai đoạn 1: core/rut_khuon.py, core/soat_loi_giai.py, bảng "khuon", ba điểm cuối
/api/tuongtu/*. AI GIẢ: không gọi mạng, không đụng cơ sở dữ liệu của app.

    python test_rut_khuon.py

Người giải lại giả ở đây tự đọc số trên đề mới rồi tính bằng công thức viết riêng, không nhìn khuôn.
"""
import copy
import json
import os
import re
import shutil
import sys
import tempfile
from contextlib import closing

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

import config
TMP = tempfile.mkdtemp(prefix='test_rut_khuon_')
config.DB_PATH = os.path.join(TMP, 'thu.db')
config.UPLOAD_DIR = TMP

from core import db, rut_khuon as R, soat_loi_giai as S, tuong_tu as T
from core.document_model import Document, Image, Question, Section
db.DB_PATH = config.DB_PATH
db.init_db()

ok = fail = 0


def check(ten, dk, them=''):
    global ok, fail
    ok, fail = ok + bool(dk), fail + (not dk)
    print(('  đạt  ' if dk else '  HỎNG ') + ten + ('' if dk else f'  → {them}'))


# ── hai câu mẫu (tự soạn, cũng là ví dụ trong lời dặn) ───────────────────────
LX, NC = R._VD1, R._VD2                                     # lò xo (trắc nghiệm, A đúng) · đun nước (trả lời ngắn, 40)
TL = 'Một ô tô đang chạy với tốc độ 72 km/h thì hãm phanh, chuyển động chậm dần đều và dừng lại sau 8 s. Tính độ lớn gia tốc của xe.'
TL_AI = {'giu_nguyen': '', 'ten': 'Hãm phanh', 'hang_so': [], 'bo': [], 'thuc_te': [], 'giu_so': [], 'nhieu': [],
         'bien': [{'ten': 'v0', 'goc': 72, 'don_vi': 'km/h', 'dl': '', 'gia_tri': [36, 45, 54, 72, 90], 'hai_dau': False, 'khoa': ''},
                  {'ten': 'a', 'goc': 2.5, 'don_vi': 'm/s²', 'dl': '', 'gia_tri': [1.25, 2, 2.5, 5], 'hai_dau': False, 'khoa': ''}],
         'suy_ra': [{'ten': 't', 'bt': 'v0/a', 'don_vi': 's', 'chu': []}], 'rang_buoc': ['t<=20'],
         'thay': [{'tim': 'tốc độ 72 km', 'bang': 'tốc độ {{v0}} km'}, {'tim': 'sau 8 s', 'bang': 'sau {{t}} s'}],
         'mau': 'Độ lớn gia tốc của xe là {{a}} m/s²', 'loi_giai': '$v_0 = {{v0}}\\mathrm{km/h} = {{v0@m/s}}\\mathrm{m/s}$.\n$a = \\frac{{{v0@m/s}}}{{{t}}} = {{a}}\\mathrm{m/s}^2$.'}


def tai_lieu(de, loai, da='', giai='', **kw):
    d = de.split('\n')
    q = Question(id='q1', number=3, text=d[0], options=d[1:], correct_answer=da, ai_solution=giai, **kw)
    return Document(title='Thử', sections=[Section(type=loai, questions=[q])])


D_LX = tai_lieu(LX['de'], 'trac_nghiem_lua_chon', 'A')
D_NC = tai_lieu(NC['de'], 'tra_loi_ngan', '40')
D_TL = tai_lieu(TL, 'tu_luan', giai='$a = 20/8 = 2,5$ m/s²')
GOC = {n: R.xet(d, 'q1')[0] for n, d in (('lx', D_LX), ('nc', D_NC), ('tl', D_TL))}
AI = {'lx': LX['json'], 'nc': NC['json'], 'tl': TL_AI}


def lap(n, pha=None):
    x = copy.deepcopy(AI[n])
    if pha:
        pha(x)
    try:
        return R.thu(R.lap_khuon(x, GOC[n], 'ma')[0], GOC[n])
    except T.LoiKhuon as e:
        return {'trang_thai': 'loi', 'loi': [str(e)]}


class Duong:
    """Đường gọi AI giả: trả lần lượt các câu đã soạn (chuỗi, dict, hàm nhận lời hỏi), nhớ mọi lời hỏi."""

    def __init__(self, *tra):
        self.tra, self.hoi, self.notices = list(tra), [], []

    def call(self, p):
        self.hoi.append(p)
        x = self.tra.pop(0)
        x = x(p) if callable(x) else x
        if isinstance(x, Exception):
            raise x
        return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)

    def used(self):
        return 'AI giả'


def rut(d, *tra, **kw):
    r = Duong(*tra)
    ev = list(R.rut(d, 'q1', route=r, **kw))
    return ev[-1], ev, r


print('A. Lắp khuôn từ câu trả lời của AI rồi thử')
for n, da in (('lx', 'A'), ('nc', '40'), ('tl', None)):
    r = lap(n)
    check(f'{n}: khuôn đúng thì đạt, dựng lại được câu gốc', r['trang_thai'] == 'dat' and (da is None or r['dap_an_goc'] == da), r['loi'])
kh = R.lap_khuon(copy.deepcopy(AI['nc']), GOC['nc'], 'ma')[0]
check('AI không chép lại đề: chữ ngoài các ô trống giữ nguyên từng kí tự',
      re.sub(r'\{\{chat\}\}', 'nước', re.sub(r'\{\{(?!chat)[^{}]*\}\}', '#', kh['de'])) == re.sub(r'42(?= kJ)|0,5|20(?=\^)|4200', '#', T.nfc(GOC['nc']['text'])), kh['de'])


def sua(ds, ten, **kw):
    next(x for x in ds if x['ten'] == ten).update(kw)


PHA = [
    ('lx', 'công thức đáp án sai', lambda x: sua(x['suy_ra'], 'x', bt='m2*g/k')),
    ('lx', 'công thức gõ cứng số của đề gốc', lambda x: sua(x['suy_ra'], 'x', bt='abs(0.5-m1)*g/k')),
    ('lx', 'chỉ hai lỗi học sinh, không đủ ba phương án sai', lambda x: x.update(nhieu=x['nhieu'][:2])),
    ('lx', 'bỏ quên một con số của đề', lambda x: x['thay'].pop(1)),
    ('lx', '"tim" không có trong đề', lambda x: x['thay'][0].update(tim='độ cứng 120 N/m')),
    ('lx', 'ô trống gọi tên chưa khai', lambda x: x['thay'][0].update(bang='độ cứng {{kk}} N/m')),
    ('lx', '"bang" sửa cả chữ của đề', lambda x: x['thay'][0].update(bang='độ mềm {{k}} N/m')),
    ('lx', 'biểu thức gọi hàm ngoài danh sách', lambda x: sua(x['suy_ra'], 'x', bt='__import__("os").getcwd()')),
    ('lx', 'lời giải tính sai', lambda x: x.update(loi_giai=x['loi_giai'].replace('.10}', '.20}'))),
    ('lx', 'lời giải không ra tới đáp án', lambda x: x.update(loi_giai='Áp dụng định luật Hooke.')),
    ('nc', 'đơn vị khai sai', lambda x: sua(x['bien'], 'm', don_vi='g')),
    ('nc', 'thiếu lời giải', lambda x: x.update(loi_giai='')),
    ('tl', 'câu tự luận: đáp án khác lời giải đang có', lambda x: (sua(x['bien'], 'a', goc=1.25), sua(x['suy_ra'], 't', bt='v0/a/2'))),
]
for n, ten, pha in PHA:
    r = lap(n, pha)
    check(f'{n}: {ten} → báo lỗi', r['trang_thai'] == 'loi' and r['loi'], r)
x = copy.deepcopy(LX['json'])
sua(x['bien'], 'm2', goc=400)
check('AI khai nhầm số gốc: mã lấy đúng con số in trong đề', next(b for b in R.lap_khuon(x, GOC['lx'], 'ma')[0]['bien'] if b['ten'] == 'm2')['goc'] == 500)
g2 = dict(GOC['lx'], correct_answer='B')
check('Thầy đánh dấu đáp án khác khuôn tính ra → báo lỗi', R.thu(R.lap_khuon(copy.deepcopy(LX['json']), g2, 'ma')[0], g2)['trang_thai'] == 'loi')
for x in (None, [], {}, {'bien': 'abc'}, {'bien': [1, 2], 'thay': None, 'mau': 5}):
    try:
        R.lap_khuon(x, GOC['lx'], 'ma')
        ra = 'không báo'
    except T.LoiKhuon:
        ra = ''
    except Exception as e:  # noqa: BLE001
        ra = type(e).__name__
    check(f'câu trả lời lạ {str(x)[:30]!r} → lỗi khuôn, không làm app dừng', ra == '', ra)

print('B. Hỏi AI, hỏi lại một lần, lưu kho')
sai = copy.deepcopy(LX['json'])
sua(sai['suy_ra'], 'x', bt='m2*g/k')
kq, ev, r = rut(D_LX, LX['json'])
check('đúng ngay: một lượt, có báo từng bước', kq['trang_thai'] == 'dat' and kq['luot'] == 1 and len(r.hoi) == 1 and any(e['type'] == 'buoc' for e in ev), kq)
BAM = kq['bam']
check('lời hỏi có đề, có đáp án Thầy đánh dấu', '<de>' in r.hoi[0][1] and 'Đáp án đúng giáo viên ghi: A' in r.hoi[0][1])
kq, _, r = rut(D_LX)
check('hỏi lại câu đó: lấy khuôn trong kho, 0 lượt AI', kq['trang_thai'] == 'dat' and kq['tu_kho'] and not r.hoi)
d2 = tai_lieu(LX['de'].replace('100 N/m', '100  N/m').replace('Một', '  Một'), 'trac_nghiem_lua_chon', 'A')
check('nhập lại đề, khác khoảng trắng: vẫn khuôn cũ', rut(d2)[0]['bam'] == BAM)
check('sửa một con số của đề: khoá khác', R.bam_cau(R.xet(tai_lieu(LX['de'].replace('500 g', '600 g'), 'trac_nghiem_lua_chon', 'A'), 'q1')[0]) != BAM)
kq, _, r = rut(D_LX, LX['json'], force=True)
check('Thầy bảo viết lại: có gọi AI', len(r.hoi) == 1 and not kq['tu_kho'])
kq, _, r = rut(D_LX, sai, LX['json'], force=True)
check('sai lần đầu: hỏi lại đúng một lần kèm lỗi và khuôn cũ', kq['trang_thai'] == 'dat' and kq['luot'] == 2 and 'MÁY THỬ THẤY LỖI' in r.hoi[1][1] and '"bt": "m2*g/k"' in r.hoi[1][1], kq)
kq, _, r = rut(D_LX, 'xin lỗi, tôi không làm được', LX['json'], force=True)
check('lần đầu trả chữ thường thay vì JSON: hỏi lại', kq['trang_thai'] == 'dat' and len(r.hoi) == 2)
kq, _, r = rut(D_LX, sai, sai, force=True)
check('nhờ viết lại mà sai cả hai lần: giữ khuôn cũ đang tốt, nói rõ vì sao', kq['trang_thai'] == 'dat' and 'giữ khuôn cũ' in ' '.join(kq['nhac']) and len(r.hoi) == 2 and len(R.sinh_dot(BAM)['cau']) == 4, kq)
with closing(db.get_conn()) as _c:
    _c.execute('DELETE FROM khuon'), _c.commit()
kq, _, r = rut(D_LX, sai, sai, force=True)
check('sai cả hai lần: dừng và báo lí do', kq['trang_thai'] == 'loi' and kq['loi'] and len(r.hoi) == 2, kq)
try:
    R.sinh_dot(BAM)
    ra = 'vẫn sinh'
except T.LoiKhuon:
    ra = ''
check('khuôn hỏng không sinh được câu nào', ra == '', ra)
kq, _, r = rut(D_LX)
check('lỗi cũng được nhớ: mở lại không tốn lượt AI', kq['trang_thai'] == 'loi' and not r.hoi)
kq, _, r = rut(D_LX, {**LX['json'], 'giu_nguyen': 'đề gốc thiếu dữ kiện'}, force=True)
check('AI báo nên giữ nguyên: một lượt, nói lại lí do', kq['trang_thai'] == 'giu_nguyen' and len(r.hoi) == 1 and 'thiếu dữ kiện' in ' '.join(kq['nhac']), kq)
try:
    rut(D_LX, RuntimeError('hết lượt'), force=True)
    ra = 'nuốt lỗi'
except RuntimeError:
    ra = ''
check('mọi khóa đều hỏng: báo lỗi, không ghi đè khuôn trong kho', ra == '' and db.get_khuon(BAM)['trang_thai'] == 'giu_nguyen')
rut(D_LX, LX['json'], force=True)
r = db.get_khuon(BAM)
r['khuon']['hang_so'] = {'g': 9}
db.save_khuon(BAM, r['cau_goc'], r['khuon'], 'dat', r['ket_qua'], 'x')
kq, _, r = rut(D_LX, LX['json'])
check('khuôn trong kho không còn đạt (kho đại lượng đã sửa): tự viết lại', kq['trang_thai'] == 'dat' and len(r.hoi) == 1 and not kq['tu_kho'], kq)
for n, d in (('nc', D_NC), ('tl', D_TL)):
    check(f'{n}: lưu được', rut(d, AI[n])[0]['trang_thai'] == 'dat')
B_NC, B_TL = R.bam_cau(GOC['nc']), R.bam_cau(GOC['tl'])

print('C. Câu chưa làm được thì từ chối trước khi hỏi AI')
hinh = Image(id='h', filename='h.png', width=10, height=10)
TU_CHOI = [
    ('Đúng–Sai toàn phát biểu chữ', Document(sections=[Section(type='dung_sai', questions=[Question(id='q1', text='Xét vật rơi tự do.', sub_items=['a) Vật chuyển động nhanh dần đều.', 'b) Gia tốc hướng lên.', 'c) Cơ năng bảo toàn.', 'd) Vận tốc không đổi.'])])]), 'con số'),
    ('Đúng–Sai thiếu ý', Document(sections=[Section(type='dung_sai', questions=[Question(id='q1', text='Vật nặng 2 kg rơi.', sub_items=['a) P = 20 N.', 'b) P = 2 N.'])])]), 'bốn ý'),
    ('có hình', tai_lieu(LX['de'], 'trac_nghiem_lua_chon', 'A', images=[hinh]), 'hình'),
    ('hình ở phương án', tai_lieu(LX['de'], 'trac_nghiem_lua_chon', 'A', option_images=[[hinh], [], [], []]), 'hình'),
    ('nhắc tới hình đã mất', tai_lieu('Cho mạch như hình vẽ, R = 5 Ω. Tính I.', 'tu_luan'), 'hình'),
    ('câu ghép mất đoạn dữ liệu', tai_lieu(TL, 'tu_luan', group_id='g1'), 'câu ghép'),
    ('câu ghép chỉ còn một câu', tai_lieu('Tính gia tốc.', 'tu_luan', group_id='g1', shared_context='Xe chạy 72 km/h thì hãm phanh, dừng sau 8 s.'), 'Bỏ ghép'),
    ('câu ghép, dữ liệu chung có hình', tai_lieu('Tính gia tốc.', 'tu_luan', group_id='g1', shared_context='Xe chạy 72 km/h.', shared_images=[Image(id='h', filename='h.png', width=10, height=10)]), 'hình'),
    ('bảng số liệu', tai_lieu('Cho bảng', 'tu_luan'), 'số'),
    ('định tính', tai_lieu('Vì sao nước đá nổi trên mặt nước?', 'tu_luan'), 'con số'),
]
next(d for t, d, _ in TU_CHOI if t == 'bảng số liệu').sections[0].questions[0].text = 'Số liệu đo được:\n| t (s) | 1 | 2 |\n|---|---|---|\n| s (m) | 5 | 20 |\nTính g.'
for ten, d, chu in TU_CHOI:
    kq, _, r = rut(d)
    check(f'{ten}: giữ câu gốc, có lí do, 0 lượt AI', kq['trang_thai'] == 'giu_nguyen' and not kq['bam'] and chu in ' '.join(kq['nhac']) and not r.hoi, kq)
check('mã câu không có trong tài liệu: không làm app dừng', list(R.rut(D_LX, 'khong_co', route=Duong()))[-1]['trang_thai'] == 'giu_nguyen')

print('D. Sinh câu mới')


def so(s):
    return [float(x.replace(',', '.')) for x in re.findall(r'(?<![\w,.])\d+(?:,\d+)?', s)]


def giai_lx(de):
    k, m1, _, m2 = so(de)
    return ('thấp hơn' if m2 > m1 else 'cao hơn'), abs(m2 - m1) / 1000 * 10 / k * 100


def giai_nc(de):
    q, m, t1, c = so(de)[:4]
    return t1 + q * 1000 / m / c


dot = [R.sinh_dot(BAM, i) for i in range(3)]
cau = [c for d in dot for c in d['cau']]
check('ba đợt, mỗi đợt 4 câu, không trùng câu nào', [len(d['cau']) for d in dot] == [4, 4, 4] and len({c['text'] for c in cau}) == 12)
check('gọi lại ra đúng các câu đó', R.sinh_dot(BAM, 1)['cau'] == dot[1]['cau'])
dung = [c for c in cau if (lambda h, x, o: h in o and abs(so(o)[0] - x) < .02 * x)(*giai_lx(c['text']), c['options']['ABCD'.index(c['correct_answer'])])]
check('đáp án đúng khi giải riêng từ chữ trên đề mới', len(dung) == 12)
check('bốn phương án khác nhau, mỗi phương án sai có tên lỗi', all(len({o[2:] for o in c['options']}) == 4 and sum(map(bool, c['loi_nhieu'])) == 3 for c in cau))
check('chữ của đề ngoài các con số giữ nguyên', all(re.sub(r'\d+(?:,\d+)?', '#', c['text']) == re.sub(r'\d+(?:,\d+)?', '#', T.nfc(LX['de'].split('\n')[0])) for c in cau))


def tran(s):
    return re.sub(r'\\htmlClass\{so-doi\}\{([^{}]*)\}', r'\1', s).replace('⟦', '').replace('⟧', '')


check('bản tô màu bỏ màu đi thì đúng bằng chữ của câu', all(tran(c['to']['text']) == c['text'] and tran(c['to_goc']['text']) == T.nfc(LX['de'].split('\n')[0]) for c in cau))
c = cau[0]
check('chỉ tô con số thật sự đổi, hai cột tô cùng số chỗ', c['to']['text'].count('⟦') == c['to_goc']['text'].count('⟦') == sum(a != b for a, b in zip(so(c['text']), so(LX['de'].split('\n')[0]))), c['to'])
cn = R.sinh_dot(B_NC)['cau']
check('trả lời ngắn: đáp án đúng, không dài quá 4 ô', all(abs(giai_nc(c['text']) - float(c['correct_answer'].replace(',', '.'))) < .5 and len(c['correct_answer']) <= 4 for c in cn))
check('đổi chất thì tên chất và nhiệt dung riêng đi với nhau', all(('rượu' in c['text']) == ('2500' in c['text']) for c in cn + R.sinh_dot(B_NC, 1)['cau']))
ct = R.sinh_dot(B_TL)['cau']
check('tự luận: có đáp án, lời giải đổi theo số mới', all(c['dap_an'] and not c['correct_answer'] and not S.lech(c['ai_solution']) for c in ct))
k = T._khuon(db.get_khuon(BAM)['khuon'])
check('hỏi đợt vượt số bộ: trả rỗng và báo hết, không lặp lại', (lambda d: d['het'] and not d['cau'])(R.sinh_dot(BAM, k.so_bo() // 4 + 1)), k.so_bo())
kk = type('K', (), {'thay': lambda s, m, e: T._O.sub(lambda x: e[x.group(1)], m)})()
for mau, e, mong in ((r'\frac{({{a}}) + ({{b}})}{2}', {'a': '-8', 'b': '6'}, r'\frac{(-8) + 6}{2}'), ('({{a}}).({{b}})', {'a': '8', 'b': '-1'}, '8.(-1)'),
                     ('({{a}})^2', {'a': '3'}, '(3)^2'), ('2({{a}})', {'a': '3'}, '2(3)'), (r'\sin({{a}})', {'a': '30'}, r'\sin(30)'), ('5.({{a}})', {'a': r'2.10^{-6}'}, r'5.(2.10^{-6})')):
    check(f'ngoặc phòng số âm: {mau} → {mong}', kk.thay(T._bo_ngoac(kk, mau, e), e) == mong, kk.thay(T._bo_ngoac(kk, mau, e), e))

print('E. Giải lại: phiếu không lộ đáp án, mã so từng ô')
k = T._khuon(db.get_khuon(BAM)['khuon'])
MUC = [R.muc_cua(k, c['nguon_goc'])[0] for c in cau]
check('câu đưa đi giải lại đúng là câu Thầy thấy', all(m.c['text'] == c['text'] and m.c['options'] == c['options'] for m, c in zip(MUC, cau)))
chu = R.de_kiem(MUC[:4])
check('lời hỏi có đủ đề và phương án của 4 câu', all(c['text'][:40] in chu and all(o in chu for o in c['options']) for c in cau[:4]) and chu.count('PHIẾU ĐÁP ÁN') == 4)
check('không có đáp án, lời giải, tên lỗi, giá trị suy ra',
      not any(l and l in chu for c in cau[:4] for l in c['loi_nhieu']) and not any(d in chu for c in cau[:4] for d in c['ai_solution'].split('\n')) and 'correct' not in chu and '=> Chọn' not in chu)
check('phiếu để trống, ô chữ kèm các lựa chọn, có hằng số', '[1] [2] cm' in chu and '"cao hơn" / "thấp hơn"' in chu and 'g = 10' in chu, chu[:600])

h, x = giai_lx(cau[0]['text'])
A = cau[0]['correct_answer']
SO = [
    ('đúng cả', {'o': [{'bt': '', 'gt': h}, {'bt': '', 'gt': f'{x:.4g}'}], 'chon': A}, 'khop'),
    ('đúng, viết hoa, kèm đơn vị, dấu phẩy', {'o': [{'bt': '', 'gt': h.upper()}, {'bt': '', 'gt': f'{x:.4g}'.replace('.', ',') + ' cm'}], 'chon': A.lower()}, 'khop'),
    ('phép tính đúng nhưng AI bấm nhầm số', {'o': [{'bt': '', 'gt': h}, {'bt': f'{x!r}*2/2', 'gt': str(x * 10)}], 'chon': '?'}, 'khop'),
    ('số sai', {'o': [{'bt': '', 'gt': h}, {'bt': f'{x!r}*1.1', 'gt': str(x * 1.1)}], 'chon': A}, 'lech'),
    ('chữ sai', {'o': [{'bt': '', 'gt': 'cao hơn' if h == 'thấp hơn' else 'thấp hơn'}, {'bt': '', 'gt': str(x)}], 'chon': A}, 'lech'),
    ('chọn phương án khác', {'o': [{'bt': '', 'gt': h}, {'bt': '', 'gt': str(x)}], 'chon': 'ABCD'[('ABCD'.index(A) + 1) % 4]}, 'lech'),
    ('bỏ trống ô', {'o': [{'bt': '', 'gt': h}], 'chon': A}, 'lech'),
    ('khớp nhưng có nghi vấn', {'o': [{'bt': '', 'gt': h}, {'bt': '', 'gt': str(x)}], 'chon': A, 'nghi_van': 'chưa cho g'}, 'nghi_van'),
    ('nghi vấn ghi "không"', {'o': [{'bt': '', 'gt': h}, {'bt': '', 'gt': str(x)}], 'chon': A, 'nghi_van': 'Không có.'}, 'khop'),
    ('kiểu cũ: ô là chuỗi hoặc số trần', {'o': [h, x], 'chon': A}, 'khop'),
    ('phép tính độc hại bị bỏ, chỉ xét con số', {'o': [{'bt': '', 'gt': h}, {'bt': '__import__("os").system("dir")', 'gt': str(x)}], 'chon': A}, 'khop'),
    ('không trả lời', None, 'chua'),
]
for ten, tra, mong in SO:
    r = R.so_sanh(MUC[0], tra)
    check(f'{ten} → {mong}', r['kq'] == mong, r)


def nguoi_giai(p, lech=(), bo=()):
    """AI giả giải lại: đọc từng <de> trong lời hỏi, tính bằng công thức viết riêng."""
    ra = []
    for n, m in enumerate(re.findall(r'<de>\n(.*?)\n</de>', p[1], re.S), 1):
        if n in bo:
            continue
        d = m.split('\n')
        h, x = giai_lx(d[0])
        if n in lech:
            x *= 1.5
        chon = next((o[0] for o in d[1:] if h in o and abs(so(o[2:])[0] - x) < .02 * x), '?')
        ra.append({'so': n, 'giai': 'tính', 'o': [{'bt': '', 'gt': h}, {'bt': repr(x), 'gt': ''}], 'chon': chon, 'nghi_van': ''})
    return {'cau': ra}


def kiem(*tra, dot=0, **kw):
    r = Duong(*tra)
    return R.kiem_dot(BAM, dot, route=r, **kw), r


kq, r = kiem(nguoi_giai)
check('cả đợt một lượt AI, 4 câu khớp', len(r.hoi) == 1 and [x['kq'] for x in kq['kiem'].values()] == ['khop'] * 4, kq)
check('kết quả được nhớ: hỏi lại 0 lượt AI, câu sinh ra đã kèm kết quả', not kiem()[1].hoi and all(c['kiem']['kq'] == 'khop' for c in R.sinh_dot(BAM)['cau']))
kq, r = kiem(lambda p: nguoi_giai(p, lech=(2,)), nguoi_giai, dot=1)
v = list(kq['kiem'].values())
check('một câu lệch: chỉ câu đó được hỏi thêm một lượt, khớp thì nhắc Thầy xem', [x['kq'] for x in v] == ['khop', 'nghi_van', 'khop', 'khop'] and 'lần đầu' in v[1]['chu'] and r.hoi[1][1].count('PHIẾU') == 1, kq)
check('lượt hỏi thêm không nói câu trước lệch, không lộ đáp án', 'lệch' not in r.hoi[1][1] and 'app' not in r.hoi[1][1])
kq, r = kiem(lambda p: nguoi_giai(p, lech=(1,)), lambda p: nguoi_giai(p, lech=(1,)), dot=2)
check('lệch cả hai lượt → lệch', [x['kq'] for x in kq['kiem'].values()] == ['lech', 'khop', 'khop', 'khop'] and len(r.hoi) == 2, kq)
check('bấm Giải lại lần nữa: chỉ hỏi câu lệch', kiem(nguoi_giai, dot=2, lai=True)[1].hoi[0][1].count('PHIẾU') == 1 and [c['kiem']['kq'] for c in R.sinh_dot(BAM, 2)['cau']] == ['khop'] * 4)
kq, r = kiem(lambda p: nguoi_giai(p, bo=(3,)), dot=3)
check('AI bỏ sót một câu → câu đó "chưa giải lại", không coi là khớp', [x['kq'] for x in kq['kiem'].values()] == ['khop', 'khop', 'chua', 'khop'], kq)
check('mở lại: chỉ hỏi câu còn thiếu', kiem(nguoi_giai, dot=3)[1].hoi[0][1].count('PHIẾU') == 1)
kq, _ = kiem('không phải JSON', dot=4)
check('trả lời hỏng → cả đợt chưa giải lại', {x['kq'] for x in kq['kiem'].values()} == {'chua'})
r = db.get_khuon(BAM)
r['khuon']['rang_buoc'] = r['khuon']['rang_buoc'] + ['k>0']
db.save_khuon(BAM, r['cau_goc'], r['khuon'], 'dat', r['ket_qua'], 'x')
db.save_kiem(BAM, r['kiem'])
check('khuôn đã sửa: kết quả giải lại cũ không còn giá trị', all(c['kiem'] is None for c in R.sinh_dot(BAM)['cau']))
kn = T._khuon(db.get_khuon(B_NC)['khuon'])
c = cn[0]
m = R.muc_cua(kn, c['nguon_goc'])[0]
check('trả lời ngắn: so theo giá trị', R.so_sanh(m, {'o': [{'bt': '', 'gt': str(giai_nc(c['text']))}]})['kq'] == 'khop' and R.so_sanh(m, {'o': [{'bt': '', 'gt': str(giai_nc(c['text']) + 2)}]})['kq'] == 'lech')

print('F. Đường gọi AI')
from core import ai_solver as AS
goi = []
AS_goc = AS._call_gemini, AS._call_claude
AS._call_gemini = lambda *a, **kw: goi.append(('gemini', a[1], kw)) or '{}'
AS._call_claude = lambda *a, **kw: goi.append(('claude', a[1], kw)) or '{}'
rt = R._KhuonRoute('gemini-3.8-flash', 'AIza-gia', 'sk-ant-gia', '', '')
rt.call((R._loi_dan(), 'x', R.KHUON_JSON, 'medium', 'khuon'))
check('còn khóa Gemini thì không đụng khóa Claude trả tiền', goi[-1][0] == 'gemini' and goi[-1][2]['json_mode'], goi)


def het(*a, **kw):
    goi.append(('gemini', a[1], kw))
    raise RuntimeError('429 You exceeded your current quota, GenerateRequestsPerDay')


AS._call_gemini = het
rt = R._KhuonRoute('gemini-3.8-flash', 'AIza-gia', 'sk-ant-gia', '', '')
rt.call((R._loi_dan(), 'x', R.KHUON_JSON, 'medium', 'khuon'))
check('hết lượt Gemini → sang Claude, có báo, buộc đúng khuôn JSON', goi[-1][0] == 'claude' and goi[-1][1] == AS.CLAUDE_MODEL_STRONG and goi[-1][2]['schema'] is R.KHUON_JSON and any('tính tiền' in x for x in rt.notices), (goi[-1][:2], rt.notices))
rt.call((R._KIEM, 'x', R.KIEM_JSON, 'medium', 'kiem'))
check('giải lại bằng model khác model viết khuôn', goi[-1][1] == R.MODEL_KIEM != AS.CLAUDE_MODEL_STRONG)
rt.call((R._KIEM, 'x', R.KIEM_JSON, 'low', 'kiem2'))
check('câu lệch hỏi thêm bằng model mạnh', goi[-1][1] == AS.CLAUDE_MODEL_STRONG)
AS._call_gemini, AS._call_claude = AS_goc


def chat(s):
    """Khuôn JSON hợp lệ với chế độ buộc khuôn của Claude: mọi khoá bắt buộc, không khoá lạ."""
    if s.get('type') == 'object':
        return s['additionalProperties'] is False and s['required'] == list(s['properties']) and all(map(chat, s['properties'].values()))
    return chat(s['items']) if s.get('type') == 'array' else s.get('type') in ('string', 'number', 'integer', 'boolean')


check('bốn khuôn JSON đúng luật "strict"', all(map(chat, (R.KHUON_JSON, R.KHUON_DS_JSON, R.KHUON_NHOM_JSON, R.KIEM_JSON))))
check('bốn ví dụ trong lời dặn đủ và đúng thứ tự khoá', all(list(v['json']) == list(j['properties']) for v, j in ((LX, R.KHUON_JSON), (NC, R.KHUON_JSON), (R._VD3, R.KHUON_DS_JSON), (R._VD4, R.KHUON_NHOM_JSON)))
      and all(list(x) == list(R.KHUON_NHOM_JSON['properties']['cau']['items']['properties']) for x in R._VD4['json']['cau']))

print('G. Soát phép tính trong lời giải')
for s, sai_ in ((r'$F = \frac{9.10^{9}.2}{3} = 5$', 1), (r'$F = 9.10^9.\frac{|2.10^{-6}.(-3).10^{-6}|}{0,1^2} = 5,4\mathrm{N}$', 0), (r'$x = 0,15\mathrm{m} = 15\mathrm{cm}$', 0),
                (r'$Q = 0,5.4200.80 = 158000\mathrm{J}$', 1), (r'$T = 2\pi\sqrt{\frac{0,4}{10}} = 1,26\mathrm{s}$', 0), (r'$F_x = 20.\cos 60^\circ = 10\mathrm{N}$', 0),
                (r'$F = 20.\sin 30^\circ = 17,3$ N', 1), (r'$v = \frac{36}{3,6} = 10$ m/s', 0), (r'$\Delta t = 80 - 20 = 50^\circ\mathrm{C}$', 1), (r'$x = 15\mathrm{cm} = 0,3\mathrm{m}$', 1),
                (r'$p = 1,5.10^5\mathrm{Pa} = 1,5\mathrm{bar}$', 0), (r'$v^2 - v_0^2 = 2as$', 0)):
    check(('bắt được: ' if sai_ else 'không báo oan: ') + s, bool(S.lech(s)) == bool(sai_), S.lech(s))

print('H. Đưa vào tài liệu')
c = R.sinh_dot(BAM)['cau'][0]
q = Question(id='m', text=c['text'], options=c['options'], correct_answer=c['correct_answer'], nguon_goc=c['nguon_goc'])
d = Document.from_dict(json.loads(json.dumps(Document(sections=[Section(type='trac_nghiem_lua_chon', questions=[q])]).to_dict(), ensure_ascii=False)))
check('nguồn gốc câu mới còn nguyên sau khi lưu và mở lại', d.sections[0].questions[0].nguon_goc == json.loads(json.dumps(c['nguon_goc'])) and c['nguon_goc']['bam'] == BAM)
check('tài liệu cũ không có trường này vẫn mở được', Question.from_dict({'id': 'a', 'text': 'b'}).nguon_goc is None)
check('từ câu mới tạo tiếp được câu khác', R.xet(d, 'm')[2] == '')
from core import muc_do as M
check('câu gốc chưa có mức: không bịa mức', R.muc_do_chep(D_LX, 'q1', c) is None)
q = D_LX.sections[0].questions[0]
e = M.collect(D_LX)[0]
q.levels = {'chung': {'level': 'VD', 'hash': e['hash']}}
lv = R.muc_do_chep(D_LX, 'q1', c)
m = Document(sections=[Section(type='trac_nghiem_lua_chon', questions=[Question(id='m', text=c['text'], options=c['options'], level_ai=lv)])])
em = M.collect(m)[0]
check('mức Thầy duyệt cho câu gốc sang câu mới chỉ là ĐỀ XUẤT, đúng nội dung câu mới', lv and lv['items'][0]['level'] == 'VD' and lv['hash'] == em['hash'] and not M.approved_levels(em['q'], em['ids'], em['hash']), lv)

print('I. Ba điểm cuối của app')
import app as APPM
duong = Duong()
R._KhuonRoute = lambda *a: duong
mang = [True]
APPM.check_internet = lambda: mang[0]
APPM.get_settings = lambda: {'gemini_api_key': 'AIza-gia'}
web = APPM.app.test_client()


def sse(body):
    r = web.post('/api/tuongtu/khuon', json=body)
    return r.status_code, [json.loads(x[6:]) for x in r.get_data(as_text=True).split('\n') if x.startswith('data: ')]


D3 = tai_lieu(LX['de'].replace('100 N/m', '50 N/m').replace('2 cm', '4 cm').replace('3 cm', '6 cm').replace('5 cm', '10 cm').replace('7 cm', '14 cm'), 'trac_nghiem_lua_chon', 'A')
j3 = copy.deepcopy(LX['json'])
sua(j3['bien'], 'k', goc=50)
j3['thay'][0].update(tim='độ cứng 50 N/m')
j3['thay'][2].update(tim='dãn 4 cm')
body = {'document': D3.to_dict(), 'qid': 'q1'}
mang[0] = False
check('mất mạng, câu chưa có khuôn: báo lỗi tiếng Việt', (lambda e: e[-1]['type'] == 'error' and 'internet' in e[-1]['text'])(sse(body)[1]))
mang[0] = True
duong.tra = [j3]
ma, ev = sse(body)
check('viết khuôn qua HTTP', ma == 200 and ev[-1]['type'] == 'done' and ev[-1]['trang_thai'] == 'dat', ev[-1])
b3 = ev[-1]['bam']
mang[0] = False
check('mất mạng nhưng khuôn đã có trong kho: vẫn chạy', sse(body)[1][-1].get('tu_kho') is True)
r = web.post('/api/tuongtu/sinh', json={'bam': b3, 'dot': 0, **body}).get_json()
check('sinh câu không cần mạng', len(r['cau']) == 4 and r['cau'][0]['to_goc']['text'] and 'level_ai' in r['cau'][0], str(r)[:200])
r = web.post('/api/tuongtu/kiem', json={'bam': b3, 'dot': 0})
check('mất mạng lúc giải lại: báo lỗi, không coi là khớp', r.status_code == 502 and 'internet' in r.get_json()['error'])
mang[0] = True
duong.tra = [nguoi_giai]
r = web.post('/api/tuongtu/kiem', json={'bam': b3, 'dot': 0}).get_json()
check('giải lại qua HTTP', [x['kq'] for x in r['kiem'].values()] == ['khop'] * 4, r)
check('thiếu dữ liệu / băm lạ → 400', web.post('/api/tuongtu/khuon', json={}).status_code == 400 and web.post('/api/tuongtu/sinh', json={'bam': 'khong-co'}).status_code == 400
      and web.post('/api/tuongtu/kiem', json={'bam': 'khong-co'}).status_code == 400)

shutil.rmtree(TMP, ignore_errors=True)
print(f'\n{ok}/{ok + fail} đạt')
sys.exit(1 if fail else 0)
