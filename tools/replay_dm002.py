"""DM-002: exhaustive one-step checks in UT_3(Z/9Z), not an abc proof check."""

from collections import Counter, defaultdict
from itertools import product

STATES = tuple(product(range(9), repeat=3))
H = tuple((3*r, 3*s, 0) for r, s in product(range(3), repeat=2))
E = (0, 1, 0)


def multiply(g, h):
    a, b, z = g
    x, y, w = h
    return ((a + x) % 9, (b + y) % 9, (z + w + a*y) % 9)


def observe(g):
    # A canonical label for the set gH, not the paper's Witt normal form.
    return min(multiply(g, h) for h in H)


OBSERVED = {g: observe(g) for g in STATES}


def transitions(side, step, extra):
    if side not in ("left", "right") or extra not in ("none", "a", "b"):
        raise ValueError("unsupported side or memory")
    groups = defaultdict(Counter)
    for g in STATES:
        digit = None if extra == "none" else g[0 if extra == "a" else 1] // 3
        key = (OBSERVED[g], digit)
        after = multiply(g, step) if side == "right" else multiply(step, g)
        # Score only the next coset. Never require recovery of the hidden state.
        groups[key][OBSERVED[after]] += 1
    return groups


def replay():
    rows = []
    for name, side, step, extra in (
        ("g e", "right", E, "none"),
        ("e g", "left", E, "none"),
        ("g e", "right", E, "a"),
        ("g e", "right", E, "b"),
        ("g e³", "right", multiply(multiply(E, E), E), "none"),
    ):
        groups = transitions(side, step, extra)
        # Conjugation by e^t changes the hidden central term by 3*r*t.
        reuse = side == "left" or step[1] % 3 == 0 or extra == "a"
        size = 9 if extra == "none" else 3
        widths = {len(outputs) for outputs in groups.values()}
        if len(groups) * size != len(STATES) or widths != {1 if reuse else 3}:
            raise ValueError(f"unexpected branching: {name}, {extra}")
        width = widths.pop()
        if any(set(counts.values()) != {size // width} for counts in groups.values()):
            raise ValueError(f"unbalanced outcomes: {name}, {extra}")
        rows.append(dict(move=name, extra=extra, keys=len(groups), next_per_key=width,
                         action="REUSE" if reuse else "REOPEN"))
    return rows
