// ── Nhiều mã đề: đảo câu, đảo phương án, bảng đáp án (core/ma_de.py) ─────────
// Nạp sau app.js, dùng lại $, el, ic, escHtml, showToast, closeModal, ttGoi, tpUSD của tệp đó.
// Máy chủ lập lại từ đầu mỗi lần xem: cùng đề, cùng mã, cùng "cách đảo" thì ra y hệt, nên bấm Xuất là đúng bảng đang nhìn.
const md = { luot: 0, hat: 1, de: null, x: null, hen: 0, xem: 'dap_an', dung: null, dangXuat: false, tieu: null };
const MD_O = { dao_cau: 'md-cau', dao_pa: 'md-pa', dao_y: 'md-y' };
const MD_TEP = { word: 'md-word', pdf: 'md-pdf', dap_an: 'md-giai' };

function mdMo() {
  if (!state.currentDoc || !tlAllQuestions().length) { showToast('Thầy mở hoặc nhập một đề trước đã.', 'warning'); return; }
  if (md.de !== state.currentDoc) { Object.assign(md, { de: state.currentDoc, hat: 1 }); mdLayLai(); }
  $('md-tieu-de').textContent = 'Nhiều mã đề: ' + (state.currentDoc.title || 'Tài liệu');
  $('made-modal').classList.add('show');
  $('md-so').focus();
  mdXem();
}

function mdDong() {
  if (md.dung && !confirm('AI đang giải lại dở. Đóng thì dừng lại; các câu đã giải xong vẫn giữ. Đóng?')) return;
  if (md.dung) md.dung.abort();
  clearTimeout(md.hen);
  md.luot++;
  md.tieu = null;
  closeModal('made-modal');
}

// Bấm ra ngoài hộp thoại cũng là đóng: app.js chỉ ẩn hộp, phải qua mdDong để hỏi và dừng AI
$('made-modal').addEventListener('click', e => { if (e.target === e.currentTarget) { e.stopPropagation(); mdDong(); } });

// Nhớ lựa chọn của lần XUẤT gần nhất theo đề: tháng sau mở lại đề mà xuất Word đáp án thì vẫn ra đúng bộ đã in, dù sau đó có bấm Đảo lại xem chơi
function mdSo() {
  try { return JSON.parse(localStorage.getItem('made_cach')) || {}; } catch { return {}; }
}
function mdNho() {
  const id = md.de === state.currentDoc && state.savedDocId;
  if (!id) return;
  const so = mdSo(), o = { luc: Date.now(), hat: md.hat, ma: $('md-ma').value, kieu: mdDoiSoBat() ? 'so' : 'dao' };
  Object.values(MD_O).forEach(i => { o[i] = $(i).checked; });
  so[id] = o;
  Object.keys(so).sort((a, b) => so[b].luc - so[a].luc).slice(100).forEach(k => delete so[k]);
  try { localStorage.setItem('made_cach', JSON.stringify(so)); } catch { /* bỏ qua */ }
}
function mdLayLai() {
  const o = state.savedDocId && mdSo()[state.savedDocId];
  if (!o) return;
  md.hat = +o.hat || 1;
  $('md-ma').value = o.ma;
  const n = mdMa().length;
  if (n >= 2 && n <= 8) $('md-so').value = n;
  Object.values(MD_O).forEach(i => { $(i).checked = !!o[i]; });
  document.querySelector(`input[name="md-kieu"][value="${o.kieu === 'so' ? 'so' : 'dao'}"]`).checked = true;
}

function mdMa() { return $('md-ma').value.split(/[,;\n]+/).map(x => x.trim()).filter(Boolean); }
function mdDoiSoBat() { return document.querySelector('input[name="md-kieu"]:checked').value === 'so'; }

// Chọn số mã thì điền tiếp theo mã cuối, giữ bước nhảy của hai mã cuối: 101 → 102, 103; 102, 104 → 106, 108; A1, A2 → A3, A4
function mdSoMa() {
  const n = +$('md-so').value, ds = mdMa().slice(0, n), tach = m => /^(.*?)(\d{1,6})$/.exec(m || '');
  const cuoi = tach(ds[ds.length - 1]) || ['', '', '100'], truoc = tach(ds[ds.length - 2]);
  const nhay = truoc && truoc[1] === cuoi[1] ? cuoi[2] - truoc[2] : 1, buoc = nhay > 0 ? nhay : 1;
  for (let so = +cuoi[2] + buoc; ds.length < n; so += buoc) {
    const m = cuoi[1] + String(so).padStart(cuoi[2].length, '0');
    if (!ds.includes(m)) ds.push(m);
  }
  $('md-ma').value = ds.join(', ');
  mdHen(0);
}

function mdGoMa() {
  const n = mdMa().length;
  if (n >= 2 && n <= 8) $('md-so').value = n;
  mdHen(500);
}

function mdHen(ms) {
  clearTimeout(md.hen);
  md.luot++;                                        // bảng đang chờ về là của lựa chọn cũ
  md.x = null;
  mdNut();
  md.hen = setTimeout(mdXem, ms);
}

function mdDaoLai() { md.hat++; mdHen(0); }

// Gõ lại số đã ghi ở sheet "Cách đảo" của Bảng đáp án.xlsx thì ra đúng bộ đề cũ
function mdGoHat() {
  const n = Math.floor(+$('md-hat').value);
  if (n >= 1) { md.hat = n; mdHen(500); }
}

function mdGui(them) {
  const o = { document: state.currentDoc, ma: mdMa(), hat_giong: md.hat, doi_so: mdDoiSoBat(), mau_ds: 'tron' };
  Object.entries(MD_O).forEach(([k, i]) => { o[k] = $(i).checked; });
  return { ...o, ...them };
}

function mdBao(chu, loai) {
  const b = $('md-bao');
  b.className = 'trang-thai' + (loai === 'loi' ? ' ghi-chu vang' : '');
  b.innerHTML = loai === 'cho' ? `<div class="tt-dang">${ic('dong-ho')} <span></span></div>` : loai === 'xong' ? `<div class="tt-xong">${ic('duyet')} <span></span></div>` : '<div><span></span></div>';
  b.querySelector('span').textContent = chu || '';
  b.hidden = !chu;
}

async function mdXem() {
  const luot = ++md.luot;
  md.x = null;
  mdBao(mdDoiSoBat() ? 'Đang đảo và lấy các bộ số đã giải lại khớp…' : 'Đang đảo…', 'cho');
  mdNut();
  try {
    const x = await ttGoi('/api/made/xem', mdGui());
    if (luot !== md.luot) return false;
    md.x = x;
    mdBao('');
    mdVe();
    return true;
  } catch (e) {
    if (luot !== md.luot) return false;
    mdBao('Chưa lập được mã đề: ' + e.message, 'loi');
    mdVe();
    return false;
  }
}

function mdNut() {
  const ban = !!md.dung || md.dangXuat, tieu = document.activeElement;
  document.querySelectorAll('#made-modal .md-chon input, #made-modal .md-chon select').forEach(x => { x.disabled = ban; });
  $('md-dao').disabled = ban || !md.x || !($('md-cau').checked || $('md-pa').checked || $('md-y').checked);
  $('md-xuat').disabled = ban || !md.x;
  $('md-hat').readOnly = ban;
  if (tieu !== $('md-hat') || ban) $('md-hat').value = md.hat;
  const x = md.x, thieu = x && x.thieu.length;
  $('md-thieu').hidden = !thieu && !md.dung;
  $('md-ai').innerHTML = md.dung ? ic('dong') + ' Dừng' : ic('ai') + ' Nhờ AI giải lại cho đủ';
  $('md-ai').hidden = !md.dung && !(x && x.uoc.luot);
  if (thieu) $('md-thieu-chu').textContent = (md.dung ? '' : `${x.thieu.length} khuôn chưa đủ bộ số đã giải lại khớp (${x.thieu.slice(0, 5).map(t => `${t.ten}: ${t.co}/${t.can}`).join('; ')}${x.thieu.length > 5 ? '…' : ''}). `)
    + (x.uoc.luot ? 'Mã nào thiếu thì dùng câu gốc ở chỗ đó.' : 'App đã thử hết các bộ số của những khuôn này.');
  // Nút đang có tiêu điểm mà bị khoá thì trình duyệt bỏ tiêu điểm: mở khoá xong trả lại, để bấm Enter tiếp được
  if (tieu && tieu.disabled) md.tieu = tieu;
  if (md.tieu && !md.tieu.disabled) {
    if (!document.activeElement || document.activeElement === document.body) md.tieu.focus();
    md.tieu = null;
  }
}

// Mỗi phần một bảng: hàng là mã, cột là câu
function mdVe() {
  const o = $('md-bang'), x = md.x;
  o.innerHTML = '';
  $('md-xem').hidden = !x;
  if (x) {
    x.phan.forEach(p => {
      const cot = x.ma[0].bang.map((b, i) => [b, i]).filter(([b]) => b.phan === p.phan).map(([, i]) => i);
      if (!cot.length) return;
      const khung = el('div', 'md-cuon'), t = el('table', 'md-tbl');
      khung.tabIndex = 0;
      khung.setAttribute('role', 'region');
      khung.setAttribute('aria-label', p.ten);
      t.innerHTML = `<caption>${escHtml(p.ten)}</caption><thead><tr><th scope="col">Mã</th>${cot.map(i => `<th scope="col">${x.ma[0].bang[i].so}</th>`).join('')}</tr></thead>`;
      const than = el('tbody');
      x.ma.forEach(m => {
        const h = el('tr');
        h.innerHTML = `<th scope="row">${escHtml(m.ma)}</th>`;
        cot.forEach(i => {
          const b = m.bang[i], c = el('td', b.doi_so ? 'so-moi' : b.dap_an === '—' ? 'trong' : '');
          c.textContent = md.xem === 'goc' ? b.goc : b.dap_an === 'xem lời giải' ? 'lời giải' : b.dap_an;
          c.title = `Câu ${b.goc} của đề gốc` + (b.doi_so ? ' · bộ số mới' : '') + (b.thu_tu ? ` · ${b.loai === 'tf' ? 'ý' : 'phương án'} lấy theo thứ tự ${[...b.thu_tu].join(' ')}` : '') + ` · đáp án ${b.dap_an}`;
          h.appendChild(c);
        });
        than.appendChild(h);
      });
      t.appendChild(than);
      khung.appendChild(t);
      o.appendChild(khung);
    });
  }
  $('md-co-so').hidden = !(x && x.ma.some(m => m.doi_so));
  const nhac = x ? x.nhac : [];
  $('md-nhac').hidden = !nhac.length;
  $('md-nhac-dau').textContent = `Lời nhắc (${nhac.length})`;
  $('md-nhac-ds').innerHTML = '';
  nhac.forEach(n => { const li = el('li'); li.textContent = n; $('md-nhac-ds').appendChild(li); });
  mdNut();
}

function mdNhin(kieu) { md.xem = kieu; mdVe(); }

// Gọi lần lượt từng khuôn còn thiếu, xong khuôn nào bảng cập nhật khuôn ấy. Máy chủ nhớ kết quả nên bấm Dừng không mất gì
async function mdNhoAI() {
  if (md.dung) { md.dung.abort(); mdBao('Đang dừng, đợi lượt AI đang chạy trả lời xong…', 'cho'); return; }
  if (!md.x || !md.x.uoc.luot) return;
  if (!confirm(`AI giải lại các câu mới mà không thấy đáp án, chỉ bộ số nào khớp mới được dùng: chừng ${md.x.uoc.luot} lượt AI.\nHết lượt miễn phí thì app tự sang khóa Claude, có tính tiền: khi đó ${tpUSD(md.x.uoc.usd)}.\nBắt đầu?`)) return;
  const ngat = md.dung = new AbortController(), da = new Set(), de = md.de, toi = md.x.uoc.luot;       // chạy đúng số lượt đã hỏi Thầy; bộ số không khớp thì dừng, bấm nữa là hỏi lại
  let loi = '', n = 0;
  mdNut();
  while (!ngat.signal.aborted && n < toi) {
    const t = md.x && md.x.thieu.find(y => y.dot !== null && !da.has(y.bam + '|' + y.dot));
    if (!t) break;
    da.add(t.bam + '|' + t.dot);
    mdBao(`${t.ten}: AI đang giải lại (lượt ${++n}, đã có ${t.co}/${t.can} bộ số khớp)…`, 'cho');
    try {
      const k = await ttGoi('/api/tuongtu/kiem', { bam: t.bam, dot: t.dot, mau_ds: 'tron' });
      (k.notices || []).forEach(y => showToast(y, 'warning', 12000));
      if (md.de !== de || !$('made-modal').classList.contains('show')) break;
      if (!await mdXem()) break;
    } catch (e) {
      loi = e.message;
      break;
    }
  }
  md.dung = null;
  if (md.de !== de) { mdNut(); return; }                       // Thầy đã đóng hộp và mở đề khác
  if (!$('made-modal').classList.contains('show')) return;
  const con = md.x ? md.x.thieu.length : 0;
  if (loi) mdBao('Chưa giải lại hết: ' + loi, 'loi');
  else if (ngat.signal.aborted) mdBao(`Đã dừng.${con ? ` Còn ${con} khuôn thiếu bộ số.` : ''} Các bộ số đã giải lại khớp vẫn giữ.`);
  else if (md.x) mdBao(con ? `AI đã giải lại xong ${n} lượt, còn ${con} khuôn thiếu bộ số khớp${md.x.uoc.luot ? `; bấm lần nữa để thử tiếp, chừng ${md.x.uoc.luot} lượt` : ' và không còn bộ số nào để thử'}.` : 'Đủ bộ số đã giải lại khớp cho mọi mã.', con ? '' : 'xong');
  mdNut();
}

function mdNoi(d) {
  const p = d.split(/[/\\]/), ten = p.pop(), cha = p.join('/').toLowerCase();
  return (cha.includes('google') ? 'Google Drive' : cha.includes('onedrive') ? 'OneDrive' : cha.includes('downloads') ? 'Downloads' : p.pop() || '') + ' › ' + ten;
}

async function mdXuat() {
  if (!md.x || md.dung || md.dangXuat) return;
  const chon = {};
  Object.entries(MD_TEP).forEach(([k, i]) => { chon[k] = $(i).checked; });
  md.dangXuat = true;
  mdNho();
  mdBao(chon.pdf ? 'Đang ghi file, bản PDF mất thêm một lúc…' : 'Đang ghi file…', 'cho');
  mdNut();
  try {
    const d = await ttGoi('/api/made/xuat', mdGui(chon));
    if (d.tai) {
      const a = el('a');
      a.href = d.tai;
      a.download = '';
      a.click();
      mdBao(`App không ghi được vào thư mục lưu nên trình duyệt tải về một gói .zip gồm ${d.tep.length} file.`, 'loi');
    } else {
      mdBao(`Đã lưu ${d.tep.length} file (${d.tep.length === 1 ? 'chỉ bảng đáp án' : 'có kèm Bảng đáp án.xlsx'}) vào ${d.saved_to.map(mdNoi).join('; ')}`
        + (d.khac.length ? `. Lưu ý: ${d.khac.map(k => `"${k}"`).join(', ')} xuất trước đây có đáp án KHÁC bộ này. Đã in bộ nào thì chấm bằng bảng đáp án nằm cùng thư mục với bộ ấy.` : ''), d.khac.length ? 'loi' : 'xong');
      // hộp còn mở thì dòng trên đã đủ, thông báo nổi chỉ che mất nút Xuất
      if (!$('made-modal').classList.contains('show')) showToast(`Đã xuất ${d.ma.length} mã đề vào thư mục "${d.thu_muc}"`, 'success', 7000);
    }
  } catch (e) {
    mdBao('Chưa xuất được: ' + e.message, 'loi');
  } finally {
    md.dangXuat = false;
    mdNut();
  }
}
