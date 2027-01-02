# -*- coding: utf-8 -*-
"""Phiếu bài tập → bản chụp cho trang học sinh https://<web lớp>/de/<mã> (Giai đoạn 5 của clip giải bài).

lap_phieu(doc) là hàm thuần: không gọi mạng, không sửa tài liệu. Trả về đúng hình dạng trang /de đọc (Firestore: mảng không lồng
mảng, mỗi doc dưới 1 MB):
  phieu = {'ten', 'lop', 'so_cau', 'v', 'phan': [{'ten', 'cau': [{'i', 'so', 'vd', 'dang', 'da', 'clip', 'tr'}]}]}  → doc de/{mã}
          (v: dấu nhận từng câu, để so bản in này với bản in khác; tr: số trang giấy, do them_trang ghi, có thể thiếu)
  cau   = [{'i', 'so', 'vd', 'dang', 'phan', 'chung', 'hinh_chung', 'de', 'hinh', 'pa': [{'chu', 'hinh'}], 'dung', 'da', 'giai', 'hinh_giai', 'clip'}]
                                                                                                                  → doc de/{mã}/cau/{i}
  thieu = {'dap_an': [nhãn câu…], 'loi_giai': […], 'hinh': […], 'trong': [câu chưa gõ gì, không đưa lên]}                                                 → để Thầy soát trước khi đưa lên
Quy tắc:
  - Số câu là số IN TRÊN PHIẾU (Question.number), không đánh lại như Azota: học sinh tìm theo tờ giấy đang cầm.
  - Đáp án lấy cùng một chỗ với Xuất Azota (Thầy thắng AI, không đoán); chưa có thì để trống và báo, không lấy bừa.
  - Công thức đi qua prepare_word_math như bản in, trang học sinh vẽ bằng KaTeX.
  - Phiếu chỉ giữ MÃ clip; link YouTube nằm ở doc clip_giai_bai/{bài} nên đăng lại clip không phải sửa phiếu.
  - MỖI BẢN IN MỘT MÃ (Thầy chốt 01/01/2027): so_ban nói bản đang mở khác bản đã in chỗ nào. Khác số câu, đề, phương án, hình, thứ
    tự là bản in khác. Đáp án, lời giải, clip, số trang, tên phiếu không in trên tờ của học sinh: sửa thì cập nhật đúng mã cũ."""
import base64
import hashlib
import io
import json
import os
import re
import shutil
import tempfile
from collections import Counter
from difflib import SequenceMatcher

from core.latex_normalize import prepare_word_math

RONG_HINH = 1100                     # điểm ảnh: đủ nét trên điện thoại, kể cả khi phóng to gấp đôi
_NHAN_THUA = re.compile(r'^\s*\(?[E-He-h]\s*[.)]\s*')            # nhãn của phương án thứ năm trở đi
MAX_CAU = 950_000                    # byte; Firestore nhận tối đa 1 MiB một doc


def _hinh(im, tmp: str, hong: list, rong: int = RONG_HINH, net: bool = True) -> str:
    """Hình của tài liệu → data URL WebP (chọn bản nhỏ hơn giữa nén không mất nét và nén thường; net=False: chỉ nén thường, nhỏ hơn)."""
    from PIL import Image
    from core.exporter import IMG_DIR, _raster_path
    try:
        with Image.open(_raster_path(os.path.join(IMG_DIR, im.filename or '?'), tmp)) as a:
            a = a.convert('RGBA')
    except Exception:                                                # noqa: BLE001  tệp mất, tệp cụt: báo câu nào, không bỏ dở cả phiếu
        hong.append(im.filename or '?')
        return ''
    nen = Image.new('RGB', a.size, 'white')
    nen.paste(a, mask=a.getchannel('A'))
    if nen.width > rong:
        nen = nen.resize((rong, max(1, round(nen.height * rong / nen.width))), Image.LANCZOS)
    ban = []
    for kieu in ({'lossless': True}, {'quality': 82}) if net else ({'quality': 60},):
        b = io.BytesIO()
        nen.save(b, 'WEBP', method=6, **kieu)
        ban.append(b.getvalue())
    return 'data:image/webp;base64,' + base64.b64encode(min(ban, key=len)).decode()


def _nang(c: dict) -> int:
    return len(json.dumps(c, ensure_ascii=False).encode())


def _chu(s: str) -> str:
    return prepare_word_math((s or '').strip()).strip()


def _dap_an(it) -> tuple:
    """→ (chữ in ở ô đáp án, [đúng/sai từng ý] hoặc None)."""
    from core.azota_export import tf_str
    a = it['answer']
    if it['kind'] == 'tf':
        a = (list(a or []) + [None] * 4)[:len(it['items']) or 4]      # bốn nhận định còn nằm trong đề thì vẫn đủ bốn kết luận
        return ('' if all(v is None for v in a) else tf_str(a)), a
    if it['kind'] == 'essay':
        return _dap_luan(it['q']), None
    return a or '', None


_NHAN_SO = re.compile(r'đáp\s*số\s*[:=]', re.I)
_NHAN_Y = re.compile(r'(?:^|\n)[\s*]*([a-h])\s*[).]')


def _dap_luan(q) -> str:
    """Đáp số của bài tự luận. Bài nhiều ý thì ghi đủ từng ý ("a) 5; b) 10"); thiếu hay chưa rõ một ý thì để trống, trang học sinh ghi
    "xem bài": không lấy đáp số của ý cuối làm đáp số cả bài."""
    from core.kho_clip import _dap_so
    giai, y = q.ai_solution or '', sum(bool((x or '').strip()) for x in q.sub_items or [])
    moc = list(_NHAN_SO.finditer(giai))
    if len(moc) < 2 and y < 2:
        d = _dap_so(giai)
        return '' if d == '?' else d
    so, nhan, dau = [], [], 0
    for k, m in enumerate(moc):
        cuoi = giai.find('\n', m.end())
        cuoi = min(x for x in (cuoi if cuoi >= 0 else len(giai), moc[k + 1].start() if k + 1 < len(moc) else len(giai)))
        doan, dau = giai[dau:cuoi], cuoi
        so.append(_dap_so(doan))
        nhan.append((_NHAN_Y.findall(doan) or [''])[-1])
    if not all(x and x != '?' for x in so) or y >= 2 and len(so) != y:
        return ''
    if len(set(nhan)) == len(nhan) and all(nhan):
        so = [f'{n}) {x}' for n, x in zip(nhan, so)]
    elif any(nhan):                                                  # ý có nhãn ý không: không rõ số nào của ý nào
        return ''
    ra = '; '.join(so)
    return ra if len(ra) <= 48 else ''


def _bam(x, n: int) -> str:
    return hashlib.sha1(json.dumps(x, ensure_ascii=False).encode()).hexdigest()[:n]


def _dau(it, q, k: int, da: str, dan=('', ())) -> str:
    """Dấu nhận một câu như in trên phiếu: '<phần><c|v><số>.<băm đề, phương án, hình>.<băm đáp án>'. Cách gõ công thức, dấu cách khác nhau thì vẫn
    một dấu. dan = (lời dẫn, hình) của phần: câu đầu phần mang thêm mẩu thứ tư, vì đổi "lấy g = 10" ở lời dẫn cũng là bản in khác."""
    from core.exporter import IMG_DIR
    from core.kho_clip import _chuan, chu_phang

    def anh(ds):
        ra = []
        for im in ds or []:
            try:
                with open(os.path.join(IMG_DIR, im.filename or ''), 'rb') as f:
                    ra.append(hashlib.sha1(f.read()).hexdigest())
            except OSError:
                ra.append('')
        return ra

    def bam(cho):                                                    # hình nằm ở đâu cũng tính, không chỉ hình nào
        return _bam([[''.join(_chuan(chu_phang(x or ''))), anh(ds)] for x, ds in cho], 8)
    de = bam([(it['ctx'], it['ctx_imgs']), (it['text'], q.images), *it['items']])
    return f"{k}{'v' if q.kind == 'vi_du' else 'c'}{q.number}.{de}.{_bam(da, 4)}" + ('.' + bam([dan]) if (dan[0] or '').strip() or dan[1] else '')


# Câu tự luận chia bốn trường hợp a)–d) ("Viết phương trình dao động nếu lúc t = 0: a) …"): lệnh nằm ở thân đề, không phải câu Đúng – Sai
_LENH_DE = re.compile(r'(?:^|[.;:\n])\W*(?:hãy\s+)?(?:viết|tính(?!\s*chất)|tìm|xác định|vẽ|lập|biểu diễn|so sánh|giải thích|chứng minh|nêu)\b', re.I)
_NOI_DS = re.compile(r'\bđúng\b|\bsai\b|phát biểu|nhận định|mệnh đề', re.I)


def _dang(sec, q):
    """Dạng của TỪNG câu, không theo đa số câu của phần: phần "Bài tập" hay lẫn trắc nghiệm, Đúng – Sai, tự luận. None: đoạn lý thuyết thuần."""
    from core.azota_export import kind_for_level
    from core.importer import split_options_from_text
    de, pa = split_options_from_text(q.text, q.options)
    loai, co = kind_for_level(sec, q), len(pa)
    y = sum(bool((x or '').strip()) for x in q.sub_items or [])
    if loai in ('essay', 'short') and co >= 2 or loai == 'tf' and co >= 2 and not y and all(re.match(r'[\s(*]*[A-D][\s*]*[.):]', x) for x in pa):
        return 'mcq'
    if loai == 'tf' and sec.type != 'dung_sai' and _LENH_DE.search(de or '') and not _NOI_DS.search(de or ''):
        return 'essay'
    return 'tf' if loai == 'mcq' and co < 2 and y == 4 else loai


def _giai(q) -> str:
    """Lời giải của câu; dòng giữ chỗ "AI không giải được" không phải lời giải."""
    s = (q.ai_solution or '').strip()
    return '' if s.startswith('[AI không giải được') else _chu(s)


def _trong(q) -> bool:
    """Câu chưa gõ gì (bấm nhầm nút Thêm câu): tờ giấy không có, học sinh bấm vào chỉ thấy trang trắng."""
    chu = [re.sub(r'^\s*\(?[A-Da-d]\s*[).:]\s*', '', str(x or '')) for x in [*(q.options or []), *(q.sub_items or [])]]
    return not (any(x.strip() for x in [q.text or '', q.shared_context or '', q.ai_solution or '', *chu])
                or q.images or q.shared_images or any(q.option_images or []))


def lap_phieu(doc, kem_hinh: bool = True, clip: dict = None) -> dict:
    """kem_hinh=False: bản nhanh để soát và so bản in, không nén hình. clip: {id câu: mã clip} do web_lop nhận ra trong kho; None thì lấy mã ghi ở câu."""
    from core.azota_export import _plan_question, _section_kind, PART_NAME
    from core.exporter import IMG_DIR
    phan, cau, thieu, dau = [], [], {'dap_an': [], 'loi_giai': [], 'hinh': [], 'trong': []}, []
    tmp = tempfile.mkdtemp(prefix='phieu_web_')
    try:
        for sec in doc.sections:
            loai_phan, muc = _section_kind(sec), []
            for q in sec.questions:
                if _trong(q):
                    thieu['trong'].append(f"Câu {q.number}" + (f' ({_rut(sec.label)})' if sec.label else ''))
                    continue
                loai = _dang(sec, q)
                if loai is None:                                   # đoạn lý thuyết thuần: không có gì để tra đáp án
                    continue
                it = _plan_question(sec, q, loai, q.number, co_muc=False)
                da, dung = _dap_an(it)
                vd, hong, i = q.kind == 'vi_du', [], len(cau)
                ten = f"{'Ví dụ' if vd else 'Câu'} {q.number}"

                def hinh(ds, **kieu):
                    if not kem_hinh:
                        hong.extend(im.filename or '?' for im in ds or [] if not (im.filename and os.path.isfile(os.path.join(IMG_DIR, im.filename))))
                        return []
                    return [x for x in (_hinh(im, tmp, hong, **kieu) for im in ds or []) if x]

                def cac_hinh(**kieu):
                    return {'hinh_chung': hinh(it['ctx_imgs'], **kieu), 'hinh': hinh(q.images, **kieu), 'hinh_giai': hinh(q.solution_images, **kieu),
                            'pa': [{'chu': _chu(_NHAN_THUA.sub('', x) if j > 3 else x), 'hinh': hinh(ds, **kieu)} for j, (x, ds) in enumerate(it['items'])]}

                c = {'i': i, 'so': q.number, 'vd': vd, 'dang': loai, 'phan': len(phan), 'da': da, 'clip': (q.clip or {}).get('ma') or '' if clip is None else clip.get(q.id, ''),
                     'chung': _chu(it['ctx']), 'de': _chu(it['text']), 'giai': _giai(q), **cac_hinh()}
                if dung:
                    c['dung'] = dung
                for rong, net in ((900, False), (600, False)):     # câu nhiều hình lớn: nén thêm cho vừa một doc
                    if _nang(c) <= MAX_CAU:
                        break
                    hong.clear()
                    c.update(cac_hinh(rong=rong, net=net))
                if _nang(c) > MAX_CAU:
                    raise ValueError(f'{ten}: hình quá nặng, Thầy bớt hình hoặc thu nhỏ hình ở câu này')
                cau.append(c)
                dau.append(_dau(it, q, len(phan), da, ('', ()) if muc else (sec.intro, sec.images)))
                muc.append({k: c[k] for k in ('i', 'so', 'vd', 'dang', 'da', 'clip')})
                noi = f"{ten} ({sec.label})" if sec.label else ten
                if not da or '?' in da:
                    if loai != 'essay':                            # câu tự luận không có đáp số ngắn là chuyện thường
                        thieu['dap_an'].append(noi)
                if not c['giai']:
                    thieu['loi_giai'].append(noi)
                if hong:
                    thieu['hinh'].append(noi)
            if muc:
                phan.append({'ten': (sec.label or PART_NAME.get(loai_phan) or 'Câu hỏi').strip(), 'cau': muc})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {'phieu': {'ten': (doc.title or '').strip(), 'lop': doc.grade or 0, 'so_cau': len(cau), 'v': ' '.join(dau), 'ten_phan': [_rut(h['ten']) for h in phan], 'phan': phan}, 'cau': cau, 'thieu': thieu}


# ── So hai bản in ─────────────────────────────────────────────────
def _rut(s: str, dai: int = 26) -> str:
    s = ' '.join(re.sub(r'[*$]', '', s or '').split())
    return s if len(s) <= dai else s[:dai].rsplit(' ', 1)[0].rstrip(' ,.;:–-') + '…'


def _tach_dau(v: str) -> list:
    ra = []
    for x in (v or '').split():
        m = re.fullmatch(r'(\d+)([cv])(-?\d+)\.(\w+)\.(\w+)(?:\.(\w+))?', x)
        if m:
            ra.append({'k': int(m[1]), 'nhan': m[2] + m[3], 'de': m[4], 'da': m[5], 'dan': m[6] or ''})
    return ra


def _ke(ds: list, toi_da: int = 6) -> str:
    return ', '.join(ds[:toi_da]) + (f' và {len(ds) - toi_da} câu nữa' if len(ds) > toi_da else '')


def so_ban(cu: str, moi: str, phan_cu=(), phan_moi=()) -> dict:
    """So hai bản in qua trường v của phiếu; phan_cu, phan_moi: tên các phần (ten_phan) để nói câu nào. → {'giong': in ra như nhau, 'chung': tỉ lệ câu có ở cả hai bản (trên bản nhiều câu hơn),
    'khac': ['thêm Câu 12, Câu 13', 'sửa đề Câu 5', …], 'dap': 'Câu 7' (câu chỉ đổi đáp án; không có thì '')}."""
    a, b = _tach_dau(cu), _tach_dau(moi)
    dem = Counter(x['de'] for x in a) & Counter(x['de'] for x in b)

    def ten(x, ds):                                                # hai phần cùng có Câu 1 thì nói rõ phần nào
        t, p = ('Ví dụ ' if x['nhan'][0] == 'v' else 'Câu ') + x['nhan'][1:], phan_cu if ds is a else phan_moi
        return t + (f" ({p[x['k']] if x['k'] < len(p) and p[x['k']] else 'phần ' + str(x['k'] + 1)})" if sum(y['nhan'] == x['nhan'] for y in ds) > 1 else '')

    them, bo, sua, dap, doi = [], [], [], [], []
    for viec, i1, i2, j1, j2 in SequenceMatcher(None, [x['de'] for x in a], [x['de'] for x in b], autojunk=False).get_opcodes():
        if viec == 'equal':
            for x, y in zip(a[i1:i2], b[j1:j2]):
                if x['nhan'] != y['nhan']:
                    doi.append(y)
                if x['da'] != y['da']:
                    dap.append(ten(y, b))
            continue
        cu_, moi_ = a[i1:i2], b[j1:j2]
        cap = set()                                                # cùng số ở cùng chỗ: câu sửa đề. Ghép trong cùng một phần trước, còn lại mới ghép theo số
        for khoa in (lambda x, p: (x['nhan'], p[x['k']] if x['k'] < len(p) else x['k']), lambda x, p: x['nhan']):
            con = [x for x in cu_ if id(x) not in cap]
            for y in moi_:
                x = next((x for x in con if khoa(x, phan_cu) == khoa(y, phan_moi)), None) if id(y) not in cap else None
                if x:
                    con.remove(x)
                    cap |= {id(x), id(y)}
        sua += [ten(y, b) for y in moi_ if id(y) in cap]
        them += [y for y in moi_ if id(y) not in cap]
        bo += [x for x in cu_ if id(x) not in cap]
    chuyen = Counter(x['de'] for x in them) & Counter(x['de'] for x in bo)      # bỏ chỗ này, thêm chỗ kia: chỉ là đổi chỗ
    con, cho = chuyen.copy(), []
    for x in them[:]:
        if con[x['de']]:
            con[x['de']] -= 1
            them.remove(x)
            cho.append(ten(x, b))
    for x in bo[:]:
        if chuyen[x['de']]:
            chuyen[x['de']] -= 1
            bo.remove(x)
    khac = [f'{chu} {_ke(ds)}' for chu, ds in (('thêm', [ten(x, b) for x in them]), ('bỏ', [ten(x, a) for x in bo]), ('sửa đề', sua), ('đổi chỗ', cho)) if ds]
    dan = [[next((x['dan'] for x in ds if x['k'] == k), '') for k in sorted({x['k'] for x in ds})] for ds in (a, b)]
    if dan[0] != dan[1] and (len(dan[0]) == len(dan[1]) or Counter(filter(None, dan[0])) != Counter(filter(None, dan[1]))):
        khac.append('sửa lời dẫn ' + (_ke([phan_moi[k] if k < len(phan_moi) and phan_moi[k] else f'phần {k + 1}' for k, (x, y) in enumerate(zip(*dan)) if x != y]) if len(dan[0]) == len(dan[1]) else 'của phần'))
    if doi:
        khac.append(f"đổi số {ten(doi[0], b)}" if len(doi) == 1 else f"đổi số {len(doi)} câu, từ {ten(doi[0], b)} tới {ten(doi[-1], b)}")
    return {'giong': bool(b) and not khac and len(a) == len(b), 'chung': sum(dem.values()) / max(1, len(a), len(b)), 'khac': khac, 'dap': _ke(dap)}


# ── Câu nào in ở trang giấy nào ───────────────────────────────────
_MOC_RE = re.compile(r'^\W*(câu\s*hỏi|câu|bài\s*tập|bài|ví\s*dụ|vd|minh\s*ho[ạa]|minh\s*họa)\s*(\d{1,3})(?!\d)', re.I)
_SO_TRAN_RE = re.compile(r'^\W*(\d{1,3})\s*[.)]\s+\S')


def _chi_chu(s: str) -> str:
    return re.sub(r'[\W\d_]+', '', re.sub(r'\$[^$]*\$', ' ', s or '')).lower()


def trang_cua_cau(pdf: str, cau: list, trang_dau: int = 1) -> dict:
    """Bản in (PDF có lớp chữ) → {'trang': {i: số trang giấy}, 'thieu': [nhãn câu chưa rõ trang], 'so_trang': n}.
    Dò các dòng mở câu ("Câu 5.", "Ví dụ 2:", "12.") rồi ghép theo thứ tự với các câu của phiếu, ưu tiên chỗ có chữ giống đề. Chữ của đề
    không khớp (chọn nhầm tệp, mã đề đã đảo câu) thì báo, không đoán."""
    import fitz
    from core.chu_viet import nfc
    from core.figure_rules import page_rows
    moc = []                                                         # (trang, 'v' | 'c' | '', số, chữ theo sau)
    with fitz.open(pdf) as d:
        if d.needs_pass:
            raise ValueError('Tệp PDF này có mật khẩu, Thầy lưu lại một bản không mật khẩu')
        n = len(d)
        for t, page in enumerate(d):
            hang = [nfc(r['text']) for r in page_rows(page)]
            for j, h in enumerate(hang):
                m, s = _MOC_RE.match(h), _SO_TRAN_RE.match(h)
                if m:
                    loai = 'v' if m[1].lower().startswith(('ví', 'vd', 'minh')) else 'c'
                    moc.append((t, loai, int(m[2]), _chi_chu(h[m.end():] + ' ' + ' '.join(hang[j + 1:j + 3]))[:60]))
                elif s:
                    moc.append((t, '', int(s[1]), _chi_chu(h[s.start(1):] + ' ' + ' '.join(hang[j + 1:j + 3]))[:60]))
    de = [_chi_chu(c['de'])[:40] for c in cau]

    def diem(i, k):
        c, (_, loai, so, chu) = cau[i], moc[k]
        if so != c['so'] or loai and loai != ('v' if c['vd'] else 'c'):
            return 0
        g = SequenceMatcher(None, de[i], chu[:len(de[i]) + 12], autojunk=False).find_longest_match().size / max(8, min(24, len(de[i]))) if de[i] else 0
        giong[i, k] = min(1, g)
        return (1 if loai else .2) + 3 * giong[i, k]

    A, B = len(cau), len(moc)
    bang = [[0.0] * (B + 1) for _ in range(A + 1)]
    gia, giong = {}, {}
    for i in range(A - 1, -1, -1):
        for k in range(B - 1, -1, -1):
            x = diem(i, k)
            if x:
                gia[i, k] = x
            bang[i][k] = max(bang[i + 1][k], bang[i][k + 1], x + bang[i + 1][k + 1] if x else 0)
    trang, i, k, khop = {}, 0, 0, []
    while i < A and k < B:
        x = gia.get((i, k), 0)
        if x and bang[i][k] == x + bang[i + 1][k + 1]:
            trang[cau[i]['i']] = moc[k][0] + trang_dau
            khop += [giong[i, k] >= .7] if len(de[i]) >= 8 else []
            i, k = i + 1, k + 1
        elif bang[i][k] == bang[i + 1][k]:
            i += 1
        else:
            k += 1
    if len(khop) >= 3 and sum(khop) < .6 * len(khop):               # đo trên tệp thật: đúng bản in 99–100 %, mã đề đảo câu dưới 45 %, phiếu khác 0 %
        raise ValueError('Tệp này không giống bản in của phiếu đang mở (chữ của đề không khớp), Thầy chọn lại tệp')
    thieu = []
    for j, c in enumerate(cau):
        if c['i'] in trang:
            continue
        truoc = next((trang[x['i']] for x in reversed(cau[:j]) if x['i'] in trang), None)
        sau = next((trang[x['i']] for x in cau[j + 1:] if x['i'] in trang), None)
        if truoc is not None and truoc == sau:                       # hai câu kề bên cùng trang thì câu này cũng ở trang đó
            trang[c['i']] = truoc
        else:
            thieu.append(f"{'Ví dụ' if c['vd'] else 'Câu'} {c['so']}")
    return {'trang': trang, 'thieu': thieu, 'so_trang': n}
