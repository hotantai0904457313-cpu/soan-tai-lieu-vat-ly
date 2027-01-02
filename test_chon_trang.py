# -*- coding: utf-8 -*-
"""Kiểm phần chọn trang khi Nhập đề: dải trang Thầy gõ (core/importer.dai_trang, static/app.js importLoiTrang), cắt đúng trang PDF, Word đổi
sang PDF rồi cắt, gõ sai thì báo chứ không đọc cả tệp. AI và Word là bản giả."""
import io
import json
import os
import re
import subprocess
import sys
import tempfile

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
import fitz

dat = hong = 0


def ok(ten, dung, them=''):
    global dat, hong
    if dung:
        dat += 1
    else:
        hong += 1
        print('  HỎNG:', ten, them)


from core import importer

DUNG = {'5-12': '5-12', ' 5 - 12 ': '5-12', '5–12': '5-12', '5 đến 12': '5-12', '5 tới 12': '5-12', '1-3, 7': '1-3,7', '1-3; 7': '1-3,7', '7 1 2 3': '1-3,7', 'trang 5-12': '5-12', 'Trang 4': '4', '30': '30',
        '3,4,5': '3-5', '': '', '  ': '', '1-30': '', '1-10, 11-30': '', ',5,': '5'}
SAI = {'5-35': 'không có trang 35', '31': 'không có trang 31', '35-40': 'không có trang 35', '0': 'không có trang 0', '0-3': 'không có trang 0', '12-5': 'bị ngược', 'abc': 'Không hiểu', '5-': 'Không hiểu', '-5': 'Không hiểu',
       '1-3-5': 'Không hiểu', '1,x': 'Không hiểu', '5.12': 'Không hiểu'}
for s, kq in DUNG.items():
    try:
        r = importer.dai_trang(s, 30)
    except ValueError as e:
        r = 'LỖI ' + str(e)
    ok(f'dải "{s}"', r == kq, r)
for s, chu in SAI.items():
    try:
        r = 'nhận: ' + importer.dai_trang(s, 30)
    except ValueError as e:
        r = str(e)
    ok(f'dải sai "{s}" phải báo', chu in r and not r.startswith('nhận'), r)

# Hộp nhập đề phải xét y như máy chủ
js = io.open(os.path.join(APP, 'static', 'app.js'), encoding='utf-8').read()
ham = js[js.index('function importLoiTrang('):js.index('function importXetTrang(')]
r = subprocess.run(['node', '-e', ham + f'\nconsole.log(JSON.stringify({json.dumps(list(DUNG) + list(SAI))}.map(s => importLoiTrang(s, 30))))'], capture_output=True, text=True, encoding='utf-8')
ra = json.loads(r.stdout or '[]')
for s, l in zip(list(DUNG) + list(SAI), ra):
    ok(f'hộp nhập đề xét "{s}" giống máy chủ', bool(l) == (s in SAI), l)
ok('hộp nhập đề: đủ kết quả', len(ra) == len(DUNG) + len(SAI), r.stderr[:200])

with tempfile.TemporaryDirectory(prefix='kiem_chon_trang_', ignore_cleanup_errors=True) as TMP:
    def pdf(n):
        d = fitz.open()
        for i in range(n):
            d.new_page().insert_text((72, 72), f'TRANG SO {i + 1}')
        b = d.tobytes()
        d.close()
        return b
    import app as A
    from core.document_model import Document, Question, Section
    A.UPLOAD_DIR = os.path.join(TMP, 'uploads')
    os.makedirs(A.UPLOAD_DIR)
    A.get_settings = lambda: {'niner_router_key': 'x', 'gemini_api_key': 'k', 'claude_api_key': ''}
    A.check_internet = lambda: True
    doc_ = []

    def ai_gia(duong, *a, **k):
        if duong.endswith('.pdf'):
            with fitz.open(duong) as d:
                doc_.append([int(re.search(r'SO (\d+)', p.get_text())[1]) for p in d])
        else:
            doc_.append('word')
        return Document(title='AI', sections=[Section(type='tu_luan', label='', questions=[Question(number=1, text='AI đọc ra câu này.')])])
    for ten in ('import_with_vision_9router', 'import_with_vision', 'import_file'):
        setattr(importer, ten, ai_gia)
    importer.import_docx_pandoc = lambda d, k: (ai_gia(d), '')
    importer.find_pandoc = lambda: 'pandoc'
    A._docx_to_pdf_for_display = lambda *a: None
    import importlib
    X = importlib.import_module('tai_lieu.xuat_pdf')         # tai_lieu xuất ra hàm cùng tên với mô-đun
    goi = []

    def word_gia(vao, ra, *a):
        goi.append(vao)
        if io.open(vao, 'rb').read() != b'WORD':
            return {'ok': False, 'loi': 'Word báo lỗi.', 'so_trang': None}
        io.open(ra, 'wb').write(pdf(8))
        return {'ok': True, 'loi': '', 'so_trang': 8}
    X.xuat_pdf = word_gia
    c = A.app.test_client()

    def nhap(nd, ten, **them):
        doc_.clear(), goi.clear()
        r = c.post('/api/import', data={'file': (io.BytesIO(nd), ten), **them})
        con = [x for x in os.listdir(A.UPLOAD_DIR) if x.endswith(('.pdf', '.docx', '.doc'))]
        ok(f'{ten} {them}: không để lại tệp tạm', not con, con)
        return r.status_code, r.get_json()

    r = c.post('/api/import/so-trang', data={'file': (io.BytesIO(pdf(12)), 'a.pdf')})
    ok('đếm trang PDF', r.get_json() == {'so_trang': 12}, r.get_json())
    r = c.post('/api/import/so-trang', data={'file': (io.BytesIO(b'khong phai'), 'a.pdf')})
    ok('tệp hỏng: báo, không văng', r.status_code == 400 and 'hỏng' in r.get_json()['error'], r.status_code)
    for dai, trang in (('3-5', [3, 4, 5]), ('2, 9', [2, 9]), ('5 đến 6', [5, 6]), ('', list(range(1, 13))), ('1-12', list(range(1, 13)))):
        m, k = nhap(pdf(12), 'de.pdf', page_range=dai)
        ok(f'PDF chọn "{dai}": đọc đúng trang', m == 200 and doc_ == [trang], (m, doc_, k.get('error')))
    with fitz.open(os.path.join(A.UPLOAD_DIR, 'originals', nhap(pdf(12), 'de.pdf', page_range='3-5')[1]['original_file'])) as g:
        ok('khung File gốc chỉ hiện trang đã chọn', len(g) == 3)
    for dai in ('10-20', 'x', '5-2'):
        m, k = nhap(pdf(12), 'de.pdf', page_range=dai)
        ok(f'PDF chọn sai "{dai}": báo, không đọc cả tệp', m == 400 and k.get('error') and not doc_, (m, k, doc_))
    m, k = nhap(b'WORD', 'de.docx')
    ok('Word không chọn trang: đi đường cũ, không mở Word', m == 200 and doc_ == ['word'] and not goi, (doc_, goi))
    m, k = nhap(b'WORD', 'de.docx', page_range='2-4')
    ok('Word chọn trang: đổi PDF rồi đọc đúng trang', m == 200 and doc_ == [[2, 3, 4]] and len(goi) == 1 and k['original_ext'] == 'pdf', (m, doc_, k.get('error')))
    m, k = nhap(b'WORD', 'de.docx', page_range='7-9')
    ok('Word chọn quá số trang: báo số trang thật', m == 400 and 'Tệp có 8 trang' in k['error'] and not doc_, k)
    m, k = nhap(b'HONG', 'de.docx', page_range='1')
    ok('Word không đổi được: báo cách làm', m == 400 and 'PDF rồi nhập lại' in k['error'] and not doc_, k)
    m, k = nhap(b'WORD', 'de.doc', page_range='1')
    ok('.doc đời cũ: báo cách làm', m == 400 and '.docx' in k['error'] and not doc_, k)

print(f'ĐẠT {dat}, HỎNG {hong}')
sys.exit(1 if hong else 0)
