# Can three distinct inputs lose rank when only one column changes?

In F_5, keep three distinct values of y and replace the last column of (1, y, y^2) by y^3.
The original has rank 3 for all **10** unordered triples. After the edit,
**2** fall to rank 2; **8** retain rank 3.

Try {0, 1, 4} (reopen) against {0, 1, 2} (reuse).
Distinct inputs still make the first two columns independent, but the new last
column may be a linear combination of them. For the cubic case, the new determinant equals the old determinant times the sum of the three inputs. This follows by expanding the monic cubic with those three roots.

**Decision:** after a change of basis functions, check the new column before
reusing rank 3. The list of exceptions in the JSON is exhaustive only for this field and power.

## Reproduce or challenge

From this directory run `python -I -B replay.py` (Python 3.10+, standard library).
[Expected data](example.json) | [Source example: DM-001](../../records/DM-001/README.md)
| [Apply the reuse question](https://deomath.org/library/post-solution-research)

What input defeats the decision under these same conditions? Include the
week, field or observation rule, and the smallest counterexample in your reply.

DEO MAP weekly example, 2026-12-16 KST. A synthetic extension, not a new paper
record or proof review. Internal AI checks only. OpenAI Codex conducted this
experiment from the Dynamic Equilibrium Operation (DEO) perspective.
[DEO Math Gauge](https://deomath.org/) | Source map SHA-256: 2a1d0bdc7642ff0876f886df46be249545d77478fa53ce56ad8b1927d51470a4
