# -*- coding: utf-8 -*-
"""Hình vectơ cho LỜI GIẢI (Thầy yêu cầu 26/12/2026): câu cần phân tích / tổng hợp lực, biểu diễn đại
lượng vectơ thì lời giải kèm hình do app tự vẽ.

AI chỉ khai DỮ KIỆN bằng một dòng `[HÌNH] {json}` ở cuối lời giải; hướng, độ lớn, tổng vectơ do MÃ tính
theo định luật (core/ve_vecto.py) rồi vẽ. Khai lệch với đề hoặc với kết quả của chính lời giải thì KHÔNG
vẽ và báo lí do, không bao giờ để hình sai đi với lời giải. Ví dụ, minh hoạ, luyện tập xét như nhau.

    can_hinh(đề)              0 không · 1 để AI quyết · 2 bắt buộc
    dan_ve(đề các câu)        phần dặn AI nối vào cuối đề (chỉ khi có câu cần)
    tach_hinh(lời giải thô)   (lời giải sạch, [mô tả])
    ve_mo_ta(mô tả, đề)       (Image | None, lí do không vẽ)
"""
import hashlib
import json
import os
import re
import unicodedata

from core.document_model import Image

_CHAC = [   # đề nói rõ tình huống phải dựng vectơ
    r'(?:lực|lực điện|lực tĩnh điện|cường độ điện trường|cảm ứng từ)[^.;?]{0,25}tổng hợp', r'(?<!phối )(?<!phù )hợp lực(?! lượng)',
    r'tổng hợp (?:\d+ |hai|ba|các|của)[^.;?]{0,12}lực', r'mặt phẳng nghiêng|mặt nghiêng|mặt dốc',
    r'(?:dây(?! dẫn)|sợi chỉ|con lắc)[^.;?]{0,60}(?:lệch|hợp với|tạo với)[^.;?]{0,40}(?:góc|thẳng đứng)',
    r'(?:vẽ|biểu diễn)(?:(?!đồ thị|phụ thuộc|đường sức|sơ đồ)[^.;?]){0,40}(?:vect[ơo]|\\vec|lực|cường độ điện trường|vận tốc)',
    r'(?:treo|dây)[^?]{0,250}lực căng|lực căng[^?]{0,120}(?:dây|treo)[^?]{0,120}góc|góc lệch[^.;?]{0,25}(?:dây|con lắc)',
    r'ném (?:ngang|xiên)', r'(?:ném|bắn|phóng|sút|được đá|đá (?:một )?quả)[^.;?]{0,90}(?:hợp với|so với|nghiêng|theo)[^.;?]{0,30}(?:góc|phương (?:nằm )?ngang)',
    r'giản đồ (?:vect[ơo]|fre)', r'đồng quy',
    r'(?:hai|ba|2|3) lực[^?]{0,120}(?:vuông góc|đồng thời|(?:hợp|tạo) (?:với )?nhau|góc)',
    r'(?:ba|bốn|3|4) (?:điện tích|đỉnh)[^.;?]{0,120}(?:tam giác|hình vuông|đỉnh)', r'điện tích[^?]{0,200}(?:tam giác|trung trực|hình vuông)[^?]{0,200}(?:tính|tìm|xác định|độ lớn|bằng)',
    r'(?:lực|cường độ điện trường)[^.;?]{0,40}(?:do|gây ra)[^.;?]{0,30}(?:và|,)[^.;?]{0,30}(?:gây ra|tác dụng)',
    r'(?:hai|ba|bốn|2|3|4) điện tích[^?]{0,300}điện trường[^.;?]{0,60}(?:tại|ở) ',
    r'lực[^.;?]{0,40}song song[^.;?]{0,25}(?:cùng|ngược|trái) chiều|(?:cùng|ngược|trái) chiều[^.;?]{0,25}lực song song',
]
_CO_THE = [r'vect[ơo]|\\vec', r'lực căng', r'cân bằng', r'treo', r'góc \$?\\?(?:alpha|\d)|\d+\s*(?:°(?!\s*[CFK])|\^\s*\{?\\circ(?!\s*\}?\s*(?:\\(?:text|mathrm)\{)?\s*[CFK])|độ(?!\s*[CFK]))', r'vận tốc[^.;?]{0,30}(?:tổng hợp|đối với)', r'đường sức|điện trường đều',
           r'ngẫu lực|(?:quy tắc|cân bằng) mom?en|cánh tay đòn|trục quay|quay quanh (?:một )?(?:trục|điểm|bản lề|chốt)|điểm tựa|đòn bẩy|bập bênh|khiêng|gánh (?:một|hai)', r'thẳng hàng|nằm trên (?:đường|đoạn)', r'(?:lực|điện trường)[^.;?]{0,25}(?:cùng|ngược) (?:chiều|phương)', r'tổng hợp (?:hai|2) dao động|dao động tổng hợp']
_CHAC, _CO_THE = (re.compile('|'.join(x), re.I) for x in (_CHAC, _CO_THE))
_TU_TRUONG = re.compile(r'dây dẫn|khung dây|cảm ứng từ|từ thông|từ trường', re.I)      # chưa có loại hình cho lực từ
_SO = re.compile(r'\d')


def de_day_du(q, ctx: str = '') -> str:
    """Chữ của câu để xét và đối chiếu dữ kiện: dữ liệu chung + đề, rồi ý và phương án (đánh dấu riêng vì có thể là phát biểu sai)."""
    from core.ve_vecto import CHO_CHON, CO_ANH
    kem = [*(q.sub_items or []), *(q.options or [])]
    anh = getattr(q, 'images', None) or getattr(q, 'shared_images', None) or any(getattr(q, 'option_images', None) or [])
    return '\n'.join(x for x in [ctx, q.text, CO_ANH if anh else '', CHO_CHON if kem else '', *kem] if x)


def can_hinh(de: str) -> int:
    """2 = bắt buộc kèm hình · 1 = để AI tự quyết · 0 = không nhắc tới hình (không tốn lời dặn)."""
    s = unicodedata.normalize('NFC', re.sub(r'\s+', ' ', de or ''))
    s = re.sub(r'(đồ thị[^.;?]{0,60}?)(?:biểu diễn|diễn tả|mô tả)', r'\1', s, flags=re.I)      # "đồ thị biểu diễn vận tốc" không phải là vẽ vectơ
    if _TU_TRUONG.search(s) and not re.search('tổng hợp|hợp lực', s, re.I):
        return 0
    ten_q = {x.lower() for x in re.findall(r'(?<![A-Za-z])[qQ]\s*_?\s*\{?\s*(\w)\b', s)}
    chac = _CHAC.search(s) or (len(ten_q) >= 3 and re.search(r'lực[^.;?]{0,60}lên', s, re.I)) or (
        len(ten_q) >= 2 and re.search(r'điện trường[^.;?]{0,60}(?:tại|ở) ', s, re.I))
    if chac:
        return 2 if _SO.search(re.sub(r'[A-Za-z]_?\{?\d\}?|(?:định luật|bài|câu|hình|dạng)\s+\d+', '', s, flags=re.I)) or 'biểu thức' in s or 'công thức' in s else 1
    return 1 if _CO_THE.search(s) and _SO.search(s) else 0


# "[HÌNH] {…}", kể cả khi AI viết "**[HÌNH]:** {…}", "[HÌNH 1] `{…}`", "[HÌNH VẼ] [{…}]", trong ```json. "[HÌNH A]" là hình của phương án
_MO = re.compile(r'(?:```(?:json)?\s*)?\*{0,2}\[\s*H[ÌI]NH(?:\s+V[ẼE])?(?:\s*\d+)?\s*\]\s*\*{0,2}\s*:?\s*\*{0,2}\s*(?:```(?:json)?\s*|`)?\[?\s*(?=\{)', re.I)
_DONG_THUA = re.compile(r'^[ \t]*\*{0,2}\[\s*HÌNH(?: VẼ)?\s*\].*$', re.M)      # "[HÌNH] Không cần."


def _het_khoi(s: str, i: int) -> tuple:
    """JSON mở ở s[i] → (vị trí sau khối, chữ JSON). Không đóng ngoặc được thì chỉ lấy tới hết phần còn giống JSON, giữ lời giải phía sau."""
    j, sau, chuoi = i, 0, False
    while j < len(s):
        c = s[j]
        if chuoi:
            if c == '\\':
                j += 1
            elif c == '"':
                chuoi = False
        elif c == '"':
            chuoi = True
        elif c in '{[':
            sau += 1
        elif c in '}]':
            sau -= 1
            if not sau:
                return j + 1, s[i:j + 1]
        j += 1
    j = s.find('\n', i)
    while j >= 0 and re.match(r'\n\s*(?:["{}\[\]]|-?\d[\d.e+-]*\s*,?\s*[\]}]?\s*(?:\n|$))', s[j:]):
        j = s.find('\n', j + 1)
    j = len(s) if j < 0 else j
    return j, s[i:j]


def _doc_json(s: str):
    for them in ('', '}', '}}', ']}', '"}', '"}}'):         # thiếu dấu đóng ở cuối thì thêm vào
        try:
            return json.loads(s.rstrip().rstrip('`') + them)
        except ValueError:
            pass
    return None


def tach_hinh(giai):
    """Lời giải thô → (lời giải sạch, [mô tả]). JSON hỏng vẫn được gỡ khỏi lời giải, mô tả = None."""
    ra, ds, i = [], [], 0
    giai = unicodedata.normalize('NFC', giai or '')
    while True:
        m = _MO.search(giai, i)
        if not m:
            ra.append(giai[i:])
            break
        ra.append(giai[i:m.start()])
        j, chu = _het_khoi(giai, m.end())
        ds.append(_doc_json(chu))
        i = j + len(re.match(r'[}\]`]*(?:\s*```)?', giai[j:]).group(0))      # dấu đóng thừa
    sach = _DONG_THUA.sub('', ''.join(ra))
    return re.sub(r'\n{3,}', '\n\n', sach).strip(), ds


DAU_DAN = '''HÌNH VẼ CHO LỜI GIẢI — chỉ các câu kê ở cuối phần này. Viết lời giải như thường, rồi ở cuối lời giải của câu đó thêm MỘT dòng: [HÌNH] rồi một đối tượng JSON trên cùng dòng. Phần mềm tự tính hướng, độ dài và vẽ — KHÔNG tự tính toạ độ hay hướng, KHÔNG viết SVG, KHÔNG dùng dấu gạch chéo ngược trong JSON. Số theo đơn vị SI, trừ cạnh theo "dv". "kq" = các độ lớn bạn đã tính trong lời giải.'''
# loại hình → dòng dặn; câu nào được dùng loại nào do core/dinh_huong.py quyết (theo chữ của đề và bài học)
DONG_LOAI = {
    'dien': '''- Điện tích điểm (lực F hoặc cường độ điện trường E tại một điểm): {"loai":"dien","ve":"F","canh":{"AB":50,"AC":30,"BC":40},"dv":"cm","q":{"A":2.7e-7,"B":6.4e-7,"C":-1e-7},"tai":"C","ten_q":{"A":"q_1","B":"q_2","C":"q_3"},"ten":{"A":"F_{13}","B":"F_{23}"},"kq":{"F_{13}":2.7e-3,"F_{23}":3.6e-3,"F":4.5e-3}} — "ten" = tên lực do điện tích ở điểm đó gây ra, viết ĐÚNG như trong lời giải; tên điểm viết đúng như đề; chỉ có hai điện tích tác dụng lên nhau thì khai một cạnh, phần mềm tự vẽ cả cặp lực (F_{12} = lực q_1 tác dụng lên q_2) — thẳng hàng cũng khai 3 khoảng cách; trên 3 điểm thì thay "canh" bằng "diem":{"A":[0,10],…}; điện môi thêm "eps"; điểm trên trung trực thêm "trung_diem":"H"; bài chữ (a, x, q) thì đặt số tượng trưng, thêm "tuong_trung":true,"nhan_canh":{"AB":"2a"} và bỏ "kq".''',
    'treo': '''- Dây treo lệch góc, lực ngang: {"loai":"treo","goc":30,"P":0.02,"luc":"F","q":2e-7,"E":"phai","lech":"phai","kq":{"F":0.0115,"T":0.0231}} — hai quả cầu treo chung điểm đẩy nhau: bỏ "E", thêm "hai":true,"r":0.12''',
    'nghieng': '''- Mặt phẳng nghiêng: {"loai":"nghieng","goc":30,"m":2,"g":10,"mu":0.2,"chieu":"xuong","kq":{"N":17.3,"F_{ms}":3.46}} — "chieu" = chiều vật chuyển động: "xuong" hoặc "len". Có lực kéo, lực đẩy, lực căng dây dọc mặt dốc: thêm "F":số,"chieu_F":"len" hoặc "xuong" (lực căng thì thêm "ten_F":"T"). Vật đứng yên: bỏ "chieu", thêm "dung_yen":true (ma sát nghỉ khai "Fms"). Chuyển động đều: thêm "deu":true.''',
    'nem': '''- Ném: {"loai":"nem","v0":20,"goc":0,"h":45,"g":10,"t":2,"kq":{"t":3,"L":60}}''',
    'thanh': '''- Các lực đặt ở những điểm KHÁC NHAU của một vật (hợp lực hai lực song song, ngẫu lực, đòn bẩy, bập bênh, khiêng, thanh hay vật có trục quay): {"loai":"thanh","dv":"cm","luc":[{"ten":"F_1","do_lon":18,"x":0,"chieu":"len"},{"ten":"F_2","do_lon":6,"x":30,"chieu":"len"}],"tong":"F","kq":{"F":24,"d_1":7.5,"d_2":22.5}} — "x" = chỗ đặt lực, đo dọc thanh từ đầu trái, theo "dv"; "chieu" = "len" hoặc "xuong", lực xiên thì thay bằng "huong" (độ, tính từ phương ngang). Có trục quay hay điểm tựa: bỏ "tong", thêm "truc":{"ten":"O","x":12}, vật cân bằng thì thêm "can_bang":true, "kq" ghi lực và "d_1", "M_1" (không khai phản lực của trục). Ngẫu lực: bỏ "tong", thêm "ngau_luc":true, "kq" ghi "M". Thanh nghiêng: thêm "nghieng":30. Tên điểm: "diem":{"A":0,"B":30}. Các lực này KHÔNG cùng giá nên không được dùng loại "vecto".''',
    'vecto': '''- Các vectơ chung gốc (lực đồng quy, giản đồ vectơ quay thêm "truc":"x"): {"loai":"vecto","vt":[{"ten":"F_1","do_lon":6,"huong":60},{"ten":"F_2","do_lon":8,"huong":0}],"tong":"F","cung":[["F_2","F_1","60°"]],"kq":{"F":12.2}} — "huong" tính bằng độ từ trục ngang; trọng lực P luôn "huong":-90; ba lực cân bằng: "can_bang":true, bỏ "tong".''',
}
CUOI_DAN = '''- Bài tìm vị trí cân bằng: khai tại vị trí tìm được.'''
LOI_DAN = '\n'.join([DAU_DAN, *DONG_LOAI.values(), CUOI_DAN])


def _ten_loai(loai) -> str:
    return ' hoặc '.join(f'"{x}"' for x in loai)


def dan_ve(cau: dict) -> str:
    """cau: {số [CÂU n]: mức của can_hinh, hoặc (mức, [loại hình được dùng])} → đoạn dặn nối vào cuối đề; '' khi không câu nào cần.
    Chỉ đưa các dòng loại hình có câu dùng tới: AI không thấy loại khác thì không chọn bừa."""
    nhom, dung = {1: [], 2: []}, []
    for n, m in cau.items():
        muc, loai = m if isinstance(m, (tuple, list)) else (m, None)
        if muc not in nhom or loai == []:
            continue
        dung += [x for x in (loai or DONG_LOAI) if x in DONG_LOAI and x not in dung]
        nhom[muc].append(f'{n} (loai {_ten_loai(loai)})' if loai else str(n))
    if not dung:
        return ''
    return ('\n\n' + '\n'.join([DAU_DAN, *(DONG_LOAI[x] for x in DONG_LOAI if x in dung), CUOI_DAN])
            + ('\n- Mỗi câu chỉ được dùng loại hình ghi trong ngoặc ở dưới, vì đó là loại hợp với bài học của câu; tình huống của đề không khớp loại ấy thì không vẽ, KHÔNG tự chọn loại khác.'
               if '(loai' in str(nhom) else '')
            + (f'\nCÂU BẮT BUỘC CÓ HÌNH: {", ".join(nhom[2])}.' if nhom[2] else '')
            + (f'\nCÂU CHỈ VẼ NẾU LỜI GIẢI CẦN DỰNG VECTƠ (không thuộc các loại trên thì bỏ): {", ".join(nhom[1])}.' if nhom[1] else ''))


_KHONG_PHAI_DIEM = {'SI', 'KNTT', 'CTST', 'CD', 'SGK', 'SBT', 'THPT', 'NB', 'TH', 'VD', 'VDC', 'HS', 'GV', 'BT', 'II', 'III', 'IV', 'VI', 'TN', 'HSG', 'SGD', 'BGD', 'GD', 'DT',
                    'ID', 'GK', 'CK', 'HK', 'DE', 'BTVN', 'TP', 'HCM', 'HN'}
_TEN_LUC = re.compile(r'(?<![A-Za-z])(?:\\vec\s*\{?\s*)?([FEPTNQ])\}?\s*_\s*(?:\{([^{}]{1,14})\}|(\w))')


def _phang(s: str) -> str:
    """Tên lực viết phẳng để so: "P_{\\text{vật}}" → "P_{vật}"."""
    return re.sub(r'\\(?:text|mathrm|textit|mathit)\s*\{([^{}]*)\}', r'\1', s or '')


def _diem_trong_de(de: str) -> set:
    """Các chữ cái đặt tên điểm trong đề: "tam giác ABC", "tại A và B", "điểm M", "trung điểm I của AB"."""
    from core.ve_vecto import CHO_CHON
    s = re.sub(r'^\s*(?:\([^)]*\)\s*|\[[^\]]*\]\s*)+', '', (de or '').split(CHO_CHON)[0])      # "(SBT CD) …", "(TN THPT 2025) …"
    s = re.sub(r'[$\\{}]|mathrm|text', ' ', s)
    ra = {c for t in re.findall(r'\b[A-Z]{2,4}\b', s) if t not in _KHONG_PHAI_DIEM for c in t}
    for m in re.finditer(r'(?:điểm|đỉnh|tại|đặt ở)\s+(?:của \w+\s+)?([A-Z](?:\s*(?:,|và|;)\s*[A-Z]\b)*)\b', s):
        ra |= set(re.findall(r'[A-Z]', m.group(1)))
    return ra


def _khop_ten_diem(m: dict, de: str) -> str:
    """Tên điểm phải là của đề."""
    dung = set(m.get('diem') or {}) | {c for k in (m.get('canh') or {}) for c in k}
    trong_de = _diem_trong_de(de)
    la, thua = sorted(dung - trong_de), sorted(trong_de - dung)
    if trong_de and la and thua:
        return f'đề không có điểm {", ".join(la)}; đề đặt tên là {", ".join(sorted(trong_de))}'
    return ''


def _khop_ten_luc(t: dict, giai: str) -> str:
    """Tên lực trên hình phải là tên trong lời giải, không thì học sinh không đối chiếu được."""
    ten = {re.sub(r'[{}\s]', '', _phang(x)) for x in t['vt']}
    co = {re.sub(r'\s', '', f'{a}_{b or c}') for a, b, c in _TEN_LUC.findall(_phang(giai)) if a in {'F', 'E', *(x[:1] for x in ten)}}
    if t.get('cap') and {re.sub(r'[{}]', '', x) for x in t['cap']} & co:
        return ''
    sai = sorted(x for x in ten if '_' in x and x not in co)
    return f'tên lực {", ".join(sai)} không có trong lời giải (lời giải dùng {", ".join(sorted(co)[:6])}); khai lại ở "ten" và "kq"' if co and sai else ''


def ve_mo_ta(mo_ta, de: str = '', giai: str = '', thu_muc: str = None, bo_qua_ten: bool = False, loai: list = None) -> tuple:
    """Kiểm rồi vẽ một mô tả vào thư mục ảnh của app (hoặc thu_muc). → (Image, '') hoặc (None, lí do). Không bao giờ ném lỗi:
    hình hỏng không được làm mất lời giải. Tên file theo băm mô tả nên vẽ lại không đẻ thêm ảnh. loai: các loại hình hợp với câu
    (core/dinh_huong.loai_hinh); None = không xét."""
    if loai is not None and isinstance(mo_ta, dict) and mo_ta.get('loai') in DONG_LOAI and mo_ta['loai'] not in loai:
        return None, (f'loại hình "{mo_ta["loai"]}" không hợp với bài học của câu này, phải dùng {_ten_loai(loai)}' if loai else 'chưa có loại hình nào hợp với câu này')
    try:
        return _ve(mo_ta, de, giai, thu_muc, bo_qua_ten)
    except (OSError, MemoryError) as e:                 # đĩa đầy, tệp bị khoá: không phải lỗi của mô tả hình
        return None, f'lỗi tạm thời của máy: {str(e)[:200]}'
    except Exception as e:  # noqa: BLE001
        return None, f'không vẽ được: {str(e)[:200]}'


def _ve(mo_ta, de, giai, thu_muc, bo_qua_ten) -> tuple:
    from core import ve_vecto as V
    if not isinstance(mo_ta, dict):
        return None, 'mô tả hình không đọc được'
    if mo_ta.get('loai') == 'nghieng' and mo_ta.get('F') and not mo_ta.get('ten_F') and \
            re.search(r'\\vec\s*\{?\s*T\b', giai) and not re.search(r'\\vec\s*\{?\s*F\s*\}?(?!\s*_)', giai):
        mo_ta = {**mo_ta, 'ten_F': 'T'}                     # lời giải gọi là lực căng T
    mo_ta = V.chinh_don_vi(mo_ta, de, giai)
    loi = V.kiem(mo_ta, de, giai)
    if not loi and mo_ta.get('loai') in ('dien', 'thanh') and de:
        lech = '' if V.CO_ANH in de or mo_ta['loai'] == 'thanh' else _khop_ten_diem(mo_ta, de)
        # lực trên thanh: tên đề đã đặt (F_1 cho sẵn) thì lời giải không cần nhắc lại
        lech = lech or ('' if bo_qua_ten else _khop_ten_luc(V.tinh(mo_ta), f'{giai} {de}' if mo_ta['loai'] == 'thanh' else giai))
        loi = [lech] if lech else []
    if loi:
        return None, '; '.join(loi)[:400]
    if de and mo_ta.get('canh') and not mo_ta.get('tuong_trung'):      # độ dài đề không cho thì không ghi lên hình
        co = V.so_trong_de(de)
        an = [k for k, v in mo_ta['canh'].items() if not V._co_trong(V.so(v), co)]
        if an:
            mo_ta = {**mo_ta, 'an_canh': an}
    if not thu_muc:
        from config import UPLOAD_DIR
        thu_muc = os.path.join(UPLOAD_DIR, 'images')
    os.makedirs(thu_muc, exist_ok=True)
    ten = 've_' + hashlib.sha1((json.dumps(mo_ta, sort_keys=True, ensure_ascii=False) + V.PHIEN_BAN + (V.PHIEN_BAN_DE if mo_ta.get('loai') in V.HINH_DE else '')).encode()).hexdigest()[:14] + '.png'
    duong = os.path.join(thu_muc, ten)
    if mo_ta.get('loai') in V.HINH_DE and os.path.exists(duong):        # hình của đề: tên theo băm nội dung nên có sẵn là đúng hình ấy, luôn vẽ theo tỉ lệ
        from PIL import Image as PI
        with PI.open(duong) as im:
            return Image(filename=ten, width=im.size[0], height=im.size[1], mo_ta=mo_ta), ''
    tam = f'{duong}.{os.getpid()}.{id(mo_ta)}.png'
    try:
        r = V.ve(mo_ta, tam)
        os.replace(tam, duong)
    finally:
        if os.path.exists(tam):
            os.remove(tam)
    from PIL import Image as PI
    with PI.open(duong) as im:
        w, h = im.size
    im = Image(filename=ten, width=w, height=h, mo_ta=mo_ta)
    if not r['theo_ti_le']:
        im.caption = 'Hình không theo tỉ lệ'
    return im, ''


def tach_va_ve(giai: str, de: str, loai: list = None) -> tuple:
    """Lời giải AI trả → (lời giải sạch, [Image], lí do không vẽ | '')."""
    sach, ds = tach_hinh(giai)
    ra, loi = [], ''
    for m in ds[:2]:
        im, ly_do = ve_mo_ta(m, de, sach, loai=loai)
        if im:
            ra.append(im)
        else:
            loi = ly_do
    return sach, ra, '' if ra else loi


LOI_DAN_RIENG = '''Bạn khai dữ kiện để phần mềm vẽ hình vectơ cho lời giải bài Vật lí THPT. Đề và lời giải đã có sẵn, KHÔNG giải lại, KHÔNG sửa.
Với mỗi [CÂU n] trả đúng một dòng: [CÂU n] [HÌNH] {json}. Câu không thuộc loại nào dưới đây thì trả: [CÂU n] KHÔNG.

''' + LOI_DAN.split('\n', 1)[1]


def hoi_ve(cau: list, goi, cuoi: bool = True, loai: dict = None) -> dict:
    """Xin riêng mô tả hình cho các câu ĐÃ có lời giải. cau: [(id, đề, lời giải, lỗi lần trước)];
    goi(system, chữ) → câu trả lời của AI. cuoi: lượt hỏi cuối, tên lực lệch lời giải thì vẫn nhận. loai: {id: [loại hình hợp với câu]}.
    → {id: (Image | None, lí do)}."""
    ra, loai = {}, loai or {}
    for i in range(0, len(cau), 6):
        lo = cau[i:i + 6]
        chu = '\n\n'.join(f'[CÂU {n}]\nĐỀ: {de}\nLỜI GIẢI: {giai}' + (f'\n(Câu này chỉ được dùng loai {_ten_loai(loai[_id])}; không khớp thì trả KHÔNG.)' if loai.get(_id) else '') + (f'\n(Mô tả lần trước bị bác: {loi}. Khai lại cho đúng.)' if loi else '')
                          for n, (_id, de, giai, loi) in enumerate(lo, 1))
        try:
            tl = goi(LOI_DAN_RIENG, chu) or ''
        except Exception as e:  # noqa: BLE001
            ra.update({c[0]: (None, f'AI không trả lời: {str(e)[:150]}') for c in lo})
            continue
        manh = re.split(r'\*{0,2}\[\s*c[âa]u\s*(\d+)\s*\]\*{0,2}:?', tl, flags=re.I)
        theo = {int(manh[k]): manh[k + 1] for k in range(1, len(manh) - 1, 2)}
        for n, (qid, de, _g, _l) in enumerate(lo, 1):
            _s, ds = tach_hinh(theo.get(n) or (tl if len(lo) == 1 else ''))
            ra[qid] = ve_mo_ta(ds[0], de, _g, bo_qua_ten=cuoi, loai=loai.get(qid)) if ds else (None, 'AI cho rằng câu này không cần hình hoặc chưa có loại hình phù hợp')
    return ra
