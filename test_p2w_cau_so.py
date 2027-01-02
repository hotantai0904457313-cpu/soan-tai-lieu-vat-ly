"""Test offline PDF→Word (đề T0206 08/11/2026): tiêu đề "A. LÝ THUYẾT" ≠ phương án,
câu số trần "8." → "Câu 8.", câu dẫn vắt trang, nhãn trục OCR trong ảnh, phông lỗi.
Không gọi AI / ODL. Chạy: python test_p2w_cau_so.py"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

import fitz
from core import pdf_to_word as P

ok = fail = 0


def check(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1
    else:
        fail += 1
        print(f'  ✗ {name} {extra}')


# ── Tiêu đề in hoa ──────────────────────────────────────────────────
t = P._protect_caps_headings('B. BÀI TẬP TÍNH TOÁN\n\nI. Trắc nghiệm')
check('"B. BÀI TẬP TÍNH TOÁN" → tiêu đề', t.startswith('**B. BÀI TẬP TÍNH TOÁN**'), repr(t))
t = P._protect_caps_headings('**A.** LÝ THUYẾT')
check('"**A.** LÝ THUYẾT" → tiêu đề', t == '**A. LÝ THUYẾT**', repr(t))
t = P._protect_caps_headings('**A.** ĐẲNG NHIỆT.\n**B.** ĐẲNG ÁP.')
check('phương án in hoa có B. theo sau giữ nguyên', t.startswith('**A.** ĐẲNG'), repr(t))
check('phương án 1 từ giữ nguyên', P._protect_caps_headings('A. CO2') == 'A. CO2')
check('phương án chữ thường giữ nguyên', P._protect_caps_headings('A. Đẳng nhiệt.') == 'A. Đẳng nhiệt.')
md = Path(tempfile.mkdtemp()) / 'a.md'
md.write_text('**Câu 16.** Một khí.\n\nd) Trạng thái.\n\nB. BÀI TẬP TÍNH TOÁN\n\n'
              'I. Trắc nghiệm\n\n**Câu 17.** Bình A. 1 J. B. 2 J. C. 3 J. D. 4 J.\n', encoding='utf-8')
P._apply_bold_formatting(md)
out = md.read_text(encoding='utf-8')
check('in đậm: tiêu đề không thành "**B.** BÀI TẬP"', '**B. BÀI TẬP TÍNH TOÁN**' in out
      and '**B.** BÀI' not in out, out)
check('in đậm: phương án thật vẫn tách', '**A.** 1 J.' in out and '**D.** 4 J.' in out)

# ── Số câu trần ────────────────────────────────────────────────────
t = P._promote_bare_numbers('**Câu 7.** x\n\n8. Một lượng khí lí tưởng có trạng thái\n\n'
                            '9. Cho 3 giản đồ mô tả chu trình biến đổi\n\n**Câu 10.** y')
check('liền dãy với Câu 7 / Câu 10 → Câu 8, Câu 9',
      '**Câu 8.** Một lượng' in t and '**Câu 9.** Cho 3' in t, t)
t = P._promote_bare_numbers('1. Đồ thị đường đẳng nhiệt và đẳng áp\n\n2. Đồ thị đường đẳng tích ok\n\n'
                            'VÍ DỤ 1: x')
check('mục lý thuyết "1. …" không thành câu', 'Câu' not in t, t)
t = P._promote_bare_numbers('3. Một vật rơi tự do từ độ cao h\nA. 1 s\nB. 2 s\nC. 3 s\nD. 4 s')
check('số trần có phương án ngay sau → câu', t.startswith('**Câu 3.**'), t)
t = P._promote_bare_numbers('- 29. Tính thể tích của khối khí ở trạng thái (1)  Đáp số: ………')
check('"- 29. … Đáp số:" → Câu 29', t.startswith('**Câu 29.**'), t)
t = P._promote_bare_numbers('27. Nhiệt độ của khối khí ở trạng thái (1)\nĐáp số: ………')
check('câu trả lời ngắn có "Đáp số:" → câu', t.startswith('**Câu 27.**'), t)
t = P._promote_bare_numbers('5. $x = 2$ là nghiệm của phương trình bậc hai')
check('dòng mở đầu bằng công thức không nâng', 'Câu' not in t)

t = P._promote_bare_numbers('**Câu 28.** x\n- 29. Tính thể tích ở trạng thái (1)  Đáp số: …\n'
                            '30. Biết lượng khí thực hiện chu trình là 2 mol  Đáp số: …')
check('câu nâng số mở đoạn mới (không dính câu trước)',
      '\n\n**Câu 29.**' in t and '\n\n**Câu 30.**' in t, repr(t))

# ── Câu dẫn vắt trang ──────────────────────────────────────────────
t = P._join_dangling_stems('Sử dụng các thông tin sau cho Câu 27 và\n\n![](figures/a.png)\n\n'
                           '<!-- p2w:page=6 -->\n**Câu 28:** Đồ thị ở hình bên mô tả\n\n'
                           '27. Nhiệt độ của khối khí ở trạng thái (1)\nĐáp số: ………')
check('nối "…Câu 27 và" + "**Câu 28:** …"',
      'cho Câu 27 và Câu 28: Đồ thị ở hình bên mô tả' in t and '**Câu 28:**' not in t, t)
check('hình giữa câu dẫn giữ nguyên', '![](figures/a.png)' in t)
t2 = P._promote_bare_numbers(t)
check('sau khi nối, "27." thành Câu 27', '**Câu 27.** Nhiệt độ của khối khí' in t2, t2)
t = P._join_dangling_stems('Một vật chuyển động cho câu 3 và\n\n**Câu 4.** Một vật khác')
check('không phải câu dẫn ("Sử dụng/Dùng/dữ liệu") → không nối', '**Câu 4.**' in t)

# ── Nhãn trục OCR ──────────────────────────────────────────────────
tmp = Path(tempfile.mkdtemp())
pdf = tmp / 'a.pdf'
d = fitz.open()
pg = d.new_page()
pg.insert_text((72, 100), 'Câu 8. Một lượng khí lí tưởng có trạng thái biến đổi theo đồ thị')
pg.insert_text((72, 120), 'A. Giai đoạn từ (1) sang (2) là dãn đẳng áp')
pg.insert_text((72, 140), 'Đáp số: ………')
pg.insert_text((72, 160), 'Pa là đơn vị áp suất')
d.save(str(pdf))
d.close()
md_in = ('**Câu 8.** Một lượng khí lí tưởng có trạng thái biến đổi theo đồ thị\n'
         '![](figures/p1_det1.png)\np(atm)\n(3)\n8 V(lit)\nGián dô 3\np(Pa)\nV\n'
         '**A.** Giai đoạn từ (1) sang (2) là dãn đẳng áp\nĐáp số: ………\n')
out = P._drop_ocr_label_lines(md_in, pdf)
out_lines = [x.strip() for x in out.split('\n')]
for lab in ['p(atm)', '(3)', '8 V(lit)', 'Gián dô 3', 'p(Pa)', 'V']:
    check(f'bỏ nhãn OCR {lab!r}', lab not in out_lines, out)
for keep in ['**Câu 8.**', '![](figures/p1_det1.png)', '**A.** Giai đoạn', 'Đáp số: ………']:
    check(f'giữ {keep!r}', keep in out, out)

# ── Phông lỗi → trang phức tạp ────────────────────────────────────
broken = 'Tư  (4) vẽ (1): giãn nờ  đẳ ng nhiẽ t. Từ (1) đế n (2): làm lẳ nh đẳ ng áp'
check('nhận phông lỗi', len(P._BROKEN_FONT_RE.findall(broken)) >= 3,
      P._BROKEN_FONT_RE.findall(broken))
normal = ('Một khối khí lí tưởng đẳng nhiệt, đẳng áp, đẳng tích. Nhận xét nào sau đây đúng? '
          'Chọn đáp án đúng nhất. Áp suất tăng, nhiệt độ giảm, chính xác.')
check('chữ thường không bị coi là phông lỗi', len(P._BROKEN_FONT_RE.findall(normal)) == 0,
      P._BROKEN_FONT_RE.findall(normal))
pdf2 = tmp / 'b.pdf'
d = fitz.open()
pg = d.new_page()
font = fitz.Font('tiro')
tw = fitz.TextWriter(pg.rect)
y = 80
for ln in [broken, broken, 'Câu 11. Một chất khí lí tưởng được biến đổi theo các quá trình sau:']:
    try:
        tw.append((50, y), ln, font=fitz.Font(fontfile='C:/Windows/Fonts/times.ttf'), fontsize=11)
    except Exception:
        tw.append((50, y), ln, font=font, fontsize=11)
    y += 20
tw.write_text(pg)
d.save(str(pdf2))
d.close()
check('trang phông lỗi → đi Gemini', 0 in P._classify_pages(pdf2, [0]))

# ── Hình: mốc số trần, dải tiêu đề, chữ chìm xoay ─────────────────
from core import pdf_word_figures as PW
from core.figure_rules import is_title_banner
rows = [{'text': t} for t in ['B. BÀI TẬP TÍNH TOÁN', '17. Một bình chứa 1 mol khí Neon',
                              '18. Một khối khí lí tưởng thực hiện', '(1) được thể hiện như đồ thị',
                              '19. Một lượng khí xác định được']]
check('mốc số trần: bỏ "(1) được…", giữ 17–19', PW._bare_number_anchors(rows) == {1, 2, 4},
      PW._bare_number_anchors(rows))
check('mốc số trần: < 2 dòng → không dùng',
      PW._bare_number_anchors([{'text': '1. Đồ thị đường đẳng nhiệt'}]) == set())
pat = PW._qnum_pat('10')
check('tìm số câu: "**Câu 10.**", "10. …", "- 10. …"',
      all(pat.match(t) for t in ['**Câu 10.** Cho', '10. Cho 3', '- 10. Tính', r'10\. Cho']))
check('tìm số câu: không nhầm 100 / 10 m/s', not any(pat.match(t) for t in ['100. x', '10 m/s là']))

pdf3 = tmp / 'c.pdf'
d = fitz.open()
pg = d.new_page()
tw = fitz.TextWriter(pg.rect)
times = fitz.Font(fontfile='C:/Windows/Fonts/times.ttf') if os.path.exists('C:/Windows/Fonts/times.ttf') else fitz.Font('tiro')
tw.append((150, 130), 'ĐỒ THỊ KHÍ LÍ TƯỞNG CƠ BẢN - BT', font=times, fontsize=16)
tw.append((60, 300), 'Câu 1. Một khối khí xác định có thể biến đổi trạng thái', font=times, fontsize=11)
tw.write_text(pg)
pg.draw_rect(fitz.Rect(60, 90, 540, 170), color=(0, 0.5, 0), width=2)
# chữ chìm xoay chéo
pg.insert_text((300, 700), 'TAILIEUONTHI.NET', fontsize=30, rotate=90)
d.save(str(pdf3))
d.close()
d = fitz.open(str(pdf3))
check('dải tiêu đề chữ IN HOA → không phải hình', is_title_banner(d[0], fitz.Rect(60, 90, 540, 170)))
check('vùng có câu chữ thường → không phải dải tiêu đề',
      not is_title_banner(d[0], fitz.Rect(55, 280, 540, 320)))
lines = PW._page_lines(d[0])
check('chữ chìm xoay không tính là dòng chữ', not any('TAILIEU' in l['text'] for l in lines),
      [l['text'] for l in lines])
d.close()

# ── 26/11/2026: Đúng-Sai KHÔNG ra bảng · công thức ảnh / chỉ số nhỏ → Gemini ──────────
from core.pdf_to_word import (plain_ds_md_tables, _BULLET_AFTER_TEXT_RE,
                              _count_script_spans, _count_inline_formula_images,
                              _classify_pages)
ds_md = ('**Câu 5.** Một xe tắt máy.\n'
         '| Phát biểu | Đ | S |\n|---|---|---|\n'
         '| a) Gia tốc của xe ngược chiều chuyển động. | | |\n'
         '| b) Gia tốc có độ lớn $3\\mathrm{m/s}^2$. | Đ | |\n'
         '| | | |\n'
         '**Câu 6.** Bảng số liệu:\n'
         '| t (s) | 0 | 1 | 2 |\n|---|---|---|---|\n| v (m/s) | 0 | 2 | 4 |\n')
o = plain_ds_md_tables(ds_md)
check('bảng Đ/S → không còn dòng bảng ở câu Đ/S',
      '| Phát biểu' not in o and '| a)' not in o and '| b)' not in o, o)
check('bảng Đ/S → mỗi ý 1 dòng chữ thuần',
      '\na) Gia tốc của xe ngược chiều chuyển động.\n' in o
      and '\nb) Gia tốc có độ lớn $3\\mathrm{m/s}^2$.\n' in o, o)
check('bảng số liệu thật giữ nguyên', '| t (s) | 0 | 1 | 2 |' in o and '| v (m/s) | 0 | 2 | 4 |' in o, o)
check('chạy lần 2 ra y hệt', plain_ds_md_tables(o) == o)
o2 = plain_ds_md_tables('| | Nội dung | Đúng | Sai |\n|--|--|--|--|\n| a) | Vật rơi tự do. | ☐ | ☐ |\n'
                        '| b) | Vật đứng yên. | | |\n')
check('nhãn ý ở cột riêng được nối với nội dung',
      'a) Vật rơi tự do.' in o2 and 'b) Vật đứng yên.' in o2 and '|' not in o2, o2)
o3 = _BULLET_AFTER_TEXT_RE.sub(r'\1\n\n', '**1. Sự rơi tự do**\n- Ý một.\n- Ý hai.\n  + ý con\n')
check('gạch đầu dòng dưới tiêu đề được tách đoạn', '**1. Sự rơi tự do**\n\n- Ý một.\n- Ý hai.' in o3, o3)
o4 = P._promote_bare_numbers('**1. Sự rơi tự do**\n\n**a) Định nghĩa**\n\n**2. Đặc điểm**\n\n**a) Phương**\n')
check('tiêu đề mục in đậm "**1. …**" không bị nâng thành Câu', 'Câu' not in o4, o4)

pdf4 = tmp / 'd.pdf'
d = fitz.open()
pg = d.new_page()                      # trang 1: chỉ số là mảnh chữ nhỏ
tw = fitz.TextWriter(pg.rect)
tw.append((60, 100), 'Hai vật có khối lượng m', font=times, fontsize=12)
x = 60 + times.text_length('Hai vật có khối lượng m', 12)
tw.append((x, 102), '1', font=times, fontsize=7)
tw.append((x + 6, 100), ' < m', font=times, fontsize=12)
x2 = x + 6 + times.text_length(' < m', 12)
tw.append((x2, 102), '2', font=times, fontsize=7)
tw.append((x2 + 6, 100), ' rơi tự do tại cùng một độ cao.', font=times, fontsize=12)
tw.write_text(pg)
pg2 = d.new_page()                     # trang 2: công thức là ảnh nhỏ chen trong dòng
pg2.insert_text((60, 100), 'Câu 20. Một vật rơi tự do, lấy', fontname='helv', fontsize=11)
pg2.insert_text((300, 100), 'va bo qua suc can khong khi.', fontname='helv', fontsize=11)
pm = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 90, 36)); pm.clear_with(230)
pg2.insert_image(fitz.Rect(230, 88, 290, 106), pixmap=pm)
pg3 = d.new_page()                     # trang 3: chữ thường + 1 hình to đứng riêng
pg3.insert_text((60, 100), 'Cau 1. Mot vat chuyen dong thang deu tren duong.', fontname='helv', fontsize=11)
pm2 = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 200, 150)); pm2.clear_with(200)
pg3.insert_image(fitz.Rect(200, 300, 400, 450), pixmap=pm2)
d.save(str(pdf4))
d.close()
d = fitz.open(str(pdf4))
check('đếm được chỉ số là mảnh chữ nhỏ', _count_script_spans(d[0]) >= 2, _count_script_spans(d[0]))
check('đếm được ảnh công thức chen trong dòng', _count_inline_formula_images(d[1], d) == 1)
check('hình to đứng riêng không phải ảnh công thức', _count_inline_formula_images(d[2], d) == 0)
d.close()
cxs = _classify_pages(pdf4, [0, 1, 2])
check('trang có chỉ số nhỏ / ảnh công thức → Gemini; trang chữ thường → ODL', cxs == {0, 1}, cxs)

# ── 02/01/2027: "Câu 31*." dính vào phương án D của câu trước, hoặc mất dấu sao khi sang Word ──
p5 = tmp / 'sao.md'
p5.write_text('\n'.join(['Câu 30. Một thanh cứng AB dài 7 m.', 'A. 1 m.', 'B. 2 m.', 'C. 3 m.', 'D. 4 m. Câu 31*. Một thanh dài 1 m.', 'A. 6 N.', 'B. 5 N.', 'C. 4 N.', 'D. 3 N.', '**Câu 32*.** Một thanh AO.',
                         '**Câu 33\\*.** Một khối hộp.', 'Theo câu 39* ta có F = 2 N.', '**Câu 36.** Hai *vật* rơi.']), encoding='utf-8')
P._apply_bold_formatting(p5)
o5 = p5.read_text(encoding='utf-8')
check('nhãn câu có dấu sao xuống dòng riêng, in đậm, giữ dấu sao', all(f'\n**Câu {n}\\*.** ' in o5 for n in (31, 32, 33)), o5)
check('câu thường và chữ nghiêng, lời nhắc "câu 39*" không đổi', '**Câu 36.** Hai *vật* rơi.' in o5 and 'Theo câu 39* ta có' in o5, o5)
from core.docx_images import _Q_LABEL_RE
check('Tách hình theo câu: "*Câu 31.", "Câu 31*.", "31*." đều ra câu 31', all((m := _Q_LABEL_RE.match(t)) and '31' in m.groups() for t in ('*Câu 31. Một', 'Câu 31*. Một', '(*) Câu 31: Một', '31*. Một thanh', 'Câu *31. Một')))

print(f'\n{ok}/{ok + fail} ĐẠT')
sys.exit(1 if fail else 0)
