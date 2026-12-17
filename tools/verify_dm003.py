"""Reconstruct each example in reverse and verify the forward reader."""
from collections import Counter, defaultdict
from itertools import permutations, product

import replay_dm003 as replay


def require(condition, message):
    if not condition:
        raise ValueError(message)


def backwards(moves):
    # Reconstruct from the fixed end; evaluate formal powers rather than the online masks.
    for end, order in product(range(8), permutations(moves)):
        path = [end]
        for step in reversed(order):
            path.insert(0, (path[0] - step) % 8)
        b = int(any((n % 2)**4 * (n // 4) for n in path))
        a = ((path[1] // 2) % 2)**4
        codes = dict(end=0, ever_B=b, first_A=a, order_14=int(order.index(1) < order.index(4)),
                     last_4=int(order[-1] == 4), both=b + 2*a)
        for mode, code in codes.items():
            require(replay.encode(path[0], order, mode) == (end, code), f"stream mismatch {path} {mode}")
        yield end, codes, (b, a)


def cross_check(sample, moves, transfer=None):
    rows = list(backwards(moves))
    require(len(rows) == sample["paths"] and list(moves) == sample["moves"], "wrong path set")
    by_end = [Counter(t for e, _, t in rows if e == x) for x in range(8)]
    require(sample["signatures_by_end"] == list(map(len, by_end)), "wrong answer counts")
    require(2**(sample["min_bits"]-1) < max(map(len, by_end)) <= 2**sample["min_bits"], "bit bound")
    if len(moves) == 3:
        require(set(by_end[1]) == set(product((0, 1), repeat=2)), "four-answer witness failed")

    def conflicts(groups):
        return sum((sum(c.values())**2 - sum(n*n for n in c.values())) // 2 for c in groups)

    require(conflicts(by_end) == sample["distinct_pairs"], "pair denominator")
    for row in sample["results"]:
        mode = row["memory"]
        groups = defaultdict(Counter)
        require(max(codes[mode] for _, codes, _ in rows).bit_length() == row["bits"], "wrong code width")
        for end, codes, truth in rows:
            groups[end, codes[mode]][truth] += 1
        require(conflicts(groups.values()) == row["merged"], "false merges")
        # Try both constant answers at each key for each question. Lexical tie-break is 0.
        def best(c, q):
            return min((sum(n for t, n in c.items() if t[q] != v), v) for v in (0, 1))
        for q in (0, 1):
            require(sum(best(c, q)[0] for c in groups.values()) == row["errors_B_A"][q], "errors")
        if transfer is not None:
            missing, wrong = 0, [0, 0]
            for end, codes, truth in transfer:
                c = groups.get((end, codes[mode]))
                if not c:
                    missing += 1
                    continue
                for q in (0, 1):
                    wrong[q] += int(best(c, q)[1] != truth[q])
            require((missing, wrong) == (row["abstain"], row["transfer_B_A"]), "transfer")


def verify(expected):
    require(expected["collision"] == dict(D=8, E=8, A=[0, 4, 0], B=[4, 0, 1]), "collision")
    cross_check(expected["short"], (1, 4))
    shifted = list(backwards((1, 4, 6)))
    cross_check(expected["main"], (1, 2, 4), shifted)
    both = next(r for r in expected["main"]["results"] if r["memory"] == "both")
    require(both["missing_keys"] == [{"end": 4, "code": 2, "paths": 2},
                                     {"end": 6, "code": 0, "paths": 3}], "unseen keys")
    require(all(replay.unpack(codes["both"]) == truth for _, codes, truth in shifted)
            and both["direct_B_A"] == [0, 0], "direct decoding")
    tests = expected["countercontrols"]
    require(tests["even_first_A"] == tests["last_two_order_14"] == [0, 0], "one-bit exceptions")
    require(tests["flags_only"] == dict(keys=4, covered=48, errors_B_A=[0, 0]), "flags-only reader")
    require(tests["terminal_one_bit"] == dict(min_merged=13, min_sum_errors=7), "terminal oracle")
