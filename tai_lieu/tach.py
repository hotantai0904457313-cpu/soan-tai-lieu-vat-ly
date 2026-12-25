# -*- coding: utf-8 -*-
"""TÁCH bản gốc 2-trong-1 → Bản học sinh + Bản giáo viên — dùng được cả SAU KHI Thầy chạy VPT / AIOMT.

Chỉ XOÁ NGUYÊN ĐOẠN, không đụng tới công thức (đối tượng MathType nằm trong các đoạn được giữ):
    Bản HS = bỏ đoạn chỉ-GV (TL-LoiGiai, TL-BangDapAn, TL-NhanGV)   — giữ dòng chấm, ô đáp án, họ tên
    Bản GV = bỏ đoạn chỉ-HS (TL-DongCham, TL-ODapAn, TL-HoTen)      — giữ lời giải, bảng đáp án

Nhận ra một đoạn bằng HAI dấu độc lập, có một là đủ:
  1. KIỂU ĐOẠN, so theo TÊN kiểu (Word tiếng Việt có thể đổi mã kiểu — "BodyText" → "ThnVnban" — còn
     tên thì giữ). So 21 cặp file thật của Thầy trước / sau VPT: kiểu đoạn và định dạng đoạn còn nguyên.
  2. DẤU TRANG ẨN `_TLH_nnnn` / `_TLG_nnnn` bọc từng đoạn — dự phòng nếu một công cụ làm mất kiểu đoạn.

Riêng Bản GV có thêm bước TÔ ĐÁP ÁN (làm được thì làm, không được thì thôi, không bao giờ làm hỏng file):
gạch chân chữ cái phương án đúng, đổi ô "□ Đ □ S" thành "Đúng" / "Sai" — đọc từ dòng "Đáp án: …" của
chính câu đó, nên Thầy sửa đáp án trong Word rồi tách vẫn ra đúng.
"""
import os
import re
import unicodedata

from docx import Document as DocxDoc
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from docx.text.paragraph import Paragraph

from . import mau

_W_P, _W_TBL, _W_TC = qn('w:p'), qn('w:tbl'), qn('w:tc')
_OLE = '{urn:schemas-microsoft-com:office:office}OLEObject'
_OMATH = '{http://schemas.openxmlformats.org/officeDocument/2006/math}oMath'
_DUOI_VPT = re.compile(r'_MathType_\d+_\d+_\d+_h\d+_\d+_\d+$', re.I)
_DUOI_BAN = re.compile(r'\s*[-–_]\s*B[ảa]n\s*(?:g[ốo]c|HS|GV|h[ọo]c\s*sinh|gi[áa]o\s*vi[êe]n)\s*$', re.I)


def _chuan(ten: str) -> str:
    return re.sub(r'\s+', '', unicodedata.normalize('NFC', ten or '')).lower()


_HS = {_chuan(k) for k in mau.KIEU_CHI_HS}
_GV = {_chuan(k) for k in mau.KIEU_CHI_GV}


def ten_kieu(d) -> dict:
    """mã kiểu → tên kiểu đã chuẩn hoá (đọc thẳng styles.xml)."""
    ra = {}
    for s in d.styles.element.iter(qn('w:style')):
        n = s.find(qn('w:name'))
        ra[s.get(qn('w:styleId'))] = _chuan(n.get(qn('w:val')) if n is not None else '')
    return ra


def kieu_cua(p, tk: dict) -> str:
    ps = p.find(qn('w:pPr') + '/' + qn('w:pStyle'))
    return tk.get(ps.get(qn('w:val')), '') if ps is not None else ''


def loai_doan(p, tk: dict) -> tuple:
    """→ ('hs' | 'gv' | None, 'kieu' | 'dau_trang' | None)."""
    k = kieu_cua(p, tk)
    if k in _HS:
        return 'hs', 'kieu'
    if k in _GV:
        return 'gv', 'kieu'
    for b in p.iter(qn('w:bookmarkStart')):
        ten = b.get(qn('w:name')) or ''
        if ten.startswith(mau.DAU_TRANG_HS):
            return 'hs', 'dau_trang'
        if ten.startswith(mau.DAU_TRANG_GV):
            return 'gv', 'dau_trang'
    return None, None


_W_T, _W_TAB, _W_R = qn('w:t'), qn('w:tab'), qn('w:r')


def chu_doan(p) -> str:
    """Chữ của một đoạn (dấu tab trong dòng → '\\t'; định nghĩa mốc tab ở thuộc tính đoạn thì không tính)."""
    ra = []
    for e in p.iter(_W_T, _W_TAB):
        if e.tag == _W_T:
            ra.append(e.text or '')
        elif e.getparent().tag == _W_R:
            ra.append('\t')
    return ''.join(ra)


_MO_CAU = re.compile(r'^\s*(?:Câu|Ví dụ|Bài)\s+\d+')
_K_TRONG_CAU = {_chuan(k) for k in (mau.K_CAU, mau.K_DE, mau.K_PHUONG_AN, mau.K_Y, mau.K_HINH, mau.K_O_DAP_AN)}
_K_SAU_CAU = {_chuan(k) for k in (mau.K_DONG_CHAM, mau.K_O_DAP_AN, mau.K_LOI_GIAI)}
_K_CUA_CAU = _K_TRONG_CAU | _K_SAU_CAU
_K_CAU = _chuan(mau.K_CAU)


def giu_lien(body, tk: dict) -> int:
    """Đặt lại "giữ liền với đoạn sau" cho từng câu — gọi sau khi dựng và sau MỖI lần tách bản.

    mau.GIU_LIEN_CAU = False (Thầy chốt 24/12/2026): KHÔNG đoạn nào của câu giữ liền — đề, phương án, dòng kẻ
    được ngắt sang trang tự do. Khi bật True: đề + hình + phương án / ý của một câu đi liền nhau; đoạn chung cuối của câu giữ liền với dòng chấm /
    ô đáp án / lời giải ĐẦU TIÊN nếu bản này còn đoạn đó; các dòng chấm và lời giải được ngắt trang tự do.
    Đoạn cuối của một câu KHÔNG BAO GIỜ giữ liền với câu sau — nếu không, cả chuỗi câu dính thành một
    khối, Word đẩy sang trang mới và để trống gần hết trang trước (đã gặp ở bản HS không dòng chấm).
    → số đoạn được sửa."""
    ps = list(body.iterchildren(_W_P))
    n = 0
    for p, q in zip(ps, ps[1:]):
        kp, kq = kieu_cua(p, tk), kieu_cua(q, tk)
        if kp not in _K_CUA_CAU:
            continue
        mo_cau = kq == _K_CAU or (kq not in _K_CUA_CAU and bool(_MO_CAU.match(chu_doan(q))))
        if mau.GIU_LIEN_CAU and kp in _K_TRONG_CAU and not mo_cau and (kq in _K_SAU_CAU or kq in _K_TRONG_CAU):
            muon = True
        else:
            muon = False
        ppr = p.find(qn('w:pPr'))
        co = ppr is not None and ppr.find(qn('w:keepNext')) is not None
        if muon != co:
            Paragraph(p, None).paragraph_format.keep_with_next = True if muon else None
            n += 1
    if ps and kieu_cua(ps[-1], tk) in _K_CUA_CAU:
        Paragraph(ps[-1], None).paragraph_format.keep_with_next = None
    return n


def _xoa_doan(body, bo: str, tk: dict) -> dict:
    """Xoá mọi đoạn loại `bo` ('hs' | 'gv'). → {'kieu': n, 'dau_trang': n}."""
    dem = {'kieu': 0, 'dau_trang': 0}
    xoa = []
    for p in body.iter(_W_P):
        loai, cach = loai_doan(p, tk)
        if loai == bo:
            xoa.append(p)
            dem[cach] += 1
    tap = set(xoa)
    # Bảng mà MỌI đoạn bên trong đều bị xoá → bỏ cả bảng
    for tbl in list(body.iter(_W_TBL)):
        ps = list(tbl.iter(_W_P))
        if ps and all(p in tap for p in ps) and tbl.getparent() is not None:
            tbl.getparent().remove(tbl)
            tap -= set(ps)
    for p in xoa:
        if p not in tap or p.getparent() is None:
            continue
        cha = p.getparent()
        ppr = p.find(qn('w:pPr'))
        giu = ppr is not None and ppr.find(qn('w:sectPr')) is not None       # mang dấu ngắt phần
        if cha.tag == _W_TC and not any(c is not p and c.tag in (_W_P, _W_TBL) for c in cha):
            giu = True                                  # ô bảng phải còn ít nhất một đoạn
        if not giu:
            cha.remove(p)
            continue
        for c in list(p):
            if c is not ppr:
                p.remove(c)
        if ppr is not None:
            ps = ppr.find(qn('w:pStyle'))
            if ps is not None:
                ppr.remove(ps)
            bd = ppr.find(qn('w:pBdr'))
            if bd is not None:
                ppr.remove(bd)
    return dem


def _to_dap_an(d, tk: dict) -> dict:
    """Bản GV: gạch chân phương án đúng, đổi □ Đ □ S thành Đúng / Sai. → số chỗ đã tô."""
    k_cau, k_pa, k_y, k_lg = (_chuan(x) for x in (mau.K_CAU, mau.K_PHUONG_AN, mau.K_Y, mau.K_LOI_GIAI))
    navy = RGBColor.from_string(mau.NAVY)
    dem = {'phuong_an': 0, 'y': 0}
    pa, y, xong = [], [], False
    for p in d.element.body.iter(_W_P):
        k = kieu_cua(p, tk)
        if k == k_cau:
            pa, y, xong = [], [], False
        elif k == k_pa:
            pa.append(p)
        elif k == k_y:
            y.append(p)
        elif k == k_lg and not xong:
            t = unicodedata.normalize('NFC', chu_doan(p)).strip()
            if not t.startswith('Đáp án:'):
                continue
            xong = True
            dau = t.split('Lời giải.')[0]
            m = re.match(r'Đáp án:\s*([A-D])\s*\.', dau)
            if m and pa:
                for q in pa:
                    for r in Paragraph(q, None).runs:
                        if r.text.strip() == m.group(1) + '.' and r.bold:
                            r.underline = True
                            r.font.color.rgb = navy
                            dem['phuong_an'] += 1
            ds = {k: ('Đúng' if v[0] == 'Đ' else 'Sai')
                  for k, v in re.findall(r'([a-d])\)\s*(Đúng|Sai|Đ|S)(?![\wÀ-ỹ])', dau)}
            if ds and y:
                for q in y:
                    nhan = unicodedata.normalize('NFC', chu_doan(q)).strip()[:1]
                    if nhan not in ds:
                        continue
                    runs = Paragraph(q, None).runs
                    i_tab = max((i for i, r in enumerate(runs) if '\t' in r.text), default=None)
                    if i_tab is None or mau.O_VUONG not in ''.join(r.text for r in runs[i_tab:]):
                        continue
                    for r in runs[i_tab + 1:]:              # bỏ các ô ☐ Đ ☐ S đứng sau dấu tab
                        r._r.getparent().remove(r._r)
                    r = runs[i_tab]
                    r.text = r.text.split('\t')[0] + '\t' + ds[nhan]
                    r.bold = True
                    r.font.size = Pt(mau.CO_THAN)
                    r.font.color.rgb = navy
                    dem['y'] += 1
    return dem


def _ten_ra(duong_goc: str, thu_muc, ten) -> tuple:
    thu_muc = thu_muc or os.path.dirname(os.path.abspath(duong_goc))
    if not ten:
        ten = os.path.splitext(os.path.basename(duong_goc))[0]
        ten = _DUOI_BAN.sub('', _DUOI_VPT.sub('', ten)).strip() or 'Tai lieu'
    return (os.path.join(thu_muc, f'{ten} - Bản HS.docx'), os.path.join(thu_muc, f'{ten} - Bản GV.docx'))


def tach_mot(duong_goc: str, duong_ra: str, ban: str, to_dap_an: bool = True) -> dict:
    """Tách MỘT bản ('hs' | 'gv') từ bản gốc. duong_ra được phép trùng duong_goc."""
    if ban not in ('hs', 'gv'):
        raise ValueError("ban phải là 'hs' hoặc 'gv'")
    d = DocxDoc(duong_goc)
    tk = ten_kieu(d)
    dem = _xoa_doan(d.element.body, 'gv' if ban == 'hs' else 'hs', tk)
    to = _to_dap_an(d, tk) if ban == 'gv' and to_dap_an else {}
    giu_lien(d.element.body, tk)
    if 'nguon=word' in (d.core_properties.keywords or ''):
        from .kho_word import don_quan_he       # công thức + hình của phần đã xoá không được nằm lại trong gói file
        don_quan_he(d)
    try:
        kw = d.core_properties.keywords or ''
        d.core_properties.keywords = (re.sub(r'\s*ban=\w+', '', kw) + f' ban={ban}').strip()
    except Exception:
        pass
    os.makedirs(os.path.dirname(os.path.abspath(duong_ra)), exist_ok=True)
    d.save(duong_ra)
    return {'duong_ra': duong_ra, 'da_xoa': dem['kieu'] + dem['dau_trang'], 'theo_kieu': dem['kieu'],
            'theo_dau_trang': dem['dau_trang'], 'to_dap_an': to}


def tach_ban(duong_goc: str, thu_muc: str = None, ten: str = None, to_dap_an: bool = True) -> dict:
    """Bản gốc (trước hay sau VPT) → Bản HS + Bản GV. Không sửa file gốc."""
    kiem = kiem_ban_goc(duong_goc)
    if kiem['cach'] == 'mat':
        raise ValueError('File này không còn dấu nào của bản gốc tài liệu (không có kiểu đoạn TL-* lẫn '
                         'dấu trang) — không tách được. ' + kiem['ket_luan'])
    hs, gv = _ten_ra(duong_goc, thu_muc, ten)
    return {'hs': hs, 'gv': gv, 'kiem': kiem,
            'hs_bc': tach_mot(duong_goc, hs, 'hs'),
            'gv_bc': tach_mot(duong_goc, gv, 'gv', to_dap_an)}


def kiem_ban_goc(duong: str) -> dict:
    """Soi một bản gốc (thường là SAU khi chạy VPT): kiểu đoạn / dấu trang còn không, tách bằng cách nào.

    'cach': 'kieu'      — mọi đoạn đánh dấu còn kiểu đoạn → tách theo kiểu đoạn (bình thường)
            'dau_trang' — có đoạn mất kiểu nhưng còn dấu trang → vẫn tách đủ nhờ dấu trang
            'thieu'     — một số đoạn mất CẢ HAI dấu → tách được phần còn dấu, phải soát tay
            'mat'       — không còn dấu nào
    """
    d = DocxDoc(duong)
    tk = ten_kieu(d)
    body = d.element.body
    dem = {('hs', 'kieu'): 0, ('hs', 'dau_trang'): 0, ('gv', 'kieu'): 0, ('gv', 'dau_trang'): 0}
    con_dt = {'hs': 0, 'gv': 0}
    kieu_tl = {}
    n_doan = 0
    for p in body.iter(_W_P):
        n_doan += 1
        loai, cach = loai_doan(p, tk)
        if loai:
            dem[(loai, cach)] += 1
        k = kieu_cua(p, tk)
        if k.startswith('tl-'):
            kieu_tl[k] = kieu_tl.get(k, 0) + 1
        for b in p.iter(qn('w:bookmarkStart')):
            ten = b.get(qn('w:name')) or ''
            if ten.startswith(mau.DAU_TRANG_HS):
                con_dt['hs'] += 1
            elif ten.startswith(mau.DAU_TRANG_GV):
                con_dt['gv'] += 1
    mong = {}
    try:
        for k, v in re.findall(r'\b(hs|gv|cau)=(\d+)', d.core_properties.keywords or ''):
            mong[k] = int(v)
    except Exception:
        pass
    co = {x: dem[(x, 'kieu')] + dem[(x, 'dau_trang')] for x in ('hs', 'gv')}
    theo_kieu = dem[('hs', 'kieu')] + dem[('gv', 'kieu')]
    theo_dt = dem[('hs', 'dau_trang')] + dem[('gv', 'dau_trang')]
    thieu = sum(max(0, mong.get(x, 0) - co[x]) for x in ('hs', 'gv'))
    if not theo_kieu and not theo_dt:
        cach, kl = 'mat', 'Không còn kiểu đoạn TL-* lẫn dấu trang.'
    elif thieu:
        cach, kl = 'thieu', (f'Thiếu {thieu} đoạn so với lúc dựng (đã bị xoá hoặc mất cả kiểu đoạn lẫn dấu '
                             'trang) — vẫn tách được phần còn lại, Thầy soát lại chỗ thiếu.')
    elif theo_dt:
        cach, kl = 'dau_trang', (f'{theo_dt} đoạn mất kiểu đoạn nhưng còn dấu trang — tách vẫn đủ nhờ dấu trang.')
    else:
        cach, kl = 'kieu', 'Kiểu đoạn còn nguyên — tách theo kiểu đoạn.'
    return {'duong': duong, 'cach': cach, 'ket_luan': kl, 'so_doan': n_doan,
            'chi_hs': co['hs'], 'chi_gv': co['gv'], 'theo_kieu': theo_kieu, 'theo_dau_trang': theo_dt,
            'dau_trang_con': con_dt, 'mong': mong, 'thieu': thieu, 'kieu_tl': kieu_tl,
            'cong_thuc_ole': sum(1 for _ in body.iter(_OLE)), 'cong_thuc_word': sum(1 for _ in body.iter(_OMATH)),
            'dau_do_la_con': sum(chu_doan(p).count('$') for p in body.iter(_W_P))}


def in_kiem(k: dict) -> str:
    dong = [f'File: {k["duong"]}',
            f'  Số đoạn: {k["so_doan"]} · đoạn chỉ-HS: {k["chi_hs"]} · đoạn chỉ-GV: {k["chi_gv"]}'
            + (f' (lúc dựng: HS {k["mong"].get("hs", "?")}, GV {k["mong"].get("gv", "?")})' if k['mong'] else ''),
            f'  Nhận ra bằng kiểu đoạn: {k["theo_kieu"]} · chỉ nhờ dấu trang: {k["theo_dau_trang"]}'
            f' · dấu trang còn: HS {k["dau_trang_con"]["hs"]}, GV {k["dau_trang_con"]["gv"]}',
            f'  Công thức MathType: {k["cong_thuc_ole"]} · công thức Word: {k["cong_thuc_word"]}'
            f' · dấu $ còn lại: {k["dau_do_la_con"]}',
            '  Kiểu đoạn TL-*: ' + (', '.join(f'{a} ×{b}' for a, b in sorted(k['kieu_tl'].items())) or '(không còn)'),
            f'  KẾT LUẬN [{k["cach"]}]: {k["ket_luan"]}']
    return '\n'.join(dong)
