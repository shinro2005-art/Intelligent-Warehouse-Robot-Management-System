"""
The window edits the scenario as a plain JSON document. "Recompute plan" turns
that document into a ``Scenario``, which validates it, and plans from scratch;
no result is ever patched by hand.
"""

from __future__ import annotations

import contextlib
import copy
import queue
import sys
import threading
import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from string import ascii_uppercase
from tkinter import filedialog, messagebox, ttk
from typing import Any

from .csp import METHODS, CSPResult, Status, solve
from .grid import (
    DEPOT,
    NORMAL,
    OBSTACLE,
    SLOW,
    STATION_COST,
    Cell,
    GridMap,
    MapError,
    wall,
)
from .gui_views import (
    BORDER,
    CARD,
    CELL_FILL,
    FAINT,
    FONT,
    INK,
    MUTED,
    NAVY,
    OVERLAY,
    PAGE,
    ROUTE,
    STATUS_COLORS,
    WARN,
    InputsPanel,
    MapView,
    Offset,
    TimetableView,
    robot_color,
)
from .maze import random_maze
from .motion import ATTACHMENTS, AUTO, Movement
from .planner import Plan, make_plan
from .racing import Race, compare_attachments, race
from .scenario import (
    DEFAULT_SCENARIO,
    SCENARIO_DIR,
    Scenario,
    ScenarioError,
    expand_document,
    load_document,
    save_document,
)
from .scheduler import build_csp
from .search import ALGORITHMS, SearchResult, find_route
from .simulation import Simulation

NEW_PICKUP = "new"
FRAME_MS = 40


def run(path: str | Path = DEFAULT_SCENARIO) -> None:
    if sys.platform == "win32":  # sharp text on high-resolution screens
        with contextlib.suppress(AttributeError, OSError):
            import ctypes

            ctypes.windll.shcore.SetProcessDpiAwareness(1)
    App(path).mainloop()


class App(tk.Tk):
    def __init__(self, path: str | Path = DEFAULT_SCENARIO) -> None:
        super().__init__()
        self.title("Warehouse robot simulator")
        self.report_callback_exception = self._report_bug
        self.scale = max(self.winfo_fpixels("1i") / 96, 1)

        self.doc: dict[str, Any] = {}
        self.plan: Plan | None = None
        self.stale = False  # the input changed after the plan was computed
        self.simulation: Simulation | None = None
        self.route: SearchResult | None = None
        self.race: Race | None = None  # shortest versus fastest route
        self._wall_mode = True  # a drag adds walls (True) or removes them
        self.minute = 0.0
        self.playing = False
        self.show_simulation = False
        self.busy = False
        self._shown_slot: int | None = None  # highlighted in the timetable
        self._revision = 0
        self._results: queue.Queue[Callable[[], None]] = queue.Queue()

        self._styles()
        self._build()
        width = min(int(1360 * self.scale), self.winfo_screenwidth() - 40)
        height = min(int(820 * self.scale), self.winfo_screenheight() - 100)
        self.geometry(f"{width}x{height}+10+10")
        self.load(path)

    def _report_bug(self, kind: type, error: BaseException, trace: Any) -> None:
        sys.excepthook(kind, error, trace)
        messagebox.showerror("Unexpected error", f"{kind.__name__}: {error}")

    # -- layout --------------------------------------------------------------
    def _styles(self) -> None:
        self.configure(background=PAGE)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", font=(FONT, 10), background=PAGE, foreground=INK)
        style.configure("Card.TFrame", background=CARD)
        style.configure("Card.TLabel", background=CARD)
        style.configure("Card.TCheckbutton", background=CARD)
        style.map("Card.TCheckbutton", background=[("active", CARD)])
        style.configure("Muted.TLabel", background=CARD, foreground=MUTED)
        style.configure("Head.TLabel", background=CARD, font=(FONT, 11, "bold"))
        style.configure("Title.TLabel", background=CARD, font=(FONT, 14, "bold"))
        style.configure(
            "Route.TLabel", background=CARD, foreground=ROUTE, font=(FONT, 12, "bold")
        )
        style.configure(
            "Go.TButton", background=ROUTE, foreground=CARD, font=(FONT, 10, "bold")
        )
        style.map("Go.TButton", background=[("disabled", FAINT), ("active", NAVY)])
        style.configure(
            "Treeview",
            rowheight=int(22 * self.scale),
            fieldbackground=CARD,
            background=CARD,
        )
        style.configure("Treeview.Heading", font=(FONT, 9, "bold"))
        style.configure("TNotebook", background=CARD, borderwidth=0)

    def _build(self) -> None:
        tk.Label(
            self,
            text="WAREHOUSE  /  AI SEARCH SIMULATOR",
            background=NAVY,
            foreground=CARD,
            font=(FONT, 15, "bold"),
            anchor="w",
            padx=16,
            pady=10,
        ).pack(fill="x")
        self._build_toolbar()

        body = ttk.Frame(self, padding=(12, 0, 12, 12))
        body.pack(fill="both", expand=True)
        body.columnconfigure((0, 1), weight=1, uniform="half")
        body.rowconfigure(0, weight=1)
        self._build_routes(self._card(body, 0))
        self._build_schedule(self._card(body, 1))

    @staticmethod
    def _card(parent: tk.Misc, column: int) -> ttk.Frame:
        border = tk.Frame(parent, background=BORDER, padx=1, pady=1)
        border.grid(
            row=0, column=column, sticky="nsew", padx=(0, 6) if column == 0 else (6, 0)
        )
        card = ttk.Frame(border, padding=12, style="Card.TFrame")
        card.pack(fill="both", expand=True)
        return card

    def _build_toolbar(self) -> None:
        bar = ttk.Frame(self, padding=(12, 10))
        bar.pack(fill="x")
        ttk.Label(bar, text="Scenario").pack(side="left")
        self.scenario_box = ttk.Combobox(bar, state="readonly", width=26)
        self.scenario_box["values"] = sorted(
            p.name for p in SCENARIO_DIR.glob("*.json")
        )
        self.scenario_box.bind(
            "<<ComboboxSelected>>",
            lambda _: self.load(SCENARIO_DIR / self.scenario_box.get()),
        )
        self.scenario_box.pack(side="left", padx=6)
        ttk.Button(bar, text="Open...", command=self._open).pack(side="left")
        ttk.Button(bar, text="Save as...", command=self._save).pack(side="left", padx=6)
        ttk.Button(bar, text="Random maze...", command=self._maze_dialog).pack(
            side="left"
        )

        self.recompute_button = ttk.Button(
            bar, text="Recompute plan", style="Go.TButton", command=self.recompute
        )
        self.recompute_button.pack(side="right")
        self.limit = tk.StringVar(self, value="10")
        ttk.Entry(bar, textvariable=self.limit, width=5, justify="center").pack(
            side="right", padx=(4, 12)
        )
        ttk.Label(bar, text="Time limit (s)").pack(side="right")
        self.method = tk.StringVar(self, value="BT+MRV+FC")
        ttk.Combobox(
            bar,
            textvariable=self.method,
            values=list(METHODS),
            state="readonly",
            width=14,
        ).pack(side="right", padx=(4, 12))
        ttk.Label(bar, text="CSP method").pack(side="right")

    def _build_routes(self, card: ttk.Frame) -> None:
        ttk.Label(card, text="Route planner", style="Title.TLabel").pack(anchor="w")
        row = ttk.Frame(card, style="Card.TFrame")
        row.pack(fill="x", pady=(4, 6))
        self.algorithm = tk.StringVar(self, value="A*")
        self.task = tk.StringVar(self)
        self.direction = tk.StringVar(self, value="Outward")
        self.show_expanded = tk.BooleanVar(self, value=False)
        self.show_shortest = tk.BooleanVar(self, value=False)
        self.diagonal = tk.BooleanVar(self, value=False)
        self.attachment = tk.StringVar(self, value="basic")
        boxes = []
        for text, variable, values, width in (
            ("Algorithm", self.algorithm, list(ALGORITHMS), 10),
            ("Task", self.task, (), 6),
            ("Direction", self.direction, ("Outward", "Return"), 9),
        ):
            ttk.Label(row, text=text, style="Card.TLabel").pack(side="left")
            box = ttk.Combobox(
                row, textvariable=variable, values=values, state="readonly", width=width
            )
            box.bind("<<ComboboxSelected>>", lambda _: self.view_route())
            box.pack(side="left", padx=(4, 12))
            boxes.append(box)
        self.task_box = boxes[1]
        ttk.Checkbutton(
            row,
            text="Show expanded cells",
            variable=self.show_expanded,
            style="Card.TCheckbutton",
            command=self.view_route,
        ).pack(side="left")

        row = ttk.Frame(card, style="Card.TFrame")
        row.pack(fill="x", pady=(0, 6))
        ttk.Label(row, text="Attachment", style="Card.TLabel").pack(side="left")
        names = {AUTO: "Auto (fastest)"} | {k.id: k.name for k in ATTACHMENTS.values()}
        self._kit_names = names
        self.kit_box = ttk.Combobox(
            row, values=list(names.values()), state="readonly", width=15
        )
        self.kit_box.bind("<<ComboboxSelected>>", lambda _: self._set_movement())
        self.kit_box.pack(side="left", padx=(4, 12))
        ttk.Checkbutton(
            row,
            text="Diagonal moves",
            variable=self.diagonal,
            style="Card.TCheckbutton",
            command=self._set_movement,
        ).pack(side="left", padx=(0, 12))
        ttk.Checkbutton(
            row,
            text="Compare with shortest route",
            variable=self.show_shortest,
            style="Card.TCheckbutton",
            command=self.draw_overlay,
        ).pack(side="left")

        # Packed from the bottom so that the map gets the remaining space.
        self._build_playback(card)
        self.route_text = ttk.Label(
            card, style="Route.TLabel", wraplength=int(640 * self.scale)
        )
        self.route_text.pack(side="bottom", anchor="w", pady=(6, 4))
        self._build_tools(card)
        self.map_view = MapView(card, self.paint)
        self.map_view.redraw = self.draw_map
        self.map_view.pack(fill="both", expand=True)

    def _build_tools(self, card: ttk.Frame) -> None:
        row = ttk.Frame(card, style="Card.TFrame")
        row.pack(side="bottom", fill="x", pady=(6, 0))
        ttk.Label(row, text="Edit map", style="Card.TLabel").pack(side="left")
        self.tool = tk.StringVar(self, value="off")
        self.weight = tk.StringVar(self, value="5")
        for text, value in (
            ("Off", "off"),
            ("Floor", NORMAL),
            ("Obstacle", OBSTACLE),
            ("Wall", "wall"),
            ("Weight", "weight"),
        ):
            ttk.Radiobutton(
                row, text=text, value=value, variable=self.tool, style="Toolbutton"
            ).pack(side="left", padx=2)
        ttk.Spinbox(
            row, textvariable=self.weight, from_=1, to=99, increment=1, width=3
        ).pack(side="left", padx=(0, 6))
        for text, value in (("Depot", DEPOT), ("Pickup", "pickup")):
            ttk.Radiobutton(
                row, text=text, value=value, variable=self.tool, style="Toolbutton"
            ).pack(side="left", padx=2)
        self.pickup_label = tk.StringVar(self, value=NEW_PICKUP)
        self.pickup_box = ttk.Combobox(
            row, textvariable=self.pickup_label, state="readonly", width=5
        )
        self.pickup_box.pack(side="left", padx=4)

    def _build_playback(self, card: ttk.Frame) -> None:
        row = ttk.Frame(card, style="Card.TFrame")
        row.pack(side="bottom", fill="x", pady=(0, 8))
        self.play_button = ttk.Button(
            row, text="Play", width=7, command=self.toggle_play
        )
        self.play_button.pack(side="left")
        ttk.Label(row, text="min/s", style="Muted.TLabel").pack(side="right")
        self.speed = tk.StringVar(self, value="2")
        ttk.Combobox(
            row,
            textvariable=self.speed,
            values=("1", "2", "5", "10"),
            state="readonly",
            width=3,
        ).pack(side="right", padx=4)
        self.clock = ttk.Label(row, style="Muted.TLabel", width=19)
        self.clock.pack(side="right")
        self.slider = ttk.Scale(row, from_=0, to=1, command=self._seek)
        self.slider.pack(side="left", fill="x", expand=True, padx=8)

    def _build_schedule(self, card: ttk.Frame) -> None:
        ttk.Label(card, text="Task scheduler", style="Title.TLabel").pack(anchor="w")
        self.status = ttk.Label(card, style="Card.TLabel", font=(FONT, 11, "bold"))
        self.status.pack(anchor="w", pady=(4, 8))
        self.tabs = ttk.Notebook(card)
        self.tabs.pack(fill="both", expand=True)

        page = ttk.Frame(self.tabs, padding=10, style="Card.TFrame")
        self.tabs.add(page, text="Timetable")
        page.columnconfigure(0, weight=1)
        page.rowconfigure((0, 1), weight=1, uniform="rows")
        self.timetable = TimetableView(page, self.select_task)
        self.timetable.redraw = self.draw_timetable
        self.timetable.grid(row=0, column=0, sticky="nsew")
        self.details = tk.Text(
            page,
            wrap="word",
            relief="flat",
            background=CARD,
            foreground=INK,
            font=(FONT, 10),
            state="disabled",
            width=10,
            height=4,
            spacing1=3,
        )
        self.details.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        scroll = ttk.Scrollbar(page, command=self.details.yview)
        scroll.grid(row=1, column=1, sticky="ns", pady=(10, 0))
        self.details.configure(yscrollcommand=scroll.set)
        self.details.tag_configure("head", font=(FONT, 11, "bold"))
        for tag, status in (("ok", Status.FEASIBLE), ("bad", Status.INFEASIBLE)):
            self.details.tag_configure(
                tag, foreground=STATUS_COLORS[status], font=(FONT, 10, "bold")
            )

        page = ttk.Frame(self.tabs, padding=10, style="Card.TFrame")
        self.tabs.add(page, text="Route comparison")
        ttk.Label(
            page,
            style="Muted.TLabel",
            wraplength=int(560 * self.scale),
            text="Every algorithm on the route shown on the left, with the same "
            "attachment and moves. The last row is the route of minimum "
            "distance; when it is slower than the fastest route, the fastest "
            "route is longer but quicker (the Red Comet effect).",
        ).pack(anchor="w")
        columns = ("Algorithm", "Moves", "Distance", "Turns", "Time (min)",
                   "Expanded", "Run (ms)")  # fmt: skip
        self.route_table = self._table(page, columns, len(ALGORITHMS) + 1)
        self.route_table.column("Algorithm", width=int(130 * self.scale))
        self.route_table.pack(fill="x", pady=(8, 0))

        self.inputs = InputsPanel(self.tabs, self.input_changed)
        self.tabs.add(self.inputs, text="Slots, robots, tasks")
        self._build_attachments()

        page = ttk.Frame(self.tabs, padding=10, style="Card.TFrame")
        self.tabs.add(page, text="Compare CSP methods")
        ttk.Label(
            page,
            style="Muted.TLabel",
            wraplength=int(560 * self.scale),
            text="Solves the current input with every method, one after the other, "
            "each with the time limit above.",
        ).pack(anchor="w")
        self.compare_button = ttk.Button(page, text="Compare", command=self.compare)
        self.compare_button.pack(anchor="w", pady=8)
        columns = ("Method", "Status", "Calls", "Backtracks", "Checks", "Time (ms)")
        self.method_table = self._table(page, columns, len(METHODS))
        self.method_table.pack(fill="x")

    def _build_attachments(self) -> None:
        page = ttk.Frame(self.tabs, padding=10, style="Card.TFrame")
        self.tabs.add(page, text="Attachments")
        ttk.Label(
            page,
            style="Muted.TLabel",
            wraplength=int(560 * self.scale),
            text="Time of one move = turn time + length x weight ^ floor / speed. "
            "Length 1 straight, 1.41 diagonal; setup once per route.",
        ).pack(anchor="w")
        columns = ("Attachment", "Speed", "Floor", "Turn/45", "Setup")
        catalogue = self._table(page, columns, len(ATTACHMENTS))
        for kit in ATTACHMENTS.values():
            values = (kit.name, f"{kit.speed:g}", f"{kit.floor:g}",
                      f"{kit.turn:g}", f"{kit.setup:g}")  # fmt: skip
            catalogue.insert("", "end", values=values)
        catalogue.pack(fill="x", pady=(6, 10))
        ttk.Label(
            page, text="Round trip (min) of each task", style="Head.TLabel"
        ).pack(anchor="w")
        columns = ("Task", *ATTACHMENTS, "Used")
        self.kit_table = self._table(page, columns, 6)
        self.kit_table.pack(fill="both", expand=True, pady=(6, 0))

    def _table(
        self, parent: tk.Misc, columns: tuple[str, ...], rows: int
    ) -> ttk.Treeview:
        table = ttk.Treeview(
            parent, columns=columns, show="headings", height=rows, selectmode="none"
        )
        for i, column in enumerate(columns):
            anchor = "e" if i else "w"
            table.heading(column, text=column, anchor=anchor)
            table.column(column, width=int(90 * self.scale), anchor=anchor)
        table.tag_configure("selected", background=CELL_FILL[DEPOT])
        return table

    # -- scenario files ------------------------------------------------------
    def load(self, path: str | Path) -> None:
        try:
            doc = load_document(path)
            Scenario.from_dict(doc)
        except (OSError, ScenarioError, UnicodeDecodeError) as error:
            messagebox.showerror("Cannot open the scenario", str(error))
            if self.doc:
                return
            path = DEFAULT_SCENARIO
            doc = load_document(path)
        self.show_document(doc, Path(path).name)

    def show_document(self, doc: dict[str, Any], name: str) -> None:
        """Edit ``doc`` from now on; walls are kept as a list while editing."""
        doc = expand_document(doc)
        self.doc = doc
        self.scenario_box.set(name)
        movement = doc.get("movement", {})
        self.diagonal.set(movement.get("diagonal", False))
        self.kit_box.set(self._kit_names.get(movement.get("attachment", "basic"), ""))
        self.task.set("")
        self.plan = None
        self.inputs.show(doc)
        self.input_changed()
        self.recompute()

    def _open(self) -> None:
        path = filedialog.askopenfilename(
            initialdir=SCENARIO_DIR, filetypes=[("Scenario", "*.json")]
        )
        if path:
            self.load(path)

    def _save(self) -> None:
        path = filedialog.asksaveasfilename(
            initialdir=SCENARIO_DIR,
            filetypes=[("Scenario", "*.json")],
            defaultextension=".json",
        )
        if path:
            try:
                save_document(self.doc, path)
            except OSError as error:
                messagebox.showerror("Cannot save the scenario", str(error))

    # -- editing -------------------------------------------------------------
    def input_changed(self) -> None:
        """Mark the plan as outdated and refresh what depends on the input."""
        self._revision += 1
        self.stale = self.plan is not None
        self.simulation = None
        self.method_table.delete(*self.method_table.get_children())
        task_ids = [t["id"] for t in self.doc["tasks"]]
        self.task_box["values"] = task_ids
        if self.task.get() not in task_ids:
            self.task.set(task_ids[0] if task_ids else "")
        if self.stale:
            self.status.configure(
                text="Input changed - press Recompute plan", foreground=WARN
            )
        self.view_route()
        self._set_clock()

    def _maze_dialog(self) -> None:
        MazeDialog(self, self.new_maze)

    def new_maze(self, **options: Any) -> None:
        """Generate a random maze and show it as a new, unsaved scenario."""
        try:
            doc = random_maze(**options)
        except ValueError as error:
            messagebox.showerror("Random maze", str(error))
            return
        self.show_document(doc, "(random maze)")

    def _set_movement(self) -> None:
        names = {name: key for key, name in self._kit_names.items()}
        self.doc["movement"] = {
            "diagonal": self.diagonal.get(),
            "attachment": names.get(self.kit_box.get(), "basic"),
        }
        self.input_changed()

    def paint(
        self, cell: Cell, dragging: bool, offset: Offset = (0.5, 0.5)
    ) -> None:
        tool = self.tool.get()
        if tool == "wall":
            self._paint_wall(cell, dragging, offset)
            return
        if tool == "weight":
            self._paint_weight(cell)
            return
        rows: list[str] = self.doc["map"]
        r, c = cell
        old = rows[r][c]
        # The depot can only be moved, and dragging never erases a label.
        if tool == "off" or old == DEPOT or (dragging and old.isalpha()):
            return
        symbol = tool
        if tool == "pickup":
            symbol = self.pickup_label.get()
            if symbol == NEW_PICKUP:
                if dragging:
                    return
                used = set("".join(rows)) | {DEPOT}
                free = [x for x in ascii_uppercase if x not in used]
                if not free:
                    messagebox.showinfo("Pickup", "All pickup letters are in use.")
                    return
                symbol = free[0]
        if symbol == old:
            return
        if symbol.isalpha():  # a label exists once: remove it from its old place
            rows[:] = [row.replace(symbol, NORMAL) for row in rows]
        rows[r] = rows[r][:c] + symbol + rows[r][c + 1 :]
        self.input_changed()

    def _paint_wall(self, cell: Cell, dragging: bool, offset: Offset) -> None:
        """Toggle the wall on the cell edge nearest to the click."""
        y, x = offset
        side = min(((y, (-1, 0)), (1 - y, (1, 0)), (x, (0, -1)), (1 - x, (0, 1))))
        other = (cell[0] + side[1][0], cell[1] + side[1][1])
        rows = self.doc["map"]
        if not (0 <= other[0] < len(rows) and 0 <= other[1] < len(rows[0])):
            return
        if dragging and min(y, 1 - y, x, 1 - x) > 0.25:
            return  # dragging through the middle of a cell changes nothing
        a, b = sorted((cell, other))
        item = [*a, *b]
        walls = self.doc.get("walls", [])
        if not dragging:
            self._wall_mode = item not in walls
        if self._wall_mode and item not in walls:
            walls = sorted([*walls, item])
        elif not self._wall_mode and item in walls:
            walls = [w for w in walls if w != item]
        else:
            return
        if walls:
            self.doc["walls"] = walls
        else:
            self.doc.pop("walls", None)
        self.input_changed()

    def _paint_weight(self, cell: Cell) -> None:
        try:
            weight = float(self.weight.get())
            if not 0 < weight < float("inf"):
                raise ValueError
        except ValueError:
            messagebox.showerror("Weight", "Enter a positive number, e.g. 5.")
            return
        weight = int(weight) if weight.is_integer() else weight
        rows = self.doc["map"]
        r, c = cell
        if rows[r][c] == OBSTACLE:
            return
        weights = self.doc.setdefault(
            "weights", [[None] * len(rows[0]) for _ in rows]
        )
        if weights[r][c] != weight:
            weights[r][c] = weight
            self.input_changed()

    # -- route view ----------------------------------------------------------
    def select_task(self, task_id: str) -> None:
        self.task.set(task_id)
        self.view_route()

    def view_route(self) -> None:
        """Run the five algorithms for the selected task and show one of them."""
        self.stop()
        self.show_simulation = False
        self.draw_timetable()
        labels = sorted(s for s in "".join(self.doc["map"]) if s.isalpha())
        pickups = [s for s in labels if s != DEPOT]
        self.pickup_box["values"] = [NEW_PICKUP, *pickups]
        if self.pickup_label.get() not in pickups:
            self.pickup_label.set(NEW_PICKUP)

        self.route = None
        self.race = None
        self.route_table.delete(*self.route_table.get_children())
        try:
            results, back, movement = self._run_algorithms()
        except (MapError, ValueError) as error:
            self.route_text.configure(text=str(error))
            self.draw_map()
            return
        rows = list(results.values()) + [self.race.shortest]
        for result in rows:
            name = result.algorithm
            values = (
                "Shortest distance" if name == "Shortest" else name,
                result.moves if result.found else "no path",
                f"{result.distance:.2f}" if result.found else "-",
                result.turns if result.found else "-",
                f"{result.cost:.4g}" if result.found else "-",
                result.expanded,
                f"{result.runtime_ms:.3f}",
            )
            tags = ("selected",) if name == self.algorithm.get() else ()
            self.route_table.insert("", "end", values=values, tags=tags)
        self.route = results[self.algorithm.get()]
        kit = movement.attachment.name
        if self.route.found and back.found:
            text = (
                f"{kit}: {self.route.cost:.4g} min one way, round trip "
                f"{self.route.cost + back.cost:.4g} min"
            )
            if self.race.longer_but_faster:
                text += (
                    f"  |  Red Comet: fastest route {self.race.extra_distance:.1f}"
                    f" cells longer, {self.race.time_saved:.3g} min faster"
                )
        else:
            text = "No path: this pickup cannot be reached"
        self.route_text.configure(text=text)
        self.draw_map()

    def _grid(self) -> GridMap:
        costs = self.doc.get("costs", {})
        weights = self.doc.get("weights")
        return GridMap(
            tuple(self.doc["map"]),
            costs.get("normal", 1),
            costs.get("slow", 5),
            weights=None if weights is None else tuple(map(tuple, weights)),
            walls=frozenset(
                wall(tuple(w[:2]), tuple(w[2:])) for w in self.doc.get("walls", [])
            ),
        )

    def _run_algorithms(
        self,
    ) -> tuple[dict[str, SearchResult], SearchResult, Movement]:
        """All algorithms on the selected route, the A* route back, and the
        movement used. With ``auto`` the attachment with the fastest round
        trip is used, as the planner does."""
        grid = self._grid()
        chosen = [t for t in self.doc["tasks"] if t["id"] == self.task.get()]
        if not chosen:
            raise MapError("No task selected")
        pickup = chosen[0]["pickup"]
        if pickup not in grid.pickups:
            raise MapError(f"Pickup {pickup} is not on the map")
        if grid.depot is None:
            raise MapError("There is no depot")
        ends = (grid.depot, grid.pickups[pickup])
        if self.direction.get() == "Return":
            ends = ends[::-1]
        movement = self._movement(grid, *ends)
        results = {name: find_route(grid, *ends, name, movement) for name in ALGORITHMS}
        back = find_route(grid, *ends[::-1], "A*", movement)
        self.race = race(grid, *ends, movement)
        return results, back, movement

    def _movement(self, grid: GridMap, start: Cell, goal: Cell) -> Movement:
        setting = self.doc.get("movement", {})
        diagonal = setting.get("diagonal", False)
        kit = setting.get("attachment", "basic")
        if kit == AUTO:
            there = compare_attachments(grid, start, goal, diagonal)
            back = compare_attachments(grid, goal, start, diagonal)
            totals = {
                k: there[k].cost + back[k].cost
                for k in ATTACHMENTS
                if there[k].found and back[k].found
            }
            kit = min(totals, key=totals.get) if totals else "basic"
        return Movement(ATTACHMENTS[kit], diagonal)

    def _cell_weights(self) -> list[list[float | None]]:
        costs = self.doc.get("costs", {})
        defaults = {NORMAL: costs.get("normal", 1), SLOW: costs.get("slow", 5)}
        weights = self.doc.get("weights")
        shown = []
        for r, row in enumerate(self.doc["map"]):
            line = []
            for c, symbol in enumerate(row):
                value = weights[r][c] if weights else None
                if symbol == OBSTACLE:
                    value = None
                elif not isinstance(value, (int, float)) or isinstance(value, bool):
                    value = defaults.get(symbol, STATION_COST)
                line.append(value)
            shown.append(line)
        return shown

    def draw_map(self) -> None:
        walls = [(tuple(w[:2]), tuple(w[2:])) for w in self.doc.get("walls", [])]
        self.map_view.draw_map(self.doc["map"], self._cell_weights(), walls)
        self.draw_overlay()

    def draw_overlay(self) -> None:
        """Redraw routes and robots only; the map itself stays untouched."""
        self.map_view.delete(OVERLAY)
        if self.show_simulation and self.simulation is not None:
            self._draw_robots(self.simulation)
        elif self.route is not None:
            if self.show_expanded.get():
                self.map_view.draw_expanded(self.route.expanded_cells)
            shortest = self.race.shortest if self.race is not None else None
            if self.show_shortest.get() and shortest is not None and shortest.path:
                self.map_view.draw_route(shortest.path, MUTED, 0.12, dashed=True)
            if self.route.path:
                self.map_view.draw_route(self.route.path, ROUTE)

    def _draw_robots(self, simulation: Simulation) -> None:
        robots = [r.id for r in simulation.plan.scenario.robots]
        # Robots may share a cell, so each one gets its own small offset.
        step = 0.4 / max(len(robots) - 1, 1)
        shifts = [i * step - 0.2 if len(robots) > 1 else 0 for i in range(len(robots))]
        slot = simulation.slot_at(self.minute)
        for trip in simulation.trips:
            if trip.slot == slot:
                i = robots.index(trip.robot)
                self.map_view.draw_route(trip.cells, robot_color(i), shifts[i])
        for i, state in enumerate(simulation.state_at(self.minute)):
            self.map_view.draw_robot(
                state.position, robot_color(i), state.robot, shifts[i]
            )

    # -- playback ------------------------------------------------------------
    def toggle_play(self) -> None:
        if self.playing:
            self.stop()
            return
        if self.simulation is None:
            return
        if self.minute >= self.simulation.total:
            self.minute = 0.0
        self.playing = True
        self.play_button.configure(text="Pause")
        self._tick()

    def stop(self) -> None:
        self.playing = False
        self.play_button.configure(text="Play")

    def _tick(self) -> None:
        if not self.playing or self.simulation is None:
            return
        self.show_minute(self.minute + float(self.speed.get()) * FRAME_MS / 1000)
        if self.minute >= self.simulation.total:
            self.stop()
        else:
            self.after(FRAME_MS, self._tick)

    def _seek(self, value: str) -> None:
        # Moving the slider from code also ends up here; ignore that echo.
        if self.simulation is not None and abs(float(value) - self.minute) > 1e-6:
            self.show_minute(float(value))

    def show_minute(self, minute: float) -> None:
        """Show the simulation at the given minute of the planning period."""
        if self.simulation is None:
            return
        self.minute = min(max(minute, 0.0), self.simulation.total)
        self.show_simulation = True
        self._set_clock()
        self.draw_overlay()
        slot = self.simulation.slot_at(self.minute)
        if slot != self._shown_slot:
            self.draw_timetable()
        active = [
            f"{s.robot}: task {s.task}, {s.phase}"
            for s in self.simulation.state_at(self.minute)
            if s.task
        ]
        self.route_text.configure(
            text="   |   ".join(active) or "All robots at the depot"
        )

    def _set_clock(self) -> None:
        state = "disabled" if self.simulation is None else "!disabled"
        self.play_button.state([state])
        self.slider.state([state])
        if self.simulation is None:
            self.clock.configure(text="No timetable")
            return
        self.slider.configure(to=self.simulation.total)
        self.slider.set(self.minute)
        slot = self.simulation.slot_at(self.minute)
        self.clock.configure(text=f"Minute {self.minute:.1f}, slot {slot}")

    # -- planning ------------------------------------------------------------
    def _read_input(self) -> tuple[Scenario, float] | None:
        try:
            limit = float(self.limit.get())
            if not 0 <= limit < float("inf"):
                raise ValueError
        except ValueError:
            messagebox.showerror("Time limit", "Enter the limit in seconds, e.g. 10.")
            return None
        try:
            return Scenario.from_dict(copy.deepcopy(self.doc)), limit
        except ScenarioError as error:
            messagebox.showerror("Please correct the input", str(error))
            return None

    def _in_background(
        self, work: Callable[[], Any], done: Callable[[Any], None]
    ) -> None:
        """Run ``work`` in a thread, then ``done(result)`` in the window's thread."""
        self.busy = True
        self.recompute_button.state(["disabled"])
        self.compare_button.state(["disabled"])

        def job() -> None:
            try:
                result = work()
            except Exception as error:  # raised again in the window's thread
                failure = error

                def fail() -> None:
                    raise failure

                self._results.put(fail)
            else:
                self._results.put(lambda: done(result))

        threading.Thread(target=job, daemon=True).start()
        self._poll()

    def _poll(self) -> None:
        try:
            finish = self._results.get_nowait()
        except queue.Empty:
            self.after(20, self._poll)
            return
        self.busy = False
        self.recompute_button.state(["!disabled"])
        self.compare_button.state(["!disabled"])
        finish()

    def recompute(self) -> None:
        if self.busy:
            return
        read = self._read_input()
        if read is None:
            return
        scenario, limit = read
        method, revision = self.method.get(), self._revision
        self.status.configure(text="Computing...", foreground=MUTED)
        self._in_background(
            lambda: make_plan(scenario, method=method, time_limit=limit),
            lambda plan: self.show_plan(plan, revision),
        )

    def show_plan(self, plan: Plan, revision: int) -> None:
        self.plan = plan
        self._show_details(plan)
        self._show_attachments(plan)
        if revision != self._revision:  # edited while the solver was running
            self.input_changed()
            return
        self.stale = False
        self.minute = 0.0
        self.simulation = Simulation(plan) if plan.schedule.assignment else None
        n_tasks = len(plan.scenario.tasks)
        text = {
            Status.FEASIBLE: f"Feasible assignment  |  {n_tasks} of {n_tasks} tasks",
            Status.INFEASIBLE: "Infeasible: proved that no valid schedule exists",
            Status.TIMEOUT: "Timeout: stopped before a schedule or a proof was found",
        }[plan.status]
        self.status.configure(text=text, foreground=STATUS_COLORS[plan.status])
        self._set_clock()
        self.view_route()

    def draw_timetable(self) -> None:
        slot = None
        if self.simulation is not None and self.show_simulation:
            slot = self.simulation.slot_at(self.minute)
        self._shown_slot = slot
        self.timetable.draw(self.plan, self.stale, slot)

    def _show_details(self, plan: Plan) -> None:
        box = self.details
        box.configure(state="normal")
        box.delete("1.0", "end")
        if plan.status is Status.FEASIBLE:
            box.insert("end", "Validation\n", "head")
            for check in plan.checks:
                mark, tag = ("OK\t", "ok") if check.ok else ("FAIL\t", "bad")
                box.insert("end", mark, tag)
                box.insert("end", "  ".join((check.name, *check.problems)) + "\n")
        elif plan.status is Status.INFEASIBLE:
            box.insert("end", "Why there is no schedule\n", "head")
            for reason in plan.schedule.reasons:
                box.insert("end", f"{reason}\n")
        else:
            box.insert("end", "Nothing is proved\n", "head")
            box.insert("end", "Raise the time limit or try another CSP method.\n")
        box.insert("end", "Round trips\n", "head")
        for task in plan.scenario.tasks:
            cost = plan.trips[task.id].cost
            kit = plan.trips[task.id].attachment.name
            slots = ", ".join(map(str, plan.feasible_slots[task.id])) or "none"
            trip = "unreachable" if cost is None else f"{cost:.4g} min ({kit})"
            box.insert("end", f"Task {task.id}: {trip}, feasible slots: {slots}\n")
        stats = plan.schedule.csp
        box.insert("end", "Search effort\n", "head")
        box.insert(
            "end",
            f"{stats.method}: {stats.calls:,} calls, {stats.backtracks:,} backtracks, "
            f"{stats.checks:,} checks, {stats.runtime_ms:.2f} ms\n",
        )
        box.configure(state="disabled")

    def _show_attachments(self, plan: Plan) -> None:
        table = self.kit_table
        table.delete(*table.get_children())
        for task in plan.scenario.tasks:
            trip = plan.trips[task.id]
            times = [
                "" if k not in trip.options
                else "-" if trip.options[k] is None
                else f"{trip.options[k]:.4g}"
                for k in ATTACHMENTS
            ]  # fmt: skip
            table.insert("", "end", values=(task.id, *times, trip.attachment.id))

    def compare(self) -> None:
        if self.busy:
            return
        read = self._read_input()
        if read is None:
            return
        scenario, limit = read
        revision = self._revision

        def work() -> list[CSPResult]:
            domains = make_plan(scenario, time_limit=0).schedule.domains
            return [solve(build_csp(scenario, domains), m, limit) for m in METHODS]

        self.method_table.delete(*self.method_table.get_children())
        self._in_background(work, lambda r: self._show_comparison(r, revision))

    def _show_comparison(self, results: list[CSPResult], revision: int) -> None:
        if revision != self._revision:  # edited meanwhile: results are outdated
            return
        for r in results:
            values = (
                r.method,
                r.status.value,
                f"{r.calls:,}",
                f"{r.backtracks:,}",
                f"{r.checks:,}",
                f"{r.runtime_ms:,.2f}",
            )
            self.method_table.insert("", "end", values=values)


class MazeDialog(tk.Toplevel):
    """Settings for ``random_maze``."""

    FIELDS = (
        # key, label, default
        ("size", "Size (cells per side)", "16"),
        ("seed", "Seed", "1"),
        ("openness", "Walls removed (0-1)", "0.15"),
        ("obstacles", "Obstacle cells (0-1)", "0.03"),
        ("low", "Lowest weight", "1"),
        ("high", "Highest weight", "9"),
        ("pickups", "Pickups", "5"),
        ("robots", "Robots", "3"),
        ("slots", "Slots", "3"),
    )

    def __init__(self, app: App, create: Callable[..., None]) -> None:
        super().__init__(app, background=CARD, padx=16, pady=12)
        self.title("Random maze")
        self.transient(app)
        self._create = create
        self.values = {}
        for i, (key, label, default) in enumerate(self.FIELDS):
            ttk.Label(self, text=label, style="Card.TLabel").grid(
                row=i, column=0, sticky="w", pady=2
            )
            self.values[key] = tk.StringVar(self, value=default)
            ttk.Entry(self, textvariable=self.values[key], width=8).grid(
                row=i, column=1, padx=(8, 0), pady=2
            )
        self.zones = tk.BooleanVar(self, value=False)
        ttk.Checkbutton(
            self,
            text="Three floor zones (smooth, mixed, rough)",
            variable=self.zones,
            style="Card.TCheckbutton",
        ).grid(row=len(self.FIELDS), column=0, columnspan=2, sticky="w", pady=6)
        ttk.Button(self, text="Create", style="Go.TButton", command=self.ok).grid(
            row=len(self.FIELDS) + 1, column=0, columnspan=2, pady=(6, 0)
        )

    def ok(self) -> None:
        try:
            v = {key: var.get().strip() for key, var in self.values.items()}
            options = {
                "size": int(v["size"]),
                "seed": v["seed"],
                "openness": float(v["openness"]),
                "obstacles": float(v["obstacles"]),
                "weights": (int(v["low"]), int(v["high"])),
                "pickups": int(v["pickups"]),
                "robots": int(v["robots"]),
                "slots": int(v["slots"]),
                "zones": self.zones.get(),
            }
        except ValueError:
            messagebox.showerror("Random maze", "Please enter numbers.", parent=self)
            return
        if not 2 <= options["size"] <= 64:
            messagebox.showerror("Random maze", "Size: 2 to 64.", parent=self)
            return
        self.destroy()
        self._create(**options)
