"""Offline DEO MAP checks. Content review and publication remain separate."""

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from replay_dm001 import replay

ROOT = Path(__file__).resolve().parents[1]
FORMAT = "deo-map/0.1"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, names):
    require(isinstance(obj, dict), "expected object")
    for key in names.split():
        require(isinstance(obj.get(key), str) and obj[key].strip(), f"missing text: {key}")


def read(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"duplicate key: {key}")
            result[key] = value
        return result
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def render(m):
    s, b, d, p = (m[k] for k in ("source", "branch", "decision", "prediction"))
    rows = "\n".join(
        f"| {r['constraint']} | {r['field']} | {r['assignments']} | {r['distinct_y']} | {r['rank']} | {r['action']} |"
        for r in b["expected"]
    )
    return f"""# {m['title']}

[DEO MAP](../../README.md) · {m['id']} r{m['revision']} · {m['recorded_on']} · [JSON](map.json) · [Review](../../critiques/{m['id']}.json)

**{m['answer']}**

## Source

[{s['title']}]({s['url']}) · {s['locator']}

**Origin.** {m['origin']}

**Bottleneck.** {m['bottleneck']}

**Transition.** {m['transition']}

## DEO interpretation and synthetic control

**Residual.** {m['residual']}

**Branch.** {b['setup']}

| Added readout | Field | Triples | Distinct y in field | Rank | Rank 3? |
| --- | --- | ---: | ---: | ---: | --- |
{rows}

{b['alternative']}

**Next action.** {d['target']} {d['recheck']}

{b['scope']} Replay from the repository root: `python tools/check.py`.

## Prediction · {p['status']}

{p['claim']}

{p['start']} {p['through']}. {p['eligible']} {p['hit']}
Miss: {p['miss']} Untested: {p['unobserved']}

**Next task:** [Check a changed proof assumption on DEOMATH.ORG]({d['follow_up']}) · [Agent JSON]({d['reference']}). PSR-002 is a separate example, not a rank service.
"""


def check_record(m):
    require(m["format"] == FORMAT and m["id"] == "DM-001", "no registered replay for record")
    require(type(m["revision"]) is int and m["revision"] > 0, "invalid revision")
    fields(m, "title answer origin bottleneck transition residual recorded_on")
    s, b, d, p = (m[k] for k in ("source", "branch", "decision", "prediction"))
    fields(s, "title url sha256 locator")
    require(re.fullmatch(r"https://github\.com/openai/math/blob/[a-f0-9]{40}/preprints/[A-Za-z0-9./_-]+", s["url"]),
            "expected a commit-pinned source")
    require(re.fullmatch(r"[a-f0-9]{64}", s["sha256"]), "invalid source hash")
    fields(b, "setup alternative scope")
    fields(d, "target recheck follow_up reference")
    require(d["follow_up"] == "https://deomath.org/library/post-solution-research"
            and d["reference"] == d["follow_up"] + "/reference.json", "unexpected destination")
    fields(p, "claim start through eligible hit miss unobserved")
    require(p["status"] == "UNTESTED", "evaluation belongs in a separate record")
    require(date.fromisoformat(p["through"]) > date.fromisoformat(m["recorded_on"]), "bad horizon")
    rows, naive, scoped = replay()
    require(json.dumps(rows, sort_keys=True) == json.dumps(b["expected"], sort_keys=True),
            "reported controls differ from independent replay")
    require((naive, scoped) == (18, 0), "baseline contrast changed")
    return f"27 checks (3 x 9); count-only mismatches {naive}, field-aware mismatches {scoped}"


def check_review(review, digest, m):
    require(review["id"] == m["id"] and review["revision"] == m["revision"], "review mismatch")
    require(review["map_sha256"] == digest, "stale review: record changed")
    require(review["status"] in ("PENDING", "REVISE", "BLOCK", "PASS"), "unknown review state")
    require(isinstance(review["findings"], list) and review["findings"], "no critique")
    for finding in review["findings"]:
        fields(finding, "objection response")
        require(finding["state"] in ("OPEN", "ADDRESSED"), "invalid finding state")
    if review["status"] == "PASS":
        fields(review, "reviewer rationale")
        require(review["reviewer"] != "author" and review["reviewed_sha256"] == digest,
                "no matching second-pass review")
        require(all(f["state"] == "ADDRESSED" for f in review["findings"]), "unresolved objection")
    return review["status"]


def check(root=ROOT, require_review=False):
    index = read(root / "index.json")
    require(index["format"] == FORMAT and isinstance(index["records"], list) and index["records"], "bad index")
    fields(index, "name description framework homepage guide replay")
    require(index["guide"] == "FORMAT.md" and (root / index["guide"]).is_file(), "missing format guide")
    require(index["replay"] == "python tools/check.py --require-review", "wrong replay command")
    seen = set()
    for entry in index["records"]:
        i = entry["id"]
        require(re.fullmatch(r"DM-[0-9]{3}", i) and i not in seen, "invalid or duplicate ID")
        seen.add(i)
        fields(entry, "task")
        require(entry["record"] == f"records/{i}/map.json"
                and entry["card"] == f"records/{i}/README.md"
                and entry["review"] == f"critiques/{i}.json", "invalid index path")
        path = root / entry["record"]
        m = read(path)
        require(m["id"] == i and m["revision"] == entry["revision"], "index revision mismatch")
        result = check_record(m)
        require((root / entry["card"]).read_text(encoding="utf-8") == render(m), "stale card")
        status = check_review(read(root / entry["review"]), sha256(path.read_bytes()).hexdigest(), m)
        print(f"{i} | REPLAY OK | {result} | review {status} | forecast {m['prediction']['status']}")
        require(not require_review or status == "PASS", "hold: review not passed")
    require(seen == {p.name for p in (root / "records").glob("DM-*") if p.is_dir()}, "unindexed record")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--require-review", action="store_true", help="fail unless the matching review passed")
    mode.add_argument("--show-card", metavar="ID", help="preview Markdown on stdout; does not verify review")
    args = parser.parse_args()
    try:
        if args.show_card:
            require(re.fullmatch(r"DM-[0-9]{3}", args.show_card), "invalid record ID")
            record = read(ROOT / "records" / args.show_card / "map.json")
            check_record(record)
            sys.stdout.buffer.write(render(record).encode("utf-8"))
        else:
            check(require_review=args.require_review)
    except (KeyError, OSError, TypeError, ValueError) as error:
        sys.exit(f"FAIL: {error}")
