# -*- coding: utf-8 -*-
"""HÌNH VÀ BẢNG trong khuôn của câu đổi số (docs/de-tuong-tu/KHUON.md mục 7, KE-HOACH.md giai đoạn 3).

AI nhìn hình của câu gốc rồi khai: hình thuộc loại nào, số nào trên hình là biến. Nó KHÔNG vẽ, không chọn số. Mã đổi lời khai ấy
thành mục "hinh" của khuôn, vẽ bằng bộ vẽ chung (core/ve_do_thi.py, core/ve_bo_tri.py), rồi kiểm bốn lớp:
  H1  số đọc từ hình thay vào công thức phải ra đúng đáp án, lời giải của câu gốc (rut_khuon.thu);
  H2  số ghi trên hình khớp với hình ở MỌI bộ số thử (ve_vecto.kiem), con số không đi theo biến thì khuôn bị trả lại;
  H3  hình vẽ lại bằng số gốc được đặt cạnh hình gốc cho AI soi: khác về dữ liệu là không dùng (soi);
  H4  người giải lại chỉ thấy hình MỚI, không thấy đáp án, tham số hay hình cũ (rut_khuon.giai_lai).
"""
import hashlib
import json
import math
import os
import re

from core import tuong_tu as T
from core import ve_do_thi as VD

_C, _L = {'type': 'string'}, {'type': 'boolean'}
BT = ('gt', 'x', 'y', 'do_lon', 'huong', 'o', 'nghieng', 'tai_O')         # các mục là biểu thức SI (rut_khuon._doi_ten cần biết)
LOAI = ('do_thi', 'bo_tri', 'mach', 'bang')
NHAC_HINH = re.compile(r'hình (?:vẽ|bên|sau|dưới)|đồ thị (?:bên|sau|dưới)|như hình', re.I)
LA_BANG = re.compile(r'^\s*\|.*\|\s*$', re.M)


def _o(**p):
    return {'type': 'object', 'properties': p, 'required': list(p), 'additionalProperties': False}


def _ds(x):
    return {'type': 'array', 'items': x}


HINH_JSON = _ds(_o(
    loai={'type': 'string', 'enum': list(LOAI)},
    truc=_ds(_o(ten=_C, dv=_C, o=_C, tai_O=_C, moc=_ds(_o(gt=_C, chu=_C)))),
    duong=_ds(_o(kieu=_C, ts=_ds(_o(ten=_C, bt=_C)), qua=_ds(_o(x=_C, y=_C)), nhan=_C, dut=_L, mui_ten=_L)),
    diem=_ds(_o(ten=_C, x=_C, y=_C, kieu=_C, nhan=_C, nghieng=_C)),
    net=_ds(_o(tu=_C, den=_C, kieu=_C, nhan=_C)), goc=_ds(_o(dinh=_C, tu=_C, den=_C, nhan=_C)), luc=_ds(_o(tai=_C, ten=_C, do_lon=_C, huong=_C, nhan=_C)), khoi=_ds(_ds(_C)),
    mach=_C, nguon=_C, hai_dau=_ds(_C), linh_kien=_ds(_o(ten=_C, kieu=_C, nhan=_C)), hang=_ds(_ds(_C))))
SO_DO_JSON = _ds(_o(ten=_C, don_vi=_C, goc=_C, bt=_C, sai_so=_C))

LOI_DAN_HINH = r"""CÂU CÓ HÌNH: hình của câu gốc gửi kèm. Đề mới không được đi với hình cũ, nên bạn mô tả hình ở "hinh" để máy vẽ lại theo số mới. Mọi con số ĐỌC TRÊN HÌNH cũng là dữ liệu: khai thành
"bien" hoặc "suy_ra" như số trong đề ("thay" thì chỉ tìm trong chữ của đề). Nhìn hình thật kĩ trước khi khai: đơn vị của trục, trị số của từng vạch, đường bắt đầu từ đâu, qua điểm nào.
Số đọc từ hình thay vào công thức phải ra đúng đáp án gốc. Đọc không rõ, hoặc hình không thuộc bốn loại dưới đây (ảnh chụp dụng cụ, tranh minh hoạ, bốn phương án là bốn hình…) thì ghi lí do vào
"giu_nguyen", đừng đoán. Hình không ghi số nào mà thuộc bốn loại này (khối hộp bị kéo, các lực đồng quy…) thì vẫn khai để máy vẽ lại; chỉ khi không vẽ lại được mới ghi "giu_nguyen": "hình chỉ minh hoạ: …".
Máy vẽ lại hình bằng số gốc rồi so với hình gốc: phải đủ mọi đường, điểm, chữ, số, kí hiệu có trên hình gốc và KHÔNG thêm số nào hình gốc không ghi (vẽ thêm là lộ đáp án).
Mục "hinh" là danh sách, mỗi hình một phần tử; mục không dùng cho loại đó thì để "" hoặc []. Biểu thức viết như ở "suy_ra" (theo SI, dùng tên biến); chữ in trên hình thì số là ô trống {{ten}}.
1. "loai": "do_thi". "truc": đúng hai trục, hoành trước. "ten": đại lượng ("t", "x", "W_{đ}"); "dv": đơn vị ghi trên trục ("s", "10^5 Pa", "cm²"), không ghi thì "". "moc": các vạch CÓ GHI SỐ trên hình gốc: "gt" là
   biểu thức SI của vạch, "chu" là chữ in ("{{A}}", "-{{A}}", "{{n}}π", "{{a}}\sqrt{2}", "T/4"); số thường thì để "chu": "" máy tự ghi. "o": một ô lưới ứng với bao nhiêu (biểu thức SI), hình không có lưới thì "". "tai_O": trục không bắt đầu từ 0 (nhiệt độ ghi từ 240 K ở gốc) thì ghi biểu thức SI
   của giá trị ở gốc, và khai luôn vạch ấy ở "moc"; bắt đầu từ 0 thì "". Mọi "gt", "x", "y" vẫn là giá trị thật. Số ghi ở chân hay ở mép hình, dưới nét gióng, cũng là vạch: khai ở "moc", không khai ở "diem".
   "duong": mỗi đường một phần tử. "kieu" và tham số ở "ts" (biểu thức SI): "sin" (A, T, pha, y0: y = y0 + A·cos(2πx/T + pha), pha bằng radian: từ gốc toạ độ đi lên là "-pi/2"), "hypebol" (k: y = k/x), "parabol" (a, b, c), "mu"
   (y0, T: y giảm một nửa sau mỗi T); các kiểu này phải có thêm "tu", "den" (miền x được vẽ, viết theo biến như "1.5*T", để số đổi thì đường vẫn vẽ qua mọi vạch chia). "gay": đoạn thẳng hoặc đường gấp khúc, khai "qua": các điểm nối lần lượt; đường thẳng cũng là "gay" có hai điểm.
   "nhan": tên đường ghi trên hình ("(1)"); "dut": nét đứt; "mui_ten": có mũi tên chỉ chiều. "diem": các điểm được chấm trên đồ thị, "nhan": tên ghi cạnh điểm, hình gốc
   không ghi tên thì để "" (đừng tự đặt tên); "kieu": "giong" nếu có nét gióng xuống hai trục, không thì "".
2. "loai": "bo_tri": con lắc, vật treo, thanh và dây, điện tích, mặt nghiêng, lò xo, trục toạ độ. "diem": "x", "y" tính bằng mét (y hướng lên), "nhan": chữ ghi cạnh điểm, "kieu": "rong" (chỉ để nối nét), "cham", "vat" (quả cầu),
   "hop" (khối hộp đặt trên mặt đỡ: điểm nằm đúng trên mặt ấy, giữa cạnh đáy khối; máy tự nghiêng khối theo mặt; "nghieng" chỉ ghi khi khối ép vào tường bên phải "90", tường bên trái "-90", ép lên trần "180"), "hop_treo" (khối hộp treo dưới điểm), "q+", "q-", "moc" (vạch chia trên trục, "nhan" là số ghi), "rong_roc", "ra" (vectơ hướng ra
   ngoài mặt phẳng hình, dấu chấm trong vòng tròn), "vao" (hướng vào trong, dấu chéo trong vòng tròn). Chữ có mũi tên trên đầu, hoặc mũi tên nhỏ không tên nằm lệch cạnh chữ do lỗi phông, là tên vectơ: ghi "\vec{B}" ngay trong "nhan", đừng vẽ thành mũi tên rời cạnh chữ (học sinh đọc nhầm
   thành hướng của vectơ). Không ghép vòng tròn, đường cong từ nhiều đoạn thẳng: hình cần đường cong (vòng dây, quỹ đạo, nam châm chữ U) thì ghi "giu_nguyen".
   "net": "tu", "den" là tên điểm, "kieu": "doan", "dut", "day", "thanh", "lo_xo", "truc" (trục toạ độ, "nhan" là tên trục), "gia" (tường, trần, sàn có gạch chéo), "kich_thuoc" (đường ghi khoảng cách). "goc": góc có cung ghi số.
   "luc": lực đề cho, "do_lon" (N), "huong" (độ, tính từ phương ngang sang phải, ngược chiều kim đồng hồ). "khoi": đa giác tô nền, ví dụ mặt nghiêng [["A","C","D"]]. Đoạn ghi "{{l}} cm" thì hai đầu phải cách nhau đúng l; góc ghi
   "{{a}}°" thì hai cạnh phải hợp nhau đúng a. Kích thước hình gốc không ghi thì tự chọn cho cân đối. Không vẽ lực, góc hay độ dài mà hình gốc không có.
3. "loai": "mach": "mach": sơ đồ viết "R1 nt (R2 // R3)"; "nguon": chữ ghi cạnh nguồn ("E = {{E}} V, r = {{r}} Ω"); mạch chỉ có hai đầu thì để "nguon": "" và "hai_dau": ["A", "B"]. "linh_kien": "kieu": "tro", "bien_tro",
   "den", "A" (ampe kế), "V" (vôn kế), "tu", "khoa", "hop"; "nhan": chữ ghi cạnh linh kiện ("R_1 = {{R1}} Ω").
4. "loai": "bang": ảnh chụp một bảng số liệu. "hang": từng hàng, mỗi ô một chuỗi.
Ví dụ, đồ thị x–t có biên độ 8 cm, các vạch 0,2 s và 0,4 s: "hinh": [{"loai":"do_thi","truc":[{"ten":"t","dv":"s","o":"","tai_O":"","moc":[{"gt":"T/2","chu":""},{"gt":"T","chu":""}]},{"ten":"x","dv":"cm","o":"","tai_O":"","moc":[{"gt":"A","chu":""},
{"gt":"-A","chu":""}]}],"duong":[{"kieu":"sin","ts":[{"ten":"A","bt":"A"},{"ten":"T","bt":"T"},{"ten":"pha","bt":"0"},{"ten":"tu","bt":"0"},{"ten":"den","bt":"1.25*T"}],"qua":[],"nhan":"","dut":false,"mui_ten":false}],"diem":[],…}]
Ví dụ, con lắc dây dài l lệch góc a: "hinh": [{"loai":"bo_tri","diem":[{"ten":"O","x":"0","y":"0","kieu":"rong","nhan":"O","nghieng":""},{"ten":"H","x":"0","y":"-l","kieu":"rong","nhan":"","nghieng":""},{"ten":"B","x":"l*sind(a)",
"y":"-l*cosd(a)","kieu":"vat","nhan":"m","nghieng":""},{"ten":"P","x":"-0.25*l","y":"0",…},{"ten":"Q","x":"0.25*l","y":"0",…}],"net":[{"tu":"P","den":"Q","kieu":"gia","nhan":""},{"tu":"O","den":"H","kieu":"dut","nhan":""},
{"tu":"O","den":"B","kieu":"day","nhan":"{{l}} cm"}],"goc":[{"dinh":"O","tu":"H","den":"B","nhan":"{{a}}°"}],…}]"""

LOI_DAN_BANG = r"""CÂU CÓ BẢNG SỐ LIỆU: bảng trong đề viết kiểu Markdown. Mỗi hàng có số cần đổi khai một phần tử ở "thay": "tim" là cả hàng, chép nguyên văn; "bang" là hàng đó với ô trống. Số thứ tự lần đo giữ nguyên, ghi ở "giu_so".
- Ô tính đúng theo công thức (t chọn trước, x = v.t): khai ở "bien", "suy_ra" như thường.
- SỐ ĐO có sai số, hoặc ô bị làm tròn: khai ở "so_do", mỗi ô một phần tử: "goc" là số in trong bảng, "bt" là giá trị lí tưởng theo các biến (SI), "sai_so" là sai số tỉ đối lớn nhất của phép đo ("0.02" là 2 %; ô chỉ làm tròn thì "0").
  Đại lượng lí tưởng (chu kì thật, gia tốc thật…) phải là biến hoặc đại lượng suy ra. Máy tạo số đo mới quanh giá trị ấy, giữ đúng số chữ số sau dấu phẩy của bảng gốc.
- Đáp án phải tính từ CHÍNH các số in trong bảng như học sinh làm (trung bình cộng các số đo, độ dốc…), không lấy giá trị lí tưởng."""

SOI = r"""Bạn kiểm hình vẽ lại trong đề Vật lí. HÌNH GỐC là hình trong đề của giáo viên. HÌNH VẼ LẠI do máy vẽ bằng đúng số liệu của đề gốc, kiểu nét, màu và tỉ lệ khung có thể khác.
Học sinh nhìn HÌNH VẼ LẠI phải đọc được đúng các dữ liệu như ở HÌNH GỐC, không thiếu, không thừa. So từng mục: loại hình; tên và đơn vị trục; từng con số ghi trên hình và chỗ nó đứng; hình dạng đường (điểm bắt đầu, chiều đi
lên hay xuống, số chu kì, điểm uốn, đỉnh, điểm cắt trục); tên đường, tên điểm và điểm ấy nằm ở đâu; chiều mũi tên (mũi tên trên đầu chữ là kí hiệu vectơ, hình vẽ lại tách nó thành mũi tên rời là KHÁC vì chỉ thêm một hướng; nhưng ở HÌNH GỐC mà mũi tên nhỏ không tên lệch sang cạnh chữ như B, E, F, v thì đó là dấu vectơ bị lệch phông, hình vẽ lại ghi nó trên đầu chữ là ĐÚNG, không báo khác); kí hiệu ⊙ ⊗; góc, độ dài, dấu điện tích, cách mắc mạch. Độ dài mũi tên của lực mà hình gốc không ghi số thì chỉ so hướng.
Chỉ trả về một khối JSON {"goc":"…","lai":"…","khac":["…"]}: "goc" là các dữ liệu bạn đọc được trên HÌNH GỐC, "lai" là các dữ liệu đọc được trên HÌNH VẼ LẠI, mỗi mục 1–3 dòng ngắn; "khac": mỗi điểm khác nhau LÀM ĐỔI DỮ LIỆU một câu
ngắn, nói rõ hình gốc thế nào, hình vẽ lại thế nào. Khác về màu, nét, phông chữ, cỡ hình, cách viết cùng một số, hình gốc có nét gióng mà hình vẽ lại không có (hoặc ngược lại) thì KHÔNG kể. Không có gì khác thì "khac": []."""
SOI_JSON = _o(goc=_C, lai=_C, khac=_ds(_C))


# ── lời khai của AI → mục "hinh" của khuôn ───────────────────────────────────
_LA_SO = re.compile(r'[\d.\s+*/()-]*')
_DV_TRUC = {'l': 'lít', 'L': 'lít', 'phút': 'min', 'giờ': 'h', 'độ': '°', 'N/m²': 'Pa', 'hạt': '', 'nguyên tử': '', 'ô': '', 'mmhg': 'mmHg'}


def _dv(s) -> str:
    s = T._dv(re.sub(r'\\(?:mathrm|text)\s*|[${}\s]', '', T.nfc(s or '')))
    return re.sub(r'\^([23])', lambda m: '²³'[int(m.group(1)) - 2], re.sub(r'\^?\\?circ', '°', s))


def he_so_truc(dv) -> float:
    """Đơn vị ghi trên trục → hệ số về SI: "10^5 Pa" → 1e5, "cm²" → 1e-4. Đơn vị lạ thì ném LoiKhuon."""
    s = _dv(VD._chu_dv(dv)).replace('×', '').replace('·', '.')
    m = re.match(r'(?:x|\.)?10\^?(-?\d+)\.?', re.sub(r'10([⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+)', lambda m: '10^' + m.group(1).translate(str.maketrans('⁻⁰¹²³⁴⁵⁶⁷⁸⁹', '-0123456789')), s))
    mu, s = (10.0 ** int(m.group(1)), re.sub(r'10([⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+)', lambda x: '10^' + x.group(1).translate(str.maketrans('⁻⁰¹²³⁴⁵⁶⁷⁸⁹', '-0123456789')), s)[m.end():]) if m else (1.0, s)
    s = _DV_TRUC.get(s, s)
    if s not in T.DON_VI:
        raise T.LoiKhuon(f'hình: đơn vị lạ trên trục "{dv}"')
    return mu * T.DON_VI[s]


_TEN_SO = re.compile(r'\s*(?:xe|vật|chất điểm|điểm|dao động|đường|đồ thị|trạng thái|quá trình|lần|mạch|nguồn|bình|thanh|lò xo|con lắc|chất|khối|quả cầu|bóng|máy|người|tàu|dây|trường hợp|thí nghiệm)\s+(?:số\s+)?[1-9]\s*', re.I)       # tên có số thứ tự, không phải số liệu


class _Dich:
    """Đổi một mô tả của AI. L: rut_khuon._Lap (tên biến, đơn vị, ô trống)."""

    def __init__(self, L, k, noi):
        self.L, self.k, self.noi = L, k, noi

    def loi(self, s):
        return T.LoiKhuon(f'{self.noi}{s}')

    def bt(self, s, he=1.0, o_dau='', cung=True):
        """Biểu thức SI → "=…" theo đơn vị trên trục; con số thuần tuý chỉ được để khi cung."""
        s = T.nfc(s or '').strip()
        if not s:
            raise self.loi(f'{o_dau} trống')
        f = self.k._bt(s)
        if not f.ten:
            v = float(f(self.k.goc))
            if v and not cung:
                raise self.loi(f'{o_dau} gõ cứng số {s}: số đọc trên hình phải là biến (hoặc đại lượng suy ra)')
            return v / he
        return f'=({s})/{he:g}' if he != 1 else f'={s}'

    def chu(self, s, o_dau='', cung=False):
        """Chữ in trên hình: ô trống của AI thành ô của khuôn; con số để cứng mà không khai lí do thì trả lại."""
        s = T.nfc(s or '').strip()
        ra = self.L._o_chu(s, self.noi + o_dau)
        if not cung and not _TEN_SO.fullmatch(ra):
            k = T.Khuon.__new__(T.Khuon)
            k.d, k.hang_so = {'giu_so': self.L.d['giu_so']}, self.L.d['hang_so']
            so = T.so_cung(k, re.sub(r'\\sqrt\s*\{?\d+\}?|(?<=[A-Za-zĐđΑ-ω])\d+|_\{?\d+\}?|\(\s*\d\s*\)', '', ra))
            if so:
                raise self.loi(f'{o_dau} "{s}" còn số nằm cứng: {", ".join(so)} (thay bằng ô trống, hoặc ghi lí do ở "giu_so")')
        return ra

    def mot(self, h) -> dict:
        loai = h.get('loai')
        if loai not in LOAI:
            raise self.loi(f'loại hình lạ "{loai}"')
        return getattr(self, loai)(h)

    def do_thi(self, h):
        truc = _dd(h.get('truc'))
        if len(truc) != 2:
            raise self.loi('"truc" phải có đúng hai trục: hoành rồi tung')
        he = [he_so_truc(t.get('dv')) for t in truc]
        ra = {'loai': 'do_thi', 'truc': [], 'duong': [], 'diem': []}
        for t, x in zip(truc, he):
            moc = []
            for z in _dd(t.get('moc')):
                chu = self.chu(z.get('chu'), 'nhãn vạch chia', True)
                don = re.fullmatch(r'\s*-?\s*([A-Za-z]\w*)\s*', T.nfc(z.get('gt') or ''))        # vạch là chính một biến: biến và trục phải cùng đơn vị
                dv = self.L.dv.get(don.group(1)) if don else None
                if dv is not None and not chu and T.DON_VI.get(dv, 1) != x and not re.search(r'10(?:\^|[⁻⁰¹²³⁴⁵⁶⁷⁸⁹])', str(t.get('dv'))):
                    raise self.loi(f'trục "{t.get("ten")}" ghi đơn vị "{t.get("dv")}" mà biến {don.group(1)} khai "{dv}": khai "don_vi" đúng như đơn vị in trên trục')
                gt = self.bt(z.get('gt'), x, 'vạch chia', bool(chu) and VD.gia_tri_nhan(T._O.sub('1', chu)) is None or self._giu(z.get('gt')))
                moc.append({'gt': gt, 'chu': chu})
            tai_O = self.bt(t['tai_O'], x, 'giá trị ở gốc trục', self._giu(t['tai_O'])) if str(t.get('tai_O') or '').strip() not in ('', '0') else 0
            o = self.bt(t['o'], x, 'ô lưới') if str(t.get('o') or '').strip() not in ('', '0') else 0
            ra['truc'].append({'ten': T.nfc(t.get('ten') or '').strip(), 'dv': T.nfc(t.get('dv') or '').strip(), 'moc': moc, 'o': o, **({'tai_O': tai_O} if tai_O else {})})
        stt = {str(z.get('nhan') or '').strip() for z in _dd(h.get('duong')) + _dd(h.get('diem'))}       # trạng thái, đường đánh số 1, 2, 3…: là tên, không phải số liệu
        stt = {x for x in stt if re.fullmatch(r'[1-9]', x)}
        stt = stt if stt == {str(i) for i in range(1, len(stt) + 1)} and len(stt) > 1 else set()
        for d in _dd(h.get('duong')):
            kieu = d.get('kieu')
            if kieu not in VD.KIEU:
                raise self.loi(f'kiểu đường lạ "{kieu}" (chỉ có {", ".join(VD.KIEU)})')
            x = {'kieu': kieu, 'nhan': self.chu(d.get('nhan'), 'tên đường', d.get('nhan') in stt), 'net': 'dut' if d.get('dut') is True else '', 'mui_ten': d.get('mui_ten') is True}
            if kieu == 'gay':
                x['diem'] = [[self.bt(p.get('x'), he[0], 'điểm của đường', self._giu(p.get('x'))), self.bt(p.get('y'), he[1], 'điểm của đường', self._giu(p.get('y')))] for p in _dd(d.get('qua'))]
            else:
                chieu = {**VD.KIEU[kieu], **VD.MIEN}
                for z in _dd(d.get('ts')):
                    t = z.get('ten')
                    if t not in chieu:
                        raise self.loi(f'đường "{kieu}" không có tham số "{t}"')
                    a, b = chieu[t]
                    x[t] = self.bt(z.get('bt'), he[0] ** a * he[1] ** b, f'tham số {t}', t in ('pha', 'tu', 'den') or self._giu(z.get('bt')))
                thieu = [t for t in chieu if t not in x and t not in ('pha', 'y0', 'b', 'c') or t == 'y0' and kieu == 'mu' and t not in x]
                if thieu:
                    raise self.loi(f'đường "{kieu}" thiếu tham số {", ".join(thieu)}')
            ra['duong'].append(x)
        # AI khai cả trục thành một đường (hình gốc tô đậm trục): bỏ, trục đã vẽ sẵn
        tren_truc = [x for x in ra['duong'] if x['kieu'] == 'gay' and not x['nhan'] and not x['mui_ten'] and x['diem'] and self._la_truc(x, ra)]
        if len(tren_truc) < len(ra['duong']):
            ra['duong'] = [x for x in ra['duong'] if x not in tren_truc]
        for z in _dd(h.get('diem')):
            i = next((i for i, a in enumerate(('x', 'y')) if str(z.get('nhan') or '').strip() not in stt and self._la_vach(z, a, he[i])), None)
            if i is not None:                               # "điểm" mang con số bằng chính toạ độ của nó: đó là số ghi cạnh trục
                gt = self.bt(z.get('xy'[i]), he[i], 'vạch chia', self._giu(z.get('xy'[i])))
                if gt not in [y['gt'] for y in ra['truc'][i]['moc']]:
                    ra['truc'][i]['moc'].append({'gt': gt, 'chu': self.chu(z['nhan'], 'nhãn vạch chia')})
                continue
            ra['diem'].append({'ten': self.chu(z.get('nhan'), 'tên điểm', z.get('nhan') in stt), 'x': self.bt(z.get('x'), he[0], 'điểm', self._giu(z.get('x'))), 'y': self.bt(z.get('y'), he[1], 'điểm', self._giu(z.get('y'))),
                               'giong': z.get('kieu') == 'giong'})
        try:                                                # vạch mà hình gốc vốn đặt ngoài đường (thang chia dài hơn đường) thì hình mới cũng được phép
            kh = VD._Khung(T._mo_ta(self.k, ra, self.k.goc))
        except (T.LoiKhuon, T.LoiBo, T.LoiBieuThuc, ValueError, KeyError, TypeError, ZeroDivisionError):
            return ra
        for i in (0, 1):
            for z, (v, _) in zip(ra['truc'][i]['moc'], kh.moc[i]) if len(ra['truc'][i]['moc']) == len(kh.moc[i]) else ():
                if v and not VD.trong_duong(kh, i, v):
                    z['ngoai'] = True
        return ra

    def _la_truc(self, x, m) -> bool:
        """Đường nằm trọn trên một trục: đi xuyên qua gốc, hoặc từ gốc tới hết chỗ các đường khác đi tới. Đoạn a = 0 ở giữa đồ thị gia tốc là số liệu, không phải trục."""
        tri = lambda v: float(self.k._bt(v[1:])(self.k.goc)) if isinstance(v, str) else float(v)  # noqa: E731
        for i in (0, 1):
            o, o_ = (m['truc'][j].get('tai_O') or 0 for j in (i, 1 - i))
            if all(p[i] == o for p in x['diem']):
                doc = [tri(p[1 - i]) for p in x['diem']]
                khac = [tri(p[1 - i]) for y in m['duong'] if y is not x and y['kieu'] == 'gay' for p in y['diem']] + [tri(y[a]) for y in m['duong'] if y['kieu'] != 'gay' and not i - 1 for a in ('tu', 'den') if a in y]
                return min(doc) < tri(o_) < max(doc) or abs(doc[0] - tri(o_)) < 1e-12 and max(doc) >= max(khac, default=0) * (1 - 1e-9)
        return False

    def _la_vach(self, z, truc, he) -> bool:
        v = VD.gia_tri_nhan(self.k.thay(self.chu(z.get('nhan'), 'tên điểm', True), self.k.goc)) if str(z.get('nhan') or '').strip() else None
        return v is not None and abs(v - float(self.k._bt(T.nfc(z.get(truc) or '0'))(self.k.goc)) / he) <= .006 * abs(v)

    def _giu(self, s) -> bool:
        """Con số thuần tuý này đã có lí do giữ ở "giu_so" không."""
        s = str(s or '')
        try:
            return bool(_LA_SO.fullmatch(s)) and any((v := T.doc_so(a)) is not None and T.bang(abs(v), abs(float(self.k._bt(s)(self.k.goc)))) for a in self.L.d['giu_so'])
        except (T.LoiKhuon, T.LoiBieuThuc):
            return False

    def bo_tri(self, h):
        ra = {'loai': 'bo_tri', 'diem': [], 'net': [], 'goc': [], 'luc': [], 'khoi': [[str(t) for t in x] for x in h.get('khoi') or []]}
        for z in _dd(h.get('diem')):
            x = {'ten': str(z.get('ten') or ''), 'x': self.bt(z.get('x'), 1, 'toạ độ'), 'y': self.bt(z.get('y'), 1, 'toạ độ'), 'kieu': z.get('kieu') or 'rong', 'nhan': self.chu(z.get('nhan'), 'nhãn')}
            if str(z.get('nghieng') or '').strip():
                x['goc'] = self.bt(z['nghieng'], 1, 'góc nghiêng')
            ra['diem'].append(x)
        for z in _dd(h.get('net')):
            ra['net'].append({'tu': str(z.get('tu') or ''), 'den': str(z.get('den') or ''), 'kieu': z.get('kieu') or 'doan', 'nhan': self.chu(z.get('nhan'), 'nhãn')})
        vt = self._mui_ten_lac(ra)
        if vt:                                              # dấu vectơ của chữ B bị lệch phông trong hình gốc: vẽ rời ra thì thành một chiều sai
            raise self.loi(f'mũi tên trơ không tên cạnh kí hiệu {vt}: đó là dấu vectơ trên đầu chữ, ghi "\\vec{{{vt}}}" vào nhãn của điểm ấy rồi bỏ mũi tên; nếu là chiều chuyển động hay lực thì phải ghi tên')
        if self._vong_ghep(ra):
            raise self.loi('vòng tròn ghép từ nhiều đoạn thẳng: vectơ vuông góc với mặt giấy thì dùng điểm kiểu "ra" hoặc "vao"; hình cần đường cong khác thì ghi lí do ở "giu_nguyen"')
        for z in _dd(h.get('goc')):
            ra['goc'].append({**{a: str(z.get(a) or '') for a in ('dinh', 'tu', 'den')}, 'nhan': self.chu(z.get('nhan'), 'nhãn góc')})
        for z in _dd(h.get('luc')):
            ra['luc'].append({'tai': str(z.get('tai') or ''), 'ten': str(z.get('ten') or ''), 'do_lon': self.bt(z.get('do_lon'), 1, 'độ lớn lực'), 'huong': self.bt(z.get('huong'), 1, 'hướng lực'), 'nhan': self.chu(re.sub(r'\\(?:vec|overrightarrow)\s*(?:\{([^{}]*)\}|(\w))', lambda m: m.group(1) or m.group(2), str(z.get('nhan') or '')), 'nhãn lực')})
        return ra

    def _toa_do(self, m) -> dict:
        return {z['ten']: [float(self.k._bt(z[a][1:])(self.k.goc)) if isinstance(z[a], str) else z[a] for a in ('x', 'y')] for z in m['diem']}

    def _mui_ten_lac(self, m) -> str:
        """Mũi tên không tên, ngắn, nằm sát kí hiệu ⊙ B: đó là dấu vectơ của chữ B bị vẽ rời. Đường sức có mũi tên, hình đã có mũi tên mang tên vectơ thì không phải. → chữ ấy, '' nếu không có."""
        P, ten = self._toa_do(m), [z for z in m['net'] if z['kieu'] == 'truc']
        tro = [z for z in ten if not z['nhan']]
        if len(tro) != 1 or m['luc'] or any(re.search(r'vec|overrightarrow|\u20d7', z['nhan']) for z in ten) or not {tro[0]['tu'], tro[0]['den']} <= set(P):
            return ''
        co = max(max(p[i] for p in P.values()) - min(p[i] for p in P.values()) for i in (0, 1)) or 1
        a, b = P[tro[0]['tu']], P[tro[0]['den']]
        for z in m['diem']:
            if z['kieu'] in ('ra', 'vao') and re.fullmatch(r'\W*[BEFv](?:_?\{?\w\}?)?\W*', z['nhan']) and math.dist(a, b) < .4 * co and min(math.dist(P[z['ten']], p) for p in (a, b, [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2])) < .4 * co:
                return z['nhan']
        return ''

    def _vong_ghep(self, m) -> bool:
        """AI ghép vòng tròn từ các đoạn thẳng ngắn: một vòng khép kín từ 8 đoạn dài bằng nhau trở lên."""
        P, ke = self._toa_do(m), {}
        for z in m['net']:
            if z['kieu'] in ('doan', 'day', 'thanh', 'dut') and z['tu'] in P and z['den'] in P:
                ke.setdefault(z['tu'], []).append(z['den'])
                ke.setdefault(z['den'], []).append(z['tu'])
        for dau in ke:
            duong, truoc = [dau], None
            while len(ke[duong[-1]]) == 2 and len(duong) < 80:
                sau = next((t for t in ke[duong[-1]] if t != truoc), None)
                truoc = duong[-1]
                if sau is None or sau == dau:
                    break
                duong.append(sau)
            else:
                continue
            d = [math.dist(P[a], P[b]) for a, b in zip(duong, duong[1:] + duong[:1])]
            goc = [math.degrees(math.atan2(P[b][1] - P[a][1], P[b][0] - P[a][0])) for a, b in zip(duong, duong[1:] + duong[:1])]
            re_ = [abs((b - a + 180) % 360 - 180) for a, b in zip(goc, goc[1:] + goc[:1])]                 # khung vuông chia nhỏ có chỗ không rẽ, vòng tròn thì đỉnh nào cũng rẽ
            if len(d) >= 8 and max(d) < 1.15 * min(d) and min(re_) > 5 and max(re_) < 60:
                return True
        return False

    def mach(self, h):
        return {'loai': 'mach', 'mach': str(h.get('mach') or ''), 'nguon': self.chu(h.get('nguon'), 'nguồn'), 'hai_dau': [str(x) for x in h.get('hai_dau') or []],
                'linh_kien': [{'ten': str(z.get('ten') or ''), 'kieu': z.get('kieu') or '', 'nhan': self.chu(z.get('nhan'), 'linh kiện')} for z in _dd(h.get('linh_kien'))]}

    def bang(self, h):
        ra = []
        for i, hang in enumerate(h.get('hang') or []):
            hang = [re.sub(r'\{\{(\w+)(?::\.(\d))?\}\}', lambda m: '{{%s:=%s}}' % (m.group(1), self.L.so_do[m.group(1)]['le']) if m.group(1) in self.L.so_do else m.group(0), str(x)) for x in hang]          # số đo: luôn đủ chữ số như bảng gốc (2,00)
            thu_tu = i == 0 or re.match(r'\s*(?:lần|stt|tt|thứ tự)', str(hang[0] if hang else ''), re.I)
            ra.append([self.chu(x, 'ô bảng', bool(thu_tu) or j == 0 and bool(re.fullmatch(r'\s*(?:lần\s*)?\d{1,2}\s*', str(x), re.I))) for j, x in enumerate(hang)])
        return {'loai': 'bang', 'hang': ra}


def o_bang(ds) -> list:
    """Các ô {{t:.n}} của bảng dạng ảnh AI khai → [(tên, số chữ số sau dấu phẩy)]."""
    return [(m.group(1), int(m.group(2))) for h in _dd(ds) if h.get('loai') == 'bang' for hang in h.get('hang') or [] for x in hang for m in re.finditer(r'\{\{\s*(\w+)\s*:\s*\.(\d)\s*\}\}', str(x))]


def ten_o_bang(ds) -> set:
    """Tên mọi đại lượng in trong bảng dạng ảnh."""
    return {t for h in _dd(ds) if h.get('loai') == 'bang' for hang in h.get('hang') or [] for x in hang for t in re.findall(r'\{\{\s*(\w+)', str(x))}


def _dd(x) -> list:
    return [a for a in x if isinstance(a, dict)] if isinstance(x, list) else []


def lap(ds, L, k, noi, so_hinh) -> list:
    """"hinh" của AI → mục "hinh" của khuôn. so_hinh: số hình của câu gốc."""
    ds = _dd(ds)
    if not ds:
        raise T.LoiKhuon(noi + 'câu có hình mà "hinh" để trống: mô tả hình để máy vẽ lại, hoặc ghi lí do ở "giu_nguyen"')
    if len(ds) > so_hinh:
        raise T.LoiKhuon(f'{noi}câu gốc có {so_hinh} hình mà "hinh" khai {len(ds)}')
    return [_Dich(L, k, noi + 'hình: ').mot(h) for h in ds]


def cho_doc(hinh) -> list:
    """Các chuỗi mà học sinh đọc được thành số trên hình: nhãn có ô trống, và biểu thức ("=…") của vạch chia; có lưới thì cả đường và điểm."""
    ra = []
    for m in T.cac_hinh(hinh):
        if m.get('loai') == 'do_thi':
            truc = [t for t in m.get('truc') or []]
            for t in truc:
                ra += [x for z in t.get('moc') or [] for x in T.cac_chuoi(z)]
            ra += [x for z in (m.get('duong') or []) + (m.get('diem') or []) for x in (T.cac_chuoi(z) if any(t.get('o') for t in truc) else [str(z.get('nhan') or ''), str(z.get('ten') or '')])]
            ra += [x for t in truc for x in T.cac_chuoi(t.get('o'))]
            bo = lambda s: '(' + str(s).lstrip('=') + ')'  # noqa: E731
            for z in m.get('duong') or []:
                if z.get('kieu') == 'sin':                  # pha ban đầu và số chu kì nhìn thấy ngay trên hình
                    ra.append(f'={bo(z.get("pha") or 0)}')
                    if isinstance(z.get('den'), str):       # miền vẽ gõ cứng thì số chu kì đổi theo T, không ai đếm ra T từ đó
                        ra.append(f'=({bo(z.get("den"))}-{bo(z.get("tu") or 0)})/{bo(z.get("T"))}')
        elif m.get('loai') == 'bo_tri':
            ra += [x for x in T.cac_chuoi(m) if not x.startswith('=')]
        else:
            ra += T.cac_chuoi(m)
    return [x for x in ra if x]


def doan_ban_ra(ds, de) -> list:
    """Đồ thị phân rã: chu kì bán rã đọc trên hình cũng là số của đề. → đoạn chữ để soát "số là sự thật" (Q7). ds: hình khai theo kiểu của AI hoặc của khuôn."""
    ra = []
    for d in [d for m in _dd(ds) if m.get('loai') == 'do_thi' for d in _dd(m.get('duong')) if d.get('kieu') == 'mu']:
        bt = str(d.get('T') or next((z.get('bt') for z in _dd(d.get('ts')) if z.get('ten') == 'T'), ''))
        m = re.fullmatch(r'=?\(*\s*([A-Za-z]\w*)\s*\)*(?:/[\d.e+]+)?', bt)
        if m:
            ra.append(f'{de}\nBiết chu kì bán rã là {{{{{m.group(1)}}}}}')
    return ra


def ten_dung(ds, k) -> set:
    """Tên các đại lượng xuất hiện trên hình (ô trống và biểu thức)."""
    ra = set()
    for s in T.cac_chuoi(ds or []):
        ra |= set(k._bt(s[1:]).ten) if s.startswith('=') else {m.group(1) for m in T._O.finditer(T.nfc(s))}
    return ra & set(k.dv)


# ── ảnh ──────────────────────────────────────────────────────────────────────
def doc_anh(ten):
    """Ảnh trong kho của app → PNG, None nếu không có."""
    from core.muc_do import _read_png
    return _read_png(ten)


def bam_anh(ten) -> str:
    b = doc_anh(ten)
    return hashlib.sha1(b).hexdigest()[:16] if b else str(ten)


def ve(cho_ve, de='', thu_muc=None) -> list:
    """Vẽ các hình của đề ở "cho_ve" → [Image]. Lỗi thì ném LoiKhuon: câu mới không bao giờ đi thiếu hình hay với hình cũ (Q5)."""
    from core.hinh_giai import ve_mo_ta
    ra = []
    for m in (cho_ve or {}).get('images') or []:
        im, loi = ve_mo_ta(m, de, '', thu_muc)
        if not im:
            raise T.LoiKhuon(f'hình không vẽ được: {loi}')
        im.id = im.filename[3:11]                       # cùng bộ số thì ra cùng một hình, kể cả mã
        ra.append(im)
    return ra


def _png(im) -> bytes:
    from config import UPLOAD_DIR
    with open(os.path.join(UPLOAD_DIR, 'images', im.filename), 'rb') as f:
        return f.read()


def png(cho_ve, de='') -> list:
    return [_png(im) for im in ve(cho_ve, de)]


# ── AI soi hình vẽ lại ───────────────────────────────────────────────────────
def bam_soi(cap) -> str:
    """Khoá của một lần soi: hình gốc nào so với mô tả nào. "ngoai" chỉ là giấy phép cho vạch nằm ngoài đường, không đổi nét vẽ."""
    gon = lambda x: {a: gon(b) for a, b in x.items() if a != 'ngoai'} if isinstance(x, dict) else [gon(y) for y in x] if isinstance(x, (list, tuple)) else x  # noqa: E731
    return hashlib.sha1(json.dumps([[[bam_anh(a) for a in g], gon(m)] for _, g, m in cap], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


_KHONG_KHAC = re.compile(r'\W*(?:không (?:có|thấy|phát hiện|tìm thấy)\s*(?:(?:gì|điểm|sự|chỗ|điều)\s*(?:nào\s*)?)?khác(?: biệt| nhau)?|(?:hai )?hình (?:giống|như) nhau|giống nhau|không khác)(?!\w)', re.I)
_CHI_KHAC_NET = re.compile(r'[(,;.]?\s*(?:chỉ|ngoài|ngoại trừ|trừ)\s+(?:việc\s+)?(?:khác\s+)?(?:nhau\s+)?(?:về\s+|ở\s+)?(?:(?:nét vẽ|kiểu nét|nét|màu(?: sắc)?|phông|cỡ chữ|kiểu chữ|tỉ lệ|độ dày|kích thước|bố cục|cách trình bày)(?:\s*(?:,|và|hay|hoặc|/)\s*)?)+\s*[).]*\s*$', re.I)


def khong_khac(s) -> bool:
    """AI soi viết một câu vào mục "khac" chỉ để nói là không khác gì. "Không khác, nhưng…", "Không có gì khác ngoài trục tung…" vẫn là có khác."""
    s = T.nfc(str(s or '')).strip()
    m = _KHONG_KHAC.match(s)
    duoi = _CHI_KHAC_NET.sub('', s[m.end():]) if m else ''
    return bool(m) and not re.search(r'(?<!\w)(?:ngoài|ngoại trừ|trừ|nhưng|tuy|song|chỉ|thay vì|trong khi)(?!\w\w)(?! số)|[,;:.]\s*\w', duoi, re.I)


def soi(cap, goi) -> list:
    """cap: [(nơi, [tên file hình gốc], [mô tả với số gốc])]; goi(lời dặn, chữ, schema, ảnh) → câu trả lời. → [điểm khác về dữ liệu]"""
    from core.rut_khuon import doc_json
    ra = []
    for noi, goc, mo_ta in cap:
        anh = [(f'HÌNH GỐC{f" {i}" if len(goc) > 1 else ""}:', doc_anh(a)) for i, a in enumerate(goc, 1)] + [(f'HÌNH VẼ LẠI{f" {i}" if len(mo_ta) > 1 else ""}:', b) for i, b in enumerate(png({'images': mo_ta}), 1)]
        tra = doc_json(goi(SOI, 'So hình gốc với hình vẽ lại.', SOI_JSON, anh))
        if not isinstance(tra, dict) or not isinstance(tra.get('khac'), list):
            raise RuntimeError('AI không trả lời được lượt soi hình')
        ra += [f'{noi}hình vẽ lại khác hình gốc: {str(x).strip()[:300]}' for x in tra['khac'] if str(x).strip() and not khong_khac(x)]
    return ra


