# -*- coding: utf-8 -*-
"""Đường dẫn /api/clip/… : tick câu làm clip → viết kịch bản bằng AI → Thầy sửa lời, duyệt → dựng video cả lô (Giai đoạn 4, bước 2).

Việc nặng chạy ở tiến trình riêng (công cụ clip_ai của VideoStudio), tắt trang hay tắt app thì vẫn chạy tiếp; app chỉ đọc tệp
trạng thái trong kho. Dữ liệu và quy tắc nằm ở core/kho_clip.py."""
import ctypes
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time

from flask import Blueprint, jsonify, request, send_file

from core import bai_sgk, kho_clip as K
from core.document_model import Document

bp = Blueprint('clip', __name__)
KHONG_CUA_SO = 0x08000000
_KHOA = threading.RLock()
_CHUP = {}                               # mã → 'dang' | lời báo lỗi: chụp lại hình sau khi Thầy sửa thẻ


@bp.errorhandler(ValueError)
def _loi_noi_duoc(e):
    """Mọi ValueError của kho_clip là câu tiếng Việt cho Thầy."""
    return jsonify({'error': str(e)}), 400


# ── tiến trình viết kịch bản ──────────────────────────────────────
def _luc_tao(pid: int):
    """Giờ tạo của một tiến trình ĐANG chạy; đã tắt → None. So cả giờ tạo vì Windows dùng lại số tiến trình."""
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = ctypes.c_void_p
    h = k.OpenProcess(0x1000, False, int(pid))
    if not h:
        return None
    h = ctypes.c_void_p(h)
    try:
        ma, t = ctypes.c_ulong(), [ctypes.c_ulonglong() for _ in range(4)]
        if not k.GetExitCodeProcess(h, ctypes.byref(ma)) or ma.value != 259 or not k.GetProcessTimes(h, *map(ctypes.byref, t)):
            return None
        return t[0].value
    finally:
        k.CloseHandle(h)


def viec_dang_chay(ten: str = 'viet'):
    """Việc nền trong kho: {'ma', 'luc', 'chay'}; chưa có việc nào → None."""
    v = K.doc_json(K.kho() / f'_viec_{ten}.json', None)
    if v:
        v['chay'] = v['tao'] is not None and _luc_tao(v['pid']) == v['tao']
    return v


def _lenh_viet(ds: list) -> list:
    return [sys.executable, '-X', 'utf8', str(K.cong_cu('viet.py')), '--kho', *ds]


def _chay_viet(ds: list, lai: bool = False):
    kho = K.kho()
    kho.mkdir(parents=True, exist_ok=True)
    (kho / '_dung_viet').unlink(missing_ok=True)
    for tm in {K.thu_muc(m) for m in ds}:                  # xoá dấu của lần viết trước, nếu không câu viết lại hiện "đã xong" tới lúc AI bắt đầu
        tt = K.doc_json(tm / 'trang_thai_viet.json', {})
        tt.update({m: {'trang_thai': 'cho', 'luc': time.strftime('%Y-%m-%d %H:%M:%S')} for m in ds if K.thu_muc(m) == tm})
        K.ghi_json(tm / 'trang_thai_viet.json', tt)
    for m in ds:
        _CHUP.pop(m, None)                                                  # lỗi chụp của bản trước
    luc = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(kho / '_viec_viet.log', 'w', encoding='utf-8') as log:
        p = subprocess.Popen(_lenh_viet((['--viet-lai'] if lai else []) + ds), stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, cwd=str(kho),
                             creationflags=KHONG_CUA_SO | subprocess.CREATE_NEW_PROCESS_GROUP, env={**os.environ, 'KHO_CLIP': str(kho), 'CLIP_LUC': luc})
    K.ghi_json(kho / '_viec_viet.json', {'pid': p.pid, 'tao': _luc_tao(p.pid), 'luc': luc, 'ma': ds})


def _dang_viet() -> list:
    v = viec_dang_chay()
    return v['ma'] if v and v['chay'] else []


def _can_khoa():
    """Sắp tốn tiền: có khóa Claude chưa. Gọi TRƯỚC khi cấp mã hay cất bản cũ."""
    from core.db import get_settings
    if not (get_settings().get('claude_api_key') or '').strip().startswith('sk-ant'):
        raise ValueError('Viết kịch bản cần khóa Claude, Thầy nhập ở Cài đặt')


# ── xem trước, bắt đầu viết ───────────────────────────────────────
def _cau_cua(doc, chon=None):
    """[(phần, câu)] được tick làm clip (hoặc theo danh sách id)."""
    return [(s, q) for s in doc.sections for q in s.questions if (q.id in chon if chon is not None else (q.clip or {}).get('chon'))]


def _gon(s: str, dai: int = 200) -> str:
    return s if len(s) <= dai else s[:dai].rsplit(' ', 1)[0].rstrip(' ,.;:') + '…'


def _doi(sec, q, tmp) -> dict:
    """K.doi_cau, nhưng một câu lạ không làm hỏng cả bảng."""
    try:
        return K.doi_cau(sec, q, tmp)
    except Exception as e:                                               # noqa: BLE001
        return {'loi': f'app chưa đọc được câu này ({type(e).__name__}), Thầy xem lại công thức hoặc hình của câu'}


def _ten(q) -> str:
    return f"{'Ví dụ' if q.kind else 'Câu'} {q.number}"


def _doan(doc, sec, de: str) -> str:
    lop = doc.grade or next((m.group(1) for m in [re.search(r'(?:lớp|vật\s*l[íý]|VL)\s*(1[0-2])\b', doc.title or '', re.I)] if m), None)
    return bai_sgk.doan_bai(de, sec.label, f"{doc.title or ''} {doc.chapter or ''}", lop)


def _nhan_ra(c: dict, e: dict, kho: list, theo_ma: dict) -> tuple:
    """Câu này là clip nào trong kho → (mã | '', clip cũ nếu đề đã sửa sau khi làm clip, các clip gần giống). Xem trước và lúc bấm Viết dùng chung."""
    cu, g = theo_ma.get(c.get('ma')), K.tim_giong(e, kho)
    if cu and (g['trung'] == cu['ma'] or c.get('bam') == K.bam(e)):
        return cu['ma'], None, []
    return (g['trung'], None, []) if g['trung'] else ('', cu, g['gan'])


def xem(doc, chon=None) -> list:
    """Từng câu được tick: đã có clip chưa, trùng / gần giống clip nào, bài nào trong sách, mã sẽ cấp, vì sao chưa làm được."""
    with K.doc_mot_lan():
        return _xem_cau(doc, chon)


def _xem_cau(doc, chon) -> list:
    kho, dang, so, ra = K.moi_cau(), _dang_viet(), {}, []
    theo_ma = {q['ma']: q for q in kho}
    with tempfile.TemporaryDirectory(prefix='kho_clip_') as tmp:
        for sec, q in _cau_cua(doc, chon):
            c = q.clip or {}
            x = {'id': q.id, 'ten': _ten(q), 'phan': (sec.label or '').split('\n')[0][:80], 'ma': '', 'bai': '', 'gan': [], 'nhac': []}
            ra.append(x)
            e = _doi(sec, q, tmp)
            cu = theo_ma.get(c.get('ma'))
            if e.get('loi'):
                x['loi'] = e['loi']
                if cu:                                              # câu đã có clip mà nay hỏng đề: vẫn cho Thầy thấy clip
                    x.update(ma=cu['ma'], bai=cu['ma'][:7], tt=K.tinh_trang(cu['ma'], dang, cu))
                continue
            x['ma'], cu, gan = _nhan_ra(c, e, kho, theo_ma)
            x.update(bam=K.bam(e), dang=e['dang'], muc=e['muc'], dap_an=e['dap_an'], de=_gon(K.chu_phang(e['de'].split('\n')[0])), nhac=e['nhac'],
                     hinh=bool(e['anh']['chinh'] or e['anh']['phuong_an']))
            if cu:                                                  # đề đã sửa sau khi viết kịch bản: clip cũ có thể đọc sai số
                x['da_sua'] = {'ma': cu['ma'], 'ly_do': K.so_sanh(K._vt(cu), K._vt(e))[1] or 'hình đã đổi'}
            x['gan'] = [{**v, 'ten': K.ten_clip(theo_ma[v['ma']], K.doc_kich_ban(v['ma'])), 'chu': K.tinh_trang(v['ma'], dang, theo_ma[v['ma']])['chu']} for v in gan]
            if x['ma']:
                q_ = theo_ma[x['ma']]
                x.update(bai=x['ma'][:7], tt=K.tinh_trang(x['ma'], dang, q_))
                if K._chuan(q_['dap_an']) != K._chuan(e['dap_an']):   # chưa có kịch bản thì lúc bấm Viết app tự lấy đáp án mới
                    x['lech_dap'] = q_['dap_an'] if K.doc_kich_ban(x['ma']) is not None else ''
            else:
                x['bai'] = c.get('bai') if bai_sgk.tach_ma_bai(c.get('bai') or '') else _doan(doc, sec, e['de'])
                if x['bai']:
                    so[x['bai']] = so.get(x['bai'], K.so_ke_tiep(x['bai']) - 1) + 1
                    x['ma_moi'] = f"{x['bai']}-C{so[x['bai']]:03d}"
    return ra


@bp.route('/api/clip/chung')
def _chung():
    return jsonify({'loi': K.san_sang(), 'bai': bai_sgk.danh_sach(), 'gia': K.gia_mot_cau()})


@bp.route('/api/clip/xem', methods=['POST'])
def _xem():
    d = request.get_json(force=True)
    return jsonify({'loi': K.san_sang(), 'cau': xem(Document.from_dict(d['document']), d.get('cau')), 'gia': K.gia_mot_cau(), 'viec': _viec()})


@bp.route('/api/clip/viet', methods=['POST'])
def _viet():
    """{'document', 'cau': [{'id', 'bai', 'dung': mã clip có sẵn (tuỳ)}]} → gắn mã cho từng câu, câu nào chưa có kịch bản thì giao AI viết."""
    d = request.get_json(force=True)
    if K.san_sang():
        raise ValueError(K.san_sang())
    doc = Document.from_dict(d['document'])
    muon = {x['id']: x for x in d['cau']}
    with _KHOA:
        if _dang_viet():
            raise ValueError('AI đang viết các câu trước, Thầy đợi xong rồi bấm tiếp')
        thay, viet, bo, kho = {}, [], [], K.moi_cau()
        theo_ma = {q['ma']: q for q in kho}
        with tempfile.TemporaryDirectory(prefix='kho_clip_') as tmp:
            doi = []
            for sec, q in _cau_cua(doc, set(muon)):
                x, e = muon[q.id], _doi(sec, q, tmp)
                if e.get('loi'):
                    bo.append({'id': q.id, 'ten': _ten(q), 'loi': e['loi']})
                elif x.get('dung'):
                    if x['dung'] not in theo_ma:
                        raise ValueError(f"Không thấy clip {x['dung']} trong kho")
                    thay[q.id] = {'ma': x['dung'], 'bai': x['dung'][:7], 'bam': K.bam(e)}
                    K.nhan_hinh(x['dung'], e)
                else:
                    ma = _nhan_ra(q.clip or {}, e, kho, theo_ma)[0]
                    if not ma and not bai_sgk.tach_ma_bai(x.get('bai') or ''):
                        raise ValueError(f'{_ten(q)}: Thầy chưa chọn bài trong sách')
                    doi.append((q, x, e, ma))
            if any(not ma or K.doc_kich_ban(ma) is None for _, _, _, ma in doi):
                _can_khoa()
            ten_doc = (doc.title or 'Tài liệu chưa đặt tên').strip()
            for q, x, e, ma in doi:
                if ma and K.doc_kich_ban(ma) is None:                 # lần trước viết chưa được, nay Thầy có thể đã sửa đáp án
                    K.cap_nhat_cau(ma, e)
                ma = ma or K.them_cau(x['bai'], e, f'{ten_doc}, {_ten(q)}')
                thay[q.id] = {'ma': ma, 'bai': ma[:7], 'bam': K.bam(e)}
                if K.doc_kich_ban(ma) is None and ma not in viet:
                    viet.append(ma)
        if viet:
            _chay_viet(viet)
    return jsonify({'gan': thay, 'viet': viet, 'bo': bo})


@bp.route('/api/clip/kho')
def _kho():
    """Mọi clip trong kho, câu chờ Thầy duyệt đứng trước, kèm lô dựng video gần nhất."""
    thu = {'cho_duyet': 0, 'da_sua': 0, 'viet_hong': 1, 'dang_viet': 1, 'chua_viet': 2, 'da_bo': 9}
    dang = _dang_viet()
    with K.doc_mot_lan():
        cau, yt = sorted((K.tinh_trang(q['ma'], dang, q) for q in K.moi_cau()), key=lambda t: (thu.get(t['buoc'], 3), t['ma'])), clip_yt.tinh_trang()
        for t in cau:
            y = t['yt'] = K.tinh_trang_yt(t['ma'], yt['lo'] if yt['lo']['chay'] else {})
            if y['tt'] == 'chua' or not y['ten']:
                y['ten'] = clip_yt.tieu_de(t['ma'])
        return jsonify({'cau': cau, 'lo': _lo(), 'yt': yt})


def _viec() -> dict:
    """Tiến độ lần viết gần nhất: từng câu đang ở bước nào, đã tốn bao nhiêu."""
    v = viec_dang_chay()
    if not v:
        return {'chay': False, 'cau': [], 'xong': 0, 'usd': 0}
    dang = v['ma'] if v['chay'] else []
    with K.doc_mot_lan():
        ds = [t for t in (K.tinh_trang(m, dang) for m in v['ma']) if t]
        usd = sum(lan.get('usd') or 0 for tm in {K.thu_muc(t['ma']) for t in ds} for lan in K.doc_json(tm / 'nhat_ky_viet.json', []) if lan.get('luc') == v['luc'])
    return {'chay': v['chay'], 'dung': v['chay'] and (K.kho() / '_dung_viet').exists(), 'luc': v['luc'], 'cau': ds, 'xong': sum(t['buoc'] not in ('dang_viet', 'chua_viet') for t in ds), 'usd': round(usd, 3)}


@bp.route('/api/clip/viec')
def _viec_():
    return jsonify(_viec())


@bp.route('/api/clip/dung-viec', methods=['POST'])
def _dung_viec():
    if _dang_viet():
        (K.kho() / '_dung_viet').write_text('', encoding='utf-8')
    return jsonify(_viec())


# ── dựng video cả lô ──────────────────────────────────────────────
@bp.before_request
def _chon_khung():
    """?khung=doc: Thầy đang xem, dựng bản dọc 9:16; không ghi thì bản ngang. Đặt lại ở mọi lời gọi vì luồng máy chủ được dùng lại."""
    K.xem_khung(request.args.get('khung') == 'doc')


@bp.teardown_request
def _bo_khung(_loi):
    K.xem_khung(False)


def _lenh_dung(ds: list) -> list:
    return [str(K.python_studio()), '-X', 'utf8', '-u', str(K.cong_cu('dung_lo.py')), '--kho', '--lai', *(['--doc'] if K.khung_doc() else []), *ds]


def _chay_dung(ds: list, tat_may: bool):
    kho = K.kho()
    for ten in ('_dung_dung', '_tat_may', '_dem_nguoc.json', '_ket_qua_dung.json'):                 # của lô trước
        (kho / ten).unlink(missing_ok=True)
    if tat_may:
        (kho / '_tat_may').write_text('', encoding='utf-8')
    luc = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(kho / '_viec_dung.log', 'w', encoding='utf-8') as log:
        p = subprocess.Popen(_lenh_dung(ds), stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, cwd=str(kho),
                             creationflags=KHONG_CUA_SO | subprocess.CREATE_NEW_PROCESS_GROUP, env={**os.environ, 'KHO_CLIP': str(kho)})
    K.ghi_json(kho / '_viec_dung.json', {'pid': p.pid, 'tao': _luc_tao(p.pid), 'luc': luc, 'ma': ds, 'doc': K.khung_doc()})


def _chay_pin() -> bool:
    """Máy đang chạy pin: để yên vài phút là Windows cho ngủ, việc dựng đứng lại."""
    x = (ctypes.c_ubyte * 12)()
    return bool(ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(x))) and x[0] == 0


def _vi_sao_ngat() -> str:
    """Tiến trình dựng tắt mà không để lại kết quả: chính nó văng lỗi hay từ chối chạy thì dòng cuối nhật ký, còn máy tắt giữa chừng thì ''."""
    try:
        dong = (K.kho() / '_viec_dung.log').read_text(encoding='utf-8', errors='replace').strip().splitlines() or ['']
    except OSError:
        return ''
    return dong[-1][:300] if re.match(r'[A-Za-z_.]*(Error|Exception|Interrupt)\b|Đang có một bản khác', dong[-1]) else ''


_SINH = _luc_tao(os.getpid()) / 1e7 - 11644473600                                                   # giờ app này được mở (FILETIME → giây)


def _lo() -> dict:
    """Lô dựng gần nhất: đang chạy không, đã xong / hỏng mấy câu, Thầy đã bấm Dừng chưa, sắp tắt máy chưa; đã tắt thì kết quả."""
    kho, v = K.kho(), viec_dang_chay('dung')
    ra = {'chay': False, 'ma': [], 'pin': _chay_pin()}
    if not v:
        return ra
    tt = [x for x in (K.so_dung(m, v.get('doc')) for m in v['ma'] if K.thu_muc(m)) if x]
    tt = [x['trang_thai'] for x in tt if x.get('luc', '') >= v['luc']]                              # của lô này, không phải của lần dựng trước
    ra.update(chay=v['chay'], ma=v['ma'], luc=v['luc'], doc=bool(v.get('doc')), xong=tt.count('xong'), hong=tt.count('hong'))
    if v['chay']:
        try:
            dung = 'ngay' if 'ngay' in (kho / '_dung_dung').read_text(encoding='utf-8') else 'cau'
        except OSError:
            dung = ''
        dem = K.doc_json(kho / '_dem_nguoc.json', {})
        ra.update(dung=dung, tat_may=(kho / '_tat_may').exists(), doi_viet=bool(dem.get('doi')), con=max(0, round(dem['den'] - time.time())) if dem.get('den') else None)
    else:
        k = ra['ket_qua'] = K.doc_json(kho / '_ket_qua_dung.json', None) or {'ngat': _vi_sao_ngat() or 'máy tắt, hoặc công cụ dựng bị đóng'}
        if k.get('goi_tat') and not k.get('khong_tat') and _SINH < k['goi_tat'] < time.time() - 120:                  # app này vẫn là app lúc đó: máy đã không tắt
            k['khong_tat'] = 'Windows đã nhận lệnh nhưng có chương trình giữ lại, thường là Word còn tệp chưa lưu'
    return ra


@bp.route('/api/clip/lo')
def _lo_():
    return jsonify(_lo())


@bp.route('/api/clip/lo', methods=['POST'])
def _dung_lo():
    """{'ma': [mã...], 'tat_may': bool}: dựng (hoặc dựng lại) đúng các clip này, xong thì tắt máy nếu Thầy tick."""
    d = request.get_json(force=True)
    if K.san_sang():
        raise ValueError(K.san_sang())
    with _KHOA:
        if K.lo_dang_dung():
            raise ValueError('Máy đang dựng lô trước, Thầy đợi xong rồi bấm tiếp')
        khoa = K.chung().giu_khoa(K.kho() / '_khoa_dung')
        if not khoa:                                                       # lô chạy bằng dòng lệnh: app không có tệp _viec_dung.json của nó, không được đặt dấu gì
            raise ValueError('Đang có một bản khác dựng video, Thầy đợi bản đó xong rồi bấm tiếp')
        khoa.close()
        ds = list(dict.fromkeys(d['ma']))
        chua = [m for m in ds if (K.tinh_trang(m, _dang_viet()) or {}).get('buoc') not in K.DA_DUYET]
        dang = [] if K.khung_doc() else [m for m in ds if m in clip_yt.dang_dang()]
        if dang:
            raise ValueError(f"{', '.join(dang)}: video đang được đăng lên YouTube, Thầy đợi đăng xong rồi dựng lại")
        if chua or not ds:
            raise ValueError(f"{', '.join(chua)}: kịch bản chưa được duyệt, hoặc vừa sửa lời nên phải duyệt lại" if chua else 'Thầy chưa chọn câu nào')
        _chay_dung(ds, bool(d.get('tat_may')))
    return _kho()


@bp.route('/api/clip/lo/thoi', methods=['POST'])
def _thoi_lo():
    """{'ngay': false}: làm nốt câu đang dựng rồi thôi; true: bỏ luôn câu đang dựng. Câu đã xong thì còn nguyên. Bỏ luôn việc tắt máy: Thầy đang ngồi ở máy; tick lại sau đó thì vẫn tắt."""
    if K.lo_dang_dung():
        (K.kho() / '_dung_dung').write_text('ngay' if request.get_json(force=True).get('ngay') else '', encoding='utf-8')
        (K.kho() / '_tat_may').unlink(missing_ok=True)
    return _kho()


@bp.route('/api/clip/lo/tat-may', methods=['POST'])
def _tat_may():
    """{'bat': bool}: bật, tắt việc tắt máy của lô đang chạy, kể cả khi đang đếm ngược."""
    co = K.kho() / '_tat_may'
    if request.get_json(force=True).get('bat') and K.lo_dang_dung():
        co.write_text('', encoding='utf-8')
    else:
        co.unlink(missing_ok=True)
    return _kho()


@bp.route('/api/clip/lo/thu-muc', methods=['POST'])
def _mo_thu_muc():
    """{'ma': [...]}: mở thư mục chứa video của các clip này; nằm ở nhiều bài thì mở gốc kho."""
    tm = {K.thu_muc(m) for m in request.get_json(force=True).get('ma') or []} - {None}
    d = tm.pop() if len(tm) == 1 else K.kho()
    con = 'video_doc' if K.khung_doc() else 'video'
    d = d / con if (d / con).is_dir() else d
    if not d.is_dir():
        raise ValueError('Kho clip chưa có thư mục nào')
    os.startfile(str(d))
    return jsonify({'thu_muc': str(d)})


@bp.route('/api/clip/<ma>/video')
def _video(ma):
    """Đọc hẳn vào bộ nhớ rồi mới gửi: thẻ trình duyệt đang phát, hay Thầy dừng giữa chừng rồi để đó, mà máy chủ còn giữ tệp thì video dựng lại không chép vào kho được."""
    f = K.tep_video(ma) if K.thu_muc(ma) else None
    if not f or not f.is_file():
        return 'Clip này chưa có video', 404
    st = f.stat()
    return send_file(io.BytesIO(f.read_bytes()), mimetype='video/mp4', conditional=True, max_age=0, download_name=f.name, last_modified=st.st_mtime, etag=f'{st.st_mtime_ns:x}-{st.st_size:x}')


# ── Thầy duyệt ────────────────────────────────────────────────────
def chi_tiet(ma: str) -> dict:
    """Mọi thứ để duyệt một clip: hình + lời từng cảnh, đáp án ba bên, điều máy và AI nhắc."""
    q = K.cau(ma)
    if not q:
        raise ValueError(f'Không thấy clip {ma} trong kho')
    tm, vb = K.thu_muc(ma), K.doc_kich_ban(ma)
    ra = {'ma': ma, 'tt': K.tinh_trang(ma, _dang_viet(), q), 'dang': q['dang'], 'de': q['de'], 'dap_an': q['dap_an'], 'nguon': q.get('nguon', ''),
          'hinh': f"/api/clip/anh/{ma}/{q['hinh']}" if q.get('hinh') else '', 'canh': [], 'soat': {}, 'viet': {}}
    if vb is None or ra['tt'].get('lai'):                                   # AI đang viết lại: bản cũ còn đó nhưng sắp bị thay, không cho sửa, cho duyệt
        return ra
    canh = K.tach_canh(vb)
    c = K.doc_json(tm / '_canh' / ma / 'canh.json', {})
    khop = len(c.get('canh') or []) == len(canh)
    for i, x in enumerate(canh):
        x['anh'] = f"/api/clip/anh/{ma}/{c['canh'][i]['anh']}" if khop else ''
    w = K.ket_qua_viet(ma)
    s = K.doc_soat(ma)
    b = K.bam_kich_ban(vb)
    ra.update(bam=b, kich_ban=vb, canh=canh, giay_uoc=c.get('giay_uoc'), hinh_cu=c.get('bam_hinh') != K.bam_hinh(vb), co_hinh=bool(c), co_ban_truoc=K._ban_truoc(ma) is not None,
              chup='dang' if ra['tt']['buoc'] == 'dang_viet' else _CHUP.get(ma, ''),               # AI viết xong, tiến trình viết đang chụp: giao diện chờ rồi tự lấy hình
              soat={'xong': s.get('bam') == b, 'loi': s.get('loi') or [], 'hong': bool(s.get('hong')), 'can_xem': (s.get('tin') or {}).get('can_xem', '')},
              )
    dap = re.search(r'^//\s*DAP_AN:\s*(.+)$', vb, re.M)
    ba = [q['dap_an'], dap.group(1).strip() if dap else '', w.get('giai_lai', '')]                    # tính trên bản đang xem, không lấy lại kết quả lúc viết
    ra['viet'] = {'phieu': ba[0], 'kich_ban': ba[1], 'giai_lai': ba[2], 'khop': K.so_dap_an(q['dang'], *ba), 'nghi_van': w.get('nghi_van', ''),
                  'sua_hong': w.get('sua_hong', '') if ra['soat']['loi'] else ''}
    return ra


def soat(ma: str):
    """Máy soát lại kịch bản (≈ 1,5 giây), kết quả gắn với đúng bản này."""
    tm, vb = K.thu_muc(ma), K.doc_kich_ban(ma)
    r = subprocess.run([str(K.python_studio()), '-X', 'utf8', str(K.cong_cu('soat.py')), '--de', str(tm / 'de.json'), str(tm / f'{ma}.txt')], capture_output=True,
                       text=True, encoding='utf-8', errors='replace', cwd=str(K.cong_cu('').parents[1]), creationflags=KHONG_CUA_SO, timeout=60)
    if r.returncode:
        raise ValueError('Máy soát bị lỗi: ' + (r.stderr or r.stdout).strip()[-300:])
    K.ghi_soat(ma, K.bam_kich_ban(vb), next(iter(json.loads(r.stdout).values())))


def _soat_cho_chac(ma: str):
    """Soát ngay sau khi tệp đã đổi. Máy soát trục trặc thì ghi thành một điều nhắc: màn hình vẫn đúng với tệp, chỉ chưa duyệt được."""
    try:
        soat(ma)
    except (ValueError, subprocess.TimeoutExpired) as e:
        K.ghi_soat(ma, K.bam_kich_ban(K.doc_kich_ban(ma)), {'loi': [str(e)]})


def _khong_dang_viet(ma: str):
    if (K.tinh_trang(ma, _dang_viet()) or {}).get('lai') or ma in _dang_viet() and K.doc_kich_ban(ma) is None:
        raise ValueError('AI đang viết câu này, Thầy đợi xong')


def _chup_nen(ma: str):
    try:
        _CHUP[ma] = K.chung().chup_canh(K.cong_cu('').parents[1], K.thu_muc(ma) / f'{ma}.txt')
    except Exception as e:                                                # noqa: BLE001
        _CHUP[ma] = f'Chưa chụp được hình từng cảnh: {e}'


def chup(ma: str):
    with _KHOA:
        if _CHUP.get(ma) != 'dang':
            _CHUP[ma] = 'dang'
            threading.Thread(target=_chup_nen, args=(ma,), daemon=True).start()


@bp.route('/api/clip/<ma>')
def _chi_tiet(ma):
    x = chi_tiet(ma)
    if x.get('bam') and not x['soat']['xong']:                              # tệp sửa ngoài app, hoặc clip chuyển từ kho cũ: soát một lần cho đúng bản này
        _soat_cho_chac(ma)
        x = chi_tiet(ma)
    return jsonify(x)


@bp.route('/api/clip/<ma>/sua', methods=['POST'])
def _sua(ma):
    """{'bam', 'dong', 'chu', 'cu': câu đang hiện}: sửa một câu đọc; {'bam', 'kich_ban'}: sửa cả kịch bản; {'bam', 'truoc': true}: quay về bản trước."""
    d = request.get_json(force=True)
    _khong_dang_viet(ma)
    if d.get('truoc'):
        K.lay_ban_truoc(ma, d['bam'])
    elif 'kich_ban' in d:
        if not (d['kich_ban'] or '').strip():
            raise ValueError('Kịch bản để trống')
        K.luu_kich_ban(ma, d['kich_ban'], d['bam'])
    else:
        K.sua_loi_doc(ma, int(d['dong']), d.get('chu') or '', d['bam'], d.get('cu'))
    _soat_cho_chac(ma)
    x = chi_tiet(ma)
    if x['hinh_cu'] and not x['soat']['hong']:
        chup(ma)
        x['chup'] = 'dang'
    return jsonify(x)


@bp.route('/api/clip/<ma>/duyet', methods=['POST'])
def _duyet(ma):
    """{'bam'}: duyệt đúng bản đang xem; {'bam', 'bo': true}: bỏ clip này; {'huy': true}: bỏ dấu duyệt."""
    d = request.get_json(force=True)
    if d.get('huy'):
        K.bo_duyet(ma)
    else:
        _khong_dang_viet(ma)
        s = K.doc_soat(ma)
        if not d.get('bo') and (s.get('bam') != d.get('bam') or s.get('hong')):
            _soat_cho_chac(ma)
        K.duyet(ma, d.get('bam'), bo=bool(d.get('bo')))
    return jsonify(chi_tiet(ma))


@bp.route('/api/clip/<ma>/dap-an', methods=['POST'])
def _dap_an(ma):
    """{'document', 'id'}: đáp án (và lời giải) trong tài liệu mới đúng, chép vào kho. Kịch bản và dấu duyệt giữ nguyên."""
    d = request.get_json(force=True)
    with tempfile.TemporaryDirectory(prefix='kho_clip_') as tmp:
        for sec, q in _cau_cua(Document.from_dict(d['document']), {d['id']}):
            e = _doi(sec, q, tmp)
            if e.get('loi'):
                raise ValueError(e['loi'])
            K.cap_nhat_cau(ma, e)
    return jsonify(chi_tiet(ma))


@bp.route('/api/clip/<ma>/chup', methods=['POST'])
def _chup(ma):
    if K.doc_kich_ban(ma) is None:
        raise ValueError('Clip này chưa có kịch bản')
    chup(ma)
    return jsonify(chi_tiet(ma))


@bp.route('/api/clip/<ma>/viet-lai', methods=['POST'])
def _viet_lai(ma):
    """Nhờ AI viết lại từ đầu (tốn tiền như viết mới). Bản cũ giữ tới khi bản mới xong, rồi cất vào _cu/."""
    with _KHOA:
        if _dang_viet():
            raise ValueError('AI đang viết các câu khác, Thầy đợi xong rồi bấm lại')
        if not K.cau(ma):
            raise ValueError(f'Không thấy clip {ma} trong kho')
        _can_khoa()
        if K.tinh_trang(ma)['buoc'] == 'da_bo':
            K.bo_duyet(ma)
        _chay_viet([ma], lai=True)
    return jsonify(chi_tiet(ma))


@bp.route('/api/clip/anh/<ma>/<ten>')
def _anh(ma, ten):
    tm = K.thu_muc(ma)
    if tm and re.fullmatch(r'\d{2}_\d{6}\.jpg', ten):
        f = tm / '_canh' / ma / ten
    elif tm and ten == f'{ma}_hinh.png':
        f = tm / ten
    else:
        return '', 404
    return send_file(str(f), max_age=3600) if f.is_file() else ('', 404)


from core import clip_yt, web_lop  # noqa: E402, F401  đặt cuối tệp: hai tệp này gắn thêm đường dẫn vào bp ở trên
