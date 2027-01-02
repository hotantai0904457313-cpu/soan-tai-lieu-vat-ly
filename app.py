"""
Ứng dụng Soạn Tài Liệu Vật Lý THPT
Flask backend — http://localhost:5000
"""
import os, sys, json, re, shutil, uuid, socket, time
if sys.stdout: sys.stdout.reconfigure(encoding='utf-8')
if sys.stderr: sys.stderr.reconfigure(encoding='utf-8')
from urllib.parse import quote
from flask import Flask, request, jsonify, render_template, send_file, send_from_directory, Response, stream_with_context
from flask_cors import CORS

# Đảm bảo import đúng path
sys.path.insert(0, os.path.dirname(__file__))
import config
from config import UPLOAD_DIR, EXPORT_DIR, ALLOWED_EXTENSIONS, IMAGE_EXTENSIONS
from core.db import init_db, save_document, get_document, list_documents, delete_document
from core.db import get_settings, update_settings, save_ai_history, get_ai_history, delete_ai_history
from core.document_model import Document
from core.latex_normalize import ten_khong_latex
from core import claude_read, clip_api, gemini_keys, model_chain, tien_do

app = Flask(__name__)
app.register_blueprint(clip_api.bp)
CORS(app, expose_headers=['X-Saved-Dirs', 'X-Saved-Name', 'X-Azota-Notes', 'X-Azota-Pics'])
app.config['MAX_CONTENT_LENGTH'] = config.MAX_CONTENT_LENGTH


@app.errorhandler(413)
def _too_large(e):
    """Trả JSON (không phải HTML) khi file vượt giới hạn — để frontend hiện thông báo rõ ràng."""
    limit_mb = config.MAX_CONTENT_LENGTH // (1024 * 1024)
    return jsonify({'error': f'File quá lớn (vượt {limit_mb} MB). '
                             f'Hãy tách PDF thành nhiều phần nhỏ hơn rồi thử lại.'}), 413


# Khởi tạo DB khi start
init_db()
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)


def _cleanup_old_files():
    """Dọn file tích tụ (chạy nền 1 lần lúc khởi động, tránh đầy đĩa lâu dài):
    - data/exports/: file cũ hơn 7 ngày (bản chính đã copy sang Downloads/OneDrive)
    - data/uploads/p2w/<job>/: thư mục job PDF→Word cũ hơn 7 ngày
    - file tạm ở gốc data/uploads/: cũ hơn 2 ngày
    - uploads/images/: ảnh cũ hơn 7 ngày mà không tài liệu đã lưu nào dùng (core/don_rac.py)
    - data/marker_out/: thư mục làm việc PDF→Word cũ hơn 7 ngày (trừ _page_cache)
    KHÔNG đụng uploads/originals/ — kho đề cho bộ test (chay_kiem_tra.py)."""
    cutoff7 = time.time() - 7 * 86400
    cutoff2 = time.time() - 2 * 86400
    try:
        for name in os.listdir(EXPORT_DIR):
            p = os.path.join(EXPORT_DIR, name)
            if os.path.isfile(p) and os.path.getmtime(p) < cutoff7:
                try:
                    os.remove(p)
                except OSError:
                    pass
        p2w_root = os.path.join(UPLOAD_DIR, 'p2w')
        if os.path.isdir(p2w_root):
            for name in os.listdir(p2w_root):
                d = os.path.join(p2w_root, name)
                if os.path.isdir(d) and os.path.getmtime(d) < cutoff7:
                    shutil.rmtree(d, ignore_errors=True)
        for name in os.listdir(UPLOAD_DIR):
            p = os.path.join(UPLOAD_DIR, name)
            if os.path.isfile(p) and os.path.getmtime(p) < cutoff2:
                try:
                    os.remove(p)
                except OSError:
                    pass
    except Exception as e:
        print(f'[Cleanup] {e}', flush=True)
    # Ảnh tạm + thư mục làm việc PDF→Word (trước 16/10/2026 không dọn → 4,4 GB ảnh tích tụ)
    try:
        from core import don_rac
        rac = don_rac.anh_khong_dung(os.path.join(UPLOAD_DIR, 'images'), config.DB_PATH) \
            + don_rac.marker_out_cu(os.path.join(config.DATA_DIR, 'marker_out'))
        n, freed, _ = don_rac.xoa(rac)
        if n:
            print(f'[Cleanup] Đã xoá {n} mục rác ({freed / 1048576:.0f} MB)', flush=True)
    except Exception as e:
        print(f'[Cleanup] ảnh tạm: {e}', flush=True)
    # Bộ nhớ đệm kết quả Vision từng trang (PDF→Word) không dùng quá 7 ngày
    try:
        from core.pdf_to_word import cleanup_page_cache
        cleanup_page_cache()
    except Exception as e:
        print(f'[Cleanup] page cache: {e}', flush=True)


import threading as _cleanup_threading
_cleanup_threading.Thread(target=_cleanup_old_files, daemon=True).start()


# ── Tiện ích ──────────────────────────────────────────────────────

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

_net_cache = {'ok': False, 'ts': 0.0}

def check_internet():
    """Kiểm tra mạng — cache 30s (api_import gọi nhiều lần liên tiếp).
    KHÔNG dùng socket.setdefaulttimeout: nó đổi timeout mặc định của MỌI
    socket trong tiến trình (từng cắt ngang OCR file lớn ở 3s)."""
    import time as _time
    now = _time.time()
    if now - _net_cache['ts'] < 30:
        return _net_cache['ok']
    # Thử 2 đích khác nhau: một lần chớp nháy mạng (hoặc 8.8.8.8 bị chặn tạm)
    # từng làm nút Giải toàn đề báo "không có internet" suốt 30s dù mạng vẫn tốt
    ok = False
    # Cổng 443 trước: có nhà mạng chặn cổng 53, mạng vẫn tốt mà app báo ngoại tuyến (30/12/2026)
    for dich in (('1.1.1.1', 443), ('8.8.8.8', 443), ('8.8.8.8', 53)):
        try:
            with socket.create_connection(dich, timeout=3):
                ok = True
                break
        except Exception:
            continue
    _net_cache['ok'] = ok
    # Chỉ cache lâu khi CÓ mạng; lúc mất mạng cache ngắn (5s) để vừa có lại
    # là dùng được ngay, thầy không phải chờ
    _net_cache['ts'] = now if ok else now - 25
    return ok

def copy_to_destinations(filepath: str, settings: dict) -> list:
    """Copy file xuất sang Downloads, OneDrive và Google Drive nếu được cài đặt.
    Trả về list thư mục đã copy thành công."""
    filename = os.path.basename(filepath)
    saved_to = []
    for _key, d in _save_dirs(settings):
        try:
            shutil.copy2(filepath, os.path.join(d, filename))
            saved_to.append(d)
        except Exception:
            pass
    return saved_to


def _save_dirs(settings: dict) -> list:
    """[(khoá cài đặt, thư mục)] đang dùng được: thư mục lưu (trống → Downloads), OneDrive, Google Drive."""
    out = []
    for key in ('save_dir', 'onedrive_dir', 'gdrive_dir'):
        d = settings.get(key, '')
        if not d and key == 'save_dir':
            d = os.path.join(os.path.expanduser('~'), 'Downloads')
        if d and os.path.isdir(d):
            out.append((key, d))
    return out


def _copy_new(filepath: str, folder: str) -> str:
    """Chép vào thư mục, KHÔNG đè file có sẵn: trùng tên → "Tên (1).docx". → tên đã lưu ('' = không được)."""
    base, ext = os.path.splitext(os.path.basename(filepath))
    for n in range(1000):
        name = f'{base} ({n}){ext}' if n else base + ext
        dst = os.path.join(folder, name)
        try:
            with open(filepath, 'rb') as src, open(dst, 'xb') as f:   # 'x': đã có file thì báo lỗi
                try:
                    shutil.copyfileobj(src, f)
                except OSError:
                    f.close()
                    os.remove(dst)              # đĩa đầy giữa chừng → không để lại file cụt
                    return ''
            return name
        except FileExistsError:
            continue
        except OSError:
            return ''
    return ''


def _ten_ngan(ten, dai=50, thay='TaiLieu') -> str:
    """Tên tài liệu → tên file, bỏ kí tự lạ, cắt còn 50 chữ mà vẫn giữ đuôi "Đề 2": cắt mất đuôi thì đề mới trùng tên với đề gốc."""
    s = ''.join(c for c in ten_khong_latex(ten) if c.isalnum() or c in ' _-').strip()
    m = re.search(r'\s*Đề\s*\d+$', s) if len(s) > dai else None
    duoi = m.group(0) if m else ''
    return (s[:dai - len(duoi)].strip() + duoi).strip() or thay


def send_export(out_path: str, settings: dict, mimetype: str):
    """Trả file cho nút Xuất PDF / Word / Azota / Bảng đáp án — mỗi lần xuất ra ĐÚNG MỘT file.

    App tự chép vào thư mục lưu và báo tên qua X-Saved-Name; giao diện thấy header này thì KHÔNG để
    trình duyệt tải nữa (trước 25/12/2026 cả hai cùng chạy → hai bản trong Downloads). Chép không được
    → không có header, trình duyệt tải như thường. Header chỉ nhận latin-1 nên tên có dấu phải mã hoá."""
    dirs, name = [], ''
    for key, d in _save_dirs(settings):
        got = _copy_new(out_path, d)
        if got:
            dirs.append(d)
            if key == 'save_dir':
                name = got
    resp = send_file(out_path, as_attachment=True, download_name=os.path.basename(out_path), mimetype=mimetype)
    resp.headers['X-Saved-Dirs'] = quote('|'.join(dirs))
    if name:
        resp.headers['X-Saved-Name'] = quote(name)
    return resp


# ── Trang chính ───────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


# ── Import file ───────────────────────────────────────────────────

def _nhap_doc_san(duong_pdf, page_range=''):
    """PDF mang bản đọc sẵn (tai_lieu/doc_san.py) → (Document, [lời nhắc], ''). Không dùng được → (None, [], lý do để báo Thầy;
    '' nếu chỉ là PDF thường)."""
    try:
        from tai_lieu import doc_san
        ban, ly_do = doc_san.doc(duong_pdf)
        if ban is None:
            return None, [], f'Không dùng được nội dung đọc sẵn ({ly_do}), đã đọc bằng AI.' if ly_do else ''
        trang = None
        if page_range:
            from core.importer import _parse_pages_1indexed
            trang = [int(x) for x in _parse_pages_1indexed(page_range, len(ban['trang']))]
        doc, nhac = doc_san.dung_tai_lieu_app(duong_pdf, ban, trang)
        if not any(s.questions for s in doc.sections):
            return None, [], ''
        return doc, nhac, ''
    except Exception as e:
        print(f'[Bản đọc sẵn] {e.__class__.__name__}: {e}', flush=True)
        return None, [], ''


def _dai_trang_cua(duong_pdf, page_range):
    import fitz
    from core.importer import dai_trang
    try:
        with fitz.open(duong_pdf) as d:
            tong = len(d)
    except Exception as e:
        raise ValueError('Không mở được tệp này, có thể tệp hỏng hoặc có mật khẩu') from e
    return dai_trang(page_range, tong)


def _word_thanh_pdf(duong, ext, ma_td):
    """Chỉ nhập vài trang của file Word: trang là của bản in, nên phải nhờ Word xuất PDF rồi mới cắt được."""
    if ext != 'docx':
        raise ValueError('Tệp .doc đời cũ chưa chọn trang được. Thầy lưu thành .docx hoặc PDF rồi nhập lại')
    from tai_lieu.xuat_pdf import xuat_pdf
    tien_do.dat(ma_td, 'Đang đổi tệp Word sang PDF để lấy đúng trang...')
    ra = os.path.join(UPLOAD_DIR, f'{uuid.uuid4().hex}.pdf')
    try:
        kq = xuat_pdf(duong, ra)
    except Exception as e:                                  # tệp hỏng, không phải Word thật
        kq = {'ok': False, 'loi': f'Không mở được tệp ({e.__class__.__name__}).'}
    if not kq['ok']:
        raise ValueError('Chưa đổi được tệp Word sang PDF để chọn trang. ' + kq['loi'] + ' Thầy lưu tệp thành PDF rồi nhập lại')
    os.remove(duong)
    return ra


@app.route('/api/import/so-trang', methods=['POST'])
def api_import_so_trang():
    """PDF vừa chọn có mấy trang (hộp chọn trang hỏi trước khi nhập)."""
    import fitz
    f = request.files.get('file')
    if not f:
        return jsonify({'error': 'Không có file'}), 400
    try:
        with fitz.open(stream=f.read(), filetype='pdf') as d:
            return jsonify({'so_trang': len(d)})
    except Exception:
        return jsonify({'error': 'Không mở được tệp PDF này, có thể tệp hỏng'}), 400


@app.route('/api/import', methods=['POST'])
def api_import():
    if 'file' not in request.files:
        return jsonify({'error': 'Không có file'}), 400
    f = request.files['file']
    if not f.filename or not allowed_file(f.filename):
        return jsonify({'error': 'Định dạng không hỗ trợ. Chấp nhận: PDF, DOCX, JPG, PNG...'}), 400

    ext = f.filename.rsplit('.', 1)[1].lower()
    tmp_name = f'{uuid.uuid4().hex}.{ext}'
    tmp_path = os.path.join(UPLOAD_DIR, tmp_name)
    f.save(tmp_path)

    # Chọn trang — cắt PDF con để đọc + hiển thị đúng các trang đã chọn. Word: đổi sang PDF trước rồi đi đường PDF
    page_range = (request.form.get('page_range') or '').strip()
    ma_td = (request.form.get('ma_tien_do') or '')[:40]
    if page_range and ext in ('pdf', 'docx', 'doc'):
        try:
            if ext != 'pdf':
                tmp_path, ext = _word_thanh_pdf(tmp_path, ext, ma_td), 'pdf'
            page_range = _dai_trang_cua(tmp_path, page_range)
        except ValueError as e:
            tien_do.xong(ma_td)
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            return jsonify({'error': str(e)}), 400
    # PDF do bộ tài liệu bài tập tạo ra mang sẵn nội dung từng câu → khỏi cho AI đọc lại. Phải xem TRƯỚC khi cắt trang
    # (PDF con mất phần đính kèm).
    san, san_nhac, san_khong = _nhap_doc_san(tmp_path, page_range) if ext == 'pdf' else (None, [], '')
    if ext == 'pdf' and page_range:
        try:
            from core.importer import subset_pdf
            sub_path = os.path.join(UPLOAD_DIR, f'{uuid.uuid4().hex}.pdf')
            if subset_pdf(tmp_path, sub_path, page_range):
                os.remove(tmp_path)
                tmp_path = sub_path
        except Exception as pe:
            print(f'[Chọn trang import] {pe}', flush=True)

    # Lưu file gốc để hiển thị panel trái (iframe cho PDF) — đã là bản đã cắt trang nếu có
    orig_dir = os.path.join(UPLOAD_DIR, 'originals')
    os.makedirs(orig_dir, exist_ok=True)
    orig_name = f'{uuid.uuid4().hex}.{ext}'
    orig_path = os.path.join(orig_dir, orig_name)
    shutil.copy2(tmp_path, orig_path)

    try:
        settings   = get_settings()
        claude_read.set_mode(settings)
        gemini_key = gemini_keys.joined(settings, claude=True)
        n_claude   = claude_read.count('nhap')
        t_nhap     = time.time()

        import_method = 'standard'
        display_file  = orig_name
        display_ext   = ext

        niner_key  = settings.get('niner_router_key', '')
        niner_url  = settings.get('niner_router_url', 'http://localhost:20128/v1')

        from core.importer import (import_file, import_with_vision,
                                    import_with_vision_9router,
                                    import_docx_pandoc, find_pandoc,
                                    import_image_file, import_image_as_document)

        if san is not None:
            doc = san
            import_method = 'doc_san'

        elif ext in IMAGE_EXTENSIONS:
            # ── Ảnh: gửi thẳng Gemini Vision ──────────────────────
            if gemini_key and check_internet():
                try:
                    doc = import_image_file(tmp_path, gemini_key)
                    import_method = 'image_vision'
                except Exception as img_err:
                    print(f'[Image Vision fallback] {img_err}', flush=True)
                    doc = import_image_as_document(tmp_path)
            else:
                doc = import_image_as_document(tmp_path)
            # Hiển thị ảnh gốc trực tiếp trong panel trái
            display_file = orig_name
            display_ext  = ext

        elif ext in ('docx', 'doc'):
            pandoc = find_pandoc()
            if pandoc:
                # ── Pipeline Pandoc (ưu tiên) ──────────────────────
                try:
                    doc, html_name = import_docx_pandoc(
                        tmp_path, gemini_key if check_internet() else '')
                    import_method = 'pandoc_gemini' if gemini_key and check_internet() else 'pandoc'
                    # Hiển thị HTML pandoc tạo ra (có KaTeX)
                    if html_name:
                        display_file = html_name
                        display_ext  = 'html'
                    else:
                        # Fallback display: convert sang PDF bằng docx2pdf nếu có
                        pdf_name = _docx_to_pdf_for_display(orig_path, orig_dir)
                        if pdf_name:
                            display_file = pdf_name
                            display_ext  = 'pdf'
                except Exception as pandoc_err:
                    print(f'[Pandoc fallback] {pandoc_err}', flush=True)
                    doc = import_file(tmp_path)
            elif gemini_key and check_internet():
                # ── Fallback Vision (khi chưa cài Pandoc) ──────────
                try:
                    doc = import_with_vision(tmp_path, gemini_key)
                    import_method = 'vision'
                except Exception as vision_err:
                    print(f'[Vision fallback] {vision_err}', flush=True)
                    doc = import_file(tmp_path)
                pdf_name = _docx_to_pdf_for_display(orig_path, orig_dir)
                if pdf_name:
                    display_file = pdf_name
                    display_ext  = 'pdf'
            else:
                doc = import_file(tmp_path)
                pdf_name = _docx_to_pdf_for_display(orig_path, orig_dir)
                if pdf_name:
                    display_file = pdf_name
                    display_ext  = 'pdf'
        else:
            # ── PDF: ưu tiên 9Router (Gemini 3 Flash) chạy SONG SONG theo cụm trang ──
            if (niner_key or gemini_key) and check_internet():
                try:
                    doc = import_with_vision_9router(tmp_path, niner_key, niner_url,
                                                     gemini_key=gemini_key,
                                                     bao=lambda chu: tien_do.dat(ma_td, chu))
                    import_method = 'vision_9router_parallel' if niner_key else 'vision'
                except Exception as niner_err:
                    print(f'[9Router import fallback] {niner_err}', flush=True)
                    # Fallback: Gemini API trực tiếp → import thường
                    if gemini_key:
                        try:
                            doc = import_with_vision(tmp_path, gemini_key)
                            import_method = 'vision'
                        except Exception as vision_err:
                            print(f'[Vision fallback] {vision_err}', flush=True)
                            doc = import_file(tmp_path)
                    else:
                        doc = import_file(tmp_path)
            else:
                doc = import_file(tmp_path)

        if import_method == 'doc_san':                      # cấu trúc lấy từ file Word gốc: các quy tắc sửa bản AI đọc ở dưới không áp vào
            return jsonify({'success': True, 'document': doc.to_dict(),
                            'original_file': display_file, 'original_ext': display_ext,
                            'import_method': import_method,
                            'import_warning': ('Thầy xem lại: ' + ' · '.join(san_nhac)) if san_nhac else ''})

        # Lời giải, đáp án in sẵn trong tệp: ra khỏi đề, về đúng câu (tệp không có lời giải thì hai bước này không làm gì)
        from core import giai_san
        giai_san.sau_doc(doc)

        # Ví dụ / bài mẫu ≠ câu hỏi (in "Ví dụ n." thay "Câu n.", không khử trùng lẫn nhau)
        from core.question_kind import regroup as _regroup_examples
        _regroup_examples(doc)

        # Bảng Đúng-Sai bị chép thành bảng → các ý a)–d) văn bản thuần (không dựng khung bảng)
        from core.importer import plain_ds_tables
        plain_ds_tables(doc)

        # Câu ghép (1 đoạn dữ liệu cho 2–3 câu) — chốt chung cho MỌI đường nhập:
        # tách đoạn dữ liệu khỏi câu trước, gắn nhóm để câu sau không thiếu đề
        from core.shared_stem import link_shared_stems
        n_groups = link_shared_stems(doc)
        if n_groups:
            print(f'[Câu ghép] {n_groups} nhóm dùng chung dữ liệu', flush=True)

        # Phần lẫn trắc nghiệm / Đúng–Sai / trả lời ngắn → tách ở chỗ đổi dạng (thứ tự câu giữ nguyên)
        from core.importer import split_mixed_sections
        split_mixed_sections(doc)
        giai = giai_san.chot(doc)

        # AI Vision bị chặn/lỗi 1 phần → đã đọc bù bằng lớp chữ, nhắc thầy kiểm tra
        warning = ' '.join(x for x in (san_khong, getattr(doc, 'import_warning', '') or '', giai.get('bao') or '') if x)
        if claude_read.count('nhap') > n_claude:
            n = claude_read.count('nhap') - n_claude
            warning = (f'{claude_read.ly_do(t_nhap)} nên đề này có nhờ khóa Claude của Thầy đọc '
                       f'({n} lượt, có tính tiền). ' + warning).strip()
        return jsonify({'success': True, 'document': doc.to_dict(),
                        'original_file': display_file, 'original_ext': display_ext,
                        'import_method': import_method,
                        'so_loi_giai': giai.get('giai', 0), 'so_dap_an': giai.get('dap', 0),
                        'import_warning': warning})
    except Exception as e:
        if os.path.exists(orig_path):
            os.remove(orig_path)
        return jsonify({'error': f'Lỗi khi đọc file: {str(e)}'}), 500
    finally:
        tien_do.xong(ma_td)
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@app.route('/api/import/tien-do/<ma>')
def api_import_progress(ma):
    return jsonify({'chu': tien_do.lay(ma)})


# ── Debug Vision — xem raw Gemini response ───────────────────────

@app.route('/api/debug/vision', methods=['POST'])
def api_debug_vision():
    """Upload file → thấy raw JSON từ Gemini, không parse thành Document."""
    if 'file' not in request.files:
        return jsonify({'error': 'Không có file'}), 400
    f = request.files['file']
    if not f.filename or not allowed_file(f.filename):
        return jsonify({'error': 'Chỉ chấp nhận PDF, DOCX'}), 400

    settings   = get_settings()
    gemini_key = gemini_keys.joined(settings)
    if not gemini_key:
        return jsonify({'error': 'Chưa cài API key Gemini'}), 400

    ext = f.filename.rsplit('.', 1)[1].lower()
    tmp_path = os.path.join(UPLOAD_DIR, f'{uuid.uuid4().hex}.{ext}')
    f.save(tmp_path)

    try:
        from core.importer import _render_pdf_pages, _call_gemini_vision_json, _extract_and_parse_json
        import tempfile, shutil as sh

        work_path = tmp_path
        tmp_pdf = None
        if ext in ('docx', 'doc'):
            try:
                from docx2pdf import convert as d2p
                tmp_pdf = tmp_path + '_preview.pdf'
                d2p(tmp_path, tmp_pdf)
                if os.path.exists(tmp_pdf) and os.path.getsize(tmp_pdf) > 0:
                    work_path = tmp_pdf
            except Exception:
                pass

        pages = _render_pdf_pages(work_path)
        if not pages:
            return jsonify({'error': 'Không render được trang'}), 500

        raw = _call_gemini_vision_json(pages, gemini_key)
        parsed = _extract_and_parse_json(raw)
        parse_ok = parsed is not None

        return jsonify({
            'raw_response': raw,
            'char_count': len(raw),
            'pages_sent': len(pages),
            'parse_ok': parse_ok,
            'sections_count': len(parsed.get('sections', [])) if parsed else 0,
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        if 'tmp_pdf' in dir() and tmp_pdf and os.path.exists(tmp_pdf):
            try: os.remove(tmp_pdf)
            except: pass


# ── Convert DOCX → PDF để hiển thị panel trái ────────────────────

def _docx_to_pdf_for_display(docx_path: str, output_dir: str) -> str | None:
    """Dùng Word COM (Windows) convert DOCX → PDF. Trả về tên file PDF hoặc None nếu lỗi."""
    try:
        from docx2pdf import convert
        pdf_name = f'{uuid.uuid4().hex}.pdf'
        pdf_path = os.path.join(output_dir, pdf_name)
        convert(docx_path, pdf_path)
        if os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0:
            return pdf_name
    except Exception:
        pass
    return None


# ── Phục vụ file gốc (PDF/DOCX/HTML) cho panel trái ─────────────

@app.route('/api/original/<filename>')
def api_serve_original(filename):
    orig_dir = os.path.join(UPLOAD_DIR, 'originals')
    ext = filename.rsplit('.', 1)[-1].lower()
    if ext == 'pdf':
        mime = 'application/pdf'
    elif ext == 'html':
        mime = 'text/html; charset=utf-8'
    elif ext in ('jpg', 'jpeg'):
        mime = 'image/jpeg'
    elif ext == 'png':
        mime = 'image/png'
    elif ext == 'gif':
        mime = 'image/gif'
    elif ext in ('webp',):
        mime = 'image/webp'
    elif ext in ('tiff', 'bmp'):
        mime = f'image/{ext}'
    else:
        mime = 'application/octet-stream'
    return send_from_directory(orig_dir, filename, mimetype=mime)


# ── Kiểm tra Pandoc ───────────────────────────────────────────────

@app.route('/api/check-pandoc')
def api_check_pandoc():
    from core.importer import find_pandoc
    import subprocess
    pandoc = find_pandoc()
    if pandoc:
        try:
            r = subprocess.run([pandoc, '--version'], capture_output=True, timeout=5, text=True,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            version = r.stdout.split('\n')[0] if r.returncode == 0 else 'unknown'
        except Exception:
            version = 'installed'
        return jsonify({'available': True, 'version': version, 'path': pandoc})
    return jsonify({'available': False,
                    'install_url': 'https://github.com/jgm/pandoc/releases/latest',
                    'message': 'Tải installer .msi cho Windows, cài xong khởi động lại app'})


# ── Kiểm tra 9Router ──────────────────────────────────────────────

@app.route('/api/check-9router')
def api_check_9router():
    settings = get_settings()
    url = settings.get('niner_router_url', 'http://localhost:20128/v1')
    key = settings.get('niner_router_key', '')
    try:
        import requests as req
        headers = {'Authorization': f'Bearer {key}'} if key else {}
        # /models gộp nhiều provider nên có thể mất vài giây — để timeout rộng tránh báo nhầm "chưa chạy"
        r = req.get(f'{url}/models', headers=headers, timeout=15)
        if r.status_code == 200:
            models = [m['id'] for m in r.json().get('data', [])[:10]]
            model_chain.reset()        # vừa bật lại → dùng ngay, không đợi hết 5 phút ghi nhớ "đang tắt"
            return jsonify({'running': True, 'models': models})
    except Exception as e:
        return jsonify({'running': False, 'error': str(e)})
    return jsonify({'running': False})


# ── Documents CRUD ────────────────────────────────────────────────

@app.route('/api/documents', methods=['GET'])
def api_list_documents():
    grade    = request.args.get('grade', type=int)
    doc_type = request.args.get('doc_type')
    search   = request.args.get('search')
    docs = list_documents(grade=grade, doc_type=doc_type, search=search)
    return jsonify(docs)


@app.route('/api/documents', methods=['POST'])
def api_create_document():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Không có dữ liệu'}), 400
    doc_id = save_document(data)
    return jsonify({'success': True, 'id': doc_id})


@app.route('/api/documents/<int:doc_id>', methods=['GET'])
def api_get_document(doc_id):
    doc = get_document(doc_id)
    if not doc:
        return jsonify({'error': 'Không tìm thấy tài liệu'}), 404
    return jsonify(doc)


@app.route('/api/documents/<int:doc_id>', methods=['PUT'])
def api_update_document(doc_id):
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Không có dữ liệu'}), 400
    # Chặn ghi đè tài liệu bằng nội dung rỗng/vỡ cấu trúc (UPDATE thay toàn bộ
    # content_json, không có undo) — frontend lỗi một lần là mất sạch đề.
    if not str(data.get('title', '')).strip():
        return jsonify({'error': 'Thiếu tiêu đề tài liệu — không lưu.'}), 400
    sections = data.get('sections')
    if not isinstance(sections, list) or not sections:
        return jsonify({'error': 'Nội dung tài liệu rỗng — không lưu để tránh mất dữ liệu.'}), 400
    # Backup bản cũ ra file .bak trước khi ghi đè (giữ 1 bản gần nhất/tài liệu)
    try:
        old = get_document(doc_id)
        if old:
            bak_dir = os.path.join(os.path.dirname(EXPORT_DIR), 'backups')
            os.makedirs(bak_dir, exist_ok=True)
            with open(os.path.join(bak_dir, f'doc_{doc_id}.bak.json'), 'w',
                      encoding='utf-8') as bf:
                json.dump(old, bf, ensure_ascii=False)
    except Exception as be:
        print(f'[Backup] Không backup được tài liệu {doc_id}: {be}', flush=True)
    data['id'] = doc_id
    save_document(data)
    return jsonify({'success': True})


@app.route('/api/documents/<int:doc_id>', methods=['DELETE'])
def api_delete_document(doc_id):
    delete_document(doc_id)
    return jsonify({'success': True})


# ── AI ────────────────────────────────────────────────────────────

@app.route('/api/ai/solve/stream', methods=['POST'])
def api_ai_solve_stream():
    data = request.get_json(force=True, silent=True)
    if not data or 'document' not in data:
        return jsonify({'error': 'Thiếu dữ liệu'}), 400
    if not check_internet():
        return jsonify({'error': 'Không có kết nối internet — tính năng AI tạm dừng.'}), 503

    settings   = get_settings()
    gemini_key = gemini_keys.joined(settings)
    claude_key = settings.get('claude_api_key',   '')
    niner_key  = settings.get('niner_router_key', '')
    niner_url  = settings.get('niner_router_url', 'http://localhost:20128/v1')
    model_ex   = settings.get('model_exercise',   config.VISION_MODELS[0])

    if not gemini_key and not claude_key and not niner_key:
        return jsonify({'error': 'Chưa cấu hình API key. Vào Cài đặt → AI để nhập.'}), 400

    doc    = Document.from_dict(data['document'])
    doc_id = data.get('doc_id')

    from core.ai_solver import stream_solve_document
    import json as _json

    def _generate():
        try:
            for event in stream_solve_document(doc, claude_key, gemini_key,
                                               niner_key, niner_url, model_ex):
                if event.get('type') == 'done' and doc_id:
                    for q_id, sol in (event.get('solutions') or {}).items():
                        save_ai_history(doc_id, q_id, '', sol, 'stream')
                yield f"data: {_json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {_json.dumps({'type': 'error', 'text': str(e)}, ensure_ascii=False)}\n\n"

    return Response(
        stream_with_context(_generate()),
        content_type='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'},
    )


@app.route('/api/ai/solve', methods=['POST'])
def api_ai_solve():
    data = request.get_json(force=True, silent=True)
    if not data or 'document' not in data:
        return jsonify({'error': 'Thiếu dữ liệu'}), 400
    if not check_internet():
        return jsonify({'error': 'Không có kết nối internet — tính năng AI tạm dừng.'}), 503

    settings      = get_settings()
    gemini_key    = gemini_keys.joined(settings)
    claude_key    = settings.get('claude_api_key',   '')
    niner_key     = settings.get('niner_router_key', '')
    niner_url     = settings.get('niner_router_url', 'http://localhost:20128/v1')
    model_th      = settings.get('model_theory',     config.VISION_MODELS[0])
    model_ex      = settings.get('model_exercise',   config.VISION_MODELS[0])

    if not gemini_key and not claude_key and not niner_key:
        return jsonify({'error': 'Chưa cấu hình API key. Vào Cài đặt → AI để nhập.'}), 400

    doc    = Document.from_dict(data['document'])
    doc_id = data.get('doc_id')

    from core.ai_solver import solve_document
    notices, hinh = [], {}
    solutions = solve_document(doc, gemini_key, claude_key,
                               niner_key, niner_url, model_th, model_ex, notices=notices, hinh=hinh)

    if 'error' in solutions:
        return jsonify({'error': solutions['error']}), 400

    for q_id, sol_text in solutions.items():
        save_ai_history(doc_id, q_id, '', sol_text, 'claude' if claude_key else model_ex)

    return jsonify({'success': True, 'solutions': solutions, 'notices': notices, **hinh})


@app.route('/api/ai/figures', methods=['POST'])
def api_ai_figures():
    """Vẽ hình vectơ cho lời giải ĐÃ có (không giải lại). ids: các câu Thầy chọn; bỏ trống = mọi câu có
    lời giải mà đề cần dựng vectơ và chưa có hình."""
    ts, loi = _levels_args(request.get_json(force=True, silent=True))
    if loi:
        return loi
    from core import dinh_huong as DH, hinh_giai as HG
    from core.ai_solver import _SolveRoute, _HinhRoute
    from core.shared_stem import context_for
    (doc, *keys), kw = ts
    can, loai, bai = [], {}, DH.nhan_bai(doc)
    for s in doc.sections:
        for q in s.questions:
            de = HG.de_day_du(q, context_for(s, q)[0] or q.shared_context)
            # Thầy bấm vẽ đúng câu này mà chữ của đề không khớp loại nào: cho mọi loại, mã vẫn đối chiếu với đề rồi mới vẽ
            loai[q.id] = DH.loai_hinh(de, bai.get(q.id, '')) or list(HG.DONG_LOAI)
            chon = q.id in kw['only_ids'] if kw['only_ids'] else DH.muc_hinh(de, bai.get(q.id, ''))[0] == 2 and not q.solution_images
            if chon and (q.ai_solution or '').strip():
                can.append((q.id, de, q.ai_solution, ''))
    if not can:
        return jsonify({'error': 'Không có câu nào cần vẽ: câu phải có lời giải trước.'}), 400
    route = _HinhRoute.theo(_SolveRoute(kw['model'], *keys, kw['niner_url']))
    kq = HG.hoi_ve(can, lambda s, c: route.call((s, c)), cuoi=False, loai=loai)
    sai = [(i, de, giai, kq[i][1]) for i, de, giai, _ in can if not kq[i][0] and 'không cần' not in kq[i][1]
           and 'không trả lời' not in kq[i][1]]
    if sai:                                      # khai sai dữ kiện: hỏi lại một lượt kèm chỗ sai
        kq.update(HG.hoi_ve(sai, lambda s, c: route.call((s, c)), loai=loai))
    return jsonify({'figures': {i: [im.to_dict()] for i, (im, _l) in kq.items() if im},
                    'hinh_loi': {i: l for i, (im, l) in kq.items() if not im}, 'notices': route.notices})


# ── Tạo câu tương tự, đổi số liệu (core/rut_khuon.py, docs/de-tuong-tu/) ──────
# AI viết khuôn một lần cho mỗi câu, lưu theo băm nội dung; chọn số, tính đáp án là việc của mã.
def _tt_keys():
    """Khóa cho core.rut_khuon; chỉ gọi tới khi thật sự phải hỏi AI (khuôn đã có trong kho thì không cần mạng)."""
    if not check_internet():
        raise RuntimeError('Không có kết nối internet — tính năng AI tạm dừng.')
    st = get_settings()
    keys = (gemini_keys.joined(st), st.get('claude_api_key', ''), st.get('niner_router_key', ''))
    if not any(keys):
        raise RuntimeError('Chưa cấu hình API key. Vào Cài đặt → AI để nhập.')
    return keys, st.get('niner_router_url', 'http://localhost:20128/v1'), st.get('model_exercise', config.VISION_MODELS[0])


@app.route('/api/tuongtu/khuon', methods=['POST'])
def api_tuongtu_khuon():
    """{document, qid, force, boi_canh}: AI viết khuôn cho một câu, trả dần từng bước (SSE). Câu đã có khuôn thì 0 lượt AI. boi_canh: đổi thêm bối cảnh."""
    import json as _json
    data = request.get_json(force=True, silent=True) or {}
    if 'document' not in data or not data.get('qid'):
        return jsonify({'error': 'Thiếu dữ liệu'}), 400
    from core.boi_canh import rut
    doc = Document.from_dict(data['document'])

    def _generate():
        try:
            for ev in rut(doc, data['qid'], keys=_tt_keys, force=bool(data.get('force')), boi_canh=bool(data.get('boi_canh')), ly_thuyet=True):
                yield f"data: {_json.dumps(ev, ensure_ascii=False)}\n\n"
        except Exception as e:  # noqa: BLE001
            yield f"data: {_json.dumps({'type': 'error', 'text': str(e)[:400]}, ensure_ascii=False)}\n\n"

    return Response(stream_with_context(_generate()), content_type='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


def _tt_mau(data) -> str:
    return 'tron' if data.get('mau_ds') == 'tron' else 'goc'


@app.route('/api/tuongtu/sinh', methods=['POST'])
def api_tuongtu_sinh():
    """{bam, dot, mau_ds, document?, qid?}: đợt câu mới thứ `dot` từ khuôn đã lưu, không gọi AI. mau_ds: câu Đúng–Sai giữ mẫu
    Đ/S của câu gốc ('goc') hay trộn lại ('tron')."""
    data = request.get_json(force=True, silent=True) or {}
    from core import rut_khuon as RK
    try:
        ra = RK.sinh_dot(str(data.get('bam') or ''), max(0, int(data.get('dot') or 0)), _tt_mau(data))
        if data.get('document') and data.get('qid'):
            from core.muc_do import collect
            doc = Document.from_dict(data['document'])
            ds = collect(doc)
            for c in ra['cau']:                                          # mức của câu gốc, làm đề xuất
                if c['type'] != 'nhom':
                    c['level_ai'] = RK.muc_do_chep(doc, data['qid'], c, '', ds)
                    continue
                for qid, x in zip(RK.xet(doc, data['qid'], ds)[0]['qids'], c['nhom']):
                    x['level_ai'] = RK.muc_do_chep(doc, qid, x, c['dan'] + c['chung'], ds, c['images'])
        return jsonify(ra)
    except (RK.T.LoiKhuon, ValueError) as e:
        return jsonify({'error': str(e)}), 400


@app.route('/api/tuongtu/kiem', methods=['POST'])
def api_tuongtu_kiem():
    """{bam, dot, mau_ds, lai}: AI giải lại các câu của đợt khi không thấy đáp án, mã đối chiếu từng ô."""
    data = request.get_json(force=True, silent=True) or {}
    from core import rut_khuon as RK
    try:
        return jsonify(RK.kiem_dot(str(data.get('bam') or ''), max(0, int(data.get('dot') or 0)), keys=_tt_keys, lai=bool(data.get('lai')), mau_ds=_tt_mau(data)))
    except (RK.T.LoiKhuon, ValueError) as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:  # noqa: BLE001
        return jsonify({'error': f'AI chưa giải lại được: {str(e)[:300]}'}), 502


# Cả đề một lượt (core/de_tuong_tu.py). Đề gốc không bị sửa; kết quả là một tài liệu mới.
def _tt_doc(data):
    if 'document' not in data:
        raise ValueError('Thiếu dữ liệu')
    return Document.from_dict(data['document'])


@app.route('/api/tuongtu/xem', methods=['POST'])
def api_tuongtu_xem():
    """{document, ly_thuyet, boi_canh}: câu nào đổi được, câu nào giữ nguyên và vì sao, cần chừng mấy lượt AI, đang dùng khóa nào. Không gọi AI."""
    from core import de_tuong_tu as DT, rut_khuon as RK
    data = request.get_json(force=True, silent=True) or {}
    try:
        ra = DT.xem(_tt_doc(data), bool(data.get('ly_thuyet')), bool(data.get('boi_canh')))
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    try:
        keys, url, model = _tt_keys()
        r = RK._KhuonRoute(model, *keys, url).current()
        ra.update(duong=r[0], tinh_tien=r[1] == 'claude') if r else None
    except RuntimeError as e:
        ra['loi_ai'] = str(e)
    return jsonify(ra)


@app.route('/api/tuongtu/de', methods=['POST'])
def api_tuongtu_de():
    """{document, de_so, mau_ds, chi?, viet_lai?, ly_thuyet?, boi_canh?}: chạy cả đề, trả dần từng câu (SSE). Trình duyệt ngắt kết nối là dừng."""
    import json as _json
    data = request.get_json(force=True, silent=True) or {}
    from core import de_tuong_tu as DT
    try:
        doc, de_so = _tt_doc(data), max(2, int(data.get('de_so') or 2))
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    chi = set(data['chi']) if isinstance(data.get('chi'), list) else None

    def _generate():
        try:
            for ev in DT.chay(doc, _tt_keys, de_so, _tt_mau(data), chi, bool(data.get('viet_lai')), ly_thuyet=bool(data.get('ly_thuyet')), boi_canh=bool(data.get('boi_canh'))):
                yield f"data: {_json.dumps(ev, ensure_ascii=False)}\n\n"
        except Exception as e:  # noqa: BLE001
            yield f"data: {_json.dumps({'type': 'error', 'text': str(e)[:400]}, ensure_ascii=False)}\n\n"

    return Response(stream_with_context(_generate()), content_type='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@app.route('/api/tuongtu/lap-de', methods=['POST'])
def api_tuongtu_lap_de():
    """{document, chon: {mã câu: {bam, hat_giong}}, giu: {mã câu: lí do}, de_so}: dựng tài liệu "… – Đề n" và lưu vào Thư viện."""
    data = request.get_json(force=True, silent=True) or {}
    from core import de_tuong_tu as DT
    try:
        so = int(data['de_so']) if data.get('de_so') else None
        ra = DT.lap_de(_tt_doc(data), data.get('chon') or {}, data.get('giu') or {}, so)
    except (ValueError, KeyError, TypeError) as e:
        return jsonify({'error': f'Chưa lập được đề mới: {e}'}), 400
    if not ra['doi']:                                     # không lưu một "Đề 2" giống hệt đề gốc
        return jsonify({'error': 'Chưa lập đề vì không câu mới nào vào được: ' + ('; '.join(ra['bo'][:6]) or 'Thầy chưa nhận câu nào'), 'bo': ra['bo']}), 400
    ra['id'] = save_document(ra['document'])
    DT.ghi_dung(ra)
    return jsonify(ra)


# ── Nhiều mã đề (core/ma_de.py): đảo câu, đảo phương án, bảng đáp án. Không gọi AI ──
def _made_lap(data):
    from core import ma_de as MD
    return MD.lap(_tt_doc(data), data.get('ma') or [], str(data.get('hat_giong') or 1)[:40],
                  *(data.get(k, mac) is True for k, mac in (('dao_cau', True), ('dao_pa', True), ('dao_y', False), ('doi_so', False))), 'goc' if data.get('mau_ds') == 'goc' else 'tron')


def _made_ra(ra) -> dict:
    return {**ra, 'ma': [{k: v for k, v in m.items() if k != 'document'} for m in ra['ma']]}


def _made_loi(e):
    """LoiMa, LoiKhuon… là câu nói cho Thầy; lỗi khác chỉ báo chung, không lộ đường dẫn."""
    if isinstance(e, ValueError) and (type(e).__module__.startswith('core.') or str(e) == 'Thiếu dữ liệu'):
        return jsonify({'error': str(e)[:600]}), 400
    import traceback; traceback.print_exc()
    return jsonify({'error': f'App gặp lỗi khi làm mã đề ({type(e).__name__}). Thầy thử lại, nếu còn lỗi thì tắt bớt một kiểu đảo.'}), 500


@app.route('/api/made/xem', methods=['POST'])
def api_made_xem():
    """{document, ma, hat_giong, dao_cau, dao_pa, dao_y, doi_so, mau_ds}: bảng đáp án các mã + lời nhắc, không ghi file."""
    try:
        return jsonify(_made_ra(_made_lap(request.get_json(force=True, silent=True) or {})))
    except Exception as e:  # noqa: BLE001
        return _made_loi(e)


@app.route('/api/made/xuat', methods=['POST'])
def api_made_xuat():
    """Như /xem, thêm {word, pdf, dap_an}: ghi các mã và Bảng đáp án.xlsx vào thư mục con mới "<Tên đề> - 4 mã đề" của từng thư mục lưu."""
    data = request.get_json(force=True, silent=True) or {}
    import tempfile
    from core import ma_de as MD
    settings, tmp = get_settings(), tempfile.mkdtemp(prefix='_made_', dir=EXPORT_DIR)
    try:
        ra = _made_lap(data)
        ten = f"{_ten_ngan(data['document'].get('title'))} - {len(ra['ma'])} mã đề"
        nguon = os.path.join(tmp, ten)
        os.mkdir(nguon)
        tep = MD.xuat(ra, nguon, settings, *(bool(data.get(k, mac)) for k, mac in (('word', True), ('pdf', False), ('dap_an', False))))
        kq = {**_made_ra(ra), 'thu_muc': ten, 'tep': tep, 'tai': '', 'saved_to': [], 'khac': []}
        for _khoa, d in _save_dirs(settings):
            for n in range(20):                                       # bộ xuất trước cùng tên mà đáp án khác: nói để Thầy không chấm nhầm bảng
                cu = f'{ten} ({n})' if n else ten
                if cu not in kq['khac'] and MD.bang_khac(ra, os.path.join(d, cu, 'Bảng đáp án.xlsx')):
                    kq['khac'].append(cu)
            t = _chep_thu_muc(nguon, d)
            if t:
                kq['thu_muc'] = kq['thu_muc'] if kq['saved_to'] else t
                kq['saved_to'].append(os.path.join(d, t))
        if not kq['saved_to']:
            z = _copy_new(shutil.make_archive(os.path.join(tmp, 'goi', ten), 'zip', nguon), EXPORT_DIR)
            kq['tai'] = '/api/made/tai/' + quote(z)
        return jsonify(kq)
    except Exception as e:  # noqa: BLE001
        return _made_loi(e)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _chep_thu_muc(nguon: str, vao: str) -> str:
    """Chép cả thư mục vào `vao`, KHÔNG đè thư mục có sẵn: trùng tên → "Tên (1)". → tên thư mục ('' = không được)."""
    goc = os.path.basename(nguon)
    for n in range(1000):
        ten = f'{goc} ({n})' if n else goc
        try:
            os.mkdir(os.path.join(vao, ten))
        except FileExistsError:
            continue
        except OSError:
            return ''
        try:
            shutil.copytree(nguon, os.path.join(vao, ten), dirs_exist_ok=True)
            return ten
        except (OSError, shutil.Error):
            shutil.rmtree(os.path.join(vao, ten), ignore_errors=True)      # thư mục vừa tạo, chép dở
            return ''
    return ''


@app.route('/api/made/tai/<path:name>', methods=['GET'])
def api_made_tai(name):
    """Tải gói .zip các mã đề khi không ghi được thư mục lưu nào."""
    safe = os.path.basename(name)
    path = os.path.join(EXPORT_DIR, safe)
    if ' mã đề' not in safe or not safe.endswith('.zip') or not os.path.isfile(path):
        return jsonify({'error': 'File không còn trên máy chủ'}), 404
    return send_file(path, as_attachment=True, download_name=safe, mimetype='application/zip')


@app.route('/api/ai/review', methods=['POST'])
def api_ai_review():
    data = request.get_json()
    if not data or 'document' not in data:
        return jsonify({'error': 'Thiếu dữ liệu'}), 400
    if not check_internet():
        return jsonify({'error': 'Không có kết nối internet.'}), 503

    settings   = get_settings()
    gemini_key = gemini_keys.joined(settings)
    claude_key = settings.get('claude_api_key', '')
    niner_key  = settings.get('niner_router_key', '')
    niner_url  = settings.get('niner_router_url', 'http://localhost:20128/v1')

    doc = Document.from_dict(data['document'])
    from core.ai_solver import review_document
    notices = []
    review = review_document(doc, gemini_key, claude_key, niner_key, niner_url, notices=notices)
    return jsonify({'review': review, 'notices': notices})


@app.route('/api/curriculum', methods=['GET'])
def api_curriculum():
    """Cây chương trình Vật lí (lớp → chương) cho dropdown chọn phạm vi kiến thức."""
    from core.chuong_trinh import get_curriculum_tree
    return jsonify(get_curriculum_tree())


@app.route('/api/curriculum/preview', methods=['POST'])
def api_curriculum_preview():
    """Xem trước đúng đoạn ràng buộc sẽ gửi cho AI (hiện trong modal Phạm vi)."""
    data = request.get_json(force=True, silent=True) or {}
    from core.chuong_trinh import build_scope_prompt, describe_scope
    scope = data.get('scope') or {}
    return jsonify({'text': build_scope_prompt(scope), 'label': describe_scope(scope)})


@app.route('/api/curriculum/nhan', methods=['POST'])
def api_curriculum_nhan():
    """Câu nào thuộc bài nào của sách Kết nối tri thức (mã tự nhận, không gọi AI): AI sẽ giải theo đúng các bài này."""
    data = request.get_json(force=True, silent=True) or {}
    if not isinstance(data.get('document'), dict):
        return jsonify({'error': 'Thiếu dữ liệu'}), 400
    from core.dinh_huong import tom_tat
    return jsonify(tom_tat(Document.from_dict(data['document'])))


@app.route('/api/ai/history', methods=['GET'])
def api_ai_history():
    doc_id = request.args.get('document_id', type=int)
    history = get_ai_history(doc_id)
    return jsonify(history)


@app.route('/api/ai/history/<int:history_id>', methods=['DELETE'])
def api_delete_history(history_id):
    delete_ai_history(history_id)
    return jsonify({'success': True})


@app.route('/api/ai/history', methods=['DELETE'])
def api_delete_all_history():
    delete_ai_history()
    return jsonify({'success': True})


# ── Tạo HTML in ──────────────────────────────────────────────────

def _esc(s):
    """HTML escape ngoài các block $...$  (giữ nguyên LaTeX)."""
    import re as _re
    s = str(s)
    # Tách tại ranh giới $...$ để không escape bên trong toán
    parts = _re.split(r'(\$[^$\n]+?\$)', s)
    out = []
    for i, p in enumerate(parts):
        if i % 2 == 1:  # bên trong $...$
            out.append(p.replace('&', '&amp;'))
        else:
            out.append(p.replace('&', '&amp;').replace('<', '&lt;')
                        .replace('>', '&gt;').replace('"', '&quot;'))
    return ''.join(out)


def _build_print_html(doc, show_solutions: bool, settings: dict) -> str:
    """Trả về HTML đầy đủ để mở tab mới + window.print() → PDF."""
    from core.exporter import rong_hinh_de_cm, rong_hinh_giai_cm
    teacher = settings.get('teacher_name', 'Giáo viên')
    school  = settings.get('school_name',  'Trường THPT')
    base    = 'http://localhost:5000'

    body_parts = []
    for sec in (doc.sections or []):
        if sec.label:
            body_parts.append(f'<div class="sec-label">{_esc(sec.label)}</div>')
        if sec.intro:
            body_parts.append(f'<p class="intro">{_esc(sec.intro)}</p>')
        for q in (sec.questions or []):
            body_parts.append('<div class="q-block">')
            body_parts.append(
                f'<p class="q-text"><strong>Câu {q.number}.</strong> '
                f'{_esc(q.text)}</p>')
            # Ảnh
            for img in (q.images or []):
                if img.filename:
                    body_parts.append(
                        f'<img src="{base}/api/images/{img.filename}" class="q-img"' + (f' style="width:{rong_hinh_de_cm(img, 10):.1f}cm"' if img.mo_ta else '') + '/>')
            # Options A/B/C/D
            if q.options:
                body_parts.append('<div class="opts">')
                for o in q.options:
                    body_parts.append(f'<span class="opt">{_esc(o)}</span>')
                body_parts.append('</div>')
            # Sub-items (đúng-sai)
            for sub in (q.sub_items or []):
                body_parts.append(f'<div class="sub">{_esc(sub)}</div>')
            # Lời giải
            if show_solutions and q.show_solution and q.ai_solution:
                body_parts.append(
                    f'<div class="solution"><em>Lời giải: </em>'
                    f'{_esc(q.ai_solution)}</div>')
            if show_solutions and q.show_solution:
                for im in q.solution_images or []:
                    body_parts.append(f'<img src="/api/images/{_esc(im.filename)}" alt="Hình của lời giải" '
                                      f'style="width:{rong_hinh_giai_cm(im):.1f}cm;max-width:100%">')
            body_parts.append('</div>')

    body_html = '\n'.join(body_parts)

    return f'''<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<title>{_esc(doc.title or "Tài liệu")}</title>
<base href="{base}/">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"
  onload="renderMathInElement(document.body,{{
    delimiters:[{{left:'$',right:'$',display:false}}],
    throwOnError:false,strict:false
  }});setTimeout(()=>window.print(),800);">
</script>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: 'Times New Roman', Times, serif;
    font-size: 12pt;
    line-height: 1.7;
    color: #000;
    padding: 2cm 2.5cm;
  }}
  .doc-header {{
    display: flex;
    justify-content: space-between;
    font-size: 11pt;
    font-weight: bold;
    padding-bottom: 6px;
    border-bottom: 1.5px solid #0f3d8e;
    margin-bottom: 16px;
  }}
  .doc-title {{
    text-align: center;
    font-size: 14pt;
    font-weight: bold;
    margin-bottom: 16px;
  }}
  .sec-label {{
    font-size: 13pt;
    font-weight: bold;
    color: #0f3d8e;
    margin: 16px 0 6px;
  }}
  .intro {{ margin-bottom: 8px; }}
  .q-block {{ margin-bottom: 12px; }}
  .q-text {{ font-weight: bold; margin-bottom: 4px; }}
  .q-img {{ max-width: 60%; display: block; margin: 6px 0 6px 20px; }}
  .opts {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 2px 12px;
    margin: 4px 0 4px 20px;
    font-weight: normal;
  }}
  .sub {{ margin-left: 20px; }}
  .solution {{
    background: #ebf4ff;
    border-left: 3px solid #93c5fd;
    padding: 5px 10px;
    margin: 4px 0 8px 20px;
    font-size: 11pt;
    font-weight: normal;
  }}
  @media print {{
    @page {{ margin: 2cm 2.5cm; }}
    body {{ padding: 0; }}
    .doc-header {{ position: running(header); }}
    .no-print {{ display: none; }}
    .q-block {{ page-break-inside: avoid; }}
  }}
</style>
</head>
<body>
<div class="doc-header">
  <span>GV: {_esc(teacher)}</span>
  <span>{_esc(school)}</span>
</div>
<div class="doc-title">{_esc(doc.title or "")}</div>
{body_html}
</body>
</html>'''


# ── Xuất file ─────────────────────────────────────────────────────

@app.route('/api/export/pdf', methods=['POST'])
def api_export_pdf():
    data = request.get_json()
    if not data or 'document' not in data:
        return jsonify({'error': 'Thiếu dữ liệu'}), 400
    show_sol = data.get('show_solutions', True)
    settings = get_settings()
    doc = Document.from_dict(data['document'])
    from core.importer import plain_ds_tables
    plain_ds_tables(doc)        # bảng Đúng-Sai → ý a)–d) văn bản thuần (tài liệu nhập trước 14/11)
    suffix = '_DapAn' if show_sol else '_HocSinh'
    safe = _ten_ngan(doc.title)
    out_name = f'{safe}{suffix}.pdf'
    out_path = os.path.join(EXPORT_DIR, out_name)
    try:
        from core.exporter import export_pdf
        export_pdf(doc, out_path, show_sol, settings)
        return send_export(out_path, settings, 'application/pdf')
    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({'error': f'Lỗi xuất PDF: {str(e)}'}), 500


@app.route('/api/export/print', methods=['POST'])
def api_export_print():
    """Xuất HTML để in qua trình duyệt (backup khi cần in trực tiếp)."""
    data = request.get_json()
    if not data or 'document' not in data:
        return jsonify({'error': 'Thiếu dữ liệu'}), 400
    show_sol = data.get('show_solutions', True)
    settings = get_settings()
    doc = Document.from_dict(data['document'])
    html = _build_print_html(doc, show_sol, settings)
    return html, 200, {'Content-Type': 'text/html; charset=utf-8'}


@app.route('/api/export/word', methods=['POST'])
def api_export_word():
    data = request.get_json()
    if not data or 'document' not in data:
        return jsonify({'error': 'Thiếu dữ liệu'}), 400
    show_sol = data.get('show_solutions', True)
    settings = get_settings()
    doc = Document.from_dict(data['document'])
    from core.importer import plain_ds_tables
    plain_ds_tables(doc)        # bảng Đúng-Sai → ý a)–d) văn bản thuần (tài liệu nhập trước 14/11)
    safe_title = _ten_ngan(doc.title)
    # Như đường PDF: bản học sinh và bản đáp án phải khác tên — trước đây cùng tên
    # '<tiêu đề>.docx' nên xuất bản sau là ĐÈ bản trước trong Downloads
    suffix = '_DapAn' if show_sol else '_HocSinh'
    out_path = os.path.join(EXPORT_DIR, f'{safe_title}{suffix}.docx')
    try:
        from core.exporter import export_word
        export_word(doc, out_path, show_sol, settings)
        return send_export(out_path, settings,
                           'application/vnd.openxmlformats-officedocument.wordprocessingml.document')
    except Exception as e:
        return jsonify({'error': f'Lỗi xuất Word: {str(e)}'}), 500


@app.route('/api/export/azota/preview', methods=['POST'])
def api_export_azota_preview():
    """Bảng xem trước đề Azota: đáp án sẽ đánh dấu * + ghi chú từng câu (không ghi file)."""
    data = request.get_json()
    if not data or 'document' not in data:
        return jsonify({'error': 'Thiếu dữ liệu'}), 400
    from core.azota_export import build_plan, plan_json, default_title, DEFAULT_HEADER
    doc = Document.from_dict(data['document'])
    s = get_settings()
    out = plan_json(build_plan(doc))
    saved = s.get('azota_header')
    out['title_default'] = default_title(doc)
    out['header_default'] = saved.split('\n') if saved is not None else DEFAULT_HEADER
    out['with_solutions_default'] = s.get('azota_with_solutions', '1') != '0'
    from core.chuong_trinh import describe_scope
    out['scope_label'] = describe_scope(doc.ai_scope)   # phạm vi AI dùng khi xét mức độ
    out['level_tags_default'] = s.get('azota_level_tags', '1') != '0'
    out['tf_item_tags_default'] = s.get('azota_tf_item_tags', '0') == '1'
    return jsonify(out)


def _levels_args(data):
    """(tham số cho core.muc_do, None) hoặc (None, câu trả lời lỗi) — dùng chung cho hai điểm cuối dưới."""
    if not data or 'document' not in data:
        return None, (jsonify({'error': 'Thiếu dữ liệu'}), 400)
    if not check_internet():
        return None, (jsonify({'error': 'Không có kết nối internet — tính năng AI tạm dừng.'}), 503)
    st = get_settings()
    keys = (gemini_keys.joined(st), st.get('claude_api_key', ''), st.get('niner_router_key', ''))
    if not any(keys):
        return None, (jsonify({'error': 'Chưa cấu hình API key. Vào Cài đặt → AI để nhập.'}), 400)
    return ((Document.from_dict(data['document']), *keys), dict(
        niner_url=st.get('niner_router_url', 'http://localhost:20128/v1'),
        model=st.get('model_exercise', config.VISION_MODELS[0]),
        only_ids=data.get('only_ids') or None, force=bool(data.get('force')))), None


@app.route('/api/ai/levels', methods=['POST'])
def api_ai_levels():
    """AI ĐỀ XUẤT mức độ nhận thức (Biết–Hiểu–VD–VDC) cho mọi câu của tài liệu, kể cả ví dụ —
    core/muc_do.py. Chỉ trả đề xuất (level_ai); mức chính thức do Thầy duyệt trên giao diện."""
    ts, loi = _levels_args(request.get_json(force=True, silent=True))
    if loi:
        return loi
    from core.muc_do import classify_document
    try:
        return jsonify(classify_document(*ts[0], **ts[1]))
    except Exception as e:  # noqa: BLE001
        return jsonify({'error': f'AI không phân loại được: {e}'}), 502


@app.route('/api/ai/levels/stream', methods=['POST'])
def api_ai_levels_stream():
    """Như trên nhưng trả dần từng phần: tài liệu trăm câu mất vài phút, phần nào xong giao diện
    gắn ngay phần đó; phần sau có hỏng thì phần trước vẫn còn."""
    import json as _json
    ts, loi = _levels_args(request.get_json(force=True, silent=True))
    if loi:
        return loi
    from core.muc_do import classify_events

    def _generate():
        try:
            for ev in classify_events(*ts[0], **ts[1]):
                yield f"data: {_json.dumps(ev, ensure_ascii=False)}\n\n"
        except Exception as e:  # noqa: BLE001
            ev = {'type': 'error', 'text': f'AI không phân loại được: {e}'}
            yield f"data: {_json.dumps(ev, ensure_ascii=False)}\n\n"

    return Response(stream_with_context(_generate()), content_type='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@app.route('/api/export/azota', methods=['POST'])
def api_export_azota():
    """Xuất đề đã giải ra form Azota (.docx) — xem core/azota_export.py."""
    data = request.get_json()
    if not data or 'document' not in data:
        return jsonify({'error': 'Thiếu dữ liệu'}), 400
    doc = Document.from_dict(data['document'])
    header = [str(x) for x in (data.get('header') or [])]
    with_sol = bool(data.get('with_solutions', True))
    level_tags = bool(data.get('level_tags', True))
    tf_item_tags = bool(data.get('tf_item_tags', False))
    update_settings({'azota_header': '\n'.join(h.strip() for h in header if h.strip()),
                     'azota_with_solutions': '1' if with_sol else '0',
                     'azota_level_tags': '1' if level_tags else '0',
                     'azota_tf_item_tags': '1' if tf_item_tags else '0'})
    settings = get_settings()
    title = (data.get('title') or '').strip()
    safe = _ten_ngan(title or doc.title, thay='')
    out_name = f'{safe or "De"}_Azota.docx'
    out_path = os.path.join(EXPORT_DIR, out_name)
    try:
        from core.azota_export import export_azota
        rep = export_azota(doc, out_path, title=title or None, header=header,
                           with_solutions=with_sol, level_tags=level_tags,
                           tf_item_tags=tf_item_tags)
        resp = send_export(out_path, settings,
                           'application/vnd.openxmlformats-officedocument.wordprocessingml.document')
        resp.headers['X-Azota-Notes'] = str(len(rep['notes']))
        resp.headers['X-Azota-Pics'] = f"{rep['pics_put']}/{rep['pics_want']}"
        resp.headers['X-Azota-Levels'] = f"{rep['lv_put']}/{rep['lv_want']}"
        return resp
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({'error': f'Lỗi xuất đề Azota: {e}'}), 500


# ── Tài liệu bài tập – đề cương kiểu trung tâm (gói tai_lieu/, docs/KE-HOACH-BO-SKILL-TAI-LIEU.md) ──
# Bản gốc 2-trong-1 (lời giải + dòng kẻ) → Thầy chạy VPT → tách Bản HS / Bản GV. Không gọi AI.

_TL_DOCX = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
_TL_BAN = ('goc', 'hs', 'gv')
_TL_TEN_BAN = {'goc': 'Bản gốc (để chạy VPT)', 'hs': 'Bản học sinh', 'gv': 'Bản giáo viên'}


def _tl_options(data: dict, doc: Document) -> tuple:
    """Tuỳ chọn hộp thoại Xuất tài liệu → (tham số cho tai_lieu.dung_bo_ba, danh sách bản cần giao)."""
    kw = {}
    td = (data.get('tieu_de') or '').strip()
    if td:
        kw['tieu_de'] = td
    khoi = data.get('khoi')
    if khoi in ('khong', 0, '0'):
        doc.grade = None                    # không ghi lớp: đầu trang chỉ "VẬT LÍ"
    elif str(khoi) in ('10', '11', '12'):
        kw['khoi'] = int(khoi)
    if isinstance(data.get('so_dong'), dict):
        from core.document_model import clean_answer_lines_default
        kw['so_dong'] = clean_answer_lines_default(data['so_dong'])
    if data.get('danh_so') in ('giu', 'theo_phan', 'lien_tuc'):
        kw['danh_so'] = data['danh_so']
    kw['muc_do'] = data.get('muc_do') if data.get('muc_do') in ('duyet', 'ca_ai', 'khong') else 'duyet'
    kw['bang_dap_an'] = bool(data.get('bang_dap_an', True))
    kw['logo_chim'] = bool(data.get('logo_chim', True))
    ban = [b for b in _TL_BAN if b in (data.get('ban') or _TL_BAN)]
    return kw, ban or list(_TL_BAN)


def _tl_giao(src: str, settings: dict) -> dict:
    """Đưa một file vừa dựng vào data/exports rồi chép sang Downloads / OneDrive như Xuất Word."""
    name = os.path.basename(src)
    dst = os.path.join(EXPORT_DIR, name)
    try:
        shutil.copyfile(src, dst)
    except PermissionError:
        raise ValueError(f'Không ghi được "{name}" — file cùng tên đang mở trong Word? '
                         'Đóng file đó rồi xuất lại.')
    return {'name': name, 'saved_to': copy_to_destinations(dst, settings)}


@app.route('/api/export/tailieu/preview', methods=['POST'])
def api_export_tailieu_preview():
    """Xem trước tài liệu bài tập: nhãn câu, số dòng kẻ, đáp án, mức độ từng câu (không ghi file).
    Editor cũng dùng điểm cuối này để vẽ ô số dòng + mức độ trên thẻ câu."""
    data = request.get_json(silent=True)
    if not data or 'document' not in data:
        return jsonify({'error': 'Thiếu dữ liệu'}), 400
    from tai_lieu import xem_truoc, khoi_cua, tieu_de_cua
    doc = Document.from_dict(data['document'])
    kw, _ = _tl_options(data, doc)
    try:
        out = xem_truoc(doc, so_dong=kw.get('so_dong'), danh_so=kw.get('danh_so'), muc_do=kw['muc_do'])
    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({'error': f'Lỗi soát tài liệu: {e}'}), 500
    s = get_settings()
    out['tieu_de_mac_dinh'] = tieu_de_cua(doc)
    out['khoi_mac_dinh'] = khoi_cua(doc)
    out['tuy_chon'] = {'muc_do': s.get('tl_muc_do', 'duyet'),
                       'bang_dap_an': s.get('tl_bang_dap_an', '1') != '0',
                       'logo_chim': s.get('tl_logo_chim', '1') != '0',
                       'danh_so': out['danh_so'],      # luôn về mặc định của mẫu (giữ số tài liệu gốc) — không nhớ lần trước
                       'ban': [b for b in (s.get('tl_ban') or 'goc,hs,gv').split(',') if b in _TL_BAN]}
    return jsonify(out)


@app.route('/api/export/tailieu', methods=['POST'])
def api_export_tailieu():
    """Dựng bản gốc 2-trong-1 + Bản HS + Bản GV (tai_lieu.dung_bo_ba), soát bộ ba, giao các bản Thầy chọn."""
    data = request.get_json(silent=True)
    if not data or 'document' not in data:
        return jsonify({'error': 'Thiếu dữ liệu'}), 400
    import tempfile
    from tai_lieu import dung_bo_ba, soat_bo_ba
    doc = Document.from_dict(data['document'])
    kw, ban = _tl_options(data, doc)
    update_settings({'tl_muc_do': kw['muc_do'], 'tl_bang_dap_an': '1' if kw['bang_dap_an'] else '0',
                     'tl_logo_chim': '1' if kw['logo_chim'] else '0', 'tl_ban': ','.join(ban)})
    settings = get_settings()
    tmp = tempfile.mkdtemp(prefix='_tl_', dir=EXPORT_DIR)
    try:
        bc = dung_bo_ba(doc, tmp, **kw)
        try:
            soat = soat_bo_ba(bc['goc'], bc['hs'], bc['gv'], bc['chi_tiet'])
        except Exception as e:                      # bộ soát hỏng không được chặn việc giao file
            soat = [f'Không chạy được bộ soát: {e!r}']
        files, saved = [], []
        for b in ban:
            g = _tl_giao(bc[b], settings)
            files.append({'ban': b, 'ten_ban': _TL_TEN_BAN[b], 'name': g['name']})
            saved += [d for d in g['saved_to'] if d not in saved]
        return jsonify({
            'files': files, 'saved_to': saved, 'soat': soat, 'ghi_chu': bc['ghi_chu'],
            'tieu_de': bc['tieu_de'], 'khoi': bc['khoi'], 'danh_so': bc['danh_so'],
            'so_cau': bc['so_cau'], 'so_vi_du': bc['so_vi_du'], 'dong_cham': bc['dong_cham'],
            'co_loi_giai': bc['co_loi_giai'], 'co_dap_an': bc['co_dap_an'],
            'muc_do': bc['muc_do'], 'chua_co_muc': bc['chua_co_muc'],
            'hinh_can': bc['hinh_can'], 'hinh_co': bc['hinh_co']})
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({'error': f'Lỗi xuất tài liệu: {e}'}), 500
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@app.route('/api/tailieu/tach-ban', methods=['POST'])
def api_tailieu_tach_ban():
    """Bản gốc ĐÃ chạy VPT / AIOMT (.docx) → Bản HS + Bản GV (tai_lieu.tach_ban). Trả kèm kết luận
    của kiem_ban_goc: tách theo kiểu đoạn / nhờ dấu trang / thiếu đoạn / không còn dấu nào."""
    f = request.files.get('file')
    if not f or not f.filename:
        return jsonify({'error': 'Chưa chọn file'}), 400
    goc_ten = os.path.basename(f.filename.replace('\\', '/'))
    if not goc_ten.lower().endswith('.docx'):
        return jsonify({'error': 'Chỉ nhận file Word (.docx) — bản gốc tài liệu đã chạy VPT.'}), 400
    import tempfile
    from tai_lieu import tach_ban, kiem_ban_goc, soat_bo_ba, ten_file
    tmp = tempfile.mkdtemp(prefix='tl_tach_', dir=UPLOAD_DIR)
    src = os.path.join(tmp, ten_file(os.path.splitext(goc_ten)[0]) + '.docx')
    try:
        f.save(src)
        try:
            kiem = kiem_ban_goc(src)
        except Exception as e:
            print(f'[Tách bản] không đọc được {goc_ten}: {e!r}')
            return jsonify({'error': 'Không đọc được file Word này — file hỏng hoặc không phải .docx thật '
                                     '(file .doc cũ: mở Word rồi Lưu thành .docx).'}), 400
        kiem = {k: v for k, v in kiem.items() if k != 'duong'}
        kiem['file'] = goc_ten
        if kiem['cach'] == 'mat':
            return jsonify({'error': 'File này không phải bản gốc tài liệu do app xuất (không còn kiểu đoạn '
                                     'TL-* lẫn dấu trang) — không tách được.', 'kiem': kiem}), 400
        if request.form.get('chi_kiem'):
            return jsonify({'kiem': kiem})
        kq = tach_ban(src, tmp)
        try:
            soat = soat_bo_ba(src, kq['hs'], kq['gv'], cong_thuc=False)
        except Exception as e:
            soat = [f'Không chạy được bộ soát: {e!r}']
        settings = get_settings()
        files, saved = [], []
        for b in ('hs', 'gv'):
            g = _tl_giao(kq[b], settings)
            files.append({'ban': b, 'ten_ban': _TL_TEN_BAN[b], 'name': g['name'],
                          'da_xoa': kq[b + '_bc']['da_xoa']})
            saved += [d for d in g['saved_to'] if d not in saved]
        return jsonify({'kiem': kiem, 'files': files, 'saved_to': saved, 'soat': soat,
                        'to_dap_an': kq['gv_bc'].get('to_dap_an') or {}})
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({'error': f'Lỗi tách bản: {e}'}), 500
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@app.route('/api/tailieu/tai/<path:name>', methods=['GET'])
def api_tailieu_tai(name):
    """Tải một file tài liệu vừa xuất / vừa tách (tên do 2 điểm cuối trên trả về)."""
    safe = os.path.basename(name)
    path = os.path.join(EXPORT_DIR, safe)
    if not safe.lower().endswith('.docx') or not os.path.isfile(path):
        return jsonify({'error': 'File không còn trên máy chủ'}), 404
    return send_file(path, as_attachment=True, download_name=safe, mimetype=_TL_DOCX)


# ── Đổi form chuyên đề Word sang mẫu "Lớp lý Thầy Tài" (tai_lieu.doi_form) — không gọi AI, chạy nền ──
import threading as _form_threading
_FORM_VIEC = {}                                             # id -> {'buoc', 'xong', 'loi' | 'kq', 'thu_muc'}
_FORM_KHOA = _form_threading.Lock()                         # mỗi lúc một việc dùng Word


def _form_chay(vid: str, src: str, ten: str, kw: dict):
    v = _FORM_VIEC[vid]
    try:
        with _FORM_KHOA:
            from tai_lieu.doi_form import doi_form
            from tai_lieu.xem_trang import ghep_anh
            bc = doi_form(src, v['thu_muc'], ten=ten, bao=lambda b: v.update(buoc=b), **kw)
            v['buoc'] = 'Đang ghép ảnh xem nhanh'
            files, saved, settings = [], [], get_settings()
            for k in ('pdf', 'docx'):
                if not bc[k]:
                    continue
                luu = [(d, t) for _, d in _save_dirs(settings) if (t := _copy_new(bc[k], d))]
                files.append({'loai': k, 'name': luu[0][1] if luu else os.path.basename(bc[k]), 'duong': bc[k]})
                saved += [d for d, _ in luu if d not in saved]
            try:
                anh = [t for t in (ghep_anh(bc['pdf'], bc['can_xem'], v['thu_muc']).values() if bc['pdf'] else []) if t]
            except Exception as e:                          # ảnh chỉ để xem nhanh, file đã giao rồi
                print(f'[Đổi form] không ghép được ảnh xem nhanh: {e!r}')
                anh = []
        bo = {}
        for ly_do, chu in bc['da_bo']:
            bo.setdefault(ly_do, []).append(chu[:120])
        v['duong'] = {f['loai']: f.pop('duong') for f in files}
        v['kq'] = {k: bc[k] for k in ('khoi', 'so_trang_goc', 'so_trang', 'so_dong_ke', 'loi', 'ghi_chu', 'can_xem')}
        v['kq'].update(pham_vi=bc.get('pham_vi') or [], files=files, saved_to=saved, anh=[os.path.basename(a) for a in anh],
                       da_bo=[{'ly_do': k, 'n': len(x), 'chu': [c for c in x if c]} for k, x in bo.items()],
                       doc_san={k: (bc['doc_san'] or {}).get(k) for k in ('ok', 'loi', 'so_cau', 'so_cong_thuc', 'so_hinh', 'ghi_chu')})
    except (ValueError, OSError) as e:
        v['loi'] = str(e)
    except Exception as e:
        import traceback; traceback.print_exc()
        v['loi'] = f'Lỗi đổi form: {e}'
    finally:
        v['xong'] = True
        try:                                                # bản sao file Word của Thầy: xong việc thì xoá
            os.remove(src)
        except OSError:
            pass


@app.route('/api/doi-form', methods=['POST'])
def api_doi_form():
    """file .docx + trang ("1-28", trống = cả file) + khoi + hinh ("Minh họa 18=0.8; …") + word → {'id'}; hỏi tiến độ bằng id."""
    f = request.files.get('file')
    ten = os.path.basename((f.filename if f else '').replace('\\', '/'))
    if not ten.lower().endswith('.docx'):
        return jsonify({'error': 'Chỉ nhận file Word .docx (file .doc: mở bằng Word rồi Lưu thành .docx).'}), 400
    m = re.fullmatch(r'\s*(?:(\d{1,4})\s*(?:[-–—]\s*(\d{1,4}))?)?\s*', request.form.get('trang', ''))
    trang = m and m.group(1) and (int(m.group(1)), int(m.group(2) or m.group(1)))
    if m is None or (trang and not 1 <= trang[0] <= trang[1]):
        return jsonify({'error': 'Ô Trang ghi dạng 1-28 (để trống là cả file).'}), 400
    hinh = {}
    for x in filter(str.strip, re.split(r'[;\n]', request.form.get('hinh', ''))):
        h = re.fullmatch(r'\s*(.+?)\s*=\s*(\d+(?:[.,]\d+)?)\s*', x)
        if not h or not .2 <= float(h.group(2).replace(',', '.')) <= 2:
            return jsonify({'error': f'Ô thu nhỏ hình ghi dạng "Minh họa 18 = 0,8" (từ 0,2 đến 2): "{x.strip()}"'}), 400
        hinh[h.group(1)] = float(h.group(2).replace(',', '.'))
    vid = uuid.uuid4().hex[:12]
    thu_muc = os.path.join(UPLOAD_DIR, 'p2w', 'form_' + vid)        # nằm trong p2w: tự dọn sau 7 ngày
    os.makedirs(thu_muc)
    src = os.path.join(thu_muc, 'goc.docx')
    f.save(src)
    goc = re.sub(r'[\\/:*?"<>|]', '', os.path.splitext(ten)[0]).strip() or 'Tài liệu'
    khoi = request.form.get('khoi', '')
    kw = {'trang': trang or None, 'hinh': hinh or None, 'luu_word': request.form.get('word') == '1',
          'khoi': int(khoi) if khoi in ('10', '11', '12') else _khoi_trong_ten(goc)}
    for k in [k for k, v in _FORM_VIEC.items() if v['xong']][:-20]:
        _FORM_VIEC.pop(k, None)
    _FORM_VIEC[vid] = {'buoc': 'Đang chờ việc trước xong' if _FORM_KHOA.locked() else 'Bắt đầu', 'xong': False, 'thu_muc': thu_muc}
    ten_ra = goc + (f' - trang {trang[0]}-{trang[1]}' if trang else '') + ' (Lớp lý Thầy Tài)'
    _form_threading.Thread(target=_form_chay, args=(vid, src, ten_ra, kw), daemon=True).start()
    return jsonify({'id': vid})


def _khoi_trong_ten(ten: str):
    from tai_lieu.doi_form import _doan_khoi
    return _doan_khoi(ten, '')


@app.route('/api/doi-form/<vid>', methods=['GET'])
def api_doi_form_xem(vid):
    v = _FORM_VIEC.get(vid)
    if not v:
        return jsonify({'error': 'Không thấy việc này nữa (app đã khởi động lại). Thầy bấm Đổi form lần nữa.'}), 404
    return jsonify({k: v[k] for k in ('buoc', 'xong', 'loi', 'kq') if k in v})


@app.route('/api/doi-form/<vid>/<loai>', methods=['GET'])
def api_doi_form_tai(vid, loai):
    """loai = pdf | docx (file đã dựng) hoặc tong.png | can-xem.png (ảnh xem nhanh)."""
    v = _FORM_VIEC.get(vid) or {}
    duong = os.path.join(v['thu_muc'], loai) if v and loai in ('tong.png', 'can-xem.png') else (v.get('duong') or {}).get(loai)
    if not duong or not os.path.isfile(duong):
        return jsonify({'error': 'File không còn trên máy chủ'}), 404
    ten = next((f['name'] for f in v['kq']['files'] if f['loai'] == loai), loai) if v.get('kq') else loai
    return send_file(duong, as_attachment=loai in ('pdf', 'docx'), download_name=ten)


@app.route('/api/docx-images', methods=['POST'])
def api_docx_images():
    """Word bài tập → Word chỉ gồm 'Câu N.' + hình của câu đó (đã làm nét).
    Chạy đồng bộ: không gọi AI nặng, chỉ 1 lần hỏi AI gán số câu."""
    if 'file' not in request.files:
        return jsonify({'error': 'Chưa chọn file'}), 400
    f = request.files['file']
    if not f.filename:
        return jsonify({'error': 'Chưa chọn file'}), 400
    if not f.filename.lower().endswith('.docx'):
        return jsonify({'error': 'Chỉ nhận file Word (.docx). '
                                 'File .doc cũ hãy mở Word và Lưu thành .docx.'}), 400

    level = (request.form.get('level') or 'manh').strip()
    base = os.path.splitext(os.path.basename(f.filename))[0]
    safe = ''.join(c for c in base if c.isalnum() or c in ' _-').strip()[:50] or 'BaiTap'

    tmp_path = os.path.join(UPLOAD_DIR, f'{uuid.uuid4().hex[:8]}.docx')
    out_name = f'{safe}_HinhTheoCau.docx'
    out_path = os.path.join(EXPORT_DIR, out_name)
    f.save(tmp_path)
    try:
        s = get_settings()
        from core.docx_images import extract_question_images
        stats = extract_question_images(
            tmp_path, out_path, title=f'HÌNH BÀI TẬP — {base}',
            level=level,
            gemini_key=gemini_keys.joined(s) if check_internet() else '',
            niner_url=s.get('niner_router_url', ''),
            niner_key=s.get('niner_router_key', ''))
        stats['saved_to'] = copy_to_destinations(out_path, s)
        stats['filename'] = out_name
        return jsonify(stats)
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({'error': f'Lỗi xử lý file: {e}'}), 500
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


@app.route('/api/docx-images/result/<path:name>', methods=['GET'])
def api_docx_images_result(name):
    """Tải file kết quả (tên do endpoint trên trả về)."""
    safe = os.path.basename(name)
    path = os.path.join(EXPORT_DIR, safe)
    if not os.path.exists(path):
        return jsonify({'error': 'File không còn trên máy chủ'}), 404
    return send_file(path, as_attachment=True, download_name=safe,
                     mimetype='application/vnd.openxmlformats-officedocument'
                              '.wordprocessingml.document')


@app.route('/api/export/answer_table', methods=['POST'])
def api_export_answer_table():
    data = request.get_json()
    if not data or 'document' not in data:
        return jsonify({'error': 'Thiếu dữ liệu'}), 400
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

    doc = Document.from_dict(data['document'])
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Bảng đáp án'

    hdr_font  = Font(name='Times New Roman', bold=True, size=12)
    body_font = Font(name='Times New Roman', size=11)
    hdr_fill  = PatternFill('solid', fgColor='0F3D8E')
    hdr_color = Font(name='Times New Roman', bold=True, size=12, color='FFFFFF')
    thin = Side(style='thin')
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.append(['STT', 'Câu', 'Nội dung câu hỏi (tóm tắt)', 'Đáp án'])
    for cell in ws[1]:
        cell.font = hdr_color
        cell.fill = hdr_fill
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = border

    ws.column_dimensions['A'].width = 6
    ws.column_dimensions['B'].width = 8
    ws.column_dimensions['C'].width = 60
    ws.column_dimensions['D'].width = 15

    stt = 1
    for section in doc.sections:
        if section.questions:
            ws.append([section.label or section.type])
            ws[ws.max_row][0].font = Font(name='Times New Roman', bold=True, size=11,
                                           color='0F3D8E')
        for q in section.questions:
            short_text = q.text[:80] + ('...' if len(q.text) > 80 else '')
            answer = q.correct_answer or (q.ai_solution[:60] if q.ai_solution else '')
            row = [stt, f'Câu {q.number}', short_text, answer]
            ws.append(row)
            for cell in ws[ws.max_row]:
                cell.font = body_font
                cell.border = border
                cell.alignment = Alignment(wrap_text=True, vertical='top')
            stt += 1

    settings = get_settings()
    safe_title = _ten_ngan(doc.title)
    out_path = os.path.join(EXPORT_DIR, f'BangDapAn_{safe_title}.xlsx')
    wb.save(out_path)
    return send_export(out_path, settings, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


# ── PDF → Word (Marker + Pandoc) ─────────────────────────────────
# Convert PDF (kể cả scan) sang DOCX, giữ công thức thành Word Equation.
# An toàn RAM: 1 hàng đợi toàn cục + 1 worker tuần tự (mỗi Marker ~11GB RAM)
# nên KHÔNG bao giờ chạy 2 file song song.

import threading as _threading
import queue as _queue

_p2w_jobs = {}                 # job_id -> {files: [...], created}
_p2w_queue = _queue.Queue()    # (job_id, file_index)
_p2w_lock = _threading.Lock()
_p2w_worker_started = False


def _p2w_worker_loop():
    from core.pdf_to_word import convert_pdf_to_word, convert_pdf_to_markdown
    while True:
        job_id, idx = _p2w_queue.get()
        try:
            job = _p2w_jobs.get(job_id)
            if not job:
                continue
            # Tra theo field 'index' (KHÔNG theo vị trí list): file không phải
            # PDF bị bỏ qua lúc build items nên index có thể vượt len(files) —
            # truy cập theo vị trí từng gây IndexError giết chết worker.
            item = next((it for it in job['files'] if it['index'] == idx), None)
            if item is None:
                continue
            item['status'] = 'processing'

            def _cb(stage, msg, _item=item):
                _item['stage'] = stage
                _item['message'] = msg

            try:
                settings = get_settings()
                claude_read.set_mode(settings)
                n_claude, t_bd = claude_read.count('pdf'), time.time()
                out_path = os.path.join(EXPORT_DIR, item['out_name'])
                if job.get('output') == 'markdown':
                    # OCR Gemini → Markdown sạch cho NotebookLM
                    result = convert_pdf_to_markdown(
                        item['src_path'], out_md=out_path,
                        page_range=job.get('page_range'),
                        gemini_api_key=gemini_keys.joined(settings, claude=True),
                        niner_url=settings.get('niner_router_url', 'http://127.0.0.1:20128/v1'),
                        niner_key=settings.get('niner_router_key', ''),
                        progress_cb=_cb)
                    saved = copy_to_destinations(result['md_path'], settings)
                    fp = result.get('failed_pages') or []
                    item['status'] = 'done'
                    item['seconds'] = result['seconds']
                    item['ocr_used'] = True
                    item['detect'] = None
                    item['saved_to'] = saved
                    item['message'] = (f"Xong sau {result['seconds']}s"
                                       if not fp
                                       else f"Xong sau {result['seconds']}s — {len(fp)} trang lỗi: {fp}")
                else:
                    result = convert_pdf_to_word(
                        item['src_path'], out_docx=out_path,
                        ocr_mode=job.get('ocr_mode', 'auto'),
                        method=job.get('method', 'auto'),
                        gemini_api_key=gemini_keys.joined(settings, claude=True),
                        page_range=job.get('page_range'),
                        niner_url=settings.get('niner_router_url', 'http://127.0.0.1:20128/v1'),
                        niner_key=settings.get('niner_router_key', ''),
                        progress_cb=_cb)
                    # Copy sang Downloads/OneDrive/GDrive
                    saved = copy_to_destinations(result['docx_path'], settings)
                    fp = result.get('failed_pages') or []
                    scan = result.get('scan_pages') or []
                    item['status'] = 'done'
                    item['seconds'] = result['seconds']
                    item['ocr_used'] = result['ocr_used']
                    item['detect'] = result['detect']
                    item['saved_to'] = saved
                    item['failed_pages'] = fp
                    item['scan_pages'] = scan
                    item['truncated_pages'] = result.get('truncated_pages') or []
                    item['review'] = result.get('review') or []   # chỗ cần Thầy xem lại
                    item['message'] = (
                        f"Xong sau {result['seconds']}s" if not fp
                        else f"Xong sau {result['seconds']}s — {len(fp)} trang "
                             f"không đọc được: {fp}")
                n_claude = claude_read.count('pdf') - n_claude
                if n_claude:
                    ly_do = claude_read.ly_do(t_bd)
                    item['tinh_tien'] = (f"{n_claude} lượt đọc bằng khóa Claude, có tính tiền "
                                         f"({ly_do[0].lower() + ly_do[1:]})")
            except Exception as e:
                item['status'] = 'error'
                item['error'] = str(e)
                item['message'] = f"Lỗi: {str(e)[:200]}"
        except Exception as e:
            # Worker là thread duy nhất — tuyệt đối không để chết: nếu chết,
            # mọi job PDF→Word sau đó kẹt "Đang chờ" cho tới khi restart app.
            print(f'[P2W worker] Lỗi ngoài dự kiến (job {job_id}, idx {idx}): {e}', flush=True)
        finally:
            _p2w_queue.task_done()


def _ensure_p2w_worker():
    global _p2w_worker_started
    with _p2w_lock:
        if not _p2w_worker_started:
            t = _threading.Thread(target=_p2w_worker_loop, daemon=True)
            t.start()
            _p2w_worker_started = True


@app.route('/api/pdf-to-word/ready')
def api_p2w_ready():
    """UI gọi để biết Marker/Pandoc đã cài chưa."""
    from core.pdf_to_word import readiness
    return jsonify(readiness())


@app.route('/api/pdf-to-word', methods=['POST'])
def api_pdf_to_word():
    """Nhận 1 hoặc nhiều file PDF → xếp hàng convert nền. Trả job_id."""
    files = request.files.getlist('files') or (
        [request.files['file']] if 'file' in request.files else [])
    if not files:
        return jsonify({'error': 'Không có file'}), 400

    output = request.form.get('output', 'word')   # 'word' (mặc định) | 'markdown'
    from core.pdf_to_word import readiness, find_pandoc, odl_available, marker_available

    if output == 'markdown':
        # OCR Gemini → Markdown cho NotebookLM: không cần Pandoc/Marker, cần internet + key
        if not check_internet():
            return jsonify({'error': 'Không có kết nối internet — OCR Gemini cần mạng.'}), 503
        s = get_settings()
        if not gemini_keys.joined(s, claude=True) and not s.get('niner_router_key'):
            return jsonify({'error': 'Cần API key Gemini hoặc 9Router để OCR. Vào Cài đặt → AI.'}), 400
        method = 'gemini'
    else:
        if not find_pandoc():
            return jsonify({'error': 'Chưa cài Pandoc.'}), 503
        method = request.form.get('method', 'auto')
        if method in ('odl', 'auto') and not odl_available():
            method = 'marker'
        if method == 'marker' and not marker_available():
            return jsonify({'error': 'Chưa cài Marker và OpenDataLoader. Cần cài ít nhất một trong hai.'}), 503

    ocr_mode = request.form.get('ocr_mode', 'auto')
    page_range = request.form.get('page_range', '').strip() or None
    ext = 'md' if output == 'markdown' else 'docx'
    job_id = uuid.uuid4().hex
    job_dir = os.path.join(UPLOAD_DIR, 'p2w', job_id)
    os.makedirs(job_dir, exist_ok=True)

    items = []
    for i, f in enumerate(files):
        if not f.filename or not f.filename.lower().endswith('.pdf'):
            continue
        src_name = os.path.basename(f.filename)
        src_path = os.path.join(job_dir, f'{i}.pdf')
        f.save(src_path)
        safe = ''.join(c for c in os.path.splitext(src_name)[0]
                       if c.isalnum() or c in ' _-').strip()[:80] or 'TaiLieu'
        items.append({
            'index': i, 'name': src_name, 'src_path': src_path,
            'out_name': f'{safe}.{ext}', 'status': 'pending',
            'stage': '', 'message': 'Đang chờ…',
        })

    if not items:
        return jsonify({'error': 'Không có file PDF hợp lệ'}), 400

    # Sách scan lớn → hỏi trước (thời gian dự kiến + gợi ý chia dải 50 trang),
    # trừ khi thầy đã chọn "Vẫn chuyển cả file" (allow_large=1).
    if output == 'word' and request.form.get('allow_large') != '1':
        from core.pdf_to_word import scan_size_check
        warns = []
        for it in items:
            chk = scan_size_check(it['src_path'], page_range)
            if chk.get('large'):
                warns.append({'name': it['name'], **chk})
        if warns:
            shutil.rmtree(job_dir, ignore_errors=True)
            return jsonify({'needs_confirm': True, 'warnings': warns})

    # Dọn entry job cũ hơn 1 ngày (dict này sống suốt vòng đời app)
    cutoff = time.time() - 86400
    for jid in [j for j, jb in _p2w_jobs.items() if jb.get('created', 0) < cutoff]:
        _p2w_jobs.pop(jid, None)

    _p2w_jobs[job_id] = {'files': items, 'ocr_mode': ocr_mode, 'method': method,
                         'page_range': page_range, 'output': output,
                         'created': time.time()}
    _ensure_p2w_worker()
    for it in items:
        _p2w_queue.put((job_id, it['index']))

    return jsonify({'success': True, 'job_id': job_id,
                    'files': [{'index': it['index'], 'name': it['name'],
                               'status': it['status']} for it in items]})


@app.route('/api/pdf-to-word/status/<job_id>')
def api_pdf_to_word_status(job_id):
    job = _p2w_jobs.get(job_id)
    if not job:
        return jsonify({'error': 'Không tìm thấy job'}), 404
    files = [{
        'index': it['index'], 'name': it['name'], 'status': it['status'],
        'stage': it.get('stage', ''), 'message': it.get('message', ''),
        'seconds': it.get('seconds'), 'ocr_used': it.get('ocr_used'),
        'out_name': it['out_name'], 'error': it.get('error'),
        'failed_pages': it.get('failed_pages') or [],
        'review': it.get('review') or [],
        'scan_pages': it.get('scan_pages') or [],
        'tinh_tien': it.get('tinh_tien') or '',
    } for it in job['files']]
    all_done = all(it['status'] in ('done', 'error') for it in job['files'])
    return jsonify({'job_id': job_id, 'files': files, 'all_done': all_done})


@app.route('/api/pdf-to-word/result/<job_id>/<int:index>')
def api_pdf_to_word_result(job_id, index):
    job = _p2w_jobs.get(job_id)
    if not job:
        return jsonify({'error': 'Không tìm thấy job'}), 404
    item = next((it for it in job['files'] if it['index'] == index), None)
    if not item or item['status'] != 'done':
        return jsonify({'error': 'File chưa sẵn sàng'}), 404
    out_path = os.path.join(EXPORT_DIR, item['out_name'])
    if not os.path.exists(out_path):
        return jsonify({'error': 'File không tồn tại'}), 404
    if item['out_name'].lower().endswith('.md'):
        mime = 'text/markdown'
    else:
        mime = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    return send_file(out_path, as_attachment=True, download_name=item['out_name'],
                     mimetype=mime)


# ── Ảnh đã xử lý ──────────────────────────────────────────────────

@app.route('/api/images/<filename>')
def api_get_image(filename):
    return send_from_directory(os.path.join(UPLOAD_DIR, 'images'), filename)      # không tự ghép đường dẫn: tên có dấu \\ lùi được thư mục, lộ tệp cài đặt


@app.route('/api/images', methods=['POST'])
def api_upload_image():
    """Upload 1 ảnh (dán/chọn từ máy) → lưu vào uploads/images → trả về metadata
    để gắn vào q.images. Nhận multipart 'file' HOẶC JSON {data: 'data:image/png;base64,...'}."""
    import uuid as _uuid, base64 as _b64, io as _io
    from core.importer import sharpen_image
    img_bytes = None
    try:
        if 'file' in request.files:
            img_bytes = request.files['file'].read()
        else:
            data = request.get_json(silent=True) or {}
            raw = data.get('data', '')
            if ',' in raw:
                raw = raw.split(',', 1)[1]
            if raw:
                img_bytes = _b64.b64decode(raw)
    except Exception as e:
        return jsonify({'error': f'Không đọc được ảnh: {e}'}), 400
    if not img_bytes:
        return jsonify({'error': 'Không có dữ liệu ảnh'}), 400

    fname = f'paste_{_uuid.uuid4().hex[:8]}.png'
    sharpen_image(img_bytes, fname)
    w = h = 0
    try:
        from PIL import Image as _PILImage
        with _PILImage.open(_io.BytesIO(img_bytes)) as _im:
            w, h = _im.size
    except Exception:
        pass
    return jsonify({'filename': fname, 'width': w, 'height': h})


# ── Cài đặt ───────────────────────────────────────────────────────

@app.route('/api/settings', methods=['GET'])
def api_get_settings():
    s = get_settings()
    # Ẩn API key khi trả về (chỉ hiện nếu rỗng)
    masked = {k: ('***' if 'key' in k and v else v) for k, v in s.items()}
    return jsonify(masked)


@app.route('/api/settings', methods=['PUT'])
def api_update_settings():
    """Trường khóa để trống hoặc '***' = giữ khóa cũ; bỏ hẳn một khóa Gemini → ghi tên trường
    trong 'bo_khoa'."""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Không có dữ liệu'}), 400
    current = get_settings()
    filtered = {k: '' for k in (data.pop('bo_khoa', None) or []) if k in gemini_keys.KEY_FIELDS}
    for k, v in data.items():
        if 'key' in k:
            # Dán chèn vào ô đang hiện *** hoặc dán kèm khoảng trắng → chỉ giữ phần khóa
            v = str(v or '').replace('*', '').strip()
            if k in filtered or (not v and current.get(k)):
                continue
        filtered[k] = v
    update_settings(filtered)
    claude_read.reset_slow()
    gemini_keys.reset()        # khóa mới / đổi 9Router → quên "đang hết lượt", thử lại ngay
    model_chain.reset()
    return jsonify({'success': True})


def _test_gemini(key: str, so: int) -> dict:
    """Thử MỘT khóa Gemini: lần lượt config.GEMINI_DIRECT_MODELS tới khi có model trả lời.
    'dung' = Google nhận khóa này (kể cả khi đang hết lượt / quá tải)."""
    gemini_keys.reset(key)
    model_chain.reset()        # PDF→Word đang bỏ qua model này vì khóa cũ hết lượt → thử lại ngay
    first = None
    for mdl in config.GEMINI_DIRECT_MODELS:
        try:
            gemini_keys.generate(key, mdl, 'Trả lời đúng 1 từ: Vật lý', timeout=40, pauses=())
        except Exception as e:
            first = first or e
            if gemini_keys.next_model_may_work(e):
                continue
            break
        if first is None:
            return {'ok': True, 'dung': True, 'message': f'Khóa {so} chạy tốt ({mdl}).'}
        return {'ok': True, 'dung': True, 'message': f'Khóa {so} chạy được, nhưng {config.GEMINI_DIRECT_MODELS[0]} '
                                                     f'đang bận hoặc hết lượt nên app tạm dùng {mdl}.'}
    mdl = config.GEMINI_DIRECT_MODELS[0]
    if gemini_keys.overloaded(first) and gemini_keys.accepted(key, mdl):
        return {'ok': True, 'dung': True, 'message': f'Khóa {so} đúng. Google đang quá tải {mdl} nên lúc này '
                                                     'trả lời chậm.'}
    return {'ok': False, 'dung': gemini_keys.key_ok(first),
            'message': f'Khóa {so}: {gemini_keys.explain(first, key)}'}


@app.route('/api/settings/test-ai', methods=['POST'])
def api_test_ai():
    data = request.get_json() or {}
    api_type = data.get('type', 'gemini')
    api_key  = str(data.get('key') or '').replace('*', '').strip()
    _key_field = {'gemini': 'gemini_api_key', 'claude': 'claude_api_key',
                  'niner': 'niner_router_key'}.get(api_type)
    if api_type == 'gemini' and data.get('field') in gemini_keys.KEY_FIELDS:
        _key_field = data['field']
    # Nếu ô key đang bị che (***) hoặc trống → dùng key đã lưu trong cài đặt
    moi = bool(api_key)
    if not api_key and _key_field:
        api_key = get_settings().get(_key_field, '') or ''

    def _luu(kq: dict, dung: bool) -> dict:
        """Khóa vừa dán mà đúng thì lưu luôn: 25/12/2026 Thầy bấm Kiểm tra thấy chạy tốt rồi thôi,
        không bấm Lưu, khóa thứ hai không được ghi."""
        if not (moi and dung and data.get('luu')):
            return kq
        trung = [i + 1 for i, f in enumerate(gemini_keys.KEY_FIELDS)
                 if api_type == 'gemini' and f != _key_field and get_settings().get(f) == api_key]
        if trung:
            return {**kq, 'ok': False, 'message': f'Khóa này trùng với Khóa {trung[0]}, app chỉ tính là một khóa. '
                                                  'Thầy dán khóa của tài khoản khác.'}
        update_settings({_key_field: api_key})
        gemini_keys.reset()
        return {**kq, 'da_luu': True, 'message': kq['message'] + ' Đã lưu.'}
    if not api_key:
        return jsonify({'ok': False, 'message': 'API key trống'})
    if not check_internet():
        return jsonify({'ok': False, 'message': 'Không có kết nối internet'})
    try:
        if api_type == 'gemini':
            kq = _test_gemini(api_key, gemini_keys.KEY_FIELDS.index(_key_field) + 1)
            return jsonify(_luu(kq, kq.pop('dung')))
        elif api_type == 'claude':
            import anthropic
            c = anthropic.Anthropic(api_key=api_key)
            from core.ai_solver import claude_text
            # Model 5.x suy nghĩ trước khi trả lời → chừa chỗ, 10 token là không ra chữ nào
            msg = c.messages.create(model=config.CLAUDE_MODEL_FAST, max_tokens=1024,
                                    messages=[{'role': 'user', 'content': 'Trả lời 1 từ: Vật lý'}])
            return jsonify(_luu({'ok': True, 'message': f'Khóa Claude chạy tốt ({config.CLAUDE_MODEL_FAST}).'},
                                bool(claude_text(msg)) and api_key.startswith('sk-ant')))
        elif api_type == 'niner':
            import requests as req, re as _re
            base_url = data.get('url', 'http://localhost:20128/v1')
            model    = data.get('model', config.VISION_MODELS[0])
            r = req.post(f'{base_url}/chat/completions',
                headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'},
                json={'model': model,
                      'messages': [{'role': 'user', 'content': 'Trả lời 1 từ: Vật lý'}],
                      'max_tokens': 2000, 'stream': False},
                timeout=60)
            if r.status_code == 200:
                raw = r.text.strip()
                if raw.startswith('data:'):
                    # SSE format — collect chunks
                    parts = []
                    for line in raw.splitlines():
                        line = line.strip()
                        if not line.startswith('data:'):
                            continue
                        d = line[5:].strip()
                        if d == '[DONE]':
                            break
                        try:
                            parts.append(json.loads(d)['choices'][0]['delta'].get('content', ''))
                        except Exception:
                            pass
                    msg = ''.join(parts).strip()
                else:
                    msg = json.loads(raw)['choices'][0]['message']['content']
                model_chain.reset()    # thôi nhớ "9Router đang tắt"
                return jsonify({'ok': True, 'message': f'9Router OK ({model}): {msg.strip()[:50]}'})
            return jsonify({'ok': False, 'message': f'Lỗi {r.status_code}: {r.text[:100]}'})
    except Exception as e:
        msg = str(e)
        if api_type == 'claude' and 'credit balance' in msg:
            msg = 'Khóa Claude đúng nhưng tài khoản hết tiền. Thầy nạp thêm ở console.anthropic.com.'
        elif api_type == 'claude' and ('x-api-key' in msg or 'authentication' in msg):
            msg = 'Anthropic không nhận khóa này. Thầy kiểm lại đã dán đủ ký tự chưa.'
        return jsonify({'ok': False, 'message': msg})


@app.route('/api/status', methods=['GET'])
def api_status():
    return jsonify({'online': check_internet(), 'version': '1.0'})


# ── Upload logo ───────────────────────────────────────────────────

@app.route('/api/settings/logo', methods=['POST'])
def api_upload_logo():
    if 'logo' not in request.files:
        return jsonify({'error': 'Không có file'}), 400
    f = request.files['logo']
    ext = f.filename.rsplit('.', 1)[-1].lower() if '.' in f.filename else 'png'
    if ext not in ('png', 'jpg', 'jpeg'):
        return jsonify({'error': 'Chỉ chấp nhận PNG hoặc JPG'}), 400
    # Lưu đè vào static/logo.png
    logo_path = os.path.join(os.path.dirname(__file__), 'static', 'logo.png')
    f.save(logo_path)
    return jsonify({'success': True})


if __name__ == '__main__':
    import webbrowser, threading
    def open_browser():
        import time; time.sleep(1.2)
        webbrowser.open('http://localhost:5000')
    threading.Thread(target=open_browser, daemon=True).start()
    # tài khoản 9Router bị cấm thì nhớ qua lần khởi động lại (chỉ khi mở app, không phải lúc chạy bộ kiểm tra)
    model_chain.remember_in(os.path.join(config.DATA_DIR, '9router_bi_cam.json'))
    print('=' * 55)
    print('  Ứng dụng Soạn Tài Liệu Vật Lý đang chạy...')
    print('  Truy cập: http://localhost:5000')
    print('  Nhấn Ctrl+C để tắt.')
    print('=' * 55)
    app.run(host='127.0.0.1', port=5000, debug=False)
