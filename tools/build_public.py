"""Build offline editions from reviewed GitHub records. No publishing credentials."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess

from check import ROOT, check, read, require

REPO = "solucience/deo-map"
GITHUB = f"https://github.com/{REPO}"
DATASET = "SOLUCIENCE/deo-map"
HUB = f"https://huggingface.co/datasets/{DATASET}"
HUB_REFERRAL = "?utm_source=huggingface&utm_campaign=deo-map"
KAGGLE_REFERRAL = "?utm_source=kaggle&utm_campaign=deo-map"
SINGLES = {
    "DM-001": "SOLUCIENCE/deo-map-001",
    "DM-002": "SOLUCIENCE/deo-map-002",
    "DM-003": "SOLUCIENCE/deo-map-003",
}
OUT = ROOT / "dist-public"
CREDIT = ("OpenAI Codex conducted this exploratory study from the Dynamic Equilibrium "
          "Operation (DEO) perspective. The separate AI critique is internal, not external peer review.")
# Only explicitly selected, offline replays can become notebook code.
EDITIONS = {
    "DM-001": ("DEO MAP 001 Same Count Different Rank", ["replay_dm001.py"]),
    "DM-002": ("DEO MAP 002 Same Endpoint Different Histories",
               ["replay_dm002.py", "replay_paths_dm002.py"]),
    "DM-003": ("DEO MAP 003 What Must a Checkpoint Remember", ["replay_dm003.py"]),
}


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def lines(rows):
    return "".join(encoded(row) + "\n" for row in rows)


def descriptions(entry, m, revision):
    folder = f"{GITHUB}/blob/{revision}/records/{m['id']}"
    return {
        "id": m["id"], "revision": m["revision"], "task": entry["task"],
        "title": m["title"], "answer": m["answer"], "source": m["source"]["url"],
        "source_sha256": m["source"]["sha256"], "locator": m["source"]["locator"],
        "origin": m["origin"], "bottleneck": m["bottleneck"], "transition": m["transition"],
        "residual": m["residual"], "setup": m["branch"]["setup"],
        "alternative": m["branch"]["alternative"], "scope": m["branch"]["scope"],
        "reuse": m["decision"]["target"], "recheck": m["decision"]["recheck"],
        "forecast": m["prediction"]["claim"], "forecast_status": m["prediction"]["status"],
        "github": f"{folder}/README.md", "record_url": f"{folder}/map.json",
        "review_url": f"{GITHUB}/blob/{revision}/{entry['review']}",
        "map_sha256": sha256((ROOT / entry["record"]).read_bytes()).hexdigest(),
        "related_task": m["decision"]["follow_up"],
    }


def controls(m, record):
    if m["id"] == "DM-003":
        branch = m["branch"]
        expected = branch["expected"]
        for kind in ("short", "main"):
            sample = expected[kind]
            for row in sample["results"]:
                inputs = {"moves": sample["moves"], "memory": row["memory"], "bits": row["bits"],
                          "modulus": 8, "queries": ["B_ever", "A_first"], "ties": 0}
                observed = {k: v for k, v in row.items() if k not in ("memory", "bits")}
                observed.update(paths=sample["paths"], distinct_pairs=sample["distinct_pairs"])
                if kind == "main":
                    inputs["transfer_moves"] = expected["transfer_moves"]
                    observed["transfer_paths"] = expected["transfer_paths"]
                yield {
                    "case_id": f"{m['id']}-r{m['revision']}-{kind}-{row['memory']}",
                    "id": m["id"], "revision": m["revision"], "kind": "checkpoint",
                    "input_json": encoded(inputs), "observed_json": encoded(observed),
                    "reuse_action": "NOT_SCORED", "scope": branch["scope"],
                    "map_sha256": record["map_sha256"], "record_url": record["record_url"],
                }
        return
    for kind in ("expected", "paths"):
        part = m["branch"] if kind == "expected" else m["branch"].get("paths")
        if not part:
            continue
        for i, row in enumerate(part["expected"], 1):
            if kind == "paths":
                keys = ("prime", "modulus")
                inputs = {k: part[k] for k in ("A", "straight", "turn")}
                name = "path"
            elif m["id"] == "DM-001":
                keys, inputs, name = ("constraint", "field"), {}, "rank"
            else:
                keys, inputs, name = ("move", "extra"), {}, "endpoint"
            inputs.update({k: row[k] for k in keys})
            yield {
                "case_id": f"{m['id']}-r{m['revision']}-{name}-{i}",
                "id": m["id"], "revision": m["revision"], "kind": name,
                "input_json": encoded(inputs),
                "observed_json": encoded({k: v for k, v in row.items() if k not in keys and k != "action"}),
                "reuse_action": row.get("action", "NOT_SCORED"),
                "scope": part["scope"], "map_sha256": record["map_sha256"],
                "record_url": record["record_url"],
            }


def dataset_card(records, cases, dataset=DATASET):
    tasks = "\n".join(f"- [{row['id']} r{row['revision']}: {row['task']}]({row['github']})"
                      for row in records)
    title = "DEO MAP: Mathematical Strategy Transitions"
    heading = "DEO MAP: What can you reuse when assumptions change?"
    notes = """For DM-003, read errors in B-ever, A-first order.
Divide frozen transfer errors by transfer_paths minus abstain. The direct read of both
flags covers all transfer paths."""
    if dataset == SINGLES["DM-001"]:
        title = "DEO MAP 001: Same Count, Different Rank"
        heading = "DEO MAP: Can equal candidate counts hide a loss of rank?"
        tasks += """

Keep three assignments. Can you still reuse a rank-three result? For v, b, u
modulo 3, fix c = v - b and a second readout d. Evaluate the rows (1, y, y^2)
with y = 27v using representatives v = 0, 1, 2. Each control checks all nine
(c, d) pairs. With d = v - u over the rationals, the three labels are distinct.
Change d to v + b or evaluate the original rows over F3 and the rank falls to one.
The assignment count alone misses both changes."""
        notes = "REUSE means rank three for these rows in the specified field only."
    elif dataset == SINGLES["DM-002"]:
        title = "DEO MAP 002: Same Endpoint, Different Histories"
        heading = "DEO MAP: Which hidden digit must a checkpoint retain?"
        tasks += """

The five one-step controls enumerate 729 upper unitriangular matrices modulo 9.
Observe a coset, then multiply on the right by e. Keeping the upper ternary
digit of the first coordinate makes the next observation unique; keeping the
second does not. Switching to left multiplication changes the answer again.

Three more controls compare two four-move loops modulo p^2 for p = 2, 3, 5.
Both return to the exact start. At p = 3 the straight loop admits three observed
histories per starting coset and the turning loop nine. The endpoint alone
does not tell you how many paths the checkpoint needs to distinguish."""
        notes = "REUSE concerns the next observation only. Path counts are not verdicts."
    elif dataset == SINGLES["DM-003"]:
        title = "DEO MAP 003: Checkpoint Memory for Late Questions"
        heading = "DEO MAP: What must a checkpoint remember?"
        tasks += """

Start at 2, add 1, 2 and 4 once each in any order modulo 8. You always finish
at 1. Did you ever visit 5 or 7? Was the first stop in {2, 3, 6, 7}?
All four answer pairs are possible. Without an order log, retaining either
answer chosen in advance takes one bit. A late choice requires two.

Try the 12 controls: six memory rules for each of two move sets. In the
three-move case replace +2 with +6 and freeze the original lookup table.
Two unseen endpoint/code keys affect five paths. Reading both stored flags
directly or removing the endpoint from the lookup recovers all 48 paths.
Scores come from synthetic enumeration, not a held-out model benchmark."""
    record_count = "1 row" if dataset in (SINGLES["DM-001"], SINGLES["DM-002"]) else f"{len(records)} rows"
    return f"""---
pretty_name: "{title}"
language:
- en
license: mit
tags:
- mathematics
- mathematical-reasoning
- counterexamples
- reproducible-research
- proof-reuse
configs:
- config_name: records
  default: true
  data_files:
  - split: test
    path: records.jsonl
- config_name: controls
  data_files:
  - split: test
    path: controls.jsonl
---

# {heading}

{tasks}

**records** ({record_count}) connects the source's origin, bottleneck and transition
to DEO's residual question, control, decision and untested forecast. Follow record_url
for the exact scope, conditions and forecast criteria. **controls** ({len(cases)} rows)
contains designed finite contrasts, not independent samples or model scores.

Join by id, revision and map_sha256. Parse input_json and observed_json as JSON objects.
REUSE and REOPEN refer only to the specified target. NOT_SCORED reports measurements
without turning them into a verdict. {notes} The test split includes answers.
These examples do not certify the source papers or predict real agent behavior.

```python
from datasets import load_dataset
for row in load_dataset("{dataset}", "controls", split="test"):
    print(row["case_id"], row["input_json"], row["observed_json"])
```

[GitHub and CPU replay]({GITHUB}) | [DEO Math Gauge](https://deomath.org/{HUB_REFERRAL})

{CREDIT} MIT covers the original DEO material only. Linked papers remain with their authors.
"""


def notebook(m, record, scripts, hub=HUB):
    cells = []

    def cell(kind, body):
        item = {"cell_type": kind, "id": f"cell-{len(cells):02d}",
                "metadata": {}, "source": body.strip() + "\n"}
        if kind == "code":
            item.update(outputs=[], execution_count=None)
        cells.append(item)

    def replay_source(name):
        source = (ROOT / "tools" / name).read_text(encoding="utf-8")
        return source.partition('if __name__ == "__main__":')[0].rstrip()

    b = m["branch"]
    cell("markdown", f"""# {record['task']}

**{m['id']} r{m['revision']} | {m['title']}**

{m['answer']}

**Source.** [{m['source']['title']}]({record['source']}) · {record['locator']}

{m['bottleneck']} {m['transition']}

**DEO question.** {m['residual']}

{b['setup']}

Run all cells on CPU, offline. The assertions compare with [the frozen record]({record['record_url']}).
{b['scope']}""")
    cell("code", replay_source(scripts[0]))
    first = "rows, count_errors, label_errors = replay()" if m["id"] == "DM-001" else "rows = replay()"
    cell("code", f"""{first}
assert rows == {b['expected']!r}
for row in rows:
    print(row)""")

    if m["id"] == "DM-001":
        cell("markdown", """## Change the field, not the number of assignments

Try replacing one label by a duplicate. Then compare the same rows over the
rationals and modulo 3. Which rank-three conclusion survives?""")
        cell("code", """labels = [0, 27, 54]
matrix = [(1, y, y*y) for y in labels]
for modulus in (None, 3):
    print("Field:", "Q" if modulus is None else "F3", "Rank:", rank3(matrix, modulus))
print("Mismatches across the fixed controls:", count_errors, "vs", label_errors)""")
    elif m["id"] == "DM-003":
        cell("markdown", """## Keep the bits, change the reader

For each possible order of +1, +2, +4 modulo 8, store two flags:
ever at 5 or 7 (including the start), and first stop at 2, 3, 6 or 7.
Replace +2 by +6. Which endpoint/code pairs are absent from the original table?
Count missing **paths**, not just keys. Then read the stored bits directly.
Try changing the replacement to +3. Keep the target questions fixed.""")
        cell("code", """from collections import Counter
replacement = 6
original = decoder(keyed(paths(BASE), "both"))
shifted = keyed(paths((1, 4, replacement)), "both")
missing = Counter(k for k, _ in shifted if k not in original)
print("Unseen keys and their multiplicities:", missing)
direct_correct = sum((code & 1, code >> 1) == truth for (_, code), truth in shifted)
print("Correct answer pairs from the two flags:", direct_correct, "/", len(shifted))""")
        if hub != HUB:
            cell("code", """print("Extra bits, short vs main:", rows['short']['min_bits'], rows['main']['min_bits'])
print("Frozen lookup coverage:", len(shifted) - sum(missing.values()), "/", len(shifted))
print("Code-only frozen table on the original +6 test:", rows['countercontrols']['flags_only'])""")
    else:
        paths = b["paths"]
        cell("markdown", f"""## Same endpoint, different histories

Compare **{paths['straight']}** with **{paths['turn']}** for A = {paths['A']}.
{paths['scope']} [Why prefix rank matters]({record['github'].replace('README.md','PATHS.md')}).""")
        # Both scripts use E, but one is a group element and the other a pair of moves.
        path_source = re.sub(r"\bE\b", "E_MOVE", replay_source(scripts[1]))
        cell("code", path_source.replace("def replay():", "def replay_paths():"))
        cell("code", f"""histories = replay_paths()
assert histories == {paths['expected']!r}
print("prime | endpoint | straight | turn | turn after keeping a")
for row in histories:
    print(row['prime'], row['final_only'], row['straight_paths'],
          row['turn_paths'], row['turn_paths_after_a'], sep="     | ")""")
        cell("markdown", """## Change what you ask the checkpoint to remember

Keep the upper digit of the first coordinate fixed at zero in the identity coset.
Try steps (1, 4), then (2, 4) on the same loop. A hidden distinction can appear
and disappear before the final observation.""")
        cell("code", """steps = (2, 4)
traces = [list(walk(h, TURN, 9)) for h in H if h[0] == 0]
outputs = {tuple(observe(trace[i-1]) for i in steps) for trace in traces}
print("Distinct requested histories:", len(outputs))
for output in sorted(outputs):
    print(output)""")

    cell("markdown", f"""## When to reopen the decision

{m['decision']['target']} {m['decision']['recheck']}

**Counterexample.** {b['alternative']}

[GitHub source]({record['github']}) · [Internal critique]({record['review_url']}) ·
[Hugging Face dataset]({hub}) · [Related task: changed proof assumptions]({record['related_task']}{KAGGLE_REFERRAL})

{CREDIT}

Record SHA-256: `{record['map_sha256']}`

{(ROOT / 'LICENSE').read_text(encoding='utf-8')}""")
    return {"nbformat": 4, "nbformat_minor": 5, "cells": cells,
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}}}


def build(single=""):
    require(not single or single in SINGLES, "unknown standalone edition")
    dataset = SINGLES.get(single, DATASET)
    check(require_review=True)
    require(git("rev-parse", "--is-shallow-repository") == "false", "need full Git history")
    records, cases, files = [], [], {}
    for entry in read(ROOT / "index.json")["records"]:
        key = entry["id"]
        if single and single != key:
            continue
        require(key in EDITIONS, f"no reviewed notebook adapter for {key}")
        title, scripts = EDITIONS[key]
        # A new paper should not force a new Kaggle version for every earlier paper.
        paths = [f"records/{key}", entry["review"], "LICENSE", *(f"tools/{s}" for s in scripts)]
        revision = git("log", "-1", "--format=%H", "--", *paths)
        require(re.fullmatch("[0-9a-f]{40}", revision) and not git("status", "--porcelain", "--", *paths),
                f"commit the reviewed inputs before building {key}")
        m = read(ROOT / entry["record"])
        record = descriptions(entry, m, revision)
        records.append(record)
        cases.extend(controls(m, record))
        slug = title.lower().replace(" ", "-")
        require(re.fullmatch("[a-z0-9-]{5,50}", slug), "invalid Kaggle slug")
        meta = {"id": f"solucience/{slug}", "title": title, "code_file": "replay.ipynb",
                "language": "python", "kernel_type": "notebook", "enable_gpu": False,
                "enable_tpu": False, "enable_internet": False, "is_private": False,
                "dataset_sources": [], "competition_sources": [], "kernel_sources": []}
        base = f"kaggle/{key}/"
        files[base + "kernel-metadata.json"] = encoded(meta) + "\n"
        hub = f"https://huggingface.co/datasets/{dataset}"
        files[base + "replay.ipynb"] = encoded(notebook(m, record, scripts, hub)) + "\n"

    require(records and (not single or len(records) == 1), "missing or ambiguous record")
    files["hf/README.md"] = dataset_card(records, cases, dataset)
    files["hf/LICENSE"] = (ROOT / "LICENSE").read_text(encoding="utf-8")
    files["hf/records.jsonl"] = lines(records)
    files["hf/controls.jsonl"] = lines(cases)
    return {key: value.encode("utf-8") for key, value in files.items()}


def write(files):
    for name, body in files.items():
        path = OUT / name
        require(path.resolve().is_relative_to(ROOT / "dist-public"), "unexpected output path")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    print(f"Built {len(files)} files under {OUT.name}/")


if __name__ == "__main__":
    write(build(os.getenv("DEO_RECORD", "")))
