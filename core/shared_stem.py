"""
Câu ghép — một đoạn dữ liệu dùng chung cho 2–3 câu liên tiếp.

    "Sử dụng dữ liệu sau để trả lời Câu 5 và Câu 6: Độ dịch chuyển của một vật…"
    "Dùng thông tin sau cho câu 3 và câu 4: Một ô tô chuyển động…"
    "Dữ liệu cho Câu 1-2. Một thang máy mang một người…"

Khi tách đề thành từng câu, đoạn dữ liệu này hay rơi vào chỗ sai (đuôi câu
TRƯỚC, phương án D / ý d) của câu trước, lời dẫn của phần, hoặc dính ở đầu
câu đầu nhóm) → câu sau trong nhóm THIẾU ĐỀ, AI giải riêng câu đó sẽ sai.

Bộ quy tắc (link_shared_stems, chạy sau MỌI đường nhập đề):
  Q1  Nhận diện câu dẫn: [động từ] + danh từ dữ liệu (dữ liệu/thông tin/dữ kiện/
      đồ thị/bảng/hình/đoạn văn…) + [sau/dưới đây] + (để) trả lời/cho/dùng cho +
      Câu N và|,|-|đến M. Bắt buộc có DANH TỪ DỮ LIỆU — câu hướng dẫn "Thí sinh
      trả lời từ câu 1 đến câu 18" không phải câu ghép.
  Q2  Số câu: "3 và 4", "3, 4, 5", "3-5", "3 đến 5" → danh sách liên tiếp 2–8 câu;
      nhóm phủ gần hết một phần nhiều câu = câu hướng dẫn chung → bỏ.
  Q3  Vị trí đoạn dẫn (theo thứ tự tìm): đuôi đề / phương án cuối / ý cuối của câu
      ĐỨNG TRƯỚC câu N; lời dẫn hoặc tiêu đề phần; đầu đề của chính câu N.
      Đoạn dẫn = từ câu dẫn đến hết chỗ đó → tách ra khỏi chỗ cũ.
  Q4  Câu dẫn vắt dòng ("…trả lời Câu 3 và" / "Câu 4: Một người…") làm bộ tách
      câu tưởng có "Câu 4" giả đứng TRƯỚC Câu 3 → gộp câu giả vào đoạn dẫn.
  Q5  Hình chung: đoạn dẫn nhắc hình/đồ thị/bảng mà chưa có hình → lấy hình của
      câu đứng trước (nếu đề riêng của câu đó không nhắc hình, hoặc nó có ≥ 2 hình
      thì lấy hình cuối), không có thì lấy hình của câu đầu tiên trong nhóm có hình.
  Q6  Gắn nhóm: mọi câu N..M cùng group_id; đoạn dẫn + hình chung lưu ở câu N.
      Nhóm không vượt qua ranh giới phần. Idempotent — chạy lại không đổi gì.
"""
from __future__ import annotations

import re
import uuid
from typing import List, Optional, Tuple

_NOUN = (r'(?:dữ\s*kiện|dữ\s*liệu|thông\s*tin|tư\s*liệu|đoạn\s+(?:văn|thông\s*tin|tư\s*liệu|mô\s*tả)'
         r'|nội\s*dung|đề\s*bài|tình\s*huống|giả\s*thiết|bảng(?:\s+số\s+liệu)?|đồ\s*thị'
         r'|sơ\s*đồ|hình(?:\s+vẽ)?|mô\s*tả|thí\s*nghiệm)')
_SEP = r'(?:,|;|và|&|-|–|—|đến|tới)'
_QW = r'(?:câu|bài)'

STEM_INTRO_RE = re.compile(
    r'(?P<intro>'
    r'(?:(?:sử\s*dụng|dùng|dựa\s*vào|dựa\s*trên|căn\s*cứ(?:\s*vào)?|đọc|theo|từ)\s+)?'
    r'(?:(?:các|những)\s+)?' + _NOUN +
    r'(?:\s+(?:sau(?:\s+đây)?|dưới\s+đây|bên\s+dưới|ở\s+trên|trên|đã\s+cho))?'
    r'(?:\s*(?:,|và))?\s*'
    r'(?:để\s+)?(?:trả\s*lời|dùng\s+cho|sử\s*dụng\s+cho|áp\s*dụng\s+cho|chung\s+cho|cho|giải|làm)\s+'
    r'(?:(?:các|cả)\s+)?' + _QW + r'(?:\s+hỏi)?\s*(?:từ\s+)?)'
    r'(?P<nums>\d{1,3}(?:\s*' + _SEP + r'\s*(?:' + _QW + r'\s*)?\d{1,3})*)'
    r'(?P<dangling>\s*' + _SEP + r'\s*(?:' + _QW + r'\s*)?$)?',
    re.IGNORECASE)

_FIG_RE = re.compile(r'(?<![A-Za-zÀ-ỹ])(hình|đồ\s*thị|bảng|sơ\s*đồ|biểu\s*đồ)(?![A-Za-zÀ-ỹ])',
                     re.IGNORECASE)
# Đề riêng của câu đứng trước nhắc tới hình → hình đó là của nó, không lấy cho nhóm.
# CHỈ danh từ chỉ hình — KHÔNG dùng "sau đây/dưới đây" ("Phát biểu nào sau đây…"
# có ở hầu hết câu trắc nghiệm, từng làm nhóm lấy nhầm hình của nhóm kế tiếp).
_OWN_PIC_RE = re.compile(
    r'(?<![A-Za-zÀ-ỹ])(hình|đồ\s*thị|bảng|sơ\s*đồ|biểu\s*đồ|ảnh|biển\s*báo|mạch\s*điện)(?![A-Za-zÀ-ỹ])',
    re.IGNORECASE)
_RANGE_SEP = re.compile(r'^\s*(?:-|–|—|đến|tới)\s*$', re.IGNORECASE)
MAX_GROUP = 8


# ── tiện ích ────────────────────────────────────────────────────────

def _unbold(s: str) -> str:
    return (s or '').replace('**', '').replace('__', '')


def parse_numbers(nums: str) -> List[int]:
    """'3 và Câu 4' → [3, 4]; '3-5' → [3, 4, 5]; '3, 4, 5' → [3, 4, 5]."""
    parts = re.split(r'(\d{1,3})', nums or '')
    out: List[int] = []
    prev_sep = ''
    for p in parts:
        if not p:
            continue
        if p.isdigit():
            n = int(p)
            if out and _RANGE_SEP.match(re.sub(r'(?i)câu|bài', '', prev_sep)):
                out.extend(range(out[-1] + 1, n + 1))
            else:
                out.append(n)
            prev_sep = ''
        else:
            prev_sep = p
    return out


def _valid_numbers(ns: List[int]) -> bool:
    if len(ns) < 2 or len(ns) > MAX_GROUP:
        return False
    return all(b == a + 1 for a, b in zip(ns, ns[1:]))


def find_intro(text: str):
    """Tìm câu dẫn câu ghép trong 1 đoạn chữ → (match, [số câu], dangling) | None."""
    if not text:
        return None
    for m in STEM_INTRO_RE.finditer(text):
        ns = parse_numbers(m.group('nums'))
        dangling = bool(m.group('dangling'))
        if dangling and ns:
            return m, ns, True
        if _valid_numbers(ns):
            return m, ns, False
    return None


def has_fig_ref(text: str) -> bool:
    return bool(_FIG_RE.search(text or ''))


# ── tra cứu nhóm (dùng chung cho AI / xuất file / editor) ─────────────

def group_members(section, q) -> list:
    if not getattr(q, 'group_id', ''):
        return [q]
    return [x for x in section.questions if getattr(x, 'group_id', '') == q.group_id]


def group_leader(section, q):
    mem = group_members(section, q)
    return mem[0] if mem else q


def context_for(section, q) -> Tuple[str, list, list]:
    """→ (đoạn dữ liệu chung, hình chung, [các câu trong nhóm]). Câu không thuộc
    nhóm → ('', [], [q]). Câu tự mang shared_context (gửi lẻ khi giải 1 câu) vẫn dùng được."""
    if getattr(q, 'shared_context', '') or getattr(q, 'shared_images', None):
        if not getattr(q, 'group_id', ''):
            return q.shared_context or '', list(q.shared_images or []), [q]
    if not getattr(q, 'group_id', ''):
        return '', [], [q]
    mem = group_members(section, q)
    lead = mem[0]
    return (lead.shared_context or '', list(lead.shared_images or []), mem)


# ── tách đoạn dẫn ra khỏi chỗ cũ ──────────────────────────────────────

def _split_leader_text(text: str, m) -> Tuple[str, str]:
    """Đoạn dẫn nằm ở ĐẦU đề câu N: tách phần dữ liệu chung khỏi câu hỏi riêng.
    Ưu tiên xuống dòng; không có thì lấy câu cuối làm câu hỏi riêng."""
    head, rest = text[:m.start()], text[m.start():]
    if '\n' in rest.strip():
        body = rest.rstrip()
        k = body.rfind('\n')
        return (head + body[:k]).strip(), body[k + 1:].strip()
    sents = re.split(r'(?<=[.!?…])\s+(?=[A-ZĐÀ-Ỹ0-9$])', rest.strip())
    if len(sents) >= 3:              # câu dẫn + ≥1 câu dữ liệu + câu hỏi riêng
        return (head + ' '.join(sents[:-1])).strip(), sents[-1].strip()
    return (head + rest).strip(), ''


def _cut_tail(s: str, start: int) -> Tuple[str, str]:
    return s[:start].rstrip(' \t\n:;,-–'), s[start:].strip()


def _is_stem_img(im) -> bool:
    """Hình bộ quy tắc cắt hình (core/figure_rules) đã xác định thuộc CÂU DẪN."""
    try:
        from core.figure_rules import STEM_IMG_SUFFIX
    except Exception:
        STEM_IMG_SUFFIX = '_chung.png'
    return str(getattr(im, 'filename', '') or '').endswith(STEM_IMG_SUFFIX)


def _take_images(stem_mentions_fig: bool, prev, prev_own_text: str, members: list) -> list:
    # Hình đã được gắn chắc chắn với câu dẫn (theo vị trí trên trang, đuôi _chung.png)
    # → lấy đúng những hình đó, không đoán theo chữ "hình" trong đề. Nằm ở câu đứng
    # trước (đọc lớp chữ: câu dẫn dính đuôi câu trước) hoặc ở câu trong nhóm (ghép
    # với kết quả AI: hình câu dẫn gắn vào câu đầu nhóm)
    marked = []
    for holder in ([prev] if prev is not None else []) + list(members):
        found = [im for im in (holder.images or []) if _is_stem_img(im)]
        if found:
            holder.images = [im for im in holder.images if not _is_stem_img(im)]
            marked += found
    if marked:
        return marked
    if not stem_mentions_fig:
        return []
    if prev is not None and prev.images:
        if not _OWN_PIC_RE.search(prev_own_text or ''):
            imgs, prev.images = list(prev.images), []
            return imgs
        if len(prev.images) >= 2:
            return [prev.images.pop()]
    for x in members:
        if x.images:
            imgs, x.images = list(x.images), []
            return imgs
    return []


# Câu dẫn vắt dòng giữa danh sách số: "…cho Câu 28 và\nCâu 29: Đồ thị…" — AI/lớp chữ giữ
# chỗ xuống dòng → khi xuất, dòng "Câu 29: …" đứng ĐẦU dòng, trông như Câu 29 nằm
# TRƯỚC Câu 28 (Thầy báo "thứ tự câu bị đổi"). Nối lại thành 1 dòng.
_WRAP_NUM_RE = re.compile(
    r'((?:\bv[àa]|\bđ[ếe]n|\bt[ớo]i|[,\-–])\s*[*_]*)[ \t]*\n+[ \t]*(?=[*_]*\s*c[âa]u\s*\d)',
    re.IGNORECASE)


def join_wrapped_intro(text: str) -> str:
    return _WRAP_NUM_RE.sub(r'\1 ', text or '')


def _assign(members: list, stem: str, imgs: list) -> None:
    lead = members[0]
    gid = lead.group_id or ('g_' + uuid.uuid4().hex[:6])
    for x in members:
        x.group_id = gid
    if not (lead.shared_context or '').strip():     # AI đã tách sẵn thì giữ bản của AI
        lead.shared_context = stem
    lead.shared_context = join_wrapped_intro(lead.shared_context)
    lead.shared_images = list(lead.shared_images or []) + [
        im for im in imgs if im.filename not in {i.filename for i in (lead.shared_images or [])}]


def _members_from(qs: list, start_idx: int, numbers: List[int]) -> Tuple[int, list]:
    """Câu N..M liên tiếp bắt đầu từ vị trí ≥ start_idx → (vị trí câu N, [câu])."""
    for j in range(max(0, start_idx), len(qs)):
        if qs[j].number != numbers[0]:
            continue
        mem = [qs[j]]
        for k, n in enumerate(numbers[1:], 1):
            if j + k < len(qs) and qs[j + k].number == n:
                mem.append(qs[j + k])
            else:
                break
        return j, mem
    return -1, []


def _generic_instruction(numbers: List[int], qs: list) -> bool:
    """'Dùng dữ kiện trên trả lời câu 1 đến câu 18' phủ cả phần → hướng dẫn chung."""
    return len(qs) > 4 and len(numbers) >= 0.7 * len(qs)


# ── quy tắc chính ─────────────────────────────────────────────────────

def _link_section(sec) -> int:
    qs = sec.questions
    found = 0
    pending = []          # (các câu trong nhóm, câu đứng trước) → chia hình chung ở cuối

    # (A) Đoạn dẫn AI đã tách sẵn (shared_context) nhưng chưa có nhóm
    for i, q in enumerate(qs):
        if q.shared_context and not q.group_id:
            ns = list(getattr(q, '_shared_for', None) or [])     # AI báo kèm "shared_for"
            if not _valid_numbers(ns) or ns[0] != q.number:
                hit = find_intro(_unbold(q.shared_context))
                ns = hit[1] if hit and not hit[2] else []
            if not _valid_numbers(ns) or ns[0] != q.number:
                ns = [q.number, q.number + 1]
            _, mem = _members_from(qs, i, ns)
            if len(mem) >= 2:
                _assign(mem, q.shared_context, [])
                pending.append((mem, qs[i - 1] if i > 0 else None))
                found += 1

    # (B) Lời dẫn / tiêu đề phần chứa câu dẫn
    for attr in ('intro', 'label'):
        val = _unbold(getattr(sec, attr, '') or '')
        hit = find_intro(val)
        if not hit or hit[2]:
            continue
        m, ns, _ = hit
        if _generic_instruction(ns, qs):
            continue
        j, mem = _members_from(qs, 0, ns)
        if len(mem) < 2 or (mem[0].group_id and mem[0].shared_context):
            continue
        keep, stem = _cut_tail(val, m.start())
        setattr(sec, attr, keep)
        _assign(mem, stem, [])
        pending.append((mem, None))
        found += 1

    # (C) Đuôi đề / phương án cuối / ý cuối của câu đứng trước; đầu đề câu N
    i = 0
    while i < len(qs):
        q = qs[i]
        spots = [('text', None)]
        if q.options:
            spots.append(('options', len(q.options) - 1))
        if q.sub_items:
            spots.append(('sub_items', len(q.sub_items) - 1))
        for field, idx in spots:
            raw = q.text if field == 'text' else getattr(q, field)[idx]
            val = _unbold(raw)
            hit = find_intro(val)
            if not hit:
                continue
            m, ns, dangling = hit
            # Q4: câu dẫn vắt dòng → câu "giả" ngay sau mang số ở cuối danh sách
            fake = None
            if dangling:
                nxt = qs[i + 1] if i + 1 < len(qs) else None
                if (nxt is not None and nxt.number > ns[-1]
                        and nxt.number - ns[0] < MAX_GROUP
                        and any(x.number == ns[0] for x in qs[i + 2:])):
                    fake = nxt
                    ns = list(range(ns[0], nxt.number + 1))
                else:
                    continue
            if not _valid_numbers(ns) or _generic_instruction(ns, qs):
                continue
            leader_self = (field == 'text' and q.number == ns[0] and not val[:m.start()].strip())
            j, mem = _members_from(qs, i if leader_self else i + 1, ns)
            if len(mem) < 2:
                continue
            if mem[0].group_id and mem[0].shared_context and not leader_self:
                # Nhóm đã có đoạn dẫn (AI tách sẵn) → chỉ gỡ bản trùng khỏi câu trước
                if field == 'text':
                    q.text, _ = _cut_tail(val, m.start())
                else:
                    getattr(q, field)[idx], _ = _cut_tail(val, m.start())
                continue
            if leader_self:
                stem, own = _split_leader_text(val, m)
                q.text = own
                imgs, prev = [], (qs[i - 1] if i > 0 else None)
            else:
                keep, stem = _cut_tail(val, m.start())
                if field == 'text':
                    q.text = keep
                else:
                    getattr(q, field)[idx] = keep
                    if not keep:
                        getattr(q, field).pop(idx)
                        if field == 'options' and getattr(q, 'option_images', None):
                            q.ensure_option_images()
                if fake is not None:
                    stem = stem.rstrip(' ,;') + ' ' + _unbold(f'Câu {fake.number}: {fake.text}').strip()
                imgs = list(fake.images) if fake is not None else []
                prev = q
            if fake is not None:
                qs.remove(fake)
                j, mem = _members_from(qs, i + 1, ns)
                if len(mem) < 2:
                    break
            _assign(mem, stem.strip(), imgs)
            pending.append((mem, prev))
            found += 1
            break
        i += 1

    # Q5 — chia hình chung TỪ NHÓM CUỐI LÊN: hình của nhóm sau hay bị dính vào câu
    # cuối của nhóm trước (đoạn dẫn nhóm sau dính đuôi câu đó) → nhóm sau phải lấy
    # trước, không thì nhóm trước "mượn" mất hình rồi nhóm sau không còn hình nào.
    pos = {id(x): k for k, x in enumerate(qs)}
    pending.sort(key=lambda t: pos.get(id(t[0][0]), 0))
    for mem, prev in reversed(pending):
        lead = mem[0]
        if lead.shared_images:
            continue
        lead.shared_images = _take_images(has_fig_ref(lead.shared_context), prev,
                                          prev.text if prev else '', mem)
    return found


def link_shared_stems(doc) -> int:
    """Áp bộ quy tắc câu ghép lên cả tài liệu (sửa tại chỗ). → số nhóm mới tìm thấy."""
    n = 0
    for sec in getattr(doc, 'sections', []) or []:
        if getattr(sec, 'is_theory', False) or not sec.questions:
            continue
        try:
            n += _link_section(sec)
        except Exception as e:                       # không bao giờ làm hỏng nhập đề
            print(f'[Câu ghép] Bỏ qua phần "{sec.label[:40]}": {e!r}', flush=True)
    return n


# ── PDF→Word (markdown) ───────────────────────────────────────────────

_DANGLING_LINE_RE = re.compile(
    r'(' + _NOUN + r'[^\n]{0,80}?' + _QW + r'\s*\**\s*\d{1,3}\s*\**\s*' + _SEP + r')[ \t]*\n+[ \t]*'
    r'(\**\s*(?:Câu|Bài)\s*\d{1,3})', re.IGNORECASE)


def fix_markdown_stems(md: str) -> str:
    """Markdown PDF→Word:
      - nối câu dẫn vắt dòng "…trả lời Câu 3 và\\nCâu 4: Một người…" (dòng 2 không
        được thành đầu "Câu 4" giả);
      - câu dẫn dính đuôi câu trước "…hàng đơn vị) Sử dụng thông tin sau cho câu 3
        và câu 4: …" → tách xuống đoạn riêng."""
    if not md:
        return md
    md = _DANGLING_LINE_RE.sub(r'\1 \2', md)
    out = []
    for line in md.split('\n'):
        hit = find_intro(_unbold(line)) if line and not line.lstrip().startswith(('|', '!', '<!--')) else None
        if hit and not hit[2]:
            m = hit[0]
            # vị trí trong dòng gốc (có thể có **): tìm lại theo chữ đầu câu dẫn
            key = _unbold(line)[m.start():m.start() + 12]
            k = line.find(key) if key else -1
            if k > 0 and line[:k].strip() and not line[:k].strip().endswith(('(', '[')):
                out.append(line[:k].rstrip())
                out.append('')
                out.append(line[k:].lstrip())
                continue
        out.append(line)
    return '\n'.join(out)
