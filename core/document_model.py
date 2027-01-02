"""
Mô hình dữ liệu tài liệu Vật lý.
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
import json
import uuid

from core.latex_normalize import bo_dieu_khien


SECTION_TYPES = {
    'trac_nghiem_lua_chon': 'PHẦN I. TRẮC NGHIỆM LỰA CHỌN',
    'dung_sai':             'PHẦN II. ĐÚNG – SAI',
    'tra_loi_ngan':         'PHẦN III. TRẢ LỜI NGẮN',
    'tu_luan':              'PHẦN IV. TỰ LUẬN',
    'ly_thuyet':            'LÝ THUYẾT',
    'bai_tap':              'BÀI TẬP',
    'khac':                 'NỘI DUNG KHÁC',
}

DOC_TYPES = {
    'de_thi':        'Đề kiểm tra / Đề thi',
    'phieu_bai_tap': 'Phiếu bài tập',
    'bai_giang':     'Bài giảng',
    'khac':          'Khác',
}


ANSWER_LINES_MAX = 40
ANSWER_LINE_KINDS = ('mcq', 'tf', 'short', 'essay', 'vi_du')


def clean_answer_lines(v) -> Optional[int]:
    """Số dòng kẻ làm bài của MỘT câu: 0…40, hoặc None = chưa đặt riêng (theo mặc định của loại câu)."""
    if v is None or v == '' or isinstance(v, bool):
        return None
    try:
        n = int(float(v))
    except (TypeError, ValueError):
        return None
    return max(0, min(ANSWER_LINES_MAX, n))


def clean_answer_lines_default(d) -> Dict[str, int]:
    """Số dòng mặc định theo loại câu của tài liệu: chỉ giữ khoá hợp lệ + số 0…40."""
    out = {}
    for k in ANSWER_LINE_KINDS:
        n = clean_answer_lines((d or {}).get(k)) if isinstance(d, dict) else None
        if n is not None:
            out[k] = n
    return out


class _SachChu:
    """LaTeX viết một dấu "\\" trong JSON thành kí tự điều khiển ("\\frac" → "\\x0crac"): làm văng lỗi xuất Word, và strip() coi vài kí tự là
    khoảng trắng nên cắt mất. Chữa ngay khi dựng câu, phần, tài liệu, để mọi đường xuất và mọi lời gọi AI đều nhận chữ sạch."""
    _CHU = ()

    def __post_init__(self):
        for k in self._CHU:
            v = getattr(self, k)
            if isinstance(v, str):
                setattr(self, k, bo_dieu_khien(v))
            elif isinstance(v, list):
                setattr(self, k, [bo_dieu_khien(x) if isinstance(x, str) else x for x in v])


@dataclass
class Image:
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    filename: str = ''      # tên file ảnh đã xử lý, lưu trong data/uploads/images/
    width: int = 0
    height: int = 0
    caption: str = ''
    # Mô tả JSON của hình do app vẽ (core/ve_vecto.py) để vẽ lại khi đổi số; None = ảnh thường
    mo_ta: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict:
        d = {'id': self.id, 'filename': self.filename,
             'width': self.width, 'height': self.height, 'caption': self.caption}
        if self.mo_ta:
            d['mo_ta'] = self.mo_ta
        return d

    _KEYS = ('id', 'filename', 'width', 'height', 'caption', 'mo_ta')

    @staticmethod
    def from_dict(d: Dict) -> 'Image':
        # Lọc key lạ — Image(**d) từng vỡ khi JSON có thêm trường
        return Image(**{k: v for k, v in (d or {}).items() if k in Image._KEYS})


@dataclass
class Question(_SachChu):
    _CHU = ('text', 'options', 'sub_items', 'correct_answer', 'ai_solution', 'shared_context')
    id: str = field(default_factory=lambda: 'q_' + str(uuid.uuid4())[:8])
    number: int = 1
    text: str = ''
    options: List[str] = field(default_factory=list)    # A., B., C., D.
    sub_items: List[str] = field(default_factory=list)  # a), b), c), d) cho đúng-sai
    correct_answer: str = ''
    ai_solution: str = ''
    show_solution: bool = True
    # Hình của LỜI GIẢI (hình vectơ app tự vẽ, hoặc Thầy thêm). Chỉ in cùng lời giải: không vào băm mức độ,
    # không gửi AI như hình đề, không được có trong Bản HS.
    solution_images: List[Image] = field(default_factory=list)
    images: List[Image] = field(default_factory=list)
    # Hình của TỪNG phương án, song song với options (câu "4 phương án là 4 đồ thị").
    # Rỗng/thiếu → coi như phương án không có hình (tương thích tài liệu cũ).
    option_images: List[List[Image]] = field(default_factory=list)
    raw_html: str = ''   # HTML gốc từ file import
    # Câu ghép — 1 đoạn dữ liệu dùng chung cho nhiều câu liên tiếp ("Sử dụng dữ liệu
    # sau để trả lời Câu 5 và Câu 6: …"). Mọi câu trong nhóm có cùng group_id; đoạn
    # dữ liệu + hình chung CHỈ lưu ở câu ĐẦU nhóm (xem core/shared_stem.py).
    group_id: str = ''
    shared_context: str = ''
    shared_images: List[Image] = field(default_factory=list)
    # Mức độ nhận thức (Biết–Hiểu–VD–VDC) — xem core/muc_do.py, docs/QUY-TAC-MUC-DO-NHAN-THUC.md.
    # level_ai: lần AI phân tích gần nhất (CHỈ là đề xuất). levels: mức THẦY duyệt theo từng
    # ý {'chung'|'a'..'d': {'level': 'VD', 'hash': <băm nội dung câu lúc duyệt>}} — AI không
    # bao giờ ghi vào đây; sửa đề → băm đổi → mức đã duyệt hết hiệu lực, phải duyệt lại.
    level_ai: Optional[Dict[str, Any]] = None
    levels: Dict[str, Any] = field(default_factory=dict)
    # Loại mục: '' = câu hỏi / bài tập (in "Câu n."), 'vi_du' = ví dụ / bài mẫu / minh hoạ
    # (in "Ví dụ n."). Nhận diện ở core/question_kind.py; Thầy đổi tay được trên editor.
    kind: str = ''
    # Số DÒNG KẺ cho học sinh làm bài dưới câu này trong tài liệu bài tập (gói tai_lieu/): 0…40;
    # None = chưa đặt riêng → theo Document.answer_lines_default của loại câu. Bản GV in lời giải ở đó.
    answer_lines: Optional[int] = None
    # Câu tạo bằng cách đổi số liệu (core/rut_khuon.py): băm câu gốc, khuôn, hạt giống, bộ số — đủ để dựng
    # lại đúng câu này. 'goc' = nội dung câu gốc khi câu mới ĐÃ THAY câu gốc trong tài liệu (để trả lại được).
    nguon_goc: Optional[Dict[str, Any]] = None
    # Clip giải bài (core/kho_clip.py): {'chon': Thầy đã tick, 'ma': 'L10-B18-C001', 'bai': 'L10-B18', 'bam': băm đề lúc gắn mã};
    # None = chưa đụng tới. Kho clip mới là nơi giữ sự thật: mất trường này thì app vẫn nhận ra câu trùng bằng nội dung.
    clip: Optional[Dict[str, Any]] = None

    def ensure_option_images(self) -> List[List[Image]]:
        """Đưa option_images về đúng độ dài options (thêm [] / cắt bớt)."""
        n = len(self.options)
        oi = [list(x or []) for x in (self.option_images or [])][:n]
        while len(oi) < n:
            oi.append([])
        self.option_images = oi
        return oi

    def has_images(self) -> bool:
        return bool(self.images) or any(bool(x) for x in (self.option_images or []))

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'number': self.number,
            'text': self.text,
            'options': self.options,
            'sub_items': self.sub_items,
            'correct_answer': self.correct_answer,
            'ai_solution': self.ai_solution,
            'show_solution': self.show_solution,
            'solution_images': [img.to_dict() for img in (self.solution_images or [])],
            'images': [img.to_dict() for img in self.images],
            'option_images': [[img.to_dict() for img in (lst or [])]
                              for lst in (self.option_images or [])],
            'raw_html': self.raw_html,
            'group_id': self.group_id,
            'shared_context': self.shared_context,
            'shared_images': [img.to_dict() for img in (self.shared_images or [])],
            'level_ai': self.level_ai,
            'levels': self.levels,
            'kind': self.kind,
            'answer_lines': self.answer_lines,
            'nguon_goc': self.nguon_goc,
            'clip': self.clip,
        }

    @staticmethod
    def from_dict(d: Dict) -> 'Question':
        q = Question(
            id=d.get('id', 'q_' + str(uuid.uuid4())[:8]),
            number=d.get('number', 1),
            text=d.get('text', ''),
            options=d.get('options', []),
            sub_items=d.get('sub_items', []),
            correct_answer=d.get('correct_answer', ''),
            ai_solution=d.get('ai_solution', ''),
            show_solution=d.get('show_solution', True),
            raw_html=d.get('raw_html', ''),
            group_id=d.get('group_id') or '',
            shared_context=d.get('shared_context') or '',
            level_ai=d.get('level_ai') if isinstance(d.get('level_ai'), dict) else None,
            levels=d.get('levels') if isinstance(d.get('levels'), dict) else {},
            kind=d.get('kind') if d.get('kind') in ('vi_du',) else '',
            answer_lines=clean_answer_lines(d.get('answer_lines')),   # tài liệu cũ không có → None
            nguon_goc=d.get('nguon_goc') if isinstance(d.get('nguon_goc'), dict) else None,
            clip=d.get('clip') if isinstance(d.get('clip'), dict) else None,
        )
        q.shared_images = [Image.from_dict(i) for i in (d.get('shared_images') or [])]
        q.images = [Image.from_dict(i) for i in d.get('images', [])]
        q.solution_images = [Image.from_dict(i) for i in (d.get('solution_images') or [])]
        q.option_images = [[Image.from_dict(i) for i in (lst or [])]
                           for lst in (d.get('option_images') or [])]
        return q


@dataclass
class Section(_SachChu):
    _CHU = ('label', 'intro')
    id: str = field(default_factory=lambda: 'sec_' + str(uuid.uuid4())[:8])
    type: str = 'khac'
    label: str = ''
    intro: str = ''        # phần mô tả/giới thiệu trước câu hỏi
    questions: List[Question] = field(default_factory=list)
    is_theory: bool = False  # True nếu là phần lý thuyết (giữ nguyên, AI không can thiệp)
    # Hình của lời dẫn / phần kiến thức đứng TRƯỚC câu đầu tiên của phần (vd trục toạ độ
    # trống ở mục "Kiến thức cần ghi nhớ") — không thuộc câu/ví dụ nào
    images: List[Image] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'type': self.type,
            'label': self.label,
            'intro': self.intro,
            'questions': [q.to_dict() for q in self.questions],
            'is_theory': self.is_theory,
            'images': [img.to_dict() for img in (self.images or [])],
        }

    @staticmethod
    def from_dict(d: Dict) -> 'Section':
        s = Section(
            id=d.get('id', 'sec_' + str(uuid.uuid4())[:8]),
            type=d.get('type', 'khac'),
            label=d.get('label', ''),
            intro=d.get('intro', ''),
            is_theory=d.get('is_theory', False),
        )
        s.questions = [Question.from_dict(q) for q in d.get('questions', [])]
        s.images = [Image.from_dict(i) for i in (d.get('images') or [])]
        return s


@dataclass
class Document(_SachChu):
    _CHU = ('title', 'chapter', 'level_note')
    id: Optional[int] = None
    title: str = 'Tài liệu mới'
    subject: str = 'Vật lý'
    grade: Optional[int] = None
    chapter: str = ''
    semester: str = ''
    doc_type: str = 'khac'
    sections: List[Section] = field(default_factory=list)
    # Phạm vi kiến thức ràng buộc AI khi giải bài — xem core/chuong_trinh.py
    ai_scope: Dict[str, Any] = field(default_factory=dict)
    # Ghi chú của Thầy về dạng bài HS đã luyện — căn cứ ranh giới Hiểu / Vận dụng khi AI
    # nhận diện mức độ (core/muc_do.py)
    level_note: str = ''
    # Số dòng kẻ làm bài mặc định theo loại câu khi xuất tài liệu bài tập: {'mcq','tf','short','essay',
    # 'vi_du': N}. Khoá thiếu → theo mẫu (tai_lieu/mau.py SO_DONG_MAC_DINH). Câu đặt riêng: Question.answer_lines
    answer_lines_default: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'title': self.title,
            'subject': self.subject,
            'grade': self.grade,
            'chapter': self.chapter,
            'semester': self.semester,
            'doc_type': self.doc_type,
            'ai_scope': self.ai_scope,
            'level_note': self.level_note,
            'answer_lines_default': self.answer_lines_default,
            'sections': [s.to_dict() for s in self.sections],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    @staticmethod
    def from_dict(d: Dict) -> 'Document':
        doc = Document(
            id=d.get('id'),
            title=d.get('title', 'Tài liệu mới'),
            subject=d.get('subject', 'Vật lý'),
            grade=d.get('grade'),
            chapter=d.get('chapter', ''),
            semester=d.get('semester', ''),
            doc_type=d.get('doc_type', 'khac'),
            ai_scope=d.get('ai_scope') or {},   # tài liệu cũ không có field này
            level_note=d.get('level_note') or '',
            answer_lines_default=clean_answer_lines_default(d.get('answer_lines_default')),
        )
        doc.sections = [Section.from_dict(s) for s in d.get('sections', [])]
        return doc

    @staticmethod
    def from_json(s: str) -> 'Document':
        return Document.from_dict(json.loads(s))

    def count_questions(self) -> int:
        return sum(len(sec.questions) for sec in self.sections)
