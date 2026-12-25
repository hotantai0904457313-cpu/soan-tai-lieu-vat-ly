# -*- coding: utf-8 -*-
"""Bộ test offline của gói tai_lieu/ — bộ dàn trang tài liệu bài tập – đề cương (GĐ 1).

Tạo tài liệu mẫu → dựng bản gốc 2-trong-1 → tách Bản HS / Bản GV → ĐỌC NGƯỢC file Word để kiểm:
lề, đầu / chân trang, logo chìm, kiểu đoạn, số dòng chấm, mức độ, lời giải, công thức, bộ soát, và
các tình huống "sau khi chạy VPT" (đổi mã kiểu, mất kiểu đoạn, mất dấu trang).

    python test_tai_lieu.py
"""
import copy
import os
import re
import shutil
import sys
import tempfile
import zipfile

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)

from docx import Document as DocxDoc
from docx.oxml.ns import qn

from core.document_model import Document, Section, Question, Image
from core.exporter import IMG_DIR
from tai_lieu import (dung_tai_lieu, dung_bo_ba, tach_ban, tach_mot, kiem_ban_goc, soat_bo_ba, doc_doan,
                      lap_khoi, uoc_so_dong, mau)
from tai_lieu import mau_thu
from tai_lieu.tach import _chuan

ok = fail = 0


def check(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print('  PASS', name)
    else:
        fail += 1
        print('  FAIL', name, extra)


TMP = tempfile.mkdtemp(prefix='tl_test_')
K = {k: _chuan(v) for k, v in vars(mau).items() if k.startswith('K_') and isinstance(v, str)}


def kieu(doan, ten):
    return [x for x in doan if x['kieu'] == K[ten]]


def cac_cau(doan):
    """[(chữ dòng đầu câu, số dòng chấm, số đoạn lời giải)]"""
    ra = []
    for x in doan:
        if x['kieu'] == K['K_CAU']:
            ra.append([x['chu'], 0, 0])
        elif ra and x['kieu'] == K['K_DONG_CHAM']:
            ra[-1][1] += 1
        elif ra and x['kieu'] == K['K_LOI_GIAI']:
            ra[-1][2] += 1
    return ra


pngs = []
try:
    # ───────────────────────── A. NỘI DUNG (lap_khoi) ─────────────────────────
    print('A. Nội dung: nhóm, loại câu, đáp án, số dòng, mức độ')
    doc = mau_thu.tai_lieu_mau()
    kh = lap_khoi(doc)
    loai = [k['loai'] for k in kh['khoi']]
    check('thứ tự khối: I LÝ THUYẾT → chữ → ví dụ → chữ → II BÀI TẬP → Dạng 1 → Phương pháp → câu',
          loai[:8] == ['muc_lon', 'van_ban', 'cau', 'van_ban', 'muc_lon', 'tieu_muc', 'phuong_phap', 'cau'], loai[:8])
    ml = [k for k in kh['khoi'] if k['loai'] == 'muc_lon']
    check('hai thanh mục lớn I LÝ THUYẾT, II BÀI TẬP',
          [(k['so'], k['ten']) for k in ml] == [('I', 'LÝ THUYẾT'), ('II', 'BÀI TẬP')])
    tm = [k for k in kh['khoi'] if k['loai'] == 'tieu_muc']
    check('nhãn "LÝ THUYẾT" không in lại; 3 tiêu mục Dạng 1–3 tách "Dạng n." khỏi tên',
          [k['dau'] for k in tm] == ['Dạng 1.', 'Dạng 2.', 'Dạng 3.'] and tm[0]['ten'].startswith('Đọc các'))
    pp = [k for k in kh['khoi'] if k['loai'] == 'phuong_phap']
    check('lời dẫn "Phương pháp. …" thành khung Phương pháp, bỏ chữ nhãn',
          len(pp) == 1 and pp[0]['text'].startswith('So sánh'))
    cs = kh['cau']
    check('1 ví dụ + 11 câu, đánh số liền 1…11, ví dụ đánh số riêng',
          [c.nhan for c in cs] == ['Ví dụ 1'] + [f'Câu {i}' for i in range(1, 12)], [c.nhan for c in cs])
    check('loại câu trong phần lẫn lộn: trắc nghiệm / đúng–sai / trả lời ngắn theo từng câu',
          [c.kind for c in cs[1:9]] == ['mcq', 'mcq', 'tf', 'short', 'mcq', 'mcq', 'short', 'mcq'],
          [c.kind for c in cs[1:9]])
    check('phần đã ghi loại: đúng–sai, tự luận', [c.kind for c in cs[9:]] == ['tf', 'essay', 'essay'])
    check('ví dụ trong phần lý thuyết là tự luận', cs[0].vi_du and cs[0].kind == 'essay')
    check('đáp án: B · ĐSĐĐ · 2,5',
          (cs[1].dap_an, cs[3].ma_dap_an(), cs[4].dap_an) == ('B', 'ĐSĐĐ', '2,5'))
    check('chữ đáp án Đúng–Sai gọn', cs[3].chu_dap_an() == 'a) Đ · b) S · c) Đ · d) Đ', cs[3].chu_dap_an())
    check('tự luận không có "đáp án"', not cs[10].co_dap_an and cs[10].chu_dap_an() == '')
    check('số dòng chấm lấy từ q.answer_lines (0 vẫn là 0)',
          [c.so_dong for c in cs] == [3, 0, 2, 3, 2, 2, 1, 2, 2, 3, 5, 6], [c.so_dong for c in cs])
    check('mức độ đã duyệt: NB / TH / VD / VDC, đúng–sai theo từng ý',
          cs[1].muc_do == {'chung': 'NB'} and cs[11].muc_do == {'chung': 'VDC'} and
          cs[9].muc_do == {'a': 'NB', 'b': 'TH', 'c': 'TH', 'd': 'VD'}, (cs[1].muc_do, cs[9].muc_do))
    check('ví dụ ở phần lý thuyết không có mức độ', cs[0].muc_do == {})

    d2 = mau_thu.tai_lieu_mau()
    for s in d2.sections:
        for q in s.questions:
            q.answer_lines = None
    k2 = lap_khoi(d2, so_dong={'mcq': 1, 'essay': 7}, so_dong_cau={d2.sections[2].questions[0].id: 4})
    c2 = k2['cau']
    check('số dòng: đặt riêng cho câu > mặc định theo loại > mặc định của mẫu',
          (c2[1].so_dong, c2[2].so_dong, c2[3].so_dong, c2[4].so_dong, c2[10].so_dong, c2[0].so_dong)
          == (4, 1, 3, 2, 7, 3), [c.so_dong for c in c2])
    check('đánh số theo phần: Dạng 2 bắt đầu lại từ Câu 1',
          [c.nhan for c in lap_khoi(d2, danh_so='theo_phan')['cau']][9:] == ['Câu 1', 'Câu 1', 'Câu 2'])
    d2.sections[2].questions[0].number = 17
    check('đánh số giữ nguyên số trong tài liệu', lap_khoi(d2, danh_so='giu')['cau'][1].nhan == 'Câu 17')

    d3 = mau_thu.tai_lieu_mau()
    q = d3.sections[2].questions[0]
    q.text += ' (đã sửa)'
    c3 = lap_khoi(d3)['cau']
    check('sửa đề → mức đã duyệt hết hiệu lực, không in nữa', c3[1].muc_do == {} and c3[1].chua_duyet == 1)
    check('câu khác không bị ảnh hưởng', c3[2].muc_do == {'chung': 'TH'})
    check("muc_do='khong' → không câu nào có mức", all(not c.muc_do for c in lap_khoi(doc, muc_do='khong')['cau']))
    from core.muc_do import RULESET_VERSION
    from tai_lieu import _app
    it = _app.plan_question(d3.sections[2], q, _app.section_kind(d3.sections[2]), 1)
    q.level_ai = {'ruleset': RULESET_VERSION, 'hash': it['lv']['hash'], 'items': [{'item': 'chung', 'level': 'VD'}]}
    check("mặc định KHÔNG in đề xuất AI chưa duyệt", lap_khoi(d3)['cau'][1].muc_do == {})
    check("muc_do='ca_ai' → in đề xuất AI còn khớp bản đề", lap_khoi(d3, muc_do='ca_ai')['cau'][1].muc_do == {'chung': 'VD'})

    q = d3.sections[2].questions[1]
    q.correct_answer, q.ai_solution = 'D', 'Tính ra 0,4 s. Chọn B.'
    check('Thầy chọn tay thắng lời giải AI', lap_khoi(d3)['cau'][2].dap_an == 'D')
    q.correct_answer, q.ai_solution = '', 'Không kết luận.'
    check('không xác định được đáp án → để trống, không đoán', lap_khoi(d3)['cau'][2].dap_an == '')

    de = Document(title='Đề kiểm tra', grade=10, sections=[
        Section(type='khac', label='', intro='Thời gian làm bài: 45 phút'),
        Section(type='trac_nghiem_lua_chon', label='PHẦN I. TRẮC NGHIỆM', intro='Thí sinh trả lời từ câu 1 đến câu 2.',
                questions=[Question(text='Đơn vị của lực là', options=['A. N.', 'B. J.', 'C. W.', 'D. Pa.']),
                           Question(text='Đơn vị của công là', options=['A. N.', 'B. J.', 'C. W.', 'D. Pa.'])]),
        Section(type='tu_luan', label='PHẦN II. TỰ LUẬN', questions=[Question(text='Phát biểu định luật II Newton.')])])
    kd = lap_khoi(de)
    check('đề không có phần lý thuyết → không in thanh mục lớn',
          not [k for k in kd['khoi'] if k['loai'] == 'muc_lon'] and
          [k['ten'] for k in kd['khoi'] if k['loai'] == 'tieu_muc'] == ['PHẦN I. TRẮC NGHIỆM', 'PHẦN II. TỰ LUẬN'])
    check('lời dẫn thường (không phải Phương pháp) là đoạn văn',
          [k['loai'] for k in kd['khoi']][:3] == ['van_ban', 'tieu_muc', 'van_ban'])

    gh = Document(title='Câu ghép', grade=12, sections=[Section(type='trac_nghiem_lua_chon', label='', questions=[
        Question(text='Chu kì là', options=['A. 1 s.', 'B. 2 s.', 'C. 3 s.', 'D. 4 s.'], group_id='g1',
                 shared_context='Sử dụng dữ liệu sau cho Câu 1 và Câu 2: một vật dao động với $x = 4\\cos(\\pi t)$ (cm).'),
        Question(text='Biên độ là', options=['A. 1 cm.', 'B. 2 cm.', 'C. 3 cm.', 'D. 4 cm.'], group_id='g1')])])
    cg = lap_khoi(gh)['cau']
    check('câu ghép: dữ liệu chung chỉ in ở câu đầu nhóm',
          cg[0].du_lieu_chung.startswith('Sử dụng dữ liệu') and cg[1].du_lieu_chung == '')
    check('ước số dòng theo lời giải: rỗng → 0, một dòng ngắn → 2, không vượt 12',
          (uoc_so_dong(''), uoc_so_dong('$v = 80$ cm/s. Chọn C.'), uoc_so_dong('a\n' * 40)) == (0, 2, 12),
          (uoc_so_dong(''), uoc_so_dong('$v = 80$ cm/s. Chọn C.'), uoc_so_dong('a\n' * 40)))

    # ───────────────────────── B. DỰNG bản gốc ─────────────────────────
    print('B. Dựng bản gốc 2-trong-1 và đọc ngược file Word')
    bc = dung_bo_ba(doc, TMP)
    goc, hs, gv = bc['goc'], bc['hs'], bc['gv']
    check('ra đủ 3 file .docx', all(os.path.getsize(p) > 20000 for p in (goc, hs, gv)))
    check('tên file: "<tiêu đề> - Bản gốc / Bản HS / Bản GV"',
          os.path.basename(goc).endswith(' - Bản gốc.docx') and os.path.basename(hs).endswith(' - Bản HS.docx')
          and os.path.basename(gv).endswith(' - Bản GV.docx'))
    G = doc_doan(goc)
    p0 = G['phan'][0]
    check('khổ A4, lề trái / phải 1 cm, trên / dưới 0,5 cm, đầu / chân trang cách mép 0,5 cm',
          all(abs(p0[k] - v) < 0.06 for k, v in (('rong', 210), ('cao', 297), ('trai', 10), ('phai', 10),
                                                 ('tren', 5), ('duoi', 5), ('dau', 5), ('chan', 5))), p0)
    check('đầu trang: "Lớp lý Thầy Tài" + "VẬT LÍ 11"', 'Lớp lý Thầy Tài' in p0['chu_dau'] and 'VẬT LÍ 11' in p0['chu_dau'])
    check('chân trang: tên lớp · Zalo | khẩu hiệu | Trang',
          all(s in p0['chu_chan'] for s in ('Lớp lý Thầy Tài', 'Zalo 0929144013', 'Kỷ luật', 'Trang')), p0['chu_chan'])
    check('logo in chìm nằm sau chữ, trong header', p0['logo_chim'])
    dx = DocxDoc(goc)
    hdr = dx.sections[0].header
    check('đầu trang là 1 bảng 4 ô (logo · tên lớp · hình khối · tên môn) + 1 đoạn khe',
          len(hdr.tables) == 1 and len(hdr.tables[0].rows[0].cells) == 4 and len(hdr.paragraphs) == 1)
    anh = [n for n in zipfile.ZipFile(goc).namelist() if n.startswith('word/media/')]
    check('file có 3 ảnh: logo, hình khối, logo chìm', len(anh) == 3, anh)
    rpr = hdr.tables[0].rows[0].cells[1].paragraphs[0].runs[0]._r.rPr
    check('tên lớp: Cambria đậm nghiêng 13,5 pt',
          rpr.find(qn('w:rFonts')).get(qn('w:ascii')) == 'Cambria' and rpr.find(qn('w:sz')).get(qn('w:val')) == '27'
          and rpr.find(qn('w:b')) is not None and rpr.find(qn('w:i')) is not None)
    r4 = hdr.tables[0].rows[0].cells[3].paragraphs[0].runs[0]._r.rPr
    check('tên môn: Cambria đậm 9 pt giãn chữ',
          r4.find(qn('w:sz')).get(qn('w:val')) == '18' and int(r4.find(qn('w:spacing')).get(qn('w:val'))) > 15)
    tc1 = hdr.tables[0].rows[0].cells[0]._tc
    ext = tc1.find('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent')
    check('logo đầu trang rộng 7,7 mm', abs(int(ext.get('cx')) / 36000 - 7.7) < 0.05, ext.get('cx'))
    tc3 = hdr.tables[0].rows[0].cells[2]._tc
    ext = tc3.find('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent')
    check('hình khối cao 7,4 mm', abs(int(ext.get('cy')) / 36000 - 7.4) < 0.05, ext.get('cy'))
    anc = hdr._element.find('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}anchor')
    ext = anc.find('{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent')
    check('logo chìm rộng 116,4 mm, căn giữa trang', abs(int(ext.get('cx')) / 36000 - 116.4) < 0.1 and
          anc.find('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}align').text == 'center')
    from PIL import Image as PILImage
    import io
    blobs = [dx.sections[0].header.part.related_parts[r].blob for r in dx.sections[0].header.part.related_parts
             if 'image' in dx.sections[0].header.part.related_parts[r].content_type]
    chim = max(blobs, key=lambda b: PILImage.open(io.BytesIO(b)).size[0] if PILImage.open(io.BytesIO(b)).mode == 'RGB' else 0)
    im = PILImage.open(io.BytesIO(chim))
    toi = min(im.convert('L').getdata())
    check('logo chìm là ảnh đặc đã pha trắng, điểm tối nhất vẫn rất nhạt (đậm 7 %)', im.mode == 'RGB' and toi >= 235, (im.mode, toi))

    D = G['doan']
    check('tiêu đề chủ đề nằm ở THÂN trang, in hoa', kieu(D, 'K_TIEU_DE')[0]['chu'] == 'CHỦ ĐỀ 2. PHƯƠNG TRÌNH DAO ĐỘNG ĐIỀU HOÀ')
    check('dòng Họ và tên / Lớp nằm ở thân, ngay sau tiêu đề',
          D[1]['kieu'] == K['K_HO_TEN'] and D[1]['chu'].startswith('Họ và tên:') and 'Lớp:' in D[1]['chu'])
    check('đủ mọi kiểu đoạn TL-* trong file', all(K[k] in G['ten_kieu'] for k in K), sorted(set(K.values()) - G['ten_kieu']))
    cc = cac_cau(D)
    check('số dòng chấm dưới mỗi câu = đúng N', [c[1] for c in cc] == [3, 0, 2, 3, 2, 2, 1, 2, 2, 3, 5, 6], [c[1] for c in cc])
    check('mỗi câu có lời giải (bài 11 có 2 đoạn)', [c[2] for c in cc] == [1] * 10 + [2, 2], [c[2] for c in cc])
    check('nhãn câu có mức độ: "Câu 1 (NB)." … "Câu 11 (VDC)."',
          cc[1][0].startswith('Câu 1 (NB). ') and cc[11][0].startswith('Câu 11 (VDC). ') and cc[0][0].startswith('Ví dụ 1. '),
          (cc[1][0][:16], cc[11][0][:18]))
    y = kieu(D, 'K_Y')
    check('ý Đúng–Sai: mức độ từng ý + ô ☐ Đ ☐ S',
          y[4]['chu'].startswith('a) (NB) Biên độ') and y[7]['chu'].startswith('d) (VD) ') and
          all(x['chu'].count('☐') == 2 for x in y), y[4]['chu'])
    check('câu Đúng–Sai là 4 dòng chữ, KHÔNG bảng (bất biến B4)', len(y) == 8 and len(dx.tables) == 0)
    pa = kieu(D, 'K_PHUONG_AN')
    check('phương án ngắn xếp 4 trên một dòng bằng tab: 5 câu trắc nghiệm = 5 dòng phương án',
          len(pa) == 5 and all(x['chu'].count('\t') == 3 for x in pa), [x['chu'] for x in pa][:2])
    p_pa = [p for p in dx.paragraphs if p.style.name == mau.K_PHUONG_AN][0]
    check('dòng phương án có 3 dấu tab + 4 nhãn đậm A. B. C. D.',
          p_pa.text.count('\t') == 3 and [r.text for r in p_pa.runs if r.bold] == ['A.', 'B.', 'C.', 'D.'])
    o = kieu(D, 'K_O_DAP_AN')
    check('câu trả lời ngắn có dòng "Đáp án:" + 4 ô', len(o) == 2 and o[0]['chu'].startswith('Đáp án:'))
    p_o = [p for p in dx.paragraphs if p.style.name == mau.K_O_DAP_AN][0]
    check('4 ô đáp án là 4 mảnh chữ có khung', sum(1 for r in p_o.runs if r._r.rPr is not None and
                                                 r._r.rPr.find(qn('w:bdr')) is not None) == 4)
    lg = kieu(D, 'K_LOI_GIAI')
    check('lời giải mở đầu bằng "Đáp án: B. Lời giải."', lg[1]['chu'].startswith('Đáp án: B. Lời giải. So với'), lg[1]['chu'][:40])
    check('đáp án Đúng–Sai và trả lời ngắn ghi ở khối lời giải',
          any(x['chu'].startswith('Đáp án: a) Đ · b) S · c) Đ · d) Đ. Lời giải.') for x in lg) and
          any(x['chu'].startswith('Đáp án: 2,5. Lời giải.') for x in lg))
    bd = kieu(D, 'K_BANG_DAP_AN')
    check('bảng đáp án cuối tài liệu: tiêu đề + 2 hàng + dòng mức độ',
          len(bd) == 4 and bd[0]['chu'] == 'BẢNG ĐÁP ÁN' and bd[1]['chu'].startswith('1. B\t2. B\t3. ĐSĐĐ\t4. 2,5')
          and bd[3]['chu'].startswith('Mức độ: NB 3 · TH 6 · VD 4 · VDC 1'), [x['chu'] for x in bd])
    check('dấu $ đủ cặp ở mọi đoạn', all(x['chu'].count('$') % 2 == 0 for x in D))
    check('công thức đi qua prepare_word_math (đơn vị \\mathrm, không còn \\text)',
          any('\\mathrm{cm}' in x['chu'] for x in D) and not any('\\text{' in x['chu'] for x in D))
    check('công thức ω²A không bị đổi thành ampe', any('\\omega^2A' in x['chu'] for x in D) and
          not any('\\omega^2\\mathrm{A}' in x['chu'] for x in D))

    st = {s.name: s for s in dx.styles}
    dc = st[mau.K_DONG_CHAM]
    pbdr = dc.element.pPr.find(qn('w:pBdr'))
    check('dòng kẻ làm bài: nét chấm dưới + giữa các dòng, giãn dòng 1,15 như Word (không đặt cao cố định)',
          pbdr.find(qn('w:bottom')).get(qn('w:val')) == 'dotted' and pbdr.find(qn('w:between')) is not None
          and dc.paragraph_format.line_spacing == 1.15, dc.paragraph_format.line_spacing)
    check('thân bài giãn dòng 1,15', st['Normal'].paragraph_format.line_spacing == 1.15)
    check('kiểu lời giải có thanh dọc bên trái màu navy',
          st[mau.K_LOI_GIAI].element.pPr.find(qn('w:pBdr')).find(qn('w:left')).get(qn('w:color')) == mau.NAVY)
    check('thân bài Times New Roman 12 pt', st['Normal'].font.name == 'Times New Roman' and st['Normal'].font.size.pt == 12)
    ps_all0 = dx.paragraphs
    cau1 = [p for p in ps_all0 if p.style.name == mau.K_CAU]
    check('hai câu cách nhau 1 mm', abs(st[mau.K_CAU].paragraph_format.space_before.mm - 1.0) < 0.03)
    trong_cau = (mau.K_CAU, mau.K_DE, mau.K_PHUONG_AN, mau.K_Y, mau.K_HINH, mau.K_O_DAP_AN, mau.K_DONG_CHAM, mau.K_LOI_GIAI)
    check('đề, phương án, dòng kẻ, lời giải KHÔNG giữ liền — được ngắt sang trang tự do (Thầy chốt)',
          len(cau1) == 12 and not any(p.paragraph_format.keep_with_next for p in ps_all0 if p.style.name in trong_cau))
    check('tiêu mục "Dạng n" vẫn giữ liền với đoạn sau (không nằm trơ cuối trang)',
          all(p.paragraph_format.keep_with_next or p.style.paragraph_format.keep_with_next
              for p in ps_all0 if p.style.name == mau.K_TIEU_MUC))
    ps_all = dx.paragraphs
    i = next(i for i, p in enumerate(ps_all) if p.text.startswith('Ví dụ 1.'))
    vd = ps_all[i]
    check('ví dụ có thanh vàng bên trái', vd._p.pPr.find(qn('w:pBdr')).find(qn('w:left')).get(qn('w:color')) == mau.AMB)
    dong_vd = ps_all[i + 1:i + 4]
    check('dòng chấm trong ví dụ giữ thanh vàng + nét chấm',
          all(p.style.name == mau.K_DONG_CHAM and p._p.pPr.find(qn('w:pBdr')).find(qn('w:left')) is not None
              and p._p.pPr.find(qn('w:pBdr')).find(qn('w:bottom')).get(qn('w:val')) == 'dotted' for p in dong_vd))
    nen = [p for p in dx.paragraphs if p.text.startswith('1. Phương trình')][0]
    check('lý thuyết: tên mục đậm xanh, công thức ngay sau tên mục có nền nhạt',
          nen.runs[0].bold and any(r._r.rPr is not None and r._r.rPr.find(qn('w:shd')) is not None for r in nen.runs))
    ml_p = [p for p in dx.paragraphs if p.style.name == mau.K_MUC_LON]
    check('thanh mục lớn: ô số La Mã nền navy chữ trắng', len(ml_p) == 2 and
          ml_p[0].runs[0]._r.rPr.find(qn('w:shd')).get(qn('w:fill')) == mau.NAVY and 'LÝ THUYẾT' in ml_p[0].text)
    bm = [b.get(qn('w:name')) for b in dx.element.body.iter(qn('w:bookmarkStart'))]
    check('mỗi đoạn chỉ-HS / chỉ-GV có một dấu trang ẩn dự phòng',
          len(bm) == bc['doan_chi_hs'] + bc['doan_chi_gv'] == sum(1 for x in D if x['loai']) and len(set(bm)) == len(bm))
    check('báo cáo dựng: 11 câu, 1 ví dụ, 31 dòng chấm',
          (bc['so_cau'], bc['so_vi_du'], bc['dong_cham'], bc['khoi']) == (11, 1, 31, 11), bc['dong_cham'])
    check('thuộc tính file ghi số đoạn đánh dấu', re.search(r'TL1 hs=\d+ gv=\d+ cau=12', dx.core_properties.keywords or ''))

    for kh_, chu_ in ((10, 'VẬT LÍ 10'), (12, 'VẬT LÍ 12')):
        p = os.path.join(TMP, f'k{kh_}.docx')
        dung_tai_lieu(doc, p, khoi=kh_)
        check(f'đầu trang khối {kh_}', chu_ in doc_doan(p)['phan'][0]['chu_dau'])
    d0 = mau_thu.tai_lieu_mau()
    d0.grade = None
    p = os.path.join(TMP, 'k0.docx')
    b0 = dung_tai_lieu(d0, p, logo_chim=False, bang_dap_an=False, muc_do='khong')
    F = doc_doan(p)
    check('tài liệu chưa ghi lớp: đầu trang chỉ ghi "VẬT LÍ"', F['phan'][0]['chu_dau'].rstrip().endswith('VẬT LÍ'), F['phan'][0]['chu_dau'])
    check('tắt logo chìm / bảng đáp án / mức độ', not F['phan'][0]['logo_chim'] and not kieu(F['doan'], 'K_BANG_DAP_AN')
          and not any('(NB)' in x['chu'] or '(TH)' in x['chu'] for x in F['doan']))

    # hình, bảng Markdown
    from PIL import Image as PI
    fn = 'tl_test_hinh.png'
    PI.new('RGB', (400, 240), (200, 220, 240)).save(os.path.join(IMG_DIR, fn))
    pngs.append(fn)
    dh = Document(title='Có hình', grade=12, sections=[Section(type='tu_luan', label='Dạng 1. Đồ thị', questions=[
        Question(text='Cho đồ thị như hình. Tính chu kì.\n| t (s) | 0 | 1 |\n|---|---|---|\n| x (cm) | 4 | 0 |',
                 images=[Image(filename=fn, width=400, height=240)],
                 ai_solution='Đọc đồ thị: $T = 4$ s.\n| Đại lượng | Giá trị |\n|---|---|\n| T | 4 s |'),
        Question(text='Câu thiếu hình.', images=[Image(filename='khong_co_file.png', width=10, height=10)])])])
    bh = dung_bo_ba(dh, TMP, ten='co hinh')
    Gh, Hh, Vh = doc_doan(bh['goc']), doc_doan(bh['hs']), doc_doan(bh['gv'])
    hinh = lambda F: sum(x['hinh'] for x in F['doan'])
    check('hình của câu + bảng Markdown trong đề thành ảnh; bảng trong lời giải chỉ có ở bản GV',
          (hinh(Gh), hinh(Hh), hinh(Vh)) == (3, 2, 3), (hinh(Gh), hinh(Hh), hinh(Vh)))
    check('không còn dòng |…| của bảng Markdown', not any('|' in x['chu'] for x in Gh['doan']))
    check('thiếu file hình → ghi chú, không sập', bh['hinh_can'] == 2 and bh['hinh_co'] == 1 and
          any('thiếu file hình' in g for g in bh['ghi_chu']), bh['ghi_chu'])
    check('bộ soát sạch với tài liệu có hình', soat_bo_ba(bh['goc'], bh['hs'], bh['gv'], bh['chi_tiet']) == [])

    # ───────────────────────── C. TÁCH bản ─────────────────────────
    print('C. Tách Bản học sinh / Bản giáo viên')
    H, V = doc_doan(hs), doc_doan(gv)
    check('Bản HS: không còn đoạn lời giải / bảng đáp án / nhãn bản GV',
          not any(x['kieu'] in (K['K_LOI_GIAI'], K['K_BANG_DAP_AN'], K['K_NHAN_GV']) for x in H['doan']))
    chu_hs = '\n'.join(x['chu'] for x in H['doan'])
    check('Bản HS: không còn chữ nào của lời giải',
          'Lời giải' not in chu_hs and 'Chọn B' not in chu_hs and '2,5 dao động' not in chu_hs and 'BẢNG ĐÁP ÁN' not in chu_hs)
    check('Bản HS giữ đủ dòng chấm, ô đáp án, dòng họ tên',
          len(kieu(H['doan'], 'K_DONG_CHAM')) == 31 and len(kieu(H['doan'], 'K_O_DAP_AN')) == 2 and len(kieu(H['doan'], 'K_HO_TEN')) == 1)
    check('Bản GV: không còn dòng chấm / ô đáp án / dòng họ tên',
          not any(x['kieu'] in (K['K_DONG_CHAM'], K['K_O_DAP_AN'], K['K_HO_TEN']) for x in V['doan']))
    check('Bản GV giữ nguyên mọi đoạn lời giải + bảng đáp án',
          [x['chu'] for x in V['doan'] if x['loai'] == 'gv'] == [x['chu'] for x in D if x['loai'] == 'gv'])
    check('Bản GV có dòng "Bản giáo viên — có lời giải"', kieu(V['doan'], 'K_NHAN_GV')[0]['chu'] == mau.NHAN_GV)
    check('mức độ có ở CẢ Bản HS lẫn Bản GV',
          sum(len(re.findall(r'\((?:NB|TH|VD|VDC)\)', x['chu'])) for x in H['doan'] if x['loai'] is None) == 14 ==
          sum(len(re.findall(r'\((?:NB|TH|VD|VDC)\)', x['chu'])) for x in V['doan'] if x['loai'] is None))
    dv = DocxDoc(gv)
    gach = [r.text for p in dv.paragraphs if p.style.name == mau.K_PHUONG_AN for r in p.runs if r.underline]
    check('Bản GV: chữ cái phương án đúng được gạch chân', gach == ['B.', 'B.', 'C.', 'B.', 'C.'], gach)
    yv = [p.text for p in dv.paragraphs if p.style.name == mau.K_Y]
    check('Bản GV: ô ☐ Đ ☐ S đổi thành Đúng / Sai', [t.split('\t')[-1] for t in yv] ==
          ['Đúng', 'Sai', 'Đúng', 'Đúng', 'Sai', 'Đúng', 'Đúng', 'Đúng'] and not any('☐' in t for t in yv), yv[:2])
    dh_ = DocxDoc(hs)
    check('Bản HS: phương án không bị gạch chân, ô Đ/S còn nguyên',
          not any(r.underline for p in dh_.paragraphs for r in p.runs) and
          all(p.text.count('☐') == 2 for p in dh_.paragraphs if p.style.name == mau.K_Y))
    check('bản gốc không bị sửa khi tách', [x['chu'] for x in doc_doan(goc)['doan']] == [x['chu'] for x in D])
    loi = soat_bo_ba(goc, hs, gv, bc['chi_tiet'])
    check('bộ soát S1–S8: SẠCH', loi == [], loi)
    p = os.path.join(TMP, 'truc_tiep_hs.docx')
    dung_tai_lieu(doc, p, ban='hs')
    check("dung_tai_lieu(ban='hs') cho đúng Bản HS", [x['chu'] for x in doc_doan(p)['doan']] == [x['chu'] for x in H['doan']])

    # giữ liền trang: đoạn cuối của một câu không bao giờ dính sang câu sau (lỗi "trang 1 trống")
    def chuoi_dai_nhat(duong):
        dai = hien = 0
        for p in DocxDoc(duong).paragraphs:
            hien = hien + 1 if p.paragraph_format.keep_with_next else 0
            dai = max(dai, hien)
        return dai

    def cuoi_cau_dinh(duong):
        ps = DocxDoc(duong).paragraphs
        return sum(1 for p, q in zip(ps, ps[1:]) if q.style.name == mau.K_CAU and p.paragraph_format.keep_with_next
                   and p.style.name not in (mau.K_TIEU_MUC, mau.K_MUC_LON, mau.K_TIEU_DE))
    khong = {k: 0 for k in ('mcq', 'tf', 'short', 'essay', 'vi_du')}
    dk = mau_thu.tai_lieu_mau()
    for s in dk.sections:
        for q in s.questions:
            q.answer_lines = None
    bk = dung_bo_ba(dk, TMP, ten='khong dong', so_dong=khong)
    check('Bản HS không dòng chấm: không còn dòng chấm, câu không dính nhau thành chuỗi',
          len(kieu(doc_doan(bk['hs'])['doan'], 'K_DONG_CHAM')) == 0 and cuoi_cau_dinh(bk['hs']) == 0
          and chuoi_dai_nhat(bk['hs']) <= 6, (cuoi_cau_dinh(bk['hs']), chuoi_dai_nhat(bk['hs'])))
    check('cả ba bản mẫu: đoạn cuối câu không giữ liền với câu sau',
          (cuoi_cau_dinh(goc), cuoi_cau_dinh(hs), cuoi_cau_dinh(gv)) == (0, 0, 0),
          (cuoi_cau_dinh(goc), cuoi_cau_dinh(hs), cuoi_cau_dinh(gv)))
    hs_p = DocxDoc(hs).paragraphs
    i4 = next(i for i, p in enumerate(hs_p) if p.text.startswith('Câu 4'))
    check('câu trả lời ngắn: đề → ô đáp án → dòng kẻ, không đoạn nào giữ liền',
          hs_p[i4 + 1].style.name == mau.K_O_DAP_AN and hs_p[i4 + 2].style.name == mau.K_DONG_CHAM
          and not any(p.paragraph_format.keep_with_next for p in hs_p[i4:i4 + 3]))
    gv_p = DocxDoc(gv).paragraphs
    j1 = next(i for i, p in enumerate(gv_p) if p.text.startswith('Câu 1 '))
    check('Bản GV: đề → phương án → lời giải, không đoạn nào giữ liền',
          gv_p[j1 + 1].style.name == mau.K_PHUONG_AN and gv_p[j1 + 2].style.name == mau.K_LOI_GIAI
          and not any(p.paragraph_format.keep_with_next for p in gv_p[j1:j1 + 3]))
    # bật lại giữ liền (mau.GIU_LIEN_CAU = True) vẫn phải đúng quy tắc cũ
    mau.GIU_LIEN_CAU = True
    try:
        bg = dung_bo_ba(doc, TMP, ten='giu lien')
        g_p = DocxDoc(bg['hs']).paragraphs
        g4 = next(i for i, p in enumerate(g_p) if p.text.startswith('Câu 4'))
        check('bật GIU_LIEN_CAU: đề → ô đáp án → dòng kẻ đầu đi liền, đoạn cuối câu không dính câu sau',
              g_p[g4].paragraph_format.keep_with_next and g_p[g4 + 1].paragraph_format.keep_with_next
              and not g_p[g4 + 2].paragraph_format.keep_with_next and cuoi_cau_dinh(bg['hs']) == 0)
    finally:
        mau.GIU_LIEN_CAU = False

    # bộ soát phải BẮT được lỗi
    xau = os.path.join(TMP, 'hs_xau.docx')
    dxau = DocxDoc(hs)
    dxau.add_paragraph('Đáp án: B. Lời giải. So với phương trình tổng quát.')
    cham = [p for p in dxau.paragraphs if p.style.name == mau.K_DONG_CHAM][0]
    cham._p.getparent().remove(cham._p)
    dxau.save(xau)
    loi = soat_bo_ba(goc, xau, gv, bc['chi_tiet'])
    check('bộ soát bắt được: Bản HS lộ lời giải', any(l.startswith('S1') for l in loi), loi)
    check('bộ soát bắt được: thiếu dòng chấm', any(l.startswith('S2') for l in loi), loi)
    check('bộ soát bắt được: Bản GV còn dòng chấm', any(l.startswith('S3') for l in soat_bo_ba(goc, hs, hs)))

    # ───────────────────────── D. SAU KHI CHẠY VPT ─────────────────────────
    print('D. Bản gốc sau khi qua công cụ khác (mô phỏng VPT / Word)')
    k0 = kiem_ban_goc(goc)
    check('soi bản gốc: kiểu đoạn còn nguyên', k0['cach'] == 'kieu' and k0['thieu'] == 0 and
          (k0['chi_hs'], k0['chi_gv']) == (bc['doan_chi_hs'], bc['doan_chi_gv']), k0)

    def bien_doi(ten, ham):
        d = DocxDoc(goc)
        ham(d)
        p = os.path.join(TMP, ten)
        d.save(p)
        return p

    # (1) Word tiếng Việt đổi MÃ kiểu, giữ TÊN kiểu (đã gặp thật: BodyText → ThnVnban)
    def doi_ma(d):
        for s in d.styles.element.iter(qn('w:style')):
            sid = s.get(qn('w:styleId'))
            if sid.startswith('TL-'):
                s.set(qn('w:styleId'), 'Kiu' + sid[3:])
        for ps in d.element.body.iter(qn('w:pStyle')):
            v = ps.get(qn('w:val'))
            if v.startswith('TL-'):
                ps.set(qn('w:val'), 'Kiu' + v[3:])
    p1 = bien_doi('X - Bản gốc_MathType_24_12_2026_h22_30_1.docx', doi_ma)
    kq = tach_ban(p1)
    check('đổi mã kiểu (giữ tên): vẫn tách theo kiểu đoạn', kq['kiem']['cach'] == 'kieu' and
          [x['chu'] for x in doc_doan(kq['hs'])['doan']] == [x['chu'] for x in H['doan']])
    check('tên file ra bỏ đuôi _MathType_… của VPT',
          os.path.basename(kq['hs']) == 'X - Bản HS.docx' and os.path.basename(kq['gv']) == 'X - Bản GV.docx', kq['hs'])

    # (2) mất hết kiểu đoạn chỉ-HS / chỉ-GV → dự phòng bằng dấu trang
    def mat_kieu(d):
        tk = {s.get(qn('w:styleId')): s.find(qn('w:name')).get(qn('w:val')) for s in d.styles.element.iter(qn('w:style'))}
        for ps in list(d.element.body.iter(qn('w:pStyle'))):
            if tk.get(ps.get(qn('w:val'))) in mau.KIEU_CHI_HS + mau.KIEU_CHI_GV:
                ps.getparent().remove(ps)
    p2 = bien_doi('mat_kieu.docx', mat_kieu)
    k2 = kiem_ban_goc(p2)
    check('mất kiểu đoạn: nhận ra nhờ dấu trang', k2['cach'] == 'dau_trang' and k2['theo_kieu'] == 0 and k2['thieu'] == 0, k2['ket_luan'])
    kq2 = tach_ban(p2, ten='mat kieu')
    check('mất kiểu đoạn: Bản HS / Bản GV vẫn đủ và đúng',
          [x['chu'] for x in doc_doan(kq2['hs'])['doan']] == [x['chu'] for x in H['doan']] and
          [x['chu'] for x in doc_doan(kq2['gv'])['doan'] if not x['kieu'] == K['K_Y']] ==
          [x['chu'] for x in V['doan'] if not x['kieu'] == K['K_Y']])

    # (3) mất cả kiểu lẫn dấu trang ở vài đoạn → báo thiếu
    def mat_ca_hai(d):
        mat_kieu(d)
        n = 0
        for b in list(d.element.body.iter(qn('w:bookmarkStart'))):
            if n < 5:
                b.getparent().remove(b)
                n += 1
    k3 = kiem_ban_goc(bien_doi('mat_ca_hai.docx', mat_ca_hai))
    check('mất cả hai dấu ở 5 đoạn: báo "thiếu 5"', k3['cach'] == 'thieu' and k3['thieu'] == 5, k3['ket_luan'])

    # (4) file không phải bản gốc tài liệu
    la = os.path.join(TMP, 'la.docx')
    dl = DocxDoc()
    dl.add_paragraph('Một file Word bất kỳ')
    dl.save(la)
    check('file lạ: soi báo "mat"', kiem_ban_goc(la)['cach'] == 'mat')
    try:
        tach_ban(la)
        check('file lạ: tách báo lỗi rõ ràng', False)
    except ValueError as e:
        check('file lạ: tách báo lỗi rõ ràng', 'không tách được' in str(e))

    # (5) công thức đã thành đối tượng (mô phỏng: thay chữ $…$ bằng mảnh khác) — tách không đụng tới
    def thay_cong_thuc(d):
        for t in d.element.body.iter(qn('w:t')):
            if t.text and '$' in t.text:
                t.text = re.sub(r'\$[^$]+\$', '⟦MT⟧', t.text)
    p5 = bien_doi('da_chuyen.docx', thay_cong_thuc)
    kq5 = tach_ban(p5, ten='da chuyen')
    H5, V5 = doc_doan(kq5['hs']), doc_doan(kq5['gv'])
    check('sau khi công thức đã chuyển: tách đủ, mảnh công thức còn nguyên ở đoạn được giữ',
          kq5['kiem']['dau_do_la_con'] == 0 and len(kieu(H5['doan'], 'K_DONG_CHAM')) == 31 and
          not any(x['loai'] == 'gv' for x in H5['doan']) and
          sum(x['chu'].count('⟦MT⟧') for x in V5['doan']) == sum(x['chu'].count('⟦MT⟧') for x in doc_doan(p5)['doan']))
    check('sau khi chuyển công thức: Bản GV vẫn tô được đáp án', kq5['gv_bc']['to_dap_an'] == {'phuong_an': 5, 'y': 8}, kq5['gv_bc'])

    # (6) Thầy sửa đáp án trong Word rồi mới tách → Bản GV tô theo đáp án đã sửa
    def sua_dap_an(d):
        for p in d.paragraphs:
            if p.style.name == mau.K_LOI_GIAI and p.text.startswith('Đáp án: B. Lời giải. So với'):
                for r in p.runs:
                    if r.text == 'B.':
                        r.text = 'D.'
    kq6 = tach_ban(bien_doi('sua_dap_an.docx', sua_dap_an), ten='sua dap an')
    g6 = [r.text for p in DocxDoc(kq6['gv']).paragraphs if p.style.name == mau.K_PHUONG_AN for r in p.runs if r.underline]
    check('sửa đáp án trong Word rồi tách: gạch chân theo đáp án mới', g6[0] == 'D.', g6)

    # (7) đoạn chỉ-GV nằm trong bảng
    def them_bang(d):
        t = d.add_table(1, 2)
        t.rows[0].cells[0].paragraphs[0].style = d.styles[mau.K_LOI_GIAI]
        t.rows[0].cells[0].paragraphs[0].add_run('Lời giải trong bảng')
        t.rows[0].cells[1].paragraphs[0].style = d.styles[mau.K_LOI_GIAI]
        t2 = d.add_table(1, 2)
        t2.rows[0].cells[0].paragraphs[0].add_run('Ô dùng chung')
        t2.rows[0].cells[1].paragraphs[0].style = d.styles[mau.K_LOI_GIAI]
        t2.rows[0].cells[1].paragraphs[0].add_run('Ô chỉ GV')
        d.add_paragraph('Hết')
    p7 = bien_doi('co_bang.docx', them_bang)
    out7 = os.path.join(TMP, 'co_bang_hs.docx')
    tach_mot(p7, out7, 'hs')
    d7 = DocxDoc(out7)
    check('bảng toàn đoạn chỉ-GV bị bỏ cả bảng; bảng lẫn lộn chỉ xoá chữ ở ô chỉ-GV, ô vẫn còn một đoạn',
          len(d7.tables) == 1 and d7.tables[0].rows[0].cells[0].text == 'Ô dùng chung' and
          d7.tables[0].rows[0].cells[1].text == '' and len(d7.tables[0].rows[0].cells[1].paragraphs) == 1)

    # ───────────────────────── E. FILE THỬ VPT ─────────────────────────
    print('E. File nhỏ để Thầy chạy VPT')
    pv = os.path.join(TMP, 'thu_vpt.docx')
    bv = dung_tai_lieu(mau_thu.tai_lieu_thu_vpt(), pv)
    Fv = doc_doan(pv)
    co = {x['kieu'] for x in Fv['doan']}
    check('file thử VPT có mặt mọi kiểu đoạn cần kiểm',
          all(K[k] in co for k in ('K_CAU', 'K_PHUONG_AN', 'K_Y', 'K_O_DAP_AN', 'K_DONG_CHAM', 'K_LOI_GIAI',
                                   'K_BANG_DAP_AN', 'K_HO_TEN', 'K_NHAN_GV', 'K_PHUONG_PHAP', 'K_MUC_LON')), co)
    check('file thử VPT: công thức ở đề, phương án, ý, lời giải',
          all(any('$' in x['chu'] for x in kieu(Fv['doan'], k)) for k in ('K_CAU', 'K_PHUONG_AN', 'K_Y', 'K_LOI_GIAI')))
    check('file thử VPT gọn (≤ 6 câu)', bv['so_cau'] + bv['so_vi_du'] <= 6, bv['so_cau'])

    # ───────────────────────── F. ĐỔI SỐ DÒNG + BỘ SKILL (GĐ 3) ─────────────────────────
    print('F. Đổi số dòng kẻ trên file đã có')
    import hashlib
    import json
    import subprocess
    from tai_lieu.doi_dong import doi_dong, ds_cau
    fd = os.path.join(TMP, 'doi')
    bd = dung_bo_ba(mau_thu.tai_lieu_mau(), fd, ten='goc')
    truoc = ds_cau(bd['goc'])
    check('ds_cau đọc đúng nhãn + số dòng của mọi câu',
          [(c['nhan'], c['so_dong']) for c in truoc] == [(c['nhan'], c['so_dong']) for c in bd['chi_tiet']], truoc)
    check('ds_cau nhận đúng loại câu',
          [c['loai'] for c in truoc] == ['vi_du' if c['nhan'].startswith('Ví dụ') else c['kind'] for c in bd['chi_tiet']])
    moi = os.path.join(fd, 'moi.docx')
    kd = doi_dong(bd['goc'], moi, theo_stt={2: 3, 1: 1}, theo_loai={'essay': 8, 'short': 0})
    mong = [1 if c['stt'] == 1 else 3 if c['stt'] == 2 else 8 if c['loai'] == 'essay' else
            0 if c['loai'] == 'short' else c['so_dong'] for c in truoc]
    check('đổi từng câu (kể cả 0 → 3) và đổi theo loại ra đúng số dòng', [c['so_dong'] for c in ds_cau(moi)] == mong,
          [c['so_dong'] for c in ds_cau(moi)])
    chung = lambda f: [x['chu'] for x in doc_doan(f)['doan'] if x['kieu'] != K['K_DONG_CHAM']]
    check('mọi đoạn khác giữ nguyên chữ và thứ tự', chung(moi) == chung(bd['goc']))
    k9 = kiem_ban_goc(moi)
    check('sau khi đổi: bộ soi bản gốc vẫn thấy đủ, dấu trang khớp số đoạn',
          k9['cach'] == 'kieu' and k9['dau_trang_con']['hs'] == k9['chi_hs'], k9['ket_luan'])
    ten_dt = [b.get(qn('w:name')) for b in DocxDoc(moi).element.body.iter(qn('w:bookmarkStart'))]
    id_dt = [b.get(qn('w:id')) for b in DocxDoc(moi).element.body.iter(qn('w:bookmarkStart'))]
    check('dấu trang không trùng tên / mã', len(set(ten_dt)) == len(ten_dt) and len(set(id_dt)) == len(id_dt))
    kq9 = tach_ban(moi, fd, ten='moi')
    check('tách lại từ file đã đổi dòng: bộ soát sạch', soat_bo_ba(moi, kq9['hs'], kq9['gv'], cong_thuc=False) == [])
    for ten_ca, ham in (('Bản GV', lambda: doi_dong(kq9['gv'], os.path.join(fd, 'x.docx'), theo_stt={1: 2})),
                        ('câu không tồn tại', lambda: doi_dong(moi, os.path.join(fd, 'x.docx'), theo_stt={99: 2})),
                        ('loại lạ', lambda: doi_dong(moi, os.path.join(fd, 'x.docx'), theo_loai={'tn': 2}))):
        try:
            ham()
            check(f'từ chối {ten_ca}', False)
        except ValueError:
            check(f'từ chối {ten_ca}', not os.path.exists(os.path.join(fd, 'x.docx')))

    print('G. Bộ skill: đóng gói + chạy ở nơi không có app')
    import dong_goi_skill as DG
    xa = os.path.join(TMP, 'skill_xa')
    os.makedirs(xa)
    zips = DG.dong_goi(os.path.join(TMP, 'skill_zip'))
    for z in zips.values():
        with zipfile.ZipFile(z) as f:
            f.extractall(xa)
    cc = os.path.join(xa, DG.CONG_CU)
    lech = [t for t in DG.tep_bo_may()
            if open(os.path.join(APP, t), 'rb').read() != open(os.path.join(cc, 'goi', t), 'rb').read()]
    check('bộ máy trong zip giống app từng byte', not lech, lech)
    mf = json.load(open(os.path.join(cc, 'goi', 'MANIFEST.json'), encoding='utf-8'))
    check('MANIFEST ghi đủ và đúng băm', set(mf['tep']) == set(DG.tep_bo_may()) and all(
        hashlib.sha256(open(os.path.join(cc, 'goi', t), 'rb').read()).hexdigest() == b for t, b in mf['tep'].items()))
    for ten_sk in DG.SKILL:
        md = open(os.path.join(xa, ten_sk, 'SKILL.md'), encoding='utf-8').read()
        mo_ta = re.search(r'^description: "(.*)"$', md, re.M)
        check(f'{ten_sk}: phần đầu SKILL.md hợp lệ (tên khớp, mô tả ≤ 1024 ký tự)',
              md.startswith('---\n') and f'name: "{ten_sk}"' in md and mo_ta and len(mo_ta.group(1)) <= 1024,
              mo_ta and len(mo_ta.group(1)))

    def chay(script, *a, bo_may='goi'):
        env = dict(os.environ, HOME=xa, USERPROFILE=xa, PYTHONIOENCODING='utf-8', VATLY_APP='', TL_BO_MAY='',
                   PYTHONPATH='')
        r = subprocess.run([sys.executable, '-W', 'ignore', os.path.join(cc, 'scripts', script), *a, '--bo-may', bo_may],
                           cwd=xa, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
        return r.returncode, r.stdout + r.stderr

    tl = {'tieu_de': 'Thử skill', 'khoi': 12, 'muc_do_da_duyet': True, 'phan': [
        {'loai': 'ly_thuyet', 'nhan': 'LÝ THUYẾT', 'loi_dan': r'$T = \frac{2\pi}{\omega}$',
         'cau': [{'vi_du': True, 'so': 1, 'de': 'Ví dụ thử.', 'loi_giai': '$T = 1$ s.'}]},
        {'loai': 'trac_nghiem', 'nhan': 'PHẦN I. TRẮC NGHIỆM', 'cau': [
            {'so': 7, 'de': 'Chu kì có đơn vị là', 'phuong_an': ['giây.', 'mét.', 'héc.', 'rađian.'], 'dap_an': 'A',
             'loi_giai': 'Chọn A.', 'muc_do': 'NB'}]},
        {'loai': 'dung_sai', 'nhan': 'PHẦN II. ĐÚNG SAI', 'cau': [
            {'so': 1, 'de': 'Xét các ý:', 'y': ['Ý một.', 'Ý hai.', 'Ý ba.', 'Ý bốn.'], 'dap_an': 'ĐSĐĐ',
             'loi_giai': 'a) Đúng. b) Sai. c) Đúng. d) Đúng.', 'muc_do': {'a': 'NB', 'b': 'TH', 'c': 'VD', 'd': 'VDC'}}]}]}
    fj = os.path.join(xa, 'tl.json')

    def ghi(j):
        with open(fj, 'w', encoding='utf-8') as f:
            json.dump(j, f, ensure_ascii=False)
    ghi(tl)
    ma, ra9 = chay('tl_dung.py', fj, '-o', os.path.join(xa, 'ra'))
    check('tl_dung.py bản đóng gói: dựng 3 file, bộ soát sạch, không cần app',
          ma == 0 and 'BỘ SOÁT: SẠCH' in ra9 and 'bản đóng gói' in ra9 and len(os.listdir(os.path.join(xa, 'ra'))) == 3, ra9[-600:])
    goc9 = os.path.join(xa, 'ra', 'THỬ SKILL - Bản gốc.docx')
    chu9 = ' '.join(x['chu'] for x in doc_doan(goc9)['doan']) if os.path.isfile(goc9) else ''
    check('giữ số câu gốc + in mức đã duyệt', all(t in chu9 for t in ('Câu 7 (NB).', 'a) (NB)', 'd) (VDC)')), chu9[:300])
    ma, ra9 = chay('tl_tach_ban.py', goc9, '--dong', 'mcq=2')
    check('tl_tach_ban.py --dong: đổi dòng rồi tách, bộ soát sạch', ma == 0 and '0 → 2 dòng' in ra9 and 'SẠCH' in ra9, ra9[-400:])
    ma, ra9 = chay('tl_soat.py', goc9, goc9.replace('Bản gốc', 'Bản HS'), goc9.replace('Bản gốc', 'Bản GV'))
    check('tl_soat.py: SẠCH', ma == 0 and 'SẠCH' in ra9, ra9[-300:])

    tl2 = copy.deepcopy(tl)
    tl2['muc_do_da_duyet'] = False
    ghi(tl2)
    ma, ra9 = chay('tl_dung.py', fj, '-o', os.path.join(xa, 'ra2'))
    g2 = os.path.join(xa, 'ra2', 'THỬ SKILL - Bản gốc.docx')
    chu9 = ' '.join(x['chu'] for x in doc_doan(g2)['doan']) if os.path.isfile(g2) else '(NB)'
    check('mức chưa duyệt: có báo chờ duyệt, KHÔNG in vào tài liệu', ma == 0 and 'chờ Thầy duyệt' in ra9 and '(NB)' not in chu9)

    def hong(ten_ca, sua, mong_chu):
        j = copy.deepcopy(tl)
        sua(j)
        ghi(j)
        ma, ra_ = chay('tl_dung.py', fj, '-o', os.path.join(xa, 'ra_hong'))
        check(f'JSON sai — {ten_ca}: chặn, không ghi file', ma == 1 and mong_chu in ra_ and
              not os.path.isdir(os.path.join(xa, 'ra_hong')), ra_[-300:])
    c1 = lambda j: j['phan'][1]['cau'][0]
    hong('đáp án khác lời giải', lambda j: c1(j).update(dap_an='B'), 'đáp án khác lời giải')
    hong('LaTeX một gạch chéo', lambda j: c1(j).update(de='Tính $\frac{1}{2}$'), 'ký tự điều khiển')
    hong('thiếu phương án', lambda j: c1(j).update(phuong_an=['giây.', 'mét.', 'héc.']), 'có 3 phương án')
    hong('mức độ lạ', lambda j: c1(j).update(muc_do='khó'), 'chỉ nhận NB, TH, VD, VDC')
    hong('đúng–sai ghi một mức cho cả câu', lambda j: j['phan'][2]['cau'][0].update(muc_do='TH'), 'từng ý')
    hong('hình không có', lambda j: c1(j).update(hinh=['khong-co.png']), 'không thấy file hình')
    hong('hình ngoài thư mục', lambda j: c1(j).update(hinh=['../x.png']), 'nằm trong thư mục hình')
    hong('trống đáp án', lambda j: c1(j).update(dap_an='', loi_giai='Không rõ.'), 'chưa có đáp án')
    dt = DG.dac_ta_mau()
    check('đặc tả cho design system điền số từ mau.py, không sót chỗ trống', '{' not in dt and f'{mau.LE_TRAI_MM:g} mm' in dt)
finally:
    for n in pngs:
        try:
            os.remove(os.path.join(IMG_DIR, n))
        except OSError:
            pass
    shutil.rmtree(TMP, ignore_errors=True)

print(f'{ok} PASS, {fail} FAIL')
sys.exit(1 if fail else 0)
