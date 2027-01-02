# -*- coding: utf-8 -*-
"""KHUNG TRANG của tài liệu: khổ giấy + lề, kiểu đoạn TL-*, đầu trang theo khối, chân trang, logo in chìm.

Chỉ dùng những thứ Word dựng được và giữ nguyên khi Thầy sửa tay: kẻ viền đoạn, nền đoạn, bảng không
viền ở đầu trang, tab. Không hình khối trôi nổi nào ngoài logo chìm (nằm trong header nên tự lặp ở mọi
trang, in ra và lưu PDF đều còn).
"""
import io
import os

from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

from . import mau

TAI_SAN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tai_san')

# Thứ tự phần tử con theo lược đồ OOXML — Word có thể báo file hỏng nếu xếp sai chỗ
_PPR = ('pStyle', 'keepNext', 'keepLines', 'pageBreakBefore', 'framePr', 'widowControl', 'numPr',
        'suppressLineNumbers', 'pBdr', 'shd', 'tabs', 'suppressAutoHyphens', 'kinsoku', 'wordWrap',
        'overflowPunct', 'topLinePunct', 'autoSpaceDE', 'autoSpaceDN', 'bidi', 'adjustRightInd',
        'snapToGrid', 'spacing', 'ind', 'contextualSpacing', 'mirrorIndents', 'suppressOverlap', 'jc',
        'textDirection', 'textAlignment', 'textboxTightWrap', 'outlineLvl', 'divId', 'cnfStyle', 'rPr',
        'sectPr', 'pPrChange')
_RPR = ('rStyle', 'rFonts', 'b', 'bCs', 'i', 'iCs', 'caps', 'smallCaps', 'strike', 'dstrike', 'outline',
        'shadow', 'emboss', 'imprint', 'noProof', 'snapToGrid', 'vanish', 'webHidden', 'color', 'spacing',
        'w', 'kern', 'position', 'sz', 'szCs', 'highlight', 'u', 'effect', 'bdr', 'shd', 'fitText',
        'vertAlign', 'rtl', 'cs', 'em', 'lang', 'eastAsianLayout', 'specVanish', 'oMath')
_TCPR = ('cnfStyle', 'tcW', 'gridSpan', 'hMerge', 'vMerge', 'tcBorders', 'shd', 'noWrap', 'tcMar',
         'textDirection', 'tcFitText', 'vAlign', 'hideMark')
_TBLPR = ('tblStyle', 'tblpPr', 'tblOverlap', 'bidiVisual', 'tblStyleRowBandSize', 'tblStyleColBandSize',
          'tblW', 'jc', 'tblCellSpacing', 'tblInd', 'tblBorders', 'shd', 'tblLayout', 'tblCellMar',
          'tblLook')


def el(tag: str, **attrs):
    e = OxmlElement('w:' + tag)
    for k, v in attrs.items():
        e.set(qn('w:' + k), str(v))
    return e


def chen(cha, con, thu_tu):
    """Đặt `con` vào `cha` đúng thứ tự lược đồ; phần tử cùng tên đã có thì thay."""
    ten = con.tag.split('}')[1]
    cu = cha.find(qn('w:' + ten))
    if cu is not None:
        cha.remove(cu)
    sau = thu_tu[thu_tu.index(ten) + 1:]
    for c in cha:
        if c.tag.split('}')[1] in sau:
            c.addprevious(con)
            return con
    cha.append(con)
    return con


def vien(canh: dict):
    """{'left': (kiểu, cỡ 1/8 pt, cách pt, màu)} → <w:pBdr>. Thứ tự: top, left, bottom, right, between."""
    b = OxmlElement('w:pBdr')
    for k in ('top', 'left', 'bottom', 'right', 'between'):
        if k in canh:
            kieu, co, cach, m = canh[k]
            b.append(el(k, val=kieu, sz=co, space=cach, color=m))
    return b


def dat_vien(p, canh: dict):
    chen(p._p.get_or_add_pPr(), vien(canh), _PPR)


def dat_nen(p_or_style_el, mau_nen: str):
    ppr = p_or_style_el.get_or_add_pPr()
    chen(ppr, el('shd', val='clear', color='auto', fill=mau_nen), _PPR)


def chu(run, dam=None, nghieng=None, co=None, mau_chu=None, phong=None, gach=None, gian=None,
        nen=None, khung=None, ha=None):
    """Định dạng một đoạn chữ (run). Chỉ ghi thuộc tính KHÁC kiểu đoạn."""
    if dam is not None:
        run.bold = dam
    if nghieng is not None:
        run.italic = nghieng
    if co:
        run.font.size = Pt(co)
    if mau_chu:
        run.font.color.rgb = RGBColor.from_string(mau_chu)
    if gach:
        run.underline = True
    rpr = run._r.get_or_add_rPr()
    if phong:
        rf = el('rFonts', ascii=phong, hAnsi=phong, cs=phong, eastAsia=phong)
        chen(rpr, rf, _RPR)
    if gian:                                    # giãn chữ, đơn vị pt
        chen(rpr, el('spacing', val=round(gian * 20)), _RPR)
    if ha:                                      # hạ thấp so với đường chân chữ, đơn vị pt
        chen(rpr, el('position', val=-round(ha * 2)), _RPR)
    if nen:
        chen(rpr, el('shd', val='clear', color='auto', fill=nen), _RPR)
    if khung:
        chen(rpr, el('bdr', val='single', sz=6, space=0, color=khung), _RPR)
    return run


def _phong_kieu(st, phong):
    rpr = st.element.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts')
        rpr.insert(0, rf)
    for k in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
        rf.set(qn(f'w:{k}'), phong)
    for k in ('asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme'):
        rf.attrib.pop(qn(f'w:{k}'), None)


def _kieu(d, ten, **kw):
    """Tạo kiểu đoạn `ten` dựa trên Normal. kw: truoc, sau (pt), can, thut, thut_phai (pt), dong
    ('don' | số pt chính xác), co, dam, mau_chu, giu (keep_with_next), vien, nen, tab [(mm, căn, dẫn)]."""
    st = d.styles.add_style(ten, WD_STYLE_TYPE.PARAGRAPH)
    st.base_style = d.styles['Normal']
    st.quick_style = False
    pf = st.paragraph_format
    pf.space_before, pf.space_after = Pt(kw.get('truoc', 0)), Pt(kw.get('sau', 0))
    can = kw.get('can', 'deu')
    pf.alignment = {'deu': WD_ALIGN_PARAGRAPH.JUSTIFY, 'giua': WD_ALIGN_PARAGRAPH.CENTER,
                    'trai': WD_ALIGN_PARAGRAPH.LEFT, 'phai': WD_ALIGN_PARAGRAPH.RIGHT}[can]
    if kw.get('thut'):
        pf.left_indent = Pt(kw['thut'])
    if kw.get('thut_phai'):
        pf.right_indent = Pt(kw['thut_phai'])
    dong = kw.get('dong')
    if dong == 'don':
        pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    elif dong:
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.line_spacing = Pt(dong)
    if kw.get('giu'):
        pf.keep_with_next = True
    if kw.get('co'):
        st.font.size = Pt(kw['co'])
    if kw.get('dam'):
        st.font.bold = True
    if kw.get('mau_chu'):
        st.font.color.rgb = RGBColor.from_string(kw['mau_chu'])
    ppr = st.element.get_or_add_pPr()
    if kw.get('vien'):
        chen(ppr, vien(kw['vien']), _PPR)
    if kw.get('nen'):
        chen(ppr, el('shd', val='clear', color='auto', fill=kw['nen']), _PPR)
    for mm, can_tab, dan in kw.get('tab', ()):
        pf.tab_stops.add_tab_stop(Mm(mm), can_tab, dan)
    return st


def thut_thanh() -> float:
    """Thụt trái (pt) của đoạn có thanh dọc bên trái để mép ngoài thanh trùng lề trang."""
    return mau.THANH_PT + mau.THANH_CACH_PT


def thanh(mau_thanh: str) -> tuple:
    return ('single', round(mau.THANH_PT * 8), mau.THANH_CACH_PT, mau_thanh)


def vien_dong_cham() -> dict:
    ke = ('dotted', round(mau.DONG_CHAM_KE_PT * 8), 0, mau.MUTED)
    return {'bottom': ke, 'between': ke}


def dong_cham_pt():
    """Chiều cao dòng (pt) để cả dòng + nét chấm = đúng khổ DONG_CHAM_MM; None = theo giãn dòng DONG_CHAM_GIAN."""
    if not mau.DONG_CHAM_MM:
        return None
    return round(mau.DONG_CHAM_MM / 25.4 * 72 - mau.DONG_CHAM_KE_PT, 1)


def dat_trang(d):
    """Khổ A4, lề, kiểu Normal và toàn bộ kiểu TL-*."""
    s = d.sections[0]
    s.page_width, s.page_height = Mm(mau.TRANG_RONG_MM), Mm(mau.TRANG_CAO_MM)
    s.left_margin, s.right_margin = Mm(mau.LE_TRAI_MM), Mm(mau.LE_PHAI_MM)
    s.top_margin, s.bottom_margin = Mm(mau.LE_TREN_MM), Mm(mau.LE_DUOI_MM)
    s.header_distance, s.footer_distance = Mm(mau.LE_TREN_MM), Mm(mau.LE_DUOI_MM)
    s.gutter = 0

    st = d.styles['Normal']
    st.font.name, st.font.size = mau.PHONG, Pt(mau.CO_THAN)
    _phong_kieu(st, mau.PHONG)
    rpr = st.element.get_or_add_rPr()
    for ten in ('color', 'highlight', 'shd', 'b', 'i', 'u', 'caps', 'smallCaps', 'spacing', 'w', 'position'):
        for x in rpr.findall(qn('w:' + ten)):   # kiểu Normal của file nguồn có màu / nét riêng: không để lan sang mẫu
            rpr.remove(x)
    chen(rpr, el('lang', val='vi-VN', eastAsia='vi-VN'), _RPR)
    pf = st.paragraph_format
    pf.space_before, pf.space_after, pf.line_spacing = Pt(0), Pt(0), mau.GIAN_DONG
    pf.widow_control = True

    R = mau.RONG_CHU_MM
    t = thut_thanh()
    _kieu(d, mau.K_TIEU_DE, can='giua', co=mau.CO_TIEU_DE, dam=True, mau_chu=mau.NAVY, sau=3, giu=True)
    _kieu(d, mau.K_HO_TEN, can='trai', co=mau.CO_HO_TEN, truoc=1, sau=2,
          tab=[(R * 0.72, WD_TAB_ALIGNMENT.LEFT, WD_TAB_LEADER.DOTS),
               (R, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)])
    _kieu(d, mau.K_NHAN_GV, can='giua', co=mau.CO_HO_TEN, mau_chu=mau.MUTED, truoc=1, sau=2)
    _kieu(d, mau.K_MUC_LON, can='trai', co=mau.CO_MUC, dam=True, mau_chu=mau.NAVY, truoc=6, sau=3,
          giu=True, vien={'bottom': ('single', 6, 1, mau.NAVY)})
    _kieu(d, mau.K_TIEU_MUC, can='trai', co=mau.CO_MUC, dam=True, mau_chu=mau.NAVY, truoc=5, sau=1,
          giu=True)
    _kieu(d, mau.K_PHUONG_PHAP, truoc=3, sau=3, thut=t, thut_phai=6.5, nen=mau.TINT,
          vien={'top': ('single', 4, 2, mau.TINT), 'left': thanh(mau.AZ),
                'bottom': ('single', 4, 2, mau.TINT), 'right': ('single', 4, 6, mau.TINT)})
    _kieu(d, mau.K_VAN_BAN, truoc=4)
    _kieu(d, mau.K_CAU, truoc=round(mau.CACH_CAU_MM / 25.4 * 72, 2))
    _kieu(d, mau.K_DE)
    _kieu(d, mau.K_PHUONG_AN, can='trai', thut=mau.THUT_PA_PT, truoc=1.5)
    _kieu(d, mau.K_Y, can='trai', thut=mau.THUT_PA_PT, truoc=1.5,
          tab=[(R, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.SPACES)])
    _kieu(d, mau.K_HINH, can='giua', dong='don', truoc=3, sau=2)
    _kieu(d, mau.K_O_DAP_AN, can='trai', thut=mau.THUT_PA_PT, truoc=3, sau=1)
    _kieu(d, mau.K_DONG_CHAM, can='trai', dong=dong_cham_pt(), vien=vien_dong_cham())
    if dong_cham_pt() is None:
        d.styles[mau.K_DONG_CHAM].paragraph_format.line_spacing = mau.DONG_CHAM_GIAN
    _kieu(d, mau.K_LOI_GIAI, thut=t, vien={'left': thanh(mau.NAVY)})
    _kieu(d, mau.K_BANG_DAP_AN, can='trai', co=mau.CO_HO_TEN, truoc=1,
          tab=[(R * k / 8, WD_TAB_ALIGNMENT.LEFT, WD_TAB_LEADER.SPACES) for k in range(1, 8)])
    return s


# ── hình ─────────────────────────────────────────────────────────────────────

def _logo_png(rong_px: int) -> bytes:
    from PIL import Image
    with Image.open(os.path.join(TAI_SAN, 'logo.png')) as im:
        im = im.convert('RGBA')
        im = im.resize((rong_px, round(rong_px * im.height / im.width)), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, 'PNG', optimize=True)
    return buf.getvalue()


def _logo_chim_png(do_dam: float) -> bytes:
    """Logo đã PHA SẴN với nền trắng ở độ đậm `do_dam` — ảnh đặc, không còn độ trong suốt, nên máy
    in / trình xuất PDF nào cũng ra đúng (ảnh trong suốt hay bị một số máy in tô thành ô đen)."""
    from PIL import Image
    with Image.open(os.path.join(TAI_SAN, 'logo.png')) as im:
        im = im.convert('RGBA')
        a = im.getchannel('A').point(lambda v: round(v * max(0.0, min(1.0, do_dam))))
        nen = Image.new('RGB', im.size, (255, 255, 255))
        nen.paste(im.convert('RGB'), mask=a)
        buf = io.BytesIO()
        nen.save(buf, 'PNG', optimize=True)
    return buf.getvalue()


def _ti_le_logo() -> float:
    from PIL import Image
    with Image.open(os.path.join(TAI_SAN, 'logo.png')) as im:
        return im.height / im.width


def _thanh_hinh_noi(run, y_emu: int):
    """Ảnh vừa chèn (trên dòng) → ảnh NẰM SAU CHỮ, giữa trang theo chiều ngang, cách mép trên y_emu."""
    drawing = run._r.find(qn('w:drawing'))
    inline = drawing.find(qn('wp:inline'))
    anchor = OxmlElement('wp:anchor')
    for k, v in (('distT', '0'), ('distB', '0'), ('distL', '0'), ('distR', '0'), ('simplePos', '0'),
                 ('relativeHeight', '251658240'), ('behindDoc', '1'), ('locked', '0'),
                 ('layoutInCell', '1'), ('allowOverlap', '1')):
        anchor.set(k, v)
    sp = OxmlElement('wp:simplePos')
    sp.set('x', '0')
    sp.set('y', '0')
    ph = OxmlElement('wp:positionH')
    ph.set('relativeFrom', 'page')
    al = OxmlElement('wp:align')
    al.text = 'center'
    ph.append(al)
    pv = OxmlElement('wp:positionV')
    pv.set('relativeFrom', 'page')
    po = OxmlElement('wp:posOffset')
    po.text = str(int(y_emu))
    pv.append(po)
    anchor.extend([sp, ph, pv])
    con = {c.tag.split('}')[1]: c for c in inline}
    anchor.append(con['extent'])
    ee = OxmlElement('wp:effectExtent')
    for k in 'ltrb':
        ee.set(k, '0')
    anchor.append(ee)
    anchor.append(OxmlElement('wp:wrapNone'))
    for k in ('docPr', 'cNvGraphicFramePr'):
        if k in con:
            anchor.append(con[k])
    anchor.append(inline.find(qn('a:graphic')))
    drawing.remove(inline)
    drawing.append(anchor)


def _dong_nho(p, cao_pt: float = None):
    """Đoạn chỉ chứa hình / làm khe: dấu đoạn cỡ 1 pt để không đội chiều cao dòng."""
    pf = p.paragraph_format
    pf.space_before = pf.space_after = Pt(0)
    if cao_pt:
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.line_spacing = Pt(cao_pt)
    else:
        pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    ppr = p._p.get_or_add_pPr()
    rpr = ppr.find(qn('w:rPr'))
    if rpr is None:
        rpr = OxmlElement('w:rPr')
        chen(ppr, rpr, _PPR)
    chen(rpr, el('sz', val=2), _RPR)


def _rong_chu_mon(chu_mon: str) -> float:
    """Bề rộng (mm) của "VẬT LÍ 11" Cambria đậm 9 pt giãn 0,12 em — đo bằng phông thật nếu có."""
    gian = mau.CO_MON * 0.12
    try:
        from PIL import ImageFont
        f = ImageFont.truetype(r'C:\Windows\Fonts\cambriab.ttf', 200)
        pt = f.getlength(chu_mon) / 200 * mau.CO_MON
    except Exception:
        pt = sum(2.0 if c == ' ' else 5.0 if c.isdigit() else 5.9 for c in chu_mon)
    return (pt + gian * len(chu_mon)) / 72 * 25.4


def dau_trang(d, section, khoi, logo_chim: bool = True, do_dam: float = mau.LOGO_CHIM_DAM):
    """Dải đầu trang thu gọn: logo · "Lớp lý Thầy Tài" · (khoảng trống) · hình khối · "VẬT LÍ nn",
    kẻ navy bên dưới; đoạn cuối (cao 5 pt = khe tới thân bài) mang logo in chìm."""
    hdr = section.header
    hdr.is_linked_to_previous = False
    p_cuoi = hdr.paragraphs[0]
    p_cuoi.style = d.styles['Normal']
    for r in list(p_cuoi.runs):
        r._r.getparent().remove(r._r)

    chu_mon = f'VẬT LÍ {khoi}' if khoi else 'VẬT LÍ'
    r1 = mau.LOGO_RONG_MM + mau.KHE_MM
    r4 = round(_rong_chu_mon(chu_mon) + mau.KHE_MM + 0.6, 1)
    r2 = 46.0
    rong = [r1, r2, mau.RONG_CHU_MM - r1 - r2 - r4, r4]

    tbl = hdr.add_table(1, 4, Mm(mau.RONG_CHU_MM))
    tbl._tbl.addnext(p_cuoi._p)                 # bảng trước, đoạn khe sau (Word bắt buộc có đoạn cuối)
    tbl.autofit = False
    tpr = tbl._tbl.tblPr
    chen(tpr, el('tblW', w=round(mau.RONG_CHU_MM / 25.4 * 1440), type='dxa'), _TBLPR)
    cm = OxmlElement('w:tblCellMar')
    for k in ('top', 'left', 'bottom', 'right'):
        cm.append(el(k, w=0, type='dxa'))
    chen(tpr, cm, _TBLPR)
    ke = round(mau.KE_DAU_PT * 8)
    for i, (cell, w) in enumerate(zip(tbl.rows[0].cells, rong)):
        tbl.columns[i].width = Mm(w)
        cell.width = Mm(w)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        tcpr = cell._tc.get_or_add_tcPr()
        tb = OxmlElement('w:tcBorders')
        tb.append(el('bottom', val='single', sz=ke, space=0, color=mau.NAVY))
        chen(tcpr, tb, _TCPR)
        tm = OxmlElement('w:tcMar')
        tm.append(el('bottom', w=30, type='dxa'))           # 2 px giữa hình và kẻ
        chen(tcpr, tm, _TCPR)
    c1, c2, c3, c4 = tbl.rows[0].cells

    p = c1.paragraphs[0]
    _dong_nho(p)
    p.add_run().add_picture(io.BytesIO(_logo_png(256)), width=Mm(mau.LOGO_RONG_MM))

    p = c2.paragraphs[0]
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    chu(p.add_run(mau.TEN_LOP), dam=True, nghieng=True, co=mau.CO_TEN_LOP, mau_chu=mau.NAVY9,
        phong=mau.PHONG_DAU)

    p = c3.paragraphs[0]
    _dong_nho(p)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hinh = os.path.join(TAI_SAN, f'khoi-{khoi or mau.KHOI_MAC_DINH_HINH}.png')
    p.add_run().add_picture(hinh, height=Mm(mau.HINH_CAO_MM))

    p = c4.paragraphs[0]
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    chu(p.add_run(chu_mon), dam=True, co=mau.CO_MON, mau_chu=mau.NAVY9, phong=mau.PHONG_DAU,
        gian=mau.CO_MON * 0.12)

    _dong_nho(p_cuoi, mau.CACH_KHOI_PT)
    if logo_chim and do_dam > 0:
        r = p_cuoi.add_run()
        r.add_picture(io.BytesIO(_logo_chim_png(do_dam)), width=Mm(mau.LOGO_CHIM_RONG_MM))
        cao = mau.LOGO_CHIM_RONG_MM * _ti_le_logo()
        y_mm = mau.TRANG_CAO_MM * mau.LOGO_CHIM_TAM - cao / 2
        _thanh_hinh_noi(r, Mm(y_mm))
    return hdr


def chan_trang(d, section):
    """Chân trang: "Lớp lý Thầy Tài · Zalo …" | khẩu hiệu | "Trang n", kẻ mảnh bên trên."""
    ftr = section.footer
    ftr.is_linked_to_previous = False
    khe = ftr.paragraphs[0]
    khe.style = d.styles['Normal']
    _dong_nho(khe, 4)
    p = ftr.add_paragraph()
    p.style = d.styles['Normal']
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.tab_stops.add_tab_stop(Mm(mau.RONG_CHU_MM * 0.605), WD_TAB_ALIGNMENT.CENTER)
    pf.tab_stops.add_tab_stop(Mm(mau.RONG_CHU_MM), WD_TAB_ALIGNMENT.RIGHT)
    dat_vien(p, {'top': ('single', round(mau.KE_CHAN_PT * 8), 3, mau.LINE)})
    co = mau.CO_CHAN
    chu(p.add_run(mau.TEN_LOP), dam=True, co=co, mau_chu=mau.NAVY)
    chu(p.add_run(' · ' + mau.ZALO), co=co, mau_chu=mau.MUTED)
    chu(p.add_run('\t' + mau.KHAU_HIEU), nghieng=True, co=co, mau_chu=mau.MUTED)
    chu(p.add_run('\tTrang '), co=co)
    # Số trang: trường PAGE dạng đầy đủ, mọi mảnh cùng định dạng (dạng fldSimple bị Word trả về cỡ chữ
    # mặc định 12 pt, không đậm)
    def manh(con):
        r = OxmlElement('w:r')
        rp = OxmlElement('w:rPr')
        rp.append(OxmlElement('w:b'))
        rp.append(el('sz', val=round(co * 2)))
        r.append(rp)
        r.append(con)
        p._p.append(r)
    manh(el('fldChar', fldCharType='begin'))
    it = OxmlElement('w:instrText')
    it.set(qn('xml:space'), 'preserve')
    it.text = ' PAGE '
    manh(it)
    manh(el('fldChar', fldCharType='separate'))
    t = OxmlElement('w:t')
    t.text = '1'
    manh(t)
    manh(el('fldChar', fldCharType='end'))
    return ftr
