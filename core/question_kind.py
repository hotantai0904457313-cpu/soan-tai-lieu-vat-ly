"""Phân biệt VÍ DỤ (bài mẫu / minh hoạ — thầy giải mẫu trên lớp) với CÂU HỎI / BÀI TẬP.

Tài liệu dạy học hay có dạng:
    VÍ DỤ 1: …   VÍ DỤ 2: …          ← ví dụ, đánh số riêng
    PHẦN A: CƠ BẢN
    Câu 1. …     Câu 2. …            ← bài tập, đánh số lại từ 1

Trước đây mọi mục đều thành "Câu n." khi xuất Word, và vì Ví dụ 1–6 trùng số với
Câu 1–6 nên bước gộp các trang khử trùng NHẦM (mất Ví dụ 5, 6). Quy tắc:

K1  Mục mở đầu bằng nhãn "VÍ DỤ n" / "Ví dụ n:" / "VD n" / "Bài mẫu n" / "Minh hoạ n"
    (phải có SỐ hoặc dấu ':' ngay sau nhãn) → kind='vi_du', number = n, bỏ nhãn khỏi đề.
K2  Mục trong phần có tiêu đề là nhãn ví dụ ("VÍ DỤ", "CÁC VÍ DỤ MINH HOẠ", "II. BÀI
    MẪU"…) mà không mở đầu bằng "Câu/Bài n" → kind='vi_du'.
K3  AI đã ghi "kind":"vi_du" → giữ, chỉ bỏ nhãn còn sót trong đề.
K4  Ví dụ và câu hỏi KHÔNG BAO GIỜ trùng nhau khi khử trùng (khoá = kind + số).
K5  Ví dụ liền nhau đứng chung 1 phần; phần lẫn ví dụ + câu hỏi được tách đúng thứ tự;
    phần chỉ có tiêu đề ví dụ mà rỗng đứng ngay sau dãy ví dụ → bỏ (AI tự thêm nhãn
    cho trang sau, từng làm tiêu đề "VÍ DỤ" in SAU các ví dụ).

Chỉ đổi nhãn in ra ("Ví dụ n." thay "Câu n."), không đổi cách giải / xuất Azota.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Optional, Tuple

VI_DU = 'vi_du'

_LABEL = (r'(?:v[íi]\s*d[ụu]|vd|b[àa]i\s*(?:t[ậa]p\s*)?m[ẫa]u'
          r'|(?:c[âa]u\s*)?minh\s*h[ọo]a|(?:c[âa]u\s*)?minh\s*ho[ạa]|b[àa]i\s*t[ậa]p\s*v[íi]\s*d[ụu]|v[íi]\s*d[ụu]\s*minh\s*h(?:[ọo]a|o[ạa]))')

# K1: nhãn + (số [dấu phân cách]) | nhãn + ':' ; ** / _ của Markdown chịu được
_HEAD_RE = re.compile(
    r'^\s*[*_]*\s*' + _LABEL +
    r'(?:\s*[*_]*\s*(\d{1,3})\s*[*_]*\s*[:.)\-–]?|\s*[*_]*\s*:)\s*[*_]*\s*',
    re.IGNORECASE)

# Tiêu đề PHẦN là nhãn ví dụ: "VÍ DỤ", "CÁC VÍ DỤ", "II. VÍ DỤ MINH HOẠ", "B. BÀI MẪU"
_SECTION_RE = re.compile(
    r'^\s*[*_#]*\s*(?:(?:[IVX]+|\d+|[A-D])\s*[.):\-]\s*)?(?:c[áa]c\s+)?' + _LABEL +
    r'(?:\s+(?:minh\s*h\S*|m[ẫa]u|tham\s*kh\S*|đi[ểe]n\s*h[ìi]nh))?\s*[:.]?\s*[*_]*\s*$',
    re.IGNORECASE)

_PART_HEAD_RE = re.compile(r'^\s*[*_#]*\s*(?:ph[ầa]n\b|[IVX]+\s*[.)]|[A-D]\s*[.):]|\d+\s*[.)])',
                           re.IGNORECASE)

_CAU_RE = re.compile(r'^\s*[*_]*\s*(?:c[âa]u|b[àa]i)\s*\d', re.IGNORECASE)


def _nfc(s: str) -> str:
    return unicodedata.normalize('NFC', s or '')


def detect(text: str) -> Tuple[bool, Optional[int], str]:
    """K1 → (là ví dụ?, số ví dụ | None, đề đã bỏ nhãn)."""
    t = _nfc(text)
    m = _HEAD_RE.match(t)
    if not m:
        return False, None, text or ''
    rest = t[m.end():]
    if not rest.strip() and m.group(1) is None:
        return False, None, text or ''
    return True, (int(m.group(1)) if m.group(1) else None), rest


def is_example_section(label: str) -> bool:
    lab = _nfc(label).strip()
    return bool(lab) and len(lab) <= 60 and bool(_SECTION_RE.match(lab))


def label_of(q) -> str:
    """Chữ in trước số thứ tự: 'Ví dụ' | 'Câu'."""
    kind = q.get('kind') if isinstance(q, dict) else getattr(q, 'kind', '')
    return 'Ví dụ' if kind == VI_DU else 'Câu'


def _get(q, k, d=None):
    return q.get(k, d) if isinstance(q, dict) else getattr(q, k, d)


def _set(q, k, v):
    if isinstance(q, dict):
        q[k] = v
    else:
        setattr(q, k, v)


def tag_question(q, in_example_section: bool = False) -> bool:
    """K1–K3 cho 1 câu (dict JSON của AI hoặc Question). → câu có phải ví dụ."""
    text = _get(q, 'text', '') or ''
    is_ex, num, rest = detect(text)
    if is_ex:
        _set(q, 'kind', VI_DU)
        _set(q, 'text', rest.strip())
        if num is not None:
            _set(q, 'number', num)
        return True
    if (_get(q, 'kind') or '') == VI_DU:
        return True
    if in_example_section and not _CAU_RE.match(_nfc(text)):
        _set(q, 'kind', VI_DU)
        return True
    if _get(q, 'kind') not in ('', None, VI_DU):
        _set(q, 'kind', '')
    return False


def tag_dict_sections(sections) -> None:
    """K1–K3 trên JSON thô của AI (trước khi gộp trang — để K4 có hiệu lực)."""
    for sec in sections or []:
        if not isinstance(sec, dict):
            continue
        ex_sec = is_example_section(sec.get('label') or '')
        for q in sec.get('questions') or []:
            if isinstance(q, dict):
                tag_question(q, ex_sec)


def is_example_dict_section(sec: dict) -> bool:
    qs = [q for q in (sec.get('questions') or []) if isinstance(q, dict)]
    return bool(qs) and all(q.get('kind') == VI_DU for q in qs)


def regroup(doc) -> None:
    """K1–K3 + K5 trên Document (sửa tại chỗ). Không bao giờ ném lỗi."""
    try:
        _regroup(doc)
    except Exception as e:                       # không làm hỏng nhập đề
        print(f'[Ví dụ] bỏ qua: {e!r}', flush=True)


def _regroup(doc) -> None:
    from core.document_model import Section
    sections = list(getattr(doc, 'sections', None) or [])
    for sec in sections:
        ex_sec = is_example_section(sec.label)
        for q in sec.questions:
            tag_question(q, ex_sec)

    # K5a: tách phần lẫn ví dụ + câu hỏi thành các dãy liền nhau, giữ thứ tự
    out = []
    for sec in sections:
        qs = sec.questions
        kinds = [q.kind == VI_DU for q in qs]
        if not qs or all(kinds) or not any(kinds):
            out.append(sec)
            continue
        runs = []
        for q, ex in zip(qs, kinds):
            if runs and runs[-1][0] == ex:
                runs[-1][1].append(q)
            else:
                runs.append((ex, [q]))
        # Tiêu đề kiểu PHẦN/"I."/"A." mà dãy đầu là ví dụ → tiêu đề thuộc dãy câu hỏi
        # theo sau (AI gom ví dụ vào phần "PHẦN A: CƠ BẢN" đứng ngay dưới chúng)
        move_label = (runs[0][0] and len(runs) > 1 and bool(_PART_HEAD_RE.match(_nfc(sec.label)))
                      and not is_example_section(sec.label))
        for k, (ex, run) in enumerate(runs):
            if k == 0:
                sec.questions = run
                if move_label:
                    moved, sec.label = sec.label, 'VÍ DỤ'
                if ex and sec.type not in ('tu_luan', 'ly_thuyet', 'khac', 'dung_sai'):
                    sec.type = 'tu_luan'
                out.append(sec)
            else:
                lab = moved if (move_label and k == 1) else ''
                out.append(Section(type='tu_luan' if ex else sec.type, label=lab,
                                   questions=run))

    # K5b: gộp các phần ví dụ liền nhau; bỏ phần tiêu đề ví dụ rỗng ngay sau dãy ví dụ
    merged = []
    for sec in out:
        prev = merged[-1] if merged else None
        prev_ex = bool(prev and prev.questions and all(q.kind == VI_DU for q in prev.questions))
        cur_ex = bool(sec.questions) and all(q.kind == VI_DU for q in sec.questions)
        if prev_ex and not sec.questions and is_example_section(sec.label) and not sec.intro:
            continue
        if prev_ex and cur_ex and (not sec.label or is_example_section(sec.label)
                                   or is_example_section(prev.label)):
            prev.questions.extend(sec.questions)
            if sec.intro and not prev.intro:
                prev.intro = sec.intro
            continue
        merged.append(sec)

    # Dãy ví dụ bắt đầu ở phần chưa có tiêu đề ví dụ và cũng chưa có nhãn → "VÍ DỤ"
    for sec in merged:
        if sec.questions and all(q.kind == VI_DU for q in sec.questions):
            if not sec.label:
                sec.label = 'VÍ DỤ'
            sec.is_theory = False          # ví dụ cần lời giải mẫu — AI phải giải
    doc.sections = merged
