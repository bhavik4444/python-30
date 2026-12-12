# Lecture 13: Linear algebra with NumPy

> Unit 4 · about 1.75 hours · Builds on: Lectures 9-12 and a first course in linear algebra · Used in: Lectures 14, 16, 26, 29-30

## Why this matters

A neural network layer is `X @ W + b`. Linear regression is a least-squares problem. PCA is an SVD. Attention is a batched matrix product. This lecture assumes the linear algebra from a first course (matrix products, the normal equations, eigenvalues, the SVD) and connects it to code: which NumPy function computes what, which ones are numerically safe, and how the shapes line up. The problem set fits linear regression three different ways and builds PCA two different ways, so you can see the theory agree with itself.

## Today

| Part | Time |
|---|---|
| 1-2: `*` vs `@`, shapes, batched products, norms | 10 min |
| 3: Solving systems: `solve`, not `inv` | 10 min |
| 4: Least squares and linear regression | 10 min |
| 5-6: Eigendecomposition, SVD, PCA | 10 min |
| 7-8: Gradient descent in matrix form, saving arrays | 10 min |
| Problem set | 55 min |

## 1. Three kinds of product

```pycon
>>> import numpy as np
>>> A = np.array([[1.0, 2.0], [3.0, 4.0]])
>>> B = np.array([[0.0, 1.0], [1.0, 0.0]])
>>> A * B
array([[0., 2.],
       [3., 0.]])
>>> A @ B
array([[2., 1.],
       [4., 3.]])
>>> v = np.array([1.0, 1.0])
>>> A @ v
array([3., 7.])
>>> v @ A
array([4., 6.])
>>> v @ v
np.float64(2.0)
```

- `*` is **element-wise** (it broadcasts, Lecture 11).
- `@` is the **matrix product** (`np.matmul`). A 1D array on the left acts as a row vector, on the right as a column vector, and the result drops that axis again. `v @ v` is the dot product.
- `np.dot` is an older function that agrees with `@` for 1D and 2D arrays but behaves differently for higher dimensions. Prefer `@` in new code.

### The shape rule

`(n, k) @ (k, m)` gives `(n, m)`. The **inner** sizes must match; they disappear.

```pycon
>>> np.ones((2, 3)) @ np.ones((2, 3))
Traceback (most recent call last):
  ...
ValueError: matmul: Input operand 1 has a mismatch in its core dimension 0, with gufunc signature (n?,k),(k,m?)->(n?,m?) (size 2 is different from 3)
```

Read the error as: "the second operand's first dimension (2) doesn't match the first operand's last dimension (3)".

### Batched products

`@` treats every axis except the last two as a **batch** of matrices, and those batch axes broadcast:

```pycon
>>> batch = np.ones((8, 4, 3))
>>> W = np.ones((3, 5))
>>> (batch @ W).shape
(8, 4, 5)
>>> (batch @ np.ones((8, 3, 2))).shape
(8, 4, 2)
```

Eight `(4, 3)` matrices each multiplied by the same `W`, or each by its own `(3, 2)` matrix. Transformer code is full of these products with shapes like `(batch, heads, tokens, dim)`.

## 2. Norms

```pycon
>>> X = np.array([[3.0, 4.0], [1.0, 0.0]])
>>> np.linalg.norm(X[0])
np.float64(5.0)
>>> np.linalg.norm(X, axis=1)
array([5., 1.])
```

`np.linalg.norm` gives the Euclidean length of a vector, or of each row with `axis=1`. For a matrix without `axis`, it gives the Frobenius norm (square root of the sum of all squared entries). The `ord` argument selects other norms.

## 3. Solving `Ax = b`: use `solve`, not `inv`

```pycon
>>> A = np.array([[3.0, 1.0], [1.0, 2.0]])
>>> b = np.array([9.0, 8.0])
>>> x = np.linalg.solve(A, b)
>>> x
array([2., 3.])
>>> np.allclose(A @ x, b)
True
```

You could write `np.linalg.inv(A) @ b`, and in exact arithmetic it's the same. In floating point it's worse in every way:

- **Slower:** computing the full inverse costs more than solving the one system you actually need. `solve` factorises `A` once (LU decomposition) and substitutes.
- **Less accurate:** forming the inverse adds extra rounding error.

**Rule:** if you see `inv(...) @ something` in code, it can almost always be `solve(...)`.

### Conditioning: how much errors get amplified

The **condition number** of a matrix measures how much small errors in `b` (or rounding errors) can grow in the solution `x`. A condition number of `10^k` means you can lose about `k` digits of accuracy.

```pycon
>>> float(np.linalg.cond(np.eye(2)))
1.0
>>> near_singular = np.array([[1.0, 1.0], [1.0, 1.0001]])
>>> float(np.linalg.cond(near_singular)) > 1e4
True
>>> tiny = 1e-3 * np.eye(10)
>>> float(np.linalg.det(tiny)) < 1e-29, float(np.linalg.cond(tiny))
(True, 1.0)
```

The last example shows why the determinant is a poor test for "nearly singular": `0.001 * I` has a determinant of `1e-30`, yet it's perfectly well conditioned. Use `np.linalg.cond`.

## 4. Least squares and linear regression

Linear regression with more samples than features is an **overdetermined** system: `Xw = y` has no exact solution, so we minimise the squared error `||Xw - y||^2`. From linear algebra, the minimiser satisfies the **normal equations** `XᵀX w = Xᵀy`.

```python
import numpy as np

rng = np.random.default_rng(0)
n = 200
x = rng.uniform(0, 10, size=n)
y = 3.0 * x + 5.0 + rng.normal(0, 1.0, size=n)   # true slope 3, intercept 5

X = np.column_stack([np.ones(n), x])              # (n, 2): a column of ones for the intercept
w_normal = np.linalg.solve(X.T @ X, X.T @ y)
w_lstsq, residuals, rank, singular_values = np.linalg.lstsq(X, y)
```

```pycon
>>> np.allclose(w_normal, w_lstsq)
True
>>> np.round(w_lstsq, 2)
array([5.05, 2.97])
```

- The **intercept** is handled by adding a column of ones, so its weight plays the role of `b` in `y = wx + b`.
- `np.linalg.lstsq` solves the least-squares problem directly with an SVD and also handles rank-deficient `X` (for example, duplicated features).
- The normal equations square the condition number: `cond(XᵀX) = cond(X)^2`. If `X` has a condition number of `10^6`, the normal equations work with `10^12` and can lose 12 digits. `lstsq` avoids forming `XᵀX`, so prefer it for real work. You'll see this happen in the problem set.

## 5. Eigendecomposition

```pycon
>>> C = np.array([[2.0, 1.0], [1.0, 2.0]])
>>> values, vectors = np.linalg.eigh(C)
>>> values
array([1., 3.])
>>> np.allclose(C @ vectors, vectors * values)
True
```

- For **symmetric** matrices (covariance matrices, `XᵀX`, Hessians), use `np.linalg.eigh`. It's faster and more accurate than the general `eig`, guarantees real eigenvalues, and returns them sorted in **ascending** order.
- The eigenvectors are the **columns** of `vectors`. `vectors * values` scales column `j` by eigenvalue `j` (broadcasting), so the check above is `C v_j = λ_j v_j` for all `j` at once.
- An eigenvector multiplied by -1 is still an eigenvector. Different libraries or versions may return either sign, so never test for exact signs.

## 6. The SVD and PCA

Every matrix factorises as `M = U Σ Vᵀ`, with orthonormal columns in `U` and `V` and non-negative singular values in `Σ`.

```pycon
>>> rng = np.random.default_rng(1)
>>> M = rng.normal(size=(6, 3))
>>> U, S, Vt = np.linalg.svd(M, full_matrices=False)
>>> U.shape, S.shape, Vt.shape
((6, 3), (3,), (3, 3))
>>> np.allclose((U * S) @ Vt, M)
True
>>> np.allclose(S**2, np.linalg.eigvalsh(M.T @ M)[::-1])
True
```

- `full_matrices=False` gives the compact form: `U` is `(n, k)`, `S` is a 1D array of `k` singular values sorted in **descending** order, and `Vt` is `Vᵀ` with shape `(k, d)`, where `k = min(n, d)`.
- `U * S` scales the columns of `U` by the singular values (broadcasting), which is the same as `U @ np.diag(S)` without building the diagonal matrix.
- The squared singular values of `M` are the eigenvalues of `MᵀM`, and the rows of `Vt` are its eigenvectors.

### PCA in four steps

Principal component analysis finds the directions along which the data varies most.

1. **Centre** the data: subtract the column means, so `Xc` has mean zero.
2. Take the SVD of `Xc`. The rows of `Vt` are the **principal components** (directions), ordered from most to least variance.
3. **Project**: `Z = Xc @ Vt[:k].T` gives the coordinates of every sample along the first `k` components, shape `(n, k)`.
4. The variance along component `i` is `S[i]**2 / (n - 1)`. Dividing by the total gives the **explained variance ratio**.

Equivalently, the components are the eigenvectors of the covariance matrix `XcᵀXc / (n - 1)`, computed with `eigh` (but remember `eigh` returns ascending order). You'll implement both and check they agree.

## 7. Gradient descent in matrix form

For linear regression with mean squared error, using `1/(2n)` so the gradient comes out clean:

$$
L(w) = \frac{1}{2n} \lVert Xw - y \rVert^2, \qquad \nabla L(w) = \frac{1}{n} X^\top (Xw - y)
$$

In NumPy, one step of gradient descent is two lines, the same update that introductory ML courses often write with explicit loops:

```py
residual = X @ w - y              # (n,)
w = w - lr * (X.T @ residual) / n   # (d,)
```

Shapes check: `X` is `(n, d)`, `w` is `(d,)`, `residual` is `(n,)`, `X.T @ residual` is `(d,)`. Gradient descent only converges if the learning rate `lr` is small enough, and it converges much faster when features have similar scales, which is why you standardise first (Lecture 11).

## 8. Saving arrays

Results you compute once and use again, such as learned weights, a loss history or a projected dataset, go to disk in NumPy's own binary format:

```python
from pathlib import Path

import numpy as np

out = Path("arrays_demo")
out.mkdir(exist_ok=True)
w = np.array([5.05, 2.97])
np.save(out / "weights.npy", w)                     # one array
np.savez(out / "run.npz", w=w, losses=np.ones(3))   # several named arrays in one file
```

```pycon
>>> np.load(out / "weights.npy")
array([5.05, 2.97])
>>> run = np.load(out / "run.npz")
>>> run["losses"]
array([1., 1., 1.])
```

A `.npy` file stores the raw bytes together with the shape and dtype, so loading gives back exactly the same array, quickly and with no rounding. Text formats like CSV are for people and other programs (Lecture 27); `.npy` is for your own Python code. Save next to your script with `Path(__file__).parent / "name.npy"`, not a bare file name, which lands in whatever folder you ran the command from (Lecture 5).

## Cheat sheet

| Task | Code |
|---|---|
| Matrix product | `A @ B` |
| Element-wise product | `A * B` |
| Row lengths | `np.linalg.norm(X, axis=1)` |
| Solve `Ax = b` | `np.linalg.solve(A, b)` |
| Least squares | `w, *_ = np.linalg.lstsq(X, y)` |
| Add an intercept column | `np.column_stack([np.ones(n), X])` |
| Symmetric eigendecomposition | `vals, vecs = np.linalg.eigh(S)` (ascending) |
| Compact SVD | `U, S, Vt = np.linalg.svd(X, full_matrices=False)` |
| Conditioning | `np.linalg.cond(A)` |
| Save and load an array | `np.save(path, a)`, `np.load(path)` |
| Several arrays in one file | `np.savez(path, w=w, b=b)`, then `np.load(path)["w"]` |

## Common mistakes

- `*` where you meant `@`, which silently broadcasts instead of multiplying matrices.
- `inv(A) @ b` instead of `solve(A, b)`.
- Forgetting the intercept column, which forces the regression line through the origin.
- Forgetting to centre the data before PCA.
- Assuming `eigh` returns the largest eigenvalue first.
- Testing eigenvectors or components for exact signs.

## Read real code

`np.linalg.lstsq` and `np.linalg.norm` are Python wrappers around compiled linear-algebra routines. Open `np.linalg.norm`'s source and follow the path for a vector with the default `ord`. How does it compute the 2-norm, and why does it avoid calling a general-purpose routine for that common case?

## Check yourself

1. `X` is `(n, d)` and `w` is `(d,)`. What are the shapes of `X @ w`, `X.T @ X` and `X.T @ (X @ w)`?
2. Why is `np.linalg.lstsq(X, y)` more accurate than `solve(X.T @ X, X.T @ y)` when features are nearly collinear?
3. You compute PCA with `eigh` and get components in the reverse order from the SVD method. Which line do you change?

<details>
<summary>Answers</summary>

1. `(n,)`, `(d, d)` and `(d,)`.
2. Forming `XᵀX` squares the condition number, so rounding errors are amplified much more. `lstsq` works on `X` itself through the SVD.
3. Reverse the order of the eigenvalues and of the eigenvector columns: `vals[::-1]`, `vecs[:, ::-1]` (or sort with `np.argsort(vals)[::-1]`).

</details>

## Problem set 13

Work in `psets/pset13/`.

### Problem 1: linear regression three ways (`linreg.py`)

```py
def make_data(n: int, w_true: np.ndarray, b_true: float, noise: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]: ...
def add_intercept(X: np.ndarray) -> np.ndarray: ...
def fit_normal_equation(X: np.ndarray, y: np.ndarray) -> np.ndarray: ...
def fit_lstsq(X: np.ndarray, y: np.ndarray) -> np.ndarray: ...
def fit_gradient_descent(X: np.ndarray, y: np.ndarray, lr: float, epochs: int) -> tuple[np.ndarray, np.ndarray]: ...
def mse(y: np.ndarray, y_pred: np.ndarray) -> float: ...
```

- `make_data` draws `X` uniformly from `[0, 10)` with shape `(n, d)` where `d = len(w_true)`, and returns `y = X @ w_true + b_true + noise * standard_normal`.
- The three `fit_*` functions take `X` **with** the intercept column already added and return the weight vector (intercept first).
- `fit_gradient_descent` starts from zeros and returns `(w, loss_history)`, where `loss_history` holds the loss `L(w)` from section 7 after each epoch's update. Fully vectorized: one loop over epochs, nothing inside it loops.

In `main()`:

1. Generate data with `w_true = [2.0, -3.0, 0.5]`, `b_true = 4.0`, `noise = 1.0`, `n = 500`, seed 0.
2. Fit with the normal equation and `lstsq`, and print both weight vectors next to the true ones.
3. **Standardise** the features (not the intercept column) and run gradient descent with `lr = 0.1` for 500 epochs. Convert the learned weights back to the original scale and compare. (Work out the conversion on paper first: if `z = (x - mean) / std`, what happens to the weight and the intercept?)
4. Save the loss history next to the script with `np.save(Path(__file__).parent / "loss_history.npy", loss_history)`. Lecture 14 plots it.
5. Run gradient descent on the **unstandardised** features with the same `lr`. What happens to the loss? Find the largest learning rate that still converges and record it in `NOTES.md`.

**The conditioning experiment.** With `n = 100` and seed 0, draw `x1` uniformly from `[0, 10)` and set `y = 2 * x1 + 1 + rng.normal(size=n)`. Then add a second feature that is an almost exact copy of the first, `x2 = x1 + eps * rng.normal(size=n)`, and build `X` with columns `[1, x1, x2]`. For `eps` in `1e-4, 1e-6, 1e-8, 1e-10`, print `np.linalg.cond(X)`, `np.linalg.cond(X.T @ X)`, the weights from the normal equation and from `lstsq`, and each method's training MSE. In `NOTES.md`, explain in three sentences: why the weights for `x1` and `x2` are huge with opposite signs although `y` only depends on `x1` (what is `w1 * x1 + w2 * x2` when `x2 ≈ x1`?); why the training MSE barely changes; and at which `eps` the normal equation starts doing worse than `lstsq`, and how that relates to `cond(X.T @ X)` approaching 10¹⁶ (float64 keeps about 16 significant digits).

Tests (`test_linreg.py`): with zero noise, all three methods recover the true weights (`np.allclose`, with a looser tolerance for gradient descent); the loss history is non-increasing for a small learning rate; `add_intercept` adds a column of ones at the front.

### Problem 2: PCA two ways (`pca.py`)

Use this data generator (provided input): three groups of points in 4 dimensions.

```python
import numpy as np


def make_pca_data(seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    means = np.array([[0, 0, 0, 0], [4, 1, 0, 2], [1, 5, 1, -2]], dtype=float)
    mixing = np.array([[1.0, 0.5, 0.0, 0.2], [0.0, 1.0, 0.3, 0.0],
                       [0.0, 0.0, 0.2, 0.1], [0.1, 0.0, 0.0, 0.3]])
    X = np.concatenate([rng.normal(size=(100, 4)) @ mixing + m for m in means])
    y = np.repeat(np.arange(3), 100)
    return X, y
```

```py
def pca_svd(X: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]: ...
def pca_eigh(X: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]: ...
def reconstruct(Z: np.ndarray, components: np.ndarray, mean: np.ndarray) -> np.ndarray: ...
```

Both PCA functions return `(Z, components, explained_variance_ratio)` with shapes `(n, k)`, `(k, d)` and `(k,)`, components ordered from most to least variance.

Tests (`test_pca.py`):

- both methods give the same explained variance ratios
- their components agree **up to sign**: for each component, either `np.allclose(a, b)` or `np.allclose(a, -b)`
- the components are orthonormal: `components @ components.T` is close to the identity
- the reconstruction error (mean squared difference between `X` and `reconstruct(...)`) decreases as `k` goes from 1 to 4, and is essentially zero for `k = 4`

In `main()`, print the explained variance ratios, then save the 2D projection and labels next to the script as `pca_2d.npy` and `pca_labels.npy` for Lecture 14.

### Read real code

Do the `np.linalg.norm` reading and answer in `NOTES.md`.

### Submit

```bash
$ uv run pytest psets/pset13 -v
$ git add psets/pset13
$ git commit -m "Solve pset 13: linear regression three ways, PCA two ways"
```

(If you don't want the `.npy` files in Git, add `*.npy` to `.gitignore`. Lecture 14 only needs them on your computer.)

Done when:

- [ ] The three regression methods agree on well-conditioned data
- [ ] `NOTES.md` explains the learning-rate and conditioning experiments
- [ ] Both PCA methods agree up to sign, and the tests prove it
- [ ] `loss_history.npy`, `pca_2d.npy` and `pca_labels.npy` exist for Lecture 14
