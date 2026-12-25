# -*- coding: utf-8 -*-
"""Nạp BỘ MÁY DÀN TRANG (gói tai_lieu + phần core/ của app mà gói cần) cho các script tl_*.py.

Bộ máy có thể nằm ở hai nơi:
  'app'  thư mục vatly-app trên máy Thầy — bản đang dùng trong app, luôn mới nhất
  'goi'  bản chép tự động nằm cạnh script này (../goi), do dong_goi_skill.py của app tạo ra

Thứ tự thử mặc định là UU_TIEN. Ép một nơi: tham số --bo-may app|goi, hoặc biến môi trường
TL_BO_MAY. Nơi đứng trước nạp lỗi thì tự chuyển nơi sau và ghi rõ trong báo cáo.

File này KHÔNG chứa quy tắc dàn trang hay quy tắc công thức nào — chỉ tìm và nạp.
"""
import hashlib
import json
import os
import sys

UU_TIEN = ('app', 'goi')            # Thầy chốt 25/12/2026: máy có app thì dùng bản của app trước
CAN_CO = ('docx', 'lxml', 'PIL')    # python-docx, lxml, Pillow
DAY = os.path.dirname(os.path.abspath(__file__))
GOI = os.path.normpath(os.path.join(DAY, '..', 'goi'))


def utf8():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding='utf-8')
        except Exception:
            pass


def _la_bo_may(d: str) -> bool:
    return bool(d) and os.path.isfile(os.path.join(d, 'tai_lieu', '__init__.py')) \
        and os.path.isfile(os.path.join(d, 'core', 'latex_normalize.py'))


def tim_app():
    """Thư mục vatly-app trên máy (None nếu không có): biến VATLY_APP → script đang nằm trong repo →
    ~/web soan tai lieu/vatly-app."""
    ung_vien = [os.environ.get('VATLY_APP', ''),
                os.path.normpath(os.path.join(DAY, '..', '..', '..')),
                os.path.join(os.path.expanduser('~'), 'web soan tai lieu', 'vatly-app')]
    for d in ung_vien:
        if _la_bo_may(d) and os.path.isfile(os.path.join(d, 'app.py')):
            return os.path.abspath(d)
    return None


def doc_manifest(goi: str = GOI) -> dict:
    try:
        with open(os.path.join(goi, 'MANIFEST.json'), encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def _bam(duong: str) -> str:
    with open(duong, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def so_lech(app: str, goi: str = GOI) -> list:
    """File của bản đóng gói KHÁC file tương ứng trong app (bản đóng gói đã cũ)."""
    lech = []
    for ten, bam in (doc_manifest(goi).get('tep') or {}).items():
        nguon = os.path.join(app, *ten.split('/'))
        if not os.path.isfile(nguon) or _bam(nguon) != bam:
            lech.append(ten)
    return lech


def _thieu_goi() -> list:
    thieu = []
    for m in CAN_CO:
        try:
            __import__(m)
        except Exception:
            thieu.append({'docx': 'python-docx', 'PIL': 'pillow'}.get(m, m))
    return thieu


def nap(bo_may: str = None) -> dict:
    """Đưa bộ máy vào sys.path và nạp thử. → {'bo_may', 'thu_muc', 'lech', 'ghi_chu', 'manifest'}."""
    thieu = _thieu_goi()
    if thieu:
        raise SystemExit('Thiếu thư viện Python: ' + ', '.join(thieu) + '.\n'
                         '  Cài: pip install ' + ' '.join(thieu) + '\n'
                         '  (trên máy Thầy: chạy bằng Python 3.14 của app, đã có sẵn đủ thư viện)')
    chon = (bo_may or os.environ.get('TL_BO_MAY') or '').strip().lower()
    thu_tu = (chon,) if chon in ('app', 'goi') else UU_TIEN
    app = tim_app()
    noi = {'app': app, 'goi': GOI if _la_bo_may(GOI) else None}
    ghi_chu = []
    for ten in thu_tu:
        d = noi.get(ten)
        if not d:
            if chon:
                raise SystemExit(f'Không tìm thấy bộ máy "{ten}" '
                                 + ('(không có thư mục vatly-app trên máy này)' if ten == 'app'
                                    else f'(thiếu thư mục {GOI})'))
            continue
        sys.path.insert(0, d)
        try:
            import tai_lieu                                   # noqa: F401
            from tai_lieu import _app                         # noqa: F401
            _app.prepare_word_math('$x$')                     # chạm thử cửa sang core/
            goc = os.path.dirname(os.path.dirname(os.path.abspath(tai_lieu.__file__)))
            if os.path.normcase(goc) != os.path.normcase(os.path.abspath(d)):
                raise ImportError(f'tai_lieu được nạp từ {goc}, không phải {d}')
        except Exception as e:                                # nạp hỏng → thử nơi kế
            sys.path.remove(d)
            for m in [m for m in sys.modules if m == 'config' or m.split('.')[0] in ('tai_lieu', 'core')]:
                del sys.modules[m]
            ghi_chu.append(f'Bộ máy "{ten}" ở {d} không nạp được ({type(e).__name__}: {e})')
            if chon:
                raise SystemExit(ghi_chu[-1])
            continue
        lech = so_lech(app) if (app and noi['goi']) else []
        if lech:
            ghi_chu.append(f'Bản đóng gói trong skill KHÁC app ở {len(lech)} file ({", ".join(lech[:4])}'
                           + ('…' if len(lech) > 4 else '') + ') — đóng gói lại: python dong_goi_skill.py')
        return {'bo_may': ten, 'thu_muc': d, 'lech': lech, 'ghi_chu': ghi_chu,
                'manifest': doc_manifest() if noi['goi'] else {}}
    raise SystemExit('Không nạp được bộ máy dàn trang.\n  ' + '\n  '.join(ghi_chu or ['Không có vatly-app và không có thư mục goi/ cạnh script.']))


def dat_thu_muc_hinh(thu_muc: str):
    """Chỉ cho bộ máy nơi để file hình của tài liệu (mặc định là kho ảnh của app)."""
    import core.exporter as ex
    import core.azota_export as az
    ex.IMG_DIR = az.IMG_DIR = os.path.abspath(thu_muc)


def dong_bo_may(tt: dict) -> str:
    if tt['bo_may'] == 'app':
        return f'Bộ máy: bản của app ({tt["thu_muc"]})'
    m = tt.get('manifest') or {}
    return f'Bộ máy: bản đóng gói trong skill (mẫu {m.get("phien_ban", "?")}, đóng gói {m.get("ngay", "?")})'
