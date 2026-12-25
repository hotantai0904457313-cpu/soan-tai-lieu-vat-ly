# -*- coding: utf-8 -*-
"""Bản 4: đầu trang theo KHỐI (10 · 11 · 12) theo ảnh mẫu của Thầy — logo + "Lớp lý Thầy Tài" + hình minh hoạ + "VẬT LÍ nn".
Đầu trang CHỈ là dải này; tên chủ đề và dòng họ tên thuộc phần thân."""
import os, re, sys, json
import gen
from gen import ROOT, PREV, LOGO, NAVY, MUTED, LINE, INK, TINT, AZ, AZT, AMB, FONT, Q, de, lam_bai, ho_ten
from gen2 import TEN, LT, PP, TEN_DANG, muc, h2, root, chan_trang

HINH = {"10": "/_blob/d2bd6613b6afb24b132d264fdb9e401b", "11": "/_blob/747e7afda2a62ffc14280e4673542b55",
        "12": "/_blob/9bcc2c94ed84a85877656d9c4d1a656f"}
MO_TA = {"10": "Tên lửa bay theo quỹ đạo cong", "11": "Lăng kính tán sắc ánh sáng", "12": "Hạt nhân nguyên tử và quỹ đạo êlectron"}
N900 = "var(--htt-navy-900)"
CAMBRIA = "Cambria, 'Palatino Linotype', 'Times New Roman', serif"
# Đầu trang THU GỌN (Thầy dặn 24/12): logo, hình và chữ đều nhỏ; cả dải cao ~32px (8,5 mm)
CAO_HINH, RONG_LOGO, CO_TEN, CO_MON = 28, 29, 18, 12


def _anh(k):
    return f'<img src="{HINH[k]}" alt="{MO_TA[k]}" style="height: {CAO_HINH}px; max-width: 100%; object-fit: contain">'

def dau_trang(khoi=None):
    """khoi = '10' | '11' | '12' → dải cố định; None → có nút chọn khối (Tweaks)."""
    if khoi:
        hinh, so = _anh(khoi), khoi
    else:
        hinh = "".join(f'<sc-if value="{{{{ k{k} }}}}" hint-placeholder-val="{{{{ {"true" if k == "11" else "false"} }}}}">{_anh(k)}</sc-if>' for k in ("10", "11", "12"))
        so = "{{khoi}}"
    return (
        f'<div style="display: flex; align-items: center; gap: 8px; border-bottom: 1.5px solid {NAVY}; padding-bottom: 2px">'
        f'<img src="{LOGO}" alt="Logo {TEN}" style="flex: none; width: {RONG_LOGO}px; height: auto">'
        f'<div style="flex: none; font-family: {CAMBRIA}; font-weight: 700; font-style: italic; font-size: {CO_TEN}px; line-height: 1; white-space: nowrap; color: {N900}">{TEN}</div>'
        f'<div style="flex: 1 1 0; min-width: 0; height: {CAO_HINH}px; text-align: right; line-height: 0">{hinh}</div>'
        f'<div style="flex: none; font-family: {CAMBRIA}; font-weight: 700; font-size: {CO_MON}px; letter-spacing: 0.12em; white-space: nowrap; color: {N900}">VẬT LÍ {so}</div></div>')


def trang_a(gv, ids):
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
    return root(dau_trang() + tieu_de + sec("I", "LÝ THUYẾT") + lt + sec("II", "BÀI TẬP") + dang + pp + cau + chan_trang("1", "A"), gap=7)


DS = ["styles.css", "tokens/fonts.css", "tokens/colors.css", "tokens/typography.css", "tokens/spacing.css",
      "tokens/shape.css", "tokens/modes.css", "tokens/base.css"]

def dc(title, body, w, h, trang=False):
    links = "\n".join(f'<link rel="stylesheet" href="ds/htt/{p}">' for p in DS)
    props = {"$preview": {"width": w, "height": h}}
    vals = "{}"
    if trang:
        props = {"khoi": {"editor": "enum", "default": "11", "options": ["10", "11", "12"], "section": "Đầu trang"},
                 "doDamLogo": {"editor": "range", "default": 0.07, "min": 0, "max": 0.2, "step": 0.01, "section": "Logo in chìm"},
                 "$preview": {"width": w, "height": h}}
        vals = ("(() => { const k = String(this.props.khoi ?? '11'); "
                "return { khoi: k, k10: k === '10', k11: k === '11', k12: k === '12', doDamLogo: this.props.doDamLogo ?? 0.07 }; })()")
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
return {vals};
}}
}}
</script>
</body>
</html>
"""

def mo_sc_if(body, khoi="11"):
    """Bản xem thử cục bộ: bung <sc-if> và {{khoi}} như runtime sẽ làm."""
    def thay(m):
        return m.group(2) if m.group(1) == "k" + khoi else ""
    body = re.sub(r'<sc-if value="\{\{ (k\d\d) \}\}"[^>]*>(.*?)</sc-if>', thay, body)
    body = body.replace("{{khoi}}", khoi)
    for k, u in HINH.items():
        body = body.replace(u, f"../dau/khoi-{k}.svg")
    return body

CAO_DAI = 60
def dai(khoi):
    return (f'<div style="width: 794px; height: {CAO_DAI}px; box-sizing: border-box; overflow: hidden; background: var(--htt-white); padding: 19px 38px 0; '
            f'font-family: {FONT}; font-size: 16px; line-height: 1.3; color: {INK}">{dau_trang(khoi)}</div>')


if __name__ == "__main__":
    css_dir, logo_path, truoc = sys.argv[1], sys.argv[2], sys.argv[3]
    ids = json.loads(sys.argv[4])
    cv = json.load(open(truoc, encoding="utf-8"))        # chỉ mục vừa đọc từ canvas
    for k, i in enumerate(ids, 1):
        Q[i]["nhan"] = f"Câu {k}."
    for name, gv, title in (("Main", False, "A · Bản học sinh"), ("A-GV", True, "A · Bản giáo viên")):
        body = trang_a(gv, ids)
        open(os.path.join(ROOT, name + ".dc.html"), "w", encoding="utf-8", newline="\n").write(dc(title, body, 794, 1123, trang=True))
        for kh in (("11",) if gv else ("10", "11", "12")):
            ten = name if kh == "11" else f"{name}-k{kh}"
            open(os.path.join(PREV, ten + ".html"), "w", encoding="utf-8").write(gen.preview(title, mo_sc_if(body, kh), css_dir, logo_path))
    # ba dải đầu trang theo khối — thay cho 4 kiểu thử trước
    for old in ("Dau-1", "Dau-2", "Dau-3", "Dau-4"):
        cv["boards"].pop(old + ".dc.html", None)
        cv["order"] = [p for p in cv["order"] if p != old + ".dc.html"]
        try: os.remove(os.path.join(ROOT, old + ".dc.html"))
        except OSError: pass
    for n, kh in enumerate(("10", "11", "12")):
        path = f"Dau-K{kh}.dc.html"
        title = f"Đầu trang khối {kh}"
        body = dai(kh)
        open(os.path.join(ROOT, path), "w", encoding="utf-8", newline="\n").write(dc(title, body, 794, CAO_DAI))
        pv = (f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>{title}</title><link rel="stylesheet" href="{css_dir}/styles.css">'
              f'<style>body{{margin:0}}</style></head><body>' + mo_sc_if(body, kh).replace(LOGO, logo_path) +
              "<script>addEventListener('load',()=>{const r=document.body.firstElementChild;document.title='KQ cao='+r.scrollHeight+'/'+r.clientHeight+' rong='+r.scrollWidth+'/'+r.clientWidth;});</script></body></html>")
        open(os.path.join(PREV, f"Dau-K{kh}.html"), "w", encoding="utf-8").write(pv)
        cv["boards"][path] = {"x": 1828, "y": n * (CAO_DAI + 80), "w": 794, "h": CAO_DAI, "title": title}
        if path not in cv["order"]:
            cv["order"].append(path)
    cv["notes"]["tDau"] = {"x": 1828, "y": -260, "text": "Đầu trang theo khối 10 · 11 · 12", "kind": "title1", "maxW": 794}
    json.dump(cv, open(os.path.join(ROOT, "canvas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
