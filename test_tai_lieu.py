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
    check('ví dụ ở phần lý thuyết chưa duyệt thì không in mức, có đếm là chưa duyệt', cs[0].muc_do == {} and cs[0].chua_duyet == 1)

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
          and bd[3]['chu'].startswith('Mức độ: NB 4 · TH 7 · VD 5 · VDC 1'), [x['chu'] for x in bd])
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
          sum(len(re.findall(r'\((?:NB|TH|VD|VDC)\)', x['chu'])) for x in H['doan'] if x['loai'] is None) == 17 ==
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
    from tai_lieu.quet_word import _CAU as CAU_W
    sai_sao = [t for t in ('Câu 31*. Một thanh', 'Câu 31(*). Một thanh', 'Câu 31*: Một thanh', 'Bài 4*. Một thanh', 'Câu *31. Một thanh', 'Câu 31. Một thanh') if not CAU_W.match(t)]
    check('câu khó gắn dấu sao (Câu 31*., Câu 31(*).) là một câu riêng', not sai_sao, sai_sao)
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
    # ───────────────────────── I. ĐỔI FORM CẢ TÀI LIỆU (giữ nguyên nội dung) ─────────────────────────
    print('I. Đổi form cả tài liệu: nội dung, số dòng kẻ, hình')
    import fitz
    from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
    import importlib
    DF, SF = importlib.import_module('tai_lieu.doi_form'), importlib.import_module('tai_lieu.soat_form')   # tai_lieu.doi_form là HÀM

    def tab_cham(p):
        p.paragraph_format.tab_stops.add_tab_stop(Cm(17), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        return p

    def chuyen_de_cu():
        """Chuyên đề kiểu file thật của Thầy: tên bài, mục La Mã, lý thuyết + bảng, khung "Minh họa", dòng kẻ bằng tab chấm,
        trắc nghiệm (một câu ghi sai nhãn), bảng Đúng–Sai, ô "Đáp án", tự luận chừa trắng."""
        z = TaoDe()
        z.doan('BÀI 16. LỰC TƯƠNG TÁC GIỮA HAI ĐIỆN TÍCH', dam=True)
        z.doan('I. LỰC ĐIỆN', dam=True)
        z.doan('- Điện tích kí hiệu là ', z.mt('LT1'), ', đơn vị là culông.')
        tab_cham(z.doan('- Trong đó:\t'))
        tab_cham(z.doan('- Hai điện tích cùng dấu thì đẩy nhau.'))     # có KHAI BÁO tab chấm nhưng không gõ tab
        z.bang([['Loại', 'Tính chất'], [['Cùng dấu ', z.eq('q', '2')], 'đẩy nhau']])
        z.doan('DẠNG 1: BÀI TẬP LỰC ĐIỆN', dam=True)
        z.bang([[['Minh họa 1: (KNTT) Cho ', z.mt('MH1'), ' và hình bên. Tính lực.', z.hinh('green', 4, troi=True)]]])
        for _ in range(3):
            tab_cham(z.doan('\t'))
        z.doan('Câu 1: Điện tích điểm là')
        z.doan('A. vật nhỏ.\tB. vật lớn.\tC. ', z.mt('C1'), '.\tD. vật nặng.')
        z.doan('Câu 2: Chọn phát biểu sai')
        for x in ('B. một.', 'B. hai.', 'C. ba.', 'D. bốn.'):
            z.doan(x)
        z.doan('PHẦN II. Câu trắc nghiệm đúng sai', dam=True)
        z.doan('Câu 1: Xét tính đúng sai của các phát biểu sau')
        z.bang([['Phát biểu', 'Đ', 'S'], ['a) Lực hút.', '', ''], ['b) Lực đẩy.', '', ''], ['c) Bằng nhau.', '', ''],
                ['d) Khác nhau.', '', '']])
        z.doan('PHẦN III. Câu trắc nghiệm trả lời ngắn', dam=True)
        z.doan('Câu 1: Tính lực (N).')
        z.bang([['Đáp án:', '', '', '', '']])
        z.doan('Câu 2: Trình bày cách tính.')
        for _ in range(4):
            z.doan('')
        z.doan('Hết phần luyện tập.')
        f = os.path.join(TMP, 'chuyen_de_cu.docx')
        z.d.save(f)
        return f

    f_cu = chuyen_de_cu()
    bd = DF._Dung(f_cu, [['Minh họa 1', 5]], 11)        # bản in gốc có 5 dòng kẻ dù file Word chỉ có 3 đoạn
    d_moi = bd.dung()
    DF._bo_lien_ket_thua(d_moi)
    f_moi = os.path.join(TMP, 'chuyen_de_moi.docx')
    d_moi.save(f_moi)
    dm = doc_doan(f_moi)['doan']
    check('đổi form: nội dung không mất, không thừa (từng ký tự, từng công thức, từng hình)',
          SF.soat_noi_dung(bd.dau, f_moi, bd.da_bo) == [], SF.soat_noi_dung(bd.dau, f_moi, bd.da_bo))
    check('số dòng kẻ lấy theo BẢN IN GỐC (5, không phải 3 đoạn Word); chỗ chừa trắng 4 dòng thành 4 dòng kẻ',
          bd.cum_ke == [('Minh họa 1', 5, False), ('PHẦN III Câu 2', 4, True)] and len(kieu(dm, 'K_DONG_CHAM')) == 9, bd.cum_ke)
    check('tên bài, mục La Mã, dạng, 6 câu đúng kiểu đoạn của mẫu', kieu(dm, 'K_TIEU_DE')[0]['chu'].startswith('BÀI 16') and
          'LỰC ĐIỆN' in kieu(dm, 'K_MUC_LON')[0]['chu'] and len(kieu(dm, 'K_TIEU_MUC')) == 3 and len(kieu(dm, 'K_CAU')) == 6,
          [x['chu'][:30] for x in kieu(dm, 'K_CAU')])
    check('"Minh họa 1: (KNTT)" giữ tên gọi của file gốc (không đổi thành "Ví dụ")',
          kieu(dm, 'K_CAU')[0]['chu'].startswith('Minh họa 1 (KNTT). Cho'), kieu(dm, 'K_CAU')[0]['chu'][:40])
    check('bảng Đúng–Sai thành 4 ý có ô ☐ Đ ☐ S; bảng lý thuyết giữ là bảng; ô "Đáp án" theo mẫu',
          [x['chu'][:2] for x in kieu(dm, 'K_Y')] == ['a)', 'b)', 'c)', 'd)'] and all(mau.O_VUONG in x['chu'] for x in kieu(dm, 'K_Y'))
          and len(DocxDoc(f_moi).tables) == 1 and len(kieu(dm, 'K_O_DAP_AN')) == 1)
    check('nhãn phương án sai của file gốc (B, B, C, D): GIỮ NGUYÊN và báo Thầy',
          any('Câu 2' in x and 'B, B, C, D' in x for x in bd.ghi_chu) and
          re.findall(r'\b([A-D])\. ', kieu(dm, 'K_PHUONG_AN')[-1]['chu']) == ['B', 'B', 'C', 'D'],
          (bd.ghi_chu, kieu(dm, 'K_PHUONG_AN')[-1]['chu']))
    pm = {p.text[:14]: p for p in DocxDoc(f_moi).paragraphs}
    co_tab = lambda p: p._p.find('.//' + qn('w:r') + '/' + qn('w:tab')) is not None
    check('hàng chấm chỉ có ở đoạn THẬT SỰ gõ tab (không tự thêm chỗ điền khuyết)',
          co_tab(pm['- Trong đó: '[:14]]) if '- Trong đó: '[:14] in pm else co_tab(next(p for p in DocxDoc(f_moi).paragraphs if 'Trong đó' in p.text))
          and not co_tab(next(p for p in DocxDoc(f_moi).paragraphs if 'cùng dấu thì đẩy' in p.text)))
    xm = goi_file(f_moi)['word/document.xml'].decode('utf-8')
    check('hình nổi: dồn sát lề phải, chữ bao quanh, các đoạn ngang hình buộc liền nhau (không rớt chân trang)',
          xm.count('<wp:anchor') == 1 and '<wp:align>right</wp:align>' in xm and 'wp:wrapSquare' in xm and
          any(p.paragraph_format.keep_together for p in DocxDoc(f_moi).paragraphs if 'Minh họa 1' in p.text))
    check('công thức MathType chép nguyên từng byte, không sót phần liên kết', ole(goi_file(f_cu)) == ole(goi_file(f_moi)) and
          len(ole(goi_file(f_moi))) == 3)
    l_mat = SF.soat_noi_dung(bd.dau, pha(f_moi, 'form_mat_ct.docx', lambda d_: obj(d_)[0].getparent().remove(obj(d_)[0])), bd.da_bo)
    check('bộ soát BẮT được: mất một công thức', any('MẤT 1 khối' in x for x in l_mat), l_mat)

    def xoa_chu(d_):
        p_ = next(p for p in d_.paragraphs if 'culông' in p.text)
        for r_ in p_.runs:
            r_.text = r_.text.replace('culông', '')
    l_chu = SF.soat_noi_dung(bd.dau, pha(f_moi, 'form_mat_chu.docx', xoa_chu), bd.da_bo)
    check('bộ soát BẮT được: mất một từ', any('MẤT chữ' in x and 'culông' in x for x in l_chu), l_chu)
    try:
        DF._Dung(f_moi, [], 11)
        check('file đã theo mẫu: từ chối đổi form lần nữa', False)
    except ValueError:
        check('file đã theo mẫu: từ chối đổi form lần nữa', True)

    # F7: nội dung lấy ở file gốc, bản Word lưu lại chỉ để biết chỗ cắt; số tự động đếm tiếp từ các trang trước
    z = TaoDe()
    z.doan('Bài cũ, trang trước')
    for t_ in ('Mục một trang trước', 'Mục hai trang trước', 'Mục ba trong dải'):
        z.d.add_paragraph(t_, style='List Number')
    z.doan('Câu 1: Cho ', z.eq('q'), '. Tính lực.')
    z.doan('Hết dải, trang sau')
    f_goc = os.path.join(TMP, 'dai_goc.docx')
    z.d.save(f_goc)
    d_cat = DocxDoc(f_goc)                              # bản "Word lưu lại": thêm dấu cắt, và đổi kiểu chữ trong Equation như Word vẫn làm
    kp = [e for e in d_cat.element.body if e.tag == qn('w:p')]
    dau_cat = lambda ten_, id_: parse_xml(f'<w:bookmarkStart {NS} w:id="{id_}" w:name="{ten_}"/>')
    kp[3].addprevious(dau_cat('TLCATDAU', 901))
    kp[5].insert(0, dau_cat('TLCATCUOI', 902))
    for mr in d_cat.element.body.iter('{http://schemas.openxmlformats.org/officeDocument/2006/math}r'):
        mr.insert(0, parse_xml(f'<m:rPr {NS}><m:sty m:val="b"/></m:rPr>'))
    f_cat = os.path.join(TMP, 'dai_cat.docx')
    d_cat.save(f_cat)
    b7 = DF._Dung(f_goc, None, 11, ban_cat=f_cat)
    b7.dung()
    f7 = os.path.join(TMP, 'dai_moi.docx')
    b7.d.save(f7)
    chu7 = '\n'.join(p.text for p in DocxDoc(f7).paragraphs)
    check('cắt theo dấu của bản Word lưu lại: đúng dải, không lẫn trang trước, trang sau', 'trong dải' in chu7 and 'Câu 1' in chu7 and
          'trang trước' not in chu7 and 'trang sau' not in chu7, chu7)
    check('công thức lấy ở file GỐC, không lấy kiểu in đậm oan của bản Word lưu lại', 'm:sty' not in goi_file(f7)['word/document.xml'].decode('utf-8'))
    check('số tự động đếm tiếp từ các trang trước dải (mục thứ ba mang số 3)', re.search(r'3\.?\s+Mục ba', chu7), chu7)
    kp[4].getparent().remove(kp[4])                     # Word đổi cấu trúc khi lưu → không dò được chỗ cắt trong file gốc: đọc bản lưu lại
    d_cat.save(f_cat)
    check('hai file khác cấu trúc: quay về đọc bản Word lưu lại', 'Câu 1' not in '\n'.join(DF.tx(DF._Dung(f_goc, None, 11, ban_cat=f_cat)._hat(e))
                                                                                       for e in DF._Dung(f_goc, None, 11, ban_cat=f_cat).nguon if e.tag == qn('w:p')))

    # chỗ dày hình: không để hình nổi đè nhau; khung, biểu tượng vẽ làm viền thì bỏ và khai ra
    def do_thi(rong, net):
        """Hình nổi có nét vẽ bên trong (ô màu trơn bị coi là khung trang trí rỗng)."""
        def ghi(p):
            z.hinh('white', rong, troi=True)(p)
            im = PImg.new('RGB', (200, 120), 'white')
            for x in range(200):
                im.putpixel((x, 60 + (x * net) % 40), (0, 0, 0))
            b = io.BytesIO()
            im.save(b, 'PNG')
            b.seek(0)
            rid, _ = z.d.part.get_or_add_image(b)
            p._p.findall('.//' + qn('a:blip'))[-1].set(qn('r:embed'), rid)
        return ghi
    z = TaoDe()
    z.doan('I. DAO ĐỘNG', dam=True)
    z.doan('Đồ thị li độ của hai con lắc như hình bên.', do_thi(4, 1), do_thi(5, 2))
    z.doan('Câu văn ngắn.', do_thi(6, 3))
    z.doan('Câu văn ngắn nữa.', do_thi(4, 5))
    z.doan('Bốn công thức:', *[z.hinh('white', 3, troi=True) for _ in range(4)])
    f_day = os.path.join(TMP, 'day_hinh.docx')
    z.d.save(f_day)
    b8 = DF._Dung(f_day, None, 11)
    d8 = b8.dung()
    f8 = os.path.join(TMP, 'day_hinh_moi.docx')
    d8.save(f8)
    ps8 = DocxDoc(f8).paragraphs
    noi = [len(p._p.findall('.//' + qn('wp:anchor'))) for p in ps8]
    hang = [len(p._p.findall('.//' + qn('wp:inline'))) for p in ps8 if p.style.name == mau.K_HINH]
    check('đoạn có hai hình nổi, và hình nổi kế tiếp ngang hình trên → thành hàng hình riêng dưới đoạn', max(noi) == 1 and hang == [2, 1], (noi, hang))
    check('hàng hình của phần lý thuyết không mang thanh vàng của ví dụ', not any(p._p.find('.//' + qn('w:pBdr')) is not None for p in ps8 if p.style.name == mau.K_HINH))
    check('khung vẽ dán lại từ ba lần: bỏ và khai lí do', sum(1 for ly_, _v in b8.da_bo if ly_ == 'khung trang trí lặp lại') == 4, [x_[0] for x_ in b8.da_bo])
    check('soát nội dung sau khi xếp hình: không mất gì ngoài những thứ đã khai', SF.soat_noi_dung(b8.dau, f8, b8.da_bo) == [], SF.soat_noi_dung(b8.dau, f8, b8.da_bo))
    z = TaoDe()
    z.doan('I. DAO ĐỘNG', dam=True)
    z.doan('Ví dụ 02: Một vật dao động điều hoà.')
    for _ in range(2):
        tab_cham(z.doan('\t'))
    z.doan('2.1 Pha của dao động là')
    z.doan('A. một.\tB. hai.\tC. ba.\tD. bốn.')
    f9 = os.path.join(TMP, 'cau_con.docx')
    z.d.save(f9)
    b9 = DF._Dung(f9, None, 11)
    b9.dung().save(f9.replace('.docx', '_moi.docx'))
    d9 = doc_doan(f9.replace('.docx', '_moi.docx'))['doan']
    check('câu con "2.1" sau dòng kẻ của "Ví dụ 02" (số có 0 đứng đầu) vẫn thuộc ví dụ, phương án đúng kiểu', len(kieu(d9, 'K_DE')) == 1 and
          len(kieu(d9, 'K_PHUONG_AN')) == 1, [(x['kieu'], x['chu'][:20]) for x in d9])

    # hình nổi neo ngay ở dòng đề mục: dời xuống đoạn chữ kế tiếp, không được rơi (Chương 3 lớp 12, 27/12/2026)
    z = TaoDe()
    z.doan('BÀI 5. ỨNG DỤNG CẢM ỨNG ĐIỆN TỪ', do_thi(4, 1), dam=True)
    z.doan('I. LÝ THUYẾT', do_thi(4, 2), dam=True)
    z.doan('1. Máy biến áp', dam=True)
    for t_ in ('Gồm hai cuộn dây có số vòng khác nhau quấn trên một lõi kín, ghép cách điện với nhau.',) * 6:
        z.doan(t_)
    z.doan('DẠNG 1: BÀI TẬP MÁY BIẾN ÁP', do_thi(4, 3), dam=True)
    for t_ in ('Hai cuộn dây được quấn trên cùng một lõi thép kĩ thuật điện, một cuộn nối với nguồn điện.',) * 6:
        z.doan(t_)
    z.doan('ĐỒ THỊ CỦA SUẤT ĐIỆN ĐỘNG', do_thi(4, 5), dam=True)
    f_dm = os.path.join(TMP, 'de_muc_co_hinh.docx')
    z.d.save(f_dm)
    b_dm = DF._Dung(f_dm, None, 12)
    f_dm2 = f_dm.replace('.docx', '_moi.docx')
    b_dm.dung().save(f_dm2)
    ps_ = DocxDoc(f_dm2).paragraphs
    co_hinh_ = [p.text[:14] or p.style.name for p in ps_ for _ in p._p.findall('.//' + qn('a:blip'))]
    check('hình nổi neo ở tên bài, mục La Mã, dạng, đề mục in hoa: không rơi hình nào', len(co_hinh_) == 4 and
          SF.soat_noi_dung(b_dm.dau, f_dm2, b_dm.da_bo) == [], (co_hinh_, SF.soat_noi_dung(b_dm.dau, f_dm2, b_dm.da_bo)))
    check('hình của đề mục cuối tài liệu (không còn đoạn chữ nào sau nó) in giữa trang', co_hinh_[-1:] == [mau.K_HINH], co_hinh_)

    # đề mục vẽ bằng khung: tên bài đổi chỗ với số bài, nền bị bỏ (có khai), hình cạnh đó dời xuống dưới đề mục kế tiếp
    nen_, h_ = 'H1111111111', 'H2222222222'
    ng_ = [*'ỨNGDỤNGCẢMỨNG', *'BÀI5', nen_, h_, *'ILÝTHUYẾT', *'Máybiếnáplàthiếtbịbiếnđổiđiệnáp']
    mo_ = [*'BÀI5', *'ỨNGDỤNGCẢMỨNG', *'ILÝTHUYẾT', h_, *'Máybiếnáplàthiếtbịbiếnđổiđiệnáp']
    so_ = lambda m_: SF._soat(ng_, m_, [('nền', object())], [nen_], SF._op_neo(ng_, m_))
    check('bộ soát: tên bài và hình cùng dời, mỗi thứ một chỗ → không báo oan', so_(mo_) == [], so_(mo_))
    check('bộ soát: cũng chỗ đó mà hình mất thật → vẫn BẮT được', any('MẤT 1 khối' in x for x in so_([x for x in mo_ if x != h_])),
          so_([x for x in mo_ if x != h_]))

    # F11, F12 (Moment lực lớp 10, 29/12/2026): bảng không viền chỉ để xếp chỗ, sơ đồ SmartArt, đánh số lại, phương án theo câu
    def o_bang(o, *dong, con=None):
        """Ghi các dòng vào ô; con = số ô "Đáp án" của bảng con chèn sau dòng đầu."""
        o._tc.remove(o.paragraphs[0]._p)
        for n_, x_ in enumerate(dong):
            q_ = o.add_paragraph()
            for y_ in x_ if isinstance(x_, tuple) else (x_,):
                z.them(y_, False, q_)
            if con and not n_:
                t_ = o.add_table(1, con)
                t_.cell(0, 0).text = 'Đáp án:'

    def so_do_word(p):
        """Sơ đồ SmartArt "Bước 1 → …": chữ nằm ở phần dữ liệu riêng, không ở thân văn bản."""
        DG_ = 'http://schemas.openxmlformats.org/drawingml/2006/diagram'
        nut = lambda i_, t_: f'<dgm:pt modelId="{i_}"><dgm:t><a:p><a:r><a:t>{t_}</a:t></a:r></a:p></dgm:t></dgm:pt>'
        noi = lambda a_, b_, n_: f'<dgm:cxn modelId="c{a_}{b_}" srcId="{a_}" destId="{b_}" srcOrd="{n_}" destOrd="0"/>'
        xml = (f'<dgm:dataModel xmlns:dgm="{DG_}" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><dgm:ptLst><dgm:pt modelId="0" type="doc"/>'
               + nut(3, 'Bước 2') + nut(1, 'Bước 1') + nut(2, 'Vẽ các lực') + nut(4, 'Viết quy tắc moment') + '</dgm:ptLst><dgm:cxnLst>'
               + noi(0, 3, 1) + noi(0, 1, 0) + noi(1, 2, 0) + noi(3, 4, 0) + '</dgm:cxnLst></dgm:dataModel>')
        rid_ = z.d.part.relate_to(Part(PackURI('/word/diagrams/data1.xml'), 'application/vnd.openxmlformats-officedocument.drawingml.diagramData+xml',
                                       xml.encode('utf-8'), z.d.part.package), RT.DIAGRAM_DATA)
        p._p.append(parse_xml(f'<w:r {NS} xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"><w:drawing><wp:inline><wp:extent '
                              f'cx="4000000" cy="1500000"/><wp:docPr id="77" name="d"/><a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                              f'<a:graphicData uri="{DG_}"><dgm:relIds xmlns:dgm="{DG_}" r:dm="{rid_}"/></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>'))
    z = TaoDe()
    z.doan('I. LÝ THUYẾT', dam=True)
    z.doan('Ví dụ 1: Một thanh nhẹ quay quanh trục O.')
    z.doan('Dạng 1. VẬN DỤNG QUY TẮC MOMENT', dam=True)
    z.doan(so_do_word)
    z.doan('Ví dụ 1: Bập bênh cân bằng khi nào?')
    z.doan('II. LUYỆN TẬP', dam=True)
    z.doan('Câu 28: Moment lực đo bằng')
    z.doan('A. N.m.\tB. N.\tC. m.\tD. J.')
    t_ = z.d.add_table(1, 2)
    o_bang(t_.cell(0, 0), 'Câu 1: (14.7 CTST): Lực 6 N, cánh tay đòn 2 m. Moment lực là', 'A. 3 N.m.\tB. 12 N.m.', 'C. 8 N.m.\tD. 6 N.m.')
    o_bang(t_.cell(0, 1), (z.hinh('white', 3),))
    z.doan('III. TRẢ LỜI NGẮN', dam=True)
    t_ = z.d.add_table(2, 2)
    o_bang(t_.cell(1, 0), 'Câu 4: Thanh dài 80 cm, tính lực căng dây.', '', 'Câu 7: Cánh cửa chịu moment 60 N.m, tính lực.', con=5)
    o_bang(t_.cell(1, 1), (z.hinh('white', 3),))
    t_ = z.d.add_table(4, 4)
    for i_, x_ in enumerate(('', 'a', 'b', 'c')):
        t_.cell(i_, 0).text, t_.cell(i_, 1).text = x_, 'Phát biểu' if not i_ else f'Nhận định thứ {i_} về ngẫu lực.'
    f_xc = os.path.join(TMP, 'xep_cho.docx')
    z.d.save(f_xc)

    def dung_xc(**kw_):
        b_ = DF._Dung(f_xc, None, 10, **kw_)
        f_ = f_xc.replace('.docx', '_moi.docx')
        b_.dung().save(f_)
        return b_, DocxDoc(f_), SF.soat_noi_dung(b_.dau, f_, b_.da_bo, b_.ma_bo)
    b_xc, d_xc, l_xc = dung_xc()
    t_xc = [p.text for p in d_xc.paragraphs]
    check('F11: bảng xếp chỗ trải thành câu của mẫu, không còn bảng nào, nội dung không mất', not d_xc.tables and l_xc == [] and
          len(d_xc.element.body.findall('.//' + qn('a:blip'))) == 2, (len(d_xc.tables), l_xc))
    vt_ = [next(i_ for i_, x_ in enumerate(t_xc) if x_.startswith(k_)) for k_ in ('Câu 4', 'Đáp án', 'Câu 7')]
    check('F11: ô "Đáp án" chèn dưới Câu 4 vẫn ở Câu 4, không nhảy sang Câu 7', vt_ == sorted(vt_), t_xc)
    check('F11: sơ đồ SmartArt thành mấy dòng chữ, đúng thứ tự bước', [x_ for x_ in t_xc if x_.startswith('Bước')] == [
        'Bước 1: Vẽ các lực', 'Bước 2: Viết quy tắc moment'], t_xc)
    check('bảng đúng/sai có hai cột để trống tiêu đề → các ý có ô Đ, S', sum(mau.O_VUONG in x_ for x_ in t_xc) == 3, t_xc)
    check('mặc định KHÔNG đánh số lại', [x_.split('.')[0] for x_ in t_xc if x_.startswith(('Câu', 'Ví dụ'))] == [
        'Ví dụ 1', 'Ví dụ 1', 'Câu 28', 'Câu 1', 'Câu 4', 'Câu 7'], t_xc)
    b_xc, d_xc, l_xc = dung_xc(danh_so_lai=True, pa_doc=['II Câu 2'], cach_hinh=True)
    t_xc = [p.text for p in d_xc.paragraphs]
    check('F12: Câu chạy lại từ 1 sau mỗi đề mục, Ví dụ chạy suốt; bộ soát sạch, kể cả nhãn dính liền số "Câu 1: (14.7"', l_xc == [] and
          [x_.split('.')[0] for x_ in t_xc if x_.startswith(('Câu', 'Ví dụ'))] == ['Ví dụ 1', 'Ví dụ 2', 'Câu 1', 'Câu 2', 'Câu 1', 'Câu 2'], (l_xc, t_xc))
    check('F12: có bảng số cũ → số mới', ('Câu 28', 'Câu 1') in b_xc.doi_so and ('Câu 1', 'Câu 2') in b_xc.doi_so, b_xc.doi_so)
    check('F10: "II Câu 2" → chỉ câu đó mỗi phương án một dòng', 'B. 12 N.m.' in t_xc and any('A. N.m.\tB. N.' in x_ for x_ in t_xc), t_xc)
    dau_ = list(b_xc.dau)
    b_xc.doi_dau('Câu2', 'Câu9')
    check('F12: số in ra khác bảng số mới → bộ soát BẮT được', SF.soat_noi_dung(b_xc.dau, f_xc.replace('.docx', '_moi.docx')) != [] and
          SF.soat_noi_dung(dau_, f_xc.replace('.docx', '_moi.docx')) == [])

    # Chỉ câu bằng lời ("III trả lời ngắn Câu 3-6"), thêm dòng kẻ cho câu chưa có dòng, thay bản cũ (29/12/2026)
    noi_ = {'so_muc': 'iii', 'ten_muc': 'luyện tập dạng 1, 2', 'dang': '', 'phan': '', 'so_con': '3', 'ten_con': 'câu trắc nghiệm trả lời ngắn (1,5 điểm)'}
    dung_ = lambda k_, nhan_='Câu 5', n_=noi_: DF._Dung._trung(k_, nhan_, n_)
    check('chỉ câu: mục La Mã, tên đề mục, số đề mục con, dải số, nhiều số đều nhận', all(map(dung_, (
        'Câu 5', 'câu 3-6', 'Câu 3, 4,5', 'III Câu 5', 'III trả lời ngắn Câu 3-6', 'trả lời ngắn Câu 5', 'III.3 Câu 5', 'Câu 1, 4 – 6'))))
    check('chỉ câu: khác mục, khác phần, khác số, khác loại nhãn thì không nhận', not any(map(dung_, (
        'IV Câu 5', 'III đúng sai Câu 5', 'Câu 6-9', 'Dạng 1 Câu 5', 'PHẦN II Câu 5', 'Bài 5', 'III.2 Câu 5', 'Dạng 2'))) and
        dung_('Dạng 2 Bài 3', 'Bài 3', {**noi_, 'dang': 'dạng 2'}) and dung_('VD 2', 'Ví dụ 2') and dung_('PHẦN II Câu 5', 'PHẦN II Câu 5', {**noi_, 'phan': 'phần ii'}))
    kieu_xc = lambda d_: [(p_.style.name, p_.text[:6]) for p_ in d_.paragraphs]
    b_xc, d_xc, l_xc = dung_xc(danh_so_lai=True)
    check('báo câu trả lời ngắn chưa có dòng kẻ', b_xc.chua_ke() == [('III', 'Câu 1, 2')], b_xc.chua_ke())
    b_xc, d_xc, l_xc = dung_xc(danh_so_lai=True, dong={'III Câu 1-2': 3})
    k_xc = kieu_xc(d_xc)
    vt_ = [i_ for i_, x_ in enumerate(k_xc) if x_[0] == mau.K_DONG_CHAM]
    da_ = next(i_ for i_, x_ in enumerate(k_xc) if x_[1] == 'Đáp án')
    check('thêm dòng kẻ cho câu chưa có dòng: đúng số, ngay sau ô "Đáp án", câu sau cũng đủ, bộ soát sạch', len(vt_) == 6 and l_xc == [] and
          vt_[0] - da_ in (1, 2) and vt_[2] == vt_[0] + 2 and k_xc[vt_[2] + 1][1] == 'Câu 2.' and [x_[1:] for x_ in b_xc.doi_dong] == [(0, 3), (0, 3)] and
          b_xc.chua_ke() == [], (k_xc[da_ - 1:], b_xc.doi_dong))
    b_xc, d_xc, l_xc = dung_xc(danh_so_lai=True, dong={'Câu 1': 2, 'III Câu 9': 2})
    check('chỉ thiếu mục mà trùng nhiều câu, hoặc không có câu đó: báo rõ, KHÔNG đoán', not any(x_[0] == mau.K_DONG_CHAM for x_ in kieu_xc(d_xc)) and
          any('trùng 2 câu' in x_ for x_ in b_xc.ghi_chu) and any('không thấy câu số 9' in x_ for x_ in b_xc.ghi_chu), b_xc.ghi_chu)

    # hình của câu đúng / sai đứng cạnh các ý, ô Đ / S không rơi xuống dòng riêng; đề trắc nghiệm được đứng ở trang trước
    z = TaoDe()
    z.doan('I. LUYỆN TẬP', dam=True)
    z.doan('Câu 1: Moment lực đo bằng')
    z.doan('A. N.m.\tB. N.\tC. m.\tD. J.')
    z.doan('Câu 2: Tác dụng một moment ngẫu lực để quay bánh xe như hình:')
    t_ = z.d.add_table(4, 3)
    for i_, x_ in enumerate(('a. Ngẫu lực này làm bánh xe quay theo chiều ngược chiều kim đồng hồ.', 'b. Cặp lực đã cho là hai lực song song, ngược chiều và khác độ lớn.',
                             'c. Trong hình a), độ lớn của lực bằng 30 N.', 'd. Tác dụng ngẫu lực vào vị trí như ở hình a) để có lợi hơn về lực.')):
        t_.cell(i_, 0).text = x_
    z.them(z.hinh('gray', 8.5), False, t_.cell(0, 2).paragraphs[0])
    f_bx = os.path.join(TMP, 'banh_xe.docx')
    z.d.save(f_bx)
    b_bx = DF._Dung(f_bx, None, 10, cach_hinh=True)
    d_bx = b_bx.dung()
    y_bx = [p_ for p_ in d_bx.paragraphs if p_.style.name == mau.K_Y]
    check('câu đúng/sai có hình to: hình nổi cạnh các ý, không chiếm riêng một hàng', len(y_bx) == 4 and y_bx[0]._p.find('.//' + qn('wp:anchor')) is not None and
          not any(p_.style.name == mau.K_HINH for p_ in d_bx.paragraphs), [(p_.style.name, p_.text[:20]) for p_ in d_bx.paragraphs])
    check('bốn ý dừng cùng một mép để ô Đ, S thẳng cột', len({p_.paragraph_format.right_indent for p_ in y_bx}) == 1 and y_bx[0].paragraph_format.right_indent is not None)
    de_bx = next(p_ for p_ in d_bx.paragraphs if p_.text.startswith('Câu 1.'))
    check('đề trắc nghiệm không bị buộc đi liền phương án (được đứng cuối trang trước)', not de_bx.paragraph_format.keep_with_next)

    # lưu bản mới thì thay bản cũ máy đã giao; Thầy đã sửa tay thì giữ
    import tai_lieu._app as AP_
    cu_kho, AP_.kho_doc_san = AP_.kho_doc_san, lambda: os.path.join(TMP, 'du_lieu', 'doc_san')
    try:
        os.makedirs(os.path.join(TMP, 'du_lieu'))
        giao_ = os.path.join(TMP, 'giao_lai')
        os.makedirs(giao_)

        def giao_lan(chu_):
            f_ = os.path.join(TMP, 'ban_moi.pdf')
            with open(f_, 'w', encoding='utf-8') as t_:
                t_.write(chu_)
            g_ = []
            return os.path.basename(DF._giao(f_, giao_, 'Bài', g_)), g_
        lan1, lan2 = giao_lan('một'), giao_lan('hai')
        doc_ = lambda n_: open(os.path.join(giao_, n_), encoding='utf-8').read()
        check('giao lại: bản cũ chưa ai sửa → thay luôn, chỉ còn một file', lan1 == ('Bài.pdf', []) and lan2[0] == 'Bài.pdf' and 'Đã thay' in lan2[1][0] and
              os.listdir(giao_) == ['Bài.pdf'] and doc_('Bài.pdf') == 'hai', (lan1, lan2, os.listdir(giao_)))
        with open(os.path.join(giao_, 'Bài.pdf'), 'a', encoding='utf-8') as t_:
            t_.write(' Thầy sửa tay')
        lan3 = giao_lan('ba')
        check('Thầy đã sửa tay bản cũ → giữ nguyên, bản mới lưu "(1)" và có báo', lan3[0] == 'Bài (1).pdf' and doc_('Bài.pdf') == 'hai Thầy sửa tay' and
              'giữ lại' in lan3[1][0], (lan3, os.listdir(giao_)))
    finally:
        AP_.kho_doc_san = cu_kho

    # Word hỏng ngang không kèm lí do → tự thử lại; máy không có Word thì không thử
    XP2, goi2 = importlib.import_module('tai_lieu.xuat_pdf'), []
    goi_that, ngu_that = XP2.goi_word, XP2.time.sleep

    def goi_gia(ma_, ts_, han_):
        goi2.append(1)
        if len(goi2) == 1 or khong_co_word:
            return '{"ok": false, "loi": "%s", "so_trang": null}' % ('khong_word' if khong_co_word else '')
        with open(ts_[1], 'wb') as f_:
            f_.write(b'%PDF')
        return '{"ok": true, "loi": "", "so_trang": 2}'
    XP2.goi_word, XP2.time.sleep, khong_co_word = goi_gia, lambda s_: None, False
    try:
        r_ = XP2.xuat_pdf(f_bx, os.path.join(TMP, 'thu_lai.pdf'))
        check('xuất PDF: Word hỏng một lần thì tự thử lại', (r_['ok'], r_['so_trang'], len(goi2)) == (os.name == 'nt', 2 if os.name == 'nt' else None, 2 if os.name == 'nt' else 0), (r_, goi2))
        goi2.clear()
        khong_co_word = True
        r_ = XP2.xuat_pdf(f_bx, os.path.join(TMP, 'thu_lai.pdf'))
        check('xuất PDF: máy không có Word thì báo ngay, không thử lại', not r_['ok'] and len(goi2) <= 1, (r_, goi2))
    finally:
        XP2.goi_word, XP2.time.sleep = goi_that, ngu_that

    XT2 = importlib.import_module('tai_lieu.xem_trang')
    with fitz.open() as f_:
        for dong_ in (60, 6):
            pg_ = f_.new_page()
            for i_ in range(dong_):
                pg_.insert_text((40, 70 + 12 * i_), 'dong chu thu %d cua trang' % i_)
        f_.save(os.path.join(TMP, 'trang_cuoi.pdf'))
    check('trang cuối gần trống → nhắc thử dồn bớt một trang', [n_ for n_, ly_ in XT2.trang_can_xem(os.path.join(TMP, 'trang_cuoi.pdf')) if any('thử dồn' in x_ for x_ in ly_)] == [2],
          XT2.trang_can_xem(os.path.join(TMP, 'trang_cuoi.pdf')))

    # F8: Word mở file ra dùng số trang đã lưu, đếm lại thì khác. Word giả: `tam` / `chot` = vị trí đầu từng trang ở hai lượt đếm
    import types
    from tai_lieu.xuat_pdf import MO_WORD

    def cat_gia(a_, b_, luu, tam, chot, sau_in=None):
        """Chạy đúng đoạn mã _CON với Word giả → (kết quả, dấu cắt, [(trang đầu, trang cuối) mỗi lần in])."""
        lan = {'bang': tam}
        dau_, in_ = {}, []
        VT = lambda s: types.SimpleNamespace(Start=s, Information=lambda _: max(p for p, x in lan['bang'].items() if x <= s))

        class TaiLieu:
            Bookmarks = types.SimpleNamespace(Add=lambda ten, r: dau_.__setitem__(ten, r.Start))
            Repaginate = lambda s: None
            SaveAs2 = Close = lambda s, *a, **k: None
            Range = lambda s, x, y: VT(x)
            GoTo = lambda s, _1, _2, p: VT(lan['bang'][min(p, max(lan['bang']))])

            def ComputeStatistics(s, _):
                lan['bang'] = lan.get('cuoi') or chot
                return len(lan['bang'])

            def ExportAsFixedFormat(s, _p, _k, _o, _f, _r, x, y):
                in_.append((x, y))
                if sau_in and len(in_) == 1:
                    lan['bang'] = lan['cuoi'] = sau_in
        w_ = types.SimpleNamespace(Documents=types.SimpleNamespace(Open=lambda *a, **k: TaiLieu()), Quit=lambda *_: None,
                                   ActiveWindow=types.SimpleNamespace(View=types.SimpleNamespace(Type=7)))
        cu_, ra_ = (sys.argv, sys.stdout, sys.modules.get('pythoncom')), io.StringIO()
        sys.modules['pythoncom'] = types.SimpleNamespace(CoInitialize=lambda: None)
        sys.argv, sys.stdout = ['-c', 'v', 'r', 'p', str(a_), str(b_), str(luu)], ra_
        try:
            exec(compile(DF._CON.replace(MO_WORD, ''), '_CON', 'exec'), {'mo_word': lambda: w_})
        finally:
            sys.argv, sys.stdout = cu_[:2]
            if cu_[2] is None:
                del sys.modules['pythoncom']
            else:
                sys.modules['pythoncom'] = cu_[2]
        import json as _j
        return _j.loads(ra_.getvalue()), dau_, in_, w_.ActiveWindow.View.Type
    chot_ = {p: 100 * p for p in range(1, 181)}            # 180 trang, trang p bắt đầu ở 100p
    tam_ = {p: 100 * (p if p <= 90 else max(90, p - 2)) for p in range(1, 183)}     # file lưu 182 trang: từ trang 92 trở đi lệch 2
    k_, d_, i_, v_ = cat_gia(165, 171, 182, tam_, chot_)
    check('F8: file lưu 182 trang, Word đếm lại 180 → lấy theo số trang Thầy thấy, cắt và in cùng một dải', k_['ok'] and k_['lech'] == 2 and
          d_ == {'TLCATDAU': 16300, 'TLCATCUOI': 17000} and i_ == [(163, 169)] and v_ == 3, (k_, d_, i_, v_))
    k_, d_, i_, _ = cat_gia(20, 25, 182, tam_, chot_)
    check('F8: dải đứng trước chỗ lệch → số trang giữ nguyên', k_['lech'] == 0 and d_ == {'TLCATDAU': 2000, 'TLCATCUOI': 2600} and i_ == [(20, 25)], (k_, d_, i_))
    k_, d_, i_, _ = cat_gia(181, 182, 182, tam_, chot_)
    check('F8: hai trang cuối theo số Thầy thấy (Word đếm lại không còn số đó) vẫn lấy được', k_['ok'] and i_ == [(179, 180)] and
          d_ == {'TLCATDAU': 17900}, (k_, d_, i_))
    k_, d_, i_, _ = cat_gia(165, 171, 180, chot_, chot_)
    check('F8: hai lượt đếm như nhau → không đụng gì', k_['lech'] == 0 and i_ == [(165, 171)] and d_ == {'TLCATDAU': 16500, 'TLCATCUOI': 17200}, (k_, d_, i_))
    k_, d_, i_, _ = cat_gia(165, 171, 182, {**tam_, 165: 16350}, chot_)
    check('F8: chỗ Thầy thấy không phải đầu trang ở lượt đếm sau → không đoán độ lệch', k_['lech'] == 0 and i_ == [(165, 171)], (k_, i_))
    k_, d_, i_, _ = cat_gia(165, 171, 180, chot_, chot_, sau_in={p: 100 * p + 7 for p in range(1, 181)})
    check('F8: in xong trang bị xê dịch → đánh dấu và in lại cho khớp', len(i_) == 2 and d_ == {'TLCATDAU': 16507, 'TLCATCUOI': 17207}, (d_, i_))
    k_ = cat_gia(500, 510, 182, tam_, chot_)[0]
    check('F8: trang không có trong file → báo, không lấy bừa trang cuối', not k_['ok'] and '180' in k_['loi'], k_)
    f_app = os.path.join(TMP, 'so_trang.docx')
    with zipfile.ZipFile(f_app, 'w') as zf_:
        zf_.writestr('docProps/app.xml', '<Properties><Pages>182</Pages></Properties>')
    check('F8: đọc số trang đã lưu trong file; file không ghi thì 0', DF._trang_da_luu(f_app) == 182 and
          DF._trang_da_luu(os.path.join(TMP, 'khong_co.docx')) == 0)

    # chốt "sai dải trang": phần cắt ra phải là đúng các trang đã in
    lt_ = [f'Mục {t_}: nội dung lý thuyết của phần này được chép lại hai lần trong tài liệu' for t_ in 'abcdefghijkl']
    lt_ = [x.replace('Mục ' + c_, 'Mục ' + c_ * 14) for x, c_ in zip(lt_, 'abcdefghijkl')]
    cau_ = [f'Câu hỏi {c_ * 16} về hiện tượng cảm ứng điện từ trong thực tế' for c_ in 'mnopqrstuvxy' * 2]
    in_trang = lambda ds_: ['\n'.join(ds_[i_:i_ + 9]) for i_ in range(0, len(ds_), 9)]
    check('dải trang đúng → bộ soát im lặng', SF.soat_dai(lt_ + cau_, in_trang(lt_ + cau_)) == ([], []))
    l_dai = SF.soat_dai(lt_ + cau_, in_trang(cau_ + lt_))[0]
    check('cắt lệch dải trang → LỖI, kể cả khi lý thuyết chép lại ở cuối bản in', any('SAI DẢI TRANG' in x and 'đầu' in x for x in l_dai), l_dai)
    l_dai = SF.soat_dai(cau_[:12], in_trang(lt_ + cau_[:12]))[0]
    check('bản in có trang mà phần cắt không có → LỖI', any('trang đầu của bản in' in x for x in l_dai), l_dai)
    check('chữ hai bên không đối chiếu được (phông lạ) → chỉ nhắc, không báo lỗi oan', SF.soat_dai(lt_ + cau_, ['\x01\x02 ???'] * 4)[0] == [] and
          len(SF.soat_dai(lt_ + cau_, ['\x01\x02 ???'] * 4)[1]) == 1)

    # không có Word: vẫn ra file Word, nói rõ phần CHƯA soát; đòi cắt trang thì báo lỗi
    goc_cat, goc_pdf = DF.cat_trang, DF.xuat_pdf

    def khong_word(*a_, **k_):
        raise ValueError('máy này không có Word')
    DF.cat_trang, DF.xuat_pdf = khong_word, lambda *a_, **k_: {'ok': False, 'loi': 'không có Word', 'so_trang': None}
    try:
        r_kw = DF.doi_form(f_cu, os.path.join(TMP, 'form_khong_word'), khoi=11)
        check('không có Word: ra file Word, không có PDF, ghi rõ 2 việc CHƯA làm', r_kw['pdf'] is None and os.path.exists(r_kw['docx'])
              and r_kw['loi'] == [] and sum('CHƯA' in x for x in r_kw['ghi_chu']) == 2 and r_kw['so_dong_ke'] == 7, r_kw['ghi_chu'])
        check('báo cáo ghi dòng đầu, dòng cuối của phần đã lấy', r_kw['pham_vi'][0].startswith('BÀI 16. LỰC') and
              r_kw['pham_vi'][1] == 'Hết phần luyện tập.', r_kw['pham_vi'])
        try:
            DF.doi_form(f_cu, os.path.join(TMP, 'form_khong_word'), trang=(1, 2))
            check('không có Word mà đòi cắt trang: báo lỗi', False)
        except ValueError:
            check('không có Word mà đòi cắt trang: báo lỗi', True)
    finally:
        DF.cat_trang, DF.xuat_pdf = goc_cat, goc_pdf

    # đếm dòng kẻ trên bản in gốc
    pdf_ke = fitz.open()
    pg = pdf_ke.new_page()
    for k_, t_ in enumerate(('Câu 1: Tính lực.', '.' * 150, '.' * 150, 'Câu 2: Vẽ hình.', '.' * 150, 'chữ xen giữa hai cụm', '.' * 150, '.' * 150)):
        pg.insert_text((40, 100 + 18 * k_), t_, fontsize=9)
    p_ke = os.path.join(TMP, 'dem_ke.pdf')
    pdf_ke.save(p_ke)
    pdf_ke.close()
    check('đếm dòng kẻ trên PDF gốc: theo từng cụm, đúng nhãn câu đứng trước', DF.dem_dong_ke(p_ke) == [['Câu 1', 2], ['Câu 2', 1], ['Câu 2', 2]],
          DF.dem_dong_ke(p_ke))

    # soát hình ngay trên trang in
    def trang_thu(khung, ten_):
        pdf_ = fitz.open()
        pg_ = pdf_.new_page(width=595, height=842)
        pg_.insert_text((30, 100), 'Câu 1. Cho hình bên, tính lực tương tác.', fontsize=12)
        pg_.insert_text((30, 822), mau.TEN_LOP + ' · ' + mau.ZALO, fontsize=9)
        anh = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 120, 80))
        anh.clear_with(180)
        pg_.insert_image(fitz.Rect(*khung), pixmap=anh)
        p_ = os.path.join(TMP, ten_)
        pdf_.save(p_)
        pdf_.close()
        return SF.soat_hinh(p_)[0]
    check('soát hình: hình nằm gọn trong trang thì không báo', trang_thu((420, 130, 540, 210), 'hinh_tot.pdf') == [])
    l_rot = trang_thu((420, 770, 540, 850), 'hinh_rot.pdf')
    check('soát hình BẮT được: hình rớt xuống chân trang', any('CHÂN TRANG' in x for x in l_rot), l_rot)
    l_de = trang_thu((60, 86, 180, 166), 'hinh_de.pdf')
    check('soát hình BẮT được: hình đè lên chữ', any('đè chữ' in x for x in l_de), l_de)
    # ca do người soát tìm ra 26/12/2026: hình nổi, chữ trong bảng, bộ soát bị che
    from docx.oxml import parse_xml as _px
    NS_ = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
           'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"')

    def noi_anh(doan, lech_pt=0):
        """Ảnh trong dòng → hình nổi neo ở ĐẦU đoạn."""
        r_ = doan.add_run()
        r_.add_picture(anh_, width=_Pt(90))
        inl = r_._r.find('.//' + qn('wp:inline'))
        a_ = _px(f'<wp:anchor {NS_} distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="1" behindDoc="0" locked="0" '
                 f'layoutInCell="1" allowOverlap="1"><wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="column"><wp:posOffset>3000000'
                 f'</wp:posOffset></wp:positionH><wp:positionV relativeFrom="paragraph"><wp:posOffset>{lech_pt * 12700}</wp:posOffset></wp:positionV></wp:anchor>')
        for c_ in list(inl):
            a_.append(c_)
            if c_.tag == qn('wp:extent'):
                a_.append(_px(f'<wp:wrapSquare {NS_} wrapText="bothSides"/>'))
        inl.getparent().replace(inl, a_)
        doan._p.remove(r_._r)
        doan._p.insert(1 if doan._p.pPr is not None else 0, r_._r)
    from docx.shared import Pt as _Pt
    from PIL import Image as _PI
    anh_ = os.path.join(TMP, 'anh_thu.png')
    _PI.effect_noise((180, 120), 60).convert('RGB').save(anh_)

    def lam(viec, **kw):
        g_, m_ = os.path.join(TMP, 'soat_goc.docx'), os.path.join(TMP, 'soat_moi.docx')
        d_ = DocxDoc()
        viec(d_)
        d_.save(g_)
        b_ = DF._Dung(g_, None, 11, None, DF.GIAN_CHU, kw.get('hinh'), None)
        b_.dung().save(m_)
        return b_, DocxDoc(m_), SF.soat_noi_dung(b_.dau, m_, b_.da_bo, b_.ma_bo)
    chu_het = lambda d_: '\n'.join(p.text for p in d_.paragraphs)
    co_hinh = lambda d_, dau: next((k for k, p in enumerate(d_.paragraphs) if 'blip' in p._p.xml), -1) if dau is None else \
        any('blip' in p._p.xml for p in d_.paragraphs if p.text.startswith(dau))

    def v1(d_):
        d_.add_paragraph('Câu 1. Mạch điện như hình bên có cường độ là')
        noi_anh(d_.add_paragraph('A. 1,5 A.\tB. 2,0 A.\tC. 2,5 A.\tD. 3,0 A.'))
    b_, n_, l_ = lam(v1)
    check('hình nổi neo ở dòng phương án: còn đủ A–D và hình', not l_ and all(x in chu_het(n_) for x in ('1,5 A', '2,0 A', '2,5 A', '3,0 A'))
          and co_hinh(n_, None) >= 0 and not b_.ghi_chu, (l_, chu_het(n_)))

    def v2(d_):
        t_ = d_.add_table(2, 2)
        for o_, x in zip((c for r in t_.rows for c in r.cells), ('Đại lượng', 'Giá trị', 'Tốc độ v', '20 m/s')):
            o_.text = x
            o_._tc.get_or_add_tcPr().append(_px(f'<w:shd {NS_} w:val="clear" w:color="auto" w:fill="auto"/>'))
            o_.paragraphs[0].runs[0]._r.get_or_add_rPr().append(_px(f'<w:color {NS_} w:val="auto"/>'))
        r_ = d_.add_paragraph('Một vật rơi tự do').add_run(' từ độ cao 45 m')
        r_._r.get_or_add_rPr().append(_px(f'<w:vanish {NS_} w:val="0"/>'))
    b_, n_, l_ = lam(v2)
    check('nền "auto", vanish=0 không phải chữ rác', not b_.da_bo and '20 m/s' in [c.text for t in n_.tables for r in t.rows for c in r.cells]
          and 'từ độ cao 45 m' in chu_het(n_), b_.da_bo)

    def v3(d_):
        d_.add_paragraph('Câu 1. Một vật chuyển động như hình bên.')
        noi_anh(d_.add_paragraph())
    b_, n_, l_ = lam(v3)
    check('hình nổi ở đoạn cuối file không bị bỏ', not l_ and co_hinh(n_, None) >= 0, l_)

    def v4(d_):
        d_.add_paragraph('Câu 1. Vật treo vào lò xo như hình bên, độ cứng 100 N/m.')
        noi_anh(d_.add_paragraph(), -70)
        d_.add_paragraph('Câu 2. Phát biểu định luật Ôm.')
    b_, n_, l_ = lam(v4)
    check('hình kéo ngược lên ngang Câu 1 không nhảy sang Câu 2', not l_ and not co_hinh(n_, 'Câu 2') and co_hinh(n_, None) >= 0)

    def v5(d_):
        d_.add_paragraph('PHẦN I. Câu trắc nghiệm nhiều phương án lựa chọn').runs[0].bold = True
        noi_anh(d_.add_paragraph('Câu 5. Con lắc lò xo dao động như hình bên, khối lượng 200 g, độ cứng 100 N/m. Tính chu kì.'))
    rong_ = lambda d_: max(int(e.get('cx')) for p in d_.paragraphs for e in p._p.iter(qn('wp:extent')))
    r0, r1 = rong_(lam(v5)[1]), rong_(lam(v5, hinh={'Câu 5': .2})[1])
    check('thu hình bằng nhãn ngắn "Câu 5" có tác dụng; nhãn lạ thì báo', r1 < .5 * r0 and any('Câu 99' in x for x in lam(v5, hinh={'Câu 99': .5})[0].ghi_chu), (r0, r1))
    H1_, H2_, O1_ = 'H' + '1' * 10, 'H' + '2' * 10, 'O' + '3' * 10
    d_ = DocxDoc()
    d_.add_paragraph('Câu 1. Cho mạch.')
    d_.save(k_ := os.path.join(TMP, 'soat_che.docx'))
    ng_ = [c for c in 'Câu1Chomạch'] + [H1_]
    check('bỏ một nét trang trí không che được hình bị mất', SF.soat_noi_dung(ng_, k_, [('nét trang trí', object())], [])
          and not SF.soat_noi_dung(ng_, k_, [('nền', object())], [H1_]))
    dai_ = ['Câu 1. ' + 'Vật thứ nhất chuyển động thẳng đều trên đường ray nằm ngang. ' * 2] + [f'Câu {i}. ' + 'Phát biểu nào đúng về dao động điều hòa của con lắc? ' * 6 for i in range(2, 14)]
    for ten_, thu_ in (('a', dai_), ('b', dai_[1:] + dai_[:1])):
        d_ = DocxDoc()
        for x in thu_:
            d_.add_paragraph(x)
        d_.save(os.path.join(TMP, f'doi_{ten_}.docx'))
    da_ = DocxDoc(os.path.join(TMP, 'doi_a.docx'))
    ng_ = SF._dau(da_.part, da_.element.body)
    check('một câu bị dời đi xa → báo đổi chỗ', any('ĐỔI CHỖ' in x for x in SF.soat_noi_dung(ng_, os.path.join(TMP, 'doi_b.docx')))
          and not SF.soat_noi_dung(ng_, os.path.join(TMP, 'doi_a.docx')))
    for x, y in (('Cường độ 1.5 A', 'Cường độ 15 A'),):
        d_ = DocxDoc()
        d_.add_paragraph(y)
        d_.save(k_)
        d2_ = DocxDoc()
        d2_.add_paragraph(x)
        check('mất dấu chấm thập phân → báo', SF.soat_noi_dung(SF._dau(d2_.part, d2_.element.body), k_))
    # tăng tốc 26/12/2026: nhanh hơn nhưng phải cho đúng kết quả cũ
    import json as _js
    import random as _rd
    rd_, lech_ = _rd.Random(3), []
    for lan_ in range(25):
        a_ = [rd_.choice('abcdefgh ') if rd_.random() < .9 else f'O{rd_.randrange(50):010x}' for _ in range(700)]
        b_ = list(a_)
        for _ in range(rd_.randrange(4)):
            i_, n_ = rd_.randrange(650), rd_.randrange(1, 40)
            b_[i_:i_ + n_] = rd_.choice([[], list('XYZ'), b_[i_:i_ + n_] * 2])
        op_ = SF._op_neo(a_, b_)
        x_, y_ = [], []
        for o, i1, i2, j1, j2 in op_:
            x_ += a_[i1:i2]
            y_ += b_[j1:j2]
            if o == 'equal' and a_[i1:i2] != b_[j1:j2]:
                lech_.append(lan_)
        if x_ != a_ or y_ != b_ or bool([o for o in op_ if o[0] != 'equal']) != (a_ != b_):
            lech_.append(lan_)
    check('so nhanh có neo: phủ hết hai dãy, có khác thì báo có khác', not lech_, lech_)
    from tai_lieu.xuat_pdf import chep_khong_nen, chep_nen
    import zipfile as _zf
    k1_, k2_ = os.path.join(TMP, 'khong_nen.docx'), os.path.join(TMP, 'nen_lai.docx')
    chep_khong_nen(bw['hs'], k1_)
    chep_nen(k1_, k2_)
    noi_ = lambda f: {n: _zf.ZipFile(f).read(n) for n in _zf.ZipFile(f).namelist()}
    check('file tạm không nén rồi nén lại: ruột giống từng byte', noi_(bw['hs']) == noi_(k1_) == noi_(k2_)
          and os.path.getsize(k2_) < os.path.getsize(k1_))
    import importlib as _il
    DFm = _il.import_module('tai_lieu.doi_form')
    DFm._KHO_CAT, goi_ = os.path.join(TMP, 'kho_cat'), []
    that_ = DFm.goi_word

    def word_gia(ma, ts, han):
        goi_.append(ts)
        shutil.copyfile(ts[0], ts[1])
        open(ts[2], 'wb').write(b'%PDF gia')
        return _js.dumps({'ok': True, 'loi': '', 'tong': 119})
    DFm.goi_word = word_gia
    try:
        t_ = [os.path.join(TMP, f'cat{i}') for i in range(4)]
        for x in t_:
            os.makedirs(x)
        c1_, c2_ = DFm.cat_trang(bw['hs'], t_[0], (1, 2)), DFm.cat_trang(bw['hs'], t_[1], (1, 2))
        DFm.cat_trang(bw['hs'], t_[2], (1, 3))
        DFm.cat_trang(bw['gv'], t_[3], (1, 2))
        kho_ = os.path.dirname(c2_['pdf'])
        os.remove(os.path.join(kho_, 'cat.docx'))
        os.makedirs(t5_ := os.path.join(TMP, 'cat5'))
        c5_ = DFm.cat_trang(bw['hs'], t5_, (1, 2))
        check('bản cất thiếu tệp → cắt lại, không dùng nhầm cả file', len(goi_) == 4 and c5_['cat'] and os.path.exists(c5_['cat']))
        goi_.pop()
        check('cất bản cắt trang: cùng file cùng dải thì khỏi gọi Word lại; đổi dải hoặc đổi file thì cắt lại',
              len(goi_) == 3 and c2_['tong'] == 119 and open(c2_['pdf'], 'rb').read() == b'%PDF gia' and noi_(c1_['cat']) == noi_(c2_['cat']))
    finally:
        DFm.goi_word = that_
    from tai_lieu.xem_trang import ghep_anh, trang_can_xem
    pdf_ = fitz.open()
    for n_, dong_ in enumerate((40, 12, 40, 40, 2)):
        pg_ = pdf_.new_page(width=595, height=842)
        for i_ in range(dong_):
            pg_.insert_text((60, 60 + 18 * i_), 'Dong chu cua bai tap so mot', fontsize=11)
        pg_.insert_text((30, 822), mau.TEN_LOP + ' · ' + mau.ZALO, fontsize=9)
    px_ = os.path.join(TMP, 'xem.pdf')
    pdf_.save(px_)
    pdf_.close()
    ds_ = trang_can_xem(px_)
    check('chọn trang nên xem: trang trống nửa dưới và trang cuối lèo tèo, không chọn trang đầy', [n for n, _ in ds_] == [2, 5]
          and 'cuối trang' in ds_[0][1][0], ds_)
    a_ = ghep_anh(px_, ds_, os.path.join(TMP, 'xem'))
    check('ghép ảnh tổng + ảnh trang nên xem', all(os.path.getsize(a_[k]) > 5000 for k in ('tong', 'can_xem')))
    ma_, ra_ = chay('tl_doi_form.py', '-h')
    check('skill: tl_doi_form.py có trong gói, chạy được', ma_ == 0 and '--trang' in ra_, ra_[-200:])

finally:
    for n in pngs:
        try:
            os.remove(os.path.join(IMG_DIR, n))
        except OSError:
            pass
    shutil.rmtree(TMP, ignore_errors=True)

print(f'{ok} PASS, {fail} FAIL')
sys.exit(1 if fail else 0)
