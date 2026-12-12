# Đặc tả yêu cầu phần mềm (SRS)

[English](SRS.md)

## 1. Giới thiệu

### 1.1 Mục đích

Tài liệu này nêu những gì Hệ thống quản lý robot kho hàng thông minh phải làm
được. Nội dung dựa trên đề bài môn học "Intelligent Warehouse Robot Management
System: Path planning and task scheduling using AI search algorithms". Mỗi yêu
cầu có mã số và có kiểm thử tương ứng.

### 1.2 Phạm vi sản phẩm

Một công ty logistics dùng robot di động để lấy hàng. Mỗi robot xuất phát từ kho
trung tâm (depot), đi đến một điểm lấy hàng rồi quay về. Sản phẩm là chương
trình mô phỏng: tìm đường, tính thời gian khứ hồi, rồi gán mỗi tác vụ lấy hàng
cho một robot và một khung giờ, hoặc báo rằng không thể làm được.

Ngoài phạm vi: tránh va chạm giữa nhiều robot, điều khiển robot vật lý, lịch tối
ưu toàn cục, thời gian bốc và dỡ hàng.

### 1.3 Thuật ngữ

| Thuật ngữ | Ý nghĩa |
| --- | --- |
| Ô (cell) | Một ô vuông trên bản đồ, ghi là (hàng, cột), đếm từ 0 |
| Depot | Điểm đầu và điểm cuối của mọi chuyến đi, ký hiệu `S` |
| Điểm lấy hàng (pickup) | Vị trí có nhãn, nơi robot lấy hàng |
| Ô chậm (slow cell) | Ô hẹp hoặc đông, mất nhiều thời gian hơn để đi vào |
| Tác vụ (task) | Một chuyến khứ hồi depot → điểm lấy hàng → depot |
| Khung giờ (slot) | Khoảng làm việc có độ dài cố định; các khung giờ nối tiếp nhau |
| Cửa sổ thời gian (time window) | Những khung giờ mà tác vụ được phép chạy |
| Thứ tự trước sau (precedence) | Quy tắc buộc một tác vụ chạy ở khung giờ muộn hơn tác vụ khác |
| Khả thi (feasible) | Có lịch thỏa mãn mọi ràng buộc và đã tìm thấy lịch đó |
| Bất khả thi (infeasible) | Tìm kiếm đầy đủ đã chứng minh không có lịch nào như vậy |
| Hết giờ (timeout) | Việc tìm kiếm bị dừng sớm, chưa chứng minh được gì |

### 1.4 Tài liệu tham khảo

Russell, S. J., & Norvig, P. (2022). *Artificial Intelligence: A Modern
Approach* (4th ed., Global Edition). Pearson. Chương 3 và 5.

## 2. Mô tả tổng quan

### 2.1 Người dùng

| Người dùng | Nhu cầu |
| --- | --- |
| Quản lý kho | Nhập bản đồ, tác vụ và robot; biết có làm hết tác vụ được không; thay đổi đầu vào rồi tính lại |
| Sinh viên hoặc giảng viên | So sánh thuật toán, chạy lại thí nghiệm, theo dõi phần demo |

### 2.2 Luồng thông tin

```
Đầu vào              →  Bộ tìm đường            →  Bộ xếp lịch CSP    →  Bộ mô phỏng
bản đồ, robot, tác vụ   chi phí khứ hồi bằng A*    robot + khung giờ     tuyến đường + lịch
```

Khi đầu vào thay đổi, tuyến đường và miền giá trị của bài toán xếp lịch được
tính lại.

### 2.3 Giả định

- Thời gian di chuyển là tất định.
- Các robot có tốc độ như nhau, và nhiều robot có thể ở cùng một ô.
- Mỗi robot làm nhiều nhất một tác vụ trong mỗi khung giờ, sau đó chờ ở depot.

## 3. Yêu cầu chức năng

### 3.1 Đầu vào

| Mã | Yêu cầu |
| --- | --- |
| FR-01 | Hệ thống đọc kịch bản (bản đồ, chi phí, khung giờ, robot, tác vụ) từ tệp JSON và lưu lại được. |
| FR-02 | Hệ thống nhận bản đồ chữ nhật kích thước bất kỳ, gồm ô thường, ô chậm, vật cản, một depot và các điểm lấy hàng có nhãn. |
| FR-03 | Mặc định, đi vào ô thường mất 1 phút và ô chậm mất 5 phút. Có thể đổi hai giá trị này. Ô depot và ô lấy hàng luôn mất 1 phút. |
| FR-04 | Mỗi tác vụ có thể có danh sách robot đủ điều kiện, các khung giờ cho phép, khung giờ sớm nhất, khung giờ muộn nhất và các tác vụ phải chạy trước. Mỗi robot có danh sách khung giờ sẵn sàng. |
| FR-05 | Đầu vào sai định dạng bị từ chối kèm thông báo nêu rõ lỗi. Yêu cầu mâu thuẫn nhau không phải lỗi đầu vào mà cho kết quả "bất khả thi". |

### 3.2 Tìm đường (Module 1)

| Mã | Yêu cầu |
| --- | --- |
| FR-06 | Robot đi từng ô theo bốn hướng lên, xuống, trái, phải. Robot không đi vào vật cản và không ra ngoài bản đồ. |
| FR-07 | Hệ thống cài đặt BFS, DFS, UCS, Greedy Best-First Search và A*. Trạng thái, hành động, trạng thái kế tiếp, kiểm tra đích và chi phí đường đi được suy ra từ bản đồ lưới. |
| FR-08 | A* và Greedy dùng khoảng cách Manhattan nhân với chi phí nhỏ nhất của một bước. |
| FR-09 | Đầu ra gồm tuyến đường hoặc "không có đường", số bước, tổng thời gian đi, số nút mở rộng và thời gian chạy. |
| FR-10 | Mọi thuật toán xử lý đúng trường hợp điểm đầu trùng đích (0 bước, chi phí 0), đích không đến được và địa hình có trọng số. |
| FR-11 | UCS và A* trả về cùng một chi phí tối ưu. BFS trả về tuyến ít bước nhất. |

### 3.3 Xếp lịch (Module 2)

| Mã | Yêu cầu |
| --- | --- |
| FR-12 | Bài toán xếp lịch được mô hình hóa thành CSP miền hữu hạn: mỗi tác vụ là một biến, giá trị là cặp (robot, khung giờ). |
| FR-13 | Ràng buộc đơn loại các cặp mà robot không đủ điều kiện hoặc không sẵn sàng, khung giờ nằm ngoài cửa sổ thời gian, hoặc chuyến khứ hồi không vừa khung giờ. |
| FR-14 | Ràng buộc nhị phân bảo đảm hai tác vụ không dùng chung một cặp (robot, khung giờ) và thứ tự trước sau được tuân thủ. |
| FR-15 | Hệ thống cài đặt Backtracking, Backtracking + MRV và Backtracking + MRV + Forward Checking. MAC dùng AC-3 là phần tùy chọn và đã có. |
| FR-16 | Đầu ra gồm robot, khung giờ và thời lượng của mọi tác vụ. |
| FR-17 | Trạng thái là FEASIBLE, INFEASIBLE hoặc TIMEOUT. Chỉ báo INFEASIBLE sau khi tìm kiếm đầy đủ hoặc khi có miền giá trị rỗng. |
| FR-18 | Với INFEASIBLE, hệ thống giải thích tác vụ nào không vừa khung giờ nào và vì sao, hoặc cho biết các tác vụ xung đột với nhau. |
| FR-19 | Bộ giải báo số lời gọi đệ quy, số lần quay lui và thời gian chạy. |

### 3.4 Tích hợp và mô phỏng

| Mã | Yêu cầu |
| --- | --- |
| FR-20 | Bộ xếp lịch dùng chi phí khứ hồi của bộ tìm đường. Chiều đi và chiều về được tìm riêng, bằng thuật toán tối ưu chi phí. |
| FR-21 | Mọi lịch đều được kiểm tra bằng đoạn mã độc lập với bộ giải. |
| FR-22 | Người dùng sửa được bản đồ, khung giờ, robot và tác vụ ngay trong cửa sổ rồi tính lại. Trước khi tính lại, lịch cũ được đánh dấu là đã lỗi thời. |
| FR-23 | Bộ mô phỏng hiển thị từng chuyến khứ hồi trên bản đồ trong đúng khung giờ đã gán, có nút phát và thanh trượt thời gian. |
| FR-24 | Cửa sổ so sánh năm thuật toán tìm kiếm trên tuyến đang chọn và các phương pháp CSP trên đầu vào hiện tại. |
| FR-25 | Lập kế hoạch, so sánh tuyến đường và phần demo cũng chạy được bằng dòng lệnh. |

### 3.5 Thí nghiệm

| Mã | Yêu cầu |
| --- | --- |
| FR-26 | Thí nghiệm 1 so sánh năm thuật toán trên cùng các bản đồ 10 × 10, 20 × 20 và 50 × 50, với chi phí đồng nhất và có trọng số, nhiều mật độ vật cản và cả đích không đến được. |
| FR-27 | Thí nghiệm 2 so sánh các phương pháp CSP trên cùng các bài khả thi và bất khả thi, với số tác vụ, số robot và số ràng buộc tăng dần. |
| FR-28 | Dữ liệu đầu vào được lưu trong dự án và tạo lại được từ các seed cố định. |

## 4. Yêu cầu phi chức năng

| Mã | Yêu cầu |
| --- | --- |
| NFR-01 | Ứng dụng chạy trên Python 3.10 trở lên, không cần cài thêm gói nào. |
| NFR-02 | Các thuật toán tìm kiếm và CSP được cài đặt trong dự án, không lấy từ thư viện. |
| NFR-03 | Cửa sổ vẫn phản hồi trong lúc bộ xếp lịch chạy. |
| NFR-04 | Mọi thuật toán dùng chung quy ước đếm nút mở rộng và đo thời gian. Thời gian đo không gồm phần vẽ. |
| NFR-05 | Cùng một đầu vào luôn cho cùng tuyến đường, lịch và số đếm, trừ khi việc tìm kiếm bị dừng vì hết giờ. |
| NFR-06 | Ba trạng thái khả thi, bất khả thi và hết giờ được phân biệt bằng chữ, không chỉ bằng màu. |

## 5. Định dạng đầu vào

```json
{
  "name": "Worked example",
  "map": ["S.~~A", ".###.", "....B", ".###.", "C...D"],
  "costs": {"normal": 1, "slow": 5},
  "slots": [16, 12, 16],
  "robots": [
    {"id": "R1", "available_slots": [1, 2, 3]},
    {"id": "R2"}
  ],
  "tasks": [
    {"id": "A", "pickup": "A", "allowed_slots": [1]},
    {"id": "B", "pickup": "B", "after": ["A"]},
    {"id": "C", "pickup": "C", "eligible_robots": ["R2"]},
    {"id": "D", "pickup": "D", "latest_slot": 2}
  ]
}
```

| Trường | Ý nghĩa |
| --- | --- |
| `name`, `description` | Phần chữ mô tả, không bắt buộc |
| `map` | Các hàng dài bằng nhau: `S` depot, `.` ô thường, `~` ô chậm, `#` vật cản, chữ cái khác (A-Z, a-z) = điểm lấy hàng |
| `costs` | Không bắt buộc; số phút để đi vào ô thường và ô chậm |
| `slots` | Độ dài từng khung giờ tính bằng phút; khung giờ đánh số từ 1 |
| `robots[].available_slots` | Không bắt buộc; mặc định là mọi khung giờ |
| `tasks[].pickup` | Nhãn trên bản đồ; nhiều tác vụ có thể dùng chung một điểm lấy hàng |
| `tasks[].eligible_robots` | Không bắt buộc; mặc định là mọi robot |
| `tasks[].allowed_slots`, `earliest_slot`, `latest_slot` | Không bắt buộc; khung giờ phải thỏa mọi điều kiện đã ghi |
| `tasks[].after` | Không bắt buộc; các tác vụ phải chạy ở khung giờ sớm hơn |

## 6. Kiểm thử chấp nhận

| Kiểm thử theo đề bài | Yêu cầu | Kiểm thử tự động |
| --- | --- | --- |
| BFS đến A trong 4 bước, 12 phút; A* trong 8 bước, 8 phút | FR-03, 06, 07, 09 | `test_search.py::test_worked_example` |
| Điểm đầu trùng đích | FR-10 | `test_search.py::test_start_equals_goal` |
| Đích không đến được | FR-10, 18 | `test_unreachable_goal`, `test_unreachable_pickup` |
| UCS và A* cho cùng chi phí tối ưu trên nhiều bản đồ | FR-08, 11 | `test_against_oracles_on_random_maps`, `test_heuristic_is_consistent` |
| Chi phí và lịch của ví dụ trong đề bài | FR-12 đến 16, 20 | `test_example_costs_and_timetable`, `test_example_feasible_slots` |
| Mọi phương pháp khớp với phép liệt kê vét cạn | FR-15, 17 | `test_csp.py::test_all_methods_against_brute_force` |
| Giảm Slot 1 còn 15 phút thì bất khả thi do Task A | FR-17, 18 | `test_shorter_slot_is_infeasible_and_explained` |
| Đổi bản đồ hoặc robot thì kế hoạch đổi theo | FR-22 | `test_changed_map_changes_the_plan`, `test_changed_availability_changes_the_plan`, `test_gui.py` |
| Timeout khác với bất khả thi | FR-17 | `test_timeout_is_not_infeasible`, `test_timeout_differs_from_infeasible` |
| Đầu vào sai định dạng bị từ chối | FR-05 | `test_malformed_scenarios`, `test_malformed_maps` |
| Bộ kiểm tra phát hiện được từng loại lỗi | FR-21 | `test_validator_finds_each_kind_of_error` |
| Mỗi chuyến đi được mô phỏng đúng khung giờ | FR-23 | `test_simulated_trips_match_the_timetable`, `test_robot_positions` |
| Dữ liệu thí nghiệm tái lập được | FR-28 | `test_stored_search_instances_are_reproducible`, `test_stored_csp_instances_have_the_expected_status` |
