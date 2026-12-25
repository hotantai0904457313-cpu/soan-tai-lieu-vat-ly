# -*- coding: utf-8 -*-
"""Kết xuất 3 hình đầu trang (SVG đã duyệt ở docs/mau-tai-lieu/dau-trang/) ra PNG nền trong suốt.

python-docx không nhận SVG nên gói tai_lieu/ dùng PNG. Chỉ chạy lại file này khi Thầy đổi hình:

    python tai_lieu/tai_san/ket_xuat_hinh.py

Cần Chrome hoặc Edge (dựng đúng cả dải màu chuyển của khối 12 — PyMuPDF không vẽ được).
Hình in ra rộng 29,2 mm; PNG 1200 × 304 điểm ảnh ≈ 1040 dpi (yêu cầu ≥ 300 dpi).
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NGUON = os.path.normpath(os.path.join(HERE, '..', '..', 'docs', 'mau-tai-lieu', 'dau-trang'))
RONG, CAO = 1200, 304          # = viewBox 300 × 76 phóng 4 lần
TRINH_DUYET = [
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
    r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
]


def ket_xuat(khoi: str, exe: str, tmp: str) -> str:
    svg = os.path.join(NGUON, f'khoi-{khoi}.svg')
    ra = os.path.join(HERE, f'khoi-{khoi}.png')
    trang = os.path.join(tmp, f'k{khoi}.html')
    with open(svg, encoding='utf-8') as f:
        than = f.read()
    with open(trang, 'w', encoding='utf-8') as f:
        f.write('<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;'
                'background:transparent;overflow:hidden}svg{display:block}</style></head><body>'
                + than + '</body></html>')
    tam = os.path.join(tmp, f'k{khoi}.png')
    subprocess.run([exe, '--headless=new', '--disable-gpu', '--hide-scrollbars',
                    '--default-background-color=00000000', '--force-device-scale-factor=1',
                    f'--window-size={RONG},{CAO}', f'--user-data-dir={os.path.join(tmp, "hs")}',
                    f'--screenshot={tam}', 'file:///' + trang.replace('\\', '/')],
                   check=True, timeout=120, capture_output=True)
    from PIL import Image
    with Image.open(tam) as im:
        im = im.convert('RGBA').crop((0, 0, RONG, CAO))
        im.save(ra, 'PNG', optimize=True, dpi=(1040, 1040))
        goc = im.getpixel((2, 2))
    print(f'khối {khoi}: {ra} · {os.path.getsize(ra) // 1024} KB · điểm góc {goc}')
    return ra


if __name__ == '__main__':
    if sys.stdout:
        sys.stdout.reconfigure(encoding='utf-8')
    exe = next((p for p in TRINH_DUYET if os.path.exists(p)), None)
    if not exe:
        sys.exit('Không tìm thấy Chrome / Edge để kết xuất SVG')
    tmp = tempfile.mkdtemp(prefix='tl_hinh_')
    try:
        for k in ('10', '11', '12'):
            ket_xuat(k, exe, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
