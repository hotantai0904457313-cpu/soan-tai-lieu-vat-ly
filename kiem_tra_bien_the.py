# -*- coding: utf-8 -*-
"""
kiem_tra_bien_the.py — ĐO câu lí thuyết (core/dinh_tinh.py) và đổi bối cảnh (core/boi_canh.py) bằng AI THẬT.

    python kiem_tra_bien_the.py --uoc                               # chỉ ước tiền, không gọi AI
    python kiem_tra_bien_the.py --duong claude --cau LT01,LT05      # vài câu
    python kiem_tra_bien_the.py --duong claude --boi-canh data/tuong_tu/do.db --so 15     # đổi bối cảnh cho các khuôn số đã có

Bộ câu lí thuyết: test_data/tuong_tu/do_ly_thuyet.json (tự viết; LT16 ghi sai đáp án có chủ ý). Khuôn đổi số lấy từ một kho đã đo. Kết quả ghi vào kho riêng
(--db) và file --ra: câu mới KHÔNG kèm đáp án để người khác giải mù, đáp án nằm ở file "… dap an". Chỉ đo, không sửa cấu hình, không đụng kho khuôn của app.
"""
import argparse
import json
import os
import sqlite3
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)

from core import boi_canh as BC, db, de_tuong_tu as DT, rut_khuon as R
from core.document_model import Document, Question, Section

BO = os.path.join('test_data', 'tuong_tu', 'do_ly_thuyet.json')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--cau', default='')
    p.add_argument('--duong', choices=['app', 'claude'], default='app')
    p.add_argument('--luong', type=int, default=6)
    p.add_argument('--boi-canh', default='', help='kho khuôn số để đổi bối cảnh')
    p.add_argument('--so', type=int, default=15)
    p.add_argument('--db', default=os.path.join('data', 'tuong_tu', 'do_gd4.db'))
    p.add_argument('--db-app', default=db.DB_PATH, help='cơ sở dữ liệu của app, chỉ đọc khóa')
    p.add_argument('--ra', default=os.path.join('data', 'tuong_tu', 'do_gd4'))
    p.add_argument('--uoc', action='store_true')
    a = p.parse_args()
    chon = [x for x in a.cau.split(',') if x]
    if a.boi_canh:
        cn = sqlite3.connect(f'file:{os.path.abspath(a.boi_canh)}?mode=ro', uri=True)
        cn.row_factory = sqlite3.Row
        kho = [dict(r) for r in cn.execute("SELECT * FROM khuon WHERE trang_thai='dat' ORDER BY rowid")]
        viec = [(r['bam'][:6], r) for r in kho if (not chon or r['bam'][:6] in chon) and not BC.khong_doi_duoc(json.loads(r['khuon']))]
        viec = viec[::max(1, len(viec) // a.so)][:a.so]
    else:
        viec = [(x['ma'], x) for x in json.load(open(BO, encoding='utf-8')) if not chon or x['ma'] in chon]
    usd = len(viec) * ((DT.UOC_BC if a.boi_canh else DT.UOC_LT) + DT.UOC_KIEM)
    print(f'{len(viec)} câu, chừng {len(viec) * 2 + len(viec) // 2} lượt AI, chừng {usd:.2f} USD nếu dùng khóa Claude')
    if a.uoc:
        return
    db.DB_PATH = os.path.abspath(a.db_app)
    st = db.get_settings()
    db.DB_PATH = os.path.abspath(a.db)
    os.makedirs(os.path.dirname(db.DB_PATH), exist_ok=True)
    db.init_db()
    from core import gemini_keys
    from core.ai_solver import CLAUDE_DEM
    gem = '' if a.duong == 'claude' else gemini_keys.joined(st)

    def duong():
        return R._KhuonRoute(st.get('model_exercise') or '', gem, st.get('claude_api_key') or '', '' if a.duong == 'claude' else st.get('niner_api_key') or '', st.get('niner_url') or '')

    def lam(ma, x):
        t = time.time()
        try:
            if a.boi_canh:
                db.save_khuon(x['bam'], json.loads(x['cau_goc']), json.loads(x['khuon']), 'dat', json.loads(x['ket_qua']), x['model'])
                kq = list(BC.doi(x['bam'], duong))[-1]
                bam, tt, li = kq['bam'], 'dat' if kq['bam'] else 'giu', kq['vi']
            else:
                q = Question(id='q1', number=1, text=x['de'], options=x.get('options') or [], sub_items=x.get('sub_items') or [], correct_answer=x['dap_an'])
                doc = Document(title='Đo', grade=x['lop'], sections=[Section(type=x['loai'], label='', questions=[q])])
                kq = list(R.rut(doc, 'q1', route=duong(), ly_thuyet=True))[-1]
                bam, tt, li = kq['bam'], kq['trang_thai'], '; '.join(kq['loi'] + kq['nhac'])
            cau, kiem = [], {}
            if tt == 'dat':
                for d in range(1 if a.boi_canh else 3):
                    dot = R.sinh_dot(bam, d, 'tron')
                    if dot['cau']:
                        kiem.update(R.kiem_dot(bam, d, route=duong(), mau_ds='tron')['kiem'])
                        cau += dot['cau']
                    if dot['het']:
                        break
            return ma, {'tt': tt, 'li': li, 'giay': round(time.time() - t), 'luot': kq.get('luot'), 'bam': bam, 'cau': cau, 'kiem': kiem}
        except Exception as e:  # noqa: BLE001 — một câu hỏng không làm dừng cả lần đo
            return ma, {'tt': 'hong', 'li': f'{type(e).__name__}: {e}', 'giay': round(time.time() - t), 'cau': [], 'kiem': {}, 'luot': None}

    ket, dem0 = {}, len(CLAUDE_DEM)
    with ThreadPoolExecutor(a.luong) as ex:
        for f in as_completed([ex.submit(lam, *v) for v in viec]):
            ma, k = f.result()
            ket[ma] = k
            kq = [x['kq'] for x in k['kiem'].values()]
            print(f'{ma}: {k["tt"]} · {k["giay"]} s · {k["luot"]} lượt soạn · {len(k["cau"])} câu mới, khớp {kq.count("khop")}, xem thêm {kq.count("nghi_van")}, lệch {kq.count("lech")}' + (f' · {k["li"][:300]}' if k['li'] else ''))
            for h, x in k['kiem'].items():
                if x['kq'] != 'khop':
                    print(f'    {h}: {x["kq"]} — {x["chu"][:300]}')
    luot, tien = R.tien_claude(dem0)
    print(f'Đã dùng {luot} lượt khóa Claude, {tien:.3f} USD')
    de, da = [], []
    for ma in sorted(ket):
        for n, c in enumerate(ket[ma]['cau'], 1):
            ten = f'{ma}.{n}'
            de.append('\n'.join([f'[{ten}]' + (f' (bối cảnh: {c["boi_canh"]})' if c.get('boi_canh') else ''), c['text'], *c['options'], *c['sub_items'], '']))
            da.append(f'{ten}\t{c["correct_answer"] or c["dap_an"]}\t{c["ai_solution"]!r}')
    for duoi, ds in ((' de.txt', de), (' dap an.txt', da)):
        with open(a.ra + duoi, 'a', encoding='utf-8') as f:
            f.write('\n'.join(ds) + '\n')


if __name__ == '__main__':
    main()
