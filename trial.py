"""ParaMat research A/B trial ledger. Deterministic, stdlib only, no training service."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import mean

LIMIT = 32768
MAX_BUILDS = 500
WINDOW_UM = 10000
ARMS = ("A", "B")
GEOMETRY = {
    "A": "a969c036d66ca10b8e9ecf90275e775b3be1cb1cbb68a25ecada8ff33a378f87",
    "B": "81bbd78a6c1626395572dc8bfcb158739915c8684c267396f9e4549be3553882",
}
ID = re.compile(r"[a-z][a-z0-9]{1,15}(?:-[a-z0-9]{1,15}){0,2}")
PATH = re.compile(r"measurements/([a-z][a-z0-9-]{1,47})\.json")
DIGEST = re.compile(r"[0-9a-f]{64}")
STATUS = ("valid", "slip", "grip_damage", "setup_error", "trace_lost",
          "print_failure", "unclassified", "cancelled")
MODES = ("interlayer", "interroad", "bulk", "mixed", "grip", "unknown")
SOURCES = ("lab", "source", "study", "machine", "lot", "station")
HASHES = ("report_sha256", "project_sha256", "path_sha256")
RIGHTS = ("original_measurements", "right_to_share", "public_release", "license_accepted")
GATE = {"independent_components": 4, "builds_per_component": 2, "valid_per_arm_per_component": 2}


class Invalid(ValueError):
    """Use only constant diagnostic text. Do not echo contribution contents."""


def require(condition, message):
    if not condition:
        raise Invalid(message)


def exact(obj, names):
    require(type(obj) is dict and set(obj) == set(names), "Missing or unexpected fields")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON key")
    return obj


def integer(n, lo, hi, nullable=False):
    require((nullable and n is None) or (type(n) is int and lo <= n <= hi),
            "Missing or out-of-range integer")


def code(value):
    require(type(value) is str and ID.fullmatch(value), "Invalid opaque ID")


def digest(value):
    require(type(value) is str and DIGEST.fullmatch(value), "Invalid evidence digest")


def validate_attempt(row):
    exact(row, ("specimen", "arm", "repeat", "status", "mode", "slip_observed",
                "fracture_x_um", "location_uncertainty_um", "peak_force_millinewtons",
                "width_um", "thickness_um", "evidence_sha256"))
    code(row["specimen"])
    integer(row["repeat"], 1, 16)
    require(row["arm"] in ARMS and row["status"] in STATUS and row["mode"] in MODES,
            "Unknown arm, status or fracture mode")
    require(row["slip_observed"] is None or type(row["slip_observed"]) is bool, "Invalid slip flag")
    if row["status"] == "slip":
        require(row["slip_observed"] is True, "Slip disposition requires observed slip")
    invalid = row["status"] != "valid"
    if not invalid:
        require(row["slip_observed"] is False, "Valid result needs a negative slip check")
    integer(row["fracture_x_um"], -68000, 68000, invalid)
    integer(row["location_uncertainty_um"], 0, 136000, invalid)
    require(row["fracture_x_um"] is not None or row["location_uncertainty_um"] is None,
            "Uncertainty without a location")
    integer(row["peak_force_millinewtons"], 0 if invalid else 1, 10**10, invalid)
    integer(row["width_um"], 1, 100000, invalid)
    integer(row["thickness_um"], 1, 100000, invalid)
    digest(row["evidence_sha256"])


def decode(path, raw):
    match = PATH.fullmatch(path)
    require(match and 0 < len(raw) <= LIMIT, "Bad path or contribution size")
    try:
        data = json.loads(raw.decode("ascii"), object_pairs_hook=unique)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise Invalid("Malformed or ambiguous JSON") from exc
    exact(data, ("schema", "build", "attribution", "brand", "grade", "protocol", "condition",
                 "geometry_sha256", "license", "planned_pairs", "attempts", "build_axis",
                 "walls", "infill_permille", "layer_um", "nozzle_um", *SOURCES, *HASHES, *RIGHTS))
    require(data["schema"] == "paramat-ab-v1" and data["geometry_sha256"] == GEOMETRY,
            "Wrong trial or geometry revision")
    require(data["license"] == "CC-BY-4.0" and all(data[k] is True for k in RIGHTS),
            "Original, authorized public CC BY 4.0 contribution required")
    require(data["build"] == match[1], "Build must match filename")
    for name in ("build", "attribution", "brand", "grade", "protocol", "condition", *SOURCES):
        code(data[name])
    for name in HASHES:
        digest(data[name])
    require(data["build_axis"] in ("x", "y", "z"), "Record tensile axis in build frame")
    integer(data["walls"], 0, 100)
    integer(data["infill_permille"], 0, 1000)
    integer(data["layer_um"], 1, 10000)
    integer(data["nozzle_um"], 1, 10000)
    integer(data["planned_pairs"], 2, 16)
    attempts = data["attempts"]
    require(type(attempts) is list and len(attempts) == 2 * data["planned_pairs"],
            "Record both arms of every planned pair")
    slots = set()
    for row in attempts:
        validate_attempt(row)
        slots.add((row["arm"], row["repeat"]))
    expected = {(arm, i+1) for arm in ARMS for i in range(data["planned_pairs"])}
    require(slots == expected, "Unpaired or duplicate attempt")
    return data


def ledger(files):
    require(len(files) <= MAX_BUILDS, "Ledger review limit exceeded")
    rows, identifiers, evidence = [], set(), set()
    for path in sorted(files):
        data = decode(path, files[path])
        for row in data["attempts"]:
            require(row["specimen"] not in identifiers and row["evidence_sha256"] not in evidence,
                    "Repeated specimen or evidence. Review provenance")
            identifiers.add(row["specimen"])
            evidence.add(row["evidence_sha256"])
        rows.append(data)
    return rows


def read_merged(root):
    folder = root / "measurements"
    files = {}
    require(not folder.is_symlink(), "Unexpected submission folder type")
    if folder.exists():
        require(folder.is_dir(), "Expected a folder")
        for path in folder.iterdir():
            name = path.relative_to(root).as_posix()
            require(len(files) < MAX_BUILDS and PATH.fullmatch(name) and not path.is_symlink()
                    and path.is_file() and path.stat().st_size <= LIMIT, "Unsafe file or size")
            with path.open("rb") as stream:
                files[name] = stream.read(LIMIT+1)
    return files


def grouped(rows):
    # Transitive closure. One shared machine, lot, report, project, toolpath,
    # station, lab, parent source or study binds the builds into a single fold.
    parent = list(range(len(rows)))
    def find(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    seen = {}
    for i, row in enumerate(rows):
        for name in ("attribution", *SOURCES, *HASHES):
            key = ("digest" if name in HASHES else name, row[name])
            parent[find(i)] = find(seen.setdefault(key, i))
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[find(i)].append(row)
    return list(groups.values())


def event(row):
    return int(row["status"] == "valid" and abs(row["fracture_x_um"]) <= WINDOW_UM)


def evaluate(files):
    rows = ledger(files)
    groups = grouped(rows)
    arms = {a: [r for b in rows for r in b["attempts"] if r["arm"] == a] for a in ARMS}
    result = {
        "schema": "paramat-ab-review-v1",
        "endpoint": "valid first fracture within +/-10 mm per planned attempt",
        "builds": len(rows), "components": len(groups), "gates": GATE,
        "input_digest": sha256(b"".join(sha256(files[p]).digest() for p in sorted(files))).hexdigest(),
        "promotion": False, "arms": {}, "benchmark": None, "status": "insufficient_data"
    }
    for a, entries in arms.items():
        counts = Counter(r["status"] for r in entries)
        result["arms"][a] = {
            "planned": len(entries), "outcomes": {s: counts[s] for s in STATUS},
            "central": sum(event(r) for r in entries),
            "boundary_sensitive": sum(r["status"] == "valid" and
                abs(abs(r["fracture_x_um"])-WINDOW_UM) <= r["location_uncertainty_um"] for r in entries)
        }
    if len(groups) < GATE["independent_components"]:
        return result
    rates = []
    for group in groups:
        if len(group) < GATE["builds_per_component"]:
            return result
        row = {}
        for a in ARMS:
            builds = [[r for r in b["attempts"] if r["arm"] == a] for b in group]
            if sum(r["status"] == "valid" for b in builds for r in b) < GATE["valid_per_arm_per_component"]:
                return result
            row[a] = mean(mean(event(r) for r in b) for b in builds)
        rates.append(row)
    # Each fold fits probabilities from the other components only.
    errors, null_errors, deltas = [], [], []
    def brier(rate, p):
        return rate*(1-p)**2 + (1-rate)*p**2
    for i, held in enumerate(rates):
        train = rates[:i] + rates[i+1:]
        estimate = {a: mean(row[a] for row in train) for a in ARMS}
        blind = mean(estimate.values())
        errors.append(mean(brier(held[a], estimate[a]) for a in ARMS))
        null_errors.append(mean(brier(held[a], blind) for a in ARMS))
        deltas.append(held["B"]-held["A"])
    result["status"] = "exploratory_review_only"
    result["benchmark"] = {
        "folds": len(groups),
        "arm_specific_brier": mean(errors), "shape_blind_brier": mean(null_errors),
        "worst_arm_model_fold_brier": max(errors),
        "central_yield_by_arm": {a: mean(r[a] for r in rates) for a in ARMS},
        "delta_b_minus_a": mean(deltas), "component_delta_span": [min(deltas), max(deltas)]
    }
    return result
