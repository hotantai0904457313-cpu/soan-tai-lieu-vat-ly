# -*- coding: utf-8 -*-
"""Tài liệu MẪU (đúng nội dung trang mẫu Thầy đã duyệt: Chủ đề 2 — Phương trình dao động điều hoà) và
tài liệu nhỏ để THỬ VPT. Dùng cho: 3 file Word mẫu, bộ test, file gửi Thầy chạy VPT.

Lời giải đã soát bằng tay: xem chú thích cạnh từng câu.
"""


def _model():
    from core.document_model import Document, Section, Question
    return Document, Section, Question


def duyet_muc(sec, q, n: int, muc: dict):
    """Ghi mức độ như thể Thầy đã duyệt ở bảng Azota (băm đúng bản đề hiện tại). muc = {'chung': 'B'} …"""
    from . import _app
    it = _app.plan_question(sec, q, _app.section_kind(sec), n)
    q.levels = {k: {'level': v, 'hash': it['lv']['hash']} for k, v in muc.items()}


_PT = r'$x = A\cos(\omega t + \varphi)$'
LT1 = ('1. Phương trình dao động điều hoà: ' + _PT + r' trong đó $x$ là li độ; $A$ là biên độ ($A > 0$); '
       r'$\omega$ là tần số góc (rad/s); $(\omega t + \varphi)$ là pha dao động ở thời điểm $t$; '
       r'$\varphi$ là pha ban đầu (rad).' '\n'
       r'2. Chu kì, tần số: $T = \frac{2\pi}{\omega} = \frac{\Delta t}{N}$ $f = \frac{1}{T} = \frac{\omega}{2\pi}$ '
       r'với $N$ là số dao động toàn phần vật thực hiện trong thời gian $\Delta t$; $T$ đo bằng giây (s), '
       r'$f$ đo bằng héc (Hz).')
LT2 = (r'3. Tốc độ và gia tốc cực đại: $v_{max} = \omega A$ $a_{max} = \omega^2A$ Tốc độ cực đại khi vật qua '
       r'vị trí cân bằng; gia tốc có độ lớn cực đại ở hai biên. Chiều dài quỹ đạo $L = 2A$.')
PP = ('Phương pháp. So sánh phương trình đã cho với ' + _PT + r' để đọc $A$, $\omega$, $\varphi$, rồi dùng '
      'các công thức ở mục I.')


def _cau(Q, text, dong, giai='', dap='', opts=(), subs=(), kind=''):
    q = Q(text=text, options=list(opts), sub_items=list(subs), correct_answer=dap, ai_solution=giai, kind=kind)
    q.answer_lines = dong               # trường sẽ có chính thức ở GĐ 2 — bộ dàn trang đã đọc sẵn
    return q


def _danh_so(doc):
    """Số câu của "tài liệu gốc" mẫu: Câu 1…n liền mạch qua các Dạng, ví dụ đánh số riêng (bộ dàn trang
    mặc định in đúng số đang có trong tài liệu — mau.DANH_SO_MAC_DINH = 'giu')."""
    n = v = 0
    for s in doc.sections:
        for q in s.questions:
            if q.kind == 'vi_du':
                v += 1
                q.number = v
            else:
                n += 1
                q.number = n
    return doc


def tai_lieu_mau():
    """→ (Document, {'so_dong': {...}}) — 1 ví dụ + 12 câu, đủ 4 loại câu và 4 mức độ."""
    Document, Section, Question = _model()
    Q = Question
    vd1 = _cau(Q, r'Một vật dao động điều hoà theo phương trình $x = 5\cos\left(4\pi t + \frac{\pi}{3}\right)$ (cm), '
               r'$t$ tính bằng giây. Xác định biên độ, chu kì và pha ban đầu của dao động.', 3,
               r'$A = 5$ cm; $\omega = 4\pi$ rad/s $\Rightarrow T = \frac{2\pi}{\omega} = 0,5$ s; '
               r'$\varphi = \frac{\pi}{3}$ rad.', kind='vi_du')
    s1 = Section(type='ly_thuyet', label='LÝ THUYẾT', intro=LT1, is_theory=True, questions=[vd1])
    s2 = Section(type='ly_thuyet', label='', intro=LT2, is_theory=True)

    d1 = [
        _cau(Q, r'Một vật dao động điều hoà với phương trình $x = 4\cos(2\pi t)$ (cm). Biên độ dao động của vật là', 0,
             'So với ' + _PT + r': $A = 4$ cm. Chọn B.', 'B',
             ['A. 2 cm.', 'B. 4 cm.', 'C. 8 cm.', r'D. $2\pi$ cm.']),
        _cau(Q, r'Chu kì của dao động $x = 6\cos\left(5\pi t + \frac{\pi}{6}\right)$ (cm), $t$ tính bằng giây, là', 2,
             r'$\omega = 5\pi$ rad/s $\Rightarrow T = \frac{2\pi}{\omega} = 0,4$ s. Chọn B.', 'B',
             ['A. 0,2 s.', 'B. 0,4 s.', 'C. 2,5 s.', 'D. 5 s.']),
        # a_max = (2π)²·0,1 = 3,95 m/s²; x(0) = 10cos(−π/2) = 0; f = 1 Hz
        _cau(Q, r'Một vật dao động điều hoà theo phương trình $x = 10\cos\left(2\pi t - \frac{\pi}{2}\right)$ (cm), '
             r'$t$ tính bằng giây.', 3,
             r'a) Đúng. b) Sai: $f = \frac{\omega}{2\pi} = 1$ Hz. c) Đúng: $x(0) = 10\cos\left(-\frac{\pi}{2}\right) = 0$. '
             r'd) Đúng: $a_{max} = \omega^2A = (2\pi)^2 \cdot 0,1 \approx 3,9\ \mathrm{m/s^2}$.', 'ĐSĐĐ',
             subs=['a) Biên độ dao động là 10 cm.', 'b) Tần số dao động là 2 Hz.',
                   r'c) Tại $t = 0$ vật đi qua vị trí cân bằng.',
                   r'd) Gia tốc cực đại của vật xấp xỉ $3,9\ \mathrm{m/s^2}$.']),
        _cau(Q, r'Một vật dao động điều hoà theo phương trình $x = 4\cos(5\pi t)$ (cm), $t$ tính bằng giây. '
             'Trong 1 s vật thực hiện được bao nhiêu dao động toàn phần?', 2,
             r'$f = \frac{\omega}{2\pi} = \frac{5\pi}{2\pi} = 2,5$ Hz $\Rightarrow$ trong 1 s vật thực hiện 2,5 dao động.',
             '2,5'),
        # v_max = 10·8 = 80 cm/s
        _cau(Q, r'Một vật dao động điều hoà theo phương trình $x = 8\cos(10t)$ (cm), $t$ tính bằng giây. '
             'Tốc độ cực đại của vật là', 2,
             r'$v_{max} = \omega A = 10 \cdot 8 = 80$ cm/s. Chọn C.', 'C',
             ['A. 0,8 cm/s.', 'B. 8 cm/s.', 'C. 80 cm/s.', 'D. 800 cm/s.']),
        _cau(Q, r'Pha ban đầu của dao động $x = 3\cos\left(\pi t - \frac{\pi}{4}\right)$ (cm) là', 1,
             r'$\varphi = -\frac{\pi}{4}$ rad. Chọn B.', 'B',
             [r'A. $\frac{\pi}{4}$ rad.', r'B. $-\frac{\pi}{4}$ rad.', r'C. $\pi$ rad.', 'D. 3 rad.']),
        # a_max = (4π)²·0,05 = 16·10·0,05 = 8 m/s²
        _cau(Q, r'Một vật dao động điều hoà theo phương trình $x = 5\cos(4\pi t)$ (cm), $t$ tính bằng giây. '
             r'Lấy $\pi^2 = 10$. Gia tốc cực đại của vật bằng bao nhiêu $\mathrm{m/s^2}$?', 2,
             r'$a_{max} = \omega^2A = (4\pi)^2 \cdot 0,05 = 16 \cdot 10 \cdot 0,05 = 8\ \mathrm{m/s^2}$.', '8'),
        # ω = 4π; v_max = 16π = 50,3 cm/s
        _cau(Q, 'Một vật dao động điều hoà với chu kì 0,5 s và biên độ 4 cm. Tốc độ cực đại của vật xấp xỉ', 2,
             r'$\omega = \frac{2\pi}{T} = 4\pi$ rad/s $\Rightarrow v_{max} = \omega A = 16\pi \approx 50,3$ cm/s. Chọn C.',
             'C', ['A. 8,0 cm/s.', 'B. 25,1 cm/s.', 'C. 50,3 cm/s.', 'D. 100,5 cm/s.']),
    ]
    s3 = Section(type='bai_tap', label='Dạng 1. Đọc các đại lượng từ phương trình dao động', intro=PP, questions=d1)

    # quỹ đạo 8 cm → A = 4 cm; T = 2/5 = 0,4 s; ω = 5π rad/s; v_max = 20π cm/s
    ds = _cau(Q, 'Một chất điểm dao động điều hoà trên quỹ đạo dài 8 cm, thực hiện 5 dao động toàn phần trong 2 s.', 3,
              r'a) Sai: $A = \frac{8}{2} = 4$ cm. b) Đúng: $T = \frac{2}{5} = 0,4$ s. '
              r'c) Đúng: $\omega = \frac{2\pi}{T} = 5\pi$ rad/s. d) Đúng: $v_{max} = \omega A = 20\pi$ cm/s.', 'SĐĐĐ',
              subs=['a) Biên độ dao động là 8 cm.', 'b) Chu kì dao động là 0,4 s.',
                    r'c) Tần số góc của dao động là $5\pi$ rad/s.',
                    r'd) Tốc độ cực đại của chất điểm là $20\pi$ cm/s.'])
    s4 = Section(type='dung_sai', label='Dạng 2. Xét tính đúng – sai của các nhận định', questions=[ds])

    tl = [
        _cau(Q, r'Một vật dao động điều hoà trên quỹ đạo dài 12 cm và thực hiện 20 dao động toàn phần trong 10 s. '
             r'Lúc $t = 0$ vật ở biên dương. Viết phương trình dao động của vật.', 5,
             r'$A = \frac{12}{2} = 6$ cm; $T = \frac{10}{20} = 0,5$ s $\Rightarrow \omega = \frac{2\pi}{T} = 4\pi$ rad/s.'
             '\n' r'Lúc $t = 0$: $x = A \Rightarrow \varphi = 0$. Vậy $x = 6\cos(4\pi t)$ (cm).'),
        # VTCB → x = A/2 mất T/12 ⇒ T = 6 s; ω = π/3; v_max = 10π/3 ≈ 10,5 cm/s
        _cau(Q, r'Một vật dao động điều hoà với biên độ 10 cm. Thời gian ngắn nhất để vật đi từ vị trí cân bằng đến '
             r'vị trí có li độ $x = 5$ cm là 0,5 s. Tính tốc độ cực đại của vật.', 6,
             r'Đi từ vị trí cân bằng đến $x = \frac{A}{2}$ mất $\frac{T}{12} = 0,5$ s $\Rightarrow T = 6$ s.' '\n'
             r'$\omega = \frac{2\pi}{T} = \frac{\pi}{3}$ rad/s $\Rightarrow v_{max} = \omega A = \frac{10\pi}{3} \approx 10,5$ cm/s.'),
    ]
    s5 = Section(type='tu_luan', label='Dạng 3. Viết phương trình và bài toán thời gian', questions=tl)

    doc = Document(title='Chủ đề 2. Phương trình dao động điều hoà', grade=11, doc_type='phieu_bai_tap',
                   sections=[s1, s2, s3, s4, s5])
    for n, (q, m) in enumerate(zip(d1, ['B', 'H', 'H', 'H', 'H', 'B', 'VD', 'VD']), 1):
        # câu Đúng–Sai nằm trong phần trộn nhiều dạng cũng có mức từng ý
        duyet_muc(s3, q, n, {'a': 'B', 'b': 'H', 'c': 'H', 'd': 'VD'} if q.sub_items else {'chung': m})
    duyet_muc(s4, ds, 1, {'a': 'B', 'b': 'H', 'c': 'H', 'd': 'VD'})
    duyet_muc(s5, tl[0], 1, {'chung': 'VD'})
    duyet_muc(s5, tl[1], 2, {'chung': 'VDC'})
    return _danh_so(doc)


def tai_lieu_thu_vpt():
    """Bản gốc NHỎ (1 trang) để Thầy chạy VPT / AIOMT rồi gửi lại: đủ mọi kiểu đoạn TL-*, công thức có ở
    đề, phương án, ý Đúng–Sai và lời giải."""
    Document, Section, Question = _model()
    day = tai_lieu_mau()
    s1, s2, s3, s4, s5 = day.sections
    s3.questions = [s3.questions[i] for i in (0, 3, 5)]
    for n, q in enumerate(s3.questions, 1):
        if q.levels:
            duyet_muc(s3, q, n, {i: v['level'] for i, v in q.levels.items()})
    s5.questions = s5.questions[:1]
    return _danh_so(Document(title='Thử VPT — tài liệu bài tập (bản gốc)', grade=11, doc_type='phieu_bai_tap',
                             sections=[s1, s3, s4, s5]))
