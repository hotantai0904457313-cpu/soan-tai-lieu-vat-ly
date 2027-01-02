# -*- coding: utf-8 -*-
"""DỰNG file Word "bản gốc 2-trong-1" của tài liệu bài tập – đề cương (mẫu phương án A đã duyệt).

Bản gốc chứa CẢ dòng chấm (kiểu đoạn TL-DongCham…) LẪN lời giải (TL-LoiGiai…). Thầy chạy VPT / AIOMT
một lần trên bản gốc, rồi tai_lieu.tach tách ra Bản học sinh và Bản giáo viên bằng cách xoá nguyên
đoạn theo kiểu đoạn — không đụng tới công thức.

Thứ tự các đoạn của MỘT câu trong bản gốc:
    [dữ liệu chung + hình chung]            (chỉ câu đầu nhóm câu ghép)
    Câu n (NB). đề …                         TL-Cau / TL-De / TL-Hinh
    A. …   B. …   C. …   D. …                TL-PhuongAn      | a) … □ Đ □ S      TL-Y
    Đáp án: □□□□                             TL-ODapAn        (chỉ Bản HS — câu trả lời ngắn)
    ……………………………………  × N                      TL-DongCham      (chỉ Bản HS)
    Đáp án: B. Lời giải. …                   TL-LoiGiai       (chỉ Bản GV)
"""
import os
import re
import shutil
import tempfile

from docx import Document as DocxDoc
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt

from . import mau, khung, _app
from .khung import chu, dat_vien, thanh, thut_thanh, vien_dong_cham
from .noi_dung import lap_khoi, khoi_cua, tieu_de_cua

_MATH = re.compile(r'(\$\$[^$]+?\$\$|\$[^$\n]+?\$)')
# Đầu mục lý thuyết: "1. Phương trình dao động điều hoà:" (in đậm xanh phần này)
_DAU_MUC = re.compile(r'^\s*\**\s*((?:\d{1,2}|[IVX]{1,4})\s*[.)]\s+[^:$\n]{2,80}:)\s*\**\s*')
_DONG_TIEU_DE = re.compile(r'^\s*\**\s*(?:\d{1,2}|[IVX]{1,4})\s*[.)]\s+\S[^$\n]{0,78}[^.;,$\s]\s*\**\s*$')
_CHIP = re.compile(r'\s*(\$[^$\n]+?\$)\s*[;,]?')
NBSP = '\u00a0'


def _rong_mm(text: str) -> float:
    """Bề rộng ước lượng (mm, Times New Roman 12) của một phương án."""
    s = _MATH.sub(lambda m: _app.latex_to_plain(m.group(0)), text or '')
    return len(s.replace('**', '')) * 2.1


def _hinh_rong_cm(img, max_w: float, max_h: float) -> float:
    w, h = getattr(img, 'width', 0), getattr(img, 'height', 0)
    if w and h:
        if getattr(img, 'mo_ta', None):                  # hình app tự vẽ ở 300 dpi: không phóng to hơn cỡ thật
            max_w = min(max_w, w / 300 * 2.54)
        return max(1.0, min(max_w, max_h * w / h))
    return max_w


class _But:
    """Cây bút viết từng khối vào file Word."""

    def __init__(self, d, tmp):
        self.d, self.tmp = d, tmp
        self.hinh_can = self.hinh_co = 0
        self.vd = False                     # đang ở trong khung ví dụ (thanh vàng bên trái)
        self.khung_hinh = None              # (rộng, cao) cm tối đa của hình nằm trong dòng (đường Word có sẵn)

    # ── hai chỗ đường Word có sẵn (tu_word.py) thay bằng cách của nó ─────────
    def chuan(self, text) -> str:
        """Chuẩn hoá chữ trước khi ghi: công thức LaTeX $…$ đi qua luật chung của app."""
        return _app.prepare_word_math(_app.clean_ctrl(text or ''))

    def rong(self, text) -> float:
        return _rong_mm(text)

    def truoc_bang_dap_an(self):
        """Chỗ ghi thêm khối chỉ-Bản-GV ở cuối tài liệu."""

    # ── đoạn + chữ ───────────────────────────────────────────────────────────
    def doan(self, kieu, dau_khung: bool = False):
        # Nhớ tên kiểu → mã kiểu: python-docx quét lại mọi kiểu của file (file nguồn có khi ~2.000 kiểu) ở mỗi đoạn
        nho = self.__dict__.setdefault('_ma_kieu', {})
        if kieu not in nho:
            nho[kieu] = self.d.part.get_style_id(kieu, WD_STYLE_TYPE.PARAGRAPH)
        p = self.d.add_paragraph()
        p._p.style = nho[kieu]
        if self.vd:
            self._khung_vd(p, kieu, dau_khung)
        return p

    def _khung_vd(self, p, kieu, dau_khung):
        """Đoạn nằm trong ví dụ: thanh vàng liền mạch bên trái. Mọi đoạn cùng một vị trí thanh; đoạn
        thụt sâu hơn (phương án, ý) thì nới khoảng cách thanh–chữ thay vì dời thanh."""
        sau = mau.THUT_PA_PT if kieu in (mau.K_PHUONG_AN, mau.K_Y, mau.K_O_DAP_AN) else 0
        t = thut_thanh()
        canh = {'left': ('single', round(mau.THANH_PT * 8), mau.THANH_CACH_PT + round(sau), mau.AMB)}
        if kieu == mau.K_DONG_CHAM:
            canh.update(vien_dong_cham())
        dat_vien(p, canh)
        pf = p.paragraph_format
        pf.left_indent = Pt(t + round(sau))
        if not dau_khung:
            pf.space_before = Pt(0)         # không hở thanh giữa các đoạn của cùng một ví dụ
        pf.space_after = Pt(0)

    def chu_thuong(self, p, text, co=None, **kw):
        """Một dòng: $…$ giữ NGUYÊN VĂN (VPT / AIOMT chuyển), ngoài công thức xử lý **đậm** / *nghiêng*."""
        def sf(r, bold=False, italic=False, size=None):
            a = dict(kw)
            if bold:
                a['dam'] = True
            if italic:
                a['nghieng'] = True
            return chu(r, co=co, **a)
        for part in _MATH.split(_app.chia_dam(text)):
            if not part:
                continue
            if part.startswith('$') and part.endswith('$') and len(part) > 2:
                chu(p.add_run(part), co=co, **kw)
            else:
                _app.add_md_runs(p, part, co, sf)

    def du_dam(self, t) -> str:
        """Dấu chữ đậm bị lẻ sau khi bỏ nhãn phương án. Cây bút ButWord chép nguyên văn file Word nên thay bằng hàm không làm gì."""
        return _app.du_dam(t or '')

    def van_ban(self, text, kieu, lead=None, kieu_bang=None, dau_khung=False):
        """Chữ nhiều dòng → các đoạn kiểu `kieu`. Dòng đầu ghi tiếp vào `lead` nếu có. Bảng Markdown →
        ảnh (đoạn kiểu `kieu_bang`, mặc định TL-Hinh); có câu dài trong ô → bảng Word. Trả danh sách đoạn đã viết."""
        ra = []
        for loai, nd in _app.tach_bang_dai(text, self.chuan):
            if loai == 'bang':
                ra.append(self._bang_dai(nd, kieu_bang or kieu))
                lead = None
                continue
            if loai == 'table':
                p = self.doan(kieu_bang or mau.K_HINH, dau_khung and not ra and lead is None)
                if kieu_bang:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
                png = _app.render_table_png(nd, self.tmp)
                if png:
                    p.add_run().add_picture(png, width=Cm(min(16, 3.2 * max(len(r) for r in nd))))
                else:
                    self.chu_thuong(p, ' | '.join(' ; '.join(r) for r in nd))
                ra.append(p)
                lead = None                  # chữ đứng sau bảng phải ở dưới bảng
                continue
            for ln in (x.strip() for x in nd.split('\n')):
                if not ln:
                    continue
                if lead is not None:
                    lead.add_run(' ')
                    self.chu_thuong(lead, ln)
                    lead = None
                else:
                    p = self.doan(kieu, dau_khung and not ra)
                    self.chu_thuong(p, ln)
                    ra.append(p)
        return ra

    def _bang_dai(self, rows, kieu):
        """Bảng có câu dài trong ô → bảng Word. Mọi đoạn trong ô và đoạn mỏng đứng sau bảng (trả về) cùng kiểu `kieu`, nên bảng của lời giải
        bị bỏ trọn khi tách Bản HS; thanh dọc, thụt lề của kiểu thì tắt trong ô."""
        sau = self.doan(kieu)
        sau.paragraph_format.space_before = sau.paragraph_format.space_after = Pt(0)
        sau.paragraph_format.line_spacing = Pt(6)
        khuon = (f'<w:p><w:pPr><w:pStyle w:val="{self.d.styles[kieu].style_id}"/><w:pBdr><w:left w:val="nil"/></w:pBdr>'
                 '<w:spacing w:before="0" w:after="0"/><w:ind w:left="0" w:right="0" w:firstLine="0"/><w:jc w:val="left"/></w:pPr></w:p>')
        _app.bang_word(sau, rows, self.chu_thuong, self.chuan, mau.CO_THAN, Mm(mau.RONG_CHU_MM - 8).pt, ke=mau.MUTED, nen=mau.TINT, khuon=khuon)
        return sau

    def hinh(self, imgs, kieu=mau.K_HINH, max_w=8.0, max_h=5.5):
        """Các hình của một câu trên MỘT đoạn căn giữa. Trả đoạn (None nếu không chèn được hình nào)."""
        imgs = list(imgs or [])
        if not imgs:
            return None
        p = self.doan(kieu)
        n = 0
        for im in imgs:
            self.hinh_can += 1
            path = _app.duong_hinh(im, self.tmp)
            if not path:
                continue
            try:
                if n:
                    p.add_run('  ')
                p.add_run().add_picture(path, width=Cm(_hinh_rong_cm(im, max_w, max_h)))
                n += 1
                self.hinh_co += 1
            except Exception:
                continue
        if not n:
            p._p.getparent().remove(p._p)
            return None
        return p

    def hinh_trong_dong(self, p, im, max_w_cm):
        self.hinh_can += 1
        path = _app.duong_hinh(im, self.tmp)
        if not path:
            return
        try:
            p.add_run(' ')
            p.add_run().add_picture(path, width=Cm(min(_hinh_rong_cm(im, 6, 4.5), max_w_cm)))
            self.hinh_co += 1
        except Exception:
            pass

    def nhan_muc_do(self, p, ma):
        if ma:
            chu(p.add_run(f' ({ma})'), dam=False, co=mau.CO_MUC_DO, mau_chu=mau.AZT)

    # ── phần đầu tài liệu ────────────────────────────────────────────────────
    def tieu_de(self, tieu_de):
        p = self.doan(mau.K_TIEU_DE)
        self.chu_thuong(p, self.chuan(tieu_de))
        p = self.doan(mau.K_HO_TEN)
        p.add_run('Họ và tên:')
        chu(p.add_run('\t'), mau_chu=mau.MUTED)
        p.add_run(' Lớp:')
        chu(p.add_run('\t'), mau_chu=mau.MUTED)
        self.doan(mau.K_NHAN_GV).add_run(mau.NHAN_GV)

    def muc_lon(self, so, ten):
        p = self.doan(mau.K_MUC_LON)
        chu(p.add_run(f'{NBSP}{so}{NBSP}'), co=mau.CO_SO_MUC, mau_chu='FFFFFF', nen=mau.NAVY)
        p.add_run(NBSP + ' ')
        chu(p.add_run(ten), gian=0.4)

    def tieu_muc(self, dau, ten):
        p = self.doan(mau.K_TIEU_MUC)
        if dau:
            chu(p.add_run(dau + (' ' if ten else '')), mau_chu=mau.AZT)
        if ten:
            self.chu_thuong(p, self.chuan(ten))

    def phuong_phap(self, text):
        p = self.doan(mau.K_PHUONG_PHAP)
        chu(p.add_run('Phương pháp.'), dam=True, mau_chu=mau.AZT)
        self.van_ban(text, mau.K_PHUONG_PHAP, lead=p)

    def ly_thuyet(self, text):
        """Mỗi dòng một đoạn; "1. Tên mục:" in đậm xanh, các công thức đứng ngay sau tên mục có nền nhạt."""
        for loai, nd in _app.tach_bang_dai(text, self.chuan):
            if loai == 'bang':
                self._bang_dai(nd, mau.K_VAN_BAN)
                continue
            if loai == 'table':
                self.van_ban('\n'.join('| ' + ' | '.join(r) + ' |' for r in nd), mau.K_VAN_BAN)
                continue
            for ln in (x.strip() for x in nd.split('\n')):
                if not ln:
                    continue
                p = self.doan(mau.K_VAN_BAN)
                m = _DAU_MUC.match(ln)
                if m:
                    chu(p.add_run(m.group(1).replace('**', '')), dam=True, mau_chu=mau.NAVY)
                    rest = ln[m.end():]
                    while True:
                        c = _CHIP.match(rest)
                        if not c:
                            break
                        p.add_run(' ')
                        chu(p.add_run(f'{NBSP}{c.group(1)}{NBSP}'), nen=mau.TINT)
                        rest = rest[c.end():]
                    if rest.strip():
                        p.add_run(' ')
                        self.chu_thuong(p, rest.strip())
                elif _DONG_TIEU_DE.match(ln) and len(ln) <= 90:
                    chu(p.add_run(ln.replace('**', '')), dam=True, mau_chu=mau.NAVY)
                else:
                    self.chu_thuong(p, ln)

    # ── một câu ──────────────────────────────────────────────────────────────
    def phuong_an(self, c, nhan_list):
        """Phương án xếp 4 / 2 / 1 mỗi dòng bằng tab, theo bề rộng thật của phương án dài nhất."""
        muc = [self.du_dam(t) for t, _ in c.muc]
        khoi = [_app.khoi_phuong_an(_app.clean_ctrl(t)) if '|' in t else [('text', t)] for t in muc]
        bang = [[x for loai, x in ds if loai == 'table'] for ds in khoi]             # phương án là một bảng số liệu: ảnh bảng cạnh nhãn
        texts = [self.chuan(' '.join(x.strip() for loai, x in ds if loai == 'text' and x.strip()) if co else t).replace('\n', ' ')
                 for ds, co, t in zip(khoi, bang, muc)]
        thut = mau.THUT_PA_PT / 72 * 25.4 + (thut_thanh() / 72 * 25.4 if self.vd else 0)
        rong = mau.RONG_CHU_MM - thut
        can = [6 + self.rong(t) + sum(_hinh_rong_cm(im, 6, 4.5) * 10 + 2 for im in imgs)
               for t, (_, imgs) in zip(texts, c.muc)]
        mx = max(can) if can else 0
        n = 1 if any(bang) else 4 if mx <= rong / 4 - 2 else 2 if mx <= rong / 2 - 2 else 1
        cw = rong / n
        self.khung_hinh = (cw / 10 - 1.2, 4.5)
        ra = []
        for s in range(0, len(texts), n):
            p = self.doan(mau.K_PHUONG_AN)
            for k in range(1, n):
                p.paragraph_format.tab_stops.add_tab_stop(Mm(thut + k * cw))
            for k in range(s, min(s + n, len(texts))):
                if k > s:
                    p.add_run('\t')
                chu(p.add_run(nhan_list[k]), dam=True)
                p.add_run(' ')
                self.chu_thuong(p, texts[k])
                for im in c.muc[k][1]:
                    self.hinh_trong_dong(p, im, cw / 10 - 1.2)
                for hang in bang[k]:
                    anh = _app.anh_bang(hang, self.tmp, 13)
                    for png, rong_anh in anh:
                        p.add_run(' ').add_picture(png, width=Cm(rong_anh))
                    if not anh:
                        self.chu_thuong(p, ' ; '.join(' , '.join(r) for r in hang))
            ra.append(p)
        return ra

    def cac_y(self, c):
        """Ý a) b) c) d) của câu Đúng–Sai: mỗi ý một dòng chữ, ô □ Đ □ S dồn về lề phải."""
        ra = []
        for k, (t, imgs) in enumerate(c.muc[:4]):
            p = self.doan(mau.K_Y)
            chu(p.add_run('abcd'[k] + ')'), dam=True)
            self.nhan_muc_do(p, c.muc_do.get('abcd'[k]))
            p.add_run(' ')
            t = self.du_dam(t)
            khoi = _app.khoi_phuong_an(_app.clean_ctrl(t)) if '|' in t else [('text', t)]
            bang = [x for loai, x in khoi if loai == 'table']                     # ý có bảng số liệu: ảnh bảng ngay sau chữ
            self.chu_thuong(p, self.chuan(' '.join(x.strip() for loai, x in khoi if loai == 'text' and x.strip()) if bang else t).replace('\n', ' '))
            for hang in bang:
                for png, rong_anh in _app.anh_bang(hang, self.tmp, 11):
                    p.add_run(' ').add_picture(png, width=Cm(rong_anh))
            for im in imgs:
                self.hinh_trong_dong(p, im, 6)
            p.add_run('\t')                              # ô Đ / S: từng mảnh một, đứng sau dấu tab
            for chu_o in (NBSP + 'Đ' + NBSP * 3, NBSP + 'S'):
                chu(p.add_run(mau.O_VUONG), co=mau.CO_O_VUONG, mau_chu=mau.MUTED, phong=mau.PHONG_O)
                chu(p.add_run(chu_o), co=mau.CO_O, mau_chu=mau.MUTED)
            ra.append(p)
        return ra

    def o_dap_an(self):
        p = self.doan(mau.K_O_DAP_AN)
        p.add_run('Đáp án:')
        for _ in range(mau.SO_O_DAP_AN):
            p.add_run(' ')
            chu(p.add_run(NBSP * 4), khung=mau.MUTED)
        return p

    def loi_giai(self, c):
        """Khối chỉ-Bản-GV: "Đáp án: B. Lời giải. …" — mọi đoạn đều mang kiểu TL-LoiGiai."""
        dap = c.chu_dap_an()
        if not dap and not c.loi_giai and not c.hinh_giai:
            return []
        p = self.doan(mau.K_LOI_GIAI)       # trong ví dụ: _khung_vd đã đổi thanh sang màu vàng
        if not self.vd:
            p.paragraph_format.space_before = Pt(mau.CACH_TRONG_PT)
        if dap:
            chu(p.add_run('Đáp án: '), dam=True, mau_chu=mau.NAVY)
            chu(p.add_run(dap + '.'), dam=True)
        ra = [p]
        if c.loi_giai:
            if dap:
                p.add_run(' ')
            chu(p.add_run('Lời giải.'), dam=True, mau_chu=mau.NAVY)
            ra += self.van_ban(c.loi_giai, mau.K_LOI_GIAI, lead=p, kieu_bang=mau.K_LOI_GIAI)
        if c.hinh_giai:                     # cùng kiểu đoạn lời giải → Bản HS xoá cả đoạn
            h = self.hinh(c.hinh_giai, kieu=mau.K_LOI_GIAI, max_w=_app.rong_hinh_giai(c.hinh_giai), max_h=6.0)
            if h is not None:
                h.alignment = WD_ALIGN_PARAGRAPH.CENTER
                ra.append(h)
        return ra

    def cau(self, c):
        self.vd = c.vi_du
        de = []                                     # các đoạn của ĐỀ — giữ liền khối trên một trang
        dau = True
        if c.du_lieu_chung:
            ps = self.van_ban(c.du_lieu_chung, mau.K_DE, dau_khung=True)
            if ps:
                ps[0].paragraph_format.space_before = Pt(round(mau.CACH_CAU_MM / 25.4 * 72, 2))
                dau = False
            de += ps
        if c.hinh_chung:
            de.append(self.hinh(c.hinh_chung))
        p = self.doan(mau.K_CAU, dau_khung=dau)
        mau_nhan = mau.AMBT if c.vi_du else mau.NAVY
        chu(p.add_run(c.nhan), dam=True, mau_chu=mau_nhan)
        self.nhan_muc_do(p, c.muc_do.get('chung'))
        chu(p.add_run('.'), dam=True, mau_chu=mau_nhan)
        de.append(p)
        de += self.van_ban(c.de, mau.K_DE, lead=p)
        if c.hinh:
            de.append(self.hinh(c.hinh))
        if c.kind == 'mcq' and c.muc:
            de += self.phuong_an(c, ['A.', 'B.', 'C.', 'D.'])
        elif c.kind == 'tf' and c.muc:
            de += self.cac_y(c)
        de = [x for x in de if x is not None]

        sau = []
        if c.kind == 'short':
            sau.append(self.o_dap_an())
        for _ in range(c.so_dong):
            sau.append(self.doan(mau.K_DONG_CHAM))
            sau[-1].add_run(NBSP)
        sau += self.loi_giai(c)
        # giữ liền trang: tach.giu_lien() đặt một lượt cho cả tài liệu (cuối dung_tai_lieu và sau mỗi lần tách)
        self.vd = False

    # ── bảng đáp án ──────────────────────────────────────────────────────────
    def bang_dap_an(self, caus, dem_muc_do, chua):
        co = [c for c in caus if not c.vi_du and c.co_dap_an]
        if not co and not dem_muc_do:
            return 0
        p = self.doan(mau.K_BANG_DAP_AN)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.keep_with_next = True
        dat_vien(p, {'top': ('single', 6, 3, mau.NAVY)})
        chu(p.add_run('BẢNG ĐÁP ÁN'), dam=True, mau_chu=mau.NAVY, gian=0.4)
        n = 1
        # Số câu lặp lại (đánh số từ 1 ở mỗi phần) → ghi theo từng phần, mỗi phần mở đầu bằng tên phần
        so_s = [c.so for c in co]
        nhom = [co]
        if len(set(so_s)) < len(so_s):
            nhom = []
            for c in co:
                if not nhom or nhom[-1][0].phan != c.phan:
                    nhom.append([])
                nhom[-1].append(c)
        for g in nhom:
            if len(nhom) > 1:
                p = self.doan(mau.K_BANG_DAP_AN)
                p.paragraph_format.keep_with_next = True
                chu(p.add_run(g[0].phan + ':'), dam=True, mau_chu=mau.AZT)
                n += 1
            for s in range(0, len(g), 8):
                p = self.doan(mau.K_BANG_DAP_AN)
                for k, c in enumerate(g[s:s + 8]):
                    if k:
                        p.add_run('\t')
                    chu(p.add_run(f'{c.so_in or c.so}.'), dam=True, mau_chu=mau.NAVY)
                    p.add_run(' ' + c.ma_dap_an())
                n += 1
        if dem_muc_do:
            p = self.doan(mau.K_BANG_DAP_AN)
            chu(p.add_run('Mức độ: '), dam=True, mau_chu=mau.NAVY)
            p.add_run(' · '.join(f'{k} {v}' for k, v in dem_muc_do.items() if v)
                      + (f' · chưa có mức {chua}' if chua else '') + ' (đếm theo ý)')
            n += 1
        return n


def _danh_dau(d):
    """Dấu trang ẩn bọc từng đoạn chỉ-HS / chỉ-GV (phương án dự phòng của bộ tách bản). → (số HS, số GV)."""
    ten_kieu = {s.style_id: s.name for s in d.styles}
    n = {'hs': 0, 'gv': 0}
    i = 0
    for p in d.element.body.iter(qn('w:p')):
        ps = p.find(qn('w:pPr') + '/' + qn('w:pStyle'))
        ten = ten_kieu.get(ps.get(qn('w:val'))) if ps is not None else None
        loai = 'hs' if ten in mau.KIEU_CHI_HS else 'gv' if ten in mau.KIEU_CHI_GV else None
        if not loai:
            continue
        i += 1
        n[loai] += 1
        bs = OxmlElement('w:bookmarkStart')
        bs.set(qn('w:id'), str(9000 + i))
        bs.set(qn('w:name'), f'{mau.DAU_TRANG_HS if loai == "hs" else mau.DAU_TRANG_GV}{i:04d}')
        be = OxmlElement('w:bookmarkEnd')
        be.set(qn('w:id'), str(9000 + i))
        ppr = p.find(qn('w:pPr'))
        if ppr is not None:
            ppr.addnext(bs)
        else:
            p.insert(0, bs)
        p.append(be)
    return n['hs'], n['gv']


def dung_tai_lieu(doc, duong_ra: str, *, tieu_de: str = None, khoi=None, so_dong: dict = None,
                  so_dong_cau: dict = None, danh_so: str = None, muc_do: str = 'duyet',
                  muc_lon=None, logo_chim: bool = True, do_dam_logo: float = mau.LOGO_CHIM_DAM,
                  bang_dap_an: bool = True, ban: str = 'goc', tao_but=None, tu_khoa: str = '') -> dict:
    """Dựng tài liệu từ `doc` (core.document_model.Document) ra `duong_ra`.

    ban = 'goc' (2-trong-1, để chạy VPT) | 'hs' | 'gv' (dựng bản gốc rồi tách ngay — một đường mã).
    so_dong = {'mcq': 0, 'tf': 3, 'short': 2, 'essay': 5, 'vi_du': 3} · so_dong_cau = {id câu: N}.
    danh_so = 'theo_phan' | 'lien_tuc' | 'giu' (None → mau.DANH_SO_MAC_DINH).
    muc_do = 'duyet' (chỉ mức Thầy đã duyệt) | 'ca_ai' | 'khong'.  Trả báo cáo (dict).
    tao_but(d, tmp) → cây bút khác (tu_word.ButWord: chép nguyên công thức của file Word có sẵn);
    tu_khoa: chữ ghi thêm vào thuộc tính file.
    """
    kh = lap_khoi(doc, so_dong=so_dong, so_dong_cau=so_dong_cau, danh_so=danh_so, muc_do=muc_do,
                  muc_lon=muc_lon)
    if not kh['khoi']:
        raise ValueError('Tài liệu không có nội dung để dựng')
    k = khoi_cua(doc, khoi)
    d = DocxDoc()
    tmp = tempfile.mkdtemp(prefix='vatly_tailieu_')
    try:
        sec = khung.dat_trang(d)
        khung.dau_trang(d, sec, k, logo_chim, do_dam_logo)
        khung.chan_trang(d, sec)
        # python-docx tạo sẵn 1 đoạn trống trong thân — không có ở file mới, nhưng dọn cho chắc
        for p in list(d.paragraphs):
            p._p.getparent().remove(p._p)
        b = (tao_but or _But)(d, tmp)
        td = tieu_de_cua(doc, tieu_de)
        b.tieu_de(td)
        for kb in kh['khoi']:
            loai = kb['loai']
            if loai == 'muc_lon':
                b.muc_lon(kb['so'], kb['ten'])
            elif loai == 'tieu_muc':
                b.tieu_muc(kb['dau'], kb['ten'])
            elif loai == 'phuong_phap':
                b.phuong_phap(kb['text'])
            elif loai == 'van_ban':
                (b.ly_thuyet if kb.get('ly_thuyet') else
                 (lambda t: b.van_ban(t, mau.K_VAN_BAN)))(kb['text'])
            elif loai == 'hinh':
                b.hinh(kb['hinh'])
            elif loai == 'cau':
                b.cau(kb['cau'])
        caus = kh['cau']
        dem = {m: 0 for m in ('NB', 'TH', 'VD', 'VDC')}
        for c in caus:
            for m in c.muc_do.values():
                dem[m] += 1
        chua = sum(c.chua_duyet for c in caus) if muc_do != 'khong' else 0
        co_muc = any(dem.values())
        b.truoc_bang_dap_an()
        if bang_dap_an:
            b.bang_dap_an(caus, dem if co_muc else None, chua if co_muc else 0)
        n_hs, n_gv = _danh_dau(d)
        from .tach import giu_lien, ten_kieu
        giu_lien(d.element.body, ten_kieu(d))
        cp = d.core_properties
        cp.title, cp.author = td[:255], mau.TEN_LOP                       # Word chỉ nhận 255 ký tự
        cp.keywords = f'{mau.PHIEN_BAN} hs={n_hs} gv={n_gv} cau={len(caus)}' + (f' {tu_khoa}' if tu_khoa else '')
        os.makedirs(os.path.dirname(os.path.abspath(duong_ra)), exist_ok=True)
        d.save(duong_ra)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if ban in ('hs', 'gv'):
        from .tach import tach_mot
        tach_mot(duong_ra, duong_ra, ban)
    return {'duong_ra': duong_ra, 'ban': ban, 'tieu_de': td, 'khoi': k, 'danh_so': kh['danh_so'],
            'so_cau': sum(1 for c in caus if not c.vi_du), 'so_vi_du': sum(1 for c in caus if c.vi_du),
            'dong_cham': sum(c.so_dong for c in caus),
            'co_loi_giai': sum(1 for c in caus if c.loi_giai),
            'co_dap_an': sum(1 for c in caus if c.co_dap_an),
            'muc_do': dem, 'chua_co_muc': chua,
            'hinh_can': b.hinh_can, 'hinh_co': b.hinh_co, 'doan_chi_hs': n_hs, 'doan_chi_gv': n_gv,
            'ghi_chu': kh['ghi_chu'],
            'chi_tiet': [{'nhan': c.nhan, 'kind': c.kind, 'so_dong': c.so_dong,
                          'loi_giai': bool(c.loi_giai), 'dap_an': c.ma_dap_an(),
                          'muc_do': dict(c.muc_do)} for c in caus]}


def ten_file(tieu_de: str) -> str:
    s = re.sub(r'[\\/:*?"<>|\r\n\t]+', ' ', _app.ten_khong_latex(tieu_de or '')).strip()
    return re.sub(r'\s+', ' ', s)[:90] or 'Tai lieu'


def dung_bo_ba(doc, thu_muc: str, ten: str = None, **kw) -> dict:
    """Dựng đủ 3 file: bản gốc 2-trong-1, Bản học sinh, Bản giáo viên (chưa qua VPT). → báo cáo +
    khoá 'goc' / 'hs' / 'gv' là đường dẫn."""
    from .tach import tach_ban
    kw.pop('ban', None)
    ten = ten_file(ten or tieu_de_cua(doc, kw.get('tieu_de')))
    goc = os.path.join(thu_muc, f'{ten} - Bản gốc.docx')
    bc = dung_tai_lieu(doc, goc, **kw)
    kq = tach_ban(goc, thu_muc, ten=ten)
    bc.update({'goc': goc, 'hs': kq['hs'], 'gv': kq['gv'], 'tach': kq})
    return bc
