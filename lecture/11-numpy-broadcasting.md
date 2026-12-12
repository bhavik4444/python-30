# Lecture 11: Broadcasting

> Unit 4 · about 1.5 hours · Builds on: Lectures 9-10 · Used in: almost every line of ML code you'll read

## Why this matters

`X - X.mean(axis=0)`. `X @ W + b`. `logits - logits.max(axis=1, keepdims=True)`. (`@` is the matrix product you met in pset 9.) These lines combine arrays of **different shapes**, and they work because of broadcasting. Broadcasting is what lets ML code be short, but it's also the source of the most dangerous NumPy bugs: code that runs without errors and computes the wrong thing. After this lecture you should be able to predict the result shape of any operation at a glance.

## Today

| Part | Time |
|---|---|
| 1-3: The rules and what happens underneath | 15 min |
| 4: The `(n,)` vs `(n, 1)` bug | 5 min |
| 5: Broadcasting patterns in ML | 20 min |
| Problem set | 50 min |

## 1. The problem broadcasting solves

You want to centre a dataset: subtract each column's mean from that column.

```pycon
>>> import numpy as np
>>> X = np.array([[1.0, 10.0], [2.0, 20.0], [3.0, 30.0]])
>>> col_means = X.mean(axis=0)
>>> col_means
array([ 2., 20.])
>>> X - col_means
array([[ -1., -10.],
       [  0.,   0.],
       [  1.,  10.]])
```

`X.mean(axis=0)` takes the mean down the rows, giving one value per column (Lecture 12 explains `axis` fully). `X` has shape `(3, 2)` and `col_means` has shape `(2,)`. NumPy treats the means as if they were repeated for every row, without your writing a loop and without actually copying them. That's broadcasting.

## 2. The rules

To combine two arrays, NumPy compares their shapes **from the right**, one axis at a time:

1. If one shape has fewer axes, pad it with 1s **on the left**.
2. Two sizes are compatible if they're **equal**, or if **one of them is 1**.
3. An axis of size 1 is stretched to match the other. The result has the larger size on every axis.
4. If any pair is incompatible, you get an error.

Work through `(3, 2) - (2,)`:

```text
X          3 x 2
col_means      2   -> pad to 1 x 2
result     3 x 2   (the 1 is stretched to 3)
```

More examples:

| Shapes | Result | Why |
|---|---|---|
| `(5, 3)` and `(3,)` | `(5, 3)` | `(3,)` becomes `(1, 3)` |
| `(5, 3)` and `(5, 1)` | `(5, 3)` | the 1 stretches to 3 |
| `(4, 1)` and `(1, 3)` | `(4, 3)` | both stretch: an "outer" combination |
| `(2, 1, 3)` and `(4, 1)` | `(2, 4, 3)` | pad to `(1, 4, 1)`, then stretch |
| `(5, 3)` and `(5,)` | error | padded to `(1, 5)`: 3 and 5 don't match |
| scalar and anything | that shape | a scalar is shape `()` |

```pycon
>>> np.broadcast_shapes((2, 1, 3), (4, 1))
(2, 4, 3)
>>> np.ones((5, 3)) + np.ones(5)
Traceback (most recent call last):
  ...
ValueError: operands could not be broadcast together with shapes (5,3) (5,) 
```

The `(5, 3)` and `(5,)` case surprises people: "both have a 5!" But broadcasting aligns shapes **from the right**, so the 5 of the second array lines up with the 3. To subtract one value per *row*, you need shape `(5, 1)`.

## 3. What happens underneath: stride 0

Broadcasting never copies the smaller array. NumPy creates a view whose stride is **0** along the stretched axis, so moving along that axis keeps reading the same memory:

```pycon
>>> row = np.array([1, 2, 3])
>>> big = np.broadcast_to(row, (4, 3))
>>> big.shape, big.strides
((4, 3), (0, 8))
>>> np.shares_memory(big, row)
True
```

Moving down a row in `big` jumps 0 bytes, so every "row" is the same three numbers. This is why broadcasting is fast and memory-free, at least until the **result** is created: `A + B` still allocates an output array of the full broadcast shape.

## 4. The `(n,)` vs `(n, 1)` bug

This bug is famous because it doesn't raise an error:

```pycon
>>> y = np.array([1.0, 2.0, 3.0])
>>> y_pred = np.array([[1.5], [2.5], [2.0]])
>>> (y_pred - y).shape
(3, 3)
>>> float(np.mean((y_pred - y) ** 2))
0.8333333333333334
>>> float(np.mean((y_pred.ravel() - y) ** 2))
0.5
```

Predictions often come out as a column `(n, 1)`, for example from `X @ w` with `w` of shape `(d, 1)`, while labels are `(n,)`. Subtracting them broadcasts to an `(n, n)` matrix of every prediction minus every label, and the "mean squared error" is silently wrong. On a real dataset with 10,000 samples, that's also a 100-million-element array.

**Defences:**

- Say shapes out loud and write them in comments: `# X: (n, d), w: (d,), y: (n,)`.
- Add `assert y_pred.shape == y.shape` before computing a loss.
- Keep vectors 1D unless you have a reason not to, and flatten with `.ravel()` or `.reshape(-1)` at boundaries.

## 5. Broadcasting patterns in ML

### Standardising features

```py
mean = X.mean(axis=0)            # (d,)
std = X.std(axis=0)              # (d,)
Z = (X - mean) / std             # (n, d) with (d,): per-column scaling
```

### Normalising rows: `keepdims=True`

To divide each **row** by its own sum, the sums must be a column `(n, 1)`. `keepdims=True` keeps the reduced axis with size 1:

```pycon
>>> counts = np.array([[1, 3], [1, 1]])
>>> counts / counts.sum(axis=1, keepdims=True)
array([[0.25, 0.75],
       [0.5 , 0.5 ]])
>>> counts / counts.sum(axis=1)
array([[0.25, 1.5 ],
       [0.25, 0.5 ]])
```

Without `keepdims`, the sums have shape `(2,)`, which broadcasts across **columns**: each column is divided by a different row's sum. Again, no error, just wrong numbers.

### Outer products and grids

```pycon
>>> a = np.array([1, 2, 3])
>>> b = np.array([10, 20])
>>> a[:, np.newaxis] * b[np.newaxis, :]
array([[10, 20],
       [20, 40],
       [30, 60]])
```

`(3, 1)` times `(1, 2)` gives every combination: `(3, 2)`. The same trick builds grids of points for plotting decision boundaries (Lecture 14).

### One-hot encoding by comparison

```pycon
>>> labels = np.array([0, 2, 1, 2])
>>> (labels[:, np.newaxis] == np.arange(3)).astype(int)
array([[1, 0, 0],
       [0, 0, 1],
       [0, 1, 0],
       [0, 0, 1]])
```

`(4, 1) == (3,)` broadcasts to `(4, 3)`: each label compared with every class number.

### Pairwise distances

The distance between every point in `A` (`n` points) and every point in `B` (`m` points), each with `d` features:

```pycon
>>> A = np.array([[0.0, 0.0], [1.0, 0.0]])
>>> B = np.array([[0.0, 1.0], [3.0, 4.0], [1.0, 1.0]])
>>> diff = A[:, np.newaxis, :] - B[np.newaxis, :, :]
>>> diff.shape
(2, 3, 2)
>>> np.sqrt((diff**2).sum(axis=-1))
array([[1.        , 5.        , 1.41421356],
       [1.41421356, 4.47213595, 1.        ]])
```

`(2, 1, 2) - (1, 3, 2)` gives `(2, 3, 2)`: every point of `A` minus every point of `B`, feature by feature. Squaring, summing over the last axis and taking the square root gives the `(n, m)` distance matrix. This one line is the heart of k-nearest neighbours, k-means and many attention variants.

Its weakness is memory: the intermediate `diff` has `n * m * d` elements. For large inputs there's a trick using matrix multiplication, since `|a - b|^2 = |a|^2 + |b|^2 - 2 a·b`. You'll implement it in the problem set.

## How to debug a broadcasting expression

1. Write the shape of every array next to it.
2. Align the shapes on the right and check each pair.
3. In the REPL, print `.shape` of each intermediate result.
4. Use `np.broadcast_shapes(...)` to check without computing anything.
5. Put `assert` statements on shapes at function boundaries.

## Cheat sheet

| Goal | Code |
|---|---|
| Per-column operation on `(n, d)` | `X - X.mean(axis=0)` |
| Per-row operation | `X / X.sum(axis=1, keepdims=True)` |
| Column vector from 1D | `v[:, np.newaxis]` |
| All pairs (outer) | `a[:, None] * b[None, :]` |
| All pairwise differences | `A[:, None, :] - B[None, :, :]` |
| One-hot | `y[:, None] == np.arange(k)` |
| Check a result shape | `np.broadcast_shapes(s1, s2)` |

## Common mistakes

- `(n, 1) - (n,)` producing `(n, n)`.
- Forgetting `keepdims=True` for per-row operations.
- Assuming "both have a 5 in them" means shapes are compatible.
- Huge intermediate arrays from careless 3D broadcasting.

## Read real code

`np.broadcast_to` is written in Python. Read its source (Ctrl+click it in VS Code) and follow it to the helper that builds the result. Find where it creates a view instead of copying, and the reason the result is read-only. Why would writing into a stride-0 view be dangerous?

## Check yourself

1. What's the shape of `np.zeros((8, 1, 6)) + np.zeros((7, 1))`?
2. `W` has shape `(d, k)`, `X` has shape `(n, d)` and `b` has shape `(k,)`. What's the shape of `X @ W + b`, and which rule makes it work?
3. Why is `np.broadcast_to(x, big_shape)` read-only?

<details>
<summary>Answers</summary>

1. `(8, 7, 6)`. Pad `(7, 1)` to `(1, 7, 1)`; then 8 with 1, 1 with 7, 6 with 1.
2. `X @ W` is `(n, k)`; adding `(k,)` pads it to `(1, k)` and stretches it over the `n` rows. The same bias is added to every sample.
3. Many positions in the view share one memory location (stride 0). Writing to one of them would change all of them at once.

</details>

## Problem set 11: k-nearest neighbours from scratch

k-nearest neighbours (kNN) classifies a point by finding the `k` closest training points and taking a majority vote of their labels. There's no training step, just distances, which makes it a perfect broadcasting exercise.

Work in `psets/pset11/knn.py` with tests in `test_knn.py`. **No Python loops over samples anywhere.** Loops over the small list of `k` values in `main()` are fine.

### Part 1: data

```py
def make_blobs(n_per_class: int, centers: np.ndarray, std: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]: ...
```

`centers` has shape `(n_classes, 2)`. Return `X` with shape `(n_per_class * n_classes, 2)`, where each class's points are normally distributed around its centre with standard deviation `std`, and `y` with shape `(n_per_class * n_classes,)` holding class labels `0, 1, 2, ...`. Build the points for all classes in one broadcasting expression (generate the noise with shape `(n_classes, n_per_class, 2)`, add the centres, then reshape). For `y`, `np.repeat(np.arange(3), 2)` gives `array([0, 0, 1, 1, 2, 2])`: each value repeated in place, which is exactly the label layout you need.

### Part 2: scaling

```py
def fit_standardizer(X: np.ndarray) -> tuple[np.ndarray, np.ndarray]: ...
def standardize(X: np.ndarray, mean: np.ndarray, std: np.ndarray) -> np.ndarray: ...
```

`fit_standardizer` returns per-column means and standard deviations. `standardize` applies them. A column with standard deviation 0 must not produce NaN or inf: leave it centred but unscaled. Test that standardized training data has column means close to 0 and standard deviations close to 1 (`np.allclose`).

Why two functions instead of one? Because test data must be scaled with the **training** set's mean and std. Lecture 28 explains why (data leakage).

### Part 3: distances

```py
def pairwise_sq_distances(A: np.ndarray, B: np.ndarray) -> np.ndarray: ...
def pairwise_sq_distances_fast(A: np.ndarray, B: np.ndarray) -> np.ndarray: ...
```

- The first uses the 3D broadcasting from the lecture and returns squared distances with shape `(n, m)`.
- The second uses `|a|^2 + |b|^2 - 2 a·b`: compute the squared row norms of `A` and `B` and the matrix of dot products `A @ B.T`, then combine them with broadcasting. Tiny negative values can appear because of floating-point error; clip them to 0.
- Test both against a slow double loop on a small random input with `np.allclose`.
- In `main()`, time both on 1,000 × 800 points with 20 features. Before running, work out how many megabytes the 3D intermediate array of the first version needs (1,000 × 800 × 20 float64 values, 8 bytes each). Which version is faster, and why does the second use much less memory?

### Part 4: predict

```py
def knn_predict(X_train: np.ndarray, y_train: np.ndarray, X_test: np.ndarray, k: int) -> np.ndarray: ...
def accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float: ...
```

1. Compute the distance matrix from test points to training points.
2. `np.argsort(D, axis=1)[:, :k]` gives the indices of the `k` nearest training points for each test point: shape `(m, k)`.
3. `y_train[neighbour_idx]` gives their labels, also `(m, k)` (fancy indexing works with 2D index arrays).
4. Count votes **without loops**: with `n_classes = y_train.max() + 1`, compare the `(m, k)` labels with `np.arange(n_classes)` using broadcasting to get an `(m, k, n_classes)` boolean array, then sum over the `k` axis. Take `argmax(axis=1)` of the counts. Ties go to the smallest class number, which is what `argmax` does naturally.

Tests: a tiny hand-made dataset where you know the answer for `k=1` and `k=3`, and a check that predicting the training set with `k=1` gives 100% accuracy.

### Part 5: experiment

In `main()`:

1. Make three blobs with centres `(0, 0)`, `(3, 3)` and `(0, 4)`, 100 points each, `std=1.0`, seed 0.
2. Shuffle with `rng.permutation`, use the first 80% for training and the rest for testing.
3. Standardize using the training statistics only.
4. Print the test accuracy for `k` in `[1, 3, 5, 15, 51]`.

In `NOTES.md`, explain what happens to accuracy as `k` grows very large, and why.

### Read real code

Do the `np.broadcast_to` reading and add your answer to `NOTES.md`.

### Submit

```bash
$ uv run pytest psets/pset11 -v
$ git add psets/pset11
$ git commit -m "Solve pset 11: kNN with broadcasting"
```

Done when:

- [ ] No loops over samples
- [ ] Both distance functions match the slow version
- [ ] The vote-counting step is a single broadcasting expression plus a sum
- [ ] `NOTES.md` explains the timing, the memory difference and the effect of `k`
