# Lecture 29: Capstone part 1: tinyml foundations

> Unit 8 · about 2-3 hours (split it over two sittings if you like) · Builds on: everything, especially Lectures 13, 19-25, 28

## Why this matters

The capstone puts the whole course into one project you can show anyone: **tinyml**, a small machine-learning library in pure NumPy with a scikit-learn-style API, built and released the way a team builds software. You'll design an API, implement the math of two classic models, test it against scikit-learn as a reference, and ship it through issues, pull requests and CI. Part 1 builds the foundation and linear regression; Part 2 (Lecture 30) adds logistic regression, documentation and the release.

This lecture introduces only a few new ideas (API design, docstring conventions, reference testing); most of the session is building.

## Today

| Part | Time |
|---|---|
| 1: Designing the API | 10 min |
| 2: A base class that inspects itself | 10 min |
| 3: Docstrings in NumPy style | 5 min |
| 4: The math for linear regression, as code | 5 min |
| 5: Testing against a reference | 5 min |
| Problem set (the build) | 1.5-2.5 hours |

## 1. Designing the API

Good library APIs follow a few principles, and scikit-learn (Lecture 28) shows all of them:

- **One way to do things.** Every model has `fit(X, y)` returning `self`, then `predict(X)` and `score(X, y)`.
- **Sensible defaults.** `LinearRegression()` should just work.
- **Keyword-only hyperparameters** (Lecture 16): `LinearRegression(method="gd", lr=0.05)`, never positional.
- **Fail fast with clear messages** (Lecture 21): wrong shapes, NaNs and calling `predict` before `fit` raise immediately and say what's wrong.
- **Learned state ends with `_`**, so users (and `_check_fitted`) can tell a fitted model from an unfitted one.
- **No hidden global state:** randomness comes from a seed or a `Generator` the user controls (Lecture 26).

Here's the package you'll build across both parts:

```text
tinyml/
├── pyproject.toml
├── README.md
├── CHANGELOG.md
├── .github/workflows/ci.yml
├── .pre-commit-config.yaml
├── src/tinyml/
│   ├── __init__.py        # public API and __version__
│   ├── exceptions.py      # TinyMLError, NotFittedError
│   ├── base.py            # BaseModel
│   ├── preprocessing.py   # StandardScaler, train_test_split
│   ├── metrics.py         # mean_squared_error, r2_score, accuracy_score
│   ├── linear.py          # LinearRegression             (part 1)
│   ├── data.py            # minibatches                  (part 2)
│   └── logistic.py        # LogisticRegression           (part 2)
├── tests/
└── notebooks/demo.ipynb   (part 2)
```

tinyml depends only on NumPy. scikit-learn is a **dev** dependency, used only in tests as the reference.

## 2. A base class that inspects itself

Lecture 28 explained that scikit-learn's `get_params` reads the `__init__` signature. You can build the same thing in a few lines with `inspect`:

```python
import inspect


class Base:
    def get_params(self) -> dict:
        names = [p for p in inspect.signature(type(self).__init__).parameters if p != "self"]
        return {name: getattr(self, name) for name in names}

    def __repr__(self) -> str:
        args = ", ".join(f"{k}={v!r}" for k, v in self.get_params().items())
        return f"{type(self).__name__}({args})"


class Ridge(Base):
    def __init__(self, alpha: float = 1.0, *, fit_intercept: bool = True) -> None:
        self.alpha = alpha
        self.fit_intercept = fit_intercept
```

```pycon
>>> Ridge(alpha=0.5)
Ridge(alpha=0.5, fit_intercept=True)
>>> Ridge().get_params()
{'alpha': 1.0, 'fit_intercept': True}
```

Every subclass gets a correct `__repr__` and `get_params` for free, as long as it follows the rule "store each `__init__` argument under its own name". Your `BaseModel` combines this with `abc.ABC` (Lecture 19) so that every model must implement `fit` and `predict`.

## 3. Docstrings in NumPy style

Most scientific Python projects document public functions in the **NumPy docstring format**. Editors render it, and documentation tools turn it into web pages:

```py
def r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Coefficient of determination.

    Parameters
    ----------
    y_true : ndarray of shape (n_samples,)
        True target values.
    y_pred : ndarray of shape (n_samples,)
        Predicted target values.

    Returns
    -------
    float
        1 minus the ratio of the residual sum of squares to the total sum
        of squares. 1.0 is a perfect fit; 0.0 matches always predicting the mean.

    Raises
    ------
    ValueError
        If the arrays have different shapes.
    """
```

Note how the docstring states **shapes**. For array code, that's the most useful information a reader can get.

## 4. Linear regression, as code

From Lecture 13, with `X` of shape `(n, d)`, weights `w` of shape `(d,)` and intercept `b`:

- **Prediction:** `X @ w + b`
- **Loss:** `L = (1 / 2n) * ||Xw + b - y||²`
- **Gradients:** `∂L/∂w = Xᵀ r / n` and `∂L/∂b = mean(r)`, where `r = Xw + b - y` is the residual vector
- **Closed form:** solve least squares on `X` with a column of ones added (use `np.linalg.lstsq`, not the normal equations, for stability)
- **R²:** `1 - Σ(y - ŷ)² / Σ(y - ȳ)²`

Two details make gradient descent behave:

1. **Standardise the features first.** scikit-learn ships the diabetes features pre-scaled to tiny values (every column has a standard deviation of about 0.048; check `X.std(axis=0)`), and gradient descent on them crawls. Lecture 13 showed how much feature scale controls convergence. Your demo and gradient-descent tests standardise first.
2. **Stop when progress stops.** Besides `max_iter`, stop when the loss improves by less than `tol` from one iteration to the next, and record how many iterations ran in `n_iter_`.

## 5. Testing against a reference

When implementing a known algorithm, the strongest test is to compare with a trusted implementation on real data, an **oracle test**:

```py
def test_lstsq_matches_sklearn(diabetes):
    X, y = diabetes
    ours = LinearRegression(method="lstsq").fit(X, y)
    ref = sklearn.linear_model.LinearRegression().fit(X, y)
    np.testing.assert_allclose(ours.coef_, ref.coef_, rtol=1e-6)
    np.testing.assert_allclose(ours.intercept_, ref.intercept_, rtol=1e-6)
```

Choose the tolerance deliberately: closed-form solutions should agree almost exactly; an iterative method only to the precision it converged to. Combine oracle tests with the other kinds you know: property tests (Lecture 23), gradient checks (Lecture 16) and edge cases.

## Cheat sheet

| Task | Code |
|---|---|
| New package project | `uv init --package tinyml --python 3.12` |
| Reference library for tests only | `uv add --dev scikit-learn` |
| Built-in test data | `sklearn.datasets.load_diabetes(return_X_y=True)` |
| Read constructor parameters | `inspect.signature(type(self).__init__).parameters` |
| Abstract interface | `class BaseModel(ABC)` with `@abstractmethod` |
| Stable least squares | `np.linalg.lstsq(X1, y)` |
| Oracle test | `np.testing.assert_allclose(ours, reference, rtol=...)` |

## Problem set 29: build tinyml, part 1

Work in a **new** repository, `tinyml`, separate from python-30. Treat it like a team project: every change goes through an issue, a branch and a pull request with green CI. That is the point of the capstone as much as the code.

### Step 1: project setup (one pull request)

1. `uv init --package tinyml --python 3.12`, then `uv add numpy` and `uv add --dev pytest pytest-cov hypothesis ruff mypy pre-commit scikit-learn`.
2. Configure the tools in `pyproject.toml`: copy the Ruff settings from Lecture 22 and the pytest settings from Lecture 23 (with `testpaths = ["tests"]`), and add mypy in strict mode for the package code:

   ```toml
   [tool.mypy]
   strict = true      # every function fully typed, no implicit Any (Lecture 20)
   files = ["src"]    # what a plain `uv run mypy` checks
   ```

   Then add `.pre-commit-config.yaml` (Lecture 22).
3. Add the CI workflow from Lecture 24 (it already runs Ruff, mypy and pytest with coverage; change `--cov=python_30` to `--cov=tinyml`).
4. Add a `README.md` with a one-paragraph description and a "Development" section, a `CHANGELOG.md` with an empty `## Unreleased` section, and a license (`LICENSE`; MIT is a common choice for small projects).
5. Create the repository on GitHub (`gh repo create tinyml --public --source=. --push`), add a ruleset protecting `main`, and check that CI passes on the setup PR.

### Step 2: plan with issues

Create one issue per component, all under a **milestone** named `v0.1.0` (Issues → Milestones): base class, preprocessing, metrics, linear regression (closed form), linear regression (gradient descent). Each issue says what's done when, for example "matches scikit-learn's coefficients on the diabetes dataset to 1e-6".

### Step 3: build, one pull request per issue

**`exceptions.py`**: `TinyMLError(Exception)` as the package's base error, and `NotFittedError(TinyMLError, AttributeError)`.

**`base.py`**: `BaseModel(ABC)` with:

- `get_params()` and `__repr__` from section 2
- abstract `fit(X, y)` and `predict(X)`
- `_check_fitted()`: raises `NotFittedError` naming the class if no attribute ending in `_` exists yet (look at `vars(self)`)
- `_validate_X(X)` and `_validate_X_y(X, y)`: convert to `float64` arrays, require `X` to be 2D and `y` 1D with matching lengths, and reject NaN or infinite values, each with a clear `ValueError`

**`preprocessing.py`**:

- `StandardScaler` with `fit`, `transform`, `fit_transform` and `inverse_transform`; learned `mean_` and `scale_`; zero-variance features get a scale of 1. It can inherit from `BaseModel`, or you can give it a small base of its own; justify your choice in the pull request description.
- `train_test_split(X, y, *, test_size=0.25, seed=None)`: shuffles with `np.random.default_rng(seed)` and returns `X_train, X_test, y_train, y_test`.

**`metrics.py`**: `mean_squared_error`, `r2_score` and `accuracy_score`, with NumPy-style docstrings and shape checks.

**`linear.py`**:

```py
class LinearRegression(BaseModel):
    def __init__(self, *, method: Literal["lstsq", "gd"] = "lstsq", lr: float = 0.1,
                 max_iter: int = 1000, tol: float = 1e-8, fit_intercept: bool = True) -> None: ...
    def fit(self, X, y) -> Self: ...
    def predict(self, X) -> np.ndarray: ...
    def score(self, X, y) -> float: ...   # R²
```

- `method="lstsq"` solves least squares with `np.linalg.lstsq` (adding a column of ones when `fit_intercept=True`).
- `method="gd"` runs vectorized batch gradient descent from zeros, records `loss_history_` (one value per iteration), stops early when the improvement is below `tol`, and sets `n_iter_`.
- Both set `coef_` (shape `(d,)`) and `intercept_` (a float; `0.0` when `fit_intercept=False`).
- Validate hyperparameters in `fit` (Lecture 28's rule): an unknown `method`, a non-positive `lr` or `max_iter` raise `ValueError`.

**`__init__.py`** exports the public classes and functions with `__all__`, plus `__version__`.

### Step 4: tests

Put a `diabetes` fixture in `tests/conftest.py` (`load_diabetes(return_X_y=True)`, standardised with **your** `StandardScaler` for the gradient-descent tests). At least:

- oracle tests: `lstsq` matches `sklearn.linear_model.LinearRegression` to `rtol=1e-6`; `gd` on standardised features matches with `rtol=1e-3, atol=1e-2`. Find a learning rate and iteration count that get there and keep the test under a second. Hint: gradient descent diverges if the learning rate exceeds `2 / λ_max`, where `λ_max` is the largest eigenvalue of `XᵀX / n` (compute it with `np.linalg.eigvalsh`, Lecture 13), and the diabetes features are correlated, so expect thousands of iterations rather than hundreds.
- your metrics match `sklearn.metrics` on random inputs
- your `StandardScaler` matches `sklearn.preprocessing.StandardScaler`; a Hypothesis property that `inverse_transform(transform(X))` returns `X`
- `loss_history_` never increases for a small learning rate, and `n_iter_ < max_iter` when it converges early
- errors: `predict` before `fit` raises `NotFittedError`; NaN input, wrong shapes and bad hyperparameters raise `ValueError`
- `repr(LinearRegression(method="gd"))` shows every parameter

Coverage target: **90%** or more.

### Done when

- [ ] Every component arrived through its own issue and pull request, and CI is green on `main`
- [ ] `main` is protected
- [ ] The oracle tests pass for both fitting methods
- [ ] Coverage is at least 90%
