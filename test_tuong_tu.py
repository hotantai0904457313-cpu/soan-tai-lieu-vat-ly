# -*- coding: utf-8 -*-
"""Tạo câu tương tự, đổi số liệu — giai đoạn 0: core/bieu_thuc.py, core/tuong_tu.py, core/kho_dai_luong.json. Không gọi AI.

    python test_tuong_tu.py

Phần D là chốt chính: mỗi dạng câu có một lời giải VIẾT RIÊNG ở đây, chỉ đọc chữ in ra trên đề mới (không nhìn bộ số,
không dùng công thức của khuôn), rồi so với đáp án mà app ghi.
"""
import collections
import copy
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

import config
TMP = tempfile.mkdtemp(prefix='test_tuong_tu_')
config.UPLOAD_DIR = TMP

from core import azota_export as AZ, bieu_thuc as B, hinh_giai as H, tuong_tu as T
from core.latex_normalize import prepare_word_math
from core.page_gate import doc_problems

ok = fail = 0


def check(ten, dk, them=''):
    global ok, fail
    ok, fail = ok + bool(dk), fail + (not dk)
    print(('  PASS ' if dk else '  FAIL ') + ten + ('' if dk else f' {str(them)[:500]}'))


def loi(f, *a, **k):
    try:
        f(*a, **k)
    except (T.LoiKhuon, T.LoiBo, B.LoiBieuThuc) as e:
        return str(e) or 'lỗi'
    return ''


DS = json.load(open(os.path.join(APP, 'test_data', 'tuong_tu', 'khuon_bai16.json'), encoding='utf-8'))
KH = {d['cau']: T.Khuon(d['khuon']) for d in DS}
GOC = {d['cau']: d['goc'] for d in DS}
THO = {d['cau']: d['khuon'] for d in DS}
N = 200

# ── A. bộ tính ───────────────────────────────────────────────────────────────
print('A. Bộ tính biểu thức')
check('tính đúng', B.bang(B.tinh('sqrt(F*r**2/k)', {'F': 1.8e-4, 'r': .15, 'k': 9e9}), 2.1213203e-8, 1e-6) and B.bang(B.tinh('sind(30)+atand(1)'), 45.5))
check('in số', [T.in_so(*x) for x in ((-4.8e-9, 'e-9'), (1e-3, 'e-4'), (-1e-5, 'e-6'), (1e-6, '~2e'), (33.69, '.0'), (264e-7, 'e-7'), (5, '+'), (-8e-7, '|e'), (.15, ''))]
      == ['-4,8.10^{-9}', '10^{-3}', '-10^{-5}', '10^{-6}', '34', '264.10^{-7}', '+5', '8.10^{-7}', '0,15'])
check('số lẻ mà khuôn không ghi cách làm tròn: bỏ bộ số', 'lẻ' in loi(T.in_so, 48.29876) and 'a.10^n' in loi(T.in_so, 3e-7))
check('so sánh chịu sai số làm tròn', B.tinh('0.06-0.05>=0.01') is True and B.tinh('0.06-0.05<0.01') is False and B.tinh('1<2<3') is True)
doc = ['9**9**9', '9.0**9**99', '__import__("os").system("dir")', '(1).__class__', 'a.b', '[1]*9', 'lambda: 1', 'x==1', 'sqrt', 'abs=1', '"a"*9', '1/0', '(-1)**0.5', '_nho(1,2)', 'max(*a)',
       '1' * 390, '(' * 90 + '1' + ')' * 90, 'open("x")', 'eval("1")', 'b', '', 'f"{1}"', '[x for x in (1,2)]', '1;2', 'min(1,key=abs)', 'sin']
sot = [x for x in doc if not loi(B.tinh, x, {'a': 1.0, 'x': 1.0})]
check(f'{len(doc)} biểu thức xấu đều bị chặn', sot in ([], ['(' * 90 + '1' + ')' * 90]), sot)

# ── B. kho đại lượng ─────────────────────────────────────────────────────────
print('B. Kho đại lượng')
kho = T.kho()
so_dong = len(kho['dai_luong']) + len(kho['hang_so']) + sum(len(b['dong']) for b in kho['bang'].values())
check(f'kho đúng cấu trúc, {len(kho["dai_luong"])} đại lượng + {len(kho["hang_so"])} hằng số + {len(kho["bang"])} bảng tra', not T.soat_kho(kho) and len(kho['dai_luong']) >= 55, T.soat_kho(kho))
check('mỗi dòng có nguồn; dòng chưa đối chiếu không mạo nhận SGK', all(not re.search(r'(?:theo|bảng \S+) SGK KNTT', d['nguon']) for b in kho['bang'].values() for d in b['dong'] if not d['da_doi_chieu']))
hong = copy.deepcopy(kho)
hong['dai_luong']['toc_do_o_to']['khoang'] = [90, 20]
hong['dai_luong']['bien_do_dao_dong']['don_vi'] = 'inch'
check('sửa kho sai thì báo đúng dòng', {x.split(':')[0] for x in T.soat_kho(hong)} == {'toc_do_o_to', 'bien_do_dao_dong'}, T.soat_kho(hong))
that = T.KHO
T.KHO = os.path.join(TMP, 'kho.json')
sua = copy.deepcopy(kho)
sua['dai_luong']['khoang_cach_hai_qua_cau']['khoang'] = [10, 20]
json.dump(sua, open(T.KHO, 'w', encoding='utf-8'), ensure_ascii=False)
rr = {c['nguon_goc']['bo_so']['r'] for c in T.sinh_nhieu(THO[8], 25)}
check('Thầy thu hẹp khoảng trong kho thì câu mới theo ngay', rr and min(rr) >= 10 and max(rr) <= 20, rr)
open(T.KHO, 'w', encoding='utf-8').write('{"dai_luong": {,}}')
os.utime(T.KHO, (1, 1))
check('kho hỏng cú pháp: báo rõ file nào', 'kho_dai_luong.json' in loi(T.kho))
T.KHO = that
T._kho.clear()

# ── C. thử khuôn ─────────────────────────────────────────────────────────────
print('C. Mười khuôn tái tạo đúng câu gốc')
BC = {n: T.thu_khuon(THO[n], GOC[n]) for n in KH}
for n, r in BC.items():
    check(f'câu {n}: {r["dap_an_goc"][:40]} · {r["so_bo"]} bộ số', r['trang_thai'] == 'dat', r['loi'])
check('đủ bốn dạng câu', {k.kieu for k in KH.values()} == set(T.KIEU))
nh = {n: {x['loai'] for x in r['nhan']} for n, r in BC.items()}
check('câu gốc cỡ µC mang nhãn "theo SGK", câu cỡ nC thì không', all('sgk' in nh[n] for n in (12, 36, 72, 88, 107, 134, 137)) and not any('sgk' in nh[n] for n in (8, 129)), nh)
check('nhãn nêu cả cỡ câu gốc lẫn cỡ ngoài đời', any('42 µC' in x['chu'] and '30 nC' in x['chu'] for x in BC[72]['nhan']), BC[72]['nhan'])

# ── D. giải lại bằng cách khác ───────────────────────────────────────────────
print('D. Giải lại từ chữ in trên đề mới')
K, E = 8.9875e9 * 9 / 8.9875, 1.6e-19
_S = r'([+-]?10\^\{-?\d+\}|[+-]?\d+(?:,\d+)?(?:\.10\^\{-?\d+\})?)'


def so(chu, mau):
    m = re.search(mau.replace('#', _S), chu)
    assert m, f'không đọc được /{mau}/ trong: {chu[:200]}'
    v = [T.doc_so(x) for x in m.groups()]
    return v[0] if len(v) == 1 else v


def gan(a, b, ss=.006):
    return abs(a - b) <= ss * max(abs(a), abs(b))


def mot_dung(c, f):
    """Đúng một phương án thoả f, và là phương án app ghi."""
    d = [x[0] for x in c['options'] if f(x[3:])]
    assert d == [c['correct_answer']], f'thoả: {d}, app ghi {c["correct_answer"]}: {c["options"]}'


def g8(c):
    r, F, F2 = so(c['text'], r'cách nhau # cm'), so(c['text'], r'\$F = #'), so(c['text'], r"\$F' = #")
    qq = F * (r / 100) ** 2 / K

    def f(o):
        x, xa = so(o, r'^# cm'), 'ra xa' in o
        assert xa or x < r, 'tiến lại gần mà vượt quá q1'
        return gan(K * qq / ((r + (x if xa else -x)) / 100) ** 2, F2)
    mot_dung(c, f)
    assert .5e-9 <= math.sqrt(qq) <= 30.01e-9, 'điện tích ngoài khoảng đo được'


def g12(c):
    a, b = so(c['text'], r'\$q = #'), so(c['text'], r'bằng \$#') * 1e-6
    assert gan(so(c['dap_an'], r'là \$#'), abs(a - b) / E)
    assert ('di chuyển đi' in c['dap_an']) == (b > a), 'sai chiều êlectron'


def g36(c):
    t = c['text']
    P, q1, l = so(t, r'\$m = #') * 1e-3 * 10, so(t, r'q_\{1\} = #'), so(t, r'dài # cm') / 100
    q2 = so(c['dap_an'], r'= #') * (-1 if 'điện âm' in c['dap_an'] else 1)
    T_moi = P + K * q1 * q2 / l ** 2                                   # đẩy nhau thì kéo căng thêm
    ti = next(v for k, v in {'một nửa': .5, 'một phần tư': .25, 'ba phần tư': .75, 'gấp rưỡi': 1.5, 'gấp đôi': 2, 'gấp ba': 3}.items() if k in t)
    assert gan(T_moi / P, ti)


def g72(c):
    t = c['text']
    r1, eps, F1, r2 = so(t, r'đặt cách nhau # cm trong'), so(t, r'điện môi bằng #'), so(t, r'bằng lực # N'), so(t, r'được đặt cách nhau # cm')
    assert {'parafin': 2, 'dầu hoả': 2.1, 'nước nguyên chất': 81}[re.search(r'trong (\D+?) có hằng', t).group(1)] == eps
    qq = F1 * eps * r1 ** 2
    mot_dung(c, lambda o: gan(so(o, r'^# N'), qq / r2 ** 2))


def g88(c):
    t = c['text']
    q1, q2, q3 = (so(t, rf'q_\{{{i}\}} = #') * 1e-6 for i in (1, 2, 3))
    x, y = so(t, r'OM = #') / 100, so(t, r'ON = #') / 100
    Fx, Fy = -K * q1 * q2 / x ** 2, -K * q1 * q3 / y ** 2
    mot_dung(c, lambda o: gan(so(o, r'^# N'), math.sqrt(Fx * Fx + Fy * Fy)))


def g107(c):
    m, l = so(c['text'], r'khối lượng # g') / 1000, so(c['text'], r'chiều dài # cm') / 100
    B1, B2 = (0, -l), (l * math.sin(math.pi / 3), -l * math.cos(math.pi / 3))
    d = (B2[0] - B1[0], B2[1] - B1[1])
    R = math.hypot(*d)

    def f(o):                                                           # momen quanh điểm treo phải triệt tiêu
        F = K * so(o, r'\$#') ** 2 / R ** 2
        return gan(B2[0] * F * d[1] / R - B2[1] * F * d[0] / R, m * 10 * B2[0], .07)
    mot_dung(c, f)


def _y(c):
    return [x[3:] for x in c['sub_items']]


def g129(c):
    t, y = c['text'], _y(c)
    q = [so(t, r'q_1 = #'), so(t, r'q_2 = #')]
    d = []
    for i in (0, 1):
        n = so(y[i], r'\$#\$ electron')
        d.append(('thừa' in y[i]) == (q[i] < 0) and gan(n * E, abs(q[i])))
    s = sum(q) / 2
    d.append(gan(so(y[2], r'là \$#'), s) and so(y[2], r'là \$#') * s > 0)
    d.append(gan(so(y[3], r'bằng \$#'), K * s * s / (so(y[3], r'varepsilon = #') * (so(y[3], r'cách nhau # cm') / 100) ** 2)))
    return d


def g134(c):
    t, y = c['text'], _y(c)
    q1, q2, q3 = (so(t, rf'q_{i} = #') for i in (1, 2, 3))
    AB, AC, BC = so(t, r'AB cách nhau #'), so(t, r'AC = #'), so(t, r'BC = #')
    A, Bb = (0, AC / 100), (BC / 100, 0)                                # C ở gốc toạ độ
    F = [sum(K * q3 * q * (-P[j]) / math.hypot(*P) ** 3 for q, P in ((q1, A), (q2, Bb))) for j in (0, 1)]
    goc = math.degrees(math.atan2(abs(F[1]), abs(F[0])))
    return [('thừa' in y[0]) == (q3 < 0) and gan(so(y[0], r'\$# *\$ electron') * E, abs(q3)), abs(AC ** 2 + BC ** 2 - AB ** 2) < 1e-6,
            gan(so(y[2], r'độ lớn \$#'), math.hypot(*F)), abs(so(y[3], r'alpha = #') - goc) <= .51]


def g137(c):
    t = c['text']
    q = [so(t, r'q_1 = #') * 1e-6, so(t, r'q_2 = #'), so(t, r'q_3 = #') * 1e-6, so(t, r'q_4 = #')]
    assert gan(T.doc_so(c['correct_answer']) * 1e-6, sum(q) / 4)


def g138(c):
    m = re.search(r'điểm (tăng lên|giảm đi) (\d+) lần .* điểm (tăng lên|giảm đi) (\d+) lần', c['text'])
    r = float(m.group(2)) if m.group(1) == 'tăng lên' else 1 / float(m.group(2))
    q = float(m.group(4)) if m.group(3) == 'tăng lên' else 1 / float(m.group(4))
    F = q * q / r / r
    assert gan(T.doc_so(c['correct_answer']), max(F, 1 / F)) and f'Lực {"tăng" if F > 1 else "giảm"}' in c['ai_solution']


GIAI = {8: g8, 12: g12, 36: g36, 72: g72, 88: g88, 107: g107, 129: g129, 134: g134, 137: g137, 138: g138}
MOI = {}
for n, k in KH.items():
    cau, sai, hang, chu = [], [], collections.Counter(), collections.Counter()
    for ds_mau in ('goc', 'tron') if k.kieu == 'dung_sai' else ('goc',):
        cau += T.sinh_nhieu(k, N, ds_mau, mau_ds=ds_mau, ve_hinh=False)
    MOI[n] = cau
    for c in cau:
        try:
            r = GIAI[n](c)
            if k.kieu == 'dung_sai':
                assert ''.join('Đ' if x else 'S' for x in r) == c['correct_answer'], (r, c['correct_answer'], c['sub_items'])
                assert T.random and AZ.tf_str(AZ.ai_tf(c['ai_solution'])) == c['correct_answer'], 'lời giải ghi khác đáp án'
            if k.kieu == 'trac_nghiem':
                assert len({x[3:] for x in c['options']}) == 4 and [x[:3] for x in c['options']] == ['A. ', 'B. ', 'C. ', 'D. ']
                assert AZ.ai_mcq(c['ai_solution']) == c['correct_answer'], 'lời giải chọn khác đáp án'
                assert all(c['loi_nhieu'][i] for i in range(4) if 'ABCD'[i] != c['correct_answer']), 'phương án nhiễu không gắn lỗi nào'
                v = [so(re.sub(r'^[A-D]\. \$?', '', x), '^#') for x in c['options']]
                d = v['ABCD'.index(c['correct_answer'])]
                hang['lớn nhất' if d == max(v) else 'nhỏ nhất' if d == min(v) else 'giữa'] += 1
                chu[c['correct_answer']] += 1
            for i, x in enumerate(c['loi_nhieu'] if k.kieu == 'dung_sai' else []):       # ý sai phải sai rõ, không sát giá trị đúng
                if x and 'electron' not in c['sub_items'][i]:
                    a, b = so(c['sub_items'][i], r'(?:là|bằng|độ lớn|alpha =) \$?#(?!.*(?:là|bằng) \$)'), so(c['ai_solution'].split('\n')[i], r'(?:=|approx) #[^=]*$')
                    assert abs(a - b) >= .08 * max(abs(a), abs(b)), f'ý sai quá sát giá trị đúng: {a} / {b}'
            if k.kieu == 'tra_loi_ngan':
                assert len(c['correct_answer']) <= 4 and AZ.ai_short(c['ai_solution'])[0] == c['correct_answer']
            assert '{{' not in json.dumps([c['text'], c['options'], c['sub_items'], c['ai_solution'], c['cho_ve']], ensure_ascii=False)
            assert T._gon_chu(c['text']) != T._gon_chu(GOC[n]['text']) and c['doi'] and c['images'] == []
            assert n == 138 or sorted(re.findall(r'\d+', c['text'])) != sorted(re.findall(r'\d+', GOC[n]['text'])), 'chỉ đổi chỗ số của câu gốc'
        except AssertionError as e:
            sai.append((c['nguon_goc']['bo_so'], str(e)))
    can = min(N, k.so_bo()) * (2 if k.kieu == 'dung_sai' else 1)
    bo = {json.dumps(c['nguon_goc']['bo_so'], ensure_ascii=False) for c in cau[:N]}
    check(f'câu {n}: {len(cau)} câu mới, giải lại khớp hết', not sai and len(cau) >= .8 * can and len(bo) == min(len(cau), N), (len(cau), can, len(bo), sai[:2]))
    if hang:
        check(f'câu {n}: đáp án đúng không đoán được theo độ lớn hay vị trí {dict(hang)} {dict(sorted(chu.items()))}',
              max(hang['lớn nhất'], hang['nhỏ nhất']) <= .75 * len(cau) and len(chu) == 4 and min(chu.values()) >= .12 * len(cau))

# ── E. đúng–sai ──────────────────────────────────────────────────────────────
print('E. Đúng–Sai')
for n in (129, 134):
    a = {c['correct_answer'] for c in MOI[n] if c['nguon_goc']['mau_ds'] == 'goc'}
    b = collections.Counter(c['correct_answer'] for c in MOI[n] if c['nguon_goc']['mau_ds'] == 'tron')
    check(f'câu {n}: giữ mẫu gốc thì luôn {GOC[n]["correct_answer"]}', a == {GOC[n]['correct_answer']}, a)
    check(f'câu {n}: trộn thì ra {len(b)} mẫu, không mẫu nào bốn ý như nhau', len(b) >= 6 and not {'ĐĐĐĐ', 'SSSS'} & set(b), b)

# ── F. chữ sạch, đúng là bản đổi số ──────────────────────────────────────────
print('F. Công thức và nhận dạng')
ban = []
for n, cau in MOI.items():
    for c in cau[::5]:
        dong = '\n'.join([c['text'], *c['options'], *c['sub_items'], c['ai_solution']]).split('\n')
        ban += [(n, x) for x in doc_problems([prepare_word_math(x) for x in dong])]
check('qua cổng chất lượng Word: sạch', not ban, ban[:3])
sys.path.insert(0, os.path.join(APP, 'skill', 'tong-hop-de-on', 'scripts'))
import th_chung as C
import th_loc as L
LOAI = {'trac_nghiem': 'trac_nghiem', 'dung_sai': 'dung_sai', 'tra_loi_ngan': 'tra_loi_ngan', 'tu_luan': 'tu_luan'}
kl = {}
for n, cau in MOI.items():
    g = C.van_tay({'loai': LOAI[KH[n].kieu], 'de': GOC[n]['text'], 'phuong_an': GOC[n]['options'], 'y': GOC[n]['sub_items']})
    kl[n] = collections.Counter(L.so_cap(g, C.van_tay({'loai': LOAI[KH[n].kieu], 'de': c['text'], 'phuong_an': c['options'], 'y': c['sub_items']}))[0] for c in cau[:60])
check('không câu mới nào bị coi là trùng câu gốc', not any(x['trung'] for x in kl.values()), kl)
check('đổi số thuần: bộ lọc trùng nhận ra "cùng dạng, khác số liệu" (đổi dấu, đổi chữ thì ghi "nghi")', all(set(kl[n]) == {'dang'} for n in (8, 107, 129, 134)) and all(kl[n]['dang'] for n in kl), kl)

# ── G. hình ──────────────────────────────────────────────────────────────────
print('G. Đề mới không bao giờ đi với hình cũ')
c = T.sinh(KH[134], 5, thu_muc=TMP)
g = c['images'][0]
check('câu có hình: hình mới, vẽ từ chính bộ số của câu', os.path.exists(os.path.join(TMP, g.filename)) and g.filename != 'hinh_goc.png' and not c['cho_ve']
      and all(gan(g.mo_ta['q'][p], so(c['text'], rf'q_{i} = #')) for i, p in enumerate('ABC', 1)) and all(gan(g.mo_ta['canh'][x], so(c['text'], y)) for x, y in (('AC', r'AC = #'), ('BC', r'BC = #'))), g.mo_ta)
xau = [(n, H.ve_mo_ta) for n in ()]
from core import ve_vecto as V
for n in (88, 107, 134):
    for c in MOI[n][:60]:
        de = '\n'.join([c['text'], V.CHO_CHON, *c['sub_items'], *c['options']])
        xau += [(n, x) for ds in c['cho_ve'].values() for m in ds for x in V.kiem(m, de, c['ai_solution'])]
check('180 mô tả hình khớp chữ của câu', not xau, xau[:3])
anh = {T.sinh(KH[n], 1, thu_muc=TMP)['solution_images'][0].filename for n in (88, 107)}
check('lời giải câu tổng hợp lực có hình mới', len(anh) == 2)
k2 = {a: b for a, b in THO[134].items() if a != 'hinh'}
r = T.thu_khuon(k2, GOC[134])
check('câu gốc có hình mà khuôn không khai cách vẽ: trả lại, giữ câu gốc', r['trang_thai'] == 'loi' and any('hình cũ' in x for x in r['loi']), r)
r = T.thu_khuon(THO[8], {**GOC[8], 'text': GOC[8]['text'] + ' như hình bên'})
check('đề nhắc hình mà không có hình: báo', any('không kèm hình' in x for x in r['loi']))
k2 = copy.deepcopy(THO[134])
k2['hinh']['q']['A'] = '=-q1'
check('mô tả hình ngược dấu điện tích: không có câu nào ra', 'hình không vẽ được' in loi(T.sinh, k2, 1, thu_muc=TMP) and T.thu_khuon(k2, GOC[134])['trang_thai'] == 'loi')
giu, H.ve_mo_ta = H.ve_mo_ta, lambda *a, **k: (None, 'giả lập bộ vẽ hỏng')
check('bộ vẽ hỏng: ném lỗi, không trả câu thiếu hình', 'giả lập' in loi(T.sinh, KH[134], 1, thu_muc=TMP))
H.ve_mo_ta = giu
import inspect
check('sinh() không có đường nhận hình cũ', not {'goc', 'cau_goc', 'images'} & set(inspect.signature(T.sinh).parameters))

# ── H. hạt giống ─────────────────────────────────────────────────────────────
print('H. Cùng hạt giống ra cùng câu')
bo = lambda c: {x: c[x] for x in ('text', 'options', 'sub_items', 'correct_answer', 'ai_solution', 'nguon_goc')}
check('gọi lại ra y hệt', all(bo(T.sinh(THO[n], 7, 'tron', ve_hinh=False)) == bo(T.sinh(THO[n], 7, 'tron', ve_hinh=False)) for n in KH))
ma = ("import json,sys;sys.path.insert(0,'.');from core import tuong_tu as T;"
      "print(json.dumps([T.sinh(d['khuon'],7,'tron',ve_hinh=False)['nguon_goc'] for d in json.load(open('test_data/tuong_tu/khuon_bai16.json',encoding='utf-8'))]))")
r = subprocess.run([sys.executable, '-X', 'utf8', '-W', 'ignore', '-c', ma], capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, PYTHONHASHSEED='12345'))
check('tiến trình khác cũng ra y hệt', r.returncode == 0 and json.loads(r.stdout) == [T.sinh(d['khuon'], 7, 'tron', ve_hinh=False)['nguon_goc'] for d in DS], r.stderr[-300:])
c = MOI[129][230]
check('dựng lại từ nguồn gốc đã lưu', bo(T.dung_lai(THO[129], json.loads(json.dumps(c['nguon_goc'])), ve_hinh=False)) == bo(c))
check('khuôn đã sửa thì không dựng lại bừa', 'khuôn đã sửa' in loi(T.dung_lai, {**THO[129], 'ten': 'khác'}, c['nguon_goc']))

# ── I. khuôn sai phải bị trả lại ─────────────────────────────────────────────
print('I. Khuôn sai, đề gốc sai')


def sua(n, **moi):
    k = copy.deepcopy(THO[n])
    k.update(moi)
    return k


def tra(ten, k, g, chu):
    r = T.thu_khuon(k, g)
    check(ten, r['trang_thai'] == 'loi' and any(chu in x for x in r['loi']), r['loi'])


k = copy.deepcopy(THO[8]); k['suy_ra'][1]['bt'] = 'F*n'
tra('công thức sai (quên bình phương): đề gốc không tái tạo được', k, GOC[8], 'không tái tạo được đề gốc')
k = copy.deepcopy(THO[72]); k['suy_ra'][1]['bt'] = 'F1/eps*(r1/r2)**2'
tra('công thức sai: đáp án không có trong đề gốc', k, GOC[72], 'không có phương án này')
tra('đáp án gốc ghi khác', THO[72], {**GOC[72], 'correct_answer': 'C'}, 'đáp án gốc ghi "C"')
tra('quên đưa một số vào biến', sua(8, de=THO[8]['de'].replace('{{r}}', '15')), GOC[8], 'chưa đưa vào biến: 15')
k = copy.deepcopy(THO[8]); k['bien'][0]['goc'] = 18
tra('số gốc chép sai', k, GOC[8], 'không tái tạo được đề gốc')
tra('sửa chữ mà đụng tới con số', sua(8, sua_chu=[['15 cm', '16 cm']]), GOC[8], 'con số')
tra('hằng số lạ', sua(8, hang_so={'k': 8e9}), GOC[8], 'không có trong kho')
tra('đơn vị lạ', sua(8, bien=[{**THO[8]['bien'][0], 'don_vi': 'inch'}, *THO[8]['bien'][1:]]), GOC[8], 'đơn vị lạ')
tra('biểu thức độc hại', sua(8, rang_buoc=['__import__("os").system("calc")']), GOC[8], 'không cho phép')
tra('ràng buộc không ai thoả', sua(8, rang_buoc=['x>100']), GOC[8], 'số gốc không thoả')
tra('ô trống không khớp biến', sua(8, de=THO[8]['de'].replace('{{r}}', '{{rr}}')), GOC[8], '{{rr}}')
# Bài 16, Dạng 2 câu 49: lực đúng là 1,71 N mà mọi phương án đều dùng 1,8 N → phải nói đề gốc sai, không tự sửa
g49 = {'text': 'Tại ba đỉnh A, B, C của một tam giác đều có cạnh 0,3 m đặt ba điện tích $q_A = +2 \\mu C$, $q_B = +9 \\mu C$, $q_C = -8 \\mu C$. Lực tác dụng lên $q_{A}$ có độ lớn',
       'options': ['A. 1,8 N.', 'B. 3,6 N.', 'C. 0,9 N.', 'D. 5,4 N.']}
k49 = {'kieu': 'trac_nghiem', 'hang_so': {'k': 9e9}, 'giu_so': {},
       'bien': [{'ten': 'a', 'goc': .3, 'don_vi': 'm', 'gia_tri': [.1, .2, .3, .4]}, *({'ten': t, 'goc': v, 'don_vi': 'µC'} for t, v in (('qa', 2), ('qb', 9), ('qc', -8)))],
       'suy_ra': [{'ten': 'F1', 'bt': 'k*abs(qa*qb)/a**2', 'don_vi': 'N'}, {'ten': 'F2', 'bt': 'k*abs(qa*qc)/a**2', 'don_vi': 'N'}, {'ten': 'F', 'bt': 'sqrt(F1**2+F2**2-F1*F2)', 'don_vi': 'N'}],
       'de': g49['text'].replace('0,3', '{{a}}').replace('+2 ', '{{qa:+}} ').replace('+9 ', '{{qb:+}} ').replace('-8 ', '{{qc}} '),
       'phuong_an': {'mau': '{{F:~3}} N.', 'nhieu': [{'F': 'F1+F2', 'loi': 'a'}, {'F': 'F1', 'loi': 'b'}, {'F': 'F2', 'loi': 'c'}]}, 'loi_giai': '$F = {{F:~3}}$ N.'}
r = T.thu_khuon(k49, g49)
check('đề gốc sai (câu 49 Dạng 2): báo tính ra 1,71 N, không tự sửa', any('1,71 N' in x and 'đề gốc sai' in x for x in r['loi']), r['loi'])
r = T.thu_khuon({'giu_nguyen': 'câu định tính, không có số để đổi'}, GOC[8])
check('câu không đổi được: báo giữ nguyên kèm lí do', r['trang_thai'] == 'giu_nguyen' and 'định tính' in r['nhac'][0])

tra('khuôn thiếu lời giải', sua(107, loi_giai=''), GOC[107], '"loi_giai"')
r = T.thu_khuon({**THO[72], 'thuc_te': []}, GOC[72])
k = copy.deepcopy(THO[72])
k['phuong_an']['nhieu'] = [x for x in k['phuong_an']['nhieu'] if '(eps*t)' not in x['F2'] and '/t' not in x['F2']]
k['rang_buoc'].append('t>1')
r2 = T.thu_khuon(k, GOC[72])
check('đáp án đúng luôn lớn nhất thì cảnh báo', any('luôn là số lớn nhất' in x for x in r2['nhac']), r2)
check('mười khuôn mẫu không bị cảnh báo đoán được đáp án', not any('đoán được' in x for r1 in BC.values() for x in r1['nhac']))
check('khuôn không gắn kho đại lượng: câu mới mang nhãn', any('không gắn' in x['chu'] for x in r['nhan']), r['nhan'])
rd, no, dat = random.Random(26), [], 0


def pha(x):
    """Phá ngẫu nhiên một chỗ trong khuôn: AI có thể trả bất kì kiểu dữ liệu nào."""
    while True:
        if isinstance(x, dict) and x:
            a = rd.choice(sorted(x))
        elif isinstance(x, list) and x:
            a = rd.randrange(len(x))
        else:
            return
        if isinstance(x[a], (dict, list)) and x[a] and rd.random() < .75:
            x = x[a]
            continue
        if rd.random() < .3:
            del x[a]
        else:
            x[a] = rd.choice([None, 0, -1, 1e400, '', 'abc', '{{x}}', [], {}, [1], {'a': 1}, True, '9**9**9'])
        return


dem, T.THU_TOI_DA = T.THU_TOI_DA, 2500              # phá cấu trúc chứ không đo số bộ: khỏi duyệt hết
for i in range(240):
    n = rd.choice([107, 138, 129, 134])
    k, g = copy.deepcopy(THO[n]), copy.deepcopy(GOC[n])
    if n == 129:
        k['bien'][2] = {'ten': 'r', 'goc': 15, 'don_vi': 'cm', 'gia_tri': [10, 15, 20]}
    pha(k)
    try:
        dat += T.thu_khuon(k, g, so_thu=2)['trang_thai'] == 'dat'
    except Exception as e:  # noqa: BLE001
        no.append((n, type(e).__name__, str(e)[:80]))
T.THU_TOI_DA = dem
check(f'240 khuôn bị phá ngẫu nhiên: không lần nào làm app dừng ({dat} khuôn vẫn đạt vì chỗ phá vô hại)', not no and dat < 110, (dat, no[:4]))

shutil.rmtree(TMP, ignore_errors=True)
print(f'\n{ok}/{ok + fail} đạt')
sys.exit(1 if fail else 0)
