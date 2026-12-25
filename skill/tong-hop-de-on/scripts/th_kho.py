# -*- coding: utf-8 -*-
"""Bước 2 — gộp kho/N*.json thành kho.json và KIỂM để không rơi câu, không sai số.

    python th_kho.py "<thư mục việc>"

Lỗi phải sửa: thiếu câu so với lớp chữ PDF, trùng mã, thiếu phương án / ý, thiếu file hình, sai khoá, số $ lẻ.
Cảnh báo phải đọc: con số trong đề không thấy ở lớp chữ của trang đó (dễ là chép nhầm), đề nhắc hình mà không có hình.
Câu soạn mới (kho/SM.json) chỉ được nhận khi ma-tran.json có "cho_soan_moi": true — Thầy cho phép mới đặt.
Mã thoát: 0 = kho dùng được · 1 = có lỗi.
"""
import argparse
import os
import re
import sys

import th_chung as C

KHOA = {'phan', 'so', 'trang', 'loai', 'de', 'phuong_an', 'y', 'hinh', 'hinh_phuong_an', 'nhom', 'du_lieu_chung', 'hinh_chung',
        'dap_an_nguon', 'loi_giai_nguon', 'sua', 'loi_nguon', 'ghi_chu'}
_NHAC_HINH = re.compile(r'(?:như|trong|theo|ở)\s+(?:hình|đồ thị)|hình\s+(?:vẽ|bên|dưới|trên)|đồ\s*thị\s+(?:bên|dưới|sau)|\(hình', re.I)
_MA_DAP = {'trac_nghiem': r'[A-D]', 'dung_sai': r'[ĐS?]{4}'}


def ma_cau(nguon, c) -> str:
    try:
        so = f'{int(c.get("so")):02d}'
    except (TypeError, ValueError):
        so = str(c.get('so'))
    return f'{nguon}-{c.get("phan") or "I"}-{so}'


def _so_trong(s: str) -> list:
    """Các con số ≥ 2 chữ số hoặc có phần thập phân (số 1 chữ số quá hay gặp, đối chiếu vô nghĩa)."""
    s = C.bo_latex(s)
    return [t for t in re.findall(r'\d+(?:\.\d+)?', s) if len(t) > 1]


def _ky(noi, c, loi):
    for k in ('de', 'du_lieu_chung', 'phuong_an', 'y'):
        for x in (c.get(k) if isinstance(c.get(k), list) else [c.get(k)]):
            if x is None:
                continue
            if not isinstance(x, str):
                loi.append(f'{noi}: "{k}" phải là chữ')
            elif re.search(r'[\x07\x08\x0b\x0c]|\t(?:ext|imes|an|heta|au)', x):
                loi.append(f'{noi}: LaTeX viết một dấu gạch chéo trong JSON (phải là hai)')
            elif x.count('$') % 2:
                loi.append(f'{noi}: số dấu $ lẻ ở "{k}"')


def gop(viec: str) -> tuple:
    """→ (câu[], lỗi[], cảnh báo[])."""
    loi, cb, ra, thay = [], [], [], {}
    nguon = {n['ma']: n for n in C.doc_json(os.path.join(viec, 'nguon.json'), [])}
    mt = C.doc_json(os.path.join(viec, 'ma-tran.json'), {}) or {}
    tep = sorted(t for t in (os.listdir(os.path.join(viec, 'kho')) if os.path.isdir(os.path.join(viec, 'kho')) else [])
                 if t.endswith('.json'))
    if not tep:
        return [], [f'chưa có file nào trong {os.path.join(viec, "kho")}'], []
    for t in tep:
        j = C.doc_json(os.path.join(viec, 'kho', t))
        ma = (j or {}).get('nguon') or t[:-5]
        moi = ma == C.SOAN_MOI
        if moi and mt.get('cho_soan_moi') is not True:
            loi.append('kho/SM.json: chưa được phép dùng câu soạn mới — hỏi Thầy; Thầy đồng ý thì đặt "cho_soan_moi": true trong ma-tran.json')
            continue
        if not moi and ma not in nguon:
            loi.append(f'{t}: nguồn {ma} không có trong nguon.json')
            continue
        dc = C.doc_json(os.path.join(viec, ma, 'doi-chieu.json'), {}) or {}
        chu = os.path.join(viec, ma, 'chu.txt')
        trang_chu = {}
        if os.path.isfile(chu):
            with open(chu, encoding='utf-8') as f:
                for m in re.finditer(r'===== TRANG (\d+) =====\n(.*?)(?=\n===== TRANG |\Z)', f.read(), re.S):
                    trang_chu[int(m.group(1))] = set(re.findall(r'\d+(?:\.\d+)?', C.bo_latex(m.group(2))))
        nhom = {}
        for c in (j.get('cau') or []):
            for g in ([c['nhom']] if c.get('nhom') else []):
                if c.get('du_lieu_chung') or c.get('hinh_chung'):
                    nhom.setdefault(g, c)
        for c in (j.get('cau') or []):
            i = ma_cau(ma, c)
            la = set(c) - KHOA
            if la:
                loi.append(f'{i}: khoá lạ {", ".join(sorted(la))}')
            if i in thay:
                loi.append(f'{i}: trùng mã (hai câu cùng nguồn, phần, số)')
                continue
            thay[i] = 1
            if c.get('loai') not in C.LOAI:
                loi.append(f'{i}: "loai" phải là một trong {", ".join(C.LOAI)}')
                continue
            _ky(i, c, loi)
            if not str(c.get('de') or '').strip() and not c.get('hinh'):
                loi.append(f'{i}: chưa có đề')
            n = len(c.get('phuong_an') or [])
            if c['loai'] == 'trac_nghiem' and n != 4 and not c.get('loi_nguon'):
                loi.append(f'{i}: có {n} phương án (cần 4; đề gốc thiếu thật thì ghi "loi_nguon")')
            if c['loai'] == 'dung_sai' and len(c.get('y') or []) != 4 and not c.get('loi_nguon'):
                loi.append(f'{i}: có {len(c.get("y") or [])} ý (cần 4; đề gốc thiếu thật thì ghi "loi_nguon")')
            da = c.get('dap_an_nguon')
            if da and c['loai'] in _MA_DAP and not re.fullmatch(_MA_DAP[c['loai']], str(da)):
                loi.append(f'{i}: "dap_an_nguon" sai dạng ({da!r})')
            g = nhom.get(c.get('nhom'))
            if c.get('nhom') and not g:
                loi.append(f'{i}: nhóm {c["nhom"]} không có câu nào ghi "du_lieu_chung" / "hinh_chung"')
            x = dict(c, id=i, nguon=ma)
            if g is not None:                       # trải dữ liệu chung ra mọi câu của nhóm: chọn lẻ câu nào cũng đủ đề
                x['du_lieu_chung'], x['hinh_chung'] = g.get('du_lieu_chung', ''), g.get('hinh_chung') or []
            for h in list(x.get('hinh') or []) + list(x.get('hinh_chung') or []) + [a for b in x.get('hinh_phuong_an') or [] for a in b]:
                if not os.path.isfile(os.path.join(viec, ma, 'hinh', h)):
                    loi.append(f'{i}: không thấy hình {h}')
            day = (x.get('du_lieu_chung') or '') + ' ' + str(c.get('de') or '')
            if _NHAC_HINH.search(day) and not (x.get('hinh') or x.get('hinh_chung') or any(x.get('hinh_phuong_an') or [])) \
                    and '|' not in day and not c.get('loi_nguon'):
                cb.append(f'{i}: đề nhắc tới hình mà kho không có hình')
            tr = c.get('trang')
            if not moi and not (isinstance(tr, int) and 1 <= tr <= nguon[ma].get('so_trang', 10 ** 6)):
                loi.append(f'{i}: "trang" không hợp lệ ({tr!r})')
            elif trang_chu.get(tr):
                co = trang_chu[tr] | trang_chu.get(tr + 1, set())
                la = [s for s in _so_trong(day + ' ' + ' '.join(map(str, (c.get('phuong_an') or []) + (c.get('y') or []))))
                      if s not in co and s.rstrip('0').rstrip('.') not in co]
                if la:
                    cb.append(f'{i}: số {", ".join(dict.fromkeys(la))} không thấy trong lớp chữ trang {tr} — nhìn lại ảnh trang')
            ra.append(x)
        # đối chiếu với mốc "Câu N" trong lớp chữ
        bo = {(b.get('phan'), b.get('so')): b.get('ly_do') for b in j.get('bo_qua') or []}
        co = {(c.get('phan'), c.get('so')) for c in j.get('cau') or []}
        for m in dc.get('moc') or []:
            k = (m['phan'], m['so'])
            if k in co:
                continue
            if bo.get(k):
                cb.append(f'{ma}-{k[0]}-{k[1]:02d}: bỏ qua có chủ ý — {bo[k]}')
            else:
                loi.append(f'{ma} trang {m["trang"]}: THIẾU phần {k[0]} câu {k[1]} ("{m["dau"][:45]}…"). '
                           'Chép thêm, hoặc ghi vào "bo_qua" kèm "ly_do"')
        if dc.get('trang_scan'):
            cb.append(f'{ma}: trang {dc["trang_scan"]} là bản scan, máy không đối chiếu được số câu — đếm lại trên ảnh trang')
        if not moi and not dc.get('moc') and not dc.get('trang_scan'):
            cb.append(f'{ma}: lớp chữ không có dòng "Câu N." nên không đối chiếu được số câu')
    return ra, loi, cb


def main(argv=None) -> int:
    C.utf8()
    ap = argparse.ArgumentParser(description='Gộp + kiểm kho câu')
    ap.add_argument('viec')
    a = ap.parse_args(argv)
    ds, loi, cb = gop(a.viec)
    dem = {}
    for c in ds:
        dem.setdefault(c['nguon'], {}).setdefault(c['loai'], []).append(c)
    for ma, d in dem.items():
        print(f'  {ma}: {sum(map(len, d.values()))} câu — ' + ' · '.join(f'{C.VIET_TAT[k]} {len(d[k])}' for k in C.LOAI if k in d))
    for x in cb:
        print('  [CẢNH BÁO] ' + x)
    for x in loi:
        print('  [LỖI] ' + x)
    hong = [c for c in ds if c.get('loi_nguon')]
    if hong:
        print(f'  {len(hong)} câu nguồn có lỗi (không tự chọn vào đề): ' + ', '.join(c['id'] for c in hong))
    if loi:
        print(f'→ {len(loi)} lỗi: sửa kho rồi chạy lại. Chưa ghi kho.json.')
        return 1
    C.ghi_json(os.path.join(a.viec, 'kho.json'), ds)
    print(f'→ kho.json: {len(ds)} câu.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
