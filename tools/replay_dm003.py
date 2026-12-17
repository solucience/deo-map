"""DM-003: what must a checkpoint retain when the question is chosen later?"""
import argparse
from collections import Counter, defaultdict
from itertools import combinations, permutations, product
import json
from statistics import median
from timeit import repeat

SHORT = (1, 4)
BASE = (1, 2, 4)
TRANSFER = (1, 4, 6)
BITS = {"end": 0, "ever_B": 1, "first_A": 1, "order_14": 1, "last_4": 1, "both": 2}


def first_collision():
    # Formal monomials, before evaluation on binary coordinates.
    for degree in range(9):
        by_energy = {}
        for z, y in product(range(degree // 4 + 1), range(degree // 2 + 1)):
            x = degree - 2*y - 4*z
            if x < 0:
                continue
            energy = 2*y + 8*z
            if energy in by_energy:
                return {"D": degree, "E": energy, "A": by_energy[energy], "B": [x, y, z]}
            by_energy[energy] = [x, y, z]
    raise ValueError("no collision through degree 8")


def paths(moves):
    for start, order in product(range(8), permutations(moves)):
        x = start
        states = [x]
        for step in order:
            x = (x + step) % 8
            states.append(x)
        # Truth comes from the full trajectory, not the online encoder.
        truth = (int(any(n in (5, 7) for n in states)), int(states[1] in (2, 3, 6, 7)))
        yield start, order, truth


def encode(start, order, mode):
    """Stream one move at a time. The step index and current residue are given."""
    if mode not in BITS:
        raise ValueError("unknown memory rule")
    x = start
    bit = int(mode in ("ever_B", "both") and (x & 5) == 5)
    for i, step in enumerate(order):
        x = (x + step) % 8
        if mode in ("ever_B", "both"):
            bit |= int((x & 5) == 5)
        if i == 0 and mode in ("first_A", "both"):
            bit |= (x & 2) if mode == "both" else (x >> 1) & 1
        if mode == "order_14" and step in (1, 4):
            bit = int(step == 4)
        if mode == "last_4":
            bit = int(step == 4)
    return x, bit


def keyed(samples, mode):
    return [(encode(x, order, mode), truth) for x, order, truth in samples]


def decoder(rows):
    groups = defaultdict(list)
    for key, truth in rows:
        groups[key].append(truth)
    # Independent binary majorities, ties choose 0. This is not a joint MAP decoder.
    return {key: tuple(int(2*sum(col) > len(group)) for col in zip(*group))
            for key, group in groups.items()}


def errors(rows, lookup):
    return [sum(lookup[k][q] != truth[q] for k, truth in rows) for q in (0, 1)]


def unpack(code):
    """The key already contains both answers. No training table or endpoint needed."""
    return code & 1, code >> 1


def measure(moves, transfer=None):
    samples = list(paths(moves))
    by_end = defaultdict(set)
    for x, order, truth in samples:
        by_end[(x + sum(order)) % 8].add(truth)
    counts = [len(by_end[x]) for x in range(8)]
    contrasts = [(i, j) for i, j in combinations(range(len(samples)), 2)
                 if samples[i][0] == samples[j][0] and samples[i][2] != samples[j][2]]
    rows = []
    for mode, bits in BITS.items():
        values = keyed(samples, mode)
        lookup = decoder(values)
        # Equal start iff equal endpoint, since every order adds the same sum.
        merged = sum(values[i][0] == values[j][0] for i, j in contrasts)
        row = {"memory": mode, "bits": bits, "merged": merged,
               "errors_B_A": errors(values, lookup)}
        if transfer:
            # Frozen decoder: no refitting or tie changes on the alternate move set.
            shifted = keyed(paths(transfer), mode)
            covered = [(k, t) for k, t in shifted if k in lookup]
            row["transfer_B_A"] = errors(covered, lookup)
            row["abstain"] = len(shifted) - len(covered)
            if mode == "both":
                # No fitted lookup needed when the format explicitly stores both answers.
                missing = Counter(k for k, _ in shifted if k not in lookup)
                row["missing_keys"] = [{"end": end, "code": code, "paths": n}
                                       for (end, code), n in sorted(missing.items())]
                row["direct_B_A"] = [sum(unpack(code)[q] != t[q] for (_, code), t in shifted)
                                     for q in (0, 1)]
        rows.append(row)
    return {"moves": list(moves), "paths": len(samples), "distinct_pairs": len(contrasts),
            "signatures_by_end": counts, "min_bits": (max(counts)-1).bit_length(),
            "results": rows}


def terminal_oracle():
    """Relax online constraints: partition the six completed paths at each end."""
    groups = defaultdict(list)
    for x, order, truth in paths(BASE):
        groups[(x + sum(order)) % 8].append(truth)
    totals = [0, 0]
    for truths in groups.values():
        scores = set()
        for flags in product((0, 1), repeat=len(truths)):
            rows = list(zip(flags, truths))
            merged = sum(k == h and a != b for (k, a), (h, b) in combinations(rows, 2))
            scores.add((merged, sum(errors(rows, decoder(rows)))))
        lower = tuple(map(min, zip(*scores)))
        if lower not in scores:
            raise ValueError("no common minimizing partition")
        totals = [a + b for a, b in zip(totals, lower)]
    return {"min_merged": totals[0], "min_sum_errors": totals[1]}


def countercontrols():
    # Change the allowed moves, then the reader alone. Neither is a blind test.
    even = keyed(paths((2, 4, 6)), "first_A")
    last_two = keyed((s for s in paths(BASE) if s[1][-1] == 2), "order_14")

    def flags(moves):
        return [(bits, t) for (_, bits), t in keyed(paths(moves), "both")]

    lookup = decoder(flags(BASE))
    shifted = flags(TRANSFER)
    return {"even_first_A": errors(even, decoder(even)),
            "last_two_order_14": errors(last_two, decoder(last_two)),
            "flags_only": {"keys": len(lookup), "covered": len(shifted),
                           "errors_B_A": errors(shifted, lookup)},
            "terminal_one_bit": terminal_oracle()}


def replay():
    return {"collision": first_collision(), "short": measure(SHORT),
            "main": measure(BASE, TRANSFER), "transfer_moves": list(TRANSFER),
            "transfer_paths": len(list(paths(TRANSFER))), "countercontrols": countercontrols()}


def timing():
    samples = list(paths(BASE))
    result = {}
    for mode in BITS:
        def encode_batch():
            for x, order, _ in samples:
                encode(x, order, mode)
        times = repeat(encode_batch, number=1000, repeat=7)
        result[mode] = round(median(times) * 1e9 / (1000 * len(samples)))
    return {"median_ns_per_path": result, "repeats": 7, "batches": 1000, "paths": len(samples)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing", action="store_true", help="local encoding timings, not replay targets")
    print(json.dumps(timing() if parser.parse_args().timing else replay()))
