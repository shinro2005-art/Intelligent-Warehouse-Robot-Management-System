# Experiment 2 - CSP solving

Medians over the instances of each setting; time limit 5 s. Values of runs that hit the limit are lower bounds and are included as such. Python 3.14.5, Windows 11, AMD64.

## Number of tasks (3 robots, medium constraints) - feasible instances

| Setting | Method | Status | Calls | Backtracks | Checks | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| 4 | BT | 5 feasible | 5 | 0 | 9 | 0.01 |
| 4 | BT+MRV | 5 feasible | 5 | 0 | 129 | 0.11 |
| 4 | BT+MRV+FC | 5 feasible | 5 | 0 | 65 | 0.04 |
| 4 | BT+MRV+MAC | 5 feasible | 5 | 0 | 181 | 0.11 |
| 6 | BT | 5 feasible | 7 | 0 | 44 | 0.04 |
| 6 | BT+MRV | 5 feasible | 7 | 0 | 448 | 0.34 |
| 6 | BT+MRV+FC | 5 feasible | 7 | 0 | 148 | 0.08 |
| 6 | BT+MRV+MAC | 5 feasible | 7 | 0 | 400 | 0.27 |
| 8 | BT | 5 feasible | 9 | 0 | 54 | 0.04 |
| 8 | BT+MRV | 5 feasible | 9 | 0 | 926 | 0.64 |
| 8 | BT+MRV+FC | 5 feasible | 9 | 0 | 248 | 0.13 |
| 8 | BT+MRV+MAC | 5 feasible | 9 | 0 | 1,015 | 0.63 |
| 10 | BT | 5 feasible | 11 | 0 | 131 | 0.09 |
| 10 | BT+MRV | 5 feasible | 12 | 1 | 1,937 | 1.32 |
| 10 | BT+MRV+FC | 5 feasible | 11 | 1 | 357 | 0.19 |
| 10 | BT+MRV+MAC | 5 feasible | 11 | 0 | 1,503 | 0.95 |
| 12 | BT | 5 feasible | 13 | 0 | 287 | 0.18 |
| 12 | BT+MRV | 5 feasible | 13 | 0 | 2,942 | 1.81 |
| 12 | BT+MRV+FC | 5 feasible | 13 | 0 | 523 | 0.26 |
| 12 | BT+MRV+MAC | 5 feasible | 13 | 0 | 2,745 | 1.72 |

## Number of tasks (3 robots, medium constraints) - infeasible instances

| Setting | Method | Status | Calls | Backtracks | Checks | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| 4 | BT | 5 infeasible | 10 | 9 | 63 | 0.06 |
| 4 | BT+MRV | 5 infeasible | 6 | 5 | 200 | 0.19 |
| 4 | BT+MRV+FC | 5 infeasible | 1 | 5 | 34 | 0.03 |
| 4 | BT+MRV+MAC | 5 infeasible | 1 | 4 | 34 | 0.03 |
| 6 | BT | 5 infeasible | 64 | 63 | 345 | 0.29 |
| 6 | BT+MRV | 5 infeasible | 4 | 3 | 109 | 0.11 |
| 6 | BT+MRV+FC | 5 infeasible | 2 | 3 | 34 | 0.03 |
| 6 | BT+MRV+MAC | 5 infeasible | 1 | 1 | 34 | 0.03 |
| 8 | BT | 5 infeasible | 1,729 | 1,728 | 18,532 | 13.95 |
| 8 | BT+MRV | 5 infeasible | 8 | 7 | 503 | 0.45 |
| 8 | BT+MRV+FC | 5 infeasible | 3 | 7 | 220 | 0.13 |
| 8 | BT+MRV+MAC | 5 infeasible | 1 | 2 | 418 | 0.27 |
| 10 | BT | 5 infeasible | 24,783 | 24,782 | 470,128 | 365.38 |
| 10 | BT+MRV | 5 infeasible | 57 | 56 | 11,984 | 7.82 |
| 10 | BT+MRV+FC | 5 infeasible | 19 | 56 | 2,172 | 1.26 |
| 10 | BT+MRV+MAC | 5 infeasible | 1 | 4 | 921 | 0.58 |
| 12 | BT | 4 infeasible, 1 timeout | 2,539 | 2,538 | 52,066 | 32.90 |
| 12 | BT+MRV | 5 infeasible | 18 | 17 | 2,013 | 1.26 |
| 12 | BT+MRV+FC | 5 infeasible | 13 | 17 | 314 | 0.22 |
| 12 | BT+MRV+MAC | 5 infeasible | 1 | 2 | 773 | 0.60 |

## Number of robots (10 tasks, medium constraints) - feasible instances

| Setting | Method | Status | Calls | Backtracks | Checks | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | BT | 5 feasible | 130 | 119 | 1,452 | 1.06 |
| 2 | BT+MRV | 5 feasible | 12 | 1 | 1,462 | 0.98 |
| 2 | BT+MRV+FC | 5 feasible | 11 | 1 | 301 | 0.16 |
| 2 | BT+MRV+MAC | 5 feasible | 11 | 0 | 1,605 | 1.09 |
| 3 | BT | 5 feasible | 11 | 0 | 131 | 0.09 |
| 3 | BT+MRV | 5 feasible | 12 | 1 | 1,937 | 1.32 |
| 3 | BT+MRV+FC | 5 feasible | 11 | 1 | 357 | 0.19 |
| 3 | BT+MRV+MAC | 5 feasible | 11 | 0 | 1,503 | 0.95 |
| 4 | BT | 5 feasible | 11 | 0 | 115 | 0.08 |
| 4 | BT+MRV | 5 feasible | 13 | 2 | 2,835 | 1.83 |
| 4 | BT+MRV+FC | 5 feasible | 11 | 2 | 610 | 0.30 |
| 4 | BT+MRV+MAC | 5 feasible | 11 | 0 | 2,861 | 1.76 |
| 5 | BT | 5 feasible | 11 | 0 | 136 | 0.10 |
| 5 | BT+MRV | 5 feasible | 12 | 1 | 3,650 | 2.31 |
| 5 | BT+MRV+FC | 5 feasible | 11 | 1 | 778 | 0.36 |
| 5 | BT+MRV+MAC | 5 feasible | 11 | 0 | 3,876 | 2.23 |

## Number of robots (10 tasks, medium constraints) - infeasible instances

| Setting | Method | Status | Calls | Backtracks | Checks | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | BT | 5 infeasible | 760 | 759 | 8,317 | 6.39 |
| 2 | BT+MRV | 5 infeasible | 24 | 23 | 2,681 | 1.83 |
| 2 | BT+MRV+FC | 5 infeasible | 14 | 23 | 354 | 0.27 |
| 2 | BT+MRV+MAC | 5 infeasible | 10 | 13 | 1,610 | 1.15 |
| 3 | BT | 5 infeasible | 24,783 | 24,782 | 470,128 | 365.38 |
| 3 | BT+MRV | 5 infeasible | 57 | 56 | 11,984 | 7.82 |
| 3 | BT+MRV+FC | 5 infeasible | 19 | 56 | 2,172 | 1.26 |
| 3 | BT+MRV+MAC | 5 infeasible | 1 | 4 | 921 | 0.58 |
| 4 | BT | 3 infeasible, 2 timeout | 61,545 | 61,544 | 1,104,874 | 724.93 |
| 4 | BT+MRV | 4 infeasible, 1 timeout | 85 | 84 | 18,148 | 12.22 |
| 4 | BT+MRV+FC | 5 infeasible | 27 | 84 | 2,628 | 1.55 |
| 4 | BT+MRV+MAC | 5 infeasible | 1 | 4 | 2,609 | 1.56 |
| 5 | BT | 4 infeasible, 1 timeout | 585 | 584 | 5,238 | 5.10 |
| 5 | BT+MRV | 4 infeasible, 1 timeout | 27 | 26 | 5,671 | 4.72 |
| 5 | BT+MRV+FC | 4 infeasible, 1 timeout | 5 | 26 | 850 | 0.49 |
| 5 | BT+MRV+MAC | 5 infeasible | 1 | 3 | 903 | 0.51 |

## Constraint level (10 tasks, 3 robots) - feasible instances

| Setting | Method | Status | Calls | Backtracks | Checks | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| low | BT | 5 feasible | 11 | 0 | 173 | 0.11 |
| low | BT+MRV | 5 feasible | 11 | 0 | 2,207 | 1.46 |
| low | BT+MRV+FC | 5 feasible | 11 | 0 | 517 | 0.24 |
| low | BT+MRV+MAC | 5 feasible | 11 | 0 | 3,255 | 1.93 |
| medium | BT | 5 feasible | 11 | 0 | 131 | 0.09 |
| medium | BT+MRV | 5 feasible | 12 | 1 | 1,937 | 1.32 |
| medium | BT+MRV+FC | 5 feasible | 11 | 1 | 357 | 0.19 |
| medium | BT+MRV+MAC | 5 feasible | 11 | 0 | 1,503 | 0.95 |
| high | BT | 5 feasible | 12 | 1 | 187 | 0.12 |
| high | BT+MRV | 5 feasible | 13 | 2 | 1,511 | 1.03 |
| high | BT+MRV+FC | 5 feasible | 11 | 2 | 312 | 0.18 |
| high | BT+MRV+MAC | 5 feasible | 11 | 0 | 1,004 | 0.66 |

## Constraint level (10 tasks, 3 robots) - infeasible instances

| Setting | Method | Status | Calls | Backtracks | Checks | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| low | BT | 4 infeasible, 1 timeout | 41,173 | 41,172 | 382,886 | 275.40 |
| low | BT+MRV | 5 infeasible | 4 | 3 | 318 | 0.37 |
| low | BT+MRV+FC | 5 infeasible | 1 | 3 | 309 | 0.16 |
| low | BT+MRV+MAC | 5 infeasible | 1 | 3 | 309 | 0.16 |
| medium | BT | 5 infeasible | 24,783 | 24,782 | 470,128 | 365.38 |
| medium | BT+MRV | 5 infeasible | 57 | 56 | 11,984 | 7.82 |
| medium | BT+MRV+FC | 5 infeasible | 19 | 56 | 2,172 | 1.26 |
| medium | BT+MRV+MAC | 5 infeasible | 1 | 4 | 921 | 0.58 |
| high | BT | 5 infeasible | 9 | 8 | 35 | 0.04 |
| high | BT+MRV | 5 infeasible | 2 | 1 | 45 | 0.08 |
| high | BT+MRV+FC | 5 infeasible | 1 | 1 | 16 | 0.02 |
| high | BT+MRV+MAC | 5 infeasible | 1 | 1 | 16 | 0.02 |

## One task more than robot-slot pairs (1 instance per size) - infeasible instances

| Setting | Method | Status | Calls | Backtracks | Checks | Time (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| 6 | BT | 1 infeasible | 326 | 325 | 4,405 | 3.05 |
| 6 | BT+MRV | 1 infeasible | 326 | 325 | 12,570 | 8.23 |
| 6 | BT+MRV+FC | 1 infeasible | 206 | 325 | 1,585 | 1.49 |
| 6 | BT+MRV+MAC | 1 infeasible | 86 | 205 | 4,125 | 3.28 |
| 7 | BT | 1 infeasible | 1,957 | 1,956 | 38,166 | 24.71 |
| 7 | BT+MRV | 1 infeasible | 1,957 | 1,956 | 110,592 | 69.43 |
| 7 | BT+MRV+FC | 1 infeasible | 1,237 | 1,956 | 9,726 | 9.57 |
| 7 | BT+MRV+MAC | 1 infeasible | 517 | 1,236 | 26,046 | 21.59 |
| 8 | BT | 1 infeasible | 13,700 | 13,699 | 363,055 | 229.38 |
| 8 | BT+MRV | 1 infeasible | 13,700 | 13,699 | 1,061,774 | 636.81 |
| 8 | BT+MRV+FC | 1 infeasible | 8,660 | 13,699 | 68,425 | 67.72 |
| 8 | BT+MRV+MAC | 1 infeasible | 3,620 | 8,659 | 184,723 | 153.66 |
| 9 | BT | 1 infeasible | 109,601 | 109,600 | 3,781,240 | 2,314.10 |
| 9 | BT+MRV | 0 infeasible, 1 timeout | 83,444 | 83,438 | 8,469,592 | 5,000.03 |
| 9 | BT+MRV+FC | 1 infeasible | 69,281 | 109,600 | 547,912 | 559.16 |
| 9 | BT+MRV+MAC | 1 infeasible | 28,961 | 69,280 | 1,481,880 | 1,246.69 |
