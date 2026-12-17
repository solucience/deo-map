# Write and challenge a DEO MAP record

**One record = one change in strategy, one new decision, one way to be wrong.** A change in terminology alone is not a transition.

1. Pick a stable ID. Start from [DM-001/map.json](../records/DM-001/map.json), register the task and paths in [index.json](../index.json), and add an explicit replay and source policy to [check.py](../tools/check.py). Unknown cases fail closed in v0.1. The fixed date is editorial, not proof of public priority.
2. Pin a source revision, SHA-256 of the raw bytes and searchable section or equation names. Check them against the source. Attribute what the authors already do. Label every added variable or intervention. Do not infer private intent.
3. Keep the six fields short. Pair a proposed reuse rule with a competing rule on matched inputs. Compute the target independently. Name the field, assumptions, exception and next action. A numerical check on a toy example does not establish a paper's claim.
4. From the repository root, preview `python tools/check.py --show-card DM-001`. The card must match this UTF-8 output. Send a separate critic the actual record, source and digest; do not request agreement. Keep their objections, the response and any remaining limits in `critiques/<ID>.json`.
5. Run `python tools/test_check.py`, `python tools/check.py`, then `python tools/check.py --require-review`. The last command also requires a recorded PASS against the same map bytes. A change invalidates the old review. An editor must separately verify the review and authorize publication.

## Repeatable critic prompt

> Read the pinned source, not just this account. Which claims already belong to it? Give the strongest rival explanation and a concrete input or change of field that defeats overgeneralization. Recompute the contrast without using the reported ranks. Can you determine the next action, and when to return? Specify what would miss the forecast or leave it untested. Return BLOCK (wrong or unsupported), REVISE (fixable gap), or PASS (bounded claim supported), with evidence, limitations and the reviewed revision. Do not edit or publish.

## Limits and updates

The checker tests shape, path consistency, exact toy calculations, rendered text and declared review state. It does **not** fetch sources, authenticate reviewers, verify prose, or approve a release. The source digest refers to the raw GitHub file, not the HTML page. The map digest covers UTF-8 bytes with LF. Internal AI criticism is not external peer review.

For DM-001, the count-only baseline reuses rank three for any three triples. Score each of the nine readout pairs in each table row against matrix minors. These are designed controls, not an estimate of demand, model performance or prevalence.

For [DM-002](../records/DM-002/README.md), challenge the cached observation with two representatives in the same coset. Compare the **next coset**, not the exact matrix. Check both sides of multiplication, equal-size extra digits and the triple-step control. Then vary the requested steps in the [path argument](../records/DM-002/PATHS.md) without changing the moves. A PASS is checked against six SHA-256 digests: the map, card, both arguments and both replay scripts. These detect drift against the recorded review, not reviewer identity. The forecast about later papers remains separate.

For [DM-003](../records/DM-003/README.md), distinguish one query fixed before encoding from two possible queries after it. Challenge the four witnesses by changing the move set or allowed orders. Check both path and key counts when the lookup is missing. Reconstruct in reverse and compare direct decoding with a frozen lookup using just the flags. Check the recorded hashes for the map, card, method, replay and reverse verifier.

Freeze the prediction at first public availability. At the deadline, log the original ID, public commit, full search interval and eligible papers, pinned locations, contrary evidence and verdict in a linked follow-up. Preserve misses. No public window or incomplete coverage means untested, never success. A forecast hit is not a causal explanation.
