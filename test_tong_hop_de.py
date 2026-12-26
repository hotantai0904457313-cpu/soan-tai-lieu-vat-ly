# -*- coding: utf-8 -*-
"""Bộ test offline của skill tong-hop-de-on (GĐ 5): đọc PDF, kho câu, lọc trùng, ma trận, duyệt mức, kiểm lời giải, dựng Word.

    python test_tong_hop_de.py
Không gọi AI. Mọi file thử nằm trong thư mục tạm; PDF trong data/uploads/originals chỉ đọc.
"""
import contextlib
import copy
import io
import json
import os
import re
import shutil
import sys
import tempfile

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
APP = os.path.dirname(os.path.abspath(__file__))
SC = os.path.join(APP, 'skill', 'tong-hop-de-on', 'scripts')
MAU = os.path.join(APP, 'docs', 'mau-tai-lieu', 'mau-de-on', 'viec')
sys.path[:0] = [SC, APP]

import th_chung as C
import th_doc as D
import th_kho as KH
import th_loc as L
import th_chon as K
import th_xuat as X

ok = fail = 0


def check(ten, dk, them=''):
    global ok, fail
    if dk:
        ok += 1
        print('  PASS ' + ten)
    else:
        fail += 1
        print(f'  FAIL {ten}  {them}')


def im(f, *a):
    """Chạy lệnh của script, gom chữ in ra → (mã thoát, chữ)."""
    b = io.StringIO()
    with contextlib.redirect_stdout(b), contextlib.redirect_stderr(b):
        try:
            ma = f(list(a))
        except SystemExit as e:
            ma = e.code if isinstance(e.code, int) else 1
            b.write(str(e.code))
    return ma, b.getvalue()


TMP = tempfile.mkdtemp(prefix='tmp')
PA = ['A. 10 cm.', 'B. 20 cm.', 'C. 5 cm.', 'D. 40 cm.']


def q(i, de, pa=None, loai='trac_nghiem', **k):
    c = {'id': i, 'nguon': i.split('-')[0], 'phan': 'I', 'so': int(i.split('-')[-1]), 'trang': 1, 'loai': loai, 'de': de}
    if loai == 'trac_nghiem':
        c['phuong_an'] = pa or list(PA)
    if loai == 'dung_sai':
        c['y'] = pa
    c.update(k)
    return c


def cap(a, b, viec=TMP, qd=None):
    """Kết luận của máy cho một cặp câu: trung | dang | nghi | ''."""
    a, b = dict(a, id='N1-I-01', nguon='N1'), dict(b, id='N2-I-01', nguon='N2')
    r = L.loc([a, b], viec, qd or {})
    return 'trung' if r['trung'] else 'nghi' if r['nghi'] else 'dang' if r['dang'] else ''


try:
    print('A. LỌC TRÙNG')
    de = 'Một vật dao động điều hoà với phương trình $x = 10\\cos(2\\pi t + \\frac{\\pi}{3})$ cm. Biên độ dao động của vật là'
    g = q('N1-I-01', de)
    check('y hệt → trùng', cap(g, q('N2-I-01', de)) == 'trung')
    check('đảo phương án vẫn trùng', cap(g, q('N2-I-01', de, ['A. 40 cm.', 'B. 5 cm.', 'C. 10 cm.', 'D. 20 cm.'])) == 'trung')
    check('khác cách gõ công thức, dấu thanh, nhãn nguồn → vẫn trùng',
          cap(g, q('N2-I-01', '[IP] Một vật dao động điều hòa với phương trình x = 10cos(2πt + π/3) (cm). Biên độ dao động của vật là:')) == 'trung')
    check('thêm bớt từ vô hại → vẫn trùng',
          cap(g, q('N2-I-01', de.replace('Một vật', 'Một chất điểm').replace(' của vật là', ' bằng'))) == 'trung')
    for cu, moi in (('Biên độ', 'Chu kì'), ('Biên độ', 'Tần số góc'), ('Biên độ', 'Pha ban đầu')):
        check(f'mở đầu giống hệt, hỏi "{moi}" thay "{cu}" → không trùng', cap(g, q('N2-I-01', de.replace(cu, moi))) != 'trung')
    y1 = q('N1-I-01', 'Trong dao động điều hoà, vận tốc biến đổi', ['A. cùng pha với li độ.', 'B. ngược pha với li độ.', 'C. sớm pha π/2 so với li độ.', 'D. trễ pha π/2 so với li độ.'])
    y2 = dict(y1, de='Trong dao động điều hoà, gia tốc biến đổi')
    check('vận tốc ↔ gia tốc, phương án như nhau → không trùng, chỉ nêu nghi', cap(y1, y2) == 'nghi')
    s1 = q('N1-I-01', 'Phát biểu nào sau đây về dao động điều hoà là đúng?')
    check('đúng ↔ sai → không trùng', cap(s1, dict(s1, de=s1['de'].replace('đúng', 'sai'))) != 'trung')
    check('có "không" ↔ không có → không trùng', cap(s1, dict(s1, de='Phát biểu nào sau đây về dao động điều hoà là không đúng?')) != 'trung')
    check('chỉ khác số liệu → cùng dạng, không bỏ', cap(g, q('N2-I-01', de.replace('10', '8'))) == 'dang')
    hx = q('N1-I-01', 'Con lắc có biên độ 5 cm, tần số góc 4 rad/s. Tìm tốc độ cực đại.')
    hn = q('N2-I-01', 'Con lắc có tốc độ cực đại 5 cm/s, tần số góc 4 rad/s. Tìm biên độ.')
    check('hỏi xuôi ↔ hỏi ngược → không trùng, không cùng dạng', cap(hx, hn) not in ('trung', 'dang'), cap(hx, hn))
    ch = q('N1-I-01', 'Phát biểu nào sau đây đúng?', ['A. Chu kì là thời gian một dao động.', 'B. Tần số đo bằng giây.', 'C. Li độ luôn dương.', 'D. Biên độ thay đổi.'])
    check('lời dẫn chung chung, phương án khác hẳn → không liên quan',
          cap(ch, dict(ch, phuong_an=['A. Lực kéo về hướng ra biên.', 'B. Gia tốc cùng pha li độ.', 'C. Cơ năng bảo toàn.', 'D. Động năng âm.'])) == '')
    check('cùng câu hỏi, phương án khác → nghi, giữ cả hai',
          cap(g, dict(g, phuong_an=['A. 12 dm.', 'B. 13 dm.', 'C. 14 dm.', 'D. 15 dm.'])) == 'nghi')
    ds = ['a) Biên độ của vật là 6 cm.', 'b) Chu kì của vật là 2 s.', 'c) Tốc độ cực đại là 5 cm/s.', 'd) Pha ban đầu bằng 0.']
    dl = 'Chọn đúng sai cho các mệnh đề sau:'
    check('đúng–sai cùng ý, đảo thứ tự ý → trùng',
          cap(q('N1-I-01', dl, ds, 'dung_sai'), q('N2-I-01', dl, [ds[2], ds[0], ds[3], ds[1]], 'dung_sai')) == 'trung')
    check('đúng–sai cùng lời dẫn, ý khác hẳn → không liên quan',
          cap(q('N1-I-01', dl, ds, 'dung_sai'), q('N2-I-01', dl, ['a) Cơ năng bảo toàn.', 'b) Lực kéo về đổi chiều.', 'c) Động năng cực đại ở biên.', 'd) Thế năng luôn âm.'], 'dung_sai')) == '')
    check('đúng–sai cùng khuôn, khác số → cùng dạng',
          cap(q('N1-I-01', 'Vật dao động với phương trình $x = 6\\cos(\\pi t)$ cm.', ds, 'dung_sai'),
              q('N2-I-01', 'Vật dao động với phương trình $x = 9\\cos(4\\pi t)$ cm.', [t.replace('6', '9').replace('2 s', '0,5 s').replace('5', '7') for t in ds], 'dung_sai')) == 'dang')
    check('khác loại câu mà cùng nội dung → nghi', cap(g, q('N2-I-01', de, loai='tra_loi_ngan')) == 'nghi')

    from PIL import Image, ImageDraw

    def ve(ma, ten, kieu, co=(300, 200), lech=0):
        """Hình thử: trục toạ độ + một nét khác nhau theo kiểu."""
        import math
        p = os.path.join(TMP, ma, 'hinh')
        os.makedirs(p, exist_ok=True)
        i = Image.new('RGB', co, 'white')
        d = ImageDraw.Draw(i)
        W, H = co
        d.line([(10, H // 2), (W - 10, H // 2)], 'black', 2)
        d.line([(12, 8), (12, H - 8)], 'black', 2)
        f = {'cos': lambda t: math.cos(4 * math.pi * t), 'thang': lambda t: 1 - 2 * t, 'mu': lambda t: math.exp(-4 * t)}[kieu]
        d.line([(12 + (W - 30) * k / 200 + lech, H / 2 - 0.4 * H * f(k / 200)) for k in range(201)], 'blue', 3)
        i.save(os.path.join(p, ten))
        return ten
    dh = 'Đồ thị li độ theo thời gian như hình vẽ. Biên độ dao động bằng'
    ve('N1', 'a.png', 'cos')
    ve('N2', 'a.png', 'cos')
    ve('N2', 'b.png', 'thang')
    ve('N2', 'c.png', 'cos', (450, 300))
    h1 = q('N1-I-01', dh, hinh=['a.png'])
    check('cùng đề, cùng hình → trùng', cap(h1, q('N2-I-01', dh, hinh=['a.png'])) == 'trung')
    check('cùng đề, cùng hình khác cỡ → trùng hoặc nghi', cap(h1, q('N2-I-01', dh, hinh=['c.png'])) in ('trung', 'nghi'))
    check('cùng đề, HÌNH KHÁC → không trùng', cap(h1, q('N2-I-01', dh, hinh=['b.png'])) != 'trung')
    check('cùng đề, một bên thiếu hình → nghi, không tự bỏ', cap(h1, q('N2-I-01', dh)) == 'nghi')
    check('khác lời đề nhưng dùng chung hình → nghi', cap(h1, q('N2-I-01', 'Từ hình bên, hãy cho biết chu kì chuyển động', hinh=['a.png'])) == 'nghi')

    kho3 = [q('N1-I-01', de, dap_an_nguon='A'), q('N2-I-01', de, ['A. 40 cm.', 'B. 5 cm.', 'C. 10 cm.', 'D. 20 cm.'], dap_an_nguon='C'),
            q('N3-I-07', de), q('N1-I-02', 'Tần số là gì?')]
    r = L.loc(kho3, TMP, {})
    check('3 nguồn cùng một câu → giữ 1, ghi đủ 2 bản bỏ', len(r['trung']) == 1 and len(r['trung'][0]['bo']) == 2 and len(r['giu']) == 2)
    check('giữ bản có đáp án nguồn', r['trung'][0]['giu'] in ('N1-I-01', 'N2-I-01'))
    check('đáp án A và C nhưng cùng nội dung (đảo phương án) → không báo mâu thuẫn', not r['mau_thuan_dap_an'])
    r = L.loc([kho3[0], dict(kho3[1], dap_an_nguon='D')], TMP, {})
    check('hai nguồn cho đáp án khác nhau → báo mâu thuẫn', len(r['mau_thuan_dap_an']) == 1)
    r = L.loc([dict(kho3[0], loi_nguon='in thiếu số'), kho3[2]], TMP, {})
    check('bản có lỗi nguồn không được giữ khi có bản lành', r['trung'][0]['giu'] == 'N3-I-07')
    k = 'N1-I-01|N2-I-01'
    check('Thầy bảo khác → giữ cả hai', cap(g, q('N2-I-01', de), qd={'cap': {k: 'khac'}}) == '')
    check('Thầy bảo trùng → gộp cặp nghi', cap(y1, y2, qd={'cap': {k: 'trung'}}) == 'trung')
    check('Thầy chọn giữ bản nào thì giữ bản đó', L.loc(kho3, TMP, {'giu': ['N3-I-07']})['trung'][0]['giu'] == 'N3-I-07')
    check('cặp Claude nêu thêm → vào danh sách nghi', cap(kho3[0], kho3[3], qd={'nghi_them': [['N1-I-01', 'N2-I-01', 'cùng ý']]}) == 'nghi')
    r = L.loc(kho3, TMP, {'cap': {'N1-I-01|N9-I-01': 'trung', 'N1-I-01|N2-I-01': 'bo'}})
    check('quyết định ghi sai mã / sai giá trị → báo lỗi, không im lặng', len(r['loi']) == 2)
    gh = [q('N1-I-01', 'Tính chu kì.', nhom='g1', du_lieu_chung='Con lắc lò xo k = 100 N/m, m = 250 g.'),
          q('N1-I-02', 'Tính chu kì.', nhom='g1', du_lieu_chung='Con lắc lò xo k = 100 N/m, m = 250 g.')]
    r = L.loc(gh, TMP, {})
    check('hai câu cùng nhóm câu ghép không bị coi là trùng nhau', not r['trung'] and not r['nghi'])

    print('B. KHO CÂU')
    V = os.path.join(TMP, 'viec')
    os.makedirs(os.path.join(V, 'kho'))
    os.makedirs(os.path.join(V, 'N1', 'hinh'))

    def ghi(ten, x):
        C.ghi_json(os.path.join(V, ten), x)
    ghi('nguon.json', [{'ma': 'N1', 'file': 'de1.pdf', 'duong_dan': 'de1.pdf', 'so_trang': 2}])
    C.ghi_chu(os.path.join(V, 'N1', 'chu.txt'), '===== TRANG 1 =====\nCâu 1. Vật có biên độ 12 cm\nCâu 2. Tần số 25 Hz\n===== TRANG 2 =====\nCâu 1. chu kì 0,75 s')
    moc = [{'phan': 'I', 'so': 1, 'trang': 1, 'dau': 'Vật có'}, {'phan': 'I', 'so': 2, 'trang': 1, 'dau': 'Tần số'}, {'phan': 'II', 'so': 1, 'trang': 2, 'dau': 'chu kì'}]
    ghi('N1/doi-chieu.json', {'so_trang': 2, 'trang_scan': [], 'moc': moc})

    def kc(phan, so, de, tr=1, **k):
        return {'phan': phan, 'so': so, 'trang': tr, 'loai': 'trac_nghiem', 'de': de, 'phuong_an': ['A. một.', 'B. hai.', 'C. ba.', 'D. bốn.'], **k}
    du = [kc('I', 1, 'Vật có biên độ 12 cm.'), kc('I', 2, 'Tần số 25 Hz.'),
          {'phan': 'II', 'so': 1, 'trang': 2, 'loai': 'tra_loi_ngan', 'de': 'Vật có chu kì $T = 0,75$ s.'}]

    def thu(cau, **k):
        ghi('kho/N1.json', {'nguon': 'N1', 'cau': cau, **k})
        return KH.gop(V)
    kho, loi, cb = thu(du)
    check('kho đủ câu: không lỗi, không cảnh báo', not loi and not cb and [c['id'] for c in kho] == ['N1-I-01', 'N1-I-02', 'N1-II-01'], f'{loi} {cb}')
    _, loi, _ = thu(du[:1] + du[2:])
    check('RƠI CÂU so với lớp chữ → lỗi, nêu đúng phần, số, trang', len(loi) == 1 and 'phần I câu 2' in loi[0] and 'trang 1' in loi[0], loi)
    _, loi, cb = thu(du[:1] + du[2:], bo_qua=[{'phan': 'I', 'so': 2, 'ly_do': 'ngoài chủ đề'}])
    check('bỏ câu có chủ ý kèm lí do → chỉ cảnh báo', not loi and any('ngoài chủ đề' in x for x in cb))
    _, loi, _ = thu(du[:1] + du[2:], bo_qua=[{'phan': 'I', 'so': 2}])
    check('bỏ câu không ghi lí do → vẫn là lỗi', len(loi) == 1)
    _, loi, cb = thu([dict(du[0], de='Vật có biên độ 15 cm.')] + du[1:])
    check('chép nhầm số liệu (12 → 15) → cảnh báo', not loi and any('15' in x and 'không thấy' in x for x in cb), cb)
    for ten, x, mong in (('thiếu phương án', dict(du[0], phuong_an=['A. một.', 'B. hai.', 'C. ba.']), 'có 3 phương án'),
                         ('$ lẻ', dict(du[0], de='Vật có biên độ $12 cm.'), 'số dấu $ lẻ'),
                         ('LaTeX một gạch chéo', dict(du[0], de='Tính $\frac{1}{2}$, 12 cm'), 'một dấu gạch chéo'),
                         ('hình không có file', dict(du[0], hinh=['x.png']), 'không thấy hình'),
                         ('khoá lạ', dict(du[0], dapan='A'), 'khoá lạ'),
                         ('đáp án nguồn sai dạng', dict(du[0], dap_an_nguon='E'), 'sai dạng'),
                         ('trang vượt số trang', dict(du[0], trang=9), '"trang" không hợp lệ'),
                         ('nhóm không có dữ liệu chung', dict(du[0], nhom='g1'), 'nhóm g1')):
        _, loi, _ = thu([x] + du[1:])
        check(f'{ten} → lỗi', any(mong in y for y in loi), loi)
    _, loi, _ = thu(du + [du[0]])
    check('trùng mã câu → lỗi', any('trùng mã' in x for x in loi))
    _, _, cb = thu([dict(du[0], de='Đồ thị như hình vẽ, biên độ 12 cm.')] + du[1:])
    check('đề nhắc hình mà không có hình → cảnh báo', any('nhắc tới hình' in x for x in cb))
    kho, loi, _ = thu([dict(du[0], nhom='g1', du_lieu_chung='Dữ liệu 12 cm.'), dict(du[1], nhom='g1'), du[2]])
    check('câu ghép: dữ liệu chung trải ra mọi câu của nhóm', not loi and kho[1]['du_lieu_chung'] == 'Dữ liệu 12 cm.')
    thu(du)
    ghi('kho/SM.json', {'nguon': 'SM', 'cau': [kc('I', 1, 'Câu mới.')]})
    _, loi, _ = KH.gop(V)
    check('CÂU SOẠN MỚI khi Thầy chưa cho phép → chặn', any('chưa được phép' in x for x in loi))
    ghi('ma-tran.json', {'cho_soan_moi': True})
    kho, loi, _ = KH.gop(V)
    check('Thầy cho phép → nhận, mã SM', not loi and kho[-1]['id'] == 'SM-I-01')
    os.remove(os.path.join(V, 'kho', 'SM.json'))

    print('C. MA TRẬN')
    check('40 ý theo 4–3–2–1 → 16, 12, 8, 4', K.lam_tron(40, K.TI_LE) == {'NB': 16, 'TH': 12, 'VD': 8, 'VDC': 4})
    check('làm tròn: tổng luôn đúng', all(sum(K.lam_tron(n, K.TI_LE).values()) == n for n in range(1, 60)))
    CD = [{'ma': 'a', 'ten': 'Chủ đề A'}, {'ma': 'b', 'ten': 'Chủ đề B'}]
    khoM, pl = [], {}
    for n in range(60):
        i = f'N{n % 3 + 1}-I-{n:02d}'
        khoM.append(q(i, f'Câu hỏi thử số {n}'))
        m = K.C.MUC[(0, 0, 0, 0, 1, 1, 1, 2, 2, 3)[n % 10]]
        pl[i] = {'chu_de': 'ab'[n // 10 % 2], 'muc': m, 'quyet_dinh': 'tự chọn', 'bac_cao': 'tự dựng'}
    khoM2 = {c['id']: c for c in khoM}
    lo = {'giu': list(khoM2), 'trung': [], 'dang': [], 'nghi': []}
    mt = {'chu_de': CD, 'cau_truc': {'trac_nghiem': 20, 'dung_sai': 0, 'tra_loi_ngan': 0}}
    kq = K.chon(khoM, lo, pl, mt)
    dg = K.danh_gia(kq)
    check('không nói tỉ lệ → dùng 4–3–2–1 và đạt đủ', [x[2] for x in dg['muc']] == [8, 6, 4, 2] and not dg['thieu'], dg)
    ng = K.Counter(khoM2[i]['nguon'] for i in kq['chon'])
    check('trải đều nguồn (chênh ≤ 1 câu) và chủ đề', max(ng.values()) - min(ng.values()) <= 1 and
          K.Counter(pl[i]['chu_de'] for i in kq['chon']) == {'a': 10, 'b': 10}, ng)
    check('chạy lại ra đúng danh sách cũ', K.chon(khoM, lo, pl, mt)['chon'] == kq['chon'])
    kq2 = K.chon(khoM, lo, pl, dict(mt, ti_le={'NB': 0, 'TH': 0, 'VD': 0, 'VDC': 1}))
    t2 = K.danh_gia(kq2)['thieu']
    check('kho thiếu mức → BÁO thiếu đúng số, không gọi mức khác là đạt', len(t2) == 1 and 'Mức VDC: thiếu 14 ý (cần 20, chọn được 6' in t2[0], t2)
    check('thiếu số câu một loại → báo', any('Trả lời ngắn: thiếu 2 câu' in x for x in
          K.danh_gia(K.chon(khoM, lo, pl, dict(mt, cau_truc={'trac_nghiem': 5, 'dung_sai': 0, 'tra_loi_ngan': 2})))['thieu']))
    c0 = kq['chon'][:2]
    kq3 = K.chon(khoM, dict(lo, nghi=[{'a': c0[0], 'b': c0[1], 'ly_do': ''}]), pl, mt)
    check('cặp nghi trùng chưa quyết không bao giờ cùng vào đề', not set(c0) <= set(kq3['chon']))
    dang = [{'ma': 'D1', 'cau': list(khoM2)[:30]}]
    kq4 = K.chon(khoM, dict(lo, dang=dang), pl, mt)
    check('tối đa 2 câu mỗi dạng', sum(i in dang[0]['cau'] for i in kq4['chon']) <= 2)
    plD = {i: dict(p, dang='cung') if n < 40 else p for n, (i, p) in enumerate(pl.items())}
    check('nhãn dạng do Claude ghi cũng bị giới hạn', sum(plD[i].get('dang') == 'cung' for i in K.chon(khoM, lo, plD, mt)['chon']) <= 2)
    x0, x1 = [i for i in khoM2 if i not in kq['chon']][:1], kq['chon'][:1]
    kq5 = K.chon(khoM, lo, pl, dict(mt, ghim=x0, cam=x1))
    check('ghim thì có, cấm thì không', x0[0] in kq5['chon'] and x1[0] not in kq5['chon'])
    khoL = [dict(c, loi_nguon='sai đề') if c['id'] in x1 else c for c in khoM]
    check('câu nguồn có lỗi không tự vào đề', x1[0] not in K.chon(khoL, lo, pl, mt)['chon'])
    check('ghim câu nguồn có lỗi → vẫn vào (Thầy đã chấp nhận)', x1[0] in K.chon(khoL, lo, pl, dict(mt, ghim=x1))['chon'])
    kq6 = K.chon(khoM, lo, pl, dict(mt, o=[{'chu_de': 'b', 'muc': 'VDC', 'so': 2}]))
    check('ô Thầy đặt riêng được ưu tiên', K.danh_gia(kq6)['o'][0][2] >= 2)
    sm = q('SM-I-01', 'Câu mới viết')
    plS = dict(pl, **{'SM-I-01': {'chu_de': 'a', 'muc': 'NB'}})
    check('câu soạn mới không thay câu nguồn khi ô đã đủ', 'SM-I-01' not in K.chon(khoM + [sm], dict(lo, giu=lo['giu'] + ['SM-I-01']), plS, mt)['chon'])
    plS['SM-I-01'] = {'chu_de': 'a', 'muc': 'VDC', 'quyet_dinh': 'x', 'bac_cao': 'y'}
    it = [c for c in khoM if pl[c['id']]['muc'] != 'VDC']
    check('câu soạn mới vào đề khi mức đó đang thiếu',
          'SM-I-01' in K.chon(it + [sm], dict(lo, giu=[c['id'] for c in it] + ['SM-I-01']), plS, mt)['chon'])

    def lpl(p, c=None):
        c = c or q('N1-I-01', 'x')
        return K.kiem_phan_loai([c], [c['id']], {c['id']: p}, CD)[0]
    check('VD thiếu "quyet_dinh" → lỗi', any('quyet_dinh' in x for x in lpl({'chu_de': 'a', 'muc': 'VD'})))
    check('VDC thiếu "bac_cao" → lỗi', any('bac_cao' in x for x in lpl({'chu_de': 'a', 'muc': 'VDC', 'quyet_dinh': 'x'})))
    check('mức lạ, chủ đề lạ, chưa phân loại → lỗi', lpl({'chu_de': 'a', 'muc': 'khó'}) and lpl({'chu_de': 'z', 'muc': 'NB'}) and lpl(None))
    cds = q('N1-I-01', 'x', ds, 'dung_sai')
    check('đúng–sai ghi một mức cho cả câu → lỗi; ghi từng ý → đạt',
          lpl({'chu_de': 'a', 'muc': 'TH'}, cds) and not lpl({'chu_de': 'a', 'muc': dict.fromkeys('abcd', 'TH')}, cds))

    print('D. KIỂM LỜI GIẢI')
    check('tính nhiều bước', abs(X.tinh('A = 10; T = 1; (2.5 - 1)/T*4*A') - 60) < 1e-9)
    for bt in ('__import__("os").system("dir")', 'open("x")', '(1).__class__', '[x for x in (1,2)]', 'lambda: 1', 'A = 1', '"a"*3'):
        try:
            X.tinh(bt)
            r = False
        except Exception:
            r = True
        check(f'chặn biểu thức không phải số học: {bt[:28]}', r)
    for s, v in (('A. $4\\sqrt{3}$ cm.', 6.9282), ('B. $\\frac{3\\pi}{2}$ rad.', 4.71239), ('C. $-2$ cm.', -2), ('D. 0,4 s.', 0.4),
                 ('A. $10\\pi$ cm/s.', 31.4159), ('B. $2,5.10^{-3}$ m.', 0.0025), ('C. $\\frac{\\sqrt{2}}{2}$ s.', 0.70711), ('A. đường thẳng.', None),
                 ('B. $\\omega A$.', None)):
        r = X.so_cua(s)
        check(f'đọc số trong phương án {s}', r is None if v is None else r is not None and abs(r - v) < 1e-3 * max(1, abs(v)), r)
    c = q('N1-I-01', 'x', ['A. 60 cm.', 'B. 90 cm.', 'C. 120 cm.', 'D. 150 cm.'])

    def kg(da, tinh=None, cau=c, **k):
        return X.kiem_mot(cau, {'dap_an': da, 'loi_giai': 'Lời giải.', **({'tinh': tinh} if tinh else {}), **k})
    check('kết quả khớp phương án đã chọn → đạt', kg('A', '6*10') == ([], [], 'python'))
    check('kết quả là phương án KHÁC → lỗi', any('Python ra 90' in x for x in kg('A', '9*10')[0]))
    check('khớp cả hai phương án → lỗi (câu có hai đáp án)', any('khớp cả' in x for x in kg('A', '60', dict(c, phuong_an=['A. 60 cm.', 'B. 60 cm.', 'C. 1 cm.', 'D. 2 cm.']))[0]))
    check('không ghi phép tính, không ghi lí thuyết → lỗi "chưa kiểm"', any('chưa kiểm' in x for x in kg('A')[0]))
    check('ghi lí thuyết → đạt', kg('A', kiem='ly_thuyet') == ([], [], 'ly_thuyet'))
    tn = q('N1-I-01', 'x', loai='tra_loi_ngan')
    check('trả lời ngắn: làm tròn đúng → đạt; sai chữ số cuối → lỗi', not kg('0,35', '0.3536', tn)[0] and kg('0,36', '0.3536', tn)[0])
    check('trả lời ngắn quá 4 ký tự → cảnh báo', kg('12345', '12345', tn)[1])
    check('đúng–sai: khớp từng ý → đạt; lệch một ý → lỗi nêu đúng ý',
          not kg('ĐSĐS', {'a': '1 == 1', 'b': '1 == 2'}, cds)[0] and any('ý b' in x for x in kg('ĐSĐS', {'b': '1 == 1'}, cds)[0]))
    th = {'N1-I-01': dict(c, dap_an_nguon='B'), 'N2-I-01': dict(c, id='N2-I-01', phuong_an=['A. 90 cm.', 'B. 60 cm.', 'C. 1 cm.', 'D. 2 cm.'], dap_an_nguon='B')}
    gi = {'N1-I-01': {'dap_an': 'A', 'loi_giai': 'x', 'tinh': '60'}}
    r = X.kiem_giai(['N1-I-01'], th, gi, {})
    check('đáp án nguồn khác kết quả giải → CHẶN, không sửa im lặng', any('đáp án nguồn' in x for x in r['loi']))
    r = X.kiem_giai(['N1-I-01'], th, {'N1-I-01': dict(gi['N1-I-01'], lech_nguon='nguồn nhân thiếu 2')}, {})
    check('ghi lí do lệch → qua, và vào danh sách báo Thầy', not r['loi'] and r['lech'][0]['dap_an_nguon'] == 'B')
    th['N1-I-01'].pop('dap_an_nguon')
    check('bản trùng ở nguồn khác đảo phương án, cùng nội dung → không báo lệch',
          not X.kiem_giai(['N1-I-01'], th, gi, {'trung': [{'giu': 'N1-I-01', 'bo': ['N2-I-01']}]})['loi'])
    from core.latex_normalize import prepare_word_math as pw
    check('biến viết liền sau số, công thức đứng riêng → Word in thành đơn vị → bắt được',
          X.bien_thanh_don_vi('Sau đó $1,5T$ vật đi được $6A$', pw) == ['1,5T', '6A'])
    check('… "thời gian 1,5T": từ 26/12/2026 Word in đúng chu kì T → chỉ còn báo 6A',
          X.bien_thanh_don_vi('Sau thời gian $1,5T$ vật đi được $6A$', pw) == ['6A'])
    check('đơn vị thật và biến đúng → không báo oan', not X.bien_thanh_don_vi('$I = 2\\text{A}$, $S = 4A$, $s = 2A - 2A\\cos\\alpha$, 20 N', pw))
    # Từ 25/12/2026 bộ máy xét cả dòng: "= 1,5T" nối vào phương trình thì T là chu kì. Cảnh báo phải theo đúng
    # cái Word sẽ in (từng xét từng cụm $…$ rời nên báo oan dòng này).
    check('cụm nối vào phương trình cùng dòng, Word in đúng biến → không báo oan',
          X.bien_thanh_don_vi('$\\Delta t = 1,5$ s $= 1,5T$', pw) == [] and X.bien_thanh_don_vi('$t = 1,5T$ và $S = 6A$', pw) == [])
    check('cùng một cụm: chỗ là đơn vị viết \\text, chỗ là biến đứng riêng → vẫn bắt chỗ biến',
          X.bien_thanh_don_vi('$I = 2\\text{A}$ và quãng đường $2A$', pw) == ['2A']
          and X.bien_thanh_don_vi('$I = 2\\text{A}$, $S = 2A$', pw) == [])
    check('số dài hơn chứa số ngắn hơn không bị tính nhầm', X.bien_thanh_don_vi('$11,5T$ và $t = 1,5T$', pw) == ['11,5T'])
    for s_, mong in ((r'Sau $1{,}5T$ vật đi được $6A$', ['1,5T', '6A']), (r'$t = 1{,}5T$', []),          # số viết kiểu LaTeX
                     (r'$I = 2\,\text{A}$, $S = 2A$', []), ('Cảm ứng từ $B = 1,5$ T; thời gian $t = 1,5T$', []),
                     ('Dòng điện I = 2A chạy qua; $S = 2A$', []), ('Sau $t = 2$ s vật có $x = 2s$', []),                                              # đơn vị ngoài $
                     (r'$v = 2\text{m}/\text{s}$, vật khối lượng $2m$', ['2m']),                         # đơn vị ghép viết tách
                     (r'li độ $x = -0,5A$', ['0,5A']), (r'$1,5 \cdot T$', []), ('$$S = 4A$$ rồi $1,5T$', ['1,5T']),
                     (None, [])):
        check(f'cảnh báo khớp cái Word sẽ in: {s_!r}', X.bien_thanh_don_vi(s_, pw) == mong, X.bien_thanh_don_vi(s_, pw))

    # Lấy công cụ: từng nhặt nhầm bản cài cũ trong ~/.claude dù máy có app (25/12/2026)
    nha = os.path.join(TMP, 'nhà giả')
    def dat(*noi, ten='tai-lieu-bai-tap-cong-cu', tep=('tl_nap.py', 'tl_dung.py'), gio=None):
        d_ = os.path.join(nha, *noi, ten, 'scripts')
        os.makedirs(d_, exist_ok=True)
        for t_ in tep:
            open(os.path.join(d_, t_), 'w').close()
            if gio:
                os.utime(os.path.join(d_, t_), (gio, gio))
        return os.path.normcase(os.path.abspath(d_))
    import shutil as _sh
    import subprocess as _sp
    bash = next((b for b in (_sh.which('bash'), r'C:\Program Files\Git\bin\bash.exe') if b and os.path.isfile(b)
                 and 'system32' not in b.lower() and 'windowsapps' not in b.lower()), None)
    lenh = {}
    for sk_, bien in (('tai-lieu-bai-tap', 'CC'), ('tong-hop-de-on', 'TH')):
        md_ = open(os.path.join(APP, 'skill', sk_, 'SKILL.md'), encoding='utf-8').read()
        lenh[bien] = next(d_ for d_ in md_.splitlines() if d_.startswith(bien + '=$('))
    def bang_bash(bien):
        r_ = _sp.run([bash, '-c', lenh[bien] + '\ncygpath -w "$' + bien + '" 2>/dev/null'], capture_output=True, text=True,
                     encoding='utf-8', env=dict(os.environ, HOME=nha.replace(os.sep, '/')))
        return os.path.normcase(os.path.abspath(r_.stdout.strip().splitlines()[-1])) if r_.stdout.strip() else ''
    cu_env = {k: os.environ.get(k) for k in ('HOME', 'USERPROFILE', 'TL_CONG_CU')}
    cu_day = C.DAY
    try:
        os.environ.update(HOME=nha, USERPROFILE=nha)
        os.environ.pop('TL_CONG_CU', None)
        C.DAY = os.path.join(nha, 'x', 'y', 'scripts')                    # không có skill công cụ nằm cạnh
        check('không có bản nào → chuỗi rỗng, không lỗi', C.tim_cong_cu() == '')
        cai = dat('.claude', 'plugins', 'synced', 'p', 'b', 'skills', gio=1_700_000_000)
        dat('.claude', 'plugins', '.trash', 'a', 'skills', gio=1_790_000_000)
        dat('.claude', 'plugins', '.trash', 'a', 'skills', ten='tong-hop-de-on', tep=('th_doc.py',), gio=1_790_000_000)
        cai_th = dat('.claude', 'plugins', 'synced', 'p', 'c', 'skills', ten='tong-hop-de-on', tep=('th_doc.py',), gio=1_700_000_000)
        check('bản cài cạnh bản đã xoá trong .trash (giờ mới hơn) → lấy bản cài', os.path.normcase(C.tim_cong_cu()) == cai, C.tim_cong_cu())
        if bash:
            check('SKILL.md: lệnh Lấy công cụ cũng bỏ .trash', bang_bash('CC') == cai and bang_bash('TH') == cai_th, (bang_bash('CC'), bang_bash('TH')))
        moi_ = dat('.claude', 'plugins', 'synced', 'p', 'z', 'skills', gio=1_780_000_000)
        check('hai bản cài khác giờ → lấy bản mới', os.path.normcase(C.tim_cong_cu()) == moi_, C.tim_cong_cu())
        if bash:
            check('SKILL.md: hai bản cài khác giờ → lấy bản mới', bang_bash('CC') == moi_, bang_bash('CC'))
        app_ = dat('web soan tai lieu', 'vatly-app', 'skill', gio=1_600_000_000)
        app_th = dat('web soan tai lieu', 'vatly-app', 'skill', ten='tong-hop-de-on', tep=('th_doc.py',), gio=1_600_000_000)
        dat('web soan tai lieu', 'vatly-app', 'skill', '_xuat', gio=1_795_000_000)
        check('có app → luôn lấy bản của app, dù bản cài mới hơn', os.path.normcase(C.tim_cong_cu()) == app_, C.tim_cong_cu())
        if bash:
            check('SKILL.md: có app → lấy bản của app, bỏ _xuat', bang_bash('CC') == app_ and bang_bash('TH') == app_th, (bang_bash('CC'), bang_bash('TH')))
        else:
            print('  (máy không có bash: bỏ qua các ca chạy lệnh trong SKILL.md)')
    finally:
        C.DAY = cu_day
        for k_, v_ in cu_env.items():
            os.environ.pop(k_, None) if v_ is None else os.environ.__setitem__(k_, v_)

    print('E. ĐỌC PDF VÀ HÌNH')
    m = D.moc_cau(['Từ câu 1 đến câu 2\nCâu 1. Một vật\nCâu 2:\nTần số\nxem câu 1 ở trên', 'Câu 1 (0,5 điểm). Ý\nCÂU 2. Hai\nCâu 1 và câu 2 dùng chung hình\nCâu 1. Ba'])
    check('mốc câu: số quay lại = phần mới; bỏ dòng lời dẫn', [(x['phan'], x['so'], x['trang']) for x in m] ==
          [('I', 1, 1), ('I', 2, 1), ('II', 1, 2), ('II', 2, 2), ('III', 1, 2)], m)
    check('câu trống chữ sau số lấy dòng kế làm lời đầu', m[1]['dau'] == 'Tần số')
    nh = D.ghep_moc([{'so': 1, 'de': 'a'}, {'so': 7, 'de': 'phiếu tô'}, {'so': 2, 'de': 'b'}, {'so': 1, 'de': 'c'}], m)
    check('ghép nháp với mốc: bỏ câu giả, đúng phần', [(x['phan'], x['so']) for x in nh] == [('I', 1), ('I', 2), ('II', 1)])
    i = Image.new('RGB', (400, 300), 'white')
    d = ImageDraw.Draw(i)
    d.line([(40, 150), (360, 150)], 'black', 3)
    d.line([(60, 30), (60, 280)], 'black', 3)
    for x in range(100, 300, 40):
        d.line([(x, 0), (x, 6)], 'black', 3)                    # chân chữ của dòng phía trên
    d.rectangle([200, 60, 330, 120], fill=(255, 205, 210))      # chữ chìm hồng
    f = os.path.join(TMP, 'N4', 'hinh', 'h.png')
    os.makedirs(os.path.dirname(f))
    i.save(f)
    D.xen_mep(f)
    r = Image.open(f).convert('L')
    check('chân chữ dính mép trên bị bỏ, trục giữ nguyên', min(r.crop((90, 0, 320, 10)).getdata()) > 200 and
          min(r.getdata()) < 60 and r.width > 390)
    D.tay_chim(f)
    r = Image.open(f).convert('RGB')
    mau_nhat = sum(1 for p in r.getdata() if min(p) > 150 and max(p) - min(p) > 8)
    check('tẩy chữ chìm: hết màu nhạt, nét đen còn nguyên', mau_nhat == 0 and sum(1 for p in r.getdata() if max(p) < 60) > 1500, mau_nhat)
    with contextlib.redirect_stdout(io.StringIO()):
        os.rename(f, os.path.join(TMP, 'N4', 'hinh', 'N4_h.png'))
        D.xoa_vung(TMP, 'N4_h.png', 0, 0, 100, 40)
    r = Image.open(os.path.join(TMP, 'N4', 'hinh', 'N4_h.png')).convert('L')
    check('tô trắng một vùng: trong vùng trắng, ngoài vùng giữ', min(r.crop((0, 0, r.width, int(r.height * .39))).getdata()) == 255 and min(r.getdata()) < 60)
    cao = os.path.join(TMP, 'cao.png')
    Image.new('RGB', (170, 300), 'gray').save(cao)
    X.dat_hinh(cao, cao)
    r = Image.open(cao)
    check('hình cao được đệm khung: đặt rộng 8 cm thì cao ≤ 5,5 cm', 8 * r.height / r.width <= 5.55, r.size)
    Image.new('RGB', (100, 60), 'gray').save(cao)
    X.dat_hinh(cao, cao)
    r = Image.open(cao)
    check('hình nhỏ không bị phóng quá 1,5 lần', r.width >= 8 / 2.54 * 216 / 1.5 - 2, r.size)

    pdf = os.path.join(APP, 'data', 'uploads', 'originals', 'da6065c9c212479dbc1056d8448229ff.pdf')
    if os.path.isfile(pdf):
        truoc = sorted(os.listdir(os.path.dirname(pdf)))
        vd = os.path.join(TMP, 'doc')
        ma, ra = im(D.main, pdf, '-o', vd)
        dc = C.doc_json(os.path.join(vd, 'N1', 'doi-chieu.json')) or {}
        check('PDF thật 4 trang: lớp chữ đủ 28 câu (18 + 4 + 6)', ma == 0 and K.Counter(x['phan'] for x in dc.get('moc', [])) == {'I': 18, 'II': 4, 'III': 6}, ra[-300:])
        nh = (C.doc_json(os.path.join(vd, 'N1', 'nhap.json')) or {}).get('cau') or []
        hs = [h for c in nh for h in c.get('hinh') or []]
        check('hình cắt vào thư mục việc, không vào kho ảnh của app', hs and all(os.path.isfile(os.path.join(vd, 'N1', 'hinh', h)) for h in hs))
        im(D.main, '--cat', vd, 'N1', '1', '10', '10', '50', '30', '--ten', 'N1_t1_thu.png')
        check('cắt tay theo % trang', os.path.isfile(os.path.join(vd, 'N1', 'hinh', 'N1_t1_thu.png')))
        check('không thêm, không bớt file trong originals', sorted(os.listdir(os.path.dirname(pdf))) == truoc)
    else:
        print('  (không có PDF mẫu trong data/uploads/originals — bỏ qua phần đọc PDF thật)')

    print('F. TỪ KHO TỚI FILE WORD')
    VF = os.path.join(TMP, 'viec2')
    os.makedirs(os.path.join(VF, 'N1', 'hinh'))
    os.makedirs(os.path.join(VF, 'kho'))
    shutil.copyfile(os.path.join(TMP, 'N1', 'hinh', 'a.png'), os.path.join(VF, 'N1', 'hinh', 'a.png'))
    w = lambda t, x: C.ghi_json(os.path.join(VF, t), x)
    w('nguon.json', [{'ma': 'N1', 'file': 'de1.pdf', 'duong_dan': 'x', 'so_trang': 1}])
    bon = ['A. 1 s.', 'B. 2 s.', 'C. 3 s.', 'D. 4 s.']
    w('kho/N1.json', {'nguon': 'N1', 'cau': [
        {'phan': 'I', 'so': 1, 'trang': 1, 'loai': 'trac_nghiem', 'de': 'Đơn vị của chu kì là', 'phuong_an': ['A. giây.', 'B. mét.', 'C. héc.', 'D. niutơn.']},
        {'phan': 'I', 'so': 2, 'trang': 1, 'loai': 'trac_nghiem', 'de': 'Chu kì bằng', 'phuong_an': bon, 'nhom': 'g', 'du_lieu_chung': 'Một vật có tần số 0,5 Hz như hình vẽ.', 'hinh_chung': ['a.png']},
        {'phan': 'I', 'so': 3, 'trang': 1, 'loai': 'trac_nghiem', 'de': 'Hai chu kì kéo dài', 'phuong_an': bon, 'nhom': 'g'},
        {'phan': 'II', 'so': 1, 'trang': 1, 'loai': 'dung_sai', 'de': 'Xét dao động có tần số 2 Hz.', 'y': ['a) Chu kì là 0,5 s.', 'b) Chu kì là 2 s.', 'c) Mỗi giây có 2 dao động.', 'd) Đơn vị tần số là giây.']}]})
    w('kho/SM.json', {'nguon': 'SM', 'cau': [{'phan': 'III', 'so': 1, 'trang': 0, 'loai': 'tra_loi_ngan', 'de': 'Vật có chu kì 0,25 s. Tần số bằng bao nhiêu héc?'}]})
    w('ma-tran.json', {'ten_de': 'Đề thử', 'khoi': 11, 'chu_de': CD, 'cau_truc': {'trac_nghiem': 3, 'dung_sai': 1, 'tra_loi_ngan': 1}, 'cho_soan_moi': True})
    w('phan-loai.json', {'N1-I-01': {'chu_de': 'a', 'muc': 'NB'}, 'N1-I-02': {'chu_de': 'a', 'muc': 'TH'}, 'N1-I-03': {'chu_de': 'b', 'muc': 'TH'},
                         'N1-II-01': {'chu_de': 'b', 'muc': {'a': 'TH', 'b': 'TH', 'c': 'NB', 'd': 'NB'}}, 'SM-III-01': {'chu_de': 'b', 'muc': 'TH'}})
    ra_ = ''.join(im(f, VF)[1] for f in (KH.main, L.main, K.main))
    check('kho → lọc → ma trận chạy thẳng', (C.doc_json(os.path.join(VF, 'chon.json')) or {}).get('cau') ==
          ['N1-I-01', 'N1-I-02', 'N1-I-03', 'N1-II-01', 'SM-III-01'], ra_[-600:])
    G = {'N1-I-01': {'dap_an': 'A', 'loi_giai': 'Chu kì là một khoảng thời gian. Chọn A.', 'kiem': 'ly_thuyet'},
         'N1-I-02': {'dap_an': 'B', 'loi_giai': '$T = \\frac{1}{f} = 2$ s. Chọn B.', 'tinh': '1/0.5'},
         'N1-I-03': {'dap_an': 'D', 'loi_giai': '$2T = 4$ s. Chọn D.', 'tinh': '2/0.5'},
         'N1-II-01': {'dap_an': 'ĐSĐS', 'loi_giai': 'a) Đúng. b) Sai: 0,5 s. c) Đúng. d) Sai: héc.', 'tinh': {'a': '1/2 == 0.5', 'b': '1/2 == 2'}},
         'SM-III-01': {'dap_an': '4', 'loi_giai': '$f = \\frac{1}{0,25} = 4$ Hz.', 'tinh': '1/0.25'}}
    giao = os.path.join(TMP, 'giao')
    w('giai.json', {k: v for k, v in G.items() if k != 'N1-I-03'})
    ma, ra_ = im(X.main, VF, '-o', giao)
    check('còn câu chưa giải → chặn, không ra file', ma == 1 and 'N1-I-03: chưa giải' in ra_ and not os.path.isdir(giao))
    w('giai.json', G)

    from docx import Document as W

    def chu(duoi):
        t = [x for x in os.listdir(giao) if x.endswith(duoi + '.docx')]
        if not t:
            return ''
        dx = W(os.path.join(giao, t[0]))
        return '\n'.join([p.text for p in dx.paragraphs] + [o.text for b in dx.tables for r in b.rows for o in r.cells])
    ma, ra_ = im(X.main, VF, '-o', giao)
    hs, gv, bn = chu('Bản HS'), chu('Bản GV'), chu('Bảng nguồn')
    check('ra đủ 3 file + bảng nguồn, bộ soát sạch', ma == 0 and 'SẠCH' in ra_ and len(os.listdir(giao)) == 4, ra_[-500:])
    check('mức CHƯA duyệt: không in vào bản nào, có báo', not re.search(r'\((?:NB|TH|VD|VDC)\)', hs + gv) and 'KHÔNG in vào đề' in ra_)
    check('bảng nguồn ghi rõ mức là đề xuất', 'ĐỀ XUẤT, Thầy chưa duyệt (0/8' in bn, bn[:200])
    check('mỗi câu trong bảng nguồn có nguồn', all(x in bn for x in ('N1, trang 1, phần I câu 1', 'phần I câu 3', 'phần II câu 1', 'SOẠN MỚI')))
    check('câu ghép: dữ liệu chung in đúng một lần, trước cả nhóm', hs.count('tần số 0,5 Hz') == 1 and hs.index('0,5 Hz') < hs.index('Chu kì bằng') < hs.index('Hai chu kì'))
    check('câu soạn mới: đánh dấu ở Bản GV, không lộ ở Bản HS', 'Câu soạn mới' in gv and 'soạn mới' not in hs.lower())
    check('Bản HS không có lời giải, không có nguồn', 'Lời giải' not in hs and 'trang 1, phần' not in hs)
    im(K.main, VF, '--ghi-duyet')
    p2 = C.doc_json(os.path.join(VF, 'phan-loai.json'))
    ma, ra_ = im(X.main, VF, '-o', giao)
    hs = chu('Bản HS')
    check('sau khi Thầy duyệt → in mức ở mọi câu', ma == 0 and hs.count('(TH)') >= 4 and 'đã được Thầy duyệt' in chu('Bảng nguồn'), ra_[-300:])
    p2['N1-I-01']['muc'] = 'TH'
    w('phan-loai.json', p2)
    im(K.main, VF)
    ma, ra_ = im(X.main, VF, '-o', giao)
    c1 = next((x for x in chu('Bản HS').split('\n') if 'Đơn vị của chu kì' in x), '')
    check('đổi mức sau khi duyệt → câu đó mất hiệu lực duyệt, không in mức', ma == 0 and c1 and '(TH)' not in c1 and '(NB)' not in c1, c1)
    kho_ = C.doc_json(os.path.join(VF, 'kho.json'))
    kho_[1]['de'] = 'Chu kì của vật bằng'
    b1 = K.bam(kho_[1])
    check('sửa đề → băm khác, mức đã duyệt hết hiệu lực', b1 != C.doc_json(os.path.join(VF, 'duyet.json'))['N1-I-02']['bam'])
    w('ma-tran.json', dict(C.doc_json(os.path.join(VF, 'ma-tran.json')), cam=['N1-I-01']))
    ma, ra_ = im(X.main, VF, '-o', giao)
    check('ma trận đổi sau khi trình Thầy → chặn, đòi trình lại', ma == 1 and 'trình lại' in ra_)

    print('G. BỘ ĐỀ THẬT (docs/mau-tai-lieu/mau-de-on)')
    if os.path.isfile(os.path.join(MAU, 'kho.json')):
        kho, lo, pl, mt = K.nap(MAU)
        theo = {c['id']: c for c in kho}
        check('kho 4 PDF: 100 câu, gộp lại không lỗi', len(kho) == 100 and not KH.gop(MAU)[1])
        r = L.loc(kho, MAU, C.doc_json(os.path.join(MAU, 'quyet-dinh.json'), {}))
        cap_ = {frozenset([x['giu']] + x['bo']) for x in r['trung']}
        check('trùng hẳn đúng 3 cặp đã soi bằng mắt', cap_ == {frozenset(p) for p in
              (('N1-I-06', 'N4-I-18'), ('N2-I-03', 'N4-I-06'), ('N2-I-05', 'N4-I-11'))}, cap_)
        check('chạy lại ra y như lần đã ghi', json.dumps(r, ensure_ascii=False, sort_keys=True) == json.dumps(lo, ensure_ascii=False, sort_keys=True))
        ch = C.doc_json(os.path.join(MAU, 'chon.json'))
        kq = K.chon(kho, lo, pl, mt)
        check('chọn lại ra đúng danh sách đã trình', K.sap_xep(kq['chon'], theo, pl, mt) == ch['cau'] and len(ch['cau']) == 28)
        bo = {i for x in lo['trung'] for i in x['bo']}
        kn = [x for x in lo['nghi'] if {x['a'], x['b']} <= set(ch['cau'])]
        check('đề không có câu trùng, không có cặp nghi trùng', not bo & set(ch['cau']) and not kn, kn)
        gk = X.kiem_giai(ch['cau'], theo, C.doc_json(os.path.join(MAU, 'giai.json'), {}), lo)
        check('28 lời giải khớp phép tính Python và đáp án nguồn', not gk['loi'] and not gk['lech'], gk['loi'])
    else:
        print('  (không có bộ đề mẫu — bỏ qua)')
finally:
    shutil.rmtree(TMP, ignore_errors=True)

print(f'{ok} PASS, {fail} FAIL')
sys.exit(1 if fail else 0)
