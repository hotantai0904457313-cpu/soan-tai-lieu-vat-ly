# -*- coding: utf-8 -*-
"""Bộ kiểm tra "bản đọc sẵn": PDF do bộ tài liệu bài tập tạo ra nhập vào app là có đề ngay, không cho AI đọc lại
(docs/KE-HOACH-BO-SKILL-TAI-LIEU.md mục 15.6; quy tắc C1–C6 ở tai_lieu/cong_thuc.py, D1–D6 ở tai_lieu/doc_san.py).

Không gọi AI, không đụng dữ liệu thật của app:
  A. Công thức: MathType (mẫu thật ở test_data/mathtype, đã đối chứng với chính MathType) và Equation → LaTeX
  B. Word theo mẫu → từng câu: loại câu, phương án, ý, chỉ số gõ tay, ký hiệu Symbol, câu con, bảng, số dòng kẻ
  C. Ghi vào PDF, đọc lại, cắt hình, chọn trang; PDF bị sửa thì không dùng; không lộ lời giải
  D. /api/import: dùng bản đọc sẵn thì 0 lượt AI; PDF thường và PDF đã sửa thì vẫn đi đường AI
  E. (máy có Word) dựng thật một trang: hình được định vị đúng chỗ

    python test_doc_san.py            thêm --khong-word để bỏ phần E
"""
import base64
import importlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import zlib

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)

import docx
import fitz
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import parse_xml
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.shared import Cm, RGBColor
from PIL import Image as PImg

from tai_lieu import mau
from tai_lieu.cong_thuc import LoiCongThuc, mathtype_latex, omml_latex

DS, CUA = importlib.import_module('tai_lieu.doc_san'), importlib.import_module('tai_lieu._app')
ok = fail = 0
TMP = tempfile.mkdtemp(prefix='vatly_test_doc_san_')
CUA.kho_doc_san = lambda: os.path.join(TMP, 'kho')
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:v="urn:schemas-microsoft-com:vml" '
      'xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')


def check(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print('  PASS', name)
    else:
        fail += 1
        print('  FAIL', name, extra)


MAU = json.load(open(os.path.join(APP, 'test_data', 'mathtype', 'mau.json'), encoding='utf-8'))
OLE = {x['latex'][0]: zlib.decompress(base64.b64decode(x['ole'])) for x in MAU}


class De:
    """File Word có đúng các kiểu đoạn TL-* của mẫu."""

    def __init__(self):
        self.d, self.n = docx.Document(), 0
        for k, v in vars(mau).items():
            if k.startswith('K_') and isinstance(v, str) and v not in [s.name for s in self.d.styles]:
                self.d.styles.add_style(v, WD_STYLE_TYPE.PARAGRAPH)

    def doan(self, kieu, *manh, nen=False):
        """manh: chữ thường · ('^', '2') mũ · ('_', '1') chỉ số · ('dam', 'Câu 1.') nhãn · hàm(p)."""
        p = self.d.add_paragraph(style=kieu)
        if nen:
            p._p.get_or_add_pPr().append(parse_xml(f'<w:shd {NS} w:val="clear" w:color="auto" w:fill="DDEEFF"/>'))
        self.vao(p, manh)
        return p

    def vao(self, p, manh):
        for x in manh:
            if callable(x):
                x(p)
            elif isinstance(x, tuple):
                r = p.add_run(x[1])
                if x[0] in '^_':
                    setattr(r.font, 'superscript' if x[0] == '^' else 'subscript', True)
                if x[0] == 'dam':
                    r.bold, r.font.color.rgb = True, RGBColor.from_string(mau.NAVY)
            else:
                p.add_run(x)

    def mt(self, latex):
        def ghi(p):
            self.n += 1
            goi = self.d.part.package
            ole = Part(PackURI(f'/word/embeddings/oleObject{self.n}.bin'), 'application/vnd.openxmlformats-officedocument.oleObject', OLE[latex], goi)
            r2 = self.d.part.relate_to(ole, RT.OLE_OBJECT)
            p._p.append(parse_xml(f'<w:r {NS}><w:object><v:shape id="i{self.n}" style="width:45pt;height:18pt"/>'
                                  f'<o:OLEObject Type="Embed" ProgID="Equation.DSMT4" ShapeID="i{self.n}" r:id="{r2}"/></w:object></w:r>'))
        return ghi

    def eq(self, than):
        return lambda p: p._p.append(parse_xml(f'<m:oMath {NS}>{than}</m:oMath>'))

    def sym(self, ma, phong='Symbol'):
        return lambda p: p._p.append(parse_xml(f'<w:r {NS}><w:sym w:font="{phong}" w:char="{ma}"/></w:r>'))

    def hinh(self, mau_anh, rong=4.0, ti_le=0.6):
        def ghi(p):
            b = io.BytesIO()
            PImg.new('RGB', (300, int(300 * ti_le)), mau_anh).save(b, 'PNG')
            b.seek(0)
            p.add_run().add_picture(b, width=Cm(rong))
        return ghi

    def bang(self, hang):
        t = self.d.add_table(rows=len(hang), cols=len(hang[0]))
        for i, h in enumerate(hang):
            for j, o in enumerate(h):
                self.vao(t.cell(i, j).paragraphs[0], o if isinstance(o, tuple) and not isinstance(o[0], str) else (o,))

    def luu(self, ten):
        p = os.path.join(TMP, ten)
        self.d.save(p)
        return p


def de_mau():
    z = De()
    z.doan(mau.K_TIEU_DE, 'BÀI 16. LỰC TƯƠNG TÁC')
    z.doan(mau.K_HO_TEN, 'Họ và tên:\tLớp:')
    z.doan(mau.K_HINH, z.hinh('orange', 16, 0.08))                       # dải trang trí của file gốc
    z.doan(mau.K_MUC_LON, 'I LỰC ĐIỆN')
    z.doan(mau.K_VAN_BAN, '- Định luật: ', z.mt(r'\frac{Q}{U}'), ' trong chân không.')
    z.doan(mau.K_CAU, ('dam', 'Ví dụ 1.'), ' Tính số electron. Điền đáp án: ______________')
    z.doan(mau.K_VAN_BAN, '2. Sự nhiễm điện')
    z.bang([['Cọ xát', 'Tiếp xúc'], ['đổi điện tích', 'cùng dấu']])
    z.doan(mau.K_TIEU_MUC, 'BÀI TẬP TRẮC NGHIỆM')
    z.doan(mau.K_CAU, ('dam', 'Câu 1 (KNTT).'), ' Cho q', ('_', '1'), ' = 2.10', ('^', '-8'), ' C đặt cách q', ('_', '2'), ' bao xa? Góc pha là 2',
           z.sym('F070'), ' và ', z.sym('F06A'), '.')
    z.doan(mau.K_PHUONG_AN, 'A. ', z.mt(r'60^\circ'), '.\tB. 6. 10', ('^', '6 hạt'), '.\tC. ba.\tD. bốn.')
    z.doan(mau.K_CAU, ('dam', 'Câu 2 (NB).'), ' Chọn phát biểu sai')
    z.doan(mau.K_PHUONG_AN, 'B. một.\tB. hai.')
    z.doan(mau.K_PHUONG_AN, 'C. ba.\tD. bốn.')
    z.doan(mau.K_CAU, ('dam', 'Câu 3.'), ' Dòng điện trong kim loại là dòng của')
    z.doan(mau.K_DE, 'A các ion dương.\tB. các electron.')
    z.doan(mau.K_PHUONG_AN, 'C. các ion âm.\tD. các nguyên tử.')
    z.doan(mau.K_CAU, ('dam', 'Câu 4.'), ' Hai điện tích cách nhau 8 cm, đặt q', ('_', '3'), ' tại C:')
    z.doan(mau.K_Y, 'a) Để q', ('_', '3'), ' cân bằng thì')
    z.doan(mau.K_PHUONG_AN, 'A. 1.\tB. 2.\tC. 3.\tD. 4.')
    z.doan(mau.K_Y, 'b) Để cả hệ cân bằng thì')
    z.doan(mau.K_PHUONG_AN, 'A. 5.\tB. 6.\tC. 7.\tD. 8.')
    z.doan(mau.K_CAU, ('dam', 'Câu 5.'), ' Đồ thị nào đúng?')
    z.doan(mau.K_HINH, z.hinh('green'))
    z.doan(mau.K_CAU, ('dam', 'Câu 6.'), ' Chọn hình đúng.')
    z.doan(mau.K_PHUONG_AN, 'A. ', z.hinh('red', 2), '\tB. ', z.hinh('blue', 2), '\tC. ', z.hinh('gray', 2), '\tD. ', z.hinh('pink', 2))
    z.doan(mau.K_TIEU_MUC, 'PHẦN II. Câu trắc nghiệm đúng sai')
    z.doan(mau.K_VAN_BAN, 'Mức độ HIỂU', nen=True)
    z.doan(mau.K_CAU, ('dam', 'Câu 1.'), ' Xét các phát biểu')
    for a, t in zip('abcd', ('Lực hút.', 'Lực đẩy.', 'Bằng nhau.', 'Khác nhau.')):
        z.doan(mau.K_Y, f'{a}) {t}\t{mau.O_VUONG} Đ   {mau.O_VUONG} S')
    z.doan(mau.K_DONG_CHAM)
    z.doan(mau.K_DONG_CHAM)
    z.doan(mau.K_TIEU_MUC, 'PHẦN III. Tự luận')
    z.doan(mau.K_CAU, ('dam', 'Câu 1.'), ' Tính lực (N).')
    z.doan(mau.K_O_DAP_AN, 'Đáp án:')
    z.doan(mau.K_LOI_GIAI, 'BÍ MẬT: đáp số bằng 42.')
    z.doan(mau.K_CAU, ('dam', 'Câu 2.'), ' Một vật dao động. Hãy:')
    z.doan(mau.K_Y, 'a) Tính chu kì.')
    z.doan(mau.K_Y, 'b) Viết phương trình.')
    for _ in range(5):
        z.doan(mau.K_DONG_CHAM)
    z.doan(mau.K_CAU, ('dam', 'Câu 3.'), ' Số liệu cho trong bảng:')
    z.bang([['t (s)', '0', '1'], ['x (cm)', '4', '2']])
    z.doan(mau.K_DE, '3.1 Tính tốc độ trung bình.')
    z.doan(mau.K_VAN_BAN, '3.2 Biên độ là')
    z.doan(mau.K_VAN_BAN, 'A. 4 cm.\tB. 2 cm.\tC. 1 cm.\tD. 8 cm.')
    z.doan(mau.K_BANG_DAP_AN, 'BẢNG ĐÁP ÁN 1. C')
    return z.luu('mau.docx')


class NhapGia:
    """Thay cho bản nháp in bằng Word: vị trí hình cho sẵn."""

    def __init__(self, vt):
        self.vt = vt

    def vi_tri(self, _pdf, co):
        return (self.vt + [None] * len(co))[:len(co)], []


def pdf_gia(ten, nhan_trang):
    """PDF có nhãn câu đậm, màu của mẫu; nhan_trang = [[nhãn…] từng trang]; mỗi trang một hình chữ nhật đỏ (100,300)–(220,380)."""
    f = fitz.open()
    navy = tuple(int(mau.NAVY[i:i + 2], 16) / 255 for i in (0, 2, 4))
    for ds in nhan_trang:
        p = f.new_page(width=595, height=842)
        for i, n in enumerate(ds):
            dam = 'tibo'
            p.insert_text((40, 80 + 22 * i), n, fontname=dam, fontsize=12, color=navy)
            p.insert_text((110, 80 + 22 * i), 'noi dung cau', fontname='tiro', fontsize=12)
        p.draw_rect(fitz.Rect(100, 300, 220, 380), color=(1, 0, 0), fill=(1, 0, 0))
    ra = os.path.join(TMP, ten)
    f.save(ra)
    f.close()
    return ra


def main():
    # ───────────────────────── A ─────────────────────────
    print('A. Công thức → LaTeX')
    sai = [(x['latex'], mathtype_latex(zlib.decompress(base64.b64decode(x['ole'])))) for x in MAU
           if mathtype_latex(zlib.decompress(base64.b64decode(x['ole'])))[0] != x['latex']]
    check(f'{len(MAU)} công thức MathType thật ra đúng từng ký tự', not sai, sai[:2])
    check('không ghi chú oan ở công thức nào', not any(mathtype_latex(v)[1] for v in OLE.values()))
    for ten, b in (('rỗng', b''), ('rác', b'\xd0\xcf\x11\xe0' + b'x' * 900), ('cụt', next(iter(OLE.values()))[:1500])):
        try:
            mathtype_latex(b)
            check(f'đối tượng {ten}: báo lỗi rõ', False)
        except LoiCongThuc:
            check(f'đối tượng {ten}: báo lỗi rõ', True)
    r = lambda t: f'<m:r><m:t>{t}</m:t></m:r>'
    for than, mong in (
            (f'<m:f><m:num>{r("a")}</m:num><m:den>{r("b")}</m:den></m:f>', r'\frac{a}{b}'),
            (f'<m:sSup><m:e>{r("10")}</m:e><m:sup>{r("-19")}</m:sup></m:sSup>', '10^{-19}'),
            (f'<m:sSubSup><m:e>{r("v")}</m:e><m:sub>{r("0")}</m:sub><m:sup>{r("2")}</m:sup></m:sSubSup>', 'v_0^2'),
            (f'<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>{r("2gh")}</m:e></m:rad>', r'\sqrt{2gh}'),
            (f'<m:acc><m:accPr><m:chr m:val="⃗"/></m:accPr><m:e>{r("F")}</m:e></m:acc>', r'\vec{F}')):
        ra = omml_latex(parse_xml(f'<m:oMath {NS}>{than}</m:oMath>'))
        check(f'Equation {mong}', ra == ([mong], []), ra)

    # ───────────────────────── B ─────────────────────────
    print('B. Word theo mẫu → từng câu')
    f = de_mau()
    w = DS._Doc(f)
    tl = w.xong()
    loi = w.kiem(tl)
    S = tl['sections']
    Q = {(i, q['number'], n): q for i, s in enumerate(S) for n, q in enumerate(s['questions'])}
    check('tự kiểm: mọi đoạn chữ, mọi công thức đều đã vào', loi == [], loi)
    check('tên bài; bỏ dòng Họ và tên', tl['title'] == 'BÀI 16. LỰC TƯƠNG TÁC' and 'Họ và tên' not in json.dumps(tl, ensure_ascii=False))
    check('thứ tự các phần và loại phần', [s['type'] for s in S] == ['ly_thuyet', 'tra_loi_ngan', 'ly_thuyet', 'trac_nghiem_lua_chon', 'dung_sai', 'bai_tap'],
          [(s['type'], s['label']) for s in S])
    check('lý thuyết không gửi đi giải (is_theory), phần có câu thì không', [s['is_theory'] for s in S] == [True, False, True, False, False, False])
    check('dải trang trí của file gốc không thành hình', not any(s['images'] for s in S) and len(w.bo_hinh) == 1)
    check('nhãn phần ghép "Mức độ HIỂU"', S[4]['label'].endswith('PHẦN II. Câu trắc nghiệm đúng sai – Mức độ HIỂU'), S[4]['label'])
    vd = S[1]['questions'][0]
    check('ví dụ có chỗ "Điền đáp án: ___" → câu trả lời ngắn, bỏ hàng gạch', vd['kind'] == 'vi_du' and vd['text'] == 'Tính số electron.', vd)
    check('bảng lý thuyết → bảng chữ', '| Cọ xát | Tiếp xúc |\n| đổi điện tích | cùng dấu |' in S[2]['intro'], S[2]['intro'])
    tn = S[3]['questions']
    check('nguồn "(KNTT)" giữ trong đề, mức độ "(NB)" thì bỏ', tn[0]['text'].startswith('(KNTT) Cho') and tn[1]['text'] == 'Chọn phát biểu sai')
    check('mũ và chỉ số gõ bằng định dạng Word → công thức', '$q_{1} = 2.10^{-8}\\mathrm{C}$' in tn[0]['text'] and '$q_{2}$' in tn[0]['text'], tn[0]['text'])
    check('π, φ chèn bằng "Symbol" không bị mất', re.search(r'(π|\\pi).*(φ|\\varphi)', tn[0]['text']), tn[0]['text'])
    check('chữ "hạt" gõ lọt vào số mũ được trả về đề', tn[0]['options'][1] == 'B. $6.10^6$ hạt.', tn[0]['options'])
    check('phương án là công thức MathType', tn[0]['options'][0] == r'A. $60^\circ$.', tn[0]['options'][0])
    check('nhãn phương án sai của file gốc: app đánh lại A–D và báo', [o[:2] for o in tn[1]['options']] == ['A.', 'B.', 'C.', 'D.'] and
          any('Câu 2' in x and 'B, B, C, D' in x for x in w.nhan_sai), w.nhan_sai)
    check('"A các ion…  B. …" thiếu dấu chấm vẫn đủ 4 phương án', tn[2]['options'] == ['A. các ion dương.', 'B. các electron.', 'C. các ion âm.', 'D. các nguyên tử.'],
          tn[2])
    check('câu có hai cụm phương án xen ý a), b) → hai câu, mỗi câu đủ dữ kiện', [q['number'] for q in tn[3:5]] == [4, 4] and
          all('đặt $q_{3}$ tại C' in q['text'] for q in tn[3:5]) and 'a) Để' in tn[3]['text'] and 'b) Để cả hệ' in tn[4]['text'] and
          tn[4]['options'][0] == 'A. 5.', [q['text'] for q in tn[3:5]])
    check('trắc nghiệm mà phương án nằm trong hình: có nhãn A–D để chọn, và báo', [o for o in tn[5]['options']] == ['A.', 'B.', 'C.', 'D.'] and
          len(tn[5]['images']) == 1 and any('Câu 5' in x for x in w.ghi_chu), w.ghi_chu)
    check('hình của từng phương án vào đúng phương án', [len(x) for x in tn[6]['option_images']] == [1, 1, 1, 1] and tn[6]['images'] == [], tn[6])
    dsq = S[4]['questions'][0]
    check('Đúng–Sai: 4 ý, bỏ ô ☐ Đ ☐ S; 2 dòng kẻ', dsq['sub_items'] == ['a) Lực hút.', 'b) Lực đẩy.', 'c) Bằng nhau.', 'd) Khác nhau.'] and dsq['answer_lines'] == 2, dsq)
    tl_ = S[5]['questions']
    check('tự luận: ý "Tính…" nằm trong đề, không thành ý Đúng–Sai; 5 dòng kẻ', tl_[1]['sub_items'] == [] and 'b) Viết phương trình.' in tl_[1]['text'] and
          tl_[1]['answer_lines'] == 5, tl_[1])
    check('bảng số liệu nằm trong đề của câu', '| t (s) | 0 | 1 |' in tl_[2]['text'], tl_[2]['text'])
    check('câu con 3.1, 3.2 thành câu riêng, kể cả khi gõ ở đoạn văn bản thường', len(tl_) == 5 and tl_[3]['text'].startswith('3.1') and tl_[4]['options'][3] == 'D. 8 cm.',
          [q['text'] for q in tl_])
    check('D5: lời giải và bảng đáp án không bao giờ vào bản đọc sẵn', 'BÍ MẬT' not in json.dumps(tl, ensure_ascii=False) and 'BẢNG ĐÁP ÁN' not in json.dumps(tl, ensure_ascii=False))
    z = De()
    z.doan(mau.K_CAU, ('dam', 'Câu 1.'), ' Tính ', z.mt(r'\Delta t'), z.sym('F0C9', 'Symbol'), ' ở nhiệt độ phòng.')
    w2 = DS._Doc(z.luu('la.docx'))
    check('ký hiệu lạ: báo, không bỏ qua im lặng', any('chưa đọc được' in x for x in w2.kiem(w2.xong())), w2.kiem(w2.xong()))
    w3 = DS._Doc(z.luu('la.docx'))
    t3 = w3.xong()
    t3['sections'][0]['questions'][0]['text'] = 'Tính'
    check('D3 BẮT được: mất một đoạn chữ', any('Chữ chưa vào' in x for x in w3.kiem(t3)), w3.kiem(t3))
    check('chữ Việt nằm trong công thức được tách ra ngoài', DS._tach_chu(r'\omega = 2\pi f, trong đó f = \frac{1}{T}') == r'$\omega = 2\pi f$, trong đó $f = \frac{1}{T}$',
          DS._tach_chu(r'\omega = 2\pi f, trong đó f = \frac{1}{T}'))
    for vao, ra in ((r'q_{2} bao', '$q_{2}$ bao'), (r'mgh = \frac{1}{2}mv^2', r'$mgh = \frac{1}{2}mv^2$'), (r'x = 4cos(2\pi t)', r'$x = 4cos(2\pi t)$'),
                    (r'F = qvB\sin \alpha', r'$F = qvB\sin \alpha$'), (r'v = 5, khi t = 2', '$v = 5$, khi $t = 2$'), (r'\text{với } a', r'$\text{với } a$'),
                    (r'8,5.10^{28} electron/m^3', '$8,5.10^{28} electron/m^3$'), (r'A = 64g/mol', '$A = 64g/mol$'), (r'S_{ABC}', '$S_{ABC}$'), (r'\alpha \text{(rad) =} \omega', r'$\alpha \text{(rad) =} \omega$')):
        check(f'tách chữ khỏi công thức: {vao}', DS._tach_chu(vao) == ra, DS._tach_chu(vao))
    check('tách mà hỏng ngoặc thì để nguyên', DS._tach_chu(r'\frac{lực đẩy}{q}') == r'$\frac{lực đẩy}{q}$', DS._tach_chu(r'\frac{lực đẩy}{q}'))
    try:
        d0 = docx.Document()
        d0.add_paragraph('Câu 1. Đề thường')
        d0.save(os.path.join(TMP, 'thuong.docx'))
        DS._Doc(os.path.join(TMP, 'thuong.docx'))
        check('file Word không theo mẫu: từ chối', False)
    except ValueError:
        check('file Word không theo mẫu: từ chối', True)

    # ───────────────────────── C ─────────────────────────
    print('C. Ghi vào PDF, đọc lại, cắt hình')
    trang = [['Câu 1 (KNTT).', 'Câu 2 (NB).', 'Câu 3.'], ['Câu 4.', 'Câu 5.', 'Câu 6.'], ['Câu 1.', 'Câu 1.', 'Câu 2.', 'Câu 3.', '3.1', '3.2']]
    p = pdf_gia('de.pdf', trang)
    o = (1, [100.0, 300.0, 220.0, 380.0])
    ban = DS.lap(f, p, 11, NhapGia([o, o, (1, [100.0, 300.0, 160.0, 340.0]), (1, [160.0, 300.0, 220.0, 340.0]), o, o]))
    tr = [q['trang'] for s in ban['tai_lieu']['sections'] for q in s['questions']]
    check('trang của từng câu dò từ nhãn trên PDF (ví dụ không có nhãn thì ghi khoảng trang)', tr == [0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2], tr)
    chu = [x.get_text() for x in fitz.open(p)]
    DS.gan(p, ban)
    with fitz.open(p) as g:
        check('chữ và số trang của PDF không đổi sau khi đính', [x.get_text() for x in g] == chu)
    b2, ly = DS.doc(p)
    check('đọc lại đúng nguyên bản', b2 == json.loads(json.dumps(ban)) and ly == '', ly)
    DS.gan(p, ban)
    with fitz.open(p) as g:
        check('đính lại lần nữa không thành hai tệp', g.embfile_names().count(DS.TEN_DINH_KEM) == 1, g.embfile_names())
    importer = importlib.import_module('core.importer')
    importer.IMG_DIR = os.path.join(TMP, 'anh')
    os.makedirs(importer.IMG_DIR)
    d, nhac = DS.dung_tai_lieu_app(p, b2)
    qs = [q for s in d.sections for q in s.questions]
    anh = [i for q in qs for i in q.images] + [i for q in qs for x in q.option_images for i in x]
    check('dựng Document của app: đủ câu, đủ hình, file hình có thật', len(qs) == 14 and len(anh) == 5 and
          all(os.path.getsize(os.path.join(importer.IMG_DIR, i.filename)) > 100 for i in anh), (len(qs), len(anh)))
    im = PImg.open(os.path.join(importer.IMG_DIR, anh[0].filename)).convert('RGB')
    check('hình cắt đúng chỗ trên PDF (ô đỏ)', im.getpixel((im.width // 2, im.height // 2)) == (255, 0, 0) and im.width > 300, im.size)
    check('khối lớp, số dòng kẻ, loại câu ví dụ đi theo vào app', d.grade == 11 and [q.answer_lines for q in qs if q.answer_lines] == [2, 5] and qs[0].kind == 'vi_du')
    check('lời nhắc cho Thầy: nhãn phương án sai, phương án trong hình', any('Câu 2' in x for x in nhac) and any('Câu 5' in x for x in nhac), nhac)
    d1, _ = DS.dung_tai_lieu_app(p, b2, [1])
    check('chọn trang 2: chỉ các câu ở trang đó', [q.number for s in d1.sections for q in s.questions] == [4, 4, 5, 6], [q.number for s in d1.sections for q in s.questions])

    def sua(ten, viec):
        q_ = os.path.join(TMP, ten)
        g = fitz.open(p)
        viec(g)
        g.save(q_)
        g.close()
        return q_
    p_sua = sua('sua.pdf', lambda g: g[0].insert_text((40, 400), 'them mot dong'))
    b3, ly3 = DS.doc(p_sua)
    check('D4: PDF bị sửa → không dùng, có lý do', b3 is None and 'sửa' in ly3, ly3)
    p_cat = sua('cat.pdf', lambda g: g.delete_page(2))
    check('D4: PDF bị cắt trang → không dùng', DS.doc(p_cat)[0] is None)
    p_mat = sua('mat.pdf', lambda g: g.embfile_del(DS.TEN_DINH_KEM))
    check('PDF bị phần mềm khác lưu lại, mất phần đính kèm: lấy ở bộ nhớ đệm', DS.doc(p_mat)[0] == b2)
    shutil.rmtree(CUA.kho_doc_san())
    check('PDF thường: không có gì, không báo gì', DS.doc(p_mat) == (None, ''))
    CUA.kho_doc_san = lambda: None                          # bản đóng gói (không có app)
    DS.gan(p, ban)
    check('chạy ở bản đóng gói, không có app: vẫn đính được', DS.doc(p)[0] == b2)
    r_loi = DS.gan_doc_san(os.path.join(TMP, 'khong-co.docx'), p)
    check('gan_doc_san không bao giờ ném lỗi', r_loi['ok'] is False and r_loi['loi'])

    # Word đang bận lúc in bản nháp (vài Word cùng mở): làm lại một lần; vẫn hỏng thì nói thẳng hình CHƯA vào app, không đếm khống
    goc_xuat, goi = DS.xuat_pdf, []

    def xuat_gia(so_lan_hong):
        goi.clear()

        def x(_vao, ra):
            goi.append(1)
            if len(goi) <= so_lan_hong:
                return {'ok': False, 'loi': 'Word bận', 'so_trang': None}
            shutil.copyfile(p, ra)
            return {'ok': True, 'loi': '', 'so_trang': 2}
        return x
    try:
        DS.xuat_pdf = xuat_gia(1)
        nh = DS.BanNhap(f)
        _, nhac1 = nh.vi_tri(p, [(60, 40)] * 6)
        nh.dong()
        check('Word bận lần đầu: tự làm lại, không báo lỗi', len(goi) == 2 and not nhac1, (len(goi), nhac1))
        DS.xuat_pdf = xuat_gia(9)
        kq_ban = DS.gan_doc_san(f, p, 11, DS.BanNhap(f))
        check('Word bận cả hai lần: vẫn liên kết phần chữ, báo 0 hình và cách làm lại', kq_ban['ok'] and kq_ban['so_hinh'] == 0 and len(goi) == 2 and
              any('CHƯA vào được app' in x_ and 'tl_doc_san.py' in x_ for x_ in kq_ban['ghi_chu']), kq_ban)
    finally:
        DS.xuat_pdf = goc_xuat

    # ───────────────────────── D ─────────────────────────
    print('D. Nhập vào app')
    import app as A
    A.UPLOAD_DIR = os.path.join(TMP, 'uploads')
    os.makedirs(A.UPLOAD_DIR)
    A.get_settings = lambda: {'niner_router_key': 'x', 'gemini_api_key': 'k', 'claude_api_key': ''}
    A.check_internet = lambda: True
    dem = []
    from core.document_model import Document, Question, Section

    def ai_gia(*a, **k):
        dem.append(1)
        return Document(title='AI', sections=[Section(type='tu_luan', label='', questions=[Question(number=1, text='AI đọc ra câu này.')])])
    for ten in ('import_with_vision_9router', 'import_with_vision', 'import_file'):
        setattr(importer, ten, ai_gia)
    from core import claude_read, gemini_keys

    def cam(*a, **k):
        raise AssertionError('không được gọi AI')
    gemini_keys.generate = claude_read.read = cam
    c = A.app.test_client()

    def nhap(duong, **them):
        dem.clear()
        with open(duong, 'rb') as h:
            r_ = c.post('/api/import', data={'file': (io.BytesIO(h.read()), 'de.pdf'), **them})
        return r_.get_json()
    k = nhap(p)
    check('PDF có bản đọc sẵn: 0 lượt AI, đủ câu', k.get('import_method') == 'doc_san' and not dem and
          sum(len(s['questions']) for s in k['document']['sections']) == 14, (k.get('error'), k.get('import_method'), len(dem)))
    check('cấu trúc giữ nguyên: thứ tự phần, phần lẫn nhiều loại câu không bị tách', [s['type'] for s in k['document']['sections']] == [s['type'] for s in S])
    check('có PDF để hiện bên trái, có lời nhắc', os.path.exists(os.path.join(A.UPLOAD_DIR, 'originals', k['original_file'])) and 'Câu 2' in k['import_warning'])
    k = nhap(p, page_range='2')
    check('nhập có chọn trang: vẫn dùng bản đọc sẵn, đúng câu của trang', k['import_method'] == 'doc_san' and not dem and
          [q['number'] for s in k['document']['sections'] for q in s['questions']] == [4, 4, 5, 6], k.get('import_method'))
    with fitz.open(os.path.join(A.UPLOAD_DIR, 'originals', k['original_file'])) as g:
        check('khung bên trái chỉ hiện trang đã chọn', len(g) == 1)
    k = nhap(p_sua)
    check('PDF đã sửa: đi đường AI và báo vì sao', len(dem) == 1 and k['import_method'] != 'doc_san' and 'đã bị sửa' in k['import_warning'], k.get('import_warning'))
    k = nhap(p_mat)
    check('PDF thường: đi đường AI như cũ, không báo gì', len(dem) == 1 and k['import_method'] != 'doc_san' and k['import_warning'] == '', k.get('import_warning'))
    goc = DS.dung_tai_lieu_app
    DS.dung_tai_lieu_app = lambda *a, **kk: 1 / 0
    k = nhap(p)
    DS.dung_tai_lieu_app = goc
    check('bản đọc sẵn hỏng giữa chừng: vẫn nhập được bằng AI', len(dem) == 1 and k.get('success'), k)
    js = open(os.path.join(APP, 'static', 'app.js'), encoding='utf-8').read()
    check('giao diện có câu báo cho cách nhập này', re.search(r"doc_san:\s+' — .*không tốn lượt AI", js))

    # ───────────────────────── E ─────────────────────────
    if '--khong-word' in sys.argv or os.name != 'nt':
        print('E. BỎ QUA (không dùng Word)')
        return
    print('E. Dựng thật bằng Word')
    from tai_lieu.xuat_pdf import xuat_pdf
    z = De()
    z.doan(mau.K_CAU, ('dam', 'Câu 1.'), ' Hình đỏ.')
    z.doan(mau.K_HINH, z.hinh('red', 5))
    z.doan(mau.K_CAU, ('dam', 'Câu 2.'), ' Hình xanh ', z.hinh('blue', 2), ' trong dòng.')
    f2, p2 = z.luu('word.docx'), os.path.join(TMP, 'word.pdf')
    nh = DS.BanNhap(f2)
    r2 = xuat_pdf(f2, p2)
    if not r2['ok']:
        nh.dong()
        print('  BỎ QUA:', r2['loi'])
        return
    kq = DS.gan_doc_san(f2, p2, 11, nh)
    nh.dong()
    b4, _ = DS.doc(p2)
    d4, _ = DS.dung_tai_lieu_app(p2, b4)
    mau_ = []
    for q in d4.sections[0].questions:
        im = PImg.open(os.path.join(importer.IMG_DIR, q.images[0].filename)).convert('RGB') if q.images else None
        mau_.append(im and im.getpixel((im.width // 2, im.height // 2)))
    check('hai hình được định vị và cắt đúng: câu 1 đỏ, câu 2 xanh', kq['ok'] and kq['ghi_chu'] == [] and mau_ == [(255, 0, 0), (0, 0, 255)], (kq, mau_))
    check('dọn sạch thư mục tạm của bản nháp', not os.path.exists(nh.tmp))


try:
    main()
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print(f'\nKẾT QUẢ: {ok} PASS, {fail} FAIL')
sys.exit(1 if fail else 0)
