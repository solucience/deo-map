"""DM-001: exhaust the finite controls, not the source paper's tensor argument."""

from itertools import combinations, product


def rank3(rows, modulus=None):
    """Use minors, independent of the proposed distinct-label rule. First column is 1."""
    def nonzero(n):
        return (n if modulus is None else n % modulus) != 0

    a, b, c = rows
    cross = (b[1] * c[2] - b[2] * c[1],
             b[2] * c[0] - b[0] * c[2],
             b[0] * c[1] - b[1] * c[0])
    if nonzero(sum(x * y for x, y in zip(a, cross))):
        return 3
    for x, y in combinations(rows, 2):
        for i, j in combinations(range(3), 2):
            if nonzero(x[i] * y[j] - x[j] * y[i]):
                return 2
    return 1


def replay():
    results = []
    count_errors = label_errors = 0
    for readout, field in (("d = v - u", "Q"), ("d = v + b", "Q"), ("d = v - u", "F3")):
        modulus = 3 if field == "F3" else None
        for c, d in product(range(3), repeat=2):
            labels = []
            for v, b, u in product(range(3), repeat=3):
                second = v - u if readout == "d = v - u" else v + b
                if (v - b) % 3 == c and second % 3 == d:
                    labels.append(27 * v)
            # Independent algebraic oracle: 2v=c+d in the plus case, v free otherwise.
            expected = [0, 27, 54] if readout == "d = v - u" else [27 * ((2 * (c + d)) % 3)] * 3
            if sorted(labels) != expected:
                raise ValueError(f"unexpected labels at {readout}, {c=}, {d=}")
            distinct = len({y if modulus is None else y % modulus for y in labels})
            rank = rank3([(1, y, y*y) for y in labels], modulus)
            count_errors += (len(labels) == 3) != (rank == 3)
            label_errors += (distinct == 3) != (rank == 3)
            result = dict(constraint=readout, field=field, assignments=len(labels),
                          distinct_y=distinct, rank=rank, action="REUSE" if distinct == 3 else "REOPEN")
            if (c, d) == (0, 0):
                results.append(result)
            if result != results[-1] or rank != distinct:
                raise ValueError(f"nonuniform or inconsistent result at {readout}, {c=}, {d=}")
    return results, count_errors, label_errors
