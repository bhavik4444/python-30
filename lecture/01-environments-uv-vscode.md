# Lecture 1: Environments, uv and VS Code

> Unit 1 · about 1.5 hours · Builds on: nothing · Used in: every later lecture

## Why this matters

Every Python project depends on other people's code: NumPy, pytest, pandas, PyTorch. Those packages have versions, and different projects need different versions. If you don't control which versions a project uses, your code works today and breaks next month, or works on your computer and fails on a teammate's. This lecture shows what is actually happening when Python imports a package, and how `uv` keeps every project isolated and reproducible.

## Today

| Part                                                   | Time   |
| ------------------------------------------------------ | ------ |
| Setup: install the tools, create the course repository | 10 min |
| 1-4: How imports and environments work                 | 15 min |
| 5-7: uv, `pyproject.toml`, the lockfile                | 15 min |
| 8: VS Code and the debugger                            | 10 min |
| Problem set                                            | 40 min |

## Setup: the course repository

Every problem set in this course lives in one Git repository called `python-30`. Create it now.

You need three tools: [uv](https://docs.astral.sh/uv/), [Git](https://git-scm.com/) and [VS Code](https://code.visualstudio.com/). The commands in this course are for a Linux or macOS terminal. On Windows, the easiest route is WSL (Windows Subsystem for Linux); otherwise, translate paths as you go (`.venv\Scripts\python.exe` instead of `.venv/bin/python`).

Git needs to know who you are, and which name to give the first branch. Lecture 2 explains Git properly; for now, run this once per computer:

```bash
$ git config --global user.name "Your Name"
$ git config --global user.email "you@example.com"
$ git config --global init.defaultBranch main     # the name GitHub uses
$ git config --global pull.rebase false           # `git pull` merges (Lecture 2 explains)
```

Then create the project:

```bash
$ curl -LsSf https://astral.sh/uv/install.sh | sh    # install uv (other methods: see the uv docs)
$ uv init --package python-30 --python 3.12           # create the project, with a package in src/
$ cd python-30
$ uv add numpy                                        # a dependency your code needs
$ uv add --dev pytest ruff                            # tools only developers need
$ uv run python-30                                    # run the project's command
Hello from python-30!
$ git add -A && git commit -m "Create python-30 project"
```

If the shell says `uv: command not found` right after installing, open a new terminal: the installer adds uv's folder to your `PATH`, and only new shells see the change.

`uv init` creates `pyproject.toml`, a `src/python_30/` package, a `.python-version` file, a `README.md`, a `.gitignore`, and a Git repository. (If the new folder is inside another Git repository, uv skips creating one. Run `git rev-parse --show-toplevel`: it should print the `python-30` folder itself.)

The rest of this lecture explains what you just created.

## 1. What happens when you write `import numpy`

Python doesn't "know" where NumPy is. When it runs `import numpy`, it searches a **list of folders**, in order, and uses the first `numpy` it finds. That list is `sys.path`.

```py
import sys

print(sys.executable)   # which Python interpreter is running
for folder in sys.path:
    print(folder)
```

Typical output inside your project (your home folder and versions will differ):

```text
/home/you/python-30/.venv/bin/python
/home/you/python-30
/home/you/.local/share/uv/python/cpython-3.12.../lib/python3.12
...
/home/you/python-30/.venv/lib/python3.12/site-packages
```

After the interpreter's own path come the `sys.path` entries. The first is the folder of the script you ran (or the current folder in the REPL), so your own files can import each other. Then come Python's standard library folders. The last one, `site-packages`, is where installed packages live.

**The intuition:** an import is a search through a list of folders. Almost every "ModuleNotFoundError" means one of two things: the package is installed for a *different* Python than the one you're running, or the folder containing it isn't on `sys.path`. The first thing to check is always `sys.executable`.

## 2. The problem with one shared `site-packages`

If every project installs into the same `site-packages`, they overwrite each other. Project A needs `numpy 1.26`, project B needs `numpy 2.5`. Installing one breaks the other. This is called dependency hell, and it's why we never install packages into the system Python.

On most Linux distributions, the system Python (`/usr/bin/python3`) also runs parts of the operating system, so the distribution blocks `pip install` there with an "externally-managed-environment" error. That error is protecting you. (macOS's built-in `python3` similarly belongs to Apple's developer tools.)

## 3. A virtual environment is just a folder

A virtual environment (venv) gives one project its own private `site-packages`. Look inside yours:

```bash
$ ls .venv
bin  lib  lib64  pyvenv.cfg  CACHEDIR.TAG
$ cat .venv/pyvenv.cfg
$ ls -l .venv/bin/python
```

You'll find:

- `bin/python`: a link to a real Python interpreter that uv installed
- `lib/python3.12/site-packages/`: this project's packages (open it and you'll see `numpy/`, `pytest/`, `ruff/`)
- `pyvenv.cfg`: a small text file. When Python starts, it reads this file and realises it's inside a venv, so it puts the venv's `site-packages` on `sys.path` instead of the global one.

That's all a venv is. No copying of Python, no magic. Python checks for `pyvenv.cfg` next to the executable and adjusts its search path.

```py
import sys

print(sys.prefix)        # the venv folder when inside a venv
print(sys.base_prefix)   # the real Python installation
print(sys.prefix != sys.base_prefix)   # True means "I'm in a venv"
```

**What "activating" does:** `source .venv/bin/activate` only puts `.venv/bin` at the front of your shell's `PATH`, so typing `python` finds the venv's Python first. `deactivate` undoes it. With uv you rarely need to activate, as you'll see.

## 4. Three places Python can come from

| Python | Where | Use it for |
|---|---|---|
| System Python | `/usr/bin/python3` | Nothing. It belongs to the operating system. |
| uv-managed Python | `~/.local/share/uv/python/` | The base interpreter for your projects |
| Project venv | `.venv/bin/python` | Running this project's code |

## 5. uv: one tool for the whole job

uv replaces several older tools: `pyenv` (installing Python versions), `venv` (creating environments), `pip` (installing packages), `pip-tools` (lockfiles) and `pipx` (installing command-line tools). It's written in Rust and is much faster than pip, mainly because it keeps one **global cache** of downloaded packages and hard-links them into each project's `.venv`. Ten projects using NumPy store it on disk once.

### Python versions

```bash
$ uv python list            # versions installed and available
$ uv python install 3.12    # install a version
$ uv python pin 3.12        # write .python-version in this folder
```

Two settings look similar but mean different things:

- `.python-version` says which Python **this folder uses** right now.
- `requires-python = ">=3.12"` in `pyproject.toml` says which Pythons your project **supports**.

### Project commands

| Command | What it does |
|---|---|
| `uv init --package name` | Create a project with a `src/` package (what this course uses) |
| `uv add numpy` | Install a runtime dependency and record it |
| `uv add --dev pytest` | Install a tool only developers need |
| `uv remove numpy` | Uninstall and un-record |
| `uv sync` | Make `.venv` exactly match the lockfile |
| `uv lock` | Re-resolve versions and update `uv.lock` |
| `uv run <cmd>` | Run a command inside the project environment |
| `uv tree` | Show which package depends on which |
| `uvx ruff check .` | Run a tool once without adding it to the project |

## 6. `pyproject.toml`: the project's ID card

After the setup steps, your `pyproject.toml` looks like this (your version numbers will differ, and uv may have added `description`, `readme` and `authors` lines):

```toml
[project]
name = "python-30"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "numpy>=2.5.5",
]

[project.scripts]
python-30 = "python_30:main"

[build-system]
requires = ["uv_build>=0.12.21,<0.13.0"]
build-backend = "uv_build"

[dependency-groups]
dev = [
    "pytest>=9.2.0",
    "ruff>=0.17.6",
]
```

Read it section by section:

- `[project]` is the standard metadata every Python tool understands. `dependencies` are what your code needs to run.
- `[project.scripts]` creates a terminal command. `python-30 = "python_30:main"` means: "make a command called `python-30` that imports the package `python_30` and calls its `main()` function." Try `uv run python-30`. That function lives in `src/python_30/__init__.py`.
- `[build-system]` tells tools how to turn your folder into an installable package. uv installs your own package into `.venv` in *editable* mode, which means imports of `python_30` read straight from `src/`, so edits show up immediately. Lecture 22 builds on this.
- `[dependency-groups]` holds tools only developers need. Someone using your package needs NumPy, not your test runner.

**Version specifiers:** versions look like `MAJOR.MINOR.PATCH`. A major bump may break your code, a minor bump adds features, a patch fixes bugs.

| Specifier | Meaning |
|---|---|
| `>=2.5.5` | 2.5.5 or anything newer |
| `~=2.5` | at least 2.5, below 3.0 |
| `==2.5.5` | exactly this (avoid in `pyproject.toml`; the lockfile pins exact versions) |

## 7. The lockfile: "what you want" vs "what you got"

`pyproject.toml` lists ranges: what you **want**. `uv.lock` records the exact version and file hash of every package, including your dependencies' dependencies: what you actually **got**.

Think of `pyproject.toml` as a recipe and `uv.lock` as the receipt. Anyone who clones your repo and runs `uv sync` gets exactly the versions you have. This is how teams stop "it works on my machine".

- Commit: `pyproject.toml`, `uv.lock`, `.python-version`.
- Never commit: `.venv/`. It can be rebuilt from the three files above in seconds, and it contains paths specific to your machine.

```bash
$ uv sync --locked              # fail if uv.lock is out of date (CI uses this)
$ uv lock --upgrade-package numpy   # deliberately upgrade one package
```

### Running code: `uv run`

`uv run python main.py` checks that `.venv` matches the lockfile, fixes it if not, then runs the command inside the environment. You never forget to activate, and the environment can't drift.

One more form you'll use constantly: `python -m <module>`. It runs a module found through `sys.path` instead of a file path. `uv run python -m pytest` and `uv run pytest` do the same thing.

## 8. VS Code and the debugger

**Pick the interpreter.** `Ctrl+Shift+P`, then *Python: Select Interpreter*, then `./.venv/bin/python`. The bottom-right status bar shows the active one. When VS Code underlines imports in red, this setting is wrong nine times out of ten.

**Extensions:** Python (it installs the Python Debugger with it), Pylance (autocomplete and type checking) and Ruff (linting and formatting).

**Project settings.** Create `.vscode/settings.json`:

```json
{
  "[python]": {
    "editor.defaultFormatter": "charliermarsh.ruff",
    "editor.formatOnSave": true
  },
  "python.analysis.typeCheckingMode": "basic"
}
```

**The debugger** is the most underused tool among students. Instead of adding `print` lines, you pause the program and look at everything.

| Action                               | How                                                                |
| ------------------------------------ | ------------------------------------------------------------------ |
| Set a breakpoint                     | Click left of a line number (red dot)                              |
| Start debugging                      | `F5`, choose *Python File*                                         |
| Step over (run this line)            | `F10`                                                              |
| Step into (enter the function call)  | `F11`                                                              |
| Step out (finish this function)      | `Shift+F11`                                                        |
| Continue to the next breakpoint      | `F5`                                                               |
| Inspect values                       | Variables panel, or hover over a name                              |
| Evaluate any expression while paused | Debug Console: type `len(chunk)` or `values[i:]`                   |
| Stop only when something is true     | Right-click a breakpoint, *Edit Breakpoint*, enter `i == 500`      |
| Pause from code                      | Write `breakpoint()` on a line; works even in a plain terminal run |

## Cheat sheet

| Task | Command |
|---|---|
| Which Python is running? | `uv run python -c "import sys; print(sys.executable)"` |
| Add a package | `uv add pandas` |
| Add a dev tool | `uv add --dev mypy` |
| Rebuild the environment | `rm -rf .venv && uv sync` |
| Run a script | `uv run python file.py` |
| Run tests | `uv run pytest` |
| See the dependency tree | `uv tree` |
| Run a tool once | `uvx <tool>` |

## Common mistakes

- Running `python3 file.py` (system Python) and getting `ModuleNotFoundError: numpy`. Use `uv run python file.py`.
- Committing `.venv/`. Check that `.gitignore` contains `.venv/`.
- Editing `uv.lock` by hand. Change `pyproject.toml` through `uv add` and `uv remove`, and let uv rewrite the lockfile.
- Debugging with twenty `print` calls instead of one breakpoint.

## Check yourself

1. You run `uv run python -c "import numpy"` and it works, but `python3 -c "import numpy"` fails. Why?
2. What would break if you committed `pyproject.toml` but not `uv.lock`?
3. What does `source .venv/bin/activate` actually change?

<details>
<summary>Answers</summary>

1. They are different interpreters with different `sys.path` lists. `uv run` uses `.venv/bin/python`, whose `site-packages` contains NumPy. `python3` is the system Python, whose search path has no NumPy.
2. Others would resolve the version ranges themselves and might get newer versions than you tested with, so the project is no longer reproducible.
3. Only your shell's `PATH`: it puts `.venv/bin` first, so `python` and other commands resolve to the venv's copies.

</details>

## Problem set 1

Work in `psets/pset01/`. Create it with `mkdir -p psets/pset01`.

### Problem 1: whereami.py

Write `psets/pset01/whereami.py`. When run, it prints:

1. the full path of the running interpreter
2. the Python version (just `3.12.13`, not the long string)
3. `inside a venv: True` or `inside a venv: False`
4. the first five entries of `sys.path`, one per line
5. where NumPy was imported from (its `__file__`), or `numpy: not installed for this interpreter` if the import fails

Run it twice, once with the project's Python and once with a Python outside the project:

```bash
$ uv run python psets/pset01/whereami.py
$ python3 psets/pset01/whereami.py
```

(On Windows without WSL, use `py psets/pset01/whereami.py` for the second run.) In `psets/pset01/NOTES.md`, explain in three or four sentences why the two outputs differ.

**Hints**

- `sys.version_info` has `.major`, `.minor` and `.micro`. `platform.python_version()` also works.
- Catch the specific error a failed import raises, `ModuleNotFoundError`, with `try`/`except`. Lecture 4 covers exceptions properly; this is all you need today.

### Problem 2: dependency forensics

Answer these in `NOTES.md` by running commands, not by guessing:

1. Run `uv tree`. Which packages does pytest bring in that you never asked for?
2. Which exact NumPy version is in `uv.lock`? Find it with `grep -A2 'name = "numpy"' uv.lock`.
3. In a throwaway folder outside your repo (`cd /tmp && uv init scratch && cd scratch`), run `uv add pandas` and then `uv tree`. List pandas' direct dependencies.
4. Still in `scratch`, find out whether the pandas files in `.venv` are copies or links to uv's global cache. Pick any file under `.venv/lib/python3.*/site-packages/pandas/` and print its **link count** with `stat -c %h <file>` (on macOS: `stat -f %l <file>`). A count above 1 means the same data on disk appears under more than one name. Where is the other name? (`uv cache dir` tells you where the cache lives.) Explain in two sentences what this means for disk space when ten projects use pandas. (On macOS, uv uses copy-on-write clones instead of hard links, so the count is 1 even though the data isn't duplicated. On Linux, a count of 1 means your cache and project are on different drives, so uv had to copy. Say which case you're in.)
5. Delete `/tmp/scratch` when you're done.

### Problem 3: debugger hunt

Save this exactly as `psets/pset01/moving.py`:

```python
def moving_average(values, window):
    """Return the average of every consecutive group of `window` values."""
    averages = []
    for i in range(len(values) - window):
        chunk = values[i : i + window]
        averages.append(sum(chunk) / window)
    return averages


if __name__ == "__main__":
    print(moving_average([1, 2, 3, 4], 2))   # expected [1.5, 2.5, 3.5]
    print(moving_average([5, 5, 5], 3))      # expected [5.0]
```

The output is wrong. **Do not add any `print` calls.** Instead:

1. Set a breakpoint on the `chunk = ...` line and run with `F5`.
2. Step with `F10` and watch `i` and `chunk` in the Variables panel. Which values does `i` take, and which values should it take? Use the Debug Console to evaluate expressions such as `len(values) - window` while paused.
3. Find the bug, fix it, and confirm both lines print the expected values.
4. Make the function raise `ValueError` when `window` is less than 1 or larger than `len(values)`. Check it in the REPL: `cd psets/pset01 && uv run python`, then `from moving import moving_average` (the REPL's current folder is on `sys.path`, section 1).
5. In `NOTES.md`, describe in two sentences what you saw in the debugger that revealed the bug.

### Submit

```bash
$ git add psets/pset01
$ git commit -m "Solve pset 1: environment checks and debugger hunt"
```

(Your repository only exists on your computer so far. Lecture 2 puts it on GitHub.)

Done when:

- [x] `whereami.py` runs under both interpreters without crashing
- [x] `NOTES.md` answers every question in problems 1-3
- [ ] `moving_average` returns correct results and rejects bad windows
- [ ] You can explain what a venv is in one sentence
