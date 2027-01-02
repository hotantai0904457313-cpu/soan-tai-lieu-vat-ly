/**
 * app.js — Logic frontend ứng dụng Soạn Tài Liệu Vật Lý
 */

// ── State ─────────────────────────────────────────────────────────
const state = {
  currentDoc: null,      // Document dict hiện tại
  savedDocId: null,      // ID đã lưu trong DB
  isOnline: true,
  isSidebarOpen: false,
  showAllSolutions: true,
  isAIPanelOpen: true,
  hasUnsavedChanges: false,
  sidebarGradeFilter: null,  // null = tất cả
};

// ── KaTeX render helper ───────────────────────────────────────────
function rerenderMath(el) {
  if (!el || typeof renderMathInElement === 'undefined') return;
  renderMathInElement(el, {
    delimiters: [{ left: '$', right: '$', display: false }],
    throwOnError: false,
    strict: false,
  });
}

// ── DOM ───────────────────────────────────────────────────────────
const $ = id => document.getElementById(id);
const el = (tag, cls, html) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (html !== undefined) e.innerHTML = html;
  return e;
};
// Biểu tượng nét của app (static/icons.svg). ic('luu') → chuỗi <svg> để gán vào innerHTML.
function ic(name, extra) {
  return '<svg class="ic' + (extra ? ' ' + extra : '') + '" aria-hidden="true"><use href="/static/icons.svg#i-' + name + '"></use></svg>';
}

// ── Init ──────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  checkStatus();
  setInterval(checkStatus, 30000);
  loadDocumentList();
  buildMathPanel?.();
  // Disable "Thông tin" khi chưa có tài liệu
  const btnInfo = $('btn-doc-info');
  if (btnInfo) btnInfo.disabled = true;
  // Đóng bảng Công cụ của cột trái khi bấm ra ngoài / nhấn Esc
  document.addEventListener('click', (e) => {
    if (!e.target.closest('#rail-menu') && !e.target.closest('#rail-cong-cu')) closeRailMenu();
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeRailMenu(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'F6' && ctxJump()) e.preventDefault(); });
  updateTopbarDoc();
  // File gốc mặc định ẩn; Thầy đã mở ở lần trước thì mở lại
  try { if (localStorage.getItem('file_goc_mo') === '1') toggleLeftPanel(); } catch { /* bỏ qua */ }
  try { if (localStorage.getItem('ngan_phai_an') === '1') ctxToggle(false); } catch { /* bỏ qua */ }
  // Thanh định dạng chỉ "sáng" khi con trỏ đang ở trong một ô chữ
  document.addEventListener('focusin', ctxFormatState);
  document.addEventListener('focusout', () => setTimeout(ctxFormatState, 0));
});

// Chặn đóng tab / F5 khi còn thay đổi chưa lưu
window.addEventListener('beforeunload', (e) => {
  if (state.hasUnsavedChanges) {
    e.preventDefault();
    e.returnValue = '';
  }
});

// Hỏi xác nhận trước khi bỏ các thay đổi chưa lưu (mở/nhập tài liệu khác)
function confirmDiscardChanges() {
  if (!state.hasUnsavedChanges) return true;
  return confirm('Tài liệu đang có thay đổi CHƯA LƯU.\nTiếp tục sẽ mất các thay đổi này — vẫn tiếp tục?');
}

// ── Kiểm tra kết nối ─────────────────────────────────────────────
async function checkStatus() {
  try {
    const r = await fetch('/api/status');
    const data = await r.json();
    state.isOnline = data.online;
  } catch {
    state.isOnline = false;
  }
  const dot  = $('status-dot');
  const text = $('status-text');
  if (dot) dot.className = 'status-dot' + (state.isOnline ? '' : ' offline');
  if (text) text.textContent = state.isOnline ? 'Trực tuyến' : 'Ngoại tuyến';

  // Disable AI buttons khi offline
  document.querySelectorAll('.ai-btn').forEach(btn => {
    btn.disabled = !state.isOnline;
    btn.title = state.isOnline ? '' : 'Không có kết nối internet';
  });
}

// ── Toast ─────────────────────────────────────────────────────────
function showToast(msg, type = 'info', duration = 3000) {
  const container = $('toast-container');
  const icon = { success: 'duyet', error: 'canh-bao', warning: 'canh-bao' }[type] || 'thong-tin';
  const toast = el('div', `toast ${type}`, ic(icon) + '<span></span>');
  toast.lastChild.textContent = String(msg === undefined || msg === null ? '' : msg);   // chữ thuần: tên file / lỗi máy chủ có < & không thành HTML
  toast.setAttribute('role', type === 'error' ? 'alert' : 'status');
  container.appendChild(toast);
  setTimeout(() => toast.remove(), duration);
}

// Chữ trạng thái máy chủ gửi về có thể kèm emoji (⏳, ⚠️…) — app đã có biểu tượng riêng nên bỏ khi hiện
const boEmoji = t => String(t || '').replace(/[\u231A-\u23FF\u2600-\u27BF\u{1F000}-\u{1FAFF}]\uFE0F?\s*/gu, '');

// ── Loading overlay ───────────────────────────────────────────────
// dung: hàm chạy khi Thầy bấm Dừng (việc lâu); không truyền thì không có nút
function showLoading(text = 'Đang xử lý...', dung = null) {
  $('loading-overlay').classList.add('show');
  $('loading-text').textContent = text;
  const b = $('loading-dung');
  if (b) { b.hidden = !dung; b.onclick = dung; }
}
function hideLoading() {
  $('loading-overlay').classList.remove('show');
}

// ── Import file — 3 loại riêng biệt ─────────────────────────────
function triggerImportImg()  { $('file-img').click(); }
function triggerImportPdf()  { $('file-pdf').click(); }
function triggerImportWord() { $('file-word').click(); }
// Nút "Nhập đề" ở cột trái: một ô chọn file, tự nhận ảnh / PDF / Word theo đuôi file
function triggerImportAny()  { $('file-any').click(); }

// Màn hình bắt đầu: kéo-thả một file Word / PDF / ảnh vào để nhập
function startDragOver(e) { e.preventDefault(); e.currentTarget.classList.add('drag'); }
function startDragLeave(e) { if (!e.currentTarget.contains(e.relatedTarget)) e.currentTarget.classList.remove('drag'); }
async function startDrop(e) {
  e.preventDefault();
  e.currentTarget.classList.remove('drag');
  const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
  if (!file) return;
  const kind = fileKind(file);
  if (!kind) { showToast('Không nhận ra loại file. Nhập đề nhận Word (.docx), PDF và ảnh (JPG, PNG…).', 'warning', 5000); return; }
  await beginImport(file, kind);
}
function openLibrary() { if (!state.isSidebarOpen) toggleSidebar(); }

function fileKind(file) {
  const name = (file.name || '').toLowerCase();
  if (name.endsWith('.pdf') || file.type === 'application/pdf') return 'pdf';
  if (/\.(docx|doc)$/.test(name)) return 'word';
  if ((file.type || '').startsWith('image/') || /\.(jpe?g|png|gif|webp|tiff?|bmp)$/.test(name)) return 'image';
  return '';
}

async function onFileSelectedAuto(input) {
  const file = input.files[0];
  if (!file) return;
  const kind = fileKind(file);
  if (!kind) {
    input.value = '';
    showToast('Không nhận ra loại file. Nhập đề nhận Word (.docx), PDF và ảnh (JPG, PNG…).', 'warning', 5000);
    return;
  }
  await onFileSelectedAny(input, kind);
}

let pendingPdfFile = null;   // file PDF / Word đang chờ chọn trang
let pendingPdfTong = 0;      // số trang của file đó; 0: chưa biết (Word chỉ biết sau khi đổi sang PDF)

async function onFileSelectedAny(input, fileType) {
  const file = input.files[0];
  if (!file) return;
  input.value = '';
  await beginImport(file, fileType);
}

// Bắt đầu nhập một file đã biết loại (từ ô chọn file hoặc kéo-thả ở màn hình bắt đầu)
async function beginImport(file, fileType) {
  if (fileType !== 'pdf' && fileType !== 'word') return handleFileImport(file, fileType);
  // PDF, Word → hỏi trang trước: tài liệu nhiều bài mà chỉ cần một bài thì khỏi đọc cả tệp
  pendingPdfFile = file;
  pendingPdfTong = 0;
  $('import-page-fname').textContent = file.name;
  $('import-page-tong').textContent = '';
  $('import-pages').value = '';
  importXetTrang();
  $('import-page-modal').classList.add('show');
  $('import-pages').focus();
  if (fileType === 'word') return;
  const fd = new FormData();
  fd.append('file', file);
  let n = 0;
  try { n = (await (await fetch('/api/import/so-trang', { method: 'POST', body: fd })).json()).so_trang || 0; } catch { /* không đếm được thì Thầy vẫn gõ được, máy chủ xét sau */ }
  if (pendingPdfFile !== file || !n) return;          // Thầy đã đổi sang tệp khác, hoặc đã bấm nhập
  pendingPdfTong = n;
  $('import-page-tong').textContent = `tệp có ${n} trang`;
  const o = $('import-pages');
  if (!o.value) { o.value = n > 1 ? `1-${n}` : '1'; if (document.activeElement === o) o.select(); }
  importXetTrang();
}

// Dải trang Thầy gõ có dùng được không → câu báo lỗi, '' nếu được. Luật đầy đủ ở core/importer.dai_trang
function importLoiTrang(s, tong) {
  for (const m of s.toLowerCase().replace(/\s*(?:–|—|−|->|đến|tới)\s*/g, '-').split(/[,;]|(?<=\d)\s+(?=\d)/).filter(x => x.trim())) {
    const k = m.trim().match(/^(?:trang\s*)?(\d{1,5})(?:\s*-\s*(\d{1,5}))?$/);
    if (!k) return 'Thầy gõ số trang như 5-12 hoặc 1-3, 7.';
    const a = +k[1], b = +(k[2] || k[1]);
    if (a > b) return `Dải ${a}-${b} bị ngược, Thầy gõ trang nhỏ trước.`;
    if (a < 1 || (tong && b > tong)) return tong ? `Tệp có ${tong} trang, không có trang ${a < 1 || a > tong ? a : b}.` : 'Trang đầu tiên là trang 1.';
  }
  return '';
}

function importXetTrang() {
  const loi = importLoiTrang($('import-pages').value, pendingPdfTong), word = pendingPdfFile && fileKind(pendingPdfFile) === 'word', chu = $('import-page-chu');
  chu.classList.toggle('can', !!loi);
  chu.textContent = loi || 'Chỉ cần một bài thì gõ trang của bài đó, ví dụ 5-12 hoặc 1-3, 7. Để trống là nhập cả tệp.'
    + (word ? ' Với tệp Word, máy phải đổi sang PDF trước nên lâu hơn một chút.' : ' Ít trang thì đọc nhanh hơn.');
  $('import-page-nut').disabled = !!loi;
  return !loi;
}

async function confirmImportPdf() {
  const file = pendingPdfFile;
  if (!file) { closeModal('import-page-modal'); return; }
  if (!importXetTrang()) return;
  const trang = $('import-pages').value.trim();
  closeModal('import-page-modal');
  pendingPdfFile = null;
  await handleFileImport(file, fileKind(file), trang);
}

async function handleFileImport(file, fileType, pageRange = '') {
  if (!confirmDiscardChanges()) return;
  const loadingMessages = {
    image: 'AI đang nhận diện công thức từ ảnh...',
    pdf:   'AI đang đọc PDF và nhận diện công thức...',
    word:  'Pandoc + AI đang xử lý Word, giữ nguyên công thức...',
  };
  showLoading(loadingMessages[fileType] || 'Đang xử lý...');

  // Client-side JSZip extraction trước khi upload
  state.clientImages = null;
  if (fileType === 'word' && window.JSZip) {
    state.clientImages = await extractDocxImagesClientSide(file);
  }

  const formData = new FormData();
  formData.append('file', file);
  if (pageRange) formData.append('page_range', pageRange);
  // Màn chờ nói app đang làm tới đâu
  const maTienDo = 'n' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
  formData.append('ma_tien_do', maTienDo);
  const batDau = Date.now();
  let chuTienDo = loadingMessages[fileType] || 'Đang xử lý...';
  const hoiTienDo = setInterval(async () => {
    try {
      const t = await (await fetch('/api/import/tien-do/' + maTienDo)).json();
      if (t.chu) chuTienDo = t.chu;
    } catch { /* máy chủ bận: giữ chữ cũ */ }
    $('loading-text').textContent = `${chuTienDo} (${Math.round((Date.now() - batDau) / 1000)} giây)`;
  }, 1000);

  try {
    const r = await fetch('/api/import', { method: 'POST', body: formData });
    const data = await r.json();
    if (data.error) { showToast(data.error, 'error'); return; }

    // Máy chủ đặt tiêu đề theo tên file tạm (mã 32 ký tự) → thay bằng tên file Thầy vừa chọn
    if (/^[0-9a-f]{32}$/i.test(String(data.document.title || '').trim())) {
      data.document.title = (file.name || '').replace(/\.[^.]+$/, '').trim() || 'Tài liệu chưa đặt tên';
    }
    state.currentDoc   = data.document;
    state.savedDocId   = null;
    hideAIReview();
    state.originalFile = data.original_file || null;
    state.originalExt  = data.original_ext  || null;
    state.fileType     = fileType;

    renderOriginalPanel(file, data.document, data.original_file, data.original_ext);
    renderEditorPanel(data.document);

    const methodLabels = {
      pandoc_gemini: ' — Pandoc + AI (công thức giữ nguyên)',
      pandoc:        ' — Pandoc (công thức giữ nguyên)',
      vision:        ' — AI đọc ảnh',
      image_vision:  ' — AI nhận diện từ ảnh',
      doc_san:       ' — nội dung có sẵn trong PDF, không tốn lượt AI đọc',
      standard:      '',
    };
    const label = methodLabels[data.import_method] || '';
    const qc = countQuestions(data.document);
    // Lời giải, đáp án in sẵn trong tệp (core/giai_san.py)
    const coSan = [[data.so_loi_giai, 'lời giải'], [data.so_dap_an, 'đáp án']].filter(x => x[0]).map(x => x.join(' ')).join(', ');
    state.giaiSan = { doc: data.document, so: data.so_loi_giai || 0 };
    showToast(`Đã nhập: ${file.name}${qc ? ' (' + qc + ' câu)' : ''}${label}${coSan ? '. Lấy được ' + coSan + ' có sẵn trong tệp' : ''}`, 'success', coSan ? 8000 : 4000);
    if (data.import_warning) showToast(data.import_warning, 'warning', 15000);

    const btnInfo = $('btn-doc-info');
    if (btnInfo) btnInfo.disabled = false;
  } catch (e) {
    showToast('Lỗi kết nối server: ' + e.message, 'error');
  } finally {
    clearInterval(hoiTienDo);
    hideLoading();
  }
}

// ── Client-side image extraction từ DOCX (JSZip) ─────────────────
async function extractDocxImagesClientSide(file) {
  if (!window.JSZip) return null;
  try {
    const zip = await JSZip.loadAsync(file);
    const images = {};
    for (const [path, entry] of Object.entries(zip.files)) {
      if (path.startsWith('word/media/') && !entry.dir) {
        const blob = await entry.async('blob');
        images[path.replace('word/media/', '')] = URL.createObjectURL(blob);
      }
    }
    return Object.keys(images).length > 0 ? images : null;
  } catch { return null; }
}

function countQuestions(doc) {
  return (doc.sections || []).reduce((acc, s) => acc + (s.questions || []).length, 0);
}

// ── Render panel trái (file gốc) ──────────────────────────────────
function renderOriginalPanel(file, doc, originalFile, originalExt) {
  const body = $('original-body');
  body.innerHTML = '';

  // Ảnh trực tiếp (JPG/PNG/...) → hiển thị img
  const IMG_EXTS = ['jpg','jpeg','png','gif','webp','tiff','bmp'];
  if (originalFile && IMG_EXTS.includes(originalExt)) {
    body.style.cssText = 'overflow:auto;display:flex;align-items:center;justify-content:center;padding:12px;';
    const imgEl = document.createElement('img');
    imgEl.src = `/api/original/${encodeURIComponent(originalFile)}`;
    imgEl.style.cssText = 'max-width:100%;max-height:calc(100vh - 140px);object-fit:contain;border-radius:6px;box-shadow:0 2px 12px rgba(0,0,0,.15);cursor:zoom-in;';
    imgEl.onclick = () => zoomImage(imgEl.src);
    imgEl.title = 'Click để phóng to';
    body.appendChild(imgEl);
    return;
  }

  // PDF hoặc HTML (Pandoc+KaTeX) → iframe
  if (originalFile && (originalExt === 'pdf' || originalExt === 'html')) {
    body.style.cssText = 'padding:0;overflow:hidden;display:flex;flex-direction:column;';
    const iframe = document.createElement('iframe');
    iframe.src = `/api/original/${encodeURIComponent(originalFile)}`;
    iframe.style.cssText = 'width:100%;flex:1;min-height:500px;border:none;display:block;';
    iframe.title = doc.title || (file && file.name) || '';
    body.appendChild(iframe);
    // Hiển thị ảnh JSZip trích xuất (DOCX→HTML)
    if (state.clientImages && originalExt === 'html') {
      const imgBar = el('div', 'client-images-bar');
      imgBar.appendChild(el('span', '', ic('kep') + ' Ảnh trong file:'));
      Object.entries(state.clientImages).forEach(([name, url]) => {
        const thumb = document.createElement('img');
        thumb.src = url;
        thumb.title = name;
        thumb.onclick = () => zoomImage(url);
        imgBar.appendChild(thumb);
      });
      body.appendChild(imgBar);
    }
    // Hiển thị ảnh đã trích xuất từ PDF (server-side via PyMuPDF)
    if (originalExt === 'pdf') {
      const pdfImages = [];
      (doc.sections || []).forEach(sec =>
        (sec.questions || []).forEach(q =>
          (q.images || []).forEach(img => {
            if (img.filename && !pdfImages.includes(img.filename))
              pdfImages.push(img.filename);
          })
        )
      );
      if (pdfImages.length > 0) {
        const imgBar = el('div', 'client-images-bar');
        imgBar.appendChild(el('span', '', ic('kep') + ` Ảnh trong PDF (${pdfImages.length}):`));
        pdfImages.forEach(fname => {
          const thumb = document.createElement('img');
          thumb.src = `/api/images/${encodeURIComponent(fname)}`;
          thumb.title = 'Click để phóng to · ' + fname;
          thumb.onclick = () => zoomImage(thumb.src);
          imgBar.appendChild(thumb);
        });
        body.appendChild(imgBar);
      }
    }
    return;
  }

  // DOCX hoặc không có file gốc → render text như cũ
  body.style.cssText = '';
  const titleEl = el('h2', 'doc-title-display', doc.title || (file && file.name) || '');
  titleEl.style.cssText = 'font-family:var(--font-doc);font-size:15pt;font-weight:bold;color:var(--navy);margin-bottom:12px;padding-bottom:8px;border-bottom:2px solid var(--border)';
  body.appendChild(titleEl);

  (doc.sections || []).forEach(sec => {
    if (sec.label) {
      const hdr = el('div', 'section-header', sec.label);
      hdr.style.pointerEvents = 'none';
      body.appendChild(hdr);
    }
    if (sec.intro) {
      const intro = el('p', '', sec.intro);
      intro.style.cssText = 'margin-bottom:8px;font-family:var(--font-doc);font-size:var(--doc-fs);';
      body.appendChild(intro);
    }
    (sec.questions || []).forEach(q => {
      const card = el('div', 'question-card');
      card.style.pointerEvents = 'none';
      const head = el('div', 'question-head');
      head.innerHTML = `<div class="q-number">${q.number}</div><div class="q-text">${escHtml(q.text)}</div>`;
      card.appendChild(head);
      if (q.options && q.options.length) {
        const opts = el('div', 'q-options');
        q.options.forEach(o => opts.appendChild(el('div', 'q-option', escHtml(o))));
        card.appendChild(opts);
      }
      if (q.sub_items && q.sub_items.length) {
        const subs = el('div', 'q-subitems');
        q.sub_items.forEach(s => subs.appendChild(el('div', 'q-subitem', escHtml(s))));
        card.appendChild(subs);
      }
      body.appendChild(card);
    });
  });

  // Render LaTeX trong panel trái
  requestAnimationFrame(() => rerenderMath(body));

  // Scroll sync chỉ cho chế độ text — syncScroll là cùng 1 tham chiếu hàm nên
  // addEventListener lặp lại được trình duyệt tự khử trùng (không rò listener)
  $('editor-content').addEventListener('scroll', syncScroll, { passive: true });
}

function syncScroll() {
  const src = $('editor-content');
  const dst = $('original-body');
  if (!dst) return;
  const ratio = src.scrollTop / (src.scrollHeight - src.clientHeight || 1);
  dst.scrollTop = ratio * (dst.scrollHeight - dst.clientHeight);
}

// ── Render panel phải (editor) ────────────────────────────────────
// opts.preserveUnsaved: giữ nguyên cờ "chưa lưu" (khi vẽ lại giữa phiên chỉnh
// sửa, vd sau khi thêm ảnh) — chỉ reset cờ khi thực sự mở/nhập tài liệu mới.
// opts.preserveScroll: giữ vị trí cuộn hiện tại.
function renderEditorPanel(doc, opts = {}) {
  const content = $('editor-content');
  const prevScroll = opts.preserveScroll ? content.scrollTop : 0;
  content.innerHTML = '';

  // Cập nhật badge số câu
  const badge = $('q-count-badge');
  if (badge) badge.textContent = countQuestions(doc) + ' câu';

  if (!opts.preserveUnsaved) {
    state.hasUnsavedChanges = false;
    state.lastSavedAt = null;  // tài liệu khác → giờ lưu của tài liệu cũ không còn đúng
    state.selQid = null;       // tài liệu khác → bỏ câu đang chọn ở ngăn phải
    updateUnsavedIndicator();
    tlReset();                 // tài liệu khác → bỏ bản soát số dòng / mức độ của tài liệu cũ
  }
  updateDocInfoBadge();
  updateTopbarDoc();
  Promise.all([loadCurriculum(), nhanBai()]).then(updateScopeChip);   // chip phạm vi theo tài liệu đang mở

  // Bật nút "Thông tin" khi có tài liệu
  const btnInfo = $('btn-doc-info');
  if (btnInfo) btnInfo.disabled = false;

  // Tiêu đề
  const titleInput = el('input', 'doc-title-input');
  titleInput.type = 'text';
  titleInput.value = doc.title || 'Tài liệu mới';
  titleInput.placeholder = 'Tiêu đề tài liệu...';
  titleInput.addEventListener('input', () => {
    if (state.currentDoc) state.currentDoc.title = titleInput.value;
    markUnsaved();
  });
  content.appendChild(titleInput);

  (doc.sections || []).forEach((sec, secIdx) => {
    // Section header
    if (sec.label) {
      const hdr = el('div', 'section-header', escHtml(sec.label));
      hdr.contentEditable = 'true';
      hdr.addEventListener('input', () => {
        state.currentDoc.sections[secIdx].label = hdr.textContent;
      });
      content.appendChild(hdr);
    }

    // Theory block — giữ nguyên
    if (sec.is_theory && sec.intro) {
      const theory = el('div', 'theory-block');
      theory.innerHTML = `<div class="theory-badge">${ic('sach')} Lý thuyết (giữ nguyên)</div>${escHtml(sec.intro)}`;
      theory.querySelector('.theory-badge').style.pointerEvents = 'none';
      const textDiv = el('div');
      textDiv.contentEditable = 'false';
      textDiv.textContent = sec.intro;
      theory.addEventListener('dblclick', () => {
        showToast('Phần lý thuyết chỉ thay đổi khi bạn yêu cầu rõ ràng.', 'warning');
      });
      content.appendChild(theory);
    } else if (sec.intro) {
      const intro = el('div', 'sec-intro');
      intro.contentEditable = 'true';
      intro.textContent = sec.intro;
      intro.addEventListener('input', () => {
        state.currentDoc.sections[secIdx].intro = intro.textContent;
        markUnsaved();          // sửa lời dẫn phần cũng là thay đổi chưa lưu
      });
      content.appendChild(intro);
    }

    // Hình của lời dẫn / phần kiến thức (đứng trước câu đầu tiên, không thuộc câu nào)
    (sec.images || []).forEach(img => {
      const wrap = el('div');
      wrap.style.cssText = 'position:relative;display:inline-block;margin:4px 8px 8px 0;max-width:100%;';
      const imgEl = document.createElement('img');
      imgEl.src = `/api/images/${img.filename}`;
      imgEl.style.cssText = 'max-width:100%;border-radius:4px;cursor:zoom-in;display:block;';
      imgEl.addEventListener('click', () => zoomImage(imgEl.src));
      const del = el('button', '', ic('dong'));
      del.title = 'Xóa hình này'; del.setAttribute('aria-label', del.title);
      del.style.cssText = 'position:absolute;top:4px;right:4px;background:rgba(0,0,0,0.6);color:#fff;border:none;border-radius:50%;width:22px;height:22px;cursor:pointer;font-size:12px;padding:0;';
      del.addEventListener('click', (e) => {
        e.stopPropagation();
        const k = sec.images.indexOf(img);
        if (k >= 0) sec.images.splice(k, 1);
        markUnsaved();
        renderEditorPanel(state.currentDoc, { preserveUnsaved: true, preserveScroll: true });
      });
      wrap.appendChild(imgEl); wrap.appendChild(del);
      content.appendChild(wrap);
    });

    // Câu hỏi — câu ghép: khối dữ liệu chung đứng ngay trên câu đầu nhóm
    (sec.questions || []).forEach((q, qIdx) => {
      const g = q.group_id ? groupInfo(q) : null;
      if (g && g.leader === q) content.appendChild(buildSharedBlock(g));
      content.appendChild(buildQuestionCard(q, secIdx, qIdx));
    });

    // Phần chưa có câu nào (nhận diện làm rơi cả phần) → nút chèn câu đầu tiên
    if (!sec.is_theory && !(sec.questions || []).length) {
      const btnAdd = el('button', 'q-edit-btn section-add-q', ic('them') + ' Thêm câu vào phần này');
      btnAdd.addEventListener('click', () => insertQuestion(secIdx, 0, null));
      content.appendChild(btnAdd);
    }
  });

  // Nếu chưa có tài liệu, hiện empty state
  if (!doc.sections || doc.sections.length === 0) {
    content.appendChild(buildEmptyState());
  }

  // Render LaTeX sau khi build xong toàn bộ editor
  requestAnimationFrame(() => rerenderMath(content));

  // Khôi phục vị trí cuộn (tránh nhảy về đầu trang khi vẽ lại giữa phiên sửa)
  if (opts.preserveScroll) content.scrollTop = prevScroll;
  ctxRender();               // ngăn phải: chọn lại câu đang chọn (thẻ vừa được dựng lại)

  // Ô số dòng + mức độ trên thẻ câu: vẽ ngay bằng bản soát đang có, rồi soát lại với máy chủ
  tlPaintBar();
  tlSchedule(opts.preserveUnsaved ? 400 : 0);
}

// Dán (Ctrl+V) vào ô đề / phương án / dữ liệu chung:
//  - clipboard CHỈ có hình (chụp màn hình Win+Shift+S, chuột phải → Sao chép hình)
//    → thêm đúng hình đó;
//  - còn lại → CHỈ dán chữ thuần. Copy một VÙNG có cả chữ lẫn hình từ Word/PDF thì
//    clipboard kèm 1 ẢNH CHỤP CẢ VÙNG (gồm mọi hình khác trong vùng) — trước đây ảnh
//    đó bị dán vào câu ("dán cả hình khác vào"); HTML dán thẳng vào ô thì hiện hình
//    nhưng không lưu được.
function handleSmartPaste(e, onImage) {
  const cd = e.clipboardData;
  if (!cd) return;
  const text = cd.getData('text/plain') || '';
  const imgItem = Array.from(cd.items || []).find(
    it => it.kind === 'file' && it.type && it.type.startsWith('image/'));
  const hasText = (text.match(/[\p{L}\p{N}]/gu) || []).length >= 3;
  e.preventDefault();
  if (imgItem && !hasText) {
    if (onImage) onImage(imgItem.getAsFile());
    return;
  }
  if (text) document.execCommand('insertText', false, text);
  if (imgItem) {
    showToast('Đã dán phần CHỮ. Vùng vừa copy có cả chữ lẫn hình nên chỉ lấy được ảnh chụp cả vùng — ' +
              'muốn thêm hình: copy RIÊNG từng hình (hoặc chụp Win+Shift+S) rồi dán lại', 'warning', 8000);
  }
}

// Upload 1 ảnh (blob/file) lên server → gắn vào q.images → vẽ lại editor
// option_images song song với options (tài liệu cũ không có trường này)
function ensureOptionImages(q) {
  const n = (q.options || []).length;
  q.option_images = (q.option_images || []).slice(0, n).map(x => Array.isArray(x) ? x : []);
  while (q.option_images.length < n) q.option_images.push([]);
  return q.option_images;
}

async function addImageToOption(q, idx, blob) {
  if (!blob) return;
  try {
    showToast('Đang tải ảnh lên…', 'info', 1500);
    const fd = new FormData();
    fd.append('file', blob, 'paste.png');
    const r = await fetch('/api/images', { method: 'POST', body: fd });
    const data = await r.json();
    if (!r.ok || !data.filename) throw new Error(data.error || 'Lỗi tải ảnh');
    ensureOptionImages(q);
    q.option_images[idx].push({ id: (data.filename || '').slice(0, 8), filename: data.filename,
                                width: data.width || 0, height: data.height || 0, caption: '' });
    markUnsaved();
    renderEditorPanel(state.currentDoc, { preserveUnsaved: true, preserveScroll: true });
    showToast('Đã thêm hình cho phương án ' + getLetter(idx), 'success');
  } catch (e) {
    showToast('Không thêm được ảnh: ' + e.message, 'error');
  }
}

async function addImageToQuestion(q, blob) {
  if (!blob) return;
  try {
    showToast('Đang tải ảnh lên…', 'info', 1500);
    const fd = new FormData();
    fd.append('file', blob, 'paste.png');
    const r = await fetch('/api/images', { method: 'POST', body: fd });
    const data = await r.json();
    if (!r.ok || !data.filename) throw new Error(data.error || 'Lỗi tải ảnh');
    q.images = q.images || [];
    q.images.push({ id: (data.filename || '').slice(0, 8), filename: data.filename,
                    width: data.width || 0, height: data.height || 0, caption: '' });
    markUnsaved();
    // preserveUnsaved: KHÔNG để render reset cờ "chưa lưu" — thầy tưởng đã lưu
    // rồi đóng app là mất ảnh + mọi chỉnh sửa trước đó
    renderEditorPanel(state.currentDoc, { preserveUnsaved: true, preserveScroll: true });
    showToast('Đã thêm ảnh vào câu hỏi — AI sẽ đọc được ảnh này khi giải', 'success');
  } catch (e) {
    showToast('Không thêm được ảnh: ' + e.message, 'error');
  }
}

// ── Câu ghép: 1 đoạn dữ liệu dùng chung cho 2–3 câu liên tiếp ─────────
// Mọi câu trong nhóm cùng group_id; đoạn dữ liệu + hình chung lưu ở câu ĐẦU nhóm
// (shared_context / shared_images) — khớp core/shared_stem.py.
function groupInfo(q) {
  if (!q || !q.group_id || !state.currentDoc) return null;
  for (const sec of state.currentDoc.sections || []) {
    const members = (sec.questions || []).filter(x => x.group_id === q.group_id);
    if (members.includes(q)) return { sec, members, leader: members[0] };
  }
  return null;
}

async function addSharedImage(leader, blob) {
  if (!blob) return;
  try {
    showToast('Đang tải ảnh lên…', 'info', 1500);
    const fd = new FormData();
    fd.append('file', blob, 'paste.png');
    const r = await fetch('/api/images', { method: 'POST', body: fd });
    const data = await r.json();
    if (!r.ok || !data.filename) throw new Error(data.error || 'Lỗi tải ảnh');
    leader.shared_images = leader.shared_images || [];
    leader.shared_images.push({ id: (data.filename || '').slice(0, 8), filename: data.filename,
                                width: data.width || 0, height: data.height || 0, caption: '' });
    markUnsaved();
    renderEditorPanel(state.currentDoc, { preserveUnsaved: true, preserveScroll: true });
    showToast('Đã thêm hình chung — AI dùng hình này cho mọi câu trong nhóm', 'success');
  } catch (e) {
    showToast('Không thêm được ảnh: ' + e.message, 'error');
  }
}

function buildSharedBlock(g) {
  const leader = g.leader;
  const box = el('div', 'shared-block');
  // Bấm / đặt con trỏ vào khối dữ liệu chung → ngăn phải chọn câu đầu nhóm (khối này thuộc về câu đó)
  box.addEventListener('pointerdown', () => ctxSelect(leader.id));
  box.addEventListener('focusin', () => ctxSelect(leader.id));
  const head = el('div', 'shared-head');
  head.appendChild(el('span', 'shared-title',
    ic('kep') + ' Dữ liệu dùng chung cho Câu ' + g.members.map(m => m.number).join(', ')));
  const acts = el('div', 'shared-acts');

  const btnImg = el('button', 'q-act-btn', ic('hinh'));
  btnImg.title = 'Thêm hình/đồ thị chung cho cả nhóm'; btnImg.setAttribute('aria-label', btnImg.title);
  btnImg.addEventListener('click', () => {
    const inp = document.createElement('input');
    inp.type = 'file'; inp.accept = 'image/*';
    inp.addEventListener('change', () => { if (inp.files && inp.files[0]) addSharedImage(leader, inp.files[0]); });
    inp.click();
  });

  const btnUn = el('button', 'q-act-btn', ic('dong') + ' Bỏ ghép');
  btnUn.title = 'Bỏ nhóm — đoạn dữ liệu chung trả về đầu đề câu ' + leader.number;
  btnUn.addEventListener('click', () => {
    if (!confirm('Bỏ ghép nhóm? Đoạn dữ liệu chung sẽ chuyển vào đầu đề Câu ' + leader.number + '.')) return;
    const ctx = (leader.shared_context || '').trim();
    leader.text = ctx ? (ctx + '\n' + (leader.text || '')).trim() : leader.text;
    leader.images = (leader.shared_images || []).concat(leader.images || []);
    leader.shared_context = ''; leader.shared_images = [];
    g.members.forEach(m => { m.group_id = ''; });
    markUnsaved();
    renderEditorPanel(state.currentDoc, { preserveUnsaved: true, preserveScroll: true });
  });
  acts.appendChild(btnImg);
  acts.appendChild(btnUn);
  head.appendChild(acts);
  box.appendChild(head);

  const txt = el('div', 'shared-text');
  txt.contentEditable = 'true';
  txt.textContent = leader.shared_context || '';
  txt.dataset.placeholder = 'Dán/gõ đoạn dữ liệu dùng chung (vd: "Sử dụng dữ liệu sau để trả lời Câu 5 và Câu 6: …")';
  txt.addEventListener('focus', () => { txt.textContent = leader.shared_context || ''; });
  txt.addEventListener('input', () => {
    leader.shared_context = txt.innerText.replace(/ /g, ' ').replace(/\n+$/, '');
    markUnsaved();
  });
  txt.addEventListener('blur', () => rerenderMath(txt));
  txt.addEventListener('paste', (e) => handleSmartPaste(e, blob => addSharedImage(leader, blob)));
  box.appendChild(txt);

  (leader.shared_images || []).forEach((img, idx) => {
    const wrap = document.createElement('div');
    wrap.style.cssText = 'position:relative;display:inline-block;margin:6px 8px 0 0;max-width:100%;';
    const imgEl = document.createElement('img');
    imgEl.src = `/api/images/${img.filename}`;
    imgEl.style.cssText = 'max-width:100%;border-radius:4px;cursor:zoom-in;display:block;';
    hinhCoThat(imgEl, img);
    imgEl.addEventListener('click', () => zoomImage(imgEl.src));
    const del = document.createElement('button');
    del.innerHTML = ic('dong'); del.title = 'Xóa hình chung này'; del.setAttribute('aria-label', del.title);
    del.style.cssText = 'position:absolute;top:4px;right:4px;background:rgba(0,0,0,0.6);color:#fff;border:none;border-radius:50%;width:22px;height:22px;cursor:pointer;font-size:12px;padding:0;';
    del.addEventListener('click', (e) => {
      e.stopPropagation();
      const k = leader.shared_images.indexOf(img);   // theo đúng hình, không theo idx cũ
      if (k >= 0) leader.shared_images.splice(k, 1);
      markUnsaved();
      renderEditorPanel(state.currentDoc, { preserveUnsaved: true, preserveScroll: true });
    });
    wrap.appendChild(imgEl); wrap.appendChild(del);
    box.appendChild(wrap);
  });
  return box;
}

// Ghép tay khi bộ quy tắc tự động bỏ sót: câu này + (n−1) câu ngay sau cùng phần
function groupFromQuestion(q, secIdx, qIdx) {
  if (q.group_id) { showToast('Câu này đã thuộc nhóm — bấm "Bỏ ghép" ở khối dữ liệu chung nếu muốn đổi', 'warning'); return; }
  const sec = state.currentDoc.sections[secIdx];
  const ans = prompt('Đoạn dữ liệu chung dùng cho mấy câu liên tiếp (tính cả Câu ' + q.number + ')?', '2');
  if (ans === null) return;
  const n = parseInt(ans, 10);
  if (!(n >= 2 && n <= 8)) { showToast('Nhập số câu từ 2 đến 8', 'warning'); return; }
  const members = (sec.questions || []).slice(qIdx, qIdx + n);
  if (members.length < n) { showToast('Phần này không đủ ' + n + ' câu tính từ Câu ' + q.number, 'warning'); return; }
  if (members.some(m => m.group_id)) { showToast('Có câu đã thuộc nhóm khác — bỏ ghép nhóm đó trước', 'warning'); return; }
  const gid = 'g_' + Math.random().toString(16).slice(2, 8);
  members.forEach(m => { m.group_id = gid; });
  q.shared_context = q.shared_context || '';
  q.shared_images = q.shared_images || [];
  markUnsaved();
  renderEditorPanel(state.currentDoc, { preserveUnsaved: true, preserveScroll: true });
  showToast('Đã ghép Câu ' + members.map(m => m.number).join(', ') +
            ' — dán đoạn dữ liệu chung vào khung tím phía trên Câu ' + q.number, 'success', 5000);
}

// ── Thêm / xoá phương án, ý Đúng-Sai, câu hỏi ───────────────────────────
// Nhận diện file có thể làm rơi phương án, ý a–d hay cả câu → thầy tự bù trên editor.
// Tối đa 4 phương án A–D và 4 ý a–d: khớp đề GDPT 2018 và các regex nhận đáp án
// ở exporter/AI (chỉ đọc A–D, a–d).
const MAX_CHOICES = 4;

function optBody(o) { return String(o || '').replace(/^\**\s*\(?([A-Da-d])\)?\**\s*\\?[.):]?\**\s*/, ''); }
function subBody(s) { return String(s || '').replace(/^[a-d]\s*[.)]\s*/, ''); }
// Giữ kiểu "a)" / "a." của câu (mặc định "a)")
function subSep(q) { const m = /^[a-d]\s*([.)])/.exec((q.sub_items || [])[0] || ''); return m ? m[1] : ')'; }
function subLabel(i, sep) { return String.fromCharCode(97 + i) + sep + ' '; }
function qNum(q) { return parseInt(q && q.number, 10) || 0; }

// Vẽ lại editor sau khi đổi cấu trúc; focusSel = ô cần đặt con trỏ (chạy SAU
// lượt render KaTeX mà renderEditorPanel đã hẹn trong requestAnimationFrame)
function afterStructureEdit(focusSel) {
  markUnsaved();
  renderEditorPanel(state.currentDoc, { preserveUnsaved: true, preserveScroll: true });
  if (!focusSel) return;
  requestAnimationFrame(() => {
    const t = document.querySelector(focusSel);
    if (t) { t.scrollIntoView({ block: 'nearest' }); t.focus(); }
  });
}

function addOption(q) {
  q.options = q.options || [];
  if (q.options.length >= MAX_CHOICES) { showToast('Câu đã đủ 4 phương án A–D', 'warning'); return; }
  ensureOptionImages(q);
  const idx = q.options.length;
  q.options.push(getLetter(idx) + '. ');
  q.option_images.push([]);
  afterStructureEdit(`#card-${q.id} .q-option-row[data-idx="${idx}"] .q-option-text`);
}

function removeOption(q, idx) {
  const hasImg = ((q.option_images || [])[idx] || []).length > 0;
  if ((optBody(q.options[idx]).trim() || hasImg) &&
      !confirm('Xoá phương án ' + getLetter(idx) + '? Các phương án phía sau sẽ được đổi chữ cái.')) return;
  ensureOptionImages(q);
  q.options.splice(idx, 1);
  q.option_images.splice(idx, 1);
  q.options = q.options.map((o, i) => getLetter(i) + '. ' + optBody(o));
  // Đáp án đúng dời theo chữ cái mới
  const ca = String(q.correct_answer || '').trim().toUpperCase();
  if (/^[A-D]$/.test(ca)) {
    const ci = ca.charCodeAt(0) - 65;
    if (ci === idx) q.correct_answer = '';
    else if (ci > idx) q.correct_answer = getLetter(ci - 1);
  }
  afterStructureEdit();
}

function addSubItem(q) {
  q.sub_items = q.sub_items || [];
  if (q.sub_items.length >= MAX_CHOICES) { showToast('Câu đã đủ 4 ý a–d', 'warning'); return; }
  const idx = q.sub_items.length;
  q.sub_items.push(subLabel(idx, subSep(q)));
  afterStructureEdit(`#card-${q.id} .q-subitem-row[data-idx="${idx}"] .q-subitem-text`);
}

function removeSubItem(q, idx) {
  const letter = String.fromCharCode(97 + idx);
  if (subBody(q.sub_items[idx]).trim() &&
      !confirm('Xoá ý ' + letter + ')? Các ý phía sau sẽ được đổi chữ cái.')) return;
  const sep = subSep(q);
  q.sub_items.splice(idx, 1);
  q.sub_items = q.sub_items.map((s, i) => subLabel(i, sep) + subBody(s));
  afterStructureEdit();
}

// Câu mới mang khung theo loại phần (trắc nghiệm: A–D trống, Đúng-Sai: a–d trống);
// phần "khác" thì theo câu bên cạnh
function questionKind(sec, ref) {
  if (sec.type === 'trac_nghiem_lua_chon') return 'mc';
  if (sec.type === 'dung_sai') return 'ds';
  if (ref && (ref.options || []).length) return 'mc';
  if (ref && (ref.sub_items || []).length) return 'ds';
  return '';
}

function newQuestion(kind, ref) {
  const q = {
    id: 'q_' + Math.random().toString(16).slice(2, 10), number: 1, text: '',
    options: [], sub_items: [], correct_answer: '', ai_solution: '',
    show_solution: state.showAllSolutions !== false, images: [], option_images: [],
    raw_html: '', group_id: '', shared_context: '', shared_images: [],
  };
  if (kind === 'mc') {
    for (let i = 0; i < MAX_CHOICES; i++) { q.options.push(getLetter(i) + '. '); q.option_images.push([]); }
  } else if (kind === 'ds') {
    const sep = ref && (ref.sub_items || []).length ? subSep(ref) : ')';
    for (let i = 0; i < MAX_CHOICES; i++) q.sub_items.push(subLabel(i, sep));
  }
  return q;
}

// Chèn câu trống vào vị trí pos của phần secIdx (ref = câu bấm nút, để đoán loại).
// Số câu: lấp đúng chỗ trống nếu đề đang thiếu số (câu bị rơi khi nhận diện),
// còn không thì đẩy các câu phía sau lên 1.
function insertQuestion(secIdx, pos, ref) {
  const sec = state.currentDoc.sections[secIdx];
  sec.questions = sec.questions || [];
  const qs = sec.questions;
  const nq = newQuestion(questionKind(sec, ref), ref);
  chenCau(qs, pos, nq);
  // Không toast: toast góc dưới phải che đúng nút "Xoá câu" của thẻ kế
  afterStructureEdit(`#card-${nq.id} .q-text`);
}

// Đặt câu nq vào vị trí pos của danh sách câu rồi đánh số
function chenCau(qs, pos, nq) {
  const prev = qs[pos - 1], next = qs[pos];
  nq.number = prev ? qNum(prev) + 1 : (next ? Math.max(1, qNum(next) - 1) : 1);
  // Chèn GIỮA 2 câu của cùng một nhóm câu ghép → câu mới cũng dùng dữ liệu chung
  if (prev && next && prev.group_id && prev.group_id === next.group_id) nq.group_id = prev.group_id;
  if ((prev || next) && (prev || next).kind === 'vi_du') nq.kind = 'vi_du';   // chèn giữa các ví dụ → ví dụ
  qs.splice(pos, 0, nq);
  for (let j = pos + 1; j < qs.length; j++) {
    if (qNum(qs[j]) > qNum(qs[j - 1])) break;
    qs[j].number = qNum(qs[j - 1]) + 1;
  }
}

function deleteQuestion(secIdx, qIdx) {
  const qs = state.currentDoc.sections[secIdx].questions;
  const q = qs[qIdx];
  const hasContent = (q.text || '').trim() || (q.ai_solution || '').trim() ||
    (q.options || []).some(o => optBody(o).trim()) ||
    (q.sub_items || []).some(s => subBody(s).trim()) ||
    (q.images || []).length || (q.shared_context || '').trim();
  if (hasContent && !confirm('Xoá Câu ' + q.number + '? Đề, phương án, hình và lời giải của câu này sẽ mất.')) return;
  // Số câu đang liền mạch → đánh số lại các câu sau; có chỗ hở thì giữ nguyên số
  const consecutive = qs.every((x, i) => i === 0 || qNum(x) === qNum(qs[i - 1]) + 1);
  // Câu ghép: đoạn dữ liệu chung nằm ở câu đầu nhóm → chuyển sang câu kế tiếp;
  // nhóm còn 1 câu thì bỏ nhóm, đoạn dữ liệu về đầu đề câu đó (như "Bỏ ghép")
  if (q.group_id) {
    const leader = qs.find(x => x.group_id === q.group_id);
    const rest = qs.filter(x => x !== q && x.group_id === q.group_id);
    if (rest.length >= 2 && leader === q) {
      rest[0].shared_context = q.shared_context || '';
      rest[0].shared_images = q.shared_images || [];
    } else if (rest.length === 1) {
      const r = rest[0];
      const src = leader === q ? q : r;
      const ctx = (src.shared_context || '').trim();
      if (ctx) r.text = (ctx + '\n' + (r.text || '')).trim();
      r.images = (src.shared_images || []).concat(r.images || []);
      r.shared_context = ''; r.shared_images = []; r.group_id = '';
    }
  }
  qs.splice(qIdx, 1);
  if (consecutive) for (let j = qIdx; j < qs.length; j++) qs[j].number = qNum(qs[j]) - 1;
  afterStructureEdit();
}

// Ví dụ / bài mẫu ↔ câu hỏi (core/question_kind.py): chỉ đổi nhãn in ra khi xuất
function toggleExample(q) {
  q.kind = q.kind === 'vi_du' ? '' : 'vi_du';
  markUnsaved();
  renderEditorPanel(state.currentDoc, { preserveUnsaved: true, preserveScroll: true });
}

function buildEditBar(q, secIdx, qIdx) {
  const sec = state.currentDoc.sections[secIdx];
  const bar = el('div', 'q-edit-bar');
  const add = (label, title, fn, cls) => {
    const b = el('button', 'q-edit-btn' + (cls ? ' ' + cls : ''), label);
    b.title = title;
    b.addEventListener('click', fn);
    bar.appendChild(b);
  };
  const nOpt = (q.options || []).length, nSub = (q.sub_items || []).length;
  const kind = questionKind(sec, null);
  const showOpt = nOpt ? nOpt < MAX_CHOICES : (!nSub && kind !== 'ds');
  const showSub = nSub ? nSub < MAX_CHOICES : (!nOpt && kind !== 'mc');
  if (showOpt) add(ic('them') + ' Phương án ' + getLetter(nOpt), 'Thêm phương án trắc nghiệm bị thiếu', () => addOption(q));
  if (showSub) add(ic('them') + ' Ý ' + String.fromCharCode(97 + nSub) + ')', 'Thêm ý Đúng-Sai bị thiếu', () => addSubItem(q));
  add(ic('them') + ' Câu phía trên', 'Chèn một câu trống ngay trên câu này', () => insertQuestion(secIdx, qIdx, q));
  add(ic('them') + ' Câu phía dưới', 'Chèn một câu trống ngay dưới câu này', () => insertQuestion(secIdx, qIdx + 1, q));
  add(q.kind === 'vi_du' ? ic('doi') + ' Đổi thành Câu' : ic('doi') + ' Đổi thành Ví dụ',
      q.kind === 'vi_du' ? 'Mục này là câu hỏi / bài tập (xuất Word: "Câu n.")'
                         : 'Mục này là ví dụ / bài mẫu (xuất Word: "Ví dụ n.")',
      () => toggleExample(q));
  add(ic('xoa') + ' Xoá câu', 'Xoá câu này (câu nhận diện sai / bị tách thừa)', () => deleteQuestion(secIdx, qIdx), 'danger');
  return bar;
}

function buildQuestionCard(q, secIdx, qIdx) {
  const card = el('div', 'question-card' + (q.group_id ? ' in-group' : ''));
  card.id = `card-${q.id}`;
  card.dataset.qid = q.id;
  // Ngăn phải "Câu đang chọn": bấm hoặc đặt con trỏ vào thẻ nào thì chọn câu đó
  card.addEventListener('pointerdown', () => ctxSelect(q.id));
  card.addEventListener('focusin', () => ctxSelect(q.id));

  const head = el('div', 'question-head');

  const num = el('div', 'q-number' + (q.kind === 'vi_du' ? ' is-example' : ''),
                 q.kind === 'vi_du' ? 'VD ' + q.number : q.number);
  num.title = q.kind === 'vi_du' ? 'Ví dụ ' + q.number + ' (xuất Word: "Ví dụ ' + q.number + '.")'
                                 : 'Câu ' + q.number;

  const textDiv = el('div', 'q-text');
  textDiv.contentEditable = 'true';
  textDiv.textContent = q.text;
  textDiv.dataset.placeholder = 'Gõ hoặc dán đề câu hỏi…';
  // Focus: restore raw LaTeX để chỉnh sửa; Blur: render lại KaTeX
  textDiv.addEventListener('focus', () => { textDiv.textContent = q.text; saveCaret?.(textDiv); });
  // innerText giữ xuống dòng giữa đề và các phương án (textContent nối dính)
  textDiv.addEventListener('input', () => { q.text = textDiv.innerText.replace(/\u00a0/g, ' ').replace(/\n+$/, ''); markUnsaved(); });
  textDiv.addEventListener('blur', () => rerenderMath(textDiv));
  // Dán ảnh (Ctrl+V) trực tiếp vào câu hỏi → đăng ký vào q.images để AI đọc được
  textDiv.addEventListener('paste', (e) => handleSmartPaste(e, blob => addImageToQuestion(q, blob)));

  const actions = el('div', 'q-actions');

  // Nút giải lại câu này
  const btnSolve = el('button', 'q-act-btn q-solve-btn', ic('giai-lai'));
  btnSolve.title = 'Giải lại câu này bằng AI'; btnSolve.setAttribute('aria-label', btnSolve.title);
  btnSolve.addEventListener('click', () => solveOne(q, card, btnSolve));

  // Nút thêm ảnh (chọn file) — ảnh sẽ được AI đọc khi giải
  const btnImg = el('button', 'q-act-btn q-img-btn', ic('hinh'));
  btnImg.title = 'Thêm ảnh/đồ thị vào câu (AI sẽ đọc ảnh khi giải)'; btnImg.setAttribute('aria-label', btnImg.title);
  btnImg.addEventListener('click', () => {
    const inp = document.createElement('input');
    inp.type = 'file';
    inp.accept = 'image/*';
    inp.addEventListener('change', () => {
      if (inp.files && inp.files[0]) addImageToQuestion(q, inp.files[0]);
    });
    inp.click();
  });

  const btnToggle = el('button', 'q-act-btn q-toggle-btn', ic(q.show_solution ? 'mat' : 'mat-tat'));
  btnToggle.title = 'Ẩn/hiện lời giải'; btnToggle.setAttribute('aria-label', btnToggle.title);
  btnToggle.addEventListener('click', () => toggleSolution(q, btnToggle, card));

  // Nút tách phương án A/B/C/D đang dính trong đề ra thành danh sách riêng
  const btnSplit = el('button', 'q-act-btn', ic('tach'));
  btnSplit.title = 'Tách phương án A/B/C/D đang nằm trong đề'; btnSplit.setAttribute('aria-label', btnSplit.title);
  btnSplit.addEventListener('click', () => {
    const r = splitOptionsFromText(q.text, q.options);
    if (!r) { showToast('Không thấy khối A./B./C./D. trong đề (hoặc câu đã có phương án)'); return; }
    q.text = r.text; q.options = r.options;
    markUnsaved();
    renderEditorPanel(state.currentDoc, { preserveUnsaved: true, preserveScroll: true });
  });

  // Ghép đề chung (câu ghép) — khi tự nhận diện bỏ sót
  const btnGroup = el('button', 'q-act-btn', ic('ghep'));
  btnGroup.title = q.group_id ? 'Câu này dùng đoạn dữ liệu chung của nhóm'
                              : 'Ghép đề chung: câu này và các câu ngay sau dùng chung 1 đoạn dữ liệu';
  btnGroup.setAttribute('aria-label', btnGroup.title); btnGroup.addEventListener('click', () => groupFromQuestion(q, secIdx, qIdx));

  actions.appendChild(btnSolve);
  actions.appendChild(btnImg);
  actions.appendChild(btnGroup);
  actions.appendChild(btnSplit);
  actions.appendChild(btnToggle);
  head.appendChild(num);
  head.appendChild(textDiv);
  head.appendChild(clipTick(q));           // ô "Làm clip" (static/clip.js)
  head.appendChild(actions);
  card.appendChild(head);

  // Options (trắc nghiệm A/B/C/D) — editable + đánh dấu đáp án đúng
  if (q.options && q.options.length) {
    const optsDiv = el('div', 'q-options-edit');
    q.options.forEach((o, idx) => {
      const row = el('div', 'q-option-row' + (q.correct_answer === getLetter(idx) ? ' correct' : ''));
      row.dataset.idx = idx;

      // Nút đánh dấu đáp án đúng
      const marker = el('button', 'q-opt-marker', getLetter(idx));
      marker.title = 'Đánh dấu là đáp án đúng';
      marker.addEventListener('click', () => {
        const letter = getLetter(idx);
        if (q.correct_answer === letter) {
          q.correct_answer = '';
        } else {
          q.correct_answer = letter;
        }
        optsDiv.querySelectorAll('.q-option-row').forEach((r, i) => {
          r.classList.toggle('correct', q.correct_answer === getLetter(i));
          r.querySelector('.q-opt-marker').textContent = getLetter(i);
        });
        markUnsaved();
      });

      // Text option — editable, bỏ prefix "A. " nếu có để sửa phần nội dung
      const textDiv = el('div', 'q-option-text');
      textDiv.contentEditable = 'true';
      let rawOpt = optBody(o);
      textDiv.textContent = rawOpt;
      textDiv.dataset.placeholder = 'Nội dung phương án ' + getLetter(idx) + '…';
      textDiv.addEventListener('focus', () => { textDiv.textContent = rawOpt; });
      textDiv.addEventListener('input', () => {
        rawOpt = textDiv.textContent;
        q.options[idx] = getLetter(idx) + '. ' + rawOpt;
        markUnsaved();
      });
      textDiv.addEventListener('blur', () => rerenderMath(textDiv));
      textDiv.addEventListener('paste', (e) => handleSmartPaste(e, blob => addImageToOption(q, idx, blob)));

      // Hình của phương án (câu "4 phương án là 4 đồ thị"): thumbnail + ✕ + nút thêm
      ensureOptionImages(q);
      const optImgs = el('div', 'q-opt-images');
      (q.option_images[idx] || []).forEach((img, j) => {
        const w = el('span', 'q-opt-img');
        const im = document.createElement('img');
        im.src = `/api/images/${img.filename}`;
        im.title = 'Hình của phương án ' + getLetter(idx) + ' — bấm để phóng to';
        im.addEventListener('click', () => zoomImage(im.src));
        const x = el('button', 'q-opt-img-x', ic('dong'));
        x.title = 'Bỏ hình này'; x.setAttribute('aria-label', x.title);
        x.addEventListener('click', (e) => {
          e.stopPropagation();
          q.option_images[idx].splice(j, 1);
          markUnsaved();
          renderEditorPanel(state.currentDoc, { preserveUnsaved: true, preserveScroll: true });
        });
        w.appendChild(im); w.appendChild(x); optImgs.appendChild(w);
      });
      const addImg = el('button', 'q-opt-img-add', ic('hinh'));
      addImg.title = 'Thêm hình cho phương án ' + getLetter(idx); addImg.setAttribute('aria-label', addImg.title);
      addImg.addEventListener('click', () => {
        const inp = document.createElement('input');
        inp.type = 'file'; inp.accept = 'image/*';
        inp.addEventListener('change', () => {
          if (inp.files && inp.files[0]) addImageToOption(q, idx, inp.files[0]);
        });
        inp.click();
      });
      optImgs.appendChild(addImg);

      const del = el('button', 'q-opt-del', ic('dong'));
      del.title = 'Xoá phương án ' + getLetter(idx); del.setAttribute('aria-label', del.title);
      del.addEventListener('click', () => removeOption(q, idx));

      row.appendChild(marker);
      row.appendChild(textDiv);
      row.appendChild(del);
      row.appendChild(optImgs);
      optsDiv.appendChild(row);
    });
    card.appendChild(optsDiv);
  }

  // Sub-items (đúng-sai a/b/c/d) — editable
  if (q.sub_items && q.sub_items.length) {
    const subsDiv = el('div', 'q-subitems-edit');
    const sep = subSep(q);
    q.sub_items.forEach((s, idx) => {
      const row = el('div', 'q-subitem-row');
      row.dataset.idx = idx;
      const label = el('span', 'q-subitem-label', String.fromCharCode(97 + idx) + ')');
      const textDiv = el('div', 'q-subitem-text');
      textDiv.contentEditable = 'true';
      let rawSub = subBody(s);
      textDiv.textContent = rawSub;
      textDiv.dataset.placeholder = 'Nội dung ý ' + String.fromCharCode(97 + idx) + '…';
      textDiv.addEventListener('focus', () => { textDiv.textContent = rawSub; });
      textDiv.addEventListener('input', () => {
        rawSub = textDiv.textContent;
        q.sub_items[idx] = subLabel(idx, sep) + rawSub;
        markUnsaved();
      });
      textDiv.addEventListener('blur', () => rerenderMath(textDiv));
      textDiv.addEventListener('paste', (e) => handleSmartPaste(e, blob => addImageToQuestion(q, blob)));
      const del = el('button', 'q-sub-del', ic('dong'));
      del.title = 'Xoá ý ' + String.fromCharCode(97 + idx) + ')'; del.setAttribute('aria-label', del.title);
      del.addEventListener('click', () => removeSubItem(q, idx));
      row.appendChild(label);
      row.appendChild(textDiv);
      row.appendChild(del);
      subsDiv.appendChild(row);
    });
    card.appendChild(subsDiv);
  }

  // Hình ảnh
  if (q.images && q.images.length) {
    q.images.forEach((img, idx) => {
      const wrapper = document.createElement('div');
      wrapper.style.cssText = 'position:relative;display:inline-block;margin:6px 14px;max-width:calc(100% - 28px);';

      const imgEl = document.createElement('img');
      imgEl.src = `/api/images/${img.filename}`;
      imgEl.style.cssText = 'max-width:100%;border-radius:4px;cursor:zoom-in;display:block;';
      hinhCoThat(imgEl, img);
      imgEl.addEventListener('click', () => zoomImage(imgEl.src));

      const delBtn = document.createElement('button');
      delBtn.innerHTML = ic('dong');
      delBtn.title = 'Xóa hình này'; delBtn.setAttribute('aria-label', delBtn.title);
      delBtn.style.cssText = 'position:absolute;top:4px;right:4px;background:rgba(0,0,0,0.6);color:#fff;border:none;border-radius:50%;width:22px;height:22px;cursor:pointer;font-size:12px;display:flex;align-items:center;justify-content:center;padding:0;';
      delBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        // Xoá ĐÚNG hình được bấm. Trước đây splice(idx) với idx cũ: xoá hình thứ 2
        // sau khi đã xoá 1 hình thì trúng hình khác / không xoá gì, rồi lần dán ảnh
        // kế tiếp vẽ lại editor làm "hình đã xoá" hiện lại
        const k = q.images.indexOf(img);
        if (k >= 0) q.images.splice(k, 1);
        markUnsaved();
        renderEditorPanel(state.currentDoc, { preserveUnsaved: true, preserveScroll: true });
      });

      wrapper.appendChild(imgEl);
      wrapper.appendChild(delBtn);
      card.appendChild(wrapper);
    });
  }

  // Tài liệu bài tập: số dòng kẻ làm bài + mức độ nhận thức của câu
  card.appendChild(buildMetaBar(q));

  // Bù phần nhận diện bị rơi: thêm phương án / ý, chèn câu, xoá câu thừa
  card.appendChild(buildEditBar(q, secIdx, qIdx));

  // Solution box
  const solBox = buildSolutionBox(q);
  card.appendChild(solBox);

  return card;
}

function buildSolutionBox(q) {
  const box = el('div', `solution-box${q.show_solution ? '' : ' hidden'}`);
  box.id = `sol-${q.id}`;
  const label = el('div', 'sol-label', ic('ai') + ' Lời giải AI');
  const text = el('div', 'sol-text');
  text.contentEditable = 'true';
  text.textContent = q.ai_solution || '(Chưa có lời giải — bấm Giải toàn đề)';
  text.style.color = q.ai_solution ? 'var(--text)' : 'var(--text-faint)';
  if (q.ai_solution) rerenderMath(text);
  // Con trỏ vào: trả lại LaTeX gốc để sửa (không thì chữ của công thức đã hiện bị lưu đè lên $…$)
  text.addEventListener('focus', () => { text.textContent = q.ai_solution || ''; text.style.color = 'var(--text)'; });
  text.addEventListener('input', () => { q.ai_solution = text.innerText.replace(/\u00a0/g, ' ').replace(/\n+$/, ''); markUnsaved(); });
  text.addEventListener('blur', () => {
    if (q.ai_solution) rerenderMath(text);
    else { text.textContent = '(Chưa có lời giải — bấm Giải toàn đề)'; text.style.color = 'var(--text-faint)'; }
  });
  text.addEventListener('paste', e => handleSmartPaste(e, blob => addImageToSolution(q, blob)));
  const hinh = el('div', 'sol-hinh');
  hinh.id = `sol-hinh-${q.id}`;
  box.appendChild(label);
  box.appendChild(text);
  box.appendChild(hinh);
  veHinhGiai(q, hinh);
  return box;
}

// Hình của lời giải (hình vectơ app tự vẽ hoặc Thầy dán vào ô lời giải) — chỉ in cùng lời giải
function veHinhGiai(q, cho) {
  const box = cho || $('sol-hinh-' + q.id);
  if (!box) return;
  box.innerHTML = '';
  (q.solution_images || []).forEach(img => {
    const w = el('figure', 'sol-hinh-o');
    const im = el('img');
    im.src = `/api/images/${img.filename}`; im.alt = 'Hình của lời giải'; im.loading = 'lazy';
    hinhCoThat(im, img);
    im.addEventListener('click', () => zoomImage(im.src));
    const x = el('button', 'sol-hinh-xoa', ic('dong'));
    x.title = 'Xoá hình này khỏi lời giải'; x.setAttribute('aria-label', x.title);
    x.addEventListener('click', e => {
      e.stopPropagation();
      q.solution_images = q.solution_images.filter(k => k !== img);
      markUnsaved(); veHinhGiai(q); ctxStatusSoon();
    });
    w.appendChild(im); w.appendChild(x);
    if (img.caption) w.appendChild(el('figcaption', '', escHtml(img.caption)));
    box.appendChild(w);
  });
}

// Gắn hình AI vừa khai: thay hình app vẽ lần trước, giữ hình Thầy tự thêm
function ganHinhGiai(q, ds) {
  q.solution_images = (q.solution_images || []).filter(i => !i.mo_ta).concat(ds || []);
  veHinhGiai(q);
}

async function addImageToSolution(q, blob) {
  if (!blob) return;
  try {
    const fd = new FormData();
    fd.append('file', blob, 'paste.png');
    const r = await fetch('/api/images', { method: 'POST', body: fd });
    const d = await r.json();
    if (!r.ok || !d.filename) throw new Error(d.error || 'Lỗi tải ảnh');
    q.solution_images = (q.solution_images || []).concat({ id: d.filename.slice(0, 8), filename: d.filename,
      width: d.width || 0, height: d.height || 0, caption: '' });
    markUnsaved(); veHinhGiai(q);
    showToast('Đã thêm hình vào lời giải', 'success');
  } catch (e) { showToast('Không thêm được ảnh: ' + e.message, 'error'); }
}

// Nút "Vẽ hình" ở ngăn phải: xin AI khai dữ kiện từ lời giải đã có rồi app vẽ, không giải lại
async function veHinhChoCau(q, btn) {
  if (!(q.ai_solution || '').trim()) { showToast('Câu này chưa có lời giải — bấm Giải lại trước', 'warning'); return; }
  const g = groupInfo(q), cu = btn.innerHTML;
  const gui = g && g.leader !== q ? { ...q, shared_context: g.leader.shared_context || '', group_id: '' } : q;
  btn.disabled = true; btn.innerHTML = ic('dong-ho') + ' Đang vẽ…';
  try {
    const r = await fetch('/api/ai/figures', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ document: { ...await nguCanhGiai(q), sections: [{ id: 'tmp', type: 'khac', questions: [gui] }] }, only_ids: [q.id] }) });
    const d = await r.json().catch(() => ({ error: 'Máy chủ trả lời không hợp lệ' }));
    if (d.error) throw new Error(d.error);
    (d.notices || []).forEach(t => showToast(t, 'warning', 12000));
    if ((d.figures || {})[q.id]) {
      ganHinhGiai(q, d.figures[q.id]); q.show_solution = true;
      const box = $('sol-' + q.id); if (box) box.classList.remove('hidden');
      markUnsaved(); showToast('Đã vẽ hình cho lời giải', 'success');
    } else showToast('Không vẽ: ' + ((d.hinh_loi || {})[q.id] || 'AI không khai được hình'), 'warning', 10000);
  } catch (e) { showToast(e.message, 'error', 8000); }
  finally { btn.disabled = false; btn.innerHTML = cu; ctxStatusSoon(); }
}

function toggleSolution(q, btn, card) {
  q.show_solution = !q.show_solution;
  btn.innerHTML = ic(q.show_solution ? 'mat' : 'mat-tat');
  const box = card.querySelector('.solution-box');
  if (box) box.classList.toggle('hidden', !q.show_solution);
  ctxStatusSoon();           // ngăn phải: dòng "Lời giải: có · đang ẩn"
}

// ── Ẩn/Hiện tất cả ───────────────────────────────────────────────
function toggleAllSolutions(show) {
  state.showAllSolutions = show;
  const bHien = $('sol-seg-hien'), bAn = $('sol-seg-an');
  if (bHien && bAn) {
    bHien.classList.toggle('on', !!show);  bHien.setAttribute('aria-pressed', show ? 'true' : 'false');
    bAn.classList.toggle('on', !show);     bAn.setAttribute('aria-pressed', show ? 'false' : 'true');
  }
  if (!state.currentDoc) return;
  state.currentDoc.sections?.forEach(sec => {
    sec.questions?.forEach(q => {
      q.show_solution = show;
      const card = document.getElementById(`card-${q.id}`);
      if (!card) return;
      // :not(.q-solve-btn) — nút đầu tiên là nút Giải lại, không được đổi icon nó
      const btn = card.querySelector('.q-toggle-btn');
      if (btn) btn.innerHTML = ic(show ? 'mat' : 'mat-tat');
      const box = card.querySelector('.solution-box');
      if (box) box.classList.toggle('hidden', !show);
    });
  });
  ctxStatusSoon();
}

// ── Unsaved changes indicator ─────────────────────────────────────
function markUnsaved() {
  state.hasUnsavedChanges = true;
  updateUnsavedIndicator();
  tlSchedule();              // đề / lời giải vừa đổi → soát lại số dòng + mức độ trên thẻ câu
  ctxStatusSoon();           // ngăn phải: đáp án / lời giải / hình của câu đang chọn
  clipDocDoi();              // câu đang tick "Làm clip": đề / đáp án vừa đổi (static/clip.js)
}

// Thanh trên: tên tài liệu đang mở + "Chưa lưu" / "Đã lưu lúc …"
function updateTopbarDoc() {
  const name = $('tb-doc-name'), st = $('tb-save-state');
  if (!name || !st) return;
  const doc = state.currentDoc;
  name.textContent = doc ? ((doc.title || '').trim() || 'Tài liệu chưa đặt tên') : 'Chưa mở tài liệu';
  let text = '', cls = '';
  if (doc) {
    if (!state.savedDocId) { text = 'Chưa lưu vào Thư viện'; cls = 'warn'; }
    else if (state.hasUnsavedChanges) { text = 'Có thay đổi chưa lưu'; cls = 'warn'; }
    else if (state.lastSavedAt) {
      const d = state.lastSavedAt;
      text = 'Đã lưu lúc ' + String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
      cls = 'ok';
    } else { text = 'Đã lưu'; cls = 'ok'; }
  }
  st.textContent = text;
  st.className = cls;
}

function updateUnsavedIndicator() {
  updateTopbarDoc();
  const btn = document.querySelector('.tb-btn[onclick="saveDocument()"]');
  if (!btn) return;
  if (state.hasUnsavedChanges) {
    btn.style.background = 'rgba(251,191,36,.25)';
    btn.style.borderColor = 'var(--amber-line)';
    btn.title = 'Có thay đổi chưa lưu — bấm để lưu (Ctrl+S)';
  } else {
    btn.style.background = '';
    btn.style.borderColor = '';
    btn.title = '';
  }
}

// ── Lưu tài liệu ─────────────────────────────────────────────────
function saveDocument() {
  if (!state.currentDoc) { showToast('Chưa có tài liệu để lưu', 'warning'); return; }
  if (!state.savedDocId) {
    // Tài liệu mới — hiện modal điền metadata trước
    openSaveModal();
  } else {
    // Đã lưu rồi — cập nhật thẳng
    doSave();
  }
}

function openSaveModal(forEdit = false) {
  if (!state.currentDoc) return;
  $('smeta-title').value    = state.currentDoc.title    || '';
  $('smeta-doctype').value  = state.currentDoc.doc_type || 'khac';
  $('smeta-grade').value    = state.currentDoc.grade    || '';
  $('smeta-chapter').value  = state.currentDoc.chapter  || '';
  $('smeta-semester').value = state.currentDoc.semester || '';
  // Nút confirm: nếu đang edit thông tin (doc đã có ID) chỉ cập nhật metadata
  $('smeta-confirm-btn').innerHTML = ic('luu') + (forEdit ? ' Cập nhật thông tin' : ' Lưu tài liệu');
  $('smeta-confirm-btn').dataset.mode = forEdit ? 'edit' : 'save';
  $('save-meta-modal').classList.add('show');
}

async function confirmSaveMeta() {
  if (!state.currentDoc) return;
  const title = $('smeta-title').value.trim();
  if (!title) { $('smeta-title').focus(); showToast('Vui lòng nhập tiêu đề', 'warning'); return; }

  // Cập nhật metadata vào state
  state.currentDoc.title    = title;
  state.currentDoc.doc_type = $('smeta-doctype').value;
  state.currentDoc.grade    = $('smeta-grade').value ? parseInt($('smeta-grade').value) : null;
  state.currentDoc.chapter  = $('smeta-chapter').value.trim();
  state.currentDoc.semester = $('smeta-semester').value;

  // Đồng bộ tiêu đề vào editor
  const titleInput = document.querySelector('.doc-title-input');
  if (titleInput) titleInput.value = state.currentDoc.title;

  closeModal('save-meta-modal');

  const mode = $('smeta-confirm-btn').dataset.mode;
  if (mode === 'edit' && state.savedDocId) {
    // Chỉ cập nhật metadata, không cần báo unsaved
    await doSave(true);
  } else {
    await doSave();
  }
}

async function doSave(silent = false) {
  showLoading('Đang lưu...');
  try {
    const payload = { ...state.currentDoc, id: state.savedDocId };
    const url    = state.savedDocId
      ? `/api/documents/${state.savedDocId}`
      : '/api/documents';
    const method = state.savedDocId ? 'PUT' : 'POST';
    const r = await fetch(url, {
      method, headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await r.json();
    if (data.error) { showToast(data.error, 'error'); return; }
    if (!state.savedDocId) {
      state.savedDocId = data.id;
      state.currentDoc.id = data.id;
    }
    state.hasUnsavedChanges = false;
    state.lastSavedAt = new Date();
    updateUnsavedIndicator();
    updateDocInfoBadge();
    if (!silent) showToast('Đã lưu tài liệu!', 'success');
    loadDocumentList();
  } catch (e) {
    showToast('Lỗi lưu: ' + e.message, 'error');
  } finally {
    hideLoading();
  }
}

function updateDocInfoBadge() {
  const badge = $('doc-info-badge');
  if (!badge || !state.currentDoc) return;
  const grade   = state.currentDoc.grade ? `Lớp ${state.currentDoc.grade}` : '';
  const chapter = state.currentDoc.chapter || '';
  const parts   = [grade, chapter].filter(Boolean);
  badge.textContent = parts.length ? parts.join(' · ') : '';
  badge.style.display = parts.length ? '' : 'none';
}

// ── Tải danh sách tài liệu ────────────────────────────────────────
async function loadDocumentList() {
  try {
    const params = new URLSearchParams();
    if (state.sidebarGradeFilter) params.set('grade', state.sidebarGradeFilter);
    const r = await fetch(`/api/documents?${params}`);
    const docs = await r.json();
    renderDocList(docs);
  } catch { /* ignore */ }
}

const DOC_TYPE_LABEL = {
  'de_thi': 'Đề thi', 'phieu_bai_tap': 'Phiếu BT', 'bai_giang': 'Bài giảng', 'khac': 'Khác'
};

function renderDocList(docs) {
  const list = $('doc-list');
  if (!list) return;
  list.innerHTML = '';
  if (!docs.length) {
    list.innerHTML = '<div style="text-align:center;color:var(--text-muted);font-size:12px;padding:20px;">Chưa có tài liệu nào</div>';
    return;
  }
  docs.forEach(doc => {
    const item = el('div', 'doc-item' + (doc.id === state.savedDocId ? ' active' : ''));
    const typeLabel = DOC_TYPE_LABEL[doc.doc_type] || doc.doc_type || '';

    const row = el('div', 'doc-item-row');

    // Tên tài liệu — click đúp để đổi tên
    const nameEl = el('div', 'doc-name', escHtml(doc.title));
    nameEl.title = 'Click đúp để đổi tên';
    nameEl.addEventListener('dblclick', (e) => {
      e.stopPropagation();
      startRename(nameEl, doc);
    });

    const delBtn = el('button', 'doc-del-btn', ic('dong'));
    delBtn.title = 'Xóa tài liệu này'; delBtn.setAttribute('aria-label', delBtn.title);
    delBtn.addEventListener('click', (e) => confirmDeleteDoc(e, doc.id));

    row.appendChild(nameEl);
    row.appendChild(delBtn);

    const meta = el('div', 'doc-meta');
    if (typeLabel) {
      const tb = el('span', 'doc-badge', typeLabel); meta.appendChild(tb);
    }
    if (doc.grade) {
      const gb = el('span', 'doc-badge grade', 'Lớp ' + doc.grade); meta.appendChild(gb);
    }
    meta.appendChild(el('span', '', formatDate(doc.updated_at)));

    item.appendChild(row);
    item.appendChild(meta);
    item.addEventListener('click', () => openDocument(doc.id));
    list.appendChild(item);
  });
}

function startRename(nameEl, doc) {
  const input = document.createElement('input');
  input.type = 'text';
  input.value = doc.title;
  input.className = 'doc-rename-input';
  input.style.cssText = 'width:100%;border:1px solid var(--accent);border-radius:3px;padding:2px 5px;font-size:13px;font-family:inherit;outline:none;';

  nameEl.replaceWith(input);
  input.focus();
  input.select();

  const commit = async () => {
    const newTitle = input.value.trim();
    if (!newTitle || newTitle === doc.title) {
      input.replaceWith(nameEl); return;
    }
    try {
      await fetch(`/api/documents/${doc.id}`, {
        method: 'PUT', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...doc, title: newTitle }),
      });
      doc.title = newTitle;
      nameEl.textContent = newTitle;
      // Cập nhật tiêu đề nếu đang mở chính tài liệu đó
      if (state.savedDocId === doc.id && state.currentDoc) {
        state.currentDoc.title = newTitle;
        const titleInput = document.querySelector('.doc-title-input');
        if (titleInput) titleInput.value = newTitle;
        updateTopbarDoc();
      }
      showToast('Đã đổi tên', 'success', 2000);
    } catch (e) {
      showToast('Lỗi đổi tên', 'error');
    }
    input.replaceWith(nameEl);
  };

  input.addEventListener('blur', commit);
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter')  { e.preventDefault(); input.blur(); }
    if (e.key === 'Escape') { input.value = doc.title; input.blur(); }
  });
}

async function confirmDeleteDoc(e, docId) {
  e.stopPropagation();
  if (!confirm('Xóa tài liệu này khỏi thư viện?')) return;
  try {
    await fetch(`/api/documents/${docId}`, { method: 'DELETE' });
    if (state.savedDocId === docId) {
      state.currentDoc = null;
      state.savedDocId = null;
      $('editor-content').innerHTML = '';
      const badge = $('q-count-badge');
      if (badge) badge.textContent = '0 câu';
      state.hasUnsavedChanges = false;
      updateUnsavedIndicator();          // thanh trên về "Chưa mở tài liệu"
      const btnInfo = $('btn-doc-info');
      if (btnInfo) btnInfo.disabled = true;
    }
    showToast('Đã xóa tài liệu', 'success');
    loadDocumentList();
  } catch (e) {
    showToast('Lỗi xóa: ' + e.message, 'error');
  }
}

async function openDocument(docId) {
  if (!confirmDiscardChanges()) return;
  showLoading('Đang mở tài liệu...');
  try {
    const r = await fetch(`/api/documents/${docId}`);
    const data = await r.json();
    if (data.error) { showToast(data.error, 'error'); return; }

    // Ghép metadata (grade, chapter, semester, doc_type) vào content
    const doc = data.content || data;
    doc.grade    = doc.grade    ?? data.grade;
    doc.chapter  = doc.chapter  ?? data.chapter;
    doc.semester = doc.semester ?? data.semester;
    doc.doc_type = doc.doc_type ?? data.doc_type;
    doc.title    = doc.title    || data.title;

    state.currentDoc = doc;
    state.savedDocId = docId;
    hideAIReview();
    renderOriginalPanel({ name: doc.title }, doc);
    renderEditorPanel(doc);
    showToast('Đã mở: ' + doc.title, 'success');
  } catch (e) {
    showToast('Lỗi: ' + e.message, 'error');
  } finally {
    hideLoading();
  }
}

// ── Phạm vi kiến thức ràng buộc AI giải bài ──────────────────────
let curriculumTree = null;   // {"10": {ten, chuong:[{id,ten}]}, ...}
let scopeDraft = { mode: 'khong_rang_buoc' };

function currentScope() {
  return (state.currentDoc && state.currentDoc.ai_scope) || { mode: 'khong_rang_buoc' };
}

// App tự nhận từng câu thuộc bài nào của sách Kết nối tri thức (core/dinh_huong.py, không gọi AI): AI giải theo công thức của bài đó,
// chỉ vẽ loại hình hợp với bài. {nhan, bai: [{ma, ten, cau}], cua: {id câu: mã bài}, chua_ro}
async function nhanBai() {
  const doc = state.currentDoc;
  state.baiNhan = null;
  if (!doc) return null;
  try {
    const r = await fetch('/api/curriculum/nhan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ document: doc }) });
    const d = await r.json();
    if (!d.error && state.currentDoc === doc) state.baiNhan = d;
  } catch (e) { /* mất kết nối: máy chủ tự nhận lại lúc giải */ }
  return state.baiNhan;
}

// Gửi riêng một câu thì câu đó mất ngữ cảnh của cả đề: gửi kèm tên tài liệu, lớp và bài app đã nhận
async function nguCanhGiai(q) {
  const d = state.currentDoc || {}, b = await nhanBai(), ma = b && b.cua && b.cua[q.id];
  return { title: d.title || '', grade: d.grade || null, chapter: d.chapter || '', ai_scope: { ...(d.ai_scope || {}), ...(ma ? { bai: { [q.id]: ma } } : {}), ...(b && b.xa && b.xa.length ? { xa: b.xa } : {}) } };   // xa: cả đề học tới chương nào
}

function updateScopeChip() {
  const chip = $('scope-chip');
  if (!chip) return;
  const s = currentScope();
  let label = 'tự nhận theo sách' + (state.baiNhan && state.baiNhan.nhan ? ' (' + state.baiNhan.nhan + ')' : '');
  if (s.mode === 'tuy_chinh') {
    label = 'Tùy chỉnh';
  } else if (s.mode === 'chuong_trinh' && s.grade) {
    const g = curriculumTree && curriculumTree[String(s.grade)];
    const ch = g && g.chuong.find(c => c.id === s.chapter_id);
    label = 'Lớp ' + s.grade + (ch ? ' · ' + (s.cumulative === false ? 'chỉ ' : '') + ch.ten : '');
  }
  chip.innerHTML = ic('cai-dat') + ' Phạm vi: ' + escHtml(label); chip.dataset.label = label;
  const on = s.mode === 'chuong_trinh' || s.mode === 'tuy_chinh';
  chip.style.background = on ? 'var(--navy)' : '';
  chip.style.color = on ? '#fff' : '';
  chip.style.borderColor = on ? 'var(--navy)' : '';
}

async function loadCurriculum() {
  if (curriculumTree) return curriculumTree;
  try {
    const r = await fetch('/api/curriculum');
    curriculumTree = await r.json();
  } catch (e) {
    curriculumTree = {};
  }
  return curriculumTree;
}

async function openScopeModal() {
  if (!state.currentDoc) { showToast('Chưa có tài liệu', 'warning'); return; }
  await loadCurriculum();

  const s = currentScope();
  scopeDraft = JSON.parse(JSON.stringify(s));

  // Nạp dropdown lớp
  const gSel = $('scope-grade');
  gSel.innerHTML = '';
  Object.keys(curriculumTree).forEach(g => {
    const o = document.createElement('option');
    o.value = g; o.textContent = curriculumTree[g].ten;
    gSel.appendChild(o);
  });
  // Mặc định theo lớp của tài liệu nếu chưa từng đặt phạm vi
  const gradeInit = s.grade || state.currentDoc.grade || Object.keys(curriculumTree)[0];
  gSel.value = String(gradeInit);
  fillScopeChapters(String(gradeInit), s.chapter_id);

  $('scope-only-chapter').checked = s.cumulative === false;
  $('scope-allow').value = s.allow || '';
  $('scope-deny').value = s.deny || '';

  scopeSetMode(s.mode || 'khong_rang_buoc');
  $('scope-modal').classList.add('show');
}

function fillScopeChapters(grade, selectedId) {
  const cSel = $('scope-chapter');
  cSel.innerHTML = '';
  const g = curriculumTree[grade];
  if (!g) return;
  g.chuong.forEach(c => {
    const o = document.createElement('option');
    o.value = c.id; o.textContent = c.ten;
    cSel.appendChild(o);
  });
  // Chưa chọn → mặc định chương cuối (đã học hết lớp)
  cSel.value = (selectedId && g.chuong.some(c => c.id === selectedId))
    ? selectedId : g.chuong[g.chuong.length - 1].id;
}

function scopeOnGradeChange() {
  fillScopeChapters($('scope-grade').value, null);
  scopePreview();
}

function scopeSetMode(mode) {
  scopeDraft.mode = mode;
  ['khong_rang_buoc', 'chuong_trinh', 'tuy_chinh'].forEach(m => {
    const el = $('scope-opt-' + m);
    if (el) el.classList.toggle('active', m === mode);
  });
  $('scope-ct-box').style.display     = mode === 'chuong_trinh' ? 'block' : 'none';
  $('scope-custom-box').style.display = mode === 'tuy_chinh'    ? 'block' : 'none';
  scopePreview();
}

function scopeCollect() {
  const mode = scopeDraft.mode || 'khong_rang_buoc';
  if (mode === 'chuong_trinh') {
    return { mode, grade: parseInt($('scope-grade').value),
             chapter_id: $('scope-chapter').value,
             cumulative: !$('scope-only-chapter').checked };
  }
  if (mode === 'tuy_chinh') {
    return { mode, allow: $('scope-allow').value.trim(), deny: $('scope-deny').value.trim() };
  }
  return { mode: 'khong_rang_buoc' };
}

let scopePreviewTimer = null;
function scopePreview() {
  const wrap = $('scope-preview-wrap');
  const scope = scopeCollect();
  clearTimeout(scopePreviewTimer);
  const nhan = $('scope-preview-nhan');
  if (nhan) nhan.textContent = scope.mode === 'khong_rang_buoc' ? 'App nhận ra các câu thuộc:' : 'Đoạn ràng buộc sẽ gửi cho AI:';
  if (scope.mode === 'khong_rang_buoc') {
    const b = state.baiNhan;
    $('scope-preview').textContent = !b ? '' : [...b.bai.map(x => `${x.ten}: ${x.cau.length} câu`), ...(b.chua_ro ? [`Chưa rõ bài: ${b.chua_ro} câu (AI giải theo đề)`] : [])].join('\n');
    wrap.style.display = b && (b.bai.length || b.chua_ro) ? 'block' : 'none';
    return;
  }
  scopePreviewTimer = setTimeout(async () => {
    try {
      const r = await fetch('/api/curriculum/preview', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ scope }),
      });
      const d = await r.json();
      if (d.text) {
        $('scope-preview').textContent = d.text;
        wrap.style.display = 'block';
      } else {
        wrap.style.display = 'none';
      }
    } catch (e) { wrap.style.display = 'none'; }
  }, 250);
}

function scopeSave() {
  if (!state.currentDoc) return;
  state.currentDoc.ai_scope = scopeCollect();
  markUnsaved();
  updateScopeChip();
  closeModal('scope-modal');
  showToast('Đã áp dụng phạm vi: ' + ($('scope-chip').dataset.label || ''),
            'success');
}

// ── AI Giải bài ───────────────────────────────────────────────────
// Câu nhắc tới hình mà trong đề không còn hình nào (Thầy đã xoá, hoặc nhập bị sót): AI chỉ đoán theo chữ
const NHAC_HINH_RE = new RegExp([
  // như hình, trên hình, quan sát sơ đồ… — không tính hình học (hình chữ nhật), hình dạng, màn hình, mô hình
  '(?:như|trong|ở|theo|từ|cho|trên|vào|xem|quan\\s*sát|dựa\\s*vào|ứng\\s*với)\\s+(?:các\\s+|những\\s+|hai\\s+)?(?:hình(?!\\s*(?:thành|dạng|thức|học|chữ|vuông|tròn|tam|bình|thoi|chiếu|trụ|cầu|lập|phẳng|thang|nón|hộp|sin|elip|ảnh))|sơ\\s*đồ)',
  '(?:như|cho|xem|quan\\s*sát)\\s+(?:các\\s+|những\\s+|hai\\s+)?đồ\\s*thị',
  // "trên đồ thị (v – t), diện tích…" nói về đồ thị nói chung thì không tính
  '(?:ở|theo|từ|trên|vào)\\s+(?:các\\s+|những\\s+|hai\\s+)?đồ\\s*thị(?!\\s*(?:\\(|độ|vận|gia|li|toạ|tọa|hàm|của|sự|quãng|[pvxatd]\\s*[-–,)]))',
  'đồ\\s*thị[^.?!]{0,80}như\\s+(?:sau|hình)',
  '(?<!(?:màn|mô|địa|truyền|điển|loại)\\s)hình\\s+(?:vẽ|bên|dưới|trên|sau|này|\\d)',
  '(?:hình\\s*ảnh|ảnh|đồ\\s*thị|sơ\\s*đồ|giản\\s*đồ|biểu\\s*đồ)\\s+(?:chụp\\s+)?(?:bên|dưới|sau|hình|ở\\s+(?:bên|dưới))',
  '\\(\\s*hình',
].join('|'), 'i');
// "Đồ thị nào sau đây…": cần hình khi các phương án không phải là câu chữ
const HINH_NAO_RE = /(?:hình|đồ\s*thị|sơ\s*đồ|giản\s*đồ|biểu\s*đồ)\s+nào|(?:nào|sau\s*đây)\s+là\s+đồ\s*thị/i;

function thieuHinh(q) {
  const dau = groupInfo(q)?.leader || q;
  const co = (q.images || []).length || (dau.shared_images || []).length || (q.option_images || []).some(x => (x || []).length);
  if (co) return false;
  const chu = [q.text, ...(q.sub_items || []), dau.shared_context || ''].join('\n').normalize('NFC');
  if (NHAC_HINH_RE.test(chu)) return true;
  const pa = (q.options || []).map(o => String(o).normalize('NFC').replace(/^\s*\(?[A-D]\s*[.):]?\s*/, '').trim());
  if (pa.length && pa.every(o => /^(?:hình|đồ\s*thị|sơ\s*đồ)\s*\(?\s*(?:[a-d]|\d+)\s*\)?\s*\.?$/i.test(o))) return true;
  return HINH_NAO_RE.test(chu) && pa.join('').replace(/[^\p{L}]/gu, '').length < 40;
}

// true = giải tiếp. Bấm Huỷ thì đưa Thầy tới câu đầu tiên thiếu hình
function hoiThieuHinh(qs) {
  const thieu = qs.filter(thieuHinh);
  if (!thieu.length) return true;
  const ke = ds => ds.slice(0, 12).map(q => `${q.kind === 'vi_du' ? 'Ví dụ' : 'Câu'} ${q.number}`).join(', ') + (ds.length > 12 ? '…' : '');
  // Số câu lặp giữa các phần → ghi kèm tên phần
  const phan = (state.currentDoc?.sections || []).map(s => [s.label || 'Phần không tên', (s.questions || []).filter(q => thieu.includes(q))])
    .filter(([, ds]) => ds.length);
  const ds = phan.length < 2 ? ' ' + ke(thieu) + '.'
    : phan.slice(0, 8).map(([ten, x]) => `\n- ${ten.length > 45 ? ten.slice(0, 45) + '…' : ten}: ${ke(x)}`).join('') + (phan.length > 8 ? '\n- …' : '');
  if (confirm(`${thieu.length} câu nhắc tới hình nhưng chưa có hình:${ds}\n`
    + 'AI sẽ chỉ đoán theo chữ nên dễ giải sai.\n\nBấm OK để vẫn giải, Huỷ để thêm hình trước.')) return true;
  document.getElementById(`sol-${thieu[0].id}`)?.closest('.question-card')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
  return false;
}

async function solveAll() {
  if (!state.currentDoc) { showToast('Chưa có tài liệu', 'warning'); return; }
  if (!state.isOnline) { showToast('Không có kết nối internet', 'error'); return; }
  if (state.isSolving) { showToast('AI đang giải — vui lòng chờ...', 'warning'); return; }
  if (!hoiThieuHinh(tlAllQuestions())) return;
  // Lời giải Thầy đã có sẵn trong tệp: đừng để AI lẳng lặng ghi đè
  if (state.giaiSan?.so && state.giaiSan.doc === state.currentDoc) {
    if (!confirm(`Tệp này có sẵn ${state.giaiSan.so} lời giải. AI giải cả đề sẽ thay hết các lời giải đó.\n\nBấm OK để AI giải lại từ đầu, Huỷ để giữ lời giải của tệp (câu nào thiếu thì giải riêng câu đó).`)) return;
    state.giaiSan = null;
  }
  state.isSolving = true;

  showAIStatus('AI đang giải bài...');
  showLoading('AI đang giải bài — vui lòng chờ...');

  try {
    const r = await fetch('/api/ai/solve/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ document: state.currentDoc, doc_id: state.savedDocId }),
    });

    if (!r.ok) {
      const err = await r.json().catch(() => ({}));
      showToast(err.error || `Lỗi server ${r.status}`, 'error');
      return;
    }

    const reader  = r.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    // Gắn lời giải vào đề + vẽ lại ô lời giải; trả số câu đã gắn
    const applySolutions = (solutions, hinh = {}, hong = []) => {
      let cnt = 0;
      // Câu AI không giải được: đang có lời giải thì giữ nguyên cả chữ lẫn hình, không đè dòng báo lên
      hong.forEach(id => { const q = azotaFindQ(id); if (q && giaiTot(q)) delete solutions[id]; });
      tlAllQuestions().forEach(q => { if (solutions[q.id] || hinh[q.id]) ganHinhGiai(q, hinh[q.id]); });
      state.currentDoc.sections?.forEach(sec => {
        sec.questions?.forEach(q => {
          if (solutions[q.id]) {
            q.ai_solution = solutions[q.id];
            q.show_solution = true;
            const box = document.getElementById(`sol-${q.id}`);
            if (box) {
              box.classList.remove('hidden');
              const textEl = box.querySelector('.sol-text');
              if (textEl) {
                textEl.textContent = q.ai_solution;
                textEl.style.color = 'var(--text)';
                rerenderMath(textEl);
              }
            }
            cnt++;
          }
        });
      });
      if (cnt) markUnsaved();     // lời giải mới chưa nằm trong Thư viện → thanh trên phải báo chưa lưu
      return cnt;
    };

    const processLine = (line) => {
        if (!line.startsWith('data: ')) return;
        let event;
        try { event = JSON.parse(line.slice(6)); }
        catch (pe) { console.warn('SSE JSON lỗi:', pe, line.slice(0, 120)); return; }

        if (event.type === 'chunk') {
          const preview = boEmoji(event.text).replace(/\n/g, ' ').slice(0, 50);
          showAIStatus(`AI đang giải... ${preview}`);

        } else if (event.type === 'partial') {
          // Đề được chia nhiều phần giải song song — phần nào xong hiện ngay phần đó
          applySolutions(event.solutions || {}, event.figures);
          const prog = `AI đang giải — đã xong ${event.done}/${event.total} câu...`;
          showAIStatus(prog);
          $('loading-text').textContent = prog;

        } else if (event.type === 'notice') {
          // Đường gọi AI hỏng giữa chừng (9Router hết lượt…) → server đã tự chuyển
          showToast(event.text, 'warning', 12000);

        } else if (event.type === 'done') {
          const cnt = applySolutions(event.solutions || {}, event.figures, event.khong_giai) - (event.khong_giai || []).filter(id => (event.solutions || {})[id]).length;
          if ((event.khong_giai || []).length)
            showToast(`AI chưa giải được ${event.khong_giai.length} câu. Câu nào đang có lời giải thì giữ nguyên; bấm Giải lại ở từng câu để thử tiếp.`, 'warning', 10000);
          const nHinh = Object.keys(event.figures || {}).length;
          if (nHinh) showToast(`Đã vẽ hình vectơ cho ${nHinh} lời giải.`, 'success', 5000);
          baoHinhLoi(event.hinh_loi);
          showToast(`AI đã giải ${cnt} câu! Bấm Xuất → Đề Azota để ra file form Azota.`, 'success', 5000);
          showAIStatus('');

        } else if (event.type === 'error') {
          showToast(event.text, 'error');
          showAIReview(event.text, 'error');
          showAIStatus('');
        }
    };

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const lines = buffer.split('\n');
      buffer = lines.pop();
      for (const line of lines) processLine(line);
    }
    // Flush phần còn lại — nếu event 'done' cuối không kèm '\n' thì toàn bộ
    // lời giải nằm trong buffer, bỏ qua là mất sạch dù server đã giải xong
    buffer += decoder.decode();
    if (buffer.trim()) processLine(buffer.trim());
  } catch (e) {
    showToast('Lỗi AI: ' + e.message, 'error');
  } finally {
    state.isSolving = false;
    hideLoading();
  }
}

async function reviewDoc() {
  if (!state.currentDoc) { showToast('Chưa có tài liệu', 'warning'); return; }
  if (!state.isOnline) { showToast('Không có kết nối internet', 'error'); return; }
  showLoading('AI đang nhận xét đề...');
  try {
    const r = await fetch('/api/ai/review', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ document: state.currentDoc }),
    });
    const data = await r.json();
    if (data.error) { showToast(data.error, 'error'); return; }
    showAIReview(data.review);
    // Máy chủ báo đã tự chuyển khóa (9Router bị chặn → khóa Gemini trực tiếp)
    (data.notices || []).forEach(t => showToast(t, 'warning', 12000));
  } catch (e) {
    showToast('Lỗi: ' + e.message, 'error');
  } finally {
    hideLoading();
  }
}

const giaiTot = q => !!(q.ai_solution || '').trim() && !q.ai_solution.startsWith('[AI không giải được');

// Câu cần hình mà chưa vẽ được: nói rõ vì sao (dữ kiện AI khai lệch đề thì lời giải cũng nên xem lại)
function baoHinhLoi(loi) {
  const ds = Object.entries(loi || {});
  if (!ds.length) return;
  const ten = ds.slice(0, 4).map(([id, l]) => { const q = azotaFindQ(id); return `${q && q.kind === 'vi_du' ? 'Ví dụ' : 'Câu'} ${q ? q.number : '?'}: ${l}`; });
  showToast(`${ds.length} lời giải chưa có hình:\n${ten.join('\n')}` +
    (ds.length > 4 ? `\n… và ${ds.length - 4} câu nữa` : ''), 'warning', 15000);
}

async function solveOne(q, card, btn) {
  if (!state.isOnline) { showToast('Không có kết nối internet', 'error'); return; }
  if (!hoiThieuHinh([q])) return;

  // Spinner trên nút
  const origHtml = btn.innerHTML;
  btn.innerHTML = ic('dong-ho');
  btn.disabled = true;

  // Câu ghép: câu sau trong nhóm không tự mang đoạn dữ liệu chung → gửi kèm,
  // không thì AI giải câu đó thiếu đề
  const g = groupInfo(q);
  const sendQ = (g && g.leader !== q)
    ? Object.assign({}, q, { shared_context: g.leader.shared_context || '',
                             shared_images: g.leader.shared_images || [], group_id: '' })
    : q;

  // Tạo doc tạm chỉ có 1 section với 1 câu. Phần Trả lời ngắn phải nói rõ với AI: đáp số là số nguyên / thập phân (Azota)
  const sec = (state.currentDoc?.sections || []).find(s => (s.questions || []).includes(q));
  const ngan = sec?.type === 'tra_loi_ngan';
  const miniDoc = {
    ...await nguCanhGiai(q),      // phạm vi kiến thức + bài học của câu: thiếu thì giải từng câu mất định hướng
    sections: [{ id: 'tmp', type: ngan ? 'tra_loi_ngan' : 'khac', label: ngan ? sec.label || '' : '', intro: ngan ? sec.intro || '' : '',
                  questions: [sendQ], is_theory: false }]
  };

  try {
    const r = await fetch('/api/ai/solve', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ document: miniDoc, doc_id: state.savedDocId }),
    });
    const data = await r.json();
    if (data.error) { showToast(data.error, 'error'); return; }
    (data.notices || []).forEach(t => showToast(t, 'warning', 12000));

    const sol = data.solutions?.[q.id];
    if ((data.khong_giai || []).includes(q.id) && giaiTot(q)) {
      showToast('AI chưa giải được câu này. Lời giải cũ được giữ nguyên, Thầy bấm Giải lại lần nữa.', 'warning', 8000);
    } else if (sol) {
      q.ai_solution = sol;
      q.show_solution = true;
      ganHinhGiai(q, (data.figures || {})[q.id]);
      baoHinhLoi(data.hinh_loi);
      const box = card.querySelector('.solution-box');
      if (box) {
        box.classList.remove('hidden');
        const textEl = box.querySelector('.sol-text');
        if (textEl) { textEl.textContent = sol; textEl.style.color = 'var(--text)'; rerenderMath(textEl); }
      }
      // Cập nhật nút ẩn/hiện
      const btnToggle = card.querySelector('.q-toggle-btn');
      if (btnToggle) btnToggle.innerHTML = ic('mat');
      markUnsaved();
      showToast('Đã giải xong câu ' + q.number, 'success', 2000);
    }
  } catch (e) {
    showToast('Lỗi AI: ' + e.message, 'error');
  } finally {
    btn.innerHTML = origHtml;
    btn.disabled = false;
  }
}

function showAIStatus(text) {
  const el = $('ai-status-text');
  if (el) el.textContent = boEmoji(text);
}

function showAIReview(text, type = '') {
  const box = $('ai-review-box');
  if (!box) return;
  text = String(text || '');
  // Máy chủ trả lỗi của AI dưới dạng chữ "Lỗi: …" trong chính ô nhận xét → tô kiểu lỗi
  const err = type === 'error' || /^Lỗi\s*:/.test(text.trim());
  box.innerHTML = '';
  const head = el('div', 'rv-head', ic(err ? 'canh-bao' : 'tim') + '<b>' + (err ? 'AI báo lỗi' : 'Nhận xét của AI về đề') + '</b>');
  const x = el('button', 'rv-close', ic('dong'));
  x.title = 'Đóng ô nhận xét'; x.setAttribute('aria-label', x.title);
  x.onclick = hideAIReview;
  head.appendChild(x);
  const body = el('div', 'rv-body');
  body.textContent = text;
  if (!err) rerenderMath(body);
  box.appendChild(head);
  box.appendChild(body);
  box.className = 'show' + (err ? ' error' : '');
  box.setAttribute('role', err ? 'alert' : 'status');
}

function hideAIReview() {
  const box = $('ai-review-box');
  if (box) { box.className = ''; box.innerHTML = ''; }
}

// ── Xuất file — 2 chế độ ─────────────────────────────────────────
async function exportAs(mode, fmt) {
  if (!state.currentDoc) { showToast('Chưa có tài liệu để xuất', 'warning'); return; }
  await doExportWith(fmt, mode === 'answer');
}

async function doExportWith(fmt, showSol) {
  showLoading(`Đang xuất ${fmt.toUpperCase()}...`);
  try {
    const r = await fetch(`/api/export/${fmt}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ document: state.currentDoc, show_solutions: showSol }),
    });
    if (!r.ok) {
      const err = await r.json().catch(() => ({}));
      showToast(err.error || 'Lỗi xuất file', 'error');
      return;
    }
    const modeLabel = showSol ? '(bản đáp án)' : '(bản học sinh)';
    const luu = await nhanFileXuat(r, (state.currentDoc.title || 'TaiLieu') + (showSol ? '_DapAn' : '_HocSinh') +
                                      (fmt === 'pdf' ? '.pdf' : '.docx'));
    showToast(`Xuất ${fmt.toUpperCase()} thành công ${modeLabel}!` + luu, 'success', 7000);
  } catch (e) {
    showToast('Lỗi: ' + e.message, 'error');
  } finally {
    hideLoading();
  }
}

// Nhận file vừa xuất: máy chủ đã chép vào thư mục lưu (header X-Saved-Name) thì KHÔNG tải nữa — tải thêm là
// thành hai bản trong Downloads. Máy chủ chép không được mới để trình duyệt tải. → dòng "đã lưu ở đâu" cho thông báo.
async function nhanFileXuat(r, tenTai) {
  const ten = decodeURIComponent(r.headers.get('X-Saved-Name') || '');
  if (ten) {
    r.body?.cancel().catch(() => {});
    return `\nFile: ${ten}` + savedDirsText(r);
  }
  const url = URL.createObjectURL(await r.blob());
  const a = document.createElement('a');
  a.href = url;
  a.download = tenTai;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
  return savedDirsText(r) + '\nApp không chép được vào thư mục lưu nên trình duyệt đã tải file về.';
}

// "\nĐã lưu vào: Downloads, OneDrive" — từ custom header X-Saved-Dirs của server
function savedDirsText(r) {
  const dirs = decodeURIComponent(r.headers.get('X-Saved-Dirs') || '').split('|').filter(Boolean);
  const labels = dirs.map(d => {
    if (d.toLowerCase().includes('google')) return 'Google Drive';
    if (d.toLowerCase().includes('onedrive')) return 'OneDrive';
    if (d.toLowerCase().includes('downloads')) return 'Downloads';
    return d.split(/[/\\]/).pop() || d;
  });
  return labels.length ? `\nĐã lưu vào: ${labels.join(', ')}` : '';
}

// ── Hộp thoại Xuất: một cửa cho 5 kiểu xuất ──────────────────────
// Cột trái chọn kiểu, bên phải là tuỳ chọn của kiểu đó. Tài liệu bài tập và Đề Azota có bảng soát:
// dữ liệu lấy từ máy chủ mỗi lần chọn (xuatNap); ô Thầy đã điền giữ nguyên tới khi đóng hộp.
const XUAT_KIEU = {
  student: { ten: 'Đề cho học sinh', fmt: true,
             note: 'Chỉ có đề, không có lời giải — để in hoặc gửi học sinh.' },
  answer:  { ten: 'Bản đáp án', fmt: true,
             note: 'Đề kèm lời giải sau từng câu.' },
  tailieu: { ten: 'Tài liệu bài tập', soat: 'Đang soát tài liệu…' },
  azota:   { ten: 'Đề Azota', soat: 'Đang soát đề theo form Azota…' },
  bang:    { ten: 'Bảng đáp án',
             note: 'File Excel chỉ gồm số câu và đáp án, không có lời giải dài.' },
};
const xuatState = { kieu: 'answer', fmt: 'pdf' };
try {
  const k = localStorage.getItem('xuat_kieu'), f = localStorage.getItem('xuat_fmt');
  if (k && XUAT_KIEU[k]) xuatState.kieu = k;
  if (f === 'pdf' || f === 'word') xuatState.fmt = f;
} catch { /* trình duyệt chặn localStorage → dùng mặc định */ }

const XUAT_MUC = { tailieu: 'tl-modal', azota: 'azota-modal' };   // mục có bảng soát trong hộp Xuất
let xuatLuot = 0;                 // tăng mỗi lần đổi kiểu / đóng hộp → bỏ kết quả soát về muộn
let xuatDaNap = {};               // kiểu đã điền giá trị mặc định trong lần mở này

function openXuat(kieu) {
  if (!state.currentDoc) { showToast('Chưa có tài liệu để xuất', 'warning'); return Promise.resolve(); }
  if (XUAT_KIEU[kieu]) xuatState.kieu = kieu;
  xuatDaNap = {};
  azotaChanged = false;
  $('xuat-modal').classList.add('show');
  return xuatNap();
}

function xuatChon(kieu) {
  if (!XUAT_KIEU[kieu]) return;
  xuatState.kieu = kieu;
  try { localStorage.setItem('xuat_kieu', kieu); } catch { /* bỏ qua */ }
  return xuatNap();
}

// Hiện mục của kiểu đang chọn; kiểu có bảng soát thì soát lại đề trước rồi mới hiện
async function xuatNap() {
  const k = xuatState.kieu, luot = ++xuatLuot, muc = XUAT_MUC[k], cho = $('xuat-cho');
  xuatRender();
  $('xuat-don').hidden = !!muc;
  Object.values(XUAT_MUC).forEach(id => { $(id).hidden = true; });
  cho.hidden = !muc;
  $('xuat-opt').scrollTop = 0;
  if (!muc) return;
  $('xuat-go').disabled = true;
  cho.className = 'xuat-cho';
  cho.innerHTML = ic('dong-ho') + ' ' + XUAT_KIEU[k].soat;
  let loi = '';
  try {
    loi = await (k === 'azota' ? azotaNap : tlNap)(!xuatDaNap[k], () => luot !== xuatLuot);
  } catch (e) {
    loi = e.message || 'Không soát được tài liệu';
  }
  if (luot !== xuatLuot) return;                 // Thầy đã chọn kiểu khác hoặc đóng hộp
  if (loi) {
    cho.className = 'xuat-cho loi';
    cho.innerHTML = ic('canh-bao') + ' ' + escHtml(loi);
    const b = el('button', 'btn btn-secondary', 'Thử lại');
    b.onclick = xuatNap;
    cho.appendChild(b);
    return;
  }
  xuatDaNap[k] = true;
  cho.hidden = true;
  $(muc).hidden = false;
  xuatNut();
}

// Nhãn nút Xuất theo kiểu đang chọn
function xuatNut() {
  const k = xuatState.kieu, n = ['goc', 'hs', 'gv'].filter(b => $('tl-ban-' + b).checked).length;
  const chu = k === 'tailieu' ? (n ? `Xuất ${n} bản` : 'Xuất tài liệu')
    : k === 'azota' ? 'Xuất file Azota' : k === 'bang' ? 'Xuất Excel'
    : xuatState.fmt === 'word' ? 'Xuất Word' : 'Xuất PDF';
  $('xuat-go').innerHTML = ic('xuat') + ' ' + chu;
  $('xuat-go').disabled = k === 'tailieu' && !n;
  $('xuat-tach').hidden = k !== 'tailieu';
}

function xuatDinhDang(fmt) {
  xuatState.fmt = fmt === 'word' ? 'word' : 'pdf';
  try { localStorage.setItem('xuat_fmt', xuatState.fmt); } catch { /* bỏ qua */ }
  xuatRender();
}

function xuatRender() {
  const k = xuatState.kieu, cfg = XUAT_KIEU[k];
  Object.keys(XUAT_KIEU).forEach(key => {
    const b = $('xuat-k-' + key);
    if (!b) return;
    b.classList.toggle('on', key === k);
    b.setAttribute('aria-checked', key === k ? 'true' : 'false');
  });
  $('xuat-opt-title').textContent = 'Tuỳ chọn của “' + cfg.ten + '”';
  $('xuat-fmt-row').style.display = cfg.fmt ? '' : 'none';
  ['pdf', 'word'].forEach(f => {
    const b = $('xuat-fmt-' + f);
    b.classList.toggle('on', f === xuatState.fmt);
    b.setAttribute('aria-pressed', f === xuatState.fmt ? 'true' : 'false');
  });
  let note = cfg.note || '';
  if (cfg.fmt && xuatState.fmt === 'word') {
    note += ' Công thức trong file Word ở dạng $…$ — Thầy chạy AIOMT hoặc VPT để thành công thức.';
  }
  $('xuat-note').textContent = note;

  // Dòng số liệu của tài liệu đang mở
  let tong = 0, coGiai = 0;
  (state.currentDoc?.sections || []).forEach(sec => (sec.questions || []).forEach(q => {
    tong++;
    if ((q.ai_solution || '').trim()) coGiai++;
  }));
  const info = $('xuat-info');
  info.textContent = tong + ' câu · ' + coGiai + ' câu đã có lời giải';
  info.classList.toggle('warn', k === 'answer' && tong > 0 && coGiai === 0);
  if (k === 'answer' && tong > 0 && coGiai === 0) {
    info.textContent += ' — chưa câu nào có lời giải, bản đáp án sẽ giống bản học sinh.';
  }
  xuatNut();
}

async function doXuat() {
  const k = xuatState.kieu;
  if (k === 'tailieu') return doExportTL();      // hộp ở lại: kết quả từng bản hiện ngay trong mục
  if (k === 'azota') return doExportAzota();
  closeModal('xuat-modal');
  if (k === 'student' || k === 'answer') return exportAs(k, xuatState.fmt);
  if (k === 'bang') return exportAnswerTable();
}

async function exportAnswerTable() {
  if (!state.currentDoc) { showToast('Chưa có tài liệu', 'warning'); return; }
  showLoading('Đang tạo bảng đáp án...');
  try {
    const r = await fetch('/api/export/answer_table', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ document: state.currentDoc }),
    });
    if (!r.ok) { showToast('Lỗi xuất bảng đáp án', 'error'); return; }
    const luu = await nhanFileXuat(r, 'BangDapAn_' + (state.currentDoc.title || 'TaiLieu') + '.xlsx');
    showToast('Đã xuất bảng đáp án!' + luu, 'success', 7000);
  } catch (e) {
    showToast('Lỗi: ' + e.message, 'error');
  } finally {
    hideLoading();
  }
}

// ── Xuất đề Azota (core/azota_export.py) ──────────────────────────
// Bảng đáp án do server dựng (cùng quy tắc với file xuất). Thầy chọn lại đáp án →
// ghi vào q.correct_answer: trắc nghiệm 'B' · đúng/sai 'ĐSĐ?' (? = theo AI) · trả lời ngắn '1,9'
let azotaData = null;
let azotaChanged = false;
const AZ_KIND = { mcq: 'Nhiều lựa chọn', tf: 'Đúng/Sai', short: 'Trả lời ngắn', essay: 'Tự luận' };

function azotaFindQ(id) {
  for (const s of state.currentDoc?.sections || [])
    for (const q of s.questions || []) if (q.id === id) return q;
  return null;
}

async function azotaFetchPreview() {
  const r = await fetch('/api/export/azota/preview', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ document: state.currentDoc }),
  });
  const data = await r.json().catch(() => ({ error: 'Máy chủ trả lời không hợp lệ' }));
  if (!r.ok || data.error) throw new Error(data.error || 'Lỗi soát đề Azota');
  return data;
}

function openAzota() { return openXuat('azota'); }

// Nạp mục Đề Azota. lanDau: điền giá trị mặc định vào các ô. cu(): kết quả về muộn → bỏ. → câu báo lỗi hoặc ''
async function azotaNap(lanDau, cu) {
  const d = await azotaFetchPreview();
  if (cu()) return '';
  if (!d.n_questions) return 'Tài liệu chưa có câu hỏi nào để đưa vào đề Azota';
  azotaData = d;
  azotaUndo = null;                    // mức độ có thể đã đổi ở mục khác → không hoàn tác đè lên
  if (lanDau) azotaDien();
  renderAzotaTable();
  return '';
}

function azotaDien() {
  azotaOpen.clear();
  $('az-title').value = azotaData.title_default || '';
  $('az-header').value = (azotaData.header_default || []).join('\n');
  $('az-with-sol').checked = azotaData.with_solutions_default !== false;
  $('az-lv-tag').checked = azotaData.level_tags_default !== false;
  $('az-lv-tf').checked = !!azotaData.tf_item_tags_default;
  $('az-lv-note').value = state.currentDoc.level_note || '';
  $('az-lv-note').onchange = () => {
    state.currentDoc.level_note = $('az-lv-note').value.trim();
    azotaChanged = true;
    markUnsaved();
  };
}

function closeAzota() { closeModal('xuat-modal'); }

async function azotaRefresh() {
  try {
    azotaData = { ...azotaData, ...(await azotaFetchPreview()) };
  } catch (e) {
    showToast(e.message, 'error');
    return;
  }
  renderAzotaTable();
}

function azotaSetAnswer(id, value) {
  const q = azotaFindQ(id);
  if (!q) return;
  q.correct_answer = value;
  azotaChanged = true;
  markUnsaved();
  azotaRefresh();
}

function azotaAnswerCell(row) {
  const cell = el('td', 'az-ans');
  const src = row.source === 'thay' ? 'Thầy' : row.source === 'ai' ? 'AI' : '';
  if (row.kind === 'mcq') {
    'ABCD'.split('').forEach((L, i) => {
      const b = el('button', 'az-opt' + (row.answer === L ? ' on' : ''));
      b.textContent = L; b.dataset.lv = L;
      b.disabled = i >= row.n_items;
      // Bấm lại đáp án Thầy đã chọn → bỏ chọn, quay về đáp án AI
      b.onclick = () => azotaSetAnswer(row.id, row.source === 'thay' && row.answer === L ? '' : L);
      cell.appendChild(b);
    });
  } else if (row.kind === 'tf') {
    const q = azotaFindQ(row.id);
    const cur = String(q?.correct_answer || '').replace(/[\s,;/|-]/g, '');
    const manual = /^[ĐđDdSs?]{4}$/.test(cur) ? cur.toUpperCase().replace(/D/g, 'Đ').split('') : ['?', '?', '?', '?'];
    (row.answer || '????').split('').forEach((ch, i) => {
      const b = el('button', 'az-opt az-tf ' + (ch === 'Đ' ? 'dung' : ch === 'S' ? 'sai' : ''));
      b.textContent = `${'abcd'[i]}) ${ch}`;
      b.disabled = i >= row.n_items;
      b.title = 'Bấm để đổi Đúng ↔ Sai';
      b.onclick = () => {
        manual[i] = ch === 'Đ' ? 'S' : 'Đ';
        azotaSetAnswer(row.id, manual.join(''));
      };
      cell.appendChild(b);
    });
  } else if (row.kind === 'short') {
    const inp = el('input', 'az-short');
    inp.value = row.answer;
    inp.placeholder = 'vd 1,9';
    inp.title = 'Tối đa 4 ký tự số, dấu phẩy thập phân';
    inp.onchange = () => azotaSetAnswer(row.id, inp.value.trim());
    inp.onkeydown = e => { if (e.key === 'Enter') inp.blur(); };
    cell.appendChild(inp);
  } else {
    cell.appendChild(el('span', 'az-muted', '—'));
  }
  if (src) cell.appendChild(el('span', 'az-src ' + row.source, src));
  return cell;
}

// ── Mức độ nhận thức (core/muc_do.py · docs/QUY-TAC-MUC-DO-NHAN-THUC.md) ──
// AI chỉ đề xuất → q.level_ai. Thầy duyệt → q.levels[ý] = {level, hash}: hash = băm bản đề lúc
// duyệt; sửa đề → server báo mức đó là "cũ" và không ghi vào file nữa.
const LV_CODES = ['B', 'H', 'VD', 'VDC'];
const LV_NAME = { B: 'Biết', H: 'Hiểu', VD: 'Vận dụng', VDC: 'Vận dụng cao' };
const LV_STATUS = { proposed: '', needs_review: 'cần xem', insufficient_data: 'thiếu dữ liệu', loi: 'AI lỗi' };
const LV_CTX = { abstract_model: 'mô hình', experiment: 'thí nghiệm', real_world: 'thực tế',
                 mixed: 'hỗn hợp', unspecified: '' };
const azotaOpen = new Set();          // câu đang mở dòng "căn cứ AI"
let azotaUndo = null;                  // {q.id: q.levels cũ} trước lần "Duyệt tất cả" gần nhất
const SRC_TO_LV = { NB: 'B', TH: 'H', VD: 'VD', VDC: 'VDC' };

function azotaSetLevels(row, changes) {
  const q = azotaFindQ(row.id);
  if (!q) return;
  azotaUndo = null;                    // Thầy sửa tay sau khi duyệt hàng loạt → không hoàn tác đè lên
  if (!q.levels || typeof q.levels !== 'object') q.levels = {};
  Object.entries(changes).forEach(([id, L]) => {
    if (L) q.levels[id] = { level: L, hash: row.lv.hash };
    else delete q.levels[id];
  });
  azotaChanged = true;
  markUnsaved();
  azotaRefresh();
}

function azotaAiItems(row) {
  const by = {};
  if (row.lv.ai_fresh) (row.lv.ai.items || []).forEach(x => { by[x.item] = x; });
  return by;
}

// Nhãn gốc trong đề ("Câu 3 (TH).") khác mức AI đề xuất / Thầy duyệt → nên xem (R13, T14)
function azotaSrcConflict(row) {
  const src = SRC_TO_LV[row.src_level];
  if (!src || row.kind === 'tf') return false;
  const cur = row.lv.approved.chung || (azotaAiItems(row).chung || {}).level;
  return !!cur && cur !== src;
}

// Câu cần Thầy liếc lại: còn ý chưa duyệt, AI ghi cần xem / thiếu dữ liệu / lỗi, khác nhãn gốc
function azotaNeedsLook(row) {
  const ai = azotaAiItems(row);
  return row.lv.ids.some(id => !row.lv.approved[id] ||
                               (ai[id] && ['needs_review', 'insufficient_data', 'loi'].includes(ai[id].status)))
    || azotaSrcConflict(row);
}

// Ý có đề xuất AI (đúng bản đề hiện tại, có mức) mà Thầy chưa duyệt
function azotaPendingAI() {
  const out = [];
  azotaData.parts.forEach(p => p.questions.forEach(row => {
    const ai = azotaAiItems(row);
    row.lv.ids.forEach(id => {
      if (!row.lv.approved[id] && ai[id] && ai[id].level)
        out.push({ row, id, level: ai[id].level, status: ai[id].status, roman: p.roman });
    });
  }));
  return out;
}

const azotaItemLabel = (roman, row, id) => `P.${roman} câu ${row.n}${id !== 'chung' ? ' ' + id + ')' : ''}`;

function azotaApproveAll() {
  const todo = azotaPendingAI();
  if (!todo.length) {
    showToast(azotaData.levels && azotaData.levels.n_ai ? 'Mọi đề xuất AI đã được duyệt'
      : 'Chưa có đề xuất AI — bấm "AI nhận diện mức độ" trước', 'warning');
    return;
  }
  const snap = {};
  todo.forEach(t => {
    const q = azotaFindQ(t.row.id);
    if (!q) return;
    if (!(t.row.id in snap)) snap[t.row.id] = JSON.parse(JSON.stringify(q.levels || {}));
    if (!q.levels || typeof q.levels !== 'object') q.levels = {};
    q.levels[t.id] = { level: t.level, hash: t.row.lv.hash };   // Thầy duyệt — chỉ ý CHƯA duyệt
  });
  azotaUndo = snap;
  azotaChanged = true;
  markUnsaved();
  // Ý không có mức (thiếu dữ liệu / AI lỗi / chưa phân tích) → phải chọn tay
  const miss = [];
  azotaData.parts.forEach(p => p.questions.forEach(row => {
    const ai = azotaAiItems(row);
    row.lv.ids.forEach(id => {
      if (!row.lv.approved[id] && !(ai[id] && ai[id].level)) miss.push(azotaItemLabel(p.roman, row, id));
    });
  }));
  const look = todo.filter(t => t.status === 'needs_review').map(t => azotaItemLabel(t.roman, t.row, t.id));
  const cut = a => a.slice(0, 8).join(', ') + (a.length > 8 ? `… (+${a.length - 8})` : '');
  let msg = `Đã duyệt ${todo.length} ý theo AI (mức Thầy đã chọn tay giữ nguyên).`;
  if (look.length) msg += `\nAI còn phân vân ${look.length} ý — nên liếc lại: ${cut(look)}.`;
  if (miss.length) msg += `\n${miss.length} ý chưa có mức, cần chọn tay: ${cut(miss)}.`;
  if (look.length || miss.length) msg += '\nTick "Chỉ hiện câu cần xem" để soát nhanh. Lỡ tay thì bấm nút Hoàn tác.';
  showToast(msg, look.length || miss.length ? 'warning' : 'success', 12000);
  azotaRefresh();
}

function azotaUndoApprove() {
  if (!azotaUndo) return;
  Object.entries(azotaUndo).forEach(([qid, lv]) => {
    const q = azotaFindQ(qid);
    if (q) q.levels = lv;
  });
  azotaUndo = null;
  azotaChanged = true;
  markUnsaved();
  showToast('Đã hoàn tác lần duyệt tất cả', 'info');
  azotaRefresh();
}

function renderLevelActions() {
  const n = azotaPendingAI().length;
  const b = $('az-lv-all');
  b.disabled = !n;
  b.innerHTML = ic('duyet') + (n ? ` Duyệt tất cả theo AI (${n} ý)` : ' Duyệt tất cả theo AI');
  $('az-lv-undo').hidden = !azotaUndo;
}

function azotaLevelCell(row) {
  const lv = row.lv, ai = azotaAiItems(row);
  const cell = el('td', 'az-lv');
  lv.ids.forEach(id => {
    const line = el('div', 'az-lv-line');
    if (id !== 'chung') line.appendChild(el('span', 'az-lv-id', id + ')'));
    const appr = lv.approved[id], old = lv.stale[id], a = ai[id];
    LV_CODES.forEach(L => {
      const b = el('button', 'az-lv-btn');
      b.textContent = L; b.dataset.lv = L;
      if (appr === L) b.classList.add('on');
      else if (!appr && a && a.level === L) b.classList.add('ai');
      if (!appr && old === L) b.classList.add('old');
      b.title = appr === L ? 'Thầy đã duyệt — bấm lại để bỏ duyệt'
        : (a && a.level === L ? `AI đề xuất ${LV_NAME[L]} — bấm để duyệt` : `Duyệt mức ${LV_NAME[L]}`) +
          (old === L ? ' (đã duyệt ở bản đề cũ)' : '');
      b.onclick = () => azotaSetLevels(row, { [id]: appr === L ? '' : L });
      line.appendChild(b);
    });
    // Đã duyệt theo AI mà AI ghi "cần xem" → vẫn hiện cờ (mờ) để Thầy biết chỗ AI phân vân
    if (a && LV_STATUS[a.status] && (!appr || (a.status === 'needs_review' && appr === a.level)))
      line.appendChild(el('span', 'az-lv-flag ' + a.status + (appr ? ' muted' : ''), LV_STATUS[a.status]));
    cell.appendChild(line);
  });
  if (azotaSrcConflict(row)) {
    const f = el('div', 'az-lv-line');
    f.appendChild(el('span', 'az-lv-flag needs_review', `≠ nhãn gốc ${escHtml(row.src_level)}`));
    cell.appendChild(f);
  }
  const acts = cell.firstElementChild || cell.appendChild(el('div', 'az-lv-line'));   // cùng hàng với 4 nút mức
  const accept = {};
  lv.ids.forEach(id => { if (!lv.approved[id] && ai[id] && ai[id].level) accept[id] = ai[id].level; });
  if (Object.keys(accept).length) {
    const b = el('button', 'az-lv-ok', ic('duyet') + ' Theo AI');
    b.title = 'Duyệt các ý chưa duyệt theo đề xuất của AI (đọc căn cứ ở nút thông tin trước)';
    b.onclick = () => azotaSetLevels(row, accept);
    acts.appendChild(b);
  }
  if (lv.ai) {
    const b = el('button', 'az-lv-info' + (azotaOpen.has(row.id) ? ' on' : ''), ic('thong-tin'));
    b.title = 'Xem căn cứ AI đưa ra'; b.setAttribute('aria-label', b.title);
    b.onclick = () => { azotaOpen.has(row.id) ? azotaOpen.delete(row.id) : azotaOpen.add(row.id); renderAzotaTable(); };
    acts.appendChild(b);
  }
  const phu = [];
  if (lv.ai && !lv.ai_fresh) phu.push('<span class="az-muted">đề đã sửa sau lần AI phân tích</span>');
  if (row.src_level) phu.push('<span class="az-lv-src">nhãn gốc: ' + escHtml(row.src_level) + '</span>');
  if (phu.length) cell.appendChild(el('div', 'az-lv-acts', phu.join(' ')));
  return cell;
}

// Căn cứ AI đưa ra cho một câu — dùng chung cho bảng Azota và thẻ câu trong editor
function lvDetailHtml(a, fresh, srcLevel) {
  let h = `<div class="az-muted">AI ${escHtml(a.model || '')} · ${escHtml((a.at || '').replace('T', ' '))}` +
    (a.solution === 'ai_chua_xac_minh' ? ' · có đọc lời giải AI (chưa xác minh)' : '') +
    (fresh ? '' : ' · <b>đề đã sửa sau lần phân tích — bấm "AI nhận diện mức độ" để phân tích lại</b>') + '</div>';
  (a.items || []).forEach(x => {
    const head = (x.item !== 'chung' ? `<b>${x.item})</b> ` : '') +
      (x.level ? `<b>${x.level}</b> (${LV_NAME[x.level]})` : '<b>chưa xếp mức</b>') +
      (LV_STATUS[x.status] ? ` · ${LV_STATUS[x.status]}` : '') +
      (x.alternative ? ` · mức lân cận: ${x.alternative}` : '') +
      (x.competencies && x.competencies.length ? ` · năng lực: ${x.competencies.join(', ')}` : '') +
      (LV_CTX[x.context] ? ` · bối cảnh: ${LV_CTX[x.context]}` : '') +
      (x.cho_san ? ' · đề cho sẵn cách giải' : '');
    let body = '';
    if (x.decisions && x.decisions.length) body += `<div>Quyết định vật lí HS phải tự làm: ${escHtml(x.decisions.join('; '))}</div>`;
    if (x.high_order && x.high_order.length) body += `<div>Bằng chứng bậc cao: ${escHtml(x.high_order.join('; '))}</div>`;
    if (x.rationale) body += `<div>Căn cứ: ${escHtml(x.rationale)}</div>`;
    if (x.issues && x.issues.length) body += `<div class="az-note">Vấn đề: ${escHtml(x.issues.join('; '))}</div>`;
    h += `<div class="az-lv-why">${head}${body}</div>`;
  });
  if (srcLevel) h += `<div class="az-muted">Nhãn gốc trong đề: ${escHtml(srcLevel)} — chỉ để đối chiếu, AI không dùng.</div>`;
  return h;
}

function azotaLevelDetail(row, colSpan) {
  const tr = el('tr', 'az-lv-detail');
  const td = el('td');
  td.colSpan = colSpan;
  td.innerHTML = lvDetailHtml(row.lv.ai, row.lv.ai_fresh, row.src_level);
  tr.appendChild(td);
  return tr;
}

function renderLevelSummary() {
  const s = azotaData.levels;
  if (!s) { $('az-lv-summary').innerHTML = ''; return; }
  const c = s.counts, a = s.azota;
  const pct = k => s.n_approved ? ` (${Math.round(100 * c[k] / s.n_approved)}%)` : '';
  let h = `<b>Mức độ</b> — Thầy đã duyệt <b>${s.n_approved}/${s.n_items}</b> ý: ` +
    LV_CODES.map(k => `${k} ${c[k]}${pct(k)}`).join(' · ') +
    ` → ghi Azota: NB ${a.NB} · TH ${a.TH} · VD ${a.VD}`;
  if (s.n_unapproved) h += ` · <span class="az-bad">chưa duyệt ${s.n_unapproved}</span>`;
  if (s.n_stale) h += ` · <span class="az-bad">${s.n_stale} ý duyệt cho bản đề cũ</span>`;
  h += `<div class="az-muted">Đếm theo ý (Đúng–Sai đếm từng ý). Phạm vi đã học AI dùng: ` +
    `${escHtml(azotaData.scope_label || 'Không ràng buộc')}` +
    (/Không ràng buộc/.test(azotaData.scope_label || 'Không ràng buộc')
      ? ' — nên chọn "Phạm vi kiến thức" của tài liệu để AI xét đúng mức quen thuộc.' : '') + '</div>';
  $('az-lv-summary').innerHTML = h;
}

// Đọc câu trả lời trả dần của máy chủ: mỗi sự kiện một dòng "data: {…}"
async function docSuKien(r, nhan) {
  const reader = r.body.getReader(), decoder = new TextDecoder();
  let dem = '';
  const dong = l => {
    if (!l.startsWith('data: ')) return;
    let ev;
    try { ev = JSON.parse(l.slice(6)); } catch (e) { console.warn('Sự kiện hỏng:', l.slice(0, 120)); return; }
    nhan(ev);
  };
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    dem += decoder.decode(value, { stream: true });
    const ds = dem.split('\n');
    dem = ds.pop();
    ds.forEach(dong);
  }
  dong(dem);
}

// Gọi AI đề xuất mức độ (POST /api/ai/levels/stream) rồi ghi q.level_ai — dùng chung cho hộp thoại
// Azota và thanh tài liệu. Phần nào xong gắn ngay phần đó. → số câu vừa có đề xuất mới.
async function lvRequestAI(force, hint) {
  const dau = force ? 'AI đang phân tích lại mức độ mọi câu' : 'AI đang nhận diện mức độ (NB – TH – VD – VDC)';
  const ngat = new AbortController();
  let n = 0, data = null, loi = '', daDung = false;
  showLoading(dau + '...', () => { daDung = true; ngat.abort(); });
  const gan = kq => Object.entries(kq || {}).forEach(([qid, res]) => {
    const q = azotaFindQ(qid);
    if (!q) return;
    if (!daGan.has(qid) && res.status !== 'loi') { daGan.add(qid); n++; }
    q.level_ai = res;
  });
  const daGan = new Set();
  try {
    const r = await fetch('/api/ai/levels/stream', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ document: state.currentDoc, force }), signal: ngat.signal,
    });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || `Lỗi máy chủ ${r.status}`);
    await docSuKien(r, ev => {
      if (ev.type === 'start' && ev.total) $('loading-text').textContent = `${dau}: ${ev.total} câu...`;
      else if (ev.type === 'notice') showToast(ev.text, 'warning', 12000);
      else if (ev.type === 'partial') {
        gan(ev.results);
        $('loading-text').textContent = `${dau}: đã xong ${ev.done}/${ev.total} câu...`;
      } else if (ev.type === 'done') { data = ev; gan(ev.results); }
      else if (ev.type === 'error') loi = ev.text;
    });
    if (!data && !loi) loi = 'Mất kết nối với app giữa chừng.';
  } catch (e) {
    loi = loi || e.message;
  } finally {
    hideLoading();
  }
  if (n) markUnsaved();
  const con = (data || {}).missing || 0, ld = loi || ((data || {}).errors || [])[0] || '';
  const sai = (data || {}).n_loi || 0;
  if (daDung) {
    showToast(`Đã dừng. ${n} câu vừa xong vẫn giữ đề xuất; bấm lại thì làm tiếp phần còn lại.`, 'warning', 8000);
  } else if (sai && !loi && !con) {
    showToast((n ? `AI đã đề xuất mức độ cho ${n} câu. ` : '') + `Còn ${sai} câu AI trả sai quy định, bấm lại để hỏi tiếp riêng các câu đó.`, 'warning', 12000);
  } else if (loi || con) {
    showToast((n ? `Đã có đề xuất cho ${n} câu` + (con ? `, còn ${con} câu chưa xong` : '') + '. Bấm lại để làm tiếp phần còn thiếu, câu đã xong không gọi lại.\n' : '')
      + (ld ? 'Lí do: ' + ld : ''), n ? 'warning' : 'error', 15000);
  } else if (!data.n_cau) {
    showToast('Tài liệu chưa có câu hỏi nào để xét mức độ.', 'warning');
  } else {
    let msg = n ? `AI đã đề xuất mức độ cho ${n} câu` : 'Mọi câu đã có đề xuất cho đúng bản đề hiện tại';
    if (n && data.n_skipped) msg += ` (${data.n_skipped} câu chưa sửa giữ đề xuất cũ)`;
    showToast(msg + '. ' + (hint || 'Đây chỉ là đề xuất — Thầy đọc căn cứ (nút thông tin) rồi bấm "Theo AI" hoặc chọn mức để duyệt.'), 'success', 9000);
  }
  return n;
}

async function azotaClassify(force) {
  if (!state.currentDoc) return;
  const note = $('az-lv-note').value.trim();
  if ((state.currentDoc.level_note || '') !== note) {
    state.currentDoc.level_note = note;
    markUnsaved();
  }
  if (await lvRequestAI(force)) azotaChanged = true;
  await azotaRefresh();
}

function renderAzotaTable() {
  const d = azotaData;
  const parts = d.parts.map(p => `Phần ${p.roman}: ${p.questions.length} câu`).join(' · ');
  $('az-summary').innerHTML = `<b>${d.n_questions} câu</b> — ${escHtml(parts)} · ` +
    (d.n_warn ? `<span class="az-bad">${d.n_warn} câu cần xem lại</span>`
              : '<span class="az-good">đủ đáp án, không có ghi chú</span>') +
    (d.skipped || []).map(s => `<div class="az-muted">Bỏ: ${escHtml(s)}</div>`).join('');
  renderLevelSummary();
  renderLevelActions();

  const COLS = 5;
  const onlyLook = $('az-lv-only').checked;
  const tbl = el('table', 'az-tbl');
  let shown = 0;
  d.parts.forEach(p => {
    const rows = onlyLook ? p.questions.filter(azotaNeedsLook) : p.questions;
    if (!rows.length) return;
    const hr = el('tr', 'az-part');
    const th = el('td', '', escHtml(p.title + (p.label ? `  (${p.label})` : '')));
    th.colSpan = COLS;
    hr.appendChild(th);
    tbl.appendChild(hr);
    rows.forEach(row => {
      shown++;
      const tr = el('tr', row.notes.length ? 'warn' : '');
      tr.appendChild(el('td', 'az-num', `Câu ${row.n}`));
      const pv = el('td', 'az-pv', escHtml(row.preview || '(không có chữ)'));
      pv.title = AZ_KIND[row.kind] || '';
      tr.appendChild(pv);
      tr.appendChild(azotaAnswerCell(row));
      tr.appendChild(azotaLevelCell(row));
      tr.appendChild(el('td', row.notes.length ? 'az-note' : 'az-good', escHtml(row.notes.join('; ')) || ic('duyet')));
      tbl.appendChild(tr);
      if (row.lv.ai && azotaOpen.has(row.id)) tbl.appendChild(azotaLevelDetail(row, COLS));
    });
  });
  const box = $('az-table'), cuon = $('xuat-opt'), top = cuon.scrollTop;   // vẽ lại bảng: giữ chỗ đang đọc
  box.innerHTML = '';
  if (onlyLook && !shown) {
    box.appendChild(el('div', 'az-lv-empty', ic('duyet') + ' Không còn câu nào cần xem — mọi ý đã duyệt, AI không còn phân vân.'));
    return;
  }
  box.appendChild(tbl);
  cuon.scrollTop = top;
}

async function doExportAzota() {
  const title = $('az-title').value.trim();
  const header = $('az-header').value.split('\n').map(s => s.trim()).filter(Boolean);
  showLoading('Đang xuất đề Azota...');
  try {
    const r = await fetch('/api/export/azota', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ document: state.currentDoc, title, header,
                             with_solutions: $('az-with-sol').checked,
                             level_tags: $('az-lv-tag').checked,
                             tf_item_tags: $('az-lv-tf').checked }),
    });
    if (!r.ok) {
      const err = await r.json().catch(() => ({}));
      showToast(err.error || 'Lỗi xuất đề Azota', 'error');
      return;
    }
    const luu = await nhanFileXuat(r, (title || state.currentDoc.title || 'De').replace(/[\\/:*?"<>|]/g, '').slice(0, 60) + '_Azota.docx');
    const [put, want] = (r.headers.get('X-Azota-Pics') || '0/0').split('/').map(Number);
    const notes = Number(r.headers.get('X-Azota-Notes') || 0);
    let msg = `Đã xuất đề Azota (${azotaData.n_questions} câu)!` + luu +
              '\nMở bằng Word, chạy AIOMT rồi mới tải lên Azota.';
    if (put < want) msg += `\nLưu ý: ${want - put} hình không đọc được — xem lại trong Word.`;
    const [lvPut, lvWant] = (r.headers.get('X-Azota-Levels') || '0/0').split('/').map(Number);
    if ($('az-lv-tag').checked && lvWant)
      msg += `\nMức độ: đã ghi ${lvPut}/${lvWant} ý` + (lvPut < lvWant ? ' (ý chưa duyệt không ghi)' : '') + '.';
    if ($('az-lv-tag').checked && !$('az-lv-tf').checked && azotaData.parts.some(p => p.kind === 'tf'))
      msg += '\nCâu Đúng–Sai chưa ghi mức (chưa bật "ghi theo ý").';
    if (notes) msg += `\nLưu ý: còn ${notes} ghi chú cần xem (cột cuối của bảng soát).`;
    showToast(msg, put < want || notes ? 'warning' : 'success', 9000);
  } catch (e) {
    showToast('Lỗi: ' + e.message, 'error');
  } finally {
    hideLoading();
  }
}

// ── Tài liệu bài tập – đề cương kiểu trung tâm (gói tai_lieu/, docs/KE-HOACH-BO-SKILL-TAI-LIEU.md) ──
// q.answer_lines = số dòng kẻ làm bài của câu (null = theo mặc định của loại câu);
// doc.answer_lines_default = {mcq, tf, short, essay, vi_du}. Mức độ: cùng dữ liệu với hộp thoại Azota
// (q.level_ai = AI đề xuất, q.levels[ý] = {level, hash} = Thầy duyệt cho đúng bản đề có băm đó).
// Máy chủ (POST /api/export/tailieu/preview) cho biết mỗi câu là loại gì, băm bản đề, mức còn hiệu lực.
const TL_KINDS = ['mcq', 'tf', 'short', 'essay', 'vi_du'];
const TL_KIND_NAME = { mcq: 'trắc nghiệm', tf: 'Đúng–Sai', short: 'trả lời ngắn', essay: 'tự luận', vi_du: 'ví dụ' };
const TL_LV_PRINT = { B: 'NB', H: 'TH', VD: 'VD', VDC: 'VDC' };     // mã in trên tài liệu
const TL_LV_FULL = { B: 'Nhận biết', H: 'Thông hiểu', VD: 'Vận dụng', VDC: 'Vận dụng cao' };
const TL_MAX_LINES = 40;
let tlInfo = null;                 // bản xem trước gần nhất của máy chủ
let tlById = {};                   // {q.id: dòng 'cau' của bản xem trước}
let tlTimer = null;
let tlSeq = 0;
let tlBusy = null;
let tlUndo = null;                 // {q.id: q.levels cũ} trước lần "Duyệt theo AI" gần nhất
const tlOpen = new Set();          // câu đang mở dòng "căn cứ AI" trên thẻ

function tlAllQuestions() {
  const out = [];
  (state.currentDoc?.sections || []).forEach(s => (s.questions || []).forEach(q => out.push(q)));
  return out;
}

function tlReset() {
  clearTimeout(tlTimer);
  tlSeq++;
  tlInfo = null; tlById = {}; tlUndo = null;
  tlOpen.clear();
}

// Soát lại sau khi Thầy ngừng gõ một lúc (đề đổi → băm đổi → mức đã duyệt có thể hết hiệu lực)
function tlSchedule(ms = 900) {
  if (!state.currentDoc) return;
  clearTimeout(tlTimer);
  tlTimer = setTimeout(tlRefresh, ms);
}

function tlRefresh() {
  clearTimeout(tlTimer);
  if (!state.currentDoc) return Promise.resolve(false);
  const seq = ++tlSeq;
  const p = (async () => {
    try {
      const r = await fetch('/api/export/tailieu/preview', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ document: state.currentDoc }),
      });
      const data = await r.json().catch(() => null);
      if (seq !== tlSeq) return tlBusy;              // đã có lượt soát mới hơn — chờ lượt đó
      if (!r.ok || !data || data.error) throw new Error((data && data.error) || 'Lỗi soát tài liệu');
      tlInfo = data;
      tlById = {};
      (data.cau || []).forEach(c => { tlById[c.id] = c; });
      tlPaintAll();
      return true;
    } catch (e) {
      console.warn('[tài liệu] không soát được:', e);
      return false;
    }
  })();
  tlBusy = p;
  return p;
}

function tlDefaults() {
  return { ...((tlInfo && tlInfo.so_dong_mac_dinh) || {}), ...((state.currentDoc && state.currentDoc.answer_lines_default) || {}) };
}
function tlOwn(q) { return q.answer_lines !== null && q.answer_lines !== undefined && q.answer_lines !== ''; }
function tlKindKey(info) { return info.vi_du ? 'vi_du' : info.kind; }
function tlLinesOf(q, info) {
  if (tlOwn(q)) return Math.max(0, Math.min(TL_MAX_LINES, parseInt(q.answer_lines, 10) || 0));
  return info ? (tlDefaults()[tlKindKey(info)] ?? 0) : 0;
}

function tlPaintAll() {
  tlAllQuestions().forEach(q => tlPaintMeta(q));
  tlPaintBar();
}

// ── Thẻ câu: ô số dòng + mức độ ──
function buildMetaBar(q) {
  const bar = el('div', 'q-meta');
  bar.id = 'meta-' + q.id;
  tlFillMeta(bar, q, true);
  return bar;
}

function tlPaintMeta(q, force) {
  const bar = $('meta-' + q.id);
  if (bar) tlFillMeta(bar, q, force);
  // bản đầy đủ của câu đang chọn ở ngăn phải
  if (state.selQid === q.id) { const cb = $('ctx-meta'); if (cb) tlFillMeta(cb, q, force); }
}

function tlFillMeta(bar, q, force) {
  // Đang gõ trong ô số dòng của chính thẻ này → không vẽ lại (mất con trỏ)
  const act = document.activeElement;
  if (!force && act && act.tagName === 'INPUT' && bar.contains(act)) return;
  bar.innerHTML = '';
  const info = tlById[q.id];
  if (!info) return;                                  // chưa soát xong / câu không vào tài liệu

  const own = tlOwn(q), n = tlLinesOf(q, info);
  const box = el('span', 'q-lines ' + (own ? 'own' : 'auto'));
  box.title = 'Số dòng kẻ cho học sinh làm bài dưới câu này ở Bản HS (0 = không có dòng). Bản GV in lời giải ở chỗ đó.';
  box.appendChild(el('span', '', ic('but')));
  const minus = el('button', '', '−');
  minus.title = 'Bớt 1 dòng';
  minus.onclick = () => tlSetLines(q, n - 1);
  const inp = el('input');
  inp.type = 'number'; inp.min = 0; inp.max = TL_MAX_LINES; inp.value = n;
  inp.onchange = () => tlSetLines(q, inp.value === '' ? null : inp.value);
  inp.onkeydown = e => { if (e.key === 'Enter') inp.blur(); };
  const plus = el('button', '', '+');
  plus.title = 'Thêm 1 dòng';
  plus.onclick = () => tlSetLines(q, n + 1);
  box.appendChild(minus); box.appendChild(inp); box.appendChild(plus);
  box.appendChild(el('span', '', 'dòng kẻ'));
  if (own) {
    const rs = el('button', 'q-lines-reset', ic('hoan-tac') + ' mặc định');
    rs.title = `Bỏ số đặt riêng — theo mặc định của câu ${TL_KIND_NAME[tlKindKey(info)]}`;
    rs.onclick = () => tlSetLines(q, null);
    box.appendChild(rs);
  } else {
    box.appendChild(el('span', 'az-muted', `(mặc định câu ${TL_KIND_NAME[tlKindKey(info)]})`));
  }
  // Gợi ý theo lời giải — không gợi ý cho loại câu Thầy đang đặt 0 dòng (vd trắc nghiệm) trừ khi câu đã đặt riêng
  if (info.co_loi_giai && info.uoc && info.uoc !== n && (own || tlDefaults()[tlKindKey(info)] > 0)) {
    const u = el('button', 'q-lines-reset', `≈ ${info.uoc}`);
    u.title = `Ước theo lời giải: ${info.uoc} dòng (số dòng lời giải × 1,7 cho chữ viết tay) — bấm để dùng`;
    u.onclick = () => tlSetLines(q, info.uoc);
    box.appendChild(u);
  }
  bar.appendChild(box);

  if (info.lv) {
    bar.appendChild(tlLevelBox(q, info));
    if (info.lv.ai && tlOpen.has(q.id)) {
      const why = el('div', 'q-lv-why', lvDetailHtml(info.lv.ai, info.lv.ai_fresh, info.nhan_goc));
      why.style.cssText = 'margin:0;flex-basis:100%;';
      bar.appendChild(why);
    }
  }
}

function tlSetLines(q, v) {
  if (v === null) q.answer_lines = null;
  else q.answer_lines = Math.max(0, Math.min(TL_MAX_LINES, parseInt(v, 10) || 0));
  markUnsaved();
  tlPaintMeta(q, true);
  tlPaintBar();
}

function tlAiItems(info) {
  const by = {}, lv = info && info.lv;
  if (lv && lv.ai_fresh && lv.ai) (lv.ai.items || []).forEach(x => { by[x.item] = x; });
  return by;
}

function tlLevelBox(q, info) {
  const lv = info.lv, ai = tlAiItems(info);
  const box = el('span', 'q-lv');
  const t = el('span', '', ic('muc-do'));
  t.title = 'Mức độ nhận thức in trên câu này (cả Bản HS và Bản GV). Nền xanh đậm = Thầy đã duyệt; viền đứt = AI đề xuất.';
  box.appendChild(t);
  lv.ids.forEach(id => {
    const it = el('span', 'q-lv-item');
    if (id !== 'chung') it.appendChild(el('span', 'az-lv-id', id + ')'));
    const appr = lv.approved[id], old = lv.stale[id], a = ai[id];
    LV_CODES.forEach(L => {
      const b = el('button', 'az-lv-btn');
      b.textContent = TL_LV_PRINT[L]; b.dataset.lv = L;
      if (appr === L) b.classList.add('on');
      else if (!appr && a && a.level === L) b.classList.add('ai');
      if (!appr && old === L) b.classList.add('old');
      b.title = appr === L ? `Thầy đã duyệt ${TL_LV_FULL[L]} — bấm lại để bỏ duyệt`
        : (a && a.level === L ? `AI đề xuất ${TL_LV_FULL[L]} — bấm để duyệt` : `Duyệt mức ${TL_LV_FULL[L]}`) +
          (old === L ? ' (đã duyệt ở bản đề cũ — đề đã sửa nên phải duyệt lại)' : '');
      b.onclick = () => tlSetLevels(q, { [id]: appr === L ? '' : L });
      it.appendChild(b);
    });
    if (a && LV_STATUS[a.status] && (!appr || (a.status === 'needs_review' && appr === a.level)))
      it.appendChild(el('span', 'az-lv-flag ' + a.status + (appr ? ' muted' : ''), LV_STATUS[a.status]));
    if (!appr && old) it.appendChild(el('span', 'az-lv-flag needs_review', 'đề đã sửa — duyệt lại'));
    box.appendChild(it);
  });
  const src = SRC_TO_LV[info.nhan_goc];
  const cur = lv.approved.chung || (ai.chung || {}).level;
  if (src && cur && cur !== src && lv.ids.length === 1)
    box.appendChild(el('span', 'az-lv-flag needs_review', `≠ nhãn gốc ${escHtml(info.nhan_goc)}`));
  const accept = {};
  lv.ids.forEach(id => { if (!lv.approved[id] && ai[id] && ai[id].level) accept[id] = ai[id].level; });
  if (Object.keys(accept).length) {
    const b = el('button', 'az-lv-ok', ic('duyet') + ' Theo AI');
    b.title = 'Duyệt các ý chưa duyệt theo đề xuất của AI (đọc căn cứ ở nút thông tin trước)';
    b.onclick = () => tlSetLevels(q, accept);
    box.appendChild(b);
  }
  if (lv.ai) {
    const b = el('button', 'az-lv-info' + (tlOpen.has(q.id) ? ' on' : ''), ic('thong-tin'));
    b.title = 'Xem căn cứ AI đưa ra'; b.setAttribute('aria-label', b.title);
    b.onclick = () => { tlOpen.has(q.id) ? tlOpen.delete(q.id) : tlOpen.add(q.id); tlPaintMeta(q, true); };
    box.appendChild(b);
    if (!lv.ai_fresh) box.appendChild(el('span', 'az-muted', 'đề đã sửa sau lần AI phân tích'));
  }
  if (info.nhan_goc) box.appendChild(el('span', 'az-lv-src', 'nhãn gốc: ' + escHtml(info.nhan_goc)));
  return box;
}

// Thầy duyệt / bỏ duyệt: lấy băm của ĐÚNG bản đề hiện tại (đề có thể vừa sửa xong) rồi mới ghi
async function tlSetLevels(q, changes) {
  await tlRefresh();
  const info = tlById[q.id];
  if (!info || !info.lv) { showToast('Chưa soát được câu này — thử lại sau giây lát', 'warning'); return; }
  tlUndo = null;
  if (!q.levels || typeof q.levels !== 'object' || Array.isArray(q.levels)) q.levels = {};
  Object.entries(changes).forEach(([id, L]) => {
    if (L) {
      q.levels[id] = { level: L, hash: info.lv.hash };
      info.lv.approved[id] = L;
      delete info.lv.stale[id];
    } else {
      delete q.levels[id];
      delete info.lv.approved[id];
    }
  });
  markUnsaved();
  tlPaintMeta(q, true);
  tlPaintBar();
}

function tlPendingAI() {
  const out = [];
  tlAllQuestions().forEach(q => {
    const info = tlById[q.id];
    if (!info || !info.lv) return;
    const ai = tlAiItems(info);
    info.lv.ids.forEach(id => {
      if (!info.lv.approved[id] && ai[id] && ai[id].level)
        out.push({ q, info, id, level: ai[id].level, status: ai[id].status });
    });
  });
  return out;
}

const tlItemLabel = (info, id) => info.nhan + (id !== 'chung' ? ' ' + id + ')' : '');

async function tlApproveAll() {
  if (!state.currentDoc) return;
  await tlRefresh();
  const todo = tlPendingAI();
  if (!todo.length) {
    showToast('Không có đề xuất AI nào đang chờ duyệt — bấm "AI nhận diện mức độ" trước, hoặc chọn mức ở tab Câu đang chọn', 'warning', 6000);
    return;
  }
  const snap = {};
  todo.forEach(t => {
    if (!(t.q.id in snap)) snap[t.q.id] = JSON.parse(JSON.stringify(t.q.levels || {}));
    if (!t.q.levels || typeof t.q.levels !== 'object' || Array.isArray(t.q.levels)) t.q.levels = {};
    t.q.levels[t.id] = { level: t.level, hash: t.info.lv.hash };      // chỉ ý CHƯA duyệt
    t.info.lv.approved[t.id] = t.level;
    delete t.info.lv.stale[t.id];
  });
  tlUndo = snap;
  markUnsaved();
  const miss = [];
  tlAllQuestions().forEach(q => {
    const info = tlById[q.id];
    if (info && info.lv) info.lv.ids.forEach(id => { if (!info.lv.approved[id]) miss.push(tlItemLabel(info, id)); });
  });
  const look = todo.filter(t => t.status === 'needs_review').map(t => tlItemLabel(t.info, t.id));
  const cut = a => a.slice(0, 8).join(', ') + (a.length > 8 ? `… (+${a.length - 8})` : '');
  let msg = `Đã duyệt ${todo.length} ý theo AI (mức Thầy đã chọn tay giữ nguyên).`;
  if (look.length) msg += `\nAI còn phân vân ${look.length} ý — nên liếc lại: ${cut(look)}.`;
  if (miss.length) msg += `\n${miss.length} ý chưa có mức, cần chọn tay: ${cut(miss)}.`;
  if (look.length || miss.length) msg += '\nLỡ tay thì bấm nút Hoàn tác.';
  showToast(msg, look.length || miss.length ? 'warning' : 'success', 12000);
  tlPaintAll();
}

function tlUndoApprove() {
  if (!tlUndo) return;
  Object.entries(tlUndo).forEach(([qid, lv]) => {
    const q = azotaFindQ(qid);
    if (q) q.levels = lv;
  });
  tlUndo = null;
  markUnsaved();
  showToast('Đã hoàn tác lần duyệt theo AI', 'info');
  tlRefresh();
}

async function tlClassify(force) {
  if (!state.currentDoc) { showToast('Chưa có tài liệu', 'warning'); return; }
  await lvRequestAI(force, 'Đây chỉ là đề xuất — Thầy chọn câu, bấm nút thông tin ở ngăn phải để đọc căn cứ, rồi bấm "Theo AI" hoặc chọn mức để duyệt.');
  await tlRefresh();
}

// ── Thanh đặt đồng loạt ──
function tlSetDefault(kind, value) {
  if (!state.currentDoc || !TL_KINDS.includes(kind)) return;
  const n = Math.max(0, Math.min(TL_MAX_LINES, parseInt(value, 10) || 0));
  state.currentDoc.answer_lines_default = { ...tlDefaults(), [kind]: n };
  if (tlInfo) tlInfo.so_dong_mac_dinh = { ...(tlInfo.so_dong_mac_dinh || {}), [kind]: n };
  markUnsaved();
  tlPaintAll();
}

function tlApplyAll() {
  const own = tlAllQuestions().filter(tlOwn);
  if (!own.length) { showToast('Mọi câu đang theo số dòng mặc định rồi', 'info'); return; }
  if (!confirm(`Bỏ số dòng đặt riêng của ${own.length} câu?\nMọi câu sẽ theo số mặc định của loại câu (thanh "Dòng kẻ").`)) return;
  own.forEach(q => { q.answer_lines = null; });
  markUnsaved();
  tlPaintAll();
  showToast(`Đã áp số dòng mặc định cho mọi câu (bỏ ${own.length} số đặt riêng)`, 'success');
}

async function tlEstimate() {
  if (!state.currentDoc) return;
  await tlRefresh();
  const d = tlDefaults();
  let n = 0, skip = 0, none = 0;
  tlAllQuestions().forEach(q => {
    const info = tlById[q.id];
    if (!info) return;
    if (!info.co_loi_giai) { none++; return; }
    if (!(d[tlKindKey(info)] > 0)) { skip++; return; }       // loại câu Thầy đặt 0 dòng → giữ 0
    q.answer_lines = info.uoc;
    n++;
  });
  if (!n) {
    showToast(none ? 'Chưa câu nào có lời giải để ước số dòng — bấm "Giải toàn đề" trước' : 'Không có câu nào để ước', 'warning', 5000);
    return;
  }
  markUnsaved();
  tlPaintAll();
  let msg = `Đã ước số dòng cho ${n} câu theo độ dài lời giải.`;
  if (skip) msg += `\nBỏ qua ${skip} câu thuộc loại đang đặt 0 dòng.`;
  if (none) msg += `\n${none} câu chưa có lời giải giữ nguyên.`;
  showToast(msg, 'success', 7000);
}

function tlClearLines() {
  if (!state.currentDoc) return;
  if (!confirm('Xoá hết dòng kẻ làm bài?\nMọi loại câu về 0 dòng và bỏ số đặt riêng của từng câu.')) return;
  const z = {};
  TL_KINDS.forEach(k => { z[k] = 0; });
  state.currentDoc.answer_lines_default = z;
  if (tlInfo) tlInfo.so_dong_mac_dinh = { ...z };
  tlAllQuestions().forEach(q => { q.answer_lines = null; });
  markUnsaved();
  tlPaintAll();
}

function tlClearSolutions() {
  if (!state.currentDoc) return;
  const has = tlAllQuestions().filter(q => (q.ai_solution || '').trim() || (q.solution_images || []).length);
  if (!has.length) { showToast('Chưa câu nào có lời giải', 'info'); return; }
  if (!confirm(`Xoá lời giải của ${has.length} câu?\nKhông hoàn tác được (trừ khi mở lại bản đã lưu).`)) return;
  has.forEach(q => { q.ai_solution = ''; q.solution_images = []; });
  markUnsaved();
  renderEditorPanel(state.currentDoc, { preserveUnsaved: true, preserveScroll: true });
  showToast(`Đã xoá lời giải của ${has.length} câu`, 'success');
}

function tlLevelStats() {
  const s = { dem: { B: 0, H: 0, VD: 0, VDC: 0 }, so_y: 0, da_duyet: 0, cu: 0, cho: 0 };
  tlAllQuestions().forEach(q => {
    const info = tlById[q.id];
    if (!info || !info.lv) return;
    const ai = tlAiItems(info);
    info.lv.ids.forEach(id => {
      s.so_y++;
      const L = info.lv.approved[id];
      if (L && s.dem[L] !== undefined) { s.dem[L]++; s.da_duyet++; }
      else {
        if (info.lv.stale[id]) s.cu++;
        if (ai[id] && ai[id].level) s.cho++;
      }
    });
  });
  return s;
}

// Thu gọn / mở hàng thứ hai của thanh tài liệu (nhớ lựa chọn trên máy này)
function tlToggleBar(open) {
  const bar = $('tl-bar');
  const closed = open === undefined ? !bar.classList.contains('closed') : !open;
  bar.classList.toggle('closed', closed);
  $('tl-toggle').innerHTML = ic('sach') + ' Tài liệu bài tập ' + (closed ? ic('xuong').replace('<svg ', '<svg style="transform:rotate(-90deg)" ') : ic('xuong'));
  try { localStorage.setItem('tl_bar_closed', closed ? '1' : '0'); } catch (_) {}
}
document.addEventListener('DOMContentLoaded', () => {
  let closed = false;
  try { closed = localStorage.getItem('tl_bar_closed') === '1'; } catch (_) {}
  tlToggleBar(!closed);
});

function tlPaintBar() {
  const bar = $('tl-bar');
  if (!bar) return;
  bar.classList.toggle('no-doc', !state.currentDoc);
  const d = tlDefaults();
  const act = document.activeElement;
  TL_KINDS.forEach(k => ['tl-d-', 'tl-m-'].forEach(pre => {
    const inp = $(pre + k);
    if (inp && inp !== act) inp.value = d[k] ?? '';
  }));
  let lines = 0, own = 0, nq = 0;
  tlAllQuestions().forEach(q => {
    const info = tlById[q.id];
    if (!info) return;
    nq++;
    lines += tlLinesOf(q, info);
    if (tlOwn(q)) own++;
  });
  $('tl-sum-lines').innerHTML = tlInfo ? `${ic('but')} <b>${lines}</b> dòng kẻ` + (own ? ` (${own} câu đặt riêng)` : '') : '';
  const s = tlLevelStats();
  let h = '';
  if (tlInfo) {
    if (!s.so_y) h = 'chưa có câu nào để xét mức độ';
    else {
      h = `đã duyệt <b>${s.da_duyet}/${s.so_y}</b> ý` +
        (s.da_duyet ? ': ' + LV_CODES.filter(k => s.dem[k]).map(k => `${TL_LV_PRINT[k]} ${s.dem[k]}`).join(' · ') : '');
      if (s.cho) h += ` · AI chờ duyệt ${s.cho}`;
      if (s.cu) h += ` · <span class="bad">${s.cu} ý duyệt cho bản đề cũ</span>`;
    }
  }
  $('tl-sum-lv').innerHTML = h ? ic('muc-do') + ' ' + h : '';
  ['tl-sum-lines', 'tl-sum-lv'].forEach(id => { $(id).title = $(id).textContent.trim(); });   // hàng hẹp bị cắt → rê chuột đọc đủ
  ['tl-lv-all', 'tl-m-lv-all'].forEach(id => {
    const b = $(id);
    if (!b) return;
    b.disabled = !s.cho;
    b.innerHTML = ic('duyet') + (id === 'tl-lv-all' ? ' Duyệt theo AI' : ' Duyệt tất cả theo AI') + (s.cho ? ` (${s.cho} ý)` : '');
  });
  $('tl-lv-undo').hidden = !tlUndo;
  if ($('tl-m-lv')) $('tl-m-lv').innerHTML = h ? 'Mức độ: ' + h : '';
  tlPaintSummary(lines, own, nq);
}

function tlPaintSummary(lines, own, nq) {
  const box = $('tl-summary');
  if (!box || !tlInfo) return;
  const t = tlInfo;
  let h = `<b>${t.so_cau} câu</b>` + (t.so_vi_du ? ` + ${t.so_vi_du} ví dụ` : '') +
    ` · <b>${lines}</b> dòng kẻ ở Bản HS` + (own ? ` (${own} câu đặt riêng)` : '') +
    ` · lời giải ${t.co_loi_giai}/${t.so_cau} câu · đáp án ${t.co_dap_an}/${t.can_dap_an} câu`;
  if (t.co_loi_giai < t.so_cau)
    h += ` <span class="az-bad">— ${t.so_cau - t.co_loi_giai} câu chưa có lời giải (Bản GV sẽ trống ở các câu đó)</span>`;
  (t.ghi_chu || []).slice(0, 6).forEach(g => { h += `<div class="az-note">${ic('canh-bao')} ${escHtml(g)}</div>`; });
  if ((t.ghi_chu || []).length > 6) h += `<div class="az-muted">… và ${t.ghi_chu.length - 6} ghi chú khác</div>`;
  box.innerHTML = h;
}

// ── Hộp thoại Xuất tài liệu ──
function openTL() { return openXuat('tailieu'); }

// Nạp mục Tài liệu bài tập — tham số như azotaNap
async function tlNap(lanDau, cu) {
  const ok = await tlRefresh();
  if (cu()) return '';
  if (!ok || !tlInfo) return 'Không soát được tài liệu — xem lại kết nối tới ứng dụng';
  if (lanDau) tlDien();
  tlPaintBar();
  return '';
}

function tlDien() {
  const o = tlInfo.tuy_chon || {};
  $('tl-title').value = tlInfo.tieu_de_mac_dinh || '';
  const k = tlInfo.khoi_mac_dinh;
  $('tl-khoi').options[0].textContent = k ? `Theo tài liệu (Vật lí ${k})` : 'Theo tài liệu (chưa ghi lớp → chỉ "VẬT LÍ")';
  $('tl-khoi').value = '';
  $('tl-danh-so').value = o.danh_so || 'giu';
  $('tl-muc-do').value = o.muc_do || 'duyet';
  $('tl-logo').checked = o.logo_chim !== false;
  $('tl-bang').checked = o.bang_dap_an !== false;
  ['goc', 'hs', 'gv'].forEach(b => { $('tl-ban-' + b).checked = !o.ban || !o.ban.length || o.ban.includes(b); });
  $('tl-result').style.display = 'none';
  $('tl-result').innerHTML = '';
}

function tlDownloadBtn(label, name) {
  const row = el('div', 'tl-file');
  const b = el('button', 'p2w-dl', ic('nhap') + ' ' + escHtml(label));
  b.onclick = () => {
    const a = document.createElement('a');
    a.href = '/api/tailieu/tai/' + encodeURIComponent(name);
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
  };
  row.appendChild(b);
  row.appendChild(el('span', 'az-muted', escHtml(name)));
  return row;
}

async function doExportTL() {
  if (!state.currentDoc) return;
  const ban = ['goc', 'hs', 'gv'].filter(b => $('tl-ban-' + b).checked);
  if (!ban.length) { showToast('Chọn ít nhất một bản để xuất', 'warning'); return; }
  const box = $('tl-result');
  showLoading('Đang dựng tài liệu (bản gốc → Bản HS → Bản GV) và soát...');
  try {
    const r = await fetch('/api/export/tailieu', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        document: state.currentDoc, tieu_de: $('tl-title').value.trim(), khoi: $('tl-khoi').value,
        danh_so: $('tl-danh-so').value, muc_do: $('tl-muc-do').value,
        bang_dap_an: $('tl-bang').checked, logo_chim: $('tl-logo').checked, ban,
      }),
    });
    const d = await r.json().catch(() => null);
    if (!r.ok || !d || d.error) { showToast((d && d.error) || `Lỗi xuất tài liệu (${r.status})`, 'error', 8000); return; }
    const warn = (d.soat || []).length || (d.ghi_chu || []).length || d.hinh_co < d.hinh_can;
    box.className = warn ? 'warn' : '';
    box.style.display = 'block';
    box.innerHTML = '';
    const md = Object.entries(d.muc_do || {}).filter(([, v]) => v).map(([k, v]) => `${k} ${v}`).join(' · ');
    box.appendChild(el('div', 'tl-kq-ok',
      ic('duyet') + ` Đã xuất ${d.files.length} file — ${d.so_cau} câu` + (d.so_vi_du ? ` + ${d.so_vi_du} ví dụ` : '') +
      ` · ${d.dong_cham} dòng kẻ · ${d.co_loi_giai} lời giải` + (md ? ` · mức độ: ${md}` : '')));
    d.files.forEach(f => box.appendChild(tlDownloadBtn(f.ten_ban, f.name)));
    if ((d.saved_to || []).length)
      box.appendChild(el('div', 'az-muted', 'Đã lưu sẵn vào: ' + escHtml(d.saved_to.join(' · '))));
    if ($('tl-muc-do').value !== 'khong' && d.chua_co_muc)
      box.appendChild(el('div', 'tl-kq-warn', ic('canh-bao') + ` ${d.chua_co_muc} ý chưa có mức độ được in (chưa duyệt, hoặc đề đã sửa sau khi duyệt).`));
    if (d.hinh_co < d.hinh_can)
      box.appendChild(el('div', 'tl-kq-warn', ic('canh-bao') + ` ${d.hinh_can - d.hinh_co} hình không đọc được — xem lại trong Word.`));
    (d.ghi_chu || []).slice(0, 6).forEach(g => box.appendChild(el('div', 'tl-kq-warn', ic('canh-bao') + ' ' + escHtml(g))));
    if ((d.soat || []).length) {
      box.appendChild(el('div', 'tl-kq-bad', ic('tim') + ` Bộ soát thấy ${d.soat.length} chỗ cần xem:`));
      d.soat.slice(0, 8).forEach(x => box.appendChild(el('div', 'az-note', escHtml(x))));
    } else {
      box.appendChild(el('div', 'az-good', ic('tim') + ' Bộ soát bộ ba (số dòng kẻ, lời giải, mức độ, lề, logo): sạch.'));
    }
    if (ban.includes('goc'))
      box.appendChild(el('div', 'az-muted', 'Bước tiếp: mở Bản gốc bằng Word → chạy VPT → lưu → bấm Tách bản HS / GV… ở góc dưới hộp này (hoặc trong Công cụ).'));
    box.scrollIntoView({ block: 'nearest' });
    showToast(`Đã xuất ${d.files.length} file tài liệu` + ((d.saved_to || []).length ? ' — đã lưu vào ' + d.saved_to.join(', ') : ''),
              warn ? 'warning' : 'success', 6000);
  } catch (e) {
    showToast('Lỗi: ' + e.message, 'error');
  } finally {
    hideLoading();
  }
}

// ── Tách Bản HS / Bản GV từ bản gốc đã chạy VPT ──
let tachFile = null;
const TACH_KL = {
  kieu: ['tl-kq-ok', ic('duyet')], dau_trang: ['tl-kq-warn', ic('canh-bao')], thieu: ['tl-kq-warn', ic('canh-bao')], mat: ['tl-kq-bad', ic('canh-bao')],
};

function openTach() {
  tachFile = null;
  $('tach-name').style.display = 'none';
  $('tach-status').style.display = 'none';
  $('tach-status').innerHTML = '';
  $('tach-start-btn').disabled = true;
  $('tach-start-btn').innerHTML = ic('keo') + ' Tách bản';
  $('tach-file').value = '';
  $('tach-modal').classList.add('show');
}

function tachDrop(ev) {
  ev.preventDefault();
  ev.currentTarget.classList.remove('drag');
  tachPick(ev.dataTransfer?.files || []);
}

function tachPick(fileList) {
  const f = [...fileList].find(x => x.name.toLowerCase().endsWith('.docx'));
  if (!f) { showToast('Chỉ nhận file Word .docx (bản gốc tài liệu)', 'error'); return; }
  tachFile = f;
  $('tach-name').textContent = f.name + '  (' + (f.size / 1024 / 1024).toFixed(1) + ' MB)'; $('tach-name').insertAdjacentHTML('afterbegin', ic('tep') + ' ');
  $('tach-name').style.display = 'block';
  $('tach-status').style.display = 'none';
  $('tach-start-btn').disabled = false;
  $('tach-start-btn').innerHTML = ic('keo') + ' Tách bản';
}

function tachKiemHtml(k) {
  if (!k) return '';
  const [cls, icon] = TACH_KL[k.cach] || TACH_KL.thieu;
  let h = `<div class="${cls}">${icon} ${escHtml(k.ket_luan || '')}</div>`;
  const mong = k.mong && (k.mong.hs !== undefined) ? ` (lúc dựng: HS ${k.mong.hs}, GV ${k.mong.gv})` : '';
  h += `<div class="az-muted">Số đoạn ${k.so_doan} · đoạn chỉ-HS ${k.chi_hs} · đoạn chỉ-GV ${k.chi_gv}${mong} · ` +
       `nhận bằng kiểu đoạn ${k.theo_kieu} · chỉ nhờ dấu trang ${k.theo_dau_trang}</div>`;
  h += `<div class="az-muted">Công thức MathType ${k.cong_thuc_ole} · công thức Word ${k.cong_thuc_word} · dấu $ còn lại ${k.dau_do_la_con}</div>`;
  if (!k.cong_thuc_ole && !k.cong_thuc_word && k.dau_do_la_con)
    h += '<div class="tl-kq-warn">File này CHƯA chạy VPT / AIOMT (công thức còn dạng $…$) — vẫn tách được, nhưng hai bản ra cũng chưa có công thức.</div>';
  return h;
}

async function tachStart() {
  if (!tachFile) return;
  const fd = new FormData();
  fd.append('file', tachFile);
  const btn = $('tach-start-btn'), st = $('tach-status');
  btn.disabled = true;
  btn.innerHTML = ic('dong-ho') + ' Đang tách...';
  st.style.display = 'block';
  st.innerHTML = '<span class="tt-dang">' + ic('dong-ho') + ' Đang soi kiểu đoạn / dấu trang và tách hai bản…</span>';
  try {
    const r = await fetch('/api/tailieu/tach-ban', { method: 'POST', body: fd });
    const d = await r.json().catch(() => null);
    if (!r.ok || !d || d.error) {
      st.innerHTML = `<div class="tl-kq-bad">${ic('canh-bao')} ${escHtml((d && d.error) || (r.status === 413 ? 'File quá lớn.' : 'Lỗi máy chủ (' + r.status + ')'))}</div>` +
        tachKiemHtml(d && d.kiem && d.kiem.cach !== 'mat' ? d.kiem : null);
      btn.innerHTML = ic('keo') + ' Tách bản';
      btn.disabled = false;
      return;
    }
    st.innerHTML = tachKiemHtml(d.kiem);
    d.files.forEach(f => {
      st.appendChild(tlDownloadBtn(f.ten_ban, f.name));
      st.lastChild.appendChild(el('span', 'az-muted', `· bỏ ${f.da_xoa} đoạn`));
    });
    const to = d.to_dap_an || {};
    if (to.phuong_an || to.y)
      st.appendChild(el('div', 'az-muted', `Bản GV đã tô đáp án: ${to.phuong_an || 0} phương án, ${to.y || 0} ý Đúng–Sai.`));
    if ((d.saved_to || []).length)
      st.appendChild(el('div', 'az-muted', 'Đã lưu sẵn vào: ' + escHtml(d.saved_to.join(' · '))));
    if ((d.soat || []).length) {
      st.appendChild(el('div', 'tl-kq-bad', ic('tim') + ` Bộ soát thấy ${d.soat.length} chỗ cần xem:`));
      d.soat.slice(0, 8).forEach(x => st.appendChild(el('div', 'az-note', escHtml(x))));
    } else {
      st.appendChild(el('div', 'az-good', ic('tim') + ' Bộ soát: Bản HS không còn lời giải / đáp án, Bản GV không còn dòng kẻ, số câu ba bản khớp nhau.'));
    }
    showToast('Đã tách Bản HS + Bản GV' + ((d.saved_to || []).length ? ' — đã lưu vào ' + d.saved_to.join(', ') : ''),
              (d.soat || []).length || d.kiem.cach !== 'kieu' ? 'warning' : 'success', 6000);
    btn.innerHTML = ic('keo') + ' Tách file khác';
    btn.disabled = false;
  } catch (e) {
    st.innerHTML = '<div class="tl-kq-bad">' + ic('canh-bao') + ' Lỗi kết nối: ' + escHtml(e.message) + '</div>';
    btn.innerHTML = ic('keo') + ' Tách bản';
    btn.disabled = false;
  }
}

// ── Đổi form chuyên đề Word sang mẫu Lớp lý Thầy Tài (không gọi AI) ──────────
let formFile = null, formId = '';

function openForm() {
  // Đang chạy hoặc vừa xong thì giữ nguyên để Thầy xem tiếp
  if (!formFile) { $('form-start-btn').disabled = true; $('form-file').value = ''; }
  $('form-modal').classList.add('show');
}

function formDrop(ev) {
  ev.preventDefault();
  ev.currentTarget.classList.remove('drag');
  formPick(ev.dataTransfer?.files || []);
}

function formPick(fileList) {
  const f = [...fileList].find(x => x.name.toLowerCase().endsWith('.docx'));
  if (!f) { showToast('Chỉ nhận file Word .docx (file .doc: mở bằng Word rồi Lưu thành .docx)', 'error', 5000); return; }
  if (formId) { showToast('Đang đổi form file trước, Thầy chờ xong đã', 'warning'); return; }
  formFile = f;
  $('form-file').value = '';                                // sửa file rồi chọn lại đúng file đó vẫn nhận
  $('form-name').innerHTML = ic('tep') + ' ' + escHtml(f.name) + ' (' + (f.size / 1048576).toFixed(1) + ' MB)';
  $('form-name').style.display = 'block';
  $('form-status').style.display = 'none';
  $('form-start-btn').disabled = false;
}

async function formStart() {
  if (!formFile || formId) return;
  const btn = $('form-start-btn'), st = $('form-status'), fd = new FormData();
  fd.append('file', formFile);
  fd.append('trang', $('form-trang').value.trim());
  fd.append('khoi', $('form-khoi').value);
  fd.append('hinh', $('form-hinh').value);
  fd.append('word', $('form-word').checked ? '1' : '');
  formId = 'gui'; btn.disabled = true; btn.innerHTML = ic('dong-ho') + ' Đang đổi form…';
  st.style.display = 'block';
  const dau = Date.now(), dang = t => { st.innerHTML = `<span class="tt-dang">${ic('dong-ho')} ${escHtml(t)}… ${Math.round((Date.now() - dau) / 1000)} giây</span>`; };
  dang('Đang gửi file');
  try {
    let r = await fetch('/api/doi-form', { method: 'POST', body: fd }), d = await r.json().catch(() => null);
    if (!d || d.error) throw new Error(d ? d.error : r.status === 413 ? 'File quá lớn.' : `Lỗi máy chủ (${r.status})`);
    formId = d.id;
    let hong = 0;
    do {
      await new Promise(x => setTimeout(x, 1000));
      const m = await fetch('/api/doi-form/' + formId).then(x => x.json()).catch(() => null);
      if (!m) { if (++hong > 5) throw new Error('Mất liên lạc với app'); continue; }
      hong = 0; d = m;
      if (d.error || d.loi) throw new Error(d.error || d.loi);
      if (!d.xong) dang(d.buoc);
    } while (!d.xong);
    formKetQua(st, formId, d.kq);
  } catch (e) {
    st.innerHTML = `<div class="tl-kq-bad">${ic('canh-bao')} ${escHtml(e.message)}</div>`;
    showToast(e.message, 'error', 8000);
  }
  formId = ''; btn.disabled = false; btn.innerHTML = ic('mau') + ' Đổi form lại';
}

function formKetQua(st, id, k) {
  st.innerHTML = '';
  const dong = (cls, h) => { const x = el('div', cls, h); st.appendChild(x); return x; };
  dong('', `<b>${k.so_trang_goc || '?'} trang gốc → ${k.so_trang || '?'} trang</b> · ${k.so_dong_ke} dòng kẻ` +
    (k.khoi ? ` · khối ${k.khoi}` : ' · chưa rõ khối, Thầy chọn ở ô Khối rồi đổi lại'));
  if ((k.pham_vi || []).length === 2) dong('az-muted', `Đã lấy từ: “${escHtml(k.pham_vi[0])}” đến: “${escHtml(k.pham_vi[1])}”`);
  if (k.loi.length) {
    dong('tl-kq-bad', `${ic('canh-bao')} Máy đối chiếu thấy ${k.loi.length} chỗ sai, Thầy xem trước khi in:`);
    k.loi.slice(0, 8).forEach(x => dong('az-note', escHtml(x)));
  } else dong('az-good', ic('duyet') + ' Đã đối chiếu: nội dung khớp file gốc, hình không rớt chân trang, không đè chữ.');
  if (k.da_bo.length) {
    dong('az-muted', 'Đã bỏ của file gốc: ' + escHtml(k.da_bo.map(b => `${b.n} ${b.ly_do}`).join(' · ')));
    // chữ bị coi là chữ rác thì cho Thầy thấy nguyên văn
    k.da_bo.forEach(b => b.chu.slice(0, 6).forEach(c => dong('az-note', `${escHtml(b.ly_do)}: "${escHtml(c)}"`)));
  }
  k.ghi_chu.forEach(x => dong('az-muted', '· ' + escHtml(x)));
  const pdf = k.files.find(f => f.loai === 'pdf');
  k.files.forEach(f => {
    const h = dong('tl-file', ''), b = el('button', 'p2w-dl', ic('nhap') + (f.loai === 'pdf' ? ' Tải PDF' : ' Tải Word'));
    b.onclick = () => { const a = document.createElement('a'); a.href = `/api/doi-form/${id}/${f.loai}`; a.download = f.name; document.body.appendChild(a); a.click(); a.remove(); };
    h.appendChild(b); h.appendChild(el('span', 'az-muted', escHtml(f.name)));
  });
  if (k.saved_to.length) dong('az-muted', 'Đã lưu sẵn vào: ' + escHtml(k.saved_to.join(' · ')));
  if (pdf && k.doc_san.ok) {
    const h = dong('tl-file', ''), b = el('button', 'p2w-dl', ic('ai') + ' Nhập vào app để giải');
    b.onclick = async () => {
      b.disabled = true;
      try {
        const blob = await fetch(`/api/doi-form/${id}/pdf`).then(r => { if (!r.ok) throw new Error('File không còn trên máy chủ'); return r.blob(); });
        closeModal('form-modal');
        await handleFileImport(new File([blob], pdf.name, { type: 'application/pdf' }), 'pdf');
      } catch (e) { showToast(e.message, 'error', 6000); }
      b.disabled = false;
    };
    h.appendChild(b);
    h.appendChild(el('span', 'az-muted', `${k.doc_san.so_cau} câu, ${k.doc_san.so_hinh} hình có sẵn trong PDF, không tốn lượt AI đọc`));
  }
  dong('', k.can_xem.length ? '<b>Trang nên xem kĩ:</b> ' + escHtml(k.can_xem.map(([n, l]) => `${n} (${l.join(', ')})`).join('; ')) : 'Không có trang nào cần xem kĩ.');
  const khung = dong('form-anh', '');
  k.anh.forEach(t => {
    const im = el('img'); im.src = `/api/doi-form/${id}/${t}`;
    im.alt = t === 'tong.png' ? 'Ảnh mọi trang' : 'Ảnh các trang nên xem kĩ'; im.title = im.alt + ' (bấm để phóng to)';
    im.onclick = () => window.open(im.src, '_blank'); khung.appendChild(im);
  });
  showToast(k.loi.length ? 'Đổi form xong nhưng có chỗ cần xem' : 'Đổi form xong' + (k.saved_to.length ? ' — đã lưu vào ' + k.saved_to.join(', ') : ''),
            k.loi.length ? 'warning' : 'success', 7000);
}

// ── Print preview ─────────────────────────────────────────────────
function showPrintPreview() {
  if (!state.currentDoc) { showToast('Chưa có tài liệu', 'warning'); return; }
  const preview = $('print-preview-body');
  preview.innerHTML = buildPreviewHTML(state.currentDoc, state.showAllSolutions);
  $('print-preview').classList.add('show');
  // Render LaTeX sau khi DOM đã cập nhật
  requestAnimationFrame(() => rerenderMath(preview));
}

function buildPreviewHTML(doc, showSol) {
  let html = `<h2 style="text-align:center;font-family:var(--font-doc);font-size:16pt;margin-bottom:16px;">${escHtml(doc.title)}</h2>`;
  (doc.sections || []).forEach(sec => {
    if (sec.label) html += `<h3 style="color:var(--navy);font-size:13pt;margin:14px 0 8px;">${escHtml(sec.label)}</h3>`;
    if (sec.intro) html += `<p style="margin-bottom:8px;">${escHtml(sec.intro)}</p>`;
    (sec.questions || []).forEach(q => {
      html += `<p style="margin-bottom:6px;"><strong>${q.kind === 'vi_du' ? 'Ví dụ' : 'Câu'} ${q.number}.</strong> ${escHtml(q.text)}</p>`;
      if (q.options?.length) {
        html += '<div style="display:grid;grid-template-columns:1fr 1fr;gap:2px 16px;margin-left:20px;margin-bottom:6px;">';
        q.options.forEach(o => html += `<span>${escHtml(o)}</span>`);
        html += '</div>';
      }
      if (showSol && q.show_solution && q.ai_solution) {
        const hinh = (q.solution_images || []).map(i => `<br><img src="/api/images/${encodeURIComponent(i.filename)}" alt="Hình của lời giải" style="max-width:9cm;width:${i.mo_ta && i.width ? (i.width / 300 * 2.54).toFixed(1) : 7}cm">`).join('');
        html += `<div style="background:var(--sol-bg);border-left:3px solid var(--sol-border);padding:6px 10px;margin:4px 0 10px 20px;font-size:12pt;color:var(--text);"><em>Lời giải:</em> ${escHtml(q.ai_solution)}${hinh}</div>`;
      }
    });
  });
  return html;
}

// ── Cài đặt ───────────────────────────────────────────────────────
const KHOA_GEMINI = [   // [ô trong Cài đặt, trường ở máy chủ] — khớp core/gemini_keys.KEY_FIELDS
  ['set-gemini', 'gemini_api_key'], ['set-gemini-2', 'gemini_api_key_2'], ['set-gemini-3', 'gemini_api_key_3'],
];
// '***' = khóa đã lưu (máy chủ che) — không so độ dài
const coKhoaDocDe = s => KHOA_GEMINI.some(([, f]) => s[f]) || !!s.niner_router_key || !!s.claude_api_key;

async function openSettings() {
  const r = await fetch('/api/settings');
  const s = await r.json();
  $('set-teacher').value   = s.teacher_name  || '';
  $('set-school').value    = s.school_name   || '';
  KHOA_GEMINI.forEach(([id, f]) => {
    const o = $(id);
    o.value = s[f] ? '***' : '';
    o.placeholder = 'Dán khóa vào đây';
    delete o.dataset.bo;
    o.onfocus = () => { if (o.value === '***') o.select(); };   // dán là thay hẳn khóa cũ
  });
  $('set-claude').value    = s.claude_api_key    ? '***' : '';
  $('set-doc-de').value    = ['claude', 'tiet_kiem'].includes(s.doc_de) ? s.doc_de : 'nhanh';
  $('set-niner-key').value = s.niner_router_key  ? '***' : '';
  $('set-niner-url').value = s.niner_router_url || 'http://localhost:20128/v1';
  $('set-model-th').value  = s.model_theory  || 'ag/gemini-3-flash';
  $('set-model-ex').value  = s.model_exercise|| 'ag/gemini-3-flash';
  $('set-save-dir').value  = s.save_dir      || '';
  $('set-onedrive').value  = s.onedrive_dir  || '';
  $('set-gdrive').value    = s.gdrive_dir    || '';
  $('settings-modal').classList.add('show');
  checkPandocStatus();
}

async function checkPandocStatus() {
  const dot = $('pandoc-dot');
  const msg = $('pandoc-msg');
  const btn = $('pandoc-install-btn');
  if (!dot) return;
  dot.style.background = 'var(--amber-line)';
  msg.textContent = 'Đang kiểm tra...';
  try {
    const r = await fetch('/api/check-pandoc');
    const d = await r.json();
    if (d.available) {
      dot.style.background = 'var(--green-line)';
      msg.textContent = d.version + ' — Sẵn sàng import Word giữ nguyên công thức';
      btn.style.display = 'none';
    } else {
      dot.style.background = 'var(--red)';
      msg.textContent = 'Chưa cài Pandoc — Import Word sẽ dùng Gemini Vision (công thức có thể bị lỗi)';
      btn.style.display = 'inline-block';
    }
  } catch {
    dot.style.background = '#aaa';
    msg.textContent = 'Không kiểm tra được';
  }
}

// Bỏ một khóa: chỉ đánh dấu, bấm Lưu mới bỏ thật
function boKhoaGemini(so) {
  const o = $(KHOA_GEMINI[so - 1][0]);
  o.value = '';
  o.dataset.bo = '1';
  o.placeholder = `Bấm Lưu để bỏ khóa ${so}`;
}

async function saveSettings() {
  const data = {
    teacher_name:     $('set-teacher').value,
    school_name:      $('set-school').value,
    ...Object.fromEntries(KHOA_GEMINI.map(([id, f]) => [f, $(id).value])),
    bo_khoa:          KHOA_GEMINI.filter(([id]) => $(id).dataset.bo && !$(id).value).map(([, f]) => f),
    claude_api_key:   $('set-claude').value,
    doc_de:           $('set-doc-de').value,
    niner_router_key: $('set-niner-key').value,
    niner_router_url: $('set-niner-url').value || 'http://localhost:20128/v1',
    model_theory:     $('set-model-th').value,
    model_exercise:   $('set-model-ex').value,
    save_dir:         $('set-save-dir').value,
    onedrive_dir:     $('set-onedrive').value,
    gdrive_dir:       $('set-gdrive').value,
  };
  await fetch('/api/settings', {
    method: 'PUT', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  $('settings-modal').classList.remove('show');
  showToast('Đã lưu cài đặt!', 'success');
}

async function testAPIKey(type, so = 1) {
  let key, payload, o;
  if (type === 'gemini') {
    const [id, field] = KHOA_GEMINI[so - 1];
    o = $(id);
    key = o.value;
    payload = { type, key, field, luu: true };
  } else if (type === 'claude') {
    o = $('set-claude');
    key = o.value;
    payload = { type, key, luu: true };
  } else if (type === 'niner') {
    key = $('set-niner-key').value;
    const url   = $('set-niner-url').value || 'http://localhost:20128/v1';
    const model = $('set-model-ex').value || 'ag/gemini-3-flash';
    payload = { type, key, url, model };
  }
  if (!key) { showToast('Nhập API key trước', 'warning'); return; }
  showLoading('Đang kiểm tra kết nối...');
  try {
    const r = await fetch('/api/settings/test-ai', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await r.json();
    showToast(data.message, data.ok ? 'success' : 'error');
    if (data.da_luu) { o.value = '***'; delete o.dataset.bo; }   // khóa đúng thì máy chủ lưu luôn
  } catch (e) {
    showToast('Lỗi: ' + e.message, 'error');
  } finally {
    hideLoading();
  }
}

async function checkNinerRouter() {
  const badge = $('niner-status-badge');
  badge.textContent = 'Đang kiểm tra...';
  badge.style.background = 'var(--amber-bg)';
  badge.style.color = 'var(--amber-fg)';
  try {
    const r = await fetch('/api/check-9router');
    const d = await r.json();
    if (d.running) {
      badge.textContent = 'Đang chạy';
      badge.style.background = 'var(--green-bg)';
      badge.style.color = 'var(--green)';
      const list = (d.models || []).slice(0, 5).join(', ');
      if (list) showToast('9Router OK — Models: ' + list, 'success', 4000);
      else showToast('9Router đang chạy', 'success');
    } else {
      badge.textContent = 'Chưa chạy';
      badge.style.background = 'var(--red-bg)';
      badge.style.color = 'var(--red)';
      showToast('9Router chưa khởi động. Mở cửa sổ lệnh, chạy: 9router --no-browser', 'warning', 6000);
    }
  } catch {
    badge.textContent = 'Lỗi';
    badge.style.background = 'var(--red-bg)';
    badge.style.color = 'var(--red)';
  }
}

async function uploadLogo() {
  const input = $('logo-input');
  input.click();
}

async function onLogoSelected(input) {
  const file = input.files[0];
  if (!file) return;
  const form = new FormData();
  form.append('logo', file);
  const r = await fetch('/api/settings/logo', { method: 'POST', body: form });
  const data = await r.json();
  if (data.success) showToast('Đã cập nhật logo!', 'success');
  else showToast(data.error, 'error');
}

// ── Thư viện (sidebar) ────────────────────────────────────────────
function toggleSidebar() {
  state.isSidebarOpen = !state.isSidebarOpen;
  $('sidebar').classList.toggle('hidden', !state.isSidebarOpen);
  const rb = $('rail-thu-vien');
  if (rb) { rb.classList.toggle('on', state.isSidebarOpen); rb.setAttribute('aria-pressed', state.isSidebarOpen ? 'true' : 'false'); }
  if (state.isSidebarOpen) loadDocumentList();
}

// ── Cột trái: bảng Công cụ ────────────────────────────────────────
function toggleRailMenu(e) {
  if (e) e.stopPropagation();
  const menu = $('rail-menu'), btn = $('rail-cong-cu');
  if (!menu || !btn) return;
  const open = !menu.classList.contains('show');
  if (open) {
    const r = btn.getBoundingClientRect();
    menu.style.top = Math.max(8, r.top) + 'px';
    menu.style.left = (r.right + 6) + 'px';
  }
  menu.classList.toggle('show', open);
  btn.classList.toggle('on', open);
  btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  if (open) menu.querySelector('button')?.focus();
}

function closeRailMenu() {
  const menu = $('rail-menu'), btn = $('rail-cong-cu');
  if (!menu || !menu.classList.contains('show')) return;
  menu.classList.remove('show');
  if (btn) { btn.classList.remove('on'); btn.setAttribute('aria-expanded', 'false'); }
}

function setSidebarFilter(grade, btn) {
  state.sidebarGradeFilter = grade;
  document.querySelectorAll('.filter-tab').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  loadDocumentList();
}

function searchDocs(val) {
  const params = new URLSearchParams();
  if (val) params.set('search', val);
  if (state.sidebarGradeFilter) params.set('grade', state.sidebarGradeFilter);
  fetch(`/api/documents?${params}`)
    .then(r => r.json()).then(renderDocList);
}

// ── Zoom ảnh ──────────────────────────────────────────────────────
function zoomImage(src) {
  const overlay = el('div');
  overlay.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,.75);display:flex;align-items:center;justify-content:center;z-index:2000;cursor:zoom-out;';
  const img = document.createElement('img');
  img.src = src;
  img.style.cssText = 'max-width:90vw;max-height:90vh;border-radius:8px;box-shadow:0 8px 30px rgba(0,0,0,.4);';
  overlay.appendChild(img);
  overlay.addEventListener('click', () => overlay.remove());
  document.body.appendChild(overlay);
}

// ── Tiện ích ──────────────────────────────────────────────────────
// Bản JS của importer.split_options_from_text: khối A./B./C./D. tăng dần trong
// đề → { text: đề đã cắt, options: [...] }; không tách được → null
function splitOptionsFromText(text, options) {
  if ((options && options.length >= 2) || !text) return null;
  const re = /\**\(?([A-D])\**(?:\)|\s*\\?[.):\-])\**\s*/g;
  const ms = [];
  let m;
  while ((m = re.exec(text)) !== null) {
    if (m.index === 0 || /\s/.test(text[m.index - 1])) ms.push({ letter: m[1], start: m.index, body: m.index + m[0].length });
  }
  if (ms.length < 2 || ms[0].letter !== 'A') return null;
  for (let i = 1; i < ms.length; i++) if (ms[i].letter.charCodeAt(0) !== ms[i - 1].letter.charCodeAt(0) + 1) return null;
  const opts = ms.map((x, i) => x.letter + '. ' + text.slice(x.body, i + 1 < ms.length ? ms[i + 1].start : text.length).trim());
  return { text: text.slice(0, ms[0].start).trimEnd(), options: opts };
}

function getLetter(idx) {
  return String.fromCharCode(65 + idx); // 0→A, 1→B, 2→C, 3→D
}

function escHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function formatDate(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  return `${d.getDate()}/${d.getMonth()+1}/${d.getFullYear()}`;
}

function buildEmptyState() {
  const div = el('div', 'empty-state');
  div.innerHTML = `
    <div class="empty-icon">${ic('tep', 'ic-lg')}</div>
    <h3>Chưa có tài liệu</h3>
    <p>Bấm <strong>Nhập đề</strong> ở cột trái để nhập file Word, PDF hoặc ảnh,<br>hoặc mở tài liệu đã lưu từ Thư viện.</p>`;
  return div;
}

function toggleAIPanel() {
  state.isAIPanelOpen = !state.isAIPanelOpen;
  $('ai-panel').classList.toggle('collapsed', !state.isAIPanelOpen);
}

function toggleLeftPanel() {
  const an = $('panel-left').classList.toggle('collapsed');
  try { localStorage.setItem('file_goc_mo', an ? '0' : '1'); } catch { /* bỏ qua */ }   // nhớ lựa chọn của Thầy
  const b = $('btn-doi-chieu');   // nút "File gốc" ở đầu ngăn soạn: mở lại được khi ngăn trái đã thu về 0
  if (b) { b.classList.toggle('on', !an); b.setAttribute('aria-pressed', an ? 'false' : 'true'); }
}

// ── Ngăn phải theo ngữ cảnh (đợt 3): tab "Câu đang chọn" + "Cả tài liệu" ──────────
// Thẻ câu chỉ còn dòng trạng thái; các ô chỉnh (số dòng kẻ, mức độ, thêm / đổi / xoá câu) nằm ở đây.
// Dùng lại đúng các hàm vẽ cũ (tlFillMeta, buildEditBar) — không viết lại logic.
let ctxTimer = null;

// Thu gọn / mở ngăn phải. Thu gọn còn một dải hẹp có nút mở; lựa chọn được nhớ cho lần sau.
function ctxToggle(mo) {
  const main = $('main');
  if (!main) return;
  const coFocus = $('ctx').contains(document.activeElement);
  const an = mo === undefined ? !main.classList.contains('ctx-an') : !mo;
  main.classList.toggle('ctx-an', an);
  $('ctx-thu').setAttribute('aria-expanded', an ? 'false' : 'true');
  $('ctx-mo').setAttribute('aria-expanded', an ? 'false' : 'true');
  try { localStorage.setItem('ngan_phai_an', an ? '1' : '0'); } catch { /* bỏ qua */ }
  if (coFocus) $(an ? 'ctx-mo' : 'ctx-thu').focus();     // con trỏ bàn phím không rơi vào chỗ vừa ẩn
}

function ctxTab(t) {
  ['cau', 'doc'].forEach(k => {
    const on = k === t, body = $('ctx-' + k), tab = $('ctx-tab-' + k);
    if (!body || !tab) return;
    body.hidden = !on;
    tab.classList.toggle('on', on);
    tab.setAttribute('aria-selected', on ? 'true' : 'false');
  });
}

function ctxFind(qid) {
  const secs = (state.currentDoc && state.currentDoc.sections) || [];
  for (let s = 0; s < secs.length; s++) {
    const qs = secs[s].questions || [];
    for (let i = 0; i < qs.length; i++) if (qs[i].id === qid) return { q: qs[i], sec: secs[s], secIdx: s, qIdx: i };
  }
  return null;
}

function ctxSelect(qid) {
  if (state.selQid === qid) return;
  state.selQid = qid;
  ctxRender();
  ctxTab('cau');
}

// Bấm hộ một nút trên thẻ của câu đang chọn (giải lại, thêm hình, ẩn / hiện lời giải)
function ctxClick(sel) {
  const card = state.selQid && $('card-' + state.selQid);
  const b = card && card.querySelector(sel);
  if (b) b.click();
}

function ctxStatusHtml(q) {
  const coGiai = !!(q.ai_solution || '').trim();
  const nHinh = (q.images || []).length + (q.option_images || []).reduce((a, x) => a + ((x || []).length), 0);
  const dapAn = String(q.correct_answer || '').trim();
  const row = (k, v, cls) => `<div class="ctx-row"><span>${k}</span><b class="${cls}">${v}</b></div>`;
  // Câu ghép: đoạn dữ liệu + hình chung nằm ở câu đầu nhóm — nói rõ để khỏi tưởng câu này "không có hình"
  const g = groupInfo(q);
  const nChung = g ? (g.leader.shared_images || []).length : 0;
  let hinh = nHinh ? nHinh + ' hình' : '';
  if (nChung) hinh += (hinh ? ' + ' : '') + nChung + ' hình dùng chung';
  return row('Đáp án Thầy chọn', dapAn ? escHtml(dapAn) : 'chưa chọn', dapAn ? 'ok' : 'muted')
       + row('Lời giải', coGiai ? (q.show_solution === false ? 'có · đang ẩn' : 'có') + ((q.solution_images || []).length ? ' · kèm hình' : '') : 'chưa có', coGiai ? 'ok' : 'muted')
       + row('Hình', hinh || 'không có', hinh ? '' : 'muted')
       + (q.nguon_goc ? row('Nguồn', q.nguon_goc.giu_nguyen ? (q.nguon_goc.bam ? 'dữ liệu chung đã đổi số, câu này giữ nguyên: ' : 'giữ nguyên câu gốc: ') + escHtml(q.nguon_goc.giu_nguyen) : 'đổi số từ câu gốc', '') : '')
       + (g ? row('Dữ liệu dùng chung', 'Câu ' + g.members.map(m => escHtml(String(m.number))).join(', '), '') : '');
}

function ctxStatus() {
  const f = state.selQid ? ctxFind(state.selQid) : null, box = $('ctx-status');
  if (f && box) box.innerHTML = ctxStatusHtml(f.q);
}
function ctxStatusSoon() { clearTimeout(ctxTimer); ctxTimer = setTimeout(ctxStatus, 400); }

function ctxRender() {
  const body = $('ctx-cau-body'), empty = $('ctx-cau-empty');
  if (!body || !empty) return;
  document.querySelectorAll('.question-card.sel').forEach(c => c.classList.remove('sel'));
  const f = state.selQid ? ctxFind(state.selQid) : null;
  body.innerHTML = '';
  if (!f) { state.selQid = null; empty.hidden = false; $('ctx-mo-chu').textContent = 'Ngăn phải'; return; }
  empty.hidden = true;
  const q = f.q, vd = q.kind === 'vi_du';
  $('ctx-mo-chu').textContent = (vd ? 'Ví dụ ' : 'Câu ') + q.number;     // dải hẹp khi thu gọn: đang chọn câu nào
  const card = $('card-' + q.id);
  if (card) card.classList.add('sel');

  body.appendChild(el('div', 'ctx-h',
    `<span class="q-number${vd ? ' is-example' : ''}">${vd ? 'VD ' : ''}${escHtml(String(q.number))}</span>` +
    `<div><b>${vd ? 'Ví dụ' : 'Câu'} ${escHtml(String(q.number))}</b><small>${escHtml(f.sec.label || '')}</small></div>`));

  body.appendChild(el('div', 'ctx-sec', 'Trạng thái'));
  const st = el('div', 'ctx-status', ctxStatusHtml(q));
  st.id = 'ctx-status';
  body.appendChild(st);

  const quick = el('div', 'ctx-quick');
  const qb = (html, title, sel, cls) => {
    const b = el('button', 'tl-btn' + (cls ? ' ' + cls : ''), html);
    b.title = title;
    b.onclick = () => ctxClick(sel);
    quick.appendChild(b);
  };
  qb(ic('giai-lai') + ' Giải lại', 'Giải lại câu này bằng AI', '.q-solve-btn', 'nhom-ai');
  qb(ic('hinh') + ' Thêm hình', 'Thêm ảnh / đồ thị vào câu (AI sẽ đọc ảnh khi giải)', '.q-img-btn');
  const bVe = el('button', 'tl-btn nhom-ai', ic('ve') + ' Vẽ hình lời giải');
  bVe.title = 'AI khai dữ kiện từ lời giải đã có, app tự tính và vẽ hình vectơ (lực, cường độ điện trường, ném…)';
  bVe.onclick = () => veHinhChoCau(q, bVe);
  quick.appendChild(bVe);
  qb(ic('mat') + ' Ẩn / hiện lời giải', 'Ẩn hoặc hiện lời giải của câu này', '.q-toggle-btn');
  const bTT = el('button', 'tl-btn nhom-ai', ic('doi') + ' Tạo câu tương tự');
  bTT.id = 'ctx-tuongtu';
  bTT.title = 'Cùng dạng, đổi số liệu: AI đọc câu một lần để viết khuôn, app chọn số mới, tính đáp án rồi nhờ AI giải lại để kiểm. Câu lí thuyết: AI soạn mệnh đề, một AI khác xét lại, rồi giải lại (chừng ba lượt AI)';
  bTT.onclick = () => ttMo(q.id);
  quick.appendChild(bTT);
  if (q.nguon_goc && q.nguon_goc.goc) {
    const bTra = el('button', 'tl-btn', ic('hoan-tac') + ' Trả lại câu gốc');
    bTra.title = 'Bỏ câu đổi số này, đưa câu gốc trở lại đúng chỗ';
    bTra.onclick = () => ttTraLai(q.id);
    quick.appendChild(bTra);
  }
  body.appendChild(quick);
  clipNgan(body, q);

  body.appendChild(el('div', 'ctx-sec', 'Dòng kẻ và mức độ'));
  const meta = el('div', 'q-meta');
  meta.id = 'ctx-meta';
  tlFillMeta(meta, q, true);
  body.appendChild(meta);

  body.appendChild(el('div', 'ctx-sec', 'Thêm, đổi, xoá'));
  body.appendChild(buildEditBar(q, f.secIdx, f.qIdx));
}

// ── Tạo câu tương tự, đổi số liệu (core/rut_khuon.py) ─────────────
// Khuôn của câu lưu ở máy chủ theo nội dung câu; mỗi đợt 4 câu mới, cả đợt được AI giải lại một lượt.
// luot: mỗi lần mở / đóng tăng 1, câu trả lời về muộn của lần trước bị bỏ qua.
const tt = { luot: 0, tai: 0, qid: '', bam: '', dot: 0, i: 0, cau: [], het: false, goc: null, dangKiem: false, loiKiem: '', mau: 'goc', coDS: false };
const TT_NHAN = { sgk: 'theo SGK', uoc_luong: 'ước lượng', ai_soan: 'AI soạn' };

// Chữ có ⟦số đổi⟧ và \htmlClass trong công thức → HTML đã tô màu; bảng số liệu viết kiểu Markdown → bảng
function ttHien(box, s) {
  box.innerHTML = ttBang(escHtml(s || '')).replace(/⟦([^⟧]*)⟧/g, '<span class="so-doi">$1</span>');
  if (typeof renderMathInElement === 'undefined') return;
  renderMathInElement(box, { delimiters: [{ left: '$', right: '$', display: false }], throwOnError: false, strict: false,
    trust: c => c.command === '\\htmlClass' });
}

function ttBang(s) {
  return s.replace(/(?:^[ \t]*\|.*\|[ \t]*(?:\n|$)){2,}/gm, khoi => {
    // dấu | của trị tuyệt đối trong $…$ không phải vách ngăn ô
    const hang = khoi.trim().split('\n').map(h => h.trim().slice(1, -1).replace(/\$[^$\n]*\$/g, m => m.replace(/\|/g, '\u0001')).split('|').map(o => o.trim().replace(/\u0001/g, '|'))).filter(h => !h.every(o => /^:?-{2,}:?$/.test(o)));
    return `<table class="tt-bang">${hang.map(h => `<tr>${h.map(o => `<td>${o}</td>`).join('')}</tr>`).join('')}</table>`;
  });
}

// Hình app vẽ ở 300 dpi: hiện gần đúng cỡ in; hình cắt từ đề để nguyên
function hinhCoThat(im, h) {
  if (h.mo_ta && h.width) im.style.width = Math.round(Math.min(h.width / 300 * 96 * 1.15, 480)) + 'px';
}

// ds: các hình [{filename, …}]
function ttHinh(box, ds, alt) {
  (ds || []).forEach(h => {
    const im = document.createElement('img');
    im.className = 'tt-hinh'; im.src = `/api/images/${encodeURIComponent(h.filename)}`; im.alt = alt; im.loading = 'lazy';
    hinhCoThat(im, h);
    box.appendChild(im);
  });
}

function ttBao(chu, loai) {              // loai: 'cho' (đang làm) · 'loi' · '' (xoá)
  const b = $('tt-bao');
  b.className = 'trang-thai' + (loai === 'loi' ? ' ghi-chu vang' : '');
  b.innerHTML = '';
  if (!chu) return;
  const d = el('div', loai === 'cho' ? 'tt-dang' : '', loai === 'cho' ? ic('dong-ho') + ' <span></span>' : '<span></span>');
  d.lastChild.textContent = chu;
  b.appendChild(d);
}

// Trình duyệt báo "Failed to fetch" khi app trên máy đang tắt
function ttLoi(e) {
  return /failed to fetch|networkerror|load failed/i.test(e.message || '') ? 'không nối được với app trên máy này (app đang tắt hoặc vừa khởi động lại)' : e.message;
}

async function ttGoi(url, body) {
  const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
    .catch(e => { throw new Error(ttLoi(e)); });
  const d = await r.json().catch(() => ({ error: 'Máy chủ trả lời không hợp lệ' }));
  if (d.error) throw Object.assign(new Error(d.error), { dang_nhap: d.dang_nhap });
  return d;
}

// Chỉ gửi câu đang chọn (và các câu cùng nhóm) kèm phạm vi đã học, không gửi cả đề
function ttTaiLieu(f) {
  const d = state.currentDoc, g = groupInfo(f.q);
  return { title: d.title, grade: d.grade, ai_scope: d.ai_scope || {}, level_note: d.level_note || '',
    sections: [{ ...f.sec, images: [], questions: g ? g.members : [f.q] }] };
}

// Các câu gốc của câu đang chọn: một câu, hoặc mọi câu của nhóm câu ghép
function ttCauGoc(f) {
  const g = groupInfo(f.q);
  return g ? g.members : [f.q];
}

// Chữ để nhận ra một câu đã có trong đề (câu Đúng–Sai có thể cùng đề dẫn, khác các ý; câu ghép nhận theo đoạn dữ liệu)
function ttKhoa(q) {                     // câu có hình: số liệu có thể chỉ khác nhau ở hình; câu lí thuyết: cùng câu dẫn, khác phương án
  return [q.text, ...(q.sub_items || []), ...(q.images || []).map(h => h.filename), ...((q.nguon_goc || {}).ly_thuyet ? q.options || [] : []).map(o => o.replace(/^\s*[A-D][.)]\s*/, '')).sort()].join('\n');
}
function ttDaCo(c) {
  const qs = tlAllQuestions();
  if (c.type !== 'nhom') return qs.some(q => ttKhoa(q) === ttKhoa(c));
  const dau = i => (c.nhom[i] ? ttKhoa(c.nhom[i]) : null);          // cả nhóm trùng: đoạn chung, hình chung và từng câu; số liệu có thể chỉ nằm ở một trong ba chỗ
  return qs.some(q => (q.shared_context || '').endsWith(c.chung) && (c.images || []).every(h => (q.shared_images || []).some(x => x.filename === h.filename))
    && ((g = groupInfo(q)) => (g ? g.members : [q]).every((m, i) => ttKhoa(m) === dau(i)))());
}

// bc: đổi thêm bối cảnh. force: khuôn đổi số đang tốt mà bc bật thì chỉ viết lại lời văn
async function ttMo(qid, force, bc) {
  const f = ctxFind(qid);
  if (!f) return;
  const luot = ++tt.luot;
  Object.assign(tt, { qid, bam: '', dot: 0, i: 0, cau: [], het: false, goc: null, dangKiem: false, loiKiem: '', mau: 'goc', coDS: false });
  document.querySelector('input[name="tt-mau"][value="goc"]').checked = true;
  $('tt-bc').checked = !!bc;
  $('tt-bc').disabled = true;
  const nhom = ttCauGoc(f), loai = f.q.kind === 'vi_du' ? 'Ví dụ' : 'Câu';
  $('tt-tieu-de').textContent = nhom.length > 1 ? `Tạo nhóm câu tương tự từ ${loai} ${nhom[0].number}–${nhom[nhom.length - 1].number} (dùng chung số liệu)` : `Tạo câu tương tự từ ${loai} ${f.q.number}`;
  ttVe();
  ttBao('Đang mở khuôn của câu này…', 'cho');
  $('tuongtu-modal').classList.add('show');
  $('tt-giu').focus();
  let kq = null;
  try {
    const r = await fetch('/api/tuongtu/khuon', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ document: ttTaiLieu(f), qid, force: !!force, boi_canh: !!bc }) });
    if (!r.ok) throw new Error(((await r.json().catch(() => ({}))).error) || 'Máy chủ không trả lời');
    await docSuKien(r, ev => {
      if (luot !== tt.luot) return;
      if (ev.type === 'buoc') ttBao(ev.text + '…', 'cho');
      else if (ev.type === 'notice') showToast(ev.text, 'warning', 12000);
      else if (ev.type === 'error') kq = { loiGoi: ev.text };
      else if (ev.type === 'done') kq = ev;
    });
    if (luot !== tt.luot) return;
    if (!kq) throw new Error('Máy chủ dừng giữa chừng');
    if (kq.loiGoi) throw new Error(kq.loiGoi);
  } catch (e) {
    if (luot === tt.luot) { ttBao('Chưa viết được khuôn: ' + ttLoi(e), 'loi'); ttNutThuLai(qid, 'Thử lại', !!force, bc); $('tt-bc').disabled = false; if (bc) $('tt-bc-hop').hidden = false; }
    return;
  }
  tt.bam = kq.bam;
  $('tt-bc').disabled = false;
  if (kq.trang_thai === 'dat') {
    tt.canDoc = (kq.can_doc || []).join('. ');
    tt.bcLai = !!kq.bc_lai;              // lí do cố định (số liệu có thật, có bảng…) thì hỏi lại AI cũng vậy
    ttTaiDot(0, [kq.vi_bc ? 'Câu mới dưới đây chỉ đổi số, chưa đổi bối cảnh: ' + kq.vi_bc : '', ...(kq.can_doc || [])].filter(Boolean).join('. '));
    return;
  }
  const li = kq.trang_thai === 'loi' ? kq.loi : kq.nhac;
  ttBao(kq.goc_lech ? 'App chưa tạo câu mới, vì đáp án câu gốc cần xem lại:' : kq.trang_thai === 'loi' ? 'AI viết khuôn hai lần đều chưa qua được bước thử, nên app không tạo câu mới:' : 'Câu này nên giữ nguyên:', 'loi');
  const ul = el('ul', 'tt-li-do');
  (li || []).slice(0, 5).forEach(x => { const m = el('li'); m.textContent = x; ul.appendChild(m); });
  $('tt-bao').appendChild(ul);
  if (kq.bam && !kq.goc_lech) ttNutThuLai(qid);          // không có băm: app từ chối trước khi hỏi AI (có hình, bảng số liệu…), hỏi lại cũng vậy
}

// vietLai = false: dùng khuôn đã có nếu có, chỉ hỏi AI khi câu chưa có khuôn
function ttNutThuLai(qid, ten, vietLai = true, bc = false) {
  const b = el('button', 'btn btn-secondary nho nhom-ai', ic('giai-lai') + ' ' + (ten || 'Nhờ AI viết lại khuôn'));
  b.onclick = () => ttMo(qid, vietLai, bc);
  $('tt-bao').appendChild(b);
}

async function ttTaiDot(dot, nhac) {       // nhac: điều cần nói thêm khi đã có câu mới
  const luot = tt.luot, f = ctxFind(tt.qid), tai = ++tt.tai;
  if (!f) { closeModal('tuongtu-modal'); return; }
  $('tt-doi').disabled = true;
  ttBao(tt.cau.some(c => c.ly_thuyet) ? 'Đang ghép câu mới…' : 'Đang chọn số mới…', 'cho');
  try {
    const d = await ttGoi('/api/tuongtu/sinh', { bam: tt.bam, dot, mau_ds: tt.mau, document: ttTaiLieu(f), qid: tt.qid });
    if (luot !== tt.luot || tai !== tt.tai) return;         // Thầy đã chọn kiểu khác trong lúc chờ
    d.cau.forEach((c, i) => { c.thu = dot * 4 + i + 1; });
    const cau = d.cau.filter(c => !ttDaCo(c));             // bộ số đã nhận vào đề thì thôi
    if (!cau.length) {
      if (!d.het) { ttTaiDot(dot + 1, nhac); return; }
      const lt = d.cau.some(c => c.ly_thuyet);
      tt.cau = []; ttBao(lt ? 'Đã dùng hết các câu soạn được từ câu này.' : 'Đã dùng hết các bộ số hợp lí của câu này.', 'loi'); ttVe(); return;
    }
    Object.assign(tt, { dot, i: 0, cau, het: d.het, goc: d.goc, coDS: d.co_ds, loiKiem: '' });
    ttBao(nhac || '', nhac ? 'loi' : '');
    if (nhac && tt.bcLai) ttNutThuLai(tt.qid, 'Nhờ AI viết lại lời văn', true, true);
    ttVe();
    ttKiem();
  } catch (e) {
    if (luot === tt.luot && tai === tt.tai) { ttBao('Không tạo được câu mới: ' + e.message, 'loi'); ttVe(); }
  }
}

async function ttKiem(lai) {
  const luot = tt.luot, dot = tt.dot, mau = tt.mau;
  if (!lai && tt.cau.every(c => c.kiem && c.kiem.kq !== 'chua')) return;
  tt.dangKiem = true; tt.loiKiem = '';
  if (lai) tt.cau.forEach(c => { if (c.kiem && c.kiem.kq === 'lech') c.kiem = null; });
  ttVe();
  let d = null, loi = '';
  try { d = await ttGoi('/api/tuongtu/kiem', { bam: tt.bam, dot, mau_ds: mau, lai: !!lai }); } catch (e) { loi = e.message; }
  if (luot !== tt.luot || dot !== tt.dot || mau !== tt.mau) return;
  tt.dangKiem = false; tt.loiKiem = loi;
  if (d) {
    (d.notices || []).forEach(t => showToast(t, 'warning', 12000));
    tt.cau.forEach(c => { c.kiem = (d.kiem || {})[String(c.nguon_goc.hat_giong)] || c.kiem; });
  }
  ttVe();
}

// da: chữ cái phương án đúng, hoặc bốn chữ Đ/S của câu Đúng–Sai
function ttKhung(box, to, options, da, hinh) {
  const t = el('div', 'tt-de'); ttHien(t, to.text); box.appendChild(t);
  ttHinh(box, hinh, 'Hình của câu');
  const ds = /^[ĐS?]{4}$/.test(da || '') ? da : '';
  (to.sub_items || []).forEach((o, i) => {
    const d = el('div', 'tt-pa' + (ds[i] === 'Đ' ? ' dung' : '')); ttHien(d, o); box.appendChild(d);
    if (ds[i] === 'Đ' || ds[i] === 'S') d.appendChild(el('span', 'tt-ds' + (ds[i] === 'S' ? ' sai' : ''), ds[i] === 'Đ' ? 'Đúng' : 'Sai'));
  });
  (options || []).forEach(o => {
    const d = el('div', 'tt-pa' + (da && !ds && o.trim().startsWith(da) ? ' dung' : '')); ttHien(d, o); box.appendChild(d);
  });
}

// Một bên của bảng so sánh. moi: câu mới (true) hay câu gốc; qs: các câu gốc trong tài liệu
function ttBen(box, c, goc, moi, qs) {
  box.innerHTML = '';
  const da = (x, q) => moi ? x.correct_answer : /[ĐS]/.test(x.da_goc || '') && !/^[ĐS]{4}$/.test(q.correct_answer || '') ? x.da_goc : String(q.correct_answer || '').trim();
  const khung = (x, options, q) => {
    ttKhung(box, moi ? x.to : x.to_goc, options, da(x, q), moi ? x.images : q.images);
    const dap = moi ? x.dap_an : q.correct_answer;
    if (!(options || []).length && !(x.to.sub_items || []).length && dap) { const d = el('div', 'tt-pa dung'); ttHien(d, 'Đáp án: ' + dap); box.appendChild(d); }
  };
  if (c.type !== 'nhom') { khung(c, moi ? c.options : goc.options, qs[0]); return; }
  const ch = el('div', 'tt-de tt-chung'); ttHien(ch, moi ? c.to_chung : c.to_chung_goc); box.appendChild(ch);
  ttHinh(box, moi ? c.images : qs.flatMap(q => q.shared_images || []), 'Hình dùng chung');
  c.nhom.forEach((x, i) => {
    const h = el('div', 'tt-so-cau', '<b></b> <small></small>');
    h.firstChild.textContent = `Câu ${qs[i].number}`;
    h.lastChild.textContent = x.giu && moi ? 'giữ nguyên: ' + x.giu : '';
    box.appendChild(h);
    khung(x, moi ? x.options : goc.nhom[i].options, qs[i]);
  });
}

// Lời giải, lỗi của từng phương án / từng ý sai, nguồn của con số
function ttChiTiet(them, c, qs) {
  const khoi = (ten, mo) => { const d = el('details', 'tt-khoi', '<summary></summary><div></div>'); d.open = mo; d.firstChild.textContent = ten; them.appendChild(d); return d.lastChild; };
  const cac = c.type === 'nhom' ? c.nhom : [c], ten = i => cac.length > 1 ? `Câu ${qs[i].number}: ` : '';
  if (cac.length > 1) {
    const b = khoi('Lời giải các câu mới', true);
    cac.forEach((x, i) => { b.appendChild(el('div', 'tt-so-cau', `<b>Câu ${escHtml(String(qs[i].number))}</b>`)); const d = el('div'); ttHien(d, x.ai_solution); b.appendChild(d); });
  } else ttHien(khoi('Lời giải câu mới', true), c.ai_solution);
  if (cac.some(x => (x.loi_nhieu || []).some(Boolean))) {
    const b = khoi(c.type === 'dung_sai' ? 'Mỗi ý sai mắc lỗi gì' : 'Vì sao học sinh hay chọn phương án sai', false);
    cac.forEach((x, i) => (x.loi_nhieu || []).forEach((l, j) => {
      if (l) { const d = el('div'); d.textContent = `${ten(i)}${x.type === 'dung_sai' ? 'abcd'[j] + ')' : getLetter(j) + ':'} ${l}`; b.appendChild(d); }
    }));
  }
  if ((c.nhan || []).length) {
    const b = khoi(c.ly_thuyet ? 'Câu chữ lấy từ đâu' : 'Con số lấy từ đâu', !!c.ly_thuyet);
    c.nhan.forEach(n => { const d = el('div', '', '<span class="tt-nhan-so"></span> <span></span>'); d.firstChild.textContent = TT_NHAN[n.loai] || n.loai; d.lastChild.textContent = n.chu; b.appendChild(d); });
  }
}

// Kết quả giải lại: [biểu tượng, câu nói]
function ttKetQua(kiem, dang, loi, lt) {
  const kq = kiem && kiem.kq !== 'chua' ? kiem.kq : '';
  return kq === 'khop' ? ['duyet', lt ? 'AI giải lại (không được thấy đáp án) chọn đúng đáp án. Câu do AI soạn, Thầy đọc kĩ rồi hãy nhận.' : 'AI giải lại (không được thấy đáp án) ra đúng đáp án app tính.']
    : kq === 'nghi_van' ? ['thong-tin', 'Đáp án khớp, nhưng Thầy xem thêm: ' + kiem.chu]
    : kq === 'lech' ? ['canh-bao', 'AI giải lại KHÔNG khớp: ' + kiem.chu + '. Câu này không nhận được, Thầy bấm ' + (lt ? 'Câu khác.' : 'Đổi số khác.')]
    : dang ? ['dong-ho', 'AI đang giải lại để đối chiếu đáp án…']
    : ['canh-bao', loi || 'AI chưa giải lại được câu này.'];
}

function ttVe() {
  const c = tt.cau[tt.i], co = !!c, f = ctxFind(tt.qid);
  ['tt-cot', 'tt-cho', 'tt-doi', 'tt-nhan'].forEach(x => { $(x).hidden = !co; });
  $('tt-mau').hidden = !tt.coDS;
  $('tt-bc-hop').hidden = !co || !!c.ly_thuyet || c.type === 'nhom' || !!(c.images || []).length;
  $('tt-kiem').innerHTML = $('tt-them').innerHTML = '';
  if (!co || !f) return;
  const kq = c.kiem && c.kiem.kq !== 'chua' ? c.kiem.kq : '';
  const qs = ttCauGoc(f);
  ttBen($('tt-goc'), c, tt.goc, false, qs);
  ttBen($('tt-moi'), c, tt.goc, true, qs);
  $('tt-thu').textContent = c.ly_thuyet ? `câu ${c.thu}, AI soạn` : `bộ số ${c.thu}` + (c.boi_canh ? `, bối cảnh: ${c.boi_canh}` : '');
  $('tt-doi').innerHTML = ic('giai-lai') + (c.ly_thuyet ? ' Câu khác' : ' Đổi số khác');
  $('tt-doi').disabled = false;
  $('tt-nhan').disabled = !(kq === 'khop' || kq === 'nghi_van');
  $('tt-nhan').title = $('tt-nhan').disabled ? 'Chỉ nhận được khi AI giải lại ra đúng đáp án' : '';

  // Kết quả giải lại
  const k = $('tt-kiem');
  k.className = 'tt-kq ' + (kq || 'cho');
  const [bt, chu] = ttKetQua(c.kiem, tt.dangKiem, tt.loiKiem, c.ly_thuyet);
  k.innerHTML = ic(bt) + ' <span></span>';
  k.lastChild.textContent = chu;
  if (!tt.dangKiem && (kq === 'lech' || !kq)) {
    const b = el('button', 'btn btn-secondary nho nhom-ai', ic('giai-lai') + ' Giải lại lần nữa');
    b.onclick = () => ttKiem(true);
    k.appendChild(b);
  }
  ttChiTiet($('tt-them'), c, qs);
}

function ttDoiMau(mau) {                 // câu Đúng–Sai: giữ mẫu Đ/S của câu gốc hay trộn lại
  tt.mau = mau;
  tt.dangKiem = false;
  ttTaiDot(0);
}

function ttDoiSo() {
  const nhac = tt.canDoc || '';          // điều phải đọc kĩ đúng cho mọi câu của khuôn này
  ttBao(nhac, nhac ? 'loi' : '');
  if (tt.i < tt.cau.length - 1) { tt.i++; ttVe(); $('tt-moi').closest('.modal-body').scrollTop = 0; }
  else if (!tt.het) ttTaiDot(tt.dot + 1, nhac);
  else { showToast((tt.cau[tt.i] || {}).ly_thuyet ? 'Đã đi hết các câu soạn được, quay lại câu đầu' : 'Đã đi hết các bộ số hợp lí, quay lại bộ đầu', 'info'); if (tt.dot) ttTaiDot(0, nhac); else { tt.i = 0; ttVe(); } }
}

// Đáp án ghi vào câu mới: câu gốc có ghi đáp án thì câu mới cũng có (core/rut_khuon.dap_an_moi)
function ttDapAn(x, cu) {
  const d = x.dap_so || {}, so = s => { const t = String(s || '').replace(/[$\s]/g, ''); return /^[+-]?\d+([.,]\d+)?$/.test(t) ? parseFloat(t.replace(',', '.')) : NaN; };
  if (x.correct_answer || !String(cu || '').trim() || !d.chu) return x.correct_answer;
  return Math.abs(so(cu) - so(d.cu)) <= 1e-9 * Math.abs(so(cu)) ? d.moi : d.chu;
}

// Các câu khác trong phần đang lấy số liệu của câu này ("Với lò xo ở Câu 1…", "vật ở câu trên")
// Câu không có hình mà nói "đồ thị trên", "Hình 1": đọc số liệu trên hình của câu khác (cùng luật với core/de_tuong_tu.py)
const TT_HINH_KHAC = /(?<!\p{L})(?:(đồ thị|hình(?: vẽ)?|bảng(?: số liệu)?|sơ đồ|mạch điện)(?:(?:(?:\s+\p{L}+){0,4}\s+(?:nói|đã cho|cho|vẽ)\s+(?:ở\s+)?trên|\s+(?:ở\s+|bên\s+|phía\s+)?(?:trên|trước))(?!\s+(?:hệ|hình|giấy|cùng|trục|lớp|mặt|một|máy|mạng|bảng)(?!\p{L}))|\s+(này|đó|ấy))(?!\p{L})|(hình(?: vẽ)?|đồ thị|bảng)\s+(\d{1,2}(?:\.\d{1,2})?)(?![\d,.]*\d))/giu;
const TT_TA_MACH = /nguồn|điện trở|bóng đèn|mắc|nối|ampe|vôn|tụ điện|cuộn/iu;
const TT_LA_BANG = /^[ \t]*\|.*\|[ \t]*$/m;
function ttHinhKhac(chu, chung, coAnh) {               // → [{bang, so, chiTen}]; chiTen: chỉ tính khi đúng tên "Bảng 2" ấy nằm ở câu khác
  if (coAnh) return [];
  chu = String(chu || '').normalize('NFC');
  chung = chung || '';
  return [...chu.matchAll(TT_HINH_KHAC)].map(m => {
    const vat = (m[1] || m[3]).toLowerCase(), so = m[4] || '', bang = vat.startsWith('bảng'), truoc = chu.slice(0, m.index);
    if (so && /^ *(?:V|W|Ω|cm|mm|kg|D)(?![\p{L}\d_])/u.test(chu.slice(m.index + m[0].length))) return null;      // "bảng 12 V", "hình 3D"
    if (bang && (TT_LA_BANG.test(chung) || TT_LA_BANG.test(so || m[2] ? chu : truoc))) return so ? { bang, so, chiTen: true } : null;      // bảng của chính câu này
    if ((m[2] || vat === 'sơ đồ' || vat === 'mạch điện') && (new RegExp('(?<!\\p{L})' + vat.split(' ')[0] + '(?!\\p{L})', 'iu').test(truoc + '\n' + chung) || vat === 'mạch điện' && TT_TA_MACH.test(truoc.replace(/[^.?!\n]*$/, '')))) return null;
    return { bang, so, chiTen: false };
  }).filter(Boolean);
}
function ttDungHinh(q, goc, qs) {
  const chung = x => ((groupInfo(x) || { leader: x }).leader.shared_context || ''), nhomAnh = x => (groupInfo(x) || { leader: {} }).leader.shared_images || [];
  const anh = x => !!((x.images || []).length || (x.shared_images || []).length || nhomAnh(x).length), bang = x => TT_LA_BANG.test(x.text || '') || TT_LA_BANG.test(chung(x));
  const i = qs.indexOf(q), nhom = (groupInfo(q) || { members: [] }).members;
  const quanh = [chung(q), ...nhom.slice(0, Math.max(nhom.indexOf(q), 0)).map(x => x.text || '')].join('\n');
  return ttHinhKhac([q.text, ...(q.options || []), ...(q.sub_items || [])].join('\n'), quanh, anh(q)).some(m => {
    const co = m.bang ? x => bang(x) || anh(x) : anh;
    let truoc = qs.slice(0, i).filter(co);
    if (m.bang && truoc.some(bang)) truoc = truoc.filter(bang);
    let chon = truoc[truoc.length - 1];
    if (m.so) {                                          // "Hình 2": câu có hình mang đúng tên ấy, gần nhất phía trước; không có tên thì câu có hình gần nhất
      const ten = new RegExp('(?:hình|đồ thị|bảng)\\s+' + m.so.replace('.', '\\.') + '(?![\\p{L}\\d_,]*\\d)', 'iu');
      const dung = qs.filter(x => x !== q && co(x) && ten.test(((x.text || '') + chung(x)).normalize('NFC')));
      const sau = dung.filter(x => qs.indexOf(x) < i).pop() || dung[0];
      chon = sau || (m.chiTen ? null : chon);
    }
    return !!chon && goc.includes(chon);
  });
}

function ttCauDung(f, goc) {
  const so = goc.map(q => String(q.number)), qs = f.sec.questions, cuoi = qs.indexOf(goc[goc.length - 1]);
  return qs.filter((q, i) => !goc.includes(q) && (ttDungHinh(q, goc, qs) || [...[q.text, ...(q.options || []), ...(q.sub_items || [])].join('\n').normalize('NFC')
    .matchAll(/(?<!\p{L})(?:câu|bài(?:\s+(?:toán|tập))?|ví\s+dụ)\s+(?:số\s+)?(?:(\d{1,3})(?![\d,.]*\d)|(?:ở\s+|ngay\s+)?(?:trên|trước)(?!\p{L}))/giu)].some(m => m[1] ? so.includes(m[1]) : i === cuoi + 1)));
}

function ttNhan() {
  const c = tt.cau[tt.i], f = ctxFind(tt.qid);
  if (!c || !f || $('tt-nhan').disabled) return;
  const thay = document.querySelector('input[name="tt-vi-tri"]:checked').value === 'thay', qs = f.sec.questions, goc = ttCauGoc(f), nhom = c.type === 'nhom';
  const dung = thay ? ttCauDung(f, goc) : [];
  if (dung.length && !confirm(`Câu ${dung.map(q => q.number).join(', ')} đang dùng số liệu của câu này. Thay số ở đây thì các câu đó không còn đúng. Vẫn thay?`)) return;
  const moi = (nhom ? c.nhom : [c]).map((x, i) => {
    const q = goc[i], m = Object.assign(newQuestion('', q), {
      text: x.text, images: [...(x.images || [])], options: [...x.options], option_images: x.options.map(() => []), sub_items: [...x.sub_items],
      correct_answer: ttDapAn(x, q.correct_answer), ai_solution: x.ai_solution, kind: q.kind || '', nguon_goc: { ...c.nguon_goc, kiem: c.kiem.kq },
    });
    if (tlOwn(q)) m.answer_lines = q.answer_lines;
    if (x.level_ai) m.level_ai = x.level_ai;             // mức của câu gốc làm đề xuất, Thầy vẫn phải duyệt
    if (x.giu) m.nguon_goc.giu_nguyen = x.giu;
    return m;
  });
  if (thay) {
    moi.forEach((m, i) => {
      m.number = goc[i].number;
      m.nguon_goc.goc = goc[i];                          // giữ nguyên câu gốc để trả lại được
      qs.splice(qs.indexOf(goc[i]), 1, m);
    });
  } else {
    let vt = qs.indexOf(goc[goc.length - 1]) + 1;
    moi.forEach(m => chenCau(qs, vt++, m));
  }
  if (nhom) {
    const g = 'g_' + Math.random().toString(16).slice(2, 10);
    moi.forEach(m => { m.group_id = g; });
    const so = {};                                       // "Dùng dữ liệu sau cho Câu 5 và Câu 6" → số câu mới
    goc.forEach((q, i) => { so[q.number] = moi[i].number; });
    moi[0].shared_context = (c.dan || '').replace(/\d+/g, x => so[x] ?? x) + c.chung;
    moi[0].shared_images = [...(c.images || [])];
  }
  closeModal('tuongtu-modal');
  state.selQid = moi[0].id;
  afterStructureEdit();
  $('card-' + moi[0].id)?.scrollIntoView({ block: 'center' });
  const ten = moi.length > 1 ? `Câu ${moi[0].number}–${moi[moi.length - 1].number}` : `Câu ${moi[0].number}`;
  showToast(thay ? `Đã thay ${ten}. Muốn lấy lại câu cũ: ngăn phải, Trả lại câu gốc` : `Đã thêm câu tương tự thành ${ten}`, 'success', 5000);
}

function ttTraLai(qid) {
  const f = ctxFind(qid), goc = f && f.q.nguon_goc && f.q.nguon_goc.goc;
  if (!goc) return;
  const ds = ttCauGoc(f).filter(q => q.nguon_goc && q.nguon_goc.goc);      // nhóm câu ghép dùng chung số liệu nên trả lại cả nhóm
  ds.forEach(q => {
    q.nguon_goc.goc.number = q.number;
    f.sec.questions.splice(f.sec.questions.indexOf(q), 1, q.nguon_goc.goc);
  });
  state.selQid = goc.id;
  afterStructureEdit();
  showToast(ds.length > 1 ? `Đã trả lại ${ds.length} câu gốc của nhóm` : 'Đã trả lại câu gốc', 'success');
}

// ── Tạo đề tương tự: cả đề một lượt (core/de_tuong_tu.py) ─────────
// Mỗi "mục" là một câu lẻ hoặc một nhóm câu ghép. Đề gốc không bị sửa: bấm Tạo đề thì máy chủ dựng tài liệu mới từ các mục đã nhận.
const dt = { luot: 0, muc: [], deSo: 2, mau: 'tron', ngat: null, daChay: false, taoXong: false, dangLap: false, moc: 0 };

function dtCau(ds) { return ds.reduce((a, m) => a + m.qids.length, 0); }
function dtKq(m) { return m.c && m.c.kiem && m.c.kiem.kq !== 'chua' ? m.c.kiem.kq : ''; }

// 'doi' (câu mới khớp hoặc Thầy đã nhận) · 'giu' · 'xem' (cần xem) · 'dang' · 'cho' (chưa làm xong)
function dtLoai(m) {
  if (m.tt === 'giu' || m.giu) return 'giu';
  if (m.nhan) return 'doi';
  if (m.dang) return 'dang';
  if (m.tt === 'loi' || m.tt === 'hoi_lai') return 'xem';
  const kq = dtKq(m);
  return kq === 'khop' ? 'doi' : kq ? 'xem' : 'cho';
}

async function dtMo() {
  if (!state.currentDoc || !tlAllQuestions().length) { showToast('Thầy mở hoặc nhập một đề trước đã.', 'warning'); return; }
  const luot = ++dt.luot;
  Object.assign(dt, { muc: [], mau: 'tron', ngat: null, daChay: false, taoXong: false, dangLap: false, xem: null, lt: !!localStorage.getItem('dt_ly_thuyet'), bc: !!localStorage.getItem('dt_boi_canh') });
  $('dt-lt').checked = dt.lt; $('dt-bc').checked = dt.bc;
  $('dt-them').hidden = true;
  document.querySelectorAll('input[name="dt-mau"]').forEach(x => { x.disabled = false; x.checked = x.value === 'tron'; });
  $('dt-ds').innerHTML = $('dt-dem').innerHTML = '';
  $('dt-tieu-de').textContent = 'Tạo đề tương tự';
  $('detuongtu-modal').classList.add('show');
  $('dt-dong').focus();
  dtXem(luot);
}

// Hai ô "Làm thêm": chọn trước khi chạy, nhớ cho lần sau
function dtDoiThem() {
  if (dt.daChay || dt.ngat) return;
  dt.lt = $('dt-lt').checked; dt.bc = $('dt-bc').checked;
  localStorage.setItem('dt_ly_thuyet', dt.lt ? '1' : ''); localStorage.setItem('dt_boi_canh', dt.bc ? '1' : '');
  dtXem(++dt.luot);
}
function dtKhoaThem(khoa) { ['dt-lt', 'dt-bc'].forEach(x => { $(x).disabled = khoa; }); }

// Câu nào đổi được, chừng mấy lượt AI, bao nhiêu tiền. Không gọi AI
async function dtXem(luot) {
  dt.muc = [];
  $('dt-ds').innerHTML = $('dt-dem').innerHTML = '';
  dtKhoaThem(true);
  dtBao('Đang xem đề có những câu nào đổi được…', 'cho');
  dtNut();
  try {
    const x = await ttGoi('/api/tuongtu/xem', { document: state.currentDoc, ly_thuyet: dt.lt, boi_canh: dt.bc });
    if (luot !== dt.luot) return;
    dt.xem = x;
    dt.deSo = x.de_so;
    dt.muc = x.muc.map(m => ({ ...m, coSan: m.tt === 'co', tt: ['giu', 'loi'].includes(m.tt) ? m.tt : 'cho', n: 0, dot: {} }));
  } catch (e) {
    if (luot === dt.luot) { dtBao('Chưa xem được đề: ' + e.message, 'loi'); dtKhoaThem(false); }
    return;
  }
  dtKhoaThem(false);
  $('dt-them').hidden = false;
  const x = dt.xem, doi = dt.muc.filter(m => m.tt !== 'giu');
  $('dt-tieu-de').textContent = `Tạo đề tương tự: ${(state.currentDoc.title || 'Tài liệu').replace(/\s*[–—-]\s*Đề\s*\d+\s*$/, '')} – Đề ${dt.deSo}`;
  $('dt-mau').hidden = !doi.some(m => m.ds);
  dt.muc.forEach(m => { const o = el('article', 'dt-muc'); o.id = 'dt-muc-' + m.uid; $('dt-ds').appendChild(o); });
  dtVeHet();
  if (!doi.length) { dtBao('Không có câu nào đổi số được, lí do ghi ở từng câu.' + (dt.lt ? '' : ' Đề nhiều câu lí thuyết thì Thầy đánh dấu ô "câu lí thuyết" ở trên.'), 'loi'); return; }
  const lech = dt.muc.filter(m => m.tt === 'loi' && m.goc_lech).length, hong = x.hong - lech;
  const vi = (hong ? ` ${hong} mục AI đã thử mà khuôn không đạt, lí do ghi ở từng câu. Thầy bấm "Nhờ AI viết lại khuôn" ở câu muốn thử lại.` : '')
    + (lech ? ` ${lech} câu Thầy cần xem lại đáp án của đề gốc: AI xét lại ra đáp án khác.` : '');
  if (!x.luot) { dtBao(vi.trim(), 'loi'); return; }
  const usd = tpUSD(x.usd);
  const tien = x.tinh_tien ? `, có tính tiền, ${usd}` : `. Hết lượt miễn phí thì app tự sang khóa Claude, có tính tiền: khi đó ${usd}`;
  dtBao(x.loi_ai ? x.loi_ai
    : `${x.khuon_moi ? `AI sẽ viết khuôn cho ${x.khuon_moi} mục chưa có khuôn${x.lt_moi ? ` (${x.lt_moi} câu lí thuyết thì soạn mệnh đề)` : ''}` : 'Các câu đổi được đều đã có khuôn'}${x.bc_moi ? `, viết lại lời văn ${x.bc_moi} câu theo bối cảnh khác` : ''}, app chọn số mới và tính đáp án, rồi AI giải lại từng câu mà không thấy đáp án: chừng ${x.luot} lượt AI`
      + (x.duong ? `, qua ${x.duong.replace(/\s*\(có tính tiền\)/, '')}` : '') + tien + '.'
      + vi
      + (x.da_doi ? ' Đề đang mở là đề đã đổi số; mở đề gốc rồi tạo thì dùng lại khuôn cũ, đỡ tốn lượt.' : ''), x.loi_ai ? 'loi' : '');
}
function tpUSD(x) { return x < .01 ? 'dưới 0,01 USD' : `chừng ${x.toFixed(2).replace('.', ',')} USD`; }

function dtBao(chu, loai) {
  const b = $('dt-bao');
  b.className = 'trang-thai' + (loai === 'loi' ? ' ghi-chu vang' : '');
  b.innerHTML = loai === 'cho' ? `<div class="tt-dang">${ic('dong-ho')} <span></span></div>` : '<div><span></span></div>';
  b.querySelector('span').textContent = chu || '';
  b.hidden = !chu;
}

// Một nút hai vai: Bắt đầu / Làm tiếp, và Dừng. Bấm đúp thì cú thứ hai rơi đúng vào vai mới (dừng rồi chạy tiếp, tốn tiền) nên bỏ qua
function dtBam() {
  if (Date.now() - dt.moc < 700) return;
  dt.moc = Date.now();
  if (dt.ngat) dt.ngat.abort(); else dtChay();
}

// Chạy các mục chưa xong. chi: chỉ các mục này; vietLai: bỏ khuôn cũ, nhờ AI viết lại
async function dtChay(chi, vietLai) {
  if (dt.ngat || dt.taoXong || dt.dangLap) return;
  const lam = dt.muc.filter(m => chi ? chi.includes(m.uid) : !m.giu && !m.nhan && (dtLoai(m) === 'cho' || m.tt === 'hoi_lai'));
  if (!lam.length) return;
  const luot = dt.luot, ngat = dt.ngat = new AbortController(), tim = {};
  dt.daChay = true;
  lam.forEach(m => { tim[m.uid] = m; Object.assign(m, { dang: true, viec: 'chay', text: 'Đang chờ tới lượt', tt: 'cho', li_do: '' }); if (vietLai) Object.assign(m, { c: null, dot: {}, nhan: false }); });
  document.querySelectorAll('input[name="dt-mau"]').forEach(x => { x.disabled = true; });      // mẫu Đ/S chọn trước khi chạy
  dtKhoaThem(true);
  dtBao('Đang chạy cả đề. Câu nào xong hiện ngay câu đó; bấm Dừng thì các câu đã xong vẫn giữ.', 'cho');
  dtVeHet();
  let loi = '', xong = null, dung = false;
  try {
    const r = await fetch('/api/tuongtu/de', { method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: ngat.signal,
      body: JSON.stringify({ document: state.currentDoc, de_so: dt.deSo, mau_ds: dt.mau, chi: lam.map(m => m.uid), viet_lai: !!vietLai, ly_thuyet: dt.lt, boi_canh: dt.bc }) });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || `Lỗi máy chủ ${r.status}`);
    await docSuKien(r, ev => {
      if (luot !== dt.luot) return;
      if (ev.type === 'notice') showToast(ev.text, 'warning', 12000);
      else if (ev.type === 'error') loi = ev.text;
      else if (ev.type === 'done') xong = ev;
      if (ev.type !== 'cau' || !tim[ev.uid]) return;
      const m = tim[ev.uid];
      if (m.viec !== 'chay') return;                        // Thầy vừa đổi số khác cho câu này
      if (ev.tt === 'dang') m.text = ev.text;
      else if (ev.tt === 'moi') Object.assign(m, { c: ev.cau, goc: ev.goc, bam: ev.bam, n: ev.n, canDoc: ev.can_doc || [], li_do: [ev.nhac, ...(ev.can_doc || [])].filter(Boolean).join('; '), bcLai: !!ev.bc_lai, coSan: true, dang: !dtCoKq(ev.cau), text: 'AI đang giải lại' });
      else if (ev.tt === 'kiem') { m.c.kiem = ev.kiem; m.dang = false; }
      else Object.assign(m, { tt: ev.tt, li_do: ev.li_do, bam: ev.bam || m.bam, goc_lech: ev.goc_lech, dang: false });
      if (dtLoai(m) === 'xem') m.mo = true;
      dtVeMuc(m);
      dtNut();
    });
    if (!xong && !loi) loi = 'Mất kết nối với app giữa chừng.';
  } catch (e) {
    if (ngat.signal.aborted) dung = true; else loi = ttLoi(e);
  }
  if (luot !== dt.luot) return;
  dt.ngat = null;
  dt.moc = Date.now();
  lam.forEach(m => { if (m.viec === 'chay') m.dang = false; });
  document.querySelectorAll('input[name="dt-mau"]').forEach(x => { x.disabled = dt.muc.some(m => m.c); });
  dtVeHet();
  const con = dtCau(dt.muc.filter(m => dtLoai(m) === 'cho'));
  const luotAI = xong && xong.luot ? ` Đã dùng ${xong.luot} lượt AI` + (xong.luot_claude ? `, khóa Claude tính ${tpUSD(xong.usd)}.` : '.') : '';
  if (dung) dtBao(`Đã dừng.${con ? ` Còn ${con} câu chưa làm, bấm Làm tiếp để chạy nốt; khuôn đã viết xong thì không hỏi AI lại.` : ''} Lượt AI đang chạy dở vẫn chạy nốt và được lưu${dt.xem && dt.xem.tinh_tien ? ', có tính tiền' : ''}.`, '');
  else if (loi) dtBao('Chưa chạy hết: ' + loi + luotAI, 'loi');
  else dtBao((dt.muc.some(m => dtLoai(m) === 'doi') ? 'Xong. Thầy xem từng câu rồi bấm Nhận, hoặc nhận hết các câu đã khớp.' : 'Xong, nhưng chưa câu mới nào khớp; lí do ghi ở từng câu.') + luotAI, '');
}
function dtCoKq(c) { return !!(c.kiem && c.kiem.kq !== 'chua'); }

function dtDem() {
  const n = { doi: 0, giu: 0, xem: 0, dang: 0, cho: 0 };
  dt.muc.forEach(m => { n[dtLoai(m)] += m.qids.length; });
  return n;
}

function dtNut() {
  const n = dtDem(), con = n.cho + n.dang, khop = dt.muc.filter(m => dtLoai(m) === 'doi' && !m.nhan), nhan = dt.muc.filter(m => m.nhan && !m.giu);
  $('dt-dem').innerHTML = dt.muc.length ? `<b class="doi">đổi ${n.doi}</b> · <b>giữ nguyên ${n.giu}</b> · <b class="xem">cần xem ${n.xem}</b>` + (con ? ` · <span>còn ${con} câu chưa xong</span>` : '') : '';
  const c = $('dt-chay'), dang = !!dt.ngat, daChay = dt.daChay;
  c.hidden = dt.taoXong || !dang && !n.cho && !dt.muc.some(m => m.tt === 'hoi_lai' && !m.giu);
  c.disabled = dt.dangLap;
  c.className = 'btn ' + (dang ? 'btn-danger' : daChay ? 'btn-secondary' : 'btn-primary');
  c.innerHTML = dang ? ic('dong') + ' Dừng' : ic('chay') + (daChay ? ' Làm tiếp' : ' Bắt đầu');
  const a = $('dt-nhan-het');
  a.hidden = !khop.length || dt.taoXong || dt.dangLap;
  a.innerHTML = ic('duyet') + ` Nhận hết ${dtCau(khop)} câu đã khớp`;
  const t = $('dt-tao');
  t.hidden = !daChay || dt.taoXong;
  t.disabled = dang || dt.dangLap || !nhan.length;
  t.title = dang ? 'Đợi chạy xong, hoặc bấm Dừng trước' : nhan.length ? 'Lập tài liệu mới trong Thư viện, đề gốc giữ nguyên' : 'Nhận ít nhất một câu mới đã';
  t.innerHTML = ic('tep-chu') + ` Tạo Đề ${dt.deSo}`;
  $('dt-da-nhan').textContent = daChay ? `Đã nhận ${dtCau(nhan)} câu` : '';
}

function dtVeHet() { dt.muc.forEach(dtVeMuc); dtNut(); }

function dtVeMuc(m) {
  const o = $('dt-muc-' + m.uid);
  if (!o) return;
  const loai = dtLoai(m), kq = dtKq(m), f = ctxFind(m.uid), qs = f ? ttCauGoc(f) : [];
  o.className = 'dt-muc ' + loai + (m.nhan ? ' nhan' : '');
  o.innerHTML = '';
  const dau = el('div', 'dt-dau');
  const mo = el('button', 'dt-mo', `${ic(m.mo ? 'xuong' : 'phai')} <b></b> <small></small> <span class="dt-chu"></span>`);
  mo.setAttribute('aria-expanded', String(!!m.mo));
  mo.children[1].textContent = m.ten;
  mo.children[2].textContent = m.phan === 'lý thuyết' ? 'phần lý thuyết' : 'Phần ' + m.phan;
  const c = m.c && loai !== 'giu' ? m.c : null;
  // Dòng thu gọn: không trải bảng ra; số có thể chỉ đổi ở hình nên phải nói là có hình mới
  ttHien(mo.lastChild, (c ? (c.type === 'nhom' ? c.to_chung : c.to.text) : m.tom_tat).replace(/^[ \t]*\|.*$\n?/gm, ''));
  if (c && (c.images || []).length) mo.insertBefore(el('span', 'dt-hinh', ic('hinh') + ' hình mới'), mo.lastChild);
  if (c && (c.ly_thuyet || c.boi_canh)) { const d = el('span', 'dt-hinh'); d.textContent = c.ly_thuyet ? 'AI soạn' : c.boi_canh; mo.insertBefore(d, mo.lastChild); }
  mo.onclick = () => { m.mo = !m.mo; dtVeMuc(m); };
  dau.appendChild(mo);
  const nhan = { doi: m.nhan ? 'Đã nhận' : 'Đã khớp', giu: 'Giữ nguyên', xem: 'Cần xem', dang: m.text, cho: dt.muc.some(x => x.c) ? 'Chưa làm' : m.coSan ? 'Đã có khuôn' : 'Chờ' }[loai];
  const chip = el('span', 'dt-chip ' + loai); chip.textContent = nhan; dau.appendChild(chip);
  const nut = el('div', 'dt-nut'), them = (ten, bt, f, tat, vai) => {
    const b = el('button', 'btn nho ' + (vai || 'btn-secondary'), ic(bt) + ' ' + ten);
    b.onclick = f; b.disabled = !!tat; nut.appendChild(b); return b;
  };
  if (loai !== 'dang' && !dt.taoXong && !dt.dangLap) {
    const chay = !!dt.ngat;
    if (m.giu) them('Bỏ giữ', 'hoan-tac', () => { m.giu = false; dtVeMuc(m); dtNut(); });
    else if (m.tt === 'giu') { if (m.bam) them('Nhờ AI viết lại khuôn', 'giai-lai', () => dtChay([m.uid], true), chay); }
    else {
      if (m.c && kq) {
        if (kq !== 'lech') them(m.nhan ? 'Đã nhận' : 'Nhận', 'duyet', () => { m.nhan = !m.nhan; dtVeMuc(m); dtNut(); }, false, m.nhan ? 'btn-primary' : '').setAttribute('aria-pressed', String(!!m.nhan));
        them(m.lt ? 'Câu khác' : 'Đổi số khác', 'giai-lai', () => dtDoiSo(m));
      }
      if (m.c && m.bcLai && !m.nhan) them('Nhờ AI viết lại lời văn', 'giai-lai', () => dtChay([m.uid], true), chay);
      if (m.tt === 'loi' && !m.goc_lech) them('Nhờ AI viết lại khuôn', 'giai-lai', () => dtChay([m.uid], true), chay);
      if (m.tt === 'hoi_lai' || m.c && !kq) them('Thử lại', 'giai-lai', () => m.c && m.tt !== 'hoi_lai' ? dtDoiSo(m, true) : dtChay([m.uid]), chay);
      if (m.c || m.tt !== 'cho') them('Giữ câu gốc', 'sach', () => { m.giu = true; m.nhan = false; dtVeMuc(m); dtNut(); });
    }
  }
  dau.appendChild(nut);
  o.appendChild(dau);
  const li = m.giu ? 'Thầy chọn giữ câu gốc' : m.li_do;
  if (li && (loai !== 'doi' || m.c)) { const d = el('div', 'dt-li-do', ic(loai === 'giu' ? 'thong-tin' : 'canh-bao') + ' <span></span>'); d.lastChild.textContent = li; o.appendChild(d); }
  if (!m.mo) return;
  const than = el('div', 'dt-than');
  o.appendChild(than);
  if (!c || !qs.length) {
    const g = el('section', 'tt-o', '<h4>Câu gốc</h4><div></div>');
    qs.forEach(q => { if (q.shared_context) { const d = el('div', 'tt-de tt-chung'); ttHien(d, q.shared_context); g.lastChild.appendChild(d); } ttHinh(g.lastChild, q.shared_images, 'Hình dùng chung'); ttKhung(g.lastChild, q, q.options, String(q.correct_answer || '').trim(), q.images); });
    than.appendChild(g);
    return;
  }
  const cot = el('div', 'tt-cot', '<section class="tt-o"><h4>Câu gốc</h4><div></div></section><section class="tt-o tt-o-moi"><h4>Câu mới</h4><div></div></section>');
  ttBen(cot.children[0].lastChild, c, m.goc, false, qs);
  ttBen(cot.children[1].lastChild, c, m.goc, true, qs);
  than.appendChild(cot);
  const [bt, chu] = ttKetQua(c.kiem, m.dang, '', c.ly_thuyet), k = el('div', 'tt-kq ' + (kq || 'cho'), ic(bt) + ' <span></span>');
  k.lastChild.textContent = chu;
  than.appendChild(k);
  const ct = el('div'); ttChiTiet(ct, c, qs); than.appendChild(ct);
}

// Câu kế tiếp của cùng khuôn: không viết khuôn lại, cả đợt 4 câu giải lại trong một lượt AI
// giu = true: vẫn bộ số đang hiện, chỉ nhờ AI giải lại
async function dtDoiSo(m, giu) {
  const luot = dt.luot, f = ctxFind(m.uid);
  if (!f || m.dang || dt.taoXong || dt.dangLap) return;
  Object.assign(m, { dang: true, viec: 'doi', nhan: false, li_do: (m.canDoc || []).join('; '), text: giu ? 'AI đang giải lại' : m.lt ? 'Đang ghép câu khác' : 'Đang chọn số mới' });
  dtVeMuc(m); dtNut();
  try {
    let n = giu ? m.n : m.n + 1, dot = Math.floor(n / 4);
    const lay = async d => {
      if (!m.dot[d]) m.dot[d] = await ttGoi('/api/tuongtu/sinh', { bam: m.bam, dot: d, mau_ds: dt.mau, document: ttTaiLieu(f), qid: m.uid });
      return m.dot[d];
    };
    let x = await lay(dot);
    if (!x.cau[n % 4]) { n = 0; dot = 0; x = await lay(0); if (luot === dt.luot) showToast(`${m.ten}: đã đi hết ${m.lt ? 'các câu soạn được, quay lại câu đầu' : 'các bộ số hợp lí, quay lại bộ đầu'}`, 'info'); }
    if (luot !== dt.luot) return;
    Object.assign(m, { n, c: x.cau[n % 4], goc: x.goc });
    const de = m.c.kiem && m.c.kiem.de;
    if (de && de !== dt.deSo) m.li_do = [`${m.lt ? 'câu' : 'bộ số'} này đã dùng ở Đề ${de}`, ...(m.canDoc || [])].join('; ');
    if (!dtCoKq(m.c)) {
      m.text = 'AI đang giải lại';
      dtVeMuc(m);
      const k = await ttGoi('/api/tuongtu/kiem', { bam: m.bam, dot, mau_ds: dt.mau });
      if (luot !== dt.luot) return;
      (k.notices || []).forEach(t => showToast(t, 'warning', 12000));
      x.cau.forEach(c => { c.kiem = (k.kiem || {})[String(c.nguon_goc.hat_giong)] || c.kiem; });
    }
  } catch (e) {
    if (luot !== dt.luot) return;
    showToast(`${m.ten}: ${e.message}`, 'error', 8000);
  }
  m.dang = false;
  if (dtLoai(m) === 'xem') m.mo = true;
  dtVeMuc(m); dtNut();
}

function dtNhanHet() {
  if (dt.taoXong || dt.dangLap) return;
  dt.muc.forEach(m => { if (dtLoai(m) === 'doi') m.nhan = true; });
  dtVeHet();
}

async function dtTao() {
  const nhan = dt.muc.filter(m => m.nhan && !m.giu), bo = dt.muc.filter(m => !m.nhan && dtLoai(m) !== 'giu');
  if (!nhan.length || dt.ngat || dt.dangLap || dt.taoXong) return;
  if (bo.length && !confirm(`Còn ${dtCau(bo)} câu chưa có câu mới được nhận (${bo.slice(0, 6).map(m => m.ten + (m.phan === 'lý thuyết' ? '' : ' phần ' + m.phan)).join(', ')}${bo.length > 6 ? '…' : ''}).\nCác câu đó sẽ giữ nguyên câu gốc trong Đề ${dt.deSo}. Tạo đề luôn?`)) return;
  const luot = dt.luot, chon = {}, giu = {};
  nhan.forEach(m => { chon[m.uid] = { bam: m.bam, hat_giong: m.c.nguon_goc.hat_giong, khuon: m.c.nguon_goc.khuon }; });
  dt.muc.filter(m => !m.nhan || m.giu).forEach(m => { giu[m.uid] = m.giu ? 'Thầy giữ câu gốc' : m.li_do || (dtKq(m) === 'lech' ? 'câu mới giải lại không khớp' : m.c ? 'Thầy chưa nhận câu mới' : 'chưa tạo câu mới (dừng giữa chừng)'); });
  dt.dangLap = true;
  dtVeHet();
  dtBao(`Đang lập Đề ${dt.deSo}…`, 'cho');
  try {
    const d = await ttGoi('/api/tuongtu/lap-de', { document: state.currentDoc, chon, giu, de_so: dt.deSo });
    loadDocumentList();
    if (luot !== dt.luot || !$('detuongtu-modal').classList.contains('show')) { showToast(`Đã lập "${d.document.title}" trong Thư viện: đổi ${d.doi} câu, giữ nguyên ${d.giu_nguyen} câu.`, 'success', 9000); if (luot === dt.luot) dt.dangLap = false; return; }
    Object.assign(dt, { taoXong: true, dangLap: false });
    dtVeHet();
    dtBao(`Đã lập "${d.document.title}" trong Thư viện: đổi ${d.doi} câu (có sẵn đáp án, lời giải), giữ nguyên ${d.giu_nguyen} câu. Đề gốc không bị sửa.`
      + (d.thieu_giai ? ` Trong các câu giữ nguyên có ${d.thieu_giai} câu chưa có lời giải, vì đề gốc cũng chưa có.` : '') + ((d.bo || []).length ? ' Bị trả về câu gốc: ' + d.bo.join('; ') : '')
      + ((d.nhac || []).length ? ' Thầy xem lại các câu có mệnh đề gần như trùng nhau: ' + d.nhac.slice(0, 4).join('; ') + (d.nhac.length > 4 ? '…' : '') + '.' : ''), (d.bo || []).length || (d.nhac || []).length ? 'loi' : '');
    const b = el('button', 'btn btn-primary nho', ic('thu-muc') + ` Mở Đề ${dt.deSo}`);
    b.onclick = async () => { await openDocument(d.id); if (state.savedDocId === d.id) dtDong(true); };
    $('dt-bao').appendChild(b);
    b.focus();
  } catch (e) {
    if (luot !== dt.luot) { showToast('Chưa lập được đề mới: ' + e.message, 'error', 9000); return; }
    dt.dangLap = false;
    dtVeHet();
    dtBao(e.message, 'loi');
  }
}

function dtDong(im) {
  const mat = !im && !dt.taoXong && !dt.dangLap && (dt.ngat || dt.muc.some(m => m.nhan));      // đang lập thì đóng được, lập xong app báo
  if (mat && !confirm(dt.ngat ? 'Đang chạy dở. Đóng thì dừng lại; khuôn đã viết xong vẫn giữ, lần sau không tốn lượt AI nữa. Đóng?' : 'Chưa bấm Tạo đề. Đóng thì các lựa chọn Nhận mất đi, khuôn vẫn giữ. Đóng?')) return;
  if (dt.ngat) dt.ngat.abort();
  closeModal('detuongtu-modal');
}

// F6: nhảy giữa câu đang chọn ở vùng soạn và ngăn phải (đi bằng Tab phải qua hết các câu phía sau)
function ctxJump() {
  const ctx = $('ctx'), a = document.activeElement;
  if (!ctx || document.querySelector('.modal-overlay.show')) return false;
  if (a && ctx.contains(a)) {
    const card = state.selQid && $('card-' + state.selQid);
    const t = card && card.querySelector('.q-text');
    if (t) { t.focus(); return true; }
    return false;
  }
  if ($('main').classList.contains('ctx-an')) ctxToggle(true);      // đang thu gọn thì mở ra trước
  const body = [...ctx.querySelectorAll('.ctx-body')].find(b => !b.hidden);
  const t = body && [...body.querySelectorAll('button, input, select')].find(e => !e.disabled && e.offsetParent);
  (t || $('ctx-tab-cau')).focus();
  return true;
}

// Thanh định dạng: mờ khi con trỏ không nằm trong một ô chữ của vùng soạn
function ctxFormatState() {
  const tb = $('editor-toolbar'), a = document.activeElement;
  if (!tb) return;
  const on = !!(a && ((a.isContentEditable && a.closest('#editor-content')) || a.closest('#editor-toolbar') || a.closest('#math-panel')));
  tb.classList.toggle('idle', !on);
}

function closeModal(id) {
  $(id).classList.remove('show');
  if (id === 'tuongtu-modal') tt.luot++;        // câu trả lời của AI về sau lúc này thì bỏ qua
  if (id === 'detuongtu-modal') dt.luot++;
  if (id === 'xuat-modal') {
    xuatLuot++;
    // Đáp án / mức độ vừa đổi trong bảng soát Azota → vẽ lại thẻ câu trong editor
    if (azotaChanged && state.currentDoc) renderEditorPanel(state.currentDoc, { preserveUnsaved: true, preserveScroll: true });
    azotaChanged = false;
  }
  // Dừng poll nền khi đóng modal chuyển đổi — nếu không, request 2s/lần
  // tiếp tục chạy ngầm cho tới khi job xong (file lớn = nhiều phút)
  if (id === 'p2w-modal' && p2wPollTimer) { clearInterval(p2wPollTimer); p2wPollTimer = null; }
  if (id === 'p2md-modal' && p2mdPollTimer) { clearInterval(p2mdPollTimer); p2mdPollTimer = null; }
}

// ── PDF → Word (Marker + Pandoc) ──────────────────────────────────
let p2wPending = [];     // File[] đang chờ gửi
let p2wJobId = null;
let p2wPollTimer = null;

async function openP2W() {
  p2wPending = [];
  p2wJobId = null;
  p2wHideLargeWarn();
  if ($('p2w-page-enable')) { $('p2w-page-enable').checked = false; p2wTogglePageRange(false); }
  if (p2wPollTimer) { clearInterval(p2wPollTimer); p2wPollTimer = null; }
  $('p2w-list').innerHTML = '';
  $('p2w-start-btn').disabled = true;
  const warn = $('p2w-ready-warn');
  warn.style.display = 'none';
  if ($('p2w-java-warn')) $('p2w-java-warn').style.display = 'none';
  if ($('p2w-no-key-note')) $('p2w-no-key-note').style.display = 'none';
  $('p2w-modal').classList.add('show');
  try {
    const [r, sr] = await Promise.all([
      fetch('/api/pdf-to-word/ready'),
      fetch('/api/settings')
    ]);
    const d = await r.json();
    const sd = await sr.json();
    const hasGeminiKey = coKhoaDocDe(sd);

    // Che do lai dung Gemini Vision (Gemini API key) cho trang phuc tap
    const noteEl = $('p2w-no-key-note');
    if (noteEl) {
      if (!hasGeminiKey) {
        noteEl.innerHTML = ic('thong-tin') + ' Chưa có khóa AI (Gemini hoặc 9Router) &mdash; trang phức tạp (nhiều công thức / hình / bảng) sẽ dùng ODL, có thể kém chính xác. Vào <b>Cài đặt</b> để thêm khóa.';
        noteEl.style.display = 'block';
      } else {
        noteEl.style.display = 'none';
      }
    }
    // Hien thi model dang dung
    const modelInfoEl = $('p2w-model-info');
    if (modelInfoEl) {
      if (hasGeminiKey) modelInfoEl.textContent = 'Trang phức tạp: AI Vision đọc, chạy song song';
      else modelInfoEl.textContent = 'Chưa có khóa AI — chỉ dùng ODL (trang phức tạp có thể kém chính xác)';
    }
    // Canh bao Java (can cho ODL)
    if (!d.java && $('p2w-java-warn')) {
      $('p2w-java-warn').style.display = 'block';
    }
    // Canh bao Pandoc
    if (!d.pandoc) {
      warn.innerHTML = ic('canh-bao') + ' Chưa có Pandoc — cần cài đặt để dùng tính năng này.';
      warn.style.display = 'block';
    }
  } catch (e) { /* bo qua */ }
}

function p2wTogglePageRange(checked) {
  const el = $('p2w-page-input');
  if (el) el.style.display = checked ? 'flex' : 'none';
  if (!checked && $('p2w-pages')) $('p2w-pages').value = '';
}

function p2wDrop(ev) {
  ev.preventDefault();
  ev.currentTarget.classList.remove('drag');
  const files = [...(ev.dataTransfer?.files || [])].filter(f => f.name.toLowerCase().endsWith('.pdf'));
  if (files.length) p2wAddFiles(files);
}

function p2wAddFiles(fileList) {
  p2wHideLargeWarn();
  const files = [...fileList].filter(f => f.name.toLowerCase().endsWith('.pdf'));
  for (const f of files) {
    if (!p2wPending.some(p => p.name === f.name && p.size === f.size)) p2wPending.push(f);
  }
  p2wRenderPending();
  $('p2w-start-btn').disabled = p2wPending.length === 0;
}

function p2wRenderPending() {
  const list = $('p2w-list');
  list.innerHTML = '';
  p2wPending.forEach((f, i) => {
    const row = el('div', 'p2w-row');
    row.innerHTML =
      `<span class="p2w-name">${ic('tep')} ${f.name}</span>` +
      `<span class="p2w-status">${(f.size / 1024 / 1024).toFixed(1)} MB</span>` +
      `<button class="p2w-x" title="Bỏ" aria-label="Bỏ" onclick="p2wRemove(${i})">${ic('dong')}</button>`;
    list.appendChild(row);
  });
}

function p2wRemove(i) {
  p2wPending.splice(i, 1);
  p2wRenderPending();
  $('p2w-start-btn').disabled = p2wPending.length === 0;
}

async function p2wStart() {
  if (!p2wPending.length) return;
  const fd = new FormData();
  p2wPending.forEach(f => fd.append('files', f));
  fd.append('ocr_mode', 'auto');
  if (p2wAllowLarge) fd.append('allow_large', '1');
  p2wAllowLarge = false;
  const methodEl = document.querySelector('[name=p2wMethod]:checked');
  fd.append('method', methodEl ? methodEl.value : 'auto');
  // Page range
  const pageEnable = $('p2w-page-enable');
  if (pageEnable && pageEnable.checked) {
    const pages = ($('p2w-pages') || {}).value || '';
    if (pages.trim()) fd.append('page_range', pages.trim());
  }
  $('p2w-start-btn').disabled = true;
  $('p2w-start-btn').innerHTML = ic('dong-ho') + ' Đang gửi...';
  try {
    const r = await fetch('/api/pdf-to-word', { method: 'POST', body: fd });
    let d = null;
    try { d = await r.json(); } catch (_) { d = null; }
    if (!r.ok || !d) {
      const msg = (d && d.error) || (r.status === 413
        ? 'File quá lớn — hãy tách PDF thành phần nhỏ hơn rồi thử lại.'
        : 'Lỗi server (' + r.status + ')');
      showToast(msg, 'error'); p2wResetBtn(); return;
    }
    if (d.needs_confirm) {           // tài liệu scan lớn → hỏi trước khi xếp hàng
      p2wShowLargeWarn(d.warnings || []);
      p2wResetBtn();
      return;
    }
    p2wJobId = d.job_id;
    showToast('Đã xếp hàng ' + d.files.length + ' file. Đang xử lý...', 'info');
    p2wRenderStatus(d.files.map(f => ({ ...f, message: 'Đang chờ…' })));
    p2wPollTimer = setInterval(() => p2wPoll(), 2000);
    p2wPoll();
  } catch (e) {
    showToast('Lỗi kết nối: ' + e.message, 'error');
    p2wResetBtn();
  }
}

// ── Tài liệu scan lớn: cảnh báo + gợi ý chia dải ─────────────────
let p2wAllowLarge = false;
let p2wLargeFiles = [];     // giữ file để chuyển tiếp các dải sau (p2wPending bị xoá khi xong)

function p2wHideLargeWarn() {
  const box = $('p2w-large-warn');
  if (box) { box.hidden = true; box.innerHTML = ''; }
  p2wLargeFiles = [];
}

function p2wShowLargeWarn(warns) {
  const box = $('p2w-large-warn');
  if (!box) return;
  box.innerHTML = '';
  box.appendChild(el('div', 'p2w-lw-title', ic('canh-bao') + ' Tài liệu scan lớn — sẽ mất nhiều thời gian'));
  warns.forEach(w => {
    const line = el('div', 'p2w-lw-line');
    line.textContent = `${w.name}: ${w.scan_pages}/${w.pages} trang là bản scan, AI phải đọc `
      + `từng trang — dự kiến khoảng ${w.est_min} phút.`;
    box.appendChild(line);
  });
  const single = warns.length === 1 && p2wPending.length === 1;
  const hint = el('div', 'p2w-lw-line');
  if (single) {
    p2wLargeFiles = p2wPending.slice();
    hint.textContent = 'Khuyên dùng: chuyển theo dải 50 trang — mỗi dải ra một file Word, '
      + 'lỗi giữa chừng không mất cả quyển. Bấm một dải để điền vào ô "Chọn trang":';
    box.appendChild(hint);
    const chips = el('div', 'p2w-lw-chips');
    (warns[0].ranges || []).forEach(rg => {
      const b = el('button', 'p2w-lw-chip');
      b.type = 'button';
      b.textContent = rg;
      b.onclick = () => p2wPickRange(rg, b);
      chips.appendChild(b);
    });
    box.appendChild(chips);
  } else {
    hint.textContent = 'Khuyên dùng: chuyển riêng từng file lớn và chia theo dải 50 trang '
      + '(ô "Chọn trang").';
    box.appendChild(hint);
  }
  const acts = el('div', 'p2w-lw-acts');
  const go = el('button', 'btn btn-secondary');
  go.type = 'button';
  go.textContent = 'Vẫn chuyển cả file';
  go.onclick = () => { p2wAllowLarge = true; p2wHideLargeWarn(); p2wStart(); };
  acts.appendChild(go);
  box.appendChild(acts);
  box.hidden = false;
}

function p2wPickRange(rg, chip) {
  const cb = $('p2w-page-enable');
  if (cb && !cb.checked) { cb.checked = true; p2wTogglePageRange(true); }
  if ($('p2w-pages')) $('p2w-pages').value = rg;
  // Dải trước đã chuyển xong thì p2wPending đã bị xoá → nạp lại đúng file đó
  if (!p2wPending.length && p2wLargeFiles.length) p2wPending = p2wLargeFiles.slice();
  document.querySelectorAll('.p2w-lw-chip.picked').forEach(c => c.classList.remove('picked'));
  if (chip) chip.classList.add('picked', 'used');
  $('p2w-start-btn').disabled = false;
  $('p2w-start-btn').innerHTML = ic('chay') + ' Bắt đầu chuyển';
  showToast('Đã điền dải ' + rg + ' — bấm "Bắt đầu chuyển". Xong dải này thì bấm dải tiếp theo.',
            'info', 6000);
}

function p2wResetBtn() {
  $('p2w-start-btn').disabled = p2wPending.length === 0;
  $('p2w-start-btn').innerHTML = ic('chay') + ' Bắt đầu chuyển';
}

async function p2wPoll() {
  if (!p2wJobId) return;
  try {
    const r = await fetch('/api/pdf-to-word/status/' + p2wJobId);
    const d = await r.json();
    if (!r.ok) return;
    p2wRenderStatus(d.files);
    if (d.all_done) {
      clearInterval(p2wPollTimer); p2wPollTimer = null;
      const ok = d.files.filter(f => f.status === 'done').length;
      const err = d.files.filter(f => f.status === 'error').length;
      showToast(`Hoàn tất: ${ok} file thành công` + (err ? `, ${err} lỗi` : ''),
                err ? 'info' : 'success', 5000);
      $('p2w-start-btn').innerHTML = ic('chay') + ' Chuyển thêm';
      $('p2w-start-btn').disabled = false;
      p2wPending = [];
    }
  } catch (e) { /* tiếp tục poll */ }
}

/** Lần chuyển này có dùng tới khóa trả tiền thì nói rõ ngay dưới tên file. */
function p2wTinhTien(list, f) {
  if (!f.tinh_tien) return;
  const o = el('div', 'p2w-warn');
  o.textContent = f.tinh_tien;
  o.insertAdjacentHTML('afterbegin', ic('canh-bao') + ' ');
  list.appendChild(o);
}

function p2wRenderStatus(files) {
  const list = $('p2w-list');
  list.innerHTML = '';
  files.forEach(f => {
    const row = el('div', 'p2w-row');
    let icon = ic('dong-ho'), cls = '';
    if (f.status === 'processing') { icon = ic('giai-lai'); cls = 'proc'; }
    else if (f.status === 'done')  { icon = ic('duyet'); cls = 'done'; }
    else if (f.status === 'error') { icon = ic('canh-bao'); cls = 'err'; }
    let right;
    if (f.status === 'done') {
      const nScan = (f.scan_pages || []).length;
      const ocr = nScan ? ` · đã OCR ${nScan} trang scan` : ' · nhanh';
      right = `<button class="p2w-dl" onclick="p2wDownload(${f.index},'${(f.out_name||'').replace(/'/g,'')}')">${ic('nhap')} Tải Word</button>`
            + `<span class="p2w-status">${f.seconds || ''}s${ocr}</span>`;
    } else {
      right = `<span class="p2w-status">${escHtml(boEmoji(f.message))}</span>`;
    }
    row.innerHTML = `<span class="p2w-name ${cls}">${icon} ${f.name}</span>${right}`;
    list.appendChild(row);
    p2wTinhTien(list, f);
    // Trang không đọc được: nói rõ trang nào, Word đã chèn ảnh trang gốc ở đó
    const fp = f.failed_pages || [];
    if (f.status === 'done' && fp.length) {
      const warn = el('div', 'p2w-warn');
      warn.textContent = `${fp.length} trang không đọc được chữ (trang `
        + `${fp.slice(0, 12).join(', ')}${fp.length > 12 ? '…' : ''}) — `
        + `Word đã chèn ảnh trang gốc ở đó, nên chuyển lại riêng những trang này.`; warn.insertAdjacentHTML('afterbegin', ic('canh-bao') + ' ');
      list.appendChild(warn);
    }
    // Máy tự soát file Word vừa dựng: chỉ đích danh câu còn nghi lỗi
    const rv = f.review || [];
    if (f.status === 'done' && rv.length) {
      const warn = el('div', 'p2w-warn');
      warn.style.whiteSpace = 'pre-line';
      warn.textContent = `Máy soát thấy ${rv.length} chỗ cần Thầy xem lại:\n• `
        + rv.slice(0, 8).join('\n• ') + (rv.length > 8 ? `\n… và ${rv.length - 8} chỗ khác` : ''); warn.insertAdjacentHTML('afterbegin', ic('tim') + ' ');
      list.appendChild(warn);
    } else if (f.status === 'done' && !fp.length) {
      const ok = el('div', 'p2w-status');
      ok.innerHTML = ic('duyet') + ' Máy đã soát công thức: không thấy lỗi';
      list.appendChild(ok);
    }
  });
}

function p2wDownload(index, name) {
  const a = document.createElement('a');
  a.href = `/api/pdf-to-word/result/${p2wJobId}/${index}`;
  a.download = name || '';
  document.body.appendChild(a);
  a.click();
  a.remove();
}

// ── Tách hình theo câu (Word → Word chỉ gồm số câu + hình) ────────
let docxImgFile = null;

function openDocxImg() {
  docxImgFile = null;
  $('docximg-name').style.display = 'none';
  $('docximg-name').textContent = '';
  $('docximg-status').style.display = 'none';
  $('docximg-status').innerHTML = '';
  $('docximg-start-btn').disabled = true;
  $('docximg-start-btn').innerHTML = ic('chay') + ' Bắt đầu tách hình';
  const inp = $('docximg-file');
  if (inp) inp.value = '';
  $('docximg-modal').classList.add('show');
}

function docxImgDrop(ev) {
  ev.preventDefault();
  ev.currentTarget.classList.remove('drag');
  docxImgPick(ev.dataTransfer?.files || []);
}

function docxImgPick(fileList) {
  const f = [...fileList].find(x => x.name.toLowerCase().endsWith('.docx'));
  if (!f) {
    showToast('Chỉ nhận file Word .docx (file .doc cũ hãy mở Word và Lưu thành .docx)', 'error');
    return;
  }
  docxImgFile = f;
  const nameEl = $('docximg-name');
  nameEl.textContent = f.name + '  (' + (f.size / 1024 / 1024).toFixed(1) + ' MB)'; nameEl.insertAdjacentHTML('afterbegin', ic('tep') + ' ');
  nameEl.style.display = 'block';
  $('docximg-start-btn').disabled = false;
}

async function docxImgStart() {
  if (!docxImgFile) return;
  const fd = new FormData();
  fd.append('file', docxImgFile);
  fd.append('level', ($('docximg-level') || {}).value || 'manh');

  const btn = $('docximg-start-btn');
  const st = $('docximg-status');
  btn.disabled = true;
  btn.innerHTML = ic('dong-ho') + ' Đang xử lý...';
  st.style.display = 'block';
  st.innerHTML = '<span class="tt-dang">' + ic('dong-ho') + ' Đang trích hình, gán số câu và làm nét…</span>';

  try {
    const r = await fetch('/api/docx-images', { method: 'POST', body: fd });
    let d = null;
    try { d = await r.json(); } catch (_) { d = null; }
    if (!r.ok || !d) {
      const msg = (d && d.error) || (r.status === 413
        ? 'File quá lớn — hãy tách nhỏ rồi thử lại.'
        : 'Lỗi server (' + r.status + ')');
      st.innerHTML = '<span class="tt-loi">' + ic('canh-bao') + ' ' + escHtml(msg) + '</span>';
      btn.disabled = false;
      btn.innerHTML = ic('chay') + ' Bắt đầu tách hình';
      return;
    }
    const cach = d.phuong_phap === 'ai' ? 'AI gán số câu' : 'nhận diện cục bộ (AI không dùng được)';
    let html = `<div class="tt-xong">${ic('duyet')} Xong: ${d.so_cau} câu · ${d.so_hinh} hình (${cach})</div>`;
    if (d.hinh_trong_bang)
      html += `<div class="tt-canh">${ic('canh-bao')} Có ${d.hinh_trong_bang} hình nằm trong bảng — chưa lấy theo cài đặt hiện tại.</div>`;
    if (d.hinh_loi)
      html += `<div class="tt-canh">${ic('canh-bao')} ${d.hinh_loi} hình không đọc được (định dạng EMF/WMF của Word).</div>`;
    if (d.saved_to && d.saved_to.length)
      html += `<div class="goi-y">Đã lưu vào: ${escHtml(d.saved_to.join(' · '))}</div>`;
    html += `<button class="btn btn-primary" onclick="docxImgDownload('${d.filename.replace(/'/g, '')}')">${ic('nhap')} Tải file Word</button>`;
    st.innerHTML = html;
    showToast(`Đã tách ${d.so_hinh} hình của ${d.so_cau} câu`, 'success', 4000);
    btn.innerHTML = ic('chay') + ' Tách file khác';
    btn.disabled = false;
  } catch (e) {
    st.innerHTML = '<span class="tt-loi">' + ic('canh-bao') + ' Lỗi kết nối: ' + escHtml(e.message) + '</span>';
    btn.disabled = false;
    btn.innerHTML = ic('chay') + ' Bắt đầu tách hình';
  }
}

function docxImgDownload(name) {
  const a = document.createElement('a');
  a.href = '/api/docx-images/result/' + encodeURIComponent(name);
  a.download = name || '';
  document.body.appendChild(a);
  a.click();
  a.remove();
}

// ── PDF → Markdown (OCR Gemini cho NotebookLM) ────────────────────
let p2mdPending = [];
let p2mdJobId = null;
let p2mdPollTimer = null;

async function openP2MD() {
  p2mdPending = [];
  p2mdJobId = null;
  if ($('p2md-page-enable')) { $('p2md-page-enable').checked = false; p2mdTogglePageRange(false); }
  if (p2mdPollTimer) { clearInterval(p2mdPollTimer); p2mdPollTimer = null; }
  $('p2md-list').innerHTML = '';
  $('p2md-start-btn').disabled = true;
  $('p2md-start-btn').innerHTML = ic('chay') + ' Bắt đầu OCR';
  $('p2md-ready-warn').style.display = 'none';
  if ($('p2md-no-key-note')) $('p2md-no-key-note').style.display = 'none';
  if ($('p2md-bigfile-warn')) $('p2md-bigfile-warn').style.display = 'none';
  $('p2md-modal').classList.add('show');
  try {
    const sr = await fetch('/api/settings');
    const sd = await sr.json();
    const hasKey = coKhoaDocDe(sd);
    if (!hasKey && $('p2md-no-key-note')) $('p2md-no-key-note').style.display = 'block';
  } catch (e) { /* bo qua */ }
}

function p2mdTogglePageRange(checked) {
  const el2 = $('p2md-page-input');
  if (el2) el2.style.display = checked ? 'flex' : 'none';
  if (!checked && $('p2md-pages')) $('p2md-pages').value = '';
}

function p2mdDrop(ev) {
  ev.preventDefault();
  ev.currentTarget.classList.remove('drag');
  const files = [...(ev.dataTransfer?.files || [])].filter(f => f.name.toLowerCase().endsWith('.pdf'));
  if (files.length) p2mdAddFiles(files);
}

function p2mdAddFiles(fileList) {
  const files = [...fileList].filter(f => f.name.toLowerCase().endsWith('.pdf'));
  for (const f of files) {
    if (!p2mdPending.some(p => p.name === f.name && p.size === f.size)) p2mdPending.push(f);
  }
  p2mdRenderPending();
  $('p2md-start-btn').disabled = p2mdPending.length === 0;
  // Nhắc chia nhỏ nếu có file (PDF scan dày dễ chạm quota Gemini)
  if ($('p2md-bigfile-warn')) $('p2md-bigfile-warn').style.display = p2mdPending.length ? 'block' : 'none';
}

function p2mdRenderPending() {
  const list = $('p2md-list');
  list.innerHTML = '';
  p2mdPending.forEach((f, i) => {
    const row = el('div', 'p2w-row');
    row.innerHTML =
      `<span class="p2w-name">${ic('tep')} ${f.name}</span>` +
      `<span class="p2w-status">${(f.size / 1024 / 1024).toFixed(1)} MB</span>` +
      `<button class="p2w-x" title="Bỏ" aria-label="Bỏ" onclick="p2mdRemove(${i})">${ic('dong')}</button>`;
    list.appendChild(row);
  });
}

function p2mdRemove(i) {
  p2mdPending.splice(i, 1);
  p2mdRenderPending();
  $('p2md-start-btn').disabled = p2mdPending.length === 0;
  if ($('p2md-bigfile-warn')) $('p2md-bigfile-warn').style.display = p2mdPending.length ? 'block' : 'none';
}

async function p2mdStart() {
  if (!p2mdPending.length) return;
  const fd = new FormData();
  p2mdPending.forEach(f => fd.append('files', f));
  fd.append('output', 'markdown');
  fd.append('method', 'gemini');
  const pageEnable = $('p2md-page-enable');
  if (pageEnable && pageEnable.checked) {
    const pages = ($('p2md-pages') || {}).value || '';
    if (pages.trim()) fd.append('page_range', pages.trim());
  }
  $('p2md-start-btn').disabled = true;
  $('p2md-start-btn').innerHTML = ic('dong-ho') + ' Đang gửi...';
  try {
    const r = await fetch('/api/pdf-to-word', { method: 'POST', body: fd });
    let d = null;
    try { d = await r.json(); } catch (_) { d = null; }
    if (!r.ok || !d) {
      const msg = (d && d.error) || (r.status === 413
        ? 'File quá lớn — hãy tách PDF thành phần nhỏ hơn rồi thử lại.'
        : 'Lỗi server (' + r.status + ')');
      showToast(msg, 'error'); p2mdResetBtn(); return;
    }
    p2mdJobId = d.job_id;
    showToast('Đã xếp hàng ' + d.files.length + ' file. Đang OCR...', 'info');
    p2mdRenderStatus(d.files.map(f => ({ ...f, message: 'Đang chờ…' })));
    p2mdPollTimer = setInterval(() => p2mdPoll(), 2000);
    p2mdPoll();
  } catch (e) {
    showToast('Lỗi kết nối: ' + e.message, 'error');
    p2mdResetBtn();
  }
}

function p2mdResetBtn() {
  $('p2md-start-btn').disabled = p2mdPending.length === 0;
  $('p2md-start-btn').innerHTML = ic('chay') + ' Bắt đầu OCR';
}

async function p2mdPoll() {
  if (!p2mdJobId) return;
  try {
    const r = await fetch('/api/pdf-to-word/status/' + p2mdJobId);
    const d = await r.json();
    if (!r.ok) return;
    p2mdRenderStatus(d.files);
    if (d.all_done) {
      clearInterval(p2mdPollTimer); p2mdPollTimer = null;
      const ok = d.files.filter(f => f.status === 'done').length;
      const err = d.files.filter(f => f.status === 'error').length;
      showToast(`Hoàn tất: ${ok} file` + (err ? `, ${err} lỗi` : ''),
                err ? 'info' : 'success', 5000);
      $('p2md-start-btn').innerHTML = ic('chay') + ' OCR thêm';
      $('p2md-start-btn').disabled = false;
      p2mdPending = [];
    }
  } catch (e) { /* tiếp tục poll */ }
}

function p2mdRenderStatus(files) {
  const list = $('p2md-list');
  list.innerHTML = '';
  files.forEach(f => {
    const row = el('div', 'p2w-row');
    let icon = ic('dong-ho'), cls = '';
    if (f.status === 'processing') { icon = ic('giai-lai'); cls = 'proc'; }
    else if (f.status === 'done')  { icon = ic('duyet'); cls = 'done'; }
    else if (f.status === 'error') { icon = ic('canh-bao'); cls = 'err'; }
    let right;
    if (f.status === 'done') {
      right = `<button class="p2w-dl" onclick="p2mdDownload(${f.index},'${(f.out_name||'').replace(/'/g,'')}')">${ic('nhap')} Tải Markdown</button>`
            + `<span class="p2w-status">${f.seconds || ''}s</span>`;
    } else {
      right = `<span class="p2w-status">${escHtml(boEmoji(f.message))}</span>`;
    }
    row.innerHTML = `<span class="p2w-name ${cls}">${icon} ${f.name}</span>${right}`;
    list.appendChild(row);
    p2wTinhTien(list, f);
  });
}

function p2mdDownload(index, name) {
  const a = document.createElement('a');
  a.href = `/api/pdf-to-word/result/${p2mdJobId}/${index}`;
  a.download = name || '';
  document.body.appendChild(a);
  a.click();
  a.remove();
}

// Phím tắt Ctrl+S để lưu
document.addEventListener('keydown', (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === 's') {
    e.preventDefault();
    saveDocument();
  }
});

// Đóng modal khi click overlay
document.addEventListener('click', (e) => {
  if (e.target.classList.contains('modal-overlay')) {
    if (e.target.id === 'detuongtu-modal') dtDong();
    else if (['xuat-modal', 'tuongtu-modal'].includes(e.target.id)) closeModal(e.target.id);
    else e.target.classList.remove('show');
  }
  if (e.target.id === 'print-preview') {
    e.target.classList.remove('show');
  }
});

// Splitter resize
(function initSplitter() {
  const splitter = document.getElementById('splitter');
  const left = document.getElementById('panel-left');
  if (!splitter || !left) return;
  let dragging = false, startX = 0, startW = 0;
  splitter.addEventListener('mousedown', e => {
    dragging = true; startX = e.clientX; startW = left.offsetWidth;
    splitter.classList.add('dragging');
    document.body.style.cursor = 'col-resize';
    document.body.style.userSelect = 'none';
  });
  document.addEventListener('mousemove', e => {
    if (!dragging) return;
    const dx = e.clientX - startX;
    const newW = Math.max(200, Math.min(startW + dx, window.innerWidth * 0.65));
    left.style.width = newW + 'px';
  });
  document.addEventListener('mouseup', () => {
    if (!dragging) return;
    dragging = false;
    splitter.classList.remove('dragging');
    document.body.style.cursor = '';
    document.body.style.userSelect = '';
  });
})();
