"""
test_figure_rules.py — kiểm BỘ QUY TẮC CẮT + GẮN HÌNH (core/figure_rules.py).
Chạy offline (không gọi AI): PDF giả lập dựng bằng PyMuPDF, mỗi trang 1 tình huống.

    python test_figure_rules.py
"""
import io
import os
import sys
import tempfile

if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import fitz
from PIL import Image as PILImage, ImageDraw

from core import figure_rules as FR
from core.importer import (import_pdf, _align_fallback_images, _merge_vision_sections,
                           _is_answer_key_rows)
from core.shared_stem import link_shared_stems
from core.pdf_word_figures import collect_page_figures, _page_lines

FONT = r'C:\Windows\Fonts\times.ttf'
RES = {'pass': 0, 'fail': 0}


def check(cond, msg):
    RES['pass' if cond else 'fail'] += 1
    print(('  PASS  ' if cond else '  FAIL  ') + msg)


def graph_png(w=300, h=200, seed=0) -> bytes:
    """Ảnh 'đồ thị' giả: khung + trục + đường cong (đủ nét để không bị coi là nền)."""
    im = PILImage.new('RGB', (w, h), 'white')
    dr = ImageDraw.Draw(im)
    dr.rectangle([2, 2, w - 3, h - 3], outline='black', width=2)
    dr.line([20, h // 2, w - 10, h // 2], fill='black', width=2)
    dr.line([20, 10, 20, h - 10], fill='black', width=2)
    pts = [(20 + x, h // 2 - int((h // 3) * __import__('math').sin((x + seed * 13) / 25)))
           for x in range(0, w - 30, 3)]
    dr.line(pts, fill=(200, 0, 0), width=3)
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    return buf.getvalue()


def put(page, x, y, text, size=11):
    page.insert_text((x, y), text, fontsize=size, fontname='tnr', fontfile=FONT)


def build_pdf(path):
    doc = fitz.open()
    # ── Trang 1: G1 (đỉnh hình cao hơn dòng Câu), G2a, G3 ──────────────────
    p = doc.new_page(width=595, height=842)
    put(p, 50, 60, 'PHẦN I. Câu trắc nghiệm nhiều phương án lựa chọn.')
    put(p, 50, 100, 'Câu 1. Một vật dao động điều hòa với biên độ 5 cm và chu kì 2 s.')
    put(p, 50, 116, 'Tần số góc của dao động là bao nhiêu rad trên giây?')
    put(p, 60, 134, 'A. π rad/s.        B. 2π rad/s.')
    put(p, 60, 150, 'C. 3π rad/s.       D. 4π rad/s.')
    # G1: hình Câu 2 nổi phải, ĐỈNH cao hơn dòng "Câu 2" 15pt, kéo xuống cạnh phương án
    put(p, 50, 200, 'Câu 2. Hình bên là đồ thị li độ theo thời gian của')
    put(p, 50, 216, 'một vật dao động điều hòa. Chu kì dao động là')
    put(p, 60, 234, 'A. 1 s.     B. 2 s.')
    put(p, 60, 250, 'C. 3 s.     D. 4 s.')
    p.insert_image(fitz.Rect(400, 185, 540, 290), stream=graph_png(seed=1))
    # G2a: hình Câu 3 cạnh phương án Câu 3, dòng "Câu 4" chỉ chạm ĐÁY hình
    put(p, 50, 320, 'Câu 3. Một ô tô đi 20km theo hướng Bắc rồi đi 7km theo hướng Đông.')
    put(p, 60, 338, 'A. 27km.')
    put(p, 60, 354, 'B. 21,2km.')
    put(p, 60, 370, 'C. 13km.')
    put(p, 60, 386, 'D. 20,8km.')
    p.insert_image(fitz.Rect(400, 330, 540, 412), stream=graph_png(seed=2))
    put(p, 50, 408, 'Câu 4. Vật đi từ A đến B, độ dời trùng với quãng đường khi nào?')
    put(p, 60, 426, 'A. Đi thẳng.    B. Đi vòng.    C. Đi tròn.    D. Đứng yên.')
    # G3: hình đặt GIỮA trang dưới đề Câu 5 (không có chữ ngang hàng)
    put(p, 50, 470, 'Câu 5. Cho đồ thị vận tốc của một vật như hình dưới đây.')
    p.insert_image(fitz.Rect(220, 485, 380, 585), stream=graph_png(seed=3))
    put(p, 60, 605, 'A. 1 m/s.   B. 2 m/s.   C. 3 m/s.   D. 4 m/s.')
    # Câu 6 bắt đầu cuối trang, hình ở ĐẦU trang 2 (G4)
    put(p, 50, 700, 'Câu 6. Một con lắc lò xo dao động điều hòa có đồ thị động năng')
    put(p, 50, 716, 'theo thời gian như hình vẽ. Cơ năng của con lắc là')
    put(p, 60, 734, 'A. 0,1 J.   B. 0,2 J.')

    # ── Trang 2: G4 (câu dở trang trước), C3 (4 hình phương án), câu dẫn ────
    p = doc.new_page(width=595, height=842)
    p.insert_image(fitz.Rect(380, 50, 540, 140), stream=graph_png(seed=4))
    put(p, 60, 70, 'C. 0,3 J.   D. 0,4 J.')
    put(p, 50, 180, 'Câu 7. Đồ thị nào sau đây biểu diễn đúng định luật Boyle?')
    put(p, 60, 215, 'A.')
    p.insert_image(fitz.Rect(80, 195, 230, 275), stream=graph_png(seed=5))
    put(p, 300, 215, 'B.')
    p.insert_image(fitz.Rect(320, 195, 470, 275), stream=graph_png(seed=6))
    put(p, 60, 315, 'C.')
    p.insert_image(fitz.Rect(80, 295, 230, 375), stream=graph_png(seed=7))
    put(p, 300, 315, 'D.')
    p.insert_image(fitz.Rect(320, 295, 470, 375), stream=graph_png(seed=8))
    # Câu dẫn câu ghép + hình của đoạn dữ liệu
    put(p, 50, 420, 'Sử dụng các thông tin sau để trả lời câu 8 và câu 9:')
    put(p, 50, 436, 'Hình vẽ bên dưới là đồ thị áp suất theo thể tích của một khối khí.')
    p.insert_image(fitz.Rect(220, 445, 380, 540), stream=graph_png(seed=9))
    put(p, 50, 560, 'Câu 8. Nhiệt độ của khối khí ở trạng thái (2) là bao nhiêu kelvin?')
    put(p, 60, 576, 'A. 300 K.   B. 400 K.   C. 500 K.   D. 600 K.')
    put(p, 50, 600, 'Câu 9. Công khối khí thực hiện trong quá trình (1) sang (2) là')
    put(p, 60, 616, 'A. 100 J.   B. 200 J.   C. 300 J.   D. 400 J.')
    # Dòng vắt chữ thường "câu 10 bằng…" KHÔNG phải mốc câu
    put(p, 50, 660, 'PHẦN III. Thí sinh trả lời từ câu 1 đến')
    put(p, 50, 676, 'câu 10 bằng cách tô vào phiếu trả lời trắc nghiệm.')
    p.insert_image(fitz.Rect(400, 668, 540, 760), stream=graph_png(seed=10))
    put(p, 50, 700, 'Câu 1. Cho đồ thị tọa độ - thời gian của một vật như hình bên.')
    put(p, 50, 716, 'Tính tốc độ trung bình của vật theo km/h.')

    # ── Trang 3: tiêu đề chạy sát mép trên + "Câu" ngay dưới; bảng đáp án ──
    p = doc.new_page(width=595, height=842)
    put(p, 50, 30, 'Câu 2. Đồ thị dưới đây biểu diễn x = Acos(ωt + φ). Phương trình vận tốc là')
    p.insert_image(fitz.Rect(400, 40, 540, 120), stream=graph_png(seed=11))
    put(p, 60, 60, 'A. v = −40sin(4t) cm/s.')
    put(p, 60, 76, 'B. v = −40cos(4t) cm/s.')
    put(p, 60, 92, 'C. v = 40sin(4t) cm/s.')
    put(p, 60, 108, 'D. v = 40cos(4t) cm/s.')
    put(p, 50, 160, 'Câu 3. Một vật dao động điều hòa có tốc độ cực đại 20 cm/s. Tính biên độ.')
    # bảng đáp án kẻ ô
    x0, y0, cw, rh = 50, 200, 50, 20
    cells = [['1.B', '2.C', '3.A', '4.D', '5.B', '6.A'], ['7.C', '8.D', '9.A', '10.B', '11.C', '12.D']]
    for r, row in enumerate(cells):
        for c, txt in enumerate(row):
            rect = fitz.Rect(x0 + c * cw, y0 + r * rh, x0 + (c + 1) * cw, y0 + (r + 1) * rh)
            p.draw_rect(rect, color=(0, 0, 0), width=0.8)
            put(p, rect.x0 + 6, rect.y1 - 6, txt, size=10)

    # tiêu đề chạy (lặp mọi trang) sát mép trên
    for pg in doc:
        put(pg, 50, 14, 'THPT HÀ HUY TẬP                                   GV: TRẦN VĂN BÌNH', size=9)
    doc.save(path)
    doc.close()


def photo_png(w=200, h=240) -> bytes:
    """Ảnh 'chân dung' giả (khối màu đặc) cho trang bìa."""
    im = PILImage.new('RGB', (w, h), (30, 40, 70))
    ImageDraw.Draw(im).ellipse([60, 30, 140, 110], fill=(230, 190, 160))
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    return buf.getvalue()


def icon_png() -> bytes:
    im = PILImage.new('RGB', (40, 40), (24, 119, 242))
    ImageDraw.Draw(im).text((14, 10), 'f', fill='white')
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    return buf.getvalue()


def build_brand_pdf(path):
    """Đề giả có: trang bìa ảnh tác giả, trang nội dung (đồ thị có chữ chìm vắt ngang,
    bảng Đúng-Sai kẻ ô, biểu tượng Facebook), trang trắng chỉ có logo chìm."""
    doc = fitz.open()
    logo = graph_png(60, 60, seed=99)
    # trang 1: bìa
    p = doc.new_page(width=595, height=842)
    p.insert_image(fitz.Rect(150, 80, 450, 450), stream=photo_png())
    put(p, 150, 500, 'BỘ ĐỀ ÔN THI GIỮA HỌC KÌ 1 – LỚP 10', size=14)
    # trang 2: nội dung
    p = doc.new_page(width=595, height=842)
    put(p, 50, 100, 'PHẦN II. Câu trắc nghiệm đúng sai.')
    put(p, 50, 130, 'Câu 1. Cho đồ thị vận tốc của một vật như hình bên. Xét các phát biểu sau:')
    p.insert_image(fitz.Rect(400, 120, 540, 220), stream=graph_png(seed=21))
    put(p, 410, 175, 'TAILIEUONTHI.NET', size=10)            # chữ chìm vắt ngang hình
    rows = [('Phát biểu', 'Đ', 'S'), ('a) Vật chuyển động nhanh dần đều.', '', ''),
            ('b) Gia tốc của vật là 2 m/s².', '', ''), ('c) Quãng đường sau 2 s là 4 m.', '', '')]
    y = 300
    for r in rows:
        for x0, x1, t in ((50, 445, r[0]), (445, 495, r[1]), (495, 545, r[2])):
            p.draw_rect(fitz.Rect(x0, y, x1, y + 25), color=(0, 0, 0), width=0.8)
            if t:
                put(p, x0 + 5, y + 17, t)
        y += 25
    p.insert_image(fitz.Rect(60, 700, 100, 740), stream=icon_png())
    put(p, 105, 725, 'Facebook: Lý Thầy Tài')
    # trang 3: trắng — chỉ logo chìm + số trang
    p = doc.new_page(width=595, height=842)
    put(p, 290, 820, '3', size=9)
    # logo chìm lặp ở MỌI trang (ảnh trang trí) + tiêu đề quảng bá lặp 3 trang
    for k, pg in enumerate(doc):
        pg.insert_image(fitz.Rect(270, 600, 330, 660), stream=logo)
        put(pg, 200, 30, 'TÀI LIỆU KHÓA HỌC 2K11', size=10)
    doc.save(path)
    doc.close()


def _nf(s):
    import unicodedata
    s = unicodedata.normalize('NFC', s or '')
    return s.replace('­', '-').replace(' ', ' ')


def q_with(doc, num, startswith):
    for s in doc.sections:
        for q in s.questions:
            if q.number == num and _nf(q.text).startswith(_nf(startswith)):
                return q, s
    print(f'      (không thấy Câu {num} "{startswith}")')
    return None, None


def build_ly_thuyet_pdf(path):
    """Phiếu học của Thầy: lý thuyết xen "Minh họa n", hàng kẻ chấm, vạch màu bên trái khối ví dụ."""
    d = fitz.open()

    def dam(p, x, y, t, size=11):
        p.insert_text((x, y), t, fontsize=size, fontname='tnrb', fontfile=r'C:\Windows\Fonts\timesbd.ttf')

    def ke(p, y0, n):
        for k in range(n):
            p.draw_line((50, y0 + 18 * k), (560, y0 + 18 * k), dashes='[1 1] 0', width=.7)
        p.draw_rect(fitz.Rect(47, y0 - 60, 50, y0 + 18 * n), fill=(.9, .6, 0), color=None)
    p = d.new_page(width=595, height=842)
    dam(p, 150, 50, 'BÀI 16. LỰC TƯƠNG TÁC GIỮA HAI ĐIỆN TÍCH')
    dam(p, 52, 90, '1. Điện tích. Điện tích điểm')
    put(p, 52, 108, '- Điện tích là vật mang điện, vật tích điện hay vật bị nhiễm điện.')
    p.insert_image(fitz.Rect(420, 96, 550, 176), stream=graph_png(seed=31))            # lý thuyết 1
    put(p, 60, 215, 'Minh họa 1 (KNTT). Một quả cầu mang điện đặt gần thanh kim loại như hình vẽ,')
    put(p, 60, 231, 'hãy giải thích hiện tượng xảy ra với thanh.')
    p.insert_image(fitz.Rect(430, 236, 550, 306), stream=graph_png(seed=32))            # Minh họa 1
    ke(p, 330, 5)
    dam(p, 52, 445, '2. Sự tương tác giữa hai điện tích')
    put(p, 52, 463, '- Hai điện tích cùng dấu thì đẩy nhau, hai điện tích trái dấu thì hút nhau.')
    p.insert_image(fitz.Rect(200, 480, 400, 570), stream=graph_png(seed=33))            # lý thuyết 2
    put(p, 60, 620, 'Minh hoạ 2. Hai điện tích đặt cách nhau 15 cm trong không khí, đẩy nhau một lực')
    put(p, 60, 636, 'bằng 2 N. Tính độ lớn mỗi điện tích.')
    ke(p, 670, 6)
    p = d.new_page(width=595, height=842)
    dam(p, 52, 50, 'b. Sự nhiễm điện của các vật')
    p.insert_image(fitz.Rect(150, 62, 450, 180), stream=graph_png(seed=34))             # lý thuyết, đầu trang
    put(p, 60, 205, 'Ví dụ 3. Thanh nhựa nhiễm điện âm đưa lại gần quả cầu như hình vẽ. Quả cầu')
    put(p, 60, 221, 'nhiễm điện thế nào?')
    p.insert_image(fitz.Rect(430, 215, 550, 295), stream=graph_png(seed=35))            # Ví dụ 3
    p.insert_text((60, 330), 'Bài toán:', fontsize=11, fontname='tnrb', fontfile=r'C:\Windows\Fonts\timesbd.ttf')
    put(p, 112, 330, 'Hai quả cầu giống nhau treo ở hai đầu dây có cùng chiều dài thì cách nhau r.')
    p.insert_image(fitz.Rect(420, 324, 550, 404), stream=graph_png(seed=36))            # lý thuyết (bài toán mẫu)
    put(p, 60, 440, 'VD 4. Tính lực điện tổng hợp tác dụng lên điện tích đặt tại đỉnh tam giác.')
    p.insert_image(fitz.Rect(430, 436, 550, 516), stream=graph_png(seed=37))            # VD 4
    ke(p, 560, 10)
    d.save(path)
    d.close()


def ly_thuyet_xen_vi_du():
    from core.importer import _json_to_document, import_with_vision_9router  # noqa: F401
    path = os.path.join(tempfile.mkdtemp(), 'ly_thuyet.pdf')
    build_ly_thuyet_pdf(path)
    doc = import_pdf(path)
    m = doc._fig_meta
    chu = {f[f.index('_p') + 1:].replace('_chung', '')[:-4]: (m['anchors'][o]['kind'], m['anchors'][o].get('head', '')[:14])
           for f, o in m['fig_owner'].items()}
    check(len(chu) == 7, f'đủ 7 hình, hàng kẻ chấm và vạch màu không thành hình ({len(chu)})')
    mong = {'p0_fig0': ('lt', '1. Điện tích.'), 'p0_fig1': ('q', 'Minh họa 1'), 'p0_fig2': ('lt', '2. Sự tương'),
            'p1_fig0': ('lt', 'b. Sự nhiễm'), 'p1_fig1': ('q', 'Ví dụ 3.'), 'p1_fig2': ('lt', 'Bài toán:'), 'p1_fig3': ('q', 'VD 4.')}
    for k, (loai, dau) in mong.items():
        check(chu.get(k, ('', ''))[0] == loai and chu[k][1].startswith(dau), f'{k} thuộc {dau!r} — {chu.get(k)}')
    check(not any('_chung' in f for f in m['fig_owner']), 'hình của ví dụ không bị đánh dấu là hình câu ghép')

    lt = lambda nhan, chu_='': {'type': 'ly_thuyet', 'label': nhan, 'intro': chu_, 'questions': []}      # noqa: E731
    vd = lambda *q: {'type': 'tu_luan', 'label': 'VÍ DỤ', 'intro': '', 'questions': [                     # noqa: E731
        {'number': n, 'text': t, 'kind': 'vi_du'} for n, t in q]}
    m1 = (1, '(KNTT). Một quả cầu mang điện đặt gần thanh kim loại như hình vẽ, hãy giải thích hiện tượng xảy ra với thanh.')
    m2 = (2, 'Hai điện tích đặt cách nhau 15 cm trong không khí, đẩy nhau một lực bằng 2 N. Tính độ lớn mỗi điện tích.')
    v3 = (3, 'Thanh nhựa nhiễm điện âm đưa lại gần quả cầu như hình vẽ. Quả cầu nhiễm điện thế nào?')
    v4 = (4, 'Tính lực điện tổng hợp tác dụng lên điện tích đặt tại đỉnh tam giác.')

    def ghep(secs):
        jd = _json_to_document({'sections': secs}, 'x', {}, [], img_by_pos=_align_fallback_images(secs, doc))
        return ([(q.number, [im.filename[im.filename.index('_p') + 1:-4] for im in q.images]) for s in jd.sections for q in s.questions],
                [(s.label[:12], [im.filename[im.filename.index('_p') + 1:-4] for im in s.images]) for s in jd.sections if s.images])
    q_, s_ = ghep([lt('1. Điện tích. Điện tích điểm', '- Điện tích là vật mang điện'), vd(m1), lt('2. Sự tương tác giữa hai điện tích'), vd(m2),
                   lt('b. Sự nhiễm điện của các vật'), vd(v3), lt('', 'Bài toán: Hai quả cầu giống nhau treo ở hai đầu dây'), vd(v4)])
    dung_q = [(1, ['p0_fig1']), (2, []), (3, ['p1_fig1']), (4, ['p1_fig3'])]
    check(q_ == dung_q, f'AI đọc đủ: mỗi ví dụ đúng hình của mình — {q_}')
    check([h for _, h in s_] == [['p0_fig0'], ['p0_fig2'], ['p1_fig0'], ['p1_fig2']], f'… hình lý thuyết nằm ở phần lý thuyết — {s_}')
    secs = [vd(m1, m2, v3, v4)]
    q_, s_ = ghep(secs)
    check(q_ == dung_q, f'AI bỏ mất lý thuyết: hình lý thuyết vẫn không rơi vào ví dụ — {q_}')
    check([h for _, h in s_] == [['p0_fig0'], ['p0_fig2'], ['p1_fig0'], ['p1_fig2']], f'… mở phần riêng đúng chỗ — {s_}')
    thuong = [(q.number, len(q.images)) for s in doc.sections for q in s.questions]
    check(thuong == [(1, 1), (2, 0), (3, 1), (4, 1)], f'không gọi được AI: bản đọc thường cũng gắn đúng — {thuong}')

    g = _merge_vision_sections([[lt('b. Sự nhiễm điện', 'AAA'), vd(v3), lt('Chú ý', 'BBB')],
                                [lt('c. Định luật bảo toàn', 'CCC'), lt('II. ĐỊNH LUẬT COULOMB', 'DDD')]], dedupe='last')
    check([s['intro'] for s in g if s['type'] == 'ly_thuyet'] == ['AAA', 'BBB', 'CCC', 'DDD'],
          'các mục lý thuyết liền nhau không bị mất chữ khi gộp trang')
    g = _merge_vision_sections([[lt('1. Điện tích', '- Điện tích là vật mang điện\n- Điện tích điểm là một vật có kích')],
                                [lt('1. Điện tích', '- Điện tích điểm là một vật có kích thước rất nhỏ\n- Đơn vị là culông')]], dedupe='last')
    check(len(g) == 1 and g[0]['intro'].split('\n') == ['- Điện tích là vật mang điện', '- Điện tích điểm là một vật có kích thước rất nhỏ',
                                                      '- Đơn vị là culông'], 'mục vắt hai trang: nối lại, không lặp dòng')

    R = FR.is_theory_row
    check(all(R({'text': t, 'dam': 1}) for t in ('II. Định luật Coulomb', '1. Điện tích', 'a. Thuyết electron:', 'Chú ý:', 'A. LÝ THUYẾT'))
          and all(R({'text': t, 'dam': 0}) for t in ('DẠNG 2: LỰC ĐIỆN', 'II. ĐỊNH LUẬT COULOMB', 'BÀI TẬP TRẮC NGHIỆM')), 'nhận tiêu đề lý thuyết')
    check(not any(R({'text': t, 'dam': 1}) for t in ('A. 10 cm', 'D. UV', 'a) Tính chu kì', 'PHẦN I. Câu trắc nghiệm', 'Minh họa 3. Cho'))
          and not any(R({'text': t, 'dam': 0}) for t in ('1. Một vật', 'I. Sóng cơ là', 'a. Tính lực')), 'phương án, ý hỏi, câu đánh số trần không phải lý thuyết')
    from core.importer import match_question, split_multi_options
    check([len(split_multi_options(x)) for x in ('A. UAD = UAB + UBC.', 'A. AM. B. AN. C. AP. D. AQ.', 'A. 10 cm.B. 20 cm.', '**A.** 1 s   **B.** 2 s')] == [1, 4, 2, 2],
          'kí hiệu tận cùng bằng A–D không bị tách thành phương án')
    check(split_multi_options('A. 5 NB. 10 NC. 15 ND. 20 N') == ['A. 5 N', 'B. 10 N', 'C. 15 N', 'D. 20 N']
          and match_question('5.200 g nước ở 20 °C được đun đến khi sôi. Tính nhiệt lượng')
          and not match_question('2.10–6 C và 3.10–6 C. Lực tương tác là'), 'phương án dính liền đơn vị; "5.200 g nước" là câu 5')
    check(FR.is_anchor_text('Câu hỏi 06: Một Anten Radar phát ra những sóng điện từ') and match_question('Câu hỏi 06: Một Anten').group(1) == '06'
          and not FR.is_anchor_text('Câu hỏi: Vì sao trời xanh?') and not match_question('Câu hỏi thảo luận: 3 nhóm')
          and not match_question('câu hỏi 5 và 6: Một xe chuyển động') and not match_question('câu hỏi 3 để tính thời gian') and match_question('Câu 1[HTT]: Sóng'), 'nhãn "Câu hỏi 06:" cũng là một câu')
    rs = [{'text': 'Câu 5. Một vật rơi tự do.', 'dam': 0}, {'text': 'Lưu ý: lấy g = 10 m/s2.', 'dam': .2, 'dam0': True}]
    check(FR.theory_rows(rs, {0}) == set(), '"Lưu ý:" trong một câu hỏi vẫn là lời của câu đó')
    figs = {}
    with fitz.open(path) as d:
        from pathlib import Path
        for n in (0, 1):
            for f in collect_page_figures(d[n], Path(tempfile.mkdtemp()), n + 1)[0]:
                figs[round(f['rect'].y0)] = ' '.join((f['anchor'] or {}).get('text', '').split())[:12]
    check(figs.get(236, '').startswith('Minh họa 1') and figs.get(436, '').startswith('VD 4')
          and not any(t.startswith(('Minh hoạ', 'Ví dụ', 'VD')) for y, t in figs.items() if y in (96, 480, 324)),
          f'PDF sang Word: hình lý thuyết không kéo về ví dụ đứng trước — {figs}')


def _chu(p, x, y, t, size=11, dam=False):
    p.insert_text((x, y), t, fontsize=size, fontname='tnrb' if dam else 'tnr',
                  fontfile=r'C:\Windows\Fonts\timesbd.ttf' if dam else FONT)


def _doc_pdf(ve, trang=1):
    """Dựng PDF rồi đọc bằng import_pdf → (câu [(số, số phương án + ý, số hình)], số hình của các phần, tài liệu)."""
    path = os.path.join(tempfile.mkdtemp(), 'ca.pdf')
    d = fitz.open()
    for _ in range(trang):
        d.new_page(width=595, height=842)
    ve(*[d[k] for k in range(trang)])
    d.save(path)
    d.close()
    doc = import_pdf(path)
    return ([(q.number, len(q.options) + len(q.sub_items), len(q.images)) for s in doc.sections for q in s.questions],
            sum(len(s.images) for s in doc.sections), doc)


def cau_khong_bi_nham_ly_thuyet():
    """Ca do người soi độc lập dựng 26/12/2026: hình và phương án thật của câu bị đẩy sang lý thuyết."""
    PA = ['A. 1 s.', 'B. 2 s.', 'C. 3 s.', 'D. 4 s.']

    def cau2(p, y):
        for i, t in enumerate(['Câu 2. Đơn vị của điện trở trong hệ SI là gì?', 'A. ôm.     B. vôn.    C. ampe.    D. oát.']):
            _chu(p, 50, y + 16 * i, t)

    def mau(than, pa=PA, hinh=(400, 90, 540, 180), giua=(), dam=False):
        def ve(p):
            _chu(p, 50, 60, 'PHẦN I. Câu trắc nghiệm nhiều phương án lựa chọn.', dam=True)
            y = 90
            for t in than:
                _chu(p, 50, y, t, dam=dam)
                y += 16
            for t, d in giua:
                _chu(p, 50, y, t, dam=d)
                y += 16
            if hinh[0] < 400:                               # hình nằm giữa, dưới đề
                hinh_ = fitz.Rect(hinh[0], y, hinh[2], y + 90)
                y += 110
            else:
                hinh_ = fitz.Rect(*hinh)
            p.insert_image(hinh_, stream=graph_png(seed=51))
            for i, t in enumerate(pa):
                _chu(p, 60, y + 16 * i, t)
            cau2(p, max(y + 16 * len(pa), hinh_.y1) + 24)
        return ve
    GIUA = (220, 0, 380, 0)
    ca = {
        'phương án toàn kí hiệu viết hoa': mau(['Câu 1. Cho mạch điện như hình bên. Hệ thức nào đúng?'],
                                               ['A. UAD = UAB + UBC.', 'B. UAD = UAB = UBC.', 'C. UAD = UAB – UBC.', 'D. UAD = UBC – UAB.']),
        '"A. AM. B. AN. C. AP. D. AQ." một dòng': mau(['Câu 1. Trên hình bên, biên độ dao động là đoạn nào?'], ['A. AM.     B. AN.     C. AP.     D. AQ.']),
        'tên đồ thị in hoa trên hình': mau(['Câu 1. Một vật chuyển động có đồ thị như hình dưới đây. Gia tốc là'], hinh=GIUA,
                                          giua=[('ĐỒ THỊ VẬN TỐC – THỜI GIAN', False)]),
        'cả đề in đậm, dòng hai mở bằng số': mau(['Câu 1. Hai điện tích đặt trong không khí như hình bên, độ lớn', '2.10–6 C và 3.10–6 C. Lực tương tác là'], dam=True),
        '"Chú ý:" in đậm trong câu': mau(['Câu 1. Con lắc lò xo có đồ thị li độ như hình dưới. Chu kì là'], hinh=GIUA,
                                         giua=[('Chú ý: mỗi ô trên trục thời gian ứng với 0,5 s.', True)]),
        'chú thích "H.1. Sóng thứ nhất" in đậm': mau(['Câu 1. Quan sát hình dưới đây và cho biết chu kì sóng.'], hinh=GIUA,
                                                    giua=[('H.1. Sóng thứ nhất', True)]),
        'câu đánh số trần, đề in đậm': None,
    }
    for ten, ve in ca.items():
        if ve is None:
            def ve(p):
                _chu(p, 50, 90, '1. Một vật dao động điều hoà với biên độ 5 cm. Quỹ đạo dài', dam=True)
                for i, t in enumerate(PA):
                    _chu(p, 60, 106 + 16 * i, t)
                _chu(p, 50, 190, '2. Đồ thị li độ của vật như hình vẽ. Chu kì là', dam=True)
                p.insert_image(fitz.Rect(400, 186, 540, 276), stream=graph_png(seed=52))
                for i, t in enumerate(PA):
                    _chu(p, 60, 206 + 16 * i, t)
            c, h, _ = _doc_pdf(ve)
            check(c == [(1, 4, 0), (2, 4, 1)] and h == 0, f'{ten} — {c}, hình ở phần: {h}')
            continue
        c, h, _ = _doc_pdf(ve)
        check(c == [(1, 4, 1), (2, 4, 0)] and h == 0, f'{ten}: hình và phương án vẫn của Câu 1 — {c}, hình ở phần: {h}')

    def y_hoi(p):
        _chu(p, 50, 60, 'PHẦN IV. TỰ LUẬN', dam=True)
        _chu(p, 50, 90, 'Câu 1. Cho mạch điện như hình vẽ, biết R1 = 2 Ω, R2 = 3 Ω.')
        _chu(p, 60, 106, 'a. Tính điện trở tương đương của mạch.', dam=True)
        p.insert_image(fitz.Rect(220, 120, 380, 210), stream=graph_png(seed=53))
        _chu(p, 60, 230, 'b. Tính cường độ dòng điện mạch chính.', dam=True)
    c, h, _ = _doc_pdf(y_hoi)
    check([x[2] for x in c] == [1] and h == 0, f'ý hỏi "a. Tính…" in đậm không phải mục lý thuyết — {c}')

    def dau_trang(p1, p2):
        for p in (p1, p2):
            _chu(p, 50, 40, 'THPT CHUYÊN NGUYỄN DU', dam=True)
            _chu(p, 400, 40, 'GV: TRẦN VĂN BÌNH', dam=True)
            _chu(p, 400, 812, 'LÊ VĂN CƯỜNG')
        _chu(p1, 50, 90, 'Câu 1. Đơn vị của điện tích là gì?')
        _chu(p1, 60, 106, 'A. culông.     B. vôn.    C. ampe.    D. oát.')
        _chu(p1, 50, 760, 'Câu 2. Đồ thị li độ của một vật như hình vẽ. Chu kì là bao nhiêu?')
        _chu(p1, 60, 812, 'A. 1 s.')
        p2.insert_image(fitz.Rect(200, 60, 360, 150), stream=graph_png(seed=54))
        for i, t in enumerate(PA[1:]):
            _chu(p2, 60, 170 + 16 * i, t)
        _chu(p2, 50, 240, 'Câu 3. Một vật rơi tự do. Tính thời gian rơi của vật.')
    c, h, doc = _doc_pdf(dau_trang, 2)
    chu = ' '.join([s.label + s.intro for s in doc.sections] + [q.text + ' '.join(q.options) for s in doc.sections for q in s.questions])
    check(c == [(1, 4, 0), (2, 4, 1), (3, 0, 0)] and h == 0, f'đầu trang tên trường + tên Thầy: câu vắt trang còn đủ phương án và hình — {c}')
    check('CHUYÊN' not in chu and 'CƯỜNG' not in chu and 'A. 1 s.' in chu,
          'chữ chạy đầu / chân trang không lẫn vào đề, phương án nằm cùng hàng chân trang vẫn còn')

    def phieu(p):
        for k in (0, 1):
            _chu(p, 50, 60 + 200 * k, ['1. Điện tích', '2. Tương tác điện'][k], dam=True)
            _chu(p, 50, 76 + 200 * k, ['Vật bị nhiễm điện còn gọi là vật mang điện, vật tích điện.', 'Điện tích cùng dấu đẩy nhau, trái dấu hút nhau.'][k])
            p.insert_image(fitz.Rect(200, 90 + 200 * k, 360, 180 + 200 * k), stream=graph_png(seed=55 + k))
    c, h, doc = _doc_pdf(phieu)
    lt = [{'type': 'ly_thuyet', 'label': s.label, 'intro': s.intro, 'questions': []} for s in doc.sections if s.type == 'ly_thuyet']
    from core.importer import _json_to_document, _theory_home, _fill_missing_theory
    jd = _json_to_document({'sections': lt}, 'x', {}, [], img_by_pos=_align_fallback_images(lt, doc))
    check(h == 2 and [len(s.images) for s in jd.sections] == [1, 1], 'phiếu chỉ có lý thuyết: AI đọc xong hình vẫn còn đủ, đúng mục')

    L = lambda nhan, chu_: {'type': 'ly_thuyet', 'label': nhan, 'intro': chu_, 'questions': []}      # noqa: E731
    V = lambda n: {'type': 'tu_luan', 'label': '', 'intro': '', 'questions': [{'number': n, 'text': f'Ví dụ số {n}', 'kind': 'vi_du'}]}   # noqa: E731
    B = 'Phương pháp giải\nBước 1: Vẽ hình, biểu diễn các lực.'
    for dd in ('', 'last'):
        g = _merge_vision_sections([[L('Chú ý', 'Đơn vị của điện tích là culông.'), V(1), L('Chú ý', 'Hằng số điện môi của không khí xấp xỉ 1.'), V(2),
                                    L('DẠNG 1', B), V(3), L('DẠNG 2', B)]], dedupe=dd)
        check([(s['label'], s['intro'], len(s['questions'])) for s in g if s['type'] == 'ly_thuyet'] == [
            ('Chú ý', 'Đơn vị của điện tích là culông.', 0), ('Chú ý', 'Hằng số điện môi của không khí xấp xỉ 1.', 0), ('DẠNG 1', B, 0), ('DẠNG 2', B, 0)],
              f'mục trùng tên, dòng trùng nhau ở các dạng khác nhau: giữ đủ, đúng chỗ (dedupe={dd!r})')
    a = lambda dau: {'head': dau, 'text': dau, 'kind': 'lt'}                                          # noqa: E731
    secs = [L('3. Điện trường', 'Khác với định luật Coulomb trong điện môi, điện trường tồn tại quanh điện tích.'),
            L('4. Định luật Coulomb trong điện môi', 'Lực giảm đi.'), V(1), L('Phương pháp giải', 'x'), V(2), L('Phương pháp giải', 'y')]
    check(_theory_home(a('4. Định luật Coulomb trong điện môi'), secs, 0, 1) == 1, 'mục trước chỉ NHẮC tên mục sau → hình vẫn về mục sau')
    check(_theory_home(a('Phương pháp giải:'), secs, 0, 1) is None, 'tiêu đề lặp ở mỗi dạng → không gắn bừa vào dạng khác')

    def bo_sot(p):
        _chu(p, 50, 60, 'Ví dụ 1. Hai điện tích đặt cách nhau 10 cm. Tính lực tương tác giữa chúng.')
        _chu(p, 50, 100, '3. Thuyết electron', dam=True)
        _chu(p, 50, 116, '- Thuyết electron được dùng để giải thích các hiện tượng về điện dựa trên sự cư trú của các')
        _chu(p, 50, 132, 'electron.')
        _chu(p, 50, 170, 'Ví dụ 2. Thanh nhựa nhiễm điện âm đưa lại gần quả cầu. Quả cầu nhiễm điện gì?')
    _, _, doc = _doc_pdf(bo_sot)
    ai = [{'type': 'tu_luan', 'label': 'VÍ DỤ', 'intro': '', 'questions': [
        {'number': 1, 'text': 'Hai điện tích đặt cách nhau 10 cm. Tính lực tương tác giữa chúng.', 'kind': 'vi_du'},
        {'number': 2, 'text': 'Thanh nhựa nhiễm điện âm đưa lại gần quả cầu. Quả cầu nhiễm điện gì?', 'kind': 'vi_du'}]}]
    sot = _fill_missing_theory(ai, doc)
    check(len(sot) == 1 and [s['type'] for s in ai] == ['tu_luan', 'ly_thuyet', 'tu_luan'] and ai[1]['intro'].endswith('cư trú của các electron.'),
          f'AI bỏ sót cả mục lý thuyết → bù từ lớp chữ, đúng chỗ, báo tên mục — {sot}')
    check(_fill_missing_theory(ai, doc) == [], '… đã có rồi thì không bù lần nữa')

    # Người soi vòng hai (26/12/2026)
    def so_tran(p):                                  # câu đánh số trần, đề in đậm, ngay dưới tiêu đề PHẦN
        _chu(p, 50, 60, 'PHẦN II. TRẮC NGHIỆM ĐÚNG SAI', dam=True)
        for k, (t, y) in enumerate([('1. Một vật dao động điều hoà với phương trình x = 5cos(4πt) cm.', 90),
                                    ('2. Đồ thị li độ theo thời gian của một vật như hình bên.', 190)]):
            _chu(p, 50, y, t, dam=True)
            for i, y_ in enumerate(['a) Biên độ dao động là 5 cm.', 'b) Chu kì là 2 s.', 'c) Tần số là 1 Hz.', 'd) Pha ban đầu bằng 0.']):
                _chu(p, 60, y + 18 + 16 * i, y_)
        p.insert_image(fitz.Rect(360, 200, 520, 270), stream=graph_png(seed=61))
        _chu(p, 50, 320, 'PHẦN III. TRẢ LỜI NGẮN', dam=True)
        _chu(p, 50, 350, '1. Một con lắc đơn dài 1 m dao động với chu kì bao nhiêu giây?', dam=True)
        _chu(p, 50, 380, '2. Từ đồ thị bên dưới, tính tốc độ cực đại của vật theo cm/s.', dam=True)
        p.insert_image(fitz.Rect(200, 400, 360, 490), stream=graph_png(seed=62))
    c, h, doc = _doc_pdf(so_tran)
    check(c == [(1, 4, 0), (2, 4, 1), (1, 0, 0), (2, 0, 1)] and h == 0 and [s.type for s in doc.sections] == ['dung_sai', 'tra_loi_ngan'],
          f'câu đánh số trần in đậm dưới tiêu đề PHẦN vẫn là câu, giữ hình — {c}')

    def ten_do_thi(p):
        _chu(p, 50, 60, 'PHẦN III. TRẢ LỜI NGẮN', dam=True)
        _chu(p, 50, 90, 'Câu 1. Đồ thị bên dưới cho biết áp suất của một khối khí thay đổi theo nhiệt độ.')
        _chu(p, 150, 116, 'SỰ PHỤ THUỘC CỦA ÁP SUẤT VÀO NHIỆT ĐỘ', dam=True)
        p.insert_image(fitz.Rect(200, 126, 360, 216), stream=graph_png(seed=63))
        _chu(p, 50, 236, 'Tính áp suất của khối khí ở 27 °C theo đơn vị kPa, làm tròn đến hàng đơn vị.')
        _chu(p, 50, 270, 'Câu 2. Một bình kín chứa 2 mol khí ở 300 K. Tính động năng trung bình của phân tử.')
    c, h, doc = _doc_pdf(ten_do_thi)
    check(c == [(1, 0, 1), (2, 0, 0)] and h == 0 and 'tròn' in doc.sections[0].questions[0].text,
          f'tên đồ thị in hoa trong câu không có phương án: câu giữ hình và nửa đề sau — {c}')

    def mep_trang(p1, p2):                           # phương án "tăng … lần" ở mép dưới trang 1 và mép trên trang 2
        _chu(p1, 50, 700, 'Câu 1. Tăng khối lượng vật nặng lên 4 lần thì chu kì con lắc lò xo')
        _chu(p2, 50, 700, 'Câu 2. Tăng chiều dài con lắc đơn lên 9 lần thì chu kì dao động')
        for p, n in ((p1, 2), (p2, 3)):
            for i, t in enumerate([f'A. tăng {n} lần.', f'B. giảm {n} lần.', f'C. tăng {n * n} lần.', f'D. giảm {n * n} lần.']):
                _chu(p, 60 + 120 * i, 800, t)
    c, _, _ = _doc_pdf(mep_trang, 2)
    check([x[:2] for x in c] == [(1, 4), (2, 4)], f'phương án giống nhau ở mép hai trang không phải chữ chạy — {c}')

    def _lop_chu(ss):
        d_ = _json_to_document({'sections': ss}, 'x', {}, [])
        d_._fig_meta = [{}]
        return d_
    CT = '- Vận tốc: v = – ωAsin(ωt + φ); vmax = ωA\n- Gia tốc: a = – ω²Acos(ωt + φ) = – ω²x; amax = ω²A'
    fb = _lop_chu([L('1. Phương trình dao động', 'Li độ là hàm côsin của thời gian: x = Acos(ωt + φ).'),
                                         L('2. Vận tốc và gia tốc', CT), V(1)])
    ai = [L('1. Phương trình dao động', 'Li độ là hàm côsin của thời gian: $x = A\\cos(\\omega t + \\varphi)$.'),
          L('2. Vận tốc và gia tốc', '- Vận tốc: $v = -\\omega A\\sin(\\omega t + \\varphi)$; $v_{max} = \\omega A$'), V(1)]
    check(_fill_missing_theory(ai, fb) == [], 'mục toàn công thức AI đã đọc (LaTeX) → không bù thành hai lần')
    than = ('- Thuyết electron được dùng để giải thích các hiện tượng về điện dựa trên sự cư trú và di chuyển của các electron.\n'
            '- Nguyên tử mất electron thì trở thành ion dương, nguyên tử nhận thêm electron thì trở thành ion âm.')
    fb = _lop_chu([L('3. Thuyết electron – Sự nhiễm điện của các vật', than), V(1)])
    ai = [L('3. Thuyết electron – Sự nhiễm điện của các vật', ''), V(1)]
    check(len(_fill_missing_theory(ai, fb)) == 1 and len(ai) == 2 and ai[0]['intro'] == than,
          'AI chép tiêu đề mục lý thuyết mà bỏ trống phần thân → điền thân, không lặp tiêu đề')
    dong = [f'Dao động loại {t} là chuyển động lặp lại quanh vị trí cân bằng theo cách {t} riêng biệt.' for t in
            ('tuần hoàn', 'điều hoà', 'tắt dần', 'duy trì', 'cưỡng bức', 'tự do', 'riêng lẻ', 'cộng hưởng', 'bền vững', 'phức tạp')]
    fb = _lop_chu([L('I. LÝ THUYẾT', '\n'.join(dong)), V(1)])
    ai = [L(f'{k + 1}. Mục {k + 1}', d) for k, d in enumerate(dong)] + [V(1)]
    check(_fill_missing_theory(ai, fb) == [] and len(ai) == 11, 'AI chia một mục dài thành mười phần nhỏ → không bù thành hai lần')

    # hình thật vẽ bằng đường ngang song song / trục tung sát lề chữ
    def muc_nang_luong(p):
        _chu(p, 50, 60, 'Câu 1. Sơ đồ mức năng lượng của nguyên tử hydro như hình vẽ. Nguyên tử phát ra mấy bức xạ khi electron')
        for k in range(5):
            p.draw_line((150, 140 + 28 * k), (440, 140 + 28 * k), width=1)
        for k in range(4):
            p.draw_line((200 + 50 * k, 140 + 28 * k), (200 + 50 * k, 252), width=1)
            p.draw_line((200 + 50 * k, 252), (196 + 50 * k, 244), width=1)
        _chu(p, 50, 300, 'chuyển từ mức cao nhất về mức cơ bản? Hãy giải thích.')
    c, h, _ = _doc_pdf(muc_nang_luong)
    check(c and c[0][2] == 1, f'sơ đồ mức năng lượng vẽ bằng các đường ngang không bị coi là hàng kẻ — {c}')

    def truc_sat_le(p):
        _chu(p, 50, 60, 'Câu 1. Đồ thị li độ theo thời gian của một vật dao động điều hoà như hình vẽ. Tính chu kì của vật.')
        p.draw_line((50, 110), (50, 230), width=1)
        p.draw_line((47, 170), (230, 170), width=1)
        for k in range(18):
            p.draw_line((50 + 10 * k, 170 - 30 * (k % 2)), (60 + 10 * k, 170 - 30 * ((k + 1) % 2)), width=1)
    path = os.path.join(tempfile.mkdtemp(), 'truc.pdf')
    d = fitz.open()
    truc_sat_le(d.new_page(width=595, height=842))
    d.save(path)
    d.close()
    with fitz.open(path) as d:
        r = FR.figure_rects(d[0], extra_tables=[])
    check(len(r) == 1 and r[0].y0 <= 111 and r[0].y1 >= 229, f'trục tung nằm đúng lề trái vẫn thuộc đồ thị — {r}')


def hinh_vai_net():
    """02/01/2027: đề moment lực mất hẳn hình thanh ba lực (cao 21 pt) và hình tường – thanh – dây (chỉ ba nét dài); hình quả lắc bị cắt cụt chữ O."""
    print('0c) Hình đơn giản vẽ bằng vài nét')
    d = fitz.open()
    p = d.new_page(width=595, height=842)
    _chu(p, 50, 60, 'Câu 1. Một thanh chắn đường dài 7,8 m, trọng lượng 2100 N, quay quanh trục O như hình.')
    p.draw_line((440, 90), (556, 90), color=(0, 0, 1), width=1.5)
    for x, y in ((442, 100), (472, 105), (556, 97)):                                   # ba mũi tên lực
        p.draw_line((x, 90), (x, y), color=(0, 0, 1), width=1.5)
        p.draw_polyline([(x - 4, y - 2), (x, y + 6), (x + 4, y - 2), (x - 4, y - 2)], color=(0, 0, 1), fill=(0, 0, 1))
    _chu(p, 50, 200, 'Câu 2. Thanh AB gắn vào tường tại A, đầu B nối với tường bằng dây BC. Tính lực căng của dây.')
    p.draw_line((506, 242), (506, 267), width=1.5)
    p.draw_line((506, 267), (554, 267), width=1.5)
    p.draw_line((506, 242), (554, 267), width=1.2)
    for k in range(17):                                                                # gạch chéo của tường
        p.draw_line((504, 244 + 1.45 * k), (505.7, 242.3 + 1.45 * k), width=.5)
    for t, x, y in (('C', 503, 239), ('A', 500, 277), ('B', 556, 270)):
        _chu(p, x, y, t, 9)
    _chu(p, 50, 340, 'Câu 3. Chu kì dao động của vật bằng bao nhiêu giây?')
    p.draw_rect(fitz.Rect(56, 360, 196, 378), width=.5)                                 # ô điền đáp án, góc có chấm vuông như viền bảng của Word
    for x in (91, 126, 161):
        p.draw_line((x, 360), (x, 378), width=.5)
    for x in (56, 91, 126, 161, 196):
        for y in (360, 378):
            p.draw_rect(fitz.Rect(x - .25, y - .25, x + .25, y + .25), fill=(0, 0, 0), width=0)
    _chu(p, 50, 430, 'Khoảng vân được tính bằng công thức sau')
    p.draw_rect(fitz.Rect(275, 440, 351, 478), color=(.6, .3, .1), fill=(.98, .83, .7), width=2)
    _chu(p, 290, 462, 'i = λD/a')
    _chu(p, 50, 520, 'Câu 4. Con lắc gồm quả cầu treo ở đầu dây như hình. Tính góc lệch.')
    p.draw_line((480, 560), (480, 640), width=1, dashes='[3] 0')
    p.draw_line((480, 560), (530, 628), width=1.2)
    p.draw_circle((534, 634), 7, width=1, fill=(.8, .8, .9))
    p.draw_line((465, 560), (495, 560), width=1.5)
    _chu(p, 468, 556, 'O', 10)
    path = os.path.join(tempfile.mkdtemp(), 'vainet.pdf')
    d.save(path)
    d.close()
    with fitz.open(path) as d:
        r = [fitz.Rect(x) for x in FR.figure_rects(d[0], extra_tables=[])]
    co = lambda *v: next((x for x in r if fitz.Rect(v).intersects(x)), None)
    a, b, c = co(440, 88, 556, 110), co(504, 240, 556, 270), co(465, 560, 540, 640)
    check(a and a.width < 140 and a.height < 40, f'thanh và ba lực cao hơn 20 pt một chút: nhận là hình — {a}')
    check(b and b.x0 <= 501 and b.y0 <= 234 and b.x1 >= 560, f'tường gạch chéo, thanh, dây: nhận là hình, ôm đủ nhãn A, B, C — {b}')
    check(c and c.y0 <= 550, f'nhãn O ở mép trên không bị cắt cụt — {c}')
    check(not co(56, 360, 196, 378), 'ô điền đáp án không phải là hình')
    check(not co(275, 440, 351, 478), 'khung đóng quanh công thức không phải là hình')
    check(len(r) == 3, f'không có hình thừa — {r}')
    # Ca do người soát tìm ra: nới khung ôm nhãn mà nuốt chữ của đề, dấu căn nhiều nét, bốn hình phương án sát nhau
    from core import importer as IM

    def do_thi(p, x, y, w=90, h=70):
        p.draw_line((x, y + h), (x + w, y + h))
        p.draw_line((x, y + h), (x, y))
        p.draw_line((x, y), (x + 3, y + 7))
        p.draw_bezier((x, y + h), (x + 20, y), (x + 50, y + h), (x + w - 10, y + 5))

    def trang(ve):
        d = fitz.open()
        p = d.new_page(width=595, height=842)
        _chu(p, 60, 80, 'Câu 1. Một thanh đồng chất có khối lượng m được giữ cân bằng như hình vẽ bên dưới. Tính', 12)
        _chu(p, 60, 95, 'lực căng của dây treo biết góc hợp bởi dây với thanh là 30 độ và gia tốc trọng trường là', 12)
        ve(p)
        path = os.path.join(tempfile.mkdtemp(), 'ca.pdf')
        d.save(path)
        d.close()
        with fitz.open(path) as d:
            return [fitz.Rect(x) for x in FR.figure_rects(d[0], extra_tables=[])], [x[0].replace('\xa0', ' ') for x in IM._pdf_page_items(d, 0, save_images=False)]
    mat = []
    for t, y in (('10 cm.', 116), ('đây?', 116), ('bằng', 116), ('Giải:', 202), ('HẾT', 202), ('Ví dụ 5', 202), ('Ví dụ 5:', 202), ('10 m', 116)):
        r, chu = trang(lambda p: (_chu(p, 60, y, t, 12), do_thi(p, 62, 122 if y < 150 else 115)))
        if len(r) != 1 or t not in ' '.join(chu):
            mat.append((t, r, chu[-2:]))
    check(not mat, f'mẩu chữ của đề đứng sát hình không bị coi là nhãn hình — {mat}')

    def can(p):
        _chu(p, 60, 142, 'Thời gian rơi của vật là t =', 12)
        for s in ((205, 140, 208, 138), (208, 138, 212, 155), (212, 155, 217, 122), (217, 122, 265, 122), (220, 138, 263, 138)):
            p.draw_line(s[:2], s[2:])
        _chu(p, 235, 134, '2h', 12)
        _chu(p, 238, 152, 'g', 12)
    r, chu = trang(can)
    check(not r and '2h' in ' '.join(chu), f'dấu căn vẽ bằng nhiều nét không phải là hình — {r} {chu[-2:]}')

    def bon(p):
        for i in range(4):
            x = 72 + i * 112
            do_thi(p, x, 140, 92, 60)
            for t, a, b in (('t', x + 93, 204), ('x', x - 9, 145), ('O', x - 9, 210), ('ABCD'[i] + '.', x + 41, 232)):
                _chu(p, a, b, t, 10)
    r, _ = trang(bon)
    r.sort(key=lambda x: x.x0)
    check(len(r) == 4 and all(a.x1 <= b.x0 + 4 for a, b in zip(r, r[1:])), f'bốn hình phương án sát nhau: nhãn hình nào về hình ấy — {r}')
    im = PILImage.new('RGB', (160, 160), 'white')                                        # logo in chìm: chỉ xám rất nhạt
    ImageDraw.Draw(im).ellipse((10, 10, 150, 150), outline=(236, 236, 240), width=14)
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    d = fitz.open()
    p = d.new_page(width=595, height=842)
    _chu(p, 50, 60, 'Câu 1. Một vật dao động điều hoà. Đồ thị li độ theo thời gian như hình bên. Tính chu kì.')
    p.insert_image(fitz.Rect(200, 300, 400, 500), stream=buf.getvalue())
    p.insert_image(fitz.Rect(380, 80, 560, 200), stream=graph_png())
    path = os.path.join(tempfile.mkdtemp(), 'chim.pdf')
    d.save(path)
    d.close()
    with fitz.open(path) as d:
        r = [fitz.Rect(x) for x in FR.figure_rects(d[0], extra_tables=[])]
    check(len(r) == 1 and r[0].y1 < 220, f'logo in chìm chỉ có ở một trang cũng không thành hình của câu — {r}')


def main():
    ly_thuyet_xen_vi_du()
    hinh_vai_net()
    cau_khong_bi_nham_ly_thuyet()
    tmp = tempfile.mkdtemp()
    pdf = os.path.join(tmp, 'de_gia.pdf')
    build_pdf(pdf)

    print('1) Đường Nhập đề (đọc lớp chữ) — gắn hình theo bộ quy tắc')
    doc = import_pdf(pdf)
    link_shared_stems(doc)
    allq = [(s, q) for s in doc.sections for q in s.questions]

    def n_img(q):
        return len(q.images) + sum(len(x) for x in q.option_images or [])
    q1, _ = q_with(doc, 1, 'Một vật dao động')
    q2, _ = q_with(doc, 2, 'Hình bên')
    q3, _ = q_with(doc, 3, 'Một ô tô')
    q4, _ = q_with(doc, 4, 'Vật đi từ A')
    q5, _ = q_with(doc, 5, 'Cho đồ thị vận tốc')
    q6, _ = q_with(doc, 6, 'Một con lắc')
    q7, _ = q_with(doc, 7, 'Đồ thị nào')
    q8, _ = q_with(doc, 8, 'Nhiệt độ')
    q9, _ = q_with(doc, 9, 'Công khối khí')
    q1b, _ = q_with(doc, 1, 'Cho đồ thị tọa độ')
    q2b, _ = q_with(doc, 2, 'Đồ thị dưới đây')
    q3b, _ = q_with(doc, 3, 'Một vật dao động điều hòa có tốc độ')
    check(all(x is not None for x in (q1, q2, q3, q4, q5, q6, q7, q8, q9, q1b, q2b, q3b)),
          'đọc đủ các câu của đề giả')
    if not all(x is not None for x in (q1, q2, q3, q4, q5, q6, q7, q8, q9, q1b, q2b, q3b)):
        for s, q in allq:
            print('     ', s.type, q.number, q.text[:50])
        return
    check(n_img(q1) == 0, 'Câu 1 không có hình')
    check(len(q2.images) == 1 and not any(q2.option_images),
          'G1: hình nổi phải, đỉnh cao hơn dòng "Câu 2" → Câu 2 (ở đề, không vào phương án)')
    check(len(q3.images) == 1 and n_img(q4) == 0,
          'G2a: hình cạnh phương án Câu 3, dòng Câu 4 chỉ chạm đáy hình → Câu 3')
    check(len(q5.images) == 1, 'G3: hình giữa trang dưới đề → Câu 5')
    check(len(q6.images) == 1 and not any(q6.option_images),
          'G4: hình đầu trang sau (cạnh phương án C, D) → câu dở Câu 6, ở đề')
    check(len(q7.option_images) == 4 and all(len(x) == 1 for x in q7.option_images)
          and not q7.images, 'C3: 4 hình có nhãn A./B./C./D. → 4 hình phương án')
    grp = q8.group_id and q8.group_id == q9.group_id
    check(bool(grp), 'câu ghép Câu 8–9 được nhận')
    check(len(q8.shared_images) == 1 and q8.shared_images[0].filename.endswith(FR.STEM_IMG_SUFFIX),
          'hình của đoạn dữ liệu (đuôi _chung.png) → hình chung của nhóm')
    check(n_img(q9) == 0 and len(q8.images) == 0, 'hình chung không lẫn vào Câu 8/9 riêng')
    check(len(q1b.images) == 1,
          'dòng vắt "câu 10 bằng cách tô…" không phải mốc → hình thuộc Câu 1 Phần III')
    check(len(q2b.images) == 1, 'tiêu đề chạy sát mép trên không làm mất mốc "Câu 2" → có hình')
    check(n_img(q3b) == 0 and '1.B' not in q3b.text,
          'bảng đáp án cuối đề: không thành hình, chữ không lẫn vào Câu 3')

    print('2) Đường PDF→Word — mốc neo theo cùng bộ quy tắc')
    d = fitz.open(pdf)
    fig_dir = __import__('pathlib').Path(tmp) / 'figs'
    fig_dir.mkdir(exist_ok=True)
    anc = {}
    for i in range(len(d)):
        figs, _, _ = collect_page_figures(d[i], fig_dir, i + 1)
        for f in figs:
            anc[(i + 1, round(f['rect'].y0))] = _nf((f['anchor'] or {}).get('text', ''))
    def a_on(page, y_lo, y_hi):
        return [t for (pg, y), t in anc.items() if pg == page and y_lo <= y <= y_hi]
    check(any(t.startswith('Câu 2') for t in a_on(1, 175, 200)), 'PDF→Word G1 → neo "Câu 2"')
    check(any(t.startswith('Câu 3') for t in a_on(1, 320, 345)), 'PDF→Word G2a → neo "Câu 3"')
    check(any(t.startswith('Câu 2. Đồ thị dưới đây') for t in a_on(3, 30, 55)),
          'PDF→Word: dòng "Câu 2" sát tiêu đề chạy vẫn làm mốc')
    lines3 = [_nf(l['text']) for l in _page_lines(d[2])]
    check(not any('HÀ HUY TẬP' in t for t in lines3) and any(t.startswith('Câu 2') for t in lines3),
          'tiêu đề chạy bị bỏ, dòng Câu ngay dưới được giữ')

    print('3) G5 — ghép hình với kết quả AI theo thứ tự + chữ (không theo số câu)')
    sections = []
    for s in doc.sections:
        qs = []
        for q in s.questions:
            if q.number == 4 and _nf(q.text).startswith(_nf('Vật đi từ A')):
                continue                     # AI làm rơi 1 câu
            t = (q.text or '').replace('π', r'$\pi$')
            qd = {'number': q.number, 'text': t, 'options': list(q.options)}
            if q.shared_context:
                qd['shared_context'] = q.shared_context
                qd['shared_for'] = [8, 9]
            qs.append(qd)
        sections.append({'type': s.type, 'label': s.label, 'questions': qs})
    m = _align_fallback_images(sections, doc)
    check(m is not None, 'ghép được')
    flat = [(si, qi, qd) for si, s in enumerate(sections) for qi, qd in enumerate(s['questions'])]
    def got(num, start):
        for si, qi, qd in flat:
            if qd['number'] == num and _nf(qd['text']).startswith(_nf(start)):
                v = (m or {}).get((si, qi))
                return (len(v[0]), sum(len(x) for x in v[1])) if v else (0, 0)
        return None
    check(got(2, 'Hình bên') == (1, 0), 'AI Câu 2 nhận đúng 1 hình')
    check(got(1, 'Cho đồ thị tọa độ') == (1, 0),
          'Câu 1 PHẦN III nhận hình của nó (không nhầm Câu 1 PHẦN I dù trùng số)')
    check(got(1, 'Một vật dao động') == (0, 0), 'Câu 1 PHẦN I không nhận hình')
    check(got(7, 'Đồ thị nào') == (0, 4), 'Câu 7 nhận 4 hình phương án')
    check(got(3, 'Một ô tô')[0] == 1, 'Câu 3 vẫn đúng hình khi AI làm rơi Câu 4')
    check(got(8, 'Nhiệt độ') == (1, 0) and got(7, 'Đồ thị nào') == (0, 4),
          'hình của câu dẫn → câu ĐẦU NHÓM (Câu 8), không dính câu trước (Câu 7)')
    from core.importer import _json_to_document
    ai_doc = _json_to_document({'title': 'x', 'sections': sections}, 'x', {}, [], img_by_pos=m)
    link_shared_stems(ai_doc)
    a8, _ = q_with(ai_doc, 8, 'Nhiệt độ')
    check(a8 is not None and len(a8.shared_images) == 1 and not a8.images,
          'kết quả AI có câu ghép → hình _chung.png vào hình chung của nhóm')
    # thứ tự giống hệt nhưng số câu lặp ở 3 "đề": ghép theo chữ
    a = [(k % 5 + 1, f'cau so {k} noi dung rieng biet thu {k}') for k in range(15)]
    b = [(k % 5 + 1, f'cau so {k} noi dung rieng biet thu {k}') for k in range(15)]
    mm = FR.align_order(a, b)
    check(all(mm.get(i) == i for i in range(15)), 'align_order: 3 đề lặp số câu 1–5 ghép đúng thứ tự')

    print('4) Lọc trùng khi đọc từng trang (vùng chồng lấn 2 trang)')
    q = lambda n, t: {'number': n, 'text': t, 'options': []}
    page1 = [{'type': 'trac_nghiem_lua_chon', 'label': 'PHẦN I', 'questions':
              [q(17, 'Câu mười bảy nội dung dao động riêng'), q(18, 'Câu mười tám nói về con lắc lò xo')]},
             {'type': 'dung_sai', 'label': 'PHẦN II', 'questions':
              [q(1, 'Một chất điểm dao động điều hòa có đồ thị li độ')]}]
    page2 = [{'type': 'trac_nghiem_lua_chon', 'label': 'PHẦN I', 'questions':
              [q(18, 'Câu mười tám nói về con lắc lò xo')]},
             {'type': 'dung_sai', 'label': 'PHẦN II. Câu trắc nghiệm đúng sai', 'questions':
              [q(1, 'Một chất điểm dao động điều hòa có đồ thị li độ - thời gian'),
               q(2, 'Câu hai phần hai về năng lượng')]}]
    mg = _merge_vision_sections([page1, page2], dedupe='last')
    shape = [(s['type'][:6], [x['number'] for x in s['questions']]) for s in mg]
    check(shape == [('trac_n', [17, 18]), ('dung_s', [1, 2])],
          f'phần lẻ trùng ở chỗ giáp trang bị gộp/bỏ: {shape}')
    check(_is_answer_key_rows([['1.B', '2.C', '3.A'], ['4.D', '5.B', '6. A']]) and
          not _is_answer_key_rows([['t (s)', '0', '1'], ['x (cm)', '2', '4']]),
          'nhận diện bảng đáp án / bảng số liệu')

    print('5) Không phải hình: bảng Đúng-Sai, ảnh thương hiệu, trang bìa, trang trắng, chữ chạy')
    pdf2 = os.path.join(tmp, 'thuong_hieu.pdf')
    build_brand_pdf(pdf2)
    d2 = fitz.open(pdf2)
    ds_rect = fitz.Rect(50, 300, 545, 400)
    check(FR.looks_like_ds_region(d2[1], ds_rect), 'vùng bảng "Phát biểu | Đ | S" + ý a) b) c) → bảng Đúng-Sai')
    check(not FR.looks_like_ds_region(d2[1], fitz.Rect(400, 120, 540, 220)), 'vùng đồ thị không phải bảng Đúng-Sai')
    check(FR.brand_reason(d2[1], fitz.Rect(60, 700, 100, 740)) == 'chữ quảng bá',
          'biểu tượng nhỏ cạnh "Facebook: …" → ảnh thương hiệu')
    check(FR.brand_reason(d2[1], fitz.Rect(400, 120, 540, 220)) == '',
          'đồ thị có chữ chìm "TAILIEUONTHI.NET" vắt ngang → vẫn là hình')
    figs1 = FR.figure_rects(d2[0])
    figs2 = FR.figure_rects(d2[1])
    check(FR.is_cover_page(d2[0]) and figs1 == [], 'trang bìa (ảnh tác giả) → không lấy hình')
    check(len(figs2) == 1 and fitz.Rect(395, 115, 545, 225).contains(figs2[0]),
          f'trang nội dung: chỉ lấy đồ thị, bỏ biểu tượng + vùng bảng Đ/S ({len(figs2)} hình)')
    check(FR.is_blank_page(d2[2]) and not FR.is_blank_page(d2[1]),
          'trang chỉ có logo chìm + số trang → trang trắng; trang nội dung thì không')
    sc = fitz.open()
    for _ in range(4):          # bản scan: mỗi trang 1 ảnh nền phủ kín, cùng vị trí
        sp_ = sc.new_page(width=595, height=842)
        sp_.insert_image(sp_.rect, stream=photo_png(595, 842))
    check(not any(FR.is_blank_page(pg) for pg in sc),
          'trang SCAN (ảnh nền lặp cùng vị trí, không lớp chữ) KHÔNG bị coi là trang trắng')
    sc.close()
    from core.pdf_word_figures import _running_texts, strip_running_text
    md = 'TÀI LIỆU KHÓA HỌC 2K11\n\n**Câu 1.** Nội dung\n\nTAILIEUONTHI.NET\n\nA. 2 cm'
    md2 = strip_running_text(md, d2)
    check('KHÓA HỌC' not in md2 and 'TAILIEUONTHI' not in md2 and 'Câu 1.' in md2 and 'A. 2 cm' in md2,
          'chữ chạy quảng bá (lặp 3 trang) + dòng chỉ là quảng bá bị bỏ khỏi bài')
    from core.importer import _json_to_document
    jd = _json_to_document({'sections': [{'type': 'trac_nghiem_lua_chon', 'label': 'PHẦN I', 'questions': [
        {'number': 1, 'text': 'Đồ thị như hình {{IMG_0}} bên', 'options': ['A. 1', 'B. {{IMG_3}}']},
    ]}]}, 'x', {}, [])
    qq = jd.sections[0].questions[0]
    check('{{IMG' not in qq.text and '{{IMG' not in ''.join(qq.options),
          'thẻ {{IMG_n}} AI tự bịa (đường PDF, không có ảnh) bị gỡ khỏi đề/phương án')
    from core.pdf_word_figures import _dedup_with_gemini
    keep, drop, prot = _dedup_with_gemini([], [(1, fitz.Rect(60, 310, 300, 390))], [ds_rect], ds_tabs=[ds_rect])
    check(drop == [1] and prot == [], 'ảnh Gemini đè lên bảng Đúng-Sai → bỏ, không còn được "bảo vệ"')
    d2.close()

    # ── Hình đứng trước câu đầu, hình rớt sang trang riêng, nhập một dải trang (02/01/2027) ──
    from core import importer as imp, figure_rules as fr
    tam = tempfile.mkdtemp()
    goc_dir, imp.IMG_DIR = imp.IMG_DIR, tam
    try:
        f6 = os.path.join(tam, 'sau_trang.pdf')
        d6 = fitz.open()
        px = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 60, 60))
        mau = 40

        def trang(chu, hinh=None):
            nonlocal mau
            g = d6.new_page()
            g.insert_text((60, 40), 'GV: Ho Tan Tai', fontsize=10)
            g.insert_text((290, 815), str(g.number + 1), fontsize=10)
            for j, c in enumerate(chu):
                g.insert_text((60, 90 + 22 * j), c, fontsize=11)
            if hinh:
                mau += 25
                px.clear_with(mau)
                g.insert_image(fitz.Rect(*hinh), pixmap=px, keep_proportion=False)
        doan = ['Luc can cua chat luu phu thuoc hinh dang va toc do cua vat khi chuyen dong.'] * 6
        cau = lambda n: [f'Câu {n}. Mot vat so {n} roi trong khong khi, luc can thay doi the nao khi toc do tang?',
                         'A. Tang dan theo toc do cua vat.', 'B. Giam dan theo toc do cua vat.']
        trang(['BO DE ON TAP VAT LI'], (100, 200, 400, 500))          # 1: bìa
        trang(doan)
        trang(doan)
        trang([], (120, 100, 420, 420))                               # 4: chỉ có hình của lý thuyết, không chữ
        trang(['II. De tren lop'] + cau(1) + cau(2))
        trang(cau(3))
        trang([], (262, 111, 333, 300))                               # 7: hình của câu 3 rớt sang trang riêng
        d6.save(f6)
        check([bool(fr.figure_rects(p)) for p in d6] == [False, False, False, True, False, False, True],
              'trang chỉ có một hình vẫn lấy được hình, trang bìa thì không')
        d6.close()
        f47 = os.path.join(tam, 'dai_4_7.pdf')
        imp.subset_pdf(f6, f47, '4-7')
        fb = imp.import_pdf(f47)
        fb = fb[0] if isinstance(fb, tuple) else fb
        check(len(fb._fig_meta['fig_owner']) == 2, 'nhập trang 4-7: trang đầu dải không bị coi là bìa')
        ss = [{'type': 'trac_nghiem_lua_chon', 'label': 'II. De tren lop', 'questions': [
            {'number': n, 'text': cau(n)[0][7:], 'options': cau(n)[1:]} for n in (1, 2, 3)]}]
        bq, bo, bk = imp._collect_fallback_images(fb)
        # bản đọc thường có gắn nhầm hình đứng trước câu đầu vào một câu nào đó thì cũng không được lấy theo
        dau = [f for f, o in fb._fig_meta['fig_owner'].items() if o < 0]
        bk = {**bk, ('tu_luan', 99): ([imp.Image(filename=f) for f in dau], [])}
        kq = imp._json_to_document({'sections': ss}, 'x', bq, bo, img_by_key=bk, img_by_pos=imp._align_fallback_images(ss, fb))
        cho = {}
        for sec in kq.sections:
            for im in sec.images:
                cho.setdefault(im.filename, []).append('lời dẫn')
            for q in sec.questions:
                for im in q.images:
                    cho.setdefault(im.filename, []).append(q.number)
        check(sorted(map(str, cho.values())) == ["['lời dẫn']", '[3]'],
              'hình trước câu đầu chỉ ở lời dẫn (không gắn thêm vào câu cuối), hình rớt trang về đúng câu 3')
    finally:
        imp.IMG_DIR = goc_dir
        for x in os.listdir(tam):
            os.remove(os.path.join(tam, x))
        os.rmdir(tam)

    # dọn ảnh do bài test sinh ra trong data/uploads/images
    from core.importer import IMG_DIR
    for s in doc.sections:
        for q in s.questions:
            for im in list(q.images) + list(q.shared_images or []) + \
                    [x for lst in (q.option_images or []) for x in lst]:
                try:
                    os.remove(os.path.join(IMG_DIR, im.filename))
                except OSError:
                    pass

    print(f"\n{RES['pass']} PASS, {RES['fail']} FAIL")


if __name__ == '__main__':
    main()
    sys.exit(1 if RES['fail'] else 0)
