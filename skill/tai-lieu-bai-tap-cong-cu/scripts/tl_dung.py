# -*- coding: utf-8 -*-
"""tai-lieu.json → 3 file Word (bản gốc 2-trong-1, Bản HS, Bản GV), rồi tự soát.

    python tl_dung.py tai-lieu.json --kiem              chỉ kiểm JSON + in bảng xem trước, không ghi file
    python tl_dung.py tai-lieu.json -o "<thư mục>"      dựng 3 file + soát
Tuỳ chọn:
    --muc-do duyet|ca_ai|khong   duyet (mặc định): chỉ in mức Thầy đã duyệt · ca_ai: in cả mức đề xuất
    --danh-so giu|theo_phan|lien_tuc   (mặc định giu: đúng số câu ghi trong JSON)
    --so-dong mcq=0,tf=3,short=2,essay=5,vi_du=3
    --khong-logo · --khong-bang-dap-an · --hinh "<thư mục hình>" · --bo-may app|goi

Định dạng JSON: xem SKILL.md của tai-lieu-bai-tap. Nhận cả JSON tài liệu của app (GET /api/documents/<id>). Script chỉ đổi JSON thành Document của app; mọi quy
tắc trình bày, công thức, đáp án nằm trong bộ máy (tai_lieu/ + core/).
Mã thoát: 0 = sạch · 1 = có lỗi phải sửa · 2 = sai cách gọi.
"""
import argparse
import json
import os
import re
import sys

import tl_nap

MUC = {'NB': 'B', 'TH': 'H', 'VD': 'VD', 'VDC': 'VDC', 'B': 'B', 'H': 'H'}
KHOA_TL = {'tieu_de', 'khoi', 'so_dong', 'muc_do_da_duyet', 'phan', 'ghi_chu'}
KHOA_PHAN = {'loai', 'nhan', 'loi_dan', 'cau', 'hinh', 'ghi_chu'}
KHOA_CAU = {'so', 'vi_du', 'de', 'phuong_an', 'y', 'dap_an', 'loi_giai', 'muc_do', 'so_dong', 'hinh',
            'hinh_giai', 'hinh_phuong_an', 'du_lieu_chung', 'hinh_chung', 'nhom', 'nguon', 'ghi_chu', 'kiem'}
LOAI_PHAN = {'ly_thuyet': 'ly_thuyet', 'bai_tap': 'bai_tap', 'trac_nghiem': 'trac_nghiem_lua_chon',
             'dung_sai': 'dung_sai', 'tra_loi_ngan': 'tra_loi_ngan', 'tu_luan': 'tu_luan', 'khac': 'khac'}
_CTRL = {'\x0c': r'\f', '\x08': r'\b', '\x07': r'\a', '\x0b': r'\v', '\t': r'\t'}


def _danh_sach(v) -> list:
    return [] if v is None else list(v) if isinstance(v, (list, tuple)) else [v]


def _co(duong) -> dict:
    """Rộng × cao (điểm ảnh) — bộ dàn trang cần để giữ hình trong khung; thiếu thì hình nào cũng rộng 8 cm."""
    from PIL import Image as Anh
    try:
        with Anh.open(duong) as im:
            return {'width': im.width, 'height': im.height}
    except Exception:
        return {}


def _hinh(v, thu_muc, noi, loi) -> list:
    from core.document_model import Image
    ra = []
    for ten in _danh_sach(v):
        ten = str(ten)
        if os.path.isabs(ten) or '..' in ten.replace('\\', '/').split('/'):
            loi.append(f'{noi}: hình "{ten}" phải là tên file nằm trong thư mục hình')
        elif not os.path.isfile(os.path.join(thu_muc, ten)):
            loi.append(f'{noi}: không thấy file hình "{ten}" trong {thu_muc}')
        else:
            ra.append(Image(filename=ten, **_co(os.path.join(thu_muc, ten))))
    return ra


def _soi_chu(x, noi, loi):
    """LaTeX gõ một dấu \\ trong JSON thành ký tự điều khiển (\\frac → \\f + rac) — bắt ngay tại nguồn."""
    if isinstance(x, str):
        for c, viet in _CTRL.items():
            if c in x and not (c == '\t' and re.search(r'\t(?!ext|imes|an|heta|au|o\b)', x)):
                i = x.index(c)
                loi.append(f'{noi}: có ký tự điều khiển gần "…{x[max(0, i - 15):i]}{viet}{x[i + 1:i + 12]}…" — '
                           r'trong JSON phải viết hai dấu gạch chéo (\\frac, \\text)')
                break
        if x.count('$') % 2:
            loi.append(f'{noi}: số dấu $ lẻ')
    elif isinstance(x, dict):
        for k, v in x.items():
            _soi_chu(v, f'{noi}.{k}', loi)
    elif isinstance(x, list):
        for i, v in enumerate(x, 1):
            _soi_chu(v, f'{noi}[{i}]', loi)


def _chu(v, noi, loi) -> str:
    if v is None:
        return ''
    if isinstance(v, list):
        return '\n'.join(str(s) for s in v)
    if not isinstance(v, (str, int, float)):
        loi.append(f'{noi}: phải là chữ')
        return ''
    return str(v)


def json_thanh_tai_lieu(j: dict, thu_muc_hinh: str):
    """→ (Document, lỗi[], cảnh báo[]). Lỗi = phải sửa JSON trước khi dựng."""
    from core.document_model import Document, Section, Question, clean_answer_lines_default
    loi, cb = [], []
    if not isinstance(j, dict) or not isinstance(j.get('phan'), list) or not j['phan']:
        return None, ['JSON phải là một đối tượng có "phan": [ … ]'], []
    la = set(j) - KHOA_TL
    if la:
        cb.append('khoá lạ ở tài liệu (bị bỏ qua): ' + ', '.join(sorted(la)))
    _soi_chu(j, 'tài liệu', loi)
    khoi = j.get('khoi')
    if khoi not in (10, 11, 12, None):
        loi.append(f'"khoi" phải là 10, 11 hoặc 12 (đang là {khoi!r})')
    duyet = j.get('muc_do_da_duyet') is True
    secs, cho_muc, seen = [], [], set()
    for i, ph in enumerate(j['phan'], 1):
        noi_p = f'phần {i}'
        if not isinstance(ph, dict):
            loi.append(f'{noi_p}: phải là một đối tượng')
            continue
        la = set(ph) - KHOA_PHAN
        if la:
            cb.append(f'{noi_p}: khoá lạ (bị bỏ qua): ' + ', '.join(sorted(la)))
        loai = ph.get('loai', 'bai_tap')
        if loai not in LOAI_PHAN:
            loi.append(f'{noi_p}: "loai" lạ {loai!r} (nhận: {", ".join(LOAI_PHAN)})')
            loai = 'khac'
        sec = Section(type=LOAI_PHAN[loai], label=_chu(ph.get('nhan'), noi_p, loi),
                      intro=_chu(ph.get('loi_dan'), noi_p, loi), is_theory=(loai == 'ly_thuyet'))
        sec.images = _hinh(ph.get('hinh'), thu_muc_hinh, noi_p, loi)
        dem = {'cau': 0, 'vi_du': 0}
        for k, c in enumerate(_danh_sach(ph.get('cau')), 1):
            noi = f'{noi_p}, câu thứ {k}'
            if not isinstance(c, dict):
                loi.append(f'{noi}: phải là một đối tượng')
                continue
            la = set(c) - KHOA_CAU
            if la:
                cb.append(f'{noi}: khoá lạ (bị bỏ qua): ' + ', '.join(sorted(la)))
            vd = bool(c.get('vi_du'))
            dem['vi_du' if vd else 'cau'] += 1
            pa, y = [str(x) for x in _danh_sach(c.get('phuong_an'))], [str(x) for x in _danh_sach(c.get('y'))]
            if pa and y:
                loi.append(f'{noi}: chỉ dùng một trong hai "phuong_an" (A–D) hoặc "y" (a–d)')
            pa = [x if re.match(r'^\s*[A-D]\s*[.)]', x) else f'{"ABCD"[n]}. {x}' for n, x in enumerate(pa[:4])]
            y = [x if re.match(r'^\s*[a-d]\s*[.)]', x) else f'{"abcd"[n]}) {x}' for n, x in enumerate(y[:4])]
            q = Question(number=c.get('so') or 0, text=_chu(c.get('de'), noi, loi).strip(), options=pa,
                         sub_items=y, correct_answer=_chu(c.get('dap_an'), noi, loi).strip(),
                         ai_solution=_chu(c.get('loi_giai'), noi, loi).strip(), kind='vi_du' if vd else '')
            q.id = f'p{i}c{k}'
            q.answer_lines = c.get('so_dong')
            q.images = _hinh(c.get('hinh'), thu_muc_hinh, noi, loi)
            if c.get('hinh_phuong_an'):
                q.option_images = [_hinh(x, thu_muc_hinh, noi, loi) for x in c['hinh_phuong_an']]
            for h in _danh_sach(c.get('hinh_giai')):        # tên file, hoặc mô tả hình vectơ để máy tự tính và vẽ
                if isinstance(h, dict):
                    from core import hinh_giai as HG
                    im, ly_do = HG.ve_mo_ta(h, HG.de_day_du(q), q.ai_solution, thu_muc_hinh)
                    if im:
                        q.solution_images.append(im)
                    else:
                        loi.append(f'{noi}: chưa vẽ được hình lời giải — {ly_do}')
                else:
                    q.solution_images += _hinh(h, thu_muc_hinh, noi, loi)
            q.group_id = str(c.get('nhom') or '')
            q.shared_context = _chu(c.get('du_lieu_chung'), noi, loi)
            q.shared_images = _hinh(c.get('hinh_chung'), thu_muc_hinh, noi, loi)
            if (q.shared_context or q.shared_images) and not q.group_id:
                loi.append(f'{noi}: có "du_lieu_chung" / "hinh_chung" thì phải có "nhom" (mọi câu cùng nhóm ghi giống nhau)')
            if not q.text and not q.images and not q.shared_context:
                loi.append(f'{noi}: chưa có đề')
            khoa = re.sub(r'\W+', '', q.text + '|'.join(pa + y)).lower()
            if khoa and khoa in seen:
                cb.append(f'{noi}: trùng nguyên văn với một câu phía trên')
            seen.add(khoa)
            sec.questions.append(q)
            if c.get('muc_do'):
                cho_muc.append((sec, q, dem['vi_du' if vd else 'cau'], k, c['muc_do'], noi))
        if not sec.questions and not sec.intro.strip() and not sec.images:
            cb.append(f'{noi_p}: phần trống')
        secs.append(sec)
    doc = Document(title=_chu(j.get('tieu_de'), 'tiêu đề', loi) or 'Tài liệu mới', grade=khoi,
                   doc_type='phieu_bai_tap', sections=secs,
                   answer_lines_default=clean_answer_lines_default(j.get('so_dong')))
    _ghi_muc_do(cho_muc, duyet, loi, cb)
    return doc, loi, cb


def _ghi_muc_do(cho_muc, duyet, loi, cb):
    """Mức độ trong JSON → đúng hai ô của app: đã duyệt (levels) / mới đề xuất (level_ai)."""
    from core.muc_do import RULESET_VERSION
    from tai_lieu import _app
    for sec, q, _n, vi_tri, md, noi in cho_muc:
        kind = _app.kind_for_level(sec, q)
        if not kind:
            cb.append(f'{noi}: đoạn lý thuyết, không phải câu hỏi nên không in mức độ')
            continue
        lv = _app.plan_question(sec, q, kind, vi_tri)['lv']
        if not isinstance(md, dict):
            md = {i: md for i in lv['ids']} if lv['ids'] == ['chung'] else {'?': md}
        md = {k: MUC.get(str(v).strip().upper()) for k, v in md.items()}
        if set(md) - set(lv['ids']):
            loi.append(f'{noi}: "muc_do" phải ghi theo ' +
                       ('từng ý, vd {"a": "NB", "b": "TH", "c": "VD", "d": "VD"}' if 'a' in lv['ids'] else 'cả câu, vd "TH"'))
            continue
        if None in md.values():
            loi.append(f'{noi}: "muc_do" chỉ nhận NB, TH, VD, VDC')
            continue
        if duyet:
            q.levels = {i: {'level': m, 'hash': lv['hash']} for i, m in md.items()}
        else:
            q.level_ai = {'ruleset': RULESET_VERSION, 'hash': lv['hash'], 'model': 'claude-skill', 'status': 'proposed',
                          'items': [{'item': i, 'level': m, 'status': 'proposed'} for i, m in md.items()]}


def soat_noi_dung(doc, xt: dict) -> tuple:
    """Kiểm những gì tài liệu Claude soạn hay thiếu: đáp án, lời giải, đáp án ≠ lời giải. → (lỗi, cảnh báo)."""
    from tai_lieu import _app, lap_khoi
    loi, cb = [], []
    for c, x in zip(lap_khoi(doc, muc_do='ca_ai')['cau'], xt['cau']):
        ten = f'{x["phan"]}, {c.nhan}' if x['phan'] and x['phan'] != 'Phần 0' else c.nhan
        if not c.loi_giai:
            cb.append(f'{ten}: chưa có lời giải')
        if c.vi_du or c.kind == 'essay':
            continue
        if not c.co_dap_an or '?' in c.ma_dap_an():
            loi.append(f'{ten}: chưa có đáp án đầy đủ ({c.ma_dap_an() or "trống"})')
        if c.kind == 'mcq' and len(c.muc) != 4:
            loi.append(f'{ten}: có {len(c.muc)} phương án (cần 4)')
        if c.kind == 'tf' and len(c.muc) != 4:
            loi.append(f'{ten}: có {len(c.muc)} ý (cần 4)')
        it = _app.plan_question(next(s for s in doc.sections if c.q in s.questions), c.q, c.kind, 1)
        for n in it['notes']:
            if 'đang dùng' in n or 'Thầy ghi' in n:
                loi.append(f'{ten}: đáp án khác lời giải — ' + n.replace('Thầy chọn', '"dap_an" ghi')
                           .replace('Thầy ghi', '"dap_an" ghi').replace('lời giải AI', 'lời giải'))
            elif 'dài hơn 4' in n or 'không phải số' in n:
                cb.append(f'{ten}: {n}')
    return loi, cb


def in_xem_truoc(xt: dict):
    ten = {'mcq': 'TN', 'tf': 'Đ-S', 'short': 'TLN', 'essay': 'TL'}
    phan = None
    for c in xt['cau']:
        if c['phan'] != phan:
            phan = c['phan']
            print(f'  — {"Lý thuyết" if phan == "Phần 0" else phan or "(không tên)"}')
        md, lv = dict(c['muc_do']), c['lv'] or {}
        if lv.get('ai_fresh'):                      # mức mới đề xuất, Thầy chưa duyệt → kèm dấu ?
            for i in lv['ai']['items']:
                if i.get('level') and i['item'] not in (lv.get('approved') or {}):
                    md[i['item']] = {'B': 'NB', 'H': 'TH'}.get(i['level'], i['level']) + '?'
        md = md.get('chung') or ' '.join(f'{k}:{v}' for k, v in sorted(md.items())) or '—'
        print(f'    {c["nhan"]:<10} {ten[c["kind"]]:<4} {c["so_dong"]:>2} dòng · đáp án {c["dap_an"] or "—":<6} · '
              f'mức {md} · {"có" if c["co_loi_giai"] else "CHƯA CÓ"} lời giải')
    d = xt['muc_do']['dem']
    print(f'  Tổng: {xt["so_cau"]} câu + {xt["so_vi_du"]} ví dụ · {xt["dong_cham"]} dòng kẻ · mức đã duyệt '
          f'{xt["muc_do"]["da_duyet"]}/{xt["muc_do"]["so_y"]} ý (NB {d["NB"]} · TH {d["TH"]} · VD {d["VD"]} · VDC {d["VDC"]})'
          + (f' · {xt["muc_do"]["ai_cho_duyet"]} ý mới là đề xuất, chờ Thầy duyệt' if xt['muc_do']['ai_cho_duyet'] else ''))


def _so_dong(s: str) -> dict:
    ra = {}
    for x in filter(None, (s or '').split(',')):
        k, _, v = x.partition('=')
        if k.strip() not in ('mcq', 'tf', 'short', 'essay', 'vi_du') or not v.strip().isdigit():
            raise SystemExit(f'--so-dong sai: "{x}" (vd: mcq=0,tf=3,short=2,essay=5,vi_du=3)')
        ra[k.strip()] = int(v)
    return ra


def main(argv=None) -> int:
    tl_nap.utf8()
    ap = argparse.ArgumentParser(description='Dựng tài liệu bài tập từ JSON', add_help=True)
    ap.add_argument('json')
    ap.add_argument('-o', '--ra', default=None)
    ap.add_argument('--kiem', action='store_true')
    ap.add_argument('--muc-do', default='duyet', choices=('duyet', 'ca_ai', 'khong'))
    ap.add_argument('--danh-so', default=None, choices=('giu', 'theo_phan', 'lien_tuc'))
    ap.add_argument('--so-dong', default='')
    ap.add_argument('--hinh', default=None)
    ap.add_argument('--khong-logo', action='store_true')
    ap.add_argument('--khong-bang-dap-an', action='store_true')
    ap.add_argument('--bo-may', default=None, choices=('app', 'goi'))
    a = ap.parse_args(argv)
    duong = os.path.abspath(a.json)
    try:
        with open(duong, encoding='utf-8-sig') as f:
            j = json.load(f)
    except OSError as e:
        print(f'Không mở được {duong}: {e}')
        return 2
    except json.JSONDecodeError as e:
        print(f'JSON hỏng ở dòng {e.lineno}, cột {e.colno}: {e.msg}\n'
              r'  (hay gặp: LaTeX viết một dấu gạch chéo — trong JSON phải là \\frac, \\omega)')
        return 1
    so_dong = _so_dong(a.so_dong)
    tt = tl_nap.nap(a.bo_may)
    print(tl_nap.dong_bo_may(tt))
    for g in tt['ghi_chu']:
        print('  ! ' + g)
    cua_app = isinstance(j, dict) and isinstance(j.get('sections'), list)     # tài liệu lấy từ app
    thu_muc_hinh = os.path.abspath(a.hinh) if a.hinh else os.path.join(os.path.dirname(duong), 'hinh')
    if a.hinh or not cua_app:                   # tài liệu của app: giữ kho hình của app
        tl_nap.dat_thu_muc_hinh(thu_muc_hinh)

    from tai_lieu import dung_bo_ba, soat_bo_ba, xem_truoc
    if cua_app:
        from core.document_model import Document
        doc, loi, cb = Document.from_dict(j), [], []
    else:
        doc, loi, cb = json_thanh_tai_lieu(j, thu_muc_hinh)
    if doc is not None:
        xt = xem_truoc(doc, so_dong=so_dong, danh_so=a.danh_so, muc_do=a.muc_do)
        print('XEM TRƯỚC')
        in_xem_truoc(xt)
        l2, c2 = soat_noi_dung(doc, xt)
        loi, cb = loi + l2, cb + c2
    for x in cb:
        print('  [CẢNH BÁO] ' + x)
    for x in loi:
        print('  [LỖI] ' + x)
    if loi:
        print(f'→ {len(loi)} lỗi: sửa JSON rồi chạy lại. Chưa ghi file nào.')
        return 1
    if a.kiem:
        print('→ JSON hợp lệ (chưa ghi file nào).')
        return 0

    bc = dung_bo_ba(doc, os.path.abspath(a.ra) if a.ra else os.path.dirname(duong), so_dong=so_dong,
                    danh_so=a.danh_so, muc_do=a.muc_do, logo_chim=not a.khong_logo,
                    bang_dap_an=not a.khong_bang_dap_an)
    print('ĐÃ DỰNG')
    for k, t in (('goc', 'Bản gốc'), ('hs', 'Bản HS '), ('gv', 'Bản GV ')):
        print(f'  {t}: {bc[k]}')
    for g in bc['ghi_chu']:
        print('  [CẢNH BÁO] ' + g)
    if bc['hinh_can'] != bc['hinh_co']:
        print(f'  [LỖI] chỉ chèn được {bc["hinh_co"]}/{bc["hinh_can"]} hình')
    vp = soat_bo_ba(bc['goc'], bc['hs'], bc['gv'], bc['chi_tiet'])
    print('BỘ SOÁT: ' + ('SẠCH' if not vp else f'{len(vp)} chỗ sai\n  ' + '\n  '.join(vp)))
    return 1 if vp or bc['hinh_can'] != bc['hinh_co'] else 0


if __name__ == '__main__':
    sys.exit(main())
