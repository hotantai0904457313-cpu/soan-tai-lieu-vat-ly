# -*- coding: utf-8 -*-
"""Clip giải bài (Giai đoạn 4, bước 2): kho clip, mã theo bài trong sách, nhận câu trùng, viết kịch bản, Thầy sửa và duyệt, dựng video cả lô.
Không gọi AI, không mạng, không đụng kho thật (D:\\VideoStudio\\clip_bai_tap) hay dữ liệu của app.

    python test_clip_bai.py

Phần G chạy công cụ thật của VideoStudio với AI giả (viet_gia.py), giọng giả và bộ dựng hình giả (dung_gia.py, không bao giờ tắt máy thật), đều ở
test_data/clip_bai/; máy không có VideoStudio thì bỏ qua và nói rõ."""
import copy
import dataclasses
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

PHAN = sys.argv[1] if len(sys.argv) > 1 else ''
if not PHAN:                                         # phần G chạy công cụ thật nên lâu: chia bốn phần chạy cùng lúc, mỗi phần một kho riêng (3, 4: dựng video)
    ds = [subprocess.Popen([sys.executable, '-X', 'utf8', os.path.abspath(__file__), x], stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for x in '1234']
    ra = [p.communicate()[0].decode('utf-8', 'replace').replace('\r', '') for p in ds]
    print('\n'.join(x.rsplit('\n', 2)[0] for x in ra))
    so = [re.search(r'(\d+) đạt, (\d+) trượt\s*$', x) for x in ra]
    print(f"\n{sum(int(m[1]) for m in so if m)} đạt, {sum(int(m[2]) for m in so if m)} trượt" + ('' if all(so) else ' · Error: một phần bị vỡ giữa chừng'))
    sys.exit(max(p.returncode for p in ds))

import config
TMP = tempfile.mkdtemp(prefix='test_clip_bai_')
config.DB_PATH = os.path.join(TMP, 'thu.db')
config.UPLOAD_DIR = TMP
config.EXPORT_DIR = os.path.join(TMP, 'exports')
config.KHO_CLIP = os.path.join(TMP, 'kho')
os.environ['KHO_CLIP'] = config.KHO_CLIP

from PIL import Image as PImage, ImageDraw

from core import bai_sgk as B, db, exporter, kho_clip as K
from core.document_model import Document, Image, Question, Section
db.DB_PATH = config.DB_PATH
db.init_db()
exporter.IMG_DIR = os.path.join(TMP, 'images')
os.makedirs(exporter.IMG_DIR, exist_ok=True)

ok = fail = 0
TINH = PHAN == '1'                                   # phần 2, 3, 4 chỉ tính mục G của mình, các mục khác chỉ để dựng kho


def check(ten, dk, them=''):
    global ok, fail
    if not TINH:
        return
    if dk:
        ok += 1
    else:
        fail += 1
        print('  TRƯỢT', ten, '|', str(them)[:600])


def nem(ham, *a, **k):
    """Lời báo lỗi (ValueError) của một lời gọi; không lỗi → ''."""
    try:
        ham(*a, **k)
        return ''
    except ValueError as e:
        return str(e)


def hinh(ten, ve):
    im = PImage.new('RGB', (400, 260), 'white')
    ve(ImageDraw.Draw(im))
    im.save(os.path.join(exporter.IMG_DIR, ten))
    return Image(filename=ten)


print('A. Bài trong sách')
check('đủ 34, 26, 25 bài, số liền nhau từ 1', [len(B.BAI[x]) for x in (10, 11, 12)] == [34, 26, 25] and all([b['so'] for b in ds] == list(range(1, len(ds) + 1)) for ds in B.BAI.values()))
check('nhãn in trên góc video: có đủ, không quá 20 kí tự (dài hơn đè lên tiêu đề cảnh)', all(b['nhan'] and len(b['nhan']) <= 20 and ';' not in b['nhan'] for ds in B.BAI.values() for b in ds),
      [b['nhan'] for ds in B.BAI.values() for b in ds if len(b['nhan']) > 20])
check('mã bài: đúng dạng, bài không có trong sách bị từ chối', B.tach_ma_bai('L10-B18') == (10, 18) and B.tach_ma_bai('L11-B00') == (11, 0) and not any(map(B.tach_ma_bai, ('L11-B27', 'L12-B26', 'L9-B01', 'L10-B1', '', None, 'L10-B18x'))))
check('danh sách cho ô chọn: 3 lớp, chuyên đề đứng cuối', [len(x['bai']) for x in B.danh_sach()] == [35, 27, 26] and all(x['bai'][-1]['so'] == 0 for x in B.danh_sach()))
DOAN = [('Một xe chuyển động thẳng nhanh dần đều từ trạng thái nghỉ, sau 5 s đạt 10 m/s. Tính gia tốc.', 10, 'L10-B09'), ('Một vật được thả rơi tự do từ độ cao 20 m.', 10, 'L10-B10'),
        ('Một quả bóng được ném ngang từ độ cao h. Tính tầm xa.', 10, 'L10-B12'), ('Hệ số ma sát trượt giữa vật và sàn là 0,2. Tính lực ma sát.', 10, 'L10-B18'),
        ('Hai xe va chạm mềm. Áp dụng định luật bảo toàn động lượng.', 10, 'L10-B29'), ('Một động cơ có công suất 2 kW.', 10, 'L10-B24'),
        ('Tính lực hướng tâm tác dụng lên vệ tinh.', 10, 'L10-B32'), ('Lò xo có độ cứng 100 N/m, độ dãn 2 cm. Tính lực đàn hồi.', 10, 'L10-B33'),
        ('Trong thí nghiệm Young về giao thoa ánh sáng, khoảng vân là 1 mm.', 11, 'L11-B12'), ('Trên dây có sóng dừng với 3 bụng sóng.', 11, 'L11-B13'),
        ('Tính cường độ điện trường do điện tích điểm gây ra.', 11, 'L11-B17'), ('Nguồn điện có suất điện động 6 V và điện trở trong 1 Ω.', 11, 'L11-B24'),
        ('Hai tụ điện ghép nối tiếp, tính điện dung của bộ tụ.', 11, 'L11-B21'), ('Hiện tượng cộng hưởng cơ xảy ra khi nào? Dao động cưỡng bức.', 11, 'L11-B06'),
        ('Tính nhiệt lượng cần để làm nóng chảy hoàn toàn nước đá, biết nhiệt nóng chảy riêng.', 12, 'L12-B05'), ('Một khối khí biến đổi đẳng nhiệt theo định luật Boyle.', 12, 'L12-B09'),
        ('Chất phóng xạ có chu kì bán rã 8 ngày.', 12, 'L12-B23'), ('Từ thông qua khung dây biến thiên, tính suất điện động cảm ứng.', 12, 'L12-B16'),
        ('Tính năng lượng liên kết riêng và độ hụt khối của hạt nhân.', 12, 'L12-B22'), ('Độ lớn lực từ tác dụng lên dây dẫn mang dòng điện.', 12, 'L12-B15')]
sai = [(c[:40], B.doan_bai(c, lop=l), m) for c, l, m in DOAN if B.doan_bai(c, lop=l) != m]
check('đoán bài từ nội dung câu: 20 câu mẫu ba khối', not sai, sai)
check('câu không có từ nào nhận ra: để trống cho Thầy chọn, không đoán bừa', B.doan_bai('Chọn phát biểu đúng.') == '' and B.doan_bai('') == '')
check('tên phần, tên tài liệu cũng là căn cứ', B.doan_bai('Chọn phát biểu sai.', 'Chủ đề 6. Lực ma sát', '', 10) == 'L10-B18' and B.doan_bai('Phát biểu nào đúng?', '', 'Ôn tập sóng dừng', 11) == 'L11-B13')
check('không đoán sang lớp khác khi đã biết lớp', B.doan_bai('Lực ma sát trượt', lop=12) == '')

print('B. Câu trong app → đề của clip')
CT = [(r'khối lượng $10\mathrm{kg}$, lấy $g = 10\mathrm{m/s}^2$', 'khối lượng 10 kg, lấy g = 10 m/s²'), (r'$F_{\mathrm{ms}} = \mu N$', r'$F_{\mathrm{ms}} = \mu N$'), (r'S = $4A$', 'S = 4A'), (r'lực $\vec{F}$ như hình', r'lực $\vec{F}$ như hình'),
      (r'từ $30^\circ$ đến $25^\circ\mathrm{C}$', 'từ 30° đến 25°C'), (r'**Lưu ý** $v_0 = 2$ .', 'Lưu ý v₀ = 2.'), ('a\n\nb   c', 'a b c'), (r'giảm $20\%$', 'giảm 20%')]
sai = [(a, K.chu_thuong(a), b) for a, b in CT if K.chu_thuong(a) != b]
check('LaTeX → chữ in được trên bảng', not sai, sai)
CT2 = [(r'$T = 2\pi\sqrt{\dfrac{l}{g}}$ (s)', r'$T = 2\pi\sqrt{\frac{l}{g}}$ (s)', 'T = 2π√(l/g) (s)'), (r'động năng \frac{1}{2}mv^2 của vật', r'động năng $\frac{1}{2}mv^2$ của vật', 'động năng 1/2mv² của vật'),
       (r'$a = \dfrac{F - F_{ms}}{m}$', r'$a = \frac{F - F_{ms}}{m}$', 'a = (F - Fms)/m'), (r'$380\text{ nm} \le \lambda$', '380 nm ≤ λ', '380 nm ≤ λ'), (r'hạt ${}^{235}_{92}\text{U}$', r'hạt ${}^{235}_{92}\text{U}$', 'hạt ²³⁵₉₂U'),
       (r'$20\pi\mathrm{cm/s}$', '20π cm/s', '20π cm/s'), (r'$\eta = \dfrac{1,5}{2}.100%$', r'$\eta = \frac{1{,}5}{2}.100\%$', 'η = 1,5/2.100%'), (r'$$W = 5\text{ J}$$', 'W = 5 J', 'W = 5 J'), ('W_đ gõ tay', 'Wđ gõ tay', 'Wđ gõ tay'),
       (r"$v'$ và $v^{\prime}$, $25\,^{\circ}\mathrm{C}$", 'v′ và v′, 25°C', 'v′ và v′, 25°C'), (r'$e^{-\lambda t}$', r'$e^{-\lambda t}$', 'e^(-λt)')]
sai = [(a, K.chu_thuong(a), K.chu_phang(K.chu_thuong(a))) for a, b, c in CT2 if (K.chu_thuong(a), K.chu_phang(K.chu_thuong(a))) != (b, c)]
check('công thức nhiều tầng: giữ $...$ cho video vẽ; bản phẳng (để so câu, đặt tên) giữ đúng ngoặc', not sai, sai)
with open('test_data/cong_thuc_gdpt2018.txt', encoding='utf-8') as f:
    ds = [K.chu_thuong(d.split('|', 1)[-1].strip()) for d in f if d.strip() and not d.startswith('#')]
con = [d for d in ds if re.search(r'[\\{}]', re.sub(r'\$[^$]+\$', '', d)) or d.count('$') % 2 or re.search(r'\\|[{}]|frac|sqrt|arrow', K.chu_phang(d))]
check(f'{len(ds)} công thức chương trình 2018: không còn mã LaTeX ngoài hai dấu $, bản phẳng không còn mã', len(ds) > 250 and not con, con[:3])
kt = subprocess.run(['node', '-e', "const k=require(process.argv[1]);let l=[];for(const x of JSON.parse(require('fs').readFileSync(0,'utf8'))){try{k.renderToString(x,{throwOnError:true,strict:'ignore',trust:true})}catch(e){l.push(x)}}console.log(JSON.stringify(l))",
                     str(K.goc() / 'ai_video_studio' / 'hf_runtime' / 'node_modules' / 'katex')], input=json.dumps([m for d in ds for m in re.findall(r'\$([^$]+)\$', d)]), capture_output=True, text=True, encoding='utf-8')
check('KaTeX của VideoStudio vẽ được mọi công thức giữ lại', kt.returncode == 0 and json.loads(kt.stdout) == [], (kt.stdout + kt.stderr)[-400:])
PA = ['A. $60\\mathrm{N}$.', 'B. $200\\mathrm{N}$.', 'C. $0\\mathrm{N}$.', 'D. $140\\mathrm{N}$.']
Q1 = Question(id='q1', number=7, text='Một người đẩy một thùng hàng khối lượng $20\\mathrm{kg}$ trượt đều trên sàn bằng lực đẩy nằm ngang $60\\mathrm{N}$. Độ lớn lực ma sát tác dụng lên thùng là',
              options=PA, correct_answer='A', ai_solution='Trượt đều nên $F_{ms} = F = 60\\mathrm{N}$.\n=> Chọn A')
TN = Section(id='s1', type='trac_nghiem_lua_chon', label='PHẦN I', questions=[Q1])
e1 = K.doi_cau(TN, Q1, TMP)
DE1 = 'Một người đẩy một thùng hàng khối lượng 20 kg trượt đều trên sàn bằng lực đẩy nằm ngang 60 N. Độ lớn lực ma sát tác dụng lên thùng là\nA. 60 N.\nB. 200 N.\nC. 0 N.\nD. 140 N.'
check('trắc nghiệm: đề một dòng, mỗi phương án một dòng, có đáp án, mức ngắn', e1 == {'dang': 'Trắc nghiệm', 'muc': 'ngan', 'dap_an': 'A', 'de': DE1, 'giai': 'Trượt đều nên $F_{ms} = F = 60\\mathrm{N}$.\n=> Chọn A', 'anh': {'chinh': [], 'phuong_an': []}, 'bang': '', 'hinh_bam': '', 'nhac': []}, e1)


def cau(loai, **k):
    q = Question(id='x', number=1, **k)
    return K.doi_cau(Section(id='s', type=loai, questions=[q]), q, TMP)


Y = ['a) Vật trượt đều.', 'b) Lực ma sát là $30\\mathrm{N}$.', 'c) Phản lực bằng trọng lực.', 'd) Vật có gia tốc.']
check('đúng – sai: đáp án Thầy ghi', (cau('dung_sai', text='Xét một thùng hàng trên sàn.', sub_items=Y, correct_answer='ĐSĐS')['dap_an'], cau('dung_sai', text='Xét một thùng hàng trên sàn.', sub_items=Y, correct_answer='ĐSĐS')['muc']) == ('a Đ, b S, c Đ, d S', 'du'))
check('đúng – sai: lấy từ lời giải AI khi Thầy chưa ghi', cau('dung_sai', text='Xét một thùng hàng trên sàn.', sub_items=Y, ai_solution='a) Đúng. b) Sai. c) Đúng. d) Sai')['dap_an'] == 'a Đ, b S, c Đ, d S')
check('đúng – sai thiếu một ý chưa rõ: chưa làm được', 'chưa có đáp án' in cau('dung_sai', text='Xét một thùng hàng trên sàn.', sub_items=Y, ai_solution='a) Đúng. b) Sai.').get('loi', ''))
check('trả lời ngắn', cau('tra_loi_ngan', text='Tính lực ma sát theo đơn vị N.', correct_answer='60')['dap_an'] == '60')
check('trả lời ngắn, đáp số dạng khoa học', cau('tra_loi_ngan', text='Tính số electron đi qua dây.', ai_solution='N = q/e.\nĐáp số: 1,9.10^{19}')['dap_an'] == '1,9.10^19', cau('tra_loi_ngan', text='Tính số electron đi qua dây.', ai_solution='N = q/e.\nĐáp số: 1,9.10^{19}'))
check('câu trả lời ngắn nằm lẫn trong phần trắc nghiệm vẫn làm được', cau('trac_nghiem_lua_chon', text='Tính lực ma sát theo đơn vị N.', correct_answer='60').get('dang') == 'Trả lời ngắn')
check('phương án còn dính trong đề: tách ra, vẫn là trắc nghiệm', cau('trac_nghiem_lua_chon', text='Lực ma sát bằng\nA. 1 N\nB. 2 N\nC. 3 N\nD. 4 N', correct_answer='B').get('de') == 'Lực ma sát bằng\nA. 1 N\nB. 2 N\nC. 3 N\nD. 4 N')
check('chưa làm được thì nói vì sao', all(x in y.get('loi', '') for x, y in (('chưa có đáp án', cau('trac_nghiem_lua_chon', text='Câu hỏi nào đó.', options=PA)), ('cần đủ 4', cau('trac_nghiem_lua_chon', text='Câu hỏi nào đó.', options=PA[:3], correct_answer='A')),
      ('nhiều ý', cau('tu_luan', text='Một vật trượt.', sub_items=['a) Tính a.', 'b) Tính F.'])), ('đáp số bằng số', cau('tu_luan', text='Vì sao xe dừng lại?')), ('không có nội dung', cau('tra_loi_ngan', text='Tính', correct_answer='1')),
      ('lý thuyết', K.doi_cau(Section(type='ly_thuyet', is_theory=True), Question(text='Lực ma sát là gì đó'), TMP)))))
check('tự luận: đáp án Thầy gõ giữ nguyên chữ, phần trả lời ngắn mới đưa về số', (cau('tu_luan', text='Tính tốc độ của vật.', correct_answer='20π cm/s').get('dap_an'), cau('tra_loi_ngan', text='Tính tốc độ của vật.', correct_answer='20π cm/s').get('dap_an')) == ('20π cm/s', '62,8'))
check('tự luận một ý có đáp số bằng số: làm như trả lời ngắn', cau('tu_luan', text='Tính lực ma sát tác dụng lên vật.', ai_solution='Trượt đều.\nĐáp số: 60').get('dap_an') == '60')
h1 = hinh('de.png', lambda d: (d.rectangle((60, 80, 200, 180), outline='black', width=6), d.line((200, 130, 330, 70), fill='black', width=6)))
h2 = hinh('khac.png', lambda d: (d.ellipse((150, 40, 260, 220), outline='black', width=6), d.line((20, 240, 380, 240), fill='black', width=4)))
ds4 = [hinh(f'pa{i}.png', lambda d, i=i: d.line((20, 20 + 50 * i, 380, 240 - 50 * i), fill='black', width=8)) for i in range(4)]
e = cau('trac_nghiem_lua_chon', text='Đồ thị nào mô tả đúng chuyển động?', options=['A.', 'B.', 'C.', 'D.'], option_images=[[x] for x in ds4], correct_answer='C')
check('bốn phương án là bốn hình: "A. Hình A", giữ hình từng phương án', e['de'].endswith('A. Hình A\nB. Hình B\nC. Hình C\nD. Hình D') and [c for c, _ in e['anh']['phuong_an']] == list('ABCD'), e)
f = K.Path(TMP) / 'ghep.png'
K.ghep_hinh([os.path.join(exporter.IMG_DIR, 'de.png')], e['anh']['phuong_an'], f)
with PImage.open(f) as im:
    check('ghép hình: khung 3:2 (ô hình của video cắt ảnh khác tỉ lệ), có đủ hình', abs(im.width / im.height - 1.5) < .01 and im.width >= 800, im.size)
check('mất tệp hình: chưa làm được, không lẳng lặng bỏ hình', 'mất tệp hình' in cau('tra_loi_ngan', text='Tính lực theo hình vẽ.', images=[Image(filename='khong_co.png')], correct_answer='1').get('loi', ''))
e = cau('tra_loi_ngan', text='Số liệu đo được:\n| t (s) | 1 | 2 |\n|---|---|---|\n| s (m) | 5 | 20 |\nTính gia tốc.', correct_answer='10')
check('bảng số liệu trong đề → hình, chữ không còn dấu |, chữ trong bảng giữ riêng để so', len(e['anh']['chinh']) == 1 and '|' not in e['de'] and '5 | 20' in e['bang'] and e['hinh_bam'] == '', e)
e_ = cau('tra_loi_ngan', text='Số liệu đo được:\n| t (s) | 1 | 2 |\n|---|---|---|\n| s (m) | 7 | 28 |\nTính gia tốc.', correct_answer='10')
check('cùng lời, khác số trong bảng: không phải trùng', K.so_sanh(K._vt(e), K._vt(e_))[0] == 'gan' and K.bam(e) != K.bam(e_), K.so_sanh(K._vt(e), K._vt(e_)))
g1, g2 = Question(id='g1', number=5, text='Tính gia tốc của xe.', group_id='g', shared_context='Sử dụng dữ liệu sau: xe khối lượng 2 tấn, lực kéo 3000 N.', correct_answer='1'), Question(id='g2', number=6, text='Tính lực ma sát lên xe.', group_id='g', correct_answer='2')
check('câu ghép: câu sau vẫn kèm đoạn dữ liệu chung', K.doi_cau(Section(type='tra_loi_ngan', questions=[g1, g2]), g2, TMP)['de'].startswith('Sử dụng dữ liệu sau: xe khối lượng 2 tấn'))
g1.shared_context = 'Sử dụng dữ liệu sau để trả lời câu 5 và câu 6: Xe khối lượng 2 tấn, lực kéo 3000 N.'
check('câu ghép: bỏ lời dẫn "cho câu 5 và câu 6" (phiếu khác đánh số khác), giữ dữ liệu', K.doi_cau(Section(type='tra_loi_ngan', questions=[g1, g2]), g2, TMP)['de'] == 'Xe khối lượng 2 tấn, lực kéo 3000 N. Tính lực ma sát lên xe.',
      K.doi_cau(Section(type='tra_loi_ngan', questions=[g1, g2]), g2, TMP))
check('câu dùng số liệu, hình của câu khác mà chưa ghép: chưa làm được', all('thiếu dữ kiện' in cau('tra_loi_ngan', text=t, correct_answer='1').get('loi', '') for t in ('Với dữ kiện của câu 9, tính gia tốc của vật.', 'Vật ở câu trên có gia tốc bao nhiêu?', 'Dựa vào đồ thị trên, tính tốc độ.')) and
      'loi' not in cau('tra_loi_ngan', text='Câu nào đúng thì ghi 1, một vật như hình bên.', correct_answer='1'))
DS = [('Đáp số: $T = 2\\pi\\mathrm{s}$', '?'), ('Đáp số: 40√2 N', '?'), ('Đáp số: 2/3 Ω', '?'), ('Đáp số: 12 000 J', '12000'), ('Đáp số: $10^5$ Pa', '1.10^5'), ('Đáp số: 1,9.10^{-19} C', '1,9.10^-19'), ('Đáp số: 56,6 N', '56,6'), ('Đáp số: $a = 2\\mathrm{m/s}^2$', '2'),
      ('Đáp số: 1.200 N', '1200'), ('Không có đáp số ở đây', ''), ('Đáp số: 5 N (hướng lên)', '5'), ('Đáp số: $-3$ cm', '-3')]
check('đáp số: có căn, π, phân số thì không lấy phần đầu con số', [K._dap_so(a) for a, _ in DS] == [b for _, b in DS], [(a, K._dap_so(a), b) for a, b in DS if K._dap_so(a) != b])
check('đáp số có căn: báo Thầy ghi con số', 'có căn' in cau('tra_loi_ngan', text='Tính lực ma sát tác dụng lên vật.', ai_solution='Đáp số: 40√2 N').get('loi', ''))
check('phương án chỉ có kí hiệu ∞ không bị coi là để trống', cau('trac_nghiem_lua_chon', text='Tiêu cự của thấu kính bằng', options=['A. 0.', 'B. $\\infty$.', 'C. 1 m.', 'D. 2 m.'], correct_answer='B')['de'].endswith('B. ∞.\nC. 1 m.\nD. 2 m.'))
check('chỉ số rỗng, kí tự vô hình trong đề PDF: không vỡ, không để lại', cau('tra_loi_ngan', text='Lực $\\vec{F}_{}$ kéo\u200b vật\u200b đi, tính công theo J.', correct_answer='1')['de'] == r'Lực $\vec{F}$ kéo vật đi, tính công theo J.')
q = copy.deepcopy(Q1)
q.levels = {'chung': {'level': 'VD', 'hash': 'x'}}
check('Thầy duyệt mức VD: kịch bản đủ, không phải bản ngắn', K.doi_cau(TN, q, TMP)['muc'] == 'du')

print('C. Nhận câu trùng')
SO = lambda a, b: K.so_sanh(K.van_tay(a), K.van_tay(b))  # noqa: E731
CAP = [(r'Chu kì là $T = 2\pi\sqrt{\dfrac{l}{g}}$', 'Chu kì là T = 2π√(l/g)', 1), (r'$\frac{\Delta\Phi}{\Delta t}$ là gì', 'ΔΦ/Δt là gì', 1), (r'$i = \frac{\lambda D}{a}$', 'i = λD/a', 1), (r'$v = \frac{v_1+v_2}{2}$', r'$v = v_1+\frac{v_2}{2}$', 0),
       ('công suất 5 MW', 'công suất 5 mW', 0), ('công suất 5 kW', 'Công suất 5kW', 1), ('điện dung 5 µF', 'điện dung 5 μF', 1), ('v = 5 (m/s)', 'v = 5 m/s', 1), (r'$W = \frac{1}{2}mv^2$', 'W = 1/2mv²', 1), (r'$F_{ms} = \mu N$', 'Fms = μN', 1),
       (r'lực $\vec{F}$ kéo', 'lực F kéo', 0), (r'$\vec{F}$ là', r'$\overrightarrow{F}$ là', 1), (r'$e^{-\lambda t}$', r'$e^{\lambda t}$', 0), (r'$\frac{1}{2mv^2}$', r'$\frac{1}{2}mv^2$', 0), (r'$\frac{v^2}{2g}$', r'$\frac{v^2}{2}g$', 0), (r'$\sqrt{2}gh$', r'$\sqrt{2gh}$', 0), (r'$\sqrt{2gh}$', '√(2gh)', 1)]
sai = [(a, b) for a, b, k in CAP if (K.van_tay(K.chu_thuong(a))['de'] == K.van_tay(K.chu_thuong(b))['de']) != bool(k)]
check('cùng một công thức viết hai cách là một; khác chỗ đặt ngoặc, khác MW và mW là hai', not sai, sai)
KHAC = [('Hạt nhân X phân rã theo X → ${}^{0}_{-1}e$ + Y', 'Hạt nhân X phân rã theo X → ${}^{0}_{1}e$ + Y'), ('A. V/T = hằng số B. V/t = hằng số', 'A. V/t = hằng số B. V/T = hằng số'), ('động cơ 1.000 W chạy', 'động cơ 1 W chạy'),
        ('biết ΔU = \u2011200 J', 'biết ΔU = 200 J'), ('lực |q₁q₂| là', 'lực q₁q₂ là'), ('từ p đến P', 'từ P đến p'), ("x' và x", "x'' và x"), ('đi 2 ± 1 m', 'đi 2 1 m'), ('tần số 5 MHz', 'tần số 5 mHz'), ('góc (a + b)c', 'góc a + bc'), ('$\\vec{p} = m\\vec{v}$', '$p = mv$')]
check('khác một dấu, một chữ hoa, một mũi tên: không phải một câu', not [x for x in KHAC if SO(K.chu_thuong(x[0]), K.chu_thuong(x[1]))[0] == 'trung'], [x for x in KHAC if SO(K.chu_thuong(x[0]), K.chu_thuong(x[1]))[0] == 'trung'])
NHU = [('tụ 2 µC', 'tụ $2\\mathrm{\\mu C}$'), ('góc 30°', 'góc $30^0$'), ('góc 30º', 'góc $30^\\circ$'), ('nóng 27°C', 'nóng $27^0C$'), ('sau ∆t', 'sau $\\Delta t$'), ('là ½mv²', 'là $\\frac{1}{2}mv^2$'), ('5 m/s²', '5 m/s2'), ('v ≤ 5', '$v \\le 5$'),
       ('nặng 1500 kg', 'nặng 1.500 kg'), ('ΔU = −200 J', 'ΔU = –200 J'), ('Từ đó có', 'từ đó Có'), ('kéo\u200b vật', 'kéo vật')]
check('cùng nội dung, gõ khác kiểu: trùng', not [x for x in NHU if SO(K.chu_thuong(x[0]), K.chu_thuong(x[1]))[0] != 'trung'], [(x, K._chuan(K.chu_phang(K.chu_thuong(x[0]))), K._chuan(K.chu_phang(K.chu_thuong(x[1])))) for x in NHU if SO(K.chu_thuong(x[0]), K.chu_thuong(x[1]))[0] != 'trung'])
check('khác cách gõ mà cùng nội dung: trùng', all(SO(DE1, x)[0] == 'trung' for x in (DE1, DE1.replace(' kg', 'kg').replace('60 N', '60N'), DE1.replace('thùng', 'Thùng').replace('. Độ', '.  Độ'), DE1.replace('N.\n', 'N\n'))))
check('hoá / hóa, lý / lí, 2 000 / 2000, 1,50 / 1,5, m/s² / m/s^2', SO('Vật lý hoá hơi, lấy 2 000 g và 1,50 m, g = 10 m/s²', 'Vật lí hóa hơi, lấy 2000 g và 1,5 m, g = 10 m/s^2')[0] == 'trung')
check('đổi một con số: không phải trùng, nói rõ số nào', SO(DE1, DE1.replace('60 N. Độ', '45 N. Độ'))[:2] == ('gan', 'chỉ khác số liệu: 60 → 45'), SO(DE1, DE1.replace('60 N. Độ', '45 N. Độ')))
dao = '\n'.join([DE1.split('\n')[0], 'A. 200 N.', 'B. 60 N.', 'C. 0 N.', 'D. 140 N.'])
check('đảo phương án: không phải trùng (clip đọc "Chọn đáp án A")', SO(DE1, dao)[:2] == ('gan', 'chỉ đảo thứ tự phương án'))
check('đổi một từ có nghĩa: không phải trùng', SO(DE1, DE1.replace('trượt đều', 'trượt nhanh dần'))[0] == 'gan' and SO(DE1, DE1.replace('thùng là', 'thùng không phải là'))[0] == 'gan')
check('câu khác hẳn', SO(DE1, 'Một con lắc đơn dao động điều hoà với chu kì 2 s. Tính chiều dài dây treo.\nA. 1 m.\nB. 2 m.\nC. 3 m.\nD. 4 m.')[0] == '')
check('câu dẫn ngắn giống nhau, phương án khác hẳn: không báo oan', SO('Phát biểu nào sau đây đúng?\nA. Lực ma sát có hại.\nB. Lực hút.\nC. Lực đẩy.\nD. Lực căng.', 'Phát biểu nào sau đây đúng?\nA. Sóng dọc.\nB. Sóng ngang.\nC. Sóng dừng.\nD. Sóng cơ.')[0] == '',
      SO('Phát biểu nào sau đây đúng?\nA. Lực ma sát có hại.\nB. Lực hút.\nC. Lực đẩy.\nD. Lực căng.', 'Phát biểu nào sau đây đúng?\nA. Sóng dọc.\nB. Sóng ngang.\nC. Sóng dừng.\nD. Sóng cơ.'))
check('hình như nhau dù khác cỡ, khác lề; hình khác thì không', K.giong_hinh(f, f) > .99 and K.giong_hinh(os.path.join(exporter.IMG_DIR, 'de.png'), os.path.join(exporter.IMG_DIR, 'khac.png')) < .9)

check('ω khác Ω, δ khác Δ; Hi Lạp không bị hạ chữ thường', K._tu('Ω') != K._tu('ω') and K._tu('Δ') != K._tu('δ') and K._tu('Đi') == K._tu('đi'))
check('đáp số có độ, có {,}: giữ đủ phần lẻ; số nguyên kèm độ không bị chặn', [K._dap_so('Đáp số: ' + x) for x in (r'$36,87^\circ$', r'$24,1^{\circ}\mathrm{C}$', r'$25^\circ\mathrm{C}$', '30°', r'$0{,}75$', r'$600\sqrt{3}$ N', r'$1,9.10^{5}$')] ==
      ['36,87', '24,1', '25', '30', '0,75', '?', '1,9.10^5'])
k_ = dict(text='Hai điện tích đặt trong chân không cách nhau 3 cm.', sub_items=['a) Độ lớn hai điện tích bằng nhau.', 'b) Lực tương tác là 1 N.', 'c) Với điện tích như câu trên thì lực giảm.', 'd) Lực hút.'], correct_answer='ĐSĐS')
check('ý c) nói "như câu trên" là nói ý a) của chính câu ấy: làm clip được; câu đầu nhắc câu trước thì không', 'loi' not in cau('dung_sai', **k_) and 'câu trên' in cau('dung_sai', **{**k_, 'text': 'Với điện tích như câu trên, xét các phát biểu.'})['loi'], cau('dung_sai', **k_).get('loi'))
check('chỗ điền đáp số trên phiếu không vào đề; chữ thật của đề thì giữ', [cau('tra_loi_ngan', text='Vật trượt được bao nhiêu mét?' + x, correct_answer='2')['de'] for x in (' KQ:', '\nĐáp số: ……………', ' Kết quả: ....... ', ' ............', ' **KQ:**', '')] == ['Vật trượt được bao nhiêu mét?'] * 6
      and cau('tra_loi_ngan', text='Tính quãng đường vật trượt. Kết quả làm tròn đến hàng phần mười là', correct_answer='2')['de'].endswith('hàng phần mười là')
      and cau('trac_nghiem_lua_chon', text='Vật trượt đều. Kết quả:', options=PA, correct_answer='A')['de'].startswith('Vật trượt đều. Kết quả:'), [cau('tra_loi_ngan', text='Vật trượt được bao nhiêu mét?' + x, correct_answer='2')['de'] for x in (' KQ:', '\nĐáp số: ……………', ' Kết quả: ....... ', ' ............', ' **KQ:**', '')])
q_ = cau('trac_nghiem_lua_chon', text='Biểu thức nào đúng với định luật bảo toàn động lượng?', options=['A. $p_1 + p_2 = 0$', 'B. $p_1+p_2=0$', 'C. $p_1 = 2p_2$', 'D. $p_2 = 2p_1$'], correct_answer='A')
check('hai phương án in ra giống hệt nhau: không làm clip', 'A và B in ra giống hệt nhau' in q_.get('loi', ''), q_)
check('đối chiếu đáp án: lệch chỉ ở chỗ làm tròn thì để Thầy nhìn lại', [K.so_dap_an('Trả lời ngắn', *x) for x in (('0,8', '0,75 m', '0,75 m'), ('60', '60 N', ''), ('60', '', ''), ('60', '45 N', '60 N'))] == ['gan', True, None, False])

print('D. Kho: cấp mã')
check('kho chưa có gì', K.moi_cau() == [] and K.so_ke_tiep('L10-B18') == 1 and K.cau('L10-B18-C001') is None and K.tim_giong(e1) == {'trung': '', 'gan': []})
m1 = K.them_cau('L10-B18', e1, 'Phiếu A, Câu 7')
check('mã đầu tiên của bài', m1 == 'L10-B18-C001' and K.thu_muc(m1).name == 'L10-B18_luc_ma_sat')
check('cùng câu, thêm lần nữa: vẫn mã cũ (bấm hai lần không ra hai clip)', K.them_cau('L10-B18', e1, 'Phiếu B, Câu 1') == m1 and K.them_cau('L10-B13', e1, 'x') == K.them_cau('', e1, 'x') == m1 and len(K.moi_cau()) == 1)
e2 = {**e1, 'de': DE1.replace('60 N. Độ', '45 N. Độ')}
check('câu khác số liệu: mã mới, và báo gần giống', K.tim_giong(e2)['gan'] == [{'ma': m1, 'ly_do': 'chỉ khác số liệu: 60 → 45'}] and K.them_cau('L10-B18', e2, 'x') == 'L10-B18-C002')
co_hinh = lambda ten: {**e1, 'anh': {'chinh': [os.path.join(exporter.IMG_DIR, ten)], 'phuong_an': []}, 'hinh_bam': K.bam_anh([os.path.join(exporter.IMG_DIR, ten)], [])}  # noqa: E731
eh = co_hinh('de.png')
check('cùng lời đề mà thêm hình: không phải trùng', K.tim_giong(eh)['trung'] == '' and 'một bên có hình' in K.tim_giong(eh)['gan'][0]['ly_do'])
mh = K.them_cau('L10-B18', eh, 'x')
check('hình của đề nằm trong kho theo mã', mh == 'L10-B18-C003' and (K.thu_muc(mh) / f'{mh}_hinh.png').is_file() and K.cau(mh)['hinh'] == f'{mh}_hinh.png')
check('cùng đề cùng hình: trùng; cùng đề khác hình: không', K.tim_giong(eh)['trung'] == mh and K.tim_giong(co_hinh('khac.png'))['trung'] == '' and 'hình khác nhau' in K.tim_giong(co_hinh('khac.png'))['gan'][0]['ly_do'])
hinh('de_so.png', lambda d: (d.rectangle((60, 80, 200, 180), outline='black', width=6), d.line((200, 130, 330, 70), fill='black', width=6), d.text((120, 120), '6', fill='black')))
g = K.tim_giong(co_hinh('de_so.png'))
check('hình chỉ khác một con số: không tự dùng lại, nhắc Thầy so số trên hình', g['trung'] == '' and 'so số trên hình' in g['gan'][0]['ly_do'], g)
check('cùng đề mà đáp án phiếu khác đáp án clip: Thầy chọn', K.tim_giong({**e1, 'dap_an': 'B'}) == {'trung': '', 'gan': [{'ma': m1, 'ly_do': 'cùng một đề nhưng đáp án khác: clip A, phiếu B'}] + K.tim_giong({**e1, 'dap_an': 'B'})['gan'][1:]}, K.tim_giong({**e1, 'dap_an': 'B'}))
check('đổi hình, đổi bảng, đổi chữ: dấu nhận nội dung đều đổi', len({K.bam(x) for x in (e1, eh, co_hinh('de_so.png'), {**e1, 'bang': 't | 1 | 2'}, {**e1, 'bang': 't | 1 | 3'}, e2)}) == 6)
tam = K.doc_json(K.thu_muc(mh) / 'de.json', None)
cu_hinh = next(x for x in tam['cau'] if x['ma'] == mh).pop('hinh_bam')
K.ghi_json(K.thu_muc(mh) / 'de.json', tam)
g = K.tim_giong(eh)
check('clip cũ chưa có băm hình: nói đúng là hình gần như nhau, để Thầy chọn', not g['trung'] and g['gan'][0]['ma'] == mh and 'gần như nhau' in g['gan'][0]['ly_do'], g)
K.nhan_hinh(m1, eh)
K.nhan_hinh(mh, {**eh, 'de': 'Một đề khác hẳn, vật rơi tự do từ độ cao 20 m. Tính thời gian rơi.'})
check('nhận hình: chỉ khi cùng lời đề và clip có hình', 'hinh_nhan' not in K.cau(m1) and 'hinh_nhan' not in K.cau(mh))
K.nhan_hinh(mh, eh)
check('Thầy đã chọn dùng: lần sau tự nhận', K.tim_giong(eh)['trung'] == mh and K.cau(mh)['hinh_nhan'] == [cu_hinh], K.cau(mh))
check('đổi đáp án trong kho: đề khác thì từ chối', nem(K.cap_nhat_cau, m1, e2))
K.cap_nhat_cau(m1, {**e1, 'dap_an': 'B', 'giai': 'Lời giải mới', 'muc': 'du'})
check('đổi đáp án trong kho: đáp án, lời giải mới; chưa có kịch bản thì cả độ dài', [K.cau(m1)[k] for k in ('dap_an', 'giai', 'muc', 'de')] == ['B', 'Lời giải mới', 'du', e1['de']])
K.cap_nhat_cau(m1, e1)
that, K._doc_json, dem = K._doc_json, (lambda t, m, that=K._doc_json: dem.append(str(t)) or that(t, m)), []
with K.doc_mot_lan():
    [K.tinh_trang(q_['ma'], (), q_) for q_ in K.moi_cau()]
    with K.doc_mot_lan():
        K.moi_cau()
    n_trong = len(dem)
    K.moi_cau()
K.moi_cau()
K._doc_json = that
check('xem cả kho: mỗi tệp chỉ đọc một lần, ra khỏi khối thì lại đọc mới', len(dem[:n_trong]) == len(set(dem[:n_trong])) and len(dem) > n_trong, dem)
tm = K.thu_muc(m1)
d = K.doc_json(tm / 'de.json', {})
d['cau'] = d['cau'][:1]
K.ghi_json(tm / 'de.json', d)
check('bỏ câu cuối khỏi kho: số cũ không cấp lại', K.so_ke_tiep('L10-B18') == 4)
check('bài khác: đếm riêng, thư mục riêng', K.them_cau('L11-B24', {**e2, 'de': 'Một nguồn điện có suất điện động 6 V.\nA. 1\nB. 2\nC. 3\nD. 4'}, 'x') == 'L11-B24-C001')
kq = []
ts = [threading.Thread(target=lambda i=i: kq.append(K.them_cau('L10-B13', {**e1, 'de': f'Đề số {i} có nội dung riêng {i * 7} N.\nA. {i}\nB. 2\nC. 3\nD. 4'}, 'x'))) for i in range(8)]
[t.start() for t in ts]
[t.join() for t in ts]
check('tám câu thêm cùng lúc: tám mã khác nhau, không rơi câu nào', sorted(kq) == [f'L10-B13-C{i:03d}' for i in range(1, 9)] and len(K._de(K.thu_muc_bai('L10-B13'))['cau']) == 8, sorted(kq))
check('mã lạ không thành đường dẫn', all(nem(K.thu_muc, x) for x in ('..', 'L10-B18-C001/../..', 'L10-B18-C1', '', None, 'L10-B18-C001\n')))

print('E. Kịch bản: sửa lời, duyệt')
KB = '[kieu: giai_bai]\n// DAP_AN: A\n[cau: Lực ma sát; Trắc nghiệm]\n\n# Đẩy đều một vật\nChào các em.\n## Đọc đề\n[de: x]\nCâu đọc thứ nhất.\nCâu đọc thứ hai.\n$$ F = ma $$\nCâu đọc thứ ba.\n'
f1 = tm / f'{m1}.txt'
K.ghi_tep(f1, KB)
b0 = K.bam_kich_ban(KB)
check('tách cảnh: đúng cảnh, đúng số dòng của từng câu đọc', K.tach_canh(KB) == [{'tieu_de': 'Đẩy đều một vật', 'cau': [{'dong': 6, 'chu': 'Chào các em.'}]}, {'tieu_de': 'Đọc đề', 'cau': [{'dong': 9, 'chu': 'Câu đọc thứ nhất.'}, {'dong': 10, 'chu': 'Câu đọc thứ hai.'}, {'dong': 12, 'chu': 'Câu đọc thứ ba.'}]}])
b1 = K.sua_loi_doc(m1, 10, '  Câu  hai đã sửa. ', b0)
check('sửa một câu: chỉ dòng đó đổi', K.doc_kich_ban(m1) == KB.replace('Câu đọc thứ hai.', 'Câu hai đã sửa.') and b1 == K.bam_kich_ban(K.doc_kich_ban(m1)))
check('sửa theo bản cũ: từ chối, không đè', 'đổi ở chỗ khác' in nem(K.sua_loi_doc, m1, 9, 'x', b0) and 'Câu đọc thứ nhất.' in K.doc_kich_ban(m1))
check('không sửa nhầm vào thẻ, công thức, tiêu đề; lời đọc không giả làm thẻ', all(nem(K.sua_loi_doc, m1, n, 'x', b1) for n in (1, 2, 5, 7, 8, 11, 0, 99, -1)) and nem(K.sua_loi_doc, m1, 9, '[de: y]', b1) and nem(K.sua_loi_doc, m1, 9, '## Cảnh', b1))
b2 = K.sua_loi_doc(m1, 10, '', b1)
check('xoá trắng: bỏ câu đó', 'Câu hai' not in K.doc_kich_ban(m1) and len(K.tach_canh(K.doc_kich_ban(m1))[1]['cau']) == 2)
check('bản trước khi sửa được cất lại', len(list((tm / '_cu').glob('*.txt'))) >= 1)
check('chưa soát thì chưa duyệt được', 'chưa soát' in nem(K.duyet, m1, b2) and K.tinh_trang(m1)['buoc'] == 'cho_duyet')
K.ghi_soat(m1, b2, {'loi': ['Sai cú pháp'], 'tin': {}})
check('kịch bản app không đọc được: không cho duyệt', 'sai cú pháp' in nem(K.duyet, m1, b2))
K.ghi_soat(m1, b2, {'loi': [], 'tin': {'dap_an': 'A'}})
K.duyet(m1, b2)
check('duyệt', K.tinh_trang(m1)['buoc'] == 'da_duyet')
b3 = K.sua_loi_doc(m1, 9, 'Sửa sau khi duyệt.', b2)
check('sửa sau khi duyệt: phải duyệt lại', K.tinh_trang(m1)['buoc'] == 'da_sua')
check('không duyệt được bản không phải bản đang xem', nem(K.duyet, m1, b2) and K.tinh_trang(m1)['buoc'] == 'da_sua')
K.ghi_soat(m1, b3, {'loi': [], 'tin': {'dap_an': 'A'}})
K.duyet(m1, b3)
K.ghi_json(tm / 'trang_thai_dung.json', {m1: {'trang_thai': 'xong', 'bam': b3, 'dai': 90}} if not K.san_sang() else {})
check('máy ghi là xong mà không còn tệp video: chưa có video', K.tinh_trang(m1)['buoc'] == 'da_duyet')
(tm / 'video').mkdir()
(tm / 'video' / f'{m1}.mp4').write_bytes(b'x' * 3_400_000)
check('dựng xong đúng bản: đã có video', K.san_sang() or [K.tinh_trang(m1).get(k) for k in ('buoc', 'dai', 'mb', 'la')] == ['da_dung', 90, 3, []], K.tinh_trang(m1))
K.luu_kich_ban(m1, K.doc_kich_ban(m1).replace('Chào', 'Xin chào'), b3)
check('sửa lời sau khi có video: không còn coi là có video', K.tinh_trang(m1)['buoc'] == 'da_sua')
K.duyet(m1, K.bam_kich_ban(K.doc_kich_ban(m1)), bo=True)
check('bỏ câu này, rồi lấy lại', K.tinh_trang(m1)['buoc'] == 'da_bo' and (K.bo_duyet(m1) or K.tinh_trang(m1)['buoc']) == 'cho_duyet')
check('sửa lời đọc không đổi băm hình, sửa thẻ thì đổi', K.bam_hinh(KB) == K.bam_hinh(KB.replace('Câu đọc thứ hai.', 'Khác.')) != K.bam_hinh(KB.replace('F = ma', 'F = 2ma')))
b4 = K.luu_kich_ban(m1, K.doc_kich_ban(m1).replace('Câu đọc thứ ba.', 'Dòng một.\u2028Dòng hai.\x0bDòng ba.'), K.bam_kich_ban(K.doc_kich_ban(m1)))
x = [c for c in K.tach_canh(K.doc_kich_ban(m1))[-1]['cau'] if c['chu'] == 'Dòng hai.'][0]
K.sua_loi_doc(m1, x['dong'], 'Dòng hai mới.', b4)
check('dán chữ có kí tự xuống dòng lạ: số dòng vẫn đúng, sửa trúng câu', K.doc_kich_ban(m1).split('\n')[x['dong'] - 1] == 'Dòng hai mới.' and 'Dòng ba.' in K.doc_kich_ban(m1))
vb = K.doc_kich_ban(m1)
for i in range(22):
    vb2 = vb + f'Câu {i}.\n'
    K.luu_kich_ban(m1, vb2, K.bam_kich_ban(K.doc_kich_ban(m1)))
check('tệp cất lại không phình mãi', len(list((tm / '_cu').glob('*.txt'))) <= 16)
K.ghi_json(tm / 'nhat_ky_viet.json', [{'luc': 'a', 'usd': .3, 'cau': [{'ma': m1, 'kich_ban': 'A', 'usd': .1}, {'ma': 'x', 'kich_ban': 'B', 'usd': .2}]}])
check('giá mỗi câu: ít số liệu thì lấy số đã đo', K.gia_mot_cau() == K.USD_MOT_CAU)
K.ghi_json(tm / 'nhat_ky_viet.json', [{'luc': 'a', 'usd': .6, 'cau': [{'ma': m1, 'kich_ban': 'A', 'usd': .1}, {'ma': 'x', 'kich_ban': 'B', 'usd': .2}, {'ma': 'y', 'kich_ban': 'B', 'usd': .15}, {'ma': 'z', 'hong': 'lỗi', 'usd': .15}, {'ma': 'cũ', 'kich_ban': 'C'}]}])
check('đủ số liệu thì lấy trung bình thật, gồm cả tiền câu hỏng', K.gia_mot_cau() == .2, K.gia_mot_cau())

print('F. Tài liệu')
cu = {'id': 1, 'title': 'Cũ', 'sections': [{'id': 's', 'type': 'khac', 'questions': [{'id': 'q', 'number': 1, 'text': 'x'}]}]}
check('tài liệu cũ không có trường clip: vẫn mở, vẫn lưu', Document.from_dict(cu).sections[0].questions[0].clip is None)
cu['sections'][0]['questions'][0]['clip'] = {'chon': True, 'ma': m1, 'bai': 'L10-B18', 'bam': 'x'}
check('tick và mã đi qua lưu, mở lại', Document.from_dict(Document.from_dict(cu).to_dict()).sections[0].questions[0].clip == {'chon': True, 'ma': m1, 'bai': 'L10-B18', 'bam': 'x'})
check('trường clip hỏng dạng: bỏ, không vỡ', Question.from_dict({'clip': 'x'}).clip is None and Question.from_dict({'clip': [1]}).clip is None)
from core import de_tuong_tu
check('Đề 2 (đổi số): câu mới không mang mã clip của câu gốc', 'clip=' not in open(de_tuong_tu.__file__, encoding='utf-8').read())

print('G. Đường dẫn /api/clip, chạy công cụ thật với AI giả')
import app as APPM
from core import clip_api as C
C._lenh_viet = lambda ds: [sys.executable, '-X', 'utf8', os.path.join(APP, 'test_data', 'clip_bai', 'viet_gia.py'), '--kho', *ds]
os.environ['VIET_GIA_KHONG_CHUP'] = '1'
db.update_settings({'claude_api_key': 'sk-ant-gia'})
from core.db import get_settings
CL = APPM.app.test_client()


def goi(url, body=None):
    r = CL.get(url) if body is None else CL.post(url, json=body)
    return r.get_json(silent=True) if r.is_json else {'http': r.status_code}


def de_thu():
    qs = [copy.deepcopy(Q1), Question(id='q2', number=2, text='Một người đẩy một tủ sách trượt đều trên sàn bằng lực đẩy nằm ngang 60 N. Tính độ lớn lực ma sát tác dụng lên tủ theo đơn vị N.', correct_answer='60'),
          Question(id='q3', number=3, text='GIAHONG Một người kéo vali trượt đều trên sàn bằng lực kéo nằm ngang 60 N. Tính độ lớn lực ma sát theo đơn vị N.', correct_answer='60'),
          Question(id='q4', number=4, text='Vì sao xe dừng lại sau khi tắt máy?'), Question(id='q5', number=5, text='Một câu không tick, độ lớn lực ma sát là bao nhiêu?', correct_answer='1')]
    for q_ in qs[:4]:
        q_.clip = {'chon': True}
    return Document(title='Phiếu thử', grade=10, sections=[Section(id='s1', type='trac_nghiem_lua_chon', label='Lực ma sát', questions=qs[:1]), Section(id='s2', type='tra_loi_ngan', label='Lực ma sát', questions=qs[1:])]).to_dict()


d0 = de_thu()
d0['sections'][0]['questions'][0]['clip'] = {'chon': True, 'ma': m1, 'bai': 'L10-B18', 'bam': 'x'}
d1 = goi(f"/api/documents/{goi('/api/documents', d0)['id']}")
check('Lưu vào Thư viện rồi mở lại: còn đủ tick và mã', [q_.get('clip') for s_ in d1['content']['sections'] for q_ in s_['questions']] == [q_.get('clip') for s_ in d0['sections'] for q_ in s_['questions']], d1)
x = goi('/api/clip/xem', {'document': de_thu()})['cau']
check('xem trước: chỉ câu được tick, đúng thứ tự', [a['id'] for a in x] == ['q1', 'q2', 'q3', 'q4'])
check('câu đã có trong kho mang mã cũ; câu mới có mã dự kiến nối tiếp; câu chưa làm được nói lí do', x[0]['ma'] == m1 and x[0]['tt']['buoc'] == 'cho_duyet' and [x[1]['ma_moi'], x[2]['ma_moi']] == ['L10-B18-C004', 'L10-B18-C005'] and 'đáp số' in x[3]['loi'], x)
check('xem trước không ghi gì vào kho', K.so_ke_tiep('L10-B18') == 4)
check('danh sách bài, giá', goi('/api/clip/chung')['gia'] == .2 and len(goi('/api/clip/chung')['bai']) == 3)
check('không chọn bài: không viết', 'chưa chọn bài' in goi('/api/clip/viet', {'document': de_thu(), 'cau': [{'id': 'q2', 'bai': ''}]}).get('error', '') and K.so_ke_tiep('L10-B18') == 4)
db.update_settings({'claude_api_key': ''})
if not (get_settings().get('claude_api_key') or '').startswith('sk-ant'):
    check('chưa có khóa Claude: báo trước, không cấp mã', 'khóa Claude' in goi('/api/clip/viet', {'document': de_thu(), 'cau': [{'id': 'q2', 'bai': 'L10-B18'}]}).get('error', '') and K.so_ke_tiep('L10-B18') == 4)
db.update_settings({'claude_api_key': 'sk-ant-gia'})
if K.san_sang():
    print('  BỎ QUA phần chạy công cụ:', K.san_sang())
elif PHAN == '1':
    r = goi('/api/clip/viet', {'document': de_thu(), 'cau': [{'id': i, 'bai': 'L10-B18'} for i in ('q1', 'q2', 'q3', 'q4')]})
    check('viết: gắn mã từng câu; câu đã có kịch bản không viết lại; câu chưa làm được bị bỏ, nói lí do', r.get('viet') == ['L10-B18-C004', 'L10-B18-C005'] and {k: v['ma'] for k, v in r['gan'].items()} == {'q1': m1, 'q2': 'L10-B18-C004', 'q3': 'L10-B18-C005'} and [b['id'] for b in r['bo']] == ['q4'], r)
    check('đang viết: không nhận thêm đợt nữa', 'đợi xong' in goi('/api/clip/viet', {'document': de_thu(), 'cau': [{'id': 'q2', 'bai': 'L10-B18'}]}).get('error', ''))
    v = goi('/api/clip/viec')
    check('báo tiến độ từng câu', v['chay'] and [t['ma'] for t in v['cau']] == ['L10-B18-C004', 'L10-B18-C005'], v)
    for _ in range(80):
        v = goi('/api/clip/viec')
        if not v['chay']:
            break
        time.sleep(.25)
    tt = {t['ma']: t for t in v['cau']}
    check('một câu hỏng không kéo câu khác: câu kia vẫn xong', tt['L10-B18-C004']['buoc'] == 'cho_duyet' and tt['L10-B18-C005']['buoc'] == 'viet_hong' and 'quá tải' in tt['L10-B18-C005']['loi'], tt)
    c = goi('/api/clip/L10-B18-C004')
    check('chi tiết để duyệt: đủ cảnh, đáp án ba bên, điều AI nhắc, máy soát xong', len(c['canh']) == 7 and c['viet']['khop'] and c['viet']['giai_lai'] == '60 N' and 'mặt sàn' in c['viet']['nghi_van'] and c['soat']['xong'] and not c['soat']['loi'] and c['tt']['buoc'] == 'cho_duyet', c)
    nk = K.doc_json(K.thu_muc(m1) / 'nhat_ky_viet.json', [])[-1]
    check('nhật ký ghi tiền từng câu; lượt đầu sai chữ số thì AI sửa', [len(z['lich_su_loi']) for z in nk['cau'] if 'lich_su_loi' in z] == [2] and nk['usd'] > 0 and v['usd'] > 0, nk)
    check('lời đọc không nhắc số câu', not re.search(r'câu (?:một|hai|bảy|\d)', c['kich_ban'], re.I))
    r = goi('/api/clip/L10-B18-C004/sua', {'bam': c['bam'], 'dong': c['canh'][1]['cau'][0]['dong'], 'chu': 'Điểm mấu chốt là gia tốc bằng 0.'})
    check('sửa lời có chữ số: lưu, máy soát báo ngay', len(r['soat']['loi']) == 1 and r['soat']['xong'] and not r['hinh_cu'] or r.get('hinh_cu') is True and len(r['soat']['loi']) == 1, r.get('soat'))
    r2 = goi('/api/clip/L10-B18-C004/sua', {'bam': c['bam'], 'dong': 1, 'chu': 'x'})
    check('sửa bằng bản cũ: từ chối', 'đổi ở chỗ khác' in r2.get('error', ''))
    r = goi('/api/clip/L10-B18-C004/duyet', {'bam': r['bam']})
    check('duyệt qua đường dẫn', r['tt']['buoc'] == 'da_duyet')
    vb = goi('/api/clip/L10-B18-C004')['kich_ban']
    r = goi('/api/clip/L10-B18-C004/sua', {'bam': r['bam'], 'kich_ban': vb.replace('// DAP_AN: 60 N', '// DAP_AN: 45 N')})
    check('sửa đáp án trong kịch bản: không còn báo ba bên khớp', r['viet']['khop'] is False and r['viet']['kich_ban'] == '45 N' and r['tt']['buoc'] == 'da_sua', r['viet'])
    r = goi('/api/clip/L10-B18-C004/sua', {'bam': r['bam'], 'kich_ban': vb})
    check('trả lại như cũ: lại báo khớp', r['viet']['khop'] is True, r['viet'])
    n0 = K.so_ke_tiep('L10-B18')
    r = goi('/api/clip/viet', {'document': de_thu(), 'cau': [{'id': 'q3', 'bai': 'L10-B18'}]})
    check('câu viết hỏng: viết lại dùng đúng mã cũ', r['viet'] == ['L10-B18-C005'] and K.so_ke_tiep('L10-B18') == n0, r)
    while goi('/api/clip/viec')['chay']:
        time.sleep(.2)
    d2 = de_thu()
    d2['sections'][0]['questions'][0]['text'] = d2['sections'][0]['questions'][0]['text'].replace('$60', '$45')
    d2['sections'][0]['questions'][0]['clip'] = {'chon': True, 'ma': m1, 'bai': 'L10-B18', 'bam': K.bam(e1)}
    y = goi('/api/clip/xem', {'document': d2, 'cau': ['q1']})['cau'][0]
    check('sửa số liệu của câu đã có clip: gỡ clip, bắt Thầy chọn', not y['ma'] and y['da_sua'] == {'ma': m1, 'ly_do': 'chỉ khác số liệu: 60 → 45'}, y)
    r = goi('/api/clip/viet', {'document': d2, 'cau': [{'id': 'q1', 'bai': 'L10-B18', 'dung': m1}]})
    d2['sections'][0]['questions'][0]['clip'] = {'chon': True, **r['gan']['q1']}
    check('Thầy chọn vẫn dùng clip cũ: nhớ lựa chọn, không viết gì', not r['viet'] and goi('/api/clip/xem', {'document': d2, 'cau': ['q1']})['cau'][0]['ma'] == m1)
    qh = Question(id='h', number=1, text='GIAHETTIEN Một người kéo xe trượt đều bằng lực 60 N. Tính lực ma sát.', correct_answer='60', clip={'chon': True})
    qs = [qh] + [Question(id=f'h{i}', number=i, text=f'Một người kéo xe thứ {i} trượt đều trên sàn bằng lực {i}7 N. Tính độ lớn lực ma sát.', correct_answer='1', clip={'chon': True}) for i in range(2, 5)]
    d3 = Document(title='Hết tiền', grade=10, sections=[Section(type='tra_loi_ngan', label='Ma sát', questions=qs)]).to_dict()
    r = goi('/api/clip/viet', {'document': d3, 'cau': [{'id': q_.id, 'bai': 'L10-B18'} for q_ in qs]})
    while goi('/api/clip/viec')['chay']:
        time.sleep(.2)
    v = goi('/api/clip/viec')
    check('khóa hết tiền: thôi ngay, câu nào cũng nói rõ lí do, không tốn thêm', all('hết tiền' in t['loi'] for t in v['cau']) and v['usd'] == 0, v)
    ma4 = v['cau'][1]['ma']
    check('mở câu chưa có kịch bản: không vỡ, hiện đề và lí do', goi('/api/clip/' + ma4)['canh'] == [] and 'hết tiền' in goi('/api/clip/' + ma4)['tt']['loi'])
    kh = goi('/api/clip/kho')['cau']
    check('cả kho: câu chờ Thầy đứng trước', len(kh) == len(K.moi_cau()) and kh[0]['buoc'] in ('cho_duyet', 'da_sua'), [t['buoc'] for t in kh][:4])
    vb = K.doc_kich_ban('L10-B18-C004')
    db.update_settings({'claude_api_key': 'khong-phai-khoa'})
    r = goi('/api/clip/L10-B18-C004/viet-lai', {})
    check('viết lại mà chưa có khóa: báo, kịch bản cũ còn nguyên', 'khóa Claude' in r.get('error', '') and K.doc_kich_ban('L10-B18-C004') == vb, r)
    db.update_settings({'claude_api_key': 'sk-ant-gia'})
    r = goi('/api/clip/L10-B18-C004/viet-lai', {})
    b4 = K.bam_kich_ban(vb)
    check('đang viết lại: bản cũ còn trên đĩa, nhưng chưa cho sửa, cho duyệt', r['tt']['buoc'] == 'dang_viet' and 'bam' not in r and K.doc_kich_ban('L10-B18-C004') == vb and
          all('đang viết' in goi('/api/clip/L10-B18-C004/' + u, b_).get('error', '') for u, b_ in (('duyet', {'bam': b4}), ('sua', {'bam': b4, 'kich_ban': 'x'}))), r)
    goi('/api/clip/dung-viec', {})
    while goi('/api/clip/viec')['chay']:
        time.sleep(.2)
    t = K.tinh_trang('L10-B18-C004')
    check('viết lại mà dừng giữa chừng: bản cũ và dấu duyệt còn nguyên, nói rõ', t['buoc'] == 'da_duyet' and t['lai_hong'] and 'giữ nguyên bản cũ' in t['loi'] and K.doc_kich_ban('L10-B18-C004') == vb, t)
    goi('/api/clip/L10-B18-C004/viet-lai', {})
    while goi('/api/clip/viec')['chay']:
        time.sleep(.2)
    c = goi('/api/clip/L10-B18-C004')
    check('viết lại xong: bản mới chờ Thầy duyệt, bản cũ được cất', c['tt']['buoc'] == 'da_sua' and not c['tt']['loi'] and c['kich_ban'] != vb and c['co_ban_truoc'] and K._ban_truoc('L10-B18-C004') == vb, c['tt'])
    f_, that_ = K.thu_muc('L10-B18-C004') / 'trang_thai_viet.json', C._dang_viet
    cu_ = K.doc_json(f_, {})
    K.ghi_json(f_, {**cu_, 'L10-B18-C004': {'trang_thai': 'chup', 'luc': time.strftime('%Y-%m-%d %H:%M:%S')}})
    C._dang_viet = lambda: ['L10-B18-C004']
    r = goi('/api/clip/L10-B18-C004')
    C._dang_viet = that_
    K.ghi_json(f_, cu_)
    check('mở clip đúng lúc tiến trình viết đang chụp: xem và sửa được, giao diện biết để chờ hình', r.get('bam') == c['bam'] and r['chup'] == 'dang' and goi('/api/clip/L10-B18-C004')['chup'] == '', (r.get('chup'), r['tt']))
    r = goi('/api/clip/L10-B18-C004/sua', {'bam': c['bam'], 'truoc': True})
    r2 = goi('/api/clip/L10-B18-C004/sua', {'bam': r['bam'], 'truoc': True})
    check('lấy lại bản trước: đúng bản đã duyệt; bấm lần nữa về bản mới', r['kich_ban'] == vb and r['tt']['buoc'] == 'da_duyet' and r2['kich_ban'] == c['kich_ban'], (r.get('tt'), r2.get('tt')))
elif PHAN in '34':
    TINH = True
    C._lenh_dung = lambda ds: [str(K.python_studio()), '-X', 'utf8', '-u', os.path.join(APP, 'test_data', 'clip_bai', 'dung_gia.py'), '--kho', '--lai', *(['--doc'] if K.khung_doc() else []), *ds]
    goc, mo_ra = K.kho(), []
    os.startfile = mo_ra.append
    os.environ['CLIP_DEM_NGUOC'] = '60'

    def kich_ban(ma, them='', duyet=True):
        vb = KB.replace('Câu đọc thứ hai.', f'Câu đọc của {ma}. {"Một câu dài thêm. " * 12}').replace('// DAP_AN: A', f'// DAP_AN: A {them}')
        K.ghi_tep(K.thu_muc(ma) / f'{ma}.txt', vb)
        if duyet:
            f_ = K.thu_muc(ma) / 'duyet.json'
            K.ghi_json(f_, {**K.doc_json(f_, {}), ma: {'bam': K.bam_kich_ban(vb)}})
        return ma

    def doi(dk, giay=40):
        """Hỏi máy chủ như giao diện tới khi được; trả lần hỏi cuối."""
        het = time.time() + giay
        while time.time() < het:
            x = goi('/api/clip/kho')
            x['tt'] = {t['ma']: t for t in x['cau']}
            if dk(x):
                return x
            time.sleep(.06)
        raise TimeoutError(json.dumps(x, ensure_ascii=False)[:900])
    xong = lambda x: not x['lo']['chay']                                      # noqa: E731
    d_ = [K.them_cau(b, {**e1, 'de': f'Đề để dựng video số {i} nói về {i * 13} N.\nA. {i}\nB. 2\nC. 3\nD. 4'}, 'Phiếu dựng') for i, b in enumerate(('L10-B18', 'L10-B18', 'L11-B24', 'L10-B18', 'L10-B18'))]
    a, b, c, h, g = d_
    for ma, them, dy in ((a, 'GIALA', True), (b, '', True), (c, '', True), (h, 'GIADUNG', True), (g, '', False)):
        kich_ban(ma, them, dy)
    if PHAN == '3':
        x = goi('/api/clip/kho')
        check('chưa dựng lô nào: không báo gì', x['lo']['chay'] is False and x['lo']['ma'] == [] and 'ket_qua' not in x['lo'] and isinstance(x['lo']['pin'], bool), x['lo'])
        r = goi('/api/clip/lo', {'ma': [a, g]})
        check('có câu chưa duyệt: không dựng gì, nói rõ câu nào', g in r.get('error', '') and a not in r['error'] and not (goc / '_viec_dung.json').exists(), r)
        check('không chọn câu nào, mã lạ: từ chối', 'chưa chọn' in goi('/api/clip/lo', {'ma': []}).get('error', '') and goi('/api/clip/lo', {'ma': ['L10-B18-C999']}).get('error') and goi('/api/clip/lo', {'ma': ['../x']}).get('error'))
        os.environ['DUNG_GIA_CHO'] = '.05'
        t0, r = time.time(), goi('/api/clip/lo', {'ma': [a, b, c, h, a]})
        t_ = {t['ma']: t for t in r['cau']}
        check('bấm Dựng: trả lời ngay, cả bốn câu chờ tới lượt', time.time() - t0 < 3 and r['lo']['chay'] and r['lo']['ma'] == [a, b, c, h] and [t_[m]['buoc'] + t_[m]['dung'] for m in (a, b, c, h)] == ['dang_dungcho'] * 4 and r['lo']['tat_may'] is False, r['lo'])
        check('đang dựng: không nhận lô nữa', 'đợi xong' in goi('/api/clip/lo', {'ma': [b]}).get('error', ''))
        thay = set()

        def nhin(x):
            thay.update((t['ma'], t.get('dung'), t.get('dung') == 'dung' and t['pct'] > 0) for t in x['cau'])
            return xong(x)
        x = doi(nhin)
        check('từng câu đi qua: tạo giọng, có giọng, dựng hình có phần trăm', {(m, s, s == 'dung') for m in (a, b, c, h) for s in ('giong', 'dung')} <= thay and any(s == 'co_giong' for _, s, _ in thay), sorted(map(str, thay)))
        t = x['tt']
        check('xong lô: ba video ở đúng thư mục bài, câu hỏng nói lí do', [t[m]['buoc'] for m in (a, b, c, h)] == ['da_dung'] * 3 + ['dung_hong'] and t[h]['loi'] == 'dựng hình lỗi' and all(K.tep_video(m).is_file() for m in (a, b, c)) and
              [x['lo'].get(k) for k in ('xong', 'hong')] == [3, 1] and [x['lo']['ket_qua'][k] for k in ('xong', 'tong')] == [3, 4], (x['lo'], [t[m] for m in (a, h)]))
        check('điều máy thấy lạ hiện ở đúng câu; độ dài, dung lượng', t[a]['la'] == ['Im lặng 6 giây ở phút 0:29'] and t[b]['la'] == [] and t[b]['dai'] > 10 and t[b]['mb'] == 1, t[a])
        check('nhãn trên thẻ câu, ngăn phải lấy cùng tình trạng', goi('/api/clip/' + b)['tt']['buoc'] == 'da_dung' and goi('/api/clip/' + h)['tt']['loi'] == 'dựng hình lỗi')
        r = CL.get(f'/api/clip/{b}/video', headers={'Range': 'bytes=100-199'})
        check('mở video: tua được, câu chưa có thì 404', (r.status_code, len(r.data), r.mimetype) == (206, 100, 'video/mp4') and r.data == K.tep_video(b).read_bytes()[100:200] and [CL.get(f'/api/clip/{m}/video').status_code for m in (h, 'L10-B18-C999', 'L12-B01-C001')] == [404] * 3)
        r.close()
        r = CL.get(f'/api/clip/{b}/video', buffered=False)                         # thẻ trình duyệt phát dở rồi để đó: chưa nhận hết, chưa đóng
        f_, moi_ = K.tep_video(b), K.tep_video(b).with_name('_moi.mp4')
        shutil.copy2(f_, moi_)
        try:
            os.replace(moi_, f_)
            thay_duoc = True
        except PermissionError:
            thay_duoc = False
        check('đang mở video mà dựng lại: máy chủ không giữ tệp cũ', r.status_code == 200 and thay_duoc)
        r.close()
        moi_.unlink(missing_ok=True)
        goi('/api/clip/lo/thu-muc', {'ma': [a, b]}), goi('/api/clip/lo/thu-muc', {'ma': [a, c]})
        check('mở thư mục: một bài thì mở thư mục video của bài, nhiều bài thì mở gốc kho', mo_ra == [str(K.thu_muc(a) / 'video'), str(goc)], mo_ra)

        # khung dọc 9:16: bộ video riêng, không đụng bản ngang
        ngang = K.tep_video(b).read_bytes()
        t = {t['ma']: t for t in goi('/api/clip/kho?khung=doc')['cau']}
        check('xem khung dọc: câu đã có bản ngang vẫn là chưa có video dọc', t[b]['buoc'] == t[a]['buoc'] == 'da_duyet' and not t[b].get('mat_so') and CL.get(f'/api/clip/{b}/video?khung=doc').status_code == 404, t[b])
        r = goi('/api/clip/lo?khung=doc', {'ma': [b]})
        n_ = {t['ma']: t for t in goi('/api/clip/kho')['cau']}
        check('dựng khung dọc: lô ghi là dọc, bản ngang không hiện đang dựng', r['lo']['doc'] is True and next(t for t in r['cau'] if t['ma'] == b)['buoc'] == 'dang_dung' and n_[b]['buoc'] == 'da_dung', (r['lo'], n_[b]))
        x = doi(xong)
        t = {t['ma']: t for t in goi('/api/clip/kho?khung=doc')['cau']}
        r = CL.get(f'/api/clip/{b}/video?khung=doc')
        check('dọc xong: video ở thư mục riêng, đếm đúng, bản ngang còn nguyên từng byte', t[b]['buoc'] == 'da_dung' and x['lo']['ket_qua']['xong'] == 1 and x['lo']['xong'] == 1 and r.status_code == 200 and
              (K.thu_muc(b) / 'video_doc' / f'{b}.mp4').is_file() and K.tep_video(b) == K.thu_muc(b) / 'video' / f'{b}.mp4' and K.tep_video(b).read_bytes() == ngang and x['tt'][b]['buoc'] == 'da_dung', (t[b], x['lo']))
        r.close()
        goi('/api/clip/lo/thu-muc?khung=doc', {'ma': [b]})
        check('mở thư mục ở khung dọc', mo_ra[-1] == str(K.thu_muc(b) / 'video_doc'), mo_ra[-1])

        kich_ban(a, 'GIALA GIADUNG')                                             # dựng lại mà hỏng: của bản kịch bản mới
        goi('/api/clip/lo', {'ma': [a]})
        x = doi(xong)
        check('sửa lời, duyệt lại, dựng lại mà hỏng: không nhận video của bản cũ', x['tt'][a]['buoc'] == 'dung_hong', x['tt'][a])
        vb_ = K.doc_kich_ban(b)
        f_ = K.thu_muc(b) / 'trang_thai_dung.json'
        K.ghi_json(f_, {**K.doc_json(f_, {}), b: {**K.doc_json(f_, {})[b], 'trang_thai': 'hong', 'loi': 'thử'}})
        t = K.tinh_trang(b)
        check('dựng lại đúng bản đó mà hỏng: video cũ vẫn dùng được, nói rõ', t['buoc'] == 'da_dung' and 'Video cũ vẫn còn' in t['loi_dung'], t)

        # dừng giữa chừng
        os.environ['DUNG_GIA_CHO'] = '.12'
        for m in (h, c):
            kich_ban(m, 'bản mới')
        goi('/api/clip/lo', {'ma': [b, h, c], 'tat_may': True})
        x = doi(lambda x: x['tt'][b].get('dung') == 'dung')
        r = goi('/api/clip/lo/thoi', {})
        check('dừng sau câu này: bỏ luôn việc tắt máy', r['lo']['dung'] == 'cau' and not r['lo']['tat_may'], r['lo'])
        x = doi(xong)
        check('làm nốt hai câu đang dựng, câu thứ ba để lần sau; bấm Dừng thì không tắt máy', [x['tt'][m]['buoc'] for m in (b, h, c)] == ['da_dung', 'da_dung', 'da_duyet'] and x['lo']['ket_qua']['xong'] == 2 and 'dở' in x['tt'][c]['chu'] and not (goc / '_da_tat_may').exists() and not (goc / '_tat_may').exists(), x['lo'])
        goi('/api/clip/lo', {'ma': [c, b]})
        doi(lambda x: x['tt'][c].get('dung') == 'dung')
        t0, r = time.time(), goi('/api/clip/lo/thoi', {'ngay': True})
        x = doi(xong)
        check('dừng ngay: thôi trong vài giây; câu đang dựng lại vẫn còn video cũ', time.time() - t0 < 4 and r['lo']['dung'] == 'ngay' and x['tt'][b]['buoc'] == 'da_dung' and x['tt'][c]['buoc'] == 'da_duyet', (time.time() - t0, x['tt'][b]))
    else:
        # tắt máy khi xong
        os.environ['DUNG_GIA_CHO'] = '.02'
        goi('/api/clip/lo', {'ma': [c]})
        r = goi('/api/clip/lo/tat-may', {'bat': True})
        x = doi(lambda x: x['lo'].get('con') is not None)
        check('bật Tắt máy lúc đang dựng: xong thì đếm ngược, video đã có', r['lo']['tat_may'] and 50 < x['lo']['con'] <= 60 and x['tt'][c]['buoc'] == 'da_dung', x['lo'])
        goi('/api/clip/lo/tat-may', {'bat': False})
        x = doi(xong)
        check('bấm Không tắt máy trong app: thôi ngay', not (goc / '_da_tat_may').exists() and x['lo']['ket_qua']['xong'] == 1, x['lo'])
        check('không có lô nào chạy thì ô Tắt máy không để lại dấu cho lô sau', goi('/api/clip/lo/tat-may', {'bat': True})['lo']['chay'] is False and not (goc / '_tat_may').exists())
        os.environ['CLIP_DEM_NGUOC'] = '1.5'
        goi('/api/clip/lo', {'ma': [c], 'tat_may': True})
        doi(xong)
        check('hết giờ: tắt máy (đồ giả ghi dấu)', (goc / '_da_tat_may').exists())

        # sửa lời lúc đang dựng; tiến trình dựng bị đóng ngang
        os.environ['DUNG_GIA_CHO'] = '.2'
        goi('/api/clip/lo', {'ma': [b, c]})
        doi(lambda x: x['tt'][b].get('dung') in ('giong', 'co_giong', 'dung'))      # giọng còn từ lô trước thì bước tạo giọng qua trong chớp mắt
        kich_ban(b, 'sửa', duyet=False)
        check('đang dựng mà sửa lời: báo cần duyệt lại', K.tinh_trang(b)['buoc'] == 'da_sua')
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(K.doc_json(goc / '_viec_dung.json', {})['pid'])], capture_output=True)
        x = doi(xong)
        check('máy tắt ngang: không kẹt ở "đang dựng", nói bị ngắt, câu dở dựng tiếp được', 'ket_qua' in x['lo'] and x['lo']['ket_qua'].get('ngat') and x['tt'][c]['buoc'] in ('da_dung', 'da_duyet') and not K.lo_dang_dung(), (x['lo'], x['tt'][c]))
        lenh_gia, C._lenh_dung = C._lenh_dung, lambda ds: [sys.executable, '-X', 'utf8', '-c', 'raise ModuleNotFoundError("thiếu gói")']
        goi('/api/clip/lo', {'ma': [c]})
        x = doi(xong)
        check('công cụ dựng không chạy nổi: nói lỗi của nó', 'thiếu gói' in x['lo']['ket_qua']['ngat'], x['lo'])
        lo = []
        for dong in ('Dang nap VieNeu-TTS (lan dau ~3-5 giay)...', '[ 57s] L10-B18-C001: {}', '', 'Đang có một bản khác dựng video, đợi bản đó xong rồi chạy lại.', 'json.decoder.JSONDecodeError: Expecting value'):
            (goc / '_viec_dung.log').write_text(dong + '\n', encoding='utf-8')
            lo.append(C._vi_sao_ngat()[:12])
        check('bị ngắt: chỉ nêu dòng cuối nhật ký khi nó là lí do', lo == ['', '', '', 'Đang có một ', 'json.decoder'], lo)
        K.ghi_json(goc / '_viec_dung.json', {'pid': 4, 'tao': None, 'luc': '2026', 'ma': [c]})
        check('tiến trình chết trước khi kịp ghi giờ tạo: không coi là đang chạy', C.viec_dang_chay('dung')['chay'] is False and K.lo_dang_dung() == {})

        # Dừng rồi tick lại; lô của dòng lệnh; lệnh tắt máy bị giữ lại; sổ hỏng ruột
        C._lenh_dung = lenh_gia
        os.environ.update(DUNG_GIA_CHO='.05', CLIP_DEM_NGUOC='60')
        (goc / '_da_tat_may').unlink(missing_ok=True)
        kich_ban(b)
        goi('/api/clip/lo', {'ma': [b, c], 'tat_may': True})
        doi(lambda x: x['tt'][b].get('dung') == 'dung')
        r, r2 = goi('/api/clip/lo/thoi', {})['lo'], goi('/api/clip/lo/tat-may', {'bat': True})['lo']
        x = doi(lambda x: x['lo'].get('con') is not None or not x['lo']['chay'])
        check('bấm Dừng thì bỏ việc tắt máy; tick lại sau đó thì vẫn đếm ngược', (r['dung'], r['tat_may'], r2['dung'], r2['tat_may'], x['lo'].get('con') is not None) == ('cau', False, 'cau', True, True), (r, r2, x['lo']))
        goi('/api/clip/lo/tat-may', {'bat': False})
        x = doi(xong)
        check('đổi ý lúc đang đếm: thôi, không coi là hỏng', not (goc / '_da_tat_may').exists() and not x['lo']['ket_qua'].get('khong_tat'), x['lo'])
        khoa, viec_cu = K.chung().giu_khoa(goc / '_khoa_dung'), (goc / '_viec_dung.json').read_bytes()
        r = goi('/api/clip/lo', {'ma': [c], 'tat_may': True})
        khoa.close()
        check('lô chạy bằng dòng lệnh đang giữ khoá: từ chối, không đặt dấu tắt máy cho lô đó', 'bản khác' in r.get('error', '') and not (goc / '_tat_may').exists() and (goc / '_viec_dung.json').read_bytes() == viec_cu, r)
        kq_, sinh_, noi = goc / '_ket_qua_dung.json', C._SINH, []
        for goi_tat, sinh in ((200, 1000), (200, 100), (30, 1000)):                 # app mở trước lúc gọi lệnh; app mở lại sau đó (máy đã tắt thật); mới gọi xong
            K.ghi_json(kq_, {'xong': 1, 'tong': 1, 'giay': 5, 'goi_tat': time.time() - goi_tat})
            C._SINH = time.time() - sinh
            noi.append('Word' in goi('/api/clip/kho')['lo']['ket_qua'].get('khong_tat', ''))
        C._SINH = sinh_
        check('Windows nhận lệnh mà máy vẫn chạy: nói vì sao; máy đã tắt rồi mở lại thì không nói', noi == [True, False, False] and time.time() - 3600 < sinh_ < time.time(), (noi, sinh_))
        f_ = K.thu_muc(b) / 'trang_thai_viet.json'
        x, cu_ = doi(xong), K.doc_json(f_, {})
        K.ghi_json(f_, {**cu_, b: {'trang_thai': 'hong', 'loi': 'thử', 'luc': time.strftime('%Y-%m-%d %H:%M:%S')}})
        t = K.tinh_trang(b)
        check('AI viết lại hỏng: không phải lỗi của lần dựng, bước 3 không mời dựng lại', t['buoc'] == 'da_dung' and 'viết lại' in t['loi'] and 'loi_dung' not in t, t)
        K.ghi_json(f_, cu_)
        so_, duyet_ = K.thu_muc(b) / 'trang_thai_dung.json', K.thu_muc(b) / 'duyet.json'
        cu_so, cu_duyet = so_.read_bytes(), duyet_.read_bytes()
        so_.write_bytes(bytes(400))
        t = {t['ma']: t for t in goi('/api/clip/kho')['cau']}
        check('sổ trạng thái dựng hỏng ruột: kho vẫn mở được, nói là mất sổ, mở xem được video cũ', t[b]['buoc'] == 'da_duyet' and t[b]['mat_so'] and 'mất sổ' in t[b]['chu'] and CL.get(f'/api/clip/{b}/video').status_code == 200, t[b])
        so_.write_bytes(cu_so)
        for f_ in (K.thu_muc(b) / '_soat' / f'{b}.json', K.thu_muc(b) / 'nhat_ky_viet.json'):
            cu_ = f_.read_bytes() if f_.is_file() else None
            f_.parent.mkdir(exist_ok=True)
            f_.write_bytes(bytes(400))
            r, r2 = goi('/api/clip/' + b), goi('/api/clip/chung')
            check(f'sổ {f_.parent.name}/{f_.name} hỏng ruột: vẫn mở được clip, vẫn xem được giá', r.get('ma') == b and r2.get('gia', 0) > 0 and 'error' not in r2, (r.get('error'), r2.get('error')))
            f_.unlink() if cu_ is None else f_.write_bytes(cu_)
        r = goi('/api/clip/lo')
        check('chỉ hỏi lô, không đọc cả kho', r['chay'] is False and r['ma'] and 'cau' not in r, r)
        duyet_.write_bytes(bytes(400))
        r = goi('/api/clip/kho')
        check('dấu duyệt hỏng ruột: báo tên tệp, không lẳng lặng coi như chưa duyệt', 'duyet.json' in r.get('error', '') and 'hỏng' in r['error'], r)
        duyet_.write_bytes(cu_duyet)
        thu_tu, ep_, doi_ = [], os.fsync, os.replace
        os.fsync, os.replace = lambda n: thu_tu.append('ép') or ep_(n), lambda x_, y_: thu_tu.append('đổi tên') or doi_(x_, y_)
        K.ghi_tep(goc / '_thu.txt', 'a')
        os.fsync, os.replace = ep_, doi_
        check('ghi tệp: ép xuống đĩa rồi mới đổi tên', thu_tu == ['ép', 'đổi tên'] and (goc / '_thu.txt').read_text() == 'a', thu_tu)
else:
    TINH = True
    qh = Question(id='s1', number=1, text='GIASUAHONG Một người kéo xe trượt đều bằng lực 60 N. Tính lực ma sát.', correct_answer='60', clip={'chon': True})
    d4 = Document(title='Sửa hỏng', grade=10, sections=[Section(type='tra_loi_ngan', label='Ma sát', questions=[qh])]).to_dict()
    ma5 = goi('/api/clip/viet', {'document': d4, 'cau': [{'id': 's1', 'bai': 'L10-B18'}]})['gan']['s1']['ma']
    while goi('/api/clip/viec')['chay']:
        time.sleep(.2)
    c = goi('/api/clip/' + ma5)
    check('lượt AI sửa gặp lỗi: giữ bản nháp đã trả tiền, nói chỗ còn lại', c['tt']['buoc'] == 'cho_duyet' and len(c['canh']) == 7 and any('chữ số' in t for t in c['soat']['loi']) and c['viet']['giai_lai'] == '60 N' and 'quá tải' in c['viet']['sua_hong'], (c['tt'], c['soat'], c['viet']))
    cu_soat, C.soat = C.soat, lambda ma: (_ for _ in ()).throw(ValueError('Máy soát bị lỗi: thử'))
    r = goi(f'/api/clip/{ma5}/sua', {'bam': c['bam'], 'dong': c['canh'][0]['cau'][0]['dong'], 'chu': 'Chào các em.'})
    check('máy soát trục trặc sau khi lưu: màn hình vẫn đúng với tệp, chưa cho duyệt', r['kich_ban'] == K.doc_kich_ban(ma5) and 'Chào các em.\n' in r['kich_ban'] and r['soat']['hong'] and r['soat']['loi'] == ['Máy soát bị lỗi: thử'], r.get('soat') or r)
    C.soat = cu_soat
    check('máy soát chạy lại được: bấm Duyệt thì soát lại rồi duyệt', goi(f'/api/clip/{ma5}/duyet', {'bam': r['bam']})['tt']['buoc'] == 'da_duyet')
    f_ = K.thu_muc(ma5) / 'trang_thai_viet.json'
    K.ghi_json(f_, {**K.doc_json(f_, {}), ma5: {'trang_thai': 'xong', 'loi': 'Chưa chụp được hình từng cảnh: thử'}})
    check('lần chụp đầu hỏng: nói lí do ngay', 'Chưa chụp được' in goi('/api/clip/' + ma5)['tt']['loi'] and goi('/api/clip/' + ma5)['co_hinh'] is False)
    # đáp án trong tài liệu sai, Thầy sửa sau khi AI đã viết
    qh = Question(id='d1', number=9, text='Một người đẩy thùng hàng trượt đều trên sàn bằng lực ngang 60 N. Tính độ lớn lực ma sát theo đơn vị N.', correct_answer='30', ai_solution='Đáp số: 30', clip={'chon': True})
    d5 = lambda dap: Document(title='Đáp án sai', grade=10, sections=[Section(type='tra_loi_ngan', label='Ma sát', questions=[dataclasses.replace(qh, correct_answer=dap, ai_solution=f'Lực ma sát bằng lực đẩy. Đáp số: {dap}')])]).to_dict()      # noqa: E731
    gan = goi('/api/clip/viet', {'document': d5('30'), 'cau': [{'id': 'd1', 'bai': 'L10-B18'}]})['gan']['d1']
    ma6, qh.clip = gan['ma'], {'chon': True, **gan}
    while goi('/api/clip/viec')['chay']:
        time.sleep(.2)
    v1, c = goi('/api/clip/viec'), goi('/api/clip/' + ma6)
    check('phiếu ghi sai đáp án: báo lệch, nêu cả ba', c['viet'] == {'phieu': '30', 'kich_ban': '60 N', 'giai_lai': '60 N', 'khop': False, 'nghi_van': 'đề không nói mặt sàn ngang', 'sua_hong': ''}, c['viet'])
    x = goi('/api/clip/xem', {'document': d5('60')})['cau'][0]
    check('Thầy sửa đáp án trong tài liệu: vẫn là clip đó, nhắc hai đáp án khác nhau', x['ma'] == ma6 and x['lech_dap'] == '30' and x['dap_an'] == '60', x)
    r = goi(f'/api/clip/{ma6}/dap-an', {'document': d5('60'), 'id': 'd1'})
    check('lấy đáp án của tài liệu: khớp ngay, kịch bản không đổi, lần viết lại nhận lời giải mới', r['viet']['khop'] is True and r['bam'] == c['bam'] and K.cau(ma6)['giai'].endswith('60') and 'lech_dap' not in goi('/api/clip/xem', {'document': d5('60')})['cau'][0], r['viet'])
    d6 = d5('60')
    d6['sections'][0]['questions'][0]['text'] = d6['sections'][0]['questions'][0]['text'].replace('60 N', '45 N')
    check('đề đã khác thì không chép đáp án sang', 'khác đề' in goi(f'/api/clip/{ma6}/dap-an', {'document': d6, 'id': 'd1'}).get('error', ''))
    goi(f'/api/clip/{ma6}/viet-lai', {})
    dang = goi('/api/clip/dung-viec', {})
    while goi('/api/clip/viec')['chay']:
        time.sleep(.2)
    v2 = goi('/api/clip/viec')
    check('hai lần viết sát nhau: tiền chỉ tính lần này; đang dừng thì nói đang dừng', v1['usd'] > 0 and v2['usd'] == 0 and dang['dung'] is True and v2['dung'] is False, (v1['usd'], v2))
    check('sửa câu đọc mà dòng trên màn hình đã lệch: từ chối, không đè câu khác', 'đổi ở chỗ khác' in goi(f'/api/clip/{ma6}/sua', {'bam': c['bam'], 'dong': c['canh'][1]['cau'][0]['dong'], 'cu': c['canh'][0]['cau'][0]['chu'], 'chu': 'Câu khác.'}).get('error', '') and
          goi(f'/api/clip/{ma6}/sua', {'bam': c['bam'], 'dong': c['canh'][0]['cau'][0]['dong'], 'cu': c['canh'][0]['cau'][0]['chu'], 'chu': 'Chào  các em nhé.'})['canh'][0]['cau'][0]['chu'] == 'Chào các em nhé.')
    vb = K.doc_kich_ban(ma6)
    check('tệp có dấu BOM (Notepad): lưu lại thì bỏ đi', '\ufeff' not in goi(f'/api/clip/{ma6}/sua', {'bam': K.bam_kich_ban(vb), 'kich_ban': '\ufeff' + vb})['kich_ban'] and K.doc_kich_ban(ma6) == vb)

    # câu viết hỏng, Thầy sửa đáp án rồi bấm Viết: cùng mã, AI nhận đáp án mới
    qh = Question(id='f1', number=3, text='GIAHONG Một người kéo thùng gỗ trượt đều bằng lực 60 N. Tính độ lớn lực ma sát theo đơn vị N.', correct_answer='30', clip={'chon': True})
    d7 = lambda: Document(title='Hỏng', grade=10, sections=[Section(type='tra_loi_ngan', label='Ma sát', questions=[qh])]).to_dict()      # noqa: E731
    ma7 = goi('/api/clip/viet', {'document': d7(), 'cau': [{'id': 'f1', 'bai': 'L10-B18'}]})['gan']['f1']
    while goi('/api/clip/viec')['chay']:
        time.sleep(.2)
    qh.clip, qh.correct_answer, n0 = {'chon': True, **ma7}, '60', K.so_ke_tiep('L10-B18')
    r = goi('/api/clip/viet', {'document': d7(), 'cau': [{'id': 'f1', 'bai': 'L10-B18'}]})
    check('viết hỏng, sửa đáp án, viết lại: cùng mã, đáp án mới', r['viet'] == [ma7['ma']] and K.cau(ma7['ma'])['dap_an'] == '60' and K.so_ke_tiep('L10-B18') == n0, r)
    while goi('/api/clip/viec')['chay']:
        time.sleep(.2)

    # tắt máy giữa chừng: đi tiếp từ bản nháp đã trả tiền
    sys.path.insert(0, os.path.join(APP, 'test_data', 'clip_bai'))
    import viet_gia as VG
    tm = Path(TMP) / 'giua_chung'
    tm.mkdir()
    qn = {**K.cau(ma6), 'ma': 'L10-B18-C901', 'de': 'Một người đẩy tủ lạnh trượt đều bằng lực 60 N. Tính lực ma sát.'}
    K.ghi_json(tm / 'de.json', {'cau': [qn]})
    soat_that = VG.viet.soat

    def tat_may(*_):
        raise KeyboardInterrupt
    VG.viet.soat = tat_may
    try:
        VG.viet.lam(qn, tm, 'x', '')
    except KeyboardInterrupt:
        pass
    VG.viet.soat = soat_that
    nho = K.doc_json(tm / '_nhap' / 'L10-B18-C901.json', {})
    kq = VG.viet.lam(qn, tm, 'x', '')
    check('tắt máy giữa chừng: đi tiếp từ bản nháp, không trả tiền viết lần nữa, tiền cộng đủ', nho.get('usd', 0) > 0 and VG.LAN[qn['de']] == 2 and kq['usd'] > nho['usd'] * 2 and (tm / 'L10-B18-C901.txt').is_file() and not list((tm / '_nhap').iterdir()), (nho, VG.LAN[qn['de']], kq['usd']))
check('mã không có trong kho: báo rõ', 'Không thấy clip' in goi('/api/clip/L10-B18-C999').get('error', '') and 'không hợp lệ' in goi('/api/clip/L10-B18-Cx').get('error', ''))
check('đường dẫn hình: chỉ hình của clip', [CL.get(f'/api/clip/anh/{m1}/{t}').status_code for t in ('de.json', '..%5C..%5Cde.json', f'{m1}.txt', '01_000000.jpg')] == [404] * 4 and CL.get(f'/api/clip/anh/{mh}/{mh}_hinh.png').status_code == 200)

print('H. Giao diện')
TINH = PHAN == '1'
html, js, app_js, css, icons = (open(os.path.join(APP, *p), encoding='utf-8').read() for p in (('templates', 'index.html'), ('static', 'clip.js'), ('static', 'app.js'), ('static', 'style.css'), ('static', 'icons.svg')))
o = html[html.index('id="clip-modal"'):html.index('id="tach-modal"')]
idh, tao = set(re.findall(r'id="([\w-]+)"', html)), set(re.findall(r'id="(clip-[\w-]+)"', js)) | set(re.findall(r"\.id = '(clip-[\w-]+)'", js))
check('mọi phần tử clip.js gọi đều có', set(re.findall(r"\$\('([\w-]+)'\)", js)) <= idh | tao, set(re.findall(r"\$\('([\w-]+)'\)", js)) - idh - tao)
check('app.js báo cho clip.js khi đề, đáp án đổi', re.search(r'function markUnsaved\(\) \{[^}]*clipDocDoi\(\);', app_js))
check('mọi hàm gọi từ trang đều có trong clip.js', set(re.findall(r'on\w+="(?:closeRailMenu\(\);)?(cl(?:ip)?[A-Z]\w*)\(', html)) <= set(re.findall(r'function (cl\w+)\(', js)) and len(re.findall(r'on\w+="(?:closeRailMenu\(\);)?(cl(?:ip)?[A-Z]\w*)\(', html)) > 10)
check('biểu tượng đều có trong bộ', all(f'id="i-{x}"' in icons for x in set(re.findall(r"ic\('([\w-]+)'\)", js) + re.findall(r'#i-([\w-]+)', o))))
check('không style= trong trang, không emoji, không mã màu rời', 'style=' not in o and not re.search('[\U0001F000-\U0001FAFF\u2600-\u27BF]', js + o) and not re.search(r'#[0-9a-fA-F]{3,6}\b', css[css.index('Clip giải bài: ô tick'):]))
check('nạp sau app.js; app.js có gọi ô tick và mục ở ngăn phải', html.index('/static/app.js"') < html.index('/static/clip.js"') and 'clipTick(q)' in app_js and 'clipNgan(body, q)' in app_js)
check('mọi hàm dùng nhờ của app.js còn đó', all(re.search(rf'function {f_}\(|const {re.escape(f_)} ', app_js) for f_ in ('$', 'el', 'ic', 'escHtml', 'showToast', 'closeModal', 'ttGoi', 'tpUSD', 'tlAllQuestions', 'zoomImage', 'ctxFind', 'ctxRender', 'markUnsaved')))
if shutil.which('node'):
    k = subprocess.run(['node', os.path.join(APP, 'test_data', 'clip_bai', 'dom.js')], capture_output=True, encoding='utf-8', timeout=60)
    for ten, dk, them in json.loads(k.stdout or 'null') or [['chạy được clip.js', False, k.stderr]]:
        check('clip.js: ' + ten, dk, them)
else:
    print('  BỎ QUA phần chạy clip.js: máy không có node')

shutil.rmtree(TMP, ignore_errors=True)
print(f'\n{ok} đạt, {fail} trượt')
sys.exit(1 if fail else 0)
