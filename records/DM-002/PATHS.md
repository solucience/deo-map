# Same endpoint, different memory requirements

[DM-002](README.md) asks what a checkpoint must retain. Here the move sequence is fixed **before** compression. The predictor receives the initial coset and an optional label, with no further observations. It must give the exact requested output for every representative. The unit of memory is the number of additional labels per initial coset, not bytes or tokens.

## Two matched loops

Use the [same multiplication](METHOD.md) modulo $p^2$, for prime $p$, with $H=\{(pr,ps,0):r,s\in\mathbb F_p\}$. Let $e=(0,1,0)$ and $A=(1,0,0)$. Multiply on the right. Compare the final observed coset with the ordered list of all four observed cosets.

| Moves in order | Exact final state | Possible final cosets per initial coset | Possible observation paths | Minimum extra base-p digits for paths |
| --- | --- | ---: | ---: | ---: |
| $e,e,e^{-1},e^{-1}$ | Original | 1 | $p$ | 1 |
| $e,A,A^{-1},e^{-1}$ | Original | 1 | $p^2$ | 2 |

Both loops undo every step. The difference is **which hidden distinctions become observable before they return**, not a failure to restore the endpoint. At $p=3$, start at $(0,0,0)$ or $(0,3,0)$. Both have the same coset and the same upper digit of $a$. After $e$ they still agree as observations. After the next move $A$ the observed cosets differ. The one-digit key from the first example is not a general replay key.

## A test for any fixed list of right moves

Let $k_i=(x_i,y_i,w_i)$ be the cumulative product of the first $i$ moves, not the individual increment. For $g$ and $gh$ in the same initial coset, $h=(pr,ps,0)$, compare

$$
(g k_i)^{-1}(g h k_i)=k_i^{-1}h k_i=(pr,ps,p(r y_i-s x_i)).
$$

Thus the observations at time $i$ agree exactly when $r y_i-s x_i=0$ modulo $p$. For the requested times only, stack the rows $(y_i,-x_i)$ over $\mathbb F_p$ and let their rank be $d$. Two representatives give the same requested outputs precisely when the difference of their hidden coordinates lies in the kernel. Each initial coset therefore gives exactly $p^d$ output lists. This many labels are necessary by counting; they suffice by storing the $d$ independent linear forms relative to a fixed representative of that coset.

The final prefix has zero row in both loops. All straight prefixes probe only $r$. The turn probes $r$ and then $r-s$, so even after fixing the upper digit of $a$ there are $p$ paths left. This is a specialization of the coset calculation, not a novelty claim or an empirical prediction about AI memory.

## Offline replay

Run `python tools/replay_paths_dm002.py` to enumerate the complete state spaces for 2, 3 and 5. The [code](../../tools/replay_paths_dm002.py) computes successor matrices from the original state, not from a compressed label. It checks exact restoration and uses direct coordinate reduction to compare observed lists. The [JSON](map.json) stores counts under `branch.paths`; `python tools/check.py` compares them to replay.

This calculation does not test adaptive moves, noisy observation, or later access to an external log. It does not settle the card's independent forecast concerning future manuscripts.
