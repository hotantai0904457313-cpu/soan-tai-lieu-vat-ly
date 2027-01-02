# -*- coding: utf-8 -*-
"""Bước 1 — mở PDF nguồn: ảnh từng trang, lớp chữ, bảng đối chiếu số câu, hình cắt sẵn, bản nháp.

    python th_doc.py <đề 1.pdf> <đề 2.pdf> … -o "<thư mục việc>"      mỗi file thành một nguồn N1, N2…
    python th_doc.py --cat "<thư mục việc>" N1 2 55 40 92 63 [--ten N1_t2_cau5.png]
                      cắt tay một hình: nguồn, trang, rồi x0 y0 x1 y1 tính theo % bề rộng / bề cao trang
    python th_doc.py --tay "<thư mục việc>" N4_t3_h1.png …
                      xoá chữ chìm MÀU NHẠT trên hình nét vẽ; phải nhìn lại hình sau khi tẩy

File PDF chỉ đọc. Trên máy có app: hình cắt + gắn vào câu bằng bộ quy tắc của app (core/figure_rules G1–G4), câu
ghép nhận bằng core/shared_stem. Nơi không có app: chỉ có ảnh trang + lớp chữ, hình cắt tay bằng --cat.
Bản nháp (nhap.json) lấy từ LỚP CHỮ nên công thức thường hỏng: chỉ để khỏi gõ lại lời văn, phải soát theo ảnh trang.
"""
import argparse
import os
import re
import sys

import th_chung as C

_CAU = re.compile(r'^\s*(?:[*★＊]+|\(\*\))?\s*C[ÂâAa][Uu]\s*[*★＊]*\s*(\d{1,3})\s*(?:[*★＊]+|\(\*+\))?\s*(?:\([^)]{1,12}\))?\s*(?:[*★＊]+)?\s*[.:]?\s*(?:[*★＊]+(?=\s))?\s*(.*)$')   # "Câu 31*.": câu khó có dấu sao
LA_MA = ('I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X')


def la_ma(n: int) -> str:
    return LA_MA[n - 1] if 1 <= n <= len(LA_MA) else f'P{n}'


def moc_cau(trang: list) -> list:
    """Lớp chữ từng trang → [{'phan','so','trang','dau'}] theo thứ tự đọc; số câu quay lại nhỏ hơn = sang phần mới.
    Bỏ dòng lời dẫn kiểu "từ câu 1 đến câu 18" (không đứng đầu dòng hoặc viết thường)."""
    ra, phan, truoc = [], 0, 0
    for i, chu in enumerate(trang, 1):
        dong = C.nfc(chu).split('\n')
        for k, d in enumerate(dong):
            m = _CAU.match(d)
            if not m or not d.strip().lstrip('*★＊() ').strip()[:1].isupper():
                continue
            so, con = int(m.group(1)), m.group(2).strip()
            if re.match(r'^(?:đến|và|,|-|–)\s*(?:câu\s*)?\d', con, re.I):
                continue
            if so <= truoc or phan == 0:
                phan += 1
            truoc = so
            if not con and k + 1 < len(dong):
                con = dong[k + 1].strip()
            ra.append({'phan': la_ma(phan), 'so': so, 'trang': i, 'dau': con[:70]})
    return ra


def _xoa_manh_mep(im) -> int:
    """Mảnh mực NHỎ (≤ 5 % mỗi chiều) chạm mép hình = chân chữ của dòng bên cạnh → trắng. Trục, đường cong chạm mép
    là mảnh lớn nên giữ nguyên."""
    xam = im.convert('L')
    a, mau = xam.load(), im.load()
    W, H = im.size
    den = {(x, y) for x in range(W) for y in (0, 1, H - 2, H - 1) if a[x, y] < 190} | \
          {(x, y) for y in range(H) for x in (0, 1, W - 2, W - 1) if a[x, y] < 190}
    xong, xoa = set(), 0
    for goc in sorted(den):
        if goc in xong:
            continue
        cho, manh, to = [goc], {goc}, False
        while cho:
            x, y = cho.pop()
            for u in range(max(0, x - 1), min(W, x + 2)):
                for v in range(max(0, y - 1), min(H, y + 2)):
                    if (u, v) not in manh and a[u, v] < 190:
                        manh.add((u, v))
                        cho.append((u, v))
            if len(manh) > 0.0025 * W * H:
                to = True
                break
        xong |= manh
        xs, ys = [q[0] for q in manh], [q[1] for q in manh]
        if to or max(xs) - min(xs) > 0.05 * W or max(ys) - min(ys) > 0.05 * H:
            continue
        for q in manh:
            for u in range(max(0, q[0] - 1), min(W, q[0] + 2)):
                for v in range(max(0, q[1] - 1), min(H, q[1] + 2)):
                    mau[u, v] = (255, 255, 255)
        xoa += 1
    return xoa


def xen_mep(duong: str) -> bool:
    """Bỏ mẩu chữ của dòng bên cạnh dính vào mép hình: mép có mực, rồi tới một khe trắng trong 10 % đầu → xén tới khe.
    Chỉ xén phần chạm đúng mép, nên nhãn trục nằm gọn trong hình không bao giờ bị cắt."""
    from PIL import Image
    im = Image.open(duong).convert('RGB')
    xoa = _xoa_manh_mep(im)
    xam = im.convert('L')
    W, H = im.size

    def lui(dai: int, o) -> int:
        """Số hàng / cột phải bỏ ở một mép. o(i) = khung của hàng (cột) thứ i tính từ mép."""
        muc = [xam.crop(o(i)).getextrema()[0] < 150 for i in range(max(4, dai // 10))]
        if not any(muc[:2]):
            return 0
        for i in range(2, len(muc)):
            if not any(muc[i - 2:i + 1]):
                return i - 1
        return 0

    hop = (lui(W, lambda i: (i, 0, i + 1, H)), lui(H, lambda i: (0, i, W, i + 1)),
           W - lui(W, lambda i: (W - 1 - i, 0, W - i, H)), H - lui(H, lambda i: (0, H - 1 - i, W, H - i)))
    if hop == (0, 0, W, H) and not xoa:
        return False
    im.crop(hop).save(duong, dpi=(216, 216))
    return True


def tay_chim(duong: str) -> int:
    """Điểm ảnh sáng và hơi có màu (chữ chìm hồng, xanh nhạt) → trắng. Chỉ gọi tay: hình tô màu nhạt cũng bị xoá."""
    from PIL import Image, ImageFilter, ImageChops as X
    im = Image.open(duong).convert('RGB')
    r, g, b = im.split()
    lon, be = X.lighter(X.lighter(r, g), b), X.darker(X.darker(r, g), b)
    mat = X.darker(X.darker(lon.point(lambda v: 255 * (v >= 225)), be.point(lambda v: 255 * (v >= 150))),
                   X.subtract(lon, be).point(lambda v: 255 * (v >= 8)))
    mat = X.lighter(mat, X.darker(mat.filter(ImageFilter.MaxFilter(5)), be.point(lambda v: 255 * (v >= 225))))    # cả viền nhoè
    im.paste((255, 255, 255), mask=mat)
    im.save(duong, dpi=(216, 216))
    return mat.histogram()[255]


def ghep_moc(nhap: list, moc: list) -> list:
    """Gán phần + trang THẬT cho câu nháp theo thứ tự đọc (số câu khớp mốc kế tiếp). Câu nháp không có mốc nào khớp
    (phiếu tô, bảng đáp án bị đọc thành câu) → bỏ."""
    ra, i = [], 0
    for c in nhap:
        j = next((k for k in range(i, len(moc)) if moc[k]['so'] == c['so']), None)
        if j is None or (j - i > 3 and not C.nfc(c['de']).strip()):
            continue
        ra.append(dict(c, phan=moc[j]['phan'], trang=moc[j]['trang']))
        i = j + 1
    return ra


def _nhap_tu_app(pdf: str, ma: str, thu_muc: str, moc: list) -> list:
    """Bản nháp có hình đúng câu, bằng đường đọc lớp chữ của app (không gọi AI)."""
    import core.importer as imp
    from core.question_kind import regroup
    from core.shared_stem import link_shared_stems
    hinh = os.path.join(thu_muc, 'hinh')
    os.makedirs(hinh, exist_ok=True)
    imp.IMG_DIR = hinh                       # mọi hình ghi vào thư mục việc, không vào kho ảnh của app
    doc = imp.import_pdf(pdf)
    regroup(doc)
    link_shared_stems(doc)
    ten = {}

    def doi(ds):
        ra = []
        for im in ds or []:
            f = im.filename
            if f not in ten:
                m = re.search(r'_p(\d+)_', f)
                goc = f'{ma}_t{int(m.group(1)) + 1 if m else 0}'
                n = sum(1 for v in ten.values() if v.startswith(goc + '_')) + 1
                ten[f] = f'{goc}_h{n}.png'
                try:
                    os.replace(os.path.join(hinh, f), os.path.join(hinh, ten[f]))
                    xen_mep(os.path.join(hinh, ten[f]))
                except OSError:
                    continue
            ra.append(ten[f])
        return ra

    loai = {'trac_nghiem_lua_chon': 'trac_nghiem', 'dung_sai': 'dung_sai', 'tra_loi_ngan': 'tra_loi_ngan', 'tu_luan': 'tu_luan'}
    ra = []
    for sec in doc.sections:
        for q in sec.questions:
            lo = loai.get(sec.type) or ('trac_nghiem' if q.options else 'dung_sai' if len(q.sub_items) >= 3 else 'tra_loi_ngan')
            c = {'phan': '', 'so': q.number, 'trang': 0, 'loai': lo, 'de': q.text}
            if q.options:
                c['phuong_an'] = list(q.options)
            if q.sub_items:
                c['y'] = list(q.sub_items)
            if q.images:
                c['hinh'] = doi(q.images)
            if any(q.option_images or []):
                c['hinh_phuong_an'] = [doi(x) for x in q.option_images]
            if q.group_id:
                c['nhom'] = q.group_id
                if q.shared_context:
                    c['du_lieu_chung'] = q.shared_context
                if q.shared_images:
                    c['hinh_chung'] = doi(q.shared_images)
            ra.append(c)
    return ghep_moc(ra, moc)


def doc_mot(pdf: str, ma: str, viec: str, dpi: int, co_app: bool) -> dict:
    import fitz
    thu_muc = os.path.join(viec, ma)
    os.makedirs(thu_muc, exist_ok=True)
    trang, scan = [], []
    with fitz.open(pdf) as d:
        if d.needs_pass:
            raise SystemExit(f'{pdf}: file có mật khẩu mở — Thầy lưu lại bản không mật khẩu')
        for i, p in enumerate(d, 1):
            p.get_pixmap(dpi=dpi).save(os.path.join(thu_muc, f'trang-{i}.png'))
            trang.append(C.nfc(p.get_text()))
            if len(re.sub(r'\W+', '', trang[-1])) < 80 and any(
                    fitz.Rect(x['bbox']).get_area() > 0.25 * p.rect.get_area() for x in p.get_image_info()):
                scan.append(i)              # ít chữ mà có ảnh lớn = trang scan; ít chữ, không ảnh = trang trắng
    C.ghi_chu(os.path.join(thu_muc, 'chu.txt'), '\n'.join(f'===== TRANG {i} =====\n{t}' for i, t in enumerate(trang, 1)))
    moc = moc_cau(trang)
    C.ghi_json(os.path.join(thu_muc, 'doi-chieu.json'), {'so_trang': len(trang), 'trang_scan': scan, 'moc': moc})
    nhap, loi = [], ''
    if co_app:
        try:
            nhap = _nhap_tu_app(pdf, ma, thu_muc, moc)
        except Exception as e:                      # nháp chỉ là tiện ích: hỏng thì vẫn đọc bằng ảnh trang
            loi = f'{type(e).__name__}: {e}'
        C.ghi_json(os.path.join(thu_muc, 'nhap.json'), {'nguon': ma, 'cau': nhap})
    dem = {}
    for x in moc:
        dem[x['phan']] = dem.get(x['phan'], 0) + 1
    print(f'{ma}: {os.path.basename(pdf)} — {len(trang)} trang, lớp chữ có {len(moc)} câu '
          f'({" + ".join(f"{k}: {v}" for k, v in dem.items()) or "không nhận được"})')
    if scan:
        print(f'   ! trang không có lớp chữ (bản scan): {scan} — không đối chiếu được số câu, phải đếm trên ảnh trang')
    for p in dem:
        so = [x['so'] for x in moc if x['phan'] == p]
        hut = sorted(set(range(1, max(so) + 1)) - set(so))
        if hut:
            print(f'   ! phần {p} hở số {hut}: nhìn ảnh trang xem đề nhảy số hay lớp chữ rơi câu')
    if co_app:
        print('   bản nháp: ' + (f'lỗi {loi}' if loi else f'{len(nhap)} câu, '
              f'{sum(len(c.get("hinh", [])) + sum(map(len, c.get("hinh_phuong_an", []))) + len(c.get("hinh_chung", [])) for c in nhap)} hình'))
    return {'ma': ma, 'file': os.path.basename(pdf), 'duong_dan': os.path.abspath(pdf), 'so_trang': len(trang)}


def cat_tay(viec, ma, trang, x0, y0, x1, y1, ten=None) -> str:
    import fitz
    ng = next((n for n in C.doc_json(os.path.join(viec, 'nguon.json'), []) if n['ma'] == ma), None)
    if not ng:
        raise SystemExit(f'Không có nguồn {ma} trong nguon.json')
    if not (0 <= x0 < x1 <= 100 and 0 <= y0 < y1 <= 100):
        raise SystemExit('Toạ độ tính theo % trang: 0 ≤ x0 < x1 ≤ 100, 0 ≤ y0 < y1 ≤ 100')
    hinh = os.path.join(viec, ma, 'hinh')
    os.makedirs(hinh, exist_ok=True)
    n = 1
    while not ten and os.path.exists(os.path.join(hinh, f'{ma}_t{trang}_c{n}.png')):
        n += 1
    ten = ten or f'{ma}_t{trang}_c{n}.png'
    with fitz.open(ng['duong_dan']) as d:
        p = d[trang - 1]
        W, H = p.rect.width, p.rect.height
        p.get_pixmap(dpi=216, clip=fitz.Rect(x0 * W / 100, y0 * H / 100, x1 * W / 100, y1 * H / 100)).save(os.path.join(hinh, ten))
    xen_mep(os.path.join(hinh, ten))
    print(f'Đã cắt {ten} → {hinh}')
    return ten


def xoa_vung(viec, ten, x0, y0, x1, y1) -> str:
    """Tô trắng một vùng của hình (rác in sẵn trong PDF nguồn). Toạ độ tính theo % của HÌNH."""
    from PIL import Image
    p = os.path.join(viec, ten.split('_')[0], 'hinh', ten)
    if not (0 <= x0 < x1 <= 100 and 0 <= y0 < y1 <= 100):
        raise SystemExit('Toạ độ tính theo % của hình: 0 ≤ x0 < x1 ≤ 100, 0 ≤ y0 < y1 ≤ 100')
    im = Image.open(p).convert('RGB')
    W, H = im.size
    im.paste((255, 255, 255), (round(x0 * W / 100), round(y0 * H / 100), round(x1 * W / 100), round(y1 * H / 100)))
    im.save(p, dpi=(216, 216))
    print(f'Đã tô trắng một vùng của {ten} — nhìn lại hình: {p}')
    return p


def main(argv=None) -> int:
    C.utf8()
    ap = argparse.ArgumentParser(description='Mở PDF nguồn')
    ap.add_argument('pdf', nargs='*')
    ap.add_argument('-o', '--viec')
    ap.add_argument('--dpi', type=int, default=130)
    ap.add_argument('--cat', action='store_true')
    ap.add_argument('--tay', action='store_true')
    ap.add_argument('--xoa', action='store_true')
    ap.add_argument('--ten')
    a = ap.parse_args(argv)
    if a.cat:
        if len(a.pdf) != 7:
            ap.error('--cat cần: <thư mục việc> <nguồn> <trang> <x0> <y0> <x1> <y1>')
        cat_tay(a.pdf[0], a.pdf[1], int(a.pdf[2]), *map(float, a.pdf[3:]), ten=a.ten)
        return 0
    if a.xoa:
        if len(a.pdf) != 6:
            ap.error('--xoa cần: <thư mục việc> <tên hình> <x0> <y0> <x1> <y1>')
        xoa_vung(a.pdf[0], a.pdf[1], *map(float, a.pdf[2:]))
        return 0
    if a.tay:
        for t in a.pdf[1:]:
            p = os.path.join(a.pdf[0], t.split('_')[0], 'hinh', t)
            print(f'{t}: xoá {tay_chim(p)} điểm ảnh màu nhạt, {"có" if xen_mep(p) else "không"} xén mép — nhìn lại hình: {p}')
        return 0
    if not a.pdf or not a.viec:
        ap.error('cần ít nhất một file PDF và -o <thư mục việc>')
    thieu = [p for p in a.pdf if not os.path.isfile(p)]
    if thieu:
        print('Không thấy file: ' + ', '.join(thieu))
        return 2
    app = C.nap_app()
    print(f'Bộ quy tắc cắt hình: {"của app (" + app + ")" if app else "không có app — cắt hình bằng --cat"}')
    ds = C.doc_json(os.path.join(a.viec, 'nguon.json'), [])
    for p in a.pdf:
        cu = next((n for n in ds if os.path.normcase(n['duong_dan']) == os.path.normcase(os.path.abspath(p))), None)
        so = [int(n['ma'][1:]) for n in ds if re.match(r'^N\d+$', n['ma'])]
        moi = doc_mot(p, cu['ma'] if cu else f'N{max(so, default=0) + 1}', a.viec, a.dpi, bool(app))
        if cu:
            cu.update(moi)
        else:
            ds.append(moi)
        C.ghi_json(os.path.join(a.viec, 'nguon.json'), ds)
    return 0


if __name__ == '__main__':
    sys.exit(main())
