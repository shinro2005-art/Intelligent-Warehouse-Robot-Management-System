# Báo cáo dự án

[English](REPORT.md)

**Hệ thống quản lý robot kho hàng thông minh: tìm đường và xếp lịch tác vụ bằng
các thuật toán tìm kiếm của AI**

Nhóm 3 - Thành viên: 

Đinh Nhật Minh - 1701704

Nguyễn Quang Trung - 1701801

Nguyễn Minh Việt - 1701809

Đỗ Quốc Đạt - 1701705

Đỗ Tuấn Phương - 1701727

Bùi Xuân Thái - 1701731 

## 1. Giới thiệu

Quản lý kho có một danh sách tác vụ lấy hàng, vài robot và một số khung giờ. Mỗi
tác vụ là một chuyến khứ hồi từ depot đến điểm lấy hàng. Người quản lý muốn biết
có làm hết được mọi tác vụ không, robot nào làm và làm trong khung giờ nào.

Hệ thống trả lời qua hai bước. Trước tiên, nó tìm tuyến đường nhanh nhất trên bản
đồ kho (chương 3 của sách). Sau đó, nó dùng thời gian khứ hồi để giải bài toán
phân công dưới dạng bài toán thỏa mãn ràng buộc (chương 5). Các số mục và số hình
dưới đây là của Russell và Norvig (2022).

## 2. Mô hình hóa bài toán

### 2.1 Tìm đường dưới dạng bài toán tìm kiếm

Cách mô hình hóa theo định nghĩa bài toán tìm kiếm ở mục 3.1.1.

| Thành phần | Định nghĩa |
| --- | --- |
| Trạng thái | Ô (r, c) mà robot đang đứng |
| Trạng thái đầu, đích | Depot và điểm lấy hàng; đổi chỗ cho nhau ở chiều về |
| Actions(s) | Những hướng trong Lên, Xuống, Trái, Phải dẫn đến một ô trống trong bản đồ |
| Result(s, a) | Ô kề bên |
| Chi phí hành động c(s, a, s′) | Chi phí đi vào s′: ô thường 1, ô chậm 5, depot và điểm lấy hàng 1 phút |
| Chi phí đường đi | Tổng chi phí các hành động; ô xuất phát có chi phí 0 |

Đồ thị không được lưu sẵn. Các trạng thái kế tiếp được suy ra từ bản đồ khi một
nút được mở rộng.

**Heuristic.** h(s) = (|r − r_đích| + |c − c_đích|) × c_min, với c_min là chi phí
nhỏ nhất trong các ô trống.

*Tính nhất quán.* Một bước đi làm khoảng cách Manhattan thay đổi đúng 1, nên
h(s) − h(s′) ≤ c_min ≤ c(s, a, s′). Do đó h(s) ≤ c(s, a, s′) + h(s′), chính là bất
đẳng thức tam giác ở mục 3.5.2. Heuristic nhất quán thì cũng chấp nhận được
(admissible), nên A* tối ưu về chi phí và không bao giờ mở rộng một ô hai lần.

### 2.2 Xếp lịch dưới dạng CSP

| Thành phần | Định nghĩa |
| --- | --- |
| Biến | Mỗi tác vụ t có một biến X_t |
| Miền giá trị | Các cặp (robot, khung giờ), sắp theo khung giờ rồi đến robot |
| Ràng buộc đơn | Robot đủ điều kiện và sẵn sàng; khung giờ nằm trong cửa sổ thời gian; khứ hồi(t) ≤ độ dài(khung giờ) |
| Nhị phân: không trùng chỗ | X_t ≠ X_u với mọi cặp tác vụ t ≠ u |
| Nhị phân: thứ tự trước sau | slot(X_t) < slot(X_u) nếu u phải chạy sau t |

Yêu cầu "mỗi tác vụ được gán đúng một lần" không cần ràng buộc riêng, vì mỗi biến
nhận đúng một giá trị. Yêu cầu "mỗi robot làm nhiều nhất một tác vụ trong một
khung giờ" là ràng buộc Alldiff, được viết thành ràng buộc nhị phân giữa mọi cặp
tác vụ. Vì vậy đồ thị ràng buộc là đồ thị đầy đủ.

Các ràng buộc đơn được áp dụng trước khi tìm kiếm (node consistency, mục 5.2.1).
Với ví dụ của đề bài, ta được:

| Tác vụ | Khứ hồi | Miền giá trị |
| --- | --- | --- |
| A | 16 | (R1,1) (R2,1) |
| B | 12 | (R1,1) (R2,1) (R1,2) (R2,2) (R1,3) (R2,3) |
| C | 8 | (R2,1) (R2,2) (R2,3) |
| D | 16 | (R1,1) (R2,1) |

Đề bài chỉ ghi khung giờ 2 và 3 cho B vì đã tính cả điều kiện "B sau A". Trong
CSP, điều kiện này là ràng buộc nhị phân và được xử lý trong lúc tìm kiếm.

### 2.3 Tích hợp

Cả hai chiều của mỗi tác vụ được tính bằng A*. Tổng của chúng là thời lượng dùng
trong các ràng buộc đơn. Ở đây chỉ cho phép thuật toán tối ưu chi phí: nếu dùng
tuyến dài hơn cần thiết thì kết luận "bất khả thi" không còn là một chứng minh.

### 2.4 Phần mở rộng Micromouse

Trong cuộc thi Micromouse, một robot nhỏ phải tìm rồi chạy đua theo đường nhanh
nhất tới tâm của mê cung 16 × 16 có tường mỏng giữa các ô. Phần mở rộng đưa bốn
ý tưởng của cuộc thi vào nhà kho:

- **Tường và trọng số.** Tường nằm trên cạnh ô và chặn bước đi theo cả hai
  chiều; ô vật cản vẫn giữ nguyên. Mỗi ô có trọng số w > 0, là độ khó của mặt
  sàn.
- **Bước chéo** dài √2, chỉ được đi qua một khối 2 × 2 thông thoáng.
- **Bộ gắn** làm thay đổi tốc độ di chuyển của robot:

  | Bộ gắn | Tốc độ v | Số mũ mặt sàn k | Thời gian rẽ τ mỗi 45° | Khởi động s |
  | --- | --- | --- | --- | --- |
  | Không gắn gì | 1 | 1 | 0 | 0 |
  | Bánh xe đua | 3,5 | 1,5 | 0,25 | 0 |
  | Bánh xích | 1,4 | 0,25 | 0,1 | 0 |
  | Bộ bay | 1 | 0 | 0,1 | 6 |
  | Động cơ phản lực | 6 | 0,5 | 1 | 1 |

  Các con số này là giả định minh họa, không phải số đo. Chúng thể hiện những
  đánh đổi hợp lý: bánh xe đua nhanh trên sàn nhẵn nhưng chật vật trên sàn gồ
  ghề, bánh xích hầu như không bị mặt sàn ảnh hưởng, bộ bay bỏ qua mặt sàn
  nhưng phải cất cánh, còn phản lực rất nhanh nhưng đổi hướng chậm.
- **Khúc rẽ.** Mỗi 45° rẽ tốn τ, nên một tuyến ít khúc rẽ có thể thắng dù dài
  hơn. Đó là *hiệu ứng Red Comet*: theo các nguồn thứ cấp (Micromouse Online,
  2017; Veritasium, 2023), tại cuộc thi All Japan Micromouse năm 2017, chú
  chuột vô địch Red Comet đã chọn một tuyến dài hơn tuyến ngắn nhất khoảng
  5,5 m, với những đoạn chéo dài thay cho nhiều khúc rẽ, và về đích trước.

Bài toán tìm kiếm của mục 2.1 thay đổi như sau.

| Thành phần | Định nghĩa |
| --- | --- |
| Trạng thái | (r, c, hướng); hướng là một trong 8 hướng, hoặc "không có" lúc xuất phát. Hướng chỉ được giữ khi τ > 0, nếu không trạng thái vẫn là (r, c) như trước. |
| Actions(s) | Các hướng trong 4 (hoặc 8) hướng mà bước đi vẫn trong bản đồ, vào ô trống, không xuyên tường và, nếu là bước chéo, không cắt góc |
| Chi phí hành động | τ × (số bước 45° giữa hướng cũ và hướng mới) + ℓ × w(s′)ᵏ / v, với ℓ = 1 hoặc √2 |
| Chi phí đường đi | Tổng chi phí các hành động, cộng s nếu tuyến có ít nhất một bước |

Khi không gắn gì, τ = s = 0, k = v = 1 và chi phí là w(s′), đúng mô hình của mục
2.1, nên mọi kết quả trước đây không đổi.

**Heuristic.** h(s) = d(s) × t_min, trong đó d là khoảng cách Manhattan (khi
được đi chéo là khoảng cách octile max + (√2 − 1) × min) và t_min = w_minᵏ / v
là thời gian nhanh nhất để đi qua một ô. Một bước làm d thay đổi nhiều nhất
bằng độ dài ℓ của nó và tốn ít nhất ℓ × t_min, còn khúc rẽ chỉ làm chi phí tăng,
nên h vẫn nhất quán. Thời gian khởi động chỉ trả một lần nên không đưa vào h.

**Ngắn nhất so với nhanh nhất.** Tuyến *ngắn nhất* có quãng đường nhỏ nhất và,
trong các tuyến dài bằng nhau, thời gian nhỏ nhất (tìm kiếm chi phí đều theo thứ
tự từ điển). Tuyến *nhanh nhất* là tuyến của A*. Khi tuyến nhanh nhất có quãng
đường dài hơn, hiệu ứng Red Comet xảy ra.

**Chọn bộ gắn.** Với `"attachment": "auto"`, mỗi chuyến khứ hồi được lập với
từng bộ gắn và bộ nhanh nhất được giữ lại. Bộ xếp lịch chỉ thấy thời gian kết
quả, nên bài toán CSP của mục 2.2 không thay đổi.

## 3. Thuật toán

### 3.1 Tìm kiếm

UCS, Greedy và A* là cùng một thủ tục với các hàm đánh giá f khác nhau (hình 3.7).

```
function BEST-FIRST-SEARCH(problem, f)
    node ← NODE(problem.initial);  frontier ← hàng đợi ưu tiên theo f, chứa node
    reached ← {problem.initial: node}
    while frontier không rỗng
        node ← POP(frontier)
        if reached[node.state] ≠ node then continue          // mục đã lỗi thời
        if problem.IS-GOAL(node.state) then return node
        tính node là một nút đã mở rộng
        for each child in EXPAND(problem, node)
            if child.state chưa có trong reached
               or (reopen and child.cost < reached[child.state].cost)
                reached[child.state] ← child;  thêm child vào frontier
    return không có đường
```

| Thuật toán | f(n) | Mở lại trạng thái | Frontier |
| --- | --- | --- | --- |
| UCS | g(n) | có | hàng đợi ưu tiên |
| Greedy | h(n) | không | hàng đợi ưu tiên |
| A* | g(n) + h(n), bằng nhau thì chọn h(n) nhỏ hơn | có | hàng đợi ưu tiên |
| BFS | – | không | hàng đợi FIFO |
| DFS | – | không | ngăn xếp LIFO |

BFS và DFS dùng cùng vòng lặp nhưng không có độ ưu tiên. BFS đánh dấu trạng thái
khi sinh ra nó. DFS đánh dấu khi mở rộng, để thật sự đi theo nhánh sâu nhất. DFS
dùng phiên bản tìm kiếm trên đồ thị, vì phiên bản dạng cây có thể đi vòng mãi trên
lưới.

| Thuật toán | Đầy đủ trên bản đồ hữu hạn | Tối ưu chi phí |
| --- | --- | --- |
| BFS | có | chỉ khi mọi ô có chi phí bằng nhau |
| DFS | có (tìm kiếm trên đồ thị) | không |
| UCS | có | có |
| Greedy | có (tìm kiếm trên đồ thị) | không |
| A* | có | có, vì h nhất quán |

### 3.2 Giải CSP

Mọi phương pháp đều là biến thể của BACKTRACKING-SEARCH (hình 5.5).

```
function BACKTRACK(assignment)
    calls ← calls + 1
    if hết giờ then dừng với TIMEOUT
    if assignment đã đầy đủ then return thành công
    X ← SELECT-VARIABLE(assignment)
    for each giá trị v in DOMAIN(X)
        if v nhất quán với assignment
            gán X = v
            if INFERENCE(X, v) ≠ thất bại and BACKTRACK(assignment) = thành công
                return thành công
            hoàn tác INFERENCE;  bỏ gán X;  backtracks ← backtracks + 1
    return thất bại
```

| Phương pháp | SELECT-VARIABLE | INFERENCE |
| --- | --- | --- |
| BT | tác vụ chưa gán đầu tiên theo thứ tự đầu vào | không có |
| BT+MRV | tác vụ còn ít giá trị hợp lệ nhất | không có |
| BT+MRV+FC | như trên | forward checking |
| BT+MRV+MAC (tùy chọn) | như trên | forward checking, rồi AC-3 |

```
function FORWARD-CHECK(X, v)
    for each biến kề Y của X chưa được gán
        loại khỏi DOMAIN(Y) mọi w xung đột với X = v
        if DOMAIN(Y) rỗng then return thất bại
    return thành công

function AC-3(hàng đợi các cung)
    while hàng đợi không rỗng
        (X, Y) ← POP(hàng đợi)
        loại khỏi DOMAIN(X) mọi v không được giá trị nào trong DOMAIN(Y) hỗ trợ
        if DOMAIN(X) rỗng then return thất bại
        if DOMAIN(X) thay đổi then thêm (Z, X) với mọi biến kề Z khác của X
    return thành công
```

Nếu lời gọi BACKTRACK đầu tiên trả về thất bại, mọi tổ hợp đã bị loại trừ và tính
bất khả thi được chứng minh. TIMEOUT là một kết quả riêng.

### 3.3 Tính đúng đắn

- Trên 150 bản đồ ngẫu nhiên, chi phí của UCS và A* cùng số bước của BFS khớp với
  phép tính Bellman-Ford độc lập.
- Trên 120 bài xếp lịch ngẫu nhiên, cả bốn phương pháp cho cùng trạng thái với
  phép liệt kê vét cạn.
- Mọi lịch đều được kiểm tra bằng đoạn mã riêng, có tính lại chi phí tuyến đường.
- Trên 60 bản đồ ngẫu nhiên có tường, với mọi bộ gắn và cả hai cách di chuyển,
  UCS, A* và Flood Fill khớp với phép tính Dijkstra độc lập trên các trạng thái
  (ô, hướng), và Explore không bao giờ rẻ hơn. Heuristic nhất quán trên mọi
  cạnh của các không gian trạng thái này.

### 3.4 Flood Fill và Explore

Phép *loang* (flood fill) của Micromouse gán cho mỗi ô khoảng cách tới đích và
để chú chuột luôn đi sang ô kề có giá trị thấp hơn. Khi có chi phí và hướng
đi, đó là một lượt tìm kiếm chi phí đều đi ngược từ các trạng thái đích, trên
các trạng thái đứng trước:

```
function FLOOD-FILL(problem)
    value ← {g: 0 với mọi trạng thái đích g};  frontier ← hàng đợi ưu tiên chứa các trạng thái đích
    while frontier không rỗng
        s′ ← POP(frontier)                                    // giá trị nhỏ nhất trước
        for each (s, a) với RESULT(s, a) = s′                 // các trạng thái đứng trước
            if s chưa có giá trị hoặc value[s′] + c(s, a, s′) < value[s]
                value[s] ← value[s′] + c(s, a, s′);  thêm s vào frontier
    node ← start;  while node chưa là đích
        node ← trạng thái kế tiếp s′ có value[s′] + c(node, a, s′) = value[node]
    return đường đi
```

Thuật toán tối ưu như UCS, và các giá trị của nó dùng được cho mọi ô xuất phát,
nhưng nó mở rộng toàn bộ phần mê cung tới được (trên các mê cung 16 × 16 của Thí
nghiệm 3, trung bình 248 trạng thái so với 122 của A*).

**Explore** là lượt dò đường của chú chuột thật, một bài toán tìm kiếm trực
tuyến (mục 4.5). Robot biết trọng số mặt sàn nhưng không biết tường và vật cản.
Nó giả sử mọi thứ chưa thấy đều thông (giả định không gian trống), loang trên
niềm tin đó rồi đi xuống dốc. Ở mỗi ô nó cảm nhận tường của ô đó và bốn ô kề,
cùng các vật cản xung quanh. Nếu điều mới thấy làm một giá trị không còn nhất
quán, nó loang lại. Vì niềm tin lạc quan, robot luôn tới đích nếu đích tới
được, nhưng quãng đường nó chạy, kể cả các đoạn quay lại, không tối ưu: bằng
1,31 đến 1,69 lần chi phí tối ưu trên các mê cung của Thí nghiệm 3.

## 4. Thí nghiệm

**Thiết lập.** Python 3.14.5 trên Windows 11, Intel Core i7-13620H. Toàn bộ đầu vào được lưu trong `data/experiments/`, toàn
bộ kết quả chi tiết nằm trong `results/`. Thời gian chỉ tính phần thuật toán, không
gồm đọc tệp và vẽ hình.

### 4.1 Thí nghiệm 1: các thuật toán tìm kiếm

Có 12 thiết lập có đường đi: 3 kích thước bản đồ × 2 mật độ vật cản × 2 mô hình
chi phí, mỗi thiết lập 10 bản đồ ngẫu nhiên. Ở mô hình có trọng số, 30% số ô trống
là ô chậm. Bản đồng nhất và bản có trọng số có cùng vật cản, điểm đầu và đích.
Điểm đầu và đích cách nhau ít nhất n bước trên bản đồ n × n. Ngoài ra, mỗi mô hình
chi phí có thêm 15 bản đồ (5 cho mỗi kích thước) với đích bị vây kín. Mỗi thời
gian là trung vị của 7 lần chạy. Các bảng ghi giá trị trung bình.

**Quy ước.** Kiểm tra đích khi nút được lấy ra khỏi frontier. Một nút được đếm khi
các nút kế tiếp của nó được sinh ra.

Bảng 1. Thiết lập lớn và khó nhất: 50 × 50, 30% vật cản, chi phí có trọng số.

| Thuật toán | Tìm thấy đường | Số bước | Chi phí | Số nút mở rộng | Thời gian (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| BFS | 10/10 | 69,9 | 157,5 | 1.533,3 | 4,217 |
| DFS | 10/10 | 321,1 | 701,1 | 862,5 | 2,611 |
| UCS | 10/10 | 77,1 | 120,3 | 1.469,3 | 4,726 |
| Greedy | 10/10 | 82,3 | 182,7 | 127,6 | 0,451 |
| A* | 10/10 | 77,1 | 120,3 | 936,4 | 3,372 |

Bảng 2. Số nút mở rộng.

| Bản đồ (kích thước, vật cản, chi phí) | BFS | DFS | UCS | Greedy | A* |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 × 10, 10%, đồng nhất | 77,1 | 53,2 | 77,1 | 11,2 | 11,3 |
| 10 × 10, 10%, có trọng số | 77,1 | 53,2 | 70,8 | 11,2 | 25,0 |
| 10 × 10, 30%, đồng nhất | 57,3 | 46,1 | 57,3 | 21,6 | 23,9 |
| 10 × 10, 30%, có trọng số | 57,3 | 46,1 | 53,1 | 21,6 | 36,2 |
| 20 × 20, 10%, đồng nhất | 320,6 | 220,4 | 320,6 | 25,2 | 25,8 |
| 20 × 20, 10%, có trọng số | 320,6 | 220,4 | 284,4 | 25,2 | 73,6 |
| 20 × 20, 30%, đồng nhất | 192,8 | 123,7 | 192,8 | 41,8 | 57,3 |
| 20 × 20, 30%, có trọng số | 192,8 | 123,7 | 186,1 | 41,8 | 128,5 |
| 50 × 50, 10%, đồng nhất | 2.005,4 | 999,2 | 2.005,4 | 64,4 | 131,5 |
| 50 × 50, 10%, có trọng số | 2.005,4 | 999,2 | 1.966,0 | 64,4 | 545,5 |
| 50 × 50, 30%, đồng nhất | 1.533,3 | 862,5 | 1.533,3 | 127,6 | 400,2 |
| 50 × 50, 30%, có trọng số | 1.533,3 | 862,5 | 1.469,3 | 127,6 | 936,4 |

![Số nút mở rộng theo kích thước bản đồ](../results/search_expanded.png)

Bảng 3. Chi phí tuyến đường chia cho chi phí tối ưu, bản đồ có trọng số.

| Bản đồ (kích thước, vật cản, chi phí) | BFS | DFS | UCS | Greedy | A* |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 × 10, 10%, có trọng số | 1,64 | 4,92 | 1,00 | 1,62 | 1,00 |
| 10 × 10, 30%, có trọng số | 1,21 | 3,03 | 1,00 | 1,26 | 1,00 |
| 20 × 20, 10%, có trọng số | 1,73 | 12,02 | 1,00 | 1,77 | 1,00 |
| 20 × 20, 30%, có trọng số | 1,22 | 3,34 | 1,00 | 1,23 | 1,00 |
| 50 × 50, 10%, có trọng số | 1,85 | 21,01 | 1,00 | 1,98 | 1,00 |
| 50 × 50, 30%, có trọng số | 1,31 | 5,86 | 1,00 | 1,52 | 1,00 |

Trên bản đồ đồng nhất, BFS, UCS và A* luôn đạt tối ưu.

![Chi phí tuyến đường so với tối ưu](../results/search_cost_ratio.png)

Bảng 4. Thời gian chạy tính bằng mili giây.

| Bản đồ (kích thước, vật cản, chi phí) | BFS | DFS | UCS | Greedy | A* |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 × 10, 10%, đồng nhất | 0,213 | 0,159 | 0,241 | 0,044 | 0,044 |
| 10 × 10, 10%, có trọng số | 0,210 | 0,159 | 0,227 | 0,044 | 0,094 |
| 10 × 10, 30%, đồng nhất | 0,145 | 0,126 | 0,164 | 0,070 | 0,080 |
| 10 × 10, 30%, có trọng số | 0,148 | 0,128 | 0,157 | 0,075 | 0,120 |
| 20 × 20, 10%, đồng nhất | 0,906 | 0,673 | 1,032 | 0,102 | 0,104 |
| 20 × 20, 10%, có trọng số | 0,891 | 0,691 | 0,946 | 0,102 | 0,287 |
| 20 × 20, 30%, đồng nhất | 0,505 | 0,352 | 0,582 | 0,143 | 0,195 |
| 20 × 20, 30%, có trọng số | 0,492 | 0,356 | 0,575 | 0,145 | 0,424 |
| 50 × 50, 10%, đồng nhất | 5,874 | 3,280 | 6,903 | 0,270 | 0,547 |
| 50 × 50, 10%, có trọng số | 5,849 | 3,333 | 6,958 | 0,268 | 2,202 |
| 50 × 50, 30%, đồng nhất | 4,118 | 2,583 | 4,869 | 0,445 | 1,448 |
| 50 × 50, 30%, có trọng số | 4,217 | 2,611 | 4,726 | 0,451 | 3,372 |

Bảng 5. Đích không đến được, chi phí có trọng số: số nút mở rộng (bảng trên) và
thời gian chạy tính bằng mili giây (bảng dưới). Đúng như mong đợi, không thuật
toán nào tìm thấy đường.

| Bản đồ (kích thước, vật cản, chi phí) | BFS | DFS | UCS | Greedy | A* |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 × 10, 20%, có trọng số | 74,8 | 74,8 | 74,8 | 74,8 | 74,8 |
| 20 × 20, 20%, có trọng số | 312,6 | 312,6 | 312,6 | 312,6 | 312,6 |
| 50 × 50, 20%, có trọng số | 1.987,0 | 1.987,0 | 1.987,0 | 1.987,0 | 1.987,0 |

| Bản đồ (kích thước, vật cản, chi phí) | BFS | DFS | UCS | Greedy | A* |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 × 10, 20%, có trọng số | 0,204 | 0,217 | 0,232 | 0,237 | 0,246 |
| 20 × 20, 20%, có trọng số | 0,853 | 0,981 | 1,003 | 1,028 | 1,104 |
| 50 × 50, 20%, có trọng số | 5,660 | 6,318 | 6,735 | 7,021 | 7,401 |

### 4.2 Thí nghiệm 2: giải CSP

Các kịch bản ngẫu nhiên được sinh trên bản đồ 12 × 12 với 5 khung giờ. Thời gian
khứ hồi do A* tính. Mỗi lần chỉ thay đổi một yếu tố: số tác vụ, số robot hoặc số
ràng buộc. Thiết lập gốc có 10 tác vụ, 3 robot và ràng buộc mức trung bình. Ba mức
"low", "medium" và "high" quy định tần suất giới hạn robot, thêm cửa sổ thời gian,
thêm quy tắc trước sau và robot không sẵn sàng. Mỗi thiết lập có 5 bài khả thi và
5 bài bất khả thi, tổng cộng 100 bài khác nhau. Những bài có miền rỗng ngay từ đầu
bị bỏ qua, vì không cần tìm kiếm.

Có thêm một chuỗi bất khả thi do đếm số lượng: n tác vụ giống nhau cho n − 1 chỗ.

Giới hạn thời gian là 5 giây. Mỗi thời gian là trung vị của 5 lần chạy; bài giải
lâu hơn 200 ms chỉ chạy một lần. Các bảng ghi trung vị. Lần chạy chạm giới hạn
được tính với các giá trị đạt được đến lúc đó, tức là cận dưới.

Bảng 6. Toàn bộ 100 bài ngẫu nhiên.

| Bài toán | Phương pháp | Thời gian trung vị (ms) | Lớn nhất (ms) | Số lần timeout (trên 50) | Số lần kiểm tra (trung vị) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Khả thi | BT | 0,09 | 527,2 | 0 | 132 |
| Khả thi | BT+MRV | 1,31 | 107,1 | 0 | 1.978 |
| Khả thi | BT+MRV+FC | 0,19 | 9,6 | 0 | 363 |
| Khả thi | BT+MRV+MAC | 0,93 | 2,6 | 0 | 1.486 |
| Bất khả thi | BT | 2,91 | 5.000,0 | 5 | 3.836 |
| Bất khả thi | BT+MRV | 0,57 | 5.000,1 | 2 | 608 |
| Bất khả thi | BT+MRV+FC | 0,13 | 5.000,0 | 1 | 216 |
| Bất khả thi | BT+MRV+MAC | 0,19 | 20,4 | 0 | 322 |

![Thời gian giải theo số tác vụ](../results/csp_time.png)

Bảng 7. Tăng số tác vụ, bài bất khả thi.

| Số tác vụ | Phương pháp | Trạng thái | Lời gọi | Quay lui | Kiểm tra | Thời gian (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | BT | 5 bất khả thi | 10 | 9 | 63 | 0,06 |
| 4 | BT+MRV | 5 bất khả thi | 6 | 5 | 200 | 0,19 |
| 4 | BT+MRV+FC | 5 bất khả thi | 1 | 5 | 34 | 0,03 |
| 4 | BT+MRV+MAC | 5 bất khả thi | 1 | 4 | 34 | 0,03 |
| 6 | BT | 5 bất khả thi | 64 | 63 | 345 | 0,29 |
| 6 | BT+MRV | 5 bất khả thi | 4 | 3 | 109 | 0,11 |
| 6 | BT+MRV+FC | 5 bất khả thi | 2 | 3 | 34 | 0,03 |
| 6 | BT+MRV+MAC | 5 bất khả thi | 1 | 1 | 34 | 0,03 |
| 8 | BT | 5 bất khả thi | 1.729 | 1.728 | 18.532 | 13,95 |
| 8 | BT+MRV | 5 bất khả thi | 8 | 7 | 503 | 0,45 |
| 8 | BT+MRV+FC | 5 bất khả thi | 3 | 7 | 220 | 0,13 |
| 8 | BT+MRV+MAC | 5 bất khả thi | 1 | 2 | 418 | 0,27 |
| 10 | BT | 5 bất khả thi | 24.783 | 24.782 | 470.128 | 365,38 |
| 10 | BT+MRV | 5 bất khả thi | 57 | 56 | 11.984 | 7,82 |
| 10 | BT+MRV+FC | 5 bất khả thi | 19 | 56 | 2.172 | 1,26 |
| 10 | BT+MRV+MAC | 5 bất khả thi | 1 | 4 | 921 | 0,58 |
| 12 | BT | 4 bất khả thi, 1 timeout | 2.539 | 2.538 | 52.066 | 32,90 |
| 12 | BT+MRV | 5 bất khả thi | 18 | 17 | 2.013 | 1,26 |
| 12 | BT+MRV+FC | 5 bất khả thi | 13 | 17 | 314 | 0,22 |
| 12 | BT+MRV+MAC | 5 bất khả thi | 1 | 2 | 773 | 0,60 |

Bảng 8. Tăng số tác vụ, bài khả thi.

| Số tác vụ | Phương pháp | Trạng thái | Lời gọi | Quay lui | Kiểm tra | Thời gian (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | BT | 5 khả thi | 5 | 0 | 9 | 0,01 |
| 4 | BT+MRV | 5 khả thi | 5 | 0 | 129 | 0,11 |
| 4 | BT+MRV+FC | 5 khả thi | 5 | 0 | 65 | 0,04 |
| 4 | BT+MRV+MAC | 5 khả thi | 5 | 0 | 181 | 0,11 |
| 6 | BT | 5 khả thi | 7 | 0 | 44 | 0,04 |
| 6 | BT+MRV | 5 khả thi | 7 | 0 | 448 | 0,34 |
| 6 | BT+MRV+FC | 5 khả thi | 7 | 0 | 148 | 0,08 |
| 6 | BT+MRV+MAC | 5 khả thi | 7 | 0 | 400 | 0,27 |
| 8 | BT | 5 khả thi | 9 | 0 | 54 | 0,04 |
| 8 | BT+MRV | 5 khả thi | 9 | 0 | 926 | 0,64 |
| 8 | BT+MRV+FC | 5 khả thi | 9 | 0 | 248 | 0,13 |
| 8 | BT+MRV+MAC | 5 khả thi | 9 | 0 | 1.015 | 0,63 |
| 10 | BT | 5 khả thi | 11 | 0 | 131 | 0,09 |
| 10 | BT+MRV | 5 khả thi | 12 | 1 | 1.937 | 1,32 |
| 10 | BT+MRV+FC | 5 khả thi | 11 | 1 | 357 | 0,19 |
| 10 | BT+MRV+MAC | 5 khả thi | 11 | 0 | 1.503 | 0,95 |
| 12 | BT | 5 khả thi | 13 | 0 | 287 | 0,18 |
| 12 | BT+MRV | 5 khả thi | 13 | 0 | 2.942 | 1,81 |
| 12 | BT+MRV+FC | 5 khả thi | 13 | 0 | 523 | 0,26 |
| 12 | BT+MRV+MAC | 5 khả thi | 13 | 0 | 2.745 | 1,72 |

Bảng 9. Tăng số robot, bài bất khả thi.

| Số robot | Phương pháp | Trạng thái | Lời gọi | Quay lui | Kiểm tra | Thời gian (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | BT | 5 bất khả thi | 760 | 759 | 8.317 | 6,39 |
| 2 | BT+MRV | 5 bất khả thi | 24 | 23 | 2.681 | 1,83 |
| 2 | BT+MRV+FC | 5 bất khả thi | 14 | 23 | 354 | 0,27 |
| 2 | BT+MRV+MAC | 5 bất khả thi | 10 | 13 | 1.610 | 1,15 |
| 3 | BT | 5 bất khả thi | 24.783 | 24.782 | 470.128 | 365,38 |
| 3 | BT+MRV | 5 bất khả thi | 57 | 56 | 11.984 | 7,82 |
| 3 | BT+MRV+FC | 5 bất khả thi | 19 | 56 | 2.172 | 1,26 |
| 3 | BT+MRV+MAC | 5 bất khả thi | 1 | 4 | 921 | 0,58 |
| 4 | BT | 3 bất khả thi, 2 timeout | 61.545 | 61.544 | 1.104.874 | 724,93 |
| 4 | BT+MRV | 4 bất khả thi, 1 timeout | 85 | 84 | 18.148 | 12,22 |
| 4 | BT+MRV+FC | 5 bất khả thi | 27 | 84 | 2.628 | 1,55 |
| 4 | BT+MRV+MAC | 5 bất khả thi | 1 | 4 | 2.609 | 1,56 |
| 5 | BT | 4 bất khả thi, 1 timeout | 585 | 584 | 5.238 | 5,10 |
| 5 | BT+MRV | 4 bất khả thi, 1 timeout | 27 | 26 | 5.671 | 4,72 |
| 5 | BT+MRV+FC | 4 bất khả thi, 1 timeout | 5 | 26 | 850 | 0,49 |
| 5 | BT+MRV+MAC | 5 bất khả thi | 1 | 3 | 903 | 0,51 |

Bảng 10. Tăng mức ràng buộc, bài bất khả thi.

| Mức ràng buộc | Phương pháp | Trạng thái | Lời gọi | Quay lui | Kiểm tra | Thời gian (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| low | BT | 4 bất khả thi, 1 timeout | 41.173 | 41.172 | 382.886 | 275,40 |
| low | BT+MRV | 5 bất khả thi | 4 | 3 | 318 | 0,37 |
| low | BT+MRV+FC | 5 bất khả thi | 1 | 3 | 309 | 0,16 |
| low | BT+MRV+MAC | 5 bất khả thi | 1 | 3 | 309 | 0,16 |
| medium | BT | 5 bất khả thi | 24.783 | 24.782 | 470.128 | 365,38 |
| medium | BT+MRV | 5 bất khả thi | 57 | 56 | 11.984 | 7,82 |
| medium | BT+MRV+FC | 5 bất khả thi | 19 | 56 | 2.172 | 1,26 |
| medium | BT+MRV+MAC | 5 bất khả thi | 1 | 4 | 921 | 0,58 |
| high | BT | 5 bất khả thi | 9 | 8 | 35 | 0,04 |
| high | BT+MRV | 5 bất khả thi | 2 | 1 | 45 | 0,08 |
| high | BT+MRV+FC | 5 bất khả thi | 1 | 1 | 16 | 0,02 |
| high | BT+MRV+MAC | 5 bất khả thi | 1 | 1 | 16 | 0,02 |

Các bài khả thi của hai chuỗi sau nằm trong
[results/csp_summary.md](../results/csp_summary.md).

Bảng 11. Thừa một tác vụ so với số chỗ (mỗi kích thước một bài).

| Số tác vụ | Phương pháp | Trạng thái | Lời gọi | Quay lui | Kiểm tra | Thời gian (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | BT | 1 bất khả thi | 326 | 325 | 4.405 | 3,05 |
| 6 | BT+MRV | 1 bất khả thi | 326 | 325 | 12.570 | 8,23 |
| 6 | BT+MRV+FC | 1 bất khả thi | 206 | 325 | 1.585 | 1,49 |
| 6 | BT+MRV+MAC | 1 bất khả thi | 86 | 205 | 4.125 | 3,28 |
| 7 | BT | 1 bất khả thi | 1.957 | 1.956 | 38.166 | 24,71 |
| 7 | BT+MRV | 1 bất khả thi | 1.957 | 1.956 | 110.592 | 69,43 |
| 7 | BT+MRV+FC | 1 bất khả thi | 1.237 | 1.956 | 9.726 | 9,57 |
| 7 | BT+MRV+MAC | 1 bất khả thi | 517 | 1.236 | 26.046 | 21,59 |
| 8 | BT | 1 bất khả thi | 13.700 | 13.699 | 363.055 | 229,38 |
| 8 | BT+MRV | 1 bất khả thi | 13.700 | 13.699 | 1.061.774 | 636,81 |
| 8 | BT+MRV+FC | 1 bất khả thi | 8.660 | 13.699 | 68.425 | 67,72 |
| 8 | BT+MRV+MAC | 1 bất khả thi | 3.620 | 8.659 | 184.723 | 153,66 |
| 9 | BT | 1 bất khả thi | 109.601 | 109.600 | 3.781.240 | 2.314,10 |
| 9 | BT+MRV | 0 bất khả thi, 1 timeout | 83.444 | 83.438 | 8.469.592 | 5.000,03 |
| 9 | BT+MRV+FC | 1 bất khả thi | 69.281 | 109.600 | 547.912 | 559,16 |
| 9 | BT+MRV+MAC | 1 bất khả thi | 28.961 | 69.280 | 1.481.880 | 1.246,69 |

### 4.3 Thí nghiệm 3: mê cung Micromouse

Có 54 mê cung được lưu: 2 kích thước (16 × 16 và 32 × 32) × 3 tỷ lệ tường bị gỡ
khỏi một mê cung hoàn hảo (0%, 15%, 40%) × 3 loại mặt sàn (nhẵn, trọng số 1–2;
hỗn hợp, 1–9; gồ ghề, 6–9) × 3 mê cung. Khoảng 3% số ô là vật cản. Depot ở góc
dưới bên trái và điểm lấy hàng A cách ít nhất n bước. Khi gỡ 0%, giữa hai ô chỉ
có đúng một hành lang; khi gỡ 40%, mê cung khá thông thoáng. Thời gian là trung
vị của 3 lần chạy.

Bảng 12. Bảy thuật toán, trung bình trên 27 mê cung cho mỗi nhóm dòng. *Mở
rộng* đếm trạng thái: với phản lực là các cặp (ô, hướng). Với Explore, số này
gồm mọi trạng thái của mọi lần loang, và chi phí là quãng đường robot thực sự đã
chạy.

| Kích thước, cách di chuyển | Thuật toán | Số bước | Chi phí (phút) | Chi phí / tối ưu | Mở rộng | Thời gian (ms) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 16 × 16, không gắn gì, 4 hướng | BFS | 47,1 | 206,1 | 1,03 | 155 | 0,85 |
| | DFS | 82,8 | 360,0 | 2,73 | 138 | 0,78 |
| | UCS | 47,1 | 203,6 | 1,00 | 148 | 0,86 |
| | Greedy | 49,3 | 213,4 | 1,11 | 61 | 0,36 |
| | A* | 47,1 | 203,6 | 1,00 | 122 | 0,76 |
| | Flood Fill | 47,1 | 203,6 | 1,00 | 248 | 1,75 |
| | Explore | 58,2 | 245,2 | 1,33 | 8.621 | 56,96 |
| 32 × 32, phản lực, 8 hướng | BFS | 136,1 | 212,8 | 1,12 | 1.595 | 20,96 |
| | DFS | 559,1 | 1.025,2 | 20,68 | 1.365 | 18,19 |
| | UCS | 138,5 | 207,9 | 1,00 | 1.514 | 21,11 |
| | Greedy | 144,2 | 228,1 | 1,37 | 327 | 4,09 |
| | A* | 138,5 | 207,9 | 1,00 | 1.412 | 19,68 |
| | Flood Fill | 138,5 | 207,9 | 1,00 | 2.549 | 40,47 |
| | Explore | 159,1 | 254,2 | 1,65 | 119.492 | 1.910,87 |

Hai tổ hợp còn lại nằm trong
[results/maze_summary.md](../results/maze_summary.md).

Bảng 13. Tuyến nhanh nhất của từng bộ gắn khi được đi chéo, số phút trung bình
trên 6 mê cung (cả hai kích thước). Cột *Thắng* đếm số mê cung mà mỗi bộ gắn
nhanh nhất.

| Mặt sàn | Tường bị gỡ | Không gắn | Bánh xe | Bánh xích | Bộ bay | Phản lực | Thắng |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| nhẵn | 0% | 312,8 | **178,9** | 189,2 | 240,8 | 302,7 | bánh xe 6 |
| nhẵn | 15% | 64,9 | **34,8** | 40,6 | 57,5 | 56,3 | bánh xe 6 |
| nhẵn | 40% | 38,8 | **18,6** | 23,3 | 35,5 | 21,4 | bánh xe 5, phản lực 1 |
| hỗn hợp | 0% | 967,8 | 744,2 | **228,2** | 228,8 | 328,7 | bánh xích 5, bộ bay 1 |
| hỗn hợp | 15% | 197,0 | 149,1 | **46,3** | 51,4 | 60,5 | bánh xích 6 |
| hỗn hợp | 40% | 137,3 | 97,4 | 34,1 | 39,3 | **30,1** | phản lực 5, bánh xích 1 |
| gồ ghề | 0% | 1.400,8 | 1.163,4 | 245,7 | **218,6** | 328,6 | bộ bay 6 |
| gồ ghề | 15% | 424,1 | 350,1 | 72,8 | **68,9** | 85,9 | bánh xích 3, bộ bay 3 |
| gồ ghề | 40% | 207,7 | 166,2 | 35,8 | 37,1 | **28,0** | phản lực 6 |

![Tuyến nhanh nhất của từng bộ gắn](../results/maze_attachments.png)

Bước chéo rút ngắn tuyến nhanh nhất trung bình từ 2,1% (không gắn gì) đến 3,8%
(phản lực), và nhiều nhất tới 28,0% (phản lực). Số bước chéo được dùng ít, 1,2
đến 1,7 bước mỗi tuyến, vì bước chéo cần một khối 2 × 2 thông thoáng.

Bảng 14. Hiệu ứng Red Comet: tuyến ngắn nhất so với tuyến nhanh nhất trên cùng
các mê cung nhưng mặt sàn đồng nhất (mọi trọng số bằng 1), được đi chéo, 18 mê
cung mỗi dòng. Khi đó chỉ có khúc rẽ và bước chéo mới làm một tuyến dài hơn trở
nên nhanh hơn.

| Bộ gắn | Tường bị gỡ | Tuyến nhanh nhất dài hơn | Quãng đường thêm | Thời gian tiết kiệm | Bớt khúc rẽ |
| --- | --- | ---: | ---: | ---: | ---: |
| Không gắn, bộ bay | mọi mức | 0/18 mỗi loại | – | – | – |
| Bánh xe | 0% / 15% / 40% | 0 / 3 / 11 trên 18 | – / 2,7% / 6,0% | – / 2,2% / 6,7% | – / 4,0 / 5,0 |
| Bánh xích | 0% / 15% / 40% | 0 / 0 / 1 trên 18 | – / – / 0,7% | – / – / 0,1% | – / – / −1,0 |
| Phản lực | 0% / 15% / 40% | 0 / 6 / 11 trên 18 | – / 8,2% / 10,7% | – / 4,2% / 22,2% | – / 2,8 / 5,4 |

![Tỷ lệ mê cung có tuyến nhanh nhất dài hơn](../results/maze_red_comet.png)

Trong mê cung thiết kế tay `red_comet.json`, tuyến nhanh nhất tới A của phản lực
dài 24,5 ô, rẽ 3 lần, có 6 bước chéo (10,65 phút); tuyến ngắn nhất dài 14 ô, rẽ
13 lần (30,03 phút). Tuyến nhanh nhất dài hơn 75% và nhanh hơn 65%.

![Mê cung Red Comet trong cửa sổ](images/red_comet.png)

## 5. Phân tích và thảo luận

### 5.1 Các thuật toán tìm kiếm

**Tính tối ưu.** A* và UCS cho cùng chi phí trên cả 120 bản đồ có đường đi. BFS tối
thiểu hóa số bước chứ không phải thời gian. Trên bản đồ có trọng số, tuyến của BFS
tốn gấp 1,74 lần tối ưu khi có 10% vật cản và 1,25 lần khi có 30%. Khoảng cách nhỏ
hơn trên bản đồ dày đặc, vì có ít tuyến khác để tránh ô chậm. Tuyến của DFS dài hơn
nhiều, có trường hợp gấp 40 lần tối ưu.

**Heuristic có lợi khi ước lượng sát.** Trên bản đồ 50 × 50 thoáng và đồng nhất, A*
mở rộng ít nút hơn UCS 15 lần (131,5 so với 2.005,4). Với chi phí có trọng số, hệ
số này giảm còn 3,6; thêm 30% vật cản thì còn 1,6. Heuristic giả định mỗi bước mất
1 phút. Khi có 30% ô chậm, trung bình một ô mất khoảng 2,2 phút, và vật cản buộc
robot đi vòng. Ước lượng lúc đó quá thấp, và A* hoạt động gần giống UCS.

**Greedy nhanh nhưng không bảo đảm gì.** Ở mọi thiết lập có đường đi, trung bình nó
mở rộng ít nút nhất. Nó tìm được tuyến tối ưu trên 30 trong 60 bản đồ đồng nhất,
nhưng chỉ trên 2 trong 60 bản đồ có trọng số, vì nó bỏ qua chi phí.

**Ít nút hơn không có nghĩa là nhanh hơn theo cùng tỷ lệ.** BFS và UCS mở rộng cùng
số nút trên bản đồ đồng nhất, nhưng UCS chậm hơn do hàng đợi ưu tiên. Mỗi lần mở
rộng của A* tốn hơn của BFS, vì phải tính h.

**Khi đích không đến được, lợi thế biến mất.** Mọi thuật toán đều phải mở rộng hết
các ô đến được, nên số nút bằng nhau. Lúc đó BFS nhanh nhất và A* chậm nhất.

**Phát hiện khi thiết kế.** Ở phiên bản đầu, Greedy cũng mở lại trạng thái khi tìm
thấy đường rẻ hơn. Trên các bản đồ 50 × 50 có trọng số và đích không đến được, nó
mở rộng trung bình khoảng 30.900 nút, gấp 15 lần số ô đến được. Việc mở lại không
giúp gì cho Greedy, vì h không phụ thuộc vào đường đi. Phần này đã được bỏ, nhờ đó
trở lại đúng chặn O(|V|) nêu ở mục 3.5.1.

### 5.2 Các phương pháp CSP

**Heuristic không phải lúc nào cũng giảm thời gian chạy.** Trên 41 trong 50 bài
ngẫu nhiên khả thi, backtracking cơ bản nhanh nhất trong ba phương pháp bắt buộc.
Ở 38 bài, nó không phải quay lui lần nào. Khi đó MRV không có gì để tránh, nhưng ở
mỗi bước vẫn đếm giá trị hợp lệ của mọi tác vụ chưa gán: trung vị là 1.978 lần kiểm
tra ràng buộc so với 132.

**Lợi ích xuất hiện khi việc tìm kiếm gặp ngõ cụt.** Backtracking cơ bản có những
trường hợp xấu nhất. Một bài khả thi với 12 tác vụ mất khoảng 530 ms, trong khi
forward checking chỉ mất 0,2 ms. Trên các bài bất khả thi, BT+MRV+FC là phương pháp
bắt buộc nhanh nhất ở 41 trong 50 bài. Số lần timeout là 5 với BT, 2 với BT+MRV, 1
với BT+MRV+FC và 0 với MAC.

**MRV và MRV+FC quay lui số lần bằng nhau.** Ở cả 98 bài ngẫu nhiên mà hai phương
pháp đều chạy xong, số lần quay lui giống hệt nhau. Lý do là MRV ở đây đếm giá trị
hợp lệ theo phép gán hiện tại. Tác vụ hết giá trị hợp lệ sẽ được chọn ngay tiếp
theo và thất bại lập tức. Forward checking phát hiện cùng ngõ cụt đó sớm hơn một
lời gọi, và cập nhật dần số đếm thay vì tính lại. Đây chính là nhận xét ở mục
5.3.2: forward checking tính sẵn thông tin mà MRV cần. Phần lợi nằm ở số lời gọi,
số lần kiểm tra và thời gian, không nằm ở số lần quay lui.

**MRV cũng có thể chọn dở.** Ở bài `t10-r4-medium-3`, backtracking cơ bản chứng
minh bất khả thi trong 0,7 giây. BT+MRV chạm giới hạn 5 giây, còn BT+MRV+FC cần 1,3
giây. Mâu thuẫn nằm trong một chuỗi quy tắc trước sau, trong khi MRV gán trước
những tác vụ có miền nhỏ nhưng không thuộc chuỗi đó.

**MAC mạnh với chuỗi, yếu với bài toán đếm.** Chỉ riêng AC-3 đã bác bỏ được 46 trong
50 bài ngẫu nhiên bất khả thi, vì chúng mâu thuẫn với một chuỗi quy tắc trước sau
và cửa sổ thời gian. Do đó bộ mẫu này thiên vị MAC. Bảng 11 cho thấy trường hợp
ngược lại. Từng cặp tác vụ vẫn tương thích cho đến khi chỉ còn vài chỗ, nên arc
consistency không nhận ra rằng thiếu một chỗ. Ở đó MAC có ít lời gọi hơn nhưng mất
thời gian gấp khoảng hai lần forward checking.

**Thêm robot không làm việc chứng minh dễ hơn.** Số robot tăng làm miền giá trị lớn
lên. Nếu mâu thuẫn nằm ở khung giờ, mỗi robot thêm vào chỉ nhân số tổ hợp phải loại
trừ. Sáu trong tám lần timeout xảy ra ở các thiết lập 4 và 5 robot. Tuy vậy, trung
vị không tăng đều: các bài 5 robot lại thường dễ hơn các bài 4 robot.

**Ràng buộc tác động theo hai chiều.** Ràng buộc chặt thu nhỏ cây tìm kiếm: ở mức
"high", bài bất khả thi bị bác bỏ sau vài bước. Ở mức "low" và "medium",
backtracking cơ bản cần hàng chục nghìn lời gọi, vì xung đột xuất hiện muộn.

### 5.3 Mê cung và bộ gắn

**Thuật toán.** Thứ hạng của Thí nghiệm 1 vẫn đúng trong mê cung: UCS, A* và
Flood Fill tối ưu, A* mở rộng ít trạng thái nhất trong ba thuật toán này, còn
Greedy nhanh nhất nhưng đắt hơn tối ưu tới 37%. Hành lang làm heuristic yếu đi,
nên A* chỉ bớt được 7 đến 18% số trạng thái mở rộng so với UCS. DFS tệ hơn nhiều
so với trên bản đồ thoáng (tới 20,7 lần tối ưu), vì nó đi theo mọi hành lang dài
tới tận cùng. Flood Fill mở rộng gần gấp đôi A*. Đó là cái giá của việc có giá
trị cho mọi ô xuất phát, thứ mà chuột thật dùng để đi tiếp từ bất kỳ vị trí nào.
Explore phải trả giá vì không biết trước mê cung: tốn hơn tuyến tối ưu 31 đến
69% thời gian, và phải loang nhiều lần. Kết quả của nó là lượt dò đường; sau
lượt đó chuột thật đã biết mê cung và chạy đua theo tuyến tối ưu.

**Bộ gắn.** Không bộ gắn nào thắng ở mọi nơi, nên việc chọn bộ gắn cho từng
chuyến là đáng làm. Mặt sàn quyết định trước: bánh xe đua thắng trên sàn nhẵn,
bánh xích trên sàn hỗn hợp, bộ bay trên sàn gồ ghề, vì khi trọng số lớn thì số
mũ mặt sàn k quan trọng hơn tốc độ. Độ thông thoáng quyết định sau: khi gỡ 40%
số tường, những đoạn thẳng và đoạn chéo dài giúp tốc độ của phản lực bù lại cho
việc rẽ chậm, và nó thắng trên sàn hỗn hợp lẫn gồ ghề. Trong mê cung hoàn hảo
(0%), phản lực không lần nào nhanh nhất. Kế hoạch cho `micromouse.json`, có ba
vùng mặt sàn, dùng bánh xe, bánh xích và phản lực cho các tác vụ khác nhau.

**Hiệu ứng Red Comet.** Hiệu ứng cần hai điều: rẽ phải tốn thời gian, và có chỗ
để tránh khúc rẽ. Khi không gắn gì hoặc dùng bộ bay (thời gian rẽ nhỏ so với
thời gian bay), tuyến ngắn nhất luôn cũng là tuyến nhanh nhất. Trong mê cung
hoàn hảo chỉ có một tuyến, nên hiệu ứng không thể xảy ra. Trong mê cung thông
thoáng, tuyến nhanh nhất dài hơn ở 61% số mê cung với cả bánh xe đua lẫn phản
lực. Phản lực tiết kiệm 22% thời gian với quãng đường dài hơn 10,7% và bớt 5,4
khúc rẽ, đúng kiểu đánh đổi được kể về Red Comet: một tuyến dài hơn, ít khúc rẽ
hơn và có những đoạn chéo dài hơn.

### 5.4 Khuyến nghị

Mặc định, chương trình mô phỏng dùng A* và BT+MRV+FC. A* tối ưu và không mở rộng
nhiều nút hơn UCS trên bản đồ nào trong số 120 bản đồ. BT+MRV+FC tốn ít chi phí
trên bài dễ và tránh được hầu hết các lần tìm kiếm kéo dài. Nên chọn MAC khi có
nhiều quy tắc trước sau. Trong mê cung, bộ lập kế hoạch nên chọn bộ gắn cho
từng chuyến (`auto`): bộ tốt nhất phụ thuộc vào mặt sàn và độ thông thoáng, còn
việc chọn chỉ tốn một lần tìm kiếm A* cho mỗi bộ gắn.

### 5.5 Hạn chế

- Các bài ngẫu nhiên không phải dữ liệu của kho thật. Với 5 bài cho mỗi thiết lập,
  trung vị chỉ cho thấy xu hướng chứ không phải quy luật chính xác. Số tác vụ và
  thời gian chạy không có quan hệ chặt chẽ: các bài bất khả thi 12 tác vụ tình cờ
  dễ hơn các bài 10 tác vụ.
- Các bài được sinh cho đến khi đủ số bài bất khả thi, nên tỷ lệ bất khả thi không
  nói lên điều gì về các kỳ lập kế hoạch thực tế.
- Bộ giải không khai thác tính đối xứng. Robot hoặc tác vụ thay thế được cho nhau
  làm công sức tìm kiếm tăng gấp nhiều lần, như trong `timeout_hard.json`. Ràng
  buộc phá đối xứng (mục 5.5) hoặc phép đếm cho Alldiff (mục 5.2.5) sẽ giúp ích.
- Lịch tìm được là khả thi nhưng không được tối ưu hóa. Tối thiểu hóa khung giờ
  cuối cùng được dùng hoặc tổng thời gian di chuyển sẽ là bài toán tối ưu có ràng
  buộc (mục 5.1.3).
- Các robot có thể gặp nhau trong cùng một ô, vì tránh va chạm nằm ngoài phạm vi.
  Hệ thống thật sẽ cần tuyến đường phụ thuộc vào thời gian.
- Giá trị của các bộ gắn là giả định để minh họa các đánh đổi, không phải số đo
  của thiết bị thật. Robot được coi là xuất phát đã quay đúng hướng của bước đầu
  tiên, và giữ một bộ gắn cho cả chuyến khứ hồi.
- Bước chéo chỉ được đi qua khối 2 × 2 thông thoáng. Chuột Micromouse thật còn
  chạy chéo qua các hành lang bậc thang, điều cần mô hình hình học mịn hơn ô
  lưới, và nó tăng tốc, phanh thay vì chạy với vận tốc không đổi. Các số liệu về
  Red Comet lấy từ nguồn thứ cấp.

## 6. Kết luận

Dự án kết nối tìm kiếm trong không gian trạng thái với bài toán thỏa mãn ràng buộc.
Chi phí tuyến đường do A* tính quyết định những cặp (robot, khung giờ) nào có thể
dùng, rồi tìm kiếm quay lui tìm ra lịch hoặc chứng minh không có lịch nào. Các thí
nghiệm xác nhận lý thuyết về tính tối ưu. Chúng cũng cho thấy lợi ích của heuristic
phụ thuộc vào từng bài: A* mất phần lớn lợi thế khi ước lượng chi phí kém, còn MRV
chỉ là chi phí thừa khi việc tìm kiếm không gặp ngõ cụt. Phần mở rộng
Micromouse cho thấy cùng bộ máy tìm kiếm đó xử lý được tường, khúc rẽ và bước
chéo khi hướng đi trở thành một phần của trạng thái, và tuyến nhanh nhất có thể
dài hơn hẳn tuyến ngắn nhất khi việc rẽ diễn ra chậm.

## Tài liệu tham khảo

Russell, S. J., & Norvig, P. (2022). *Artificial Intelligence: A Modern Approach*
(4th ed., Global Edition). Pearson. Chương 3, 4 và 5.

Micromouse Online. (2017, November 26). *Japan Micromouse 2017*.
https://micromouseonline.com/2017/11/26/japan-micromouse-2017/

Veritasium. (2023). *The Fastest Maze-Solving Competition On Earth* [Video].
https://www.veritasium.com/videos/2023/6/6/the-fastest-maze-solving-competition-on-earth
