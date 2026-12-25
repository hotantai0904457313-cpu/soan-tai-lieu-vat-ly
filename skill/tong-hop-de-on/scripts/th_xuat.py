# -*- coding: utf-8 -*-
"""Bước 6–7 — kiểm lời giải bằng Python, ghi tai-lieu.json, dựng 3 file Word và bảng nguồn.

    python th_xuat.py "<thư mục việc>" --kiem                        chỉ kiểm giai.json
    python th_xuat.py "<thư mục việc>" -o "<thư mục giao>"           kiểm → dựng 3 file (tl_dung.py) → bảng nguồn
    thêm --muc-do ca_ai: in cả mức CHƯA duyệt (chỉ để Thầy xem thử, không phát)

giai.json — mỗi câu trong chon.json một mục:
  {"N2-I-10": {"dap_an": "B", "loi_giai": "… Chọn B.", "tinh": "A = 20*1/2; T = 2; 2*pi/T*A"},
   "N1-II-01": {"dap_an": "ĐSĐS", "loi_giai": "a) Đúng. b) Sai: …", "tinh": {"b": "abs(6*cos(2*pi*0.5 - pi/4) - 3*sqrt(2)) < 0.01"}},
   "N3-I-01": {"dap_an": "A", "loi_giai": "…", "kiem": "ly_thuyet"}}
"tinh" là biểu thức Python (gán được, ngăn bằng ;), chỉ dùng số, phép tính và sin cos tan asin acos atan sqrt pi abs
round min max floor ceil. Giá trị cuối cùng được so tự động:
  trắc nghiệm      ra số → phải khớp phương án đã chọn và không khớp phương án khác; ra True/False → phải là True
  trả lời ngắn     ra số → làm tròn đúng tới đáp án
  đúng–sai         từng ý ra True/False → phải khớp Đ/S
Đáp án nguồn (nếu PDF có) khác kết quả giải: không sửa im lặng — phải ghi "lech_nguon": "vì sao", rồi báo Thầy.
"""
import argparse
import ast
import glob
import math
import os
import re
import shutil
import sys

import th_chung as C
import th_chon as K

NHAN = {'trac_nghiem': 'Câu trắc nghiệm nhiều phương án lựa chọn', 'dung_sai': 'Câu trắc nghiệm đúng sai',
        'tra_loi_ngan': 'Câu trắc nghiệm trả lời ngắn', 'tu_luan': 'Tự luận'}
HAM = {k: getattr(math, k) for k in ('sin', 'cos', 'tan', 'asin', 'acos', 'atan', 'sqrt', 'floor', 'ceil', 'pi', 'exp', 'log')}
HAM.update(abs=abs, round=round, min=min, max=max)
_NUT = (ast.Module, ast.Expr, ast.Assign, ast.Name, ast.Load, ast.Store, ast.Constant, ast.BinOp, ast.UnaryOp, ast.Call, ast.Compare,
        ast.BoolOp, ast.operator, ast.unaryop, ast.boolop, ast.cmpop, ast.Tuple)
LA_MA = ('I', 'II', 'III', 'IV')


def tinh(bt: str):
    """Tính biểu thức trong giai.json. Chỉ nhận số học — không gọi được gì ngoài danh sách HAM."""
    cay = ast.parse('\n'.join(x.strip() for x in re.split(r'[;\n]', str(bt)) if x.strip()))
    for n in ast.walk(cay):
        if not isinstance(n, _NUT) or (isinstance(n, ast.Constant) and not isinstance(n.value, (int, float, bool))) \
                or (isinstance(n, ast.Call) and not isinstance(n.func, ast.Name)) \
                or (isinstance(n, ast.Name) and n.id.startswith('_')):
            raise ValueError(f'phép không cho phép: {type(n).__name__}')
    if not cay.body or not isinstance(cay.body[-1], ast.Expr):
        raise ValueError('dòng cuối phải là biểu thức cho kết quả')
    moi = {'__builtins__': {}, **HAM}
    cuoi = ast.Expression(cay.body.pop().value)
    exec(compile(cay, '<tinh>', 'exec'), moi)                   # noqa: S102 — cây cú pháp đã lọc ở trên
    return eval(compile(cuoi, '<tinh>', 'eval'), moi)           # noqa: S307


def so_cua(chu: str):
    """Con số ở đầu một phương án: "$2,5\\sqrt{3}$ cm" → 4,33. None khi không phải một số."""
    s = C.nfc(chu).replace('−', '-').replace('–', '-')
    s = re.sub(r'^\s*[A-D]\s*[.)]\s*', '', s).replace('$', ' ')
    s = re.sub(r'\\(?:text|mathrm)\s*\{[^{}]*\}', ' ', s)
    for _ in range(6):
        m = re.search(r'\\[dt]?frac\s*\{', s)
        if not m:
            break
        a, i = C._nhom(s, m.end() - 1)
        b, j = C._nhom(s, i) if s[i:i + 1] == '{' else (s[i:i + 1], i + 1)
        s = f'{s[:m.start()]}(({a})/({b})){s[j:]}'
    s = re.sub(r'\\sqrt\s*\{([^{}]*)\}', r'sqrt(\1)', s)
    s = re.sub(r'√\s*(\d+)', r'sqrt(\1)', s)
    s = s.replace('\\pi', ' pi ').replace('π', ' pi ').replace('\\cdot', '*').replace('\\times', '*').replace('{', '(').replace('}', ')')
    s = re.sub(r'(?<=\d)\s*\.\s*(?=10\s*\^)', '*', s)              # 2,5.10^{-3}: dấu chấm là phép nhân
    s = re.sub(r'(?<=\d),(?=\d)', '.', s).replace('^', '**')
    m = re.match(r'(?:\s|\d|\.(?=\d)|pi|sqrt|[()+\-*/])+', s)
    if not m or re.match(r'[A-Za-z\\ωφα-ω]', s[m.end():]) and not re.match(r'(?:cm|mm|km|m|s|rad|Hz|kg|g|N|J|W|vòng|lần|dao|giây|Pa|K)\b', s[m.end():]):
        return None
    t = re.sub(r'\s+', ' ', m.group(0)).strip()
    t = re.sub(r'(?<=[\d)i])\s*(?=pi|sqrt|\()', '*', t)
    t = t.replace('sqrt*(', 'sqrt(')
    try:
        v = tinh(t)
        return float(v) if isinstance(v, (int, float)) else None
    except Exception:
        return None


def _gan(a, b, ss=0.01) -> bool:
    return abs(a - b) <= max(ss * abs(b), 1e-9)


def kiem_mot(c: dict, g: dict) -> tuple:
    """Kiểm một câu → (lỗi[], cảnh báo[], cách kiểm: 'python' | 'ly_thuyet')."""
    loi, cb, i = [], [], c['id']
    da, t = str(g.get('dap_an') or '').strip(), g.get('tinh')
    if not str(g.get('loi_giai') or '').strip():
        loi.append(f'{i}: chưa có lời giải')
    mau = {'trac_nghiem': r'[A-D]', 'dung_sai': r'[ĐS]{4}', 'tra_loi_ngan': r'-?\d+(?:,\d+)?'}.get(c['loai'])
    if mau and not re.fullmatch(mau, da):
        loi.append(f'{i}: "dap_an" sai dạng ({da!r})')
        return loi, cb, ''
    if t in (None, '', {}) and g.get('kiem') != 'ly_thuyet':
        loi.append(f'{i}: chưa kiểm — ghi "tinh" (phép tính), hoặc "kiem": "ly_thuyet" nếu câu không có gì để tính')
        return loi, cb, ''
    if t in (None, '', {}):
        return loi, cb, 'ly_thuyet'
    try:
        if c['loai'] == 'dung_sai':
            if not isinstance(t, dict):
                return loi + [f'{i}: "tinh" của câu đúng–sai phải theo từng ý'], cb, ''
            for y, bt in t.items():
                v = tinh(bt)
                if not isinstance(v, bool):
                    loi.append(f'{i} ý {y}: "tinh" phải cho True / False')
                elif v != (da['abcd'.index(y)] == 'Đ'):
                    loi.append(f'{i} ý {y}: Python cho {"Đúng" if v else "Sai"} nhưng đáp án ghi {da["abcd".index(y)]}')
            return loi, cb, 'python'
        v = tinh(t)
        if isinstance(v, bool):
            if not v:
                loi.append(f'{i}: phép kiểm cho False')
        elif c['loai'] == 'trac_nghiem':
            so = [so_cua(x) for x in c['phuong_an']]
            k = 'ABCD'.index(da)
            if so[k] is None:
                loi.append(f'{i}: máy không đọc được phương án {da} thành số — đổi "tinh" thành phép so cho True / False')
            elif not _gan(v, so[k]):
                loi.append(f'{i}: Python ra {v:.6g} nhưng phương án {da} là {so[k]:.6g}')
            else:
                them = ['ABCD'[n] for n, x in enumerate(so) if n != k and x is not None and _gan(v, x)]
                if them:
                    loi.append(f'{i}: kết quả {v:.6g} khớp cả phương án {", ".join(them)}')
        elif c['loai'] == 'tra_loi_ngan':
            le = len(da.split(',')[1]) if ',' in da else 0
            if abs(v - float(da.replace(',', '.'))) > 0.5 * 10 ** -le + 1e-9:
                loi.append(f'{i}: Python ra {v:.6g} nhưng đáp án ghi {da}')
            if len(da) > 4:
                cb.append(f'{i}: đáp án {da} dài hơn 4 ký tự (phiếu tô chỉ có 4 ô)')
    except Exception as e:
        loi.append(f'{i}: "tinh" không chạy được ({type(e).__name__}: {e})')
    return loi, cb, 'python'


_CACH = r'(?:\s|\\[,;:! ]|~|\$)*'                 # khoảng cách giữa số và đơn vị: trống, \, ~, hoặc đơn vị nằm ngoài $


def bien_thanh_don_vi(chu: str, chuan) -> list:
    """Biến viết liền sau con số mà bước chuẩn hoá công thức hiểu là đơn vị: "$1,5T$" → 1,5 tesla. Trả các cụm như vậy.
    chuan = prepare_word_math của app. Đơn vị thật thì viết \\text{…} nên không bị báo oan.

    Chuẩn hoá CẢ TRƯỜNG như lúc dựng Word, không xét từng cụm $…$ rời: bộ máy quyết biến hay đơn vị theo cả dòng
    ("$\\Delta t = 1,5$ s $= 1,5T$" ra chu kì T; "$1,5T$" đứng riêng ra tesla). Rồi so lần thứ k của "số + chữ" ở chuỗi
    gốc với lần thứ k ở chuỗi đã chuẩn hoá: gốc viết liền như biến mà kết quả là \\mathrm thì báo. Hai bên lệch số lần
    (vd đơn vị viết bằng chữ "2\\text{ giây}") thì hễ kết quả có đơn vị là báo — thà nhắc thừa.
    chu = MỘT trường (đề, một phương án, một ý, lời giải), đừng nối nhiều trường rồi mới đưa vào."""
    chu = C.nfc(chu or '').replace('{,}', ',')
    ung, mot = [], chu.replace('$$', '$')
    for sp in re.findall(r'\$([^$]+)\$', mot):
        for m in re.finditer(r'(\d(?:[\d,.]*\d)?)([A-Za-z])(?![A-Za-z])', sp):
            if m.group(0) not in ung:
                ung.append(m.group(0))
    if not ung:
        return []
    sau, ra = chuan(chu), []
    for cum in ung:
        mau = re.compile(r'(?<![\d,.])' + re.escape(cum[:-1]) + '(' + _CACH + r')(\\(?:text|mathrm)\{\s*)?'
                         + cum[-1] + r'(?![^\W\d_])')
        goc, kq = list(mau.finditer(mot)), list(mau.finditer(sau))
        if len(goc) == len(kq):
            co = any(mot.count('$', 0, g.start()) % 2 and not g.group(1) and not g.group(2) and k.group(2)
                     for g, k in zip(goc, kq))                         # số dấu $ đứng trước lẻ = đang ở trong công thức
        else:
            co = any(k.group(2) for k in kq)
        if co:
            ra.append(cum)
    return ra


def _noi_dung_dap_an(c, da) -> str:
    """Đáp án quy về nội dung, để so hai bản cùng câu nhưng đảo phương án."""
    if c['loai'] == 'trac_nghiem' and da in tuple('ABCD') and len(c.get('phuong_an') or []) == 4:
        return ' '.join(C.tach_token(re.sub(r'^\s*[A-D]\s*[.)]', '', c['phuong_an']['ABCD'.index(da)])))
    return str(da).strip()


def kiem_giai(chon, theo, giai, loc) -> dict:
    kq = {'loi': [], 'cb': [], 'cach': {}, 'lech': []}
    trung = {x['giu']: x['bo'] for x in loc.get('trung') or []}
    for i in chon:
        g = giai.get(i)
        if not g:
            kq['loi'].append(f'{i}: chưa giải')
            continue
        l, w, cach = kiem_mot(theo[i], g)
        kq['loi'] += l
        kq['cb'] += w
        kq['cach'][i] = cach
        if l:
            continue
        for j in [i] + trung.get(i, []):
            dn = theo[j].get('dap_an_nguon')
            if dn and _noi_dung_dap_an(theo[j], dn) != _noi_dung_dap_an(theo[i], g['dap_an']):
                if not g.get('lech_nguon'):
                    kq['loi'].append(f'{i}: đáp án nguồn ở {j} là {dn}, giải ra {g["dap_an"]} — xem lại; nếu chắc nguồn sai thì ghi "lech_nguon"')
                else:
                    kq['lech'].append({'cau': i, 'nguon': j, 'dap_an_nguon': dn, 'dap_an': g['dap_an'], 'vi_sao': g['lech_nguon']})
    return kq


def dat_hinh(nguon: str, dich: str, rong_cm=8.0, cao_cm=5.5, phong=1.5):
    """Chép hình vào tài liệu: bỏ lề trắng thừa, rồi đệm lề trắng cho đủ khung rong_cm × cao_cm.
    Bộ dàn trang đặt mọi hình theo bề rộng; có khung thì hình cao không thành nửa trang, hình nhỏ không bị phóng quá `phong` lần."""
    from PIL import Image, ImageChops
    im = Image.open(nguon).convert('RGB')
    muc = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).convert('L').point(lambda v: 255 * (v > 24)).getbbox()
    if muc:
        im = im.crop((max(0, muc[0] - 6), max(0, muc[1] - 6), min(im.width, muc[2] + 6), min(im.height, muc[3] + 6)))
    w = max(im.width, round(im.height * rong_cm / cao_cm), round(rong_cm / 2.54 * 216 / phong))
    khung = Image.new('RGB', (w, im.height), 'white')            # nền trong suốt để lại vệt mảnh ở mép khi Word xuất PDF
    khung.paste(im, ((w - im.width) // 2, 0))
    khung.save(dich, dpi=(216, 216))


def vi_tri(c, nguon) -> str:
    if c['nguon'] == C.SOAN_MOI:
        return 'SOẠN MỚI'
    return f'{c["nguon"]}, trang {c["trang"]}, phần {c["phan"]} câu {c["so"]}'


def lam_tai_lieu(viec, chon, theo, pl, mt, giai, duyet, nguon) -> tuple:
    """→ (tai-lieu.json, {mã câu: 'I.3'}, số ý đã duyệt, tổng ý). Chỉ mức Thầy duyệt đúng bản đề mới được ghi là đã duyệt."""
    hop_le = {i for i in chon if duyet.get(i) and duyet[i]['muc'] == pl[i]['muc'] and duyet[i]['bam'] == K.bam(theo[i])}
    co_duyet = bool(hop_le)
    hinh = os.path.join(viec, 'hinh')
    shutil.rmtree(hinh, ignore_errors=True)
    os.makedirs(hinh)

    def chep(c, ds, *khung):
        for h in ds or []:
            dat_hinh(os.path.join(viec, c['nguon'], 'hinh', h), os.path.join(hinh, h), *khung)
        return list(ds or [])

    phan, cho = [], {}
    for lo in C.LOAI:
        ds = [i for i in chon if theo[i]['loai'] == lo]
        if not ds:
            continue
        lm, cau = LA_MA[len(phan)], []
        for n, i in enumerate(ds, 1):
            c, g = theo[i], giai[i]
            cho[i] = f'{lm}.{n}'
            x = {'so': n, 'de': c.get('de') or ''}
            if lo == 'trac_nghiem':
                x['phuong_an'] = c['phuong_an']
            if lo == 'dung_sai':
                x['y'] = c['y']
            ha = chep(c, c.get('hinh'))
            cung = [j for j in ds if c.get('nhom') and theo[j].get('nhom') == c['nhom'] and theo[j]['nguon'] == c['nguon']]
            if len(cung) > 1:                                   # cả nhóm vào đề: dữ liệu chung in một lần
                x['nhom'] = f'{c["nguon"]}-{c["nhom"]}'
                if i == cung[0]:
                    x['du_lieu_chung'], x['hinh_chung'] = c.get('du_lieu_chung') or '', chep(c, c.get('hinh_chung'))
            elif c.get('nhom'):                                 # chỉ lấy một câu của nhóm: dữ liệu chung thành phần đầu của đề
                x['de'] = ((c.get('du_lieu_chung') or '') + ' ' + x['de']).strip()
                ha = chep(c, c.get('hinh_chung')) + ha
            if ha:
                x['hinh'] = ha
            if any(c.get('hinh_phuong_an') or []):
                x['hinh_phuong_an'] = [chep(c, h, 6.0, 4.5) for h in c['hinh_phuong_an']]
            if lo != 'tu_luan':
                x['dap_an'] = g['dap_an']
            x['loi_giai'] = ('(Câu soạn mới) ' if c['nguon'] == C.SOAN_MOI else '') + g['loi_giai']
            if i in hop_le or not co_duyet:
                x['muc_do'] = pl[i]['muc']
            x['nguon'] = vi_tri(c, nguon)
            cau.append(x)
        phan.append({'loai': lo, 'nhan': f'PHẦN {lm}. {NHAN[lo]}', 'cau': cau})
    dem = lambda ds: sum(len(K.cac_muc(pl[i])) for i in ds)
    return {'tieu_de': mt.get('ten_de') or 'Đề ôn tập', 'khoi': mt.get('khoi'), 'muc_do_da_duyet': co_duyet, 'phan': phan}, cho, dem(hop_le), dem(chon)


# ── BẢNG NGUỒN (Word, chỉ cho giáo viên) ─────────────────────────────────────────────────────────
def _doc_chu(s, n=110) -> str:
    """Đề có LaTeX → chữ thường dễ đọc, cho bảng."""
    s = re.sub(r'\s+', ' ', C.bo_latex(re.sub(r'\*\*', '', s or ''))).strip()
    s = re.sub(r'\s+([.,;:)?])', r'\1', re.sub(r'([(√])\s+', r'\1', s)).replace(' /', '/').replace('/ ', '/')
    s = re.sub(r'(?<=\d)\.(?=\d)', ',', s)
    return s[:n].rstrip() + '…' if len(s) > n else s


def bang_nguon(ra: str, viec, chon, theo, pl, mt, giai, kq_g, kq_c, dg, cho, loc, nguon, y_duyet, y_tong):
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
    NAVY = RGBColor(0x1B, 0x3A, 0x6B)
    d = Document()
    s = d.sections[0]
    s.orientation, s.page_width, s.page_height = WD_ORIENT.LANDSCAPE, Cm(29.7), Cm(21)
    s.left_margin = s.right_margin = Cm(1.5)
    s.top_margin = s.bottom_margin = Cm(1.4)
    st = d.styles['Normal']
    st.font.name, st.font.size = 'Times New Roman', Pt(10.5)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
    st.paragraph_format.space_after, st.paragraph_format.space_before = Pt(3), Pt(0)

    def dong(chu, dam=False, co=None, mau=None, truoc=0):
        p = d.add_paragraph()
        p.paragraph_format.space_before = Pt(truoc)
        for k, x in enumerate(re.split(r'\*\*', chu)):
            r = p.add_run(x)
            r.bold = dam or k % 2 == 1
            if co:
                r.font.size = Pt(co)
            if mau is not None:
                r.font.color.rgb = mau
        return p

    def muc(chu):
        dong(chu, True, 12.5, NAVY, 10).paragraph_format.keep_with_next = True

    def bang(dau, hang, rong):
        t = d.add_table(rows=1, cols=len(dau))
        t.style, t.autofit = 'Table Grid', False
        for r, ds in enumerate([dau] + hang):
            o = t.rows[0].cells if r == 0 else t.add_row().cells
            for k, x in enumerate(ds):
                o[k].width = Cm(rong[k])
                p = o[k].paragraphs[0]
                p.paragraph_format.space_after = Pt(1)
                for m, y in enumerate(re.split(r'\*\*', str(x))):
                    q = p.add_run(y)
                    q.font.size = Pt(9.5)
                    q.bold = r == 0 or m % 2 == 1
                    if r == 0:
                        q.font.color.rgb = RGBColor(255, 255, 255)
                if r == 0:
                    sh = OxmlElement('w:shd')
                    sh.set(qn('w:val'), 'clear')
                    sh.set(qn('w:fill'), '1B3A6B')
                    o[k]._tc.get_or_add_tcPr().append(sh)
            pr = t.rows[r]._tr.get_or_add_trPr()
            pr.append(OxmlElement('w:cantSplit'))
            if r == 0:
                pr.append(OxmlElement('w:tblHeader'))
        d.add_paragraph().paragraph_format.space_after = Pt(2)

    ten_cd = {x['ma']: x['ten'] for x in mt['chu_de']}
    trung = {x['giu']: x['bo'] for x in loc.get('trung') or []}
    dong(f'BẢNG NGUỒN — {mt.get("ten_de") or "Đề ôn tập"}', True, 15, NAVY)
    dong('Dành cho giáo viên, không phát kèm Bản HS.')
    if y_duyet < y_tong:
        dong(f'Mức độ trong bảng là ĐỀ XUẤT, Thầy chưa duyệt ({y_duyet}/{y_tong} ý đã duyệt).', True, None, RGBColor(0xB0, 0x2A, 0x2A))
    else:
        dong(f'Mức độ đã được Thầy duyệt ({y_tong} ý).', True)

    muc('1. Nguồn')
    dung = [theo[i]['nguon'] for i in chon]
    kho_ng = [c['nguon'] for c in theo.values()]
    bang(['Mã', 'File', 'Số trang', 'Câu đọc được', 'Câu vào đề'],
         [[n['ma'], n.get('ten') or n['file'], n['so_trang'], kho_ng.count(n['ma']), dung.count(n['ma'])] for n in nguon]
         + ([[C.SOAN_MOI, 'Câu soạn mới (Thầy cho phép)', '—', kho_ng.count(C.SOAN_MOI), dung.count(C.SOAN_MOI)]] if C.SOAN_MOI in kho_ng else []),
         [1.5, 14, 2.2, 3, 3])

    muc('2. Từng câu trong đề')
    hang = []
    for i in chon:
        c, g, p = theo[i], giai[i], pl[i]
        m = p['muc'] if isinstance(p['muc'], str) else ' '.join(f'{k}:{v}' for k, v in sorted(p['muc'].items()))
        gc = [f'sửa chữ: “{a}” → “{b}”' for a, b in c.get('sua') or []]
        gc += [c['ghi_chu']] if c.get('ghi_chu') else []
        gc += [f'**đáp án nguồn {x["dap_an_nguon"]} ({x["nguon"]}) khác: {x["vi_sao"]}**' for x in kq_g['lech'] if x['cau'] == i]
        gc += [f'**nguồn có lỗi: {c["loi_nguon"]}**'] if c.get('loi_nguon') else []
        hang.append([cho[i], m, ten_cd.get(p['chu_de'], p['chu_de']), _doc_chu(c.get('de'), 90),
                     vi_tri(c, nguon) + ''.join(f'; trùng {vi_tri(theo[j], nguon)}' for j in trung.get(i, [])),
                     g.get('dap_an') or '—', c.get('dap_an_nguon') or '—',
                     {'python': 'Python', 'ly_thuyet': 'lí thuyết'}.get(kq_g['cach'].get(i), ''), '; '.join(gc)])
    bang(['Câu', 'Mức', 'Chủ đề con', 'Đề (rút gọn)', 'Nguồn', 'Đáp án', 'Đáp án nguồn', 'Kiểm bằng', 'Ghi chú'], hang,
         [1.2, 2.1, 2.8, 6.2, 4.6, 1.5, 1.6, 1.7, 5])

    muc('3. Ma trận')
    dong('Mỗi ô: số ý chọn / số ý kho dùng được. Câu đúng–sai tính 4 ý, câu khác 1 ý.')
    mb = [[x.strip() for x in h.strip().strip('|').split('|')] for h in K.bang_ma_tran(kq_c, mt)]
    k = len(mb[0])
    bang(mb[0], mb[2:], [4.2] + [(26.5 - 4.2 - 1.6) / (k - 2)] * (k - 2) + [1.6])
    dat = lambda a, b: 'đạt' if b >= a else f'**thiếu {a - b}**'
    bang(['Yêu cầu', 'Cần', 'Chọn được', 'Kho có', 'Kết luận'],
         [[f'{C.TEN_LOAI[a]} (câu)', b, c, e, dat(b, c)] for a, b, c, e in dg['loai']]
         + [[f'Mức {a} (ý)', b, c, e, dat(b, c)] for a, b, c, e in dg['muc']]
         + [[f'Ô {a}', b, c, e, dat(b, c)] for a, b, c, e in dg['o']], [9, 2.5, 2.5, 2.5, 4])

    muc('4. Thầy cần xem')
    n0 = len(d.paragraphs)
    for x in dg['thieu']:
        dong('• ' + x)
    for x in kq_g['lech']:
        dong(f'• Câu {cho[x["cau"]]}: đáp án nguồn {x["dap_an_nguon"]}, giải lại ra {x["dap_an"]} — {x["vi_sao"]}')
    for c in theo.values():
        if c.get('loi_nguon') and c['id'] not in chon:
            dong(f'• Không dùng {vi_tri(c, nguon)}: {c["loi_nguon"]}')
    if len(d.paragraphs) == n0:
        dong('Không có.')

    muc('5. Câu đã bỏ vì trùng')
    if loc.get('trung'):
        bang(['Giữ', 'Bỏ', 'Vì sao', 'Đề (rút gọn)'],
             [[vi_tri(theo[x['giu']], nguon), '; '.join(vi_tri(theo[j], nguon) for j in x['bo']), x['ly_do'], _doc_chu(theo[x['giu']]['de'], 100)]
              for x in loc['trung']], [5.5, 5.5, 6, 9.5])
    else:
        dong('Không có câu nào trùng hẳn.')
    if loc.get('dang'):
        dong('Cùng dạng, khác số liệu: ' + ' · '.join(', '.join(x['cau']) for x in loc['dang']))
    if loc.get('nghi'):
        muc(f'6. Cặp nghi trùng chưa quyết ({len(loc["nghi"])})')
        dong('Cả hai câu vẫn ở trong kho nhưng không vào cùng một đề.')
        bang(['Câu A', 'Câu B', 'Vì sao nghi'],
             [[f'{x["a"]}: {_doc_chu(theo[x["a"]]["de"], 95)}', f'{x["b"]}: {_doc_chu(theo[x["b"]]["de"], 95)}', x['ly_do']] for x in loc['nghi']], [9.5, 9.5, 7.5])
    d.save(ra)


def main(argv=None) -> int:
    C.utf8()
    ap = argparse.ArgumentParser(description='Kiểm lời giải, dựng đề ôn + bảng nguồn')
    ap.add_argument('viec')
    ap.add_argument('-o', '--ra')
    ap.add_argument('--kiem', action='store_true')
    ap.add_argument('--muc-do', default='duyet', choices=('duyet', 'ca_ai', 'khong'))
    ap.add_argument('--bo-may', default=None, choices=('app', 'goi'))
    a = ap.parse_args(argv)
    kho, loc_, pl, mt = K.nap(a.viec)
    d = lambda t, m: C.doc_json(os.path.join(a.viec, t), m)
    theo = {c['id']: c for c in kho}
    kq_c = K.chon(kho, loc_, pl, mt)
    chon = K.sap_xep(kq_c['chon'], theo, pl, mt)
    cu = d('chon.json', {}).get('cau')
    if cu is None:
        print('Chưa có chon.json — chạy th_chon.py trước')
        return 2
    if cu != chon:
        print('[LỖI] danh sách câu đã đổi so với lần trình Thầy (kho, phân loại hoặc ma trận bị sửa sau đó) — chạy lại th_chon.py và trình lại')
        return 1
    giai = d('giai.json', {})
    kg = kiem_giai(chon, theo, giai, loc_)
    for x in kg['cb']:
        print('  [CẢNH BÁO] ' + x)
    for x in kg['loi']:
        print('  [LỖI] ' + x)
    try:
        sys.path.insert(0, C.tim_cong_cu())
        import tl_nap
        tl_nap.nap(a.bo_may)
        from core.latex_normalize import prepare_word_math
    except Exception:
        prepare_word_math = None
    for i in chon if prepare_word_math else []:
        c = theo[i]
        cum = []
        for truong in (c.get('du_lieu_chung'), c.get('de'), *(c.get('phuong_an') or []), *(c.get('y') or []),
                       (giai.get(i) or {}).get('loi_giai')):
            cum += [x for x in bien_thanh_don_vi(truong or '', prepare_word_math) if x not in cum]
        if cum:
            print(f'  [CẢNH BÁO] {i}: trong Word, {", ".join(cum)} sẽ thành số kèm đơn vị — nếu là biến thì viết cách khác (vd "1,5 \\cdot T")')
    n = list(kg['cach'].values())
    print(f'Lời giải: {len(chon)} câu · kiểm bằng Python {n.count("python")} · lí thuyết {n.count("ly_thuyet")} · đáp án nguồn sai {len(kg["lech"])}')
    for x in kg['lech']:
        print(f'  [BÁO THẦY] {x["cau"]}: nguồn {x["dap_an_nguon"]} · giải {x["dap_an"]} — {x["vi_sao"]}')
    if kg['loi']:
        print(f'→ {len(kg["loi"])} lỗi: sửa giai.json rồi chạy lại.')
        return 1
    if a.kiem:
        return 0
    if not a.ra:
        ap.error('cần -o <thư mục giao>')
    nguon = d('nguon.json', [])
    j, cho, y_duyet, y_tong = lam_tai_lieu(a.viec, chon, theo, pl, mt, giai, d('duyet.json', {}) or {}, nguon)
    C.ghi_json(os.path.join(a.viec, 'tai-lieu.json'), j)
    print(f'Mức độ: {y_duyet}/{y_tong} ý Thầy đã duyệt' + ('' if y_duyet == y_tong else
          ' — ý chưa duyệt KHÔNG in vào đề' if a.muc_do == 'duyet' else ' — BẢN XEM THỬ, đang in cả mức chưa duyệt'))
    cc = C.tim_cong_cu()
    if not cc:
        print('[LỖI] không thấy skill tai-lieu-bai-tap-cong-cu (tl_dung.py) — cài skill đó rồi chạy lại')
        return 2
    sys.path.insert(0, cc)
    import tl_dung
    os.makedirs(a.ra, exist_ok=True)
    ma = tl_dung.main([os.path.join(a.viec, 'tai-lieu.json'), '-o', a.ra, '--muc-do', a.muc_do] + (['--bo-may', a.bo_may] if a.bo_may else []))
    goc = max(glob.glob(os.path.join(glob.escape(a.ra), '* - Bản gốc.docx')), key=os.path.getmtime, default=None)
    if ma or not goc:
        return ma or 1
    bn = goc[:-len('Bản gốc.docx')] + 'Bảng nguồn.docx'
    bang_nguon(bn, a.viec, chon, theo, pl, mt, giai, kg, kq_c, K.danh_gia(kq_c), cho, loc_, nguon, y_duyet, y_tong)
    print(f'  Bảng nguồn: {bn}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
