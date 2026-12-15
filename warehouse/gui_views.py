"""Building blocks of the simulator window: map, timetable and input panel."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk
from typing import Any

from .csp import Status
from .grid import DEPOT, NORMAL, OBSTACLE, SLOW, Cell
from .planner import Plan

Offset = tuple[float, float]  # position of a click inside its cell, 0 to 1

NAVY, PAGE, CARD, BORDER = "#19334a", "#f0f4f8", "#ffffff", "#d5dfe8"
INK, MUTED, FAINT = "#19334a", "#5e7183", "#a9b6c2"
ROUTE, GOOD, BAD, WARN = "#1565ae", "#0f7b6c", "#b3261e", "#9a5b00"
CELL_FILL = {NORMAL: CARD, SLOW: "#f2c879", OBSTACLE: "#526070", DEPOT: "#d8e7f7"}
PICKUP_FILL = "#d8eee7"
WALL = "#19334a"
#: Floor colour by weight: from white (1) to amber (9 or more).
FLOOR_LIGHT, FLOOR_DARK = (0xFF, 0xFF, 0xFF), (0xE8, 0xA3, 0x3D)


def floor_fill(weight: float) -> str:
    share = min(max((weight - 1) / 8, 0), 1)
    rgb = (round(a + (b - a) * share) for a, b in zip(FLOOR_LIGHT, FLOOR_DARK))
    return "#{:02x}{:02x}{:02x}".format(*rgb)
STATUS_COLORS = {
    Status.FEASIBLE: GOOD,
    Status.INFEASIBLE: BAD,
    Status.TIMEOUT: WARN,
}
ROBOT_COLORS = (
    "#257de0",
    "#f47230",
    "#00b894",
    "#f2a600",
    "#ee7fac",
    "#008a17",
    "#6a4ce2",
    "#ec4647",
)
OTHER_ROBOTS = "#526070"  # beyond eight robots only the name tells them apart
FONT = "Segoe UI"
OVERLAY = "overlay"  # canvas tag of everything drawn on top of the map


def robot_color(index: int) -> str:
    return ROBOT_COLORS[index] if index < len(ROBOT_COLORS) else OTHER_ROBOTS


class MapView(tk.Canvas):
    """Draws the map, a route and the robots; reports clicks on cells."""

    def __init__(
        self, parent: tk.Misc, on_paint: Callable[[Cell, bool, Offset], None]
    ) -> None:
        super().__init__(parent, background=CARD, highlightthickness=0)
        self._on_paint = on_paint
        self._rows: list[str] = []
        self._origin = (0.0, 0.0)
        self._size = 1.0
        self.redraw: Callable[[], None] = lambda: None
        self.bind("<Configure>", lambda _: self.redraw())
        self.bind("<Button-1>", lambda e: self._paint(e, dragging=False))
        self.bind("<B1-Motion>", lambda e: self._paint(e, dragging=True))

    def _paint(self, event: tk.Event, dragging: bool) -> None:
        x = (event.x - self._origin[0]) / self._size
        y = (event.y - self._origin[1]) / self._size
        row, column = int(y // 1), int(x // 1)
        if 0 <= row < len(self._rows) and 0 <= column < len(self._rows[0]):
            self._on_paint((row, column), dragging, (y - row, x - column))

    def center(self, row: float, column: float) -> tuple[float, float]:
        x0, y0 = self._origin
        return x0 + (column + 0.5) * self._size, y0 + (row + 0.5) * self._size

    def draw_map(
        self,
        rows: list[str],
        weights: list[list[float | None]],
        walls: list[tuple[Cell, Cell]] = (),
    ) -> None:
        """``weights[r][c]`` is the weight shown in a cell (None: obstacle)."""
        self.delete("all")
        self._rows = rows
        width, height = self.winfo_width(), self.winfo_height()
        n_rows, n_columns = len(rows), len(rows[0])
        size = self._size = max(min(width / n_columns, height / n_rows), 1)
        x0 = (width - size * n_columns) / 2
        y0 = (height - size * n_rows) / 2
        self._origin = (x0, y0)
        gap = 2 if size > 24 else 0.5
        for r, row in enumerate(rows):
            for c, symbol in enumerate(row):
                x, y = x0 + c * size, y0 + r * size
                weight = weights[r][c]
                if symbol in CELL_FILL and symbol != NORMAL and symbol != SLOW:
                    fill = CELL_FILL[symbol]
                elif symbol.isalpha():
                    fill = PICKUP_FILL
                else:
                    fill = floor_fill(weight)
                self.create_rectangle(
                    x + gap,
                    y + gap,
                    x + size - gap,
                    y + size - gap,
                    fill=fill,
                    outline=BORDER,
                )
                if symbol == OBSTACLE or size < 16:
                    continue
                if symbol.isalpha():
                    text, color = symbol, INK
                    font = (FONT, -int(size * 0.26), "bold")
                else:
                    text, color = f"{weight:g}", MUTED
                    font = (FONT, -int(size * 0.2))
                self.create_text(
                    x + size * 0.12 + gap,
                    y + size * 0.08 + gap,
                    anchor="nw",
                    text=text,
                    fill=color,
                    font=font,
                )
        line = max(size * 0.07, 2)
        for (r1, c1), (r2, c2) in walls:
            if r1 == r2:  # side by side: a vertical wall
                x = x0 + max(c1, c2) * size
                points = (x, y0 + r1 * size, x, y0 + (r1 + 1) * size)
            else:
                y = y0 + max(r1, r2) * size
                points = (x0 + c1 * size, y, x0 + (c1 + 1) * size, y)
            self.create_line(
                *points, fill=WALL, width=line, capstyle="projecting"
            )
        if walls:
            self.create_rectangle(
                x0, y0, x0 + n_columns * size, y0 + n_rows * size,
                outline=WALL, width=line,
            )  # fmt: skip

    def draw_expanded(self, cells: tuple[Cell, ...]) -> None:
        radius = max(self._size * 0.06, 1.5)
        for r, c in cells:
            x, y = self.center(r + 0.32, c + 0.32)
            self.create_oval(
                x - radius, y - radius, x + radius, y + radius, fill=MUTED, outline="",
                tags=OVERLAY,
            )

    def draw_route(
        self,
        path: tuple[Cell, ...],
        color: str,
        shift: float = 0,
        dashed: bool = False,
    ) -> None:
        """``shift`` moves the line sideways so that shared aisles stay readable."""
        if len(path) < 2:
            return
        points = [self.center(r + shift, c + shift) for r, c in path]
        width = max(self._size * (0.04 if dashed else 0.06), 2)
        self.create_line(
            *points,
            fill=color,
            width=width,
            joinstyle="round",
            arrow="last",
            tags=OVERLAY,
            dash=(6, 4) if dashed else (),
            arrowshape=(width * 3, width * 3.5, width * 1.6),
        )

    def draw_robot(
        self, position: tuple[float, float], color: str, name: str, shift: float
    ) -> None:
        x, y = self.center(position[0] + shift, position[1] + shift)
        radius = max(self._size * 0.2, 5)
        self.create_oval(
            x - radius,
            y - radius,
            x + radius,
            y + radius,
            fill=CARD,
            outline=color,
            width=max(radius * 0.25, 2),
            tags=OVERLAY,
        )
        if radius >= 8:
            self.create_text(
                x,
                y,
                text=name,
                fill=INK,
                font=(FONT, -int(radius * 0.85), "bold"),
                tags=OVERLAY,
            )


class TimetableView(tk.Canvas):
    def __init__(self, parent: tk.Misc, on_select: Callable[[str], None]) -> None:
        super().__init__(parent, background=CARD, highlightthickness=0, height=100)
        self._on_select = on_select
        self.redraw: Callable[[], None] = lambda: None
        self.bind("<Configure>", lambda _: self.redraw())

    def draw(self, plan: Plan | None, stale: bool, active_slot: int | None) -> None:
        self.delete("all")
        if plan is None:
            return
        scenario = plan.scenario
        assignment = plan.schedule.assignment or {}
        task_at = {pair: task for task, pair in assignment.items()}
        # The robot column is narrower than the slot columns.
        unit = self.winfo_width() / (len(scenario.slots) + 0.6)
        left = unit * 0.6
        height = min(self.winfo_height() / (len(scenario.robots) + 1), unit * 0.62)
        size = -max(int(min(height * 0.24, unit * 0.13)), 8)
        plain, bold = (FONT, size), (FONT, size, "bold")

        for slot in scenario.slot_numbers:
            x = left + (slot - 0.5) * unit
            self.create_text(
                x,
                height * 0.32,
                text=f"Slot {slot}",
                fill=ROUTE if slot == active_slot else INK,
                font=bold,
            )
            self.create_text(
                x,
                height * 0.7,
                text=f"{scenario.duration(slot):g} min",
                fill=MUTED,
                font=plain,
            )
        for i, robot in enumerate(scenario.robots):
            y = (i + 1) * height
            middle = y + height / 2
            self.create_oval(
                4, middle - 5, 14, middle + 5, fill=robot_color(i), outline=""
            )
            self.create_text(
                20, middle, text=robot.id, anchor="w", fill=INK, font=bold
            )
            for slot in scenario.slot_numbers:
                x = left + (slot - 1) * unit
                task = task_at.get((robot.id, slot))
                active = task is not None and slot == active_slot
                tag = f"cell-{i}-{slot}"
                self.create_rectangle(
                    x + 3,
                    y + 3,
                    x + unit - 3,
                    y + height - 3,
                    tags=tag,
                    fill=PICKUP_FILL if task is not None and not stale else PAGE,
                    outline=ROUTE if active else BORDER,
                    width=2 if active else 1,
                )
                if task is None:
                    text = "Idle" if assignment else "-"
                    if slot not in robot.available_slots:
                        text = "Unavailable"
                    self.create_text(
                        x + unit / 2, middle, text=text, fill=MUTED, font=plain
                    )
                    continue
                self.create_text(
                    x + unit / 2,
                    y + height * 0.36,
                    tags=tag,
                    text=f"Task {task}",
                    fill=MUTED if stale else GOOD,
                    font=bold,
                )
                trip = plan.trips[task]
                kit = "" if trip.attachment.id == "basic" else f", {trip.attachment.id}"
                self.create_text(
                    x + unit / 2,
                    y + height * 0.68,
                    tags=tag,
                    text=f"{trip.cost:.4g} min{kit}",
                    fill=MUTED,
                    font=plain,
                )
                if not stale:
                    self.tag_bind(
                        tag, "<Button-1>", lambda _, t=task: self._on_select(t)
                    )


class InputsPanel(ttk.Frame):
    """Slots, robot availability and tasks. Writes into the scenario document."""

    TASK_FIELDS = (
        # key, label, hint, kind
        ("id", "Task", "", "text"),
        ("pickup", "Pickup", "", "text"),
        ("eligible_robots", "Robots", "blank = any", "names"),
        ("allowed_slots", "Slots", "blank = any", "numbers"),
        ("earliest_slot", "Earliest", "", "number"),
        ("latest_slot", "Latest", "", "number"),
        ("after", "After", "", "names"),
    )

    def __init__(self, parent: tk.Misc, on_change: Callable[[], None]) -> None:
        super().__init__(parent, padding=10, style="Card.TFrame")
        self._on_change = on_change
        self.doc: dict[str, Any] = {}
        self.slot_texts: list[tk.StringVar] = []
        self.availability: dict[tuple[str, int], tk.BooleanVar] = {}
        self.fields: dict[str, tk.StringVar] = {}

        ttk.Label(self, text="Slots and robot availability", style="Head.TLabel").pack(
            anchor="w"
        )
        self._matrix = ttk.Frame(self, style="Card.TFrame")
        self._matrix.pack(anchor="w", pady=6)
        buttons = ttk.Frame(self, style="Card.TFrame")
        buttons.pack(anchor="w", pady=(0, 14))
        for text, command in (
            ("Add slot", self.add_slot),
            ("Remove last slot", self.remove_slot),
            ("Add robot", self.add_robot),
            ("Remove last robot", self.remove_robot),
        ):
            ttk.Button(buttons, text=text, command=command).pack(
                side="left", padx=(0, 6)
            )

        ttk.Label(self, text="Tasks", style="Head.TLabel").pack(anchor="w")
        form = ttk.Frame(self, style="Card.TFrame")
        form.pack(side="bottom", fill="x", pady=(8, 0))
        self._build_form(form)
        self._tree = ttk.Treeview(
            self, columns=[f[0] for f in self.TASK_FIELDS], show="headings", height=4
        )
        for key, label, *_ in self.TASK_FIELDS:
            self._tree.heading(key, text=label, anchor="w")
            self._tree.column(key, width=60, anchor="w")
        self._tree.pack(fill="both", expand=True, pady=(6, 0))
        self._tree.bind("<<TreeviewSelect>>", lambda _: self._fill_form())

    def _build_form(self, form: ttk.Frame) -> None:
        for i, (key, label, hint, _) in enumerate(self.TASK_FIELDS):
            row, column = divmod(i, 4)
            form.columnconfigure(column, weight=1, uniform="form")
            text = f"{label} ({hint})" if hint else label
            ttk.Label(form, text=text, style="Muted.TLabel").grid(
                row=row * 2, column=column, sticky="w"
            )
            self.fields[key] = tk.StringVar(self)
            ttk.Entry(form, textvariable=self.fields[key], width=8).grid(
                row=row * 2 + 1, column=column, sticky="ew", padx=(0, 8), pady=(0, 4)
            )
        actions = ttk.Frame(form, style="Card.TFrame")
        actions.grid(row=4, column=0, columnspan=4, sticky="w", pady=(4, 0))
        ttk.Button(actions, text="Save task", command=self.save_task).pack(side="left")
        ttk.Button(actions, text="Delete task", command=self.delete_task).pack(
            side="left", padx=6
        )

    def show(self, doc: dict[str, Any]) -> None:
        self.doc = doc
        for field in self.fields.values():
            field.set("")
        self._show_matrix()
        self._show_tasks()

    # -- slots and robots ----------------------------------------------------
    def _show_matrix(self) -> None:
        for child in self._matrix.winfo_children():
            child.destroy()
        self.slot_texts.clear()
        self.availability.clear()
        ttk.Label(self._matrix, text="Duration (min)", style="Muted.TLabel").grid(
            row=1, column=0, sticky="w", padx=(0, 8)
        )
        for s, duration in enumerate(self.doc["slots"], 1):
            ttk.Label(self._matrix, text=f"Slot {s}", style="Card.TLabel").grid(
                row=0, column=s
            )
            text = tk.StringVar(self, value=str(duration))
            text.trace_add("write", lambda *_, s=s, v=text: self._set_slot(s, v.get()))
            ttk.Entry(self._matrix, textvariable=text, width=6, justify="center").grid(
                row=1, column=s, padx=4, pady=2
            )
            self.slot_texts.append(text)
        for r, robot in enumerate(self.doc["robots"], 2):
            ttk.Label(self._matrix, text=robot["id"], style="Card.TLabel").grid(
                row=r, column=0, sticky="w"
            )
            for s in self._slot_numbers():
                ticked = tk.BooleanVar(self, value=s in self._available(robot))
                ttk.Checkbutton(
                    self._matrix,
                    variable=ticked,
                    style="Card.TCheckbutton",
                    command=lambda robot=robot: self._set_available(robot),
                ).grid(row=r, column=s)
                self.availability[robot["id"], s] = ticked

    def _slot_numbers(self) -> range:
        return range(1, len(self.doc["slots"]) + 1)

    def _available(self, robot: dict[str, Any]) -> list[int]:
        slots = robot.get("available_slots")
        return list(self._slot_numbers()) if slots is None else slots

    def _set_slot(self, slot: int, text: str) -> None:
        try:
            number = float(text)
            value: Any = int(number) if number.is_integer() else number
        except (ValueError, OverflowError):
            value = text  # kept as typed; reported when the plan is computed
        self.doc["slots"][slot - 1] = value
        self._on_change()

    def _set_available(self, robot: dict[str, Any]) -> None:
        robot["available_slots"] = [
            s for s in self._slot_numbers() if self.availability[robot["id"], s].get()
        ]
        self._on_change()

    def add_slot(self) -> None:
        """The new slot copies the last duration; every robot is available."""
        self.doc["slots"].append(self.doc["slots"][-1])
        for robot in self.doc["robots"]:
            if robot.get("available_slots") is not None:
                robot["available_slots"].append(len(self.doc["slots"]))
        self._changed(self._show_matrix)

    def remove_slot(self) -> None:
        last = len(self.doc["slots"])
        if last == 1:
            return
        self.doc["slots"].pop()
        for robot in self.doc["robots"]:
            if robot.get("available_slots") is not None:
                robot["available_slots"] = [
                    s for s in robot["available_slots"] if s != last
                ]
        self._changed(self._show_matrix)

    def add_robot(self) -> None:
        used = {robot["id"] for robot in self.doc["robots"]}
        number = next(n for n in range(1, len(used) + 2) if f"R{n}" not in used)
        self.doc["robots"].append({"id": f"R{number}"})
        self._changed(self._show_matrix)

    def remove_robot(self) -> None:
        if len(self.doc["robots"]) > 1:
            self.doc["robots"].pop()
            self._changed(self._show_matrix)

    def _changed(self, refresh: Callable[[], None]) -> None:
        refresh()
        self._on_change()

    # -- tasks ---------------------------------------------------------------
    def _show_tasks(self) -> None:
        self._tree.delete(*self._tree.get_children())
        for i, task in enumerate(self.doc["tasks"]):
            values = [self._text(task.get(key)) for key, *_ in self.TASK_FIELDS]
            self._tree.insert("", "end", iid=str(i), values=values)

    @staticmethod
    def _text(value: Any) -> str:
        if value is None:
            return ""
        return ", ".join(map(str, value)) if isinstance(value, list) else str(value)

    def _fill_form(self) -> None:
        for row in self._tree.selection()[:1]:
            task = self.doc["tasks"][int(row)]
            for key, *_ in self.TASK_FIELDS:
                self.fields[key].set(self._text(task.get(key)))

    def save_task(self) -> None:
        """Add the task in the form, or replace the one with the same id."""
        task: dict[str, Any] = {}
        for key, label, _, kind in self.TASK_FIELDS:
            text = self.fields[key].get().strip()
            if not text:
                continue
            parts = [part.strip() for part in text.split(",") if part.strip()]
            try:
                task[key] = {
                    "text": lambda: text,
                    "names": lambda: parts,
                    "number": lambda: int(text),
                    "numbers": lambda: [int(part) for part in parts],
                }[kind]()
            except ValueError:
                messagebox.showerror("Task", f"{label}: please enter slot numbers.")
                return
        if "id" not in task or "pickup" not in task:
            messagebox.showerror("Task", "A task needs a name and a pickup location.")
            return
        tasks = self.doc["tasks"]
        position = next(
            (i for i, t in enumerate(tasks) if t["id"] == task["id"]), len(tasks)
        )
        tasks[position : position + 1] = [task]
        self._changed(self._show_tasks)

    def delete_task(self) -> None:
        name = self.fields["id"].get().strip()
        remaining = [t for t in self.doc["tasks"] if t["id"] != name]
        if len(remaining) < len(self.doc["tasks"]):
            self.doc["tasks"][:] = remaining
            self._changed(self._show_tasks)
