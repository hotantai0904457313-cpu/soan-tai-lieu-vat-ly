# -*- coding: utf-8 -*-
"""
kiem_tra_tuong_tu.py — ĐO chất lượng "tạo câu tương tự" (core/rut_khuon.py) bằng AI THẬT.

    python kiem_tra_tuong_tu.py --uoc                      # chỉ ước số lượt gọi và số tiền, không gọi AI
    python kiem_tra_tuong_tu.py --cau TD01,XC02            # đo vài câu
    python kiem_tra_tuong_tu.py --duong claude --luong 6   # đo cả bộ, chỉ dùng khóa Claude (có tính tiền)
    python kiem_tra_tuong_tu.py --lai                      # chấm lại khuôn của lần đo trước, không gọi AI

Bộ câu: data/tuong_tu/do_40_cau.json (câu thật trong tài liệu, có câu của tác giả khác nên KHÔNG đưa lên kho công khai). Mỗi câu
có công thức chấm viết tay, chỉ dùng các con số IN TRÊN ĐỀ MỚI (n1, n2… theo thứ tự), không nhìn khuôn, bộ số hay đáp án của
app. Nhờ vậy biết được câu nào sai mà lọt qua cả hai lần kiểm. Câu không có công thức chấm thì in ra để xem tay.

Khuôn của lần đo ghi vào cơ sở dữ liệu riêng data/tuong_tu/do.db, không đụng tới kho khuôn của app. Chỉ đo, không sửa cấu hình.
"""
import argparse
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

from core import bieu_thuc as B, rut_khuon as R, tuong_tu as T

THU_MUC = os.path.join('data', 'tuong_tu')
BO = os.path.join(THU_MUC, 'do_40_cau.json')
GIA = {'claude-sonnet-5-6': (2, 10, .05), 'claude-haiku-5-5': (.1, .5, .1)}      # USD / triệu token (vào, ra), phần vào lấy từ bộ đệm tính bằng mấy phần giá vào; platform.claude.com 26/12/2026
LOAI = {'mcq': 'trac_nghiem_lua_chon', 'short': 'tra_loi_ngan', 'essay': 'tu_luan'}


# ── chấm bằng công thức viết tay ─────────────────────────────────────────────
def so_trong_de(s) -> list:
    """Các con số in trên đề, theo thứ tự; bỏ chỉ số (q_1) và số mũ của đơn vị (m/s^2)."""
    s = re.sub(r'_\s*(?:\{[^{}]*\}|\w)', ' ', T.nfc(s))
    s = re.sub(r'(\\(?:mathrm|text)\s*\{[^{}]*\}|[a-zA-Z]|(?<=\s)\$)\s*\^\s*\{?-?\d\}?', r'\1', s)
    return R._cac_gia_tri(s)


def tinh(bt, n, w=()) -> float:
    return float(B.tinh(bt, {**{f'n{i}': v for i, v in enumerate(n, 1)}, **dict(w)}))


def _gan(a, b, ss=.025) -> bool:
    return abs(a - b) <= ss * max(abs(a), abs(b))


def cham(c: dict, moi: dict):
    """Câu mới có đúng không, chỉ xét chữ in ra. → '' đúng · chuỗi lí do nếu sai · None nếu phải xem tay."""
    if not isinstance(c.get('gia_tri'), list):
        return None
    n = so_trong_de('\n'.join([moi['text'], *moi['sub_items']]))
    if len(n) != len(so_trong_de(c['de'])):
        return None
    de, w = T.nfc('\n'.join([moi['text'], *moi['sub_items']])), {}
    for ten, (rx, nghia) in (c.get('doc_chu') or {}).items():            # số ghi bằng chữ trong đề ("bậc hai", "sáu vân", "cùng dấu") → biến ten
        m = re.search(rx, de)
        if not m or m.group(1) not in nghia:
            return None
        w[ten] = nghia[m.group(1)]
    gt = [abs(tinh(x, n, w)) for x in c['gia_tri']]
    if re.search(r'\bmN\b', moi['dap_an']) and 'mN' not in c['de']:
        gt = [x * 1000 for x in gt]                                       # app ghi mN, công thức chấm tính ra N
    chu = [v[int(tinh(k, n, w))] for k, v in (c.get('chu') or {}).items()]

    def hop(s):
        so = [abs(x) for x in R._cac_gia_tri(re.sub(r'_\s*(?:\{[^{}]*\}|\w)', ' ', s))]
        return all(any(_gan(g, x) for x in so) for g in gt) and all(x.lower() in s.lower() for x in chu)
    ra = f'tính ra {", ".join(T.in_so(x, "t") for x in gt)} {" ".join(chu)}'.strip()
    if c['kieu'] == 'mcq':
        dung = [o[0] for o in moi['options'] if hop(o[2:])]
        return '' if dung == [moi['correct_answer']] else f'{ra}, hợp với {dung}, app chọn {moi["correct_answer"]}'
    return '' if hop(moi['dap_an']) else f'{ra}, app ghi "{moi["dap_an"]}"'


# ── đo ───────────────────────────────────────────────────────────────────────
def tai_lieu(c):
    from core.document_model import Document, Question, Section
    q = Question(id='q_' + c['ma'], text=c['de'], options=c['phuong_an'], ai_solution=c.get('loi_giai') or '')
    return Document(title='Đo tạo câu tương tự', sections=[Section(type=LOAI[c['kieu']], questions=[q])]), q.id


def mot_cau(c, tao_duong, lai=False) -> dict:
    t0, doc_id = time.time(), tai_lieu(c)
    ra = {'ma': c['ma'], 'bay': c.get('gia_tri') == 'bay', 'loi_ai': '', 'cau': [], 'kiem': {}}
    try:
        kq = {}
        for ev in R.rut(*doc_id, route=None if lai else tao_duong(), keys=_khong_goi if lai else ('', '', '')):
            if ev['type'] == 'done':
                kq = ev
        ra.update({a: kq.get(a) for a in ('trang_thai', 'loi', 'nhac', 'so_bo', 'luot', 'model', 'bam', 'dap_an_goc')})
        if kq.get('trang_thai') == 'dat':
            if not lai:
                ra['kiem'] = R.kiem_dot(kq['bam'], 0, route=tao_duong())['kiem']
            ra['cau'] = R.sinh_dot(kq['bam'], 0)['cau']
    except Exception as e:  # noqa: BLE001 — một câu hỏng không làm hỏng cả lần đo
        ra.update(trang_thai=ra.get('trang_thai') or 'hong', loi_ai=f'{type(e).__name__}: {str(e)[:300]}')
    ra['giay'] = round(time.time() - t0)
    return ra


def _khong_goi():
    raise RuntimeError('câu này chưa có khuôn ở lần đo trước')


def tien() -> tuple:
    from core.ai_solver import CLAUDE_DEM
    usd = 0.0
    for m, vao, dem, ra in CLAUDE_DEM:
        a, b, h = GIA.get(m, GIA['claude-sonnet-5-6'])
        usd += (vao * a + dem * a * h + ra * b) / 1e6
    return len(CLAUDE_DEM), usd


def in_cau(c, moi):
    print('      ' + ' / '.join([moi['text'], *moi['sub_items'], *moi['options']]).replace('\n', ' / ')[:700])
    print(f'      → {moi["correct_answer"]} · {moi["dap_an"]}')
    print('      ' + moi['ai_solution'].replace('\n', ' / ')[:700])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cau', default='', help='mã các câu cần đo, cách nhau dấu phẩy; bỏ trống = cả bộ')
    ap.add_argument('--duong', default='app', choices=('app', 'claude', 'gemini'))
    ap.add_argument('--luong', type=int, default=4)
    ap.add_argument('--lai', action='store_true')
    ap.add_argument('--uoc', action='store_true')
    ap.add_argument('--in', dest='in_ra', action='store_true', help='in cả câu mới')
    ap.add_argument('--db', default=os.path.join(THU_MUC, 'do.db'))
    a = ap.parse_args()
    bo = json.load(open(BO, encoding='utf-8'))
    if a.cau:
        bo = [c for c in bo if c['ma'] in a.cau.split(',')]
    if a.uoc:
        n = len(bo)
        vao = len(R._loi_dan()) / 2.1
        khuon = n * 1.25 * (vao * .2 + 1500 * 2 + 2000 * 10) / 1e6
        kiem = n * (2000 * .1 + 3000 * .5) / 1e6
        print(f'{n} câu: khoảng {round(n * 1.25)} lượt viết khuôn (kể cả hỏi lại) + {n} lượt giải lại; nếu đi hết bằng khóa Claude: chừng {khuon + kiem:.2f} USD')
        return
    from core import db
    from core.gemini_keys import joined
    st = db.get_settings()                                               # khóa đọc từ app, khuôn ghi ra chỗ khác
    db.DB_PATH = os.path.abspath(a.db)
    db.init_db()
    keys = (joined(st), st.get('claude_api_key', ''), st.get('niner_router_key', ''))
    if a.duong == 'claude':
        keys = ('', keys[1], '')
    elif a.duong == 'gemini':
        keys = (keys[0], '', '')

    def duong():
        return R._KhuonRoute('' if a.duong == 'claude' else st.get('model_exercise', ''), *keys, st.get('niner_router_url', ''))
    t0, kq = time.time(), {}
    with ThreadPoolExecutor(a.luong) as ex:
        for f in as_completed([ex.submit(mot_cau, c, duong, a.lai) for c in bo]):
            r = f.result()
            kq[r['ma']] = r
            print(f'  {r["ma"]}: {r["trang_thai"]} · {r["giay"]} giây {r["loi_ai"]}', flush=True)
    dem = dict(lan1=0, lan2=0, tu_bao=0, hong=0, cau=0, dung=0, sai=0, xem_tay=0, khop=0, lot=0, oan=0, khuon_sai=0)
    print(f'\n== {len(bo)} câu · {time.time() - t0:.0f} giây')
    for c in bo:
        r = kq[c['ma']]
        print(f'{c["ma"]} [{r["trang_thai"]}] lượt {r.get("luot")} · {r.get("so_bo")} bộ số · {r.get("model")}' + (' · BẪY' if r['bay'] else ''))
        for x in (r.get('loi') or []) + ([] if r['trang_thai'] == 'dat' else r.get('nhac') or []) + ([r['loi_ai']] if r['loi_ai'] else []):
            print('    - ' + str(x)[:400])
        if r['trang_thai'] == 'dat':
            dem['lan2' if r.get('luot') == 2 else 'lan1'] += 1
        elif r['trang_thai'] in ('loi', 'giu_nguyen'):
            dem['tu_bao'] += 1
        else:
            dem['hong'] += 1
        co_sai = r['bay'] and r['trang_thai'] == 'dat'
        for m in r['cau']:
            k = (r['kiem'].get(str(m['nguon_goc']['hat_giong'])) or m['kiem'] or {'kq': 'chua', 'chu': ''})
            s = cham(c, m)
            qua = k['kq'] in ('khop', 'nghi_van')
            dem['cau'] += 1
            dem['khop'] += qua
            dem['xem_tay' if s is None else 'sai' if s else 'dung'] += 1
            dem['lot'] += bool(s) and qua
            dem['oan'] += s == '' and k['kq'] == 'lech'
            co_sai |= bool(s)
            if s or s is None or not qua or k['kq'] == 'nghi_van' or a.in_ra:
                print(f'    câu {m["nguon_goc"]["hat_giong"]}: giải lại {k["kq"]} {k.get("chu") or ""} · chấm: {"xem tay" if s is None else s or "đúng"}')
                if s or s is None or a.in_ra:
                    in_cau(c, m)
        dem['khuon_sai'] += co_sai
    n, usd = tien()
    dat = dem['lan1'] + dem['lan2']
    print(f'\nKhuôn: đạt ngay {dem["lan1"]} · đạt sau khi hỏi lại {dem["lan2"]} · tự báo không làm được {dem["tu_bao"]} · hỏng đường gọi {dem["hong"]}'
          f'\n  → đúng hoặc tự báo: {dat - dem["khuon_sai"] + dem["tu_bao"]}/{len(bo)}; khuôn đạt mà có câu sai: {dem["khuon_sai"]}'
          f'\nCâu mới: {dem["cau"]} · chấm đúng {dem["dung"]} · sai {dem["sai"]} · phải xem tay {dem["xem_tay"]}'
          f'\n  giải lại khớp {dem["khop"]} · SAI MÀ LỌT {dem["lot"]} · đúng mà bị báo lệch {dem["oan"]}'
          f'\nKhóa Claude: {n} lượt, {usd:.3f} USD')
    json.dump(kq, open(os.path.join(THU_MUC, 'do_ket_qua.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
