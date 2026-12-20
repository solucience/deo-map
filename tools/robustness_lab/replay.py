"""Replay the DEO Robustness Lab public aggregate tables with Python 3.9+."""
import json
from pathlib import Path


def check(condition, message):
    if not condition:
        raise ValueError(message)


def replay(runs, pilot):
    by_id = {r["source"]: r for r in runs}
    check(len(runs) == len(by_id) == 8 and len(pilot) == 1, "Unexpected table size")
    check({k: v["submission_id"] for k, v in by_id.items()} == {
        "E06": 1024796, "E07": 1027516, "E17": 1027581, "E08": 1027683,
        "E09": 1027616, "E11": 1027702, "E12": 1027693, "E10": 1027707,
    }, "Submission mismatch")
    for row in runs + pilot:
        check(row["github_revision"] == "597d6aac6c0972362d399bbb2a32e23b0ab4fe87"
              and row["evidence_sha256"] == "7d0770f3dc53a99c76fa9a7e8bfe901d5627eef69903d3cefee31740ba41a64b",
              "Mixed source versions")
    for key, row in by_id.items():
        expected = ("SMALL", 14) if key == "E10" else ("MAIN", 21)
        check((row["track"], row["total"]) == expected, "Do not pool tracks")

    v04 = by_id["E06"]
    check((v04["correct"], v04["local_checks"], v04["explicit_links"], v04["changes"])
          == (14, 24, 0, 0), "V04 counts")
    for key in ("E07", "E17", "E08"):
        r = by_id[key]
        check((r["gpu_cases"], r["complete_contrasts"], r["correct"], r["changes"])
              == (7, 1, 14, 0), "GPU comparison")
    first, last = by_id["E07"], by_id["E08"]
    tokens = last["generated_tokens"] - first["generated_tokens"]
    seconds = round(last["elapsed_seconds"] - first["elapsed_seconds"], 1)
    check((tokens, seconds) == (27366, 436.6), "Budget delta")

    for key in ("E09", "E11", "E12"):
        r = by_id[key]
        check(r["corrections"] + r["damage"] == r["changes"], "Changed cases")
        check(v04["correct"] + r["corrections"] - r["damage"] == r["correct"], "Net gain")
    active = by_id["E12"]
    check((active["corrections"], active["damage"]) == (2, 5), "MaxDrop")
    small = by_id["E10"]
    check(small["unsupported"] + small["blocked_before_forward"] == 14
          and small["gpu_cases"] == 0 and small["correct"] == 9, "V33 routing")
    p = pilot[0]
    check(p["reference_rows"] + p["calibration_rows"] + p["evaluation_rows"] == p["pilot_rows"] == 107,
          "Pilot split")
    check(p["source"] == "E15" and p["status"] == "REAL_GPU_PENDING"
          and p["real_gpu_calls_at_preparation"] == 0 and p["cpu_tests_passed"] == 30
          and p["development_exposed"] is True and p["refit_balanced_accuracy"] == 0.5
          and (p["refit_correct"], p["refit_total"]) == (11, 18), "Pilot scope")
    return {"status": "PASS_LAB_REPLAY", "archived_runs": len(runs), "extra_tokens": tokens,
            "extra_seconds": seconds, "maxdrop_net": active["corrections"] - active["damage"],
            "pilot": p["status"]}


if __name__ == "__main__":
    def read(name):
        path = Path(__file__).with_name(name + ".jsonl")
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    print(json.dumps(replay(read("runs"), read("pilot")), sort_keys=True))
