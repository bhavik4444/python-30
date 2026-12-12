# Lecture 3: Values, control flow and functions

> Unit 2 · about 1.75 hours · Builds on: programming in any language, a little Python · Used in: everything

## Why this matters

You already know variables, loops and functions from another language. This lecture is about the places where Python behaves differently from C-family languages (C, C++, Java), and about the idiomatic way to write the basics. Python has one obvious way to do most small things, and experienced developers spot non-idiomatic code instantly. Getting the basics idiomatic now makes every later lecture easier to read.

## Today

| Part | Time |
|---|---|
| 1-2: How Python runs code, numbers | 10 min |
| 3: Strings and f-strings | 10 min |
| 4-5: Truthiness, branching, `match` | 10 min |
| 6: Lists, tuples, dicts and sets | 10 min |
| 7-8: Loops and functions | 15 min |
| Problem set | 50 min |

## 1. How Python runs your code

When you run `python file.py`, CPython (the standard Python) compiles your source into **bytecode**, a compact list of simple instructions, and then a loop in C executes those instructions one by one. There is no separate compile step you have to run, and no type checking before the program starts.

Two consequences shape everything else:

- **Types belong to objects, not to variables.** `x = 5` makes the name `x` refer to an int object. `x = "five"` later makes the same name refer to a str object. The name has no type; the object does. `type(x)` asks the object.
- **Errors appear when a line runs, not before.** A typo in a branch that never executes goes unnoticed until it does. This is why tests (Lecture 5) and type checkers (Lecture 20) matter so much in Python.

## 2. Numbers: where Python differs from C

### Integers never overflow

Python's `int` grows as large as needed. There is no 32-bit or 64-bit limit.

```pycon
>>> 2 ** 100
1267650600228229401496703205376
```

### Floats are IEEE 754 doubles, exactly like C's `double`

Most decimal fractions have no exact binary representation, so tiny errors appear:

```pycon
>>> 0.1 + 0.2
0.30000000000000004
>>> 0.1 + 0.2 == 0.3
False
>>> import math
>>> math.isclose(0.1 + 0.2, 0.3)
True
```

Never compare floats with `==`. Use `math.isclose` (or `np.isclose` later). This matters constantly in ML, where every number is a float.

### Division

```pycon
>>> 7 / 2
3.5
>>> 7 // 2
3
>>> -7 // 2
-4
>>> -7 % 2
1
>>> divmod(17, 5)
(3, 2)
```

- `/` always returns a float, even for `6 / 3` (gives `2.0`).
- `//` is **floor** division: it rounds toward negative infinity. C truncates toward zero, so `-7 / 2` in C is `-3`. Python gives `-4`.
- `%` takes the sign of the divisor, so `-7 % 2` is `1`. This makes `i % n` a safe index for wrapping around, even for negative `i`.

### Rounding

```pycon
>>> round(2.5), round(3.5), round(-2.5)
(2, 4, -2)
>>> round(2.675, 2)
2.67
>>> int(3.9), int(-3.9)
(3, -3)
```

`round` uses **banker's rounding**: a value exactly halfway goes to the nearest *even* number. This avoids a bias when you round many numbers. `round(2.675, 2)` gives `2.67` because the float stored for 2.675 is really 2.67499999.... And `int()` truncates toward zero; it does not round.

## 3. Strings

A Python string is an **immutable** sequence of Unicode characters. Immutable means no operation changes a string in place; methods like `.upper()` return a new string.

```pycon
>>> s = "machine learning"
>>> s[0], s[-1]
('m', 'g')
>>> s[:7]
'machine'
>>> s[::-1]
'gninrael enihcam'
>>> s.title()
'Machine Learning'
>>> s.split()
['machine', 'learning']
>>> "-".join(["a", "b", "c"])
'a-b-c'
>>> "  hi  ".strip()
'hi'
>>> s.find("x"), s.count("n")
(-1, 3)
```

Slicing is `s[start:stop:step]`. `stop` is excluded, and any part can be left out. Negative indices count from the end. You'll use exactly the same slicing on NumPy arrays in Lecture 10.

### f-strings and format specs

Everything after the colon inside `{}` is a format spec:

```pycon
>>> x = 1234567.891
>>> f"{x:.2f}"
'1234567.89'
>>> f"{x:,.2f}"
'1,234,567.89'
>>> f"{0.4567:.1%}"
'45.7%'
>>> f"[{'left':<8}]", f"[{'right':>8}]", f"[{'mid':^8}]"
('[left    ]', '[   right]', '[  mid   ]')
>>> n = 42
>>> f"{n:05d}", f"{n:b}", f"{n:x}"
('00042', '101010', '2a')
>>> f"{n=}"
'n=42'
```

`f"{n=}"` prints the expression and its value. It's the fastest way to debug-print.

### Building strings: join, don't add

```py
# Naive: builds a brand-new string on every iteration
result = ""
for word in words:
    result += word + " "

# Idiomatic: collect the pieces, join once
result = " ".join(words)
```

Because strings are immutable, `+=` in a loop creates a new string each time and copies everything so far. For long loops that's quadratic work. `" ".join(...)` computes the total size once and copies each piece once. When you build a string piece by piece, append the pieces to a list and join at the end.

## 4. Truthiness and short-circuiting

Every object can be used as a condition. These are **falsy**: `False`, `None`, `0`, `0.0`, `""`, `[]`, `{}`, `set()`, `range(0)`. Everything else is truthy.

```pycon
>>> bool(0), bool(""), bool([]), bool(None), bool("0"), bool([0])
(False, False, False, False, True, True)
```

So the idiomatic emptiness check is `if not items:`, not `if len(items) == 0:`.

`and` and `or` stop as soon as the answer is known, and they return one of their operands, not necessarily `True` or `False`:

```pycon
>>> name = "" or "anonymous"
>>> name
'anonymous'
>>> 0 and 1 / 0
0
```

The second line never divides by zero: `0` is falsy, so `and` stops and returns it.

Two more rules:

- Compare with `None` using `is`: `if result is None:`. `None` is a single object, and `is` asks "is this that exact object?" (Lecture 8 explains `is` fully).
- Comparisons chain: `0 < x < 10` means `0 < x and x < 10`.

`any` and `all` replace most flag variables:

```pycon
>>> scores = [72, 88, 95]
>>> any(s > 90 for s in scores), all(s > 50 for s in scores)
(True, True)
```

## 5. Branching and `match`

`if`/`elif`/`else` works as you expect. For a value chosen by a condition, use the conditional expression:

```py
label = "even" if n % 2 == 0 else "odd"
```

`match` (Python 3.10+) compares a value against **patterns**, not just constants. It can take apart sequences and bind names:

```python
def describe(command: str) -> str:
    match command.split():
        case ["go", direction]:
            return f"moving {direction}"
        case ["look"] | ["l"]:
            return "you look around"
        case ["take", *items] if items:
            return f"taking {', '.join(items)}"
        case _:
            return "unknown command"
```

```pycon
>>> describe("go north")
'moving north'
>>> describe("take lamp key")
'taking lamp, key'
>>> describe("dance")
'unknown command'
```

- `["go", direction]` matches a two-element list whose first element is `"go"`, and binds the second to `direction`.
- `|` means "or". `*items` captures the rest. `if items` is a **guard**: an extra condition.
- `_` matches anything.

Use `match` when you're checking the *shape* of data. For a few simple conditions, `if`/`elif` is clearer.

## 6. Lists, tuples, dicts and sets

Python has four built-in collections, and choosing the right one is half of writing clear code.

| Type | Looks like | Ordered | Can change | Use it for |
|---|---|---|---|---|
| `list` | `[3, 1, 4]` | yes | yes | a sequence you add to, sort or change |
| `tuple` | `(3, 4)` | yes | no | a fixed group of values: a point, a pair of results |
| `dict` | `{"ada": 36}` | yes (insertion order) | yes | looking up a value by a key |
| `set` | `{"a", "b"}` | no | yes | fast membership tests, removing duplicates |

### Lists

```pycon
>>> xs = [3, 1, 4]
>>> xs.append(1)          # add one item at the end
>>> xs.extend([5, 9])     # add every item of another iterable
>>> xs
[3, 1, 4, 1, 5, 9]
>>> xs.pop()              # remove and return the last item
9
>>> xs.sort()             # sort in place; returns None
>>> xs
[1, 1, 3, 4, 5]
>>> sorted("banana")      # sorted() builds a new list from any iterable
['a', 'a', 'a', 'b', 'n', 'n']
>>> 4 in xs
True
```

Under the hood, a list is an array of references to objects. CPython allocates a bit more room than it needs, so `append` is fast on average. But `xs.insert(0, item)` and `xs.pop(0)` shift every other element by one place, so they slow down as the list grows. Lecture 15 shows a structure that's fast at both ends.

### Tuples

```pycon
>>> point = (3, 4)
>>> x, y = point          # unpack into names
>>> type((5)), type((5,))
(<class 'int'>, <class 'tuple'>)
```

The comma makes a tuple, not the parentheses: `(5)` is just the number 5. Use a tuple when the number of items is part of the meaning, such as `(x, y)` or `(name, score)`. Because a tuple can't change, it can be a dict key or a set member, and a list can't (Lecture 8 explains why).

### Dicts

```pycon
>>> ages = {"ada": 36, "alan": 41}
>>> ages["grace"] = 85            # add a new key, or overwrite an existing one
>>> ages["ada"]
36
>>> ages.get("linus", 0)          # a default instead of a KeyError
0
>>> "alan" in ages                # checks the keys
True
>>> for name, age in ages.items():
...     print(f"{name}: {age}")
ada: 36
alan: 41
grace: 85
```

- Looping over a dict gives its **keys**; `.values()` gives the values and `.items()` gives `(key, value)` pairs.
- Dicts remember insertion order (guaranteed since Python 3.7).
- The counting idiom: `counts[word] = counts.get(word, 0) + 1`.

### Sets

```pycon
>>> installed = {"numpy", "pandas", "pytest"}
>>> needed = {"numpy", "torch"}
>>> needed - installed            # in needed, not in installed
{'torch'}
>>> needed & installed            # in both
{'numpy'}
>>> sorted(needed | installed)    # in either; sorted because sets have no order
['numpy', 'pandas', 'pytest', 'torch']
```

### Why dicts and sets are fast

`dict` and `set` are **hash tables**. Python turns the key into a number (its hash) and uses that number to jump straight to the right slot. So `word in a_set` takes about the same time for ten items as for ten million. `word in a_list` checks the items one by one. If you test membership inside a loop, put the items in a set first.

One consequence: to remove duplicates, `set(items)` loses the order, while `list(dict.fromkeys(items))` keeps the first occurrence of each item in its original order, because dict keys are unique and ordered.

## 7. Loops, the Python way

In C you loop over index numbers. In Python you loop over **the items themselves**.

```py
# Naive: C habits
for i in range(len(names)):
    print(i, names[i])
```

```python
names = ["ada", "alan", "grace"]
for i, name in enumerate(names, start=1):
    print(i, name)
```

The tools that remove almost every `range(len(...))`:

| You want | Write |
|---|---|
| items | `for x in xs:` |
| index and item | `for i, x in enumerate(xs):` |
| two lists in step | `for x, y in zip(xs, ys, strict=True):` |
| backwards | `for x in reversed(xs):` |
| sorted order | `for x in sorted(xs, key=len, reverse=True):` |
| a count | `for _ in range(3):` (`_` means "I don't use this value") |

`zip(..., strict=True)` raises an error if the lists have different lengths instead of silently stopping at the shorter one.

`while` is for loops where you don't know the number of steps in advance. `break` exits a loop and `continue` skips to the next iteration.

You'll occasionally see `for ... else`: the `else` block runs only if the loop finished **without** `break`. It's a compact way to write "search, and do something if not found":

```python
def first_negative(values: list[float]) -> int | None:
    for i, v in enumerate(values):
        if v < 0:
            break
    else:
        return None   # no break happened: nothing found
    return i
```

```pycon
>>> first_negative([3, -1, 4]), first_negative([1, 2])
(1, None)
```

## 8. Functions

```python
def min_max(values: list[float]) -> tuple[float, float]:
    """Return the smallest and largest value."""
    return min(values), max(values)


low, high = min_max([3, 1, 4, 1, 5])
```

- `return a, b` returns a **tuple**, and `low, high = ...` unpacks it. That's how Python returns several values.
- A function without `return` returns `None`.
- The string right under `def` is the **docstring**. `help(min_max)` shows it, and editors display it on hover.

### Arguments

```python
def greet(name: str, greeting: str = "Hello") -> str:
    return f"{greeting}, {name}!"
```

```pycon
>>> greet("Grace")
'Hello, Grace!'
>>> greet(greeting="Hi", name="Ada")
'Hi, Ada!'
```

Arguments can be passed by position or by name. Named (keyword) arguments make calls readable: `train(model, epochs=10, lr=0.01)` explains itself, `train(model, 10, 0.01)` doesn't. Lecture 16 covers every parameter kind.

### Type hints

`name: str` and `-> str` are **type hints**. Python does not check them when the program runs:

```pycon
>>> greet(42)
'Hello, 42!'
```

They're documentation that tools can read: VS Code (Pylance) uses them for autocomplete and warnings, and mypy checks them (Lecture 20). Write them on every function from now on. Common forms: `int`, `str`, `list[int]`, `dict[str, float]`, `tuple[int, int]`, `str | None`.

### Keep functions small and pure when you can

A **pure** function's result depends only on its arguments, and it changes nothing outside itself: no printing, no global variables, no input. Pure functions are easy to test and reuse. Put the printing and input in `main()`, and the logic in pure functions. Lecture 4 makes this a rule.

## Cheat sheet

| Idea | Python |
|---|---|
| Float comparison | `math.isclose(a, b)` |
| Floor division, remainder | `a // b`, `a % b`, `divmod(a, b)` |
| Reverse a sequence | `s[::-1]` |
| Join pieces | `" ".join(parts)` |
| Number formatting | `f"{x:,.2f}"`, `f"{p:.1%}"`, `f"{n:05d}"` |
| Debug print | `f"{x=}"` |
| Empty check | `if not items:` |
| Default value | `name = value or "default"` |
| None check | `if x is None:` |
| Any/all | `any(cond for x in xs)` |
| Index + item | `enumerate(xs)` |
| Parallel lists | `zip(xs, ys, strict=True)` |
| Count with a dict | `counts[k] = counts.get(k, 0) + 1` |
| Loop over a dict | `for key, value in d.items():` |
| Remove duplicates, keep order | `list(dict.fromkeys(xs))` |
| Sort in place / sorted copy | `xs.sort()` / `sorted(xs)` |
| Fast membership tests | put the items in a `set` |

## Common mistakes

- `if x == None` instead of `if x is None`.
- `range(len(xs))` when you only need the items.
- Comparing floats with `==`.
- Expecting `int(2.7)` to round.
- Building long strings with `+=` in a loop.
- `xs = xs.sort()`. `sort` changes the list in place and returns `None`, so `xs` becomes `None`.
- Testing `if x in big_list` inside a loop. Build a set once and test against that.

## Check yourself

1. What do `-9 // 4` and `-9 % 4` return, and why does `(-9 // 4) * 4 + (-9 % 4)` equal `-9`?
2. What does `[] or [0]` evaluate to?
3. Why is `round(0.5)` equal to `0`?
4. You need to check 10,000 words against a list of 100,000 allowed words. Why is converting the allowed list to a set the first thing to do?

<details>
<summary>Answers</summary>

1. `-3` and `3`. Floor division rounds toward negative infinity (-2.25 becomes -3), and the remainder is chosen so that `quotient * divisor + remainder` gives back the original number: `-12 + 3 = -9`.
2. `[0]`. The empty list is falsy, so `or` returns its second operand, which is a non-empty (truthy) list.
3. Banker's rounding sends exact halves to the nearest even integer, and 0 is even.
4. `in` on a list compares items one by one, so 10,000 checks can cost up to a billion comparisons. A set jumps to the right slot through the hash, so each check is about one step.

</details>

## Problem set 3

Work in `psets/pset03/`. Put each problem in its own file and write all logic as pure functions. Only `main()` may call `print` or `input`.

### Problem 1: readable sizes (`sizes.py`)

File managers show `1.5 KiB` instead of `1536 bytes`. Write:

```py
def human_size(num_bytes: int) -> str: ...
```

**Specification**

- Units, in order: `B`, `KiB`, `MiB`, `GiB`, `TiB`, `PiB`. Each is 1024 times the previous one.
- Keep dividing by 1024 while the value is at least 1024 and a bigger unit exists.
- Bytes are shown as a whole number with no decimals. Every other unit has exactly one decimal.
- For negative input, raise `ValueError` with a helpful message. (One line: `raise ValueError("size can't be negative")`. Lecture 4 covers exceptions.)

| Input | Output |
|---|---|
| `0` | `0 B` |
| `1023` | `1023 B` |
| `1024` | `1.0 KiB` |
| `1536` | `1.5 KiB` |
| `10**9` | `953.7 MiB` |
| `1048575` | `1024.0 KiB` |
| `2**60` | `1024.0 PiB` (PiB is the largest unit) |

The `1048575` row is correct according to the specification, but it looks odd. In a comment, explain why it happens. (Going further: change the function so it prints `1.0 MiB` instead, without breaking the other rows.)

Write `main()` so that `uv run python psets/pset03/sizes.py 1536` prints `1.5 KiB`. Use `sys.argv[1]`; Lecture 4 explains `sys.argv` fully.

### Problem 2: run-length encoding (`rle.py`)

Run-length encoding compresses runs of repeated characters. It's one of the oldest compression ideas, still used in image formats.

```py
def encode(text: str) -> str: ...
def decode(encoded: str) -> str: ...
```

**Specification**

- `encode` writes each run as the character followed by its count: `encode("aaabccdddd") == "a3b1c2d4"`.
- Counts can have several digits: `encode("x" * 12) == "x12"`.
- `encode("") == ""`.
- Input to `encode` contains only letters. If it contains anything else, raise `ValueError`.
- `decode` reverses `encode`, so `decode(encode(s)) == s` for every letters-only string `s`.
- Build results by appending pieces to a list and joining once. No `+=` on strings inside loops.

**Check your work** in the REPL, started from `psets/pset03` as in pset 1 (`cd psets/pset03 && uv run python`):

```py
from rle import encode, decode

assert encode("aaabccdddd") == "a3b1c2d4"
assert decode("a3b1c2d4") == "aaabccdddd"
assert decode("q10") == "q" * 10
for s in ["", "a", "abc", "zzzzzzzzzzzzz", "aabbaa"]:
    assert decode(encode(s)) == s
```

**Hint:** in `decode`, walk through the string and collect consecutive digits until you reach the next letter. `str.isdigit()` and `str.isalpha()` help.

### Problem 3: password feedback (`password.py`)

```py
def password_problems(password: str) -> list[str]: ...
def strength(password: str) -> str: ...
```

`password_problems` returns a list of human-readable problems, in this order, including only the ones that apply:

1. `"at least 12 characters"` if it's shorter than 12
2. `"needs a lowercase letter"`, `"needs an uppercase letter"`, `"needs a digit"`, `"needs a symbol"` (a symbol is any character that isn't a letter, a digit or whitespace)
3. `"no spaces"` if it contains any whitespace
4. `"no character three times in a row"` if, for example, `"aaa"` or `"111"` appears
5. `"don't use the word password"` if `"password"` appears in any letter case

`strength` uses `match` on the number of problems: `0` gives `"strong"`, `1` or `2` gives `"okay"`, anything more gives `"weak"`.

| Input | `strength` |
|---|---|
| `"Correct-Horse-42"` | `strong` |
| `"correct-horse-42"` | `okay` (no uppercase) |
| `"aaa"` | `weak` |
| `"MyPassword123!!"` | `okay` |

`main()` reads a password with `input()` and prints the strength followed by each problem on its own line, starting with `- `.

**Hints:** `any(c.isupper() for c in password)` checks for an uppercase letter in one line. For the three-in-a-row rule, `zip(password, password[1:], password[2:])` gives you every group of three neighbours.

### Problem 4: anagram groups (`anagrams.py`)

Two words are anagrams if they use the same letters the same number of times, ignoring case: `listen` and `Silent`.

```py
def group_anagrams(words: list[str]) -> list[list[str]]: ...
```

**Specification**

- Return only groups with at least two words.
- Inside a group, keep the words in the order they appear in the input, with their original spelling.
- Order the groups by where their first word appears in the input.
- A word that appears again (ignoring case) is skipped; the first spelling wins.

```py
words = ["listen", "google", "Silent", "enlist", "banana", "inlets", "elgoog", "LISTEN"]
assert group_anagrams(words) == [["listen", "Silent", "enlist", "inlets"], ["google", "elgoog"]]
assert group_anagrams([]) == []
assert group_anagrams(["abc"]) == []
```

**Hints**

- Use a dict that maps a **key** shared by all anagrams of a word to the list of words in that group. What could that key be? `sorted(word.lower())` is close, but it returns a list, and a list can't be a dict key. Turn it into a tuple or a string.
- Keep a set of the lowercased words you've already seen, to skip repeats.
- Dicts keep insertion order, so the groups come out in first-appearance order for free.

### Submit

```bash
$ git add psets/pset03
$ git commit -m "Solve pset 3: sizes, RLE, passwords, anagrams"
```

Done when:

- [ ] Every example in the tables and asserts produces the expected output
- [ ] No function except `main` prints or reads input
- [ ] No `range(len(...))`, no flag variables where `any`/`all` would do, no `+=` string building in loops
- [ ] Every function has type hints and a one-line docstring
