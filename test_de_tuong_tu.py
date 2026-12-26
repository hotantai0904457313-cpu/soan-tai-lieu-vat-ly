# -*- coding: utf-8 -*-
"""Tạo đề tương tự, đổi số liệu — giai đoạn 2: câu Đúng–Sai, câu ghép (core/nhom_tuong_tu.py), khoá số là sự thật, cả đề
(core/de_tuong_tu.py), ba điểm cuối /api/tuongtu/xem · de · lap-de, xuất Word và Azota. AI GIẢ: không gọi mạng, không đụng dữ liệu của app.

    python test_de_tuong_tu.py

Người giải lại giả đọc số trên đề mới rồi tính bằng công thức viết riêng ở đây, không nhìn khuôn.
"""
import copy
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

import config
TMP = tempfile.mkdtemp(prefix='test_de_tuong_tu_')
config.DB_PATH = os.path.join(TMP, 'thu.db')
config.UPLOAD_DIR = TMP

from core import db, de_tuong_tu as DT, muc_do as M, nhom_tuong_tu as N, rut_khuon as R, soat_loi_giai as S, tuong_tu as T
from core.document_model import Document, Image, Question, Section
db.DB_PATH = config.DB_PATH
db.init_db()

ok = fail = 0


def check(ten, dk, them=''):
    global ok, fail
    ok, fail = ok + bool(dk), fail + (not dk)
    print(('  đạt  ' if dk else '  HỎNG ') + ten + ('' if dk else f'  → {str(them)[:900]}'))


def so(s):
    return [float(x.replace(',', '.')) for x in re.findall(r'(?<![\w,.])\d+(?:,\d+)?', s)]


def gan(a, b, ss=.006):
    return abs(a - b) <= ss * max(abs(a), abs(b))


print('A. Số là sự thật của một vật cụ thể thì khoá')
for tr, sau, dv, x, mong in (
        ('Khoảng cách giữa electron và hạt nhân trong nguyên tử hiđrô là', '.', 'm', 5.3e-11, 1), ('Trong nguyên tử hydrogen, electron chuyển động với tốc độ', 'quanh hạt nhân', 'm/s', 2.2e6, 1),
        ('Nhiệt dung riêng của nước là', '.', 'J/(kg.K)', 4200, 1), ('Phân tử DNA dài', '', 'µm', 2.15, 1), ('Biết khối lượng Trái Đất là', '', 'kg', 6e24, 1),
        ('Biết nhiệt nóng chảy riêng của nước đá là', '', 'J/kg', 3.34e5, 1), ('Hai quả cầu nhỏ đặt cách nhau', 'trong không khí', 'cm', 5, 0), ('Vệ tinh bay ở độ cao', 'quanh Trái Đất', 'km', 600, 0),
        ('Một kim loại có công thoát electron là', '', 'eV', 2.5, 0), ('Biết công thoát electron của kẽm là', '', 'eV', 3.5, 1), ('Chiếu ánh sáng vàng vào kim loại có giới hạn quang điện', '', 'nm', 600, 0), ('Cho chất lỏng có hằng số điện môi', 'thay cho không khí', '', 2, 0), ('Một ấm chứa nước khối lượng', '', 'kg', 2, 0)):
    check(('khoá: ' if mong else 'được đổi: ') + tr + ' …', bool(T.su_that(tr, sau, dv, x)) == bool(mong), T.su_that(tr, sau, dv, x))
HYD = 'Biết khoảng cách từ electron trong nguyên tử hydrogen đến hạt nhân là $5.10^{-11}\\mathrm{m}$. Lực điện giữa electron và hạt nhân là bao nhiêu nN (làm tròn 2 chữ số sau dấu phẩy)?'
g_h = R.xet(Document(sections=[Section(type='tra_loi_ngan', questions=[Question(id='q1', text=HYD)])]), 'q1')[0]
AI_H = {'giu_nguyen': '', 'ten': 'Lực trong nguyên tử', 'hang_so': [{'ten': 'k', 'gia_tri': 9e9}, {'ten': 'e', 'gia_tri': 1.6e-19}], 'bo': [], 'thuc_te': [], 'giu_so': [], 'nhieu': [], 'rang_buoc': [],
        'bien': [{'ten': 'r', 'goc': 5e-11, 'don_vi': 'm', 'dl': '', 'gia_tri': [5e-11, 2e-10, 4.5e-10, 8e-10], 'hai_dau': False, 'khoa': ''}],
        'suy_ra': [{'ten': 'F', 'bt': 'k*e**2/r**2', 'don_vi': 'nN', 'chu': []}], 'thay': [{'tim': 'là $5.10^{-11}\\mathrm{m}$', 'bang': 'là ${{r}}\\mathrm{m}$'}], 'mau': '{{F:.2}}',
        'loi_giai': '$F = k\\frac{e^2}{r^2} = {{F:.2}}\\mathrm{nN}$.'}
AI_H2 = {**AI_H, 'bien': [], 'bo': [{'cot': [{'ten': 'a', 'don_vi': ''}, {'ten': 'mu', 'don_vi': ''}], 'dong': [['5', '-11'], ['2', '-10'], ['8', '-10']], 'bang': ''}],
         'suy_ra': [{'ten': 'r', 'bt': 'a*10**mu', 'don_vi': 'm', 'chu': []}, *AI_H['suy_ra']], 'thay': [{'tim': 'là $5.10^{-11}\\mathrm{m}$', 'bang': 'là ${{a}}.10^{{{mu}}}\\mathrm{m}$'}]}
for ten, a in (('khai thành một biến', AI_H), ('tách thành phần trước và số mũ', AI_H2)):
    kh = R.lap_khuon(copy.deepcopy(a), g_h, 'x')[0]
    check(f'electron–hạt nhân trong nguyên tử hydrogen, AI {ten}: giữ nguyên cả câu, nói lí do', 'nguyên tử hiđrô' in kh.get('giu_nguyen', ''), kh)
check('lời dặn có nêu loại số phải khoá, kèm ví dụ', 'nguyên tử hydrogen' in R._loi_dan() and 'SỰ THẬT' in R._loi_dan('dung_sai'))

# ── câu mẫu ──────────────────────────────────────────────────────────────────
_d3 = R._VD3['de'].split('\n')
_d4 = R._VD4['de'].split('[CÂU 1]')[0].replace('[DỮ LIỆU CHUNG]\n', '').strip()


def cau_ds(i='ds', da='ĐSĐĐ', **kw):
    return Question(id=i, number=1, text=_d3[0], sub_items=_d3[1:], correct_answer=da, **kw)


def cau_nhom(da3='B'):
    return [Question(id='n1', number=5, group_id='g', shared_context='Dùng dữ liệu sau để trả lời Câu 5, Câu 6 và Câu 7: ' + _d4, text='Gia tốc của ô tô có độ lớn là', options=['A. 4 m/s².', 'B. 8 m/s².', 'C. 2 m/s².', 'D. 0,2 m/s².'], correct_answer='A'),
            Question(id='n2', number=6, group_id='g', text='Hợp lực tác dụng lên ô tô có độ lớn bao nhiêu kN?'),
            Question(id='n3', number=7, group_id='g', text='Vectơ gia tốc của ô tô', options=['A. cùng chiều chuyển động.', 'B. ngược chiều chuyển động.', 'C. bằng không.', 'D. vuông góc với vận tốc.'], correct_answer=da3)]


def tl(*q, loai='dung_sai'):
    return Document(title='Thử', sections=[Section(type=loai, questions=list(q))])


def giai_ds(chu):
    """Đề Đúng–Sai rơi tự do → (giá trị đúng của ý a, b, d; bốn chữ Đ/S)."""
    d = chu.split('\n')
    m, h = so(d[0])[:2]
    t = (2 * h / 10) ** .5
    s, e = so(d[4])[:2]
    v = [t, 10 * t, m * 10 * s]
    return v, ''.join('Đ' if x else 'S' for x in (gan(so(d[1])[0], v[0]), gan(so(d[2])[0], v[1]), True, gan(e, v[2])))


def giai_oto(chu):
    m, v, s = so(chu)[:3]
    a = (v / 3.6) ** 2 / 2 / s
    return a, m * a / 1000


print('B. Câu Đúng–Sai')
D_DS = tl(cau_ds())
G_DS = R.xet(D_DS, 'ds')[0]


def lap(goc, ai, pha=None):
    x = copy.deepcopy(ai)
    if pha:
        pha(x)
    try:
        return R.thu(R.lap_khuon(x, goc, 'ma')[0], goc)
    except T.LoiKhuon as e:
        return {'trang_thai': 'loi', 'loi': [str(e)]}


r = lap(G_DS, R._VD3['json'])
check('ví dụ trong lời dặn: khuôn đạt, dựng lại đúng bốn ý gốc, đủ bộ số', r['trang_thai'] == 'dat' and r['dap_an_goc'] == 'ĐSĐĐ' and r['so_bo'] > 100, r)
PHA = (
    ('công thức ý d sai', lambda x: x['y'][3].update(dung='m*g*s/2'), 'ý d'),
    ('ý phát biểu khai ngược', lambda x: x['y'][2].update(dung='0'), 'ý c'),
    ('chỉ khai ba ý', lambda x: x['y'].pop(), 'bốn ý'),
    ('hai ô KD trong một ý', lambda x: x['y'][3]['thay'][0].update(bang='rơi được {{KD}} m'), 'một ô'),
    ('bỏ quên con số trong ý d', lambda x: x['y'][3]['thay'].pop(0), 'ý d'),
    ('ý sai chỉ có một lỗi dùng được', lambda x: x['y'][1].update(sai=x['y'][1]['sai'][:1]), 'ý b'),
    ('giá trị sai chỉ lệch 5 %', lambda x: x['y'][0].update(sai=[{'bt': '1.05*t', 'khi': '', 'loi': 'a'}, {'bt': '0.95*t', 'khi': '', 'loi': 'b'}]), 'ý a'),
    ('đơn vị ý a sai', lambda x: x['y'][0].update(don_vi='min'), 'ý a'),
    ('thiếu lời giải của một ý', lambda x: x['y'][2].update(giai=''), 'ý c'),
    ('lời giải ý b không ra giá trị đúng', lambda x: x['y'][1].update(giai='Theo công thức tính tốc độ.'), 'ý b'),
    ('lời giải ý c gõ cứng độ cao của đề gốc', lambda x: x['y'][2].update(giai='Thế năng ở độ cao 45 m chuyển hết thành động năng.'), 'ý c'),
    ('biến đặt trùng tên KD', lambda x: x['bien'][2].update(ten='KD'), 'KD'),
)
for ten, pha, chu in PHA:
    r = lap(G_DS, R._VD3['json'], pha)
    check(f'{ten} → báo lỗi, chỉ đúng chỗ', r['trang_thai'] == 'loi' and chu in ' '.join(r['loi']), r)
sai = R.xet(tl(cau_ds(da='ĐĐĐĐ')), 'ds')[0]
check('đáp án Thầy ghi khác khuôn tính ra: nói rõ ý nào, đề ghi mấy, tính ra mấy', (lambda r: r['trang_thai'] == 'loi' and any('ý b' in y and '45' in y and '30' in y for y in r['loi']))(lap(sai, R._VD3['json'])), lap(sai, R._VD3['json']))
sai = R.xet(tl(cau_ds(da='', ai_solution='a) Đúng. b) Đúng. c) Đúng. d) Đúng.')), 'ds')[0]
check('đáp án AI đã giải trong tài liệu khác khuôn: cũng phải báo', (lambda r: r['trang_thai'] == 'loi' and 'lời giải đang có' in ' '.join(r['loi']))(lap(sai, R._VD3['json'])), lap(sai, R._VD3['json']))

kh = R.lap_khuon(copy.deepcopy(R._VD3['json']), G_DS, 'x')[0]
B_DS = R.bam_cau(G_DS)
db.save_khuon(B_DS, R.cau_luu(G_DS), kh, 'dat', {}, 'x')
goc12 = [c for i in range(3) for c in R.sinh_dot(B_DS, i)['cau']]
tron12 = [c for i in range(3) for c in R.sinh_dot(B_DS, i, 'tron')['cau']]


def chu_ds(c):
    return '\n'.join([c['text'], *c['sub_items']])


check('24 câu mới: đáp án Đ/S đúng khi tính riêng từ chữ trên đề', all(giai_ds(chu_ds(c))[1] == c['correct_answer'] for c in goc12 + tron12), [(chu_ds(c), c['correct_answer']) for c in goc12 + tron12 if giai_ds(chu_ds(c))[1] != c['correct_answer']][:2])
check('giữ mẫu: mọi câu cùng mẫu Đ/S của câu gốc', {c['correct_answer'] for c in goc12} == {'ĐSĐĐ'})
check('trộn lại: nhiều mẫu khác nhau, không câu nào cả bốn ý giống nhau', len({c['correct_answer'] for c in tron12}) >= 4 and not {'ĐĐĐĐ', 'SSSS'} & {c['correct_answer'] for c in tron12}, [c['correct_answer'] for c in tron12])
check('hai kiểu không lẫn hạt giống, gọi lại ra đúng câu cũ', all(c['nguon_goc']['hat_giong'][0] == '0' for c in goc12) and all(c['nguon_goc']['hat_giong'][0] == 't' for c in tron12)
      and all(R.lay_cau(B_DS, c['nguon_goc']['hat_giong']) == c for c in (goc12[5], tron12[6])))
check('mỗi ý sai có tên lỗi, ý đúng thì không', all(bool(c['loi_nhieu'][i]) == (c['correct_answer'][i] == 'S') for c in goc12 + tron12 for i in (0, 1, 3)))
check('lời giải: nêu Đúng / Sai khớp đáp án, phép tính đúng với số mới', all(''.join('Đ' if x == 'Đúng' else 'S' for x in re.findall(r'^[a-d]\) (Đúng|Sai)', c['ai_solution'], re.M)) == c['correct_answer'] and not S.lech(c['ai_solution']) for c in goc12 + tron12))
check('chữ của đề và các ý ngoài con số giữ nguyên', all(re.sub(r'\d+(?:,\d+)?', '#', chu_ds(c)) == re.sub(r'\d+(?:,\d+)?', '#', T.nfc('\n'.join(_d3))) for c in goc12 + tron12))


def tran(s):
    return re.sub(r'\\htmlClass\{so-doi\}\{([^{}]*)\}', r'\1', s).replace('⟦', '').replace('⟧', '')


check('bản tô màu bỏ màu đi thì đúng bằng chữ của câu', all(tran('\n'.join([c['to']['text'], *c['to']['sub_items']])) == chu_ds(c) and tran('\n'.join([c['to_goc']['text'], *c['to_goc']['sub_items']])) == T.nfc('\n'.join(_d3)) for c in goc12 + tron12))
check('ý có giá trị khẳng định đổi thì con số ấy được tô ở cả hai bên', all(('⟦' in c[b]['sub_items'][1]) == (so(c['sub_items'][1]) != [45.0]) for c in goc12 + tron12 for b in ('to', 'to_goc')))
k = R.mo(kh)
muc = R.muc_cua(k, tron12[0]['nguon_goc'])
p = R.phieu(muc[0])
check('phiếu của người giải lại: mỗi ý tính toán một ô trống, không lộ giá trị đúng', p.count('[1]') == 2 and '[3] J' in p and not any(f' {T.in_so(v, "t")} ' in p.split('\n', 1)[1].replace('.', ' .') for v in giai_ds(chu_ds(tron12[0]))[0]), p)
v, ds = giai_ds(chu_ds(tron12[0]))
O = [{'bt': '', 'gt': repr(x)} for x in v]
nguoc = ''.join('S' if x == 'Đ' else 'Đ' for x in ds[:1]) + ds[1:]
for ten, tra, mong in (('đúng cả', {'o': O, 'chon': ds}, 'khop'), ('viết cả chữ', {'o': O, 'chon': ', '.join(f'{"abcd"[i]}) {"Đúng" if x == "Đ" else "Sai"}' for i, x in enumerate(ds))}, 'khop'), ('viết D thay Đ, chữ thường', {'o': O, 'chon': ds.replace('Đ', 'd').lower()}, 'khop'),
                       ('một ý kết luận ngược', {'o': O, 'chon': nguoc}, 'lech'), ('thiếu một ý', {'o': O, 'chon': ds[:3]}, 'lech'), ('giá trị một ô sai', {'o': [O[0], {'bt': '', 'gt': repr(v[1] * 1.2)}, O[2]], 'chon': ds}, 'lech'),
                       ('có nghi vấn', {'o': O, 'chon': ds, 'nghi_van': 'ý c mơ hồ'}, 'nghi_van')):
    check(f'giải lại, {ten} → {mong}', R.so_sanh(muc[0], tra)['kq'] == mong, R.so_sanh(muc[0], tra))
# ô khẳng định a.10^n nằm ngoài công thức; ý khẳng định một chữ
de = 'Hai điện tích $q_1 = 2.10^{-6}\\mathrm{C}$ và $q_2 = -3.10^{-6}\\mathrm{C}$ đặt cách nhau 30 cm trong không khí. Lấy $k = 9.10^9\\mathrm{N.m^2/C^2}$.'
ys = ['a) Hai điện tích hút nhau.', 'b) Lực điện có độ lớn 0,6 N.', 'c) Nếu khoảng cách tăng gấp 2 lần thì lực giảm 4 lần.', 'd) Tích độ lớn hai điện tích là 6.10^-12.']
AI_C = {'giu_nguyen': '', 'ten': 'Coulomb', 'hang_so': [{'ten': 'k', 'gia_tri': 9e9}], 'bo': [], 'suy_ra': [], 'rang_buoc': [], 'thuc_te': [], 'giu_so': [],
        'bien': [{'ten': 'q1', 'goc': 2e-6, 'don_vi': 'C', 'dl': '', 'gia_tri': [1e-6, 2e-6, 4e-6, 5e-6, -2e-6, -4e-6], 'hai_dau': True, 'khoa': ''}, {'ten': 'q2', 'goc': -3e-6, 'don_vi': 'C', 'dl': '', 'gia_tri': [-3e-6, -5e-6, 3e-6, 6e-6, -6e-6], 'hai_dau': True, 'khoa': ''},
                 {'ten': 'r', 'goc': 30, 'don_vi': 'cm', 'dl': '', 'gia_tri': [10, 20, 30, 60], 'hai_dau': False, 'khoa': ''}, {'ten': 'n', 'goc': 2, 'don_vi': '', 'dl': '', 'gia_tri': [2, 3, 4, 5], 'hai_dau': False, 'khoa': ''}],
        'thay': [{'tim': '$q_1 = 2.10^{-6}', 'bang': '$q_1 = {{q1}}'}, {'tim': '$q_2 = -3.10^{-6}', 'bang': '$q_2 = {{q2}}'}, {'tim': 'cách nhau 30 cm', 'bang': 'cách nhau {{r}} cm'}],
        'y': [{'thay': [{'tim': 'điện tích hút nhau', 'bang': 'điện tích {{KD}} nhau'}], 'dung': 'q1*q2>0', 'don_vi': '', 'chu': ['hút', 'đẩy'], 'sai': [], 'giai': 'Xét dấu của tích hai điện tích.'},
              {'thay': [{'tim': 'độ lớn 0,6 N', 'bang': 'độ lớn {{KD}} N'}], 'dung': 'k*abs(q1*q2)/r**2', 'don_vi': 'N', 'chu': [], 'sai': [{'bt': 'k*abs(q1*q2)/r', 'khi': '', 'loi': 'quên bình phương'}, {'bt': 'k*abs(q1*q2)/(2*r)**2', 'khi': '', 'loi': 'nhầm khoảng cách'}], 'giai': '$F = k\\frac{|q_1q_2|}{r^2} = {{KD}}\\mathrm{N}$.'},
              {'thay': [{'tim': 'tăng gấp 2 lần', 'bang': 'tăng gấp {{n}} lần'}, {'tim': 'giảm 4 lần', 'bang': 'giảm {{KD}} lần'}], 'dung': 'n**2', 'don_vi': 'lần', 'chu': [], 'sai': [{'bt': 'n', 'khi': '', 'loi': 'tưởng tỉ lệ nghịch bậc nhất'}, {'bt': '2*n', 'khi': 'n!=2', 'loi': 'nhân hai'}, {'bt': 'n**3', 'khi': '', 'loi': 'nhầm bậc'}], 'giai': 'Lực tỉ lệ nghịch với bình phương khoảng cách nên giảm ${{n}}^2 = {{KD}}$ lần.'},
              {'thay': [{'tim': 'là 6.10^-12', 'bang': 'là {{KD}}'}], 'dung': 'abs(q1*q2)', 'don_vi': '', 'chu': [], 'sai': [{'bt': 'abs(q1*q2)*1000', 'khi': '', 'loi': 'sai số mũ'}, {'bt': 'abs(q1)+abs(q2)', 'khi': '', 'loi': 'cộng thay vì nhân'}], 'giai': 'Tích độ lớn là ${{KD}}$.'}]}
g_c = R.xet(tl(Question(id='c', text=de, sub_items=ys, correct_answer='ĐĐĐĐ')), 'c')[0]
AI_C['y'][2]['sai'][1]['khi'] = 'not bang(n,2)'
r = lap(g_c, AI_C)
check('ý khẳng định một chữ ("hút" / "đẩy") và ý có số a.10^n: khuôn đạt', r['trang_thai'] == 'dat', r)
if r['trang_thai'] == 'dat':
    k_c = R.mo(R.lap_khuon(copy.deepcopy(AI_C), g_c, 'x')[0])
    cc = R.sinh_nhieu(k_c, 12, 't', 'tron')
    dau = [([x.split('=')[1].strip()[0] in '-−' for x in re.findall(r'q_\d = [^\\]*', c['text'])], 'hút' in c['sub_items'][0], c['correct_answer'][0] == 'Đ') for c in cc]
    check('ý chữ: đúng sai theo dấu hai điện tích của đề mới', all((h == (d[0] != d[1])) == dung for d, h, dung in dau) and len({x[2] for x in dau}) == 2, dau)
    check('số a.10^n nằm ngoài công thức được bọc thành công thức', all(re.search(r'là \$[^$]*10\^\{-\d+\}\$', c['sub_items'][3]) for c in cc), cc[0]['sub_items'][3])

print('C. Câu ghép: cả nhóm một bộ số')
D_N = tl(*cau_nhom(), loai='khac')
G_N, _, vi = R.xet(D_N, 'n2')
check('bấm vào câu nào của nhóm cũng ra cả nhóm; câu dẫn tách khỏi dữ liệu', not vi and G_N['qids'] == ['n1', 'n2', 'n3'] and G_N['dan'].startswith('Dùng dữ liệu sau') and G_N['chung'] == T.nfc(_d4) and R.bam_cau(R.xet(D_N, 'n1')[0]) == R.bam_cau(G_N), (vi, G_N))
r = lap(G_N, R._VD4['json'])
check('ví dụ trong lời dặn: khuôn của cả nhóm đạt', r['trang_thai'] == 'dat' and r['dap_an_goc'].startswith('A · 4,8') and r['so_bo'] > 30, r)
for ten, pha, chu in (('công thức câu 2 sai', lambda x: x['cau'][1].update(loi_giai='$F = 5$ kN'), 'câu 2'), ('chỉ trả hai câu', lambda x: x['cau'].pop(), 'đúng 3'),
                      ('câu giữ nguyên thiếu lời giải', lambda x: x['cau'][2].update(loi_giai=''), 'câu 3'), ('câu giữ nguyên gõ cứng số của đề gốc', lambda x: x['cau'][2].update(loi_giai='Tốc độ giảm từ 72 km/h về 0 nên gia tốc ngược chiều.'), 'câu 3'),
                      ('dữ liệu chung còn sót số', lambda x: x['thay'].pop(0), 'số'), ('đề hỏi kN mà khuôn tính ra N', lambda x: x['suy_ra'][1].update(don_vi='N'), 'bao nhiêu kN')):
    r = lap(G_N, R._VD4['json'], pha)
    check(f'{ten} → cả nhóm không đạt, nói rõ câu nào', r['trang_thai'] == 'loi' and chu in ' '.join(r['loi']), r)
kh = R.lap_khuon(copy.deepcopy(R._VD4['json']), G_N, 'x')[0]
B_N = R.bam_cau(G_N)
db.save_khuon(B_N, R.cau_luu(G_N), kh, 'dat', {}, 'x')
nhom8 = [c for i in range(2) for c in R.sinh_dot(B_N, i)['cau']]


def dung_nhom(c):
    a, F = giai_oto(c['chung'])
    x, y, z = c['nhom']
    return gan(so(x['options']['ABCD'.index(x['correct_answer'])])[0], a) and gan(float(y['dap_an'].replace(',', '.')), F, .02) and z['correct_answer'] == 'B' and z['giu'] and z['options'] == T.nfc('\n'.join(D_N.sections[0].questions[2].options)).split('\n')


check('8 nhóm mới: đáp án từng câu đúng khi tính riêng từ đoạn dữ liệu chung', all(map(dung_nhom, nhom8)) and len({c['chung'] for c in nhom8}) == 8, [c['text'] for c in nhom8 if not dung_nhom(c)][:2])
check('đáp án của mọi câu tính toán đều khác câu gốc', all(so(c['nhom'][0]['dap_an'])[0] != 4 and c['nhom'][1]['dap_an'] != '4,8' for c in nhom8))
check('gọi lại ra đúng nhóm câu cũ', R.lay_cau(B_N, nhom8[6]['nguon_goc']['hat_giong']) == nhom8[6])
muc = R.muc_cua(R.mo(kh), nhom8[0]['nguon_goc'])
chu = R.de_kiem(muc)
check('người giải lại thấy đủ dữ liệu chung ở từng câu, không thấy đáp án', chu.count(nhom8[0]['chung']) == 3 and not any(x['ai_solution'].split('\n')[0] in chu for x in nhom8[0]['nhom']), chu)
D_N0 = tl(*cau_nhom(''), loai='khac')
kh0 = R.lap_khuon(copy.deepcopy(R._VD4['json']), R.xet(D_N0, 'n1')[0], 'x')[0]
m0 = R.muc_cua(R.mo(kh0), R.sinh_nhieu(R.mo(kh0), 1)[0]['nguon_goc'])
for ten, m, chon, mong in (('đáp án vẫn đúng', muc[2], 'B', 'khop'), ('đáp án không còn đúng', muc[2], 'A', 'lech'), ('đề gốc chưa có đáp án', m0[2], 'B', 'nghi_van')):
    check(f'câu giữ nguyên của nhóm, {ten} → {mong}', R.so_sanh(m, {'o': [], 'chon': chon})['kq'] == mong, R.so_sanh(m, {'o': [], 'chon': chon}))
x = R._gop_kq([('câu 1: ', {'kq': 'khop', 'chu': ''}), ('câu 2: ', {'kq': 'lech', 'chu': 'app tính 5'}), ('câu 3: ', {'kq': 'nghi_van', 'chu': 'mơ hồ'})])
check('một câu lệch thì cả nhóm lệch, nói rõ câu nào', x['kq'] == 'lech' and x['chu'] == 'câu 2: app tính 5', x)

print('D. Cả đề')
LX, NC = R._VD1, R._VD2
hinh = Image(id='h', filename='h.png', width=40, height=30)
from PIL import Image as PI
os.makedirs(os.path.join(TMP, 'images'), exist_ok=True)
PI.new('RGB', (40, 30), 'white').save(os.path.join(TMP, 'images', 'h.png'))


def lx(i, n, k=100, da='A', **kw):
    d = LX['de'].split('\n')
    f = 100 / k
    doi = [x if k == 100 else re.sub(r'\d+(?= cm)', lambda m: str(int(int(m.group(0)) * f)), x) for x in d]
    return Question(id=i, number=n, text=doi[0].replace('100 N/m', f'{k} N/m'), options=doi[1:], correct_answer=da, **kw)


def de_day():
    return Document(title='Ôn tập chương 1', grade=10, sections=[
        Section(type='ly_thuyet', label='LÝ THUYẾT', is_theory=True, questions=[Question(id='lt', number=1, text='Định luật Hooke: lực đàn hồi tỉ lệ với độ biến dạng.')]),
        Section(type='trac_nghiem_lua_chon', label='PHẦN I', questions=[
            lx('a1', 1, answer_lines=4), lx('a2', 2, 50), Question(id='a3', number=3, text='Chọn phát biểu đúng về lực đàn hồi.', options=['A. Luôn hướng lên.', 'B. Ngược chiều biến dạng.', 'C. Không đổi.', 'D. Bằng trọng lực.'], correct_answer='B'),
            Question(id='a4', number=4, text='Đồ thị như hình. Tính độ cứng, biết F = 5 N.', options=['A. 1 N/m', 'B. 2 N/m', 'C. 3 N/m', 'D. 4 N/m'], correct_answer='C', images=[hinh], option_images=[[hinh], [hinh], [hinh], [hinh]], ai_solution='=> Chọn C.')]),
        Section(type='khac', label='PHẦN II', questions=cau_nhom()),
        Section(type='dung_sai', label='PHẦN III', questions=[cau_ds()]),
        Section(type='tra_loi_ngan', label='PHẦN IV', questions=[Question(id='s1', number=1, text=NC['de'], correct_answer='40'), Question(id='s2', number=2, text=HYD)])])


class May:
    """AI giả chịu được nhiều luồng: viết khuôn theo nội dung đề, giải lại bằng công thức viết riêng."""

    def __init__(self, sai=(), cham=0.0, hong=''):
        self.sai, self.cham, self.hong, self.khuon, self.kiem, self.notices, self.khoa = sai, cham, hong, [], [], [], threading.Lock()

    def used(self):
        return 'AI giả'

    def call(self, p):
        chu, viec = p[1], p[4]
        time.sleep(self.cham)
        with self.khoa:
            (self.khuon if viec == 'khuon' else self.kiem).append(chu)
        if self.hong and self.hong in chu:
            raise RuntimeError('máy chủ bận')
        return json.dumps(self.viet(chu) if viec == 'khuon' else {'cau': [self.giai(n, m) for n, m in enumerate(re.findall(r'<de>\n(.*?)\n</de>', chu, re.S), 1)]}, ensure_ascii=False)

    def viet(self, chu):
        if 'DỮ LIỆU CHUNG' in chu:
            return R._VD4['json']
        if 'rơi không vận tốc' in chu:
            return R._VD3['json']
        if 'hydrogen' in chu:
            return AI_H
        if 'lò xo' in chu:
            x = copy.deepcopy(LX['json'])
            if '50 N/m' in chu:
                next(b for b in x['bien'] if b['ten'] == 'k').update(goc=50)
                x['thay'][0].update(tim='độ cứng 50 N/m')
                x['thay'][2].update(tim='dãn 4 cm')
            return x
        return NC['json']

    def giai(self, n, de):
        d, x = de.split('\n'), 1.5 if any(s in de for s in self.sai) else 1
        if 'rơi không vận tốc' in de:
            v, ds = giai_ds(de)
            return {'so': n, 'giai': '', 'o': [{'bt': repr(y * x), 'gt': ''} for y in v], 'chon': ds, 'nghi_van': ''}
        if 'hãm phanh' in de:
            a, F = giai_oto(de)
            if 'Vectơ' in de:
                return {'so': n, 'giai': '', 'o': [], 'chon': 'B', 'nghi_van': ''}
            return {'so': n, 'giai': '', 'o': [{'bt': repr((F if 'kN' in de else a) * x), 'gt': ''}], 'chon': next((o[0] for o in d[2:] if gan(so(o)[0], a)), ''), 'nghi_van': ''}
        if 'lò xo' in de:
            k, m1, _, m2 = so(d[0])
            h, s = ('thấp hơn' if m2 > m1 else 'cao hơn'), abs(m2 - m1) / k * x
            return {'so': n, 'giai': '', 'o': [{'bt': '', 'gt': h}, {'bt': repr(s), 'gt': ''}], 'chon': next((o[0] for o in d[1:] if h in o and gan(so(o[2:])[0], s, .02)), '?'), 'nghi_van': ''}
        q, m, t1, c = so(d[0])[:4]
        return {'so': n, 'giai': '', 'o': [{'bt': repr((t1 + q * 1000 / m / c) * x), 'gt': ''}], 'chon': '', 'nghi_van': ''}


def xoa_kho():
    import sqlite3
    c = sqlite3.connect(config.DB_PATH)
    c.execute('delete from khuon')
    c.commit()
    c.close()


def chay(d, may, **kw):
    ev = list(DT.chay(d, None, route=may, **kw))
    cuoi = {}
    for e in ev:
        if e['type'] == 'cau' and e['tt'] != 'dang':
            cuoi.setdefault(e['uid'], {}).update(e)
    return ev, cuoi


xoa_kho()
D = de_day()
nguyen = json.dumps(D.to_dict(), ensure_ascii=False)
x = DT.xem(D)
check('xem trước: 0 lượt AI; đếm cả câu trong nhóm, bỏ đoạn lí thuyết; câu giữ nguyên có lí do', x['so_cau'] == 10 and [m['tt'] for m in x['muc']] == ['moi', 'moi', 'giu', 'giu', 'moi', 'moi', 'moi', 'moi'] and all(m['li_do'] for m in x['muc'] if m['tt'] == 'giu') and x['de_so'] == 2, x)
check('nhóm câu ghép là một mục "Câu 5–7"', [m['ten'] for m in x['muc'] if len(m['qids']) == 3] == ['Câu 5–7'], x)
may = May()
ev, c = chay(D, may)
check('chạy cả đề: năm mục đổi được và khớp, ba mục giữ nguyên có lí do', {a: (y['tt'], (y.get('kiem') or {}).get('kq')) for a, y in c.items()} ==
      {'a1': ('kiem', 'khop'), 'a2': ('kiem', 'khop'), 'a3': ('giu', None), 'a4': ('giu', None), 'n1': ('kiem', 'khop'), 'ds': ('kiem', 'khop'), 's1': ('kiem', 'khop'), 's2': ('giu', None)}, {a: (y['tt'], y.get('li_do'), y.get('kiem')) for a, y in c.items()})
check('câu electron trong nguyên tử hydrogen: AI viết khuôn đổi số thì mã vẫn giữ nguyên, nói vì sao', 'nguyên tử hiđrô' in c['s2']['li_do'], c['s2'])
check('mỗi khuôn một lượt AI, các câu mới giải lại gom chung', len(may.khuon) == 6 and len(may.kiem) <= 2 and ev[-1]['type'] == 'done' and ev[-1]['luot'] == 6 + len(may.kiem), (len(may.khuon), len(may.kiem), ev[-1]))
check('hiện dần: có báo đang làm trước khi có kết quả', next(i for i, e in enumerate(ev) if e.get('tt') == 'dang') < next(i for i, e in enumerate(ev) if e.get('tt') == 'moi') < next(i for i, e in enumerate(ev) if e.get('tt') == 'kiem'))
check('người giải lại không thấy đáp án, lời giải, tên lỗi', not any(re.search(r'Chọn [A-D]|=> |quên|Đáp số', y) for y in may.kiem))
may = May()
ev, c2 = chay(D, may)
check('chạy lại cả đề: 0 lượt AI, ra đúng các câu cũ', not may.khuon and not may.kiem and all(c2[a]['cau']['text'] == c[a]['cau']['text'] and c2[a]['cau']['kiem']['kq'] == 'khop' for a in ('a1', 'a2', 'n1', 'ds', 's1')), (len(may.khuon), len(may.kiem)))

chon = {a: {'bam': c[a]['bam'], 'hat_giong': c[a]['cau']['nguon_goc']['hat_giong']} for a in ('a1', 'a2', 'n1', 'ds', 's1')}
kq = DT.lap_de(D, chon, {'a3': 'câu không có con số nào để đổi'})
D2 = Document.from_dict(kq['document'])
q2 = {n: q for s in D2.sections for n, q in [((s.type, q.number), q) for q in s.questions]}
check('đề gốc không bị sửa một chữ', json.dumps(D.to_dict(), ensure_ascii=False) == nguyen)
check('tài liệu mới tên "… – Đề 2", chưa có mã tài liệu, đủ 7 câu đổi và 3 câu giữ nguyên', D2.title == 'Ôn tập chương 1 – Đề 2' and D2.id is None and kq['doi'] == 7 and kq['giu_nguyen'] == 3 and not kq['bo'], (D2.title, kq['doi'], kq['giu_nguyen'], kq['bo']))
check('giữ thứ tự phần, số câu, số dòng kẻ; mã câu đều mới', [[q.number for q in s.questions] for s in D2.sections] == [[q.number for q in s.questions] for s in D.sections] and q2['trac_nghiem_lua_chon', 1].answer_lines == 4
      and not {q.id for s in D2.sections for q in s.questions} & {q.id for s in D.sections for q in s.questions})
g = D2.sections[2].questions
check('nhóm câu ghép: cùng nhóm mới, dữ liệu chung chỉ ở câu đầu, giữ câu dẫn', len({q.group_id for q in g}) == 1 and g[0].group_id not in ('', 'g') and g[0].shared_context.startswith('Dùng dữ liệu sau để trả lời Câu 5') and not g[1].shared_context and '72 km/h thì hãm phanh, chuyển động chậm dần đều và dừng lại sau khi đi thêm 50 m' not in g[0].shared_context)
q = q2['trac_nghiem_lua_chon', 4]
check('câu giữ nguyên: còn hình và đáp án, có ghi lí do', q.images and q.correct_answer == 'C' and 'hình' in q.nguon_goc['giu_nguyen'], q.nguon_goc)
check('câu đổi số: có đáp án, lời giải, không kèm hình nào, trả lại được câu gốc', all(q.correct_answer and q.ai_solution and not q.images and q.nguon_goc['goc']['text'] and q.nguon_goc['kiem'] == 'khop' for q in (q2['trac_nghiem_lua_chon', 1], q2['dung_sai', 1], q2['tra_loi_ngan', 1])))
check('mặc định trộn lại mẫu Đ/S', q2['dung_sai', 1].nguon_goc['mau_ds'] == 'tron')
bo = DT.lap_de(D, {**chon, 'a1': {**chon['a1'], 'hat_giong': '0.3'}, 'ds': {'bam': B_DS, 'hat_giong': 't.99999'}, 's1': chon['a1']})
check('câu chưa giải lại, hạt giống lạ, khuôn của câu khác: không cho vào đề, giữ câu gốc', bo['doi'] == 4 and len(bo['bo']) == 3 and len(bo['document']['sections'][1]['questions'][0]['options']) == 4 and bo['document']['sections'][1]['questions'][0]['text'] == D.sections[1].questions[0].text, bo['bo'])
db.save_document(kq['document'])
DT.ghi_dung(kq)
check('đã có Đề 2 trong Thư viện thì đề kế là Đề 3, kể cả khi đang mở Đề 2', DT.so_de_ke(D) == 3 and DT.so_de_ke(D2) == 3)
may = May()
_, c3 = chay(D, may, de_so=3)
check('Đề 3: không tốn lượt viết khuôn, không trùng câu nào của Đề 2', not may.khuon and may.kiem and all(c3[a]['cau']['text'] != c[a]['cau']['text'] or c3[a]['cau'].get('sub_items') != c[a]['cau'].get('sub_items') for a in ('a1', 'a2', 'n1', 'ds', 's1')))
# mức độ của câu gốc sang câu mới
e = {x['q'].id: x for x in M.collect(D)}
for a, muc_ in (('ds', {'a': 'B', 'b': 'H', 'c': 'H', 'd': 'VD'}), ('n2', {'chung': 'VD'})):
    e[a]['q'].levels = {i: {'level': m, 'hash': e[a]['hash']} for i, m in muc_.items()}
D2 = Document.from_dict(DT.lap_de(D, chon)['document'])
em = {(x['it'].get('n'), x['kind'], x['q'].number): x for x in M.collect(D2)}
qd = next(x for x in em.values() if x['kind'] == 'tf')
qn = next(x for x in em.values() if x['q'].number == 6)
check('mức độ từng ý a–d và của câu trong nhóm chép sang làm đề xuất, băm khớp nội dung mới', {i['item']: i['level'] for i in qd['q'].level_ai['items']} == {'a': 'B', 'b': 'H', 'c': 'H', 'd': 'VD'} and qd['q'].level_ai['hash'] == qd['hash']
      and qn['q'].level_ai['hash'] == qn['hash'] and not qd['q'].levels, (qd['q'].level_ai, qd['hash'], qn['q'].level_ai, qn['hash']))

print('E. Lệch, hỏng, Dừng')
xoa_kho()
D = de_day()
may = May(sai=('lò xo',))
_, c = chay(D, may)
check('giải lại lệch hai lần: câu đó "lệch", câu khác không ảnh hưởng', c['a1']['kiem']['kq'] == c['a2']['kiem']['kq'] == 'lech' and c['ds']['kiem']['kq'] == 'khop', {a: y.get('kiem') for a, y in c.items()})
bo = DT.lap_de(D, {'a1': {'bam': c['a1']['bam'], 'hat_giong': c['a1']['cau']['nguon_goc']['hat_giong']}})
check('câu lệch không vào đề được dù trình duyệt có gửi lên', bo['doi'] == 0 and 'giải lại' in bo['bo'][0], bo['bo'])
# Công thức sai ở một ý mà đề gốc vốn SAI thì dựng lại câu gốc không thấy được: chỉ có bước giải lại bắt
x = copy.deepcopy(R._VD3['json'])
x['y'][1]['dung'] = 't'
g = R.xet(tl(cau_ds()), 'ds')[0]
kh = R.lap_khuon(x, g, 'm')[0]
tt = R.thu(kh, g)['trang_thai']
db.save_khuon('y-sai', R.cau_luu(g), kh, tt, {}, 'x')
kq = {m: R.kiem_dot('y-sai', 0, route=May(), mau_ds=m)['kiem'] for m in ('goc', 'tron')}
check('công thức sai ở ý vốn Sai: thử câu gốc không thấy, giải lại báo lệch mọi câu trong hai kiểu', tt == 'dat' and all(len(k) == 4 and all(y['kq'] == 'lech' for y in k.values()) for k in kq.values()), (tt, kq))
xoa_kho()
may = May(hong='rơi không vận tốc')
ev, c = chay(D, may)
check('AI hỏng ở một câu: câu đó "hỏi lại", cả đề vẫn chạy tới cuối', c['ds']['tt'] == 'hoi_lai' and c['a1']['kiem']['kq'] == 'khop' and ev[-1]['type'] == 'done', c['ds'])
may = May()
ev, c = chay(D, may, chi={'ds'})
check('làm tiếp: chỉ chạy đúng câu được chọn', set(c) == {'ds'} and c['ds']['kiem']['kq'] == 'khop' and len(may.khuon) == 1)


def mat_mang():
    raise RuntimeError('Không có kết nối internet — tính năng AI tạm dừng.')


xoa_kho()
ev = list(DT.chay(D, mat_mang))
check('mất mạng: báo đúng một lỗi rồi dừng, câu giữ nguyên vẫn có lí do', sum(e['type'] == 'error' for e in ev) == 1 and 'internet' in next(e['text'] for e in ev if e['type'] == 'error') and ev[-1]['type'] == 'done' and ev[-1]['luot'] == 0)
xoa_kho()
may = May(cham=.4)
g = DT.chay(D, None, route=may)
next(e for e in g if e.get('tt') == 'dang')
time.sleep(.1)
g.close()
n1 = len(may.khuon) + len(may.kiem)
time.sleep(2.5)
import sqlite3
con = sqlite3.connect(config.DB_PATH)
luu = con.execute("select count(*) from khuon where trang_thai='dat'").fetchone()[0]
con.close()
n2 = len(may.khuon) + len(may.kiem)
check('bấm Dừng: các câu chưa tới lượt không gọi AI nữa, lượt đang chạy vẫn được lưu', n2 <= DT.LUONG and 1 <= luu <= DT.LUONG, (n1, n2, luu))

print('F. Đường gọi thật khi chạy cả đề')
from core import ai_solver as AS
dung = threading.Event()
goc = AS._call_gemini, AS._call_claude
dem = [0, 0]


def gem(*a, **kw):
    with khoa:
        dem[0] += 1
        dem[1] = max(dem[1], dem[0])
    time.sleep(.05)
    with khoa:
        dem[0] -= 1
    return '{}'


khoa = threading.Lock()
AS._call_gemini = gem
rt = DT._Route(dung, 'gemini-3.8-flash', 'AIza-gia', '', '', '')
ts = [threading.Thread(target=rt.call, args=(('x', 'y', R.KHUON_JSON, 'medium', 'khuon'),)) for _ in range(9)]
[t.start() for t in ts], [t.join() for t in ts]
check('khóa Gemini trực tiếp: không quá 3 lượt cùng lúc', 1 < dem[1] <= DT.LUONG_TRUC_TIEP, dem)
dung.set()
try:
    rt.call(('x', 'y', R.KHUON_JSON, 'medium', 'khuon'))
    check('đã Dừng thì không gọi nữa', False)
except DT._Dung:
    check('đã Dừng thì không gọi nữa, và không coi đường gọi là hỏng', rt.current() is not None and not rt.notices)
AS._call_gemini, AS._call_claude = goc
n0 = len(AS.CLAUDE_DEM)
AS.CLAUDE_DEM += [('claude-sonnet-5-6', 1000, 10000, 2000), ('claude-haiku-5-5', 5000, 0, 1000)]
check('tiền khóa Claude tính theo bảng giá ở config.py', R.tien_claude(n0) == (2, (1000 * 2 + 10000 * 2 * .05 + 2000 * 10 + 5000 * .1 + 1000 * .5) / 1e6), R.tien_claude(n0))
del AS.CLAUDE_DEM[n0:]

print('G. Qua app: xem, chạy, lập đề, xuất Word và Azota')
import app as APPM
may = May()
DT._Route = lambda dung, *a: may
R_goc, R._KhuonRoute = R._KhuonRoute, lambda *a: may
APPM.check_internet = lambda: True
APPM.get_settings = lambda: {'gemini_api_key': 'AIza-gia', 'model_exercise': 'gemini-3.8-flash'}
web = APPM.app.test_client()
xoa_kho()
D = de_day()
D.title = 'Đề giữa kì'
body = {'document': D.to_dict()}
R._KhuonRoute = R_goc
x = web.post('/api/tuongtu/xem', json=body).get_json()
R._KhuonRoute = lambda *a: may
check('xem trước qua HTTP: có đường gọi đang dùng và số lượt ước chừng', x['khuon_moi'] == 6 and 'Gemini' in x['duong'] and x['tinh_tien'] is False, x)
ev = [json.loads(y[6:]) for y in web.post('/api/tuongtu/de', json={**body, 'de_so': 2, 'mau_ds': 'tron'}).get_data(as_text=True).split('\n') if y.startswith('data: ')]
c = {}
for e in ev:
    if e['type'] == 'cau' and e['tt'] != 'dang':
        c.setdefault(e['uid'], {}).update(e)
check('chạy cả đề qua HTTP', ev[0]['type'] == 'start' and ev[-1]['type'] == 'done' and sum((y.get('kiem') or {}).get('kq') == 'khop' for y in c.values()) == 5, ev[-1])
chon = {a: {'bam': y['bam'], 'hat_giong': y['cau']['nguon_goc']['hat_giong']} for a, y in c.items() if y.get('kiem')}
r = web.post('/api/tuongtu/lap-de', json={**body, 'chon': chon, 'giu': {a: y['li_do'] for a, y in c.items() if y['tt'] == 'giu'}, 'de_so': 2}).get_json()
moi = web.get(f'/api/documents/{r["id"]}').get_json()['content']
check('Đề 2 nằm trong Thư viện, mở lại được', moi['title'] == 'Đề giữa kì – Đề 2' and r['doi'] == 7, r.get('bo'))
check('thiếu dữ liệu → 400', all(web.post(f'/api/tuongtu/{u}', json={}).status_code == 400 for u in ('xem', 'de', 'lap-de')))
r = web.post('/api/tuongtu/sinh', json={'bam': c['n1']['bam'], 'dot': 1, 'qid': 'n2', **body}).get_json()
check('đợt câu mới của nhóm câu ghép qua HTTP, có mức độ cho từng câu', len(r['cau']) == 4 and all('level_ai' in y for y in r['cau'][0]['nhom']), str(r)[:300])
r = web.post('/api/tuongtu/kiem', json={'bam': c['ds']['bam'], 'dot': 0, 'mau_ds': 'tron'}).get_json()
check('đổi số khác cho một câu: các câu còn lại của đợt giải lại trong một lượt', len(r.get('kiem') or {}) == 4, r)

import docx
from core.azota_export import export_azota
from core.exporter import export_word
from core.page_gate import doc_problems
D2 = Document.from_dict(moi)
for ten, giai in (('Bản học sinh', False), ('Bản đáp án', True)):
    f = os.path.join(TMP, f'{giai}.docx')
    export_word(D2, f, show_solutions=giai)
    doan = [p.text for p in docx.Document(f).paragraphs]
    ban = doc_problems(doan)
    check(f'{ten} ra Word: soát sạch, {"có" if giai else "không có"} lời giải', not ban and ('Hooke' in '\n'.join(doan)) and any('=> Chọn' in y or 'Đáp số:' in y for y in doan) == giai, (ban[:3], doan))
f = os.path.join(TMP, 'azota.docx')
rep = export_azota(D2, f, title='Đề 2', header=['Sở'], with_solutions=True)
chu = '\n'.join(p.text for p in docx.Document(f).paragraphs)
sao = re.findall(r'^\*([a-dA-D])[.)]', chu, re.M)
check('ra Azota: đủ dấu * cho phương án đúng và các ý Đúng', len(re.findall(r'\*[A-D]\.', chu)) >= 5 and len(re.findall(r'\*[a-d]\)', chu)) == moi['sections'][3]['questions'][0]['correct_answer'].count('Đ') and re.search(r'Đáp án: \d', chu), rep)

print('H. Các lỗi tìm được khi soi lại (26/12/2026), mỗi lỗi một ca')


def mot(loai, text, pa=(), da='', intro='', **kw):
    q = Question(id='q', number=1, text=text, correct_answer=da, **({'options': list(pa)} if loai == 'trac_nghiem_lua_chon' else {'sub_items': list(pa)}), **kw)
    return Document(title='Thử', sections=[Section(type=loai, intro=intro, questions=[q])])


def bien(ten, goc, dv='', gt=(), khoa=''):
    return {'ten': ten, 'goc': goc, 'don_vi': dv, 'dl': '', 'gia_tri': list(gt), 'hai_dau': False, 'khoa': khoa}


def ai(**k):
    return {'giu_nguyen': '', 'ten': 'x', 'hang_so': [], 'bien': [], 'bo': [], 'suy_ra': [], 'rang_buoc': [], 'thuc_te': [], 'thay': [], 'giu_so': [], 'mau': '', 'nhieu': [], 'loi_giai': '', **k}


def sr(ten, bt, dv='', chu=()):
    return {'ten': ten, 'bt': bt, 'don_vi': dv, 'chu': list(chu)}


def th(*ds):
    return [{'tim': a, 'bang': b} for a, b in ds]


def lam(d, a):
    """→ (khuôn, kết quả thử, ghi chú)."""
    g = R.xet(d, d.sections[0].questions[0].id)
    if g[2]:
        return None, {'trang_thai': 'tu_choi', 'loi': [g[2]]}, []
    try:
        kh, nhac = R.lap_khuon(copy.deepcopy(a), g[0], 'm')
        return kh, R.thu(kh, g[0]), nhac
    except T.LoiKhuon as e:
        return None, {'trang_thai': 'loi', 'loi': [str(e)]}, []


def cac(kh, n=20, mau='goc'):
    return R.sinh_nhieu(R.mo(kh), n, 't' if mau == 'tron' else 0, mau)


# — làm tròn —
for s, m in (('Kết quả làm tròn đến hàng đơn vị.', '.0'), ('(làm tròn kết quả đến chữ số hàng phần mười)', '.1'), ('làm tròn kết quả đến 2 chữ số sau dấu phẩy thập phân', '.2'), ('Lấy kết quả tới hai chữ số có nghĩa.', '~2'),
             ('Kết quả được làm tròn đến chữ số thập phân thứ nhất', '.1'), ('làm tròn đến chữ số hàng phần chục', '.1'), ('Tính hiệu suất theo phần trăm.', ''), ('Vật đi được 2 m. Lấy g = 10.', ''), ('làm tròn đến số nguyên', '.0')):
    check(f'đọc yêu cầu làm tròn: "{s}" → "{m}"', R.lam_tron(s) == m, R.lam_tron(s))
DE_P = 'Một ô tô đang chạy với tốc độ 54 km/h thì hãm phanh, chuyển động chậm dần đều với gia tốc có độ lớn 6 m/s². Quãng đường xe đi được đến khi dừng lại là bao nhiêu mét (làm tròn đến hàng đơn vị)?'
AI_P = ai(bien=[bien('v', 54, 'km/h', [30, 36, 45, 54, 60, 72, 80, 90]), bien('a', 6, 'm/s²', [1.5, 2, 3, 4, 5, 6, 7])], suy_ra=[sr('s', 'v**2/(2*a)', 'm')], thay=th(('tốc độ 54 km', 'tốc độ {{v}} km'), ('độ lớn 6 m', 'độ lớn {{a}} m')),
          mau='{{s:.0}}', loi_giai='$s = \\frac{v^2}{2a} = {{s:.1}}\\mathrm{m}$.')
for da in ('19', ''):
    kh, r, _ = lam(mot('tra_loi_ngan', DE_P, da=da), AI_P)
    check(f'trả lời ngắn "làm tròn đến hàng đơn vị", đáp án gốc "{da}": đáp án câu mới làm tròn đúng như đề bảo', r['trang_thai'] == 'dat' and all(
        c['correct_answer'] == str(int(so(c['text'])[0] ** 2 / 12.96 / 2 / so(c['text'])[1] + .5)) for c in cac(kh)), (r['loi'], [(c['text'][:90], c['correct_answer']) for c in cac(kh)][:4] if kh else ''))
DE_I = 'Mắc điện trở 12 Ω vào nguồn điện có suất điện động 6 V và điện trở trong 0,5 Ω. Cường độ dòng điện trong mạch xấp xỉ bằng'
AI_I = ai(bien=[bien('E', 6, 'V', [3, 4.5, 6, 9, 12]), bien('r', .5, 'Ω', [.2, .5, .8, 1]), bien('Rn', 12, 'Ω', [3, 4, 5, 6, 8, 10, 12, 15])], suy_ra=[sr('I', 'E/(Rn+r)', 'A')],
          thay=th(('điện trở 12 Ω', 'điện trở {{Rn}} Ω'), ('động 6 V', 'động {{E}} V'), ('trong 0,5 Ω', 'trong {{r}} Ω')), mau='{{I:~2}} A.',
          nhieu=[{'doi': [{'ten': 'I', 'bt': b}], 'khi': '', 'loi': c} for b, c in (('E/r', 'bỏ điện trở ngoài'), ('E*(Rn+r)/20', 'nhân'), ('2*E/(Rn+r)', 'nhân hai'), ('E/(Rn+r)/2', 'chia hai'), ('4*E/(Rn+r)', 'bốn lần'))], loi_giai='$I = \\frac{E}{R + r} = {{I}}\\mathrm{A}$.')
kh, r, _ = lam(mot('trac_nghiem_lua_chon', DE_I, ['A. 0,5 A.', 'B. 12 A.', 'C. 1 A.', 'D. 3 A.'], 'A'), AI_I)
ds = cac(kh, 12) if r['trang_thai'] == 'dat' else []


def lech_i(c):
    rn, e, r_ = so(c['text'])[:3]
    return abs(so(c['dap_an'])[0] / (e / (rn + r_)) - 1)


check('đáp án gốc chỉ có một chữ số (0,5 A từ 0,48 A): câu mới không in phương án đúng lệch quá mức của đề gốc', ds and max(map(lech_i, ds)) < .05, (r, [(c['text'], c['dap_an']) for c in ds][:3]))
if ds:
    m = R.muc_cua(R.mo(kh), ds[0]['nguon_goc'])[0]
    env = m.env
    tra = {'o': [{'bt': '', 'gt': repr(env['I'])}], 'chon': '?', 'giai': '', 'nghi_van': ''}
    env2 = {**env, 'I': 1.579}
    m2 = R._Muc(m.k, m.c, env2)
    check('AI tính đúng mà bảo không phương án nào khớp, trong khi phương án in thô: báo lệch, không cho qua', R.so_sanh(m2, {**tra, 'o': [{'bt': '', 'gt': '1.579'}]})['kq'] == 'lech', R.so_sanh(m2, {**tra, 'o': [{'bt': '', 'gt': '1.579'}]}))

for a, b in (('$a = -8^2.-0,104$', '$a = -8^2.(-0,104)$'), ('$5 - -3 = 8$', '$5 - (-3) = 8$'), ('$F = 9.10^9.-2.10^{-6}$', '$F = 9.10^9.(-2.10^{-6})$'), ('φ = + 3π/4 − π', 'φ = 3π/4 − π'), ('$\\omega = 1\\pi\\ \\mathrm{rad/s}$', '$\\omega = \\pi\\ \\mathrm{rad/s}$'), ('Φ = 1.180°.3,5 − 30°', 'Φ = 180°.3,5 − 30°'), ('$21\\pi$, 0,1π, 2.1π, 1.18', '$21\\pi$, 0,1π, 2.1π, 1.18'),
             ('$q = 2.10^{-6}$', '$q = 2.10^{-6}$'), ('$20 - 5 = 15$; $x_1 = 3$, $x_2 = -3$', '$20 - 5 = 15$; $x_1 = 3$, $x_2 = -3$'), ('từ 5 cm. -3 cm', 'từ 5 cm. -3 cm')):
    check(f'dấu trong lời giải: {a} → {b}', T._gon_dau(a) == b, T._gon_dau(a))

# — lời giải trái đáp án, số cũ còn sót —
kh, r, nhac = lam(mot('trac_nghiem_lua_chon', LX['de'].split('\n')[0], LX['de'].split('\n')[1:], 'A'), {**LX['json'], 'loi_giai': LX['json']['loi_giai'].replace('nằm {{huong}} một', 'nằm thấp hơn một')})
check('lời giải viết cứng "thấp hơn": app chỉ lấy các bộ số thật sự thấp hơn, có ghi chú', r['trang_thai'] == 'dat' and all('thấp hơn' in c['dap_an'] for c in cac(kh)) and any('cùng kết luận' in x for x in nhac), (r, nhac))
_y3 = copy.deepcopy(R._VD3['json'])
_y3['y'][2] = {'thay': [], 'dung': 'm*g*h>850', 'don_vi': '', 'chu': [], 'sai': [], 'giai': 'Động năng lúc chạm đất ${{Wc}}\\mathrm{J}$ lớn hơn 850 J.'}
_y3['suy_ra'].append(sr('Wc', 'm*g*h', 'J'))
_y3['giu_so'] = [{'so': '850', 'li_do': 'mốc so sánh của ý c'}]
_d = _d3[:3] + ['c) Động năng của vật ngay trước khi chạm đất lớn hơn 850 J.'] + _d3[4:]
kh, r, nhac = lam(mot('dung_sai', _d[0], _d[1:], 'ĐSĐĐ'), _y3)
ds = cac(kh, 16) + cac(kh, 16, 'tron') if r['trang_thai'] == 'dat' else []
check('ý phát biểu có lời giải viết cứng "lớn hơn": không câu nào lời giải trái với Đúng / Sai', ds and all(c['correct_answer'][2] == 'Đ' for c in ds), (r, nhac))
check('làm tròn tới chữ số cuối không phải tính sai; lệch thật thì vẫn bắt', not S.lech('$x = 2.\\cos(75^\\circ) = 0,5\\mathrm{m}$') and S.lech('$x = 2.\\cos(75^\\circ) = 0,6\\mathrm{m}$') and S.lech('$I = \\frac{6}{3,8} = 2\\mathrm{A}$'),
      [S.lech('$x = 2.\\cos(75^\\circ) = 0,5\\mathrm{m}$'), S.lech('$x = 2.\\cos(75^\\circ) = 0,6\\mathrm{m}$')])
check('bộ soát bắt được so sánh ngược', S.trai_dau('$F_1 = 5\\mathrm{N} > F_2 = 8\\mathrm{N}$') == [] and S.trai_dau('$5\\mathrm{N} > 8\\mathrm{N}$') and S.trai_dau('Động năng 0,028 J lớn hơn thế năng 0,036 J.') and not S.trai_dau('Động năng 0,28 J lớn hơn thế năng 0,036 J.')
      and not S.trai_dau('Vật cao 20 cm, thấp hơn 25 cm.'), [S.trai_dau('$5\\mathrm{N} > 8\\mathrm{N}$'), S.trai_dau('Động năng 0,028 J lớn hơn thế năng 0,036 J.')])
for ten, giai, chu in (('kết quả trung gian gõ cứng "= 2 A"', 'Cường độ dòng điện: $I = \\frac{U}{R_1 + R_2} = 2\\mathrm{A}$.\n$P_2 = I^2R_2 = {{P2}}\\mathrm{W}$.', '2'),
                       ('số của đề gốc viết ngoài công thức', 'Vì hai điện trở mắc nối tiếp dưới 12 V nên $P_2 = I^2R_2 = {{P2}}\\mathrm{W}$.', '12')):
    r = lam(mot('trac_nghiem_lua_chon', 'Đặt hiệu điện thế 12 V vào hai đầu đoạn mạch gồm điện trở 2 Ω mắc nối tiếp với điện trở 4 Ω. Công suất toả nhiệt trên điện trở 4 Ω là', ['A. 16 W.', 'B. 24 W.', 'C. 36 W.', 'D. 8 W.'], 'A'),
            ai(bien=[bien('U', 12, 'V', [6, 9, 12, 15, 18, 24]), bien('R1', 2, 'Ω', [1, 2, 3, 5, 6]), bien('R2', 4, 'Ω', [1, 4, 5, 6, 10])], suy_ra=[sr('P2', '(U/(R1+R2))**2*R2', 'W')],
               thay=th(('thế 12 V', 'thế {{U}} V'), ('gồm điện trở 2 Ω', 'gồm điện trở {{R1}} Ω'), ('với điện trở 4 Ω', 'với điện trở {{R2}} Ω'), ('trên điện trở 4 Ω', 'trên điện trở {{R2}} Ω')), mau='{{P2}} W.',
               nhieu=[{'doi': [{'ten': 'P2', 'bt': b}], 'khi': '', 'loi': 'x'} for b in ('U**2/(R1+R2)', 'U**2/R2', '(U/(R1+R2))**2*R1', 'U**2/R1', '3*P2/2')], loi_giai=giai))[1]
    check(f'lời giải có {ten}: trả khuôn lại, nói rõ số nào', r['trang_thai'] == 'loi' and f'{chu}' in ' '.join(r['loi']) and 'ô trống' in ' '.join(r['loi']), r)

# — số 0, số âm, số viết bằng chữ, dữ kiện thừa, tên trùng hàm —
DE_0 = 'Một ô tô bắt đầu chuyển động từ trạng thái nghỉ (tốc độ đầu bằng 0) với gia tốc 2 m/s². Tốc độ của xe sau năm giây là bao nhiêu m/s?'
kh, r, _ = lam(mot('tra_loi_ngan', DE_0, da='10'), ai(bien=[bien('a', 2, 'm/s²', [1, 1.5, 2, 2.5, 3, 4]), bien('min', 5, 's', [2, 3, 4, 5, 6, 8, 10])], suy_ra=[sr('v', 'a*min', 'm/s')],
               thay=th(('gia tốc 2 m', 'gia tốc {{a}} m'), ('sau năm giây', 'sau {{min}} giây')), mau='{{v}}', loi_giai='$v = at = {{a}}.{{min}} = {{v}}\\mathrm{m/s}$.'))
check('số 0 không bị coi là số bỏ sót; số viết bằng chữ đổi được; tên biến trùng tên hàm vẫn chạy', r['trang_thai'] == 'dat' and any('sau hai giây' in c['text'] or 'sau tám giây' in c['text'] or 'sau ba giây' in c['text'] for c in cac(kh)), (r, [c['text'] for c in cac(kh)][:2] if kh else ''))
DE_T = 'Một khối khí lí tưởng có áp suất 2 atm ở nhiệt độ -73 °C, thể tích 4 lít. Giữ thể tích không đổi, nung nóng khối khí đến khi áp suất là 3 atm. Nhiệt độ tuyệt đối của khối khí lúc này là bao nhiêu K?'
kh, r, nhac = lam(mot('tra_loi_ngan', DE_T, da='300'), ai(bien=[bien('p1', 2, 'atm', [1, 1.5, 2, 2.5, 4]), bien('p2', 3, 'atm', [2, 3, 4, 5, 6]), bien('V', 4, 'lít', [2, 3, 4, 5, 6])], suy_ra=[sr('T2', '200*p2/p1', 'K')],
                  thay=th(('áp suất 2 atm', 'áp suất {{p1}} atm'), ('tích 4 lít', 'tích {{V}} lít'), ('là 3 atm', 'là {{p2}} atm')), giu_so=[{'so': '-73', 'li_do': 'nhiệt độ đầu giữ nguyên'}], mau='{{T2}}', loi_giai='$T_2 = T_1\\frac{p_2}{p_1} = 200.\\frac{{{p2}}}{{{p1}}} = {{T2}}\\mathrm{K}$.'))
check('số âm khai ở giu_so được nhận; dữ kiện thừa (thể tích) thì khoá, không trả khuôn', r['trang_thai'] == 'dat' and any('V' in x and 'không làm đáp án đổi' in x for x in nhac) and all('thể tích 4 lít' in c['text'] for c in cac(kh)), (r, nhac))
g, _, vi = R.xet(mot('trac_nghiem_lua_chon', 'Trong dao động điều hoà, gia tốc của vật luôn', ['A. sớm pha $\\frac{\\pi}{2}$ so với vận tốc.', 'B. cùng pha với li độ.', 'C. trễ pha 90° so với vận tốc.', 'D. bằng 0.']), 'q')
check('câu lí thuyết chỉ có số ở phương án: từ chối ngay, 0 lượt AI', g is None and 'lí thuyết' in vi, vi)
_v = copy.deepcopy(R._VD3['json'])
_v['y'][0]['sai'] = [{'bt': '-t', 'khi': '', 'loi': 'nhầm dấu'}, {'bt': '2*t', 'khi': '', 'loi': 'nhân đôi'}, {'bt': 't/2', 'khi': '', 'loi': 'chia đôi'}]
kh, r, _ = lam(D_DS, _v)
check('ý sai không in thời gian âm', r['trang_thai'] == 'dat' and not any('là -' in c['sub_items'][0] for c in cac(kh, 30, 'tron')), r)

# — hằng số của chất, quy ước đầu phần —
_nc = copy.deepcopy(NC['json'])
_nc['bo'] = [{'cot': [{'ten': 'chat', 'don_vi': ''}, {'ten': 'c', 'don_vi': 'J/(kg.K)'}], 'dong': [['nước', '4200'], ['đồng', '380'], ['nhôm', '460'], ['nước muối', '8000']], 'bang': ''}]
kh, r, nhac = lam(mot('tra_loi_ngan', NC['de'], da='40'), _nc)
cc = {(re.search(r'riêng của (.+?) là', c['text']).group(1), re.search(r'là (\d+) J/', c['text']).group(1)) for c in cac(kh, 30)} if r['trang_thai'] == 'dat' else set()
check('đổi cả chất mà AI ghi nhiệt dung riêng theo trí nhớ: lấy trị số trong bảng của kho, chất lạ thì bỏ', cc and cc <= {('nước', '4200'), ('đồng', '390'), ('nhôm', '880')} and len(cc) > 1, (r, cc))
DE_G = 'Một vật có khối lượng 2 kg đặt trên mặt bàn nằm ngang. Trọng lượng của vật là bao nhiêu niutơn?'
D_G = mot('tra_loi_ngan', DE_G, da='', intro='Thí sinh trả lời từ câu 1 đến câu 6. Lấy $g = 9,8\\mathrm{m/s}^2$ cho mọi câu trong phần này.')
g = R.xet(D_G, 'q')[0]
kh = R.lap_khuon(ai(hang_so=[{'ten': 'g', 'gia_tri': 9.8}], bien=[bien('m', 2, 'kg', [1, 1.5, 2, 2.5, 3, 4, 5])], suy_ra=[sr('P', 'm*g', 'N')], thay=th(('lượng 2 kg', 'lượng {{m}} kg')), mau='{{P}}', loi_giai='$P = mg = {{m}}.9,8 = {{P}}\\mathrm{N}$.'), g, 'm')[0]
chu = R.de_kiem(R.muc_cua(R.mo(kh), cac(kh, 1)[0]['nguon_goc']))
check('hằng số ghi ở lời dẫn của phần: tới được cả AI viết khuôn lẫn người giải lại; câu "Thí sinh trả lời…" thì bỏ', '9,8' in R.cau_hoi(g) and '9,8' in chu and 'Thí sinh' not in chu and R.bam_cau(g) != R.bam_cau(R.xet(mot('tra_loi_ngan', DE_G), 'q')[0]), (g.get('quy_uoc'), chu))
check('phần không có quy ước riêng: băm không đổi so với trước', R.bam_cau(G_DS) == B_DS)

# — câu ghép: câu giữ nguyên nhắc số của dữ liệu chung; đáp án sửa sau; số câu ở lời dẫn —
q3 = cau_nhom()
q3[2].text = 'Trong lúc tốc độ giảm từ 72 km/h về 0, vectơ gia tốc của ô tô'
g = R.xet(tl(*q3, loai='khac'), 'n1')[0]
r = lap(g, R._VD4['json'])
check('câu giữ nguyên còn nhắc số của dữ liệu chung: trả lại, chỉ cách sửa', r['trang_thai'] == 'loi' and 'câu 3' in ' '.join(r['loi']) and '72' in ' '.join(r['loi']), r)
a4 = copy.deepcopy(R._VD4['json'])
a4['cau'][2]['thay'] = th(('từ 72 km/h', 'từ {{v0}} km/h'))
kh, _ = R.lap_khuon(a4, g, 'm')
r = R.thu(kh, g)
ds = R.sinh_nhieu(R.mo(kh), 6) if r['trang_thai'] == 'dat' else []
check('khai "thay" cho câu ấy: số nhắc lại đổi theo dữ liệu chung, đáp án vẫn giữ', ds and all(f'từ {T.in_so(so(c["chung"])[1])} km/h về 0' in c['cau'][2]['text'] and c['cau'][2]['correct_answer'] == 'B' for c in ds), (r, [c['text'] for c in ds][:1]))

xoa_kho()
may = May()
D = tl(*cau_nhom(), loai='khac')
D.title = 'Nhóm'
_, c = chay(D, may)
D.sections[0].questions[2].correct_answer = 'C'
may = May()
_, c2 = chay(D, may)
check('sửa đáp án của câu giữ nguyên rồi tạo lại: 0 lượt viết khuôn, giải lại, không lấy đáp án cũ', not may.khuon and may.kiem and c2['n1']['cau']['nhom'][2]['correct_answer'] == 'C' and c2['n1']['kiem']['kq'] == 'lech', (len(may.khuon), c2['n1'].get('kiem')))
D.sections[0].questions[2].correct_answer = 'B'
may = May()
_, c = chay(D, may)
for q in D.sections[0].questions:
    q.number -= 4
D.sections[0].questions[0].shared_context = D.sections[0].questions[0].shared_context.replace('Câu 5, Câu 6 và Câu 7', 'Câu 1, Câu 2 và Câu 3')
may = May()
_, c = chay(D, may)
kq = DT.lap_de(D, {'n1': {'bam': c['n1']['bam'], 'hat_giong': c['n1']['cau']['nguon_goc']['hat_giong']}})
sc = kq['document']['sections'][0]['questions'][0]['shared_context']
check('nhóm lấy khuôn từ kho nhưng số câu đã khác: lời dẫn theo số câu của đề đang mở, không tốn lượt nào', 'Câu 1, Câu 2 và Câu 3' in sc and not may.khuon and not may.kiem, (sc[:120], len(may.khuon), len(may.kiem)))
kq = DT.lap_de(D, {'n1': {'bam': c['n1']['bam'], 'hat_giong': c['n1']['cau']['nguon_goc']['hat_giong'], 'khuon': 'khac'}})
check('khuôn đã viết lại sau khi Thầy xem câu mới: không cho câu khác vào thay', kq['doi'] == 0 and 'viết lại' in kq['bo'][0], kq['bo'])

# — câu dựa vào câu khác, câu trùng, Đề 3, đáp số —
xoa_kho()
lo = LX['de'].split('\n')
D = Document(title='Dựa', sections=[Section(type='trac_nghiem_lua_chon', questions=[
    Question(id='x1', number=1, text=lo[0], options=lo[1:], correct_answer='A'),
    Question(id='x2', number=2, text='Với lò xo ở Câu 1, khi lò xo dãn 4 cm thì lực đàn hồi là', options=['A. 4 N.', 'B. 8 N.', 'C. 2 N.', 'D. 0,4 N.'], correct_answer='A'),
    Question(id='x3', number=3, text=lo[0].replace('200 g', '250 g').replace('2 cm', '2,5 cm'), options=['A. thấp hơn 2,5 cm.', 'B. thấp hơn 5 cm.', 'C. cao hơn 2,5 cm.', 'D. thấp hơn 7,5 cm.'], correct_answer='A')])])
m = {u['ten']: u for u in DT.cac_muc(D)}
check('câu lấy số liệu của Câu 1 mà chưa ghép nhóm: giữ cả hai, nói rõ câu nào dựa vào câu nào', not m['Câu 1']['goc'] and not m['Câu 2']['goc'] and 'Câu 2' in m['Câu 1']['vi'] and 'Câu 1' in m['Câu 2']['vi'] and m['Câu 3']['goc'], {a: u['vi'] for a, u in m.items()})
check('bấm riêng câu ấy cũng bị từ chối trước khi hỏi AI', 'ghép nhóm' in R.xet(D, 'x2')[2])
D.sections[0].questions[1:] = [Question(id='y1', number=2, text=lo[0], options=lo[1:], correct_answer='A')]
may = May()
ev, c = chay(D, may)
check('hai câu y hệt nhau trong đề: một lượt viết khuôn, hai bộ số khác nhau, cả hai đều khớp', len(may.khuon) == 1 and c['x1']['cau']['text'] != c['y1']['cau']['text'] and c['x1']['kiem']['kq'] == c['y1']['kiem']['kq'] == 'khop', (len(may.khuon), {a: (y.get('cau') or {}).get('text', '')[:120] for a, y in c.items()}))
chon = {a: {'bam': c[a]['bam'], 'hat_giong': c[a]['cau']['nguon_goc']['hat_giong']} for a in ('x1', 'y1')}
da = {c[a]['cau']['text'] for a in ('x1', 'y1')}
for so_de in (2, 3, 4):
    DT.ghi_dung(DT.lap_de(D, chon, de_so=so_de))
    _, c = chay(D, May(), de_so=so_de + 1)
    moi_ = {c[a]['cau']['text'] for a in ('x1', 'y1')}
    check(f'Đề {so_de + 1}: không trùng câu nào của các đề trước', len(moi_) == 2 and not moi_ & da, moi_ & da)
    da |= moi_
    chon = {a: {'bam': c[a]['bam'], 'hat_giong': c[a]['cau']['nguon_goc']['hat_giong']} for a in ('x1', 'y1')}
DE_K = 'Một ô tô khối lượng 1200 kg tăng tốc với gia tốc 2,5 m/s². Hợp lực tác dụng lên ô tô có độ lớn bao nhiêu kN?'
D = mot('bai_tap', DE_K, da='3')
g = R.xet(D, 'q')[0]
a5 = ai(bien=[bien('m', 1200, 'kg', [800, 1000, 1200, 1500, 1600, 2000]), bien('a', 2.5, 'm/s²', [1, 1.5, 2, 2.5, 3])], suy_ra=[sr('F', 'm*a', 'kN')], thay=th(('lượng 1200 kg', 'lượng {{m}} kg'), ('tốc 2,5 m', 'tốc {{a}} m')),
        mau='$F = ma = {{m}}.{{a}} = {{F@N}}\\mathrm{N} = {{F}}\\mathrm{kN}$', loi_giai='$F = ma = {{m}}.{{a}} = {{F@N}}\\mathrm{N} = {{F}}\\mathrm{kN}$.')
kh, _ = R.lap_khuon(a5, g, 'm')
db.save_khuon(R.bam_cau(g), R.cau_luu(g), kh, 'dat', {}, 'x', tra_loi=a5)
c = R.sinh_dot(R.bam_cau(g))['cau'][0]
check('câu ở phần bài tập có ghi đáp số: câu mới cũng có đáp số, gọn một con số', R.thu(kh, g)['trang_thai'] == 'dat' and gan(so(R.dap_an_moi(c, '3'))[0], so(c['text'])[0] * so(c['text'])[1] / 1000) and re.fullmatch(r'[\d,]+', R.dap_an_moi(c, '3')) and R.dap_an_moi(c, '') == '', (c['dap_so'], c['text'], R.thu(kh, g)))

tn = [Question(id=f'z{i}', number=i, text=lo[0].replace('200 g', f'{200 + 50 * i} g').replace('2 cm', f'{T.in_so(2 + .5 * i)} cm').replace('500 g', f'{500 + 50 * i} g'), options=lo[1:], correct_answer='A') for i in range(1, 13)]
D = Document(title='Rải chữ', sections=[Section(type='trac_nghiem_lua_chon', questions=tn)])
u12 = DT.cac_muc(D)
rc = list(DT.rai_chu(D, 2, u12).values())
check('chữ cái đáp án mong muốn rải đều: cứ bốn câu đủ A, B, C, D; Đề 3 khác Đề 2; gọi lại ra như cũ', [sorted(rc[i:i + 4]) for i in (0, 4, 8)] == [list('ABCD')] * 3 and list(DT.rai_chu(D, 3, u12).values()) != rc and list(DT.rai_chu(D, 2, u12).values()) == rc, rc)
g = R.xet(mot('trac_nghiem_lua_chon', lo[0], lo[1:], 'A'), 'q')[0]
db.save_khuon(R.bam_cau(g), R.cau_luu(g), R.lap_khuon(LX['json'], g, 'm')[0], 'dat', {}, 'x', tra_loi=LX['json'])
co = [c['correct_answer'] for d in (0, 1) for c in R.sinh_dot(R.bam_cau(g), d)['cau']]
ra = [DT.cau_moi(R.bam_cau(g), 2, 'goc', 0, x)['cau']['correct_answer'] for x in 'ABCD']
check('câu mới lấy đúng chữ cái mong muốn khi có trong tám bộ số đầu, không có thì lấy bộ đầu', len(set(co)) > 2 and ra == [x if x in co else co[0] for x in 'ABCD'], (co, ra))

# — lượt gọi, tiền —
xoa_kho()
class MotCau:
    """Đường gọi giả: viết khuôn chậm, đếm số lượt."""
    def __init__(self, *tra, cham=0):
        self.tra, self.hoi, self.notices, self.cham = list(tra), [], [], cham

    def used(self):
        return 'AI giả'

    def call(self, p):
        self.hoi.append(p)
        time.sleep(self.cham)
        x = self.tra.pop(0) if self.tra else LX['json']
        if isinstance(x, BaseException):
            raise x
        return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)


D = mot('trac_nghiem_lua_chon', lo[0], lo[1:], 'A')
rt = MotCau(cham=.5)
kq2 = []
ts = [threading.Thread(target=lambda: kq2.append(list(R.rut(D, 'q', route=rt))[-1])) for _ in range(3)]
[t.start() for t in ts], [t.join() for t in ts]
check('ba lượt cùng lúc cho một câu (Dừng rồi Làm tiếp ngay): chỉ một lượt viết khuôn', len(rt.hoi) == 1 and [k['trang_thai'] for k in kq2] == ['dat'] * 3, (len(rt.hoi), kq2))
D.sections[0].questions[0].correct_answer = 'B'
rt = MotCau()
k1 = list(R.rut(D, 'q', route=rt))[-1]
D.sections[0].questions[0].correct_answer = 'A'
k2 = list(R.rut(D, 'q', route=rt))[-1]
check('đáp án ghi nhầm thì báo mà không gọi AI, không làm hỏng khuôn đã có; sửa lại đáp án là dùng được ngay', not rt.hoi and k1['trang_thai'] == 'loi' and '"B"' in ' '.join(k1['loi']) and k2['trang_thai'] == 'dat', (len(rt.hoi), k1, k2))
db.save_khuon(k2['bam'], R.cau_luu(R.xet(D, 'q')[0]), None, 'loi', {'trang_thai': 'loi', 'loi': ['lí do cũ'], 'nhac': [], 'nhan': [], 'so_bo': 0, 'dap_an_goc': ''}, 'x', tra_loi=LX['json'])
x = DT.xem(D)
check('khuôn từng bị loại mà nay qua được bộ kiểm: tự dùng lại câu trả lời cũ, 0 lượt AI', x['muc'][0]['tt'] == 'co' and x['khuon_moi'] == 0 and x['hong'] == 0, x)
k = R.mo(db.get_khuon(k2['bam'])['khuon'])
cs = R.sinh_dot(k2['bam'])['cau']


class Kiem2(MotCau):
    def call(self, p):
        self.hoi.append(p)
        if p[4] == 'kiem2':
            raise RuntimeError('máy chủ bận')
        ra = May(sai=()).call(p)
        y = json.loads(ra)
        y['cau'][0]['o'][1]['bt'] = '99'
        return json.dumps(y, ensure_ascii=False)


dem = []
kq = R.giai_lai([R.muc_cua(k, c['nguon_goc']) for c in cs], Kiem2(), dem)
check('lượt hỏi lại lần hai hỏng: kết quả lượt đầu vẫn giữ, đếm đúng số lượt đã trả tiền', [x['kq'] for x in kq] == ['lech', 'khop', 'khop', 'khop'] and dem == ['kiem'], (kq, dem))
from config import CLAUDE_GHI_DEM
n0 = len(AS.CLAUDE_DEM)
AS.CLAUDE_DEM += [('claude-sonnet-5-6', 1000, 0, 2000, 9000)]
check('tiền khóa Claude tính cả phần ghi lời dặn vào bộ đệm', abs(R.tien_claude(n0)[1] - (1000 * 2 + 2000 * 10 + 9000 * 2 * CLAUDE_GHI_DEM) / 1e6) < 1e-9, R.tien_claude(n0))
del AS.CLAUDE_DEM[n0:]

# — qua app —
D = mot('trac_nghiem_lua_chon', lo[0], lo[1:], 'A')
n0 = len(web.get('/api/documents').get_json())
r = web.post('/api/tuongtu/lap-de', json={'document': D.to_dict(), 'chon': {'q': {'bam': k2['bam'], 'hat_giong': '0.0'}}, 'de_so': 2})
check('không câu mới nào vào được đề: báo lỗi, không lưu một "Đề 2" giống hệt đề gốc', r.status_code == 400 and 'giải lại' in r.get_json()['error'] and len(web.get('/api/documents').get_json()) == n0, r.get_json())
D.sections[0].questions.append(Question(id='l1', number=2, text='Nêu định luật Hooke.', ai_solution='[AI không giải được câu này — thử lại]'))
D.sections[0].questions.append(Question(id='l2', number=3, text='Nêu định luật III Newton.'))
check('đếm đủ câu giữ nguyên chưa có lời giải, kể cả câu AI từng bỏ sót', DT.lap_de(D, {})['thieu_giai'] == 3, DT.lap_de(D, {})['thieu_giai'])
dai = 'Chuyên đề ôn tập chương 3 Điện trường, bài 16 Lực tương tác giữa hai điện tích'
check('tên file của đề có tên dài vẫn giữ đuôi "Đề 2", không trùng tên với đề gốc', APPM._ten_ngan(dai + ' – Đề 2').endswith('Đề 2') and len(APPM._ten_ngan(dai + ' – Đề 2')) <= 50 and APPM._ten_ngan(dai) != APPM._ten_ngan(dai + ' – Đề 2') and APPM._ten_ngan('Đề ôn – Đề 2') == 'Đề ôn  Đề 2' and APPM._ten_ngan('') == 'TaiLieu', APPM._ten_ngan(dai + ' – Đề 2'))

shutil.rmtree(TMP, ignore_errors=True)
print(f'\n{ok}/{ok + fail} đạt')
sys.stdout.flush()
os._exit(1 if fail else 0)
