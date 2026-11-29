# python-30

A session-by-session path from "I can program" to fluent, professional Python for machine learning.

It assumes you already program. The sessions cover idiomatic Python, what happens under the hood, and the tools real teams use, and each one ends with code committed to this repo.

The goal is Python so familiar that reading ML code feels like reading the math behind it.

## Who this is for

### Good fit if you

- Already know at least one language (C, Java, C++, JavaScript…) and are comfortable with variables, loops, functions, recursion and basic data structures
- Have written some Python (CS50P or a few scripts, say) but don't feel fluent
- Are starting machine learning (Andrew Ng's ML Specialization, fast.ai, a university ML course) and keep getting slowed down by NumPy shapes, idioms or tooling
- Want to know how Python is used in industry: environments, Git workflow, testing, linting and CI, along with the syntax

### Not a good fit if you

- Are new to programming. Start with [CS50x](https://cs50.harvard.edu/x/) or [CS50P](https://cs50.harvard.edu/python/) and come back afterwards.
- Want a video course to watch. Every session here is something you write.
- Are looking for deep learning or PyTorch. This is the groundwork that comes before them.

## How it works

- There are about 30 sessions of 50-90 minutes each, done in order. There are no dates, so go at your own pace.
- Every session ends with a commit to this repo. A session without a commit isn't finished.
- You write the code. Turn off Copilot or other AI autocomplete, and use AI only to review code you've already written or to get a hint.
- If you can write a session's exit task from memory in 15 minutes, commit it and move on.
- From the NumPy sessions onwards, each session ends with a 10-minute drill: take a snippet from an ML lab or a library and explain every line, including every array shape.

## Sessions

NumPy comes early because ML courses need it right away. The advanced Python and team tooling build on it afterwards.

| # | Session | Exit output |
|---|---|---|
| **Setup & Git** | | |
| 1 | Environment setup: uv, `pyproject.toml`, lockfiles, VS Code, debugger | This repo on GitHub, reproducible with `uv sync` |
| 2 | Git like a team: commits, branches, PRs, merge conflicts | A PR merged and a conflict resolved |
| **Fast revision** | | |
| 3 | Functions, conditionals, loops (CS50P psets 0-2) | 6+ solutions from memory |
| 4 | Exceptions, libraries, `sys.argv`, `__main__` (psets 3-4) | 4+ solutions |
| 5 | pytest, file I/O, `csv`, `pathlib` (psets 5-6) | Solutions with tests |
| 6 | Regex, classes, properties (psets 7-8) | Solutions and one tested class |
| **Bridge to NumPy** | | |
| 7 | Everything is an object, attributes vs methods, how `import` works | Demo scripts and a 2-module mini package |
| **NumPy core** | | |
| 8 | The ndarray: dtype, shape, reshape, views vs copies | numpy-100 #1-20 |
| 9 | Indexing: slicing, boolean masks, fancy indexing | numpy-100 #21-40 |
| 10 | Broadcasting | One-line pairwise distance matrix |
| 11 | Axes, reductions, vectorization | 3 loops vectorized, with speedups measured |
| **Pythonic Python** | | |
| 12 | Data model: mutability, `is` vs `==`, copies, hashability | `gotchas.py` with asserts |
| 13 | Comprehensions, unpacking, `collections`, `heapq`, `bisect` | 5 C solutions rewritten idiomatically |
| 14 | Functions in depth: `*args`, closures, scope, `functools` | Closure counter, cached Fibonacci timed |
| 15 | Iterators, generators, `itertools` | A `minibatches(X, y, size)` generator |
| 16 | Decorators and context managers | `@timer`, `@retry`, `timed()`, all tested |
| 17 | OOP the Python way: dunder methods, `__call__`, ABCs | A tested `Vector` class |
| 18 | `dataclasses`, `Enum`, type hints, `Protocol` | Typed config, clean under mypy/Pylance |
| 19 | Errors, logging, debugging | A script moved from `print` to `logging` |
| **Linear algebra** | | |
| 20 | `np.linalg`: `solve` vs `inv`, `lstsq`, `eig`, `svd` | PCA from scratch, compared with scikit-learn |
| **Working like a team** | | |
| 21 | Packaging: `src/` layout, imports, entry points | Repo installable as a package with a CLI |
| 22 | Code quality: Ruff and pre-commit | Clean repo, checked on every commit |
| 23 | Testing like a team: fixtures, coverage, testing numerical code | 80%+ coverage |
| 24 | CI: GitHub Actions, branch protection, code review | Green CI badge |
| 25 | Files, JSON, APIs, config, secrets | API-to-JSON script using `.env` |
| 26 | CLIs, and scripts vs notebooks | A CLI with 2 subcommands |
| **Data stack** | | |
| 27 | NumPy random, stats, `einsum` | A simulation that matches theory |
| 28 | Pandas for cleaning data | Tested CSV → `X, y` function |
| 29 | Matplotlib (object API) | 2×2 figure including a decision boundary |
| **Capstone: `tinyml`** | | |
| 30 | Linear regression, scaler and metrics in pure NumPy, built through Issues, PRs and CI | Tests matching scikit-learn to within 1e-4 |
| 31 | Logistic regression with L2, minibatch training, demo notebook, `v0.1.0` release | A public, documented ML package |

## Getting started

You need [uv](https://docs.astral.sh/uv/), Git, and VS Code or any other editor.

```bash
git clone https://github.com/bhavik4444/python-30.git
cd python-30
uv sync            # creates .venv with the exact locked versions
uv run pytest      # run the tests
```

To follow the course yourself, fork this repo or start your own from session 1.

## Resources

All free, apart from the optional book.

- [CS50P](https://cs50.harvard.edu/python/) for the revision problem sets
- [Python tutorial](https://docs.python.org/3/tutorial/), the official reference
- [uv docs](https://docs.astral.sh/uv/) · [Ruff docs](https://docs.astral.sh/ruff/) · [pytest docs](https://docs.pytest.org/)
- [Pro Git book](https://git-scm.com/book/en/v2), chapters 1-3
- [NumPy beginners guide](https://numpy.org/doc/stable/user/absolute_beginners.html) · [Broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html) · [100 NumPy exercises](https://github.com/rougier/numpy-100)
- [Kaggle Learn: Pandas](https://www.kaggle.com/learn/pandas) · [Matplotlib quick start](https://matplotlib.org/stable/users/explain/quick_start.html)
- *Fluent Python* by Luciano Ramalho (optional book)

## Progress

- [ ] Setup & Git (1-2)
- [ ] Fast revision (3-6)
- [ ] Bridge to NumPy (7)
- [ ] NumPy core (8-11)
- [ ] Pythonic Python (12-19)
- [ ] Linear algebra (20)
- [ ] Working like a team (21-26)
- [ ] Data stack (27-29)
- [ ] Capstone `tinyml` (30-31)
