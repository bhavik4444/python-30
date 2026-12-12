# Lecture 28: scikit-learn: the API every ML library copies

> Unit 7 · about 1.5 hours · Builds on: Lectures 11-13, 19, 20, 27 · Used in: Lectures 29-30 (your capstone copies this design)

## Why this matters

scikit-learn is the standard library for classical machine learning, and its design is everywhere: XGBoost, LightGBM and many deep learning wrappers offer the same `fit`/`predict` interface. Learning it well teaches you two things at once: how to evaluate models honestly (train/test splits, cross-validation, avoiding data leakage), and how a large library uses the Python you've learned (classes, protocols, mixins, introspection). Your capstone, `tinyml`, follows the same conventions.

Set up: `uv add scikit-learn`.

## Today

| Part | Time |
|---|---|
| 1-2: The estimator API | 15 min |
| 3: Splits and data leakage | 10 min |
| 4: Pipelines and `ColumnTransformer` | 10 min |
| 5: Cross-validation, metrics, tuning | 5 min |
| 6: Writing your own estimator | 5 min |
| Problem set | 45 min |

## 1. Estimators: `fit`, then use

```python
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, stratify=y, random_state=0
)
```

```pycon
>>> X.shape, y.shape
((569, 30), (569,))
>>> X_train.shape, X_test.shape
((426, 30), (143, 30))
>>> scaler = StandardScaler().fit(X_train)
>>> scaler.mean_.shape
(30,)
>>> X_train_s = scaler.transform(X_train)
>>> model = LogisticRegression(max_iter=1000)
>>> model.fit(X_train_s, y_train) is model
True
>>> model.coef_.shape
(1, 30)
>>> round(model.score(scaler.transform(X_test), y_test), 3)
0.958
```

Every object in scikit-learn is an **estimator**, and they all follow the same rules:

| Rule | Example |
|---|---|
| **Hyperparameters** go to `__init__` and are stored unchanged | `LogisticRegression(alpha=2.0, max_iter=1000)` |
| `fit(X, y)` **learns** from data and **returns `self`** | so `StandardScaler().fit(X)` gives you the fitted scaler |
| **Learned** attributes end with an underscore | `scaler.mean_`, `model.coef_`, `model.classes_` |
| **Transformers** have `transform` (and `fit_transform`) | scalers, encoders, imputers, PCA |
| **Predictors** have `predict` (and often `predict_proba`, `score`) | classifiers, regressors |
| `X` is 2D `(n_samples, n_features)`, `y` is 1D `(n_samples,)` | the shapes from Lecture 9 |

The trailing underscore is a useful convention: if `model.coef_` exists, the model has been fitted. Calling `predict` before `fit` raises `NotFittedError`.

## 2. Why hyperparameters are stored unchanged

```pycon
>>> LogisticRegression(alpha=2.0).get_params()["alpha"]
2.0
```

(`alpha` is the regularisation strength: larger means simpler models. scikit-learn 1.10 introduced it for `LogisticRegression`; older code and tutorials use `C`, which is `1 / alpha`, and you'll get a deprecation warning if you set `C` yourself.)

`get_params` works by **reading the `__init__` signature** (with `inspect`, like Lecture 20's `inspect.signature`) and looking up an attribute with each parameter's name. That's why scikit-learn's rule is strict: `__init__` may only store its arguments as attributes with the same names, with no validation and no computation. All checks happen in `fit`. In return, any estimator can be copied with fresh settings (`sklearn.base.clone`), printed with its parameters, and tuned automatically by grid search.

## 3. Train/test splits and data leakage

The goal of a model is to work on **new** data. So you hold back a **test set** that plays no part in training, and evaluate on it once at the end.

- `test_size=0.25` holds back a quarter of the samples.
- `stratify=y` keeps the class proportions the same in both parts, which matters for imbalanced data.
- `random_state=0` makes the split reproducible (Lecture 26's seeds again).

**Data leakage** is when information from the test set sneaks into training, making results look better than they'll ever be in reality. The classic mistake:

```py
# WRONG: the scaler sees the test samples' mean and std
X_scaled = StandardScaler().fit_transform(X)
X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, random_state=0)

# RIGHT: learn the scaling from the training data only
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0)
scaler = StandardScaler().fit(X_train)
X_train_s, X_test_s = scaler.transform(X_train), scaler.transform(X_test)
```

Every step that **learns** something from data (means, standard deviations, category lists, imputation values, selected features) must learn it from the training data only. This is exactly why pset 11 split standardizing into two functions, `fit_standardizer` (learn the statistics) and `standardize` (apply them). Other common leaks: duplicate samples appearing in both sets, features that encode the answer, and tuning hyperparameters by repeatedly checking the test set.

## 4. Pipelines: preprocessing that can't leak

A **pipeline** chains transformers and a final estimator into one estimator:

```pycon
>>> pipe = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
>>> pipe.fit(X_train, y_train).score(X_test, y_test) == model.score(scaler.transform(X_test), y_test)
True
>>> list(pipe.named_steps)
['standardscaler', 'logisticregression']
```

`pipe.fit` fits each step on the training data and passes the transformed data along; `pipe.score` and `pipe.predict` only **transform** with what was learned. The pipeline is itself an estimator, so everything that works on a model (cross-validation, grid search) works on the whole pipeline, with no possibility of fitting the scaler on held-out data.

### Mixed column types: `ColumnTransformer`

Real tables (like the penguins) mix numbers and categories, often with missing values. A `ColumnTransformer` applies a different pipeline to each group of columns and stacks the results side by side:

```python
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder

frame = pd.DataFrame({
    "age": [25, 32, None, 51],
    "income": [30_000, 52_000, 41_000, None],
    "city": ["Oslo", "Lima", "Oslo", None],
})
numeric = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
categorical = make_pipeline(
    SimpleImputer(strategy="most_frequent"), OneHotEncoder(handle_unknown="ignore")
)
preprocess = ColumnTransformer([
    ("num", numeric, ["age", "income"]),
    ("cat", categorical, ["city"]),
])
```

```pycon
>>> preprocess.fit_transform(frame).shape
(4, 4)
>>> preprocess.get_feature_names_out().tolist()
['num__age', 'num__income', 'cat__city_Lima', 'cat__city_Oslo']
```

- `SimpleImputer` fills missing values with a statistic **learned in `fit`**, so imputation can't leak either.
- `OneHotEncoder(handle_unknown="ignore")` learns the categories from the training data and encodes a never-seen category as all zeros instead of crashing.
- Columns are selected by **name**, straight from a pandas DataFrame.
- Put `preprocess` and a model into one `make_pipeline(...)` and the whole thing, from raw table to prediction, is a single estimator.

## 5. Evaluating honestly

### Cross-validation

One train/test split gives one number, which depends on which samples happened to land in the test set. **k-fold cross-validation** splits the training data into `k` parts, trains `k` times (each time holding out a different part) and reports `k` scores:

```pycon
>>> from sklearn.model_selection import cross_val_score
>>> scores = cross_val_score(pipe, X_train, y_train, cv=5)
>>> scores.shape
(5,)
```

Report the mean **and** the spread (`scores.mean()`, `scores.std()`). If two models differ by less than the spread, you can't honestly say which is better. For classifiers, `cv=5` uses stratified folds automatically.

### Metrics

Accuracy hides a lot, especially with imbalanced classes. `sklearn.metrics` has the rest:

| Metric | Answers |
|---|---|
| `confusion_matrix(y_true, y_pred)` | which classes get confused with which (your pset 12 function) |
| `precision_score` | of the samples predicted positive, how many really are? |
| `recall_score` | of the real positives, how many did we find? |
| `f1_score` | the harmonic mean of precision and recall |
| `classification_report` | all of the above, per class, as text |

### Tuning hyperparameters

`GridSearchCV` tries every combination in a grid with cross-validation **on the training data**, then refits the best one:

```py
from sklearn.model_selection import GridSearchCV

search = GridSearchCV(pipe, {"logisticregression__alpha": [0.1, 1, 10, 100]}, cv=5)
search.fit(X_train, y_train)
search.best_params_, search.best_score_
```

The `step__parameter` names (double underscore) reach into the pipeline's steps; that's `get_params` and `set_params` at work. Only after choosing everything do you touch the test set, once.

## 6. Writing your own estimator

Follow the conventions and your class works inside pipelines, cross-validation and grid search:

```python
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.utils.validation import check_is_fitted


class MeanCenterer(TransformerMixin, BaseEstimator):
    """Subtract each feature's training mean, optionally divide by its std."""

    def __init__(self, with_scale: bool = False):
        self.with_scale = with_scale          # store hyperparameters, nothing else

    def fit(self, X, y=None):
        X = np.asarray(X, dtype=float)
        self.mean_ = X.mean(axis=0)           # learned state ends with _
        self.scale_ = X.std(axis=0) if self.with_scale else np.ones(X.shape[1])
        return self

    def transform(self, X):
        check_is_fitted(self)
        return (np.asarray(X, dtype=float) - self.mean_) / self.scale_
```

```pycon
>>> MeanCenterer().fit_transform([[1.0, 10.0], [3.0, 30.0]])
array([[ -1., -10.],
       [  1.,  10.]])
>>> MeanCenterer(with_scale=True)
MeanCenterer(with_scale=True)
>>> MeanCenterer().transform([[1.0, 2.0]])
Traceback (most recent call last):
  ...
sklearn.exceptions.NotFittedError: This MeanCenterer instance is not fitted yet. Call 'fit' with appropriate arguments before using this estimator.
```

- `BaseEstimator` provides `get_params`, `set_params` and the nice repr, all by inspecting `__init__`.
- `TransformerMixin` provides `fit_transform` for free, built from your `fit` and `transform`. (`ClassifierMixin` similarly provides `score` from `predict`.) Mixins go to the **left** of `BaseEstimator`.
- `check_is_fitted` looks for attributes ending in `_`, exactly the convention from section 1.

These are the protocol and mixin ideas from Lecture 19, used at scale.

## Cheat sheet

| Task | Code |
|---|---|
| Reproducible stratified split | `train_test_split(X, y, test_size=0.25, stratify=y, random_state=0)` |
| Fit, then use | `est.fit(X_train, y_train)`, `est.predict(X_test)` |
| Learned state | attributes ending in `_` |
| Chain steps | `make_pipeline(StandardScaler(), LogisticRegression())` |
| Different preprocessing per column | `ColumnTransformer([("num", ..., num_cols), ("cat", ..., cat_cols)])` |
| Cross-validated scores | `cross_val_score(pipe, X_train, y_train, cv=5)` |
| Detailed metrics | `classification_report(y_test, y_pred)` |
| Grid search | `GridSearchCV(pipe, {"step__param": [...]}, cv=5)` |
| Copy with fresh state | `sklearn.base.clone(est)` |
| Custom transformer | `class X(TransformerMixin, BaseEstimator)` |

## Common mistakes

- Fitting a scaler, imputer or encoder on the full dataset before splitting.
- Checking the test score after every change, which turns the test set into training data.
- Validating parameters in `__init__` instead of `fit`.
- Reporting a single cross-validation mean without its spread.
- Comparing models trained on different splits.

## Read real code

Read `StandardScaler.transform` and `StandardScaler.fit` in your environment (Ctrl+click them in VS Code). Notice how `fit` simply calls `partial_fit`, which updates running statistics, and how much of the code is input validation compared to the actual `(X - mean) / scale`. Then find how it handles a feature whose standard deviation is zero: compare it with your own pset 11 standardizer.

## Check yourself

1. Why does `fit` return `self`?
2. Why must `__init__` not modify or validate its parameters?
3. You scale the whole dataset, then cross-validate a logistic regression. Your score is 0.97. What's wrong, and what do you change?

<details>
<summary>Answers</summary>

1. So calls can chain, as in `StandardScaler().fit(X).transform(X)` or `pipe.fit(X, y).score(...)`.
2. `get_params`, `clone` and grid search rebuild and inspect estimators through the `__init__` signature, expecting each parameter stored unchanged under its own name. Computation or validation there breaks those tools.
3. The scaler learned from samples that later serve as validation folds: leakage, so 0.97 is optimistic. Put the scaler inside a pipeline and cross-validate the pipeline.

</details>

## Problem set 28

Work in `psets/pset28/`. `uv add scikit-learn` first.

### Problem 1: an sklearn-compatible scaler (`minmax.py`)

```py
class MinMaxScalerLite(TransformerMixin, BaseEstimator):
    def __init__(self, feature_range: tuple[float, float] = (0.0, 1.0)): ...
    def fit(self, X, y=None): ...
    def transform(self, X): ...
    def inverse_transform(self, X): ...
```

- `fit` validates `feature_range` (raise `ValueError` unless `low < high`) and learns `data_min_`, `data_max_` and `scale_`.
- `transform` maps each feature's training minimum to `low` and maximum to `high`. A **constant** feature (min equals max) must not produce NaN or inf; map it to `low`.
- `inverse_transform` undoes `transform`.
- None of the methods modify their input array.

Tests (`test_minmax.py`):

- results match `sklearn.preprocessing.MinMaxScaler` with `np.testing.assert_allclose`, for the default range and for `(-1, 1)`
- `inverse_transform(transform(X))` gives back `X`
- a constant column gives finite values
- `transform` before `fit` raises `NotFittedError` (import it with `from sklearn.exceptions import NotFittedError`)
- `clone(MinMaxScalerLite(feature_range=(-1, 1)))` keeps the parameter but has no fitted state
- it works as the first step of `make_pipeline(MinMaxScalerLite(), LogisticRegression())` on the breast cancer data, and inside `cross_val_score`
- an invalid range raises `ValueError` in `fit`, **not** in `__init__` (test both moments)

### Problem 2: a penguin classifier (`penguins_model.py`)

Use the raw `penguins.csv` from pset 27 loaded with pandas, so the `ColumnTransformer` works on named columns. Predict `species` from the four measurements plus `island` and `sex`.

1. Drop the two rows with no measurements. Split with `test_size=0.25`, `stratify`, and `random_state=0`.
2. Build the preprocessing with a `ColumnTransformer`: numeric columns get median imputation and standard scaling; categorical columns get most-frequent imputation and one-hot encoding with `handle_unknown="ignore"`.
3. Combine it with `LogisticRegression(max_iter=1000)` in a pipeline. Report 5-fold cross-validation accuracy on the **training** data as mean ± std.
4. Tune `alpha` over `[0.1, 1, 10, 100]` with `GridSearchCV`. Print the best `alpha` and its cross-validation score.
5. Evaluate the tuned pipeline **once** on the test set: print the accuracy and the `classification_report`, and save a confusion-matrix plot (your Lecture 14 function or `ConfusionMatrixDisplay.from_estimator(..., ax=ax)`).
6. Repeat steps 3-5 with `KNeighborsClassifier(n_neighbors=5)` instead of logistic regression, and compare.

**The leakage experiment.** Scale the numeric features of the **whole** dataset first, then cross-validate a plain logistic regression on that. Compare the score with the pipeline's. The difference may be small on this clean dataset. In `NOTES.md`, explain why the leaky version is still wrong, and describe a dataset where the same mistake would make a big difference.

### Read real code

Do the `StandardScaler` reading. In `NOTES.md`, write how it treats zero-variance features, and whether your pset 11 standardizer did the same.

### Submit

```bash
$ uv run pytest psets/pset28 -v
$ git add psets/pset28
$ git commit -m "Solve pset 28: custom scaler and penguin pipeline"
```

Done when:

- [ ] `MinMaxScalerLite` matches scikit-learn and works in pipelines, `clone` and cross-validation
- [ ] The test set is used exactly once, at the end
- [ ] `NOTES.md` explains the leakage experiment
