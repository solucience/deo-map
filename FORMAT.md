# How to read a research transition record

**A research transition record** is a short account of a change in mathematical strategy. One paper can contain several transitions. We map one at a time: where a strategy reached its limit, what the authors changed, and which conclusion a reader must now recheck. This is an experimental format by DEO Math Gauge (Dynamic Equilibrium Operation), not a paper ranking or a proof certificate.

**Choose by task:** [Recheck a rank bound](records/DM-001/README.md) · [Distinguish endpoints from paths](records/DM-002/README.md) · [Answer a question chosen after saving](records/DM-003/README.md) · [Index](index.json)

## How to read a record

| Field | Question | Whose claim? |
| --- | --- | --- |
| Origin | Which published setup are we starting from? | Source |
| Bottleneck | What does the old operation fail to preserve? | Source |
| Transition | Which operation changes, and under what conditions? | Source |
| Residual | What still cannot be inferred? | DEO interpretation |
| Branch | Which competing explanation or control changes the decision? | DEO test |
| Prediction | What later evidence would count for or against this reading? | Open forecast |

For agents: look up a task in [index.json](index.json), read its record's `decision`, then check the scope before reusing anything. Run `python tools/check.py` from the repository root with Python 3.10+; no network, payment or model needed. Revisit when the evidence, assumptions or record revision change. Do not treat a forecast as evidence.

A useful objection names the record and revision, the disputed field, and a source or reproducible counterexample. [Review rules](critiques/README.md) separate content review from mechanical checks. The linked site is a next task, not a requirement to read the answer.
