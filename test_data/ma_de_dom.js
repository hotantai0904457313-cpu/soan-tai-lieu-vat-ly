// Chạy static/ma_de.js bằng node với DOM giả (test_ma_de.py gọi). In một mảng JSON [tên, đạt, kèm theo].
const fs = require('fs'), vm = require('vm'), path = require('path');
const kq = [], kt = (ten, dk, them) => kq.push([ten, !!dk, them === undefined ? '' : JSON.stringify(them)]), cho = ms => new Promise(r => setTimeout(r, ms));
const TICK = { 'md-cau': true, 'md-pa': true, 'md-y': false, 'md-word': true, 'md-pdf': false, 'md-giai': false };

function dung(kho = {}) {
  const o = {}, body = { id: 'body' }, noi = [], hoi = [], goi = [];
  const doc = { activeElement: body, body };
  const mot = id => {
    const lop = new Set(), nghe = {};
    let khoa = false;
    return { id, value: '', textContent: '', innerHTML: '', hidden: false, readOnly: false, checked: !!TICK[id], nghe,
      get disabled() { return khoa; }, set disabled(v) { khoa = !!v; if (khoa && doc.activeElement === this) doc.activeElement = body; },     // trình duyệt bỏ tiêu điểm ở nút bị khoá
      classList: { add: c => lop.add(c), remove: c => lop.delete(c), contains: c => lop.has(c) }, addEventListener: (k, f) => { nghe[k] = f; }, focus() { if (!khoa) doc.activeElement = this; },
      get con() { return this._con = this._con || mot(''); }, querySelector() { return this.con; }, setAttribute() {}, appendChild() {}, click() {} };
  };
  const $ = id => o[id] = o[id] || mot(id);
  $('md-ma').value = '101, 102, 103, 104'; $('md-so').value = '4';
  const kieu = { dao: { checked: true }, so: { get checked() { return !kieu.dao.checked; }, set checked(v) { kieu.dao.checked = !v; } } };
  doc.querySelector = s => /:checked/.test(s) ? { value: kieu.dao.checked ? 'dao' : 'so' } : kieu[/value="(\w+)"/.exec(s)[1]];
  doc.querySelectorAll = () => ['md-ma', 'md-so', 'md-cau', 'md-pa', 'md-y', 'md-word', 'md-pdf', 'md-giai'].map($);
  const cx = vm.createContext({ $, document: doc, setTimeout, clearTimeout, AbortController, console,
    el: () => mot(''), ic: x => x, escHtml: x => x, tpUSD: x => x + ' USD', tlAllQuestions: () => [1], state: { currentDoc: { title: 'Đề A' }, savedDocId: 7 },
    closeModal: id => $(id).classList.remove('show'), showToast: t => noi.push(t), confirm: t => { hoi.push(t); return true; },
    localStorage: { getItem: k => kho[k] === undefined ? null : kho[k], setItem: (k, v) => { kho[k] = v; } },
    tra: { xem: b => ({ ma: [], phan: [], nhac: [], thieu: [], uoc: { luot: 0, usd: 0 }, hat: b.hat_giong }), xuat: () => ({ tep: ['a', 'b'], saved_to: ['C:/x/Downloads/Đề A'], ma: [1, 2], thu_muc: 'Đề A', khac: [] }), kiem: () => ({}) } });
  cx.ttGoi = async (u, b) => { goi.push([u, JSON.parse(JSON.stringify(b))]); await cho(5); return cx.tra[/kiem/.test(u) ? 'kiem' : u.split('/').pop()](b); };
  vm.runInContext(fs.readFileSync(path.join(__dirname, '..', 'static', 'ma_de.js'), 'utf8'), cx);
  const xong = async () => { for (let i = 0; i < 200; i++) { await cho(5); if (vm.runInContext('!!md.x && !md.dung && !md.dangXuat', cx)) return; } };      // đợi bảng về, không đếm giây
  return { $, cx, doc, noi, hoi, goi, kho, kieu, xong, chay: s => vm.runInContext(s, cx), cuoi: k => goi.filter(x => x[0].includes(k)).pop()[1] };
}

(async () => {
  let t = dung();
  t.chay('mdMo()');
  kt('đang chờ bảng: nút Xuất khoá', t.$('md-xuat').disabled);
  await t.xong();
  kt('có bảng: nút Xuất mở', !t.$('md-xuat').disabled);
  t.$('md-y').checked = true; t.$('md-pa').checked = false; t.chay('mdHen(0)');
  kt('vừa đổi lựa chọn, bảng cũ hết đúng: khoá Xuất ngay', t.$('md-xuat').disabled);
  await t.xong();
  const b = t.cuoi('xem');
  kt('gửi đúng từng ô: dao_cau, dao_pa, dao_y, doi_so', b.dao_cau === true && b.dao_pa === false && b.dao_y === true && b.doi_so === false && b.ma.join() === '101,102,103,104', b);

  // Đảo lại bằng phím
  t.$('md-dao').focus();
  for (let i = 0; i < 3; i++) { if (t.doc.activeElement.id === 'md-dao') t.chay('mdDaoLai()'); await t.xong(); }
  kt('bấm Enter ba lần ở Đảo lại: ăn cả ba, tiêu điểm còn ở nút', t.chay('md.hat') === 4 && t.doc.activeElement.id === 'md-dao' && t.$('md-hat').value === 4, [t.chay('md.hat'), t.doc.activeElement.id]);
  t.$('md-dao').focus(); t.chay('mdDaoLai()'); t.$('md-ma').focus(); await t.xong();
  kt('Thầy đã sang ô khác thì không giật tiêu điểm về', t.doc.activeElement.id === 'md-ma');

  // xuất đúng cách đảo đang xem, đúng file
  t.$('md-giai').checked = true;
  await t.chay('mdXuat()');
  const x = t.cuoi('xuat');
  kt('Xuất gửi đúng cách đảo đang xem và đúng loại file', x.hat_giong === t.cuoi('xem').hat_giong && x.hat_giong === 5 && x.word === true && x.pdf === false && x.dap_an === true, x);
  kt('hộp còn mở: không hiện thông báo nổi che nút Xuất', !t.noi.length && /^Đã lưu 2 file .*Downloads › Đề A$/.test(t.$('md-bao').con.textContent), [t.noi, t.$('md-bao').con.textContent]);
  t.cx.tra.xuat = () => ({ tep: ['a'], saved_to: ['C:/x/Downloads/Đề A (1)'], ma: [1, 2], thu_muc: 'Đề A', khac: ['Đề A'] });
  await t.chay('mdXuat()');
  kt('bộ xuất trước cùng tên mà đáp án khác: nhắc chấm theo thư mục của bộ đã in', /"Đề A" xuất trước đây có đáp án KHÁC/.test(t.$('md-bao').con.textContent), t.$('md-bao').con.textContent);
  const p = t.chay('mdXuat()'); t.chay('mdDong()'); await p;
  kt('đóng hộp trước khi xuất xong: có thông báo nổi', t.noi.length === 1, t.noi);

  // mở lại đề: nhớ cách đảo và lựa chọn của lần xuất, không phải của lần xem sau đó
  t.chay('mdMo()'); await t.xong();
  t.chay('mdDaoLai()'); await t.xong();
  const t2 = dung(t.kho);
  t2.chay('mdMo()'); await t2.xong();
  const b2 = t2.cuoi('xem');
  kt('mở lại đúng đề ấy: còn nguyên cách đảo và lựa chọn đã xuất', t.chay('md.hat') === 6 && b2.hat_giong === 5 && b2.dao_y === true && b2.dao_pa === false && t2.$('md-hat').value === 5, b2);
  t2.cx.state.currentDoc = { title: 'Đề B' }; t2.cx.state.savedDocId = 8;
  t2.chay('mdMo()'); await t2.xong();
  kt('đề khác: bắt đầu từ cách đảo số 1', t2.cuoi('xem').hat_giong === 1);
  t2.$('md-hat').value = '12'; t2.chay('mdGoHat()'); await t2.xong();
  kt('gõ Cách đảo số 12: lập lại theo số 12', t2.cuoi('xem').hat_giong === 12);

  // số mã
  const ma = (ds, n) => { t2.$('md-ma').value = ds; t2.$('md-so').value = String(n); t2.chay('mdSoMa()'); return t2.$('md-ma').value; };
  kt('chọn số mã: điền tiếp từ mã cuối, giữ bước nhảy, không trùng', ma('102, 104', 4) === '102, 104, 106, 108' && ma('A1, A2', 4) === 'A1, A2, A3, A4' && ma('101, 102, 103, 104', 6) === '101, 102, 103, 104, 105, 106' && ma('', 3) === '101, 102, 103' && ma('201, 202, 203', 2) === '201, 202'
    && ma('104, 102', 3) === '104, 102, 103' && ma('A, B', 4) === 'A, B, 101, 102' && ma('098, 099', 3) === '098, 099, 100', [ma('102, 104', 4), ma('A1, A2', 4), ma('104, 102', 3), ma('A, B', 4), ma('098, 099', 3)]);
  await cho(30);

  // AI giải lại luôn sai: không vượt số lượt đã hỏi
  t = dung();
  const dot = { a: 0, b: 0, c: 0 };
  t.cx.tra.xem = () => { const thieu = Object.keys(dot).map(k => ({ bam: k, ten: k, co: 0, can: 3, dot: dot[k] < 6 ? dot[k] : null })); return { ma: [], phan: [], nhac: [], thieu, uoc: { luot: thieu.filter(y => y.dot !== null).length, usd: .02 } }; };
  t.cx.tra.kiem = y => { dot[y.bam]++; return {}; };
  t.kieu.so.checked = true;
  t.chay('mdMo()'); await t.xong();
  await t.chay('mdNhoAI()');
  const luot = () => t.goi.filter(y => /kiem/.test(y[0])).length;
  kt('AI giải lại không khớp: dừng đúng 3 lượt đã hỏi Thầy', luot() === 3 && t.hoi.length === 1 && /chừng 3 lượt/.test(t.hoi[0]), [luot(), t.hoi]);
  await t.chay('mdNhoAI()');
  kt('bấm tiếp thì hỏi lại rồi mới chạy thêm 3 lượt', luot() === 6 && t.hoi.length === 2, [luot(), t.hoi.length]);

  // bấm ra ngoài hộp lúc AI đang chạy, mở đề khác
  t.chay('globalThis.viec = mdNhoAI()'); await cho(2);
  let lan = 0;
  const nen = t.$('made-modal'), bam = dich => nen.nghe.click({ target: dich, currentTarget: nen, stopPropagation: () => lan++ });
  bam({ id: 'trong' });
  kt('bấm trong hộp: không đóng', nen.classList.contains('show') && !lan);
  bam(nen);
  kt('bấm ra ngoài lúc AI đang chạy: hỏi, đóng, dừng AI', t.hoi.length === 4 && /AI đang giải lại dở/.test(t.hoi[3]) && !nen.classList.contains('show') && lan === 1, t.hoi.slice(-1));
  t.cx.state.currentDoc = { title: 'Đề B' }; t.cx.state.savedDocId = 9;
  t.chay('mdMo()');
  await t.cx.viec; await cho(60);
  kt('mở đề khác: AI không chạy tiếp cho đề mới', luot() === 7 && !t.chay('md.dung'), luot());
  process.stdout.write(JSON.stringify(kq));
})().catch(e => { process.stdout.write(JSON.stringify([...kq, ['kịch bản giao diện chạy hết', false, String(e.stack)]])); });
