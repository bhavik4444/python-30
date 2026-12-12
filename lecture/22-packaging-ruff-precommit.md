# Lecture 22: From scripts to a package

> Unit 6 · about 2 hours (split the problem set over two sittings if you like) · Builds on: Lectures 1, 4, 8 and all your problem sets · Used in: Lectures 23-25 and the capstone

## Why this matters

By now you've copied `matrix.py` into three folders and pasted kNN code into your dashboard. Copies drift apart: fix a bug in one and the others keep it. Real projects solve this by putting reusable code into a **package** that everything else imports, and by letting tools enforce a consistent style automatically, so code reviews can focus on logic. This lecture turns your best problem-set code into the `python_30` package that `uv init --package` already set up for you, then adds Ruff and pre-commit, the same tooling used by most modern Python projects.

## Today

| Part | Time |
|---|---|
| 1-3: Packages, the `src/` layout, editable installs | 15 min |
| 4-5: Imports inside a package, public API, entry points | 10 min |
| 6: Ruff: linting and formatting | 10 min |
| 7: pre-commit | 5 min |
| Problem set: Parts 1-2 (the package), then Parts 3-4 (Ruff, pre-commit) | 80 min |

## 1. Modules, packages and what `__init__.py` does

- A **module** is one `.py` file.
- A **package** is a folder of modules with an `__init__.py` file. Packages can contain sub-packages.
- `import python_30.text` first imports the package (running `python_30/__init__.py` once), then the module `text.py` inside it.

Your project already has this structure:

```text
python-30/
├── pyproject.toml
├── src/
│   └── python_30/
│       └── __init__.py     # contains main(), printed "Hello from python-30!"
└── ...
```

Note the two names: the **distribution** (project) name is `python-30`, the name in `pyproject.toml` and on PyPI. The **import** name is `python_30`, because hyphens aren't allowed in Python identifiers.

## 2. Why the `src/` layout

You could put `python_30/` directly at the repo root (a "flat" layout). The `src/` folder exists to prevent a subtle problem: when you run Python from the repo root, the current folder is on `sys.path` (Lecture 1), so `import python_30` would find the folder sitting there **even if the package isn't installed correctly**. Your tests would pass on your machine while the installed package is broken for everyone else.

With `src/`, the only way to import `python_30` is through the **installed** package, so your tests exercise exactly what users get.

## 3. Editable installs: how `import python_30` finds `src/`

Because `pyproject.toml` has a `[build-system]` section, `uv sync` installs your own project into `.venv`, in **editable** mode. Look at what it installed:

```bash
$ cat .venv/lib/python3.12/site-packages/python_30.pth
/home/you/python-30/src
```

A `.pth` file in `site-packages` adds the paths it lists to `sys.path` when Python starts. So `src/` is on the import path, and any edit to a file in `src/python_30/` is visible the next time you import it, with no reinstall. (A non-editable install would copy the files into `site-packages` instead.)

## 4. Imports inside a package

Inside your package, prefer **absolute** imports:

```py
# src/python_30/data.py
from python_30.text import encode      # absolute: works from anywhere
from .text import encode               # relative: "from the same package"
```

Both work; absolute imports are easier to read and to search for. Relative imports only work inside packages, never in a script you run directly.

**Never** fix an import error with `sys.path.append(...)`. If an import fails, the package structure or the installation is wrong.

### Circular imports

If `a.py` imports `b` at the top and `b.py` imports `a` at the top, one of them runs while the other is only half-initialised (Lecture 4: importing executes the file), and you get errors like `ImportError: cannot import name 'x' from partially initialized module`. The fix is structural: move the shared code into a third module that both import. That's usually a sign the design was tangled anyway.

### A public API in `__init__.py`

`__init__.py` decides what `import python_30` gives users. A common pattern re-exports the most important names, so users can write `from python_30 import Matrix` instead of knowing the internal file layout:

```py
# src/python_30/__init__.py
from importlib.metadata import version

from python_30.linalg import Matrix

__all__ = ["Matrix", "__version__"]
__version__ = version("python-30")
```

- `__all__` lists the public names; it controls `from python_30 import *` and tells tools what's public.
- Names and modules starting with `_` are internal by convention.
- `importlib.metadata.version(...)` reads the version from the installed package's metadata, so `pyproject.toml` stays the single source of truth.

```pycon
>>> import importlib.metadata
>>> importlib.metadata.version("numpy").split(".")[0]
'2'
```

## 5. Ways to run package code

| Command | Runs |
|---|---|
| `uv run python-30` | the console script from `[project.scripts]`: `python_30:main` means "import `python_30`, call `main()`" |
| `uv run python -m python_30` | `src/python_30/__main__.py` if it exists |
| `uv run python -m python_30.text` | the module `text.py` as a script (its `__main__` guard runs) |

Prefer `python -m package.module` over `python src/python_30/text.py`: running a file by path puts its folder on `sys.path` and breaks absolute imports.

## 6. Ruff: one tool for linting and formatting

A **linter** finds likely bugs and bad practices without running code. A **formatter** rewrites code into one consistent style. Ruff does both, very fast. You already have it as a dev dependency.

Configure it in `pyproject.toml`:

```toml
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "W", "F", "I", "B", "UP", "SIM", "N", "RUF"]
ignore = ["N803", "N806"]   # ML code names matrices X, W, D on purpose
```

| Code | Rule family | Example catch |
|---|---|---|
| `F` | Pyflakes | unused imports, undefined names |
| `E`, `W` | pycodestyle | style errors and warnings |
| `I` | isort | import order: standard library, third-party, then your own |
| `B` | flake8-bugbear | **mutable default arguments** (B006), `except:` without a type |
| `UP` | pyupgrade | old syntax that has a modern form, such as `Optional[int]` (now written `int \| None`) |
| `SIM` | flake8-simplify | code that can be simpler |
| `N` | pep8-naming | `camelCase` function names (N803 and N806 are ignored above: they flag `X_train` and `D`, the uppercase matrix names that NumPy and scikit-learn code uses deliberately) |
| `RUF` | Ruff's own rules | a mix of useful checks |

```bash
$ uv run ruff check .            # report problems
$ uv run ruff check . --fix      # fix the ones that can be fixed safely
$ uv run ruff format .           # reformat every file
$ uv run ruff format --check .   # only report (used in CI, Lecture 24)
```

When a rule is wrong for one line, silence it with the specific code: `# noqa: N803`. When it's wrong for a whole folder, configure it under `[tool.ruff.lint.per-file-ignores]`. Never silence a rule you haven't understood. Look it up with `uv run ruff rule B006`.

**Why teams automate style:** without a formatter, code reviews fill up with comments about spacing and quotes. With one, style is never discussed again, and every file in the project looks like it was written by one person.

## 7. pre-commit: checks before every commit

`pre-commit` runs checks automatically each time you `git commit`, on the files you're committing. If a check fails or a fixer changes a file, the commit stops, so badly formatted code never enters the history.

```bash
$ uv add --dev pre-commit
```

Create `.pre-commit-config.yaml` at the repo root:

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.17.6          # match `uv run ruff --version`
    hooks:
      - id: ruff-check
        args: [--fix]
      - id: ruff-format
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-added-large-files
      - id: check-yaml
```

```bash
$ uv run pre-commit install           # adds a Git hook to .git/hooks/pre-commit
$ uv run pre-commit run --all-files   # run every check on every file once
$ uv run pre-commit autoupdate        # move each `rev` to the latest version
```

From now on, a commit that fails a check is blocked. If a hook **fixed** files (formatting, trailing spaces), just `git add` them again and commit. `git commit --no-verify` skips the hooks; it exists for emergencies, not for convenience.

## Cheat sheet

| Task | Command |
|---|---|
| Where is my package imported from? | `uv run python -c "import python_30; print(python_30.__file__)"` |
| Run the console script | `uv run python-30` |
| Run a module | `uv run python -m python_30.text` |
| Lint and fix | `uv run ruff check . --fix` |
| Format | `uv run ruff format .` |
| Explain a rule | `uv run ruff rule B006` |
| Install the Git hook | `uv run pre-commit install` |
| Run all hooks once | `uv run pre-commit run --all-files` |

## Common mistakes

- `sys.path.append(...)` to make imports work.
- Running package modules by file path instead of with `-m`.
- Two modules importing each other at the top.
- Blanket `# noqa` without a rule code.
- Committing with `--no-verify` to skip a failing check.

## Read real code

Open NumPy's `__init__.py` in your environment (`uv run python -c "import numpy; print(numpy.__file__)"`). Notice how it imports from its sub-packages to build the flat `np.` namespace, how it defines `__all__`, and the module-level `__getattr__` function near the end. What does that function do when you access an attribute that no longer exists, such as an alias removed in NumPy 2? (Module-level `__getattr__` is the module version of the dunder protocols from Lecture 19.)

## Check yourself

1. Why can a flat layout let broken packaging go unnoticed?
2. What does the line `python-30 = "python_30:main"` in `[project.scripts]` create?
3. A formatter changed files during `git commit` and the commit was stopped. What do you do?

<details>
<summary>Answers</summary>

1. The repo root is on `sys.path` when you run Python there, so `import python_30` finds the source folder directly, whether or not the installed package is correct.
2. A terminal command named `python-30` that imports the `python_30` package and calls its `main` function.
3. Review the changes, `git add` the fixed files, and commit again.

</details>

## Problem set 22: build the `python_30` package

Work in `src/python_30/`. Move code, don't copy it: after this problem set, every reusable function exists in exactly one place.

### Part 1: modules

Create these modules from your earlier problem sets (adjust names and fix anything you'd now write better):

| Module | Contents (from pset) |
|---|---|
| `text.py` | `pretokenize` (6), `tokenize`, `build_vocab`, `encode`, `decode`, `bigram_counts`, `generate` (15) |
| `linalg.py` | `Matrix` with operators (19), `to_numpy`, `from_numpy` (9) |
| `data.py` | `make_blobs`, `fit_standardizer`, `standardize` (11), `minibatches`, `epochs` (17), `TokenDataset` (19) |
| `ml.py` | `pairwise_sq_distances`, `knn_predict`, `accuracy` (11), `softmax`, `log_softmax`, `cross_entropy` (12), `numerical_gradient`, `grad_check` (16) |
| `utils.py` | `timer`, `retry`, `count_calls`, `timed`, `Timer`, `working_directory` (18) |
| `config.py` | `Optimizer`, `TrainConfig` (20) |

- Use absolute imports between modules (`from python_30.text import encode`).
- Keep every function's type hints and docstring. Give each module a one-line module docstring at the top.
- `__init__.py` exposes `__version__` (read with `importlib.metadata`) and re-exports `Matrix`, `TokenDataset` and `TrainConfig`, with an `__all__`. Keep a `main()` function there that prints `python-30 <version>` followed by the list of modules, so `uv run python-30` shows it. (Lecture 25 replaces this with a real command-line tool.)
- Add `src/python_30/__main__.py` so `uv run python -m python_30` does the same as `uv run python-30`.

### Part 2: remove the copies

- Update the pset code and tests that use the moved code (psets 6, 9, 11, 12, 15, 16, 17, 18, 19, 20) to import from `python_30` instead of the local copies, and delete the moved files and copies (`psets/pset19/matrix.py`, `psets/pset09/matrix.py`, the copied functions in `psets/pset14/`, and so on). Pset 7's original `matrix.py` can stay: it's a finished exercise, and the package now holds the improved version.
- Make `psets/pset14/dashboard.py` import everything from `python_30`.
- Run the tests of every pset you changed, one folder at a time (Lecture 5), and keep going until they all pass. This loop stops at the first folder that fails:

  ```bash
  $ for n in 06 09 11 12 14 15 16 17 18 19 20; do uv run pytest -q psets/pset$n || break; done
  ```
- Check from a **different folder** (for example `cd /tmp`) that `uv run --project "<path to python-30>" python -c "from python_30 import Matrix; print(Matrix.identity(2))"` works. This proves the import comes from the installed package, not from your current directory.

### Part 3: Ruff

1. Add the `[tool.ruff]` configuration from the lecture to `pyproject.toml`.
2. Run `uv run ruff check .`. Read the report before fixing anything: in `NOTES.md`, list the three rule codes that appeared most often and what each one means (use `ruff rule <code>`). Did it find a real bug anywhere?
3. Fix everything with `--fix` where safe and by hand where not, then run `uv run ruff format .`.

### Part 4: pre-commit

1. Add pre-commit with the configuration from the lecture, run `autoupdate`, then `install`.
2. Run `uv run pre-commit run --all-files` until it's clean.
3. Make a deliberately badly formatted change (extra spaces, an unused import) and try to commit it. Watch the hook stop the commit and fix the file, then commit properly. Write down in `NOTES.md` what the hook did.

### Read real code

Do the NumPy `__init__.py` reading and answer the question in `NOTES.md`.

### Submit

Commit in logical steps, which is good practice for a refactor this size: for example "Create python_30 modules from psets", "Import package code in psets", "Configure Ruff and fix lint", "Add pre-commit".

Done when:

- [ ] Every reusable function exists in exactly one place, under `src/python_30/`
- [ ] The tests of every pset you changed pass (the loop in Part 2)
- [ ] `uv run ruff check .` and `uv run ruff format --check .` report nothing
- [ ] `uv run python-30` and `uv run python -m python_30` both work
- [ ] The pre-commit hook blocks badly formatted commits
