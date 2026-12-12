# Lecture 21: Exceptions, logging and debugging in depth

> Unit 5 · about 1.75 hours · Builds on: Lectures 4, 8, 18, 20 · Used in: Unit 6 and every program you'll maintain

## Why this matters

Lecture 4 covered handling errors in one script. Real projects need more: a package needs its own exception types so callers can handle its failures specifically; a long-running training job needs logs you can read the next morning, not `print` output that scrolled away; and finding a bug in a 2,000-line codebase needs a method, not guesswork. This lecture closes Unit 5 with the habits that separate code that works from code that can be maintained.

## Today

| Part | Time |
|---|---|
| 1-3: Designing exceptions, chaining, notes | 15 min |
| 4: Assertions and warnings | 5 min |
| 5: The logging system | 15 min |
| 6: Debugging with a method, profiling | 15 min |
| Problem set | 55 min |

## 1. Designing your own exceptions

A package should raise exceptions that belong to it, all inheriting from one base class:

```python
class PipelineError(Exception):
    """Base class for every error this package raises."""


class MissingColumnError(PipelineError, LookupError):
    def __init__(self, column: str) -> None:
        super().__init__(f"required column {column!r} is missing")
        self.column = column
```

```pycon
>>> try:
...     raise MissingColumnError("value")
... except PipelineError as e:
...     print(type(e).__name__, e.column, isinstance(e, LookupError))
...
MissingColumnError value True
```

Why this design works:

- Callers can catch **every** error from your package with `except PipelineError`, or one specific kind with `except MissingColumnError`.
- Also inheriting from a built-in (`LookupError`, `ValueError`) means code that expects the standard exception still catches yours.
- Attributes like `.column` let the caller react to the details without parsing the message.

## 2. Chaining: keep the original cause

When you catch a low-level error and raise your own, use `raise ... from err`:

```python
import json


def load_config(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError as err:
        raise PipelineError("config is not valid JSON") from err
```

```pycon
>>> try:
...     load_config("{oops")
... except PipelineError as e:
...     print(e, "| caused by", type(e.__cause__).__name__)
...
config is not valid JSON | caused by JSONDecodeError
```

The traceback then shows both errors, connected by a clear sentence:

```text
json.decoder.JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  ...
PipelineError: config is not valid JSON
```

Without `from`, Python still attaches the original (as `__context__`) but prints "During handling of the above exception, another exception occurred", which reads like a second bug. `raise ... from None` hides the original entirely; use it only when the original adds nothing.

### Re-raise and add context

Inside an `except` block, a bare `raise` re-raises the current exception with its original traceback. Python 3.11+ also lets you attach notes, which are printed with the traceback:

```pycon
>>> try:
...     try:
...         int("x")
...     except ValueError as e:
...         e.add_note("while parsing row 7")
...         raise
... except ValueError as e:
...     print(e.__notes__)
...
['while parsing row 7']
```

## 3. Rules for handling exceptions

- **Catch what you can handle, where you can handle it.** A low-level function that can't do anything useful about a missing file should let `FileNotFoundError` propagate.
- **Never silence errors.** `except Exception: pass` and returning `None` on failure turn a clear crash into a mysterious `TypeError: 'NoneType' object is not subscriptable` three functions later.
- **Fail early.** Validate inputs at the boundary (constructors, `__post_init__`, the first lines of public functions).
- **One top-level handler.** `main()` catches your base exception, logs it, and exits with a non-zero code.

## 4. Assertions and warnings

`assert condition, "message"` checks **your own** assumptions: things that can only be false if your code has a bug (`assert X.shape[0] == len(y)` after you built both). Python skips all asserts when run with `python -O`, so never use them to validate user input or data files; raise exceptions for that.

**Warnings** report something suspicious that isn't an error, such as a deprecated function or data that was silently clipped:

```python
import warnings


def old_api(x):
    warnings.warn("old_api is deprecated; use new_api", DeprecationWarning, stacklevel=2)
    return x
```

```pycon
>>> with warnings.catch_warnings(record=True) as caught:
...     warnings.simplefilter("always")
...     old_api(1)
...
1
>>> caught[0].category.__name__, str(caught[0].message)
('DeprecationWarning', 'old_api is deprecated; use new_api')
```

`stacklevel=2` makes the warning point at the **caller's** line, which is the line that needs changing. In tests, `with pytest.warns(DeprecationWarning):` checks that a warning is issued.

## 5. Logging instead of print

`print` has one destination, no timestamps, no severity, and to silence it you edit code. The `logging` module fixes all of that.

### Four pieces

| Piece | Job |
|---|---|
| **Logger** | what your code calls: `logger.info(...)`. Named, and arranged in a hierarchy by dots: `python_30.text` is a child of `python_30`. |
| **Level** | severity: `DEBUG` < `INFO` < `WARNING` < `ERROR` < `CRITICAL`. A logger ignores messages below its level. |
| **Handler** | where messages go: the console, a file, a network service. |
| **Formatter** | what each line looks like: time, level, logger name, message. |

Messages travel **up** the hierarchy: a message logged to `demo.loader` is passed on to `demo` and then to the root logger, and the handlers attached along the way write it out.

```python
import logging
import sys

logger = logging.getLogger("demo.loader")


def load(n: int) -> list[int]:
    logger.debug("starting load of %d items", n)
    if n > 3:
        logger.warning("large load requested: %d items", n)
    return list(range(n))
```

```pycon
>>> handler = logging.StreamHandler(sys.stdout)
>>> handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
>>> root = logging.getLogger()
>>> root.addHandler(handler)
>>> root.setLevel(logging.INFO)
>>> _ = load(5)
WARNING demo.loader: large load requested: 5 items
>>> logging.getLogger("demo").setLevel(logging.DEBUG)
>>> _ = load(2)
DEBUG demo.loader: starting load of 2 items
>>> root.removeHandler(handler)
```

With the root at `INFO`, the debug message is dropped. Setting just the `demo` branch to `DEBUG` turns on detailed messages for that part of the program only, **without changing any code in it**. That's the main advantage over `print`.

### The rules

1. **In every module:** `logger = logging.getLogger(__name__)`. The module's import name becomes the logger name, so the hierarchy follows your package structure.
2. **Libraries never configure logging.** Only the application's entry point (`main()`) decides levels and handlers:

```py
def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
    )
```

3. **Pass values as arguments, not with f-strings:** `logger.debug("loaded %d rows", n)`. The string is only formatted if the message will actually be written, which matters for debug messages inside hot loops.
4. **In an `except` block, use `logger.exception("...")`.** It logs at `ERROR` level and includes the full traceback.

For a console and a file at different levels, attach two handlers:

```py
console = logging.StreamHandler()
console.setLevel(logging.INFO)
file = logging.FileHandler("run.log", encoding="utf-8")
file.setLevel(logging.DEBUG)
fmt = logging.Formatter("%(asctime)s %(levelname)-8s %(name)s: %(message)s")
for h in (console, file):
    h.setFormatter(fmt)
    logging.getLogger().addHandler(h)
logging.getLogger().setLevel(logging.DEBUG)
```

## 6. Debugging with a method

1. **Reproduce** the bug reliably, ideally with a small input.
2. **Shrink** the input until removing anything makes the bug disappear.
3. **Form a hypothesis** ("the count is off by one") and **test it** in the debugger, not by staring at code.
4. **Fix** the cause, not the symptom.
5. **Write a regression test** that failed before the fix, so the bug can never come back silently.

### The tools

In VS Code (Lecture 1), add these to your habits:

- **Conditional breakpoints** (right-click, *Edit Breakpoint*): stop only when `row["sensor"] == "s2"`.
- **Logpoints**: print a message from a line without editing the file.
- **Break on raised exceptions**: in the Breakpoints panel, tick *Raised Exceptions* to stop at the exact line that raises, with all local variables visible.
- **Call stack panel**: click any frame to see the variables of the function that called the current one.

`pdb`, the terminal debugger, works anywhere, including on remote servers:

| Command | Does |
|---|---|
| `breakpoint()` in code | pause here |
| `uv run python -m pdb script.py` | start the script under the debugger |
| `n` / `s` / `c` | next line / step into / continue |
| `p expr`, `pp expr` | print / pretty-print a value |
| `l`, `w` | show code around the current line / show the call stack |
| `u`, `d` | move up or down the call stack |
| `q` | quit |

**Post-mortem debugging:** `uv run python -m pdb -c continue script.py` runs the script and, if it crashes, drops you into the debugger **at the line that crashed**, with every variable intact. In a REPL, `import pdb; pdb.pm()` does the same after an exception.

**When did it break?** If a bug appeared at some point in your Git history, `git bisect` does a binary search through your commits to find the exact commit that introduced it.

### When the problem is "it's slow": profile before optimising

Guesses about where time goes are usually wrong. A **profiler** measures it, and Python ships with one, `cProfile`. Take this script, `slow.py`:

```py
def is_prime(n):
    return n > 1 and all(n % d for d in range(2, int(n**0.5) + 1))


def count_primes(limit):
    return sum(1 for n in range(limit) if is_prime(n))


if __name__ == "__main__":
    print(count_primes(200_000))
```

```text
$ uv run python -m cProfile -s cumtime slow.py | head -14
17984
         7785449 function calls in 1.084 seconds

   Ordered by: cumulative time

   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
        1    0.000    0.000    1.084    1.084 slow.py:5(count_primes)
   200000    0.129    0.000    1.052    0.000 slow.py:1(is_prime)
   199998    0.464    0.000    0.906    0.000 {built-in method builtins.all}
  7367460    0.459    0.000    0.459    0.000 slow.py:2(<genexpr>)
```

(A few lines are trimmed.) `-s cumtime` sorts by cumulative time. Three columns matter: `ncalls` is how many times a function ran, `tottime` is the time spent in the function's own code, and `cumtime` includes everything it called. Read from the top: the first of your functions with a large `cumtime` is where the time goes, and a huge `ncalls` points at the line to change. Here, 7.4 million trial divisions inside `is_prime` are the whole cost, so a better algorithm (a sieve) matters far more than any micro-optimisation. After a change, measure again (`timeit`, Lecture 12) and keep it only if the number went down.

## Cheat sheet

| Task | Code |
|---|---|
| Package base exception | `class MyError(Exception): ...` |
| Specific error that is also a built-in kind | `class BadUnit(MyError, ValueError): ...` |
| Wrap a low-level error | `raise MyError("...") from err` |
| Add context while re-raising | `err.add_note("..."); raise` |
| Deprecation | `warnings.warn("...", DeprecationWarning, stacklevel=2)` |
| Module logger | `logger = logging.getLogger(__name__)` |
| Configure (in `main` only) | `logging.basicConfig(level=logging.INFO, format=...)` |
| Log with a traceback | `logger.exception("failed to load %s", path)` |
| Debug a crash | `uv run python -m pdb -c continue script.py` |
| Find where the time goes | `uv run python -m cProfile -s cumtime script.py` |

## Common mistakes

- `except Exception: pass`, or returning `None` to signal failure.
- Raising a new exception without `from err` and losing the cause.
- `assert` for input validation.
- `logging.basicConfig` inside a library module.
- f-strings in log calls inside loops.
- Fixing a bug without adding a test that would have caught it.

## Read real code

The `logging` module is pure Python. Read `logging.Logger.callHandlers` (`inspect.getsource(logging.Logger.callHandlers)`). Find the loop that walks up the logger hierarchy, the condition that stops it, and where each handler's level is checked. This one function explains exactly why a message appears (or doesn't).

## Check yourself

1. Why should `MissingColumnError` also inherit from `LookupError`?
2. What's the difference in the traceback between `raise X from err` and raising `X` inside an `except` block without `from`?
3. Your library module calls `logging.basicConfig(level=logging.DEBUG)`. Why is that a problem for the people using your library?

<details>
<summary>Answers</summary>

1. Code that already handles lookup failures with `except LookupError` (or `KeyError`-style handling) then handles yours too, while callers who know your package can be more specific.
2. `from err` marks the original as the direct cause ("The above exception was the direct cause..."). Without it, Python shows the original as context ("During handling of the above exception, another exception occurred"), which suggests a second, accidental error.
3. It changes logging for the **whole application**: their messages and every other library's suddenly appear at DEBUG level, in your format. Configuration belongs to the application, not to libraries.

</details>

## Problem set 21: repair a broken pipeline

Work in `psets/pset21/`. Save this data as `readings.csv`:

```text
sensor,value,unit
s1,20.5,C
s1,69.8,F
s2,300.15,K
s2,abc,C
s1,21.0,C
s3,50,X
```

And this code as `pipeline.py`. It has **at least five bugs**, plus several bad practices from this lecture and Lectures 4 and 8:

```python
import csv
import json
import statistics


def load_rows(path, required=["sensor", "value", "unit"]):
    rows = []
    try:
        with open(path) as f:
            for row in csv.DictReader(f):
                for col in required:
                    if col not in row:
                        print("missing column", col)
                        return None
                rows.append(row)
    except:
        print("could not read file")
    return rows


def to_celsius(value, unit):
    if unit == "C":
        return value
    if unit == "F":
        return value - 32 * 5 / 9
    if unit == "K":
        return value - 273.15


def clean(rows):
    cleaned = []
    for row in rows:
        try:
            value = float(row["value"])
        except ValueError:
            continue
        row["value"] = to_celsius(value, row["unit"])
        cleaned.append(row)
    return cleaned


def summarize(rows, groups={}):
    for row in rows:
        groups.setdefault(row["sensor"], []).append(row["value"])
    return {
        sensor: {"mean": statistics.mean(v), "max": max(v), "count": len(v) - 1}
        for sensor, v in groups.items()
    }


def main(path, out):
    rows = load_rows(path)
    report = summarize(clean(rows))
    with open(out, "w") as f:
        json.dump(report, f, indent=2)
    print("done")
```

### Part 1: find the bugs with the debugger

Before changing anything, run `main("readings.csv", "report.json")`. Then, **using the debugger rather than print statements**:

- Use post-mortem debugging (`python -m pdb -c continue`, or VS Code's *Raised Exceptions* option) to find where the crash comes from and which value caused it.
- Use a conditional breakpoint in `clean` (`row["unit"] == "F"`) to inspect the Fahrenheit conversion. What does it return for 69.8 °F, and what should it return (21.0 °C)?
- Call `summarize` twice in the Debug Console on the same small input and compare the counts.

In `NOTES.md`, list every bug you find: what it was, how you found it, and which lecture's idea explains it.

### Part 2: write failing tests first

In `test_pipeline.py`, write one **regression test per bug** that fails on the original code. Run them and confirm they fail.

### Part 3: fix and redesign

Fix every bug, and bring the code up to this specification:

- **Exceptions:** a base `PipelineError`; `MissingColumnError(PipelineError, LookupError)` with a `.column` attribute; `UnitError(PipelineError, ValueError)` with `.unit` and `.row` attributes; `DataFileError(PipelineError)` raised **from** the underlying `OSError` when the file can't be read.
- `load_rows` checks the header once (`reader.fieldnames`), not every row. No mutable default argument. Files are opened with `encoding="utf-8"`.
- `to_celsius` raises `UnitError` for unknown units instead of returning `None`.
- `clean` doesn't modify its input rows. Values that aren't numbers are skipped with a `WARNING` log message that includes the row number. Rows with unknown units raise `UnitError` with the row number.
- `summarize` has no shared state between calls and reports the correct count.
- Every module-level function logs through `logger = logging.getLogger(__name__)`: `INFO` for "loaded N rows" and "wrote report", `DEBUG` for each conversion. No `print` anywhere except where the program talks to the user.
- `main()` configures logging (console at `INFO`, a `pipeline.log` file at `DEBUG`), catches `PipelineError`, logs it with `logger.exception`, and exits with code 1.

With the sample data, the program should now stop with a clear `UnitError` for the `s3` row. Add a keyword-only parameter to `clean`, `skip_unknown_units: bool = False`, that logs a warning and skips such rows instead of raising, and test both behaviours.

Make all your regression tests pass, and add tests that use `caplog` (pytest's log-capturing fixture, used like `tmp_path`) to check that skipping a non-numeric value logs a warning mentioning its row.

### Part 4: profile it

1. Write `make_big.py`, which writes `big_readings.csv` with 200,000 valid rows: random sensors `s1` to `s3`, random values, and units `C`, `F` and `K`, using `random.Random(0)` so the file is the same every time. Don't commit the generated file.
2. Write `profile_me.py`, which configures logging exactly as your `main()` does and runs the whole pipeline on `big_readings.csv`.
3. Run `uv run python -m cProfile -s cumtime psets/pset21/profile_me.py | head -30`.
4. In `NOTES.md`, list the three of your own functions with the largest `cumtime`. Do logging functions appear near the top? Explain why (think about what the `DEBUG` file handler does for each of the 200,000 conversions), then rerun with the file handler at `INFO` and record the new total time.

### Read real code

Do the `Logger.callHandlers` reading and summarise the propagation rule in `NOTES.md` in two sentences.

### Submit

```bash
$ uv run pytest psets/pset21 -v
$ git add psets/pset21
$ git commit -m "Solve pset 21: debug and redesign the sensor pipeline"
```

Done when:

- [ ] `NOTES.md` lists at least five bugs and how you found each
- [ ] Every bug has a regression test that failed before the fix
- [ ] No bare `except`, no `print` in library functions, no function returns `None` to signal failure
- [ ] Errors from the package can all be caught with `except PipelineError`
- [ ] `NOTES.md` explains what the profile showed
