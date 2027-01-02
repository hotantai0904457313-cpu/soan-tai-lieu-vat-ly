# -*- coding: utf-8 -*-
"""TỪ FILE WORD CÓ SẴN → bản gốc + Bản HS + Bản GV theo mẫu, GIỮ NGUYÊN công thức MathType / Equation và hình.

    bc = dung_tu_word('de.docx', 'thu_muc')
    bc['goc'], bc['hs'], bc['gv'], bc['pdf_hs'], bc['loi'] (bộ soát), bc['bo'], bc['ghi_chu']

Ba bước: quet_word (file Word → câu, phương án, lời giải… + kho khối) → bộ dàn trang sẵn có của gói (khung, kiểu
đoạn TL-*, dòng kẻ, đầu trang theo khối, bảng đáp án) với cây bút ButWord chép nguyên khối → tách bản, soát, PDF.
Không gọi AI, không qua LaTeX, không cần VPT. File gốc chỉ đọc.
"""
import os
import re
import unicodedata

from docx import Document as DocxDoc
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Mm
from docx.text.run import Run

from . import mau, _app
from .dung import _But, dung_tai_lieu, ten_file
from .khung import chu
from .kho_word import BAT, TAT, KHOI_RE, ButChep, bo_kieu, chi_chu, la_khoi, W_TBL
from .noi_dung import tieu_de_cua
from .quet_word import quet
from .tach import ten_kieu, tach_ban, _DUOI_VPT, _DUOI_BAN

_BAT = {v: k for k, v in BAT.items()}
_TAT = {v: k for k, v in TAT.items()}
HINH_NHO_CM = 1.0                               # hình thấp hơn mức này là ký hiệu chen trong dòng chữ
O_DS_MM = 15                                    # bề rộng dành cho ô □ Đ □ S ở lề phải
TU_KHOA = 'nguon=word'                          # ghi vào thuộc tính file: bộ tách biết để dọn phần liên kết thừa


class ButWord(_But):
    """Cây bút của đường Word: gặp ký tự đại diện thì chép khối gốc vào, chữ ghi đúng như file nguồn."""

    def __init__(self, d, tmp, kq):
        super().__init__(d, tmp)
        self.kq, self.kho = kq, kq.kho
        self.chep = ButChep(kq.kho, d.part)

    # ── thay hai chỗ của cây bút gốc ─────────────────────────────────────────
    def chuan(self, text) -> str:
        return text or ''

    def rong(self, text) -> float:
        mm = 0.0
        for c in bo_kieu(text):
            if la_khoi(c):
                k = self.kho[c]
                mm += min(k.rong, 6.0) * 10 + (1 if k.loai != 'chu' else 0)
            else:
                mm += 1.2 if c in ' .,;:il|' else 2.3
        return mm

    def du_dam(self, t) -> str:
        return t or ''

    # ── chữ trong một dòng ───────────────────────────────────────────────────
    def chu_thuong(self, p, text, co=None, **kw):
        bat, dem = set(), []

        def kieu():
            a = dict(kw)
            if 'b' in bat:
                a['dam'] = True
            if 'i' in bat:
                a['nghieng'] = True
            if 'u' in bat:
                a['gach'] = True
            return a

        def xa():
            if dem:
                chu(p.add_run(''.join(dem)), co=co, **kieu())
                dem.clear()

        for c in text or '':
            if c == '\u2060':                   # ký tự chặn của quet_word._chan_pa
                continue
            if c in _BAT:
                xa()
                bat.add(_BAT[c])
            elif c in _TAT:
                xa()
                bat.discard(_TAT[c])
            elif la_khoi(c):
                xa()
                k = self.kho[c]
                rong, cao = self.khung_hinh if self.khung_hinh and k.loai == 'hinh' else (None, None)
                self.chep.vao_doan(p, k, rong, cao)
                if k.loai == 'chu':
                    chu(Run(p._p[-1], p), co=co, **kieu())
            else:
                dem.append(c)
        xa()

    # ── chữ nhiều dòng: tách hình lớn và bảng ra đoạn riêng ──────────────────
    def _cat(self, dong: str) -> list:
        """Một dòng → [('chu', chuỗi) | ('hinh', [khối]) | ('bang', khối)] theo thứ tự."""
        ra, dem = [], []

        def xa():
            s = ''.join(dem)
            if bo_kieu(s).strip():
                ra.append(('chu', s.strip()))
            elif s and ra and ra[-1][0] == 'chu':
                ra[-1] = ('chu', ra[-1][1] + s.strip())     # dấu tắt đậm / nghiêng còn sót
            dem.clear()
        for c in dong:
            k = self.kho[c] if la_khoi(c) else None
            if k is not None and k.loai == 'bang':
                xa()
                ra.append(('bang', k))
            elif k is not None and k.loai == 'hinh' and (k.cao > HINH_NHO_CM or k.rong > 3.5 or not (k.cao or k.rong)):
                xa()
                if ra and ra[-1][0] == 'hinh':
                    ra[-1][1].append(k)
                else:
                    ra.append(('hinh', [k]))
            else:
                dem.append(c)
        xa()
        return ra

    def van_ban(self, text, kieu, lead=None, kieu_bang=None, dau_khung=False):
        ra = []
        gv = kieu in mau.KIEU_CHI_GV
        self.khung_hinh = None
        for dong in (text or '').split('\n'):
            for loai, nd in self._cat(dong):
                dau = dau_khung and not ra and lead is None
                if loai == 'bang':
                    self._bang(nd, kieu if gv else mau.K_DE, gv)
                    lead = None
                elif loai == 'hinh':
                    ra.append(self._hinh(nd, kieu if gv else mau.K_HINH, dau))
                    lead = None
                elif lead is not None:
                    lead.add_run(' ')
                    self.chu_thuong(lead, nd)
                    lead = None
                else:
                    p = self.doan(kieu, dau)
                    self.chu_thuong(p, nd)
                    ra.append(p)
        return ra

    def _hinh(self, ds, kieu, dau_khung=False):
        """Các hình đứng cạnh nhau trên một đoạn căn giữa: giữ đúng cỡ gốc, chỉ thu khi vượt khổ chữ."""
        p = self.doan(kieu, dau_khung)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        toi_da = ButChep.RONG_TOI_DA - (1.0 if self.vd or kieu in mau.KIEU_CHI_GV else 0)
        tong = sum(k.rong for k in ds)
        tl = min(1.0, (toi_da - 0.4 * (len(ds) - 1)) / tong) if tong else 1.0
        for i, k in enumerate(ds):
            if i:
                p.add_run('  ')
            self.chep.vao_doan(p, k, k.rong * tl if k.rong and tl < 1 else toi_da)
        return p

    def _bang(self, k, kieu, gv):
        body = self.d.element.body
        neo = self.doan(kieu)
        truoc = neo._p.getprevious()
        t = self.chep.bang(k, self.d.styles[kieu].style_id, chi_gv=gv)
        neo._p.addprevious(t)
        if truoc is not None and truoc.tag == W_TBL:        # hai bảng sát nhau sẽ bị Word nhập làm một
            t.addprevious(neo._p)
            neo.add_run(mau.PHIEN_BAN and '\u00a0')
        else:
            body.remove(neo._p)

    def ly_thuyet(self, text):
        for dong in (text or '').split('\n'):
            t = chi_chu(dong).strip()
            dam = bool(t) and dong.startswith(BAT['b']) and dong.rstrip().endswith(TAT['b']) and dong.count(BAT['b']) == 1
            if dam and len(t) <= 110 and not any(self.kho[c].loai in ('hinh', 'bang') for c in KHOI_RE.findall(dong)):
                p = self.doan(mau.K_VAN_BAN)
                self.chu_thuong(p, dong, mau_chu=mau.NAVY)
            else:
                self.van_ban(dong, mau.K_VAN_BAN)

    def phuong_an(self, c, nhan_list):
        ra = super().phuong_an(c, nhan_list)
        self.khung_hinh = None
        return ra

    def cac_y(self, c):
        self.khung_hinh = (6.0, 1.2)
        ra = super().cac_y(c)
        for p in ra:                            # chữ dừng trước ô □ Đ □ S (cách của mục lục Word), ý dài không đẩy ô ra ngoài lề
            p.paragraph_format.right_indent = Mm(O_DS_MM)
        self.khung_hinh = None
        return ra

    def bang_dap_an(self, caus, dem_muc_do, chua):
        for c in caus:
            c.phan = chi_chu(c.phan)
        return super().bang_dap_an(caus, dem_muc_do, chua)

    def truoc_bang_dap_an(self):
        """Lời giải trong file gốc không ghép được vào câu nào: in riêng, chỉ ở Bản GV."""
        if not self.kq.lg_roi:
            return
        p = self.doan(mau.K_BANG_DAP_AN)
        chu(p.add_run('PHẦN ĐÁP ÁN CỦA FILE GỐC CHƯA GHÉP ĐƯỢC VÀO CÂU NÀO'), dam=True, mau_chu=mau.AMBT)
        self.van_ban('\n'.join(self.kq.lg_roi), mau.K_BANG_DAP_AN)


# ── thông tin Thầy bổ sung ───────────────────────────────────────────────────

_NHAN_NGUON = re.compile(r'\s*[(\[]\s*(?:ID|Mã|SBT|SGK|VNA|HTT|\d+\s*:)[^)\]\n]*[)\]]\s*[.:]?\s*', re.I)
_MUC = {'NB': 'B', 'TH': 'H', 'VD': 'VD', 'VDC': 'VDC', 'B': 'B', 'H': 'H'}
_KHOA = {'stt', 'dap_an', 'muc_do', 'so_dong', 'loi_giai'}


def _cap_cau(doc) -> list:
    return [(s, q, n) for s in doc.sections for n, q in enumerate(s.questions, 1)]


def ap_bo_sung(kq, bo_sung) -> list:
    """bo_sung: {"muc_do_da_duyet": true, "cau": [{"stt": 5, "dap_an": "B", "muc_do": "TH" | {"a": "NB", …}, "so_dong": 6, "loi_giai": "…"}]} — stt là số
    thứ tự câu trong bảng `bang_cau(kq)` (số câu có thể lặp giữa các phần). → [(section, câu, {ý: mức})] mức độ
    cần ghi; chưa có "muc_do_da_duyet": true thì KHÔNG ghi mức nào. Sai khoá / sai stt → ValueError, không bỏ qua
    im lặng."""
    if isinstance(bo_sung, dict):
        la = set(bo_sung) - {'muc_do_da_duyet', 'cau'}
        if la:
            raise ValueError(f'Phần bổ sung có khoá lạ: {sorted(la)} (chỉ nhận muc_do_da_duyet, cau)')
        duyet, ds = bo_sung.get('muc_do_da_duyet') is True, bo_sung.get('cau') or []
    else:
        duyet, ds = False, bo_sung or []
    cap = _cap_cau(kq.doc)
    muc, loi = [], []
    for x in ds:
        la = set(x) - _KHOA
        if la:
            loi.append(f'khoá lạ {sorted(la)} (chỉ nhận {sorted(_KHOA)})')
        try:
            s, q, n = cap[int(x['stt']) - 1]
            if int(x['stt']) < 1:
                raise IndexError
        except (KeyError, IndexError, TypeError, ValueError):
            loi.append(f'stt {x.get("stt")!r} không có trong tài liệu ({len(cap)} câu)')
            continue
        if x.get('dap_an') not in (None, ''):
            v = str(x['dap_an']).strip()
            if q.kieu_quet == 'mcq' and not re.fullmatch('[A-D]', v.upper()):
                loi.append(f'stt {x["stt"]}: câu trắc nghiệm, đáp án phải là A, B, C hoặc D')
            elif q.kieu_quet == 'tf' and not re.fullmatch('[ĐS]{2,4}', v.upper()):
                loi.append(f'stt {x["stt"]}: câu Đúng–Sai, đáp án ghi dạng "ĐSĐS"')
            else:
                q.correct_answer = (v.upper() + '????')[:4] if q.kieu_quet == 'tf' else v.upper() if q.kieu_quet == 'mcq' else v
        if x.get('so_dong') is not None:
            q.answer_lines = int(x['so_dong'])
        if x.get('loi_giai'):
            t = _app.prepare_word_math(_app.clean_ctrl(str(x['loi_giai'])))
            q.ai_solution = re.sub(r'\*\*(.+?)\*\*', lambda m: BAT['b'] + m.group(1) + TAT['b'], t)
        if x.get('muc_do'):
            md = x['muc_do'] if isinstance(x['muc_do'], dict) else {'chung': x['muc_do']}
            muc.append((s, q, n, md))
    if muc and not duyet and not loi:
        kq.ghi_chu.append(f'{len(muc)} câu có mức độ đề xuất nhưng chưa in vì chờ Thầy duyệt ("muc_do_da_duyet": true)')
        muc = []
    if loi:
        raise ValueError('Phần bổ sung có lỗi: ' + '; '.join(loi))
    return muc


def _ghi_muc_do(muc: list, ghi_chu: list) -> int:
    """Mức độ ĐÃ ĐƯỢC THẦY DUYỆT → q.levels (kèm băm bản đề, đúng cách của app)."""
    n_ghi = 0
    for s, q, n, md in muc:
        kieu = _app.kind_for_level(s, q)
        if not kieu:
            continue
        lv = _app.plan_question(s, q, kieu, n)['lv']
        if lv['ids'] != ['chung'] and set(md) == {'chung'}:
            md = {i: md['chung'] for i in lv['ids']}
        for i, m in md.items():
            m = _MUC.get(str(m).strip().upper())
            if i in lv['ids'] and m:
                q.levels[i] = {'level': m, 'hash': lv['hash']}
                n_ghi += 1
            else:
                ghi_chu.append(f'Câu {q.number}: không ghi được mức độ {i!r}')
    return n_ghi


def bang_cau(kq) -> list:
    """Bảng soát cho người: mỗi câu một hàng {'stt', 'phan', 'nhan', 'loai', 'dap_an', 'muc_goc', 'loi_giai', 'hinh',
    'cong_thuc', 'de'}."""
    ra = []
    for i, ((s, q, _n), m) in enumerate(zip(_cap_cau(kq.doc), kq.muc), 1):
        tat = '\n'.join([q.shared_context or '', q.text, *q.options, *q.sub_items])
        van = kq.kho.van(tat)
        ra.append({'stt': i, 'phan': chi_chu(s.label)[:40], 'nhan': m.ten, 'loai': q.kieu_quet,
                   'dap_an': q.correct_answer.replace('?', '') if q.kieu_quet == 'tf' else q.correct_answer,
                   'muc_goc': getattr(q, 'muc_goc', '') or ''.join(getattr(q, 'muc_goc_y', {}).values()),
                   'loi_giai': bool(q.ai_solution), 'hinh': sum(l == 'hinh' for l, _ in van),
                   'cong_thuc': sum(l == 'cong_thuc' for l, _ in van),
                   'de': re.sub(r'\s+', ' ', kq.kho.doc(q.text))[:90]})
    return ra


# ── điều phối ────────────────────────────────────────────────────────────────

def _khoi_lop(kq, ten: str):
    """Khối lớp ghi trong file ("VẬT LÍ 12", "LỚP 11") hoặc tên file; không rõ → None."""
    chu_dau = ' '.join([ten, kq.tieu_de] + [c for _l, c in kq.bo[:40]] + [chi_chu(s.intro)[:300] for s in kq.doc.sections[:2]])
    m = re.search(r'(?:lớp|khối|v[ậạ]t\s*l[ýíi]|\blý|\blí|\bvl|\bl)\s*[-–:]?\s*(1[0-2])(?!\d)', unicodedata.normalize('NFC', chu_dau), re.I)
    return int(m.group(1)) if m else None


def mo_file(duong: str):
    if not os.path.isfile(duong):
        raise ValueError(f'Không thấy file: {duong}')
    if not duong.lower().endswith('.docx'):
        raise ValueError('Chỉ đọc được file .docx. File .doc: mở bằng Word rồi Lưu thành (Save As) .docx.')
    try:
        d = DocxDoc(duong)
    except PermissionError:
        raise ValueError('Word đang khoá file này — đóng file rồi chạy lại.') from None
    except Exception as e:
        raise ValueError(f'Không mở được file Word ({e.__class__.__name__}): file hỏng hoặc có mật khẩu.') from None
    if any(k.startswith('tl-') for k in ten_kieu(d).values()):
        raise ValueError('File này đã theo mẫu tài liệu của Thầy (có kiểu đoạn TL-*). Muốn tách bản thì dùng lệnh tách bản.')
    return d


def quet_file(duong: str):
    """Chỉ quét, không dựng — để xem trước / soát bảng câu."""
    return quet(mo_file(duong))


def dung_tu_word(duong: str, thu_muc: str, ten: str = None, *, tieu_de: str = None, khoi=None, muc_do_goc: bool = False,
                 bo_sung=None, bo_nhan_nguon: bool = False, pdf: bool = True, **kw) -> dict:
    """File Word có sẵn → 3 file theo mẫu + PDF Bản HS. kw: so_dong, so_dong_cau, danh_so, logo_chim, bang_dap_an.

    muc_do_goc=True: Thầy xác nhận các nhãn (NB)/(TH)/(VD)/(VDC) in sẵn trong file là mức đã duyệt → in ra. Mặc định
    KHÔNG in (nhãn trong file chỉ để đối chiếu)."""
    from .soat import soat_bo_ba, soat_giu_nguyen
    from .xuat_pdf import xuat_pdf
    d_nguon = mo_file(duong)
    kq = quet(d_nguon)
    if not kq.muc and not any(s.intro for s in kq.doc.sections):
        raise ValueError('Không đọc được nội dung nào trong file (file rỗng, hoặc toàn ảnh chụp).')
    if bo_nhan_nguon:
        for _s, q, _n in _cap_cau(kq.doc):
            m = _NHAN_NGUON.match(q.text)
            if m and not KHOI_RE.search(m.group(0)):
                kq.bo.append(('nhãn nguồn ở đầu câu', chi_chu(m.group(0)).strip()))
                q.text = q.text[m.end():]
    muc = ap_bo_sung(kq, bo_sung)
    if muc_do_goc:
        co = {id(q) for _s, q, _n, _m in muc}
        for s, q, n in _cap_cau(kq.doc):
            if id(q) in co:
                continue
            md = dict(getattr(q, 'muc_goc_y', None) or {})
            if getattr(q, 'muc_goc', '') and not md:
                md = {'chung': q.muc_goc}
            if md:
                muc.append((s, q, n, md))
    n_muc = _ghi_muc_do(muc, kq.ghi_chu)
    n_goc = sum(1 for _s, q, _n in _cap_cau(kq.doc) if getattr(q, 'muc_goc', '') or getattr(q, 'muc_goc_y', None))
    if n_goc and not n_muc:
        kq.ghi_chu.append(f'File gốc ghi sẵn mức độ ở {n_goc} câu — chưa in ra vì chưa được Thầy xác nhận')

    goc_ten = _DUOI_BAN.sub('', _DUOI_VPT.sub('', os.path.splitext(os.path.basename(duong))[0])).strip()
    td = tieu_de if tieu_de is not None else (re.sub(r'\.docx?$', '', kq.tieu_de, flags=re.I) or ('' if re.fullmatch(r'[0-9a-fA-F_\-]{8,}', goc_ten) else goc_ten))
    kq.doc.title = td
    kq.doc.grade = khoi or _khoi_lop(kq, goc_ten)
    ten = ten_file(ten or td or tieu_de_cua(kq.doc))
    os.makedirs(thu_muc, exist_ok=True)
    goc = os.path.join(thu_muc, f'{ten} - Bản gốc.docx')
    if os.path.abspath(goc).lower() == os.path.abspath(duong).lower():
        raise ValueError('Thư mục lưu trùng chỗ file gốc và trùng tên — chọn thư mục khác.')
    but = []

    def tao(d, tmp):
        but.append(ButWord(d, tmp, kq))
        return but[0]
    bc = dung_tai_lieu(kq.doc, goc, tieu_de=(td or None) if tieu_de is None else tieu_de, khoi=khoi, tao_but=tao, tu_khoa=TU_KHOA, **kw)
    t = tach_ban(goc, thu_muc, ten=ten)
    bc.update({'goc': goc, 'hs': t['hs'], 'gv': t['gv'], 'tach': t})
    bc['loi'] = soat_giu_nguyen(kq, d_nguon, goc, t['hs'], t['gv'], **{k: v for k, v in kw.items() if k in ('danh_so',)})
    bc['loi'] += [f'Phần liên kết hỏng trong file gốc: {x}' for x in sorted(set(but[0].chep.loi))]
    bc['loi'] += soat_bo_ba(goc, t['hs'], t['gv'], bc['chi_tiet'], cong_thuc=False)
    n_dola = sum(1 for _s, q, _n in _cap_cau(kq.doc) if re.search(r'\$[^$\n]+\$', '\n'.join([q.text, *q.options, *q.sub_items, q.ai_solution])))
    if n_dola:
        kq.ghi_chu.append(f'{n_dola} câu còn công thức gõ dạng $…$ → chạy VPT / AIOMT trên Bản gốc rồi tách bản lại')
    van = [v for k in kq.kho.khoi.values() if not getattr(k, 'loai_bo', False) for v in k.van]
    bc.update({'bo': kq.bo, 'cau': bang_cau(kq), 'cong_thuc': sum(l == 'cong_thuc' for l, _ in van),
               'hinh': sum(l == 'hinh' for l, _ in van), 'khoi_bo': list(kq.kho.bo), 'lg_roi': len(kq.lg_roi),
               'con_dola': n_dola, 'nguon': duong})
    bc['ghi_chu'] = list(bc.get('ghi_chu') or []) + kq.ghi_chu
    bc['pdf_hs'], bc['pdf_loi'], bc['doc_san'] = None, '', None
    if pdf:
        from .doc_san import BanNhap, gan_doc_san
        ra = os.path.splitext(t['hs'])[0] + '.pdf'
        nhap = BanNhap(t['hs'])
        try:
            r = xuat_pdf(t['hs'], ra)
            if r['ok']:
                bc['doc_san'] = gan_doc_san(t['hs'], ra, kq.doc.grade, nhap)    # app nhập PDF này khỏi cho AI đọc lại
        finally:
            nhap.dong()
        bc['pdf_hs'], bc['pdf_loi'], bc['so_trang_hs'] = (ra if r['ok'] else None), r['loi'], r.get('so_trang')
    return bc
