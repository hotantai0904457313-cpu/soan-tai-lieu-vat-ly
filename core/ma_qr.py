# -*- coding: utf-8 -*-
"""Mã QR có logo lớp, in vào phiếu bài tập để học sinh quét ra lời giải (bước 5 của Clip giải bài).

Mức sửa lỗi H (hỏng 30 % vẫn đọc được) nên che được phần giữa bằng logo. Cỡ in tính theo bề ngang của riêng khối QR, không kể lề
trắng; ảnh ghi sẵn độ phân giải nên dán vào Word là đúng cỡ."""
import io
import os
import time

import config

CO_MIN, CO_MAX = 2.5, 6.0            # cm: dưới 2,5 thì điện thoại cũ khó bắt nét
LE = 4                               # ô trắng quanh khối QR, theo chuẩn
O = 20                               # điểm ảnh mỗi ô
NAVY, XAM = (27, 58, 107), (80, 88, 105)


def ma_tran(chu: str) -> list:
    from reportlab.graphics.barcode.qrencoder import QRCode, QRErrorCorrectLevel
    q = QRCode(None, QRErrorCorrectLevel.H)
    q.addData(chu)
    q.make()
    n = q.getModuleCount()
    return [[bool(q.isDark(r, c)) for c in range(n)] for r in range(n)]


def _phong(dam: bool, co: int):
    from PIL import ImageFont
    for ten in (('segoeuib.ttf', 'arialbd.ttf') if dam else ('segoeui.ttf', 'arial.ttf')):
        try:
            return ImageFont.truetype(ten, co)
        except OSError:
            continue
    return ImageFont.load_default(co)


def anh(url: str, ma: str, cm: float = 3.0):
    """→ ảnh PIL: khối QR, logo giữa, dưới là "Quét xem lời giải" và mã 6 kí tự cho em nào không quét được."""
    from PIL import Image, ImageDraw
    cm = min(CO_MAX, max(CO_MIN, float(cm)))
    o = ma_tran(url)
    n, rong = len(o), (len(o) + 2 * LE) * O
    im = Image.new('RGB', (rong, rong + 5 * O), 'white')
    d = ImageDraw.Draw(im)
    for r, hang in enumerate(o):
        for c, den in enumerate(hang):
            if den:
                x, y = (c + LE) * O, (r + LE) * O
                d.rectangle((x, y, x + O - 1, y + O - 1), fill='black')
    # Logo trên đĩa trắng, đĩa phủ chừng 5 % khối QR
    dia, giua = round(n * O * .25), rong // 2
    d.ellipse((giua - dia // 2, giua - dia // 2, giua + dia // 2, giua + dia // 2), fill='white')
    with Image.open(os.path.join(config.STATIC_DIR, 'logo_lop.png')) as lg:
        lg = lg.convert('RGBA').resize((round(dia * .9),) * 2, Image.LANCZOS)
    im.paste(lg, (giua - lg.width // 2, giua - lg.height // 2), lg)
    y = (n + LE) * O + round(2.6 * O)
    d.text((giua, y), 'Quét xem lời giải', font=_phong(True, round(3.3 * O)), fill=NAVY, anchor='mm')
    d.text((giua, y + round(3.7 * O)), f'mã phiếu {ma}', font=_phong(False, round(3 * O)), fill=XAM, anchor='mm')
    im.info['dpi'] = (n * O / cm * 2.54,) * 2
    return im


def png(im) -> bytes:
    b = io.BytesIO()
    im.save(b, 'PNG', dpi=im.info['dpi'], optimize=True)
    return b.getvalue()


def chep(im):
    """Đặt ảnh vào bộ nhớ tạm của Windows, kèm độ phân giải: Ctrl+V trong Word ra đúng cỡ (trình duyệt tự chép thì mất cỡ).
    Đo bằng Word thật 01/01/2027: ảnh được nhúng hẳn vào tài liệu, không phải ảnh liên kết."""
    import win32clipboard as C
    b = io.BytesIO()
    im.save(b, 'BMP', dpi=im.info['dpi'])
    for lan in range(20):                                   # chương trình khác đang giữ bộ nhớ tạm trong chốc lát
        try:
            C.OpenClipboard(0)
            break
        except Exception as e:                              # noqa: BLE001
            if lan == 19:
                raise ValueError('Chương trình khác đang giữ bộ nhớ tạm, Thầy bấm Chép lại lần nữa') from e
            time.sleep(.1)
    try:
        C.EmptyClipboard()
        C.SetClipboardData(C.CF_DIB, b.getvalue()[14:])      # bỏ 14 byte đầu tệp BMP
        C.SetClipboardData(C.RegisterClipboardFormat('PNG'), png(im))
    finally:
        C.CloseClipboard()
