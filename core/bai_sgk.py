# -*- coding: utf-8 -*-
"""Danh sách BÀI trong sách Vật lí Kết nối tri thức 10, 11, 12: mã clip L10-B18-C001 lấy số bài ở đây.

Tên bài đối chiếu hai nguồn (loigiaihay.com, vietjack.com) ngày 30/12/2026. Sách đổi số bài thì clip cũ
GIỮ mã cũ (mã là tên riêng của clip, không phải chỗ tra bài); chỉ clip mới lấy số bài mới.

Mỗi bài: số · tên trong sách · nhãn ngắn in trên góc video (≤ 20 kí tự, dài hơn thì đè lên tiêu đề cảnh) · từ khoá
để app đoán bài của một câu (Thầy luôn đổi được). Bài 0 = chuyên đề, nâng cao, không thuộc bài nào."""
import re
import unicodedata

_L10 = """
1|Làm quen với Vật lí|Làm quen Vật lí|
2|Các quy tắc an toàn trong phòng thực hành Vật lí|An toàn thực hành|quy tắc an toàn; phòng thực hành
3|Thực hành tính sai số trong phép đo. Ghi kết quả đo|Sai số phép đo|sai số; phép đo; kết quả đo; dụng cụ đo
4|Độ dịch chuyển và quãng đường đi được|Độ dịch chuyển|độ dịch chuyển; quãng đường đi được
5|Tốc độ và vận tốc|Tốc độ và vận tốc|tốc độ trung bình; vận tốc trung bình; tốc độ tức thời; vận tốc tức thời; vận tốc tổng hợp; dòng nước; xuôi dòng; ngược dòng
6|Thực hành: Đo tốc độ của vật chuyển động|Đo tốc độ|cổng quang điện; đo tốc độ
7|Đồ thị độ dịch chuyển – thời gian|Đồ thị chuyển động|đồ thị độ dịch chuyển; đồ thị (d - t); đồ thị toạ độ
8|Chuyển động biến đổi. Gia tốc|Gia tốc|gia tốc trung bình; chuyển động biến đổi; độ biến thiên vận tốc
9|Chuyển động thẳng biến đổi đều|Biến đổi đều|biến đổi đều; nhanh dần đều; chậm dần đều; hãm phanh; đồ thị vận tốc
10|Sự rơi tự do|Rơi tự do|rơi tự do; thả rơi; chạm đất
11|Thực hành: Đo gia tốc rơi tự do|Đo gia tốc rơi|đo gia tốc rơi tự do
12|Chuyển động ném|Chuyển động ném|ném ngang; ném xiên; ném lên; tầm xa; tầm bay
13|Tổng hợp và phân tích lực. Cân bằng lực|Cân bằng lực|tổng hợp lực; phân tích lực; hợp lực; cân bằng lực; lực đồng quy; hai lực thành phần
14|Định luật 1 Newton|Định luật 1 Newton|định luật 1 newton; định luật i newton; quán tính
15|Định luật 2 Newton|Định luật 2 Newton|định luật 2 newton; định luật ii newton; gia tốc mà lực
16|Định luật 3 Newton|Định luật 3 Newton|định luật 3 newton; định luật iii newton; định luật iii; lực và phản lực; phản lực
17|Trọng lực và lực căng|Trọng lực, lực căng|trọng lực; trọng lượng; lực căng; dây treo
18|Lực ma sát|Lực ma sát|ma sát; ma sát trượt; ma sát nghỉ; hệ số ma sát
19|Lực cản và lực nâng|Lực cản, lực nâng|lực cản; lực nâng; chất lưu; tốc độ giới hạn
20|Một số ví dụ về cách giải các bài toán thuộc phần động lực học|Động lực học|động lực học; phương pháp động lực học
21|Moment lực. Cân bằng của vật rắn|Moment lực|moment; mômen; momen; ngẫu lực; đòn bẩy; cánh tay đòn; trục quay; quay quanh; điểm tựa; bập bênh; bản lề; thanh chắn; cờ lê; cân bằng của vật rắn
22|Thực hành: Tổng hợp lực|Tổng hợp lực|thí nghiệm tổng hợp lực; hai lực song song; lực song song cùng chiều; song song cùng chiều; song song, cùng chiều; gánh; khiêng
23|Năng lượng. Công cơ học|Công cơ học|công cơ học; công của lực; thực hiện công; sinh công; chuyển hoá năng lượng
24|Công suất|Công suất|công suất
25|Động năng, thế năng|Động năng, thế năng|động năng; thế năng; mốc thế năng
26|Cơ năng và định luật bảo toàn cơ năng|Cơ năng|cơ năng; bảo toàn cơ năng
27|Hiệu suất|Hiệu suất|hiệu suất; năng lượng có ích; hao phí
28|Động lượng|Động lượng|động lượng; xung lượng
29|Định luật bảo toàn động lượng|Bảo toàn động lượng|bảo toàn động lượng; va chạm mềm; va chạm đàn hồi; va chạm; hệ kín
30|Thực hành: Xác định động lượng của vật trước và sau va chạm|Đo động lượng|đệm khí; xe trượt
31|Động học của chuyển động tròn đều|Chuyển động tròn|chuyển động tròn; tròn đều; tốc độ góc; chu kì quay; kim giờ; kim phút
32|Lực hướng tâm và gia tốc hướng tâm|Lực hướng tâm|lực hướng tâm; gia tốc hướng tâm; hướng tâm
33|Biến dạng của vật rắn|Biến dạng vật rắn|lực đàn hồi; độ biến dạng; độ dãn; độ giãn; giới hạn đàn hồi; hooke; độ cứng; biến dạng
34|Khối lượng riêng. Áp suất chất lỏng|Áp suất chất lỏng|khối lượng riêng; áp suất; áp suất chất lỏng; độ sâu
"""
_L11 = """
1|Dao động điều hoà|Dao động điều hoà|dao động điều hoà; li độ; dao động tuần hoàn
2|Mô tả dao động điều hoà|Mô tả dao động|biên độ; tần số góc; pha ban đầu; độ lệch pha; pha dao động; chu kì dao động
3|Vận tốc, gia tốc trong dao động điều hoà|Vận tốc, gia tốc|vận tốc cực đại; gia tốc cực đại; tốc độ cực đại; vận tốc trong dao động; gia tốc trong dao động; đồ thị gia tốc
4|Bài tập về dao động điều hoà|Bài tập dao động|con lắc lò xo; con lắc đơn
5|Động năng. Thế năng. Sự chuyển hoá năng lượng trong dao động điều hoà|Năng lượng dao động|cơ năng của con lắc; động năng; thế năng; năng lượng dao động; cơ năng
6|Dao động tắt dần. Dao động cưỡng bức. Hiện tượng cộng hưởng|Tắt dần, cưỡng bức|tắt dần; cưỡng bức; cộng hưởng; dao động riêng; dao động tự do
7|Bài tập về sự chuyển hoá năng lượng trong dao động điều hoà|Năng lượng dao động|
8|Mô tả sóng|Mô tả sóng|bước sóng; sóng cơ; tốc độ truyền sóng; phương trình sóng; nguồn sóng; phần tử sóng
9|Sóng ngang. Sóng dọc. Sự truyền năng lượng của sóng cơ|Sóng ngang, sóng dọc|sóng ngang; sóng dọc; cường độ sóng; truyền năng lượng
10|Thực hành: Đo tần số của sóng âm|Đo tần số âm|đo tần số; dao động kí
11|Sóng điện từ|Sóng điện từ|sóng điện từ; thang sóng; tia hồng ngoại; tia tử ngoại; tia x; tia gamma; sóng vô tuyến; ánh sáng nhìn thấy
12|Giao thoa sóng|Giao thoa sóng|giao thoa; khoảng vân; vân sáng; vân tối; young; y-âng; hai khe; cực đại giao thoa; nhiễu xạ
13|Sóng dừng|Sóng dừng|sóng dừng; nút sóng; bụng sóng; số bụng; số nút
14|Bài tập về sóng|Bài tập về sóng|
15|Thực hành: Đo tốc độ truyền âm|Đo tốc độ truyền âm|tốc độ truyền âm; cột không khí; cộng hưởng âm
16|Lực tương tác giữa hai điện tích|Lực điện|coulomb; cu-lông; culông; hai điện tích; điện tích điểm; lực tương tác; nhiễm điện; hằng số điện môi
17|Khái niệm điện trường|Điện trường|cường độ điện trường; điện trường; đường sức điện
18|Điện trường đều|Điện trường đều|điện trường đều; hai bản phẳng; hai bản kim loại; bản phẳng nhiễm điện
19|Thế năng điện|Thế năng điện|công của lực điện; thế năng điện; thế năng của điện tích
20|Điện thế|Điện thế|điện thế; hiệu điện thế giữa hai điểm
21|Tụ điện|Tụ điện|tụ điện; điện dung; ghép tụ; bộ tụ
22|Cường độ dòng điện|Cường độ dòng điện|cường độ dòng điện; điện lượng; êlectron dẫn; mật độ hạt; tốc độ trôi
23|Điện trở. Định luật Ohm|Định luật Ohm|định luật ohm; định luật ôm; điện trở suất; điện trở; đường đặc trưng vôn; vôn – ampe; mắc nối tiếp; mắc song song
24|Nguồn điện|Nguồn điện|suất điện động; điện trở trong; nguồn điện; ngắn mạch; pin; acquy
25|Năng lượng và công suất điện|Công suất điện|công suất điện; công suất tiêu thụ; điện năng; nhiệt lượng toả ra; năng lượng điện; tiền điện; jun – len-xơ
26|Thực hành: Đo suất điện động và điện trở trong của pin điện hoá|Đo suất điện động|đo suất điện động
"""
_L12 = """
1|Cấu trúc của chất. Sự chuyển thể|Sự chuyển thể|sự chuyển thể; nóng chảy; đông đặc; bay hơi; ngưng tụ; sự sôi; thăng hoa; cấu trúc của chất; chất rắn kết tinh; chất rắn vô định hình
2|Nội năng. Định luật I của nhiệt động lực học|Nội năng|nội năng; nhiệt động lực học; truyền nhiệt; thực hiện công; nhận nhiệt lượng
3|Nhiệt độ. Thang nhiệt độ – nhiệt kế|Nhiệt độ|thang nhiệt độ; nhiệt kế; kelvin; celsius; độ không tuyệt đối; cân bằng nhiệt; fahrenheit
4|Nhiệt dung riêng|Nhiệt dung riêng|nhiệt dung riêng; đun nóng; nhiệt lượng kế
5|Nhiệt nóng chảy riêng|Nhiệt nóng chảy|nhiệt nóng chảy riêng; nước đá; làm tan
6|Nhiệt hoá hơi riêng|Nhiệt hoá hơi|nhiệt hoá hơi riêng; hoá hơi; hơi nước
7|Bài tập về vật lí nhiệt|Bài tập nhiệt|
8|Mô hình động học phân tử chất khí|Động học phân tử|chuyển động brown; brown; mô hình động học phân tử chất khí; phân tử khí; lực tương tác phân tử
9|Định luật Boyle|Định luật Boyle|boyle; đẳng nhiệt
10|Định luật Charles|Định luật Charles|charles; đẳng áp
11|Phương trình trạng thái của khí lí tưởng|Khí lí tưởng|phương trình trạng thái; clapeyron; đẳng tích; thông số trạng thái; khí lí tưởng; số mol
12|Áp suất khí theo mô hình động học phân tử. Quan hệ giữa động năng phân tử và nhiệt độ|Áp suất khí|động năng phân tử; động năng trung bình; động năng tịnh tiến; căn quân phương; hằng số boltzmann; mật độ phân tử
13|Bài tập về khí lí tưởng|Bài tập chất khí|
14|Từ trường|Từ trường|từ trường; đường sức từ; nam châm; la bàn; kim nam châm
15|Lực từ tác dụng lên dây dẫn mang dòng điện. Cảm ứng từ|Lực từ|lực từ; cảm ứng từ; dây dẫn mang dòng điện; quy tắc bàn tay trái
16|Từ thông. Hiện tượng cảm ứng điện từ|Cảm ứng điện từ|từ thông; cảm ứng điện từ; dòng điện cảm ứng; suất điện động cảm ứng; lenz; len-xơ; faraday; khung dây; vòng dây kín
17|Máy phát điện xoay chiều|Dòng xoay chiều|xoay chiều; giá trị hiệu dụng; máy phát điện; điện áp hiệu dụng; khung dây quay
18|Ứng dụng hiện tượng cảm ứng điện từ|Ứng dụng cảm ứng|máy biến áp; dòng điện xoáy; foucault; đàn ghi ta điện; sạc không dây; vòng dây thứ cấp
19|Điện từ trường. Mô hình sóng điện từ|Điện từ trường|điện từ trường; điện trường xoáy; điện trường biến thiên; sóng điện từ
20|Bài tập về từ trường|Bài tập từ trường|
21|Cấu trúc hạt nhân|Cấu trúc hạt nhân|cấu trúc hạt nhân; nuclôn; nucleon; prôtôn; proton; nơtron; neutron; đồng vị; số khối; bán kính hạt nhân; kí hiệu hạt nhân
22|Phản ứng hạt nhân và năng lượng liên kết|Phản ứng hạt nhân|phản ứng hạt nhân; năng lượng liên kết; độ hụt khối; phân hạch; nhiệt hạch
23|Hiện tượng phóng xạ|Phóng xạ|phóng xạ; bán rã; độ phóng xạ; phân rã; tia α; tia β; hằng số phóng xạ
24|Công nghiệp hạt nhân|Công nghiệp hạt nhân|nhà máy điện hạt nhân; lò phản ứng; y học hạt nhân; điện hạt nhân
25|Bài tập về vật lí hạt nhân|Bài tập hạt nhân|
"""
KHAC = 'Chuyên đề, nâng cao'


def _doc(s):
    ra = []
    for d in s.strip().splitlines():
        so, ten, nhan, khoa = d.split('|')
        ra.append({'so': int(so), 'ten': ten, 'nhan': nhan, 'khoa': [x.strip() for x in khoa.split(';') if x.strip()]})
    return ra


BAI = {10: _doc(_L10), 11: _doc(_L11), 12: _doc(_L12)}


def la_ten_bai(s: str) -> bool:
    """Chữ này là TÊN một bài học của sách (không tính số bài), không phải đề bài: "Định luật 1 Newton", "Moment lực. Cân bằng của vật rắn"."""
    chi = lambda x: re.sub(r'[^0-9a-zà-ỹđ]+', '', _gon(x))
    s = chi(s)
    return len(s) >= 6 and any(s == t or (len(s) >= 12 and (t.startswith(s) or s.startswith(t) and len(s) <= len(t) + 12)) for t in _TEN)


def ma_bai(lop: int, so: int) -> str:
    return f'L{int(lop)}-B{int(so):02d}'


def tach_ma_bai(s: str):
    """'L10-B18' → (10, 18); sai → None."""
    m = re.fullmatch(r'L(1[0-2])-B(\d{2})', s or '')
    if not m or not (m.group(2) == '00' or any(b['so'] == int(m.group(2)) for b in BAI[int(m.group(1))])):
        return None
    return int(m.group(1)), int(m.group(2))


def bai(ma: str) -> dict:
    """Thông tin một bài theo mã 'L10-B18'. Bài 0: chuyên đề."""
    x = tach_ma_bai(ma)
    if not x:
        raise ValueError(f'Không có bài {ma} trong sách')
    lop, so = x
    b = next((b for b in BAI[lop] if b['so'] == so), {'so': 0, 'ten': KHAC, 'nhan': f'Vật lí {lop}', 'khoa': []})
    return {'ma': ma, 'lop': lop, 'so': so, 'ten': b['ten'], 'nhan': b['nhan']}


def danh_sach() -> list:
    """Cho ô chọn bài trên giao diện: [{'lop': 10, 'bai': [{'ma','so','ten'}…]}…], chuyên đề đứng cuối."""
    return [{'lop': lop, 'bai': [{'ma': ma_bai(lop, b['so']), 'so': b['so'], 'ten': b['ten']} for b in ds]
             + [{'ma': ma_bai(lop, 0), 'so': 0, 'ten': KHAC}]} for lop, ds in BAI.items()]


def _gon(s: str) -> str:
    s = unicodedata.normalize('NFC', s or '').lower().replace('–', '-').replace('−', '-')
    # hoà / hòa, hoá / hóa, thuỷ / thủy: quy về cách đặt dấu của sách
    for a, b in (('òa', 'oà'), ('óa', 'oá'), ('ỏa', 'oả'), ('õa', 'oã'), ('ọa', 'oạ'), ('òe', 'oè'), ('óe', 'oé'), ('ủy', 'uỷ'), ('úy', 'uý'), ('ùy', 'uỳ')):
        s = s.replace(a, b)
    s = re.sub(r'\bkỳ\b', 'kì', re.sub(r'\blý\b', 'lí', s))
    return re.sub(r'\s+', ' ', s)


_TEN = [re.sub(r'[^0-9a-zà-ỹđ]+', '', _gon(b['ten'])) for ds in BAI.values() for b in ds]
_KHOA = {lop: [(b['so'], [_gon(k) for k in b['khoa']] + [_gon(b['ten'])]) for b in ds] for lop, ds in BAI.items()}


def doan_bai(cau: str, phan: str = '', tai_lieu: str = '', lop=None) -> str:
    """Đoán bài của một câu theo từ khoá: nội dung câu, tiêu đề phần (nặng hơn), tên tài liệu / chương.
    Không đủ căn cứ → '' (để Thầy chọn). Từ khoá dài thì riêng hơn nên nặng hơn: "bảo toàn động lượng" thắng "động lượng"."""
    nguon = ((_gon(cau), 1.0), (_gon(phan), 2.5), (_gon(tai_lieu), 2.0))
    diem = {}
    for l, ds in _KHOA.items():
        if lop and int(lop) in BAI and l != int(lop):
            continue
        for so, khoa in ds:
            tong = 0.0
            for chu, nang in nguon:
                if chu:
                    # mỗi chỗ trong câu chỉ tính cho từ khoá dài nhất phủ nó
                    con = chu
                    for k in sorted(set(khoa), key=len, reverse=True):
                        n = len(re.findall(r'(?<!\w)' + re.escape(k) + r'(?!\w)', con))
                        if n:
                            tong += nang * (1 + 0.35 * min(n - 1, 3)) * len(k.split()) ** 1.3
                            con = con.replace(k, ' ')
            if tong:
                diem[(l, so)] = tong
    if not diem:
        return ''
    xep = sorted(diem.items(), key=lambda x: (-x[1], x[0]))
    if len(xep) > 1 and xep[0][1] - xep[1][1] < 0.5:            # hai bài ngang nhau: không đoán bừa
        return ''
    return ma_bai(*xep[0][0])
