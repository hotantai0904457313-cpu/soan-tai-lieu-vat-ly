# -*- coding: utf-8 -*-
"""
kiem_tra_hinh_tuong_tu.py — ĐO "tạo câu tương tự" với câu CÓ HÌNH, CÓ BẢNG bằng AI THẬT (GĐ 3).

    python kiem_tra_hinh_tuong_tu.py --uoc                       # ước số lượt và số tiền, không gọi AI
    python kiem_tra_hinh_tuong_tu.py --duong claude --tran 3     # đo cả bộ bằng khóa Claude, tới 3 USD thì dừng
    python kiem_tra_hinh_tuong_tu.py --cau H01,H05
    python kiem_tra_hinh_tuong_tu.py --lai                       # chấm lại khuôn của lần đo trước, không gọi AI viết khuôn

Bộ câu ở data/tuong_tu/do_hinh/bo.json + anh/ (câu trong tài liệu của Thầy, có câu của tác giả khác: KHÔNG đưa lên kho công khai).
Khuôn ghi vào cơ sở dữ liệu riêng do_hinh/do.db, hình mới ghi vào do_hinh/images/. Chỉ đo, không sửa cấu hình.

Ra: do_hinh/ket_qua.json (đủ để xem lại) và do_hinh/giai_mu/ — mỗi câu mới một file chữ + hình MỚI, KHÔNG có đáp án, để
hai người giải độc lập làm lại; đáp án nằm riêng ở do_hinh/dap_an.json.
"""
import argparse
import json
import os
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import kiem_tra_tuong_tu  # noqa: F401  (đặt thư mục làm việc, bảng mã)
import config

D = os.path.abspath(os.path.join('data', 'tuong_tu', 'do_hinh'))
THAT = config.DB_PATH
config.UPLOAD_DIR = D
from core import de_tuong_tu as DT, rut_khuon as R  # noqa: E402


def tai_lieu(c):
    from core.document_model import Document, Image, Question, Section
    anh = [Image(id=f, filename=f) for f in c.get('hinh') or []]
    if c.get('cau'):
        qs = [Question(id=f'{c["ma"]}_{i}', number=i, group_id='g', text=x['de'], correct_answer=x['dap_an'], options=x.get('phuong_an') or []) for i, x in enumerate(c['cau'], 1)]
        qs[0].shared_context, qs[0].shared_images = 'Dùng thông tin sau cho Câu 1 và Câu 2: ' + c['de'], anh
    else:
        qs = [Question(id=c['ma'] + '_1', number=1, text=c['de'], options=c.get('phuong_an') or [], sub_items=c.get('y') or [], correct_answer=c['dap_an'], images=anh)]
    return Document(title='Đo câu có hình', sections=[Section(type=c['loai'], questions=qs)]), qs[0].id


def mot(c, duong, lai, tran) -> dict:
    ra, t0 = {'ma': c['ma'], 'loi_ai': '', 'cau': [], 'kiem': {}}, time.time()
    if not lai and R.tien_claude()[1] >= tran:
        return {**ra, 'trang_thai': 'chua', 'loi_ai': 'chạm trần tiền, chưa đo'}
    try:
        *_, kq = R.rut(*tai_lieu(c), route=duong())
        ra.update({a: kq.get(a) for a in ('trang_thai', 'loi', 'nhac', 'so_bo', 'luot', 'luot_soi', 'model', 'bam')})
        if kq['trang_thai'] == 'dat':
            ra['kiem'] = R.kiem_dot(kq['bam'], 0, route=duong())['kiem']
            ra['cau'] = R.sinh_dot(kq['bam'], 0)['cau']
    except Exception as e:  # noqa: BLE001 — một câu hỏng không làm hỏng cả lần đo
        ra.update(trang_thai=ra.get('trang_thai') or 'hong', loi_ai=f'{type(e).__name__}: {str(e)[:300]}')
    return {**ra, 'giay': round(time.time() - t0)}


def ghi_giai_mu(kq):
    """Mỗi câu mới một thư mục con chữ + hình, không đáp án; đáp án app ghi ra file khác."""
    mu, da = os.path.join(D, 'giai_mu'), {}
    shutil.rmtree(mu, ignore_errors=True)
    os.makedirs(mu)
    for r in kq:
        for n, c in enumerate(r['cau'], 1):
            ten = f'{r["ma"]}-{n}'
            con = c.get('nhom') or [c]
            chu = [c['chung']] if c.get('nhom') else []
            for i, x in enumerate(con, 1):
                chu.append((f'({i}) ' if len(con) > 1 else '') + '\n'.join([x['text'], *x['options'], *x['sub_items']]))
            open(os.path.join(mu, ten + '.txt'), 'w', encoding='utf-8').write('\n'.join(chu))
            for j, h in enumerate([*(c.get('images') or []), *(h for x in con if x is not c for h in x.get('images') or [])], 1):
                shutil.copy(os.path.join(D, 'images', h['filename']), os.path.join(mu, f'{ten}_hinh{j}.png'))
            da[ten] = {'dap_an': [x['correct_answer'] or x['dap_an'] for x in con], 'giai_lai': (r['kiem'].get(str(c['nguon_goc']['hat_giong'])) or c.get('kiem') or {}).get('kq')}
    json.dump(da, open(os.path.join(D, 'dap_an.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cau', default='')
    ap.add_argument('--duong', default='app', choices=('app', 'claude'))
    ap.add_argument('--luong', type=int, default=4)
    ap.add_argument('--tran', type=float, default=3.0, help='USD khóa Claude, chạm trần thì không mở câu mới')
    ap.add_argument('--lai', action='store_true')
    ap.add_argument('--uoc', action='store_true')
    a = ap.parse_args()
    bo = [c for c in json.load(open(os.path.join(D, 'bo.json'), encoding='utf-8')) if not a.cau or c['ma'] in a.cau.split(',')]
    os.makedirs(os.path.join(D, 'images'), exist_ok=True)
    for f in os.listdir(os.path.join(D, 'anh')):
        shutil.copy(os.path.join(D, 'anh', f), os.path.join(D, 'images', f))
    if a.uoc:
        lam = [c for c in bo if R.xet(*tai_lieu(c))[0]]
        usd = sum(DT.UOC_USD[c['loai'] == 'dung_sai' or bool(c.get('cau'))] + (DT.UOC_HINH if c.get('hinh') else 0) for c in lam)
        print(f'{len(bo)} mục, {len(bo) - len(lam)} mục bị từ chối trước khi hỏi AI; còn lại chừng {round(len(lam) * 3.2)} lượt gọi, {usd:.2f} USD nếu đi hết bằng khóa Claude')
        return
    from core import db
    from core.gemini_keys import joined
    db.DB_PATH = THAT
    st = db.get_settings()                                               # khóa đọc từ app, khuôn ghi ra chỗ khác
    db.DB_PATH = os.path.join(D, 'do.db')
    db.init_db()
    keys = (joined(st), st.get('claude_api_key', ''), st.get('niner_router_key', '')) if a.duong == 'app' else ('', st.get('claude_api_key', ''), '')

    def duong():
        return R._KhuonRoute('' if a.duong == 'claude' else st.get('model_exercise', ''), *keys, st.get('niner_router_url', ''))
    t0, kq = time.time(), {}
    with ThreadPoolExecutor(a.luong) as ex:
        for f in as_completed([ex.submit(mot, c, duong, a.lai, a.tran) for c in bo]):
            r = f.result()
            kq[r['ma']] = r
            print(f'  {r["ma"]}: {r["trang_thai"]} · {r.get("giay")} giây {r["loi_ai"]}', flush=True)
    ds = [kq[c['ma']] for c in bo]
    cu = os.path.join(D, 'ket_qua.json')
    tat = {**(json.load(open(cu, encoding='utf-8')) if a.cau and os.path.exists(cu) else {}), **kq}
    json.dump(tat, open(cu, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ghi_giai_mu(list(tat.values()))
    print(f'\n== {len(bo)} mục · {time.time() - t0:.0f} giây')
    for c, r in zip(bo, ds):
        k = [x.get('kq') for x in r['kiem'].values()]
        print(f'{c["ma"]} [{r["trang_thai"]}] {c["ghi"]} · khuôn {r.get("luot")} + soi {r.get("luot_soi")} lượt · {r.get("so_bo")} bộ số · giải lại: {", ".join(map(str, k))}')
        for x in (r.get('loi') or []) + (r.get('nhac') or []) + ([r['loi_ai']] if r['loi_ai'] else []):
            print('    - ' + str(x)[:500])
    n, usd = R.tien_claude()
    print(f'\nĐạt {sum(r["trang_thai"] == "dat" for r in ds)} · giữ câu gốc {sum(r["trang_thai"] in ("giu_nguyen", "loi") for r in ds)} · hỏng {sum(r["trang_thai"] in ("hong", "chua") for r in ds)}'
          f' · câu mới {sum(len(r["cau"]) for r in ds)}\nKhóa Claude: {n} lượt, {usd:.3f} USD')


if __name__ == '__main__':
    main()
