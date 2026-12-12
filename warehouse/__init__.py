"""Intelligent Warehouse Robot Management System.

Path planning (state-space search) and task scheduling (CSP) for warehouse
robots. The modules follow the flow Input -> Path planner -> CSP scheduler ->
Simulator:

    scenario.py  input data and validation
    grid.py      warehouse map
    search.py    BFS, DFS, UCS, Greedy Best-First, A*
    csp.py       generic CSP, backtracking, MRV, forward checking, MAC/AC-3
    scheduler.py task scheduling formulated as a CSP
    planner.py   integration: route costs feed the scheduler
    validator.py independent check of a finished plan
    simulation.py robot positions over time
    gui.py, cli.py user interfaces
"""

__version__ = "1.0.0"
