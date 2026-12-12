# Experiment 1 - search algorithms

Means over the maps of each setting. Python 3.14.5, Windows 11, AMD64.

## 10 x 10, 10% obstacles, uniform costs (10 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 10/10 | 10.9 | 10.9 | 1.00 | 77.1 | 0.213 |
| DFS | 10/10 | 32.5 | 32.5 | 2.97 | 53.2 | 0.159 |
| UCS | 10/10 | 10.9 | 10.9 | 1.00 | 77.1 | 0.241 |
| Greedy | 10/10 | 11.1 | 11.1 | 1.02 | 11.2 | 0.044 |
| A* | 10/10 | 10.9 | 10.9 | 1.00 | 11.3 | 0.044 |

## 10 x 10, 10% obstacles, weighted costs (10 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 10/10 | 10.9 | 23.7 | 1.64 | 77.1 | 0.210 |
| DFS | 10/10 | 32.5 | 71.3 | 4.92 | 53.2 | 0.159 |
| UCS | 10/10 | 12.5 | 14.9 | 1.00 | 70.8 | 0.227 |
| Greedy | 10/10 | 11.1 | 23.5 | 1.62 | 11.2 | 0.044 |
| A* | 10/10 | 12.5 | 14.9 | 1.00 | 25.0 | 0.094 |

## 10 x 10, 30% obstacles, uniform costs (10 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 10/10 | 14.4 | 14.4 | 1.00 | 57.3 | 0.145 |
| DFS | 10/10 | 29.8 | 29.8 | 2.18 | 46.1 | 0.126 |
| UCS | 10/10 | 14.4 | 14.4 | 1.00 | 57.3 | 0.164 |
| Greedy | 10/10 | 15.4 | 15.4 | 1.07 | 21.6 | 0.070 |
| A* | 10/10 | 14.4 | 14.4 | 1.00 | 23.9 | 0.080 |

## 10 x 10, 30% obstacles, weighted costs (10 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 10/10 | 14.4 | 30.4 | 1.21 | 57.3 | 0.148 |
| DFS | 10/10 | 29.8 | 63.4 | 3.03 | 46.1 | 0.128 |
| UCS | 10/10 | 15.0 | 24.6 | 1.00 | 53.1 | 0.157 |
| Greedy | 10/10 | 15.4 | 32.2 | 1.26 | 21.6 | 0.075 |
| A* | 10/10 | 15.0 | 24.6 | 1.00 | 36.2 | 0.120 |

## 20 x 20, 10% obstacles, uniform costs (10 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 10/10 | 24.0 | 24.0 | 1.00 | 320.6 | 0.906 |
| DFS | 10/10 | 154.2 | 154.2 | 6.44 | 220.4 | 0.673 |
| UCS | 10/10 | 24.0 | 24.0 | 1.00 | 320.6 | 1.032 |
| Greedy | 10/10 | 24.8 | 24.8 | 1.03 | 25.2 | 0.102 |
| A* | 10/10 | 24.0 | 24.0 | 1.00 | 25.8 | 0.104 |

## 20 x 20, 10% obstacles, weighted costs (10 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 10/10 | 24.0 | 49.6 | 1.73 | 320.6 | 0.891 |
| DFS | 10/10 | 154.2 | 340.2 | 12.02 | 220.4 | 0.691 |
| UCS | 10/10 | 25.6 | 28.8 | 1.00 | 284.4 | 0.946 |
| Greedy | 10/10 | 24.8 | 50.8 | 1.77 | 25.2 | 0.102 |
| A* | 10/10 | 25.6 | 28.8 | 1.00 | 73.6 | 0.287 |

## 20 x 20, 30% obstacles, uniform costs (10 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 10/10 | 28.3 | 28.3 | 1.00 | 192.8 | 0.505 |
| DFS | 10/10 | 78.1 | 78.1 | 2.83 | 123.7 | 0.352 |
| UCS | 10/10 | 28.3 | 28.3 | 1.00 | 192.8 | 0.582 |
| Greedy | 10/10 | 30.1 | 30.1 | 1.06 | 41.8 | 0.143 |
| A* | 10/10 | 28.3 | 28.3 | 1.00 | 57.3 | 0.195 |

## 20 x 20, 30% obstacles, weighted costs (10 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 10/10 | 28.3 | 67.9 | 1.22 | 192.8 | 0.492 |
| DFS | 10/10 | 78.1 | 180.9 | 3.34 | 123.7 | 0.356 |
| UCS | 10/10 | 30.1 | 56.1 | 1.00 | 186.1 | 0.575 |
| Greedy | 10/10 | 30.1 | 69.3 | 1.23 | 41.8 | 0.145 |
| A* | 10/10 | 30.5 | 56.1 | 1.00 | 128.5 | 0.424 |

## 50 x 50, 10% obstacles, uniform costs (10 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 10/10 | 60.0 | 60.0 | 1.00 | 2005.4 | 5.874 |
| DFS | 10/10 | 709.6 | 709.6 | 11.85 | 999.2 | 3.280 |
| UCS | 10/10 | 60.0 | 60.0 | 1.00 | 2005.4 | 6.903 |
| Greedy | 10/10 | 62.8 | 62.8 | 1.05 | 64.4 | 0.270 |
| A* | 10/10 | 60.0 | 60.0 | 1.00 | 131.5 | 0.547 |

## 50 x 50, 10% obstacles, weighted costs (10 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 10/10 | 60.0 | 134.8 | 1.85 | 2005.4 | 5.849 |
| DFS | 10/10 | 709.6 | 1522.4 | 21.01 | 999.2 | 3.333 |
| UCS | 10/10 | 62.6 | 72.6 | 1.00 | 1966.0 | 6.958 |
| Greedy | 10/10 | 62.8 | 144.0 | 1.98 | 64.4 | 0.268 |
| A* | 10/10 | 63.0 | 72.6 | 1.00 | 545.5 | 2.202 |

## 50 x 50, 30% obstacles, uniform costs (10 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 10/10 | 69.9 | 69.9 | 1.00 | 1533.3 | 4.118 |
| DFS | 10/10 | 321.1 | 321.1 | 4.59 | 862.5 | 2.583 |
| UCS | 10/10 | 69.9 | 69.9 | 1.00 | 1533.3 | 4.869 |
| Greedy | 10/10 | 82.3 | 82.3 | 1.18 | 127.6 | 0.445 |
| A* | 10/10 | 69.9 | 69.9 | 1.00 | 400.2 | 1.448 |

## 50 x 50, 30% obstacles, weighted costs (10 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 10/10 | 69.9 | 157.5 | 1.31 | 1533.3 | 4.217 |
| DFS | 10/10 | 321.1 | 701.1 | 5.86 | 862.5 | 2.611 |
| UCS | 10/10 | 77.1 | 120.3 | 1.00 | 1469.3 | 4.726 |
| Greedy | 10/10 | 82.3 | 182.7 | 1.52 | 127.6 | 0.451 |
| A* | 10/10 | 77.1 | 120.3 | 1.00 | 936.4 | 3.372 |

## 10 x 10, 20% obstacles, uniform costs, goal unreachable (5 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 0/5 | - | - | - | 74.8 | 0.195 |
| DFS | 0/5 | - | - | - | 74.8 | 0.220 |
| UCS | 0/5 | - | - | - | 74.8 | 0.227 |
| Greedy | 0/5 | - | - | - | 74.8 | 0.239 |
| A* | 0/5 | - | - | - | 74.8 | 0.250 |

## 10 x 10, 20% obstacles, weighted costs, goal unreachable (5 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 0/5 | - | - | - | 74.8 | 0.204 |
| DFS | 0/5 | - | - | - | 74.8 | 0.217 |
| UCS | 0/5 | - | - | - | 74.8 | 0.232 |
| Greedy | 0/5 | - | - | - | 74.8 | 0.237 |
| A* | 0/5 | - | - | - | 74.8 | 0.246 |

## 20 x 20, 20% obstacles, uniform costs, goal unreachable (5 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 0/5 | - | - | - | 312.6 | 0.843 |
| DFS | 0/5 | - | - | - | 312.6 | 0.937 |
| UCS | 0/5 | - | - | - | 312.6 | 0.974 |
| Greedy | 0/5 | - | - | - | 312.6 | 1.018 |
| A* | 0/5 | - | - | - | 312.6 | 1.127 |

## 20 x 20, 20% obstacles, weighted costs, goal unreachable (5 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 0/5 | - | - | - | 312.6 | 0.853 |
| DFS | 0/5 | - | - | - | 312.6 | 0.981 |
| UCS | 0/5 | - | - | - | 312.6 | 1.003 |
| Greedy | 0/5 | - | - | - | 312.6 | 1.028 |
| A* | 0/5 | - | - | - | 312.6 | 1.104 |

## 50 x 50, 20% obstacles, uniform costs, goal unreachable (5 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 0/5 | - | - | - | 1987.0 | 5.645 |
| DFS | 0/5 | - | - | - | 1987.0 | 6.354 |
| UCS | 0/5 | - | - | - | 1987.0 | 6.638 |
| Greedy | 0/5 | - | - | - | 1987.0 | 6.997 |
| A* | 0/5 | - | - | - | 1987.0 | 7.504 |

## 50 x 50, 20% obstacles, weighted costs, goal unreachable (5 maps)

| Algorithm | Path found | Moves | Cost | Cost / optimal | Expanded | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| BFS | 0/5 | - | - | - | 1987.0 | 5.660 |
| DFS | 0/5 | - | - | - | 1987.0 | 6.318 |
| UCS | 0/5 | - | - | - | 1987.0 | 6.735 |
| Greedy | 0/5 | - | - | - | 1987.0 | 7.021 |
| A* | 0/5 | - | - | - | 1987.0 | 7.401 |
