# -*- coding: utf-8 -*-
"""CÂU GHÉP trong chức năng tạo câu tương tự: 2–8 câu dùng chung một đoạn dữ liệu (core/shared_stem.py) thì đổi số CẢ NHÓM
một lần, mọi câu dùng đúng một bộ số. Không gọi AI.

Khuôn của nhóm: các mục chung như khuôn của một câu (bien, suy_ra, rang_buoc…), thêm
    "kieu": "nhom" · "chung": đoạn dữ liệu có ô trống · "cau": [mỗi câu một phần: kieu, de, phuong_an | y | dap_an, loi_giai]
Câu không phụ thuộc số liệu: {"kieu": "giu", "li_do", "goc": nội dung câu gốc, "loi_giai"}: chữ và đáp án giữ nguyên.

Mỗi câu được coi như một câu lẻ có đề = đoạn dữ liệu + đề riêng, nên mọi phép thử của core/tuong_tu.py dùng lại y nguyên.
"""
import hashlib
import json
import random

from core import tuong_tu as T

MUC_CHUNG = ('hang_so', 'bien', 'suy_ra', 'rang_buoc', 'thuc_te', 'giu_so', 'tron', 'quy_uoc')


class Nhom:
    """Khuôn của nhóm câu ghép, đã kiểm cấu trúc. Ném T.LoiKhuon ngay khi thấy sai."""

    kieu = 'nhom'

    def __init__(self, d: dict):
        self.d, self.ma = d, str(d.get('ma') or '')
        self.bam = hashlib.sha1(json.dumps(d, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
        self.chung = T._chu_that(d.get('chung'), '"chung"') if d.get('chung') or not d.get('hinh') else ''        # dữ liệu chung có thể chỉ là một hình
        cau = d.get('cau') or []
        if not 2 <= len(cau) <= 8:
            raise T.LoiKhuon('câu ghép phải có từ 2 đến 8 câu')
        self.cau = []                                   # [(khuôn của câu | None nếu câu giữ nguyên, phần khuôn riêng)]
        for i, c in enumerate(cau, 1):
            if c.get('kieu') == 'giu':
                self.cau.append((None, c))
                continue
            try:
                self.cau.append((T.Khuon({**{a: d.get(a) for a in MUC_CHUNG}, **c, 'ma': f'{self.ma}-{i}', 'de': self.chung + '\n' + T._chu_that(c.get('de'), '"de"')}), c))
            except T.LoiKhuon as e:
                raise T.LoiKhuon(f'câu {i}: {e}') from None
        ks = [k for k, _ in self.cau if k]
        if not ks:
            raise T.LoiKhuon('mọi câu của nhóm đều giữ nguyên')
        self.k = next((k for k in ks if k.nhom_theo), ks[0])               # các câu cùng biến, cùng ràng buộc nên bộ số hợp lệ như nhau
        self.goc, self.chu, self.dv, self.bien, self.hang_so, self.nhan = self.k.goc, self.k.chu, self.k.dv, self.k.bien, self.k.hang_so, self.k.nhan
        for _, c in self.cau:
            if c.get('kieu') == 'giu':
                self.k._soat_o(T._chu_that(c.get('loi_giai'), '"loi_giai"'))
                self.k._soat_o(c.get('de') or '')
        for s in T.cac_chuoi([d.get('hinh'), [c.get('hinh') for _, c in self.cau if c.get('kieu') == 'giu']]):      # hình của dữ liệu chung
            self.k._bt(s[1:]) if s.startswith('=') else self.k._soat_o(s)

    def so_bo(self) -> int:
        return self.k.so_bo()

    def _env(self, i):
        return self.k._env(i)


def _giu(k, c, env) -> dict:
    """Câu không phụ thuộc số liệu: giữ câu hỏi và đáp án; số của dữ liệu chung nhắc lại trong đề và lời giải thì theo số mới."""
    g = c['goc']
    da, giai = g.get('correct_answer') or g.get('tham_khao') or '', k.thay(T._bo_ngoac(k, c['loi_giai'], env), env)
    if g['kieu'] == 'trac_nghiem' and da:
        giai += f'\n=> Chọn {da}.'
    elif g['kieu'] == 'tra_loi_ngan' and da:
        giai += f'\n=> Đáp số: {da}'
    elif g['kieu'] == 'dung_sai' and '?' not in da and len(da) == 4:
        giai = '; '.join(f'{"abcd"[i]}) {"Đúng" if x == "Đ" else "Sai"}' for i, x in enumerate(da)) + '.\n' + giai
    return {'type': {'trac_nghiem': 'trac_nghiem_lua_chon'}.get(g['kieu'], g['kieu']), 'text': k.thay(c.get('de') or g['text'], env), 'options': list(g['options']), 'sub_items': list(g['sub_items']),
            'correct_answer': '' if '?' in da else da, 'dap_an': da, 'images': [], 'solution_images': [], 'loi_nhieu': [], 'ai_solution': T._gon_dau(giai.strip()), 'giu': c.get('li_do') or 'không phụ thuộc số liệu', 'goc_giu': g,
            'cho_ve': _cho_ve(k, c, env)}


def _cho_ve(k, d, env) -> dict:
    return {'images': [T._mo_ta(k, m, env) for m in T.cac_hinh(d['hinh'])]} if d.get('hinh') else {}


def _lap(n: Nhom, env, rng, mau_ds, goc=False) -> dict:
    chung = n.k.thay(n.chung, env)
    ra = []
    for k, c in n.cau:
        x = T._lap(k, env, rng, mau_ds, goc) if k else _giu(n.k, c, env)
        if k:
            x['text'] = k.thay(c['de'], env)                                      # đề riêng của câu, không kèm đoạn chung
        x['de_du'] = chung + '\n' + x['text']                                     # đề đầy đủ, để đưa người giải lại
        ra.append(x)
    return {'type': 'nhom', 'chung': chung, 'cau': ra, 'text': '\n'.join([chung] + [x['text'] for x in ra]), 'cho_ve': _cho_ve(n.k, n.d, env)}


def _so_lieu(c) -> list:
    """Mọi con số của nhóm câu, trong chữ và trên hình."""
    return T._cac_so(c['text'] + ''.join(T.chu_hinh(x['cho_ve']) for x in [c, *c['cau']]))


def sinh(n: Nhom, hat_giong=0, mau_ds='goc', tranh=(), thu_ve=False) -> dict:
    """Một nhóm câu mới, mọi câu cùng bộ số. Cùng hạt giống ra cùng nhóm câu."""
    tap = n.k.tap()
    if not tap:
        raise T.LoiKhuon('không có bộ số nào thoả mọi ràng buộc')
    if not hasattr(n, '_cu'):
        n._cu = _lap(n, n.goc, random.Random(0), 'goc', goc=True)
    rng, nhom, vi = random.Random(f'{n.bam}:{hat_giong}'), sorted(tap), 'hết bộ số chưa dùng'
    can = [len(tap[x]) ** .5 for x in nhom]
    hong = 0
    for lan in range(400):
        i = rng.choice(tap[rng.choices(nhom, can)[0]])
        if i in tranh:
            continue
        env = n._env(i)
        try:
            c = _lap(n, env, rng, mau_ds)
            for x in [c, *c['cau']]:
                T.hinh_xau(x['cho_ve'])
        except T.LoiBo as e:
            vi = str(e)
            continue
        doi = [_doi_dap_an(k, x, y) for (k, _), x, y in zip(n.cau, c['cau'], n._cu['cau']) if k]
        if _so_lieu(c) == _so_lieu(n._cu) or not (all(doi) if lan < 200 else any(doi)):
            vi = 'đáp án trùng câu gốc'
            continue
        if thu_ve and hong < T.VE_HONG:
            try:
                T.ve_thu(x['cho_ve'] for x in [c, *c['cau']])
            except T.LoiBo as e:
                vi, hong = str(e), hong + 1
                if hong == T.VE_HONG:
                    break
                continue
        T._xong(n.k, c, env, i, hat_giong, mau_ds)
        c['nguon_goc']['khuon'], c['nguon_goc']['ma'], c['_i'] = n.bam, n.ma, i
        return c
    raise T.LoiKhuon(f'không lắp được nhóm câu nào: {vi}')


def _doi_dap_an(k, moi, cu) -> bool:
    if k.kieu != 'dung_sai':
        return moi['dap_an'] != cu['dap_an']
    co = [i for i, y in enumerate(k.d['y']) if 'chu' not in y]
    return 2 * sum(moi['sub_items'][i] != cu['sub_items'][i] for i in co) >= len(co)


def sinh_nhieu(n: Nhom, so: int, hat_giong=0, mau_ds='goc', thu_ve=False) -> list:
    """`so` nhóm câu có bộ số khác nhau; hết bộ số thì trả ít hơn."""
    ra, da = [], set()
    while len(ra) < min(so, n.so_bo()):
        try:
            c = sinh(n, f'{hat_giong}.{len(ra)}', mau_ds, da, thu_ve)
        except T.LoiKhuon:
            if not ra:
                raise
            break
        da.add(c['_i'])
        ra.append(c)
    return ra


def thu_nhom(khuon: dict, goc: dict) -> dict:
    """thu_khuon() cho từng câu của nhóm, rồi sinh thử cả nhóm. goc: {'chung', 'nhom': [câu gốc]}. Cùng dạng báo cáo."""
    from core import ve_vecto as V
    kq = {'trang_thai': 'loi', 'loi': [], 'nhac': [], 'dap_an_goc': '', 'so_bo': 0, 'nhom': {}, 'nhieu_khop': None, 'nhan': []}
    try:
        n = Nhom(khuon)
        if len(n.cau) != len(goc['nhom']):
            raise T.LoiKhuon('số câu của khuôn khác số câu của nhóm')
        kq['nhan'], kq['so_bo'] = [{'loai': a, 'chu': c} for a, c in n.nhan], n.so_bo()
        kq['loi'] += ['dữ liệu chung: ' + x for x in T.thu_hinh(_cho_ve(n.k, n.d, n.goc), n.k.thay(n.chung, n.goc))]
        da = []
        for i, ((k, c), g) in enumerate(zip(n.cau, goc['nhom']), 1):
            if not k:
                da.append(g['correct_answer'] or '?')
                ra = n.k.thay(c.get('de') or c['goc']['text'], n.goc)
                if T._gon_so(ra) != T._gon_so(g['text']):
                    kq['loi'].append(f'câu {i}: không tái tạo được đề gốc: ' + T._khac_cho_nao(ra, g['text']))
                kq['loi'] += [f'câu {i}: ' + x for x in T.thu_hinh(_cho_ve(n.k, c, n.goc), ra, T.cac_hinh(n.d.get('hinh')))]
                continue
            k.hinh_kem = T.cac_hinh(n.d.get('hinh'))
            r = T.thu_khuon(k, {**g, 'text': goc['chung'] + '\n' + g['text'], 'hinh_chung': bool(khuon.get('hinh'))}, so_thu=12)
            kq['loi'] += [f'câu {i}: {x}' for x in r['loi']]
            kq['nhac'] += [f'câu {i}: {x}' for x in r['nhac'] if x not in kq['nhac']]
            da.append(r['dap_an_goc'])
        kq['dap_an_goc'] = ' · '.join(da)
        if not kq['loi']:
            for h in range(12):
                c = sinh(n, f'thu{h}', 'tron' if h % 2 else 'goc')
                for noi, de, x, kem in [('dữ liệu chung: ', c['chung'], c, [])] + [(f'câu {i}: ', y['de_du'], y, c['cho_ve'].get('images') or []) for i, y in enumerate(c['cau'], 1)]:
                    ds = x['cho_ve'].get('images') or []
                    kq['loi'] += [f'{noi}hình: {y}' for m in ds for y in V.kiem(m, T.de_rieng(de, m, [*ds, *kem]))]
                if kq['loi']:
                    kq['nhac'].append(f'bộ số gây lỗi: {c["nguon_goc"]["bo_so"]}')
                    break
            else:
                kq['trang_thai'] = 'dat'
    except (T.LoiKhuon, T.LoiBo, T.LoiBieuThuc) as e:
        kq['loi'].append(str(e))
    except Exception as e:  # noqa: BLE001 — khuôn do AI viết có thể sai kiểu dữ liệu ở bất kì đâu
        kq['loi'].append(f'khuôn sai cấu trúc ({type(e).__name__}: {e})')
    return kq
