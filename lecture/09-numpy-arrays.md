# Lecture 9: NumPy arrays

> Unit 4 · about 1.5 hours · Builds on: Lecture 8 · Used in: every later lecture that touches data

## Why this matters

Every ML library is built on arrays: datasets are arrays, model weights are arrays, images are arrays, and PyTorch tensors are close cousins of NumPy arrays. ML code is mostly arithmetic on whole arrays at once, and the hardest part of reading it is keeping track of **shapes**. This lecture explains what an array is in memory, which is the key to understanding why NumPy is fast, why some operations are free, and why changing one array sometimes changes another.

## Today

| Part | Time |
|---|---|
| 1: Why NumPy exists | 5 min |
| 2-4: Creating arrays, attributes, dtypes | 15 min |
| 5-6: Reshaping, strides, views vs copies | 20 min |
| Problem set | 50 min |

Set up first: NumPy is already a dependency of your project. In the REPL, always start with `import numpy as np`.

## 1. Why NumPy exists

A Python list of floats is a list of **pointers**, each pointing to a separate float object somewhere in memory. Each float object takes 24 bytes (value, type pointer, reference count), plus 8 bytes for the pointer to it. Summing the list means following every pointer, checking every object's type and creating a new float object for every intermediate result, all in the interpreter loop.

A NumPy array is **one contiguous block of raw numbers, all of the same type**, plus a little metadata describing how to interpret the block. Summing it runs a tight loop written in C over that block, with no type checks and no new Python objects.

```text
Python list:   [ptr, ptr, ptr, ...]  -->  float obj, float obj, float obj (scattered)
NumPy array:   header (dtype, shape, strides) + [1.0 | 2.0 | 3.0 | ...] (one block)
```

For a million floats, the list uses about 32 MB and the array 8 MB, and whole-array operations are typically 30-100 times faster. Writing code as operations on whole arrays instead of Python loops is called **vectorization**, and it's the central skill of this unit.

## 2. Creating arrays

```pycon
>>> import numpy as np
>>> a = np.array([1, 2, 3])
>>> a
array([1, 2, 3])
>>> np.zeros((2, 3))
array([[0., 0., 0.],
       [0., 0., 0.]])
>>> np.full((2, 2), 7)
array([[7, 7],
       [7, 7]])
>>> np.eye(2)
array([[1., 0.],
       [0., 1.]])
>>> np.arange(0, 1, 0.25)
array([0.  , 0.25, 0.5 , 0.75])
>>> np.linspace(0, 1, 5)
array([0.  , 0.25, 0.5 , 0.75, 1.  ])
```

| Function | Gives you |
|---|---|
| `np.array(list)` | an array from (nested) lists |
| `np.zeros(shape)`, `np.ones(shape)`, `np.full(shape, v)` | filled arrays |
| `np.eye(n)` | an identity matrix |
| `np.arange(start, stop, step)` | like `range`, stop excluded |
| `np.linspace(start, stop, n)` | `n` evenly spaced points, stop **included** |

Prefer `linspace` for floats: with a float step, `arange` can produce one point more or less than you expect because of rounding.

### Random numbers: use a Generator

```pycon
>>> rng = np.random.default_rng(seed=0)
>>> x = rng.normal(size=(1000, 3))
>>> x.shape
(1000, 3)
>>> rng.integers(0, 10, size=5).shape
(5,)
```

`np.random.default_rng(seed)` creates a random number **Generator** object. The same seed gives the same numbers every run, which makes experiments reproducible. Pass the `rng` object into functions that need randomness rather than relying on global state. (You'll see older code use `np.random.seed(...)` and `np.random.rand(...)`; that's the legacy interface.) Lecture 26 covers randomness properly.

## 3. Attributes: shape is everything

```pycon
>>> b = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
>>> b.shape, b.ndim, b.size, b.dtype
((2, 3), 2, 6, dtype('float64'))
>>> b.itemsize, b.nbytes
(8, 48)
```

| Attribute | Meaning |
|---|---|
| `shape` | size along each axis, as a tuple: `(rows, cols)` for 2D |
| `ndim` | number of axes, `len(shape)` |
| `size` | total number of elements |
| `dtype` | the element type |
| `itemsize`, `nbytes` | bytes per element, total bytes |

A 1D array of 3 numbers has shape `(3,)`, which is neither a row nor a column. A column vector has shape `(3, 1)` and a row vector `(1, 3)`. This distinction causes a large share of ML bugs, and Lecture 11 shows why. Get in the habit of saying shapes out loud: "X is n by d".

ML conventions you'll see everywhere: a dataset `X` has shape `(n_samples, n_features)`; labels `y` have shape `(n_samples,)`; a batch of images has shape `(batch, height, width, channels)` or `(batch, channels, height, width)` depending on the library.

## 4. dtypes

```pycon
>>> a.dtype
dtype('int64')
>>> (np.array([1, 2]) + 0.5).dtype
dtype('float64')
>>> np.array([1, 2, 3]) / 2
array([0.5, 1. , 1.5])
>>> np.array([1.7, -2.3]).astype(np.int64)
array([ 1, -2])
```

- NumPy picks a dtype from your data. Mixing ints and floats in an operation **upcasts** to float.
- `astype` converts and always returns a new array (a copy). Converting floats to ints truncates toward zero.
- ML usually uses `float32`: half the memory of `float64` and much faster on GPUs, with about 7 significant digits instead of 16.

```pycon
>>> np.float64(1 / 3)
np.float64(0.3333333333333333)
>>> np.float32(1 / 3)
np.float32(0.33333334)
```

Notice the `np.float64(...)` in the output. Single elements and results like `a.sum()` are **NumPy scalars**, not Python floats, and NumPy 2 shows their type when printed. They behave like numbers; convert with `float(x)` or `int(x)` when you need a plain Python value (for example for JSON).

**Integer overflow is silent.** Unlike Python ints, NumPy ints have a fixed size and wrap around:

```pycon
>>> np.array([200], dtype=np.uint8) + np.array([100], dtype=np.uint8)
array([44], dtype=uint8)
```

300 doesn't fit in an unsigned 8-bit integer (0-255), so it wraps to 300 - 256 = 44 with no warning. Images are usually `uint8`, so this bites people who "brighten" images by adding a number.

## 5. Reshaping, and why it's free

```pycon
>>> a = np.arange(12)
>>> m = a.reshape(3, 4)
>>> m
array([[ 0,  1,  2,  3],
       [ 4,  5,  6,  7],
       [ 8,  9, 10, 11]])
>>> a.reshape(2, -1).shape
(2, 6)
>>> m.T.shape
(4, 3)
```

`-1` means "work out this dimension from the others". `m.T` is the transpose.

### Strides: the secret behind free reshapes

How does a 2D array live in a 1D block of memory? Through **strides**: for each axis, how many bytes to jump to reach the next element along that axis.

```pycon
>>> m.strides, m.T.strides
((32, 8), (8, 32))
```

In `m`, moving one column right jumps 8 bytes (one int64), and moving one row down jumps 32 bytes (four int64s). The transpose `m.T` uses **the same memory** with the strides swapped. No number was moved. Reshape and transpose usually just create a new header (shape and strides) pointing at the same block, which is why they're instant even for huge arrays.

### Adding and removing axes

```pycon
>>> v = np.array([1, 2, 3])
>>> v[:, np.newaxis].shape, v[np.newaxis, :].shape
((3, 1), (1, 3))
>>> v.reshape(-1, 1).shape
(3, 1)
>>> np.zeros((1, 3, 1)).squeeze().shape
(3,)
```

`np.newaxis` (which is just `None`) inserts an axis of length 1. `squeeze` removes axes of length 1. You'll use these constantly once broadcasting arrives in Lecture 11.

### Combining arrays

```pycon
>>> x = np.array([1, 2])
>>> y = np.array([3, 4])
>>> np.concatenate([x, y])
array([1, 2, 3, 4])
>>> np.stack([x, y])
array([[1, 2],
       [3, 4]])
>>> np.stack([x, y], axis=1)
array([[1, 3],
       [2, 4]])
```

`concatenate` joins along an **existing** axis. `stack` creates a **new** axis.

## 6. Views and copies

Because reshapes and transposes share memory, an array can be a **view** of another: a different header on the same data. Lecture 8's aliasing returns at the array level:

```pycon
>>> row = m[0]
>>> row[0] = 100
>>> m[0, 0], a[0]
(np.int64(100), np.int64(100))
>>> np.shares_memory(a, m), np.shares_memory(m, m.T)
(True, True)
>>> np.shares_memory(m.ravel(), m), np.shares_memory(m.flatten(), m)
(True, False)
```

`m[0]` (the first row, using **basic slicing**, covered fully next lecture) is a view of `m`, and `m` is a view of `a`. Writing through any of them changes the one shared block.

| Usually a view (shares memory) | Always a copy |
|---|---|
| `reshape`, `.T`, `ravel` | `astype`, `flatten`, `copy()` |
| basic slices `a[1:3]`, `a[:, 0]` | fancy and boolean indexing (Lecture 10) |

When you need an independent array, call `.copy()`. When you're unsure, check with `np.shares_memory(x, y)`. Views are a feature: they let NumPy work on huge datasets without copying them. But they mean a function that writes into a slice of its input changes the caller's data, exactly like the list mutation bugs from Lecture 8.

## Cheat sheet

| Task | Code |
|---|---|
| From a list | `np.array(data)` |
| Evenly spaced | `np.linspace(0, 1, 11)` |
| Random | `rng = np.random.default_rng(0)`, `rng.normal(size=(n, d))` |
| Shape and type | `x.shape`, `x.dtype`, `x.ndim` |
| Convert type | `x.astype(np.float32)` |
| Reshape | `x.reshape(n, -1)` |
| Column vector | `v[:, np.newaxis]` or `v.reshape(-1, 1)` |
| Join | `np.concatenate`, `np.stack`, `np.vstack`, `np.hstack` |
| Independent copy | `x.copy()` |
| Same memory? | `np.shares_memory(a, b)` |
| Python number | `float(x)`, `int(x)` |

## Common mistakes

- Confusing shape `(n,)` with `(n, 1)`.
- Integer overflow in `uint8` or `int32` arrays.
- Modifying a slice and forgetting it changes the original.
- Using `np.random.seed` and global functions in new code instead of a Generator.
- Building arrays by appending in a Python loop (`np.append` copies the whole array every time). Collect values in a list and convert once, or preallocate with `np.zeros`.

## Read real code

`np.linspace` is written in Python. In VS Code, Ctrl+click `linspace` in `np.linspace(0, 1, 5)`, or ask Python:

```py
import inspect

print(inspect.getsourcefile(inspect.unwrap(np.linspace)))   # the file it lives in
print(inspect.getsource(np.linspace))                       # the code itself
```

(`np.linspace.__module__` only says `numpy`, and `inspect.getsourcefile(np.linspace)` fails, because NumPy wraps many public functions in a small dispatcher object. `inspect.unwrap` follows the wrapper's `__wrapped__` attribute to the plain function inside. Lecture 18 shows where `__wrapped__` comes from.)

Read how it computes the step and handles `endpoint=False`. Notice how much of the function is input checking and dtype handling compared with the actual arithmetic. That ratio is normal in library code.

## Check yourself

1. `x` has shape `(100, 3)`. What are `x.T.shape`, `x.reshape(-1).shape` and `x[:, np.newaxis, :].shape`?
2. Why is `x.T` instant even when `x` has a billion elements?
3. A function receives an array and does `arr[:5] = 0`. What happens to the caller's array?

<details>
<summary>Answers</summary>

1. `(3, 100)`, `(300,)` and `(100, 1, 3)`.
2. It creates a new header with swapped strides that points at the same memory. No data moves.
3. The first five elements of the caller's array become 0. `arr` is the caller's object (call by sharing), and slice assignment writes into its memory.

</details>

## Problem set 9

Work in `psets/pset09/`.

### Problem 1: shape forensics (`shapes.py`)

For each expression, write your prediction of the shape (and the dtype where asked) as an `assert` **before** running anything. Then run the file and fix and explain any wrong predictions in comments.

```py
import numpy as np

a = np.arange(24)
x = np.zeros((5, 3))
v = np.array([1.0, 2.0, 3.0])

a.reshape(4, -1).shape
a.reshape(2, 3, 4).shape
a.reshape(2, 3, 4).T.shape
x.T.shape
x[np.newaxis].shape
v[:, np.newaxis].shape
np.stack([v, v, v]).shape
np.stack([v, v, v], axis=1).shape
np.concatenate([x, x]).shape
np.concatenate([x, x], axis=1).shape
(a.reshape(4, 6) * 2.0).dtype
np.array([True, False, True]).astype(np.int8).sum()   # the value, not the shape
```

### Problem 2: an image is just an array (`pixels.py`)

A grayscale image is a 2D array of brightness values, usually `uint8` from 0 (black) to 255 (white).

```py
def make_image(size: int = 64) -> np.ndarray: ...
def flip_horizontal(img: np.ndarray) -> np.ndarray: ...
def flip_vertical(img: np.ndarray) -> np.ndarray: ...
def rotate90(img: np.ndarray) -> np.ndarray: ...
def crop(img: np.ndarray, top: int, left: int, height: int, width: int) -> np.ndarray: ...
def brighten(img: np.ndarray, amount: int) -> np.ndarray: ...
```

- `make_image` returns a `(size, size)` `uint8` array: a left-to-right gradient from 0 to 255, with a white square (255) covering the middle half of the image (rows and columns from `size // 4` to `3 * size // 4`). Build one row with `np.linspace(0, 255, size)`, then `np.tile(row, (size, 1))` stacks `size` copies of it on top of each other. (Lecture 11 shows a neater way, broadcasting.) Paint the square by assigning to a 2D slice: `img[a:b, a:b] = 255`. Print `make_image(8)` to see the pattern in numbers.
- `flip_horizontal`, `flip_vertical` and `rotate90` (90° counter-clockwise) use only slicing with negative steps and `.T`. No loops. A 2D slice takes one slice per axis, `img[rows, cols]`, and each part works like the string slicing from Lecture 3: `img[:, ::-1]` keeps every row and reverses the columns.
- `crop` returns the given rectangle.
- `brighten` adds `amount` without wrapping around: values above 255 stay at 255. Show in a test that the naive `img + amount` wraps (check one pixel), then fix it by converting to a wider dtype, using `np.clip(values, 0, 255)`, and converting back to `uint8`.

In `test_pixels.py`, check the shapes and dtypes, check that flipping twice gives back the original (`np.array_equal`), check that rotating four times gives back the original, and use `np.shares_memory` to record **which functions return views**. Write the list of view-returning functions in a comment and explain why `brighten` can't be one of them.

**Going further:** write `save_pgm(img, path)`, which saves the image in the plain-text PGM format: the line `P2`, then `width height`, then `255`, then one row of numbers per line. GIMP and most Linux image viewers open it, so you can look at your image before Lecture 14 introduces plotting.

### Problem 3: Matrix meets NumPy (`race.py`)

Copy your `matrix.py` from pset 7 into `psets/pset09/`. (Copying code is a smell; Lecture 22 fixes it by turning your code into a package.)

```py
def to_numpy(m: Matrix) -> np.ndarray: ...
def from_numpy(arr: np.ndarray) -> Matrix: ...
```

1. Check that for random 30×40 and 40×20 matrices (from `rng.normal`), your `Matrix.matmul` and NumPy's matrix product agree. In NumPy, `a @ b` is the matrix product (Lecture 13 covers the different kinds of product); `*` would multiply element by element. Check: `np.allclose(to_numpy(A.matmul(B)), a @ b)`. Put this in `test_race.py`.
2. In `main()`, time a 200×200 multiplication both ways with `time.perf_counter()` and print the speedup.
3. In `psets/pset09/NOTES.md`, write three sentences explaining why NumPy wins by so much. Use the words contiguous, type checks, and compiled.

### Read real code

Do the `np.linspace` reading above. In `NOTES.md`, answer: what does `linspace` do differently when `endpoint=False`, and which line computes the step?

### Submit

```bash
$ uv run pytest psets/pset09 -v
$ git add psets/pset09
$ git commit -m "Solve pset 9: shapes, image arrays, Matrix vs NumPy"
```

Done when:

- [ ] Every prediction in `shapes.py` is correct or explained
- [ ] The image functions use no Python loops over pixels
- [ ] Your notes list which image functions return views
- [ ] You've measured and explained the Matrix vs NumPy speedup
