# Hướng dẫn sử dụng

[English](USER_GUIDE.md)

Giao diện dùng tiếng Anh. Tên các nút được giữ nguyên trong tài liệu này để dễ
đối chiếu.

## 1. Khởi động

```
python -m warehouse
```

Cửa sổ mở ra với ví dụ của đề bài, đã lập sẵn kế hoạch. Để mở kịch bản khác, hãy
chọn trong danh sách **Scenario**, bấm **Open...**, hoặc ghi tên tệp trên dòng
lệnh: `python -m warehouse gui my_scenario.json`.

| Kịch bản mẫu | Minh họa |
| --- | --- |
| `example.json` | Ví dụ của đề bài, khả thi |
| `warehouse_large.json` | Kho 10 × 16, 3 robot, 4 khung giờ, 10 tác vụ, khả thi |
| `infeasible_short_slot.json` | Slot 1 chỉ có 15 phút |
| `infeasible_conflict.json` | Từng tác vụ đều xếp được, nhưng A và D cần cùng một robot trong cùng khung giờ |
| `infeasible_unreachable.json` | Điểm lấy hàng D bị vây kín |
| `timeout_hard.json` | 13 tác vụ cho 12 chỗ; việc tìm kiếm chạm giới hạn thời gian |

## 2. Route planner: tìm đường (bên trái)

![Cửa sổ với ví dụ của đề bài](images/simulator.png)

- Chọn **Algorithm** (thuật toán), **Task** (tác vụ) và **Direction** (chiều đi
  hoặc chiều về). Bản đồ hiện tuyến đường; dòng bên dưới ghi số bước, thời gian
  một chiều và thời gian khứ hồi.
- Bảng phía dưới so sánh cả năm thuật toán trên cùng tuyến.
- **Show expanded cells** đánh dấu các ô mà thuật toán đang chọn đã mở rộng.

Màu trên bản đồ: xanh dương = depot, xanh lá = điểm lấy hàng, vàng = ô chậm, xám
= vật cản. Số trong ô là thời gian để đi vào ô đó.

### Sửa bản đồ

Chọn công cụ bên cạnh **Edit map** rồi bấm vào một ô. Giữ chuột và kéo để tô
nhiều ô. Chọn **Off** khi đã sửa xong.

- **Depot** di chuyển depot.
- **Pickup** thêm điểm lấy hàng với chữ cái còn trống tiếp theo. Muốn di chuyển
  một điểm đã có, hãy chọn chữ cái của nó trong danh sách cạnh công cụ trước.
- Bấm vào điểm lấy hàng bằng công cụ khác sẽ xóa điểm đó. Kéo chuột thì không.

## 3. Task scheduler: xếp lịch (bên phải)

Sau mỗi thay đổi, hãy bấm **Recompute plan**. Trước khi bấm, trạng thái ghi
*Input changed* và lịch cũ chuyển sang màu xám.

| Trạng thái | Ý nghĩa |
| --- | --- |
| Feasible assignment | Đã tìm thấy lịch. Danh sách kiểm tra hiện từng quy tắc. |
| Infeasible | Đã chứng minh không có lịch nào. Lý do được liệt kê. |
| Timeout | Đã hết thời gian cho phép. Có thể có lịch, cũng có thể không. |

Bấm vào một tác vụ trong lịch để xem tuyến đường của nó.

- **Slots, robots, tasks:** đổi độ dài khung giờ, đánh dấu những khung giờ robot
  sẵn sàng, thêm hoặc bớt khung giờ và robot. Để sửa một tác vụ, hãy chọn nó, đổi
  các ô nhập rồi bấm **Save task**. Nhập tên mới sẽ tạo tác vụ mới. Nhiều giá trị
  cách nhau bằng dấu phẩy, ví dụ `R1, R2`.
- **Compare CSP methods:** giải đầu vào hiện tại bằng cả bốn phương pháp.

## 4. Mô phỏng

![Mô phỏng tại phút 5,5](images/simulation.png)

Bấm **Play** hoặc kéo thanh trượt. Mỗi robot chạy chuyến khứ hồi trong khung giờ
của mình, với màu riêng. Bản đồ hiện các tuyến của khung giờ hiện tại. Robot đi
chậm lại ở ô chậm. Danh sách bên phải chọn tốc độ, tính bằng số phút mô phỏng
trong mỗi giây.

## 5. Dòng lệnh

| Lệnh | Mục đích |
| --- | --- |
| `python -m warehouse plan FILE` | Tuyến đường, lịch và phần kiểm tra |
| `... plan FILE --method BT --time-limit 5` | Chọn phương pháp CSP và giới hạn tính bằng giây |
| `... plan FILE --trace` | Liệt kê thêm từng bước di chuyển kèm số phút |
| `python -m warehouse route FILE --goal A` | So sánh các thuật toán từ depot đến điểm A |
| `... route FILE --start 2,1 --goal 4,4 --algorithm BFS` | Một thuật toán giữa hai ô (hàng,cột), kèm hình vẽ |
| `python -m warehouse demo` | Trình tự demo ở dạng văn bản |

Nếu không ghi `FILE`, chương trình dùng ví dụ của đề bài. Mã thoát của `plan`:
0 = khả thi, 1 = bất khả thi, 2 = lỗi đầu vào, 3 = hết giờ.

Định dạng đầu vào được mô tả trong [SRS](SRS.vi.md#5-định-dạng-đầu-vào).

## 6. Kịch bản demo trực tiếp

Khoảng năm phút, theo đúng trình tự trong đề bài.

| Bước | Thao tác | Điều cần nêu |
| --- | --- | --- |
| 1 | Mở `example.json`. Đổi **Algorithm** giữa BFS và A* với Task A. | BFS: 4 bước, 12 phút. A*: 8 bước, 8 phút. UCS có cùng chi phí với A* nhưng mở rộng nhiều ô hơn (17 so với 10). |
| 2 | Lần lượt chọn Task B, C và D. | Thời gian khứ hồi: 16, 12, 8 và 16 phút. |
| 3 | Cho xem lịch và phần kiểm tra. Bấm **Play**. | A và D cùng chạy ở Slot 1 trên hai robot khác nhau, B chạy sau A, C dùng R2. |
| 4 | Đổi Slot 1 thành 15 rồi tính lại. | Bất khả thi: Task A cần 16 phút và chỉ được dùng Slot 1. Task D cũng không xếp được. |
| 5 | Trả Slot 1 về 16. Bỏ dấu của R2 ở Slot 2 rồi tính lại. | Khả thi trở lại: C chuyển sang Slot 3. |
| 6 | Đánh dấu lại R2. Vẽ vật cản tại ô (1, 0), ngay dưới depot, rồi tính lại. | Mọi tuyến giờ phải qua các ô chậm. A mất 24 phút: bất khả thi. |
| 7 | Mở `timeout_hard.json`, đặt giới hạn là 3 rồi tính lại. | Timeout chứ không phải bất khả thi: chưa chứng minh được gì. |
| 8 | Mở `warehouse_large.json`, vào **Compare CSP methods** → **Compare**. | Ở đây backtracking cơ bản nhanh nhất. MRV tốn thời gian khi không có ngõ cụt nào để tránh. |

Phương án dự phòng không cần cửa sổ: `python -m warehouse demo`.

## 7. Xử lý sự cố

| Thông báo | Cách xử lý |
| --- | --- |
| *Please correct the input* | Nội dung thông báo nêu rõ chỗ sai, ví dụ điểm lấy hàng đã bị xóa khỏi bản đồ nhưng vẫn có tác vụ dùng. |
| `No module named '_tkinter'` hoặc `'tkinter'` | Cài Tkinter (Debian hoặc Ubuntu: `sudo apt install python3-tk`) hoặc dùng dòng lệnh. |
| `No module named warehouse` | Chạy lệnh trong thư mục dự án. |
| Kết quả luôn là timeout | Tăng giới hạn thời gian, hoặc chọn BT+MRV+FC hay BT+MRV+MAC. |
