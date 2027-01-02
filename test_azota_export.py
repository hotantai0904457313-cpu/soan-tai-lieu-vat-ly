"""
test_azota_export.py — xuất đề ĐÃ GIẢI ra form Azota (core/azota_export.py, theo skill
de-azota của Thầy): đọc đáp án từ lời giải AI, Thầy chọn tay thắng AI, không đoán khi
thiếu; file Word đúng form (đầu đề, PHẦN I–IV, Câu n., *B., *a), Lời giải:, Đáp án:,
Hết, Trang X/Y) và đọc lại được bằng đúng quy tắc của azota_check.py. Không gọi AI.
"""
import os
import re
import shutil
import sys
import tempfile

APP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP)
os.chdir(APP)
if sys.stdout:
    sys.stdout.reconfigure(encoding='utf-8')

from PIL import Image as PILImage
from core.document_model import Document, Section, Question, Image
from core import azota_export as az
from core.exporter import IMG_DIR, _correct_subs
import docx

ok = fail = 0


def check(name, cond, extra=''):
    global ok, fail
    if cond:
        ok += 1
        print('  PASS', name)
    else:
        fail += 1
        print('  FAIL', name, extra)


# ── bộ đọc lại đề theo ĐÚNG quy tắc azota_check.py (skill de-azota-cong-cu) ──
PART = re.compile(r"^\s*PH[ẦA]N\s+([IVX]+)", re.I)
QST = re.compile(r"^\s*Câu\s*(\d+)\s*[.:]\s*(.*)$")
MCQ = re.compile(r"(?:^|\t)[ ]*(\*?)([A-D])\.[ ]*([^\t]*)")
TF = re.compile(r"(?:^|\t)[ ]*(\*?)([a-d])\)[ ]*([^\t]*)")
SOL = re.compile(r"^\s*Lời giải\s*:?", re.I)
ANS = re.compile(r"^\s*Đáp án\s*:\s*(.*)$")


def azota_parse(path):
    d = docx.Document(path)
    part, qs, cur, in_sol = 'I', [], None, False
    for p in d.paragraphs:
        t = p.text.strip('\n')
        if not t.strip():
            continue
        m = PART.match(t)
        if m:
            part, cur, in_sol = m.group(1).upper(), None, False
            continue
        m = QST.match(t)
        if m:
            cur = {'part': part, 'n': int(m.group(1)), 'stem': m.group(2), 'opts': {},
                   'marked': set(), 'solution': [], 'answer': None}
            qs.append(cur)
            in_sol = False
            continue
        if cur is None:
            continue
        m = ANS.match(t)
        if m:
            cur['answer'] = m.group(1).strip()
            continue
        if SOL.match(t):
            in_sol = True
            rest = SOL.sub('', t).strip()
            if rest:
                cur['solution'].append(rest)
            continue
        if in_sol:
            cur['solution'].append(t.strip())
            continue
        found = MCQ.findall(t) or TF.findall(t)
        if found and re.match(r"^\s*\*?([A-D]\.|[a-d]\))", t):
            for star, lab, txt in found:
                cur['opts'][lab] = txt.strip()
                if star:
                    cur['marked'].add(lab)
        elif not cur['opts']:
            cur['stem'] += '\n' + t.strip()
    return qs


def Q(n, t, opts=None, subs=None, sol='', ca='', imgs=None, oimgs=None, **kw):
    return Question(number=n, text=t, options=opts or [], sub_items=subs or [],
                    ai_solution=sol, correct_answer=ca,
                    images=[Image(filename=f, width=400, height=300) for f in (imgs or [])],
                    option_images=[[Image(filename=f, width=300, height=300)] if f else []
                                   for f in (oimgs or [])], **kw)


print('== đọc đáp án từ lời giải AI')
check('Chọn B cuối lời giải', az.ai_mcq('$v = 10$ m/s => Chọn B') == 'B')
check('lấy lần CUỐI', az.ai_mcq('Chọn A làm gốc toạ độ. ... => Chọn C') == 'C')
check('Đáp án: **D**', az.ai_mcq('Vậy đáp án là **D**.') == 'D')
check('không bắt "chọn chiều dương"', az.ai_mcq('Chọn chiều dương là chiều chuyển động') == '')
check('Đ/S chuẩn', az.ai_tf('Giải thích... a) Đúng, b) Sai, c) Đúng, d) Sai') == [True, False, True, False])
check('"Sai số" không phải kết luận Sai',
      az.ai_tf('a) Sai số dụng cụ do giới hạn của thước. Kết luận: a) Đúng, b) Sai') [:2] == [True, False])
check('thiếu ý → None', az.ai_tf('a) Đúng, b) Sai') == [True, False, None, None])
check('Đáp số 56 °C', az.ai_short('$Q = 2,1.10^4$ J => Đáp số: 56 °C') == ('56', False))
check('Đáp số trong $…$ có biến', az.ai_short('=> Đáp số: $\\Delta t = 56^\\circ\\text{C}$') == ('56', False))
check('dấu chấm thập phân → phẩy', az.ai_short('=> Đáp số: $v = 2.5\\text{m/s}$') == ('2,5', False))
check('dạng khoa học bị nhận ra', az.ai_short('Đáp số: $1,9.10^5\\text{J}$') == ('1,9', True))
check('số âm', az.ai_short('Đáp số: −12 cm') == ('-12', False))
# Trước 31/12/2026 dấu độ bị coi là số mũ, còn {,} làm đứt con số: 36,87° lên Azota thành 36, 0{,}75 thành 0
for s, can in [
        (r'Đáp số: $36,87^\circ$', ('36,87', False)), (r'Đáp số: $0{,}75$ m', ('0,75', False)),
        (r'Đáp số: $2{,}5 \text{ m/s}$', ('2,5', False)),
        (r'=> Đáp số: $\alpha \approx 36,87^{\circ}$', ('36,87', False)), (r'Đáp số: $48,6 ^ { \circ }$.', ('48,6', False)),
        (r'Đáp số: $27,5^\circ\text{C}$', ('27,5', False)), (r'Đáp số: $-12{,}5^\circ\mathrm{C}$', ('-12,5', False)),
        (r'Đáp số: $36,87^0$', ('36,87', False)), (r'Đáp số: $27,5^{o}$C', ('27,5', False)), ('Đáp số: 36.87°', ('36,87', False)),
        (r'Đáp số: $45^\circ$', ('45', False)), (r'Đáp số: $1{.}200$ N', ('1200', False)),
        # dạng khoa học a.10^n vẫn phải nhận ra (để trống + ghi chú, không lấy phần a làm đáp án)
        (r'Đáp số: $2,5.10^{-3}$ J', ('2,5', True)), (r'Đáp số: $2{,}5.10^{-3}$ J', ('2,5', True)),
        (r'Đáp số: $2,5 \cdot 10^{-3}$ J', ('2,5', True)), (r'Đáp số: $2.5 \times 10^3$ J', ('2,5', True)),
        (r'Đáp số: $6.10^{23}$', ('6', True)), (r'Đáp số: $1,6.10 ^ {-19}$ C', ('1,6', True))]:
    check(f'đáp số {s}', az.ai_short(s) == can, az.ai_short(s))
check('1.200 là nghìn', az._norm_num('1.200') == '1200')
check('ĐSĐ? Thầy ghi tay', az.manual_tf('ĐSĐ?') == [True, False, True, None])
check('dạng sai → None', az.manual_tf('ĐS') is None)

TMP = tempfile.mkdtemp(prefix='azota_test_')
pngs = []
for i in range(6):
    name = f'azota_test_{os.getpid()}_{i}.png'
    PILImage.new('RGB', (200, 150), (255, 255, 255)).save(os.path.join(IMG_DIR, name))
    pngs.append(name)
try:
    doc = Document(title='de kiem tra 15 phut — chat ran', sections=[
        Section(type='ly_thuyet', label='LÝ THUYẾT', is_theory=True,
                questions=[Q(1, 'Sự nóng chảy là gì?')]),
        Section(type='trac_nghiem_lua_chon', label='PHẦN I. TRẮC NGHIỆM', intro='Thí sinh trả lời từ câu 1 đến câu 4.',
                questions=[
                    Q(1, 'Câu 1: Hiện tượng chất rắn chuyển sang lỏng gọi là',
                      ['A. hóa hơi.', 'B. nóng chảy.', 'C. đông đặc.', 'D. ngưng tụ.'],
                      sol='Định nghĩa sự nóng chảy. => Chọn B'),
                    Q(2, 'Tốc độ $v = \\frac{s}{t}$ của vật là',
                      ['A. $2\\text{m/s}$', 'B. $4\\text{m/s}$', 'C. $6\\text{m/s}$', 'D. $8\\text{m/s}$'],
                      sol='$v = 8/2 = 4$ m/s => Chọn B', ca='C'),          # Thầy chọn C thắng AI
                    Q(3, 'Câu không có đáp án', ['A. x', 'B. y', 'C. z', 'D. t']),
                    Q(4, 'Đồ thị nào đúng?', ['A.', 'B.', 'C.', 'D.'], sol='=> Chọn D',
                      oimgs=pngs[:4], imgs=[pngs[4]]),
                ]),
        Section(type='dung_sai', label='PHẦN II. ĐÚNG – SAI', questions=[
            Q(1, 'Về chất rắn kết tinh:', subs=['a) Có nhiệt độ nóng chảy xác định.', 'b) Không có cấu trúc tinh thể.',
                                                 'c) Muối ăn là chất rắn kết tinh.', 'd) Thủy tinh là chất rắn kết tinh.'],
              sol='Chất rắn kết tinh có cấu trúc tinh thể.\na) Đúng, b) Sai, c) Đúng, d) Sai'),
            Q(2, 'Câu thiếu kết luận', subs=['a) x', 'b) y', 'c) z', 'd) t'], sol='a) Đúng, b) Sai', ca='??ĐS'),
        ]),
        Section(type='tra_loi_ngan', label='PHẦN III. TRẢ LỜI NGẮN', questions=[
            Q(1, 'Nhiệt độ nóng chảy của thiếc bằng bao nhiêu °C?', sol='Tra bảng. => Đáp số: 232 °C'),
            Q(2, 'Nhiệt lượng cần cung cấp (J)?', sol='$Q = mc\\Delta t$ => Đáp số: $1,9.10^5\\text{J}$'),
            Q(3, 'Hai câu ghép sau', sol='=> Đáp số: 0.5', group_id='g1',
              shared_context='Sử dụng thông tin sau cho câu 3 và câu 4: Một khối nước đá 2 kg ở 0 °C.',
              shared_images=[Image(filename=pngs[5], width=400, height=300)]),
            Q(4, 'Câu sau của nhóm', sol='=> Đáp số: 12345', group_id='g1'),
        ]),
        Section(type='tu_luan', label='PHẦN IV. TỰ LUẬN', questions=[
            Q(1, 'Cho mạch điện như hình.', subs=['a) Tính điện trở tương đương.', 'b) Tính cường độ dòng điện.'],
              sol='a) $R = 10\\,\\Omega$\nb) $I = 2$ A'),
        ]),
    ])

    print('== bảng xem trước')
    pj = az.plan_json(az.build_plan(doc))
    kinds = [p['kind'] for p in pj['parts']]
    check('bỏ phần lý thuyết, đủ 4 phần theo thứ tự', kinds == ['mcq', 'tf', 'short', 'essay'], kinds)
    check('số La Mã theo thứ tự xuất hiện', [p['roman'] for p in pj['parts']] == ['I', 'II', 'III', 'IV'])
    check('ghi lại phần bị bỏ', pj['skipped'] and 'LÝ THUYẾT' in pj['skipped'][0], pj['skipped'])
    mc = pj['parts'][0]['questions']
    check('AI chọn B', mc[0]['answer'] == 'B' and mc[0]['source'] == 'ai')
    check('Thầy chọn C thắng AI + ghi chú lệch', mc[1]['answer'] == 'C' and mc[1]['source'] == 'thay'
          and any('lời giải AI chọn B' in n for n in mc[1]['notes']), mc[1])
    check('không đoán khi thiếu đáp án', mc[2]['answer'] == '' and mc[2]['notes'], mc[2])
    tf = pj['parts'][1]['questions']
    check('Đ/S từ lời giải', tf[0]['answer'] == 'ĐSĐS' and not tf[0]['notes'], tf[0])
    check('? theo AI, còn lại Thầy ghi', tf[1]['answer'] == 'ĐSĐS' and tf[1]['source'] == 'thay', tf[1])
    sh = pj['parts'][2]['questions']
    check('trả lời ngắn 232', sh[0]['answer'] == '232' and not sh[0]['notes'])
    check('dạng khoa học → số nguyên + ghi chú', sh[1]['answer'] == '190000' and '1,9.10' in sh[1]['notes'][0] and '4 ký tự' in sh[1]['notes'][1], sh[1])
    check('0.5 → 0,5', sh[2]['answer'] == '0,5')
    check('quá 4 ký tự → ghi chú', any('4 ký tự' in n for n in sh[3]['notes']), sh[3])
    check('tiêu đề mặc định viết hoa', az.default_title(doc) == 'DE KIEM TRA 15 PHUT — CHAT RAN')

    print('== file Word form Azota')
    out = os.path.join(TMP, 'De_Azota.docx')
    rep = az.export_azota(doc, out, title='ĐỀ KIỂM TRA 15 PHÚT — CHẤT RẮN', header=None)
    d = docx.Document(out)
    texts = [p.text for p in d.paragraphs]
    check('đầu đề Sở + Trường ở đầu trang', texts[:3] == ['SỞ GIÁO DỤC VÀ ĐÀO TẠO TP. HỒ CHÍ MINH',
                                                       'TRƯỜNG THPT HÀ HUY TẬP', 'ĐỀ KIỂM TRA 15 PHÚT — CHẤT RẮN'], texts[:3])
    check('dòng Trường in đậm, dòng Sở chữ thường',
          d.paragraphs[1].runs[0].bold and not d.paragraphs[0].runs[0].bold)
    check('không có bảng nào (Azota dễ vỡ bảng)', len(d.tables) == 0)
    check('tên phần đúng form', 'PHẦN II: TRẮC NGHIỆM ĐÚNG SAI' in texts and 'PHẦN IV: TỰ LUẬN' in texts)
    check('bỏ lời dẫn phần cũ', not any('Thí sinh trả lời' in t for t in texts))
    check('"Câu 1:" gốc không lặp', 'Câu 1. Hiện tượng chất rắn chuyển sang lỏng gọi là' in texts)
    check('kết thúc "Hết"', texts[-1] == 'Hết')
    ftr = d.sections[0].footer.paragraphs[0]._p.xml
    check('chân trang Trang PAGE/NUMPAGES', 'PAGE' in ftr and 'NUMPAGES' in ftr and 'Trang' in ftr)
    check('Times New Roman 12', d.styles['Normal'].font.name == 'Times New Roman'
          and d.styles['Normal'].font.size.pt == 12)
    p_mc1 = next(p for p in d.paragraphs if p.text.startswith('A. hóa hơi.'))
    labels = [(r.text, r.bold) for r in p_mc1.runs if r.bold]
    check('4 phương án ngắn 1 dòng, nhãn *B. in đậm', p_mc1.text.count('\t') == 3
          and ('*B. ', True) in labels, labels)
    check('công thức giữ $…$ cho AIOMT', any('$v = \\frac{s}{t}$' in t for t in texts))
    p_img = next(p for p in d.paragraphs if p.text.startswith('A.') and 'graphicData' in p._p.xml)
    check('hình phương án nằm TRÊN DÒNG, cạnh nhãn', 'wp:inline' in p_img._p.xml and 'wp:anchor' not in p_img._p.xml)
    check('đủ hình (6 hình riêng + hình chung lặp ở 2 câu ghép)', rep['pics_put'] == rep['pics_want'] == 7, rep)
    check('câu tự luận: ý a), b) không đứng đầu dòng', not any(re.match(r'\s*[ab]\)', t) for t in
                                                               texts[texts.index('PHẦN IV: TỰ LUẬN'):]))
    check('lời giải tự luận dòng b) nối vào dòng trước', any('R = 10' in t and 'b)' in t and t.startswith('Lời giải') for t in texts))

    print('== đọc lại bằng quy tắc azota_check.py')
    qs = azota_parse(out)
    by = {}
    for q in qs:
        by.setdefault(q['part'], []).append(q)
    check('số câu từng phần', {k: len(v) for k, v in by.items()} == {'I': 4, 'II': 2, 'III': 4, 'IV': 1},
          {k: len(v) for k, v in by.items()})
    check('đáp án phần I', [''.join(sorted(q['marked'])) for q in by['I']] == ['B', 'C', '', 'D'])
    check('4 phương án mỗi câu', all(len(q['opts']) == 4 for q in by['I']))
    check('phần II: ý Đúng có *', [''.join(sorted(q['marked'])) for q in by['II']] == ['ac', 'ac'])
    check('phần III: dòng Đáp án', [q['answer'] for q in by['III']] == ['232', '190000', '0,5', '12345'])
    check('lời giải nằm đúng câu', by['I'][0]['solution'] and 'nóng chảy' in by['I'][0]['solution'][0])
    check('câu ghép: cả 2 câu mang dữ liệu chung',
          all('Một khối nước đá 2 kg' in q['stem'] for q in by['III'][2:4]), [q['stem'] for q in by['III'][2:4]])
    check('tự luận không bị hiểu thành Đúng/Sai', not by['IV'][0]['opts'])

    print('== tuỳ chọn')
    out2 = os.path.join(TMP, 'De2.docx')
    az.export_azota(doc, out2, header=[], with_solutions=False)
    t2 = [p.text for p in docx.Document(out2).paragraphs]
    check('header=[] → không đầu đề', t2[0] == 'DE KIEM TRA 15 PHUT — CHAT RAN', t2[:2])
    check('không kèm lời giải: chỉ còn "Lời giải:" trống của câu trả lời ngắn',
          [t for t in t2 if t.startswith('Lời giải')] == ['Lời giải:'] * 4, [t for t in t2 if 'Lời giải' in t])
    check('vẫn giữ đáp án * khi bỏ lời giải', '*B. ' in '\n'.join(t2))
    check('xuất Word bản đáp án dùng Đ/S Thầy ghi', _correct_subs(doc.sections[2].questions[1]) == {'a', 'c'})
    try:
        az.export_azota(Document(sections=[Section(type='ly_thuyet', is_theory=True,
                                                   questions=[Q(1, 'x')])]), out2)
        check('tài liệu không có câu hỏi → báo lỗi', False)
    except ValueError:
        check('tài liệu không có câu hỏi → báo lỗi', True)

    print('== đáp số có độ, có {,}: đi trọn tới dòng "Đáp án:" của file Word')
    out4 = os.path.join(TMP, 'De4.docx')
    az.export_azota(Document(sections=[Section(type='tra_loi_ngan', questions=[
        Q(1, 'Dây treo lệch bao nhiêu độ?', sol='$\\tan\\alpha = 0,75$ => Đáp số: $\\alpha \\approx 36,9^\\circ$'),
        Q(2, 'Quãng đường (m)?', sol='$s = v.t$ => Đáp số: $0{,}75$ m'),
        Q(3, 'Năng lượng (J)?', sol='=> Đáp số: $2{,}5.10^{-3}$ J')])]), out4)
    check('36,9° và 0{,}75 không bị cắt, dạng khoa học ra số thập phân',
          [q['answer'] for q in azota_parse(out4)] == ['36,9', '0,75', '0,0025'], [q['answer'] for q in azota_parse(out4)])

    print('== Azota chỉ nhận số nguyên, số thập phân: chỉ đổi ở phần trả lời ngắn, câu giữ nguyên phần')
    pi = lambda so, ca='', de='Tốc độ cực đại (cm/s)?': Q(so, de, sol='$v = 20\\pi$ => Đáp số: $20\\pi$ cm/s', ca=ca)  # noqa: E731
    d5 = Document(sections=[Section(type='tra_loi_ngan', intro='Kết quả làm tròn đến hàng đơn vị.', questions=[pi(1), pi(2, '1/3'), pi(3, '62,8')]),
                            Section(type='tra_loi_ngan', questions=[pi(1), Q(2, 'Lực?', sol='=> Đáp số: Hợp lực 1000 N, ngược hướng'), Q(3, 'x?', sol='=> Đáp số: $x = 5\\cos(4\\pi t)$ cm')]),
                            Section(type='tu_luan', questions=[pi(1)])])
    p5 = az.plan_json(az.build_plan(d5))['parts']
    check('làm tròn theo lời dẫn của phần; Thầy gõ 1/3 cũng ra số; Thầy gõ số thì giữ', [r['answer'] for r in p5[0]['questions']] == ['63', '0,33', '62,8'], p5[0]['questions'])
    check('không dặn làm tròn: vừa 4 ô; đáp số không phải một con số: để trống + ghi chú',
          [r['answer'] for r in p5[1]['questions']] == ['62,8', '', ''] and all('chưa phải một con số' in r['notes'][0] for r in p5[1]['questions'][1:]), p5[1]['questions'])
    check('đổi số thì nói cho Thầy', '20π' in p5[1]['questions'][0]['notes'][0] and '62,8' in p5[1]['questions'][0]['notes'][0], p5[1]['questions'][0])
    check('ba phần vẫn là ba phần, tự luận không bị đụng', [(p['kind'], len(p['questions'])) for p in p5] == [('short', 3), ('short', 3), ('essay', 1)] and not p5[2]['questions'][0]['notes'], p5[2])

    ds6 = [Section(type='tra_loi_ngan', label='PHẦN III. TRẢ LỜI NGẮN (kết quả làm tròn đến hàng phần mười)', questions=[Q(1, 'Thời gian (s)?', sol='=> Đáp số: $\\frac{1}{3}$ s'), Q(2, 'Tốc độ?', sol='=> Đáp số: 62,84 cm/s')]),
           Section(type='tra_loi_ngan', questions=[Q(1, 'Phát biểu nào đúng?', ca='1;3;4'), Q(2, 'Điện tích?', ca='1,6.10^-19'), Q(3, 'Điện tích?', sol='=> Đáp số: 1,6.10^-19 C'),
                                                   Q(4, 'Cảm ứng từ bằng $x.10^{-2}$ T. Tìm x.', sol='=> Đáp số: 0,03 T')])]
    p6 = az.plan_json(az.build_plan(Document(sections=ds6)))['parts']
    check('làm tròn ghi ở tên phần cũng theo; số AI ghi thừa chữ số thì làm tròn và báo', [r['answer'] for r in p6[0]['questions']] == ['0,3', '62,8']
          and 'làm tròn theo đề' in p6[0]['questions'][1]['notes'][0], p6[0]['questions'])
    check('Thầy gõ nhiều giá trị, số quá nhỏ: giữ nguyên chữ Thầy + ghi chú', [r['answer'] for r in p6[1]['questions'][:2]] == ['1;3;4', '1,6.10^-19']
          and all('không phải số' in r['notes'][0] for r in p6[1]['questions'][:2]), p6[1]['questions'][:2])
    check('lời nhắc ghi đủ số mũ', '10⁻¹⁹' in p6[1]['questions'][2]['notes'][0], p6[1]['questions'][2])
    check('số mũ hai chữ số không bị cắt; đề hỏi hệ số thì ra hệ số', [r['answer'] for r in p6[1]['questions'][2:]] == ['', '3'], p6[1]['questions'][2:])

    check('"a)20 N …" dính số cũng nối vào dòng trước', az._join_risky(['Cho:', 'a)20 N là lực nào?', 'A.5 m']) == ['Cho: a)20 N là lực nào?', 'A.5 m'], az._join_risky(['Cho:', 'a)20 N là lực nào?', 'A.5 m']))

    print('== lời giải AI lỗi ký tự điều khiển (LaTeX một dấu \\)')
    bad = Document(sections=[Section(type='trac_nghiem_lua_chon', questions=[
        Q(1, 'Vận tốc $v = \x0crac{s}{t}$ là', ['A. $1\text{m/s}$', 'B. $2\text{m/s}$', 'C. 3', 'D. 4'],
          sol='$v = \x0crac{4}{2} = 2$ => Chọn B')])])
    out3 = os.path.join(TMP, 'De3.docx')
    try:
        az.export_azota(bad, out3)
        t3 = '\n'.join(p.text for p in docx.Document(out3).paragraphs)
        check('không sập, khôi phục \\frac', '\\frac{s}{t}' in t3 and '\x0c' not in t3, t3)
        q3 = azota_parse(out3)[0]
        check('tab lạc không cắt sai phương án', len(q3['opts']) == 4 and q3['marked'] == {'B'}
              and '\\mathrm{m/s}' in q3['opts']['A'], q3['opts'])   # \text → \mathrm khi xuất (VPT)
    except Exception as e:
        check('không sập, khôi phục \\frac', False, repr(e))
finally:
    for n in pngs:
        try:
            os.remove(os.path.join(IMG_DIR, n))
        except OSError:
            pass
    shutil.rmtree(TMP, ignore_errors=True)

print(f'{ok} PASS, {fail} FAIL')
sys.exit(1 if fail else 0)
