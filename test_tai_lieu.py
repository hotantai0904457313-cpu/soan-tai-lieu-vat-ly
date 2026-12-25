# -*- coding: utf-8 -*-
"""Bộ test offline của gói tai_lieu/ — bộ dàn trang tài liệu bài tập – đề cương (GĐ 1), file Word có sẵn (GĐ 4, phần H).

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

    # hình trong JSON: vừa khung 8 × 5,5 cm như trong app (từng đặt mọi hình rộng 8 cm, hình đứng cao cả nửa trang)
    from PIL import Image as Anh
    os.makedirs(os.path.join(xa, 'hinh'))
    for ten_h, co in (('dung.png', (200, 800)), ('ngang.png', (800, 300))):
        Anh.new('RGB', co, (40, 90, 160)).save(os.path.join(xa, 'hinh', ten_h))
    tl3 = copy.deepcopy(tl)
    tl3['phan'][1]['cau'][0]['hinh'] = ['dung.png', 'ngang.png']
    ghi(tl3)
    ma, ra9 = chay('tl_dung.py', fj, '-o', os.path.join(xa, 'ra3'))
    g3 = os.path.join(xa, 'ra3', 'THỬ SKILL - Bản gốc.docx')
    co_h = [(round(s.width.cm, 1), round(s.height.cm, 1)) for s in DocxDoc(g3).inline_shapes] if os.path.isfile(g3) else []
    check('hình trong JSON: hình đứng cao tối đa 5,5 cm, hình ngang rộng 8 cm', ma == 0 and co_h == [(1.4, 5.5), (8.0, 3.0)], co_h)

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

    # ───────────────────────── H. FILE WORD CÓ SẴN (GĐ 4) ─────────────────────────
    print('H. Từ file Word có sẵn: giữ nguyên MathType / Equation / hình')
    import glob
    import io
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.opc.packuri import PackURI
    from docx.opc.part import Part
    from docx.oxml import parse_xml
    from docx.shared import Cm
    from PIL import Image as PImg
    from tai_lieu import dung_tu_word, quet_file, bang_cau, xuat_pdf
    from tai_lieu import kho_word as kw
    from tai_lieu.soat import soat_giu_nguyen
    from tai_lieu.tu_word import mo_file
    from tai_lieu.doi_dong import doi_dong, ds_cau

    NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:v="urn:schemas-microsoft-com:vml" '
          'xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')

    class TaoDe:
        """File Word giả lập một đề thật: MathType (OLE + ảnh WMF xem trước), Equation, hình trong dòng, hình trôi, bảng."""

        def __init__(self):
            self.d, self.n, self.p = DocxDoc(), 0, None

        def doan(self, *mau_chu, dam=False):
            self.p = self.d.add_paragraph()
            for x in mau_chu:
                self.them(x, dam)
            return self.p

        def them(self, x, dam=False, p=None):
            p = p or self.p
            if isinstance(x, str):
                p.add_run(x).bold = dam or None
            else:
                x(p)

        def mt(self, noi_dung):
            """MathType: w:object, chỉ đối tượng đầu tiên khai báo v:shapetype (đúng như Word ghi)."""
            def ghi(p):
                self.n += 1
                goi = self.d.part.package
                anh = Part(PackURI(f'/word/media/ct{self.n}.wmf'), 'image/x-wmf', b'\xd7\xcd\xc6\x9a' + noi_dung.encode() * 3, goi)
                ole = Part(PackURI(f'/word/embeddings/oleObject{self.n}.bin'),
                           'application/vnd.openxmlformats-officedocument.oleObject', b'\xd0\xcf\x11\xe0' + noi_dung.encode() * 5, goi)
                r1, r2 = self.d.part.relate_to(anh, RT.IMAGE), self.d.part.relate_to(ole, RT.OLE_OBJECT)
                kieu_hinh = '<v:shapetype id="_x0000_t75" coordsize="21600,21600" o:spt="75" path="m@4@5l@4@11@9@11@9@5xe"/>' if self.n == 1 else ''
                p._p.append(parse_xml(
                    f'<w:r {NS}><w:object w:dxaOrig="900" w:dyaOrig="360">{kieu_hinh}'
                    f'<v:shape id="_x0000_i{1024 + self.n}" type="#_x0000_t75" style="width:45pt;height:18pt" o:ole="">'
                    f'<v:imagedata r:id="{r1}" o:title=""/></v:shape><o:OLEObject Type="Embed" ProgID="Equation.DSMT4" '
                    f'ShapeID="_x0000_i{1024 + self.n}" DrawAspect="Content" ObjectID="_17{self.n:08d}" r:id="{r2}"/></w:object></w:r>'))
            return ghi

        def eq(self, tu, mau_=None):
            def ghi(p):
                than = f'<m:f><m:num><m:r><m:t>{tu}</m:t></m:r></m:num><m:den><m:r><m:t>{mau_}</m:t></m:r></m:den></m:f>' if mau_ \
                    else f'<m:r><m:t>{tu}</m:t></m:r>'
                p._p.append(parse_xml(f'<m:oMath {NS}>{than}</m:oMath>'))
            return ghi

        def hinh(self, mau_anh, rong=4, troi=False):
            def ghi(p):
                b = io.BytesIO()
                PImg.new('RGB', (200, 120), mau_anh).save(b, 'PNG')
                b.seek(0)
                r = p.add_run()
                r.add_picture(b, width=Cm(rong))
                if troi:                        # wp:inline → wp:anchor
                    il = r._r.find('.//' + qn('wp:inline'))
                    xml = il.xpath('.')[0]
                    from lxml import etree
                    s = etree.tostring(xml).decode()
                    s = re.sub(r'<wp:inline([^>]*)>', r'<wp:anchor\1 simplePos="0" relativeHeight="2" behindDoc="0" locked="0" '
                               r'layoutInCell="1" allowOverlap="1"><wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="column">'
                               r'<wp:posOffset>3000000</wp:posOffset></wp:positionH><wp:positionV relativeFrom="paragraph">'
                               r'<wp:posOffset>10000</wp:posOffset></wp:positionV>', s, count=1)
                    s = s.replace('</wp:inline>', '</wp:anchor>')
                    s = re.sub(r'(<wp:extent[^>]*/>)', r'\1<wp:wrapSquare wrapText="bothSides"/>', s, count=1)
                    il.getparent().replace(il, parse_xml(s))
            return ghi

        def bang(self, hang):
            t = self.d.add_table(rows=len(hang), cols=len(hang[0]))
            for i, h in enumerate(hang):
                for j, o in enumerate(h):
                    p = t.cell(i, j).paragraphs[0]
                    for x in (o if isinstance(o, (list, tuple)) else [o]):
                        self.them(x, p=p)
            self.d.add_paragraph()

    def de_gia_lap():
        z = TaoDe()
        z.doan('SỞ GD&ĐT TP.HCM', dam=True)
        z.doan('Họ và tên: ………………… Lớp: ……')
        z.doan('ĐỀ ÔN TẬP CHƯƠNG 1 – VẬT LÍ 11', dam=True)
        z.doan('PHẦN I. Câu trắc nghiệm nhiều phương án lựa chọn. Thí sinh trả lời từ câu 1 đến câu 4.', dam=True)
        z.doan('Câu 1. (TH) Chu kì của con lắc là ', z.mt('T1'), '. Tần số bằng')
        z.doan('A. ', z.mt('A1'), '.\tB. ', z.mt('B1'), '.\tC. ', z.mt('C1'), '.\tD. ', z.mt('D1'), '.')
        z.doan('Lời giải', dam=True)
        z.doan('Ta có ', z.mt('LG1'), ' nên chọn đáp án thứ hai. ', z.hinh('red', 3))
        z.doan('Chọn B.')
        z.doan('Câu 2: Đồ thị li độ như hình bên. Biên độ là', z.hinh('blue', 5, troi=True))
        z.bang([['A. 1 cm.', 'B. 2 cm.'], [['C. ', z.eq('4'), ' cm.'], ['D. ', z.eq('x', '2'), ' cm.']]])
        z.doan('Sử dụng thông tin sau cho Câu 3 và Câu 4: Một vật dao động với phương trình ', z.mt('CHUNG'), '.')
        z.doan('Câu 3. Biên độ là')
        z.doan('A. 1.')
        z.doan('B. 2.')
        z.doan('C. 3.')
        z.doan('D. 4.')
        z.doan('Câu 4. Pha ban đầu là')
        z.doan('A. 0.   B. ', z.eq('π', '2'), '.   C. π.   D. ', z.eq('π', '3'), '.')
        z.doan('PHẦN II. Câu trắc nghiệm đúng sai', dam=True)
        z.doan('Câu 1. Bảng số liệu đo được:')
        z.bang([['t (s)', '0', '1', '2'], [['x (', z.eq('cm'), ')'], '5', '0', '-5']])
        z.bang([['Phát biểu', 'Đ', 'S'], [['a) Chu kì là ', z.mt('Y1')], '', ''], ['b) Biên độ là 5 cm.', '', ''],
                ['c) Vật đứng yên.', '', ''], ['d) Vật dao động điều hoà.', '', '']])
        z.doan('PHẦN III. Câu trắc nghiệm trả lời ngắn', dam=True)
        z.doan('Câu 1. Tính tốc độ cực đại theo ', z.eq('v', 'max'), ' (cm/s).')
        z.doan('Câu 2. Tính gia tốc ở vị trí biên.')
        z.doan('-----HẾT-----')
        z.doan('BẢNG ĐÁP ÁN', dam=True)
        z.bang([['Câu', '1', '2', '3', '4'], ['Đáp án', 'B', 'C', 'A', 'D']])
        return z

    def chay_word(z, ten, **kw_):
        f = os.path.join(TMP, ten + '.docx')
        z.d.save(f)
        return f, dung_tu_word(f, os.path.join(TMP, ten + '_ra'), pdf=False, **kw_)

    z = de_gia_lap()
    f0, bw = chay_word(z, 'de_gia_lap')
    cau = bw['cau']
    check('nhận đủ 4 + 1 + 2 câu, đúng loại', [c['loai'] for c in cau] == ['mcq'] * 4 + ['tf'] + ['short'] * 2,
          [(c['nhan'], c['loai']) for c in cau])
    check('đáp án: bảng đáp án cuối file + "Chọn B" trong lời giải', [c['dap_an'] for c in cau[:4]] == ['B', 'C', 'A', 'D'], cau[:4])
    check('tiêu đề lấy trong file, khối 11 từ tiêu đề', bw['khoi'] == 11 and 'ÔN TẬP CHƯƠNG 1' in
          DocxDoc(bw['goc']).paragraphs[0].text)
    check('bộ soát sạch: đủ công thức + hình, đúng câu, đúng thứ tự ở cả ba bản', bw['loi'] == [], bw['loi'])
    check('đếm: 14 công thức, 2 hình', (bw['cong_thuc'], bw['hinh']) == (14, 2), (bw['cong_thuc'], bw['hinh']))
    hs, gv, goc_ = doc_doan(bw['hs'])['doan'], doc_doan(bw['gv'])['doan'], doc_doan(bw['goc'])['doan']
    chu_hs = '\n'.join(x['chu'] for x in hs)
    check('Bản HS: không lời giải, không đáp án', not kieu(hs, 'K_LOI_GIAI') and 'nên chọn' not in chu_hs and 'Chọn B' not in chu_hs)
    check('nhãn (TH) in sẵn: KHÔNG in khi Thầy chưa xác nhận, có nhắc', '(TH)' not in chu_hs and
          any('ghi sẵn mức độ' in x for x in bw['ghi_chu']), bw['ghi_chu'])
    check('trắc nghiệm 0 dòng kẻ, đúng–sai có dòng kẻ', [c[1] for c in cac_cau(hs)] == [0, 0, 0, 0] + [
        mau.SO_DONG_MAC_DINH['tf']] + [mau.SO_DONG_MAC_DINH['short']] * 2, cac_cau(hs))
    y4 = [x['chu'] for x in kieu(hs, 'K_Y')]
    check('bảng Đúng–Sai thành 4 dòng ý a)–d), bảng số liệu giữ là bảng',
          len(y4) == 4 and y4[1].startswith('b) Biên độ') and len(DocxDoc(bw['hs']).tables) == 1)

    def goi_file(p):
        with zipfile.ZipFile(p) as z_:
            return {n: z_.read(n) for n in z_.namelist()}
    zn, zg, zh = goi_file(f0), goi_file(bw['goc']), goi_file(bw['hs'])
    ole = lambda g: sorted(v for n, v in g.items() if 'embeddings/' in n)
    check('đối tượng MathType chép nguyên từng byte (nhấp đúp sửa được)', ole(zn) == ole(zg) and len(ole(zg)) == 8, len(ole(zg)))
    check('ảnh xem trước WMF giữ nguyên đuôi + kiểu nội dung', sum(n.endswith('.wmf') for n in zg) == 8 and
          b'image/x-wmf' in zg['[Content_Types].xml'])
    check('ruột file Bản HS không còn công thức + hình của lời giải', len(ole(zh)) == 7 and
          not any(b'LG1' in v for v in ole(zh)))
    xg = zg['word/document.xml'].decode('utf-8')
    check('mọi mã quan hệ trong thân bài đều có thật', set(re.findall(r'r:(?:id|embed)="(\w+)"', xg)) <=
          set(re.findall(r'Id="(\w+)"', zg['word/_rels/document.xml.rels'].decode())))
    check('mỗi file có khai báo v:shapetype trước đối tượng MathType đầu tiên',
          all('v:shapetype' in t and t.index('v:shapetype') < t.index('v:shape ') for t in
              (xg, zh['word/document.xml'].decode('utf-8'))))
    check('mã hình không trùng nhau', len(re.findall(r'<wp:docPr [^>]*id="(\d+)"', xg)) ==
          len(set(re.findall(r'<wp:docPr [^>]*id="(\d+)"', xg))))
    check('hình trôi thành hình trong dòng, nằm trong Câu 2', 'wp:anchor' not in xg.split('w:sectPr')[0] and
          next(c for c in cau if c['nhan'] == 'Câu 2')['hinh'] == 1)
    check('không đổi công thức sang LaTeX', not re.search(r'\\frac|\\mathrm|\$[^$]*\$', '\n'.join(x['chu'] for x in goc_)))
    i3 = next(i for i, x in enumerate(goc_) if x['chu'].startswith('Câu 3.'))
    check('câu ghép: dữ liệu chung in một lần, ngay trước Câu 3', 'phương trình' in goc_[i3 - 1]['chu'] and
          sum('phương trình' in x['chu'] for x in goc_) == 1)

    # dùng tiếp được bằng các công cụ sẵn có
    t2 = tach_ban(bw['goc'], os.path.join(TMP, 'tach_lai'))
    check('tách bản lại được từ Bản gốc', t2['kiem']['cach'] == 'kieu' and soat_bo_ba(bw['goc'], t2['hs'], t2['gv'], cong_thuc=False) == [])
    d2 = os.path.join(TMP, 'doi_dong_word.docx')
    doi_dong(bw['goc'], d2, theo_stt={5: 7})
    check('đổi số dòng kẻ trên kết quả (câu có bảng số liệu)', next(c for c in ds_cau(d2) if c['stt'] == 5)['so_dong'] == 7)

    # Thầy bổ sung
    _f, b2 = chay_word(de_gia_lap(), 'bo_sung', muc_do_goc=True, bo_sung={'muc_do_da_duyet': True, 'cau': [
        {'stt': 5, 'dap_an': 'ĐĐSĐ', 'muc_do': {'a': 'NB', 'b': 'TH'}, 'so_dong': 4}, {'stt': 6, 'dap_an': '31,4', 'muc_do': 'VD'}]})
    c2 = '\n'.join(x['chu'] for x in doc_doan(b2['hs'])['doan'])
    check('mức độ Thầy duyệt + nhãn gốc đã xác nhận: in ở Bản HS', 'Câu 1 (TH).' in c2 and 'Câu 1 (VD).' in c2 and 'b) (TH)' in c2
          and b2['loi'] == [], (b2['loi'], c2[:400]))
    check('đáp án bổ sung vào Bản GV', '31,4' in '\n'.join(x['chu'] for x in doc_doan(b2['gv'])['doan']))
    _f, b3 = chay_word(de_gia_lap(), 'chua_duyet', bo_sung={'cau': [{'stt': 1, 'muc_do': 'NB'}]})
    check('mức độ chưa ghi "muc_do_da_duyet": không in, có báo', '(NB)' not in '\n'.join(x['chu'] for x in doc_doan(b3['goc'])['doan']) and
          any('chờ Thầy duyệt' in x for x in b3['ghi_chu']))
    for ten_ca, bs in (('khoá lạ', {'cau': [{'stt': 1, 'dapan': 'A'}]}), ('stt không có', {'cau': [{'stt': 99, 'dap_an': 'A'}]}),
                       ('đáp án sai dạng', {'cau': [{'stt': 1, 'dap_an': 'E'}]})):
        try:
            chay_word(de_gia_lap(), 'bs_sai', bo_sung=bs)
            check(f'bổ sung sai — {ten_ca}: phải chặn', False)
        except ValueError:
            check(f'bổ sung sai — {ten_ca}: chặn', True)

    # bộ soát phải BẮT ĐƯỢC lỗi (không chỉ báo sạch)
    kq0 = quet_file(f0)
    soat = lambda goc=bw['goc'], hs_=bw['hs'], gv_=bw['gv']: soat_giu_nguyen(kq0, mo_file(f0), goc, hs_, gv_)
    check('soát lại từ đầu: sạch', soat() == [], soat())

    def pha(nguon, ten, sua):
        d_ = DocxDoc(nguon)
        sua(d_)
        p_ = os.path.join(TMP, ten)
        d_.save(p_)
        return p_
    obj = lambda d_: [r.getparent() for r in d_.element.body.iter(qn('w:object'))]
    l1 = soat(goc=pha(bw['goc'], 'pha1.docx', lambda d_: obj(d_)[1].getparent().remove(obj(d_)[1])))
    check('mất 1 công thức → báo đúng câu, đúng phương án', any('THIẾU 1' in x and 'Câu 1 (phương án A)' in x for x in l1), l1)

    def doi_cho(d_):
        a, b_ = obj(d_)[1], obj(d_)[2]
        x, y = list(a), list(b_)
        for e in x:
            b_.append(e)
        for e in y:
            a.append(e)
    l2 = soat(hs_=pha(bw['hs'], 'pha2.docx', doi_cho))
    check('hai công thức đổi chỗ cho nhau → báo sai chỗ', any('sai chỗ' in x and 'Bản HS' in x for x in l2), l2)
    l3 = soat(hs_=bw['gv'])
    check('lời giải lọt Bản HS → báo', any('ruột file Bản HS' in x for x in l3) and any('THỪA' in x for x in l3), l3)

    def xoa_chu(d_):
        for t_ in d_.element.body.iter(qn('w:t')):
            if t_.text and 'vị trí biên' in t_.text:
                t_.text = t_.text.replace('vị trí biên', '')
    l4 = soat(goc=pha(bw['goc'], 'pha4.docx', xoa_chu))
    check('mất chữ → báo S11', any(x.startswith('S11') and 'biên' in x for x in l4), l4)
    kq0.doc.sections[0].questions[0].text = kw.chi_chu(kq0.doc.sections[0].questions[0].text)
    check('bộ quét làm rơi công thức → báo S9 kèm dòng nguồn', any(x.startswith('S9') and 'Chu kì của con lắc' in x for x in soat()))

    # vài kiểu đề khác
    z = TaoDe()
    st = z.d.styles['List Number']
    for i in range(1, 4):
        z.d.add_paragraph(f'Nội dung câu hỏi số {i} là gì?', style=st)
        z.doan(f'A. mot{i}.   *B. hai{i}.   C. ba{i}.   D. bon{i}.')
    _f, b5 = chay_word(z, 'so_tu_dong')
    check('đề đánh số tự động của Word: nhận 3 câu + đáp án đánh dấu *', [(c['nhan'], c['dap_an']) for c in b5['cau']] ==
          [('Câu 1', 'B'), ('Câu 2', 'B'), ('Câu 3', 'B')] and b5['loi'] == [], (b5['cau'], b5['loi']))
    z = TaoDe()
    z.doan('Bài 1.2. Tính ', z.mt('X'), '.')
    z.doan('Hướng dẫn giải:')
    z.doan('Kết quả ', z.mt('X'), ' giống đề.')
    z.doan('Bài 1.3. Tính tiếp.')
    _f, b6 = chay_word(z, 'bai_hai_tang')
    check('số hai tầng "Bài 1.2" in nguyên văn; công thức trùng nhau ở đề và lời giải vẫn đếm riêng',
          'Bài 1.2.' in '\n'.join(x['chu'] for x in doc_doan(b6['hs'])['doan']) and b6['loi'] == [] and b6['cong_thuc'] == 2, b6['loi'])
    for ten_ca, tao in (('không phải .docx', lambda: os.path.join(APP, 'app.py')), ('file đã theo mẫu', lambda: bw['hs']),
                        ('không có file', lambda: os.path.join(TMP, 'khong_co.docx'))):
        try:
            dung_tu_word(tao(), TMP, pdf=False)
            check(f'{ten_ca}: phải báo lỗi rõ', False)
        except ValueError as e:
            check(f'{ten_ca}: báo lỗi rõ, không ném lỗi lạ', len(str(e)) > 15)

    z = TaoDe()
    for i, nhan in enumerate(('(ID: 434940) ', '[0:123] ', ''), 1):
        z.doan(f'Câu {i}. {nhan}Nội dung câu hỏi {i} là')
        z.doan('A. 1.   B. 2.   C. 3.   D. 4.')
    _f, b7 = chay_word(z, 'nhan_nguon', bo_nhan_nguon=True)
    check('--bo-nhan: bỏ nhãn nguồn, ghi vào danh sách đã bỏ, bộ soát vẫn sạch', b7['loi'] == [] and
          sum(r_ == 'nhãn nguồn ở đầu câu' for r_, _c in b7['bo']) == 2 and
          '434940' not in '\n'.join(x['chu'] for x in doc_doan(b7['hs'])['doan']), (b7['loi'], b7['bo']))

    z = TaoDe()
    z.doan('Câu 1. Vật đi được quãng đường bao nhiêu?')
    z.doan(z.hinh('green', 4))
    z.doan('Vật nặng treo vào sợi dây')
    z.doan('Câu 2. Vật treo vào sợi dây (Hình vẽ). Tính lực căng.')
    z.doan('Câu 3. Xét đồ thị bên. Tính gia tốc.', z.hinh('black', 4))
    _f, b8 = chay_word(z, 'hinh_tren_cau')
    check('hình đứng ngay TRÊN câu nhắc tới nó: về đúng câu đó, có báo', [c['hinh'] for c in b8['cau']] == [0, 1, 1] and
          b8['loi'] == [] and any('đưa về Câu 2' in x for x in b8['ghi_chu']), (b8['cau'], b8['loi'], b8['ghi_chu']))

    # máy không có Word: báo, không lỗi
    from tai_lieu import xuat_pdf as _x                                  # noqa: F401
    import tai_lieu.xuat_pdf  # noqa: F401
    XP = sys.modules['tai_lieu.xuat_pdf']
    con = XP._CON
    XP._CON = "print('{\"ok\": false, \"loi\": \"khong_word\", \"so_trang\": null}')"
    r = XP.xuat_pdf(bw['hs'], os.path.join(TMP, 'x.pdf'))
    XP._CON = 'import time; time.sleep(30)'
    r2 = XP.xuat_pdf(bw['hs'], os.path.join(TMP, 'x.pdf'), thoi_han=1)
    XP._CON = con
    check('không có Word → ok = False kèm hướng dẫn; Word treo → dừng theo thời hạn', not r['ok'] and 'Lưu thành PDF' in r['loi']
          and not r2['ok'] and 'không trả lời' in r2['loi'], (r, r2))

    # bản đóng gói + lệnh
    ma, ra_ = chay('tl_tu_word.py', f0, '-o', os.path.join(xa, 'ra_word'), '--khong-pdf')
    check('tl_tu_word.py bản đóng gói (không có app): SẠCH', ma == 0 and 'BỘ SOÁT: SẠCH' in ra_ and 'bản đóng gói' in ra_, ra_[-600:])
    ma, ra_ = chay('tl_tu_word.py', f0, '--xem')
    check('tl_tu_word.py --xem: in bảng câu, không ghi file', ma == 0 and '7 câu' in ra_, ra_[-600:])

    # Thư mục skill CHỈ CHO ĐỌC (nơi cài skill ngoài máy Thầy): bộ máy từng chết ngay lúc nạp vì core/importer.py
    # tạo thư mục ảnh bên trong chính gói (25/12/2026). Bung một bản mới, chặn mọi lần tạo thư mục / mở file để
    # ghi / xoá / đổi tên bên trong nó (audit hook: bắt cả pathlib, zipfile, tempfile) rồi chạy đủ bốn script.
    xa2 = os.path.join(TMP, 'skill_chi_doc')
    with zipfile.ZipFile(zips[DG.CONG_CU]) as f:
        f.extractall(xa2)
    cc2 = os.path.join(xa2, DG.CONG_CU)
    cay = lambda: sorted(os.path.relpath(os.path.join(g, t), cc2) for g, tm, tep in os.walk(cc2) for t in tm + tep)
    cay_dau = cay()
    khoa = os.path.join(TMP, 'chi_doc.py')
    with open(khoa, 'w', encoding='utf-8') as f:
        f.write('import os, runpy, sys\n'
                'goc = os.path.normcase(os.path.abspath(sys.argv[1])) + os.sep\n'
                'GHI = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND\n'
                'def trong(p):\n'
                '    return isinstance(p, (str, bytes, os.PathLike)) and os.path.normcase(os.path.abspath(os.fsdecode(p))).startswith(goc)\n'
                'def soi(ev, a):\n'
                '    ghi = ev == "open" and trong(a[0]) and (set(str(a[1] or "")) & set("wax+") or (isinstance(a[2], int) and a[2] & GHI))\n'
                '    doi = ev in ("os.mkdir", "os.remove", "os.rmdir", "os.rename") and (trong(a[0]) or (ev == "os.rename" and trong(a[1])))\n'
                '    if ghi or doi:\n'
                '        raise PermissionError(13, "thu muc skill chi cho doc (thu) " + ev, os.fsdecode(a[0]))\n'
                'sys.addaudithook(soi)\n'
                'sys.argv = sys.argv[2:]\n'
                'sys.path[0] = os.path.dirname(os.path.abspath(sys.argv[0]))\n'
                'runpy.run_path(sys.argv[0], run_name="__main__")\n')

    def chay_cd(script, *a):
        env = dict(os.environ, HOME=xa, USERPROFILE=xa, PYTHONIOENCODING='utf-8', VATLY_APP='', TL_BO_MAY='',
                   PYTHONPATH='', PYTHONDONTWRITEBYTECODE='1')
        r = subprocess.run([sys.executable, '-W', 'ignore', khoa, cc2, os.path.join(cc2, 'scripts', script), *a,
                            '--bo-may', 'goi'], cwd=xa, env=env, capture_output=True, text=True, encoding='utf-8',
                           errors='replace')
        return r.returncode, r.stdout + r.stderr
    ghi(tl3)                                             # tài liệu có hình
    ma, ra_ = chay_cd('tl_dung.py', fj, '-o', os.path.join(xa, 'ra_cd'))
    g_cd = os.path.join(xa, 'ra_cd', 'THỬ SKILL - Bản gốc.docx')
    check('thư mục skill chỉ cho đọc: tl_dung.py (có hình) vẫn dựng 3 file, bộ soát sạch',
          ma == 0 and 'BỘ SOÁT: SẠCH' in ra_ and os.path.isfile(g_cd) and len(DocxDoc(g_cd).inline_shapes) == 2, ra_[-600:])
    ma, ra_ = chay_cd('tl_tach_ban.py', g_cd, '--dong', 'mcq=2')
    check('thư mục skill chỉ cho đọc: tl_tach_ban.py --dong vẫn sạch', ma == 0 and 'SẠCH' in ra_, ra_[-400:])
    ma, ra_ = chay_cd('tl_soat.py', g_cd, g_cd.replace('Bản gốc', 'Bản HS'), g_cd.replace('Bản gốc', 'Bản GV'))
    check('thư mục skill chỉ cho đọc: tl_soat.py vẫn sạch', ma == 0 and 'SẠCH' in ra_, ra_[-300:])
    ma, ra_ = chay_cd('tl_tu_word.py', f0, '-o', os.path.join(xa, 'ra_word_cd'), '--khong-pdf')
    check('thư mục skill chỉ cho đọc: tl_tu_word.py vẫn sạch', ma == 0 and 'BỘ SOÁT: SẠCH' in ra_, ra_[-600:])
    check('thư mục skill chỉ cho đọc: gói không bị thêm file hay thư mục nào', cay() == cay_dau,
          sorted(set(cay()) ^ set(cay_dau))[:6])
    # …còn TRONG APP thì vẫn phải báo lỗi khi không tạo được thư mục ảnh (im lặng là nhập đề mất hết hình)
    app_gia = os.path.join(TMP, 'app_gia')
    shutil.copytree(os.path.join(cc2, 'goi'), app_gia)
    os.makedirs(os.path.join(app_gia, 'data', 'uploads'))
    open(os.path.join(app_gia, 'data', 'uploads', 'images'), 'w').close()          # chỗ thư mục ảnh lại là một FILE
    nap_thu = lambda: subprocess.run([sys.executable, '-W', 'ignore', '-c', 'import core.importer'], cwd=app_gia,
                                     env=dict(os.environ, PYTHONPATH=app_gia), capture_output=True, text=True,
                                     encoding='utf-8', errors='replace')
    r_goi = nap_thu()
    open(os.path.join(app_gia, 'app.py'), 'w').close()
    r_app = nap_thu()
    check('không tạo được thư mục ảnh: bản đóng gói vẫn nạp, trong app thì báo lỗi rõ',
          r_goi.returncode == 0 and r_app.returncode != 0 and 'images' in r_app.stderr, (r_goi.stderr[-200:], r_app.stderr[-200:]))

    # đề Word thật có MathType / Equation trong kho của app (máy nào không có kho thì bỏ qua)
    KHO = os.path.join(APP, 'data', 'uploads', 'originals')
    for dau, so_cau_, ct, hinh_ in (('01b4f1e1', 20, 14, 4), ('d61a2f63', 50, 8, 0), ('1ae4c2cf', 20, 65, 8), ('f40db942', 38, 137, 12),
                                    ('18f95ec4', 22, 60, 4), ('13d5a8e5', 20, 29, 8)):
        ds = glob.glob(os.path.join(KHO, dau + '*.docx'))
        if not ds:
            continue
        r_ = dung_tu_word(ds[0], os.path.join(TMP, 'that_' + dau), pdf=False)
        check(f'đề thật {dau}: {so_cau_} câu, {ct} công thức, {hinh_} hình, bộ soát sạch',
              (r_['so_cau'], r_['cong_thuc'], r_['hinh'], r_['loi']) == (so_cau_, ct, hinh_, []),
              (r_['so_cau'], r_['cong_thuc'], r_['hinh'], r_['loi']))
finally:
    for n in pngs:
        try:
            os.remove(os.path.join(IMG_DIR, n))
        except OSError:
            pass
    shutil.rmtree(TMP, ignore_errors=True)

print(f'{ok} PASS, {fail} FAIL')
sys.exit(1 if fail else 0)
