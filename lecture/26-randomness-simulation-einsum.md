# Lecture 26: Randomness, simulation and einsum

> Unit 7 · about 1.5 hours · Builds on: Lectures 9-14, 16 and basic probability · Used in: Lectures 27-30, and every ML experiment

## Why this matters

ML is full of randomness: weight initialisation, data shuffling, dropout, sampling the next token from a language model. Reproducible experiments need randomness you control. Simulation is also the fastest way to understand probability: the law of large numbers and the central limit theorem from probability class become things you can watch happen in a plot. The second half covers `np.einsum`, a compact notation for the tensor contractions in attention, the core operation of transformers, which you'll implement in the problem set.

## Today

| Part | Time |
|---|---|
| 1-2: Generators, seeds, distributions | 10 min |
| 3: Monte Carlo estimation | 5 min |
| 4: The law of large numbers and the central limit theorem | 10 min |
| 5: The bootstrap | 5 min |
| 6-7: `einsum` and attention | 15 min |
| Problem set | 45 min |

## 1. Pseudo-random numbers and seeds

Computers produce **pseudo-random** numbers: a deterministic algorithm generates a sequence that looks random, starting from a **seed**. The same seed gives the same sequence:

```pycon
>>> import numpy as np
>>> a = np.random.default_rng(42).random(3)
>>> b = np.random.default_rng(42).random(3)
>>> np.array_equal(a, b)
True
```

Rules for reproducible experiments:

- Create one `Generator` per experiment from an explicit seed, and **pass it** to every function that needs randomness (as you've done since Lecture 9). Don't use global state.
- Record the seed with the results (it's a field in your `TrainConfig`, Lecture 20).
- For parallel workers, don't give each one `seed + i`. Spawn **independent** child generators:

```pycon
>>> parent = np.random.default_rng(7)
>>> workers = parent.spawn(3)
>>> len(workers), type(workers[0]).__name__
(3, 'Generator')
```

`spawn` derives statistically independent streams from the parent's seed, so the workers' numbers don't overlap or correlate.

## 2. The distributions you'll use

```pycon
>>> rng = np.random.default_rng(0)
>>> rolls = rng.integers(1, 7, size=100_000)
>>> int(rolls.min()), int(rolls.max())
(1, 6)
>>> round(float(rolls.mean()), 1)
3.5
>>> rng.choice(["a", "b", "c"], size=5, p=[0.8, 0.1, 0.1]).shape
(5,)
>>> sorted(rng.choice(10, size=10, replace=False).tolist()) == list(range(10))
True
>>> x = np.arange(5)
>>> p = rng.permutation(x)
>>> rng.shuffle(x)
>>> sorted(p.tolist()) == sorted(x.tolist()) == [0, 1, 2, 3, 4]
True
```

| Method | Draws |
|---|---|
| `rng.random(size)` | uniform on [0, 1) |
| `rng.integers(low, high, size)` | integers, `high` **excluded** (so `integers(1, 7)` is a die) |
| `rng.normal(loc, scale, size)` | Gaussian with mean `loc`, standard deviation `scale` |
| `rng.choice(a, size, replace, p)` | samples from `a`, optionally weighted by probabilities `p` |
| `rng.permutation(x)` / `rng.shuffle(x)` | a shuffled **copy** / shuffle **in place** (returns `None`) |
| `rng.binomial`, `rng.poisson`, `rng.exponential` | the classic distributions from probability |

`rng.choice(vocab_ids, p=probabilities)` is literally how a language model picks its next token when you sample from it.

## 3. Monte Carlo: estimating with random samples

To estimate a quantity, simulate the random process many times and average. Estimating π: throw random points into the unit square and count how many land inside the quarter circle of radius 1, whose area is π/4.

```python
def estimate_pi(n: int, rng: np.random.Generator) -> float:
    points = rng.random((n, 2))                  # n points in the unit square
    inside = (points**2).sum(axis=1) <= 1.0      # inside the quarter circle?
    return 4 * float(inside.mean())
```

```pycon
>>> rng = np.random.default_rng(1)
>>> [round(estimate_pi(n, rng), 2) for n in (100, 10_000, 1_000_000)]
[3.04, 3.16, 3.14]
```

The estimate improves slowly: the error shrinks like `1 / sqrt(n)`, so 100 times more samples give one more correct digit. That rate comes straight from the central limit theorem (section 4), and it governs every Monte Carlo method, including the noise in minibatch gradient estimates.

## 4. Watching the theorems happen

**The law of large numbers:** the average of `n` independent samples approaches the true mean as `n` grows. With a cumulative sum (Lecture 12), you can compute the running mean of a whole sequence at once: `np.cumsum(x) / np.arange(1, len(x) + 1)`. Plot it for die rolls and watch it settle at 3.5.

**The central limit theorem:** take `n` samples from almost any distribution with mean μ and standard deviation σ, and compute their mean. Repeat many times. The **distribution of those means** is approximately normal, with mean μ and standard deviation σ/√n, even when the original distribution looks nothing like a bell curve.

Simulating it is one vectorized line: draw a `(n_repeats, n)` array and average along `axis=1` to get `n_repeats` sample means. In the problem set, you'll do this for the very skewed exponential distribution and watch the histogram of means become a bell curve as `n` grows.

## 5. The bootstrap: uncertainty without formulas

You have one dataset and a statistic, say the median. How uncertain is it? The **bootstrap** answers by resampling: draw `n` values **with replacement** from your own data, compute the statistic, and repeat thousands of times. The spread of those values estimates the statistic's uncertainty, and the 2.5th and 97.5th percentiles give an approximate 95% confidence interval.

Vectorized, all resamples happen at once with one index array:

```python
def bootstrap_means(data: np.ndarray, n_resamples: int, rng: np.random.Generator) -> np.ndarray:
    idx = rng.integers(0, len(data), size=(n_resamples, len(data)))   # (B, n) random indices
    return data[idx].mean(axis=1)                                     # one mean per resample
```

```pycon
>>> data = np.random.default_rng(3).exponential(scale=2.0, size=200)
>>> means = bootstrap_means(data, 5_000, np.random.default_rng(4))
>>> means.shape
(5000,)
>>> low, high = np.percentile(means, [2.5, 97.5])
>>> bool(low < data.mean() < high)
True
```

`data[idx]` uses fancy indexing (Lecture 10) with a 2D index array, producing a `(5000, 200)` array of resampled datasets. The bootstrap works for statistics that have no simple formula for their standard error, like the median, a correlation, or a model's accuracy.

## 6. `np.einsum`: index notation as code

`einsum` describes an operation by **naming the axes** of each input and of the output:

- Each input gets a string of letters, one per axis: `"ij"` for a matrix.
- `->` is followed by the output's letters.
- A letter that appears in the inputs but **not** in the output is **summed over**.

```pycon
>>> A = np.arange(6).reshape(2, 3)
>>> B = np.arange(12).reshape(3, 4)
>>> v = np.array([1, 2, 3])
>>> np.einsum("ij->", A), A.sum()
(np.int64(15), np.int64(15))
>>> np.einsum("ij->ji", A).shape
(3, 2)
>>> np.array_equal(np.einsum("ij,jk->ik", A, B), A @ B)
True
>>> np.einsum("i,i->", v, v)
np.int64(14)
>>> np.einsum("i,j->ij", v, v).shape
(3, 3)
>>> np.einsum("ii->", np.eye(3))
np.float64(3.0)
>>> X = np.ones((8, 5, 3)); Y = np.ones((8, 3, 2))
>>> np.einsum("bij,bjk->bik", X, Y).shape
(8, 5, 2)
```

| Operation | Formula | `einsum` |
|---|---|---|
| total | Σᵢⱼ Aᵢⱼ | `"ij->"` |
| transpose | Bⱼᵢ = Aᵢⱼ | `"ij->ji"` |
| matrix product | Cᵢₖ = Σⱼ AᵢⱼBⱼₖ | `"ij,jk->ik"` |
| dot product | Σᵢ uᵢvᵢ | `"i,i->"` |
| outer product | Mᵢⱼ = uᵢvⱼ | `"i,j->ij"` |
| trace | Σᵢ Aᵢᵢ | `"ii->"` |
| batched matrix product | Cᵦᵢₖ = Σⱼ XᵦᵢⱼYᵦⱼₖ | `"bij,bjk->bik"` |

The string is a direct transcription of the index formula, which makes `einsum` ideal for code where the math has many axes. When a plain `@` or `.sum(axis=...)` says the same thing, prefer those: they're more familiar to readers. For long chains of contractions, `optimize=True` lets NumPy choose an efficient order.

## 7. Attention, in shapes

The core of a transformer is **scaled dot-product attention**. For each position in a sequence, it computes a weighted average of "value" vectors, where the weights come from how well that position's "query" matches every position's "key":

$$
\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^\top}{\sqrt{d}}\right) V
$$

With a batch dimension `b`, sequence positions `t` (queries) and `s` (keys), and feature dimension `d`:

1. **Scores:** `np.einsum("btd,bsd->bts", Q, K) / np.sqrt(d)` gives an array of shape `(b, T, T)`, where `T` is the sequence length (both `t` and `s` run over the same `T` positions): the dot product of every query with every key. Note that `d` disappears (summed over).
2. **Causal mask** (for language models, which must not see future tokens): set every score where `s > t` to `-inf`, so `exp(-inf) = 0` gives future positions zero weight. `np.triu(np.ones((T, T), dtype=bool), k=1)` marks exactly those positions.
3. **Weights:** a stable softmax over the last axis (Lecture 12), so each row sums to 1.
4. **Output:** `np.einsum("bts,bsd->btd", weights, V)`, a weighted average of value vectors for each position.

That's the whole mechanism. Multi-head attention runs several of these in parallel with an extra head axis; you'll implement the single-head version in the problem set.

## Cheat sheet

| Task | Code |
|---|---|
| Reproducible generator | `rng = np.random.default_rng(seed)` |
| Independent streams | `children = rng.spawn(n)` |
| Die rolls | `rng.integers(1, 7, size=n)` |
| Weighted sampling | `rng.choice(a, size=k, p=probs)` |
| Shuffled copy | `rng.permutation(x)` |
| Running mean | `np.cumsum(x) / np.arange(1, len(x) + 1)` |
| Bootstrap indices | `rng.integers(0, n, size=(B, n))` |
| Percentile interval | `np.percentile(values, [2.5, 97.5])` |
| Batched matrix product | `np.einsum("bij,bjk->bik", X, Y)` |
| Attention scores | `np.einsum("btd,bsd->bts", Q, K) / np.sqrt(d)` |

## Common mistakes

- `rng.integers(1, 6)` for a die (6 is excluded).
- Seeding parallel workers with `seed + i`.
- `rng.shuffle(x)` and expecting a returned array.
- Bootstrapping **without** replacement (that just reshuffles the same data).
- Forgetting the `1/sqrt(d)` scaling in attention, which makes softmax too peaked for large `d`.
- A causal mask with `k=0`, which also hides each token from itself.

## Read real code

`random.shuffle` in Python's standard library is a short pure-Python implementation of the Fisher-Yates algorithm. Read it (`inspect.getsource(random.Random.shuffle)`). Why does it loop **backwards**, and why does the random index range shrink each step? What would be biased about the naive version, "swap each element with a random position anywhere in the list"?

## Check yourself

1. You want a 95% confidence interval for the **median** of a dataset of 300 values. Describe the bootstrap procedure in three steps.
2. The CLT says the standard deviation of a mean of `n` samples is σ/√n. How many times more samples do you need to halve the error of a Monte Carlo estimate?
3. In `np.einsum("btd,bsd->bts", Q, K)`, which index is summed over, and what does each output element represent?

<details>
<summary>Answers</summary>

1. Draw 300 values with replacement from the data and take their median; repeat thousands of times; take the 2.5th and 97.5th percentiles of those medians.
2. Four times: the error scales with 1/√n, so halving it requires n × 4.
3. `d`, which appears in both inputs but not in the output. Each output element `[b, t, s]` is the dot product of query `t` with key `s` in batch item `b`.

</details>

## Problem set 26

Work in `psets/pset26/`. Use `python_30` imports (for example `softmax` from `python_30.ml`) and your Lecture 14 plotting habits: functions that take an `ax`.

### Problem 1: watch the theorems (`simulate.py`)

```py
def running_mean(x: np.ndarray) -> np.ndarray: ...
def sample_means(rng: np.random.Generator, n: int, n_repeats: int, scale: float = 1.0) -> np.ndarray: ...
def monte_carlo_pi_errors(rng: np.random.Generator, sizes: list[int], n_trials: int = 50) -> np.ndarray: ...
```

- `running_mean` uses `cumsum`, no loops.
- `sample_means` returns `n_repeats` means of `n` exponential samples each (`rng.exponential(scale, size=(n_repeats, n))`), in one vectorized step.
- `monte_carlo_pi_errors` returns, for each size, the mean absolute error of `estimate_pi` over `n_trials` runs. Put the `estimate_pi` function from section 3 into `simulate.py` (type it in yourself, and make sure you understand each line).

`main()` saves `theorems.png`, a figure with six panels in a 2 × 3 grid:

1. the running mean of 10,000 die rolls (`rng.integers(1, 7, size=10_000)`), with a horizontal line at 3.5 (the law of large numbers)
2. four histograms (`density=True`) of 20,000 sample means of the exponential distribution, for `n` = 1, 5, 30 and 200, each overlaid with the normal density predicted by the CLT (mean 1, standard deviation 1/√n). Compute the normal curve yourself with NumPy.
3. the Monte Carlo π error against `n` on log-log axes, for `n` from 10² to 10⁶, with a reference line of slope −1/2

Tests: `running_mean` matches a loop version; `sample_means` has the right shape, and with a large `n_repeats` its mean and standard deviation are close to 1 and 1/√n (use a seeded `rng` and a sensible tolerance).

### Problem 2: bootstrap intervals and their coverage (`bootstrap.py`)

```py
def bootstrap(data: np.ndarray, statistic: Callable, n_resamples: int, rng: np.random.Generator) -> np.ndarray: ...
def percentile_ci(values: np.ndarray, level: float = 0.95) -> tuple[float, float]: ...
```

- `bootstrap` is fully vectorized: it builds one `(n_resamples, n)` index array and calls `statistic(resampled, axis=1)`. It works with any NumPy statistic that takes `axis`, such as `np.mean` and `np.median`.
- `percentile_ci` returns the central interval at the given level.

In `main()`:

1. Draw 100 values from a log-normal distribution (`rng.lognormal(0, 1, size=100)`, a skewed distribution like incomes). Print bootstrap 95% intervals for the mean and the median, and the textbook interval for the mean, `mean ± 1.96 · s / √n`.
2. **Coverage experiment:** the true mean of this log-normal is `exp(1/2)`. Repeat 300 times: draw a fresh sample of 100, compute the bootstrap interval for the mean (2,000 resamples), and record whether it contains the true mean. Print the fraction. Then do the same with samples of 15. (Expect roughly 0.90 and 0.82; your exact numbers depend on the seed.) In `NOTES.md`, explain why the coverage is below 95%, and why it gets worse for small, skewed samples.

### Problem 3: `einsum` and attention (`attention.py`)

**Part A: `einsum` gym.** Write each of these with `np.einsum`, and test each against a plain NumPy version:

1. row sums of a matrix
2. the dot product of each pair of rows in two `(n, d)` arrays, giving shape `(n,)`
3. the bilinear form `xᵀ A y`
4. all pairwise dot products between rows of `(n, d)` and `(m, d)`, giving `(n, m)` (the cross term of your pairwise distances in pset 11)
5. a batch of outer products: `(b, n)` and `(b, m)` give `(b, n, m)`
6. the trace of every matrix in a batch `(b, n, n)`, giving `(b,)`

**Part B: attention.**

```py
def attention(Q: np.ndarray, K: np.ndarray, V: np.ndarray, *, causal: bool = False) -> tuple[np.ndarray, np.ndarray]: ...
```

Inputs have shape `(b, T, d)`. Return `(output, weights)` with shapes `(b, T, d)` and `(b, T, T)`, following the four steps in section 7. Use `einsum` for both products and your stable `softmax`. Check that your `softmax` handles rows containing `-inf` correctly.

Tests (`test_attention.py`):

- shapes, and every row of `weights` sums to 1
- with `causal=True`, every weight above the diagonal is exactly 0, and the output at position 0 equals `V[:, 0]` (the first token can only attend to itself)
- the result matches a straightforward triple-loop implementation on small random inputs
- if every key is identical, the weights are uniform over the allowed positions

### Read real code

Do the `random.shuffle` reading and answer in `NOTES.md`.

### Submit

```bash
$ uv run pytest psets/pset26 -v
$ git add psets/pset26
$ git commit -m "Solve pset 26: LLN and CLT simulations, bootstrap coverage, attention"
```

Done when:

- [ ] `theorems.png` shows all three experiments, clearly labelled
- [ ] Your coverage results and their explanation are in `NOTES.md`
- [ ] `attention` passes every test, including the causal checks
