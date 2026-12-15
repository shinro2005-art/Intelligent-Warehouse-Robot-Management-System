# Hệ thống quản lý robot kho hàng thông minh

[English](README.md)

Chương trình mô phỏng viết bằng Python: tìm đường cho robot trong kho bằng các
thuật toán tìm kiếm của AI, và xếp lịch lấy hàng dưới dạng bài toán thỏa mãn
ràng buộc (CSP).

![Cửa sổ mô phỏng](docs/images/simulator.png)

- **Tìm đường:** BFS, DFS, UCS, Greedy Best-First Search và A* trên bản đồ lưới
  có vật cản và ô đi chậm, thêm hai thuật toán của Micromouse là Flood Fill và
  Explore (flood fill trong mê cung mà robot chỉ biết tường khi đi tới gần).
- **Mê cung Micromouse:** tường mỏng giữa các ô (ô vật cản vẫn giữ), mỗi ô có
  trọng số riêng, điểm lấy hàng ở bất kỳ đâu, bộ sinh mê cung ngẫu nhiên.
- **Đi chéo và khúc rẽ:** robot được đi chéo khi không có tường hay góc vật
  cản cản đường. Với bộ gắn bị chậm khi rẽ, hướng đi trở thành một phần của
  trạng thái, nên tuyến nhanh nhất có thể dài hơn tuyến ngắn nhất, như chú chuột
  Red Comet năm 2017.
- **Bộ gắn thêm:** không gắn gì, bánh xe đua, bánh xích, bộ bay và động cơ phản
  lực, mỗi loại có tốc độ, độ nhạy với mặt sàn, thời gian rẽ và thời gian khởi
  động riêng. Bộ lập kế hoạch chọn loại nhanh nhất cho từng chuyến.
- **Xếp lịch:** Backtracking, Backtracking + MRV, Backtracking + MRV + Forward
  Checking, và phần tùy chọn MAC dùng AC-3.
- **Tích hợp:** bộ xếp lịch dùng thời gian khứ hồi do bộ tìm đường tính ra.
  Không có thời gian di chuyển hay lịch nào được viết cứng trong mã.
- **Ba kết quả phân biệt rõ:** có lịch khả thi, *đã chứng minh* là bất khả thi
  kèm lý do, hoặc hết thời gian (timeout).
- **Mô phỏng:** sửa bản đồ, khung giờ, robot hay tác vụ, tính lại kế hoạch và
  xem lại từng chuyến đi.

Mọi thuật toán tìm kiếm và CSP đều được tự cài đặt trong dự án này.

![Mô phỏng đang chạy trên một mê cung ngẫu nhiên](docs/images/random_maze.png)

*Mô phỏng trên mê cung ngẫu nhiên 16 × 16 (**Random maze...**, seed 7, gỡ 25%
số tường, ba vùng mặt sàn, cho phép đi chéo, bộ gắn Auto). Ba robot đang chạy
trong khung giờ 1; bảng lịch cho biết mỗi chuyến dùng bộ gắn nào, phản lực hay
bánh xích, tùy bộ nào nhanh hơn cho tác vụ đó.*

## Yêu cầu

Python 3.10 trở lên, có Tkinter. Bộ cài Python chuẩn trên Windows và macOS đã
có sẵn Tkinter. Trên Debian hoặc Ubuntu, cài thêm bằng
`sudo apt install python3-tk`.

Ứng dụng chỉ dùng thư viện chuẩn. Phần kiểm thử cần `pytest`, phần vẽ biểu đồ
cần `matplotlib`:

```
python -m pip install -r requirements.txt
```

## Bắt đầu nhanh

Chạy các lệnh sau trong thư mục dự án.

| Lệnh | Mục đích |
| --- | --- |
| `python -m warehouse` | Mở cửa sổ mô phỏng |
| `python -m warehouse demo` | Chạy trình tự demo của đề bài ở dạng văn bản |
| `python -m warehouse plan` | Lập kế hoạch cho ví dụ của đề bài |
| `python -m warehouse plan data/scenarios/warehouse_large.json` | Lập kế hoạch cho kịch bản khác |
| `python -m warehouse route --goal A` | So sánh bảy thuật toán trên một tuyến đường |
| `python -m warehouse race data/scenarios/red_comet.json --goal A` | Tuyến ngắn nhất so với tuyến nhanh nhất, và mọi bộ gắn |
| `python -m warehouse plan data/scenarios/micromouse.json` | Lập kế hoạch trong mê cung; mỗi chuyến dùng bộ gắn nhanh nhất |
| `python -m warehouse maze --size 16 --seed 5 -o my_maze.json` | Sinh một kịch bản mê cung ngẫu nhiên |
| `python -m pytest` | Chạy toàn bộ kiểm thử |

Lịch mong đợi của ví dụ trong đề bài:

```
Robot  Slot 1 (16 min)  Slot 2 (12 min)  Slot 3 (16 min)
-----  ---------------  ---------------  ---------------
R1     A (16 min)       B (12 min)       Idle
R2     D (16 min)       C (8 min)        Idle
```

## Chạy lại thí nghiệm

```
python -m experiments.run_search
python -m experiments.run_csp
python -m experiments.run_maze
python -m experiments.charts
```

Lệnh đầu mất vài giây, lệnh thứ hai khoảng một phút, lệnh thứ ba vài phút. Các lệnh đọc dữ liệu đầu
vào đã lưu trong `data/experiments/` và ghi kết quả vào `results/`. Số nút, số
lời gọi và số lần quay lui luôn lặp lại đúng như cũ, trừ những lần chạy bị dừng
vì hết giờ. Thời gian chạy phụ thuộc vào máy tính.

Lệnh `python -m experiments.instances` tạo lại dữ liệu đầu vào từ các seed cố
định.

## Cấu trúc dự án

```
warehouse/      ứng dụng
  grid.py         bản đồ, tường, trọng số ô, mê cung dạng ASCII
  motion.py       bộ gắn, khúc rẽ và đi chéo: thời gian di chuyển
  search.py       Module 1: năm thuật toán tìm kiếm, Flood Fill, Explore
  racing.py       tuyến ngắn nhất so với tuyến nhanh nhất, bộ gắn tốt nhất
  maze.py         bộ sinh mê cung ngẫu nhiên, mê cung Red Comet
  csp.py          bộ giải CSP tổng quát: backtracking, MRV, FC, MAC, AC-3
  scheduler.py    Module 2: bài toán xếp lịch ở dạng CSP
  planner.py      tích hợp hai module
  validator.py    kiểm tra độc lập mọi kế hoạch
  simulation.py   vị trí robot theo thời gian
  scenario.py     đọc và kiểm tra dữ liệu JSON
  gui.py, gui_views.py, cli.py   giao diện người dùng
experiments/    bộ sinh dữ liệu, ba thí nghiệm, biểu đồ
data/           kịch bản mẫu và dữ liệu thí nghiệm
results/        kết quả đo, bảng tóm tắt và biểu đồ
tests/          kiểm thử tự động
docs/           tài liệu
```

## Tài liệu

| Tài liệu | English | Tiếng Việt |
| --- | --- | --- |
| Tổng quan | [README.md](README.md) | README.vi.md |
| Đặc tả yêu cầu | [SRS.md](docs/SRS.md) | [SRS.vi.md](docs/SRS.vi.md) |
| Thiết kế | [DESIGN.md](docs/DESIGN.md) | [DESIGN.vi.md](docs/DESIGN.vi.md) |
| Báo cáo: mô hình hóa, mã giả, kết quả, phân tích | [REPORT.md](docs/REPORT.md) | [REPORT.vi.md](docs/REPORT.vi.md) |
| Hướng dẫn sử dụng và kịch bản demo | [USER_GUIDE.md](docs/USER_GUIDE.md) | [USER_GUIDE.vi.md](docs/USER_GUIDE.vi.md) |

## Phạm vi

Thời gian bốc và dỡ hàng bằng 0, thời gian di chuyển là tất định. Tốc độ của
các bộ gắn là giả định minh họa, không phải số đo thật. Tránh va chạm
giữa các robot, điều khiển robot vật lý và lịch tối ưu toàn cục nằm ngoài phạm
vi, đúng như đề bài.

## Tài liệu tham khảo

Russell, S. J., & Norvig, P. (2022). *Artificial Intelligence: A Modern
Approach* (4th ed., Global Edition). Pearson. Chương 3, 4 (mục 4.5, tìm kiếm
trực tuyến) và 5.

### Micromouse

Luật mê cung, thuật toán flood fill và dạng cải tiến được dùng trong các cuộc
thi, và cuộc đua năm 2017 của Red Comet. Các số liệu về Red Comet lấy từ nguồn
thứ cấp (Micromouse Online, Veritasium).

Law, G. (2013). Quantitative comparison of flood fill and modified flood fill
algorithms. *International Journal of Computer Theory and Engineering, 5*(3),
503–508. https://marsuniversity.github.io/ece387/FloodFill.pdf

IEEE Region 1. (2016). *Micromouse competition guideline*.
https://ewh.ieee.org/reg/1/sac/assets/Documents/2016/2016-R1-Micromouse-Guideline.pdf

IEEE at UC Irvine. *Micromouse: flood fill*.
https://ieee.ics.uci.edu/micromouse/floodfill.html

Micromouse Online. (2017, November 26). *Japan Micromouse 2017*.
https://micromouseonline.com/2017/11/26/japan-micromouse-2017/

Veritasium. (2023). *The fastest maze-solving competition on Earth* [Video].
https://www.veritasium.com/videos/2023/6/6/the-fastest-maze-solving-competition-on-earth

Wikipedia. *Micromouse*. https://en.wikipedia.org/wiki/Micromouse
