# Báo cáo dự án

[English](REPORT.md)

**Hệ thống quản lý robot kho hàng thông minh: tìm đường và xếp lịch tác vụ bằng
các thuật toán tìm kiếm của AI**

Nhóm: *(tên nhóm)* — Thành viên: *(họ tên và mã số sinh viên)*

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

### 5.3 Khuyến nghị

Mặc định, chương trình mô phỏng dùng A* và BT+MRV+FC. A* tối ưu và không mở rộng
nhiều nút hơn UCS trên bản đồ nào trong số 120 bản đồ. BT+MRV+FC tốn ít chi phí
trên bài dễ và tránh được hầu hết các lần tìm kiếm kéo dài. Nên chọn MAC khi có
nhiều quy tắc trước sau.

### 5.4 Hạn chế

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

## 6. Kết luận

Dự án kết nối tìm kiếm trong không gian trạng thái với bài toán thỏa mãn ràng buộc.
Chi phí tuyến đường do A* tính quyết định những cặp (robot, khung giờ) nào có thể
dùng, rồi tìm kiếm quay lui tìm ra lịch hoặc chứng minh không có lịch nào. Các thí
nghiệm xác nhận lý thuyết về tính tối ưu. Chúng cũng cho thấy lợi ích của heuristic
phụ thuộc vào từng bài: A* mất phần lớn lợi thế khi ước lượng chi phí kém, còn MRV
chỉ là chi phí thừa khi việc tìm kiếm không gặp ngõ cụt.

## Tài liệu tham khảo

Russell, S. J., & Norvig, P. (2022). *Artificial Intelligence: A Modern Approach*
(4th ed., Global Edition). Pearson. Chương 3 và 5.
