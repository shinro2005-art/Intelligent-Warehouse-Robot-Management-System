# Thiết kế

[English](DESIGN.md)

Tài liệu này giải thích cách tổ chức mã nguồn và lý do. Phần mô hình hóa và mã
giả của các thuật toán nằm trong [báo cáo](REPORT.vi.md).

## 1. Các module

Mỗi module chỉ dùng những module nằm phía trên nó trong bảng.

| Module | Nhiệm vụ |
| --- | --- |
| `grid.py` | `GridMap`: các ô, chi phí, depot, điểm lấy hàng. Từ chối bản đồ sai định dạng. |
| `search.py` | `RouteProblem` (bài toán tìm kiếm), năm thuật toán, `find_route` |
| `csp.py` | `CSP`, `solve`, `ac3`. Không biết gì về robot. |
| `scenario.py` | `Scenario`, `Robot`, `Task`; đọc và kiểm tra JSON |
| `scheduler.py` | Dựng miền giá trị và ràng buộc, gọi `solve`, giải thích khi bất khả thi |
| `validator.py` | Kiểm tra lại từ đầu một kế hoạch đã hoàn thành |
| `planner.py` | `make_plan`: tuyến đường → xếp lịch → kiểm tra |
| `simulation.py` | Vị trí robot tại một phút cho trước |
| `cli.py`, `gui.py`, `gui_views.py` | Giao diện người dùng, không chứa logic lập kế hoạch |

```
JSON ─> Scenario ─> make_plan ──> find_route (A*, chiều đi và chiều về)
                        │               │ số phút khứ hồi
                        │               v
                        ├─────────> schedule ─> build_domains ─> build_csp ─> solve
                        │               │ lịch
                        │               v
                        ├─────────> validate
                        v
                      Plan ─> Simulation ─> cửa sổ hoặc văn bản
```

## 2. Các quyết định chính

### Chỉ thuật toán tối ưu mới được cấp dữ liệu cho bộ xếp lịch

`make_plan` chỉ nhận A* và UCS. Nếu dùng tuyến đường của BFS, Task A mất 24 phút
thay vì 16 và ví dụ sẽ bị báo là bất khả thi. Đó không phải là chứng minh, vì
vẫn có tuyến nhanh hơn. Các thuật toán còn lại dùng được ở phần xem tuyến đường
và trong Thí nghiệm 1.

### Chiều đi và chiều về được tìm riêng

Chi phí của một bước phụ thuộc vào ô được đi vào, nên chi phí của một tuyến và
tuyến ngược lại chênh nhau `cost(depot) - cost(pickup)`. Ở đây cả hai ô đều mất
1 phút nên hai chiều luôn bằng nhau. Chương trình vẫn tính chiều về, để kết quả
không phụ thuộc vào tính chất này.

### Ràng buộc đơn được áp dụng trước khi tìm kiếm

`build_domains` loại mọi cặp (robot, khung giờ) vi phạm ràng buộc đơn (node
consistency, mục 5.2.1). Mọi phương pháp giải đều bắt đầu từ cùng các miền giá
trị. Nếu có miền rỗng thì bài toán bất khả thi mà không cần tìm kiếm, và bộ giải
báo 0 lời gọi.

Cột "Feasible slots" còn tính cả thứ tự trước sau, giống như trong đề bài. Cột
này chỉ để hiển thị. Các bộ giải không nhận phần thu hẹp thêm này, vì nó sẽ che
mất sự khác biệt mà Thí nghiệm 2 muốn đo.

### Bất khả thi và timeout là hai kết quả khác nhau

`solve` chỉ trả về INFEASIBLE khi phép đệ quy đã quay về từ gốc. Khi hết giờ,
một ngoại lệ nội bộ thoát khỏi phép đệ quy và trạng thái là TIMEOUT. Thời gian
được kiểm tra ở mỗi lời gọi đệ quy và mỗi giá trị được thử.

### Kiểm tra độc lập

`validator.py` không dùng bộ giải, không dùng các ràng buộc CSP và cũng không
dùng chi phí do phần tìm kiếm báo. Nó tính lại chi phí từng tuyến từ bản đồ và
kiểm tra lại từng quy tắc. Nếu phần tìm kiếm hoặc bộ giải có lỗi, lỗi sẽ hiện
trong cửa sổ dưới dạng một mục kiểm tra không đạt.

### Quy ước chung cho mọi thuật toán tìm kiếm

- Kiểm tra đích khi nút được lấy ra khỏi frontier. Sách cho phép BFS kiểm tra
  sớm hơn (hình 3.9). Ở đây không dùng cách đó, để số nút mở rộng so sánh được
  với nhau.
- Một nút được tính là đã mở rộng khi các nút kế tiếp của nó được sinh ra. Nút
  đích không được tính.
- Các nút kế tiếp được sinh theo thứ tự lên, xuống, trái, phải.
- Khi độ ưu tiên bằng nhau, nút vào trước ra trước. Riêng A* ưu tiên h nhỏ hơn
  trước.
- UCS và A* đưa một trạng thái trở lại frontier khi tìm thấy đường rẻ hơn đến nó
  (hình 3.7). Greedy thì không: đường rẻ hơn không làm h thay đổi, còn mở lại có
  thể khiến một ô bị mở rộng nhiều lần.

### Lịch có tính tất định

Các tác vụ được xét theo thứ tự trong đầu vào, giá trị được sắp theo khung giờ
rồi đến robot. Khi MRV gặp các biến ngang nhau, biến đứng trước trong đầu vào
được chọn. Vì vậy cùng một đầu vào luôn cho cùng một lịch.

### Thời gian trong mô phỏng

Đi vào ô có chi phí c mất c phút. Do đó robot đi vào ô chậm di chuyển chậm hơn
năm lần. Khung giờ sau bắt đầu khi khung giờ trước kết thúc, và robot về sớm thì
chờ ở depot.

## 3. Cửa sổ giao diện

Cửa sổ chỉnh sửa một tài liệu JSON. Nút *Recompute plan* kiểm tra tài liệu này
rồi lập kế hoạch lại từ đầu, nên cửa sổ và dòng lệnh luôn cho cùng kết quả. Mỗi
lần chỉnh sửa làm tăng số phiên bản và đánh dấu lịch là đã lỗi thời. Phần lập kế
hoạch chạy trong luồng nền. Nếu đầu vào thay đổi trong lúc đó, hai số phiên bản
sẽ khác nhau và kết quả được hiển thị là đã lỗi thời.

Phần xem tuyến đường chạy cả năm thuật toán ngay sau mỗi thay đổi, vì một lần
tìm kiếm chỉ mất vài mili giây.

## 4. Độ phức tạp

| Phần | Trường hợp xấu nhất |
| --- | --- |
| BFS, DFS | Thời gian O(V + E), bộ nhớ O(V) trên lưới, với E ≤ 4V |
| UCS, Greedy, A* | Thời gian O(E log V) với heap nhị phân; heuristic của A* là nhất quán nên không ô nào bị mở rộng hai lần |
| Backtracking | O(dⁿ) với n tác vụ và tối đa d cặp (robot, khung giờ) |
| Forward checking | O(n · d) lần kiểm tra cho mỗi phép gán |
| AC-3 | O(c · d³) với c ràng buộc nhị phân |

## 5. Kiểm thử

| Tệp | Nội dung |
| --- | --- |
| `test_search.py` | Kiểm thử chấp nhận; đối chiếu với phép tính Bellman-Ford độc lập trên 150 bản đồ ngẫu nhiên; tính nhất quán của heuristic |
| `test_csp.py` | Ví dụ trong sách (tô màu bản đồ, Y = X²); số đếm đã dò tay; đối chiếu với phép liệt kê vét cạn trên 120 bài ngẫu nhiên |
| `test_integration.py` | Ví dụ của đề bài, lỗi đầu vào, bộ kiểm tra, mô phỏng, dòng lệnh, dữ liệu thí nghiệm đã lưu |
| `test_gui.py` | Cửa sổ: trình tự demo, sửa bản đồ, phát mô phỏng, biểu mẫu tác vụ |

## 6. Mở rộng hệ thống

- **Thêm thuật toán tìm kiếm:** viết một hàm nhận `RouteProblem` và danh sách
  các ô đã mở rộng, rồi thêm vào `ALGORITHMS`. Cửa sổ, dòng lệnh và thí nghiệm
  sẽ tự dùng thuật toán mới.
- **Thêm ràng buộc:** quy tắc về một tác vụ đặt trong `slot_problem` hoặc
  `build_domains`, quy tắc về hai tác vụ đặt trong `build_csp`. Nhớ thêm cùng
  quy tắc đó vào `validator.py`.
