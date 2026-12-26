# -*- coding: utf-8 -*-
"""Tạo đề tương tự — giai đoạn 4: câu lí thuyết (core/dinh_tinh.py) và đổi bối cảnh (core/boi_canh.py), đi trọn đường của core/rut_khuon.py và core/de_tuong_tu.py.
AI GIẢ: không gọi mạng, không đụng dữ liệu của app. Người xét và người giải lại giả chỉ đọc chữ được gửi, tra trong bảng sự thật viết riêng ở đây.

    python test_bien_the.py
"""
import copy
import json
import os
import re
import shutil
import sys
import tempfile
import threading

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

import config
TMP = tempfile.mkdtemp(prefix='test_bien_the_')
config.DB_PATH = os.path.join(TMP, 'thu.db')
config.UPLOAD_DIR = TMP

from core import azota_export as AZ, boi_canh as BC, db, de_tuong_tu as DT, dinh_tinh as L, page_gate as PG, rut_khuon as R, tuong_tu as T
from core.document_model import Document, Image, Question, Section
db.DB_PATH = config.DB_PATH
db.init_db()

ok = fail = 0


def check(ten, dk, them=''):
    global ok, fail
    ok, fail = ok + bool(dk), fail + (not dk)
    print(('  đạt  ' if dk else '  HỎNG ') + ten + ('' if dk else f'  → {str(them)[:900]}'))


# ── bảng sự thật và AI giả ───────────────────────────────────────────────────
DUNG = {'khuc': 'Ánh sáng đổi hướng khi truyền xiên góc qua mặt phân cách hai môi trường trong suốt.', 'chiet': 'Chiết suất tuyệt đối của mọi môi trường vật chất đều lớn hơn 1.',
        'toc': 'Trong thuỷ tinh ánh sáng truyền chậm hơn trong chân không.', 'tan': 'Tần số ánh sáng không đổi khi đi từ không khí vào nước.',
        'phan': 'Góc phản xạ luôn bằng góc tới.', 'toan': 'Phản xạ toàn phần chỉ xảy ra khi ánh sáng đi tới môi trường chiết quang kém hơn.', 'soi': 'Sợi quang dẫn ánh sáng nhờ hiện tượng phản xạ toàn phần.'}
SAI = {'khuc': 'Tia sáng truyền xiên góc từ không khí vào nước thì đi thẳng, không đổi phương.', 'chiet': 'Môi trường nào càng loãng thì chiết suất tuyệt đối càng lớn.',
       'toc': 'Tốc độ ánh sáng trong nước lớn hơn trong chân không.', 'buoc': 'Bước sóng ánh sáng giữ nguyên khi đi từ không khí vào thuỷ tinh.',
       'phan': 'Khi góc tới tăng gấp đôi thì góc phản xạ giảm một nửa.', 'toan': 'Phản xạ toàn phần xảy ra với mọi góc tới khi ánh sáng đi từ nước ra không khí.',
       'don': 'Chiết suất tuyệt đối có đơn vị là mét trên giây.', 'mau': 'Chiết suất của thuỷ tinh như nhau đối với mọi ánh sáng đơn sắc.'}
THAT = {**{x: True for x in DUNG.values()}, **{x: False for x in SAI.values()}}
MD = [{'y': y, 'chu': x, 'dung': True, 'li_do': 'theo định luật'} for y, x in DUNG.items()] + [{'y': y, 'chu': x, 'dung': False, 'li_do': 'trái với định luật'} for y, x in SAI.items()]
G_TN = ('Phát biểu nào sau đây về sự khúc xạ ánh sáng là đúng?', ['A. Tia khúc xạ nằm trong mặt phẳng tới.', 'B. Góc khúc xạ luôn lớn hơn góc tới.', 'C. Góc khúc xạ luôn bằng góc tới.', 'D. Tia khúc xạ luôn vuông góc với tia tới.'], 'A')
G_DS = ('Xét sự truyền ánh sáng qua mặt phân cách giữa hai môi trường trong suốt.', ['a) Tia khúc xạ nằm trong mặt phẳng tới.', 'b) Góc khúc xạ luôn bằng góc tới.', 'c) Tia phản xạ nằm trong mặt phẳng tới.', 'd) Góc khúc xạ không phụ thuộc góc tới.'], 'ĐSĐS')
G_CAU = ('Đơn vị của áp suất là', ['A. niutơn.', 'B. paxcan.', 'C. jun.', 'D. oát.'], 'B')
THAT.update({'Tia khúc xạ nằm trong mặt phẳng tới.': True, 'Góc khúc xạ luôn bằng góc tới.': False, 'Tia phản xạ nằm trong mặt phẳng tới.': True, 'Góc khúc xạ không phụ thuộc góc tới.': False,
             'Góc khúc xạ luôn lớn hơn góc tới.': False, 'Tia khúc xạ luôn vuông góc với tia tới.': False})
CAU = [('Đại lượng nào sau đây có đơn vị là niutơn trên mét vuông?', 'Áp suất.', ['Công suất.', 'Động lượng.', 'Lực.']), ('Dụng cụ nào sau đây dùng để đo áp suất khí quyển?', 'Khí áp kế.', ['Lực kế.', 'Tốc kế.', 'Nhiệt kế.', 'Ampe kế.']),
       ('Áp suất chất lỏng tại một điểm tăng khi', 'điểm ấy ở sâu hơn.', ['điểm ấy gần mặt thoáng hơn.', 'bình chứa rộng hơn.', 'nhiệt độ phòng giảm.'])]
DAP = {L._gon(h): L._gon(d) for h, d, _ in CAU} | {L._gon(G_CAU[0]): L._gon('paxcan.')}
KHO_TN = {'giu_nguyen': '', 'ten': 'Khúc xạ ánh sáng', 'cach': 'menh_de', 'hoi_dung': 'Phát biểu nào sau đây về sự truyền ánh sáng là đúng?', 'hoi_sai': 'Phát biểu nào sau đây về sự truyền ánh sáng là sai?', 'menh_de': MD, 'cau': []}
KHO_CAU = {'giu_nguyen': '', 'ten': 'Áp suất', 'cach': 'cau', 'hoi_dung': '', 'hoi_sai': '', 'menh_de': [], 'cau': [{'hoi': h, 'dung': d, 'li_do': 'theo định nghĩa', 'sai': [{'chu': x, 'li_do': 'nhầm đại lượng'} for x in s]} for h, d, s in CAU]}


def that(s):
    k = L._gon(s)
    return next((v for x, v in THAT.items() if L._gon(x) == k), None)


class May:
    """AI giả. nham: các mệnh đề người xét hiểu ngược; mo: các mệnh đề người xét thấy mơ hồ."""

    def __init__(self, viet, nham=(), mo=(), giai_nham=''):
        self.viet, self.nham, self.mo, self.giai_nham, self.goi, self.notices, self.khoa = viet, nham, mo, giai_nham, [], [], threading.Lock()

    def used(self):
        return 'AI giả'

    def viec(self):
        return [v for v, _, _ in self.goi]

    def call(self, p):
        with self.khoa:
            self.goi.append((p[4], p[0], p[1]))
            lan = sum(v == p[4] for v, _, _ in self.goi)
        if p[4] == 'khuon':
            x = self.viet(p, lan) if callable(self.viet) else self.viet
        elif p[4] == 'soi':
            x = {'muc': [{'so': n, 'xet': self.xet(m), 'li_do': 'tra bảng'} for n, m in enumerate(re.findall(r'\[MỤC \d+\][^\n]*\n<de>\n(.*?)\n</de>', p[1], re.S), 1)]}
        else:
            x = {'cau': [self.giai(n, m) for n, m in enumerate(re.findall(r'<de>\n(.*?)\n</de>', p[1], re.S), 1)]}
        return json.dumps(x, ensure_ascii=False)

    def _md(self, s):
        v = that(s)
        if any(L._gon(x) == L._gon(s) for x in self.mo):
            return '?'
        return '?' if v is None else 'Đ' if v != any(L._gon(x) == L._gon(s) for x in self.nham) else 'S'

    def _pa(self, hoi, pa):
        """Từng phương án có trả lời đúng câu hỏi không."""
        if L._gon(hoi) in DAP:
            return ''.join('Đ' if L._gon(x) == DAP[L._gon(hoi)] else 'S' for x in pa)
        nguoc = L._cuc(hoi) == 'sai'
        return ''.join({'?': '?', 'Đ': 'S' if nguoc else 'Đ', 'S': 'Đ' if nguoc else 'S'}[self._md(x)] for x in pa)

    def xet(self, m):
        d = m.split('\n')
        pa = [x[3:] for x in d if re.match(r'[A-E]\. ', x)]
        return self._pa(d[0], pa) if pa else self._md(m)

    def giai(self, n, m):
        d = m.split('\n')
        pa, y = [x[3:] for x in d if re.match(r'[A-D]\. ', x)], [x[3:] for x in d if re.match(r'[a-d]\) ', x)]
        if y:
            return {'so': n, 'giai': '', 'o': [], 'chon': ''.join(self._md(x) for x in y), 'nghi_van': ''}
        s = self._pa(d[0], pa)
        chon = 'ABCD'[s.index('Đ')] if 'Đ' in s else '?'
        if self.giai_nham and self.giai_nham in m:
            chon = 'ABCD'[('ABCD'.index(chon) + 1) % 4]
        return {'so': n, 'giai': '', 'o': [{'bt': '', 'gt': x} for x in s], 'chon': chon, 'nghi_van': ''}


def cau(g, qid='q1', kieu='trac_nghiem_lua_chon', **kw):
    return Question(id=qid, number=1, text=g[0], options=g[1] if kieu != 'dung_sai' else [], sub_items=g[1] if kieu == 'dung_sai' else [], correct_answer=g[2], **kw)


def tl(*qs, kieu='trac_nghiem_lua_chon'):
    return Document(title='Thử', grade=11, sections=[Section(type=kieu, label='PHẦN I', questions=list(qs))])


def rut(doc, may, qid='q1', f=BC.rut, **kw):
    ra = list(f(doc, qid, route=may, ly_thuyet=True, **kw))
    return ra[-1], ra


D_TN, D_DS, D_CAU = tl(cau(G_TN)), tl(cau(G_DS, kieu='dung_sai'), kieu='dung_sai'), tl(cau(G_CAU))

print('A. Câu nào nhận làm câu lí thuyết')
check('mặc định câu lí thuyết vẫn giữ nguyên, có lí do', R.xet(D_TN, 'q1')[0] is None and 'không có con số' in R.xet(D_TN, 'q1')[2], R.xet(D_TN, 'q1'))
check('Thầy bật thì nhận trắc nghiệm và Đúng–Sai không có số liệu', all(R.xet(d, 'q1', None, True)[0]['dinh_tinh'] for d in (D_TN, D_DS, D_CAU)))
check('số chỉ nằm ở phương án ("đơn vị", "bao nhiêu loại") cũng là câu lí thuyết', R.xet(tl(cau(('Điện tích của electron có giá trị là', ['A. $-1,6.10^{-19}$ C.', 'B. $1,6.10^{-19}$ C.', 'C. $9,1.10^{-31}$ C.', 'D. $0$ C.'], 'A'))), 'q1', None, True)[0].get('dinh_tinh'))
o = R.xet(tl(Question(id='q1', number=1, text='Giải thích vì sao bầu trời có màu xanh.'), kieu='tu_luan'), 'q1', None, True)
check('tự luận, trả lời ngắn lí thuyết: giữ câu gốc, nói lí do', o[0] is None and 'giữ câu gốc' in o[2], o)
o = R.xet(tl(cau(G_TN, images=[Image(filename='khong.png')])), 'q1', None, True)
check('câu lí thuyết có hình: không soạn', o[0] is None and o[2], o)
o = R.xet(tl(cau(('Một vật khối lượng 2 kg rơi từ độ cao 5 m. Lấy $g = 10\\mathrm{m/s}^2$. Tốc độ chạm đất là', ['A. 10 m/s.', 'B. 5 m/s.', 'C. 20 m/s.', 'D. 15 m/s.'], 'A'))), 'q1', None, True)
check('câu có số liệu vẫn đi đường đổi số', o[0] and 'dinh_tinh' not in o[0])
check('hai đường không dùng chung khoá trong kho', len({R.bam_cau({**R.xet(D_TN, 'q1', None, True)[0], 'dinh_tinh': x}) for x in (True, False)}) == 2)

for ten, q, mong in (('ý "bằng 0"', cau(('Xét định luật 2 Newton.', ['a) Hợp lực tác dụng lên vật bằng 0.', 'b) Gia tốc cùng hướng với hợp lực.', 'c) Khối lượng càng lớn càng khó đổi vận tốc.', 'd) Khoảng cách tăng gấp đôi thì lực giảm.'], 'SĐĐĐ'), kieu='dung_sai'), True),
                     ('"hai điện tích" và "bằng 0"', cau(('Phát biểu nào về lực tương tác giữa hai điện tích điểm đứng yên là đúng?', ['A. Lực luôn bằng 0.', 'B. Lực phụ thuộc môi trường.', 'C. Lực luôn là lực đẩy.', 'D. Lực không phụ thuộc khoảng cách.'], 'B')), True),
                     ('tỉ số "gấp hai lần"', cau(('Khi khoảng cách giữa hai điện tích tăng gấp hai lần thì lực tương tác', ['A. giảm 4 lần.', 'B. giảm 2 lần.', 'C. tăng 4 lần.', 'D. tăng 2 lần.'], 'A')), False),
                     ('một ý có số liệu', cau(('Xét một vật rơi tự do.', ['a) Vật rơi 5 m mất 1 s.', 'b) Gia tốc không đổi.', 'c) Vận tốc tăng dần.', 'd) Động năng giảm dần.'], 'ĐĐĐS'), kieu='dung_sai'), False)):
    o = R.xet(tl(q, kieu='dung_sai' if q.sub_items else 'trac_nghiem_lua_chon'), 'q1', None, True)[0]
    check(f'câu có {ten}: ' + ('soạn như câu lí thuyết' if mong else 'đi đường đổi số'), bool(o and o.get('dinh_tinh')) == mong and bool(o), o and o['text'])

for de_ in ('Khi vật có li độ bằng nửa biên độ thì tỉ số giữa động năng và thế năng là', 'Sau ba chu kì bán rã, tỉ số giữa số hạt nhân còn lại và ban đầu là', 'Ba điện trở giống nhau mắc song song. Điện trở tương đương bằng', 'Khoảng cách từ vân trung tâm đến vân sáng bậc ba bằng', 'Theo mẫu nguyên tử Bohr, tỉ số bán kính quỹ đạo dừng ở mức 4 và ở mức 2 là'):
    o = R.xet(tl(cau((de_, ['A. 3.', 'B. 1/3.', 'C. 4.', 'D. 2.'], 'A'))), 'q1', None, True)[0]
    check(f'"{de_[:44]}…": dữ kiện viết bằng chữ, đi đường đổi số', bool(o) and not o.get('dinh_tinh'), o and o.get('dinh_tinh'))
for de_, pa_ in (('Hai dao động ngược pha khi độ lệch pha bằng', ['A. $2k\\pi$.', 'B. $(2k+1)\\pi$.', 'C. $k\\pi$.', 'D. 0.']), ('Biên độ tổng hợp của hai dao động cùng pha là', ['A. $A_1 + A_2$.', 'B. $A_1 - A_2$.', 'C. $A_1A_2$.', 'D. $A_1/A_2$.']),
                 ('Theo định luật thứ ba của Newton, lực và phản lực', ['A. $\\vec{F}_{12} = -\\vec{F}_{21}$.', 'B. cùng đặt vào một vật.', 'C. cân bằng nhau.', 'D. cùng chiều.']), ('Trong sóng dừng, khoảng cách giữa hai nút sóng liên tiếp bằng', ['A. một nửa bước sóng.', 'B. một bước sóng.', 'C. 2 lần bước sóng.', 'D. một phần tư bước sóng.']), ('Hai nguồn kết hợp là hai nguồn dao động', ['A. cùng tần số.', 'B. cùng biên độ.', 'C. cùng pha.', 'D. cùng phương.'])):
    o = R.xet(tl(cau((de_, pa_, 'A'))), 'q1', None, True)[0]
    check(f'"{de_[:44]}…": câu lí thuyết', bool(o) and o.get('dinh_tinh'), o)

print('B. Lắp kho mệnh đề')
g_tn, g_ds, g_cau = (R.xet(d, 'q1', None, True)[0] for d in (D_TN, D_DS, D_CAU))
kh, nhac = R.lap_khuon(copy.deepcopy(KHO_TN), g_tn, 'ma')
check('đủ 15 mệnh đề, câu hỏi hai chiều', len(kh['menh_de']) == 15 and set(kh['hoi']) == {'dung', 'sai'} and not nhac, (len(kh['menh_de']), nhac))
hong = [{'y': 'a', 'chu': x, 'dung': True, 'li_do': ''} for x in ('Tia khúc xạ nằm trong mặt phẳng tới', 'Cả hai phát biểu ở trên đều đúng.', 'Theo hình vẽ, góc tới lớn hơn góc khúc xạ.', 'Công thức $n = \\frac{c}{v là đúng.', '')] + [{'y': 'b', 'chu': 'Ánh sáng là sóng.', 'dung': 'Đ'}]
kh2, nhac = R.lap_khuon({**copy.deepcopy(KHO_TN), 'menh_de': MD + hong}, g_tn, 'ma')
check('bỏ mệnh đề chép câu gốc, nhắc hình, nhắc câu khác, hỏng công thức, trống, thiếu nhãn', len(kh2['menh_de']) == 15 and 'bỏ 6 mục' in nhac[0], (len(kh2['menh_de']), nhac))
try:
    R.lap_khuon({**KHO_TN, 'hoi_sai': 'Phát biểu nào sau đây là đúng?'}, g_tn, 'ma')
    o = ''
except T.LoiKhuon as e:
    o = str(e)
check('câu dẫn "hỏi phát biểu sai" mà lại hỏi đúng: trả lại', 'hoi_sai' in o, o)
x = copy.deepcopy(KHO_TN)
x['menh_de'] += [{'y': 'khac_han', 'chu': 'Tốc độ ánh sáng trong nước nhỏ hơn trong chân không.', 'dung': True, 'li_do': ''}]
kh3 = R.lap_khuon(x, g_tn, 'ma')[0]
yy = {m['chu']: m['y'] for m in kh3['menh_de']}
check('mệnh đề đúng và bản sai gần giống nhau bị gộp về một ý dù AI ghi hai mã', yy['Tốc độ ánh sáng trong nước nhỏ hơn trong chân không.'] == yy[SAI['toc']], yy)
x = copy.deepcopy(KHO_TN)
x['menh_de'] += [{'y': 'z1', 'chu': 'Khi góc tới tăng dần từ 0 thì góc khúc xạ của tia sáng truyền từ không khí vào nước cũng tăng dần theo.', 'dung': True, 'li_do': ''}, {'y': 'z2', 'chu': 'Khi góc tới tăng dần từ 0 thì góc khúc xạ của tia sáng truyền từ không khí vào nước cũng giảm dần theo.', 'dung': False, 'li_do': ''}]
kh5 = R.lap_khuon(x, g_tn, 'ma')[0]
check('hai mệnh đề chỉ khác một chữ mà một đúng một sai: giữ cả hai, coi là cùng ý', len(kh5['menh_de']) == 17 and kh5['menh_de'][-1]['y'] == kh5['menh_de'][-2]['y'], len(kh5['menh_de']))
x = copy.deepcopy(KHO_TN)
x['menh_de'] += [{'y': 'ct', 'chu': 'Hệ thức của định luật khúc xạ là $n_1\\sin i = n_2\\sin r$.', 'dung': True, 'li_do': '$\\frac{\\sin i}{\\sin r}$ không đổi'}, {'y': 'ct2', 'chu': 'Chiết suất tính bằng $n = \\frac{v}{c$.', 'dung': False, 'li_do': ''}]
kh4, nhac = R.lap_khuon(x, g_tn, 'ma')
check('mệnh đề có công thức viết đúng thì giữ, công thức thiếu ngoặc thì bỏ', len(kh4['menh_de']) == 16 and any('n_1' in m['chu'] for m in kh4['menh_de']) and 'công thức hỏng' in nhac[0], (len(kh4['menh_de']), nhac))
k = R.mo(kh)
ds = R.sinh_nhieu(k, 40)
check('ghép được nhiều câu, không câu nào có hai mệnh đề cùng ý', 6 <= len(ds) == k.so_bo() <= L.TOI_DA and all(len({next(m['y'] for m in kh['menh_de'] if m['chu'] == o[3:]) for o in c['options']}) == 4 for c in ds), len(ds))
sai_ds = []
for c in ds:
    d = [that(o[3:]) for o in c['options']]
    can = L._cuc(c['text']) == 'dung'
    if d.count(can) != 1 or 'ABCD'[d.index(can)] != c['correct_answer'] or AZ.ai_mcq(c['ai_solution']) != c['correct_answer'] or PG.doc_problems([c['text'], *c['options'], *c['ai_solution'].split('\n')]):
        sai_ds.append(c)
check('mọi câu ghép ra có đúng một phương án đúng, chữ cái và lời giải khớp bảng sự thật', not sai_ds, sai_ds[:1])
check('có cả câu hỏi phát biểu đúng lẫn phát biểu sai; chữ cái đáp án không dồn một chỗ', len({c['text'] for c in ds}) == 2 and len({c['correct_answer'] for c in ds}) >= 3, [c['correct_answer'] for c in ds])
bo = [{o[3:] for o in c['options']} for c in ds]
check('hai câu bất kì chung nhau không quá hai mệnh đề', all(len(a & b) <= 2 for i, a in enumerate(bo) for b in bo[:i]))
check('sinh lại ra y hệt', json.dumps(R.sinh_nhieu(R.mo(copy.deepcopy(kh)), 40), ensure_ascii=False) == json.dumps(ds, ensure_ascii=False))
kd = R.mo(R.lap_khuon(copy.deepcopy(KHO_TN), g_ds, 'ma')[0])
a, b = R.sinh_nhieu(kd, 20, 0, 'goc'), R.sinh_nhieu(kd, 20, R.HAT_TRON, 'tron')
check('câu Đúng–Sai: giữ mẫu của câu gốc, hoặc trộn mà không bao giờ cả bốn ý giống nhau; câu dẫn giữ nguyên', a and b and all(c['correct_answer'] == 'ĐSĐS' for c in a) and all(len(set(c['correct_answer'])) == 2 for c in b) and all(c['text'] == G_DS[0] for c in a + b), [c['correct_answer'] for c in b])
check('Đúng–Sai: bốn chữ Đ/S, lời giải từng ý khớp bảng sự thật', all(''.join('Đ' if that(y[3:]) else 'S' for y in c['sub_items']) == c['correct_answer'] == AZ.tf_str(AZ.ai_tf(c['ai_solution'])) for c in a + b), a[0]['ai_solution'])
kc = R.mo(R.lap_khuon(copy.deepcopy(KHO_CAU), g_cau, 'ma')[0])
c3 = R.sinh_nhieu(kc, 9)
check('câu hỏi một điều cụ thể: ba bộ ra ba câu, đủ bốn phương án, đúng đáp án', len(c3) == 3 and all(len(c['options']) == 4 and L._gon(next(o for o in c['options'] if o[0] == c['correct_answer'])[3:]) == DAP[L._gon(c['text'])] for c in c3), c3)
kq = R.thu(R.lap_khuon({**KHO_TN, 'menh_de': MD[:3] + MD[7:10]}, g_tn, 'ma')[0], g_tn)
check('kho ít ý quá: báo thiếu gì, không cho qua', kq['trang_thai'] == 'loi' and 'ý khác nhau' in kq['loi'][0], kq)
check('AI bảo giữ nguyên thì giữ, kèm lí do', R.thu(R.lap_khuon({**KHO_TN, 'giu_nguyen': 'câu gốc có hai đáp án'}, g_tn, 'ma')[0], g_tn)['nhac'] == ['câu gốc có hai đáp án'])
for x in (None, [], {'menh_de': 'x', 'cach': 3}, {'cach': 'cau', 'cau': [{'hoi': 1, 'dung': None, 'sai': 'x'}]}, {'menh_de': [None, {'chu': 5}]}):
    try:
        R.lap_khuon(x, g_tn, 'ma')
        o = 'không báo lỗi'
    except T.LoiKhuon:
        o = ''
    check(f'câu trả lời sai cấu trúc {str(x)[:40]}: báo lỗi gọn, không làm app dừng', not o, o)

x = {**copy.deepcopy(KHO_CAU), 'cau': [{'hoi': 'Trong hệ SI, đơn vị của động lượng là đơn vị nào?', 'dung': 'kg.m/s', 'li_do': '', 'sai': [{'chu': y, 'li_do': ''} for y in ('N/s', 'mW', 'jun')]},
                                       {'hoi': 'Công thức nào sau đây là công thức tính động lượng?', 'dung': 'p = mv', 'li_do': '', 'sai': [{'chu': y, 'li_do': ''} for y in ('p = mv²', 'F = ma', 'A.s')]},
                                       {'hoi': 'Dụng cụ nào đo hiệu điện thế?', 'dung': 'vôn kế', 'li_do': '', 'sai': [{'chu': y, 'li_do': ''} for y in ('Ampe kế', 'ôm kế', 'oát kế')]}]}
c = R.lap_khuon(x, g_cau, 'ma')[0]['cau']
check('đơn vị, kí hiệu gõ trần không bị viết hoa, "A.s" không bị coi là nhãn A; chữ thường thì viết hoa đều', [c[0]['dung'], c[1]['dung'], c[1]['sai'][2]['chu'], c[2]['dung'], c[2]['sai'][1]['chu']] == ['kg.m/s.', 'p = mv.', 'A.s.', 'Vôn kế.', 'Ôm kế.'], c)
for vao, ra_ in ((['năm ánh sáng', 'Kilômét', 'Hải lí', 'Mét'], 'Năm'), (['ở vị trí cân bằng', 'Tại biên dương', 'Tại biên âm', 'Tại mọi vị trí'], 'Ở'), (['mgh', 'Mv', 'F.s', 'Kx'], 'mgh')):
    x = {**copy.deepcopy(KHO_CAU), 'cau': [{'hoi': f'Câu hỏi thử về {vao[0]} là gì?', 'dung': vao[0], 'li_do': '', 'sai': [{'chu': y, 'li_do': ''} for y in vao[1:]]}]}
    c = R.lap_khuon(x, g_cau, 'ma')[0]['cau'][0]
    check(f'phương án "{vao[0]}" → "{ra_}…": đáp án không lộ vì chữ hoa, kí hiệu không bị viết hoa', c['dung'].startswith(ra_), c)
check('nhãn dính liền chữ vẫn gỡ được', L._cau_chu('B.Công suất') == 'Công suất.' and L._cau_chu('A.s') == 'A.s.' and L._cau_chu('A.giờ') == 'A.giờ.' and L._cau_chu('A.cos(ωt)') == 'A.cos(ωt).' and L._cau_chu('D. Động lượng') == 'Động lượng.')
for hoi, mong in (('Phát biểu nào sau đây sai khi nói về ánh sáng?', 'sai'), ('Chọn phát biểu sai về ánh sáng.', 'sai'), ('Phát biểu nào chưa đúng?', 'sai'), ('Phát biểu nào sau đây là không chính xác?', 'sai'), ('Loại sai số nào sau đây do dụng cụ?', 'dung'), ('Phát biểu nào sau đây là đúng?', 'dung')):
    check(f'"{hoi}" là hỏi phát biểu {mong}', L._cuc(hoi) == mong)

print('C. Người xét độc lập')
may = May(KHO_TN)
kq, ev = rut(D_TN, may)
check('đi trọn đường: soạn một lượt, xét một lượt', kq['trang_thai'] == 'dat' and may.viec() == ['khuon', 'soi'] and kq['luot'] == 1, (kq, may.viec()))
soi = may.goi[1][2]
check('người xét không thấy nhãn, lí do, đáp án câu gốc', not re.search(r'theo định luật|trái với|"dung"|đáp án|true|false', soi, re.I), soi[:300])
vt = [i for i, s in enumerate(re.findall(r'mệnh đề\n<de>\n(.*?)\n</de>', soi, re.S)) if that(s)]
check('thứ tự mệnh đề gửi người xét đã xáo, không dồn câu đúng lên trước', vt != list(range(len(vt))), vt)
check('mở lại câu ấy: 0 lượt AI', rut(D_TN, May(None))[0]['tu_kho'])
nham = [DUNG['toan'], SAI['mau']]
may = May(KHO_TN, nham=nham, mo=[DUNG['chiet']])
kq, _ = rut(D_TN, may, force=True)
kh = db.get_khuon(kq['bam'])['khuon']
check('mệnh đề hai bên xét khác nhau hoặc bên xét thấy mơ hồ thì bỏ', kq['trang_thai'] == 'dat' and len(kh['menh_de']) == 12 and not {m['chu'] for m in kh['menh_de']} & {*nham, DUNG['chiet']}, len(kh['menh_de']))
check('có báo đã bỏ mấy mục', any('bỏ 3 mục' in x for x in kq['nhac']), kq['nhac'])
sai_goc = tl(cau((*G_TN[:2], 'B')))
may = May(KHO_TN)
kq, _ = rut(sai_goc, may, force=True)
check('kho đang tốt mà đáp án câu gốc bị sửa thành sai: báo ngay, 0 lượt AI', kq['trang_thai'] == 'loi' and kq['goc_lech'] and 'đề ghi đáp án B, AI xét lại chọn A' in kq['loi'][0] and not may.viec(), (kq['loi'], may.viec()))
g_moi = ('Trong các phát biểu sau về khúc xạ, phát biểu nào đúng?', G_TN[1], 'B')
may = May(KHO_TN)
kq, _ = rut(tl(cau(g_moi)), may)
check('câu mới gặp mà đáp án ghi sai: dừng sau một lượt soạn, một lượt xét, không hỏi AI lần hai', kq['trang_thai'] == 'loi' and kq['goc_lech'] and may.viec() == ['khuon', 'soi'], (kq['loi'], may.viec()))
may = May(None)
check('mở lại vẫn báo lệch, 0 lượt AI', rut(tl(cau(g_moi)), may)[0].get('goc_lech') and not may.viec())
check('sửa đúng đáp án thì dùng kho đã soạn, 0 lượt AI', rut(tl(cau((*g_moi[:2], 'A'))), may)[0]['trang_thai'] == 'dat' and not may.viec())
kq, _ = rut(D_TN, May(None))
check('Thầy sửa lại đáp án câu gốc: dùng tiếp kho đã soạn, 0 lượt AI', kq['trang_thai'] == 'dat' and kq['tu_kho'], kq)
kq, _ = rut(tl(cau((*G_DS[:2], 'ĐĐĐS'), kieu='dung_sai'), kieu='dung_sai'), May(KHO_TN))
check('câu Đúng–Sai gốc sai một ý: chỉ đúng ý ấy', 'ý b: đề ghi Đúng, AI xét lại thấy Sai' in kq['loi'][0], kq['loi'])


def hai_lan(p, lan):
    return {**KHO_TN, 'menh_de': MD[:3] + MD[7:10]} if lan == 1 else KHO_TN


may = May(hai_lan)
kq, _ = rut(tl(cau(('Phát biểu nào sau đây về hiện tượng khúc xạ là đúng?', *G_TN[1:]))), may)
check('kho thiếu thì hỏi lại đúng một lần, kèm chỗ thiếu', kq['trang_thai'] == 'dat' and kq['luot'] == 2 and 'ý khác nhau' in may.goi[1][2], (kq, may.viec()))


class Dut(May):
    def call(self, p):
        if p[4] == 'soi':
            raise RuntimeError('mất mạng')
        return super().call(p)


d2 = tl(cau(('Phát biểu nào dưới đây về khúc xạ ánh sáng là đúng?', *G_TN[1:])))
try:
    rut(d2, Dut(KHO_TN))
    o = 'không báo'
except RuntimeError:
    o = ''
may = May(KHO_TN)
kq, _ = rut(d2, may)
check('mất mạng lúc đang xét: kho đã trả tiền không mất, lần sau chỉ xét lại', not o and kq['trang_thai'] == 'dat' and may.viec() == ['soi'], (o, may.viec(), kq['loi']))

class XetLa(May):
    """Người xét trả lời theo một hàm riêng: nhận danh sách mục đã xét đúng, trả danh sách khác."""

    def __init__(self, viet, bien):
        super().__init__(viet)
        self.bien = bien

    def call(self, p):
        s = super().call(p)
        return json.dumps({'muc': self.bien(json.loads(s)['muc'], self.viec().count('soi'), p[1])}, ensure_ascii=False) if p[4] == 'soi' else s


dem_g = iter(range(1, 99))
moi_g = lambda da='A': tl(cau((f'Phát biểu nào sau đây về khúc xạ ánh sáng là đúng (bản {chr(96 + next(dem_g))})?', G_TN[1], da)))  # noqa: E731
la_goc = lambda chu, n: 'câu hỏi' in re.findall(r'\[MỤC \d+\] ([^\n]*)', chu)[n - 1]  # noqa: E731
for ten, bien, tt, chu in (
        ('câu gốc không phương án nào đúng', lambda ds, l, p: [{**x, 'xet': 'SSSS'} if la_goc(p, x['so']) else x for x in ds], 'loi', 'không thấy phương án nào đúng'),
        ('câu gốc hai phương án cùng đúng', lambda ds, l, p: [{**x, 'xet': 'ĐĐSS'} if la_goc(p, x['so']) else x for x in ds], 'loi', 'chọn A, B'),
        ('câu gốc còn mơ hồ', lambda ds, l, p: [{**x, 'xet': '????'} if la_goc(p, x['so']) else x for x in ds], 'dat', 'chưa xác nhận được đáp án của câu gốc')):
    kq = rut(moi_g(), XetLa(KHO_TN, bien))[0]
    check(f'người xét thấy {ten} → {tt}, có nói ra', kq['trang_thai'] == tt and chu in '; '.join(kq['loi'] + kq['nhac']), (kq['trang_thai'], kq['loi'], kq['nhac']))
may = XetLa(KHO_TN, lambda ds, l, p: ds[:6] if l == 1 else ds)
kq = rut(moi_g(), may)[0]
check('câu trả lời xét bị cắt giữa chừng: hỏi nốt mục thiếu, không soạn lại, không bỏ oan mệnh đề', kq['trang_thai'] == 'dat' and may.viec() == ['khuon', 'soi', 'soi'] and may.goi[2][2].count('[MỤC') == 10 and not kq['nhac'], (may.viec(), kq['nhac'], may.goi[-1][2].count('[MỤC')))
d_ = moi_g()
may = XetLa(KHO_TN, lambda ds, l, p: [{**x, 'so': x['so'] - 1} for x in ds])
kq = rut(d_, may)[0]
check('người xét đánh số lệch: không tin lượt ấy, kho giữ lại chờ xét', kq['trang_thai'] == 'loi' and kq['cho_soi'], kq)
may = May(KHO_TN)
check('   … lần sau chỉ xét lại', rut(d_, may)[0]['trang_thai'] == 'dat' and may.viec() == ['soi'], may.viec())
x = copy.deepcopy(KHO_TN)
x['menh_de'] += [{'y': 'kc', 'chu': 'Chiết suất của nước bằng chiết suất của kim cương.', 'dung': True, 'li_do': ''}]
for ghi in ('Không đúng', 'Chưa đúng', 'Đúng một phần', 'Mơ hồ, chưa chắc đúng', 'Sai.'):
    kq = rut(moi_g(), XetLa(x, lambda ds, l, p: [{**y, 'xet': ghi} if 'kim cương' in re.findall(r'<de>\n(.*?)\n</de>', p, re.S)[y['so'] - 1] else y for y in ds]))[0]
    check(f'người xét ghi "{ghi}": mệnh đề bị bỏ', kq['trang_thai'] == 'dat' and 'kim cương' not in json.dumps(db.get_khuon(kq['bam'])['khuon'], ensure_ascii=False), kq['nhac'])
check('ghi "Đúng", "Đ, S, S, S", "A: Đ B: S C: S D: S" vẫn đọc được', [L._doc_xet(*z) for z in (('Đúng', 1), ('Đ, S, S, S', 4), ('A: Đ B: S C: S D: S', 4), ('ĐSS', 4), ('đúng sai', 1), ('Sai, Đúng, Sai, Sai', 4), ('[S, Đ, S, S]', 4), ('"SĐSS"', 4), ('1-S, 2-Đ, 3-S, 4-S', 4), ('Đ (vì công suất đo bằng oát)', 1), ('Đúng, vì động năng tăng', 1), ('không đúng', 1), ('chưa đúng hẳn', 1), ('Đúng nhưng chưa đủ', 1))]
      == ['Đ', 'ĐSSS', 'ĐSSS', '', '?', 'SĐSS', 'SĐSS', 'SĐSS', 'SĐSS', 'Đ', 'Đ', 'S', '?', '?'])
for sua_, ten in ((lambda ds: ds + [{'so': 99, 'xet': 'Đ', 'li_do': ''}], 'thừa một mục lạ'), (lambda ds: ds + [ds[2]], 'nhắc lại một mục'), (lambda ds: [{**x, 'so': f'MỤC {x["so"]}'} for x in ds], 'ghi số mục bằng chữ'), (lambda ds: ds + [{'so': None, 'xet': 'S'}], 'có mục không số')):
    may = XetLa(KHO_TN, lambda ds, l, p, f=sua_: f(ds))
    kq = rut(moi_g(), may)[0]
    check(f'người xét {ten}: vẫn dùng được, không hỏi lại', kq['trang_thai'] == 'dat' and may.viec() == ['khuon', 'soi'], (kq['loi'], may.viec()))
for xet_, tt, chu in (('SĐS?', 'loi', 'AI xét lại chọn B'), ('ĐĐS?', 'loi', 'AI xét lại chọn A, B'), ('S?SS', 'loi', 'phương án A không đúng'), ('Đ?SS', 'dat', 'chưa xác nhận được')):
    kq = rut(moi_g(), XetLa(KHO_TN, lambda ds, l, p, v=xet_: [{**x, 'xet': v} if la_goc(p, x['so']) else x for x in ds]))[0]
    check(f'người xét ghi câu gốc "{xet_}" khi đề ghi A → {tt}', kq['trang_thai'] == tt and chu in '; '.join(kq['loi'] + (kq.get('can_doc') or [])), (kq['trang_thai'], kq['loi'], kq.get('can_doc')))
d_ = moi_g()
kq = rut(d_, XetLa(KHO_TN, lambda ds, l, p: [{**x, 'xet': '????'} if la_goc(p, x['so']) else x for x in ds]))[0]
check('mở lại vẫn nhắc Thầy xem đáp án câu gốc, bảng cả đề cũng nhắc', 'chưa xác nhận' in str(rut(d_, May(None))[0].get('can_doc')) and 'chưa xác nhận' in DT.xem(d_, True)['muc'][0]['li_do'])


class DutXet(May):
    def __init__(self, viet, lay):
        super().__init__(viet)
        self.lay = lay

    def call(self, p):
        s = super().call(p)
        if p[4] == 'soi':
            if self.lay and self.viec().count('soi') == 1:
                return json.dumps({'muc': json.loads(s)['muc'][:self.lay]}, ensure_ascii=False)
            raise RuntimeError('mất mạng')
        return s


def thu_dut(d, may):
    try:
        rut(d, may)
    except RuntimeError:
        pass


d_ = moi_g()
thu_dut(d_, DutXet(KHO_TN, 10))
rut(d_, may := May(KHO_TN))
check('xét được 10 mục thì mất mạng ở lượt hỏi nốt: lần sau chỉ hỏi phần còn lại', may.viec() == ['soi'] and may.goi[0][2].count('[MỤC') < 10, may.goi and may.goi[0][2].count('[MỤC'))
d_ = moi_g('B')
thu_dut(d_, DutXet(KHO_TN, 0))
kq = rut(d_, may := May(KHO_TN))[0]
check('kho chờ xét, lần sau xét ra câu gốc sai đáp án: dừng luôn, không soạn lại', kq.get('goc_lech') and may.viec() == ['soi'], (kq['loi'], may.viec()))
check('   … mở lần nữa: 0 lượt', rut(d_, may := May(None))[0].get('goc_lech') and not may.viec())
d_ = moi_g()
kq = rut(d_, May(KHO_TN))[0]
b_ = kq['bam']
truoc_ = [c['text'] + c['correct_answer'] for c in R.sinh_dot(b_, 0, 'goc')['cau']]
db.save_kiem(b_, {'0.0': {'kq': 'khop', 'chu': '', 'khuon': R.mo(db.get_khuon(b_)['khuon']).bam, 'de': 2}})
d_.sections[0].questions[0].correct_answer, d_.sections[0].questions[0].ai_solution = '', '=> Chọn A'
rut(d_, may := May(None))
check('đáp án câu trắc nghiệm vừa đổi chỗ ghi: kho và kết quả giải lại còn nguyên', not may.viec() and [c['text'] + c['correct_answer'] for c in R.sinh_dot(b_, 0, 'goc')['cau']] == truoc_ and (db.get_khuon(b_)['kiem'] or {}).get('0.0', {}).get('de') == 2)
d_ = moi_g()
may = May({'giu_nguyen': 'Đáp án giáo viên ghi là A không đúng'})
rut(d_, may)
d_.sections[0].questions[0].correct_answer = 'A'
check('AI từ chối vì đáp án gốc, đáp án chưa sửa: không hỏi lại', rut(d_, may := May(KHO_TN))[0]['trang_thai'] == 'giu_nguyen' and not may.viec())
d_.sections[0].questions[0].correct_answer = 'C'
check('   … Thầy sửa đáp án: hỏi lại', DT.xem(d_, True)['muc'][0]['tt'] == 'moi' and rut(d_, may := May(KHO_TN))[0].get('goc_lech') and may.viec() == ['khuon', 'soi'], may.viec())
d_ = tl(cau((G_DS[0] + ' Góc tới khác 0.', G_DS[1], ''), kieu='dung_sai'), kieu='dung_sai')
rut(d_, May(KHO_TN))
b_ = db.get_khuon(R.bam_cau(R.xet(d_, 'q1', None, True)[0]))
db.save_kiem(b_['bam'], {f'{h_}.0': {'kq': 'khop', 'chu': '', 'khuon': R.mo(b_['khuon']).bam, 'de': None} for h_ in ('0', R.HAT_TRON)})
d_.sections[0].questions[0].correct_answer = 'ĐSĐS'
kq = rut(d_, may := May(None))[0]
check('đáp án câu Đúng–Sai điền sau: kết quả giải lại của câu trộn còn, của câu giữ mẫu cũ thì bỏ', list(db.get_khuon(b_['bam'])['kiem'] or {}) == [f'{R.HAT_TRON}.0'], db.get_khuon(b_['bam'])['kiem'])
ds = R.sinh_dot(kq['bam'], 0, 'goc')
check('đáp án câu Đúng–Sai điền sau: "giữ như câu gốc" theo đúng đáp án vừa điền, 0 lượt AI', not may.goi and all(c['correct_answer'] == 'ĐSĐS' == c['da_goc'] for c in ds['cau']), [c['correct_answer'] for c in ds['cau']])
d_ = tl(cau((G_DS[0], ['a) Tia khúc xạ nằm trong mặt phẳng tới.', 'b) Tia phản xạ nằm trong mặt phẳng tới.', 'c) Tia tới nằm trong mặt phẳng tới.', 'd) Tia sáng truyền thẳng trong môi trường đồng tính.'], 'ĐĐĐĐ'), kieu='dung_sai'), kieu='dung_sai')
THAT.update({'Tia tới nằm trong mặt phẳng tới.': True, 'Tia sáng truyền thẳng trong môi trường đồng tính.': True})
kq = rut(d_, may := May(KHO_TN, nham=[DUNG['toan'], DUNG['soi'], DUNG['phan']]))[0]
a, b = R.sinh_dot(kq['bam'], 0, 'goc'), R.sinh_dot(kq['bam'], 0, 'tron')
check('câu gốc ĐĐĐĐ: ít câu giữ mẫu nhưng trộn lại thì đủ, không bị loại oan, đếm đúng theo từng mẫu', kq['trang_thai'] == 'dat' and may.viec() == ['khuon', 'soi'] and a['so_bo'] < 3 and a['het'] and b['so_bo'] > 6 and not b['het'], (kq['loi'], a['so_bo'], b['so_bo']))

print('D. Giải lại câu đã ghép')
bam = rut(D_TN, May(KHO_TN), force=True)[0]['bam']
d = R.sinh_dot(bam)
check('gói câu mới đủ mục cho giao diện, có nhãn câu AI soạn', d['cau'][0]['ly_thuyet'] and d['cau'][0]['nhan'][0]['loai'] == 'ai_soan' and d['cau'][0]['to_goc']['text'] == G_TN[0] and d['goc']['options'] == G_TN[1] and not d['co_ds'])
may = May(None)
kq = R.kiem_dot(bam, 0, route=may)['kiem']
check('giải lại bốn câu một lượt, khớp cả', len(kq) == 4 and all(x['kq'] == 'khop' for x in kq.values()) and may.viec() == ['kiem'], kq)
check('phiếu không lộ đáp án, có dặn xét riêng từng phương án', 'xét RIÊNG từng phương án' in may.goi[0][2] and 'Chọn' not in may.goi[0][2] and 'theo định luật' not in may.goi[0][2])
m = R.muc_cua(R.mo(db.get_khuon(bam)['khuon']), d['cau'][0]['nguon_goc'])[0]
da = d['cau'][0]['correct_answer']
khac = next(x for x in 'ABCD' if x != da)
o4 = lambda *dung: [{'bt': '', 'gt': 'Đ' if x in dung else 'S'} for x in 'ABCD']  # noqa: E731
for ten, tra, mong in (('chọn đúng, xét đúng một phương án', {'chon': da, 'o': o4(da)}, 'khop'), ('chọn khác', {'chon': khac, 'o': o4(khac)}, 'lech'), ('chọn đúng nhưng thấy thêm một phương án cũng đúng', {'chon': da, 'o': o4(da, khac)}, 'lech'),
                       ('chọn đúng, ghi nghi vấn', {'chon': da, 'o': o4(da), 'nghi_van': 'câu dẫn hơi rộng'}, 'nghi_van'), ('xét từng phương án mà quên ghi chữ cái', {'chon': '', 'o': o4(da)}, 'khop'), ('quên ghi chữ cái, xét ra phương án khác', {'chon': '', 'o': o4(khac)}, 'lech'), ('không thấy phương án nào', {'chon': '?', 'o': o4()}, 'lech'), ('chọn đúng chữ cái nhưng ghi phương án ấy sai', {'chon': da, 'o': o4()}, 'lech'), ('ghi "Không đúng" cho chính đáp án', {'chon': da, 'o': [{'bt': '', 'gt': 'Không đúng' if x == da else 'S'} for x in 'ABCD']}, 'lech'), ('ghi "Không đúng" cho ba phương án kia', {'chon': da, 'o': [{'bt': '', 'gt': 'Đ' if x == da else 'Không đúng'} for x in 'ABCD']}, 'khop'),
                       ('chọn đúng mà không xét phương án nào', {'chon': da, 'o': []}, 'lech'),
                       ('chỉ xét ba phương án', {'chon': da, 'o': o4(da)[:3]}, 'lech'), ('chưa chắc về một phương án khác', {'chon': da, 'o': [{'bt': '', 'gt': 'Đ' if x == da else '?' if x == khac else 'S'} for x in 'ABCD']}, 'nghi_van'),
                       ('trả ô là một con số', {'chon': da, 'o': 4}, 'lech'), ('trả ô là true', {'chon': da, 'o': True}, 'lech'), ('trả ô theo tên A–D, thấy hai phương án đúng', {'chon': da, 'o': {x: 'Đ' if x in (da, khac) else 'S' for x in 'ABCD'}}, 'lech'), ('không trả lời', None, 'chua')):
    x = R.so_sanh(m, tra)
    check(f'người giải {ten} → {mong}', x['kq'] == mong, x)
cs = next(c for c in R.sinh_nhieu(R.mo(db.get_khuon(bam)['khuon']), 12) if L._cuc(c['text']) == 'sai')
ks = R.mo(db.get_khuon(bam)['khuon'])
x = ks.so_sanh(cs, {'chon': cs['correct_answer'], 'o': [{'bt': '', 'gt': 'S' if a == cs['correct_answer'] else 'Đ'} for a in 'ABCD']}, '')
check('câu hỏi phát biểu sai, người giải ghi đúng / sai của từng phát biểu: vẫn hiểu là khớp', x['kq'] == 'khop', x)
bam_ds = rut(D_DS, May(KHO_TN))[0]['bam']
kq = R.kiem_dot(bam_ds, 0, route=May(None), mau_ds='tron')['kiem']
check('Đúng–Sai trộn lại, giải lại khớp cả', kq and all(x['kq'] == 'khop' for x in kq.values()), kq)
c = R.sinh_dot(bam)['cau'][2]
check('dựng lại đúng câu từ hạt giống', {a: R.lay_cau(bam, c['nguon_goc']['hat_giong'])[a] for a in ('text', 'options')} == {a: c[a] for a in ('text', 'options')})

# ── đổi bối cảnh ─────────────────────────────────────────────────────────────
print('E. Đổi bối cảnh')
V1, V2, V3 = R._VD1, R._VD2, R._VD3
_d = V1['de'].split('\n')
Q1 = Question(id='q1', number=1, text=_d[0], options=_d[1:], correct_answer='A')
Q2 = Question(id='q2', number=2, text=V2['de'], correct_answer='40')
_d = V3['de'].split('\n')
Q3 = Question(id='q3', number=3, text=_d[0], sub_items=_d[1:], correct_answer='ĐSĐĐ')
D_LX = tl(Q1)
DOI1 = [('Một lò xo có độ cứng', 'Một dây cao su dùng ở phòng tập, xem như lò xo có độ cứng'), ('lò xo dãn', 'dây dãn'), ('đầu dưới lò xo', 'đầu dưới dây'), ('vật có khối lượng', 'túi cát có khối lượng'), ('vật mới', 'túi cát mới'), ('Vật mới', 'Túi cát mới'), ('treo vật đầu', 'treo túi đầu')]


def viet_lai(p, doi, them=None, **kw):
    """AI giả viết lại lời văn: thay chữ trong từng đoạn được đánh số."""
    ds = []
    for n, s in re.findall(r'\[(\d+)\] [^\n]*\n<de>\n(.*?)\n</de>', p[1].split('CÁC ĐOẠN PHẢI VIẾT LẠI')[1], re.S):
        for a, b in doi:
            s = s.replace(a, b)
        ds.append({'so': int(n), 'chu': them(int(n), s) if them else s})
    return {'giu_nguyen': '', 'boi_canh': 'dây tập', 'doan': ds, 'gioi_han': [], **kw}


def ai_bc(khuon, doi, **kw):
    return lambda p, lan: viet_lai(p, doi, **kw) if 'ĐỔI BỐI CẢNH' in p[0] else copy.deepcopy(khuon)


class MayBC(May):
    """Người giải lại câu lò xo: đọc bốn số trên đề mới."""

    def giai(self, n, m):
        s = [float(x.replace(',', '.')) for x in re.findall(r'(?<![\w,.])\d+(?:,\d+)?', m.split('\n')[0])]
        k_, m1, _, m2 = s[:4]
        x, huong = abs(m2 - m1) / 1000 * 10 / k_ * 100, 'thấp hơn' if m2 > m1 else 'cao hơn'
        chon = next((o[0] for o in m.split('\n')[1:] if huong in o and abs(float(re.search(r'\d+(?:,\d+)?', o).group(0).replace(',', '.')) - x) < .01 * x + .006), '?')
        return {'so': n, 'giai': '', 'o': [{'bt': '', 'gt': huong}, {'bt': repr(x), 'gt': ''}], 'chon': chon, 'nghi_van': ''}


may = MayBC(ai_bc(V1['json'], DOI1))
kq, ev = rut(D_LX, may, boi_canh=True)
check('khuôn đổi số trước, rồi viết lại lời văn: hai lượt AI', kq['trang_thai'] == 'dat' and kq['bam'].endswith(BC.DAU) and kq['boi_canh'] == 'dây tập' and may.viec() == ['khuon', 'khuon'], (kq, may.viec()))
d = R.sinh_dot(kq['bam'])
c = d['cau'][0]
check('câu mới kể bối cảnh mới, bên câu gốc vẫn in lời văn cũ với số cũ', 'dây cao su' in c['text'] and 'túi cát' in c['ai_solution'].lower() and 'dây cao su' not in c['to_goc']['text'] and re.sub(r'⟦|⟧|\\htmlClass\{so-doi\}\{([^}]*)\}', r'\1', c['to_goc']['text']).startswith('Một lò xo có độ cứng 100 N/m') and c['boi_canh'] == 'dây tập', c['to_goc']['text'])
kq2 = R.kiem_dot(kq['bam'], 0, route=may)['kiem']
check('người giải chỉ đọc đề mới, ra đúng đáp án app tính', len(kq2) == 4 and all(x['kq'] == 'khop' for x in kq2.values()), kq2)
check('khuôn đổi số của câu ấy vẫn còn nguyên trong kho', 'dây cao su' not in R.sinh_dot(kq['bam'].split('~')[0])['cau'][0]['text'])
may = May(None)
check('mở lại: 0 lượt AI', rut(D_LX, may, boi_canh=True)[0]['bam'] == kq['bam'] and not may.goi)
G1 = R.xet(D_LX, 'q1')[0]
KH1 = db.get_khuon(kq['bam'].split('~')[0])['khuon']


def lap_thu(doi, khuon=KH1, **kw):
    p = ('ĐỔI BỐI CẢNH', BC.cau_hoi(khuon))
    k2, giu, loi = BC.lap(viet_lai(p, doi, **kw), khuon)
    return giu or '; '.join(loi) or '; '.join(BC._thu(k2, R.cau_luu(G1))['loi'] if khuon is KH1 else [])


check('viết lại đúng cách thì đạt', lap_thu(DOI1) == '', lap_thu(DOI1))
for ten, doi, mong in (('đổi đơn vị sau ô số', DOI1 + [('}} N/m', '}} N/cm')], 'ô số'), ('làm rơi một ô số', DOI1 + [('khối lượng {{m1}} g', 'khối lượng nhỏ')], 'thiếu {{m1}}'), ('đổi chỗ hai đơn vị', DOI1 + [('{{m2}} g', '{{m2}} kg')], 'ô số'),
                       ('thêm một dữ kiện', DOI1 + [('treo thẳng đứng', 'dài 40 cm treo thẳng đứng')], 'con số viết sẵn'), ('chép y nguyên đề', [], 'chưa đổi bối cảnh'), ('nhắc tới hình', DOI1 + [('treo thẳng đứng', 'treo như hình vẽ')], 'hình'),
                       ('sửa công thức trong lời giải', DOI1 + [('$k\\Delta l = mg$', '$k\\Delta l = 2mg$')], 'công thức')):
    x = lap_thu(doi)
    check(f'AI {ten}: máy bắt được', mong in x, x)
for ten, gh in (('kèm đơn vị', {'ten': 'm1', 'tu': '100 g', 'den': '250 g'}), ('bằng đơn vị khác', {'ten': 'm1', 'tu': '0,1 kg', 'den': '0,25 kg'}), ('tên viết trong ngoặc', {'ten': '{{m1}}', 'tu': '100', 'den': '250'})):
    k2, _, loi = BC.lap(viet_lai(('', BC.cau_hoi(KH1)), DOI1, gioi_han=[gh]), KH1)
    e = [R.mo(k2)._env(i)['m1'] for ds in R.mo(k2).tap().values() for i in ds]
    check(f'giới hạn ghi {ten}: vẫn được áp', not loi and max(e) <= .25 and len(e) < R.mo(KH1).so_bo(), (loi, max(e)))
for ten, gh, mong in (('không đọc được', {'ten': 'm1', 'tu': 'nhẹ thôi', 'den': ''}, 'không đọc được'), ('tên lạ', {'ten': 'khoi_luong', 'tu': '1', 'den': '2'}, 'không có đại lượng số nào')):
    x = lap_thu(DOI1, gioi_han=[gh])
    check(f'giới hạn {ten}: hỏi lại, không bỏ im lặng', mong in x, x)
x = lap_thu([('Một lò xo có độ cứng', 'Một dây cao su có độ cứng'), ('lò xo dãn', 'dây dãn'), ('đầu dưới lò xo', 'đầu dưới dây'), ('Khi cân bằng', 'Khi lò xo cân bằng')])
check('lời giải còn gọi vật của đề cũ: máy bắt được', 'lò xo' in x and 'đề cũ' in x, x)
# lời văn viết lại tự nhiên không bị trả oan; còn sót vật của đề cũ thì bắt
def vat_(cu, moi, giai, mau=''):
    kh = {'ma': 'x', 'ten': 'x', 'kieu': 'trac_nghiem', 'de': cu, 'bien': [{'ten': 'v', 'goc': 2, 'don_vi': '', 'gia_tri': [1, 2, 3]}], 'suy_ra': [], 'rang_buoc': [], 'loi_giai': 'Xem trên.', 'phuong_an': {'mau': mau, 'nhieu': []}}
    return [x for x in BC._con_vat_cu(kh, {**kh, 'de': moi, 'loi_giai': giai}, R.T.Khuon({**kh, 'phuong_an': {'mau': mau or '{{v}} m.', 'nhieu': []}})) if not isinstance(x, BC.Mem)]


for cu, moi, giai, mau in (('Một ô tô phanh, đi thêm một quãng đường {{v}} m.', 'Một đoàn tàu điện hãm phanh, chạy thêm {{v}} m.', 'Quãng đường hãm phanh: $s$. Tốc độ trung bình của tàu.', ''),
                           ('Một bình có dung tích {{v}} lít.', 'Một phòng nhỏ có thể tích {{v}} lít.', 'Lấy bình phương hai vế, động năng trung bình tăng.', '{{v}} lít.'),
                           ('Một ấm điện có công suất {{v}} W.', 'Một que sưởi bể cá có công suất {{v}} W.', 'Phần lớn nhiệt làm ấm nước.', ''), ('Đặt vào hai đầu điện trở {{v}} V.', 'Nối tấm sưởi với nguồn {{v}} V.', 'Lúc đầu dòng điện bằng 0.', ''),
                           ('Một bếp điện {{v}} W đun nước.', 'Một máy sấy tóc {{v}} W thổi nóng không khí.', '$Q_{\\text{bếp}} = Pt$', ''), ('Một xe chuyển động chậm dần đều {{v}} m/s.', 'Một thang cuốn giảm tốc đều {{v}} m/s.', 'Gia tốc âm.', 'chuyển động chậm dần đều.')):
    x = vat_(cu, moi, giai, mau)
    check(f'"{cu[:26]}…" → "{moi[:26]}…": lời văn tốt không bị trả oan', not x, x)
for cu, moi, giai, mau in (('Một chiếc ô tô đang chạy {{v}} m/s.', 'Một đoàn tàu đang chạy {{v}} m/s.', 'Quãng đường ô tô đi được.', ''), ('Ô tô đang chạy {{v}} m/s.', 'Tàu điện đang chạy {{v}} m/s.', 'Gia tốc của ô tô.', ''),
                           ('Một con lắc đơn dài {{v}} m.', 'Một chiếc xích đu dài {{v}} m.', 'Chu kì của con lắc.', ''), ('Một thanh nhôm nặng {{v}} kg.', 'Một quả cầu nhôm nặng {{v}} kg.', '', 'thanh nóng lên {{v}} độ.')):
    x = vat_(cu, moi, giai, mau)
    check(f'"{cu[:26]}…" → "{moi[:26]}…": còn sót vật cũ thì bắt', bool(x), x)
check('đề mới lẫn hai vật: không trả lại, nhắc Thầy đọc', [type(x) for x in BC._con_vat_cu(KH1, {**KH1, 'de': KH1['de'].replace('Một lò xo', 'Một dây cao su', 1)}, R.mo(KH1))].count(BC.Mem) == 1)
for cu, moi, giai in (('Một xe máy đang chạy {{v}} m/s.', 'Một ô tô đang chạy {{v}} m/s.', 'Gia tốc của xe là 2.'), ('Một con lắc đơn dài {{v}} m.', 'Một chiếc xích đu dài {{v}} m.', 'Coi xích đu là con lắc đơn.'), ('Một thanh nhôm dài {{v}} m.', 'Một đoạn đường sắt dài {{v}} m.', 'Độ nở của thanh ray.')):
    x = vat_(cu, moi, giai)
    check(f'"{giai}" khi đổi sang "{moi[4:18]}…": không trả oan', not x, x)
check('kí hiệu mang tên vật cũ trong công thức: nhắc Thầy', any('kí hiệu' in x for x in BC._con_vat_cu({**KH1, 'de': 'Một bếp điện {{k}} W.'}, {**KH1, 'de': 'Một máy sấy {{k}} W.', 'loi_giai': '$Q_{\\text{bếp}} = Pt$'}, R.mo(KH1))))
for ten, gh, tran in (('25 ngày', 'không đơn vị', 25), ('25', 'không đơn vị', 25)):
    check(f'giới hạn "{ten}" cho đại lượng {gh}: hiểu là {tran}', BC._co_don_vi(ten, '') == tran)
check('giới hạn ghi đơn vị khác loại: không nhận', BC._co_don_vi('5 kg', 'm/s') is None and BC._co_don_vi('36 km/h', 'm/s') == 10 and BC._co_don_vi('2 kV', 'V') == 2000)
x = lap_thu(DOI1, gioi_han=[{'ten': 'không có', 'tu': '', 'den': ''}, {'ten': 'k', 'tu': None, 'den': None}])
check('mục giới hạn để trống thì bỏ qua', not x, x)
check('hai ý viết liền một dòng mà bị đổi chỗ: bắt được', BC._dao_y('Tính: a) gia tốc của xe; b) quãng đường xe đi được.', 'Tính: a) quãng đường tàu đi được; b) gia tốc của tàu.') and BC._dao_y('a) {{a}} m/s²; b) {{s}} m.', 'a) {{s}} m; b) {{a}} m/s².') and BC._dao_y('1) Tính gia tốc. 2) Tính quãng đường.', '2) Tính quãng đường. 1) Tính gia tốc.')
      and not BC._dao_y('Tính: a) gia tốc của xe; b) quãng đường xe đi được.', 'Tính: a) gia tốc của tàu; b) quãng đường tàu đi được.'))
KC = copy.deepcopy(KH1)
KC['phuong_an'] = {**KC['phuong_an'], 'mau': KC['phuong_an']['mau'] + ' so với lò xo'}
x = '; '.join(BC.lap(viet_lai(('', BC.cau_hoi(KC)), [('Một lò xo có độ cứng', 'Một dây cao su có độ cứng'), ('lò xo dãn', 'dây dãn'), ('đầu dưới lò xo', 'đầu dưới dây')]), KC)[2])
check('phương án máy in còn nhắc vật cũ mà đề mới không có: trả lại, nói rõ chỗ', 'máy in vẫn ghi' in x and 'lò xo' in x, x)
for ten, cu, moi, mong in (('sửa dấu trong công thức $$…$$', 'Cho $$v = v_0 - at$$ với a = 2.', 'Cho $$v = v_0 + at$$ với a = 2.', 'công thức'), ('đảo hai ý a), b)', 'Xe chạy.\na) Tính gia tốc của xe.\nb) Tính quãng đường xe đi.', 'Tàu chạy.\na) Tính quãng đường tàu đi.\nb) Tính gia tốc của tàu.', 'thứ tự các ý'),
                           ('mất nhãn a), b)', 'Xe chạy.\na) Tính gia tốc của xe.\nb) Tính quãng đường xe đi.', 'Tàu chạy.\nTính gia tốc của tàu.\nTính quãng đường tàu đi.', 'thứ tự các ý')):
    x = '; '.join(BC._lech('đoạn', cu, moi))
    check(f'AI {ten}: máy bắt được', mong in x, x)
check('viết lại bình thường giữ đủ ý thì không báo oan', not BC._lech('đoạn', 'Xe chạy.\na) Tính gia tốc của xe.\nb) Tính quãng đường xe đi.', 'Tàu chạy.\na) Tính gia tốc của tàu.\nb) Tính quãng đường tàu đi.'))
k_ = R.mo(KH1)
e = [k_._env(i) for ds in k_.tap().values() for i in ds]
x = re.findall(r'- (m2|k): .*?từ ([\d.]+) đến ([\d.]+)', BC.cau_hoi(KH1))
check('phiếu ghi đúng hai đầu khoảng của mọi biến, kể cả biến khai sau', sorted(x) == sorted((t, f'{min(y[t] for y in e) / h:g}', f'{max(y[t] for y in e) / h:g}') for t, h in (('k', 1), ('m2', 1e-3))), x)
x = lap_thu(DOI1, gioi_han=[{'ten': 'k', 'tu': '40', 'den': '120'}])
k2 = BC.lap(viet_lai(('', BC.cau_hoi(KH1)), DOI1, gioi_han=[{'ten': 'k', 'tu': '40', 'den': '120'}]), KH1)[0]
cs = [c['doi'] for c in R.sinh_nhieu(R.mo(k2), 30)]
check('giới hạn của vật mới được áp vào bộ số', not x and all(float(str(y['moi'])) <= 120 for z in cs for y in z if y['ten'] == 'k') and R.mo(k2).so_bo() < R.mo(KH1).so_bo(), (x, cs[:2]))
check('giới hạn không chứa số gốc: trả lại', 'không chứa số gốc' in lap_thu(DOI1, gioi_han=[{'ten': 'k', 'tu': '1', 'den': '50'}]))
check('bó hẹp quá, không còn bộ số nào: trả lại', 'không có bộ số nào' in lap_thu(DOI1, gioi_han=[{'ten': 'k', 'tu': '100', 'den': '100'}, {'ten': 'm1', 'tu': '200', 'den': '250'}, {'ten': 'm2', 'tu': '500', 'den': '500'}]))
check('AI thấy câu không có bối cảnh: giữ lời văn, nói lí do', BC.lap({'giu_nguyen': 'câu không có bối cảnh'}, KH1)[1] == 'câu không có bối cảnh')
for x in (None, {}, {'doan': 'x'}, {'doan': [{'so': 'a', 'chu': 1}]}):
    check(f'câu trả lời sai cấu trúc {x}: báo lỗi, không làm app dừng', BC.lap(x, KH1)[2])
for ten, kh, mong in (('câu ghép', {'kieu': 'nhom'}, 'câu ghép'), ('câu lí thuyết', {'kieu': L.KIEU}, 'lí thuyết'), ('câu có hình', {'hinh': [1]}, 'hình'), ('câu có bảng', {'de': 'Bảng:\n| a | b |\n|---|---|\n| 1 | 2 |'}, 'bảng'), ('số là sự thật', {'bien': [{'khoa': 'nguyên tử hiđrô: sự thật, không đổi'}]}, 'có thật')):
    check(f'{ten}: không đổi bối cảnh, có lí do', mong in BC.khong_doi_duoc(kh), BC.khong_doi_duoc(kh))
may = MayBC(lambda p, lan: viet_lai(p, DOI1 + ([('{{m1}} g', '{{m1}} kg')] if lan == 1 else [])))
kq, _ = rut(D_LX, may, boi_canh=True, force=True)
check('lần đầu viết hỏng: hỏi lại một lần kèm chỗ sai; khuôn đổi số không phải viết lại', kq['trang_thai'] == 'dat' and may.viec() == ['khuon', 'khuon'] and 'MÁY THẤY LỖI' in may.goi[1][2], (kq, may.viec()))
may = MayBC(lambda p, lan: viet_lai(p, []))
kq, _ = rut(D_LX, may, boi_canh=True, force=True)
check('hai lần vẫn hỏng: vẫn có câu đổi số, kèm lí do chưa đổi bối cảnh', kq['trang_thai'] == 'dat' and '~' not in kq['bam'] and 'chưa đổi bối cảnh' in kq['vi_bc'], kq)
may = May(None)
check('viết lại lời văn mà hỏng: bản đang tốt không bị xoá', '~' in rut(D_LX, may, boi_canh=True)[0]['bam'] and not may.goi)
with __import__('sqlite3').connect(config.DB_PATH) as cn:
    cn.execute("DELETE FROM khuon WHERE bam LIKE '%~1'")
rut(D_LX, MayBC(lambda p, lan: viet_lai(p, [])), boi_canh=True)
may = May(None)
check('không tự hỏi lại câu đã hỏng', rut(D_LX, may, boi_canh=True)[0]['vi_bc'] and not may.goi)
class DutBC(MayBC):
    def call(self, p):
        if 'ĐỔI BỐI CẢNH' in p[0]:
            raise RuntimeError('Google quá tải (503)')
        return super().call(p)


kq = rut(D_LX, DutBC(None), boi_canh=True, force=True)[0]
check('lượt viết lại lời văn bị đứt: câu đổi số vẫn dùng được, nói lí do, cho hỏi lại', kq['trang_thai'] == 'dat' and '~' not in kq['bam'] and '503' in kq['vi_bc'] and kq['bc_lai'], kq)
# lượt đầu hỏng, đứt trước lượt sửa: lần sau hỏi tiếp, không trả tiền lại
class DutSua(MayBC):
    def call(self, p):
        if 'ĐỔI BỐI CẢNH' in p[0] and 'MÁY THẤY LỖI' in p[1]:
            raise RuntimeError('mất mạng')
        return super().call(p)


D_LX3 = tl(Question(id='q1', number=1, text=Q1.text.replace('Một lò xo', 'Có sẵn một lò xo'), options=Q1.options, correct_answer='A'))
V1D = json.loads(json.dumps(V1['json'], ensure_ascii=False).replace('Một lò xo', 'Có sẵn một lò xo'))
DOI_D = [(a.replace('Một lò xo', 'Có sẵn một lò xo'), b) for a, b in DOI1]
HONG_D = [(a, b.replace('{{k}}', '{{m1}}') if '{{k}}' in b else b + ' 7') for a, b in DOI_D]
kq = rut(D_LX3, DutSua(ai_bc(V1D, HONG_D)), boi_canh=True)[0]
check('lời văn lần đầu hỏng rồi mất mạng: đếm đúng số lượt đã tốn', kq['trang_thai'] == 'dat' and '~' not in kq['bam'] and kq['luot'] == 2 and DT.xem(D_LX3, False, True)['bc_moi'] == 1, (kq['luot'], kq.get('vi_bc')))
kq = rut(D_LX3, may := MayBC(ai_bc(V1D, DOI_D)), boi_canh=True)[0]
check('   … mở lại: hỏi đúng một lượt, là lượt sửa', kq['bam'].endswith('~1') and len(may.goi) == 1 and 'MÁY THẤY LỖI' in may.goi[0][2], (kq.get('vi_bc'), len(may.goi)))
b_ = kq['bam']
r_ = db.get_khuon(b_)
db.save_khuon(b_, r_['cau_goc'], None, 'loi', {'khuon': r_['ket_qua']['khuon'], 'loi': ['bộ kiểm cũ chê'], 'nhac': [], 'nhan': [], 'so_bo': 0}, 'm', tra_loi=json.loads(r_['tra_loi']))
check('bộ kiểm cũ trả oan, bộ kiểm nay nhận: dùng lại câu trả lời cũ, 0 lượt AI', rut(D_LX3, may := MayBC(None), boi_canh=True)[0]['bam'] == b_ and not may.goi)
# số liệu viết bằng chữ: "gồm bốn pin", "giây thứ tư"
def so_chu(de, pa, bien, bt, tim, bang, mau, nhieu, giai):
    x = {'giu_nguyen': '', 'ten': 'thử', 'hang_so': [], 'bien': [{'ten': 'n', 'goc': 4, 'don_vi': '', 'dl': '', 'gia_tri': bien, 'hai_dau': False, 'khoa': ''}], 'bo': [], 'suy_ra': [{'ten': 's', 'bt': bt, 'don_vi': 'V' if 'pin' in de else 'm'}], 'rang_buoc': [], 'thuc_te': [],
         'thay': [{'tim': tim, 'bang': bang}], 'giu_so': [{'so': y, 'vi_sao': 'đề cho'} for y in ('1,5', '10') if y in de], 'mau': mau, 'nhieu': [{'doi': [{'ten': 's', 'bt': b}], 'khi': '', 'loi': 'nhầm'} for b in nhieu], 'loi_giai': giai}
    may = May(x)
    kq = rut(tl(cau((de, pa, 'A'))), may)[0]
    return kq, may.viec(), [c for i in (0, 1) for c in R.sinh_dot(kq['bam'], i)['cau']] if kq['trang_thai'] == 'dat' else []


kq, viec, ds = so_chu('Một bộ nguồn gồm bốn pin giống nhau mắc nối tiếp, mỗi pin có suất điện động 1,5 V. Suất điện động của bộ nguồn là', ['A. 6 V.', 'B. 7,5 V.', 'C. 4,5 V.', 'D. 12 V.'], [2, 3, 4, 5, 6, 7, 8, 9], 'n*1.5',
                      'gồm bốn pin', 'gồm {{n}} pin', '{{s}} V.', ('(n+1)*1.5', '(n-1)*1.5', '2*n*1.5', '(n+2)*1.5'), '$\\mathcal{E}_b = n\\mathcal{E} = {{n}}.1,5 = {{s}}\\mathrm{V}$.')
check('"gồm bốn pin": khuôn đạt sau một lượt, đề viết số bằng chữ, lời giải tính bằng chữ số', viec == ['khuon'] and ds and all(re.search('gồm (?:hai|ba|năm|sáu|bảy|tám|chín) pin', c['text']) and re.search(r'= \d\.1,5 =', c['ai_solution']) for c in ds), (kq['loi'], viec, ds and ds[0]['ai_solution']))
kq, viec, ds = so_chu('Một vật rơi tự do từ trạng thái nghỉ, lấy $g = 10\\mathrm{m/s}^2$. Quãng đường vật rơi được trong giây thứ tư là', ['A. 35 m.', 'B. 80 m.', 'C. 45 m.', 'D. 25 m.'], [1, 2, 3, 4, 5], '5*(2*n-1)',
                      'giây thứ tư', 'giây thứ {{n}}', '{{s}} m.', ('5*n**2+1', '5*(n-1)**2+2', '5*n+3', '10*n', '5*(2*n+1)', '5*n+7'), 'Trong giây thứ {{n}}: $s = \\frac{g}{2}(2n-1) = {{s}}\\mathrm{m}$.')
tu = {re.search(r'giây thứ (\w+)', c['text']).group(1) for c in ds}
check('"giây thứ tư": đọc được ở đề gốc, câu mới viết "thứ nhất", không có "thứ một", "thứ bốn"', viec == ['khuon'] and 'nhất' in tu and not tu & {'một', 'bốn'}, (kq['loi'], viec, tu))
AI_HONG = {**V1['json'], 'bien': [{**b, 'don_vi': {'k': 'kg lực/m', 'm1': 'lạng'}.get(b['ten'], b['don_vi'])} for b in V1['json']['bien']]}
D_LX2 = tl(Question(id='q1', number=1, text=Q1.text.replace('Một lò xo', 'Có một lò xo'), options=Q1.options, correct_answer='A'))
V1B = json.loads(json.dumps(V1['json'], ensure_ascii=False).replace('Một lò xo', 'Có một lò xo'))


class DutLan2(MayBC):
    def call(self, p):
        if p[4] == 'khuon' and 'MÁY THỬ THẤY LỖI' in p[1] and self.viet is None:
            raise RuntimeError('mất mạng')
        return super().call(p)


try:
    m1 = DutLan2(AI_HONG)
    m1.viet, x = None, m1.call
    m1.call = lambda p: x(p) if 'MÁY THỬ THẤY LỖI' in p[1] else (m1.goi.append((p[4], p[0], p[1])), json.dumps(AI_HONG, ensure_ascii=False))[1]
    rut(D_LX2, m1)
    o = 'không đứt'
except RuntimeError:
    o = ''
x = DT.xem(D_LX2)
may = MayBC(V1B)
kq = rut(D_LX2, may)[0]
check('khuôn lần đầu chưa đạt mà đứt trước lượt sửa: lần sau hỏi tiếp đúng lượt sửa, không bỏ câu', not o and x['muc'][0]['tt'] == 'moi' and kq['trang_thai'] == 'dat' and may.viec() == ['khuon'] and 'MÁY THỬ THẤY LỖI' in may.goi[0][2], (o, x['muc'][0], kq['loi'], may.viec()))
check('phiếu sửa nêu mọi đơn vị lạ một lượt', 'kg lực/m' in may.goi[0][2] and 'lạng' in may.goi[0][2] if may.goi else False, may.goi and may.goi[0][2][-600:])
D3 = tl(Q3, kieu='dung_sai')
may = May(ai_bc(V3['json'], [('Một vật khối lượng', 'Một quả dừa khối lượng'), ('mặt đất', 'mặt sân'), ('của vật', 'của quả dừa'), ('Khi vật rơi', 'Khi quả dừa rơi'), ('chạm đất', 'chạm sân')]))
kq, _ = rut(D3, may, qid='q3', boi_canh=True)
c = R.sinh_dot(kq['bam'], 0, 'tron')['cau'][0]
check('câu Đúng–Sai: đề, bốn ý, lời giải từng ý cùng đổi bối cảnh; bên câu gốc in ý cũ', kq['trang_thai'] == 'dat' and '~' in kq['bam'] and all('quả dừa' in s or 'chạm sân' in s for s in c['sub_items']) and 'quả dừa' not in ' '.join(c['to_goc']['sub_items']) and 'chạm đất' in ' '.join(c['to_goc']['sub_items']), (kq.get('vi_bc'), c['sub_items'], c['to_goc']['sub_items']))

print('F. Cả đề')
db_dem = lambda: [m for m in may.viec()]  # noqa: E731


class MayDe(MayBC):
    def giai(self, n, m):
        return MayBC.giai(self, n, m) if 'độ cứng' in m else May.giai(self, n, m)


def viet_de(p, lan):
    if 'ĐỔI BỐI CẢNH' in p[0]:
        return viet_lai(p, DOI1)
    if 'CÂU LÍ THUYẾT TƯƠNG TỰ' in p[0]:
        return KHO_CAU if 'áp suất' in p[1] else KHO_TN
    return copy.deepcopy(V1['json'])


for f in os.listdir(TMP):
    if f.startswith('thu.db'):
        pass
import sqlite3
with sqlite3.connect(config.DB_PATH) as cn:
    cn.execute('DELETE FROM khuon')
q_ = lambda g, i, **kw: Question(id=f'c{i}', number=i, text=g[0], options=list(g[1]), correct_answer=g[2], ai_solution='=> Chọn ' + g[2] + '.', **kw)  # noqa: E731
DE = Document(title='Đề thử', grade=11, sections=[Section(type='trac_nghiem_lua_chon', label='PHẦN I', questions=[q_(G_TN, 1), Question(id='c2', number=2, text=Q1.text, options=Q1.options, correct_answer='A', ai_solution='=> Chọn A.'), q_(G_CAU, 3)]),
                                                  Section(type='dung_sai', label='PHẦN II', questions=[cau(G_DS, 'c4', 'dung_sai')]), Section(type='tu_luan', label='PHẦN III', questions=[Question(id='c5', number=1, text='Nêu định luật khúc xạ ánh sáng.')])])
x0, x1 = DT.xem(DE), DT.xem(DE, True, True)
check('xem trước: mặc định câu lí thuyết giữ nguyên; bật thì tính thêm lượt và tiền', [m['tt'] for m in x0['muc']] == ['giu', 'moi', 'giu', 'giu', 'giu'] and [m['tt'] for m in x1['muc']] == ['moi'] * 4 + ['giu'] and x1['luot'] > x0['luot'] and x1['usd'] > x0['usd'] and (x0['lt_moi'], x0['bc_moi'], x1['lt_moi'], x1['bc_moi']) == (0, 0, 3, 1) and [m['lt'] for m in x1['muc']] == [True, False, True, True, False], (x0['luot'], x1['luot'], [m['tt'] for m in x1['muc']]))
may = MayDe(viet_de)
ev = list(DT.chay(DE, None, 2, 'tron', route=may, ly_thuyet=True, boi_canh=True))
moi = {e['uid']: e for e in ev if e['type'] == 'cau' and e['tt'] == 'moi'}
kiem = {e['uid']: e['kiem']['kq'] for e in ev if e['type'] == 'cau' and e['tt'] == 'kiem'}
check('cả đề: bốn câu mới, giải lại khớp cả', set(moi) == set(kiem) == {'c1', 'c2', 'c3', 'c4'} and set(kiem.values()) == {'khop'}, (list(moi), kiem, [e for e in ev if e['type'] == 'cau' and e['tt'] in ('loi', 'hoi_lai')]))
check('số lượt AI không quá số đã báo trước', len(may.goi) <= x1['luot'] + 1, (len(may.goi), x1['luot']))
chon = {u: {'bam': e['bam'], 'hat_giong': e['cau']['nguon_goc']['hat_giong'], 'khuon': e['cau']['nguon_goc']['khuon']} for u, e in moi.items()}
ra = DT.lap_de(DE, chon, {}, 2)
d2 = Document.from_dict(ra['document'])
qs = [q for s in d2.sections for q in s.questions]
check('lập Đề 2: bốn câu đổi, câu tự luận giữ nguyên có lí do', ra['doi'] == 4 and ra['giu_nguyen'] == 1 and not ra['bo'] and qs[4].nguon_goc['giu_nguyen'], (ra['doi'], ra['bo'], qs[4].nguon_goc))
check('câu lí thuyết trong Đề 2 mang dấu câu AI soạn; câu đổi bối cảnh không còn lời văn cũ', qs[0].nguon_goc['ly_thuyet'] and 'dây cao su' in qs[1].text and AZ.ai_mcq(qs[0].ai_solution) == qs[0].correct_answer)
DT.ghi_dung(ra)
ev = list(DT.chay(DE, None, 3, 'tron', route=(m3 := MayDe(None)), ly_thuyet=True, boi_canh=True))
moi3 = {e['uid']: e['cau'] for e in ev if e['type'] == 'cau' and e['tt'] == 'moi'}
check('Đề 3: không viết khuôn lại, câu khác Đề 2', 'khuon' not in m3.viec() and 'soi' not in m3.viec() and all((moi3[u]['text'], sorted(o[3:] for o in moi3[u]['options']), moi3[u]['sub_items']) != (moi[u]['cau']['text'], sorted(o[3:] for o in moi[u]['cau']['options']), moi[u]['cau']['sub_items']) for u in moi), m3.viec())
db.save_khuon(moi['c1']['bam'], db.get_khuon(moi['c1']['bam'])['cau_goc'], db.get_khuon(moi['c1']['bam'])['khuon'], 'dat', {})
ra = DT.lap_de(DE, chon, {}, 4)
check('câu lí thuyết chưa qua lần giải lại thì không vào đề', ra['doi'] == 3 and 'chưa qua lần giải lại' in ra['bo'][0], ra['bo'])
from core.exporter import export_word
from core.muc_do import approved_levels, collect
p = os.path.join(TMP, 'de2.docx')
export_word(d2, p, True, {})
from docx import Document as Docx
doan = [x.text for x in Docx(p).paragraphs]
chu = '\n'.join(doan)
check('xuất Word: đủ câu mới, công thức sạch', all(L._gon(o[3:])[:25] in L._gon(chu) for o in qs[0].options) and not PG.doc_problems(doan), PG.doc_problems(doan)[:3])
o = R.muc_do_chep(DE, 'c1', moi['c1']['cau'])
check('câu gốc chưa có mức độ thì câu mới cũng không', o is None, o)

shutil.rmtree(TMP, ignore_errors=True)
print(f'\n{ok}/{ok + fail} đạt')
sys.stdout.flush()
os._exit(1 if fail else 0)
