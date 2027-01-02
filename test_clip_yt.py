# -*- coding: utf-8 -*-
"""Clip giải bài, bước 4: đăng YouTube không công khai, kiểm, dọn tệp. Máy chủ YouTube giả (ai_video_studio/tests/yt_gia.py), kho và dự án ở thư mục tạm:
không gọi Google, không đụng kho thật D:\\VideoStudio\\clip_bai_tap, không đụng khoá thật. Máy không có VideoStudio thì bỏ qua và nói rõ.

    python test_clip_yt.py"""
import json
import os
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
import config

STUDIO = Path(config.VIDEO_STUDIO) / 'ai_video_studio'
if not (STUDIO / 'tests' / 'yt_gia.py').is_file():
    print('BỎ QUA: máy này không có VideoStudio\n\n0 đạt, 0 trượt')
    sys.exit(0)
sys.path.append(str(STUDIO / 'tests'))
from yt_gia import YouTubeGia

TMP = tempfile.TemporaryDirectory(prefix='test_clip_yt_')
G, goc = YouTubeGia(), Path(TMP.name)
os.environ.update(KHO_CLIP=str(goc / 'kho'), CLIP_YT_GIA=G.url, CLIP_YT_KHOA=str(goc / 'khoa.json'), CLIP_YT_NGHI='0,0')
config.KHO_CLIP, config.KHOA_YT, config.DB_PATH = str(goc / 'kho'), str(goc / 'khoa.json'), str(goc / 'thu.db')
from core import db
db.DB_PATH = config.DB_PATH
db.init_db()
from flask import Flask

from core import clip_api, clip_yt as Y, kho_clip as K
K.goc = lambda: goc / 'studio'                                     # dự án dựng giả; công cụ thật vẫn lấy ở VideoStudio
K.cong_cu, K.python_studio = lambda ten: STUDIO / 'cong_cu' / 'clip_ai' / ten, lambda: STUDIO / 'studio-env' / 'Scripts' / 'python.exe'
app = Flask(__name__)
app.register_blueprint(clip_api.bp)
CL = app.test_client()
ok = fail = 0


def check(ten, dk, them=''):
    global ok, fail
    if dk:
        ok += 1
    else:
        fail += 1
        print('  TRƯỢT', ten, '|', str(them)[:700])


def goi(url, body=None):
    return (CL.get(url) if body is None else CL.post(url, json=body)).get_json()


def clip(so, kich=None, byte=600_000):
    """Một clip đã duyệt, đã có video và dự án dựng."""
    ma = f'L10-B18-C00{so}'
    vb = kich or f'# Vật trượt số {so}\nChào các em.\n'
    K.ghi_tep(tm / f'{ma}.txt', vb)
    b = K.bam_kich_ban(vb)
    de, duyet, dung = (K._doc_json(tm / t, m) for t, m in (('de.json', {'cau': []}), ('duyet.json', {}), ('trang_thai_dung.json', {})))
    if not any(q['ma'] == ma for q in de['cau']):
        de['cau'].append({'ma': ma, 'de': 'Một vật trượt trên sàn.', 'dang': 'Trắc nghiệm', 'dap_an': 'A', 'nguon': f'Phiếu, Câu {so}'})
    da = goc / 'studio' / 'du_an' / f'l10_b18_c00{so}_vat_truot'
    (da / 'xuat').mkdir(parents=True, exist_ok=True)
    (da / 'project.json').write_text('{}')
    (da / 'xuat' / 'v.mp4').write_bytes(bytes(2_000_000))
    (tm / 'video').mkdir(exist_ok=True)
    (tm / 'video' / f'{ma}.mp4').write_bytes(os.urandom(byte))
    duyet[ma] = {'bam': b}
    dung[ma] = {'trang_thai': 'xong', 'bam': b, 'bam_video': b, 'dai': 93.43, 'du_an': str(da), 'luc': time.strftime('%Y-%m-%d %H:%M:%S')}
    for t, x in (('de.json', de), ('duyet.json', duyet), ('trang_thai_dung.json', dung)):
        K.ghi_json(tm / t, x)
    return ma


def cho_xong():
    het = time.time() + 40
    while goi('/api/clip/yt')['lo']['chay'] and time.time() < het:
        time.sleep(.1)
    return goi('/api/clip/kho')


tm = goc / 'kho' / 'L10-B18_luc_ma_sat'
tm.mkdir(parents=True)
m1, m2, m3 = clip(1), clip(2), clip(3)
yt = lambda r, ma: next(t for t in r['cau'] if t['ma'] == ma)['yt']                    # noqa: E731

print('A. Nối với kênh')
r = goi('/api/clip/kho')
check('chưa nối: kho vẫn mở được, nói rõ chưa có khoá', r['yt'] == {'khoa': False, 'kenh': None, 'dang_nhap': '', 'loi': '', 'lo': {'chay': False, 'ma': []}, 'onedrive': False}, r.get('yt') or r)
check('tiêu đề đề nghị: tên bài toán, bài trong sách, mã clip', yt(r, m1)['ten'] == 'Vật trượt số 1 | Vật lí 10, Bài 18 | L10-B18-C001', yt(r, m1))
check('chưa đăng nhập thì không đăng', 'chưa đăng nhập' in goi('/api/clip/yt/dang', {'cau': [{'ma': m1, 'ten': 'a'}]}).get('error', ''))
check('tệp khoá sai loại: nói cách làm lại', 'Desktop app' in goi('/api/clip/yt/khoa', {'chu': '{"web": {"client_id": "a", "client_secret": "b"}}'})['error'] and 'client_secret' in goi('/api/clip/yt/khoa', {'chu': 'abc'})['error'])
check('nhận tệp khoá', goi('/api/clip/yt/khoa', {'chu': json.dumps({'installed': {'client_id': 'id1', 'client_secret': 'BIMAT'}})})['khoa'] is True)
u = goi('/api/clip/yt/dang-nhap', {})['url']
q = {a: b[0] for a, b in parse_qs(urlsplit(u).query).items()}
check('đang chờ Thầy đăng nhập', goi('/api/clip/yt')['dang_nhap'] == 'cho')
urllib.request.urlopen(f"{q['redirect_uri']}/?state={q['state']}&code=dung", timeout=10).read()
r = goi('/api/clip/yt')
check('nối xong: có tên kênh, không lộ khoá ra trang', r['kenh']['ten'] == 'Lớp lý Thầy Tài' and r['dang_nhap'] == 'xong' and 'BIMAT' not in json.dumps(r) and 'lau dai' not in json.dumps(r), r)

print('B. Đăng')
ten = {m: yt(goi('/api/clip/kho'), m)['ten'] for m in (m1, m2, m3)}
check('tiêu đề trống, quá dài, có dấu <: không nhận', all('tiêu đề' in goi('/api/clip/yt/dang', {'cau': [{'ma': m1, 'ten': t}]}).get('error', '') for t in ('  ', 'a' * 101, 'a<b')) and 'chưa chọn' in goi('/api/clip/yt/dang', {'cau': []})['error'])
vb = K.doc_kich_ban(m3)
K.ghi_tep(tm / f'{m3}.txt', vb + '// sửa\n')
check('kịch bản vừa sửa, chưa duyệt và dựng lại: không đăng video cũ', 'dựng ở bước 3' in goi('/api/clip/yt/dang', {'cau': [{'ma': m3, 'ten': 'a'}]}).get('error', '') and yt(goi('/api/clip/kho'), m3)['san'] is False)
K.ghi_tep(tm / f'{m3}.txt', vb)
G.cham = .6
r = goi('/api/clip/yt/dang', {'cau': [{'ma': m1, 'ten': 'Thầy  đặt tên'}, {'ma': m2, 'ten': ten[m2]}]})
check('bấm Đăng: chạy nền, từng clip có tình trạng', r.get('yt', {}).get('lo', {}).get('chay') is True and yt(r, m2)['tt'] in ('cho', 'dang'), r.get('error') or r['yt'])
check('đang đăng: không đăng chồng, không dọn, không ngắt kênh, không dựng lại video đó', 'Đang đăng' in goi('/api/clip/yt/dang', {'cau': [{'ma': m3, 'ten': 'a'}]}).get('error', '') and 'đợi xong' in goi('/api/clip/yt/don', {'ma': [m1]}).get('error', '')
      and 'Đang đăng' in goi('/api/clip/yt/thoat', {}).get('error', '') and 'đang được đăng' in goi('/api/clip/lo', {'ma': [m1]}).get('error', ''))
r, G.cham = cho_xong(), 0
v1 = G.video[yt(r, m1)['id']]
check('đăng xong: đúng tiêu đề Thầy sửa, không công khai, mô tả có mã clip', r['yt']['lo']['ket_qua']['xong'] == 2 and v1['snippet']['title'] == 'Thầy đặt tên' and v1['status']['privacyStatus'] == 'unlisted' and v1['snippet']['description'].startswith('Lời giải chi tiết một bài tập Vật lí 10, Bài 18: Lực ma sát.') and f'Mã clip: {m1}' in v1['snippet']['description'], v1)
check('vừa đăng: còn phải đợi 24 giờ, chưa dọn được', yt(r, m1)['tt'] == 'da_len' and '24 giờ' in yt(r, m1)['kiem']['cho'][0] and yt(r, m1)['don'] is False, yt(r, m1))
check('đăng lại đúng video đó: không cho', 'đã lên YouTube rồi' in goi('/api/clip/yt/dang', {'cau': [{'ma': m1, 'ten': 'a'}]}).get('error', ''))
check('nhật ký không ghi khoá', not any(x in (goc / 'kho' / '_viec_dang.log').read_text(encoding='utf-8') for x in ('BIMAT', 'lau dai', 'Bearer')))
G.hong = [('POST /upload', 403, 'uploadLimitExceeded')]
goi('/api/clip/yt/dang', {'cau': [{'ma': m3, 'ten': ten[m3]}]})
r = cho_xong()
check('chạm giới hạn của kênh: nói rõ phải làm gì', yt(r, m3)['tt'] == 'hong' and '24 giờ' in yt(r, m3)['loi'] and r['yt']['lo']['ket_qua']['loi'], yt(r, m3))
K.youtube().ghi_so(tm, m3, trang_thai='dang', phien='x', pct=40, loi='')
check('máy tắt giữa chừng: hiện đăng dở, đăng tiếp được', yt(goi('/api/clip/kho'), m3)['tt'] == 'do' and yt(goi('/api/clip/kho'), m3)['san'])

print('C. Kiểm, dọn')
K.youtube().ghi_so(tm, m1, luc=K.youtube().gio(time.time() - 90000))
r = goi('/api/clip/yt/kiem', {})
check('đủ điều kiện sau 24 giờ', yt(r, m1)['don'] is True and yt(r, m2)['don'] is False, (yt(r, m1), yt(r, m2)))
v1['status']['privacyStatus'] = 'private'
r = goi('/api/clip/yt/don', {'ma': [m1]})
check('ngay lúc dọn mà YouTube đổi ý: giữ tệp, nói lí do', 'riêng tư' in r['don'][m1]['giu'] and (tm / 'video' / f'{m1}.mp4').is_file() and yt(r, m1)['don'] is False, r.get('don') or r)
check('sai chế độ xem nhưng video đã nằm trên kênh: không cho đăng thêm bản nữa', yt(r, m1)['duoc'] is False and 'đã lên YouTube rồi' in goi('/api/clip/yt/dang', {'cau': [{'ma': m1, 'ten': 'a'}]}).get('error', ''))
v1['status']['privacyStatus'] = 'unlisted'
K.youtube().ghi_so(tm, m1, trang_thai='hong', loi='thử')
check('sổ ghi hỏng mà đã có video trên kênh: vẫn không đăng trùng', 'đã lên YouTube rồi' in goi('/api/clip/yt/dang', {'cau': [{'ma': m1, 'ten': 'a'}]}).get('error', ''))
K.youtube().ghi_so(tm, m1, trang_thai='da_len', loi='')
check('trang web khác gọi vào: từ chối', CL.post('/api/clip/yt/don', json={'ma': [m1]}, headers={'Origin': 'https://trang-la.com'}).status_code == 403 and CL.post('/api/clip/yt/kiem', json={}, headers={'Origin': 'http://localhost'}).status_code == 200)
db.update_settings({'onedrive_dir': str(goc / 'OneDrive')})
(goc / 'OneDrive').write_text('x')
check('chưa chép được kho sang OneDrive: chưa dọn gì', 'OneDrive' in goi('/api/clip/yt/don', {'ma': [m1]}).get('error', '') and (tm / 'video' / f'{m1}.mp4').is_file())
(goc / 'OneDrive').unlink()
r = goi('/api/clip/yt/don', {'ma': [m1]})
check('dọn: lấy lại cả video lẫn dự án, chỉ của clip đó', r['don'][m1] == {'mb': 3, 'giu': ''} and not (tm / 'video' / f'{m1}.mp4').exists() and sorted(d.name[:12] for d in (goc / 'studio' / 'du_an').iterdir()) == ['l10_b18_c002', 'l10_b18_c003'], r.get('don') or r)
sao = goc / 'OneDrive' / 'Kho clip giải bài' / tm.name
check('kho chữ đã chép sang OneDrive, không kèm video', (sao / f'{m1}.txt').is_file() and (sao / 'youtube.json').is_file() and not list(sao.rglob('*.mp4')))
t = next(t for t in r['cau'] if t['ma'] == m1)
check('đã dọn: bước 3 không coi là thiếu video để dựng lại', t['buoc'] == 'da_dung' and t['da_don'] is True and t['dai'] == 93.43 and t['yt']['xoa_mb'] == 3, t)
giu_v = G.video.pop(yt(r, m1)['id'])
t = next(t for t in goi('/api/clip/yt/kiem', {})['cau'] if t['ma'] == m1)
check('đã dọn mà video biến khỏi kênh: báo mất, lại tính là thiếu video để dựng lại', t['yt']['kiem']['mat'] is True and t['buoc'] == 'da_duyet', t)
G.video[giu_v['id']] = giu_v
goi('/api/clip/yt/kiem', {})
K.ghi_tep(tm / f'{m1}.txt', '# Bản mới\nChào các em.\n')
t = next(t for t in goi('/api/clip/kho')['cau'] if t['ma'] == m1)
check('sửa kịch bản sau khi dọn: lại phải duyệt, dựng', t['buoc'] == 'da_sua' and t['yt']['san'] is False, t)
cu = yt(goi('/api/clip/kho'), m1)['id']
clip(1, '# Bản mới\nChào các em.\n', 500_000)
check('dựng bản mới: đăng được bản mới', (lambda y: y['san'] and y['moi'] and not y['don'])(yt(goi('/api/clip/kho'), m1)))
goi('/api/clip/yt/dang', {'cau': [{'ma': m1, 'ten': 'Bản mới'}]})
y = yt(cho_xong(), m1)
check('mã clip giữ nguyên, link mới, nhớ link cũ để Thầy xoá', y['id'] != cu and y['cu'] == [cu] and y['tt'] == 'da_len' and y['xoa'] == '', y)
check('xem khung dọc: phần YouTube vẫn nói về bản ngang', yt(goi('/api/clip/kho?khung=doc'), m1)['id'] == y['id'])
(tm / 'youtube.json').write_bytes(bytes(300))
check('sổ link hỏng ruột: báo tên tệp, không lẳng lặng làm sổ mới', 'youtube.json' in goi('/api/clip/kho').get('error', ''))
G.dong()
TMP.cleanup()
print(f'\n{ok} đạt, {fail} trượt')
sys.exit(1 if fail else 0)
