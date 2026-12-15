# User guide

[Tiếng Việt](USER_GUIDE.vi.md)

## 1. Start

```
python -m warehouse
```

The window opens with the worked example of the project brief, already planned.
To open another scenario, choose it in the **Scenario** list, use **Open...**,
or pass it on the command line: `python -m warehouse gui my_scenario.json`.

| Sample scenario | Shows |
| --- | --- |
| `example.json` | Worked example, feasible |
| `warehouse_large.json` | 10 × 16 warehouse, 3 robots, 4 slots, 10 tasks, feasible |
| `infeasible_short_slot.json` | Slot 1 has only 15 minutes |
| `infeasible_conflict.json` | Every task fits alone, but A and D need the same robot in the same slot |
| `infeasible_unreachable.json` | Pickup D is walled in |
| `timeout_hard.json` | 13 tasks for 12 places; the search reaches the time limit |
| `micromouse.json` | 16 × 16 maze with three floor zones, diagonal moves, the fastest attachment per trip |
| `red_comet.json` | Maze in which the fastest route to A is 75 % longer than the shortest one (jet thrust) |

**Random maze...** generates a new maze scenario: size, seed, share of walls
removed, share of obstacle cells, weight range, numbers of pickups, robots and
slots, and optionally three floor zones. The same seed gives the same maze.

## 2. Route planner (left)

![Window with the worked example](images/simulator.png)

- Choose the **Algorithm**, **Task** and **Direction**. The map shows the route,
  and the line below shows the attachment, the one-way time and the round-trip
  time.
- **Attachment** chooses what the robot is fitted with; **Auto (fastest)** uses
  the attachment with the quickest round trip for every task. **Diagonal
  moves** allows the eight directions. Both are saved with the scenario.
- **Compare with shortest route** adds the route of minimum distance as a gray
  dashed line. When the fastest route is longer but quicker, the line below the
  map says so (*Red Comet*).
- **Show expanded cells** marks the cells that the selected algorithm expanded.
  Flood Fill expands the whole maze; Explore shows every cell it flooded.

![Red Comet maze: jet thrust, diagonal moves, shortest route dashed](images/red_comet.png)

Map colors: blue = depot, green = pickup, white to amber = floor weight from 1
to 9 or more, gray = obstacle, dark lines = walls. The number in a cell is its
weight: the minutes that the robot without attachment needs to enter it.

| Algorithm | What it does |
| --- | --- |
| BFS, DFS, UCS, Greedy, A* | The five algorithms of the brief |
| Flood Fill | Micromouse flood: values from the goal over the whole maze, then downhill from the start. Optimal. |
| Explore | Micromouse search run: walls and obstacles are unknown until the robot is next to them. The route shown is the walk it drove, detours included. |

### Editing the map

Choose a tool next to **Edit map** and click a cell. Hold the button to paint
several cells. Choose **Off** when you have finished.

- **Floor** and **Obstacle** clear or block a cell. An obstacle keeps the
  cell's weight, so it comes back when the obstacle is removed.
- **Wall** toggles the wall on the cell edge nearest to the click. A first click
  on an open edge adds walls while you drag; on a wall it removes them.
- **Weight** gives the clicked cells the weight in the box beside it, any
  positive number.
- **Depot** moves the depot.
- **Pickup** adds a pickup with the next free letter. To move an existing
  pickup, choose its letter in the list beside the tool first.
- Clicking a pickup with another tool removes it. Dragging never does.

## 3. Task scheduler (right)

After every change, press **Recompute plan**. Until then, the status says *Input
changed* and the old timetable is gray.

| Status | Meaning |
| --- | --- |
| Feasible assignment | A timetable was found. The validation list shows every rule. |
| Infeasible | It is proved that no timetable exists. The reasons are listed. |
| Timeout | The time limit was reached. A timetable may or may not exist. |

Click a task in the timetable to see its route.

- **Slots, robots, tasks:** change slot durations, tick the slots in which a
  robot is available, and add or remove slots and robots. To edit a task, select
  it, change the fields and press **Save task**. A new name creates a new task.
  Separate several values with commas, for example `R1, R2`.
- **Route comparison:** all seven algorithms on the route shown on the left,
  with moves, distance in cell lengths, turns, time, expanded states and run
  time. The last row is the shortest route.
- **Attachments:** the speed, floor exponent, turning time and setup time of
  every attachment, and the round trip of every task with each of them.
- **Compare CSP methods:** solves the current input with all four methods.

## 4. Simulation

![Simulation at minute 5.5](images/simulation.png)

Press **Play** or drag the slider. Each robot drives its round trip in its slot,
in its own color. The map shows the routes of the current slot. Robots slow down
on heavy cells, stand still while they turn (if their attachment needs time for
that) and while the flight unit takes off. The list at the right sets the
speed in simulated minutes per second.

## 5. Command line

| Command | Purpose |
| --- | --- |
| `python -m warehouse plan FILE` | Routes, timetable and validation |
| `... plan FILE --method BT --time-limit 5` | Choose the CSP method and a limit in seconds |
| `... plan FILE --trace` | Also list every movement with its minute |
| `python -m warehouse route FILE --goal A` | Compare the algorithms from the depot to pickup A |
| `... route FILE --start 2,1 --goal 4,4 --algorithm BFS` | One algorithm between two cells (row,column), with a drawing |
| `... route FILE --goal A --attachment jet --diagonal` | The same with another attachment and diagonal moves |
| `python -m warehouse race FILE --goal A` | Fastest route with every attachment, then shortest versus fastest route |
| `... plan FILE --attachment auto --no-diagonal` | Override the movement settings of the scenario |
| `python -m warehouse maze --size 16 --seed 5 --zones -o FILE` | Generate a random maze scenario (`--open`, `--obstacles`, `--weights 1-9`, `--pickups`, `--robots`, `--slots`) |
| `python -m warehouse demo` | The demonstration sequence as text |

Without `FILE`, the worked example is used. Exit codes of `plan`: 0 = feasible,
1 = infeasible, 2 = input error, 3 = timeout.

The input format is described in the [SRS](SRS.md#5-input-format).

## 6. Live demonstration script

About five minutes, following the sequence in the brief.

| Step | Action | Point out |
| --- | --- | --- |
| 1 | Open `example.json`. Switch **Algorithm** between BFS and A* for Task A. | BFS: 4 moves, 12 min. A*: 8 moves, 8 min. UCS has the same cost as A* but expands more cells (17 and 10). |
| 2 | Choose Tasks B, C and D. | Round trips: 16, 12, 8 and 16 minutes. |
| 3 | Show the timetable and the validation. Press **Play**. | A and D run in Slot 1 on different robots, B runs after A, C uses R2. |
| 4 | Change Slot 1 to 15 and recompute. | Infeasible: Task A needs 16 minutes and may only use Slot 1. Task D fails too. |
| 5 | Set Slot 1 back to 16. Untick R2 in Slot 2 and recompute. | Feasible again: C moves to Slot 3. |
| 6 | Tick R2 again. Draw an obstacle at (1, 0), directly below the depot, and recompute. | All routes now cross the slow cells. A takes 24 minutes: infeasible. |
| 7 | Open `timeout_hard.json`, set the limit to 3 and recompute. | Timeout, not infeasible: nothing is proved. |
| 8 | Open `warehouse_large.json`, then **Compare CSP methods** → **Compare**. | Basic backtracking is the fastest here. MRV costs time when there is no dead end to avoid. |
| 9 | Open `red_comet.json`, Task A, tick **Compare with shortest route**. | Jet thrust: the staircase is 14 cells with 13 turns (30.0 min); the blue route is 24.5 cells with 3 turns and 6 diagonal moves (10.7 min). |
| 10 | Switch **Attachment** to *No attachment*. | Without turning time the shortest route is also the fastest. |
| 11 | Open `micromouse.json` and the **Attachments** tab. | Different tasks use different attachments: wheels on the smooth floor, tracks on the rough one, jet across open parts. |

As a backup without the window, use `python -m warehouse demo`.

## 7. Troubleshooting

| Message | Solution |
| --- | --- |
| *Please correct the input* | The text names the field, for example a pickup that was removed from the map but is still used by a task. |
| `No module named '_tkinter'` or `'tkinter'` | Install Tkinter (Debian or Ubuntu: `sudo apt install python3-tk`) or use the command line. |
| `No module named warehouse` | Run the command in the project folder. |
| The result is always a timeout | Raise the time limit or choose BT+MRV+FC or BT+MRV+MAC. |
