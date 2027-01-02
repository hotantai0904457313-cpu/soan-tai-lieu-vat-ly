# -*- coding: utf-8 -*-
"""Chạy dung_lo.py THẬT của VideoStudio (bằng studio-env) với giọng giả và bộ dựng hình giả, cho test_clip_bai.py và khi bấm thử giao diện.
Kịch bản có chữ GIAGIONG: tạo giọng hỏng; GIADUNG: dựng hình hỏng; GIALA: máy soát thấy điều lạ. DUNG_GIA_CHO: giây mỗi bước; DUNG_GIA_VIDEO: tệp MP4 dùng làm video.
Không bao giờ tắt máy thật (chỉ ghi tệp _da_tat_may trong kho thử); cửa sổ đếm ngược vẽ ngầm, trừ khi đặt DUNG_GIA_HIEN_CUA_SO."""
import importlib.util
import os
import shutil
import sys
import time
from pathlib import Path

x = importlib.util.spec_from_file_location('cau_hinh_app', Path(__file__).resolve().parents[2] / 'config.py')      # không cho thư mục app soạn đề vào sys.path: app.py của nó trùng tên gói app của VideoStudio
cau_hinh = importlib.util.module_from_spec(x)
x.loader.exec_module(cau_hinh)
GOC = Path(cau_hinh.VIDEO_STUDIO) / 'ai_video_studio'
KHO = Path(os.environ['KHO_CLIP'])
assert KHO.resolve() != Path(cau_hinh.VIDEO_STUDIO, 'clip_bai_tap').resolve(), 'đồ giả không được chạy trên kho thật'
os.environ['CLIP_TAT_MAY_GIA'] = str(KHO / '_da_tat_may')
if not os.environ.get('DUNG_GIA_HIEN_CUA_SO'):
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
sys.path[:0] = [str(GOC), str(GOC / 'cong_cu' / 'clip_ai')]
import dung_lo  # noqa: E402

CHO = float(os.environ.get('DUNG_GIA_CHO') or .03)
CFG = {**dung_lo.config.nap(), 'thu_muc_du_an': str(KHO / '_du_an')}


class MayGia:
    han_cau = timeout_nap = 1

    def dong(self):
        pass


def tao_giong(self, da, **_):
    cau = [s for c in da.du_lieu['canh'] for s in c['cau']]
    for i, s in enumerate(cau):
        self._kiem_huy()
        if s.get('wav'):
            continue
        if 'GIAGIONG' in da.du_lieu['kich_ban_goc'] and i == 1:
            raise RuntimeError('VieNeu không trả lời')
        time.sleep(CHO)
        s.update(wav='am_thanh/x.wav', dai=round(max(1, len(s['doc']) / 16), 2))
        self.tien_do(100 * (i + 1) / len(cau), '')


def chay_nghe(lenh, cwd, nghe, im, thoi):
    da = dung_lo.project_manager.mo(lenh[-1])
    d, vb = da.du_lieu, da.du_lieu['kich_ban_goc']
    for p in range(48, 96, 2):
        if thoi():
            return None, ''
        time.sleep(CHO * 2)
        nghe(f'[{p:3d}%] Chụp khung hình')
    if 'GIADUNG' in vb:
        return 1, 'Lỗi: hết bộ nhớ'
    f = da.p('xuat', 'v.mp4')
    if os.environ.get('DUNG_GIA_VIDEO'):
        shutil.copy2(os.environ['DUNG_GIA_VIDEO'], f)
    else:
        f.write_bytes(os.urandom(700_000))
    d['xuat'].update(mp4='xuat/v.mp4', engine='hyperframes', thoi_luong=round(sum(s['dai'] for c in d['canh'] for s in c['cau']) + 10, 2))
    da.luu()
    return 0, ''


mo_that = dung_lo.mo_du_an


def mo_du_an(cfg, tm, q, vb, cu):
    """Kho thử chép từ kho thật vẫn ghi đường dẫn dự án thật của Thầy: không bao giờ mở dự án ngoài kho thử."""
    ngoai = cu.get('du_an') and not Path(cu['du_an']).resolve().is_relative_to(KHO.resolve())
    return mo_that(cfg, tm, q, vb, {} if ngoai else cu)


def soat(cfg, video, thu_muc):
    return {'tin': {}, 'nhac': ['Im lặng 6 giây ở phút 0:29'] if 'GIALA' in dung_lo.project_manager.mo(thu_muc).du_lieu['kich_ban_goc'] else []}


dung_lo.config.nap = lambda: CFG
dung_lo.voice_engine.tao_engine = lambda cfg: MayGia()
dung_lo.pipeline.Pipeline.tao_giong = tao_giong
dung_lo.chay_nghe = chay_nghe
dung_lo.mo_du_an = mo_du_an
dung_lo.soat_video.soat = soat
dung_lo.hyperframes_engine.kiem_tra = lambda cfg: {'san_sang': True, 'loi': ''}
if __name__ == '__main__':
    sys.exit(dung_lo.main())
