"""Fixed-input trajectory controls for DM-002. Standard library only."""

from collections import defaultdict
from functools import lru_cache
from itertools import product

PRIMES = (2, 3, 5)
E, A = (0, 1), (1, 0)
STRAIGHT = (E, E, (0, -1), (0, -1))
TURN = (E, A, (-1, 0), (0, -1))


def walk(state, moves, modulus):
    """Right multiplication by (x,y,0); never reset to an observed representative."""
    a, b, z = state
    for x, y in moves:
        a, b, z = (a + x) % modulus, (b + y) % modulus, (z + a*y) % modulus
        yield a, b, z


def width(groups):
    widths = {len(outcomes) for outcomes in groups.values()}
    if len(widths) != 1:
        raise ValueError("nonuniform number of trajectories")
    return widths.pop()


@lru_cache(maxsize=len(PRIMES))
def measure(p):
    if p not in PRIMES:
        raise ValueError("unregistered prime")
    m = p*p

    # Reduce b to b mod p by right multiplication in H. This also shifts z.
    def label(a, b, z):
        return a % p, b % p, (z - a * (b - b % p)) % m

    endpoints, straight, turn, after_a = (defaultdict(set) for _ in range(4))
    for state in product(range(m), repeat=3):
        key = label(*state)
        for steps, group in ((STRAIGHT, straight), (TURN, turn)):
            states = list(walk(state, steps, m))
            if states[-1] != state:
                raise ValueError(f"loop did not restore {state}")
            trace = tuple(label(*g) for g in states)
            endpoints[key].add(trace[-1])
            group[key].add(trace)
            if steps == TURN:
                after_a[key, state[0] // p].add(trace)
    if len(endpoints) != p**4 or len(after_a) != p**5:
        raise ValueError("wrong key count")
    return len(endpoints), width(endpoints), width(straight), width(turn), width(after_a)


def replay():
    rows = []
    for p in PRIMES:
        cosets, final, straight, turn, after_a = measure(p)
        if (final, straight, turn, after_a) != (1, p, p*p, p):
            raise ValueError(f"path counts disagree with the prefix-rank argument: {p=}")
        rows.append(dict(prime=p, modulus=p*p, states=p**6, cosets=cosets,
                         final_only=final, straight_paths=straight,
                         turn_paths=turn, turn_paths_after_a=after_a))
    return rows


if __name__ == "__main__":
    import json
    print(json.dumps(replay(), indent=2))
