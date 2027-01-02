# -*- coding: utf-8 -*-
"""Bước 4 của Clip giải bài: đăng clip lên kênh YouTube của Thầy ở chế độ KHÔNG CÔNG KHAI, kiểm đã lên thật chưa, rồi mới dọn tệp trên máy.
Việc với YouTube nằm ở youtube.py của VideoStudio; ở đây là đường dẫn /api/clip/yt/…, đặt tiêu đề, mở tiến trình đăng, chép kho sang OneDrive.
Quy tắc: chỉ đăng video của đúng kịch bản Thầy đã duyệt và Thầy vừa bấm Đăng; chỉ dọn khi Thầy bấm Dọn và YouTube trả lời đủ mọi điều ngay lúc đó."""
import os
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit

from flask import jsonify, request

import config
from core import bai_sgk, clip_api as A, db, kho_clip as K

CHU_KENH = 'Lớp lý Thầy Tài'


def _tep_khoa() -> Path:
    return Path(config.KHOA_YT)


def _lam(ham, *a):
    """Gọi một việc của youtube.py; lời báo của nó thành lời báo của app."""
    try:
        return ham(*a)
    except K.youtube().Loi as e:
        raise ValueError(str(e)[:1].upper() + str(e)[1:]) from e


def tieu_de(ma: str) -> str:
    """Lực ma sát khi kéo xiên | Vật lí 10, Bài 18 | L10-B18-C004"""
    b = bai_sgk.bai(ma[:7])
    duoi = f" | Vật lí {b['lop']}{', Bài ' + str(b['so']) if b.get('so') else ''} | {ma}"
    ten = K.ten_clip(K.cau(ma), K.doc_kich_ban(ma)).replace('<', '').replace('>', '')
    return (ten if len(ten) + len(duoi) <= 100 else ten[:99 - len(duoi)].rstrip() + '…') + duoi


def mo_ta(ma: str) -> str:
    b = bai_sgk.bai(ma[:7])
    return f"Lời giải chi tiết một bài tập Vật lí {b['lop']}{', Bài ' + str(b['so']) if b.get('so') else ''}: {b['ten']}.\n{CHU_KENH}\nMã clip: {ma}\n\nGiọng đọc trong video do máy tạo."


def _lo() -> dict:
    """Lần đăng gần nhất: đang chạy không, xong mấy video; đã tắt thì kết quả."""
    v = A.viec_dang_chay('dang')
    if not v:
        return {'chay': False, 'ma': []}
    ra = {'chay': v['chay'], 'ma': v['ma'], 'luc': v['luc'], 'dung': v['chay'] and (K.kho() / '_dung_dang').exists()}
    if not v['chay']:
        ra['ket_qua'] = K.doc_json(K.kho() / '_ket_qua_dang.json', None) or {'ngat': True}
    return ra


def dang_dang() -> list:
    """Các clip tiến trình đăng đang cầm tệp."""
    lo = _lo()
    return lo['ma'] if lo['chay'] else []


def _onedrive() -> str:
    return (db.get_settings().get('onedrive_dir') or '').strip()


def tinh_trang() -> dict:
    """{'khoa', 'kenh', 'dang_nhap', 'loi', 'lo', 'onedrive'}; chưa có VideoStudio thì như chưa nối."""
    x = K.youtube().tinh_trang(_tep_khoa()) if not K.san_sang() and K.cong_cu('youtube.py').is_file() else {'khoa': False, 'kenh': None, 'dang_nhap': '', 'loi': ''}
    return {**x, 'lo': _lo(), 'onedrive': bool(_onedrive())}


def _chep() -> str:
    """Chép phần chữ của kho sang OneDrive của Thầy. → lời nhắc nếu chưa chép được."""
    d = _onedrive()
    if not d:
        return ''
    try:
        K.youtube().chep_kho(K.kho(), Path(d) / 'Kho clip giải bài')
        return ''
    except OSError as e:
        return f'Chưa chép được kho kịch bản sang OneDrive ({e.strerror or type(e).__name__})'


@A.bp.before_request
def _chi_trang_nay():
    """Đăng lên kênh, xoá tệp, đưa phiếu lên web lớp: chỉ nhận lệnh từ chính trang của app, không nhận từ trang web khác đang mở trong trình duyệt."""
    o = request.headers.get('Origin')
    if request.path.startswith(('/api/clip/yt', '/api/clip/web')) and o and urlsplit(o).netloc != request.host:
        return jsonify({'error': 'Lệnh này không đến từ app'}), 403


@A.bp.route('/api/clip/yt')
def _yt():
    return jsonify(tinh_trang())


@A.bp.route('/api/clip/yt/khoa', methods=['POST'])
def _khoa():
    """{'chu': nội dung tệp client_secret_….json}"""
    _lam(K.youtube().nhan_tep_khoa, _tep_khoa(), request.get_json(force=True).get('chu') or '')
    return jsonify(tinh_trang())


@A.bp.route('/api/clip/yt/dang-nhap', methods=['POST'])
def _dang_nhap():
    return jsonify({'url': _lam(K.youtube().dang_nhap, _tep_khoa())})


@A.bp.route('/api/clip/yt/thoat', methods=['POST'])
def _thoat():
    if dang_dang():
        raise ValueError('Đang đăng video, Thầy đợi xong hoặc bấm Dừng trước')
    K.youtube().thoat(_tep_khoa())
    return jsonify(tinh_trang())


@A.bp.route('/api/clip/yt/dang', methods=['POST'])
def _dang():
    """{'cau': [{'ma', 'ten'}]}: đăng đúng các clip này ở chế độ không công khai, tiêu đề như Thầy vừa xem."""
    ds = {x['ma']: ' '.join((x.get('ten') or '').split()) for x in request.get_json(force=True).get('cau') or []}
    if K.san_sang():
        raise ValueError(K.san_sang())
    yt = K.youtube()
    with A._KHOA:
        if not yt.tinh_trang(_tep_khoa())['kenh']:
            raise ValueError('Thầy chưa đăng nhập kênh YouTube')
        if dang_dang():
            raise ValueError('Đang đăng lô trước, Thầy đợi xong rồi bấm tiếp')
        if not ds:
            raise ValueError('Thầy chưa chọn clip nào')
        lo = K.lo_dang_dung()
        for ma, ten in ds.items():
            if not K.cau(ma):
                raise ValueError(f'Không thấy clip {ma} trong kho')
            t = K.tinh_trang_yt(ma, {})
            if ma in lo.get('ma', ()) and not lo.get('doc'):
                raise ValueError(f'{ma}: máy đang dựng lại video này, Thầy đợi dựng xong')
            if not t['san']:
                raise ValueError(f'{ma}: chưa có video của đúng kịch bản đã duyệt, Thầy dựng ở bước 3 trước')
            if not t['duoc']:
                raise ValueError(f'{ma}: video này đã lên YouTube rồi')
            if not ten or len(ten) > yt.TEN_DAI or '<' in ten or '>' in ten:
                raise ValueError(f'{ma}: tiêu đề phải có từ 1 tới {yt.TEN_DAI} kí tự, không có dấu < >')
        for ma, ten in ds.items():
            b = bai_sgk.bai(ma[:7])
            yt.ghi_so(K.thu_muc(ma), ma, trang_thai='cho', loi='', ten=ten, mo_ta=mo_ta(ma), the=['Vật lí', f"Vật lí {b['lop']}", b['nhan'], CHU_KENH])
        kho = K.kho()
        for ten in ('_dung_dang', '_ket_qua_dang.json'):
            (kho / ten).unlink(missing_ok=True)
        luc = time.strftime('%Y-%m-%d %H:%M:%S')
        with open(kho / '_viec_dang.log', 'w', encoding='utf-8') as log:
            p = subprocess.Popen([str(K.python_studio()), '-X', 'utf8', '-u', str(K.cong_cu('youtube.py')), *ds], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, cwd=str(kho),
                                 creationflags=A.KHONG_CUA_SO | subprocess.CREATE_NEW_PROCESS_GROUP, env={**os.environ, 'KHO_CLIP': str(kho), 'CLIP_YT_KHOA': str(_tep_khoa())})
        K.ghi_json(kho / '_viec_dang.json', {'pid': p.pid, 'tao': A._luc_tao(p.pid), 'luc': luc, 'ma': list(ds)})
    return A._kho()


@A.bp.route('/api/clip/yt/thoi', methods=['POST'])
def _thoi():
    """Dừng sau gói đang gửi; lần sau đăng tiếp phần còn lại của video dở."""
    if dang_dang():
        (K.kho() / '_dung_dang').write_text('', encoding='utf-8')
    return A._kho()


@A.bp.route('/api/clip/yt/kiem', methods=['POST'])
def _kiem():
    """Hỏi lại YouTube về mọi clip đã đăng (cả kho), rồi chép kho kịch bản sang OneDrive."""
    dang = dang_dang()                                                # clip đang đăng: để tiến trình đăng tự kiểm, không ghi kết quả của video cũ lên video mới
    _lam(K.youtube().kiem, _tep_khoa(), [(K.thu_muc(q['ma']), q['ma']) for q in K.moi_cau() if q['ma'] not in dang])
    _chep()
    return A._kho()


@A.bp.route('/api/clip/yt/don', methods=['POST'])
def _don():
    """{'ma': [...]}: Thầy vừa bấm Dọn và xác nhận. Kho kịch bản đã chép sang OneDrive xong (nếu Thầy có đặt) thì mới dọn."""
    ds = [m for m in dict.fromkeys(request.get_json(force=True).get('ma') or []) if K.cau(m)]
    with A._KHOA:                                                     # từ lúc hỏi YouTube tới lúc xoá xong: không lô dựng, lô đăng nào được bắt đầu
        khoa = K.chung().giu_khoa(K.kho() / '_khoa_dung')
        if not khoa or dang_dang():
            if khoa:
                khoa.close()
            raise ValueError('Có video đang dựng hoặc đang đăng, Thầy đợi xong rồi dọn')
        try:
            loi = _chep()
            if loi:
                raise ValueError(loi + ', nên app chưa dọn gì')
            kq = _lam(K.youtube().don, _tep_khoa(), [(K.thu_muc(m), m) for m in ds], K.goc() / 'du_an')
        finally:
            khoa.close()
    r = A._kho().get_json()
    return jsonify({**r, 'don': kq})
