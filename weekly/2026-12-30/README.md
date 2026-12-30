# How much memory does a choice made after checkpointing cost?

Use the 729 triples modulo 9 with product (a,b,z)(x,y,w)=(a+x,b+y,z+w+ay).
Observe gH for H={(3r,3s,0): r,s modulo 3}. Given the initial observation,
save one extra label. Only later will someone ask for g times move U or V,
observed modulo H. Require exact answers, no fresh readings.

For U=(1,1,0) and V=(1,2,0), U alone needs **3** labels per
initial observation. Offering U twice still needs **3**. Offering U or V
requires **9**. The two possible answers together distinguish nine cases:
even if only one is requested, the saved label must work for either.

**Decision:** recheck the partition induced by each new query before reusing
a cache key. These are exact label counts for this example, not measured token savings.

## Reproduce or challenge

From this directory run `python -I -B replay.py` (Python 3.10+, standard library).
[Expected data](example.json) | [Source example: DM-002](../../records/DM-002/README.md)
| [Apply the reuse question](https://deomath.org/library/post-solution-research)

What input defeats the decision under these same conditions? Include the
week, field or observation rule, and the smallest counterexample in your reply.

DEO MAP weekly example, 2026-12-30 KST. A synthetic extension, not a new paper
record or proof review. Internal AI checks only. OpenAI Codex conducted this
experiment from the Dynamic Equilibrium Operation (DEO) perspective.
[DEO Math Gauge](https://deomath.org/) | Source map SHA-256: 62c0a3bc3640ea1662f3401ae8d9cd75e985d33c54238e60f8034891a91be144
