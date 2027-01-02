# -*- coding: utf-8 -*-
"""Hình vectơ của lời giải: core/hinh_giai.py + core/ve_vecto.py và mọi đường xuất. Không gọi AI.

    python test_hinh_giai.py
"""
import copy
import json
import os
import random
import re
import shutil
import sys
import tempfile
import zipfile

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

import config
TMP = tempfile.mkdtemp(prefix='test_hinh_giai_')
os.makedirs(os.path.join(TMP, 'images'))
config.UPLOAD_DIR = TMP

from core import ai_solver as A, azota_export as AZ, exporter as E, hinh_giai as H, ve_vecto as V
from core.document_model import Document, Image, Question, Section
from core.muc_do import collect
from core.model_chain import reset as mc_reset

E.IMG_DIR = AZ.IMG_DIR = os.path.join(TMP, 'images')
ok = fail = 0


def check(name, cond, extra=''):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(('  PASS ' if cond else '  FAIL ') + name + ('' if cond else f' {str(extra)[:400]}'))


VD = {x['ten'].split('_')[0]: x for x in json.load(open('test_data/hinh_giai/vi_du.json', encoding='utf-8'))}
try:
    print('A. Mô tả đúng: kiểm đạt, vẽ được')
    oan = {k: l for k, x in VD.items() if (l := V.kiem(x['mo_ta'], x['de'], x.get('giai', '')))}
    check(f'{len(VD)} đề mẫu không bị chặn oan', not oan, oan)
    de_nhan = []
    for k, x in VD.items():
        r = V.ve(x['mo_ta'], os.path.join(TMP, f'{k}.png'), dpi=100)
        if r['nhan_bi_de'] or not 3 < r['rong_cm'] < 12:
            de_nhan.append((k, r))
    check(f'{len(VD)} hình vẽ được, nhãn không đè nhau, bề rộng vừa cột', not de_nhan, de_nhan)
    treo = {'loai': 'treo', 'goc': 20, 'lech': 'phai', 'kq': {'P': .0147, 'F': 5.35e-3, 'T': .01564}}
    check('con lắc: AI ghi P ở kết quả mà quên khai → vẫn vẽ, lực sai thì vẫn bắt',
          not V.kiem(treo) and V.kiem({**treo, 'kq': {'P': .0147, 'F': .0147}}), V.kiem(treo))
    t = V.tinh(VD['1']['mo_ta'])
    f1, f2 = t['vt']['F_1'], t['vt']['F_2']
    check('hướng theo định luật: q3 âm bị A, B dương hút về phía mình', f1[0] < 0 and f1[1] < 0 < f2[0] and f2[1] < 0, t['vt'])
    check('tổng vectơ khép kín, đúng 4,5 mN', abs(t['so']['F'] - 4.5e-3) < 1e-5 and abs(f1[0] + f2[0] - t['tong'][0]) < 1e-12)

    print('B. Mô tả sai kiểu AI hay mắc: bị bắt, không vẽ')

    def sua(k, f):
        m = copy.deepcopy(VD[k]['mo_ta'])
        f(m)
        return H.ve_mo_ta(m, VD[k]['de'])
    SAI = [('đổi dấu điện tích', '1', lambda m: m['q'].update(C=1e-7)),
           ('cộng đại số hai lực vuông góc', '1', lambda m: m['kq'].update(F=6.3e-3)),
           ('quên bình phương khoảng cách', '1', lambda m: m['kq'].update(F_1=8.1e-4)),
           ('chép sai cạnh', '1', lambda m: m['canh'].update(BC=4)),
           ('hai lực 120° mà lấy F√3', '2', lambda m: m['kq'].update(F=15.6e-3)),
           ('trừ thay vì cộng', '3', lambda m: m['kq'].update(F=1.125e-3)),
           ('con lắc: T = Pcosα', '4', lambda m: m['kq'].update(T=.0173)),
           ('con lắc lệch ngược chiều lực', '4', lambda m: m.update(lech='trai')),
           ('mặt nghiêng: N = P', '5', lambda m: m['kq'].update(N=20)),
           ('góc không có trong đề', '5', lambda m: (m.update(goc=60), m.pop('kq'))),
           ('ném: t = 2h/g', '6', lambda m: m['kq'].update(t=9)),
           ('điện trường tổng hợp sai', '7', lambda m: m['kq'].update(E=2.88e4)),
           ('nhầm góc bù', '8', lambda m: m['kq'].update(F=7.21)),
           ('khai cân bằng mà tổng khác 0', '10', lambda m: m['vt'][0].update(do_lon=12)),
           ('thiếu cạnh', '1', lambda m: m.pop('canh')), ('loại lạ', '1', lambda m: m.update(loai='mach_dien')),
           ('số là chữ', '1', lambda m: m['q'].update(A='q')), ('cạnh là danh sách', '1', lambda m: m.update(canh=[50, 30, 40])),
           ('không phải đối tượng', '1', lambda m: m.clear()),
           ('đề nói cùng chiều mà vẽ ngược chiều', '17', lambda m: (m['luc'][1].update(chieu='xuong'), m['kq'].clear(), m['kq'].update(F=10))), ('hoán đổi d1, d2', '17', lambda m: m['kq'].update(d_1=30, d_2=10)),
           ('hai lực đặt cùng một chỗ', '17', lambda m: m['luc'][1].update(x=0)), ('hợp lực trừ thay vì cộng', '17', lambda m: m['kq'].update(F=10)),
           ('khoảng cách không có trong đề', '17', lambda m: (m['luc'][1].update(x=55), m['kq'].pop('d_1'), m['kq'].pop('d_2'))),
           ('trục quay: moment chưa cân bằng', '18', lambda m: m['luc'][1].update(do_lon=300)), ('trọng lực hướng lên', '18', lambda m: (m.pop('can_bang'), m['luc'][0].update(chieu='len'))),
           ('có trục quay mà còn khai hợp lực', '18', lambda m: m.update(tong='R')), ('ngẫu lực hai lực khác độ lớn', '19', lambda m: m['luc'][1].update(do_lon=10)),
           ('ngẫu lực M = 2F.d', '19', lambda m: m['kq'].update(M=6)), ('ngẫu lực cùng chiều', '19', lambda m: m['luc'][1].update(chieu='len')), ('thanh thiếu vị trí lực', '17', lambda m: m['luc'][0].pop('x'))]
    lot = [t for t, k, f in SAI if sua(k, f)[0] is not None or not sua(k, f)[1]]
    check(f'{len(SAI)}/{len(SAI)} mô tả sai bị bắt kèm lí do', not lot, lot)
    truoc = set(os.listdir(E.IMG_DIR))
    im, ly_do = H.ve_mo_ta(VD['1']['mo_ta'], VD['1']['de'])
    im2, _ = H.ve_mo_ta(copy.deepcopy(VD['1']['mo_ta']), VD['1']['de'])
    check('vẽ lại cùng mô tả không đẻ thêm ảnh, không để lại tệp tạm', im and im.filename == im2.filename
          and len(set(os.listdir(E.IMG_DIR)) - truoc) == 1, os.listdir(E.IMG_DIR))
    R, loi_ma = random.Random(5), []
    for i in range(60):
        a, b = R.randint(3, 9), R.randint(3, 9)
        m = R.choice([
            {'loai': 'dien', 've': R.choice('FE'), 'canh': {'AB': R.randint(abs(a - b) + 1, a + b - 1), 'AC': a, 'BC': b}, 'tai': 'C',
             'q': {k: R.choice([1, -1]) * R.randint(1, 9) * 1e-8 for k in 'ABC'}},
            {'loai': 'treo', 'goc': R.choice([5, 10, 30, 45, 60, 70]), 'P': 1, 'q': R.choice([1, -1]), 'lech': R.choice(['phai', 'trai'])},
            {'loai': 'nghieng', 'goc': R.choice([10, 20, 30, 45, 60]), 'P': R.randint(1, 50), 'mu': R.choice([0, .1, .5]), 'chieu': R.choice(['xuong', 'len'])},
            {'loai': 'nem', 'v0': R.randint(5, 40), 'goc': R.choice([0, 30, 45, 60]), 'h': R.choice([5, 45, 80]), 'g': 10},
            {'loai': 'vecto', 'tong': 'F', 'vt': [{'ten': f'F_{j + 1}', 'do_lon': R.randint(2, 9), 'huong': R.randint(0, 23) * 15} for j in range(3)]},
            {'loai': 'thanh', 'dv': 'cm', 'tong': 'F', 'luc': [{'ten': f'F_{j + 1}', 'do_lon': R.randint(1, 90), 'x': R.randint(0, 60), 'chieu': R.choice(['len', 'xuong'])} for j in range(R.randint(2, 3))]},
            {'loai': 'thanh', 'dv': 'm', 'nghieng': R.choice([0, 0, 30, -45]), 'truc': {'ten': 'O', 'x': R.randint(0, 9)}, 'luc': [{'ten': f'F_{j + 1}', 'do_lon': R.randint(1, 50), 'x': R.randint(0, 9), 'huong': R.randint(0, 23) * 15} for j in range(R.randint(1, 4))]}])
        try:
            V.ve(m, os.path.join(TMP, 'ngau.png'), dpi=60)
        except V.MoTaSai:
            pass
        except Exception as e:  # noqa: BLE001
            loi_ma.append((m, repr(e)))
    check('60 mô tả ngẫu nhiên: không lỗi mã', not loi_ma, loi_ma[:2])

    print('B2. Ca do người soát tìm ra (26/12/2026)')
    ng = {'loai': 'nghieng', 'goc': 30, 'm': 2, 'g': 10}
    DE_NG = 'Vật 2 kg trên mặt phẳng nghiêng 30°, lấy g = 10 m/s^2. '
    K = lambda m, de='', giai='': V.kiem(m, de, giai)
    check('lực giữ F thiếu chiều → bác; khai lên thì F ngược chiều P_x', K({**ng, 'F': 10, 'kq': {'N': 17.3}}) and
          V.tinh({**ng, 'F': 10, 'chieu_F': 'len', 'dung_yen': True})['vt']['F'][0] > 0)
    check('đứng yên / chạy đều mà lực dọc mặt chưa cân bằng → bác', K({**ng, 'F': 4, 'chieu_F': 'len', 'dung_yen': True, 'kq': {'N': 17.3}})
          and K({**ng, 'F': 4, 'chieu_F': 'len', 'deu': True, 'chieu': 'len', 'kq': {'N': 17.3}})
          and not K({**ng, 'mu': .2, 'F': 13.46, 'chieu_F': 'len', 'deu': True, 'chieu': 'len', 'kq': {'F': 13.46}}))
    check('đề nói trượt lên mà khai xuống → bác; "đi lên" hiểu đúng; chữ lạ thì báo',
          K({**ng, 'mu': .2, 'chieu': 'xuong', 'kq': {'N': 17.3}}, DE_NG + 'Vật trượt lên mặt phẳng nghiêng, hệ số ma sát 0,2.')
          and V.tinh({**ng, 'mu': .2, 'chieu': 'đi lên'})['chieu'] == -1 and K({**ng, 'mu': .2, 'chieu': 'trái'}))
    check('kéo đều lên dốc: F là ẩn phải tìm, có trong lời giải thì nhận', not K(
        {**ng, 'm': 50, 'mu': .2, 'F': 336.6, 'chieu_F': 'len', 'chieu': 'len', 'deu': True, 'kq': {'F': 336.6}},
        'Kéo đều vật 50 kg lên mặt phẳng nghiêng 30°, hệ số ma sát 0,2, g = 10 m/s^2. Tính lực kéo.', '$F = 336,6$ N'))
    nhan = {**ng, 'm': 4, 'mu': 0, 'F': 20, 'chieu_F': 'len', 'dung_yen': True, 'kq': {'N': 34.64, 'F': 20}}
    im4, l4 = H.ve_mo_ta(nhan, 'Vật 4 kg đứng yên trên mặt phẳng nghiêng nhẵn 30° nhờ sợi dây, g = 10 m/s^2.', '$\\vec{P} + \\vec{N} + \\vec{T} = \\vec{0}$, $T = 20$ N')
    check('mặt nhẵn: không vẽ ma sát do sai số làm tròn; lời giải gọi là T thì hình ghi T', im4 and set(V.tinh(im4.mo_ta)['vt']) == {'P', 'N', 'T'}, l4)
    dq = V.dien_tich_trong_de
    check('dấu điện tích: gạch dài của Word, Q không chỉ số, "lần lượt là"', dq('q3 = –10^{-7} C')['q3'] == -1 and dq('điện tích $Q = -4.10^{-8}$ C')['q'] == -1
          and dq('hai điện tích $q_1$, $q_2$ lần lượt là 6,0 μC và –2,0 μC') == {'q1': 1, 'q2': -1}
          and dq('q1 = 2 μC và q2 = -8 μC. Tìm q3.\n' + V.CHO_CHON + '\nA. q3 = -8 μC\nB. q3 = 8 μC') == {'q1': 1, 'q2': -1})
    hai = {'loai': 'dien', 've': 'F', 'canh': {'AB': 3}, 'dv': 'cm', 'q': {'A': 6e-6, 'B': 2e-6}, 'tai': 'B', 'ten_q': {'A': 'q_1', 'B': 'q_2'}, 'kq': {'F_{12}': 120}}
    check('khai ngược dấu ở đề viết "lần lượt" → bác', K(hai, 'Hai điện tích q1, q2 lần lượt là 6,0 μC và –2,0 μC cách nhau 3 cm. Tính lực điện.'))
    check('bỏ tên điện tích để né kiểm dấu → bác', K({k: v for k, v in hai.items() if k != 'ten_q'}, 'q1 = 6 μC, q2 = -2 μC cách nhau 3 cm.'))
    t2 = V.tinh({**hai, 'tai': 'A', 'ten': {'B': 'F_{21}'}})
    check('cặp lực: khai điểm nào cũng đúng tên F_{nguồn, vật chịu}', t2['cap'] == ('F_{21}', 'F_{12}') and V.tinh(hai)['cap'] == ('F_{12}', 'F_{21}')
          and V.tinh({**hai, 'tai': 'A'})['cap'][0] == 'F_{21}')
    check('ẩn tìm ra trong lời giải (góc lệch, tầm cao) thì không bác oan', not K({'loai': 'treo', 'goc': 45, 'P': .001, 'lech': 'phai', 'kq': {'F': .001}},
          'Quả cầu 0,1 g, q = 10^{-8} C treo trong điện trường 10^5 V/m. Tính góc lệch của dây treo.', '$\\tan\\alpha = \\frac{F}{P} = 1$, $\\alpha = 45^\\circ$, $P = 0,001$ N')
          and not K({'loai': 'nem', 'v0': 30, 'h': 80, 'g': 10, 'kq': {'t': 4}}, 'Ném ngang từ độ cao 80 m, tầm xa 120 m. Tìm v0.', '$v_0 = 30$ m/s'))
    check('vận tốc chạm đất không khai lúc nào vẫn khớp', not K({'loai': 'nem', 'v0': 20, 'h': 45, 'g': 10, 'kq': {'v': 36.06}}, 'v0 = 20 m/s, h = 45 m, g = 10.'))
    ba = {'loai': 'vecto', 'can_bang': True, 'vt': [{'ten': 'P', 'do_lon': 20, 'huong': 90}, {'ten': 'T_1', 'do_lon': 17.32, 'huong': -120}, {'ten': 'T_2', 'do_lon': 10, 'huong': -30}]}
    check('ba lực lật ngược (P hướng lên) → bác', K(ba))
    hl = {'loai': 'vecto', 'vt': [{'ten': 'F_1', 'do_lon': 6, 'huong': 60}, {'ten': 'F_2', 'do_lon': 8, 'huong': 0}], 'tong': 'F'}
    check('nhãn góc khác góc thật → bác; độ lớn không có trong đề → bác', K({**hl, 'cung': [['F_1', 'F_2', '30°']]}) and not K({**hl, 'cung': [['F_1', 'F_2', '60°']]})
          and K({**hl, 'vt': [{'ten': 'F_1', 'do_lon': 3, 'huong': 120}, hl['vt'][1]]}, 'Hai lực 6 N và 8 N hợp nhau 60°.'))
    check('thiếu "kq" ở bài có số → bác; đại lượng lạ trong kq thì bỏ qua', K({k: v for k, v in VD['1']['mo_ta'].items() if k != 'kq'}, VD['1']['de'])
          and not K({**ng, 'mu': .2, 'chieu': 'xuong', 'kq': {'N': 17.3, 'a': 3.27, 'A_{ms}': 9, 'F_ms': 3.46}}))
    vang = [m for m in ({**VD['1']['mo_ta'], 'kq': [1, 2]}, {**VD['1']['mo_ta'], 'ten_q': ['q_1']}, {**VD['1']['mo_ta'], 'eps': 0}, {**VD['9']['mo_ta'], 'diem': {'A': []}},
                        {**ng, 'kq': 'N = 17'}, {'loai': 'vecto', 'vt': [{'ten': None, 'do_lon': 1}]}, {'loai': 'treo', 'goc': 30, 'F': 'F_d', 'luc': ['x']}) if H.ve_mo_ta(m, VD['1']['de'])[0]]
    check('mô tả sai kiểu dữ liệu: không ném lỗi, không vẽ bừa', len(vang) <= 1, vang)

    print('B3. Lực đặt ở những điểm khác nhau: không bao giờ vẽ cùng giá (Thầy báo 02/01/2027)')
    t17, t20 = V.tinh(VD['17']['mo_ta']), V.tinh(VD['20']['mo_ta'])
    check('cùng chiều: giá hợp lực nằm giữa, gần lực lớn hơn', abs(t17['moc'] - 10) < 1e-9 and t17['so']['F'] == 20, t17['so'])
    check('ngược chiều: giá hợp lực nằm ngoài, về phía lực lớn hơn', abs(t20['moc'] - 45) < 1e-9 and t20['so']['F'] == 16 and t20['tong'][1] < 0, t20['so'])
    chung = {'loai': 'vecto', 'vt': [{'ten': 'F_1', 'do_lon': 18, 'huong': 90}, {'ten': 'F_2', 'do_lon': 6, 'huong': 90}], 'tong': 'F', 'kq': {'F': 24}}
    hai = {'loai': 'vecto', 'vt': [{'ten': 'P', 'do_lon': 20, 'huong': -90}, {'ten': 'T', 'do_lon': 20, 'huong': 90}], 'can_bang': True}
    phai_bac = ['Hai lực F1, F2 song song cùng chiều, cách nhau 30 cm. F1 = 18 N, F2 = 6 N, hợp lực 24 N.', 'Một người gánh hai thúng, thúng gạo 18 N, thúng ngô 6 N, đòn gánh dài 1 m.',
                'Thanh AB đồng chất dài 30 cm chịu lực 18 N và 6 N.', 'Cầu bập bênh có hai em ngồi, trọng lượng 18 N và 6 N.', 'Tấm ván bắc qua mương đè lên hai điểm tựa 18 N và 6 N.']
    lot = [d for d in phai_bac if not any('"thanh"' in x for x in K(chung, d, '$F = 24$ N'))]
    check('hai lực song song khai chung gốc → bác, chỉ sang loại "thanh"', not lot, lot)
    duoc = [(chung, 'Hai lực 18 N và 6 N cùng chiều, cùng tác dụng vào một chất điểm.'), (hai, 'Một vật nặng 20 N treo vào sợi dây thẳng đứng. Tính lực căng.'),
            ({**hai, 'vt': [hai['vt'][0], {'ten': 'F', 'do_lon': 20, 'huong': 90}]}, 'Hạt bụi nằm cân bằng giữa hai bản kim loại song song nằm ngang, P = 20 N.'),
            ({'loai': 'vecto', 'can_bang': True, 'vt': [{'ten': 'F', 'do_lon': 20, 'huong': 0}, {'ten': 'F_{ms}', 'do_lon': 20, 'huong': 180}]}, 'Kéo vật trên sàn bằng lực 20 N song song với mặt sàn, lực ma sát 20 N.')]
    oan = [(d, l) for m, d in duoc if (l := K(m, d, '$F = 24$ N'))]
    check('các lực đặt lên một chất điểm, hai lực cân bằng, hai bản song song: không bị bác oan', not oan, oan)
    check('đơn vị cánh tay đòn khác đề (lời giải đổi ra mét) vẫn khớp', not V.kiem({**VD['17']['mo_ta'], 'kq': {'F': 20, 'd_1': .1, 'd_2': .3}}, VD['17']['de'], VD['17']['giai']))

    LL = lambda t, f, x, c: {'ten': t, 'do_lon': f, 'x': x, 'chieu': c}
    TH = lambda luc, **k: {'loai': 'thanh', 'luc': luc, **k}
    DE40 = 'Hai lực F_1, F_2 song song cùng chiều đặt ở hai đầu thanh nhẹ dài 40 cm, F_1 = 15 N, F_2 = 5 N.'
    m1, g1 = TH([LL('F_1', 15, 0, 'len'), LL('F_2', 5, .4, 'len')], dv='cm', tong='F', kq={'F': 20, 'd_1': .1, 'd_2': .3}), '$F=20$ N, $d_1 = 0,1$ m, $d_2 = 0,3$ m'
    m2, g2 = TH([LL('F_1', 15, 0, 'len'), LL('F_2', 5, 40, 'len')], tong='F', kq={'F': 20, 'd_1': 10, 'd_2': 30}), '$F=20$ N, $d_1 = 10$ cm, $d_2 = 30$ cm'
    check('khai nhầm, quên đơn vị dài: bị bắt, không vẽ "d_1 = 0,1 cm"', K(m1, DE40, g1) and K(m2, DE40, g2), (K(m1, DE40, g1), K(m2, DE40, g2)))
    check('app tự đổi về đúng đơn vị khớp với đề', V.chinh_don_vi(m1, DE40, g1)['dv'] == 'm' and V.chinh_don_vi(m2, DE40, g2)['dv'] == 'cm')
    DE6 = 'Thanh AB dài 6 m, trục quay O cách A 2 m, P = 100 N đặt tại A. Tính lực F đặt tại B để thanh cân bằng.'
    sai_cb = [m for m in (TH([LL('P', 100, 0, 'xuong'), LL('F', 50, 3, 'xuong')], dv='m', truc={'ten': 'O', 'x': 2}, kq={'F': 50}), TH([LL('P', 100, 0, 'xuong'), LL('F', 50, 6, 'len')], dv='m', truc={'ten': 'O', 'x': 2}, kq={'F': 50}))
              if not K(m, DE6, '$F.OB = P.OA$, $F = 50$ N')]
    check('đề nói cân bằng mà moment của hình không cân: bị bắt dù AI quên "can_bang"', not sai_cb, sai_cb)
    DUNG = [  # (mô tả đúng, đề, lời giải) từng bị bác oan
        (TH([LL('P', 30, .8, 'xuong')], dv='m', truc={'ten': 'A', 'x': 0}, kq={'M': 24, 'd': .8}), 'Thanh AB dài 2 m, trọng lượng 30 N, trọng tâm cách đầu A 0,8 m, quay quanh trục qua A. Tính moment của trọng lực đối với A.', '$M = P.d = 30.0,8 = 24$ N.m'),
        (TH([LL('P', 100, 3, 'xuong'), LL('F', 20, 6, 'len')], dv='m', truc={'ten': 'A', 'x': 0}, kq={'M': 180}), 'Thanh AB dài 6 m trục quay A; P = 100 N đặt ở giữa, F = 20 N hướng lên tại B. Tổng moment?', '$M = 300 - 120 = 180$ N.m'),
        (TH([LL('F', 12, 0, 'len'), LL("F'", 12, 40, 'xuong')], dv='cm', ngau_luc=True, truc={'ten': 'O', 'x': 20}, kq={'M': 4.8, 'd': 40}),
         "Ngẫu lực gồm hai lực F = F' = 12 N tác dụng lên vô lăng đường kính 40 cm, trục quay O ở tâm. Tính moment ngẫu lực.", '$M = F.d = 12.0,4 = 4,8$ N.m'),
        (TH([LL('P_1', 30, 0, 'xuong'), LL('F_1', 10, 80, 'xuong')], dv='cm', truc={'ten': 'O', 'x': 20}, can_bang=True, kq={'F_1': 10, 'd_1': 20, 'd_2': 60}),
         'Thanh nhẹ quay quanh O. Vật m_1 = 3 kg treo cách O 20 cm bên trái; lực F_1 thẳng đứng đặt cách O 60 cm bên phải. Tính F_1. g = 10.', '$P_1 = 30$ N, $F_1 = 10$ N, $d_1=20$ cm, $d_2=60$ cm'),
        ({'loai': 'thanh', 'dv': 'cm', 'nghieng': 90, 'luc': [{'ten': 'F', 'do_lon': 20, 'x': 50, 'huong': 0}], 'truc': {'ten': 'A', 'x': 0}, 'kq': {'M': 10}},
         'Thanh AB dài 50 cm dựng thẳng đứng trục quay ở A, lực F = 20 N nằm ngang đặt ở B. Tính moment.', '$M = 20.0,5 = 10$ N.m'),
        (TH([LL('P', 600, .6, 'xuong'), LL('F', 240, 1.5, 'len')], dv='m', truc={'ten': 'O', 'x': 0}, can_bang=True, kq={'N': 360}), 'Xe cút kít chở P = 600 N cách trục bánh xe 0,6 m, tay cầm cách trục 1,5 m, F = 240 N. Tính phản lực của mặt đất lên bánh xe.', '$N = P - F = 360$ N'),
        *[({'loai': 'vecto', 'can_bang': True, 'vt': [{'ten': a, 'do_lon': 20, 'huong': h1}, {'ten': b, 'do_lon': 20, 'huong': h2}]}, de, '') for de, a, b, h1, h2 in (
            ('Một thanh thép dài 2 m, trọng lượng 20 N được treo thẳng đứng bằng một sợi dây buộc ở đầu trên. Tính lực căng dây.', 'P', 'T', -90, 90),
            ('Một thanh đồng chất nặng 20 N đặt nằm yên trên mặt bàn nằm ngang. Biểu diễn trọng lực và phản lực.', 'P', 'N', -90, 90),
            ('Lực kéo và lực ma sát cùng nằm trên một đường thẳng. Giá của hai lực trùng nhau, F1 = 20 N, F2 = 20 N.', 'F_1', 'F_2', 0, 180))]]
    oan = []
    for j, (m, de, g) in enumerate(DUNG):
        l = K(m, de, g)
        if not l:
            r = V.ve(m, os.path.join(TMP, f'dung{j}.png'), dpi=90)
            l = ['nhãn đè nhau'] if r['nhan_bi_de'] else []
        if l:
            oan.append((j, l))
    check(f'{len(DUNG)} mô tả đúng từng bị bác oan: đều được vẽ', not oan, oan)
    m = TH([LL('P_{vật}', 300, 0, 'xuong'), LL('P_{thanh}', 200, 2, 'xuong'), LL('F', 33.33, 4, 'xuong')], dv='m', truc={'ten': 'O', 'x': 1}, can_bang=True, kq={'F': 33.3})
    im_t, l_t = H.ve_mo_ta(m, 'Thanh AB đồng chất dài 4 m, trọng lượng 200 N, trục quay O cách A 1 m. Ở A treo vật 300 N. Lực F đặt ở B để cân bằng?',
                       r'$P_{\text{vật}}.OA = P_{\text{thanh}}.OG + F.OB$; $F_A = 300$ N, $F = 33,3$ N', TMP)
    check('tên lực viết bằng \\text{} trong lời giải vẫn khớp với hình', im_t is not None, l_t)

    print('C. Nhận câu cần hình, tách khối [HÌNH]')
    sot = [k for k, x in VD.items() if H.can_hinh(x['de']) == 0]
    check('đề mẫu nào cũng được nhận là cần hoặc có thể cần hình', not sot, sot)
    bat = [k for k in ('1', '2', '3', '5', '6', '7', '9', '11', '12') if H.can_hinh(VD[k]['de']) != 2]
    check('lực tổng hợp, mặt nghiêng, ném, điện trường tổng hợp: bắt buộc', not bat, bat)
    check('câu lý thuyết, câu thay số một vectơ: không nhắc tới hình', [H.can_hinh(s) for s in (
        'Đơn vị của điện tích là gì?', 'Tính nhiệt lượng cần để đun 2 kg nước từ 20 °C lên 100 °C.', 'Phát biểu định luật Coulomb.')] == [0, 0, 0])
    check('câu thật của Thầy: lực lên q3, điện trường tại C, hai lực 6 N và 8 N', [H.can_hinh(s) for s in (
        'Hai điện tích $q_{1} = 8.10^{-8}$ C và $q_{2} = -8.10^{-8}$ C đặt ở A và B (AB = 6 cm). Tính lực tác dụng lên $q_{3}$ đặt tại C: a) CA = 4 cm',
        'Hai điện tích q1 = 2.10^{-8} C, q2 = -2.10^{-8} C. Tính cường độ điện trường tại C biết AC = 8 cm, BC = 6 cm.',
        'Chất điểm chịu tác dụng đồng thời của hai lực 6 N và 8 N vuông góc.', 'Tổng hợp 2 lực F1 = 3 N, F2 = 4 N.',
        'Đèn nặng 20 N treo vào điểm O giữa hai dây OA, OB. OB hợp với phương thẳng đứng góc 60°. Tính lực căng của mỗi dây.',
        'Quả cầu 0,1 g treo bằng sợi chỉ trong điện trường E = 10^5 V/m. Tính góc lệch của dây treo.')] == [2] * 6)
    check('rơi tự do, đồ thị, từ trường, câu đời thường: không bắt có hình', [H.can_hinh(s) for s in (
        'Hòn đá rơi tự do từ độ cao 20 m so với mặt đất. Tính thời gian rơi.', 'Vẽ đồ thị vận tốc theo thời gian, v0 = 5 m/s.',
        'Đồ thị nào sau đây có thể biểu diễn sự phụ thuộc của lực tương tác vào khoảng cách, r = 2 cm?', 'Đoạn dây dẫn 20 cm mang dòng 5 A hợp với cảm ứng từ góc 30°. Tính lực từ.',
        'Cần phối hợp lực lượng 20 người.')] == [0] * 5)
    js1 = json.dumps(VD['1']['mo_ta'], ensure_ascii=False)
    for ten, tho in (('một dòng', f'$F = 4,5$ mN\n[HÌNH] {js1}'), ('trong khối ```', f'$F = 4,5$ mN\n[HÌNH]\n```json\n{js1}\n```'),
                     ('in đậm', f'$F = 4,5$ mN\n**[HÌNH]**: {js1}')):
        sach, ds = H.tach_hinh(tho)
        check(f'tách khối {ten}', sach == '$F = 4,5$ mN' and ds == [VD['1']['mo_ta']], (sach, ds))
    sach, ims, loi = H.tach_va_ve('Lời giải => Chọn B\n[HÌNH] {"loai":"dien", hỏng', '')
    check('JSON hỏng: gỡ khỏi lời giải, giữ chữ, báo lí do', sach == 'Lời giải => Chọn B' and not ims and loi, (sach, loi))
    check('không câu nào cần → không thêm lời dặn', H.dan_ve({}) == '' and H.dan_ve({1: 0}) == '')
    lech = {t: H.tach_hinh(t) for t in (f'Giải.\n**[HÌNH]:** {js1}', f'Giải.\n[HÌNH] `{js1}`', f'Giải.\n[HÌNH] [{js1}]', f'Giải.\n[HÌNH 1] {js1}',
                                        f'Giải.\n[HÌNH VẼ] {js1}', f'Giải.\n[HÌNH] {js1}}}', f'Giải.\n[HÌNH] {js1[:-1]}')}
    check('AI viết lệch khuôn vẫn tách sạch và đọc được', all(s == 'Giải.' and d == [VD['1']['mo_ta']] for s, d in lech.values()), [v for v in lech.values() if v[0] != 'Giải.'])
    for hong in (js1[:-1], js1.replace('"cm"', '"cm', 1)):
        s, d = H.tach_hinh(f'$N = 17,3$ N\n[HÌNH] {hong}\n$F = 3,46$ N => Đáp số: 3,46 N')
        check('JSON thiếu dấu đóng: phần lời giải phía sau còn nguyên', s == '$N = 17,3$ N\n\n$F = 3,46$ N => Đáp số: 3,46 N' or s == '$N = 17,3$ N\n$F = 3,46$ N => Đáp số: 3,46 N', s)
    check('"[HÌNH] Không cần." bị gỡ, "[HÌNH A]" của phương án được giữ', H.tach_hinh('Chọn B.\n[HÌNH] Không cần.')[0] == 'Chọn B.'
          and H.tach_hinh('Theo [HÌNH A] thì đúng')[0] == 'Theo [HÌNH A] thì đúng')
    ps = A._parse_solutions(f'[CÂU 1] a\n[CÂU 2] N = 5 N\n[CÂU 3] c\n[CÂU 2] [HÌNH] {js1}', {'1': 'x', '2': 'y', '3': 'z'})
    check('AI gom khối hình xuống cuối: không đè mất lời giải', ps['y'].startswith('N = 5 N\n[HÌNH]') and ps['z'] == 'c', ps)
    d = H.dan_ve({3: 2, 5: 1})
    check('lời dặn kê đúng số câu, không có dấu gạch chéo ngược', 'CÓ HÌNH: 3.' in d and d.rstrip().endswith('5.') and '\\' not in d)

    print('D. Giải bài: tách, vẽ, hỏi lại (AI giả)')
    q1 = Question(number=1, text=VD['1']['de'])
    q2 = Question(number=2, text='Đơn vị của điện tích là gì?', options=['A. V', 'B. C', 'C. N', 'D. J'])
    q3 = Question(number=3, text=VD['8']['de'], kind='vi_du')
    doc = Document(title='Đ', grade=11, sections=[Section(type='bai_tap', label='I', questions=[q1, q2, q3])])
    gui = []

    def ai(prompt, model, key, system=None, images=None, **k):
        gui.append((system, prompt))
        if system == H.LOI_DAN_RIENG:
            return '[CÂU 1] [HÌNH] ' + json.dumps(VD['8']['mo_ta'], ensure_ascii=False)
        sai = copy.deepcopy(VD['8']['mo_ta'])
        sai['kq']['F'] = 14
        tl = {'1': f'$F = 4,5.10^{{-3}}\\text{{N}}$ => Đáp số: 4,5 mN\n[HÌNH] {js1}', '2': 'Culông. => Chọn B',
              '3': '$F = 14$ N\n[HÌNH] ' + json.dumps(sai, ensure_ascii=False)}
        return '\n'.join(f'[CÂU {n}]\n{tl[n]}' for n in re.findall(r'^\[CÂU (\d+)\]', prompt, re.M))
    goc = A._call_gemini
    A._call_gemini = ai
    try:
        ev = list(A.stream_solve_document(doc, '', 'AIzaX', '', '', 'gemini-x'))
        cuoi = ev[-1]
        check('lời giải sạch, không lẫn JSON', all('HÌNH' not in s and '{"' not in s for s in cuoi['solutions'].values())
              and len(cuoi['solutions']) == 3, cuoi['solutions'])
        check('câu đúng có hình, câu không cần thì không', q1.id in cuoi['figures'] and q2.id not in cuoi['figures'])
        check('khai lệch kết quả → hỏi lại riêng mô tả kèm chỗ sai, không giải lại', q3.id in cuoi['figures']
              and sum(s == H.LOI_DAN_RIENG for s, _ in gui) == 1 and 'lần trước bị bác: F:' in gui[-1][1], gui[-1][1][-300:])
        check('lời dặn vẽ hình nối ở cuối đề, lời dặn hệ thống của Giải bài giữ nguyên',
              gui[0][0] in (None, A.SYSTEM_PROMPT) and 'CÂU BẮT BUỘC CÓ HÌNH' in gui[0][1])
        check('ảnh của lời giải có thật trên đĩa', all(os.path.exists(os.path.join(E.IMG_DIR, i['filename']))
                                                     for l in cuoi['figures'].values() for i in l))
        A._call_gemini = lambda p, m, k, system=None, images=None, **kw: '[CÂU 1] KHÔNG' if system == H.LOI_DAN_RIENG else \
            f'[CÂU 1]\n$F = 4,5$ mN'
        A._call_gemini = lambda p, m, k, system=None, images=None, **kw: '[CÂU 1]\nTốt [HÌNH] {"loai":"dien","kq":[1,2],"q":3}\n[CÂU 2]\nChọn B\n[CÂU 3]\nTốt'
        cuoi = list(A.stream_solve_document(doc, '', 'AIzaX', '', '', 'gemini-x'))[-1]
        check('mô tả hỏng kiểu dữ liệu không làm mất lời giải câu nào', cuoi['type'] == 'done' and cuoi['solutions'][q1.id] == 'Tốt'
              and not cuoi['khong_giai'], cuoi)
        A._call_gemini = lambda p, m, k, system=None, images=None, **kw: '[CÂU 1] KHÔNG' if system == H.LOI_DAN_RIENG else \
            f'[CÂU 1]\n$F = 4,5$ mN'
        hinh = {}
        s = A.solve_document(Document(sections=[Section(type='khac', questions=[q1])]), 'AIzaX', model_theory='gemini-x',
                             model_exercise='gemini-x', hinh=hinh)
        check('AI không khai được → vẫn có lời giải, nêu lí do chưa có hình', s[q1.id] == '$F = 4,5$ mN' and not hinh['figures']
              and hinh['hinh_loi'].get(q1.id), hinh)
    finally:
        A._call_gemini = goc
        mc_reset()

    print('E. Lưu và xuất')
    im8 = H.ve_mo_ta(VD['8']['mo_ta'], VD['8']['de'])[0]
    q1.ai_solution, q1.solution_images = '$F = 4,5.10^{-3}\\text{N}$ => Đáp số: 4,5 mN', [im]
    q2.ai_solution = 'Culông. => Chọn B'
    q3.ai_solution, q3.solution_images = '$F = 12,2$ N', [im8]
    h0 = [e['hash'] for e in collect(doc)]
    d2 = Document.from_dict(json.loads(json.dumps(doc.to_dict())))
    qq = d2.sections[0].questions
    check('lưu rồi mở lại còn đủ hình và mô tả', qq[0].solution_images[0].filename == im.filename and qq[0].solution_images[0].mo_ta == im.mo_ta)
    qq[0].solution_images = []
    check('thêm / bớt hình lời giải không làm mất mức độ đã duyệt', [e['hash'] for e in collect(d2)] == h0)
    cu = Question.from_dict({'id': 'x', 'text': 'cũ'})
    check('tài liệu cũ không có trường này vẫn mở được', cu.solution_images == [])

    def anh(f):
        return sum('media/' in n for n in zipfile.ZipFile(f).namelist())
    co, khong = os.path.join(TMP, 'co.docx'), os.path.join(TMP, 'khong.docx')
    E.export_word(doc, co, True, {})
    E.export_word(doc, khong, False, {})
    check('Word: bản đáp án có 2 hình, bản học sinh không có', anh(co) - anh(khong) == 2, (anh(co), anh(khong)))
    pdf = os.path.join(TMP, 'co.pdf')
    E.export_pdf(doc, pdf, True, {})
    import fitz
    with fitz.open(pdf) as f:
        n_pdf = sum(len(p.get_images()) for p in f)
    E.export_pdf(doc, pdf, False, {})
    with fitz.open(pdf) as f:
        n_hs = sum(len(p.get_images()) for p in f)
    check('PDF: bản đáp án có thêm hình', n_pdf - n_hs >= 2, (n_pdf, n_hs))
    az = os.path.join(TMP, 'az.docx')
    AZ.export_azota(doc, az, with_solutions=True)
    n1 = anh(az)
    AZ.export_azota(doc, az, with_solutions=False)
    check('Azota: kèm lời giải thì có hình, không kèm thì không', (n1, anh(az)) == (2, 0), (n1, anh(az)))
    from tai_lieu import dung_bo_ba
    from tai_lieu.soat import soat_bo_ba
    bc = dung_bo_ba(doc, os.path.join(TMP, 'tl'))
    n_goc, n_h, n_v = (anh(bc[k]) for k in ('goc', 'hs', 'gv'))
    check('tài liệu bài tập: hình ở Bản GV, ruột Bản HS không còn ảnh lời giải', n_goc == n_v and n_goc - n_h == 2, (n_goc, n_h, n_v))
    check('bộ soát bộ ba sạch', soat_bo_ba(bc['goc'], bc['hs'], bc['gv'], bc.get('chi_tiet')) == [])
    from tai_lieu import tach
    from tai_lieu import kho_word
    giu = kho_word.don_quan_he
    kho_word.don_quan_he = lambda d: 0
    try:
        hs2 = os.path.join(TMP, 'ro.docx')
        tach.tach_mot(bc['goc'], hs2, 'hs')
    finally:
        kho_word.don_quan_he = giu
    ro = soat_bo_ba(bc['goc'], hs2, bc['gv'], bc.get('chi_tiet'))
    check('bộ soát bắt được ảnh lời giải nằm lại trong ruột Bản HS', any('ruột file Bản HS' in x for x in ro), ro)

    sys.path.insert(0, os.path.join(APP, 'skill', 'tai-lieu-bai-tap-cong-cu', 'scripts'))
    import tl_dung
    tm = os.path.join(TMP, 'hinh')
    cau = {'so': 1, 'de': VD['1']['de'], 'loi_giai': '$F = 4,5$ mN', 'hinh_giai': [VD['1']['mo_ta']]}
    j = {'tieu_de': 'T', 'khoi': 11, 'phan': [{'loai': 'bai_tap', 'nhan': 'I', 'cau': [cau]}]}
    dj, lj, _ = tl_dung.json_thanh_tai_lieu(j, tm)
    qj = dj.sections[0].questions[0]
    check('skill: khai mô tả trong JSON thì máy tự vẽ vào thư mục hình', not lj and os.path.isfile(os.path.join(tm, qj.solution_images[0].filename)), lj)
    cau['hinh_giai'] = [{**VD['1']['mo_ta'], 'q': {'A': 27e-8, 'B': 64e-8, 'C': 1e-7}}]
    check('skill: khai sai dấu điện tích → báo lỗi, không vẽ', any('hình lời giải' in x for x in tl_dung.json_thanh_tai_lieu(j, tm)[1]))

    print('F. Điểm cuối và giao diện')
    import app as W
    W.get_settings = lambda: {'gemini_api_key': 'AIzaX', 'model_exercise': 'gemini-x'}
    W.check_internet = lambda: True
    A._call_gemini = lambda chu, m, k, system=None, **kw: '[CÂU 1] [HÌNH] ' + js1
    try:
        web = W.app.test_client()
        r = web.post('/api/ai/figures', json={'document': doc.to_dict(), 'only_ids': [q1.id]}).get_json()
        check('vẽ hình cho lời giải đã có', r['figures'][q1.id][0]['filename'] == im.filename, r)
        tr = web.post('/api/ai/figures', json={'document': {'sections': [{'questions': [{'id': 'a', 'text': 'x'}]}]}, 'only_ids': ['a']})
        check('câu chưa có lời giải → báo rõ', tr.status_code == 400 and 'lời giải' in tr.get_json()['error'])
    finally:
        A._call_gemini = goc
    js = open('static/app.js', encoding='utf-8').read()
    check('giao diện: sửa tay lời giải trả lại LaTeX gốc, hình nằm ở trường riêng',
          "text.addEventListener('focus', () => { text.textContent = q.ai_solution || ''" in js and 'q.solution_images' in js)
    check('giao diện: câu AI không giải được không đè lên lời giải đang có', js.count('khong_giai') >= 3 and 'giaiTot(q)' in js)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print(f'{ok} PASS, {fail} FAIL')
sys.exit(1 if fail else 0)
