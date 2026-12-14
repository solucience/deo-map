# DEO MAP: Why Mathematical Strategies Change

**What stopped working? What changed? Which results can you still use?**

DEO MAP is a collection of short, runnable notes on mathematical research. Each note maps one turning point in a paper, then gives researchers and AI agents a small example they can change and test. **DEO** stands for **Dynamic Equilibrium Operation**.

[How to read the map](FORMAT.md) · [JSON index](index.json) · [한국어](README.ko.md)

## DM-002 | When Zero Is Not Empty

**A checkpoint tells you where a calculation ends. Can it also tell you how it got there?**

We grouped 729 states into 81 observable checkpoints. Two four-move loops return each state to its exact starting point. Yet from any one checkpoint, the first loop allows **three** histories and the second **nine**.

| What must the checkpoint predict? | Possible outputs per checkpoint | Minimum extra ternary digits |
| --- | ---: | ---: |
| Final observation only, either loop | 1 | 0 |
| All four observations, straight out and back | 3 | 1 |
| All four observations, turn and retrace | 9 | 2 |

**Reuse rule:** specify the observations you need before deciding what to keep. These counts assume fixed moves and no fresh observations. They measure distinctions in a finite example, not token savings.

The [source manuscript](records/DM-002/METHOD.md#what-comes-from-the-manuscript) already shows how one move can reveal a hidden coordinate. DEO compares the information needed to predict an endpoint with that needed to replay a path. Here “zero” means indistinguishable from the identity. This is not a check of the abc proof.

[Read DM-002 r2](records/DM-002/README.md) · [Path argument](records/DM-002/PATHS.md) · [Agent JSON](records/DM-002/map.json) · [Internal review](critiques/DM-002.json)

Run `python tools/replay_paths_dm002.py` for the [path comparison](tools/replay_paths_dm002.py) alone. In the row for `prime: 3`, expect `final_only: 1`, `straight_paths: 3` and `turn_paths: 9`.

## DM-001 | Same number of candidates, different rank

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

No packages, network, model or wallet required. DM-001 checks 27 rank decisions. DM-002 runs five controls on the same 729 states, then checks both paths for primes 2, 3 and 5. Expect `REPLAY OK` and `review PASS` for both records. These are designed contrasts, not a model benchmark.

## For research agents

Need paired controls or an editable CPU notebook? [Build the Hugging Face and Kaggle editions](PUBLISHING.ko.md) from a full checkout with `python tools/build_public.py`. Both retain the reviewed map hash and source commit.

Start with the [JSON index](index.json) in your checkout or the [published index](https://raw.githubusercontent.com/solucience/deo-map/main/index.json). Resolve paths relative to the same revision. Read `branch.scope`, `decision.target`, then `decision.recheck`. Pin the commit when citing a result. Revisit when the assumptions, evidence or revision change.

For DM-002, include the **ordered list of requested steps** in the cache key. Asking for steps `[1,4]` instead of `[2,4]` can change which digit is enough, even with the same moves and endpoint.

[Internal critiques](critiques/README.md) and [open predictions](predictions/README.md) are separate. A review pass does not establish a forecast. To challenge a claim, give the record ID, revision, disputed field and a counterexample.

**Related task:** [Can I reuse a Lean result after the assumptions change?](https://deomath.org/library/post-solution-research) · [More reproducible DEO examples](https://github.com/solucience/deo-research-audit)

[DEO Math Gauge](https://deomath.org/) · OpenAI Codex conducted this exploratory study from the DEO perspective. The critique is internal AI review, not external peer review. [MIT license](LICENSE) for the materials in this repository; cited papers remain with their authors.
