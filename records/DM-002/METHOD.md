# DM-002 | Which digit should a checkpoint keep?

A cache that stores only an observation is safe for this task when every state with that key gives the **same next observation under a fixed move**. It need not recover the state itself. [Return to the card](README.md).

## What comes from the manuscript

In [Central translations and elementary moves](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/The-abc-conjecture-December-11-2026/build/main.tex#L2337-L2370), the authors use a central coordinate to retain finer information than an elementary move sees. They [already give a representative-dependent example](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/The-abc-conjecture-December-11-2026/build/main.tex#L2417-L2433). For length two over the field of three elements, the [Witt ring identification](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/The-abc-conjecture-December-11-2026/build/main.tex#L920-L925) gives arithmetic modulo 9. We use this small instance to compare equal-size memory budgets, not to evaluate the proof of the abc conjecture.

## One observation, three possible successors

Represent a unit upper triangular matrix by its entries $(a,b,z)$ at positions $(1,2),(2,3),(1,3)$. All arithmetic is modulo 9:

$$
(a,b,z)(x,y,w)=(a+x,b+y,z+w+ay).
$$

The cross term records order. For $A=(1,0,0)$ and $e=(0,1,0)$, the commutator $A^x e^y A^{-x}e^{-y}$ is $(0,0,xy)$. The first two coordinates cancel; the third need not.

We observe the **left coset** $gH$, with $H=\{(3r,3s,0):r,s\in\{0,1,2\}\}$. This is not coordinatewise reduction modulo 3. There are 729 states and 81 cosets of 9 states. In the identity coset, $g=(3r,3s,0)$ gives

$$
ge=(3r,3s+1,3r), \qquad eg=(3r,3s+1,0).
$$

So the same initial observation leads to three different cosets on the right, but only one on the left. The full state transitions are deterministic. The ambiguity comes from forgetting the representative.

## Why the same rule works in every coset

Compare $g$ and $gh$ for $h=(3r,3s,0)$. The right moves lead to the same observed coset exactly when

$$
(ge^t)^{-1}(ghe^t)=e^{-t}he^t=(3r,3s,3rt)\in H.
$$

- For $t=1$, this requires $r=0$ modulo 3. The coset fixes $a$ modulo 3. Storing the upper ternary digit of $a$ distinguishes the three possibilities for $r$; storing that of $b$ leaves all three. Each choice produces 243 keys.
- For $t=3$, the last entry vanishes modulo 9 for every $r$. No extra digit is needed.
- Left multiplication is always well defined on these cosets: $(e^t g h)H=(e^t g)H$.

For $t=1$ on the right, any exact deterministic predictor must distinguish three outputs per original coset. Fewer than three extra labels cannot suffice. One trit therefore attains the minimum **in number of labels**, not a claim about physical storage, arbitrary sequences, or a unique choice of encoding.

## Reproduce and challenge

Run `python tools/check.py` from the repository root. [The replay](../../tools/replay_dm002.py) labels each coset by the least of its nine triples, **not** by a claimed implementation of the paper's normal form. It enumerates all possible next cosets per key before comparing with the conjugation criterion. A single key with two successors refutes reuse for that control.

[DM-001](../DM-001/README.md) asks what the next calculation can still distinguish. DM-002 asks which distinctions the checkpoint must preserve before the next calculation.
