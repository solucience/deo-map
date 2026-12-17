"""Offline DEO MAP checks. Content review and publication remain separate."""

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import replay_dm001
import replay_dm002
import replay_paths_dm002
import replay_dm003
import verify_dm003

ROOT = Path(__file__).resolve().parents[1]
FORMAT = "deo-map/0.1"
SOURCES = {
    "DM-001": ("The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions",
               "7231eac3da04b6f8792231b635667fc9b011441e90845778a89990e4068f2916"),
    "DM-002": ("The-abc-conjecture",
               "107a60261f60a2e39ff4b4d6e007b571ad4a49a0401e7a17bc237d619539a4a7"),
}
SOURCES["DM-003"] = SOURCES["DM-002"]
SOURCE_BASE = "https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/"
DM002_REVIEW_FILES = (
    "records/DM-002/map.json", "records/DM-002/README.md",
    "records/DM-002/METHOD.md", "records/DM-002/PATHS.md",
    "tools/replay_dm002.py", "tools/replay_paths_dm002.py",
)
DM003_REVIEW_FILES = (
    "records/DM-003/map.json", "records/DM-003/README.md", "records/DM-003/METHOD.md",
    "tools/replay_dm003.py", "tools/verify_dm003.py",
)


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


def comparison(m):
    b = m["branch"]
    if m["id"] == "DM-003":
        main = b["expected"]["main"]
        rows = "\n".join(
            f"| {r['memory']} | {r['bits']} | {r['merged']} | {r['errors_B_A'][0]} | {r['errors_B_A'][1]} |"
            for r in main["results"]
        )
        return f"""At p = 2, A = X₁⁴ and B = X₀⁴X₂ have the same two formal weights (8, 8). Evaluated on the low-to-high bits of a residue, A reads its middle bit and B tests its low and high bits together.

**Try it.** Start at 2. Add 1, 2 and 4 once each in any order, modulo 8. Every order ends at 1. Did you ever visit 5 or 7? Was your first stop in {{2, 3, 6, 7}}? All four answer pairs occur. [See the four paths and how the question evolved](METHOD.md).

| Memory beyond endpoint | Bits | False merges / {main['distinct_pairs']} | B-ever errors / {main['paths']} | A-first errors / {main['paths']} |
| --- | ---: | ---: | ---: | ---: |
{rows}

False merges count unordered pairs with equal endpoints and different answer pairs that share the same code. Errors are minimum counts per question on the enumerated paths. No one-bit choice here is best on both questions."""
    if m["id"] == "DM-002":
        rows = "\n".join(
            f"| {r['move']} | {r['extra']} | {r['keys']} | {r['next_per_key']} | {r['action']} |"
            for r in b["expected"]
        )
        example = next(r for r in b["paths"]["expected"] if r["prime"] == 3)
        return f"""| Move | Extra digit | Keys | Endpoint cosets per key | Reuse key? |
| --- | --- | ---: | ---: | --- |
{rows}

[One-step argument](METHOD.md) · [Two four-move loops](PATHS.md): both return to the exact start, yet one allows {example['straight_paths']} observed paths per starting coset and the other {example['turn_paths']}."""
    rows = "\n".join(
        f"| {r['constraint']} | {r['field']} | {r['assignments']} | {r['distinct_y']} | {r['rank']} | {r['action']} |"
        for r in b["expected"]
    )
    return f"""| Added readout | Field | Triples | Distinct y in field | Rank | Rank 3? |
| --- | --- | ---: | ---: | ---: | --- |
{rows}"""


def render(m):
    s, b, d, p = (m[k] for k in ("source", "branch", "decision", "prediction"))
    note = ("PSR-002 is a separate example, not a rank service." if m["id"] == "DM-001"
            else "PSR-002 tests proof reuse, not cosets.")
    if m["id"] == "DM-003":
        note = "PSR-002 is a separate proof-reuse example. OpenAI Codex conducted this DEO study; the separate AI critique is internal, not external peer review."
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

{comparison(m)}

{b['alternative']}

**Next action.** {d['target']} {d['recheck']}

{b['scope']} Replay from the repository root: `python tools/check.py`.

## Prediction · {p['status']}

{p['claim']}

{p['start']} {p['through']}. {p['eligible']} {p['hit']}
Miss: {p['miss']} Untested: {p['unobserved']}

**Next task:** [Check a changed proof assumption on DEOMATH.ORG]({d['follow_up']}) · [Agent JSON]({d['reference']}). {note}
"""


def check_record(m):
    require(m["format"] == FORMAT and m["id"] in SOURCES, "no registered replay for record")
    require(type(m["revision"]) is int and m["revision"] > 0, "invalid revision")
    fields(m, "title answer origin bottleneck transition residual recorded_on")
    s, b, d, p = (m[k] for k in ("source", "branch", "decision", "prediction"))
    fields(s, "title url sha256 locator")
    slug, digest = SOURCES[m["id"]]
    require(s["url"] == f"{SOURCE_BASE}{slug}-December-11-2026/build/main.tex"
            and s["sha256"] == digest, "source does not match pinned edition")
    fields(b, "setup alternative scope")
    fields(d, "target recheck follow_up reference")
    require(d["follow_up"] == "https://deomath.org/library/post-solution-research"
            and d["reference"] == d["follow_up"] + "/reference.json", "unexpected destination")
    fields(p, "claim start through eligible hit miss unobserved")
    require(p["status"] == "UNTESTED", "evaluation belongs in a separate record")
    require(date.fromisoformat(p["through"]) > date.fromisoformat(m["recorded_on"]), "bad horizon")
    if m["id"] == "DM-003":
        rows = replay_dm003.replay()
        verify_dm003.verify(rows)
        result = "16/48/48 paths; 1 -> 2 bits; frozen lookup 43/48 covered, direct flags 48/48 correct"
    elif m["id"] == "DM-002":
        rows = replay_dm002.replay()
        paths = b["paths"]
        fields(paths, "scope A straight turn")
        require((paths["A"], paths["straight"], paths["turn"]) ==
                ("(1,0,0)", "e e e⁻¹ e⁻¹", "e A A⁻¹ e⁻¹"), "wrong path definitions")
        actual = replay_paths_dm002.replay()
        require(json.dumps(actual, sort_keys=True) == json.dumps(paths["expected"], sort_keys=True),
                "reported paths differ from exhaustive replay")
        result = f"{len(replay_dm002.STATES)} states x {len(rows)} controls; next cosets per key: " + ", ".join(
            str(row["next_per_key"]) for row in rows
        )
        result += "; paths (straight/turn) " + ", ".join(
            f"p={row['prime']}: {row['straight_paths']}/{row['turn_paths']}" for row in actual
        )
    else:
        rows, naive, scoped = replay_dm001.replay()
        require((naive, scoped) == (18, 0), "baseline contrast changed")
        result = f"27 checks (3 x 9); count-only mismatches {naive}, field-aware mismatches {scoped}"
    require(json.dumps(rows, sort_keys=True) == json.dumps(b["expected"], sort_keys=True),
            "reported controls differ from independent replay")
    return result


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
        if i == "DM-003":
            require(entry.get("method") == "records/DM-003/METHOD.md"
                    and (root / entry["method"]).is_file()
                    and {"query_family", "move_set", "bit_semantics", "decoder_rule"} <=
                    set(entry.get("cache_key_fields", [])), "missing DM-003 method or cache conditions")
        if i == "DM-002":
            for name in ("METHOD.md", "PATHS.md"):
                require((path.parent / name).is_file(), f"missing DM-002 {name}")
            require(entry.get("path_argument") == "records/DM-002/PATHS.md"
                    and "ordered_output_steps" in entry.get("cache_key_fields", []),
                    "missing path or observation schedule in DM-002 index")
        require((root / entry["card"]).read_text(encoding="utf-8") == render(m), "stale card")
        review = read(root / entry["review"])
        status = check_review(review, sha256(path.read_bytes()).hexdigest(), m)
        manifest = {"DM-002": DM002_REVIEW_FILES, "DM-003": DM003_REVIEW_FILES}.get(i)
        if manifest and status == "PASS":
            expected = review.get("reviewed_files_sha256")
            require(isinstance(expected, dict) and set(expected) == set(manifest),
                    f"incomplete {i} review manifest")
            for name in manifest:
                require(sha256((root / name).read_bytes()).hexdigest() == expected[name],
                        f"stale review: {name} changed")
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
            require(record["id"] == args.show_card, "preview ID mismatch")
            check_record(record)
            sys.stdout.buffer.write(render(record).encode("utf-8"))
        else:
            check(require_review=args.require_review)
    except (KeyError, OSError, TypeError, ValueError) as error:
        sys.exit(f"FAIL: {error}")
