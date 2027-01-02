"""
Xuất đề ĐÃ GIẢI ra FORM AZOTA — theo skill de-azota của Thầy (script mẫu azota_build.py /
azota_check.py, đối chiếu đề thật đã tải lên Azota De_GK1_VL10_De2_Azota.docx).

  SỞ GIÁO DỤC VÀ ĐÀO TẠO TP. HỒ CHÍ MINH          ← đoạn căn giữa, chữ thường
  TRƯỜNG THPT HÀ HUY TẬP                          ← in đậm; KHÔNG bảng / logo
  ĐỀ KIỂM TRA …                                   ← in đậm 13pt
  PHẦN I: TRẮC NGHIỆM NHIỀU PHƯƠNG ÁN LỰA CHỌN    ← số La Mã theo thứ tự xuất hiện
  Câu 1. …                                        ← đánh lại từ 1 mỗi phần
  A. …          *B. …                             ← 4 / 2 / 1 phương án mỗi dòng (tab)
  Lời giải: …
  PHẦN II … *a) … / b) …                          ← ý Đúng có *, ý Sai không đánh dấu
  PHẦN III … Lời giải: … / Đáp án: 1,9            ← ≤ 4 ký tự, dấu phẩy thập phân
  Hết                                             + chân trang "Trang X/Y"

Khác skill: nguồn là tài liệu trong app (công thức LaTeX), không phải .docx gốc →
công thức ghi $...$ như đường Xuất Word (Thầy chạy AIOMT rồi mới tải lên Azota).

Đáp án: Thầy chọn tay (q.correct_answer) THẮNG lời giải AI. Không xác định được →
không đánh dấu + ghi chú, KHÔNG đoán. q.correct_answer theo dạng câu:
  trắc nghiệm 'B' · đúng/sai 'ĐSĐ?' (? = theo lời giải AI) · trả lời ngắn '1,9'.
Trả lời ngắn: Azota chỉ nhận số nguyên, số thập phân → đáp số 20π, 1/3 được đổi ra số (core/dap_so.py).
"""
import os
import re
import shutil
import tempfile

from core.dap_so import chot, doc_dap_so, norm_num as _norm_num
from core.document_model import Document
from core.exporter import (IMG_DIR, _add_md_runs, _anh_bang, _khoi_phuong_an, _tach_bang_dai, chia_dam, du_dam,
                           _raster_path, _opt_images_for)
from core.latex_normalize import bo_dieu_khien, viet_hoa

FONT = 'Times New Roman'
TEXT_W = 17.5                         # A4 21 cm − lề trái 2 − lề phải 1,5
ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII']
DEFAULT_HEADER = ['SỞ GIÁO DỤC VÀ ĐÀO TẠO TP. HỒ CHÍ MINH', 'TRƯỜNG THPT HÀ HUY TẬP']
PART_NAME = {'mcq': 'TRẮC NGHIỆM NHIỀU PHƯƠNG ÁN LỰA CHỌN', 'tf': 'TRẮC NGHIỆM ĐÚNG SAI',
             'short': 'TRẮC NGHIỆM TRẢ LỜI NGẮN', 'essay': 'TỰ LUẬN'}
KIND_LABEL = {'mcq': 'Nhiều lựa chọn', 'tf': 'Đúng/Sai', 'short': 'Trả lời ngắn', 'essay': 'Tự luận'}
_SECTION_KIND = {'trac_nghiem_lua_chon': 'mcq', 'dung_sai': 'tf',
                 'tra_loi_ngan': 'short', 'tu_luan': 'essay'}
MCQ_LABELS, TF_LABELS = ['A.', 'B.', 'C.', 'D.'], ['a)', 'b)', 'c)', 'd)']

# Nhãn sẵn có ở đầu phương án / ý: "A. ", "**B.** ", "(C) ", "d) "
_LABEL_RE = re.compile(r'^\s*\*{0,2}\(?\s*([A-Da-d])\s*\*{0,2}\s*\\?[.):]\*{0,2}\s*')
# "Câu 3:", "Câu 3 (TH).", "**Bài 2.**" ở đầu đề — app tự ghi "Câu n."
_Q_PFX = re.compile(r'^\s*\*{0,2}(?:câu|bài)\s*\d+\s*(?:\((?:NB|TH|VD|VDC|NB-TH)\))?'
                    r'\s*[.:)]?\s*\*{0,2}\s*', re.I)
# Nhãn mức độ có sẵn trong đề gốc: "Câu 3 (TH).", hoặc "(TH). …" khi bộ nhập đề đã bỏ chữ
# "Câu 3" — giữ riêng làm NHÃN GỐC để đối chiếu (R13), không đưa vào đề / không gửi AI
_SRC_LV = re.compile(r'^\s*\*{0,2}(?:(?:câu|bài)\s*\d+\s*)?\(\s*(NB|TH|VD|VDC|NB-TH)\s*\)'
                     r'\s*[.:)]?\s*\*{0,2}\s*', re.I)
# Dòng mở đầu bằng nhãn phương án / ý, "Câu n", "PHẦN", "Đáp án:", "Lời giải" — Azota
# sẽ hiểu nhầm cấu trúc → nối vào dòng trước (chỉ đổi chỗ xuống dòng, không đổi chữ)
_RISKY_LINE = re.compile(r'^\s*\*{0,3}\s*(?:\(?[A-Da-d]\s*\*{0,2}\s*(?:\)|\.(?!\d))|câu\s*\d+\s*[.:]'
                         r'|ph[ầa]n\s+[ivx]+\b|đáp\s*án\s*:|lời\s*giải)', re.I)
_MATH_SPLIT = re.compile(r'(\$\$[^$]+?\$\$|\$[^$\n]+?\$)')

# Đáp án đọc từ lời giải AI (lấy lần xuất hiện CUỐI = câu kết luận)
_MC_AI = re.compile(r'(?i:ch[oọ]n|đáp\s*án(?:\s*đúng)?(?:\s*là)?)\s*(?i:phương\s*án|đáp\s*án|câu)?'
                    r'\s*[:\-–]?\s*\**\s*\(?\s*([A-D])\b')
# "Sai số" là thuật ngữ đo lường, không phải kết luận Sai
_TF_AI = re.compile(r'(?<!\w)([a-d])\s*\)?\s*[:\-–]?\s*\**\s*'
                    r'((?i:đúng(?!\w)|sai(?!\w)(?!\s+số))|Đ(?!\w)|S(?!\w))')
_SHORT_OK = re.compile(r'-?\d+(?:,\d+)?')


# ── đáp án ────────────────────────────────────────────────────────

def ai_mcq(sol: str) -> str:
    found = _MC_AI.findall(sol or '')
    return found[-1] if found else ''


def ai_tf(sol: str) -> list:
    res = [None] * 4
    for m in _TF_AI.finditer(sol or ''):
        res['abcd'.index(m.group(1))] = m.group(2)[0].lower() == 'đ'
    return res


def ai_short(sol: str) -> tuple:
    """→ (con số lời giải ghi, còn phải đổi hay không). Đáp số còn π, căn, phân số, a.10^n, câu chữ → cờ True: không được
    lấy làm đáp án, dùng dap_so_ngan() để đổi. Dạng a.10^n vẫn trả phần a."""
    d = doc_dap_so(sol)
    if not d:
        return '', False
    if d.kieu == 'thang':
        return d.so, False
    return _norm_num(d.kh[0]) if d.kh else '', True


def dap_so_ngan(sol: str, de: str = '') -> tuple:
    """Đáp án Azota của câu trả lời ngắn: số nguyên hoặc số thập phân (core/dap_so.py) → (đáp án, [ghi chú])."""
    d = doc_dap_so(sol)
    if not d:
        return '', []
    (so, nhac), chu = d.xet(de), _gon_dap_so(d.chu)
    if not so:
        return '', [f'đáp số "{chu}" chưa phải một con số: nhập đáp án ở bảng này, hoặc bấm Giải lại câu này']
    if so != d.so:
        nhac = f'lời giải ra {chu}, app đổi thành {so}' + (f' ({nhac})' if nhac else ' (làm tròn theo đề)' if d.kieu == 'thang' else '')
    return so, [x for x in (nhac, *d.ghi) if x]


def _gon_dap_so(s: str) -> str:
    from core.latex_normalize import latex_to_plain
    s = re.sub(r'\^\s*([-−–]?\d{2,})', r'^{\1}', s)        # 10^23 viết không ngoặc: cả 23 là số mũ
    s = re.sub(r'\s+', ' ', latex_to_plain(s).replace('$', '').replace('**', '')).strip(' .;')
    return s if len(s) <= 60 else s[:59].rstrip() + '…'


def manual_tf(s: str):
    """'ĐSĐS' / 'Đ,S,?,S' → [True, False, None, False]; sai dạng → None."""
    t = re.sub(r'[\s,;/|\-]', '', s or '')
    if not re.fullmatch(r'[ĐđDdSs?]{4}', t):
        return None
    return [None if c == '?' else c in 'ĐđDd' for c in t]


def tf_str(vals) -> str:
    return ''.join('?' if v is None else ('Đ' if v else 'S') for v in vals)


# ── lập "kế hoạch" đề (thuần, không ghi file) ──────────────────────

def _section_kind(sec):
    if sec.is_theory or sec.type == 'ly_thuyet' or not sec.questions:
        return None
    if sec.type in _SECTION_KIND:
        return _SECTION_KIND[sec.type]
    from core.importer import split_options_from_text
    n = len(sec.questions)
    n_opt = sum(len(split_options_from_text(q.text, q.options)[1]) >= 2 for q in sec.questions)
    n_sub = sum(len(q.sub_items) >= 2 for q in sec.questions)
    return 'mcq' if n_opt * 2 > n else 'tf' if n_sub * 2 > n else 'essay'


# Câu yêu cầu làm việc: có dấu hỏi, hoặc mở câu bằng động từ mệnh lệnh ("Tính …"; không phải "Tính chất …")
_LENH_RE = re.compile(r'\?|(?:^|[.;:\n])\W*(?:tính(?!\s*chất)|tìm|xác định|so sánh|giải thích|vẽ|biểu diễn|chứng minh|nêu|'
                      r'cho biết|hãy|viết|lập|dựng)\b', re.I)
# Bài tập nằm lẫn trong phần lý thuyết: "…, tính gia tốc của vật", "Chu kì là bao nhiêu" — phải kèm số liệu
_LENH_SO_RE = re.compile(r',\s*(?:hãy\s+)?(?:tính(?!\s*chất)|tìm|xác định)\b|\bbao nhiêu\b', re.I)
_NHAN_Y_RE = re.compile(r'^\s*\**[a-d]\s*[.)]\**\s*')


def kind_for_level(sec, q):
    """Dạng câu dùng để XÉT MỨC ĐỘ, theo TỪNG câu: 'mcq' | 'tf' | 'short' | 'essay', None = đoạn lý thuyết
    thuần. Ví dụ, minh hoạ, câu luyện tập xét như nhau, kể cả ví dụ nằm trong phần lý thuyết không lên
    Azota (Thầy chốt 26/12/2026). Không xét theo đa số câu của phần, không xét đáp án hay lời giải: dạng
    câu nằm trong băm của mức đã duyệt, nên xoá một câu bên cạnh hay ghi đáp án không được làm nó đổi."""
    ly_thuyet = sec.is_theory or sec.type == 'ly_thuyet'
    if not ly_thuyet and sec.type in _SECTION_KIND:
        return _SECTION_KIND[sec.type]
    from core.importer import split_options_from_text
    text, opts = split_options_from_text(q.text, q.options)
    if len(opts) >= 2:
        return 'mcq'
    subs = [_NHAN_Y_RE.sub('', x) for x in (q.sub_items or []) if (x or '').strip()]
    if len(subs) == 4 and not any(_LENH_RE.search(x) for x in subs):
        return 'tf'
    if not ly_thuyet or getattr(q, 'kind', '') == 'vi_du' or subs or _LENH_RE.search(text or '') or (
            re.search(r'\d', text or '') and _LENH_SO_RE.search(text)):
        return 'essay'
    return None


def _strip_label(s: str) -> str:
    m = _LABEL_RE.match(s or '')
    # Đừng đổi kết quả ở đây: băm của mức độ đã duyệt và của khuôn đề tương tự tính trên chữ này. Dấu đậm lẻ thì exporter.du_dam lo lúc in
    return (s[m.end():] if m else (s or '')).strip()


def _img_missing(img) -> bool:
    return not img.filename or not os.path.exists(os.path.join(IMG_DIR, img.filename))


def _plan_question(sec, q, kind, n, co_muc=True, doi_so=True):
    """doi_so: đáp án Thầy gõ ở câu trả lời ngắn ("20π", "1/3") đưa về số; clip làm từ câu tự luận thì giữ nguyên chữ Thầy."""
    from core.importer import split_options_from_text
    from core.shared_stem import context_for

    text, opts = split_options_from_text(q.text, q.options)
    m = _SRC_LV.match(text or '')
    text = _SRC_LV.sub('', text, count=1) if m else _Q_PFX.sub('', text or '', count=1)
    ctx, ctx_imgs, _ = context_for(sec, q)
    it = {'q': q, 'n': n, 'kind': kind, 'ctx': ctx, 'ctx_imgs': ctx_imgs, 'text': text,
          'items': [], 'answer': None, 'ai_answer': None, 'source': '', 'notes': [],
          'src_level': m.group(1).upper() if m else ''}
    notes = it['notes']

    if kind == 'mcq':
        imgs = _opt_images_for(q, len(opts))
        it['items'] = [(_strip_label(o), imgs[i]) for i, o in enumerate(opts)]
        if q.sub_items:
            it['text'] = '\n'.join([it['text']] + list(q.sub_items))
        if len(opts) != 4:
            notes.append(f'có {len(opts)} phương án (Azota cần đúng 4)')
        ai = ai_mcq(q.ai_solution)
        man = (q.correct_answer or '').strip().upper()
        man = man if man in ('A', 'B', 'C', 'D') else ''
        it['ai_answer'], it['answer'] = ai, man or ai
        it['source'] = 'thay' if man else ('ai' if ai else '')
        if not it['answer']:
            notes.append('chưa có đáp án — chọn ở bảng này')
        elif 'ABCD'.index(it['answer']) >= len(opts):
            notes.append(f'đáp án {it["answer"]} nhưng câu chỉ có {len(opts)} phương án')
        if man and ai and man != ai:
            notes.append(f'Thầy chọn {man}, lời giải AI chọn {ai} — đang dùng {man}')

    elif kind == 'tf':
        src = q.sub_items or opts
        it['items'] = [(_strip_label(s), []) for s in src]
        if len(src) != 4:
            notes.append(f'có {len(src)} ý (Azota cần đúng 4 ý a–d)')
        ai = ai_tf(q.ai_solution)
        man = manual_tf(q.correct_answer)
        ans = [(man[i] if man and man[i] is not None else ai[i]) for i in range(4)]
        it['ai_answer'], it['answer'] = ai, ans
        it['source'] = 'thay' if man and any(v is not None for v in man) else \
            ('ai' if any(v is not None for v in ai) else '')
        miss = [TF_LABELS[i] for i in range(min(4, len(src))) if ans[i] is None]
        if miss:
            notes.append('chưa rõ Đúng/Sai ý ' + ', '.join(miss) + ' (bỏ trống = Sai)')
        if man:
            for i in range(4):
                if man[i] is not None and ai[i] is not None and man[i] != ai[i]:
                    notes.append(f'ý {TF_LABELS[i]} Thầy ghi {"Đ" if man[i] else "S"}, '
                                 f'lời giải AI ghi {"Đ" if ai[i] else "S"}')

    elif kind == 'short':
        if q.sub_items:
            it['text'] = '\n'.join([it['text']] + list(q.sub_items))
        # yêu cầu làm tròn có thể nằm ở tên phần, lời dẫn của phần, dữ liệu chung hoặc ngay trong đề (chỗ sau thắng)
        it['de'] = de = '\n'.join(x for x in (sec.label, sec.intro, ctx, it['text']) if x)
        ai, ghi = dap_so_ngan(q.ai_solution, de)
        man = (q.correct_answer or '').strip()
        if man and re.fullmatch(r'[-−]?\d+(?:[.,]\d+)*', man.replace(' ', '')):
            man = _norm_num(man)
        elif man and doi_so:                               # Thầy gõ "20π", "1/3": cũng đưa về số
            doi, ghi_tay = dap_so_ngan('Đáp số: ' + man, de)
            if doi:
                notes.append(ghi_tay[0].replace('lời giải ra', 'Thầy ghi') if ghi_tay else f'Thầy ghi {man}, dùng {doi}')
                man = doi
        it['ai_answer'], it['answer'] = ai, man or ai
        it['source'] = 'thay' if man else ('ai' if ai else '')
        ans = it['answer']
        if not man:
            notes += ghi
        if not ans:
            if not ghi:
                notes.append('chưa có đáp án — nhập ở bảng này')
        elif not _SHORT_OK.fullmatch(ans):
            notes.append(f'đáp án "{ans}" không phải số')
        elif len(ans) > 4:
            notes.append(f'đáp án "{ans}" dài hơn 4 ký tự (phiếu Azota chỉ có 4 ô)')
        if man and ai and man != ai:
            notes.append(f'Thầy ghi {man}, lời giải AI ra {ai} — đang dùng {man}')

    else:  # essay: ý a), b)… của câu tự luận nằm trong đề
        if q.sub_items:
            it['text'] = '\n'.join([it['text']] + list(q.sub_items))

    if not (it['text'] or '').strip() and not ctx and not q.images:
        notes.append('câu không có nội dung đề')
    pics = list(q.images) + list(ctx_imgs) + [im for _, lst in it['items'] for im in lst]
    lost = [im.filename or '?' for im in pics if _img_missing(im)]
    if lost:
        notes.append('thiếu file hình: ' + ', '.join(lost))
    if co_muc:                     # mức độ: Thầy duyệt / AI đề xuất (core/muc_do.py)
        from core.muc_do import row_info
        kl = kind_for_level(sec, q)
        it['lv'] = None if not kl else row_info(it if kl == kind else _plan_question(sec, q, kl, n, False))
    return it


def build_plan(doc: Document) -> dict:
    parts, skipped = [], []
    for sec in doc.sections:
        kind = _section_kind(sec)
        if kind is None:
            if sec.questions:
                skipped.append(f'{sec.label or "Phần lý thuyết"} ({len(sec.questions)} mục) — '
                               'không phải câu hỏi, không đưa vào đề Azota')
            continue
        roman = ROMAN[len(parts)] if len(parts) < len(ROMAN) else str(len(parts) + 1)
        parts.append({'kind': kind, 'roman': roman, 'title': f'PHẦN {roman}: {PART_NAME[kind]}',
                      'label': sec.label,
                      'items': [_plan_question(sec, q, kind, n)
                                for n, q in enumerate(sec.questions, 1)]})
    return {'parts': parts, 'skipped': skipped}


def _preview_text(it) -> str:
    s = (it['text'] or it['ctx'] or '').replace('\n', ' ')
    s = re.sub(r'[$*]|\\text\{([^}]*)\}', lambda m: m.group(1) or '', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s[:110] + ('…' if len(s) > 110 else '')


def plan_json(plan: dict) -> dict:
    """Bảng xem trước cho giao diện: đáp án sẽ đánh dấu + ghi chú từng câu."""
    parts, n_warn, n_q = [], 0, 0
    for p in plan['parts']:
        rows = []
        for it in p['items']:
            ans, ai = it['answer'], it['ai_answer']
            if it['kind'] == 'tf':
                ans, ai = tf_str(ans), tf_str(ai)
            rows.append({'id': it['q'].id, 'n': it['n'], 'kind': it['kind'],
                         'preview': _preview_text(it), 'n_items': len(it['items']),
                         'answer': ans or '', 'ai_answer': ai or '',
                         'source': it['source'], 'notes': it['notes'],
                         'lv': it['lv'], 'src_level': it['src_level']})
            n_warn += bool(it['notes'])
            n_q += 1
        parts.append({'roman': p['roman'], 'kind': p['kind'], 'title': p['title'],
                      'label': p['label'], 'questions': rows})
    return {'parts': parts, 'skipped': plan['skipped'], 'n_questions': n_q, 'n_warn': n_warn,
            'levels': level_summary(plan)}


def level_summary(plan: dict) -> dict:
    """Phân bố mức THẦY ĐÃ DUYỆT (còn hiệu lực), đếm theo ý (câu Đúng–Sai đếm từng ý). Chỉ
    để Thầy xem — không bao giờ tự đổi mức cho đủ tỉ lệ (R14)."""
    from core.muc_do import LEVELS, AZOTA_CODE
    counts = {k: 0 for k in LEVELS}
    n_items = n_ai = n_stale = 0
    for p in plan['parts']:
        for it in p['items']:
            lv = it['lv']
            n_items += len(lv['ids'])
            for i in lv['ids']:
                if i in lv['approved']:
                    counts[lv['approved'][i]] += 1
                elif i in lv['stale']:
                    n_stale += 1
            if lv['ai_fresh']:
                n_ai += sum(1 for x in lv['ai'].get('items', []) if x.get('level'))
    azota = {'NB': 0, 'TH': 0, 'VD': 0}
    for k, v in counts.items():
        azota[AZOTA_CODE[k]] += v
    n_ok = sum(counts.values())
    return {'counts': counts, 'azota': azota, 'n_items': n_items, 'n_approved': n_ok,
            'n_unapproved': n_items - n_ok, 'n_stale': n_stale, 'n_ai': n_ai}


def default_title(doc: Document) -> str:
    t = (doc.title or '').strip()
    if not t or re.fullmatch(r'[0-9a-fA-F_\-]{8,}', t) or t == 'Tài liệu mới':
        return 'ĐỀ KIỂM TRA'
    return viet_hoa(t)


# ── ghi file Word ─────────────────────────────────────────────────

def _plain_width(text: str) -> float:
    """Bề rộng ước lượng (cm, TNR 12) của nội dung 1 phương án."""
    from core.latex_normalize import latex_to_plain
    s = _MATH_SPLIT.sub(lambda m: latex_to_plain(m.group(0)), text or '')
    return len(s.replace('**', '')) * 0.21


def _fit_w(img, max_w: float, max_h: float) -> float:
    if img.width and img.height:
        if img.mo_ta:                                    # hình app tự vẽ ở 300 dpi: không phóng to hơn cỡ thật
            max_w = min(max_w, img.width / 300 * 2.54)
        return max(1.0, min(max_w, max_h * img.width / img.height))
    return max_w


def _clean_ctrl(s: str) -> str:
    """Ký tự điều khiển → lệnh LaTeX nó vốn là (bo_dieu_khien; document_model đã chữa lúc dựng câu, đây là lưới thứ hai). Tab chỉ dùng
    để ngăn phương án (Azota tách phương án theo tab): tab lạc trong chữ → dấu cách."""
    return bo_dieu_khien(s).replace('\r', '').replace('\t', ' ')


def _join_risky(lines: list) -> list:
    out = []
    for ln in lines:
        if out and _RISKY_LINE.match(ln):
            out[-1] += ' ' + ln.strip()
        else:
            out.append(ln)
    return out


class _Writer:
    def __init__(self, with_solutions: bool, level_tags: bool = False,
                 tf_item_tags: bool = False):
        from docx import Document as DocxDoc
        self.d = DocxDoc()
        self.tmp = tempfile.mkdtemp(prefix='vatly_azota_')
        self.with_sol = with_solutions
        # Mức Thầy duyệt → "Câu 1 (NB)." (docs.azota.vn). Đúng–Sai: Azota chưa công bố cú pháp
        # theo ý → chỉ ghi "a) (NB)" khi Thầy bật thử
        self.level_tags, self.tf_item_tags = level_tags, tf_item_tags
        self.pics_want = self.pics_put = 0
        self.lv_want = self.lv_put = 0
        self._setup()

    # khung trang — đúng azota_build.setup
    def _setup(self):
        from docx.shared import Cm, Pt
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        st = self.d.styles['Normal']
        st.font.name, st.font.size = FONT, Pt(12)
        rpr = st.element.get_or_add_rPr()
        rf = rpr.find(qn('w:rFonts'))
        if rf is None:
            rf = OxmlElement('w:rFonts')
            rpr.insert(0, rf)
        for k in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
            rf.set(qn(f'w:{k}'), FONT)
        for k in ('asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme'):
            rf.attrib.pop(qn(f'w:{k}'), None)
        pf = st.paragraph_format
        pf.space_before, pf.space_after, pf.line_spacing = Pt(0), Pt(3), 1.1
        s = self.d.sections[0]
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.left_margin, s.right_margin = Cm(2), Cm(1.5)
        s.top_margin, s.bottom_margin = Cm(1.5), Cm(1.5)
        s.footer_distance = Cm(0.8)

    def font(self, run, bold=False, italic=False, size=None):
        from docx.shared import Pt
        from docx.oxml.ns import qn
        run.bold, run.italic = bold or None, italic or None
        if size and size != 12:
            run.font.size = Pt(size)
        run.font.name = FONT
        rf = run._r.get_or_add_rPr().find(qn('w:rFonts'))
        if rf is not None:
            rf.set(qn('w:cs'), FONT)
            rf.set(qn('w:eastAsia'), FONT)
        return run

    def para(self, align='justify'):
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        p = self.d.add_paragraph()
        p.alignment = {'justify': WD_ALIGN_PARAGRAPH.JUSTIFY,
                       'center': WD_ALIGN_PARAGRAPH.CENTER}.get(align)
        return p

    def bold(self, p, text):
        return self.font(p.add_run(text), bold=True)

    def inline(self, p, text):
        """1 dòng: $...$ giữ NGUYÊN VĂN (AIOMT chuyển), ngoài công thức xử lý **đậm**/*nghiêng*."""
        sf = lambda r, bold=False, italic=False, size=12: self.font(r, bold, italic, size)
        for part in _MATH_SPLIT.split(chia_dam(text)):
            if not part:
                continue
            if part.startswith('$') and part.endswith('$') and len(part) > 2:
                self.font(p.add_run(part))
            else:
                _add_md_runs(p, part, 12, sf)

    def picture(self, p, img, width_cm):
        from docx.shared import Cm
        self.pics_want += 1
        path = _raster_path(os.path.join(IMG_DIR, img.filename or ''), self.tmp)
        if not path:
            return False
        try:
            p.add_run().add_picture(path, width=Cm(width_cm))
        except Exception:
            return False
        self.pics_put += 1
        return True

    def pictures_block(self, imgs):
        for img in imgs or []:
            self.picture(self.para('center'), img, _fit_w(img, 8, 6.5))

    def field(self, text, lead=None):
        """Đề / lời giải nhiều dòng → các đoạn. Dòng đầu ghi tiếp vào `lead` (đã có
        "Câu n." / "Lời giải:"); bảng Markdown → ảnh; dòng dễ làm Azota hiểu nhầm → nối."""
        from core.latex_normalize import prepare_word_math
        from docx.shared import Cm
        truoc = lead                                 # đoạn chữ gần nhất, kể cả khi đã có bảng đứng giữa
        for kind, content in _tach_bang_dai(_clean_ctrl(text), prepare_word_math):
            if kind != 'text':
                anh = _anh_bang(content, self.tmp)
                for png, rong in anh:
                    self.para('center').add_run().add_picture(png, width=Cm(rong))
                if not anh:
                    self.inline(self.para('center'), ' | '.join(' ; '.join(r) for r in content))
                lead = None                          # chữ đứng sau bảng phải ở dưới bảng, không ghi ngược lên cạnh "Câu n."
                continue
            lines = [ln.strip() for ln in content.split('\n') if ln.strip()]
            for ln in _join_risky(lines):
                if lead is None and truoc is not None and _RISKY_LINE.match(ln):
                    lead = truoc                     # sau bảng là "a) …", "Đáp án: …": đứng riêng thì Azota hiểu nhầm, ghi vào đoạn trước bảng
                if lead is not None:
                    lead.add_run(' ')
                    self.inline(lead, ln)
                    lead = None
                else:
                    truoc = self.para()
                    self.inline(truoc, ln)

    def options(self, items, labels, marked):
        """Phương án / ý xếp 4 / 2 / 1 mỗi dòng bằng tab (đề thật Thầy dùng: dòng bắt đầu
        sát lề, cột kế tiếp ở tab k × bề rộng cột); nhãn in đậm kèm dấu cách, đáp án '*B. '."""
        from docx.shared import Cm
        from core.latex_normalize import prepare_word_math
        bang = []                                               # bảng số liệu nằm trong phương án: tách ra để in thành ảnh cạnh nhãn
        for i, (t, imgs) in enumerate(items):
            khoi = _khoi_phuong_an(du_dam(_clean_ctrl(t)), True)
            bang.append([x for loai, x in khoi if loai == 'table'])
            if bang[i]:
                items = [*items[:i], (' '.join(x.strip() for loai, x in khoi if loai == 'text' and x.strip()), imgs), *items[i + 1:]]
        texts = [prepare_word_math(du_dam(_clean_ctrl(t))).replace('\n', ' ') for t, _ in items]
        wid = [_plain_width(t) + sum(_fit_w(im, 6, 4.5) + 0.2 for im in imgs)
               for t, (_, imgs) in zip(texts, items)]
        mx = max(wid) if wid else 0
        layout = 1 if any(bang) else 4 if mx <= 3.1 else 2 if mx <= 7.3 else 1
        cw = TEXT_W / layout
        for s in range(0, len(items), layout):
            p = self.para(None)
            for k in range(1, layout):
                p.paragraph_format.tab_stops.add_tab_stop(Cm(k * cw))
            for k in range(s, min(s + layout, len(items))):
                if k > s:
                    p.add_run('\t')
                self.bold(p, ('*' if k in marked else '') + labels[k] + ' ')
                self.inline(p, texts[k])
                for im in items[k][1]:
                    p.add_run(' ')
                    self.picture(p, im, min(_fit_w(im, 6, 4.5), cw - 1.2))
                for hang in bang[k]:
                    anh = _anh_bang(hang, self.tmp, 14)
                    for png, rong in anh:
                        p.add_run(' ').add_picture(png, width=Cm(rong))
                    if not anh:
                        self.inline(p, ' ; '.join(' , '.join(r) for r in hang))

    def solution(self, sol):
        p = self.para()
        self.bold(p, 'Lời giải:')
        if sol and sol.strip():
            self.field(sol, lead=p)

    def _level_codes(self, it) -> dict:
        """{ý: mã Azota} của các ý Thầy đã duyệt (còn hiệu lực) sẽ ghi vào file."""
        from core.muc_do import azota_code
        if not self.level_tags or (it['kind'] == 'tf' and not self.tf_item_tags):
            return {}
        lv = it['lv']
        self.lv_want += len(lv['ids'])
        codes = {i: azota_code(lv['approved'][i]) for i in lv['ids'] if i in lv['approved']}
        self.lv_put += len(codes)
        return codes

    def question(self, it):
        q, kind = it['q'], it['kind']
        codes = self._level_codes(it)
        p = self.para()
        # câu bốn ý nằm trong phần tự luận: Azota chỉ nhận một mức cho cả câu → lấy mức cao nhất của các ý
        chung = codes.get('chung') or (max(codes.values(), key=('NB', 'TH', 'VD').index)
                                       if codes and len(codes) == len(it['lv']['ids']) else '')
        tag = f' ({chung})' if kind != 'tf' and chung else ''
        self.bold(p, f'Câu {it["n"]}{tag}.')
        stem = '\n'.join(x for x in (it['ctx'], it['text']) if x and x.strip())
        self.field(stem, lead=p)
        # Câu ghép: Azota trộn câu khi giao đề → mỗi câu phải tự mang dữ liệu + hình chung
        self.pictures_block(it['ctx_imgs'])
        self.pictures_block(q.images)
        if kind in ('mcq', 'tf'):
            labels = MCQ_LABELS if kind == 'mcq' else [
                L + (f' ({codes[L[0]]})' if codes.get(L[0]) else '') for L in TF_LABELS]
            items = it['items'][:4]
            if kind == 'mcq':
                marked = {'ABCD'.index(it['answer'])} if it['answer'] else set()
            else:
                marked = {i for i, v in enumerate(it['answer']) if v}
            if items:
                self.options(items, labels, marked)
        sol = q.ai_solution if self.with_sol else ''
        hinh = q.solution_images if self.with_sol else []
        if kind == 'short':
            self.solution(chot(sol, it['de']))
            self.pictures_block(hinh)
            pa = self.para(None)
            self.bold(pa, 'Đáp án:')
            self.font(pa.add_run(' ' + (it['answer'] or '')))
        elif (sol and sol.strip()) or hinh:
            self.solution(sol)
            self.pictures_block(hinh)

    def page_number(self):
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        p = self.d.sections[0].footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        self.font(p.add_run('Trang '), size=10)
        for i, instr in enumerate(('PAGE', 'NUMPAGES')):
            if i:
                self.font(p.add_run('/'), size=10)
            f = OxmlElement('w:fldSimple')
            f.set(qn('w:instr'), instr)
            r = OxmlElement('w:r')
            rp = OxmlElement('w:rPr')
            sz = OxmlElement('w:sz')
            sz.set(qn('w:val'), '20')
            rp.append(sz)
            r.append(rp)
            t = OxmlElement('w:t')
            t.text = '1'
            r.append(t)
            f.append(r)
            p._p.append(f)


def export_azota(doc: Document, output_path: str, title: str = None, header=None,
                 with_solutions: bool = True, level_tags: bool = False,
                 tf_item_tags: bool = False) -> dict:
    """Ghi file .docx form Azota. Trả báo cáo {parts, notes, pics_want, pics_put, lv_want,
    lv_put}. level_tags: ghi mức Thầy đã duyệt "Câu n (NB)." — CHỈ mức đã duyệt cho đúng bản
    đề hiện tại, không bao giờ ghi đề xuất AI."""
    from docx.shared import Pt
    plan = build_plan(doc)
    if not plan['parts']:
        raise ValueError('Tài liệu không có câu hỏi nào để đưa vào đề Azota')
    header = DEFAULT_HEADER if header is None else [h.strip() for h in header if h and h.strip()]
    w = _Writer(with_solutions, level_tags, tf_item_tags)
    try:
        for k, line in enumerate(header):
            w.font(w.para('center').add_run(_clean_ctrl(line)), bold=k > 0)
        t = w.para('center')
        w.font(t.add_run(_clean_ctrl(title or default_title(doc)).strip() or 'ĐỀ KIỂM TRA'),
               bold=True, size=13)
        if header:
            t.paragraph_format.space_before = Pt(8)
        for part in plan['parts']:
            h = w.para(None)
            h.paragraph_format.space_before = Pt(6)
            w.bold(h, part['title'])
            for it in part['items']:
                w.question(it)
        e = w.para('center')
        e.paragraph_format.space_before = Pt(6)
        w.bold(e, 'Hết')
        w.page_number()
        w.d.save(output_path)
    finally:
        shutil.rmtree(w.tmp, ignore_errors=True)
    notes = [f'Phần {p["roman"]} câu {it["n"]}: {n}'
             for p in plan['parts'] for it in p['items'] for n in it['notes']]
    return {'parts': [(p['roman'], p['kind'], len(p['items'])) for p in plan['parts']],
            'notes': notes, 'skipped': plan['skipped'],
            'pics_want': w.pics_want, 'pics_put': w.pics_put,
            'lv_want': w.lv_want, 'lv_put': w.lv_put}
