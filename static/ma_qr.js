// ── Bước 5 của Clip giải bài: đưa phiếu lên web lớp, cấp mã, lấy ảnh QR dán vào bản in (core/web_lop.py) ──
// Nạp sau clip.js, dùng lại cl, clLay, clBao, clNhan, clVe, clTenBai của tệp đó.
// Sự thật nằm trên web lớp; ở đây chỉ giữ bản chụp lần hỏi gần nhất và những gì Thầy đang chọn cho tài liệu đang mở.
// Mỗi bản in một mã: bản đang mở in ra khác bản đã có mã thì mời lấy mã mới, không lẳng lặng ghi đè.
const qr = { doc: null, noi: null, email: '', dia_chi: '', loi: '', ds: [], x: null, truoc: null, chon: '', cm: 3, ten: null, bai: null, trang: null, dauTrang: 1, hong: '', ban: '', soat: true, gui: null, luot: 0 };

const qrTen = () => ($('qr-o-ten').value || '').trim();
const qrNgay = s => s ? String(s).slice(0, 10).split('-').reverse().join('/') : '';
const qrBan = () => !!qr.ban;
const qrDangXem = () => clDangMo() && cl.buoc === 5;
const qrXong = chu => { if (qrDangXem()) clBao(chu); else showToast(chu, 'success', 6000); };      // hộp đang mở thì báo ngay trong hộp: thông báo nổi che mất nút ở chân hộp
const qrNhanCau = v => (v || '').split(' ').map(x => x.split('.')[0]).join(' ');       // thứ tự và số của các câu, không kể nội dung
function qrGhi(o, h) { if (o._html !== h) { o._html = h; o.innerHTML = h; } }              // vẽ lại đúng chỗ đổi, không làm mất ô đang gõ

// Vừa mở hộp (clip.js gọi trước khi vẽ): đề có thể đã sửa, nên chưa soát lại thì không hiện mã cũ, không cho bấm đưa lên
function qrMo() {
  const d = state.currentDoc;
  if (qr.doc !== d) Object.assign(qr, { doc: d, x: null, truoc: null, ten: null, bai: null, trang: null, hong: '' });
  Object.assign(qr, { chon: '', soat: true });
}

async function qrVao() {
  const d = state.currentDoc, luot = ++qr.luot;
  if (qr.doc !== d) qrMo();
  qrVe();
  try {
    const r = d ? await ttGoi('/api/clip/web/xem', { document: d, ten: qr.ten === null ? '' : qr.ten }) : await clLay('/api/clip/web');
    if (luot !== qr.luot) return;
    const lanDau = qr.noi === null;
    if (qr.trang && qrNhanCau(r.xem && r.xem.v) !== qr.trang.cau) { qr.trang = null; qr.hong = 'Thầy vừa thêm hoặc bớt câu: chọn lại bản in để lấy số trang.'; }
    Object.assign(qr, { soat: false, noi: r.noi, email: r.email, dia_chi: r.dia_chi, loi: r.loi || '', ds: r.ds, x: r.xem || null, truoc: r.truoc || null });
    if (!qr.chon && qr.truoc && qr.truoc.so.giong) qr.chon = qr.truoc.ma;
    if (qr.truoc && !qr.truoc.so.giong && qr.chon === qr.truoc.ma) qr.chon = '';           // đề đã sửa trong lúc bản trước đang lên: không mời chép mã của bản cũ
    if (qr.x) {
      const cu = qr.truoc && qr.truoc.so.chung >= .5 ? qr.truoc : null;             // chỉ trùng tên mà nội dung khác thì không lấy theo phiếu đó
      if (qr.ten === null) $('qr-o-ten').value = cu ? cu.ten : qr.x.ten;
      qrVeBai(qr.bai !== null ? qr.bai : cu ? cu.bai || '' : qr.x.bai);      // Thầy đã chọn "không gắn bài nào" thì giữ
    }
    clBao('');
    if (lanDau && r.noi) qrChepClip();                     // clip đăng lúc trang này đóng: mở ra là chép bù
  } catch (e) { if (luot === qr.luot) clBao(e.message, true); }
  if (luot === qr.luot) qrVe();
}

function qrVeBai(ma) {
  const o = $('qr-o-bai');
  if (!o.options.length && cl.bai) {
    o.innerHTML = '<option value="">Nhiều bài, không gắn với bài nào</option>' + cl.bai.map(l => `<optgroup label="Lớp ${l.lop}">${l.bai.map(b => `<option value="${b.ma}">${escHtml(b.so ? `Bài ${b.so}. ${b.ten}` : b.ten)}</option>`).join('')}</optgroup>`).join('');
  }
  o.value = ma || '';
}

// ── vẽ ──
// Nút đang giữ con trỏ bàn phím bị vẽ lại hay bị khoá thì trả con trỏ về đúng nút đó, không có thì về nút bước 5: rơi ra ngoài hộp là Esc, Tab hết chạy
function qrTro() {
  const f = document.activeElement;
  if (!f || !$('clip-qr').contains(f)) return null;
  const hang = f.closest('[data-ma]');
  return f.id ? '#' + f.id : f.dataset.cm ? `[data-cm="${f.dataset.cm}"]` : (hang ? `[data-ma="${hang.dataset.ma}"] ` : '') + (f.dataset.lam ? `[data-lam="${f.dataset.lam}"]` : 'button');
}
function qrTraTro(tro) {
  if (!tro || document.activeElement !== document.body) return;
  const o = $('clip-qr').querySelector(tro);
  (o && !o.disabled && o.offsetParent ? o : $('clip-b5')).focus();
}

function qrVe() {
  if (cl.buoc !== 5 || !$('clip-qr')) return;
  const tro = qrTro();
  qrVeNoi();
  const x = qr.x, t = qr.truoc;
  $('qr-phieu').hidden = !x || !x.so_cau;
  if (x && x.so_cau) { qrVePhan(x); qrVeBan(t); qrVeTrang(); }
  qrVeDs();
  qrVePhai();
  const nut = $('qr-dua'), giu = $('qr-giu'), khac = t && !t.so.giong;
  nut.hidden = !qr.noi || !x || !x.so_cau;
  nut.disabled = qrBan() || qr.soat || !!qr.loi || !qrTen();         // chưa hỏi được web lớp thì chưa biết phiếu đã có mã hay chưa
  $('qr-o-ten').disabled = $('qr-o-bai').disabled = qr.ban === 'dua';
  nut.textContent = qr.ban === 'dua' ? 'Đang đưa lên…' : !t ? 'Đưa lên và lấy mã QR' : khac ? 'Lấy mã mới cho bản in này' : 'Cập nhật trang học sinh';
  giu.hidden = nut.hidden || !khac || t.so.chung < .5;
  giu.disabled = nut.disabled;
  giu.textContent = khac ? `Không in lại, sửa vào mã ${t.ma}` : '';
  $('qr-chu').textContent = qr.ban === 'dua' ? `Đang đưa phiếu "${qr.gui.ten}" lên, phiếu dài mất chừng nửa phút.`
    : t && !khac ? `Trang học sinh cập nhật lần cuối: ${qrNgay(t.luc)}, ${String(t.luc).slice(11, 16).replace(':', ' giờ ')}` : '';
  qrTraTro(tro);
}

// Chưa có gì để đưa lên thì nói rõ phải làm gì, không để khung trắng
function qrChuaDe() {
  const nut = (chu, lam) => `<button class="btn btn-secondary" onclick="clipDong();${lam}">${chu}</button>`;
  if (!state.currentDoc) return `<div class="ghi-chu vang clip-dem" id="qr-chua-de"><span><b>Chưa có đề nào đang mở.</b> Mỗi mã QR là của một bài: Thầy nhập hoặc mở bài cần phát, rồi vào lại Công cụ → Mã QR cho phiếu bài tập.</span>${nut('Nhập đề', 'triggerImportAny()')}</div>`;
  return qr.x && !qr.x.so_cau ? '<div class="ghi-chu vang" id="qr-chua-de"><b>Tài liệu đang mở chưa có câu hỏi nào</b> nên chưa lấy được mã.</div>' : '';
}

function qrVeNoi() {
  const o = $('qr-noi'), chua = qrChuaDe();
  if (qr.noi === null) return qrGhi(o, '<p class="goi-y">Đang hỏi web lớp…</p>' + chua);
  qrGhi(o, (qr.noi ? `<div class="ghi-chu${qr.loi ? ' vang' : ''} clip-dem"><span>${qr.loi ? escHtml(qr.loi) + '. ' : ''}Đang nối với web lớp bằng tài khoản <b>${escHtml(qr.email)}</b>.</span>${qr.loi ? '<button class="btn btn-secondary" onclick="qrVao()">Thử lại</button>' : ''}<button class="btn btn-secondary" onclick="qrRa()">Ngắt</button></div>`
    : `<form class="ghi-chu qr-vao" onsubmit="qrDangNhap(event)"><b>Nối app với web lớp, chỉ làm một lần.</b>${qr.loi ? ` <span class="can">${escHtml(qr.loi)}.</span>` : ''}
<div class="qr-ten"><label>Email giáo viên <input id="qr-email" type="email" autocomplete="username" required></label><label>Mật khẩu <input id="qr-mk" type="password" autocomplete="current-password" required></label><button class="btn btn-primary">Nối</button></div>
Đây là tài khoản Thầy vẫn dùng để vào trang quản lý lớp. Mật khẩu chỉ gửi tới Google để đăng nhập, app không lưu lại.</form>`) + chua);
  const nut = o.querySelector('.qr-vao .btn');
  if (nut) { nut.disabled = qrBan(); nut.textContent = qr.ban === 'vao' ? 'Đang nối…' : 'Nối'; }
}

function qrVePhan(x) {
  const du = (ds, n) => !ds.length ? clNhan('luc', `đủ ${n}`) : `<span title="${escHtml(ds.join(', '))}">${clNhan('vang', ds.length <= 2 ? 'thiếu ' + ds.join(', ') : `thiếu ${ds.length} câu`, 'canh-bao')}</span>`;
  qrGhi($('qr-phan'), x.phan.map(p => `<tr><td>${escHtml(p.ten)}</td><td>${p.so_cau}</td><td>${du(p.thieu_dap, p.so_cau)}</td><td>${du(p.thieu_giai, p.so_cau)}</td><td>${p.clip || '0'}${p.clip_cho.length ? `<small>${escHtml(p.clip_cho.slice(0, 4).join(', '))}${p.clip_cho.length > 4 ? '…' : ''}: có clip, chưa đăng</small>` : ''}</td></tr>`).join(''));
}

function qrVeBan(t) {
  const x = qr.x, ly = [];
  if (x.hinh.length) ly.push(`<div class="ghi-chu vang">Mất tệp hình ở ${escHtml(x.hinh.join(', '))}. Thầy thêm lại hình trước khi đưa lên.</div>`);
  if ((x.trong || []).length) ly.push(`<div class="ghi-chu vang">${escHtml(x.trong.join(', '))} đang để trống nên app không đưa lên. Thầy gõ đề vào, hoặc xoá câu đó đi.</div>`);
  if (x.clip_sua.length) ly.push(`<div class="ghi-chu vang">${escHtml(x.clip_sua.join(', '))}: đề đã sửa sau khi làm clip nên không gắn clip cũ, tránh video đọc sai số.</div>`);
  if (x.clip_gan.length) ly.push(`<div class="ghi-chu">Có clip gần giống, app chưa gắn vì hình hoặc đáp án hơi khác: ${escHtml(x.clip_gan.join(', '))}. Thầy tick Làm clip ở câu đó rồi chọn ở bước 1.</div>`);
  const s = t && t.so, ma = t && `<b class="qr-ma-nho">${t.ma}</b>`;
  ly.push(!t && (!qr.noi || qr.loi) ? '<div class="ghi-chu">Chưa hỏi được web lớp nên chưa biết phiếu này đã có mã hay chưa.</div>'
    : !t ? `<div class="ghi-chu"><b>Phiếu này chưa có mã.</b> Thiếu lời giải hay chưa có clip vẫn đưa lên được. Bổ sung sau thì bấm Cập nhật, tờ đã in vẫn dùng được.</div>`
    : s.giong ? `<div class="ghi-chu"><b>Bản đang mở in ra giống phiếu đã có mã ${ma}</b> (lấy mã ngày ${qrNgay(t.luc_tao)}). Sửa đáp án, lời giải, thêm clip thì bấm Cập nhật, tờ đã in vẫn dùng được.${s.dap ? ` Lần này có đổi đáp án ${escHtml(s.dap)}.` : ''}</div>`
    : s.chung < .5 ? `<div class="ghi-chu vang"><b>Đã có phiếu cùng tên mang mã ${ma}, nhưng quá nửa số câu khác nhau.</b> Thầy lấy mã mới, và nên đổi tên cho dễ phân biệt.</div>`
    : `<div class="ghi-chu vang"><b>Bản đang mở khác bản đã in có mã ${ma}:</b> ${escHtml(s.khac.join('; '))}.<br>In lại thì lấy mã mới; em cầm tờ cũ quét mã cũ vẫn ra đúng tờ của mình. Chỉ sửa lỗi gõ, không in lại thì sửa thẳng vào mã cũ.</div>`);
  qrGhi($('qr-ban'), ly.join(''));
}

function qrVeTrang() {
  const g = qr.trang, n = g && Object.keys(g.trang).length;
  $('qr-chon-tep').disabled = qrBan() || qr.soat;
  qrGhi($('qr-trang-chu'), qr.ban === 'trang' ? 'Đang đọc bản in. Tệp Word thì lâu hơn vì máy phải đổi sang PDF…'
    : g ? `Đã biết trang của <b>${n}/${qr.x.so_cau} câu</b>, bản in ${g.so_trang} trang.${g.thieu.length ? ` Chưa rõ: ${escHtml(g.thieu.slice(0, 6).join(', '))}${g.thieu.length > 6 ? '…' : ''}.` : ''} Trang đầu của tệp in số <input type="number" id="qr-dau" min="1" max="500" value="${qr.dauTrang}" aria-label="Trang đầu của tệp in số mấy">. Bấm nút ở dưới để đưa lên.`
    : `<b>Số trang giấy, không bắt buộc.</b> Chọn bản đã in (PDF hoặc Word) thì em chọn được theo số trang để tìm câu cho nhanh.${qr.hong ? ` <span class="can">${escHtml(qr.hong)}</span>` : ''}`);
}

function qrVeDs() {
  $('qr-ds-khung').hidden = !qr.noi || !qr.ds.length;
  qrGhi($('qr-ds'), qr.ds.map(p => `<tr data-ma="${p.ma}" class="${p.ma === qr.chon ? 'on' : ''}"><td class="ma">${p.ma}</td><td>${escHtml(p.ten)}<small>${p.ten_bai ? escHtml(p.ten_bai) + ' · ' : ''}lấy mã ngày ${qrNgay(p.luc_tao)}</small></td><td>${p.so_cau}</td><td>${p.mo === false ? clNhan('do', 'đang khoá') : clNhan('luc', 'xem được')}</td><td><button class="btn btn-secondary" data-lam="qr">Mã QR</button><button class="btn btn-secondary" data-lam="khoa">${p.mo === false ? 'Mở lại' : 'Khoá'}</button></td></tr>`).join(''));
  $('qr-ds').querySelectorAll('button').forEach(b => { b.disabled = qrBan(); });
}

function qrVePhai() {
  const ma = qr.chon, p = qr.ds.find(x => x.ma === ma), cm = String(qr.cm).replace('.', ',');
  qrGhi($('qr-phai'), !ma ? `<div class="qr-trong">${ic('qr')}<p>${qr.truoc && !qr.truoc.so.giong ? 'Bản đang mở chưa có mã riêng. Lấy mã mới thì hình QR hiện ở đây.' : 'Hình QR hiện ở đây sau khi Thầy đưa phiếu lên.'}</p></div>`
    : `<img class="qr-hinh" src="/api/clip/web/qr.png?ma=${ma}&cm=${qr.cm}" alt="Mã QR của phiếu ${ma}"><div class="qr-ma">${ma}</div><p>${p ? escHtml(p.ten) + (p.mo === false ? ' (đang khoá với học sinh)' : '') : ''}</p>
<div class="seg" role="group" aria-label="Cỡ in của khối QR">${[2.5, 3, 3.5, 4].map(c => `<button class="seg-btn${c === qr.cm ? ' on' : ''}" aria-pressed="${c === qr.cm}" data-cm="${c}">${String(c).replace('.', ',')} cm</button>`).join('')}</div>
<button class="btn btn-primary" data-lam="chep">Chép ảnh để dán vào Word</button><a class="btn btn-secondary" href="/api/clip/web/qr.png?ma=${ma}&cm=${qr.cm}&tai=1" download>Tải ảnh QR (PNG)</a><a class="btn btn-secondary" href="${escHtml(qr.dia_chi)}/de/${ma}" target="_blank" rel="noopener">Xem trang học sinh</a>
<small>Dán vào Word ra đúng ${cm} cm, không cần kéo giãn. Đừng thu nhỏ dưới 2,5 cm. Mã 6 kí tự in sẵn dưới hình để em nào không quét được thì gõ.</small>`);
}

// ── việc ──
function qrHong(chu) { if (qrDangXem()) clBao(chu, true); else showToast('Mã QR: ' + chu, 'error', 8000); }       // hộp đã đóng thì vẫn phải báo

async function qrLam(ban, viec) {
  if (qrBan()) return null;
  qr.ban = ban;
  clBao('');
  qrVe();
  let r = null;
  try { r = await viec(); } catch (e) { if (e.dang_nhap) qr.noi = false; qrHong(ban === 'dua' ? `Chưa đưa được phiếu "${qr.gui.ten}": ${e.message}` : e.message); }
  qr.ban = '';
  qrVe();
  if (qrDangXem() && document.activeElement === document.body) $('clip-b5').focus();       // nút vừa bấm bị khoá, vẽ lại: giữ con trỏ trong hộp để Esc, Tab còn chạy
  return r;
}

async function qrDangNhap(e) {
  e.preventDefault();
  const body = { email: $('qr-email').value, mat_khau: $('qr-mk').value };
  $('qr-mk').value = '';
  if (await qrLam('vao', () => ttGoi('/api/clip/web/vao', body))) { await qrVao(); qrChepClip(); } else $('qr-mk') && $('qr-mk').focus();
}

async function qrRa() {
  if (!confirm('Ngắt app khỏi web lớp? Các phiếu đã đưa lên vẫn còn nguyên, học sinh vẫn xem được. Muốn đưa phiếu khác thì Thầy đăng nhập lại.')) return;
  if (await qrLam('ra', () => ttGoi('/api/clip/web/ra', {}))) qrVao();
}

async function qrDua(giu) {
  const t = qr.truoc, ma = t && (giu || t.so.giong) ? t.ma : '', thieu = qr.x.phan.flatMap(p => p.thieu_dap).length;
  if (giu && !confirm(`Sửa thẳng vào mã ${t.ma}?\n\nEm đang cầm tờ đã in sẽ thấy nội dung mới: ${t.so.khac.join('; ')}. Số câu trên tờ giấy mà khác thì em tra nhầm câu.`)) return;
  if (!giu && thieu && !confirm(`Còn ${thieu} câu chưa có đáp án, trên trang học sinh các câu đó để trống. Vẫn đưa lên?`)) return;
  const d = qr.doc, ten = qrTen(), goi = { document: d, ten, bai: $('qr-o-bai').value, ma, v: qr.x.v, trang: qr.trang ? qr.trang.trang : null };
  qr.gui = { ten };
  const r = await qrLam('dua', () => ttGoi('/api/clip/web/dua', goi));
  if (!r) return;
  if (qr.doc === d) Object.assign(qr, { chon: r.ma, ten: null, bai: null, trang: null, hong: '' });
  await qrVao();
  const thieu2 = [r.hinh.length ? 'hình hỏng hoặc mất ở ' + r.hinh.join(', ') : '', r.clip.loi ? 'chưa chép được link clip (' + r.clip.loi + ')' : ''].filter(Boolean);
  if (thieu2.length) qrHong(`Phiếu "${ten}" đã lên, mã ${r.ma}, nhưng ${thieu2.join('; ')}.`);
  else qrXong(ma ? `Đã cập nhật phiếu "${ten}", mã ${r.ma}.` : `Đã đưa ${r.so_cau} câu của phiếu "${ten}" lên trang học sinh, mã phiếu ${r.ma}.`);
}

// Clip vừa đăng xong ở bước 4, hay đăng lúc trang đóng: chép link lên web lớp để hiện ở mọi phiếu có câu đó. Chưa nối web lớp thì thôi
async function qrChepClip() {
  try {
    if (qr.noi === false) return;
    const r = await ttGoi('/api/clip/web/clip', {});
    const chu = [r.them.length ? `đã chép link ${r.them.length} clip lên trang học sinh` : '', r.go.length ? `đã gỡ link ${r.go.length} clip mà học sinh không xem được nữa` : ''].filter(Boolean).join(', ');
    if (chu) qrXong(chu[0].toUpperCase() + chu.slice(1) + '.');
  } catch { /* chưa nối hay mất mạng: lần sau mở bước 5 chép lại */ }
}

$('qr-o-ten')?.addEventListener('input', () => { qr.ten = $('qr-o-ten').value; qrVe(); });
$('qr-o-ten')?.addEventListener('change', () => { if (qr.ten !== null) qrVao(); });
$('qr-o-bai')?.addEventListener('change', e => { qr.bai = e.target.value; });
$('qr-tep')?.addEventListener('change', async e => {
  const f = e.target.files[0], d = qr.doc, cau = qrNhanCau(qr.x && qr.x.v);
  e.target.value = '';
  if (!f) return;
  const body = new FormData();
  body.append('tep', f);
  body.append('document', JSON.stringify(d));
  const r = await qrLam('trang', async () => {
    const k = await fetch('/api/clip/web/trang', { method: 'POST', body }).catch(() => { throw new Error('Không gọi được máy chủ của app'); });
    const j = await k.json().catch(() => ({ error: 'Máy chủ trả lời không hợp lệ' }));
    if (j.error) throw new Error(j.error);
    return j;
  });
  if (!r || qr.doc !== d) return;
  if (!qr.soat && qrNhanCau(qr.x && qr.x.v) !== cau) {            // đang soát lại thì cứ nhận, qrVao so khi soát xong
    qr.hong = 'Thầy vừa thêm hoặc bớt câu: chọn lại bản in để lấy số trang.';
    return qrVe();
  }
  const n = Object.keys(r.trang).length;
  if (!n) return qrHong('Không dò được câu nào trong tệp này. Thầy chọn đúng bản in của phiếu, tệp PDF phải có chữ chứ không phải ảnh chụp.');
  Object.assign(qr, { trang: { ...r, cau }, dauTrang: 1, hong: '' });
  qrVe();
});
$('qr-trang-chu')?.addEventListener('change', e => {
  if (e.target.id !== 'qr-dau') return;
  const moi = Math.min(500, Math.max(1, Math.round(+e.target.value) || 1)), lech = moi - qr.dauTrang;
  for (const k in qr.trang.trang) qr.trang.trang[k] += lech;
  qr.dauTrang = moi;
  qrVe();
});
$('qr-ds')?.addEventListener('click', async e => {
  const b = e.target.closest('button');
  if (!b) return;
  const ma = b.closest('tr').dataset.ma, p = qr.ds.find(x => x.ma === ma);
  if (b.dataset.lam === 'qr') { qr.chon = ma; return qrVe(); }
  const mo = p.mo === false;
  if (!mo && !confirm(`Khoá phiếu ${ma}? Học sinh quét mã này sẽ không xem được cho tới khi Thầy mở lại.`)) return;
  if (await qrLam('khoa', () => ttGoi('/api/clip/web/khoa', { ma, mo }))) qrVao();
});
$('qr-phai')?.addEventListener('click', async e => {
  const b = e.target.closest('button');
  if (!b) return;
  if (b.dataset.cm) { qr.cm = +b.dataset.cm; qrVe(); return $('qr-phai').querySelector(`[data-cm="${qr.cm}"]`).focus(); }
  if (await qrLam('chep', () => ttGoi(`/api/clip/web/chep?ma=${qr.chon}&cm=${qr.cm}`, {}))) qrXong('Đã chép. Thầy qua Word, đặt con trỏ vào chỗ cần rồi bấm Ctrl+V.');
});
