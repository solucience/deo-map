"""Negative controls are made in memory or in a disposable copy, never in the record."""

from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
from itertools import combinations, product
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from check import ROOT, check, check_record, check_review, read, render
from replay_dm001 import rank3, replay
import replay_dm002 as dm2
import replay_dm003 as dm3
import replay_paths_dm002 as paths


def copy_edition(root):
    for name in ("records", "critiques", "tools"):
        shutil.copytree(ROOT / name, root / name, ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("index.json", "FORMAT.md"):
        shutil.copy(ROOT / name, root)


class LateQueryTests(unittest.TestCase):
    def test_witness_and_order_exception(self):
        at_one = [(o, t) for start, o, t in dm3.paths(dm3.BASE) if start == 2]
        self.assertEqual({t for _, t in at_one}, set(product((0, 1), repeat=2)))
        self.assertEqual({dm3.encode(2, o, "end") for o, _ in at_one}, {(1, 0)})
        for order, truth in at_one:
            self.assertEqual(dm3.unpack(dm3.encode(2, order, "both")[1]), truth)
        for x, order, _ in dm3.paths(dm3.SHORT):
            self.assertEqual(dm3.encode(x, order, "order_14"), dm3.encode(x, order, "last_4"))

    def test_different_objectives_and_denominators(self):
        expected = dm3.replay()
        short, main = expected["short"], expected["main"]
        self.assertEqual((short["min_bits"], main["min_bits"]), (1, 2))
        self.assertEqual((main["paths"], main["distinct_pairs"]), (48, 80))
        rows = {r["memory"]: r for r in main["results"]}
        self.assertLess(rows["first_A"]["merged"], rows["order_14"]["merged"])
        self.assertGreater(rows["first_A"]["errors_B_A"][0], rows["order_14"]["errors_B_A"][0])
        both = rows["both"]
        self.assertEqual((len(both["missing_keys"]), both["abstain"]), (2, 5))
        self.assertEqual(both["direct_B_A"], [0, 0])
        self.assertEqual(dm3.decoder([(0, (1, 0)), (0, (0, 1))]), {0: (0, 0)})

    def test_unsupported_claim_or_drift(self):
        record = read(ROOT / "records/DM-003/map.json")
        record["branch"]["expected"]["main"]["min_bits"] = 1
        with self.assertRaisesRegex(ValueError, "reported controls"):
            check_record(record)
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            root = Path(tmp)
            copy_edition(root)
            path = root / "tools/verify_dm003.py"
            path.write_bytes(path.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "stale review"):
                check(root, require_review=True)


class RecordTests(unittest.TestCase):
    def setUp(self):
        p = ROOT / "records" / "DM-001" / "map.json"
        self.m = read(p)
        self.digest = sha256(p.read_bytes()).hexdigest()
        self.review = read(ROOT / "critiques" / "DM-001.json")

    def test_complete_edition(self):
        self.assertEqual(self.review["status"], "PASS")
        self.assertEqual(read(ROOT / "critiques" / "DM-002.json")["status"], "PASS")
        with redirect_stdout(StringIO()):
            check()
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
            copy_edition(root)
            path = root / "critiques" / "DM-001.json"
            for state in ("PENDING", "REVISE", "BLOCK"):
                path.write_text(json.dumps({**self.review, "status": state}), encoding="utf-8")
                check(root)
                with self.assertRaisesRegex(ValueError, "hold"):
                    check(root, require_review=True)
            (root / "records" / "DM-001" / "README.md").write_text("wrong card", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "stale card"):
                check(root)


class PathTests(unittest.TestCase):
    def test_loop_controls(self):
        for p in (2, 3, 5):
            with self.subTest(prime=p):
                self.assertEqual(paths.measure(p), (p**4, 1, p, p*p, p))

    def test_identical_endpoints_distinct_histories(self):
        def observe_path(g):
            return [dm2.OBSERVED[x] for x in paths.walk(g, paths.TURN, 9)]
        first, second = observe_path((0, 0, 0)), observe_path((0, 3, 0))
        self.assertEqual(first[0], second[0])
        self.assertNotEqual(first[1], second[1])
        self.assertEqual(first[-1], second[-1])

    def test_selected_steps_change_which_label_suffices(self):
        traces = [tuple(dm2.OBSERVED[g] for g in paths.walk(h, paths.TURN, 9))
                  for h in dm2.H if h[0] == 0]
        self.assertEqual(len({(t[0], t[3]) for t in traces}), 1)
        self.assertEqual(len({(t[1], t[3]) for t in traces}), 3)

    def test_all_four_move_words_and_observation_times(self):
        # Independent replay at p=3: enumerate H directly, and use the original
        # multiplication and coset labels instead of the extension's walk().
        alphabet = ((1, 0), (-1, 0), (0, 1), (0, -1))
        for moves in product(alphabet, repeat=4):
            rows = []
            x = y = 0
            states = list(dm2.H)
            snapshots = []
            for dx, dy in moves:
                x, y = (x + dx) % 3, (y + dy) % 3
                rows.append((y, -x))
                states = [dm2.multiply(g, (dx, dy, 0)) for g in states]
                snapshots.append([dm2.OBSERVED[g] for g in states])
            for n in range(1, 5):
                for times in combinations(range(4), n):
                    vectors = [rows[i] for i in times]
                    independent = any((a*d - b*c) % 3 for (a, b), (c, d) in combinations(vectors, 2))
                    rank = 2 if independent else int(any(a or b for a, b in vectors))
                    outputs = set(zip(*(snapshots[i] for i in times)))
                    self.assertEqual(len(outputs), 3**rank, (moves, times))

    def test_false_path_report(self):
        m = read(ROOT / "records" / "DM-002" / "map.json")
        m["branch"]["paths"]["expected"][1]["turn_paths"] = 1
        with self.assertRaisesRegex(ValueError, "reported paths"):
            check_record(m)


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.m = read(ROOT / "records" / "DM-002" / "map.json")

    def test_independent_normalization(self):
        # Pick a and b in 0..2 by right multiplication in H; z shifts by a*delta_b.
        self.assertEqual(len(dm2.OBSERVED), 729)
        self.assertEqual(len(set(dm2.OBSERVED.values())), 81)
        for (a, b, z), label in dm2.OBSERVED.items():
            self.assertEqual(label, (a % 3, b % 3, (z - a * (b - b % 3)) % 9))

    def test_identity_witness_and_order(self):
        for a in (0, 3, 6):
            g = (a, 0, 0)
            self.assertEqual(dm2.observe(g), (0, 0, 0))
            self.assertEqual(dm2.observe(dm2.multiply(g, dm2.E)), (0, 1, a))
            self.assertEqual(dm2.observe(dm2.multiply(dm2.E, g)), (0, 1, 0))

    def test_equal_memory_different_branching(self):
        for digit, width in (("a", 1), ("b", 3)):
            groups = dm2.transitions("right", dm2.E, digit)
            self.assertEqual(len(groups), 243)
            self.assertEqual({len(c) for c in groups.values()}, {width})
            self.assertEqual({sum(c.values()) for c in groups.values()}, {3})

    def test_all_powers_of_e(self):
        for t in range(9):
            for side in ("left", "right"):
                groups = dm2.transitions(side, (0, t, 0), "none")
                self.assertEqual(len(groups), 81)
                self.assertEqual({len(c) for c in groups.values()},
                                 {3 if side == "right" and t % 3 else 1})

    def test_false_reuse_and_memory_swap(self):
        for field, change in (("extra", "a"), ("next_per_key", 1), ("action", "REUSE")):
            invalid = deepcopy(self.m)
            invalid["branch"]["expected"][3][field] = change
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "reported controls"):
                check_record(invalid)

    def test_cross_record_source_swap(self):
        self.m["source"] = read(ROOT / "records" / "DM-001" / "map.json")["source"]
        with self.assertRaisesRegex(ValueError, "pinned edition"):
            check_record(self.m)

    def test_review_covers_path_argument_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            root = Path(tmp)
            copy_edition(root)
            for name in ("records/DM-002/PATHS.md", "tools/replay_paths_dm002.py"):
                path = root / name
                original = path.read_bytes()
                path.write_bytes(original + b"\n")
                with self.subTest(file=name), self.assertRaisesRegex(ValueError, "stale review"):
                    check(root, require_review=True)
                path.write_bytes(original)
            review = root / "critiques" / "DM-002.json"
            data = read(review)
            del data["reviewed_files_sha256"]["records/DM-002/METHOD.md"]
            review.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "incomplete DM-002 review"):
                check(root, require_review=True)

    def test_review_gate_for_second_record(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            root = Path(tmp)
            copy_edition(root)
            path = root / "critiques" / "DM-002.json"
            path.write_text(json.dumps({**read(path), "status": "PENDING"}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "hold"):
                check(root, require_review=True)
            # Even if text and JSON agree, an old review cannot follow an edit.
            card = root / "records" / "DM-002"
            changed = {**self.m, "answer": "Changed without review"}
            (card / "map.json").write_text(json.dumps(changed), encoding="utf-8")
            (card / "README.md").write_text(render(changed), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "stale review"):
                check(root)


if __name__ == "__main__":
    unittest.main()
