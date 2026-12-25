# -*- coding: utf-8 -*-
"""ĐỔI SỐ DÒNG KẺ trên file Word ĐÃ CÓ (bản gốc hoặc Bản HS), kể cả sau khi Thầy chạy VPT — khỏi phải
dựng lại rồi chạy VPT lần nữa. Chỉ thêm / bớt đoạn TL-DongCham, không đụng đoạn nào khác.

    ds_cau(duong)                          → [{'stt', 'phan', 'nhan', 'loai', 'so_dong'}]
    doi_dong(duong, ra, theo_stt={5: 8})   đổi từng câu theo số thứ tự trong ds_cau
    doi_dong(duong, ra, theo_loai={'essay': 8, 'mcq': 0})

Số câu có thể lặp giữa các phần (mặc định in số của tài liệu gốc) nên câu được chỉ bằng SỐ THỨ TỰ (stt).
"""
import copy
import os
import re

from docx import Document as DocxDoc
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from . import mau
from .tach import _chuan, chu_doan, kieu_cua, ten_kieu

_W_P, _W_TBL = qn('w:p'), qn('w:tbl')
_K = {k: _chuan(getattr(mau, k)) for k in ('K_CAU', 'K_DE', 'K_HINH', 'K_PHUONG_AN', 'K_Y', 'K_O_DAP_AN',
                                           'K_DONG_CHAM', 'K_LOI_GIAI', 'K_TIEU_MUC', 'K_MUC_LON')}
_TRONG_DE = {_K['K_CAU'], _K['K_DE'], _K['K_HINH'], _K['K_PHUONG_AN'], _K['K_Y'], _K['K_O_DAP_AN']}
_CUOI_DE = {_K['K_PHUONG_AN'], _K['K_Y'], _K['K_O_DAP_AN']}
_NHAN = re.compile(r'^\s*((?:Câu|Ví dụ|Bài)\s+\d+(?:\.\d+)?)')
LOAI = ('mcq', 'tf', 'short', 'essay', 'vi_du')


def _cac_cau(body, tk) -> list:
    """Mỗi câu: đoạn cuối của ĐỀ (chỗ chèn dòng kẻ) + các đoạn dòng kẻ đang có."""
    ra, cau, phan = [], None, ''
    truoc = ''
    for p in body.iterchildren(_W_P, _W_TBL):
        if p.tag == _W_TBL:                     # bảng số liệu giữ nguyên từ file Word có sẵn: thuộc đề đang mở
            if cau is not None and cau['mo'] and truoc not in _CUOI_DE:
                cau['cuoi'] = p
            continue
        k = kieu_cua(p, tk)
        if k == _K['K_CAU']:
            m = _NHAN.match(chu_doan(p))
            nhan = m.group(1) if m else chu_doan(p)[:14]
            cau = {'nhan': nhan, 'phan': phan, 'cuoi': p, 'dong': [], 'kieu': set(), 'dau': p, 'mo': True}
            ra.append(cau)
        elif k in (_K['K_TIEU_MUC'], _K['K_MUC_LON']):
            phan, cau = chu_doan(p).strip()[:40], None
        elif cau is not None and k == _K['K_DONG_CHAM']:
            cau['dong'].append(p)
            cau['mo'] = False
        elif cau is not None and k == _K['K_LOI_GIAI']:
            cau['mo'] = False
        elif cau is not None and cau['mo'] and k in _TRONG_DE:
            if k == _K['K_DE'] and truoc in _CUOI_DE:
                cau['mo'] = False               # dữ liệu dùng chung của câu SAU
            else:
                cau['cuoi'] = p
                cau['kieu'].add(k)
        truoc = k
    for c in ra:
        c['loai'] = ('vi_du' if c['nhan'].startswith('Ví dụ') else 'mcq' if _K['K_PHUONG_AN'] in c['kieu'] else
                     'tf' if _K['K_Y'] in c['kieu'] else 'short' if _K['K_O_DAP_AN'] in c['kieu'] else 'essay')
    return ra


def ds_cau(duong: str) -> list:
    d = DocxDoc(duong)
    return [{'stt': i, 'phan': c['phan'], 'nhan': c['nhan'], 'loai': c['loai'], 'so_dong': len(c['dong'])}
            for i, c in enumerate(_cac_cau(d.element.body, ten_kieu(d)), 1)]


def _so_moi(body) -> tuple:
    ten = ids = 0
    for b in body.iter(qn('w:bookmarkStart')):
        m = re.match(r'_TL[HG]_(\d+)$', b.get(qn('w:name')) or '')
        ten = max(ten, int(m.group(1)) if m else 0)
        if (b.get(qn('w:id')) or '').isdigit():
            ids = max(ids, int(b.get(qn('w:id'))))
    return ten, max(ids, 9000)


def _dong_moi(d, mau_doan, ma_kieu):
    """Một đoạn dòng kẻ: chép từ dòng kẻ sẵn có của chính câu đó, không có thì dựng mới."""
    if mau_doan is not None:
        p = copy.deepcopy(mau_doan)
        for b in list(p.iter(qn('w:bookmarkStart'), qn('w:bookmarkEnd'))):
            b.getparent().remove(b)
        return p
    doan = d.add_paragraph(style=ma_kieu)
    doan.add_run('\u00a0')
    p = doan._p
    p.getparent().remove(p)
    return p


def doi_dong(duong: str, duong_ra: str, theo_stt: dict = None, theo_loai: dict = None) -> dict:
    """→ {'duong_ra', 'doi': [{'stt', 'nhan', 'cu', 'moi'}], 'tong'}. duong_ra được phép trùng duong."""
    d = DocxDoc(duong)
    tk = ten_kieu(d)
    kw = d.core_properties.keywords or ''
    if 'ban=gv' in kw:
        raise ValueError('Đây là Bản GV (không có dòng kẻ). Đổi số dòng trên bản gốc hoặc Bản HS.')
    body = d.element.body
    caus = _cac_cau(body, tk)
    if not caus:
        raise ValueError('Không thấy câu nào mang kiểu đoạn TL-Cau — file này không do bộ dàn trang tạo ra.')
    la = [k for k in (theo_loai or {}) if k not in LOAI]
    if la:
        raise ValueError(f'Loại câu lạ: {", ".join(la)} (chỉ nhận {", ".join(LOAI)})')
    ngoai = [i for i in (theo_stt or {}) if not 1 <= int(i) <= len(caus)]
    if ngoai:
        raise ValueError(f'Không có câu thứ {ngoai} (tài liệu có {len(caus)} câu / ví dụ)')
    ma_kieu = next((s for s in d.styles if _chuan(s.name) == _K['K_DONG_CHAM']), None)
    if ma_kieu is None:
        raise ValueError('File không còn kiểu đoạn TL-DongCham — không thêm được dòng kẻ.')
    so_ten, so_id = _so_moi(body)
    doi = []
    for i, c in enumerate(caus, 1):
        n = (theo_stt or {}).get(i, (theo_loai or {}).get(c['loai']))
        if n is None:
            continue
        n, cu = max(0, min(mau.SO_DONG_TOI_DA, int(n))), len(c['dong'])
        if n == cu:
            continue
        if n < cu:
            for p in c['dong'][n:]:
                p.getparent().remove(p)
        else:
            sau = c['dong'][-1] if c['dong'] else c['cuoi']
            khuon = c['dong'][-1] if c['dong'] else next(
                (x['dong'][-1] for x in caus if x['dong'] and (x['loai'] == 'vi_du') == (c['loai'] == 'vi_du')), None)
            for _ in range(n - cu):
                p = _dong_moi(d, khuon, ma_kieu)
                so_ten, so_id = so_ten + 1, so_id + 1
                bs, be = OxmlElement('w:bookmarkStart'), OxmlElement('w:bookmarkEnd')
                bs.set(qn('w:id'), str(so_id))
                bs.set(qn('w:name'), f'{mau.DAU_TRANG_HS}{so_ten:04d}')
                be.set(qn('w:id'), str(so_id))
                p.find(qn('w:pPr')).addnext(bs)
                p.append(be)
                sau.addnext(p)
                sau = p
        doi.append({'stt': i, 'nhan': c['nhan'], 'phan': c['phan'], 'cu': cu, 'moi': n})
    lech = sum(x['moi'] - x['cu'] for x in doi)
    if lech and re.search(r'\bhs=\d+', kw):       # số đoạn chỉ-HS lúc dựng — bộ soi bản gốc đối chiếu số này
        d.core_properties.keywords = re.sub(r'\bhs=(\d+)', lambda m: f'hs={int(m.group(1)) + lech}', kw)
    os.makedirs(os.path.dirname(os.path.abspath(duong_ra)), exist_ok=True)
    d.save(duong_ra)
    return {'duong_ra': duong_ra, 'doi': doi, 'tong': sum(len(c['dong']) for c in caus) + lech}
