# -*- coding: utf-8 -*-
"""Định hướng AI theo sách Vật lí Kết nối tri thức khi giải bài và vẽ hình (core/dinh_huong.py). Không gọi AI.

    python test_dinh_huong.py
"""
import json
import os
import re
import shutil
import sys
import tempfile

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

import config
TMP = tempfile.mkdtemp(prefix='test_hinh_giai_')
os.makedirs(os.path.join(TMP, 'images'))
config.UPLOAD_DIR = TMP

from core import ai_solver as A, bai_sgk as B, dinh_huong as D, exporter as E, hinh_giai as H, ve_vecto as V
from core.chuong_trinh import CHUONG_TRINH
from core.document_model import Document, Image, Question, Section
from core.latex_normalize import prepare_word_math
from core.model_chain import reset as mc_reset
from core.page_gate import doc_problems

E.IMG_DIR = os.path.join(TMP, 'images')
ok = fail = 0


def check(ten, dk, them=''):
    global ok, fail
    ok, fail = ok + bool(dk), fail + (not dk)
    print(('  PASS ' if dk else '  FAIL ') + ten + ('' if dk else f' {str(them)[:700]}'))


def Q(n, text, pa=(), y=(), **k):
    return Question(number=n, text=text, options=list(pa), sub_items=list(y), **k)


def tai_lieu(*phan, **k):
    """phan: (loại, tên phần, [câu])."""
    return Document(sections=[Section(type=t, label=l, questions=q) for t, l, q in phan], **k)


def cac_cau(doc):
    return [q for s in doc.sections for q in s.questions]


try:
    print('A. Bảng bài học')
    check('đủ mọi bài của ba lớp, không thừa', set(D.BAI_HOC) == {B.ma_bai(l, b['so']) for l, ds in B.BAI.items() for b in ds})
    check('chương phủ liền mạch mọi bài, số chương khớp chương trình',
          all([a for a, _b, _t in ds] == [1] + [b + 1 for _a, b, _t in ds[:-1]] and ds[-1][1] == len(B.BAI[l]) and len(ds) == len(CHUONG_TRINH[l]['chuong']) for l, ds in D.CHUONG.items()))
    xau = [m for m, (t, _h) in D.BAI_HOC.items() if t.count('$') % 2 or '$$' in t or re.search(r'[\x00-\x1f]', t) or t.count('{') != t.count('}')]
    check('công thức đủ cặp $, đủ ngoặc, không lẫn kí tự lạ', not xau, xau)
    loi = {m: p for m, (t, _h) in D.BAI_HOC.items() if (p := doc_problems([prepare_word_math(t)]))}
    check('công thức viết đúng kiểu app xuất được ra Word', not loi, loi)
    check('loại hình của bài đều là loại có thật', all(x in H.DONG_LOAI for _t, h in D.BAI_HOC.values() for x in h))
    check('tên đầy đủ: lớp, chương, bài', D.ten_day_du('L10-B21') == 'Vật lí 10, Chương III Động lực học, Bài 21 Moment lực. Cân bằng của vật rắn', D.ten_day_du('L10-B21'))

    print('B. Nhận bài của từng câu')
    moment = tai_lieu(
        ('khac', '', [Q(4, 'Một thanh dầm dài L, nặng 50 kg có trục quay gắn với tường, giữ bằng dây cáp hợp với thanh góc 30°. Tính lực căng của dây.')]),
        ('trac_nghiem_lua_chon', 'PHẦN I', [Q(1, 'Moment lực tác dụng lên một vật là đại lượng'), Q(2, 'Hai lực song song cùng chiều, cách nhau 30 cm, F1 = 18 N, hợp lực F = 24 N. Giá của hợp lực cách F2 bao nhiêu?'),
                                            Q(3, 'Chọn phát biểu đúng.'), Q(4, 'Hai người khiêng cỗ máy nặng 1000 N, điểm treo cách vai người thứ nhất 60 cm, người thứ hai 40 cm.'),
                                            Q(5, 'Một ngẫu lực có độ lớn F = 20 N, cánh tay đòn 30 cm.'), Q(6, 'Cầu bập bênh cân bằng thì x bằng bao nhiêu?')]))
    b = D.nhan_bai(moment)
    ds = [b[q.id] for q in cac_cau(moment)]
    check('đề moment lực: mọi câu về Bài 21, 22, kể cả câu không có chữ "moment" và câu chỉ hỏi "chọn phát biểu đúng"', set(ds) <= {'L10-B21', 'L10-B22'}, ds)
    khi = tai_lieu(('khac', 'I', [Q(1, 'Một khối khí đẳng nhiệt có áp suất 2 atm, thể tích 4 lít.'), Q(2, 'Nén khối khí trong xilanh, áp suất tăng gấp đôi, nhiệt độ từ 27°C lên 77°C.'),
                                  Q(3, 'Tính áp suất của lượng khí trong bình kín khi đun nóng.'), Q(4, 'Áp suất của khí bằng bao nhiêu?')]))
    ds = list(D.nhan_bai(khi).values())
    check('chất khí lớp 12: chữ "áp suất" không kéo về Áp suất chất lỏng lớp 10', all(x.startswith('L12-') for x in ds), ds)
    dd = tai_lieu(('khac', 'Dao động điều hoà', [Q(1, 'Tốc độ cực đại của vật dao động điều hoà là 20 cm/s. Tìm biên độ.'), Q(2, 'Con lắc lò xo dao động điều hoà có cơ năng 0,1 J, độ cứng 100 N/m.'),
                                                 Q(3, 'Dao động cưỡng bức có tần số bằng tần số ngoại lực. Khi nào có cộng hưởng?')]))
    ds = list(D.nhan_bai(dd).values())
    check('dao động: tách được năng lượng, cộng hưởng, câu nào cũng ở lớp 11', all(x.startswith('L11-') for x in ds) and ds[1:] == ['L11-B05', 'L11-B06'], ds)
    tron = tai_lieu(('khac', '', [Q(1, 'Chất phóng xạ có chu kì bán rã 8 ngày.'), Q(2, 'Thả rơi tự do một vật từ độ cao 20 m.'), Q(3, 'Trên dây có sóng dừng với 3 bụng sóng.'), Q(4, 'Chọn câu đúng.')]))
    ds = list(D.nhan_bai(tron).values())
    check('đề trộn nhiều bài: mỗi câu một bài, câu không rõ thì để trống, không đoán bừa', ds == ['L12-B23', 'L10-B10', 'L11-B13', ''], ds)
    gh = tai_lieu(('khac', '', [Q(1, 'Động năng và thế năng của con lắc, tính cơ năng.')]), ai_scope={'mode': 'chuong_trinh', 'grade': 10, 'chapter_id': '10.4', 'cumulative': True})
    check('phạm vi Thầy chọn thắng: lớp 10 thì "cơ năng của con lắc" là bài lớp 10', list(D.nhan_bai(gh).values())[0].startswith('L10-'), D.nhan_bai(gh))
    q = Q(7, 'Chọn phát biểu đúng.')
    check('giải riêng một câu: dùng bài app đã nhận khi xem cả đề', D.nhan_bai(tai_lieu(('khac', '', [q]), ai_scope={'bai': {q.id: 'L10-B21'}}))[q.id] == 'L10-B21')
    check('mã bài lạ gửi lên thì bỏ', D.nhan_bai(tai_lieu(('khac', '', [q]), ai_scope={'bai': {q.id: 'L10-B99'}}))[q.id] == '')
    check('tài liệu trống, câu trống: không lỗi', D.nhan_bai(Document()) == {} and len(D.nhan_bai(tai_lieu(('khac', '', [Q(1, '')])))) == 1)

    print('C. Khối định hướng gửi AI')
    b = D.nhan_bai(moment)
    nhan = {q.id: f'CÂU {i}' for i, q in enumerate(cac_cau(moment), 1)}
    k = D.khoi(moment, nhan, b)
    check('ghi rõ lớp, chương, bài, số câu và công thức của bài', 'Vật lí 10, Chương III Động lực học, Bài 21' in k and 'Bài 22' in k and all(f'CÂU {i}' in k for i in range(1, 8)) and '$M = F.d$' in k
          and '\\frac{F_1}{F_2} = \\frac{d_2}{d_1}' in k, k[:1200])
    cam = k.split('KHÔNG dùng:')[-1]
    check('nói rõ phần chưa học: chương sau của lớp 10, lớp 11, lớp 12', 'KHÔNG dùng:' in k and all(x in cam for x in ('Động lượng', 'Năng lượng', 'lớp 11', 'lớp 12')), cam[:900])
    gh12 = tai_lieu(('khac', '', [Q(1, 'Chất phóng xạ có chu kì bán rã 8 ngày.')]))
    k12 = D.khoi(gh12, {q.id: 'CÂU 1' for q in cac_cau(gh12)}, D.nhan_bai(gh12))
    check('đề tới chương cuối lớp 12: không còn chương nào bị coi là chưa học', 'Bài 23' in k12 and 'chương trình lớp' not in k12 and 'các chương sau' not in k12, k12[-900:])
    kg = D.khoi(gh, {q.id: 'CÂU 1' for q in cac_cau(gh)}, D.nhan_bai(gh))
    check('Thầy đã chọn phạm vi: giữ phần bài học, phần cấm để phạm vi của Thầy lo', 'Bài' in kg and 'KHÔNG dùng:' not in kg, kg)
    gh.ai_scope = {'mode': 'tuy_chinh', 'allow': 'a', 'deny': 'b'}
    check('Thầy tự nhập phạm vi: không thêm khối nào', D.khoi(gh, {'x': 'CÂU 1'}, {'x': 'L10-B26'}) == '')
    check('không câu nào nhận ra bài: không thêm khối', D.khoi(tron, {'x': 'CÂU 1'}, {'x': ''}) == '')
    p, _so = A._build_full_prompt(moment, only_ids={q.id for q in moment.sections[1].questions[1:3]}, bai=b)
    check('khối nằm trước đề, số câu là số toàn cục của đề', p.index('ĐỊNH HƯỚNG') < p.index('[CÂU 3]') and '[CÂU 1]' not in p and 'CÂU 1:' not in p, p[:500])
    check('không truyền bài thì lời hỏi không có khối', 'ĐỊNH HƯỚNG' not in A._build_full_prompt(moment)[0])

    # Ca do người soát tìm ra: cấm đúng kiến thức mà câu cần
    le3 = {t: tai_lieu(('khac', '', [Q(1, t)]), title='Ôn tập cuối kì 2 Vật lí 10', grade=10) for t in (
        'Một viên đạn khối lượng 2 kg đang bay thẳng đứng lên cao với vận tốc 250 m/s thì nổ thành hai mảnh, mảnh thứ nhất bay theo phương ngang với vận tốc 500 m/s. Tìm vận tốc của mảnh thứ hai.',
        'Một thang máy chở người khối lượng 60 kg đi lên nhanh dần đều với gia tốc 2 m/s². Tính số chỉ của cân dưới chân người đó.')}
    hai = [k for t, x in le3.items() if 'các chương sau' in (k := D.khoi(x, {q.id: 'CÂU 1' for q in cac_cau(x)}, D.nhan_bai(x))) or 'Động lực học' in k.split('KHÔNG dùng:')[-1] and 'KHÔNG dùng:' in k]
    check('giải riêng một câu mà không biết cả đề: không cấm chương nào của lớp ấy, vẫn cấm lớp trên', not hai, hai)
    x = list(le3.values())[0]
    x.ai_scope = {'xa': [10, 6]}
    k = D.khoi(x, {q.id: 'CÂU 1' for q in cac_cau(x)}, D.nhan_bai(x))
    check('giải riêng một câu có gửi kèm phạm vi cả đề: dùng đúng phạm vi ấy', 'hết chương "Chuyển động tròn"' in k and 'Động lượng' not in k.split('KHÔNG dùng:')[-1], k[-600:])
    x = tai_lieu(('khac', '', [Q(i, 'Hợp lực của hai lực đồng quy 6 N và 8 N vuông góc.') for i in range(1, 20)] + [Q(20, 'Chọn phát biểu đúng về hiện tượng cảm ứng điện từ trong máy phát điện xoay chiều.')]), title='Ôn HK1 Vật lí 10', grade=10)
    b20 = D.nhan_bai(x)
    k = D.khoi(x, {cac_cau(x)[0].id: 'CÂU 1'}, b20)
    check('một câu nhận nhầm sang lớp trên không kéo cả đề lớp 10 lên lớp 12', 'của lớp 10' in k and 'chương trình lớp 12' in k and D.tom_tat(x)['xa'][0] == 10, k[-500:])
    x = tai_lieu(('khac', '', [Q(i, 'Tính nhiệt lượng cần để làm nóng chảy nước đá, biết nhiệt nóng chảy riêng.') for i in range(1, 28)] + [Q(28, 'Tính năng lượng liên kết của hạt nhân, biết độ hụt khối.')]), title='Đề 12', grade=12)
    k = D.khoi(x, {cac_cau(x)[27].id: 'CÂU 28'}, D.nhan_bai(x))
    check('chương của chính câu đang hỏi không bao giờ nằm trong phần cấm', 'Vật lí hạt nhân' in k and 'Vật lí hạt nhân' not in (k.split('KHÔNG dùng:')[-1] if 'KHÔNG dùng:' in k else ''), k[-600:])

    print('D. Loại hình được vẽ')
    CA = [  # đề, bài, mức, loại
        ('Hai lực F1, F2 song song cùng chiều, cách nhau một đoạn 30 cm. F1 = 18 N, hợp lực F = 24 N.', 'L10-B13', 2, ['thanh']),
        ('Một thanh chắn đường dài 7,8 m, trọng lượng 2100 N, quay quanh một trục nằm ngang cách đầu trái 1,5 m.', 'L10-B21', 1, ['thanh']),
        ('Hai lực của một ngẫu lực có độ lớn F = 20 N, cánh tay đòn 30 cm.', 'L10-B21', 1, ['thanh']),
        ('Thanh AB đồng chất nặng 12 N nằm ngang gắn vào tường tại A, đầu B nối với tường bằng dây BC. Tính lực căng của dây.', 'L10-B17', 2, ['thanh']),
        ('Hai lực 6 N và 8 N vuông góc, cùng đặt vào một chất điểm. Tính hợp lực.', 'L10-B13', 2, ['vecto']),
        ('Bốn lực đồng quy F1 = 5 N, F2 = 3 N, F3 = 7 N, F4 = 1 N.', 'L10-B13', 2, ['vecto']),
        ('Vật 2 kg trượt xuống mặt phẳng nghiêng 30°, hệ số ma sát 0,2.', 'L10-B20', 2, ['nghieng']),
        ('Ném ngang một vật từ độ cao 45 m với vận tốc 20 m/s. Tính tầm xa.', 'L10-B12', 2, ['nem']),
        ('Ba điện tích q1 = 2.10^{-8} C, q2 = -2.10^{-8} C, q3 = 10^{-8} C đặt tại ba đỉnh tam giác đều. Tính lực điện tổng hợp lên q3.', 'L11-B16', 2, ['dien']),
        ('Quả cầu nhiễm điện 0,1 g treo bằng sợi dây trong điện trường đều nằm ngang, dây lệch góc 45° so với phương thẳng đứng.', 'L11-B18', 2, ['treo', 'vecto']),
        ('Đồ thị biểu diễn mối liên hệ giữa động năng và vận tốc của con lắc như hình vẽ, biên độ 10 cm.', 'L11-B05', 0, []),
        ('Một vật dao động điều hoà có tốc độ 20 cm/s khi qua vị trí cân bằng, góc pha 30°.', 'L11-B03', 0, []),
        ('Dây đàn chịu lực căng 150 N, hai đầu cố định cách nhau 90 cm. Tìm tần số.', 'L11-B13', 0, []),
        ('Phát biểu nào sau đây sai khi nói về hợp lực của hai lực đồng quy?', 'L10-B13', 0, []),
        ('Hình vẽ nào sau đây biểu diễn đúng lực tổng hợp của hai lực F1, F2?', 'L10-B13', 0, []),
        ('Theo định luật 3 Newton, lực và phản lực là hai lực thế nào?', 'L10-B16', 0, []),
        ('Vật trượt từ đỉnh mặt phẳng nghiêng cao 20 m, tới chân dốc đạt 15 m/s. Tính công của lực ma sát.', 'L10-B23', 1, ['nghieng']),
        ('Thanh kim loại MN dài 20 cm chuyển động trong từ trường đều B = 0,5 T.', 'L12-B16', 0, []),
        ('Quả cầu nhỏ khối lượng 200 g buộc vào đầu sợi dây dài 1 m quay tròn đều trong mặt phẳng ngang, dây hợp với phương thẳng đứng góc 30°. Tính lực căng dây.', 'L10-B31', 2, ['vecto']),
        ('Một con lắc đơn khối lượng 100 g treo trong toa tàu chuyển động nhanh dần đều, dây treo lệch góc 15° so với phương thẳng đứng. Tính gia tốc của toa tàu.', 'L10-B09', 2, ['vecto']),
        (r'Hai lực đồng quy có độ lớn $6\,\mathrm{N}$ và $8\,\mathrm{N}$ vuông góc với nhau. Kết luận nào về độ lớn hợp lực là đúng?', 'L10-B13', 2, ['vecto']),
    ]
    sai = [(d[:60], m, (muc, loai), ra) for d, m, muc, loai in CA if (ra := tuple(D.muc_hinh(d, m))) != (muc, loai)]
    check(f'{len(CA)} tình huống: đúng loại hình của bài, câu lí thuyết và câu đồ thị không xin hình', not sai, sai)
    d = H.dan_ve({3: (2, ['thanh']), 5: (1, ['vecto', 'treo'])})
    check('lời dặn chỉ có các loại được dùng, không có dấu \\', '"loai":"thanh"' in d and '"loai":"vecto"' in d and '"loai":"nem"' not in d and '"loai":"dien"' not in d and '\\' not in d, d[-700:])
    check('câu không có loại nào hợp: không thêm lời dặn', H.dan_ve({1: (2, [])}) == '' and H.dan_ve({1: (0, ['thanh'])}) == '')
    im, l = H.ve_mo_ta({'loai': 'vecto', 'vt': [{'ten': 'F_1', 'do_lon': 6, 'huong': 0}], 'tong': 'F'}, loai=['thanh'])
    check('AI khai loại khác loại của câu → bác, nói rõ phải dùng loại nào', im is None and '"thanh"' in str(l), l)

    print('E. Trọn luồng giải (AI giả)')
    q1 = Q(1, 'Hai lực F1, F2 song song cùng chiều, cách nhau một đoạn 30 cm. Biết F1 = 18 N, F2 = 6 N. Hỏi giá của hợp lực cách giá của F1 bao nhiêu cm?')
    q2 = Q(2, 'Phát biểu nào sau đây đúng về moment lực?', ['A. Đơn vị là N.m', 'B. Đơn vị là N', 'C. Đơn vị là J', 'D. Đơn vị là W'])
    from PIL import Image as PImage
    PImage.new('RGB', (80, 60), 'white').save(os.path.join(TMP, 'images', 'de.png'))
    q3 = Q(3, 'Thanh OA dài 60 cm quay quanh trục O như hình. Lực F = 20 N đặt tại A vuông góc với thanh. Tính moment lực.', images=[Image(filename='de.png')])
    doc = tai_lieu(('trac_nghiem_lua_chon', 'Chủ đề: Moment lực', [q1, q2, q3]), grade=10)
    sai_loai = {'loai': 'vecto', 'vt': [{'ten': 'F_1', 'do_lon': 18, 'huong': 90}, {'ten': 'F_2', 'do_lon': 6, 'huong': 90}], 'tong': 'F', 'kq': {'F': 24}}
    dung = {'loai': 'thanh', 'dv': 'cm', 'luc': [{'ten': 'F_1', 'do_lon': 18, 'x': 0, 'chieu': 'len'}, {'ten': 'F_2', 'do_lon': 6, 'x': 30, 'chieu': 'len'}], 'tong': 'F', 'kq': {'F': 24, 'd_1': 7.5, 'd_2': 22.5}}
    gui = []

    def ai(prompt, model, key, system=None, images=None, **_k):
        gui.append((system, prompt, bool(images)))
        if system == H.LOI_DAN_RIENG:
            return '[CÂU 1] [HÌNH] ' + json.dumps(dung, ensure_ascii=False)
        tl = {'1': '$F = F_1 + F_2 = 24$ N, $d_1 = 7,5$ cm => Đáp số: 7,5 cm\n[HÌNH] ' + json.dumps(sai_loai, ensure_ascii=False),
              '2': 'Moment lực đo bằng N.m => Chọn A\n[HÌNH] ' + json.dumps(sai_loai, ensure_ascii=False), '3': '$M = F.d = 20.0,6 = 12$ N.m'}
        return '\n'.join(f'[CÂU {n}]\n{tl[n]}' for n in re.findall(r'^\[CÂU (\d+)\]', prompt, re.M))

    goc, goc_v = A._call_gemini, A._vision_solve_one
    thay = {}

    def vision(*a, **k):
        thay['het'] = ' '.join(str(x) for x in list(a) + list(k.values()) if isinstance(x, str))
        return '$M = F.d = 20.0,6 = 12$ N.m'

    A._call_gemini, A._vision_solve_one = ai, vision
    try:
        cuoi = list(A.stream_solve_document(doc, '', 'AIzaX', '', '', 'gemini-x'))[-1]
        hoi = [x for x in gui if x[0] == H.LOI_DAN_RIENG]
        check('AI vẽ hai lực song song cùng giá → app bác rồi hỏi lại đúng một lượt, nói rõ loại phải dùng', len(hoi) == 1 and '"thanh"' in hoi[0][1], hoi and hoi[0][1][-600:])
        mt = (cuoi['figures'].get(q1.id) or [{}])[0].get('mo_ta') or {}
        check('hình cuối cùng là hai lực ở hai đầu thanh, giá hợp lực cách F1 7,5 cm', mt.get('loai') == 'thanh' and abs(V.tinh(mt)['moc'] - 7.5) < 1e-6, mt)
        check('câu lí thuyết AI tự thêm hình → bỏ hình, giữ lời giải', q2.id not in cuoi['figures'] and cuoi['solutions'][q2.id] == 'Moment lực đo bằng N.m => Chọn A', (cuoi['figures'].keys(), cuoi['solutions'][q2.id]))
        dau = next(x for x in gui if x[0] != H.LOI_DAN_RIENG)[1]
        check('lời hỏi giải bài có khối định hướng theo bài học', 'Bài 21 Moment lực' in dau and dau.index('ĐỊNH HƯỚNG') < dau.index('[CÂU 1]'), dau[:600])
        check('câu có hình đọc bằng Vision cũng được định hướng', 'Vật lí 10' in thay.get('het', '') and '"thanh"' in thay.get('het', ''), thay)
        tach = A.solve_document(Document(grade=10, ai_scope={'bai': {q2.id: 'L10-B21'}}, sections=[Section(type='khac', questions=[q2])]), 'AIzaX', model_theory='gemini-x', model_exercise='gemini-x')
        check('giải riêng một câu vẫn có định hướng từ bài gửi kèm', 'Bài 21' in gui[-1][1], (str(tach)[:200], gui[-1][1][:400]))

        print('F. Điểm cuối và giao diện')
        import app as W
        W.get_settings = lambda: {'gemini_api_key': 'AIzaX', 'model_exercise': 'gemini-x'}
        W.check_internet = lambda: True
        web = W.app.test_client()
        r = web.post('/api/curriculum/nhan', json={'document': doc.to_dict()}).get_json()
        check('báo cho giao diện: lớp, bài, câu nào thuộc bài nào', 'Lớp 10' in r['nhan'] and 'Bài 21' in r['nhan'] and set(r['cua']) == {q1.id, q2.id, q3.id} and r['chua_ro'] == 0, r)
        check('gửi sai dữ liệu thì báo lỗi, không văng', web.post('/api/curriculum/nhan', json={}).status_code == 400)
        q1.ai_solution = '$F = F_1 + F_2 = 24$ N, $d_1 = 7,5$ cm'
        gui.clear()
        r = web.post('/api/ai/figures', json={'document': doc.to_dict(), 'only_ids': [q1.id]}).get_json()
        check('nút Vẽ hình lời giải cũng chỉ xin loại hợp với bài', bool((r.get('figures') or {}).get(q1.id)) and '"thanh"' in gui[0][1], (r, gui and gui[0][1][:600]))
    finally:
        A._call_gemini, A._vision_solve_one = goc, goc_v
        mc_reset()
    js, html = open('static/app.js', encoding='utf-8').read(), open('templates/index.html', encoding='utf-8').read()
    check('giao diện: có nơi gọi nhận bài; giải một câu và vẽ một câu đều gửi kèm ngữ cảnh', "'/api/curriculum/nhan'" in js and js.count('await nguCanhGiai(q)') == 2 and 'Tự nhận theo sách Kết nối tri thức' in html, js.count('await nguCanhGiai(q)'))
    check('giao diện: các id của hộp Phạm vi khớp nhau', all(f'id="{x}"' in html for x in ('scope-chip', 'scope-preview-nhan', 'scope-preview')))
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print(f'{ok} PASS, {fail} FAIL')
sys.exit(1 if fail else 0)
