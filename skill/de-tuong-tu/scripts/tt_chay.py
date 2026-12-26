# -*- coding: utf-8 -*-
"""Đề gốc → đề tương tự, đổi số liệu (và đổi bối cảnh, soạn câu lí thuyết nếu Thầy muốn).

    python tt_chay.py de-goc.json -o "<thư mục việc>" [--de 2] [--ly-thuyet] [--boi-canh] [--mau-ds tron|goc]
        chạy tới chỗ cần Claude trả lời thì ghi phiếu ở hoi/ rồi dừng (mã thoát 3); trả lời xong chạy lại đúng lệnh ấy
    --giu 1.3,2.1     giữ nguyên các câu này (phần.câu)       --khac 1.2     lấy bộ số kế tiếp cho câu này (dùng nhiều lần được)
    --lap             lập đề mới: de-2.json, sau khi Thầy đã xem so-sanh-2.md (số 2 là số ở --de)

Mọi quy tắc (khuôn, chọn số, tính đáp án, vẽ hình, đối chiếu lần giải lại) nằm trong bộ máy core/ của app. Mã thoát: 0 xong · 3 còn phiếu chờ trả lời · 2 sai cách gọi.
"""
import argparse
import json
import os
import re
import sys

import tt_chung as C


def _sach(s) -> str:
    return re.sub(r'⟦|⟧', '', re.sub(r'\\htmlClass\{so-doi\}\{((?:[^{}]|\{[^{}]*\})*)\}', r'\1', s or ''))


def _in_cau(c, chu, hinh=True) -> list:
    if c.get('type') == 'nhom':
        return [_sach(chu(c)[0]), *(d for i, x in enumerate(c['nhom'], 1) for d in [f'*Câu {i} của nhóm*', *_in_cau(x, chu, hinh)])]
    t, pa = chu(c)
    return [_sach(t), *(_sach(x) for x in pa), *(f'![hình](images/{h["filename"]})' for h in (c.get('images') or [] if hinh else []))]


def main(argv=None) -> int:
    C.utf8()
    ap = argparse.ArgumentParser(description='Đề gốc → đề tương tự')
    ap.add_argument('de')
    ap.add_argument('-o', '--viec', required=True)
    ap.add_argument('--de', dest='de_so', type=int, default=2)
    ap.add_argument('--ly-thuyet', action='store_true')
    ap.add_argument('--boi-canh', action='store_true')
    ap.add_argument('--mau-ds', choices=('tron', 'goc'), default='tron')
    ap.add_argument('--giu', default='')
    ap.add_argument('--khac', action='append', default=[])
    ap.add_argument('--lap', action='store_true')
    a = ap.parse_args(argv)
    viec = os.path.abspath(a.viec)
    os.makedirs(viec, exist_ok=True)
    C.nap(viec)
    from core import boi_canh as BC, de_tuong_tu as DT, rut_khuon as RK
    doc, duong = C.mo_de(a.de, viec), C.DuongFile(viec)
    muc = DT.cac_muc(doc, a.ly_thuyet)
    DT.rai_chu(doc, a.de_so, muc)
    giu = {x.strip() for x in a.giu.split(',') if x.strip()}
    khac = [x.strip() for y in a.khac for x in y.split(',') if x.strip()]
    la = sorted({*giu, *khac} - {u['uid'] for u in muc})
    if la:
        raise SystemExit(f'Không có câu mã {", ".join(la)}. Các mã: ' + ', '.join(u['uid'] for u in muc))
    so_bo = os.path.join(viec, 'da-bo.json')                      # bộ số Thầy đã chê: Đề 3, Đề 4 cũng không đưa ra nữa
    bo = json.load(open(so_bo, encoding='utf-8')) if os.path.isfile(so_bo) else {}
    ket, can = {}, []
    for u in muc:
        if u['uid'] in giu or not u['goc']:
            ket[u['uid']] = ('giữ', 'Thầy chọn giữ' if u['uid'] in giu else u['vi'].replace('Thầy bấm ghép nhóm thì đổi được', 'thêm cùng một mã "nhom" cho các câu ấy trong JSON đề gốc rồi chạy lại thì đổi được'), None)
            continue
        try:
            ev = list(BC.rut(doc, u['uid'], route=duong, goc=u['goc'], boi_canh=a.boi_canh))[-1]
            if ev['trang_thai'] != 'dat':
                ket[u['uid']] = ('giữ' if ev['trang_thai'] == 'giu_nguyen' else 'hỏng', '; '.join((ev['loi'] or ev['nhac'])[:3]), None)
                continue
            u['bam'] = ev['bam']
            x, het = DT.cau_moi(ev['bam'], a.de_so, a.mau_ds, u['lan'], u.get('chu', '')), ''
            if not x:
                raise RK.T.LoiKhuon('khuôn không lắp được câu nào')
            che = {h for h, de in bo.get(ev['bam'], {}).items() if de != a.de_so}      # chê ở đề khác thì bỏ hẳn; chê ở đề này thì theo số lần --khac
            for _ in range(khac.count(u['uid']) + (x['cau']['nguon_goc']['hat_giong'] in che)):
                che.add(x['cau']['nguon_goc']['hat_giong'])
                bo.setdefault(ev['bam'], {}).setdefault(x['cau']['nguon_goc']['hat_giong'], a.de_so)
                y = next((y for y in (DT.cau_moi(ev['bam'], a.de_so, a.mau_ds, b) for b in range(40)) if y['cau']['nguon_goc']['hat_giong'] not in che), None)
                if not y:
                    het = 'đã đi hết các bộ số hợp lí'
                    break
                x = y
            x['nhac'] = het or x['nhac']
            ket[u['uid']] = ('đổi', '; '.join(y for y in (x['nhac'], *(ev.get('can_doc') or []), ev.get('vi_bc') and not u['goc'].get('dinh_tinh') and f'chưa đổi bối cảnh: {ev["vi_bc"]}') if y), x)
            if (x['cau']['kiem'] or {}).get('kq') in (None, 'chua'):
                can.append((u, x['cau']))
        except C.ChuaTraLoi:
            ket[u['uid']] = ('chờ', 'chờ câu trả lời', None)
        except RK.T.LoiKhuon as e:
            ket[u['uid']] = ('hỏng', str(e), None)
    if not duong.cho:                                             # đủ câu mới rồi mới giải lại, nhóm theo thứ tự đề để phiếu không đổi giữa các lần chạy
        for i in range(0, len(can), DT.GOM):
            nua = can[i:i + DT.GOM]
            ks = [RK.mo(RK_db(u['bam'])['khuon']) for u, _ in nua]
            try:
                kq = RK.giai_lai([RK.muc_cua(k, c['nguon_goc']) for k, (_, c) in zip(ks, nua)], duong)
            except C.ChuaTraLoi:
                continue
            for k, (u, c), x in zip(ks, nua, kq):
                RK.ghi_kiem(u['bam'], {str(c['nguon_goc']['hat_giong']): {**x, 'khuon': k.bam, 'bo_so': c['nguon_goc']['bo_so']}})
                c['kiem'] = {y: x[y] for y in ('kq', 'chu', 'model')}
    for u in muc:
        tt, li, x = ket[u['uid']]
        k = (x['cau']['kiem'] or {}) if x else {}
        print(f'{u["uid"]:>6}  {u["ten"]:<14} {tt:<5} ' + (f'bộ {x["cau"]["nguon_goc"]["hat_giong"]} · ' + {'khop': 'giải lại khớp', 'nghi_van': 'khớp, cần xem: ' + str(k.get('chu')), 'lech': 'LỆCH: ' + str(k.get('chu'))}.get(k.get('kq'), 'chưa giải lại') if x else '') + (f' · {li}' if li else ''))
    with open(so_bo, 'w', encoding='utf-8') as f:
        json.dump(bo, f, ensure_ascii=False)
    if duong.cho:
        print(f'\nCÒN {len(duong.cho)} PHIẾU CHỜ TRẢ LỜI trong {os.path.join(viec, "hoi")}:')
        for t in duong.cho:
            print(f'  hoi/{t}.md  →  tra-loi/{t}.json')
        print('Phiếu "viet": Claude tự viết. Phiếu "soi", "giai": giao cho một người khác (tác nhân phụ) chỉ được đọc đúng phiếu ấy.')
        return 3
    ss = os.path.join(viec, f'so-sanh-{a.de_so}.md')
    ghi_so_sanh(ss, muc, ket, a.de_so)
    print(f'\nĐã ghi {ss}')
    if not a.lap:
        print('Trình Thầy file ấy. Thầy đồng ý thì chạy lại lệnh này thêm --lap.')
        return 0
    chon = {u['uid']: {'bam': u['bam'], 'hat_giong': ket[u['uid']][2]['cau']['nguon_goc']['hat_giong'], 'khuon': ket[u['uid']][2]['cau']['nguon_goc']['khuon']}
            for u in muc if ket[u['uid']][2] and (ket[u['uid']][2]['cau']['kiem'] or {}).get('kq') in ('khop', 'nghi_van')}
    ra = DT.lap_de(doc, chon, {u: v[1] or 'giữ câu gốc' for u, v in ket.items() if u not in chon}, a.de_so)
    DT.ghi_dung(ra)
    ten = f'de-{a.de_so}.json'
    with open(os.path.join(viec, ten), 'w', encoding='utf-8') as f:
        json.dump(ra['document'], f, ensure_ascii=False, indent=1)
    print(f'Đã lập "{ra["document"]["title"]}": đổi {ra["doi"]} câu, giữ nguyên {ra["giu_nguyen"]} câu ({ra["thieu_giai"]} câu trong số đó chưa có lời giải) → {os.path.join(viec, ten)}')
    for x in [*('Trả về câu gốc: ' + y for y in ra['bo']), *('Hai câu có mệnh đề gần trùng: ' + y for y in ra.get('nhac') or [])]:
        print('  ' + x)
    return 0


def RK_db(bam):
    from core import db
    return db.get_khuon(bam)


def ghi_so_sanh(duong, muc, ket, de_so):
    dong = [f'# So sánh câu gốc và câu mới (Đề {de_so})', '']
    for u in muc:
        tt, li, x = ket[u['uid']]
        dong += [f'## {u["ten"]} (mã {u["uid"]}): {tt}' + (f', {li}' if li else ''), '']
        if not x:
            continue
        c, k = x['cau'], x['cau']['kiem'] or {}
        goc = u['goc']
        pa = {id(y): g for y, g in zip([c, *(c.get('nhom') or [])], [goc, *(goc.get('nhom') or [])])}
        dong += ['**Câu gốc**', '', *_in_cau(c, lambda y: (y['to_goc']['text'], [*y['to_goc']['sub_items'], *pa[id(y)]['options']]) if 'to_goc' in y else (y['to_chung_goc'], []), False), '',
                 'Đáp án câu gốc: ' + '; '.join(g['correct_answer'] or g.get('tham_khao') or g.get('dap_an_ghi') or '(đề không ghi)' for g in goc.get('nhom') or [goc]), '',
                 '**Câu mới**' + (f' (bối cảnh: {c["boi_canh"]})' if c.get('boi_canh') else '') + (' (AI soạn, Thầy đọc kĩ)' if c.get('ly_thuyet') else ''), '',
                 *_in_cau(c, lambda y: (y['text'], [*y['options'], *y['sub_items']]) if 'options' in y else (y['chung'], [])), '',
                 *(d for y in (c['nhom'] if c['type'] == 'nhom' else [c]) for d in (f'Đáp án: {y["correct_answer"] or y["dap_an"]}', '', y['ai_solution'], '')),
                 {'khop': 'Giải lại (không thấy đáp án): khớp.', 'nghi_van': 'Giải lại: khớp, cần xem thêm: ' + str(k.get('chu')), 'lech': 'Giải lại: LỆCH, câu này không vào đề. ' + str(k.get('chu'))}.get(k.get('kq'), ''), '']
    with open(duong, 'w', encoding='utf-8') as f:
        f.write('\n'.join(dong))


if __name__ == '__main__':
    sys.exit(main())
