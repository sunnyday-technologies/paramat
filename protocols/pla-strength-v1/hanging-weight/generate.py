"""Generate the bar list and reading sheet for the hanging-weight creep test.

  python generate.py                 42 bars, 5 repeats per load and direction
  python generate.py --repeats 3 --out my-run

The order is random but fixed by the seed, so every copy of the plan matches.
"""
import argparse
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from generate import specimen_id, write  # noqa: E402

SEED = 20261231
LOADS = (20, 40, 60)
# Hours after loading. The first reading is at one minute.
HOURS = (0.0167, 0.1667, 1, 5, 24, 48, 96, 168, 336, 504, 672, 840, 1008)
BARS = ["print_order", "job", "plate_position", "specimen_id", "direction", "use", "load_percent", "station",
        "fate", "width_mm", "thickness_mm", "free_length_mm", "hung_mass_kg", "break_mass_kg", "start_time",
        "hours_to_break", "break_location", "notes"]
READINGS = ["specimen_id", "planned_hours", "actual_hours", "sag_mm", "room_temp_c", "room_rh_pct", "notes"]


def plan(repeats=5, seed=SEED):
    rng = random.Random(seed)
    uses = [("short_term", "")] * repeats + [("creep", p) for p in LOADS for _ in range(repeats)] + [("no_load", 0)]
    rows = []
    for direction in rng.sample(["flat", "upright"], 2):
        plate = uses[:]
        rng.shuffle(plate)
        for position, (use, load) in enumerate(plate, 1):
            # Numbers start at 1001, so IDs never repeat those of the strength set.
            rows.append({"print_order": len(rows) + 1, "job": f"HW-{direction}", "plate_position": position,
                         "specimen_id": specimen_id(1001 + len(rows)), "direction": direction, "use": use,
                         "load_percent": load, "fate": "issued"})
    hung = [r for r in rows if r["use"] != "short_term"]
    for row, n in zip(hung, rng.sample(range(1, len(hung) + 1), len(hung))):
        row["station"] = n
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--out", type=Path, default=HERE)
    a = ap.parse_args()
    if a.repeats < 3:
        ap.error("use at least 3 repeats")
    a.out.mkdir(parents=True, exist_ok=True)
    bars = [{**{k: "" for k in BARS}, **r} for r in plan(a.repeats)]
    write(a.out / "bars.csv", BARS, bars)
    hung = sorted((r for r in bars if r["station"]), key=lambda r: r["station"])
    readings = [{**{k: "" for k in READINGS}, "specimen_id": r["specimen_id"], "planned_hours": h} for h in HOURS for r in hung]
    write(a.out / "readings.csv", READINGS, readings)
    print(f"{len(bars)} bars, {len(hung)} on the rack, {len(readings)} readings")
