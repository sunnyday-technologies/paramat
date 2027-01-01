"""Generate the print order and results sheet for the open PLA strength protocol.

  python generate.py                      100 coupons, 5 repeats per direction
  python generate.py --upright-repeats 10 150 coupons, 10 upright repeats

The order is random but fixed by the seed, so every copy of the plan matches.
"""
import argparse
import csv
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
SEED = 20261230
WALLS = (2, 4, 6)
INFILL = (15, 35, 55)
SOLID = (4, 100)
# Top and bottom layers, each. At 0.20 mm layers and 0.45 mm lines this is as
# thick as the walls, so flat and upright coupons are about equally solid.
SKIN_LAYERS = {2: 5, 4: 9, 6: 14}
PLAN = ["print_order", "job", "block", "plate_position", "specimen_id", "condition_id",
        "orientation", "walls", "top_layers", "bottom_layers", "infill_pct", "replicate", "test_order"]
RESULT = ["specimen_id", "condition_id", "fate", "printed_at", "printer_ref", "spool_lot",
          "specimen_mass_g", "width_mm", "thickness_mm", "tested_at", "test_temp_c", "test_rh_pct",
          "crosshead_mm_min", "peak_load_n", "break_load_n", "break_location",
          "fracture_photo_file", "fracture_photo_sha256", "notes"]


def specimen_id(serial):
    """Six characters plus a Luhn mod 32 check character, written as XXX-XXXX."""
    digits = [serial >> shift & 31 for shift in range(25, -1, -5)]
    total = sum(sum(divmod(d * (2 if i % 2 else 1), 32)) for i, d in enumerate(digits))
    text = "".join(ALPHABET[d] for d in [*digits, -total % 32])
    return f"{text[:3]}-{text[3:]}"


def plan(flat_repeats=5, upright_repeats=5, seed=SEED):
    rng = random.Random(seed)
    conditions = [(w, i) for w in WALLS for i in INFILL] + [SOLID]
    rows = []
    for block in range(1, max(flat_repeats, upright_repeats) + 1):
        orientations = [o for o, n in (("flat", flat_repeats), ("upright", upright_repeats)) if block <= n]
        rng.shuffle(orientations)
        for orientation in orientations:
            job = f"B{block:02d}-{orientation}"
            plate = conditions[:]
            rng.shuffle(plate)
            for position, (walls, infill) in enumerate(plate, 1):
                rows.append({
                    "print_order": len(rows) + 1, "job": job, "block": block,
                    "plate_position": position,
                    "specimen_id": specimen_id(len(rows) + 1),
                    "condition_id": f"W{walls}-I{infill}-{orientation}", "orientation": orientation,
                    "walls": walls, "top_layers": SKIN_LAYERS[walls], "bottom_layers": SKIN_LAYERS[walls],
                    "infill_pct": infill, "replicate": block,
                })
    order = list(range(1, len(rows) + 1))
    rng.shuffle(order)
    for row, n in zip(rows, order):
        row["test_order"] = n
    return rows


def write(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--flat-repeats", type=int, default=5)
    ap.add_argument("--upright-repeats", type=int, default=5)
    ap.add_argument("--out", type=Path, default=HERE)
    a = ap.parse_args()
    if min(a.flat_repeats, a.upright_repeats) < 2:
        ap.error("use at least 2 repeats per direction")
    a.out.mkdir(parents=True, exist_ok=True)
    rows = plan(a.flat_repeats, a.upright_repeats)
    write(a.out / "plan.csv", PLAN, rows)
    write(a.out / "results.csv", RESULT, [{**r, "fate": "issued"} for r in rows])
    print(f"{len(rows)} coupons, {len({r['job'] for r in rows})} print jobs, "
          f"{len({r['condition_id'] for r in rows})} conditions")
