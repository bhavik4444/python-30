# Lecture 4: Errors, modules and real programs

> Unit 2 · about 1.5 hours · Builds on: Lecture 3 · Used in: every program you write; deepened in Lecture 21

## Why this matters

Real programs receive bad input, missing files and broken network connections. The difference between a script and a program is how it behaves when things go wrong. This lecture covers how exceptions actually travel through your code, how to design functions that report problems cleanly, and how Python files become modules and command-line programs.

## Today

| Part | Time |
|---|---|
| 1-3: How exceptions work, the hierarchy, `try` in full | 15 min |
| 4-6: Raising, EAFP, separating logic from I/O | 15 min |
| 7-9: Modules, `__main__`, `sys.argv` | 15 min |
| Problem set | 45 min |

## 1. What an exception really is

An exception is an **object** that describes a problem. When Python hits a problem, or your code runs `raise`, the current function stops immediately and Python looks for a handler (`except`) in that function. If there's none, it returns to the caller and looks there, and so on up the chain of calls. This is called **unwinding the call stack**. If no function handles it, the program stops and prints a **traceback**.

Save this as `users.py`:

```py
def parse_age(text):
    return int(text)


def load_user(row):
    name, age_text = row.split(",")
    return name, parse_age(age_text)


def main():
    print(load_user("ada,thirty"))


main()
```

Running `uv run python users.py` prints:

```text
Traceback (most recent call last):
  File "users.py", line 14, in <module>
    main()
  File "users.py", line 11, in main
    print(load_user("ada,thirty"))
          ^^^^^^^^^^^^^^^^^^^^^^^
  File "users.py", line 7, in load_user
    return name, parse_age(age_text)
                 ^^^^^^^^^^^^^^^^^^^
  File "users.py", line 2, in parse_age
    return int(text)
           ^^^^^^^^^
ValueError: invalid literal for int() with base 10: 'thirty'
```

**Read a traceback from the bottom up.** The last line tells you *what* went wrong (the exception type and message). The lines above show *where*: the most recent call is at the bottom, just above the error. Find the lowest line that's in your own code; that's usually where to start looking. The `^^^^` markers (Python 3.11 and newer) underline the exact expression that failed on each line.

## 2. The exception hierarchy

Exceptions are classes arranged in a family tree. Catching a parent class also catches all of its children.

```text
BaseException
├── SystemExit            (raised by sys.exit)
├── KeyboardInterrupt     (Ctrl+C)
└── Exception             (everything you normally handle)
    ├── ArithmeticError
    │   └── ZeroDivisionError
    ├── LookupError
    │   ├── IndexError    (list index out of range)
    │   └── KeyError      (missing dict key)
    ├── OSError
    │   └── FileNotFoundError
    ├── TypeError         (wrong type: "a" + 1)
    └── ValueError        (right type, bad value: int("abc"))
```

```pycon
>>> issubclass(ZeroDivisionError, ArithmeticError)
True
>>> issubclass(KeyboardInterrupt, Exception)
False
```

This tree explains a rule: **never write a bare `except:`**. It catches `BaseException`, including `KeyboardInterrupt`, so Ctrl+C stops working and real bugs vanish silently. Catch the specific exceptions you expect. `except Exception` is acceptable only at the very top of a program, to log an unexpected crash.

## 3. `try` in full

```python
def safe_ratio(a: str, b: str) -> float | None:
    try:
        result = int(a) / int(b)
    except (ValueError, ZeroDivisionError) as e:
        print(f"bad input: {e}")
        return None
    else:
        print("division worked")
        return result
    finally:
        print("finished")
```

```pycon
>>> safe_ratio("6", "3")
division worked
finished
2.0
>>> safe_ratio("6", "0")
bad input: division by zero
finished
```

| Block | Runs when |
|---|---|
| `try` | always; contains only the code that might fail |
| `except X as e` | an exception of type `X` (or a subclass) was raised; `e` is the exception object |
| `else` | the `try` block finished with no exception |
| `finally` | always, even after `return` or an unhandled exception; use it for cleanup |

Keep the `try` block as small as possible. If ten lines sit inside `try`, an exception from the wrong line gets handled by the wrong code. Put the "what happens next on success" code in `else`.

## 4. Raising exceptions well

```python
def set_learning_rate(lr: float) -> float:
    if lr <= 0:
        raise ValueError(f"learning rate must be positive, got {lr}")
    return lr
```

A good message says what was wrong **and** what value caused it. Choose the type that matches the problem:

| Type | When |
|---|---|
| `ValueError` | the type is right but the value isn't allowed (`-1` for a size) |
| `TypeError` | the argument is the wrong type entirely |
| `KeyError` / `IndexError` | a lookup failed |
| `FileNotFoundError` | a path doesn't exist (usually Python raises this for you) |

Lecture 21 shows how to define your own exception classes.

## 5. EAFP: try it, then handle failure

Python style favours **EAFP**: "easier to ask forgiveness than permission". Instead of checking whether an operation will work, try it and handle the exception. The opposite, **LBYL** ("look before you leap"), checks first.

```py
# LBYL: check first
if text.isdigit():
    value = int(text)
else:
    value = None
```

```python
def to_int(text: str) -> int | None:
    # EAFP: just try it
    try:
        return int(text)
    except ValueError:
        return None
```

```pycon
>>> "-5".isdigit(), to_int("-5")
(False, -5)
>>> " 7 ".isdigit(), to_int(" 7 ")
(False, 7)
```

The LBYL version rejects `"-5"` and `" 7 "`, which `int()` handles perfectly. The check and the real operation disagree, and that's the usual weakness of LBYL. EAFP asks the operation itself. With files it also avoids a race: a file can disappear between `if path.exists()` and `open(path)`.

## 6. Separate logic from input and output

The most important design habit in this lecture:

- **Logic functions are pure.** They take values, return values, and `raise` when something is wrong. They never call `print` or `input`.
- **`main()` talks to the user.** It reads input, calls the logic inside `try`, prints results or error messages, and decides whether to ask again or exit.

```python
def parse_temperature(text: str) -> float:
    """Convert '36.6C' or '98.6F' to degrees Celsius."""
    text = text.strip().upper()
    if not text or text[-1] not in "CF":
        raise ValueError(f"expected a number followed by C or F, got {text!r}")
    value = float(text[:-1])   # float raises ValueError on bad numbers
    return value if text[-1] == "C" else (value - 32) * 5 / 9


def main() -> None:
    while True:
        try:
            celsius = parse_temperature(input("Temperature: "))
        except ValueError as e:
            print(f"Try again: {e}")
        else:
            print(f"{celsius:.1f} °C")
            break
```

```pycon
>>> round(parse_temperature("98.6F"), 1)
37.0
>>> parse_temperature("hot")
Traceback (most recent call last):
  ...
ValueError: expected a number followed by C or F, got 'HOT'
```

Why this matters: `parse_temperature` can be tested automatically (Lecture 5) without anyone typing anything, reused in a web app or a notebook, and read on its own. `{text!r}` formats the value with `repr`, which shows the quotes so that empty or whitespace strings are visible in the message.

## 7. Modules and imports

A **module** is just a `.py` file. When Python executes `import stats`:

1. It checks `sys.modules`, a dictionary of already-imported modules. If `stats` is there, it reuses it.
2. Otherwise it searches `sys.path` for `stats.py` (Lecture 1).
3. It **runs the whole file from top to bottom** in a fresh namespace. Every `def` and assignment at the top level becomes an attribute of a new module object.
4. It stores the module in `sys.modules` and binds the name `stats` in your file.

Step 3 surprises people: importing a file executes it. Step 1 means it happens only once per program, however many times you import.

```py
import math                    # use as math.sqrt(2)
import numpy as np             # standard alias; everyone writes np
from statistics import mean    # bind just this name
from pathlib import Path
```

Avoid `from module import *`. It dumps unknown names into your file, and readers can't tell where anything came from.

A folder of modules with an `__init__.py` file is a **package** (`numpy` is one). Your project's `src/python_30/` is a package too; Lecture 22 builds it out.

## 8. `if __name__ == "__main__":`

Every module has a variable `__name__`. When you run a file directly (`python dice.py`), Python sets its `__name__` to `"__main__"`. When another file imports it, `__name__` is the module's name (`"dice"`).

```python
def roll_twice() -> str:
    return "rolled"


def main() -> None:
    print(roll_twice())


if __name__ == "__main__":
    main()
```

The guard means "run `main()` only when this file is the program". Without it, `import dice` from a test or another script would start the program. With it, other code can import your functions safely.

## 9. Command-line arguments and exit codes

`sys.argv` is a list of strings: the script name, then every word typed after it.

```text
$ uv run python convert.py 10 km mi
sys.argv == ["convert.py", "10", "km", "mi"]
```

Everything in `sys.argv` is a string. Convert and validate it yourself.

Programs report success or failure to the shell with an **exit code**: `0` means success, anything else means failure. Scripts and CI systems (Lecture 24) rely on this.

```py
import sys

if len(sys.argv) != 4:
    print("usage: convert.py VALUE FROM_UNIT TO_UNIT", file=sys.stderr)
    sys.exit(2)                       # 2: the user called it wrongly

sys.exit("error: unknown unit 'parsec'")   # prints to stderr, exits with code 1
```

Check the code of the last command with `echo $?`. Error messages go to **stderr** (`file=sys.stderr`), not stdout, so they still appear when stdout is redirected to a file. Lecture 25 replaces hand-written argument handling with `argparse`.

## A small tour of the standard library

| Module | Use it for |
|---|---|
| `math` | `sqrt`, `log`, `exp`, `isclose`, `inf`, `pi` |
| `random` | `random()`, `randint`, `choice`, `shuffle`, `seed` |
| `statistics` | `mean`, `median`, `stdev` |
| `datetime` | dates, times, durations |
| `time` | `perf_counter()` for timing, `sleep` |
| `sys` | `argv`, `exit`, `path`, `executable` |
| `pathlib`, `json`, `csv` | files and data formats (Lecture 5) |

## Cheat sheet

| Task | Code |
|---|---|
| Catch specific errors | `except (ValueError, KeyError) as e:` |
| Success-only code | `else:` |
| Cleanup | `finally:` |
| Raise | `raise ValueError(f"bad size {n}")` |
| Show value with quotes | `f"{text!r}"` |
| Main guard | `if __name__ == "__main__": main()` |
| Arguments | `sys.argv[1:]` |
| Exit with an error | `sys.exit("message")` |

## Common mistakes

- `except:` or `except Exception:` deep inside logic, hiding real bugs.
- A huge `try` block around a whole function.
- Printing inside logic functions instead of raising.
- Raising without a message (`raise ValueError`).
- Forgetting that every `sys.argv` entry is a string.

## Check yourself

1. In the traceback in section 1, which line would you open first, and why?
2. Why does `except Exception:` not stop Ctrl+C, while a bare `except:` does?
3. A module prints `"loaded!"` at its top level. You import it three times in one program. How many times is `"loaded!"` printed?

<details>
<summary>Answers</summary>

1. `parse_age`, line 2: it's the lowest frame in your code, and the error line says `int()` received `'thirty'`. The real fix may belong higher up (validating the row), but that's where the problem surfaced.
2. `KeyboardInterrupt` inherits from `BaseException`, not `Exception`. A bare `except:` catches `BaseException`.
3. Once. After the first import the module is cached in `sys.modules`, and later imports reuse it.

</details>

## Problem set 4

Work in `psets/pset04/`. Logic in pure functions that raise; `main()` handles all input, output and exit codes.

### Problem 1: unit converter (`convert.py`)

```text
$ uv run python psets/pset04/convert.py 10 km mi
10 km = 6.214 mi
```

```py
def convert(value: float, from_unit: str, to_unit: str) -> float: ...
```

**Specification**

- Supported units: `mm`, `cm`, `m`, `km`, `in`, `ft`, `mi`. Store how many metres each unit is in a dictionary (1 in = 0.0254 m, 1 ft = 0.3048 m, 1 mi = 1609.344 m) and convert through metres. Don't write a separate formula for every pair of units.
- Unit names are case-insensitive (`KM` works).
- An unknown unit raises `ValueError` whose message names the bad unit and lists the valid ones.
- `main()`:
  - wrong number of arguments: print `usage: convert.py VALUE FROM_UNIT TO_UNIT` to stderr and exit with code 2
  - a value that isn't a number: exit with `error: 'abc' is not a number` (code 1)
  - an unknown unit: exit with the `ValueError` message (code 1)
  - success: print both numbers with 4 significant digits (format spec `.4g`) and the unit names in lowercase, then exit with code 0

| Command | Output |
|---|---|
| `convert.py 10 km mi` | `10 km = 6.214 mi` |
| `convert.py 5280 ft mi` | `5280 ft = 1 mi` |
| `convert.py 1.5 M CM` | `1.5 m = 150 cm` |
| `convert.py 3 parsec m` | an error naming `parsec` and the valid units |
| `convert.py 3 km` | the usage line, exit code 2 |

Check exit codes with `echo $?` after each command.

**Going further:** add temperatures (`C`, `F`, `K`). In a comment, explain why the "factor to a base unit" design doesn't work for them, and what you changed.

### Problem 2: dice roller (`dice.py`)

Tabletop games write dice rolls as `NdS+M`: roll `N` dice with `S` sides and add `M`.

```py
def parse_dice(notation: str) -> tuple[int, int, int]: ...
def roll(count: int, sides: int, modifier: int = 0) -> int: ...
```

**Specification for `parse_dice`** (returns `(count, sides, modifier)`):

| Input | Result |
|---|---|
| `"3d6"` | `(3, 6, 0)` |
| `"d20"` | `(1, 20, 0)` (count defaults to 1) |
| `"2d8+3"` | `(2, 8, 3)` |
| `"4d10-1"` | `(4, 10, -1)` |
| `" 2D6 "` | `(2, 6, 0)` (spaces and capital D are fine) |

Raise `ValueError` with a clear message for: a missing `d`, a count outside 1-100, sides not in `{4, 6, 8, 10, 12, 20, 100}`, or anything that isn't a valid number. Use only string methods here (`split`, `partition`, `strip`, `isdigit`). Regular expressions come in Lecture 6.

`roll` uses `random.randint` and returns the total.

`main()` takes one or more notations from the command line and prints one line per notation:

```text
$ uv run python psets/pset04/dice.py 3d6+2 d20
3d6+2 -> 14
d20 -> 7
```

An invalid notation prints `error: ...` to stderr for that notation, keeps going with the others, and makes the program exit with code 1 at the end.

**Importability check:** this must print `(2, 8, -1)` and roll nothing:

```bash
$ cd psets/pset04 && uv run python -c "from dice import parse_dice; print(parse_dice('2d8-1'))"
```

### Problem 3: EAFP refactor (`eafp.py`)

This function reads a number from settings loaded from a text config file, so every value is a string, such as `{"lr": "0.01", "epochs": "20"}`. It uses LBYL:

```python
def get_setting(settings: dict[str, str], key: str, default: float) -> float:
    if key in settings and settings[key].replace(".", "", 1).isdigit():
        return float(settings[key])
    return default
```

1. Find three inputs where it returns `default` even though the setting could be converted to a float (think about signs, scientific notation like `"1e-3"`, and spaces). Write them in a comment.
2. Rewrite it EAFP-style: try the lookup and the conversion, and handle `KeyError` and `ValueError` separately so a reader can see both cases.

### Submit

```bash
$ git add psets/pset04
$ git commit -m "Solve pset 4: converter, dice, EAFP refactor"
```

Done when:

- [ ] Every example in the tables behaves as specified, including exit codes
- [ ] `parse_dice` and `convert` never print; `main` never contains conversion logic
- [ ] Importing either module runs nothing
- [ ] No bare `except:` anywhere
