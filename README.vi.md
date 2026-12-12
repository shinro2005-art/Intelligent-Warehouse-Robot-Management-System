# Hệ thống quản lý robot kho hàng thông minh

[English](README.md)

Chương trình mô phỏng viết bằng Python: tìm đường cho robot trong kho bằng các
thuật toán tìm kiếm của AI, và xếp lịch lấy hàng dưới dạng bài toán thỏa mãn
ràng buộc (CSP).

![Cửa sổ mô phỏng](docs/images/simulator.png)

- **Tìm đường:** BFS, DFS, UCS, Greedy Best-First Search và A* trên bản đồ lưới
  có vật cản và ô đi chậm.
- **Xếp lịch:** Backtracking, Backtracking + MRV, Backtracking + MRV + Forward
  Checking, và phần tùy chọn MAC dùng AC-3.
- **Tích hợp:** bộ xếp lịch dùng thời gian khứ hồi do bộ tìm đường tính ra.
  Không có thời gian di chuyển hay lịch nào được viết cứng trong mã.
- **Ba kết quả phân biệt rõ:** có lịch khả thi, *đã chứng minh* là bất khả thi
  kèm lý do, hoặc hết thời gian (timeout).
- **Mô phỏng:** sửa bản đồ, khung giờ, robot hay tác vụ, tính lại kế hoạch và
  xem lại từng chuyến đi.

Mọi thuật toán tìm kiếm và CSP đều được tự cài đặt trong dự án này.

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
| `python -m warehouse route --goal A` | So sánh năm thuật toán trên một tuyến đường |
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
python -m experiments.charts
```

Lệnh đầu mất vài giây, lệnh thứ hai khoảng một phút. Các lệnh đọc dữ liệu đầu
vào đã lưu trong `data/experiments/` và ghi kết quả vào `results/`. Số nút, số
lời gọi và số lần quay lui luôn lặp lại đúng như cũ, trừ những lần chạy bị dừng
vì hết giờ. Thời gian chạy phụ thuộc vào máy tính.

Lệnh `python -m experiments.instances` tạo lại dữ liệu đầu vào từ các seed cố
định.

## Cấu trúc dự án

```
warehouse/      ứng dụng
  grid.py         bản đồ, chi phí từng ô
  search.py       Module 1: năm thuật toán tìm kiếm
  csp.py          bộ giải CSP tổng quát: backtracking, MRV, FC, MAC, AC-3
  scheduler.py    Module 2: bài toán xếp lịch ở dạng CSP
  planner.py      tích hợp hai module
  validator.py    kiểm tra độc lập mọi kế hoạch
  simulation.py   vị trí robot theo thời gian
  scenario.py     đọc và kiểm tra dữ liệu JSON
  gui.py, gui_views.py, cli.py   giao diện người dùng
experiments/    bộ sinh dữ liệu, hai thí nghiệm, biểu đồ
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

Thời gian bốc và dỡ hàng bằng 0, thời gian di chuyển là tất định. Tránh va chạm
giữa các robot, điều khiển robot vật lý và lịch tối ưu toàn cục nằm ngoài phạm
vi, đúng như đề bài.

## Tài liệu tham khảo

Russell, S. J., & Norvig, P. (2022). *Artificial Intelligence: A Modern
Approach* (4th ed., Global Edition). Pearson. Chương 3 và 5.
