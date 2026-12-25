"""Soát file Word do PDF→Word / Xuất Word tạo ra theo các BẤT BIẾN ở CLAUDE.md mục 15.10.

    python soat_word.py "duong\\dan\\file.docx" [file2.docx …]

Không sửa gì — chỉ in những đoạn vi phạm. Mã thoát ≠ 0 khi có vi phạm.
Dùng sau MỖI lần sửa quy tắc công thức / bảng / phân loại trang: chuyển lại 1–2 đề
thật rồi chạy file này, đừng chỉ tin test đơn vị.
"""
import re
import sys

import docx

sys.stdout.reconfigure(encoding='utf-8')

def soat(path):
    d = docx.Document(path)
    paras = [p.text for p in d.paragraphs]
    full = '\n'.join(paras)
    bad = 0
    print(f'== {path}\n   đoạn: {len(paras)} · bảng: {len(d.tables)} · hình: {len(d.inline_shapes)}')
    # B4 — câu Đúng-Sai không được là bảng
    ds = 0
    for t in d.tables:
        cells = [c.text.strip() for r in t.rows for c in r.cells]
        head = {c.lower() for c in cells[:8]}
        n_sub = sum(1 for r in t.rows if re.match(r'^\s*[a-d][.)]', r.cells[0].text))
        if (head & {'đ', 'đúng'} and head & {'s', 'sai'}) or n_sub >= 2:
            ds += 1
            print('      BẢNG Đ/S:', (t.rows[1].cells[0].text if len(t.rows) > 1 else cells[0])[:90])
    print(f'   B4 bảng Đúng-Sai: {ds}')
    bad += ds
    if full.count('$') % 2:
        print('   B6 số dấu $ LẺ:', full.count('$'))
        bad += 1
    # Cùng bộ quy tắc với cổng chất lượng của app (core/page_gate.py): JSON thô, công
    # thức bẹp, lệnh LaTeX lạ, ngoặc lệch, \\text rỗng, khối $$ rác…
    from core.page_gate import doc_problems, docx_texts
    probs = doc_problems(paras) + [('Bảng', w, t) for _x, w, t in doc_problems(docx_texts(path)[1])]
    print(f'   CỔNG CHẤT LƯỢNG: {len(probs)}')
    for where, why, snippet in probs[:25]:
        print(f'         [{where}] {why}: {snippet[:110]}')
    bad += len(probs)
    return bad


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    total = sum(soat(p) for p in sys.argv[1:])
    print('\nKẾT QUẢ:', 'SẠCH' if not total else f'{total} chỗ vi phạm')
    sys.exit(1 if total else 0)
