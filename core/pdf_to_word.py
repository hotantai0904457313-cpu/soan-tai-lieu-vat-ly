"""
core/pdf_to_word.py — Chuyển PDF sang Word (.docx) giữ công thức thành
Word Equation native (sửa được), kèm ảnh & bảng.

Pipeline:
  1. Tự nhận diện PDF có lớp text không (PyMuPDF/fitz).
       - Cả tài liệu text tốt  -> tắt OCR  (nhanh, ~15-30s/trang)
       - Scan / ít text         -> để Marker tự OCR thông minh từng trang (chậm)
  2. Marker (chạy trong venv_marker, Python 3.12) : PDF -> Markdown (LaTeX $...$)
  3. Pandoc --from=markdown+tex_math_dollars        : Markdown -> DOCX (OMML)

Module THUẦN (không phụ thuộc Flask). app.py gọi convert_pdf_to_word() rồi
tự copy sang Downloads/OneDrive bằng copy_to_destinations().
"""
from core.chu_viet import TEXT_ONLY, nfc
import os
import sys
import time
import json
import socket
import shutil
import subprocess
import threading
import urllib.request
from pathlib import Path
import re

BASE_DIR = Path(__file__).resolve().parent.parent
VENV_MARKER = BASE_DIR / "venv_marker"
MARKER_EXE = VENV_MARKER / "Scripts" / "marker_single.exe"
MARKER_PY = VENV_MARKER / "Scripts" / "python.exe"
MARKER_OUT = BASE_DIR / "data" / "marker_out"
EXPORT_DIR = BASE_DIR / "data" / "exports"

# Tỉ lệ trang có text để coi cả tài liệu là "digital" -> tắt OCR
# (ngưỡng ký tự/trang nay nằm trong core/pdf_scan.py — xem detect_text_layer)
_DIGITAL_COVERAGE = 0.80


# ── Kiểm tra sẵn sàng ─────────────────────────────────────────────

def marker_available() -> bool:
    """venv_marker đã cài Marker chưa."""
    return MARKER_EXE.exists() and MARKER_PY.exists()


def find_pandoc() -> str | None:
    p = shutil.which("pandoc")
    return p


ODL_SERVER_PORT = 5002  # Port mac dinh cua opendataloader-pdf-hybrid

# Duong dan tuyet doi toi ODL executables (tranh phu thuoc PATH)
_PY_SCRIPTS = Path(os.path.dirname(os.path.abspath(__file__))).parent / (
    r"..\AppData\Local\Python\pythoncore-3.14-64\Scripts"
    if os.name == "nt" else ""
)
# Model Vision: 'auto' = thử lần lượt config.VISION_MODELS, model chết tự chuyển model kế
from core.model_chain import VISION_AUTO
from core import nhat_ky_p2w as nhat_ky

# Tim Scripts directory tu sys.executable
import sys as _sys
_SCRIPTS_DIR = Path(_sys.executable).parent / "Scripts" if os.name == "nt" else Path(_sys.executable).parent
ODL_HYBRID_EXE = _SCRIPTS_DIR / "opendataloader-pdf-hybrid.exe"
ODL_EXE        = _SCRIPTS_DIR / "opendataloader-pdf.exe"

# Java paths (Adoptium Temurin)
_JAVA_DIRS = [
    r"C:\Program Files\Eclipse Adoptium\jdk-21.0.11.10-hotspot\bin",
    r"C:\Program Files\Eclipse Adoptium\jdk-21.0.7.6-hotspot\bin",
    r"C:\Program Files\Java\jdk-21\bin",
]


def _find_java_dir() -> str | None:
    """Tra ve thu muc bin chua java.exe, uu tien Adoptium."""
    for d in _JAVA_DIRS:
        if os.path.isfile(os.path.join(d, "java.exe")):
            return d
    java = shutil.which("java")
    return str(Path(java).parent) if java else None


def _java_env() -> dict:
    """Tra ve os.environ co them Java vao PATH."""
    env = dict(os.environ)
    jdir = _find_java_dir()
    if jdir and jdir not in env.get("PATH", ""):
        env["PATH"] = env.get("PATH", "") + os.pathsep + jdir
        env["JAVA_HOME"] = str(Path(jdir).parent)
    return env


def odl_available() -> bool:
    return ODL_HYBRID_EXE.exists() or shutil.which("opendataloader-pdf-hybrid") is not None


def java_available() -> bool:
    return _find_java_dir() is not None


def readiness() -> dict:
    """Trả về tình trạng sẵn sàng để UI báo lỗi rõ ràng."""
    return {
        "marker": marker_available(),
        "pandoc": find_pandoc() is not None,
        "odl": odl_available(),
        "java": java_available(),
    }


# ── Sidecar Marker (tiến trình thường trú giữ model nóng) ─────────
SIDECAR_HOST = "127.0.0.1"
SIDECAR_PORT = 17923
SIDECAR_SCRIPT = BASE_DIR / "scripts_marker" / "marker_server.py"
_sidecar_proc = None
_sidecar_lock = threading.Lock()


def _sidecar_url(path: str) -> str:
    return f"http://{SIDECAR_HOST}:{SIDECAR_PORT}{path}"


def _sidecar_ready(timeout: float = 2.0) -> bool:
    try:
        with urllib.request.urlopen(_sidecar_url("/health"), timeout=timeout) as r:
            return bool(json.loads(r.read().decode("utf-8")).get("ready"))
    except Exception:
        return False


def _port_open() -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    try:
        s.connect((SIDECAR_HOST, SIDECAR_PORT))
        return True
    except Exception:
        return False
    finally:
        s.close()


def ensure_sidecar(wait_ready: int = 300, progress_cb=None) -> bool:
    """Đảm bảo sidecar đang chạy + đã nạp model. Khởi động nếu cần."""
    global _sidecar_proc
    if _sidecar_ready():
        return True
    with _sidecar_lock:
        if _sidecar_ready():
            return True
        if not _port_open():
            # Khởi động sidecar — detached, ghi log ra file (KHÔNG pipe -> tránh deadlock)
            MARKER_OUT.mkdir(parents=True, exist_ok=True)
            logf = open(MARKER_OUT / "sidecar.log", "ab")
            flags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
            _sidecar_proc = subprocess.Popen(
                [str(MARKER_PY), str(SIDECAR_SCRIPT),
                 "--port", str(SIDECAR_PORT), "--idle-timeout", "900"],
                stdout=logf, stderr=logf, creationflags=flags,
            )
        # Đợi nạp model xong
        t0 = time.time()
        announced = False
        while time.time() - t0 < wait_ready:
            if _sidecar_ready():
                return True
            if progress_cb and not announced:
                progress_cb("sidecar", "Đang khởi động máy chủ Marker, nạp model 1 lần…")
                announced = True
            time.sleep(2)
    return _sidecar_ready()


def _convert_via_sidecar(pdf_path: Path, work_dir: Path, disable_ocr: bool,
                         timeout: int = 3600) -> Path:
    body = json.dumps({
        "pdf_path": str(pdf_path), "work_dir": str(work_dir),
        "disable_ocr": bool(disable_ocr), "fname_base": "doc",
    }).encode("utf-8")
    req = urllib.request.Request(_sidecar_url("/convert"), data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read().decode("utf-8"))
    if not d.get("ok"):
        raise RuntimeError("Sidecar: " + d.get("error", "lỗi không rõ"))
    return Path(d["md_path"])


def stop_sidecar():
    """Tắt sidecar (giải phóng RAM) — gọi khi thoát app nếu muốn."""
    try:
        req = urllib.request.Request(_sidecar_url("/shutdown"), data=b"{}",
                                     headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=3)
    except Exception:
        pass


# ── Nhận diện lớp text ────────────────────────────────────────────

_detect_cache: dict = {}        # (path, mtime, dải trang) → kết quả; 1 job gọi nhiều lần


def detect_text_layer(pdf_path: str, page_indices: list | None = None) -> dict:
    """
    Đếm tỉ lệ trang có lớp text thật, và liệt kê trang nào là BẢN SCAN.
    Trả về {pages, checked, pages_with_text, coverage, is_digital,
            scan_pages, is_scan_doc, boilerplate}.

    Uỷ quyền cho core/pdf_scan.analyze_pdf: cách đếm cũ (len(text) >= 60) bị
    watermark dán ở lớp text qua mặt — PDF scan có watermark 63 ký tự/trang bị
    coi là PDF chữ, OCR bị tắt và nội dung thật mất sạch.

    Có cache theo (đường dẫn, mtime, dải trang): một lần convert gọi hàm này ở
    vài chỗ, mà quét cả quyển sách vài trăm trang không rẻ.
    """
    from core.pdf_scan import analyze_pdf
    try:
        key = (str(pdf_path), os.path.getmtime(pdf_path),
               tuple(page_indices) if page_indices is not None else None)
    except Exception:
        return analyze_pdf(pdf_path, page_indices=page_indices)
    if key in _detect_cache:
        return _detect_cache[key]
    res = analyze_pdf(pdf_path, page_indices=page_indices)
    if len(_detect_cache) > 8:
        _detect_cache.clear()
    _detect_cache[key] = res
    return res


# ── Các bước convert ──────────────────────────────────────────────

def _run_marker(pdf_path: Path, work_dir: Path, disable_ocr: bool,
                page_range: str | None = None) -> Path:
    work_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(MARKER_EXE),
        str(pdf_path),
        "--output_format", "markdown",
        "--output_dir", str(work_dir),
        "--disable_multiprocessing",
    ]
    if disable_ocr:
        cmd += ["--disable_ocr"]
    if page_range:
        cmd += ["--page_range", page_range]

    env = dict(os.environ)
    env.setdefault("TORCH_DEVICE", "cpu")

    proc = subprocess.run(cmd, env=env, capture_output=True,
                          text=True, encoding="utf-8", errors="replace",
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if proc.returncode != 0:
        tail = (proc.stderr or "")[-1500:]
        raise RuntimeError(f"Marker lỗi (exit {proc.returncode}): {tail}")

    md_files = list(work_dir.rglob("*.md"))
    if not md_files:
        raise RuntimeError("Marker không tạo ra file Markdown")
    # Lấy file .md mới nhất (phòng khi còn sót lần trước)
    return max(md_files, key=lambda p: p.stat().st_mtime)


_PAGE_MARKER_RE = r'(?m)^[ \t]*<!--\s*p2w:page=\d+\s*-->[ \t]*\n?'


def _strip_page_markers(md_path: Path) -> Path:
    """Xoá mốc trang <!-- p2w:page=N --> khỏi markdown trước khi dựng Word."""
    import re as _re
    raw = md_path.read_text(encoding="utf-8", errors="replace")
    md_path.write_text(_re.sub(_PAGE_MARKER_RE, '', raw), encoding="utf-8")
    return md_path


_STAGE_ERRORS: dict = {}     # đường dẫn md → các bước bị bỏ qua vì lỗi code


def _stage_error(md_path: Path, stage: str, e: Exception) -> None:
    """Một bước quy tắc bị lỗi code: vẫn xuất Word nhưng PHẢI hiện lên bảng soát. Trước đây
    chỉ in ra log (app chạy pythonw, không ai thấy) → cả bộ quy tắc im lặng không chạy."""
    print(f'[PDF→Word] Lỗi {stage}: {e!r}', flush=True)
    _STAGE_ERRORS.setdefault(str(md_path), []).append(f'Bước "{stage}" của app bị lỗi ({e!r:.90}) — '
                                                      'báo lại để sửa, các quy tắc của bước này chưa được áp dụng')


def _run_pandoc(md_path: Path, out_docx: Path) -> Path:
    out_docx = out_docx.resolve()
    out_docx.parent.mkdir(parents=True, exist_ok=True)
    pandoc = find_pandoc()
    if not pandoc:
        raise RuntimeError("Chưa cài Pandoc")

    # Xoá mốc trang <!-- p2w:page=N --> (dùng để gắn hình đúng trang) — Word
    # không được thấy chúng.
    try:
        _strip_page_markers(md_path)
    except Exception:
        pass

    # Câu ghép: nối câu dẫn vắt dòng ("…trả lời Câu 3 và" / "Câu 4: …" — dòng 2
    # không được thành "Câu 4" giả khi in đậm) và tách câu dẫn dính đuôi câu
    # trước xuống đoạn riêng. Phải chạy TRƯỚC _apply_bold_formatting.
    try:
        from core.shared_stem import fix_markdown_stems
        raw = nfc(md_path.read_text(encoding="utf-8", errors="replace"))
        # BẤT BIẾN (Thầy chốt 14/11 + 26/11/2026): câu Đúng-Sai KHÔNG BAO GIỜ ra bảng /
        # khung kẻ — mỗi ý a) b) c) d) một dòng chữ. Chốt ở đây cho MỌI method (AI hay
        # tự chép "| Phát biểu | Đ | S |" → Pandoc dựng bảng Word).
        raw0, raw = raw, plain_ds_md_tables(re.sub(r'(?:&nbsp;[ \t]*)+', ' ', raw))
        # Gạch đầu dòng "- …" ngay dưới dòng chữ (không dòng trống) → Pandoc nối cả
        # mấy ý vào MỘT đoạn ("1. Sự rơi tự do - Trong không khí… - Lực cản…")
        raw = _BULLET_AFTER_TEXT_RE.sub(r'\1\n\n', raw)
        if raw != raw0:
            md_path.write_text(raw, encoding="utf-8")
        # Câu đánh số trần "8." của trang ODL → "Câu 8." (trước câu ghép: nó tìm "Câu")
        fixed = fix_markdown_stems(_promote_bare_numbers(_join_dangling_stems(raw)))
        # Dòng "**Câu N.**" ngay dưới dòng chữ (không dòng trống) → Pandoc gộp 2 câu
        # thành 1 đoạn ("Câu 29 … Đáp số: … Câu 30 …") → luôn mở đoạn mới
        fixed = _CAU_PARA_RE.sub(r'\1\n\n', fixed)
        if fixed != raw:
            md_path.write_text(fixed, encoding="utf-8")
    except Exception as e:
        _stage_error(md_path, 'xử lý câu ghép / bảng Đúng-Sai', e)

    # Định dạng đề (CHOKEPOINT cho MỌI method odl/gemini/hybrid/marker):
    # tách đáp án A/B/C/D mỗi cái 1 dòng, Câu/Bài/PHẦN xuống dòng, xoá bullet,
    # gỡ $$ bọc nhầm. Idempotent nên ODL đã chạy rồi vẫn an toàn; quan trọng cho
    # output Gemini (vốn không qua _apply_bold_formatting).
    try:
        _strip_answer_bullets(md_path)
        _apply_bold_formatting(md_path)
    except Exception:
        pass

    # Chuyển ký hiệu Unicode Vật lý (vectơ, nhiệt độ, chỉ số, Hy Lạp...) → LaTeX
    # $...$, chuẩn hoá, rồi đưa về chuẩn file mẫu AIOMT (\text{đơn vị}, ^\circ,
    # .10^n — xem to_mau_standard). Áp dụng cho MỌI method.
    try:
        # prepare_word_math: chuỗi chung với xuất Word từ editor — gồm cả bọc
        # LaTeX trần thành cụm và bỏ dấu tiếng Việt trong công thức (trước đây
        # đường PDF→Word thiếu bước này → AIOMT không dịch được \text{đến}).
        from core.latex_normalize import prepare_word_math
        raw = md_path.read_text(encoding="utf-8", errors="replace")
        md = prepare_word_math(raw)
        # Pandoc chạy với -tex_math_dollars → nội dung $...$ là Markdown thường: nó nuốt
        # "\" trong "\%", hiểu "^2A^" là chữ nhỏ phía trên ($\omega^2A^2$ → $\omega2A2$),
        # đổi "'" thành "’". Thoát mọi dấu trong công thức → Word nhận y nguyên.
        md = protect_math(balance_bold(md))
        md_path.write_text(md, encoding="utf-8")
    except Exception as e:
        # Không chặn xuất Word, nhưng KHÔNG được im lặng: lỗi ở đây = công thức
        # không qua chuẩn hoá AIOMT (từng nuốt NameError khiến cả bước bị bỏ qua)
        _stage_error(md_path, 'chuẩn hoá công thức', e)

    # GIỮ $...$ dạng TEXT literal (không chuyển OMML) để công cụ LaTeX trên Word
    # của thầy tự chuyển. -tex_math_dollars: $ là text; -raw_tex: \vec, \frac... giữ nguyên.
    cmd = [
        pandoc,
        md_path.name,
        "-o", str(out_docx),
        "--from=markdown-tex_math_dollars-raw_tex-superscript-subscript",
        "--wrap=none",
    ]
    proc = subprocess.run(cmd, cwd=str(md_path.parent), capture_output=True,
                          text=True, encoding="utf-8", errors="replace",
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if proc.returncode != 0:
        tail = (proc.stderr or "")[-1500:]
        raise RuntimeError(f"Pandoc lỗi (exit {proc.returncode}): {tail}")
    return out_docx


def _odl_server_ready() -> bool:
    try:
        urllib.request.urlopen(
            f"http://127.0.0.1:{ODL_SERVER_PORT}/health", timeout=1)
        return True
    except Exception:
        return False


_ODL_START_LOCK = threading.Lock()   # một lúc chỉ MỘT luồng bật / chờ máy chủ ODL
_ODL_PROC = [None]                   # tiến trình máy chủ do app này bật gần nhất


def _ensure_odl_server(progress_cb=None) -> bool:
    """Khởi động opendataloader-pdf-hybrid server nếu chưa chạy.

    KHÔNG bật trùng: từ khi máy chủ bật ở luồng nền (_OdlWarmup), lần chuyển kế tiếp có
    thể tới trong lúc máy chủ còn đang nạp mô hình (chưa nghe cổng). Luồng tới sau chờ
    luồng trước (khoá) rồi kiểm lại; tiến trình đã bật mà còn sống thì chỉ chờ tiếp chứ
    không bật thêm cái thứ hai (mỗi cái nạp cả mô hình docling vào RAM)."""
    if _odl_server_ready():
        return True
    with _ODL_START_LOCK:
        if _odl_server_ready():
            return True
        proc = _ODL_PROC[0]
        if proc is None or proc.poll() is not None:
            # Dung duong dan tuyet doi, tranh phu thuoc PATH
            odl_cmd = (str(ODL_HYBRID_EXE) if ODL_HYBRID_EXE.exists()
                       else shutil.which("opendataloader-pdf-hybrid"))
            if not odl_cmd:
                return False
            MARKER_OUT.mkdir(parents=True, exist_ok=True)
            flags = 0x08000000 if os.name == "nt" else 0
            with open(MARKER_OUT / "odl_server.log", "ab") as logf:
                _ODL_PROC[0] = subprocess.Popen(
                    [odl_cmd, "--port", str(ODL_SERVER_PORT)],
                    stdout=logf, stderr=logf, creationflags=flags, env=_java_env(),
                )
        if progress_cb:
            progress_cb("odl", "Đang khởi động OpenDataLoader server…")
        for _ in range(30):
            time.sleep(2)
            if _odl_server_ready():
                return True
        return False


class _OdlWarmup:
    """Bật máy chủ ODL ở LUỒNG NỀN, chỉ CHỜ ở chỗ thật sự gọi ODL (24/12/2026).

    Trước đây chế độ lai gọi _ensure_odl_server và đứng chờ TRƯỚC khi phân loại trang:
    máy chủ (Java + mô hình docling) đang nguội thì mất 45–78 s dù cuối cùng 0 trang đi
    ODL — mà từ khi có bất biến B11 hầu hết đề không còn trang nào đi ODL. Nay máy chủ
    ấm dần trong lúc phân loại + AI đọc; `wait()` đặt ngay trước mỗi lời gọi ODL nên lúc
    ODL chạy, máy chủ ở đúng trạng thái như cách cũ → đầu ra không đổi.

    `wait()` gọi được từ nhiều luồng, nhiều lần; không bao giờ ném lỗi."""

    def __init__(self, emit=None):
        self._emit = emit
        self.ok = None                  # None = còn đang bật; True / False = kết quả
        self._lock = threading.Lock()
        self._told_wait = self._told_fail = False
        self._th = threading.Thread(target=self._run, name="odl-warmup", daemon=True)
        self._th.start()

    def _run(self):
        try:
            self.ok = bool(_ensure_odl_server())
        except Exception:
            self.ok = False

    def _say(self, msg):
        if self._emit:
            try:
                self._emit("odl", msg)
            except Exception:
                pass

    def wait(self, parallel: bool = True) -> bool:
        """Chờ tới khi biết máy chủ đã bật (hoặc không bật được). parallel=True: luồng
        khác vẫn đang đọc trang → thời gian đứng chờ ghi riêng (nhat_ky.cho), không tính
        thành một bước nối tiếp; False: cả lần chuyển đang đứng chờ → mốc 'khoi_dong_odl'."""
        t0 = time.time()
        try:
            if self._th.is_alive():
                with self._lock:
                    tell, self._told_wait = (not self._told_wait), True
                if tell:
                    self._say("Đang khởi động OpenDataLoader server…")
                self._th.join()
            if not self.ok:
                with self._lock:
                    tell, self._told_fail = (not self._told_fail), True
                if tell:
                    self._say("ODL server không khởi động được — tiếp tục với fallback (chậm hơn)")
        except Exception:
            pass
        if parallel:
            dt = time.time() - t0
            if dt >= 0.05:
                nhat_ky.cho("khoi_dong_odl", dt)
        else:
            nhat_ky.moc("khoi_dong_odl")
        return bool(self.ok)


def _strip_pdf_encryption(pdf_path: Path, progress_cb=None) -> Path:
    """PDF có OWNER password (mở đọc không cần mật khẩu, chỉ khoá quyền in/copy —
    rất phổ biến với đề tải trên mạng): PyMuPDF/pdfplumber mở bình thường nên app
    không thấy gì lạ, nhưng PDFBox trong OpenDataLoader từ chối
    ("Error: 'x.pdf' is password-protected") → Java thoát mã 1 → thầy thấy
    "lỗi Java". Gỡ bằng cách lưu bản sao KHÔNG mã hoá vào MARKER_OUT rồi đưa bản
    sao cho ODL. PDF đòi mật khẩu thật (user password) → báo lỗi rõ ràng."""
    try:
        import fitz
    except ImportError:
        return pdf_path
    try:
        doc = fitz.open(str(pdf_path))
    except Exception:
        return pdf_path  # để bước sau báo lỗi đúng ngữ cảnh
    try:
        if doc.needs_pass:
            raise RuntimeError(
                "PDF được đặt mật khẩu mở file. Hãy mở bằng mật khẩu, "
                "lưu lại (Save As) bản không mật khẩu rồi chuyển lại.")
        if not doc.metadata.get("encryption"):
            return pdf_path
        MARKER_OUT.mkdir(parents=True, exist_ok=True)
        dec = MARKER_OUT / (_safe_stem(pdf_path.name) + "_giai_ma.pdf")
        doc.save(str(dec), encryption=fitz.PDF_ENCRYPT_NONE, no_new_id=True)
        if progress_cb:
            try:
                progress_cb("detect", "PDF có mã hoá (khoá quyền) — đã gỡ để OpenDataLoader đọc được")
            except Exception:
                pass
        return dec
    finally:
        doc.close()


def _run_odl(kwargs: dict) -> None:
    """Gọi opendataloader_pdf.convert và đổi lỗi Java thành thông báo đọc được.
    Runner của ODL chỉ raise CalledProcessError ("Command ['java', ...] returned
    non-zero exit status 1") — thông báo thật ODL in ra STDOUT (vd
    "is password-protected"), dưới pythonw không ai thấy. Lấy lại đuôi output."""
    import opendataloader_pdf
    try:
        opendataloader_pdf.convert(**kwargs)
    except FileNotFoundError as e:
        raise RuntimeError(
            "Không tìm thấy lệnh 'java'. Cài Java 21 (Temurin) tại https://adoptium.net") from e
    except subprocess.CalledProcessError as e:
        out = ((e.stdout or "") + "\n" + (e.stderr or "")).strip()
        tail = out[-600:] if out else f"exit {e.returncode}"
        raise RuntimeError(f"OpenDataLoader (Java) lỗi: {tail}") from e


def _strip_rule_lines(md_path: Path) -> Path:
    """Bỏ dòng kẻ ngang header/footer (____) lọt vào khi bật include_header_footer."""
    import re as _re
    try:
        t = md_path.read_text(encoding="utf-8", errors="replace")
        t = _re.sub(r'(?m)^[ \t]*_{5,}[ \t]*$\n?', '', t)
        md_path.write_text(t, encoding="utf-8")
    except Exception:
        pass
    return md_path


def _merge_md_files(work_dir: Path) -> Path:
    """Gộp tất cả .md trong work_dir theo thứ tự tên file → merged.md."""
    md_files = sorted(
        [p for p in work_dir.rglob("*.md") if p.name not in ("merged.md", "fixed.md")],
        key=lambda p: p.name
    )
    if not md_files:
        raise RuntimeError("Không tìm thấy file Markdown từ ODL")
    if len(md_files) == 1:
        return md_files[0]
    parts = [p.read_text(encoding="utf-8", errors="replace") for p in md_files]
    out = work_dir / "merged.md"
    out.write_text("\n\n---\n\n".join(parts), encoding="utf-8")
    return out


# Ngắt mạch: khi 9Router hoặc Gemini bị rate-limit/lỗi trong 1 phiên convert,
# bỏ qua các lần gọi sau để KHÔNG treo lâu (reset mỗi lần bắt đầu fix tài liệu mới).
_ai_skip_router = False
_ai_skip_gemini = False


def _reset_ai_breakers():
    global _ai_skip_router, _ai_skip_gemini
    _ai_skip_router = False
    _ai_skip_gemini = False


def _call_ai_fix(prompt_text: str, gemini_api_key: str,
                  niner_url: str = "", niner_key: str = "") -> str:
    """
    Goi AI de sua cong thuc. Uu tien:
    1. 9Router (model dau tien con song trong config.VISION_MODELS) neu 9Router dang chay
    2. Gemini API truc tiep neu co key
    Fail-fast: timeout ngan, KHONG retry; gap rate-limit thi ngat mach (skip).
    Tra ve text da sua, hoac '' neu khong sua duoc.
    """
    global _ai_skip_router, _ai_skip_gemini
    router_url = niner_url or "http://127.0.0.1:20128/v1"

    # 1) 9Router (bo qua neu da bi ngat mach phien nay)
    if not _ai_skip_router:
        try:
            import urllib.request as _ur
            health = _ur.urlopen("http://127.0.0.1:20128/api/version", timeout=1)
            if health.status == 200:
                from openai import OpenAI
                client = OpenAI(
                    api_key=niner_key or "9router",
                    base_url=router_url,
                    timeout=20.0,      # fail nhanh, khong treo
                    max_retries=0,     # KHONG tu retry (tranh backoff lau khi 429)
                )
                from core.model_chain import looks_dead, mark_dead, primary
                _mdl = primary()
                resp = client.chat.completions.create(
                    model=_mdl,
                    messages=[{"role": "user", "content": prompt_text}],
                    temperature=0.1,
                )
                _out = (resp.choices[0].message.content or "").strip()
                if looks_dead(text=_out):
                    # Model bi khai tu tra HTTP 200 + cau thong bao → dung coi la ket qua
                    mark_dead(_mdl, _out)
                    raise RuntimeError(_out[:160])
                return _out
        except Exception as e:
            msg = str(e)
            # Rate-limit / het quota -> ngat mach 9Router cho ca tai lieu
            if '429' in msg or 'RESOURCE_EXHAUSTED' in msg or 'RATE_LIMIT' in msg \
               or 'exhausted' in msg.lower():
                _ai_skip_router = True

    # 2) Fallback: Gemini API truc tiep (bo qua neu da ngat mach)
    if gemini_api_key and not _ai_skip_gemini:
        try:
            from core import gemini_keys
            return gemini_keys.generate(gemini_api_key, _GEMINI_DIRECT_MODELS[0], prompt_text,
                                        timeout=30).text.strip()
        except Exception as e:
            msg = str(e)
            if '429' in msg or 'RESOURCE_EXHAUSTED' in msg or 'quota' in msg.lower() \
               or 'exhausted' in msg.lower():
                _ai_skip_gemini = True

    return ""  # Khong sua duoc, giu nguyen


def _fix_formulas_with_gemini(md_path: Path, api_key: str,
                               progress_cb=None,
                               niner_url: str = "", niner_key: str = "") -> Path:
    """
    Sua cong thuc trong Markdown sau khi ODL convert.
    Uu tien: 9Router (config.VISION_MODELS) → Gemini API direct fallback.
    """
    PROMPT = (
        "Bạn là chuyên gia LaTeX và Vật lý THPT Việt Nam.\n"
        "Sửa lại Markdown đề thi Vật lý sau:\n"
        "1. Block $$...$$ chứa text không phải LaTeX (vd: đáp án 'A. ... B. ... C. ... D. ...', "
        "hay câu trả lời thông thường) → xóa dấu $$ đó, giữ nguyên text bên trong\n"
        "2. Ký hiệu Vật lý thuần (v₀, v0, F, m, a, t, Δt, λ, α, β, ω, μ, ε...) "
        "nằm rời trong văn bản → bọc trong $...$\n"
        "3. Công thức bị vỡ thành các ký tự rời rạc → ghép lại thành LaTeX inline $...$\n"
        "4. Giữ nguyên tiếng Việt, cấu trúc trắc nghiệm, số thứ tự câu\n"
        "5. KHÔNG thêm giải thích, chỉ trả về Markdown đã sửa\n\n"
        "Markdown cần sửa:\n```markdown\n{content}\n```"
    )

    _reset_ai_breakers()   # reset ngat mach cho tai lieu moi
    content = md_path.read_text(encoding="utf-8", errors="replace")
    sections = content.split("\n\n---\n\n")
    fixed_parts = []

    for i, section in enumerate(sections):
        if not section.strip():
            fixed_parts.append(section)
            continue
        # Neu ca 2 AI deu da ngat mach (rate-limit/loi) -> bo qua, giu nguyen text
        if _ai_skip_router and (_ai_skip_gemini or not api_key):
            if progress_cb and i == 0:
                progress_cb("fix", "AI sửa công thức không khả dụng (hết quota) — bỏ qua, giữ nguyên")
            fixed_parts.append(section)
            continue
        if progress_cb:
            progress_cb("fix", f"Đang sửa công thức trang {i+1}/{len(sections)}…")
        try:
            fixed = _call_ai_fix(
                PROMPT.format(content=section),
                gemini_api_key=api_key,
                niner_url=niner_url,
                niner_key=niner_key,
            )
            if not fixed:
                fixed_parts.append(section)
                continue
            # Boc markdown code block neu AI tra ve
            if fixed.startswith("```markdown"):
                fixed = fixed[len("```markdown"):].strip()
            if fixed.startswith("```"):
                fixed = fixed[3:].strip()
            if fixed.endswith("```"):
                fixed = fixed[:-3].strip()
            fixed_parts.append(fixed)
        except Exception:
            fixed_parts.append(section)

    out = md_path.parent / "fixed.md"
    out.write_text("\n\n---\n\n".join(fixed_parts), encoding="utf-8")
    return out


def _remove_page_images(md_path: Path,
                         max_pixels: int = 400_000) -> Path:
    """
    Xoa anh chup nguyen trang (dien tich > max_pixels) khoi Markdown.
    Giu lai anh nho: so do, do thi, hinh ve Vat Ly (thuong < 200x200).

    Nguong mac dinh: 400_000 pixels (~630x630) loc duoc anh nguyen trang A4
    nhung giu lai cac hinh ve nho trong de thi.
    """
    import re
    try:
        from PIL import Image as PILImage
    except ImportError:
        return md_path

    content = md_path.read_text(encoding="utf-8", errors="replace")
    base_dir = md_path.parent

    def _is_page_image(img_rel: str) -> bool:
        """Tra ve True neu day la anh nguyen trang can xoa."""
        # Strip angle brackets Markdown dung boc path co khoang trang
        # VD: <0_images/imageFile1.png> → 0_images/imageFile1.png
        img_rel = img_rel.strip().strip('<>').strip()
        # Thu cac duong dan co the
        for candidate in [
            base_dir / img_rel,
            base_dir / "images" / Path(img_rel).name,
            Path(img_rel),
        ]:
            if candidate.exists():
                try:
                    with PILImage.open(candidate) as im:
                        w, h = im.size
                        return (w * h) > max_pixels
                except Exception:
                    pass
                # Neu khong mo duoc PIL, dung kich thuoc file lam tieu chi
                try:
                    size_kb = candidate.stat().st_size / 1024
                    return size_kb > 300  # > 300KB = gan chac la anh nguyen trang
                except Exception:
                    pass
        return False

    def _replace_img(m):
        path = m.group(2).strip()
        if _is_page_image(path):
            return ""  # Xoa anh nguyen trang
        return m.group(0)  # Giu nguyen anh nho

    # Bắt cả 2 dạng: ![alt](path) và ![alt](<path>)
    content = re.sub(r'!\[([^\]]*)\]\(<([^>]*)>\)', _replace_img, content)
    content = re.sub(r'!\[([^\]]*)\]\(([^)<>]+)\)', _replace_img, content)
    # Don dep dong trong thua sau khi xoa
    content = re.sub(r'\n{3,}', '\n\n', content)

    md_path.write_text(content, encoding="utf-8")
    return md_path


def _strip_answer_bullets(md_path: Path) -> Path:
    """
    Xoa dau bullet/list truoc dap an A/B/C/D va y a/b/c/d.
    Bat tat ca cac dang: - * + • ▪ ◦ ▸ ▹ ► ➤ va Unicode bullet.
    """
    import re
    content = md_path.read_text(encoding="utf-8", errors="replace")

    # Go $ / $$ boc nham quanh dap an (vd "$$A. 15. B. 30...$$") truoc khi tach dong
    try:
        # chữ Việt trong công thức ("2\text{ tấn}", "W_{đ}") xử lý TRƯỚC: unwrap thấy chữ có dấu
        # là gỡ luôn $ của cả công thức
        from core.latex_normalize import (_tidy_spans, strip_accents_in_math,
                                          unwrap_pseudo_math)
        content = unwrap_pseudo_math(strip_accents_in_math(_tidy_spans(content)))
    except Exception:
        pass

    # Pattern rong: bat ki ky tu bullet nao (ASCII + Unicode) truoc A./B./C./D. hoac a)/b)/c)/d)
    BULLET_CHARS = r'[-*+•·▪▸▹►➤◦‣⁃]'
    content = re.sub(
        rf'^[ \t]*{BULLET_CHARS}{{1,3}}\s+(?=([A-D]\.|[a-d]\)|\*\*[A-D][\.\*]|\*\*[a-d]\)\*\*))',
        '',
        content,
        flags=re.MULTILINE
    )

    # Bat them truong hop Gemini dung so thu tu: "1. A." hoac "- **A.**"
    content = re.sub(
        r'^[ \t]*\d+\.\s+(?=([A-D]\.|\*\*[A-D]\.))',
        '',
        content,
        flags=re.MULTILINE
    )

    md_path.write_text(content, encoding="utf-8")
    return md_path


def _meaningful_text_len(content: str) -> int:
    """
    So ky tu CHU thuc su trong 1 doan Markdown (bo thẻ ảnh, bỏ ký hiệu markdown).
    Dung de phan dinh "trang nay rong" — trang scan ma ODL xu ly chi ra anh trang.
    """
    import re
    text = re.sub(r'!\[[^\]]*\]\(<[^>]*>\)', '', content or '')
    text = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', text)
    text = re.sub(r'<!--[\s\S]*?-->', '', text)          # mốc trang p2w:page=N
    text = re.sub(r'^---+$', '', text, flags=re.MULTILINE)
    text = re.sub(r'[#*_`\-=|>]', '', text)
    return len(text.strip())


def _has_meaningful_text(md_path: Path) -> bool:
    """
    Kiem tra Markdown co chua text thuc su khong (khong chi toan anh).
    ODL convert scan PDF se chi ra anh trang, khong co text → can fallback.
    """
    return _meaningful_text_len(
        md_path.read_text(encoding="utf-8", errors="replace")) > 50


def _parse_page_range(page_range: str, total_pages: int) -> list:
    """
    Parse chuoi chon trang (1-indexed) thanh list index 0-indexed.
    Ho tro: "1-3", "1,3,5", "2", "1-3,5,7-9"
    """
    pages = set()
    for part in page_range.replace(' ', '').split(','):
        if '-' in part:
            a, b = part.split('-', 1)
            try:
                pages.update(range(int(a) - 1, int(b)))
            except ValueError:
                pass
        else:
            try:
                pages.add(int(part) - 1)
            except ValueError:
                pass
    return sorted(p for p in pages if 0 <= p < total_pages)


# ── Tiêu đề lớn "A. LÝ THUYẾT" / "B. BÀI TẬP TÍNH TOÁN" ≠ phương án A/B ──────────────
_VN_UP = 'A-ZĐÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴ'
_CAPS_HEAD_RE = re.compile(
    r'^[ \t]*\*{0,2}[ \t]*([A-D])[ \t]*\.[ \t]*\*{0,2}[ \t]*'
    r'([' + _VN_UP + r'][' + _VN_UP + r'0-9 \t\-–:,/()]*[' + _VN_UP + r')])[ \t]*\*{0,2}[ \t]*$')


def _protect_caps_headings(content: str) -> str:
    """Dòng "A. LÝ THUYẾT", "**B.** BÀI TẬP TÍNH TOÁN" (chữ IN HOA, ≥ 2 từ, dòng sau KHÔNG
    phải phương án kế tiếp) là TIÊU ĐỀ PHẦN → "**A. LÝ THUYẾT**". Trước đây bị in đậm
    như phương án "**B.** BÀI TẬP…" → Word/Azota hiểu là phương án B của câu trước."""
    lines = content.split('\n')
    for i, ln in enumerate(lines):
        m = _CAPS_HEAD_RE.match(ln)
        if not m or len(m.group(2).split()) < 2:
            continue
        nxt = next((x for x in lines[i + 1:i + 4] if x.strip()), '')
        if re.match(r'^[ \t]*\*{0,2}\(?' + chr(ord(m.group(1)) + 1) + r'\*{0,2}[.)]', nxt):
            continue                    # "A. ĐẲNG NHIỆT." rồi "B. …" → phương án thật
        lines[i] = f'**{m.group(1)}. {m.group(2).strip()}**'
    return '\n'.join(lines)


# ── Câu đánh số trần "8. …" (không có chữ "Câu") → "**Câu 8.** …" ────────────────────
_CAU_NUM_RE = re.compile(r'^[ \t]*\*{0,2}[ \t]*C[âa]u[ \t]+(\d{1,3})\b', re.IGNORECASE)
_BARE_NUM_RE = re.compile(
    r'^[ \t]*(?:[-•▪◦][ \t]+)?\*{0,2}(\d{1,3})\\?\.\*{0,2}[ \t]+(?=\S)(.{10,})$')
_OPT_OR_SUB_RE = re.compile(
    r'^[ \t]*\*{0,2}\(?(?:[A-D]\*{0,2}[.)]|[a-d]\*{0,2}\))|^[ \t]*\W{0,3}[ \t]*Đáp số\s*:'
    r'|^[ \t]*\**[ \t]*Điền đáp án', re.IGNORECASE)


_STEM_TAIL_RE = re.compile(
    r'(?:s[ửu]\s*d[ụu]ng|d[ùu]ng|d[ữu]\s*li[ệe]u|th[ôo]ng\s*tin|d[ữu]\s*ki[ệe]n)[^\n]{0,80}?'
    r'c[âa]u\s*(\d{1,3})\s*(?:v[àa]|,|-|–|đ[ếe]n)\s*\**\s*$', re.IGNORECASE)
_FAKE_Q_RE = re.compile(r'^[ \t]*\*{0,2}[ \t]*C[âa]u[ \t]+(\d{1,3})[ \t]*[:.]?[ \t]*\*{0,2}[ \t]*(.*)$',
                        re.IGNORECASE)


_CAU_PARA_RE = re.compile(r'(?m)^([^\n]*\S[^\n]*)\n(?=[ \t]*\*\*C[âa]u[ \t]+\d+(?:\\[*★☆])?[.:])')
# Câu khó "Câu 31*." / "Câu 31(*):" / "**Câu 31\\*.**": giữ dấu sao trên file Word, nhãn in đậm và mở đoạn mới như mọi câu
_CAU_SAO_RE = re.compile(r'(?:\*\*)?(?<![\w\\])(C[âa]u[ \t]+\d{1,3})[ \t]*(?:\*\*)?[ \t]*(?:\\?([*★☆])|\([ \t]*\\?([*★☆])[ \t]*\))[ \t]*(?:\*\*)?[ \t]*([.:])(?:[ \t]*\*\*(?!\*))?')


def _join_dangling_stems(content: str) -> str:
    """Câu dẫn câu ghép vắt dòng/vắt TRANG: "Sử dụng … cho Câu 27 và" rồi (hình, dòng
    trống, mốc trang) "**Câu 28:** Đồ thị ở hình bên…" — dòng sau là phần còn lại của câu
    dẫn chứ không phải Câu 28 (Gemini đọc trang sau thấy "Câu 28:" đầu trang nên in
    đậm như câu hỏi; Câu 27 thật phía dưới bị lệch số). Nối lại thành 1 dòng; hình
    nằm giữa giữ nguyên ngay sau câu dẫn."""
    lines = content.split('\n')
    for i, ln in enumerate(lines):
        m = _STEM_TAIL_RE.search(ln.replace('**', ''))
        if not m:
            continue
        n = int(m.group(1))
        j = i + 1
        while j < len(lines) and j - i <= 8 and (not lines[j].strip()
                                                 or lines[j].lstrip().startswith(('![', '<!--', '---'))):
            j += 1
        if j >= len(lines) or j - i > 8:
            continue
        f = _FAKE_Q_RE.match(lines[j])
        if not f or not (n < int(f.group(1)) <= n + 6):
            continue
        rest = f.group(2).strip()
        lines[i] = ln.rstrip() + f' Câu {f.group(1)}: ' + rest
        lines[j] = ''
    return '\n'.join(lines)


def _promote_bare_numbers(content: str) -> str:
    """Trang đi ODL giữ nguyên số trần "8. Một lượng khí…" (Gemini thì tự viết "Câu 8.")
    → Pandoc biến thành danh sách đánh số tự động, Word mất số câu (T0206: Câu 7 → câu
    không số → Câu 12). Nâng thành "**Câu N.**" khi: số liền dãy với câu đứng trước /
    sau (Câu 7 → 8 → … → Câu 12), HOẶC ngay sau có phương án A./ý a) trước câu kế.
    Dòng "1. Đồ thị đường đẳng nhiệt" của phần lý thuyết không có phương án và không
    liền dãy với câu nào → giữ nguyên."""
    lines = content.split('\n')
    marks = []                  # (chỉ số dòng, số, là_câu)
    for i, ln in enumerate(lines):
        m = _CAU_NUM_RE.match(ln)
        if m:
            marks.append([i, int(m.group(1)), True])
            continue
        m = _BARE_NUM_RE.match(ln)
        # "**1. Sự rơi tự do**" — cả dòng in đậm = TIÊU ĐỀ mục lý thuyết, không phải câu
        # (các mục a) b) bên dưới từng làm nó bị nâng thành "Câu 1." kèm "**" thừa)
        _s = ln.strip()
        if _s.startswith('**') and _s.endswith('**') and _s.count('**') == 2:
            continue
        if m and not m.group(2).lstrip('*').startswith(('$', '|')):
            marks.append([i, int(m.group(1)), False])
    if not any(not c for _, _, c in marks):
        return content

    def has_choices(k):
        i = marks[k][0]
        if re.search(r'Đáp số\s*:', lines[i]):
            return True
        end = marks[k + 1][0] if k + 1 < len(marks) else min(len(lines), i + 40)
        return any(_OPT_OR_SUB_RE.match(x) for x in lines[i + 1:end])

    changed = True
    while changed:
        changed = False
        for k, (i, n, is_q) in enumerate(marks):
            if is_q:
                continue
            prev_ok = k > 0 and marks[k - 1][2] and marks[k - 1][1] == n - 1
            next_ok = k + 1 < len(marks) and marks[k + 1][2] and marks[k + 1][1] == n + 1
            if prev_ok or next_ok or has_choices(k):
                marks[k][2] = True
                changed = True
                m = _BARE_NUM_RE.match(lines[i])
                lines[i] = f'**Câu {n}.** {m.group(2).strip()}'
                # mở đoạn mới: 2 dòng liền nhau Pandoc gộp thành 1 đoạn ("Câu 29 … Câu 30")
                if i > 0 and lines[i - 1].strip():
                    lines[i] = '\n' + lines[i]
    return '\n'.join(lines)


# ── Nhãn trục / chữ trong ẢNH do ODL tự nhận dạng (OCR) lọt thành dòng chữ ──────────
_STRUCT_LINE_RE = re.compile(
    r'^\s*(?:!\[|#|\||<!--|---|\$|\*\*|>|(?:C[âa]u|B[àa]i|PH[ẦA]N|V[ÍI]\s*D[ỤU])\b'
    r'|\(?[A-Da-d]\s*[.)]\s|\W{0,3}\s*(?:Đáp\s*số|Đáp\s*án|Điền\s*đáp\s*án|Lời\s*giải)\b)',
    re.IGNORECASE)


# nhãn trục: 1 chữ (± chỉ số) + đơn vị trong ngoặc — "p(Pa)", "V (l)", "p (105 Pa)", "T(K)"
_AXIS_LABEL_RE = re.compile(r'^[A-Za-zαβθλμρωΔ][\w₀-₉]{0,2}\s*\([^()]{1,12}\)$')


def _norm_line(t: str) -> str:
    return re.sub(r'[\s*_]+', '', t or '').lower()


def _drop_ocr_label_lines(md: str, pdf_path, page_range: str | None = None) -> str:
    """Đồ thị là ẢNH: ODL (docling) đọc chữ trong ảnh rồi xếp thành các dòng "p(atm)",
    "(3)", "8 V(lit)", "Gián dô 3" chen giữa đề và phương án. Dòng NGẮN không có trong
    lớp chữ của các trang này (so cả dòng) và không chứa từ nào ≥ 2 chữ cái của lớp chữ
    → bỏ. Nhãn của hình VECTƠ thì có trong lớp chữ: bỏ nếu dòng đó nằm trong vùng hình."""
    try:
        import fitz
        from core.figure_rules import figure_rects
        from core import pdf_word_figures as PW
    except Exception:
        return md
    try:
        doc = fitz.open(str(pdf_path))
    except Exception:
        return md
    try:
        idx = (_parse_page_range(page_range, doc.page_count) if page_range
               else list(range(doc.page_count)))
        layer_lines, layer_words, fig_lines = set(), set(), set()
        for pi in idx:
            pg = doc[pi]
            for ln in nfc(pg.get_text('text')).split('\n'):
                if ln.strip():
                    layer_lines.add(_norm_line(ln))
                    layer_words.update(w.lower() for w in re.findall(r'[^\W\d_]{2,}', ln))
            try:
                rects = figure_rects(pg)
                for l in PW._page_lines(pg):
                    r = l['rect']
                    if any((r & f).get_area() >= 0.6 * max(r.get_area(), 1e-6) for f in rects):
                        fig_lines.add(_norm_line(l['text']))
            except Exception:
                pass
    finally:
        doc.close()
    if not layer_lines:
        return md
    out = []
    for ln in md.split('\n'):
        t = ln.strip()
        if (t and len(t) <= 20 and len(t.split()) <= 3 and not _STRUCT_LINE_RE.match(t)):
            key = _norm_line(t)
            words = [w.lower() for w in re.findall(r'[^\W\d_]{2,}', t)]
            if key in fig_lines:
                continue                                    # nhãn hình vectơ
            if key not in layer_lines and (not any(w in layer_words for w in words)
                                           or _AXIS_LABEL_RE.match(t)):
                continue                                    # chữ OCR trong ảnh
        out.append(ln)
    return '\n'.join(out)


def _apply_bold_formatting(md_path: Path) -> Path:
    """
    To dam va tach dong:
      - So thu tu cau hoi: "Câu 1." → **Câu 1.**
      - Dap an ABCD: A. → **A.**  (moi dap an 1 dong rieng)
      - Y dung sai: a) → **a)**   (moi y 1 dong rieng)
    """
    import re
    content = md_path.read_text(encoding="utf-8", errors="replace")
    content = _CAU_SAO_RE.sub(lambda m: f'**{m[1]}\\{m[2] or m[3]}{m[4]}**', content)

    # --- Buoc 0: Câu/Bài/PHẦN — xoa bullet/dau gach phia truoc + xuong 1 dong ---
    # Header de thi: "Câu 1." "Bài 2." "PHẦN I." (â/a, à/a; PHẦN/PHAN), co the co ** boc
    _HEADER = r'(?:C[aâ]u|B[àa]i)\s+\d+(?:\\[*★☆])?\s*[.:]|PH[ẦA]N\b'
    # 1) Xoa bullet/dau gach/vach dung ngay truoc header (KHONG dung '*' de khong an ** bold)
    content = re.sub(
        r'[│|\-–—•·▪▸▹►➤◦‣⁃]+[ \t]*(?=\*{0,2}(?:' + _HEADER + r'))',
        '',
        content,
    )
    # 2) Header dinh cuoi dong truoc (vd "D. 4 s. Câu 11.") → xuong 1 dong (giu ** neu co)
    content = re.sub(
        # "**A. PHẦN TRẮC NGHIỆM**" là MỘT tiêu đề, không ngắt sau "A."
        r'(?<=\S)(?!(?<=[\n*][A-D]\.)[ \t]+PH[ẦA]N|(?<=\*[A-D]\.\*\*)[ \t]+\*{0,2}PH[ẦA]N)'
        r'[ \t]+(\*{0,2}(?:' + _HEADER + r'))',
        r'\n\1',
        content,
    )

    # 3) So thap phan bi tach: "4 , 5" → "4,5" (space ca 2 ben dau phay)
    content = re.sub(r'(\d) , (\d)', r'\1,\2', content)
    # 4) Xoa dong chi co dau cham/ky tu rac
    content = re.sub(r'(?m)^[ \t]*[.·•]+[ \t]*$\n?', '', content)

    # --- Buoc 1: Tach KHOI dap an inline "A. .. B. .. C. .. D. .." ---
    # Chi tach khi co DU 4 dap an A→B→C→D dung thu tu tren 1 dong → AN TOAN,
    # KHONG nham "vat B." / "diem A." le trong cau hoi (vi khong tao thanh khoi).
    # Bat ca dang thuong "A. " lan bold "**A.**".
    _opt = lambda L: r'\*{0,2}' + L + r'\.(?:\*\*)?[ \t]'
    _ANS_BLOCK = re.compile(
        r'[ \t]*(' + _opt('A') + r'.+?)\s+(' + _opt('B') + r'.+?)\s+('
        + _opt('C') + r'.+?)\s+(' + _opt('D') + r')')
    content = _ANS_BLOCK.sub(
        lambda m: '\n' + m.group(1) + '\n' + m.group(2) + '\n'
                  + m.group(3) + '\n' + m.group(4),
        content)

    # Tach khoi y dung-sai inline "a) .. b) .. c) .. d) .." (du 4 y)
    _sub = lambda L: r'\*{0,2}' + L + r'\)(?:\*\*)?[ \t]'
    _SUB_BLOCK = re.compile(
        r'[ \t]*(' + _sub('a') + r'.+?)\s+(' + _sub('b') + r'.+?)\s+('
        + _sub('c') + r'.+?)\s+(' + _sub('d') + r')')
    content = _SUB_BLOCK.sub(
        lambda m: '\n' + m.group(1) + '\n' + m.group(2) + '\n'
                  + m.group(3) + '\n' + m.group(4),
        content)

    # Tiêu đề "A. LÝ THUYẾT" / "B. BÀI TẬP…" → in đậm cả dòng, không thành phương án
    content = _protect_caps_headings(content)

    # --- Buoc 2: To dam ---
    # So cau hoi: "Câu X." / "Cau X."
    content = re.sub(
        r'(?<!\*)(Câu\s+\d+|C[aâ]u\s+\d+)(\.|:)(?!\*)',
        r'**\1\2**',
        content
    )

    # Dap an A/B/C/D dau dong (chua bold)
    content = re.sub(
        r'^(?!\*\*)([A-D])\.\s',
        r'**\1.** ',
        content,
        flags=re.MULTILINE
    )

    # Y a/b/c/d dau dong (chua bold)
    content = re.sub(
        r'^(?!\*\*)([a-d])\)\s',
        r'**\1)** ',
        content,
        flags=re.MULTILINE
    )

    # --- Buoc 3: Dam bao moi dap an da bold cung tren dong rieng ---
    # Neu **A.**/**B.**/**C.**/**D.** van con giua dong → xuong hang
    # (dap an luon duoc bold dang **X.** nen an toan, khong nham text thuong)
    content = re.sub(
        r'(?<=[^\n])\s+(\*\*[A-D]\.\*\*)',
        r'\n\1',
        content
    )
    content = re.sub(
        r'(?<=[^\n])\s+(\*\*[b-d]\)\*\*)',
        r'\n\1',
        content
    )

    # --- Buoc 4: Dam bao blank line truoc moi dong dap an (tao paragraph rieng trong Word) ---
    # Blank line = paragraph break → moi dap an A/B/C/D la 1 doan rieng, co khoang cach dep
    # Neu da co blank line truoc → giu nguyen; neu chua → them vao
    content = re.sub(
        r'(?<!\n)\n(\*\*[A-D]\.\*\*)',
        r'\n\n\1',
        content
    )
    content = re.sub(
        r'(?<!\n)\n(\*\*[a-d]\)\*\*)',
        r'\n\n\1',
        content
    )

    md_path.write_text(content, encoding="utf-8")
    return md_path


def _is_ds_table_rows(rows) -> bool:
    """Bảng CÂU HỎI ĐÚNG-SAI (format 2025): có cột Đ/S (hoặc Đúng/Sai) ở hàng đầu,
    hoặc ≥2 hàng mà ô đầu bắt đầu bằng nhận định a)/b)/c)/d). Bảng này phải giữ
    TEXT (nhận định là nội dung câu hỏi), KHÔNG được cắt thành ảnh."""
    import re as _re
    if not rows:
        return False
    for r in rows[:2]:
        cells = [str(c or '').strip() for c in (r or [])]
        if (('Đ' in cells or 'Đúng' in cells) and ('S' in cells or 'Sai' in cells)):
            return True
    n = sum(1 for r in rows
            if r and _re.match(r'^\s*\**[a-d][.)]', str(r[0] or '')))
    return n >= 2


def _is_ds_md_block(block_lines) -> bool:
    """Nhận diện block bảng Markdown là bảng câu hỏi Đúng-Sai (xem _is_ds_table_rows)."""
    import re as _re
    rows = []
    for ln in block_lines:
        cells = [c.strip() for c in ln.strip().strip('|').split('|')]
        if cells and _re.match(r'^:?-{2,}:?$', cells[0].replace(' ', '')):
            continue   # dòng kẻ |---|---|
        rows.append(cells)
    return _is_ds_table_rows(rows)


def _ds_block_to_lines(block_lines):
    """Bảng Markdown Đúng-Sai → các dòng text: lấy ô ĐẦU mỗi hàng (nhận định /
    câu dẫn), bỏ hàng kẻ + hàng tiêu đề 'Nội dung|Đ|S'. Cột Đ/S trống bị bỏ."""
    import re as _re
    outl = ['']
    for ln in block_lines:
        cells = [c.strip() for c in ln.strip().strip('|').split('|')]
        first = cells[0] if cells else ''
        if not first or _re.match(r'^:?-{2,}:?$', first.replace(' ', '')):
            continue
        if _re.match(r'^(Nội dung|Phát biểu|Nhận định|Phương án)\s*$', first, _re.IGNORECASE):
            continue
        outl.append(first)
        outl.append('')
    return outl


def _md_block_rows(block_lines) -> list:
    rows = []
    for ln in block_lines:
        cells = [c.strip() for c in ln.strip().strip('|').split('|')]
        if cells and all(re.match(r'^:?-{2,}:?$', c.replace(' ', '')) or not c for c in cells)                 and any(c for c in cells):
            continue                    # dòng kẻ |---|---|
        rows.append(cells)
    return rows


def _is_frame_md_block(block_lines) -> bool:
    """Block bảng Markdown thực chất là KHUNG CHỮ của "Ví dụ n" / "Câu n" / đoạn văn
    đóng khung (xem pdf_word_figures.is_text_frame_rows) → phải thành chữ thường."""
    try:
        from core.pdf_word_figures import is_text_frame_rows
        return is_text_frame_rows(_md_block_rows(block_lines))
    except Exception:
        return False


def _frame_block_to_lines(block_lines) -> list:
    """Khung chữ → các dòng chữ: nối mọi ô có chữ của từng hàng (chữ nằm ở cột giữa)."""
    out = ['']
    for cells in _md_block_rows(block_lines):
        row = ' '.join(c for c in cells if c).strip()
        if row:
            out.append(row)
    out.append('')
    return out


_BULLET_AFTER_TEXT_RE = re.compile(r'(?m)^((?![-+*] |[|>#]|!\[)[^\n]*\S[^\n]*)\n(?=[-+] \S)')

_DS_HEAD_CELL_RE = re.compile(
    r'^(?:Nội dung|Phát biểu|Nhận định|Phương án|Mệnh đề|Ý|Câu|STT|Đ|S|Đúng|Sai|Đ/S|Đúng/Sai'
    r'|Đúng\s*-\s*Sai|Đáp án|Trả lời)?$', re.IGNORECASE)
_DS_MARK_CELL_RE = re.compile(r'^(?:Đ|S|Đúng|Sai|[☐□▢◻✓✗xX]|\[\s?\])?$')


def plain_ds_md_tables(text: str) -> str:
    """Mọi bảng Markdown là bảng câu hỏi ĐÚNG-SAI → các dòng chữ thuần, mỗi ý 1 dòng
    (bỏ hàng tiêu đề "Phát biểu | Đ | S", bỏ cột đánh dấu Đ/S, bỏ hàng trống). Nhãn ý
    nằm ở cột riêng ("| a) | nội dung | | |") được nối lại với nội dung. Bảng số liệu
    thật (không có cột Đ/S, không có ≥ 2 hàng mở đầu a) b)…) giữ nguyên. Idempotent."""
    if '|' not in text:
        return text
    lines = text.split('\n')
    out, i, n = [], 0, len(lines)
    while i < n:
        if not lines[i].lstrip().startswith('|'):
            out.append(lines[i])
            i += 1
            continue
        j = i
        while j < n and lines[j].lstrip().startswith('|'):
            j += 1
        block = lines[i:j]
        i = j
        if not _is_ds_md_block(block):
            if _is_frame_md_block(block):
                # "Ví dụ n" đóng khung AI/ODL chép thành bảng → chữ thường
                out.extend(_frame_block_to_lines(block))
            else:
                out.extend(block)
            continue
        if out and out[-1].strip():
            out.append('')
        for ln in block:
            cells = [c.strip() for c in ln.strip().strip('|').split('|')]
            if cells and re.match(r'^:?-{2,}:?$', cells[0].replace(' ', '')):
                continue
            if all(_DS_HEAD_CELL_RE.match(c.strip('* ')) for c in cells):
                continue                        # hàng tiêu đề / hàng trống
            keep = [c for c in cells if not _DS_MARK_CELL_RE.match(c.strip('* '))]
            row = ' '.join(keep).strip()
            if row:
                out.append(row)
                out.append('')
    return '\n'.join(out)


def _replace_tables_with_images(pdf_path: Path, work_dir: Path, md_path: Path,
                                progress_cb=None) -> Path:
    """
    Phát hiện bảng trong PDF (PyMuPDF find_tables), cắt thành ảnh và thay block
    bảng Markdown (| ... |) tương ứng bằng ![Bảng](figures/...).

    Ghép theo THỨ TỰ đọc (bảng PDF thứ N ↔ block markdown thứ N). Nếu lệch số
    lượng, thay được bao nhiêu hay bấy nhiêu; block còn lại giữ nguyên (Pandoc
    sẽ tạo bảng Word — fallback an toàn).

    NGOẠI LỆ (04/07/2026): bảng CÂU HỎI ĐÚNG-SAI (cột Đ/S, nhận định a-d) giữ
    TEXT — chuyển block thành các dòng nhận định, KHÔNG thay ảnh. Entry None
    trong table_refs giữ đúng cặp thứ tự với các bảng còn lại.
    """
    import re as _re
    try:
        import fitz
    except ImportError:
        return md_path

    fig_dir = work_dir / "figures"
    fig_dir.mkdir(exist_ok=True)

    # 1) Cắt mọi bảng trong PDF theo thứ tự trang → trên xuống
    table_refs = []
    try:
        doc = fitz.open(str(pdf_path))
    except Exception:
        return md_path
    for pidx, page in enumerate(doc):
        try:
            from core import pdf_page_memo as _memo
            tlist = _memo.tables(page)
        except Exception:
            tlist = []
        # Sắp xếp theo y (trên xuống) rồi x (trái qua phải)
        tlist.sort(key=lambda t: (round(t.bbox[1]), round(t.bbox[0])))
        for t in tlist:
            try:
                try:
                    rows = t.extract() or []
                except Exception:
                    rows = []
                if _is_ds_table_rows(rows):
                    # Bảng câu hỏi Đúng-Sai → giữ TEXT; None giữ chỗ cho đúng cặp
                    table_refs.append(None)
                    continue
                try:
                    from core.pdf_word_figures import is_figure_like_table, is_text_frame_rows
                    if not is_figure_like_table(t) and is_text_frame_rows(rows):
                        # KHUNG CHỮ ("Ví dụ n" đóng khung) → giữ chữ, không cắt ảnh.
                        # Không đưa vào table_refs: block markdown của nó (nếu ODL có
                        # xuất) được nhận ra riêng bằng _is_frame_md_block ở vòng dưới.
                        continue
                    if is_figure_like_table(t):
                        # Đồ thị có lưới ô vuông bị find_tables tưởng là bảng → KHÔNG
                        # phải bảng: bước gắn hình (pdf_word_figures) sẽ cắt và neo vào
                        # câu. Không đưa vào table_refs (ODL không xuất block cho nó;
                        # nếu có thì block toàn ô trống bị bỏ ở vòng dưới) để cặp thứ tự
                        # bảng↔block của các bảng THẬT không lệch.
                        continue
                except Exception:
                    pass
                clip = fitz.Rect(t.bbox)
                # Nới nhẹ biên để không cắt cụt viền/chữ
                clip = fitz.Rect(clip.x0 - 3, clip.y0 - 3, clip.x1 + 3, clip.y1 + 3)
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), clip=clip)
                try:
                    pix.set_dpi(144, 144)   # zoom 2 → 144 DPI: Word hiện đúng cỡ gốc
                except Exception:
                    pass
                name = f"p{pidx+1}_table{len(table_refs)+1}.png"
                pix.save(str(fig_dir / name))
                table_refs.append(f"figures/{name}")
            except Exception:
                pass
    doc.close()

    if not table_refs:
        return md_path
    if progress_cb:
        n_img = sum(1 for r in table_refs if r)
        n_ds = sum(1 for r in table_refs if r is None)
        progress_cb("table", f"Đã phát hiện {len(table_refs)} bảng → {n_img} thành ảnh, "
                             f"{n_ds} bảng Đúng-Sai giữ text…")

    # 2) Thay block bảng Markdown theo thứ tự
    content = md_path.read_text(encoding="utf-8", errors="replace")
    lines = content.split("\n")
    is_tbl = lambda s: bool(_re.match(r'^\s*\|.*\|\s*$', s))

    def _is_empty_grid_block(block) -> bool:
        """Block bảng markdown ≥ 12 ô mà ≤ 25 % ô có chữ = ODL xuất lưới đồ thị
        thành bảng → bỏ (hình do bước gắn hình chèn), không tiêu thụ ref bảng thật."""
        cells = filled = 0
        for ln in block:
            s = ln.strip().strip('|')
            if _re.match(r'^[\s|:\-]*$', s):
                continue
            for c in s.split('|'):
                cells += 1
                if c.strip():
                    filled += 1
        return cells >= 12 and filled <= 0.25 * cells

    out, i, used = [], 0, 0
    while i < len(lines):
        if is_tbl(lines[i]):
            j = i
            while j < len(lines) and is_tbl(lines[j]):
                j += 1
            if (j - i) >= 2:   # >=2 dòng mới coi là bảng
                block = lines[i:j]
                if _is_empty_grid_block(block):
                    i = j
                    continue
                if not _is_ds_md_block(block) and _is_frame_md_block(block):
                    out.extend(_frame_block_to_lines(block))   # khung chữ → chữ
                    i = j
                    continue
                ref = table_refs[used] if used < len(table_refs) else False
                if (used < len(table_refs) and ref is None) or _is_ds_md_block(block):
                    # Bảng Đúng-Sai → các dòng nhận định (text), không ảnh
                    out.extend(_ds_block_to_lines(block))
                    if used < len(table_refs):
                        used += 1
                elif used < len(table_refs):
                    out.append("")
                    out.append(f"![Bảng]({ref})")
                    out.append("")
                    used += 1
                else:
                    out.extend(block)   # hết ref → giữ nguyên (Pandoc tạo bảng Word)
            else:
                out.extend(lines[i:j])   # giữ nguyên
            i = j
        else:
            out.append(lines[i])
            i += 1

    md_path.write_text("\n".join(out), encoding="utf-8")
    return md_path


def _convert_via_odl(pdf_path: Path, work_dir: Path,
                     gemini_api_key: str = "", page_range: str | None = None,
                     niner_url: str = "", niner_key: str = "",
                     progress_cb=None) -> Path:
    """OpenDataLoader-PDF hybrid mode: PDF → Markdown (KHÔNG gọi AI — nhanh)."""
    try:
        import opendataloader_pdf
    except ImportError:
        raise RuntimeError(
            "Chưa cài opendataloader-pdf. Chạy: pip install opendataloader-pdf[hybrid]")

    work_dir.mkdir(parents=True, exist_ok=True)
    if progress_cb:
        progress_cb("odl", "OpenDataLoader đang phân tích PDF…")

    # Them Java vao PATH cua process hien tai de ODL goi duoc java subprocess
    jdir = _find_java_dir()
    if jdir and jdir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = os.environ.get("PATH", "") + os.pathsep + jdir
        os.environ["JAVA_HOME"] = str(Path(jdir).parent)

    odl_kwargs = dict(
        input_path=[str(pdf_path)],
        output_dir=str(work_dir),
        format="markdown",
        hybrid="docling-fast",
        hybrid_mode="auto",
        hybrid_fallback=True,
        quiet=True,
        # BẮT BUỘC (10/09/2026): mặc định ODL tự bỏ header/footer lặp và khi chạy
        # ≥ 2 trang nó NUỐT LUÔN đoạn đầu trang nằm sát header (mất cả câu dẫn
        # "Câu 14: …" của Đề 4). Giữ header/footer rồi tự lọc dòng kẻ ____ ở dưới.
        include_header_footer=True,
    )
    if page_range:
        odl_kwargs["pages"] = page_range  # ODL nhan "1-3" hoac "1,2,5"
    _run_odl(odl_kwargs)

    # Merge tất cả .md thành một file duy nhất
    if progress_cb:
        progress_cb("odl", "Gộp các trang Markdown…")
    md = _strip_rule_lines(_merge_md_files(work_dir))

    # Xoa anh nguyen trang, chuyen bang -> anh, xoa bullet, to dam.
    # KHONG goi AI sua cong thuc (cham + thuong vo ich voi de chu yeu la chu).
    # LaTeX $...$ neu co se duoc normalize_latex + Pandoc chuyen thanh OMML o _run_pandoc.
    md = _remove_page_images(md)
    # Bang -> anh: chen SAU _remove_page_images de anh bang khong bi xoa nham
    md = _replace_tables_with_images(pdf_path, work_dir, md, progress_cb=progress_cb)
    md = _strip_answer_bullets(md)
    md = _apply_bold_formatting(md)

    return md


# Gemini trả JSON: markdown (có {{FIGURE_N}} placeholder) + bbox từng hình
_GEMINI_PROMPT = (
    "Đây là một trang đề thi Vật Lý THPT Việt Nam.\n\n"
    "Trả về JSON THUẦN (không có ```json``` code block) theo đúng format:\n"
    "{\n"
    '  "markdown": "...",\n'
    '  "figures": [\n'
    '    {"id": 1, "bbox": [x1_pct, y1_pct, x2_pct, y2_pct], "caption": "..."}\n'
    "  ]\n"
    "}\n\n"
    "QUY TẮC cho markdown:\n"
    "1. Layout 2 cột (Phần I): đọc cột TRÁI hết từ trên xuống, sau đó cột PHẢI.\n"
    "   KHÔNG đọc ngang. Số câu phải liên tục 1, 2, 3, 4...\n"
    "2. Mỗi hình vẽ/đồ thị/sơ đồ VÀ MỖI BẢNG SỐ LIỆU → đặt {{FIGURE_1}}, "
    "{{FIGURE_2}}... đúng vị trí trong text (sau câu hỏi liên quan, trước đáp án). "
    "TRỪ bảng câu hỏi Đúng-Sai và ô trống điền đáp án — xem quy tắc 7a/7b.\n"
    "3. Công thức Vật lý/Toán → LaTeX: $v = v_0 + at$ hoặc $$F = ma$$\n"
    "3a. PHÂN SỐ / THƯƠNG: π/4 → $\\dfrac{\\pi}{4}$ (hoặc $\\pi/4$); 1/2 → $\\dfrac{1}{2}$. "
    "TUYỆT ĐỐI KHÔNG tách tử và mẫu thành 'π 4' — phải giữ dấu '/' hoặc \\dfrac.\n"
    "3b. Giữ ĐÚNG vị trí dấu '=': 'v = 2000 m/s' KHÔNG đổi thành 'v 2000 = m/s'. "
    "Đọc TRỌN VẸN mỗi đáp án (số + đơn vị), KHÔNG chèn ký tự lạ (□, ?, ).\n"
    "3c. KÝ HIỆU KHOA HỌC (số mũ của 10): đọc kỹ phần mũ nhỏ phía trên. "
    "1,5.10⁶ Hz → $1,5.10^6\\text{Hz}$; 3.10⁻⁶ → $3.10^{-6}$. Dấu CHẤM nhân trước 10 "
    "(KHÔNG \\cdot, KHÔNG \\times), thập phân dấu PHẨY trần (KHÔNG {,}). "
    "TUYỆT ĐỐI KHÔNG viết liền '106', '102' — số mũ phải ở dạng $10^6$, $10^{-6}$.\n"
    "3d. ĐƠN VỊ trong công thức bọc \\text{...}, số mũ đơn vị NGOÀI \\text: "
    "$g = 10\\text{m/s}^2$; $1,0\\text{cm}^2$; $c = 0,460\\text{kJ/kg.K}$. "
    "NHIỆT ĐỘ: $25^\\circ\\text{C}$ (dùng ^\\circ, KHÔNG ký tự °); góc: $45^\\circ$. "
    "Số + đơn vị ĐƠN GIẢN (không mũ/độ/khoa học) để text thường KHÔNG bọc $: 1,5J, 20N, 30 m. "
    "THỂ TÍCH luôn bọc $ và viết đơn vị bằng \\text{}: $V = 3,3.10^{-3}\\text{m}^3$, "
    "$20\\text{cm}^3$, $5\\text{dm}^3$, lít viết $2\\text{l}$ (KHÔNG viết 'lít' trong công thức).\n"
    "3e. Dấu $ phải LUÔN ĐỦ CẶP mở-đóng. Biểu thức so sánh nằm TRỌN trong 1 cặp $: "
    "viết $T_1 > T_0$, TUYỆT ĐỐI KHÔNG viết '$T_1 >$ T_0$' (dư 1 dấu $ lẻ).\n"
    "4. Đáp án A/B/C/D: **A.** text, **B.** text — mỗi cái 1 dòng, tô đậm, ĐÚNG THỨ TỰ A→B→C→D\n"
    "5. Ý a/b/c/d Đúng-Sai: **a)** text — mỗi ý 1 dòng, tô đậm\n"
    "6. Số câu: **Câu 1.** **Câu 2.** ... — tô đậm\n"
    "7. BẢNG SỐ LIỆU: KHÔNG viết Markdown table. Thay bằng {{FIGURE_N}} và "
    "khai báo trong figures (sẽ được cắt thành ảnh giữ nguyên định dạng)\n"
    "7a. NGOẠI LỆ — BẢNG CÂU HỎI ĐÚNG-SAI (bảng có cột 'Đ'/'S' hoặc 'Đúng'/'Sai', "
    "mỗi hàng là 1 nhận định a/b/c/d): KHÔNG PHẢI hình, TUYỆT ĐỐI KHÔNG tạo {{FIGURE}} "
    "cho bảng này — đọc TOÀN BỘ nội dung thành TEXT: câu dẫn trước, rồi mỗi nhận định "
    "1 dòng theo quy tắc 5 (**a)** ... **b)** ...). Bỏ qua 2 cột Đ/S trống (chỉ là ô tick).\n"
    "7b. Ô/KHUNG KẺ TRỐNG để học sinh điền đáp án (trả lời ngắn): KHÔNG phải hình, "
    "KHÔNG {{FIGURE}} — thay bằng 1 dòng '**Điền đáp án:**'.\n"
    "8. Giữ nguyên tiếng Việt có dấu, đúng chính tả\n\n"
    "QUY TẮC cho figures:\n"
    "- bbox: [left%, top%, right%, bottom%] tính theo % chiều rộng/cao trang (0.0–100.0)\n"
    "- Liệt kê: hình vẽ vật lý, đồ thị (v-t, x-t, I-U...), sơ đồ mạch điện, "
    "hình học, VÀ MỌI BẢNG SỐ LIỆU\n"
    "- KHÔNG liệt kê: văn bản thuần, công thức rời, logo, số trang, "
    "bảng câu hỏi Đúng-Sai (cột Đ/S — đọc thành text theo 7a), ô trống điền đáp án (7b)\n"
    "- caption: mô tả ngắn bằng tiếng Việt (vd: 'Đồ thị v-t', 'Bảng số liệu', 'Sơ đồ mạch RLC')\n"
    "- Nếu trang không có hình/bảng → figures: []"
)


# Prompt riêng cho TRANG SCAN (ảnh chụp). Khác _GEMINI_PROMPT ở mấy điểm sống còn:
#   - nói rõ đây là bản scan, nhiệm vụ số một là ĐỌC ĐỦ (prompt digital không hề
#     nhắc tới scan, cũng không có lệnh đọc đủ)
#   - BỎ "số câu phải liên tục 1,2,3,4": sách scan hay bắt đầu giữa câu, lệnh đó
#     khiến model tự đánh số lại và bỏ phần lẻ đầu/cuối trang
#   - BỎ ép đọc 2 cột: sách scan thường 1 cột, ép 2 cột làm model đọc ngang
#   - Bảng số liệu → BẢNG MARKDOWN (không phải {{FIGURE}}): trên trang scan bbox
#     hay lệch, mà placeholder không cắt được thì mất nguyên bảng
#   - nén vi-quy-tắc LaTeX lại cho gọn để model dồn sức vào việc đọc đủ
#   - bắt buộc anchor_text để neo hình: trang scan không có lớp text để so khớp
#   - toạ độ hình dạng box_2d [ymin, xmin, ymax, xmax] thang 0–1000 — định dạng
#     GỐC của Gemini. Ép dùng % thì Gemini 3.x hay "trượt" về thang 0–1000, lẫn
#     cả hai trong một khung → 31/33 hình của 1 đề scan 20 trang không cắt được
#     (đo 01/10/2026). Đọc lại toạ độ: _fig_bbox_pct.
_SCAN_PROMPT = (
    "Đây là ẢNH CHỤP/BẢN SCAN một trang sách hoặc đề thi Vật lí THPT Việt Nam.\n"
    "Chữ có thể mờ, lệch, dính nhau.\n\n"
    "NHIỆM VỤ SỐ MỘT: ĐỌC TOÀN BỘ chữ trên trang, KHÔNG BỎ SÓT dòng nào.\n"
    "Thà đọc hơi sai một từ còn hơn bỏ qua cả một ý. Trước khi trả lời, hãy tự\n"
    "quét lại từ mép trên xuống mép dưới xem còn dòng nào chưa ghi không.\n\n"
    "Trả về JSON THUẦN (không có ```json``` code block) theo đúng format:\n"
    "{\n"
    '  "markdown": "...",\n'
    '  "figures": [\n'
    '    {"id": 1, "box_2d": [ymin, xmin, ymax, xmax], '
    '"anchor_text": "...", "caption": "..."}\n'
    "  ]\n"
    "}\n\n"
    "QUY TẮC ĐỌC\n"
    "1. Đọc theo đúng thứ tự mắt đọc. Tự nhận ra trang 1 cột hay 2 cột: CHỈ KHI "
    "thấy rõ hai khối chữ song song mới đọc hết cột trái rồi sang cột phải. "
    "Sách thường là 1 cột — đừng tự chẻ thành 2 cột.\n"
    "2. GIỮ NGUYÊN số thứ tự IN TRÊN TRANG (Câu 37, Bài 12, Ví dụ 3, ý a), b)...). "
    "TUYỆT ĐỐI KHÔNG đánh số lại từ 1, KHÔNG sắp xếp lại.\n"
    "3. Trang bắt đầu hoặc kết thúc GIỮA một câu là bình thường: cứ ghi đúng phần "
    "nhìn thấy, không bịa thêm, không bỏ phần lẻ đó đi.\n"
    "4. BỎ: watermark, tên website, header/footer lặp, số trang.\n"
    "5. Giữ nguyên tiếng Việt có dấu. Tự sửa lỗi OCR hiển nhiên (chữ dính, thiếu "
    "dấu) nhưng KHÔNG đổi số liệu, KHÔNG đổi đơn vị.\n\n"
    "ĐỊNH DẠNG\n"
    "6. Số câu: **Câu 37.** — Phương án: **A.** mỗi phương án 1 dòng, đúng thứ tự "
    "A→B→C→D — Ý đúng/sai: **a)** mỗi ý 1 dòng.\n"
    "7. Tiêu đề bài/mục → heading Markdown (##, ###).\n"
    "8. BẢNG SỐ LIỆU → viết thành BẢNG MARKDOWN chuẩn (| ... | và |---|). "
    "KHÔNG biến bảng thành hình.\n\n"
    "CÔNG THỨC (ngắn gọn, bắt buộc)\n"
    "9. Công thức → $...$; phân số → $\\dfrac{a}{b}$ hoặc giữ dấu '/', TUYỆT ĐỐI "
    "KHÔNG tách tử-mẫu thành 'π 4'.\n"
    "10. Số mũ của 10: $1,5.10^{6}$, $3.10^{-6}$ — dấu CHẤM nhân, thập phân dấu "
    "PHẨY trần. KHÔNG viết liền '106', '10-6'.\n"
    "11. Đơn vị trong công thức bọc \\text{}, mũ NGOÀI: $10\\text{m/s}^2$, "
    "$25^\\circ\\text{C}$, $45^\\circ$, $V = 3,3.10^{-3}\\text{m}^3$, lít viết "
    "$2\\text{l}$. Số + đơn vị ĐƠN GIẢN (20N, 1,5J) để text thường, KHÔNG bọc $.\n"
    "12. Dấu $ LUÔN ĐỦ CẶP; cả biểu thức so sánh nằm trong MỘT cặp: $T_1 > T_0$.\n\n"
    "HÌNH VẼ\n"
    "13. Mỗi hình vẽ / đồ thị / sơ đồ mạch → đặt {{FIGURE_1}}, {{FIGURE_2}}... đúng "
    "chỗ trong markdown và khai trong \"figures\".\n"
    "14. box_2d: [ymin, xmin, ymax, xmax] — toạ độ CHUẨN HOÁ 0–1000 theo ảnh "
    "(0 = mép trên/mép trái, 1000 = mép dưới/mép phải; y TRƯỚC, x SAU). Khung bao "
    "TRỌN hình, kể cả nhãn chữ trên hình (A, B, I₁, (1)…).\n"
    "15. anchor_text = NGUYÊN VĂN 6–12 từ đầu của dòng chữ ngay TRÊN (hoặc bên cạnh) "
    "hình đó — dùng để đặt hình vào đúng chỗ. BẮT BUỘC có.\n"
    "16. KHÔNG khai: bảng số liệu, công thức rời, logo, số trang, watermark, ô kẻ "
    "trống để điền đáp án (thay bằng dòng '**Điền đáp án:**').\n"
    "17. Trang không có hình → figures: []"
)

# Nhắc khi chỉ gửi MỘT PHẦN của trang (đọc lại theo nửa trang khi bị cắt giữa đường)
_SCAN_STRIP_HINT = (
    "LƯU Ý: ảnh này chỉ là MỘT PHẦN của trang. Câu/ý nào bị cắt cụt ở mép trên "
    "hoặc mép dưới ảnh thì BỎ QUA, phần kia của trang đã có. Chỉ ghi những gì "
    "nhìn thấy trọn vẹn.\n\n"
)


def _render_page_png(doc, idx: int, zoom: int = 2):
    """Render 1 trang PDF → (png_bytes, width, height). Gọi ở luồng chính
    (fitz KHÔNG an toàn đa luồng) rồi truyền bytes cho các luồng Gemini."""
    import fitz
    page = doc[idx]
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
    return pix.tobytes("png"), pix.width, pix.height


class VisionBlocked(RuntimeError):
    """Gemini trả RỖNG vì bộ lọc Google (finish_reason 'recitation': trang đề trùng nguyên
    văn tài liệu phổ biến trên mạng, hoặc safety). Không phải lỗi mạng — retry/đổi model
    Gemini đều bị chặn y hệt → caller phải lùi sang ODL (lớp chữ) cho trang đó."""


class VisionTruncated(RuntimeError):
    """Model đọc trang chưa xong đã hết hạn mức output (finish_reason 'length' /
    MAX_TOKENS). Mang theo phần text đã nhận ở .partial để caller đọc lại trang
    theo từng nửa. Trước đây trường hợp này bị coi là kết quả hợp lệ → mất nửa
    cuối trang mà không ai biết."""

    def __init__(self, partial: str = ""):
        super().__init__("Model bị cắt giữa đường (hết hạn mức output)")
        self.partial = partial or ""


class PageLost(RuntimeError):
    """ODL không lấy được chữ nào cho dải trang này (trang scan: thứ duy nhất ODL
    xuất ra là ảnh nguyên trang, mà ảnh đó bị _remove_page_images xoá). Phải raise
    để caller biết mà lùi sang Vision — trước đây hàm trả chuỗi rỗng im lặng."""


_BLOCK_REASONS = ('recitation', 'content_filter', 'safety', 'blocklist', 'prohibited_content')

# Hạn mức output cho Vision. Model ag/ là loại "thinking" (phần suy nghĩ cũng ăn
# hạn mức) nên phải để rộng; trang scan dày chữ trước đây bị cắt âm thầm.
_VISION_MAX_TOKENS = 16000              # nhánh 9Router (bằng core/importer.py)
_VISION_MAX_OUTPUT_GEMINI = 32768       # nhánh Gemini API trực tiếp
# Thời hạn 1 lời gọi khóa Gemini trực tiếp. Không đặt thì SDK chờ tới 600 s MỖI lời gọi:
# 20/12/2026 một trang bị chặn (recitation) đi hết 3 model trực tiếp → 18 trang mất 26 phút.
GEMINI_DIRECT_TIMEOUT = 90              # s


def _retry_seconds(msg: str) -> float:
    """Số giây Google bảo chờ trong lỗi 429."""
    from core.gemini_keys import retry_seconds
    return retry_seconds(msg)


def _direct_quota_cooldown(msg: str) -> int:
    """Khóa Gemini trực tiếp HẾT HẠN MỨC NGÀY (gói miễn phí: 20 lượt/ngày/model) hoặc Google
    bảo chờ > 60 s → số giây nên tránh model đó; 0 = chỉ là giới hạn theo phút (chờ rồi thử
    lại được). Trước đây lỗi này vẫn ngủ ~28 s rồi gọi lại, ở MỌI trang."""
    low = (msg or '').lower()
    if not ('429' in low or 'resource_exhausted' in low or 'quota' in low):
        return 0
    sec = _retry_seconds(msg)
    if 'perday' in low or 'per day' in low or sec > 60:
        from core.model_chain import QUOTA_TTL_DEFAULT, QUOTA_TTL_MAX
        return int(max(60, min(QUOTA_TTL_MAX, sec or QUOTA_TTL_DEFAULT)))
    return 0


def _direct_models(skip: str = "") -> list:
    """Model khóa Gemini trực tiếp còn dùng được (bỏ model đang bị nhớ là hết hạn mức)."""
    from core.model_chain import is_dead
    return [m for m in _GEMINI_DIRECT_MODELS if m != skip and not is_dead(m)]

# Đường dự phòng bằng key Gemini trực tiếp của thầy, thử lần lượt — khai báo ở config.py
try:
    from config import GEMINI_DIRECT_MODELS as _GDM
    _GEMINI_DIRECT_MODELS = tuple(_GDM)
except Exception:  # chạy lẻ ngoài app
    _GEMINI_DIRECT_MODELS = ("gemini-3.5-flash", "gemini-2.5-flash")


def _resp_text(resp) -> str:
    """Lấy text từ response Gemini. resp.text ném lỗi khi candidate không có part
    (bị chặn, hoặc cắt ngay từ token đầu) → phải tự gom part."""
    try:
        return resp.text or ""
    except Exception:
        pass
    try:
        out = []
        for cand in (getattr(resp, "candidates", None) or []):
            content = getattr(cand, "content", None)
            for part in (getattr(content, "parts", None) or []):
                t = getattr(part, "text", "")
                if t:
                    out.append(t)
        return "".join(out)
    except Exception:
        return ""


def _hedged(fn, after: float):
    """Chạy fn(); quá `after` giây chưa xong → gửi thêm 1 lần y hệt, lấy kết quả về
    TRƯỚC (lần kia bỏ). Đo 16/10/2026: 1 trang AI trả chậm bất thường 72 s (bình
    thường ~10 s) kéo cả đề 23 trang từ 57 s lên 98 s. Lỗi trước `after` → ném ngay."""
    import concurrent.futures as cf
    from core.model_chain import router_off
    ex = cf.ThreadPoolExecutor(max_workers=2)
    try:
        f1 = ex.submit(fn)
        try:
            return f1.result(timeout=after)
        except cf.TimeoutError:
            pass
        if router_off():
            # Đang chạy bằng khóa Gemini trực tiếp, mỗi khóa chỉ 20 lượt/ngày: không gửi trùng
            return f1.result()
        nhat_ky.dem("gui_lai")
        pending = {f1, ex.submit(fn)}
        last = None
        while pending:
            done, pending = cf.wait(pending, return_when=cf.FIRST_COMPLETED)
            for f in done:
                try:
                    return f.result()
                except Exception as e:  # noqa: BLE001
                    last = e
        raise last
    finally:
        ex.shutdown(wait=False, cancel_futures=True)


from core.page_gate import (MalformedReply, coverage, number_gaps, page_defects,  # noqa: E402
                            page_payload, balance_bold, protect_math, strip_echo)


def _vision_call(model: str, img_bytes: bytes, prompt: str,
                 niner_url: str = "", niner_key: str = "",
                 gemini_api_key: str = "", max_retries: int = 2) -> str:
    """Như _vision_call_chain, kèm chống trang trả chậm bất thường (_hedged). Không đường nào
    gọi được (9Router + mọi khóa Gemini) → khóa Claude, nếu gemini_api_key có kèm. Claude nằm
    NGOÀI _hedged để trang chậm không bị gửi — và tính tiền — hai lần; model chỉ định đích
    danh (lượt đọc lại của trang chưa đạt) không chuyển sang Claude."""
    from core import claude_read, gemini_keys
    from core.model_chain import is_auto, router_off
    call = lambda: _vision_call_chain(model, img_bytes, prompt, niner_url, niner_key,  # noqa: E731
                                      gemini_api_key, max_retries)
    chinh = (lambda: _hedged(call, VISION_HEDGE_AFTER)) if VISION_HEDGE_AFTER else call  # noqa: E731
    ck = gemini_keys.claude_key(gemini_api_key)
    _nguon.api_bao_cut = not is_auto(model) and "/" not in model
    if not ck or not is_auto(model):
        r = chinh()
        _nguon.api_bao_cut = _nguon.api_bao_cut or router_off()
        return r

    def _claude():
        text, cut = claude_read.read_page(img_bytes, prompt, ck)
        text = strip_echo(text.strip(), prompt)
        if not text:
            raise RuntimeError("Claude trả rỗng")
        if cut:
            raise VisionTruncated(text)
        return text
    luot = claude_read.Luot(time.time())
    r = claude_read.with_backup(chinh, _claude, stop=(VisionBlocked, VisionTruncated), luot=luot)
    _nguon.api_bao_cut = luot.nguon == "claude" or router_off()
    return r


# Bản đọc gần nhất của luồng này do khóa trực tiếp trả (API có báo khi bị cắt giữa chừng) hay do 9Router
_nguon = threading.local()


def _vision_call_chain(model: str, img_bytes: bytes, prompt: str,
                       niner_url: str = "", niner_key: str = "",
                       gemini_api_key: str = "", max_retries: int = 2) -> str:
    """
    Gửi 1 ảnh trang + prompt cho model Vision, trả về text.
      - model 'auto'/rỗng → thử lần lượt config.VISION_MODELS qua 9Router; model bị
        khai tử (404 / "no longer available") thì tự chuyển model kế. Mọi model 9Router
        đều chết + có Gemini key → khóa Gemini trực tiếp.
      - model có '/' (vd ag/gemini-3-flash) → chỉ gọi đúng model đó qua 9Router.
      - model không '/' (vd gemini-2.5-flash) → gọi Gemini API trực tiếp.
    """
    from core.model_chain import ModelDead, is_auto, is_dead, run_chain, vision_models

    if not is_auto(model) and "/" not in model:
        return _vision_call_one(model, img_bytes, prompt, niner_url, niner_key,
                                gemini_api_key, max_retries)
    try:
        # Mọi model 9Router đang bị nhớ là hết lượt / chết → đi thẳng khóa Gemini,
        # khỏi tốn 1 lượt gọi hỏng cho mỗi trang (sách 50 trang = 50 lượt)
        if gemini_api_key and all(is_dead(m) for m in vision_models(model)):
            raise ModelDead("mọi model 9Router đang hết lượt / không dùng được")
        return run_chain(
            lambda m: _vision_call_one(m, img_bytes, prompt, niner_url, niner_key,
                                       gemini_api_key, max_retries),
            preferred=model, passthrough=(VisionBlocked, VisionTruncated))
    except ModelDead:
        models = _direct_models()
        if not gemini_api_key or not models:
            raise
        # max_retries=0: chờ giới hạn theo phút là việc của first_model
        from core.gemini_keys import first_model
        return first_model(models, lambda m: _vision_call_one(
            m, img_bytes, prompt, gemini_api_key=gemini_api_key, max_retries=0),
            stop=(VisionTruncated,), any_error=True)


def _vision_call_one(model: str, img_bytes: bytes, prompt: str,
                     niner_url: str = "", niner_key: str = "",
                     gemini_api_key: str = "", max_retries: int = 2) -> str:
    """
    Gọi ĐÚNG 1 model, trả về text. Tự lùi (backoff) khi 429.
      - model có '/' → 9Router (OpenAI-compatible, ảnh base64).
      - model không '/' → Gemini API trực tiếp.
    Fallback: 9Router lỗi (không phải do model chết) + có Gemini key → Gemini trực tiếp.
    Model bị khai tử → ModelDead (để _vision_call thử model kế trong danh sách).
    Trả rỗng / finish_reason recitation → VisionBlocked ngay (trước đây trả "" im lặng
    → trang mất trắng trong Word; và fallback Gemini trực tiếp cũng bị chặn y hệt).
    """
    import time as _t
    import re as _re
    import base64 as _b64
    from core.model_chain import ModelDead, looks_dead, looks_down, looks_exhausted

    is_router = "/" in model
    last = None
    for attempt in range(max_retries + 1):
        try:
            if is_router:
                from openai import OpenAI
                client = OpenAI(api_key=niner_key or "9router",
                                base_url=niner_url or "http://127.0.0.1:20128/v1",
                                timeout=120, max_retries=0)
                b64 = _b64.b64encode(img_bytes).decode()
                resp = client.chat.completions.create(
                    model=model,
                    temperature=0.1,
                    max_tokens=_VISION_MAX_TOKENS,
                    messages=[{"role": "user", "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url",
                         "image_url": {"url": f"data:image/png;base64,{b64}"}}]}])
                ch = resp.choices[0]
                # gemini-3-flash hay chép lại cả lời dặn trước câu trả lời (17/12/2026)
                text = strip_echo((ch.message.content or "").strip(), prompt)
                reason = (getattr(ch, "finish_reason", "") or "").lower()
                if reason in _BLOCK_REASONS or not text:
                    raise VisionBlocked(f"Gemini bị Google chặn ({reason or 'rỗng'})")
                if looks_dead(text=text):
                    # HTTP 200 nhưng nội dung là câu "… is no longer available"
                    raise ModelDead(text[:160])
                if reason == "length":
                    # Bị cắt giữa đường: trước đây vẫn coi là hợp lệ → mất nửa
                    # cuối trang mà không ai biết. Mang theo phần đã đọc để
                    # người gọi đọc lại theo nửa trang.
                    raise VisionTruncated(text)
                return text
            else:
                from core import gemini_keys
                cfg = {"max_output_tokens": _VISION_MAX_OUTPUT_GEMINI, "temperature": 0.1}
                if "JSON" in prompt:
                    # Chỉ ép khi lời dặn xin JSON: PDF→Markdown xin Markdown thuần, ép thì
                    # Google bọc cả trang trong {"page_content": "…"}
                    cfg["response_mime_type"] = "application/json"
                resp = gemini_keys.generate(
                    gemini_api_key, model,
                    [{"mime_type": "image/png", "data": img_bytes}, prompt],
                    config=cfg, timeout=GEMINI_DIRECT_TIMEOUT)
                cand = resp.candidates[0] if getattr(resp, "candidates", None) else None
                fr = getattr(cand, "finish_reason", None)
                fr_name = str(getattr(fr, "name", fr) or "").upper()
                if fr_name in ("RECITATION", "SAFETY", "BLOCKLIST", "PROHIBITED_CONTENT") or fr == 4:
                    raise VisionBlocked(f"Gemini bị Google chặn ({fr_name})")
                text = strip_echo((_resp_text(resp) or "").strip(), prompt)
                if not text:
                    # Trước đây return "" im lặng ở đây → trang mất trắng
                    raise VisionBlocked(f"Gemini trả rỗng ({fr_name or 'không rõ'})")
                if fr_name == "MAX_TOKENS":
                    raise VisionTruncated(text)
                return text
        except (VisionBlocked, ModelDead):
            raise
        except Exception as e:
            last = e
            msg = str(e)
            if is_router and not isinstance(e, VisionTruncated) and looks_dead(e):
                raise ModelDead(msg[:200])
            if is_router and not isinstance(e, VisionTruncated) and (looks_exhausted(e) or looks_down(e)):
                # HẾT LƯỢT ("reset after 2h…") / 9Router không chạy → chờ thử lại vô ích;
                # run_chain ghi nhớ, thử model kế, hết cả thì chuyển khóa Gemini
                raise
            rate = ('429' in msg or 'RESOURCE_EXHAUSTED' in msg
                    or 'quota' in msg.lower() or 'exhausted' in msg.lower())
            if rate and not is_router:
                cool = _direct_quota_cooldown(msg)
                if cool:
                    # Hết hạn mức NGÀY của khóa trực tiếp: chờ vô ích → nhớ lại để các
                    # trang sau bỏ qua model này, báo ngay cho nơi gọi thử cách khác
                    from core.model_chain import mark_dead
                    mark_dead(model, msg[:200], ttl=cool)
                    break
            if rate and attempt < max_retries:
                wait = _retry_seconds(msg) or (5.0 * (attempt + 1))
                _t.sleep(min(wait + 0.5, 30))
                continue
            break
    # Fallback: 9Router hỏng nhưng có Gemini key → dùng key trực tiếp của thầy.
    # Thử lần lượt vài model (key truy cập được cả gemini-3.5-flash, mạnh hơn
    # gemini-2.5-flash vốn hard-code ở đây), và kiểm finish_reason đàng hoàng
    # thay vì nhận "" âm thầm.
    if is_router and gemini_api_key:
        for fb_model in _direct_models():
            try:
                return _vision_call_one(fb_model, img_bytes, prompt,
                                        gemini_api_key=gemini_api_key,
                                        max_retries=1)
            except VisionTruncated:
                raise
            except Exception as e:
                last = e
                continue
    raise last if last else RuntimeError("Vision call lỗi không rõ")


def _axis_pct(a: float, c: float):
    """Một trục (đầu, cuối) của bbox Gemini → (đầu, cuối) theo %, hoặc None.

    Gemini 3.x được dặn trả % (0–100) nhưng hay trả thang 0–1000 (định dạng
    box_2d nó quen), có khi lẫn cả hai TRONG CÙNG một trục: [655, …, 94, …] =
    65,5% → 94%. Số > 100 chắc chắn là phần nghìn; số ≤ 100 thì ưu tiên CÙNG đơn
    vị với đầu kia của trục, khung vô lí (đầu ≥ cuối) mới thử đơn vị còn lại.
    Đo trên đề scan thật: [74, 99, 90, 186] ↔ PDF x 71–89%, y 10–18%;
    [76, 198, 882, 298] ↔ x 9–88%, y 20–30%."""
    if a < 0 or c < 0:
        return None
    if a <= 100 and c <= 100:
        order = [(a, c)]
    elif a > 100 and c > 100:
        order = [(a / 10, c / 10)]
    elif c > 100:
        order = [(a / 10, c / 10), (a, c / 10)]
    else:
        order = [(a / 10, c / 10), (a / 10, c)]
    for lo, hi in order:
        if hi <= 100.5 and hi - lo >= 0.5:
            return lo, min(hi, 100.0)
    return None


def _fig_bbox_pct(fig: dict) -> list:
    """Khung hình Gemini khai → [x0, y0, x1, y1] theo % ảnh, [] nếu vô lí.
    Nhận cả box_2d [ymin, xmin, ymax, xmax] thang 0–1000 (prompt trang scan) lẫn
    bbox [x0, y0, x1, y1] theo % (prompt trang digital — đơn vị tự nhận qua
    _axis_pct vì model hay lẫn)."""
    b2 = fig.get("box_2d")
    if isinstance(b2, (list, tuple)) and len(b2) == 4:
        try:
            ymin, xmin, ymax, xmax = (float(v) for v in b2)
        except (TypeError, ValueError):
            return []
        if min(ymin, xmin) < 0 or max(ymax, xmax) > 1005:
            return []
        out = [xmin / 10, ymin / 10, min(xmax / 10, 100.0), min(ymax / 10, 100.0)]
        return out if out[2] - out[0] >= 0.5 and out[3] - out[1] >= 0.5 else []
    b = fig.get("bbox")
    if not isinstance(b, (list, tuple)) or len(b) != 4:
        return []
    try:
        x0, y0, x1, y1 = (float(v) for v in b)
    except (TypeError, ValueError):
        return []
    xa, ya = _axis_pct(x0, x1), _axis_pct(y0, y1)
    if not xa or not ya:
        return []
    return [xa[0], ya[0], xa[1], ya[1]]


# PyMuPDF KHÔNG an toàn đa luồng — mọi lần mở/render từ luồng phụ phải đi qua
# khoá này (render ảnh trang theo yêu cầu, ảnh trang gốc khi trang lỗi).
_FITZ_LOCK = threading.RLock()


class _PageRenderer:
    """Render ảnh trang THEO YÊU CẦU trong luồng làm việc, thay vì render trước
    mọi trang ở luồng chính (sách scan 436 trang × ~0,5 MB ≈ 214 MB RAM giữ suốt
    quá trình). Render ~0,3 s trong khi mỗi lời gọi Vision ~10 s chạy song song
    nên khoá không thành cổ chai; đỉnh RAM chỉ còn vài trang đang xử lý."""

    def __init__(self, pdf_path: Path, scan_set: set):
        import fitz
        with _FITZ_LOCK:
            self._doc = fitz.open(str(pdf_path))
        self._scan = set(scan_set or ())

    def __call__(self, idx: int):
        with _FITZ_LOCK:
            return _render_page_png(self._doc, idx,
                                    zoom=(3 if idx in self._scan else 2))

    def close(self):
        with _FITZ_LOCK:
            try:
                self._doc.close()
            except Exception:
                pass


# Bộ nhớ đệm kết quả Vision TỪNG TRANG — chạy lại (đứt mạng giữa chừng, chuyển
# lại dải trang chồng nhau, chuyển lại cả file) không phải gọi AI lại trang đã
# đọc. KHOÁ THEO NỘI DUNG PDF + model + prompt, KHÔNG theo thư mục làm việc: file
# upload luôn tên 0.pdf, 1.pdf… nên marker_out/0 dùng chung cho mọi đề khác nhau.
_PAGE_CACHE_DIR = MARKER_OUT / "_page_cache"
_PAGE_CACHE_VERSION = "3"      # tăng khi đổi cách đọc / hậu xử lý markdown trang (kể cả _TEXT_LAYER_HINT)
_PAGE_CACHE_DAYS = 7


def _page_cache_key(pdf_path: Path, model: str) -> str:
    import hashlib
    h = hashlib.sha1()
    with open(pdf_path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    from core.model_chain import configured, is_auto
    # 'auto' → khoá theo cả danh sách model: đổi thứ tự/đổi model trong config là
    # đọc lại, không lấy nhầm trang do model cũ đọc
    model_part = "auto:" + ",".join(configured()) if is_auto(model) else model
    for part in (model_part, _SCAN_PROMPT, _GEMINI_PROMPT, _PAGE_CACHE_VERSION):
        h.update((part or "").encode("utf-8"))
    return h.hexdigest()[:20]


class _PageCache:
    """markdown + hình (p{N}_fig*.png, p{N}_gemini_boxes*.json) của từng trang đã
    đọc THÀNH CÔNG. Trang lỗi (ảnh trang gốc + cảnh báo) không lưu → lần sau đọc
    lại. Mọi lỗi I/O đều bỏ qua: bộ nhớ đệm chỉ để nhanh hơn, không được làm hỏng
    việc chuyển."""

    def __init__(self, pdf_path: Path, model: str, fig_dir: Path):
        self.fig_dir = fig_dir
        try:
            self.dir = _PAGE_CACHE_DIR / _page_cache_key(pdf_path, model)
        except Exception:
            self.dir = None

    def get(self, idx: int):
        if self.dir is None:
            return None
        p = self.dir / f"p{idx+1:04d}.md"
        try:
            if not p.exists():
                return None
            md = p.read_text(encoding="utf-8")
            for f in self.dir.glob(f"p{idx+1}_*"):
                shutil.copy2(f, self.fig_dir / f.name)
            os.utime(self.dir)          # còn dùng → chưa bị dọn
            return md
        except Exception:
            return None

    def put(self, idx: int, md: str) -> None:
        if self.dir is None:
            return
        try:
            self.dir.mkdir(parents=True, exist_ok=True)
            for f in self.fig_dir.glob(f"p{idx+1}_*"):
                if f.name.startswith(f"p{idx+1}_fig") or "_gemini_boxes" in f.name:
                    shutil.copy2(f, self.dir / f.name)
            tmp = self.dir / f"p{idx+1:04d}.md.tmp"
            tmp.write_text(md, encoding="utf-8")
            os.replace(tmp, self.dir / f"p{idx+1:04d}.md")
        except Exception:
            pass


def cleanup_page_cache(days: int = _PAGE_CACHE_DAYS) -> int:
    """Xoá bộ nhớ đệm trang không dùng quá `days` ngày. Trả số thư mục đã xoá."""
    n = 0
    try:
        cutoff = time.time() - days * 86400
        for d in _PAGE_CACHE_DIR.iterdir():
            if d.is_dir() and d.stat().st_mtime < cutoff:
                shutil.rmtree(d, ignore_errors=True)
                n += 1
    except Exception:
        pass
    return n


# Sách scan lớn: cảnh báo TRƯỚC khi xếp hàng. Thời gian ước lượng theo số đo thật
# (01/10/2026: đề scan 20 trang 186–227 s qua 9Router ≈ 10 s/trang).
LARGE_SCAN_PAGES = 80
SCAN_SEC_PER_PAGE = 10
SCAN_CHUNK = 50

# Số trang gửi AI Vision CÙNG LÚC (đường lai) — nút thắt thời gian. Đo 16/10/2026 đề
# 23 trang (18 trang qua AI): 4 luồng 52 s pha đọc AI, 8 luồng 34 s, 0 lỗi 429. Sách
# scan lớn (> 40 trang scan) giữ ít luồng cho đỡ dính 429 kéo dài.
VISION_WORKERS = 8
VISION_WORKERS_BIG_SCAN = 4
VISION_HEDGE_AFTER = 40     # s — xem _hedged; 0 = tắt


def scan_size_check(pdf_path: str, page_range: str | None = None) -> dict:
    """Đếm trang scan trong dải trang sẽ chuyển → {pages, scan_pages, large,
    est_min, ranges} (ranges = gợi ý chia dải SCAN_CHUNK trang, đánh số từ 1).
    Lỗi → large=False (không chặn việc chuyển)."""
    try:
        import fitz
        from core.pdf_scan import analyze_pdf
        with fitz.open(str(pdf_path)) as d:
            n = d.page_count
        idxs = _parse_page_range(page_range, n) if page_range else list(range(n))
        a = analyze_pdf(str(pdf_path), page_indices=idxs)
        n_scan = len(a.get("scan_pages") or ())
        ranges = []
        for k in range(0, len(idxs), SCAN_CHUNK):
            grp = idxs[k:k + SCAN_CHUNK]
            ranges.append(f"{grp[0] + 1}-{grp[-1] + 1}" if len(grp) > 1 else f"{grp[0] + 1}")
        return {"pages": len(idxs), "scan_pages": n_scan,
                "large": n_scan > LARGE_SCAN_PAGES,
                "est_min": max(1, round(n_scan * SCAN_SEC_PER_PAGE / 60)),
                "ranges": ranges}
    except Exception:
        return {"pages": 0, "scan_pages": 0, "large": False, "est_min": 0, "ranges": []}


_BRAND_CAPTION_RE = re.compile(
    r'\blogo|watermark|mã\s*QR|thương hiệu|hình chìm|chữ chìm|biểu tượng (?:trang|tác giả|thương)',
    re.IGNORECASE)

# Gửi kèm lớp chữ của PDF cho AI ĐỐI CHIẾU. Đo 17/12/2026 trên 14 trang thật: không kèm →
# gemini-3-flash đọc sai 1/f thành f/v, ω²x² thành ωx²; kèm → đúng cả, không chậm hơn.
_TEXT_LAYER_HINT = '''

=== CHỮ TRÍCH TỪ FILE PDF (để ĐỐI CHIẾU, không phải đề mới) ===
Phần chữ dưới đây máy trích từ chính trang này: từng CHỮ, từng CON SỐ là đúng, nhưng vị trí phân số, số mũ, chỉ số đã bị bẹp và thứ tự có thể xáo trộn. Nhìn ẢNH để biết bố cục và cấu trúc công thức; dùng phần chữ này để không đọc nhầm chữ, số, số mũ (ví dụ 1/f khác f/v, ω²x² khác ωx²). Không chép lại phần này, vẫn trả về đúng JSON đã yêu cầu.
<<<
%s
>>>'''


def _gemini_one_page(img_bytes: bytes, page_w: int, page_h: int, idx: int,
                     fig_dir: Path, model: str = VISION_AUTO,
                     niner_url: str = "", niner_key: str = "",
                     gemini_api_key: str = "", scan: bool = False,
                     prompt_extra: str = "", part: int = 0,
                     y_off: float = 0.0, y_span: float = 1.0,
                     dpi: int = 144, max_retries: int = 2,
                     page_text: str = "") -> str:
    """Xử lý 1 trang qua Vision (9Router hoặc Gemini trực tiếp) → markdown
    (đã cắt figures/bảng theo bbox). THUẦN (không fitz) → an toàn đa luồng.

    scan=True → dùng _SCAN_PROMPT (bản scan: đọc đủ, giữ số in trên trang, bảng
    thành Markdown) thay vì _GEMINI_PROMPT (trang digital phức tạp).
    prompt_extra → thêm vào đầu prompt (dùng khi chỉ gửi một nửa trang).
    part > 0 → ảnh là NỬA THỨ part của trang (đọc lại theo nửa): id hình cộng
      100·part để 2 nửa không ghi đè file của nhau; bbox quy đổi về % CẢ TRANG
      nhờ y_off/y_span (nửa ảnh phủ dải [y_off, y_off+y_span] của trang); json
      ghi riêng p{N}_gemini_boxes_h{part}.json.
    dpi → DPI thật của ảnh render (zoom 2 = 144, zoom 3 = 216) ghi vào PNG để
      Pandoc dựng đúng cỡ gốc. Kích thước cắt lấy từ ẢNH THẬT, không tin page_w/h.
    """
    import json as _json
    import re as _re
    import io as _io
    try:
        from PIL import Image as PILImage
        _pil_ok = True
    except ImportError:
        _pil_ok = False

    prompt = (prompt_extra or "") + (_SCAN_PROMPT if scan else _GEMINI_PROMPT)
    if page_text.strip() and not part:
        prompt += _TEXT_LAYER_HINT % page_text.strip()[:9000]
    raw = _vision_call(model, img_bytes, prompt,
                       niner_url=niner_url, niner_key=niner_key,
                       gemini_api_key=gemini_api_key, max_retries=max_retries)

    # Tách nội dung trang: chịu lời dặn chép lại, ```json, LaTeX một dấu \\, JSON hỏng.
    # Không tách được → MalformedReply (người gọi đọc lại bằng model khác) — KHÔNG BAO
    # GIỜ trả chữ thô: JSON / lời dặn từng lọt nguyên cục vào Word của Thầy.
    md_text, figures = page_payload(raw, prompt)
    # Hình AI tự khai là logo / watermark / mã QR của tác giả → bỏ hẳn (Thầy không cần)
    for fig in [f for f in figures if _BRAND_CAPTION_RE.search(str(f.get("caption") or ""))]:
        figures.remove(fig)
        md_text = md_text.replace(f"{{{{FIGURE_{fig.get('id')}}}}}", "")

    # Lưới an toàn: nếu raw parse "thành công" NGAY lần đầu mà chứa \text \frac...
    # thì công thức đã bị nuốt thành ký tự điều khiển (tab/formfeed/CR/backspace)
    # → khôi phục lại lệnh LaTeX. (\nu, \ne bỏ qua — newline+chữ quá dễ trùng text thật.)
    _CTRL2ESC = {'\t': 't', '\x0c': 'f', '\r': 'r', '\x08': 'b', '\n': 'n'}
    _CTRL_SUF = {'\t': ('ext', 'imes', 'anh', 'an', 'au', 'heta', 'riangle'),
                 '\x0c': ('rac', 'orall'),
                 '\r': ('ho', 'ightarrow', 'ight'),
                 '\x08': ('eta', 'ar', 'oxed', 'inom'),
                 '\n': ('abla', 'otin')}
    for _ctrl, _sufs in _CTRL_SUF.items():
        for _suf in _sufs:
            md_text = md_text.replace(_ctrl + _suf, '\\' + _CTRL2ESC[_ctrl] + _suf)

    if _pil_ok:
        try:
            with PILImage.open(_io.BytesIO(img_bytes)) as _im:
                page_w, page_h = _im.size
        except Exception:
            pass

    # Mọi hình Gemini khai (kể cả hình không cắt được) — bbox quy về % CẢ TRANG.
    # pdf_word_figures dùng: (1) chống trùng với hình xác định, (2) trang scan
    # cắt lại hình từ trang PDF ở DPI cao, (3) anchor_text/caption để neo hình.
    all_boxes = []
    for fig in figures:
        local_id = fig.get("id")
        gid = local_id
        if part:
            try:
                gid = 100 * part + int(local_id)
            except Exception:
                gid = f"{part}_{local_id}"
        bbox = _fig_bbox_pct(fig)
        entry = {"id": gid,
                 "bbox": ([bbox[0], y_off * 100 + bbox[1] * y_span,
                           bbox[2], y_off * 100 + bbox[3] * y_span]
                          if len(bbox) == 4 else []),
                 "placed": False,
                 "caption": (fig.get("caption") or "").strip(),
                 "anchor_text": (fig.get("anchor_text") or "").strip()}
        all_boxes.append(entry)
        try:
            if len(bbox) == 4 and _pil_ok:
                x1 = max(0, int(bbox[0] / 100 * page_w))
                y1 = max(0, int(bbox[1] / 100 * page_h))
                x2 = min(page_w, int(bbox[2] / 100 * page_w))
                y2 = min(page_h, int(bbox[3] / 100 * page_h))
                placeholder = f"{{{{FIGURE_{local_id}}}}}"
                if (x2 - x1) > 30 and (y2 - y1) > 30 and placeholder in md_text:
                    img = PILImage.open(_io.BytesIO(img_bytes))
                    crop = img.crop((x1, y1, x2, y2))
                    fig_name = f"p{idx+1}_fig{gid}.png"
                    # Ghi DPI thật vào PNG để Pandoc dựng đúng cỡ gốc (không ghi →
                    # Pandoc coi 96 DPI → hình to gấp 1,5–2,25 lần)
                    crop.save(fig_dir / fig_name, "PNG", dpi=(dpi, dpi))
                    caption = fig.get("caption", f"Hình {local_id}")
                    md_text = md_text.replace(
                        placeholder,
                        f"\n\n![{caption}](figures/{fig_name})\n\n")
                    entry["placed"] = True
        except Exception:
            pass
    try:
        suffix = f"_h{part}" if part else ""
        (fig_dir / f"p{idx+1}_gemini_boxes{suffix}.json").write_text(
            _json.dumps(all_boxes, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass

    # Placeholder còn sót (bbox lệch / quá nhỏ / thiếu PIL): KHÔNG xoá trắng như
    # trước — để lại chú thích để thầy biết chỗ đó vốn có hình, nhất là khi
    # Gemini đã khai cả một BẢNG SỐ LIỆU thành hình.
    _caps = {}
    for fig in (figures or []):
        try:
            _caps[int(fig.get("id", 0))] = (fig.get("caption") or "").strip()
        except Exception:
            continue

    def _leftover(m):
        cap = _caps.get(int(m.group(1)), "")
        return f"\n\n*[Hình: {cap}]*\n\n" if cap else "\n\n*[Hình trong trang gốc]*\n\n"

    md_text = _re.sub(r'\{\{FIGURE_(\d+)\}\}', _leftover, md_text)
    return md_text.strip()


def _png_halves(img_bytes: bytes, overlap: float = 0.15) -> list:
    """Chia ảnh trang thành nửa trên / nửa dưới CÓ CHỒNG LẤN (mặc định 15%).

    Dùng khi model đọc chưa xong trang đã hết hạn mức output: gửi lại từng nửa
    thì mỗi lần ít chữ hơn nên đọc trọn. Chồng lấn để câu nằm đúng chỗ cắt không
    bị mất ở cả hai nửa (cùng ý với _page_strips của core/importer.py, nhưng để
    riêng ở đây — import chéo sẽ kéo cả state của luồng nhập đề).
    """
    try:
        import io as _io
        from PIL import Image as PILImage
    except ImportError:
        return []
    try:
        with PILImage.open(_io.BytesIO(img_bytes)) as im:
            im.load()
            w, h = im.size
            cut_lo = int(h * (0.5 + overlap))
            cut_hi = int(h * (0.5 - overlap))
            out = []
            for box in ((0, 0, w, cut_lo), (0, cut_hi, w, h)):
                buf = _io.BytesIO()
                im.crop(box).save(buf, "PNG")
                out.append(buf.getvalue())
            return out
    except Exception:
        return []


_HALF_OVERLAP = 0.15
# Dải Y (tỉ lệ trang) mà mỗi nửa của _png_halves phủ — khớp cách cắt ở trên
_HALF_SPANS = ((0.0, 0.5 + _HALF_OVERLAP), (0.5 - _HALF_OVERLAP, 1.0))


def _read_page_halves(idx: int, img_bytes: bytes, page_w: int, fig_dir: Path,
                      is_scan: bool, model: str, niner_url: str = "",
                      niner_key: str = "", gemini_api_key: str = "",
                      dpi: int = 144, lost: list | None = None) -> str:
    """Trang bị cắt giữa đường → đọc lại theo 2 nửa chồng lấn rồi nối.
    Mỗi nửa ghi hình/json riêng (part=1,2) nên không ghi đè lẫn nhau.
    lost: nhận số thứ tự nửa không đọc được (nửa đó được thay bằng ẢNH GỐC — trước đây
    bị bỏ im lặng, Word thiếu nửa trang mà không ai biết)."""
    halves = _png_halves(img_bytes, overlap=_HALF_OVERLAP)
    if not halves:
        return ""
    parts = {}
    for k, (hb, (y0, y1)) in enumerate(zip(halves, _HALF_SPANS), 1):
        try:
            parts[k] = _gemini_one_page(
                hb, page_w, 0, idx, fig_dir, model=model,
                niner_url=niner_url, niner_key=niner_key,
                gemini_api_key=gemini_api_key, scan=is_scan,
                prompt_extra=_SCAN_STRIP_HINT, part=k,
                y_off=y0, y_span=y1 - y0, dpi=dpi)
            if page_defects(parts[k]):
                raise MalformedReply("nửa trang đọc hỏng")
        except Exception:
            parts.pop(k, None)
            continue
    if lost is not None and len(parts) == 1:
        k = 2 if 1 in parts else 1
        try:
            name = f"p{idx+1}_half{k}.png"
            (fig_dir / name).write_bytes(halves[k - 1])
            parts[k] = (f"> ⚠️ **[Trang {idx+1}]** AI không đọc được nửa "
                        f"{'trên' if k == 1 else 'dưới'} trang — ảnh gốc ở dưới.\n\n"
                        f"![Trang {idx+1}](figures/{name})")
            lost.append(k)
            return "\n\n".join(parts[i] for i in (1, 2)).strip()
        except Exception:
            parts.pop(k, None)
    top, bottom = parts.get(1, ""), parts.get(2, "")
    if top and bottom:
        bottom = _drop_dup_half_figures(bottom, fig_dir, idx)
        bottom = _drop_overlap_lines(top, bottom)
    return "\n\n".join(p for p in (top, bottom) if p).strip()


def _norm_line(s: str) -> str:
    """Chỉ giữ chữ + số, chữ thường — so khớp dòng giữa 2 lần đọc (OCR mỗi lần
    có thể khác dấu câu, khoảng trắng, định dạng **…**)."""
    import re as _re
    return _re.sub(r'[\W_]+', '', (s or '').lower())


def _drop_overlap_lines(top: str, bottom: str) -> str:
    """Hai nửa trang chồng lấn 30% chiều cao → các dòng trong dải chồng lấn được
    đọc Ở CẢ HAI nửa. Bỏ khỏi đầu nửa dưới những dòng đã có ở cuối nửa trên.

    Chỉ xét dòng "có nghĩa" (≥ 12 chữ/số) giống ≥ 85% → dòng phương án ngắn
    ("**A.** 2 cm") lặp thật giữa các câu không bao giờ bị xoá. Dòng ngắn chỉ bị
    xoá khi giống HỆT một dòng ở cuối nửa trên VÀ nằm liền kề dòng đã bị xoá
    (vd "- Kí hiệu: $\\vec{B}$." nằm giữa 2 dòng lặp)."""
    from difflib import SequenceMatcher
    a = top.split("\n")
    b = bottom.split("\n")
    a_tail = [_norm_line(s) for s in a[int(len(a) * 0.4):]]
    a_long = [x for x in a_tail if len(x) >= 12]
    a_set = set(x for x in a_tail if x)
    lim = min(len(b), max(4, int(len(b) * 0.6)))   # dải chồng lấn ≈ 46% đầu nửa dưới
    drop = set()
    a_heads = set(_norm_line(x) for x in a[int(len(a) * 0.4):] if x.lstrip().startswith("#"))
    for i in range(lim):
        n = _norm_line(b[i])
        # Tiêu đề lặp (hai lần đọc hay ghi khác cấp: "### 2. Cảm ứng từ" / "## 2. …")
        if n and b[i].lstrip().startswith("#") and n in a_heads:
            drop.add(i)
            continue
        if len(n) < 12:
            continue
        if n in a_set or any(SequenceMatcher(None, n, x, autojunk=False).ratio() >= 0.85
                             for x in a_long):
            drop.add(i)
    if not drop:
        return bottom
    grew = True
    while grew:                           # lan từ dòng lặp dài sang dòng ngắn liền kề
        grew = False
        for i in range(lim):
            if i in drop:
                continue
            n = _norm_line(b[i])
            if n and len(n) < 12 and n in a_set and ((i - 1) in drop or (i + 1) in drop):
                drop.add(i)
                grew = True
    return "\n".join(s for i, s in enumerate(b) if i not in drop).strip()


def _drop_dup_half_figures(bottom: str, fig_dir: Path, idx: int) -> str:
    """Một hình nằm trong dải chồng lấn được Gemini cắt ở CẢ HAI nửa → bỏ bản
    của nửa dưới (thẻ ảnh + mục json) khi bbox (đã quy về % cả trang) chồng ≥ 50%
    với một hình nửa trên."""
    import json as _json
    import re as _re
    try:
        j1 = _json.loads((fig_dir / f"p{idx+1}_gemini_boxes_h1.json").read_text(encoding="utf-8"))
        p2 = fig_dir / f"p{idx+1}_gemini_boxes_h2.json"
        j2 = _json.loads(p2.read_text(encoding="utf-8"))
    except Exception:
        return bottom

    def _ov(r, q):
        w = min(r[2], q[2]) - max(r[0], q[0])
        h = min(r[3], q[3]) - max(r[1], q[1])
        if w <= 0 or h <= 0:
            return 0.0
        ar = max(1e-6, (r[2] - r[0]) * (r[3] - r[1]))
        aq = max(1e-6, (q[2] - q[0]) * (q[3] - q[1]))
        return w * h / min(ar, aq)

    tops = [e["bbox"] for e in j1 if e.get("placed") and len(e.get("bbox") or []) == 4]
    keep = []
    for e in j2:
        bb = e.get("bbox") or []
        if e.get("placed") and len(bb) == 4 and any(_ov(bb, t) >= 0.5 for t in tops):
            bottom = _re.sub(r'(?m)^[ \t]*!\[[^\]]*\]\(figures/' +
                             _re.escape(f"p{idx+1}_fig{e['id']}.png") + r'\)[ \t]*$', '', bottom)
            continue
        keep.append(e)
    if len(keep) != len(j2):
        try:
            p2.write_text(_json.dumps(keep, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
    return bottom


def _use_gemini_boxes(fig_dir: Path, idx: int, keep: str) -> None:
    """Sau khi chọn kết quả của 1 trang, xoá json hình của lần đọc BỊ BỎ — json
    thừa sẽ làm bước gắn hình bỏ nhầm hình xác định. keep: full | halves | none."""
    names = {"full": [f"p{idx+1}_gemini_boxes.json"],
             "halves": [f"p{idx+1}_gemini_boxes_h1.json",
                        f"p{idx+1}_gemini_boxes_h2.json"]}
    for kind, files in names.items():
        if kind == keep:
            continue
        for f in files:
            try:
                (fig_dir / f).unlink()
            except Exception:
                pass


def _snap_figs(fig_dir: Path, idx: int) -> dict:
    """Chụp lại hình + json hình của 1 trang (lần đọc sau ghi đè cùng tên file)."""
    out = {}
    for f in fig_dir.glob(f"p{idx+1}_*"):
        if f.name.startswith(f"p{idx+1}_fig") or "_gemini_boxes" in f.name:
            try:
                out[f.name] = f.read_bytes()
            except Exception:
                pass
    return out


def _restore_figs(fig_dir: Path, idx: int, snap: dict) -> None:
    for name in _snap_figs(fig_dir, idx):
        if name not in snap:
            try:
                (fig_dir / name).unlink()
            except Exception:
                pass
    for name, data in snap.items():
        try:
            (fig_dir / name).write_bytes(data)
        except Exception:
            pass


_COVERAGE_MIN = 0.55      # AI đọc được < 55 % số từ của lớp chữ → nghi bỏ dở trang


def _read_page_checked(idx: int, img: tuple, fig_dir: Path, pdf_path: Path,
                       is_scan: bool, model: str, *args, **kwargs) -> dict:
    """_read_page_checked_impl + ghi nhật ký thời gian của trang (core/nhat_ky_p2w):
    mất bao lâu, đọc mấy lần, bằng model nào, vì sao phải đọc lại."""
    t0, log = time.time(), []
    r = None
    try:
        r = _read_page_checked_impl(idx, img, fig_dir, pdf_path, is_scan, model,
                                    *args, log=log, **kwargs)
        return r
    finally:
        r = r or {}
        nhat_ky.trang(idx + 1, time.time() - t0, "ai", scan=bool(is_scan), lan=log,
                      ket=("hong" if (not r or r.get("failed")) else
                           "ngo" if r.get("note") else "dat"),
                      ghi_chu=(r.get("note") or r.get("why") or ""))


def _read_page_checked_impl(idx: int, img: tuple, fig_dir: Path, pdf_path: Path,
                            is_scan: bool, model: str, niner_url: str = "",
                            niner_key: str = "", gemini_api_key: str = "",
                            page_text: str = "", truncated: list | None = None,
                            emit=None, odl=None, log: list | None = None) -> dict:
    """Đọc 1 trang và CHỈ nhận khi qua cổng chất lượng (core/page_gate.page_defects).

    Thang: model chính → model dự phòng 9Router → khóa Gemini trực tiếp → đọc theo nửa
    trang → ODL (chỉ trang có lớp chữ, và cũng phải qua cổng) → ảnh trang gốc.
    Trả {'md', 'cache': được lưu bộ nhớ đệm, 'failed': trang hỏng, 'note': lý do ngờ}.
    Trước 17/12/2026: AI trả lệch dạng → rơi thẳng xuống ODL, bản bẹp công thức được coi
    là thành công và còn bị LƯU vào bộ nhớ đệm (chuyển lại vẫn ra bản hỏng)."""
    from core.model_chain import is_auto, is_dead, router_off, vision_models
    b, w, h = img
    say = emit or (lambda *_: None)
    dpi = 216 if is_scan else 144
    kw = dict(niner_url=niner_url, niner_key=niner_key, gemini_api_key=gemini_api_key)
    text = "" if (is_scan or len(_BROKEN_FONT_RE.findall(page_text)) >= 3) else page_text

    def _halves(lost=None):
        return _read_page_halves(idx, b, w, fig_dir, is_scan, model, dpi=dpi, lost=lost, **kw)

    def _lan(ten, t_bd, kq):           # nhật ký: một lần đọc của trang này
        if log is not None:
            log.append({"model": str(ten), "s": round(time.time() - t_bd, 1),
                        "kq": str(kq)[:120]})

    tries = [model]
    if is_auto(model):
        tries += [m for m in vision_models(model)[1:] if not is_dead(m)]
    if gemini_api_key:
        tries += _direct_models(skip=model)

    best, why = None, ""          # best = (điểm, md, hình, lý do ngờ)
    for k, mdl in enumerate(tries):
        t_lan = time.time()
        if k:
            say("gemini", f"Trang {idx+1}: {why or 'kết quả chưa đạt'} — đọc lại bằng {mdl}…")
        try:
            md = _gemini_one_page(b, w, h, idx, fig_dir, model=mdl, scan=is_scan, dpi=dpi,
                                  max_retries=(4 if is_scan else 2) if k == 0 else 1,
                                  page_text=text, **kw)
            # API không báo nhưng trông như bị cắt → đọc lại theo nửa trang. Khóa trực tiếp thì
            # API có báo (VisionTruncated), chỉ còn xét dấu $ lẻ: trang kết thúc bằng công thức
            # từng bị đọc 3 lần dù không thiếu chữ nào
            if _looks_truncated(md) and (md.count("$") % 2 or not getattr(_nguon, "api_bao_cut", router_off())):
                say("gemini", f"Trang {idx+1} trông như bị cắt — đọc lại theo nửa trang…")
                better = _halves()
                if _meaningful_text_len(better) > _meaningful_text_len(md):
                    md = better
                    _use_gemini_boxes(fig_dir, idx, "halves")
                else:
                    _use_gemini_boxes(fig_dir, idx, "full")
        except VisionTruncated as e:
            say("gemini", f"Trang {idx+1} dày chữ, hết hạn mức — đọc lại theo nửa trang…")
            if truncated is not None:
                truncated.append(idx + 1)
            why = "hết hạn mức output"
            md = _halves()
            _use_gemini_boxes(fig_dir, idx, "halves")
            if _meaningful_text_len(md) < _meaningful_text_len(e.partial):
                try:                   # thà giữ phần đọc được còn hơn mất trắng
                    md = page_payload(e.partial)[0]
                except MalformedReply:
                    pass
                _use_gemini_boxes(fig_dir, idx, "none")
        except Exception as e:
            why = str(e)[:120]
            _lan(mdl, t_lan, why or type(e).__name__)
            continue
        if _meaningful_text_len(md) <= 40:
            why = why or "AI trả gần như trống"
            _lan(mdl, t_lan, why)
            continue
        bad, cov, gaps = page_defects(md), coverage(md, text), number_gaps(md, text)
        if gaps or cov < _COVERAGE_MIN:
            # chữ / số nằm trong HÌNH (trục đồ thị, F₁, bảng cắt thành ảnh) không tính là thiếu
            outside = _text_outside_figures(pdf_path, idx, fig_dir)
            if outside:
                gaps, cov = number_gaps(md, outside), max(cov, coverage(md, outside))
        if not bad and not gaps and cov >= _COVERAGE_MIN:
            _lan(mdl, t_lan, "đạt")
            return {"md": md, "cache": True, "failed": False, "note": ""}
        why = (bad[0] if bad else f"có thể thiếu chữ (đọc được {cov:.0%})"
               if cov < _COVERAGE_MIN else
               "; ".join(f"Câu {q} {t} so với PDF" for q, t in gaps[:4]))
        _lan(mdl, t_lan, why)
        score = (-len(bad), cov >= _COVERAGE_MIN, -len(gaps), cov)
        if best is None or score > best[0]:
            best = (score, md, _snap_figs(fig_dir, idx), why)
        if not best[0][0] and k >= 1:  # chỉ ngờ thiếu chữ / số: 2 model là đủ để so
            break

    if best is None:                   # mọi model đều hỏng/bị chặn → khoanh vùng theo nửa
        lost = []
        say("gemini", f"Trang {idx+1}: {why} — đọc theo nửa trang…")
        t_lan = time.time()
        md = _halves(lost)
        if _meaningful_text_len(md) > 40 and not page_defects(md):
            _use_gemini_boxes(fig_dir, idx, "halves")
            _lan("nửa trang", t_lan, "thiếu một nửa" if lost else "đạt")
            return {"md": md, "cache": not lost, "failed": bool(lost), "note": "",
                    "why": "đọc theo nửa trang, thiếu một nửa" if lost else ""}
        _lan("nửa trang", t_lan, "chưa đạt")
        if odl is not None and not is_scan:
            t_lan = time.time()
            try:
                md = odl()
                if _meaningful_text_len(md) > 40 and not _odl_defects(md, text):
                    _use_gemini_boxes(fig_dir, idx, "none")
                    _lan("ODL (lớp chữ)", t_lan, "đạt")
                    return {"md": md, "cache": False, "failed": False,
                            "note": "AI không đọc được, dùng lớp chữ của PDF"}
                why = why or "công thức bị bẹp"
            except Exception as e:
                why = why or str(e)[:120]
            _lan("ODL (lớp chữ)", t_lan, "chưa đạt")
        md = _page_failure_marker(idx, why or "không đọc được chữ", fig_dir, pdf_path)
        say("gemini", f"⚠️ Trang {idx+1} không đọc được — đã chèn ảnh trang gốc")
        return {"md": md, "cache": False, "failed": True, "note": "",
                "why": why or "không đọc được chữ"}

    _restore_figs(fig_dir, idx, best[2])
    return {"md": best[1], "cache": False, "failed": False, "note": best[3]}


def _page_texts(pdf_path: Path, idxs) -> dict:
    """Lớp chữ từng trang (để đối chiếu AI có bỏ sót không)."""
    try:
        import fitz
        with _FITZ_LOCK:
            d = fitz.open(str(pdf_path))
            try:
                return {i: nfc(d[i].get_text("text")) for i in idxs}
            finally:
                d.close()
    except Exception:
        return {}


def _text_outside_figures(pdf_path: Path, idx: int, fig_dir: Path | None = None) -> str:
    """Lớp chữ của trang, bỏ các dòng nằm trong vùng hình / bảng cắt thành ảnh (hình vẽ dò
    được + vùng AI vừa cắt — chữ ở đó nằm trong ẢNH, không phải bị bỏ sót)."""
    try:
        import fitz
        from core.figure_rules import figure_rects
        with _FITZ_LOCK:
            d = fitz.open(str(pdf_path))
            try:
                page = d[idx]
                rects = [fitz.Rect(r) + (-12, -12, 12, 12) for r in figure_rects(page)]
                W, H = page.rect.width, page.rect.height
                for jf in (sorted(Path(fig_dir).glob(f"p{idx+1}_gemini_boxes*.json")) if fig_dir else ()):
                    for it in json.loads(jf.read_text(encoding="utf-8")):
                        x0, y0, x1, y1 = it["bbox"]
                        if it.get("placed", True):
                            rects.append(fitz.Rect(x0*W/100, y0*H/100, x1*W/100, y1*H/100))
                rows = []
                for b in page.get_text('dict', flags=TEXT_ONLY).get("blocks", []):
                    for ln in b.get("lines", []):
                        r = fitz.Rect(ln["bbox"])
                        mid = fitz.Point((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)
                        if not any(mid in q for q in rects):
                            rows.append(nfc("".join(s.get("text", "") for s in ln["spans"])))
                return "\n".join(rows)
            finally:
                d.close()
    except Exception:
        return ""


_ODL_MIN_RUN = 3           # dải trang chữ ≤ 3 trang nằm giữa các trang AI → giao AI
_ODL_COVERAGE_MIN = 0.85   # ODL chép từ lớp chữ nên phải gần như đủ từ


def _odl_defects(md: str, text: str) -> list:
    """Lý do không nhận bản ODL: như page_defects, thêm đối chiếu từ với lớp chữ PDF (phông
    lạ làm ODL ra "ộ t s ợ i d â y", mất chữ — Thầy báo 17/12/2026)."""
    bad = page_defects(md)
    cov = coverage(md, text)
    if cov < _ODL_COVERAGE_MIN:
        bad.append(f"chữ bị xáo trộn / thiếu (khớp {cov:.0%} lớp chữ)")
    return bad


def _looks_truncated(md: str) -> bool:
    """Phỏng đoán markdown của 1 trang bị cắt giữa đường (model hết hạn mức mà
    API không báo). Chỉ dùng để QUYẾT ĐỊNH ĐỌC LẠI — đọc lại thừa thì chỉ tốn
    thêm thời gian, còn bỏ sót thì mất chữ."""
    import re as _re
    s = (md or "").strip()
    if not s:
        return False
    if s.count("$") % 2 == 1:            # công thức hở một dấu $ → cắt giữa công thức
        return True
    last = s.splitlines()[-1].strip()
    if not last:
        return False
    # Dòng cuối là một phương án / ý / tiêu đề hoàn chỉnh → coi như bình thường
    if _re.match(r'^(\*\*)?([A-Da-d][.)]|Câu|Bài|#|\||\*|-|\d+[.)])', last):
        return False
    if last[-1] in '.?!:)]"”…|':
        return False
    return len(last) > 40                # câu dài mà không có dấu kết thúc


def _convert_via_gemini(pdf_path: Path, work_dir: Path, api_key: str,
                        model: str = VISION_AUTO,
                        page_range: str | None = None,
                        niner_url: str = "", niner_key: str = "",
                        progress_cb=None) -> tuple:
    """
    Dùng Vision đọc PDF → Markdown+LaTeX, CHẠY SONG SONG các trang
    (ThreadPoolExecutor) + cắt hình/bảng theo bbox. Model mặc định Gemini 3 Flash
    qua 9Router (mạnh hơn 2.5); fallback Gemini API trực tiếp.
    Trả về (md_path, stats) — stats có failed_pages/truncated_pages/scan_pages.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    def _emit(stage, msg):
        if progress_cb:
            try:
                progress_cb(stage, msg)
            except Exception:
                pass

    try:
        import fitz
    except ImportError:
        raise RuntimeError("Cần PyMuPDF (fitz) để dùng Vision.")

    work_dir.mkdir(parents=True, exist_ok=True)
    fig_dir = work_dir / "figures"
    fig_dir.mkdir(exist_ok=True)

    doc = fitz.open(str(pdf_path))
    n = doc.page_count
    page_indices = _parse_page_range(page_range, n) if page_range else list(range(n))
    page_indices = _skip_blank_pages(doc, page_indices, _emit)
    detect = detect_text_layer(str(pdf_path), page_indices=page_indices)
    scan_set = set(detect.get("scan_pages") or ())
    doc.close()
    nhat_ky.moc("phan_loai")
    # Ảnh trang render THEO YÊU CẦU (_PageRenderer). Trang scan zoom 3 (216 DPI)
    # — đo thực tế +38% chữ đọc được so với zoom 2.
    render = _PageRenderer(pdf_path, scan_set)
    cache = _PageCache(pdf_path, model, fig_dir)

    results, done = {}, [0]
    failed_pages, truncated_pages = [], []

    texts = _page_texts(pdf_path, page_indices)
    notes = {}

    def _work(idx):
        cached = cache.get(idx)
        if cached is not None:
            done[0] += 1
            nhat_ky.trang(idx + 1, 0, "dem")
            _emit("gemini", f"Trang {idx+1}: dùng lại kết quả đã đọc lần trước")
            return idx, cached
        r = _read_page_checked(idx, render(idx), fig_dir, pdf_path, idx in scan_set, model,
                               niner_url=niner_url, niner_key=niner_key,
                               gemini_api_key=api_key, page_text=texts.get(idx, ""),
                               truncated=truncated_pages, emit=_emit)
        md = r["md"]
        if r["failed"]:
            failed_pages.append(idx + 1)
        if r["note"]:
            notes[idx + 1] = r["note"]
        if r["cache"]:
            cache.put(idx, md)
        done[0] += 1
        _emit("gemini", f"Vision đọc trang {done[0]}/{len(page_indices)}…")
        return idx, md

    # Sách scan lớn → 3 luồng (đỡ dính 429); đề ngắn giữ 4 luồng cho nhanh
    n_workers = 3 if len(scan_set) > 40 else 4
    try:
        with ThreadPoolExecutor(max_workers=n_workers) as ex:
            for fut in as_completed([ex.submit(_work, i) for i in page_indices]):
                idx, md = fut.result()
                results[idx] = md
    finally:
        render.close()

    pages_md = [f"<!-- p2w:page={i+1} -->\n{results.get(i, '')}" for i in page_indices]
    md_path = work_dir / (pdf_path.stem + ".md")
    md_path.write_text("\n\n---\n\n".join(pages_md), encoding="utf-8")
    stats = {
        "failed_pages": sorted(set(failed_pages)),
        "truncated_pages": sorted(set(truncated_pages)),
        "scan_pages": sorted(p + 1 for p in scan_set),
        "ocr_used": True,
        "page_notes": notes,
    }
    return md_path, stats


# ── PDF → Markdown SẠCH cho NotebookLM (OCR Gemini, không cắt hình) ──

_NOTEBOOKLM_PROMPT = (
    "Đây là MỘT TRANG tài liệu Vật lý THPT Việt Nam (có thể là bản scan/chụp).\n"
    "Hãy ĐỌC TOÀN BỘ nội dung trang và xuất ra MARKDOWN SẠCH để nạp vào NotebookLM.\n\n"
    "QUY TẮC:\n"
    "1. Đọc đúng thứ tự đọc. Nếu trang chia 2 cột: đọc HẾT cột TRÁI từ trên xuống rồi mới sang cột PHẢI. KHÔNG đọc ngang.\n"
    "2. Công thức Toán/Vật lý → LaTeX: dùng `$...$` cho công thức trong dòng, `$$...$$` cho công thức tách dòng. "
    "Phân số dùng `\\dfrac{a}{b}`; số mũ của 10 viết `$10^{6}$` (KHÔNG viết liền '106'); vectơ `$\\vec{F}$`.\n"
    "3. HÌNH VẼ / ĐỒ THỊ / SƠ ĐỒ MẠCH: KHÔNG chèn ảnh, KHÔNG để placeholder. Thay vào đó MÔ TẢ bằng chữ "
    "trong một blockquote, ví dụ:\n"
    "   > **[Hình: đồ thị li độ x theo thời gian t]** Đường hình sin, biên độ 4 cm, chu kỳ 0,2 s, xuất phát từ x = 0 đi lên.\n"
    "   Mô tả đủ chi tiết để người đọc hiểu được nội dung hình mà không cần nhìn ảnh (trục, đường, giá trị đặc biệt, chiều...).\n"
    "4. BẢNG SỐ LIỆU → viết thành BẢNG MARKDOWN chuẩn (`| cột | cột |` và dòng `|---|---|`).\n"
    "5. Tiêu đề lớn / tên phần → heading Markdown (`#`, `##`, `###`). Số câu giữ dạng '**Câu 1.**', đáp án A/B/C/D mỗi đáp án một dòng.\n"
    "6. Giữ NGUYÊN tiếng Việt có dấu, đúng chính tả. Tự sửa các lỗi OCR hiển nhiên (chữ dính, thiếu dấu).\n"
    "7. BỎ phần rác: số trang, header/footer lặp, watermark, dòng kẻ trang trí.\n"
    "8. CHỈ trả về nội dung Markdown của trang. KHÔNG bọc trong ```markdown, KHÔNG thêm lời dẫn/giải thích nào khác."
)


def _strip_md_fence(text: str) -> str:
    """Gỡ ```markdown ... ``` nếu Gemini lỡ bọc cả output."""
    import re as _re
    if not text:
        return ""
    t = text.strip()
    m = _re.match(r'^```(?:markdown|md)?\s*\n([\s\S]*?)\n?```$', t)
    return m.group(1).strip() if m else t


def convert_pdf_to_markdown(pdf_path: str, out_md: str | None = None,
                            page_range: str | None = None, progress_cb=None,
                            gemini_api_key: str = "", niner_url: str = "",
                            niner_key: str = "",
                            model: str = VISION_AUTO) -> dict:
    """
    OCR PDF (kể cả bản scan) bằng Gemini Vision → 1 file Markdown SẠCH cho NotebookLM.
    Mỗi trang 1 request Vision (song song), công thức $...$, hình mô tả bằng chữ,
    bảng → bảng Markdown. KHÔNG cắt ảnh, KHÔNG Pandoc.

    Trả về {md_path, md_name, seconds, pages, failed_pages}.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    def _emit(stage, msg):
        if progress_cb:
            try:
                progress_cb(stage, msg)
            except Exception:
                pass

    try:
        import fitz
    except ImportError:
        raise RuntimeError("Cần PyMuPDF (fitz) để OCR PDF.")

    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(str(pdf_path))

    out_path = Path(out_md) if out_md else (EXPORT_DIR / (_safe_stem(pdf_path.name) + ".md"))
    out_path.parent.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    doc = fitz.open(str(pdf_path))
    n = doc.page_count
    page_indices = _parse_page_range(page_range, n) if page_range else list(range(n))
    total = len(page_indices)
    _emit("ocr", f"Bắt đầu OCR {total} trang bằng Gemini Vision…")
    # Render PNG ở luồng chính (fitz KHÔNG an toàn đa luồng)
    png_map = {idx: _render_page_png(doc, idx) for idx in page_indices}
    doc.close()

    results, failed, done = {}, [], [0]

    def _work(idx):
        b, _w, _h = png_map[idx]
        try:
            # max_retries cao hơn cho file lớn — chịu 429 tốt hơn
            raw = _vision_call(model, b, _NOTEBOOKLM_PROMPT,
                               niner_url=niner_url, niner_key=niner_key,
                               gemini_api_key=gemini_api_key, max_retries=4)
            md = _strip_md_fence(raw)
            if not md:
                md = f"> [Trang {idx+1}: không đọc được nội dung — thử lại]"
                failed.append(idx + 1)
        except Exception as e:
            md = f"> [Trang {idx+1}: lỗi OCR ({str(e)[:80]}) — thử lại]"
            failed.append(idx + 1)
        done[0] += 1
        _emit("ocr", f"Đã OCR {done[0]}/{total} trang…")
        return idx, md

    # 3 luồng (êm rate limit hơn 4 cho file lớn)
    with ThreadPoolExecutor(max_workers=3) as ex:
        for fut in as_completed([ex.submit(_work, i) for i in page_indices]):
            idx, md = fut.result()
            results[idx] = md

    pages_md = [results.get(i, "") for i in page_indices]
    full = "\n\n".join(p for p in pages_md if p.strip())

    # Chuẩn hoá $...$ (không đụng _apply_bold_formatting — đó là định dạng đề thi)
    try:
        from core.latex_normalize import normalize_latex
        full = normalize_latex(full)
    except Exception:
        pass

    out_path.write_text(full, encoding="utf-8")
    seconds = round(time.time() - t0, 1)
    if failed:
        _emit("done", f"Xong sau {seconds}s — {len(failed)} trang lỗi: {failed}")
    else:
        _emit("done", f"Xong sau {seconds}s")
    return {
        "md_path": str(out_path),
        "md_name": out_path.name,
        "seconds": seconds,
        "pages": total,
        "failed_pages": failed,
    }


# Ký hiệu toán/lý báo hiệu trang nhiều công thức
_MATH_DENSITY_CHARS = ('√∫∑∂∇±×÷≥≤≠≈→⃗'
                       'αβγδεζηθλμνξπρστφχψωΓΔΘΛΞΠΣΦΨΩ'
                       '₀₁₂₃₄₅₆₇₈₉⁰¹²³⁴⁵⁶⁷⁸⁹^_')


_DRAW_THRESHOLD = 40     # số nét vẽ vector → sơ đồ/đồ thị (ODL không trích được)
_MATH_THRESHOLD = 8      # số ký hiệu toán/trang → công thức (ODL hay rớt "/" phân số)
_FRAC_THRESHOLD = 2      # số phân số (π/4, a/b, số/số) → ODL mất dấu "/" → Gemini


_BROKEN_FONT_RE = re.compile(
    r'[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ]'
    r'[ \t\u00a0]+(?:ng|nh|ch)(?![^\W\d_])', re.IGNORECASE)


_ANY_MATH_RE = re.compile(
    '[\ue000-\uf8ff\U0001D400-\U0001D7FFα-ωΓΔΘΛΣΦΨΩ√∫≥≤≠≈⃗→₀-₉⁰-⁹²³]'
    r'|\b(?:cos|sin|tan|cot)\b|(?<!\w)[A-Za-z][\w ]{0,6}=\s*[^\s=_.]|=\s*[.+−]')

_SCRIPT_SPAN_THRESHOLD = 2   # số chỉ số/số mũ (mảnh chữ nhỏ) trên trang → Gemini
_SCRIPT_TXT_RE = re.compile(r'^[0-9A-Za-z+\-−]{1,3}$')


def _count_script_spans(page) -> int:
    """Đếm mảnh chữ là CHỈ SỐ DƯỚI / SỐ MŨ: cỡ chữ ≤ 80 % cỡ lớn nhất của dòng, 1–3 ký
    tự chữ/số, đứng ngay sau một mảnh kết thúc bằng chữ/số/ngoặc đóng."""
    n = 0
    for b in page.get_text('dict').get('blocks', []):
        for ln in b.get('lines', []):
            spans = [s for s in ln.get('spans', []) if (s.get('text') or '').strip()]
            if len(spans) < 2:
                continue
            big = max(s['size'] for s in spans)
            for k in range(1, len(spans)):
                s = spans[k]
                t = s['text'].strip()
                prev = spans[k - 1]['text'].rstrip()
                if (s['size'] <= 0.8 * big and _SCRIPT_TXT_RE.match(t)
                        and prev and (prev[-1].isalnum() or prev[-1] in ')]')
                        and spans[k - 1]['size'] > s['size']):
                    n += 1
    return n


def _count_inline_formula_images(page, doc) -> int:
    """Đếm ảnh NHỎ nằm chen trong dòng chữ (công thức dán dạng ảnh): cao 9–60 pt, rộng
    14–300 pt, không phải ảnh trang trí lặp (logo, biểu tượng đầu trang), và có dòng
    chữ ≥ 8 ký tự cùng hàng (chồng lấn dọc với tâm ảnh)."""
    try:
        from core.pdf_word_figures import _decor_xrefs
        decor = _decor_xrefs(doc)
    except Exception:
        decor = set()
    H = page.rect.height
    cands = []
    for im in page.get_image_info(xrefs=True):
        if im.get('xref') in decor:
            continue
        x0, y0, x1, y1 = im['bbox']
        w, h = x1 - x0, y1 - y0
        if 9 <= h <= 60 and 14 <= w <= 300 and 0.06 * H < (y0 + y1) / 2 < 0.94 * H:
            cands.append((x0, y0, x1, y1))
    if not cands:
        return 0
    rows = []
    for b in page.get_text('dict').get('blocks', []):
        for ln in b.get('lines', []):
            t = nfc(''.join(s.get('text', '') for s in ln.get('spans', []))).strip()
            if len(t) >= 8:
                rows.append(ln['bbox'])
    n = 0
    for x0, y0, x1, y1 in cands:
        cy = (y0 + y1) / 2
        # cùng hàng với chữ VÀ chữ nằm bên trái hoặc bên phải ảnh (không phải hình
        # đứng riêng một khối có chú thích bên dưới)
        if any(r[1] - 2 <= cy <= r[3] + 2 and (r[2] <= x0 + 4 or r[0] >= x1 - 4)
               for r in rows):
            n += 1
    return n


def _classify_pages(pdf_path: Path, page_indices: list,
                    scan_set: set | None = None) -> set:
    """
    Trả về set các trang PHỨC TẠP (cần Gemini): là bản scan, có bảng, ảnh/sơ đồ
    đáng kể, nhiều đồ hoạ vector, hoặc mật độ công thức cao. Còn lại = trang chữ (ODL).

    scan_set: các trang đã được core/pdf_scan xác định là bản scan — luôn được
    THÊM vào kết quả. Việc nhận diện scan nằm hẳn ở đó (chống watermark), không
    còn làm bằng ngưỡng "ít chữ + có ảnh" ngay trong hàm này nữa.
    """
    try:
        import fitz
    except Exception:
        return set(scan_set or ())
    DRAW_THRESHOLD = _DRAW_THRESHOLD
    MATH_THRESHOLD = _MATH_THRESHOLD
    FRAC_THRESHOLD = _FRAC_THRESHOLD
    complex_set = set(scan_set or ())
    # Trang chỉ có một hình, không chữ nội dung: ODL không lấy được gì → Gemini (trang mà máy tự cắt được
    # hình thì _figure_only_pages đã tách ra trước, không tới đây)
    try:
        complex_set |= set(detect_text_layer(str(pdf_path), page_indices=page_indices).get("figure_pages") or ())
    except Exception:
        pass
    try:
        doc = fitz.open(str(pdf_path))
    except Exception:
        return complex_set
    for idx in page_indices:
        if idx in complex_set:      # đã là trang scan → khỏi xét tiếp
            continue
        try:
            page = doc[idx]
        except Exception:
            continue
        cx = False
        txt = page.get_text("text") or ""
        # 1. Bảng → ODL hay làm vỡ → Gemini
        try:
            from core import pdf_page_memo as _memo
            if _memo.tables(page):              # dò 1 lần / trang, bước gắn hình dùng lại
                cx = True
        except Exception:
            pass
        # 2. Nhiều đồ hoạ vector (sơ đồ mạch, đồ thị vẽ tay) → ODL không trích được
        if not cx:
            try:
                if len(page.get_drawings()) > DRAW_THRESHOLD:
                    cx = True
            except Exception:
                pass
        # 3. Mật độ công thức cao → Gemini. ĐẾM CẢ ký tự Toán in nghiêng Unicode
        #    (𝑥 𝜔 𝜑 𝜋 — block U+1D400+) vì nhiều PDF dùng block này cho công thức
        #    (fitz đọc Greek thường = 0 nhưng thực ra đầy 𝜔𝜑). + nhận diện hàm cos/sin.
        if not cx:
            import re as _rm
            n_mathit = sum(1 for c in txt if 0x1D400 <= ord(c) <= 0x1D7FF)
            n_sym = sum(txt.count(c) for c in _MATH_DENSITY_CHARS)
            has_func = bool(_rm.search(r'\b(cos|sin|tan|cot|log|ln|sqrt)\b', txt)) or '√' in txt
            if (n_sym + n_mathit) >= MATH_THRESHOLD or (has_func and n_mathit >= 2):
                cx = True
        # 4. Có phân số THẬT (π/4, 3/2, λ/2) → ODL hay mất dấu "/" → Gemini đọc lại.
        #    Chỉ bắt số/Hy-Lạp ở CẢ 2 vế → KHÔNG nhầm đơn vị "m/s", "km/h" (chữ/chữ).
        if not cx:
            import re as _re2
            n_frac = len(_re2.findall(r'[\dπλμαβγθωφ]\s*/\s*[\dπλμαβγθωφ]', txt))
            if n_frac >= FRAC_THRESHOLD:
                cx = True
        # 5. Ký hiệu khoa học 10^n bị làm phẳng (1,5.106, X.102, 3.10-6) → Gemini
        #    đọc lại số mũ từ ảnh (PDF text layer hay mất superscript)
        if not cx:
            import re as _re3
            if _re3.search(r'[.,xX×·]\s*10\s*-?\d', txt):
                cx = True
        # 6. Phông chữ hỏng: âm cuối tách rời dấu ("đẳ ng", "nhiẽ t", "Tư  (4)") — lớp chữ
        #    sai, ODL đọc theo đó ra "T ư (1) đ ẽ n (2)" → Gemini đọc từ ảnh. Kho 580 trang
        #    (11/2026) chỉ 2 trang T0206 có ≥ 3 chỗ như vậy → không đẩy oan trang thường.
        if not cx and len(_BROKEN_FONT_RE.findall(txt)) >= 3:
            cx = True
        # 7. Công thức là ẢNH NHỎ chen trong dòng chữ (MathType dán dạng ảnh): lớp chữ
        #    KHÔNG có công thức, ODL tự OCR ra "2 g 10m/ s", "1 2 t t" (26/11/2026 — đề
        #    "Rơi tự do": 6/7 trang đi nhầm đường ODL). → Gemini đọc từ ảnh trang.
        # 8. Chỉ số / số mũ là mảnh chữ NHỎ hơn dòng (m₁, t₂, s²): lớp chữ làm bẹp thành
        #    "m 1 < m 2" ngang hàng → Gemini.
        if not cx:
            try:
                if (_count_inline_formula_images(page, doc) >= 1
                        or _count_script_spans(page) >= _SCRIPT_SPAN_THRESHOLD):
                    cx = True
            except Exception:
                pass
        # 9. CÒN BẤT KỲ dấu hiệu công thức nào (chữ Hy Lạp, ký hiệu phông Symbol, "x=3cos(4t)",
        #    "T = …") → Gemini. ODL chỉ đọc trang THUẦN CHỮ: đề IPclass 96 trang có 24/36
        #    trang "chữ" thật ra có công thức → ra "2 $\pi$ T $\omega$ = ." (17/12/2026).
        if not cx and _ANY_MATH_RE.search(txt):
            cx = True
        if cx:
            complex_set.add(idx)
    doc.close()
    return complex_set


def _odl_text_only(pdf_path: Path, work_dir: Path, page_range: str,
                   progress_cb=None) -> str:
    """Chạy ODL chỉ lấy text (bỏ trích bảng/hình) cho dải trang đơn giản.
    Trả về markdown string. KHÔNG dùng fitz → an toàn gọi song song với Gemini."""
    import opendataloader_pdf
    work_dir.mkdir(parents=True, exist_ok=True)
    jdir = _find_java_dir()
    if jdir and jdir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = os.environ.get("PATH", "") + os.pathsep + jdir
        os.environ["JAVA_HOME"] = str(Path(jdir).parent)
    kw = dict(input_path=[str(pdf_path)], output_dir=str(work_dir),
              format="markdown", hybrid="docling-fast", hybrid_mode="auto",
              hybrid_fallback=True, quiet=True,
              include_header_footer=True)   # xem ghi chú ở _convert_via_odl
    if page_range:
        kw["pages"] = page_range
    _run_odl(kw)
    md = _strip_rule_lines(_merge_md_files(work_dir))
    md = _remove_page_images(md)        # chỉ PIL, an toàn
    try:
        _t = md.read_text(encoding="utf-8", errors="replace")
        _t2 = _drop_ocr_label_lines(_t, pdf_path, page_range)
        if _t2 != _t:
            md.write_text(_t2, encoding="utf-8")
    except Exception as e:
        print(f'[ODL] bỏ nhãn OCR lỗi: {e!r}', flush=True)
    md = _strip_answer_bullets(md)
    md = _apply_bold_formatting(md)
    txt = md.read_text(encoding="utf-8", errors="replace")
    # Với trang scan, thứ duy nhất ODL xuất ra là ảnh nguyên trang — mà
    # _remove_page_images vừa xoá nó. Trước đây hàm trả "" và caller coi như
    # thành công → trang mất trắng, không marker, không log, không báo UI.
    if _meaningful_text_len(txt) <= 50:
        raise PageLost(f"ODL không lấy được chữ nào ở trang {page_range or 'tất cả'}")
    return txt


def _skip_blank_pages(doc, page_indices: list, emit=None) -> list:
    """Bỏ TRANG TRẮNG (chỉ có logo chìm / dải chân trang của tác giả, không chữ nội
    dung): không gửi AI, không chèn ảnh nguyên trang. Trước đây trang như vậy đọc
    ra rỗng → bị coi là "không đọc được" → chèn nguyên trang logo vào Word."""
    try:
        from core.figure_rules import is_blank_page
    except Exception:
        return page_indices
    blank = []
    for i in page_indices:
        try:
            if is_blank_page(doc[i]):
                blank.append(i)
        except Exception:
            continue
    if blank and emit:
        emit("detect", "Bỏ qua trang trắng (chỉ có logo/chân trang): "
                       + ", ".join(str(i + 1) for i in blank))
    return [i for i in page_indices if i not in blank]


def _figure_only_pages(doc, detect: dict, page_indices: list, fig_dir: Path) -> set:
    """Trang chỉ có một hình nhỏ (không chữ nội dung): bước gắn hình tự cắt được nên không gửi AI. Trước đây AI
    trả về không có chữ → bị coi là trang hỏng, chèn ảnh nguyên trang và báo Thầy chuyển lại.
    Chỉ nhận trang mà bộ trích hình thật sự cắt ra hình — không thì để AI đọc như thường."""
    ra = set()
    for i in set(detect.get("figure_pages") or ()) & set(page_indices):
        try:
            from core.pdf_word_figures import collect_page_figures
            if collect_page_figures(doc[i], fig_dir, i + 1)[0]:
                ra.add(i)
        except Exception:
            continue
    return ra


def _page_failure_marker(idx: int, reason: str, fig_dir: Path,
                         pdf_path: Path, partial: str = "") -> str:
    """
    Lưới an toàn cuối cùng: trang không đọc được chữ thì NHÚNG ẢNH TRANG GỐC vào
    Word kèm cảnh báo, thay vì để trang trắng. Thầy vẫn đọc được nội dung và biết
    đích danh trang nào cần chuyển lại.
    """
    note = (f"\n\n> ⚠️ **[Trang {idx+1}]** Không đọc được chữ ({reason}). "
            f"Ảnh gốc của trang ở dưới — hãy chuyển lại riêng trang này.\n\n")
    try:
        import fitz
        name = f"p{idx+1}_fullpage.png"
        with _FITZ_LOCK:                    # gọi từ luồng làm việc
            doc = fitz.open(str(pdf_path))
            try:
                pix = doc[idx].get_pixmap(matrix=fitz.Matrix(3, 3))
                pix.set_dpi(216, 216)
                pix.save(str(fig_dir / name))
            finally:
                doc.close()
        note += f"![Trang {idx+1}](figures/{name})\n\n"
    except Exception:
        note += f"*(Không render được ảnh trang {idx+1}.)*\n\n"
    # Giữ phần chữ đã đọc được (nếu có) — thà ít còn hơn không
    if (partial or "").strip():
        note += partial.strip() + "\n"
    return note


def _convert_via_hybrid(pdf_path: Path, work_dir: Path,
                        gemini_api_key: str = "", page_range: str | None = None,
                        niner_url: str = "", niner_key: str = "",
                        gemini_model: str = VISION_AUTO,
                        progress_cb=None, odl_warm=None) -> tuple:
    """
    LAI theo trang: ODL cho trang chữ (gom cụm liên tiếp → ít lần gọi), Gemini
    Vision cho trang phức tạp (chạy SONG SONG 4 luồng). Ghép theo đúng thứ tự.
    Model Vision mặc định Gemini 3 Flash qua 9Router (mạnh hơn 2.5).

    odl_warm: _OdlWarmup đang bật máy chủ ODL ở luồng nền — chỉ chờ nó ở 3 chỗ thật sự
    gọi ODL (dải trang chữ, dự phòng ODL của trang AI, tài liệu không có trang phức tạp).
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import threading

    def _emit(s, m):
        if progress_cb:
            try:
                progress_cb(s, m)
            except Exception:
                pass

    try:
        import fitz
    except ImportError:
        raise RuntimeError("Cần PyMuPDF (fitz).")

    work_dir.mkdir(parents=True, exist_ok=True)
    fig_dir = work_dir / "figures"
    fig_dir.mkdir(exist_ok=True)

    doc = fitz.open(str(pdf_path))
    n = doc.page_count
    page_indices = _parse_page_range(page_range, n) if page_range else list(range(n))
    page_indices = _skip_blank_pages(doc, page_indices, _emit)

    # Nhận diện trang scan TRƯỚC (chống watermark) rồi mới phân loại phức tạp.
    # Trang scan BẮT BUỘC đi Gemini: ODL không có gì để lấy ở trang không có chữ.
    detect = detect_text_layer(str(pdf_path), page_indices=page_indices)
    scan_set = set(detect.get("scan_pages") or ())
    chi_hinh = _figure_only_pages(doc, detect, page_indices, fig_dir)
    co_chu = [i for i in page_indices if i not in chi_hinh]

    # Vision chạy được qua cả 9Router (_vision_call route theo prefix model) —
    # chỉ gate theo gemini_api_key sẽ tắt nhầm Vision khi thầy dùng 9Router-only.
    complex_set = (_classify_pages(pdf_path, co_chu, scan_set=scan_set)
                   if (gemini_api_key or niner_key) else set())
    if complex_set:
        # Mỗi dải ODL tốn ~28 s dù chỉ 1 trang (khởi động Java) và chạy nối đuôi; AI đọc song
        # song 8 trang → dải chữ ngắn xen giữa giao luôn cho AI (đo 17/12/2026)
        run = []
        for i in [*co_chu, None]:
            if i is not None and i not in complex_set:
                run.append(i)
                continue
            if len(run) <= _ODL_MIN_RUN:
                complex_set |= set(run)
            run = []
    n_cx = len(complex_set)
    n_sm = len(co_chu) - n_cx
    n_scan = len(scan_set)
    _emit("detect", f"Phân loại: {n_sm} trang chữ (ODL) · {n_cx} trang phức tạp (Gemini song song)"
                    + (f" — trong đó {n_scan} trang là bản scan" if n_scan else ""))
    nhat_ky.moc("phan_loai")

    # Không có trang phức tạp (hoặc không có key) → pure ODL nhanh như cũ
    if not complex_set:
        doc.close()
        if scan_set:
            # Có trang scan mà không có key nào → ODL sẽ trả trang trắng. Báo rõ
            # thay vì xuất ra file Word rỗng và nói "Hoàn tất".
            raise RuntimeError(
                f"PDF này có {len(scan_set)} trang là bản scan (ảnh chụp) nên cần AI "
                f"đọc chữ, nhưng chưa có API key. Vào Cài đặt nhập Gemini API key "
                f"hoặc bật 9Router rồi thử lại.")
        if odl_warm is not None:        # cả tài liệu đi ODL → chờ máy chủ bật xong (như cũ)
            odl_warm.wait(parallel=False)
        md = _convert_via_odl(pdf_path, work_dir, gemini_api_key=gemini_api_key,
                              page_range=page_range, niner_url=niner_url,
                              niner_key=niner_key, progress_cb=progress_cb)
        return md, {"failed_pages": [], "truncated_pages": [],
                    "scan_pages": [], "ocr_used": False}

    doc.close()
    # Ảnh trang phức tạp render THEO YÊU CẦU trong luồng làm việc (_PageRenderer,
    # có khoá PyMuPDF). Trang SCAN zoom 3 (216 DPI) thay vì zoom 2 (144 DPI): đo
    # thực tế trên đề scan của thầy cho +38% chữ đọc được, chi phí 0,2 s/trang.
    # Trang digital giữ zoom 2 → không đụng đường đang chạy tốt.
    render = _PageRenderer(pdf_path, scan_set)
    cache = _PageCache(pdf_path, gemini_model, fig_dir)

    # Gom segment liên tiếp cùng loại (giữ thứ tự)
    segments = []  # (kind, [idxs])
    for idx in page_indices:
        kind = "H" if idx in chi_hinh else "C" if idx in complex_set else "S"
        if segments and segments[-1][0] == kind:
            segments[-1][1].append(idx)
        else:
            segments.append((kind, [idx]))

    results = {}
    done = [0]
    odl_lock = threading.Lock()
    failed_pages = []       # trang không đọc được chữ (đã chèn ảnh trang gốc)
    truncated_pages = []    # trang phải đọc lại theo nửa vì hết hạn mức

    def _do_simple(start, idxs):
        pr = f"{idxs[0]+1}-{idxs[-1]+1}" if len(idxs) > 1 else f"{idxs[0]+1}"
        with odl_lock:   # 1 ODL server → tuần tự
            if odl_warm is not None:
                odl_warm.wait()        # máy chủ bật ở luồng nền — chỉ chờ khi sắp gọi ODL
            t_odl = time.time()
            try:
                md = _odl_text_only(pdf_path, work_dir / f"seg_{start}_odl", pr, progress_cb)
                # Ảnh ODL nằm trong seg_X_odl/<stem>_images/ nhưng md gộp ghi ở work_dir
                # → đường dẫn tương đối gãy, Pandoc lặng lẽ bỏ ảnh. Thêm tiền tố thư mục đoạn.
                import re as _re_seg
                md = _re_seg.sub(
                    r'\]\((<?)([^)<>]*_images[/\\][^)<>]*)(>?)\)',
                    lambda m: f"]({m.group(1)}seg_{start}_odl/{m.group(2)}{m.group(3)})",
                    md)
                bad = _odl_defects(md, "\n".join(texts.get(i, "") for i in idxs))
            except Exception as e:
                md, bad = "", [str(e)[:100] or "ODL lỗi"]
            for i in idxs:             # nhật ký: chia đều thời gian dải cho từng trang
                nhat_ky.trang(i + 1, (time.time() - t_odl) / len(idxs), "odl",
                              ket="hong" if bad else "dat", ghi_chu=(bad[0] if bad else ""))
        if bad:
            # Dải trang chữ mà ODL đọc ra công thức bẹp / lỗi → AI đọc lại từng trang
            _emit("odl", f"Trang {idxs[0]+1}-{idxs[-1]+1}: {bad[0]} — chuyển AI đọc lại…")
            # (mốc trang đầu do bước ghép cuối thêm)
            md = "\n\n".join((f"<!-- p2w:page={i+1} -->\n" if i != idxs[0] else "")
                             + _do_complex(i) for i in idxs)
        results[start] = md
        _emit("odl", f"ODL xong dải trang {idxs[0]+1}-{idxs[-1]+1}")

    texts = _page_texts(pdf_path, page_indices)
    notes = {}              # {số trang: lý do ngờ} — báo Thầy xem lại

    def _do_complex(idx, key=None):
        cached = cache.get(idx)
        if cached is not None:
            results[key if key is not None else idx] = cached
            done[0] += 1
            nhat_ky.trang(idx + 1, 0, "dem")
            _emit("gemini", f"Trang {idx+1}: dùng lại kết quả đã đọc lần trước "
                            f"({done[0]}/{n_cx})")
            return cached

        def _odl():
            with odl_lock:
                if odl_warm is not None:
                    odl_warm.wait()
                return _odl_text_only(pdf_path, work_dir / f"seg_{idx}_fb", str(idx + 1))

        r = _read_page_checked(idx, render(idx), fig_dir, pdf_path, idx in scan_set,
                               gemini_model, niner_url=niner_url, niner_key=niner_key,
                               gemini_api_key=gemini_api_key, page_text=texts.get(idx, ""),
                               truncated=truncated_pages, emit=_emit, odl=_odl)
        md = r["md"]
        if r["failed"]:
            failed_pages.append(idx + 1)
        if r["note"]:
            notes[idx + 1] = r["note"]
        if r["cache"]:
            cache.put(idx, md)
        results[idx] = md
        done[0] += 1
        _emit("gemini", f"Gemini xong {done[0]}/{n_cx} trang phức tạp…")
        return md

    # Mỗi trang phức tạp 1 task (song song); mỗi dải đơn giản 1 task
    tasks = []  # (kind, start_key, idxs)
    for kind, idxs in segments:
        if kind == "S":
            tasks.append(("S", idxs[0], idxs))
        else:
            for i in idxs:
                tasks.append((kind, i, [i]))

    n_workers = VISION_WORKERS_BIG_SCAN if len(scan_set) > 40 else VISION_WORKERS
    try:
        # ODL (Java, 1 server → vốn tuần tự) chạy ở luồng RIÊNG: trước đây dải trang
        # chữ chiếm chỗ của luồng AI trong lúc chờ khoá ODL → AI bớt 1 luồng (đo đề 23
        # trang: ODL giữ chỗ 16,6 s)
        with ThreadPoolExecutor(max_workers=n_workers) as ex, \
                ThreadPoolExecutor(max_workers=1) as ex_odl:
            futs = [ex_odl.submit(_do_simple, st, ix) if k == "S"
                    else ex.submit(_do_complex, st)
                    for (k, st, ix) in tasks if k != "H"]
            for f in as_completed(futs):
                f.result()
    finally:
        render.close()

    # Kiểm toán cuối: lưới an toàn độc lập với mọi nhánh ở trên. Đây là chỗ DUY
    # NHẤT phán quyết "trang này rỗng" nên không đường nào lọt được.
    for (k, st, ix) in tasks:
        if k != "C":
            continue
        if _meaningful_text_len(results.get(st, "")) <= 40 and (st + 1) not in failed_pages:
            results[st] = _page_failure_marker(st, "kết quả rỗng sau mọi bước thử",
                                               fig_dir, pdf_path, results.get(st, ""))
            failed_pages.append(st + 1)

    # Ghép theo thứ tự task (đã theo thứ tự tài liệu), kèm mốc trang để bước gắn
    # hình biết hình của trang nào phải nằm trong khoảng dòng nào (trang scan
    # không có lớp text nên không so khớp chuỗi được). Mốc bị xoá trước Pandoc.
    chunks = []
    for (k, st, ix) in tasks:
        body = results.get(st, "")
        chunks.append(f"<!-- p2w:page={ix[0]+1} -->\n{body}")
    md_all = "\n\n---\n\n".join(chunks)
    md_path = work_dir / (_safe_stem(pdf_path.name) + "_hybrid.md")
    md_path.write_text(md_all, encoding="utf-8")
    stats = {
        "failed_pages": sorted(set(failed_pages)),
        "truncated_pages": sorted(set(truncated_pages)),
        "scan_pages": sorted(p + 1 for p in scan_set),
        "ocr_used": bool(scan_set),
        "page_notes": notes,
    }
    return md_path, stats


def _attach_det_figures(pdf_path: Path, work_dir: Path, md_path: Path,
                        page_range: str | None, _emit,
                        scan_pages=None) -> Path:
    """Bước gắn hình XÁC ĐỊNH cho mọi method odl/hybrid/gemini (core.pdf_word_figures):
    ảnh nhúng + hình vector (cùng bộ pdf_figures của luồng nhập đề) → cắt từ trang →
    neo vào câu trong md. Gemini/ODL chỉ là nguồn bổ sung; bước này không bao giờ
    làm hỏng tài liệu (lỗi → giữ nguyên md)."""
    try:
        from core.pdf_word_figures import attach_figures
        _emit("img", "Đang trích hình vẽ, đồ thị (ảnh nhúng + vector) và gắn vào câu…")
        # scan_pages trong stats đánh số từ 1 → attach_figures dùng chỉ số từ 0
        scan0 = {int(p) - 1 for p in (scan_pages or ())}
        n = attach_figures(pdf_path, work_dir, md_path, page_range=page_range,
                           scan_pages=scan0)
        _emit("img", f"Đã gắn {n} hình vào tài liệu")
    except Exception as e:
        _emit("img", f"Bỏ qua trích hình: {str(e)[:80]}")
    return md_path


def _review_docx(docx_path: Path, md_path: Path, page_notes: dict | None = None) -> list:
    """Soát file Word VỪA DỰNG → danh sách câu tiếng Việt cho Thầy xem lại ([] = sạch).
    Không bao giờ raise. Kiểm cả việc Pandoc có làm đổi công thức nào không."""
    out = _STAGE_ERRORS.pop(str(md_path), [])
    out += [f"Trang {p}: {why}" for p, why in sorted((page_notes or {}).items())]
    try:
        from collections import Counter
        from core.page_gate import doc_problems, docx_texts, words_lost
        paras, cells = docx_texts(docx_path)
        for where, why, snippet in doc_problems(paras):
            out.append(f"{where}: {why} — “{snippet[:70]}”")
        for _w, why, snippet in doc_problems(cells):
            out.append(f"Trong bảng: {why} — “{snippet[:70]}”")
        span = re.compile(r'\$[^$\n]+\$')
        src = md_path.read_text(encoding="utf-8", errors="replace")
        src = re.sub(r'\\([!-/:-@\[-`{-~])', r'\1', src)     # bỏ lớp thoát của protect_math
        diff = Counter(span.findall(src)) - Counter(
            s for t in paras + cells for s in span.findall(t))
        if sum(diff.values()):
            out.append(f"{sum(diff.values())} công thức bị đổi khi dựng Word, ví dụ "
                       f"{next(iter(diff))[:60]}")
        gone = words_lost(src, paras + cells)
        if gone:
            out.append(f"{len(gone)} từ bị mất khi dựng Word: {', '.join(gone[:8])}")
    except Exception as e:
        print(f"[PDF→Word] Soát file lỗi: {e!r}", flush=True)
    return out


def _safe_stem(name: str) -> str:
    stem = Path(name).stem
    safe = "".join(c for c in stem if c.isalnum() or c in " _-").strip()
    return safe[:80] or "TaiLieu"


# ── API chính ─────────────────────────────────────────────────────

def convert_pdf_to_word(pdf_path: str, out_docx: str | None = None,
                        ocr_mode: str = "auto", page_range: str | None = None,
                        progress_cb=None, method: str = "auto", **kwargs) -> dict:
    """Chuyển 1 file PDF -> DOCX (xem _convert_pdf_to_word_impl) + ghi một dòng nhật ký
    thời gian vào data/p2w_thoi_gian.jsonl (core/nhat_ky_p2w; xem: python xem_thoi_gian.py)."""
    lan = nhat_ky.bat_dau(file=Path(out_docx).name if out_docx else Path(pdf_path).name,
                          trang=page_range or "")
    res, loi = None, ""
    try:
        res = _convert_pdf_to_word_impl(pdf_path, out_docx, ocr_mode, page_range,
                                        progress_cb, method, **kwargs)
        return res
    except BaseException as e:
        loi = (str(e) or type(e).__name__)[:200]
        raise
    finally:
        r = res or {}
        nhat_ky.ket_thuc(lan, cach=r.get("method") or method, loi=loi,
                         trang_hong=r.get("failed_pages") or None,
                         so_trang_scan=len(r.get("scan_pages") or []) or None)


def _convert_pdf_to_word_impl(pdf_path: str, out_docx: str | None = None,
                              ocr_mode: str = "auto", page_range: str | None = None,
                              progress_cb=None, method: str = "auto",
                              gemini_api_key: str = "",
                              niner_url: str = "", niner_key: str = "") -> dict:
    """
    Chuyển 1 file PDF -> DOCX.

    method: 'auto' | 'hybrid' | 'odl' | 'marker' | 'gemini'
      - 'hybrid': ODL cho trang chữ + Gemini Vision cho trang phức tạp (song song)
      - 'odl'   : OpenDataLoader hybrid (nhanh + chính xác, cần Java)
      - 'marker': Marker CPU (offline, chậm hơn)
      - 'gemini': Gemini Vision toàn bộ (cần API key + internet)
      - 'auto'  : hybrid nếu có Gemini key + ODL; ngược lại odl; ngược nữa marker
    ocr_mode: 'auto' | 'force' | 'off'  (chỉ áp dụng cho Marker)
    """
    def _emit(stage, msg):
        if progress_cb:
            try:
                progress_cb(stage, msg)
            except Exception:
                pass

    if not find_pandoc():
        raise RuntimeError("Chưa cài Pandoc.")

    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(str(pdf_path))

    out_path = Path(out_docx) if out_docx else (
        EXPORT_DIR / (_safe_stem(pdf_path.name) + ".docx"))
    work_dir = MARKER_OUT / _safe_stem(pdf_path.name)
    if work_dir.exists():
        shutil.rmtree(work_dir, ignore_errors=True)

    # PDF khoá quyền (owner password) → ODL/Java từ chối; gỡ trước khi chuyển.
    # Đặt SAU khi tính work_dir/out_path để tên thư mục/file giữ theo tên gốc.
    pdf_path = _strip_pdf_encryption(pdf_path, progress_cb=_emit)
    nhat_ky.moc("go_ma_hoa")

    # Quyết định method
    if method == "auto":
        if odl_available() and gemini_api_key:
            method = "hybrid"
        elif odl_available():
            method = "odl"
        else:
            method = "marker"

    t0 = time.time()
    # Mặc định cho các nhánh không đi qua Vision (odl/marker)
    stats = {"failed_pages": [], "truncated_pages": [], "scan_pages": [],
             "ocr_used": False}

    if method == "hybrid":
        if not odl_available() or not java_available():
            _emit("detect", "Thiếu ODL/Java — chuyển sang Gemini Vision toàn bộ…")
            md, stats = _convert_via_gemini(pdf_path, work_dir, gemini_api_key,
                                            page_range=page_range, niner_url=niner_url,
                                            niner_key=niner_key, progress_cb=progress_cb)
            method = "gemini"
        else:
            _emit("detect", "Chế độ lai: ODL (trang chữ) + Gemini Vision (trang phức tạp)…")
            # Máy chủ ODL bật ở LUỒNG NỀN (ấm dần trong lúc phân loại + AI đọc); chỉ chờ
            # ở chỗ thật sự gọi ODL — đề không có trang nào đi ODL không phải chờ nó
            # (trước: chờ 45–78 s lúc máy chủ nguội). Không bật được vẫn tiếp tục —
            # opendataloader_pdf.convert có hybrid_fallback=True
            md, stats = _convert_via_hybrid(pdf_path, work_dir,
                                            gemini_api_key=gemini_api_key,
                                            page_range=page_range,
                                            niner_url=niner_url, niner_key=niner_key,
                                            progress_cb=progress_cb,
                                            odl_warm=_OdlWarmup(emit=_emit))
        nhat_ky.moc("doc_trang")
        detect = detect_text_layer(str(pdf_path))
        ocr_used = bool(stats.get("ocr_used"))
        md = _attach_det_figures(pdf_path, work_dir, md, page_range, _emit,
                                 scan_pages=stats.get("scan_pages"))
        nhat_ky.moc("gan_hinh")

    elif method == "odl":
        if not odl_available():
            raise RuntimeError(
                "OpenDataLoader chưa cài. Chạy: pip install opendataloader-pdf[hybrid]")
        if not java_available():
            raise RuntimeError(
                "Cần Java 11+. Tải tại: https://adoptium.net")
        _emit("detect", "Dùng OpenDataLoader hybrid (nhanh + chính xác)…")
        if not _ensure_odl_server(progress_cb=progress_cb):
            _emit("odl", "ODL server không khởi động được — tiếp tục với fallback (chậm hơn)")
        nhat_ky.moc("khoi_dong_odl")
        md = _convert_via_odl(pdf_path, work_dir,
                              gemini_api_key=gemini_api_key,
                              page_range=page_range,
                              niner_url=niner_url, niner_key=niner_key,
                              progress_cb=progress_cb)
        detect = detect_text_layer(str(pdf_path))
        ocr_used = False

        # Kiểm tra ODL có trích xuất text không — nếu chỉ ra ảnh (scan PDF)
        # thì tự fallback sang Gemini Vision để OCR + phát hiện hình
        if not _has_meaningful_text(md):
            if gemini_api_key:
                _emit("detect",
                      "PDF không có lớp text (bản scan) — tự động dùng Gemini Vision để đọc và phát hiện hình…")
                work_dir2 = MARKER_OUT / (_safe_stem(pdf_path.name) + "_gemini")
                if work_dir2.exists():
                    shutil.rmtree(work_dir2, ignore_errors=True)
                md, stats = _convert_via_gemini(pdf_path, work_dir2, gemini_api_key,
                                                page_range=page_range, niner_url=niner_url,
                                                niner_key=niner_key, progress_cb=progress_cb)
                work_dir = work_dir2
                method = "gemini"
                ocr_used = bool(stats.get("ocr_used"))
            elif marker_available():
                _emit("detect",
                      "PDF không có lớp text (bản scan) — tự động dùng Marker OCR…")
                work_dir2 = MARKER_OUT / (_safe_stem(pdf_path.name) + "_marker")
                if work_dir2.exists():
                    shutil.rmtree(work_dir2, ignore_errors=True)
                md = None
                try:
                    if ensure_sidecar(progress_cb=progress_cb):
                        md = _convert_via_sidecar(pdf_path, work_dir2, disable_ocr=False)
                except Exception:
                    md = None
                if md is None:
                    md = _run_marker(pdf_path, work_dir2, disable_ocr=False, page_range=page_range)
                work_dir = work_dir2
                method = "marker"
                ocr_used = True
            else:
                raise RuntimeError(
                    "PDF là bản scan nhưng không có Gemini API key và Marker chưa cài.\n"
                    "Vui lòng nhập Gemini API key trong Cài đặt để tự động OCR."
                )
        else:
            # PDF digital có text → trích hình xác định (ảnh nhúng + vector) và neo vào câu.
            # (Thay _extract_digital_pdf_images cũ: chỉ ảnh nhúng, đặt theo Y ước lượng,
            # trùng với ảnh ODL tự xuất, không có hình vector.)
            md = _attach_det_figures(pdf_path, work_dir, md, page_range, _emit,
                                 scan_pages=stats.get("scan_pages"))

    elif method == "gemini":
        if not gemini_api_key:
            raise RuntimeError("Cần nhập Gemini API key trong Cài đặt.")
        _emit("detect", "Dùng Gemini Vision để nhận diện nội dung và hình vẽ…")
        md, stats = _convert_via_gemini(pdf_path, work_dir, gemini_api_key,
                                        page_range=page_range, niner_url=niner_url,
                                        niner_key=niner_key, progress_cb=progress_cb)
        nhat_ky.moc("doc_trang")
        detect = detect_text_layer(str(pdf_path))
        ocr_used = bool(stats.get("ocr_used"))
        md = _attach_det_figures(pdf_path, work_dir, md, page_range, _emit,
                                 scan_pages=stats.get("scan_pages"))
        nhat_ky.moc("gan_hinh")

    else:  # marker
        if not marker_available():
            raise RuntimeError("Chưa cài Marker (venv_marker).")
        detect = detect_text_layer(str(pdf_path))
        if ocr_mode == "off":
            disable_ocr = True
        elif ocr_mode == "force":
            disable_ocr = False
        else:
            # Có BẤT KỲ trang scan nào thì vẫn phải OCR — PDF scan có watermark
            # ở lớp text từng bị is_digital=True và tắt OCR, mất sạch nội dung.
            disable_ocr = (bool(detect.get("is_digital"))
                           and not detect.get("scan_pages"))
        mode_label = "bỏ OCR" if disable_ocr else "bật OCR (file scan)"
        _emit("detect", f"Nhận diện: {detect.get('pages_with_text')}/"
              f"{detect.get('pages')} trang có text → {mode_label}")
        scan_note = "" if disable_ocr else " — file scan nên sẽ lâu hơn"
        md = None
        if page_range is None:
            try:
                if ensure_sidecar(progress_cb=progress_cb):
                    _emit("marker", "Đang nhận diện nội dung (Marker)…" + scan_note)
                    md = _convert_via_sidecar(pdf_path, work_dir, disable_ocr)
            except Exception as e:
                _emit("marker", f"Sidecar lỗi ({e}), chuyển sang chế độ dự phòng…")
                md = None
        if md is None:
            _emit("marker", "Đang nhận diện nội dung (Marker)…" + scan_note)
            md = _run_marker(pdf_path, work_dir, disable_ocr, page_range)
        ocr_used = (not disable_ocr)

    # Sau Gemini Vision: áp dụng post-processing (Marker/ODL đã có, Gemini chưa)
    if method == "gemini":
        _emit("fmt", "Chuẩn hoá định dạng câu hỏi và đáp án…")
        md = _strip_answer_bullets(md)
        md = _apply_bold_formatting(md)

    nhat_ky.moc("doc_trang")           # các đường không qua 2 mốc ở trên (ODL thuần, Marker)
    _emit("pandoc", "Đang dựng file Word, giữ công thức và hình vẽ…")
    docx = _run_pandoc(md, out_path)
    nhat_ky.moc("dung_word")
    review = _review_docx(docx, md, stats.get("page_notes"))
    nhat_ky.moc("soat")

    seconds = round(time.time() - t0, 1)
    fp = stats.get("failed_pages") or []
    if fp:
        _emit("done", f"Hoàn tất sau {seconds}s — {len(fp)} trang không đọc được: {fp}")
    else:
        _emit("done", f"Hoàn tất sau {seconds}s")
    return {
        "docx_path": str(docx),
        "docx_name": docx.name,
        "seconds": seconds,
        "ocr_used": ocr_used,
        "method": method,
        "detect": detect,
        "failed_pages": fp,
        "truncated_pages": stats.get("truncated_pages") or [],
        "scan_pages": stats.get("scan_pages") or [],
        "review": review,
    }
