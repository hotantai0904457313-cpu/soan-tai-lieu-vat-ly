# -*- coding: utf-8 -*-
"""Kiểm core/web_lop.py, core/ma_qr.py và phần so bản in, số trang của core/phieu_web.py. Web lớp là bản giả trong bộ nhớ: không gọi mạng.
(Chạy với quy tắc Firestore thật trên máy giả lập: bộ thử ở thư mục ghi chú phan_3_trang_hoc_sinh.) Chạy: python test_web_lop.py"""
import copy
import io
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import unquote

sys.stdout.reconfigure(encoding='utf-8')
import config

TAM = tempfile.TemporaryDirectory(prefix='kiem_web_lop_', ignore_cleanup_errors=True)
config.DATA_DIR = os.path.join(TAM.name, 'data')
config.KHO_CLIP = os.path.join(TAM.name, 'kho')
os.makedirs(config.DATA_DIR)

from flask import Flask

from core import clip_api, kho_clip as K, ma_qr, phieu_web, web_lop as W
from core.document_model import Document, Question, Section

DAT = HONG = 0


def ok(ten, dung, them=''):
    global DAT, HONG
    if dung:
        DAT += 1
    else:
        HONG += 1
        print('HỎNG:', ten, str(them)[:400])


# ── web lớp giả ───────────────────────────────────────────────────
class Tra:
    def __init__(self, ma, d=None, chu=''):
        self.status_code, self.ok, self._d, self.text = ma, ma < 400, d, chu

    def json(self):
        if self._d is None:
            raise ValueError
        return self._d


class Web:
    """Đủ để web_lop chạy: đăng nhập, gia hạn, đọc, liệt kê, ghi cả lô (được hết hoặc không gì cả)."""
    def __init__(self):
        self.kho, self.goi, self.chan, self.the, self.phien_hong = {'users/u1': {'role': 'giao_vien'}, 'users/u2': {'role': 'tro_giang'}}, [], None, 'the1', False
        self.lo = []

    def __call__(self, cach, url, timeout=None, params=None, headers=None, json=None, data=None):
        self.goi.append((cach, url, json))
        if self.chan:
            k = self.chan(cach, url, json)
            if k:
                return k
        if url.endswith('/js/firebase-config.js'):
            return Tra(200, chu='const c = { apiKey: "KHOA_GIA", authDomain: "x", projectId: "lop-gia" };')
        if url == W.DANG_NHAP:
            uid = {'thay@gia.vn': 'u1', 'tg@gia.vn': 'u2'}.get(json['email'])
            return Tra(200, {'idToken': self.the, 'refreshToken': 'phien_' + uid, 'expiresIn': '3600', 'email': json['email'], 'localId': uid}) if uid and json['password'] == 'dung' else Tra(400, {'error': {'message': 'INVALID_LOGIN_CREDENTIALS'}})
        if url == W.GIA_HAN:
            return Tra(400, {'error': {'message': 'TOKEN_EXPIRED'}}) if self.phien_hong else Tra(200, {'id_token': self.the, 'expires_in': '3600', 'refresh_token': data['refresh_token']})
        if headers.get('Authorization') != 'Bearer ' + self.the:
            return Tra(401, {'error': {'message': 'unauthenticated'}})
        goc = 'https://firestore.googleapis.com/v1/projects/lop-gia/databases/(default)/documents'
        assert url.startswith(goc), url
        duong = url[len(goc):]
        if duong == ':commit':
            moi = copy.deepcopy(self.kho)
            self.lo.append(len(json['writes']))
            for w in json['writes']:
                if 'delete' in w:
                    moi.pop(w['delete'].split('/documents/', 1)[1], None)
                    continue
                ten, x = w['update']['name'].split('/documents/', 1)[1], {k: W._mo_goi(v) for k, v in w['update']['fields'].items()}
                if w.get('currentDocument', {}).get('exists') is False and ten in moi:
                    return Tra(409, {'error': {'message': 'ALREADY_EXISTS'}})
                if 'updateMask' not in w:
                    moi[ten] = x
                    continue
                d = moi.setdefault(ten, {})
                for p in w['updateMask']['fieldPaths']:
                    khuc = [k.strip('`') for k in p.split('.')]
                    nguon, dich = x, d
                    for k in khuc[:-1]:
                        nguon, dich = (nguon or {}).get(k), dich.setdefault(k, {})
                    if nguon is not None and khuc[-1] in nguon:
                        dich[khuc[-1]] = nguon[khuc[-1]]
                    else:
                        dich.pop(khuc[-1], None)
            self.kho = moi
            return Tra(200, {})
        ten = unquote(duong[1:])
        if '/' not in ten:
            ds = sorted(k for k in self.kho if k.startswith(ten + '/') and k.count('/') == 1)
            return Tra(200, {'documents': [{'name': goc + '/' + k, 'fields': W._dong_goi(self.kho[k])['mapValue']['fields']} for k in ds]})
        return Tra(200, {'name': goc + '/' + ten, 'fields': W._dong_goi(self.kho[ten])['mapValue']['fields']}) if ten in self.kho else Tra(404, {})


def mat_mang(*a, **k):
    raise W.requests.ConnectionError('https://x/?key=KHOA_GIA')


web = Web()
W.requests.request = web
app = Flask(__name__)
app.register_blueprint(clip_api.bp)
c = app.test_client()


def goi(duong, d=None, **k):
    r = c.post('/api/clip/web' + duong, json=d or {}, **k)
    return r.status_code, r.get_json()


def de(so, chu='Câu hỏi số', dap='A', **k):
    return Question(id=f'q{so}{chu}', number=so, text=f'{chu} {so}: vật chuyển động thế nào?', options=['A. một', 'B. hai', 'C. ba', 'D. bốn'], correct_answer=dap, ai_solution=f'Vì vậy nên => Chọn {dap}', **k)


def tai_lieu(ds, ten='Lực ma sát'):
    return Document(title=ten, grade=10, sections=[Section(type='trac_nghiem_lua_chon', label='PHẦN I', questions=ds)])


goc = tai_lieu([de(i) for i in range(1, 11)])
D = json.loads(goc.to_json()) if isinstance(goc.to_json(), str) else goc.to_json()
V = lambda d: phieu_web.lap_phieu(d, kem_hinh=False)['phieu']['v']

# ── 1. so hai bản in ──
b = lambda ds: V(tai_lieu(ds))
v0 = V(goc)
ok('y như cũ', phieu_web.so_ban(v0, v0) == {'giong': True, 'chung': 1.0, 'khac': [], 'dap': ''})
k = phieu_web.so_ban(v0, b([de(i, dap='C' if i == 7 else 'A') for i in range(1, 11)]))
ok('chỉ đổi đáp án: vẫn là bản in cũ, có nói câu nào', k['giong'] and k['dap'] == 'Câu 7', k)
k = phieu_web.so_ban(v0, b([de(i) for i in range(1, 11) if i != 3]))
ok('bỏ một câu', not k['giong'] and k['khac'] == ['bỏ Câu 3'], k)
them = [de(i) for i in range(1, 5)] + [de(5, 'Câu mới năm nay')] + [de(i) for i in range(5, 11)]
for i, q in enumerate(them):
    q.number = i + 1
mot = phieu_web.so_ban(v0, V(tai_lieu(them)))
ok('thêm câu ở giữa: nói câu thêm và các câu đổi số', not mot['giong'] and mot['khac'][0] == 'thêm Câu 5' and mot['chung'] > .9, mot)
k = phieu_web.so_ban(v0, b([de(i, 'Đề đã sửa' if i == 4 else 'Câu hỏi số') for i in range(1, 11)]))
ok('sửa đề', k['khac'] == ['sửa đề Câu 4'], k)
ok('đổi cách gõ công thức thì vẫn một câu', b([Question(number=1, text='Vận tốc $v = 5\\text{m/s}$ ', options=['A. 1', 'B. 2', 'C. 3', 'D. 4'])]) == b([Question(number=1, text='Vận tốc  $v=5\\mathrm{m/s}$', options=['A. 1', 'B. 2', 'C. 3', 'D. 4'])]))
hai = phieu_web.so_ban('0c1.aaaaaaaa.1111 1c1.bbbbbbbb.1111', '0c1.aaaaaaaa.1111 1c1.cccccccc.1111', ['DẠNG 1', 'DẠNG 2'], ['DẠNG 1', 'DẠNG 2'])
ok('hai phần cùng có Câu 1 thì nói tên phần như trên giấy', hai['khac'] == ['sửa đề Câu 1 (DẠNG 2)'], hai)
mot_phan = lambda q, **k: Document(title='x', grade=10, sections=[Section(type='bai_tap', label='Bài tập', questions=q, **k)])
ok('đổi lời dẫn của phần (lấy g = 10) là bản in khác', not phieu_web.so_ban(V(mot_phan([de(1), de(2)], intro='Lấy g = 10 m/s²')), V(mot_phan([de(1), de(2)], intro='Lấy g = 9,8 m/s²')))['giong'])
k = phieu_web.so_ban(V(mot_phan([de(i) for i in range(1, 6)], intro='Thí sinh trả lời từ câu 1 đến câu 5')), V(mot_phan([de(i) for i in range(2, 6)], intro='Thí sinh trả lời từ câu 1 đến câu 5')))
ok('có lời dẫn mà bỏ câu đầu: kể đúng câu bị bỏ', k['khac'] == ['bỏ Câu 1'], k)
k = phieu_web.so_ban(V(mot_phan([de(1)], intro='Lấy g = 10')), V(mot_phan([de(1)], intro='Lấy g = 9,8')), ['DẠNG 1'], ['DẠNG 1'])
ok('chỉ sửa lời dẫn: nói là lời dẫn, không nói sửa đề Câu 1', k['khac'] == ['sửa lời dẫn DẠNG 1'] and not k['giong'], k)
ba = lambda p2, c1: tai_lieu_phan([('PHẦN I', [de(1), de(2)]), *([('PHẦN II', [de(i, 'Câu phần hai') for i in range(1, 5)])] if p2 else []), ('PHẦN III', [de(1, c1), de(2, 'Câu phần ba')])])
tai_lieu_phan = lambda ds: Document(title='x', grade=10, sections=[Section(type='trac_nghiem_lua_chon', label=t, questions=q) for t, q in ds])
k = phieu_web.so_ban(V(ba(True, 'Câu phần ba')), V(ba(False, 'Đề sửa')), ['PHẦN I', 'PHẦN II', 'PHẦN III'], ['PHẦN I', 'PHẦN III'])
ok('bỏ cả một phần và sửa câu cùng số ở phần sau: không lẫn phần', k['khac'] == ['bỏ Câu 1 (PHẦN II), Câu 2 (PHẦN II), Câu 3, Câu 4', 'sửa đề Câu 1 (PHẦN III)'], k)
L = phieu_web.lap_phieu(Document(title='x', sections=[Section(type='dung_sai', label='II', questions=[Question(number=1, text='Xét vật', options=['a) một', 'b) hai', 'c) ba', 'd) bốn'], correct_answer='ĐSĐS'),
    Question(number=2, text='Xét vật: a) một b) hai', ai_solution='a) Đúng, b) Sai, c) Đúng, d) Sai')]), Section(type='bai_tap', label='III', questions=[
    Question(number=1, text='Viết phương trình dao động của vật nếu tại thời điểm t = 0:', sub_items=['a) vật ở biên', 'b) vật qua cân bằng', 'c) vật ở nửa biên', 'd) vật ở biên âm'], ai_solution='Ta có')])]), kem_hinh=False)
ok('Đúng – Sai để ý ở chỗ phương án, để ý trong đề; tự luận chia bốn trường hợp', [(x['dang'], x['da']) for x in L['cau']] == [('tf', 'ĐSĐS'), ('tf', 'ĐSĐS'), ('essay', '')], [(x['dang'], x['da'], x['pa']) for x in L['cau']])
lan = mot_phan([Question(number=1, text='Chứng minh công thức', ai_solution='Ta có'), Question(number=2, text='Giải thích hiện tượng', ai_solution='Vì'), de(3, dap='B'),
                Question(number=4, text='Xét các phát biểu', sub_items=['a) một', 'b) hai', 'c) ba', 'd) bốn'], correct_answer='ĐSĐS')])
L = phieu_web.lap_phieu(lan, kem_hinh=False)
ok('phần lẫn nhiều dạng: câu nào ra đúng dạng câu đó, không mất phương án', [x['dang'] for x in L['cau']] == ['essay', 'essay', 'mcq', 'tf'] and len(L['cau'][2]['pa']) == 4 and L['cau'][2]['da'] == 'B' and L['cau'][3]['da'] == 'ĐSĐS', [(x['dang'], x['da']) for x in L['cau']])
L = phieu_web.lap_phieu(mot_phan([Question(number=1, text='Câu AI giải hỏng?', options=['A. 1', 'B. 2', 'C. 3', 'D. 4'], ai_solution='[AI không giải được câu này — thử lại]')]), kem_hinh=False)
ok('dòng giữ chỗ của AI không phải lời giải', L['cau'][0]['giai'] == '' and L['thieu']['loi_giai'] == ['Câu 1 (Bài tập)'], L['thieu'])
ok('dấu hỏng, dấu rỗng không văng lỗi', not phieu_web.so_ban('', 'rác x.y')['giong'] and not phieu_web.so_ban('', '')['giong'])

# ── 2. câu nào ở trang nào ──
import fitz

pdf = os.path.join(TAM.name, 'ban_in.pdf')
with fitz.open() as d:
    for trang in (['Ví dụ 1: Hãy tính lực ma sát', 'Câu 1. Chọn phát biểu đúng về lực', 'xem lại', 'Câu 5 ở trang sau'], ['Câu 2. Vật trượt trên sàn', 'Câu 3. Vật nằm yên trên dốc'], ['PHẦN II', 'Câu 1. Xe chạy lên dốc dài', 'dòng không phải câu']):
        p = d.new_page()
        for i, h in enumerate(trang):
            p.insert_text((60, 80 + 40 * i), h, fontname='tnr', fontfile='C:/Windows/Fonts/times.ttf', fontsize=12)
    d.save(pdf)
cau = [{'i': i, 'so': so, 'vd': vd, 'de': t} for i, (so, vd, t) in enumerate([(1, True, 'Hãy tính lực ma sát'), (1, False, 'Chọn phát biểu đúng về lực'), (2, False, 'Vật trượt trên sàn'), (3, False, 'Vật nằm yên trên dốc'), (1, False, 'Xe chạy lên dốc dài'), (2, False, 'Câu không có trong bản in')])]
t = phieu_web.trang_cua_cau(pdf, cau)
ok('đúng trang, câu không thấy thì để trống và báo', t == {'trang': {0: 1, 1: 1, 2: 2, 3: 2, 4: 3}, 'thieu': ['Câu 2'], 'so_trang': 3}, t)

try:
    phieu_web.trang_cua_cau(pdf, [{'i': i, 'so': i + 1, 'vd': False, 'de': t} for i, t in enumerate(['Dòng điện chạy qua điện trở', 'Nhiệt lượng toả ra trong mạch', 'Hiệu điện thế giữa hai cực'])])
    ok('chọn nhầm tệp của phiếu khác thì báo', False)
except ValueError as e:
    ok('chọn nhầm tệp của phiếu khác thì báo', 'không giống bản in' in str(e))

# ── 3. ảnh QR ──
im = ma_qr.anh(W.DIA_CHI + '/de/7K3F9Q', '7K3F9Q', 3)
from PIL import Image

doc_lai = Image.open(io.BytesIO(ma_qr.png(im)))
o = ma_qr.ma_tran(W.DIA_CHI + '/de/7K3F9Q')
ok('khối QR in ra đúng 3 cm', abs(len(o) * ma_qr.O / doc_lai.info['dpi'][0] * 2.54 - 3) < .01, doc_lai.info)
ok('cỡ nhỏ hơn 2,5 cm thì giữ 2,5', abs(len(o) * ma_qr.O / ma_qr.anh(W.DIA_CHI + '/de/7K3F9Q', '7K3F9Q', .5).info['dpi'][0] * 2.54 - 2.5) < .01)
try:
    import cv2
    import numpy as np
    ok('máy đọc ra đúng địa chỉ dù có logo', cv2.QRCodeDetector().detectAndDecode(np.array(im.resize((450, 500)))[:, :, ::-1])[0] == W.DIA_CHI + '/de/7K3F9Q')
except ImportError:
    pass
ok('mã phiếu: không có chữ dễ nhầm', not set('01OIL') & set(W.CHU_MA) and len(W.CHU_MA) == 31)

# ── 4. phiên đăng nhập ──
ok('chưa nối: báo đăng nhập, không văng lỗi', goi('/dua', {'document': D, 'ten': 'x'})[0] == 401 and goi('/khoa', {'ma': 'ABC234'})[0] == 401)
ok('sai mật khẩu', goi('/vao', {'email': 'thay@gia.vn', 'mat_khau': 'sai'}) == (400, {'error': 'Sai email hoặc mật khẩu'}))
ok('trợ giảng không được nối, không để lại phiên', goi('/vao', {'email': 'tg@gia.vn', 'mat_khau': 'dung'})[0] == 400 and not W._tep().exists())
ok('địa chỉ lạ bị từ chối', goi('/vao', {'email': 'thay@gia.vn', 'mat_khau': 'dung', 'dia_chi': 'http://xau.vn'})[0] == 400)
ok('trang web khác không ra lệnh được', goi('/vao', {'email': 'thay@gia.vn', 'mat_khau': 'dung'}, headers={'Origin': 'https://xau.vn'})[0] == 403)
ok('nối được', goi('/vao', {'email': 'thay@gia.vn', 'mat_khau': 'dung'})[1]['noi'])
so = W._tep().read_text(encoding='utf-8')
ok('không giữ mật khẩu', 'dung' not in so.replace('dung_', ''), so)
ok('mật khẩu không nằm trong địa chỉ gọi', not any('mat_khau' in u or 'password' in u for _, u, _ in web.goi))

# ── 5. đưa lên, cập nhật, mã mới ──
cau_tren = lambda m: [web.kho.get(f"de/{m}/cau/{web.kho[f'de/{m}']['b']}-{i}") for i in range(web.kho[f'de/{m}']['so_cau'])]
s, r = goi('/dua', {'document': D, 'ten': ' Lực  ma sát ', 'bai': 'L10-B18', 'trang': {'0': 1, '9': 2}})
ma = r.get('ma', '')
p = web.kho.get(f'de/{ma}', {})
ok('mã mới, đủ câu, có mục lục', s == 200 and W.MA_RE.fullmatch(ma) and p['so_cau'] == 10 and p['mo'] is True and p['ten'] == 'Lực ma sát' and web.kho['de_muc_luc/chung']['ds'][ma]['ten_bai'] == 'Bài 18. Lực ma sát' and sum(k.startswith(f'de/{ma}/cau/') for k in web.kho) == 10, r)
viet = [w['update']['name'].split('/documents/')[1] for w in next(j for _, u, j in reversed(web.goi) if u.endswith(':commit'))['writes'] if 'update' in w]
ok('các câu, bảng đáp án, mục lục nằm trong một lệnh ghi', f'de/{ma}' in viet and 'de_muc_luc/chung' in viet and sum('/cau/' in x for x in viet) == 10, viet)
ok('số trang', p['phan'][0]['cau'][0]['tr'] == 1 and p['phan'][0]['cau'][9]['tr'] == 2 and 'tr' not in p['phan'][0]['cau'][1])
s, r = goi('/xem', {'document': D})
ok('mở lại nhận ra chính nó, không lộ dấu', r['truoc']['ma'] == ma and r['truoc']['so']['giong'] and 'v' not in r['ds'][0], r['truoc'])
E1 = copy.deepcopy(D)
E1['sections'][0]['questions'][0]['ai_solution'] = 'Lời giải viết lại => Chọn B'
E1['sections'][0]['questions'][0]['correct_answer'] = 'B'
luc_tao = p['luc_tao']
goi('/dua', {'document': E1, 'ten': 'Lực ma sát', 'bai': 'L10-B18', 'ma': ma})
p = web.kho[f'de/{ma}']
ok('cập nhật mã cũ: đáp án mới, giữ số trang và ngày lấy mã', p['phan'][0]['cau'][0]['da'] == 'B' and p['phan'][0]['cau'][0]['tr'] == 1 and p['luc_tao'] == luc_tao and 'viết lại' in cau_tren(ma)[0]['giai'] and sum(k.startswith(f'de/{ma}/cau/') for k in web.kho) == 10)
it = copy.deepcopy(E1)
it['sections'][0]['questions'].pop()
goi('/dua', {'document': it, 'ten': 'Lực ma sát', 'ma': ma})
ok('bớt câu thì xoá câu thừa', sum(k.startswith(f'de/{ma}/cau/') for k in web.kho) == 9 == web.kho[f'de/{ma}']['so_cau'] and all(cau_tren(ma)))
s, r2 = goi('/dua', {'document': D, 'ten': 'Lực ma sát năm sau'})
ok('mã mới không đụng mã cũ', r2['ma'] != ma and web.kho[f'de/{ma}']['so_cau'] == 9 and len(web.kho['de_muc_luc/chung']['ds']) == 2)
ok('tên rỗng, mã lạ, mã sai dạng, tài liệu rỗng: báo bằng lời', all(goi('/dua', x)[0] == 400 for x in ({'document': D, 'ten': ' '}, {'document': D, 'ten': 'a', 'ma': 'ZZZZZZ'}, {'document': D, 'ten': 'a', 'ma': '../users'}, {'document': Document(title='x').to_dict() if hasattr(Document, 'to_dict') else {}, 'ten': 'a'})))
goi('/khoa', {'ma': ma, 'mo': False})
ok('khoá: gỡ khỏi mục lục, phiếu còn nguyên', web.kho[f'de/{ma}']['mo'] is False and ma not in web.kho['de_muc_luc/chung']['ds'] and web.kho[f'de/{ma}']['so_cau'] == 9)
goi('/dua', {'document': it, 'ten': 'Lực ma sát', 'ma': ma})
ok('cập nhật phiếu đang khoá thì vẫn khoá', web.kho[f'de/{ma}']['mo'] is False and ma not in web.kho['de_muc_luc/chung']['ds'])
goi('/khoa', {'ma': ma, 'mo': True})
ok('mở lại', web.kho[f'de/{ma}']['mo'] is True and web.kho['de_muc_luc/chung']['ds'][ma]['so_cau'] == 9)

sua_go = copy.deepcopy(it)
sua_go['sections'][0]['questions'][0]['text'] = 'Câu hỏi số 1: vật chuyển động như thế nào nhỉ?'
goi('/dua', {'document': sua_go, 'ten': 'Lực ma sát', 'ma': ma})
ok('sửa lỗi gõ vào mã cũ: câu đó vẫn giữ số trang', web.kho[f'de/{ma}']['phan'][0]['cau'][0].get('tr') == 1, web.kho[f'de/{ma}']['phan'][0]['cau'][0])
goi('/dua', {'document': it, 'ten': 'Lực ma sát', 'ma': ma})
ok('đề đổi sau khi soát thì không đưa', goi('/dua', {'document': sua_go, 'ten': 'Lực ma sát', 'ma': ma, 'v': V(Document.from_dict(it))})[0] == 400)
truoc = copy.deepcopy(web.kho)
web.chan = lambda cach, url, j: mat_mang() if url.endswith(':commit') else None
ok('đứt mạng lúc cập nhật: học sinh vẫn thấy trọn bản cũ', goi('/dua', {'document': sua_go, 'ten': 'Lực ma sát', 'ma': ma})[0] == 400 and web.kho == truoc)
web.chan = None
that = Web.__call__


def mat_tra_loi(self, cach, url, **k):                      # ghi xong rồi mới đứt mạng: app không biết là đã xong
    r = that(self, cach, url, **k)
    return mat_mang() if url.endswith(':commit') and any(w.get('currentDocument') for w in k['json']['writes']) else r


moi_ = json.loads(json.dumps(D))
moi_['sections'][0]['questions'][0]['text'] = 'Một câu chỉ có ở phiếu này, vật rơi bao lâu?'
Web.__call__ = mat_tra_loi
n = len(web.kho['de_muc_luc/chung']['ds'])
ok('mất câu trả lời: báo lỗi', goi('/dua', {'document': moi_, 'ten': 'Phiếu dở'})[0] == 400 and len(web.kho['de_muc_luc/chung']['ds']) == n + 1)
Web.__call__ = that
s, r = goi('/dua', {'document': moi_, 'ten': 'Phiếu dở'})
ok('bấm lại thì dùng đúng mã đã cấp, không đẻ mã thứ hai', s == 200 and len(web.kho['de_muc_luc/chung']['ds']) == n + 1 and web.kho['de_muc_luc/chung']['ds'][r['ma']]['ten'] == 'Phiếu dở', r)
goi('/khoa', {'ma': r['ma'], 'mo': False})
web.kho.pop(f"de/{r['ma']}")

# ── 6. nhận bản đã in ──
ds = W.ds_phieu()
ok('rút 3 câu từ tài liệu lớn không phải là bản sửa', W.ban_truoc(b([de(1), de(2), de(3)]), 'Ba câu', 10, ds) is None)
ok('thêm câu vào thì nhận ra bản cũ', W.ban_truoc(V(tai_lieu(them)), 'Tên khác hẳn', 10, ds)['ma'] in (ma, r2['ma']))
ok('trùng tên thì vẫn báo', W.ban_truoc(b([de(1, 'Khác hẳn')]), 'lực ma  sát', 10, ds)['ma'] == ma)

# ── 7. mạng, quyền, phiên hỏng ──
so_khoa = set(web.kho)
lan = []
web.chan = lambda cach, url, j: lan.append(1) or (Tra(403, {}) if len(lan) == 1 else None) if url.endswith(':commit') else None
s, r = goi('/dua', {'document': D, 'ten': 'Hỏng giữa chừng'})
ok('quy tắc chưa lên: nói rõ vì sao, không có phiếu dở', s == 400 and 'quy tắc' in r['error'] and set(web.kho) == so_khoa, r)
web.chan = None
web.the = 'the2'
ok('thẻ hết hạn giữa chừng thì xin thẻ mới rồi chạy tiếp', goi('/xem', {'document': D})[1].get('loi') is None and len(c.get('/api/clip/web').get_json()['ds']) == 2)


W.requests.request = mat_mang
s, r = goi('/xem', {'document': D})
ok('mất mạng: vẫn soát được phiếu, lời báo không lộ khoá', s == 200 and r['xem']['so_cau'] == 10 and 'mạng' in r['loi'] and 'KHOA_GIA' not in json.dumps(r), r.get('loi'))
W.requests.request = web
W._THE.clear()
web.phien_hong = True
ok('đổi mật khẩu trên web: phiên hết, mời đăng nhập lại', not c.get('/api/clip/web').get_json()['noi'] and not W._so().get('phien'))
web.phien_hong = False

for ten_, ruot in (('a.pdf', b''), ('b.pdf', 'không phải PDF'.encode())):
    r = c.post('/api/clip/web/trang', data={'tep': (io.BytesIO(ruot), ten_), 'document': json.dumps(D)})
    ok('tệp bản in hỏng: nói là tệp hỏng', r.status_code == 400 and 'hỏng' in r.get_json()['error'], r.status_code)

# ── 8. clip: nhận bằng nội dung, chép link ──
goi('/vao', {'email': 'thay@gia.vn', 'mat_khau': 'dung'})
K.san_sang = lambda: ''
web.kho['clip_giai_bai/L10-B18'] = {'clip': {'L10-B18-C009': {'yt': 'khoMayKhac1', 'dai': 1, 'ten': 'kho máy khác'}, 'L10-B18-C002': {'yt': 'cu_da_xoa_1', 'dai': 1, 'ten': 'cũ'}}}
CLIP = {'L10-B18-C001': {'id': 'aaaaaaaaaa1', 'kiem': None}, 'L10-B18-C002': {'id': 'aaaaaaaaaa2', 'kiem': {'mat': True, 'khong_xem': True, 'loi': ['mất']}}, 'L10-B18-C003': {'id': '', 'kiem': None}}
with tempfile.TemporaryDirectory() as tmp:
    mau = [clip_api._doi(s_, q_, tmp) for s_, q_ in [(goc.sections[0], q) for q in goc.sections[0].questions[:3]]]
kho = [{'ma': m, 'dang': e['dang'], 'muc': e['muc'], 'dap_an': e['dap_an'], 'de': e['de']} for m, e in zip(CLIP, mau)]
K.moi_cau, K.cau = lambda: kho, lambda m: next((q for q in kho if q['ma'] == m), None)
K.tinh_trang_yt = lambda m, lo: {'id': CLIP[m]['id'], 'kiem': CLIP[m]['kiem'], 'dai': 93.4}
K.ten_clip, K.doc_kich_ban = lambda q, vb=None: 'Tên ' + q['ma'], lambda m: ''
s, r = goi('/clip')
tren = web.kho['clip_giai_bai/L10-B18']['clip']
ok('chép link: thêm clip xem được, gỡ video đã mất, không đụng clip của kho khác', s == 200 and r == {'them': ['L10-B18-C001'], 'go': ['L10-B18-C002']} and set(tren) == {'L10-B18-C001', 'L10-B18-C009'} and tren['L10-B18-C001'] == {'yt': 'aaaaaaaaaa1', 'dai': 93, 'ten': 'Tên L10-B18-C001'}, (r, tren))
n = len(web.goi)
ok('không có gì mới thì không ghi', goi('/clip')[1] == {'them': [], 'go': []} and not any(u.endswith(':commit') for _, u, _ in web.goi[n:]))
kho[0]['dap_an'] = 'A'
CLIP['L10-B18-C001']['kiem'] = {'loi': ['đang để CÔNG KHAI'], 'cho': []}
ok('video để công khai vẫn xem được: không gỡ link', goi('/clip')[1] == {'them': [], 'go': []})
khac_pa = tai_lieu([Question(id='kp', number=1, text=goc.sections[0].questions[0].text, options=['A. năm', 'B. sáu', 'C. bảy', 'D. tám'], correct_answer='A', ai_solution='=> Chọn A')])
co, nhac = W.clip_cua(khac_pa)
ok('cùng lời dẫn, khác phương án, cùng chữ cái đáp án: KHÔNG gắn clip của câu khác', not co and nhac['gan'] == ['Câu 1 (L10-B18-C001)'], (co, nhac))
co, nhac = W.clip_cua(goc)
ok('câu không tick vẫn nhận ra clip theo nội dung', sorted(co.values()) == list(CLIP) and nhac == {'sua': [], 'gan': []}, (co, nhac))
sua = tai_lieu([de(1, 'Đề đã sửa số'), de(2, dap='D')])
sua.sections[0].questions[0].clip = {'ma': 'L10-B18-C001', 'bam': 'cũ', 'chon': True}
co, nhac = W.clip_cua(sua)
ok('đề sửa sau khi làm clip thì không gắn; đáp án khác thì để Thầy chọn', not co and nhac == {'sua': ['Câu 1'], 'gan': ['Câu 2 (L10-B18-C002)']}, (co, nhac))
THUNG = 'Một thùng gỗ được kéo bởi lực %s trên sàn nằm ngang, thùng chuyển động thẳng đều. Chọn câu đúng'
with tempfile.TemporaryDirectory() as tmp:
    co_mui, khong_mui = (tai_lieu([Question(id='v', number=38, text=THUNG % f, options=['A. năm', 'B. sáu', 'C. bảy', 'D. tám'], correct_answer='A', ai_solution='=> Chọn A')]) for f in ('$\\vec{F}$', '$F$'))
    e = clip_api._doi(khong_mui.sections[0], khong_mui.sections[0].questions[0], tmp)
K.moi_cau = lambda: [{'ma': 'L10-B18-C004', 'dang': e['dang'], 'muc': e['muc'], 'dap_an': e['dap_an'], 'de': e['de']}]
co, nhac = W.clip_cua(co_mui)
ok('kho ghi "lực F", đề ghi F có mũi tên vectơ: nhắc Thầy chọn, không im lặng', not co and nhac['gan'] == ['Câu 38 (L10-B18-C004)'], (co, nhac))
K.moi_cau = lambda: kho
x = goi('/xem', {'document': D})[1]['xem']
ok('bảng soát: clip đã đăng và clip chưa đăng', x['phan'][0]['clip'] == 1 and x['phan'][0]['clip_cho'] == ['Câu 2', 'Câu 3'] and x['bai'] == 'L10-B18', x['phan'])
web.chan = lambda cach, url, j: Tra(500, {}) if 'clip_giai_bai' in url else None
s, r = goi('/dua', {'document': D, 'ten': 'Link hỏng'})
ok('chép link hỏng không làm mất phiếu vừa đưa', s == 200 and r['clip'].get('loi') and f"de/{r['ma']}" in web.kho, r)
web.chan = None

print(f'ĐẠT {DAT}, HỎNG {HONG}')
sys.exit(1 if HONG else 0)
