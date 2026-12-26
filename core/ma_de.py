# -*- coding: utf-8 -*-
"""NHIỀU MÃ ĐỀ — từ một đề ra 2–8 mã đảo câu, đảo phương án, kèm bảng đáp án (docs/de-tuong-tu/KE-HOACH.md, giai đoạn 4). KHÔNG gọi AI.

    lap(doc, ['101', '102', …], hat_giong)   các mã, bảng đáp án, lời nhắc; dựng xong mã nào tự kiểm mã ấy (kiem_ma).
    xuat(ra, thu_muc, settings, …)           ghi Mã 101.docx, … và Bảng đáp án.xlsx.

M1  Mỗi mã có đúng các câu của đề gốc, không sửa chữ, trừ số câu và chữ cái đã đảo. kiem_ma so theo NỘI DUNG phương án đúng; sai là ném LoiMa.
M2  Chỉ đảo câu trong cùng một phần. Phần lý thuyết và ví dụ đứng yên chỗ cũ, câu đảo trong các chỗ còn lại.
M3  Câu ghép đi cả khối, giữ thứ tự; dữ liệu và hình chung ở câu đầu khối; "cho Câu 5 và Câu 6" đổi theo số câu mới.
M4  Câu nhắc câu khác ("ở câu 1", "câu trên", "đồ thị trên", "con lắc trên", "cho hai câu kế tiếp") dính với câu ấy thành một khối, số câu nhắc tới sửa theo số mới.
    Nhắc sang phần khác thì câu được nhắc đứng yên. Lời dặn cho cả phần ("trả lời từ câu 1 đến câu 18"), nhãn "Bài 1:", "mỗi câu 1 điểm" không phải chỗ nhắc: số giữ nguyên.
M5  Đảo phương án: hình phương án, đáp án, chữ cái trong lời giải đổi theo. Chữ A, B, C, D là kí hiệu vật lí thì giữ. Không chắc thì KHÔNG đảo phương án câu ấy và nói lí do.
    Phương án nhắc chữ cái khác → không đảo câu ấy. "Tất cả đều đúng", "Cả ba phương án trên" đứng yên, đảo các phương án còn lại.
M6  Ý a)–d) của câu Đúng–Sai mặc định không đảo. Khi bật: có ý dựa vào ý trước thì không đảo câu ấy; đáp án và lời giải từng ý xếp lại theo.
M7  Chữ cái đáp án rải đều, không quá ba câu liền cùng chữ. Hai mã không trùng quá 40 % câu cùng số (phần có từ 5 khối), chuỗi đáp án khác nhau. Đề không cho phép thì nói ở lời nhắc.
M8  Cùng đề, cùng danh sách mã, cùng hạt giống thì ra y hệt (hạt giống ghi ở sheet "Cách đảo" của Bảng đáp án.xlsx để xuất lại được). Mức độ Thầy đã duyệt còn hiệu lực ở câu đã đảo (băm lại).
M9  Đổi số liệu: mã đầu giữ số đề gốc; từ mã thứ hai mỗi mã một bộ số ĐÃ giải lại và khớp, câu dựng qua de_tuong_tu.lap_de. Thiếu bộ số thì dùng câu gốc và báo rõ.
M10 Đề gốc không bị sửa.
M11 Tên phần ở bảng đáp án là tên in trên đề Word (_ten_phan), không phải thứ tự phần.
"""
import copy
import os
import random
import re
import unicodedata

from core import azota_export as AZ
from core.document_model import Document
from core.shared_stem import context_for, find_intro

IT_NHAT, NHIEU_NHAT = 2, 8
TRUNG = .4                       # hai mã không trùng quá bấy nhiêu phần câu cùng số
KHOI_IT = 5                      # phần có ít khối hơn thì không đòi
LIEN = 3                         # số câu liền nhau được cùng chữ cái đáp án
DOT_MAX = 6                      # đổi số: xem tối đa bấy nhiêu đợt câu mới của một khuôn
CHUA_CO = '—'
CHU, Y = 'ABCD', 'abcd'
_PHU = '\ue000'                  # che công thức khi dò chữ, giữ nguyên vị trí


class LoiMa(ValueError):
    """Câu nói cho Thầy, không kèm đường dẫn hay chi tiết máy."""


def doc_ma(x) -> list:
    """"101, 102; 103" hoặc danh sách → các mã đã gọn. Sai thì LoiMa."""
    ds = [unicodedata.normalize('NFC', str(m)).strip() for m in (re.split(r'[,;\n]+', x) if isinstance(x, str) else x or [])]
    ds = [m for m in ds if m]
    if not IT_NHAT <= len(ds) <= NHIEU_NHAT:
        raise LoiMa(f'Cần từ {IT_NHAT} đến {NHIEU_NHAT} mã đề, đang có {len(ds)}')
    dai = next((m for m in ds if len(m) > 12 or any(ord(c) < 32 for c in m)), None)
    if dai:
        raise LoiMa(f'Mã đề "{dai[:20]}" dài quá 12 kí tự')
    ten = [_ten_tep(m).casefold() for m in ds]
    lap_lai = next((m for m, t in zip(ds, ten) if ten.count(t) > 1), None)
    if lap_lai:
        raise LoiMa(f'Mã đề "{lap_lai}" bị trùng')
    if '' in ten:
        raise LoiMa('Mã đề phải có chữ hoặc số')
    return ds


def _ten_tep(s) -> str:
    """Bỏ kí tự Windows cấm trong tên file."""
    return re.sub(r'\s+', ' ', re.sub(r'[<>:"/\\|?*\x00-\x1f]', ' ', s)).strip(' .')


# ── câu nhắc số câu khác (M3, M4) ────────────────────────────────────────────
_ROI = r'(?<!\w)'
_NGAN = r'(?:,|;|và|hoặc|&|-|–|—|đến|tới)'
_NHAC = re.compile(r'(?<!\w)(?:câu|bài(?:\s+(?:toán|tập))?)\s+(?:hỏi\s+)?(?:số\s+)?(?P<so>\d{1,3}(?:\s*' + _NGAN + r'\s*(?:(?:câu|bài)\s+)?\d{1,3})*)(?![\d,.]*\d)'
                   r'(?:\s*,?\s*(?:(?:của|ở|trong|thuộc)\s+)?phần\s+(?P<phan>[IVX]{1,4}|\d)(?!\w))?', re.I)
_MOT_SO = re.compile(r'(?P<ngan>\s*' + _NGAN + r'\s*)?(?P<cau>(?:câu|bài)\s+)?(?P<n>\d{1,3})', re.I)
_DON_VI_SAU = re.compile(r'\s*(?:%|°|(?:m|cm|mm|km|s|h|g|kg|N|J|kJ|W|kW|V|A|C|K|T|Hz|Pa|eV|Ω|rad|lần|giây|phút|giờ|vật|quả|người|điểm|phát|phương|ý|điện|lực)(?!\w))')
_SGK = re.compile(r'\s*[,(\-–]?\s*(?:(?:của|trong)\s+)?(?:SGK|SBT|sách|trang|đề|mã\s*đề)(?!\w)', re.I)        # "(Câu 23 đề THPT 2018)": số của tài liệu khác
_DON_VI_DAU = re.compile(r'\s*(?:điểm(?!\s+[A-ZĐ])|(?:phương\s*án|đáp\s*án|lựa\s*chọn)(?!\s*[:(]|\s+(?:là\s+)?[A-D](?!\w))|ý(?!\s*\(?[a-d](?!\w))|số\s*liệu(?=\s+(?:đã|khác|trên|sau)))(?!\w)')      # "câu 1 điểm", "câu 4 phương án": không phải số câu
_TRUOC_CAU = re.compile(r'(?<!\w)(?:mỗi|từng|một|mọi|mấy|(?<!đáp )số)\s*$', re.I)
_DAN = re.compile(r'(?:thí\s*sinh|học\s*sinh|các\s*em)\s+(?:[^\W\d_]+\s+){0,3}?(?:trả\s*lời|làm|chọn|hoàn\s*thành)\s+(?:(?:đầy\s*đủ|tất\s*cả|lần\s*lượt|các|từ|một|hai|ba|trong|số|câu|bài|hỏi|phần)\s+)*$', re.I)     # "Thí sinh trả lời từ [câu 1 đến câu 18]"
_CAU_TREN = re.compile(r'(?:(?<!\w)(hai|ba|bốn|[234])\s+)?(?<!\w)câu\s+(?:hỏi\s+)?(?:ở\s+|ngay\s+)?(?:trên|trước)(?!\w)', re.I)


def _may_cau_tren(chu) -> int:
    """"câu trên" → 1, "hai câu trên" → 2; 0 là không nhắc."""
    return max((_SO_GOP.get((m.group(1) or '').lower(), 1) for m in _CAU_TREN.finditer(chu or '')), default=0)


def _cac_nhac(chu) -> list:
    """Chỗ nhắc số câu trong một đoạn chữ → [{'a', 'b': khoảng của cả danh sách số, 'so': [(a, b, số, nối từ số trước bằng "đến", không kèm chữ "câu")], 'phan',
    'nhan': nhãn "Bài 1:" đầu dòng, 'dan': lời dặn thí sinh, 'cut': nửa sau của "từ câu 1 / đến câu 4" bị ngắt dòng}]."""
    ra = []
    for m in _NHAC.finditer(chu or ''):
        if _SGK.match(chu, m.end()):
            continue
        ds, goc = [], m.start('so')
        for x in _MOT_SO.finditer(m.group('so')):
            n, ngan = int(x.group('n')), (x.group('ngan') or '').strip().lower()
            dai = ngan in ('-', '–', '—', 'đến', 'tới')
            b = goc + x.end('n')
            # "ở câu 5, 2 vật…", "câu 5 và 3 giây sau": số đứng trần chỉ là số câu khi nối tiếp số trước và không mang đơn vị
            if ds and not x.group('cau') and (not (n > ds[-1][2] if dai else n == ds[-1][2] + 1) or _DON_VI_SAU.match(chu, b)):
                ds = [] if x.group('ngan') == ',' and len(ds) == 1 else ds       # "câu 2,5 lần": số thập phân
                break
            ds.append((goc + x.start('n'), b, n, bool(ds) and dai and n > ds[-1][2], bool(ds) and not x.group('cau')))
        truoc = chu[:m.start()]
        if not ds or len(ds) == 1 and (_TRUOC_CAU.search(truoc) or _DON_VI_DAU.match(chu, ds[0][1])):
            continue
        phan = (m.group('phan') or '').upper() if ds[-1][1] == m.end('so') else ''
        nhan = len(ds) == 1 and m.group(0)[0].isupper() and re.search(r'(?:^|\n)[\s*_#•\-–]*$', truoc) and re.match(r'\s*(?:\([^()\n]{1,20}\)\s*)?\**\s*[.:)]', chu[ds[0][1]:])
        ra.append({'a': ds[0][0], 'b': ds[-1][1], 'so': ds, 'phan': phan, 'nhan': bool(nhan), 'dan': bool(_DAN.search(truoc[-160:])), 'cut': bool(re.fullmatch(r'\W*(?:đến|tới)\s+', truoc, re.I))})
    return ra


def _trai(so) -> list:
    """Các số câu mà danh sách nhắc tới, khoảng "5 đến 8" trải ra đủ."""
    ra = []
    for _, _, n, dai, _ in so:
        ra += range(ra[-1] + 1, n + 1) if dai else [n]
    return ra


def _so(q) -> int:
    try:
        return int(q.number)
    except (TypeError, ValueError):
        return 0


def _gia_tri(ten) -> int:
    """"II", "2", "II (lần 2)" → 2; tên không phải số → 0."""
    t = (ten or '').split(' ')[0]
    return AZ.ROMAN.index(t) + 1 if t in AZ.ROMAN else int(t) if t.isdigit() else 0


def _ten_phan(doc) -> list:
    """Tên từng phần đúng như đề in ra (M11): "II" khi tiêu đề ghi PHẦN II, cả tiêu đề khi không ghi số. Phần không tiêu đề mà số câu đi tiếp phần trước thì là phần trước, đánh lại từ 1 thì là số kế tiếp.
    Hai phần cùng tên (đề ghép) thì "I (lần 2)"."""
    nhan = [re.sub(r'[\s*_#]+', ' ', _nfc(s.label)).strip() for s in doc.sections]
    so = [re.search(r'(?<!\w)phần\s+([IVX]{1,4}|\d{1,2})(?!\w)', n, re.I) or re.match(r'([IVX]{1,4})\s*[.:)\-–]', n) for n in nhan]
    co = {_gia_tri(m.group(1).upper()) for m in so if m}
    ra, dem, truoc, gan = [], {}, None, ''                            # truoc: (tên, số câu cuối) của phần câu hỏi đứng ngay trước; gan: tên phần câu hỏi gần nhất
    for s, n, m in zip(doc.sections, nhan, so):
        hoi, cau = AZ._section_kind(s), list(_so_moi(s).values())
        if not (n or not hoi) and truoc and cau and cau[0] > truoc[1]:
            ra.append(truoc[0])
            truoc = truoc[0], cau[-1]
            continue
        if m:
            t = m.group(1).upper()
        elif n:
            t = n if len(n) <= 40 else n[:39].rstrip() + '…'
        elif not hoi:
            t = 'lý thuyết'
        else:
            k = _gia_tri(gan) + 1
            t = AZ.ROMAN[k - 1] if k <= len(AZ.ROMAN) and k not in co and (k > 1 or not gan) else f'{gan} (tiếp)' if gan else 'đầu'
        if hoi:
            dem[t] = dem.get(t, 0) + 1
            gan = t = f'{t} (lần {dem[t]})' if dem[t] > 1 else t
        ra.append(t)
        truoc = (t, cau[-1]) if hoi and cau else None
    return ra


def _goi_phan(ten) -> str:
    """Tên phần đứng một mình: "Phần II", "BÀI TẬP TỰ LUYỆN"."""
    return f'Phần {ten}' if _gia_tri(ten) or ten == 'đầu' else ten


class _SoCau:
    """Tra số câu của một tài liệu: số in trên đề ↔ câu."""

    def __init__(self, doc):
        self.doc, self.bang = doc, []
        for sec in doc.sections:
            d = {}
            for q in sec.questions:
                if q.kind != 'vi_du':
                    d.setdefault(_so(q), q)
            self.bang.append(d)
        self.ten = _ten_phan(doc)

    def tim(self, i, n, phan=''):
        """→ (phần, câu) mang số n khi đọc ở phần i; None nếu không có."""
        if phan:                                                      # đề ghép có hai PHẦN I: lấy phần gần nhất đứng trước
            cung = [j for j, t in enumerate(self.ten) if _gia_tri(t) == _gia_tri(phan) and n in self.bang[j]]
            j = max([j for j in cung if j <= i] or cung[:1], default=None)
            return None if j is None else (j, self.bang[j][n])
        if n in self.bang[i]:
            return i, self.bang[i][n]
        khac = [(j, d[n]) for j, d in enumerate(self.bang) if n in d]      # số câu chạy liên tục qua các phần
        return khac[0] if len(khac) == 1 else None

    def chung_chung(self, i, x, loi_dan=False) -> bool:
        """"Thí sinh trả lời từ câu 1 đến câu 18": lời dặn cho cả phần, số giữ nguyên. loi_dan: chữ nằm ở lời dẫn của phần i."""
        ds, dai, bang = _trai(x['so']), any(d for *_, d, _ in x['so']), self.bang[i]
        if x['cut'] or x['dan'] and dai and (not loi_dan or not bang or ds[0] <= min(bang)):
            return True
        return len(ds) >= .7 * len(bang) if loi_dan else dai and len(ds) >= max(3, .7 * len(bang))

    def nhac(self, i, chu, q=None, loi_dan=False) -> list:
        """Các chỗ nhắc trong chữ của câu q (hoặc lời dẫn) ở phần i → [(chỗ, [(số, (phần, câu) hoặc None)])]. Lời dặn chung và nhãn "Bài 5:" không phải tên của chính câu q thì danh sách là None: số giữ nguyên."""
        ra = []
        for x in _cac_nhac(chu):
            ds = [(n, self.tim(i, n, x['phan'])) for n in _trai(x['so'])]
            la_nhan = x['nhan'] and not (q and ds[0][1] and ds[0][1][1].id == q.id)
            ra.append((x, None if la_nhan or self.chung_chung(i, x, loi_dan) else ds))
        return ra


def _cac_chu(q) -> list:
    return [q.text or '', *(q.options or []), *(q.sub_items or []), q.shared_context or '']


def _doi_so_cau(chu, i, cu: _SoCau, moi: dict, q=None, loi_dan=False) -> str:
    """Sửa số câu trong một đoạn chữ của phần i. moi: id câu → số mới."""
    ra, cuoi = [], 0
    for x, dich in cu.nhac(i, chu, q, loi_dan):
        if dich is None:
            continue
        if any(d or t for *_, d, t in x['so']):
            so = [moi[t[1].id] for _, t in dich if t]
            if len(so) < len(dich):
                continue
            if any(b != a + 1 for a, b in zip(so, so[1:])):   # "câu 5 đến 7" mà ba câu không còn đứng liền (chỉ gặp ở lời giải, lời dẫn phần)
                ra += [chu[cuoi:x['a']], ', câu '.join(map(str, so[:-1])) + f' và câu {so[-1]}']
                cuoi = x['b']
                continue
        for a, b, n, *_ in x['so']:
            t = cu.tim(i, n, x['phan'])
            if t:
                ra += [chu[cuoi:a], str(moi[t[1].id])]
                cuoi = b
    return ''.join(ra) + chu[cuoi:]


def _loai(sec, q) -> str:
    """'mcq' | 'tf' | 'short' | 'essay'; rỗng là đoạn lý thuyết."""
    return AZ._section_kind(sec) and AZ.kind_for_level(sec, q) or ''


def _dung_yen(sec, q) -> bool:
    return q.kind == 'vi_du' or not _loai(sec, q)


# ── câu nào phải đi cùng câu nào (M2, M3, M4) ────────────────────────────────
_SO_GOP = {'hai': 2, '2': 2, 'ba': 3, '3': 3, 'bốn': 4, '4': 4, 'năm': 5, '5': 5, 'sáu': 6, '6': 6}
_CAU_SAU = re.compile(r'(?:' + _ROI + r'(?:cho|trả\s*lời|giải|làm|và|với|chung|hoàn\s*thành)\s+(?:(?:(?:cả|các)\s+)?(?P<n>hai|ba|bốn|năm|sáu|[2-6])\s+)?'
                      r'|(?P<dl>dữ\s*kiện|dữ\s*liệu|số\s*liệu|thông\s*tin)' + r'[^.?!\n]{0,60}?' + _ROI + r'(?:cho|trả\s*lời|giải|làm)\s+các\s+)'
                      r'câu(?:\s+hỏi)?\s+(?:(?:kế|liền|ngay|ở)\s+)?(?:tiếp\s*theo|kế\s*tiếp|liên\s*tiếp|liền\s*sau|phía\s*sau|bên\s*dưới|sau(?:\s+đây)?|tiếp|dưới(?:\s+đây)?)(?!\w)', re.I)
# "trên" đứng sau một danh từ để trỏ về thứ đã nói, không phải giới từ chỉ nơi chốn ("trên dây", "trên mặt phẳng"): sau nó là hết câu hoặc một chữ nối, một động từ
_TREN = (r'trên(?!\w)(?=\s*(?:$|[.,;:?!)\]…]|(?:là|thì|và|hoặc|hay|có|bằng|để|đều|được|đã|sẽ|xấp\s*xỉ|gần|khi|nếu|lớn|nhỏ|nhanh|chậm|cao|thấp|tăng|giảm|không|chưa|cũng|vẫn|luôn|đang|theo|với|vào|ra|lên|xuống|trong|ngoài|tại|ở|từ|đến|do|vì|bị|phải|cần'
         r'|lần|nằm|đặt|treo|dao\s*động|chuyển|quay|rơi|trượt|truyền|phát|hấp|nhận|toả|tỏa|thu|mất|đi|chạy|bay|dừng|đạt|gồm|chứa|chịu|tác|sinh|thực|cho|gây|như|bao|hết|sang|về|đúng|sai|này|nói|gấp|chỉ|tương|giống|khác|hoạt|làm|biến|nóng|lạnh|còn|đây)(?!\w)))')
_VAT_TREN = re.compile(_ROI + r'(?P<vat>[^\W\d_]+(?:\s+[^\W\d_]+)?)\s+(?:(?:đã\s+)?(?:nói|nêu|cho|kể|xét|tả)\s+|(?:như|ở|phía|bên)\s+)*' + _TREN, re.I)
_VAT_NAY = re.compile(_ROI + r'(?P<vat>con\s*lắc|hệ(?:\s*dao\s*động)?|mạch(?:\s*điện)?|vật|khối\s*khí|lượng\s*khí|thí\s*nghiệm|chu\s*trình|đoạn\s*dây|khung\s*dây|lò\s*xo)\s+(?:này|đó|ấy)(?!\w)', re.I)
_DU_KIEN = re.compile(r'dữ|số\s*liệu|liệu|thông\s*tin|giả\s*thiết|điều\s*kiện', re.I)
_DAU_VAT = re.compile(r'^(?:của|với|cho|các|những|mỗi|từ|theo|là|và|hai|ba|bốn|mà|do|thì|trong|vẫn|cũng|đối|xét|về|bởi|khi|vào|cả|một|hệ|nếu|tới|đến)\s+', re.I)
_KHONG_VAT = re.compile(r'(?:^|\s)(?:đầu|mặt|phần|nửa|phía|cạnh|bản|đáy|lên|hàng|dòng|tầng|nhánh|ngăn|bên|mép|ở|nói|như|và|hoặc|là|hình|vẽ|đồ\s*thị|thị|bảng|sơ\s*đồ|đồ|câu|bài|toán|đề|án|hỏi|dựa|đứng|nằm)$', re.I)


def _cau_sau(chu) -> int:
    """"cho hai câu kế tiếp", "câu này và 2 câu sau" → 2; "dữ kiện sau cho các câu tiếp theo" không nói mấy câu thì tính 2; 0 là không nhắc."""
    return max((_SO_GOP.get((m.group('n') or '').lower(), 2 if m.group('dl') else 1) for m in _CAU_SAU.finditer(chu or '')), default=0)


def _vat_tren(q) -> bool:
    """Đề nói "con lắc trên", "với dữ kiện trên" mà trong chính câu chưa có con lắc, chưa có dữ kiện nào: thứ ấy nằm ở câu đứng trước. Không chắc thì coi là có (hai câu đi liền vô hại, tách nhầm thì hỏng đề)."""
    chu = _nfc((q.shared_context or '') + '\n' + (q.text or '')).replace('*', '')
    for m in [*_VAT_TREN.finditer(chu), *_VAT_NAY.finditer(chu)]:
        vat, truoc = _DAU_VAT.sub('', m.group('vat')), chu[:m.start('vat')]
        if m.re is _VAT_TREN and _KHONG_VAT.search(vat):
            continue
        if _DU_KIEN.search(vat):
            if not re.search(r'\d|\$|[.?!:]\s', truoc):
                return True
        elif not re.search(_ROI + re.sub(r'\s+', r'\\s+', re.escape(vat).replace('\\ ', ' ')) + r'(?!\w)', truoc, re.I):
            return True
    return False


def _keo(q) -> tuple:
    """Câu q phải đứng ngay sau mấy câu đứng trước nó, và mấy câu đứng sau phải đi liền theo nó."""
    chu = _nfc('\n'.join(_cac_chu(q)))
    return max(_may_cau_tren(chu + '\n' + _nfc(q.ai_solution)), int(_vat_tren(q))), _cau_sau(chu)


def _ke_tiep(ds, j, n) -> list:
    """Chỉ số n câu hỏi kế tiếp câu j (bỏ qua ví dụ)."""
    return [k for k in range(j + 1, len(ds)) if ds[k].kind != 'vi_du'][:n]


def _khoi(doc, nhac) -> list:
    """Mỗi phần → {'khoi': [[chỉ số câu…]…] các khối được đảo, 'yen': tập chỉ số đứng yên}."""
    from core.de_tuong_tu import _dua_vao, cac_muc
    noi, so = {}, _SoCau(doc)
    for i, sec in enumerate(doc.sections):
        for j, q in enumerate(sec.questions):
            noi[id(q)] = (i, j)
    cha = {x: x for x in noi.values()}

    def goc(x):
        while cha[x] != x:
            x = cha[x]
        return x
    yen = {(i, j) for i, sec in enumerate(doc.sections) for j, q in enumerate(sec.questions) if _dung_yen(sec, q)}

    def dinh(a, b):
        if a[0] == b[0]:
            x, y = sorted((goc(a), goc(b)))
            cha[y] = x
            return
        yen.update((a, b))
        nhac.append(f'{_ten(so, a)} dùng hình hoặc số liệu của {_ten(so, b)}: khác phần nên cả hai đứng yên chỗ cũ')
    muc = cac_muc(doc)
    for u in muc:
        for v in _dua_vao(u, muc):
            for q in u['cung']:
                dinh(noi[id(q)], noi[id(v['cung'][-1])])
    for i, sec in enumerate(doc.sections):
        nhom = {}
        for j, q in enumerate(sec.questions):
            if q.group_id:
                dinh((i, nhom.setdefault(q.group_id, j)), (i, j))
            for chu in [*_cac_chu(q), q.ai_solution or '']:
                for x, dich in so.nhac(i, chu, q):
                    for _, t in dich or [] if not x['phan'] else []:
                        if t and t[0] != i:                           # "ở câu 9" mà câu 9 nằm ở phần khác, không ghi tên phần: câu 9 đứng yên thì số vẫn chỉ đúng nó
                            yen.add(noi[id(t[1])])
                        elif t and chu is not q.ai_solution:
                            dinh((i, j), noi[id(t[1])])
            truoc, sau = _keo(q)
            sau_no = _ke_tiep(sec.questions, j, sau)
            for t in [*range(max(0, j - truoc), j), *sau_no]:
                dinh((i, t), (i, j))
            if truoc > j:                                             # "con lắc trên" ở ngay đầu phần: con lắc ấy ở lời dẫn hoặc cuối phần trước, đành để cả hai đứng yên
                yen.update((i, t) for t in range(j + 1))
                m = len(doc.sections[i - 1].questions) if i else 0
                yen.update((i - 1, t) for t in range(max(0, m - truoc + j), m))
            if sau > len(sau_no) and i + 1 < len(doc.sections):       # "cho hai câu kế tiếp" ở cuối phần
                yen.update([(i, j), *((i + 1, t) for t in _ke_tiep(doc.sections[i + 1].questions, -1, sau - len(sau_no)))])
        m = find_intro((sec.intro or '').replace('**', ''))       # "Dữ liệu cho Câu 1-2" còn nằm ở lời dẫn của phần
        for x, dich in so.nhac(i, sec.intro or '', loi_dan=True):
            ds = [noi[id(t[1])] for _, t in dich or [] if t]
            if m and _trai(x['so']) == m[1] and not x['phan']:
                for a in ds[1:]:
                    dinh(ds[0], a)
            else:                                                     # "Câu 4 dành cho lớp chuyên": câu ấy đứng yên
                yen.update(ds)
        yen |= {(i, k) for k in _ke_tiep(sec.questions, -1, _cau_sau(_nfc(sec.intro)))}       # "Dữ liệu sau cho hai câu tiếp theo" ở lời dẫn: hai câu đầu phần
    gom, ra = {}, [{'khoi': [], 'yen': set()} for _ in doc.sections]
    for x in sorted(cha):
        gom.setdefault(goc(x), []).append(x)
    for k in gom.values():
        if any(x in yen for x in k):
            ra[k[0][0]]['yen'] |= {j for _, j in k}
        else:
            ra[k[0][0]]['khoi'].append([j for _, j in k])
    return ra


def _ten(so: _SoCau, x) -> str:
    q = so.doc.sections[x[0]].questions[x[1]]
    return f'{"Ví dụ" if q.kind == "vi_du" else "Câu"} {q.number} phần {so.ten[x[0]]}'


def _mot_cach(r, khoi, cho) -> list:
    """Xếp ngẫu nhiên các khối vào các quãng trống (độ dài ghi ở cho), khối không bị cắt đôi. None nếu không vừa."""
    for _ in range(40):
        con, o, ks = list(cho), [[] for _ in cho], khoi[:]
        r.shuffle(ks)
        for k in sorted(ks, key=len, reverse=True):
            vua = [a for a, c in enumerate(con) if c >= len(k)]
            if not vua:
                break
            a = r.choices(vua, [con[a] for a in vua])[0]
            o[a].append(k)
            con[a] -= len(k)
        else:
            for x in o:
                r.shuffle(x)
            return [j for x in o for k in x for j in k]
    return None


def _qua_lien(chu) -> int:
    """Bao nhiêu câu vượt quá LIEN câu liền nhau cùng chữ cái."""
    dem = thua = 0
    truoc = None
    for c in chu:
        dem = dem + 1 if c and c == truoc else 1
        truoc = c
        thua += dem > LIEN
    return thua


def _trung(a, b, cau) -> int:
    """Hai cách xếp có bao nhiêu câu nằm cùng số. cau: chỉ số các câu (không kể ví dụ)."""
    return sum(x == y and x in cau for x, y in zip(a, b))


def _xep(r, n, phan, cau, truoc, chu) -> list:
    """Thứ tự mới của một phần: vị trí → chỉ số câu gốc. truoc: thứ tự của các mã trước. chu: chữ cái đáp án của câu không đảo được phương án."""
    y = phan['yen']
    trong = [j for j in range(n) if j not in y]
    cho, dau = [], None
    for j in trong:
        if dau is None or j != dau + 1:
            cho.append(0)
        cho[-1] += 1
        dau = j
    if len(phan['khoi']) < 2:
        return list(range(n))
    han, tot = TRUNG * len(cau), None
    for lan in range(120):
        x = _mot_cach(r, phan['khoi'], cho)
        if x is None:
            return list(range(n))
        o = list(range(n))
        for j, k in zip(trong, x):
            o[j] = k
        ds = [_trung(o, t, cau) for t in truoc]
        gia = (sum(max(0, d - han) for d in ds), _qua_lien([chu.get(k) for k in o]), max(ds, default=0), sum(ds), _trung(o, range(n), cau))
        if tot is None or gia < tot[0]:
            tot = gia, o
        if lan >= 11 and not tot[0][0] and not tot[0][1]:
            break
    return tot[1]


# ── đảo phương án (M5) ───────────────────────────────────────────────────────
_LETTER = r"(?<![\w\\'’°º^])[A-D](?![\w'’])"
_DAY_CHU = re.compile(_LETTER + r'(?:\s*(?:,\s*và|,|;|/|&|và|hoặc|hay|lẫn)\s*' + _LETTER + r')*')
_PA = r'(?:phương\s*án|đáp\s*án|lựa\s*chọn)'
_PB = r'(?:phát\s*biểu|khẳng\s*định|mệnh\s*đề|nhận\s*định|nhận\s*xét)'
_CHU_PA = r'(?:' + _PA + '|' + _PB + ')'
_DEM = r'(?:\s+(?:' + _CHU_PA + r'|đúng|sai|là|nhất|câu|các|cả|ở))*'
_MO = r'\s*["“(\[]?\s*$'
_PA_TRUOC = re.compile(_ROI + _PA + _DEM + r'\s*[:\-–]?' + _MO + r'|(?:^|[.,;:(\n]|=>|⇒|' + _ROI + r'(?:nên|ta|phải|để|và|vậy))\s*loại(?:\s+(?:bỏ|trừ))?' + _MO + r'|(?:^|[.;\n])\s*(?:đúng|sai)\s*:' + _MO, re.I)
_PB_TRUOC = re.compile(_ROI + _PB + _DEM + _MO, re.I)                  # "phát biểu A", nhưng cũng có "có thể khẳng định A nhanh hơn B"
_CHON_TRUOC = re.compile(_ROI + r'ch[oọ]n(?:\s+(?:đúng|là))*\s*[:\-–]?' + _MO, re.I)
_CHON_SAU = re.compile(r'\s*["”)\]]?\s*(?:$|[\n.,;:!(\-–⇒→]|=>|(?:vì|do|bởi|nhé)(?!\w))', re.I)         # "Chọn A làm gốc" không phải chọn phương án
_SAI = r'sai(?!\s+(?:số|lệch|khác)(?!\w))'
_DUNG = r'đúng(?!\s+(?:lúc|bằng|tại|khi|vị\s*trí|giữa|cách|hướng|chiều|một|theo)(?!\w))'
_PHU_TU = r'(?:(?:đều|hoàn\s*toàn|cũng|chưa|không|là|bị|mới)\s+)*'
_PA_SAU = re.compile(r'[ \t]*["”)\]]?[ \t]*(?:[:\-–—]\s*|→\s*|=>\s*)?' + _PHU_TU + '(?:' + _DUNG + '|' + _SAI + r'|chính\s*xác|loại(?!\s+\w))(?!\w)|[ \t]*' + _PHU_TU + _CHU_PA + r'(?!\w)', re.I)
_PA_CHAM = re.compile(r'\)?\.\s*(?:' + _DUNG + '|' + _SAI + r')(?!\w)', re.I)
_KH_TRUOC = re.compile(r'(?:(?:\d|°|º|(?<!\w)độ)\s*|[=+/<≤≥≈^\\]\s*|' + _ROI + r'(?:(?<!quan\s)điểm|tại|vật|khí|cột|dây|nguồn|đầu|cực|bản|tụ(?:\s*điện)?|biên\s*độ|hạt(?:\s*nhân)?|quả(?:\s*cầu)?|bi|thanh|toa|xe|người|ô\s*tô|tàu|điện\s*tích'
                       r'|máy|bình|ống|nhánh|đỉnh|cạnh|góc|vị\s*trí|trạng\s*thái|nút|bụng|từ\s*trường|cảm\s*ứng\s*từ|điện\s*dung|công|đoạn|hộp|kim\s*loại|nam\s*châm|cuộn(?:\s*dây)?|từ|ở|đến|tới|qua|về|gần|giữa|quanh|khối|khu|vùng'
                       r'|phần\s*tử|sóng|loa|trạm|bến|tỉnh|thành\s*phố|nối|rời|khỏi|diện\s*tích|vòng|đèn|điện\s*trở|nhiệt\s*kế|chất|đơn\s*vị)\s*[(\[]*)$', re.I)
_KH_YEU = re.compile(r'(?:(?P<bang>=)\s*|' + _ROI + r'(?:ở|đến|tới|qua|về|gần|giữa|từ|tại|vị\s*trí)\s*[(\[]*)$', re.I)      # "ở A", "gần B nhất", "nhầm đến C": điểm hay phương án đều nói vậy
_KH_DUONG = re.compile(_ROI + r'(?:cảm\s*ứng\s+từ|(?:chiều(?:\s*dương)?|hướng|đi|chạy|truyền|chuyển\s*động|chuyển|đường|đoạn|nối|kéo)\s+từ(?:\s+[A-D]\s+(?:đến|tới|sang|về|qua))?|gốc(?:\s+(?:toạ|tọa)\s*độ|\s*thời\s*gian)?\s+(?:ở|tại))\s*[(\[]*$', re.I)      # "chiều dương từ A đến B", "cảm ứng từ B": chắc là kí hiệu
_HET_Y = re.compile(r'\s*(?:$|[\n;,!)]|\.(?=\s|$)|(?:nên|vậy|và|=>|⇒|→)(?!\w))')
_BAN_PA = re.compile(r'(?<!\w)(?:đúng|sai|loại|quên|nhầm|lỗi|thiếu|sót)(?!\w)', re.I)
_KH_SAU = re.compile(_PHU + r'|\(|\s*(?:=(?!>)|[+/<≤≥≈^\\]|>|(?:làm|là)\s+(?:gốc|mốc)|là\s+(?:biên\s*độ|điện\s*dung|cảm\s*ứng\s*từ|công|diện\s*tích|số\s*khối|hằng\s*số|điểm|vị\s*trí|trung\s*điểm|nguồn|độ\s*lớn)(?!\w))', re.I)
_MOI_TEN = re.compile(r'(?:^|[^A-Z\s])\s*(?:=>|⇒|→|->)\s*\(?\s*$')
_HINH_CHU = re.compile(r'(?:hình(?:\s*vẽ)?|đồ\s*thị|sơ\s*đồ|bảng|đường)\s*[(\[]*$', re.I)
_KHONG_RO = 'lời giải có chữ A, B, C, D không rõ là phương án hay kí hiệu'
_CONG_THUC = re.compile(r'\$\$.+?\$\$|\$[^$]*\$|\\\(.+?\\\)|\\\[.+?\\\]', re.S)
_NOI_PA = re.compile(r'ch[oọ]n|đáp\s*án|phương\s*án', re.I)
_CT_LENH = r'[\s{(\[*]*(?:\\(?:text|textbf|textit|mathrm|mathbf|bf|rm|boldsymbol)[\s{(\[*]*)*'
_CT_CHOT = re.compile(r'(?<![A-Z\s])\s*(?:\\(?:[Ll]ong)?(?:[Rr]ight|[Ll]eftright)arrow|\\to|\\implies|⇒|→|=>)' + _CT_LENH + r'[A-D][\s})\].*]*(?:\\[)\]])?\$*$'       # "$T = 2 \Rightarrow B$", "$\boxed{B}$", "$(B)$"
                      r'|\\f?boxed' + _CT_LENH + r'[A-D][\s)*.]*\}|^(?:\$+|\\[(\[])' + _CT_LENH + r'[A-D][\s})\].*]*(?:\\[)\]])?\$*$')


def _che(chu) -> str:
    """Che công thức bằng kí tự lạ cùng độ dài. "$B$" chỉ có một chữ cái thì để lộ, "$\\Rightarrow$" thành mũi tên."""
    def mot(m):
        s = m.group(0)
        x = re.fullmatch(r'\$\s*(?:\\(?:text|mathrm|mathbf)\{\s*)?([A-D])\s*\}?\s*\$', s)
        if x:
            return ' ' * x.start(1) + x.group(1) + ' ' * (len(s) - x.end(1))
        if re.fullmatch(r'\$+\s*\\(?:Rightarrow|to|rightarrow|Longrightarrow)\s*\$+', s):
            return '→' + ' ' * (len(s) - 1)
        return _PHU * len(s)
    return _CONG_THUC.sub(mot, chu)


def _ki_hieu(chu) -> set:
    """Chữ A–D mà đề dùng làm tên điểm, tên vật, kí hiệu: "điểm A", "đoạn AB", "$q_A$"."""
    return {c for m in re.finditer(r'(?<![^\W\d_a-z])[A-ZĐ]{1,4}(?![^\W\d_A-Z])', chu or '') for c in m.group(0) if c in CHU}


def _chu_trong_giai(sol, de, dung='') -> tuple:
    """Chữ A–D đứng riêng trong lời giải → ([(vị trí, chữ)] những chữ chỉ PHƯƠNG ÁN, lí do nếu có chữ không chắc). dung: chữ của đáp án."""
    che, cho, cua_de, ngo = _che(sol), [], _ki_hieu(de), []
    kh = set(cua_de)
    for m in _CONG_THUC.finditer(sol):
        if _NOI_PA.search(m.group(0)):
            return [], 'lời giải ghi "Chọn…" ngay trong công thức'
        if che[m.start()] == _PHU and _CT_CHOT.search(m.group(0)):
            return [], 'lời giải ghi chữ cái đáp án ngay trong công thức'
    dong = [(m.start(1), m.group(1)) for m in re.finditer(r'(?m)^[ \t\-+•*]*\(?([A-D])\)?\**\s*[.):](?=\s)', che)]
    liet = {a for a, _ in dong} if [c for _, c in dong][:2] == ['A', 'B'] else set()
    for m in _DAY_CHU.finditer(che):
        truoc, sau = che[max(0, m.start() - 60):m.start()].rstrip('*_'), che[m.end():m.end() + 40].lstrip('*_')
        chu = [(m.start() + x.start(), x.group(0)) for x in re.finditer(_LETTER, m.group(0))]
        dau_dong = not truoc.rsplit('\n', 1)[-1].strip(' \t*_-+•(')
        het_dong = not sau.split('\n', 1)[0].strip(' \t*_.)!')
        la_sau = _PA_SAU.match(sau) or dau_dong and _PA_CHAM.match(sau)
        la_pa = _PA_TRUOC.search(truoc) or la_sau or m.start() in liet or _CHON_TRUOC.search(truoc) and _CHON_SAU.match(sau) or het_dong and m.group(0) == dung and (dau_dong or _MOI_TEN.search(truoc))
        la_kh = _KH_TRUOC.search(truoc) or _KH_SAU.match(sau)
        yeu = not _KH_DUONG.search(truoc) and _KH_YEU.search(truoc)
        if la_kh and not la_pa and not {c for _, c in chu} <= cua_de | (kh if yeu else set()):
            cau = re.split(r'[.;\n]', sau)[0]
            if yeu and not _KH_SAU.match(sau) and (not yeu.group('bang') or _HET_Y.match(sau)) or not re.split(r'[.;:\n]', truoc)[-1].strip(' \t*_-+•(') and _BAN_PA.search(cau):
                ngo.append((m, truoc, sau, chu))                      # "gần B nhất", "A = 1 s: sai": đề không có điểm, vật nào tên ấy thì chưa chắc là kí hiệu
                continue
        if not la_pa and _PB_TRUOC.search(truoc):
            la_pa, la_kh = True, la_kh or not _CHON_SAU.match(sau) or any(c in kh for _, c in chu)
        if la_pa and la_kh or _HINH_CHU.search(truoc):
            return [], _KHONG_RO
        if la_pa:
            cho += chu
        elif la_kh:
            kh |= {c for _, c in chu}
        else:
            ngo.append((m, truoc, sau, chu))
    for m, truoc, sau, chu in ngo:                                  # không có dấu hiệu nào: chỉ yên tâm khi chính đề dùng chữ ấy làm kí hiệu và câu văn không bàn chuyện đúng sai
        cau = re.split(r'[.;\n]', truoc)[-1] + re.split(r'[.;\n]', sau)[0]
        if not {c for _, c in chu} <= kh or _KH_YEU.search(truoc) and _BAN_PA.search(cau) or re.search(r'(?<!\w)(?:đúng|sai|chọn|loại|chính\s*xác|phù\s*hợp|hợp\s*l[íý]|thỏa|thoả|' + _CHU_PA + r')(?!\w)', cau, re.I):
            return [], _KHONG_RO
    return cho, ''


_DANH = r'(?:phương\s*án|đáp\s*án|phát\s*biểu|khẳng\s*định|mệnh\s*đề|nhận\s*định|nhận\s*xét|câu(?:\s*trả\s*lời)?|ý(?:\s*kiến)?|trường\s*hợp|điều|yếu\s*tố|đại\s*lượng|cách|kết\s*luận)'
_GOP = re.compile(r'(?:tất\s*cả|cả|các|mọi|hai|ba)\s+(?:(?:hai|ba|bốn|[234])\s+)?(?:các\s+)?' + _DANH + r'\s*(?:(?:nêu|kể|ở|đã\s*nêu|vừa\s*nêu)\s*)?(?:trên|còn\s*lại|đều|kia)(?!\w)'
                  r'|(?<!\w)(?:tất\s*cả|cả|các|những|mọi|hai|ba|bốn|[234])(?:\s+[^\W\d_]+){1,5}\s+trên(?:\s+đây)?(?:\s+(?:đều|cùng)(?!\w).*)?$'                      # "Cả ba hiện tượng trên", "Tất cả các tính chất nói trên đều đúng"
                  r'|^(?:tất\s*cả|cả\s+(?:hai|ba|bốn|[234]))(?:\s+các)?(?:\s+' + _DANH + r')?(?:\s+(?:đều|trên|không|chưa))*(?:\s+(?:đúng|sai|trên))*$'
                  r'|^không\s+(?:có\s+)?(?:' + _DANH + r'\s+nào(?!\w)|(?:[^\W\d_]+\s+){1,4}đúng$)|^(?:tất\s*cả|cả|các)\s.*\sđều\s+(?:(?:không|chưa)\s+)?(?:đúng|sai)$'
                  r'|^(?:một\s+)?(?:' + _DANH + r'|giá\s*trị|kết\s*quả)\s+khác$', re.I)
_NHAC_PA = re.compile(r'(?:' + _ROI + r'(?:cả|câu|ý|' + _CHU_PA + r'|hình(?:\s*vẽ)?|đồ\s*thị|sơ\s*đồ)\s+)\(?' + _LETTER, re.I)
_NHAC_HINH_PA = re.compile(_ROI + r'(?:phương\s*án|đáp\s*án|hình(?:\s*vẽ)?|đồ\s*thị|sơ\s*đồ)\s+\(?' + _LETTER, re.I)


def _nhan_than(ds) -> tuple:
    """Các dòng "A. …" → (nhãn, thân); None nếu nhãn không đúng thứ tự."""
    cap = []
    for i, s in enumerate(ds):
        m = AZ._LABEL_RE.match(s or '')
        cap.append((s[:m.end()], s[m.end():], m.group(1)) if m else ('', s or '', ''))
    nhan = [c for *_, c in cap]
    if any(nhan) and [c.lower() for c in nhan] != list(Y[:len(ds)]) or len(ds) > 4:
        return None
    return [a for a, *_ in cap], [b for _, b, _ in cap]


def _chu_de(q, sec=None) -> str:
    """Chữ của câu, kể cả dữ liệu chung của nhóm: chỗ tìm xem chữ A–D nào là kí hiệu."""
    return '\n'.join([q.text or '', q.shared_context or '', context_for(sec, q)[0] if sec else '', *(_nhan_than(q.options) or ([], q.options))[1]])


def _xet_pa(q, sec=None) -> tuple:
    """Câu trắc nghiệm đảo phương án được không → ({'dung': chỉ số phương án đúng hoặc None, 'yen': phương án phải đứng yên, 'cho': chỗ trong lời giải phải đổi chữ}, lí do)."""
    x = _nhan_than(q.options)
    if not x or len(q.options) < 2:
        return None, 'nhãn phương án không theo thứ tự A, B, C, D' if len(q.options) > 1 else 'chưa nhận ra các phương án'
    than = [unicodedata.normalize('NFC', t) for t in x[1]]
    hinh = q.ensure_option_images()
    n, yen = len(than), set()
    if any(not re.search(r'[^\W_]|\$', t) and not h for t, h in zip(than, hinh)):
        return None, 'phương án không có chữ (nằm trong hình của câu)'
    if any(t.count('**') % 2 for t in than):
        return None, 'dấu in đậm vắt qua hai phương án'
    if any(find_intro(t) or _cau_sau(t) for t in than):
        return None, 'cuối phương án còn dính dữ liệu của câu khác'
    if _NHAC_HINH_PA.search(_che(unicodedata.normalize('NFC', q.text or ''))):
        return None, 'đề gọi tên phương án hoặc hình theo chữ cái'
    for i, t in enumerate(than):
        gon = re.sub(r'\s+', ' ', t).strip(' .;,*')
        che = _che(gon)
        if _NHAC_PA.search(che) or any(_PA_SAU.match(che[d.end():]) or _PA_CHAM.match(che[d.end():]) or d.group(0) == che for d in _DAY_CHU.finditer(che)):
            return None, f'phương án {CHU[i]} nhắc tới phương án khác'
        if _GOP.search(gon):
            m = re.match(r'(?:cả\s+|tất\s*cả\s+)?(hai|ba|bốn|[234])(?!\w)', gon, re.I)
            if m and _SO_GOP[m.group(1).lower()] != i or i < n - 1 and re.search(r'(?<!\w)trên(?!\w)', gon, re.I) or m and i < n - 1:
                return None, f'phương án {CHU[i]} nói về các phương án đứng trên nó'
            yen.add(i)
    da = (q.correct_answer or '').strip()
    m = re.fullmatch(r'\(?([A-Da-d])\)?[.)]?', da)
    if da and not m:
        return None, 'ô đáp án ghi khác một chữ cái'
    sol = unicodedata.normalize('NFC', q.ai_solution or '')
    ai = AZ.ai_mcq(sol)
    cho, vi = _chu_trong_giai(sol, _nfc(_chu_de(q, sec)), ai or (m.group(1).upper() if m else ''))
    if vi:
        return None, vi
    dung = m.group(1).upper() if m else ai
    if dung and CHU.index(dung) >= n or any(CHU.index(c) >= n for _, c in cho):
        return None, 'đáp án nằm ngoài các phương án của câu'
    if n - len(yen) < 2:
        return None, 'các phương án phải đứng yên'
    if ai:                                                            # đổi xong bộ đọc đáp án phải ra đúng chữ mới, thử với một phép đảo mọi chữ
        thu = [*range(1, n), 0]
        if AZ.ai_mcq(_doi_chu(sol, cho, thu)) != CHU[thu.index(CHU.index(ai))]:
            return None, 'không chắc đổi được chữ cái đáp án trong lời giải'
    return {'dung': CHU.index(dung) if dung else None, 'yen': yen, 'cho': cho, 'nhan': x[0], 'than': x[1], 'sol': sol}, ''


def _doi_chu(sol, cho, tt) -> str:
    ds = list(sol)
    for a, c in cho:
        ds[a] = CHU[tt.index(CHU.index(c))]
    return ''.join(ds)


def _dao_pa(q, x, tt):
    """tt: vị trí mới → chỉ số phương án cũ."""
    q.options = [x['nhan'][i] + x['than'][j] for i, j in enumerate(tt)]
    hinh = q.ensure_option_images()
    q.option_images = [hinh[j] for j in tt]
    if (q.correct_answer or '').strip():
        q.correct_answer = CHU[tt.index(CHU.index(re.search('[A-D]', q.correct_answer.upper()).group(0)))]
    q.ai_solution = _doi_chu(x['sol'], x['cho'], tt)


def _tt_pa(r, x, dich) -> list:
    """Thứ tự phương án mới, phương án đúng nằm ở chữ thứ dich (None: chưa biết đáp án)."""
    n = len(x['than'])
    tt = [i if i in x['yen'] else None for i in range(n)]
    con = [i for i in range(n) if i not in x['yen'] and not (dich is not None and i == x['dung'])]
    if dich is not None and x['dung'] not in x['yen']:
        tt[dich] = x['dung']
    r.shuffle(con)
    return [con.pop() if j is None else j for j in tt]


def _rai_chu(r, cau) -> list:
    """Chữ cái đáp án cho từng câu trắc nghiệm theo thứ tự in. cau: [(tên phần, các chữ được phép)] → [chữ]. Rải đều trong từng phần và cả đề, không quá LIEN câu liền cùng chữ (M7)."""
    if not cau:
        return []
    phan = [p for p, _ in cau]

    def lech(ds):
        dem = [ds.count(c) for c in range(4)]
        return max(dem) - min(dem), sum(d * d for d in dem)

    def gia(s):
        a = [lech([c for c, p in zip(s, phan) if p == x]) for x in dict.fromkeys(phan)]
        ca = lech(s)
        thua = sum(_qua_lien([c + 1 for c, p in zip(s, phan) if p == x]) for x in dict.fromkeys(phan))
        return thua * 60 + sum(b for _, b in a) * 2 + ca[1], not thua and all(x <= 1 for x, _ in a) and ca[0] <= 1
    s = [0] * len(cau)
    for p in dict.fromkeys(phan):                                     # mỗi phần một túi chữ chia đều, phần dư lấy chữ cả đề đang ít nhất
        vt = [k for k, x in enumerate(phan) if x == p]
        da = [s[k] for k in range(vt[0])]
        du = sorted(range(4), key=lambda c: (da.count(c), r.random()))[:len(vt) % 4]
        tui = list(range(4)) * (len(vt) // 4) + du
        r.shuffle(tui)
        for k, c in zip(vt, tui):
            s[k] = c if c in cau[k][1] else r.choice(sorted(cau[k][1]))
    tot, xong = gia(s)
    im = 0
    while not xong and im < 500:
        t, a, b = s[:], r.randrange(len(s)), r.randrange(len(s))
        if r.random() < .5:
            t[a] = r.choice(sorted(cau[a][1]))
        elif t[b] in cau[a][1] and t[a] in cau[b][1]:
            t[a], t[b] = t[b], t[a]
        if t == s:
            im += 1
            continue
        g, x = gia(t)
        im = 0 if g < tot else im + 1
        if g <= tot:
            s, tot, xong = t, g, x
    return s


# ── đảo ý Đúng–Sai (M6) ──────────────────────────────────────────────────────
_DUA_Y = re.compile(_ROI + r'(?:(?:ý|câu|phát\s*biểu|mệnh\s*đề|phần)\s+\(?[a-d](?!\w)|(?:khi|lúc|sau|từ|do|trong|tại|theo|vì|nhờ|trước)\s+(?:đó|ấy|này|vậy)|lúc\s+này|vì\s+(?:thế|vậy)|(?:này|đó|ấy|kia|nó|chúng|vẫn|cũng|tiếp\s*theo|còn\s+lại|vừa\s+(?:tính|tìm|nêu))'
                    r'|suy\s+ra|như\s+(?:vậy|thế)|tiếp\s+(?:tục|sau)|từ\s+đây|(?:kết\s*quả|giá\s*trị|kết\s*luận|điều|ý|lực|vận\s*tốc|tốc\s*độ|gia\s*tốc|thời\s*gian|quãng\s*đường|năng\s*lượng|nhiệt\s*lượng|đại\s*lượng|thời\s*điểm)\s+(?:ở\s+|nói\s+|nêu\s+)?trên)(?!\w)', re.I)
_NHAN_Y = re.compile(r'(?P<dong>(?m:^)[ \t]*(?:(?:ý|câu|phát\s*biểu|mệnh\s*đề)\s+)?)?(?<!\w)(?P<nhan>\*{0,2}\(?(?P<c>[a-d])\*{0,2}\)\*{0,2})', re.I)
_Y_NHAC = re.compile(_ROI + r'(?:ý|câu|phát\s*biểu|mệnh\s*đề|khẳng\s*định)\s+(?:(?:đúng|sai|là|còn\s*lại)\s*)*:?\s*(?P<ds>\(?[a-d](?!\w)\)?(?:\s*(?:,|;|&|và|hoặc)\s*(?:ý\s+)?\(?[a-d](?!\w)\)?)*)', re.I)
_Y_TRON = re.compile(_ROI + r'(?i:theo|từ|ở|như|giống|dùng|với|kết\s*quả)\s+\(?[a-d](?![\w\'(]|\s*[=<>≈/^_+*\-])|(?<![\w\\\'(])[a-d](?:\s*(?:,|;|và)\s*[a-d])*\s+(?:đều\s+|cùng\s+)?(?:đúng|sai)(?!\w)')      # "theo a", "a, c đúng": ý hay gia tốc a, khoảng cách d thì không chắc
_KET = re.compile(r'\s*(?:=>|⇒|→|kết\s*luận|vậy|đáp\s*án|tóm\s*lại)?[\s:*]*$', re.I)


def _xep_giai_y(sol, tt) -> str:
    """Lời giải câu Đúng–Sai xếp lại theo thứ tự ý mới. None nếu không chắc."""
    if not sol.strip():
        return sol
    che = _che(sol)
    bd = {Y[j]: Y[i] for i, j in enumerate(tt)}
    nhan = [m for m in _NHAN_Y.finditer(che) if m.group('c') in Y and (m.group('dong') is not None or not re.search(r'(?:ý|câu|phát\s*biểu|mệnh\s*đề|khẳng\s*định)\s*$', che[:m.start()], re.I))]
    n = len(tt)
    if ''.join(m.group('c') for m in nhan) != Y[:n] * (len(nhan) // n) or len(nhan) % n:
        return None
    if not nhan and any(v is not None for v in AZ.ai_tf(sol)):
        return None

    khoang = [m.span('ds') for m in _Y_NHAC.finditer(che)] + [m.span('nhan') for m in nhan]
    if any(not any(a <= m.start() + len(m.group(0)) - 1 < b for a, b in khoang) for m in _Y_TRON.finditer(che)):
        return None

    def nhac(s):                                                      # "theo ý a", "các ý a, c đúng" trong lời giải: đổi chữ
        ds = list(s)
        for m in _Y_NHAC.finditer(_che(s)):
            for x in re.finditer(r'(?<!\w)[a-d](?!\w)', m.group('ds')):
                if x.group(0) in bd:
                    ds[m.start('ds') + x.start()] = bd[x.group(0)]
        return ''.join(ds)
    ra, cuoi = [], 0
    for k in range(0, len(nhan), n):
        luot = nhan[k:k + n]
        dau = [m.start() for m in luot]
        het = nhan[k + n].start() if k + n < len(nhan) else len(sol)
        doan = [sol[a:b] for a, b in zip(dau, [*dau[1:], het])]
        duoi = ''
        if '\n' in doan[-1].strip('\n'):                              # sau ý cuối còn dòng nữa: chỉ yên tâm khi đó là dòng dẫn sang phần tóm tắt
            a, b = doan[-1].split('\n', 1)
            if b.strip():
                if not _KET.fullmatch(b):
                    return None
                doan[-1], duoi = a + '\n', b
        la, than, ngan = [], [], []
        for m, d in zip(luot, doan):
            l = m.end() - m.start()
            t = d[l:]
            g = t.rstrip(' \t\n,;.')
            la.append(d[:l]), than.append(nhac(g)), ngan.append(t[len(g):])
        ra += [nhac(sol[cuoi:dau[0]]), *(la[i] + than[j] + ngan[i] for i, j in enumerate(tt)), nhac(duoi)]
        cuoi = het
    moi = ''.join(ra) + (nhac(sol) if not nhan else '')
    cu, sau = AZ.ai_tf(sol), AZ.ai_tf(moi)
    return moi if [sau[i] for i in range(n)] == [cu[j] for j in tt] else None


def _xet_y(q) -> tuple:
    """Câu Đúng–Sai đảo ý được không → ({'nhan', 'than'}, lí do)."""
    x = _nhan_than(q.sub_items)
    if not x or len(q.sub_items) != 4:
        return None, 'không đủ bốn ý a, b, c, d theo thứ tự'
    da = (q.correct_answer or '').strip()
    if da and AZ.manual_tf(da) is None:
        return None, 'ô đáp án không theo dạng ĐSĐS'
    for i, t in enumerate(x[1]):
        che = _che(_nfc(t))
        m = _DUA_Y.search(che) or next((x for x in _VAT_TREN.finditer(che) if not _KHONG_VAT.search(x.group('vat'))), None)
        if m:
            return None, f'ý {Y[i]} có chữ "{m.group(0)}", có thể dựa vào ý khác'
        if find_intro(che) or _cau_sau(che):
            return None, f'cuối ý {Y[i]} còn dính dữ liệu của câu khác'
    sol = unicodedata.normalize('NFC', q.ai_solution or '')
    if _xep_giai_y(sol, [1, 2, 3, 0]) is None:
        return None, 'lời giải không chia rõ từng ý a, b, c, d'
    return {'nhan': x[0], 'than': x[1], 'sol': sol}, ''


def _dao_y(q, x, tt) -> bool:
    sol = _xep_giai_y(x['sol'], tt)
    if sol is None:
        return False
    q.sub_items = [x['nhan'][i] + x['than'][j] for i, j in enumerate(tt)]
    tay = AZ.manual_tf(q.correct_answer)
    if tay:
        q.correct_answer = AZ.tf_str([tay[j] for j in tt])
    q.ai_solution = sol
    return True


# ── mức độ Thầy đã duyệt (M8) ────────────────────────────────────────────────
def _bam(doc) -> dict:
    from core.muc_do import collect
    return {e['q'].id: e for e in collect(doc)}


def _chep_muc(q, cu, moi, tt):
    """Băm lại mức đã duyệt và đề xuất của AI theo bản đề mới; ý Đúng–Sai đi theo ý. Mức đã hết hiệu lực từ trước thì vẫn hết hiệu lực."""
    ten = {Y[j]: Y[i] for i, j in enumerate(tt)} if tt else {}
    q.levels = {ten.get(a, a): {**v, 'hash': moi if v.get('hash') == cu else v.get('hash')} if isinstance(v, dict) else v for a, v in (q.levels or {}).items()}
    a = q.level_ai
    if isinstance(a, dict):
        ds = [{**x, 'item': ten.get(x.get('item'), x.get('item'))} if isinstance(x, dict) else x for x in a.get('items') or []]
        q.level_ai = {**a, 'hash': moi if a.get('hash') == cu else a.get('hash'), 'items': sorted(ds, key=lambda x: str(x.get('item')) if isinstance(x, dict) else '') if ten else ds}


# ── đổi số liệu (M9) ─────────────────────────────────────────────────────────
def _bo_mot(bam, can, mau_ds) -> dict:
    """Các bộ số đã giải lại và khớp của một khuôn → {'bo': [{'bam', 'hat_giong', 'khuon', 'de'}], 'dot': đợt đầu còn câu chưa giải lại, None là hết}. None: chưa có khuôn dùng được."""
    from core import db, rut_khuon as RK
    r = db.get_khuon(bam)
    if not r or r['trang_thai'] != 'dat':
        return None
    bo, dot = [], None
    for d in range(DOT_MAX):
        try:
            x = RK.sinh_dot(bam, d, mau_ds)
        except (RK.T.LoiKhuon, RK.T.LoiBo):
            return {'bo': bo, 'dot': dot} if d else None
        for c in x['cau']:
            kq = (c['kiem'] or {}).get('kq')
            if kq == 'khop':
                bo.append({'bam': bam, 'hat_giong': c['nguon_goc']['hat_giong'], 'khuon': c['nguon_goc']['khuon'], 'de': c['kiem'].get('de'), 'bo_so': c['nguon_goc']['bo_so']})
            elif kq in (None, 'chua') and dot is None:
                dot = d
        if x['het'] or not x['cau'] or len(bo) >= can and all(b['de'] is None for b in bo[:can]):
            break
    bo.sort(key=lambda b: b['de'] is not None)                       # bộ số chưa vào "Đề n" nào thì dùng trước
    return {'bo': bo, 'dot': dot}


def _bo_khop(bam, can, mau_ds):
    """Như _bo_mot; chưa đủ thì lấy thêm bộ số đã giải lại khớp với lời văn đổi bối cảnh (core/boi_canh.py): số và đáp án như nhau, chỉ khác lời kể."""
    from core import boi_canh as BC, db, rut_khuon as RK
    a = _bo_mot(bam, can, mau_ds)
    if not a or len(a['bo']) >= can:
        return a
    k2 = db.get_khuon(BC.khoa(bam))
    if not k2 or k2['ket_qua'].get('khuon') != RK.mo(db.get_khuon(bam)['khuon']).bam:      # khuôn đổi số đã viết lại: lời văn dựa trên khuôn cũ bỏ
        return a
    da = [x['bo_so'] for x in a['bo']]
    b = _bo_mot(BC.khoa(bam), can, mau_ds) or {'bo': []}
    return {**a, 'bo': a['bo'] + [x for x in b['bo'] if x['bo_so'] not in da]}                # hai mã không được cùng một bộ số


def _cac_ban_doi_so(goc, ma, mau_ds, nhac) -> tuple:
    """Đề của từng mã trước khi đảo: mã đầu là đề gốc, các mã sau đã đổi số. → ([tài liệu], [tập id câu đã đổi], còn thiếu bộ số ở khuôn nào)."""
    from core import de_tuong_tu as DT
    muc, can_moi = DT.cac_muc(goc), len(ma) - 1
    lan, kho, thieu, chua, giu, da_doi = {}, {}, [], [], [], []
    for u in muc:
        if u['goc']:
            lan[u['bam_goc']] = lan.get(u['bam_goc'], 0) + 1         # hai câu y hệt nhau trong đề lấy hai bộ số khác nhau
    con, ten_phan = {}, {id(q): t for s, t in zip(goc.sections, _ten_phan(goc)) for q in s.questions}
    for u in muc:
        ten = u['ten'] = f'{u["ten"]} phần {ten_phan[id(u["cung"][0])]}'
        if not u['goc']:
            giu.append(ten)
            continue
        b = u['bam_goc']
        if b not in kho:
            kho[b] = _bo_khop(b, can_moi * lan[b], mau_ds)
            con[b] = list(kho[b]['bo']) if kho[b] else []
            if kho[b] and len(kho[b]['bo']) < can_moi * lan[b]:
                thieu.append({'bam': b, 'ten': ten, 'co': len(kho[b]['bo']), 'can': can_moi * lan[b], 'dot': kho[b]['dot']})
        if not kho[b]:
            (da_doi if any((q.nguon_goc or {}).get('bam') for q in u['cung']) else chua).append(ten)
    ban, doi, dung_goc, loi_van = [Document.from_dict(copy.deepcopy(goc.to_dict()))], [set()], {}, []
    for m in ma[1:]:
        chon, da_dung = {}, []
        for u in muc:
            if u['goc'] and kho[u['bam_goc']]:
                if con[u['bam_goc']]:
                    x = chon[u['uid']] = con[u['bam_goc']].pop(0)
                    da_dung += [x['de']] if x['de'] else []
                    if '~' in x['bam'] and u['ten'] not in loi_van:
                        loi_van.append(u['ten'])
                else:
                    dung_goc.setdefault(u['ten'], []).append(m)
        r = DT.lap_de(goc, chon, {}, 2)
        nhac += [f'Mã {m}: {x}' for x in r['bo']]
        if da_dung:
            nhac.append(f'Mã {m}: {len(da_dung)} câu lấy bộ số đã dùng ở Đề {", ".join(map(str, sorted(set(da_dung))))} vì chưa có bộ số khớp nào mới hơn')
        d, moi = Document.from_dict(r['document']), set()
        d.id, d.title = goc.id, goc.title
        for s, t in zip(goc.sections, d.sections):                   # mã của câu, nhóm lấy theo đề gốc: cùng hạt giống thì ra y hệt (M8)
            t.id = s.id
            for a, b in zip(s.questions, t.questions):
                b.id, b.group_id = a.id, a.group_id
                if (b.nguon_goc or {}).get('bam') and b.nguon_goc.get('kiem'):
                    if b.nguon_goc['kiem'] != 'khop':
                        raise LoiMa(f'câu {a.number}: bộ số mới chưa giải lại khớp')
                    moi.add(b.id)
                    if isinstance(b.level_ai, dict):
                        b.level_ai['at'] = ''
                else:
                    b.nguon_goc = copy.deepcopy(a.nguon_goc)
        ban.append(d)
        doi.append(moi)
    if loi_van:
        nhac.append(f'{_gom(loi_van)}: có mã dùng lời văn đã đổi bối cảnh, vì bộ số mới được giải lại với lời văn ấy')
    if da_doi:
        nhac.append(f'{_gom(da_doi)} là câu đã đổi số từ đề gốc nên mọi mã dùng chung số. Mở đề gốc rồi chia mã thì mỗi mã có một bộ số, không tốn lượt viết khuôn')
    if chua:
        nhac.append(f'{_gom(chua)} chưa có khuôn đổi số nên mọi mã dùng câu gốc. Thầy vào Công cụ, Tạo đề tương tự để AI viết khuôn trước')
    for t, ds in dung_goc.items():
        nhac.append(f'{t} chưa đủ bộ số đã giải lại khớp: mã {", ".join(ds)} dùng câu gốc')
    if giu:
        nhac.append(f'{_gom(giu)} không đổi số được nên mọi mã giữ câu gốc (lí do từng câu: Công cụ, Tạo đề tương tự)')
    return ban, doi, thieu


def _uoc(thieu) -> dict:
    from core import de_tuong_tu as DT, rut_khuon as RK
    n = sum(-(-(t['can'] - t['co']) // RK.MOI_DOT) for t in thieu if t['dot'] is not None)
    return {'luot': n, 'usd': round(n * RK.MOI_DOT * DT.UOC_KIEM, 4)}


def _gom(ten: list) -> str:
    """["Câu 1 phần I", "Câu 3 phần I", "Câu 2 phần II"] → "Câu 1, 3 phần I; Câu 2 phần II"."""
    gom = {}
    for t in ten:
        a, p = t.split(' phần ', 1)
        loai, so = a.rsplit(' ', 1)
        gom.setdefault((loai, p), []).append(so)
    return '; '.join(f'{loai} {", ".join(so)} phần {p}' for (loai, p), so in gom.items())


# ── lập các mã ───────────────────────────────────────────────────────────────
def _ban_goc(doc) -> Document:
    """Bản sao để làm việc: mã câu không trùng nhau, dấu tiếng Việt về một kiểu gõ (file tách từ PDF có khi lưu dấu rời, tìm chữ "câu" không ra),
    phương án bị nuốt vào đề thì tách ra. Mức độ đã duyệt băm lại theo."""
    from core.importer import rescue_options_from_text
    d, da = Document.from_dict(copy.deepcopy(doc.to_dict())), set()
    for i, sec in enumerate(d.sections):
        for j, q in enumerate(sec.questions):
            if q.id in da or not q.id:
                q.id = f'{q.id or "q"}_{i}_{j}'
            da.add(q.id)
    cu = _bam(d)
    for sec in d.sections:
        sec.label, sec.intro = _nfc(sec.label), _nfc(sec.intro)
        for q in sec.questions:
            q.text, q.shared_context, q.ai_solution, q.correct_answer = map(_nfc, (q.text, q.shared_context, q.ai_solution, q.correct_answer))
            q.options, q.sub_items = ([_nfc(x) for x in ds] for ds in (q.options, q.sub_items))
            if _loai(sec, q) == 'mcq':
                rescue_options_from_text(q)
    _bam_lai(d, {}, cu)
    return d


def _so_moi(sec) -> dict:
    """Số in ở từng chỗ của phần: chỗ nào giữ số chỗ ấy; đề gốc đánh số lặp hay lùi thì đánh lại từ 1."""
    vt = [j for j, q in enumerate(sec.questions) if q.kind != 'vi_du']
    if not AZ._section_kind(sec):
        return {}
    so = [_so(sec.questions[j]) for j in vt]
    return dict(zip(vt, so if all(a < b for a, b in zip(so, so[1:])) else range(1, len(so) + 1)))


def lap(doc, ma, hat_giong=1, dao_cau=True, dao_pa=True, dao_y=False, doi_so=False, mau_ds='tron') -> dict:
    """→ {'ma': [{'ma', 'document', 'bang': [{'phan', 'so', 'goc', 'dap_an', 'thu_tu', 'loai', 'doi_so'}], 'doi_so': số câu đã đổi số}],
    'phan': [{'phan', 'ten', 'loai'}], 'nhac': [lời nhắc], 'thieu': [khuôn còn thiếu bộ số khớp],
    'uoc': {'luot', 'usd'} để AI giải lại cho đủ}. thu_tu: "CADB" = phương án A mới là C cũ; '' là không đảo."""
    ma = doc_ma(ma)
    goc, nhac, thieu = _ban_goc(doc), [], []
    if not any(AZ._section_kind(s) and any(q.kind != 'vi_du' for q in s.questions) for s in goc.sections):
        raise LoiMa('Đề chưa có câu hỏi nào để đảo')
    ban, doi = [goc] * len(ma), [set() for _ in ma]
    if doi_so:
        ban, doi, thieu = _cac_ban_doi_so(goc, ma, mau_ds, nhac)
    phan, so_goc = _khoi(goc, nhac), _SoCau(goc)
    cau = [{j for j, q in enumerate(s.questions) if q.kind != 'vi_du'} for s in goc.sections]
    for i, s in enumerate(goc.sections):
        if AZ._section_kind(s) and list(_so_moi(s).values()) != [_so(s.questions[j]) for j in sorted(cau[i])]:
            nhac.append(f'{_goi_phan(so_goc.ten[i])}: số câu của đề gốc bị lặp hoặc lùi nên các mã đánh số lại từ 1')
    li_do, xep_cu, chuoi_cu, ra = {}, [[] for _ in goc.sections], [], []
    cu = _bam(goc)
    for k, m in enumerate(ma):
        x_pa, x_y = ({}, {}) if not k or ban[k] is not ban[k - 1] else (x_pa, x_y)
        for i, s in enumerate(ban[k].sections if not x_pa and not x_y else []):
            for j in sorted(cau[i]):
                q = s.questions[j]
                loai = _loai(s, q)
                x, vi = _xet_pa(q, s) if loai == 'mcq' else _xet_y(q) if loai == 'tf' and dao_y else (None, '')
                if x:
                    (x_pa if loai == 'mcq' else x_y)[q.id] = x
                if vi and (dao_pa or loai == 'tf'):
                    li_do.setdefault(('phương án' if loai == 'mcq' else 'ý', vi), {}).setdefault(_ten(so_goc, (i, j)))
        for lan in range(20):
            r = random.Random(f'{hat_giong}|{k}|{lan}')
            xep = []
            for i, s in enumerate(ban[k].sections):
                chu = {j: AZ._plan_question(s, s.questions[j], 'mcq', 0, False)['answer'] for j in cau[i] if _loai(s, s.questions[j]) == 'mcq' and (not dao_pa or s.questions[j].id not in x_pa)}
                xep.append(_xep(r, len(s.questions), phan[i], cau[i], xep_cu[i], chu) if dao_cau else list(range(len(s.questions))))
            moi, thu_tu = _dung(ban[k], so_goc.ten, xep, r, x_pa if dao_pa else {}, x_y)
            bang = _bang(goc, so_goc.ten, moi, thu_tu, doi[k])
            chuoi = [(b['phan'], b['dap_an']) for b in bang]
            if chuoi not in chuoi_cu:
                break
        _bam_lai(moi, thu_tu, cu if ban[k] is goc else _bam(ban[k]))
        kiem_ma(ban[k], moi)
        for i, o in enumerate(xep):
            xep_cu[i].append(o)
        chuoi_cu.append(chuoi)
        ra.append({'ma': m, 'document': moi.to_dict(), 'bang': bang, 'doi_so': len(doi[k])})
    nhac = list(dict.fromkeys(nhac)) + _nhac_m7(so_goc.ten, ma, phan, cau, xep_cu, chuoi_cu, ra, dao_cau, dao_pa)
    for (gi, vi), ten in li_do.items():
        nhac.append(f'{_gom(list(ten))} không đảo {gi}: {vi}')
    thieu_da = [f'Câu {b["goc"]} phần {b["phan"]}' for b in ra[0]['bang'] if b['loai'] != 'essay' and (b['dap_an'] == CHUA_CO or '?' in b['dap_an'])]
    if thieu_da:
        nhac.insert(0, f'{_gom(sorted(thieu_da, key=lambda t: (so_goc.ten.index(t.split(" phần ", 1)[1]), int(re.search(r"[0-9]+", t).group(0)))))} của đề gốc chưa đủ đáp án: bảng ghi "{CHUA_CO}" hoặc "?" ở chỗ thiếu')
    ten_in = {}                                                        # phần nối tiếp không tiêu đề gộp vào phần trước nó, như trên đề in
    for i, s in enumerate(goc.sections):
        if AZ._section_kind(s) and cau[i]:
            t = so_goc.ten[i]
            ten_in.setdefault(t, {'phan': t, 'ten': (s.label + t[t.index(' ('):] if t.endswith(')') and ' (lần ' in t else s.label) or f'{_goi_phan(t)}. {AZ.PART_NAME[AZ._section_kind(s)]}', 'loai': AZ._section_kind(s)})
    return {'ma': ra, 'phan': list(ten_in.values()), 'nhac': nhac, 'thieu': thieu, 'uoc': _uoc(thieu),
            'cach': {'hat_giong': str(hat_giong), 'dao_cau': dao_cau, 'dao_pa': dao_pa, 'dao_y': dao_y, 'doi_so': doi_so}}


def _dung(goc, ten, xep, r, x_pa, x_y) -> tuple:
    """Một mã: xếp lại câu, đánh số, đảo phương án, sửa số câu nhắc tới. → (tài liệu, {id câu: thứ tự phương án / ý})."""
    moi, thu_tu, so = Document.from_dict(copy.deepcopy(goc.to_dict())), {}, {}
    for s, o in zip(moi.sections, xep):
        moi_so = _so_moi(s)
        s.questions = [s.questions[j] for j in o]
        for j, q in enumerate(s.questions):
            so[q.id] = q.number = moi_so.get(j, q.number)
    tn = [(i, q) for i, s in enumerate(moi.sections) for q in s.questions if q.kind != 'vi_du' and _loai(s, q) == 'mcq']
    duoc = []
    for i, q in tn:
        x = x_pa.get(q.id)
        if x and x['dung'] is not None:
            duoc.append((i, q, {x['dung']} if x['dung'] in x['yen'] else set(range(len(x['than']))) - x['yen']))
        elif not x:
            c = AZ._plan_question(moi.sections[i], q, 'mcq', 0, False)['answer']
            if c:
                duoc.append((i, q, {CHU.index(c)}))
    dich = {q.id: c for (_, q, _), c in zip(duoc, _rai_chu(r, [(ten[i], ds) for i, _, ds in duoc]))}
    for _, q in tn:
        if q.id in x_pa:
            thu_tu[q.id] = tt = _tt_pa(r, x_pa[q.id], dich.get(q.id))
            _dao_pa(q, x_pa[q.id], tt)
    for s in moi.sections:
        for q in s.questions:
            if q.id in x_y:
                tt = r.sample(range(4), 4)
                if _dao_y(q, x_y[q.id], tt):
                    thu_tu[q.id] = tt
    cu = _SoCau(goc)
    for i, s in enumerate(moi.sections):
        s.intro = _doi_so_cau(s.intro or '', i, cu, so, loi_dan=True)
        for q in s.questions:
            q.text, q.shared_context, q.ai_solution = (_doi_so_cau(x or '', i, cu, so, q) for x in (q.text, q.shared_context, q.ai_solution))
            q.options, q.sub_items = ([_doi_so_cau(x, i, cu, so, q) for x in ds] for ds in (q.options, q.sub_items))
    return moi, thu_tu


def _bam_lai(moi, thu_tu, cu):
    sau = _bam(moi)
    for s in moi.sections:
        for q in s.questions:
            if q.id in cu and q.id in sau:
                _chep_muc(q, cu[q.id]['hash'], sau[q.id]['hash'], thu_tu.get(q.id) if cu[q.id]['kind'] == 'tf' else None)


def _bang(goc, ten, moi, thu_tu, doi) -> list:
    """Bảng đáp án của một mã, đọc bằng đúng bộ đọc đáp án của bảng Azota."""
    so_goc = {q.id: q.number for s in goc.sections for q in s.questions}
    ra = []
    for s, t in zip(moi.sections, ten):
        for q in s.questions:
            if _dung_yen(s, q):
                continue
            loai = _loai(s, q)                                        # phần lẫn nhiều dạng câu: đọc đáp án theo dạng của chính câu ấy
            it, tt = AZ._plan_question(s, q, loai, 0, False), thu_tu.get(q.id)
            ra.append({'phan': t, 'so': q.number, 'goc': so_goc[q.id], 'dap_an': _dap_an(it), 'thu_tu': ''.join((CHU if loai == 'mcq' else Y)[j] for j in tt) if tt else '',
                       'loai': loai, 'doi_so': q.id in doi})
    return ra


def _dap_an(it) -> str:
    a = it['answer']
    if it['kind'] == 'tf':
        return CHUA_CO if all(v is None for v in a) else AZ.tf_str(a[:len(it['items']) or 4])
    if it['kind'] == 'essay':
        da, sol = (it['q'].correct_answer or '').strip(), (it['q'].ai_solution or '').strip()
        return da if da and len(da) <= 40 else 'xem lời giải' if da or sol and not sol.startswith('[AI không') else CHUA_CO
    return a or CHUA_CO


def _nhac_m7(ten, ma, phan, cau, xep, chuoi, ra, dao_cau, dao_pa) -> list:
    """Chỗ nào đề không cho phép rải đáp án hay tách các mã đủ xa thì nói ra."""
    nhac = []
    for a in range(len(ma)):
        for b in range(a):
            if ra[a]['document'] == ra[b]['document']:
                nhac.append(f'Mã {ma[b]} và mã {ma[a]} giống hệt nhau: đề không còn gì để đảo')
            elif chuoi[a] == chuoi[b]:
                nhac.append(f'Mã {ma[b]} và mã {ma[a]} có cùng chuỗi đáp án')
    for i, p in enumerate(phan):
        if dao_cau and len(p['khoi']) >= KHOI_IT:
            cap = [f'{ma[b]} và {ma[a]}' for a in range(len(ma)) for b in range(a) if _trung(xep[i][a], xep[i][b], cau[i]) > TRUNG * len(cau[i])]
            if cap:
                nhac.append(f'{_goi_phan(ten[i])}: mã {"; ".join(cap)} trùng nhau quá {TRUNG:.0%} câu cùng số vì nhiều câu phải đi liền hoặc đứng yên')
    lien = [x['ma'] for x in ra for p in dict.fromkeys(b['phan'] for b in x['bang']) if _qua_lien([b['dap_an'] if b['loai'] == 'mcq' and b['dap_an'] != CHUA_CO else None for b in x['bang'] if b['phan'] == p])]
    if lien:
        nhac.append(f'Mã {", ".join(dict.fromkeys(lien))} có hơn {LIEN} câu liền cùng chữ cái đáp án vì nhiều câu không đảo được phương án' if dao_pa else f'Mã {", ".join(dict.fromkeys(lien))} có hơn {LIEN} câu liền cùng chữ cái đáp án (Thầy đang tắt đảo phương án)')
    return nhac


# ── tự kiểm (M1) ─────────────────────────────────────────────────────────────
def _che_so(chu) -> str:
    """Bỏ mọi số câu nhắc tới, để so phần chữ còn lại."""
    ra, cuoi = [], 0
    for x in _cac_nhac(chu):
        ra += [chu[cuoi:x['a']], '#']
        cuoi = x['b']
    return ''.join(ra) + chu[cuoi:]


def _dich(chu, i, so: _SoCau, q=None, loi_dan=False) -> list:
    """Mỗi chỗ nhắc số câu đang chỉ tới những câu nào; lời dặn chung, nhãn "Bài 1:" thì so chính con số."""
    return [('giữ số', *_trai(x['so'])) if ds is None else tuple(sorted(t[1].id if t else f'?{n}' for n, t in ds)) for x, ds in so.nhac(i, chu, q, loi_dan)]


def _than_pa(q) -> list:
    """Nội dung từng phương án (chữ đã bỏ nhãn, bỏ số câu, kèm hình)."""
    hinh = (q.option_images or []) + [[]] * len(q.options)
    return [(_che_so(AZ._strip_label(o)), tuple(im.filename for im in h)) for o, h in zip(q.options, hinh)]


def _nfc(x):
    return unicodedata.normalize('NFC', x or '')


def _loi_cau(a, b, s, t) -> list:
    """Câu gốc a và câu ở mã mới b: có đúng là một câu không."""
    loi = []
    for ten, x, y in (('đề', a.text, b.text), ('dữ liệu dùng chung', a.shared_context, b.shared_context)):
        if _che_so(x or '') != _che_so(y or ''):
            loi.append(f'{ten} bị sửa chữ')
    for ten in ('images', 'shared_images', 'solution_images'):
        if [x.filename for x in getattr(a, ten) or []] != [x.filename for x in getattr(b, ten) or []]:
            loi.append('hình bị đổi')
    if any(getattr(a, x) != getattr(b, x) for x in ('kind', 'show_solution', 'answer_lines', 'nguon_goc', 'raw_html', 'group_id')):
        loi.append('thuộc tính của câu bị đổi')
    pa, pb = _than_pa(a), _than_pa(b)
    if sorted(pa) != sorted(pb):
        loi.append('phương án thiếu, thừa hoặc sửa chữ')
    ya, yb = ([_che_so(AZ._strip_label(x)) for x in q.sub_items] for q in (a, b))
    if sorted(ya) != sorted(yb):
        loi.append('ý a, b, c, d thiếu, thừa hoặc sửa chữ')
    if loi:
        return loi
    loai = _loai(s, a) or 'essay'
    ia, ib = (AZ._plan_question(x, q, loai, 0, False) for x, q in ((s, a), (t, b)))
    if loai == 'mcq':
        nd = lambda p, c: p[CHU.index(c)] if c and CHU.index(c) < len(p) else c or None  # noqa: E731
        if nd(pa, ia['answer']) != nd(pb, ib['answer']):
            loi.append('đáp án không còn chỉ đúng nội dung cũ')
        if nd(pa, ia['ai_answer']) != nd(pb, ib['ai_answer']):
            loi.append('lời giải chọn khác nội dung cũ')
        x, y = _che(_nfc(a.ai_solution)), _che(_nfc(b.ai_solution))
        cx, cy = ([(m.start(), m.group(0)) for m in re.finditer(_LETTER, z)] for z in (x, y))
        chi, vi = _chu_trong_giai(_nfc(a.ai_solution), _nfc(_chu_de(a, s)), ia['ai_answer'] or ia['answer']) if pa != pb or [c for _, c in cx] != [c for _, c in cy] else ([], '')
        if _che_so(re.sub(_LETTER, '#', x)) != _che_so(re.sub(_LETTER, '#', y)) or len(cx) != len(cy):
            loi.append('lời giải bị sửa ngoài chữ cái phương án')
        elif vi or any(nd(pa, c) != nd(pb, d) if (o, c) in chi else c != d for (o, c), (_, d) in zip(cx, cy)):
            loi.append('lời giải còn chữ cái trỏ nhầm phương án')
        ct = lambda q: ['#' if re.search('[A-D]', _che(z)) else z for z in _CONG_THUC.findall(_nfc(q.ai_solution))]  # noqa: E731
        if ct(a) != ct(b):
            loi.append('công thức trong lời giải bị sửa')
    elif loai == 'tf' and a.sub_items:
        if sorted(zip(ya, map(str, ia['answer']))) != sorted(zip(yb, map(str, ib['answer']))) or sorted(zip(ya, map(str, ia['ai_answer']))) != sorted(zip(yb, map(str, ib['ai_answer']))):
            loi.append('Đúng, Sai không còn đi với ý của nó')
        tu = lambda q: sorted(re.findall(r'\w+|[^\w\s]', re.sub(r'(?<!\w)[a-d](?=\W|$)', '#', _che_so(_nfc(q.ai_solution)))))  # noqa: E731
        if tu(a) != tu(b):
            loi.append('lời giải bị thiếu hoặc thừa chữ')
    elif _che_so(a.ai_solution or '') != _che_so(b.ai_solution or '') or a.correct_answer != b.correct_answer:
        loi.append('đáp án hoặc lời giải bị sửa')
    return loi


def kiem_ma(goc, moi) -> None:
    """Mã `moi` có đúng là đề `goc` đảo lại không; sai là ném LoiMa (M1–M6, M8). Kiểm trên thành phẩm, không dựa vào thứ tự mà lap() đã dùng."""
    loi = []
    if [(s.id, s.type, s.label, _che_so(s.intro or ''), s.is_theory, [x.filename for x in s.images or []], len(s.questions)) for s in goc.sections] != \
            [(s.id, s.type, s.label, _che_so(s.intro or ''), s.is_theory, [x.filename for x in s.images or []], len(s.questions)) for s in moi.sections]:
        raise LoiMa('Mã đề dựng ra lệch đề gốc: số phần, tiêu đề phần hoặc số câu khác nhau')
    sa, sb = _SoCau(goc), _SoCau(moi)
    ba, bb = _bam(goc), _bam(moi)
    from core.muc_do import approved_levels
    danh = [any(_so(q) != _so(p) for q, p in zip(s.questions, t.questions)) for s, t in zip(goc.sections, moi.sections)]      # phần phải đánh số lại
    for i, (s, t) in enumerate(zip(goc.sections, moi.sections)):
        ten = f'phần {sa.ten[i]}'
        da = {q.id: q for q in s.questions}
        if sorted(da) != sorted(q.id for q in t.questions):
            loi.append(f'{ten} thiếu hoặc thừa câu')
            continue
        ngoai = lambda chu, q=None, dan=False, i=i: any(x and danh[x[0]] for _, ds in sa.nhac(i, chu, q, dan) for _, x in ds or [])  # noqa: E731
        if not danh[i] and not ngoai(s.intro or '', None, True) and _dich(s.intro or '', i, sa, loi_dan=True) != _dich(t.intro or '', i, sb, loi_dan=True):
            loi.append(f'{ten}: lời dẫn nhắc sai số câu')
        so = [_so(q) for q in t.questions if q.kind != 'vi_du']
        if AZ._section_kind(s) and any(x >= y for x, y in zip(so, so[1:])):
            loi.append(f'{ten}: số câu không tăng dần')
        truoc = {q.id: [p.id for p in s.questions[:j]] for j, q in enumerate(s.questions)}
        for j, b in enumerate(t.questions):
            a = da[b.id]
            c = f'câu {a.number} {ten}'
            if _dung_yen(s, a) and s.questions[j].id != b.id:
                loi.append(f'{c}: ví dụ hoặc lý thuyết bị dời chỗ')
            loi += [f'{c}: {x}' for x in _loi_cau(a, b, s, t)]
            sap = lambda q, so_, i=i: sorted(map(str, (_dich(x, i, so_, q) for x in _cac_chu(q) + [q.ai_solution or ''])))  # noqa: E731
            if not danh[i] and not any(ngoai(x, a) for x in _cac_chu(a) + [a.ai_solution or '']) and sap(a, sa) != sap(b, sb):
                loi.append(f'{c}: nhắc sai số câu khác')
            n, sau = _keo(a)
            if n and truoc[a.id][-n:] != [q.id for q in t.questions[max(0, j - n):j]]:
                loi.append(f'{c}: "câu trên", "dữ kiện trên" không còn là câu đứng trước')
            can = [s.questions[k].id for k in _ke_tiep(s.questions, len(truoc[a.id]), sau)]
            if can != [t.questions[k].id for k in _ke_tiep(t.questions, j, sau)][:len(can)]:
                loi.append(f'{c}: các câu dùng chung dữ liệu không còn đi liền sau nó')
            if a.id in ba and b.id in bb:
                x, y = ba[a.id], bb[b.id]
                muc = lambda e, q: sorted((_che_so(AZ._strip_label(q.sub_items[Y.index(k)])) if k in Y and len(q.sub_items) > Y.index(k) else k, v) for k, v in approved_levels(q, e['ids'], e['hash']).items())  # noqa: E731
                if muc(x, a) != muc(y, b):
                    loi.append(f'{c}: mức độ đã duyệt bị mất hoặc lệch')
        for g in dict.fromkeys(q.group_id for q in s.questions if q.group_id):
            x, y = ([q for q in z.questions if q.group_id == g] for z in (s, t))
            vt = [t.questions.index(q) for q in y]
            if [q.id for q in x] != [q.id for q in y] or vt != list(range(vt[0], vt[0] + len(vt))) and [s.questions.index(q) for q in x] == list(range(s.questions.index(x[0]), s.questions.index(x[0]) + len(x))):
                loi.append(f'câu ghép từ câu {x[0].number} {ten} bị tách hoặc đổi thứ tự')
    if loi:
        raise LoiMa('Mã đề dựng ra lệch đề gốc, app không giao: ' + '; '.join(loi[:5]))


# ── xuất file ────────────────────────────────────────────────────────────────
def xuat(ra, thu_muc, settings=None, word=True, pdf=False, dap_an=False) -> list:
    """Ghi các mã và Bảng đáp án.xlsx vào thu_muc → [tên file]."""
    from core.exporter import export_pdf, export_word
    from core.importer import plain_ds_tables
    tep = []
    for m in ra['ma']:
        ten, st = 'Mã ' + _ten_tep(m['ma']), {**(settings or {}), 'ma_de': m['ma']}
        d = Document.from_dict(copy.deepcopy(m['document']))
        plain_ds_tables(d)
        for bat, duoi, f, giai in ((word, '.docx', export_word, False), (pdf, '.pdf', export_pdf, False), (dap_an, ' - đáp án.docx', export_word, True)):
            if not bat:
                continue
            for s, q in [(s, q) for s in d.sections for q in s.questions] if giai else []:      # bản đáp án gạch chân đúng như bảng đáp án: exporter đọc lời giải bằng luật khác nên ghi sẵn đáp án vào ô
                loai = _loai(s, q)
                if loai in ('mcq', 'tf'):
                    da = AZ._plan_question(s, q, loai, 0, False)['answer']
                    q.correct_answer = AZ.tf_str(da) if loai == 'tf' else da or CHUA_CO
            f(d, os.path.join(thu_muc, ten + duoi), giai, st)
            tep.append(ten + duoi)
    ghi_bang(ra, os.path.join(thu_muc, 'Bảng đáp án.xlsx'))
    return tep + ['Bảng đáp án.xlsx']


def ghi_bang(ra, duong) -> None:
    """Sheet "Đáp án" (hàng là câu theo từng phần, cột là mã), "Đối chiếu" (câu của mã → câu của đề gốc) và "Cách đảo" (chọn lại y như vậy thì xuất lại đúng bộ này)."""
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    vien = Border(**{c: Side(style='thin', color='B9C3D3') for c in ('left', 'right', 'top', 'bottom')})

    def sheet(ws, dau, hang, rong, ngat):
        ws.append(dau)
        for h in hang:
            ws.append(h)
        for n, h in enumerate(ws.iter_rows(), 1):
            doi_phan = n > 2 and ngat(hang[n - 2]) != ngat(hang[n - 3])
            for o in h:
                if o.data_type == 'f':                                # đáp án "= 5", "=> 5 m/s" là chữ, không phải công thức: để công thức thì Excel không mở được file
                    o.data_type = 's'
                o.font = Font(name='Times New Roman', size=12, bold=n == 1, color='FFFFFF' if n == 1 else '000000')
                o.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
                o.border = Border(left=vien.left, right=vien.right, bottom=vien.bottom, top=Side(style='medium', color='1B3A6B')) if doi_phan else vien
                if n == 1:
                    o.fill = PatternFill('solid', fgColor='1B3A6B')
        for i, w in enumerate(rong, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = 'A2'
        ws.print_title_rows = '1:1'
        ws.page_setup.paperSize, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 9, 1, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.print_options.horizontalCentered = True
    wb = openpyxl.Workbook()
    ma = [m['ma'] for m in ra['ma']]
    rong = max(10, min(26, max((len(_goi_phan(b['phan'])) for b in ra['ma'][0]['bang']), default=0) + 2))
    hang = [[_goi_phan(b['phan']), b['so'], *(m['bang'][n]['dap_an'] for m in ra['ma'])] for n, b in enumerate(ra['ma'][0]['bang'])]
    ws = wb.active
    ws.title = 'Đáp án'
    sheet(ws, ['Phần', 'Câu', *ma], hang, [rong, 7, *[max(10, len(x) + 4) for x in ma]], lambda h: h[0])
    ds = [[m['ma'], _goi_phan(b['phan']), b['so'], b['goc'], ' '.join(b['thu_tu']) or 'giữ nguyên' if b['loai'] in ('mcq', 'tf') and not b['doi_so'] else '', 'số mới' if b['doi_so'] else 'số đề gốc', b['dap_an']] for m in ra['ma'] for b in m['bang']]
    sheet(wb.create_sheet('Đối chiếu'), ['Mã', 'Phần', 'Câu', 'Câu ở đề gốc', 'Thứ tự phương án (theo chữ cái ở đề gốc)', 'Số liệu', 'Đáp án'], ds, [10, rong, 7, 14, 26, 12, 14], lambda h: h[0])
    c = ra.get('cach')
    if c:
        co = lambda k: 'có' if c[k] else 'không'  # noqa: E731
        sheet(wb.create_sheet('Cách đảo'), ['Lựa chọn', 'Bộ đề này'], [
            ['Tên đề', ra['ma'][0]['document'].get('title') or ''], ['Danh sách mã', ', '.join(ma)], ['Cách đảo số', c['hat_giong']], ['Đảo câu trong từng phần', co('dao_cau')], ['Đảo phương án A–D', co('dao_pa')],
            ['Đảo ý a)–d) câu Đúng–Sai', co('dao_y')], ['Số liệu', 'mỗi mã một bộ số' if c['doi_so'] else 'như đề gốc'],
            ['Xuất lại đúng bộ này', 'Mở lại đề, chọn y như trên rồi gõ Cách đảo số. Đề hoặc đáp án đã sửa sau khi in thì bộ xuất lại có thể khác: luôn chấm bằng bảng nằm cùng thư mục với đề đã in.']], [28, 70], lambda h: '')
    wb.save(duong)


def bang_khac(ra, duong) -> bool:
    """Bảng đáp án đã xuất ở `duong` có ghi khác bộ vừa lập ở mã trùng tên không (đề đã in một đằng, đáp án xuất lại một nẻo). Không đọc được, không có mã chung thì False."""
    import openpyxl
    try:
        wb = openpyxl.load_workbook(duong, read_only=True)
        try:
            dau, *hang = [[str('' if x is None else x) for x in h] for h in wb['Đáp án'].iter_rows(values_only=True)]
        finally:
            wb.close()
    except Exception:  # noqa: BLE001 — file của người khác, đang mở, hỏng: không có gì để so
        return False
    cu = {m: [h[k] for h in hang if len(h) > k] for k, m in enumerate(dau) if k > 1}
    return any(m['ma'] in cu and cu[m['ma']] != [b['dap_an'] for b in m['bang']] for m in ra['ma'])
