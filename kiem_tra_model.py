"""
kiem_tra_model.py — ĐO một model AI trước khi đổi sang dùng (xem CLAUDE.md mục
"BỘ QUY TẮC CỐ ĐỊNH & HỢP ĐỒNG MODEL AI"). Chỉ đo, KHÔNG sửa cấu hình.

    python kiem_tra_model.py --model ag/gemini-3-flash
    python kiem_tra_model.py --model ag/gemini-3.8-flash-low --luong nhap --lan 5
    python kiem_tra_model.py --model gemini-3.5-flash --luong giai

Ba luồng phụ thuộc AI, mỗi luồng kiểm đúng HỢP ĐỒNG đầu ra của nó:
  nhap  Nhập đề: đọc CẢ đề mẫu 1 lượt → JSON hợp lệ, đúng số câu từng phần theo
        lớp chữ PDF (đề chữ 28 câu, đề nhiệt 37 câu). Đo --lan lượt (mặc định 3).
        Chỉ model 9Router (dạng "nhà/cung-cấp").
  giai  Giải bài: test_data/model_bench/giai_mau.json (đáp án biết trước) → đủ
        [CÂU n], đúng đáp án, công thức còn đúng sau bộ chuẩn hoá xuất Word.
  p2w   PDF→Word (đường lai): trang 2–3 đề chữ (2 hình) + 2 trang đề scan → không
        trang lỗi, đủ hình, dấu $ cân bằng. Chỉ model 9Router.
  --so-sanh  đo thêm model chính hiện tại (config.VISION_MODELS[0]) ở luồng Nhập đề
        CÙNG LÚC: chất lượng AI dao động theo ngày (model chính đo 13/10 đúng 5/5,
        15/10 đúng 4/6) → model mới đạt khi KHÔNG KÉM model đang dùng.
Kết luận ĐẠT chỉ khi mọi luồng được đo đều đạt. Dữ liệu tạm (ảnh, thư mục làm
việc) được dọn sau khi đo; bộ nhớ đệm trang PDF→Word bị bỏ qua để đo model thật.
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

BENCH = os.path.join(APP, 'test_data', 'model_bench')
DE_CHU = [('de_chu_28cau.pdf', [18, 4, 6]), ('de_nhiet_4trang.pdf', [18, 4, 5, 10])]
DE_SCAN = 'de_scan_3trang.pdf'


def _is_router(m: str) -> bool:
    return '/' in (m or '')


def _settings():
    from core.db import get_settings
    from core.gemini_keys import joined
    st = get_settings()
    return (st.get('niner_router_key', ''), st.get('niner_router_url', 'http://localhost:20128/v1'),
            joined(st), st.get('claude_api_key', ''))


# ── Nhập đề ──────────────────────────────────────────────────────────────
def do_nhap(model: str, lan: int, need: float = 0.66) -> tuple:
    from core.importer import (_render_pdf_pages, _call_9router_vision_json,
                               _extract_and_parse_json, _merge_vision_sections, _section_counts)
    key, url, _, _ = _settings()
    ok_runs, tot, lines = 0, 0, []
    for fn, want in DE_CHU:
        imgs = _render_pdf_pages(os.path.join(BENCH, fn), max_pages=10)
        for k in range(lan):
            tot += 1
            t = time.time()
            try:
                raw = _call_9router_vision_json(imgs, key, url, model)
                data = _extract_and_parse_json(raw)
                secs = (data or {}).get('sections') or []
                got = _section_counts(_merge_vision_sections([secs])) if secs else []
                salv = (data or {}).get('_salvaged')
                good = got == want
                note = 'JSON hỏng (đã cứu từng câu)' if salv is not None else ('JSON rỗng/hỏng' if not secs else '')
            except Exception as e:
                got, good, note = [], False, f'lỗi: {str(e)[:80]}'
            ok_runs += good
            lines.append(f'  {"ĐÚNG" if good else "SAI "} {fn} lượt {k + 1}: {got} (cần {want}) '
                         f'{time.time() - t:.0f}s {note}')
            time.sleep(3)          # 9Router từng sập khi bị gọi dồn dập
    passed = ok_runs >= max(1, round(need * tot))
    n_bad_json = sum('JSON' in x for x in lines)
    return passed, (f'Nhập đề: {ok_runs}/{tot} lượt đúng số câu, JSON hỏng {n_bad_json}/{tot} '
                    f'(bộ đọc cứu được — càng ít càng tốt)'), lines


# ── Giải bài ─────────────────────────────────────────────────────────────
def do_giai(model: str) -> tuple:
    from core.document_model import Document
    from core.ai_solver import solve_document
    from core.latex_normalize import prepare_word_math
    key, url, gkey, ckey = _settings()
    raw = json.load(open(os.path.join(BENCH, 'giai_mau.json'), encoding='utf-8'))
    answers = {q['id']: q['dap_an'] for s in raw['sections'] for q in s['questions']}
    doc = Document.from_dict(raw)
    t = time.time()
    res = solve_document(doc, gemini_key=gkey, claude_key=ckey, niner_key=key, niner_url=url,
                         model_theory=model, model_exercise=model)
    dt = time.time() - t
    lines = []
    if 'error' in res:
        return False, f'Giải bài: lỗi {res["error"][:100]}', lines
    n_ok = 0
    for qid, want in answers.items():
        sol = res.get(qid, '') or ''
        plain = re.sub(r'[*$\\{}]', '', sol)
        if not sol or 'không giải được' in sol:
            good, why = False, 'không có lời giải'
        elif re.fullmatch(r'[A-D]', want):
            m = re.findall(r'(?:Chọn|chọn|Đáp án|đáp án)\s*:?\s*([A-D])\b', plain)
            good, why = (bool(m) and m[-1] == want), f'chọn {m[-1] if m else "?"}'
        elif re.fullmatch(r'[ĐS]{4}', want):
            got = ''
            for L in 'abcd':
                mm = re.search(L + r'\)\s*[:\-–]?\s*(Đúng|Sai|đúng|sai)', plain)
                got += ('Đ' if mm and mm.group(1).lower().startswith('đ') else 'S') if mm else '?'
            good, why = got == want, got
        else:
            good = want.replace(',', '.') in plain.replace(',', '.')
            why = 'có ' + want if good else 'không thấy ' + want
        # công thức sau bộ chuẩn hoá xuất Word: $ cân bằng, không còn lệnh LaTeX ngoài $
        w = prepare_word_math(sol)
        outside = re.sub(r'\$[^$]*\$', ' ', w)
        fmt_ok = w.count('$') % 2 == 0 and not re.search(r'\\[A-Za-z]{2,}', outside)
        good = good and fmt_ok
        n_ok += good
        lines.append(f'  {"ĐÚNG" if good else "SAI "} {qid}: {why}' + ('' if fmt_ok else ' | công thức hỏng sau chuẩn hoá'))
    passed = n_ok == len(answers)
    return passed, f'Giải bài: {n_ok}/{len(answers)} câu đúng + công thức hợp lệ ({dt:.0f}s)', lines


# ── PDF→Word ─────────────────────────────────────────────────────────────
def do_p2w(model: str) -> tuple:
    from core import model_chain
    import core.pdf_to_word as P
    from docx import Document as Docx
    key, url, gkey, _ = _settings()
    model_chain._CONFIGURED = [model]
    model_chain.reset()
    P._PageCache.get = lambda self, idx: None          # đo model thật, không dùng kết quả cũ
    P._PageCache.put = lambda self, idx, md: None
    tmp = tempfile.mkdtemp(prefix='ktm_')
    lines, passed = [], True
    for fn, pages, min_img in (('de_chu_28cau.pdf', '2-3', 2), (DE_SCAN, '1-2', 1)):
        stem = '_ktm_' + os.path.splitext(fn)[0]
        src = os.path.join(tmp, stem + '.pdf')
        shutil.copy(os.path.join(BENCH, fn), src)
        out = os.path.join(tmp, stem + '.docx')
        t = time.time()
        try:
            res = P.convert_pdf_to_word(src, out, page_range=pages, method='hybrid',
                                        gemini_api_key=gkey, niner_url=url, niner_key=key)
            d = Docx(out)
            text = '\n'.join(p.text for p in d.paragraphs)
            n_img = len(d.inline_shapes)
            failed = res.get('failed_pages') or []
            good = not failed and n_img >= min_img and text.count('$') % 2 == 0 and len(text) > 500
            lines.append(f'  {"ĐÚNG" if good else "SAI "} {fn} trang {pages}: {len(text)} ký tự, '
                         f'{n_img} hình, trang lỗi {failed}, $ {"cân" if text.count("$") % 2 == 0 else "LẺ"} '
                         f'({time.time() - t:.0f}s)')
        except Exception as e:
            good = False
            lines.append(f'  SAI  {fn}: lỗi {str(e)[:100]}')
        passed = passed and good
        shutil.rmtree(os.path.join(APP, 'data', 'marker_out', stem), ignore_errors=True)
    shutil.rmtree(tmp, ignore_errors=True)
    return passed, 'PDF→Word: ' + ('đạt' if passed else 'không đạt'), lines


def main():
    ap = argparse.ArgumentParser(description='Đo model AI trước khi đổi (không sửa cấu hình).')
    ap.add_argument('--model', required=True, help='vd ag/gemini-3-flash, gemini-3.5-flash')
    ap.add_argument('--luong', default='nhap,giai,p2w', help='nhap,giai,p2w (mặc định cả 3)')
    ap.add_argument('--lan', type=int, default=3, help='số lượt đo Nhập đề cho mỗi đề mẫu')
    ap.add_argument('--so-sanh', action='store_true',
                    help='đo cả model chính hiện tại ở luồng Nhập đề để so (khuyên dùng khi quyết định đổi)')
    a = ap.parse_args()
    luong = [x.strip() for x in a.luong.split(',') if x.strip()]
    print(f'== Đo model {a.model} — luồng {luong}')
    from core.importer import IMG_DIR
    before = set(os.listdir(IMG_DIR)) if os.path.isdir(IMG_DIR) else set()
    results = []
    for l in luong:
        if l in ('nhap', 'p2w') and not _is_router(a.model):
            print(f'-- bỏ qua {l}: Nhập đề / PDF→Word dùng model 9Router (dạng "nhà/model"); '
                  f'model Gemini trực tiếp chỉ là dự phòng (config.GEMINI_DIRECT_MODELS)')
            continue
        fn = {'nhap': lambda: do_nhap(a.model, a.lan), 'giai': lambda: do_giai(a.model),
              'p2w': lambda: do_p2w(a.model)}.get(l)
        if not fn:
            print('-- không biết luồng', l)
            continue
        print(f'-- {l} …', flush=True)
        ok, head, lines = fn()
        if l == 'nhap' and a.so_sanh:
            import config
            base = config.VISION_MODELS[0]
            if base != a.model:
                print(f'   (đo model chính {base} để so…)', flush=True)
                _, bhead, blines = do_nhap(base, a.lan)
                n_new = sum(x.lstrip().startswith('ĐÚNG') for x in lines)
                n_base = sum(x.lstrip().startswith('ĐÚNG') for x in blines)
                ok = n_new >= n_base
                head += f' — model chính {base}: {n_base}/{len(blines)} → ' + (
                    'không kém, đạt' if ok else 'KÉM HƠN')
        print(('ĐẠT   ' if ok else 'KHÔNG ') + head)
        for x in lines:
            print(x)
        results.append(ok)
    if os.path.isdir(IMG_DIR):                  # dọn ảnh do lượt đo sinh ra
        for f in set(os.listdir(IMG_DIR)) - before:
            try:
                os.remove(os.path.join(IMG_DIR, f))
            except OSError:
                pass
    verdict = bool(results) and all(results)
    print(f'\n== KẾT LUẬN {a.model}: ' + ('ĐẠT — có thể đưa vào config / Cài đặt' if verdict
                                          else 'KHÔNG ĐẠT — giữ model hiện tại'))
    sys.exit(0 if verdict else 1)


if __name__ == '__main__':
    main()
