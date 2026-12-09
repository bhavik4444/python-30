# Session 3 — Python syntax cheat sheet, part 1

> Part of my **Python 30-session study plan**.
> **The goal:** a quick reference for f-strings, functions, conditionals, loops and strings. Each line has a one-line explanation and the code.

---

## f-strings

An f-string puts values straight into text: put `f` before the quotes and the value inside `{}`.

| Code | What it does |
|------|--------------|
| `f"{name}"` | Insert a variable |
| `f"{a + b}"` | Insert any expression |
| `f"{x:.2f}"` | Round to 2 decimals → `3.14` |
| `f"{n:,}"` | Add thousands separators → `1,000,000` |
| `f"{x:.1%}"` | Show as a percentage → `0.25` becomes `25.0%` |
| `f"{x:>8}"` | Right-align in a space 8 characters wide |
| `f"{x:<8}"` / `f"{x:^8}"` | Left-align / center in 8 characters |
| `f"{n:03}"` | Pad with zeros to width 3 → `007` |
| `f"{x=}"` | Print the name and the value → `x=5` (great for debugging) |

---

## Functions

A function is a named block of code you can reuse. `return` sends a value back.

```python
def area(w, h=1):                 # h has a default: it's 1 if you don't pass it
    """Return the area of a rectangle."""   # docstring: describes the function
    return w * h

area(2)                           # 2   (h uses its default)
area(2, 3)                        # 6   (positional: matched by order)
area(h=3, w=2)                    # 6   (keyword: matched by name, any order)
```

| Code | What it does |
|------|--------------|
| `return a, b` | Return two values at once (as a tuple) |
| `lo, hi = min_max(xs)` | Unpack the returned values into two variables |
| `def f(*args):` | Accept any number of positional arguments, as a tuple |
| `def f(**kwargs):` | Accept any number of keyword arguments, as a dict |
| A function with no `return` | Returns `None` |

---

## Conditionals

Run code only when something is true.

```python
if 0 < x < 10:                    # chained comparison: 0 < x and x < 10
    ...
elif x in (1, 2, 3):              # membership: is x one of these?
    ...
else:
    ...
```

| Code | What it does |
|------|--------------|
| `label = "even" if n % 2 == 0 else "odd"` | One-line if: pick one of two values |
| `if not items:` | True when `items` is empty. Empty list/str/dict, `0` and `None` all count as False |
| `and`, `or`, `not` | Combine conditions (Python uses words, not `&&` / `\|\|` / `!`) |
| `x == y` vs `x is None` | `==` compares values; use `is` only to check for `None` |

### `match` — Python's switch

Compare one value against several patterns and run the first one that matches.

```python
match command:
    case "start" | "go":          # | means "or"
        ...
    case "stop":
        ...
    case _:                       # _ matches anything: the default case
        ...
```

---

## Loops

`for` repeats over each item in a collection. `while` repeats as long as a condition is true.

| Code | What it does |
|------|--------------|
| `for x in xs:` | Loop over each item |
| `for i in range(5):` | `0, 1, 2, 3, 4` (stop is excluded) |
| `for i in range(0, 10, 2):` | start, stop (excluded), step → `0, 2, 4, 6, 8` |
| `for i, x in enumerate(xs):` | Index and value together (instead of `range(len(xs))`) |
| `for a, b in zip(xs, ys):` | Loop over two lists side by side |
| `for x in reversed(xs):` | Loop backwards |
| `for k, v in d.items():` | Loop over a dict's keys and values |
| `sorted(xs)` | New sorted list; the original stays the same |
| `sorted(words, key=len, reverse=True)` | Sort by length, longest first |
| `[x * 2 for x in xs if x > 0]` | List comprehension: build a list in one line |

```python
while True:                       # loop forever...
    if done:
        break                     # ...until break exits the loop
    if skip:
        continue                  # jump straight to the next round
```

---

## Strings

A string is text. String methods return a **new** string; the original never changes.

| Code | What it does |
|------|--------------|
| `s.strip()` | Remove spaces/newlines from both ends |
| `s.lower()` / `s.upper()` | All lowercase / uppercase |
| `s.title()` | Capitalize Each Word |
| `s.split(",")` | Split into a list at each comma (no argument = split on spaces) |
| `",".join(parts)` | Join a list into one string with commas between |
| `s.startswith("x")` / `s.endswith(".py")` | Check the start / end |
| `s.replace("a", "b")` | Replace every `a` with `b` |
| `"py" in s` | Does `s` contain `"py"`? |
| `s.count("a")` | How many times `a` appears |
| `len(s)` | Number of characters |
| `s[0]` / `s[-1]` | First / last character |
| `s[1:4]` | Slice: characters 1, 2, 3 (end excluded) |
| `s[::-1]` | Reversed string |
