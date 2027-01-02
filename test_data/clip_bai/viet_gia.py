# -*- coding: utf-8 -*-
"""Chạy viet.py của VideoStudio với AI GIẢ (không mạng, không tốn tiền) cho test_clip_bai.py và khi thử giao diện.
Lượt viết đầu cố ý sai một chỗ (lời đọc có chữ số) để thử vòng máy soát → AI sửa. Đề có chữ GIAHONG: AI báo lỗi; GIAHETTIEN: khóa hết tiền;
GIASUAHONG: viết được nhưng lượt sửa thì quá tải."""
import os
import re
import sys
import threading
import time

APP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, APP)
os.environ['VATLY_APP'] = APP
import config  # noqa: E402

sys.path.insert(0, os.path.join(config.VIDEO_STUDIO, 'ai_video_studio', 'cong_cu', 'clip_ai'))
import viet  # noqa: E402

LAN, KHOA = {}, threading.Lock()
KB = r'''[kieu: giai_bai]
[hieu_ung: tay]
// DAP_AN: {dap}
// SOAT: đề không nói rõ mặt sàn nằm ngang
[cau: {nhan}; {dang}]
[mau: F_{{\mathrm{{ms}}}}=ms; F=keo; P=p; N=n]
{y}

# Đẩy đều một vật trên sàn
Chào các em, chúng ta cùng giải một bài về lực ma sát.
## Đọc đề
[de: {de}]
[gach: {gach}; mấu chốt]
[nx: Trượt đều: gia tốc bằng 0]
Điểm mấu chốt là vật trượt đều, nên gia tốc bằng {khong}.
## Vẽ các lực tác dụng lên vật
[hinh_ve: khoi_luc; F=60; ms=60; P=200; N=200; o=30; day=1]
[nx: Trọng lực và phản lực]
[chi: p, n]
Trọng lực hướng xuống, phản lực hướng lên.
[nx: Lực đẩy và lực ma sát]
[chi: keo, ms]
Lực đẩy cùng chiều chuyển động, lực ma sát thì ngược lại.
[chi: *]
Bốn lực này cân bằng nhau.
## Phương pháp chung
[pp: Viết phương trình lực theo phương ngang]
Ta xét các lực theo phương ngang.
[pp: Suy ra lực ma sát]
Từ đó suy ra lực ma sát.
## Tìm lực ma sát
[ap: Định luật I Newton; \vec{{F}}_{{\mathrm{{hl}}}} = \vec{{0}}; Vật lí 10 – Bài 14]
Áp dụng định luật một Niu tơn theo phương ngang.
$$ \vec{{F}} + \vec{{F}}_{{\mathrm{{ms}}}} + \vec{{P}} + \vec{{N}} = \vec{{0}} $$
Tổng các vectơ lực bằng không, ta chiếu lên chiều chuyển động.
$$ F - F_{{\mathrm{{ms}}}} = 0 \Rightarrow F_{{\mathrm{{ms}}}} = F $$
Lực đẩy trừ lực ma sát bằng không, nên lực ma sát bằng lực đẩy.
$$ F_{{\mathrm{{ms}}}} = 60\ \mathrm{{N}} $$
Lực ma sát bằng sáu mươi niu tơn.
{dap_an}## Chỗ các em hay sai
[hay_sai: Lấy lực ma sát bằng trọng lực; Lực ma sát bằng lực đẩy]
Các em hay nhầm lực ma sát với trọng lực.
[hay_sai: Cho rằng có lực đẩy thì có gia tốc; Hợp lực bằng 0 thì a = 0]
Có lực đẩy chưa chắc có gia tốc, phải xét hợp lực.
## Toàn bộ lời giải
[loi_giai: *]
Đây là toàn bộ lời giải.
'''


def goi(prompt, model, khoa, system=None, images=None, effort=None, **_):
    time.sleep(float(os.environ.get('VIET_GIA_CHO', '0.05')))
    de, *y = re.split(r'\n(?=[A-Da-d][.)] )', re.search(r'<de>\n(.*?)\n</de>', prompt, re.S).group(1))
    if 'GIAHETTIEN' in de:
        raise RuntimeError('Error code: 400 - Your credit balance is too low to access the Anthropic API')
    if 'GIAHONG' in de or 'GIASUAHONG' in de and 'Kịch bản bạn vừa viết' in prompt:
        raise RuntimeError('Error code: 529 - overloaded_error')
    viet.A.CLAUDE_DEM.append((model, 1500, 9000, 3000, 0))
    if 'KET_QUA' in prompt:
        return 'Giải…\nNGHI_VAN: đề không nói mặt sàn ngang\nKET_QUA: ' + ('A' if y else '60 N')
    with KHOA:
        LAN[de] = LAN.get(de, 0) + 1
    dang, nhan = re.search(r'Dạng: `(.+?)`', prompt).group(1), re.search(r'Nhãn câu: `(.+?)`', prompt).group(1)
    ys = '\n'.join(f"[y: {x[0]}; {x[2:].strip()}; {'Đ' if x[0] == 'A' else 'S'}]" for x in y)
    return KB.format(dap='A' if y else '60 N', dang=dang, nhan=nhan, de=de, gach=' '.join(de.split()[:3]).strip('.,;:'), y=ys, khong='0' if LAN[de] == 1 else 'không',
                     dap_an='## Đáp án\n[xet: *]\nLực ma sát bằng sáu mươi niu tơn.\nChọn đáp án A.\n' if y else '')


viet.A._call_claude = goi
viet.get_settings = lambda: {'claude_api_key': 'sk-ant-gia'}
if os.environ.get('VIET_GIA_KHONG_CHUP'):
    viet.chup_canh = lambda *_: ''
if __name__ == '__main__':
    viet.main()
