# python-30 lectures

Thirty lectures that take you from "I know some Python" to writing, reading and shipping Python the way ML engineers do. Each lecture teaches one connected set of ideas and ends with a problem set you solve yourself.

## How to use a lecture

Each lecture takes about 1.5 hours: roughly 40 minutes for the concepts and 50 minutes for the problem set. A few run 1.75-2 hours, and each lecture's header says so. The whole course is about 50 hours. The two capstone sessions are bigger (2-3 hours each), so split them over two sittings if you like.

1. Read the lecture with a terminal open next to it. Type every example into `uv run python` (the REPL) or a scratch file and run it. Reading code without running it builds much less skill.
2. Answer the "Check yourself" questions before opening the answers.
3. Solve the problem set in `psets/psetNN/` (for example `psets/pset07/`). You write all of the code. AI autocomplete stays off.
4. Run that pset's tests with `uv run pytest psets/psetNN`.
5. Commit with a clear message, for example `git commit -m "Solve pset 7: Matrix class"`.
6. Get your solution reviewed by a mentor, a peer or an AI assistant: style, correctness, edge cases and performance. Ask for a review, not for a rewrite.

A lecture is finished when its problem set is committed, not when you've read it.

If an ML course you're taking needs plotting or pandas before you get there, you can read the teaching parts of Lecture 14 (Matplotlib, which builds on Lectures 9-13) and then Lecture 27 (pandas, which builds on Lectures 5-14) early. Do their problem sets in order, because those use code from your earlier problem sets.

## Conventions

- Code blocks that start with `>>>` are REPL sessions. Type the line after `>>>` and you should see the output shown below it.
- Other Python blocks are complete snippets you can paste into a file and run.
- `$` at the start of a line means a shell command (don't type the `$`).
- Each problem set says exactly which files to create and which function names to use, so your tests and reviews line up with the lecture.
- Test one pset folder at a time: `uv run pytest psets/pset07`, not `uv run pytest psets`. Several psets reuse module names (`matrix.py` appears in psets 7, 9 and 19), and Python caches modules by name, so one run over all folders can test the wrong file. Lecture 5 explains why, and Lecture 22 removes the duplication.
- Give test files names that say what they test (`test_matrix.py`, not `test.py`).
- Libraries are added when a lecture first needs them, with `uv add`: matplotlib (14), mypy (20), pre-commit (22), pytest-cov and hypothesis (23), httpx and python-dotenv (25), pandas and ipykernel (27), scikit-learn (28).
- Every code example in these lectures was run on Python 3.12, NumPy 2.5, pandas 3.1 and scikit-learn 1.10. If your output differs slightly (a random number, the last digit of a float), check your versions before assuming you made a mistake.

## The four threads

Some problems continue across lectures, so your code grows with you:

- **The tokenizer thread** (Lectures 6, 15, 17, 19, 22, 25): you split text into tokens with regular expressions, then count them, build a vocabulary, generate text with a bigram model, stream tokens lazily, and turn token ids into training examples for next-token prediction. That last step is the start of how GPT-style models are trained.
- **The Matrix thread** (Lectures 7, 9, 19, 22): you build a pure-Python `Matrix` class, race it against NumPy, then give it real operators (`A @ B`, `A + B`, `A[i, j]`).
- **The ML thread** (Lectures 11-14, 16, 26, 28-30): k-nearest neighbours, softmax and cross-entropy, linear regression three ways, PCA, gradient checking, attention with einsum, scikit-learn pipelines, and finally your own ML library.
- **The package thread** (Lectures 22-25, 29-30): your reusable code moves into the `python_30` package in `src/`, gets tests, linting, CI and a command-line tool. The capstone repeats all of this for a new library, `tinyml`.

## The course

### Unit 1: Your workshop

| # | Lecture | You learn | Problem set |
|---|---|---|---|
| 1 | [Environments, uv and VS Code](01-environments-uv-vscode.md) | Creating the course repository, how `import` finds packages, what a virtual environment really is, `pyproject.toml` vs `uv.lock`, the debugger | Interpreter forensics, dependency forensics, a debugger bug hunt |
| 2 | [Git and GitHub like a team](02-git-and-github.md) | Snapshots, staging, commits, branches, merging, conflicts, rebase, remotes, undoing, pull requests, `.gitignore` | A full branch, conflict, rebase and undo lab; python-30 on GitHub through a real pull request |

### Unit 2: The core language, refreshed and deepened

| # | Lecture | You learn | Problem set |
|---|---|---|---|
| 3 | [Values, control flow and functions](03-values-control-flow-functions.md) | int and float behaviour, strings, truthiness, `match`, lists, tuples, dicts and sets, Pythonic loops, functions, type hints | Readable sizes, run-length encoding, password feedback, anagram groups |
| 4 | [Errors, modules and real programs](04-errors-modules-programs.md) | How exceptions travel, EAFP, separating logic from I/O, `import`, `__main__`, `sys.argv` | A unit-converter CLI, a dice-notation roller, an EAFP refactor |
| 5 | [Testing and files](05-testing-and-files.md) | pytest, parametrize, `raises`, `approx`, text files, encodings, `pathlib`, CSV, JSON | Gradebook: CSV in, JSON report out, fully tested |
| 6 | [Text and regular expressions](06-text-and-regex.md) | String methods vs regex, groups, named groups, `findall`, `sub`, compiled patterns, text vs bytes and UTF-8 | A GPT-style pre-tokenizer, a log analyzer, a redactor |
| 7 | [Classes and objects](07-classes-and-objects.md) | `__init__`, `self`, instance vs class attributes, `@property`, `@classmethod` | A Temperature class and a pure-Python Matrix class |

### Unit 3: How Python really works

| # | Lecture | You learn | Problem set |
|---|---|---|---|
| 8 | [Names, objects and mutability](08-names-objects-mutability.md) | Names vs objects, aliasing, mutability, copies, how arguments are passed, hashing, reading library source | Predict-then-verify, fix four aliasing bugs, write your own deep copy |

### Unit 4: Thinking in arrays

| # | Lecture | You learn | Problem set |
|---|---|---|---|
| 9 | [NumPy arrays](09-numpy-arrays.md) | Why NumPy is fast, dtype, shape, strides, creating and reshaping arrays, views vs copies | Shape forensics, an image as an array, Matrix vs NumPy race |
| 10 | [Indexing, masks and views](10-numpy-indexing.md) | Slicing, boolean masks, fancy indexing, `np.where`, NaN handling | Sensor data cleanup |
| 11 | [Broadcasting](11-numpy-broadcasting.md) | The broadcasting rules, `(n,)` vs `(n, 1)`, normalising features, pairwise distances | k-nearest neighbours from scratch, no loops |
| 12 | [Axes, reductions and vectorization](12-numpy-axes-vectorization.md) | `axis`, `keepdims`, `argmax`, sorting, ufuncs, timing, numerical stability | Stable softmax and cross-entropy, loop-to-vector conversions |
| 13 | [Linear algebra with NumPy](13-numpy-linear-algebra.md) | `@`, `solve` vs `inv`, `lstsq`, eigendecomposition, SVD, gradient descent, saving arrays | Linear regression three ways, PCA two ways |
| 14 | [Matplotlib: seeing your data](14-matplotlib.md) | Figure and Axes, the object API, scatter, histograms, `contourf`, subplots | An ML dashboard of your previous results |

### Unit 5: Writing Python like an expert

| # | Lecture | You learn | Problem set |
|---|---|---|---|
| 15 | [Comprehensions, unpacking and collections](15-comprehensions-collections.md) | Comprehensions, generator expressions, star-unpacking, `Counter`, `defaultdict`, `deque`, `heapq`, `bisect` | Idiom gym, a bigram text generator |
| 16 | [Functions in depth](16-functions-in-depth.md) | Parameter kinds, `*args`/`**kwargs`, scope, closures, `nonlocal`, `partial`, `lru_cache` | Numerical gradient checking, closures with state, memoized recursion |
| 17 | [Iterators and generators](17-iterators-generators.md) | The iteration protocol, `yield`, lazy pipelines, `itertools` | A minibatch generator, a streaming token counter, n-grams |
| 18 | [Decorators and context managers](18-decorators-context-managers.md) | Decorators as closures, `functools.wraps`, decorators with arguments, `with` and `contextlib` | `@timer`, `@retry`, `@count_calls`, a `Timer` context manager |
| 19 | [Protocols and dunder methods](19-protocols-dunder-methods.md) | How Python calls `__len__`, `__getitem__`, `__add__`, `__matmul__`, `__call__`; duck typing; ABCs | Matrix v2 with real operators, a next-token dataset |
| 20 | [Dataclasses, enums and type hints](20-dataclasses-enums-typing.md) | `@dataclass`, `field`, `frozen`, `Enum`, type hints, generics, `Protocol`, mypy | A validated training config, mypy-clean modules |
| 21 | [Exceptions, logging and debugging in depth](21-exceptions-logging-debugging.md) | Exception design, chaining, the logging system, warnings, debugger techniques, profiling | Debug, repair and profile a broken data pipeline |

### Unit 6: Working like a professional team

| # | Lecture | You learn | Problem set |
|---|---|---|---|
| 22 | [From scripts to a package](22-packaging-ruff-precommit.md) | The `src/` layout, imports in packages, entry points, Ruff, pre-commit | Move your reusable code into `python_30` |
| 23 | [Testing like a team](23-testing-like-a-team.md) | Fixtures, `conftest.py`, `tmp_path`, `monkeypatch`, coverage, property-based tests | A test suite for `python_30` with 85%+ coverage |
| 24 | [CI and the pull-request workflow](24-ci-and-pull-requests.md) | GitHub Actions, branch protection, PR templates, code review, versions and releases | CI for python-30, a failing PR fixed, release v0.1.0 |
| 25 | [Command-line tools, config and HTTP](25-cli-config-http.md) | `argparse` subcommands, exit codes, environment variables, secrets, `httpx`, testing without the network, threads for I/O | A `python-30` CLI that analyses text and queries the GitHub API concurrently |

### Unit 7: The data stack

| # | Lecture | You learn | Problem set |
|---|---|---|---|
| 26 | [Randomness, simulation and einsum](26-randomness-simulation-einsum.md) | Seeds and generators, Monte Carlo, the central limit theorem, bootstrap, `np.einsum` | CLT simulations, a bootstrap interval, attention with einsum |
| 27 | [pandas and notebooks](27-pandas-and-notebooks.md) | Series and DataFrames, selection, missing data, `groupby`, copy-on-write, Jupyter habits | Explore the penguins dataset; a tested loader |
| 28 | [scikit-learn: the API every ML library copies](28-scikit-learn.md) | Estimators, `fit`/`transform`/`predict`, pipelines, leakage, cross-validation, metrics | Your own sklearn-compatible scaler; a full penguins pipeline |

### Unit 8: Capstone

| # | Lecture | You learn | Problem set |
|---|---|---|---|
| 29 | [Capstone part 1: tinyml foundations](29-capstone-tinyml-part-1.md) | Designing a library, issues and PRs, testing against a reference | Base class, scaler, metrics, linear regression, CI |
| 30 | [Capstone part 2: logistic regression and release](30-capstone-tinyml-part-2.md) | Logistic regression with L2, minibatch training, documentation, releases | Logistic regression, a demo notebook, release v0.1.0 |

## Folder layout

```text
python-30/
├── lecture/            # these lectures
├── psets/              # your problem-set solutions, one folder per lecture
│   ├── pset03/
│   └── ...
├── src/python_30/      # your reusable package (grows from Lecture 22)
├── tests/              # package tests (from Lecture 23)
├── pyproject.toml
└── uv.lock
```
