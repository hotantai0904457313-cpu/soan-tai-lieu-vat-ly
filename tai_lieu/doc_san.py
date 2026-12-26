# -*- coding: utf-8 -*-
"""BẢN ĐỌC SẴN: nối PDF do gói này tạo ra với app, để nhập PDF vào app KHÔNG phải cho AI đọc lại.

Lúc tạo tài liệu:   bc = gan_doc_san('…Bản HS.docx', '…Bản HS.pdf')      ghi nội dung đã tách từng câu vào chính file PDF
Lúc app nhập PDF:   ban = doc(pdf)  →  dung_tai_lieu_app(pdf, ban, trang)  →  Document (hình cắt từ PDF, không gọi AI)

Nguồn là file Word ĐÃ THEO MẪU (kiểu đoạn TL-*: hợp đồng ở mau.py) và PDF của nó, nên dùng được cho cả ba đường: đổi form,
Word có sẵn → Bản HS, bản gốc đã chạy VPT; và cho cả file đã giao từ trước, miễn còn file Word.

D1  Nội dung lấy từ Word, không lấy từ chữ trên PDF: PDF bẹp mũ, chỉ số, phân số. Công thức → LaTeX ở cong_thuc.py.
D2  Vị trí hình: Word in một bản nháp, trong đó mỗi hình là một ô màu mang mã riêng, cùng cỡ → đọc lại trang + khung từng ô.
D3  Tự kiểm: mỗi công thức, mỗi hình, mỗi đoạn chữ của Word phải có mặt trong bản đọc sẵn; thiếu gì thì ghi vào ghi_chu.
D4  Bản đọc sẵn chỉ dùng khi PDF còn NGUYÊN: băm chữ từng trang. PDF bị sửa / ghép / cắt → bỏ, app đọc bằng AI như thường.
D5  Không bao giờ ghi lời giải, đáp án: PDF Bản HS phát cho học sinh. Đoạn TL-LoiGiai, TL-BangDapAn, TL-NhanGV bị bỏ qua.
D6  Nhãn phương án trong app luôn là A–D theo thứ tự; file gốc ghi sai nhãn thì báo Thầy, không sửa file.
"""
import datetime
import difflib
import hashlib
import json
import os
import re
import shutil
import tempfile
import threading
import unicodedata

import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from . import _app, mau
from .cong_thuc import M, LoiCongThuc, mathtype_latex, omml_latex
from .xuat_pdf import chep_khong_nen, xuat_pdf

TEN_DINH_KEM = 'vatly-doc-san.json'
PHIEN_BAN = 1
MC = '{http://schemas.openxmlformats.org/markup-compatibility/2006}'
WP = '{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}'
DA = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
VS = '{urn:schemas-microsoft-com:vml}'
RI = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'

# ký tự đại diện trong chữ thô: một công thức / một hình = một ký tự
_CT, _HI = 0xF0000, 0xF8000
_CT_RE, _HI_RE = re.compile('[\U000F0000-\U000F7FFF]'), re.compile('[\U000F8000-\U000FFFFD]')

NHAN = re.compile(r'^\s*(Câu|CÂU|Bài|Ví dụ|VÍ DỤ|VD|Minh họa|Minh hoạ)\s*(\d+)\s*(\*?)\s*(\([^)]*\))?\s*\.\s*')
MUC_DO = re.compile(r'^\((?:NB|TH|VD|VDC)\)$')
NHAN_Y = re.compile(r'(?:^|\t)\s*([a-d])\)\s*')
NHAN_PA = re.compile(r'(?:^|[\t\n])\s*([A-D])\.\s*')
O_DS = re.compile(r'[\t ]*%s[\s\u00a0]*[ĐD][\s\u00a0]*%s[\s\u00a0]*S\s*$' % (mau.O_VUONG, mau.O_VUONG))
DIEN = re.compile(r'\s*(?:Điền đáp (?:án|số)|Đáp (?:án|số))\s*:?\s*[_….]{3,}\s*$')
MU = re.compile(r'(?:\d+(?:[.,]\d+)*\s?\.\s?)?(?:\d+|[A-Za-zΑ-Ωα-ωμ])(?:[_^]\{[^{}]*\})+')
_DON_VI = r'(?:km|dm|cm|mm|nm|pm|kg|mg|Hz|kHz|MHz|rad|mol|Pa|kPa|atm|bar|lít|Wb|kV|mV|mA|kW|MW|kJ|MJ|eV|keV|MeV|ms|ns|min|vòng|độ)(?![^\W\d_])'
HOI_DS = re.compile(r'đúng\s*(?:[-–/]|hay|hoặc)?\s*sai|nhận định|phát biểu', re.I)
LENH_LAM = re.compile(r'^(?:Hãy|Tính|Xác định|Tìm|Vẽ|Xây dựng|Nêu|Viết|So sánh|Chứng minh|Giải thích|Biểu diễn|Lập|Để\b.*\bthì$)|\?\s*$')
# ký hiệu chèn bằng "Symbol" của Word: mã phông Symbol / Wingdings → Unicode
_SYMBOL = dict(zip((0xF000 + ord(c) for c in 'abgdezhqiklmnxoprstufcywVJjDFGLPQSWXY+-=<>'), 'αβγδεζηθικλμνξοπρστυφχψωςϑϕΔΦΓΛΠΘΣΩΞΨ+-=<>'))
_SYMBOL.update({0xF0B0: '°', 0xF0B1: '±', 0xF0B4: '×', 0xF0B8: ':', 0xF0B9: '≠', 0xF0BB: '≈', 0xF0A3: '≤', 0xF0B3: '≥', 0xF0A5: '∞', 0xF0AE: '→', 0xF0DE: '⇒',
                0xF0DB: '⇔', 0xF0D7: '.', 0xF0D0: '∠', 0xF05E: '⊥', 0xF07E: '~', 0xF0D6: '√', 0xF0CE: '∈', 0xF06A: 'φ', 0xF066: 'ϕ'})     # 'j' của phông Symbol vẽ ra φ
_WING = {0xF0E0: '→', 0xF0DF: '←', 0xF0E8: '⇒', 0xF0DC: '→', 0xF0FC: '✓', 0xF0FB: '✗'}
# phần tử trong một run mà tho() đã hiểu, hoặc chắc chắn không mang nội dung; gặp thứ khác thì báo (D3)
_BIET = {qn('w:' + x) for x in ('t', 'tab', 'br', 'cr', 'noBreakHyphen', 'softHyphen', 'sym', 'object', 'drawing', 'pict', 'rPr', 'lastRenderedPageBreak', 'ptab',
                                'instrText', 'fldChar', 'delText', 'annotationRef', 'footnoteReference', 'endnoteReference')} | {MC + 'AlternateContent'}
_BO_KIEU = {mau.K_HO_TEN, mau.K_NHAN_GV, mau.K_LOI_GIAI, mau.K_BANG_DAP_AN}


# từ tiếng Việt lọt vào công thức: có dấu, hoặc chữ thường từ 3 chữ cái có nguyên âm ("bao", "khi"); mgh, qvB, ABC là tích các đại lượng
_TU = r'(?:(?!(?:arc)?(?:sin|cos|tan|cot)|log|lim|max|min|exp)(?=[^\W\d_]*(?:[\u00c0-\u01b0\u1ea0-\u1ef9]|[a-z]*[aeiouy]))(?:[a-z\u00c0-\u01b0\u1ea0-\u1ef9]{3,}|[^\W\d_]*[\u00c0-\u01b0\u1ea0-\u1ef9][^\W\d_]*))'
_CUM_TU = re.compile(r'(?:[,;.:?]\s*|(?<![\\\w{/]))(' + _TU + r'(?:[,\s]+(?:' + _TU + r'|[a-z]{2,}(?![\w\\{(])))*)(?![\w{/])[.,;:?]?\s*')


def _tach_chu(latex: str) -> str:
    """'\\omega = 2\\pi f, trong đó f = 1' → '$\\omega = 2\\pi f$, trong đó $f = 1$'. Chữ nằm trong ngoặc {} hoặc tách ra mà hỏng cú pháp → để nguyên."""
    for m in _CUM_TU.finditer(latex):
        a, b = latex[:m.start()].strip(), latex[m.end():].strip()
        if a.count('{') != a.count('}') or a.count('\\left') != a.count('\\right') or any(x and _app.cong_thuc_hong(x) for x in (a, b)):
            continue
        return re.sub(r'(?<=\$) (?=[,;.:?])', '', ' '.join(x for x in (f'${a}$' if a else '', m.group(0).strip(), _tach_chu(b) if b else '') if x))
    return f'${latex}$'


def _chu_cai(s: str) -> str:
    return re.sub(r'[\W_]', '', unicodedata.normalize('NFC', s or ''))


# ══ Word → nội dung ══════════════════════════════════════════════════════════

class _Doc:
    """File Word theo mẫu → các phần, câu (chữ thô có ký tự đại diện), rồi `xong()` đổi ra LaTeX."""

    def __init__(self, duong: str):
        self.d = docx.Document(duong)
        self.kieu = {s.style_id: s.name for s in self.d.styles}
        if not any(t == mau.K_CAU for t in self.kieu.values()):
            raise ValueError('File Word này không theo mẫu tài liệu bài tập (không có kiểu đoạn TL-*).')
        self.ct, self.hinh, self.ghi_chu = [], [], []       # ct[i] = dòng LaTeX · hinh[i] = phần tử vẽ
        self.phan, self.cau = [], None
        self.tieu_de = ''
        self.muc = self.tieu_muc = self.phu = ''
        self.con = []                                       # chữ thô từng đoạn, để tự kiểm (D3)
        self.nhan_sai, self.la, self.bo_hinh = [], set(), []
        for e in self.d.element.body:
            if e.tag == qn('w:p'):
                self._doan(e)
            elif e.tag == qn('w:tbl'):
                self._bang(e)
        self._dong_cau()

    # ── một đoạn → chữ thô ───────────────────────────────────────────────────
    def tho(self, p) -> str:
        ra, cho = [], [None, '']                            # cho = (kiểu mũ / chỉ số đang gom, chữ)

        def xa():
            if cho[0] and cho[1].strip():
                s = re.sub('[−–]', '-', cho[1])
                m = re.match(r'(\s*)(\S*?)([.,;:?!]*(?:\s.*)?)$', s, re.S)      # "6 hạt" gõ lọt vào số mũ: chỉ "6" là mũ
                ra.append(m.group(1) + (('^' if cho[0] == 'superscript' else '_') + '{' + m.group(2) + '}' if m.group(2) else '') + m.group(3))
            elif cho[0]:
                ra.append(cho[1])
            cho[:] = [None, '']

        def di(e):
            for x in e:
                t = x.tag
                if not isinstance(t, str) or t in (MC + 'Fallback', qn('w:pPr'), qn('w:del'), qn('w:moveFrom')):
                    continue
                if t == qn('w:r'):
                    rp = x.find(qn('w:rPr'))
                    va = rp.find(qn('w:vertAlign')) if rp is not None else None
                    self._va = va.get(qn('w:val')) if va is not None and va.get(qn('w:val')) != 'baseline' else None
                    f = rp.find(qn('w:rFonts')) if rp is not None else None
                    self._sym = f is not None and f.get(qn('w:ascii')) == 'Symbol'
                    self.la.update(y.tag.split('}')[1] for y in x if isinstance(y.tag, str) and y.tag not in _BIET)
                    di(x)
                    self._va, self._sym = None, False
                elif t in (M + 'oMath', M + 'oMathPara'):
                    xa()
                    ra.append(self._cong_thuc(x))
                elif t == qn('w:object'):
                    xa()
                    ra.append(self._cong_thuc(x))
                elif t in (qn('w:drawing'), qn('w:pict')):
                    xa()
                    self.hinh.append(x)
                    ra.append(chr(_HI + len(self.hinh) - 1))
                elif t in (qn('w:t'), qn('w:tab'), qn('w:ptab'), qn('w:br'), qn('w:cr'), qn('w:noBreakHyphen'), qn('w:sym')):
                    s = (x.text or '') if t == qn('w:t') else self._ky_hieu(x) if t == qn('w:sym') else '-' if t == qn('w:noBreakHyphen') else \
                        '\t' if t in (qn('w:tab'), qn('w:ptab')) else '\n'
                    if self._sym and t == qn('w:t'):        # chữ gõ thẳng bằng phông Symbol: "p" in ra là "π"
                        s = ''.join(_SYMBOL.get(ord(c) if ord(c) >= 0xF000 else 0xF000 + ord(c), c) for c in s)
                    if self._va != cho[0]:
                        xa()
                        cho[0] = self._va
                    if cho[0]:
                        cho[1] += s
                    else:
                        ra.append(s)
                else:
                    di(x)
        self._va, self._sym = None, False
        di(p)
        xa()
        return unicodedata.normalize('NFC', ''.join(ra)).replace('\u00a0', ' ').replace('\u2060', '')

    def _ky_hieu(self, x) -> str:
        ma, phong = int(x.get(qn('w:char')) or '0', 16), x.get(qn('w:font')) or ''
        ma = ma if ma >= 0xF000 else 0xF000 + ma if ma < 256 else ma
        c = (_WING if phong.startswith('Wingdings') else _SYMBOL if phong == 'Symbol' else {}).get(ma)
        if c is None:
            c = '' if phong.startswith('Wingdings') else '[?]'
            if c:
                self.la.add(f'ký hiệu {phong} {ma:X}')
        return c

    def _cong_thuc(self, x) -> str:
        try:
            if x.tag == qn('w:object'):
                o = next((y for y in x.iter() if isinstance(y.tag, str) and y.tag.endswith('}OLEObject')), None)
                if o is None or not re.search('Equation|MathType', o.get('ProgID') or ''):
                    raise LoiCongThuc('đối tượng nhúng không phải công thức')
                dong, ghi = mathtype_latex(self.d.part.rels[o.get(RI + 'id')].target_part.blob)
            else:
                dong, ghi = omml_latex(x)
        except (LoiCongThuc, KeyError) as e:
            dong, ghi = None, [str(e)]
        for s in dong or []:
            loi = _app.cong_thuc_hong(s)
            if loi:
                ghi = ghi + [loi]
        self.ct.append({'dong': dong, 'ghi': ghi, 'cau': None})
        return chr(_CT + len(self.ct) - 1)

    # ── gom vào phần, câu ────────────────────────────────────────────────────
    def _mo_phan(self, nhan, ly_thuyet=False):
        self._dong_cau()
        self.phan.append({'label': nhan, 'intro': [], 'questions': [], 'ly_thuyet': ly_thuyet, 'images': []})
        return self.phan[-1]

    def _nhan_phan(self) -> str:
        return ' – '.join(x for x in (self.muc, self.tieu_muc, self.phu) if x)

    def _loi_dan(self, tho):
        """Chữ ngoài câu: lý thuyết, hoặc lời dẫn của một dạng bài."""
        self._dong_cau()
        ph = self.phan[-1] if self.phan else None
        if ph is None or ph['questions']:
            ph = self._mo_phan(self._nhan_phan() + ' (tiếp)' if self._nhan_phan() else '', not self.tieu_muc)
        tho = self._de_hinh(tho, ph['images'])
        if tho.strip(' \t\n.…_'):
            ph['intro'].append(re.sub(r'\t+$', ' ……', tho).replace('\t', '   ').strip())

    def _mo_cau(self, so, vd, chu):
        self._dong_cau()
        ph = self.phan[-1] if self.phan else None
        if ph is None or (ph['ly_thuyet'] and (ph['intro'] or ph['images'] or ph['label'])) or ph['ly_thuyet']:
            if ph is not None and ph['ly_thuyet'] and not ph['intro'] and not ph['images']:
                self.phan.pop()                             # đề mục chưa có chữ lý thuyết nào: chính nó là phần bài tập
                ten = ph['label']
            else:
                ten = (self._nhan_phan() + ' – ' if self._nhan_phan() else '') + ('Ví dụ' if vd else 'Bài tập')
            ph = self._mo_phan(ten)
        self.cau = {'so': so, 'vd': vd, 'de': [chu], 'y': [], 'pa': [], 'ke': 0, 'o_da': False, 'ds': False, 'thu_tu': None}
        ph['questions'].append(self.cau)

    def _dong_cau(self):
        self.cau = None

    def _doan(self, p):
        st = p.find(qn('w:pPr') + '/' + qn('w:pStyle'))
        k = self.kieu.get(st.get(qn('w:val')) if st is not None else '', '')
        if k in _BO_KIEU:
            return
        if k == mau.K_DONG_CHAM:
            if self.cau is not None:
                self.cau['ke'] += 1
            return
        if k == mau.K_O_DAP_AN:
            if self.cau is not None:
                self.cau['o_da'] = True
            return
        tho = self.tho(p)
        if not tho.strip():
            return
        self.con.append((k, tho))
        if k == mau.K_TIEU_DE:
            self.tieu_de = (self.tieu_de + ' ' + tho.strip()).strip()
        elif k == mau.K_MUC_LON:
            self.muc = re.sub(r'^\s*([IVX]+)\s+', r'\1. ', tho).strip()
            self.tieu_muc = self.phu = ''
            self._mo_phan(self.muc, True)
        elif k == mau.K_TIEU_MUC:
            self.tieu_muc, self.phu = re.sub(r'\s+', ' ', tho).strip(), ''
            if self.phan and self.phan[-1]['ly_thuyet'] and not self.phan[-1]['intro'] and not self.phan[-1]['images'] \
                    and not self.phan[-1]['questions']:
                self.phan.pop()                             # "BÀI TẬP VÍ DỤ" rồi tới ngay "DẠNG 1": gộp một phần
            self._mo_phan(self._nhan_phan())
        elif k == mau.K_CAU:
            m = NHAN.match(_HI_RE.sub('', tho))
            hinh, con = ''.join(_HI_RE.findall(tho[:tho.find(m.group(1))] if m else '')), _HI_RE.sub('', tho) if m else tho
            if not m:
                self.ghi_chu.append('Không đọc được nhãn câu: ' + tho[:40])
                return self._mo_cau(0, False, tho)
            nguon = m.group(4) or ''
            giua = tho[tho.find(m.group(1)):]
            m2 = NHAN.match(giua)
            con = giua[m2.end():] if m2 else con[m.end():]
            self._mo_cau(int(m.group(2)), not m.group(1).lower().startswith(('câu', 'bài')), hinh +
                         (nguon + ' ' if nguon and not MUC_DO.match(nguon) else '') + con.strip())
        elif self.cau is None:
            shd = p.find(qn('w:pPr') + '/' + qn('w:shd'))
            if k == mau.K_VAN_BAN and shd is not None and len(tho) < 60 and self.tieu_muc:
                self.phu = tho.strip()                      # "Mức độ BIẾT": đề mục phụ trong một PHẦN
                self._mo_phan(self._nhan_phan())
            else:
                self._loi_dan(tho)
        elif k in (mau.K_DE, mau.K_VAN_BAN) and int((re.match(r'\s*(\d+)\.\d+\s+\S', _HI_RE.sub('', tho)) or [0, -1])[1]) == self.cau['so']:
            self._mo_cau(self.cau['so'], self.cau['vd'], tho.strip())       # "5.2 …" là một câu riêng để giải riêng
        elif k == mau.K_VAN_BAN and re.match(r'\s*A\.', tho) and len(NHAN_PA.findall(tho)) >= 2 and not self.cau['pa']:
            self._phuong_an(tho)
        elif k in (mau.K_DE, mau.K_HINH):
            self.cau['de'].append(tho.strip() if k == mau.K_DE else ''.join(_HI_RE.findall(tho) + _CT_RE.findall(tho)) +
                                  re.sub(r'\s+', ' ', _CT_RE.sub('', _HI_RE.sub('', tho))).strip())
        elif k == mau.K_PHUONG_AN:
            self._phuong_an(tho)
        elif k == mau.K_Y:
            self._cac_y(tho)
        elif k == mau.K_VAN_BAN:
            shd = p.find(qn('w:pPr') + '/' + qn('w:shd'))
            if shd is not None and len(tho) < 60 and self.tieu_muc:
                self.phu = tho.strip()
                self._mo_phan(self._nhan_phan())
            else:
                self._loi_dan(tho)
        else:
            self.cau['de'].append(tho.strip())

    def _phuong_an(self, tho):
        vt = [(m.start(1), m.end(), m.group(1)) for m in NHAN_PA.finditer(tho)]
        if not vt:
            self.cau['de'].append(tho.strip())
            return
        dau = tho[:vt[0][0]]
        nhom = self.cau['pa'][-1] if self.cau['pa'] and len(self.cau['pa'][-1]['ds']) < 4 and \
            self.cau['pa'][-1]['sau_y'] == len(self.cau['y']) else None
        if nhom is None:
            nhom = {'ds': [], 'nhan': '', 'sau_y': len(self.cau['y'])}
            self.cau['pa'].append(nhom)
        for i, (a, b, c) in enumerate(vt):
            nhom['ds'].append(((dau if i == 0 else '') + tho[b:vt[i + 1][0] if i + 1 < len(vt) else len(tho)]).strip())
            nhom['nhan'] += c

    def _cac_y(self, tho):
        ds = bool(O_DS.search(tho))
        tho = O_DS.sub('', tho)
        self.cau['ds'] |= ds
        vt = list(NHAN_Y.finditer(_HI_RE.sub(lambda m: m.group(0), tho)))
        hinh = ''.join(_HI_RE.findall(tho[:vt[0].start(1)])) if vt else ''
        if not vt:
            m = re.search(r'([a-d])\)\s*', tho[:12])
            if not m:
                self.cau['de'].append(tho.strip())
                return
            self.cau['y'].append((m.group(1), (tho[:m.start()] + tho[m.end():]).strip()))
            return
        for i, m in enumerate(vt):
            self.cau['y'].append((m.group(1), (hinh if i == 0 else '') + tho[m.end():vt[i + 1].start() if i + 1 < len(vt) else len(tho)].strip()))

    def _bang(self, t):
        hang = []
        for r in t.findall(qn('w:tr')):
            o = []
            for c in r.findall(qn('w:tc')):
                s = [self.tho(p).strip() for p in c.iter(qn('w:p'))]
                s = [x for x in s if x]
                self.con += [('bảng', x) for x in s]
                o.append(s)
            hang.append(o)
        if not any(s for h in hang for s in h):
            return
        if sum(len(h) for h in hang) == 1:
            chu = '\n'.join(hang[0][0])
        else:
            chu = '\n'.join('| ' + ' | '.join(' ; '.join(s).replace('\n', ' ').replace('|', '\\|') for s in h) + ' |' for h in hang)
        cau = self.cau
        if cau is not None and not cau['ke'] and not cau['pa'] and (re.search(r'\bbảng\b', ' '.join(cau['de']), re.I) or
                                                                  sum(bool(re.fullmatch(r'[-+]?[\d.,]+', ' '.join(s))) for h in hang for s in h) >= 3):
            cau['de'].append(chu)
        else:
            self._loi_dan(chu)

    # ── chữ thô → LaTeX, dựng dict của app ───────────────────────────────────
    def chu(self, tho: str, cau: str = '') -> str:
        """Ký tự đại diện → $LaTeX$; chữ có mũ / chỉ số gõ bằng định dạng Word → gom thành công thức."""
        if re.search(r'[\^_]\{|[²³¹⁰-⁹₀-₉⁺⁻]', tho):
            # "6.10^{6} hạt", "6.10^{6} hat": từ đứng sau không phải đơn vị thì không được dính vào công thức
            tho = re.sub(r'(?:\d+(?:[.,]\d+)*\s?\.\s?)?\d+\^\{[^{}]*\}(?=\s?(?!%s)[^\W\d_]{3})' % _DON_VI, lambda m: '$' + m.group(0).replace(' ', '') + '$ ', tho)
            tho = _app.prepare_word_math(tho)
            tho = ''.join(_tach_chu(x[1:-1]) if i % 2 else MU.sub(lambda m: '$' + m.group(0) + '$', x) for i, x in enumerate(re.split(r'(\$[^$]*\$)', tho)))

        def doi(m):
            c = self.ct[ord(m.group(0)) - _CT]
            c['cau'], c['da_dung'] = c['cau'] or cau, True
            return '\n'.join(_tach_chu(s) for s in c['dong']) if c['dong'] else '[công thức chưa đọc được]' if c['dong'] is None else ''
        tho = re.sub('(?<=[\U000F0000-\U000F7FFF$])(?=[\U000F0000-\U000F7FFF])|(?<=[\U000F0000-\U000F7FFF])(?=\\$)', ' ', tho)
        # chữ dính liền công thức ("chiều dài⟨công thức⟩") → thêm dấu cách; "1,6 n⟨C⟩" là đơn vị nên giữ liền
        tho = re.sub('(?<=[^\\W\\d_]{2})(?=[\U000F0000-\U000F7FFF])|(?<=[,;])(?=[\U000F0000-\U000F7FFF])|(?<=[\U000F0000-\U000F7FFF])(?=[^\\W\\d_])', ' ', tho)
        tho = _CT_RE.sub(doi, tho)
        tho = re.sub(r'\$\\mu\$ ?\$C\$', r'$\\mu\\mathrm{C}$', tho)
        tho = re.sub(r'(?<=\d)( ?)([npm]?)\$C\$', r'\1$\\mathrm{\2C}$', tho)
        return re.sub(r'[ \t]{2,}', ' ', re.sub(r'\?(?=[A-ZĐ][^\W\d_])', '? ', tho)).strip()

    def _de_hinh(self, tho: str, hinh: list) -> str:
        """Tách hình khỏi đề. Hình nhỏ nằm giữa dòng chữ (công thức dán dạng ảnh) → để lại chỗ "[hình k]"."""
        def doi(m):
            i = ord(m.group(0)) - _HI
            hinh.append(i)
            truoc, sau = tho[:m.start()].split('\n')[-1], tho[m.end():].split('\n')[0]
            giua = bool(_HI_RE.sub('', truoc).strip()) and self.co_hinh(i)[1] < 26
            return f' [hình {len(hinh)}] ' if giua or (self.co_hinh(i)[1] < 26 and sau.strip()) else ''
        return _HI_RE.sub(doi, tho)

    def co_hinh(self, i) -> tuple:
        e = self.hinh[i].find('.//' + WP + 'extent')
        if e is not None:
            return int(e.get('cx')) / 12700, int(e.get('cy')) / 12700
        s = next((x.get('style') or '' for x in self.hinh[i].iter() if isinstance(x.tag, str) and x.tag.startswith(VS) and x.get('style')), '')
        g = [re.search(r'(?:^|;)\s*%s:([\d.]+)pt' % n, s) for n in ('width', 'height')]
        return tuple(float(x.group(1)) if x else 0.0 for x in g)

    def xong(self) -> tuple:
        """→ (dict theo Document của app, [chỉ số hình theo từng chỗ]) — hình còn là số thứ tự, ghi vị trí sau."""
        ra = []
        for ph in self.phan:
            if not ph['intro'] and not ph['questions'] and all(a >= 6 * max(b, 1) for a, b in map(self.co_hinh, ph['images'])):
                self.bo_hinh += ph['images']                # không có gì, hoặc chỉ có dải trang trí của file gốc
                continue
            qs = [q for c in ph['questions'] for q in self._cau_app(c, ph)]
            pt = {'label': ph['label'], 'intro': '\n'.join(self.chu(x) for x in ph['intro']), 'is_theory': not ph['questions'],
                  'images': ph['images'], 'questions': qs}
            loai = {q.pop('_loai') for q in qs}
            pt['type'] = 'ly_thuyet' if pt['is_theory'] else {'mcq': 'trac_nghiem_lua_chon', 'tf': 'dung_sai', 'short': 'tra_loi_ngan',
                                                             'essay': 'tu_luan'}[loai.pop()] if len(loai) == 1 else 'bai_tap'
            ra.append(pt)
        return {'title': self.tieu_de or 'TÀI LIỆU BÀI TẬP', 'doc_type': 'phieu_bai_tap', 'sections': ra}

    def _cau_app(self, c, ph) -> list:
        nhan = ('Ví dụ' if c['vd'] else 'Câu') + f' {c["so"]}'
        hinh, y = [], list(c['y'])
        if DIEN.search(c['de'][-1]) and not c['pa'] and not c['y']:
            c['o_da'], c['de'][-1] = True, DIEN.sub('', c['de'][-1])
        de = self._de_hinh('\n'.join(x for x in c['de'] if x), hinh)
        la_ds = c['ds'] or (len(y) == 4 and [a for a, _ in y] == list('abcd') and not c['pa'] and (
            bool(HOI_DS.search(de)) or bool(re.search(r'đúng\s*[-–]?\s*sai', ph['label'], re.I)) or not any(LENH_LAM.search(t) for _, t in y)))
        nhom = c['pa']
        if nhom and nhom[0]['nhan'][:1] == 'C' and len(c['de']) > 1:
            m = re.match(r'\s*A[.\s]\s*(\S.*?)\s+B\.\s*(\S.*)$', c['de'][-1], re.S)
            if m:
                nhom[0]['ds'], nhom[0]['nhan'] = [m.group(1), m.group(2)] + nhom[0]['ds'], 'AB' + nhom[0]['nhan']
                de = self._de_hinh('\n'.join(x for x in c['de'][:-1] if x), hinh.clear() or hinh)
        for n in nhom:
            if n['nhan'] != 'ABCD'[:len(n['nhan'])]:
                self.nhan_sai.append(f'{nhan}: file gốc ghi nhãn phương án là {", ".join(n["nhan"])}; trong app đánh lại A, B, C, D theo thứ tự')

        def mot(de_, y_, nhom_, ds_, them_hinh, ke):
            q = {'number': c['so'], 'kind': 'vi_du' if c['vd'] else '', 'options': [], 'sub_items': [], 'option_images': [],
                 'images': list(them_hinh), 'answer_lines': min(ke, 40)}
            for a, t in y_:
                h = []
                t = f'{a}) ' + self.chu(self._de_hinh(t, h), nhan)
                q['images'] += h
                if ds_:
                    q['sub_items'].append(t)
                else:
                    de_ += '\n' + t
            q['text'] = '\n'.join(x for x in (z.replace('\t', ' ').strip() for z in de_.split('\n')) if x)
            for a, t in zip('ABCD', nhom_['ds'] if nhom_ else []):
                h = []
                t = re.sub(r'\s*\[hình \d+\]\s*', ' ', self._de_hinh(t, h)).strip()
                t = t if re.search(r'[^\W_]|[\U000F0000-\U000F7FFF]', t) else ''
                q['options'].append(f'{a}. {self.chu(t, nhan)}'.strip())
                q['option_images'].append(h)
            q['_loai'] = 'mcq' if q['options'] else 'tf' if q['sub_items'] else 'short' if c['o_da'] else 'essay'
            return q
        de = self.chu(de, nhan)
        if len(nhom) <= 1:
            q = mot(de, y, nhom[0] if nhom else None, la_ds and not nhom, hinh, c['ke'])
            if q['_loai'] == 'essay' and hinh and \
                    re.search(r'phần i\.|trắc nghi', ph['label'], re.I) and not re.search(r'đúng|ngắn', ph['label'], re.I) and not y:
                q['options'], q['option_images'], q['_loai'] = [f'{a}.' for a in 'ABCD'], [[]] * 4, 'mcq'
                self.ghi_chu.append(f'{nhan}: bốn phương án nằm trong hình, app chỉ có nhãn A, B, C, D')
            return [q]
        # một câu có nhiều cụm phương án xen với ý ("a) … A. B. C. D.  b) … A. B. C. D."): tách thành từng câu để AI giải riêng
        ra, tu = [], 0
        for i, n in enumerate(nhom):
            ra.append(mot(de, y[tu:n['sau_y']], n, False, hinh, c['ke'] if i == len(nhom) - 1 else 0))
            tu = n['sau_y']
        return ra

    # ── D3: tự kiểm ──────────────────────────────────────────────────────────
    def kiem(self, tl: dict) -> list:
        loi = []
        gom = [tl['title']]
        for s in tl['sections']:
            gom += [s['label'], s['intro']]
            for q in s['questions']:
                gom += [q['text'], *q['options'], *q['sub_items']]
        bo_ct = lambda s: re.sub(r'\$[^$]*\$|\[công thức chưa đọc được\]|\[hình \d+\]', '', s)
        kho = _chu_cai(' '.join(gom).replace('\\mathrm', '').replace('\\text', ''))
        kho_ct = _chu_cai(bo_ct(' '.join(gom)))
        for k, tho in self.con:
            if k in (mau.K_MUC_LON,):
                continue
            manh = [_chu_cai(x) for x in re.split('[\U000F0000-\U000FFFFD\t\n]|[\\^_]\\{[^}]*\\}|\\d', DIEN.sub('', O_DS.sub('', NHAN.sub('', tho))))]
            thieu = [x for x in manh if len(x) >= 8 and x not in kho and x not in kho_ct and not any(p in kho for p in [x[1:], x[:-1]])]
            if thieu:
                loi.append(f'Chữ chưa vào bản đọc sẵn ({k}): …{thieu[0][:60]}')
        if self.la:
            loi.append('Thứ chưa đọc được trong file Word: ' + ', '.join(sorted(self.la)))
        n = sum(1 for c in self.ct if not c.get('da_dung'))
        if n:
            loi.append(f'{n} công thức của Word chưa vào bản đọc sẵn')
        return loi


# ══ D2: vị trí hình trên PDF ═════════════════════════════════════════════════

def _co_ma(i: int) -> tuple:
    return 3 + i % 50, 7 + i // 50                          # cỡ điểm ảnh của ô màu = mã của hình


def _ban_nhap(duong: str, ra: str) -> int:
    """Bản sao trong đó hình thứ i là một ô màu cỡ _co_ma(i) điểm ảnh, giữ nguyên cỡ và cách đặt trên trang. → số hình."""
    import io
    from PIL import Image
    d = docx.Document(duong)
    ds = [x for x in d.element.body.iter(qn('w:drawing'), qn('w:pict'))
          if not any(a.tag == MC + 'Fallback' for a in x.iterancestors()) and
          not any(a.tag in (qn('w:drawing'), qn('w:pict')) for a in x.iterancestors())]
    for i, x in enumerate(ds):
        b = io.BytesIO()
        Image.new('RGB', _co_ma(i), (200, 40, 40)).save(b, 'PNG')
        b.seek(0)
        rid, _ = d.part.get_or_add_image(b)
        if x.tag == qn('w:pict'):                           # hình kiểu cũ (VML): đổi ảnh bên trong nếu có
            for v in x.iter(VS + 'imagedata'):
                v.set(RI + 'id', rid)
            continue
        khung = x.find('.//' + WP + 'extent')
        g = x.find('.//' + DA + 'graphic')
        cx, cy = khung.get('cx'), khung.get('cy')
        for c in list(g):
            g.remove(c)
        from docx.oxml import parse_xml
        g.append(parse_xml(
            '<a:graphicData xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<pic:nvPicPr><pic:cNvPr id="{9000 + i}" name="o{i}"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/>'
            f'</a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            '</pic:spPr></pic:pic></a:graphicData>'))
        hop = x.getparent()
        if hop.tag == MC + 'Choice':                        # nhóm hình vẽ: bỏ vỏ AlternateContent, chỉ còn ô màu
            hop.getparent().addprevious(x)
            hop.getparent().getparent().remove(hop.getparent())
    chep_khong_nen(d, ra)
    return len(ds)


def _nhan_tren_pdf(pdf) -> list:
    """[(trang, y, nhãn)] — nhãn câu là chữ đậm, màu của mẫu, đứng đầu dòng; "5.2" của câu con chỉ cần đậm."""
    mau_nhan, ra = {int(mau.NAVY, 16), int(mau.AMBT, 16)}, []
    for n, p in enumerate(pdf):
        dong = [l for b in p.get_text('dict')['blocks'] for l in b.get('lines', [])]
        for l in dong:
            sp = [s for s in l['spans'] if s['text'].strip()]
            if not sp or not sp[0]['flags'] & 16:
                continue
            dau = ''
            for s in sp:
                if not (s['flags'] & 16 and s['color'] == sp[0]['color']):
                    break
                dau += s['text']
            m = sp[0]['color'] in mau_nhan and re.match(r'^\s*(Câu|CÂU|Bài|Ví dụ|VÍ DỤ|VD|Minh họa|Minh hoạ)\s*(\d+)', unicodedata.normalize('NFC', dau))
            m = m or re.match(r'^\s*()(\d+\.\d+)$', dau.strip())
            if m:
                ra.append((n, round(l['bbox'][1], 1), m.group(2)))
    ra.sort()
    return ra


def _dau_trang(p) -> str:
    """Dấu vân tay của một trang: chữ cái và chữ số theo thứ tự (D4)."""
    return hashlib.sha256(_chu_cai(p.get_text()).encode('utf-8')).hexdigest()[:16]


class BanNhap:
    """Word in bản nháp để định vị hình (D2). Chạy nền ngay khi có file Word, song song với lần xuất PDF thật: đỡ chờ ~25 giây."""

    def __init__(self, duong_docx: str):
        self.tmp = tempfile.mkdtemp(prefix='vatly_doc_')
        self.docx, self.pdf, self.loi = os.path.join(self.tmp, 'goc.docx'), os.path.join(self.tmp, 'nhap.pdf'), ''
        chep_khong_nen(duong_docx, self.docx)
        self.luong = threading.Thread(target=self._chay, daemon=True)
        self.luong.start()

    def _chay(self):
        try:
            nhap = os.path.join(self.tmp, 'nhap.docx')
            if _ban_nhap(self.docx, nhap):
                r = xuat_pdf(nhap, self.pdf)
                self.loi = '' if r['ok'] else r['loi']
        except Exception as e:
            self.loi = f'{e.__class__.__name__}: {e}'

    def dong(self):
        self.luong.join()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def vi_tri(self, duong_pdf: str, co: list) -> tuple:
        """co = cỡ (rộng, cao) từng hình → ([(trang, [x0, y0, x1, y1]) hoặc None…], [lời nhắc])"""
        import fitz
        self.luong.join()
        n = len(co)
        if not n:
            return [], []
        if self.loi:                                        # lúc chạy nền Word đang bận việc khác: giờ rảnh rồi, làm lại một lần
            self.loi = ''
            self._chay()
        if self.loi:
            return [None] * n, ['Các hình CHƯA vào được app (' + self.loi + '). Đính lại bằng tl_doc_san.py, hoặc Thầy dán hình vào sau']
        ma, vt = {_co_ma(i): i for i in range(n)}, [None] * n
        with fitz.open(self.pdf) as a, fitz.open(duong_pdf) as b:
            if len(a) != len(b) or [x[0::2] for x in _nhan_tren_pdf(a)] != [x[0::2] for x in _nhan_tren_pdf(b)]:
                return [None] * n, ['Bản nháp để định vị hình ngắt trang khác PDF thật: chưa định vị được hình']
            for t, p in enumerate(a):
                for im in p.get_image_info():
                    i, k = ma.get((im['width'], im['height'])), im['bbox']
                    if i is not None and vt[i] is None and abs(k[2] - k[0] - co[i][0]) < 3 and abs(k[3] - k[1] - co[i][1]) < 3:
                        vt[i] = (t, [round(v, 1) for v in k])
        return vt, []


# ══ ghi vào PDF ══════════════════════════════════════════════════════════════

def _ghi_trang(tl: dict, nhan: list):
    """Trang của từng câu: khớp chuỗi nhãn trong bản đọc với chuỗi nhãn dò được trên PDF. Câu không dò được: ghi khoảng trang từ câu trước đến câu sau (trang … trang_den)."""
    chuan = lambda x: '.'.join(str(int(y)) for y in x.split('.'))
    ds, khoa, truoc = [], [], None
    for s in tl['sections']:
        for q in s['questions']:
            m = re.match(r'^(\d+\.\d+)\s', q['text'])
            dau = (q['number'], q['kind'], m.group(1) if m else q['text'].split('\n')[0])
            if dau == truoc:                                # câu tách đôi (hai cụm phương án) dùng chung một nhãn
                ds[-1].append(q)
            else:
                ds.append([q])
                khoa.append(chuan(m.group(1) if m else str(q['number'])))
            truoc, q['trang'] = dau, None
    for a, b, n in difflib.SequenceMatcher(None, khoa, [chuan(x) for _, _, x in nhan], autojunk=False).get_matching_blocks():
        for i in range(n):
            for q in ds[a + i]:
                q['trang'] = nhan[b + i][0]
    for i, nhom in enumerate(ds):
        if nhom[0]['trang'] is None:
            tr = next((x[0]['trang'] for x in ds[i::-1] if x[0]['trang'] is not None), None)
            sau = next((x[0]['trang'] for x in ds[i:] if x[0]['trang'] is not None), None)
            for q in nhom:
                q['trang'] = tr if tr is not None else sau if sau is None else 0
                if q['trang'] is not None:
                    q['trang_den'] = sau if sau is not None else nhan[-1][0]


def lap(duong_docx: str, duong_pdf: str, khoi=None, nhap=None) -> dict:
    """File Word theo mẫu + PDF của nó → bản đọc sẵn (dict)."""
    import fitz
    w = _Doc(duong_docx)
    tl = w.xong()
    ghi = w.ghi_chu + w.kiem(tl)
    hong = {}
    for c in w.ct:
        if c['dong'] is None or c['ghi']:
            hong.setdefault(c['cau'] or 'lý thuyết', []).append(c['ghi'][0] if c['ghi'] else '')
        if c['cau'] is None and c['dong'] is None:
            c['cau'] = 'lý thuyết'
    ghi += [f'{k}: {len(v)} công thức cần xem lại ({v[0]})' for k, v in hong.items()]
    n = len(w.hinh)
    rieng = nhap or BanNhap(duong_docx)
    try:
        vt, nhac = rieng.vi_tri(duong_pdf, [w.co_hinh(i) for i in range(n)])
    finally:
        if nhap is None:
            rieng.dong()
    ghi += nhac
    dung = []

    def hinh(ds):
        ra = []
        for i in ds:
            dung.append(i)
            if vt[i]:
                ra.append({'trang': vt[i][0], 'khung': vt[i][1]})
        return ra
    with fitz.open(duong_pdf) as f:
        nhan = _nhan_tren_pdf(f)
        trang = [_dau_trang(p) for p in f]
    _ghi_trang(tl, nhan)
    for s in tl['sections']:
        s['images'] = hinh(s['images'])
        for q in s['questions']:
            if not nhac:
                thieu = [i for i in q['images'] + sum(q['option_images'], []) if not vt[i]]
                if thieu:
                    ghi.append(f'Câu {q["number"]}: {len(thieu)} hình chưa định vị được trên PDF, Thầy dán hình vào sau')
            q['images'], q['option_images'] = hinh(q['images']), [hinh(x) for x in q['option_images']]
    if set(range(n)) - set(dung) - set(w.bo_hinh):
        ghi.append(f'{len(set(range(n)) - set(dung) - set(w.bo_hinh))} hình không thuộc câu hay phần nào')
    if any(q['trang'] is None for s in tl['sections'] for q in s['questions']):
        ghi.append('Không dò được trang của các câu: khi nhập vào app phải nhập cả file, không chọn trang')
    khoi = khoi or next((int(x) for x in re.findall(r'VẬT LÍ (1[012])', ' '.join(
        t.text or '' for s in w.d.sections for t in s.header._element.iter(qn('w:t'))))), None)
    tl['grade'] = khoi
    return {'ma': 'vatly-doc-san', 'phien_ban': PHIEN_BAN, 'ngay': datetime.date.today().isoformat(), 'trang': trang, 'tai_lieu': tl,
            'ghi_chu': ghi, 'nhac_nhan': w.nhan_sai, 'so_cong_thuc': len(w.ct), 'so_hinh': sum(1 for x in vt if x)}


def so_cau(ban: dict) -> int:
    return sum(len(s['questions']) for s in ban['tai_lieu']['sections'])


def gan(duong_pdf: str, ban: dict):
    """Đính bản đọc sẵn vào chính file PDF (ghi thêm ở cuối file: trang in không đổi) + cất một bản ở bộ nhớ đệm của app."""
    import fitz
    b = json.dumps(ban, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    f = fitz.open(duong_pdf)
    try:
        if TEN_DINH_KEM in f.embfile_names():
            f.embfile_del(TEN_DINH_KEM)
        f.embfile_add(TEN_DINH_KEM, b, filename=TEN_DINH_KEM, desc='Nội dung đọc sẵn cho app Soạn tài liệu Vật lí')
        f.saveIncr()
    finally:
        f.close()
    kho = _app.kho_doc_san()
    if kho:
        try:
            os.makedirs(kho, exist_ok=True)
            with open(os.path.join(kho, _khoa(ban['trang']) + '.json'), 'wb') as t:
                t.write(b)
        except OSError:
            pass


def _khoa(trang: list) -> str:
    return hashlib.sha256('|'.join(trang).encode()).hexdigest()[:32]


def gan_doc_san(duong_docx: str, duong_pdf: str, khoi=None, nhap=None) -> dict:
    """→ {'ok', 'so_cau', 'so_cong_thuc', 'so_hinh', 'ghi_chu', 'loi'}. Không bao giờ ném lỗi: thiếu bản đọc sẵn thì PDF vẫn dùng được."""
    try:
        ban = lap(duong_docx, duong_pdf, khoi, nhap)
        gan(duong_pdf, ban)
        return {'ok': True, 'loi': '', 'so_cau': so_cau(ban), 'so_cong_thuc': ban['so_cong_thuc'], 'so_hinh': ban['so_hinh'],
                'ghi_chu': ban['ghi_chu'] + ban['nhac_nhan']}
    except Exception as e:
        return {'ok': False, 'loi': f'{e.__class__.__name__}: {e}', 'so_cau': 0, 'so_cong_thuc': 0, 'so_hinh': 0, 'ghi_chu': []}


def dong_bao_cao(kq) -> list:
    """Các dòng để in ra cho Thầy sau khi đính (kq của gan_doc_san; None = không có PDF)."""
    if kq is None:
        return []
    if not kq['ok']:
        return ['! PDF chưa liên kết được với app (' + kq['loi'] + '): nhập vào app thì AI phải đọc lại từ đầu']
    return [f'Liên kết với app: PDF mang sẵn {kq["so_cau"]} câu, {kq["so_cong_thuc"]} công thức, {kq["so_hinh"]} hình; nhập vào app không tốn lượt AI đọc'] + \
        ['  ! (trong app) ' + x for x in kq['ghi_chu']]


# ══ app đọc lại ══════════════════════════════════════════════════════════════

def doc(duong_pdf: str):
    """→ (bản đọc sẵn hoặc None, lý do không dùng). Lý do '' = PDF thường, không phải do gói này tạo."""
    import fitz
    try:
        f = fitz.open(duong_pdf)
    except Exception:
        return None, ''
    try:
        trang = [_dau_trang(p) for p in f]
        tho = f.embfile_get(TEN_DINH_KEM) if TEN_DINH_KEM in f.embfile_names() else None
        kho = _app.kho_doc_san()
        if tho is None and kho:                             # PDF bị phần mềm khác lưu lại, mất phần đính kèm: tra bộ nhớ đệm
            p = os.path.join(kho, _khoa(trang) + '.json')
            if os.path.isfile(p):
                with open(p, 'rb') as t:
                    tho = t.read()
        if tho is None:
            return None, ''
        ban = json.loads(tho.decode('utf-8'))
        if ban.get('ma') != 'vatly-doc-san' or ban.get('phien_ban') != PHIEN_BAN:
            return None, 'bản đọc sẵn trong PDF thuộc phiên bản khác'
        if ban['trang'] != trang:                           # D4
            return None, 'PDF đã bị sửa sau khi tạo nên không dùng bản đọc sẵn'
        if not so_cau(ban):
            return None, 'bản đọc sẵn không có câu nào'
        return ban, ''
    except Exception as e:
        return None, f'không đọc được bản đọc sẵn ({e.__class__.__name__})'
    finally:
        f.close()


def dung_tai_lieu_app(duong_pdf: str, ban: dict, chon_trang=None):
    """→ (Document, [lời nhắc]). chon_trang = các trang (từ 0) Thầy chọn khi nhập; None = cả file. Không gọi AI."""
    import fitz
    import uuid
    chon = None if chon_trang is None else set(chon_trang)
    if chon is not None and any(q.get('trang') is None for s in ban['tai_lieu']['sections'] for q in s['questions']):
        raise ValueError('bản đọc sẵn không ghi đủ trang của từng câu')
    f, da_an = fitz.open(duong_pdf), set()
    ma, dem, hong = uuid.uuid4().hex[:8], [0], []

    def hinh(ds):
        ra = []
        for h in ds:
            p = f[h['trang']]
            if h['trang'] not in da_an:                     # logo in chìm không được lẫn vào hình
                _app.an_logo(p)
                da_an.add(h['trang'])
            im = _app.cat_hinh(p, h['khung'], f'{ma}_p{h["trang"]}_fig{dem[0]}')
            dem[0] += 1
            if im:
                ra.append(im)
            else:
                hong.append(h['trang'] + 1)
        return ra
    try:
        tl = dict(ban['tai_lieu'], sections=[])
        for s in ban['tai_lieu']['sections']:
            qs = [q for q in s['questions'] if chon is None or chon & set(range(q['trang'], q.get('trang_den', q['trang']) + 1))]
            if chon is not None and not qs:
                continue
            tl['sections'].append(dict(s, images=hinh(s['images']), questions=[
                dict({k: v for k, v in q.items() if k not in ('trang', 'trang_den')}, images=hinh(q['images']), option_images=[hinh(x) for x in q['option_images']])
                for q in qs]))
    finally:
        f.close()
    nhac = list(ban.get('ghi_chu') or []) + list(ban.get('nhac_nhan') or [])
    if hong:
        nhac.append(f'Không cắt được {len(hong)} hình (trang {", ".join(map(str, sorted(set(hong))))})')
    return _app.document_tu_dict(tl), nhac
