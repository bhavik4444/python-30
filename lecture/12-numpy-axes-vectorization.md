# Lecture 12: Axes, reductions and vectorization

> Unit 4 · about 1.5 hours · Builds on: Lectures 9-11 · Used in: every loss function, metric and training loop

## Why this matters

ML code is full of reductions: the mean of a batch, the loss summed over samples, the predicted class as the `argmax` over classes. Every one of them takes an `axis` argument, and getting the axis wrong gives an answer with the wrong shape, or worse, the right shape and the wrong meaning. This lecture also covers turning Python loops into array code and the numerical tricks that keep softmax and cross-entropy from producing `nan`, the exact functions you'll implement in the problem set.

## Today

| Part | Time |
|---|---|
| 1-2: The `axis` argument and reductions | 15 min |
| 3-4: Sorting, counting, ufuncs | 10 min |
| 5: Vectorizing loops and timing them | 10 min |
| 6: Numerical stability: softmax and log-sum-exp | 10 min |
| Problem set | 45 min |

## 1. `axis` is the axis that disappears

```pycon
>>> import numpy as np
>>> X = np.array([[1, 2, 3],
...               [4, 5, 6]])
>>> X.sum(axis=0)
array([5, 7, 9])
>>> X.sum(axis=1)
array([ 6, 15])
>>> X.sum()
np.int64(21)
```

The rule that never fails: **the axis you name is the one that gets collapsed**. `X` has shape `(2, 3)`.

- `axis=0` collapses the rows: you get one value per column, shape `(3,)`.
- `axis=1` collapses the columns: one value per row, shape `(2,)`.
- No axis collapses everything into one number.

For a dataset `X` with shape `(n_samples, n_features)`, `axis=0` means "over samples" (per-feature statistics) and `axis=1` means "over features" (per-sample values). Negative axes count from the end: `axis=-1` is always the last axis.

### Several axes at once

```pycon
>>> images = np.ones((32, 28, 28, 3))
>>> images.mean(axis=(0, 1, 2)).shape
(3,)
>>> images.sum(axis=(1, 2, 3)).shape
(32,)
```

For a batch of images `(batch, height, width, channels)`, `axis=(0, 1, 2)` gives one mean per colour channel, the numbers used to normalise image datasets. `axis=(1, 2, 3)` gives one total per image.

### `keepdims` makes results broadcast-ready

```pycon
>>> X.sum(axis=1, keepdims=True).shape
(2, 1)
>>> X.mean(axis=-1)
array([2., 5.])
```

As Lecture 11 showed, keeping the collapsed axis with size 1 lets you combine the result with the original array per row: `X - X.mean(axis=1, keepdims=True)`.

## 2. The reductions you'll use

| Function | Returns |
|---|---|
| `sum`, `mean`, `prod` | totals, averages, products |
| `std`, `var` | spread (see the note on `ddof` below) |
| `min`, `max` | extreme values |
| `argmin`, `argmax` | **positions** of the extremes |
| `any`, `all` | logical reductions of boolean arrays |
| `np.median`, `np.percentile`, `np.quantile` | order statistics |

### `argmax`: from scores to predictions

```pycon
>>> logits = np.array([[2.0, 1.0, 0.1],
...                    [0.5, 2.5, 2.5]])
>>> logits.argmax(axis=1)
array([0, 1])
>>> logits.max(axis=1)
array([2. , 2.5])
```

A classifier outputs one score per class per sample, `(n, n_classes)`. `argmax(axis=1)` gives the predicted class for each sample. When there's a tie (the second row, `[0.5, 2.5, 2.5]`), `argmax` returns the **first** position.

### `std` and `ddof`

```pycon
>>> v = np.array([2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0])
>>> float(v.std()), float(v.std(ddof=1))
(2.0, 2.138089935299395)
```

NumPy divides by `n` by default (the population standard deviation). `ddof=1` divides by `n - 1` (the sample standard deviation, used in statistics). pandas uses `ddof=1` by default, so NumPy and pandas give slightly different answers on the same data. Neither is wrong; know which one you're computing.

### Cumulative versions keep the shape

```pycon
>>> np.cumsum([1, 2, 3, 4])
array([ 1,  3,  6, 10])
```

`cumsum`, `cumprod` and friends return running totals with the same shape as the input. A cumulative sum turns "sum of any window" into a subtraction of two prefix sums, a trick you'll use in the problem set.

## 3. Sorting and counting along axes

```pycon
>>> scores = np.array([[3, 1, 2], [9, 7, 8]])
>>> np.sort(scores, axis=1)
array([[1, 2, 3],
       [7, 8, 9]])
>>> np.argsort(-scores, axis=1)[:, :2]
array([[0, 2],
       [0, 2]])
>>> labels = np.array([2, 0, 2, 1, 2])
>>> np.unique(labels, return_counts=True)
(array([0, 1, 2]), array([1, 1, 3]))
>>> np.bincount(labels, minlength=4)
array([1, 1, 3, 0])
```

- `np.sort` and `np.argsort` sort along the last axis by default. To sort in descending order, sort the negated values, as above, where `argsort(-scores)[:, :2]` gives each row's top-2 positions.
- `np.unique(..., return_counts=True)` gives the distinct values and how often each appears.
- `np.bincount` counts how many times each non-negative integer appears, with `minlength` making sure every class gets a slot even if its count is 0. It's the fastest way to count labels.

## 4. ufuncs: element-wise functions in C

A **ufunc** ("universal function") applies an operation element by element in compiled code: `np.exp`, `np.log`, `np.sqrt`, `np.abs`, `np.maximum`, and the arithmetic operators themselves.

```pycon
>>> z = np.array([-2.0, 0.5, 3.0])
>>> np.maximum(z, 0)
array([0. , 0.5, 3. ])
>>> np.max(z)
np.float64(3.0)
>>> np.exp(np.array([0.0, 1.0]))
array([1.        , 2.71828183])
```

Don't confuse `np.maximum(a, b)`, which compares two arrays element by element (this line is the ReLU activation), with `np.max(a)`, which reduces one array to its largest value.

### The repeated-index trap and `np.add.at`

```pycon
>>> counts = np.zeros(3, dtype=int)
>>> idx = np.array([0, 2, 2, 2])
>>> counts[idx] += 1
>>> counts
array([1, 0, 1])
>>> counts = np.zeros(3, dtype=int)
>>> np.add.at(counts, idx, 1)
>>> counts
array([1, 0, 3])
```

`counts[idx] += 1` reads `counts[idx]`, adds 1, and writes back. Index 2 appears three times, but each write stores the same "0 + 1", so the result is 1, not 3. `np.add.at` performs the additions one by one, which handles repeated indices correctly. You'll need this (or `bincount`) to build a confusion matrix without loops.

## 5. Vectorization: from loops to array expressions

A recipe for removing a loop:

1. Identify what the loop runs over (samples, features, time steps).
2. Write the work done in one iteration as an operation on whole arrays along that axis.
3. Replace accumulations (`total += ...`) with a reduction (`.sum(axis=...)`).
4. Check shapes at each step, then check the result against the loop version on a small input.

```python
import numpy as np


def mse_loop(y: np.ndarray, y_pred: np.ndarray) -> float:
    total = 0.0
    for a, b in zip(y, y_pred, strict=True):
        total += (a - b) ** 2
    return total / len(y)


def mse(y: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean((y - y_pred) ** 2))
```

### Timing

Measure, don't guess. The `timeit` module runs a function many times and reports the total:

```py
import timeit

y = np.random.default_rng(0).normal(size=100_000)
y_pred = y + 0.1

loop_time = timeit.timeit(lambda: mse_loop(y, y_pred), number=10) / 10
vec_time = timeit.timeit(lambda: mse(y, y_pred), number=10) / 10
print(f"loop {loop_time * 1e3:.1f} ms, vectorized {vec_time * 1e3:.2f} ms, "
      f"speedup {loop_time / vec_time:.0f}x")
```

From the terminal, `uv run python -m timeit -s "import numpy as np; x = np.ones(10**6)" "x.sum()"` times a one-liner. Expect speedups of 10-200x for typical vectorized code.

## 6. Numerical stability

Floats have limits. `np.exp(710)` is already `inf` in float64 and `np.exp(89)` overflows float32. Logits (raw model scores) can easily be in the hundreds, so naive formulas break.

### Softmax

Softmax turns scores into probabilities: `softmax(z)_i = exp(z_i) / sum_j exp(z_j)`.

```pycon
>>> big = np.array([1000.0, 1001.0])
>>> with np.errstate(over="ignore", invalid="ignore"):
...     naive = np.exp(big) / np.exp(big).sum()
...
>>> naive
array([nan, nan])
>>> shifted = big - big.max()
>>> np.exp(shifted) / np.exp(shifted).sum()
array([0.26894142, 0.73105858])
```

`exp(1000)` overflows to `inf`, and `inf / inf` is `nan`. The fix uses a property of softmax: subtracting the same constant from every score doesn't change the result, because the constant cancels between the top and the bottom of the fraction. Subtract the maximum, and the largest exponent becomes `exp(0) = 1`, so nothing can overflow. (`np.errstate` just silences NumPy's overflow warnings for the demonstration; Lecture 18 explains `with` blocks.)

### log-sum-exp and cross-entropy

Cross-entropy needs `log(softmax(z))`. Computing softmax and then taking the log can produce `log(0) = -inf` when a probability underflows to 0. Instead, work in log space with the **log-sum-exp** trick, where `m = max(z)`:

$$
\log \sum_j e^{z_j} = m + \log \sum_j e^{z_j - m}
$$

So the log-probability of class `i` is `z_i - logsumexp(z)`, computed without ever forming tiny probabilities. The cross-entropy loss for a sample with true class `y` is `-(z_y - logsumexp(z))`, which you'll compute for a whole batch with the gather idiom from Lecture 10. Every deep learning library computes cross-entropy from logits this way, which is why PyTorch's `CrossEntropyLoss` takes raw scores rather than probabilities.

## Cheat sheet

| Goal | Code |
|---|---|
| Per-feature statistic of `X` `(n, d)` | `X.mean(axis=0)` |
| Per-sample statistic | `X.sum(axis=1)` |
| Keep the axis for broadcasting | `keepdims=True` |
| Predicted classes | `logits.argmax(axis=1)` |
| Top-k per row | `np.argsort(-S, axis=1)[:, :k]` |
| Count labels | `np.bincount(y, minlength=k)` |
| ReLU | `np.maximum(z, 0)` |
| Accumulate with repeated indices | `np.add.at(arr, idx, values)` |
| Stable softmax | `e = np.exp(z - z.max(axis=1, keepdims=True)); e / e.sum(axis=1, keepdims=True)` |
| Time a function | `timeit.timeit(lambda: f(x), number=10)` |

## Common mistakes

- Using `axis=1` when you meant per-feature (`axis=0`).
- `np.max` where you meant `np.maximum`.
- `counts[idx] += 1` with repeated indices.
- Naive softmax that returns `nan` on large logits.
- Comparing NumPy's `std` with pandas' and thinking one of them is buggy.

## Read real code

`np.average` is a pure-Python function that supports weights and an `axis`. Open its source. Find how it checks that the weights' shape matches the data along the chosen axis, and how it computes the weighted sum. Notice that it uses `np.multiply` and `.sum(axis=...)`, exactly the tools from this lecture.

## Check yourself

1. `P` has shape `(64, 10)`: probabilities for 64 samples and 10 classes. What do `P.sum(axis=1)` and `P.sum(axis=0)` mean, and which one should be all ones?
2. Why does subtracting the row maximum not change the softmax output?
3. `X` is `(n, d)`. Write one expression that centres every **row** to have mean zero.

<details>
<summary>Answers</summary>

1. `P.sum(axis=1)` (shape `(64,)`) is the total probability for each sample, and must be all ones. `P.sum(axis=0)` (shape `(10,)`) is the total probability mass assigned to each class across the batch.
2. `exp(z_i - m) / sum_j exp(z_j - m) = exp(-m) exp(z_i) / (exp(-m) sum_j exp(z_j))`, and the `exp(-m)` factors cancel.
3. `X - X.mean(axis=1, keepdims=True)`.

</details>

## Problem set 12

Work in `psets/pset12/`.

### Problem 1: softmax and cross-entropy (`losses.py`)

```py
def softmax(logits: np.ndarray) -> np.ndarray: ...
def log_softmax(logits: np.ndarray) -> np.ndarray: ...
def cross_entropy(logits: np.ndarray, labels: np.ndarray) -> float: ...
def accuracy(logits: np.ndarray, labels: np.ndarray) -> float: ...
```

- `logits` has shape `(n, n_classes)`, `labels` has shape `(n,)` with integer classes.
- `softmax` and `log_softmax` are numerically stable and work row by row.
- `cross_entropy` returns the **mean** loss over the batch, computed from `log_softmax` and the gather idiom. Don't compute `np.log(softmax(...))`.
- `accuracy` returns the fraction of rows whose `argmax` equals the label, as a Python float.

Tests (`test_losses.py`):

- every row of `softmax` sums to 1 (`np.allclose`), and all values are between 0 and 1
- for small random logits, `softmax` matches the naive formula
- logits like `[[1000.0, 1001.0, 999.0]]` give no `nan` or `inf` in `softmax`, `log_softmax` or `cross_entropy`
- adding the same constant to every logit in a row doesn't change `softmax`
- `cross_entropy(np.zeros((1, 3)), np.array([0]))` equals `log(3)` (with `pytest.approx`); explain in a comment why
- a perfectly confident correct prediction (logits `[[100, 0, 0]]`, label 0) gives a loss near 0, and a confident wrong one gives a large loss

### Problem 2: loops to vectors (`vectorize.py`)

Copy these loop versions into `vectorize.py`. Write a vectorized version of each, with the same name minus `_loop`, using no Python loops.

```python
import numpy as np


def one_hot_loop(labels: np.ndarray, n_classes: int) -> np.ndarray:
    out = np.zeros((len(labels), n_classes))
    for i, label in enumerate(labels):
        out[i, label] = 1.0
    return out


def moving_average_loop(x: np.ndarray, window: int) -> np.ndarray:
    out = np.empty(len(x) - window + 1)
    for i in range(len(out)):
        out[i] = x[i : i + window].mean()
    return out


def confusion_matrix_loop(y_true: np.ndarray, y_pred: np.ndarray, n_classes: int) -> np.ndarray:
    cm = np.zeros((n_classes, n_classes), dtype=int)
    for t, p in zip(y_true, y_pred, strict=True):
        cm[t, p] += 1
    return cm


def standardize_loop(X: np.ndarray) -> np.ndarray:
    out = np.empty_like(X, dtype=float)
    for j in range(X.shape[1]):
        col = X[:, j]
        for i in range(X.shape[0]):
            out[i, j] = (col[i] - col.mean()) / col.std()
    return out
```

**Hints**

- `one_hot`: there are two good answers, the broadcasting comparison from Lecture 11 or fancy-index assignment with the gather pattern.
- `moving_average`: with `c = np.cumsum(x)`, the sum of `x[i : i + w]` is a difference of two entries of `c` (watch the first window). Or look up `np.convolve`.
- `confusion_matrix`: use `np.add.at`, or turn each `(t, p)` pair into a single number `t * n_classes + p`, count with `np.bincount`, and reshape.
- `standardize_loop` has a hidden performance bug beyond the double loop: how many times does it compute `col.mean()`?

Tests (`test_vectorize.py`): each vectorized function matches its loop version on random inputs (`np.allclose` or `np.array_equal`), including edge cases (window equal to the length, a class that never appears).

In `main()`, time each pair with `timeit` on large inputs (`n = 100_000` for the 1D functions, `2_000 × 50` for `standardize`) and print a table of speedups. Compare **time per call**: divide each total by its `number`. Use a small `number` for the loop versions (`standardize_loop` takes about a second per call, so `number=3` is plenty) and a larger one, such as 100, for the fast versions. Copy the table into `NOTES.md` with one sentence on which speedup surprised you most.

### Read real code

Do the `np.average` reading. In `NOTES.md`, write how `np.average` handles `weights` whose shape doesn't match the data, and what it does when the weights sum to zero.

### Submit

```bash
$ uv run pytest psets/pset12 -v
$ git add psets/pset12
$ git commit -m "Solve pset 12: stable softmax and cross-entropy, vectorized loops"
```

Done when:

- [ ] No `nan` for huge logits, and the test proves it
- [ ] All four vectorized functions match the loop versions
- [ ] `NOTES.md` has your timing table
