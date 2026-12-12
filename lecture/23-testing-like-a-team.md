# Lecture 23: Testing like a team

> Unit 6 · about 1.5 hours · Builds on: Lectures 5, 17, 18, 22 · Used in: Lecture 24 (CI runs these tests on every change) and the capstone

## Why this matters

In Lecture 5 you wrote tests next to your scripts. A team's test suite has more to handle: shared test data, code that touches files, randomness, time and the network, numerical results that are only approximately equal, and a way to know which code isn't tested at all. These are pytest's power tools, and they're how professional projects keep hundreds of contributors from breaking each other's work. Your `python_30` package gets a real test suite today.

## Today

| Part | Time |
|---|---|
| 1: Layout and configuration | 5 min |
| 2-3: Fixtures and `conftest.py` | 15 min |
| 4: Built-in fixtures: `tmp_path`, `monkeypatch`, `capsys`, `caplog` | 10 min |
| 5-6: Randomness, numerical tests, markers | 5 min |
| 7-8: Coverage and property-based testing | 10 min |
| Problem set | 45 min |

## 1. Layout and configuration

Package tests live in a top-level `tests/` folder that mirrors the package:

```text
python-30/
├── src/python_30/
│   ├── text.py
│   └── linalg.py
└── tests/
    ├── conftest.py
    ├── test_text.py
    └── test_linalg.py
```

Tests import the **installed** package (`from python_30.text import pretokenize`), which is exactly what the `src/` layout guarantees (Lecture 22). Configure pytest in `pyproject.toml`:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra --strict-markers"
markers = ["slow: takes more than a second"]
```

- `testpaths`: where `uv run pytest` looks when you don't name a folder. Only `tests`: the pset folders keep being run one at a time (Lecture 5), and from now on CI (Lecture 24) runs the package's suite.
- `-ra`: print a short summary of every test that didn't simply pass (skipped, xfailed, failed).
- `--strict-markers`: a typo in a marker name is an error instead of a silently ignored marker.

## 2. Fixtures: shared setup

A **fixture** is a function that prepares something a test needs. A test asks for it by naming it as a parameter, and pytest calls the fixture and passes in the result. You've already used the built-in `tmp_path`.

```py
import numpy as np
import pytest


@pytest.fixture
def rng() -> np.random.Generator:
    return np.random.default_rng(0)


@pytest.fixture
def small_matrix_data(rng):                 # fixtures can use other fixtures
    return rng.normal(size=(4, 3))


def test_shape(small_matrix_data):
    assert small_matrix_data.shape == (4, 3)
```

Each test gets a **fresh** result by default, so tests can't affect each other through shared data.

### Setup and teardown with `yield`

A fixture can clean up after the test by yielding instead of returning. It's a generator (Lecture 17) used like a context manager (Lecture 18): everything before `yield` is setup, everything after is teardown, and teardown runs even if the test fails.

```py
@pytest.fixture
def log_file(tmp_path):
    path = tmp_path / "run.log"
    handle = open(path, "w", encoding="utf-8")
    yield handle
    handle.close()
```

### Scope

`@pytest.fixture(scope="module")` creates the value once per test file instead of once per test; `scope="session"` once for the whole run. Use wider scopes for expensive, **read-only** resources (loading a dataset, training a small model once). A shared mutable object would let one test break another.

## 3. `conftest.py`: fixtures for many files

Fixtures defined in `tests/conftest.py` are available to every test in that folder and below, without imports. Put shared test data there: a seeded random generator, a small text corpus, a tiny dataset. pytest finds `conftest.py` files automatically.

## 4. Built-in fixtures you'll use constantly

### `tmp_path`: a fresh folder (Lecture 5)

### `monkeypatch`: temporarily replace things

```py
import time

from python_30.utils import retry


def test_retry_does_not_really_sleep(monkeypatch):
    sleeps = []
    monkeypatch.setattr(time, "sleep", lambda seconds: sleeps.append(seconds))

    calls = 0

    @retry(times=3, delay=1.0)
    def flaky():
        nonlocal calls
        calls += 1
        if calls < 3:
            raise ValueError("not yet")
        return "ok"

    assert flaky() == "ok"
    assert sleeps == [1.0, 1.0]
```

`monkeypatch.setattr(obj, "name", value)` replaces an attribute for the duration of one test and restores it afterwards, even if the test fails. Here, the test runs instantly and still checks that `retry` would have waited twice. Also useful: `monkeypatch.setenv("API_KEY", "test")`, `monkeypatch.delenv(...)` and `monkeypatch.chdir(tmp_path)`.

One subtlety: patch the name **where it's looked up**. If `utils.py` did `from time import sleep`, it would hold its own reference to `sleep`, and you'd need `monkeypatch.setattr("python_30.utils.sleep", ...)`. Using `time.sleep(...)` in the code (looking it up on the module at call time) makes patching simpler.

### `capsys` and `caplog`: capture output and logs

```py
def test_main_prints_version(capsys):
    from python_30 import main

    main()
    out = capsys.readouterr().out
    assert out.startswith("python-30 ")


def test_warning_logged(caplog):
    with caplog.at_level("WARNING"):
        do_something_that_warns()
    assert "skipped" in caplog.text
```

## 5. Randomness and numbers

**Randomness:** make it injectable and seeded. Functions that take an `rng` parameter (as yours do since Lecture 9) can be tested deterministically: pass `np.random.default_rng(0)` and the output is the same every run. For statistical behaviour ("shuffling changes the order"), test properties that hold for every seed rather than exact values, or use a fixed seed and say so in the test name.

**Numbers:** compare arrays with NumPy's testing helpers, which print useful messages on failure:

```pycon
>>> import numpy as np
>>> np.testing.assert_allclose([1.0, 2.0], [1.0, 2.0 + 1e-9])
>>> np.testing.assert_allclose([1.0, 2.0], [1.0, 2.1])
Traceback (most recent call last):
  ...
AssertionError: ...
```

The failure message reports the tolerance, how many elements mismatched, and the largest absolute and relative differences. `rtol` (relative tolerance, default `1e-7`) and `atol` (absolute tolerance, default `0`) control what counts as equal; near zero, relative tolerance is meaningless, so set `atol`. Use `np.testing.assert_array_equal` for exact comparisons of integer arrays.

## 6. Markers

```py
@pytest.mark.slow
def test_full_training_run(): ...


@pytest.mark.skipif(sys.platform == "win32", reason="uses POSIX paths")
def test_paths(): ...


@pytest.mark.xfail(reason="known bug #12, fix in progress")
def test_unicode_letters(): ...
```

- Custom markers like `slow` let you run subsets: `uv run pytest -m "not slow"` while you're working, everything in CI.
- `skipif` skips a test when a condition holds.
- `xfail` marks a test as expected to fail, documenting a known bug without breaking the suite. When the bug is fixed, pytest reports the unexpected pass.

## 7. Coverage: what did the tests never run?

```bash
$ uv add --dev pytest-cov
$ uv run pytest --cov=python_30 --cov-branch --cov-report=term-missing
```

```text
Name                       Stmts   Miss Branch BrPart  Cover   Missing
----------------------------------------------------------------------
src/python_30/text.py         58      4     22      3    91%   41-44, 77->80
src/python_30/utils.py        49      0     12      0   100%
```

**Coverage** measures which lines (and, with `--cov-branch`, which `if`/`else` branches) your tests executed. `Missing` lists the exact lines never run: there, a bug could hide and no test would notice.

Two warnings:

- 100% coverage doesn't mean correct code. A test can run a line without checking its result.
- Chasing the last few percent with pointless tests wastes time. Aim high (85-95%) and make sure every **error path** is covered, since that's where untested code usually breaks.

## 8. Property-based testing with Hypothesis

Example-based tests check the cases you thought of. **Property-based** tests state a rule that must hold for **all** inputs and let the library generate hundreds of inputs, including nasty ones you wouldn't think of.

```py
from hypothesis import given
from hypothesis import strategies as st

from python_30.text import pretokenize


@given(st.text())
def test_pretokenize_loses_nothing(text):
    assert "".join(pretokenize(text)) == text
```

When a property fails, Hypothesis **shrinks** the input to a minimal failing example, often a single strange character, and remembers it for the next run. Good properties to look for:

- **Round trips:** `decode(encode(x)) == x`, `from_json(to_json(c)) == c`
- **Invariants:** softmax rows sum to 1; `minibatches` covers every index exactly once
- **Equivalence with a simple version:** the vectorized function equals the loop version
- **Algebra:** `(A.T).T == A`, `(A + B) - B == A` for integer matrices

```bash
$ uv add --dev hypothesis
```

## What makes a good test

- **Fast:** the whole suite should run in seconds, so you run it constantly. Mark slow tests.
- **Isolated:** no test depends on another, on run order, or on files outside `tmp_path`.
- **Deterministic:** seeded randomness, no real network, no real clock.
- **About behaviour:** test what a function promises, not how it's written, so refactoring doesn't break tests.
- **Readable:** the test name states the behaviour; a failure message says what went wrong.

## Cheat sheet

| Task | Tool |
|---|---|
| Shared test data | `@pytest.fixture` in `tests/conftest.py` |
| Setup and teardown | a fixture that `yield`s |
| Temporary files | `tmp_path` |
| Replace an attribute or env var | `monkeypatch.setattr(...)`, `monkeypatch.setenv(...)` |
| Captured printed output / logs | `capsys.readouterr().out`, `caplog.text` |
| Array comparison | `np.testing.assert_allclose(a, b, atol=...)` |
| Run fast tests only | `uv run pytest -m "not slow"` |
| Coverage | `uv run pytest --cov=python_30 --cov-branch --cov-report=term-missing` |
| Property test | `@given(st.text())` |

## Common mistakes

- Module- or session-scoped fixtures that return mutable objects tests then modify.
- Tests that call the real network or sleep for real.
- Patching a name in the wrong module.
- Comparing float arrays with `==`.
- Treating coverage as a goal instead of a map of untested code.

## Read real code

NumPy ships its own tests inside the installed package. Find the tests for `linspace` (search for `def test_` inside `numpy/_core/tests/test_function_base.py` in your `.venv`). How do they test the `endpoint=False` behaviour and dtype handling? Which NumPy testing helpers do they use? Large projects test exactly like this, just with more cases.

## Check yourself

1. Why does a fixture that `yield`s run its teardown even when the test fails?
2. Your function does `from time import sleep` and calls `sleep(1)`. Why doesn't `monkeypatch.setattr(time, "sleep", ...)` stop it from sleeping?
3. Your code has 100% coverage. Can it still have bugs?

<details>
<summary>Answers</summary>

1. pytest drives the fixture generator like a context manager: it resumes the generator after the test in a `finally`-style step, whatever the test's outcome.
2. `from time import sleep` copied a reference to the original function into your module's namespace when it was imported. Patching `time.sleep` changes the `time` module's attribute, not your module's name. Patch `your_module.sleep` instead.
3. Yes. Coverage only shows that lines ran, not that their results were checked or that every input was handled correctly.

</details>

## Problem set 23: a test suite for `python_30`

Set up: `uv add --dev pytest-cov hypothesis`, and add the `[tool.pytest.ini_options]` block from the lecture to `pyproject.toml`.

### Part 1: `tests/conftest.py`

Create shared fixtures:

- `rng`: `np.random.default_rng(0)`
- `tiny_text`: a short string with a few repeated words and punctuation
- `blobs`: a small 3-class dataset from `make_blobs`, with a fixed seed
- `train_config`: a default `TrainConfig`

### Part 2: one test file per module

Write `tests/test_text.py`, `test_linalg.py`, `test_data.py`, `test_ml.py`, `test_utils.py` and `test_config.py`. Move the most valuable package-level tests from your pset folders into them (and delete the duplicates from the psets), then fill the gaps. Requirements:

- at least one fixture-based test in every file
- `tmp_path` for every function that reads or writes files (`TrainConfig.to_json`/`from_json`, and a streaming tokenizer if you moved one in)
- `monkeypatch` for `retry`: no real sleeping, and a check of how many times it would have slept
- `capsys` for the output of `python_30.main()`
- `caplog` for at least one logging behaviour
- `np.testing.assert_allclose` for every float array comparison
- one test marked `@pytest.mark.slow` (for example, kNN on a larger dataset), and confirm that `-m "not slow"` skips it

### Part 3: properties

Write at least four Hypothesis tests, for example:

- `"".join(pretokenize(s)) == s` for any text
- `decode(encode(tokens)) == tokens` for tokens that are all in the vocabulary
- for integer matrices, `A.transpose().transpose() == A` and `(A + B) - B == A` (generate shapes with `st.integers(1, 5)` and fill values with `st.lists`)
- `minibatches` covers every index exactly once for any `n` in 1-200 and `batch_size` in 1-50

If Hypothesis finds a failing case, **keep the shrunk example as a normal regression test**, fix the bug, and note what it was in `NOTES.md`. If it finds nothing, look at a few of the inputs it generates (print them inside the test once, with `-s`) and note in `NOTES.md` which strange inputs you'd never have written by hand.

### Part 4: coverage

Run:

```bash
$ uv run pytest --cov=python_30 --cov-branch --cov-report=term-missing
```

Get every module to **at least 85%**. For each module still below 100%, write one line in `NOTES.md` saying what the missing lines are and why you decided they're fine untested (or test them).

### Read real code

Do the NumPy `linspace` tests reading and write your observations in `NOTES.md`.

### Submit

```bash
$ uv run pytest --cov=python_30 --cov-branch
$ git add tests pyproject.toml uv.lock psets
$ git commit -m "Add test suite for python_30 with fixtures, properties and coverage"
```

Done when:

- [ ] The suite runs in a few seconds with `-m "not slow"`
- [ ] Coverage is at least 85% for every module
- [ ] No test sleeps for real or touches files outside `tmp_path`
- [ ] At least four property-based tests pass
