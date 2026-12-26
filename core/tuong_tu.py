# -*- coding: utf-8 -*-
"""TẠO CÂU TƯƠNG TỰ, ĐỔI SỐ LIỆU — phần không gọi AI (docs/de-tuong-tu/KE-HOACH.md).

Một câu gốc ↔ một KHUÔN (JSON): biến, công thức, lỗi sai điển hình. MÃ chọn số, tính đáp án, vẽ hình, kiểm lại.

    thu_khuon(khuon, cau_goc)          thay số gốc vào phải ra đúng đề gốc, đúng đáp án gốc → báo cáo {'dat', 'loi', 'nhac', …}
    sinh(khuon, hat_giong)             một câu mới; cùng hạt giống ra cùng câu
    sinh_nhieu(khuon, n, hat_giong)    n câu có bộ số khác nhau
    dung_lai(khuon, nguon_goc)         dựng lại đúng câu đã sinh từ 'nguon_goc' đã lưu

Q1  Mọi tính toán theo SI; đơn vị in ra do mã đổi. Khuôn chỉ ghi "don_vi" của từng biến, không ghi hệ số 10⁻².
Q2  Số thực tế: đại lượng gắn với kho (kho_dai_luong.json) thì nằm trong khoảng của kho. Câu gốc đã ngoài khoảng
    (kiểu SGK, cỡ µC) thì giữ CỠ của câu gốc và mang nhãn "theo SGK" (Thầy chốt 26/12/2026).
Q3  Số in trong đề là số thật: số nào phải làm tròn thì khuôn ghi rõ, không ghi mà lẻ thì bỏ bộ số đó.
Q4  Mỗi phương án nhiễu, mỗi ý sai là kết quả của một lỗi cụ thể. Trùng hoặc quá sát đáp án đúng thì bỏ.
Q5  ĐỀ MỚI KHÔNG BAO GIỜ ĐI VỚI HÌNH CŨ. Câu gốc có hình thì khuôn phải khai cách vẽ lại; vẽ không được thì không có câu mới.
    sinh() không nhận hình cũ, nên không có đường nào để hình cũ lọt sang.
Q6  Số còn nằm cứng trong đề phải là hằng số đã khai hoặc có lí do ở "giu_so"; không thì khuôn bị trả lại.
Q8  Hình của câu mới do bộ vẽ chung vẽ từ chính bộ số mới (khuôn khai "hinh"); bộ số cho hình khó đọc thì bỏ. Bảng số liệu: số đo có
    sai số do mã tạo (mục "do_dac"), học sinh tính từ đúng các số in trong bảng.
Q7  Số là SỰ THẬT của một vật cụ thể (khoảng cách trong nguyên tử hiđrô, nhiệt nóng chảy của nước đá…) thì khoá: danh sách
    ở "su_that" của kho. Muốn đổi thì đổi cả chất theo bảng tra.

Cấu trúc khuôn: xem docs/de-tuong-tu/KHUON.md; mười khuôn mẫu: test_data/tuong_tu/khuon_bai16.json.
"""
import hashlib
import json
import math
import os
import random
import re
import unicodedata
import zlib

from core.bieu_thuc import LoiBieuThuc, bang, dich

KHO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kho_dai_luong.json')
DON_VI = {  # hệ số về SI ('' = không đơn vị; góc và °C để nguyên)
    '': 1, '°': 1, '°C': 1, 'K': 1, 'rad': 1, 'vòng': 1, 'lần': 1,
    'km': 1e3, 'm': 1, 'dm': .1, 'cm': 1e-2, 'mm': 1e-3, 'µm': 1e-6, 'nm': 1e-9, 'pm': 1e-12, 'm²': 1, 'dm²': 1e-2, 'cm²': 1e-4, 'mm²': 1e-6,
    'm³': 1, 'dm³': 1e-3, 'lít': 1e-3, 'cm³': 1e-6, 'ml': 1e-6, 'tấn': 1e3, 'kg': 1, 'g': 1e-3, 'mg': 1e-6, 'µg': 1e-9, 'kg/m³': 1, 'g/cm³': 1e3,
    's': 1, 'ms': 1e-3, 'µs': 1e-6, 'min': 60, 'h': 3600, 'ngày': 86400, 'năm': 365.25 * 86400, 'm/s': 1, 'km/h': 1 / 3.6, 'cm/s': 1e-2, 'm/s²': 1, 'cm/s²': 1e-2,
    'rad/s': 1, 'Hz': 1, 'kHz': 1e3, 'MHz': 1e6, 'N': 1, 'mN': 1e-3, 'µN': 1e-6, 'nN': 1e-9, 'kN': 1e3, 'N/m': 1, 'N/cm': 100,
    'J': 1, 'kJ': 1e3, 'MJ': 1e6, 'mJ': 1e-3, 'kWh': 3.6e6, 'eV': 1.6e-19, 'MeV': 1.6e-13, 'W': 1, 'kW': 1e3, 'MW': 1e6, 'mW': 1e-3, 'Pa': 1, 'kPa': 1e3, 'MPa': 1e6, 'atm': 101325, 'bar': 1e5, 'mmHg': 133.322,
    'J/kg': 1, 'kJ/kg': 1e3, 'J/(kg.K)': 1, 'mol': 1, 'C': 1, 'mC': 1e-3, 'µC': 1e-6, 'nC': 1e-9, 'pC': 1e-12, 'V': 1, 'kV': 1e3, 'mV': 1e-3, 'V/m': 1, 'kV/m': 1e3,
    'A': 1, 'mA': 1e-3, 'Ω': 1, 'kΩ': 1e3, 'Ω.m': 1, 'F': 1, 'µF': 1e-6, 'nF': 1e-9, 'pF': 1e-12, 'T': 1, 'mT': 1e-3, 'µT': 1e-6, 'Wb': 1, 'mWb': 1e-3, 'H': 1, 'mH': 1e-3}
_SO_DEP = (1, 1.2, 1.5, 1.6, 1.8, 2, 2.4, 2.5, 2.7, 3, 3.2, 3.6, 4, 4.5, 4.8, 5, 5.4, 6, 6.4, 7.2, 7.5, 8, 9, 9.6)
CO_GOC = 4                      # câu theo SGK: biến trong [gốc/4, gốc·4], đại lượng suy ra trong [gốc/5, gốc·5]
THU_TOI_DA, GIU_TOI_DA = 60000, 4000      # số bộ thử / số bộ hợp lệ giữ lại cho mỗi khuôn
GAN_NHAU, GAN_Y = .05, .1       # phương án lệch đáp án dưới 5 %, ý sai lệch giá trị đúng dưới 10 %: học sinh làm tròn là nhầm, bỏ
KHONG_AM = {'kg', 'g', 'mg', 'µg', 'tấn', 's', 'ms', 'µs', 'min', 'h', 'ngày', 'năm', 'Hz', 'kHz', 'MHz', 'rad/s', 'K', 'Ω', 'kΩ', 'F', 'µF', 'nF', 'pF', 'H', 'mH',
            'm²', 'dm²', 'cm²', 'mm²', 'm³', 'dm³', 'lít', 'cm³', 'ml', 'Pa', 'kPa', 'MPa', 'atm', 'bar', 'mmHg', 'mol', 'N/m', 'N/cm', 'kg/m³', 'g/cm³', 'J/(kg.K)', 'J/kg', 'kJ/kg'}
CHU_CAI = 'ABCD'
KIEU = ('trac_nghiem', 'dung_sai', 'tra_loi_ngan', 'tu_luan')


class LoiKhuon(ValueError):
    """Khuôn sai: phải sửa khuôn (hoặc hỏi lại AI)."""


class LoiBo(ValueError):
    """Bộ số này không lắp được thành câu tốt: lấy bộ khác."""


# ── kho đại lượng ────────────────────────────────────────────────────────────
_kho = {}


def kho() -> dict:
    """Đọc kho; Thầy sửa file thì lần gọi sau thấy ngay."""
    moc = os.path.getmtime(KHO)
    if _kho.get('moc') != moc:
        with open(KHO, encoding='utf-8') as f:
            try:
                k = json.load(f)
            except ValueError as e:
                raise LoiKhuon(f'core/kho_dai_luong.json hỏng ({e}); kiểm lại dấu phẩy, dấu ngoặc ở chỗ vừa sửa') from None
        loi = soat_kho(k)
        if loi:
            raise LoiKhuon('core/kho_dai_luong.json: ' + '; '.join(loi[:3]))
        _kho.update(moc=moc, k=k)
    return _kho['k']


def soat_kho(k: dict) -> list:
    loi = []
    for ma, d in (k.get('dai_luong') or {}).items():
        a = d.get('khoang') or []
        if len(a) != 2 or not all(isinstance(x, (int, float)) for x in a) or a[0] >= a[1]:
            loi.append(f'{ma}: "khoang" phải là [nhỏ, lớn]')
        elif not isinstance(d.get('buoc'), (int, float)) or not 0 < d['buoc'] <= a[1] - a[0]:
            loi.append(f'{ma}: "buoc" không hợp lệ')
        if d.get('don_vi') not in DON_VI:
            loi.append(f'{ma}: đơn vị lạ "{d.get("don_vi")}"')
        if not d.get('ten') or not d.get('nguon') or not isinstance(d.get('da_doi_chieu'), bool):
            loi.append(f'{ma}: thiếu "ten", "nguon" hoặc "da_doi_chieu"')
    for ma, b in (k.get('bang') or {}).items():
        if b.get('don_vi') not in DON_VI:
            loi.append(f'{ma}: đơn vị lạ "{b.get("don_vi")}"')
        for d in b.get('dong') or [{}]:
            if not d.get('chu') or not isinstance(d.get('gia_tri'), (int, float)) or not d.get('nguon') or not isinstance(d.get('da_doi_chieu'), bool):
                loi.append(f'{ma}: dòng "{d.get("chu")}" thiếu dữ liệu')
    for ma, h in (k.get('hang_so') or {}).items():
        if not h.get('gia_tri') or not h.get('nguon'):
            loi.append(f'{ma}: hằng số thiếu dữ liệu')
    for n, r in enumerate(k.get('su_that') or [], 1):
        ten = f'"su_that" dòng {n}'
        if not r.get('ten') or not (r.get('de') or r.get('truoc')):
            loi.append(f'{ten}: thiếu "ten", hoặc thiếu cả "de" lẫn "truoc"')
        if r.get('bang') and r['bang'] not in (k.get('bang') or {}):
            loi.append(f'{ten}: không có bảng "{r["bang"]}"')
        loi += [f'{ten}: đơn vị lạ "{x}"' for x in r.get('don_vi') or [] if x not in DON_VI]
        for a in ('de', 'truoc', 'sau'):
            try:
                re.compile(r.get(a) or '')
            except re.error as e:
                loi.append(f'{ten}: mẫu "{a}" sai ({e})')
    return loi


_KIEU_DAU = (('oa', 'òoà óoá ỏoả õoã ọoạ'), ('oe', 'òoè óoé ỏoẻ õoẽ ọoẹ'), ('uy', 'ùuỳ úuý ủuỷ ũuỹ ụuỵ'))
_DAU = {x[0] + ten[1]: x[1:] for ten, ds in _KIEU_DAU for x in ds.split()}


def _dau_moi(s) -> str:
    """"thủy", "hỏa", "hóa" (dấu kiểu cũ) → "thuỷ", "hoả", "hoá", để so chữ của đề với kho."""
    return re.sub(r'[òóỏõọ][ae](?![a-zà-ỹ])|(?<![qQ])[ùúủũụ]y(?![a-zà-ỹ])', lambda m: _DAU[m.group(0)], s)


def _co_chat(d, de, x, he_so) -> bool:
    """Đề có gọi tên chất d, và con số x cùng cỡ với trị số của chất đó ("không khí" không khoá ε = 2 của chất lỏng)."""
    ten = re.escape(_dau_moi(nfc(re.sub(r'\$.*?\$', '', d['chu']).strip())))
    if ten == 'đồng':                                                       # "thả đồng thời", "thanh đồng chất" không phải kim loại đồng
        ten += r'(?!\s+(?:thời|chất|đều|hồ|nhất|tính|dạng|bằng|vị|bộ|trục|tâm|phẳng))'
    return bool(re.search(r'(?<!\w)' + ten + r'(?!\w)', de, re.I)) and (x is None or d['gia_tri'] / 1.5 <= abs(x) * he_so <= d['gia_tri'] * 1.5)


def su_that(truoc: str, sau: str, don_vi: str, x=None) -> str:
    """Con số đứng giữa `truoc` và `sau` có phải là sự thật của một vật cụ thể không (Q7) → tên sự thật, '' nếu không."""
    truoc, de = _dau_moi(nfc(truoc)), _dau_moi(nfc(truoc + ' ' + sau))
    ve = re.split(r'[.,](?!\d|[KmshJCAV](?!\w))|[;?!\n]', truoc)[-1]
    cau = re.split(r'\.(?!\d|[KmshJCAV](?!\w))|[;?!\n]', truoc)[-1]                            # cả câu: "nhiệt dung riêng của nước, của nhôm lần lượt là"
    ngay_sau = re.sub(r'^[\s$}]+|\\(?:mathrm|text)\s*\{|\\[,;: ]', '', nfc(sau))[:14]
    for r in kho().get('su_that') or []:
        dv_chu = bool(r.get('sau')) and bool(re.match(r['sau'], ngay_sau))      # đơn vị app không tính ("u", "MeV/nucleon", "g/mol"): đọc ở chữ đứng sau
        if r.get('don_vi') and _dv(don_vi) not in r['don_vi'] and not dv_chu or r.get('sau') and not r.get('don_vi') and not dv_chu or r.get('gia_tri') and x not in r['gia_tri']:
            continue
        if r.get('de') and not re.search(r['de'], de, 0 if r.get('hoa') else re.I) or r.get('truoc') and not re.search(r['truoc'], cau if r.get('bang') else ve, re.I):
            continue
        if r.get('bang') and not any(_co_chat(d, de, x, DON_VI[_dv(don_vi)] / DON_VI[kho()['bang'][r['bang']]['don_vi']]) for d in kho()['bang'][r['bang']]['dong']):
            continue
        return r['ten']
    return ''


# ── số ───────────────────────────────────────────────────────────────────────
def gon(x, n=12):
    return float(f'{x:.{n}g}')


def cs(x) -> int:
    """Số chữ số có nghĩa cần để viết đúng x: 0,150 → 2."""
    s = f'{gon(x, 9):e}'.split('e')[0].replace('-', '').replace('.', '').rstrip('0')
    return max(1, len(s))


def _tp(x, le=None) -> str:
    """Số thập phân kiểu Việt Nam. le = số chữ số sau dấu phẩy."""
    s = f'{gon(x, 9):.{12 if le is None else le}f}'
    if '.' in s:
        s = s.rstrip('0').rstrip('.')
    return ('0' if s in ('-0', '') else s).replace('.', ',')


_DANG = re.compile(r'(\|)?(\+)?(?:~(\d)|\.(\d)|=(\d))?(e(-?\d+)?)?$')
_DANG_TU = re.compile(r'(\|?\+?)t$')
SO_CHU = ('', 'một', 'hai', 'ba', 'bốn', 'năm', 'sáu', 'bảy', 'tám', 'chín', 'mười')
SO_THU = {'nhất': 1, 'tư': 4}             # "thứ nhất", "thứ tư": sau chữ "thứ" không nói "thứ một", "thứ bốn"


def dang_dung(dang) -> bool:
    return dang == 'c' or bool(_DANG.match(dang) or _DANG_TU.match(dang))


def _dang_tu(x) -> str:
    """Dạng số cho lời giải: gọn thì viết đúng nguyên số, lẻ thì 3 chữ số có nghĩa, quá lớn hay quá nhỏ thì a.10^n."""
    x = abs(gon(x))
    if not x or cs(x) <= 4 and 1e-3 <= x < 1e5:
        return ''
    return '~3' if 1e-3 <= x < 1e3 else '~4e' if cs(x) <= 4 else '~3e'


def in_so(x, dang='') -> str:
    """x đã ở đơn vị in. dang: '' đúng nguyên số · '~3' làm tròn 3 chữ số có nghĩa · '.2' hai chữ số sau dấu phẩy
    · '=2' đúng hai chữ số sau dấu phẩy, giữ cả số 0 cuối (số đo trong bảng)
    · 'e' dạng a.10^n · 'e-9' ép số mũ · '+' ghi cả dấu cộng · '|' lấy độ lớn · 't' để mã tự chọn (dùng trong lời giải) · 'c' viết bằng chữ ("hai dao động"), quá mười thì
    viết bằng số."""
    if dang == 'c':
        n = gon(x)
        if n in range(1, len(SO_CHU)):
            return SO_CHU[int(n)]
        dang = ''
    m = _DANG_TU.match(dang)
    if m:
        dang = m.group(1) + _dang_tu(x)
    m = _DANG.match(dang)
    if not m:
        raise LoiKhuon(f'dạng số lạ "{dang}"')
    lon, cong, ncs, le, giu, e, mu = m.groups()
    if giu:
        if not bang(x, round(x, int(giu)), 1e-7) or e is not None:
            raise LoiBo(f'số {x} không viết được với {giu} chữ số sau dấu phẩy')
        return ('+' if cong and x > 0 else '') + f'{abs(x) if lon else round(x, int(giu)) + 0.0:.{giu}f}'.replace('.', ',')
    x = gon(abs(x) if lon else x)
    if ncs:
        x = gon(x, int(ncs))
    if e is not None:
        n = int(mu) if mu is not None else math.floor(math.log10(abs(x))) if x else 0
        a = gon(x / 10.0 ** n)
        if a and mu is not None and cs(a) == 1 and f'{abs(a):e}'[0] == '1':      # 10.10^{-4} → 10^{-3}
            n, a = n + math.floor(math.log10(abs(a)) + 1e-9), math.copysign(1.0, a)
        if le is not None:
            a = round(a, int(le))
        elif not ncs and cs(a) > 4:
            raise LoiBo(f'số {a} quá lẻ')
        s = _tp(a)
        s = s + f'.10^{{{n}}}' if s not in ('1', '-1') else s[:-1] + f'10^{{{n}}}'
        if n == 0:
            s = _tp(a)
    else:
        if le is not None:
            x = round(x, int(le))
        elif not ncs and cs(x) > 5:
            raise LoiBo(f'số {x} quá lẻ, khuôn chưa ghi cách làm tròn')
        if x and not 1e-4 <= abs(x) < 1e6:
            raise LoiBo(f'số {x} cần viết dạng a.10^n')
        s = _tp(x)
    return ('+' if cong and x > 0 else '') + s


def doc_so(s: str):
    """'-3,2.10^{-9}' → −3.2e−9; không phải một số → None."""
    m = re.fullmatch(r'\s*([+-]?\d+(?:,\d+)?)?(?:\.?10\^\{(-?\d+)\})?\s*', s.replace('−', '-').replace('-10^', '-1.10^'))
    if not m or m.group(1) is m.group(2) is None:
        return None
    return float((m.group(1) or '1').replace(',', '.')) * 10.0 ** int(m.group(2) or 0)


def so_dau(s):
    """Con số ở đầu một phương án: '$10^{-6}\\mathrm{C}$.' → 1e−6."""
    m = re.match(r'\s*\$?\s*([+-]?10\^\{-?\d+\}|[+-]?\d+(?:,\d+)?(?:\.10\^\{-?\d+\})?)', s)
    return doc_so(m.group(1)) if m else None


_O = re.compile(r'\{\{([A-Za-z]\w*)(?::([^{}]*))?\}\}')
_TEN = re.compile(r'[A-Za-z]\w*$')


def nfc(s) -> str:
    return unicodedata.normalize('NFC', str(s or ''))


def _chu_that(s, o_dau) -> str:
    if not isinstance(s, str) or not s.strip():
        raise LoiKhuon(f'{o_dau}: phải là chữ, không được trống')
    return nfc(s)


def _dv(s) -> str:
    if s is not None and not isinstance(s, str):
        raise LoiKhuon(f'đơn vị lạ "{s}"')
    s = (s or '').replace('\u03bc', '\u00b5')               # μ Hi Lạp và µ "micro" là hai mã khác nhau
    return {'phút': 'min', 'giờ': 'h', 'giây': 's', 'mét': 'm', 'độ': '°'}.get(nfc(s).strip(), s)


# ── khuôn ────────────────────────────────────────────────────────────────────
class Khuon:
    """Khuôn đã kiểm cấu trúc và biên dịch biểu thức. Ném LoiKhuon ngay khi thấy sai."""

    def __init__(self, d: dict):
        if not isinstance(d, dict):
            raise LoiKhuon('khuôn không phải đối tượng JSON')
        self.d, self.ma = d, str(d.get('ma') or '')
        self.bam = hashlib.sha1(json.dumps(d, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
        self.kieu = d.get('kieu')
        if self.kieu not in KIEU:
            raise LoiKhuon(f'"kieu" phải là một trong {", ".join(KIEU)}')
        self.dv, self.chu, self.bien, self.nhan = {}, {}, [], []
        self.hang_so, self._sgk = {}, {}
        for t, v in (d.get('hang_so') or {}).items():
            mau = kho()['hang_so'].get(t.rstrip('0123456789') if t not in kho()['hang_so'] else t)
            if not mau or not any(abs(v - x) <= .01 * x for x in mau['gia_tri']):
                raise LoiKhuon(f'hằng số {t} = {v} không có trong kho')
            self.hang_so[t] = float(v)
        if len(d.get('bien') or []) > 12 or any(len(b.get('gia_tri') if isinstance(b.get('gia_tri'), list) else b.get('hang') or []) > 400 for b in d.get('bien') or []):
            raise LoiKhuon('quá nhiều biến hoặc quá nhiều giá trị cho một biến')
        for b in d.get('bien') or []:
            self._bien(b)
        if not self.bien:
            raise LoiKhuon('khuôn không có biến nào')
        self.suy_ra, self.do_dac = [], {}
        for s in d.get('suy_ra') or []:
            self._them(s.get('ten'), s.get('don_vi'))
            self.suy_ra.append((s['ten'], self._bt(s.get('bt'))))
            if s.get('do_dac'):                          # số đo trong bảng: giá trị lí tưởng "bt" cộng sai số, làm tròn "le" chữ số sau dấu phẩy
                x = s['do_dac']
                self.do_dac[s['ten']] = (float(x['goc']), float(x.get('sai_so') or 0), int(x['le']))
            if s.get('chu'):
                co = any(isinstance(x, str) and x.strip() for x in s['chu'])                  # được để trống một nấc: hệ số 1 của "π/3" trong "2π/3"
                self.chu[s['ten']] = ['' if x == '' and co else _chu_that(x, f'biến chữ "{s["ten"]}"') for x in s['chu']]
        self.rang_buoc = [self._bt(x) for x in d.get('rang_buoc') or []]
        self.tron = {}
        for t, n in (d.get('tron') or {}).items():
            if t not in self.dv:
                raise LoiKhuon(f'"tron": không có biến {t}')
            self.tron[t] = int(n)
        self.nhom_theo = self._bt(d['nhom']) if d.get('nhom') else None
        self.goc = self._env([0] * len(self.bien))
        if self.goc is None:
            raise LoiKhuon('số gốc không tính được: ' + self._vi_sao)
        self._thuc_te()
        self._nhan_sgk()
        if not self._sgk and not self.khoang and not any(b.get('dl') for b in d['bien']) and any(v not in ('', 'lần', 'vòng', '°') for v in self.dv.values()):
            self.nhan.append(('uoc_luong', 'khuôn không gắn đại lượng nào với kho: số mới chỉ giữ cỡ của câu gốc, chưa xét thực tế'))
        self._soat_chu()
        self._tap = None
        for mau in self._cac_mau():
            self._soat_o(mau)
        for s in cac_chuoi(d.get('hinh')):
            self._bt(s[1:]) if s.startswith('=') else self._soat_o(s)

    def _soat_chu(self):
        """Phần chữ bắt buộc: đề, lời giải (đúng–sai thì lời giải của từng ý), lí do giữ số."""
        d = self.d
        _chu_that(d.get('de'), '"de"')
        if self.kieu != 'dung_sai':
            _chu_that(d.get('loi_giai'), '"loi_giai"')
        for y in d.get('y') or []:
            _chu_that(y.get('giai'), '"giai" của từng ý')
        for a, b in (d.get('giu_so') or {}).items():
            _chu_that(b, f'"giu_so" {a} (lí do)')
        for x in (d.get('phuong_an') or {}).get('nhieu') or []:
            _chu_that(x.get('loi'), '"loi" của phương án nhiễu')

    # — đọc khai báo —
    def _them(self, ten, dv):
        dv = _dv(dv)
        if not _TEN.match(str(ten or '')) or ten in self.dv or ten in self.hang_so:
            raise LoiKhuon(f'tên biến "{ten}" không hợp lệ hoặc bị trùng')
        if dv not in DON_VI:
            raise LoiKhuon(f'{ten}: đơn vị lạ "{dv}"')
        self.dv[ten] = dv

    def _bt(self, bt):
        try:
            f = dich(bt)
        except LoiBieuThuc as e:
            raise LoiKhuon(str(e)) from None
        la = f.ten - set(self.dv) - set(self.hang_so)
        if la:
            raise LoiKhuon(f'"{bt}": chưa khai {", ".join(sorted(la))}')
        return f

    def _bien(self, b):
        """→ thêm {'ten', 'chon': [{tên: giá trị SI | (chỉ số, chữ)}, …]}; phần tử 0 luôn là số liệu GỐC."""
        if b.get('hang') or b.get('bang'):
            hang = b.get('hang')
            if b.get('bang'):                    # lấy từ bảng tra của kho: {"ten":"mt","bang":"hang_so_dien_moi","gia_tri":"eps","goc":{…}}
                bg = kho()['bang'].get(b['bang'])
                if not bg:
                    raise LoiKhuon(f'kho không có bảng "{b["bang"]}"')
                dong = [x for x in bg['dong'] if not b.get('chi_lay') or x['chu'] in b['chi_lay']]
                la = set(b.get('chi_lay') or []) - {x['chu'] for x in dong}
                if la:
                    raise LoiKhuon(f'bảng {b["bang"]} không có {", ".join(sorted(la))}')
                hang = [b['goc']] + [{b['ten']: x['chu'], b['gia_tri']: x['gia_tri']} for x in dong if x['chu'] != b['goc'].get(b['ten'])]
                if any(not x['da_doi_chieu'] for x in dong):
                    self.nhan.append(('uoc_luong', bg['ten'] + ': ' + ', '.join(x['chu'] for x in dong if not x['da_doi_chieu'])))
            dv = b.get('don_vi') or {}
            ten = list(hang[0])
            for t in ten:
                self._them(t, dv.get(t, '') if isinstance(dv, dict) else dv)
            chon = []
            for h in hang:
                if set(h) != set(ten):
                    raise LoiKhuon(f'biến {b.get("ten")}: các hàng phải có cùng cột')
                x = {}
                for t in ten:
                    if isinstance(h[t], str):
                        _chu_that(h[t], f'biến chữ "{t}"')
                        ds = self.chu.setdefault(t, [])
                        if nfc(h[t]) not in ds:
                            ds.append(nfc(h[t]))
                        x[t] = float(ds.index(nfc(h[t])))
                    else:
                        x[t] = gon(h[t] * DON_VI[self.dv[t]])
                chon.append(x)
            self.bien.append({'ten': b.get('ten') or ten[0], 'chon': chon})
            return
        ten, goc = b.get('ten'), b.get('goc')
        self._them(ten, b.get('don_vi'))
        if isinstance(goc, bool) or not isinstance(goc, (int, float)) or not math.isfinite(goc):
            raise LoiKhuon(f'{ten}: "goc" phải là số')
        he_so, day = DON_VI[self.dv[ten]], []
        dl = None
        if b.get('dl'):
            dl = kho()['dai_luong'].get(b['dl'])
            if not dl:
                raise LoiKhuon(f'{ten}: kho không có đại lượng "{b["dl"]}"')
        if b.get('khoa'):
            day = []
        elif b.get('gia_tri'):
            day = [float(x) for x in b['gia_tri']]
        elif dl and self._trong(dl, goc * he_so):
            q = DON_VI[dl['don_vi']] / he_so
            n = int(round((dl['khoang'][1] - dl['khoang'][0]) / dl['buoc'])) + 1
            day = [gon((dl['khoang'][0] + i * dl['buoc']) * q) for i in range(0, n, max(1, n // 120))]
        elif goc:
            p = math.floor(math.log10(abs(goc)))
            day = [gon(m * 10.0 ** i) for i in (p - 1, p, p + 1) for m in _SO_DEP if 1 / CO_GOC <= m * 10.0 ** i / abs(goc) <= CO_GOC]
        if dl:
            if self._trong(dl, goc * he_so):
                day = [x for x in day if self._trong(dl, x * he_so)]
            self._ghi_nhan(dl, goc * he_so)
        if b.get('dau') == 'hai_dau':
            day = [y for x in day for y in (abs(x), -abs(x))]
        elif not b.get('gia_tri') and goc < 0:
            day = [-abs(x) for x in day]
        chon = [{ten: gon(goc * he_so)}] + [{ten: gon(x * he_so)} for x in dict.fromkeys(day) if not bang(x, goc)]
        self.bien.append({'ten': ten, 'chon': chon})

    @staticmethod
    def _trong(dl, x) -> bool:
        a, b = (v * DON_VI[dl['don_vi']] for v in dl['khoang'])
        x = abs(x) if a >= 0 else x
        return a * (1 - 1e-9) - 1e-300 <= x <= b * (1 + 1e-9)

    def _ghi_nhan(self, dl, goc_si):
        if not self._trong(dl, goc_si):
            self._sgk.setdefault(dl['ten'], (dl, []))[1].append(abs(goc_si))
        elif not dl['da_doi_chieu']:
            x = ('uoc_luong', f'{dl["ten"]} {_tp(dl["khoang"][0])}–{_tp(dl["khoang"][1])} {dl["don_vi"]}'.strip())
            if x not in self.nhan:
                self.nhan.append(x)

    def _nhan_sgk(self):
        """Mỗi đại lượng ngoài khoảng thực tế một nhãn, nêu cỡ của câu gốc bên cạnh cỡ ngoài đời."""
        for ten, (dl, ds) in self._sgk.items():
            dv = dl['don_vi']
            if dv == 'nC' and max(ds) >= 1e-6:
                dv = 'µC'
            a, b = (in_so(x / DON_VI[dv], '~2') for x in (min(ds), max(ds)))
            self.nhan.insert(0, ('sgk', f'{ten}: câu gốc {a if a == b else a + "–" + b} {dv}, ngoài đời chừng {_tp(dl["khoang"][0])}–{_tp(dl["khoang"][1])} {dl["don_vi"]}'))

    def _thuc_te(self):
        """Khoảng cho đại lượng SUY RA: trong kho nếu câu gốc thực tế, không thì quanh giá trị gốc."""
        self.khoang = []
        for t in self.d.get('thuc_te') or []:
            if not t.get('dl'):                         # không gắn kho: chỉ giữ cỡ của câu gốc
                f = self._bt(t.get('bt'))
                g = abs(f(self.goc))
                self.khoang.append((f, g / 5, g * 5))
                continue
            dl = kho()['dai_luong'].get(t['dl'])
            if not dl:
                raise LoiKhuon(f'"thuc_te": kho không có đại lượng "{t.get("dl")}"')
            f, h = self._bt(t.get('bt')), DON_VI[dl['don_vi']]
            g = abs(f(self.goc))
            a, b = (dl['khoang'][0] * h, dl['khoang'][1] * h) if self._trong(dl, g) else (g / 5, g * 5)
            self.khoang.append((f, a * (1 - 1e-9), b * (1 + 1e-9)))
            self._ghi_nhan(dl, g)

    # — tính —
    def _env(self, i):
        """Chỉ số lựa chọn của từng biến → toàn bộ giá trị (SI). None nếu phép tính không ra số."""
        env = dict(self.hang_so)
        for b, k in zip(self.bien, i):
            env.update(b['chon'][k])
        try:
            for t, f in self.suy_ra:
                env[t] = gon(float(f(env)))
                if t in self.do_dac:
                    goc, sai, le = self.do_dac[t]
                    h = DON_VI[self.dv[t]]
                    if any(i):                          # sai số của lần đo: theo bộ số, nên cùng hạt giống ra cùng bảng
                        u = zlib.crc32(f'{self.bam}:{tuple(i)}:{t}'.encode()) / 2 ** 31 - 1
                        env[t] = gon(round(env[t] * (1 + u * sai) / h, le) * h)
                        if goc and not env[t]:
                            raise LoiBieuThuc(f'số đo {t} làm tròn thành 0')
                    else:
                        if abs(env[t] / h - goc) > max(3 * sai * abs(goc), .55 * 10 ** -le) + 1e-9 * abs(goc):
                            raise LoiBieuThuc(f'số đo {t} của đề gốc là {_tp(goc)} mà công thức cho {in_so(env[t] / h, "~4")}')
                        env[t] = gon(goc * h)
        except LoiBieuThuc as e:
            self._vi_sao = str(e)
            return None
        return env

    def _hop_le(self, env, tron=True) -> bool:
        try:
            return (all(f(env) for f in self.rang_buoc) and all(a <= abs(f(env)) <= b for f, a, b in self.khoang)
                    and not (tron and any(cs(env[t] / DON_VI[self.dv[t]]) > n for t, n in self.tron.items())))
        except LoiBieuThuc:
            return False

    def doi_duoc(self) -> int:
        return sum(len(b['chon']) > 1 for b in self.bien)

    def tap(self) -> dict:
        """Mọi bộ số hợp lệ, xếp theo NHÓM kiểu đáp án: {khoá nhóm: [chỉ số]}. Tất định: không phụ thuộc hạt giống."""
        if self._tap is None:
            dai = [len(b['chon']) for b in self.bien]
            tong, can = math.prod(dai), min(2, self.doi_duoc())
            r = random.Random(self.bam)
            if tong <= THU_TOI_DA:
                ds = range(tong)
            else:
                ds = sorted({r.randrange(tong) for _ in range(THU_TOI_DA)})
                r.shuffle(ds)
            self._tap, n = {}, 0
            for s in ds:
                i = []
                for d in dai:
                    s, x = divmod(s, d)
                    i.append(x)
                if sum(x > 0 for x in i) < can:
                    continue
                env = self._env(i)
                if env is None or not self._hop_le(env):
                    continue
                self._tap.setdefault(self._nhom(env), []).append(tuple(i))
                n += 1
                if n >= GIU_TOI_DA and tong > THU_TOI_DA:
                    break
        return self._tap

    def _nhom(self, env):
        return str(gon(float(self.nhom_theo(env)), 4)) if self.nhom_theo else ''

    def so_bo(self) -> int:
        return sum(map(len, self.tap().values()))

    # — chữ —
    def hien(self, ten, env, dang='') -> str:
        if ten in self.chu:
            i = int(round(env[ten]))
            if dang or not 0 <= i < len(self.chu[ten]):
                raise LoiKhuon(f'biến chữ "{ten}" sai chỉ số hoặc sai dạng')
            return self.chu[ten][i]
        return in_so(env[ten] / DON_VI[self.dv[ten]], dang)

    def thay(self, mau, env) -> str:
        mau = nfc(mau)

        def mot(m):
            s = self.hien(m.group(1), env, m.group(2) or '')
            if m.group(2) == 'c' and re.search(r'(?<!\w)thứ\s+$', mau[:m.start()], re.I):
                s = {'một': 'nhất', 'bốn': 'tư'}.get(s, s)
            if m.group(1) in self.chu:
                return f'\x01{s.strip()}\x02'
            return f'${s}$' if '^' in s and mau.count('$', 0, m.start()) % 2 == 0 else s
        ra = _O.sub(mot, mau)
        if '\x01' not in ra:
            return ra
        # chữ thay vào giữa câu: AI hay quên hoặc thừa dấu cách ở hai đầu ("gấp ba" + "ở thể lỏng"). Chỉ đụng tới hai bên ô ấy: bảng căn cột bằng dấu cách phải còn nguyên
        ra = re.sub(r' *\x01\x02 *', lambda m: ' ' if ' ' in m.group(0) else '', ra)
        ra = re.sub(r' {2,}(?=\x01)|(?<=\x02) {2,}', ' ', re.sub(r'(?<=[^\W\d_])[\x01\x02]+(?=[^\W\d_])', ' ', ra))
        return re.sub(r'[\x01\x02]', '', ra).lstrip(' ' if mau[:1] != ' ' else '')

    def _cac_mau(self):
        d = self.d
        yield d.get('de')
        yield d.get('loi_giai')
        yield d.get('dap_an')
        yield (d.get('phuong_an') or {}).get('mau')
        for y in d.get('y') or []:
            yield y.get('giai')
            yield y.get('chu')
            yield _o_y(y).sub('', nfc(y.get('mau')))

    def _soat_o(self, mau):
        for m in _O.finditer(nfc(mau)):
            if m.group(1) not in self.dv or not dang_dung(m.group(2) or ''):
                raise LoiKhuon(f'ô {m.group(0)} không khớp biến nào hoặc sai dạng số')
        if re.search(r'\{\{\s*[A-Za-z]\w*\s*[^}:]*\}\}', _O.sub('', nfc(mau))):
            raise LoiKhuon(f'ô trống viết sai trong "{nfc(mau)[:60]}"')


# "({{q2}})" viết sẵn ngoặc phòng khi số âm: số dương thì bỏ ngoặc, "-8 + (6)" → "-8 + 6"
_NGOAC = re.compile(r'(?<![^\s+\-.={(|])\((\{\{[^{}]*\}\})\)(?!\s*[\^\w(])')


def _bo_ngoac(k, mau, env) -> str:
    return _NGOAC.sub(lambda m: m.group(1) if re.fullmatch(r'\d+(?:,\d+)?', k.thay(m.group(1), env)) else m.group(0), nfc(mau))


_AM = re.compile(r'(?<=[\d})])(\.|\s*(?:\\cdot|\\times|[·×+−-])\s*)([-−]\d+(?:,\d+)?(?:\.10\^\{-?\d+\})?)(?![\d,]*\d)')


def _gon_dau(giai) -> str:
    """Lời giải thay số: "8^2.-0,1" → "8^2.(-0,1)", "5 - -3" → "5 - (-3)", "= + 3π/4" → "= 3π/4", "1π" → "π", "1.180°" → "180°"."""
    giai = re.sub(r'(=\s*)\+\s*(?=[\w\\(√])', r'\1', _AM.sub(r'\1(\2)', giai))
    return re.sub(r'(?<![\d,.\w^_])(?<!\^\{)1(?:(?=\\pi(?![A-Za-z])|π)|\.(?=180(?:\^\{?\\circ|°)))', '', giai)


_khuon_dem = {}


def cac_hinh(x) -> list:
    """Mục "hinh" của khuôn: một mô tả hoặc danh sách mô tả."""
    return x if isinstance(x, list) else [x] if x else []


def cac_chuoi(x) -> list:
    """Mọi chuỗi nằm trong một mô tả hình."""
    if isinstance(x, str):
        return [x]
    return [s for y in (x.values() if isinstance(x, dict) else x if isinstance(x, list) else ()) for s in cac_chuoi(y)]


def _khuon(k) -> Khuon:
    """Khuôn thô → Khuon, nhớ lại theo nội dung khuôn + lần sửa kho (chọn số cho một khuôn mất tới 1 giây)."""
    if isinstance(k, Khuon):
        return k
    kho()
    ma = (json.dumps(k, sort_keys=True, ensure_ascii=False), KHO, _kho['moc'])
    if ma not in _khuon_dem:
        if len(_khuon_dem) > 300:                       # một đề có thể tới 70 câu; chọn lại số cho từng câu mất cả nửa phút
            _khuon_dem.clear()
        _khuon_dem[ma] = Khuon(json.loads(ma[0]))
    return _khuon_dem[ma]


# ── lắp câu ──────────────────────────────────────────────────────────────────
def _tri_so(k, env, dat):
    """Giá trị số của phương án (để loại phương án sát nhau): các ô không phải chữ."""
    return [env[t] for t in dat if t not in k.chu]


def _sat_nhau(a, b, lech=GAN_NHAU) -> bool:
    return bool(a) and len(a) == len(b) and all(abs(x - y) <= lech * max(abs(x), abs(y), 1e-300) for x, y in zip(a, b))


def _phuong_an(k, env, rng, goc) -> tuple:
    """→ ([phương án đúng, nhiễu 1, 2, 3], [lỗi ứng với từng nhiễu]). goc: lấy hết nhiễu có thể, để đối chiếu đề gốc."""
    pa = k.d.get('phuong_an') or {}
    o_dang = [(m.group(1), m.group(2) or '') for m in _O.finditer(nfc(pa.get('mau')))]
    o = [t for t, _ in o_dang]
    if not o:
        raise LoiKhuon('"phuong_an.mau" phải có ô trống')
    dung = k.thay(pa['mau'], env)
    ra, so, loi = [dung], [(_tri_so(k, env, o), [env[t] for t in o if t in k.chu])], [None]
    for n in pa.get('nhieu') or []:
        if n.get('khi') and not k._bt(n['khi'])(env):
            continue
        e = dict(env)
        for t, bt in n.items():
            if t in ('loi', 'khi'):
                continue
            if t not in o:
                raise LoiKhuon(f'phương án nhiễu đổi "{t}" nhưng mẫu phương án không có ô này')
            e[t] = gon(float(k._bt(bt)(env)))
        if any(t in k.tron and not re.search(r'[~.]', dang) and cs(e[t] / DON_VI[k.dv[t]]) > k.tron[t] + 1 for t, dang in o_dang):
            continue                                    # số lẻ hơn hẳn đáp án đúng thì học sinh loại được ngay
        try:
            s = k.thay(pa['mau'], e)
        except LoiBo:
            continue
        if any(k.dv[t] in KHONG_AM and e[t] <= 0 < env[t] for t in o):
            continue                                    # khối lượng, thời gian… âm: học sinh loại được ngay
        if not goc and sum(t not in k.chu for t in o) > 1 and any(t not in k.chu and env[t] and not .02 < abs(e[t] / env[t]) < 50 for t in o):
            continue                                    # "x = 400 cos(0,05t)" cạnh "x = 5 cos(4t)": AI đổi chỗ hai đại lượng khác đơn vị
        v = (_tri_so(k, e, o), [e[t] for t in o if t in k.chu])
        if s in ra or any((_sat_nhau(v[0], w[0]) or not v[0]) and v[1] == w[1] for w in so):
            continue
        ra.append(s)
        so.append(v)
        loi.append(n.get('loi') or '')
    if goc:
        return ra, loi
    if len(ra) < 4:
        raise LoiBo('không đủ ba phương án nhiễu khác nhau')
    chon = rng.sample(range(1, len(ra)), 3)
    return [ra[0]] + [ra[i] for i in chon], [None] + [loi[i] for i in chon]


def _o_y(y):
    """Ô mang con số (hoặc chữ) mà ý khẳng định: {{v}}, hoặc tên ghi ở "o" khi khuôn đã có biến tên v."""
    return re.compile(r'\{\{' + (y.get('o') or 'v') + r'(?::([^{}]*))?\}\}')


def _mot_y(k, y, env, rng, muon):
    """Một ý Đúng–Sai → (chữ, đúng?, lỗi của ý sai). muon: True / False / 'goc'."""
    if 'chu' in y:                                      # ý phát biểu: giữ nguyên chữ, đúng / sai do khuôn khai
        d = y.get('dung')
        return k.thay(y['chu'], env), d if isinstance(d, bool) else bool(k._bt(d)(env)), ''
    m = _o_y(y).search(nfc(y.get('mau')))
    if not m:
        raise LoiKhuon('ý tính toán phải có ô {{v}}')
    dang, h = m.group(1) or '', DON_VI.get(_dv(y.get('don_vi')))
    if h is None:
        raise LoiKhuon(f'đơn vị lạ "{y.get("don_vi")}"')
    cc = [nfc(x) for x in y.get('cac_chu') or []]            # ô {{v}} là chữ ("thiếu" / "thừa"): biểu thức cho chỉ số

    def in_v(v):
        return cc[int(v)] if cc else in_so(v / h, dang)
    dung = float(k._bt(y['dung'])(env))
    chu_dung = in_v(dung)

    def lap(s):
        if '^' in s and not cc and nfc(y['mau']).count('$', 0, m.start()) % 2 == 0:         # a.10^n đứng ngoài công thức
            s = f'${s}$'
        return k.thay(nfc(y['mau']).replace(m.group(0), s), env)
    if muon == 'goc':
        s = nfc(y['goc']) if cc else in_so(y['goc'], dang)
        return lap(s), s == chu_dung, ''
    if muon:
        return lap(chu_dung), True, ''
    ds = []
    for x in y.get('sai') or []:
        if x.get('khi') and not k._bt(x['khi'])(env):
            continue
        v = float(k._bt(x['bt'])(env))
        try:
            s = in_v(v)
        except LoiBo:
            continue
        if not cc and v <= 0 < dung and _dv(y.get('don_vi')) in KHONG_AM:
            continue                                    # "thời gian rơi là -1 s": thấy ngay là sai
        if s != chu_dung and (cc or v and not _sat_nhau([v], [dung], GAN_Y)):
            ds.append((s, x.get('loi') or ''))
    if not ds:
        raise LoiBo('ý này không có giá trị sai nào dùng được')
    s, loi = rng.choice(ds)
    return lap(s), False, loi


def _mo_ta(k, x, env):
    """Mô tả hình trong khuôn → mô tả cho bộ vẽ: chuỗi "=biểu thức" thành số, chuỗi khác thì thay ô trống."""
    if isinstance(x, dict):
        return {a: _mo_ta(k, b, env) for a, b in x.items()}
    if isinstance(x, list):
        return [_mo_ta(k, a, env) for a in x]
    if isinstance(x, str):
        return gon(float(k._bt(x[1:])(env)), 9) if x.startswith('=') else k.thay(x, env)
    return x


def o_dap_an(k: Khuon) -> list:
    """Các ô của đáp án: [(tên, dạng số)]; câu Đúng–Sai: ô khẳng định của từng ý tính toán."""
    if k.kieu == 'dung_sai':
        return [(y['dung'], _o_y(y).search(nfc(y['mau'])).group(1) or '') for y in k.d['y'] if 'mau' in y]
    mau = k.d['phuong_an']['mau'] if k.kieu == 'trac_nghiem' else k.d['dap_an']
    return [(m.group(1), m.group(2) or '') for m in _O.finditer(nfc(mau))]


LECH_IN = .02


def lech_in(k: Khuon, env) -> list:
    """Độ lệch tỉ đối giữa số IN RA và giá trị thật ở từng ô làm tròn của đáp án: [(tên, độ lệch)]."""
    ra = []
    for t, dang in o_dap_an(k):
        if t in k.dv and t not in k.chu and re.search(r'[~.]', dang):
            x = env[t] / DON_VI[k.dv[t]]
            v = doc_so(in_so(x, dang).lstrip('+'))
            ra.append((t, abs(abs(v) - abs(x)) / abs(x) if x and v is not None else 0.0))
    return ra


def _du_chu_so(k, t, dang, env) -> bool:
    m = re.fullmatch(r'\|?\+?([~.])(\d)', dang)
    if not m:
        return True
    s = in_so(env[t] / DON_VI[k.dv[t]], dang)
    return len(s.partition(',')[2]) == int(m.group(2)) if m.group(1) == '.' else len(re.sub(r'\D', '', s).lstrip('0')) >= int(m.group(2))


def _in_du(k: Khuon, env) -> bool:
    """Phương án "2 A" cho kết quả 1,58 A là sai. Số in ra chỉ được lệch tới 2 %, hoặc bằng mức chính đề gốc đã làm tròn; đề yêu cầu làm tròn thì theo đề."""
    if k.d.get('lam_tron'):                                                  # "đến hàng phần mười" mà ra đúng 5: ghi 5 hay 5,0 cũng cãi được, bỏ bộ số ấy
        du = [_du_chu_so(k, t, dang, env) or not _du_chu_so(k, t, dang, k.goc) for t, dang in o_dap_an(k) if t not in k.chu]
        return all(du)
    if not hasattr(k, '_lech_goc'):
        k._lech_goc = lech_in(k, k.goc)
    return all(x <= max(LECH_IN, 1.05 * g) for (_, x), (_, g) in zip(lech_in(k, env), k._lech_goc))


def _lap(k: Khuon, env, rng, mau_ds='goc', goc=False) -> dict:
    """Bộ số → câu hoàn chỉnh (chưa vẽ hình). goc: dựng lại câu gốc để đối chiếu."""
    d = k.d
    cau = {'type': {'trac_nghiem': 'trac_nghiem_lua_chon'}.get(k.kieu, k.kieu), 'text': k.thay(d.get('de'), env), 'options': [], 'sub_items': [],
           'correct_answer': '', 'images': [], 'solution_images': [], 'loi_nhieu': [], 'dap_an': ''}
    if not goc and not _in_du(k, env):
        raise LoiBo('đáp án in ra bị làm tròn quá thô')
    giai = k.thay(_bo_ngoac(k, d.get('loi_giai'), env), env)
    if k.kieu == 'trac_nghiem':
        pa, loi = _phuong_an(k, env, rng, goc)
        cau['dap_an'] = pa[0]
        if goc:
            cau['options'] = pa
        else:
            tt = list(range(4))
            rng.shuffle(tt)
            cau['options'] = [f'{CHU_CAI[i]}. {pa[j]}' for i, j in enumerate(tt)]
            cau['loi_nhieu'] = [loi[j] or '' for j in tt]
            cau['correct_answer'] = CHU_CAI[tt.index(0)]
            giai += f'\n=> Chọn {cau["correct_answer"]}.'
    elif k.kieu == 'dung_sai':
        ys = d.get('y') or []
        if len(ys) != 4:
            raise LoiKhuon('câu đúng–sai phải có 4 ý')
        muon = ['goc'] * 4
        if not goc:
            muon = [_mot_y(k, y, k.goc, None, 'goc')[1] for y in ys]             # mẫu Đ/S của câu gốc
            if mau_ds == 'tron':
                co = [i for i, y in enumerate(ys) if 'chu' not in y]
                for _ in range(20):
                    for i in co:
                        muon[i] = rng.random() < .5
                    that = [m if i in co else _mot_y(k, ys[i], env, None, True)[1] for i, m in enumerate(muon)]
                    if len(set(that)) > 1:                                       # không để cả bốn ý cùng Đúng hoặc cùng Sai
                        break
        kq = [_mot_y(k, y, env, rng, m) for y, m in zip(ys, muon)]
        cau['sub_items'] = [f'{"abcd"[i]}) {x[0]}' for i, x in enumerate(kq)]
        cau['correct_answer'] = cau['dap_an'] = ''.join('Đ' if x[1] else 'S' for x in kq)
        cau['loi_nhieu'] = [x[2] for x in kq]
        dong = [f'{"abcd"[i]}) {"Đúng" if x[1] else "Sai"}. {k.thay(y.get("giai"), env)}' for i, (x, y) in enumerate(zip(kq, ys))]
        giai = '\n'.join(([giai] if giai else []) + dong)
    else:
        cau['dap_an'] = k.thay(d.get('dap_an'), env)
        if not cau['dap_an']:
            raise LoiKhuon('thiếu "dap_an"')
        if k.kieu == 'tra_loi_ngan':
            cau['correct_answer'] = cau['dap_an']
            if doc_so(cau['dap_an']) is None or '^' in cau['dap_an']:
                raise LoiKhuon(f'đáp án trả lời ngắn phải là một số, đang là "{cau["dap_an"]}"')
            if not goc and len(cau['dap_an']) > 4:
                raise LoiBo('đáp án dài hơn 4 ô của phiếu trả lời')
            giai += f'\n=> Đáp số: {cau["dap_an"]}'
    cau['ai_solution'] = _gon_dau(giai.strip())
    cau['cho_ve'] = {x: [_mo_ta(k, z, env) for z in cac_hinh(d[y])] for x, y in (('images', 'hinh'), ('solution_images', 'hinh_giai')) if d.get(y)}
    return cau


def hinh_xau(cho_ve: dict) -> None:
    """Bộ số cho hình khó đọc (vạch chia sát nhau, góc quá nhỏ, nhãn đè lên nét): ném LoiBo để lấy bộ khác."""
    from core import ve_vecto as V
    for m in cho_ve.get('images') or []:
        x = V.xau(m)
        if x:
            raise LoiBo('hình khó đọc: ' + x)


def chu_hinh(cho_ve: dict) -> str:
    """Số liệu trên hình của đề, viết thành chữ để so hai câu."""
    return json.dumps(cho_ve.get('images') or [], ensure_ascii=False)


def ve(cau: dict, thu_muc: str = None) -> dict:
    """Vẽ mới mọi hình của câu bằng bộ vẽ chung. Bộ vẽ tự đối chiếu mô tả với chữ của câu; lệch thì ném LoiKhuon (Q5)."""
    from core import ve_vecto as V
    from core.hinh_giai import ve_mo_ta
    de = '\n'.join([cau['text'], V.CHO_CHON, *cau['sub_items'], *cau['options']])
    for x, ds in cau['cho_ve'].items():
        cau[x] = []
        for mo_ta in cac_hinh(ds):
            im, loi = ve_mo_ta(mo_ta, de_rieng(de, mo_ta, cac_hinh(ds)), cau['ai_solution'], thu_muc)
            if not im:
                raise LoiKhuon(f'hình không vẽ được: {loi}')
            cau[x].append(im)
    cau['cho_ve'] = {}
    return cau


def _xong(k, cau, env, i, hat_giong, mau_ds) -> dict:
    bo = {}
    for b, j in zip(k.bien, i):
        for t in b['chon'][j]:
            bo[t] = k.chu[t][int(env[t])] if t in k.chu else gon(env[t] / DON_VI[k.dv[t]], 9)
    cau['nhan'] = [{'loai': a, 'chu': c} for a, c in k.nhan]
    cau['doi'] = [{'ten': t, 'don_vi': k.dv[t], 'cu': (k.chu[t][int(k.goc[t])] if t in k.chu else gon(k.goc[t] / DON_VI[k.dv[t]], 9)), 'moi': v}
                  for t, v in bo.items() if k.goc[t] != env[t]]
    cau['nguon_goc'] = {'khuon': k.bam, 'ma': k.ma, 'hat_giong': hat_giong, 'mau_ds': mau_ds, 'bo_so': bo}
    return cau


def _cac_so(s) -> list:
    return sorted(re.findall(r'\d+(?:,\d+)?(?:\.10\^\{-?\d+\})?|(?<!\w)(?:' + '|'.join([*SO_CHU[1:], *SO_THU]) + r')(?!\w)', s.lower()))


def _khac_goc(k, cau) -> bool:
    """Đáp án phải khác câu gốc (đúng–sai: ít nhất nửa số ý tính toán có chữ khác), và số liệu không phải số cũ đổi chỗ, đổi dấu."""
    if not hasattr(k, '_cau_goc'):
        k._cau_goc = _lap(k, k.goc, random.Random(0), goc=True)
    chu = [c['text'] + ('\n'.join(c['sub_items']) if k.kieu == 'dung_sai' and not _O.search(nfc(k.d['de'])) else '') for c in (cau, k._cau_goc)]      # số liệu nằm cả ở các ý
    chu = [x + chu_hinh(c['cho_ve']) for x, c in zip(chu, (cau, k._cau_goc))]                       # và cả trên hình
    if _cac_so(chu[0]) == _cac_so(chu[1]) and k.kieu != 'tra_loi_ngan':
        return False
    if k.kieu != 'dung_sai':
        return cau['dap_an'] != k._cau_goc['dap_an']
    co = [i for i, y in enumerate(k.d['y']) if 'chu' not in y]
    return 2 * sum(cau['sub_items'][i] != k._cau_goc['sub_items'][i] for i in co) >= len(co)


VE_HONG = 12                            # thử vẽ hỏng bấy nhiêu bộ số liền thì thôi


def ve_thu(ds) -> None:
    """Vẽ thật các hình của câu mới (cùng bộ số thì lần sau dùng lại ảnh). Không vẽ được thì ném LoiBo để chọn bộ số khác."""
    from core import hinh_khuon as H
    try:
        for x in ds:
            H.ve(x)
    except LoiKhuon as e:
        raise LoiBo(str(e)) from None


def sinh(khuon, hat_giong=0, mau_ds='goc', ve_hinh=True, thu_muc=None, tranh=(), thu_ve=False) -> dict:
    """Một câu mới. mau_ds: 'goc' giữ mẫu Đ/S của câu gốc · 'tron' trộn lại. tranh: các bộ số (tuple) đã dùng.
    ve_hinh=False: hình để ở 'cho_ve', phải gọi ve() trước khi dùng câu. thu_ve: vẽ thử hình của đề, bộ số nào vẽ không được thì bỏ."""
    k = _khuon(khuon)
    tap = k.tap()
    if not tap:
        raise LoiKhuon('không có bộ số nào thoả mọi ràng buộc')
    rng, nhom, vi = random.Random(f'{k.bam}:{hat_giong}'), sorted(tap), 'hết bộ số chưa dùng'
    can = [math.sqrt(len(tap[x])) for x in nhom]        # chọn KIỂU đáp án trước, số sau; kiểu hiếm được nâng lên nhưng không tới mức lặp mãi vài bộ
    hong = 0
    for _ in range(400):
        i = rng.choice(tap[rng.choices(nhom, can)[0]])
        if i in tranh:
            continue
        env = k._env(i)
        try:
            cau = _lap(k, env, rng, mau_ds)
            if not _khac_goc(k, cau):
                raise LoiBo('đáp án trùng câu gốc')
            hinh_xau(cau['cho_ve'])
        except LoiBo as e:
            vi = str(e)
            continue
        if thu_ve and hong < VE_HONG:
            try:
                ve_thu([cau['cho_ve']])
            except LoiBo as e:
                vi, hong = str(e), hong + 1
                if hong == VE_HONG:
                    break
                continue
        _xong(k, cau, env, i, hat_giong, mau_ds)
        cau['_i'] = i
        return ve(cau, thu_muc) if ve_hinh else cau
    raise LoiKhuon(f'không lắp được câu nào: {vi}')


def sinh_nhieu(khuon, n: int, hat_giong=0, **kw) -> list:
    """n câu có bộ số khác nhau; hết bộ số thì trả ít hơn."""
    k, ra, da = _khuon(khuon), [], set()
    while len(ra) < min(n, k.so_bo()):
        try:
            c = sinh(k, f'{hat_giong}.{len(ra)}', tranh=da, **kw)
        except LoiKhuon:
            if not ra:
                raise
            break
        da.add(c['_i'])
        ra.append(c)
    return ra


def dung_lai(khuon, nguon: dict, **kw) -> dict:
    """Dựng lại câu từ 'nguon_goc' đã lưu. Kho hoặc khuôn đã sửa thì hạt giống cũ có thể ra số khác: báo, không trả câu lạ."""
    k, kw = _khuon(khuon), {'thu_ve': True, **kw}          # câu đã sinh có vẽ thử: bộ số nào vẽ không được đã bị bỏ, dựng lại cũng phải bỏ
    if nguon.get('khuon') != k.bam:
        raise LoiKhuon('khuôn đã sửa sau khi sinh câu này')
    hg = str(nguon['hat_giong'])
    if '.' in hg:                                       # câu thứ m của sinh_nhieu: chạy lại các câu trước để tránh đúng bộ số
        goc, m = hg.rsplit('.', 1)
        c = sinh_nhieu(k, int(m) + 1, goc, mau_ds=nguon['mau_ds'], **kw)[-1]
    else:
        c = sinh(k, nguon['hat_giong'], nguon['mau_ds'], **kw)
    if c['nguon_goc']['bo_so'] != nguon['bo_so']:
        raise LoiKhuon('kho đại lượng đã sửa sau khi sinh câu này')
    return c


# ── thử khuôn ────────────────────────────────────────────────────────────────
def _gon_chu(s) -> str:
    """So hai đoạn chữ: bỏ khoảng trắng, thống nhất gạch ngang và dấu nhân trước 10^."""
    s = nfc(s).translate(str.maketrans({'−': '-', '–': '-', '—': '-', '·': '.', '\u00a0': ' '}))
    s = re.sub(r'\\(?:cdot|times)(?=\s*10\s*\^)', '.', s)
    s = re.sub(r'\s+|\\[,;! ]', '', s)
    s = re.sub(r'10\^(-?\d+)', r'10^{\1}', s).replace('10^{+', '10^{')
    s = re.sub(r'(?<![\d.,])(\d+)\.(\d+)(?![\d.,^]|\.?\d)', lambda m: m.group(0) if len(m.group(2)) == 3 else f'{m.group(1)},{m.group(2)}', s)     # "1.8" gõ kiểu Anh
    return re.sub(r'(,\d*?)0+(?!\d)', lambda m: m.group(1).rstrip(','), s)                                                          # "2,50" và "2,5" là một số


_NHAN_NGUON = re.compile(r'^\s*(?:\((?:SBT|SGK|KNTT|CTST|CD|TN|Đề)[^)]*\)\s*|\[[^\[\]{}$]{1,30}\]\s*|\d+\.\d+\s+)+')     # "(SBT KNTT) …", "[VNA] …", "5.1 …"


_MU_TREN = re.compile(r'[⁺⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+')


def _gon_so(s) -> str:
    """_gon_chu() khi so đề dựng lại với đề gốc: 10⁻⁶ gõ bằng chữ nhỏ và $10^{-6}$ là một, dấu $ bọc quanh số không kể."""
    s = _MU_TREN.sub(lambda m: '^{' + m.group(0).translate(str.maketrans('⁺⁻⁰¹²³⁴⁵⁶⁷⁸⁹', '+-0123456789')) + '}' if len(m.group(0)) > 1 or m.string[:m.start()].endswith('10') else m.group(0), nfc(s))
    return _gon_chu(s).replace('$', '')


def _bo_nhan(s) -> str:
    return re.sub(r'^\s*\*{0,2}\(?[A-Da-d]\s*[.)]\*{0,2}\s*', '', nfc(s))


def _khac_cho_nao(a, b) -> str:
    a, b = _gon_so(a), _gon_so(b)
    n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return f'khuôn ra "…{a[max(0, n - 15):n + 25]}…", đề gốc "…{b[max(0, n - 15):n + 25]}…"'


def so_cung(k: Khuon, chu=None, kem_sau=False) -> list:
    """Các con số còn nằm cứng trong đề (hoặc trong đoạn "chu"), trừ hằng số đã khai và số có lí do ở "giu_so" (Q6)."""
    s = re.sub(r'\(\d{1,2}\)|\d\s+(?:chữ\s+)?số\s+(?:có nghĩa|sau dấu phẩy|(?:ở\s+)?(?:phần\s+)?thập phân)', ' ', _O.sub(' ', nfc(k.d.get('de') if chu is None else chu)))        # "quả cầu (1)", "2 chữ số sau dấu phẩy" không phải số liệu
    s = re.sub(r'[_^]\s*(?:\{[^{}]*\}|\w)', '', re.sub(r'\.\s*10\s*\^\s*\{?(-?\d+)\}?', r'e\1', s))        # chỉ số, số mũ không phải dữ kiện
    ra = []
    for m in re.finditer(r'(?<![\w,.])\d+(?:,\d+)?(?:e-?\d+)?(?![\d,]*\d)', s):
        v = float(m.group(0).replace(',', '.'))
        if not v or any(bang(v, h, 1e-3) for h in k.hang_so.values()) or any((g := doc_so(x)) is not None and bang(v, abs(g)) for x in (k.d.get('giu_so') or {})):
            continue
        ra.append((m.group(0), s[m.end():m.end() + 30]) if kem_sau else m.group(0))
    return ra


def thu_khuon(khuon, cau_goc: dict, so_thu=30) -> dict:
    """Khuôn có tái tạo đúng câu gốc không, sinh được bao nhiêu bộ số. Không gọi AI, không vẽ hình.
    → {'trang_thai': 'dat' | 'loi' | 'giu_nguyen', 'loi': […], 'nhac': […], 'dap_an_goc', 'so_bo', 'nhom', 'nhieu_khop', 'nhan'}."""
    kq = {'trang_thai': 'loi', 'loi': [], 'nhac': [], 'dap_an_goc': '', 'so_bo': 0, 'nhom': {}, 'nhieu_khop': None, 'nhan': []}
    loi, nhac = kq['loi'], kq['nhac']
    if isinstance(khuon, dict) and khuon.get('giu_nguyen'):
        kq.update(trang_thai='giu_nguyen', nhac=[str(khuon['giu_nguyen'])])
        return kq
    co_hinh = bool(cau_goc.get('images')) or any(cau_goc.get('option_images') or [])
    try:
        k = _khuon(khuon)
        kq['nhan'] = [{'loai': a, 'chu': c} for a, c in k.nhan]
        if co_hinh and not k.d.get('hinh'):
            loi.append('câu gốc có hình mà khuôn không khai cách vẽ lại; đề mới không được đi với hình cũ nên giữ nguyên câu gốc')
        if not co_hinh and not cau_goc.get('hinh_chung') and re.search(r'hình (?:vẽ|bên|sau|dưới)|đồ thị (?:bên|sau|dưới)|như hình', cau_goc.get('text', ''), re.I) and not k.d.get('hinh'):
            loi.append('đề nhắc tới hình nhưng câu gốc không kèm hình nào')
        sc = so_cung(k)
        if sc:
            loi.append(f'đề còn số chưa đưa vào biến: {", ".join(sc)} (hằng số thì khai "hang_so", số không đổi thì ghi lí do ở "giu_so")')
        if not k._hop_le(k.goc, tron=False):
            loi.append('số gốc không thoả ràng buộc của chính khuôn')
        cau = _lap(k, k.goc, random.Random(0), goc=True)
        from core.ve_vecto import CHO_CHON
        loi += thu_hinh(cau['cho_ve'], '\n'.join([cau['text'], CHO_CHON, *(cau_goc.get('sub_items') or []), *(cau_goc.get('options') or [])]), getattr(k, 'hinh_kem', ()))
        goc = {x: nfc(cau_goc.get(x)) if x == 'text' else [nfc(y) for y in cau_goc.get(x) or []] for x in ('text', 'options', 'sub_items')}
        m = _NHAN_NGUON.match(goc['text'])
        if m:                                                   # câu đổi số không còn là câu của sách: không mang nhãn nguồn theo
            goc['text'] = goc['text'][m.end():]
            nhac.append(f'bỏ nhãn đầu câu "{m.group(0).strip()}"')
        for sai, dung in k.d.get('sua_chu') or []:              # lỗi gõ trong đề gốc: sửa chữ được, sửa số thì không
            if re.search(r'\d', sai + dung):
                loi.append(f'"sua_chu" không được đụng tới con số ("{sai}")')
            if not any(sai in y for y in [goc['text'], *goc['sub_items'], *goc['options']]):
                loi.append(f'"sua_chu": đề gốc không có "{sai}"')
            goc['text'] = goc['text'].replace(sai, dung)
            for x in ('options', 'sub_items'):
                goc[x] = [y.replace(sai, dung) for y in goc[x]]
            nhac.append(f'đã sửa chữ gõ sai trong đề gốc: "{sai}" → "{dung}"')
        if _gon_so(cau['text']) != _gon_so(goc['text']):
            loi.append('không tái tạo được đề gốc: ' + _khac_cho_nao(cau['text'], goc['text']))
        da = str(cau_goc.get('correct_answer') or '')
        if k.kieu == 'trac_nghiem':
            pa = [_gon_so(_bo_nhan(x)).rstrip('.') for x in goc['options']]
            ta = [_gon_so(x).rstrip('.') for x in cau['options']]
            vt = [i for i, x in enumerate(pa) if x == ta[0]]
            kq['nhieu_khop'] = sum(x in ta[1:] for x in pa)
            if len(vt) != 1:
                loi.append(f'tính ra "{cau["dap_an"]}" nhưng đề gốc {"không có phương án này" if not vt else "có hai phương án như vậy"}: khuôn sai, hoặc đề gốc sai')
            else:
                kq['dap_an_goc'] = CHU_CAI[vt[0]]
        else:
            kq['dap_an_goc'] = cau['dap_an']
        if k.kieu == 'dung_sai':
            for a, b in zip(cau['sub_items'], goc['sub_items'] + [''] * 4):
                if _gon_so(_bo_nhan(a)) != _gon_so(_bo_nhan(b)):
                    loi.append(f'ý {a[0]}: ' + _khac_cho_nao(_bo_nhan(a), _bo_nhan(b)))
        so = [doc_so(re.sub(r'\$|\s', '', _gon_chu(x))) for x in (da, kq['dap_an_goc'])] if k.kieu == 'tra_loi_ngan' else [None]
        if da and kq['dap_an_goc'] and _gon_chu(da) != _gon_chu(kq['dap_an_goc']) and (None in so or not bang(*so)):
            loi.append(f'đáp án gốc ghi "{da}", khuôn tính ra "{kq["dap_an_goc"]}"')
        if not da:
            nhac.append('đề gốc không kèm đáp án để đối chiếu')
        kq['so_bo'], kq['nhom'] = k.so_bo(), {a: len(b) for a, b in k.tap().items()}
        if not kq['so_bo']:
            loi.append('không có bộ số nào thoả mọi ràng buộc')
        elif kq['so_bo'] < 10:
            nhac.append(f'chỉ có {kq["so_bo"]} bộ số')
        if not loi:
            _thu_sinh(k, so_thu, loi, nhac)
    except (LoiKhuon, LoiBo, LoiBieuThuc) as e:
        loi.append(str(e))
    except Exception as e:  # noqa: BLE001 — khuôn do AI viết có thể sai kiểu dữ liệu ở bất kì đâu, không được làm app dừng
        loi.append(f'khuôn sai cấu trúc ({type(e).__name__}: {e})')
    if not loi:
        kq['trang_thai'] = 'dat'
    return kq


def de_rieng(de, m, ds) -> str:
    """Đề để soát hình m: câu có nhiều hình thì đường (2), điểm B đã có ở hình khác không tính là thiếu ở hình này."""
    from core.ve_do_thi import ten_tren_hinh
    if m.get('loai') != 'do_thi':
        return de
    co = {t for x in ds if x is not m for t in (ten_tren_hinh(x) if x.get('loai') == 'do_thi' else [str(z.get(a) or '').strip() for z in x.get('diem') or [] for a in ('ten', 'nhan')] + [str(z.get('ten') or '') for z in x.get('linh_kien') or []] + [str(z) for z in x.get('hai_dau') or []])}
    for t in co - ten_tren_hinh(m) - {''}:
        de = re.sub(r'(?<!\w)\(?' + re.escape(t.strip('()')) + r'\)?(?!\w)', '□', de or '')
    return de


def thu_hinh(cho_ve: dict, de: str, kem=()) -> list:
    """Hình vẽ lại bằng số GỐC có hợp lệ không → [lỗi]. kem: các hình khác đi cùng câu (hình dùng chung của nhóm)."""
    from core import ve_vecto as V
    ra, ds = [], cho_ve.get('images') or []
    for m in ds:
        loi = V.kiem(m, de_rieng(de, m, [*ds, *kem]))
        ra += ['hình vẽ bằng số gốc: ' + x for x in loi or ([V.xau(m)] if V.xau(m) else [])]
    return ra


def _thu_sinh(k, n, loi, nhac):
    """Sinh thử n câu: lắp được, công thức sạch, hình khớp chữ."""
    from core import ve_vecto as V
    from core.latex_normalize import prepare_word_math
    from core.page_gate import doc_problems
    hang = []
    for h in range(n):
        c = sinh(k, f'thu{h}', 'tron' if h % 2 else 'goc', ve_hinh=False)
        v = [so_dau(_bo_nhan(x)) for x in c['options']]
        if v and None not in v and len(set(v)) > 1:
            d = v[CHU_CAI.index(c['correct_answer'])]
            hang.append('lớn nhất' if d == max(v) else 'nhỏ nhất' if d == min(v) else '')
        chu = [c['text'], *c['options'], *c['sub_items'], c['ai_solution']]
        if '{{' in ''.join(chu):
            loi.append('còn ô trống chưa điền')
        ban = doc_problems([prepare_word_math(re.sub(r'^\s*\|.*\|\s*$', lambda m: m.group(0).replace('|', ' '), x)) for x in '\n'.join(chu).split('\n')])      # hàng của bảng số liệu: soi từng ô
        if ban:
            loi.append(f'công thức hỏng khi xuất Word: {ban[0][1]} ("{ban[0][2][:80]}")')
        de = '\n'.join([c['text'], V.CHO_CHON, *c['sub_items'], *c['options']])
        for ds in c['cho_ve'].values():
            loi += ['hình: ' + x for m in ds for x in V.kiem(m, de_rieng(de, m, [*ds, *getattr(k, 'hinh_kem', ())]), c['ai_solution'])]
        if loi:
            nhac.append(f'bộ số gây lỗi: {c["nguon_goc"]["bo_so"]}')
            return
    for x in ('lớn nhất', 'nhỏ nhất'):
        if len(hang) >= 10 and hang.count(x) >= .9 * len(hang):
            nhac.append(f'đáp án đúng hầu như luôn là số {x}, học sinh đoán được: thêm lỗi sai cho giá trị {"lớn" if x == "lớn nhất" else "nhỏ"} hơn đáp án')
