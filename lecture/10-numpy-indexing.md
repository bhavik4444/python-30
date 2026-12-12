# Lecture 10: Indexing, masks and views

> Unit 4 · about 1.5 hours · Builds on: Lecture 9 · Used in: every data-cleaning and ML step from here on

## Why this matters

Selecting data is half of all data work: the rows where the label is 1, the readings above a threshold, the probability of the correct class for every sample. NumPy has three kinds of indexing (basic slicing, boolean masks and integer arrays), and each one behaves differently with respect to views and copies. Mixing them up produces bugs where your "cleaned" data silently isn't.

## Today

| Part | Time |
|---|---|
| 1-2: Basic indexing and slicing in n dimensions | 10 min |
| 3-4: Boolean masks, `np.where` | 15 min |
| 5-6: Integer-array (fancy) indexing, the gather idiom | 10 min |
| 7-8: Views vs copies revisited, NaN handling | 10 min |
| Problem set | 45 min |

## 1. Basic indexing in n dimensions

```pycon
>>> import numpy as np
>>> a = np.arange(12).reshape(3, 4)
>>> a
array([[ 0,  1,  2,  3],
       [ 4,  5,  6,  7],
       [ 8,  9, 10, 11]])
>>> a[1, 2]
np.int64(6)
>>> a[1]
array([4, 5, 6, 7])
>>> a[:, 1]
array([1, 5, 9])
>>> a[::2, ::-1]
array([[ 3,  2,  1,  0],
       [11, 10,  9,  8]])
>>> a[..., -1]
array([ 3,  7, 11])
```

- Separate axes with commas: `a[row, col]`. Writing `a[1][2]` works too, but it builds a temporary row first; `a[1, 2]` is the NumPy way.
- Each axis takes an index or a slice `start:stop:step`, exactly like list slicing.
- `...` (ellipsis) means "all the remaining axes". `x[..., 0]` takes the first channel of an image batch whatever its number of dimensions.

### An integer index drops an axis; a slice keeps it

```pycon
>>> a[:, 1].shape, a[:, 1:2].shape
((3,), (3, 1))
>>> a[:, 1:2]
array([[1],
       [5],
       [9]])
```

`a[:, 1]` picks one column and gives a 1D array. `a[:, 1:2]` takes a slice of width one and keeps the 2D shape. When your later code expects a column vector, this difference matters (Lecture 11).

## 2. Assigning through slices

Basic slices are **views** (Lecture 9), so assigning to a slice writes into the original array:

```pycon
>>> b = a.copy()
>>> b[0, :] = 0
>>> b[:, -1] = [100, 200, 300]
>>> b
array([[  0,   0,   0, 100],
       [  4,   5,   6, 200],
       [  8,   9,  10, 300]])
```

A single value is spread over the whole slice; an array must fit the slice's shape.

## 3. Boolean masks

A comparison on an array produces an array of booleans, one per element. Using that **mask** as an index selects the elements where it's `True`:

```pycon
>>> scores = np.array([55, 92, 78, 40, 88])
>>> passed = scores >= 60
>>> passed
array([False,  True,  True, False,  True])
>>> scores[passed]
array([92, 78, 88])
>>> passed.sum(), passed.mean()
(np.int64(3), np.float64(0.6))
```

`True` counts as 1 and `False` as 0, so `mask.sum()` counts matches and `mask.mean()` gives the fraction. You'll use `(predictions == labels).mean()` to compute accuracy.

### Combining conditions: `&`, `|`, `~`, with parentheses

```pycon
>>> scores[(scores > 50) & (scores < 90)]
array([55, 78, 88])
>>> scores[~passed]
array([55, 40])
>>> (scores > 50) and (scores < 90)
Traceback (most recent call last):
  ...
ValueError: The truth value of an array with more than one element is ambiguous. Use a.any() or a.all()
```

- Use `&` (and), `|` (or) and `~` (not) element by element. Python's `and`, `or` and `not` ask for **one** True or False for the whole array, which NumPy refuses to guess.
- The parentheses are required: `&` binds more tightly than `>`, so `scores > 50 & scores < 90` means something else entirely.

### Masks select rows too

```pycon
>>> X = np.array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]])
>>> y = np.array([0, 1, 1])
>>> X[y == 1]
array([[3., 4.],
       [5., 6.]])
```

A 1D mask of length `n_samples` picks whole rows. "All the samples of class 1" is one line.

### Assigning through a mask

```pycon
>>> s = scores.copy()
>>> s[s < 60] = 60
>>> s
array([60, 92, 78, 60, 88])
```

This changes `s` in place: every element below 60 becomes 60.

## 4. `np.where`

`np.where` has two forms:

```pycon
>>> np.where(scores >= 60, "pass", "fail")
array(['fail', 'pass', 'pass', 'fail', 'pass'], dtype='<U4')
>>> np.where(scores >= 60)
(array([1, 2, 4]),)
```

- With three arguments, it's an element-wise if/else: take from the second argument where the condition is true and from the third where it's false. The result is a new array. (`dtype='<U4'` means Unicode strings of up to 4 characters.)
- With one argument, it returns the **indices** where the condition is true, as a tuple with one array per axis. `np.nonzero(mask)` does the same.

## 5. Integer-array ("fancy") indexing

Indexing with a list or array of integers picks those positions, in that order:

```pycon
>>> a[[2, 0]]
array([[ 8,  9, 10, 11],
       [ 0,  1,  2,  3]])
>>> a[[0, 1, 2], [3, 2, 1]]
array([3, 6, 9])
```

- `a[[2, 0]]` takes rows 2 and 0. With a random permutation of row indices, this is how you shuffle a dataset: `X[perm], y[perm]` shuffles samples and labels together.
- Two index arrays are paired element by element: `a[[0, 1, 2], [3, 2, 1]]` picks `(0, 3)`, `(1, 2)` and `(2, 1)`.

`np.argsort` returns the indices that would sort an array, which you then use as a fancy index:

```pycon
>>> order = np.argsort(scores)
>>> order
array([3, 0, 2, 4, 1])
>>> scores[order]
array([40, 55, 78, 88, 92])
>>> scores[order[::-1][:2]]
array([92, 88])
```

The last line is a top-k pattern: reverse the ascending order and take the first `k`.

## 6. The gather idiom

A classifier outputs a probability for every class, for every sample: shape `(n_samples, n_classes)`. Computing the loss needs **the probability of the correct class** for each sample. Pair the row numbers with the labels:

```pycon
>>> probs = np.array([[0.7, 0.2, 0.1],
...                   [0.1, 0.8, 0.1],
...                   [0.3, 0.3, 0.4]])
>>> labels = np.array([0, 2, 2])
>>> probs[np.arange(3), labels]
array([0.7, 0.1, 0.4])
```

Row 0 takes column 0, row 1 takes column 2, row 2 takes column 2. You'll see `probs[np.arange(n), y]` in almost every cross-entropy implementation, including in PyTorch code.

## 7. Views vs copies, the full rule

| Indexing | Result |
|---|---|
| basic: integers and slices | a **view** |
| boolean mask | a **copy** |
| integer array (fancy) | a **copy** |

Masks and fancy indexes can pick arbitrary elements in arbitrary order, which can't be described as a new shape and strides on the same memory, so NumPy must copy them into a new block.

Assigning through them still works (`s[s < 60] = 60`), because assignment calls a different operation that writes directly into the original. The trap is **chained** indexing:

```pycon
>>> c = scores.copy()
>>> c[c > 80][0] = 0
>>> c
array([55, 92, 78, 40, 88])
>>> np.shares_memory(c[c > 80], c), np.shares_memory(c[1:3], c)
(False, True)
```

`c[c > 80]` makes a copy, and `[0] = 0` changes that temporary copy, which is then thrown away. Do the selection and the assignment in one step, `c[c > 80] = 0`, or compute the positions first: `np.flatnonzero(mask)` returns the indices where a boolean array is `True` (for a 1D array, `np.flatnonzero(c > 80)` gives the positions of the values above 80), so `idx = np.flatnonzero(c > 80); c[idx[0]] = 0` changes the first one.

## 8. Missing values: NaN

Real data has gaps, stored as `np.nan` ("not a number", a special float value).

```pycon
>>> x = np.array([1.0, np.nan, 3.0])
>>> np.nan == np.nan
False
>>> x.sum(), np.nansum(x), np.nanmean(x)
(np.float64(nan), np.float64(4.0), np.float64(2.0))
>>> np.isnan(x)
array([False,  True, False])
>>> np.where(np.isnan(x), 0.0, x)
array([1., 0., 3.])
>>> np.clip(np.array([-5, 3, 12]), 0, 10)
array([ 0,  3, 10])
```

- NaN is not equal to anything, **including itself**, so `x == np.nan` finds nothing. Always use `np.isnan`.
- NaN spreads: any arithmetic involving NaN gives NaN, so one missing value turns a sum into NaN. The `np.nan*` functions ignore missing values.
- NaN is a float, so integer arrays can't hold it.
- `np.clip(x, low, high)` limits values to a range.

## Cheat sheet

| Task | Code |
|---|---|
| Element | `a[i, j]` |
| Column as 1D / as 2D | `a[:, j]` / `a[:, j:j+1]` |
| Rows matching a condition | `X[y == 1]` |
| Combine conditions | `(a > 0) & (a < 5)`, `\|`, `~` |
| Count / fraction matching | `mask.sum()`, `mask.mean()` |
| Replace where | `np.where(cond, a, b)` or `a[cond] = v` |
| Positions where | `np.flatnonzero(cond)` |
| Reorder rows | `X[idx]` |
| Probability of the true class | `probs[np.arange(n), y]` |
| Sort indices / top-k | `np.argsort(x)`, `x[np.argsort(x)[::-1][:k]]` |
| Missing values | `np.isnan(x)`, `np.nanmean(x)` |
| Limit to a range | `np.clip(x, lo, hi)` |

## Common mistakes

- `and`/`or` instead of `&`/`|`, or forgetting the parentheses.
- `x == np.nan` instead of `np.isnan(x)`.
- Chained assignment like `x[mask][0] = 0` that silently does nothing.
- Expecting a mask selection to be a view and modifying it, thinking the original changes.
- Losing a dimension with `a[:, j]` when the next step expects a column.

## Read real code

`np.nanmean` is written in Python. Open it (Ctrl+click `nanmean` in VS Code, or `import inspect; print(inspect.getsource(np.nanmean))`). Find where it replaces NaNs, how it counts the non-NaN values, and what happens when a whole column is NaN. It uses exactly the masking ideas from this lecture.

## Check yourself

1. `X` has shape `(100, 5)` and `y` has shape `(100,)` with values 0 and 1. What's the shape of `X[y == 0]` if 40 labels are 0? And of `X[:, y == 0]`?
2. Why does `x[x > 0][0] = 99` leave `x` unchanged?
3. How do you count the NaNs in each column of `X`?

<details>
<summary>Answers</summary>

1. `(40, 5)`. The second one raises `IndexError`, because the mask has length 100 but axis 1 has length 5. A mask must match the axis it indexes.
2. `x[x > 0]` is a copy. The assignment changes the temporary copy, not `x`.
3. `np.isnan(X).sum(axis=0)`. Lecture 12 covers `axis`; for now, read it as "sum down each column".

</details>

## Problem set 10: sensor cleanup

Work in `psets/pset10/`. Start `sensors.py` with this data generator (it's provided input, not part of your solution):

```python
import numpy as np


def make_readings(seed: int = 7, n_rows: int = 200) -> np.ndarray:
    """Simulated readings from 4 sensors, with missing values and spikes."""
    rng = np.random.default_rng(seed)
    means = np.array([20.0, 50.0, 100.0, 5.0])
    stds = np.array([2.0, 5.0, 10.0, 1.0])
    X = rng.normal(means, stds, size=(n_rows, 4))
    spikes = rng.random(X.shape) < 0.01
    X[spikes] *= 10
    missing = rng.random(X.shape) < 0.03
    X[missing] = np.nan
    return X
```

Implement these functions. None of them may modify its input array; each returns new arrays. Loops over the **4 columns** are allowed in this problem set (Lecture 11 shows how to remove them). Loops over the 200 **rows** are not.

```py
def nan_report(X: np.ndarray) -> dict: ...
def fill_missing(X: np.ndarray) -> np.ndarray: ...
def clip_outliers(X: np.ndarray, z: float = 3.0) -> np.ndarray: ...
def top_k_rows(X: np.ndarray, col: int, k: int) -> np.ndarray: ...
def split_by_threshold(X: np.ndarray, col: int, threshold: float) -> tuple[np.ndarray, np.ndarray]: ...
def true_class_probs(probs: np.ndarray, labels: np.ndarray) -> np.ndarray: ...
```

1. `nan_report` returns `{"per_column": [...], "rows_with_any_nan": int, "fraction_missing": float}`: the number of NaNs in each column, the number of rows containing at least one NaN, and the fraction of all values that are NaN. Use plain Python ints and floats in the result (`int(...)`, `float(...)`) so it could be saved as JSON.
2. `fill_missing` replaces each NaN with the mean of the non-missing values in its column.
3. `clip_outliers` computes each column's mean and standard deviation ignoring NaNs (`np.nanmean`, `np.nanstd`) and clips the values in that column to `mean ± z * std`. NaNs stay NaN.
4. `top_k_rows` returns the `k` rows with the largest values in column `col`, largest first, as an array of shape `(k, 4)`. Rows whose value in that column is NaN are never returned; if fewer than `k` rows are left, return all of them.
5. `split_by_threshold` returns `(rows_above, rows_at_or_below)` for column `col`. Rows with NaN in that column go in neither.
6. `true_class_probs` uses the gather idiom: `probs` has shape `(n, n_classes)` and `labels` has shape `(n,)`. Raise `ValueError` if a label is out of range.

**Tests** (`test_sensors.py`):

- `nan_report` on a tiny handmade array with known NaN positions
- after `fill_missing`, there are no NaNs, and the non-missing values are unchanged (use a mask to compare)
- `clip_outliers` on `make_readings()`: no value is outside its column's bounds afterwards
- inputs are not modified: keep a `.copy()` before calling each function and compare with `np.array_equal(before, after, equal_nan=True)`
- `top_k_rows` on a handmade array where you know the answer, including a NaN row that must be skipped
- `true_class_probs` on the 3×3 example from the lecture, plus the out-of-range error
- **View or copy?** One test that asserts, with `np.shares_memory`, which of these are views of `X`: `X[2:5]`, `X[:, 0]`, `X[X > 0]`, `X[[0, 1]]`, `X.T`

In `main()`, print the NaN report before and after cleaning and the number of values that `clip_outliers` changed. Careful: `np.nan != np.nan` is `True`, so a plain `before != after` counts every NaN as changed.

### Read real code

Do the `np.nanmean` reading. In a comment at the top of `sensors.py`, write two sentences: how `nanmean` avoids counting the NaNs, and what it returns for an all-NaN column.

### Submit

```bash
$ uv run pytest psets/pset10 -v
$ git add psets/pset10
$ git commit -m "Solve pset 10: sensor data cleanup"
```

Done when:

- [ ] No function modifies its input, and a test proves it
- [ ] No loops over rows
- [ ] The view-or-copy test records the right answers
