# -*- coding: utf-8 -*-
"""Skill de-tuong-tu: đóng gói rồi chạy ở một thư mục KHÔNG có app, "Claude" trả lời phiếu là AI giả của test_bien_the.py. Không gọi mạng.

    python test_skill_tuong_tu.py
"""
import copy
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import zipfile

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
import config
TMP = tempfile.mkdtemp(prefix='test_skill_tt_')
config.DB_PATH = os.path.join(TMP, 'thu.db')
config.UPLOAD_DIR = TMP

from core import azota_export as AZ, boi_canh as BC, db, de_tuong_tu as DT, dinh_tinh as L, page_gate as PG, rut_khuon as R, tuong_tu as T  # noqa: F401
from core.document_model import Document, Image, Question, Section  # noqa: F401
import dong_goi_skill as DG
db.DB_PATH = config.DB_PATH
db.init_db()
ok = fail = 0


def check(ten, dk, them=''):
    global ok, fail
    ok, fail = ok + bool(dk), fail + (not dk)
    print(('  đạt  ' if dk else '  HỎNG ') + ten + ('' if dk else f'  → {str(them)[-1500:]}'))


s = open(os.path.join(APP, 'test_bien_the.py'), encoding='utf-8').read()
lat = lambda a, b: s[s.index(a):s.index(b)]  # noqa: E731
exec(compile('\n'.join([lat('# ── bảng sự thật và AI giả', "print('A. Câu nào"), lat('V1, V2, V3 =', "may = MayBC(ai_bc(V1['json'], DOI1))"),
                        lat('class MayDe(MayBC)', 'for f in os.listdir(TMP)'), lat('q_ = lambda', 'x0, x1 = DT.xem')]), 'mẫu của test_bien_the.py', 'exec'), globals())

XA, RA = os.path.join(TMP, 'xa'), os.path.join(TMP, 'zip')
os.makedirs(XA)
zips = DG.dong_goi(RA)
for z in zips.values():
    with zipfile.ZipFile(z) as f:
        f.extractall(XA)
VIEC = os.path.join(XA, 'viec')
SCR = os.path.join(XA, 'de-tuong-tu', 'scripts')


def chay(script, *a):
    env = {**os.environ, 'HOME': XA, 'USERPROFILE': XA, 'PYTHONIOENCODING': 'utf-8', 'VATLY_APP': '', 'TL_BO_MAY': '', 'TL_CONG_CU': '', 'PYTHONPATH': ''}
    r = subprocess.run([sys.executable, '-W', 'ignore', script, *a], cwd=XA, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, r.stdout + r.stderr


def tra_loi(may):
    """Trả lời mọi phiếu đang chờ, chỉ bằng chữ đọc được trong phiếu. → tên các phiếu."""
    ds = sorted(glob.glob(os.path.join(VIEC, 'hoi', '*.md')))
    for d in ds:
        ten, chu = os.path.basename(d)[:-3], open(d, encoding='utf-8').read()
        dan, nd = chu.split('## Lời dặn\n\n', 1)[1].split('\n\n## Nội dung\n\n', 1)
        ra = may.call((dan, nd.split('\n\n## Khuôn JSON phải trả')[0], {}, '', {'viet': 'khuon', 'soi': 'soi', 'giai': 'kiem'}[ten.split('-')[0]]))
        with open(os.path.join(VIEC, 'tra-loi', ten + '.json'), 'w', encoding='utf-8') as f:
            f.write(ra)
    return [os.path.basename(d).split('-')[0] for d in ds]


print('Skill de-tuong-tu ở nơi không có app')
goc = os.path.join(XA, 'de-goc.json')
json.dump({'tieu_de': 'Khúc xạ và lò xo', 'khoi': 11, 'phan': [
    {'loai': 'trac_nghiem', 'nhan': 'PHẦN I', 'cau': [
        {'so': 1, 'de': G_TN[0], 'phuong_an': [x[3:] for x in G_TN[1]], 'dap_an': 'A', 'loi_giai': 'Chọn A.'},
        {'so': 2, 'de': Q1.text, 'phuong_an': [x[3:] for x in Q1.options], 'dap_an': 'A', 'loi_giai': 'Chọn A.'}]},
    {'loai': 'dung_sai', 'nhan': 'PHẦN II', 'cau': [{'so': 1, 'de': G_DS[0], 'y': [x[3:] for x in G_DS[1]], 'dap_an': 'ĐSĐS', 'loi_giai': 'a) Đúng. b) Sai. c) Đúng. d) Sai.'}]},
    {'loai': 'tu_luan', 'nhan': 'PHẦN III', 'cau': [{'so': 1, 'de': 'Nêu định luật khúc xạ ánh sáng.', 'loi_giai': 'Theo SGK.'}]}]}, open(goc, 'w', encoding='utf-8'), ensure_ascii=False)
lenh = (os.path.join(SCR, 'tt_chay.py'), goc, '-o', VIEC)
ma, ra = chay(*lenh)
check('mặc định: chỉ câu có số cần viết khuôn, ghi một phiếu rồi dừng', ma == 3 and 'CÒN 1 PHIẾU' in ra and ra.count('giữ') >= 3, ra)
may = MayDe(viet_de)
viec = []
ma, ra = chay(*lenh, '--ly-thuyet', '--boi-canh')
check('thêm câu lí thuyết: ba phiếu viết', ma == 3 and 'CÒN 3 PHIẾU' in ra, ra)
for _ in range(8):
    if ma != 3:
        break
    viec.append(tra_loi(may))
    ma, ra = chay(*lenh, '--ly-thuyet', '--boi-canh')
check('trả lời từng đợt phiếu tới khi xong: viết khuôn, soi mệnh đề và viết lại lời văn, rồi giải lại', ma == 0 and viec == [['viet'] * 3, ['soi', 'soi', 'viet'], ['giai']], (viec, ra))
check('ba câu đổi, giải lại khớp, câu tự luận giữ nguyên có lí do', ra.count('giải lại khớp') == 3 and '3.1' in ra and 'giữ câu gốc' in ra, ra)
ss = open(os.path.join(VIEC, 'so-sanh-2.md'), encoding='utf-8').read()
check('so-sanh-2.md: đủ câu gốc kèm phương án và đáp án gốc, câu mới, bối cảnh, nhãn AI soạn, không lọt kí hiệu tô màu', ss.count('**Câu mới**') == 3 and 'dây cao su' in ss and 'AI soạn, Thầy đọc kĩ' in ss and 'htmlClass' not in ss and '⟦' not in ss and ss.count('khớp.') == 3 and G_TN[1][3] in ss and 'Đáp án câu gốc: ĐSĐS' in ss, ss[:900])
check('chưa bảo lập thì chưa lập đề', not os.path.exists(os.path.join(VIEC, 'de-2.json')))
kho = {f: open(f, 'rb').read() for f in glob.glob(os.path.join(VIEC, 'tra-loi', '*'))}
ma, ra1 = chay(*lenh, '--ly-thuyet', '--boi-canh')
check('chạy lại: không phiếu nào mới, kết quả y hệt', ma == 0 and ra1 == ra and kho == {f: open(f, 'rb').read() for f in glob.glob(os.path.join(VIEC, 'tra-loi', '*'))}, ra1)
ma, ra = chay(*lenh, '--ly-thuyet', '--boi-canh', '--khac', '1.2', '--giu', '2.1')
check('--khac lấy bộ số khác nên có phiếu giải lại mới; --giu giữ câu gốc', ma == 3 and tra_loi(may) == ['giai'] and 'Thầy chọn giữ' in ra, ra)
ma, ra = chay(*lenh, '--ly-thuyet', '--boi-canh', '--khac', '1.2', '--giu', '2.1', '--lap')
moi = json.load(open(os.path.join(VIEC, 'de-2.json'), encoding='utf-8')) if ma == 0 else {'title': '', 'sections': []}
qs = [q for x in moi['sections'] for q in x['questions']]
check('--lap: "– Đề 2", hai câu đổi, hai câu giữ nguyên', ma == 0 and moi['title'] == 'Khúc xạ và lò xo – Đề 2' and [bool(q['nguon_goc'].get('bam')) for q in qs] == [True, True, False, False], ra)
ma, ra = chay(os.path.join(XA, DG.CONG_CU, 'scripts', 'tl_dung.py'), os.path.join(VIEC, 'de-2.json'), '-o', os.path.join(XA, 'giao'), '--hinh', os.path.join(VIEC, 'images'), '--bo-may', 'goi')
check('dựng Word từ đề mới bằng skill công cụ: ba bản, bộ soát sạch', ma == 0 and 'SẠCH' in ra and len(glob.glob(os.path.join(XA, 'giao', '*.docx'))) == 3, ra)
bo_khac = re.search(r'1\.2 .*?bộ (0\.\d+)', ra1).group(1)
ma, ra = chay(*lenh, '--ly-thuyet', '--boi-canh', '--de', '3')
viec = tra_loi(may) if ma == 3 else []
ma, ra = chay(*lenh, '--ly-thuyet', '--boi-canh', '--de', '3', '--lap')
check('Đề 3 cùng thư mục việc: không viết khuôn lại, không đưa lại bộ số Thầy đã chê, không đè tệp của Đề 2', ma == 0 and set(viec) <= {'giai'} and re.search(r'1\.2 .*?bộ (0\.\d+)', ra).group(1) != bo_khac and os.path.exists(os.path.join(VIEC, 'de-3.json'))
      and json.load(open(os.path.join(VIEC, 'de-2.json'), encoding='utf-8'))['title'].endswith('Đề 2'), (viec, bo_khac, ra))
# nhiều mã đề, từ bản đóng gói
from docx import Document as _Docx  # noqa: E402
from openpyxl import load_workbook  # noqa: E402
MD_ = os.path.join(SCR, 'tt_ma_de.py')


def DT_CHE(bam, hat):
    """Câu mang bộ số đã chê, dựng từ kho ở thư mục việc."""
    cu, db.DB_PATH = db.DB_PATH, os.path.join(VIEC, 'khuon.db')
    try:
        return R.lay_cau(bam, hat)
    finally:
        db.DB_PATH = cu


chu_docx = lambda d: '\n'.join([p.text for p in _Docx(d).paragraphs] + [p.text for s_ in _Docx(d).sections for p in s_.header.paragraphs] + [c.text for s_ in _Docx(d).sections for t_ in s_.header.tables for r_ in t_.rows for c in r_.cells])  # noqa: E731
ma, ra = chay(MD_, os.path.join(VIEC, 'de-2.json'), '-o', os.path.join(XA, 'ma-de'), '--ma', '101,102,103', '--gv', 'Tên Thử', '--dap-an')
ds = sorted(os.listdir(os.path.join(XA, 'ma-de'))) if ma == 0 else []
t1 = chu_docx(os.path.join(XA, 'ma-de', next(f for f in ds if '101' in f and 'đáp án' not in f))) if ds else ''
check('chia ba mã: mỗi mã hai file Word, một bảng đáp án; mã đề và tên giáo viên in trong file', ma == 0 and sum(f.endswith('.docx') for f in ds) == 6 and 'Bảng đáp án.xlsx' in ds and 'Mã đề: 101' in t1 and 'Tên Thử' in t1, (ra, ds, t1[:300]))
ma, ra = chay(MD_, goc, '-o', os.path.join(XA, 'ma-de-so'), '--ma', '1,2', '--doi-so', '--viec', VIEC)
ds = os.listdir(os.path.join(XA, 'ma-de-so')) if ma == 0 else []
t1, t2 = (chu_docx(os.path.join(XA, 'ma-de-so', next(f for f in ds if f.startswith(f'Mã {x}')))) for x in '12') if ds else ('', '')
ma, ra2 = chay(MD_, goc, '-o', os.path.join(XA, 'ma-de-so4'), '--ma', '1,2,3,4,5', '--doi-so', '--viec', VIEC)
bo_ = json.load(open(os.path.join(VIEC, 'da-bo.json'), encoding='utf-8'))
ds4 = json.load(open(os.path.join(VIEC, 'de-3.json'), encoding='utf-8')) and [chu_docx(os.path.join(XA, 'ma-de-so4', f)) for f in os.listdir(os.path.join(XA, 'ma-de-so4')) if f.endswith('.docx')]
k_che = [(re.search(r'độ cứng (\d+) N/m', c['text']).group(1), re.search(r'khối lượng (\d+) g', c['text']).group(1)) for b_, h_ in bo_.items() for x_ in h_ for c in [DT_CHE(b_, x_)] if c]
check('thiếu bộ số thì chỉ đúng lệnh phải chạy thêm', 'chưa đủ bộ số' not in ra2 or '--lap' in ra2 and not re.search(r'--de [23] --lap', ra2), ra2)
check('bộ số Thầy đã chê không có ở mã nào', ma == 0 and k_che and not any(f'{k_} N/m' in t_ and f'khối lượng {m_} g' in t_ for k_, m_ in k_che for t_ in ds4), (ra2, k_che))
check('mỗi mã một bộ số: mã đầu số đề gốc, mã sau lấy bộ đã giải lại khớp dù chỉ mới giải với lời văn đổi bối cảnh, có nói ra', ma == 0 and '100 N/m' in t1 and '100 N/m' not in t2 and 'đã đổi bối cảnh' in ra, (ra, t2[:500]))
ma, ra = chay(MD_, goc, '-o', os.path.join(XA, 'x'), '--ma', '1,1')
check('mã trùng: báo một câu, không in vết lỗi', ma not in (0, 3) and 'Traceback' not in ra and 'trùng' in ra, ra)
ma, ra = chay(*lenh, '--khac', '9.9')
check('mã câu không có: báo rõ, kèm các mã đang có', ma not in (0, 3) and 'Không có câu mã 9.9' in ra and '1.1' in ra, ra)
# câu ghép đi trọn đường
G_ = os.path.join(XA, 'de-ghep.json')
json.dump({'tieu_de': 'Hãm phanh', 'khoi': 10, 'phan': [{'loai': 'trac_nghiem', 'nhan': 'PHẦN I', 'cau': [
    {'so': 1, 'nhom': 'a', 'du_lieu_chung': 'Dùng dữ liệu sau cho Câu 1 và Câu 2: ' + R._VD4['de'].split('[CÂU 1]')[0].replace('[DỮ LIỆU CHUNG]\n', '').strip(), 'de': 'Gia tốc của ô tô có độ lớn là',
     'phuong_an': ['4 m/s².', '8 m/s².', '2 m/s².', '0,2 m/s².'], 'dap_an': 'A', 'loi_giai': 'Chọn A.'},
    {'so': 2, 'nhom': 'a', 'de': 'Vectơ gia tốc của ô tô', 'phuong_an': ['cùng chiều chuyển động.', 'ngược chiều chuyển động.', 'bằng không.', 'vuông góc với vận tốc.'], 'dap_an': 'B', 'loi_giai': 'Chọn B.'}]}]}, open(G_, 'w', encoding='utf-8'), ensure_ascii=False)
VN = os.path.join(XA, 'viec-ghep')
phieu_ = lambda dau: next(p_ for p_ in glob.glob(os.path.join(VN, 'hoi', dau + '-*.md')))  # noqa: E731
tra_ = lambda p_, x_: json.dump(x_, open(os.path.join(VN, 'tra-loi', os.path.basename(p_)[:-3] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)  # noqa: E731
chay(lenh[0], G_, '-o', VN)
v_ = json.loads(json.dumps(R._VD4['json']))
v_['cau'], v_['suy_ra'] = [v_['cau'][0], v_['cau'][2]], v_['suy_ra'][:1]
tra_(phieu_('viet'), v_)
chay(lenh[0], G_, '-o', VN)
m_ = open(phieu_('giai'), encoding='utf-8').read().split('[CÂU 1]')[1]
a_ = (float(re.search(r'tốc độ (\d+) km/h', m_).group(1)) / 3.6) ** 2 / 2 / float(re.search(r'thêm ([\d,]+) m', m_).group(1).replace(',', '.'))
pa_ = {x: float(y.replace(',', '.')) for x, y in re.findall(r'([A-D])\. ([\d,]+) m/s²', m_)}
tra_(phieu_('giai'), {'cau': [{'so': 1, 'giai': '', 'o': [{'bt': '', 'gt': f'{a_:.5g}'}], 'chon': min(pa_, key=lambda x: abs(pa_[x] - a_)), 'nghi_van': ''}, {'so': 2, 'giai': '', 'o': [], 'chon': 'B', 'nghi_van': ''}]})
ma, ra = chay(lenh[0], G_, '-o', VN, '--lap')
ss = open(os.path.join(VN, 'so-sanh-2.md'), encoding='utf-8').read() if ma == 0 else ''
d2 = json.load(open(os.path.join(VN, 'de-2.json'), encoding='utf-8')) if ma == 0 else {'sections': [{'questions': []}]}
check('câu ghép: có bản so sánh đủ dữ liệu chung và từng câu, lập được Đề 2 còn ghép nhóm', ma == 0 and ss.count('Vectơ gia tốc của ô tô') == 2 and '72 km/h' in ss and 'Đáp án câu gốc: A; B' in ss
      and [bool(q['group_id']) for s_ in d2['sections'] for q in s_['questions']] == [True, True] and '72 km/h' not in d2['sections'][0]['questions'][0]['shared_context'], (ma, ra, ss[:600]))
# khuôn lần đầu chưa đạt: phiếu sửa phải được đọc
V2_ = os.path.join(XA, 'viec-sua')
ma, ra = chay(lenh[0], goc, '-o', V2_)
p = glob.glob(os.path.join(V2_, 'hoi', 'viet-*.md'))[0]
hong = {**V1['json'], 'loi_giai': V1['json']['loi_giai'].replace('\n', r'\nb ', 1)}
json.dump(hong, open(os.path.join(V2_, 'tra-loi', os.path.basename(p)[:-3] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
ma, ra = chay(lenh[0], goc, '-o', V2_)
p2 = [x for x in glob.glob(os.path.join(V2_, 'hoi', 'viet-*.md')) if x != p]
check('khuôn đầu có lỗi: ra phiếu sửa ghi máy thấy lỗi gì', ma == 3 and p2 and 'MÁY THỬ THẤY LỖI' in open(p2[0], encoding='utf-8').read(), ra)
json.dump(V1['json'], open(os.path.join(V2_, 'tra-loi', os.path.basename(p2[0])[:-3] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
ma, ra = chay(lenh[0], goc, '-o', V2_)
check('trả lời phiếu sửa: khuôn được nhận, đi tiếp tới lượt giải lại', ma == 3 and 'hoi/giai-' in ra and 'hỏng' not in ra, ra)
open(goc, 'w', encoding='utf-8').write('{"tieu_de": "x", "phan": [')
ma, ra = chay(*lenh)
check('đề gốc JSON hỏng: báo dòng, không in vết lỗi Python', ma not in (0, 3) and 'JSON hỏng' in ra and 'Traceback' not in ra, ra)

shutil.rmtree(TMP, ignore_errors=True)
print(f'\n{ok}/{ok + fail} đạt')
sys.stdout.flush()
os._exit(1 if fail else 0)
