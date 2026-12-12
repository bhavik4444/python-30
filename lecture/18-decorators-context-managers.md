# Lecture 18: Decorators and context managers

> Unit 5 · about 1.5 hours · Builds on: Lectures 16-17 · Used in: Lectures 20-23 and every framework you'll use (`@pytest.fixture`, `@torch.no_grad()`, `@app.get`, `with open(...)`)

## Why this matters

You've been using decorators since Lecture 5 (`@pytest.mark.parametrize`), Lecture 7 (`@property`) and Lecture 16 (`@lru_cache`), and context managers since Lecture 5 (`with open(...)`). Frameworks lean on both heavily: PyTorch turns off gradient tracking with `with torch.no_grad():`, web frameworks register routes with `@app.get("/")`, and pytest builds fixtures from decorated generator functions. Both features are short applications of ideas you already have: closures (Lecture 16) and generators (Lecture 17).

## Today

| Part | Time |
|---|---|
| 1-3: Decorators from scratch, `functools.wraps` | 15 min |
| 4-5: Decorators with arguments, stacking, registration | 10 min |
| 6-8: Context managers: the protocol, `contextlib` | 15 min |
| Problem set | 50 min |

## 1. A decorator is a function that wraps a function

```python
def trace(func):
    def wrapper(*args, **kwargs):
        print(f"-> {func.__name__}{args}")
        result = func(*args, **kwargs)
        print(f"<- {func.__name__} returned {result!r}")
        return result
    return wrapper


def add(a, b):
    return a + b


add = trace(add)
```

```pycon
>>> add(2, 3)
-> add(2, 3)
<- add returned 5
5
```

`trace` takes a function and returns a new function, `wrapper`, that does something before and after calling the original. Two ideas from Lecture 16 make it work:

- `wrapper` is a **closure**: it remembers `func`.
- `*args, **kwargs` **forwarding** lets `wrapper` accept and pass on any arguments, so `trace` works on any function.

`add = trace(add)` rebinds the name `add` to the wrapper. That's all a decorator does.

## 2. The `@` syntax

```python
@trace
def mul(a, b):
    """Multiply two numbers."""
    return a * b
```

`@trace` above a `def` means exactly `mul = trace(mul)`, applied immediately after the function is defined.

```pycon
>>> mul(4, 5)
-> mul(4, 5)
<- mul returned 20
20
>>> mul.__name__, mul.__doc__
('wrapper', None)
```

There's a problem: `mul` is now the `wrapper` function, so its name and docstring are wrapper's. Tracebacks, `help(mul)` and tools that inspect functions would all show the wrong information.

## 3. `functools.wraps`

```python
import functools


def trace(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        print(f"-> {func.__name__}{args}")
        result = func(*args, **kwargs)
        print(f"<- {func.__name__} returned {result!r}")
        return result
    return wrapper


@trace
def mul(a, b):
    """Multiply two numbers."""
    return a * b
```

```pycon
>>> mul.__name__, mul.__doc__
('mul', 'Multiply two numbers.')
>>> mul.__wrapped__(4, 5)
20
```

`@functools.wraps(func)` copies the original's name, docstring and other metadata onto the wrapper, and stores the original as `__wrapped__`, so you can still call the undecorated function (useful in tests). **Every decorator you write should use it.** (Yes, `wraps` is itself a decorator, one that takes an argument. Section 4 explains how that works.)

### Decorators run at definition time

The decorator itself runs once, when the `def` executes (usually when the module is imported). That makes decorators useful for **registration**:

```python
REGISTRY = {}


def register(func):
    REGISTRY[func.__name__] = func
    return func   # return the original, unchanged


@register
def relu(x):
    return max(x, 0)


@register
def identity(x):
    return x
```

```pycon
>>> sorted(REGISTRY)
['identity', 'relu']
>>> REGISTRY["relu"](-3)
0
```

This is how web frameworks map URLs to functions (`@app.get("/users")`), how pytest finds fixtures, and how ML libraries let you look up activation functions or models by name.

## 4. Decorators with arguments

`@retry(times=3)` has parentheses, so `retry(times=3)` is **called first**, and whatever it returns is the actual decorator. That gives three levels of functions:

```python
def repeat(times: int):            # 1. takes the decorator's arguments
    def decorator(func):           # 2. takes the function
        @functools.wraps(func)
        def wrapper(*args, **kwargs):   # 3. replaces the function
            return [func(*args, **kwargs) for _ in range(times)]
        return wrapper
    return decorator


@repeat(times=3)
def greet(name):
    return f"hi {name}"
```

```pycon
>>> greet("ada")
['hi ada', 'hi ada', 'hi ada']
```

Step by step: `repeat(times=3)` returns `decorator`, a closure that remembers `times`. Then `greet = decorator(greet)` returns `wrapper`, a closure that remembers both `func` and `times`.

## 5. Stacking decorators

```python
def bold(func):
    @functools.wraps(func)
    def wrapper():
        return f"<b>{func()}</b>"
    return wrapper


def italic(func):
    @functools.wraps(func)
    def wrapper():
        return f"<i>{func()}</i>"
    return wrapper


@bold
@italic
def text():
    return "hello"
```

```pycon
>>> text()
'<b><i>hello</i></b>'
```

Decorators apply **bottom-up**: `text = bold(italic(text))`. The one closest to the `def` wraps first, so it ends up innermost.

### Decorators you already know

| Decorator | What it does |
|---|---|
| `@property`, `@classmethod`, `@staticmethod` | change how a method is accessed (Lecture 7) |
| `@functools.lru_cache` | memoize (Lecture 16) |
| `@pytest.mark.parametrize(...)` | attach test data (Lecture 5) |
| `@dataclass` | generate `__init__`, `__repr__` and more for a class (Lecture 20) |
| `@contextmanager` | turn a generator into a context manager (section 8) |
| `@torch.no_grad()` | run a function without tracking gradients |

## 6. Context managers: guaranteed setup and cleanup

A `with` block guarantees that cleanup runs, however the block exits: normally, through `return`, or through an exception. Any object with two methods can do this:

```python
class Announce:
    def __init__(self, name: str) -> None:
        self.name = name

    def __enter__(self) -> "Announce":
        print(f"enter {self.name}")
        return self   # this becomes the `as` variable

    def __exit__(self, exc_type, exc, tb) -> bool:
        error = exc_type.__name__ if exc_type else None
        print(f"exit {self.name} (error: {error})")
        return False  # False: don't swallow the exception
```

```pycon
>>> with Announce("block") as a:
...     print(f"inside {a.name}")
...
enter block
inside block
exit block (error: None)
>>> try:
...     with Announce("failing"):
...         1 / 0
... except ZeroDivisionError:
...     print("caught outside")
...
enter failing
exit failing (error: ZeroDivisionError)
caught outside
```

- `__enter__` runs at the start. Its return value is bound to the name after `as`.
- `__exit__` **always** runs at the end. If the block raised, it receives the exception's type, value and traceback; otherwise all three are `None`.
- If `__exit__` returns `True`, the exception is suppressed. Almost all context managers return `False` (or `None`), so exceptions continue to propagate.

A `with` block is roughly this `try`/`finally`:

```py
manager = Announce("block")
a = manager.__enter__()
try:
    ...                  # the body
finally:
    manager.__exit__(...)   # with the exception details, if any
```

## 7. Context managers you'll meet

| Code | Setup / cleanup |
|---|---|
| `with open(path) as f:` | open / close the file |
| `with np.errstate(divide="ignore"):` | change NumPy's warning settings / restore them |
| `with np.printoptions(precision=3):` | change array printing / restore it |
| `with pytest.raises(ValueError):` | expect an error / fail the test if none happened |
| `with tempfile.TemporaryDirectory() as d:` | create a folder / delete it |
| `with torch.no_grad():` | disable gradient tracking / re-enable it |

The pattern is always the same: **change something temporarily, and guarantee it's changed back.**

## 8. `contextlib.contextmanager`: a context manager from a generator

Writing a class with `__enter__` and `__exit__` is verbose. `@contextmanager` turns a generator with exactly one `yield` into a context manager:

```python
from contextlib import contextmanager


@contextmanager
def announce(name: str):
    print(f"enter {name}")
    try:
        yield name.upper()   # the value for `as`; the with-body runs here
    finally:
        print(f"exit {name}")
```

```pycon
>>> with announce("load") as label:
...     print(f"working on {label}")
...
enter load
working on LOAD
exit load
```

Everything before `yield` is the setup, the yielded value is bound by `as`, and everything after is the cleanup. Why does this work? A generator pauses at `yield` (Lecture 17): `__enter__` runs the generator up to the `yield`, the `with` body runs while it's paused, and `__exit__` resumes it. If the body raised, the exception is re-raised **at the `yield`**, which is why the cleanup must be in a `finally` block.

Two more tools from `contextlib`:

```pycon
>>> from contextlib import suppress
>>> with suppress(FileNotFoundError):
...     open("does-not-exist.txt")
...
>>> print("still running")
still running
```

`suppress` ignores the listed exceptions inside the block, which reads better than an empty `try`/`except`/`pass`. `ExitStack` manages a number of context managers that you only know at runtime, such as opening every file in a list.

## Cheat sheet

| Goal | Code |
|---|---|
| Decorator skeleton | `def deco(func): @functools.wraps(func) def wrapper(*args, **kwargs): ... return func(*args, **kwargs); return wrapper` |
| Decorator with arguments | `def deco(arg): def decorator(func): ...; return decorator` |
| Undecorated function | `func.__wrapped__` |
| Stacking order | bottom decorator wraps first |
| Context manager class | `__enter__` returns the `as` value; `__exit__(exc_type, exc, tb)` cleans up |
| Context manager from a generator | `@contextmanager` with `try: yield value finally: cleanup` |
| Ignore one exception | `with suppress(SomeError):` |

## Common mistakes

- Forgetting `return wrapper` (the decorated function becomes `None`) or `return func(...)` inside the wrapper (it returns `None` every time).
- Forgetting `@functools.wraps`.
- Writing `@deco` when the decorator needs arguments (`@deco()`), or the other way round.
- In `@contextmanager`, cleanup after `yield` without `try`/`finally`, so it's skipped when the block raises.
- Returning `True` from `__exit__` by accident and silently swallowing errors.

## Read real code

`functools.wraps` and `contextlib.contextmanager` are both pure Python.

1. Read `functools.update_wrapper` (which `wraps` calls). Which attributes does it copy, and which attribute does it **update** instead of replacing? Why would updating make sense for that one?
2. Read `contextlib._GeneratorContextManager.__enter__` and `__exit__`. Find the line where the generator is resumed after a normal exit, and the line where an exception is thrown into the generator.

## Check yourself

1. Write out what `@a` `@b` `@c` above `def f` means as plain assignments.
2. Why does `@retry(times=3)` need three nested functions, while `@trace` needs two?
3. In a `@contextmanager` function, what happens to code after `yield` (without `try`/`finally`) if the `with` body raises?

<details>
<summary>Answers</summary>

1. `f = a(b(c(f)))`.
2. `retry(times=3)` is called first to capture the arguments and must return the real decorator, which then receives the function and returns the wrapper. `@trace` receives the function directly.
3. It never runs: the exception is raised at the `yield` and propagates out of the generator.

</details>

## Problem set 18

Work in `psets/pset18/utils.py` with tests in `test_utils_pset18.py`. Every decorator must use `functools.wraps`.

### Problem 1: `@timer`

```py
TIMINGS: dict[str, list[float]] = defaultdict(list)

def timer(func): ...
```

Each call to a decorated function measures its duration with `time.perf_counter()` and appends it to `TIMINGS[func.__qualname__]`. The function's return value and exceptions pass through unchanged, and the timing is recorded even when the function raises.

Tests: a decorated function returns the right value; after three calls there are three timings; a function that raises still records a timing; `__name__` and `__doc__` are preserved.

### Problem 2: `@retry`

```py
def retry(*, times: int = 3, exceptions: tuple[type[BaseException], ...] = (Exception,), delay: float = 0.0): ...
```

- `type[BaseException]` is the hint for an exception **class** (such as `ValueError` itself), not an instance, so `exceptions` is a tuple of classes like `(ConnectionError, TimeoutError)`, ready to use in `except exceptions:`.
- Calls the function up to `times` times. If it raises one of `exceptions`, waits `delay` seconds (`time.sleep`) and tries again. After the last failed attempt, re-raises the last exception. It sleeps only **between** attempts: with `times=3` and three failures, it sleeps twice.
- An exception **not** in `exceptions` propagates immediately, with no retry.
- `times < 1` raises `ValueError` **when the decorator is created**, not when the function is called.

For the tests, write a helper that returns a "flaky" function which fails a given number of times before succeeding. A closure with `nonlocal` (Lecture 16) is perfect. Test: success after two failures with `times=3`; failure after three failures with `times=3`; a non-listed exception isn't retried (count the calls); invalid `times` raises at decoration time.

### Problem 3: `@count_calls`

```py
def count_calls(func): ...
```

The wrapper gets an attribute `calls` (an int) that increases by one on every call. Functions are objects, so `wrapper.calls = 0` works. Test that two different decorated functions keep separate counts.

### Problem 4: context managers

```py
@contextmanager
def timed(label: str): ...

class Timer: ...

@contextmanager
def working_directory(path: Path): ...
```

- `timed(label)` yields an object with an `elapsed` attribute that's filled in when the block ends, and records the duration in `TIMINGS[label]`. (Hint: yield a small object whose attribute you set in the `finally` block. `types.SimpleNamespace()` is a convenient one.)
- `Timer` is a class-based context manager doing the same thing with `__enter__` and `__exit__`: `with Timer() as t: ...` and then `t.elapsed`.
- `working_directory(path)` changes the current directory with `os.chdir` for the duration of the block and **always** changes it back, even if the block raises. Test it with `tmp_path`: check `Path.cwd()` inside and after the block, including a block that raises. (Python 3.11 added `contextlib.chdir`, which does the same; write your own to understand it.)

### Going further

Make `Timer` usable as a decorator too, by inheriting from `contextlib.ContextDecorator`. Read its source to see how it does that.

### Read real code

Do the two readings above and answer the questions in `NOTES.md`.

### Submit

```bash
$ uv run pytest psets/pset18 -v
$ git add psets/pset18
$ git commit -m "Solve pset 18: timer, retry, count_calls, context managers"
```

Done when:

- [ ] Every decorator preserves the wrapped function's name and docstring
- [ ] `retry` validates `times` at decoration time
- [ ] `working_directory` restores the directory even when the block raises, and a test proves it
