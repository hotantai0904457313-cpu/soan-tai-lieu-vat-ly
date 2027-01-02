// ── Clip giải bài: tick câu, AI viết kịch bản, Thầy sửa lời và duyệt, máy dựng video (core/clip_api.py, core/kho_clip.py) ──
// Nạp sau app.js, dùng lại $, el, ic, escHtml, showToast, closeModal, ttGoi, tpUSD, zoomImage, ctxFind của tệp đó.
// Sự thật nằm trong kho clip ở máy chủ; ở đây chỉ nhớ câu nào được tick (q.clip) và bản chụp lần hỏi gần nhất.
// Mọi lần lưu xếp vào MỘT hàng (cl.hang); clip đang mở (cl.ma, cl.ct) chỉ đổi khi hàng đã trống, nên câu sửa không rơi nhầm sang clip khác.
const cl = { bai: null, gia: .11, loi: '', tt: {}, doc: null, luot: 0, hen: 0, buoc: 1, xem: null, viec: null, nhip: 0, hoi: false, kho: null, caKho: false, ma: '', ct: null, tho: false,
  hang: Promise.resolve(), cho: 0, khoa: false, henHinh: 0, chon: {}, tra: null, nhan: null, lo: { ma: [] }, henLo: 0, hoiKho: 0, nhanKho: 0, tich: {},
  yt: null, ytTich: {}, ytBan: false, ytHoi: 0, tat: false, choTat: 0, hangTat: null, giuTat: 0, khoaLo: false, dangCat: false, cat: null, viKhongTat: '' };
const CL_NGAN = { chua_viet: 'chưa viết', dang_viet: 'đang viết', viet_hong: 'viết chưa được', cho_duyet: 'chờ duyệt', da_sua: 'cần duyệt lại', da_duyet: 'đã duyệt', dang_dung: 'đang dựng', dung_hong: 'dựng chưa được', da_dung: 'có video', da_bo: 'đã bỏ' };
const CL_MAU = { chua_viet: '', dang_viet: 'tim', viet_hong: 'do', cho_duyet: 'vang', da_sua: 'vang', da_duyet: 'luc', dang_dung: 'tim', dung_hong: 'do', da_dung: 'luc', da_bo: '' };
const CL_DUYET = ['da_duyet', 'dang_dung', 'dung_hong', 'da_dung'];        // Thầy đã duyệt: từ đây chỉ còn việc của máy

const clNhan = (mau, chu, icon) => `<span class="clip-nhan ${mau}">${icon ? ic(icon) + ' ' : ''}${escHtml(chu)}</span>`;
const clTick = q => !!(q.clip && q.clip.chon);
const clCacCau = () => (state.currentDoc ? tlAllQuestions() : []).filter(clTick);
const clDangMo = () => $('clip-modal').classList.contains('show');
const clCho = t => ['cho_duyet', 'da_sua'].includes(t.buoc);
const clTien = x => tpUSD(x).replace('chừng ', '');
const clPhut = g => { g = Math.round(g); return (g >= 60 ? Math.floor(g / 60) + ' phút' + (g % 60 ? ' ' : '') : '') + (g % 60 || g < 60 ? g % 60 + ' giây' : ''); };

// ── Ô tick trên thẻ câu, nút đếm, ngăn phải ───────────────────────
function clipTick(q) {
  const lb = el('label', 'clip-tick');
  lb.id = 'clip-tick-' + q.id;
  lb.innerHTML = '<input type="checkbox"><span></span>';
  lb.firstChild.checked = clTick(q);
  lb.firstChild.addEventListener('change', e => clDat(q, e.target.checked));
  clVeTick(lb, q);
  clHen();
  return lb;
}

function clVeTick(lb, q) {
  const x = clTick(q) && cl.tt[q.id], t = x && x.tt, can = x && clCanChon(x) && (x.da_sua || x.gan[0]);
  lb.className = 'clip-tick' + (clTick(q) ? ' on' : '') + (t ? ' ' + (CL_MAU[t.buoc] || '') : x && x.loi ? ' do' : can ? ' vang' : '');
  lb.lastChild.textContent = t ? `${x.ma} · ${CL_NGAN[t.buoc]}` : can ? `${can.ma} · ${x.da_sua ? 'đề đã sửa' : 'gần giống'}` : 'Làm clip';
  lb.title = t ? `${t.ten}. ${t.chu}${t.loi ? ': ' + t.loi : ''}` : x && x.loi ? 'Chưa làm clip được: ' + x.loi
    : can ? 'Thầy mở Clip giải bài để chọn: dùng clip đã có hay làm clip mới' : 'Tick câu cần làm clip giải bài, rồi bấm nút Clip giải bài ở trên';
}

function clDat(q, on) {
  q.clip = { ...(q.clip || {}), chon: on };
  markUnsaved();
  const lb = $('clip-tick-' + q.id);
  if (lb) { lb.firstChild.checked = on; clVeTick(lb, q); }
  clDem();
  if (state.selQid === q.id) ctxRender();
  clHen();
}

function clDem() {
  const n = clCacCau().length, s = $('clip-so');
  s.textContent = n;
  s.hidden = !n;
}

// Đề, đáp án vừa đổi (app.js gọi trong markUnsaved): nhãn trên thẻ câu tính lại sau khi Thầy ngừng gõ
function clipDocDoi() { if (clCacCau().length) clHen(1200); }

// Vẽ lại đề hay tick nhiều câu liền nhau thì chỉ hỏi máy chủ một lần
function clHen(ms = 350) {
  clearTimeout(cl.hen);
  cl.hen = setTimeout(clLamMoi, ms);
}

async function clLamMoi() {
  clDem();
  if (cl.doc !== state.currentDoc) Object.assign(cl, { doc: state.currentDoc, tt: {}, xem: null, chon: {} });
  const luot = ++cl.luot, co = clCacCau().length;
  if (!co && !clDangMo()) { cl.xem = []; return; }
  let d;
  try {
    if (!cl.bai) cl.bai = (await clLay('/api/clip/chung')).bai;
    d = co ? await ttGoi('/api/clip/xem', { document: state.currentDoc }) : { cau: [], gia: cl.gia, loi: cl.loi, viec: await clLay('/api/clip/viec') };
  } catch (e) { if (luot === cl.luot) { clBao(e.message, true); clNut1(); } return; }
  if (luot !== cl.luot) return;
  Object.assign(cl, { xem: d.cau, gia: d.gia, viec: d.viec, loi: d.loi });
  cl.tt = Object.fromEntries(d.cau.map(x => [x.id, x]));
  d.cau.forEach(x => {
    const f = ctxFind(x.id), lb = $('clip-tick-' + x.id);
    if (f && x.ma && f.q.clip.ma !== x.ma) Object.assign(f.q.clip, { ma: x.ma, bai: x.bai, bam: x.bam });
    if (f && lb) clVeTick(lb, f.q);
  });
  const o = $('clip-ngan'), f = o && state.selQid && ctxFind(state.selQid);
  if (f) o.innerHTML = clNganHtml(f.q);
  if (d.viec.chay) clTheoDoi();
  if (!cl.henLo && d.cau.some(x => x.tt && x.tt.buoc === 'dang_dung')) clNhipLo();       // mở lại trang giữa lúc máy đang dựng
  if (clDangMo()) clVe();
}

// Mục "Clip giải bài" trong ngăn phải của câu đang chọn
function clipNgan(body, q) {
  if (!clTick(q)) return;
  body.appendChild(el('div', 'ctx-sec', 'Clip giải bài'));
  const o = el('div', 'ctx-status', clNganHtml(q));
  o.id = 'clip-ngan';
  body.appendChild(o);
}

function clNganHtml(q) {
  const x = cl.tt[q.id], t = x && x.tt, r = (k, v, c) => `<div class="ctx-row"><span>${k}</span><b class="${c || ''}">${v}</b></div>`;
  if (!x) return r('Tình trạng', 'đang xem…', 'muted');
  if (x.loi && !x.ma) return r('Chưa làm được', escHtml(x.loi));
  const can = clCanChon(x) && (x.da_sua || x.gan[0]);
  return r('Mã clip', escHtml(x.ma || x.ma_moi || 'chưa cấp'), x.ma ? '' : 'muted') + r('Bài trong sách', escHtml(clTenBai(x.bai) || 'chưa rõ, Thầy chọn')) +
    r('Tình trạng', escHtml(t ? t.chu : can ? (x.da_sua ? 'đề đã sửa sau khi làm ' : 'gần giống ') + can.ma : 'chưa viết kịch bản'), t && CL_DUYET.includes(t.buoc) && t.buoc !== 'dung_hong' ? 'ok' : '');
}

// ── Hộp thoại ─────────────────────────────────────────────────────
async function clipMo(buoc, ma) {
  await cl.hang;                                       // lần mở trước còn câu đang lưu
  cl.caKho = buoc === 2 || !clCacCau().length;        // mở từ Công cụ → Kho clip: cả kho, dù đề đang mở có câu tick
  if (cl.caKho && buoc === 1) {
    showToast(state.currentDoc ? 'Thầy tick "Làm clip" ở các câu cần làm trước đã.' : 'Thầy mở hoặc nhập một đề trước đã.', 'warning');
    return;
  }
  cl.tra = document.activeElement;
  $('clip-modal').classList.add('show');
  clBao('');
  if (typeof qrMo === 'function') qrMo();
  Object.assign(cl, { buoc: buoc || (cl.caKho ? 2 : 1), ma: ma || '', ct: null, tho: false, kho: null, tat: cl.tat && (!!cl.lo.chay || Date.now() < cl.giuTat), giuTat: 0 });       // ô Tắt máy: mở hộp là không tick, trừ khi vừa đi lưu tài liệu rồi quay lại
  clVe();
  clVeClip();
  $('clip-b' + cl.buoc).focus();
  clearTimeout(cl.hen);
  await clLamMoi();
  if (cl.buoc === 2) await clKho(); else if (cl.buoc === 5) qrVao(); else clDung();
}

function clipDong() {
  if (!clRoi('Đóng')) return;
  if ($('clip-modal').contains(document.activeElement)) document.activeElement.blur();      // câu đang gõ dở thì lưu trước
  closeModal('clip-modal');
}

// Phần Thầy đã sửa mà chưa nằm trong tệp: khung sửa cả kịch bản, hay câu tô đỏ (máy chủ không nhận)
function clDoDang() {
  const o = cl.ct && cl.tho && $('clip-tho-vb');
  return o && !o.readOnly && o.value !== cl.ct.kich_ban ? 'Phần sửa kịch bản' : $('clip-ct').querySelector('.clip-loi.loi') ? 'Câu tô đỏ' : '';
}
function clRoi(viec) {
  const x = clDoDang();
  return !x || confirm(`${x} chưa lưu. ${viec} thì mất phần vừa sửa. ${viec}?`);
}

// Hộp đang mở thì trang phía sau không nhận bàn phím, chuột; đóng bằng cách nào cũng trả lại
new MutationObserver(() => {
  const mo = clDangMo();
  ['toolbar', 'main', 'math-panel'].forEach(id => { $(id).inert = mo; });
  if (!mo && cl.tra) { cl.tra.focus(); cl.tra = null; }
}).observe($('clip-modal'), { attributes: true, attributeFilter: ['class'] });
$('clip-modal').addEventListener('mousedown', e => { cl.nhan = e.target; });
$('clip-modal').addEventListener('click', e => {
  if (e.target !== e.currentTarget) return;
  e.stopPropagation();
  if (cl.nhan === e.currentTarget) clipDong();         // bôi chữ trong hộp rồi thả chuột ra ngoài thì không đóng
});
$('clip-modal').addEventListener('keydown', e => { if (e.key === 'Escape') clipDong(); });
window.addEventListener('beforeunload', e => { if (cl.cho || clDangMo() && clDoDang()) { e.preventDefault(); e.returnValue = ''; } });

async function clLay(url) {
  const r = await fetch(url).catch(() => { throw new Error('Không gọi được máy chủ của app'); });
  const d = await r.json().catch(() => ({ error: 'Máy chủ trả lời không hợp lệ' }));
  if (d.error) throw new Error(d.error);
  return d;
}

function clBao(chu, loi) {
  const o = $('clip-bao');
  o.textContent = chu || '';
  o.classList.toggle('loi', !!loi);
  if (loi && cl.cho && !clDangMo()) showToast('Clip giải bài: ' + chu, 'error', 8000);        // hộp đã đóng mà câu vừa sửa lưu không được
}

function clBuoc(n) {
  if (cl.buoc === n || cl.buoc === 2 && !clRoi('Sang bước ' + n)) return;
  if (cl.tho) { cl.tho = false; clVeClip(true); }
  cl.buoc = n;
  clBao('');
  clVe();
  if (n === 2) clKho();
  else if (n === 5) qrVao();
  else if (n > 2) clDung();
  else clHen(0);
}

function clTenBai(ma) {
  for (const l of cl.bai || []) {
    const b = l.bai.find(x => x.ma === ma);
    if (b) return b.so ? `Bài ${b.so}. ${b.ten}` : `${b.ten} (lớp ${l.lop})`;
  }
  return ma ? 'Bài ' + (+ma.slice(5)) : '';
}

function clVe() {
  ['clip-viet', 'clip-duyet', 'clip-dung', 'clip-yt', 'clip-qr'].filter($).forEach((id, i) => {            // app chưa khởi động lại sau khi cập nhật thì trang cũ chưa có bước mới: các bước kia vẫn phải chạy
    const on = cl.buoc === i + 1, b = $('clip-b' + (i + 1));
    b.classList.toggle('on', on);
    b.setAttribute('aria-pressed', on);
    $(id).hidden = $('clip-chan-' + (i + 1)).hidden = !on;
  });
  if (cl.buoc === 1) clVeBang(); else if (cl.buoc === 2) clVeDuyet(); else if (cl.buoc === 3) clVeDung(); else if (cl.buoc === 4) clVeYt(); else qrVe();
}

// ── Bước 1: viết kịch bản ─────────────────────────────────────────
// Câu cần quyết: gần giống một clip đã có, hoặc đề đã sửa sau khi làm clip. cl.chon[id] = mã clip dùng lại | 'moi'
function clCanChon(x) { return !x.loi && !x.ma && !!(x.da_sua || x.gan.length); }
function clSeViet(x) {
  if (x.loi) return false;
  if (x.ma) return ['chua_viet', 'viet_hong'].includes(x.tt.buoc);
  return !!x.bai && (!clCanChon(x) || cl.chon[x.id] === 'moi');
}
function clSeGan(x) { return clCanChon(x) && cl.chon[x.id] && cl.chon[x.id] !== 'moi'; }

function clKiem(x) {
  if (x.loi && !x.ma) return clNhan('do', 'chưa làm được', 'canh-bao') + `<small>${escHtml(x.loi)}</small>`;
  let s = '';
  if (x.ma) {
    const b = x.tt.buoc;
    s = b === 'viet_hong' ? clNhan('do', 'viết chưa được', 'canh-bao') + `<small>${escHtml(x.tt.loi)}. Bấm Viết để làm lại.</small>`
      : b === 'chua_viet' ? clNhan('vang', x.tt.chu, 'canh-bao')
      : b === 'dang_viet' ? clNhan('tim', x.tt.chu, 'ai')
      : clNhan('lam', 'đã có clip: dùng lại, 0 đồng', 'chay') + `<small>${escHtml(x.tt.chu)}</small>`;
    if (x.lech_dap) s += `<small class="can">đáp án trong tài liệu (${escHtml(x.dap_an)}) khác đáp án trong kho (${escHtml(x.lech_dap)})</small><button class="btn btn-secondary nho" data-dap="${x.ma}">Lấy đáp án của tài liệu</button>`;
  } else if (clCanChon(x)) {
    const ds = x.da_sua ? [{ ma: x.da_sua.ma, ly_do: 'đề đã sửa sau khi làm clip, ' + x.da_sua.ly_do }] : x.gan;
    s = clNhan('vang', x.da_sua ? 'đề đã sửa: Thầy chọn' : 'gần giống clip đã có: Thầy chọn', 'canh-bao') +
      ds.map(g => `<label class="clip-chon"><input type="radio" name="clip-c-${x.id}" value="${g.ma}"${cl.chon[x.id] === g.ma ? ' checked' : ''}> Dùng ${g.ma} (${escHtml(g.ly_do)})</label>`).join('') +
      `<label class="clip-chon"><input type="radio" name="clip-c-${x.id}" value="moi"${cl.chon[x.id] === 'moi' ? ' checked' : ''}> Làm clip mới</label>`;
  } else s = clNhan('luc', 'đủ đáp án: ' + x.dap_an, 'duyet');
  return s + x.nhac.map(n => `<small class="can">${escHtml(n)}</small>`).join('');
}

function clHang(x) {
  const op = () => (cl.bai || []).map(l => `<optgroup label="Vật lí ${l.lop}">` + l.bai.map(b =>
    `<option value="${b.ma}"${b.ma === x.bai ? ' selected' : ''}>${b.so ? 'Bài ' + b.so + '. ' : ''}${escHtml(b.ten)}</option>`).join('') + '</optgroup>').join('');
  return `<td><b>${escHtml(x.ten)}</b><small>${escHtml(x.dang || '')}</small></td><td>${escHtml(x.de || '')}${x.hinh ? ` <span class="goi-y">(${ic('hinh')} có hình)</span>` : ''}</td>` +
    `<td>${x.loi && !x.ma ? '' : x.ma ? escHtml(clTenBai(x.bai)) : `<select aria-label="Bài trong sách của ${escHtml(x.ten)}"${x.bai ? '' : ' class="trong"'}><option value="">Thầy chọn bài…</option>${op()}</select>`}</td>` +
    `<td class="ma">${escHtml(x.ma || (clSeGan(x) ? cl.chon[x.id] : clCanChon(x) && !cl.chon[x.id] ? '' : x.ma_moi) || '–')}</td><td>${clKiem(x)}</td>`;
}

// Chỉ thay những hàng có đổi: bảng không nhảy về đầu, ô Thầy đang chọn không mất con trỏ
function clVeBang() {
  const box = $('clip-viet'), cau = cl.xem;
  if (!cau) { box.innerHTML = '<div class="goi-y">Đang xem các câu đã tick…</div>'; clNut1(); return; }
  const ma = cau.map(x => x.id).join();
  if (box.dataset.cau !== ma || !box.querySelector('tbody')) {
    box.dataset.cau = ma;
    box.innerHTML = `<div class="clip-cuon"><table class="clip-bang"><thead><tr><th>Câu trên phiếu</th><th>Đề</th><th>Bài trong sách</th><th>Mã clip</th><th>Kiểm trước khi viết</th></tr></thead><tbody>${cau.map(x => `<tr data-id="${x.id}"></tr>`).join('')}</tbody></table></div>` +
      `<div class="ghi-chu">Mã clip lấy theo <b>bài trong sách</b> và <b>số thứ tự trong kho</b>, không theo số câu trên phiếu. Phiếu năm sau có câu trùng thì app nhận ra và dùng lại clip.</div>`;
  }
  box.querySelectorAll('tbody tr').forEach((tr, i) => {
    const h = clHang(cau[i]), o = document.activeElement, giu = tr.contains(o) && (o.tagName === 'SELECT' ? 'select' : o.type === 'radio' && `input[value="${o.value}"]`);
    if (tr._html === h) return;
    tr._html = h;
    tr.innerHTML = h;
    const moi = giu && tr.querySelector(giu);
    if (moi) moi.focus({ preventScroll: true });
  });
  clNut1();
  if (cl.viec && cl.viec.chay) clBaoViec();
}
$('clip-viet').addEventListener('change', e => {
  const id = e.target.closest('tr').dataset.id, f = ctxFind(id);
  if (e.target.type === 'radio') { cl.chon[id] = e.target.value; clVeBang(); return; }
  if (!f) return;
  f.q.clip = { ...f.q.clip, bai: e.target.value };
  markUnsaved();
  clHen(0);
});
$('clip-viet').addEventListener('click', e => { const b = e.target.closest('[data-dap]'); if (b) clLayDap(b.dataset.dap, b); });

function clNut1() {
  const cau = cl.xem || [], v = cl.viec || {}, n = cau.filter(clSeViet).length, g = cau.filter(clSeGan).length, treo = cau.filter(x => clCanChon(x) && !cl.chon[x.id] || !x.loi && !x.ma && !x.bai).length;
  const b = $('clip-nut-viet');
  b.disabled = !!v.chay || !(n + g);
  b.innerHTML = ic('ai') + ' ' + (n ? `Viết ${n} kịch bản` : g ? `Dùng lại ${g} clip` : 'Viết kịch bản');
  $('clip-nut-dung').hidden = !v.chay;
  $('clip-nut-dung').disabled = !!v.dung;
  $('clip-gia').innerHTML = v.chay ? '' : cl.loi ? escHtml(cl.loi)
    : (n ? `Viết ${n} kịch bản: <b>${tpUSD(n * cl.gia)}</b> (khóa Claude), khoảng ${Math.ceil(n / 4) * 2} phút.` : !cau.length ? 'Chưa tick câu nào.' : treo ? '' : 'Không có câu nào cần viết thêm.') + (treo ? ` ${treo} câu chờ Thầy chọn.` : '');
}

async function clipViet() {
  const cau = (cl.xem || []).filter(x => clSeViet(x) || clSeGan(x)), n = cau.filter(clSeViet).length;
  if (!cau.length) return;
  $('clip-nut-viet').disabled = true;
  clBao('');
  try {
    const d = await ttGoi('/api/clip/viet', { document: state.currentDoc, cau: cau.map(x => ({ id: x.id, bai: x.bai, ...(clSeGan(x) ? { dung: cl.chon[x.id] } : {}) })) });
    Object.entries(d.gan).forEach(([id, g]) => { const f = ctxFind(id); if (f) f.q.clip = { chon: true, ...g }; });
    markUnsaved();
    if (d.bo.length) clBao(d.bo.map(x => `${x.ten}: ${x.loi}`).join(' · '), true);
    if (!n || !d.viet.length) showToast('Đã gắn clip có sẵn cho câu này.', 'success');
  } catch (e) { clBao(e.message, true); }
  await clLamMoi();
}

// Đáp án trong tài liệu đã sửa: chép vào kho, để phép đối chiếu và lần AI viết lại tính theo đáp án mới
async function clLayDap(ma, nut) {
  const x = (cl.xem || []).find(t => t.ma === ma);
  if (!x) return;
  nut.disabled = true;
  await cl.hang;
  try {
    const c = await ttGoi(`/api/clip/${ma}/dap-an`, { document: state.currentDoc, id: x.id });
    x.lech_dap = '';
    if (cl.ct && cl.ct.ma === ma && !cl.cho) cl.ct = c;
    clVeDau();
    await clLamMoi();
    clBao(`Đã chép đáp án ${x.dap_an} của tài liệu vào clip ${ma}.`);
  } catch (e) { clBao(e.message, true); nut.disabled = false; }
}

async function clipDungViet() {
  try { cl.viec = await ttGoi('/api/clip/dung-viec', {}); } catch (e) { clBao(e.message, true); return; }
  clNut1();
  if (cl.buoc === 2) clVeDuyet(); else if (cl.viec.chay) clBaoViec();
}

function clBaoViec() {
  const v = cl.viec, dang = v.cau.filter(t => t.buoc === 'dang_viet' && t.chu !== 'chờ tới lượt').map(t => `${t.ma} ${t.chu}`);
  clBao((v.dung ? 'Đang dừng: viết nốt câu dở rồi thôi. ' : `Đang viết, xong ${v.xong}/${v.cau.length} câu${v.usd ? ', đã dùng ' + clTien(v.usd) : ''}. `) + dang.join(' · '));
}

// Theo dõi việc viết: 2,5 giây hỏi một lần, kể cả khi hộp thoại đã đóng (để báo khi xong)
function clTheoDoi() {
  if (cl.nhip) return;
  cl.nhip = setInterval(async () => {
    if (cl.hoi) return;
    cl.hoi = true;
    try {
      const v = await clLay('/api/clip/viec'), doi = JSON.stringify(v) !== JSON.stringify(cl.viec), mo = clDangMo();
      cl.viec = v;
      if (v.chay && mo && cl.buoc === 1) clBaoViec();
      if (!v.chay) {
        clearInterval(cl.nhip);
        cl.nhip = 0;
        const hong = v.cau.filter(t => ['viet_hong', 'chua_viet'].includes(t.buoc) || t.lai_hong), xong = v.cau.length - hong.length;
        if (mo) clBao(hong.length ? `Viết xong ${xong} câu, ${hong.length} câu chưa được: ${hong.map(t => t.ma + (t.loi ? ' (' + t.loi + ')' : '')).join(', ')}` : `Đã viết xong ${xong} kịch bản, hết ${clTien(v.usd)}. Thầy ${cl.buoc === 1 ? 'sang bước 2 để ' : ''}duyệt.`, hong.length > 0);
        showToast(hong.length ? `Viết kịch bản: ${hong.length} câu chưa được.` : `Đã viết xong ${xong} kịch bản clip, chờ Thầy duyệt.`, hong.length ? 'warning' : 'success', 6000);
      }
      if (doi || !v.chay) {
        await clLamMoi();
        if (mo && cl.buoc === 2) await clKho(); else if (mo && cl.buoc === 3) await clDung();
      }
    } catch { /* app đang bận hay vừa khởi động lại: nhịp sau hỏi lại */ }
    cl.hoi = false;
  }, 2500);
}

// ── Bước 2: Thầy duyệt ────────────────────────────────────────────
async function clKho() {
  try { await clHoiKho(() => clLay(clKhung('/api/clip/kho'))); } catch (e) { clBao(e.message, true); return; }
  if (cl.buoc !== 2) return;
  const ds = clDsDuyet(), t = ds.find(x => x.ma === cl.ma), dau = t || ds.find(clCho) || ds[0], c = cl.ct;
  if (!dau) {
    if (clRoi('Đổi danh sách')) { Object.assign(cl, { ma: '', ct: null, tho: false }); clVeClip(); } else cl.caKho = true;
  } else if (!(t && c && c.ma === cl.ma && (c.bam || c.tt.buoc === t.buoc && c.tt.chu === t.chu))) {        // chưa mở clip nào, hoặc clip đang mở vừa được AI viết xong
    if (!(await clMoClip(dau.ma, true))) cl.caKho = true;                                                       // Thầy ở lại clip đang sửa dở: danh sách phải còn clip đó
  }
  clVeDuyet();
}

function clDsDuyet() {
  if (cl.caKho) return cl.kho || [];
  const ten = {};
  (cl.xem || []).forEach(x => { if (x.ma) ten[x.ma] = x.ten; });
  return (cl.kho || []).filter(t => ten[t.ma]).map(t => ({ ...t, cau: ten[t.ma] }));
}

function clVeDuyet() {
  const ds = clDsDuyet(), o = $('clip-ds'), n = clCacCau().length, v = cl.viec || {}, cuon = o.scrollTop, a = document.activeElement, giu = o.contains(a) && (a.dataset.ma ? `[data-ma="${a.dataset.ma}"]` : a.id && '#' + a.id);
  o.innerHTML = `<div class="seg" role="group" aria-label="Danh sách clip nào"><button class="seg-btn${cl.caKho ? '' : ' on'}" id="clip-loc-de"${n ? '' : ' disabled'}>Tài liệu này</button><button class="seg-btn${cl.caKho ? ' on' : ''}" id="clip-loc-kho">Cả kho${cl.kho ? ` (${cl.kho.length})` : ''}</button></div>` +
    (v.chay ? `<div class="clip-dang">${v.dung ? 'Đang dừng, viết nốt câu dở' : `Đang viết, xong ${v.xong}/${v.cau.length} câu <button class="btn btn-secondary nho" id="clip-dung-2">Dừng</button>`}</div>` : '') +
    (ds.map(t => `<button class="clip-the${t.ma === cl.ma ? ' on' : ''}" data-ma="${t.ma}"><b>${t.ma}</b><small>${escHtml(t.ten)}${t.cau ? ' · ' + escHtml(t.cau) : ''}</small>${clNhan(CL_MAU[t.buoc], t.chu)}</button>`).join('')
      || `<div class="goi-y">${cl.kho ? 'Chưa có clip nào. Thầy viết kịch bản ở bước 1.' : 'Đang mở kho clip…'}</div>`);
  $('clip-loc-de').onclick = () => { cl.caKho = false; clKho(); };
  $('clip-loc-kho').onclick = () => { cl.caKho = true; clKho(); };
  if (v.chay && !v.dung) $('clip-dung-2').onclick = clipDungViet;
  o.querySelectorAll('.clip-the').forEach(b => { b.onclick = () => clMoClip(b.dataset.ma); });
  o.scrollTop = cuon;
  const moi = giu && o.querySelector(giu);
  if (moi) moi.focus({ preventScroll: true });
  clNut2();
}

// Mở một clip. Clip đang mở còn phần chưa lưu thì hỏi; Thầy ở lại thì trả false, không đổi gì. im: giữ nguyên dòng báo
async function clMoClip(ma, im) {
  await cl.hang;
  if (!clRoi('Sang clip khác')) return false;
  Object.assign(cl, { ma, tho: false });
  if (!im) clBao('');
  $('clip-ct').inert = true;                                              // clip cũ còn trên màn hình trong lúc chờ: không cho sửa nhầm
  let ct;
  try { ct = await clLay('/api/clip/' + ma); } catch (e) {
    if (cl.ma === ma) { cl.ma = cl.ct ? cl.ct.ma : ma; $('clip-ct').inert = false; clVeDuyet(); if (cl.ct) clVeClip(); clBao(e.message, true); }
    return true;
  }
  if (cl.ma !== ma) return true;
  $('clip-ct').inert = false;
  cl.ct = ct;
  clVeDuyet();
  clVeClip(true);
  clDoiHinh();
  return true;
}

function clVeClip(dau) {
  const c = cl.ct, o = $('clip-ct');
  if (!c) { o.innerHTML = ''; clNut2(); return; }
  const cuon = o.scrollTop;
  if (!c.bam) {
    o.innerHTML = `<div class="clip-dau"><b>${c.ma}</b>${clNhan(CL_MAU[c.tt.buoc], c.tt.chu)}</div>${c.tt.loi ? `<div class="ghi-chu vang">${escHtml(c.tt.loi)}</div>` : ''}<div class="clip-de">${escHtml(c.de)}</div>`;
    rerenderMath(o);
    clNut2();
    return;
  }
  if (cl.tho) {
    o.innerHTML = `<div class="ghi-chu">Dòng thường là lời đọc. Dòng trong ngoặc vuông <b>[ … ]</b>, dòng <b>#</b> và <b>$$</b> là lệnh vẽ và công thức: đổi thì app chụp lại hình. Lưu xong máy soát lại ngay.</div><textarea id="clip-tho-vb" spellcheck="false" aria-label="Cả kịch bản">${escHtml(c.kich_ban)}</textarea>`;
    clNut2();
    return;
  }
  o.innerHTML = `<div class="clip-dau" id="clip-dau"></div><div class="clip-luoi">` + c.canh.map((x, i) =>
    `<section class="clip-canh"><div class="clip-hinh">${x.anh ? `<img src="${x.anh}" alt="Cảnh ${i + 1}" loading="lazy">` : `<span>${c.chup === 'dang' ? 'đang chụp hình…' : 'chưa có hình'}</span>`}</div>` +
    `<h5>Cảnh ${i + 1}. ${escHtml(x.tieu_de)}</h5>${x.cau.map(s => `<div class="clip-loi" contenteditable="plaintext-only" spellcheck="false" role="textbox" aria-label="Lời đọc cảnh ${i + 1}" data-dong="${s.dong}">${escHtml(s.chu)}</div>`).join('')}</section>`).join('') + '</div>';
  clVeDau();
  o.querySelectorAll('.clip-hinh img').forEach(im => { im.onclick = () => zoomImage(im.src); });
  o.querySelectorAll('.clip-loi').forEach(d => {
    d.dataset.cu = clChu(d);
    d.addEventListener('keydown', e => {
      if (e.key === 'Enter') { e.preventDefault(); d.blur(); }
      if (e.key === 'Escape') { e.stopPropagation(); d.textContent = d.classList.contains('loi') ? d.dataset.cu : d._vao; d.blur(); }
    });
    d.addEventListener('focus', () => { d._vao = clChu(d); });
    d.addEventListener('blur', () => clSuaCau(d));
  });
  o.scrollTop = dau ? 0 : cuon;
  clNut2();
}

// Dòng đầu: thời lượng, đáp án ba bên, điều AI và máy soát nhắc, đề gốc
function clVeDau() {
  const c = cl.ct, o = $('clip-dau');
  if (!o || !c || !c.bam) return;
  const v = c.viet, g = c.giay_uoc, x = (cl.xem || []).find(t => t.ma === c.ma && t.lech_dap), de = o.querySelector('.clip-goc'), mo = de && de.open;
  const ba = [['phiếu', v.phieu], ['kịch bản', v.kich_ban], ['AI giải lại', v.giai_lai]].filter(t => t[1]);
  const nhac = [c.soat.can_xem, v.nghi_van].filter(t => t && !/^không\.?$/i.test(t.trim()));
  o.innerHTML = `<b class="ten">${escHtml(c.tt.ten)}</b>${clNhan('', `${c.canh.length} cảnh${g ? `, khoảng ${Math.floor(g / 60)} phút ${g % 60} giây` : ''}`)}` + clNhan(CL_MAU[c.tt.buoc], c.tt.chu) +
    (!ba.length ? '' : v.khop === true ? clNhan('luc', `Đáp án ${ba.map(t => t[0]).join(', ')} đều khớp (${ba[0][1]})`)
      : clNhan(v.khop === false ? 'do' : 'vang', `Đáp án ${v.khop === false ? 'lệch' : v.khop ? 'chỉ gần bằng nhau, Thầy xem' : 'chưa đối chiếu được'}: ${ba.map(t => t.join(' ')).join(' · ')}`)) +
    (x ? `<div class="ghi-chu vang">Tài liệu đang ghi đáp án ${escHtml(x.dap_an)}, kho ghi ${escHtml(x.lech_dap)}. <button class="btn btn-secondary nho" id="clip-lay-dap">Lấy đáp án của tài liệu</button></div>` : '') +
    (nhac.length ? `<div class="ghi-chu vang"><b>AI nhắc Thầy xem:</b> ${nhac.map(escHtml).join('<br>')}</div>` : '') +
    (c.soat.loi.length ? `<div class="ghi-chu vang"><b>Máy soát thấy ${c.soat.loi.length} chỗ${v.sua_hong ? ` (AI chưa sửa nốt được: ${escHtml(v.sua_hong)})` : ''}:</b><ul>${c.soat.loi.map(t => `<li>${escHtml(t)}</li>`).join('')}</ul></div>` : '') +
    (c.tt.loi && c.tt.loi !== c.chup ? `<div class="ghi-chu vang">${escHtml(c.tt.loi)}</div>` : '') +
    (c.chup === 'dang' ? `<div class="ghi-chu">Đang chụp hình từng cảnh${c.co_hinh ? ', hình đang hiện là của bản trước khi sửa' : ''}…</div>`
      : c.hinh_cu ? `<div class="ghi-chu vang">${c.chup ? escHtml(c.chup) : c.co_hinh ? 'Hình từng cảnh là của bản trước khi sửa.' : 'Chưa có hình từng cảnh.'} <button class="btn btn-secondary nho" id="clip-chup-lai">Chụp lại hình</button></div>` : '') +
    `<details class="clip-goc"${mo ? ' open' : ''}><summary>Đề trong phiếu${c.nguon ? ' (' + escHtml(c.nguon) + ')' : ''}</summary><div class="clip-de">${escHtml(c.de)}</div>${c.hinh ? `<img src="${c.hinh}" alt="Hình của đề">` : ''}</details>`;
  rerenderMath(o.querySelector('.clip-de'));
  if ($('clip-lay-dap')) $('clip-lay-dap').onclick = e => clLayDap(c.ma, e.target);
  if ($('clip-chup-lai')) $('clip-chup-lai').onclick = () => clXep(async () => {
    try { cl.ct = await ttGoi(`/api/clip/${c.ma}/chup`, {}); clVeDau(); clDoiHinh(); } catch (e) { clBao(e.message, true); }
  });
}

function clNut2() {
  const c = cl.ct && cl.ct.ma === cl.ma ? cl.ct : null, co = !!(c && c.bam), xong = co && CL_DUYET.includes(c.tt.buoc), bo = co && c.tt.buoc === 'da_bo';
  $('clip-goi-y').textContent = !co ? '' : cl.tho ? '' : 'Bấm vào câu đọc để sửa, xoá trắng là bỏ câu đó. Sửa xong thì máy soát lại.';
  $('clip-tho').hidden = !co || cl.tho;
  $('clip-tho-huy').hidden = $('clip-tho-luu').hidden = $('clip-viet-lai').hidden = !(co && cl.tho);
  $('clip-ban-truoc').hidden = !(co && cl.tho && c.co_ban_truoc);
  $('clip-bo').hidden = !co || cl.tho;
  $('clip-bo').disabled = cl.khoa;
  $('clip-bo').textContent = bo ? 'Lấy lại câu này' : 'Bỏ câu này';
  const d = $('clip-duyet-nut');
  d.hidden = !co || cl.tho || bo;
  d.disabled = cl.khoa || co && c.soat.hong;
  d.title = co && c.soat.hong ? 'Kịch bản sai cú pháp, app chưa đọc được: Thầy sửa trước đã' : '';
  d.className = 'btn ' + (xong ? 'btn-secondary' : 'btn-primary');
  d.innerHTML = xong ? 'Bỏ duyệt' : ic('duyet') + ' Duyệt câu này';
}

// Xếp một việc lưu vào hàng: câu sau dùng đúng bản vừa lưu của câu trước. viec tự bắt lỗi
function clXep(viec) {
  cl.cho++;
  cl.hang = cl.hang.then(viec).finally(() => { cl.cho--; });
  return cl.hang;
}

function clChu(d) { return d.textContent.replace(/\s+/g, ' ').trim(); }

// Rời ô một câu đọc: đổi thì xếp hàng lưu. d.dataset.cu là câu đang nằm trong tệp
function clSuaCau(d) {
  let chu = clChu(d);
  if (!chu && !confirm('Bỏ hẳn câu đọc này?')) d.textContent = chu = d._vao || d.dataset.cu;
  if (chu === d.dataset.cu && !cl.cho) { d.textContent = chu; d.classList.remove('loi'); return; }           // còn lần lưu dở thì tệp sắp khác: xếp hàng rồi so lại
  d.classList.add('luu');
  clXep(async () => {
    const moi = clChu(d), ma = cl.ct.ma;
    if (moi === d.dataset.cu) d.classList.remove('loi');
    else if (document.activeElement !== d) {                              // Thầy quay lại gõ tiếp ô này: lúc rời ô sẽ lưu
      clBao('Đang lưu, máy soát lại…');
      try {
        const x = await ttGoi(`/api/clip/${ma}/sua`, { bam: cl.ct.bam, dong: +d.dataset.dong, cu: d.dataset.cu, chu: moi });
        cl.ct = x;
        d.dataset.cu = moi;
        d.classList.remove('loi');
        if (!moi) clBoDong(d, x);
        clVeDau();
        clBao(x.soat.loi.length ? `Đã lưu. Máy soát thấy ${x.soat.loi.length} chỗ, xem ở trên.` : 'Đã lưu, máy soát không thấy gì.');
        clCapNhat(x.tt);
      } catch (e) {                                                        // giữ chữ Thầy vừa gõ, tô đỏ, để Thầy sửa tiếp chứ không mất
        if (moi) d.classList.add('loi'); else d.textContent = d.dataset.cu;
        clBao(`${e.message}. Câu đó chưa lưu${moi ? ', đang tô đỏ' : ''}.`, true);
      }
    }
    d.classList.remove('luu');
  });
}

// Bỏ một câu đọc: gỡ khỏi trang và đánh lại số dòng tại chỗ, không vẽ lại (Thầy có thể đang gõ câu khác)
function clBoDong(d, x) {
  const so = x.canh.flatMap(c => c.cau.map(s => s.dong));
  d.remove();
  $('clip-ct').querySelectorAll('.clip-loi').forEach((o, i) => { o.dataset.dong = so[i]; });
}

// Đổi tình trạng của một clip ở danh sách bên trái, ô tick và nút, không vẽ lại các câu đang gõ
function clCapNhat(t) {
  cl.kho = (cl.kho || []).map(x => (x.ma === t.ma ? { ...x, ...t } : x));
  clVeDuyet();
  Object.values(cl.tt).filter(x => x.ma === t.ma).forEach(x => {
    x.tt = t;
    const f = ctxFind(x.id), lb = $('clip-tick-' + x.id);
    if (f && lb) clVeTick(lb, f.q);
  });
}

// Hình đang được chụp lại ở máy chủ: đợi xong rồi thay. Còn câu đang gõ, đang lưu thì chưa vẽ lại
function clDoiHinh() {
  const ma = cl.ma;
  clearTimeout(cl.henHinh);
  if (!cl.ct || cl.ct.chup !== 'dang') return;
  cl.henHinh = setTimeout(async () => {
    if (cl.ma !== ma || cl.tho || !clDangMo()) return;
    const x = await clLay('/api/clip/' + ma).catch(() => null), o = document.activeElement;
    if (cl.ma !== ma || cl.tho) return;
    if (!x || x.chup === 'dang' || cl.cho || x.bam !== cl.ct.bam || o && o.classList.contains('clip-loi') || clDoDang()) { clDoiHinh(); return; }
    cl.ct = x;
    clVeClip();
    clBao(x.chup || x.tt.loi || 'Đã chụp xong hình từng cảnh.', !!(x.chup || x.tt.loi));
  }, 3000);
}

async function clipTho(mo) {
  await cl.hang;
  if (mo ? !clRoi('Mở khung sửa cả kịch bản') : $('clip-tho-vb').value !== cl.ct.kich_ban && !confirm('Bỏ phần vừa sửa trong khung này?')) return;
  cl.tho = mo;
  clBao('');
  clVeClip(true);
  if (mo) $('clip-tho-vb').focus(); else clDoiHinh();
}

// Các nút đổi cả kịch bản: khoá trong lúc chạy, xong thì vẽ lại từ bản máy chủ trả về
function clDoiKichBan(goi, noi) {
  const o = $('clip-tho-vb'), khoa = b => {
    ['clip-tho-luu', 'clip-tho-huy', 'clip-viet-lai', 'clip-ban-truoc'].forEach(n => { $(n).disabled = b; });
    if (o) o.readOnly = b;
  };
  khoa(true);
  return clXep(async () => {
    try {
      const x = await goi();
      Object.assign(cl, { ct: x, tho: !!(x.bam && x.soat.hong) });
      clVeClip(true);
      noi(x);
      clCapNhat(x.tt);
      clDoiHinh();
    } catch (e) { clBao(e.message, true); }
    khoa(false);
  });
}

function clipLuuTho() {
  const { ma, bam } = cl.ct, kich_ban = $('clip-tho-vb').value;
  clBao('Đang lưu, máy soát lại…');
  return clDoiKichBan(() => ttGoi(`/api/clip/${ma}/sua`, { bam, kich_ban }),
    x => clBao(x.soat.hong ? 'Đã lưu nhưng app chưa đọc được: ' + x.soat.loi[0] : x.soat.loi.length ? `Đã lưu. Máy soát thấy ${x.soat.loi.length} chỗ.` : 'Đã lưu, máy soát không thấy gì.', x.soat.hong));
}

function clipBanTruoc() {
  const { ma, bam } = cl.ct;
  if (!clRoi('Lấy lại bản trước') || !confirm(`Quay về bản trước của ${ma}? Bản đang dùng được cất lại, bấm lần nữa là đổi về.`)) return;
  clDoiKichBan(() => ttGoi(`/api/clip/${ma}/sua`, { bam, truoc: true }), () => clBao('Đã lấy lại bản trước, bản vừa dùng được cất lại.'));
}

async function clipVietLai() {
  const { ma } = cl.ct;
  if (!clRoi('Viết lại') || !confirm(`AI viết lại từ đầu ${ma}, tốn ${tpUSD(cl.gia)}. Bản hiện tại giữ nguyên tới khi bản mới viết xong, rồi được cất lại. Viết lại?`)) return;
  await clDoiKichBan(() => ttGoi(`/api/clip/${ma}/viet-lai`, {}), () => clBao('AI đang viết lại, bản cũ còn nguyên tới khi bản mới xong.'));
  await clLamMoi();
}

async function clipDuyet(bo) {
  if (cl.khoa) return;
  cl.khoa = true;                                      // bấm đúp: lần bấm thứ hai không được rơi vào clip kế tiếp vừa mở
  clNut2();
  try { await clDuyet(bo); } catch (e) { clBao(e.message, true); }
  setTimeout(() => { cl.khoa = false; clNut2(); }, 900);
}

async function clDuyet(bo) {
  if (document.activeElement.classList.contains('clip-loi')) document.activeElement.blur();
  await cl.hang;
  const c = cl.ct, ma = c.ma, xong = CL_DUYET.includes(c.tt.buoc), huy = bo ? c.tt.buoc === 'da_bo' : xong;
  if ($('clip-ct').querySelector('.clip-loi.loi')) throw new Error('Còn câu tô đỏ chưa lưu được: Thầy sửa lại câu đó, hoặc bấm vào câu rồi bấm Esc để bỏ phần sửa');
  if (bo && !huy && !confirm(`Bỏ clip ${ma}? Kịch bản vẫn giữ trong kho, Thầy lấy lại được.`)) return;
  if (!bo && !huy && c.soat.loi.length && !confirm(`Máy soát còn ${c.soat.loi.length} chỗ. Thầy vẫn duyệt?`)) return;
  const x = await ttGoi(`/api/clip/${ma}/duyet`, huy ? { huy: true } : { bam: c.bam, bo: !!bo });
  cl.ct = x;
  clVeDau();
  clCapNhat(x.tt);
  if (huy) { clBao(bo ? 'Đã lấy lại, chờ Thầy duyệt.' : 'Đã bỏ dấu duyệt.'); return; }
  const ke = clDsDuyet().find(clCho);
  if (ke) await clMoClip(ke.ma, true);
  clBao(`${bo ? 'Đã bỏ' : 'Đã duyệt'} ${ma}.${ke ? ` Tiếp theo: ${ke.ma}.` : clDsDuyet().some(clThieuVideo) ? ' Hết câu chờ duyệt, Thầy sang bước 3 để dựng video.' : ''}`);
}

// ── Bước 3: dựng video cả lô (tiến trình riêng trên máy, tắt trang vẫn chạy) ──
// Hỏi kho clip và lô dựng gần nhất. Hai lần hỏi chồng nhau thì bỏ câu trả lời của lần hỏi trước, trừ khi đó là việc Thầy bấm (bam): câu trả lời ấy mới hơn mọi lần trang tự hỏi xen giữa
async function clHoiKho(goi, bam) {
  let lan = ++cl.hoiKho;
  const d = await goi();
  if (bam) lan = ++cl.hoiKho;
  if (lan < cl.nhanKho) return;
  cl.nhanKho = lan;
  clNhanKho(d);
}

// Lô còn chạy thì hẹn hỏi lại; hộp đã đóng thì hỏi thưa, chỉ để báo khi xong
function clNhanKho(d) {
  const cu = cl.lo, lo = d.lo, cuY = cl.yt;
  if (lo.chay && !!lo.doc !== !!cl.khungDoc) { cl.khungDoc = !!lo.doc; cl.lo = lo; clDung(); return; }        // máy đang dựng khung kia: xem đúng khung đó
  Object.assign(cl, { kho: d.cau, lo, yt: d.yt });
  $('clip-b3').textContent = '3. Dựng video' + (lo.chay ? ` (${lo.xong + lo.hong}/${lo.ma.length})` : '');
  clearTimeout(cl.henLo);
  const mo3 = clDangMo() && cl.buoc > 2;                                 // đang xem bước 3 mà không có lô: vẫn hỏi thưa, lô có thể bấm từ thẻ khác
  cl.henLo = lo.chay ? setTimeout(clNhipLo, clDangMo() ? 2500 : lo.tat_may ? 5000 : 15000) : mo3 ? setTimeout(clNhipLo, 10000) : 0;
  if (d.yt) clNhanYt(cuY, d.yt);
  if (lo.chay) { if (!cl.choTat) cl.tat = lo.tat_may; clCatTruocTat(); }
  else if (cu.chay) {
    const k = lo.ket_qua || { ngat: 'không còn thấy sổ của lô đó' }, du = !k.ngat && k.xong === k.tong, vi = k.khong_tat || cl.viKhongTat;
    cl.tat = false;                                                        // dấu tắt máy chỉ có giá trị cho một lô
    cl.tich = {};
    showToast((k.ngat ? `Việc dựng video bị ngắt: ${k.ngat}.` : `Đã dựng xong ${k.xong}/${k.tong} video.`) + (vi ? ` Máy chưa tắt: ${vi}.` : ''), du && !vi ? 'success' : 'warning', 8000);
  }
  if (cu.chay && (!lo.chay || cu.xong + cu.hong !== lo.xong + lo.hong)) clHen(0);        // nhãn trên thẻ câu
}

// Máy sắp tự tắt (hộp này có thể đã đóng, Thầy có thể đang sửa đề tiếp): đề chưa lưu thì cất thành một bản RIÊNG trong Thư viện, cất không được thì không cho tắt.
// Không bao giờ ghi vào bản gốc: thẻ khác có thể đã lưu bản mới hơn. Không dùng doSave: nó phủ màn chờ và gỡ mất màn chờ của việc AI đang chạy
const clChuaLuu = () => !!state.currentDoc && (!state.savedDocId || state.hasUnsavedChanges);
async function clCatTruocTat() {
  const lo = cl.lo, doc = state.currentDoc;
  if (cl.dangCat || !lo.tat_may || typeof lo.con !== 'number') return;
  const o = document.activeElement, dang = clDangMo() && (clDoDang() || o && o.classList.contains('clip-loi') && clChu(o) !== o.dataset.cu && 'Câu đang gõ ở bước 2');
  let vi = dang ? `${dang} chưa lưu` : '';
  cl.dangCat = true;
  if (!vi && clChuaLuu()) {
    const cat = cl.cat && cl.cat.lo === lo.luc && cl.cat.doc === doc ? cl.cat : { lo: lo.luc, doc, id: null, noi: '' }, noi = JSON.stringify(doc);
    if (noi !== cat.noi) {
      try {
        const gio = new Date().toLocaleString('vi-VN', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit' });
        cat.ten = cat.ten || `${(doc.title || '').trim() || 'Tài liệu chưa đặt tên'} (app cất trước khi tắt máy, ${gio})`;
        const r = await fetch('/api/documents' + (cat.id ? '/' + cat.id : ''), { method: cat.id ? 'PUT' : 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...doc, id: cat.id, title: cat.ten }) });
        const d = await r.json();
        if (!d.success) throw new Error(d.error);
        if (!cat.id) showToast('Máy sắp tắt. Đề đang mở chưa lưu nên app cất thành một bản riêng trong Thư viện, bản gốc giữ nguyên.', 'success', 8000);
        cl.cat = Object.assign(cat, { id: cat.id || d.id, noi });
        loadDocumentList();
      } catch { vi = 'Đề đang mở chưa lưu được'; }
    }
  }
  if (vi) {
    await clipTatMay(false);
    cl.viKhongTat = cl.lo.tat_may ? '' : vi;
    showToast(cl.lo.tat_may ? `${vi} mà máy sắp tắt. Thầy bấm Không tắt máy ở cửa sổ đếm ngược.` : `${vi} nên app bỏ lệnh tắt máy.`, 'error', 20000);
  }
  cl.dangCat = false;
}

async function clNhipLo() {
  const cu = JSON.stringify(cl.kho);
  try { await clHoiKho(() => clLay(clKhung('/api/clip/kho'))); } catch {            // app đang bận hay vừa khởi động lại
    clearTimeout(cl.henLo);
    cl.henLo = cl.lo.chay || clYtBan() || clDangMo() && cl.buoc > 2 ? setTimeout(clNhipLo, 5000) : 0;
    return;
  }
  if (clDangMo() && cl.buoc === 3) clVeDung(); else if (clDangMo() && cl.buoc === 4) clVeYt(); else if (clDangMo() && cl.buoc === 2 && JSON.stringify(cl.kho) !== cu) clVeDuyet();
}

// Lô có thể bấm từ thẻ khác, hay thẻ này tải lại giữa chừng: thẻ còn đề chưa lưu phải biết để kịp cất trước khi máy tắt. Hỏi thưa, chỉ hỏi lô
setInterval(async () => {
  if (cl.henLo || !clChuaLuu()) return;
  const lo = await clLay('/api/clip/lo').catch(() => ({}));
  if (lo.chay && !cl.henLo) clNhipLo();
}, 30000);

async function clDung() {
  try { await clHoiKho(() => clLay(clKhung('/api/clip/kho'))); } catch (e) { clBao(e.message, true); return; }
  if (cl.buoc === 3) clVeDung(); else if (cl.buoc === 4) { clVeYt(); clYtTuKiem(); }
}

// Khung ngang và khung dọc là hai bộ video riêng của cùng kịch bản đã duyệt: đổi khung thì xem lại câu nào còn thiếu video ở khung đó
const clKhung = u => u + (cl.khungDoc ? '?khung=doc' : '');
function clipKhung(doc) {
  if (cl.lo.chay || !!cl.khungDoc === doc) return;
  Object.assign(cl, { khungDoc: doc, tich: {} });
  clVeDung();
  clDung();
}

const clThieuVideo = t => ['da_duyet', 'dung_hong'].includes(t.buoc);
const clSeDung = t => clThieuVideo(t) && (t.mat_so ? cl.tich[t.ma] === true : cl.tich[t.ma] !== false);

// Câu đang dựng và câu còn thiếu video ở trên, câu đã có video ở dưới (của lô vừa rồi trước). Câu của lô đang chạy luôn có mặt
function clDsDung() {
  const lo = cl.lo.ma, thu = t => ({ dang_dung: 0, dung_hong: 1, da_duyet: 2, da_sua: 3, cho_duyet: 3, dang_viet: cl.lo.chay && lo.includes(t.ma) ? 3 : undefined, da_dung: lo.includes(t.ma) ? 4 : 5 })[t.buoc];
  const ds = clDsDuyet(), co = new Set(ds.map(t => t.ma)), them = cl.lo.chay ? (cl.kho || []).filter(t => lo.includes(t.ma) && !co.has(t.ma)) : [];
  return [...ds, ...them].filter(t => thu(t) !== undefined).sort((a, b) => thu(a) - thu(b) || lo.indexOf(a.ma) - lo.indexOf(b.ma) || a.ma.localeCompare(b.ma));
}

// Ước số giây máy còn chạy: giọng tạo lần lượt từng câu, hình dựng hai câu một lượt. Đo trên máy Thầy với 7 clip: giọng 0,19 đến 0,32 lần, hình 1,33 đến 1,55 lần độ dài phim
const CL_GIONG = .3, CL_HINH = 1.5;
function clMayChay(ds) {
  const luong = [0, 0];
  let giong = 0;
  ds.forEach(t => {
    const L = t.uoc || 150, con = 1 - (t.pct || 0) / 100, g = t.buoc === 'dang_dung' ? t.dung : 'cho';
    giong += g === 'cho' ? CL_GIONG * L : g === 'giong' ? CL_GIONG * L * con : 0;
    luong[luong[0] <= luong[1] ? 0 : 1] += g === 'soat' ? 5 : CL_HINH * L * (g === 'dung' ? con : 1);
  });
  return giong + Math.max(...luong);
}
const clChung = giay => `<b>${Math.max(1, Math.round(giay / 60))} phút</b>`;

function clHangDung(t) {
  const chay = cl.lo.chay, trong = chay && cl.lo.ma.includes(t.ma), nut = (lam, chu, tat) => `<button class="btn btn-secondary" data-lam="${lam}"${tat ? ' disabled title="Đợi lô đang chạy xong"' : ''}>${chu}</button>`;
  const con = CL_HINH * (t.uoc || 150) * (1 - (t.pct || 0) / 100);
  const tt = t.buoc === 'dang_dung' ? clNhan(['cho', 'co_giong'].includes(t.dung) ? '' : 'tim', t.chu) + (['giong', 'dung'].includes(t.dung) ? `<progress class="clip-thanh" max="100" value="${t.pct}" aria-label="${escHtml(t.chu)}"></progress> ${t.pct}%${t.dung === 'dung' && t.pct >= 5 && con > 45 ? `, còn chừng ${Math.round(con / 60) || 1} phút` : ''}` : '')
    : t.da_don ? clNhan('luc', t.chu, 'duyet')
    : t.buoc === 'da_dung' ? clNhan('luc', `xong · ${clPhut(t.dai || 0)} · ${t.mb} MB`, 'duyet')
    : t.buoc === 'dung_hong' ? clNhan('do', 'hỏng: ' + t.loi, 'canh-bao')
    : clNhan(t.buoc === 'da_duyet' && !t.mat_so ? 'lam' : 'vang', t.chu);
  const nhac = t.buoc === 'da_dung' ? [...(t.la || []), t.loi_dung].filter(Boolean) : [];
  const viec = t.da_don ? clYtLink(t.yt, 'Xem trên YouTube') + ' ' + nut('dung', 'Dựng lại', chay) : t.buoc === 'da_dung' || t.mat_so ? `<a class="btn btn-secondary" href="${clKhung(`/api/clip/${t.ma}/video`)}" target="_blank" rel="noopener" data-lam="mo">Mở video</a>` + (nhac.length ? ' ' + nut('dung', 'Dựng lại', chay) : '')
    : t.buoc === 'dung_hong' ? nut('dung', 'Dựng lại', chay) : ['da_sua', 'cho_duyet'].includes(t.buoc) ? nut('xem', 'Xem kịch bản') : '';
  const tick = trong || !chay && clThieuVideo(t) ? `<input type="checkbox" data-lam="tick" aria-label="Dựng ${t.ma}"${trong || clSeDung(t) ? ' checked' : ''}${chay ? ' disabled' : ''}>` : '';
  return `<td>${tick}</td><td class="ma">${t.ma}</td><td>${escHtml(t.ten)}<small>${escHtml(t.cau ? t.cau + ' trên phiếu' : t.nguon)}</small></td><td>${tt}${nhac.map(x => `<small class="can">${escHtml(x)}</small>`).join('')}</td><td>${viec}</td>`;
}

// Chỉ thay những hàng có đổi: đang dựng thì cứ 2,5 giây một lần, nút Thầy đang bấm ở hàng khác không bị thay mất
function clVeDung() {
  [['clip-khung-ngang', !cl.khungDoc], ['clip-khung-doc', !!cl.khungDoc]].forEach(([id, on]) => { $(id).classList.toggle('on', on); $(id).setAttribute('aria-pressed', on); $(id).disabled = !!cl.lo.chay && !on; });
  $('clip-khung-ghi').hidden = !cl.khungDoc;
  const ds = clDsDung(), o = $('clip-lo'), a = document.activeElement, giu = o.contains(a) && [a.closest('tr').dataset.ma, a.dataset.lam], ma = ds.map(t => t.ma).join();
  $('clip-lo-de').classList.toggle('on', !cl.caKho);
  $('clip-lo-de').disabled = !clCacCau().length;
  $('clip-lo-kho').classList.toggle('on', cl.caKho);
  $('clip-lo-kho').textContent = 'Cả kho' + (cl.kho ? ` (${cl.kho.length})` : '');
  if (o.dataset.ma !== ma || !ds.length) {
    o.dataset.ma = ma;
    o.innerHTML = ds.map(t => `<tr data-ma="${t.ma}"></tr>`).join('') || `<tr><td colspan="5" class="goi-y">${cl.kho ? 'Chưa có kịch bản nào. Thầy viết ở bước 1, duyệt ở bước 2 rồi dựng video ở đây.' : 'Đang mở kho clip…'}</td></tr>`;
  }
  ds.forEach((t, i) => { const tr = o.children[i], h = clHangDung(t); if (tr._html !== h) { tr._html = h; tr.innerHTML = h; } });
  const moi = giu && !o.contains(document.activeElement) && o.querySelector(`tr[data-ma="${giu[0]}"] [data-lam="${giu[1]}"]`);
  if (moi) moi.focus({ preventScroll: true });
  clNut3(ds);
}
$('clip-lo').addEventListener('change', e => { cl.tich[e.target.closest('tr').dataset.ma] = e.target.checked; clVeDung(); });
$('clip-lo').addEventListener('click', e => {
  const b = e.target.closest('button[data-lam]'), ma = b && b.closest('tr').dataset.ma;
  if (!b) return;
  if (b.dataset.lam === 'dung') clipDungLo(ma);
  else { cl.ma = ma; clBuoc(2); }
});

function clipChonHet(bat) {
  clDsDung().filter(clThieuVideo).forEach(t => { cl.tich[t.ma] = bat; });
  clVeDung();
}

function clNut3(ds) {
  const lo = cl.lo, k = lo.ket_qua, chon = ds.filter(clSeDung), dem = lo.chay && (lo.con !== null || lo.doi_viet), n = lo.ma.length;
  const phim = chon.reduce((s, t) => s + (t.uoc || 150), 0), hinh = ds.some(t => t.buoc === 'dang_dung' && ['dung', 'soat'].includes(t.dung));       // hinh: đã có câu tới lúc dựng hình; chưa có thì bấm Dừng là không ra video nào
  const truoc = k && !k.ngat ? (k.xong < k.tong || !chon.length ? `Lô gần nhất: xong ${k.xong}/${k.tong} video, mất ${clPhut(k.giay)}. ` : '') + (k.khong_tat || cl.viKhongTat ? `Máy chưa tắt: ${escHtml(k.khong_tat || cl.viKhongTat)}. ` : '') : k ? `Lô trước bị ngắt giữa chừng: ${escHtml(k.ngat)}. ` : '';
  $('clip-lo-chu').innerHTML = dem ? `Đã dựng xong ${lo.xong}/${n} video.`
    : lo.chay && lo.dung ? (lo.dung === 'ngay' ? 'Đang dừng…' : hinh ? 'Đang dừng: làm nốt câu đang dựng rồi thôi. Câu còn lại để lần sau.' : 'Đang dừng. Giọng đã tạo được giữ lại cho lần dựng sau.')
    : lo.chay ? `Đang dựng, xong ${lo.xong + lo.hong}/${n} câu, còn chừng ${clChung(clMayChay(ds.filter(t => t.buoc === 'dang_dung')))}. Đóng cửa sổ này hay đóng trình duyệt thì máy vẫn dựng tiếp.`
    : truoc +
      (chon.length ? `Dựng <b>${chon.length} video</b> (khoảng ${Math.max(1, Math.round(phim / 60))} phút phim): máy chạy chừng ${clChung(clMayChay(chon))}, không tốn tiền AI.`
        : truoc ? '' : ds.some(clThieuVideo) ? 'Thầy tick câu cần dựng.' : ds.length ? 'Không có câu nào cần dựng.' : '');
  const d = $('clip-lo-dung'), t = $('clip-lo-thoi'), het = $('clip-lo-het'), co = ds.filter(clThieuVideo).length;
  het.hidden = !!lo.chay || co < 2;
  het.checked = chon.length === co;
  het.indeterminate = chon.length > 0 && chon.length < co;
  d.hidden = !!lo.chay;
  d.disabled = !chon.length || cl.khoaLo;
  d.innerHTML = ic('chay') + (chon.length ? ` Dựng ${chon.length} video` : ' Dựng video');
  t.hidden = !lo.chay || !!dem;
  t.disabled = lo.dung === 'ngay' || cl.khoaLo;
  t.textContent = lo.dung ? 'Dừng ngay' : hinh ? 'Dừng sau câu này' : 'Dừng';
  $('clip-dem').hidden = !(dem && lo.tat_may);
  $('clip-dem-chu').innerHTML = lo.con ? `Máy sẽ tắt sau <b>${clPhut(lo.con)}</b>.` : lo.doi_viet ? 'Video đã xong. Máy đợi AI viết nốt kịch bản rồi mới đếm ngược để tắt.' : 'Máy đang tắt…';
  $('clip-tat-may').checked = cl.tat;
  $('clip-tat-chu').innerHTML = cl.tat ? (lo.chay ? '' : 'Bấm Dựng thì xong lô đó máy mới tắt. ') + 'Thầy lưu và đóng Word trước khi rời máy. Đừng khoá máy (Windows + L): máy đang khoá thì Windows không cho tắt; app giữ màn hình sáng tới lúc tắt. Sắp tắt có cửa sổ đếm ngược 3 phút, bấm <b>Không tắt máy</b> là thôi.'
    : lo.chay && lo.dung ? 'Thầy đã bấm Dừng nên máy không tự tắt. Vẫn muốn tắt sau khi dừng thì tick lại.'
    : 'Không tick thì dựng xong máy tự ngủ như cài đặt hiện nay. Tick thì trước khi tắt có cửa sổ đếm ngược 3 phút để Thầy kịp đổi ý.';
  $('clip-nhac-luu').hidden = !(cl.tat && state.currentDoc && (!state.savedDocId || state.hasUnsavedChanges));
  $('clip-nguon').className = 'ghi-chu' + (lo.pin ? ' vang' : '');
  $('clip-nguon').innerHTML = lo.pin ? 'Máy đang chạy pin. Thầy <b>cắm sạc</b> trước khi dựng: chạy pin mà bỏ đi vài phút là máy ngủ, việc dựng đứng lại. Cũng <b>đừng gập máy</b>.'
    : 'Trong lúc dựng, Thầy <b>cắm sạc</b> và <b>đừng gập máy</b>: gập là máy ngủ, việc dựng đứng lại tới khi mở ra.';
}

function clipLoc(ca) { cl.caKho = ca; clVeDung(); }

// Một việc của lô: gọi máy chủ, nhận lại kho và lô, vẽ lại. Khoá nút Dựng, Dừng tới gần một giây sau khi có trả lời: hai nút thay nhau ở cùng một chỗ, bấm thêm một cái là trúng nút kia
async function clGoiLo(url, body) {
  if (cl.khoaLo) return false;
  cl.khoaLo = true;
  clBao('');
  clVeDung();
  let xong = false;
  try { await clHoiKho(() => ttGoi(clKhung('/api/clip/lo' + url), body), true); xong = true; } catch (e) { clBao(e.message, true); }
  setTimeout(() => { cl.khoaLo = false; clVeDung(); }, 900);
  clVeDung();
  return xong;
}

async function clipDungLo(ma) {
  const ds = ma ? [ma] : clDsDung().filter(clSeDung).map(t => t.ma);
  if (!ds.length || cl.khoaLo) return;
  cl.viKhongTat = '';
  const goi = cl.hangTat = clGoiLo('', { ma: ds, tat_may: cl.tat });       // Thầy tick, bỏ tick Tắt máy ngay sau đó thì xếp hàng sau lần gọi này
  if (await goi) { $('clip-lo-mo').focus(); clHen(0); }
}

function clipThoiLo() { return clGoiLo('/thoi', { ngay: !!cl.lo.dung }); }

// Không bị việc khác của lô khoá, không bỏ lần bấm nào: gửi lần lượt, trong lúc chờ thì ô tick giữ đúng ý Thầy vừa bấm
async function clipTatMay(bat) {
  const truoc = cl.hangTat;
  cl.tat = bat;
  cl.choTat++;
  if (bat) cl.viKhongTat = '';
  clVeDung();
  await (cl.hangTat = (async () => {
    await truoc;
    if (!cl.lo.chay) return;
    try {
      await clHoiKho(() => ttGoi(clKhung('/api/clip/lo/tat-may'), { bat }), true);
      clBao(bat && !cl.lo.chay ? 'Lô đã kết thúc trước khi Thầy tick nên máy không tự tắt.' : '', bat && !cl.lo.chay);
    }
    catch (e) { clBao(bat ? `Chưa bật được việc tắt máy: ${e.message}` : `Chưa bỏ được, máy VẪN sẽ tắt khi dựng xong: ${e.message}. Thầy bấm lại, hoặc bấm Không tắt máy ở cửa sổ đếm ngược.`, true); }
  })());
  if (!--cl.choTat && cl.lo.chay) cl.tat = cl.lo.tat_may;
  clVeDung();
}

async function clipMoThuMuc() {
  try { await ttGoi(clKhung('/api/clip/lo/thu-muc'), { ma: clDsDung().map(t => t.ma) }); } catch (e) { clBao(e.message, true); }
}

// Tài liệu đã có trong Thư viện thì lưu luôn; tài liệu mới phải đặt tên nên nhường chỗ cho hộp Lưu
async function clipLuuTruoc() {
  if (!state.savedDocId) { cl.giuTat = Date.now() + 300000; clipDong(); saveDocument(); return; }
  await doSave();
  clVeDung();
}

// ── Bước 4: đăng lên YouTube ở chế độ không công khai, kiểm, dọn tệp trên máy (core/clip_yt.py; tiến trình đăng chạy riêng, tắt trang vẫn đăng) ──
const clYtBan = () => !!cl.yt && (cl.yt.lo.chay || cl.yt.dang_nhap === 'cho');
const clYtLink = (y, chu) => `<a class="btn btn-secondary" href="https://youtu.be/${encodeURIComponent(y.id)}" target="_blank" rel="noopener" data-lam="link">${chu}</a>`;
const clYtDuoc = t => t.yt.duoc;
const clYtSe = t => clYtDuoc(t) && !!cl.ytTich[t.ma];
const clDsYt = () => clDsDuyet().filter(t => t.yt && (t.yt.id || t.yt.mb || t.yt.tt !== 'chua')).sort((a, b) => a.ma.localeCompare(b.ma));

// Mỗi lần hỏi kho: cập nhật nút bước 4, hẹn hỏi lại khi đang đăng hay đang chờ Thầy đăng nhập, báo khi xong
function clNhanYt(cu, y) {
  const lo = y.lo, ds = cl.kho.filter(t => lo.ma.includes(t.ma)), con = ds.filter(t => ['cho', 'dang'].includes(t.yt.tt)).length;
  $('clip-b4').textContent = '4. Đăng YouTube' + (lo.chay ? ` (${ds.length - con}/${ds.length})` : '');
  if (clYtBan()) { clearTimeout(cl.henLo); cl.henLo = setTimeout(clNhipLo, clDangMo() ? 2000 : 15000); }
  if (cu && cu.dang_nhap === 'cho' && y.dang_nhap === 'xong') clBao(`Đã nối với kênh ${y.kenh.ten}.`);
  if (cu && cu.lo.chay && !lo.chay) {
    const k = lo.ket_qua || {}, du = k.xong === k.tong && !k.ngat;
    cl.ytTich = {};
    if (typeof qrChepClip === 'function') qrChepClip();       // ma_qr.js: trang mở từ trước khi có bước 5 thì chưa nạp
    showToast(k.ngat ? 'Việc đăng video bị ngắt giữa chừng. Thầy bấm Đăng lần nữa, app đăng tiếp phần còn lại.' : `Đã đăng ${k.xong}/${k.tong} video lên YouTube.${k.loi ? ' Dừng lại vì ' + k.loi + '.' : ''}`, du ? 'success' : 'warning', 8000);
  }
}

// Video đã lên mà lần hỏi trước còn phải chờ YouTube: vào bước 4 thì tự hỏi lại, cách nhau ít nhất 10 phút
function clYtTuKiem() {
  const cho = (cl.kho || []).some(t => t.yt.id && !t.yt.xoa && (!t.yt.kiem || t.yt.kiem.cho.length));
  if (!cho || !cl.yt || !cl.yt.kenh || clYtBan() || Date.now() - cl.ytHoi < 600000) return;
  clipYtKiem(true);
}

function clYtTT(y) {
  const k = y.kiem, nho = (chu, can) => `<small${can ? ' class="can"' : ''}>${escHtml(chu)}</small>`;
  let h = y.tt === 'dang' ? clNhan('tim', 'đang đăng') + `<progress class="clip-thanh" max="100" value="${y.pct}" aria-label="đang đăng"></progress> ${y.pct}%`
    : y.tt === 'cho' ? clNhan('', 'chờ tới lượt')
    : y.tt === 'do' ? clNhan('vang', `đăng dở ${y.pct}%, bấm Đăng thì đăng tiếp`)
    : y.tt === 'hong' ? clNhan('do', 'chưa xong: ' + y.loi, 'canh-bao')
    : !y.id ? clNhan('', y.san ? 'chưa đăng' : 'cần dựng lại video ở bước 3 trước')
    : k && k.loi.length ? clNhan('do', k.loi.join('; '), 'canh-bao')
    : k && !k.cho.length ? clNhan('luc', 'đã lên, xem được, đúng bản trên máy', 'duyet')
    : clNhan('lam', 'đã lên');
  if (y.id) {
    h += ' ' + clYtLink(y, 'Mở');
    if (k && k.cho.length && !k.loi.length && y.tt === 'da_len') h += nho('Trước khi dọn tệp: ' + k.cho.join('; '));
    if (y.moi) h += nho('Video trên máy là bản dựng sau khi đăng. Tick để đăng bản mới; link mới sẽ khác link cũ.', true);
  }
  if (y.cu.length) h += `<small>Bản cũ còn trên kênh, Thầy tự xoá ở YouTube Studio: ${y.cu.map(v => `<a href="https://studio.youtube.com/video/${encodeURIComponent(v)}/edit" target="_blank" rel="noopener">${escHtml(v)}</a>`).join(', ')}</small>`;
  return h;
}

function clYtHang(t) {
  const y = t.yt, duoc = clYtDuoc(t) && !cl.yt.lo.chay;
  return `<td>${duoc ? `<input type="checkbox" data-lam="tick" aria-label="Đăng ${t.ma}">` : ''}</td><td class="ma">${t.ma}</td><td>${duoc ? `<input class="clip-ten" data-lam="ten" maxlength="100" aria-label="Tiêu đề của ${t.ma}" value="${escHtml(y.ten).replace(/"/g, '&quot;')}">` : escHtml(y.ten)}<small>${escHtml(t.cau ? t.cau + ' trên phiếu' : t.nguon)}${y.dai ? ' · ' + clPhut(y.dai) : ''}</small></td><td>${clYtTT(y)}</td>` +
    `<td>${y.xoa && !y.mb ? clNhan('', `đã dọn, lấy lại ${y.xoa_mb} MB`) : y.mb ? `${y.mb} MB trên máy` + (y.don ? '<small>dọn được rồi</small>' : `<small>${y.id ? 'chưa dọn được' : ''}</small>`) : 'không có'}</td>`;
}

const CL_KHOA = `<div class="ghi-chu clip-huong-dan"><b>Nối với kênh YouTube, chỉ làm một lần:</b><ol>
<li>Dùng đúng tài khoản Google đang giữ kênh YouTube của Thầy, tài khoản này phải bật xác minh hai bước. Thầy xem trước ở <a href="https://myaccount.google.com/brandaccounts" target="_blank" rel="noopener">trang Tài khoản thương hiệu</a>: kênh nằm trong danh sách đó thì nhiều khả năng Google không cho nối theo cách này.</li>
<li>Mở <a href="https://console.cloud.google.com/auth/overview/personal" target="_blank" rel="noopener">trang tạo khoá cá nhân của Google</a>, chọn loại ứng dụng <b>Desktop app</b> (Ứng dụng máy tính), đồng ý điều khoản, bấm <b>Continue</b> rồi <b>Download JSON</b>.</li>
<li>Bật <a href="https://console.cloud.google.com/apis/library/youtube.googleapis.com" target="_blank" rel="noopener">YouTube Data API v3</a> cho đúng dự án vừa tạo (nút <b>Enable</b>).</li>
<li>Chọn tệp vừa tải về: <input type="file" id="clip-yt-tep" accept=".json,application/json" aria-label="Tệp khoá của Google"></li></ol>Khoá chỉ nằm trên máy này. App xin quyền đăng và xem, không xin quyền sửa hay xoá video.</div>`;

function clVeNoi() {
  const y = cl.yt, o = $('clip-yt-noi');
  const h = !y ? '' : y.kenh ? `<div class="ghi-chu clip-dem"><span>Kênh <b>${escHtml(y.kenh.ten)}</b>. Video đăng ở chế độ <b>không công khai</b>: ai có link thì xem được, không hiện trong tìm kiếm.</span><a class="btn btn-secondary" href="https://studio.youtube.com/channel/${encodeURIComponent(y.kenh.id)}" target="_blank" rel="noopener">Mở YouTube Studio</a><button class="btn btn-secondary" onclick="clipYtThoat()">Ngắt kênh này</button></div>`
    : y.khoa ? `<div class="ghi-chu${y.dang_nhap === 'hong' ? ' vang' : ''} clip-dem"><span>${y.dang_nhap === 'cho' ? 'Đang chờ Thầy đăng nhập ở thẻ của Google. Thầy tick đủ cả hai quyền rồi bấm Tiếp tục.' : (y.loi ? escHtml(y.loi) + '. ' : 'Đã có khoá của Google. ') + 'Thầy đăng nhập bằng đúng tài khoản đã tạo khoá.'}</span><button class="btn btn-primary" onclick="clipYtVao()">${y.dang_nhap === 'cho' ? 'Mở lại trang đăng nhập' : 'Đăng nhập kênh YouTube'}</button></div>`
    : CL_KHOA;
  if (o._html !== h) { o._html = h; o.innerHTML = h; }
}

function clVeYt() {
  clVeNoi();
  const ds = cl.yt ? clDsYt() : [], o = $('clip-yt-ds'), ma = ds.map(t => t.ma).join();
  if (o.dataset.ma !== ma || !ds.length) {
    o.dataset.ma = ma;
    o.innerHTML = ds.map(t => `<tr data-ma="${t.ma}"></tr>`).join('') || `<tr><td colspan="5" class="goi-y">${cl.kho ? 'Chưa có video nào để đăng. Thầy dựng video ở bước 3 trước.' : 'Đang mở kho clip…'}</td></tr>`;
  }
  ds.forEach((t, i) => {                                                   // ô tick không nằm trong phần so: vẽ lại hàng là mất tiêu đề Thầy đang gõ
    const tr = o.children[i], h = clYtHang(t);
    if (tr._html !== h) { tr._html = h; tr.innerHTML = h; }
    const k = tr.querySelector('[data-lam="tick"]');
    if (k) k.checked = clYtSe(t);
  });
  clNut4(ds);
}
$('clip-yt-ds')?.addEventListener('change', e => { if (e.target.dataset.lam === 'tick') { cl.ytTich[e.target.closest('tr').dataset.ma] = e.target.checked; clVeYt(); } });
$('clip-yt-noi')?.addEventListener('change', async e => {
  if (e.target.id !== 'clip-yt-tep' || !e.target.files[0]) return;
  const chu = await e.target.files[0].text();
  e.target.value = '';
  clYtGoi('/khoa', { chu });
});

function clipYtHet(bat) {
  clDsYt().filter(clYtDuoc).forEach(t => { cl.ytTich[t.ma] = bat; });
  clVeYt();
}

const clYtDonDuoc = () => clDsYt().filter(t => t.yt.don);
function clNut4(ds) {
  const y = cl.yt || { lo: {} }, chay = !!y.lo.chay, chon = ds.filter(clYtSe), co = ds.filter(clYtDuoc).length, don = clYtDonDuoc(), het = $('clip-yt-het');
  het.hidden = chay || co < 2;
  het.checked = chon.length === co;
  het.indeterminate = chon.length > 0 && chon.length < co;
  const d = $('clip-yt-dang');
  d.hidden = chay || !co;
  d.disabled = !chon.length || !y.kenh || cl.ytBan;
  d.textContent = chon.length ? `Đăng ${chon.length} video` : 'Đăng video';
  $('clip-yt-thoi').hidden = !chay;
  $('clip-yt-thoi').disabled = !!y.lo.dung || cl.ytBan;
  $('clip-yt-kiem').hidden = chay || !y.kenh || !ds.some(t => t.yt.id);
  $('clip-yt-kiem').disabled = cl.ytBan;
  $('clip-yt-don').hidden = chay || !don.length;
  $('clip-yt-don').disabled = cl.ytBan;
  $('clip-yt-don').textContent = `Dọn tệp của ${don.length} clip`;
  $('clip-yt-chu').innerHTML = chay ? (y.lo.dung ? 'Đang dừng, lần sau đăng tiếp phần còn lại.' : 'Đang đăng. Đóng cửa sổ này hay đóng trình duyệt thì máy vẫn đăng tiếp.')
    : chon.length ? 'Bấm Đăng là Thầy xác nhận video tuân theo <a href="https://www.youtube.com/t/terms" target="_blank" rel="noopener">Điều khoản dịch vụ của YouTube</a>, gồm Nguyên tắc cộng đồng, và không vi phạm bản quyền hay quyền riêng tư của người khác.'
    : co && y.kenh ? 'Thầy xem video ở bước 3, tick clip nào ưng rồi bấm Đăng.' : '';
}

// Một việc của bước 4: gọi máy chủ, nhận lại kho, vẽ lại. → câu trả lời, hoặc null khi lỗi
async function clYtGoi(url, body, cho) {
  if (cl.ytBan) return null;
  cl.ytBan = true;
  clBao(cho || '');
  clVeYt();
  let d = null;
  try {
    d = await ttGoi('/api/clip/yt' + url, body);
    if (d.cau) await clHoiKho(async () => d, true); else if (!d.url) await clHoiKho(() => clLay(clKhung('/api/clip/kho')), true);
    clBao('');
  } catch (e) { d = null; clBao(e.message, true); }
  setTimeout(() => { cl.ytBan = false; clVeYt(); }, 900);                  // nút Đăng, Dừng thay nhau ở cùng một chỗ: bấm đúp không trúng nút kia
  clVeYt();
  return d;
}

async function clipYtVao() {
  const the = window.open('', '_blank');                                   // mở thẻ ngay lúc bấm, đợi máy chủ trả lời rồi mới mở là trình duyệt chặn
  const d = await clYtGoi('/dang-nhap', {});
  if (!d) { if (the) the.close(); return; }
  if (the) the.location = d.url; else location.assign(d.url);
  clDung();
}
function clipYtThoat() { if (confirm('Ngắt app khỏi kênh YouTube này? Video đã đăng vẫn còn nguyên trên kênh. Muốn đăng tiếp thì Thầy đăng nhập lại.')) clYtGoi('/thoat', {}); }

function clipYtDang() {
  const ds = clDsYt().filter(clYtSe).map(t => ({ ma: t.ma, ten: $('clip-yt-ds').querySelector(`tr[data-ma="${t.ma}"] .clip-ten`).value }));
  if (ds.length) clYtGoi('/dang', { cau: ds });
}
function clipYtThoi() { return clYtGoi('/thoi', {}); }
function clipYtKiem(tu) { cl.ytHoi = Date.now(); return clYtGoi('/kiem', {}, tu === true ? 'Đang hỏi YouTube về các video đã đăng…' : 'Đang kiểm lại từng link…'); }

async function clipYtDon() {
  const ds = clYtDonDuoc().map(t => t.ma);
  if (!ds.length || !confirm(`Xoá hẳn khỏi máy tệp video và dự án dựng của ${ds.length} clip: ${ds.join(', ')}?\n\nVideo trên YouTube, kịch bản, đề và link vẫn còn. Cần thì dựng lại từ kịch bản.${cl.yt.onedrive ? '' : '\n\nThầy chưa đặt thư mục OneDrive ở Cài đặt, nên kho kịch bản chỉ có một bản trên máy này.'}`)) return;
  const d = await clYtGoi('/don', { ma: ds }, 'Đang hỏi lại YouTube rồi dọn…');
  if (!d) return;
  const k = Object.entries(d.don), mb = k.reduce((s, [, x]) => s + x.mb, 0), giu = k.filter(([, x]) => x.giu);
  if (mb) showToast(`Đã lấy lại ${mb} MB trên máy.`, 'success', 6000);
  if (giu.length) clBao('Còn giữ lại: ' + giu.map(([m, x]) => `${m} (${x.giu})`).join('; '), true);
}
