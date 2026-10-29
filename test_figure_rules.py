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
        put(pg, 50, 14, 'THPT HÀ HUY TẬP                                   GV: HỒ TẤN TÀI', size=9)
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


def main():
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
