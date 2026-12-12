# Lecture 8: Names, objects and mutability

> Unit 3 · about 1.5 hours · Builds on: Lecture 7 · Used in: all of NumPy (views vs copies), Lectures 15-20

## Why this matters

Most confusing Python bugs come from one misunderstanding: thinking a variable is a box that holds a value. In Python, a variable is a **name attached to an object**, and several names can be attached to the same object. Once you see this clearly, a whole family of bugs becomes obvious: changes that "leak" between variables, functions that modify your data, defaults that remember old calls, grids where changing one row changes them all. NumPy's views and copies (next lecture) are the same idea applied to arrays, so this lecture is the bridge into Unit 4.

## Today

| Part | Time |
|---|---|
| 1-3: Names and objects, everything is an object | 10 min |
| 4-6: Mutability, aliasing, `is` vs `==` | 15 min |
| 7-9: Copies, function arguments, the default-argument trap | 15 min |
| 10-11: Hashability, reading library source | 5 min |
| Problem set | 45 min |

## 1. Names point to objects

```pycon
>>> a = [1, 2, 3]
>>> b = a
>>> b.append(4)
>>> a
[1, 2, 3, 4]
>>> a is b
True
```

`a = [1, 2, 3]` creates a list object and attaches the name `a` to it. `b = a` does **not** copy the list. It attaches a second name to the same object. There's one list with two names, so a change made through `b` is visible through `a`.

Think of names as sticky notes stuck on objects, not as boxes. Assignment moves a sticky note; it never copies an object.

```text
a ──┐
    ├──► [1, 2, 3, 4]
b ──┘
```

## 2. Identity, type, value

Every object has three things:

- an **identity**: which object it is. `id(x)` returns a number unique among objects alive right now, and `a is b` asks "same object?"
- a **type**: `type(x)`, fixed for the object's lifetime
- a **value**: what `==` compares

## 3. Everything is an object

Functions, classes and modules are objects too, with types and attributes, and they can be stored in variables, lists and dicts:

```pycon
>>> def square(x):
...     """Return x squared."""
...     return x * x
...
>>> type(square), square.__name__, square.__doc__
(<class 'function'>, 'square', 'Return x squared.')
>>> f = square
>>> f(4)
16
>>> type(3), type(int), type(type)
(<class 'int'>, <class 'type'>, <class 'type'>)
```

`f = square` attaches another name to the function object. That's why you can pass functions around, a fact Lectures 16 and 18 build on.

Three tools for exploring any object:

```pycon
>>> [name for name in dir("abc") if not name.startswith("_")][:5]
['capitalize', 'casefold', 'center', 'count', 'encode']
>>> isinstance(3, int), isinstance(True, int)
(True, True)
```

- `dir(obj)` lists its attributes and methods.
- `help(obj)` shows its documentation.
- `isinstance(obj, cls)` checks its type, including parent classes (`bool` is a subclass of `int`).

**Attributes vs methods**, which you'll meet constantly in NumPy: `arr.shape` is an attribute (data, no parentheses); `arr.sum()` is a method (a function attached to the object, called with parentheses). Both are found with the same dot lookup.

## 4. Mutable and immutable objects

| Immutable (can't be changed) | Mutable (can be changed in place) |
|---|---|
| `int`, `float`, `bool`, `str`, `tuple`, `frozenset`, `None` | `list`, `dict`, `set`, most objects you create |

Operations on immutable objects always create **new** objects:

```pycon
>>> s = "hello"
>>> t = s
>>> s = s.upper()
>>> s, t
('HELLO', 'hello')
>>> x = 10
>>> before = id(x)
>>> x += 1
>>> id(x) == before
False
```

`s.upper()` built a new string and the name `s` moved to it, while `t` still points to the old one. `x += 1` builds a new int and moves the name `x`. You can never change an int or a string through one name and see the change through another, which is why aliasing bugs only happen with mutable objects.

## 5. Rebinding vs mutating

Two operations look similar but are completely different:

- **Rebinding** (`name = something`) moves a name to another object. Other names are unaffected.
- **Mutating** (`obj.append(...)`, `obj[i] = ...`, `obj.attr = ...`) changes the object itself. Every name attached to it sees the change.

```pycon
>>> a = [1, 2]
>>> b = a
>>> b = b + [3]
>>> a, b
([1, 2], [1, 2, 3])
>>> b = a
>>> b += [3]
>>> a
[1, 2, 3]
```

`b + [3]` builds a new list and rebinds `b`. But `b += [3]` on a list **mutates in place** (it extends the existing list), so `a` changes too. For immutable types like ints and tuples, `+=` has to rebind instead, because the object can't change. Same symbol, different behaviour depending on mutability. Remember this one.

## 6. `is` vs `==`

```pycon
>>> x = [1, 2]
>>> y = [1, 2]
>>> x == y, x is y
(True, False)
```

`==` compares values; `is` compares identity. Use `is` only for singletons, objects of which exactly one exists: `None`, `True`, `False`. For everything else use `==`.

CPython reuses some objects to save memory (small integers from -5 to 256, some short strings), so `is` can appear to work for small values and then fail for larger ones. That's an implementation detail, never something to rely on.

## 7. Shallow and deep copies

When you do want an independent copy, you have two levels:

```pycon
>>> import copy
>>> original = [[1, 2], [3, 4]]
>>> shallow = original.copy()
>>> deep = copy.deepcopy(original)
>>> original[0].append(99)
>>> shallow
[[1, 2, 99], [3, 4]]
>>> deep
[[1, 2], [3, 4]]
>>> shallow is original, shallow[0] is original[0]
(False, True)
```

- A **shallow copy** (`lst.copy()`, `list(lst)`, `lst[:]`, `dict(d)`, `copy.copy(x)`) creates a new outer container, but the items inside are the **same objects**. Nested lists are shared.
- A **deep copy** (`copy.deepcopy(x)`) recursively copies everything inside too.

The most famous shallow-sharing bug:

```pycon
>>> grid = [[0] * 3] * 3
>>> grid[0][0] = 1
>>> grid
[[1, 0, 0], [1, 0, 0], [1, 0, 0]]
```

`[[0] * 3] * 3` makes one row and puts **three references to it** into the outer list. Build each row separately instead: `[[0] * 3 for _ in range(3)]` creates a new inner list on every iteration. (Comprehensions get a full lecture in Lecture 15.)

## 8. How arguments are passed

When you call a function, each parameter name is attached to the **same object** the caller passed. Nothing is copied. This is sometimes called "call by sharing". It means:

- If the function **mutates** the object, the caller sees the change.
- If the function **rebinds** its parameter name, the caller doesn't notice.

```python
def add_item(items: list[str], item: str) -> None:
    items.append(item)   # mutates the caller's list


def replace_items(items: list[str]) -> None:
    items = ["new"]      # rebinds the local name only
```

```pycon
>>> basket = ["apple"]
>>> add_item(basket, "pear")
>>> replace_items(basket)
>>> basket
['apple', 'pear']
```

**Design rule:** a function either returns a new object or mutates its argument and returns `None`, never both silently. Python's own library follows this: `lst.sort()` mutates and returns `None`, while `sorted(lst)` returns a new list and leaves `lst` alone. When a function mutates its input, its name and docstring should say so.

## 9. The mutable default argument trap

```python
def append_to(item: int, target: list[int] = []) -> list[int]:
    target.append(item)
    return target
```

```pycon
>>> append_to(1)
[1]
>>> append_to(2)
[1, 2]
>>> append_to.__defaults__
([1, 2],)
```

A default value is evaluated **once**, when the `def` statement runs, and stored on the function object (`__defaults__`). Every call that uses the default gets that same list, so it accumulates across calls. The standard fix uses `None` as a marker:

```python
def append_to_fixed(item: int, target: list[int] | None = None) -> list[int]:
    if target is None:
        target = []   # a fresh list on every call
    target.append(item)
    return target
```

Ruff (Lecture 22) flags mutable defaults automatically, and dataclasses (Lecture 20) refuse them outright.

## 10. Hashability: why dict keys must be immutable

A dict finds keys quickly by computing `hash(key)`, a number derived from the value, and jumping straight to a slot in a table. If a key's value could change after insertion, its hash would change and the dict could never find it again. So dict keys and set members must be **hashable**: their hash never changes during their lifetime.

```pycon
>>> hash((1, 2)) == hash((1, 2))
True
>>> {[1, 2]: "x"}
Traceback (most recent call last):
  ...
TypeError: unhashable type: 'list'
>>> {(1, [2]): "x"}
Traceback (most recent call last):
  ...
TypeError: unhashable type: 'list'
```

Immutable built-ins are hashable. A tuple is hashable only if everything inside it is. Objects of your own classes are hashable by identity by default (Lecture 19 covers customising this).

## 11. Read real code

Every pure-Python function in the standard library and in packages like NumPy can be read. This is one of the fastest ways to get better: you see how experienced developers write code.

```py
import inspect
import statistics

print(inspect.getsource(statistics.median))
```

You can also Ctrl+click any function name in VS Code to jump to its source, or print `module.__file__` to find the file.

From this lecture on, every lecture ends with a short "read real code" exercise. Today:

1. Print the source of `statistics.median`. Notice that it sorts a copy (`sorted`, not `.sort()`), handles even and odd lengths, and raises a specific exception for empty input.
2. Open the source of `copy.deepcopy` (`inspect.getsource(copy.deepcopy)`). Find the `memo` dictionary and work out what it's for: what would go wrong without it when the same inner list appears twice in an object, or when a list contains itself?

## Cheat sheet

| Question | Code |
|---|---|
| Same object? | `a is b` |
| Same value? | `a == b` |
| None check | `x is None` |
| Shallow copy | `lst.copy()`, `dict(d)`, `copy.copy(x)` |
| Deep copy | `copy.deepcopy(x)` |
| Independent 2D list | `[[0] * n for _ in range(m)]` |
| Safe default | `def f(x=None): if x is None: x = []` |
| Explore an object | `type(x)`, `dir(x)`, `help(x)` |
| Read source | `inspect.getsource(func)` |

## Common mistakes

- Expecting `b = a` to copy a list or dict.
- `[[0] * n] * m` for grids.
- Mutable default arguments.
- Using `is` to compare numbers or strings.
- A function that both mutates its input and returns it, so callers don't realise their data changed.

## Check yourself

1. After `a = [1, 2]; b = a; a = a + [3]`, what is `b`? And after `a = [1, 2]; b = a; a += [3]`?
2. Why is `t = (1, [2]); t[1].append(3)` allowed, even though tuples are immutable?
3. Why can't a list be a dict key?

<details>
<summary>Answers</summary>

1. `[1, 2]`, because `a + [3]` creates a new list and rebinds `a`. In the second case `[1, 2, 3]`, because `+=` on a list extends the same object both names point to.
2. The tuple's immutability means it always holds the same objects. The list inside it is still a mutable object, and you're changing the list, not the tuple.
3. Its value can change, which would change its hash after it was stored, and the dict would look in the wrong slot.

</details>

## Problem set 8

Work in `psets/pset08/`.

### Problem 1: predict, then verify (`gotchas.py`)

For each snippet below, **first** write down what you think the final line evaluates to, as an `assert` in `gotchas.py`, *before* running anything. Then run the file. For every prediction that was wrong, fix the assert and add a comment explaining what actually happens and why.

Snippet 8 raises an error instead of producing a value. Write your prediction (which line fails, and with which exception) as a comment, and wrap the line you expect to fail in `try`/`except` with that exception, so the rest of the file still runs. Snippet 5 already shows the pattern.

```py
# 1
a = [1, 2]; b = a; b.append(3)
a

# 2
a = [1, 2]; b = a; b = b + [3]
a

# 3
a = [1, 2]; b = a; b += [3]
a

# 4
t = (1, [2]); t[1].append(3)
t

# 5  (careful: what happens, and what is t afterwards?)
t = (1, [2])
try:
    t[1] += [3]
except TypeError:
    pass
t

# 6
grid = [[0] * 2] * 2; grid[1][1] = 5
grid

# 7
a = [1, 2]; b = [1, 2]
(a == b, a is b)

# 8  (which line fails?)
d = {}
d[(1, 2)] = "ok"
d[[1, 2]] = "no"

# 9
def add(x, items=[]):
    items.append(x)
    return items
add(1); add(2)
add(3)

# 10
def reset(xs):
    xs = []
nums = [1, 2]; reset(nums)
nums

# 11
def clear(xs):
    xs.clear()
nums = [1, 2]; clear(nums)
nums

# 12
import copy
a = [[1], [2]]; b = copy.copy(a); b[0].append(9); b.append([3])
a
```

Snippet 5 surprises almost everyone. Explain it step by step in your comment: what `+=` does to the list, and then what it tries to do to the tuple.

### Problem 2: fix four bugs (`bugs.py` and `test_bugs.py`)

Copy these functions into `bugs.py`. Each has a bug caused by aliasing or mutation.

```python
def record_history(steps: int) -> list[dict]:
    """Return a list of {'step', 'loss'} snapshots, one per step."""
    history = []
    state = {"step": 0, "loss": 1.0}
    for _ in range(steps):
        state["step"] += 1
        state["loss"] *= 0.9
        history.append(state)
    return history


def remove_negatives(values: list[float]) -> list[float]:
    """Return a new list without the negative values."""
    for v in values:
        if v < 0:
            values.remove(v)
    return values


def group_by_first_letter(words: list[str]) -> dict[str, list[str]]:
    """Group words by their first letter."""
    groups = dict.fromkeys({w[0] for w in words}, [])
    for w in words:
        groups[w[0]].append(w)
    return groups


def normalize(scores: list[float]) -> list[float]:
    """Return scores divided by their maximum. The input must not change."""
    top = max(scores)
    for i in range(len(scores)):
        scores[i] = scores[i] / top
    return scores
```

For each function:

1. Write a test in `test_bugs.py` that **fails** because of the bug. Run it and see it fail.
2. Fix the function so it does what its docstring says.
3. Run the test again and see it pass.
4. Add a one-line comment above the fix naming the cause (for example "all snapshots were the same dict").

`remove_negatives([-1, -2, 3])` is a good test input. Work out by hand why the buggy version returns `[-2, 3]`, and note it in the comment.

### Problem 3: your own deep copy (`deepcopy.py`)

```py
def deep_copy(obj, memo: dict[int, object] | None = None): ...
```

- Handles `list`, `dict`, `tuple`, `set` and the immutable atoms `int`, `float`, `str`, `bool` and `None`. Atoms can be returned as they are (why is that safe?).
- Copies containers recursively, so the result shares no mutable object with the input.
- **Preserves sharing:** if the same inner list appears twice in the input, the copy contains one new list appearing twice. Use a `memo` dict mapping `id(original)` to its copy.
- Any other type raises `TypeError`.

Tests (`test_deepcopy.py`):

- nested structures compare equal to the original (`==`) but share no inner objects (`is` checks at every level)
- `x = [1]; data = [x, x]; c = deep_copy(data)` gives `c[0] is c[1]` as `True` and `c[0] is x` as `False`
- an unsupported type raises `TypeError`
- your results match `copy.deepcopy` on three different inputs

**Going further:** make it work for a list that contains itself (`a = []; a.append(a)`). Hint: when is the right moment to put the new list into `memo`?

### Read real code

Do the two exercises in section 11 and write your answers to the `memo` question at the top of `deepcopy.py` as a comment.

### Submit

```bash
$ uv run pytest psets/pset08 -v
$ git add psets/pset08
$ git commit -m "Solve pset 8: aliasing gotchas, bug fixes, deep copy"
```

Done when:

- [ ] Every snippet in problem 1 has a correct assert, and the wrong predictions have explanations
- [ ] Each bug has a test that failed before the fix
- [ ] `deep_copy` preserves sharing and passes the comparison with `copy.deepcopy`
