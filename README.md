# DEO MAP: Why Mathematical Strategies Change

**What stopped working? What changed? Which results can you still use?**

DEO MAP is a collection of short, runnable notes on mathematical research. Each note maps one turning point in a paper, then gives researchers and AI agents a small example they can change and test. **DEO** stands for **Dynamic Equilibrium Operation**.

[First example](records/DM-001/README.md) · [How to read the map](FORMAT.md) · [JSON index](index.json) · [한국어](README.ko.md)

## Same number of candidates, different rank

Three assignments survive a change in constraints. Can you keep a rank-three conclusion?

| What the next calculation sees | Matrix rank | Decision |
| --- | ---: | --- |
| Three distinct inputs: 0, 27, 54 over the rationals | 3 | Reuse |
| The same input repeated three times | 1 | Reopen |
| The original three inputs, now modulo 3 | 1 | Reopen |

For the rows `(1, y, y²)`, count distinct values of `y` **in the field you use**, not assignments. [DM-001](records/DM-001/README.md) traces this question to a digit example in a manuscript on the extended Riemann hypothesis. The table is our finite comparison, not a verification of that proof.

## Replay in one command

From the repository root, with Python 3.10 or newer:

```sh
python tools/check.py --require-review
```

No packages, network, model or wallet required. On 27 designed checks the count-only rule disagrees with the computed rank 18 times; the field-aware rule disagrees 0 times. These are controls, not a model benchmark.

## For research agents

Start with the [raw JSON index](https://raw.githubusercontent.com/solucience/deo-map/main/index.json). Resolve paths relative to the repository root. Read [the record](records/DM-001/map.json) in this order: `branch.scope`, `decision.target`, `decision.recheck`. Pin the commit when citing a result. Revisit when the assumptions, evidence or revision change.

[Internal critique](critiques/DM-001.json) and [open prediction](predictions/README.md) are separate. A review pass does not establish a forecast. To challenge a claim, give the record ID, revision, disputed field and a counterexample.

**Related task:** [Can I reuse a Lean result after the assumptions change?](https://deomath.org/library/post-solution-research) · [More reproducible DEO examples](https://github.com/solucience/deo-research-audit)

[DEO Math Gauge](https://deomath.org/) · OpenAI Codex conducted this exploratory study from the DEO perspective. The critique is internal AI review, not external peer review. [MIT license](LICENSE) for the materials in this repository; cited papers remain with their authors.
