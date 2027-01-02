# -*- coding: utf-8 -*-
"""Tài liệu của app (core.document_model.Document) → danh sách KHỐI đã sắp sẵn để dàn trang.

Thuần: không ghi file, không gọi AI. Mọi quyết định về nội dung nằm ở đây (dung.py chỉ vẽ):

N1  NHÓM LỚN. Phần lý thuyết (is_theory / type 'ly_thuyet') và phần chỉ toàn ví dụ đứng ngay sau lý
    thuyết → nhóm "LÝ THUYẾT"; phần có câu hỏi → nhóm "BÀI TẬP". Mỗi lần đổi nhóm in một thanh mục lớn
    đánh số La Mã (I LÝ THUYẾT, II BÀI TẬP…). Tài liệu KHÔNG có phần lý thuyết nào (đề kiểm tra) → không
    in thanh mục lớn. Phần chỉ có chữ đứng trước mọi thứ (tên đề, thời gian làm bài) → in trơn.
N2  TIÊU MỤC = nhãn của phần: "Dạng 1. Tên dạng" (chữ "Dạng 1." tô xanh) hoặc nhãn bất kỳ. Nhãn chỉ là
    "LÝ THUYẾT" / "BÀI TẬP" / "NỘI DUNG KHÁC" trùng với thanh mục lớn → không in lại.
N3  LỜI DẪN của phần mở đầu bằng "Phương pháp" → khung Phương pháp; còn lại → đoạn văn.
N4  LOẠI CÂU. Phần đã ghi loại (trắc nghiệm / đúng–sai / trả lời ngắn / tự luận) → theo phần. Phần lẫn
    lộn (Dạng 1 có cả ba loại): có ≥ 2 phương án → trắc nghiệm; có ≥ 2 ý → đúng–sai nếu đã có đáp án
    Đ/S hoặc đủ 4 ý dạng khẳng định, ngược lại là tự luận nhiều ý; còn lại → trả lời ngắn nếu Thầy đã
    ghi đáp án số, không thì tự luận.
N5  ĐÁP ÁN lấy đúng cách của bảng soát Azota (core.azota_export): Thầy chọn tay thắng lời giải AI;
    không xác định được → để trống, KHÔNG đoán.
N6  SỐ DÒNG CHẤM của một câu: đặt riêng cho câu (so_dong_cau[id] hoặc q.answer_lines) → mặc định theo
    loại (so_dong) → mặc định của tài liệu (doc.answer_lines_default) → mau.SO_DONG_MAC_DINH.
    0 = không có dòng.
N7  MỨC ĐỘ (NB / TH / VD / VDC) in trên từng câu ở CẢ hai bản. Mặc định chỉ in mức THẦY ĐÃ DUYỆT còn
    hiệu lực (core.muc_do — sửa đề thì mức cũ hết hiệu lực); muc_do='ca_ai' in thêm đề xuất AI còn
    khớp bản đề cho ý chưa duyệt; muc_do='khong' bỏ hẳn. Băm nội dung tính đúng như bảng Azota.
N8  ĐÁNH SỐ: 'giu' (mặc định — mau.DANH_SO_MAC_DINH, Thầy chốt 24/12/2026: căn cứ tài liệu gốc) — in
    đúng số câu / số ví dụ đang có trong tài liệu (q.number), không đánh lại; câu thiếu số mới dùng số
    thứ tự. 'theo_phan' — mỗi phần / Dạng đánh lại từ 1; 'lien_tuc' — Câu 1, 2, 3… suốt tài liệu. Ví dụ
    đánh số riêng với câu. Số câu lặp lại giữa các phần → bảng đáp án cuối Bản GV ghi theo từng phần.
N9  CÂU GHÉP: dữ liệu + hình dùng chung in MỘT lần trước câu đầu nhóm (tài liệu không trộn câu).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from . import mau

_DANG_RE = re.compile(r'^\s*\**\s*(d[ạa]ng\s*(?:to[áa]n\s*)?\d+)\s*\**\s*[.:\-–]?\s*\**\s*(.*?)\s*\**\s*$', re.I | re.S)
_PP_RE = re.compile(r'^\s*\**\s*(ph[ưu][ơo]ng\s*ph[áa]p(?:\s*gi[ảa]i)?)\s*\**\s*[.:\-–]?\s*\**\s*', re.I)
_CHI_LY_THUYET = re.compile(
    r'^\W*(?:(?:ph[ầa]n\s*)?[ivx\d]+\W+|[a-d]\W+)?(?:t[óo]m\s*t[ắa]t\s*)?(?:l[ýyí]\s*thuy[ếe]t|ki[ếe]n\s*th[ứu]c)'
    r'(?:\s*(?:tr[ọo]ng\s*t[âa]m|c[ầa]n\s*(?:nh[ớo]|n[ắa]m|ghi\s*nh[ớo])|c[ơo]\s*b[ảa]n))?\W*$', re.I)
_CHI_BAI_TAP = re.compile(
    r'^\W*(?:(?:ph[ầa]n\s*)?[ivx\d]+\W+|[a-d]\W+)?(?:b[àa]i\s*t[ậa]p|n[ộo]i\s*dung\s*kh[áa]c)'
    r'(?:\s*(?:v[ậa]n\s*d[ụu]ng|t[ựu]\s*luy[ệe]n|r[èe]n\s*luy[ệe]n))?\W*$', re.I)
_Y_LA_CAU_HOI = re.compile(r'\?\s*$|^\W*(?:t[íi]nh|x[áa]c\s*[đd][ịi]nh|t[ìi]m|vi[ếe]t|v[ẽe]|h[ãa]y|gi[ảa]i\s*th[íi]ch|'
                           r'ch[ứu]ng\s*minh|n[êe]u|so\s*s[áa]nh|l[ậa]p|cho\s*bi[ếe]t)\b', re.I)
_SO_RE = re.compile(r'^[-−]?\d+(?:[.,]\d+)*$')
_KIEU_PHAN = {'trac_nghiem_lua_chon': 'mcq', 'dung_sai': 'tf', 'tra_loi_ngan': 'short', 'tu_luan': 'essay'}


@dataclass
class Cau:
    """Một câu / ví dụ đã chuẩn bị xong để vẽ."""
    q: object
    kind: str                        # 'mcq' | 'tf' | 'short' | 'essay'
    vi_du: bool
    so: int
    nhan: str                        # 'Câu 3' | 'Ví dụ 1'
    de: str
    muc: list                        # [(chữ, [hình])] — phương án (mcq) hoặc ý (tf)
    dap_an: object                   # 'B' | [True, False, None, True] | '2,5' | ''
    loi_giai: str
    so_dong: int
    muc_do: dict = field(default_factory=dict)      # {'chung': 'NB'} | {'a': 'TH', …}
    chua_duyet: int = 0              # số ý chưa có mức được in
    du_lieu_chung: str = ''
    hinh_chung: list = field(default_factory=list)
    hinh_giai: list = field(default_factory=list)   # hình của lời giải: chỉ Bản GV
    hinh: list = field(default_factory=list)
    phan: str = ''                   # tên gọn của phần chứa câu ('Dạng 1', 'Phần II') — cho bảng đáp án
    lv: dict = None                  # thông tin mức độ của core.muc_do.row_info (băm, đã duyệt, AI) — cho app
    nhan_goc: str = ''               # nhãn mức độ in sẵn trong đề gốc ('TH') — chỉ để đối chiếu
    so_in: str = ''                  # số in nguyên văn khi không phải số trơn ("1.5" — file Word có sẵn)

    @property
    def co_dap_an(self) -> bool:
        if self.kind == 'tf':
            return any(v is not None for v in (self.dap_an or []))
        return bool(self.dap_an)

    def chu_dap_an(self) -> str:
        """'B' · 'a) Đ · b) S · c) ?' · '2,5' — chữ in sau "Đáp án:"."""
        if not self.co_dap_an:
            return ''
        if self.kind == 'tf':
            n = max(len(self.muc), 1)
            return ' · '.join(f'{"abcd"[i]}) ' + ('?' if v is None else 'Đ' if v else 'S')
                              for i, v in enumerate(list(self.dap_an)[:min(4, n)]))
        return str(self.dap_an)

    def ma_dap_an(self) -> str:
        """Dạng gọn cho bảng đáp án: 'B' · 'ĐSĐĐ' · '2,5'."""
        if not self.co_dap_an:
            return ''
        if self.kind == 'tf':
            n = max(len(self.muc), 1)
            return ''.join('?' if v is None else 'Đ' if v else 'S' for v in list(self.dap_an)[:min(4, n)])
        return str(self.dap_an)


def uoc_so_dong(loi_giai: str) -> int:
    """Ước số dòng chấm từ lời giải (không gọi AI): số dòng in × 1,7 (chữ viết tay rộng hơn chữ in)."""
    from ._app import latex_to_plain
    s = latex_to_plain(loi_giai or '').strip()
    if not s:
        return 0
    dong_in = sum(max(1, math.ceil(len(ln.strip()) / 95)) for ln in s.split('\n') if ln.strip())
    return max(1, min(12, math.ceil(dong_in * 1.7)))


def so_dong_mac_dinh(doc=None, so_dong=None) -> dict:
    """N6: mặc định theo loại câu = mẫu ← mặc định của tài liệu ← tham số so_dong (bên phải thắng)."""
    ra = dict(mau.SO_DONG_MAC_DINH)
    for nguon in (getattr(doc, 'answer_lines_default', None), so_dong):
        for k, v in (nguon or {}).items():
            try:
                if k in ra and v is not None and v != '':
                    ra[k] = max(0, min(mau.SO_DONG_TOI_DA, int(v)))
            except (TypeError, ValueError):
                pass
    return ra


def _so_dong(q, kind, vi_du, mac_dinh, so_dong_cau) -> int:
    v = (so_dong_cau or {}).get(getattr(q, 'id', None))
    if v is None:
        v = getattr(q, 'answer_lines', None)
    if v is None or v == '':
        v = mac_dinh.get('vi_du' if vi_du else kind, 0)
    try:
        v = int(v)
    except (TypeError, ValueError):
        v = 0
    return max(0, min(mau.SO_DONG_TOI_DA, v))


def _kieu_cau(sec, q) -> str:
    """N4. Câu lấy từ file Word có sẵn đã được quet_word định loại (q.kieu_quet)."""
    if getattr(q, 'kieu_quet', ''):
        return q.kieu_quet
    if sec.type in _KIEU_PHAN and not sec.is_theory:
        return _KIEU_PHAN[sec.type]
    from ._app import split_options_from_text, manual_tf, ai_tf
    opts = split_options_from_text(q.text, q.options)[1]
    if len(opts) >= 2:
        return 'mcq'
    subs = [s for s in (q.sub_items or []) if (s or '').strip()]
    if len(subs) >= 2:
        if manual_tf(q.correct_answer) or any(v is not None for v in ai_tf(q.ai_solution)):
            return 'tf'
        if len(subs) == 4 and not any(_Y_LA_CAU_HOI.search(re.sub(r'^\s*\**[a-d]\s*[.)]\**\s*', '', s)) for s in subs):
            return 'tf'
        return 'essay'
    ca = (q.correct_answer or '').strip().replace(' ', '')
    return 'short' if ca and _SO_RE.match(ca) else 'essay'


def _muc_do(it_az, che_do: str) -> tuple:
    """N7 → ({ý: mã in}, số ý chưa có mức)."""
    if che_do == 'khong' or not it_az:
        return {}, 0
    lv = it_az.get('lv') or {}
    ra = {i: mau.MA_MUC_DO[m] for i, m in (lv.get('approved') or {}).items() if m in mau.MA_MUC_DO}
    if che_do == 'ca_ai' and lv.get('ai_fresh') and isinstance(lv.get('ai'), dict):
        for x in lv['ai'].get('items') or []:
            i, m = x.get('item'), x.get('level')
            if i in (lv.get('ids') or []) and i not in ra and m in mau.MA_MUC_DO:
                ra[i] = mau.MA_MUC_DO[m]
    return ra, sum(1 for i in (lv.get('ids') or []) if i not in ra)


def _so_goc(q) -> int:
    """Số câu đang có trong tài liệu (q.number: số, hoặc chuỗi số do editor ghi) — không hợp lệ → 0."""
    try:
        v = int(str(getattr(q, 'number', '')).strip())
    except (TypeError, ValueError):
        return 0
    return v if v > 0 else 0


def _la_vi_du(q) -> bool:
    return getattr(q, 'kind', '') == 'vi_du'


def _nhom(sec, truoc):
    """N1 → 'ly_thuyet' | 'bai_tap' | 'mo_dau'."""
    if sec.is_theory or sec.type == 'ly_thuyet':
        return 'ly_thuyet'
    if not sec.questions:
        return truoc or 'mo_dau'
    if truoc == 'ly_thuyet' and all(_la_vi_du(q) for q in sec.questions):
        return 'ly_thuyet'
    return 'bai_tap'


def _tieu_muc(label: str, nhom: str, co_thanh: bool):
    """N2 → None | {'dau': 'Dạng 1.', 'ten': '…'}."""
    lab = re.sub(r'\s+', ' ', (label or '').replace('**', '')).strip()
    if not lab:
        return None
    if co_thanh and ((nhom == 'ly_thuyet' and _CHI_LY_THUYET.match(lab)) or
                     (nhom == 'bai_tap' and _CHI_BAI_TAP.match(lab))):
        return None
    if lab.upper() == 'NỘI DUNG KHÁC':
        return None
    m = _DANG_RE.match(lab)
    if m:
        dau = re.sub(r'\s+', ' ', m.group(1)).strip()
        return {'dau': dau[0].upper() + dau[1:].lower() + '.', 'ten': m.group(2).strip()}
    return {'dau': '', 'ten': lab}


def _ten_phan(tm, thu_tu: int) -> str:
    """Tên gọn của một phần cho bảng đáp án: 'Dạng 1' · 'Phần II' · nhãn cắt ngắn · 'Phần n'."""
    if tm and tm.get('dau'):
        return tm['dau'].rstrip('.')
    lab = (tm or {}).get('ten') or ''
    m = re.match(r'^\s*ph[ầa]n\s+([ivxlc]+|\d+)\b', lab, re.I)
    if m:
        return 'Phần ' + m.group(1).upper()
    return (lab[:30].rstrip(' .:–-') if lab else '') or f'Phần {thu_tu}'


def lap_khoi(doc, so_dong=None, so_dong_cau=None, danh_so: str = None, muc_do: str = 'duyet',
             muc_lon=None) -> dict:
    """→ {'khoi': [...], 'cau': [Cau…], 'ghi_chu': [...]}. khoi: dict có khoá 'loai' ∈
    'muc_lon' | 'tieu_muc' | 'phuong_phap' | 'van_ban' | 'hinh' | 'cau'."""
    from ._app import plan_question, group_leader, img_missing
    secs = [s for s in (doc.sections or [])
            if s.questions or (s.intro or '').strip() or s.images or (s.label or '').strip()]
    nhoms, truoc = [], None
    for s in secs:
        truoc = _nhom(s, truoc if truoc != 'mo_dau' else None)
        nhoms.append(truoc)
    co_thanh = ('ly_thuyet' in nhoms) if muc_lon is None else bool(muc_lon)
    danh_so = danh_so or mau.DANH_SO_MAC_DINH
    mac_dinh = so_dong_mac_dinh(doc, so_dong)

    khoi, caus, ghi_chu = [], [], []
    so_cau = so_vd = so_muc = so_phan = 0
    nhom_truoc, ten_phan = None, ''
    for sec, nhom in zip(secs, nhoms):
        if co_thanh and nhom in ('ly_thuyet', 'bai_tap') and nhom != nhom_truoc:
            so_la_ma = mau.SO_LA_MA[so_muc] if so_muc < len(mau.SO_LA_MA) else str(so_muc + 1)
            khoi.append({'loai': 'muc_lon', 'so': so_la_ma,
                         'ten': 'LÝ THUYẾT' if nhom == 'ly_thuyet' else 'BÀI TẬP'})
            so_muc += 1
        nhom_truoc = nhom
        tm = _tieu_muc(sec.label, nhom, co_thanh)
        if tm:
            khoi.append({'loai': 'tieu_muc', **tm})
        intro = (sec.intro or '').strip()
        if intro:
            m = _PP_RE.match(intro) if nhom != 'ly_thuyet' else None
            if m:
                khoi.append({'loai': 'phuong_phap', 'text': intro[m.end():].strip()})
            else:
                khoi.append({'loai': 'van_ban', 'text': intro, 'ly_thuyet': nhom == 'ly_thuyet'})
        if sec.images:
            khoi.append({'loai': 'hinh', 'hinh': list(sec.images)})

        if not getattr(sec, 'noi_tiep', False):         # phần nối tiếp: chữ xen giữa hai câu của cùng một phần
            if danh_so == 'theo_phan':
                so_cau = 0
            if any(not _la_vi_du(q) for q in sec.questions):
                so_phan += 1
            ten_phan = _ten_phan(tm, so_phan)
        for n, q in enumerate(sec.questions, 1):
            vd = _la_vi_du(q)
            kind = _kieu_cau(sec, q)
            it = plan_question(sec, q, kind, n)
            goc = _so_goc(q) if danh_so == 'giu' else 0
            if vd:
                so_vd += 1
                so = goc or so_vd
                nhan = f'Ví dụ {so}'
            else:
                so_cau += 1
                so = goc or so_cau
                nhan = f'{getattr(q, "tien_to", "") or "Câu"} {so}'
            so_in = getattr(q, 'so_in', '') if danh_so == 'giu' else ''
            if so_in:
                nhan = f'{nhan.rsplit(" ", 1)[0]} {so_in}'
            md, chua = _muc_do(it if it['lv'] else None, muc_do)      # cùng băm với core.muc_do.collect
            dau_nhom = group_leader(sec, q) is q
            c = Cau(q=q, kind=kind, vi_du=vd, so=so, nhan=nhan, de=(it['text'] or '').strip(),
                    muc=list(it['items'][:4]) if kind in ('mcq', 'tf') else [],
                    dap_an=it['answer'] if kind != 'essay' else '',
                    loi_giai=(q.ai_solution or '').strip(),
                    so_dong=_so_dong(q, kind, vd, mac_dinh, so_dong_cau),
                    muc_do=md, chua_duyet=chua,
                    du_lieu_chung=(it['ctx'] or '').strip() if dau_nhom else '',
                    hinh_chung=list(it['ctx_imgs']) if dau_nhom else [],
                    hinh=list(q.images or []), phan=ten_phan,
                    hinh_giai=list(getattr(q, 'solution_images', None) or []),
                    lv=it['lv'], so_in=so_in, nhan_goc=(it['src_level'] or '') if it['lv'] else '')
            caus.append(c)
            khoi.append({'loai': 'cau', 'cau': c})
            thieu = [im.filename or '?' for im in c.hinh + c.hinh_chung + c.hinh_giai + [x for _, l in c.muc for x in l]
                     if img_missing(im)]
            if thieu:
                ghi_chu.append(f'{nhan}: thiếu file hình ' + ', '.join(thieu))
            if not c.de and not c.hinh and not c.du_lieu_chung:
                ghi_chu.append(f'{nhan}: không có nội dung đề')
    return {'khoi': khoi, 'cau': caus, 'ghi_chu': ghi_chu, 'co_thanh': co_thanh,
            'danh_so': danh_so, 'so_dong_mac_dinh': mac_dinh}


def xem_truoc(doc, so_dong=None, danh_so=None, muc_do: str = 'duyet') -> dict:
    """Bảng xem trước cho app (không ghi file): mỗi câu sẽ in nhãn gì, mấy dòng kẻ, đáp án, mức độ.

    'cau': [{id, nhan, kind, vi_du, phan, so_dong, dat_rieng, uoc, co_loi_giai, dap_an, muc_do, lv,
    nhan_goc}] — lv là thông tin mức độ của core.muc_do (băm bản đề, mức Thầy duyệt còn hiệu lực, mức
    duyệt cho bản đề cũ, đề xuất AI); None = câu không xét mức độ (ví dụ trong phần lý thuyết)."""
    kh = lap_khoi(doc, so_dong=so_dong, danh_so=danh_so, muc_do=muc_do)
    hang = []
    dem = {m: 0 for m in ('NB', 'TH', 'VD', 'VDC')}
    n_y = n_duyet = n_cu = n_ai = 0
    for c in kh['cau']:
        rieng = getattr(c.q, 'answer_lines', None)
        lv = c.lv
        if lv:
            n_y += len(lv['ids'])
            for i in lv['ids']:
                m = (lv.get('approved') or {}).get(i)
                if m in mau.MA_MUC_DO:
                    dem[mau.MA_MUC_DO[m]] += 1
                    n_duyet += 1
                elif i in (lv.get('stale') or {}):
                    n_cu += 1
            if lv.get('ai_fresh') and isinstance(lv.get('ai'), dict):
                n_ai += sum(1 for x in lv['ai'].get('items') or []
                            if x.get('level') and x.get('item') in lv['ids']
                            and x.get('item') not in (lv.get('approved') or {}))
        hang.append({'id': getattr(c.q, 'id', ''), 'nhan': c.nhan, 'kind': c.kind, 'vi_du': c.vi_du,
                     'phan': c.phan, 'so_dong': c.so_dong, 'dat_rieng': rieng is not None and rieng != '',
                     'uoc': uoc_so_dong(c.loi_giai), 'co_loi_giai': bool(c.loi_giai),
                     'dap_an': c.ma_dap_an(), 'muc_do': dict(c.muc_do), 'lv': lv, 'nhan_goc': c.nhan_goc})
    cau = [c for c in kh['cau'] if not c.vi_du]
    return {'cau': hang, 'ghi_chu': kh['ghi_chu'], 'danh_so': kh['danh_so'],
            'so_dong_mac_dinh': kh['so_dong_mac_dinh'], 'so_dong_mau': dict(mau.SO_DONG_MAC_DINH),
            'so_dong_toi_da': mau.SO_DONG_TOI_DA,
            'so_cau': len(cau), 'so_vi_du': len(kh['cau']) - len(cau),
            'dong_cham': sum(c.so_dong for c in kh['cau']),
            'co_loi_giai': sum(1 for c in cau if c.loi_giai), 'co_dap_an': sum(1 for c in cau if c.co_dap_an),
            'can_dap_an': sum(1 for c in cau if c.kind != 'essay'),
            'muc_do': {'dem': dem, 'so_y': n_y, 'da_duyet': n_duyet, 'duyet_ban_cu': n_cu, 'ai_cho_duyet': n_ai}}


def khoi_cua(doc, khoi=None):
    """Khối lớp cho đầu trang: tham số > Document.grade > None (chữ "VẬT LÍ", hình nguyên tử)."""
    for v in (khoi, getattr(doc, 'grade', None)):
        try:
            v = int(v)
        except (TypeError, ValueError):
            continue
        if v in (10, 11, 12):
            return v
    return None


def tieu_de_cua(doc, tieu_de=None) -> str:
    t = (tieu_de if tieu_de is not None else (doc.title or '')).strip()
    if not t or t == 'Tài liệu mới' or re.fullmatch(r'[0-9a-fA-F_\-]{8,}', t):
        return 'TÀI LIỆU BÀI TẬP'
    from ._app import viet_hoa
    return viet_hoa(t) if tieu_de is None else t
