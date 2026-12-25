# -*- coding: utf-8 -*-
"""Word → PDF bằng chính Microsoft Word chạy ẩn (giữ đúng công thức MathType, phông, ngắt trang).

    xuat_pdf('…Bản HS.docx', '…Bản HS.pdf') → {'ok': True, 'loi': '', 'so_trang': 3}

Word chạy trong một TIẾN TRÌNH CON có thời hạn: Word treo (hộp thoại, bản quyền…) thì chỉ mất bước PDF, không treo cả
chương trình. Máy không có Word / không có thư viện pywin32 → ok = False kèm lí do, không ném lỗi. Mở file ở chế độ
chỉ đọc, trên một bản sao tên không dấu; không đụng các cửa sổ Word Thầy đang mở.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

_CON = r'''
import json, sys
vao, ra = sys.argv[1], sys.argv[2]
kq = {'ok': False, 'loi': '', 'so_trang': None}
w = d = None
try:
    import pythoncom
    from win32com.client import DispatchEx
    pythoncom.CoInitialize()
    try:
        w = DispatchEx('Word.Application')
    except Exception:
        kq['loi'] = 'khong_word'
        raise SystemExit
    w.Visible = False
    w.DisplayAlerts = 0
    try:
        w.AutomationSecurity = 3
    except Exception:
        pass
    d = w.Documents.Open(vao, ConfirmConversions=False, ReadOnly=True, AddToRecentFiles=False, NoEncodingDialog=True)
    d.Repaginate()
    kq['so_trang'] = int(d.ComputeStatistics(2))
    d.ExportAsFixedFormat(ra, 17, OpenAfterExport=False, OptimizeFor=0, CreateBookmarks=0, BitmapMissingFonts=True)
    kq['ok'] = True
except SystemExit:
    pass
except ImportError:
    kq['loi'] = 'khong_pywin32'
except Exception as e:
    kq['loi'] = repr(e)[:300]
finally:
    try:
        if d is not None:
            d.Close(0)
    except Exception:
        pass
    try:
        if w is not None:
            w.Quit(0)
    except Exception:
        pass
    print(json.dumps(kq))
'''
_LOI = {'khong_word': 'Máy này không mở được Microsoft Word nên chưa xuất PDF. Thầy mở Bản HS bằng Word rồi Lưu thành PDF.',
        'khong_pywin32': 'Python trên máy này thiếu thư viện pywin32 nên chưa tự xuất PDF được. Thầy mở Bản HS bằng Word rồi '
                         'Lưu thành PDF.'}


def xuat_pdf(duong_docx: str, duong_pdf: str, thoi_han: int = 180) -> dict:
    if os.name != 'nt':
        return {'ok': False, 'loi': 'Chỉ tự xuất PDF được trên Windows có Microsoft Word.', 'so_trang': None}
    tmp = tempfile.mkdtemp(prefix='vatly_pdf_')
    try:
        vao, ra = os.path.join(tmp, 'vao.docx'), os.path.join(tmp, 'ra.pdf')
        shutil.copyfile(duong_docx, vao)
        try:
            r = subprocess.run([sys.executable, '-X', 'utf8', '-c', _CON, vao, ra], capture_output=True, text=True,
                               encoding='utf-8', errors='replace', timeout=thoi_han,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            kq = json.loads((r.stdout or '').strip().splitlines()[-1])
        except subprocess.TimeoutExpired:
            return {'ok': False, 'loi': f'Word không trả lời sau {thoi_han} giây — chưa xuất PDF.', 'so_trang': None}
        except Exception as e:
            return {'ok': False, 'loi': f'Không gọi được Word để xuất PDF ({e.__class__.__name__}).', 'so_trang': None}
        if kq['ok'] and os.path.exists(ra):
            try:
                shutil.copyfile(ra, duong_pdf)
            except PermissionError:
                return {'ok': False, 'loi': 'File PDF cũ đang mở ở chương trình khác — đóng lại rồi chạy lại.', 'so_trang': kq['so_trang']}
            return {'ok': True, 'loi': '', 'so_trang': kq['so_trang']}
        return {'ok': False, 'loi': _LOI.get(kq['loi'], 'Word báo lỗi khi xuất PDF: ' + (kq['loi'] or 'không rõ')), 'so_trang': None}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
