"""Read only GitHub tree metadata and one small JSON blob. No PR checkout or execution."""
import base64
from hashlib import sha1
import json
import os
from pathlib import Path
import re
import sys
from urllib.request import build_opener, HTTPRedirectHandler, Request

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))  # trusted checkout only, invoked with -I -B
from trial import Invalid, LIMIT, PATH, evaluate, read_merged, require

REPO = "sunnyday-technologies/paramat"
BRANCH = "community-measurements"
SHA = re.compile("[0-9a-f]{40}")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request_json(suffix, limit):
    # Endpoint and repository are fixed. Every dynamic suffix is validated.
    request = Request("https://api.github.com/repos/" + REPO + "/git/" + suffix,
                      headers={"Accept": "application/vnd.github+json",
                               "Authorization": "Bearer " + os.environ["REVIEW_READ_TOKEN"]})
    with build_opener(NoRedirect()).open(request, timeout=20) as response:
        data = response.read(limit+1)
    require(len(data) <= limit, "Oversize metadata response")
    return json.loads(data)


def tree(commit, fetch):
    require(SHA.fullmatch(commit), "Invalid revision")
    # Resolve the exact commit to its tree. Do not compare mutable branch names.
    revision = fetch("commits/" + commit, 262144)
    require(revision["sha"] == commit, "Revision mismatch")
    root = revision["tree"]["sha"]
    require(SHA.fullmatch(root), "Bad tree reference")
    data = fetch("trees/" + root + "?recursive=1", 1048576)
    require(data["sha"] == root and data["truncated"] is False, "Incomplete repository tree")
    entries = {}
    for item in data["tree"]:
        path = item["path"]
        if item["type"] == "tree" and item["mode"] == "040000":
            continue
        require(item["type"] == "blob" and item["mode"] == "100644"
                and SHA.fullmatch(item["sha"]) and path not in entries, "Unexpected tree object")
        entries[path] = (item["sha"], item["size"])
    return entries


def contribution(base, head, fetch=request_json):
    old, new = tree(base, fetch), tree(head, fetch)
    added = new.keys() - old.keys()
    require(len(added) == 1 and all(new.get(k) == v for k,v in old.items()),
            "Rebase first. Add exactly one measurement file and change nothing else")
    path = added.pop()
    oid, size = new[path]
    require(PATH.fullmatch(path) and 0 < size <= LIMIT, "Wrong path or size")
    data = fetch("blobs/" + oid, 65536)
    require(data["sha"] == oid and data["encoding"] == "base64", "Unexpected blob response")
    raw = base64.b64decode("".join(data["content"].split()), validate=True)
    require(len(raw) == size and sha1(b"blob %d\0" % size + raw).hexdigest() == oid, "Blob mismatch")
    return path, raw


def summary_text(report):
    # Use fixed text, aggregate numbers and the ledger digest only.
    lines = ["## ParaMat research A/B", "",
             f"**{report['status']}** · {report['builds']} paired builds · "
             f"{report['components']} dependency groups", "",
             "Shape | Planned | Valid | Valid within ±10 mm | Boundary sensitive",
             "--- | ---: | ---: | ---: | ---:"]
    for key in ("A", "B"):
        arm = report["arms"][key]
        lines.append(f"{key} | {arm['planned']} | {arm['outcomes']['valid']} | "
                     f"{arm['central']} | {arm['boundary_sensitive']}")
    lines.append("")
    score = report["benchmark"]
    if score is None:
        gate = report["gates"]
        lines.append(f"No estimate. Requires at least {gate['independent_components']} groups, "
                     f"{gate['builds_per_component']} builds per group and "
                     f"{gate['valid_per_arm_per_component']} valid attempts per shape per group.")
    else:
        rates = score["central_yield_by_arm"]
        lines.extend([f"Central yield per planned attempt, weighted by build and group — "
                      f"A {rates['A']:.2%}, B {rates['B']:.2%}.", "",
                      f"Leave-one-group-out Brier score (lower is better, {score['folds']} folds) — "
                      f"by shape {score['arm_specific_brier']:.5f}, "
                      f"shape blind {score['shape_blind_brier']:.5f}."])
    lines.extend(["", "Exploratory fracture location only. No strength or shear inference. "
                  "No production deployment.", "", f"Input digest `{report['input_digest']}`", ""])
    return "\n".join(lines)


def run():
    files = read_merged(ROOT)
    if sys.argv[1:] == ["review"]:
        require(os.environ["GITHUB_EVENT_NAME"] == "pull_request"
                and os.environ["GITHUB_BASE_REF"] == BRANCH
                and os.environ["GITHUB_REPOSITORY"] == REPO, "Wrong review context")
        path, raw = contribution(os.environ["BASE_SHA"], os.environ["HEAD_SHA"])
        require(path not in files, "Submission already present")
        files[path] = raw
        evaluate(files)
        print("Structure accepted. Rights, completeness, method and evidence require human review.")
    elif sys.argv[1:] == ["summary"]:
        report = evaluate(files)
        if os.environ.get("GITHUB_ACTIONS") == "true":
            require(os.environ["GITHUB_EVENT_NAME"] == "push"
                    and os.environ["GITHUB_REF"] == "refs/heads/" + BRANCH
                    and os.environ["GITHUB_REPOSITORY"] == REPO, "Wrong summary context")
            require(SHA.fullmatch(os.environ["GITHUB_SHA"]), "Invalid revision")
            report["revision"] = os.environ["GITHUB_SHA"]
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as page:
                page.write(summary_text(report))
        print(json.dumps(report, sort_keys=True, allow_nan=False, indent=2))
    else:
        raise Invalid("Use review or summary")


if __name__ == "__main__":
    try:
        run()
    except Invalid as exc:
        sys.exit("Submission rejected. " + str(exc))
    except Exception:
        sys.exit("Review unavailable. Verify repository access, format and limits. No approval granted.")
