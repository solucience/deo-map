"""Run locally before publishing; never execute a notebook that differs from the build."""
import io
import json
import subprocess
import sys
from contextlib import redirect_stdout
from copy import deepcopy
from pathlib import Path

import nbformat
import yaml

from build_lab import HF_SITE, KAGGLE_SITE, LEDGER, build, require
from replay import replay


def cells(notebook):
    return [(c["cell_type"], "".join(c["source"]).replace("\r\n", "\n").rstrip())
            for c in notebook["cells"]]


def test_tables(data):
    rows = [json.loads(row) for row in data["runs.jsonl"].splitlines()]
    pilot = [json.loads(row) for row in data["pilot.jsonl"].splitlines()]
    result = replay(rows, pilot)
    require(result["status"] == "PASS_LAB_REPLAY", "Unexpected replay result")
    for key, field, value in (("E06", "explicit_links", 1), ("E07", "complete_contrasts", 3),
                              ("E12", "damage", 4), ("E10", "track", "MAIN"),
                              ("E15", "real_gpu_calls_at_preparation", 1)):
        bad = deepcopy(rows + pilot)
        next(r for r in bad if r["source"] == key)[field] = value
        try:
            replay(bad[:-1], bad[-1:])
        except ValueError:
            continue
        raise ValueError(f"Failed to reject changed {field}")
    return result


def test_notebook(local, received):
    require(cells(local) == cells(received), "Notebook content mismatch")
    nbformat.validate(local)
    scope = {}
    with redirect_stdout(io.StringIO()) as out:
        for kind, text in cells(local):
            if kind == "code":
                exec(compile(text, "<reviewed-notebook>", "exec"), scope)
    require(scope["result"]["maxdrop_net"] == -3 and "Minimum repairs for a net gain: 4" in out.getvalue(),
            "Notebook did not reproduce the comparison")
    print("PASS_NOTEBOOK", len(cells(local)), "cells; 4 repairs needed for a net gain")


def test_build(source, output):
    files = build(source)
    for name, contents in files.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents)
    require({p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()} == set(files),
            "Unexpected files in edition")
    card = yaml.safe_load(files["hf/README.md"].decode().split("---", 2)[1])
    require([c["config_name"] for c in card["configs"]] == ["runs", "pilot"], "Missing data configs")
    tables = {k[3:]: v for k, v in files.items() if k.startswith("hf/")}
    result = test_tables(tables)
    require(json.loads(subprocess.check_output([sys.executable, "-I", "-B", str(output / "hf/replay.py")]))
            == result, "Offline table replay")
    baseline = json.loads(subprocess.check_output([sys.executable, "-I", "-B",
                          str((source / LEDGER).with_name("verify_evidence.py"))]))
    require(baseline["status"] == "PASS_AGGREGATE_CONSISTENCY" and
            baseline["gpu_token_delta"] == result["extra_tokens"] and
            baseline["gpu_elapsed_delta_seconds"] == result["extra_seconds"], "Baseline mismatch")
    notebook = json.loads(files["kaggle/replay.ipynb"])
    require(files["hf/README.md"].count(HF_SITE.encode()) == 1, "Missing Hub attribution")
    require([kind for kind, body in cells(notebook) if KAGGLE_SITE in body] == ["markdown"],
            "Missing Kaggle markdown attribution")
    test_notebook(notebook, notebook)
    print("5 negative controls rejected;", result)


if __name__ == "__main__":
    test_build(Path(sys.argv[1]), Path(sys.argv[2]))
