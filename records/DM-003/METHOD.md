# How the question changed

[DM-003 r2](README.md) · Research anchor RA-001 · 2026-12-17 (editorial reconstruction, not a priority timestamp)

We began with a question about research itself: when different agents see similar material, does the choice of earlier questions change what they keep and do next? We cannot infer a shared conversation or a training route from similar results. Instead we made **the question allowed after storage** an explicit variable. This is a model of that choice, not an experiment on model convergence.

## Q1. What does the second weight recover?

[DM-001](../../records/DM-001/README.md) separated count from rank. [DM-002](../../records/DM-002/README.md) separated a final observation from a path. A subsequent local control on DM-002 asked whether a question fixed before encoding costs less than a choice made later. Here we change both the mathematical example and the memory budget.

The [source](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/The-abc-conjecture-December-11-2026/build/main.tex#L744-L747) assigns slot j the weights pʲ and jpʲ, additive on formal monomials. At p = 2, X₀⁴, X₁² and X₂ all have degree 4 but energies 0, 4 and 8. The [substitution lemma](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/The-abc-conjecture-December-11-2026/build/main.tex#L882-L894) bounds energy under specified substitutions. A bound is not a unique label. **So we tried to collide both weights.**

## Q2. What do both weights still miss?

For exponents (x,y,z) in three slots, D = x + py + p²z and E = py + 2p²z.
Equal D and E imply an exponent difference k(p²,−2p,1). For nonzero integer k, one monomial contains at least 2p factors of X₁, so D ≥ 2p². The pair X₁^(2p), X₀^(p²)X₂ attains it. This minimality concerns only these three formal slots with nonnegative integer exponents.

At p = 2 the first collision is A = X₁⁴ and B = X₀⁴X₂. **Now switch objects:** evaluate on the low, middle and high bits of n in {0,…,7}. A reads the middle bit. B reads low AND high. At n = 2, A = 1 and B = 0; at 5 they reverse. Reducing powers on binary inputs before computing formal weights would change the comparison. No property of the source proof requires these functions to coincide. The [integer map](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/The-abc-conjecture-December-11-2026/build/main.tex#L920-L923) supplies the arithmetic context. The collision motivated our choice of questions; it does **not** imply the memory lower bound. That bound comes from counting answers at a fixed endpoint.

## Q3. Does order matter if the moves commute?

Our translations are ordinary addition modulo 8. The query pair is (B ever true, A true after the first move). B includes both endpoints. Starting at 1, the paths 1→2→6 and 1→5→6 give different answers even though their endpoints agree. This is **not** noncommutativity, a rotation law or an interpretation attributed to the source.

For all 8 starts and both orders of +1,+4, an endpoint-only decoder makes 4 errors per query out of 16. A single bit telling which came first determines the order, hence both answers. The equally cheap last-move bit also works. **This apparent success could just be the small number of possible orders.**

## Q4. Does the bit still suffice after one more move?

Add +2. For each start take all six orders of +1,+2,+4. The encoder sees the current residue, the step index and incoming move; the decoder gets only the final residue and a fixed-width code. Both know the move multiset but not the order at decode time. The endpoint already determines the start. No hidden log, timestamp or variable-length channel is allowed. With an external order log this bound need not apply.

| Path | B ever | A first |
| --- | ---: | ---: |
| 2→4→0→1 | 0 | 0 |
| 2→6→0→1 | 0 | 1 |
| 2→4→5→1 | 1 | 0 |
| 2→6→7→1 | 1 | 1 |

Four answer pairs at endpoint 1 require four labels. Two bits suffice by saving the two answers. If either single question is fixed before encoding, one bit is necessary and sufficient. For just +1,+4 the maximum joint count is two. The new obstruction concerns a **family of possible questions**, not the difficulty of computing either answer.

[Main table](README.md): for each key and query, add the smaller of the two truth counts. This is the best deterministic decoder error on this exact uniform population, not a learned model's test error. Use zero on ties. False merge denominator: unordered pairs with equal endpoint and unequal joint answers. Numerator: those with identical codes. Merges and errors are different objectives: the first-A flag merges fewer pairs than order, yet makes more B errors. No universal advantage for order memory follows.

**Two counterexamples from the internal critique.** With +2 fixed last, the relative order of +1 and +4 describes the entire order, hence one bit suffices. With all orders of +2,+4,+6, the first-A flag suffices for both queries. In the latter case every move is even. For an even start B is always false; for an odd start, the path must visit 5 or 7: if the start is 1 or 3, the move +4 cannot stay within {1,3}. Thus the endpoint parity determines B-ever. Neither exception changes the four witnesses above.

**How strong are the one-bit baselines?** Give an offline encoder the entire completed path. At each endpoint of the main case, try all 2⁶ binary assignments to its six paths. Minimize false merges and the sum of B and A errors separately. The objectives add across endpoints, and a common minimizing assignment exists at each. The minima are **13 of 80 pairs** and **7 of 96 single-query answers**. These are lower bounds for one-bit online encoders, not a claim that we found a streaming implementation. The six methods in the table are illustrative, not an exhaustive list.

## Q5. Did we lose the information or just the ability to read it?

Replace +2 by +6, enumerate all 48 new paths and use the original lookup, without retraining. We added an abstention category after encountering an unseen key. This is an exploratory stress test, not a preregistered blind test.

| Stored | Covered / 48 | Wrong B, A on covered | No entry |
| --- | ---: | ---: | ---: |
| Endpoint only | 48 | 18, 16 | 0 |
| Ever B | 43 | 0, 19 | 5 |
| First A | 48 | 20, 0 | 0 |
| Order of +1 and +4 | 48 | 12, 12 | 0 |
| Last move +4 | 48 | 12, 16 | 0 |
| Both flags, endpoint + code lookup | 43 | 0, 0 | 5 |
| Both flags, code-only lookup | 48 | 0, 0 | 0 |
| Same two flags, direct read | 48 | 0, 0 | 0 |

For example, 1→2→6→4 avoids B. In the original set any path ending at 4 had to start at 5 and thus visited B. The new key had no table entry. Directly read the stored event bit rather than recomputing the path. A blank in a table does not diagnose memory loss.

More precisely, encode B-ever + 2 × A-first. The endpoint-plus-code reader misses keys (4,2) and (6,0), covering two and three paths respectively. **Two keys, five paths.** A second table built only on the original four codes already covers every code. This is an over-specific lookup key, not a unique advantage for unpacking. The flags are the answers by construction; dropping the endpoint need not work for other encodings. Both the reduced key and the exceptions above are post-review controls.

Run `python tools/replay_dm003.py` for all counts or add `--timing` for local encoder timing. Count only persistent auxiliary bits beyond the exact endpoint. Timings include Python loop overhead, exclude table building and decoding, and are not a cost guarantee. A direct answer bit solves its own known query by construction.

## Q6. Next test, not a result

For a longer stream, fix a third possible question before the test: was B true exactly once? Compare the terminal number of labels to the minimum state needed **during** streaming with the same side information. If the two agree on the tested families, retain the simpler terminal bound. Do not infer optimal working memory from endpoint counts alone.
