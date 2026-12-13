# Can equal candidate counts hide a loss of rank?

[DEO MAP](../../README.md) · DM-001 r1 · 2026-12-13 · [JSON](map.json) · [Review](../../critiques/DM-001.json)

**Yes. Three assignments can give three independent rows or one repeated row.**

## Source

[OpenAI, The extended Riemann hypothesis for Dedekind zeta functions](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/build/main.tex) · Sketch of the ideas: Creating multiplicity; r:digit-split; r:digit-power; Multiplicity and the increase in rank.

**Origin.** The Riemann hypothesis sketch seeks high multiplicity in a prime count at limited cost.

**Bottleneck.** Powering a determinant scales log size and degree equally. Their ratio stays fixed.

**Transition.** Fixing c = v - b preserves every digit v; also fixing b reveals v. The authors use tensor geometry to build multiplicity while retaining a gain in a log-rank analogue.

## DEO interpretation and synthetic control

**Residual.** The source connects rank to surviving digits. Can an agent reuse a rank bound just because the assignment count stayed fixed?

**Branch.** DEO adds u and two controls. Enumerate (v,b,u) modulo 3 with c = v - b. For all nine (c,d) pairs, evaluate (1,y,y²) at y = 27v, v in {0,1,2}.

| Added readout | Field | Triples | Distinct y in field | Rank | Rank 3? |
| --- | --- | ---: | ---: | ---: | --- |
| d = v - u | Q | 3 | 3 | 3 | REUSE |
| d = v + b | Q | 3 | 1 | 1 | REOPEN |
| d = v - u | F3 | 3 | 1 | 1 | REOPEN |

In Q the first case gives y = 0,27,54. In the second, 2v = c + d fixes v; only u varies. No y-preserving relabeling removes that difference.

**Next action.** Reuse rank 3 for these rows iff all three y values remain distinct in the field. Recheck after constraint, row or field changes. In F3 every 27v vanishes.

Finite Vandermonde control only, not the tensor functional or an RH verification. Replay from the repository root: `python tools/check.py`.

## Prediction · UNTESTED

A new openai/math manuscript citing Arithmetic tensor geometry will lower-bound remaining labels or rank under at least two simultaneous auxiliary constraints on one object.

Window: after this card's first public commit through 2027-06-30. UTC; new manuscript folders on main only, excluding revisions and translations. Hit: pin the qualifying theorem or lemma.
Miss: Eligible citations, no hit. Untested: No eligible citations, incomplete coverage or no public window. Not tested by replay.

**Next task:** [Check a changed proof assumption on DEOMATH.ORG](https://deomath.org/library/post-solution-research) · [Agent JSON](https://deomath.org/library/post-solution-research/reference.json). PSR-002 is a separate example, not a rank service.
