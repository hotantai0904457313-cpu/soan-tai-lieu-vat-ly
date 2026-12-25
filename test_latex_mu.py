"""
test_latex_mu.py — chuẩn hoá công thức khi xuất Word (AIOMT): số mũ / bình phương /
chỉ số. Gồm các ca chuẩn đã kiểm chứng trước đây (CLAUDE.md) + ca lỗi thật 15/10/2026
(m1/m2 thành mét vuông, \\text{A}^2, W_đ làm vỡ công thức, 10^-2 thiếu ngoặc).

    python test_latex_mu.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
from core.latex_normalize import prepare_word_math as P

CASES = [
    # (vào, kỳ vọng — chuỗi con phải có trong kết quả; '=' nghĩa là không đổi)
    ('1,$0cm^{2}$', r'$1,0\mathrm{cm}^2$'),
    ('2,0.$10^{5}$Pa', r'$2,0.10^5\mathrm{Pa}$'),
    (r'g = $10\text{m/s}^2$', r'$g = 10\mathrm{m/s}^2$'),
    ('Nhiệt độ 25°C', r'$25^\circ\mathrm{C}$'),
    ('$v = 5 m/s$', r'$v = 5\mathrm{m/s}$'),
    (r'$2\text{lít}$', r'$2\mathrm{l}$'),
    ('Học sinh lớp 10C', '='),
    ('điện tích 200C', '='),
    ('$f(a) = g(b)$', '$f(a) = g(b)$'),
    (r'$1{,}5 \cdot 10^{6}$ Hz', r'$1,5.10^6\mathrm{Hz}$'),
    ('Năng lượng 1,5J và lực 20N, quãng đường 30 m', '='),
    ("$V' = 2V$", "$V' = 2V$"),
    (r'$\Delta V = 2V$', r'$\Delta V = 2V$'),
    ('$p_1V_1 = p_2V_2$ V là thể tích', '$p_1V_1 = p_2V_2$ V là thể tích'),
    ('gia tốc 10 m/s2', r'$10\mathrm{m/s}^2$'),
    ('áp suất 105N/m2', r'10^5\mathrm{N/m}^2'),
    ('V0 = 3,3.10−3m3', r'3,3.10^{-3}\mathrm{m}^3'),
    ('p 1 V 1 = p 2 V 2', 'p_'),
    (r'$v_{khí}$', r'$v_{khi}$'),
    ('h = 20\nA. 2 s', 'A. 2 s'),
    ('V = 3,3.10^{-3} m^3', r'$V = 3,3.10^{-3}\mathrm{m}^3$'),
    (r'$10^5$$\text{N/m}^2$', r'10^5\mathrm{N/m}^2$'),
    ('t = 5 sẽ', '='),
    ('Hình 2.104 mô tả', '='),
    ('trang 10-19', '='),
    ('khí N2 và O2', '='),
    # ── lỗi thật 15/10/2026 ──
    ('khối lượng m2 ở 0°C', r'$m_{2}$'),                       # chỉ số, không phải m²
    ('Một lượng nước có khối lượng m1 đang được đun', r'$m_{1}$'),
    (r'\frac{1}{2}m\omega^2A^2', r'\frac{1}{2}m\omega^2A^2'),  # m, A là biến
    ('$A^2 = x^2$', '$A^2 = x^2$'),                             # không thành \mathrm{A}^2 (A là biến)
    ('F = 2.10^-2 N', r'10^{-2}'),                              # mũ âm có ngoặc
    ('Động năng W_đmax = 2 J', r'$W_{dmax} = 2\mathrm{J}$'),      # chỉ số chữ Việt
    (r'Khi W_đ = 3W_t \Rightarrow \dfrac{1}{2}kA^2 = 4 \cdot \dfrac{1}{2}kx^2',
     r'$W_d = 3W_t \Rightarrow \frac{1}{2}kA^2 = 4 \cdot \frac{1}{2}kx^2$'),
    (r'Q = m_{nước} c_{nước} \Delta T', r'$Q = m_{nuoc} c_{nuoc} \Delta T$'),
    ('Cơ năng W = ½kA².', r'$W = \frac{1}{2}kA^2$'),
    ('d) Gia tốc cực đại là 4,4m/s^2.', r'$4,4\mathrm{m/s}^2$'),  # tác giả gõ ^ tay
    ('5\\sqrt{2} cm', r'5\sqrt{2}\mathrm{cm}'),
    ('$x = 5\\sqrt{2}cm$', r'\sqrt{2}\mathrm{cm}'),
    ('$p = 10^{5}Pa$', r'10^5\mathrm{Pa}'),
    ('$\\omega^2 A$', r'\omega^2 A'),
    ('Diện tích S = 20 cm2', r'20\mathrm{cm}^2'),
    ('đơn vị là m/s2', r'\mathrm{m/s}^2'),
    ('Cho m_1 = 2 kg', r'$m_1 = 2\mathrm{kg}$'),
    ('v_max = \\omega A', r'$v_{max} = \omega A$'),
    # ── VPT vẽ \text{} thành khối đen (29/10/2026) → đơn vị/tên điểm dùng \mathrm ──
    (r'chu kì $0,02\text{s}$.', r'$0,02\mathrm{s}$'),
    (r'$\text{MA} = 14,75\text{cm}; \text{MB} = 12,5\text{cm}$',
     r'$\mathrm{MA} = 14,75\mathrm{cm}; \mathrm{MB} = 12,5\mathrm{cm}$'),
    (r'$\text{M}_1$ và $\text{M}_2$', r'$\mathrm{M}_1$ và $\mathrm{M}_2$'),
    (r'$u = 2\cos 10\pi t\text{(cm)}$', r'\mathrm{(cm)}$'),
    (r'$c = 4,2\text{kJ/(kg.K)}$', r'\mathrm{kJ/(kg.K)}'),
    (r'$H = 80\%$', r'80\%$'),
    (r'$10\mathrm{m/s}^2$', r'$10\mathrm{m/s}^2$'),          # AI tự viết \mathrm: giữ
    (r'$x_1 \text{ den } x_2$', r'\;\mathrm{den}\;'),          # từ nối: dấu cách = \;
    (r'$\frac{\mathrm{d}x}{\mathrm{d}t}$', r'\frac{\mathrm{d}x}{\mathrm{d}t}'),
    ('Câu 1. Vật chuyển động.', '='),                          # văn xuôi không đụng
    # 26/11/2026 — đề "Rơi tự do": chỉ số ngang hàng + mũ đơn vị gia tốc tách rời
    ('Hai vật có khối lượng m 1 < m 2 rơi tự do', '$m_{1} < m_{2}$'),
    ('vận tốc tương ứng là v 1 và v 2 . Kết luận', '$v_{1}$ và $v_{2}$'),
    ('Gọi t 1 , t 2 tương ứng là thời gian', '$t_{1}$, $t_{2}$'),
    ('**A.** t 1 = t 2.', '$t_{1} = t_{2}$'),
    ('t1 > t2 khi rơi', '$t_{1} > t_{2}$'),
    ('lấy g = 9,8m/s 2 hoặc g = 10 m/s 2 )', r'$g = 9,8\mathrm{m/s}^2$ hoặc $g = 10\mathrm{m/s}^2$'),
    ('rơi tự do tại nơi có g = 9,8 m/s 2 . Tính', r'$g = 9,8\mathrm{m/s}^2$'),
    ('gia tốc 2 m/ s 2 trong 3 s', r'$2\mathrm{m/s}^2$'),
    ('xe chạy 5 m/s 2 lần liên tiếp', '='),                    # không đủ căn cứ → giữ
    ('V 2 lít khí ở áp suất', '='),
    ('câu a 1 điểm; câu b 2 điểm', '='),
    ('điểm A 1 và B 2', '='),
    ('Trong 2 s đầu vật đi 5 m, 3 s sau đi 9 m', '='),
    ('| a 1 | a 2 |', '='),
]

# Đơn vị/tên điểm không còn \text{} (VPT); \text chỉ còn khi nội dung có dấu / lệnh lạ
NO_TEXT = [r'chu kì $0,02\text{s}$.', r'$\text{MA} = 14,75\text{cm}$', 'gia tốc 10 m/s2',
           'Nhiệt độ 25°C', r'$v = 5 m/s$', r'$x_1 \text{ den } x_2$']

bad = 0
for src, exp in CASES:
    out = P(src)
    ok = (out == src) if exp == '=' else (exp in out)
    if not ok:
        bad += 1
    print(('  PASS  ' if ok else '  FAIL  ') + f'{src!r}\n          → {out!r}'
          + ('' if ok else f'   (cần: {exp!r})'))
for src in NO_TEXT:
    out = P(src)
    ok = r'\text{' not in out
    bad += not ok
    print(('  PASS  ' if ok else '  FAIL  ') + f'không còn \\text{{: {src!r} → {out!r}')
# Chạy lại lần 2 (vd. xuất Word từ đề đã chuẩn hoá) phải ra y hệt
for src, _ in CASES:
    once = P(src)
    ok = P(once) == once
    bad += not ok
    if not ok:
        print(f'  FAIL  chạy 2 lần khác: {src!r}\n          1: {once!r}\n          2: {P(once)!r}')
print(f'\n{len(CASES) * 2 + len(NO_TEXT) - bad} PASS, {bad} FAIL')
sys.exit(1 if bad else 0)
