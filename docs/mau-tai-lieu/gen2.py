# -*- coding: utf-8 -*-
"""Bản 2: thêm phần LÝ THUYẾT (có ví dụ lồng bên trong), lề trái/phải 1 cm, trên/dưới 0,5 cm, tên "Lớp lý Thầy Tài"."""
import os, sys, json
from gen import (QS, Q, X, de, lam_bai, logo_chim, ho_ten, dc, preview, ROOT, PREV, LOGO, SLOGAN,
                 NAVY, MUTED, LINE, INK, TINT, AZ, AZT, AMB, AMBT, N100, SOFT, FONT)

TEN = "Lớp lý Thầy Tài"
LE = "19px 38px 19px 38px"   # trên/dưới 0,5 cm · trái/phải 1 cm

F1 = f"{X} = <i>A</i>cos(<i>ωt</i> + <i>φ</i>)"
F2a = "<i>T</i> = 2π/<i>ω</i> = Δ<i>t</i>/<i>N</i>"
F2b = "<i>f</i> = 1/<i>T</i> = <i>ω</i>/2π"
F3a = "<i>v</i><sub>max</sub> = <i>ωA</i>"
F3b = "<i>a</i><sub>max</sub> = <i>ω</i><sup>2</sup><i>A</i>"
LT = [
  ("1", "Phương trình dao động điều hoà", [F1],
   "trong đó <i>x</i> là li độ; <i>A</i> là biên độ (<i>A</i> &gt; 0); <i>ω</i> là tần số góc (rad/s); (<i>ωt</i> + <i>φ</i>) là pha dao động ở thời điểm <i>t</i>; <i>φ</i> là pha ban đầu (rad)."),
  ("2", "Chu kì, tần số", [F2a, F2b],
   "với <i>N</i> là số dao động toàn phần vật thực hiện trong thời gian Δ<i>t</i>; <i>T</i> đo bằng giây (s), <i>f</i> đo bằng héc (Hz)."),
  ("3", "Tốc độ và gia tốc cực đại", [F3a, F3b],
   "Tốc độ cực đại khi vật qua vị trí cân bằng; gia tốc có độ lớn cực đại ở hai biên. Chiều dài quỹ đạo <i>L</i> = 2<i>A</i>."),
]
PP = (f"So sánh phương trình đã cho với {F1} để đọc <i>A</i>, <i>ω</i>, <i>φ</i>, rồi dùng các công thức ở mục I.")
TEN_DANG = "Đọc các đại lượng từ phương trình dao động"


def chip(f):
    return f'<span style="background: {TINT}; padding: 0 8px; white-space: nowrap">{f}</span>'

def muc(so, ten, cts, gc):
    return (f'<div style="text-align: justify"><b style="color: {NAVY}">{so}. {ten}:</b> '
            + "&nbsp; ".join(chip(c) for c in cts) + f' {gc}</div>')

def root(body, gap=8):
    return (f'<div style="width: 794px; height: 1123px; box-sizing: border-box; position: relative; overflow: hidden; background: var(--htt-white); '
            f'padding: {LE}; font-family: {FONT}; font-size: 16px; line-height: 1.3; color: {INK}">'
            + logo_chim() +
            f'<div style="position: relative; height: 100%; display: flex; flex-direction: column; gap: {gap}px">{body}</div></div>')

def chan_trang(trang="1", kieu="A"):
    vien = NAVY if kieu == "B" else LINE
    return (f'<div style="margin-top: auto; border-top: 1px solid {vien}; padding-top: 4px; display: flex; justify-content: space-between; align-items: baseline; gap: 12px; font-size: 13px; color: {MUTED}">'
            f'<div><b style="color: {NAVY}">{TEN}</b> · Zalo 0929144013</div>'
            f'<div style="font-style: italic">{SLOGAN}</div><div style="color: {INK}">Trang <b>{trang}</b></div></div>')

def h2(text, style):
    return f'<h2 style="margin: 0; font-size: 17px; line-height: 1.25; font-weight: 700; color: {NAVY}; {style}">{text}</h2>'


# ---------- A — một cột, kẻ mảnh ----------
def phuong_an_a(gv, ids):
    dau = (f'<div style="display: flex; align-items: center; gap: 10px; border-bottom: 2px solid {NAVY}; padding-bottom: 5px">'
           f'<img src="{LOGO}" alt="Logo {TEN}" style="width: 42px; height: auto">'
           f'<div style="flex: 1 1 0; min-width: 0"><div style="font-size: 17px; font-weight: 700; letter-spacing: 0.04em; color: {NAVY}">{TEN.upper()}</div>'
           '</div>'
           f'<div style="text-align: right"><div style="font-size: 15px; font-weight: 700; letter-spacing: 0.04em; color: {NAVY}">VẬT LÍ 11</div>'
           '</div></div>')
    tieu_de = (f'<h1 style="margin: 0; text-align: center; font-size: 19px; line-height: 1.2; font-weight: 700; color: {NAVY}">CHỦ ĐỀ 2. PHƯƠNG TRÌNH DAO ĐỘNG ĐIỀU HOÀ</h1>'
               + (ho_ten() if not gv else f'<div style="text-align: center; font-size: 15px; color: {MUTED}">Bản giáo viên — có lời giải</div>'))
    def sec(so, ten):
        return (f'<div style="display: flex; align-items: baseline; gap: 8px; border-bottom: 1px solid {NAVY}; padding-bottom: 2px">'
                f'<span style="background: {NAVY}; color: var(--htt-white); font-size: 14px; font-weight: 700; padding: 1px 8px">{so}</span>'
                + h2(ten, "letter-spacing: 0.03em") + '</div>')
    vd = (f'<div style="border-left: 3px solid {AMB}; padding-left: 10px; display: flex; flex-direction: column; gap: 3px">{de(Q["vd1"], gv)}{lam_bai(Q["vd1"], gv, vien=False)}</div>')
    lt = muc(*LT[0]) + muc(*LT[1]) + vd + muc(*LT[2])
    dang = f'<div style="font-size: 17px; font-weight: 700; color: {NAVY}"><span style="color: {AZT}">Dạng 1.</span> {TEN_DANG}</div>'
    pp = f'<div style="background: {TINT}; border-left: 3px solid {AZ}; padding: 3px 10px; text-align: justify"><b style="color: {AZT}">Phương pháp.</b> {PP}</div>'
    cau = ('<div style="display: flex; flex-direction: column; gap: 4px">'
           + "".join(f'<div style="display: flex; flex-direction: column; gap: 3px">{de(Q[i], gv)}{lam_bai(Q[i], gv)}</div>' for i in ids) + '</div>')
    return root(dau + tieu_de + sec("I", "LÝ THUYẾT") + lt + sec("II", "BÀI TẬP") + dang + pp + cau + chan_trang("1", "A"), gap=7)


# ---------- B — hai cột ----------
def phuong_an_b(gv, ids):
    cham = f"border-bottom: 1.5px dotted {MUTED}"
    ten = (f'<div style="width: 210px; flex: none; display: flex; flex-direction: column; gap: 5px; font-size: 15px">'
           f'<div style="display: flex; gap: 6px; align-items: baseline"><span>Họ tên:</span><span style="flex: 1 1 0; {cham}">&nbsp;</span></div>'
           f'<div style="display: flex; gap: 6px; align-items: baseline"><span>Lớp:</span><span style="flex: 1 1 0; {cham}">&nbsp;</span></div></div>')
    if gv:
        ten = f'<div style="flex: none; border: 1px solid {NAVY}; color: {NAVY}; font-size: 14px; font-weight: 700; letter-spacing: 0.04em; padding: 3px 10px">BẢN GIÁO VIÊN</div>'
    dau = (f'<div style="display: flex; align-items: center; gap: 12px; border-bottom: 2px solid {NAVY}; padding-bottom: 6px">'
           f'<img src="{LOGO}" alt="Logo {TEN}" style="width: 50px; height: auto">'
           f'<div style="flex: 1 1 0; min-width: 0"><div style="font-size: 13px; font-weight: 700; letter-spacing: 0.06em; color: {AZT}">{TEN.upper()} · VẬT LÍ 11</div>'
           f'<h1 style="margin: 0; font-size: 23px; line-height: 1.15; font-weight: 700; color: {NAVY}">Phương trình dao động điều hoà</h1></div>{ten}</div>'
           f'<div style="width: 72px; height: 4px; background: {AMB}; margin-top: -8px"></div>')
    def dai(text):
        return h2(text, f"background: {N100}; border-left: 4px solid {NAVY}; padding: 3px 10px")
    o = ""
    for k, (so, t, cts, gc) in enumerate(LT):
        vien = f"border-left: 1px solid {LINE}; padding-left: 12px; " if k else ""
        cs = "".join(f'<div style="background: {TINT}; padding: 1px 8px; text-align: center">{c}</div>' for c in cts)
        o += (f'<div style="{vien}display: flex; flex-direction: column; gap: 3px"><b style="color: {NAVY}">{so}. {t}</b>{cs}'
              f'<div style="font-size: 15px">{gc[0].upper() + gc[1:]}</div></div>')
    luoi = f'<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); column-gap: 12px">{o}</div>'
    vd = (f'<div style="border-top: 1px solid {LINE}; padding-top: 5px; display: flex; flex-direction: column; gap: 3px">{de(Q["vd1"], gv)}{lam_bai(Q["vd1"], gv, vien=False)}</div>')
    lt = (f'<div style="border: 1px solid {LINE}; background: var(--htt-white)">' + dai("I. LÝ THUYẾT")
          + f'<div style="padding: 6px 10px 8px; display: flex; flex-direction: column; gap: 6px">{luoi}{vd}</div></div>')
    pp = f'<div style="text-align: justify"><b style="color: {AZT}">Phương pháp.</b> {PP}</div>'
    def mot_cau(i):
        q = Q[i]
        d = f'<div style="break-inside: avoid; display: flex; flex-direction: column; gap: 3px">{de(q, gv)}</div>'
        if gv:
            lb = f'<div style="break-inside: avoid; margin-top: 3px">{lam_bai(q, gv)}</div>'
        else:
            lb = f'<div style="height: 26px; border-bottom: 1.5px dotted {MUTED}"></div>' * q.get("dong", 0)
        return d + lb
    cau = '<div style="height: 4px"></div>'.join(mot_cau(i) for i in ids)
    cot = f'<div data-cot style="flex: 1 1 0; min-height: 0; column-count: 2; column-gap: 24px; column-rule: 1px solid {LINE}; column-fill: auto">{cau}</div>'
    return root(dau + lt + dai(f"II. BÀI TẬP · Dạng 1. {TEN_DANG}") + pp + cot + chan_trang("1", "B"))


# ---------- C — đề bên trái, bài làm bên phải ----------
def phuong_an_c(gv, ids):
    dau = (f'<div style="display: flex; align-items: center; gap: 12px; background: {NAVY}; color: var(--htt-white); padding: 7px 14px 7px 7px">'
           f'<div style="flex: none; background: var(--htt-white); padding: 4px; display: flex"><img src="{LOGO}" alt="Logo {TEN}" style="width: 42px; height: auto"></div>'
           f'<div style="flex: 1 1 0; min-width: 0"><div style="font-size: 13px; font-weight: 700; letter-spacing: 0.06em; color: {SOFT}">VẬT LÍ 11</div>'
           f'<h1 style="margin: 0; font-size: 20px; line-height: 1.2; font-weight: 700; color: var(--htt-white)">Chủ đề 2. Phương trình dao động điều hoà</h1></div>'
           f'<div style="text-align: right; flex: none"><div style="font-size: 17px; font-weight: 700">{TEN}</div></div></div>')
    phu = ho_ten() if not gv else f'<div style="font-size: 15px; color: {MUTED}">Bản giáo viên — có lời giải</div>'
    def sec(text):
        return (f'<div style="display: flex; align-items: center; gap: 8px"><span style="width: 10px; height: 10px; background: {AMB}; flex: none"></span>'
                + h2(text, "") + '</div>')
    luoi = "display: grid; grid-template-columns: minmax(0, 1.22fr) minmax(0, 1fr); column-gap: 14px"
    def hang(i, tren=False):
        t = f"border-top: 1px solid {LINE}; " if tren else ""
        return (f'<div style="{luoi}; {t}border-bottom: 1px solid {LINE}; padding: 2px 0 2px">'
                f'<div style="display: flex; flex-direction: column; gap: 3px">{de(Q[i], gv)}</div>'
                f'<div style="border-left: 1px solid {LINE}; padding-left: 14px">{lam_bai(Q[i], gv, vien=False)}</div></div>')
    lt = muc(*LT[0]) + muc(*LT[1]) + hang("vd1", tren=True) + muc(*LT[2])
    pp = f'<div style="background: {TINT}; padding: 3px 10px; text-align: justify"><b style="color: {AZT}">Phương pháp.</b> {PP}</div>'
    nhan_cot = (f'<div style="{luoi}; border-bottom: 1.5px solid {NAVY}; padding-bottom: 2px; font-size: 13px; font-weight: 700; letter-spacing: 0.06em; color: {NAVY}">'
                f'<div>ĐỀ BÀI</div><div style="padding-left: 14px">{"LỜI GIẢI" if gv else "BÀI LÀM"}</div></div>')
    than = f'<div style="display: flex; flex-direction: column">{nhan_cot}{"".join(hang(i) for i in ids)}</div>'
    return root(dau + phu + sec("I. LÝ THUYẾT") + lt + sec(f"II. BÀI TẬP — DẠNG 1. {TEN_DANG.upper()}") + pp + than + chan_trang("1", "A"), gap=7)


PA = [
  ("Main", "A", False, phuong_an_a, "A · Bản học sinh"),
  ("A-GV", "A", True, phuong_an_a, "A · Bản giáo viên"),
  ("B-HS", "B", False, phuong_an_b, "B · Bản học sinh"),
  ("B-GV", "B", True, phuong_an_b, "B · Bản giáo viên"),
  ("C-HS", "C", False, phuong_an_c, "C · Bản học sinh"),
  ("C-GV", "C", True, phuong_an_c, "C · Bản giáo viên"),
]

if __name__ == "__main__":
    css_dir, logo_path = sys.argv[1], sys.argv[2]
    CAU = json.loads(sys.argv[3])
    for name, pa, gv, fn, title in PA:
        for k, i in enumerate(CAU[pa], 1):
            Q[i]["nhan"] = f"Câu {k}."
        body = fn(gv, CAU[pa])
        open(os.path.join(ROOT, name + ".dc.html"), "w", encoding="utf-8", newline="\n").write(dc(title, body))
        open(os.path.join(PREV, name + ".html"), "w", encoding="utf-8").write(preview(title, body, css_dir, logo_path))
        if not gv:
            open(os.path.join(PREV, name + "-xam.html"), "w", encoding="utf-8").write(preview(title, body, css_dir, logo_path, xam=True))
