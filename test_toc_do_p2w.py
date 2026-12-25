"""
test_toc_do_p2w.py — tăng tốc PDF → Word mà KHÔNG đổi kết quả (24/12/2026):
  1. core/pdf_page_memo: dò bảng / vị trí ảnh mỗi trang một lần, kết quả y như PyMuPDF
  2. pdf_word_figures._decor_xrefs: tính 1 lần cho mỗi file, lưu ra đĩa theo nội dung
  3. figure_rules.is_blank_page: trang scan không phải chờ quét ảnh trang trí cả tài liệu
  4. core/nhat_ky_p2w: nhật ký thời gian từng lần chuyển, từng trang

    python test_toc_do_p2w.py
"""
import io
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
os.environ['P2W_NHAT_KY'] = '1'

import fitz                                                   # noqa: E402
from PIL import Image, ImageDraw                              # noqa: E402
from core import pdf_page_memo as memo                        # noqa: E402
from core import pdf_word_figures as W                        # noqa: E402
from core import figure_rules as FR                           # noqa: E402
from core import nhat_ky_p2w as nk                            # noqa: E402

npass = nfail = 0
TMP = Path(tempfile.mkdtemp(prefix='tmp_tocdo_'))


def check(cond, msg):
    global npass, nfail
    if cond:
        npass += 1
        print('  PASS  ' + msg)
    else:
        nfail += 1
        print('  FAIL  ' + msg)


def png(seed: int, size=(120, 80)) -> bytes:
    im = Image.new('RGB', size, (255, 255, 255))
    d = ImageDraw.Draw(im)
    for k in range(6):
        d.line([(k * 17 + seed, 0), (size[0] - k * 11, size[1])], fill=(seed * 37 % 255, k * 40, 90), width=3)
    d.text((8, 8), f'hinh {seed}', fill=(0, 0, 0))
    b = io.BytesIO()
    im.save(b, 'PNG')
    return b.getvalue()


def make_pdf(path: Path, n_pages=4, logo=True, scan_page=False) -> Path:
    """Mỗi trang: chữ + 1 bảng kẻ ô 2×3 + (logo nhỏ lặp mọi trang) + 1 hình riêng.
    Trang 1 có thêm cùng một hình dán 2 lần. scan_page → thêm 1 trang chỉ có ảnh phủ kín."""
    doc = fitz.open()
    logo_png = png(99, (60, 60))
    for p in range(n_pages):
        page = doc.new_page(width=595, height=842)
        page.insert_text((60, 60), f'Câu {p + 1}. Một vật dao động điều hoà có đồ thị như hình bên, '
                                   f'tính chu kì và biên độ của vật.', fontsize=11)
        page.insert_text((60, 80), 'Biết gia tốc trọng trường g = 10 m/s2 và bỏ qua mọi ma sát.', fontsize=11)
        x0, y0, cw, rh = 60, 300, 110, 26
        for r in range(3):
            page.draw_line((x0, y0 + r * rh), (x0 + 3 * cw, y0 + r * rh))
        for c in range(4):
            page.draw_line((x0 + c * cw, y0), (x0 + c * cw, y0 + 2 * rh))
        for r in range(2):
            for c in range(3):
                page.insert_text((x0 + c * cw + 6, y0 + r * rh + 17), f't{p}{r}{c} = {r + c + p},5 s', fontsize=10)
        if logo:
            page.insert_image(fitz.Rect(500, 780, 550, 830), stream=logo_png)
        fig = png(p + 1)
        page.insert_image(fitz.Rect(350, 120, 500, 220), stream=fig)
        if p == 0:
            page.insert_image(fitz.Rect(60, 420, 210, 520), stream=fig)
    if scan_page:
        page = doc.new_page(width=595, height=842)
        page.insert_image(page.rect, stream=png(777, (600, 850)))
    doc.save(str(path))
    doc.close()
    return path


def native_tables(page):
    out = []
    for t in page.find_tables().tables:
        out.append((tuple(t.bbox), t.extract()))
    return out


def R(rs):
    return sorted(tuple(round(v, 3) for v in r) for r in rs)


# ══ 1. Bảng ══════════════════════════════════════════════════════════════════
print('\n── 1. Dò bảng một lần mỗi trang ──')
memo.forget_all()
pdf = make_pdf(TMP / 'de.pdf')
doc = fitz.open(str(pdf))
ref = {p: native_tables(doc[p]) for p in range(doc.page_count)}
check(all(len(v) >= 1 for v in ref.values()), 'PDF thử có bảng ở mọi trang')

calls = {'n': 0}
_orig_ft = fitz.Page.find_tables


def _count_ft(self, *a, **k):
    calls['n'] += 1
    return _orig_ft(self, *a, **k)


fitz.Page.find_tables = _count_ft
try:
    got = {p: [(t.bbox, t.extract()) for t in memo.tables(doc[p])] for p in range(doc.page_count)}
    check(got == ref, 'memo.tables: vùng bảng + nội dung ô y như find_tables')
    n1 = calls['n']
    again = {p: [(t.bbox, t.extract()) for t in memo.tables(doc[p])] for p in range(doc.page_count)}
    doc_b = fitz.open(str(pdf))
    other = {p: [(t.bbox, t.extract()) for t in memo.tables(doc_b[p])] for p in range(doc_b.page_count)}
    check(again == ref and other == ref and calls['n'] == n1 == doc.page_count,
          f'gọi lại / mở file lần hai: không dò lại (find_tables chạy {calls["n"]} lần cho {doc.page_count} trang)')
    # Table.extract() của PyMuPDF đọc biến toàn cục của lần find_tables GẦN NHẤT
    t0 = memo.tables(doc[0])[0]
    doc[3].find_tables()
    check(t0.extract() == ref[0][0][1], 'nội dung ô chép ngay lúc dò — không sai khi trang khác được dò sau đó')
    rows = t0.extract()
    rows[0][0] = 'SỬA'
    check(memo.tables(doc[0])[0].extract() == ref[0][0][1], 'bên gọi sửa kết quả không làm bẩn bản nhớ')
    mem = fitz.open(stream=open(pdf, 'rb').read(), filetype='pdf')
    n2 = calls['n']
    memo.tables(mem[0]); memo.tables(mem[0])
    check(calls['n'] == n2 + 2, 'tài liệu mở từ bộ nhớ (không có tên file) → không nhớ, gọi thẳng PyMuPDF')
    doc_b.close(); mem.close()
finally:
    fitz.Page.find_tables = _orig_ft

# ══ 2. Vị trí ảnh ════════════════════════════════════════════════════════════
print('\n── 2. Vị trí ảnh ──')
ok = True
for p in range(doc.page_count):
    page = doc[p]
    for im in page.get_images(full=True):
        ok &= R(memo.image_rects(page, im[0])) == R(page.get_image_rects(im[0]))
check(ok, 'memo.image_rects = page.get_image_rects cho mọi ảnh, mọi trang')
x_fig1 = [im[0] for im in doc[0].get_images(full=True)]
check(any(len(memo.image_rects(doc[0], x)) == 2 for x in x_fig1), 'cùng một hình dán 2 lần trên trang → đủ 2 vị trí')
check(memo.has_big_image(doc[0], 0.25) is False and memo.any_big_image(doc[0], 0.25) is False,
      'trang đề thường: không có ảnh phủ ≥ 25 % trang')

# ══ 3. Ảnh trang trí lặp ═════════════════════════════════════════════════════
print('\n── 3. Ảnh trang trí lặp (_decor_xrefs) ──')


def decor_ref(d):
    """Cách tính gốc (trước 24/12/2026), gọi thẳng PyMuPDF."""
    pages_of, pages_at, xrefs_at = {}, {}, {}
    for pno in range(d.page_count):
        pg = d[pno]
        for im in pg.get_images(full=True):
            pages_of.setdefault(im[0], set()).add(pno)
            for r in pg.get_image_rects(im[0]):
                k = tuple(round(v / 2) for v in (r.x0, r.y0, r.x1, r.y1))
                pages_at.setdefault(k, set()).add(pno)
                xrefs_at.setdefault(k, set()).add(im[0])
    need = max(3, (d.page_count + 1) // 2)
    out = {x for x, ps in pages_of.items() if len(ps) >= need}
    for k, ps in pages_at.items():
        if len(ps) >= need:
            out |= xrefs_at[k]
    return out


memo.DECOR_DIR = TMP / '_decor'
W._DECOR_CACHE.clear()
dref = decor_ref(doc)
check(len(dref) >= 1, 'PDF thử có logo lặp mọi trang')
check(W._decor_xrefs(doc) == dref, '_decor_xrefs = cách tính gốc')
check(not memo.DECOR_DIR.exists(), 'tài liệu nhỏ (tính nhanh) không ghi gì ra đĩa')

_orig_ir = memo.image_rects


def _boom(*a, **k):
    raise AssertionError('không được tính lại')


doc2 = fitz.open(str(pdf))
memo.image_rects = _boom
try:
    check(W._decor_xrefs(doc2) == dref, 'mở file lần hai → dùng lại, không quét lại')
finally:
    memo.image_rects = _orig_ir
doc2.close()

# lưu đĩa theo NỘI DUNG file: bản sao ở đường dẫn khác vẫn dùng lại
W._DECOR_CACHE.clear(); memo.forget_all()
save_min = W.DECOR_SAVE_MIN_S
W.DECOR_SAVE_MIN_S = 0.0
try:
    d3 = fitz.open(str(pdf))
    W._decor_xrefs(d3)
    d3.close()
    files = list(memo.DECOR_DIR.glob('*.json')) if memo.DECOR_DIR.exists() else []
    check(len(files) == 1, 'tài liệu tính lâu → lưu kết quả ra đĩa')
    copy = TMP / 'ban_sao' / '0.pdf'
    copy.parent.mkdir()
    shutil.copy(pdf, copy)
    W._DECOR_CACHE.clear(); memo.forget_all()
    d4 = fitz.open(str(copy))
    memo.image_rects = _boom
    try:
        check(W._decor_xrefs(d4) == dref, 'cùng nội dung, đường dẫn khác (lần tải lên sau) → đọc từ đĩa, không quét')
    finally:
        memo.image_rects = _orig_ir
    d4.close()
    # file KHÁC ghi đè lên cùng đường dẫn → không lấy nhầm
    time.sleep(0.05)
    make_pdf(copy, n_pages=4, logo=False)
    d5 = fitz.open(str(copy))
    check(W._decor_xrefs(d5) == decor_ref(d5) != dref, 'file khác ghi đè cùng đường dẫn → tính lại, không lấy nhầm')
    d5.close()
finally:
    W.DECOR_SAVE_MIN_S = save_min

# ══ 4. Tài liệu bị sửa trong bộ nhớ ══════════════════════════════════════════
print('\n── 4. Ẩn logo chìm (sửa trong bộ nhớ) ──')
W._DECOR_CACHE.clear(); memo.forget_all()
d6 = fitz.open(str(pdf))
n_hide = sum(FR.hide_decor_images(d6[p]) for p in range(d6.page_count))
check(n_hide >= 1 and getattr(d6, '_vl_mutated', False) is True, f'hide_decor_images ẩn logo ({n_hide}) và đánh dấu tài liệu đã sửa')
check(memo.file_id(d6) is None and memo.file_id(d6, even_mutated=True) is not None,
      'tài liệu đã sửa → không dùng bản nhớ nữa (đi thẳng PyMuPDF)')
ok = True
for p in range(d6.page_count):
    for im in d6[p].get_images(full=True):
        ok &= R(memo.image_rects(d6[p], im[0])) == R(d6[p].get_image_rects(im[0]))
check(ok, 'sau khi ẩn logo: image_rects vẫn y như PyMuPDF trên chính bản đã sửa')
d7 = fitz.open(str(pdf))
ok = all(R(memo.image_rects(d7[p], im[0])) == R(d7[p].get_image_rects(im[0]))
         for p in range(d7.page_count) for im in d7[p].get_images(full=True))
check(ok and W._decor_xrefs(d7) == dref, 'bản mở khác của cùng file không bị ảnh hưởng')
d6.close(); d7.close()

# ══ 5. Trang trắng / trang scan ══════════════════════════════════════════════
print('\n── 5. is_blank_page ──')
W._DECOR_CACHE.clear(); memo.forget_all()
pdf_s = make_pdf(TMP / 'scan.pdf', n_pages=4, scan_page=True)
ds = fitz.open(str(pdf_s))
_orig_decor = W._decor_xrefs
W._decor_xrefs = _boom
try:
    check(memo.has_big_image(ds[4], 0.25) and memo.any_big_image(ds[4], 0.25), 'trang scan: có ảnh phủ ≥ 25 % trang')
    check(FR.is_blank_page(ds[4]) is False, 'trang scan → không phải trang trắng, KHÔNG cần quét ảnh trang trí cả tài liệu')
finally:
    W._decor_xrefs = _orig_decor
check(FR.is_blank_page(ds[0]) is False, 'trang đề có chữ → không phải trang trắng')
ds.close()
# trang chỉ có logo lặp → vẫn là trang trắng như trước
dl = fitz.open()
lg = png(5, (60, 60))
for p in range(5):
    pg = dl.new_page(width=595, height=842)
    pg.insert_image(fitz.Rect(500, 780, 550, 830), stream=lg)
    if p < 4:
        pg.insert_text((60, 60), 'Câu 1. Nội dung của đề nằm ở đây, đủ dài để không phải trang trắng. ' * 2, fontsize=10)
dl.save(str(TMP / 'logo.pdf')); dl.close()
dl = fitz.open(str(TMP / 'logo.pdf'))
check(FR.is_blank_page(dl[4]) is True, 'trang chỉ có logo lặp → vẫn là trang trắng')
dl.close()
doc.close()

# ══ 6. Nhật ký thời gian ═════════════════════════════════════════════════════
print('\n── 6. Nhật ký thời gian ──')
nk.LOG_PATH = TMP / 'nhat_ky' / 'p2w_thoi_gian.jsonl'
nk.moc('x'); nk.trang(1, 1.0, 'ai'); nk.dem('y'); nk.ket_thuc(None)
check(not nk.LOG_PATH.exists(), 'không có lần chuyển nào đang mở → mọi hàm không làm gì, không lỗi')
lan = nk.bat_dau(file='de.docx', trang='1-3')
check(lan is not None and nk.bat_dau(file='khac') is None, 'một lúc chỉ một lần chuyển được ghi')
time.sleep(0.02); nk.moc('phan_loai')
nk.trang(2, 12.34, 'ai', scan=True, ket='ngo', ghi_chu='có thể thiếu chữ',
         lan=[{'model': 'auto', 's': 5.0, 'kq': 'khối $$ rác'}, {'model': 'gemini-x', 's': 7.3, 'kq': 'đạt'}])
nk.trang(1, 0, 'dem')
nk.dem('gui_lai')
nk.ket_thuc(lan, cach='hybrid', loi='')
recs = nk.doc_nhat_ky()
r = recs[-1] if recs else {}
check(len(recs) == 1 and r.get('file') == 'de.docx' and r.get('cach') == 'hybrid' and 'phan_loai' in r.get('buoc', {})
      and r.get('dem') == {'gui_lai': 1} and 'loi' not in r, 'ghi đúng một dòng: file, cách, bước, số lần gửi lại')
check([t['trang'] for t in r.get('trang_doc', [])] == [1, 2] and r['trang_doc'][1]['lan'][0]['kq'] == 'khối $$ rác'
      and r['trang_doc'][0] == {'trang': 1, 's': 0, 'nguon': 'dem'}, 'từng trang: nguồn, thời gian, từng lần đọc và lý do')
check(nk.bat_dau(file='sau') is not None, 'đóng xong → mở được lần kế')
nk.ket_thuc(nk._cur[0])
os.environ['P2W_NHAT_KY'] = '0'
check(nk.bat_dau(file='tat') is None, 'P2W_NHAT_KY=0 → tắt')
os.environ['P2W_NHAT_KY'] = '1'

# _read_page_checked ghi từng lần đọc
from core import pdf_to_word as P                              # noqa: E402
GOOD = ('**Câu 1.** Một vật dao động điều hoà với phương trình $x = 5\\cos(4\\pi t)$ (cm). '
        'Chu kì dao động của vật là\n\n**A.** 0,5 s.\n\n**B.** 1 s.\n\n**C.** 2 s.\n\n**D.** 4 s.\n')
seq = iter([RuntimeError('AI trả lệch dạng'), GOOD])
_orig_one, _orig_direct = P._gemini_one_page, P._direct_models


def _fake_one(*a, **k):
    v = next(seq)
    if isinstance(v, Exception):
        raise v
    return v


P._gemini_one_page = _fake_one
P._direct_models = lambda skip=None: ['gemini-du-phong']
lan = nk.bat_dau(file='trang.docx')
try:
    fig_dir = TMP / 'figs'
    fig_dir.mkdir()
    res = P._read_page_checked(0, (b'', 100, 100), fig_dir, pdf, False, 'ag/model-chinh',
                               gemini_api_key='k', page_text='')
finally:
    P._gemini_one_page, P._direct_models = _orig_one, _orig_direct
    nk.ket_thuc(lan)
t = (nk.doc_nhat_ky()[-1].get('trang_doc') or [{}])[0]
check(res.get('md') == GOOD and not res.get('failed'), '_read_page_checked vẫn trả kết quả như cũ')
check(t.get('nguon') == 'ai' and t.get('ket') == 'dat' and [x['model'] for x in t.get('lan', [])] == ['ag/model-chinh', 'gemini-du-phong']
      and 'lệch dạng' in t['lan'][0]['kq'] and t['lan'][1]['kq'] == 'đạt',
      'nhật ký trang: lần 1 hỏng (lý do) → đọc lại bằng model dự phòng → đạt')

# ══ 7. Máy chủ ODL bật ở luồng nền ═══════════════════════════════════════════
# Trước 24/12/2026 chế độ lai đứng chờ máy chủ ODL (Java) bật xong TRƯỚC khi phân loại trang:
# lúc máy chủ nguội mất 45–78 s dù 0 trang đi ODL. Nay chỉ chờ ở chỗ thật sự gọi ODL.
print('\n── 7. Máy chủ ODL: bật ở luồng nền, chỉ chờ khi thật sự gọi ODL ──')
import threading                                               # noqa: E402

pdf6 = make_pdf(TMP / 'de6.pdf', n_pages=6)
_goc = {k: getattr(P, k) for k in ('_ensure_odl_server', '_classify_pages', '_read_page_checked',
                                   '_odl_text_only', '_odl_defects', '_convert_via_odl',
                                   '_convert_via_hybrid', 'odl_available', 'java_available', 'find_pandoc')}
order, msgs = [], []
mo = threading.Event()


def _say(_s, m):
    msgs.append(m)


def _server_nguoi(progress_cb=None):        # máy chủ nguội: bật mãi chưa xong
    mo.wait(60)
    order.append('server')
    return True


def _server_cham(progress_cb=None):         # bật xong sau 0,5 s
    time.sleep(0.5)
    order.append('server')
    return True


def _trang_ai(idx, img, fig_dir, pdf_path, is_scan, model, odl=None, **k):
    order.append(f'ai{idx + 1}')
    return {'md': GOOD.replace('Câu 1.', f'Câu {idx + 1}.'), 'cache': False, 'failed': False, 'note': ''}


def _trang_ai_hong_1(idx, img, fig_dir, pdf_path, is_scan, model, odl=None, **k):
    if idx == 0:                            # AI không đọc được trang 1 → thang dự phòng gọi ODL
        return {'md': odl(), 'cache': False, 'failed': False, 'note': ''}
    return _trang_ai(idx, img, fig_dir, pdf_path, is_scan, model)


def _odl_gia(pdf_path, work_dir, page_range, progress_cb=None):
    order.append('odl:' + str(page_range))
    return f'**Câu 9.** Chữ của dải trang ODL {page_range}.\n'


def _via_odl_gia(pdf_path, work_dir, **k):
    order.append('via_odl')
    p = Path(work_dir) / 'ca_tai_lieu.md'
    p.write_text('**Câu 1.** Cả tài liệu đi ODL.\n', encoding='utf-8')
    return p


try:
    P._read_page_checked = _trang_ai
    P._odl_text_only = _odl_gia
    P._odl_defects = lambda md, text: []
    P._convert_via_odl = _via_odl_gia

    # (a) mọi trang đi AI + máy chủ nguội → không chờ, không gọi ODL
    P._ensure_odl_server = _server_nguoi
    P._classify_pages = lambda p, idxs, scan_set=None: set(idxs)
    t0 = time.time()
    warm = P._OdlWarmup(emit=_say)
    md_a, _st = P._convert_via_hybrid(pdf6, TMP / 'w_a', gemini_api_key='k', progress_cb=_say, odl_warm=warm)
    dt = time.time() - t0
    check(dt < 20 and warm.ok is None and sorted(order) == [f'ai{i}' for i in range(1, 7)],
          f'0 trang đi ODL + máy chủ nguội → KHÔNG chờ máy chủ ({dt:.1f} s), không gọi ODL')
    check(not any('khởi động' in m for m in msgs) and md_a.read_text(encoding='utf-8').count('Câu ') == 6,
          'không báo "Đang khởi động OpenDataLoader…", đủ 6 trang')

    # (b) lời gọi từ convert_pdf_to_word: nhánh lai không còn đứng chờ trước khi phân loại
    bat = {}

    class _Dung(Exception):
        pass

    def _hybrid_gia(pdf_path, work_dir, **k):
        bat.update(k)
        raise _Dung()
    P._convert_via_hybrid = _hybrid_gia
    P.odl_available = P.java_available = lambda: True
    P.find_pandoc = lambda: 'pandoc'
    t0 = time.time()
    try:
        P._convert_pdf_to_word_impl(str(pdf6), str(TMP / 'b.docx'), method='hybrid', gemini_api_key='k')
        toi = False
    except _Dung:
        toi = True
    w_b = bat.get('odl_warm')
    check(toi and time.time() - t0 < 20 and isinstance(w_b, P._OdlWarmup) and w_b.ok is None,
          'convert_pdf_to_word (lai): vào đọc trang NGAY, máy chủ ODL bật ở luồng nền')
    P._convert_via_hybrid = _goc['_convert_via_hybrid']
    mo.set()                                # cho 2 luồng nền "máy chủ nguội" kết thúc
    check(warm.wait() is True and w_b.wait() is True, 'chờ muộn hơn vẫn nhận đúng kết quả bật máy chủ')

    # (c) có dải trang chữ giao ODL → chờ máy chủ bật xong RỒI mới gọi ODL; trang AI không chờ
    order.clear(); msgs.clear()
    P._ensure_odl_server = _server_cham
    P._classify_pages = lambda p, idxs, scan_set=None: {5}
    lan = nk.bat_dau(file='co_odl.docx')
    md_c, _st = P._convert_via_hybrid(pdf6, TMP / 'w_c', gemini_api_key='k', progress_cb=_say,
                                      odl_warm=P._OdlWarmup(emit=_say))
    nk.ket_thuc(lan)
    r = nk.doc_nhat_ky()[-1]
    check(order == ['ai6', 'server', 'odl:1-5'],
          'có dải trang ODL → máy chủ bật xong mới gọi ODL; trang AI đọc trước, không chờ')
    check('dải trang ODL 1-5' in md_c.read_text(encoding='utf-8') and sum('Đang khởi động' in m for m in msgs) == 1,
          'kết quả ODL vào tài liệu; báo "Đang khởi động OpenDataLoader server…" đúng một lần')
    check((r.get('cho') or {}).get('khoi_dong_odl', 0) >= 0.3 and 'khoi_dong_odl' not in r.get('buoc', {}),
          'nhật ký: thời gian dải ODL đứng chờ ghi riêng ("cho"), không thành bước nối tiếp')

    # (d) trang AI hỏng → dự phòng ODL cũng chờ máy chủ trước
    order.clear()
    P._classify_pages = lambda p, idxs, scan_set=None: set(idxs)
    P._read_page_checked = _trang_ai_hong_1
    md_d, _st = P._convert_via_hybrid(pdf6, TMP / 'w_d', gemini_api_key='k', odl_warm=P._OdlWarmup())
    check('odl:1' in order and order.index('server') < order.index('odl:1')
          and 'dải trang ODL 1.' in md_d.read_text(encoding='utf-8'),
          'trang AI hỏng → dự phòng ODL: chờ máy chủ bật xong mới gọi')
    P._read_page_checked = _trang_ai

    # (e) không có trang phức tạp → cả tài liệu đi ODL: chờ như cũ, ghi mốc 'khoi_dong_odl'
    order.clear()
    P._classify_pages = lambda p, idxs, scan_set=None: set()
    lan = nk.bat_dau(file='toan_chu.docx')
    md_e, _st = P._convert_via_hybrid(pdf6, TMP / 'w_e', gemini_api_key='k', odl_warm=P._OdlWarmup())
    nk.ket_thuc(lan)
    r = nk.doc_nhat_ky()[-1]
    check(order == ['server', 'via_odl'] and r.get('buoc', {}).get('khoi_dong_odl', 0) >= 0.3 and 'cho' not in r,
          'tài liệu toàn trang chữ → chờ máy chủ rồi mới gọi ODL, nhật ký có bước "khoi_dong_odl"')

    # (f) không truyền odl_warm (gọi lẻ) → chạy như trước, không chờ gì
    order.clear()
    P._ensure_odl_server = _server_nguoi    # nếu có ai gọi sẽ treo → lộ ngay
    md_f, _st = P._convert_via_hybrid(pdf6, TMP / 'w_f', gemini_api_key='k')
    check(order == ['via_odl'], 'không truyền odl_warm → không đụng tới máy chủ')

    # (g) máy chủ không bật được / hàm bật ném lỗi → wait() trả False, báo đúng một lần, không ném
    msgs.clear()

    def _server_loi(progress_cb=None):
        raise OSError('không tìm thấy exe')
    P._ensure_odl_server = _server_loi
    w = P._OdlWarmup(emit=_say)
    check(w.wait() is False and w.wait(parallel=False) is False
          and sum('không khởi động được' in m for m in msgs) == 1,
          'máy chủ không bật được → báo "tiếp tục với fallback" đúng một lần, không ném lỗi')
finally:
    mo.set()
    for k, v in _goc.items():
        setattr(P, k, v)

# Không bật TRÙNG máy chủ: lần chuyển kế tiếp tới trong lúc máy chủ còn đang nạp mô hình
print('\n── 8. Máy chủ ODL: không bật trùng ──')
import subprocess as _sp                                       # noqa: E402

spawn = []


class _ProcGia:
    def __init__(self, *a, **k):
        spawn.append(a[0] if a else None)
        self.rc = None

    def poll(self):
        return self.rc


def _san_sang_sau(n):
    """Giả _odl_server_ready: n lần đầu trả False (chưa nghe cổng), sau đó True."""
    dem = [0]
    khoa = threading.Lock()

    def f():
        with khoa:
            dem[0] += 1
            return dem[0] > n
    return f


_g8 = (P._odl_server_ready, _sp.Popen, P.ODL_HYBRID_EXE, P._ODL_PROC[0])
try:
    _sp.Popen = _ProcGia
    P.ODL_HYBRID_EXE = Path(sys.executable)
    P._ODL_PROC[0] = None
    # hai lần chuyển gần như cùng lúc, máy chủ nguội → chỉ MỘT tiến trình được bật
    P._odl_server_ready = _san_sang_sau(4)
    kq = []
    ths = [threading.Thread(target=lambda: kq.append(P._ensure_odl_server())) for _ in range(2)]
    for th in ths:
        th.start()
    for th in ths:
        th.join(60)
    check(kq == [True, True] and len(spawn) == 1 and '--port' in spawn[0],
          f'2 luồng cùng cần máy chủ lúc nguội → bật đúng 1 tiến trình (đã bật {len(spawn)})')
    # lần chờ trước hết giờ nhưng tiến trình còn sống (đang nạp mô hình) → chờ tiếp, không bật thêm
    P._odl_server_ready = _san_sang_sau(2)
    check(P._ensure_odl_server() is True and len(spawn) == 1, 'tiến trình đã bật còn sống → chỉ chờ tiếp, không bật cái thứ hai')
    # tiến trình đã chết → bật lại
    P._ODL_PROC[0].rc = 1
    P._odl_server_ready = _san_sang_sau(2)
    check(P._ensure_odl_server() is True and len(spawn) == 2, 'tiến trình đã chết → bật lại')
    # máy chủ đang chạy sẵn → không làm gì
    P._odl_server_ready = lambda: True
    check(P._ensure_odl_server() is True and len(spawn) == 2, 'máy chủ đang chạy → trả về ngay')
finally:
    P._odl_server_ready, _sp.Popen, P.ODL_HYBRID_EXE, P._ODL_PROC[0] = _g8

print(f'\n{npass} PASS, {nfail} FAIL')
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(1 if nfail else 0)
