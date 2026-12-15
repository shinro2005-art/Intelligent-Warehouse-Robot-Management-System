# Experiment 3 - Micromouse mazes

54 mazes, depot to pickup A. Python 3.14.5, Windows 11, AMD64.

## A. Algorithms: 16 x 16, basic, 4 directions (27 mazes)

| Algorithm | Moves | Cost (min) | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- |
| BFS | 47.1 | 206.1 | 1.03 | 155 | 0.85 |
| DFS | 82.8 | 360.0 | 2.73 | 138 | 0.78 |
| UCS | 47.1 | 203.6 | 1.00 | 148 | 0.86 |
| Greedy | 49.3 | 213.4 | 1.11 | 61 | 0.36 |
| A* | 47.1 | 203.6 | 1.00 | 122 | 0.76 |
| Flood Fill | 47.1 | 203.6 | 1.00 | 248 | 1.75 |
| Explore | 58.2 | 245.2 | 1.33 | 8621 | 56.96 |

## A. Algorithms: 32 x 32, basic, 4 directions (27 mazes)

| Algorithm | Moves | Cost (min) | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- |
| BFS | 138.5 | 641.7 | 1.03 | 629 | 3.66 |
| DFS | 285.2 | 1331.6 | 4.53 | 598 | 3.68 |
| UCS | 138.9 | 636.6 | 1.00 | 613 | 3.82 |
| Greedy | 144.6 | 669.9 | 1.15 | 190 | 1.17 |
| A* | 138.9 | 636.6 | 1.00 | 532 | 3.64 |
| Flood Fill | 138.8 | 636.6 | 1.00 | 993 | 7.03 |
| Explore | 158.7 | 724.9 | 1.31 | 99391 | 664.69 |

## A. Algorithms: 16 x 16, jet, 8 directions (27 mazes)

| Algorithm | Moves | Cost (min) | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- |
| BFS | 46.0 | 69.6 | 1.07 | 390 | 5.02 |
| DFS | 156.6 | 273.6 | 10.33 | 292 | 3.83 |
| UCS | 46.3 | 68.2 | 1.00 | 348 | 4.63 |
| Greedy | 47.3 | 73.6 | 1.21 | 99 | 1.26 |
| A* | 46.3 | 68.2 | 1.00 | 323 | 4.42 |
| Flood Fill | 46.3 | 68.2 | 1.00 | 635 | 10.03 |
| Explore | 58.1 | 91.8 | 1.69 | 10294 | 154.47 |

## A. Algorithms: 32 x 32, jet, 8 directions (27 mazes)

| Algorithm | Moves | Cost (min) | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- |
| BFS | 136.1 | 212.8 | 1.12 | 1595 | 20.96 |
| DFS | 559.1 | 1025.2 | 20.68 | 1365 | 18.19 |
| UCS | 138.5 | 207.9 | 1.00 | 1514 | 21.11 |
| Greedy | 144.2 | 228.1 | 1.37 | 327 | 4.09 |
| A* | 138.5 | 207.9 | 1.00 | 1412 | 19.68 |
| Flood Fill | 138.5 | 207.9 | 1.00 | 2549 | 40.47 |
| Explore | 159.1 | 254.2 | 1.65 | 119492 | 1910.87 |

## B. Fastest route per attachment (diagonal moves on, mean minutes)

| Floor | Walls removed | basic (min) | wheels (min) | tracks (min) | drone (min) | jet (min) | Fastest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| smooth | 0% | 312.8 | 178.9 | 189.2 | 240.8 | 302.7 | wheels 6 |
| smooth | 15% | 64.9 | 34.8 | 40.6 | 57.5 | 56.3 | wheels 6 |
| smooth | 40% | 38.8 | 18.6 | 23.3 | 35.5 | 21.4 | wheels 5, jet 1 |
| mixed | 0% | 967.8 | 744.2 | 228.2 | 228.8 | 328.7 | tracks 5, drone 1 |
| mixed | 15% | 197.0 | 149.1 | 46.3 | 51.4 | 60.5 | tracks 6 |
| mixed | 40% | 137.3 | 97.4 | 34.1 | 39.3 | 30.1 | jet 5, tracks 1 |
| rough | 0% | 1400.8 | 1163.4 | 245.7 | 218.6 | 328.6 | drone 6 |
| rough | 15% | 424.1 | 350.1 | 72.8 | 68.9 | 85.9 | tracks 3, drone 3 |
| rough | 40% | 207.7 | 166.2 | 35.8 | 37.1 | 28.0 | jet 6 |

## B. What diagonal moves save (fastest route, all mazes)

| Attachment | Mean saving | Largest saving | Diagonal moves used, mean |
| --- | --- | --- | --- |
| basic | 2.1% | 14.1% | 1.5 |
| wheels | 2.7% | 15.1% | 1.5 |
| tracks | 2.7% | 15.2% | 1.7 |
| drone | 2.3% | 11.8% | 1.7 |
| jet | 3.8% | 28.0% | 1.2 |

## C. Red Comet effect (uniform floor, diagonal moves on)

| Attachment | Walls removed | Fastest route is longer | Extra distance, mean | Time saved, mean | Fewer turns, mean |
| --- | --- | --- | --- | --- | --- |
| basic | 0% | 0/18 | - | - | - |
| basic | 15% | 0/18 | - | - | - |
| basic | 40% | 0/18 | - | - | - |
| wheels | 0% | 0/18 | - | - | - |
| wheels | 15% | 3/18 | 2.7% | 2.2% | 4.0 |
| wheels | 40% | 11/18 | 6.0% | 6.7% | 5.0 |
| tracks | 0% | 0/18 | - | - | - |
| tracks | 15% | 0/18 | - | - | - |
| tracks | 40% | 1/18 | 0.7% | 0.1% | -1.0 |
| drone | 0% | 0/18 | - | - | - |
| drone | 15% | 0/18 | - | - | - |
| drone | 40% | 0/18 | - | - | - |
| jet | 0% | 0/18 | - | - | - |
| jet | 15% | 6/18 | 8.2% | 4.2% | 2.8 |
| jet | 40% | 11/18 | 10.7% | 22.2% | 5.4 |
