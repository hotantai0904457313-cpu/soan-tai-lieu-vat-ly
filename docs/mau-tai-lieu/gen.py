# -*- coding: utf-8 -*-
"""Sinh 3 phương án mẫu A4 (bản HS + bản GV) cho canvas Claude Design + bản xem thử cục bộ."""
import os, json, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "root", "project")
PREV = os.path.join(HERE, "preview")
os.makedirs(ROOT, exist_ok=True)
os.makedirs(PREV, exist_ok=True)

LOGO = "/_blob/19a4a0b67560dd803be81b48daee06b5"
NAVY = "var(--htt-navy-700)"; MUTED = "var(--htt-muted)"; LINE = "var(--htt-line)"
INK = "var(--htt-ink)"; TINT = "var(--htt-accent-tint)"; AZ = "var(--htt-azure-500)"
AZT = "var(--htt-azure-600)"; AMB = "var(--htt-amber-500)"; AMBT = "var(--htt-amber-700)"
N100 = "var(--htt-navy-100)"; SOFT = "var(--htt-on-navy-soft)"
FONT = "'Times New Roman',Times,serif"
SLOGAN = "Kỷ luật sẽ đưa bạn đến nơi mà động lực không có làm được."
DONG_CAO = 26  # px — khổ một dòng chấm (≈ 6,9 mm)

X = "<i>x</i>"
def cos(a, arg): return f"{X} = {a}cos({arg})"

QS = [
  dict(id="vd1", nhan="Ví dụ 1.", vd=True, dong=3,
       de=f"Một vật dao động điều hoà theo phương trình {cos('5', '4π<i>t</i> + π/3')} (cm), <i>t</i> tính bằng giây. Xác định biên độ, chu kì và pha ban đầu của dao động.",
       giai="<i>A</i> = 5 cm; <i>ω</i> = 4π rad/s ⇒ <i>T</i> = 2π/<i>ω</i> = 0,5 s; <i>φ</i> = π/3 rad."),
  dict(id="q1", nhan="Câu 1.", dong=0, cot=4, dung="B",
       de=f"Một vật dao động điều hoà với phương trình {cos('4', '2π<i>t</i>')} (cm). Biên độ dao động của vật là",
       opts=["2 cm.", "4 cm.", "8 cm.", "2π cm."],
       giai=f"So với {X} = <i>A</i>cos(<i>ωt</i> + <i>φ</i>): <i>A</i> = 4 cm. Chọn <b>B</b>."),
  dict(id="q2", nhan="Câu 2.", dong=2, cot=4, dung="B",
       de=f"Chu kì của dao động {cos('6', '5π<i>t</i> + π/6')} (cm), <i>t</i> tính bằng giây, là",
       opts=["0,2 s.", "0,4 s.", "2,5 s.", "5 s."],
       giai="<i>ω</i> = 5π rad/s ⇒ <i>T</i> = 2π/<i>ω</i> = 0,4 s. Chọn <b>B</b>."),
  dict(id="q3", nhan="Câu 3.", dong=2, cot=2, dung="C",
       de=f"Một vật dao động điều hoà theo phương trình {cos('8', '10<i>t</i>')} (cm), <i>t</i> tính bằng giây. Tốc độ cực đại của vật là",
       opts=["0,8 cm/s.", "8 cm/s.", "80 cm/s.", "800 cm/s."],
       giai="<i>v</i><sub>max</sub> = <i>ωA</i> = 10 · 8 = 80 cm/s. Chọn <b>C</b>."),
  dict(id="q4", nhan="Câu 4.", dong=3,
       de=f"Một vật dao động điều hoà theo phương trình {cos('10', '2π<i>t</i> − π/2')} (cm), <i>t</i> tính bằng giây.",
       ds=[("a", "Biên độ dao động là 10 cm.", True),
           ("b", "Tần số dao động là 2 Hz.", False),
           ("c", "Tại <i>t</i> = 0 vật đi qua vị trí cân bằng.", True),
           ("d", "Gia tốc cực đại của vật xấp xỉ 3,9 m/s<sup>2</sup>.", True)],
       giai="b) <i>f</i> = <i>ω</i>/2π = 1 Hz. c) <i>x</i>(0) = 10cos(−π/2) = 0. d) <i>a</i><sub>max</sub> = <i>ω</i><sup>2</sup><i>A</i> = (2π)<sup>2</sup> · 0,1 ≈ 3,9 m/s<sup>2</sup>."),
  dict(id="q5", nhan="Câu 5.", dong=2, tln="2,5",
       de=f"Một vật dao động điều hoà theo phương trình {cos('4', '5π<i>t</i>')} (cm), <i>t</i> tính bằng giây. Trong 1 s vật thực hiện được bao nhiêu dao động toàn phần?",
       giai="<i>f</i> = <i>ω</i>/2π = 5π/2π = 2,5 Hz ⇒ trong 1 s vật thực hiện 2,5 dao động."),
  dict(id="q6", nhan="Câu 6.", dong=5,
       de="Một vật dao động điều hoà trên quỹ đạo dài 12 cm và thực hiện 20 dao động toàn phần trong 10 s. Lúc <i>t</i> = 0 vật ở biên dương. Viết phương trình dao động của vật.",
       giai=f"<i>A</i> = 12/2 = 6 cm; <i>T</i> = 10/20 = 0,5 s ⇒ <i>ω</i> = 2π/<i>T</i> = 4π rad/s. Lúc <i>t</i> = 0: <i>x</i> = <i>A</i> ⇒ <i>φ</i> = 0. Vậy {cos('6', '4π<i>t</i>')} (cm)."),
  dict(id="q7", nhan="Câu 7.", dong=1, cot=2, dung="B",
       de=f"Pha ban đầu của dao động {cos('3', 'π<i>t</i> − π/4')} (cm) là",
       opts=["π/4 rad.", "−π/4 rad.", "π rad.", "3 rad."],
       giai="<i>φ</i> = −π/4 rad. Chọn <b>B</b>."),
  dict(id="q8", nhan="Câu 8.", dong=2, tln="8",
       de=f"Một vật dao động điều hoà theo phương trình {cos('5', '4π<i>t</i>')} (cm), <i>t</i> tính bằng giây. Lấy π<sup>2</sup> = 10. Gia tốc cực đại của vật bằng bao nhiêu m/s<sup>2</sup>?",
       giai="<i>a</i><sub>max</sub> = <i>ω</i><sup>2</sup><i>A</i> = (4π)<sup>2</sup> · 0,05 = 16 · 10 · 0,05 = 8 m/s<sup>2</sup>."),
  dict(id="q9", nhan="Câu 9.", dong=2, cot=2, dung="C",
       de="Một vật dao động điều hoà với chu kì 0,5 s và biên độ 4 cm. Tốc độ cực đại của vật xấp xỉ",
       opts=["8,0 cm/s.", "25,1 cm/s.", "50,3 cm/s.", "100,5 cm/s."],
       giai="<i>ω</i> = 2π/<i>T</i> = 4π rad/s ⇒ <i>v</i><sub>max</sub> = <i>ωA</i> = 16π ≈ 50,3 cm/s. Chọn <b>C</b>."),
]
Q = {q["id"]: q for q in QS}

PP = (f"So sánh phương trình đã cho với {X} = <i>A</i>cos(<i>ωt</i> + <i>φ</i>) để đọc biên độ <i>A</i>, tần số góc <i>ω</i> và pha ban đầu <i>φ</i>. "
      "Khi đó <i>T</i> = 2π/<i>ω</i>; <i>f</i> = <i>ω</i>/2π; <i>v</i><sub>max</sub> = <i>ωA</i>; <i>a</i><sub>max</sub> = <i>ω</i><sup>2</sup><i>A</i>.")


# ---------- mảnh dùng chung ----------
def o_vuong(w=11):
    return f'<span style="display: inline-block; width: {w}px; height: {w}px; border: 1px solid {MUTED}; vertical-align: -1px"></span>'

def de(q, gv, cot=None):
    mau = AMBT if q.get("vd") else NAVY
    h = f'<div style="text-align: justify"><b style="color: {mau}">{q["nhan"]}</b> {q["de"]}</div>'
    if q.get("opts"):
        n = cot or q.get("cot", 4)
        cells = ""
        for k, t in zip("ABCD", q["opts"]):
            if gv and k == q["dung"]:
                cells += f'<div><b style="text-decoration: underline; color: {NAVY}">{k}.</b> <b>{t}</b></div>'
            else:
                cells += f'<div><b>{k}.</b> {t}</div>'
        h += f'<div style="display: grid; grid-template-columns: repeat({n}, minmax(0, 1fr)); gap: 2px 12px; padding-left: 12px">{cells}</div>'
    if q.get("ds"):
        rows = ""
        for k, t, dung in q["ds"]:
            if gv:
                m = f'<b style="flex: none; color: {NAVY}">{"Đúng" if dung else "Sai"}</b>'
            else:
                m = f'<div style="flex: none; font-size: 13px; color: {MUTED}; white-space: nowrap">{o_vuong()} Đ&nbsp;&nbsp;&nbsp;{o_vuong()} S</div>'
            rows += f'<div style="display: flex; gap: 8px; align-items: baseline"><div style="flex: 1 1 0; min-width: 0"><b>{k})</b> {t}</div>{m}</div>'
        h += f'<div style="display: flex; flex-direction: column; gap: 2px; padding-left: 12px">{rows}</div>'
    if q.get("tln"):
        if gv:
            h += f'<div style="padding-left: 12px">Đáp án: <b style="color: {NAVY}">{q["tln"]}</b></div>'
        else:
            h += f'<div style="display: flex; align-items: center; gap: 4px; padding-left: 12px"><span style="margin-right: 4px">Đáp án:</span>{o_vuong(20) * 4}</div>'
    return h

def lam_bai(q, gv, vien=True):
    if gv:
        st = f"border-left: 3px solid {NAVY}; padding-left: 10px; " if vien else ""
        return f'<div style="{st}text-align: justify"><b style="color: {NAVY}">Lời giải.</b> {q["giai"]}</div>'
    n = q.get("dong", 0)
    if not n:
        return ""
    d = f'<div style="height: {DONG_CAO}px; border-bottom: 1.5px dotted {MUTED}"></div>'
    return f'<div style="display: flex; flex-direction: column">{d * n}</div>'

def logo_chim():
    return (f'<img src="{LOGO}" alt="" aria-hidden="true" style="position: absolute; left: 50%; top: 54%; width: 440px; '
            'transform: translate(-50%, -50%); opacity: {{doDamLogo}}; pointer-events: none">')

def chan_trang(trang="1", kieu="A"):
    if kieu == "B":
        return (f'<div style="margin-top: auto; border-top: 1px solid {NAVY}; padding-top: 5px; display: flex; justify-content: space-between; align-items: baseline; gap: 12px; font-size: 13px; color: {MUTED}">'
                f'<div><b style="color: {NAVY}">Thầy Hồ Tấn Tài</b> · Vật lí THPT · Zalo 0929144013</div>'
                f'<div style="font-style: italic">{SLOGAN}</div><div style="color: {INK}"><b>{trang}</b></div></div>')
    return (f'<div style="margin-top: auto; border-top: 1px solid {LINE}; padding-top: 5px; display: flex; justify-content: space-between; align-items: baseline; gap: 12px; font-size: 13px; color: {MUTED}">'
            f'<div style="font-style: italic">{SLOGAN}</div><div style="color: {INK}">Trang <b>{trang}</b></div></div>')

def ho_ten():
    cham = f'border-bottom: 1.5px dotted {MUTED}'
    return (f'<div style="display: flex; gap: 8px; align-items: baseline; font-size: 15px"><span>Họ và tên:</span><span style="flex: 3 1 0; {cham}">&nbsp;</span>'
            f'<span>Lớp:</span><span style="flex: 1 1 0; {cham}">&nbsp;</span></div>')

def root(pad, body, gap=9):
    return (f'<div style="width: 794px; height: 1123px; box-sizing: border-box; position: relative; overflow: hidden; background: var(--htt-white); '
            f'padding: {pad}; font-family: {FONT}; font-size: 16px; line-height: 1.3; color: {INK}">'
            + logo_chim() +
            f'<div style="position: relative; height: 100%; display: flex; flex-direction: column; gap: {gap}px">{body}</div></div>')


# ---------- Phương án A — một cột, kẻ mảnh ----------
def phuong_an_a(gv, ids):
    dau = (f'<div style="display: flex; align-items: center; gap: 10px; border-bottom: 2px solid {NAVY}; padding-bottom: 6px">'
           f'<img src="{LOGO}" alt="Logo Thầy Hồ Tấn Tài" style="width: 44px; height: auto">'
           f'<div style="flex: 1 1 0; min-width: 0"><div style="font-size: 15px; font-weight: 700; letter-spacing: 0.04em; color: {NAVY}">THẦY HỒ TẤN TÀI</div>'
           f'<div style="font-size: 13px; color: {MUTED}">Vật lí THPT · Zalo 0929144013</div></div>'
           f'<div style="text-align: right"><div style="font-size: 15px; font-weight: 700; letter-spacing: 0.04em; color: {NAVY}">VẬT LÍ 11</div>'
           f'<div style="font-size: 13px; color: {MUTED}">Chương 1 · Dao động</div></div></div>')
    tieu_de = (f'<h1 style="margin: 2px 0 0; text-align: center; font-size: 19px; line-height: 1.2; font-weight: 700; color: {NAVY}">CHỦ ĐỀ 2. PHƯƠNG TRÌNH DAO ĐỘNG ĐIỀU HOÀ</h1>'
               + (ho_ten() if not gv else f'<div style="text-align: center; font-size: 15px; color: {MUTED}">Bản giáo viên — có lời giải</div>'))
    dang = (f'<div style="display: flex; align-items: baseline; gap: 8px; border-bottom: 1px solid {LINE}; padding-bottom: 3px; margin-top: 2px">'
            f'<span style="background: {NAVY}; color: var(--htt-white); font-size: 14px; font-weight: 700; letter-spacing: 0.04em; padding: 1px 8px">DẠNG 1</span>'
            f'<b style="font-size: 17px; color: {NAVY}">Đọc các đại lượng từ phương trình dao động</b></div>')
    pp = (f'<div style="background: {TINT}; border-left: 3px solid {AZ}; padding: 5px 10px; text-align: justify"><b style="color: {AZT}">Phương pháp.</b> {PP}</div>')
    cau = "".join(f'<div style="display: flex; flex-direction: column; gap: 3px">{de(Q[i], gv)}{lam_bai(Q[i], gv)}</div>' for i in ids)
    return root("38px 45px 30px 57px", dau + tieu_de + dang + pp + cau + chan_trang("1", "A"))


# ---------- Phương án B — hai cột ----------
def phuong_an_b(gv, ids):
    ten = (f'<div style="width: 200px; flex: none; display: flex; flex-direction: column; gap: 6px; font-size: 15px">'
           f'<div style="display: flex; gap: 6px; align-items: baseline"><span>Họ tên:</span><span style="flex: 1 1 0; border-bottom: 1.5px dotted {MUTED}">&nbsp;</span></div>'
           f'<div style="display: flex; gap: 6px; align-items: baseline"><span>Lớp:</span><span style="flex: 1 1 0; border-bottom: 1.5px dotted {MUTED}">&nbsp;</span></div></div>')
    if gv:
        ten = f'<div style="flex: none; border: 1px solid {NAVY}; color: {NAVY}; font-size: 14px; font-weight: 700; letter-spacing: 0.04em; padding: 3px 10px">BẢN GIÁO VIÊN</div>'
    dau = (f'<div style="display: flex; align-items: center; gap: 12px; border-bottom: 2px solid {NAVY}; padding-bottom: 7px">'
           f'<img src="{LOGO}" alt="Logo Thầy Hồ Tấn Tài" style="width: 52px; height: auto">'
           f'<div style="flex: 1 1 0; min-width: 0"><div style="font-size: 13px; font-weight: 700; letter-spacing: 0.06em; color: {AZT}">VẬT LÍ 11 · CHƯƠNG 1. DAO ĐỘNG</div>'
           f'<h1 style="margin: 0; font-size: 23px; line-height: 1.15; font-weight: 700; color: {NAVY}">Phương trình dao động điều hoà</h1></div>{ten}</div>'
           f'<div style="width: 72px; height: 4px; background: {AMB}; margin-top: -9px"></div>')
    dang = (f'<div style="background: {N100}; border-left: 4px solid {NAVY}; padding: 3px 10px; font-size: 17px; font-weight: 700; color: {NAVY}">Dạng 1. Đọc các đại lượng từ phương trình dao động</div>')
    pp = (f'<div style="border: 1px solid {LINE}; padding: 5px 10px; text-align: justify; background: var(--htt-white)"><b style="color: {AZT}">Phương pháp.</b> {PP}</div>')
    cau = "".join(f'<div style="break-inside: avoid; display: flex; flex-direction: column; gap: 3px; padding-bottom: 10px">{de(Q[i], gv)}{lam_bai(Q[i], gv)}</div>' for i in ids)
    cot = (f'<div data-cot style="flex: 1 1 0; min-height: 0; column-count: 2; column-gap: 26px; column-rule: 1px solid {LINE}; column-fill: auto">{cau}</div>')
    return root("38px 42px 30px 53px", dau + dang + pp + cot + chan_trang("1", "B"))


# ---------- Phương án C — đề bên trái, bài làm bên phải ----------
def phuong_an_c(gv, ids):
    dau = (f'<div style="display: flex; align-items: center; gap: 12px; background: {NAVY}; color: var(--htt-white); padding: 8px 14px 8px 8px">'
           f'<div style="flex: none; background: var(--htt-white); padding: 4px; display: flex"><img src="{LOGO}" alt="Logo Thầy Hồ Tấn Tài" style="width: 44px; height: auto"></div>'
           f'<div style="flex: 1 1 0; min-width: 0"><div style="font-size: 13px; font-weight: 700; letter-spacing: 0.06em; color: {SOFT}">VẬT LÍ 11 · CHƯƠNG 1. DAO ĐỘNG</div>'
           f'<h1 style="margin: 0; font-size: 20px; line-height: 1.2; font-weight: 700; color: var(--htt-white)">Chủ đề 2. Phương trình dao động điều hoà</h1></div>'
           f'<div style="text-align: right; flex: none"><div style="font-size: 15px; font-weight: 700">Thầy Hồ Tấn Tài</div><div style="font-size: 13px; color: {SOFT}">Zalo 0929144013</div></div></div>')
    phu = ho_ten() if not gv else f'<div style="font-size: 15px; color: {MUTED}">Bản giáo viên — có lời giải</div>'
    dang = (f'<div style="display: flex; align-items: center; gap: 8px; margin-top: 2px"><span style="width: 10px; height: 10px; background: {AMB}; flex: none"></span>'
            f'<b style="font-size: 17px; color: {NAVY}">DẠNG 1. ĐỌC CÁC ĐẠI LƯỢNG TỪ PHƯƠNG TRÌNH DAO ĐỘNG</b></div>')
    pp = (f'<div style="background: {TINT}; padding: 5px 10px; text-align: justify"><b style="color: {AZT}">Phương pháp.</b> {PP}</div>')
    luoi = "display: grid; grid-template-columns: minmax(0, 1.22fr) minmax(0, 1fr); column-gap: 14px"
    nhan_cot = (f'<div style="{luoi}; border-bottom: 1.5px solid {NAVY}; padding-bottom: 2px; font-size: 13px; font-weight: 700; letter-spacing: 0.06em; color: {NAVY}">'
                f'<div>ĐỀ BÀI</div><div style="padding-left: 14px">{"LỜI GIẢI" if gv else "BÀI LÀM"}</div></div>')
    hang = ""
    for i in ids:
        phai = lam_bai(Q[i], gv, vien=False)
        hang += (f'<div style="{luoi}; border-bottom: 1px solid {LINE}; padding: 5px 0 7px">'
                 f'<div style="display: flex; flex-direction: column; gap: 3px">{de(Q[i], gv)}</div>'
                 f'<div style="border-left: 1px solid {LINE}; padding-left: 14px">{phai}</div></div>')
    than = f'<div style="display: flex; flex-direction: column">{nhan_cot}{hang}</div>'
    return root("38px 42px 30px 53px", dau + phu + dang + pp + than + chan_trang("1", "A"), gap=8)


# ---------- đóng gói ----------
DS = ["styles.css", "tokens/fonts.css", "tokens/colors.css", "tokens/typography.css", "tokens/spacing.css",
      "tokens/shape.css", "tokens/modes.css", "tokens/base.css"]

def dc(title, body):
    links = "\n".join(f'<link rel="stylesheet" href="ds/htt/{p}">' for p in DS)
    props = {"doDamLogo": {"editor": "range", "default": 0.07, "min": 0, "max": 0.2, "step": 0.01, "section": "Logo in chìm"},
             "$preview": {"width": 794, "height": 1123}}
    return f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
{links}
<script src="ds/htt/_ds_bundle.js"></script>
</head>
<body>
<x-dc>
<helmet>
<style>
body{{margin:0}}
sub,sup{{line-height:0}}
</style>
</helmet>
{body}
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{json.dumps(props, ensure_ascii=False)}'>
class Component extends DCLogic {{
renderVals() {{
return {{ doDamLogo: this.props.doDamLogo ?? 0.07 }};
}}
}}
</script>
</body>
</html>
"""

def preview(title, body, css_dir, logo_path, xam=False, dam="0.07"):
    b = body.replace(LOGO, logo_path).replace("{{doDamLogo}}", dam)
    f = "html{filter:grayscale(1)}" if xam else ""
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>{title}</title>
<link rel="stylesheet" href="{css_dir}/styles.css"><style>body{{margin:0}}sub,sup{{line-height:0}}{f}</style></head><body>{b}
<script>
addEventListener('load', () => {{
  const r = document.body.firstElementChild, inner = r.children[1];
  let tran = 0;
  const foot = inner.lastElementChild, truoc = foot.previousElementSibling;
  const c = document.querySelector('[data-cot]');
  if (c) tran = c.scrollWidth - c.clientWidth > 2 ? 9999 : 0;
  const du = Math.round(foot.getBoundingClientRect().top - truoc.getBoundingClientRect().bottom);
  let duCot = '';
  if (c) {{ const ks = [...c.children]; const last = ks[ks.length-1].getBoundingClientRect(); const cb = c.getBoundingClientRect();
           duCot = ' cotCuoi_x=' + Math.round(last.left - cb.left) + ' conTrong=' + Math.round(cb.bottom - last.bottom); }}
  document.title = 'KQ tran=' + tran + ' du=' + du + ' cao=' + inner.scrollHeight + '/' + inner.clientHeight + duCot;
}});
</script></body></html>"""

PA = [
  ("Main", "A", False, phuong_an_a, "A · Bản học sinh"),
  ("A-GV", "A", True, phuong_an_a, "A · Bản giáo viên"),
  ("B-HS", "B", False, phuong_an_b, "B · Bản học sinh"),
  ("B-GV", "B", True, phuong_an_b, "B · Bản giáo viên"),
  ("C-HS", "C", False, phuong_an_c, "C · Bản học sinh"),
  ("C-GV", "C", True, phuong_an_c, "C · Bản giáo viên"),
]
CAU = {
  "A": ["vd1", "q1", "q2", "q3", "q4", "q5"],
  "B": ["vd1", "q1", "q2", "q3", "q4", "q5", "q6", "q7", "q8", "q9"],
  "C": ["vd1", "q1", "q2", "q3", "q4", "q5", "q6"],
}

if __name__ == "__main__":
    css_dir, logo_path = sys.argv[1], sys.argv[2]
    boards, order = {}, []
    for k, (name, pa, gv, fn, title) in enumerate(PA):
        body = fn(gv, CAU[pa])
        path = name + ".dc.html"
        open(os.path.join(ROOT, path), "w", encoding="utf-8", newline="\n").write(dc(title, body))
        open(os.path.join(PREV, name + ".html"), "w", encoding="utf-8").write(preview(title, body, css_dir, logo_path))
        if not gv:
            open(os.path.join(PREV, name + "-xam.html"), "w", encoding="utf-8").write(preview(title, body, css_dir, logo_path, xam=True))
        row, col = divmod(k, 2)
        boards[path] = {"x": col * 874, "y": row * 1443, "w": 794, "h": 1123, "title": title, "paper": "a4"}
        order.append(path)
        print(name, len(dc(title, body)), "ký tự")
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ten = {"A": "Phương án A — Một cột, kẻ mảnh", "B": "Phương án B — Hai cột, tiết kiệm giấy nhất", "C": "Phương án C — Đề bên trái, bài làm bên phải"}
    notes = {"t" + p: {"x": 0, "y": r * 1443 - 260, "text": ten[p], "kind": "title1", "maxW": 1668} for r, p in enumerate("ABC")}
    canvas = {"v": 3, "createdOnFiles": {"v": 1, "at": now}, "title": "Mẫu tài liệu bài tập – đề cương (Thầy Hồ Tấn Tài)",
              "launch": {"view": "canvas"}, "pages": [], "boards": boards, "order": order, "notes": notes,
              "designSystems": [{"title": "Bộ nhận diện Thầy Hồ Tấn Tài", "namespace": "htt",
                                 "artifact": "https://claude.ai/artifact/3swvvdsDjAubJzp93dAcZV",
                                 "version": "1791874380-ce1e", "copiedAt": now}]}
    json.dump(canvas, open(os.path.join(ROOT, "canvas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
