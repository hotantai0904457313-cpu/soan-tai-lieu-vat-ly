# -*- coding: utf-8 -*-
"""Nối app soạn đề với web lớp: đưa phiếu lên trang học sinh /de/<mã>, cấp mã, ảnh QR, khoá phiếu, chép link clip (bước 5 "Mã QR").

Thầy đăng nhập MỘT lần bằng tài khoản giáo viên của web lớp; app chỉ giữ phiên (data/web_lop.json, git bỏ qua), không giữ mật khẩu và
không dùng khoá quản trị: app làm được đúng những gì quy tắc Firestore cho tài khoản giáo viên làm. Địa chỉ web và cấu hình Firebase
đọc từ chính web lớp (js/firebase-config.js), không ghi trong mã vì kho mã đang công khai.

Dữ liệu trên web (trang /de đọc): de/{mã}, de/{mã}/cau/{b}-{i}, de_muc_luc/chung, clip_giai_bai/{bài}; hình dạng ở core/phieu_web.py.
Quy tắc:
  - Mỗi bản in một mã, mã đã cấp không dùng lại cho phiếu khác. Phiếu nào giống bản đang mở thì nhận ra bằng nội dung (trường v), không
    phụ thuộc tài liệu có lưu vào Thư viện hay không.
  - Mỗi lần đưa lên ghi một bộ câu mới (de/{mã}/cau/{b}-{i}), rồi MỘT lệnh ghi bảng đáp án trỏ sang bộ đó (trường b), xong mới xoá bộ cũ:
    đứt mạng lúc nào thì học sinh cũng thấy trọn bản cũ hoặc trọn bản mới.
  - Câu nào có clip thì nhận bằng NỘI DUNG trong kho, không cần tick: tài liệu năm sau nhập lại vẫn mang clip cũ. Đề đã sửa sau khi làm
    clip thì không gắn clip cũ (video đọc sai số).
  - Link clip ghi theo MÃ clip, chỉ gỡ link của clip có trong kho máy này mà video không còn xem được."""
import json
import os
import re
import secrets
import tempfile
import threading
import time
from collections import Counter, defaultdict
from pathlib import Path

import requests
from flask import jsonify, request, send_file

import config
from core import bai_sgk, clip_api as A, kho_clip as K, ma_qr, phieu_web
from core.document_model import Document

DIA_CHI = 'https://lop-ly-thay-tai.vercel.app'
CHU_MA = '23456789ABCDEFGHJKMNPQRSTUVWXYZ'               # bỏ 0 O 1 I L: em gõ tay không nhầm
MA_RE = re.compile(f'[{CHU_MA}]{{6}}')
DANG_NHAP = 'https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword'
GIA_HAN = 'https://securetoken.googleapis.com/v1/token'
FIRESTORE = 'https://firestore.googleapis.com/v1'
LO_TO, LO_NHIEU = 4_000_000, 100                          # một lượt ghi: bấy nhiêu byte, bấy nhiêu doc (Firestore nhận tối đa 10 MB, 500 doc)
_KHOA = threading.Lock()
_THE = {}                                                 # thẻ ra vào đang còn hạn, chỉ nằm trong bộ nhớ
_DO = {}                                                  # bản in (v) đang đưa dở → mã đã cấp: bấm lại thì dùng đúng mã đó, không đẻ mã thứ hai
_CAM = ('Web lớp không cho ghi. Hoặc quy tắc mới của web lớp chưa được đưa lên, hoặc tài khoản này không phải tài khoản giáo viên')


class CanDangNhap(ValueError):
    """Phiên không còn dùng được: Thầy đăng nhập lại."""


# ── phiên đăng nhập ───────────────────────────────────────────────
def _tep() -> Path:
    return Path(config.DATA_DIR) / 'web_lop.json'


def _so() -> dict:
    return K.doc_json(_tep(), {}) or {}


def _http(cach: str, url: str, **k):
    try:
        return requests.request(cach, url, timeout=(60 if url.endswith(':commit') else 10, 60), **k)      # số đầu cũng là hạn GỬI: lô vài MB qua mạng yếu cần hơn 10 giây
    except requests.RequestException as e:                 # lời báo của requests có cả địa chỉ kèm khoá: không đưa ra màn hình
        raise ValueError('Không gọi được web lớp, Thầy kiểm tra mạng rồi bấm lại') from e


def _cau_hinh(dia_chi: str) -> dict:
    r = _http('GET', dia_chi + '/js/firebase-config.js')
    m = {k: re.search(k + r'''\s*:\s*["']([\w-]+)["']''', r.text if r.ok else '') for k in ('apiKey', 'projectId')}
    if not all(m.values()):
        raise ValueError(f'Địa chỉ {dia_chi} không phải web lớp của Thầy')
    return {'khoa': m['apiKey'][1], 'du_an': m['projectId'][1]}


_LOI_VAO = {'INVALID_LOGIN_CREDENTIALS': 'Sai email hoặc mật khẩu', 'INVALID_PASSWORD': 'Sai email hoặc mật khẩu', 'EMAIL_NOT_FOUND': 'Sai email hoặc mật khẩu',
            'INVALID_EMAIL': 'Email chưa đúng', 'USER_DISABLED': 'Tài khoản này đang bị khoá', 'TOO_MANY_ATTEMPTS_TRY_LATER': 'Thử sai nhiều lần quá, Thầy đợi ít phút rồi thử lại'}


def vao(email: str, mat_khau: str, dia_chi: str = '') -> dict:
    """Đăng nhập, kiểm đúng là giáo viên rồi mới giữ phiên. Mật khẩu chỉ gửi tới Google, không ghi lại ở đâu."""
    dia_chi = (dia_chi or _so().get('dia_chi') or DIA_CHI).strip().rstrip('/')
    if not re.fullmatch(r'https://[\w.-]+|http://(localhost|127\.0\.0\.1)(:\d+)?', dia_chi):
        raise ValueError('Địa chỉ web lớp phải có dạng https://…')
    if not (email or '').strip() or not mat_khau:
        raise ValueError('Thầy nhập đủ email và mật khẩu')
    ch = _cau_hinh(dia_chi)
    r = _http('POST', DANG_NHAP, params={'key': ch['khoa']}, json={'email': email.strip(), 'password': mat_khau, 'returnSecureToken': True})
    d = _json(r)
    if not r.ok:
        loi = str((d.get('error') or {}).get('message') or '').split(' ')[0]
        raise ValueError(_LOI_VAO.get(loi) or 'Web lớp không cho đăng nhập')
    so = {'dia_chi': dia_chi, **ch, 'email': d['email'], 'uid': d['localId'], 'phien': d['refreshToken']}
    the = {'the': d['idToken'], 'het': time.time() + int(d['expiresIn']) - 300, 'phien': d['refreshToken']}
    nguoi = _doc(f"users/{d['localId']}", so, the['the']) or {}
    if nguoi.get('role') != 'giao_vien':
        raise ValueError('Tài khoản này không phải tài khoản giáo viên của web lớp')
    _tep().parent.mkdir(parents=True, exist_ok=True)
    K.ghi_json(_tep(), so)
    _THE.clear()
    _THE.update(the)
    return tinh_trang()


def ra():
    so = _so()
    _THE.clear()
    if so:
        K.ghi_json(_tep(), {'dia_chi': so.get('dia_chi') or DIA_CHI})


def tinh_trang() -> dict:
    so = _so()
    return {'noi': bool(so.get('phien')), 'email': so.get('email', ''), 'dia_chi': so.get('dia_chi') or DIA_CHI}


def _json(r) -> dict:
    try:
        d = r.json()
    except ValueError:
        return {}
    return d if isinstance(d, dict) else {}


def _the(so: dict) -> str:
    if not so.get('phien'):
        raise CanDangNhap('Thầy chưa nối app với web lớp')
    if _THE.get('phien') == so['phien'] and time.time() < _THE['het']:
        return _THE['the']
    r = _http('POST', GIA_HAN, params={'key': so['khoa']}, data={'grant_type': 'refresh_token', 'refresh_token': so['phien']})
    d = _json(r)
    if r.status_code in (400, 401, 403):                   # đổi mật khẩu, khoá tài khoản
        ra()
        raise CanDangNhap('Phiên đăng nhập web lớp đã hết, Thầy đăng nhập lại')
    if not d.get('id_token'):
        raise ValueError('Web lớp chưa trả lời, Thầy bấm lại')
    _THE.clear()
    _THE.update(the=d['id_token'], het=time.time() + int(d['expires_in']) - 300, phien=so['phien'])
    return d['id_token']


# ── Firestore qua REST ────────────────────────────────────────────
def _dong_goi(x) -> dict:
    if x is None:
        return {'nullValue': None}
    if isinstance(x, bool):
        return {'booleanValue': x}
    if isinstance(x, int):
        return {'integerValue': str(x)}
    if isinstance(x, float):
        return {'doubleValue': x}
    if isinstance(x, (list, tuple)):
        return {'arrayValue': {'values': [_dong_goi(v) for v in x]}}
    if isinstance(x, dict):
        return {'mapValue': {'fields': {str(k): _dong_goi(v) for k, v in x.items()}}}
    return {'stringValue': str(x)}


def _mo_goi(v: dict):
    k, x = next(iter(v.items()))
    if k == 'integerValue':
        return int(x)
    if k == 'arrayValue':
        return [_mo_goi(y) for y in x.get('values', [])]
    if k == 'mapValue':
        return {a: _mo_goi(b) for a, b in x.get('fields', {}).items()}
    return x


def _ruot(d: dict) -> dict:
    return {k: _mo_goi(v) for k, v in (d.get('fields') or {}).items()}


def _goc(so: dict) -> str:
    return f"projects/{so['du_an']}/databases/(default)/documents"


def _fs(cach: str, duong: str, so=None, the=None, **k):
    so = so or _so()
    for lan in range(2):
        ve = the or _the(so)
        r = _http(cach, f'{FIRESTORE}/{_goc(so)}{duong}', headers={'Authorization': 'Bearer ' + ve}, **k)
        if r.status_code != 401 or the:
            break
        _THE.clear()                                       # thẻ vừa hết hạn: xin thẻ mới rồi gọi lại một lần
    if r.status_code == 404:
        return None
    if r.status_code == 403:
        raise ValueError(_CAM)
    if r.status_code == 401:
        raise CanDangNhap('Web lớp không nhận phiên đăng nhập này, Thầy đăng nhập lại')
    if r.status_code == 429:
        raise ValueError('Web lớp đã dùng hết lượt ghi miễn phí trong ngày, Thầy thử lại sau')
    if not r.ok:
        raise ValueError(f"Web lớp báo lỗi {r.status_code}: {str((_json(r).get('error') or {}).get('message') or '')[:160]}")
    return _json(r)


def _doc(duong: str, so=None, the=None, **k):
    d = _fs('GET', '/' + duong, so, the, **k)
    return None if d is None else _ruot(d)


def _o(ten: str) -> str:
    """Tên trường có gạch nối hay mở đầu bằng chữ số (mã clip, mã phiếu) phải nằm trong dấu huyền."""
    return ten if re.fullmatch(r'[A-Za-z_]\w*', ten) else f'`{ten}`'


def _viet(duong: str, du_lieu: dict, mat_na: list = None, moi: bool = False) -> dict:
    """Một lệnh ghi. mat_na: chỉ đụng các trường này (trường có trong mat_na mà không có trong du_lieu là xoá); moi: doc phải chưa có."""
    w = {'update': {'name': f'{_goc(_so())}/{duong}', 'fields': _dong_goi(du_lieu)['mapValue']['fields']}}
    if mat_na is not None:
        w['updateMask'] = {'fieldPaths': mat_na}
    if moi:
        w['currentDocument'] = {'exists': False}
    return w


def _ghi(lenh: list):
    if lenh:
        _fs('POST', ':commit', json={'writes': lenh})


# ── phiếu ─────────────────────────────────────────────────────────
_NHE = ('ten', 'lop', 'bai', 'ten_bai', 'so_cau', 'mo', 'luc', 'luc_tao', 'v', 'ten_phan', 'clip')


def ds_phieu() -> list:
    """Các phiếu đã đưa lên, mới nhất trước."""
    ra_, trang = [], ''
    while True:
        d = _fs('GET', '/de', params=[('pageSize', 300), *([('pageToken', trang)] if trang else []), *(('mask.fieldPaths', x) for x in _NHE)]) or {}
        ra_ += [{'ma': x['name'].rsplit('/', 1)[1], **_ruot(x)} for x in d.get('documents', [])]
        trang = d.get('nextPageToken')
        if not trang:
            return sorted(ra_, key=lambda x: str(x.get('luc') or ''), reverse=True)


def _gon(s: str) -> str:
    return ' '.join((s or '').lower().split())


def ban_truoc(v: str, ten: str, lop: int, ds: list, ten_phan=()):
    """Phiếu đã đưa lên mà bản đang mở là chính nó, hoặc là bản sửa của nó. Không có → None.
    Chung từ nửa số câu trở lên (tính trên bản nhiều câu hơn: phiếu 28 câu rút từ tài liệu 141 câu không phải bản sửa), hoặc trùng tên."""
    ung = []
    for p in ds:
        s = phieu_web.so_ban(p.get('v') or '', v, p.get('ten_phan') or (), ten_phan)
        if s['giong'] or s['chung'] >= .5 or _gon(p.get('ten')) == _gon(ten) != '' and p.get('lop') == lop:
            ung.append((s['giong'], round(s['chung'], 3), str(p.get('luc_tao') or ''), {**{k: x for k, x in p.items() if k not in ('v', 'ten_phan')}, 'so': s}))
    return max(ung, key=lambda x: x[:3])[3] if ung else None


def clip_cua(doc) -> tuple:
    """Câu nào đã có clip trong kho → ({id câu: mã clip}, {'sua': câu đã sửa đề sau khi làm clip, 'gan': câu có clip cùng lời đề mà hình hay
    đáp án khác, để Thầy chọn}). Không có kho trên máy này → (None, …)."""
    co, nhac = {}, {'sua': [], 'gan': []}
    if K.san_sang():
        return None, nhac

    def khoa(muc):                                         # bản nhập từ PDF hay mất mũi tên vectơ ("lực F"), bản Word thì còn: vẫn là một lời đề
        return K._vt(muc)['de'].replace('\u20d7', '')
    with K.doc_mot_lan(), tempfile.TemporaryDirectory(prefix='kho_clip_') as tmp:
        kho = K.moi_cau()
        theo_ma, theo_de = {q['ma']: q for q in kho}, defaultdict(list)
        for q in kho:
            theo_de[khoa(q)].append(q)
        for sec, q in A._cau_cua(doc, {q.id for s in doc.sections for q in s.questions}) if kho else []:
            e, cu = A._doi(sec, q, tmp), theo_ma.get((q.clip or {}).get('ma'))
            if e.get('loi'):
                continue
            ma, _, gan = A._nhan_ra(q.clip or {}, e, theo_de[khoa(e)], theo_ma)
            if not ma and not e['hinh_bam']:                   # cả đề lẫn phương án như nhau, không hình, đáp số chỉ khác chỗ ghi đơn vị: "1,25" và "1,25 m"
                ma = next((m for m in (x['ma'] for x in gan) if not theo_ma[m].get('hinh') and K.so_sanh(K._vt(theo_ma[m]), K._vt(e))[0] == 'trung'
                           and K.so_dap_an(e['dang'], theo_ma[m]['dap_an'], e['dap_an']) is True), '')
            if ma:
                co[q.id] = ma
            elif cu:
                nhac['sua'].append(A._ten(q))
            elif gan:
                nhac['gan'].append(f"{A._ten(q)} ({gan[0]['ma']})")
    return co, nhac


def doan_bai(doc, cau: list) -> str:
    """Bài trong sách của phiếu: theo các clip đã gắn, không có thì theo tên phiếu."""
    dem = Counter(c['clip'][:7] for c in cau if c['clip'])
    return dem.most_common(1)[0][0] if dem else bai_sgk.doan_bai(doc.title or '', '', doc.title or '', doc.grade or None) or ''


def xem(doc) -> dict:
    """Soát phiếu trước khi đưa lên, không gọi mạng."""
    cua, nhac = clip_cua(doc)
    L = phieu_web.lap_phieu(doc, kem_hinh=False, clip=cua)
    co = link_clip()
    phan = []
    for p in L['phieu']['phan']:
        cau = [L['cau'][c['i']] for c in p['cau']]
        nhan = lambda ds: [f"{'Ví dụ' if c['vd'] else 'Câu'} {c['so']}" for c in ds]
        phan.append({'ten': p['ten'], 'so_cau': len(cau), 'thieu_dap': nhan([c for c in cau if (not c['da'] or '?' in c['da']) and c['dang'] != 'essay']), 'thieu_giai': nhan([c for c in cau if not c['giai']]),
                     'clip': sum(c['clip'] in co for c in cau), 'clip_cho': nhan([c for c in cau if c['clip'] and c['clip'] not in co])})
    return {'phan': phan, 'hinh': L['thieu']['hinh'], 'trong': L['thieu']['trong'], 'so_cau': L['phieu']['so_cau'], 'ten': L['phieu']['ten'], 'lop': L['phieu']['lop'], 'v': L['phieu']['v'], 'ten_phan': L['phieu']['ten_phan'], 'bai': doan_bai(doc, L['cau']), 'clip_sua': nhac['sua'], 'clip_gan': nhac['gan']}


def _ma_moi() -> str:
    for _ in range(20):
        ma = ''.join(secrets.choice(CHU_MA) for _ in range(6))
        if _doc(f'de/{ma}', params={'mask.fieldPaths': 'ten'}) is None:
            return ma
    raise ValueError('Chưa cấp được mã, Thầy bấm lại')


def _muc(p: dict) -> dict:
    return {k: p.get(k) or '' for k in ('ten', 'bai', 'ten_bai')} | {k: p.get(k) or 0 for k in ('lop', 'so_cau')} | {'luc': p.get('luc_tao') or p.get('luc') or ''}


def dua_len(doc, ten: str, bai: str, ma: str = '', trang: dict = None, v: str = '') -> dict:
    """Đưa phiếu lên web. ma rỗng: cấp mã mới; có ma: cập nhật đúng mã đó. trang: {chỉ số câu: số trang giấy}, None thì giữ số trang cũ.
    v: bản in Thầy đang nhìn bảng soát; đề đã đổi sau đó thì không đưa, để không ghi nhầm vào mã của bản cũ.
    → {'ma', 'so_cau', 'hinh': câu có hình hỏng, 'clip': kết quả chép link}"""
    ten = ' '.join((ten or '').split())
    if not ten or len(ten) > 120:
        raise ValueError('Tên phiếu phải có từ 1 tới 120 kí tự')
    if bai and not bai_sgk.tach_ma_bai(bai):
        raise ValueError('Bài trong sách chưa đúng')
    if ma and not MA_RE.fullmatch(ma):
        raise ValueError(f'Mã {ma[:12]} không đúng dạng')
    L = phieu_web.lap_phieu(doc, clip=clip_cua(doc)[0])
    p, cau = L['phieu'], L['cau']
    if not cau:
        raise ValueError('Tài liệu này chưa có câu hỏi nào')
    if v and v != p['v']:
        raise ValueError('Đề vừa đổi sau khi app soát. Thầy đóng hộp này rồi mở lại để xem dòng báo về mã')
    cu = None
    if ma:
        cu = _doc(f'de/{ma}')
        if cu is None:
            raise ValueError(f'Không thấy phiếu {ma} trên web lớp')
    elif p['v'] in _DO:                                     # lần trước có thể đã ghi xong mà mất câu trả lời
        ma = _DO[p['v']]
        cu = _doc(f'de/{ma}')
    muc = [c for h in p['phan'] for c in h['cau']]
    dau = p['v'].split()
    if trang is None and cu:                                # câu y như cũ thì ở trang cũ; câu sửa lỗi gõ thì theo số câu, tờ giấy không đổi
        cu_muc = [c for h in cu.get('phan') or [] for c in h.get('cau') or []]
        tra = {}
        for d, c in zip((cu.get('v') or '').split(), cu_muc):
            if c.get('tr'):
                nhan, de = d.split('.')[:2]
                tra.setdefault(nhan + de, c['tr'])
                tra.setdefault(de, c['tr'])
                tra.setdefault(nhan, c['tr'])
        trang = {c['i']: tra.get(n + d) or tra.get(d) or tra.get(n) for c, (n, d) in zip(muc, (x.split('.')[:2] for x in dau))}
    for c in muc:
        so_trang = {int(a): int(b) for a, b in (trang or {}).items() if b}.get(c['i'])
        if so_trang:
            c['tr'] = so_trang
    luc = time.strftime('%Y-%m-%d %H:%M:%S')
    p.update(ten=ten, bai=bai or '', ten_bai=(lambda b: f"Bài {b['so']}. {b['ten']}" if b.get('so') else b['ten'])(bai_sgk.bai(bai)) if bai else '', luc=luc,
             luc_tao=(cu or {}).get('luc_tao') or luc, mo=(cu or {}).get('mo', True), clip=sum(bool(c['clip']) for c in cau), b=secrets.token_hex(3))
    ma = ma or _ma_moi()
    if cu is None:
        _DO[p['v']] = ma
    lo, nang = [], 0
    for c in cau:
        w = _viet(f"de/{ma}/cau/{p['b']}-{c['i']}", c)
        to = len(json.dumps(w, ensure_ascii=False).encode())
        if lo and (nang + to > LO_TO or len(lo) >= LO_NHIEU):
            _ghi(lo)
            lo, nang = [], 0
        lo.append(w)
        nang += to
    _ghi([*lo, _viet(f'de/{ma}', p, moi=cu is None), *([_viet('de_muc_luc/chung', {'ds': {ma: _muc(p)}}, [f'ds.{_o(ma)}'])] if p['mo'] else [])])
    _DO.pop(p['v'], None)
    try:                                                    # bộ câu cũ không còn ai đọc: xoá không được cũng không sao
        for i in range(0, (cu or {}).get('so_cau') or 0, 400):
            _ghi([{'delete': f"{_goc(_so())}/de/{ma}/cau/{cu['b']}-{j}"} for j in range(i, min(i + 400, cu['so_cau']))] if cu.get('b') else [])
    except ValueError:
        pass
    try:
        clip = chep_clip()
    except ValueError as e:                                 # phiếu đã lên rồi: việc chép link hỏng thì báo riêng
        clip = {'loi': str(e)}
    return {'ma': ma, 'so_cau': len(cau), 'hinh': L['thieu']['hinh'], 'clip': clip}


def khoa(ma: str, mo: bool):
    """Khoá tạm: học sinh không mở được và không thấy trong mục lục; Thầy vẫn xem được."""
    p = _doc(f'de/{ma}', params=[('mask.fieldPaths', x) for x in _NHE]) if MA_RE.fullmatch(ma or '') else None
    if p is None:
        raise ValueError('Không thấy phiếu này trên web lớp')
    _ghi([_viet(f'de/{ma}', {'mo': bool(mo)}, ['mo']), _viet('de_muc_luc/chung', {'ds': {ma: _muc(p)}} if mo else {}, [f'ds.{_o(ma)}'])])


# ── link clip ─────────────────────────────────────────────────────
def link_clip() -> dict:
    """Clip xem được trên YouTube, theo sổ trong kho: {mã clip: {'yt', 'dai', 'ten'}}."""
    if K.san_sang():
        return {}
    ra_ = {}
    with K.doc_mot_lan():
        for q in K.moi_cau():
            y = K.tinh_trang_yt(q['ma'], {})
            k = y['kiem'] or {}
            if y['id'] and not k.get('mat') and not k.get('khong_xem'):
                ra_[q['ma']] = {'yt': y['id'], 'dai': round(y['dai'] or 0), 'ten': K.ten_clip(q, K.doc_kich_ban(q['ma']))}
    return ra_


def chep_clip() -> dict:
    """Chép link YouTube trong kho lên web lớp. → {'them': mã vừa có hay vừa đổi link, 'go': mã vừa gỡ}"""
    if K.san_sang():
        return {'them': [], 'go': []}
    co, kho = link_clip(), {q['ma'] for q in K.moi_cau()}
    them, go, lenh = [], [], []
    for bai in sorted({m[:7] for m in kho}):
        tren = (_doc(f'clip_giai_bai/{bai}') or {}).get('clip') or {}
        doi = {m: x for m, x in co.items() if m[:7] == bai and tren.get(m) != x}
        bo = [m for m in tren if m in kho and m not in co]
        if doi or bo:
            lenh.append(_viet(f'clip_giai_bai/{bai}', {'clip': doi}, [f'clip.{_o(m)}' for m in [*doi, *bo]]))
            them += doi
            go += bo
    _ghi(lenh)
    return {'them': them, 'go': go}


# ── đường dẫn /api/clip/web/… ─────────────────────────────────────
@A.bp.errorhandler(CanDangNhap)
def _loi_phien(e):
    return jsonify({'error': str(e), 'dang_nhap': True}), 401


def _danh_sach() -> dict:
    """Không gọi được web lớp thì vẫn trả lời (kèm 'loi'), để Thầy soát phiếu được."""
    try:
        return {**tinh_trang(), 'ds': ds_phieu() if tinh_trang()['noi'] else []}
    except ValueError as e:
        return {**tinh_trang(), 'ds': [], 'loi': str(e)}


@A.bp.route('/api/clip/web')
def _web():
    return jsonify(_danh_sach())


@A.bp.route('/api/clip/web/vao', methods=['POST'])
def _web_vao():
    d = request.get_json(force=True)
    return jsonify(vao(d.get('email') or '', d.get('mat_khau') or '', d.get('dia_chi') or ''))


@A.bp.route('/api/clip/web/ra', methods=['POST'])
def _web_ra():
    ra()
    return jsonify(tinh_trang())


@A.bp.route('/api/clip/web/xem', methods=['POST'])
def _web_xem():
    """{'document', 'ten'} → bảng soát từng phần + bản đã in gần nhất (nếu đã nối web lớp)."""
    d = request.get_json(force=True)
    x = xem(Document.from_dict(d['document']))
    t = _danh_sach()
    truoc = ban_truoc(x['v'], d.get('ten') or x['ten'], x['lop'], t['ds'], x['ten_phan']) if x['so_cau'] else None
    for p in t['ds']:
        p.pop('v', None)
        p.pop('ten_phan', None)
    return jsonify({**t, 'xem': x, 'truoc': truoc})


@A.bp.route('/api/clip/web/dua', methods=['POST'])
def _web_dua():
    d = request.get_json(force=True)
    if not _KHOA.acquire(blocking=False):
        raise ValueError('App đang đưa một phiếu lên, Thầy đợi xong rồi bấm tiếp')
    try:
        return jsonify(dua_len(Document.from_dict(d['document']), d.get('ten') or '', d.get('bai') or '', d.get('ma') or '', d.get('trang'), d.get('v') or ''))
    finally:
        _KHOA.release()


@A.bp.route('/api/clip/web/khoa', methods=['POST'])
def _web_khoa_phieu():
    d = request.get_json(force=True)
    khoa(d.get('ma') or '', bool(d.get('mo')))
    return jsonify({'ok': True})


@A.bp.route('/api/clip/web/clip', methods=['POST'])
def _web_clip():
    return jsonify(chep_clip())


@A.bp.route('/api/clip/web/trang', methods=['POST'])
def _web_trang():
    """Bản in (PDF, hoặc Word thì máy tự đổi sang PDF) → câu nào ở trang nào."""
    request.max_form_memory_size = 50_000_000                # mặc định của Flask là 500 KB cho phần chữ: tài liệu dài bị từ chối
    f, doc = request.files.get('tep'), Document.from_dict(json.loads(request.form.get('document') or '{}'))
    duoi = os.path.splitext(f.filename or '')[1].lower() if f else ''
    if duoi not in ('.pdf', '.docx'):
        raise ValueError('Thầy chọn tệp PDF hoặc Word (.docx) của bản in')
    with tempfile.TemporaryDirectory(prefix='ban_in_', ignore_cleanup_errors=True) as tmp:
        tep = os.path.join(tmp, 'ban_in' + duoi)
        f.save(tep)
        cau = phieu_web.lap_phieu(doc, kem_hinh=False)['cau']
        try:
            if duoi == '.docx':
                from tai_lieu.xuat_pdf import xuat_pdf
                if not xuat_pdf(tep, os.path.join(tmp, 'ban_in.pdf'))['ok']:
                    raise ValueError('Chưa đổi được tệp Word sang PDF, Thầy lưu bản in thành PDF rồi chọn lại')
                tep = os.path.join(tmp, 'ban_in.pdf')
            return jsonify(phieu_web.trang_cua_cau(tep, cau))
        except ValueError:
            raise
        except Exception as e:                              # noqa: BLE001  tệp 0 byte, chép dở, không phải PDF
            raise ValueError('Không mở được tệp này, có thể tệp hỏng hoặc chép dở. Thầy lưu lại bản in rồi chọn lại') from e


def _anh():
    ma = request.args.get('ma') or ''
    if not MA_RE.fullmatch(ma):
        raise ValueError('Mã phiếu không đúng dạng')
    return ma_qr.anh(f"{tinh_trang()['dia_chi']}/de/{ma}", ma, float(request.args.get('cm') or 3))


@A.bp.route('/api/clip/web/qr.png')
def _web_qr():
    import io
    return send_file(io.BytesIO(ma_qr.png(_anh())), mimetype='image/png', as_attachment=bool(request.args.get('tai')), download_name=f"QR {request.args['ma']}.png")


@A.bp.route('/api/clip/web/chep', methods=['POST'])
def _web_chep():
    ma_qr.chep(_anh())
    return jsonify({'ok': True})
