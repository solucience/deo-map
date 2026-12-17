"""Independent finite replay for DEO MAP weekly examples. Python 3.10+."""

from itertools import combinations, product
import json
from pathlib import Path


def rank(values, p, k):
    rows = [[1, y, pow(y, k, p)] for y in values]
    pivot = 0
    for col in range(3):
        i = next((j for j in range(pivot, 3) if rows[j][col] % p), None)
        if i is None:
            continue
        rows[pivot], rows[i] = rows[i], rows[pivot]
        inv = pow(rows[pivot][col], -1, p)
        for j in range(pivot + 1, 3):
            factor = rows[j][col] * inv
            rows[j] = [(a - factor * b) % p for a, b in zip(rows[j], rows[pivot])]
        pivot += 1
    return pivot


def columns(prime, power):
    triples = list(combinations(range(prime), 3))
    reopen, keep = [], []
    for t in triples:
        after = rank(t, prime, power)
        if rank(t, prime, 2) != 3 or after not in (2, 3):
            raise ValueError("unexpected rank")
        (reopen if after == 2 else keep).append(list(t))
    return dict(counts=[len(triples), len(reopen)], control=keep[0], reopen=reopen)


def moves(first, alternative):
    def mul(g, h):
        a, b, z = g
        x, y, w = h
        return (a+x) % 9, (b+y) % 9, (z+w+a*y) % 9

    def observe(g):
        return frozenset(mul(g, (r, s, 0)) for r, s in product(range(0, 9, 3), repeat=2))

    groups = {observe(g) for g in product(range(9), repeat=3)}
    if len(groups) != 81:
        raise ValueError("unexpected coset count")
    counts = set()
    for group in groups:
        def labels(*queries):
            return len({tuple(observe(mul(g, (*q, 0))) for q in queries) for g in group})
        counts.add((labels(first), labels(first, first), labels(first, alternative)))
    if len(counts) != 1:
        raise ValueError("different costs across cosets")
    return dict(counts=list(counts.pop()))


if __name__ == "__main__":
    data = json.loads(Path(__file__).with_name("example.json").read_text(encoding="utf-8"))
    method = {"DM-001": columns, "DM-002": moves}[data.pop("record")]
    actual = method(**data.pop("input"))
    if data != actual:
        raise SystemExit("FAIL: mismatch with example.json")
    print("REPLAY OK", actual["counts"])
