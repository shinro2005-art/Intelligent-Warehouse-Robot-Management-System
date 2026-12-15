# Thiết kế

[English](DESIGN.md)

Tài liệu này giải thích cách tổ chức mã nguồn và lý do. Phần mô hình hóa và mã
giả của các thuật toán nằm trong [báo cáo](REPORT.vi.md).

## 1. Các module

Mỗi module chỉ dùng những module nằm phía trên nó trong bảng.

| Module | Nhiệm vụ |
| --- | --- |
| `grid.py` | `GridMap`: các ô, trọng số, tường, depot, điểm lấy hàng, các bước đi hợp lệ; mê cung dạng ASCII. Từ chối bản đồ sai định dạng. |
| `motion.py` | Bộ gắn, khúc rẽ và đi chéo: thời gian của từng bước |
| `search.py` | `RouteProblem` (bài toán tìm kiếm), năm thuật toán, Flood Fill, Explore, `find_route` |
| `racing.py` | Tuyến ngắn nhất so với tuyến nhanh nhất, bộ gắn nhanh nhất |
| `csp.py` | `CSP`, `solve`, `ac3`. Không biết gì về robot. |
| `scenario.py` | `Scenario`, `Robot`, `Task`; đọc và kiểm tra JSON |
| `scheduler.py` | Dựng miền giá trị và ràng buộc, gọi `solve`, giải thích khi bất khả thi |
| `validator.py` | Kiểm tra lại từ đầu một kế hoạch đã hoàn thành |
| `planner.py` | `make_plan`: tuyến đường → xếp lịch → kiểm tra |
| `simulation.py` | Vị trí robot tại một phút cho trước |
| `maze.py` | Bộ sinh mê cung ngẫu nhiên và mê cung Red Comet |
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

`make_plan` chỉ nhận A*, UCS và Flood Fill. Nếu dùng tuyến đường của BFS, Task A
mất 24 phút thay vì 16 và ví dụ sẽ bị báo là bất khả thi. Đó không phải là chứng
minh, vì vẫn có tuyến nhanh hơn. Các thuật toán còn lại dùng được ở phần xem
tuyến đường và trong Thí nghiệm 1 và 3. Explore cũng không tối ưu: nó đi vào
những ngõ cụt mà nó chưa nhìn thấy.

### Chiều đi và chiều về được tìm riêng

Chi phí của một bước phụ thuộc vào ô được đi vào, nên chi phí của một tuyến và
tuyến ngược lại chênh nhau `cost(depot) - cost(pickup)`. Ở đây cả hai ô đều mất
1 phút nên hai chiều luôn bằng nhau. Chương trình vẫn tính chiều về, để kết quả
không phụ thuộc vào tính chất này.

### Tường nằm trên cạnh, vật cản nằm trên ô

Mê cung Micromouse có tường mỏng giữa các ô, điều mà ký hiệu của ô không diễn tả
được. `GridMap.walls` là tập các cặp ô, và `GridMap.step` là nơi duy nhất quyết
định một bước đi có hợp lệ hay không. Ô vật cản vẫn được giữ, nên có thể kết
hợp cả hai kiểu chặn đường và bật tắt chúng tùy ý.

Trong JSON, bản đồ có tường có thể ghi bằng danh sách (`"walls": [[r, c, r, c],
...]`) hoặc vẽ thành mê cung ASCII (`"maze"`). Tệp được lưu dưới dạng mê cung
ASCII vì đọc và sửa được bằng bất kỳ trình soạn thảo nào.

### Bước chéo không bao giờ cắt góc

Bước chéo chỉ hợp lệ khi cả hai ô hai bên đều trống và không cạnh nào trong bốn
cạnh quanh góc chung có tường. Khi đó robot đi qua một khối 2 × 2 thông thoáng
nên không thể chạm tường hay vật cản. Chuột Micromouse thật còn chạy chéo qua
các hành lang hình bậc thang; điều đó cần mô hình hình học mịn hơn ô lưới nên
không được đưa vào. Bộ kiểm tra độc lập kiểm tra lại quy tắc này.

### Một mô hình chi phí, nhiều bộ gắn

`motion.py` tính thời gian một bước là `thời gian rẽ + độ dài × trọng số ^ floor
/ tốc độ`, cộng thêm thời gian khởi động một lần cho mỗi tuyến. Bộ gắn *basic*
(tốc độ 1, floor 1, không mất thời gian rẽ hay khởi động) cho đúng mô hình chi
phí của đề bài, nên ví dụ của đề bài cùng Thí nghiệm 1 và 2 không thay đổi. Giá
trị của các bộ gắn khác là giả định, được chọn sao cho mỗi bộ đều thắng ở một
môi trường nào đó (Thí nghiệm 3).

### Hướng đi chỉ thuộc trạng thái khi rẽ tốn thời gian

Khi rẽ tốn thời gian, chi phí của một bước phụ thuộc vào bước trước đó, nên
trạng thái là (ô, hướng). Khi rẽ không tốn thời gian, hướng luôn là "không có"
và không gian trạng thái lại chỉ gồm các ô, với số nút mở rộng như trước. Bước
đầu tiên của tuyến không tính thời gian rẽ: coi như robot xuất phát đã quay đúng
hướng.

### Flood Fill loang khắp nơi; Explore loang theo những gì nó tin

Flood Fill tính chi phí còn lại tới đích của mọi trạng thái, đi ngược từ đích,
bằng một lượt tìm kiếm chi phí đều trên các trạng thái đứng trước. Khi mọi chi
phí bằng 1, đây chính là phép loang kinh điển của Micromouse. Thuật toán tối ưu
và các giá trị dùng được cho mọi điểm xuất phát, nhưng nó mở rộng cả mê cung.

Explore giả sử mọi lối đi chưa nhìn thấy đều thông, và biết trước trọng số mặt
sàn cùng vị trí các trạm. Ở mỗi ô nó cảm nhận tường của ô đó và của bốn ô kề, cùng
vật cản trong tám ô xung quanh, vừa đủ để quyết định bước đi tiếp theo của chính
nó. Nó chỉ loang lại khi điều vừa thấy làm một giá trị nào đó trở nên lỗi thời,
rồi đi sang một ô kề thấp hơn, ưu tiên ô cần rẽ ít nhất. Nhờ giả định lạc quan,
nó luôn tới đích nếu đích có thể tới được.

### Bộ gắn nhanh nhất được chọn cho từng chuyến

Với `"attachment": "auto"`, bộ lập kế hoạch tính chuyến khứ hồi với từng bộ gắn
và giữ lại bộ nhanh nhất; các thời gian khác được giữ để hiển thị. Robot giữ
nguyên bộ gắn trong cả chuyến khứ hồi và đổi bộ gắn ở depot; giả sử có đủ bộ
gắn cho mọi robot.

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
- Các nút kế tiếp được sinh theo thứ tự lên, xuống, trái, phải, rồi khi được
  đi chéo thì lên-trái, lên-phải, xuống-trái, xuống-phải.
- Số nút mở rộng tính theo trạng thái. Khi rẽ tốn thời gian, một ô có thể được
  mở rộng một lần cho mỗi hướng, tối đa tám lần.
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

Mỗi bước mất thời gian do `motion.py` tính; với bộ gắn *basic*, đi vào ô có chi
phí c mất c phút. Robot đứng yên trong lúc rẽ hoặc cất cánh; `leg_times` cho
biết phút rời đi và phút tới của từng ô. Khung giờ sau bắt đầu khi khung giờ trước kết thúc, và robot về sớm thì
chờ ở depot.

## 3. Cửa sổ giao diện

Cửa sổ chỉnh sửa một tài liệu JSON. Nút *Recompute plan* kiểm tra tài liệu này
rồi lập kế hoạch lại từ đầu, nên cửa sổ và dòng lệnh luôn cho cùng kết quả. Mỗi
lần chỉnh sửa làm tăng số phiên bản và đánh dấu lịch là đã lỗi thời. Phần lập kế
hoạch chạy trong luồng nền. Nếu đầu vào thay đổi trong lúc đó, hai số phiên bản
sẽ khác nhau và kết quả được hiển thị là đã lỗi thời.

Phần xem tuyến đường chạy cả bảy thuật toán và phép tìm tuyến ngắn nhất ngay
sau mỗi thay đổi, vì một lần tìm kiếm chỉ mất vài mili giây với các mê cung cỡ
dùng ở đây. Ở chế độ *Auto*, nó chạy A* với từng bộ gắn trước để chọn bộ mà bộ
lập kế hoạch sẽ dùng. Trong lúc sửa, tường được giữ ở dạng danh sách trong tài
liệu; khi lưu, chúng được đổi thành mê cung ASCII.

## 4. Độ phức tạp

| Phần | Trường hợp xấu nhất |
| --- | --- |
| BFS, DFS | Thời gian O(V + E), bộ nhớ O(V) trên lưới, với E ≤ 4V |
| UCS, Greedy, A* | Thời gian O(E log V) với heap nhị phân; heuristic của A* là nhất quán nên không trạng thái nào bị mở rộng hai lần |
| Trạng thái | V = số ô trống, hoặc tới 9 lần số đó khi rẽ tốn thời gian; E ≤ 8V khi được đi chéo |
| Flood Fill | O(E log V): một lượt tìm kiếm chi phí đều đầy đủ, không phụ thuộc điểm xuất phát |
| Explore | Mỗi lần lập lại kế hoạch là một lần loang, tối đa một lần cho mỗi bức tường hay vật cản mới thấy |
| Backtracking | O(dⁿ) với n tác vụ và tối đa d cặp (robot, khung giờ) |
| Forward checking | O(n · d) lần kiểm tra cho mỗi phép gán |
| AC-3 | O(c · d³) với c ràng buộc nhị phân |

## 5. Kiểm thử

| Tệp | Nội dung |
| --- | --- |
| `test_search.py` | Kiểm thử chấp nhận; đối chiếu với phép tính Bellman-Ford độc lập trên 150 bản đồ ngẫu nhiên; tính nhất quán của heuristic |
| `test_csp.py` | Ví dụ trong sách (tô màu bản đồ, Y = X²); số đếm đã dò tay; đối chiếu với phép liệt kê vét cạn trên 120 bài ngẫu nhiên |
| `test_integration.py` | Ví dụ của đề bài, lỗi đầu vào, bộ kiểm tra, mô phỏng, dòng lệnh, dữ liệu thí nghiệm đã lưu |
| `test_maze.py` | Tường, trọng số, quy tắc đi chéo, bộ gắn; đối chiếu với Dijkstra độc lập trên (ô, hướng) ở 60 bản đồ ngẫu nhiên có tường; tính nhất quán của heuristic khi có khúc rẽ và bước chéo; Explore; mê cung Red Comet; bộ sinh mê cung; định dạng ASCII; dòng lệnh |
| `test_gui.py` | Cửa sổ: trình tự demo, sửa bản đồ, tường, trọng số, cách di chuyển, mê cung ngẫu nhiên, phát mô phỏng, biểu mẫu tác vụ |

## 6. Mở rộng hệ thống

- **Thêm thuật toán tìm kiếm:** viết một hàm nhận `RouteProblem` và danh sách
  các ô đã mở rộng, rồi thêm vào `ALGORITHMS`. Cửa sổ, dòng lệnh và thí nghiệm
  sẽ tự dùng thuật toán mới.
- **Thêm bộ gắn:** thêm một `Attachment` vào `ATTACHMENTS` trong `motion.py`.
  Lựa chọn *auto* của bộ lập kế hoạch, cửa sổ và Thí nghiệm 3 sẽ dùng ngay.
- **Thêm ràng buộc:** quy tắc về một tác vụ đặt trong `slot_problem` hoặc
  `build_domains`, quy tắc về hai tác vụ đặt trong `build_csp`. Nhớ thêm cùng
  quy tắc đó vào `validator.py`.
