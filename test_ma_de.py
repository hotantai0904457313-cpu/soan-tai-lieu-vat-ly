# -*- coding: utf-8 -*-
"""Nhiều mã đề (core/ma_de.py): quy tắc M1–M10, xuất Word / PDF / Excel, hai điểm cuối /api/made/*. Không gọi AI, không mạng, không đụng dữ liệu của app.

    python test_ma_de.py

Phần giao diện chạy static/ma_de.js bằng node (test_data/ma_de_dom.js); máy không có node thì bỏ qua và nói rõ.
Phần K dựng đề giả ngẫu nhiên rồi soát bằng bộ soát viết riêng ở đây (mỗi câu, mỗi phương án mang một dấu không trùng), không dựa vào kiem_ma.
"""
import copy
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

import config
TMP = tempfile.mkdtemp(prefix='test_ma_de_')
config.DB_PATH = os.path.join(TMP, 'thu.db')
config.UPLOAD_DIR = TMP
config.EXPORT_DIR = os.path.join(TMP, 'exports')

from core import azota_export as AZ, db, exporter, ma_de as MD, muc_do as M, rut_khuon as RK
from core.document_model import Document, Image, Question, Section
db.DB_PATH = config.DB_PATH
db.init_db()

ok = fail = 0


def check(ten, dk, them=''):
    global ok, fail
    ok, fail = ok + bool(dk), fail + (not dk)
    print(('  đạt  ' if dk else '  HỎNG ') + ten + ('' if dk else f'  → {str(them)[:900]}'))


def loi_cua(f, *a, **kw):
    try:
        f(*a, **kw)
    except MD.LoiMa as e:
        return str(e)
    return ''


def Q(i, n, de, pa=(), da='', giai='', **kw):
    return Question(id=i, number=n, text=de, options=[f'{c}. {t}' for c, t in zip('ABCD', pa)], correct_answer=da, ai_solution=giai, **kw)


def DS(i, n, de, y, da='', giai='', **kw):
    return Question(id=i, number=n, text=de, sub_items=[f'{c}) {t}' for c, t in zip('abcd', y)], correct_answer=da, ai_solution=giai, **kw)


def cau(d, i):
    return next(q for s in d.sections for q in s.questions if q.id == i)


MA4 = ['101', '102', '103', '104']

print('A. Danh sách mã')
check('nhận chuỗi "101, 102; 103" và danh sách, bỏ dấu cách thừa', MD.doc_ma('101, 102;103\n104 ') == MA4 == MD.doc_ma([' 101', '102', 103, '104']))
check('một mã, chín mã, mã trùng, mã dài, mã chỉ có kí tự cấm: báo rõ', all(loi_cua(MD.doc_ma, x) for x in ('101', ','.join(map(str, range(9))), '101, 102, 101', '1' * 13 + ', 2', '1, ??', '', None)))
check('hai mã chỉ khác kí tự Windows cấm cũng là trùng (sẽ đè file nhau)', 'trùng' in loi_cua(MD.doc_ma, '1/2, 1:2'))

print('B. Số câu nhắc trong chữ')
D_B = Document(title='B', sections=[Section(id='s1', type='trac_nghiem_lua_chon', label='PHẦN I', questions=[Q(f'b{n}', n, 'x') for n in range(1, 11)]),
                                    Section(id='s2', type='tra_loi_ngan', label='PHẦN II', questions=[Q(f'c{n}', n, 'x') for n in range(1, 4)])])
SO = MD._SoCau(D_B)
MOI = {**{f'b{n}': 11 - n for n in range(1, 11)}, 'c1': 3, 'c2': 1, 'c3': 2}
for vao, ra, i in (
        ('Dùng kết quả ở câu 3 để tính.', 'Dùng kết quả ở câu 8 để tính.', 0),
        ('Dùng dữ liệu sau để trả lời Câu 5 và Câu 6:', 'Dùng dữ liệu sau để trả lời Câu 6 và Câu 5:', 0),
        ('Tiếp câu 5, 2 vật va chạm nhau.', 'Tiếp câu 6, 2 vật va chạm nhau.', 0),
        ('Sau câu 5 và 3 giây chờ', 'Sau câu 6 và 3 giây chờ', 0),
        ('theo câu 2,5 lần', 'theo câu 2,5 lần', 0),
        ('Thí sinh trả lời từ câu 1 đến câu 10.', 'Thí sinh trả lời từ câu 1 đến câu 10.', 0),
        ('Mỗi câu 0,25 điểm', 'Mỗi câu 0,25 điểm', 0),
        ('xem bài 4 SGK trang 20', 'xem bài 4 SGK trang 20', 0),
        ('giống câu 1 phần II', 'giống câu 3 phần II', 0),
        ('giống câu 1', 'giống câu 3', 1),
        ('ở câu 25 của đề khác', 'ở câu 25 của đề khác', 0),
        ('(Câu 3 - Đề thi THPT 2019)', '(Câu 3 - Đề thi THPT 2019)', 0),
        ('Trích câu 7 mã đề 201', 'Trích câu 7 mã đề 201', 0),
        ('Bài toán 4 cho thấy', 'Bài toán 7 cho thấy', 0)):
    check(f'"{vao}"', MD._doi_so_cau(vao, i, SO, MOI) == ra, MD._doi_so_cau(vao, i, SO, MOI))
check('"câu 2, 3 và 4" mà ba câu không còn liền nhau thì viết rõ từng câu', MD._doi_so_cau('Theo câu 2, 3 và 4', 0, SO, {**MOI, 'b2': 9, 'b3': 1, 'b4': 5}) == 'Theo câu 9, câu 1 và câu 5')
for vao, i, dan in (('Mỗi câu 1 điểm. Mỗi câu 4 phương án, chọn một.', 0, True), ('Mỗi câu 1 điểm.', 0, False), ('Trong câu 2 số liệu đã cho, chọn số đúng', 0, False), ('Thí sinh làm câu 1, 2, 3.', 1, True),
                    ('Thí sinh trả lời từ câu 1 đến câu 4.', 0, True), ('đến câu 4.', 0, True), ('Bài 3: Một vật rơi.\nBài 5: Một vật trượt.', 1, True)):
    check(f'không phải chỗ nhắc câu khác, số giữ nguyên: {vao!r}', MD._doi_so_cau(vao, i, SO, MOI, loi_dan=dan) == vao, MD._doi_so_cau(vao, i, SO, MOI, loi_dan=dan))
D_B2 = Document(title='B2', sections=[Section(id='s1', type='dung_sai', label='PHẦN II', questions=[Q('u1', 1, 'x'), Q('u2', 2, 'x')])])
for vao in ('Thí sinh trả lời từ câu 1 đến câu 2. Trong mỗi ý a), b), c), d) ở mỗi câu, thí sinh chọn đúng hoặc sai.', 'Thí sinh trả lời câu 1 và câu 2.'):
    check(f'lời dặn của phần chỉ có hai câu: số giữ nguyên: {vao[:38]!r}', MD._doi_so_cau(vao, 0, MD._SoCau(D_B2), {'u1': 2, 'u2': 1}, loi_dan=True) == vao)
check('"Câu 4 dành cho lớp chuyên" ở lời dẫn vẫn là chỗ nhắc; nhãn "Bài 3:" của chính câu 3 đi theo số mới', MD._doi_so_cau('Câu 4 dành cho lớp chuyên.', 0, SO, MOI, loi_dan=True) == 'Câu 7 dành cho lớp chuyên.' and MD._doi_so_cau('Bài 3: Một vật rơi.', 0, SO, MOI, cau(D_B, 'b3')) == 'Bài 8: Một vật rơi.')

print('C. Phương án và chữ cái trong lời giải')


def xet(giai, de='Một vật dao động điều hoà. Chu kì của vật là', pa=('1 s.', '2 s.', '3 s.', '4 s.'), da='B'):
    return MD._xet_pa(Q('x', 1, de, pa, da, giai))


def dao(giai, tt=(1, 2, 3, 0), **kw):
    """Lời giải sau khi đảo: A→D, B→A, C→B, D→C. None nếu app từ chối."""
    x, _ = xet(giai, **kw)
    return MD._doi_chu(x['sol'], x['cho'], list(tt)) if x else None


for vao, ra in (
        ('T = 2 s.\n=> Chọn B.', 'T = 2 s.\n=> Chọn A.'),
        ('T = 2 s → **Chọn B**', 'T = 2 s → **Chọn A**'),
        ('Đáp án B. Phương án C sai vì lấy nhầm tần số.', 'Đáp án A. Phương án B sai vì lấy nhầm tần số.'),
        ('A sai: quên nhân 2. B đúng. C, D sai.', 'D sai: quên nhân 2. A đúng. B, C sai.'),
        ('Các phương án A, C và D đều sai. Chọn B', 'Các phương án D, B và C đều sai. Chọn A'),
        ('- A: quên nhân 2.\n- B: đúng công thức.\n- C: nhầm.\nChọn B', '- D: quên nhân 2.\n- A: đúng công thức.\n- B: nhầm.\nChọn A'),
        ('Vậy kết quả là 2 s.\n→ B', 'Vậy kết quả là 2 s.\n→ A'),
        ('Chọn $B$.', 'Chọn $A$.')):
    check(f'đổi chữ: {vao!r}', dao(vao) == ra, (dao(vao), xet(vao)[1]))
for vao, de in (
        ('Biên độ A = 5 cm nên quãng đường trong một chu kì là 4A.\n=> Chọn B', 'Một vật dao động với biên độ A = 5 cm. Chu kì là'),
        ('Từ A đến B xe đi hết 2 s. Tại điểm C xe dừng.\nChọn B', 'Xe chạy từ A đến B rồi tới C. Thời gian là'),
        ('Cảm ứng từ B vuông góc với dây, tụ điện C tích điện.\nChọn B', 'Mạch có tụ C đặt trong từ trường B. Chu kì là'),
        ('$F = BIl$, $B = 2\\mathrm{T}$, $q_A = q_B$.\nChọn B', 'Dây dẫn đặt trong từ trường $B$. Lực là'),
        ('Điện trở của dây AB là 2 Ω. Dòng điện 2 A chạy qua C.\nChọn B', 'Dây AB nối tiếp với đoạn C. Dòng điện là'),
        ('Khí A nhận nhiệt lượng, cột A dài hơn.\nChọn B', 'Hai bình khí A và B. Nhiệt lượng là')):
    x = dao(vao, de=de)
    check(f'chữ là kí hiệu thì giữ: {vao.splitlines()[0]}', x == vao[:-1] + 'A', (x, xet(vao, de)[1]))
for giai, de in (('Vì A lớn hơn nên loại. Chọn B', 'Chu kì là'), ('$\\Rightarrow \\text{Chọn B}$', 'Chu kì là'), ('Dễ thấy C phù hợp hơn cả hai. Chọn B', 'Hai điểm C và E. Chu kì là'),
                 ('Điểm A đúng là điểm cao nhất. Chọn B', 'Điểm A là')):
    check(f'không chắc thì không đảo: {giai!r}', not xet(giai, de)[0] and xet(giai, de)[1], xet(giai, de))
for giai in ('$T = 2\\mathrm{s} \\Rightarrow B$', 'T = 2 s. Vậy $\\boxed{B}$', '$T = 2 \\to \\mathbf{B}$', 'T = 2 s, gần B nhất.\n=> Chọn B', 'Ở A quên bình phương, ở C quên chia 2.\n=> Chọn B', 'Nhiều em nhầm đến C vì quên chia 2. Chọn B', 'Kết quả nằm giữa A và C. Chọn B',
             'Nếu quên căn thì về C. Chọn B', 'Lỗi ở A: quên đổi đơn vị. Chọn B', 'A = 1 s: sai; B = 2 s: đúng. Chọn B', 'Tính được T = 2 s = B. Chọn B'):
    check(f'chữ đáp án nằm trong công thức hoặc sau "ở, đến, gần…" mà đề không có điểm nào tên ấy → không đảo: {giai!r}', not xet(giai)[0] and xet(giai)[1], (dao(giai), xet(giai)))
check('"cảm ứng từ B", "chiều dương từ A đến B", "gốc toạ độ tại A": chắc là kí hiệu dù đề không nhắc', all((lambda x: x and len(x['cho']) == 1)(xet(g + '\nChọn B')[0]) for g in ('Cảm ứng từ B hướng vào trong.', 'Chọn chiều dương từ A đến B. v = 5.', 'Chọn gốc toạ độ tại A.')))
check('đề có điểm A, B thì "ở A", "đến B", "gần A" vẫn là điểm, "0,5 A" vẫn là ampe: đảo được, chữ giữ nguyên', dao('Đi từ A đến B hết 2 s, đến gần B thì chậm lại. Dòng điện 0,5 A.\nChọn B', de='Xe chạy từ A đến B. Thời gian là') == 'Đi từ A đến B hết 2 s, đến gần B thì chậm lại. Dòng điện 0,5 A.\nChọn A')
# [X]: chữ chỉ phương án, phải đổi. Chữ không ngoặc là tên điểm, tên vật, đơn vị, phải giữ. Phần tử thứ hai là đề (mặc định đề không dùng chữ nào làm kí hiệu)
DOI_NGHICH = [
    ('Hai điểm A, B dao động cùng pha.\n=> Chọn [B]','Hai điểm A, B trên mặt nước'),
    ('Khí A nhận nhiệt lượng. => Chọn [D]','Khí A và khí B'),
    ('Quả cầu C nằm ngoài đoạn AB, gần A hơn.\nVậy chọn [B].','Hai điện tích đặt tại A và B'),
    ('Vectơ hướng về B.\n=> Chọn [C]','Điểm A và B'),
    ('Kết quả phù hợp nhất là phương án [A]. Chọn [A]','Tính'),
    ('Phân tích các phương án: [A] đúng; [B] sai; [C] sai; [D] sai.\n=> Chọn [A].','Phát biểu nào đúng?'),
    ('Phân tích:\n[A]. Sai vì a.\n[B]. Sai vì b.\n[C]. Đúng.\n[D]. Sai.\n=> Chọn [C]','Phát biểu nào đúng?'),
    ('[A] sai, [B] sai, [C] đúng, [D] sai => Chọn [C]','Phát biểu nào đúng?'),
    ('Phát biểu [A] không đúng vì v và a ngược pha. Chọn [A]','Phát biểu nào sai?'),
    ('phát biểu ở phương án [A] là sai. Chọn [A]','Phát biểu nào sai?'),
    ('Các phát biểu [A], [B], [D] đúng. [C] sai.\n=> Chọn [C]','Phát biểu nào sai?'),
    ('Khẳng định [D] là sai vì tốc độ cực đại ở vị trí cân bằng. => Chọn [D]',),
    ('Loại [A] và [B] vì sai đơn vị. Loại [C]. Chọn [D].',),
    ('Ta có I = 2 A. Cường độ qua R là 3 A.\n=> Chọn [B]',),
    ('U = 12 V, I = 0,5 A => P = 6 W => Chọn [C]',),
    ('Diện tích S, cảm ứng từ B = 0,2 T. Từ thông = BS. => Chọn [A]',),
    ('Tụ điện C = 2 µF. Q = CU. => Chọn [A]',),
    ('Vật đi từ A đến B rồi về A.\n=> Chọn [A]','Vật đi từ A đến B'),
    ('Nhiệt độ 27 °C. => Chọn [C]',),
    ('Tại B: v = 0. Tại A: v = 5 m/s.\n=> Chọn [B]','Vật đi từ A đến B'),
    ('Biên độ A và chu kì T. => Chọn [B]',),
    ('Đáp án: [B]',),('Đáp án đúng: [B]',),('Đáp án đúng là [B].',),('**Đáp án: [B]**',),('Chọn đáp án [B].',),('Chọn đáp án đúng là [B]',),('=> **[B]**',),('Chọn: [B]',),
    ('chọn [B] (gần đúng nhất)',),
    ('Vậy đáp án đúng là [C]. (A, B là hai đầu dây)','Dây AB'),
    ('Dễ nhầm sang [A] nếu quên đổi đơn vị. Chọn [B]',),
    ('Nếu quên bình phương thì ra [C]. Chọn [B]',),
    ('Hạt nhân A bền hơn hạt nhân B. => Chọn [B]','Hai hạt nhân A và B'),
    ('$A$ là biên độ. => Chọn [D]',),
    ('Vì $A > B$ nên chọn [D]',),
    ('Điện trở của bóng đèn D là 6 Ω. => Chọn [A]','Mạch có đèn D'),
    ('Trong đó A là biên độ dao động. => Chọn [A]',),
    ('Sóng truyền từ A sang B, C là trung điểm. => Chọn [A]','Sợi dây AB'),
    ('Vị trí A thấp hơn vị trí B. Chọn [A]',),
    ('Người A đi nhanh hơn người B 5 km/h.\n=> Chọn [A]','Hai người A và B'),
    ('Đồ thị A là đường thẳng. Chọn [A]',),
    ('Hình B đúng. Chọn [B]',),
    ('A. 5 m là kết quả khi quên nhân 2. Chọn [B]',),
    ('Theo định luật Ôm. Chọn [B]. Các phương án [A], [C], [D] do nhầm công thức.',),
    ('Chọn [B] vì [A] và [C] sai đơn vị, còn [D] sai số mũ.',),
    ('Giản đồ: trạng thái A (p1, V1) sang B (p2, V2). => Chọn [B]',),
    ('Vitamin C không liên quan. Chọn [B]',),
    ('Đúng: [A], [B], [C]. Sai: [D]. Chọn [D]',),
    ('Xét [A]: đúng. Xét [B]: sai. Chọn [B]',),
    ('Vật A sai lệch 2 cm so với vật B. Chọn [B]','Vật A và B'),
    ('Vật A đúng lúc đó ở biên. Chọn [B]','Vật A và B'),
    ('Vật B loại nhỏ. Chọn [B]','Vật A và B'),
    ('Khi K đóng: đoạn mạch A nối B. Chọn [B]',),
    ('Chọn chiều dương từ A đến B. v = 5.\n=> Chọn [B]',),
    ('Chọn gốc toạ độ tại A.\n=> Chọn [B]',),
    ('Chọn A làm mốc, chiều dương hướng về B.\n=> Chọn [C]','Hai điểm A và B'),
    ('Chọn A là gốc toạ độ.\n=> Chọn [C]','Hai điểm A và B'),
    ('Từ hình: A(0; 5), B(2; 0). Chọn [C]',),
    ('Đáp án [C] vì ở C điện thế bằng không','Điểm C'),
    ('Phương án đúng [C]',),
    ('Chọn phương án [C]: 15 m.',),
    ('Câu [C] đúng',),
    ('Ta thấy [C] đúng.',),
    ('Chọn [A], loại [B], [C], [D]',),
    ('Đáp án [A] hoặc [B] đều có thể nhưng [B] đúng hơn. Chọn [B]',),
    ('Theo quy tắc nắm tay phải, cảm ứng từ B hướng vào trong. => Chọn [B]',),
    ('Chọn [C]. Vì C đặt giữa A và B','Ba điểm A, B, C'),
    ('Chọn **[B]**',),('=> Chọn: **[B]**.',),('Đáp án **[B]**',),('Chọn [B] vì đúng định nghĩa',),('Chọn ([B])',),
    ('Xe đi A → B\nChọn [C]','Xe đi từ A đến B'),('Vật từ A → B\n=> Chọn [C]',),('Tia sáng A → B → C\nChọn [C]','Ba điểm A, B, C'),
    ('Vật chuyển động về phía B. Phương án đúng là [C].','Hai điểm A, B'),
    ('Nhận xét: A và B dao động ngược pha. Chọn [C]','Hai điểm A, B'),
    ('Có thể khẳng định A chuyển động nhanh hơn B. Chọn [C]','Hai xe A, B'),
    ('Ta nhận xét A và B cùng pha. Chọn [C]',),
    ('Chọn A trùng với gốc toạ độ. x = 5.\nChọn [C]','Điểm A'),
    ('Bóng đèn loại A sáng hơn. Chọn [C]',),('Lưu ý A là điểm nút. Chọn [C]',),('Để ý B nằm giữa. Chọn [C]',),
    ('Theo đề, A đúng bằng 5 cm. Chọn [C]','Biên độ A'),
    ('Chọn chiều dương hướng từ A tới B; vận tốc của A là 5 m/s, của B là 3 m/s.\n=> Chọn [C]','Hai xe A và B'),
    ('Tốc độ của A lớn hơn của B nên A tới trước.\nChọn [D]','Hai xe A và B'),
    ('Xe A: x = 5t. Xe B: x = 10 - t.\nChọn [D]','Hai xe A và B'),
    ('A và B cùng pha nên M cực đại.\n=> Chọn [D]','Hai nguồn A và B'),
    ('Hai nguồn A, B cùng pha.\n- Trên AB có 5 cực đại.\n→ [D]','Hai nguồn A và B'),
    ('[A] đúng; [B] đúng; [C] đúng; [D] sai (vì không đổi).\n=> Chọn [D]',),
    ('Đáp án [D] (A là nút, B là bụng).','Dây AB'),
    ('Ý [A] sai, ý [B] đúng. Chọn [B]',),
    ('Chọn [B]. Vì A > 0.','Biên độ A'),
    ('Bước 1: B = 2 T.\nBước 2: F = BIl.\nChọn [A]',),
    ('Cường độ dòng điện là 2 A.\nHiệu điện thế 5 V.\nChọn [A]',),
    ('Điện tích q = 2 C. Chọn [A]',),('Điện lượng 5 C, dòng 1 A. Chọn [C]',),
    ('Lực tác dụng lên A do B gây ra. Chọn [C]','Hai điện tích A và B'),
    ('Vì AB = 10 cm, C là trung điểm nên CA = CB. Chọn [C]','Ba điểm'),
    ('Vì A nên. Chọn [C]',),
]
sai, tu = [], 0
for giai, *de in DOI_NGHICH:
    x = MD._xet_pa(Q('x', 1, de[0] if de else 'Giá trị là', ('5 m.', '10 m.', '15 m.', '20 m.'), '', re.sub(r'\[([A-D])\]', r'\1', giai)))[0]
    tu += not x
    if x:
        ds_ = list(x['sol'])
        for a, c in x['cho']:
            ds_[a] = f'[{c}]'
        if ''.join(ds_) != giai:
            sai.append((''.join(ds_), giai))
check(f'{len(DOI_NGHICH)} lời giải đối nghịch: không đổi nhầm chữ nào, từ chối {tu} câu', not sai and tu <= 25, (tu, sai))
for pa, chu in ((('đúng.', 'sai.', 'Cả A và B.', 'khác.'), 'nhắc'), (('x.', 'y.', 'z.', 'A, C đúng.'), 'nhắc'), (('A và B.', 'x', 'y', 'z'), 'nhắc'), (('x', 'Hai phương án trên đều sai.', 'y', 'z'), 'đứng trên'),
                (('x', 'y', '', 'z'), 'hình')):
    check(f'phương án {pa} → không đảo câu', not xet('Chọn B', pa=pa)[0] and chu in xet('Chọn B', pa=pa)[1], xet('Chọn B', pa=pa))
for t in ('Tất cả đều đúng.', 'Cả ba phương án trên.', 'Không có phương án nào đúng.', 'Tất cả các phương án trên đều sai.', 'Cả ba đáp án trên đều đúng', 'Cả ba hiện tượng trên.', 'Cả 3 đơn vị trên', 'Tất cả đều không đúng.', 'Không có đáp án đúng.', 'Cả ba công thức trên đều đúng',
          'Tất cả các tính chất nói trên.', 'Cả ba yếu tố', 'Các đáp án đều sai'):
    x = xet('Chọn B', pa=('x', 'y', 'z', t))[0]
    check(f'"{t}" đứng yên, ba phương án kia vẫn đảo', x and x['yen'] == {3}, xet('Chọn B', pa=('x', 'y', 'z', t)))
check('phương án thường có chữ "trên", "cả" không bị coi là phương án gộp', all((lambda x: x and not x['yen'])(xet('Chọn B', pa=('x', 'y', 'z', t))[0]) for t in ('nằm trên mặt phẳng nghiêng.', 'cả động năng và thế năng.', 'hai đầu dây trên và dưới.', 'vật ở phía trên')))
check('phương án nói về vật lí có chữ A, B vẫn đảo được', xet('Chọn B', de='Hai điểm A và B', pa=('tại A.', 'tại B.', 'giữa A và B.', 'ngoài đoạn AB.'))[0], xet('Chọn B', de='Hai điểm A và B', pa=('tại A.', 'tại B.', 'giữa A và B.', 'ngoài đoạn AB.')))
check('đề gọi "đồ thị A", "phương án C" → không đảo', not xet('Chọn B', de='So sánh đồ thị A với đồ thị B')[0])
check('đáp án Thầy ghi khác đáp án AI: vẫn đảo, mỗi bên đi theo nội dung của nó', (lambda x: x and x['dung'] == 2 and len(x['cho']) == 1)(xet('Chọn B', da='C')[0]))

print('D. Ý a)–d) của câu Đúng–Sai')
Y4 = ('Chu kì của vật là 2 s.', 'Biên độ của vật là 5 cm.', 'Tốc độ cực đại là 10 cm/s.', 'Pha ban đầu bằng không.')
for giai, ra in (
        ('a) Đúng, b) Sai, c) Đúng, d) Sai.', 'a) Sai, b) Đúng, c) Sai, d) Đúng.'),
        ('Ta có T = 2 s.\na) Đúng. Vì T = 2 s.\nb) Sai. Biên độ 4 cm.\nc) Đúng.\nd) Sai. Pha π/2.', 'Ta có T = 2 s.\na) Sai. Biên độ 4 cm.\nb) Đúng.\nc) Sai. Pha π/2.\nd) Đúng. Vì T = 2 s.'),
        ('a) T = 2 s ⇒ ĐÚNG\nb) A = 4 cm ⇒ SAI\nc) v = 10 ⇒ ĐÚNG\nd) ⇒ SAI\n=> a) Đúng, b) Sai, c) Đúng, d) Sai', 'a) A = 4 cm ⇒ SAI\nb) v = 10 ⇒ ĐÚNG\nc) ⇒ SAI\nd) T = 2 s ⇒ ĐÚNG\n=> a) Sai, b) Đúng, c) Sai, d) Đúng')):
    x = MD._xep_giai_y(giai, [1, 2, 3, 0])
    check(f'lời giải xếp lại: {giai.splitlines()[0]}', x == ra, x)
check('"theo ý a" trong lời giải đổi thành chữ mới', 'theo ý d' in (MD._xep_giai_y('a) Đúng.\nb) Sai, theo ý a.\nc) Đúng.\nd) Sai.', [1, 2, 3, 0]) or ''))
for giai, ra in (('Các ý đúng: a, c.\na) Đúng.\nb) Sai.\nc) Đúng.\nd) Sai.', 'Các ý đúng: d, b.\na) Sai.\nb) Đúng.\nc) Sai.\nd) Đúng.'), ('a) Đúng.\nb) Sai, theo ý a và c.\nc) Đúng.\nd) Sai.', 'a) Sai, theo ý d và b.\nb) Đúng.\nc) Sai.\nd) Đúng.')):
    check(f'danh sách ý trong lời giải đổi đủ chữ: {giai.splitlines()[0]}', MD._xep_giai_y(giai, [1, 2, 3, 0]) == ra, MD._xep_giai_y(giai, [1, 2, 3, 0]))
for giai in ('a) Đúng.\nb) Sai, vì theo a chu kì là 2 s.\nc) Đúng.\nd) Sai.', 'a) Đúng.\nb) Sai.\nc) Đúng.\nd) Sai, giống b.', 'a, c đúng; b, d sai.\na) Đúng.\nb) Sai.\nc) Đúng.\nd) Sai.'):
    check(f'chữ a–d đứng trơ, có thể là ý khác → không đảo: {giai!r}', MD._xep_giai_y(giai, [1, 2, 3, 0]) is None, MD._xep_giai_y(giai, [1, 2, 3, 0]))
check('lời giải thiếu một ý, hoặc sau ý d còn dòng không rõ của ý nào: không đảo', MD._xep_giai_y('a) Đúng. b) Sai. c) Đúng.', [1, 0, 2, 3]) is None is MD._xep_giai_y('a) Đúng.\nb) Sai.\nc) Đúng.\nd) Sai.\nVì biên độ là 4 cm.', [1, 0, 2, 3]))
for t in ('Khi đó vận tốc là 5 m/s.', 'Từ kết quả ý a suy ra T = 2 s.', 'Lực này hướng lên.', 'Vật vẫn chuyển động thẳng đều.', 'Sau đó vật dừng lại.', 'Độ lớn gấp đôi giá trị trên.', 'Suy ra chu kì là 2 s.', 'Như vậy, v = 2 m/s.', 'Tiếp tục nung thì áp suất tăng.', 'Trong quá trình tiếp sau, khí toả nhiệt.', 'Từ đây gia tốc bằng 2.',
          'Áp suất nói trên lớn hơn áp suất khí quyển.', 'Động năng trên bằng 5 J.'):
    check(f'ý "{t}" dựa vào ý khác → không đảo', not MD._xet_y(DS('y', 1, 'x', (Y4[0], t, Y4[2], Y4[3]), 'ĐSĐS'))[0])
check('bốn ý độc lập → đảo được', MD._xet_y(DS('y', 1, 'x', Y4, 'ĐSĐ?'))[0])
check('"vật nằm trên mặt bàn" không phải "vật nói trên": vẫn đảo', MD._xet_y(DS('y', 1, 'x', ('Vật nằm trên mặt bàn.', *Y4[1:]), 'ĐSĐS'))[0])

print('E. Cả đề')


def png(ten):
    from PIL import Image as PI
    PI.new('RGB', (60, 40), (200, 60, 60)).save(os.path.join(TMP, ten))
    return Image(id=ten, filename=ten, width=60, height=40)


HINH = [png(f'h{i}.png') for i in range(6)]
NHIEU = [('Đơn vị của tần số là', ('giây.', 'héc.', 'mét.', 'niutơn.'), 'B'), ('Chu kì của con lắc lò xo tỉ lệ thuận với', ('độ cứng.', 'biên độ.', 'gia tốc.', 'căn bậc hai của khối lượng.'), 'D'),
         ('Sóng ngang truyền được trong', ('chất rắn.', 'chất khí.', 'chân không.', 'chất lỏng lí tưởng.'), 'A'), ('Đại lượng đặc trưng cho quán tính là', ('lực.', 'vận tốc.', 'khối lượng.', 'gia tốc.'), 'C')]


def de_day() -> Document:
    I = [Q('m1', 1, 'Một vật dao động với biên độ A = 5 cm. Quãng đường trong một chu kì là', ('5 cm.', '10 cm.', '20 cm.', '40 cm.'), 'C', 'Quãng đường trong một chu kì là 4A = 20 cm.\nPhương án A sai vì chỉ lấy biên độ A.\n=> Chọn C.'),
         Q('m2', 2, 'Dùng số liệu ở câu 1. Li độ cực đại là', ('5 cm.', '2 cm.', '3 cm.', '4 cm.'), '', 'Theo câu 1 thì A = 5 cm. Đáp án A'),
         Q('m3', 3, 'Đồ thị nào biểu diễn chuyển động thẳng đều?', ('', '', '', ''), 'D', 'Chọn D', option_images=[[HINH[i]] for i in range(4)]),
         Q('m4', 4, 'Phát biểu nào đúng?', ('Sóng âm là sóng cơ.', 'Sóng âm truyền trong chất khí.', 'Sóng âm truyền trong chất rắn.', 'Cả ba phát biểu trên.'), 'D', 'A, B, C đều đúng nên chọn D.'),
         Q('m5', 5, 'Chọn phát biểu đúng.', ('Lực là đại lượng vectơ.', 'Lực đo bằng jun.', 'Cả A và B.', 'Không có lực.'), 'A', 'Chọn A'),
         Question(id='v1', number=1, kind='vi_du', text='Tính chu kì của con lắc đơn dài 1 m.', ai_solution='T = 2 s'),
         Q('g1', 6, 'Tốc độ của xe là', ('5 m/s.', '10 m/s.', '15 m/s.', '20 m/s.'), 'B', 'Chọn B', group_id='G', shared_context='Sử dụng dữ liệu sau để trả lời Câu 6 và Câu 7: Một xe chạy đều 100 m trong 10 s.', shared_images=[HINH[4]]),
         Q('g2', 7, 'Thời gian xe đi 50 m là', ('5 s.', '10 s.', '15 s.', '20 s.'), 'A', 'Theo câu 6, v = 10 m/s.\n=> Chọn A.', group_id='G'),
         Q('m8', 8, 'Trong câu trên, nếu xe chạy nhanh gấp đôi thì thời gian là', ('2,5 s.', '10 s.', '5 s.', '1 s.'), 'A', 'Chọn A')]
    I += [Q(f'n{k}', 9 + k, f'{de} (lần {k})', pa, da, f'=> Chọn {da}') for k in range(8) for de, pa, da in [NHIEU[k % 4]]]
    return Document(title='Kiểm tra giữa kì', grade=11, sections=[
        Section(id='s0', type='ly_thuyet', label='LÝ THUYẾT', is_theory=True, questions=[Question(id='lt', number=1, text='Dao động điều hoà là dao động có li độ theo hàm cosin.')]),
        Section(id='s1', type='trac_nghiem_lua_chon', label='PHẦN I. TRẮC NGHIỆM', intro='Thí sinh trả lời từ câu 1 đến câu 16.', questions=I),
        Section(id='s2', type='dung_sai', label='PHẦN II. ĐÚNG SAI', questions=[
            DS('t1', 1, 'Xét một vật dao động.', Y4, 'ĐSĐS', 'a) Đúng.\nb) Sai.\nc) Đúng.\nd) Sai.'), DS('t2', 2, 'Xét con lắc đơn.', ('Chu kì là 2 s.', 'Khi đó tần số là 1 Hz.', 'Dây dài 1 m.', 'Vật nặng 100 g.'), 'ĐSĐ?', 'a) Đúng, b) Sai, c) Đúng, d) Đúng'),
            DS('t3', 3, 'Xét sóng nước.', ('Sóng nước là sóng cơ.', 'Bước sóng là 2 m.', 'Tần số là 5 Hz.', 'Tốc độ là 10 m/s.'), '', 'a) Đúng, b) Đúng, c) Sai, d) Sai')]),
        Section(id='s3', type='tra_loi_ngan', label='PHẦN III. TRẢ LỜI NGẮN', questions=[Question(id='k1', number=1, text='Tính chu kì (s) khi f = 0,5 Hz.', correct_answer='2'), Question(id='k2', number=2, text='Tính tần số ở câu 1 (Hz) khi T = 4 s.', ai_solution='f = 1/T.\n=> Đáp số: 0,25'),
                                                                                      Question(id='k3', number=3, text='Tính biên độ (cm).')]),
        Section(id='s4', type='tu_luan', label='PHẦN IV. TỰ LUẬN', questions=[Question(id='e1', number=1, text='Nêu định nghĩa sóng cơ.', ai_solution='Sóng cơ là dao động lan truyền.')])])


D = de_day()
nguyen = json.dumps(D.to_dict(), ensure_ascii=False)
R = MD.lap(D, MA4, 7, dao_y=True)
ds = [Document.from_dict(m['document']) for m in R['ma']]
check('M10 đề gốc không bị sửa một chữ', json.dumps(D.to_dict(), ensure_ascii=False) == nguyen)
check('M8 cùng hạt giống ra y hệt, khác hạt giống ra khác', MD.lap(D, MA4, 7, dao_y=True) == R and MD.lap(D, MA4, 8, dao_y=True) != R)
check('M1 đủ câu, mỗi câu đúng một lần, mọi mã', all(sorted(q.id for q in s.questions) == sorted(q.id for q in t.questions) for d in ds for s, t in zip(D.sections, d.sections)))
check('M2 lý thuyết và ví dụ đứng yên chỗ cũ', all(d.sections[0].questions[0].id == 'lt' and d.sections[1].questions[5].id == 'v1' and d.sections[1].questions[5].number == 1 for d in ds))
check('số câu mỗi phần vẫn 1, 2, 3… (không tính ví dụ)', all([q.number for q in d.sections[1].questions if q.kind != 'vi_du'] == list(range(1, 17)) for d in ds))
vt = [{q.id: (j, q) for j, q in enumerate(d.sections[1].questions)} for d in ds]
check('M3 câu ghép đi liền, đúng thứ tự, dữ liệu và hình ở câu đầu', all(v['g2'][0] == v['g1'][0] + 1 and v['g1'][1].shared_context and v['g1'][1].shared_images and not v['g2'][1].shared_context for v in vt))
check('M3 câu dẫn mang số câu mới', all(f'Câu {v["g1"][1].number} và Câu {v["g2"][1].number}' in v['g1'][1].shared_context for v in vt), [v['g1'][1].shared_context for v in vt])
check('M4 "câu 1" đổi số, đi liền sau câu nó nhắc', all(v['m2'][1].text.startswith(f'Dùng số liệu ở câu {v["m1"][1].number}.') and f'Theo câu {v["m1"][1].number} thì' in v['m2'][1].ai_solution and v['m2'][0] == v['m1'][0] + 1 for v in vt))
check('M4 "câu trên" vẫn đứng ngay sau câu cũ', all(v['m8'][0] == v['g2'][0] + 1 for v in vt))
check('lời dặn "từ câu 1 đến câu 16" giữ nguyên', all(d.sections[1].intro == D.sections[1].intro for d in ds))
check('M5 lời giải câu có biên độ A: chữ chỉ phương án đổi, kí hiệu A giữ', all((lambda q: '4A = 20 cm' in q.ai_solution and 'biên độ A.' in q.ai_solution and re.search(r'Phương án (\w) sai', q.ai_solution).group(1) == next(o[0] for o in q.options if o[3:] == '5 cm.')
                                                                                 and q.ai_solution.endswith(f'Chọn {q.correct_answer}.') and next(o for o in q.options if o[0] == q.correct_answer)[3:] == '20 cm.')(v['m1'][1]) for v in vt), [v['m1'][1].ai_solution for v in vt])
check('M5 phương án toàn hình: hình đi theo phương án đúng', all((lambda q: q.option_images['ABCD'.index(q.correct_answer)][0].filename == 'h3.png' and sorted(x[0].filename for x in q.option_images) == ['h0.png', 'h1.png', 'h2.png', 'h3.png'])(v['m3'][1]) for v in vt))
check('M5 "Cả ba phát biểu trên" luôn ở D, còn là đáp án', all(v['m4'][1].options[3] == 'D. Cả ba phát biểu trên.' and v['m4'][1].correct_answer == 'D' for v in vt))
check('M5 câu có "Cả A và B" không đảo, có lí do', all(v['m5'][1].options == cau(D, 'm5').options for v in vt) and any('Câu 5 phần I không đảo phương án' in x for x in R['nhac']), R['nhac'])
check('M5 có đảo thật: mỗi câu đảo được có ít nhất hai chữ đáp án khác nhau ở bốn mã', sum(len({v[i][1].correct_answer or AZ.ai_mcq(v[i][1].ai_solution) for v in vt}) > 1 for i in vt[0] if i not in ('v1', 'm4', 'm5')) >= 12)
yt = [{q.id: q for q in d.sections[2].questions} for d in ds]
D_Y = dict(zip(Y4, 'ĐSĐS'))
check('M6 bật đảo ý: đáp án và lời giải đi theo ý', all(x['t1'].correct_answer == ''.join(D_Y[y[3:]] for y in x['t1'].sub_items) and [{True: 'Đ', False: 'S'}[v] for v in AZ.ai_tf(x['t1'].ai_solution)] == list(x['t1'].correct_answer) for x in yt)
      and len({tuple(x['t1'].sub_items) for x in yt}) > 1)
check('M6 "Khi đó…": câu đó không đảo ý, có lí do', all(x['t2'].sub_items == cau(D, 't2').sub_items for x in yt) and any('Câu 2 phần II không đảo ý' in x for x in R['nhac']))
R0 = MD.lap(D, MA4, 7)
check('M6 mặc định không đảo ý', all(cau(Document.from_dict(m['document']), i).sub_items == cau(D, i).sub_items for m in R0['ma'] for i in ('t1', 't2', 't3')))
for ten, r in (('có đảo ý', R), ('mặc định', R0)):
    chu = [[b['dap_an'] for b in m['bang'] if b['phan'] == 'I'] for m in r['ma']]
    check(f'M7 {ten}: chữ cái rải đều (lệch nhau ≤ 2), không quá ba câu liền cùng chữ, chuỗi đáp án khác nhau', all(max(map(c.count, 'ABCD')) - min(map(c.count, 'ABCD')) <= 2 and not re.search(r'(.)\1\1\1', ''.join(c)) for c in chu) and len(set(map(tuple, chu))) == 4, chu)
    goc = [[b['goc'] for b in m['bang'] if b['phan'] == 'I'] for m in r['ma']]
    check(f'M7 {ten}: hai mã không trùng quá 40 % câu cùng số', all(sum(x == y for x, y in zip(goc[a], goc[b])) <= .4 * 16 for a in range(4) for b in range(a)), goc)
b1 = {(b['phan'], b['goc']): b for b in R['ma'][1]['bang']}
check('bảng đáp án: đủ câu, không có lý thuyết và ví dụ', all(len(m['bang']) == 16 + 3 + 3 + 1 for m in R['ma']))
check('bảng khớp bộ đọc đáp án Azota của chính mã đó', all([b['dap_an'] for b in m['bang'] if b['phan'] == 'I'] == [it['answer'] for it in AZ.build_plan(Document.from_dict(m['document']))['parts'][0]['items'] if it['q'].kind != 'vi_du'] for m in R['ma']))
check('trả lời ngắn lấy đáp số, câu chưa có đáp án ghi "—" và nhắc, tự luận ghi "xem lời giải"', b1['III', 1]['dap_an'] == '2' and b1['III', 2]['dap_an'] == '0,25' and b1['III', 3]['dap_an'] == '—' and b1['IV', 1]['dap_an'] == 'xem lời giải' and any('Câu 3 phần III' in x and '—' in x for x in R['nhac']), (b1['III', 3], R['nhac']))
check('cột thứ tự: "CADB" là phương án A mới lấy từ C cũ', all((lambda q, g: [o[3:] for o in q.options] == [g.options['ABCD'.index(c)][3:] for c in b['thu_tu']])(cau(ds[k], cau_id), cau(D, cau_id))
      for k, m in enumerate(R['ma']) for b in m['bang'] if b['phan'] == 'I' and b['thu_tu'] for cau_id in [next(q.id for q in D.sections[1].questions if q.kind != 'vi_du' and q.number == b['goc'])]))
x = MD.lap(D, '1, 2', 3, dao_cau=False)
check('tắt đảo câu: thứ tự câu như đề gốc, phương án vẫn đảo', all([q['id'] for q in s['questions']] == [q.id for q in t.questions] for m in x['ma'] for s, t in zip(m['document']['sections'], D.sections)) and any(b['thu_tu'] for b in x['ma'][0]['bang']))
x = MD.lap(D, '1, 2', 3, dao_pa=False)
check('tắt đảo phương án: phương án như đề gốc, câu vẫn đảo', all(cau(Document.from_dict(m['document']), q.id).options == q.options for m in x['ma'] for s in D.sections for q in s.questions) and not any(b['thu_tu'] for b in x['ma'][0]['bang']) and x['ma'][0]['bang'][0]['goc'] != x['ma'][1]['bang'][0]['goc'])
check('không còn gì để đảo: nói thẳng hai mã giống hệt nhau', any('giống hệt' in y for y in MD.lap(D, '1, 2', 3, dao_cau=False, dao_pa=False)['nhac']))
check('đề chỉ có lý thuyết: báo lỗi', 'chưa có câu hỏi' in loi_cua(MD.lap, Document(title='x', sections=D.sections[:1]), MA4))
E = de_day()
for n, q in zip((1, 2, 2, 5), E.sections[1].questions):
    q.number = n
x = MD.lap(E, '1, 2')
check('đề gốc đánh số lặp: các mã đánh lại từ 1 và nói rõ', all([b['so'] for b in m['bang'] if b['phan'] == 'I'] == list(range(1, 17)) for m in x['ma']) and any('đánh số lại' in y for y in x['nhac']), x['nhac'])
E = de_day()
cau(E, 'k1').text = 'Dùng kết quả ở câu 3 phần I. Tính chu kì.'
cau(E, 'n0').text += ' như đồ thị ở câu 1 phần III'
x = MD.lap(E, MA4)
check('nhắc sang phần khác: số vẫn chỉ đúng câu, nêu trong lời nhắc nếu phải giữ chỗ', all(f'câu {cau(d, "m3").number} phần I.' in cau(d, 'k1').text and f'câu {cau(d, "k1").number} phần III' in cau(d, 'n0').text for m in x['ma'] for d in [Document.from_dict(m['document'])]), x['nhac'])

E = de_day()
cau(E, 'n3').text = 'Từ hai câu trên, chọn kết luận đúng.'
check('"hai câu trên": cả ba câu đi liền', all((lambda v: v['n3'] == v['n2'] + 1 == v['n1'] + 2)({q['id']: j for j, q in enumerate(m['document']['sections'][1]['questions'])}) for m in MD.lap(E, MA4)['ma']))

E = de_day()
cau(E, 'n4').text, cau(E, 'n4').images = 'Hình 2 là đồ thị li độ theo thời gian. Chu kì là', [HINH[5]]
cau(E, 'n6').text, cau(E, 'n1').text = 'Dựa vào đồ thị trên, tần số là', 'Tốc độ của vật ở Hình 2 là'
check('"đồ thị trên", "Hình 2": đi liền với câu có hình, đứng sau câu ấy', all((lambda v: sorted((v['n1'], v['n4'], v['n6'])) == list(range(min(v['n1'], v['n4']), v['n6'] + 1)) and v['n4'] < v['n6'])({q['id']: j for j, q in enumerate(m['document']['sections'][1]['questions'])}) for m in MD.lap(E, MA4)['ma']))



def noi(de_a, de_b, hat=range(20)):
    """Câu a (số 4) rồi câu b (số 5) giữa mười câu khác → số mã mà b không còn đứng ngay sau a."""
    d = Document(title='x', sections=[Section(id='s', type='trac_nghiem_lua_chon', label='PHẦN I', questions=[*(Q(f'x{j}', j, f'Câu lẻ {j}', '1234', 'A') for j in range(1, 4)), Q('a', 4, de_a, '1234', 'A', 'Chọn A'), Q('b', 5, de_b, '1234', 'B', 'Chọn B'), *(Q(f'y{j}', j, f'Câu lẻ {j}', '1234', 'A') for j in range(6, 12))])])
    vt = [[q['id'] for q in m['document']['sections'][0]['questions']] for h in hat for m in MD.lap(d, MA4, h)['ma']]
    return sum(v.index('b') != v.index('a') + 1 for v in vt)


LO_XO = 'Một con lắc lò xo có k = 100 N/m, m = 100 g dao động với biên độ 5 cm. Chu kì là'
for a, b in (('Sử dụng các thông tin sau cho hai câu kế tiếp: Đoạn dây dài 20 cm mang dòng 5 A đặt trong từ trường 0,2 T. Lực từ cực đại là', 'Khi dây hợp với cảm ứng từ góc 30° thì lực từ là'), (LO_XO + ' (dùng cho câu này và 2 câu sau)', 'Cơ năng là'), (LO_XO, 'Với dữ kiện trên, cơ năng của con lắc là'),
             (LO_XO, 'Tần số góc của hệ dao động trên xấp xỉ bao nhiêu?'), (LO_XO, 'Con lắc trên có tần số góc'), (LO_XO, 'Vẫn con lắc nói trên, cơ năng là')):
    check(f'M4 câu dùng chung dữ liệu không ghi số câu vẫn đi liền: "{(a if a != LO_XO and not a.startswith(LO_XO) else b)[:48]}…"', not noi(a, b), noi(a, b))
check('"trên" chỉ nơi chốn thì không dính', noi(LO_XO, 'Vật nằm yên trên mặt phẳng nghiêng. Lực ma sát là') > 40 < noi(LO_XO, 'Một con lắc đơn dao động nhỏ. Chu kì của con lắc trên Trái Đất là'))
for t in ('Với dữ kiện trên, cơ năng là', 'Theo câu trên thì tần số là'):
    E = Document(title='x', sections=[Section(id='s0', type='trac_nghiem_lua_chon', label='PHẦN I', questions=[Q(f'x{j}', j, f'Câu lẻ {j}', '1234', 'A') for j in range(1, 7)]), Section(id='s', type='trac_nghiem_lua_chon', label='PHẦN II', questions=[Q('b', 1, t, '1234', 'B'), *(Q(f'y{j}', j, f'Câu {j} lẻ', '1234', 'A') for j in range(2, 8))])])
    x = [m['document']['sections'] for h in range(5) for m in MD.lap(E, MA4, h)['ma']]
    check(f'"{t[:18]}…" ở ngay đầu phần: câu ấy và câu cuối phần trước đứng yên, không bị chặn', all(a['questions'][-1]['id'] == 'x6' and b['questions'][0]['id'] == 'b' for a, b in x) and len({q['questions'][0]['id'] for q, _ in x}) > 1)
E = Document(title='x', sections=[Section(id='s0', type='trac_nghiem_lua_chon', label='PHẦN I', questions=[Q(f'x{j}', j, f'Câu lẻ {j}', '1234', 'A') for j in range(1, 13)]),
                                  Section(id='s', type='tra_loi_ngan', label='PHẦN II', intro='Bài 1: Tính lực căng.\nBài 5: Tính gia tốc.', questions=[Question(id=f'k{j}', number=j, text=f'Tính đại lượng {j}.' + (' Dùng số liệu ở câu 9.' if j == 2 else ''), correct_answer=str(j)) for j in range(1, 7)])])
x = [Document.from_dict(m['document']) for h in range(15) for m in MD.lap(E, MA4, h)['ma']]
check('nhắc "ở câu 9" của phần khác mà không ghi phần, lời dẫn có nhãn "Bài 5:": không chặn, câu 9 đứng yên, số vẫn đúng', all(d.sections[0].questions[8].id == 'x9' and 'ở câu 9.' in cau(d, 'k2').text and d.sections[1].intro == E.sections[1].intro for d in x))
E = de_day()
cau(E, 't3').sub_items[1] = 'b) Theo kết quả ở câu 1, bước sóng là 2 m.'
x = [Document.from_dict(m['document']) for m in MD.lap(E, MA4, 3)['ma']]
check('ý b) nhắc "ở câu 1": đổi theo số mới, đứng sau câu ấy', all(cau(d, 't3').sub_items[1] == f'b) Theo kết quả ở câu {cau(d, "t1").number}, bước sóng là 2 m.' and cau(d, 't3').number > cau(d, 't1').number for d in x) and len({cau(d, 't1').number for d in x}) > 1, [cau(d, 't3').sub_items[1] for d in x])
GHEP = Document(title='Đề ghép', sections=[
    Section(id='p0', type='ly_thuyet', label='PHẦN I. LÝ THUYẾT', is_theory=True, questions=[Question(id='lt', number=1, text='Định nghĩa.')]),
    Section(id='p1', type='trac_nghiem_lua_chon', label='PHẦN II. TRẮC NGHIỆM', questions=[Q(f'a{j}', j, f'Câu {j} a', '1234', 'A') for j in range(1, 5)]), Section(id='p2', type='trac_nghiem_lua_chon', questions=[Q(f'b{j}', j, f'Câu {j} b', '1234', 'B') for j in range(5, 8)]),
    Section(id='p3', type='dung_sai', questions=[DS('c1', 1, 'Xét vật', Y4, 'ĐSĐS'), DS('c2', 2, 'Xét vật khác', Y4, 'ĐĐSS')]), Section(id='p4', type='trac_nghiem_lua_chon', label='PHẦN I', questions=[Q(f'd{j}', j, f'Câu {j} d', '1234', 'C') for j in range(1, 5)]),
    Section(id='p5', type='trac_nghiem_lua_chon', label='PHẦN I', questions=[Q(f'e{j}', j, f'Câu {j} e', '1234', 'D') for j in range(1, 5)]), Section(id='p6', type='tra_loi_ngan', label='BÀI TẬP THÊM', questions=[Question(id='f1', number=1, text='Tính.')])])
RG = MD.lap(GHEP, '1, 2')
check('M11 tên phần theo tiêu đề in trên đề: phần lý thuyết mang số, phần nối tiếp không tiêu đề, phần không tiêu đề đánh lại từ 1, hai PHẦN I, tiêu đề không số', [b['phan'] for b in RG['ma'][1]['bang']] == ['II'] * 7 + ['III'] * 2 + ['I'] * 4 + ['I (lần 2)'] * 4 + ['BÀI TẬP THÊM']
      and [b['so'] for b in RG['ma'][1]['bang']] == [*range(1, 8), 1, 2, *range(1, 5), *range(1, 5), 1] and [p['phan'] for p in RG['phan']] == ['II', 'III', 'I', 'I (lần 2)', 'BÀI TẬP THÊM'] and any('Câu 1 phần BÀI TẬP THÊM của đề gốc chưa đủ đáp án' in y for y in RG['nhac']), (RG['phan'], RG['nhac'], [b['phan'] for b in RG['ma'][1]['bang']]))
that = MD.kiem_ma
MD.kiem_ma = lambda *a: (_ for _ in ()).throw(MD.LoiMa('thử'))
check('lap() có gọi bộ tự kiểm: kiem_ma chê thì không giao đề', loi_cua(MD.lap, D, MA4) == 'thử')
MD.kiem_ma = that

print('F. Mức độ Thầy đã duyệt')
E = de_day()
for e in M.collect(E):
    muc = dict(zip('abcd', ('B', 'H', 'H', 'VD'))) if e['kind'] == 'tf' else {'chung': 'VD' if e['q'].id == 'm1' else 'B'}
    e['q'].levels = {i: {'level': m, 'hash': e['hash']} for i, m in muc.items()}
    e['q'].level_ai = {'hash': e['hash'], 'ruleset': M.RULESET_VERSION, 'items': [{'item': i, 'level': m} for i, m in muc.items()]}
cau(E, 'n1').levels['chung']['hash'] = 'cu'                       # đề đã sửa sau khi duyệt
x = MD.lap(E, MA4, 5, dao_y=True)
kq = []
for m in x['ma']:
    d = Document.from_dict(m['document'])
    for e in M.collect(d):
        q, g = e['q'], cau(E, e['q'].id)
        cu = M.approved_levels(g, *(lambda z: (z['ids'], z['hash']))(next(y for y in M.collect(E) if y['q'].id == q.id)))
        moi = M.approved_levels(q, e['ids'], e['hash'])
        kq.append(moi == cu if e['kind'] != 'tf' else {q.sub_items['abcd'.index(k)][3:]: v for k, v in moi.items()} == {g.sub_items['abcd'.index(k)][3:]: v for k, v in cu.items()})
        kq.append(M.ai_is_fresh(q, e['hash']))
check('M8 mức đã duyệt còn hiệu lực ở mọi câu của mọi mã, ý a–d đi theo ý', all(kq) and len(kq) > 150, kq.count(False))
check('M8 mức đã hết hiệu lực từ trước thì không tự sống lại', all(cau(Document.from_dict(m['document']), 'n1').levels['chung']['hash'] == 'cu' for m in x['ma']))

import unicodedata
nfd = lambda s: unicodedata.normalize('NFD', s)
E = de_day()
for s in E.sections:
    s.intro = nfd(s.intro)
    for q in s.questions:
        q.text, q.shared_context, q.ai_solution, q.options, q.sub_items = nfd(q.text), nfd(q.shared_context), nfd(q.ai_solution), [nfd(o) for o in q.options], [nfd(o) for o in q.sub_items]
for e in M.collect(E):
    e['q'].levels = {i: {'level': 'B', 'hash': e['hash']} for i in e['ids']}
x = MD.lap(E, MA4, 7, dao_y=True)
check('đề lưu dấu tiếng Việt kiểu rời (tách từ PDF): ra đúng như đề gõ thường, mức đã duyệt không mất', [m['bang'] for m in x['ma']] == [m['bang'] for m in R['ma']] and all(M.approved_levels(e['q'], e['ids'], e['hash']) for m in x['ma'] for e in M.collect(Document.from_dict(m['document']))))

print('G. Mỗi mã một bộ số')


def tach(vd):
    d = vd['de'].split('\n')
    return d[0], d[1:]


def de_so(them=False):
    a, pa = tach(RK._VD1)
    ds, y = tach(RK._VD3)
    chung, _ = RK._VD4['de'].split('[CÂU 1]')
    con = [Question(id='x1', number=5, group_id='g', shared_context='Dùng dữ liệu sau để trả lời Câu 5, Câu 6 và Câu 7: ' + chung.replace('[DỮ LIỆU CHUNG]\n', '').strip(), text='Gia tốc của ô tô có độ lớn là', options=['A. 4 m/s².', 'B. 8 m/s².', 'C. 2 m/s².', 'D. 0,2 m/s².'], correct_answer='A'),
           Question(id='x2', number=6, group_id='g', text='Hợp lực tác dụng lên ô tô có độ lớn bao nhiêu kN?'),
           Question(id='x3', number=7, group_id='g', text='Vectơ gia tốc của ô tô', options=['A. cùng chiều chuyển động.', 'B. ngược chiều chuyển động.', 'C. bằng không.', 'D. vuông góc với vận tốc.'], correct_answer='B')]
    I = [Question(id='l1', number=1, text=a, options=pa, correct_answer=RK_DA), *(Q(f'p{k}', 2 + k, *NHIEU[k][:2], NHIEU[k][2], f'Chọn {NHIEU[k][2]}') for k in range(3))]
    if them:
        I.insert(1, Question(id='l2', number=1, text=a, options=pa, correct_answer=RK_DA))
        for n, q in enumerate(I, 1):
            q.number = n
    return Document(title='Ôn tập', grade=10, sections=[Section(id='i', type='trac_nghiem_lua_chon', label='PHẦN I', questions=I), Section(id='ii', type='khac', label='PHẦN II', questions=con),
                                                       Section(id='iii', type='dung_sai', label='PHẦN III', questions=[Question(id='d1', number=1, text=ds, sub_items=y, correct_answer='ĐSĐĐ')]),
                                                       Section(id='iv', type='tra_loi_ngan', label='PHẦN IV', questions=[Question(id='r1', number=1, text=RK._VD2['de'], correct_answer='40')])])


RK_DA = 'A'
G = de_so()
bam = {}
for qid, vd in (('l1', RK._VD1), ('x1', RK._VD4), ('d1', RK._VD3), ('r1', RK._VD2)):
    g = RK.xet(G, qid)[0]
    kh = RK.lap_khuon(copy.deepcopy(vd['json']), g, 'x')[0]
    bam[qid] = RK.bam_cau(g)
    check(f'(chuẩn bị) khuôn của {qid} đạt', RK.thu(kh, g)['trang_thai'] == 'dat', RK.thu(kh, g))
    db.save_khuon(bam[qid], RK.cau_luu(g), kh, 'dat', {}, 'x')


def khop(qid, dot, kq='khop', bo=()):
    c = RK.sinh_dot(bam[qid], dot, 'tron')['cau']
    RK.ghi_kiem(bam[qid], {x['nguon_goc']['hat_giong']: {'kq': kq, 'khuon': x['nguon_goc']['khuon'], 'bo_so': x['nguon_goc']['bo_so']} for i, x in enumerate(c) if i not in bo})


x = MD.lap(G, MA4, 1, doi_so=True)
check('chưa bộ số nào khớp: mọi mã dùng câu gốc, báo thiếu 4 khuôn kèm đợt cần giải lại', all(not m['doi_so'] for m in x['ma']) and sorted(t['bam'] for t in x['thieu']) == sorted(bam.values()) and all(t['co'] == 0 and t['can'] == 3 and t['dot'] == 0 for t in x['thieu']) and x['uoc']['luot'] == 4 and x['uoc']['usd'] > 0
      and any('chưa đủ bộ số' in y for y in x['nhac']), (x['thieu'], x['nhac']))
for i in bam:
    khop(i, 0, bo=(1,) if i == 'l1' else ())
nguyen = json.dumps(G.to_dict(), ensure_ascii=False)
truoc = {i: db.get_khuon(b)['kiem'] for i, b in bam.items()}
x = MD.lap(G, MA4, 1, doi_so=True)
dd = [Document.from_dict(m['document']) for m in x['ma']]
check('M9 mã đầu giữ số đề gốc, ba mã sau đổi đủ 6 câu', [m['doi_so'] for m in x['ma']] == [0, 6, 6, 6], ([m['doi_so'] for m in x['ma']], x['nhac'], x['thieu']))
check('M9 mỗi mã một bộ số khác nhau', all(len({cau(d, i).text + '|'.join(sorted(o[3:] for o in cau(d, i).options)) + '|'.join(cau(d, i).sub_items) for d in dd}) == 4 for i in ('l1', 'd1', 'r1')) and len({cau(d, 'x1').shared_context.split(':', 1)[1] for d in dd}) == 4)
check('M9 bộ số chưa giải lại không được dùng', all((cau(d, 'l1').nguon_goc or {}).get('hat_giong') != '0.1' for d in dd) and all(cau(d, i).nguon_goc['kiem'] == 'khop' for d in dd[1:] for i in ('l1', 'x1', 'x2', 'd1', 'r1')), [cau(d, 'l1').nguon_goc for d in dd])
check('M9 xem trước không đánh dấu bộ số đã dùng, đề gốc không đổi', truoc == {i: db.get_khuon(b)['kiem'] for i, b in bam.items()} and json.dumps(G.to_dict(), ensure_ascii=False) == nguyen)
check('M9 câu mới vẫn mang mã câu của đề gốc, tên đề không thêm "Đề 2", ra y hệt khi lập lại', all(cau(d, 'l1') and d.title == 'Ôn tập' for d in dd) and MD.lap(G, MA4, 1, doi_so=True) == x)
check('M9 câu ghép đổi số: câu dẫn mang số câu mới, ba câu đi liền', all((lambda q: [y.id for y in d.sections[1].questions] == ['x1', 'x2', 'x3'] and 'Câu 5, Câu 6 và Câu 7' in q.shared_context)(cau(d, 'x1')) for d in dd))
check('M9 đáp án câu đổi số đi theo phương án đã đảo: lời giải và ô đáp án khớp nhau', all(AZ.ai_mcq(cau(d, 'l1').ai_solution) == cau(d, 'l1').correct_answer and cau(d, 'x1').correct_answer == AZ.ai_mcq(cau(d, 'x1').ai_solution) for d in dd[1:]))
check('câu không có khuôn (lí thuyết) được nêu tên, bảng đánh dấu câu nào số mới', any('Câu 2, 3, 4 phần I' in y for y in x['nhac']) and all(b['doi_so'] == (b['goc'] == 1 or b['phan'] != 'I') for b in x['ma'][1]['bang']), x['nhac'])
x = MD.lap(G, [str(k) for k in range(1, 7)], 1, doi_so=True)
l1 = next(t for t in x['thieu'] if t['bam'] == bam['l1'])
check('sáu mã cần năm bộ số mà mới có ba, bốn: báo thiếu, mã cuối dùng câu gốc', l1['co'] == 3 and l1['can'] == 5 and l1['dot'] == 0 and [m['doi_so'] for m in x['ma']] == [0, 6, 6, 6, 5, 0] and any('mã 5, 6' in y for y in x['nhac']), (x['thieu'], [m['doi_so'] for m in x['ma']], x['nhac']))
khop('l1', 0)
RK.ghi_dung(bam['l1'], '0.0', 2)
x = MD.lap(G, MA4, 1, doi_so=True)
check('bộ số đã vào Đề 2 thì để sau cùng', all((cau(Document.from_dict(m['document']), 'l1').nguon_goc or {}).get('hat_giong') != '0.0' for m in x['ma']) and not x['thieu'])
x = MD.lap(de_so(True), ['1', '2', '3'], 1, doi_so=True)
check('hai câu y hệt trong đề: lấy hai bộ số khác nhau', all((lambda d: cau(d, 'l1').text != cau(d, 'l2').text or cau(d, 'l1').options != cau(d, 'l2').options)(Document.from_dict(m['document'])) for m in x['ma'][1:]) and x['ma'][2]['doi_so'] == 7, [m['doi_so'] for m in x['ma']])
RK.ghi_kiem(bam['r1'], {h: {**v, 'kq': 'nghi_van'} for h, v in db.get_khuon(bam['r1'])['kiem'].items()})
x = MD.lap(G, '1, 2', 1, doi_so=True)
check('bộ số "nghi vấn" không được dùng, đợt kế được chỉ ra để nhờ giải lại', x['ma'][1]['doi_so'] == 5 and [t['dot'] for t in x['thieu']] == [1], (x['ma'][1]['doi_so'], x['thieu']))

print('H. Xuất file')
exporter.IMG_DIR = AZ.IMG_DIR = TMP
import docx
import openpyxl
import pdfplumber
from soat_word import soat
RA = os.path.join(TMP, 'xuat')
os.mkdir(RA)
ST = {'school': 'Trường thử', 'teacher': 'GV thử'}
tep = MD.xuat(R, RA, ST, word=True, pdf=True, dap_an=True)
check('đủ file, đúng tên', sorted(tep) == sorted(os.listdir(RA)) == sorted([f'Mã {m}{d}' for m in MA4 for d in ('.docx', '.pdf', ' - đáp án.docx')] + ['Bảng đáp án.xlsx']), os.listdir(RA))


def doan(f):
    return [p.text for p in docx.Document(os.path.join(RA, f)).paragraphs]


w = doan('Mã 102.docx')
check('Word học sinh: có "Mã đề: 102" ngay dưới tiêu đề, không có lời giải', w[:2] == ['Kiểm tra giữa kì', 'Mã đề: 102'] and not any('Chọn' in t and '=>' in t for t in w), w[:4])
check('Word học sinh: thứ tự câu đúng như mã đề', [int(m.group(1)) for t in w for m in [re.match(r'Câu (\d+)\.', t)] if m][1:17] == list(range(1, 17)), w)
q1 = next(q for q in ds[1].sections[1].questions if q.kind != 'vi_du' and q.number == 1)
check('câu 1 trong file Word là câu 1 của mã đề', any(t.startswith('Câu 1.') and q1.text[:20] in t for t in w), (q1.text, [t for t in w if t.startswith('Câu 1.')]))
import io
from contextlib import redirect_stdout
with redirect_stdout(io.StringIO()) as nk:
    sach = [soat(os.path.join(RA, f)) for f in tep if f.endswith('.docx')]
check('soat_word sạch cả 8 file Word', not any(sach), nk.getvalue()[-700:])
w = '\n'.join(doan('Mã 103 - đáp án.docx'))
check('Word đáp án: có lời giải, chữ "Chọn" khớp bảng', 'Mã đề: 103' in w and all(re.search(r'Chọn ' + b['dap_an'], w) for b in R['ma'][2]['bang'] if b['phan'] == 'I' and b['goc'] in (1, 7)))


def chu_pdf(f):
    with pdfplumber.open(f) as p:
        return '\n'.join(t.extract_text() for t in p.pages)


p = chu_pdf(os.path.join(RA, 'Mã 104.pdf'))
check('PDF học sinh: có mã đề, có đủ câu, không có lời giải', 'Mã đề: 104' in p and 'Câu 16.' in p and not re.search(r'Chọn [A-D]|=>|⇒|Lời giải|Đáp (?:án|số)|hàm cosin.*Đúng', p), re.findall(r'.*(?:Chọn [A-D]|=>|⇒|Lời giải|Đáp (?:án|số)).*', p))


def gach(f):
    """Word đáp án → [(chữ đầu câu, các chữ cái được gạch chân)] theo thứ tự in."""
    from docx.text.paragraph import Paragraph
    ra, d = [], docx.Document(f)
    for p in (Paragraph(x, d) for x in d.element.body.iter(docx.oxml.ns.qn('w:p'))):      # cả ô bảng: bốn phương án là hình thì in thành lưới 2 × 2
        if re.match(r'Câu \d+\.', p.text):
            ra.append([p.text, ''])
        x = re.match(r'\s*([A-Da-d])\s*[.)]', ''.join(r.text for r in p.runs if r.underline))
        if x and ra:
            ra[-1][1] += x.group(1)
    return ra


def khop_bang(r, thu_muc):
    """Mỗi câu trắc nghiệm, Đúng–Sai: chữ gạch chân ở "Mã … - đáp án.docx" với ô của câu ấy ở Bảng đáp án.xlsx."""
    lech = []
    hang = [list(h) for h in openpyxl.load_workbook(os.path.join(thu_muc, 'Bảng đáp án.xlsx'))['Đáp án'].iter_rows(values_only=True)][1:]
    for k, m in enumerate(r['ma']):
        cac = [t for t in gach(os.path.join(thu_muc, f'Mã {m["ma"]} - đáp án.docx')) if not any(t[0].startswith(f'Câu {q["number"]}. {q["text"][:25]}') and (q['kind'] == 'vi_du' or s['is_theory']) for s in m['document']['sections'] for q in s['questions'])]
        for h, b, (de, g) in zip(hang, m['bang'], cac, strict=True):
            o = h[2 + k]
            dung = ''.join(c for c, v in zip('abcd', o) if v == 'Đ') if b['loai'] == 'tf' else o if b['loai'] == 'mcq' and o != '—' else ''
            if g != dung:
                lech.append((m['ma'], de[:40], 'bảng', o, 'Word', g))
    return lech


check('Word đáp án gạch chân đúng như Bảng đáp án.xlsx, từng câu của cả bốn mã', not khop_bang(R, RA), khop_bang(R, RA))
LAN = Document(title='Lẫn dạng', sections=[Section(id='s1', type='khac', label='BÀI TẬP', questions=[*(Question(id=f'e{k}', number=k, text=f'Nêu định nghĩa đại lượng thứ {k}.', ai_solution='Lời.') for k in range(1, 6)), Q('m1', 6, 'Chu kì là', ('1 s', '2 s', '3 s', '4 s'), '', 'Em nào chọn A là quên nhân 2.\n=> Chọn B'),
                                                                                                     Q('m2', 7, 'Tần số là', ('1 Hz', '2 Hz', '3 Hz', '4 Hz'), '', 'Đáp án A thiếu π nên sai. Đáp án C'), Q('m3', 8, 'Pha là', ('0', '1', '2', '3'), '', 'Vật đi → tới B rồi dừng.')]),
                                           Section(id='s2', type='dung_sai', label='PHẦN II', questions=[DS(f't{k}', k, f'Xét vật {k}', Y4, '', g) for k, g in enumerate(('a: Đúng. b: Sai. c: Đúng. d: Sai.', 'a - Đúng\nb - Sai\nc - Đúng\nd - Sai', 'a) **Đúng**. b) **Sai**. c) **Đúng**. d) **Sai**.', 'a) Đúng.\nb) Đúng nếu bỏ qua ma sát.\nc) Đúng.\nd) Sai.\n=> a) Đúng, b) Sai, c) Đúng, d) Sai'), 1)])])
RL, noi_lan = MD.lap(LAN, MA4, 2), os.path.join(TMP, 'lan')
os.mkdir(noi_lan)
check('chỉ chọn bản đáp án: chỉ có các file ấy và bảng', MD.xuat(RL, noi_lan, ST, word=False, dap_an=True) == [f'Mã {m} - đáp án.docx' for m in MA4] + ['Bảng đáp án.xlsx'])
check('phần lẫn dạng câu, lời giải Đúng–Sai viết nhiều kiểu: Word và bảng vẫn khớp', not khop_bang(RL, noi_lan) and [b['dap_an'] for b in RL['ma'][0]['bang'] if b['goc'] == 8] == ['—'] and all(b['dap_an'] == 'ĐSĐS' for m in RL['ma'] for b in m['bang'] if b['loai'] == 'tf'), (khop_bang(RL, noi_lan), RL['ma'][0]['bang'][-4:]))
wb = openpyxl.load_workbook(os.path.join(RA, 'Bảng đáp án.xlsx'))
a, b, c = ([list(h) for h in wb[t].iter_rows(values_only=True)] for t in ('Đáp án', 'Đối chiếu', 'Cách đảo'))
check('Excel sheet Đáp án: hàng là câu theo phần, cột là mã', a[0] == ['Phần', 'Câu', *MA4] and len(a) == 24 and [h[2:] for h in a[1:]] == [[m['bang'][n]['dap_an'] for m in R['ma']] for n in range(23)] and [h[0] for h in a[1:]].count('Phần I') == 16, a[:3])
check('Excel sheet Đối chiếu: tra được câu nào của đề gốc', len(b) == 1 + 4 * 23 and all(h[3] == x['goc'] and h[2] == x['so'] and h[6] == x['dap_an'] and (h[4] or '').replace(' ', '') in (x['thu_tu'], 'giữnguyên', '') for h, x in zip(b[1:], [x for m in R['ma'] for x in m['bang']])), b[:3])
c = dict(c)
check('Excel sheet Cách đảo: ghi đủ để lập lại đúng bộ ấy', MD.lap(D, c['Danh sách mã'], int(c['Cách đảo số']), dao_cau=c['Đảo câu trong từng phần'] == 'có', dao_pa=c['Đảo phương án A–D'] == 'có', dao_y=c['Đảo ý a)–d) câu Đúng–Sai'] == 'có')['ma'] == R['ma'], c)
E14 = de_day()
cau(E14, 'k1').correct_answer, cau(E14, 'k3').correct_answer, cau(E14, 'e1').correct_answer = '=2+3', '= 5 cm', '=> 5 m/s'
MD.ghi_bang(MD.lap(E14, ['=1', '2'], 1), os.path.join(TMP, 'bang.xlsx'))
x = [o for ws in openpyxl.load_workbook(os.path.join(TMP, 'bang.xlsx')) for h in ws.iter_rows() for o in h]
check('đáp án, mã đề bắt đầu bằng "=": là chữ, không ô nào thành công thức (Excel sẽ không mở được file)', not any(o.data_type == 'f' for o in x) and {'=2+3', '5', '=> 5 m/s', '=1'} <= {o.value for o in x} and '= 5 cm' not in {o.value for o in x}, [o.value for o in x if o.data_type == 'f'])
MD.ghi_bang(RG, os.path.join(TMP, 'ghep.xlsx'))
g = [h[0] for h in openpyxl.load_workbook(os.path.join(TMP, 'ghep.xlsx'))['Đáp án'].iter_rows(values_only=True)][1:]
exporter.export_word(Document.from_dict(RG['ma'][0]['document']), os.path.join(TMP, 'ghep.docx'), False, dict(ST))
w = [t for t in (p.text for p in docx.Document(os.path.join(TMP, 'ghep.docx')).paragraphs) if re.match('PHẦN|BÀI TẬP', t)]
check('Excel cột Phần là tên phần in trên Word, không phải thứ tự phần', g == ['Phần II'] * 7 + ['Phần III'] * 2 + ['Phần I'] * 4 + ['Phần I (lần 2)'] * 4 + ['BÀI TẬP THÊM'] and w[0].startswith('PHẦN I. LÝ') and w[1].startswith('PHẦN II.'), (g, w))
check('Excel đáp án đọc từ file Word: đề ghi đáp án nào thì phương án ấy đúng nội dung', all((lambda q, g: next(o for o in q.options if o[0] == h[2 + k])[3:] == next(o for o in g.options if o[0] == g.correct_answer)[3:])(q, cau(D, q.id))
      for k, d in enumerate(ds) for q in d.sections[1].questions if q.kind != 'vi_du' and q.id != 'm2' for h in [a[q.number]]))


def bo(f):
    with zipfile.ZipFile(f) as z:
        return {n: z.read(n) for n in z.namelist() if n not in ('docProps/core.xml',)}


for f, duoi in ((exporter.export_word, 'docx'), (exporter.export_pdf, 'pdf')):
    m1, m2 = (os.path.join(TMP, f'{t}.{duoi}') for t in ('cu', 'moi'))
    f(D, m1, True, dict(ST))
    f(D, m2, True, {**ST, 'ma_de': ''})
    if duoi == 'docx':
        d2 = os.path.join(TMP, 'co.docx')
        f(D, d2, True, {**ST, 'ma_de': '9'})
        p1, p2 = ([(p.text, p.style.name, p.alignment, [(r.text, r.bold, r.font.size) for r in p.runs]) for p in docx.Document(x).paragraphs] for x in (m1, d2))
        check('Word không có khoá ma_de: y hệt; có khoá: chỉ thêm đúng một đoạn', bo(m1) == bo(m2) and p2[:1] + p2[2:] == p1 and p2[1][0] == 'Mã đề: 9')
    else:
        t1, t2 = map(chu_pdf, (m1, m2))
        check('PDF không có khoá ma_de: chữ y hệt, không có "Mã đề"', t1 == t2 and 'Mã đề' not in t1)

print('I. Điểm cuối /api/made/*')
_ts = __import__('threading').Thread.start
__import__('threading').Thread.start = lambda s: None if getattr(s._target, '__name__', '') == '_cleanup_old_files' else _ts(s)
import app as A
__import__('threading').Thread.start = _ts
LUU = [os.path.join(TMP, x) for x in ('luu', 'one')]
for x in LUU:
    os.mkdir(x)
A.get_settings = lambda: {**ST, 'save_dir': LUU[0], 'onedrive_dir': LUU[1]}
api = A.app.test_client()
than = {'document': D.to_dict(), 'ma': MA4, 'hat_giong': 7, 'dao_cau': True, 'dao_pa': True, 'dao_y': True, 'doi_so': False}
r = api.post('/api/made/xem', json=than).get_json()
check('/xem trả đúng bảng của lap(), không kèm cả tài liệu, không ghi file', [m['bang'] for m in r['ma']] == [m['bang'] for m in MD.lap(D, MA4, 7, dao_y=True)['ma']] and 'document' not in r['ma'][0] and r['phan'][0]['phan'] == 'I' and not os.listdir(LUU[0]) and not os.listdir(A.EXPORT_DIR))
for tat in ({'dao_cau': False}, {'dao_pa': False}, {'dao_y': False}, {'dao_cau': False, 'dao_pa': False, 'dao_y': False}):
    k = {'dao_cau': True, 'dao_pa': True, 'dao_y': True, **tat}
    check(f'/xem với {tat}: đúng lựa chọn gửi lên', [m['bang'] for m in api.post('/api/made/xem', json={**than, **k}).get_json()['ma']] == [m['bang'] for m in MD.lap(D, MA4, 7, **k)['ma']])
r = api.post('/api/made/xem', json={**than, 'ma': '101'})
check('/xem danh sách mã sai: 400, câu tiếng Việt', r.status_code == 400 and 'Cần từ 2 đến 8' in r.get_json()['error'])
check('/xem không có tài liệu: 400', api.post('/api/made/xem', json={}).status_code == 400)
r = api.post('/api/made/xuat', json={**than, 'word': True, 'dap_an': True}).get_json()
check('/xuat: thư mục con mới ở cả hai nơi lưu, đủ file', r.get('thu_muc') == 'Kiểm tra giữa kì - 4 mã đề' and r['saved_to'] == [os.path.join(x, r['thu_muc']) for x in LUU] and all(sorted(os.listdir(os.path.join(x, r['thu_muc']))) == sorted(r['tep']) and len(r['tep']) == 9 for x in LUU) and not r['tai'], r.get('error') or (r['thu_muc'], r['saved_to']))
dau = os.path.join(LUU[0], 'Kiểm tra giữa kì - 4 mã đề', 'ghi chú của Thầy.txt')
open(dau, 'w').close()
r = api.post('/api/made/xuat', json=than).get_json()
check('/xuat lần nữa: thêm " (1)", không đè thư mục cũ', r['thu_muc'] == 'Kiểm tra giữa kì - 4 mã đề (1)' and os.path.isfile(dau) and len(os.listdir(os.path.join(LUU[0], r['thu_muc']))) == 5)
check('dọn sạch thư mục tạm', not os.listdir(A.EXPORT_DIR), os.listdir(A.EXPORT_DIR))
r = api.post('/api/made/xuat', json={**than, 'word': False}).get_json()
check('bỏ hết Word, PDF: vẫn có bảng đáp án', r['tep'] == ['Bảng đáp án.xlsx'])
for k, duoi in (('pdf', '.pdf'), ('dap_an', ' - đáp án.docx')):
    r = api.post('/api/made/xuat', json={**than, 'word': False, k: True}).get_json()
    check(f'/xuat chỉ chọn {k}: đúng loại file ấy', r['tep'] == [f'Mã {m}{duoi}' for m in MA4] + ['Bảng đáp án.xlsx'] and sorted(os.listdir(os.path.join(LUU[0], r['thu_muc']))) == sorted(r['tep']), r)
r0 = r['khac']
r = api.post('/api/made/xuat', json={**than, 'hat_giong': 8, 'word': False}).get_json()
check('/xuat: cùng cách đảo thì không nhắc; cách đảo khác thì nêu tên các bộ xuất trước có đáp án khác', r0 == [] and 'Kiểm tra giữa kì - 4 mã đề' in r['khac'] and r['thu_muc'] not in r['khac'], (r0, r['khac']))
A.get_settings = lambda: {**ST, 'save_dir': os.path.join(TMP, 'khong co')}
r = api.post('/api/made/xuat', json={**than, 'document': {**than['document'], 'title': 'Đề: 1/2 "thử"?'}}).get_json()
t = api.get(r['tai'], buffered=True)
with zipfile.ZipFile(io.BytesIO(t.data)) as z:
    check('không ghi được thư mục nào: giao gói zip, tên không có kí tự cấm', not r['saved_to'] and t.status_code == 200 and sorted(z.namelist()) == sorted(r['tep']) and not re.search(r'[:/"?]', r['thu_muc']), (r, z.namelist()))
check('điểm tải chỉ trả gói mã đề, không ra ngoài thư mục xuất', all(api.get('/api/made/tai/' + x).status_code == 404 for x in ('..%5Cthu.db', '..%2Fthu.db', 'khac.zip', 'x mã đề.zip')))
that = MD.lap
MD.lap = lambda *a, **k: (_ for _ in ()).throw(OSError(13, 'từ chối', os.path.join(TMP, 'bi_mat.docx')))
nk = io.StringIO()
from contextlib import redirect_stderr
with redirect_stderr(nk):
    r = api.post('/api/made/xem', json=than)
MD.lap = that
check('lỗi lạ: báo chung, không lộ đường dẫn máy', r.status_code == 500 and TMP not in r.get_json()['error'] and 'bi_mat' not in r.get_json()['error'], r.get_json())
G2 = {'document': G.to_dict(), 'ma': '1, 2', 'hat_giong': 1, 'doi_so': True}
r = api.post('/api/made/xuat', json=G2)
check('/xuat có đổi số', r.status_code == 200 and r.get_json()['ma'][1]['doi_so'] == 5, r.get_json())

# bộ số giải lại với lời văn đổi bối cảnh, và Đề 2
from core import boi_canh as BC_
b_, r_ = None, None
for u_ in __import__('core.de_tuong_tu', fromlist=['x']).cac_muc(G):
    x_ = db.get_khuon(u_['bam_goc']) if u_['goc'] and not u_['goc'].get('nhom') else None
    if x_ and x_['trang_thai'] == 'dat' and RK.mo(x_['khuon']).so_bo() >= 8 and not RK.co_ds(RK.mo(x_['khuon'])):
        b_, r_ = u_['bam_goc'], x_
        break
kiem_cu = r_['kiem']
khop_ = lambda b, dot, n: RK.ghi_kiem(b, {str(c['nguon_goc']['hat_giong']): {'kq': 'khop', 'chu': '', 'model': 'm', 'khuon': c['nguon_goc']['khuon'], 'bo_so': c['nguon_goc']['bo_so']} for c in RK.sinh_dot(b, dot, 'goc')['cau'][:n]})  # noqa: E731
db.save_khuon(b_, r_['cau_goc'], r_['khuon'], 'dat', r_['ket_qua'], 'm', tra_loi=None)
khop_(b_, 0, 2)
db.save_khuon(BC_.khoa(b_), r_['cau_goc'], {**r_['khuon'], 'ten': 'lời văn khác'}, 'dat', {**r_['ket_qua'], 'khuon': RK.mo(r_['khuon']).bam}, 'm', tra_loi=None)
khop_(BC_.khoa(b_), 0, 4)
x_ = MD._bo_khop(b_, 6, 'goc')['bo']
bs_ = [json.dumps(y['bo_so'], sort_keys=True) for y in x_]
check('lấy thêm bộ số ở khuôn đổi bối cảnh: không trùng bộ đã có', len(x_) > 2 and len(set(bs_)) == len(bs_) and x_[-1]['bam'].endswith('~1'), (len(x_), len(set(bs_))))
db.save_khuon(BC_.khoa(b_), r_['cau_goc'], r_['khuon'], 'dat', {**r_['ket_qua'], 'khuon': 'khuôn cũ'}, 'm', tra_loi=None)
khop_(BC_.khoa(b_), 0, 4)
check('khuôn đổi số đã viết lại: lời văn dựa trên khuôn cũ không dùng nữa', len(MD._bo_khop(b_, 6, 'goc')['bo']) == 2)
db.save_khuon(b_, r_['cau_goc'], r_['khuon'], 'dat', r_['ket_qua'], 'm', tra_loi=None)
if kiem_cu:
    db.save_kiem(b_, kiem_cu)
g2_ = Document.from_dict(copy.deepcopy(G.to_dict()))
for s_ in g2_.sections:
    for q_ in s_.questions:
        q_.text, q_.nguon_goc = q_.text + ' (đề 2)', {'bam': 'x', 'hat_giong': '0.0', 'khuon': 'y'}
n_ = '; '.join(MD.lap(g2_, '1, 2', 1, doi_so=True)['nhac'])
check('chia mã từ Đề 2: bảo mở đề gốc, không bảo nhờ AI viết khuôn lại', 'Mở đề gốc rồi chia mã' in n_ and 'chưa có khuôn' not in n_ and 'phần I phần I' not in n_, n_)
d_ = Document(title='', sections=[Section(type='tra_loi_ngan', label='PHẦN I', questions=[Question(id='a', number=1, text='Tính chu kì.', correct_answer='3,13'), Question(id='b', number=2, text='Tính tần số.', correct_answer='')])])
t_ = tempfile.mkdtemp(dir=TMP)
MD.xuat(MD.lap(d_, '101, 102', 1), t_, {}, word=True, pdf=True, dap_an=True)
import pdfplumber as pp_
p1_ = pp_.open(os.path.join(t_, 'Mã 101.pdf')).pages[0].extract_text()
w_ = lambda f: '\n'.join(p.text for p in __import__('docx').Document(os.path.join(t_, f)).paragraphs)  # noqa: E731
check('đề không tên: PDF vẫn in mã đề; câu trả lời ngắn không có lời giải: bản đáp án in đáp án, bản học sinh thì không', 'Mã đề: 101' in p1_ and 'Đáp án: 3,13' in w_('Mã 101 - đáp án.docx') and '3,13' not in w_('Mã 101.docx') and w_('Mã 101 - đáp án.docx').count('Đáp án:') == 1, (p1_[:120], w_('Mã 101 - đáp án.docx')))

html, js, app_js = (open(os.path.join(APP, *p), encoding='utf-8').read() for p in (('templates', 'index.html'), ('static', 'ma_de.js'), ('static', 'app.js')))
o = html[html.index('id="made-modal"'):html.index('id="tach-modal"')]
check('giao diện: phần tử, hàm, biểu tượng ma_de.js cần đều có; không style=, không emoji', set(re.findall(r"'(md-[a-z-]+)'", js)) - {'md-tbl', 'md-cuon', 'md-kieu', 'md-xem'} <= set(re.findall(r'id="(md-[a-z-]+)"', o))
      and set(re.findall(r'on\w+="(?:closeRailMenu\(\);)?(md\w+)\(', html)) == {'mdMo'} | set(re.findall(r'on\w+="(md\w+)\(', o)) <= set(re.findall(r'function (md\w+)\(', js)) and html.index('/static/app.js"') < html.index('/static/ma_de.js"')
      and all(f'id="i-{x}"' in open(os.path.join(APP, 'static', 'icons.svg'), encoding='utf-8').read() for x in re.findall(r"ic\('([\w-]+)'\)", js) + re.findall(r'#i-([\w-]+)', o)) and 'style=' not in o and not re.search('[\U0001F000-\U0001FAFF\u2600-\u27BF]', o + js))
check('mọi hàm dùng nhờ của app.js còn đó', all(re.search(rf'function {f}\(|const {f}\b', app_js) for f in ('el', 'ic', 'escHtml', 'showToast', 'closeModal', 'closeRailMenu', 'ttGoi', 'tpUSD', 'tlAllQuestions')))
if shutil.which('node'):
    k = subprocess.run(['node', os.path.join(APP, 'test_data', 'ma_de_dom.js')], capture_output=True, encoding='utf-8', timeout=60)
    for ten, dk, them in json.loads(k.stdout or 'null') or [['chạy được ma_de.js', False, k.stderr]]:
        check('ma_de.js: ' + ten, dk, them)
else:
    print('  BỎ QUA phần chạy ma_de.js: máy không có node')

print('K. Đề giả ngẫu nhiên, soát bằng bộ soát riêng')
GIAI = ('=> Chọn {d}.', '→ **Chọn {d}**', 'Đáp án {d}', '{s} sai vì nhầm đơn vị, {t} cũng sai. Chọn {d}', 'Phương án {s} sai.\nTheo công thức, vật tại điểm A có $v_A = 2$.\n=> Đáp án: {d}', 'Vì A lớn hơn. Chọn {d}', '', '- A: có.\n- B: có.\n- C: có.\n- D: có.\nChọn {d}')


def de_gia(r):
    """→ (tài liệu, {mã câu: {'nhac': [mã câu được nhắc]}}). Mỗi câu có dấu ⟨mã⟩, mỗi phương án, mỗi ý có dấu riêng."""
    nhac, phan, k = {}, [], 0
    for i in range(r.randint(1, 4)):
        loai = r.choice(('trac_nghiem_lua_chon', 'trac_nghiem_lua_chon', 'dung_sai', 'tra_loi_ngan', 'khac', 'ly_thuyet'))
        cac, n, g = [], 0, ''
        for _ in range(r.randint(1, 14)):
            k += 1
            i_ = f'q{k}'
            nhac[i_] = []
            if r.random() < .08:
                cac.append(Question(id=i_, number=r.randint(1, 5), kind='vi_du', text=f'⟨{i_}⟩ ví dụ'))
                g = ''
                continue
            n += 1
            kieu = {'trac_nghiem_lua_chon': 'mcq', 'dung_sai': 'tf', 'tra_loi_ngan': 'short'}.get(loai) or r.choice(('mcq', 'tf', 'short'))
            de, truoc = f'⟨{i_}⟩ Một vật ở điểm A', [q for q in cac if q.kind != 'vi_du']
            x = r.random()
            if truoc and x < .12:
                t = r.choice(truoc)
                nhac[i_] = [t.id]
                de += f'. Dùng số liệu ở câu {t.number}'
            elif cac and cac[-1].kind != 'vi_du' and x < .16:
                de += '. Như câu trên'
            q = Question(id=i_, number=n, text=de, answer_lines=r.choice((None, 3)))
            if kieu == 'mcq':
                sai = r.random() < .08
                pa = [f'giá trị ⟨{i_}{c}⟩ m' for c in 'ABCD']
                if r.random() < .1:
                    pa[3] = r.choice(('Tất cả đều đúng', 'Cả ba phương án trên', 'Không có phương án nào đúng'))
                if r.random() < .08:
                    pa[2] = 'Cả A và B'
                d = r.choice('ABCD')
                a, b = r.sample([c for c in 'ABCD' if c != d], 2)
                q.options, q.ai_solution = [f'{c}. {t}' for c, t in zip('ABCD', pa)], r.choice(GIAI).format(d=d, s=a, t=b)
                q.correct_answer = r.choice((d, d, '')) if not sai else a
                if r.random() < .15:
                    q.option_images = [[Image(id=f'{i_}{c}', filename=f'{i_}{c}.png')] for c in 'ABCD']
            elif kieu == 'tf':
                q.sub_items = [f'{c}) mệnh đề ⟨{i_}{c}⟩ {r.choice(("", "", "", " khi đó"))}' for c in 'abcd']
                d = [r.choice('ĐS') for _ in 'abcd']
                q.correct_answer = r.choice((''.join(d), ''))
                q.ai_solution = r.choice(('\n', ', ')).join(f'{c}) {"Đúng" if v == "Đ" else "Sai"}' for c, v in zip('abcd', d))
            else:
                q.correct_answer = r.choice(('1,5', ''))
            if g and r.random() < .6 and cac and cac[-1].group_id == g:
                q.group_id = g
            elif r.random() < .1:
                q.group_id = g = f'g{k}'
            else:
                g = ''
            cac.append(q)
        for a in [q for q in cac if q.group_id]:
            nhom = [q for q in cac if q.group_id == a.group_id]
            if len(nhom) < 2:
                a.group_id = ''
            elif a is nhom[0]:
                a.shared_context = 'Sử dụng dữ liệu sau để trả lời ' + ' và '.join(f'câu {q.number}' for q in nhom) + f': ⟨chung {a.id}⟩'
                nhac[a.id] += [q.id for q in nhom]
        phan.append(Section(id=f's{i}', type=loai, label=f'PHẦN {i + 1}' if r.random() < .5 else '', is_theory=loai == 'ly_thuyet', questions=cac))
    d = Document(title='Đề giả', sections=phan)
    for e in M.collect(d):
        if r.random() < .5:
            e['q'].levels = {i: {'level': r.choice(('B', 'H', 'VD')), 'hash': e['hash']} for i in e['ids']}
    return d, nhac


def soat_rieng(d, moi, nhac, bang) -> list:
    """Soát lại từ đầu, chỉ dựa vào các dấu ⟨…⟩."""
    loi, dau = [], lambda s: re.findall(r'⟨(.+?)⟩', s)
    cu, sau = ({q.id: (i, j, q) for i, s in enumerate(x.sections) for j, q in enumerate(s.questions)} for x in (d, moi))
    if set(cu) != set(sau):
        return ['thiếu câu']
    for k, (i, j, q) in cu.items():
        i2, j2, p = sau[k]
        yen = q.kind == 'vi_du' or d.sections[i].is_theory
        if i != i2 or yen and (j != j2 or q.number != p.number) or dau(q.text) != dau(p.text) or q.answer_lines != p.answer_lines:
            loi.append(f'{k}: lạc chỗ hoặc lạc nội dung')
        # số câu nhắc tới
        so = [int(x) for x in re.findall(r'câu (\d+)', p.text + ' ' + p.shared_context)]
        if so != [sau[t][2].number for t in nhac[k]] or any(sau[t][0] != i for t in nhac[k]):
            loi.append(f'{k}: nhắc {so}, đáng lẽ {[sau[t][2].number for t in nhac[k]]}')
        if 'câu trên' in q.text and d.sections[i].questions[j - 1].id != moi.sections[i].questions[j2 - 1].id:
            loi.append(f'{k}: câu trên')
        if q.options:
            dung = {}
            for x in (q, p):
                c = x.correct_answer or (re.findall(r'(?:[Cc]họn|Đáp án:?) \**([A-D])', x.ai_solution) or [''])[-1]
                dung[x is p] = c and re.sub(r'^[A-D]\. ', '', x.options['ABCD'.index(c)])
            if dung[False] != dung[True]:
                loi.append(f'{k}: đáp án {dung}')
            ai = [re.sub(r'^[A-D]\. ', '', x.options['ABCD'.index(c[-1])]) if (c := re.findall(r'(?:[Cc]họn|Đáp án:?) \**([A-D])', x.ai_solution)) else '' for x in (q, p)]
            if ai[0] != ai[1]:
                loi.append(f'{k}: lời giải {ai}')
            for x in re.finditer(r'Phương án (\w) sai|(\w) sai vì nhầm đơn vị, (\w) cũng', p.ai_solution):
                y = re.search(r'Phương án (\w) sai|(\w) sai vì nhầm đơn vị, (\w) cũng', q.ai_solution)
                if [p.options['ABCD'.index(c)][3:] for c in x.groups() if c] != [q.options['ABCD'.index(c)][3:] for c in y.groups() if c]:
                    loi.append(f'{k}: phương án sai')
            if 'điểm A' in q.ai_solution and 'tại điểm A có $v_A = 2$' not in p.ai_solution or 'điểm A' not in p.text:
                loi.append(f'{k}: kí hiệu A')
            if [x[-1] for x in p.options if re.search('Tất cả|Cả ba|Không có', x)] and not re.search('Tất cả|Cả ba|Không có', p.options[3]):
                loi.append(f'{k}: phương án gộp không ở cuối')
            if any('Cả A và B' in x for x in q.options) and q.options != p.options:
                loi.append(f'{k}: đảo câu có Cả A và B')
            if q.option_images and any(h[0].filename != dau(o)[0] + '.png' for o, h in zip(p.options, p.option_images) if dau(o)):
                loi.append(f'{k}: hình phương án')
        if q.sub_items:
            for lay in (lambda x: x.correct_answer or '????', lambda x: ''.join(re.findall(r'[a-d]\) (Đ|S)', x.ai_solution))):
                a, b = ({dau(y)[0]: v for y, v in zip(x.sub_items, lay(x))} for x in (q, p))
                if a != b:
                    loi.append(f'{k}: ý {a} {b}')
        if q.group_id:
            nh = [[y.id for y in s.questions if y.group_id == q.group_id] for s in (d.sections[i], moi.sections[i])]
            vt = [sau[y][1] for y in nh[1]]
            if nh[0] != nh[1] or vt != list(range(vt[0], vt[0] + len(vt))):
                loi.append(f'{k}: câu ghép')
    if any(b['dap_an'] == '' for b in bang):
        loi.append('bảng có ô trống')
    return loi


bat, hong, dai, dem, lien, xa, chuoi, nhac_7 = time.time(), [], 0, 0, 0, 0, 0, 0
for h in range(200):
    d, nhac = de_gia(random.Random(h))
    if not any(AZ._section_kind(s) and any(q.kind != 'vi_du' for q in s.questions) for s in d.sections):
        continue
    for hg in range(2):
        try:
            x = MD.lap(d, MA4[:2 + h % 3], f'{h}-{hg}', dao_y=h % 2 == 0)
        except Exception as e:  # noqa: BLE001
            hong.append((h, hg, repr(e)))
            continue
        co_nhac = ' '.join(x['nhac'])
        for m in x['ma']:
            dem += 1
            hong += [(h, m['ma'], y) for y in soat_rieng(d, Document.from_dict(m['document']), nhac, m['bang'])[:2]]
            for p in x['phan']:
                chu = ''.join(b['dap_an'][:1] if b['loai'] == 'mcq' else '.' for b in m['bang'] if b['phan'] == p['phan'])
                if re.search(r'([A-D])\1\1\1', chu):
                    lien += 1
                    nhac_7 += 'câu liền cùng chữ' not in co_nhac
        for a in range(len(x['ma'])):
            for b in range(a):
                u, v = x['ma'][a]['bang'], x['ma'][b]['bang']
                if [y['dap_an'] for y in u] == [y['dap_an'] for y in v]:
                    chuoi += 1
                    nhac_7 += 'cùng chuỗi đáp án' not in co_nhac and 'giống hệt' not in co_nhac
check(f'{dem} mã từ 200 đề × 2 hạt giống: không mã nào lệch đề gốc ({time.time() - bat:.0f} s)', dem > 800 and not hong, (len(hong), hong[:6]))
check(f'chỗ nào không rải được (liền quá ba câu: {lien}, trùng chuỗi đáp án: {chuoi}) đều có lời nhắc', not nhac_7, nhac_7)
# đề 28 câu trắc nghiệm bình thường: phải rải được thật, không được viện lí do
dd = Document(title='x', sections=[Section(id='s', type='trac_nghiem_lua_chon', label='PHẦN I', questions=[Q(f'q{k}', k, f'Câu hỏi số {k}', ('w', 'x', 'y', 'z'), 'A', 'Chọn A') for k in range(1, 29)])])
bat = time.time()
x = MD.lap(dd, [str(k) for k in range(8)], 1)
bat = time.time() - bat
chu = [''.join(b['dap_an'] for b in m['bang']) for m in x['ma']]
goc = [[b['goc'] for b in m['bang']] for m in x['ma']]
check(f'28 câu, tám mã, đề gốc toàn đáp án A: mỗi chữ đúng 7 câu, không quá ba câu liền, hai mã trùng ≤ 40 %, không lời nhắc nào ({bat:.1f} s)', all([c.count(y) for y in 'ABCD'] == [7] * 4 and not re.search(r'(.)\1\1\1', c) for c in chu) and len(set(chu)) == 8
      and all(sum(p == q for p, q in zip(goc[a], goc[b])) <= 11 for a in range(8) for b in range(a)) and not x['nhac'] and bat < 5, (chu, x['nhac']))

print('L. kiem_ma bắt được đề dựng hỏng')
G0 = MD._ban_goc(D)
S0 = MD.lap(D, '1, 2', 7, dao_y=True)['ma'][0]['document']
check('bản lành: qua', not loi_cua(MD.kiem_ma, G0, Document.from_dict(copy.deepcopy(S0))))


def hoan(q):
    q.options[0], q.options[1] = 'A. ' + q.options[1][3:], 'B. ' + q.options[0][3:]


def doi_cho(s, a, b):
    s.questions[a], s.questions[b] = s.questions[b], s.questions[a]
    s.questions[a].number, s.questions[b].number = s.questions[b].number, s.questions[a].number


PHA = (
    ('mất một câu', lambda d: d.sections[1].questions.pop()),
    ('một câu bị lặp thay chỗ câu khác', lambda d: d.sections[1].questions.__setitem__(0, copy.deepcopy(d.sections[1].questions[1]))),
    ('sửa một chữ trong đề', lambda d: setattr(cau(d, 'n1'), 'text', cau(d, 'n1').text.replace('Chu kì', 'Tần số'))),
    ('đảo hai phương án mà quên đổi đáp án', lambda d: hoan(next(q for q in d.sections[1].questions if q.id[0] == 'n' and q.correct_answer in 'AB'))),
    ('đổi đáp án mà quên lời giải', lambda d: setattr(cau(d, 'n0'), 'ai_solution', '=> Chọn ' + ('A' if cau(d, 'n0').correct_answer != 'A' else 'B'))),
    ('đổi nhầm chữ là kí hiệu', lambda d: setattr(cau(d, 'm1'), 'ai_solution', cau(d, 'm1').ai_solution.replace('biên độ A', 'biên độ B' if cau(d, 'm1').options[1][3:] != '5 cm.' else 'biên độ C'))),
    ('hình phương án không đi theo', lambda d: cau(d, 'm3').option_images.reverse()),
    ('Đ/S không đi theo ý', lambda d: cau(d, 't1').sub_items.__setitem__(slice(0, 2), ['a) ' + cau(d, 't1').sub_items[1][3:], 'b) ' + cau(d, 't1').sub_items[0][3:]]) if cau(d, 't1').correct_answer[0] != cau(d, 't1').correct_answer[1] else setattr(cau(d, 't1'), 'correct_answer', 'ĐĐĐĐ')),
    ('dời ví dụ', lambda d: doi_cho(d.sections[1], 5, 6)),
    ('tách câu ghép', lambda d: doi_cho(d.sections[1], next(j for j, q in enumerate(d.sections[1].questions) if q.id == 'g1'), next(j for j, q in enumerate(d.sections[1].questions) if q.id == 'n4'))),
    ('câu dẫn giữ số cũ', lambda d: setattr(cau(d, 'g1'), 'shared_context', cau(d, 'g1').shared_context.replace(f'Câu {cau(d, "g1").number} ', f'Câu {cau(d, "n2").number} '))),
    ('hình của lời giải bị đổi', lambda d: setattr(cau(d, 'n0'), 'solution_images', [HINH[0]])),
    ('mất hình dùng chung của câu ghép', lambda d: setattr(cau(d, 'g1'), 'shared_images', [])),
    ('mất mức độ đã duyệt', None))
for ten, pha in PHA:
    g, d = G0, Document.from_dict(copy.deepcopy(S0))
    if pha:
        pha(d)
    else:
        g = MD._ban_goc(E)
        d = Document.from_dict(MD.lap(E, '1, 2', 7)['ma'][0]['document'])
        cau(d, 'm1').levels['chung']['hash'] = 'x'
    x = loi_cua(MD.kiem_ma, g, d)
    check(f'{ten} → không giao', bool(x), x)



def hai_ma(cac):
    d = MD._ban_goc(Document(title='x', sections=[Section(id='s', type='trac_nghiem_lua_chon', label='PHẦN I', questions=cac)]))
    return d, copy.deepcopy(d)


for ten, a, b in (('câu dùng "dữ kiện trên" bị tách', LO_XO, 'Với dữ kiện trên, cơ năng là'), ('câu dùng "con lắc trên" bị tách', LO_XO, 'Con lắc trên có tần số'), ('"cho hai câu kế tiếp" mà câu sau bị dời', 'Dùng cho hai câu kế tiếp: k = 100 N/m. Chu kì là', 'Cơ năng là')):
    g, d = hai_ma([Q('a', 1, a, '1234', 'A'), Q('b', 2, b, '1234', 'A'), Q('c', 3, 'Câu lẻ', '1234', 'A')])
    x = loi_cua(MD.kiem_ma, g, d)
    doi_cho(d.sections[0], 1, 2)
    check(f'{ten} → không giao', not x and bool(loi_cua(MD.kiem_ma, g, d)), x)
for giai in ('T = 2 s, gần B nhất.\n=> Chọn B', '$T = 2 \\Rightarrow B$\nChọn B', 'Kết quả ở B.\nChọn B', 'Phương án C sai. Chọn B'):
    g, d = hai_ma([Q('a', 1, 'Chu kì là', ('1 s', '2 s', '3 s', '4 s'), 'B', giai)])
    q = d.sections[0].questions[0]
    q.options, q.correct_answer, q.ai_solution = ['A. 2 s', 'B. 1 s', 'C. 4 s', 'D. 3 s'], 'A', giai[:-1] + 'A'
    x = loi_cua(MD.kiem_ma, g, d)
    q.ai_solution = giai[:-1].replace('án C', 'án D') + 'A'
    check(f'đảo phương án mà trong lời giải còn chữ cũ → không giao: {giai!r}', bool(x) and ('C sai' not in giai or not loi_cua(MD.kiem_ma, g, d)), x)

shutil.rmtree(TMP, ignore_errors=True)
print(f'\n{ok}/{ok + fail} đạt')
sys.stdout.flush()
os._exit(1 if fail else 0)
