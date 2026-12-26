# -*- coding: utf-8 -*-
"""TẠO ĐỀ TƯƠNG TỰ — cả đề một lượt (docs/de-tuong-tu/KE-HOACH.md, giai đoạn 2). Mỗi câu lẻ hoặc mỗi nhóm câu ghép là một MỤC,
đi đúng đường của "Tạo câu tương tự" (core/rut_khuon.py): khuôn trong kho hoặc AI viết khuôn → mã sinh câu mới → AI giải lại.

    xem(doc)          câu nào đổi được, câu nào giữ nguyên và vì sao, cần chừng mấy lượt AI. Không gọi AI.
    chay(doc, …)      chạy cả đề, trả dần từng mục; đóng generator (Thầy bấm Dừng) là không gọi thêm lượt nào nữa.
    lap_de(doc, chon) dựng tài liệu MỚI "… – Đề 2"; đề gốc không bị sửa.

C1  Câu mới chỉ vào đề khi đã được giải lại (khớp, hoặc còn nghi vấn mà Thầy vẫn nhận). Máy chủ dựng lại câu từ hạt giống,
    không tin chữ do trình duyệt gửi lên.
C2  Câu giữ nguyên thì chép y nguyên cả hình và đáp án, kèm lí do. Câu đổi số không bao giờ mang theo hình của câu gốc.
C3  Đề 3 lấy các bộ số đứng sau của cùng khuôn, nên không trùng câu của Đề 2 và không tốn lượt viết khuôn.
C5  Tuỳ Thầy chọn (mặc định tắt): câu lí thuyết thì soạn câu khác cùng kiến thức (core/dinh_tinh.py), câu có số thì đổi thêm bối cảnh (core/boi_canh.py).
C4  Khuôn đã trả tiền thì giữ: bấm Dừng giữa chừng, các lượt đang chạy vẫn được lưu vào kho rồi mới thôi.
"""
import copy
import queue
import random
import re
import threading
import time
import unicodedata
import uuid
from concurrent.futures import ThreadPoolExecutor

from core import boi_canh as BC, rut_khuon as RK
from core.document_model import Document, Image, Question
from core.hinh_khuon import LA_BANG

LUONG = 4                        # số câu viết khuôn cùng lúc
LUONG_TRUC_TIEP = 3              # số lượt gọi cùng lúc qua 9Router / khóa Gemini
THU_CHU = 7                      # tìm chữ cái đáp án mong muốn trong tám bộ số liên tiếp, không có thì thôi
GOM = 6                          # số câu mới giải lại trong một lượt AI
CHO_DEM = 60                     # giây: các câu sau chờ câu đầu ghi xong lời dặn vào bộ đệm, lâu hơn thì thôi
NHIP = 2                         # giây: không có gì mới cũng gửi một nhịp, để nhận ra Thầy đã bấm Dừng
UOC_USD = (.04, .08)             # khóa Claude, viết khuôn (có khi hai lần) + giải lại một mục: câu thường, câu Đúng–Sai hay nhóm câu ghép; đo đề 28 câu 26/12/2026, tính cả tiền ghi bộ đệm
UOC_HINH = .04                   # câu có hình: gửi kèm hình, lời dặn dài hơn, thêm một lượt soi hình vẽ lại
UOC_KIEM = .0015                 # giải lại một câu đã có khuôn
UOC_LT = .045                    # câu lí thuyết: soạn kho mệnh đề, một AI khác xét lại từng mệnh đề
UOC_BC = .01                     # viết lại lời văn theo bối cảnh khác

_Dung = RK.Dung


class _Route(RK._KhuonRoute):
    def __init__(self, dung, *a):
        super().__init__(*a)
        self.dung, self.luot = dung, threading.Semaphore(LUONG_TRUC_TIEP)
        self.mo, self.khoa_mo = {}, threading.Lock()

    def _goi(self, kind, mdl, payload):
        if self.dung.is_set():
            raise _Dung
        if kind != 'claude' or payload[4] != 'khuon':
            return super()._goi(kind, mdl, payload)
        # Lời dặn dài được Claude lưu đệm: ghi vào đắt gấp 25 lần đọc lại. Bốn câu gọi cùng lúc thì ghi bốn lần, nên câu đầu đi trước, xong rồi các câu kia mới gọi.
        with self.khoa_mo:
            dau = payload[0] not in self.mo
            ev = self.mo.setdefault(payload[0], threading.Event())
        if dau:
            try:
                return super()._goi(kind, mdl, payload)
            finally:
                ev.set()
        han = time.time() + CHO_DEM
        while not ev.wait(.3) and time.time() < han:
            if self.dung.is_set():
                raise _Dung
        if self.dung.is_set():
            raise _Dung
        return super()._goi(kind, mdl, payload)


# ── các mục của đề ───────────────────────────────────────────────────────────
def cac_muc(doc, ly_thuyet=False) -> list:
    """[{'uid', 'qids', 'ten', 'phan', 'goc', 'vi', 'e'}] theo thứ tự đề. goc = None thì giữ câu gốc, vì sao ghi ở 'vi'. ly_thuyet: nhận cả câu không có số liệu."""
    from core.muc_do import collect
    ds, da, ra = collect(doc), set(), []
    for e in ds:
        q = e['q']
        if q.id in da:
            continue
        cung = [x['q'] for x in ds if q.group_id and x['q'].group_id == q.group_id] or [q]
        goc, _, vi = RK.xet(doc, q.id, ds, ly_thuyet)
        da |= {x.id for x in cung}
        loai = 'Ví dụ' if q.kind == 'vi_du' else 'Câu'
        ten = f'{loai} {q.number}' if len(cung) == 1 else f'{loai} {cung[0].number}–{cung[-1].number}'
        ra.append({'uid': q.id, 'qids': [x.id for x in cung], 'ten': ten, 'phan': e['roman'], 'goc': goc, 'vi': vi, 'e': e, 'cung': cung, 'lan': 0})
    for u in ra:                                          # câu lấy số liệu ở câu khác mà chưa ghép nhóm: đổi một câu là câu kia sai, nên giữ cả hai
        for v in _dua_vao(u, ra):
            u['vi'] = u['vi'] or f'câu này dùng số liệu của {v["ten"]} mà hai câu chưa ghép nhóm nên giữ cả hai; Thầy bấm ghép nhóm thì đổi được cùng nhau'
            v['vi'] = v['vi'] or f'{u["ten"]} dùng số liệu của câu này mà hai câu chưa ghép nhóm nên giữ cả hai; Thầy bấm ghép nhóm thì đổi được cùng nhau'
            u['goc'] = v['goc'] = None
    dem = {}
    for u in ra:                                          # hai câu y hệt nhau trong đề: lấy hai bộ số khác nhau
        if u['goc']:
            b = u['bam_goc'] = RK.bam_cau(u['goc'])
            u['lan'] = dem[b] = dem.get(b, -1) + 1
    return ra


def rai_chu(doc, de_so, ra) -> dict:
    """Mỗi câu trắc nghiệm lẻ một chữ cái đáp án mong muốn, cứ bốn câu đủ A, B, C, D: để ngẫu nhiên thì có đề sáu câu liền cùng là B."""
    r, tui, kq = random.Random(f'{_SO_DE.sub("", doc.title or "")}:{de_so}'), [], {}
    for u in ra:
        if u['goc'] and u['goc']['kieu'] == 'trac_nghiem':
            if not tui:
                tui = r.sample('ABCD', 4)
            chu = tui.pop()
            if sum(v.get('bam_goc') == u['bam_goc'] for v in ra) == 1:      # câu trùng nhau trong đề đi theo thứ tự bộ số, không chọn chữ
                kq[u['uid']] = u['chu'] = chu
    return kq


_HINH_CAU_KHAC = re.compile(r'(?<!\w)(?:(?P<vat>đồ thị|hình(?: vẽ)?|bảng(?: số liệu)?|sơ đồ|mạch điện)(?:(?:(?:\s+[^\W\d_]+){0,4}\s+(?:nói|đã cho|cho|vẽ)\s+(?:ở\s+)?trên|\s+(?:ở\s+|bên\s+|phía\s+)?(?:trên|trước))(?!\s+(?:hệ|hình|giấy|cùng|trục|lớp|mặt|một|máy|mạng|bảng)(?!\w))|\s+(?P<nay>này|đó|ấy))(?!\w)'
                            r'|(?P<loai>hình(?: vẽ)?|đồ thị|bảng)\s+(?P<so>\d{1,2}(?:\.\d{1,2})?)(?![\d,.]*\d))', re.I)
_TA_MACH = re.compile(r'nguồn|điện trở|bóng đèn|mắc|nối|ampe|vôn|tụ điện|cuộn', re.I)


def hinh_cau_khac(chu, chung, co_anh) -> list:
    """Câu này đọc hình, bảng nằm ở câu khác? → [('bang' | 'hinh', số hiệu hoặc '', chỉ khi đúng tên)]. chung: đoạn dữ liệu chung và các câu đứng trước trong nhóm; co_anh: câu (hay nhóm) có hình riêng.
    "chỉ khi đúng tên": câu có bảng của nó mà nói "Bảng 2" thì chỉ là bảng khác khi tên "Bảng 2" ấy nằm ở câu khác. Cùng luật với ttHinhKhac trong static/app.js: sửa thì sửa cả hai."""
    if co_anh:
        return []
    chu, chung, ra = unicodedata.normalize('NFC', chu or ''), chung or '', []
    for m in _HINH_CAU_KHAC.finditer(chu):
        vat, so, nay = (m.group('vat') or m.group('loai')).lower(), m.group('so') or '', m.group('nay')
        bang, truoc = vat.startswith('bảng'), chu[:m.start()]
        if so and re.match(r' *(?:V|W|Ω|cm|mm|kg|D)(?!\w)', chu[m.end():]):
            continue                                        # "bảng 12 V", "hình 3D"
        if bang and (LA_BANG.search(chung) or LA_BANG.search(chu if so or nay else truoc)):
            if so:                                          # "kết quả ghi ở Bảng 2:" rồi mới tới bảng
                ra.append(('bang', so, True))
            continue                                        # "bảng trên", "bảng này" là bảng của chính câu này
        if (nay or vat in ('sơ đồ', 'mạch điện')) and (re.search(r'(?<!\w)' + vat.split(' ')[0] + r'(?!\w)', truoc + '\n' + chung, re.I) or vat == 'mạch điện' and _TA_MACH.search(re.sub(r'[^.?!\n]*$', '', truoc))):
            continue                                        # "Một mạch điện gồm… mạch điện này": tả bằng lời ở câu văn trước. "Mắc thêm điện trở vào mạch điện trên" thì vẫn là mạch của câu khác
        ra.append(('bang' if bang else 'hinh', so, False))
    return ra


def _dua_vao(u, ra) -> list:
    """Các mục khác mà câu này nhắc tới: "ở câu 1", "câu trên", "bài toán trước"; câu không có hình mà nói "đồ thị trên", "Hình 1", "bảng trên" thì dùng hình, bảng của câu khác."""
    i, kq = ra.index(u), []
    for q in u['cung']:
        for so, _ in RK.nhac_cau(q):
            if so is None:
                v = ra[i - 1] if i else None
            else:
                v = next((x for x in ra if x['phan'] == u['phan'] and any(str(y.number) == so for y in x['cung'])), None)
            if v is not None and v is not u and v not in kq:
                kq.append(v)
        anh = lambda x: any(y.images or y.shared_images for y in x['cung'])  # noqa: E731
        bang = lambda x: any(LA_BANG.search(y.text or '') or LA_BANG.search(y.shared_context or '') for y in x['cung'])  # noqa: E731
        chung = '\n'.join([y.shared_context or '' for y in u['cung']] + [y.text or '' for y in u['cung'][:u['cung'].index(q)]])
        for loai, so, chi_ten in hinh_cau_khac('\n'.join([q.text or '', *(q.options or []), *(q.sub_items or [])]), chung, anh(u)):
            co = lambda x, l=loai: bang(x) or anh(x) if l == 'bang' else anh(x)  # noqa: E731
            truoc = [x for x in ra[:i] if co(x)]
            chon = ([x for x in truoc if bang(x)] or truoc if loai == 'bang' else truoc)[-1:]
            if so:                                          # "Hình 2", "đồ thị 1": câu có hình mang đúng tên ấy, gần nhất phía trước và cùng phần thì hơn; không có tên thì câu có hình gần nhất
                ten = re.compile(r'(?:hình|đồ thị|bảng)\s+' + re.escape(so) + r'(?![\w,]*\d)', re.I)
                dung = [j for j, x in enumerate(ra) if j != i and co(x) and any(ten.search((y.text or '') + (y.shared_context or '')) for y in x['cung'])]
                j = max([j for j in dung if j < i and ra[j]['phan'] == u['phan']] or [j for j in dung if j < i] or dung[:1], default=None)
                chon = [ra[j]] if j is not None else [] if chi_ten else chon
            kq += [x for x in chon if x not in kq]
    return kq


def _tom_tat(u) -> str:
    """Vài chữ đầu của câu, để Thầy nhận ra."""
    s = u['goc'] and u['goc']['kieu'] == 'nhom' and u['goc']['chung'] or u['e']['q'].text
    s = re.sub(r'\s+', ' ', s).strip()[:200]
    return s if s.count('$') % 2 == 0 else s[:s.rindex('$')]              # không cắt giữa công thức


def xem(doc, ly_thuyet=False, boi_canh=False) -> dict:
    """Trước khi bấm Bắt đầu: phân loại từng mục ('moi' chưa có khuôn · 'co' · 'giu' · 'loi' AI đã thử mà không đạt), ước số lượt AI. Không gọi AI."""
    from core import db
    ra, moi, soi, usd, da, dem = [], 0, 0, 0, set(), {'lt_moi': 0, 'bc_moi': 0}
    for u in cac_muc(doc, ly_thuyet):
        r, lt = db.get_khuon(u['bam_goc']) if u['goc'] else None, bool(u['goc'] and u['goc'].get('dinh_tinh'))
        if r and r['trang_thai'] == 'loi':
            r = RK.cham_lai(u['goc'], r)
        if r and RK.da_sua_dap_an(u['goc'], r):
            r = None
        cho_soi = bool(r and r['trang_thai'] == 'loi' and r['ket_qua'].get('cho_soi'))      # khuôn đã trả tiền ở lần trước, chỉ còn lượt soi hình
        lech = RK.L.xet_goc(u['goc'], r['ket_qua']['soi']['xet'])[0] if lt and r and r['trang_thai'] == 'dat' and r['ket_qua'].get('soi') else []      # Thầy vừa sửa đáp án câu gốc
        cho_sua = bool(r and r['trang_thai'] == 'loi' and r['ket_qua'].get('cho_sua') and not cho_soi)
        tt = 'giu' if not u['goc'] else 'loi' if lech else 'moi' if cho_soi or cho_sua else {'giu_nguyen': 'giu', 'dat': 'co', 'loi': 'loi'}[r['trang_thai']] if r else 'moi'
        if tt == 'moi' and u['bam_goc'] not in da:
            da.add(u['bam_goc'])
            moi += not cho_soi
            hinh = RK.co_hinh(u['goc']) or lt
            usd += UOC_KIEM + (UOC_LT if lt else UOC_HINH) if cho_soi else UOC_KIEM + UOC_LT if lt else UOC_USD[u['goc']['kieu'] == 'dung_sai' or bool(u['goc'].get('nhom'))] + UOC_HINH * hinh
            soi += hinh                                    # thêm một lượt soi hình vẽ lại, hay xét lại các mệnh đề
            dem['lt_moi'] += lt
        if boi_canh and tt in ('moi', 'co') and _can_bc(u, r) and (u['bam_goc'], 'bc') not in da:
            da.add((u['bam_goc'], 'bc'))
            soi, usd = soi + 1, usd + UOC_BC
            dem['bc_moi'] += 1
        ra.append({'uid': u['uid'], 'qids': u['qids'], 'ten': u['ten'], 'phan': u['phan'], 'tom_tat': _tom_tat(u), 'tt': tt, 'lt': lt,
                   'bam': r['bam'] if r else '', 'li_do': u['vi'] or ((r['ket_qua'].get('nhac') or [''])[0] if tt == 'giu' else 'AI xét lại câu gốc thấy khác đáp án của đề: ' + '; '.join(lech) if lech else '; '.join(r['ket_qua'].get('loi') or []) if tt == 'loi' else '; '.join(r['ket_qua'].get('can_doc') or []) if tt == 'co' else ''),
                   'goc_lech': bool(lech or r and r['ket_qua'].get('goc_lech')),
                   'ds': bool(u['goc']) and (u['goc']['kieu'] == 'dung_sai' or any(g['kieu'] == 'dung_sai' for g in u['goc'].get('nhom') or []))})
    doi = sum(x['tt'] in ('co', 'moi') for x in ra)
    usd += UOC_KIEM * sum(x['tt'] == 'co' for x in ra)
    return {'muc': ra, 'so_cau': sum(len(x['qids']) for x in ra), 'khuon_moi': moi, 'luot': moi + soi + -(-doi // GOM), 'usd': round(usd, 4), 'hong': sum(x['tt'] == 'loi' for x in ra), 'de_so': so_de_ke(doc), **dem,
            'da_doi': any((q.nguon_goc or {}).get('bam') for s in doc.sections for q in s.questions)}          # đang mở chính một đề đã đổi số


def _can_bc(u, r) -> bool:
    """Mục này còn phải hỏi AI một lượt để đổi bối cảnh không."""
    from core import db
    g = u['goc']
    if g.get('nhom') or g.get('dinh_tinh') or RK.co_hinh(g) or RK.co_bang(g) or r and r['trang_thai'] == 'dat' and BC.khong_doi_duoc(r['khuon']):
        return False
    cu = db.get_khuon(BC.khoa(u['bam_goc']))
    return not (cu and r and r['trang_thai'] == 'dat' and cu['ket_qua'].get('khuon') == RK.mo(r['khuon']).bam and not cu['ket_qua'].get('cho_sua'))


# ── chạy ─────────────────────────────────────────────────────────────────────
def cau_moi(bam, de_so: int, mau_ds: str, bo=0, chu='') -> dict:
    """Câu mới cho Đề `de_so`: bộ số đầu tiên chưa vào đề nào khác và chưa bị giải lại lệch. bo: bỏ qua mấy bộ đầu (câu thứ hai y hệt trong cùng đề).
    chu: chữ cái đáp án nên có, chỉ tìm trong THU_CHU bộ đầu.
    → {'cau', 'goc', 'so_bo', 'n': câu thứ mấy của khuôn, 'nhac': lời nhắc khi đã hết bộ số mới}."""
    dau, du_phong, thuong, n = None, None, None, 0
    while n < 60:
        d = RK.sinh_dot(bam, n // RK.MOI_DOT, mau_ds)
        for c in d['cau']:
            kq, de = (c['kiem'] or {}).get('kq'), (c['kiem'] or {}).get('de')
            x = {'cau': c, 'goc': d['goc'], 'so_bo': d['so_bo'], 'n': n, 'nhac': ''}
            n += 1
            if kq == 'lech':
                dau = dau or x
            elif de not in (None, de_so):
                du_phong = du_phong or {**x, 'nhac': f'chỉ có {d["so_bo"]} {"câu soạn được" if c.get("ly_thuyet") else "bộ số"} và đã dùng hết: câu này trùng câu của Đề {de}'}
            elif bo:
                bo, du_phong = bo - 1, du_phong or {**x, 'nhac': f'không còn {"câu nào khác" if c.get("ly_thuyet") else "bộ số nào khác"}: câu này trùng với câu y hệt nó trong đề'}
            elif not chu or c['correct_answer'] == chu:
                return x
            else:
                thuong = thuong or x
            if thuong and n > thuong['n'] + THU_CHU:
                return thuong
        if d['het'] or not d['cau']:
            break
    return thuong or du_phong or dau


def chay(doc, keys, de_so=2, mau_ds='tron', chi=None, viet_lai=False, route=None, ly_thuyet=False, boi_canh=False):
    """Yield: {'type': 'start', 'n'} · {'type': 'cau', 'uid', 'tt', …} · {'type': 'notice', 'text'} · {'type': 'nhip'} ·
    {'type': 'done', 'luot', 'usd', 'model'} hoặc {'type': 'error', 'text'}.
    tt: 'dang' (kèm 'text') · 'giu' / 'loi' / 'hoi_lai' (kèm 'li_do') · 'moi' (kèm 'cau', 'goc', 'so_bo') · 'kiem' (kèm 'kiem').
    keys: hàm trả (khóa, địa chỉ 9Router, model) như app._tt_keys; chỉ gọi tới khi thật sự phải hỏi AI. chi: chỉ chạy các mục này."""
    from core.ai_solver import CLAUDE_DEM
    q, dung, khoa, giu = queue.Queue(), threading.Event(), threading.Lock(), {'route': route}
    muc = cac_muc(doc, ly_thuyet)
    rai_chu(doc, de_so, muc)
    muc = [u for u in muc if chi is None or u['uid'] in chi]
    lam = [u for u in muc if u['goc']]
    dem0, goi = len(CLAUDE_DEM), [0]

    def duong():
        with khoa:
            if giu['route'] is None:
                k, url, model = keys()
                giu['route'] = _Route(dung, model, *k, url)
            return giu['route']

    def bao(u, tt, **kw):
        q.put({'type': 'cau', 'uid': u['uid'], 'tt': tt, **kw})

    def loi_ai(us, e):
        r = giu['route']
        if r is None or hasattr(r, 'current') and r.current() is None:             # không còn đường nào: các câu sau cũng vậy, thôi
            dung.set()
            q.put({'type': 'error', 'text': str(e)[:400]})
        for u in us:
            bao(u, 'hoi_lai', li_do=f'AI chưa trả lời được: {str(e)[:200]}')

    def viet(u):
        if dung.is_set():
            return
        bao(u, 'dang', text='Đang mở khuôn')
        try:
            for ev in BC.rut(doc, u['uid'], route=duong, force=viet_lai, goc=u['goc'], dung=dung.is_set, boi_canh=boi_canh):
                if ev['type'] == 'buoc':
                    bao(u, 'dang', text=ev['text'])
            goi[0] += ev['luot'] + ev.get('luot_soi', 0)
            u['bam'] = ev['bam']
            if ev['trang_thai'] == 'giu_nguyen':
                return bao(u, 'giu', bam=ev['bam'], li_do=(ev['nhac'] or ['AI thấy câu này không đổi số được'])[0])
            if ev['trang_thai'] != 'dat':
                return bao(u, 'loi', bam=ev['bam'], li_do='; '.join(ev['loi'][:3]) or 'khuôn chưa đạt', goc_lech=bool(ev.get('goc_lech')))
            x = cau_moi(ev['bam'], de_so, mau_ds, u['lan'], u.get('chu', ''))
            if not x:
                raise RK.T.LoiKhuon('khuôn không lắp được câu nào')
            cau = x['cau']
            bao(u, 'moi', bam=ev['bam'], cau={**cau, 'level_ai': None}, goc=x['goc'], so_bo=x['so_bo'], n=x['n'],
                bc_lai=bool(ev.get('vi_bc') and ev.get('bc_lai')),
                can_doc=ev.get('can_doc') or [],
                nhac='; '.join(y for y in (x['nhac'], f'chỉ đổi số, chưa đổi bối cảnh: {ev["vi_bc"]}' if ev.get('vi_bc') and not u['goc'].get('dinh_tinh') else '') if y))
            if not cau['kiem'] or cau['kiem']['kq'] == 'chua':
                q.put({'type': '_can_kiem', 'u': u, 'cau': cau})
        except RK.T.LoiKhuon as e:
            bao(u, 'loi', li_do=str(e))
        except Exception as e:  # noqa: BLE001
            loi_ai([u], e)

    def kiem(ds):
        from core import db
        dem = []
        try:
            ks = [RK.mo(db.get_khuon(u['bam'])['khuon']) for u, _ in ds]
            cap = [(k, d) for k, d in zip(ks, ds) if k.bam == d[1]['nguon_goc']['khuon']]
            for u, c in ds:
                if all(d[0] is not u for _, d in cap):                   # khuôn vừa bị thay ở chỗ khác: câu đang hiện không còn là câu của khuôn này
                    bao(u, 'hoi_lai', li_do='khuôn của câu này vừa được viết lại, Thầy bấm Thử lại')
            if not cap:
                return
            ks, ds = [k for k, _ in cap], [d for _, d in cap]
            kq = RK.giai_lai([RK.muc_cua(k, c['nguon_goc']) for k, (_, c) in zip(ks, ds)], duong(), dem)
            for k, (u, c), x in zip(ks, ds, kq):
                ng = c['nguon_goc']
                RK.ghi_kiem(u['bam'], {str(ng['hat_giong']): {**x, 'khuon': k.bam, 'bo_so': ng['bo_so']}})
                bao(u, 'kiem', kiem={a: x[a] for a in ('kq', 'chu', 'model')})
        except Exception as e:  # noqa: BLE001
            loi_ai([u for u, _ in ds], e)
        finally:
            goi[0] += len(dem)

    def chay_xong(f, *a):
        try:
            f(*a)
        except _Dung:
            pass
        finally:
            q.put({'type': '_xong', 'viec': f.__name__})

    yield {'type': 'start', 'n': len(muc)}
    for u in muc:
        if not u['goc']:
            yield {'type': 'cau', 'uid': u['uid'], 'tt': 'giu', 'li_do': u['vi']}
    tho, nguoi_giai = ThreadPoolExecutor(LUONG), ThreadPoolExecutor(2)
    dang, cho, told, loi = {'viet': len(lam), 'kiem': 0}, [], 0, False
    try:
        for u in lam:
            tho.submit(chay_xong, viet, u)
        while dang['viet'] or dang['kiem'] or cho:
            while cho and not dung.is_set() and (len(cho) >= GOM or not dang['viet']):
                nua, cho = cho[:GOM], cho[GOM:]
                dang['kiem'] += 1
                nguoi_giai.submit(chay_xong, kiem, nua)
            if dung.is_set():
                cho = []
            try:
                ev = q.get(timeout=NHIP)
            except queue.Empty:
                yield {'type': 'nhip'}
                continue
            r = giu['route']
            for t in (r.notices[told:] if r else []):
                told += 1
                yield {'type': 'notice', 'text': t}
            if ev['type'] == '_xong':
                dang[ev['viec']] -= 1
            elif ev['type'] == '_can_kiem':
                cho.append((ev['u'], ev['cau']))
            elif ev['type'] != 'error' or not loi:
                loi = loi or ev['type'] == 'error'
                yield ev
        luot, usd = RK.tien_claude(dem0)
        yield {'type': 'done', 'luot': goi[0], 'usd': round(usd, 4), 'luot_claude': luot, 'model': giu['route'].used() if goi[0] and giu['route'] else ''}
    finally:
        dung.set()
        tho.shutdown(wait=False, cancel_futures=True)
        nguoi_giai.shutdown(wait=False, cancel_futures=True)


# ── tài liệu mới ─────────────────────────────────────────────────────────────
_SO_DE = re.compile(r'\s*[–—-]\s*Đề\s*(\d+)\s*$')


def so_de_ke(doc) -> int:
    """Đề gốc là Đề 1; số kế tiếp theo các tài liệu "… – Đề n" đã có trong Thư viện."""
    from core import db
    ten = RK.T.nfc(_SO_DE.sub('', doc.title or '')).strip()
    so = [int(m.group(1)) for d in db.list_documents() for t in [RK.T.nfc(d['title'])] if (m := _SO_DE.search(t)) and _SO_DE.sub('', t).strip() == ten]
    m = _SO_DE.search(doc.title or '')
    return max([1, *so, *([int(m.group(1))] if m else [])]) + 1


def _ma(dau) -> str:
    return f'{dau}_{str(uuid.uuid4())[:8]}'


def _anh(c) -> list:
    return [Image.from_dict(x) for x in c.get('images') or []]


def _cau_moi(c, q, ng, muc_do) -> Question:
    """Gói câu mới → câu của tài liệu. Không chép hình nào của câu gốc: hình (nếu có) là hình app vẽ theo số mới."""
    return Question(id=_ma('q'), number=q.number, text=c['text'], options=list(c['options']), sub_items=list(c['sub_items']), images=_anh(c), option_images=[[] for _ in c['options']],
                    correct_answer=RK.dap_an_moi(c, q.correct_answer), ai_solution=c['ai_solution'], show_solution=q.show_solution, kind=q.kind, answer_lines=q.answer_lines,
                    level_ai=muc_do, nguon_goc={**ng, 'goc': q.to_dict()})


def lap_de(doc, chon: dict, giu: dict = None, de_so=None) -> dict:
    """Tài liệu mới. chon: {uid: {'bam', 'hat_giong', 'khuon'}} các câu Thầy đã nhận (khuon: dấu của khuôn đã sinh ra câu Thầy đọc). giu: {uid: lí do} các mục giữ câu gốc.
    → {'document', 'doi', 'giu_nguyen', 'thieu_giai': số câu giữ nguyên mà đề gốc chưa có lời giải, 'bo': [câu bị trả về giữ nguyên vì không qua được C1],
    'nhac': [hai câu của đề mới có mệnh đề gần như trùng nhau]}."""
    from core.muc_do import collect
    moi = Document.from_dict(copy.deepcopy(doc.to_dict()))
    moi.id, moi.title = None, _SO_DE.sub('', doc.title or 'Tài liệu').strip() + f' – Đề {de_so or so_de_ke(doc)}'
    ds, thay, li_do, bo, doi = collect(doc), {}, {}, [], 0
    khac = {u['uid']: u for u in cac_muc(doc)}                             # câu có số viết bằng chữ: chạy không bật ô câu lí thuyết thì đi đường đổi số
    for u in cac_muc(doc, True):
        c, vi = None, (giu or {}).get(u['uid']) or u['vi'] or 'Thầy giữ câu gốc'
        x = (chon or {}).get(u['uid'])
        if x:
            if not isinstance(x, dict):
                raise TypeError('chon')
            u = next((y for y in (u, khac.get(u['uid'], u)) if y['goc'] and y['bam_goc'] == str(x.get('bam') or '').split('~')[0]), u)
            try:
                if not u['goc'] or u['bam_goc'] != str(x.get('bam') or '').split('~')[0]:
                    raise RK.T.LoiKhuon('câu gốc đã sửa sau khi tạo câu mới')
                c = RK.lay_cau(x['bam'], x['hat_giong'])
                if x.get('khuon') and x['khuon'] != c['nguon_goc']['khuon']:
                    raise RK.T.LoiKhuon('khuôn đã được viết lại sau khi Thầy xem câu mới')
                if (c['kiem'] or {}).get('kq') not in ('khop', 'nghi_van'):
                    raise RK.T.LoiKhuon('câu mới chưa qua lần giải lại')
                if any(y.get('giu') and (z['correct_answer'] or z['tham_khao'] or '') != (y['dap_an'] or '') for y, z in zip(c.get('nhom') or [], u['goc'].get('nhom') or [])):
                    raise RK.T.LoiKhuon('đáp án của câu gốc đã sửa sau khi tạo câu mới')
            except (RK.T.LoiKhuon, RK.T.LoiBo) as e:
                c, vi = None, str(e)
                bo.append(f'{u["ten"]}: {e}')
        if not c:
            li_do.update(dict.fromkeys(u['qids'], vi))
            continue
        doi += len(u['qids'])
        ng = {**c['nguon_goc'], 'kiem': c['kiem']['kq']}
        if c['type'] == 'nhom':
            g, chung = _ma('g'), u['goc']['dan'] + c['chung']                 # "trả lời Câu 5 và Câu 6": theo số câu của đề đang mở
            for n, (qid, y) in enumerate(zip(u['qids'], c['nhom'])):
                q = next(e['q'] for e in ds if e['q'].id == qid)
                z = _cau_moi(y, q, {**ng, **({'giu_nguyen': y['giu']} if y.get('giu') else {})}, RK.muc_do_chep(doc, qid, y, chung, ds, c['images']))
                z.group_id, z.shared_context, z.shared_images = g, chung if not n else '', _anh(c) if not n else []
                thay[qid] = z
        else:
            thay[u['uid']] = _cau_moi(c, u['e']['q'], ng, RK.muc_do_chep(doc, u['uid'], c, '', ds))
    nhom = {}
    for sec in moi.sections:
        sec.id = _ma('sec')
        for n, q in enumerate(sec.questions):
            if q.id in thay:
                sec.questions[n] = thay[q.id]
                continue
            q.nguon_goc = {'giu_nguyen': li_do[q.id]} if q.id in li_do else None
            q.id = _ma('q')
            if q.group_id:
                q.group_id = nhom.setdefault(q.group_id, _ma('g'))
    thieu = sum(q.id in li_do and ((q.ai_solution or '').strip() or '[AI không').startswith('[AI không') for s in doc.sections for q in s.questions)
    return {'document': moi.to_dict(), 'doi': doi, 'giu_nguyen': len(li_do), 'thieu_giai': thieu, 'bo': bo, 'nhac': _trung_y(moi)}


def _trung_y(doc) -> list:
    """Câu lí thuyết AI soạn riêng cho từng câu gốc nên hai câu của cùng một đề có thể gặp lại một mệnh đề: nhắc Thầy xem."""
    from core.dinh_tinh import TRUNG, _giong
    ds = [(f'{"Ví dụ" if q.kind else "Câu"} {q.number}' + (f' phần {n}' if len(doc.sections) > 1 else ''), bool((q.nguon_goc or {}).get('ly_thuyet')), [RK.T._bo_nhan(x) for x in [*(q.options or []), *(q.sub_items or [])] if len(x) > 30])
          for n, s in enumerate(doc.sections, 1) for q in s.questions]
    return [f'{a[0]} và {b[0]}: "{x[:80]}"' for i, b in enumerate(ds) for a in ds[:i] if a[1] or b[1]
            for x in [next((x for x in b[2] if any(_giong(x, y) >= TRUNG for y in a[2])), '')] if x]


def ghi_dung(ra: dict) -> None:
    """Đề đã lưu vào Thư viện: nhớ các bộ số đã dùng, để Đề sau không ra lại đúng câu ấy."""
    so = int(_SO_DE.search(ra['document']['title']).group(1))
    for b, h in {(n['bam'], n['hat_giong']) for s in ra['document']['sections'] for q in s['questions'] for n in [q.get('nguon_goc') or {}] if n.get('bam')}:
        RK.ghi_dung(b, h, so)
