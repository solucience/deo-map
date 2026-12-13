"""Negative controls are made in memory or in a disposable copy, never in the record."""

from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from check import ROOT, check, check_record, check_review, read
from replay_dm001 import rank3, replay


class RecordTests(unittest.TestCase):
    def setUp(self):
        p = ROOT / "records" / "DM-001" / "map.json"
        self.m = read(p)
        self.digest = sha256(p.read_bytes()).hexdigest()
        self.review = read(ROOT / "critiques" / "DM-001.json")

    def test_complete_edition(self):
        with redirect_stdout(StringIO()):
            check(require_review=True)

    def test_all_controls(self):
        rows, count_errors, scoped_errors = replay()
        self.assertEqual([r["rank"] for r in rows], [3, 1, 1])
        self.assertEqual((count_errors, scoped_errors), (18, 0))

    def test_rank_oracle_including_partial_collapse(self):
        rows = [(1, y, y*y) for y in (0, 27, 54)]
        self.assertEqual(rank3(rows), 3)
        self.assertEqual(rank3(rows, 3), 1)
        self.assertEqual(rank3([rows[0], rows[0], rows[2]]), 2)

    def test_each_claim_is_required(self):
        for name in ("origin", "bottleneck", "transition", "residual"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                check_record({**self.m, name: " "})
        for section, name in (("branch", "alternative"), ("decision", "recheck"),
                              ("prediction", "miss"), ("prediction", "unobserved")):
            broken = deepcopy(self.m)
            del broken[section][name]
            with self.subTest(name=name), self.assertRaises(ValueError):
                check_record(broken)

    def test_unpinned_source(self):
        self.m["source"]["url"] = "https://github.com/openai/math/blob/main/main.tex"
        with self.assertRaises(ValueError):
            check_record(self.m)

    def test_false_reuse_and_bad_rank(self):
        for key, wrong in (("action", "REUSE"), ("rank", 3), ("rank", True)):
            self.m["branch"]["expected"][1][key] = wrong
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_record(self.m)
            self.m["branch"]["expected"][1][key] = {"action": "REOPEN", "rank": 1}[key]

    def test_prediction_is_not_a_result(self):
        self.m["prediction"]["status"] = "CONFIRMED"
        with self.assertRaises(ValueError):
            check_record(self.m)

    def test_review_is_bound_to_bytes(self):
        with self.assertRaisesRegex(ValueError, "stale"):
            check_review(self.review, "0"*64, self.m)
        self.review["reviewed_sha256"] = "f"*64
        with self.assertRaisesRegex(ValueError, "second-pass"):
            check_review(self.review, self.digest, self.m)

    def test_open_objection_blocks_pass(self):
        self.review["findings"][0]["state"] = "OPEN"
        with self.assertRaisesRegex(ValueError, "unresolved"):
            check_review(self.review, self.digest, self.m)

    def test_review_gate_and_render_drift(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            root = Path(tmp)
            shutil.copy(ROOT / "index.json", root)
            shutil.copy(ROOT / "FORMAT.md", root)
            shutil.copytree(ROOT / "records", root / "records")
            shutil.copytree(ROOT / "critiques", root / "critiques")
            path = root / "critiques" / "DM-001.json"
            for state in ("PENDING", "REVISE", "BLOCK"):
                path.write_text(json.dumps({**self.review, "status": state}), encoding="utf-8")
                check(root)
                with self.assertRaisesRegex(ValueError, "hold"):
                    check(root, require_review=True)
            (root / "records" / "DM-001" / "README.md").write_text("wrong card", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "stale card"):
                check(root)


if __name__ == "__main__":
    unittest.main()
