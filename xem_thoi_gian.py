# -*- coding: utf-8 -*-
"""
Xem nhật ký thời gian PDF → Word (data/p2w_thoi_gian.jsonl).

    python xem_thoi_gian.py            10 lần chuyển gần nhất
    python xem_thoi_gian.py 30         30 lần gần nhất
    python xem_thoi_gian.py --trang    kèm từng trang của lần chuyển MỚI NHẤT

Đọc thế nào:
  • "đọc trang" lớn  → AI trả chậm hoặc phải đọc lại nhiều (xem cột "đọc lại" và lý do).
  • "phân loại" / "gắn hình" lớn → khâu xử lý PDF trên máy (không phải AI).
  • "khởi động ODL" lớn → máy chủ đọc trang chữ (Java) đang nguội, phải chờ nó bật. Chỉ có
    khi tài liệu THẬT SỰ có trang đi ODL (đề toàn trang AI không còn chờ — 24/12/2026).
  • "đệm" = trang dùng lại kết quả lần trước, không gọi AI.
"""
import sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')
from core import nhat_ky_p2w as nk          # noqa: E402

BUOC = [('go_ma_hoa', 'gỡ khoá'), ('khoi_dong_odl', 'khởi động ODL'), ('phan_loai', 'phân loại'), ('doc_trang', 'đọc trang'),
        ('gan_hinh', 'gắn hình'), ('dung_word', 'dựng Word'), ('soat', 'soát')]


def _mot_lan(r: dict, chi_tiet: bool) -> None:
    tr = r.get('trang_doc') or []
    ai = [t for t in tr if t.get('nguon') == 'ai']
    dem_ = sum(1 for t in tr if t.get('nguon') == 'dem')
    lai = sum(max(0, len(t.get('lan') or []) - 1) for t in ai)
    print(f"\n{r.get('luc', '?')} · {r.get('file', '?')} · trang {r.get('trang') or 'tất cả'}"
          f" · {r.get('cach', '?')} · TỔNG {r.get('tong_s', '?')} s"
          + (f" · LỖI: {r['loi']}" if r.get('loi') else ''))
    b = r.get('buoc') or {}
    print('   ' + ' · '.join(f"{ten} {b[k]:.1f} s" for k, ten in BUOC if b.get(k)))
    if (r.get('cho') or {}).get('khoi_dong_odl'):
        print(f"   trong lúc đọc trang: dải trang chữ chờ máy chủ ODL bật {r['cho']['khoi_dong_odl']:.1f} s")
    line = f"   trang: {len(ai)} qua AI, {dem_} đệm"
    if ai:
        s = sorted(t['s'] for t in ai)
        line += (f" · mỗi trang AI: giữa {s[len(s) // 2]:.0f} s, chậm nhất {s[-1]:.0f} s"
                 f" (trang {max(ai, key=lambda t: t['s'])['trang']})")
    if lai:
        line += f" · đọc lại {lai} lần"
    if (r.get('dem') or {}).get('gui_lai'):
        line += f" · gửi thêm vì AI chậm {r['dem']['gui_lai']} lần"
    print(line)
    ly_do = Counter()
    for t in ai:
        for lan in (t.get('lan') or [])[:-1]:
            ly_do[str(lan.get('kq', '?'))[:60]] += 1
        if t.get('ket') in ('ngo', 'hong'):
            ly_do[f"[{t['ket']}] {str(t.get('ghi_chu', ''))[:60]}"] += 1
    for ld, c in ly_do.most_common(6):
        print(f"      {c} × {ld}")
    if chi_tiet:
        for t in tr:
            lan = ' → '.join(f"{x.get('model', '?')} {x.get('s', 0):.0f}s [{x.get('kq', '')}]"
                             for x in (t.get('lan') or []))
            print(f"      trang {t['trang']:>4}: {t['s']:>6.1f} s  {t.get('nguon', ''):4}"
                  f" {t.get('ket', ''):5} {lan}")


def main() -> None:
    args = [a for a in sys.argv[1:]]
    chi_tiet = '--trang' in args
    so = next((int(a) for a in args if a.isdigit()), 10)
    recs = nk.doc_nhat_ky(so)
    if not recs:
        print('Chưa có nhật ký (', nk.LOG_PATH, ') — chuyển một file PDF → Word rồi xem lại.')
        return
    for i, r in enumerate(recs):
        _mot_lan(r, chi_tiet and i == len(recs) - 1)


if __name__ == '__main__':
    main()
