# -*- coding: utf-8 -*-
"""Vẽ 3 hình minh hoạ đầu trang (SVG thuần, không <style>): khối 10 tên lửa, khối 11 lăng kính, khối 12 hạt nhân."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "dau")
os.makedirs(OUT, exist_ok=True)

N9, N7, N5 = "#102140", "#1B3A6B", "#2A5490"
AZ, AZ1, SOFT = "#2E8BC0", "#E7F2F9", "#BBDCEE"
AM, AM6, AM1 = "#F4A300", "#C77F00", "#FDF1D8"
W, H = 300, 76


def sao(cx, cy, r, mau=AM):
    """Ngôi sao bốn cánh."""
    return (f'<path d="M{cx} {cy - r}Q{cx} {cy} {cx + r} {cy}Q{cx} {cy} {cx} {cy + r}Q{cx} {cy} {cx - r} {cy}Q{cx} {cy} {cx} {cy - r}Z" fill="{mau}"/>')

def cham(cx, cy, r=1.1, mau=AM):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{mau}"/>'

def svg(ten, than, defs=""):
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W * 4}" height="{H * 4}" fill="none" '
         f'stroke-linecap="round" stroke-linejoin="round">{("<defs>" + defs + "</defs>") if defs else ""}{than}</svg>')
    open(os.path.join(OUT, ten), "w", encoding="utf-8", newline="\n").write(s)


# ---------------- Khối 10: tên lửa bay theo quỹ đạo ----------------
def k10():
    may = (
        f'<path d="M9 68c-4.4 0-8-3-8-6.8s3.3-6.6 7.6-6.8c.8-5.2 6-9 11.8-8 3.4-5.6 12-6.4 16.4-1.2 5.4-1 10 3.2 9.2 8.6 4.2.2 7 3.2 7 7s-3.2 7.2-7.6 7.2Z" fill="{AZ1}" stroke="{N7}" stroke-width="1"/>'
        f'<path d="M14 62c2-3.4 6.4-4.6 9.6-2.6M27 56c2.6-3 7-3 9.6-.4" stroke="{N7}" stroke-width=".7" opacity=".6"/>'
        f'<path d="M40 72c-3 0-5.4-2-5.4-4.8s2.2-4.6 5-4.8c.8-3.4 4.6-5.4 8-4.4 2.8-3.2 8-2.6 10.2.8 3.6-.2 6.2 2.4 6.2 5.8S61.600 72 58 72Z" fill="#FFFFFF" stroke="{N7}" stroke-width="1"/>'
    )
    quy_dao = (
        f'<path d="M30 60C84 58 138 60 184 44" stroke="{AM}" stroke-width="1.8"/>'
        f'<path d="M44 66C96 64 142 64 185 47.500" stroke="{N7}" stroke-width="1.2"/>'
        f'<path d="M58 70C104 69 146 67 187 51" stroke="{AZ}" stroke-width="1"/>'
        f'<path d="M22 55C80 52 134 55 181 40.500" stroke="{AM}" stroke-width=".8" opacity=".7"/>'
    )
    ten_lua = (
        '<g transform="translate(234 25) rotate(-22)">'
        f'<path d="M-30 -4.200C-40 -3.400 -47 -1.400 -55 0C-47 1.400 -40 3.400 -30 4.200Z" fill="{AM1}" stroke="{AM}" stroke-width="1.1"/>'
        f'<path d="M-32 -6.500L-45 -9.500M-32 6.500L-45 9.500M-34 0L-49 0" stroke="{AM}" stroke-width="1.2"/>'
        f'<path d="M-11 -11.600L-35 -21L-27.500 -8.800Z" fill="{AM}" stroke="{N7}" stroke-width="1.1"/>'
        f'<path d="M-11 11.600L-35 21L-27.500 8.800Z" fill="{AM}" stroke="{N7}" stroke-width="1.1"/>'
        f'<path d="M-26 -8.500C-12 -12.200 4 -12.600 18 -9.600L18 9.600C4 12.600 -12 12.200 -26 8.500Z" fill="#FFFFFF" stroke="{N7}" stroke-width="1.3"/>'
        f'<path d="M-26 3C-12 5.500 4 5.800 18 3.800L18 9.600C4 12.600 -12 12.200 -26 8.500Z" fill="{AZ1}"/>'
        f'<path d="M-26 -8.500C-12 -12.200 4 -12.600 18 -9.600L18 9.600C4 12.600 -12 12.200 -26 8.500Z" stroke="{N7}" stroke-width="1.3"/>'
        f'<path d="M18 -9.600C26 -7.600 31.500 -4 36 0C31.500 4 26 7.600 18 9.600Z" fill="{AM}" stroke="{N7}" stroke-width="1.3"/>'
        f'<path d="M-26 -6.200L-31 -4.600L-31 4.600L-26 6.200Z" fill="{N7}" stroke="{N7}" stroke-width="1"/>'
        f'<path d="M-18.500 -10.300L-18.500 10.300M12 -10.700L12 10.700" stroke="{N7}" stroke-width="1"/>'
        f'<circle cx="-2" cy="0" r="4.600" fill="{SOFT}" stroke="{N7}" stroke-width="1.3"/>'
        f'<path d="M-4.600 -1.200A3 3 0 0 1 -1.200 -3" stroke="#FFFFFF" stroke-width="1"/>'
        f'<path d="M-14 8.600C-4 10.200 6 10 15 8.300" stroke="{N7}" stroke-width=".6" opacity=".55"/>'
        '</g>'
    )
    sao_ = sao(150, 14, 6) + sao(118, 40, 3) + sao(272, 60, 5) + sao(289, 26, 3) + cham(135, 24) + cham(256, 68) + cham(100, 22, .9) + sao(196, 8, 2.600)
    svg("khoi-10.svg", quy_dao + may + ten_lua + sao_)


# ---------------- Khối 11: lăng kính tán sắc ----------------
def k11():
    tia_toi = (
        f'<path d="M4 64L124 46" stroke="{N7}" stroke-width="1.8"/>'
        f'<path d="M4 67.500L123 49.500" stroke="{AZ}" stroke-width=".9"/>'
    )
    lang_kinh = (
        f'<path d="M150 6L162 10.500L206 67L192 70Z" fill="{SOFT}" stroke="{N7}" stroke-width="1"/>'
        f'<path d="M150 6L108 70L192 70Z" fill="{AZ1}" stroke="{N7}" stroke-width="1.4"/>'
        f'<path d="M146 20L120 62M141 34L127 56" stroke="#FFFFFF" stroke-width="1.6"/>'
        f'<path d="M116 66L184 66M122 62L170 62" stroke="{N7}" stroke-width=".6" opacity=".45"/>'
        f'<path d="M124 46L174 42" stroke="#FFFFFF" stroke-width="2.400"/>'
        f'<path d="M124 46L174 42" stroke="{AZ}" stroke-width=".8"/>'
    )
    mau = [("#D1503F", 13), (AM, 22), ("#2E9E64", 31), ("#1AA39A", 40), (AZ, 49), (N5, 58), ("#8A5CE0", 67)]
    quat = ""
    for m, y in mau:
        quat += f'<path d="M176 42L297 {y}" stroke="{m}" stroke-width="1.6"/>'
        quat += f'<path d="M190 {42 + (y - 42) * 0.116 + 1.5:.1f}L297 {y + 2.6}" stroke="{m}" stroke-width=".6" opacity=".7"/>'
    sao_ = sao(62, 18, 5.500) + sao(232, 7, 3.800) + cham(92, 34) + cham(250, 5, .9) + sao(26, 40, 2.600) + cham(44, 28, .9)
    svg("khoi-11.svg", tia_toi + quat + lang_kinh + sao_)


# ---------------- Khối 12: hạt nhân và quỹ đạo êlectron ----------------
def k12():
    defs = (
        f'<radialGradient id="gx" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#8FB0DF"/><stop offset=".55" stop-color="{N5}"/><stop offset="1" stop-color="{N9}"/></radialGradient>'
        f'<radialGradient id="gv" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#FFE9B0"/><stop offset=".55" stop-color="{AM}"/><stop offset="1" stop-color="{AM6}"/></radialGradient>'
        f'<radialGradient id="ge" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#D9ECF7"/><stop offset=".6" stop-color="{AZ}"/><stop offset="1" stop-color="{N7}"/></radialGradient>'
    )
    quy_dao = (
        '<g transform="translate(150 38) rotate(-8)">'
        f'<ellipse rx="122" ry="20" stroke="{N7}" stroke-width="1.2"/>'
        f'<circle cx="-106" cy="-9.900" r="4.200" fill="url(#ge)" stroke="{N9}" stroke-width=".6"/>'
        f'<circle cx="92" cy="13.100" r="4.200" fill="url(#ge)" stroke="{N9}" stroke-width=".6"/></g>'
        '<g transform="translate(150 38) rotate(9)">'
        f'<ellipse rx="106" ry="27" stroke="{AM}" stroke-width="1.2" stroke-dasharray="4 3"/>'
        f'<circle cx="74" cy="-19.300" r="4.200" fill="url(#ge)" stroke="{N9}" stroke-width=".6"/></g>'
        '<g transform="translate(150 38) rotate(2)">'
        f'<ellipse rx="138" ry="10" stroke="{AZ}" stroke-width=".8" opacity=".8"/></g>'
    )
    hat = [(-7.5, -12.5, "gx"), (7.5, -12.5, "gv"), (-14.5, 0, "gv"), (14.5, 0, "gx"), (-7.5, 12.5, "gx"), (7.5, 12.5, "gv"),
           (-4.5, -1.5, "gv"), (6, 2, "gx"), (-1, 6.5, "gv")]
    nhan = '<g transform="translate(150 38)">' + "".join(
        f'<circle cx="{x}" cy="{y}" r="8.600" fill="url(#{g})" stroke="{N9}" stroke-width=".6"/>' for x, y, g in hat) + '</g>'
    sao_ = sao(124, 9, 5) + sao(264, 62, 4.600) + cham(36, 20) + cham(232, 12, .9) + sao(52, 62, 2.600) + sao(206, 68, 2.200)
    svg("khoi-12.svg", quy_dao + nhan + sao_, defs)


if __name__ == "__main__":
    k10(); k11(); k12()
    # ngôi sao cạnh tiêu đề
    open(os.path.join(OUT, "sao.svg"), "w", encoding="utf-8").write(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" width="80" height="80">' + sao(10, 10, 9.5) + '</svg>')
    print(os.listdir(OUT))
