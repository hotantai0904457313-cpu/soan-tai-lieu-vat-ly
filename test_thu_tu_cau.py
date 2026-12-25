# -*- coding: utf-8 -*-
"""Giữ nguyên THỨ TỰ câu của file gốc + bảng Đúng-Sai thành văn bản thuần (14/11/2026).

Ca thật: "Sóng điện từ" (PDF 10 trang) — trang 3 có 2 "Câu 03" khác nhau (mất 1 câu),
trang 7 "… 57, 42, 58" (AI bỏ sót 58, bù theo số → 58 nhảy lên trước 42), đuôi bảng Đ/S
Câu 4 vắt sang trang 2 bị cắt thành ẢNH.
Chạy: python test_thu_tu_cau.py
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

from core.importer import (_merge_vision_sections, _fill_missing_from_regex,
                           _fill_missing_cau, ds_table_to_subitems, plain_ds_tables)
from core.document_model import Document, Section, Question

OK = FAIL = 0


def check(name, cond, extra=''):
    global OK, FAIL
    if cond:
        OK += 1
        print(f'  ĐẠT  {name}')
    else:
        FAIL += 1
        print(f'  TRƯỢT {name} {extra}')


def Q(n, text, opts=None, subs=None):
    return {'number': n, 'text': text, 'options': opts or [], 'sub_items': subs or []}


def nums(secs):
    return [str(q['number']) for s in secs for q in s['questions']]


print('— Hai câu khác nhau cùng số —')
a = Q(3, '(SBT CTST) Sóng điện từ khi truyền từ không khí vào nước thì',
      ['A. tốc độ truyền sóng và bước sóng đều giảm.', 'B. tốc độ tăng, bước sóng giảm.'])
b = Q(3, 'Phát biểu nào sau đây về tính chất của sóng điện từ là không đúng?',
      ['A. Sóng điện từ truyền được trong chân không.', 'B. Sóng điện từ mang năng lượng.'])
m = _merge_vision_sections([[{'type': 'trac_nghiem_lua_chon', 'label': '',
                              'questions': [Q(2, 'Câu hai về sóng điện từ khá dài'), a, b,
                                            Q(4, 'Câu bốn về sóng điện từ khá dài')]}]],
                           dedupe='last')
check('dedupe=last giữ cả 2 "Câu 3" đúng thứ tự', nums(m) == ['2', '3', '3', '4'], nums(m))
check('… nội dung đúng thứ tự', m[0]['questions'][1]['text'].startswith('(SBT')
      and m[0]['questions'][2]['text'].startswith('Phát biểu'))
m = _merge_vision_sections([[{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': [a]}],
                            [{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': [b]}]],
                           dedupe='any')
check('dedupe=any (dải trang) giữ cả 2 "Câu 3"', nums(m) == ['3', '3'], nums(m))

print('— Câu vắt trang đọc 2 lần vẫn gộp —')
full = Q(5, 'Một sóng điện từ truyền theo phương thẳng đứng, chiều từ dưới lên',
         ['A. hướng Đông.', 'B. hướng Tây.', 'C. hướng Nam.', 'D. hướng Bắc.'])
tail = Q(5, 'thì vectơ cảm ứng từ hướng về', ['C. hướng Nam.', 'D. hướng Bắc.'])
m = _merge_vision_sections([[{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': [full]}],
                            [{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': [tail]}]],
                           dedupe='last')
check('đuôi câu (chung phương án) gộp vào câu đầy đủ', nums(m) == ['5'], nums(m))
check('… giữ bản đầy đủ', len(m[0]['questions'][0]['options']) == 4)
pre = Q(7, 'Theo thứ tự tăng dần về tần số của các sóng vô tuyến, sắp xếp nào sau đây')
pre2 = Q(7, 'Theo thứ tự tăng dần về tần số của các sóng vô tuyến, sắp xếp nào sau đây đúng?',
         ['A. sóng dài, sóng trung', 'B. sóng ngắn, sóng dài'])
m = _merge_vision_sections([[{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': [pre]}],
                            [{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': [pre2]}]],
                           dedupe='any')
check('dải cắt cụt (cùng đầu đề) gộp, giữ bản dài', nums(m) == ['7']
      and len(m[0]['questions'][0]['options']) == 2, nums(m))
frag = Q(9, '', ['A. 10 m', 'B. 20 m'])
m = _merge_vision_sections([[{'type': 'tu_luan', 'label': '',
                              'questions': [Q(9, 'Bài chín có đề dài đủ để so sánh nội dung'),
                                            Q(9, 'x')]}]], dedupe='last')
check('mẩu cụt gần như rỗng gộp vào câu trước cùng số', nums(m) == ['9'], nums(m))

print('— Bù câu từ lớp chữ: theo VỊ TRÍ thật trong file —')
reg = [{'type': 'khac', 'label': '', 'questions': [
    Q(56, 'Để tìm vết nứt trên bề mặt vật liệu người ta ứng dụng'),
    Q(57, 'Tìm phát biểu sai về tia hồng ngoại.'),
    Q(42, 'Ngày nay tiền giả được làm rất tinh vi và khó có thể dùng mắt thường'),
    Q(58, 'Phát biểu nào sau đây là đúng về tia hồng ngoại?')]}]
page = [{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': [
    Q(56, 'Để tìm vết nứt trên bề mặt vật liệu người ta ứng dụng'),
    Q(57, 'Tìm phát biểu sai về tia hồng ngoại.'),
    Q(42, 'Ngày nay tiền giả được làm rất tinh vi và khó có thể dùng mắt thường')]}]
added = _fill_missing_from_regex(page, reg)
check('Câu 58 bù vào SAU Câu 42 (không nhảy lên sau 57)', nums(page) == ['56', '57', '42', '58'],
      nums(page))
page = [{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': [
    Q(56, 'Để tìm vết nứt trên bề mặt vật liệu người ta ứng dụng'),
    Q(57, 'Tìm phát biểu sai về tia hồng ngoại.'),
    Q(58, 'Phát biểu nào sau đây là đúng về tia hồng ngoại?')]}]
_fill_missing_from_regex(page, reg)
check('Câu 42 bù vào GIỮA 57 và 58 (không lên đầu trang)', nums(page) == ['56', '57', '42', '58'],
      nums(page))
page = [{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': [
    Q(57, 'Tìm phát biểu sai về tia hồng ngoại.')]}]
_fill_missing_from_regex(page, reg)
check('bù nhiều câu liền nhau vẫn đúng thứ tự file', nums(page) == ['56', '57', '42', '58'],
      nums(page))
reg2 = [{'type': 'khac', 'label': '', 'questions': [
    Q(66, 'Tìm phát biểu đúng về tia hồng ngoại.'),
    Q(51, 'Tìm phát biểu sai về tia tử ngoại ở đây?'),
    Q(67, 'Một sóng ánh sáng có bước sóng lambda và tốc độ v')]}]
page = [{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': [
    Q(66, 'Tìm phát biểu đúng về tia hồng ngoại.'),
    Q(67, 'Một sóng ánh sáng có bước sóng lambda và tốc độ v')]}]
_fill_missing_cau(page, reg2, {66, 51, 67})
check('_fill_missing_cau: Câu 51 chèn giữa 66 và 67', nums(page) == ['66', '51', '67'], nums(page))
page = [{'type': 'trac_nghiem_lua_chon', 'label': '', 'questions': [
    Q(1, 'Câu một của đề có đủ chữ để so sánh'), Q(3, 'Câu ba của đề có đủ chữ để so sánh')]}]
_fill_missing_from_regex(page, [{'type': 'khac', 'label': '', 'questions': [
    Q(2, 'Câu hai ở lớp chữ có đủ chữ để chèn')]}])
check('không có láng giềng → vẫn theo số như cũ', nums(page) == ['1', '2', '3'], nums(page))

print('— Bảng Đúng-Sai → văn bản thuần —')
q = Question(number=4, text='Trong các phát biểu sau, phát biểu nào đúng (Đ), sai (S)?\n'
             '| Phát biểu | Đ | S |\n|---|---|---|\n'
             '| a) Đổi đơn vị 850 MHz = 850.10^6 Hz | | |\n'
             '| b) Bước sóng ứng với 850 MHz là 0,35 km | | |\n'
             '| c) Bước sóng ứng với 2600 MHz là 0,12 km | | |\n'
             '| d) Mắt không nhìn thấy các sóng này | | |')
ch = ds_table_to_subitems(q, True)
check('bảng Đ/S → 4 ý a)–d)', ch and len(q.sub_items) == 4 and q.sub_items[0].startswith('a) Đổi'),
      q.sub_items)
check('… đề không còn ký tự bảng', '|' not in q.text and q.text.endswith('sai (S)?'), repr(q.text))
q = Question(number=7, text='Hãy nghiên cứu bảng bên về tần số các miền bức xạ.\n'
             '| Miền bức xạ | Tần số (Hz) |\n|---|---|\n| Sóng vô tuyến | 10^4 đến 3.10^12 |\n'
             '| Tia X | 3.10^16 đến 3.10^19 |\n'
             '| a) Miền bức xạ nào có khoảng bước sóng hẹp nhất là tia gamma | |\n'
             '| b) Bước sóng của ánh sáng đỏ có giá trị 8.10^-4 mm | |')
ds_table_to_subitems(q, True)
check('bảng số liệu + nhận định: GIỮ bảng số liệu', '| Sóng vô tuyến |' in q.text
      and '| Miền bức xạ |' in q.text and '|---|' in q.text, repr(q.text))
check('… nhận định thành ý thuần', [s[:2] for s in q.sub_items] == ['a)', 'b)']
      and 'a) Miền' not in q.text, q.sub_items)
q = Question(number=1, text='Bảng số liệu:\n| t (s) | 0 | 1 |\n|---|---|---|\n| x (cm) | 0 | 5 |')
check('bảng số liệu thường không đụng', not ds_table_to_subitems(q, False) and '| x (cm)' in q.text)
q = Question(number=2, text='Câu hỏi\n| a) Nhận định đã có sẵn ở ý | |',
             sub_items=['a) Nhận định đã có sẵn ở ý', 'b) Ý hai'])
ds_table_to_subitems(q, True)
check('không nhân đôi ý đã có', len(q.sub_items) == 2 and '|' not in q.text, (q.sub_items, q.text))
d = Document()
d.sections = [Section(type='dung_sai', label='Đúng sai', questions=[Question(
    number=1, text='Đề\n| a) Một nhận định đủ dài | Đ | S |\n| b) Hai nhận định đủ dài | | |')])]
check('plain_ds_tables chạy trên cả tài liệu', plain_ds_tables(d) == 1
      and len(d.sections[0].questions[0].sub_items) == 2)

print('— Mẩu bảng Đ/S vắt trang không cắt thành hình —')
try:
    import fitz
    from core.figure_rules import looks_like_ds_region
    pdf = fitz.open()
    pg = pdf.new_page()
    r = fitz.Rect(60, 60, 540, 110)
    pg.draw_rect(r, color=(0, 0, 0), width=0.8)
    pg.draw_line((480, 60), (480, 110), color=(0, 0, 0), width=0.8)
    pg.insert_text((66, 80), 'd) Mat chung ta khong the nhin thay cac song nay vi chung', fontsize=11)
    pg.insert_text((66, 98), 'khong nam trong dai anh sang nhin thay.', fontsize=11)
    check('1 dòng nhận định dài trong khung → bảng Đ/S', looks_like_ds_region(pg, r))
    pg2 = pdf.new_page()
    r2 = fitz.Rect(60, 60, 300, 260)
    pg2.draw_circle((180, 150), 60)
    pg2.insert_text((100, 250), 'a)', fontsize=11)
    pg2.insert_text((200, 250), 'b)', fontsize=11)
    check('hình có nhãn con "a)" "b)" ngắn vẫn là hình', not looks_like_ds_region(pg2, r2))
except Exception as e:
    check('figure_rules', False, repr(e))

print(f'\nKẾT QUẢ: {OK}/{OK + FAIL} ĐẠT')
sys.exit(1 if FAIL else 0)
