# -*- coding: utf-8 -*-
"""Định hướng AI theo sách Vật lí Kết nối tri thức khi giải bài và vẽ hình lời giải.

Thầy chốt 02/01/2027: "khi luồng giải phải định hướng AI chủ đề này thuộc phần nào trong chương trình để nó không tự đoán
vẽ hình và vận dụng công thức phù hợp với nội dung học sinh học". App (mã, không phải AI) làm ba việc:

  B1. Nhận BÀI HỌC của từng câu (nhan_bai): chữ của câu, tên phần, tên tài liệu, và bài của các câu chung quanh. Không đủ
      căn cứ thì để trống, không đoán bừa. Phạm vi Thầy chọn ở nút Phạm vi thắng mọi phép đoán.
  B2. Ghi vào lời hỏi AI (khoi): câu nào thuộc lớp, chương, bài nào; công thức của bài ấy trong sách; phần học sinh chưa học.
      Cả đề học tới đâu lấy theo bài xa nhất trong đề. Nhận nhầm bài thì AI vẫn phải giải đúng đề (ghi rõ trong lời dặn).
  B3. Loại hình được vẽ (loai_hinh): theo chữ của đề trước, theo bài sau. Không có loại nào hợp thì không xin hình; AI khai
      loại khác thì hinh_giai bác. Lực đặt ở những điểm khác nhau của một vật luôn là loại "thanh", không bao giờ "vecto".

Sửa bảng BAI_HOC thì đối chiếu sách; công thức viết kiểu lời giải của app ($…$, đơn vị trong \\text{}).
"""
import re
import unicodedata

from core import bai_sgk
from core.chuong_trinh import CHUONG_TRINH, MODE_CT, MODE_CUSTOM, _find_chapter_index

# Chương của sách: (bài đầu, bài cuối, tên); thứ tự trùng với id '10.1', '10.2'… của core/chuong_trinh.py
CHUONG = {
    10: [(1, 3, 'Mở đầu'), (4, 12, 'Động học'), (13, 22, 'Động lực học'), (23, 27, 'Năng lượng, công, công suất'),
         (28, 30, 'Động lượng'), (31, 32, 'Chuyển động tròn'), (33, 34, 'Biến dạng của vật rắn. Áp suất chất lỏng')],
    11: [(1, 7, 'Dao động'), (8, 15, 'Sóng'), (16, 21, 'Điện trường'), (22, 26, 'Dòng điện. Mạch điện')],
    12: [(1, 7, 'Vật lí nhiệt'), (8, 13, 'Khí lí tưởng'), (14, 20, 'Từ trường'), (21, 25, 'Vật lí hạt nhân')],
}
_LA_MA = ('I', 'II', 'III', 'IV', 'V', 'VI', 'VII')

# bài → (nội dung, công thức học sinh học ở bài đó · các loại hình hay dùng khi đề của bài cần dựng vectơ)
BAI_HOC = {
    'L10-B01': (r'đối tượng của Vật lí, phương pháp thực nghiệm, phương pháp mô hình', ()),
    'L10-B02': (r'quy tắc an toàn, kí hiệu cảnh báo, dùng đúng thang đo của thiết bị', ()),
    'L10-B03': (r'$\overline{A} = \frac{A_1 + A_2 + ... + A_n}{n}$; $\Delta A = \overline{\Delta A} + \Delta A_{dc}$; $\delta A = \frac{\Delta A}{\overline{A}}.100\%$; tổng, hiệu thì cộng '
                r'sai số tuyệt đối, tích, thương thì cộng sai số tỉ đối; viết kết quả $A = \overline{A} \pm \Delta A$', ()),
    'L10-B04': (r'độ dịch chuyển $\vec{d}$ nối vị trí đầu với vị trí cuối, quãng đường $s$ là độ dài đường đi; $s = d$ khi đi thẳng một chiều; cộng độ dịch chuyển theo vectơ', ('vecto',)),
    'L10-B05': (r'tốc độ trung bình $v = \frac{s}{t}$; vận tốc trung bình $\vec{v} = \frac{\vec{d}}{t}$; tổng hợp vận tốc $\vec{v}_{13} = \vec{v}_{12} + \vec{v}_{23}$', ('vecto',)),
    'L10-B06': (r'đo thời gian bằng đồng hồ hiện số và cổng quang điện, $v = \frac{s}{t}$, tính sai số', ()),
    'L10-B07': (r'đồ thị $d - t$: độ dốc là vận tốc $v = \frac{\Delta d}{\Delta t}$; đoạn nằm ngang là đứng yên; dốc xuống là đi ngược chiều dương', ()),
    'L10-B08': (r'$\vec{a} = \frac{\Delta\vec{v}}{\Delta t}$; nhanh dần khi $a$, $v$ cùng dấu, chậm dần khi trái dấu', ()),
    'L10-B09': (r'$v = v_0 + at$; $d = v_0t + \frac{1}{2}at^2$; $v^2 - v_0^2 = 2ad$; đồ thị $v - t$: độ dốc là gia tốc, diện tích dưới đồ thị là độ dịch chuyển', ()),
    'L10-B10': (r'$v = gt$; $s = \frac{1}{2}gt^2$; $v^2 = 2gs$; quãng đường trong giây cuối là hiệu hai quãng đường', ()),
    'L10-B11': (r'$g = \frac{2s}{t^2}$, đo bằng cổng quang điện, tính sai số', ()),
    'L10-B12': (r'tách thành hai chuyển động thành phần. Ném ngang: $v_x = v_0$, $v_y = gt$, $t = \sqrt{\frac{2h}{g}}$, $L = v_0t$. Ném xiên: $v_{0x} = v_0\cos\alpha$, $v_{0y} = v_0\sin\alpha$, '
                r'$H = \frac{v_0^2\sin^2\alpha}{2g}$, $L = \frac{v_0^2\sin2\alpha}{g}$', ('nem',)),
    'L10-B13': (r'quy tắc hình bình hành $\vec{F} = \vec{F}_1 + \vec{F}_2$, $F^2 = F_1^2 + F_2^2 + 2F_1F_2\cos\alpha$; vật cân bằng khi tổng các lực bằng $\vec{0}$; phân tích lực theo hai phương vuông góc',
                ('vecto', 'treo', 'nghieng')),
    'L10-B14': (r'hợp lực bằng $\vec{0}$ thì vật đứng yên hoặc chuyển động thẳng đều; quán tính', ('vecto',)),
    'L10-B15': (r'$\vec{a} = \frac{\vec{F}}{m}$ với $\vec{F}$ là hợp lực; khối lượng đo mức quán tính; kết hợp các công thức chuyển động biến đổi đều', ('vecto', 'nghieng')),
    'L10-B16': (r'$\vec{F}_{AB} = -\vec{F}_{BA}$: cùng giá, ngược chiều, cùng độ lớn, đặt vào hai vật khác nhau nên không cân bằng nhau', ()),
    'L10-B17': (r'$P = mg$, đặt ở trọng tâm, hướng xuống; lực căng $\vec{T}$ dọc theo dây; vật treo cân bằng thì $T = P$', ('treo', 'vecto')),
    'L10-B18': (r'$F_{ms} = \mu N$, không phụ thuộc diện tích tiếp xúc và tốc độ; lực ma sát nghỉ cân bằng với ngoại lực song song mặt tiếp xúc, có giá trị cực đại', ('vecto', 'nghieng')),
    'L10-B19': (r'lực cản ngược chiều chuyển động, tăng theo tốc độ; lực cản cân bằng với trọng lực thì vật đạt tốc độ giới hạn; lực nâng của chất lưu, lực đẩy Archimedes $F_A = \rho gV$', ('vecto',)),
    'L10-B20': (r'vẽ các lực, chọn $Ox$ theo hướng chuyển động, $Oy$ vuông góc; $Ox$: $\sum F_x = ma$, $Oy$: $\sum F_y = 0$, kết hợp $F_{ms} = \mu N$', ('nghieng', 'vecto', 'treo')),
    'L10-B21': (r'moment lực $M = F.d$, $d$ là cánh tay đòn (khoảng cách từ trục quay đến giá của lực); quy tắc moment: tổng moment làm quay thuận chiều kim đồng hồ bằng tổng moment làm quay ngược chiều; '
                r'ngẫu lực $M = F.d$ với $d$ là khoảng cách giữa hai giá; vật rắn cân bằng khi tổng các lực bằng 0 và tổng moment đối với một trục bất kì bằng 0', ('thanh',)),
    'L10-B22': (r'hai lực đồng quy: quy tắc hình bình hành; hai lực song song cùng chiều: $F = F_1 + F_2$, giá của hợp lực nằm giữa, $\frac{F_1}{F_2} = \frac{d_2}{d_1}$, $d_1 + d_2 = d$', ('thanh', 'vecto')),
    'L10-B23': (r'$A = Fs\cos\alpha$; công phát động khi $\alpha < 90^\circ$, công cản khi $\alpha > 90^\circ$; năng lượng chuyển hoá và bảo toàn', ()),
    'L10-B24': (r'$\mathcal{P} = \frac{A}{t}$; lực cùng hướng chuyển động thì $\mathcal{P} = Fv$', ()),
    'L10-B25': (r'$W_đ = \frac{1}{2}mv^2$; $W_t = mgh$ (theo mốc thế năng); công của hợp lực bằng độ biến thiên động năng', ()),
    'L10-B26': (r'$W = W_đ + W_t = \frac{1}{2}mv^2 + mgh$ không đổi khi vật chỉ chịu trọng lực; có ma sát, lực cản thì độ giảm cơ năng bằng độ lớn công của chúng', ()),
    'L10-B27': (r'$H = \frac{W_{ci}}{W_{tp}}.100\% = \frac{\mathcal{P}_{ci}}{\mathcal{P}_{tp}}.100\%$', ()),
    'L10-B28': (r'$\vec{p} = m\vec{v}$; xung lượng của lực $\vec{F}\Delta t = \Delta\vec{p}$', ('vecto',)),
    'L10-B29': (r'hệ kín: $\vec{p}_1 + \vec{p}_2 = \vec{p}_1\,\!^\prime + \vec{p}_2\,\!^\prime$; va chạm mềm $m_1v_1 + m_2v_2 = (m_1 + m_2)v$, động năng giảm; va chạm đàn hồi thì động năng không đổi; lấy dấu theo chiều dương đã chọn',
                ('vecto',)),
    'L10-B30': (r'đo vận tốc hai xe trên đệm khí trước và sau va chạm rồi so tổng động lượng $p = mv$', ()),
    'L10-B31': (r'$\theta = \frac{s}{r}$ (radian); $\omega = \frac{\theta}{t} = \frac{2\pi}{T} = 2\pi f$; $v = \omega r$', ()),
    'L10-B32': (r'$a_{ht} = \frac{v^2}{r} = \omega^2r$; $F_{ht} = \frac{mv^2}{r} = m\omega^2r$; lực hướng tâm là hợp lực các lực tác dụng theo phương bán kính', ('vecto',)),
    'L10-B33': (r'$F_{đh} = k|\Delta l|$ trong giới hạn đàn hồi, $\Delta l = l - l_0$; vật treo cân bằng thì $k\Delta l = mg$', ('vecto',)),
    'L10-B34': (r'$\rho = \frac{m}{V}$; $p = \frac{F}{S}$; $p = p_a + \rho gh$; $\Delta p = \rho g\Delta h$', ()),

    'L11-B01': (r'$x = A\cos(\omega t + \varphi)$; li độ, biên độ, pha dao động, pha ban đầu; đồ thị li độ - thời gian', ()),
    'L11-B02': (r'$\omega = \frac{2\pi}{T} = 2\pi f$; đọc $A$, $T$, $\varphi$ từ đồ thị; độ lệch pha của hai dao động cùng chu kì $\Delta\varphi = 2\pi\frac{\Delta t}{T}$', ()),
    'L11-B03': (r'$v = -\omega A\sin(\omega t + \varphi)$; $v = \pm\omega\sqrt{A^2 - x^2}$; $v_{max} = \omega A$; $a = -\omega^2x$; $a_{max} = \omega^2A$', ()),
    'L11-B04': (r'viết phương trình $x = A\cos(\omega t + \varphi)$ từ đồ thị hoặc điều kiện ban đầu; $v_{max} = \omega A$; $a = -\omega^2x$; $v = \pm\omega\sqrt{A^2 - x^2}$', ()),
    'L11-B05': (r'$W_đ = \frac{1}{2}m\omega^2(A^2 - x^2)$; $W_t = \frac{1}{2}m\omega^2x^2$; $W = \frac{1}{2}m\omega^2A^2$; con lắc lò xo $T = 2\pi\sqrt{\frac{m}{k}}$, $W = \frac{1}{2}kA^2$; con lắc đơn biên độ nhỏ '
                r'$T = 2\pi\sqrt{\frac{l}{g}}$', ()),
    'L11-B06': (r'tắt dần do lực cản; dao động cưỡng bức ổn định có tần số bằng tần số ngoại lực; cộng hưởng khi $f = f_0$', ()),
    'L11-B07': (r'$W = W_đ + W_t = \frac{1}{2}m\omega^2A^2$; $\frac{W_đ}{W_t} = \frac{A^2 - x^2}{x^2}$; đọc năng lượng từ đồ thị', ()),
    'L11-B08': (r'$v = \frac{\lambda}{T} = \lambda f$; $u = A\cos(\frac{2\pi t}{T} - \frac{2\pi x}{\lambda})$; độ lệch pha hai điểm trên phương truyền $\Delta\varphi = \frac{2\pi d}{\lambda}$; cường độ sóng $I = \frac{E}{S\Delta t}$', ()),
    'L11-B09': (r'sóng ngang: phần tử dao động vuông góc phương truyền; sóng dọc: dao động trùng phương truyền; sóng truyền năng lượng, phần tử môi trường không đi theo sóng', ()),
    'L11-B10': (r'đọc chu kì trên dao động kí: số độ chia nhân giá trị một độ chia; $f = \frac{1}{T}$', ()),
    'L11-B11': (r'sóng điện từ là sóng ngang, truyền trong chân không với $c = 3.10^8\text{m/s}$, $\lambda = \frac{c}{f}$; bước sóng giảm dần: vô tuyến, vi sóng, hồng ngoại, ánh sáng nhìn thấy, tử ngoại, tia X, tia gamma', ()),
    'L11-B12': (r'hai nguồn kết hợp cùng pha: cực đại $d_2 - d_1 = k\lambda$, cực tiểu $d_2 - d_1 = (k + \frac{1}{2})\lambda$; Young: $i = \frac{\lambda D}{a}$, vân sáng $x = ki$, vân tối $x = (k + \frac{1}{2})i$', ()),
    'L11-B13': (r'hai đầu cố định $L = n\frac{\lambda}{2}$; một đầu cố định, một đầu tự do $L = (n + \frac{1}{2})\frac{\lambda}{2}$; hai nút (hai bụng) liên tiếp cách nhau $\frac{\lambda}{2}$', ()),
    'L11-B14': (r'các công thức sóng đã học: $v = \lambda f$; giao thoa $i = \frac{\lambda D}{a}$; sóng dừng $L = n\frac{\lambda}{2}$', ()),
    'L11-B15': (r'hai lần cộng hưởng âm liên tiếp trong ống cách nhau $\frac{\lambda}{2}$; $v = \lambda f$', ()),
    'L11-B16': (r'$F = k\frac{|q_1q_2|}{\varepsilon r^2}$, $k = 9.10^9\text{N.m}^2/\text{C}^2$ (chân không, không khí $\varepsilon = 1$); cùng dấu đẩy, trái dấu hút; nhiều điện tích thì cộng vectơ lực', ('dien', 'treo', 'vecto')),
    'L11-B17': (r'$\vec{E} = \frac{\vec{F}}{q}$; điện tích điểm $E = k\frac{|Q|}{\varepsilon r^2}$, hướng ra xa điện tích dương, hướng về điện tích âm; chồng chất điện trường $\vec{E} = \vec{E}_1 + \vec{E}_2$', ('dien', 'treo', 'vecto')),
    'L11-B18': (r'$E = \frac{U}{d}$; $F = |q|E$, cùng chiều $\vec{E}$ khi $q > 0$; điện tích bay vuông góc đường sức thì chuyển động như vật ném ngang với $a = \frac{|q|E}{m}$', ('treo', 'vecto')),
    'L11-B19': (r'công của lực điện $A = qEd$, $d$ là hình chiếu đường đi lên phương đường sức, không phụ thuộc hình dạng đường đi; thế năng điện $W_M = A_{M\infty} = V_Mq$', ()),
    'L11-B20': (r'$V_M = \frac{A_{M\infty}}{q}$; $U_{MN} = V_M - V_N = \frac{A_{MN}}{q}$; điện trường đều $E = \frac{U_{MN}}{d}$', ()),
    'L11-B21': (r'$C = \frac{Q}{U}$; ghép nối tiếp $\frac{1}{C_b} = \frac{1}{C_1} + \frac{1}{C_2}$, $Q$ bằng nhau; ghép song song $C_b = C_1 + C_2$, $U$ bằng nhau; $W = \frac{1}{2}QU = \frac{1}{2}CU^2$', ()),
    'L11-B22': (r'$I = \frac{\Delta q}{\Delta t}$; $I = nSve$ ($n$ mật độ hạt mang điện, $v$ tốc độ trôi)', ()),
    'L11-B23': (r'$I = \frac{U}{R}$; $R = \rho\frac{l}{S}$; nối tiếp $R = R_1 + R_2$; song song $\frac{1}{R} = \frac{1}{R_1} + \frac{1}{R_2}$; đường đặc trưng vôn - ampe', ()),
    'L11-B24': (r'$\mathcal{E} = \frac{A}{q}$; $I = \frac{\mathcal{E}}{R_N + r}$; $U = \mathcal{E} - Ir$', ()),
    'L11-B25': (r'$A = UIt$; $\mathcal{P} = UI = I^2R = \frac{U^2}{R}$; $Q = I^2Rt$; nguồn: $A_{ng} = \mathcal{E}It$, $\mathcal{P}_{ng} = \mathcal{E}I$', ()),
    'L11-B26': (r'$U = \mathcal{E} - Ir$: đồ thị $U - I$ là đường thẳng, kéo dài cắt trục $U$ tại $\mathcal{E}$, độ dốc cho $r$', ()),

    'L12-B01': (r'mô hình động học phân tử; cấu trúc chất rắn, lỏng, khí; nhiệt độ không đổi khi chất rắn kết tinh đang nóng chảy và khi chất lỏng đang sôi', ()),
    'L12-B02': (r'nội năng là tổng động năng và thế năng của các phân tử; $\Delta U = A + Q$: nhận công $A > 0$, sinh công $A < 0$, nhận nhiệt $Q > 0$, toả nhiệt $Q < 0$', ()),
    'L12-B03': (r'nhiệt truyền từ vật nóng sang vật lạnh tới khi cân bằng nhiệt; $T = t + 273$ ($T$ tính bằng kelvin, $t$ bằng độ C)', ()),
    'L12-B04': (r'$Q = mc\Delta T$; cân bằng nhiệt: nhiệt lượng toả ra bằng nhiệt lượng thu vào; đun bằng điện $Q = \mathcal{P}t$', ()),
    'L12-B05': (r'$Q = \lambda m$, nhiệt độ không đổi trong lúc nóng chảy', ()),
    'L12-B06': (r'$Q = Lm$, nhiệt độ không đổi trong lúc sôi', ()),
    'L12-B07': (r'chia quá trình thành từng giai đoạn: $Q = mc\Delta T$, $Q = \lambda m$, $Q = Lm$ rồi cộng lại', ()),
    'L12-B08': (r'phân tử khí chuyển động hỗn loạn không ngừng, càng nhanh khi nhiệt độ càng cao; khí lí tưởng; $n = \frac{m}{M} = \frac{N}{N_A}$', ()),
    'L12-B09': (r'nhiệt độ không đổi: $p_1V_1 = p_2V_2$; đường đẳng nhiệt trong hệ $p - V$ là hypebol', ()),
    'L12-B10': (r'áp suất không đổi: $\frac{V_1}{T_1} = \frac{V_2}{T_2}$ với $T$ tính bằng kelvin', ()),
    'L12-B11': (r'$\frac{p_1V_1}{T_1} = \frac{p_2V_2}{T_2}$; $pV = nRT$, $R = 8,31\text{J/(mol.K)}$; đẳng tích $\frac{p_1}{T_1} = \frac{p_2}{T_2}$', ()),
    'L12-B12': (r'$p = \frac{1}{3}\mu m\overline{v^2}$ ($\mu$ là mật độ phân tử); động năng tịnh tiến trung bình $\overline{W_đ} = \frac{3}{2}kT$, $k = 1,38.10^{-23}\text{J/K}$', ()),
    'L12-B13': (r'$\frac{pV}{T}$ không đổi; $pV = nRT$; $p = \frac{1}{3}\mu m\overline{v^2}$; $\overline{W_đ} = \frac{3}{2}kT$', ()),
    'L12-B14': (r'từ trường quanh nam châm và dòng điện; đường sức từ là đường cong kín, ra cực Bắc, vào cực Nam; quy tắc nắm bàn tay phải', ()),
    'L12-B15': (r'$F = BIL\sin\theta$ ($\theta$ là góc giữa $\vec{B}$ và chiều dòng điện); chiều lực từ theo quy tắc bàn tay trái', ()),
    'L12-B16': (r'$\Phi = BS\cos\alpha$ ($\alpha$ là góc giữa pháp tuyến và $\vec{B}$); khung $N$ vòng $e_c = -N\frac{\Delta\Phi}{\Delta t}$; chiều dòng điện cảm ứng theo định luật Lenz', ()),
    'L12-B17': (r'$e = E_0\cos(\omega t + \varphi)$, $E_0 = NBS\omega$; $i = I_0\cos(\omega t + \varphi_i)$, $u = U_0\cos(\omega t + \varphi_u)$; $I = \frac{I_0}{\sqrt{2}}$, $U = \frac{U_0}{\sqrt{2}}$; không có mạch RLC, không dùng '
                r'giản đồ vectơ quay hay số phức', ()),
    'L12-B18': (r'máy biến áp lí tưởng $\frac{U_1}{U_2} = \frac{N_1}{N_2} = \frac{I_2}{I_1}$; dòng điện Foucault; sạc không dây; đàn ghi ta điện', ()),
    'L12-B19': (r'từ trường biến thiên sinh điện trường xoáy và ngược lại; trong sóng điện từ $\vec{E}$ và $\vec{B}$ vuông góc nhau, vuông góc phương truyền, dao động cùng pha; $c = \lambda f$', ()),
    'L12-B20': (r'$F = BIL\sin\theta$; $\Phi = BS\cos\alpha$; $e_c = -N\frac{\Delta\Phi}{\Delta t}$; giá trị hiệu dụng bằng giá trị cực đại chia $\sqrt{2}$', ()),
    'L12-B21': (r'hạt nhân $^A_Z\text{X}$ có $Z$ proton, $A - Z$ neutron; đồng vị cùng $Z$, khác $A$; $R = 1,2.10^{-15}A^{1/3}\text{m}$; số hạt $N = \frac{m}{M}N_A$', ()),
    'L12-B22': (r'$\Delta m = Zm_p + (A - Z)m_n - m_X$; $W_{lk} = \Delta mc^2$, $1\text{u}.c^2 = 931,5\text{MeV}$; $\frac{W_{lk}}{A}$ càng lớn càng bền; phản ứng hạt nhân bảo toàn số nucleon và điện tích', ()),
    'L12-B23': (r'$N = N_02^{-\frac{t}{T}} = N_0e^{-\lambda t}$; $\lambda = \frac{\ln2}{T}$; $H = \lambda N$; tia $\alpha$, $\beta$, $\gamma$', ()),
    'L12-B24': (r'phân hạch có điều khiển trong lò phản ứng; từ công suất, hiệu suất và năng lượng mỗi phân hạch suy ra khối lượng nhiên liệu; ứng dụng và an toàn', ()),
    'L12-B25': (r'$W_{lk} = \Delta mc^2$; $N = N_02^{-\frac{t}{T}}$; $H = \lambda N$; bảo toàn số nucleon và điện tích', ()),
}


def chuong_cua(ma: str) -> tuple:
    """'L10-B21' → (10, 3, 'Chương III', 'Động lực học')."""
    lop, so = bai_sgk.tach_ma_bai(ma)
    for i, (a, b, ten) in enumerate(CHUONG[lop], 1):
        if a <= so <= b:
            return lop, i, f'Chương {_LA_MA[i - 1]}', ten
    return lop, 0, '', bai_sgk.KHAC


def ten_day_du(ma: str) -> str:
    lop, _i, so_ch, ten_ch = chuong_cua(ma)
    b = bai_sgk.bai(ma)
    return f'Vật lí {lop}, {so_ch} {ten_ch}, Bài {b["so"]} {b["ten"]}'


# ── B1. Câu thuộc bài nào ─────────────────────────────────────────────────────
# Từ có mặt ở khắp một chương thì nhẹ cân: "dao động điều hoà" không kéo câu hỏi về vận tốc cực đại về Bài 1, "áp suất" không kéo
# câu chất khí lớp 12 về bài Áp suất chất lỏng của lớp 10.
_NHE = {'dao động điều hoà': .25, 'dao động tuần hoàn': .6, 'li độ': .4, 'biên độ': .35, 'tần số góc': .4, 'chu kì dao động': .5, 'pha dao động': .6, 'áp suất': .3, 'khối lượng riêng': .6,
        'trọng lượng': .35, 'trọng lực': .35, 'dây treo': .7, 'từ trường': .3, 'cảm ứng từ': .5, 'điện trường': .4, 'điện tích điểm': .6, 'sóng cơ': .4, 'bước sóng': .4, 'tốc độ truyền sóng': .5,
        'điện trở': .35, 'cường độ dòng điện': .25, 'khí lí tưởng': .35, 'số mol': .5, 'động năng': .6, 'thế năng': .6, 'hợp lực': .6, 'chạm đất': .4, 'độ dịch chuyển': .5, 'quãng đường đi được': .5,
        'ma sát': .5, 'va chạm': .6, 'nước đá': .6, 'nhiệt lượng kế': .5, 'nguồn điện': .5, 'pin': .5, 'con lắc lò xo': .5, 'con lắc đơn': .5, 'độ sâu': .5, 'thực hiện công': .6, 'điện năng': .7, 'lực cản': .6}
# Từ hay gặp trong đề mà danh mục bài không có: 'từ: trọng số'
_THEM = {
    (10, 7): 'đồ thị d - t:1; đồ thị (d – t):1', (10, 8): 'gia tốc:.2', (10, 9): 'gia tốc:.3; tăng tốc:.8; chuyển động thẳng đều:.2; phanh:.8', (10, 12): 'phương ngang với vận tốc:.8; vận tốc ban đầu theo phương ngang:1',
    (10, 13): 'hai lực:.4; ba lực:.6; vuông góc với nhau:.3', (10, 14): 'lực cân bằng:.7; thắt dây an toàn:1', (10, 15): 'gia tốc:.25; truyền cho vật:1; thu gia tốc:1; lực tác dụng vào vật:.4',
    (10, 20): 'mặt phẳng nghiêng:1; ròng rọc:.8; lực kéo:.3', (10, 23): 'công của trọng lực:1; công của lực:1; năng lượng:.2', (10, 25): 'độ cao:.1', (10, 31): 'vòng/phút:.8; quay đều:.8; bánh xe:.3',
    (10, 32): 'vệ tinh:.8; khúc cua:.8; vòng xiếc:1', (10, 33): 'lò xo:.5; chiều dài tự nhiên:1', (10, 34): 'bình thông nhau:1; áp suất khí quyển:.6',
    (11, 2): 'phương trình dao động:.8; cùng pha:.3; ngược pha:.3; vuông pha:.4', (11, 3): 'phương trình vận tốc:1.2; phương trình gia tốc:1.2; tốc độ của vật:.5; vận tốc của vật:.5; gia tốc của vật:.5; qua vị trí cân bằng:.3',
    (11, 5): 'con lắc lò xo:.6; con lắc đơn:.6; lò xo:.3; năng lượng:.3; độ cứng:.4', (11, 8): 'phương truyền sóng:.6; sóng truyền:.5; mặt nước:.3', (11, 12): 'màn quan sát:.6; ánh sáng đơn sắc:.6',
    (11, 13): 'sợi dây đàn hồi:.8; hai đầu cố định:1; nút và bụng:1', (11, 23): 'đoạn mạch:.7; mạch điện:.4', (11, 25): 'bóng đèn:.3; bếp điện:.8; ấm điện:.5',
    (12, 2): 'động cơ nhiệt:1; khí nhận:.5', (12, 4): 'nhiệt lượng:.3; đun:.3; ấm điện:.6; làm nóng:.5', (12, 5): 'cục đá:.6; viên đá:.6; đá đang tan:1', (12, 9): 'áp suất:.3; nhiệt độ không đổi:1; khối khí:.3',
    (12, 10): 'áp suất không đổi:1; khối khí:.3', (12, 11): 'khối khí:.6; lượng khí:.6; bình kín:.6; áp suất:.35; xilanh:.6; xi lanh:.6; pit-tông:.5; pittông:.5; lốp xe:.5; săm:.5', (12, 12): 'phân tử khí:.4',
    (12, 15): 'đoạn dây dẫn:.5', (12, 16): 'vòng dây:.4; ống dây:.4', (12, 17): 'cường độ hiệu dụng:1; rôto:.8; roto:.8; suất điện động hiệu dụng:1',
}


def _bang_tu():
    ra = {}
    for lop, ds in bai_sgk._KHOA.items():
        for so, khoa in ds:
            tu = {k: _NHE.get(k, 1.0) for k in khoa}
            for x in _THEM.get((lop, so), '').split(';'):
                if x.strip():
                    k, n = x.rsplit(':', 1)
                    tu[bai_sgk._gon(k.strip())] = float(n)
            ra[(lop, so)] = [(k, re.compile(r'(?<!\w)' + re.escape(k) + r'(?!\w)'), n * len(k.split()) ** 1.3) for k, n in sorted(tu.items(), key=lambda x: -len(x[0]))]
    return ra


_TU = _bang_tu()


def _cham(nguon) -> dict:
    """[(chữ, trọng số)] → {(lớp, số bài): điểm}. Mỗi chỗ trong câu chỉ tính cho từ dài nhất của bài phủ nó."""
    nguon = [(bai_sgk._gon(chu), nang) for chu, nang in nguon if chu]
    ra = {}
    for bai, tu in _TU.items():
        tong = 0.0
        for chu, nang in nguon:
            for k, rx, n in tu:
                if k in chu:
                    chu, lan = rx.subn(' ', chu)
                    tong += nang * n * (1 + .35 * min(lan - 1, 3)) if lan else 0
        if tong:
            ra[bai] = tong
    return ra


def _gioi_han(doc):
    """Phạm vi Thầy chọn → (lớp, chương xa nhất, chỉ chương đó?) hoặc None."""
    sc = getattr(doc, 'ai_scope', None) or {}
    if sc.get('mode') != MODE_CT:
        return None
    try:
        lop = int(sc.get('grade'))
    except (TypeError, ValueError):
        return None
    if lop not in CHUONG_TRINH:
        return None
    i = _find_chapter_index(lop, sc.get('chapter_id') or '')
    return lop, (len(CHUONG_TRINH[lop]['chuong']) if i is None else i + 1), sc.get('cumulative') is False


def _trong(gh, lop, chuong) -> bool:
    return gh is None or (lop == gh[0] and chuong == gh[1] if gh[2] else lop < gh[0] or lop == gh[0] and chuong <= gh[1])


def _chu(q, ctx='') -> str:
    return '\n'.join(x for x in (ctx, q.text or '') if x)


def nhan_bai(doc, ly_do: dict = None) -> dict:
    """{q.id: 'L10-B21' | ''} cho mọi câu của tài liệu (kể cả ví dụ)."""
    from core.shared_stem import context_for
    from core.ve_vecto import nhieu_diem_dat
    gh = _gioi_han(doc)
    san = {k: v for k, v in ((getattr(doc, 'ai_scope', None) or {}).get('bai') or {}).items() if isinstance(v, str) and bai_sgk.tach_ma_bai(v)}
    ten = f'{doc.title or ""} {doc.chapter or ""}'
    lop_tl = _lop_ghi(doc)

    def chuan(d):
        t = sum(d.values())
        return {k: v / t for k, v in d.items()} if t else {}

    def loc(d):
        return {k: v for k, v in d.items() if _trong(gh, k[0], chuong_cua(bai_sgk.ma_bai(*k))[1])}
    cau, phan_diem, tl = [], [], {}
    for s in doc.sections:
        sp = {}
        ten_phan = loc(_cham([(s.label, 1.0)]))
        for k, v in chuan(ten_phan).items():
            sp[k] = sp.get(k, 0) + 3 * v
        if s.is_theory or s.type == 'ly_thuyet':                      # phần lý thuyết nói rõ tài liệu đang dạy bài nào
            for k, v in chuan(loc(_cham([((s.intro or '')[:6000], 1.0)]))).items():
                tl[k] = tl.get(k, 0) + 4 * v
        for q in s.questions:
            d = loc(_cham([(_chu(q, context_for(s, q)[0] or q.shared_context), 1.0), (' '.join([*(q.sub_items or []), *(q.options or [])]), .4)]))
            if nhieu_diem_dat(_chu(q, q.shared_context)) and _trong(gh, 10, 3):       # khiêng, gánh, bập bênh… không có chữ "moment" nhưng là bài cân bằng vật rắn
                d[(10, 21)] = d.get((10, 21), 0) + 2.5
                if re.search(r'song song|khiêng|gánh', q.text or '', re.I):
                    d[(10, 22)] = d.get((10, 22), 0) + 3
            if d and max(d.values()) < .4:                            # chỉ có một từ quá chung ("gia tốc", "độ cao"): coi như câu không nói rõ bài
                d = {}
            cau.append((q, len(phan_diem), d))
            for k, v in chuan(d).items():
                sp[k] = sp.get(k, 0) + v
        phan_diem.append(sp)
        for k, v in sp.items():
            tl[k] = tl.get(k, 0) + v
    for k, v in chuan(loc(_cham([(ten, 1.0)]))).items():
        tl[k] = tl.get(k, 0) + 3 * v
    tl_c = chuan(tl)

    def gop(d, khoa):
        ra = {}
        for k, v in d.items():
            ra[khoa(k)] = ra.get(khoa(k), 0) + v
        return ra
    chuong = lambda k: (k[0], chuong_cua(bai_sgk.ma_bai(*k))[1])
    tl_lop, tl_ch = gop(tl_c, lambda k: k[0]), gop(tl_c, chuong)
    if lop_tl:
        tl_lop[lop_tl] = tl_lop.get(lop_tl, 0) + .6
    ra, truoc = {}, {}
    for q, i, d in cau:
        ph = chuan(phan_diem[i])
        if q.id in san:
            ra[q.id] = san[q.id]
            truoc[i] = ra[q.id]
            continue
        # điểm của chính câu, nhân với mức hợp của bài ấy với cả đề và với phần chứa câu
        diem = {k: v * (.25 + tl_lop.get(k[0], 0)) * (.3 + tl_ch.get(chuong(k), 0)) * (.5 + tl_c.get(k, 0) + ph.get(k, 0)) for k, v in d.items()}
        ma = ''
        if diem:
            xep = sorted(diem.items(), key=lambda x: (-x[1], x[0]))
            if len(xep) == 1 or xep[0][1] >= 1.08 * xep[1][1]:
                ma = bai_sgk.ma_bai(*xep[0][0])
            elif truoc.get(i) in [bai_sgk.ma_bai(*k) for k, v in xep[:3] if v * 1.08 >= xep[0][1]]:
                ma = truoc[i]
        if not ma:                                                    # câu không có từ nào nhận ra: theo bài chiếm phần lớn trong phần, rồi trong đề
            for nguon in (ph, tl_c):
                if nguon and (x := max(nguon.items(), key=lambda y: y[1]))[1] >= .5:
                    ma = bai_sgk.ma_bai(*x[0])
                    break
        ra[q.id] = ma
        if ma:
            truoc[i] = ma
    return ra


# ── B3. Loại hình được vẽ ─────────────────────────────────────────────────────
_DOC_NGHIENG = re.compile(r'mặt phẳng nghiêng|mặt nghiêng|mặt dốc|(?:lên|xuống|trên|chân|đỉnh|con|cái|đoạn) dốc|dốc nghiêng|máng nghiêng', re.I)
_DOC_NEM = re.compile(r'ném (?:ngang|xiên)|(?:ném|bắn|phóng|sút|được đá|đá (?:một )?quả|nhảy|máy bay|rời khỏi)[^.;?]{0,110}(?:phương (?:nằm )?ngang|góc|xiên)|tầm (?:bay )?xa|tầm ném', re.I)
_HAT = re.compile(r'hạt nhân|pr[oô]t[oô]n|n[oơ]tr[oô]n|neutron|êlectron|electron|điện tử|điện tích', re.I)
_DOC_TREO = re.compile(r'treo|dây|sợi chỉ|con lắc', re.I)
_LECH = re.compile(r'(?:lệch|hợp|tạo)[^.;?]{0,50}(?:góc|thẳng đứng)|góc lệch', re.I)
_LUC_NGANG = re.compile(r'(?:lực|kéo|đẩy|điện trường|đường sức|gió)[^.;?]{0,60}(?:nằm ngang|phương ngang)|điện trường|tích điện|nhiễm điện|điện tích|đẩy nhau|hai quả cầu', re.I)
_DOC_VECTO = re.compile(r'đồng quy|hợp lực|lực tổng hợp|tổng hợp (?:\w+ )?(?:lực|vận tốc|độ dịch chuyển)|phân tích (?:\w+ )?lực|(?:lực|gia tốc) hướng tâm|mặt nón|hình nón|con lắc (?:nón|côn)'
                        r'|(?<!đồ thị )(?:vẽ|biểu diễn)(?:(?!đồ thị|phụ thuộc)[^.;?]){0,40}(?:lực|vect[ơo])|giản đồ vect[ơo]|vect[ơo] quay|fre(?:s)?nel', re.I)
_DOC_VECTO_NHE = re.compile(r'(?:hai|ba|bốn|2|3|4) lực|vận tốc[^.;?]{0,30}(?:tổng hợp|so với|đối với)', re.I)       # chỉ tính khi bài học hợp, hoặc chưa rõ bài
_LI_THUYET = re.compile(r'(?:phát biểu|kết luận|nhận xét|nhận định|khẳng định|điều|câu|trường hợp|hiện tượng|biểu thức|công thức|hệ thức|hình(?: vẽ)?|đơn vị|đại lượng|cách)\s+(?:\w+\s+){0,2}nào'
                        r'|chọn (?:phát biểu|câu|đáp án|từ|cụm từ)|điền (?:từ|vào)|là gì\b', re.I)
_QUAN_TINH = re.compile(r'quay (?:tròn|đều|quanh)|chuyển động tròn|mặt phẳng (?:nằm )?ngang|toa (?:tàu|xe)|(?:xe|tàu|ô tô|thang máy)[^.;?]{0,70}(?:gia tốc|nhanh dần|chậm dần|phanh|hãm)|gia tốc của (?:toa|xe|tàu|ô tô)', re.I)
_SO_DO = re.compile(r'\d\s*(?:\$|\\(?:text|mathrm)\{)?\s*\{?\s*(?:N|kg|g|m|cm|dm|mm|km|C|V|°|\^\s*\{?\\circ|độ|s|J|W)\b|\d\s*(?:°|\^\s*\{?\\circ|\.\s*10)')
_DIEN_TICH_DIEM = re.compile(r'(?:hai|ba|bốn|các|2|3|4|những) điện tích|điện tích điểm|(?:hai|2) quả cầu', re.I)
TEN_LOAI = {'dien': 'điện tích điểm', 'treo': 'dây treo lệch góc', 'nghieng': 'mặt phẳng nghiêng', 'nem': 'chuyển động ném', 'vecto': 'các vectơ chung gốc', 'thanh': 'lực đặt ở nhiều điểm của một vật'}


def loai_hinh(de: str, ma: str = '') -> list:
    """Các loại hình của core/ve_vecto.py được vẽ cho câu này; [] = không có loại nào hợp, không xin hình."""
    from core.ve_vecto import nhieu_diem_dat
    than = _than(de)
    if nhieu_diem_dat(than):
        return ['thanh']
    ra, cua_bai = [], BAI_HOC.get(ma, ('', ()))[1]
    ten_q = {x.lower() for x in re.findall(r'(?<![A-Za-z])[qQ]\s*_?\s*\{?\s*(\w)\b', than)}
    if (len(ten_q) >= 2 or _DIEN_TICH_DIEM.search(than)) and not re.search(r'điện trường đều|tụ điện|bản (?:kim loại|tụ|phẳng)', than, re.I):
        ra.append('dien')
    if _DOC_TREO.search(than) and _LECH.search(than) and _LUC_NGANG.search(than):
        ra.append('treo')
    elif _DOC_TREO.search(than) and _LECH.search(than) and _QUAN_TINH.search(than):      # con lắc nón, vật treo trong toa tàu tăng tốc: trọng lực + lực căng
        ra.append('vecto')
    if _DOC_NGHIENG.search(than):
        ra.append('nghieng')
    if _DOC_NEM.search(than) and not _HAT.search(than):
        ra.append('nem')
    chac = _DOC_VECTO.search(than)
    # đã có loại hình riêng (mã tự tính hướng) thì không để AI tự khai hướng bằng "vecto"; riêng lực nằm ngang trên mặt dốc thì loại "nghieng" không vẽ được
    if 'vecto' in cua_bai or chac or _DOC_VECTO_NHE.search(than) and not ma:
        if not ra or ra == ['treo'] or ra == ['nghieng'] and re.search(r'lực[^.;?]{0,60}(?:nằm ngang|phương ngang)', than, re.I) or 'dien' not in ra and 'nem' in ra and chac:
            ra.append('vecto')
    return ra


def _than(de: str) -> str:
    """Đề không kèm phương án, gọn khoảng trắng (kể cả khoảng cách LaTeX: "6\\,\\mathrm{N}")."""
    from core.ve_vecto import CHO_CHON
    return unicodedata.normalize('NFC', re.sub(r'(?:\s|~|\\[,;:! ]|\\q?quad(?![a-z]))+', ' ', (de or '').split(CHO_CHON)[0]))


def muc_hinh(de: str, ma: str = '') -> tuple:
    """→ (mức của hinh_giai.can_hinh, [loại hình được vẽ]); mức 0 khi không có loại nào hợp."""
    from core.hinh_giai import can_hinh
    muc = can_hinh(de)
    than = _than(de)
    if not muc or _LI_THUYET.search(than) and not _SO_DO.search(than):           # câu hỏi lí thuyết: lời giải là lập luận, không dựng hình
        return 0, []
    loai = loai_hinh(de, ma)
    if muc == 2 and bai_sgk.tach_ma_bai(ma or '') and chuong_cua(ma)[:2] == (10, 4) and not _DOC_VECTO.search(than):
        muc = 1                                                                  # bài công, năng lượng: không bắt buộc dựng lực
    return (muc if loai else 0), loai


# ── B2. Khối ghi vào lời hỏi AI ───────────────────────────────────────────────
def _lop_ghi(doc) -> int:
    """Lớp Thầy ghi ở tài liệu, hoặc ghi trong tên tài liệu; 0 = không rõ."""
    m = re.search(r'(?:lớp|khối|vật\s*l[íý]|VL|Lý|LY)\s*(1[0-2])\b', f'{doc.title or ""} {doc.chapter or ""}', re.I)
    lop = int(doc.grade or 0) or (int(m.group(1)) if m else 0)
    return lop if lop in bai_sgk.BAI else 0


def _xa_nhat(ds: list, lop: int = 0):
    """Học sinh học tới đâu, suy từ bài của mọi câu trong đề → (lớp, chương) hoặc None. Lớp: lớp ghi ở tài liệu, không có thì lớp chiếm đa số;
    chỉ lên lớp trên khi lớp ấy có ít nhất 3 câu và 15 % số câu (một câu nhận nhầm không kéo cả đề lên). Trong lớp ấy lấy chương xa nhất."""
    dem, theo_lop = {}, {}
    for ma in ds:
        k = chuong_cua(ma)[:2]
        dem[k], theo_lop[k[0]] = dem.get(k, 0) + 1, theo_lop.get(k[0], 0) + 1
    if not dem:
        return None
    chon = lop if lop in theo_lop else max(theo_lop, key=lambda x: (theo_lop[x], x))
    for x in sorted(theo_lop):
        if x > chon and theo_lop[x] >= max(3, .15 * len(ds)):
            chon = x
    return max(k for k, n in dem.items() if k[0] == chon and (n >= .04 * theo_lop[chon] or theo_lop[chon] < 25))


def khoi(doc, so_cua: dict, bai: dict, ca_de: dict = None) -> str:
    """Khối định hướng đặt đầu lời hỏi. so_cua: {q.id: nhãn câu in trong đề ("CÂU 5")} của các câu đang gửi; bai: kết quả nhan_bai; ca_de: bài
    của cả tài liệu (để biết học sinh học tới đâu). '' khi không nhận ra câu nào, hoặc Thầy tự nhập phạm vi."""
    if ((getattr(doc, 'ai_scope', None) or {}).get('mode')) == MODE_CUSTOM:
        return ''
    nhom = {}
    for qid, nhan in so_cua.items():
        nhom.setdefault(bai.get(qid) or '', []).append(nhan)
    co = sorted(k for k in nhom if k and not k.endswith('B00'))
    if not co:
        return ''
    dong = ['=== ĐỊNH HƯỚNG: BÀI HỌC TRONG SÁCH VẬT LÍ KẾT NỐI TRI THỨC ===',
            'Phần mềm đã xếp từng câu vào bài học. Giải đúng cách học sinh được dạy ở bài đó, dùng công thức và kí hiệu của bài đó trước.']
    for ma in co:
        dong.append(f'• {", ".join(nhom[ma])}: {ten_day_du(ma)}. Kiến thức của bài: {BAI_HOC[ma][0]}.')
    tat = [x for x in (ca_de or bai).values() if x and not x.endswith('B00')]
    lop_ghi, gui_kem = _lop_ghi(doc), (getattr(doc, 'ai_scope', None) or {}).get('xa')
    xa = _xa_nhat(tat, lop_ghi)
    if isinstance(gui_kem, (list, tuple)) and len(gui_kem) == 2 and gui_kem[0] in CHUONG and 1 <= int(gui_kem[1] or 0) <= len(CHUONG[gui_kem[0]]):
        xa = (gui_kem[0], int(gui_kem[1]))                            # giải riêng một câu: app gửi kèm phạm vi của cả đề
    elif len(tat) < 5:                                                # chỉ thấy vài câu, không biết cả đề: chưa đủ căn cứ để cấm chương nào của lớp ấy
        xa = (max(xa[0], lop_ghi), 0) if xa else None
    if xa and _gioi_han(doc) is None:                                # Thầy đã chọn phạm vi thì phần cấm nằm ở chuong_trinh
        trong_de = {chuong_cua(ma)[:2] for ma in co}                  # chương của chính các câu đang hỏi thì không bao giờ cấm
        lop = xa[0]
        i = max([xa[1]] + [c for l, c in trong_de if l == lop]) if xa[1] else 0
        sau = [t for _a, _b, t in CHUONG[lop][i:]] if i else []
        cam = ([f'các chương sau của lớp {lop} ({"; ".join(sau)})'] if sau else []) + [f'chương trình lớp {x}' for x in sorted(CHUONG) if x > lop and x not in {l for l, _ in trong_de}]
        cam.append('công thức và phương pháp bậc đại học (moment quán tính, số phức, phương trình vi phân)')
        toi = f'Học sinh học tới hết chương "{CHUONG[lop][i - 1][2]}" của lớp {lop}. Được dùng kiến thức các bài trước đó và lớp dưới' if i else f'Học sinh đang học lớp {lop}. Được dùng mọi kiến thức của lớp này và lớp dưới'
        dong.append(f'{toi}. KHÔNG dùng: {"; ".join(cam)}. Công cụ toán: {CHUONG_TRINH[lop]["cong_cu_toan"]}.')
    dong.append('Câu nào đề bài rõ ràng thuộc bài khác với bài đã xếp thì giải đúng theo đề, vẫn trong phần học sinh đã học. Câu buộc phải dùng kiến thức chưa học thì vẫn giải, chọn cách ít vượt nhất. '
                'KHÔNG viết tên bài, số bài hay lời nhận xét về định hướng này vào lời giải.')
    return '\n'.join(dong)


def tom_tat(doc) -> dict:
    """Cho giao diện: {'nhan': 'Lớp 10 · Bài 21, 22', 'bai': [{'ma','ten','cau'}], 'cua': {q.id: mã}, 'chua_ro': số câu}."""
    cua = nhan_bai(doc)
    ten = {q.id: f"{'VD' if q.kind else 'Câu'} {q.number}" for s in doc.sections if not s.is_theory for q in s.questions}
    nhom = {}
    for qid, ma in cua.items():
        if qid in ten:
            nhom.setdefault(ma, []).append(ten[qid])
    ds = [{'ma': ma, 'ten': ten_day_du(ma), 'cau': c, 'kien_thuc': BAI_HOC.get(ma, ('',))[0]} for ma, c in sorted(nhom.items(), key=lambda x: (-len(x[1]), x[0])) if ma]
    lop = {}
    for d in ds:
        a, b = bai_sgk.tach_ma_bai(d['ma'])
        lop.setdefault(a, []).append(b)
    nhan = []
    for a, b in sorted(lop.items(), key=lambda x: -sum(len(d['cau']) for d in ds if d['ma'].startswith(f'L{x[0]}'))):
        so = sorted(b[:4])
        nhan.append(f'Lớp {a} · Bài {", ".join(map(str, so))}' + ('…' if len(b) > 4 else ''))
    tat = [v for v in cua.values() if v and not v.endswith('B00')]
    return {'nhan': '; '.join(nhan[:2]), 'bai': ds, 'cua': {k: v for k, v in cua.items() if v}, 'chua_ro': len(nhom.get('', [])),
            'xa': list(_xa_nhat(tat, _lop_ghi(doc)) or []) if len(tat) >= 5 else []}
