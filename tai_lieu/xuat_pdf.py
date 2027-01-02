# -*- coding: utf-8 -*-
"""Word → PDF bằng chính Microsoft Word chạy ẩn (giữ đúng công thức MathType, phông, ngắt trang).

    xuat_pdf('…Bản HS.docx', '…Bản HS.pdf') → {'ok': True, 'loi': '', 'so_trang': 3}

Word chạy trong một TIẾN TRÌNH CON có thời hạn: Word treo (hộp thoại, bản quyền…) thì chỉ mất bước PDF, không treo cả
chương trình. Máy không có Word / không có thư viện pywin32 → ok = False kèm lí do, không ném lỗi. Mở file ở chế độ
chỉ đọc, trên một bản sao tên không dấu; không đụng các cửa sổ Word Thầy đang mở.
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

# Dùng chung cho mọi đoạn mã điều khiển Word: mở một Word chạy ẩn. Vài Word cùng mở một lúc thì Windows có khi từ chối
# ("Server execution failed"): nghỉ rồi thử lại. Máy không cài Word (chưa đăng ký lớp) thì báo ngay.
MO_WORD = r'''
def mo_word():
    import time
    from win32com.client import DispatchEx
    for lan in range(4):
        try:
            return DispatchEx('Word.Application')
        except Exception as e:
            if lan == 3 or (e.args and e.args[0] in (-2147221005, -2147221164)):
                raise
            time.sleep(3 + 3 * lan)
'''

_CON = MO_WORD + r'''
import json, sys
vao, ra = sys.argv[1], sys.argv[2]
kq = {'ok': False, 'loi': '', 'so_trang': None}
w = d = None
try:
    import pythoncom
    import win32com.client
    pythoncom.CoInitialize()
    try:
        w = mo_word()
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
    try:
        w.ActiveWindow.View.Type = 3                        # trang in: Word mở ở chế độ đọc thì đếm trang theo màn hình
    except Exception:
        pass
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


def chep_khong_nen(nguon, duong: str):
    """File Word TẠM ghi không nén: Windows quét virus mỗi file nén vừa ghi mất 5–12 giây, không nén thì ~0,1 giây (đo
    26/12/2026, file 3–12 MB). File giao Thầy vẫn nén như thường. nguon: đường dẫn hoặc tài liệu python-docx."""
    if hasattr(nguon, 'save'):
        dem = io.BytesIO()
        nguon.save(dem)
        nguon = dem
    with zipfile.ZipFile(nguon) as vao, zipfile.ZipFile(duong, 'w', zipfile.ZIP_STORED) as ra:
        for n in vao.namelist():
            ra.writestr(n, vao.read(n))


def chep_nen(nguon: str, duong: str):
    with zipfile.ZipFile(nguon) as vao, zipfile.ZipFile(duong, 'w', zipfile.ZIP_DEFLATED) as ra:
        for n in vao.namelist():
            ra.writestr(n, vao.read(n))


_TAT_TREO = ("$t=[DateTimeOffset]::FromUnixTimeSeconds(%d).LocalDateTime; Get-CimInstance Win32_Process -Filter \"Name='WINWORD.EXE'\" | "
             "Where-Object { $_.CommandLine -like '*/Automation -Embedding*' -and $_.CreationDate -ge $t -and $_.CreationDate -lt $t.AddSeconds(40) "
             "-and (Get-Process -Id $_.ProcessId).MainWindowHandle -eq 0 } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }")


def goi_word(ma: str, tham_so: list, thoi_han: int) -> str:
    """Chạy đoạn mã điều khiển Word trong tiến trình con → chữ nó in ra. Word treo (thỉnh thoảng có, lần sau lại chạy) thì tắt đúng
    Word chạy ẩn vừa mở (không có cửa sổ, mở trong lúc này; không đụng Word của Thầy) rồi thử lại một lần."""
    im = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    for lan in (1, 2):
        luc = int(time.time()) - 1
        try:
            r = subprocess.run([sys.executable, '-X', 'utf8', '-c', ma, *tham_so], capture_output=True, text=True, encoding='utf-8',
                               errors='replace', timeout=thoi_han, creationflags=im)
            return (r.stdout or '').strip() or (r.stderr or '')[-300:]
        except subprocess.TimeoutExpired:
            subprocess.run(['powershell', '-NoProfile', '-Command', _TAT_TREO % luc], capture_output=True, timeout=60, creationflags=im)
            if lan == 2:
                raise


def xuat_pdf(duong_docx: str, duong_pdf: str, thoi_han: int = 180) -> dict:
    if os.name != 'nt':
        return {'ok': False, 'loi': 'Chỉ tự xuất PDF được trên Windows có Microsoft Word.', 'so_trang': None}
    tmp = tempfile.mkdtemp(prefix='vatly_pdf_')
    try:
        vao, ra = os.path.join(tmp, 'vao.docx'), os.path.join(tmp, 'ra.pdf')
        chep_khong_nen(duong_docx, vao)
        try:
            for lan in (1, 2):                              # Word thỉnh thoảng hỏng ngang không kèm lí do, lần sau lại chạy (gặp 29/12/2026)
                kq = json.loads(goi_word(_CON, [vao, ra], thoi_han).splitlines()[-1])
                if (kq['ok'] and os.path.exists(ra)) or kq['loi'] in _LOI:
                    break
                time.sleep(2)
        except subprocess.TimeoutExpired:
            return {'ok': False, 'loi': f'Word không trả lời sau hai lần, mỗi lần {thoi_han} giây: chưa xuất PDF.', 'so_trang': None}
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
