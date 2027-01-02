"""
test_cong_thuc_gdpt.py — công thức Vật lí THPT (CT GDPT 2018) DỄ HỎNG khi xuất Word.

Bốn lớp kiểm tra (CLAUDE.md mục 15.11):
  1. BẤT BIẾN cho MỌI dòng của test_data/cong_thuc_gdpt2018.txt (lớp 10–12 + chuyên đề):
     chạy 2 lần ra y hệt · dấu $ đủ cặp · không còn LaTeX rơi ngoài $ · cổng chất lượng
     (page_gate.doc_problems) không báo gì. Dạng F (lớp chữ PDF bẹp) chỉ kiểm không lỗi.
  2. KỲ VỌNG TƯỜNG MINH cho 8 loại lỗi L1–L8: biến ≠ đơn vị, kí hiệu độ, hạt nhân,
     công thức gõ Unicode, đơn vị dính chữ / sau π / đơn vị ghép, lệnh AIOMT–VPT không
     hiểu, chữ tiếng Việt giữa công thức, dấu $ đóng bị hiểu là dấu mở (kèm 4.000 câu ghép).
  3. latex_to_plain (đường PDF, chữ trong ô bảng, bề rộng phương án): ra đúng từng chữ, không lộ mã, không văng lỗi;
     công thức lồng nhau ghép ngẫu nhiên: chữ in ra tính lại phải đúng giá trị của công thức.
  4. Trang PDF thật: không ô trống (⇒, ⇔, mũi tên vectơ), không tên lệnh LaTeX, lời dẫn của phần cũng có công thức,
     bảng lý thuyết có câu dài thì chữ xuống dòng trong ô (ảnh bảng từng để chữ các ô đè lên nhau).

    python test_cong_thuc_gdpt.py
"""
import math
import os
import random
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
from core.latex_normalize import prepare_word_math as P, latex_to_plain
from core import page_gate as pg

CATALOG = os.path.join(HERE, 'test_data', 'cong_thuc_gdpt2018.txt')


def items():
    out = []
    with open(CATALOG, encoding='utf-8') as f:
        for ln in f.read().split('\n'):
            if not ln.strip() or ln.startswith('#'):
                continue
            tag, kind, text = ln.split(' | ', 2)
            out.append((tag.strip(), kind.strip(), text))
    return out


def invariants(src, kind):
    """→ (kết quả, [vấn đề])"""
    try:
        out = P(src)
        out2 = P(out)
    except Exception as e:                       # noqa: BLE001
        return '', ['NGOẠI LỆ: %r' % e]
    probs = []
    if out.count('$') % 2:
        probs.append('số $ lẻ')
    if kind == 'F':
        return out, probs
    if out2 != out:
        probs.append('chạy lần 2 khác: ' + out2)
    for _, why, _ in pg.doc_problems([out]):
        if why not in probs:
            probs.append(why)
    outside = re.sub(r'\$\$[^$]*\$\$|\$[^$\n]*\$', ' ', out)
    if re.search(r'\\[A-Za-z]+|[A-Za-z0-9)}][_^]\{', outside):
        probs.append('LaTeX rơi ngoài $: ' + outside.strip()[:80])
    return out, probs


# (vào, kỳ vọng) — kỳ vọng là chuỗi con phải có; '=' = không được đổi; list = mọi chuỗi phải có;
# ('!', chuỗi) = KHÔNG được có
CASES = [
    # ── L1. Chữ sau con số là BIẾN, không phải đơn vị ──────────────────────────────
    ('$S = 4A$', '='),                                   # quãng đường = 4 biên độ (≠ 4 ampe)
    ('$s = 2A$', '='),
    ('$t = 2T$', '='),                                   # 2 chu kì (≠ 2 tesla)
    ('chu kì $2T$.', '='),                               # chữ đứng trước nói rõ: chu kì, không phải tesla
    ('trong khoảng thời gian $0,5T$ đầu', '='),
    ('thời gian từ trường tăng đến $2 T$', r'thời gian từ trường tăng đến $2\mathrm{T}$'),
    (r'$\Delta t = 3T/4$', '='),
    ('$C_b = 2C$', '='),
    ("$T' = 2T$", '='),
    ('$V_2 = 3V$', '='),
    ('$F_2 = 3F$', '='),
    ('$H = 2h$', '='),
    ('$d = 2l$', '='),
    ('$v = 3s/t$', '='),
    ('$A = 5g$', '='),
    ('$L = 2A = 10 cm$', r'$L = 2A = 10\mathrm{cm}$'),
    (r'$v = \sqrt{2g(h_1 - h_2)}$', '='),
    (r'$R = R_0A^{1/3}$', '='),
    ('R = 1,2.10⁻¹⁵A^{1/3} m', r'$R = 1,2.10^{-15}A^{1/3}\mathrm{m}$'),   # ⁻¹⁵A không phải hạt nhân ¹⁵A
    ('q = 1,6.10⁻¹⁹C', r'$q = 1,6.10^{-19}\mathrm{C}$'),
    (r'$S_{max} = 2A\sin\frac{\Delta\varphi}{2}$', ('!', r'\mathrm{A}')),
    (r'$t = \sqrt{2h/g}$', '='),                         # trong căn: h là độ cao (≠ giờ)
    ('h = ½gt² ⇒ t = √(2h/g) = 3 s', r'\Rightarrow t = \sqrt{2h/g} = 3\mathrm{s}$'),
    (r'$t = \sqrt{\frac{2h}{g}} = 3 s$', r'$t = \sqrt{\frac{2h}{g}} = 3\mathrm{s}$'),
    (r'$H = v_0^2\sin^2\alpha/(2g)$', '='),              # mẫu số 2g (≠ 2 gam)
    (r'$W = Q^2/(2C) = 1,44.10^{-3} J$', r'$W = Q^2/(2C) = 1,44.10^{-3}\mathrm{J}$'),
    ('W = ½mω²A² = ½kA²', r'$W = \frac{1}{2}m\omega^2A^2 = \frac{1}{2}kA^2$'),   # ²A không phải hạt nhân
    ('P_hp = P²R/U²', '$P_{hp} = P^2R/U^2$'),
    (r'$Q > 0\, A < 0$', '='),                           # A đem so sánh là công (≠ ampe)
    # Biến nhân với ngoặc lớn / trị tuyệt đối, có hay không có dấu cách (25/12/2026)
    (r'$2A\left(1 - \cos\alpha\right)$', r'$2A(1 - \cos\alpha)$'),
    (r'$S_{min} = 2A \left[1 - \cos\frac{\Delta\varphi}{2}\right]$', r'$S_{min} = 2A [1 - \cos\frac{\Delta\varphi}{2}]$'),
    (r'$2A \left( 1 - \cos x\right)$', ('!', r'\mathrm{A}')),
    (r'$2A (1 - \cos\alpha)$', '='),
    (r'$2A\big(1 - x\big)$', '$2A(1 - x)$'),
    (r'$2A\left|\cos\frac{\pi(d_2-d_1)}{\lambda}\right|$', r'$2A|\cos\frac{\pi(d_2-d_1)}{\lambda}|$'),
    (r'$2A \cos\varphi$', '='),
    (r'$2T\left(n + 1\right)$', '$2T(n + 1)$'),
    # Có dấu cách rồi mới tới ngoặc / hàm: lời chú hoặc phép thế số → ĐƠN VỊ (agent soát 25/12/2026)
    ('Công suất P = 60 W (cosφ = 1).', r'$P = 60\mathrm{W}'),
    ('Biên độ A = 5 cm (φ = 0), T = 2 s (ω = π rad/s).', [r'A = 5\mathrm{cm}', r'T = 2\mathrm{s}']),
    ('Lực ma sát F_ms = 2 N ($\\mu = 0,2$).', r'$F_{ms} = 2\mathrm{N}$ ($\mu = 0,2$)'),
    (r'$s = 10 m (\Delta t = 2 s)$', r'$s = 10\mathrm{m} (\Delta t = 2\mathrm{s})$'),
    (r'$F_x = 100 N \cos 30^\circ$', r'$F_x = 100\mathrm{N} \cos 30^\circ$'),
    (r'$P = UI\cos\varphi = 220 V . 2 A \cos\varphi$', r'220\mathrm{V} . 2\mathrm{A} \cos\varphi$'),
    (r'$U = I(R + r) = 2 A (3 \Omega + 2 \Omega) = 10 V$', r'= 2\mathrm{A} (3 \Omega + 2 \Omega) = 10\mathrm{V}$'),
    (r'$\Delta m = m_0(1 - 2^{-t/T}) = 100 g (1 - 2^{-3}) = 87,5 g$', r'= 100\mathrm{g} (1 - 2^{-3}) = 87,5\mathrm{g}$'),
    (r'$t = 2,02 s (\pm 0,01 s)$', r'$t = 2,02\mathrm{s} (\pm 0,01\mathrm{s})$'),
    (r'$F = 5\,N\left(\alpha = 60^\circ\right)$', r'$F = 5\mathrm{N}(\alpha = 60^\circ)$'),
    (r'$q = I.t = 0,5.120\text{ s} = 60 C$', r'= 60\mathrm{C}$'),
    (r'$v^2 = 2g\left(h_1 - h_2\right)$', '$v^2 = 2g(h_1 - h_2)$'),
    # Biên độ đứng sau số mũ, có dấu cách
    (r'$a_{max} = \omega^2 A$', '='),
    (r'$F_{max} = m\omega^2 A$', '='),
    (r'$I = 10^{-3} A$', r'$I = 10^{-3}\mathrm{A}$'),
    (r'$B = 2.10^{-5} T$', r'$B = 2.10^{-5}\mathrm{T}$'),
    # Dãy bằng nhau: phải nhìn qua mắt xích "1,5 s =" để biết vế trái là đại lượng gì
    (r'$\Delta t = 1,5$ s $= 1,5T$', r'$\Delta t = 1,5\mathrm{s} = 1,5T$'),
    (r'$1,5\text{ s} = 1,5T$', r'$1,5\mathrm{s} = 1,5T$'),
    ('$S = 20 cm = 4A$', r'$S = 20\mathrm{cm} = 4A$'),
    ('$S$ = 20 cm = 4A', [r'$S = 20\mathrm{cm}$', ('!', r'\mathrm{A}')]),
    ('$W = 0,5 J = 2A$', r'$W = 0,5\mathrm{J} = 2A$'),
    ('Lực $F$ = 0,05 N = 5.10^{-2} N.', r'$F = 0,05\mathrm{N} = 5.10^{-2}\mathrm{N}$'),
    ('Cường độ dòng điện $I$ = 0,002 A = 2.10^{-3} A.', r'$I = 0,002\mathrm{A} = 2.10^{-3}\mathrm{A}$'),
    ('$B = 0,05 T = 5.10^{-2} T$', r'$B = 0,05\mathrm{T} = 5.10^{-2}\mathrm{T}$'),
    (r'$m = m_0.2^{-t/T} = 100.2^{-3} g$', r'= 100.2^{-3}\mathrm{g}$'),
    (r'$W = \frac{1}{2}U^2 C$', '='),                    # C là điện dung
    (r'$V = \pi R^2 h$', '='),
    (r'$\Phi = BS \Rightarrow 1 Wb = 1 T.m^2$', [r'1\mathrm{Wb} = 1\mathrm{T}', ('!', '1 T')]),
    (r'$q = I.t \Rightarrow 1 C = 1 A.1 s$', r'1\mathrm{C} = 1\mathrm{A}.1\mathrm{s}$'),
    (r'$v = 40 cm/s = 2A.\omega$', r'$v = 40\mathrm{cm/s} = 2A.\omega$'),
    ('$m_2 = 3m = 600 g$', r'= 600\mathrm{g}$'),
    ('$M = m_1 + m_2 = 2m = 400 g$', r'= 400\mathrm{g}$'),
    ('$a = 19,6 m/s^2 = 2g$', r'$a = 19,6\mathrm{m/s}^2 = 2g$'),
    ('$s = 20 m = 2h$', r'$s = 20\mathrm{m} = 2h$'),
    (r'$\lambda = 80 cm = 2l$', r'$\lambda = 80\mathrm{cm} = 2l$'),
    ('$D = 1 kg/l; 1 dm^3 = 1 l$', r'1\mathrm{dm}^3 = 1\mathrm{l}$'),
    ('$t = 24 h = 3T$', r'$t = 24\mathrm{h} = 3T$'),
    # … nhưng đúng là đơn vị thì vẫn bọc
    (r'$\tau = 7200 s = 2 h$', r'$\tau = 7200\mathrm{s} = 2\mathrm{h}$'),
    ('$t = 120$ min $= 2$ h', r'$t = 120\mathrm{min} = 2\mathrm{h}$'),
    ('$x = 500 mA = 0,5 A$', r'$x = 500\mathrm{mA} = 0,5\mathrm{A}$'),
    ('$V = 2000 cm^3 = 2 l$', r'$V = 2000\mathrm{cm}^3 = 2\mathrm{l}$'),
    ('$B = 2 Wb/m^2 = 2 T$', r'= 2\mathrm{T}$'),
    (r'$I = \frac{U}{R} = 2A$', r'= 2\mathrm{A}$'),
    ('$I = 2 A (1)$', r'$I = 2\mathrm{A} (1)$'),              # (1) là số thứ tự phương trình
    ('$t = 5 s (t > 0)$', r'$t = 5\mathrm{s} (t > 0)$'),
    ('$I = 2A$', r'$I = 2\mathrm{A}$'),
    ('$q = 2C$', r'$q = 2\mathrm{C}$'),
    ('$B = 0,5T$', r'$B = 0,5\mathrm{T}$'),
    ('$U = 12V$', r'$U = 12\mathrm{V}$'),
    ('$t = 2h$', r'$t = 2\mathrm{h}$'),
    ('$h = 5m$', r'$h = 5\mathrm{m}$'),
    ('$Q = 630000 J = 630 kJ$', r'$Q = 630000\mathrm{J} = 630\mathrm{kJ}$'),
    ('$I = 500 mA = 0,5 A$', r'$I = 500\mathrm{mA} = 0,5\mathrm{A}$'),
    ('Nhiệt lượng Q = mcΔt = 2.4200.(100 − 25) = 630000 J = 630 kJ.',
     r'$Q = mc\Delta t = 2.4200.(100 - 25) = 630000\mathrm{J} = 630\mathrm{kJ}$'),
    # ── L2. Kí hiệu độ ───────────────────────────────────────────────────────────
    ('$t = 27^0C$', r'$t = 27^\circ\mathrm{C}$'),
    ('$t = 27^oC$', r'$t = 27^\circ\mathrm{C}$'),
    ('$27^{0}C$', r'$27^\circ\mathrm{C}$'),
    (r'$100^0\text{C}$', r'$100^\circ\mathrm{C}$'),
    (r'$t = 27\,^\circ\text{C}$', r'$t = 27^\circ\mathrm{C}$'),
    (r'$t=27\text{ }^{\text{o}}\text{C}$', r'$t=27^\circ\mathrm{C}$'),
    ('$t = 27 °C$', r'$t = 27^\circ\mathrm{C}$'),
    (r'$t = 27\,\si{\celsius}$', r'$t = 27^\circ\mathrm{C}$'),
    (r'$\alpha = 30^0$', r'$\alpha = 30^\circ$'),
    (r'$\sin 30^0 = 0,5$', r'$\sin 30^\circ = 0,5$'),
    (r'$\cos 60^o$', r'$\cos 60^\circ$'),
    ('$10^0$', '='),                                     # 10 mũ 0, không phải 10 độ
    ('$2^0 = 1$', '='),
    # ── L3. Kí hiệu hạt nhân ─────────────────────────────────────────────────────
    ('Hạt nhân ²³⁵₉₂U phân hạch', r'${}^{235}_{92}\mathrm{U}$'),
    ('Hạt nhân ₉₂²³⁵U có 92 proton', r'${}^{235}_{92}\mathrm{U}$'),
    ('hạt α là ⁴₂He', r'${}^4_{2}\mathrm{He}$'),
    ('electron ⁰₋₁e', r'${}^0_{-1}e$'),                  # ⁰ không phải dấu độ
    ('tia ⁶⁰Co phát ra', r'${}^{60}\mathrm{Co}$'),
    ('đồng vị ¹⁴C', r'${}^{14}\mathrm{C}$'),
    (r'$^{235}_{92}\text{U} + ^1_0n$', [r'{}^{235}_{92}\mathrm{U}', r'{}^1_0n']),
    (r'tia $\beta^+$ và $\beta^-$', [r'$\beta^+$', r'$\beta^-$']),
    # ── L4. Công thức gõ bằng kí hiệu Unicode ─────────────────────────────────────
    ('x = Acos(ωt + φ)', r'$x = A\cos(\omega t + \varphi)$'),
    ('v = v₀ + at', r'$v = v_{0} + at$'),
    ('Áp dụng p₁V₁ = p₂V₂ ⇒ V₂ = p₁V₁/p₂ = 4 lít.',
     r'$p_{1}V_{1} = p_{2}V_{2} \Rightarrow V_{2} = p_{1}V_{1}/p_{2} = 4$ lít'),
    ('Lực F⃗ = ma⃗', r'$\vec{F} = m\vec{a}$'),         # chỉ a mang mũi tên, không phải \vec{ma}
    ('Z = √(R² + (Z_L − Z_C)²)', r'$Z = \sqrt{R^2 + (Z_L - Z_C)^2}$'),
    ('$∆l = 2 cm$', r'$\Delta l = 2\mathrm{cm}$'),       # Unicode nằm SẴN trong $
    ('$R = 10 Ω$', r'\Omega$'),
    ('$λ = 0,5 μm$', r'$\lambda = 0,5\mu\mathrm{m}$'),
    ('$v₀ = 5 m/s$', r'$v_{0} = 5\mathrm{m/s}$'),
    ('$x² + y²$', '$x^2 + y^2$'),
    ('𝑥 = 𝐴cos(𝜔𝑡 + 𝜑)', ('!', r'\omegat')),            # chữ Toán in nghiêng Unicode
    # ── L5. SỐ MŨ + đơn vị dính chữ / sau π / đơn vị ghép ─────────────────────────
    (r'$v = 20\pi cm/s$', r'$v = 20\pi\mathrm{cm/s}$'),
    (r'$\omega = 4\pi rad/s$', r'$\omega = 4\pi\mathrm{rad/s}$'),
    (r'$a = 80\pi^2 cm/s^2$', r'$a = 80\pi^2\mathrm{cm/s}^2$'),
    (r'$x = 5\cos(4\pi t) cm$', r'$x = 5\cos(4\pi t)\mathrm{cm}$'),
    (r'$i = 2\cos(100\pi t) A$', r'$i = 2\cos(100\pi t)\mathrm{A}$'),
    (r'$u = 220\sqrt{2}\cos(100\pi t) V$', r'\cos(100\pi t)\mathrm{V}$'),
    ('$x = 10 + 5t (m)$', r'$x = 10 + 5t \mathrm{(m)}$'),
    (r'$M = F\cdot d = 10 N\cdot m$', r'$M = F\cdot d = 10\mathrm{N.m}$'),
    ('$λ = 0,5 μm$; $C = 5 µF$', [r'$\lambda = 0,5\mu\mathrm{m}$', r'$C = 5\mu\mathrm{F}$']),
    ('$f(x) = 2x (m + 1)$', '='),
    ('$v = 20 cm/s$', r'$v = 20\mathrm{cm/s}$'),
    ('$a = 2 cm/s^2$', r'$a = 2\mathrm{cm/s}^2$'),
    (r'$\lambda = 0,6 \mu m$', r'$\lambda = 0,6\mu\mathrm{m}$'),
    (r'$C = 10 \mu F$', r'$C = 10\mu\mathrm{F}$'),
    ('$g = 10 m/s^2$', r'$g = 10\mathrm{m/s}^2$'),
    (r'$\rho = 1000 kg/m^3$', r'$\rho = 1000\mathrm{kg/m}^3$'),
    ('$I = 10^{-12} W/m^2$', r'$I = 10^{-12}\mathrm{W/m}^2$'),
    ('$c = 4200 J/(kg.K)$', r'$c = 4200\mathrm{J/(kg.K)}$'),
    ('$10^5 Pa$', r'$10^5\mathrm{Pa}$'),
    ('$10^{-3} m^3$', r'$10^{-3}\mathrm{m}^3$'),
    ('$2.10^{-6} C$', r'$2.10^{-6}\mathrm{C}$'),
    ('$3.10^8 m/s$', r'$3.10^8\mathrm{m/s}$'),
    ('$6,02.10^{23} mol^{-1}$', r'$6,02.10^{23}\mathrm{mol}^{-1}$'),
    ('$9.10^9 N.m^2/C^2$', r'$9.10^9\mathrm{N.m}^2/\mathrm{C}^2$'),
    ('$6,67.10^{-11} Nm^2/kg^2$', r'$6,67.10^{-11}\mathrm{Nm}^2/\mathrm{kg}^2$'),
    ('1 eV = 1,6.10⁻¹⁹ J', r'$1\mathrm{eV} = 1,6.10^{-19}\mathrm{J}$'),
    (r'$W = 3,6 \times 10^{6}\,\mathrm{J}$', r'$W = 3,6.10^6\mathrm{J}$'),
    ('ω = 2π/T = 4π rad/s nên T = 0,5 s.',
     [r'$\omega = 2\pi/T = 4\pi\mathrm{rad/s}$', r'$T = 0,5\mathrm{s}$']),
    ('v_max = ωA = 20π cm/s ≈ 62,8 cm/s.',
     r'$v_{max} = \omega A = 20\pi\mathrm{cm/s} \approx 62,8\mathrm{cm/s}$'),
    # ── L6. Lệnh AIOMT / VPT không hiểu ───────────────────────────────────────────
    (r'$\mathscr{P} = 2kW$', r'$\mathcal{P} = 2\mathrm{kW}$'),
    (r'$\tg\alpha = \dfrac{v_y}{v_x}$', r'$\tan \alpha = \frac{v_y}{v_x}$'),
    (r'$v = \SI{10}{m/s}$', r'$v = 10\mathrm{m/s}$'),
    (r'$\tag{1} F = ma$', r'$F = ma \quad (1)$'),
    (r'$\bm{F}$', r'$\mathbf{F}$'),
    (r'$s = v_0 t + \frac12 a t^2$', r'\frac{1}{2}'),
    (r'$\left\{ \begin{array}{l} x = v_0t \\ y = \dfrac{1}{2}gt^2 \end{array} \right.$',
     r'$\begin{cases} x = v_0t \\ y = \frac{1}{2}gt^2 \end{cases}$'),
    (r'|e_c| = N\left|\frac{\Delta\Phi}{\Delta t}\right| = 100.\frac{5.10^{-4}}{0,01} = 5 V',
     r'= 100.\frac{5.10^{-4}}{0,01} = 5\mathrm{V}$'),        # dòng mở bằng | không phải bảng
    # ── L7. Chữ tiếng Việt giữa công thức ─────────────────────────────────────────
    (r'$v = 5\text{ m/s với } t = 2\text{ s}$', r'$v = 5\mathrm{m/s}$ với $t = 2\mathrm{s}$'),
    (r'$x = 2 \text{ hoặc } x = 3$', '$x = 2$ hoặc $x = 3$'),
    (r'$A \text{ và } B$', '$A$ và $B$'),
    (r'$n = 300\text{ vòng/phút} = 5\text{ vòng/s}$', ['vòng/phút', 'vòng/s', ('!', 'vong')]),
    (r'$m_{\text{nước}} = 2\text{ kg}$', r'$m_{\mathrm{nuoc}} = 2\mathrm{kg}$'),   # chỉ số: bỏ dấu, giữ trong công thức
    # ── L8. Dấu $ đóng của công thức trước bị hiểu là dấu $ mở (25/12/2026) ─────────
    ('Vận tốc $v =$ 5 m/s và $t$ là thời gian', r'Vận tốc $v = 5\mathrm{m/s}$ và $t$ là thời gian'),
    ('$t = 6$ s $= 3T$ nên', r'$t = 6\mathrm{s} = 3T$ nên'),
    ('$v = 5$ m/s $= 18$ km/h', r'$v = 5\mathrm{m/s} = 18\mathrm{km/h}$'),
    ('$a$ $=$ $b$', '$a = b$'),
    ('Với $m = 2$ kg, $v =$ 5 m/s nên $p = mv = 10$ kg.m/s.', [r'$v = 5\mathrm{m/s}$ nên', r'$p = mv = 10\mathrm{kg.m/s}$.']),
    ('A. $x =$ 2 cm. B. $x =$ 3 cm.', r'A. $x = 2\mathrm{cm}$. B. $x = 3\mathrm{cm}$.'),
    ('Ta có $t =$ 6 s $= 3T$ nên $T = 2$ s.', r'$t = 6\mathrm{s} = 3T$ nên $T = 2\mathrm{s}$.'),
    ('$F = ma$; $F =$ 10 N; $n =$ 5 lần', [r'$F = 10\mathrm{N}$;', '$n = 5$ lần']),
    ('v = \\frac{s}{t} ⇒ $v = 5 m/s$', [r'$v = \frac{s}{t} \Rightarrow$', r'$v = 5\mathrm{m/s}$']),
    ('Lấy g = 10 m/s^2 ⇒ $P = mg = 20$ N.', [r'Lấy $g = 10\mathrm{m/s}^2 \Rightarrow$', r'$P = mg = 20\mathrm{N}$.']),
    ('\\frac{T_1}{T_2} = 2 ⇒ $T_1 = 2T_2$ và $p_1 = 2p_2$', '$T_1 = 2T_2$ và $p_1 = 2p_2$'),
    # khối $$…$$ nằm cùng dòng với công thức thường
    ('$$W = 5\\text{ J}$$ với $m = 100$ g.', r'$W = 5\mathrm{J}$ với $m = 100\mathrm{g}$.'),
    ('thì $$F = ma = 6\\text{ N}$$ => Chọn C, còn $P = 20$ N.', r'$F = ma = 6\mathrm{N}$ => Chọn C, còn $P = 20\mathrm{N}$.'),
    ('$$a = 2$$ $$b = 3$$ và $c = 5$ cm.', r'$a = 2$ $b = 3$ và $c = 5\mathrm{cm}$.'),
    ('gia tốc $a = 2$ m/s² ($a > 0$) nên $F = 4$ N.', [r'($a > 0$) nên $F = 4\mathrm{N}$', ('!', '( a')]),
    ('thể tích $V = 2$ m³ ($p$ không đổi) nên $T = 300$ K', r'($p$ không đổi) nên $T = 300\mathrm{K}$'),
    ('$A$ $= 5$ cm và $B$ $= 3$ cm', [r'$A = 5\mathrm{cm}$ và', r'$B = 3\mathrm{cm}$']),
]

# Đường PDF (không có AIOMT): công thức phải hạ xuống chữ đọc được, không lộ lệnh LaTeX
PLAIN = [r'$S = 4A = 20\text{ cm}$', r'$t = 27^\circ\text{C}$', r'${}^{235}_{92}\text{U}$',
         r'$v = 20\pi\text{ cm/s}$', r'$\begin{cases} x = v_0t \\ y = \frac{1}{2}gt^2 \end{cases}$']
# (vào, ra đúng từng chữ) — 31/12/2026
PLAIN_DUNG = [
    # Mũi tên: luật bỏ \right từng ăn mất đầu \rightarrow ("a arrow b"), \to không có trong bảng ("A to B")
    (r'$a \rightarrow b$', 'a → b'), (r'$A \to B$', 'A → B'), (r'$a \longrightarrow b$', 'a → b'),
    (r'$a \leftarrow b$', 'a ← b'), (r'$a \leftrightarrow b$', 'a ↔ b'), (r'$p \Rightarrow q \Leftrightarrow r$', 'p ⇒ q ⇔ r'),
    (r'$v \to 0$ khi $t \rightarrow \infty$', 'v → 0 khi t → ∞'), (r'(1)$\to$(2)$\rightarrow$(3)', '(1)→(2)→(3)'),
    (r'${}^{210}_{84}\text{Po} \to {}^{4}_{2}\text{He} + {}^{206}_{82}\text{Pb}$', '²¹⁰₈₄Po → ⁴₂He + ²⁰⁶₈₂Pb'),
    # … mà \left, \right, \big… đứng một mình thì vẫn bỏ
    (r'$\left( x \right)$', '( x )'), (r'$F\left(1 + \frac{a}{b}\right)$', 'F(1 + a/b)'), (r'$\left|x\right| \leq 5$', '|x| ≤ 5'),
    (r'$2\left[a \rightarrow b\right]$', '2[a → b]'), (r'$\big( x \big)$', '( x )'), (r'$\Bigg( x \Bigg)$', '( x )'),
    (r'$\bigl( x \bigr)$', '( x )'), (r'$\Biggl[ x \Biggr]$', '[ x ]'),
    # Tên khác của ≤ ≥ ≠ (AI hay viết, bộ vẽ của PDF không hiểu \le, \ge): từng in "v ge 1500" ra PDF
    (r'$|F_1 - F_2| \le F \le F_1 + F_2$', '|F₁ - F₂| ≤ F ≤ F₁ + F₂'), (r'$v \ge 1500$', 'v ≥ 1500'), (r'$x \ne 0$', 'x ≠ 0'),
    (r'$a \leq b \geq c \neq d$', 'a ≤ b ≥ c ≠ d'),
    # … kể cả khi lệnh sau đứng sát, không có dấu cách
    (r'$\text{A}\to\text{B}$', 'A→B'), (r'$\vec{E}_1\uparrow\uparrow\vec{E}_2$', 'E⃗₁↑↑E⃗₂'), (r'$\vec{E}_1 \uparrow\downarrow \vec{E}_2$', 'E⃗₁ ↑↓ E⃗₂'),
    (r'$0\le t\le\dfrac{T}{4}$', '0≤ t≤T/4'), (r'$\varphi\ne\pi$', 'φ≠π'), (r'$a\rightarrow\vec{F}$', 'a→F⃗'),
    # Chỉ số, số mũ rỗng: từng văng TypeError (đề "Moment lực, cân bằng của vật rắn", câu 5 ý b)
    (r'b) Lực $\vec{F}_{}$ có xu hướng làm thanh AB quay', 'b) Lực F⃗ có xu hướng làm thanh AB quay'),
    (r'$v^{}$', 'v'), (r'$v_{ }$', 'v'), (r'$x_{}^{}$', 'x'), (r'$x_{}^{2}$', 'x²'), (r'$x_{0}^{\,}$', 'x₀'), (r'$a_{}+b^{}$', 'a+b'),
    (r'${}^{14}_{6}\text{C}$', '¹⁴₆C'), (r'$v_{max} = v_0^2$', 'v_max = v₀²'),
    # Phân số, căn, vectơ có ngoặc nhọn bên trong: từng in "a_khô = fracvt_khô", "sqrt2h/g", "vecF₁₃"
    (r'a_{khô} = \frac{v}{t_{khô}} = \frac{v}{5}', 'a_khô = v/t_khô = v/5'),
    (r'v_{AC} = \frac{s_{AB} + s_{BC}}{t_{AB} + t_{BC}} = 28,8\text{km/h}', 'v_AC = (s_AB + s_BC)/(t_AB + t_BC) = 28,8km/h'),
    (r'\sqrt{P^2 + F_{\text{gió}}^2}', '√(P² + F_gió²)'), (r'\sqrt{\frac{2h}{g}}', '√(2h/g)'), (r'\frac{35}{10^{-3}}', '35/10⁻³'),
    (r'\vec{F_{13}} + \vec{F_1}', 'F⃗₁₃ + F⃗₁'), (r'\overrightarrow{F_{hl}}', 'F⃗_hl'), (r'\frac{\frac{a}{b_{1}}}{c}', '(a/b₁)/c'),
    (r'\frac{{{v}_{0}}}{1{,}5}', 'v₀/1,5'), (r'\frac{{}^{14}_{6}C}{2}', '¹⁴₆C/2'), (r'\sqrt[3]{x_{0} + 1}', '∛(x₀ + 1)'),
    (r'\frac12 mv^2 = \frac1{2}m\sqrt2', '1/2 mv² = 1/2m√2'), (r'\varphi = \frac{\pi}2', 'φ = (π)/2'), (r'\vec F = \vec 0', 'F⃗ = 0⃗'),
    (r'k \in \{0; 1\}, \frac{a}{b_{1}}', 'k ∈ 0; 1, a/b₁'), (r'\frac{v_0^2}{2g}', 'v₀²/2g'), (r'\frac{a}{\sqrt{b}}', 'a/(√b)'),
    # Phân số trên số mũ: "2⁻t/T", "A¹/3" đọc ra số khác
    (r'N = N_0 \cdot 2^{-\frac{t}{T}} = N_0e^{-\lambda t}', 'N = N₀ · 2^(-t/T) = N₀e^(-λt)'), (r'R = R_0A^{\frac{1}{3}}', 'R = R₀A^(1/3)'),
    (r'x = Ae^{(-\omega t)}', 'x = Ae^(-ωt)'), (r'27^{\circ\text{C}} + 10^{-19} + \text{Fe}^{3+}', '27°C + 10⁻¹⁹ + Fe³⁺'),
    # Tên lệnh khác từng in ra chữ
    (r'$p \implies q \iff r$', 'p ⇒ q ⇔ r'), (r'$\vec P$, $\mathcal{P}$, $\ell$, $\lvert q\rvert$', 'P⃗, P, ℓ, |q|'),
    (r'\overline{v^2} \ne \overline{v}^2', 'v̅²̅ ≠ v̅²'), (r'\overline{\Delta T}', 'Δ̅T̅'), (r'e + \tilde{\nu}', 'e + ν̃'), (r"v' = v^{\prime}", 'v′ = v′'),
    (r'\begin{cases} \sin\alpha = \frac{r}{2l} \\ T = 2 \end{cases}', 'sinα = r/2l; T = 2'),
    (r'\begin{aligned} Q &= mc\Delta t \\ &= 5\text{ J} \end{aligned}', 'Q = mcΔt = 5 J'),
]
# Tên lệnh không bao giờ được in ra thành chữ
TEN_LENH = re.compile(r'[\\$]|(?<![A-Za-zÀ-ỹ])(?:(?:up|down|(?:long)?(?:left|right){0,2})arrow|to|le|ge|ne|implies|iff|[dt]?frac|sqrt|vec|over(?:line|rightarrow)|'
                      r'tilde|widehat|math(?:rm|bf|cal|scr|bb)|begin|end|quad|[lc]?dots|ell|[lr]vert|prime|xrightarrow)(?![A-Za-zÀ-ỹ])')


def _ghep(rd, sau):
    """Công thức ngẫu nhiên → (LaTeX, giá trị, có phải tổng không)."""
    if sau == 0 or rd.random() < .15:
        if rd.random() < .3:
            so = rd.choice(['2', '10', '0,5', '1{,}5'])
            return so, float(so.replace('{', '').replace('}', '').replace(',', '.')), False
        ten = rd.choice(list(BIEN))
        mu = rd.choice(['', '', '^2', '^{3}', '^{-1}'])
        return ten + mu, BIEN[ten][1] ** float(mu.strip('^{}') or 1), False
    a, b, loai = _ghep(rd, sau - 1), _ghep(rd, sau - 1), rd.choice('ffsstn')
    if loai == 'f':
        return rd.choice([r'\frac', r'\dfrac']) + '{%s}{%s}' % (a[0], b[0]), a[1] / b[1], False
    if loai == 's':
        return r'\sqrt{%s}' % a[0], math.sqrt(a[1]), False
    if loai == 't':
        return a[0] + ' + ' + b[0], a[1] + b[1], True
    return r' \cdot '.join(r'\left(%s\right)' % x[0] if x[2] else x[0] for x in (a, b)), a[1] * b[1], False


BIEN = {'a': ('a', 2.0), r'\alpha': ('α', 1.7), 't_{1}': ('t₁', 7.0), r't_{\text{khô}}': ('t_khô', 13.0), 's_{AB}': ('s_AB', 17.0),
        r'F_{\mathrm{ms}}': ('F_ms', 19.0), r'\omega_{0}': ('ω₀', 1.9)}


def _tinh(chu):
    """Chữ in ra → số. Còn sót chữ lạ (tên lệnh, ngoặc nhọn…) thì eval ném lỗi."""
    for ten, so in sorted(BIEN.values(), key=lambda x: -len(x[0])):
        chu = chu.replace(ten, '(%s)' % so)
    chu = re.sub(r'(\d),(\d)', r'\1.\2', chu).replace('·', '*').replace('⁻¹', '**-1').replace('²', '**2').replace('³', '**3')
    return eval(re.sub(r'√(\([\d.]+\)|[\d.]+)((?:\*\*-?\d)?)', r'sqrt(\1\2)', chu).replace('√', 'sqrt'), {'sqrt': math.sqrt, '__builtins__': {}})


def _one(out, src, exp):
    if exp == '=':
        return out == src
    if isinstance(exp, tuple):
        return exp[1] not in out
    if isinstance(exp, list):
        return all(_one(out, src, e) for e in exp)
    return exp in out


bad = n = 0
print('── 1. Bất biến trên danh mục ──')
by_kind = {}
for tag, kind, text in items():
    out, probs = invariants(text, kind)
    n += 1
    by_kind.setdefault(kind, [0, 0])
    by_kind[kind][0] += 1
    if probs:
        bad += 1
        by_kind[kind][1] += 1
        print(f'  FAIL  [{tag} {kind}] {text}\n          → {out}\n          !! ' + ' · '.join(probs))
for k in sorted(by_kind):
    print(f'  dạng {k}: {by_kind[k][0] - by_kind[k][1]}/{by_kind[k][0]} đạt')

print('── 2. Kỳ vọng tường minh L1–L8 ──')
for src, exp in CASES:
    out, probs = invariants(src, 'T')
    ok = _one(out, src, exp) and not probs
    n += 1
    if not ok:
        bad += 1
        print(f'  FAIL  {src!r}\n          → {out!r}   (cần: {exp!r})' + (' !! ' + ' · '.join(probs) if probs else ''))
print(f'  {len(CASES)} ca')
n += 1
if P('| a | $x^2$ | b |') != '| a | $x^2$ | b |':        # dòng bảng Markdown thật giữ nguyên
    bad += 1
    print('  FAIL  dòng bảng Markdown bị đổi')

print('── 2b. Ghép ngẫu nhiên công thức + chữ nối: không thừa dấu $, không mất dấu tiếng Việt ──')
_SP = ['$v$', '$v = 5$', '$v =$', '$= 5$', '$= 3T$', r'$\lambda$', r'$\frac{a}{b}$', '$10^5$', '$=$', '$x^2$']
_NOI = [' ', ' và ', ' m ', ' = ', ' là 5 m/s và ', ' = 5 cm ', ' 5 m ', ' s ', ' bằng 2 ', ' m = ']
m0 = 0
for a in _SP:
    for n1 in _NOI:
        for b in _SP:
            for n2 in ('', ' m/s', ' và $t$', ' s $= 2$ h'):
                src = 'Vận tốc ' + a + n1 + b + n2
                out = P(src)
                m0 += 1
                left = re.sub(r'\$[^$\n]+\$', ' ', out)
                probs = []
                if '$' in left or '$$' in out:
                    probs.append('thừa / lệch dấu $')
                if out.count('và') != src.count('và') or out.count('là') != src.count('là'):
                    probs.append('chữ tiếng Việt mất dấu')
                if P(out) != out:
                    probs.append('chạy lần 2 khác')
                n += 1
                if probs:
                    bad += 1
                    if bad <= 25:
                        print(f'  FAIL  {src!r} → {out!r} !! ' + ' · '.join(probs))
print(f'  {m0} câu ghép')

print('── 2c. Cổng chất lượng thấy dấu $ thừa dù tổng số dấu chẵn ──')
for t, co in ((r'$\Delta t = 1,5\mathrm{s} = 1,5\mathrm{T}$$$', True), ('Vận tốc $$v = 5 m/s va $t$ là', True),
              ('$a$$b$ và $c$', False), ('$$x = 1 + y$$ $$y = 2x$$', False), ('Giá 5 nghìn, không có công thức', False)):
    n += 1
    if any(w == 'dấu $ thừa' for _, w, _ in pg.doc_problems([t])) != co:
        bad += 1
        print(f'  FAIL  {t!r}: {"phải báo" if co else "báo oan"}')

print('── 3. Đường PDF: không lộ lệnh LaTeX ──')
for src in PLAIN:
    out = latex_to_plain(src)
    ok = '\\' not in out and '$' not in out
    n += 1
    if not ok:
        bad += 1
        print(f'  FAIL  {src!r} → {out!r}')

for src, exp in PLAIN_DUNG:
    try:
        out = latex_to_plain(src)
    except Exception as e:                       # noqa: BLE001
        out = 'NGOẠI LỆ: %r' % e
    n += 1
    if out != exp:
        bad += 1
        print(f'  FAIL  {src!r} → {out!r}   (cần: {exp!r})')
for tag, kind, text in items():                  # cả danh mục: không văng lỗi, không lộ mã, mũi tên và dấu so sánh không in ra chữ
    try:
        out = latex_to_plain(text)
    except Exception as e:                       # noqa: BLE001
        out = '\\ NGOẠI LỆ: %r' % e
    n += 1
    if TEN_LENH.search(out):
        bad += 1
        print(f'  FAIL  [{tag} {kind}] {text}\n          → {out}')
rd, sai = random.Random(2026), 0
for _ in range(3000):                            # phân số, căn lồng nhau: thiếu một cặp ngoặc tròn là ra số khác
    src, dung, _tong = _ghep(rd, rd.choice([1, 2, 3, 4]))
    out = latex_to_plain(src)
    n += 1
    try:
        dat = abs(_tinh(out) - dung) <= 1e-9 * abs(dung)
    except Exception:                            # noqa: BLE001
        dat = False
    if not dat:
        bad, sai = bad + 1, sai + 1
        if sai <= 5:
            print(f'  FAIL  {src!r} → {out!r}: tính lại không ra {dung}')
print(f'  3000 công thức lồng nhau ghép ngẫu nhiên: {sai} cái chữ in ra khác giá trị')

print('── 4. Trang PDF thật ──')
import fitz                                      # noqa: E402
from core.document_model import Document, Question, Section   # noqa: E402
from core.exporter import export_pdf             # noqa: E402

DE = [r'Ta có a = \frac{v}{t_{1}} ⇒ F = ma ⇔ x ∈ (0; 5), a ∥ b, ✓ ✗ ☑, 𝐹 = 𝑚𝑎', r'\vec{F} = \vec{F_{1}} + m\vec{a}, \overline{T}',
      r'$v \le 5$, $p \implies q$, $r_1 = \sqrt2 r_2$, $\varphi = \frac{\pi}2$, $\begin{cases} x = 1 \\ y = 2 \end{cases}$, $\lvert q\rvert = 2$']
CAU = 'Pha dao động tại thời điểm t là đại lượng đặc trưng cho trạng thái của vật trong quá trình dao động'
BANG = f'| Đại lượng | Ý nghĩa | Đơn vị |\n|---|---|---|\n| $(\\omega t + \\varphi)$ | {CAU} | rad |\n| x | {CAU}, ô cao hơn một trang {"dài " * 900}hết ô | cm |'
SO = '| t (s) | 0 | 1 |\n|---|---|---|\n| v (m/s) | 971 | 972 |'
d = Document(title='Đề ⇒ thử')
d.sections = [Section(id='s1', type='ly_thuyet', label='I. Lý thuyết ⇔', intro=r'Lực $F = \frac{k|q_1 q_2|}{r^2}$ ⇒ tỉ lệ nghịch, \frac{a}{b_{1}}', questions=[]),
              Section(id='s1b', type='ly_thuyet', label='Bảng', intro='Trước bảng.\n' + BANG + '\nSau bảng.\n' + SO, questions=[]),
              Section(id='s2', type='tu_luan', label='II', questions=[
                  Question(id=f'q{i}', number=i + 1, text=t, ai_solution=t, show_solution=True) for i, t in enumerate(DE)])]
with tempfile.TemporaryDirectory() as tam:
    export_pdf(d, os.path.join(tam, 'de.pdf'), True, {'teacher_name': 'GV', 'school_name': 'Trường'})
    with fitz.open(os.path.join(tam, 'de.pdf')) as f:
        chu = ''.join(t.get_text() for t in f)
        rong = [c[0] for t in f for doan in t.get_texttrace() for c in doan['chars'] if c[1] == 0 or c[0] in (0, 0xFFFD)]
for ten, dat in (('không có ô trống', not rong), ('tiêu đề, nhãn phần, đề, lời giải đều in được ⇒ ⇔', chu.count('⇒') >= 4 and chu.count('⇔') >= 3),
                 ('∈ ∥ ✓ ✗ ☑ in được, chữ nghiêng toán học về chữ thường', all(c in chu for c in '∈∥✓✗☑') and 'F = ma' in chu and '𝐹' not in chu),
                 ('mũi tên vectơ, gạch trung bình', all(re.search(x, chu) for x in ('F\\s*\u20d7', 'a\\s*\u20d7', 'T\\s*\u0305'))),
                 ('phân số quên dấu $ in ra phân số', 'v/t₁' in chu and 'a/b₁' in chu), ('hệ phương trình', 'x = 1; y = 2' in chu),
                 ('≤, ⇒, căn 2, trị tuyệt đối trong công thức vẽ thành hình', not re.search('[≤]|v 5|r₂|q', chu.split('II')[-1].replace('Lý', ''))),
                 ('bảng chữ dài: đủ chữ trong ô, có xuống dòng, không còn dấu |', re.sub(r'\s+', ' ', chu).count(CAU) == 2 and CAU not in chu and 'hết ô' in chu and
                  '|' not in chu.split('Trước bảng')[1].split('II')[0]),
                 ('bảng số ngắn vẫn là ảnh', '971' not in chu),
                 ('không còn mã LaTeX, tên lệnh, dấu $ (kể cả lời dẫn của phần)', not TEN_LENH.search(chu))):
    n += 1
    if not dat:
        bad += 1
        print(f'  FAIL  {ten}\n{chu!r}' if ten.startswith('không còn') else f'  FAIL  {ten}')

print(f'\n{n - bad} PASS, {bad} FAIL')
sys.exit(1 if bad else 0)
