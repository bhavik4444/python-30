# Session 4 — Python syntax cheat sheet, part 2

> Part of my **Python 30-session study plan**.
> **The goal:** a quick reference for exceptions, libraries, command-line arguments and the main guard. Each line has a one-line explanation and the code.

---

## Exceptions

An exception is an error that happens while the program runs. `try` lets you catch it and react instead of crashing.

```python
try:
    n = int(input("n: "))         # code that might fail
except ValueError:                # catch only the error you expect
    print("not a number")
else:
    print("ok", n)                # runs only if nothing failed
finally:
    print("always runs")          # runs no matter what: use it for cleanup
```

| Code | What it does |
|------|--------------|
| `except ValueError as e:` | Catch the error and keep it in `e` (e.g. `print(e)` shows its message) |
| `except (ValueError, KeyError):` | Catch either of several errors |
| `raise ValueError("age must be positive")` | Signal an error yourself |
| `raise` (alone, inside `except`) | Re-raise the error you just caught |

Common ones to know:

| Error | When it happens |
|-------|-----------------|
| `ValueError` | Right type, wrong value: `int("abc")` |
| `TypeError` | Wrong type: `"a" + 1` |
| `KeyError` | Dict key doesn't exist: `d["missing"]` |
| `IndexError` | List index out of range: `xs[99]` |
| `ZeroDivisionError` | Dividing by zero |
| `FileNotFoundError` | Opening a file that doesn't exist |

> 💡 Avoid a bare `except:` — it also hides bugs you didn't expect, and even Ctrl+C.

---

## Libraries

A library (module) is code someone else wrote that you load with `import`.

| Code | What it does |
|------|--------------|
| `import random` | Load the module; use it as `random.choice(...)` |
| `from statistics import mean, median` | Load just these names; use them as `mean(...)` |
| `import math as m` | Load under a shorter name; use it as `m.sqrt(...)` |
| `random.choice(xs)` | One random item from a list |
| `random.randint(1, 10)` | Random whole number from 1 to 10 (**both included**) |
| `random.shuffle(xs)` | Shuffle the list in place (returns `None`) |
| `random.sample(xs, 3)` | 3 different random items |
| `mean(xs)` / `median(xs)` | Average / middle value |
| `math.sqrt(x)` / `math.pi` | Square root / π |
| `math.ceil(x)` / `math.floor(x)` | Round up / round down |

Libraries that don't come with Python are installed with `uv add <name>` (see Session 1).

---

## Command-line arguments

Arguments are the extra words you type after the script name: `python tip.py 50`.

```python
import sys

sys.argv                          # ["tip.py", "50"]: script name first, then arguments
sys.argv[1]                       # "50": the first real argument (always a string!)
amount = float(sys.argv[1])       # convert it before doing maths

if len(sys.argv) != 2:            # check the count before using them
    sys.exit("Usage: python tip.py AMOUNT")    # stop with a message
```

| Code | What it does |
|------|--------------|
| `sys.argv` | List of everything typed on the command line, all strings |
| `len(sys.argv)` | How many there are, script name included |
| `sys.exit("message")` | Stop the program and print the message as an error |
| `sys.exit()` | Stop the program quietly |

---

## The main guard

Put your program's starting code in `main()` and only call it when the file is **run**, not when it's **imported**.

```python
def main():
    ...

if __name__ == "__main__":
    main()
```

| Code | What it does |
|------|--------------|
| `__name__` | A built-in variable: it's `"__main__"` when you run the file directly |
| `python tip.py` | `__name__ == "__main__"`, so `main()` runs |
| `import tip` (from another file) | `__name__ == "tip"`, so `main()` doesn't run, but you can still use `tip`'s functions |

This is why tests can import your functions without starting your whole program.
