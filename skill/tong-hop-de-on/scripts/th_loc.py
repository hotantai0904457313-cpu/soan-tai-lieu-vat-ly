# -*- coding: utf-8 -*-
"""Bước 3 — LỌC TRÙNG giữa các nguồn (kho.json → loc.json + loc.md). Kết quả tất định, không gọi AI.

    python th_loc.py "<thư mục việc>"

Ba kết luận, xét từng cặp câu:
  trùng hẳn   cùng loại câu, lời đề chỉ khác từ vô hại, số liệu và phương án như nhau, hình như nhau → giữ một câu,
              ghi đủ các nguồn của câu đó
  cùng dạng   lời đề như nhau, chỉ khác số liệu (hoặc khác hình) → giữ cả, gom một "dạng"; bước chọn lấy tối đa
              vài câu mỗi dạng
  nghi ngờ    giống nhiều nhưng máy không đủ căn cứ → GIỮ CẢ HAI, liệt kê để Thầy quyết; bước chọn không bao giờ
              đưa cả hai vào cùng một đề
Khác một từ có nghĩa ("chu kì" ↔ "tần số", "vận tốc" ↔ "gia tốc", "đúng" ↔ "sai") thì không bao giờ là trùng hẳn,
dù mở đầu giống nhau bao nhiêu.

Thầy quyết ghi vào quyet-dinh.json (chạy lại script là áp dụng):
  {"cap": {"N1-I-06|N4-I-18": "trung", "N2-I-01|N1-I-07": "khac", "N1-III-05|N3-III-03": "cung_dang"},
   "giu": ["N4-I-12"],                                   giữ đúng bản này trong nhóm trùng
   "nghi_them": [["N2-I-02", "N4-I-08", "cùng hỏi định nghĩa chu kì"]]}     cặp Claude thấy trùng ý mà máy không thấy
"""
import argparse
import os
import sys
from itertools import combinations

import th_chung as C

HINH_NHU_NHAU, HINH_NGHI = 0.90, 0.50       # tương quan nét vẽ; đo thật: cùng đồ thị khác bản quét 0,59, khác đồ thị ≤ 0,35
CS_NGHI = 0.72                              # độ chung từ có nghĩa để nêu nghi ngờ


def _tap(s: str) -> set:
    return {t for t in s.split() if t not in C.VO_HAI}


def _so_muc(A: dict, B: dict) -> tuple:
    """So phương án / ý, không kể thứ tự → (số mục như nhau, 'nhu' | 'lech')."""
    a, b = list(A['muc']), list(B['muc'])
    if not a and not b:
        return 0, 'nhu'
    con_b = list(b)
    con_a = []
    for x in a:
        if x in con_b:
            con_b.remove(x)
        else:
            con_a.append(x)
    n = len(a) - len(con_a)
    if len(a) != len(b):
        return n, 'lech'
    if not con_a:
        return n, 'nhu'
    if len(con_a) == 1 and n >= 3:                      # một mục lệch vài chữ ("đường cong…" / "hình cong…")
        p, q = _tap(con_a[0]), _tap(con_b[0])
        if p and q and len(p & q) / len(p | q) >= 0.5 and not any(C.la_so(t) for t in p ^ q):
            return n, 'nhu'
    return n, 'lech'


def _hoi_khac(A: dict, B: dict) -> bool:
    a, b = A['thu_tu'], B['thu_tu']
    return bool(a and b) and (a[-2:] != b[-2:] or C.giong_chuoi(a, b) < 0.55)


def _y_giong(A: dict, B: dict) -> int:
    """Số ý cùng khuôn (bỏ con số) giữa hai câu đúng–sai."""
    n, con = 0, [{t for t in _tap(y) if not C.la_so(t)} for y in B['muc']]
    for x in A['muc']:
        p = {t for t in _tap(x) if not C.la_so(t)}
        k = next((i for i, q in enumerate(con) if p and q and len(p & q) / len(p | q) >= 0.7), None)
        if k is not None:
            con.pop(k)
            n += 1
    return n


def so_cap(A: dict, B: dict, hinh: float = None) -> tuple:
    """Hai vân tay → (kết luận, lí do). hinh: None = cả hai không hình; -1 = chỉ một bên có hình; 0…1 = độ giống.
    Kết luận: 'trung' | 'dang' | 'nghi' | ''."""
    da, db = C.lech(A['nghia'], B['nghia'])
    khac_tu = bool(da or db)
    so_nhu = A['so'] == B['so']
    cs = C._jac(A['rieng'], B['rieng'])
    n_muc, muc = _so_muc(A, B)
    if not khac_tu and _hoi_khac(A, B):             # cùng bộ từ nhưng hỏi ngược ("biết biên độ, tìm tốc độ" / "biết tốc độ, tìm biên độ")
        khac_tu = True
        da, db = A['thu_tu'][-2:], B['thu_tu'][-2:]
        ta = f'cùng các đại lượng nhưng hỏi khác nhau: … {C.de_doc(da)} ↔ … {C.de_doc(db)}'
    else:
        ta = f'khác từ: {C.de_doc(da) or "—"} ↔ {C.de_doc(db) or "—"}' if khac_tu else ''
    cung_hinh = hinh is not None and hinh >= HINH_NGHI

    if A['loai'] == B['loai'] == 'dung_sai' and muc != 'nhu':
        # Đúng–sai: nội dung nằm ở các ý, lời dẫn giống nhau chưa nói lên gì
        k = _y_giong(A, B)
        if cung_hinh and k:
            return 'nghi', f'dùng cùng một hình (giống {hinh:.0%}), {k} ý tương tự'
        if so_nhu and not khac_tu and A['so']:
            return 'nghi', f'cùng dữ kiện, {k} ý tương tự'
        if k >= 2 and cs >= 0.5:
            return 'dang', f'{k} ý cùng khuôn, khác số liệu'
        return '', ''
    if A['loai'] == B['loai'] and not khac_tu:
        if so_nhu:
            if muc == 'nhu':
                if hinh is None or hinh >= HINH_NHU_NHAU:
                    return 'trung', 'cùng đề, cùng số liệu' + (', cùng phương án' if A['muc'] else '') + (', cùng hình' if hinh else '')
                return 'nghi', 'lời đề như nhau nhưng ' + ('chỉ một bên có hình' if hinh < 0 else 'hình khác nhau')
            if not A['rieng']:                          # lời dẫn chung chung ("Phát biểu nào sau đây đúng?")
                return ('nghi', f'lời dẫn chung chung, có {n_muc} phương án như nhau') if n_muc else ('', '')
            if hinh is not None and 0 <= hinh < HINH_NGHI:
                return 'dang', 'cùng kiểu câu, khác hình'
            return 'nghi', f'cùng câu hỏi, phương án khác nhau (chung {n_muc})'
        if A['rieng']:
            return 'dang', 'chỉ khác số liệu'
        return '', ''
    if cung_hinh:
        return 'nghi', f'dùng cùng một hình (giống {hinh:.0%}); {ta or "khác loại câu"}'
    if A['loai'] != B['loai']:
        if A['rieng'] and cs >= CS_NGHI and (so_nhu or not (A['so'] and B['so'])):
            return 'nghi', f'cùng nội dung, khác loại câu ({C.VIET_TAT[A["loai"]]} / {C.VIET_TAT[B["loai"]]})'
        if A['rieng'] and not khac_tu and (hinh is None or hinh < 0):
            return 'dang', 'chỉ khác số liệu, khác loại câu'
        return '', ''
    if len(A['muc']) >= 3 and muc == 'nhu' and cs >= 0.2:
        return 'nghi', f'phương án như nhau; {ta}'
    if cs >= CS_NGHI and A['rieng'] and B['rieng']:
        return 'nghi', ('cùng số liệu, ' if so_nhu and A['so'] else '') + ta
    return '', ''


def _goc(cha, x):
    while cha[x] != x:
        cha[x] = cha[cha[x]]
        x = cha[x]
    return x


def _diem_ban(c, viec) -> tuple:
    """Bản nào đáng giữ hơn trong nhóm trùng: không lỗi → có đáp án nguồn → ít phải sửa → hình nét hơn."""
    diem = 0
    for h in c.get('hinh') or []:
        try:
            from PIL import Image
            with Image.open(os.path.join(viec, c['nguon'], 'hinh', h)) as im:
                diem += im.width * im.height
        except Exception:
            pass
    return (not c.get('loi_nguon'), bool(c.get('dap_an_nguon')), -len(c.get('sua') or []), diem)


def loc(kho: list, viec: str, qd: dict) -> dict:
    ids = [c['id'] for c in kho]
    theo = {c['id']: c for c in kho}
    pb = C.tu_pho_bien(kho)
    vt = {c['id']: C.van_tay(c, pb) for c in kho}
    bo_hinh = {}

    def do_hinh(a, b):
        ha, hb = vt[a]['hinh'], vt[b]['hinh']
        if not ha and not hb:
            return None
        if not ha or not hb:
            return -1.0
        if len(ha) != len(hb):
            return 0.0
        d = []
        for x, y in zip(ha, hb):
            k = (theo[a]['nguon'], x, theo[b]['nguon'], y)
            if k not in bo_hinh:
                bo_hinh[k] = C.giong_hinh(os.path.join(viec, k[0], 'hinh', x), os.path.join(viec, k[2], 'hinh', y))
            d.append(bo_hinh[k])
        return min(d)

    canh = {}
    for a, b in combinations(ids, 2):
        kl, ly = so_cap(vt[a], vt[b], do_hinh(a, b))
        if theo[a].get('nhom') and theo[a]['nguon'] == theo[b]['nguon'] and theo[a]['nhom'] == theo[b].get('nhom'):
            kl = ''                                     # hai câu của cùng một nhóm câu ghép: dữ liệu chung nên giống nhau
        if kl:
            canh[(a, b)] = (kl, ly, 'máy')
    loi = []
    for x in qd.get('nghi_them') or []:
        a, b, ly = (list(x) + [''])[:3]
        if a not in theo or b not in theo:
            loi.append(f'nghi_them: không có câu {a if a not in theo else b}')
        else:
            canh.setdefault((a, b) if ids.index(a) < ids.index(b) else (b, a), ('nghi', ly or 'Claude thấy trùng ý', 'Claude'))
    for k, v in (qd.get('cap') or {}).items():
        a, _, b = (t.strip() for t in k.partition('|'))
        if a not in theo or b not in theo or v not in ('trung', 'khac', 'cung_dang'):
            loi.append(f'quyết định "{k}": "{v}" không hợp lệ (câu phải có trong kho; giá trị trung | khac | cung_dang)')
            continue
        k2 = (a, b) if ids.index(a) < ids.index(b) else (b, a)
        canh.pop(k2, None)
        if v != 'khac':
            canh[k2] = ({'trung': 'trung', 'cung_dang': 'dang'}[v], 'Thầy quyết', 'Thầy')

    cha = {i: i for i in ids}
    for (a, b), (kl, _, _) in canh.items():
        if kl == 'trung':
            cha[_goc(cha, b)] = _goc(cha, a)
    nhom = {}
    for i in ids:
        nhom.setdefault(_goc(cha, i), []).append(i)
    ep = set(qd.get('giu') or [])
    dai, trung, mau_thuan = {}, [], []
    for ds in nhom.values():
        g = next((i for i in ds if i in ep), None) or max(ds, key=lambda i: (_diem_ban(theo[i], viec), -ids.index(i)))
        for i in ds:
            dai[i] = g
        if len(ds) > 1:
            trung.append({'giu': g, 'bo': [i for i in ds if i != g],
                          'ly_do': '; '.join(dict.fromkeys(v[1] for k, v in canh.items() if v[0] == 'trung' and k[0] in ds and k[1] in ds))})
            da = {}
            for i in ds:
                d, c = theo[i].get('dap_an_nguon'), theo[i]
                if d:
                    da[i] = vt[i]['muc']['ABCD'.index(d)] if c['loai'] == 'trac_nghiem' and len(vt[i]['muc']) == 4 else str(d)
            if len(set(da.values())) > 1:
                mau_thuan.append({'cau': da})

    ch2 = {i: i for i in ids}
    for (a, b), (kl, _, _) in canh.items():
        if kl == 'dang' and dai[a] != dai[b]:
            ch2[_goc(ch2, dai[b])] = _goc(ch2, dai[a])
    dang = {}
    for i in ids:
        if dai[i] == i:
            dang.setdefault(_goc(ch2, i), []).append(i)
    dang = [{'ma': f'D{n}', 'cau': ds, 'ly_do': '; '.join(dict.fromkeys(
        v[1] for k, v in canh.items() if v[0] == 'dang' and dai[k[0]] in ds and dai[k[1]] in ds))}
        for n, ds in enumerate((d for d in dang.values() if len(d) > 1), 1)]
    cung = {i: d['ma'] for d in dang for i in d['cau']}
    nghi, seen = [], set()
    for (a, b), (kl, ly, ai) in canh.items():
        x, y = dai[a], dai[b]
        if kl != 'nghi' or x == y or (x, y) in seen or (y, x) in seen:
            continue
        seen.add((x, y))
        nghi.append({'a': x, 'b': y, 'ly_do': ly, 'boi': ai, **({'cung_dang': cung[x]} if cung.get(x) and cung.get(x) == cung.get(y) else {})})
    return {'giu': [i for i in ids if dai[i] == i], 'trung': trung, 'dang': dang, 'nghi': nghi, 'mau_thuan_dap_an': mau_thuan,
            'loi': loi, 'pho_bien': sorted(pb)}


def rut(c, n=95) -> str:
    s = ' '.join(((c.get('de') or '')).split())
    return (s[:n] + '…') if len(s) > n else s


def bao_cao(kq: dict, kho: list) -> str:
    t = {c['id']: c for c in kho}
    o = [f'# Lọc trùng: {len(kho)} câu → còn {len(kq["giu"])} câu khác nhau', '']
    o += [f'## 1. Trùng hẳn — đã gộp ({sum(len(x["bo"]) for x in kq["trung"])} câu bỏ)', '']
    if kq['trung']:
        o += ['| Giữ | Bỏ | Vì sao | Đề |', '|---|---|---|---|']
        o += [f'| {x["giu"]} | {", ".join(x["bo"])} | {x["ly_do"]} | {rut(t[x["giu"]]).replace("|", "¦")} |' for x in kq['trung']]
    for m in kq['mau_thuan_dap_an']:
        o.append(f'\n**Các nguồn cho đáp án khác nhau:** ' + ' · '.join(f'{k}: {v}' for k, v in m['cau'].items()))
    o += ['', f'## 2. Cùng dạng, khác số liệu / khác hình ({len(kq["dang"])} dạng)', '']
    if kq['dang']:
        o += ['| Dạng | Câu | Vì sao | Đề của câu đầu |', '|---|---|---|---|']
        o += [f'| {x["ma"]} | {", ".join(x["cau"])} | {x["ly_do"]} | {rut(t[x["cau"][0]]).replace("|", "¦")} |' for x in kq['dang']]
    o += ['', f'## 3. Nghi trùng — chờ Thầy quyết ({len(kq["nghi"])} cặp)', '',
          'Chưa quyết thì cả hai vẫn nằm trong kho, nhưng không bao giờ vào cùng một đề.', '']
    for k, x in enumerate(kq['nghi'], 1):
        o += [f'{k}. **{x["a"]}** ↔ **{x["b"]}** — {x["ly_do"]}' + (' *(Claude nêu)*' if x['boi'] == 'Claude' else ''),
              f'   - {x["a"]}: {rut(t[x["a"]], 150)}', f'   - {x["b"]}: {rut(t[x["b"]], 150)}']
    return '\n'.join(o) + '\n'


def main(argv=None) -> int:
    C.utf8()
    ap = argparse.ArgumentParser(description='Lọc trùng')
    ap.add_argument('viec')
    a = ap.parse_args(argv)
    kho = C.doc_json(os.path.join(a.viec, 'kho.json'))
    if not kho:
        print('Chưa có kho.json — chạy th_kho.py trước')
        return 2
    kq = loc(kho, a.viec, C.doc_json(os.path.join(a.viec, 'quyet-dinh.json'), {}) or {})
    C.ghi_json(os.path.join(a.viec, 'loc.json'), kq)
    bc = bao_cao(kq, kho)
    C.ghi_chu(os.path.join(a.viec, 'loc.md'), bc)
    print(bc)
    for x in kq['loi']:
        print('[LỖI] ' + x)
    return 1 if kq['loi'] else 0


if __name__ == '__main__':
    sys.exit(main())
