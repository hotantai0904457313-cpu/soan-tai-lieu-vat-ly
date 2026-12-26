# -*- coding: utf-8 -*-
"""Bộ kiểm giai đoạn 3 của "tạo câu tương tự, đổi số liệu": câu có đồ thị, hình bố trí, bảng số liệu
(core/ve_do_thi.py, core/ve_bo_tri.py, core/hinh_khuon.py, phần nối vào rut_khuon / nhom_tuong_tu / de_tuong_tu).
AI giả, không tốn lượt. Chạy: python test_hinh_tuong_tu.py"""
import copy
import json
import math
import os
import re
import sys
import tempfile

sys.stdout.reconfigure(encoding='utf-8')
TMP = tempfile.mkdtemp(prefix='test_hinh_tt_')
import config  # noqa: E402
config.UPLOAD_DIR, config.DB_PATH = TMP, os.path.join(TMP, 't.db')
os.makedirs(os.path.join(TMP, 'images'))
from core import db  # noqa: E402
db.DB_PATH = config.DB_PATH
db.init_db()
from core import de_tuong_tu as DT, exporter as EX, hinh_khuon as H, nhom_tuong_tu as N_, rut_khuon as R, tuong_tu as T, ve_bo_tri as VB, ve_do_thi as VD, ve_vecto as V  # noqa: E402
from core.document_model import Document, Image, Question, Section  # noqa: E402

DAT = HONG = 0


def check(ten, dk, them=''):
    global DAT, HONG
    DAT, HONG = DAT + bool(dk), HONG + (not dk)
    print(f'  {"đạt" if dk else "HỎNG"}  {ten}' + ('' if dk else f'  → {str(them)[:900]}'))


# ── A. Bộ vẽ ─────────────────────────────────────────────────────────────────
print('A. Vẽ đồ thị rồi đọc ngược ảnh')


def truc(ten, dv, moc=(), o=0):
    return {'ten': ten, 'dv': dv, 'o': o, 'moc': [{'gt': m[0], 'chu': m[1]} if isinstance(m, tuple) else {'gt': m, 'chu': ''} for m in moc]}


PI = math.pi
DO_THI = {
    'sin': ([truc('t', 's', [.2, .4]), truc('x', 'cm', [8, -8])], [{'kieu': 'sin', 'A': 8, 'T': .4, 'pha': -PI / 2, 'tu': 0, 'den': .9}], []),
    'sin nhãn π, phân số': ([truc('t', 's', [(1 / 3, r'\frac{1}{3}'), (5 / 6, '5/6')]), truc('v', 'cm/s', [(8 * PI, '8π'), (-8 * PI, '-8π')])], [{'kieu': 'sin', 'A': 8 * PI, 'T': 1, 'pha': -PI / 3, 'tu': 0, 'den': 1.5}], []),
    'sin có lưới': ([truc('t', '10^{-2} s', [1, 2, 3, 4], .5), truc('x', 'cm', [4, -4], 2)], [{'kieu': 'sin', 'A': 4, 'T': 4, 'pha': PI / 2, 'tu': 0, 'den': 5}], []),
    'hai đường': ([truc('t', 's', [1, 2]), truc('x', 'cm', [6, 3, -3, -6])], [{'kieu': 'sin', 'A': 6, 'T': 2, 'pha': -PI / 2, 'tu': 0, 'den': 3, 'nhan': '(1)'}, {'kieu': 'sin', 'A': 3, 'T': 2, 'pha': 0, 'tu': 0, 'den': 3, 'nhan': '(2)', 'net': 'dut'}], []),
    'năng lượng': ([truc('t', 's', [.25, .5]), truc('W_{đ}', 'mJ', [20])], [{'kieu': 'sin', 'A': 10, 'T': .5, 'pha': PI, 'y0': 10, 'tu': 0, 'den': 1.2}], []),
    'parabol': ([truc('x', 'cm', [-5, 5]), truc('W_t', 'J', [.5])], [{'kieu': 'parabol', 'a': .02, 'tu': -5, 'den': 5}], []),
    'gấp khúc': ([truc('t', 's', [2, 6, 8]), truc('v', 'm/s', [10])], [{'kieu': 'gay', 'diem': [[0, 0], [2, 10], [6, 10], [8, 0]]}], []),
    'chu trình p–V': ([truc('V', 'lít', [2, 6]), truc('p', '10^5 Pa', [1, 3])], [{'kieu': 'gay', 'diem': [[2, 1], [2, 3], [6, 1], [2, 1]], 'mui_ten': True}], [('(1)', 2, 1), ('(2)', 2, 3), ('(3)', 6, 1)]),
    'hypebol': ([truc('V', 'lít', [2, 8]), truc('p', 'atm', [4, 1])], [{'kieu': 'hypebol', 'k': 8, 'tu': 1.6, 'den': 9, 'mui_ten': True}], [('(1)', 2, 4), ('(2)', 8, 1)]),
    'V–T kéo dài về O': ([truc('T', 'K', [300, 450]), truc('V', 'lít', [2, 3])], [{'kieu': 'gay', 'diem': [[300, 2], [450, 3]], 'mui_ten': True}, {'kieu': 'gay', 'diem': [[0, 0], [300, 2]], 'net': 'dut'}], [('(1)', 300, 2), ('(2)', 450, 3)]),
    'phân rã': ([truc('t', 'ngày', [8, 16, 24]), truc('N', '', [(8, '8'), (4, '4')])], [{'kieu': 'mu', 'y0': 8, 'T': 8, 'tu': 0, 'den': 30}], []),
    'trục không bắt đầu từ 0': ([truc('τ', 'phút', [(0, '0'), 10, 20, 30], 10), {**truc('T', 'K', [240, 250, 260, 270], 10), 'tai_O': 240}], [{'kieu': 'gay', 'diem': [[0, 270], [10, 250], [20, 250], [30, 245]]}], []),
    'nối tiếp, chấm không tên': ([truc('t', '°C', [409.5]), truc('V', 'cm³', [60])], [{'kieu': 'gay', 'diem': [[-273, 0], [0, 60]], 'net': 'dut'}, {'kieu': 'gay', 'diem': [[0, 60], [450, 60 * 723 / 273]]}], [('A', -273, 0), ('', 409.5, 150), ('', 409.5, 0)]),
    'vạch bằng chữ': ([truc('t', '', [(.5, 'T/2'), (1, 'T')]), truc('x', '', [(1, 'A'), (-1, '-A')])], [{'kieu': 'sin', 'A': 1, 'T': 1, 'pha': 0, 'tu': 0, 'den': 1.3}], []),
}
DO_THI = {n: {'loai': 'do_thi', 'truc': a, 'duong': b, 'diem': [{'ten': t, 'x': x, 'y': y, 'giong': True} for t, x, y in c]} for n, (a, b, c) in DO_THI.items()}
loi = {}
for n, m in DO_THI.items():
    try:
        ds = V.kiem(m) + ([V.xau(m)] if V.xau(m) else [])
        V.ve(m, os.path.join(TMP, 'a.png'))
        if ds:
            loi[n] = ds
    except V.MoTaSai as e:
        loi[n] = str(e)
check(f'{len(DO_THI)} loại đồ thị: vẽ được, đọc ngược khớp phương trình, vạch và nhãn', not loi, loi)


def doc_nguoc(m, pha):
    """Vẽ m, rồi so ảnh ấy với mô tả ĐÃ BỊ SỬA: bộ đọc ngược phải thấy."""
    p = os.path.join(TMP, 'b.png')
    k = VD._Khung(m)
    g = VD._dung(m, k)
    g.xuat(p, 300, VD.LE)
    x = copy.deepcopy(m)
    pha(x)
    return VD.doc_nguoc(p, x, g, k, 300)


SAI = [('sin', 'biên độ', lambda x: x['duong'][0].update(A=7.6)), ('sin', 'chu kì', lambda x: x['duong'][0].update(T=.41)), ('sin', 'pha ngược chiều', lambda x: x['duong'][0].update(pha=PI / 2)),
       ('hypebol', 'hằng số pV', lambda x: x['duong'][0].update(k=8.6)), ('gấp khúc', 'một đỉnh', lambda x: x['duong'][0].update(diem=[[0, 0], [2.2, 10], [6, 10], [8, 0]])),
       ('parabol', 'hệ số', lambda x: x['duong'][0].update(a=.021)), ('sin', 'miền vẽ', lambda x: x['duong'][0].update(den=1.05)), ('phân rã', 'chu kì bán rã', lambda x: x['duong'][0].update(T=9)),
       ('trục không bắt đầu từ 0', 'giá trị ở gốc trục', lambda x: x['truc'][1].update(tai_O=239)), ('sin', 'tên trục', lambda x: x['truc'][1].update(ten='v')), ('sin', 'đơn vị trục', lambda x: x['truc'][0].update(dv='ms')), ('hypebol', 'tên điểm', lambda x: x['diem'][1].update(ten='(3)'))]
lot = [f'{n}: {ten}' for n, ten, pha in SAI if not doc_nguoc(DO_THI[n], pha)]
check(f'đọc ngược bắt được {len(SAI)}/{len(SAI)} kiểu lệch giữa ảnh và số liệu', not lot and not doc_nguoc(DO_THI['sin'], lambda x: None), lot)


def loi_kiem(m, pha):
    x = copy.deepcopy(m)
    pha(x)
    return V.kiem(x)


check('nhãn vạch ghi khác chỗ đặt: không vẽ', 'đặt ở' in ' '.join(loi_kiem(DO_THI['sin'], lambda x: x['truc'][1]['moc'][0].update(chu='6'))))
check('trục có số mà quên đơn vị, quên tên: không vẽ', loi_kiem(DO_THI['sin'], lambda x: x['truc'][1].update(dv='')) and loi_kiem(DO_THI['sin'], lambda x: x['truc'][0].update(ten='')))
check('trục không bắt đầu từ 0 thì ở gốc phải ghi số', 'không bắt đầu từ 0' in ' '.join(loi_kiem(DO_THI['trục không bắt đầu từ 0'], lambda x: x['truc'][1]['moc'].pop(0))))
check('điểm có tên phải nằm trên đường', 'không nằm trên' in ' '.join(loi_kiem(DO_THI['hypebol'], lambda x: x['diem'][0].update(y=3))))
check('đề nhắc điểm (3) mà hình chỉ có (1), (2): không vẽ', V.kiem(DO_THI['hypebol'], 'Khí biến đổi từ trạng thái (1) sang trạng thái (3).') and not V.kiem(DO_THI['hypebol'], 'từ trạng thái (1) sang trạng thái (2)'))
x = copy.deepcopy(DO_THI['sin'])
x['truc'][0]['moc'] = [{'gt': .2, 'chu': ''}, {'gt': .21, 'chu': ''}]
check('hai vạch chia sát nhau, số quá lẻ: báo hình xấu để lấy bộ số khác', 'sát' in V.xau(x) and 'lẻ' in V.xau({**DO_THI['sin'], 'truc': [truc('t', 's', [.2]), truc('x', 'cm', [7.123456])]}))
check('mô tả rác không làm app dừng', all(V.kiem(m) for m in ({'loai': 'do_thi'}, {'loai': 'do_thi', 'truc': 5, 'duong': [1]}, {'loai': 'bo_tri', 'diem': None}, {'loai': 'mach'}, {'loai': 'bang', 'hang': [['a']]})))
for s, v in (('0,2', .2), ('-8π', -8 * PI), (r'\frac{1}{6}', 1 / 6), ('3π/4', 3 * PI / 4), (r'4\sqrt{2}', 4 * 2 ** .5), ('2.10^{-3}', .002), ('T/4', None), ('-A', None), ('x_1', None)):
    y = VD.gia_tri_nhan(s)
    if (y is None) != (v is None) or v is not None and abs(y - v) > 1e-9:
        check(f'đọc nhãn "{s}"', False, y)


# ── B. Hình bố trí ───────────────────────────────────────────────────────────
print('B. Hình bố trí, mạch điện, bảng')


def P(t, x, y, kieu='rong', nhan='', **kw):
    return {'ten': t, 'x': x, 'y': y, 'kieu': kieu, 'nhan': nhan, **kw}


def N(a, b, kieu='doan', nhan=''):
    return {'tu': a, 'den': b, 'kieu': kieu, 'nhan': nhan}


s30, c30 = .5, math.cos(math.radians(30))
BO_TRI = {
    'con lắc': {'diem': [P('O', 0, 0, 'rong', 'O'), P('H', 0, -.5), P('B', .5 * s30, -.5 * c30, 'vat', 'm'), P('a', -.12, 0), P('b', .12, 0)], 'net': [N('a', 'b', 'gia'), N('O', 'H', 'dut'), N('O', 'B', 'day', '50 cm')], 'goc': [{'dinh': 'O', 'tu': 'H', 'den': 'B', 'nhan': '30°'}]},
    'điện tích': {'diem': [P('A', 0, 0, 'q+', 'A (q_1)'), P('B', .12, 0, 'q-', 'B (q_2)'), P('M', .04, 0, 'cham', 'M')], 'net': [N('A', 'B'), N('A', 'B', 'kich_thuoc', '12 cm')]},
    'mặt nghiêng': {'diem': [P('A', 0, 0, 'rong', 'A'), P('C', 2 * c30, 0), P('D', 2 * c30, 1, 'rong', 'B'), P('M', 1.1 * c30, .55, 'hop', 'm', goc=30)], 'khoi': [['A', 'C', 'D']], 'net': [N('A', 'C', 'gia')], 'goc': [{'dinh': 'A', 'tu': 'C', 'den': 'D', 'nhan': '30°'}],
                    'luc': [{'tai': 'M', 'ten': 'F', 'do_lon': 10, 'huong': 30, 'nhan': '10 N'}]},
    'trục toạ độ': {'diem': [P('O', 0, 0, 'moc', '0'), P('A', 20, 0, 'moc', '20'), P('C', -10, 0, 'moc', '-10'), P('d', -15, 0), P('e', 60, 0)], 'net': [N('d', 'e', 'truc', 'x (m)')]},
    'lò xo treo': {'diem': [P('T', 0, 0), P('a', -.08, 0), P('b', .08, 0), P('V', 0, -.3, 'hop_treo', 'm')], 'net': [N('a', 'b', 'gia'), N('T', 'V', 'lo_xo', '30 cm')]},
}
BO_TRI['vectơ vuông góc mặt giấy'] = {'diem': [P('a', 0, 0), P('b', 2, 0), P('B', .5, .7, 'ra', 'B'), P('C', 1.5, .7, 'vao', '')], 'net': [N('a', 'b', 'thanh')]}
BO_TRI['lực đồng quy'] = {'diem': [P('O', 0, 0, 'rong', 'O')], 'luc': [{'tai': 'O', 'ten': 'F1', 'do_lon': 4, 'huong': 180, 'nhan': 'F_1'}, {'tai': 'O', 'ten': 'F2', 'do_lon': 7, 'huong': 0, 'nhan': ''}]}
BO_TRI = {n: {'loai': 'bo_tri', **m} for n, m in BO_TRI.items()}
LK = lambda t, n, k='tro': {'ten': t, 'kieu': k, 'nhan': n}  # noqa: E731
BO_TRI['mạch'] = {'loai': 'mach', 'mach': 'K nt R1 nt (R2 // R3) nt A', 'nguon': 'E = 12 V, r = 1 Ω', 'linh_kien': [LK('K', '', 'khoa'), LK('R1', 'R_1 = 3 Ω'), LK('R2', 'R_2 = 6 Ω'), LK('R3', 'Đ', 'den'), LK('A', '', 'A')]}
BO_TRI['bảng'] = {'loai': 'bang', 'hang': [['Lần đo', '1', '2'], ['T (s)', '2,01', '2,10']]}
loi = {}
for n, m in BO_TRI.items():
    try:
        V.ve(m, os.path.join(TMP, 'c.png'))
        if V.kiem(m) or V.xau(m):
            loi[n] = V.kiem(m), V.xau(m)
    except V.MoTaSai as e:
        loi[n] = str(e)
check(f'{len(BO_TRI)} loại hình bố trí: vẽ được, không nhãn nào đè nét', not loi, loi)
for ten, n, pha, chu in (('đoạn ghi 40 cm mà toạ độ 50 cm', 'con lắc', lambda x: x['net'][2].update(nhan='40 cm'), 'đoạn OB'), ('góc ghi 45° mà hình 30°', 'con lắc', lambda x: x['goc'][0].update(nhan='45°'), 'góc tại O'),
                         ('khoảng cách hai điện tích', 'điện tích', lambda x: x['net'][1].update(nhan='1,2 cm'), 'đoạn AB'), ('độ lớn lực', 'mặt nghiêng', lambda x: x['luc'][0].update(nhan='20 N'), 'lực F'),
                         ('mốc trên trục', 'trục toạ độ', lambda x: x['diem'][1].update(nhan='30'), 'mốc'), ('linh kiện chưa khai', 'mạch', lambda x: x.update(mach='R1 nt R4'), 'R4'),
                         ('nét tới điểm chưa khai', 'con lắc', lambda x: x['net'][0].update(tu='Z'), 'chưa khai')):
    ds = loi_kiem(BO_TRI[n], pha)
    check(f'{ten}: không vẽ', chu in ' '.join(ds), ds)
x = copy.deepcopy(BO_TRI['con lắc'])
x['diem'][2].update(x=.5 * math.sin(math.radians(4)), y=-.5 * math.cos(math.radians(4)))
x['goc'][0]['nhan'] = '4°'
check('góc 4° khó nhìn: báo để lấy bộ số khác', 'góc' in V.xau(x), V.xau(x))
check('sơ đồ mạch: nối tiếp, song song lồng nhau; viết sai thì báo', VB._phan_tich('R1 nt (R2 // (R3 nt R4))') == ('nt', ['R1', ('//', ['R2', ('nt', ['R3', 'R4'])])]) and
      all(VB.kiem({'loai': 'mach', 'mach': s, 'linh_kien': [], 'hai_dau': ['A', 'B']})[0].startswith('mô tả') for s in ('R1 nt', '(R1 // R2', 'R1 R2', 'nt R1')))


# Hình hay gặp mà bản trước vẽ sai hoặc từ chối oan
def dt_(tx, ty, *d):
    return {'loai': 'do_thi', 'truc': [tx, ty], 'duong': list(d), 'diem': []}


def gay(*p, **kw):
    return {'kieu': 'gay', 'diem': [list(x) for x in p], **kw}


def sin_(A, p, **kw):
    return {'kieu': 'sin', 'A': A, 'T': 1, 'pha': p, 'tu': 0, 'den': 1.6, **kw}


def f_(tai, ten, huong, nhan='', d=10):
    return {'tai': tai, 'ten': ten, 'do_lon': d, 'huong': huong, 'nhan': nhan}


HAY_GAP = {
    'chu trình ba đoạn có mũi tên': dt_(truc('V', 'lít', [2, 6]), truc('p', 'atm', [1, 3]), gay((2, 1), (2, 3), mui_ten=True), {'kieu': 'hypebol', 'k': 6, 'tu': 2, 'den': 6, 'mui_ten': True}, gay((6, 1), (2, 1), mui_ten=True)),
    'hai quá trình kèm đẳng nhiệt nét đứt': dt_(truc('V', 'lít', [2, 4]), truc('p', 'atm', [1.5, 3]), gay((2, 3), (4, 3), mui_ten=True), gay((4, 3), (4, 1.5), mui_ten=True), {'kieu': 'hypebol', 'k': 6, 'tu': 1.5, 'den': 4.8, 'net': 'dut'}),
    **{f'hai dao động lệch pha {a}, {b}': dt_(truc('t', 's', [.25, .5, 1]), truc('x', 'cm', [6, 4]), sin_(6, math.radians(a), nhan='(1)'), sin_(4, math.radians(b), nhan='(2)')) for a, b in ((-60, 60), (-90, -60), (90, 120))},
    'độ dãn viết \\Delta \\ell': dt_(truc('\\Delta \\ell', 'cm', [2, 4]), truc('F_{đh}', 'N', [1, 2]), gay((0, 0), (4, 2))),
    'máy Atwood hai vật ngang nhau': {'loai': 'bo_tri', 'diem': [P('R', 0, 1, 'rong_roc'), P('a', 0, .2, 'hop_treo', 'm_1'), P('b', 0, .2, 'hop_treo', 'm_2')], 'net': [N('R', 'a', 'day'), N('R', 'b', 'day')]},
    'hệ trục Oxy mỗi trục một mốc': {'loai': 'bo_tri', 'diem': [P('O', 0, 0, 'rong', 'O'), P('x', 30, 0), P('y', 0, 60), P('a', 20, 0, 'moc', '20'), P('b', 0, 45, 'moc', '45')], 'net': [N('O', 'x', 'truc', 'x (m)'), N('O', 'y', 'truc', 'y (m)')]},
    'mạch viết \\Omega, \\mathcal{E}': {'loai': 'mach', 'mach': 'R1 nt R2', 'nguon': '\\mathcal{E} = 12 V, r = 1\\,\\Omega', 'linh_kien': [LK('R1', 'R_1 = 3 \\Omega'), LK('R2', 'R_2 = 6\\,\\Omega')]},
}
loi = {}
for n, m in HAY_GAP.items():
    try:
        V.ve(m, os.path.join(TMP, 'c.png'), dpi=200)
        if V.kiem(m) or V.xau(m):
            loi[n] = V.kiem(m), V.xau(m)
    except V.MoTaSai as e:
        loi[n] = str(e)
check(f'{len(HAY_GAP)} hình hay gặp (chu trình có mũi tên, hai dao động lệch pha, Atwood, Oxy, \\Omega) vẽ được', not loi, loi)
m = dt_(truc('t', 's', [2, 4]), truc('v', 'm/s', [2, 4, 6, 8, 10]), gay((0, 0), (4, 6)))
dai_hon = copy.deepcopy(m)
[z.update(ngoai=True) for z in dai_hon['truc'][1]['moc'][3:]]
check('thang chia dài hơn đường: hình gốc vốn vậy thì được, không thì báo', 'ngoài đường' in V.xau(m) and not V.xau(dai_hon), (V.xau(m), V.xau(dai_hon)))
nhan = {(a, b): VB._nhan_luc(a, b) for a, b in (('F_{ms}', '6 N'), ('F12', ''), ('F_1', 'F_1 = 3 N'), ('F', '3,6.10^{-5} N'), ('F', '5\\sqrt{2} N'), ('F1', '\\vec{F}_1'))}
check('tên lực giữ đủ chỉ số, số trong ngoặc không lộ mã LaTeX', list(nhan.values()) == ['\\vec{F_{ms}} (6 \\text{N})', '\\vec{F_{12}}', '\\vec{F_1} (3 \\text{N})', '\\vec{F} (3,6.10^{−5} \\text{N})', '\\vec{F} (5√2 \\text{N})', '\\vec{F_1}'], nhan)
m = {'loai': 'bo_tri', 'diem': [P('O', 0, 0), P('A', .2, 0)], 'net': [N('O', 'A', 'kich_thuoc', '5\\sqrt{2} cm')]}
check('đoạn 20 cm ghi 5√2 cm: vẫn bắt được', 'cm' in ' '.join(V.kiem(m)), V.kiem(m))
check('nhãn còn lệnh LaTeX lạ: không vẽ, nói rõ nhãn nào', 'không in được' in ' '.join(V.kiem({'loai': 'mach', 'mach': 'R1', 'nguon': 'E = 6 V', 'linh_kien': [LK('R1', '\\foo{R}')]})) and not VB.lenh_la(VB._c('\\overrightarrow{B}')))


def phia(kieu, x1, y1, x2, y2, goc=None, huong=0):
    d = [P('A', x1, y1), P('C', x2, y2), P('M', (x1 + x2) / 2, (y1 + y2) / 2, 'hop', 'm', **({} if goc is None else {'goc': goc}))]
    b = VB._BoTri({'loai': 'bo_tri', 'diem': d, 'net': [N('A', 'C', kieu)], 'luc': [f_('M', 'F', huong)]})
    return round(b.mat['M']) % 360


check('khối ép vào tường bên phải, ép lên trần, nằm trên sàn: đứng đúng phía, kể cả khi không khai góc', [phia('gia', 2, 0, 2, 2, 90), phia('gia', 2, 0, 2, 2), phia('gia', 0, 0, 0, 2, -90, 180), phia('gia', 0, 2, 2, 2, 180, 90), phia('gia', 0, 0, 2, 0)] == [90, 90, 270, 180, 0],
      [phia('gia', 2, 0, 2, 2, 90), phia('gia', 2, 0, 2, 2), phia('gia', 0, 0, 0, 2, -90, 180), phia('gia', 0, 2, 2, 2, 180, 90), phia('gia', 0, 0, 2, 0)])
b = VB._BoTri({'loai': 'bo_tri', 'diem': [P('R', 0, 1, 'rong_roc'), P('a', 0, .5, 'vat', 'm_1'), P('b', 0, .6, 'vat', 'm_2'), P('c', 0, .2, 'vat', 'm_3')], 'net': [N('R', 'a', 'day'), N('R', 'b', 'day'), N('b', 'c', 'day')]})
check('vật treo bên dưới vật thứ hai đi theo nó, dây vẫn thẳng đứng', abs(b.Q['b'][0] - b.Q['c'][0]) < 1e-9 and b.Q['a'][0] != b.Q['b'][0], b.Q)


# Đợt soi thứ ba: lò xo ngang, dây buộc trần, giá treo ròng rọc, nhãn W_đ, số mũ không ngoặc…
def net_ve(diem, net, goc=(), luc=(), khoi=()):
    """Các đoạn thẳng, lò xo, mũi tên lực thật sự được vẽ: [(loại, điểm đầu, điểm cuối)]."""
    ra, G, lx, du, vt = [], V.Giay, VB._lo_xo, V.Giay.duong, V.Giay.vecto
    G.vecto = lambda s, p, *a, **kw: (ra.append(('luc', p, None)), vt(s, p, *a, **kw))[1]
    VB._lo_xo = lambda g, a, b: (ra.append(('lo_xo', a, b)), lx(g, a, b))
    G.duong = lambda s, p, q, mau=None, day=1.0, net=None, **kw: (ra.append(('dut' if net else day, p, q)), du(s, p, q, mau, day, net, **kw))[1]
    try:
        VB._ve_bo_tri({'loai': 'bo_tri', 'diem': diem, 'net': net, 'goc': list(goc), 'luc': list(luc), 'khoi': list(khoi)})
    finally:
        VB._lo_xo, G.duong, G.vecto = lx, du, vt
    return ra


xs = [z for z in net_ve([P('A', 0, 0), P('W', 0, .2), P('B', .64, 0), P('S', 0, .05), P('M', .4, 0, 'hop', 'm')], [N('A', 'W', 'gia'), N('A', 'B', 'gia'), N('S', 'M', 'lo_xo', 'k')]) if z[0] == 'lo_xo']
check('lò xo ngang gắn tường, AI khai đầu lò xo cao hơn sàn: vẫn vẽ nằm ngang', len(xs) == 1 and abs(xs[0][1][1] - xs[0][2][1]) < .01, xs)
dg_ = [P('A', 0, 0), P('B', 2, 0), P('C', .8, 1.2), P('D', 2, 1.2), P('K', 1.5, 1.2, 'cham', 'K'), P('M', .6, 0, 'hop', 'm')]
b = VB._BoTri({'loai': 'bo_tri', 'diem': dg_, 'net': []})
xs = [z for z in net_ve(dg_, [N('A', 'B', 'gia'), N('C', 'D', 'gia'), N('M', 'K', 'day')]) if z[0] == 1.2]
check('dây buộc lên trần ở K: đầu dây đúng chấm K, không đâm qua trần', any(math.dist(z[2], b.Q['K']) < .01 for z in xs), xs)
gv = [P('u', .3, 1.3), P('w', .7, 1.3), P('R', .5, .9, 'rong_roc'), P('m', .5, .1, 'hop_treo', 'm'), P('k', 1.2, .2)]
b = VB._BoTri({'loai': 'bo_tri', 'diem': gv, 'net': [N('u', 'R'), N('w', 'R'), N('R', 'm', 'day'), N('R', 'k', 'day')]})
b2 = VB._BoTri({'loai': 'bo_tri', 'diem': gv[:4], 'net': [N('u', 'R', 'day'), N('w', 'R', 'day'), N('R', 'm', 'day')]})
check('ròng rọc cố định treo bằng giá chữ V: vật treo ở mép; ròng rọc động: vật treo ở trục', abs(b.Q['m'][0] - b.Q['R'][0]) > .2 and abs(b2.Q['m'][0] - b2.Q['R'][0]) < .01, (b.Q, b2.Q))
xs = [''.join(c for c, *_ in V._tach(VD._chu(s))) + '|' + ','.join(str(m) for _, _, m, _ in V._tach(VD._chu(s))) for s in ('W_{\\text{đ}}', '2.10^-3', '10^12', '\\overrightarrow{F_{ms}}')]
check('nhãn W_{\\text{đ}}, 2.10^-3, 10^12: chỉ số và số mũ nguyên vẹn', xs[0].startswith('Wđ|0,-1') and xs[1].startswith(('2.10-3|', '2.10−3|')) and xs[1].count('1') == 2 and xs[2] == '1012|0,1' and 'ms' in xs[3] and '\\' not in xs[3], xs)
o = {s: V.kiem({'loai': 'bang', 'hang': [['x', '1'], [s, '2']]}) for s in ('$\\frac{1}{d}$ (m^{-1})', '$\\frac{T^2}{l}$', '$\\sin\\alpha$', '10^-3', '5\\%', '$\\nu$ (Hz)', '\\foo{t}')}
check('ô bảng có phân số, sin, số mũ: in được; lệnh lạ thì báo đúng ô ấy', [bool(x) for x in o.values()] == [False] * 6 + [True] and 'foo' in ' '.join(o['\\foo{t}']), o)
check('"vị trí 4 cm", "6√2 cm", "điểm 5 dB" là số đo, không phải tên điểm', not any(VD.thieu_ten(s, {'(1)', '(2)'}) for s in ('ở vị trí 4 cm', 'vị trí 6√2 cm', 'điểm 5 dB', 'vị trí 4 $\\mathrm{cm}$', 'các điểm 3 xe')) and VD.thieu_ten('từ trạng thái 3 đến trạng thái 1', {'1', '2'}) == ['3'])
rr = [P('A', 0, 0), P('C', 2.05, 0), P('M', .8, 0, 'hop', 'm'), P('R', 2.2, .3, 'rong_roc')]
b = VB._BoTri({'loai': 'bo_tri', 'diem': rr, 'net': []})
xs = [z for z in net_ve(rr, [N('A', 'C', 'gia'), N('M', 'R', 'day')]) if z[0] == 1.2]
check('dây qua ròng rọc đặt cao hơn mặt bàn: dây vẫn chạm ròng rọc', any(math.dist(z[2], b.Q['R']) < .32 for z in xs), xs)
tg = [P('A', 2, 0), P('B', 2, 2), P('M', 2, 1, 'hop', 'm'), P('N', 3, 1), P('K', 2 + c30, 1.5)]
b = VB._BoTri({'loai': 'bo_tri', 'diem': tg, 'net': [N('A', 'B', 'gia'), N('M', 'N', 'dut')], 'goc': [{'dinh': 'M', 'tu': 'N', 'den': 'K', 'nhan': '30°'}], 'luc': [f_('M', 'F', 30)]})
check('lực F xiên ép vật vào tường, góc ghi phía trước mũi tên: khối vẫn ở phía bị ép', round(b.mat['M']) % 360 == 90, b.mat)
ke = [P('A', 0, 0), P('C', 2.4, 0), P('M', .4, 0, 'hop', 'm'), P('K', .4 + 1.7 * math.cos(math.radians(20)), 1.7 * math.sin(math.radians(20)), 'rong', '\\vec{F}'), P('N', 2.1, 0)]
xs = net_ve(ke, [N('A', 'C', 'gia'), N('M', 'N', 'dut'), N('M', 'K', 'day')], [{'dinh': 'M', 'tu': 'N', 'den': 'K', 'nhan': '20°'}])
dau = [z[1] for z in xs if z[0] == 'dut'][:1] + [z[1] for z in xs if z[0] == 1.2][:1]
check('dây kéo có tên hợp góc với nét đứt: nét đứt và dây chung một đỉnh', len(dau) == 2 and math.dist(*dau) < .01, xs)
ng = [P('A', 0, 0), P('C', 2 * c30, 0), P('D', 2 * c30, 1), P('M', .8 * c30, .4, 'hop', 'm'), P('H', .8 * c30, 0)]
xs = [z for z in net_ve(ng, [N('A', 'C', 'gia'), N('M', 'H', 'dut', 'h')], khoi=[['A', 'C', 'D']]) if z[0] == 'dut']
check('đường cao từ vật xuống chân mặt nghiêng: nét đứt thẳng đứng', len(xs) == 1 and abs(xs[0][1][0] - xs[0][2][0]) < .01, xs)
xs = net_ve([P('A', 0, 0), P('C', 2, 0), P('M', .6, 0, 'hop', 'm'), P('K', 1.5, .05)], [N('A', 'C', 'gia'), N('M', 'K', 'day')], luc=[f_('K', 'F', 0, d=5)])
check('lực kéo đặt ở đầu dây: gốc mũi tên liền đầu dây', any(z[0] == 1.2 and math.dist(z[2], f[1]) < .01 for z in xs for f in xs if f[0] == 'luc'), xs)
lt = [P('A', 0, 0), P('C', 0, 2), P('Z', 1, 1), P('M', 0, 1, 'hop', 'm')]
b = VB._BoTri({'loai': 'bo_tri', 'diem': lt, 'net': [N('A', 'C', 'gia')], 'luc': [f_('M', 'F', 0)]})
check('khối tựa tường trái, lực kéo ra: khối vẫn ở phía có các điểm khác', round(b.mat['M']) % 360 == 270, b.mat)


# ── C. Khuôn có hình, có bảng: AI giả ────────────────────────────────────────
print('C. Khuôn có hình và bảng')


def day_du(x, mau):
    """Điền các mục để trống theo khuôn JSON, như AI thật bị buộc trả đủ."""
    if mau['type'] == 'object':
        return {k: day_du((x or {}).get(k), v) for k, v in mau['properties'].items()}
    if mau['type'] == 'array':
        return [day_du(y, mau['items']) for y in x or []]
    return x if x is not None else {'string': '', 'number': 0, 'boolean': False}[mau['type']]


def bien(ten, goc, dv, gt=(), **kw):
    return {'ten': ten, 'goc': goc, 'don_vi': dv, 'gia_tri': list(gt), **kw}


def suy(ten, bt, dv='', chu=()):
    return {'ten': ten, 'bt': bt, 'don_vi': dv, 'chu': list(chu)}


def thay(*cap):
    return [{'tim': a, 'bang': b} for a, b in cap]


def nhieu(ten, *cap):
    return [{'doi': [{'ten': ten, 'bt': bt}], 'khi': '', 'loi': loi} for bt, loi in cap]


def dt(tx, ty, *duong, diem=()):
    """Đồ thị kiểu AI khai: tx = ('t', 's', ['T/2', …]), mỗi đường (kiểu, tham số hoặc các điểm, thêm)."""
    ra = {'loai': 'do_thi', 'truc': [{'ten': a, 'dv': b, 'o': '', 'moc': [dict(gt=m[0], chu=m[1]) if isinstance(m, tuple) else dict(gt=m, chu='') for m in c]} for a, b, c in (tx, ty)], 'duong': [], 'diem': []}
    for kieu, ts, *them in duong:
        x = {'kieu': kieu, **(them[0] if them else {})}
        x.update({'qua': [{'x': a, 'y': b} for a, b in ts]} if kieu == 'gay' else {'ts': [{'ten': a, 'bt': b} for a, b in ts.items()]})
        ra['duong'].append(x)
    ra['diem'] = [{'ten': t, 'nhan': t, 'x': a, 'y': b, 'kieu': 'giong'} for t, a, b in diem]
    return ra


def pt(t, x, y, kieu='rong', nhan=''):
    return {'ten': t, 'x': x, 'y': y, 'kieu': kieu, 'nhan': nhan}


CA = {}
CA['sin'] = dict(
    loai='trac_nghiem_lua_chon', da='B', hinh=DO_THI['sin'],
    de='Đồ thị li độ theo thời gian của một vật dao động điều hoà như hình vẽ. Tốc độ cực đại của vật là\nA. 20π cm/s.\nB. 40π cm/s.\nC. 80π cm/s.\nD. 3,2π cm/s.',
    ai=dict(ten='Đọc đồ thị li độ', bien=[bien('A', 8, 'cm', [2, 3, 4, 5, 6, 8, 10]), bien('T', .4, 's', [.2, .4, .5, .8, 1, 2])], suy_ra=[suy('n', '2*A/T', 'cm/s')], mau='{{n}}π cm/s.',
            nhieu=nhieu('n', ('A/T', 'quên nhân 2'), ('4*A/T', 'nhầm biên độ là hai lần'), ('A*T', 'nhân với chu kì'), ('2*A', 'quên chia cho chu kì'), ('8*A/T', 'lấy nửa chu kì hai lần')),
            loi_giai='Từ đồ thị: $A = {{A}}\\mathrm{cm}$, $T = {{T}}\\mathrm{s}$.\n$v_{max} = \\omega A = \\frac{2\\pi}{{{T}}}.{{A}} = {{n}}\\pi\\mathrm{cm/s}$.',
            hinh=[dt(('t', 's', ['T/2', 'T']), ('x', 'cm', ['A', '-A']), ('sin', {'A': 'A', 'T': 'T', 'pha': '-pi/2', 'tu': '0', 'den': '2.25*T'}))]))
CA['vt'] = dict(
    loai='tra_loi_ngan', da='60', hinh=DO_THI['gấp khúc'],
    de='Một xe máy chuyển động thẳng có đồ thị vận tốc theo thời gian như hình bên. Quãng đường xe đi được trong 8 s là bao nhiêu mét?',
    ai=dict(ten='Quãng đường từ đồ thị v–t', bien=[bien('v', 10, 'm/s', [4, 5, 6, 8, 10, 12]), bien('t1', 2, 's', [1, 2, 3, 4]), bien('t2', 6, 's', [5, 6, 7, 8]), bien('t3', 8, 's', [8, 9, 10, 11, 12])],
            suy_ra=[suy('s', 'v*(t3+t2-t1)/2', 'm'), suy('d', 't2-t1', 's')], rang_buoc=['t2-t1>=2', 't3-t2>=1.5', 's>=10'],
            thay=thay(('trong 8 s', 'trong {{t3}} s')), mau='{{s}}', loi_giai='Quãng đường bằng diện tích hình thang: $s = \\frac{({{t3}} + {{d}}).{{v}}}{2} = {{s}}\\mathrm{m}$.',
            hinh=[dt(('t', 's', ['t1', 't2', 't3']), ('v', 'm/s', ['v']), ('gay', [('0', '0'), ('t1', 'v'), ('t2', 'v'), ('t3', '0')]))]))
CA['pv'] = dict(
    loai='tra_loi_ngan', da='1', hinh=DO_THI['hypebol'],
    de='Một lượng khí lí tưởng biến đổi đẳng nhiệt từ trạng thái (1) sang trạng thái (2) như hình vẽ, biết thể tích ở trạng thái (2) là 8 lít. Áp suất khí ở trạng thái (2) là bao nhiêu atm?',
    hinh_goc_khac=lambda m: m['truc'][1]['moc'].pop(),
    ai=dict(ten='Đẳng nhiệt', bien=[bien('V1', 2, 'lít', [1, 1.5, 2, 2.5, 3, 4]), bien('p1', 4, 'atm', [2, 3, 4, 5, 6]), bien('V2', 8, 'lít', [4, 5, 6, 8, 10, 12])], suy_ra=[suy('p2', 'p1*V1/V2', 'atm')], rang_buoc=['V2>=2*V1'],
            thay=thay(('(2) là 8 lít', '(2) là {{V2}} lít')), mau='{{p2}}', loi_giai='$p_2 = \\frac{p_1V_1}{V_2} = \\frac{{{p1}}.{{V1}}}{{{V2}}} = {{p2}}\\mathrm{atm}$.',
            hinh=[dt(('V', 'lít', ['V1', 'V2']), ('p', 'atm', ['p1']), ('hypebol', {'k': 'p1*V1', 'tu': '0.8*V1', 'den': '1.12*V2'}, {'mui_ten': True}), diem=[('(1)', 'V1', 'p1'), ('(2)', 'V2', 'p2')])]))
CA['ds'] = dict(
    loai='dung_sai', da='ĐSĐĐ', hinh=DO_THI['gấp khúc'],
    de='Một vật chuyển động thẳng có đồ thị vận tốc theo thời gian như hình vẽ.\na) Trong 2 s đầu, gia tốc của vật là 5 m/s².\nb) Từ 2 s đến 6 s vật đi được 20 m.\nc) Trong giai đoạn cuối vật chuyển động chậm dần đều.\nd) Tốc độ lớn nhất của vật là 10 m/s.',
    ai=dict(ten='Đọc đồ thị v–t, bốn ý', bien=[bien('v', 10, 'm/s', [4, 6, 8, 10, 12, 20]), bien('t1', 2, 's', [1, 2, 4]), bien('t2', 6, 's', [5, 6, 7, 8]), bien('t3', 8, 's', [8, 9, 10, 11, 12])], rang_buoc=['t2-t1>=2', 't3-t2>=1.5'],
            y=[dict(thay=thay(('Trong 2 s đầu', 'Trong {{t1}} s đầu'), ('là 5 m/s²', 'là {{KD}} m/s²')), dung='v/t1', don_vi='m/s²', sai=[dict(bt='v/t2', loi='lấy nhầm mốc thời gian'), dict(bt='v*t1', loi='nhân thay vì chia'), dict(bt='v/(2*t1)', loi='chia thừa 2')], giai='$a = \\frac{{{v}}}{{{t1}}} = {{KD}}\\mathrm{m/s}^2$.'),
               dict(thay=thay(('Từ 2 s đến 6 s vật đi được 20 m', 'Từ {{t1}} s đến {{t2}} s vật đi được {{KD}} m')), dung='v*(t2-t1)', don_vi='m', sai=[dict(bt='v*(t2-t1)/2', loi='tính như diện tích tam giác'), dict(bt='v*t2', loi='lấy cả thời gian từ đầu'), dict(bt='v*t1', loi='nhầm khoảng thời gian')], giai='Vật chuyển động đều: $s = {{v}}.({{t2}} - {{t1}}) = {{KD}}\\mathrm{m}$.'),
               dict(dung='1', giai='Vận tốc giảm đều về 0 nên vật chậm dần đều.'),
               dict(thay=thay(('là 10 m/s', 'là {{KD}} m/s')), dung='v', don_vi='m/s', sai=[dict(bt='v/2', loi='lấy tốc độ trung bình của giai đoạn đầu'), dict(bt='2*v', loi='đọc nhầm vạch chia')], giai='Đọc trên đồ thị: ${{KD}}\\mathrm{m/s}$.')],
            hinh=[dt(('t', 's', ['t1', 't2', 't3']), ('v', 'm/s', ['v']), ('gay', [('0', '0'), ('t1', 'v'), ('t2', 'v'), ('t3', '0')]))]))
CA['nghieng'] = dict(
    loai='tra_loi_ngan', da='10', hinh={**BO_TRI['mặt nghiêng'], 'luc': []},
    de='Một vật có trọng lượng 20 N nằm yên trên mặt phẳng nghiêng như hình vẽ. Lực ma sát nghỉ tác dụng lên vật có độ lớn bao nhiêu niutơn?',
    ai=dict(ten='Ma sát nghỉ trên mặt nghiêng', bien=[bien('P', 20, 'N', [10, 12, 16, 20, 24, 30, 40])], bo=[dict(cot=[dict(ten='a', don_vi='°'), dict(ten='sa', don_vi='')], dong=[['30', '0.5'], ['37', '0.6'], ['53', '0.8']])], suy_ra=[suy('F', 'P*sa', 'N')],
            thay=thay(('trọng lượng 20 N', 'trọng lượng {{P}} N')), mau='{{F}}', loi_giai='Vật cân bằng: $F_{ms} = P\\sin\\alpha = {{P}}.{{sa}} = {{F}}\\mathrm{N}$.',
            hinh=[dict(loai='bo_tri', khoi=[['A', 'C', 'D']], diem=[pt('A', '0', '0', nhan='A'), pt('C', '2', '0'), pt('D', '2', '2*tand(a)', nhan='B'), {**pt('M', '1.1', '1.1*tand(a)', 'hop', 'm'), 'nghieng': 'a'}], net=[N('A', 'C', 'gia')], goc=[dict(dinh='A', tu='C', den='D', nhan='{{a}}°')])]))
CA['mach'] = dict(
    loai='trac_nghiem_lua_chon', da='A', hinh={'loai': 'mach', 'mach': 'R1 nt R2', 'nguon': 'E = 12 V, r = 1 Ω', 'linh_kien': [LK('R1', 'R_1 = 3 Ω'), LK('R2', 'R_2 = 2 Ω')]},
    de='Cho mạch điện như hình vẽ. Cường độ dòng điện trong mạch là\nA. 2 A.\nB. 2,4 A.\nC. 12 A.\nD. 4 A.',
    ai=dict(ten='Định luật Ohm toàn mạch', bien=[bien('I', 2, 'A', [.5, 1, 1.5, 2, 3]), bien('R1', 3, 'Ω', [2, 3, 4, 5, 6, 8]), bien('R2', 2, 'Ω', [2, 3, 4, 5, 6]), bien('r', 1, 'Ω', [.5, 1, 2])], suy_ra=[suy('E', 'I*(R1+R2+r)', 'V')], mau='{{I}} A.',
            nhieu=nhieu('I', ('E/(R1+R2)', 'quên điện trở trong'), ('E/r', 'chỉ tính điện trở trong'), ('E/R1', 'bỏ sót điện trở'), ('E/(R1*R2/(R1+R2)+r)', 'coi hai điện trở mắc song song'), ('E/R2', 'bỏ sót điện trở thứ nhất')),
            loi_giai='$I = \\frac{E}{R_1 + R_2 + r} = \\frac{{{E}}}{{{R1}} + {{R2}} + {{r}}} = {{I}}\\mathrm{A}$.',
            hinh=[dict(loai='mach', mach='R1 nt R2', nguon='E = {{E}} V, r = {{r}} Ω', linh_kien=[LK('R1', 'R_1 = {{R1}} Ω'), LK('R2', 'R_2 = {{R2}} Ω')])]))
BANG_DO = 'Một học sinh đo chu kì dao động của con lắc đơn có chiều dài 100 cm, kết quả ghi ở bảng sau:\n| Lần đo | 1 | 2 | 3 |\n|---|---|---|---|\n| T (s) | 2,01 | 1,98 | 2,10 |\nGiá trị trung bình của chu kì là bao nhiêu giây (làm tròn đến hàng phần trăm)?'
CA['bang'] = dict(
    loai='tra_loi_ngan', da='2,03', hinh=None, de=BANG_DO,
    ai=dict(ten='Trung bình các lần đo', bien=[bien('l', 100, 'cm', [40, 50, 60, 64, 81, 90, 100, 120])], suy_ra=[suy('T0', '2*pi*sqrt(l/9.8)', 's'), suy('Tb', '(T1+T2+T3)/3', 's')],
            so_do=[dict(ten=f'T{i}', don_vi='s', goc=g, bt='T0', sai_so='0.05') for i, g in ((1, '2,01'), (2, '1,98'), (3, '2,10'))],
            thay=thay(('chiều dài 100 cm', 'chiều dài {{l}} cm'), ('| T (s) | 2,01 | 1,98 | 2,10 |', '| T (s) | {{T1}} | {{T2}} | {{T3}} |')), giu_so=[dict(so=str(i), li_do='số thứ tự lần đo') for i in (1, 2, 3)],
            mau='{{Tb:.2}}', loi_giai='$\\overline{T} = \\frac{{{T1}} + {{T2}} + {{T3}}}{3} = {{Tb:.2}}\\mathrm{s}$.'))


def tai_lieu(ten, **kw):
    """Tài liệu một câu từ ca kiểm; hình gốc do chính bộ vẽ tạo, lưu dưới tên như ảnh cắt từ PDF."""
    c = CA[ten]
    dong = c['de'].split('\n')
    pa = [x for x in dong if re.match(r'[A-D]\. ', x)]
    y = [x for x in dong if re.match(r'[a-d]\) ', x)]
    hinh = []
    if c['hinh']:
        m = copy.deepcopy(c['hinh'])
        c.get('hinh_goc_khac', lambda m: None)(m)
        f = f'p1_{ten}.png'
        r = V.ve(m, os.path.join(TMP, 'images', f))
        hinh = [Image(id='h' + ten, filename=f, width=int(r['rong_cm'] * 118), height=int(r['cao_cm'] * 118))]
    q = Question(id='q_' + ten, number=1, text='\n'.join(x for x in dong if x not in pa + y), options=pa, sub_items=y, correct_answer=c['da'], images=hinh, **kw)
    return Document(title='Thử', sections=[Section(type=c['loai'], questions=[q])])


def ai_cua(ten):
    c = CA[ten]
    return day_du(c['ai'], R.khuon_json({'dung_sai': 'dung_sai'}.get(c['loai'], ''), bool(c['hinh']), True))


class Duong:
    """AI giả: viết khuôn trả các câu soạn sẵn, soi hình trả "không khác", giải lại thì dùng `giai`. Nhớ mọi lời hỏi."""

    def __init__(self, *khuon, soi=(), giai=None):
        self.khuon, self.soi, self.giai, self.hoi, self.notices = list(khuon), list(soi), giai, [], []

    def call(self, p):
        self.hoi.append(p)
        x = self.khuon.pop(0) if p[4] == 'khuon' else {'goc': '', 'lai': '', 'khac': self.soi.pop(0) if self.soi else []} if p[4] == 'soi' else self.giai(p)
        if isinstance(x, Exception):
            raise x
        return json.dumps(x, ensure_ascii=False)

    def used(self):
        return 'AI giả'

    def viec(self):
        return [p[4] for p in self.hoi]


def rut(d, *khuon, **kw):
    r = Duong(*khuon, soi=kw.pop('soi', ()))
    return list(R.rut(d, d.sections[0].questions[0].id, route=r, **kw))[-1], r


GOC, KQ = {}, {}
for ten in CA:
    d = tai_lieu(ten)
    GOC[ten] = R.xet(d, 'q_' + ten)[0]
    kq, r = rut(d, ai_cua(ten), ai_cua(ten))
    KQ[ten] = kq
    can = ['khuon', 'soi'] if CA[ten]['hinh'] else ['khuon']
    check(f'{ten}: khuôn đạt ngay lượt đầu, {kq["so_bo"]} bộ số', kq['trang_thai'] == 'dat' and r.viec() == can, (kq['loi'], r.viec(), GOC[ten]))

print('D. Câu mới: hình mới, bảng mới')


def pt_dung(ten, c):
    """Tính lại đáp án bằng công thức viết tay từ các SỐ TRÊN HÌNH (mô tả đã vẽ) và trong chữ của câu mới."""
    m = c['images'][0]['mo_ta'] if c['images'] else {}
    so = lambda s: [float(x.replace(',', '.')) for x in re.findall(r'(?<![\w,.])\d+(?:,\d+)?', s)]  # noqa: E731
    moc = [[z['gt'] for z in t['moc']] for t in m.get('truc') or []]
    nhan = lambda: ' '.join([m.get('nguon', '')] + [z['nhan'] for z in m.get('linh_kien') or []])  # noqa: E731
    if ten == 'sin':
        return 2 * max(moc[1]) / max(moc[0])
    if ten == 'vt':
        t1, t2, t3 = moc[0]
        return moc[1][0] * (t3 + t2 - t1) / 2
    if ten == 'pv':
        return moc[1][0] * moc[0][0] / so(re.search(r'là ([\d,]+) lít', c['text']).group(1))[0]
    if ten == 'nghieng':
        return so(c['text'])[0] * {30: .5, 37: .6, 53: .8}[round(so(m['goc'][0]['nhan'])[0])]
    if ten == 'mach':
        E, r, R1, R2 = [float(x.replace(',', '.')) for x in re.findall(r'= (\d+(?:,\d+)?)', nhan())]
        return E / (R1 + R2 + r)
    if ten == 'bang':
        return round(sum(so(re.search(r'\| T \(s\) \|(.*)\|', c['text']).group(1))) / 3 + 1e-9, 2)


def dap_so(c):
    s = c['correct_answer'] if not c['options'] else c['options']['ABCD'.index(c['correct_answer'])][3:]
    return float(re.search(r'\d+(?:,\d+)?', s).group(0).replace(',', '.'))


CAU = {ten: [c for d in (0, 1) for c in R.sinh_dot(KQ[ten]['bam'], d)['cau']] for ten in CA}
for ten, ds in CAU.items():
    sai = [(c['correct_answer'], pt_dung(ten, c)) for c in ds if ten != 'ds' and abs(dap_so(c) - pt_dung(ten, c)) > .011 * abs(dap_so(c))]
    check(f'{ten}: {len(ds)} câu mới, đáp án khớp số đọc trên hình / trong bảng mới', len(ds) >= 4 and not sai, sai)
anh = {ten: [h['filename'] for c in ds for h in c['images']] for ten, ds in CAU.items()}
check('mỗi câu mới có đúng một hình mới do app vẽ, không câu nào mang hình cũ', all(len(c['images']) == (CA[t]['hinh'] is not None) for t, ds in CAU.items() for c in ds) and
      all(f.startswith('ve_') and os.path.exists(os.path.join(TMP, 'images', f)) for x in anh.values() for f in x))
check('các câu khác số thì hình khác nhau (mặt nghiêng: hình chỉ ghi góc nên theo góc)', all(len(set(x)) == len(x) for t, x in anh.items() if t != 'nghieng') and len(set(anh['nghieng'])) > 1, anh)
check('hình mới không ghi áp suất phải tìm (đề gốc không ghi)', all(len(c['images'][0]['mo_ta']['truc'][1]['moc']) == 1 for c in CAU['pv']))
check('sinh lại lần nữa ra y hệt, kể cả hình', json.dumps([c for d in (0, 1) for c in R.sinh_dot(KQ['sin']['bam'], d)['cau']]) == json.dumps(CAU['sin']))
bang = [re.search(r'\| T \(s\) \|(.*)\|', c['text']).group(1).split('|') for c in CAU['bang']]
check('bảng: số đo giữ hai chữ số sau dấu phẩy, ba lần đo không giống hệt nhau, quanh giá trị thật', all(re.fullmatch(r'\s*\d,\d\d\s*', o) for h in bang for o in h) and all(len(set(h)) > 1 for h in bang), bang)
lt = [2 * PI * math.sqrt(float(re.search(r'dài (\d+) cm', c['text']).group(1)) / 980) for c in CAU['bang']]
check('bảng: số đo lệch giá trị lí tưởng không quá sai số đã khai', all(abs(float(o.replace(',', '.')) - x) <= .05 * x + .006 for h, x in zip(bang, lt) for o in h))
check('câu Đúng–Sai có hình: đáp án đủ bốn chữ', all(re.fullmatch('[ĐS]{4}', c['correct_answer']) for c in CAU['ds']))


print('E. Khuôn có hình sai thì không lọt')


def pha(ten, f, **kw):
    x = ai_cua(ten)
    f(x)
    try:
        kh = R.lap_khuon(x, GOC[ten], 'ma')[0]
        kq = R.thu(kh, GOC[ten])
        return ' '.join(kq['loi'] or [kq['trang_thai'] + ' '.join(kq['nhac'])])
    except T.LoiKhuon as e:
        return str(e)


def dg(x):
    return x['hinh'][0]


def sua_bien(x, t, **kw):
    next(z for z in x['bien'] if z['ten'] == t).update(kw)


for ten, n, f, chu in (
        ('đọc nhầm biên độ trên hình (6 thay vì 8)', 'sin', lambda x: sua_bien(x, 'A', goc=6), 'phương án'),
        ('đọc nhầm mốc thời gian', 'vt', lambda x: sua_bien(x, 't2', goc=5), 'khuôn tính ra'),
        ('quên khai hình', 'sin', lambda x: x.update(hinh=[]), 'để trống'),
        ('khai thừa hình', 'sin', lambda x: x['hinh'].append(copy.deepcopy(dg(x))), 'có 1 hình'),
        ('vạch chia gõ cứng số của hình gốc', 'sin', lambda x: dg(x)['truc'][1]['moc'][0].update(gt='0.08'), 'gõ cứng'),
        ('nhãn vạch gõ cứng', 'sin', lambda x: dg(x)['truc'][1]['moc'][0].update(chu='8'), 'đặt ở'),
        ('đỉnh của đường gõ cứng', 'vt', lambda x: dg(x)['duong'][0]['qua'][1].update(y='10'), 'gõ cứng'),
        ('đường không qua điểm (2)', 'pv', lambda x: dg(x)['diem'][1].update(y='p1/2'), 'không nằm trên'),
        ('đơn vị trục khai sai', 'sin', lambda x: dg(x)['truc'][1].update(dv='m'), 'đơn vị'),
        ('đơn vị trục lạ', 'sin', lambda x: dg(x)['truc'][1].update(dv='gang tay'), 'đơn vị lạ'),
        ('kiểu đường lạ', 'sin', lambda x: dg(x)['duong'][0].update(kieu='elip'), 'kiểu đường lạ'),
        ('đường hình sin thiếu chu kì', 'sin', lambda x: dg(x)['duong'][0]['ts'].pop(1), 'thiếu tham số'),
        ('biến trên hình không có trong khuôn', 'sin', lambda x: dg(x)['duong'][0]['ts'][0].update(bt='B'), 'chưa khai'),
        ('góc ghi trên hình không theo góc vẽ', 'nghieng', lambda x: dg(x)['goc'][0].update(nhan='30°'), 'cứng'),
        ('điện trở trên mạch gõ cứng', 'mach', lambda x: dg(x)['linh_kien'][0].update(nhan='R_1 = 3 Ω'), 'cứng'),
        ('đơn vị sau ô trống khác đơn vị của biến', 'mach', lambda x: dg(x)['linh_kien'][0].update(nhan='R_1 = {{R1}} kΩ'), 'kΩ'),
        ('sơ đồ mạch thiếu một điện trở', 'mach', lambda x: dg(x).update(mach='R1'), 'không có trong sơ đồ'),
        ('quên nhãn điện trở mà đáp án cần', 'mach', lambda x: dg(x)['linh_kien'][1].update(nhan=''), 'thiếu dữ kiện'),
        ('quên vạch chia của chu kì', 'vt', lambda x: dg(x)['truc'][0]['moc'].pop(1), 'thiếu dữ kiện'),
        ('quên ghi góc nghiêng', 'nghieng', lambda x: dg(x)['goc'][0].update(nhan='α'), 'thiếu dữ kiện'),
        ('số đo khai sai công thức lí tưởng', 'bang', lambda x: [z.update(bt='2*T0') for z in x['so_do']], 'số đo'),
        ('lời giải dùng giá trị lí tưởng, không dùng số trong bảng', 'bang', lambda x: x['suy_ra'][1].update(bt='T0'), None),
        ('bỏ quên một ô của bảng', 'bang', lambda x: x['thay'][1].update(bang='| T (s) | {{T1}} | {{T2}} | 2,10 |'), 'số')):
    r = pha(n, f)
    check(f'{ten}: trả lại', not r.startswith('dat') and (chu is None or chu in r), r)
x = ai_cua('vt')
[z.update(bt='10*(t3+t2-t1)/2') for z in x['suy_ra'] if z['ten'] == 's']
kh = R.lap_khuon(x, GOC['vt'], 'ma')[0]
check('số trên hình đổi mà đáp án không đổi: số ấy bị khoá, hình mới vẫn vẽ đúng 10 m/s', next(z for z in kh['bien'] if z['ten'] == 'v').get('khoa') and all(c['cho_ve']['images'][0]['truc'][1]['moc'][0]['gt'] == 10 for c in T.sinh_nhieu(kh, 5, ve_hinh=False)))

print('E2. Những chỗ từng loại oan khi đo bằng AI thật')
x = ai_cua('vt')
dg(x)['diem'] = day_du([dict(ten='M', x='t1', y='0', nhan='{{t1}}'), dict(ten='N', x='t2', y='v', nhan='')], R.H.HINH_JSON['items']['properties']['diem'])
dg(x)['truc'][0]['moc'].pop(0)
dg(x)['duong'].append(day_du(dict(kieu='gay', qua=[dict(x='0', y='0'), dict(x='t3', y='0')]), R.H.HINH_JSON['items']['properties']['duong']['items']))
kh = R.lap_khuon(x, GOC['vt'], 'ma')[0]
h = kh['hinh'][0]
check('số ghi ở chân hình khai nhầm thành "điểm" thì thành vạch; chấm không tên để trống tên; đường tô đậm trục thì bỏ', R.thu(kh, GOC['vt'])['trang_thai'] == 'dat' and [z['gt'] for z in h['truc'][0]['moc']] == ['=t2', '=t3', '=t1'] and [z['ten'] for z in h['diem']] == [''] and len(h['duong']) == 1, h)
c = dict(loai='tra_loi_ngan', da='2,03', hinh=BO_TRI['bảng'], de='Kết quả đo chu kì của con lắc dài 100 cm ở bảng bên. Giá trị trung bình là bao nhiêu giây (làm tròn đến hàng phần trăm)?', ai={**CA['bang']['ai'], 'thay': thay(('dài 100 cm', 'dài {{l}} cm')), 'giu_so': [], 'hinh': [dict(loai='bang', hang=[['Lần đo', '1', '2', '3'], ['T (s)', '{{T1}}', '{{T2:.2}}', '{{T3:.2}}']])]})
CA['bang_anh'] = c
GOC['bang_anh'] = R.xet(tai_lieu('bang_anh'), 'q_bang_anh')[0]
kh = R.lap_khuon(ai_cua('bang_anh'), GOC['bang_anh'], 'ma')[0]
o = [x['cho_ve']['images'][0]['hang'][1][1:] for x in T.sinh_nhieu(kh, 6, ve_hinh=False)]
check('bảng dạng ảnh: số đo luôn đủ hai chữ số sau dấu phẩy (2,10)', R.thu(kh, GOC['bang_anh'])['trang_thai'] == 'dat' and all(re.fullmatch(r'\d,\d\d', y) for x in o for y in x), o)
CA.pop('bang_anh')
k = T.Khuon.__new__(T.Khuon)
k.chu, k.dv = {'a': ['lớn gấp đôi ', '', 'lớn gấp ba']}, {'a': ''}
check('chữ thay vào giữa câu: thiếu hay thừa dấu cách đều in ra đúng', [k.thay('ở thể rắn {{a}}ở thể lỏng', {'a': i}) for i in range(3)] == ['ở thể rắn lớn gấp đôi ở thể lỏng', 'ở thể rắn ở thể lỏng', 'ở thể rắn lớn gấp ba ở thể lỏng'], [k.thay('ở thể rắn {{a}}ở thể lỏng', {'a': i}) for i in range(3)])
from core import soat_loi_giai as SG  # noqa: E402
check('lời giải làm tròn hai chữ số có nghĩa ("114 = 110") là đúng, sai hẳn vẫn bị bắt', not SG.lech('$a = 7,85^2.1,85 = 110\\,\\mathrm{cm/s^2}$') and SG.lech('$a = 7,85^2.1,85 = 130\\,\\mathrm{cm/s^2}$'))
check('phiếu giải lại nói rõ chữ sau ô là đơn vị ("[1] A" không phải phương án A)', 'là đơn vị' in R.phieu(next(m for c in R.T.sinh_nhieu(R.mo(db.get_khuon(KQ['mach']['bam'])['khuon']), 1, ve_hinh=False) for m in R.cac_muc(R.mo(db.get_khuon(KQ['mach']['bam'])['khuon']), c))))

print('E3. Những chỗ người soi lần hai bắt được')
from core import de_tuong_tu as DT_, exporter as EX_  # noqa: E402
# tên có số thứ tự; trạng thái 1, 2 nằm đúng chỗ toạ độ bằng 1, 2; đoạn a = 0 của đồ thị gia tốc
x = ai_cua('vt')
dg(x)['duong'][0]['nhan'] = 'Xe 1'
check('đường mang tên "Xe 1": tên, không phải số nằm cứng', not pha('vt', lambda y: dg(y)['duong'][0].update(nhan='Xe 1')).count('nằm cứng') and 'nằm cứng' in pha('vt', lambda y: dg(y)['duong'][0].update(nhan='v = 10')))
CA['pv1'] = {**CA['pv'], 'da': '0,5', 'de': CA['pv']['de'].replace('(1)', '1').replace('(2)', '2'), 'hinh': dt_(truc('V', 'lít', [1, 8]), truc('p', 'atm', [4]), {'kieu': 'hypebol', 'k': 4, 'tu': .8, 'den': 8.8}),
             'hinh_goc_khac': lambda m: None, 'ai': {**CA['pv']['ai'], 'bien': [bien('V1', 1, 'lít', [1, 1.5, 2, 2.5]), *CA['pv']['ai']['bien'][1:]], 'thay': thay(('2 là 8 lít', '2 là {{V2}} lít')), 'giu_so': [dict(so='1', li_do='tên trạng thái'), dict(so='2', li_do='tên trạng thái')],
             'hinh': [dt(('V', 'lít', ['V1', 'V2']), ('p', 'atm', ['p1']), ('hypebol', {'k': 'p1*V1', 'tu': '0.8*V1', 'den': '1.12*V2'}), diem=[('1', 'V1', 'p1'), ('2', 'V2', 'p2')])]}}
GOC['pv1'] = R.xet(tai_lieu('pv1'), 'q_pv1')[0]
kh = R.lap_khuon(ai_cua('pv1'), GOC['pv1'], 'ma')[0]
check('trạng thái tên "1" ở đúng V = 1 lít: vẫn là điểm có tên', [z['ten'] for z in kh['hinh'][0]['diem']] == ['1', '2'] and R.thu(kh, GOC['pv1'])['trang_thai'] == 'dat', (kh['hinh'][0]['diem'], R.thu(kh, GOC['pv1'])['loi']))
check('đề nhắc "trạng thái 1" mà hình chỉ có điểm 2: báo thiếu; "thời điểm 2 s" thì không', VD.thieu_ten('từ trạng thái 1 sang trạng thái 2', {'2'}) == ['1'] and not VD.thieu_ten('tại thời điểm 2 s', {'1', '3'}) and not VD.thieu_ten('trạng thái 1', {'(1)', '(2)'}))
Lg = type('L', (), {'dv': {'a': 'm/s²', 't': 's'}, 'd': {'giu_so': {}, 'hang_so': {}}, '_o_chu': lambda s, x, n: x, 'so_do': {}})()
kg = T.Khuon({'ten': 'a', 'kieu': 'tra_loi_ngan', 'bien': [{'ten': 'a', 'goc': 2, 'don_vi': 'm/s²', 'gia_tri': [1, 2]}, {'ten': 't', 'goc': 3, 'don_vi': 's', 'gia_tri': [2, 3]}], 'de': 'Đề {{a}}', 'dap_an': '{{t}}', 'loi_giai': '{{a}}'})
gt3 = dt(('t', 's', ['t', '2*t', '3*t']), ('a', 'm/s²', ['a', '-a']), ('gay', [('0', 'a'), ('t', 'a')]), ('gay', [('t', '0'), ('2*t', '0')]), ('gay', [('2*t', '-a'), ('3*t', '-a')]))
gt4 = dt(('t', '°C', ['100']), ('a', 'm/s²', ['a']), ('gay', [('0', 'a'), ('t', '2*a')]), ('gay', [('-t', '0'), ('t/2', '0')]))
gt4['truc'][0].update(dv='s', moc=[dict(gt='t', chu='')])
check('đường AI khai nằm đè lên trục, xuyên qua gốc: bỏ', len(H._Dich(Lg, kg, '').do_thi(gt4)['duong']) == 1)
check('đoạn a = 0 ở giữa đồ thị gia tốc là số liệu, không bị coi là trục tô đậm', len(H._Dich(Lg, kg, '').do_thi(gt3)['duong']) == 3)
# bảng dạng ảnh có ô đã làm tròn
CA['roi'] = dict(loai='tra_loi_ngan', da='0,39', hinh={'loai': 'bang', 'hang': [['t (s)', '0,1', '0,2', '0,3'], ['s (m)', '0,05', '0,20', '0,44']]},
                 de='Bảng bên ghi quãng đường rơi tự do của một vật theo thời gian. Tính từ các số trong bảng, vật rơi được bao nhiêu mét từ lần đo thứ nhất đến lần đo thứ ba (làm tròn đến hàng phần trăm)?',
                 ai=dict(ten='Bảng rơi tự do', bien=[bien('g', 9.8, 'm/s²', [1.6, 3.7, 8.9, 9.8]), bien('dt', .1, 's', [.1, .2, .3, .4])], suy_ra=[suy('t2', '2*dt', 's'), suy('t3', '3*dt', 's'), suy('s1', 'g*dt**2/2', 'm'), suy('s2', '4*g*dt**2/2', 'm'), suy('s3', '9*g*dt**2/2', 'm'), suy('d', 's3-s1', 'm')],
                         mau='{{d:.2}}', loi_giai='Lấy quãng đường ở lần đo thứ ba trừ lần đo thứ nhất: $s = {{d:.2}}\\mathrm{m}$.', hinh=[dict(loai='bang', hang=[['t (s)', '{{dt}}', '{{t2}}', '{{t3}}'], ['s (m)', '{{s1:.2}}', '{{s2:.2}}', '{{s3:.2}}']])]))
GOC['roi'] = R.xet(tai_lieu('roi'), 'q_roi')[0]
kh = R.lap_khuon(ai_cua('roi'), GOC['roi'], 'ma')[0]
o = [(x['cho_ve']['images'][0]['hang'][1][1:], x['dap_an']) for x in T.sinh_nhieu(kh, 8, ve_hinh=False)]
check('bảng dạng ảnh có ô đã làm tròn: đáp án tính đúng từ các số in trong bảng, ô nào cũng đủ hai chữ số', R.thu(kh, GOC['roi'])['trang_thai'] == 'dat' and len(o) > 3 and all(re.fullmatch(r'\d+,\d\d', y) for h, _ in o for y in h) and
      all(round(float(h[2].replace(',', '.')) - float(h[0].replace(',', '.')) + 1e-9, 2) == float(a.replace(',', '.')) for h, a in o), o)
x = ai_cua('sin')
dg(x)['truc'][0]['moc'] = []
next(z for z in dg(x)['duong'][0]['ts'] if z['ten'] == 'den')['bt'] = '0.9'
try:
    kq = R.thu(R.lap_khuon(x, GOC['sin'], 'ma')[0], GOC['sin'])['loi']
except T.LoiKhuon as e:
    kq = [str(e)]
check('hình sin không có vạch thời gian, miền vẽ gõ cứng: học sinh không đọc được chu kì', 'thiếu dữ kiện' in ' '.join(kq), kq)
CA.pop('pv1'), CA.pop('roi')
# câu ghép: đoạn chung có bảng căn cột, câu riêng có biến chữ
BC = 'Quãng đường rơi của một vật theo thời gian ghi ở bảng:\n| t (s)  | 1    | 2    |\n|--------|------|------|\n| s (m)  | 5    | 20   |'
d = Document(title='Bảng', sections=[Section(type='tra_loi_ngan', questions=[
    Question(id='b1', number=1, group_id='b', shared_context='Dùng dữ liệu sau cho Câu 1 và Câu 2: ' + BC, text='Hiệu hai quãng đường trong bảng là bao nhiêu mét?', correct_answer='15'),
    Question(id='b2', number=2, group_id='b', text='Trên một thiên thể có gia tốc rơi tự do gấp đôi thì quãng đường ở lần đo đầu là bao nhiêu mét?', correct_answer='10')])])
x = day_du(dict(ten='Bảng rơi', bien=[bien('s1', 5, 'm', [2, 3, 4, 5, 6, 8])], bo=[dict(cot=[dict(ten='lan', don_vi=''), dict(ten='n', don_vi='')], dong=[['gấp đôi', '2'], ['gấp ba', '3'], ['gấp bốn', '4'], ['gấp năm', '5']])],
                suy_ra=[suy('s2', '4*s1', 'm'), suy('a', '3*s1', 'm'), suy('b', 'n*s1', 'm')], thay=thay(('| s (m)  | 5    | 20   |', '| s (m)  | {{s1}}    | {{s2}}   |')), giu_so=[dict(so='1', li_do='mốc'), dict(so='2', li_do='mốc')],
                cau=[dict(mau='{{a}}', loi_giai='${{s2}} - {{s1}} = {{a}}\\mathrm{m}$.'), dict(thay=thay(('rơi tự do gấp đôi thì', 'rơi tự do {{lan}} thì')), mau='{{b}}', loi_giai='$s = {{n}}.{{s1}} = {{b}}\\mathrm{m}$.')]), R.khuon_json('nhom', False, True))
kq, _ = rut(d, x, x)
ds = R.sinh_dot(kq['bam'], 0)['cau'] if kq['trang_thai'] == 'dat' else []
check('câu ghép có bảng căn cột: đề riêng của câu không mất chữ đầu', ds and all(c['nhom'][1]['text'].startswith('Trên một thiên thể có gia tốc rơi tự do gấp') and c['nhom'][0]['text'].startswith('Hiệu hai') for c in ds), (kq['loi'], [c['nhom'][1]['text'] for c in ds]))
# hình không vẽ được: nhớ, không trả tiền lại; một bộ số vẽ hỏng: câu đưa AI giải vẫn đúng câu Thầy thấy
that, d = V.ve, tai_lieu('vt')
d.sections[0].questions[0].text += ' Biết xe chạy trên đường thẳng.'
V.ve = lambda m, *a, **k: (_ for _ in ()).throw(V.MoTaSai('hỏng để thử')) if m['loai'] == 'do_thi' else that(m, *a, **k)
nho = R.H.ve
R.H.ve = lambda cv, de='', thu_muc=None: (_ for _ in ()).throw(T.LoiKhuon('hình không vẽ được: hỏng để thử'))
kq, r = rut(d, ai_cua('vt'), ai_cua('vt'))
kq2, r2 = rut(d)
R.H.ve, V.ve = nho, that
check('hình khuôn khai không vẽ được: mở lại câu không gọi AI thêm lần nào', kq['trang_thai'] == kq2['trang_thai'] == 'loi' and r.viec() == ['khuon', 'khuon'] and r2.viec() == [] and 'không vẽ được' in ' '.join(kq2['loi']), (kq['loi'], kq2['loi'], r.viec(), r2.viec()))
bam = KQ['sin']['bam']
bo = [json.dumps(c['images'][0]['mo_ta'], sort_keys=True) for c in R.sinh_dot(bam, 0)['cau']]
ve_thu, k = T.ve_thu, R.mo(db.get_khuon(bam)['khuon'])
T.ve_thu = lambda ds: (_ for _ in ()).throw(T.LoiBo('thử')) if json.dumps(ds[0]['images'][0], sort_keys=True) == bo[1] else ve_thu(ds)
cs = R.sinh_dot(bam, 0)['cau']
check('một bộ số vẽ hỏng bị bỏ: câu đưa AI giải lại vẫn đúng là câu Thầy thấy', all(R.muc_cua(k, c['nguon_goc'])[0].c['nguon_goc']['bo_so'] == c['nguon_goc']['bo_so'] for c in cs) and bo[1] not in [json.dumps(c['images'][0]['mo_ta'], sort_keys=True) for c in cs])
T.ve_thu = ve_thu
# lời soi, câu dùng hình của câu khác, bảng trong phương án
khac = ['Không có gì khác ngoài trục tung ghi cm thay vì m', 'Không thấy khác biệt nhưng hình vẽ lại thiếu vạch 4 s', 'Hai hình giống nhau nhưng đường (2) dốc hơn', 'Không có khác biệt. Hình vẽ lại thiếu số 3 trên trục t']
check('AI soi viết "không khác, nhưng…" vẫn là có khác', not any(H.khong_khac(s) for s in khac) and all(H.khong_khac(s) for s in ('Không có khác biệt về dữ liệu.', 'Không khác', 'Hai hình giống nhau về mọi số liệu', 'Không có điểm khác nào làm thay đổi dữ liệu.', 'Không có khác biệt về góc lệch', 'Không có khác biệt về dữ liệu (chỉ khác nét vẽ)')))
B3 = '| Lần | 1 | 2 |\n|---|---|---|\n| T (s) | 2,01 | 1,98 |\n'
o = {s: [z[:2] for z in DT_.hinh_cau_khac(s, c, a)] for s, c, a in (('Dựa vào bảng số liệu trên, sai số', '', 0), (B3 + 'Từ bảng số liệu trên, giá trị', '', 0), ('Theo bảng trên', B3, 0), ('Đồ thị nói trên cho biết', '', 0), ('Cũng với đồ thị đó', '', 0),
                                                   ('Một mạch điện gồm R. Dòng trong mạch điện này', '', 0), ('Theo đồ thị ở Hình 1', '', 0), ('Hình 2 cho', '', 1), ('Bảng 12 V', '', 0), ('hình 3D', '', 0))}
check('câu đọc hình, bảng của câu khác: nhận đúng, không nhận oan bảng của chính nó', list(o.values()) == [[('bang', '')], [], [], [('hinh', '')], [('hinh', '')], [], [('hinh', '1')], [], [], []], o)
o = [[a for a, _ in EX_._split_md_tables(s)] for s in ('Đo được:\n' + B3 + 'Biết\n|q1| = |q2|\nTính', '|q1| = |q2|\n' + B3, '| a | + | - |\n|---|---|---|\n| 1 | = | 3 |')]
check('"|q1| = |q2|" đứng cạnh một bảng thật vẫn là chữ', o == [['text', 'table', 'text'], ['text', 'table', 'text'], ['table']] or o == [['text', 'table', 'text'], ['text', 'table'], ['table']], o)
from core import azota_export as AZ_  # noqa: E402
from docx import Document as Docx_  # noqa: E402
bp = Document(title='T', sections=[Section(type='trac_nghiem_lua_chon', questions=[Question(id='x', number=1, text='Bảng nào mô tả vật chuyển động thẳng đều?', options=[f'{c}. | t (s) | 1 | 2 |\n|---|---|---|\n| s (m) | {i} | {2 * i} |' for i, c in enumerate('ABCD', 3)], correct_answer='A')])])
o = {}
for t, f in (('word', lambda p: EX_.export_word(bp, p, True, {})), ('azota', lambda p: AZ_.export_azota(bp, p, 'T'))):
    f(os.path.join(TMP, t + '1.docx'))
    dx = Docx_(os.path.join(TMP, t + '1.docx'))
    o[t] = len(dx.inline_shapes), any('|' in p.text for p in dx.paragraphs)
check('phương án là bảng số liệu: Word và Azota in thành bốn bảng, không lộ dấu gạch đứng', set(o.values()) == {(4, False)}, o)

o = {s: len(H._Dich(Lg, kg, '').bo_tri(x)['net']) for s, x in (
    ('dây ⊙ I giữa ba đường sức', {'loai': 'bo_tri', 'diem': [pt('I', '2', '1', 'ra', 'I')] + [pt(f'a{i}', '0', str(i)) for i in range(3)] + [pt(f'b{i}', '4', str(i)) for i in range(3)], 'net': [N('a0', 'b0', 'truc'), N('a1', 'b1', 'truc', '\\vec{B}'), N('a2', 'b2', 'truc')]}),
    ('khung vuông chia tám đoạn', {'loai': 'bo_tri', 'diem': [pt(f'k{i}', str(x), str(y)) for i, (x, y) in enumerate(((0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (1, 2), (0, 2), (0, 1)))], 'net': [N(f'k{i}', f'k{(i + 1) % 8}') for i in range(8)]}))}
check('đường sức có mũi tên quanh dây ⊙ I, khung dây vuông chia nhỏ: không bị trả lại oan', list(o.values()) == [3, 8], o)
CA['noi'] = dict(loai='tra_loi_ngan', da='0,39', hinh={'loai': 'bang', 'hang': [['t (s)', '0,1', '0,2', '0,3'], ['s (m)', '0,05', '0,20', '0,44']]}, de='Bảng bên ghi quãng đường rơi tự do của một vật. Tính từ các số trong bảng, vật rơi được bao nhiêu mét từ lần đo thứ nhất đến lần đo thứ ba (làm tròn đến hàng phần trăm)?',
                 ai=dict(ten='Ô nối nhau', bien=[bien('g', 9.8, 'm/s²', [1.6, 3.7, 8.9, 9.8]), bien('dt', .1, 's', [.1, .2, .3, .4])], suy_ra=[suy('t2', '2*dt', 's'), suy('t3', '3*dt', 's'), suy('s1', 'g*dt**2/2', 'm'), suy('s2', '4*s1', 'm'), suy('s3', '9*s1', 'm'), suy('d', 's3-s1', 'm')],
                         mau='{{d:.2}}', loi_giai='$s = {{d:.2}}\\mathrm{m}$.', hinh=[dict(loai='bang', hang=[['t (s)', '{{dt}}', '{{t2}}', '{{t3}}'], ['s (m)', '{{s1:.2}}', '{{s2:.2}}', '{{s3:.2}}']])]))
GOC['noi'] = R.xet(tai_lieu('noi'), 'q_noi')[0]
kh = R.lap_khuon(ai_cua('noi'), GOC['noi'], 'ma')[0]
check('ô bảng này tính từ ô kia (s3 = 9*s1): dùng giá trị thật của ô kia, không dùng số đã làm tròn', R.thu(kh, GOC['noi'])['trang_thai'] == 'dat', R.thu(kh, GOC['noi'])['loi'])
CA.pop('noi')


def bang_noi(ten, de, da, bien_, suy_, thay_, mau, so_=()):
    """Khuôn cho bảng có cột tính từ cột kia → (kết quả thử, các bảng mới dưới dạng số)."""
    CA[ten] = dict(loai='tra_loi_ngan', da=da, hinh=None, de=de, ai=dict(ten=ten, bien=bien_, so_do=list(so_), suy_ra=suy_, thay=thay_, giu_so=[dict(so=str(i), li_do='số thứ tự lần đo') for i in (1, 2, 3)], mau=mau, loi_giai='Kết quả ' + mau + '.'))
    GOC[ten] = R.xet(tai_lieu(ten), 'q_' + ten)[0]
    kh_ = R.lap_khuon(ai_cua(ten), GOC[ten], 'ma')[0]
    kq_ = R.thu(kh_, GOC[ten])
    ra = [[[float(z.replace(',', '.')) for z in re.findall(r'\d+,?\d*', h.split('|', 2)[2])] for h in x['text'].split('\n') if h.startswith('| ') and 'Lần' not in h] for x in R.sinh_nhieu(R.mo(kh_), 12)] if kq_['trang_thai'] == 'dat' else []
    CA.pop(ten)
    return kq_, ra


DE_T = 'Một học sinh đo chu kì dao động nhỏ của con lắc đơn ứng với ba chiều dài khác nhau, kết quả ghi ở bảng sau:\n| Lần đo | 1 | 2 | 3 |\n|---|---|---|---|\n| l (m) | 0,50 | 0,70 | 1,00 |\n| T (s) | 1,42 | 1,68 | 2,01 |\n| T² (s²) | 2,02 | 2,82 | 4,04 |\nGiá trị của T²/l ở lần đo thứ ba là bao nhiêu s²/m (làm tròn đến hàng phần trăm)?'
bT = [bien('l1', .5, 'm', [.4, .5, .6]), bien('l2', .7, 'm', [.7, .8, .75]), bien('l3', 1, 'm', [.9, 1, 1.1, 1.2])]
sT = [suy('B1', 'T1**2', ''), suy('B2', 'T2**2', ''), suy('B3', 'T3**2', ''), suy('k', 'B3/l3', '')]
tT = thay(('| l (m) | 0,50 | 0,70 | 1,00 |', '| l (m) | {{l1}} | {{l2}} | {{l3}} |'), ('| T (s) | 1,42 | 1,68 | 2,01 |', '| T (s) | {{T1}} | {{T2}} | {{T3}} |'), ('| T² (s²) | 2,02 | 2,82 | 4,04 |', '| T² (s²) | {{B1}} | {{B2}} | {{B3}} |'))
for cach, (s_, d_) in {'T suy ra': ([suy(f'T{i}', f'2*pi*sqrt(l{i}/9.8)', 's') for i in (1, 2, 3)] + sT, ()), 'T là số đo': (sT, [dict(ten=f'T{i}', don_vi='s', goc=g, bt=f'2*pi*sqrt(l{i}/9.8)', sai_so='0') for i, g in ((1, '1,42'), (2, '1,68'), (3, '2,01'))])}.items():
    kq, ra = bang_noi('conlac', DE_T, '4,04', bT, s_, tT, '{{k:.2}}', d_)
    xau_ = [(t, b2) for z in ra for t, b2 in zip(z[1], z[2]) if abs(round(t * t + 1e-9, 2) - b2) > .0051]
    check(f'bảng T rồi T² ({cach}): khuôn đạt, cột T² in ra đúng bằng bình phương cột T in ra ở mọi bộ số', kq['trang_thai'] == 'dat' and len(ra) > 5 and not xau_, (kq['loi'], len(ra), xau_[:4]))
d = tai_lieu('vt')
d.sections[0].questions[0].text += ' Biết đường rất dài.'
nho = R.H.ve
R.H.ve = lambda cv, de='', thu_muc=None: (_ for _ in ()).throw(T.LoiKhuon('hình không vẽ được: ' + R.TAM + ': đĩa đầy'))
kq, r = rut(d, ai_cua('vt'), ai_cua('vt'))
R.H.ve = nho
kq2, r2 = rut(d)
check('máy trục trặc lúc vẽ (đĩa đầy): không bắt AI viết lại khuôn, lần sau chỉ soi', r.viec() == ['khuon'] and kq2['trang_thai'] == 'dat' and r2.viec() == ['soi'], (kq['loi'], r.viec(), kq2['trang_thai'], r2.viec()))
o = [[a for a, _ in EX_._khoi_phuong_an(s)] for s in ('B. |F1| – |F2|', 'A. |q1||q2|', 'D. |F1| : |F2|', 'A. | t | 1 |\n|---|---|\n| s | 2 |')]
check('phương án "|F1| – |F2|" là trị tuyệt đối; phương án có bảng thật vẫn là bảng', o == [['text']] * 3 + [['text', 'table']], o)
o = [[a for a, _ in EX_._split_md_tables(s)] for s in ('|F1| – |F2|', '|Q1| và |Q2|', '| Đại lượng | x = | v = |\n|---|---|\n| Giá trị | 1 | 2 |', '| Tia X | A | B |')]
check('một dòng trị tuyệt đối không thành bảng; bảng thiếu ô ở dòng gạch vẫn đủ hàng đầu', o == [['text'], ['text'], ['table'], ['table']] and len(EX_._split_md_tables('| Đại lượng | x = | v = |\n|---|---|\n| Giá trị | 1 | 2 |')[0][1]) == 2, o)
o = {s: [z[:2] for z in DT_.hinh_cau_khac(s, c, 0)] for s, c in (('Theo đồ thị ở Hình 1a, tính', ''), ('Mắc điện trở vào nguồn. Dòng trong mạch điện này là', ''), ('Đồ thị quá trình này vẽ trên hệ toạ độ V – T', ''), ('Ghi ở bảng này:\n' + B3, ''), ('Theo bảng trên', 'Câu trước:\n' + B3))}
MT = ['Mắc nối tiếp thêm một điện trở 6 Ω vào mạch điện trên thì', 'Hiệu suất của nguồn điện trong mạch điện trên là', 'Số chỉ của ampe kế trong mạch điện đó là', 'Thay nguồn điện trong mạch điện ở trên bằng nguồn 24 V thì']
check('"mắc thêm điện trở vào mạch điện trên", "nguồn điện trong mạch điện trên": vẫn là hình của câu trước', all(DT_.hinh_cau_khac(s, '', 0) == [('hinh', '', False)] for s in MT) and not DT_.hinh_cau_khac('Một nguồn 12 V nối với điện trở 5 Ω. Dòng điện trong mạch điện trên là', '', 0), [DT_.hinh_cau_khac(s, '', 0) for s in MT])
check('"Hình 1a" là hình câu khác; "mạch điện này", "vẽ trên hệ toạ độ", bảng của chính nó thì không', list(o.values()) == [[('hinh', '1')], [], [], [], []] and DT_.hinh_cau_khac('Kết quả ở Bảng 2:\n' + B3, '', 0) == [('bang', '2', True)], o)

print('F. Soi hình, đường gọi AI')
ten = 'vt'
d = tai_lieu(ten)
kq, r = rut(d, ai_cua(ten), ai_cua(ten), soi=[['hình gốc có vạch 4 s, hình vẽ lại không có'], []], force=True)
check('AI soi thấy khác: khuôn bị trả lại kèm chỗ khác, lượt sau đạt mới dùng', kq['trang_thai'] == 'dat' and r.viec() == ['khuon', 'soi', 'khuon', 'soi'] and 'vạch 4 s' in r.hoi[2][1], (kq, r.viec()))
kq, r = rut(d, ai_cua(ten), ai_cua(ten), soi=[['khác 1'], ['khác 2']], force=True)
check('soi hai lần đều khác: không đổi khuôn đang tốt trong kho', kq['trang_thai'] == 'dat' and 'giữ khuôn cũ' in ' '.join(kq['nhac']) and db.get_khuon(kq['bam'])['trang_thai'] == 'dat', kq)
p = r.hoi[0]
goc_png = H.doc_anh(GOC[ten]['images'][0])
check('viết khuôn: gửi kèm đúng hình gốc, có lời dặn và khuôn JSON của hình', p[5] == [('Hình của câu:', goc_png)] and 'CÂU CÓ HÌNH' in p[0] and 'hinh' in p[2]['properties'])
check('soi: một hình gốc, một hình vẽ lại khác nó', [a for a, _ in r.hoi[1][5]] == ['HÌNH GỐC:', 'HÌNH VẼ LẠI:'] and r.hoi[1][5][0][1] == goc_png and r.hoi[1][5][1][1] == H.png({'images': R._cap_hinh(db.get_khuon(kq['bam'])['khuon'], GOC[ten])[0][2]})[0])
kq, r = rut(d)
check('mở lại: lấy từ kho, 0 lượt AI', kq['trang_thai'] == 'dat' and kq['tu_kho'] and not r.hoi)
d2 = copy.deepcopy(d)
d2.sections[0].questions[0].images[0].filename = 'p1_pv.png'
check('cùng chữ mà khác hình: là câu khác, không dùng nhầm khuôn', R.bam_cau(R.xet(d2, 'q_vt')[0]) != kq['bam'])
b = kq['bam']
cu = db.get_khuon(b)
db.save_khuon(b, cu['cau_goc'], cu['khuon'], 'loi', {**cu['ket_qua'], 'soi': {'bam': 'khac', 'khac': []}, 'loi': ['x']}, 'x', tra_loi=json.loads(cu['tra_loi']))
kq, r = rut(d)
check('khuôn cũ lắp lại ra hình chưa soi: chỉ soi lại, không viết lại', kq['trang_thai'] == 'dat' and r.viec() == ['soi'], (kq, r.viec()))


def giai(dung=True):
    """Người giải lại giả: tra đáp án theo đề trong lời hỏi."""
    def f(p):
        ra = []
        for n, khoi in enumerate(re.split(r'\[CÂU \d+\]', p[1])[1:], 1):
            c = next((c for ds in CAU.values() for c in ds if all(T.nfc(x) in khoi for x in [c['text'].split('\n')[0], *c['options'], *c['sub_items']]) and (not c['images'] or c['images'][0]['filename'] in GUI.get(n, ''))), None)
            v = 0 if c is None else dap_so(c) if not c['sub_items'] else 0
            ra.append({'so': n, 'giai': '', 'o': [{'bt': '', 'gt': str(v * (1 if dung else 1.3))}], 'chon': c['correct_answer'] if c and dung else 'A', 'nghi_van': ''})
        return {'cau': ra}
    return f


GUI = {}
that = H.png


def ghi_ten(cho_ve, de=''):
    GUI[len(GUI) + 1] = [im.filename for im in H.ve(cho_ve)]
    return that(cho_ve, de)


for ten in ('sin', 'mach', 'bang'):
    GUI.clear()
    H.png = ghi_ten
    r = Duong(giai=giai())
    kq = R.kiem_dot(KQ[ten]['bam'], 0, route=r)
    H.png = that
    p = r.hoi[0]
    moi = [b for _, b in (p[5] if len(p) > 5 else [])]
    check(f'{ten}: người giải lại nhận {len(moi)} hình MỚI, khớp cả 4 câu', all(x['kq'] == 'khop' for x in kq['kiem'].values()) and len(kq['kiem']) == 4 and len(moi) == (4 if CA[ten]['hinh'] else 0), kq)
    lo = [c['dap_an'] for c in CAU[ten][:4] if ten != 'sin' and 'Đáp án' in p[1]] + [x for x in ('mo_ta', '"A":', 'Chọn', 'loi_giai', 'đáp án đúng') if x in p[1]]
    check(f'{ten}: lời hỏi không lộ đáp án, tham số hay hình cũ', not lo and (not CA[ten]['hinh'] or H.doc_anh(GOC[ten]['images'][0]) not in moi) and all(re.fullmatch(r'Hình của CÂU \d:', a) for a, _ in (p[5] if len(p) > 5 else [])), lo)

print('G. Từ chối trước khi hỏi AI')
Q = lambda **kw: Document(sections=[Section(type=kw.pop('loai', 'tu_luan'), questions=[Question(id='q', number=1, **kw)])])  # noqa: E731
hg = tai_lieu('sin').sections[0].questions[0].images[0]
for ten, d, chu in (
        ('bốn phương án là bốn đồ thị', Q(loai='trac_nghiem_lua_chon', text='Đồ thị nào biểu diễn quá trình đẳng áp ở 2 atm?', options=['A.', 'B.', 'C.', 'D.'], option_images=[[hg]] * 4), 'mỗi phương án là một hình'),
        ('hỏi định tính về hình', Q(loai='trac_nghiem_lua_chon', text='Đồ thị ở hình 1 mô tả chuyển động nào? Xét đoạn (1) và đoạn (2).', options=['A. Đều.', 'B. Nhanh dần.', 'C. Chậm dần.', 'D. Đứng yên.'], images=[hg]), 'định tính'),
        ('câu có hình mà chưa có đáp án, lời giải', Q(text='Tính quãng đường vật đi được theo đồ thị.', images=[hg]), 'chưa có đáp án'),
        ('mất file hình', Q(text='Tính quãng đường theo đồ thị.', images=[Image(filename='mat.png')], ai_solution='$s = 5$ m'), 'file hình'),
        ('bốn hình trở lên', Q(text='Tính quãng đường theo đồ thị.', images=[hg] * 4, ai_solution='$s = 5$ m'), '4 hình')):
    kq, r = rut(d)
    check(f'{ten}: giữ câu gốc, có lí do, 0 lượt AI', kq['trang_thai'] == 'giu_nguyen' and chu in ' '.join(kq['nhac']) and not r.hoi, kq)
kq, r = rut(tai_lieu('nghieng'), {**ai_cua('nghieng'), 'giu_nguyen': 'hình chỉ minh hoạ: ảnh chụp cái nêm'}, force=True)
check('AI báo hình không vẽ lại được: giữ câu gốc, nói lại lí do', kq['trang_thai'] == 'giu_nguyen' and 'minh hoạ' in ' '.join(kq['nhac']))
rut(tai_lieu('nghieng'), ai_cua('nghieng'), force=True)

print('H. Câu ghép có hình, có bảng dùng chung')
CHUNG = 'Một vật chuyển động thẳng có đồ thị vận tốc theo thời gian như hình vẽ.'
hc = tai_lieu('vt').sections[0].questions[0].images[0]


def nhom(**kw):
    return Document(title='Ghép', sections=[Section(type='tra_loi_ngan', questions=[
        Question(id='n1', number=5, group_id='g', shared_context='Sử dụng thông tin sau cho Câu 5 và Câu 6: ' + CHUNG, shared_images=[hc], text='Quãng đường vật đi được từ lúc xuất phát đến lúc dừng là bao nhiêu mét?', correct_answer='60'),
        Question(id='n2', number=6, group_id='g', text='Độ lớn gia tốc của vật trong giai đoạn cuối là bao nhiêu m/s²?', correct_answer='5', **kw)])])


goc_n = R.xet(nhom(), 'n1')[0]
vt = CA['vt']['ai']
AI_N = day_du(dict(ten='Hai câu chung đồ thị', bien=vt['bien'], suy_ra=vt['suy_ra'] + [suy('a', 'v/(t3-t2)', 'm/s²')], rang_buoc=vt['rang_buoc'], hinh=vt['hinh'],
                   cau=[dict(mau='{{s}}', loi_giai=vt['loi_giai']), dict(mau='{{a}}', loi_giai='$a = \\frac{{{v}}}{{{t3}} - {{t2}}} = {{a}}\\mathrm{m/s}^2$.')]), R.khuon_json('nhom', True, True))
kq, r = rut(nhom(), AI_N, AI_N)
check('hình dùng chung: một khuôn cho cả nhóm, đạt', kq['trang_thai'] == 'dat' and r.viec() == ['khuon', 'soi'] and r.hoi[0][5][0][0] == 'Hình của dữ liệu chung:' and 'Câu ghép: hình của dữ liệu chung' in r.hoi[0][0], (kq, goc_n))
ds = R.sinh_dot(kq['bam'], 0)['cau']
sai = []
for c in ds:
    m = c['images'][0]['mo_ta']
    t1, t2, t3 = [z['gt'] for z in m['truc'][0]['moc']]
    v = m['truc'][1]['moc'][0]['gt']
    if abs(dap_so(c['nhom'][0]) - v * (t3 + t2 - t1) / 2) > .01 or abs(dap_so(c['nhom'][1]) - v / (t3 - t2)) > .01:
        sai.append((m, [x['correct_answer'] for x in c['nhom']]))
check('cả hai câu tính theo đúng một hình mới', len(ds) == 4 and not sai and all(len(c['images']) == 1 and not any(x['images'] for x in c['nhom']) for c in ds), sai)
muc = [m for c in N_.sinh_nhieu(R.mo(db.get_khuon(kq['bam'])['khuon']), 2) for m in R.cac_muc(R.mo(db.get_khuon(kq['bam'])['khuon']), c)]
ak = R.anh_kiem(muc)
check('giải lại: hình chung chỉ gửi một lần cho các câu của nhóm', [a for a, _ in ak] == ['Hình của CÂU 1, CÂU 2:', 'Hình của CÂU 3, CÂU 4:'], [a for a, _ in ak])
x = copy.deepcopy(AI_N)
x['hinh'] = []
kq2, _ = rut(nhom(), x, x, force=True)
check('nhóm quên khai hình chung: trả lại, khuôn tốt trong kho còn nguyên', kq2['trang_thai'] == 'dat' and 'dữ liệu chung' in ' '.join(kq2['nhac']), kq2)
BC = 'Đo quãng đường rơi của một vật theo thời gian, kết quả như bảng:\n| t (s) | 1 | 2 | 3 |\n|---|---|---|---|\n| s (m) | 4,9 | 19,6 | 44,1 |'
DB = Document(title='Bảng', sections=[Section(type='tra_loi_ngan', questions=[
    Question(id='b1', number=1, group_id='b', shared_context='Dùng dữ liệu sau cho Câu 1 và Câu 2: ' + BC, text='Quãng đường vật rơi trong giây thứ hai là bao nhiêu mét?', correct_answer='14,7'),
    Question(id='b2', number=2, group_id='b', text='Quãng đường vật rơi trong giây thứ ba là bao nhiêu mét?', correct_answer='24,5')])])
AI_B = day_du(dict(ten='Bảng rơi tự do', hang_so=[], bien=[bien('g', 9.8, 'm/s²', [1.6, 3.7, 8.9, 9.8]), bien('dt', 1, 's', [.5, 1, 1.5, 2])],
                   suy_ra=[suy('t2', '2*dt', 's'), suy('t3', '3*dt', 's'), suy('s1', 'g*dt**2/2', 'm'), suy('s2', '4*s1', 'm'), suy('s3', '9*s1', 'm'), suy('a', 's2-s1', 'm'), suy('b', 's3-s2', 'm')],
                   thay=thay(('| t (s) | 1 | 2 | 3 |', '| t (s) | {{dt}} | {{t2}} | {{t3}} |'), ('| s (m) | 4,9 | 19,6 | 44,1 |', '| s (m) | {{s1}} | {{s2}} | {{s3}} |')),
                   cau=[dict(mau='{{a}}', loi_giai='${{s2}} - {{s1}} = {{a}}\\mathrm{m}$.'), dict(mau='{{b}}', loi_giai='${{s3}} - {{s2}} = {{b}}\\mathrm{m}$.')]), R.khuon_json('nhom', False, True))
kq, r = rut(DB, AI_B, AI_B)
ds = R.sinh_dot(kq['bam'], 0)['cau'] if kq['trang_thai'] == 'dat' else []
check('bảng dùng chung: cả bảng và hai câu đổi theo một bộ số', ds and r.viec() == ['khuon'] and all(abs(dap_so(c['nhom'][0]) - (lambda o: o[1] - o[0])([float(x.replace(',', '.')) for x in c['chung'].split('\n')[-1].split('|')[2:5]])) < .011 for c in ds), kq)

print('H2. Những lỗi người soi mã độc lập tìm ra')
from core import ve_do_thi as VD, ve_bo_tri as BT  # noqa: E402


def dt0(*a, **k):
    return {'loai': 'do_thi', 'truc': [a[0], a[1]], 'duong': k['duong'], 'diem': [dict(zip(('ten', 'x', 'y', 'giong'), (*z, True)[:4])) for z in k.get('diem', [])]}


nhiet = dt0(truc('V', 'lít', [2, 4]), truc('p', 'atm', [4, 2]), duong=[{'kieu': 'hypebol', 'k': 8, 'tu': 1.5, 'den': 8, 'nhan': 'T_1'}, {'kieu': 'hypebol', 'k': 10, 'tu': 1.875, 'den': 8, 'nhan': 'T_2'}])
kv = VD._Khung(nhiet)
gv = VD._dung(nhiet, kv)
gv._xep()
xa = {t: [VD._cach(ds, (r[0] + r[2]) / 2 / kv.kx, (r[1] + r[3]) / 2 / kv.ky, kv) for ds in kv.duong] for t, r in gv.dat if t in ('T_1', 'T_2')}
check('tên đường nằm cạnh đúng đường của nó (hai đẳng nhiệt)', xa['T_1'][0] < xa['T_1'][1] and xa['T_2'][1] < xa['T_2'][0] and not VD.xau(nhiet), xa)
vt = dt0(truc('T', 'K', [300, 450]), truc('V', 'lít', [2, 3]), duong=[{'kieu': 'gay', 'diem': [[300, 2], [450, 3]]}], diem=[('A', 300, 2), ('B', 450, 3)])
check('đề ghi "đồ thị V – T", "điểm O" không bị hiểu là thiếu điểm; thiếu điểm C thì vẫn bắt', not V.kiem(vt, 'Đồ thị V – T, từ trạng thái A sang trạng thái B, kéo dài qua điểm O. Cho đồ thị V – T') and V.kiem(vt, 'sang trạng thái C'))
lau = dt0(truc('t', 'μs', [1]), truc('q', 'μC', [2]), duong=[{'kieu': 'sin', 'A': 2, 'T': 2, 'pha': 0, 'tu': 0, 'den': 3e6}])
check('miền vẽ sai đơn vị (1,5 triệu chu kì) bị chặn ngay, không treo máy', 'chu kì' in ' '.join(V.kiem(lau)))
check('nhãn có căn, phân số in gọn trên một dòng, sai giá trị thì bắt', VD._chu(r'-4\frac{\sqrt{3}}{2}') == '−4√3/2' and VD._chu(r'\dfrac{1}{3}') == '1/3' and abs(VD.gia_tri_nhan(r'\frac{4\sqrt{3}}{2}') - 3.4641) < 1e-3)
check('đơn vị kiểu LaTeX in thành chữ thường', [VD._chu_dv(x) for x in ('m/s^2', 'cm^{2}', r'$\mathrm{m/s^2}$', '10^{-3} cm^{-3}', '10^5 Pa')] == ['m/s²', 'cm²', 'm/s²', '10⁻³ cm⁻³', '10⁵ Pa'])
ngan = dt0(truc('t', 's', [1, 2]), truc('x', 'cm', [10, -10]), duong=[{'kieu': 'sin', 'A': 10, 'T': 2, 'pha': -1.5708, 'tu': 0, 'den': .8}])
check('đường dừng trước vạch chia thì bỏ bộ số ấy; vẽ đủ thì được', 'nằm ngoài đường' in V.xau(ngan) and not V.xau({**ngan, 'duong': [{**ngan['duong'][0], 'den': 2.4}]}), V.xau(ngan))
hai = dt0(truc('t', 's', [2, 4]), truc('v', 'm/s', [6, 12]), duong=[{'kieu': 'gay', 'diem': [[0, 0], [4, 12], [8, 12]], 'nhan': '(1)'}, {'kieu': 'gay', 'diem': [[0, 0], [2, 6], [8, 6]], 'nhan': '(2)'}])
try:
    VD_LOI = '' if V.ve(hai, os.path.join(TMP, 'images', 'thu_hai_xe.png')) else 'x'
except V.MoTaSai as e:
    VD_LOI = str(e)
check('hai đường trùng nhau đoạn đầu (hai xe cùng xuất phát) vẽ và đọc ngược được', not VD_LOI, VD_LOI)
nen = {'loai': 'bo_tri', 'diem': [P('A', 0, 1), P('C', 0, 0), P('D', 1.732, 0), dict(P('M', .866, .5, 'hop', 'm'), goc=30)], 'khoi': [['A', 'C', 'D']]}
check('khối trên mặt nghiêng dốc xuống bên phải tự nằm ngoài nêm, đúng góc −30°', abs((BT._BoTri(nen).mat['M'] + 30 + 180) % 360 - 180) < .1, BT._BoTri(nen).mat)
san = {'loai': 'bo_tri', 'diem': [P('A', 0, 0), P('C', 2, 0), P('M', 1, 0, 'hop', 'm')], 'net': [N('A', 'C', 'gia')]}
check('sàn khai chiều nào thì gạch chéo cũng ở phía không có vật', all(BT._phia_co_vat(b, b.net[0])[1] > b.Q['M'][1] for b in (BT._BoTri(san), BT._BoTri({**san, 'net': [N('C', 'A', 'gia')]}))))
check('nhãn kí hiệu không bị coi là số đo thiếu đơn vị', all(BT._doc(x)[0] is None for x in ('l/2', 'λ/2', '5λ', 'a√2', 'R/2', 'Đ1', '2α', 'α1')) and BT._doc('60^0') == (60.0, '°') and BT._doc(r'3\,\mathrm{cm}') == (3.0, 'cm'))
check('lực ghi 2 kN khớp độ lớn 2000 N, ghi sai thì bắt', not V.kiem({'loai': 'bo_tri', 'diem': [P('O', 0, 0)], 'luc': [{'tai': 'O', 'ten': 'F', 'do_lon': 2000, 'huong': 0, 'nhan': '2 kN'}]}) and V.kiem({'loai': 'bo_tri', 'diem': [P('O', 0, 0)], 'luc': [{'tai': 'O', 'ten': 'F', 'do_lon': 3000, 'huong': 0, 'nhan': '2 kN'}]}))
moc = lambda *ds: {'loai': 'bo_tri', 'diem': [P('a', -60, 0), P('e', 70, 0)] + [P(f'm{i}', x, 0, 'moc', n) for i, (x, n) in enumerate(ds)], 'net': [N('a', 'e', 'truc', 'x (m)')]}  # noqa: E731
check('vạch trên trục toạ độ: O là số 0, số phải tăng theo mũi tên', not V.kiem(moc((-50, '-10'), (0, 'O'), (50, '10'))) and V.kiem(moc((-50, '-10'), (0, 'O'), (50, '20'))) and V.kiem(moc((0, '0'), (-20, '20'))))
mAB = {'loai': 'mach', 'mach': 'R1 nt R2', 'nguon': 'U = 12 V', 'hai_dau': [], 'linh_kien': [{'ten': 'R1', 'kieu': 'tro', 'nhan': 'R_1'}, {'ten': 'R2', 'kieu': 'den', 'nhan': 'Đ1'}]}
check('đề nhắc hai điểm A, B thì mạch phải có tên hai điểm ấy', V.kiem(mAB, 'hiệu điện thế giữa hai điểm A và B') and not V.kiem({**mAB, 'hai_dau': ['A', 'B']}, 'hiệu điện thế giữa hai điểm A và B'))

x = ai_cua('vt')
dg(x)['diem'] = day_du([dict(ten='M', x='t1', y='v', nhan='M (2 s; 10 m/s)')], R.H.HINH_JSON['items']['properties']['diem'])
try:
    R.lap_khuon(x, GOC['vt'], 'ma')
    loi = ''
except T.LoiKhuon as e:
    loi = str(e)
check('tên điểm, tên đường còn số của đề gốc thì trả lại', 'số nằm cứng' in loi, loi)
x = ai_cua('sin')
for z in dg(x)['duong'][0]['ts']:
    if z['ten'] == 'den':
        z['bt'] = '0.8'
kh = R.lap_khuon(x, GOC['sin'], 'ma')[0]
check('miền vẽ gõ cứng: câu nào vạch chia nằm ngoài đường thì không dùng', all(not V.xau(m) for c in R.sinh_nhieu(R.mo(kh), 8) for m in c['cho_ve']['images']))
check('số đo: đếm đúng số chữ số sau dấu phẩy ở mọi cách viết', [R._so_le(z) for z in ('2,01', '2.10', '1,02.10^{-3}', '15')] == [2, 2, 5, 0])

CA['roi'] = dict(
    loai='tra_loi_ngan', da='0,39', hinh=None, de='Bảng ghi quãng đường rơi tự do của một vật theo thời gian:\n| t (s) | 0,1 | 0,2 | 0,3 |\n|---|---|---|---|\n| s (m) | 0,05 | 0,20 | 0,44 |\nTính từ các số trong bảng, vật rơi được bao nhiêu mét từ lần đo thứ nhất đến lần đo thứ ba (làm tròn đến hàng phần trăm)?',
    ai=dict(ten='Bảng rơi tự do làm tròn', hang_so=[], bien=[bien('g', 9.8, 'm/s²', [1.6, 3.7, 8.9, 9.8]), bien('dt', .1, 's', [.1, .2, .3, .4])], suy_ra=[suy('t2', '2*dt', 's'), suy('t3', '3*dt', 's'), suy('s1', 'g*dt**2/2', 'm'), suy('s2', '4*g*dt**2/2', 'm'), suy('s3', '9*g*dt**2/2', 'm'), suy('d', 's3-s1', 'm')],
            thay=thay(('| t (s) | 0,1 | 0,2 | 0,3 |', '| t (s) | {{dt}} | {{t2}} | {{t3}} |'), ('| s (m) | 0,05 | 0,20 | 0,44 |', '| s (m) | {{s1}} | {{s2}} | {{s3}} |')), mau='{{d:.2}}', loi_giai='$s = {{s3}} - {{s1}} = {{d:.2}}\\mathrm{m}$.'))
GOC['roi'], _, vi_ = R.xet(tai_lieu('roi'), 'q_roi')
kh, _ = R.lap_khuon(ai_cua('roi'), GOC['roi'], 'ma')
kq = R.thu(kh, GOC['roi'])
dung = []
for c in R.sinh_nhieu(R.mo(kh), 6):
    hang = [z for z in c['text'].split('\n') if z.startswith('| s')][0]
    so = [float(z.replace(',', '.')) for z in re.findall(r'\d+(?:,\d+)?', hang)]
    dung.append((hang, c['dap_an'], abs(so[2] - so[0] - float(c['dap_an'].replace(',', '.'))) < 1e-9))
check('ô bảng là đại lượng đã làm tròn: đáp án tính đúng từ số in trong bảng', kq['trang_thai'] == 'dat' and all(x[2] for x in dung) and all(len(z) == 2 for x in dung for z in re.findall(r',(\d+)', x[0])), (kq['loi'], dung))
CA.pop('roi')
x = ai_cua('bang')
next(z for z in x['suy_ra'] if z['ten'] == 'Tb')['bt'] = 'T0*1.0'
x['loi_giai'] = 'Lấy trung bình cộng ba lần đo: $\\overline{T} = {{Tb:.2}}\\mathrm{s}$.'
g_lt = {**GOC['bang'], 'correct_answer': '2,01'}
loi = R.thu(R.lap_khuon(x, g_lt, 'ma')[0], g_lt)['loi']
check('đáp án lấy giá trị lí tưởng thay cho các số đo trong bảng thì trả lại', any('số đo' in z for z in loi), loi)

CA['mach2'] = {**CA['mach'], 'de': CA['mach']['de'].replace('Cho mạch điện', 'Xét mạch điện'), 'ai': {**CA['mach']['ai'], 'ten': 'Mạch thứ hai'}}
d = tai_lieu('mach2')
bam2 = R.bam_cau(R.xet(d, 'q_mach2')[0])
viec = []
for hong in (RuntimeError('hết lượt'), R.Dung()):
    r = Duong(ai_cua('mach2'))
    that_goi = r.call

    def goi(p, r=r, hong=hong, that_goi=that_goi):
        if p[4] == 'soi':
            raise hong
        return that_goi(p)
    r.call = goi
    try:
        list(R.rut(d, 'q_mach2', route=r))
    except (RuntimeError, R.Dung):
        pass
    viec += r.viec()
x2 = DT.xem(d)
kq, r = rut(d)
check('lượt soi hỏng hoặc Thầy bấm Dừng: khuôn đã trả tiền còn nguyên, lần sau chỉ soi', viec == ['khuon'] and kq['trang_thai'] == 'dat' and r.viec() == ['soi'] and x2['khuon_moi'] == 0 and x2['muc'][0]['tt'] == 'moi' and 0 < x2['usd'] < .1, (viec, kq['loi'], r.viec(), x2))
CA.pop('mach2')

d = tai_lieu('vt')
d.sections[0].questions.append(Question(id='q_dua', number=2, text='Dựa vào đồ thị trên, độ lớn gia tốc của vật trong giai đoạn cuối là bao nhiêu m/s²?', correct_answer='5'))
m = DT.cac_muc(d)
d.sections[0].questions[1].text = 'Một vật rơi tự do từ độ cao 45 m. Lấy g = 10 m/s². Thời gian rơi là bao nhiêu giây?'
check('câu không có hình mà đọc "đồ thị trên": giữ cả hai câu, nói rõ lí do; câu không dính thì đổi bình thường', all(u['goc'] is None for u in m) and 'dùng số liệu' in m[0]['vi'] and all(u['goc'] for u in DT.cac_muc(d)), [(u['ten'], u['vi']) for u in m])

xe = {**CA['vt'], 'hinh': hai, 'de': 'Đồ thị vận tốc của hai xe cùng xuất phát như hình vẽ. Sau 8 s, xe (1) đi xa hơn xe (2) bao nhiêu mét?', 'da': '30',
      'ai': dict(ten='Hai xe', bien=[bien('v1', 12, 'm/s', [8, 10, 12, 16, 20]), bien('t1', 4, 's', [1, 2, 4]), bien('v2', 6, 'm/s', [4, 5, 6, 8]), bien('t2', 2, 's', [2, 3, 4]), bien('t3', 8, 's', [8, 10, 12])], suy_ra=[suy('d', 'v1*(t3-t1/2)-v2*(t3-t2/2)', 'm')], rang_buoc=['v1>v2'],
                 thay=thay(('Sau 8 s', 'Sau {{t3}} s')), mau='{{d}}', loi_giai='Hiệu hai diện tích: $d = {{d}}\\mathrm{m}$.', hinh=[dt(('t', 's', ['t2', 't1']), ('v', 'm/s', ['v2', 'v1']), ('gay', [('0', '0'), ('t1', 'v1'), ('t3', 'v1')], {'nhan': '(1)'}), ('gay', [('0', '0'), ('t2', 'v2'), ('t3', 'v2')], {'nhan': '(2)'}))])}
CA['xe'] = xe
kq, r = rut(tai_lieu('xe'), ai_cua('xe'), ai_cua('xe'))
hong = []
for i in range(5):
    try:
        R.sinh_dot(kq['bam'], i)
    except T.LoiKhuon as e:
        hong.append((i, str(e)))
check('bộ số vẽ không được thì bỏ, không làm hỏng cả đợt câu (hai xe, 5 đợt)', kq['trang_thai'] == 'dat' and not hong, (kq['loi'], hong))
CA.pop('xe')

d = nhom()
d.sections[0].questions[0].shared_context = 'Sử dụng đồ thị sau để trả lời Câu 5 và Câu 6:'
g2, _, vi = R.xet(d, 'n1')
kq, r = rut(d, AI_N, AI_N)
ds = R.sinh_dot(kq['bam'], 0)['cau'] if kq['trang_thai'] == 'dat' else []
check('câu ghép chỉ có lời dẫn và hình dùng chung vẫn đổi được', bool(g2) and g2['chung'] == '' and kq['trang_thai'] == 'dat' and len(ds) == 4 and all(c['images'] and not c['chung'] for c in ds), (vi, kq['loi']))
x = copy.deepcopy(AI_N)
x['hinh'][0]['truc'][1]['moc'][0]['chu'] = '10'
kq, r = rut(nhom(), x, x, force=True)
check('câu ghép: nhãn vạch chia gõ cứng số cũ bị bắt ngay lúc thử', 'vạch ghi "10"' in ' '.join(kq['loi'] + kq['nhac']), kq)

x = ai_cua('pv')
dg(x)['truc'][1]['dv'] = '10^5 Pa'
for z in x['bien']:
    if z['ten'] == 'p1':
        z.update(goc='405.3', don_vi='kPa', gia_tri=['200', '300', '405.3', '500'])
try:
    R.H._Dich(type('L', (), {'dv': {'p1': 'kPa', 'V1': 'lít', 'V2': 'lít'}, '_o_chu': lambda self, s, n: s, 'd': {'giu_so': {}, 'hang_so': {}}})(), R.mo(db.get_khuon(KQ['pv']['bam'])['khuon']), '').do_thi(dg(x))
    loi = ''
except T.LoiKhuon as e:
    loi = str(e)
check('trục ghi "10^5 Pa" với biến khai kPa không bị từ chối oan', not loi, loi)
hai_hinh = [dt0(truc('t', 's', [4]), truc('v', 'm/s', [8]), duong=[{'kieu': 'gay', 'diem': [[0, 0], [4, 8]], 'nhan': n}]) for n in ('(1)', '(2)')]
de2 = 'Hình thứ nhất: đường (1) là xe thứ nhất; hình thứ hai: đường (2) là xe thứ hai.'
check('câu có hai hình: đường (1), (2) mỗi hình một đường không bị coi là thiếu', not T.thu_hinh({'images': hai_hinh}, de2) and T.thu_hinh({'images': hai_hinh}, de2 + ' Xét đường (3).'))
check('AI soi trả "Không có khác biệt" không phải là một điểm khác', all(H.khong_khac(z) for z in ('Không có khác biệt', 'Không thấy điểm khác biệt nào.', 'Hai hình giống nhau')) and not H.khong_khac('Không có nhãn A trên hình vẽ lại'))
mu = [{'loai': 'do_thi', 'duong': [{'kieu': 'mu', 'ts': [{'ten': 'T', 'bt': 'T'}]}]}]
kb = T.Khuon({'ma': 'x', 'kieu': 'tra_loi_ngan', 'hang_so': {}, 'bien': [{'ten': 'T', 'goc': 8, 'don_vi': 'ngày', 'gia_tri': [4, 6, 8]}, {'ten': 'm', 'goc': 16, 'don_vi': 'g', 'gia_tri': [8, 16, 32]}], 'suy_ra': [{'ten': 'c', 'bt': 'm/4', 'don_vi': 'g'}], 'rang_buoc': [], 'thuc_te': [], 'giu_so': {}, 'de': 'Còn {{m}} g', 'dap_an': '{{c}}', 'loi_giai': 'x'})
check('chu kì bán rã đọc trên đồ thị của một đồng vị có tên cũng là sự thật', R.cac_su_that(kb, H.doan_ban_ra(mu, 'Đồ thị khối lượng của iodine $^{131}_{53}\\mathrm{I}$ theo thời gian như hình vẽ.')) and R.cac_su_that(kb, H.doan_ban_ra(mu, 'Đồ thị khối lượng của một chất phóng xạ theo thời gian như hình vẽ.')) == [])

th = EX._split_md_tables
check('trị tuyệt đối không bị coi là bảng; bảng có |q| trong ô vẫn đủ cột; bảng dài cắt thành nhiều ảnh', [k for k, _ in th('|q1| = |q2|\n|F1 - F2| ≤ F ≤ |F1 + F2|')] == ['text'] and th('| Đại lượng | $|q_1|$ |\n|---|---|\n| Giá trị | 2 |')[0][1][0] == ['Đại lượng', '$|q_1|$'] and [k for k, _ in th('| q | + | - |\n| F | 1 | 2 |')] == ['table'] and [len(v) for _, v in th('| t | x |\n' + '\n'.join(f'| {i} | {i} |' for i in range(40)))] == [22, 20])

vong = {'loai': 'bo_tri', 'diem': [{'ten': f'C{i}', 'x': str(round(.3 * math.cos(math.pi * i / 6), 4)), 'y': str(round(.3 * math.sin(math.pi * i / 6), 4)), 'kieu': 'rong', 'nhan': ''} for i in range(12)], 'net': [{'tu': f'C{i}', 'den': f'C{(i + 1) % 12}', 'kieu': 'doan', 'nhan': ''} for i in range(12)]}
kmo = R.mo(db.get_khuon(KQ['mach']['bam'])['khuon'])
Lg = type('L', (), {'dv': {}, '_o_chu': lambda self, s, n: s, 'd': {'giu_so': {}, 'hang_so': {}}})()
try:
    H._Dich(Lg, kmo, '').bo_tri(vong)
    loi = ''
except T.LoiKhuon as e:
    loi = str(e)
sao = {**vong, 'net': vong['net'][:5]}
kv = {'loai': 'bo_tri', 'diem': [pt('B', '1', '1', 'ra', 'B'), pt('u', '1.2', '1.5'), pt('w', '2', '1.5'), pt('g', '0', '0'), pt('h', '4', '0')], 'net': [N('u', 'w', 'truc'), N('g', 'h')]}
try:
    lv = H._Dich(Lg, kmo, '').bo_tri(kv) and ''
except T.LoiKhuon as e:
    lv = str(e)
kv['diem'][0]['nhan'] = '\\vec{B}'
check('mũi tên trơ cạnh kí hiệu ⊙ B (dấu vectơ bị vẽ rời): trả lại; nhãn đã có dấu vectơ thì thôi', 'dấu vectơ' in lv and bool(H._Dich(Lg, kmo, '').bo_tri(kv)), lv)
check('vòng tròn ghép từ 12 đoạn thẳng thì trả lại, năm đoạn rời thì không', 'vòng tròn' in loi and bool(H._Dich(Lg, kmo, '').bo_tri(sao)), loi)

print('I. Cả đề rồi xuất file')
IMG = os.path.join(TMP, 'images')
import core.azota_export as AZ  # noqa: E402
EX.IMG_DIR = AZ.IMG_DIR = IMG
cau = []
for i, ten in enumerate(('sin', 'mach')):
    q = tai_lieu(ten).sections[0].questions[0]
    q.number = i + 1
    cau.append(q)
hinh_pa = Question(id='pa', number=3, text='Đồ thị nào ứng với chu kì 0,4 s?', options=['A.', 'B.', 'C.', 'D.'], option_images=[[hg]] * 4, correct_answer='A', ai_solution='=> Chọn A.')
nh = nhom().sections[0].questions
DE = Document(title='Đề thử', grade=11, sections=[Section(type='trac_nghiem_lua_chon', label='PHẦN I', questions=cau + [hinh_pa]), Section(type='dung_sai', label='PHẦN II', questions=tai_lieu('ds').sections[0].questions),
                                                 Section(type='tra_loi_ngan', label='PHẦN III', questions=[tai_lieu(t).sections[0].questions[0] for t in ('pv', 'nghieng', 'bang')] + nh)])
for i, q in enumerate(DE.sections[2].questions, 1):
    q.number = i
DE.sections[2].questions[3].shared_context = 'Sử dụng thông tin sau cho Câu 4 và Câu 5: ' + CHUNG


class May:
    """AI giả cho cả đề: mọi khuôn đã có trong kho, chỉ còn giải lại; trả đúng đáp án bằng cách tính từ hình gửi kèm."""
    notices = []

    def __init__(self):
        self.hoi = []

    def call(self, p):
        self.hoi.append(p)
        ds = [c for m in MUC for c in m]
        ra = []
        for n, m in enumerate(MUC_HOI.pop(0), 1):
            c, k = m.c, m.k
            o = [{'bt': '', 'gt': k.hien(t, m.env, d) if t in k.chu else repr(m.env[t] / T.DON_VI[k.dv[t]])} for t, d in R._o_dap_an(k)]
            ra.append({'so': n, 'giai': '', 'o': o, 'chon': c['correct_answer'] if c['options'] or c['sub_items'] else '', 'nghi_van': ''})
        return json.dumps({'cau': ra}, ensure_ascii=False)

    def used(self):
        return 'AI giả'


MUC, MUC_HOI = [], []
de_kiem = R.de_kiem


def ghi_muc(muc):
    MUC_HOI.append(muc)
    return de_kiem(muc)


R.de_kiem = ghi_muc
xem = DT.xem(DE)
check('xem trước: câu có hình, có bảng tính là đổi được; bốn phương án là hình thì giữ', {x['uid']: x['tt'] for x in xem['muc']} == {'q_sin': 'co', 'q_mach': 'co', 'pa': 'giu', 'q_ds': 'co', 'q_pv': 'co', 'q_nghieng': 'co', 'q_bang': 'co', 'n1': 'co'} and xem['khuon_moi'] == 0, xem)
may = May()
ev = {}
for e in DT.chay(DE, None, route=may):
    if e['type'] == 'cau':
        ev.setdefault(e['uid'], {}).update(e)
R.de_kiem = de_kiem
khop = {a: (x.get('kiem') or (x.get('cau') or {}).get('kiem') or {}).get('kq') for a, x in ev.items() if x['tt'] != 'giu'}
check('chạy cả đề: bảy mục đổi số đều khớp khi giải lại', len(khop) == 7 and set(khop.values()) == {'khop'}, (khop, {a: x.get('li_do') for a, x in ev.items()}))
kq = DT.lap_de(DE, {a: {'bam': x['bam'], 'hat_giong': x['cau']['nguon_goc']['hat_giong'], 'khuon': x['cau']['nguon_goc']['khuon']} for a, x in ev.items() if x['tt'] != 'giu'})
D2 = Document.from_dict(json.loads(json.dumps(kq['document'], ensure_ascii=False)))
qs = [q for s in D2.sections for q in s.questions]
cu = {im.filename for s in DE.sections for q in s.questions for im in [*q.images, *q.shared_images]}
moi = {im.filename for q in qs if (q.nguon_goc or {}).get('bam') for im in [*q.images, *q.shared_images, *(i for x in q.option_images for i in x)]}
check('Đề 2: tám câu đổi số, mọi hình của chúng là hình mới, không hình nào của đề gốc', kq['doi'] == 8 and len(moi) == 6 and not moi & cu and all(f.startswith('ve_') for f in moi), (kq['doi'], moi, kq['bo']))
check('Đề 2: hình dùng chung nằm ở câu đầu nhóm; câu giữ nguyên còn đủ bốn hình phương án và có lí do', [len(q.shared_images) for q in qs if q.group_id] == [1, 0] and any('mỗi phương án' in (q.nguon_goc or {}).get('giu_nguyen', '') and all(q.option_images) for q in qs))
check('đề gốc không bị sửa', all(q.nguon_goc is None for s in DE.sections for q in s.questions) and DE.sections[0].questions[0].images[0].filename == 'p1_sin.png')
from docx import Document as Docx  # noqa: E402
import soat_word  # noqa: E402
ra = {}
for ten, f in (('hs', lambda p: EX.export_word(D2, p, False, {})), ('da', lambda p: EX.export_word(D2, p, True, {})), ('azota', lambda p: AZ.export_azota(D2, p, 'Đề 2'))):
    p = os.path.join(TMP, ten + '.docx')
    f(p)
    ra[ten] = Docx(p)
    check(f'xuất {ten}: soat_word sạch', soat_word.soat(p) == 0)
so_hinh = {t: len(d.inline_shapes) for t, d in ra.items()}
check('Word: đủ 6 hình mới + 4 hình phương án + 1 bảng số liệu ở cả ba bản', so_hinh['hs'] == so_hinh['da'] == 11 and so_hinh['azota'] >= 11, so_hinh)
that = sorted(round(im.width / 300 * 2.54, 1) for q in qs for im in [*q.images, *q.shared_images] if im.mo_ta)
for t in ra:
    rong = [round(s.width.cm, 1) for s in ra[t].inline_shapes]
    check(f'{t}: hình app vẽ in đúng cỡ thật (không phóng to, không bóp), 4–13 cm', all(3.5 <= w <= 13 for w in that) and all(any(abs(w - r) < .15 or t == 'azota' and r < w for r in rong) for w in that), (that, rong))
EX.export_pdf(D2, os.path.join(TMP, 'd.pdf'), True, {})
import fitz  # noqa: E402
with fitz.open(os.path.join(TMP, 'd.pdf')) as pdf:
    n_anh = sum(len(t.get_images()) for t in pdf)
    chu = ''.join(t.get_text() for t in pdf)
check('PDF: đủ hình, không lộ LaTeX hay ô trống', n_anh >= 11 and not re.search(r'\{\{|\\frac|\\mathrm|\|', chu), (n_anh, re.findall(r'.*\|.*', chu)))
if '--giu' in sys.argv:
    print('File ở', TMP)
print(f'\n{DAT}/{DAT + HONG} đạt')
sys.exit(HONG > 0)
