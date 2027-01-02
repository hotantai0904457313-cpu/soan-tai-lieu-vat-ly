# -*- coding: utf-8 -*-
"""test_dap_so.py — đáp số câu trả lời ngắn đưa về số nguyên / thập phân (core/dap_so.py). Không gọi AI."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
from core import dap_so as D  # noqa: E402

ok = fail = 0


def check(ten, dung, them=''):
    global ok, fail
    ok, fail = ok + bool(dung), fail + (not dung)
    if not dung:
        print('  FAIL', ten, them)


# (lời giải, đề, kiểu, đáp án điền vào phiếu)
CA = [  # (lời giải, đề, kiểu, đáp án)
 ('=> Đáp số: 56 °C','', 'thang','56'), (r'=> Đáp số: $\Delta t = 56^\circ\text{C}$','','thang','56'),
 (r'=> Đáp số: $v = 2.5\text{m/s}$','','thang','2,5'), (r'Đáp số: $1,9.10^5\text{J}$','','doi','190000'),
 ('Đáp số: −12 cm','','thang','-12'), (r'Đáp số: $36,87^\circ$','','thang','36,87'), (r'Đáp số: $0{,}75$ m','','thang','0,75'),
 (r'=> Đáp số: $\alpha \approx 36,87^{\circ}$','','thang','36,87'), (r'Đáp số: $48,6 ^ { \circ }$.','','thang','48,6'),
 (r'Đáp số: $-12{,}5^\circ\mathrm{C}$','','thang','-12,5'), (r'Đáp số: $36,87^0$','','thang','36,87'), (r'Đáp số: $27,5^{o}$C','','thang','27,5'),
 ('Đáp số: 36.87°','','thang','36,87'), (r'Đáp số: $1{.}200$ N','','thang','1200'), (r'Đáp số: $2,5.10^{-3}$ J','','doi','0,0025'),
 (r'Đáp số: $2,5 \cdot 10^{-3}$ J','','doi','0,0025'), (r'Đáp số: $2.5 \times 10^3$ J','','doi','2500'), (r'Đáp số: $6.10^{23}$','','doi',''),
 (r'Đáp số: $1,6.10 ^ {-19}$ C','','doi',''), (r'Đáp số: $20\pi$ cm/s','','doi','62,8'), (r'Đáp số: $2\sqrt{2}$ A','','doi','2,83'),
 ('Đáp số: 1/3','','doi','0,33'), (r'Đáp số: $\frac{1}{3}$ A','','doi','0,33'), ('Đáp số: 12 000 J','','thang','12000'), (r'Đáp số: $12\,000$ J','','thang','12000'),
 (r'Đáp số: $10^{-3}$ J','','doi','0,001'), ('Đáp số: 2,5.10⁻³ J','','doi','0,0025'), ('Đáp số: 10⁵ Pa','','doi','100000'),
 ('Đáp số: 20π cm/s','','doi','62,8'), ('Đáp số: 2√2 A','','doi','2,83'), ('Đáp số: √3/2','','doi','0,87'), (r'Đáp số: $\frac{\sqrt{3}}{2}$','','doi','0,87'),
 (r'Đáp số: $\dfrac{20\pi}{3}$ cm','','doi','20,9'), (r'Đáp số: $20\pi/3$ cm','','doi','20,9'), (r'Đáp số: $\pi$ rad','','doi','3,14'),
 (r'Đáp số: $20\pi \approx 62,8$ cm/s','','thang','62,8'), (r'Đáp số: $v = 20\pi \text{ cm/s} \approx 62,8 \text{ cm/s}$','','thang','62,8'),
 (r'Đáp số: $20\pi$ cm/s','Kết quả làm tròn đến hàng đơn vị.','doi','63'), (r'Đáp số: $20\pi$ cm/s','(làm tròn đến hàng phần trăm)','doi','62,83'),
 (r'Đáp số: $20\pi$ cm/s','kết quả lấy 2 chữ số có nghĩa','doi','63'), (r'Đáp số: $1,33.10^5\text{Pa}$','Áp suất bằng bao nhiêu $10^5$ Pa?','doi','1,33'),
 (r'Đáp số: $1,33.10^5\text{Pa}$','Áp suất khí là x.$10^5$ Pa. Tìm x','doi','1,33'), (r'Đáp số: $1,33.10^5\text{Pa}$','Ban đầu áp suất $10^5$ Pa. Tính áp suất','doi','133000'),
 (r'Đáp số: $1,33.10^5\text{Pa}$','Áp suất là $p = x.10^{5}\\text{Pa}$, x bằng','doi','1,33'),
 (r'Đáp số: $x = 5\cos(4\pi t)$ cm','','khong',''), ('Đáp số: x = 5cos(4πt) cm','','khong',''), (r'Đáp số: $x = 5\cos(4\pi t + \frac{\pi}{3})$ cm','','khong',''),
 ('Đáp số: $p = 900$ kg.m/s; $p_1 = 500$ kg.m/s; mảnh 2 bay chếch','','khong',''), ('Đáp số: 1 : 2','','khong',''), ('Đáp số: 15 - 20 cm','','khong',''),
 ('Đáp số: 1,5 ± 0,1 cm','','khong',''), (r'Đáp số: $F_x = F_y = 40\sqrt{2}\text{ N}$','','doi','56,6'), (r'\text{Đáp số: } 2\text{ atm}$','','thang','2'),
 ('**Đáp số:** 5 m/s','','thang','5'), ('Đáp số:\n5 m/s','','thang','5'), ('Đáp số: 5 m/s => Chọn A','','thang','5'), ('Đáp số: 5. Vậy vật dừng lại','','thang','5'),
 ('Đáp số: 5 m/s, với g = 10 m/s²','','thang','5'), ('Đáp số: 5 m/s (lấy g = 10 m/s²)','','thang','5'), ('Đáp số: 62,8 cm/s (lấy π = 3,14)','','thang','62,8'),
 ('Đáp số: 0,5 m = 50 cm','','thang','50'), ('Đáp số: 36°52\'','','doi','36,9'), ('Đáp số: 45%','','thang','45'), (r'Đáp số: $45\%$','','thang','45'),
 ('Đáp số: 0,05 N hợp với phương thẳng đứng góc $37^\\circ$','','thang','0,05'), ('Đáp số: 14Y**','','thang','14'), ('Đáp số: 15 lần','','thang','15'),
 ('Đáp số: A đúng, B sai, C sai, D sai','',None,''), ('Đáp số: a) Sai; b) Đúng; c) Đúng; d) Sai.','',None,''), ('Đáp số: Hợp lực có độ lớn 1000 N và ngược hướng chuyển động.','','khong',''),
 ('Đáp số: a) 2,5 N; b) Không.','','khong',''), (r'Đáp số: $1 \cdot 10^{-4}\text{ rad/s}$','','doi','0,0001'), (r'Đáp số: 0,8 m/s$^2$','','thang','0,8'),
 (r'Đáp số: $x ≈ 574,6$ K (hoặc $574,6$ °F)','','thang','574,6'), (r'Đáp số: $60\pi$','','doi','188'), (r'Đáp số: $-\frac{1}{3}$','','doi','-0,333'), (r'Đáp số: $-20\pi$ cm/s','','doi','-63'),
 (r'Đáp số: $100\sqrt{2}$ V','','doi','141'), (r'Đáp số: $5 + 2\sqrt{3}$','','doi','8,46'), (r'Đáp số: $40(1+\sqrt{2})$ cm','','doi','96,6'), (r'Đáp số: $\sqrt{2gh} = 10$ m/s','','thang','10'),
 (r'Đáp số: $v = \sqrt{2.10.5} = 10$ m/s','','thang','10'), (r'Đáp số: $\sqrt[3]{8}$','','doi','2'), (r'Đáp số: $2^{10}$','','doi','1024'), (r'Đáp số: $\frac12$ s','','doi','0,5'),
 (r'Đáp số: $0,5\text{ s}^{-1}$','','thang','0,5'), (r'Đáp số: $5\,\mu\text{F}$','','thang','5'), (r'Đáp số: $1,5\text{m/s}^2$','','thang','1,5'), ('Đáp số: 10 m/s2','','thang','10'),
 (r'Đáp số: $2,1.10^4$ J hay 21 kJ','','doi','21000'), ('Đáp án: 62,8','','thang','62,8'), ('ĐS: 5 cm','','thang','5'), ('Đáp số: 5π/6 rad','','doi','2,62'), (r'Đáp số: $0,5\pi$ s','','doi','1,57'),
 (r'Đáp số: $2.10^{-7}.\pi$ T','','doi',''), (r'Đáp số: $4\pi.10^{-7}$ T','','doi',''), (r'Đáp số: $x = 5\text{ cm}$; $v = 0$','','khong',''), ('Đáp số: 3,0.10^8 m/s','','doi',''),
 ('Đáp số: 1.200.000 J','','thang','1200000'), ('Đáp số: 4,18 kJ/(kg.K)','','thang','4,18'), ('Đáp số: 2 giờ 30 phút','','khong',''), ('Đáp số: tăng 2 lần','','khong',''),
 ('Đáp số: 5cm','','thang','5'), ('Đáp số: 5 - 3√2 cm','','doi','0,76'), ('Đáp số: 1,5 h','','thang','1,5'), ('Đáp số: v = 2gh = 10 m/s','','thang','10'),
 (r'Đáp số: $a = -5\pi^2$ m/s$^2$','','doi','-49'), ('Đáp số: 4π² m/s²','','doi','39,5'), (r'Đáp số: $\frac{5}{3}\text{ s}$','','doi','1,67'), (r'Đáp số: $T = \frac{2\pi}{5}$ s','','doi','1,26'),
 (r'Đáp số: ${2,5}\text{ m}$','','thang','2,5'), (r'Đáp số: $\boxed{5}$','','khong',''), (r'Đáp số: $50\text{ N}$, hướng lên','','thang','50'), ('Đáp số: 0 J','','thang','0'), ('Đáp số: 0,0025 J','','thang','0,0025'),
 ('Đáp số: 1,20 m','','thang','1,20'), ('Đáp số: 8,3.10^{-2} T','Tìm a biết B = a.10^{-2} T','doi','8,3'), ('Đáp số: 8,3.10⁻² T','Cảm ứng từ là ... .10⁻² T','doi','8,3'),
 ('Đáp số: t = 5 s và v = 10 m/s','','khong',''), ('Đáp số: 235 và 92','','khong',''), (r'Đáp số: $T = 2\pi\sqrt{\frac{l}{g}} = 2$ s','','thang','2'), (r'Đáp số: $T = 2\pi\sqrt{\frac{1}{10}}$ s','','doi','1,99'),
]

print('== từng cách viết đáp số')
for giai, de, kieu, dap in CA:
    d = D.doc_dap_so(giai)
    k, a = (d.kieu, d.cho_de(de)) if d else (None, '')
    check(f'{giai} | {de}', (k, a) == (kieu, dap), (k, a, 'cần', kieu, dap))
    c = D.chot(giai, de)
    check(f'chốt lần hai không đổi: {giai}', D.chot(c, de) == c, c)
    if c != giai:
        d2 = D.doc_dap_so(c)
        check(f'chốt xong là số ghi thẳng: {giai}', d2 and (d2.kieu, d2.so) == ('thang', a), c)
        check(f'số dấu $ vẫn chẵn: {giai}', giai.count('$') % 2 or c.count('$') == giai.count('$'), c)

print('== biểu thức ngẫu nhiên: giá trị đọc ra khớp giá trị thật, đáp án lệch dưới 2 %')
rd = random.Random(7)
VI = lambda x: str(x).replace('.', ',')  # noqa: E731
for _ in range(4000):
    a, b, c = rd.choice([2, 3, 5, 12, 20, 0.5, 1.5, 2.25, 40]), rd.choice([2, 3, 5, 7, 10]), rd.choice([2, 3, 4, 6, 9])
    n = rd.choice([-3, -2, -1, 1, 2, 3])
    mau = rd.choice([
        (f'{VI(a)}\\pi', a * 3.141592653589793), (f'{VI(a)}\\sqrt{{{b}}}', a * b ** .5), (f'\\frac{{{VI(a)}}}{{{c}}}', a / c), (f'\\dfrac{{{VI(a)}\\pi}}{{{c}}}', a * 3.141592653589793 / c),
        (f'\\frac{{{VI(a)}\\sqrt{{{b}}}}}{{{c}}}', a * b ** .5 / c), (f'{VI(a)}.10^{{{n}}}', a * 10 ** n), (f'{VI(a)} \\cdot 10^{{{n}}}', a * 10 ** n), (f'{VI(a)}\\pi/{c}', a * 3.141592653589793 / c),
        (f'\\sqrt{{{b}}}', b ** .5), (f'{VI(a)}\\pi\\sqrt{{{b}}}', a * 3.141592653589793 * b ** .5), (f'{VI(a)}(1 + \\sqrt{{{b}}})', a * (1 + b ** .5)), (f'{c} - \\sqrt{{{b}}}', c - b ** .5)])
    dv = rd.choice(['', ' cm', '\\text{ m/s}', '\\,\\text{rad/s}', '\\mathrm{N}'])
    s = f'$v = 3$ m/s, suy ra... => Đáp số: ${rd.choice(["", "x = ", "v_0 \\\\approx ".replace(chr(92) * 2, chr(92))])}{mau[0]}{dv}$'
    d = D.doc_dap_so(s)
    check(s, d and d.kieu == 'doi' and abs(d.gia - mau[1]) <= 1e-9 * max(1, abs(mau[1])), d and (d.kieu, d.gia, mau[1]))
    if d and d.kieu == 'doi' and abs(mau[1]) > 1e-3:
        x = D.gia_tri(d.cho_de())
        check('đáp án ' + s, x is not None and abs(x - mau[1]) <= .0201 * abs(mau[1]), (d.cho_de(), mau[1]))
        check('chốt ' + s, D.doc_dap_so(D.chot(s)).so == d.cho_de(), D.chot(s))

print('== các câu người soát bắt lỗi (01/01/2027): số mũ hai chữ số, lời kể sau con số, làm tròn, hệ số x.10^n, nhiều giá trị')
SOAT = [  # (lời giải, đề, đáp án; '' = để trống và báo Thầy)
 ('Đáp số: $-5.10^{-9}$ C', 'Điện tích là x.10^{-9} C. Tìm x', '-5'),
 ('Đáp số: $B = 0,03\\text{ T}$', 'B = x.10^{-2} T. Tìm x', '3'),
 ('Đáp số: $x = 3$', 'B = x.10^{-2} T. Tìm x', '3'),
 ('Đáp số: 3', 'Từ thông bằng x.10^{-2} Wb. Tìm x', '3'),
 ('Đáp số: 2,50 m', 'Làm tròn đến hàng phần mười', '2,5'),
 ('Đáp số: $4,5.10^{-3}$ kg', 'Tính khối lượng theo đơn vị $10^{-3}$ kg', '4,5'),
 ('Đáp số: $v = 5\\text{ m/s} = 18\\text{ km/h}$', '', '18'),
 ('Đáp số: F = 10 N; hướng lên', '', '10'),
 ('Đáp số: $E_đ = 0,125$ J; $E_t = 0,375$ J', '', ''),
 ('Đáp số: 40 cm hoặc 60 cm', '', ''),
 ('Đáp số: 10 A và 220 V', '', ''),
 ('Đáp số: $T = 0,4\\pi$ s $\\approx 1,26$ s', '', '1,26'),
 ('Đáp số: 30° so với phương ngang', '', '30'),
 ('Đáp số: 6,02.10^23', '', ''),
 ('Đáp số: 1,6.10^-19 C', '', ''),
 ('Đáp số: 3,7.10^10 Bq', '', ''),
 ('Đáp số: 5.10^14 Hz', 'Tần số là x.10^14 Hz. Tìm x', '5'),
 ('Đáp số: $6.10^14$ Hz', '', ''),
 ('Đáp số: 4 lần đi qua vị trí $x = 2$ cm', '', '4'),
 ('Đáp số: 2 s kể từ lúc t = 0', '', '2'),
 ('Đáp số: 62,8 cm/s lúc vật qua vị trí cân bằng x = 0', '', '62,8'),
 ('Đáp số: 5 m/s lúc t = 2 s', '', '5'),
 ('Đáp số: $5\\text{ m/s}$ cho $g = 10\\text{ m/s}^2$', '', '5'),
 ('Đáp số: 4 giá trị k = 1; 2; 3; 4', '', '4'),
 ('Đáp số: $\\frac{7}{3}$', 'Tính tỉ số giữa số nguyên tử Pb và số nguyên tử U trong mẫu.', '2,33'),
 ('Đáp số: $\\frac{7}{3}$', 'Làm tròn kết quả đến hàng phần mười. Tính tỉ lệ số nguyên tử của hai chất.', '2,3'),
 ('Đáp số: $20\\pi$ cm/s', 'Tính tốc độ cực đại của vật (lấy đơn vị cm/s).', '62,8'),
 ('Đáp số: $\\frac{10}{3}$ A', 'Thí sinh ghi đáp án là số nguyên hoặc số thập phân, tối đa 4 kí tự.', '3,33'),
 ('Đáp số: $\\frac{20\\pi}{3}$', 'đến chữ số thập phân thứ 2, làm tròn đến chữ số thập phân thứ 2', '20,94'),
 ('Đáp số: $\\frac{1}{8}$', '(làm tròn kết quả đến hàng phần trăm)', '0,13'),
 ('Đáp số: $\\frac{5}{2}$ A', 'làm tròn đến hàng đơn vị', '3'),
 ('Đáp số: $\\frac{1}{4}$ s', 'làm tròn đến hàng phần mười', '0,3'),
 ('Đáp số: $\\frac{25}{4}$ s', 'làm tròn đến hàng phần mười', '6,3'),
 ('Đáp số: $\\frac{5}{8}$ s', '', '0,63'),
 ('Đáp số: $\\frac{9}{8}$ s', '', '1,13'),
 ('Đáp số: $\\frac{49}{4}$ s', '', '12,3'),
 ('Đáp số: 0,03 T', 'Cảm ứng từ bằng x.10^{-2} T. Tìm x', '3'),
 ('Đáp số: $30.10^{-3}$ T', 'Cảm ứng từ bằng x.10^{-2} T. Tìm x', '3'),
 ('Đáp số: $0,3.10^{-1}$ T', 'Cảm ứng từ bằng x.10^{-2} T. Tìm x', '3'),
 ('Đáp số: 1200 J', 'Công bằng $x.10^3$ J. Tìm x', '1,2'),
 ('Đáp số: $12.10^{2}$ J', 'Công bằng $x.10^3$ J. Tìm x', '1,2'),
 ('Đáp số: 9,87 m/s²', 'Kết quả làm tròn đến hàng phần mười', '9,9'),
 ('Đáp số: 62,8 cm/s', 'Kết quả làm tròn đến hàng đơn vị', '63'),
 ('Đáp số: $1,332.10^5$ Pa', 'Áp suất $x.10^5$ Pa, tìm x, làm tròn đến hàng phần mười', '1,3'),
 ('Đáp số: 5(N)', '', '5'),
 ('Đáp số: $0,4(s)$', '', '0,4'),
 ('Đáp số: 0,5/s', '', '0,5'),
 ('Đáp số: 0,04/ngày', '', '0,04'),
 ('Đáp số: 62,8. (Lấy π = 3,14)', '', '62,8'),
 ('Đáp số: 11(6 vân sáng, 5 vân tối)', '', '11'),
 ('Đáp số: 8(4 cực đại và 4 cực tiểu)', '', '8'),
 ('Đáp số: 0,5 m3', '', '0,5'),
 ('Đáp số: 5 m2', '', '5'),
 ('Đáp số: 5.10^(-3) J', '', '0,005'),
 ('Đáp số: 62,8 cm/s\nLưu ý: Đáp án được làm tròn đến 1 chữ số thập phân.', '', '62,8'),
 ('Đáp số: 5 m/s\n(làm tròn đáp án đến 1 chữ số thập phân)', '', '5'),
 ('Đáp số: 62,8 cm/s\nĐáp án điền phiếu: 62,8', '', '62,8'),
 ('Đáp số: 1; 3; 4', '', ''),
 ('Đáp số: 2 s; 5 s', '', ''),
 ('Đáp số: $20\\pi \\approx 62,8$ cm/s', 'Làm tròn đến hàng đơn vị.', '63'),
 ('Đáp số: $\\frac{1}{3} \\approx 0,33$ s', 'làm tròn đến hàng phần mười', '0,3'),
 ('Đáp số: $\\frac{1}{3}$ s', 'PHẦN III. TRẢ LỜI NGẮN (kết quả làm tròn đến hàng phần mười)', '0,3'),
]
for giai, de, dap in SOAT:
    for loi in (giai, D.chot(giai, de)):
        d = D.doc_dap_so(loi)
        check(f'{loi} | {de}', d and d.cho_de(de) == dap, d and (d.kieu, d.cho_de(de), 'cần', dap))
    check(f'chốt lần hai không đổi: {giai}', D.chot(D.chot(giai, de), de) == D.chot(giai, de))
    check(f'không ra số thì giữ nguyên lời giải: {giai}', dap or D.chot(giai, de) == giai)
for de, dang in [('Tính số nguyên tử còn lại', ''), ('lấy đơn vị cm/s', ''), ('là số nguyên hoặc số thập phân', ''), ('làm tròn đến hàng đơn vị', '.0'), ('Kết quả lấy đến số nguyên', '.0'),
                 ('làm tròn đến $2$ chữ số thập phân', '.2'), ('làm tròn đến 0,1', '.1'), ('làm tròn đến chữ số thập phân thứ hai', '.2'), ('lấy ba chữ số có nghĩa', '~3'),
                 ('(làm tròn kết quả đến chữ số hàng phần mười)', '.1'), ('Kết quả làm tròn đến phần trăm.', '.2')]:
    check(f'yêu cầu làm tròn: {de}', D.lam_tron(de) == dang, D.lam_tron(de))
print('== chuỗi ngẫu nhiên: không văng lỗi, chốt hai lần như một, không làm lẻ dấu $')
MAU = ['Đáp số: ', 'đáp án ', '5', '0,3', '20', '\\pi', 'π', '\\frac{1}{3}', '\\sqrt{2}', '√', ' ', '.', ',', ';', '$', '$', '(', ')', '{', '}', '^', '10', '-', '−', '=', '≈', ' m/s', '\\text{ s}', ' và ', ' khi ', '\n', 'x', '°', '⁻³', '/', '+']
hong = 0
for _ in range(8000):
    s, de = 'Đáp số: ' + ''.join(rd.choice(MAU) for _ in range(rd.randint(1, 11))), rd.choice(['', 'làm tròn đến hàng phần mười', 'Tìm x biết B = x.10^{-2} T', 'lấy 2 chữ số có nghĩa'])
    c, d = D.chot(s, de), D.doc_dap_so(s)
    hong += D.chot(c, de) != c or c.count('$') % 2 != s.count('$') % 2 or bool(d and d.cho_de(de) and D.gia_tri(d.cho_de(de)) is None)
check('chuỗi ngẫu nhiên', not hong, hong)

print(f'{ok} PASS, {fail} FAIL')
sys.exit(1 if fail else 0)
