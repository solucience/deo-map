"""Build the public, offline Robustness Lab editions from a fixed GitHub release."""
import json
from hashlib import sha256
from pathlib import Path

REV = "597d6aac6c0972362d399bbb2a32e23b0ab4fe87"
REPO = "solucience/deo-robustness-lab"
DATASET = "SOLUCIENCE/deo-robustness-lab"
HUB = f"https://huggingface.co/datasets/{DATASET}"
TITLE = "DEO Robustness Lab AIMO INTERP Evidence Replay"
SLUG = "solucience/" + TITLE.lower().replace(" ", "-")
SOURCE = f"https://github.com/{REPO}/blob/{REV}"
LEDGER = "research/aimo-interp/postmortem/evidence.json"
LEDGER_HASH = "7d0770f3dc53a99c76fa9a7e8bfe901d5627eef69903d3cefee31740ba41a64b"
MANIFEST_HASH = "4a06f4c85e453711c4fb94c625f29fa322cd3ab821105b0ac404b511dbe3be1c"
SITE = "https://deomath.org/research/scope-trace-v04#robustness-lab"
HF_SITE = SITE.replace("#", "?utm_source=huggingface#")
KAGGLE_SITE = SITE.replace("#", "?utm_source=kaggle#")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


def reviewed(root):
    manifest = (root / "PUBLIC_MANIFEST_SHA256.json").read_bytes()
    require(sha256(manifest).hexdigest() == MANIFEST_HASH, "Unexpected source manifest")
    hashes = json.loads(manifest)["files"]
    for name in (LEDGER, "research/aimo-interp/postmortem/verify_evidence.py", "LICENSE", "experiments/v33-four-model/validation-summary.json"):
        require(sha256((root / name).read_bytes()).hexdigest() == hashes[name], name)
    require(hashes[LEDGER] == LEDGER_HASH, "Unreviewed evidence revision")
    evidence = json.loads((root / LEDGER).read_bytes())
    summary = json.loads((root / "experiments/v33-four-model/validation-summary.json").read_bytes())
    require(evidence["next_experiment"] == summary, "Pilot status differs from E15")
    return evidence


def tables(evidence):
    own = evidence["own_validation"]
    attribution = {"github_revision": REV, "evidence_sha256": LEDGER_HASH}
    runs = []

    def record(row, name, changes, **values):
        runs.append(dict(attribution, source=row["source"], submission_id=row["id"], run=name,
                         track=row.get("track", "MAIN"), correct=row["correct"], total=row["total"],
                         changes=changes, **{key: values.get(key) for key in (
                             "local_checks", "explicit_links", "gpu_cases", "complete_contrasts",
                             "generated_tokens", "elapsed_seconds", "corrections", "damage",
                             "unsupported", "blocked_before_forward")}))

    v = own["v04"]
    record(v, "SCOPE TRACE V04", v["cpu_changes"], local_checks=v["local_verified"],
           explicit_links=v["explicit_use_links"])
    for row, name in zip(own["gpu_main"], ["CUDA Ready V04.1", "Ready Separate V05", "Completion 16K V06"], strict=True):
        record(row, name, row["changed"], gpu_cases=row["gpu_cases"],
               complete_contrasts=row["full_contrasts"], generated_tokens=row["generated_tokens"],
               elapsed_seconds=row["elapsed_seconds"])
    for row, name in zip(own["active_cpu_main"], ["Joint CPU V04", "Supported Linear V05", "Residual MaxDrop"], strict=True):
        record(row, name, row["changed"], corrections=row["corrections"], damage=row["damage"])
    v = own["v33"]
    record(v, "V33 SMALL", None, gpu_cases=v["gpu_forward"], unsupported=v["unsupported"],
           blocked_before_forward=v["children_started"])
    return {"runs": runs, "pilot": [dict(attribution, **evidence["next_experiment"])]}


def card():
    return f"""---
pretty_name: DEO Robustness Lab - AIMO INTERP evidence and decisions
language:
- en
license: other
license_name: deo-research-terms
license_link: {SOURCE}/README.md
tags:
- mathematical-reasoning
- interpretability
- robustness
- evaluation
- reproducible-research
configs:
- config_name: runs
  default: true
  data_files:
  - split: validation
    path: runs.jsonl
- config_name: pilot
  data_files:
  - split: pilot
    path: pilot.jsonl
---

# DEO Robustness Lab: when does evidence change a decision?

SCOPE TRACE V04 checked **24 local claims**. Its reader detected **zero explicit links**
to later use. **0 of 21 decisions changed** from the CPU baseline. These count
different things. Undetected use is not evidence of non-use.

This Dynamic Equilibrium Operation (DEO) dataset summarizes Solucience's own
AIMO Interpretability Challenge experiments. No problems, model transcripts,
individual labels, private reviews or third-party weights are included.

## Read the tables

- **runs**: eight archived public validation submissions, not eight independent
  samples. Seven MAIN submissions use 21 pairs each; one SMALL submission uses
  14. Do not pool tracks, sum repeated test sets or compare to the hidden leaderboard.
- **pilot**: a separate four-model follow-up design and CPU checks, not a ninth score.
  107 planned rows, 30 CPU checks passed, zero real GPU calls at preparation.
  The 43/43 baseline saw development examples. The 11/18 CPU refit predicted
  true for all evaluation rows (balanced accuracy 0.5).
- Null means unreported or inapplicable, not zero. Changes are relative to the
  MAIN CPU baseline. Corrections and damage were inferred for the three active
  CPU variants assuming fixed labels and aligned changes. GPU counts denote
  observed cases, not model quality. Compare E07 and E08: two fresh generations,
  not a causal estimate from one trajectory.

## Recheck

```python
from datasets import load_dataset
runs = load_dataset("{DATASET}", "runs", split="validation")
print([(row["run"], row["correct"], row["total"]) for row in runs])
```

For a standard-library replay, read the two JSONL files using [the checks](replay.py).
Run `python replay.py` alongside them. Expect `PASS_LAB_REPLAY`, 27,366 extra tokens,
436.6 extra seconds and 2 corrections against 5 losses for MaxDrop.
The checks do not replay historical inference. For the original aggregate audit,
run `python research/aimo-interp/postmortem/verify_evidence.py` in the pinned repository.

[Research report]({SOURCE}/research/aimo-interp/postmortem/README.md) |
[한국어 보고서]({SOURCE}/research/aimo-interp/postmortem/README_KR.md) |
[Research trajectory]({SOURCE}/RESEARCH_TRAJECTORY.md) |
[Evidence]({SOURCE}/{LEDGER}) |
[Apply a bounded arithmetic check at DEOMATH.ORG]({HF_SITE})

GitHub source: `{REV}`. Evidence SHA-256: `{LEDGER_HASH}`.
The MIT license in LICENSE covers replay code and its usage instructions only.
Rights to the research text and evidence compilation remain with their authors.
ChatGPT and OpenAI Codex assisted the research and writing. Independent of the organizers.
"""


def notebook(data, code, license_text):
    cells = []

    def add(kind, body):
        cell = dict(cell_type=kind, metadata={}, id=f"lab-{len(cells):02d}", source=body.strip() + "\n")
        if kind == "code":
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)

    add("markdown", f"""# When do more observations change the answer?

**DEO Robustness Lab | AIMO INTERP** · [GitHub study]({SOURCE}/research/aimo-interp/postmortem/README.md) · [Hugging Face tables]({HUB})

What separates a checked claim, a detected use and a corrected prediction?
Run all cells on CPU without downloads. These are archived public validation summaries,
not hidden scores or new model executions. The pilot is a separate plan.
ChatGPT and OpenAI Codex assisted with research and writing.""")
    add("markdown", "## 1. Inspect the eight runs\nThe embedded rows match the Hugging Face edition. Null is not zero. Each MAIN run reuses 21 cases; SMALL uses a different set.")
    add("code", "import json\n" + "\n".join(f"{k} = json.loads({encode(v)!r})" for k, v in data.items()) +
        '\nby_id = {r["source"]: r for r in runs}\nfor r in runs:\n    print(r["track"], r["run"], r["correct"], "/", r["total"])')
    add("markdown", "## 2. Recompute the contrasts\nV04 checked 24 local claims but detected no downstream links. Zero changes does not prove that the model ignored the evidence. V04.1 and V06 are separate generations, not a controlled token extension.")
    add("code", code.split('if __name__ == "__main__":')[0] +
        'result = replay(runs, pilot)\nprint(result)\nprint("Complete contrasts:", by_id["E07"]["complete_contrasts"], "to", by_id["E08"]["complete_contrasts"])')
    add("markdown", """## 3. How many corrections would justify seven overrides?

Assume fixed labels and binary decisions. Each changed prediction either repairs a mistake or breaks a correct answer.
The MaxDrop reconstruction has two repairs and five losses. Move the hypothetical repair count to 4.
Does this beat 14/21? This is a sensitivity check, not a newly observed score.""")
    add("code", '''changed = by_id["E12"]["changes"]
baseline = by_id["E06"]["correct"]
repairs = 2  # Try 4, holding the number of overrides fixed.
check(0 <= repairs <= changed, "Repairs must be among the overrides")
losses = changed - repairs
print("Hypothetical correct:", baseline + repairs - losses, "of", by_id["E06"]["total"])
print("Minimum repairs for a net gain:", changed // 2 + 1)
print("Four-model follow-up:", pilot[0]["status"], "(CPU protocol checks only)")''')
    add("markdown", f"""## What to reuse

The validation counts do not measure the accuracy of a downstream-use detector.
Track corrections **and** damage on held-out cases. No historical GPU run was reproduced.

[Research trajectory]({SOURCE}/RESEARCH_TRAJECTORY.md) · [한국어 회고]({SOURCE}/research/aimo-interp/postmortem/README_KR.md) · [Check your own integer totals with DEO Math]({KAGGLE_SITE})

Source revision: `{REV}`

Evidence SHA-256: `{LEDGER_HASH}`

Original verification code and instructions only. Research texts and evidence compilation retain their authors' rights.

{license_text}""")
    return {"nbformat": 4, "nbformat_minor": 5, "cells": cells,
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}}}


def build(root):
    data = tables(reviewed(root))
    code = Path(__file__).with_name("replay.py").read_text(encoding="utf-8")
    license_text = (root / "LICENSE").read_text(encoding="utf-8")
    hub = {f"{k}.jsonl": "".join(encode(row) + "\n" for row in rows) for k, rows in data.items()}
    hub.update({"README.md": card(), "LICENSE": license_text, "replay.py": code})
    meta = {"id": SLUG, "title": TITLE, "code_file": "replay.ipynb", "language": "python",
            "kernel_type": "notebook", "enable_gpu": False, "enable_tpu": False,
            "enable_internet": False, "is_private": False, "dataset_sources": [],
            "competition_sources": [], "kernel_sources": []}
    files = {"hf/" + name: text.encode() for name, text in hub.items()}
    files["kaggle/replay.ipynb"] = (encode(notebook(data, code, license_text)) + "\n").encode()
    files["kaggle/kernel-metadata.json"] = (encode(meta) + "\n").encode()
    return files
