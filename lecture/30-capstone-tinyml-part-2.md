# Lecture 30: Capstone part 2: logistic regression and release

> Unit 8 · about 2-3 hours (split it over two sittings if you like) · Builds on: Lecture 29 and everything before it

## Why this matters

This session finishes tinyml and the course. You'll implement regularised logistic regression with minibatch training, prove it correct against scikit-learn, write the documentation a stranger needs to use it, and publish a versioned release. When you're done, you'll have a public repository with a tested, documented ML library, CI, and a release history: concrete evidence of everything this course set out to build.

## Today

| Part | Time |
|---|---|
| 1: Logistic regression, stably | 10 min |
| 2: L2 regularisation and scikit-learn's `alpha` | 10 min |
| 3: Minibatch training | 5 min |
| 4: Documentation people actually read | 5 min |
| 5: Building and releasing a package | 5 min |
| Problem set (the build) | 1.5-2.5 hours |

## 1. Logistic regression, stably

For binary labels `y ∈ {0, 1}`, logistic regression computes a score (logit) `z = Xw + b` and turns it into a probability with the sigmoid, `p = 1 / (1 + e^(-z))`. Training minimises the mean binary cross-entropy:

$$
L(w, b) = \frac{1}{n} \sum_i \Big[ -y_i \log p_i - (1 - y_i) \log(1 - p_i) \Big]
$$

The naive formula breaks for large logits, exactly like softmax in Lecture 12:

```pycon
>>> import numpy as np
>>> z = np.array([-1000.0, 0.0, 1000.0])
>>> y = np.array([1.0, 1.0, 0.0])
>>> with np.errstate(over="ignore", divide="ignore"):
...     p = 1 / (1 + np.exp(-z))
...     naive_loss = -(y * np.log(p) + (1 - y) * np.log(1 - p))
...
>>> p
array([0. , 0.5, 1. ])
>>> naive_loss
array([       inf, 0.69314718,        inf])
```

The probabilities round to exactly 0 and 1, and `log(0)` is infinite. Substituting the sigmoid into the loss and simplifying gives a form that never computes `p` at all:

$$
\ell(z, y) = \log(1 + e^{z}) - y z
$$

NumPy computes `log(1 + e^z)` stably as `np.logaddexp(0, z)` (it's log-sum-exp from Lecture 12, for two terms):

```pycon
>>> np.logaddexp(0, z) - y * z
array([1.00000000e+03, 6.93147181e-01, 1.00000000e+03])
```

Large but finite, and correct: a confident wrong prediction costs about `|z|`. For predicted probabilities, a stable sigmoid avoids overflow warnings: `np.exp(-np.logaddexp(0, -z))` equals `1 / (1 + e^(-z))` without overflowing for any `z`.

The gradient keeps the simple form from pset 16's `make_logistic`: with `p = sigmoid(z)`,

$$
\frac{\partial L}{\partial w} = \frac{1}{n} X^\top (p - y), \qquad \frac{\partial L}{\partial b} = \frac{1}{n} \sum_i (p_i - y_i)
$$

## 2. L2 regularisation, and matching scikit-learn's `alpha`

If the classes can be separated perfectly, the loss keeps decreasing as the weights grow forever. **L2 regularisation** adds a penalty on large weights (not on the intercept):

$$
L_\lambda(w, b) = L(w, b) + \frac{\lambda}{2} \lVert w \rVert^2, \qquad \frac{\partial L_\lambda}{\partial w} = \frac{1}{n} X^\top (p - y) + \lambda w
$$

scikit-learn writes the same objective differently. Its `LogisticRegression(alpha=...)` minimises `Σᵢ ℓᵢ + (alpha/2) ‖w‖²`, a **sum** of losses rather than a mean. Dividing that objective by `n` doesn't change where its minimum is, and gives `mean(ℓ) + (alpha / (2n)) ‖w‖²`. Comparing with the formula above:

$$
\lambda = \frac{\alpha}{n}
$$

(Older scikit-learn code uses `C`, which is `1 / alpha`, so the same relation reads `λ = 1 / (C n)`.) This kind of translation between conventions is a constant part of reading ML papers and libraries. You'll use it to compare your model with scikit-learn's.

## 3. Minibatch training

Full-batch gradient descent uses all `n` samples for every step. **Minibatch** gradient descent estimates the gradient from a small random batch: each step is much cheaper and noisier, and on large datasets it reaches a good solution far faster. It's how every neural network is trained. Your `minibatches` generator from Lecture 17 is exactly the tool; tinyml gets its own copy in `tinyml/data.py`, since a library shouldn't depend on your course package.

The loss you record per epoch is noisier with minibatches. For a fair comparison with full-batch training, compute the full training loss once at the end of each epoch.

## 4. Documentation people actually read

A README answers, in this order: what it is (one paragraph), how to install it, a minimal working example, what's in it, and how to develop it. For an ML library, add the **math**: GitHub renders `$$ ... $$` blocks as formulas, so the formulas in this lecture can go straight into your README.

Two habits make documentation trustworthy:

- **Every code example runs.** Copy them from a notebook or a test, never write them freehand. (This course's lectures were checked by running every example.)
- **Show a result.** A plot of a loss curve or a decision boundary in the README shows that the library works in a way no description can.

## 5. Building and releasing

```bash
$ uv build
$ ls dist/
tinyml-0.1.0-py3-none-any.whl  tinyml-0.1.0.tar.gz
```

`uv build` creates a **wheel** (`.whl`, a ready-to-install archive) and a **source distribution** (`.tar.gz`). Check that the wheel works outside your project by installing it into a fresh environment:

```bash
$ cd /tmp && uv venv tinyml-check && source tinyml-check/bin/activate
$ uv pip install "/path/to/tinyml/dist/tinyml-0.1.0-py3-none-any.whl"
$ python -c "import tinyml; print(tinyml.__version__)"
$ deactivate
```

Anyone can also install straight from GitHub: `uv add "tinyml @ git+https://github.com/<user>/tinyml@v0.1.0"`. (Publishing to PyPI is the same build plus `uv publish`; for a learning project, installing from GitHub or TestPyPI is enough.)

## Cheat sheet

| Task | Code |
|---|---|
| Stable logistic loss | `np.logaddexp(0, z) - y * z` |
| Stable sigmoid | `np.exp(-np.logaddexp(0, -z))` |
| Gradient (with L2) | `X.T @ (p - y) / n + l2 * w` |
| scikit-learn's `alpha` from your `l2` | `alpha = l2 * n` |
| Build | `uv build` |
| Install from a tag | `uv add "pkg @ git+https://github.com/<user>/pkg@v0.1.0"` |

## Problem set 30: finish and ship tinyml

As in Part 1, every component gets an issue, a branch and a pull request with green CI.

### Step 1: `data.py`

`minibatches(X, y, batch_size, *, shuffle=True, rng=None)`, adapted from your pset 17 version, with its tests.

### Step 2: `logistic.py`

```py
class LogisticRegression(BaseModel):
    def __init__(self, *, l2: float = 0.0, lr: float = 0.1, max_iter: int = 1000,
                 batch_size: int | None = None, tol: float = 1e-8, seed: int | None = None,
                 fit_intercept: bool = True) -> None: ...
    def fit(self, X, y) -> Self: ...
    def decision_function(self, X) -> np.ndarray: ...   # logits, shape (n,)
    def predict_proba(self, X) -> np.ndarray: ...       # shape (n, 2), like scikit-learn
    def predict(self, X) -> np.ndarray: ...             # 0 or 1
    def score(self, X, y) -> float: ...                 # accuracy
```

- Labels must be 0 and 1; anything else raises `ValueError`.
- The loss uses `logaddexp`, the probabilities use the stable sigmoid, and the intercept isn't regularised.
- `batch_size=None` means full-batch gradient descent; an integer means minibatch training with `minibatches` and a generator created from `seed`. `max_iter` counts epochs.
- Record `loss_history_` (the full training loss after each epoch), `n_iter_`, `coef_` and `intercept_`.

### Step 3: tests

- **Gradient check** (Lecture 16): for random `w`, `b` and `l2 > 0`, your analytic gradient matches a numerical one to `1e-6`. (Expose a small internal function that returns the loss and gradients, so you can test it directly.)
- **Oracle test:** on the standardised breast cancer data, train with `l2 = alpha / n` for `alpha = 1.0` and enough iterations to converge, and compare with `sklearn.linear_model.LogisticRegression(alpha=1.0, max_iter=1000)`: predicted probabilities within `0.02` of each other, and accuracies within one percentage point. (Full-batch training with `lr=1.0` for about 2,000 iterations gets well inside this tolerance in a fraction of a second.)
- `predict_proba` rows sum to 1 and lie in `[0, 1]`; `predict` agrees with `predict_proba(X)[:, 1] >= 0.5`.
- On linearly separable data, the weight norm with `l2 > 0` is smaller than with `l2 = 0` after the same number of iterations.
- Minibatch training is reproducible with the same `seed`, and different with a different seed.
- Large logits produce no warnings: wrap a fit on badly scaled data in `warnings.catch_warnings()` with `simplefilter("error")` (Lecture 21) and check it completes.

### Step 4: the demo notebook (`notebooks/demo.ipynb`)

Using only tinyml plus matplotlib (and scikit-learn's datasets):

1. Linear regression on diabetes: the gradient-descent loss curve on a log scale, with a horizontal line at the closed-form solution's loss.
2. Logistic regression on two standardised breast-cancer features: the decision boundary with `meshgrid` and `contourf` (Lecture 14) and the points coloured by class.
3. The effect of regularisation: weight norms for `l2` in `[0.0001, 0.001, 0.01, 0.1, 1]`, as a line plot on a log x-axis, with the unregularised (`l2 = 0`) norm as a dashed horizontal line. (Zero can't appear on a log axis, which is why it gets a line of its own.)
4. Full-batch vs minibatch (batch size 32) loss curves on the same axes.

Restart and run all before committing. Save two of the figures as PNG files under `docs/` for the README.

### Step 5: documentation

Write a README with: a one-paragraph description; installation from GitHub; a quickstart that fits and scores both models in about ten lines; the formulas for both models (from Lectures 29 and 30) and the translation to scikit-learn's `alpha`; a table of the public API; your two figures; the development section; and the CI badge. Every public class and function has a NumPy-style docstring with shapes.

### Step 6: release v0.1.0

1. Close every issue in the `v0.1.0` milestone.
2. Move the `Unreleased` notes in `CHANGELOG.md` under `## 0.1.0` with today's date.
3. `uv build`, and install the wheel in a fresh environment to check it (section 5).
4. Tag `v0.1.0`, push the tag, and create a GitHub Release with the changelog section as notes and the wheel attached.
5. In a fresh folder, `uv init` a throwaway project and `uv add` tinyml from your tag (the command is in section 5). Run the README quickstart there. If it fails, the README or the packaging is wrong: fix it and release `0.1.1`.

### Step 7: look back

Add a short "Lessons and next steps" section to the README, or write it in python-30's `NOTES.md`: what was hardest, what you'd design differently, and what comes next. Good next steps are multiclass softmax regression (you already have a stable softmax and cross-entropy from Lecture 12) and a small neural network with backpropagation, checked with your gradient checker from Lecture 16. That leads straight into neural networks and, later, PyTorch.

If you want to share the project, a short write-up (a blog post, or a post on a professional network) with the decision-boundary figure and a link to the release is a good way to do it.

### Done when

- [ ] `LogisticRegression` passes the gradient check and the scikit-learn comparison
- [ ] The demo notebook runs top to bottom and its figures are in the README
- [ ] Release `v0.1.0` (or later) exists on GitHub and installs from its tag into a fresh project
- [ ] CI is green on `main`, and every change went through a pull request

Congratulations: that's the course. Every lecture's problem set is in your python-30 repository, and tinyml is a library you designed, tested and shipped yourself.
