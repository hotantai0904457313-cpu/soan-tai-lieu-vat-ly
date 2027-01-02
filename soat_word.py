"""Soát file Word do PDF→Word / Xuất Word tạo ra theo các BẤT BIẾN ở CLAUDE.md mục 15.10.

    python soat_word.py "duong\\dan\\file.docx" [file2.docx …]

Không sửa gì — chỉ in những đoạn vi phạm. Mã thoát ≠ 0 khi có vi phạm.
Dùng sau MỖI lần sửa quy tắc công thức / bảng / phân loại trang: chuyển lại 1–2 đề
thật rồi chạy file này, đừng chỉ tin test đơn vị.
"""
import re
import unicodedata
import sys

import docx
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding='utf-8')

# Bộ nhận bảng Đúng–Sai ở đây viết RIÊNG, không dùng core/bang_dung_sai.py: bộ xuất nhận sót thì bộ soát vẫn phải thấy.
_NHAN_Y = re.compile(r'^\W*(?:Ý\s+)?([a-h])\s*(?:[.):,]|/|$)')                       # ô mở đầu bằng nhãn ý, hoặc chỉ có nhãn
_TRONG = re.compile(r'(?:đúng|sai|hay|hoặc|đ|s|[\W_xv])*', re.I)                      # ô trống, ô tích, dấu Đ / S
_O_DS = re.compile(r'\W*(đúng|đ|sai|s)(?:\s*\([^()]{1,12}\))?\W*', re.I)
_TEN_COT = re.compile(r'(?:(?:các|những|nội dung|phát biểu|nhận định|mệnh đề|khẳng định|ý kiến|phương án|đáp án|trả lời|kết quả|kết luận|đánh giá|lựa chọn|chọn|học sinh|hs|em|của|ý|câu|thứ tự|s?tt)(?=\W|$)|'
                      + _TRONG.pattern[3:-2] + ')*', re.I)
_TEN_GOP = re.compile(r'(?:.{0,18}\W)?(?:đúng|đ)\b.{0,12}\b(?:sai|s)\b(?:\W.{0,18})?', re.I)                   # "Điền Đ/S", "Đánh giá (Đ/S)", "Đ/S (0,25 điểm)"
_PHAT_BIEU = re.compile(r'(?:các |những |nội dung )*(?:phát biểu|nhận định|nhận xét|mệnh đề|khẳng định|ý kiến)\b', re.I)
_BA_CHU = re.compile(r'[^\W\d_]+(?:\s+[^\W\d_]+){2}')                                # có lời: ba chữ liền nhau
_DAP_AN = re.compile(r'\$[^$]*\$|công thức|\b[a-h]\s*[.)]|\b(?:đúng|sai|đ|s)\b', re.I)
_LENH = re.compile(r'\W*(?:em )?(?:hãy|tính|nêu|viết|kể|vẽ|xác định|giải thích|tìm|so sánh|cho biết|chứng minh|trình bày|mô tả|đo|ghi|điền|chọn|vì sao|tại sao)\b', re.I)
_MUC = re.compile(r'(?:NB|TH|VDC?|nhận biết|thông hiểu|vận dụng(?: cao)?|[01][.,]\d+\s*(?:đ|điểm)?)', re.I)
_SO_THU_TU = re.compile(r'(?:câu\s*)?\d*\W*', re.I)


def la_dung_sai(hang) -> bool:
    """Bảng Word (chữ từng ô; công thức, hình ghi "công thức") có phải câu Đúng–Sai không: có cột Đ và cột S cạnh các phát biểu; có một cột ghi
    Đúng / Sai cạnh các ý a) b)…; hoặc ngoài các ý a) b)… không còn chữ nào. Không phải: bảng thuật ngữ "a. Dao động | định nghĩa…", bảng đáp án
    "Câu | a | b | c | d", bảng thống kê có số dưới "Đúng | Sai", hai danh sách a) b) đứng cạnh nhau."""
    def nhan(c, r):                                                                  # một ô có thể chứa nhiều ý, mỗi ý một dòng
        return [m.group(1).lower() for d in (c.split('\n') if len(r) > 1 else [c]) for m in [_NHAN_Y.match(d)] if m and (len(d) > 1 or len(r) > 2)]

    def y(r):
        return [x for c in r for x in nhan(c, r)]

    def chu(r):
        return [c for c in r if not _TRONG.fullmatch('\n'.join(_NHAN_Y.sub('', d, count=1) for d in c.split('\n'))) and not _SO_THU_TU.fullmatch(c) and not (co_tich and _MUC.fullmatch(c.strip()))]

    def cau(c, ngan=False):                                                          # một phát biểu, không phải số câu, tên nhóm, tên đại lượng
        n = len(re.findall(r'[^\W\d_]+', re.sub(r'\$[^$]*\$', ' ', c)))
        return n > (2 if ngan or c.strip()[-1:] in ('.', '!') else 4)

    def giai_thich(ten, duoi, cot):
        """Bên phải cột Đ, S có lời giải thích đã viết ("Ý | Đúng/Sai | Giải thích"): bộ xuất cố ý giữ là bảng."""
        return any(len(re.findall(r'[^\W\d_]{2,}', c)) > 1 and not _PHAT_BIEU.match(dict(enumerate(ten)).get(j, ''))
                   for r in duoi if any(re.search(r'\w', c) for c in r[:min(cot)]) for j, c in enumerate(r) if j > max(cot))
    if not hang:
        return False
    hang = [[unicodedata.normalize('NFC', re.sub('[\u200b-\u200f\ufeff]', '', c)).replace('\xd0', 'Đ') for c in r] for r in hang]        # chữ tổ hợp, "Ð" của phông cũ
    hoa = [r for r in hang if any(re.match(r'\W*[A-H]\s*[.)]\s*\w', c) for c in r)]    # "A. … | Đ", "B. … | S": nhãn viết hoa cạnh cột ghi Đ, S
    if len(hoa) > 1 and any(all(j < len(r) and _O_DS.fullmatch(r[j]) for r in hoa) for j in range(1, len(hoa[0]))):
        hang = [[re.sub(r'^(\W*)([A-H])(?=\s*[.)]\s*\w)', lambda m: m.group(1) + m.group(2).lower(), c) for c in r] for r in hang]
    co_tich = any(re.fullmatch('[xX✓✔✗✘☑☒✅❌]', c.strip()) for r in hang for c in r)
    pb = any(_PHAT_BIEU.match(c) for r in hang[:3] if not y(r) for c in r)
    for i, r in enumerate(hang[:3] if sum(bool(c.strip()) for c in hang[0]) == 1 else hang[:2]):        # ba hàng khi hàng đầu là câu dẫn
        cot = {j: m.group(1)[0].lower() for j, c in enumerate(r) for m in [_O_DS.fullmatch(c)] if m}
        duoi = hang[i + 1:]
        if sorted(cot.values()) == ['s', 'đ'] and not giai_thich(r, duoi, cot) and not (i and any(c.strip() for j, c in enumerate(r) if j not in cot) and len(set(hang[i - 1])) > 1 and chu([hang[i - 1][j] for j in cot if j < len(hang[i - 1])])):
            o = [(x[j].strip(), d) for x in duoi for j, d in cot.items() if j < len(x) and x[j].strip()]
            o = [(re.sub(r'^([xXvV√✓✔+])\s*\([^()]{1,12}\)$', r'\1', c), d) for c, d in o]
            thuong = any(re.fullmatch(r'[\d.,%/\s]+', c) or m and m.group(1)[0].lower() != d for c, d in o for m in [_O_DS.fullmatch(c)])   # số; "S" dưới cột Đ
            hai = [[x[j].strip() for j in cot if j < len(x)] for x in duoi]
            thuong = thuong or any(len(set(v)) == 2 and not any(map(_TRONG.fullmatch, v)) for v in hai)                                     # "N | n", "25 em | 5 em"
            la_dau = all(_TRONG.fullmatch(c) or len(c) < 3 or re.fullmatch(r'\$?\\\w+\$?', c) for c, _ in o) or sum(map(len, map(y, duoi))) > 1
            co_y = any(map(y, duoi))
            if not thuong and la_dau and any(re.search(r'[^\W\d_]{2}', c) if co_y else cau(c, pb) for x in duoi for j, c in enumerate(x) if j not in cot):
                return True                                                           # "Câu 1 | ☐ | ☐", "Bạn An | x |": phiếu trả lời, bảng ghi điểm
    for j in range(max(map(len, hang))) if pb and not any(map(y, hang)) else ():         # "Phát biểu | Trả lời": cột ghi Đúng, Sai cạnh các phát biểu không đánh chữ cái
        o = [r[j] for r in hang[1:] if j < len(r)]
        khac = [[c for k, c in enumerate(r) if k != j and not _TRONG.fullmatch(c) and not _SO_THU_TU.fullmatch(c)] for r in hang[1:]]
        if all(map(_TRONG.fullmatch, o)) and (any(map(_O_DS.fullmatch, o)) or _TEN_GOP.fullmatch(dict(enumerate(hang[0])).get(j, ''))) \
                and all(len(v) in (1, 1 + bool(re.match(r'\W*(?:câu|ý|lệnh) hỏi|câu dẫn|tình huống|đề|bài', hang[0][0], re.I))) for v in khac) and any(cau(v[-1], True) for v in khac):
            return True
    dau = [] if y(hang[0]) else chu(hang[0])                                         # tên các cột
    than = [r for r in hang[not y(hang[0]):] if y(r) or len(chu(r)) > 1]
    n, m = sum(bool(nhan(c, r)) for r in than for c in r), sum(len(chu(r)) for r in than)        # số ô có nhãn ý, số ô chữ
    if sum(len(y(r)) for r in than) < 2 or m < n or any(len(set(y(r))) < len(y(r)) for r in than):
        return False
    if (any(re.search(r'\d', c) and _SO_THU_TU.fullmatch(c) for r in than for c in r) or any(re.fullmatch('(?i)đáp án|đáp số|kết quả|trả lời', c) for c in hang[0])) and not any(_BA_CHU.search(_DAP_AN.sub(' . ', c)) for r in than for c in r):
        return False                                                                  # "1 | a) Đ; b) S", "2 | a) 5 N": bảng đáp án
    ds = [j for j in range(max(map(len, than))) if {m.group(1)[0].lower() for r in than if j < len(r) for d in r[j].split('\n') for m in [_O_DS.fullmatch(d)] if m} and all(_TRONG.fullmatch(r[j]) or _O_DS.fullmatch(r[j]) for r in than if j < len(r))]
    if len(ds) == 1 and not y(hang[0]) and ds[0] < len(hang[0]) and not _TEN_COT.fullmatch(hang[0][ds[0]]) and not any(re.search('đ|sai', r[ds[0]], re.I) for r in than if ds[0] < len(r)):
        return False                                                                  # "Đơn vị | s" (giây), "Kí hiệu | S"
    trong = [j for j in range(max(map(len, than))) if all(_TRONG.fullmatch(r[j]) for r in than if j < len(r))]
    ghi = bool(trong) and any(re.fullmatch(r'\W*(?:bảng|phiếu)(?: [^\W_]+){1,7}\W*', c, re.I) for c in hang[0])        # "BẢNG GHI KẾT QUẢ"
    cham = sum(bool(re.fullmatch(r'[\s.…_]*(?:…|\.{3}|_{3})[\s.…_]*', c)) for r in hang for c in r) > 1
    if not ds and not pb and not any(_O_DS.fullmatch(c) or _TEN_GOP.fullmatch(c) for c in hang[0]) and (ghi or (cham or not y(hang[0]) and any(j < len(hang[0]) and hang[0][j].strip() for j in trong))
                              and not (all(cau(c) and not _LENH.match(_NHAN_Y.sub('', c)) and c.strip()[-1:] not in '?)' for r in than for c in chu(r))
                                       and (2 * sum(c.strip()[-1:] == '.' for r in than for c in chu(r)) >= m or not cham and all(re.fullmatch('(?i)trả lời|đáp án', hang[0][j].strip()) for j in trong if j < len(hang[0]) and hang[0][j].strip())))):
        return False                                                                  # "Nội dung | Kết quả", cột sau để trống hay kẻ dòng chấm cho học sinh ghi
    if ds and not any(re.search(r'[^\W\d_]{2}', re.sub(r'(?i)^(?:nb|th|vdc?|nhận biết|thông hiểu|vận dụng(?: cao)?|[\d.,]+\s*(?:đ|điểm)?)$', '', c)) for r in than for c in chu(r)):
        return False                                                                  # "a) | Đúng | NB": bảng đáp án
    # "Câu hỏi | Trả lời", "Đại lượng | Định nghĩa", "Nhận định của An | Nhận xét của em"
    bang = len(dau) > 1 and (not all(_TEN_COT.fullmatch(c) or _PHAT_BIEU.match(c) or _TEN_GOP.fullmatch(c) for c in dau) or sum(bool(_PHAT_BIEU.match(c)) for c in dau) > 1 and not any(map(_O_DS.fullmatch, hang[0])))
    return len(ds) == 1 and not giai_thich(hang[0], than, ds) or not ds and m == n and not bang


def _chu_o(o) -> str:
    """Chữ của một ô, không kể bảng lồng bên trong; công thức, đối tượng MathType, hình không có w:t nên ghi thay bằng một từ."""
    ra = []
    for p in o.iter(qn('w:p')):
        if next(p.iterancestors(qn('w:tc')), None) is o:
            ra.append(''.join(x.text or '' if x.tag == qn('w:t') else ' công thức ' for x in p.iter(qn('w:t'), qn('m:oMath'), qn('w:object'), qn('w:drawing'), qn('w:pict'))))
    return '\n'.join(ra).strip()


def soat(path):
    d = docx.Document(path)
    paras = [p.text for p in d.paragraphs]
    full = '\n'.join(paras)
    bad = 0
    print(f'== {path}\n   đoạn: {len(paras)} · bảng: {len(d.tables)} · hình: {len(d.inline_shapes)}')
    # B4 — câu Đúng-Sai không được là bảng
    ds = 0
    bang = list(d.element.body.iter(qn('w:tbl')))                                      # cả bảng lồng trong ô
    for t in bang:
        hang = [[_chu_o(c) for c in r.tc_lst] for r in t.tr_lst]
        if hang and la_dung_sai(hang):
            ds += 1
            print('      BẢNG Đ/S:', ' '.join(hang[len(hang) > 1])[:90])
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
