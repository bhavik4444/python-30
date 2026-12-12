# Lecture 16: Functions in depth

> Unit 5 · about 1.5 hours · Builds on: Lectures 3, 8, 15 · Used in: Lectures 17-18 (generators and decorators are built on this), every library API

## Why this matters

Library functions have signatures like `train_test_split(*arrays, test_size=None, random_state=None, shuffle=True, stratify=None)` and `def forward(self, x, /, *, mask=None)`. Decorators, callbacks and optimisers pass functions around and build new ones at runtime. To read and design APIs like these, you need the full picture: every kind of parameter, how Python finds names (scope), and closures, the mechanism behind decorators in Lecture 18. The problem set uses closures for something you'll need in ML: checking that your hand-written gradients are correct.

## Today

| Part | Time |
|---|---|
| 1-3: Parameter kinds, `*args`/`**kwargs`, forwarding | 15 min |
| 4: Scope: how Python finds a name | 10 min |
| 5: Closures and `nonlocal` | 10 min |
| 6-7: `lambda`, `partial`, `lru_cache`, recursion | 10 min |
| Problem set | 45 min |

## 1. Collecting extra arguments: `*args` and `**kwargs`

```pycon
>>> def describe(name, *args, sep=", ", **kwargs):
...     return f"{name}: args={args} sep={sep!r} kwargs={kwargs}"
...
>>> describe("run", 1, 2, verbose=True)
"run: args=(1, 2) sep=', ' kwargs={'verbose': True}"
```

- `*args` collects any extra **positional** arguments into a tuple.
- `**kwargs` collects any extra **keyword** arguments into a dict.
- The names `args` and `kwargs` are conventions; the `*` and `**` are what matter.

## 2. Keyword-only and positional-only parameters

The full signature order is:

```py
def f(pos_only, /, normal, *, kw_only, **kwargs): ...
```

### Keyword-only: everything after `*` (or after `*args`)

```python
def train(data, *, lr: float = 0.01, epochs: int = 10) -> str:
    return f"training on {len(data)} samples, lr={lr}, epochs={epochs}"
```

```pycon
>>> train([1, 2, 3], lr=0.1)
'training on 3 samples, lr=0.1, epochs=10'
>>> train([1, 2, 3], 0.1)
Traceback (most recent call last):
  ...
TypeError: train() takes 1 positional argument but 2 were given
```

The bare `*` means "everything after this must be passed by name". `train(data, 0.1, 5)` is unreadable (is 0.1 the learning rate?); keyword-only parameters forbid it. They also let library authors add or reorder parameters later without breaking anyone's code. scikit-learn makes almost all of its parameters keyword-only for exactly this reason. **Use keyword-only parameters for options and flags.**

### Positional-only: everything before `/`

```python
def clamp(x, /, low=0.0, high=1.0):
    return max(low, min(x, high))
```

```pycon
>>> clamp(1.7), clamp(-3, low=-1)
(1.0, -1)
>>> clamp(x=0.5)
Traceback (most recent call last):
  ...
TypeError: clamp() got some positional-only arguments passed as keyword arguments: 'x'
```

Positional-only parameters can't be passed by name, so the author is free to rename them later. You'll mostly see them in built-ins: `help(len)` shows `len(obj, /)`.

## 3. Unpacking at the call site and forwarding

`*` and `**` also work in **calls**, where they spread a sequence into positional arguments and a dict into keyword arguments. Together with `*args, **kwargs` in a definition, they let a function accept anything and pass it all on:

```python
def logged(func, *args, **kwargs):
    print(f"calling {func.__name__} with {args} {kwargs}")
    return func(*args, **kwargs)
```

```pycon
>>> logged(round, 3.14159, ndigits=2)
calling round with (3.14159,) {'ndigits': 2}
3.14
```

This forwarding pattern is the core of every decorator (Lecture 18) and every wrapper around a library function.

### When `None` is a valid value: sentinels

The `None` default trick (Lecture 8) fails when `None` is a meaningful value. Use a private **sentinel** object instead:

```python
_MISSING = object()


def get_setting(settings: dict, key: str, default=_MISSING):
    if key in settings:
        return settings[key]
    if default is _MISSING:
        raise KeyError(key)
    return default
```

`object()` creates a unique object that no caller can pass by accident, so `default is _MISSING` means "the caller gave no default at all".

## 4. Scope: how Python finds a name

When code uses a name, Python searches four places in order, called **LEGB**:

1. **L**ocal: names assigned in the current function
2. **E**nclosing: names in the functions this one is nested inside
3. **G**lobal: names at the top level of the module
4. **B**uilt-in: `len`, `print`, `range` and friends

The rule that catches everyone: **if a function assigns to a name anywhere in its body, that name is local for the entire function**, decided when the function is compiled.

```python
counter = 0


def broken_increment():
    counter += 1   # an assignment, so `counter` is local here
```

```pycon
>>> broken_increment()
Traceback (most recent call last):
  ...
UnboundLocalError: cannot access local variable 'counter' where it is not associated with a value
```

`counter += 1` assigns to `counter`, so it's a local variable, and reading it before it has a value fails. `global counter` would make it refer to the module variable, but functions that change globals are hard to test and reason about. Return values instead, or keep state in an object or a closure.

## 5. Closures

A function defined inside another function can use the outer function's variables, **even after the outer function has returned**:

```python
def make_multiplier(factor: float):
    def multiply(x: float) -> float:
        return x * factor
    return multiply
```

```pycon
>>> double = make_multiplier(2)
>>> triple = make_multiplier(3)
>>> double(10), triple(10)
(20, 30)
>>> double.__closure__[0].cell_contents
2
```

Normally a function's local variables disappear when it returns. Here, `multiply` uses `factor`, so Python keeps `factor` alive in a **cell** attached to the inner function (`__closure__`). A function plus the variables it captured is called a **closure**. Each call to `make_multiplier` creates a new cell, which is why `double` and `triple` remember different factors.

### Changing captured variables: `nonlocal`

```python
def make_accumulator():
    total = 0

    def add(x: float) -> float:
        nonlocal total
        total += x
        return total

    return add
```

```pycon
>>> acc = make_accumulator()
>>> acc(5), acc(10)
(5, 15)
```

Without `nonlocal`, `total += x` would make `total` local to `add` (the rule from section 4). `nonlocal total` says "this name belongs to the enclosing function". A closure with `nonlocal` is a lightweight alternative to a class with one method; prefer a class once you need several methods or the state needs to be inspected.

### The late-binding trap

```pycon
>>> funcs = [lambda x: x * i for i in range(3)]
>>> [f(10) for f in funcs]
[20, 20, 20]
>>> funcs = [lambda x, i=i: x * i for i in range(3)]
>>> [f(10) for f in funcs]
[0, 10, 20]
```

Closures capture **variables**, not values. All three lambdas share the same `i`, and they look it up when they're **called**, after the loop has finished with `i == 2`. The fix binds the current value as a default argument, which is evaluated immediately (Lecture 8).

## 6. `lambda`, `partial` and caching

### `lambda`

`lambda args: expression` creates a small anonymous function. Use it for short `key=` functions and callbacks. If you're tempted to write `name = lambda ...`, write a `def` instead: it gets a real name in tracebacks and can have a docstring.

```pycon
>>> sorted(["banana", "Apple", "cherry"], key=str.lower)
['Apple', 'banana', 'cherry']
>>> list(map(str.upper, ["a", "b"]))
['A', 'B']
```

Often you don't need a lambda at all: `str.lower` is already a function. `map(f, xs)` and `filter(pred, xs)` exist, but comprehensions are usually clearer.

### `functools.partial`: fix some arguments now

```pycon
>>> from functools import partial
>>> int_from_binary = partial(int, base=2)
>>> int_from_binary("1010")
10
```

`partial` returns a new function with some arguments already filled in. It's handy when an API wants a function of one argument and yours takes several.

### `functools.lru_cache`: remember results

```python
from functools import lru_cache


@lru_cache(maxsize=None)
def fib(n: int) -> int:
    return n if n < 2 else fib(n - 1) + fib(n - 2)
```

```pycon
>>> fib(80)
23416728348467685
>>> fib.cache_info().hits > 0
True
```

Without the cache, `fib(80)` would make about 7.6 × 10¹⁶ calls, more than a century of computing. With it, each `fib(k)` is computed once and then looked up: this is **memoization**, the top-down form of dynamic programming. The cache is a dict keyed by the arguments, so the arguments must be **hashable** (Lecture 8):

```pycon
>>> @lru_cache
... def total(values):
...     return sum(values)
...
>>> total((1, 2, 3))
6
>>> total([1, 2, 3])
Traceback (most recent call last):
  ...
TypeError: unhashable type: 'list'
```

`maxsize=None` (or `functools.cache`) never evicts entries. A bounded size keeps memory under control for long-running programs.

## 7. Recursion limits

```pycon
>>> import sys
>>> sys.getrecursionlimit()
1000
```

Python limits recursion depth (to about 1000 calls by default) and doesn't optimise tail calls. Recursive solutions are fine when the depth stays small, as in tree traversals and memoized recursion on small inputs. For deep recursion, write an iterative version.

## Cheat sheet

| Goal | Code |
|---|---|
| Extra positional / keyword arguments | `def f(*args, **kwargs)` |
| Options must be named | `def f(data, *, lr=0.01)` |
| Positional-only | `def f(x, /)` |
| Forward everything | `return g(*args, **kwargs)` |
| "No value given" when None is valid | `_MISSING = object()` |
| Change an enclosing variable | `nonlocal name` |
| Function factory | `def make_f(p): def f(x): ...; return f` |
| Bind a loop value in a lambda | `lambda x, i=i: ...` |
| Pre-fill arguments | `functools.partial(f, a=1)` |
| Memoize | `@functools.lru_cache(maxsize=None)` |

## Common mistakes

- Modifying a global inside a function and getting `UnboundLocalError`.
- Positional booleans like `fit(X, y, True, False)`; make them keyword-only.
- Lambdas in loops that all capture the same variable.
- `lru_cache` on a function whose arguments are lists or arrays.
- Deep recursion on large inputs.

## Read real code

`functools.partial` and `functools.lru_cache` both have pure-Python implementations in `functools.py`, even though CPython replaces them with faster C versions at import time. Print `functools.__file__` and open the file. Find `class partial` and read its `__new__` and `__call__`: how does it merge the stored keyword arguments with the ones passed at call time, and which ones win? Then find `_lru_cache_wrapper` and locate the dictionary that stores the cache.

## Check yourself

1. In `def f(a, /, b, *, c)`, which of these calls are valid: `f(1, 2, 3)`, `f(1, 2, c=3)`, `f(1, b=2, c=3)`, `f(a=1, b=2, c=3)`?
2. Why does `make_multiplier(2)` still know about `factor` after `make_multiplier` has returned?
3. Why must the arguments of an `lru_cache` function be hashable?

<details>
<summary>Answers</summary>

1. `f(1, 2, c=3)` and `f(1, b=2, c=3)` are valid. `f(1, 2, 3)` fails because `c` is keyword-only, and `f(a=1, ...)` fails because `a` is positional-only.
2. The inner function captured `factor` in a closure cell, which stays alive as long as the inner function does.
3. The cache is a dictionary keyed by the arguments, and dictionary keys must be hashable.

</details>

## Problem set 16

Work in `psets/pset16/`. The signatures below use `Callable[[ArgTypes], ReturnType]`, the type hint for "a function": `Callable[[float], float]` is a function that takes one float and returns a float, and a bare `Callable` is any function. Import it with `from collections.abc import Callable`; Lecture 20 covers it properly.

### Problem 1: gradient checking (`gradcheck.py`)

When you implement a model by hand, the most common bug is a wrong gradient: training still runs, just badly. **Gradient checking** compares your formula with a numerical estimate, using the central difference from calculus: for each coordinate `i`, `(f(x + h e_i) - f(x - h e_i)) / (2h)`, where `e_i` is the `i`-th unit vector.

```py
def numerical_gradient(f: Callable[[np.ndarray], float], x: np.ndarray, h: float = 1e-5) -> np.ndarray: ...
def grad_check(f, grad_f, x: np.ndarray, h: float = 1e-5) -> float: ...
def make_mse(X: np.ndarray, y: np.ndarray) -> tuple[Callable, Callable]: ...
def make_logistic(X: np.ndarray, y: np.ndarray) -> tuple[Callable, Callable]: ...
```

- `numerical_gradient` returns an array shaped like `x`. A loop over the coordinates of `x` is fine here (there are only a few). Don't modify `x` in place: copy it before perturbing.
- `grad_check` returns the largest **relative** error over all coordinates: `|num - ana| / max(1e-8, |num| + |ana|)`. Values below about `1e-7` mean the gradient is right.
- `make_mse(X, y)` returns a pair of **closures** `(loss, grad)` that capture `X` and `y`: `loss(w) = mean((X @ w - y)**2) / 2` and `grad(w)` its gradient (Lecture 13). The caller only ever passes `w`.
- `make_logistic(X, y)` does the same for logistic regression with labels in `{0, 1}`: `loss(w)` is the mean binary cross-entropy of `sigmoid(X @ w)`, and `grad(w) = X.T @ (sigmoid(X @ w) - y) / n`. Derive the gradient yourself first, on paper. (It's the standard result from any ML course: the sigmoid's derivative cancels neatly against the log in the loss.)

Tests (`test_gradcheck.py`):

- `numerical_gradient` of `f(x) = sum(x**2)` is close to `2 * x`
- `grad_check` gives less than `1e-6` for both models on random data (seeded)
- **catching a bug:** write a deliberately wrong MSE gradient (forget to divide by `n`) and assert that `grad_check` reports a large error

### Problem 2: state without classes (`stateful.py`)

```py
def make_running_mean() -> Callable[[float], float]: ...
def make_ema(alpha: float) -> Callable[[float], float]: ...
def make_counter() -> tuple[Callable[[], int], Callable[[], int]]: ...
```

- `make_running_mean()` returns a function that takes a new value and returns the mean of all values so far. Store the count and total, not a list of values.
- `make_ema(alpha)` returns a function that keeps an exponential moving average: the first value is returned as-is, then `ema = alpha * x + (1 - alpha) * ema`. This is how training dashboards smooth noisy loss curves. Raise `ValueError` unless `0 < alpha <= 1`.
- `make_counter()` returns **two** functions, `increment()` and `get()`, that share one count.

Also fix this bug, a second way (not the default-argument fix from the lecture), using `functools.partial`:

```py
multipliers = [lambda x: x * i for i in range(3)]
```

Tests check each closure's behaviour, that two counters made by separate calls don't share state, and that your partial-based fix gives `[0, 10, 20]` for input 10. In a comment, compare `make_running_mean` with the `RunningMean` class from Lecture 7: when would you choose each?

### Problem 3: memoized recursion (`memo.py`)

```py
def count_paths(rows: int, cols: int) -> int: ...
def edit_distance(a: str, b: str) -> int: ...
```

- `count_paths` counts the ways to walk from the top-left to the bottom-right corner of a `rows × cols` grid, moving only right or down. Write it recursively (paths to a cell = paths from above + paths from the left) and memoize it with `lru_cache`. Test it against `math.comb(rows + cols - 2, rows - 1)` for several sizes.
- `edit_distance` is the Levenshtein distance: the minimum number of single-character insertions, deletions and substitutions that turn `a` into `b`. Write the recursive definition and memoize it. Test cases: `("kitten", "sitting") -> 3`, `("flaw", "lawn") -> 2`, `("", "abc") -> 3`, `("same", "same") -> 0`.

In `main()`, time `count_paths(12, 12)` with the cache and a separate uncached copy, `count_paths_slow`, and print `count_paths.cache_info()`. (Calling `count_paths.__wrapped__`, the original undecorated function, wouldn't give a fair comparison: its recursive calls still go through the cached name.)

**Going further:** `edit_distance` on two 5,000-character strings hits the recursion limit. Write an iterative bottom-up version that keeps only two rows of the table in memory.

### Read real code

Do the `functools.py` reading. In `NOTES.md`, answer: in `partial.__call__`, if the stored keyword arguments and the call's keyword arguments both set the same name, which one wins?

### Submit

```bash
$ uv run pytest psets/pset16 -v
$ git add psets/pset16
$ git commit -m "Solve pset 16: gradient checking, closures, memoization"
```

Done when:

- [ ] `grad_check` confirms both gradients and catches the planted bug
- [ ] No classes or globals in `stateful.py`
- [ ] Both recursive functions are memoized and tested
