"""
kiem_tra_muc_do.py — ĐO chất lượng nhận diện mức độ (core/muc_do.py) bằng AI THẬT trên bộ
tình huống cố định test_data/muc_do/tinh_huong.json (mục 10 của bộ quy tắc). Chỉ đo, không sửa
cấu hình. Chạy khi đổi model Giải bài hoặc sửa SYSTEM_PROMPT của core/muc_do.py.

    python kiem_tra_muc_do.py                 # model Giải bài trong Cài đặt
    python kiem_tra_muc_do.py --model ag/gemini-3-flash
    python kiem_tra_muc_do.py --lan 3         # chạy 3 lượt (AI dao động theo lượt)

Mức kỳ vọng là KỲ VỌNG THIẾT KẾ, chưa phải nhãn chuyên gia — dùng để bắt lỗi kiểu "ráp công thức
bị gán VD", "kể chuyện nâng mức", không thay cho kiểm định của tổ chuyên môn.
"""
import argparse
import json
import os
import sys
import time

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

from core.db import get_settings
from core.gemini_keys import joined
from core.document_model import Document, Section, Question
from core.muc_do import classify_document

SEC_TYPE_ORDER = ['trac_nghiem_lua_chon', 'dung_sai', 'tra_loi_ngan', 'tu_luan']


def build_doc(cases):
    secs = {t: Section(type=t, label=t) for t in SEC_TYPE_ORDER}
    owner = {}
    for c in cases:
        q = Question(number=len(secs[c['loai']].questions) + 1, text=c['de'],
                     options=c.get('phuong_an', []), sub_items=c.get('y', []))
        secs[c['loai']].questions.append(q)
        owner[q.id] = c
    return Document(title='Bộ tình huống mức độ', grade=12,
                    sections=[s for s in secs.values() if s.questions]), owner


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', default='')
    ap.add_argument('--lan', type=int, default=1)
    ap.add_argument('--effort', default='', help='chỉ với model claude-…: low / medium / high')
    a = ap.parse_args()
    st = get_settings()
    model = a.model or st.get('model_exercise', '')
    if a.effort:
        import core.muc_do as M
        M.EFFORT_CLAUDE = a.effort
    cases = json.load(open('test_data/muc_do/tinh_huong.json', encoding='utf-8'))['cau']
    total = hit = 0
    for lan in range(1, a.lan + 1):
        doc, owner = build_doc(cases)
        t0 = time.time()
        res = classify_document(doc, joined(st), st.get('claude_api_key', ''),
                                st.get('niner_router_key', ''),
                                st.get('niner_router_url', 'http://localhost:20128/v1'),
                                model=model, force=True)
        print(f'\n== Lượt {lan} · {model} · {time.time() - t0:.0f} s · '
              f'{res["n_done"]} câu' + (f' · thông báo: {res["notices"]}' if res['notices'] else ''))
        for qid, c in owner.items():
            r = res['results'].get(qid)
            if not r:
                print(f'  {c["id"]}: KHÔNG có kết quả')
                total += 1
                continue
            for x in r['items']:
                allow = c['cho_phep_y'][x['item']] if 'cho_phep_y' in c else c['cho_phep']
                good = x['level'] in allow
                total += 1
                hit += good
                tag = c['id'] + ('' if x['item'] == 'chung' else f' {x["item"]})')
                print(f'  {"ĐẠT " if good else "LỆCH"} {tag:<7} AI={x["level"]!s:<5} '
                      f'(cho phép {"/".join(str(v) for v in allow)}) [{x["status"]}] '
                      f'{x["rationale"][:110]}')
        if a.lan > 1 and lan < a.lan:
            time.sleep(3)
    from core.ai_solver import CLAUDE_DEM
    if CLAUDE_DEM:
        v, d, r = (sum(x[i] for x in CLAUDE_DEM) for i in (1, 2, 3))
        print(f'\nKhóa Claude: {len(CLAUDE_DEM)} lượt, {v} chữ vào + {d} lấy từ bộ đệm, {r} chữ ra (đơn vị token)')
    print(f'\nKhớp kỳ vọng thiết kế: {hit}/{total}')
    sys.exit(0 if hit == total else 1)


if __name__ == '__main__':
    main()
