# -*- coding: utf-8 -*-
"""Bước 4–5 — MA TRẬN: đếm kho theo chủ đề con × loại câu × mức độ, chọn câu vào ô, báo ô thiếu.

    python th_chon.py "<thư mục việc>" --muc        bảng mức độ đề xuất để trình Thầy (lần DỪNG thứ nhất)
    python th_chon.py "<thư mục việc>" --ghi-duyet  ghi mức Thầy VỪA DUYỆT (chỉ chạy sau khi Thầy đồng ý)
    python th_chon.py "<thư mục việc>"              chọn câu, in ma trận + ô thiếu (lần DỪNG thứ hai)

phan-loai.json — một dòng mỗi câu còn lại sau lọc trùng:
  {"N1-I-05": {"chu_de": "pt", "muc": "TH", "dang": "doi-dau-bien-do", "can_cu": "…"},
   "N1-II-01": {"chu_de": "pt", "muc": {"a": "NB", "b": "TH", "c": "NB", "d": "TH"}, …},
   "N2-III-05": {"chu_de": "dt", "muc": "VD", "quyet_dinh": "tự tách 2,5 s = T/2 + T/3 rồi chọn vị trí đi chậm nhất"}}
  Câu dùng được nhưng kém (bốn ý đều sai, dữ kiện thừa…): thêm "tranh": "lí do" — chỉ được chọn khi không còn câu khác.
  Mức VD phải có "quyet_dinh" (quyết định vật lí học sinh tự làm); VDC phải có thêm "bac_cao". Câu đúng–sai: mức từng ý.

ma-tran.json — chỉ "chu_de" là bắt buộc:
  {"ten_de": "…", "khoi": 11, "chu_de": [{"ma": "pt", "ten": "Phương trình dao động"}, …],
   "cau_truc": {"trac_nghiem": 18, "dung_sai": 4, "tra_loi_ngan": 6, "tu_luan": 0},
   "ti_le": {"NB": 4, "TH": 3, "VD": 2, "VDC": 1},
   "toi_da_moi_dang": 2,
   "o": [{"chu_de": "dt", "loai": "tra_loi_ngan", "muc": "VD", "so": 1}],      ô Thầy đặt riêng, bỏ bớt khoá = bất kì
   "ghim": ["N2-I-08"], "cam": ["N4-II-04"], "cho_soan_moi": false}
Tỉ lệ tính theo Ý: câu đúng–sai là 4 ý, câu khác là 1 ý. Câu nguồn có lỗi chỉ vào đề khi được ghim.
Máy KHÔNG lấp ô thiếu bằng câu mức khác hay câu tự nghĩ ra mà không báo.
"""
import argparse
import hashlib
import json
import os
import random
import sys
from collections import Counter, defaultdict

import th_chung as C

CAU_TRUC = {'trac_nghiem': 18, 'dung_sai': 4, 'tra_loi_ngan': 6, 'tu_luan': 0}      # đề theo cấu trúc 2025
TI_LE = {'NB': 4, 'TH': 3, 'VD': 2, 'VDC': 1}                                        # Thầy chốt 25/12/2026
TOI_DA_DANG = 2
KHOA_MT = {'ten_de', 'khoi', 'chu_de', 'cau_truc', 'ti_le', 'toi_da_moi_dang', 'o', 'ghim', 'cam', 'cho_soan_moi', 'da_duyet', 'ghi_chu'}


def bam(c: dict) -> str:
    """Băm nội dung câu: sửa đề sau khi Thầy duyệt thì mức đã duyệt hết hiệu lực."""
    x = [c.get(k) or '' for k in ('loai', 'du_lieu_chung', 'de', 'phuong_an', 'y', 'hinh', 'hinh_chung', 'hinh_phuong_an')]
    return hashlib.sha256(json.dumps(x, ensure_ascii=False).encode()).hexdigest()[:16]


def cac_muc(pl: dict) -> list:
    m = (pl or {}).get('muc')
    return [m[k] for k in sorted(m)] if isinstance(m, dict) else [m] if m else []


def kiem_phan_loai(kho: list, giu: list, pl: dict, chu_de: list) -> tuple:
    loi, cb = [], []
    ma_cd = {x['ma'] for x in chu_de}
    theo = {c['id']: c for c in kho}
    for i in pl:
        if i not in theo:
            loi.append(f'phan-loai.json: không có câu {i} trong kho')
    for i in giu:
        c, p = theo[i], pl.get(i)
        if not p:
            (cb if c.get('loi_nguon') else loi).append(f'{i}: chưa phân loại')
            continue
        if ma_cd and p.get('chu_de') not in ma_cd:
            loi.append(f'{i}: chủ đề con {p.get("chu_de")!r} không có trong ma-tran.json')
        m = p.get('muc')
        if c['loai'] == 'dung_sai':
            if not isinstance(m, dict) or sorted(m) != ['a', 'b', 'c', 'd'][:len(c.get('y') or [])]:
                loi.append(f'{i}: câu đúng–sai phải ghi mức từng ý a, b, c, d')
                continue
        elif isinstance(m, dict):
            loi.append(f'{i}: chỉ câu đúng–sai mới ghi mức theo ý')
            continue
        la = [x for x in cac_muc(p) if x not in C.MUC]
        if la or not cac_muc(p):
            loi.append(f'{i}: mức phải là NB, TH, VD hoặc VDC')
            continue
        if {'VD', 'VDC'} & set(cac_muc(p)) and not str(p.get('quyet_dinh') or '').strip():
            loi.append(f'{i}: mức VD / VDC phải ghi "quyet_dinh" — học sinh phải tự quyết điều gì về vật lí? Không có thì là TH')
        if 'VDC' in cac_muc(p) and not str(p.get('bac_cao') or '').strip():
            loi.append(f'{i}: mức VDC phải ghi "bac_cao" — chỗ nào đòi tự xây dựng / điều chỉnh mô hình hay đánh giá?')
    return loi, cb


def lam_tron(tong: int, trong_so: dict) -> dict:
    """Chia tổng theo trọng số, phần dư lớn nhất được thêm trước — tổng luôn đúng."""
    s = sum(trong_so.values())
    if not s or tong <= 0:
        return {k: 0 for k in trong_so}
    tho = {k: tong * v / s for k, v in trong_so.items()}
    ra = {k: int(v) for k, v in tho.items()}
    for k in sorted(tho, key=lambda k: (-(tho[k] - ra[k]), list(trong_so).index(k)))[:tong - sum(ra.values())]:
        ra[k] += 1
    return ra


def _khop(o: dict, cd, lo, m) -> bool:
    return o.get('chu_de') in (None, cd) and o.get('loai') in (None, lo) and o.get('muc') in (None, m)


def chon(kho: list, loc: dict, pl: dict, mt: dict) -> dict:
    theo = {c['id']: c for c in kho}
    ct = dict(CAU_TRUC, **(mt.get('cau_truc') or {}))
    ti_le = mt.get('ti_le') or TI_LE
    ti_le = {m: ti_le.get(m, 0) for m in C.MUC}
    toi_da = int(mt.get('toi_da_moi_dang') or TOI_DA_DANG)
    ghim, cam = list(mt.get('ghim') or []), set(mt.get('cam') or [])
    chu_de = [x['ma'] for x in mt['chu_de']]
    ghi = []
    for i in ghim + sorted(cam):
        if i not in theo:
            ghi.append(f'câu {i} (ghim / cấm) không có trong kho')
    ghim = [i for i in ghim if i in theo and pl.get(i)]
    ung = [i for i in loc['giu'] if i not in cam and pl.get(i) and (not theo[i].get('loi_nguon') or i in ghim)]
    ung += [i for i in ghim if i not in ung]

    # dạng = nhóm máy tìm + nhãn "dang" Claude ghi, nối lại thành một
    cha = {}

    def goc(x):
        cha.setdefault(x, x)
        while cha[x] != x:
            x = cha[x]
        return x
    for d in loc.get('dang') or []:
        for i in d['cau']:
            cha[goc('c:' + i)] = goc('m:' + d['ma'])
    for i in ung:
        if pl[i].get('dang'):
            cha[goc('c:' + i)] = goc('p:' + str(pl[i]['dang']))
    dang = {i: goc('c:' + i) for i in ung}
    ky = defaultdict(set)                       # cặp nghi trùng chưa quyết: không cùng đề
    for x in loc.get('nghi') or []:
        ky[x['a']].add(x['b'])
        ky[x['b']].add(x['a'])

    o = [dict(x) for x in mt.get('o') or []]
    tt = {}
    for i in ung:
        c, p = theo[i], pl[i]
        tt[i] = {'loai': c['loai'], 'cd': p['chu_de'], 'muc': Counter(cac_muc(p)), 'ng': c['nguon'],
                 'o': [k for k, x in enumerate(o) if any(_khop(x, p['chu_de'], c['loai'], m) for m in cac_muc(p))]}
    so_y = sum(ct[lo] * (4 if lo == 'dung_sai' else 1) for lo in C.LOAI)
    can_muc = lam_tron(so_y, ti_le)
    so_cau = sum(ct.values())
    can_cd = {k: so_cau / len(chu_de) for k in chu_de}

    def gia(ds) -> float:
        """Điểm phạt của một cách chọn, càng thấp càng tốt. Thứ tự ưu tiên: ô Thầy đặt → đúng mức → đều chủ đề →
        ít lặp dạng → đều nguồn. Câu "nên tránh", câu soạn mới bị phạt gần bằng thiếu một ý."""
        muc, cd, ng, dg, oo = Counter(), Counter(), Counter(), Counter(), Counter()
        for i in ds:
            t = tt[i]
            muc.update(t['muc'])
            cd[t['cd']] += 1
            ng[t['ng']] += 1
            dg[dang[i]] += 1
            oo.update(t['o'])
        p = 1000 * sum(max(0, int(x.get('so', 1)) - oo[k]) for k, x in enumerate(o))
        p += sum(30 * max(0, can_muc[m] - muc[m]) + 4 * max(0, can_muc[m] - muc[m]) ** 2 for m in C.MUC)
        p += 3 * sum((cd[k] - can_cd[k]) ** 2 for k in chu_de)
        p += 2 * sum(v - 1 for v in dg.values() if v > 1)
        p += 25 * sum(1 for i in ds if pl[i].get('tranh'))
        p += 20 * ng[C.SOAN_MOI]                    # câu soạn mới chỉ để lấp ô thiếu, không thay câu của nguồn
        p += 0.3 * sum(v * v for v in ng.values()) / max(1, len(ds)) * 4
        return p

    def duoc(ds, i) -> bool:
        return i not in ds and not (ky[i] & set(ds)) and sum(1 for j in ds if dang[j] == dang[i]) < toi_da

    def mot_lan(r) -> list:
        ds = []
        for i in ghim:
            if duoc(ds, i) and sum(1 for j in ds if tt[j]['loai'] == tt[i]['loai']) < ct[tt[i]['loai']]:
                ds.append(i)
        dau = len(ds)
        for lo in ('dung_sai', 'tu_luan', 'tra_loi_ngan', 'trac_nghiem'):       # loại ít lựa chọn trước
            con = [i for i in ung if tt[i]['loai'] == lo]
            r.shuffle(con)
            while sum(1 for j in ds if tt[j]['loai'] == lo) < ct[lo]:
                kn = [i for i in con if duoc(ds, i)]
                if not kn:
                    break
                ds.append(min(kn, key=lambda i: gia(ds + [i])))
        tot = gia(ds)
        while True:                                                             # đổi từng câu tới khi không tốt hơn
            hay = None
            for k in range(dau, len(ds)):
                bo = ds[:k] + ds[k + 1:]
                for i in ung:
                    if tt[i]['loai'] == tt[ds[k]]['loai'] and duoc(bo, i):
                        g = gia(bo + [i])
                        if g < tot - 1e-9:
                            tot, hay = g, (k, i)
            if not hay:
                return ds
            ds = ds[:hay[0]] + [hay[1]] + ds[hay[0] + 1:]

    ung_goc = list(ung)
    hay, tot = [], None
    for hat in range(6):                        # vài điểm xuất phát, hạt giống cố định → kết quả luôn như nhau
        ung = list(ung_goc)
        ds = mot_lan(random.Random(hat))
        g = gia(ds)
        if tot is None or g < tot - 1e-9:
            hay, tot = ds, g
    for i in ghim:
        if i not in hay:
            ghi.append(f'câu ghim {i} không vào được: đủ số câu loại đó, quá {toi_da} câu cùng dạng, hoặc nghi trùng câu đã chọn')
    return {'chon': hay, 'ung_vien': ung_goc, 'can_muc': can_muc, 'can_loai': ct, 'can_chu_de': can_cd, 'o': o,
            'toi_da_moi_dang': toi_da, 'dang': {i: dang[i] for i in hay}, 'ghi_chu': ghi, 'tt': tt}


def danh_gia(kq: dict) -> dict:
    """So cái chọn được với yêu cầu. → {'loai': [...], 'muc': [...], 'o': [...], 'thieu': [câu chữ]}."""
    tt, hay, ung = kq['tt'], kq['chon'], kq['ung_vien']
    ra = {'loai': [], 'muc': [], 'o': [], 'thieu': []}

    def dem(ds, f):
        return sum(f(tt[i]) for i in ds)
    for lo in C.LOAI:
        can, co, kho = kq['can_loai'][lo], dem(hay, lambda t: t['loai'] == lo), dem(ung, lambda t: t['loai'] == lo)
        if can or co:
            ra['loai'].append((lo, can, co, kho))
            if co < can:
                ra['thieu'].append(f'{C.TEN_LOAI[lo]}: thiếu {can - co} câu (cần {can}, kho dùng được {kho})')
    for m in C.MUC:
        can, co, kho = kq['can_muc'][m], dem(hay, lambda t: t['muc'][m]), dem(ung, lambda t: t['muc'][m])
        ra['muc'].append((m, can, co, kho))
        if co < can:
            ra['thieu'].append(f'Mức {m}: thiếu {can - co} ý (cần {can}, chọn được {co}; kho có {kho} ý {m}'
                               + (', phần còn lại bị chặn bởi số câu mỗi loại hoặc giới hạn cùng dạng)' if kho > co else ')'))
    for k, x in enumerate(kq['o']):
        can, co, kho = int(x.get('so', 1)), dem(hay, lambda t: k in t['o']), dem(ung, lambda t: k in t['o'])
        ten = ' · '.join([str(x.get('chu_de') or 'mọi chủ đề'), C.TEN_LOAI.get(x.get('loai'), 'mọi loại câu'), str(x.get('muc') or 'mọi mức')])
        ra['o'].append((ten, can, co, kho))
        if co < can:
            ra['thieu'].append(f'Ô [{ten}]: thiếu {can - co} (cần {can}, kho có {kho})')
    return ra


def lan_can(kq: dict, muc: str) -> list:
    """Câu chưa chọn ở mức kề bên — gợi ý cho Thầy khi một mức bị thiếu, máy không tự thế."""
    k = C.MUC.index(muc)
    return [i for i in kq['ung_vien'] if i not in kq['chon'] and k and kq['tt'][i]['muc'][C.MUC[k - 1]] and kq['tt'][i]['loai'] != 'dung_sai']


def bang_ma_tran(kq: dict, mt: dict) -> list:
    """Bảng chủ đề con × loại câu × mức: "chọn / kho dùng được", tính theo ý."""
    tt = kq['tt']
    loai = [lo for lo in C.LOAI if kq['can_loai'][lo]]
    o = ['| Chủ đề con | ' + ' | '.join(f'{C.VIET_TAT[lo]} · {m}' for lo in loai for m in C.MUC) + ' | Số câu |',
         '|---' * (len(loai) * 4 + 2) + '|']
    tong = Counter()
    for x in mt['chu_de']:
        h = []
        for lo in loai:
            for m in C.MUC:
                f = lambda ds: sum(tt[i]['muc'][m] for i in ds if tt[i]['loai'] == lo and tt[i]['cd'] == x['ma'])
                a, b = f(kq['chon']), f(kq['ung_vien'])
                tong[lo, m] += a
                h.append(f'**{a}**/{b}' if a else f'0/{b}' if b else '·')
        o.append(f'| {x["ten"]} | ' + ' | '.join(h) + f' | {sum(1 for i in kq["chon"] if tt[i]["cd"] == x["ma"])} |')
    o.append('| **Tổng ý đã chọn** | ' + ' | '.join(str(tong[lo, m]) for lo in loai for m in C.MUC) + f' | {len(kq["chon"])} |')
    return o


def rut(c, n=80):
    s = ' '.join((c.get('de') or '').split()).replace('|', '¦')
    return s[:n] + '…' if len(s) > n else s


def bao_cao(kq, dg, mt, theo, pl, loc) -> str:
    trung = {x['giu']: x['bo'] for x in loc.get('trung') or []}
    o = [f'# Ma trận: {mt.get("ten_de") or "bộ đề ôn"}', '', 'Mỗi ô: **số ý chọn** / số ý kho dùng được. Câu đúng–sai tính 4 ý.', '']
    o += bang_ma_tran(kq, mt)
    o += ['', '| Yêu cầu | Cần | Chọn được | Kho có | |', '|---|---|---|---|---|']
    dat = lambda a, b: 'đạt' if b >= a else f'**thiếu {a - b}**'
    o += [f'| {C.TEN_LOAI[k]} (câu) | {a} | {b} | {c} | {dat(a, b)} |' for k, a, b, c in dg['loai']]
    o += [f'| Mức {k} (ý) | {a} | {b} | {c} | {dat(a, b)} |' for k, a, b, c in dg['muc']]
    o += [f'| Ô {k} | {a} | {b} | {c} | {dat(a, b)} |' for k, a, b, c in dg['o']]
    ng = Counter(theo[i]['nguon'] for i in kq['chon'])
    o += ['', 'Theo nguồn: ' + ' · '.join(f'{k} {v} câu' for k, v in sorted(ng.items()))]
    o += ['', '## Còn thiếu' if dg['thieu'] else '## Đủ mọi ô']
    for x in dg['thieu']:
        o.append(f'- {x}')
        m = x.split(':')[0].replace('Mức ', '')
        if m in C.MUC and lan_can(kq, m):
            o.append(f'  - mức kề dưới còn: {", ".join(lan_can(kq, m)[:8])}')
    if dg['thieu']:
        o += ['', 'Thầy chọn cách xử lí: (1) để thiếu · (2) lấy thêm nguồn · (3) dùng câu mức kề · (4) cho phép soạn câu mới, có đánh dấu.']
    o += ['', '## Câu đã chọn', '', '| Câu | Loại | Mức | Chủ đề | Cũng có ở | Đề |', '|---|---|---|---|---|---|']
    for i in sap_xep(kq['chon'], theo, pl, mt):
        p = pl[i]
        m = p['muc'] if isinstance(p['muc'], str) else ' '.join(f'{k}:{v}' for k, v in sorted(p['muc'].items()))
        o.append(f'| {i} | {C.VIET_TAT[theo[i]["loai"]]} | {m} | {p["chu_de"]} | {", ".join(trung.get(i, [])) or "—"} | {rut(theo[i])} |')
    tr = [(i, pl[i]['tranh']) for i in kq['ung_vien'] if pl[i].get('tranh')]
    if tr:
        o += ['', 'Câu nên tránh: ' + '; '.join(f'{i} ({ly}{", vẫn phải dùng" if i in kq["chon"] else ""})' for i, ly in tr)]
    hong = [c for c in theo.values() if c.get('loi_nguon')]
    if hong:
        o += ['', '## Câu nguồn có lỗi, không tự chọn', ''] + [f'- {c["id"]}: {c["loi_nguon"]}' for c in hong]
    o += [f'\n! {x}' for x in kq['ghi_chu']]
    return '\n'.join(o) + '\n'


def sap_xep(ds, theo, pl, mt) -> list:
    """Thứ tự in: theo loại câu, trong mỗi loại NB → VDC, cùng mức theo chủ đề con; câu cùng nhóm đứng liền nhau."""
    cd = [x['ma'] for x in mt['chu_de']]

    def khoa(i):
        m = [C.MUC.index(x) for x in cac_muc(pl[i])]
        return (C.LOAI.index(theo[i]['loai']), sum(m) / len(m), max(m), cd.index(pl[i]['chu_de']) if pl[i]['chu_de'] in cd else 99, i)
    ds = sorted(ds, key=khoa)
    ra = []
    for i in ds:
        if i in ra:
            continue
        ra.append(i)
        g = theo[i].get('nhom')
        if g:
            ra += sorted((j for j in ds if j not in ra and theo[j].get('nhom') == g and theo[j]['nguon'] == theo[i]['nguon']
                          and theo[j]['loai'] == theo[i]['loai']), key=lambda j: theo[j]['so'])
    return ra


def bang_muc(giu, theo, pl, mt) -> str:
    ten = {x['ma']: x['ten'] for x in mt.get('chu_de') or []}
    o = ['# Mức độ ĐỀ XUẤT — chờ Thầy duyệt', '']
    dem = Counter()
    for ma in list(ten) + sorted({p.get('chu_de') for p in pl.values()} - set(ten)):
        ds = [i for i in giu if pl.get(i) and pl[i].get('chu_de') == ma]
        if not ds:
            continue
        o += [f'**{ten.get(ma, ma)}**', '', '| Câu | Loại | Mức | Đề | Căn cứ (VD, VDC) |', '|---|---|---|---|---|']
        for i in sorted(ds, key=lambda i: (C.LOAI.index(theo[i]['loai']), i)):
            p = pl[i]
            dem.update(cac_muc(p))
            m = p['muc'] if isinstance(p['muc'], str) else ' '.join(f'{k}:{v}' for k, v in sorted(p['muc'].items()))
            cc = '; '.join(x for x in (p.get('quyet_dinh'), p.get('bac_cao')) if x) or p.get('can_cu') or ''
            o.append(f'| {i} | {C.VIET_TAT[theo[i]["loai"]]} | {m} | {rut(theo[i], 70)} | {cc} |')
        o.append('')
    o.append('Tổng theo ý: ' + ' · '.join(f'{m} {dem[m]}' for m in C.MUC))
    return '\n'.join(o) + '\n'


def nap(viec):
    d = lambda t, m=None: C.doc_json(os.path.join(viec, t), m)
    kho, loc_, pl, mt = d('kho.json'), d('loc.json'), d('phan-loai.json', {}), d('ma-tran.json', {})
    if not kho or not loc_:
        raise SystemExit('Chưa có kho.json / loc.json — chạy th_kho.py rồi th_loc.py')
    if not mt.get('chu_de'):
        raise SystemExit('ma-tran.json phải có "chu_de": [{"ma": "…", "ten": "…"}, …]')
    la = set(mt) - KHOA_MT
    if la:
        raise SystemExit('ma-tran.json có khoá lạ: ' + ', '.join(sorted(la)))
    return kho, loc_, pl, mt


def main(argv=None) -> int:
    C.utf8()
    ap = argparse.ArgumentParser(description='Ma trận + chọn câu')
    ap.add_argument('viec')
    ap.add_argument('--muc', action='store_true')
    ap.add_argument('--ghi-duyet', action='store_true')
    a = ap.parse_args(argv)
    kho, loc_, pl, mt = nap(a.viec)
    theo = {c['id']: c for c in kho}
    loi, cb = kiem_phan_loai(kho, loc_['giu'], pl, mt['chu_de'])
    for x in cb:
        print('  [CẢNH BÁO] ' + x)
    for x in loi:
        print('  [LỖI] ' + x)
    if loi:
        print(f'→ {len(loi)} lỗi: sửa phan-loai.json rồi chạy lại.')
        return 1
    if a.muc:
        bc = bang_muc(loc_['giu'], theo, pl, mt)
        C.ghi_chu(os.path.join(a.viec, 'muc-do.md'), bc)
        print(bc)
        return 0
    if a.ghi_duyet:
        C.ghi_json(os.path.join(a.viec, 'duyet.json'), {i: {'muc': pl[i]['muc'], 'bam': bam(theo[i])} for i in loc_['giu'] if pl.get(i)})
        print('Đã ghi duyet.json. Chỉ mức khớp cả nội dung câu mới được in; sửa đề hay sửa mức sau đó thì phải duyệt lại.')
        return 0
    kq = chon(kho, loc_, pl, mt)
    dg = danh_gia(kq)
    bc = bao_cao(kq, dg, mt, theo, pl, loc_)
    C.ghi_chu(os.path.join(a.viec, 'ma-tran.md'), bc)
    C.ghi_json(os.path.join(a.viec, 'chon.json'), {'cau': sap_xep(kq['chon'], theo, pl, mt), 'thieu': dg['thieu']})
    print(bc)
    return 0


if __name__ == '__main__':
    sys.exit(main())
