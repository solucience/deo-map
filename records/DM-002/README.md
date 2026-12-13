# When Zero Is Not Empty: Can Identical Observations Predict Different Next States?

[DEO MAP](../../README.md) · DM-002 r2 · 2026-12-13 · [JSON](map.json) · [Review](../../critiques/DM-002.json)

**Yes. One ternary digit can settle the next observation without determining the whole path.**

## Source

[OpenAI, The abc conjecture](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/The-abc-conjecture-December-11-2026/build/main.tex) · Central translations and elementary moves, especially the example following the normal form lemma.

**Origin.** Interpolate modulo p while retaining finer arithmetic information in a central coordinate.

**Bottleneck.** The same residue represents t and t+p; their longer Witt vectors differ.

**Transition.** The authors use triangular matrices and cosets. They already show how right multiplication can expose a hidden coordinate.

## DEO interpretation and synthetic control

**Residual.** Which digit should a checkpoint retain? Does the answer change if we need the path?

**Branch.** DEO compares 729 states in UT₃ modulo 9. Write (a,b,z) for entries (12,23,13). Observe gH with H = {(3r,3s,0)}. Let e = (0,1,0). Optionally retain the upper ternary digit of a or b.

| Move | Extra digit | Keys | Endpoint cosets per key | Reuse key? |
| --- | --- | ---: | ---: | --- |
| g e | none | 81 | 3 | REOPEN |
| e g | none | 81 | 1 | REUSE |
| g e | a | 243 | 1 | REUSE |
| g e | b | 243 | 3 | REOPEN |
| g e³ | none | 81 | 1 | REUSE |

[One-step argument](METHOD.md) · [Two four-move loops](PATHS.md): both return to the exact start, yet one allows 3 observed paths per starting coset and the other 9.

From the identity coset, (0,0,0), (3,0,0), (6,0,0) yield central values 0,3,6 after the right move. Keeping b cannot distinguish them.

**Next action.** For g e, the upper trit of a is sufficient and minimal in label count. Reuse only for a unique requested output. Key by move, side, observation, modulus and endpoint versus path. A changed key needs a new check.

Exact coset observations only. Zero denotes the identity observation. No integer redefinition or abc proof check. Replay from the repository root: `python tools/check.py`.

## Prediction · UNTESTED

A paper will track hidden information across consecutive right moves.

After DM-002 first becomes public through 2027-06-30. UTC. List arXiv v1 submissions tagged math.NT citing OpenAI's The abc conjecture and using its central-translation construction. Pin a passage identifying information retained after one right move and used in the next. Listing moves alone fails.
Miss: Eligible papers, no hit. Untested: No eligible paper, incomplete search or no public window.

**Next task:** [Check a changed proof assumption on DEOMATH.ORG](https://deomath.org/library/post-solution-research) · [Agent JSON](https://deomath.org/library/post-solution-research/reference.json). PSR-002 tests proof reuse, not cosets.
