"""Write the generated sample scenarios to data/scenarios/.

    python -m experiments.scenarios

The files are stored in the project; this script only documents how they
were made and can recreate them exactly.
"""

from __future__ import annotations

from warehouse.maze import random_maze, red_comet_maze
from warehouse.scenario import SCENARIO_DIR, save_document


def sample_scenarios() -> dict[str, dict]:
    maze = random_maze(
        16, seed=26, openness=0.25, obstacles=0.03, pickups=6, robots=3,
        slots=3, zones=True,
    )  # fmt: skip
    maze["name"] = "Micromouse maze 16 x 16"
    maze["description"] = (
        "A random 16 x 16 maze with walls, a few obstacles and six pickups "
        "anywhere. Three environments: smooth floor (weights 1-2) bottom left, "
        "rough floor (6-9) top right, mixed (1-9) elsewhere. Diagonal moves "
        "are allowed and every trip uses its fastest attachment."
    )
    return {"micromouse.json": maze, "red_comet.json": red_comet_maze()}


if __name__ == "__main__":
    for name, doc in sample_scenarios().items():
        save_document(doc, SCENARIO_DIR / name)
        print(name)
