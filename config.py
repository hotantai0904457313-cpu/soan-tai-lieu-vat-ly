import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
UPLOAD_DIR = os.path.join(DATA_DIR, 'uploads')
EXPORT_DIR = os.path.join(DATA_DIR, 'exports')
DB_PATH = os.path.join(DATA_DIR, 'documents.db')
STATIC_DIR = os.path.join(BASE_DIR, 'static')
LOGO_PATH = os.path.join(STATIC_DIR, 'logo.png')

# Stylesheet MathML -> OMML của Office (dùng khi xuất Word có Equation thật).
# Để rỗng -> core/latex_omml.py tự dò tìm trong Program Files.
MML2OMML_XSL = r'C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL'

# Model đọc ảnh qua 9Router cho Nhập đề / PDF→Word / PDF→Markdown — thử LẦN LƯỢT:
# model đứng trước chết (404 / "no longer available") thì app tự chuyển model kế
# (core/model_chain.py). Muốn đổi model: sửa DUY NHẤT danh sách này rồi khởi động lại app.
# Đo 13/10/2026, đề thật 28 câu, lượt đọc cả đề: ag/gemini-3-flash đúng 5/5;
# ag/gemini-3.8-flash-low đúng 3/14 (hay chèn chữ rác vào JSON, sai số câu) và chậm
# hơn 30–60 %; 3.8-flash-medium 0/3; 3.8-flash 1/3 → 3.8 chỉ làm dự phòng.
VISION_MODELS = ['ag/gemini-3-flash', 'ag/gemini-3.8-flash-low']

# Khóa Gemini TRỰC TIẾP (AIza…) — DỰ PHÒNG khi 9Router chết/bị chặn ở mọi luồng (Nhập đề,
# PDF→Word, đọc hình khi giải, nhập file Word qua Pandoc) và danh sách thử thay khi model
# giải bài thầy chọn (gemini-*) hết hạn mức. Thử lần lượt. Đo 15/10/2026 bằng khóa của
# thầy: 3.5 / 2.5 / 3.6-flash sống; gemini-2.0-flash và 2.5-flash-lite đã bị gỡ (404).
GEMINI_DIRECT_MODELS = ['gemini-3.5-flash', 'gemini-2.5-flash', 'gemini-3.6-flash']

# Claude (CHỈ dùng khi ô "API key Claude" là khóa Anthropic thật)
CLAUDE_MODEL_FAST = 'claude-haiku-4-5-20251001'    # nhận xét đề, câu lý thuyết, kiểm tra khóa
CLAUDE_MODEL_STRONG = 'claude-sonnet-4-6'          # đề có tự luận / trả lời ngắn

# KHÔNG ghi tên model ở bất kỳ file nào khác — đổi model chỉ sửa 3 mục trên + model giải
# bài trong trang Cài đặt (DB settings: model_theory / model_exercise). Quy trình đổi
# model + công cụ đo: CLAUDE.md mục "BỘ QUY TẮC CỐ ĐỊNH & HỢP ĐỒNG MODEL AI".

# Thông tin trường — thay đổi trong trang Cài đặt
DEFAULT_SETTINGS = {
    'teacher_name':  'Giáo viên',
    'school_name':   'Trường THPT',
    'font_body':     'Times New Roman',
    'font_size_body': '14',
    'font_size_solution': '13',
    'save_dir':      os.path.join(os.path.expanduser('~'), 'Downloads'),
    'onedrive_dir':  '',
    'gdrive_dir':    '',
    'gemini_api_key': '',
    'claude_api_key': '',
    'niner_router_key': '',
    'niner_router_url': 'http://localhost:20128/v1',
    'model_theory':  VISION_MODELS[0],
    'model_exercise': VISION_MODELS[0],
}

ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc', 'jpg', 'jpeg', 'png', 'gif', 'webp', 'tiff', 'bmp'}
IMAGE_EXTENSIONS   = {'jpg', 'jpeg', 'png', 'gif', 'webp', 'tiff', 'bmp'}
MAX_CONTENT_LENGTH = 1024 * 1024 * 1024  # 1 GB — PDF scan vài trăm trang có thể rất nặng
