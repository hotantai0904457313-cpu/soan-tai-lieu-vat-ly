# -*- coding: utf-8 -*-
"""Kiểm core/phieu_web.py (phiếu đưa lên trang học sinh /de/<mã>). Không gọi AI, không gọi mạng. Chạy: python test_phieu_web.py"""
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
from PIL import Image as Anh

from core import phieu_web
from core.document_model import Document, Image, Question, Section
from core.exporter import IMG_DIR

DAT = HONG = 0


def ok(ten, dung, them=''):
    global DAT, HONG
    if dung:
        DAT += 1
    else:
        HONG += 1
        print('HỎNG:', ten, them)


TEP = ['_kiem_phieu_web_to.png', '_kiem_phieu_web_nho.png']
os.makedirs(IMG_DIR, exist_ok=True)
Anh.effect_noise((2400, 900), 60).convert('RGB').save(os.path.join(IMG_DIR, TEP[0]))
Anh.new('RGBA', (300, 200), (0, 0, 0, 0)).save(os.path.join(IMG_DIR, TEP[1]))
try:
    to, nho = Image(filename=TEP[0]), Image(filename=TEP[1])
    lt = Section(type='ly_thuyet', label='A. LÝ THUYẾT', is_theory=True, questions=[
        Question(number=1, text='Lực ma sát là lực cản trở chuyển động.'),
        Question(number=1, kind='vi_du', text='Tính lực ma sát biết $N = 20$ N, hệ số 0,2.', ai_solution='$F_{ms} = 4$ N')])
    tn = Section(type='trac_nghiem_lua_chon', label='DẠNG 1', questions=[
        Question(number=1, text='Chọn câu đúng', options=['A. $v = 5 m/s$', 'B. hai', 'C. ba', 'D. bốn'], ai_solution='... => Chọn B', correct_answer='C', clip={'ma': 'L10-B18-C001', 'chon': True}),
        Question(number=14, text='Hình nào?', options=['A.', 'B.', 'C.', 'D.'], option_images=[[nho], [nho], [nho], [nho]], images=[to], ai_solution='Chọn D', solution_images=[nho]),
        Question(number=15, text='Chưa giải', options=['A. 1', 'B. 2', 'C. 3', 'D. 4'])])
    ds = Section(type='dung_sai', label='', questions=[
        Question(number=2, text='Xét vật', sub_items=['a) một', 'b) hai', 'c) ba', 'd) bốn'], ai_solution='a) Đúng. b) Sai. c) Đúng', group_id='g', shared_context='Dùng chung', shared_images=[nho]),
        Question(number=3, text='Xét tiếp', sub_items=['a) một', 'b) hai', 'c) ba', 'd) bốn'], correct_answer='ĐSĐS', group_id='g')])
    tl = Section(type='tra_loi_ngan', label='PHẦN III', questions=[Question(number=1, text='Tính x', ai_solution='Đáp số: 2,5', images=[Image(filename='mat_tep.png')])])
    luan = Section(type='tu_luan', label='PHẦN IV', questions=[Question(number=1, text='Chứng minh', ai_solution='Ta có điều phải chứng minh.')])
    doc = Document(title=' Phiếu thử ', grade=10, sections=[lt, tn, ds, tl, luan])
    truoc = doc.to_json()
    kq = phieu_web.lap_phieu(doc)
    p, c, thieu = kq['phieu'], kq['cau'], kq['thieu']

    ok('không sửa tài liệu', doc.to_json() == truoc)
    ok('tên, lớp, số câu', (p['ten'], p['lop'], p['so_cau']) == ('Phiếu thử', 10, 8), p['so_cau'])
    ok('đoạn lý thuyết thuần không thành câu, ví dụ trong lý thuyết thì có', p['phan'][0]['ten'] == 'A. LÝ THUYẾT' and len(p['phan'][0]['cau']) == 1 and c[0]['vd'])
    ok('số câu là số in trên phiếu', [x['so'] for x in c] == [1, 1, 14, 15, 2, 3, 1, 1], [x['so'] for x in c])
    ok('chỉ số i liền mạch, khớp bảng đáp án', [x['i'] for x in c] == list(range(8)) == [x['i'] for h in p['phan'] for x in h['cau']])
    ok('Thầy chọn thắng AI', c[1]['da'] == 'C')
    ok('mã clip đi theo câu', c[1]['clip'] == 'L10-B18-C001' and p['phan'][1]['cau'][0]['clip'] == 'L10-B18-C001' and c[2]['clip'] == '')
    ok('phương án bỏ nhãn, công thức chuẩn', c[1]['pa'][0]['chu'] == '$v = 5\\mathrm{m/s}$', c[1]['pa'][0]['chu'])
    ok('hình từng phương án, hình đề, hình lời giải', all(len(x['hinh']) == 1 for x in c[2]['pa']) and len(c[2]['hinh']) == 1 and len(c[2]['hinh_giai']) == 1)
    ok('hình là data URL webp', c[2]['hinh'][0].startswith('data:image/webp;base64,'))
    ok('Đúng – Sai: ý chưa rõ để ?, không đoán', c[4]['da'] == 'ĐSĐ?' and c[4]['dung'] == [True, False, True, None], c[4]['da'])
    ok('câu ghép: dữ liệu và hình chung có ở mọi câu trong nhóm', c[4]['chung'] == c[5]['chung'] == 'Dùng chung' and len(c[5]['hinh_chung']) == 1)
    ok('phần không tên lấy tên theo dạng', p['phan'][2]['ten'] == 'TRẮC NGHIỆM ĐÚNG SAI', p['phan'][2]['ten'])
    ok('trả lời ngắn', c[6]['da'] == '2,5')
    ok('báo câu chưa có đáp án', thieu['dap_an'] == ['Câu 15 (DẠNG 1)', 'Câu 2'], thieu['dap_an'])
    ok('báo câu chưa có lời giải', thieu['loi_giai'] == ['Câu 15 (DẠNG 1)', 'Câu 3'], thieu['loi_giai'])
    ok('báo câu mất tệp hình', thieu['hinh'] == ['Câu 1 (PHẦN III)'], thieu['hinh'])
    ok('câu lớn nhất còn dưới trần Firestore', max(len(json.dumps(x, ensure_ascii=False).encode()) for x in c) < phieu_web.MAX_CAU)

    def phang(x, trong_mang=False):       # Firestore không nhận mảng nằm thẳng trong mảng
        if isinstance(x, list):
            return not trong_mang and all(phang(y, True) for y in x)
        return all(phang(y) for y in x.values()) if isinstance(x, dict) else True
    ok('không có mảng lồng mảng', phang(p) and all(phang(x) for x in c))
    luan_ = lambda giai, *y: phieu_web._dap_luan(Question(number=1, text='x', sub_items=list(y), ai_solution=giai))      # noqa: E731
    HAI = ('a) Tính lực ép.', 'b) Tìm lực ma sát.')
    ok('tự luận một đáp số', luan_('$F = 58,8$ => Đáp số: $58,8 \\mathrm{N}$') == '58,8')
    ok('bài nhiều ý: ghi đủ từng ý, không lấy ý cuối', luan_('a)\n$N = 529,2$ => Đáp số: $529,2\\mathrm{N}$\nb)\n$F = 108$ => Đáp số: $108\\mathrm{N}$', *HAI) == 'a) 529,2; b) 108',
       luan_('a)\n$N = 529,2$ => Đáp số: $529,2\\mathrm{N}$\nb)\n$F = 108$ => Đáp số: $108\\mathrm{N}$', *HAI))
    ok('nhãn ý nằm cùng dòng', luan_('a) $5$ => Đáp số: $5$ N\nb) $10$ => Đáp số: $10$ N', *HAI) == 'a) 5; b) 10')
    ok('lời giải không ghi nhãn ý: giữ thứ tự', luan_('Đáp số: 5 N\nĐáp số: 10 N', *HAI) == '5; 10', luan_('Đáp số: 5 N\nĐáp số: 10 N', *HAI))
    ok('hai đáp số trên một dòng', luan_('Đáp số: 5 N. Đáp số: 10 N') == '5; 10', luan_('Đáp số: 5 N. Đáp số: 10 N'))
    ok('thiếu đáp số một ý: để trống', luan_('a) Lực cân bằng.\nb) => Đáp số: $108$ N', *HAI) == '')
    ok('một ý còn căn, π: để trống', luan_('a) Đáp số: $2\\pi$ s\nb) Đáp số: $10$ N', *HAI) == '')
    ok('một ý có nhãn, một ý không: để trống', luan_('a) Đáp số: 5 N\nĐáp số: 10 N') == '')
    ok('chưa có lời giải', luan_('', *HAI) == '' == luan_(''))
    rong = Document(sections=[Section(type='khac', label='Dạng 3', questions=[Question(number=1)]), Section(type='trac_nghiem_lua_chon', label='TN', questions=[
        Question(number=1, options=['A. ', 'B. ', 'C. ', 'D. ']), Question(number=2, text='Chọn câu đúng', options=['A. 1', 'B. 2', 'C. 3', 'D. 4']), Question(number=3, images=[nho])])])
    L = phieu_web.lap_phieu(rong)
    ok('câu chưa gõ gì không lên web, câu chỉ có hình thì vẫn lên', [[c['so'] for c in h['cau']] for h in L['phieu']['phan']] == [[2, 3]] and L['phieu']['so_cau'] == 2
       and [c['i'] for c in L['cau']] == [0, 1], L['phieu']['phan'])
    ok('câu trống được báo đúng tên phần', L['thieu']['trong'] == ['Câu 1 (Dạng 3)', 'Câu 1 (TN)'], L['thieu']['trong'])
    ok('tài liệu trống không văng lỗi', phieu_web.lap_phieu(Document())['phieu']['so_cau'] == 0)
finally:
    for t in TEP:
        os.remove(os.path.join(IMG_DIR, t))
print(f'ĐẠT {DAT}, HỎNG {HONG}')
sys.exit(1 if HONG else 0)
