# -*- coding: utf-8 -*-
"""Bộ test offline của GĐ 2 — tài liệu bài tập TRONG APP (docs/KE-HOACH-BO-SKILL-TAI-LIEU.md mục 12).

Không gọi AI, không đụng Downloads / cài đặt thật (thư mục + cài đặt của app được thay bằng bản tạm):
  A. Model: Question.answer_lines, Document.answer_lines_default (tài liệu cũ vẫn nạp được)
  B. Mặc định Thầy chốt 24/12/2026: trắc nghiệm 0 dòng, số câu giữ theo tài liệu gốc; bảng đáp án theo phần
  C. Bản xem trước cho editor (tai_lieu.xem_truoc): loại câu, số dòng, băm + mức độ
  D. Ba điểm cuối /api/export/tailieu/preview · /api/export/tailieu · /api/tailieu/tach-ban (+ tải file)
  E. Giao diện: mọi phần tử app.js gọi tới đều có trong index.html

    python test_tai_lieu_app.py
"""
import io
import os
import json
import re
import shutil
import sys
import tempfile

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)

from docx import Document as DocxDoc

from core.document_model import (Document, Section, Question, clean_answer_lines,
                                 clean_answer_lines_default)
from tai_lieu import (lap_khoi, xem_truoc, so_dong_mac_dinh, dung_tai_lieu, doc_doan, kiem_ban_goc, mau,
                      mau_thu)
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


TMP = tempfile.mkdtemp(prefix='tl_app_test_')
GIAO = tempfile.mkdtemp(prefix='tl_app_giao_')          # thay cho thư mục Tải về thật
K = {k: _chuan(v) for k, v in vars(mau).items() if k.startswith('K_') and isinstance(v, str)}


def kieu(duong, ten):
    return [x['chu'] for x in doc_doan(duong)['doan'] if x['kieu'] == K[ten]]


def de_4_phan():
    """Đề kiểm tra 4 phần, số câu của "tài liệu gốc" đánh lại từ 1 ở mỗi phần, có 1 câu số lạ (17)."""
    Q = Question
    p1 = Section(type='trac_nghiem_lua_chon', label='PHẦN I. TRẮC NGHIỆM NHIỀU LỰA CHỌN', questions=[
        Q(number=1, text='Đơn vị của lực là', options=['A. N.', 'B. J.', 'C. W.', 'D. Pa.'], correct_answer='A',
          ai_solution='Lực đo bằng niutơn. Chọn A.'),
        Q(number=2, text='Đơn vị của công là', options=['A. N.', 'B. J.', 'C. W.', 'D. Pa.'], correct_answer='B'),
        Q(number='17', text='Đơn vị của công suất là', options=['A. N.', 'B. J.', 'C. W.', 'D. Pa.'],
          correct_answer='C')])
    p2 = Section(type='dung_sai', label='PHẦN II. ĐÚNG SAI', questions=[
        Q(number=1, text='Một vật rơi tự do.', sub_items=['a) Vận tốc tăng đều.', 'b) Gia tốc bằng 0.',
                                                         'c) Quỹ đạo thẳng.', 'd) Lực cản đáng kể.'],
          correct_answer='ĐSĐS')])
    p3 = Section(type='tra_loi_ngan', label='PHẦN III. TRẢ LỜI NGẮN', questions=[
        Q(number=1, text='Một vật rơi 2 s, lấy $g = 10$ m/s$^2$. Quãng đường rơi là bao nhiêu mét?',
          correct_answer='20', ai_solution='$s = \\frac{1}{2}gt^2 = 20$ m.')])
    p4 = Section(type='tu_luan', label='PHẦN IV. TỰ LUẬN', questions=[
        Q(number=1, text='Chứng minh công thức $v^2 - v_0^2 = 2as$.'),
        Q(number=0, text='Câu không có số.')])
    return Document(title='Đề thử bốn phần', grade=10, sections=[p1, p2, p3, p4])


try:
    # ───────────────────────── A. MODEL ─────────────────────────
    print('A. Model: số dòng kẻ của câu + mặc định của tài liệu')
    cu = {'title': 'Tài liệu cũ', 'sections': [{'questions': [{'text': 'câu cũ', 'options': ['A. 1']}]}]}
    dcu = Document.from_dict(cu)
    check('tài liệu cũ thiếu trường vẫn nạp được: answer_lines = None, mặc định rỗng',
          dcu.sections[0].questions[0].answer_lines is None and dcu.answer_lines_default == {})
    check('to_dict có đủ 2 trường mới',
          'answer_lines' in dcu.sections[0].questions[0].to_dict() and 'answer_lines_default' in dcu.to_dict())
    check('số dòng của câu: số / chuỗi số / 0 giữ; rỗng, None, chữ → None; kẹp 0…40',
          [clean_answer_lines(v) for v in (3, '4', 0, '0', '', None, 'abc', 99, -2, 2.0, True)]
          == [3, 4, 0, 0, None, None, None, 40, 0, 2, None])
    check('mặc định của tài liệu: bỏ khoá lạ, kẹp số',
          clean_answer_lines_default({'mcq': '1', 'tf': -5, 'x': 9, 'essay': 77, 'short': ''})
          == {'mcq': 1, 'tf': 0, 'essay': 40} and clean_answer_lines_default(None) == {}
          and clean_answer_lines_default('abc') == {})
    d = Document.from_dict({'answer_lines_default': {'essay': 8}, 'sections': [
        {'questions': [{'text': 'a', 'answer_lines': '6'}, {'text': 'b', 'answer_lines': 0}, {'text': 'c'}]}]})
    check('vòng lặp JSON giữ nguyên', Document.from_json(d.to_json()).to_dict() == d.to_dict() and
          [q.answer_lines for q in d.sections[0].questions] == [6, 0, None] and d.answer_lines_default == {'essay': 8})

    # ───────────────────────── B. MẶC ĐỊNH THẦY CHỐT ─────────────────────────
    print('B. Mặc định: trắc nghiệm 0 dòng, số câu theo tài liệu gốc')
    check('mẫu: TN 0 · Đ-S 3 · TLN 2 · tự luận 5 · ví dụ 3',
          mau.SO_DONG_MAC_DINH == {'mcq': 0, 'tf': 3, 'short': 2, 'essay': 5, 'vi_du': 3}, mau.SO_DONG_MAC_DINH)
    check("mẫu: đánh số mặc định 'giu' (căn cứ tài liệu gốc)", mau.DANH_SO_MAC_DINH == 'giu')
    de = de_4_phan()
    kh = lap_khoi(de)
    cs = kh['cau']
    check('số dòng mặc định theo loại câu: 0 · 0 · 0 · 3 · 2 · 5 · 5',
          [c.so_dong for c in cs] == [0, 0, 0, 3, 2, 5, 5], [c.so_dong for c in cs])
    check('giữ số câu của tài liệu gốc (kể cả số ghi dạng chuỗi); câu thiếu số → số thứ tự',
          [c.nhan for c in cs] == ['Câu 1', 'Câu 2', 'Câu 17', 'Câu 1', 'Câu 1', 'Câu 1', 'Câu 7'],
          [c.nhan for c in cs])
    check("lap_khoi báo cách đánh số đang dùng", kh['danh_so'] == 'giu')
    check("'theo_phan' và 'lien_tuc' vẫn chọn được",
          [c.nhan for c in lap_khoi(de, danh_so='theo_phan')['cau']][:4] == ['Câu 1', 'Câu 2', 'Câu 3', 'Câu 1'] and
          [c.so for c in lap_khoi(de, danh_so='lien_tuc')['cau']] == [1, 2, 3, 4, 5, 6, 7])
    vd = Document(sections=[Section(type='tu_luan', label='Dạng 1. Thử', questions=[
        Question(number=5, text='ví dụ số 5', kind='vi_du'), Question(number=6, text='ví dụ số 6', kind='vi_du'),
        Question(number=1, text='câu 1')])])
    check('ví dụ cũng giữ số gốc: Ví dụ 5, Ví dụ 6', [c.nhan for c in lap_khoi(vd)['cau']] == ['Ví dụ 5', 'Ví dụ 6', 'Câu 1'])
    check('tên gọn của phần: Phần I…IV, Dạng 1',
          [c.phan for c in cs] == ['Phần I'] * 3 + ['Phần II', 'Phần III', 'Phần IV', 'Phần IV'] and
          lap_khoi(vd)['cau'][2].phan == 'Dạng 1', [c.phan for c in cs])

    de.answer_lines_default = {'mcq': 1, 'essay': 9}
    de.sections[0].questions[1].answer_lines = 4
    de.sections[3].questions[0].answer_lines = 0
    check('thứ tự ưu tiên: số của câu > tham số so_dong > mặc định tài liệu > mẫu',
          [c.so_dong for c in lap_khoi(de)['cau']] == [1, 4, 1, 3, 2, 0, 9] and
          [c.so_dong for c in lap_khoi(de, so_dong={'mcq': 2, 'tf': 6})['cau']] == [2, 4, 2, 6, 2, 0, 9])
    check('so_dong_mac_dinh gộp đúng 3 nguồn',
          so_dong_mac_dinh(de, {'tf': 6}) == {'mcq': 1, 'tf': 6, 'short': 2, 'essay': 9, 'vi_du': 3})

    p = os.path.join(TMP, 'bon_phan.docx')
    dung_tai_lieu(de_4_phan(), p)
    bd = kieu(p, 'K_BANG_DAP_AN')
    check('số câu lặp giữa các phần → bảng đáp án ghi theo từng phần',
          bd[:7] == ['BẢNG ĐÁP ÁN', 'Phần I:', '1. A\t2. B\t17. C', 'Phần II:', '1. ĐSĐS', 'Phần III:', '1. 20'], bd)
    check('nhãn câu trong file đúng số gốc',
          [re.match(r'Câu \d+', t).group(0) for t in kieu(p, 'K_CAU')] ==
          ['Câu 1', 'Câu 2', 'Câu 17', 'Câu 1', 'Câu 1', 'Câu 1', 'Câu 7'])
    check('trắc nghiệm không có dòng kẻ: tổng dòng kẻ = 3 + 2 + 5 + 5', len(kieu(p, 'K_DONG_CHAM')) == 15,
          len(kieu(p, 'K_DONG_CHAM')))
    p2 = os.path.join(TMP, 'lien_tuc.docx')
    dung_tai_lieu(de_4_phan(), p2, danh_so='lien_tuc')
    bd2 = kieu(p2, 'K_BANG_DAP_AN')
    check('số câu không lặp (liền mạch) → bảng đáp án một dãy, không ghi tên phần',
          bd2[1].startswith('1. A\t2. B\t3. C\t4. ĐSĐS\t5. 20') and not any(t.endswith(':') for t in bd2), bd2)

    # ───────────────────────── C. BẢN XEM TRƯỚC ─────────────────────────
    print('C. Bản xem trước cho editor')
    doc = mau_thu.tai_lieu_mau()
    xt = xem_truoc(doc)
    r = {x['id']: x for x in xt['cau']}
    qs = [q for s in doc.sections for q in s.questions]
    check('mỗi câu / ví dụ một dòng, đúng thứ tự', [x['id'] for x in xt['cau']] == [q.id for q in qs])
    check('đếm: 11 câu + 1 ví dụ, lời giải 11/11, đáp án 9/9',
          (xt['so_cau'], xt['so_vi_du'], xt['co_loi_giai'], xt['co_dap_an'], xt['can_dap_an']) == (11, 1, 11, 9, 9),
          (xt['so_cau'], xt['so_vi_du'], xt['co_loi_giai'], xt['co_dap_an'], xt['can_dap_an']))
    check('loại câu + cờ ví dụ', (r[qs[0].id]['vi_du'], r[qs[1].id]['kind'], r[qs[3].id]['kind'],
                                  r[qs[4].id]['kind']) == (True, 'mcq', 'tf', 'short'))
    check('số dòng + cờ đặt riêng', r[qs[1].id]['so_dong'] == 0 and r[qs[1].id]['dat_rieng'] is True
          and r[qs[2].id]['so_dong'] == 2)
    check('ước số dòng theo lời giải có sẵn', all(x['uoc'] >= 1 for x in xt['cau'] if x['co_loi_giai']))
    from core.muc_do import collect
    ds = {e['q'].id: e for e in collect(doc)}
    check('ví dụ trong phần lý thuyết cũng được xét mức độ như câu luyện tập', len(ds) == 12
          and r[qs[0].id]['lv']['ids'] == ['chung'])
    check('băm ở thẻ câu trùng băm gửi AI, đủ mọi câu (lệch thì đề xuất bị coi là của bản đề cũ)',
          all(r[i]['lv']['hash'] == e['hash'] and r[i]['lv']['ids'] == e['ids'] for i, e in ds.items()))
    from core.azota_export import _plan_question, _section_kind
    from core.muc_do import content_hash
    s3 = doc.sections[2]
    it = _plan_question(s3, s3.questions[0], _section_kind(s3), 1)
    lv = r[s3.questions[0].id]['lv']
    check('băm bản đề trùng với bảng Azota (mức duyệt ở đâu cũng dùng chung)',
          lv['hash'] == content_hash(it) and lv['approved'] == {'chung': 'B'} and lv['ids'] == ['chung'])
    check('tổng hợp mức độ: 17/18 ý đã duyệt (ví dụ chưa) — NB 4 · TH 7 · VD 5 · VDC 1',
          xt['muc_do'] == {'dem': {'NB': 4, 'TH': 7, 'VD': 5, 'VDC': 1}, 'so_y': 18, 'da_duyet': 17,
                           'duyet_ban_cu': 0, 'ai_cho_duyet': 0}, xt['muc_do'])
    s3.questions[0].text += ' (sửa)'
    from core.muc_do import RULESET_VERSION
    it2 = _plan_question(s3, s3.questions[1], _section_kind(s3), 2)
    s3.questions[1].levels = {}
    s3.questions[1].level_ai = {'ruleset': RULESET_VERSION, 'hash': content_hash(it2),
                                'items': [{'item': 'chung', 'level': 'VD', 'status': 'proposed'}]}
    x2 = xem_truoc(doc)
    r2 = {x['id']: x for x in x2['cau']}
    check('sửa đề → mức cũ thành "duyệt cho bản đề cũ"; đề xuất AI chưa duyệt được đếm riêng',
          r2[s3.questions[0].id]['lv']['approved'] == {} and r2[s3.questions[0].id]['lv']['stale'] == {'chung': 'B'}
          and x2['muc_do']['da_duyet'] == 15 and x2['muc_do']['duyet_ban_cu'] == 1
          and x2['muc_do']['ai_cho_duyet'] == 1, x2['muc_do'])

    # ───────────────────────── D. ĐIỂM CUỐI ─────────────────────────
    print('D. Điểm cuối của app (thư mục và cài đặt tạm)')
    import app as A
    EXP, UP = os.path.join(TMP, 'exports'), os.path.join(TMP, 'uploads')
    os.makedirs(EXP)
    os.makedirs(UP)
    A.EXPORT_DIR, A.UPLOAD_DIR = EXP, UP
    cai_dat, da_chep = {}, []
    A.get_settings = lambda: dict(cai_dat)
    A.update_settings = lambda d: cai_dat.update({k: str(v) for k, v in d.items()})
    A.copy_to_destinations = lambda path, s: (da_chep.append(os.path.basename(path)) or ['(thử) Downloads'])
    A._save_dirs = lambda s: [('save_dir', GIAO)]          # phần Đ (đổi form) chép file bằng đường này
    c = A.app.test_client()
    mau_doc = mau_thu.tai_lieu_mau()
    jd = mau_doc.to_dict()

    rp = c.post('/api/export/tailieu/preview', json={})
    check('xem trước: thiếu tài liệu → 400', rp.status_code == 400 and 'error' in rp.get_json())
    rp = c.post('/api/export/tailieu/preview', json={'document': jd})
    j = rp.get_json()
    check('xem trước: 200, đủ câu + tuỳ chọn mặc định',
          rp.status_code == 200 and len(j['cau']) == 12 and j['khoi_mac_dinh'] == 11 and
          j['tuy_chon'] == {'muc_do': 'duyet', 'bang_dap_an': True, 'logo_chim': True, 'danh_so': 'giu',
                            'ban': ['goc', 'hs', 'gv']} and
          j['tieu_de_mac_dinh'] == 'CHỦ ĐỀ 2. PHƯƠNG TRÌNH DAO ĐỘNG ĐIỀU HOÀ', j.get('tuy_chon'))
    check('xem trước: số dòng mặc định hiện hành + của mẫu',
          j['so_dong_mac_dinh'] == j['so_dong_mau'] == {'mcq': 0, 'tf': 3, 'short': 2, 'essay': 5, 'vi_du': 3})
    rp = c.post('/api/export/tailieu/preview', json={'document': {'title': 'Trống', 'sections': []}})
    check('xem trước: tài liệu trống vẫn trả 200 (0 câu)', rp.status_code == 200 and rp.get_json()['cau'] == [])

    rx = c.post('/api/export/tailieu', json={'document': jd})
    j = rx.get_json()
    ten = 'CHỦ ĐỀ 2. PHƯƠNG TRÌNH DAO ĐỘNG ĐIỀU HOÀ'
    check('xuất: 200, giao đủ 3 bản đúng tên',
          rx.status_code == 200 and [f['name'] for f in j['files']] ==
          [f'{ten} - Bản gốc.docx', f'{ten} - Bản HS.docx', f'{ten} - Bản GV.docx'], j)
    check('xuất: file nằm ở thư mục xuất, đã chép sang nơi lưu, thư mục tạm đã dọn',
          sorted(os.listdir(EXP)) == sorted(f['name'] for f in j['files']) and len(da_chep) == 3 and
          j['saved_to'] == ['(thử) Downloads'], os.listdir(EXP))
    check('xuất: bộ soát bộ ba sạch, đếm đúng', j['soat'] == [] and (j['so_cau'], j['so_vi_du']) == (11, 1) and
          j['muc_do'] == {'NB': 4, 'TH': 7, 'VD': 5, 'VDC': 1} and j['danh_so'] == 'giu', j['soat'])
    hs = os.path.join(EXP, f'{ten} - Bản HS.docx')
    gv = os.path.join(EXP, f'{ten} - Bản GV.docx')
    check('Bản HS: đúng số dòng kẻ đã đặt, không có lời giải; Bản GV: có lời giải, không dòng kẻ',
          len(kieu(hs, 'K_DONG_CHAM')) == j['dong_cham'] and not kieu(hs, 'K_LOI_GIAI') and
          kieu(gv, 'K_LOI_GIAI') and not kieu(gv, 'K_DONG_CHAM'))
    check('xuất: nhớ tuỳ chọn (không nhớ cách đánh số)',
          cai_dat == {'tl_muc_do': 'duyet', 'tl_bang_dap_an': '1', 'tl_logo_chim': '1', 'tl_ban': 'goc,hs,gv'}, cai_dat)

    for f in os.listdir(EXP):
        os.remove(os.path.join(EXP, f))
    da_chep.clear()
    jd2 = mau_thu.tai_lieu_mau().to_dict()
    cau_tn = jd2['sections'][2]['questions'][0]          # Câu 1 (trắc nghiệm, đang đặt riêng 0 dòng)
    cau_tn['answer_lines'] = 5
    jd2['answer_lines_default'] = {'essay': 2}
    jd2['sections'][-1]['questions'][-1]['answer_lines'] = None      # câu tự luận cuối: bỏ số đặt riêng
    rx = c.post('/api/export/tailieu', json={
        'document': jd2, 'tieu_de': 'Phiếu thử / số: 1', 'khoi': 'khong', 'danh_so': 'theo_phan',
        'muc_do': 'khong', 'bang_dap_an': False, 'logo_chim': False, 'ban': ['hs']})
    j = rx.get_json()
    check('xuất một bản: chỉ giao Bản HS, tên file bỏ ký tự cấm',
          rx.status_code == 200 and [f['name'] for f in j['files']] == ['Phiếu thử số 1 - Bản HS.docx'] and
          os.listdir(EXP) == ['Phiếu thử số 1 - Bản HS.docx'] and da_chep == ['Phiếu thử số 1 - Bản HS.docx'], j)
    hs2 = os.path.join(EXP, 'Phiếu thử số 1 - Bản HS.docx')
    F = doc_doan(hs2)
    cau = [x['chu'] for x in F['doan'] if x['kieu'] == K['K_CAU']]
    check('tuỳ chọn tới đúng bộ dàn trang: không in mức độ, đánh số theo phần, không ghi lớp, không logo chìm',
          cau[1].startswith('Câu 1. ') and cau[9].startswith('Câu 1. ') and j['khoi'] is None and
          not any(p_['logo_chim'] for p_ in F['phan']) and 'VẬT LÍ 1' not in F['phan'][0]['chu_dau'],
          (cau[1][:12], cau[9][:12], j['khoi'], F['phan'][0]['chu_dau']))
    dem = []
    for x in F['doan']:
        if x['kieu'] == K['K_CAU']:
            dem.append(0)
        elif x['kieu'] == K['K_DONG_CHAM'] and dem:
            dem[-1] += 1
    check('số dòng của câu (5) và mặc định của tài liệu (tự luận 2) tới đúng file', dem[1] == 5 and dem[-1] == 2, dem)
    check('xuất: lưu tuỳ chọn mới', cai_dat['tl_muc_do'] == 'khong' and cai_dat['tl_ban'] == 'hs' and
          cai_dat['tl_bang_dap_an'] == '0' and cai_dat['tl_logo_chim'] == '0')
    rp = c.post('/api/export/tailieu/preview', json={'document': jd})
    check('xem trước đọc lại tuỳ chọn đã lưu, cách đánh số vẫn về mặc định',
          rp.get_json()['tuy_chon'] == {'muc_do': 'khong', 'bang_dap_an': False, 'logo_chim': False,
                                        'danh_so': 'giu', 'ban': ['hs']}, rp.get_json()['tuy_chon'])
    rx = c.post('/api/export/tailieu', json={'document': {'title': 'Trống', 'sections': []}})
    check('xuất tài liệu trống → 400 có lời báo, không để lại thư mục tạm',
          rx.status_code == 400 and 'không có nội dung' in rx.get_json()['error'] and
          not [f for f in os.listdir(EXP) if f.startswith('_tl_')], rx.get_json())
    check('xuất: thiếu tài liệu → 400', c.post('/api/export/tailieu', json={}).status_code == 400)

    # — tách bản —
    goc = os.path.join(TMP, 'goc.docx')
    dung_tai_lieu(mau_thu.tai_lieu_mau(), goc)
    for f in os.listdir(EXP):
        os.remove(os.path.join(EXP, f))
    da_chep.clear()
    ten_vpt = 'Chủ đề 2 - Bản gốc_MathType_24_12_2026_h21_05_33.docx'
    with open(goc, 'rb') as fh:
        rt = c.post('/api/tailieu/tach-ban', data={'file': (fh, ten_vpt)}, content_type='multipart/form-data')
    j = rt.get_json()
    check('tách bản: 200, kết luận "kieu", tên ra bỏ đuôi VPT và " - Bản gốc"',
          rt.status_code == 200 and j['kiem']['cach'] == 'kieu' and j['kiem']['file'] == ten_vpt and
          [f['name'] for f in j['files']] == ['Chủ đề 2 - Bản HS.docx', 'Chủ đề 2 - Bản GV.docx'], j)
    check('tách bản: 2 file ở thư mục xuất + đã chép; bộ soát sạch; không lộ đường dẫn máy chủ',
          sorted(os.listdir(EXP)) == ['Chủ đề 2 - Bản GV.docx', 'Chủ đề 2 - Bản HS.docx'] and len(da_chep) == 2 and
          j['soat'] == [] and 'duong' not in j['kiem'] and os.listdir(UP) == [], (os.listdir(EXP), os.listdir(UP)))
    check('tách bản: Bản GV đã tô đáp án, Bản HS không còn lời giải',
          j['to_dap_an']['phuong_an'] >= 1 and j['to_dap_an']['y'] >= 4 and
          not kieu(os.path.join(EXP, 'Chủ đề 2 - Bản HS.docx'), 'K_LOI_GIAI') and
          kiem_ban_goc(goc)['cach'] == 'kieu')
    with open(goc, 'rb') as fh:
        rt = c.post('/api/tailieu/tach-ban', data={'file': (fh, 'goc.docx'), 'chi_kiem': '1'},
                    content_type='multipart/form-data')
    check('chỉ soi (chi_kiem): trả kết luận, không tạo file mới',
          rt.status_code == 200 and 'files' not in rt.get_json() and rt.get_json()['kiem']['cach'] == 'kieu' and
          len(os.listdir(EXP)) == 2)
    la = os.path.join(TMP, 'la.docx')
    dl = DocxDoc()
    dl.add_paragraph('Một file Word bất kỳ, không phải bản gốc tài liệu.')
    dl.save(la)
    with open(la, 'rb') as fh:
        rt = c.post('/api/tailieu/tach-ban', data={'file': (fh, 'la.docx')}, content_type='multipart/form-data')
    check('file Word lạ → 400, kết luận "mat", không cho ra bản sai',
          rt.status_code == 400 and rt.get_json()['kiem']['cach'] == 'mat' and len(os.listdir(EXP)) == 2, rt.get_json())
    rt = c.post('/api/tailieu/tach-ban', data={'file': (io.BytesIO(b'khong phai docx'), 'hong.docx')},
                content_type='multipart/form-data')
    check('file hỏng → 400, lời báo không lộ đường dẫn', rt.status_code == 400 and
          TMP not in rt.get_json()['error'] and 'uploads' not in rt.get_json()['error'], rt.get_json())
    rt = c.post('/api/tailieu/tach-ban', data={'file': (io.BytesIO(b'%PDF'), 'de.pdf')},
                content_type='multipart/form-data')
    check('không phải .docx → 400', rt.status_code == 400)
    check('không gửi file → 400', c.post('/api/tailieu/tach-ban', data={}).status_code == 400)
    check('thư mục tải lên tạm luôn được dọn', os.listdir(UP) == [], os.listdir(UP))

    rg = c.get('/api/tailieu/tai/' + 'Chủ đề 2 - Bản HS.docx')
    check('tải file: 200, đúng loại', rg.status_code == 200 and rg.data[:2] == b'PK' and
          'wordprocessingml' in rg.headers['Content-Type'])
    rg.close()
    check('tải file không có → 404', c.get('/api/tailieu/tai/khong-co.docx').status_code == 404)
    check('tải file: không ra khỏi thư mục xuất', c.get('/api/tailieu/tai/..%2F..%2Fapp.py').status_code == 404 and
          c.get('/api/tailieu/tai/../documents.db').status_code == 404)

    # ───────────────────────── Đ. ĐỔI FORM ─────────────────────────
    print('Đ. Đổi form trong app (bộ máy giả, không gọi Word)')
    import time
    import importlib
    DF = importlib.import_module('tai_lieu.doi_form')      # tai_lieu.doi_form là HÀM cùng tên với mô-đun
    import fitz
    goi_df, that = [], DF.doi_form

    def df_gia(nguon, thu_muc, ten=None, bao=None, **kw):
        goi_df.append(kw)
        bao('Word đang cắt trang')
        if kw.get('trang') == (99, 99):
            raise ValueError('file chỉ có 28 trang')
        duong = os.path.join(thu_muc, ten + '.pdf')
        with fitz.open() as f:
            f.new_page().insert_text((72, 90), 'Trang thu')
            f.save(duong)
        return {'pdf': duong, 'docx': None, 'khoi': kw['khoi'], 'so_trang_goc': 28, 'so_trang': 1, 'so_dong_ke': 216, 'loi': [], 'ghi_chu': [],
                'pham_vi': ['BÀI 16. LỰC', 'Câu 9'], 'can_xem': [(1, ['trống 40% cuối trang'])], 'da_bo': [('chữ rác không nhìn thấy', 'abc'), ('khối rỗng', '')], 'doc_san': {'ok': True, 'so_cau': 140, 'so_hinh': 47}}
    DF.doi_form = df_gia

    def doi(ten='Lớp 11 – Bài 16.docx', **form):
        r = c.post('/api/doi-form', data={'file': (io.BytesIO(b'PK'), ten), **form}, content_type='multipart/form-data')
        j = r.get_json()
        for _ in range(100):
            if 'id' not in j:
                return r.status_code, j
            v = c.get('/api/doi-form/' + j['id']).get_json()
            if v['xong']:
                return j['id'], v
            time.sleep(.05)
    try:
        vid, v = doi(trang=' 1 – 28 ', hinh='Minh họa 18 = 0,8; Câu 5=1')
        k = v.get('kq') or {}
        check('đổi form: đúng dải trang, khối nhận từ tên file, tỉ lệ hình', goi_df[-1] == {
            'trang': (1, 28), 'hinh': {'Minh họa 18': .8, 'Câu 5': 1.0}, 'luu_word': False, 'khoi': 11}, goi_df)
        check('trả số liệu, trang nên xem, ảnh; không lộ đường dẫn máy chủ', k.get('so_trang') == 1 and k['can_xem'][0][0] == 1 and k['anh']
              and k['da_bo'][0] == {'ly_do': 'chữ rác không nhìn thấy', 'n': 1, 'chu': ['abc']}
              and TMP not in json.dumps(v) and 'duong' not in json.dumps(v), v)
        check('trả dòng đầu, dòng cuối đã lấy để Thầy đối chiếu dải trang; giao diện có hiện', k.get('pham_vi') == ['BÀI 16. LỰC', 'Câu 9'] and
              'k.pham_vi' in open(os.path.join(APP, 'static', 'app.js'), encoding='utf-8').read(), k.get('pham_vi'))
        check('tải được PDF và ảnh, tên lạ thì 404', c.get(f'/api/doi-form/{vid}/pdf').data[:4] == b'%PDF'
              and c.get(f'/api/doi-form/{vid}/{k["anh"][0]}').status_code == 200 and c.get(f'/api/doi-form/{vid}/goc.docx').status_code == 404)
        _, v2 = doi()
        check('chạy lần nữa không đè file lần trước; file giao nằm ở thư mục thử, không lọt ra Tải về thật',
              len({k['files'][0]['name'], v2['kq']['files'][0]['name'], *os.listdir(GIAO)}) == 2 and v2['kq']['saved_to'] == [GIAO]
              and goi_df[-1]['trang'] is None, (v2, os.listdir(GIAO)))
        check('bộ máy báo lỗi → câu báo rõ, việc sau vẫn chạy', doi(trang='99')[1].get('loi') == 'file chỉ có 28 trang' and 'kq' in doi()[1])
        check('nhập sai: .doc, trang ngược, tỉ lệ hình lạ → 400', [doi(**x)[0] for x in (
            {'ten': 'a.doc'}, {'trang': '9-3'}, {'trang': 'abc'}, {'hinh': 'Câu 5=9'}, {'hinh': 'Câu 5'})] == [400] * 5)
        check('việc không còn → 404, có lời nhắc', c.get('/api/doi-form/khongco').status_code == 404)
    finally:
        DF.doi_form = that

    # ───────────────────────── E. GIAO DIỆN ─────────────────────────
    print('E. Giao diện: phần tử và hàm khớp nhau')
    html = io.open(os.path.join(APP, 'templates', 'index.html'), encoding='utf-8').read()
    js = io.open(os.path.join(APP, 'static', 'app.js'), encoding='utf-8').read()
    ids_html = set(re.findall(r'\bid="([^"]+)"', html))
    can = set(re.findall(r"\$\('((?:tl|tach|form)-[^']+)'\)", js))
    can |= {pre + k for pre in ('tl-d-', 'tl-m-') for k in ('mcq', 'tf', 'short', 'essay', 'vi_du')}
    can |= {'tl-ban-goc', 'tl-ban-hs', 'tl-ban-gv'}
    can = {i for i in can if not i.endswith('-')}
    thieu = sorted(can - ids_html)
    check(f'mọi phần tử app.js gọi tới ({len(can)}) đều có trong index.html', not thieu, thieu)
    ham_html = set(re.findall(r'on(?:click|change|drop)="(?:[^"]*?;)?\s*((?:tl|tach|form)[A-Za-z]+|openTL|openTach|openForm|doExportTL)\(', html))
    ham_js = set(re.findall(r'^(?:async )?function (\w+)\(', js, re.M))
    check(f'mọi hàm index.html gọi ({len(ham_html)}) đều có trong app.js', ham_html and ham_html <= ham_js,
          sorted(ham_html - ham_js))
    check('thẻ câu có ô số dòng + mức độ; đề đổi thì soát lại',
          'card.appendChild(buildMetaBar(q));' in js and re.search(r'function markUnsaved\(\) \{[^}]*tlSchedule\(\)', js)
          and 'tlReset();' in js)
    check('duyệt mức trên thẻ câu ghi kèm băm bản đề hiện tại (soát lại trước khi ghi)',
          re.search(r'async function tlSetLevels\(q, changes\) \{\s*await tlRefresh\(\);', js) and
          'q.levels[id] = { level: L, hash: info.lv.hash };' in js)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
    shutil.rmtree(GIAO, ignore_errors=True)

print(f'{ok} PASS, {fail} FAIL')
sys.exit(1 if fail else 0)
