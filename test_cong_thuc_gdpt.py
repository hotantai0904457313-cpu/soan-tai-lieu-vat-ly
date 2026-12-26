"""
test_cong_thuc_gdpt.py — công thức Vật lí THPT (CT GDPT 2018) DỄ HỎNG khi xuất Word.

Hai lớp kiểm tra (CLAUDE.md mục 15.11):
  1. BẤT BIẾN cho MỌI dòng của test_data/cong_thuc_gdpt2018.txt (lớp 10–12 + chuyên đề):
     chạy 2 lần ra y hệt · dấu $ đủ cặp · không còn LaTeX rơi ngoài $ · cổng chất lượng
     (page_gate.doc_problems) không báo gì. Dạng F (lớp chữ PDF bẹp) chỉ kiểm không lỗi.
  2. KỲ VỌNG TƯỜNG MINH cho 8 loại lỗi L1–L8: biến ≠ đơn vị, kí hiệu độ, hạt nhân,
     công thức gõ Unicode, đơn vị dính chữ / sau π / đơn vị ghép, lệnh AIOMT–VPT không
     hiểu, chữ tiếng Việt giữa công thức, dấu $ đóng bị hiểu là dấu mở (kèm 4.000 câu ghép).

    python test_cong_thuc_gdpt.py
"""
import os
import re
import sys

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

print(f'\n{n - bad} PASS, {bad} FAIL')
sys.exit(1 if bad else 0)
