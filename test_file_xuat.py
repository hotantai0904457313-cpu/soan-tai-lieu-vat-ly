# -*- coding: utf-8 -*-
"""Bộ test offline: mỗi lần Xuất PDF / Word / Azota / Bảng đáp án ra ĐÚNG MỘT file, không đè file có sẵn.

Không gọi AI, không đụng Downloads / cài đặt thật (thư mục + cài đặt của app được thay bằng bản tạm).

    python test_file_xuat.py
"""
import io
import os
import re
import shutil
import sys
import tempfile
from urllib.parse import unquote

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)

ok = fail = 0


def check(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print('  PASS', name)
    else:
        fail += 1
        print('  FAIL', name, extra)


TMP = tempfile.mkdtemp(prefix='test_file_xuat_')
try:
    import app as A
    from core.document_model import Document, Section, Question

    LUU, OD, EXP = (os.path.join(TMP, x) for x in ('Tải về', 'OneDrive', 'exports'))
    for d in (LUU, OD, EXP):
        os.makedirs(d)
    cai_dat = {'save_dir': LUU, 'onedrive_dir': '', 'gdrive_dir': ''}
    A.EXPORT_DIR = EXP
    A.get_settings = lambda: dict(cai_dat)
    A.update_settings = lambda d: None
    c = A.app.test_client()
    doc = Document(title='Đề thử lưu file', grade=10, sections=[Section(
        type='trac_nghiem_lua_chon', label='PHẦN I', questions=[Question(
            number=1, text='Đơn vị của lực là', options=['A. N.', 'B. J.', 'C. W.', 'D. Pa.'],
            correct_answer='A', ai_solution='Chọn A.')])]).to_dict()
    KIEU = {'pdf': 'Đề thử lưu file_DapAn.pdf', 'word': 'Đề thử lưu file_DapAn.docx',
            'azota': 'Đề thử lưu file_Azota.docx', 'answer_table': 'BangDapAn_Đề thử lưu file.xlsx'}

    def xuat(k):
        r = c.post('/api/export/' + k, json={'document': doc, 'show_solutions': True, 'with_solutions': True})
        return r, unquote(r.headers.get('X-Saved-Name', '')), unquote(r.headers.get('X-Saved-Dirs', ''))

    print('A. Bốn kiểu xuất')
    for k, ten in KIEU.items():
        truoc = set(os.listdir(LUU))
        r, name, dirs = xuat(k)
        moi = set(os.listdir(LUU)) - truoc
        check(f'{k}: đúng một file mới, tên báo về khớp', r.status_code == 200 and moi == {ten} and name == ten,
              (r.status_code, moi, name))
        check(f'{k}: thư mục có dấu tiếng Việt báo về đúng, file lưu giống file trả về',
              dirs == LUU and open(os.path.join(LUU, ten), 'rb').read() == r.data, dirs)

    print('B. Không đè file có sẵn')
    p = os.path.join(LUU, KIEU['word'])
    with open(p, 'wb') as f:
        f.write(b'Thay da chay AIOMT va sua tay')
    _, n1, _ = xuat('word')
    _, n2, _ = xuat('word')
    check('xuất lại: thêm (1), (2); file Thầy đã sửa còn nguyên',
          (n1, n2) == ('Đề thử lưu file_DapAn (1).docx', 'Đề thử lưu file_DapAn (2).docx')
          and open(p, 'rb').read() == b'Thay da chay AIOMT va sua tay', (n1, n2))

    print('C. Chép không được → để trình duyệt tải')
    cai_dat['save_dir'] = ''
    nha = os.path.expanduser
    os.path.expanduser = lambda x: os.path.join(TMP, 'khong-co') if x == '~' else nha(x)
    try:
        r, name, dirs = xuat('pdf')
        check('không có thư mục lưu: vẫn trả file, không báo tên đã lưu',
              r.status_code == 200 and r.data[:4] == b'%PDF' and 'X-Saved-Name' not in r.headers and not dirs)
        cai_dat['onedrive_dir'] = OD
        r, name, dirs = xuat('pdf')
        check('chỉ chép được vào OneDrive: vẫn để trình duyệt tải',
              'X-Saved-Name' not in r.headers and dirs == OD and os.listdir(OD) == [KIEU['pdf']], (dirs, name))
    finally:
        os.path.expanduser = nha
    cai_dat['save_dir'] = LUU
    r, name, dirs = xuat('azota')
    check('có cả OneDrive: mỗi nơi một file', dirs.split('|') == [LUU, OD] and KIEU['azota'] in os.listdir(OD), dirs)

    print('D. Giao diện')
    js = io.open(os.path.join(APP, 'static', 'app.js'), encoding='utf-8').read()
    than = js[js.index('async function nhanFileXuat'):]
    than = than[:than.index('\n}\n')]
    check('đã có X-Saved-Name thì thoát trước khi tải', than.index("X-Saved-Name") < than.index('return `') < than.index('createObjectURL'))
    check('ba hàm xuất đều nhận file qua nhanFileXuat', len(re.findall(r'await nhanFileXuat\(r,', js)) == 3)
finally:
    shutil.rmtree(TMP, ignore_errors=True)

print(f'{ok} PASS, {fail} FAIL')
sys.exit(1 if fail else 0)
