# Lecture 19: Protocols and dunder methods

> Unit 5 · about 1.5 hours · Builds on: Lectures 7, 8, 17, 18 · Used in: Lectures 20, 28-30, and every library's design

## Why this matters

Why does `len(arr)` work on a NumPy array, `path / "file.csv"` work on a `Path`, and `model(x)` work on a PyTorch model? Because Python's syntax and built-in functions call special **dunder methods** (double underscore), and those classes define them. Once you know the mapping, you can read any library's classes, and make your own objects work with `+`, `@`, `[]`, `len`, `for` and `in` like built-in types. The problem set gives your Matrix real operators and builds the dataset class used to train language models.

## Today

| Part | Time |
|---|---|
| 1: Syntax is method calls | 5 min |
| 2-3: Equality, hashing, operators, `NotImplemented`, ordering | 15 min |
| 4: Containers: `__len__`, `__getitem__`, `__iter__`, `__contains__` | 10 min |
| 5-7: `__call__`, duck typing, abstract base classes | 10 min |
| Problem set | 50 min |

## 1. Syntax is method calls

| You write | Python calls |
|---|---|
| `len(x)` | `type(x).__len__(x)` |
| `x[i]` | `x.__getitem__(i)` |
| `x[i] = v` | `x.__setitem__(i, v)` |
| `for item in x` | `iter(x)`, which calls `x.__iter__()` |
| `item in x` | `x.__contains__(item)` |
| `a + b`, `a * b`, `a @ b` | `a.__add__(b)`, `a.__mul__(b)`, `a.__matmul__(b)` |
| `a == b`, `a < b` | `a.__eq__(b)`, `a.__lt__(b)` |
| `bool(x)`, `if x:` | `x.__bool__()`, or `x.__len__() != 0` |
| `f(x)` | `f.__call__(x)` |
| `repr(x)`, `str(x)` | `x.__repr__()`, `x.__str__()` |
| `hash(x)` | `x.__hash__()` |
| `with x:` | `x.__enter__()`, `x.__exit__(...)` (Lecture 18) |

A set of dunder methods that together give a behaviour (being sized, being iterable, being a container) is called a **protocol**. Here's a class implementing several:

```python
import math


class Vector:
    def __init__(self, *components: float) -> None:
        self._c = tuple(float(x) for x in components)

    def __repr__(self) -> str:
        return f"Vector{self._c}"

    def __len__(self) -> int:
        return len(self._c)

    def __getitem__(self, index):
        return self._c[index]

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Vector):
            return NotImplemented
        return self._c == other._c

    def __hash__(self) -> int:
        return hash(self._c)

    def __add__(self, other: "Vector") -> "Vector":
        if not isinstance(other, Vector):
            return NotImplemented
        return Vector(*(a + b for a, b in zip(self._c, other._c, strict=True)))

    def __mul__(self, k: float) -> "Vector":
        if not isinstance(k, (int, float)):
            return NotImplemented
        return Vector(*(k * a for a in self._c))

    def __rmul__(self, k: float) -> "Vector":
        return self * k

    def __abs__(self) -> float:
        return math.hypot(*self._c)

    def __bool__(self) -> bool:
        return any(self._c)
```

```pycon
>>> v = Vector(3, 4)
>>> w = Vector(1, 1)
>>> v
Vector(3.0, 4.0)
>>> len(v), v[0], v[-1]
(2, 3.0, 4.0)
>>> v + w, 2 * v, v * 2
(Vector(4.0, 5.0), Vector(6.0, 8.0), Vector(6.0, 8.0))
>>> abs(v)
5.0
>>> v == Vector(3, 4), v is Vector(3, 4)
(True, False)
>>> bool(Vector(0, 0))
False
>>> list(v), 4.0 in v
([3.0, 4.0], True)
>>> {v: "a"}[Vector(3, 4)]
'a'
>>> len(v) == type(v).__len__(v)
True
```

Python looks dunder methods up on the **type**, not on the instance, which is why the last line shows `type(v).__len__(v)`. Adding a `__len__` attribute to one object at runtime does nothing.

## 2. Equality and hashing go together

By default, `==` compares identity, just like `is`. Define `__eq__` to compare values. The moment you do, Python sets `__hash__` to `None`, making your objects unhashable:

```python
class Point:
    def __init__(self, x, y):
        self.x, self.y = x, y

    def __eq__(self, other):
        return isinstance(other, Point) and (self.x, self.y) == (other.x, other.y)
```

```pycon
>>> Point(1, 2) == Point(1, 2)
True
>>> hash(Point(1, 2))
Traceback (most recent call last):
  ...
TypeError: unhashable type: 'Point'
```

Python does this on purpose, because of the contract dicts and sets rely on (Lecture 8): **if `a == b`, then `hash(a) == hash(b)`**, and the hash must never change while the object is in a dict. The default identity-based hash would break the first rule. So:

- Mutable objects with value equality should stay unhashable.
- Immutable objects can define `__hash__` from the same data `__eq__` compares, as `Vector` does with `hash(self._c)`.

## 3. `NotImplemented` and reflected operators

`v + 1` fails cleanly:

```pycon
>>> v + 1
Traceback (most recent call last):
  ...
TypeError: unsupported operand type(s) for +: 'Vector' and 'int'
```

When `__add__` doesn't know how to handle the other operand, it **returns** (not raises) the special value `NotImplemented`. Python then tries the other operand's **reflected** method, `(1).__radd__(v)`. If that also returns `NotImplemented`, Python raises the `TypeError` above.

That's also how `2 * v` works: `int.__mul__(2, v)` doesn't know about vectors and returns `NotImplemented`, so Python calls `v.__rmul__(2)`. Every arithmetic operator has a reflected version (`__radd__`, `__rsub__`, `__rmatmul__`, ...) and an in-place version (`__iadd__` for `+=`). Always return `NotImplemented` for types you don't handle, instead of raising, so other classes get their turn.

### Ordering: `total_ordering`

```python
from functools import total_ordering


@total_ordering
class Version:
    def __init__(self, text: str) -> None:
        self.parts = tuple(int(p) for p in text.split("."))

    def __eq__(self, other):
        return isinstance(other, Version) and self.parts == other.parts

    def __lt__(self, other):
        if not isinstance(other, Version):
            return NotImplemented
        return self.parts < other.parts

    def __repr__(self):
        return f"Version({'.'.join(map(str, self.parts))!r})"
```

```pycon
>>> sorted([Version("1.10.0"), Version("1.2.3"), Version("1.9")])
[Version('1.2.3'), Version('1.9'), Version('1.10.0')]
>>> Version("2.0") >= Version("1.10")
True
```

Define `__eq__` and `__lt__`; the `@total_ordering` class decorator fills in `<=`, `>` and `>=`. Comparing tuples compares element by element, which is why `1.10` correctly sorts after `1.9` (comparing the strings would get it wrong).

## 4. The container protocol

### `__getitem__` receives whatever is inside the brackets

```python
class Grid:
    def __init__(self, rows: int, cols: int) -> None:
        self._data = [[0] * cols for _ in range(rows)]

    def __getitem__(self, key):
        print(f"key received: {key!r}")
        i, j = key
        return self._data[i][j]
```

```pycon
>>> g = Grid(2, 3)
>>> g[1, 2]
key received: (1, 2)
0
>>> g[0, 1:3]
key received: (0, slice(1, 3, None))
[0, 0]
```

`g[1, 2]` passes the **tuple** `(1, 2)`, and `1:3` becomes a `slice` object. That's how NumPy implements `a[i, j]` and `a[:, 1:3]`: one `__getitem__` that inspects the tuple of indices and slices.

### Iteration and membership come almost for free

Your `Vector` has no `__iter__` or `__contains__`, yet `list(v)` and `4.0 in v` worked. If a class has `__getitem__` accepting integers 0, 1, 2, ..., Python can iterate it by calling `__getitem__` until it raises `IndexError`, and `in` falls back to iterating. It's an old protocol, but still used, for example by simple dataset classes.

The `collections.abc` module makes this explicit. Inherit from `Sequence`, implement `__len__` and `__getitem__`, and you get `__iter__`, `__contains__`, `__reversed__`, `index` and `count` for free:

```python
from collections.abc import Sequence


class Descending(Sequence):
    def __init__(self, n: int) -> None:
        self.n = n

    def __len__(self) -> int:
        return self.n

    def __getitem__(self, i: int) -> int:
        if not 0 <= i < self.n:
            raise IndexError(i)
        return self.n - i
```

```pycon
>>> d = Descending(3)
>>> list(d), 2 in d, d.index(1), list(reversed(d))
([3, 2, 1], True, 2, [1, 2, 3])
>>> isinstance(d, Sequence)
True
```

**The PyTorch connection:** a `torch.utils.data.Dataset` is exactly this protocol: `__len__` returns the number of samples and `__getitem__(i)` returns sample `i`. A `DataLoader` then just picks indices, calls `dataset[i]`, and stacks the results into batches.

## 5. Callable objects: `__call__`

```python
class Polynomial:
    def __init__(self, *coefficients: float) -> None:
        self.coefficients = coefficients   # c0 + c1*x + c2*x**2 + ...

    def __call__(self, x: float) -> float:
        return sum(c * x**i for i, c in enumerate(self.coefficients))
```

```pycon
>>> p = Polynomial(1, 0, 2)
>>> p(3), callable(p)
(19, True)
```

An object with `__call__` can be called like a function while also holding state. This is why `model(x)` works in PyTorch: `nn.Module.__call__` runs some bookkeeping (hooks) and then calls your `forward(x)` method. It's also why you should call `model(x)`, not `model.forward(x)`.

## 6. Duck typing

"If it walks like a duck and quacks like a duck, it's a duck." Python functions usually don't check types; they just use the operations they need. `sum(items)` works on anything iterable whose items support `+`. `len(x)` works on anything with `__len__`. Your `minibatches` generator from Lecture 17 works on any arrays supporting `len` and fancy indexing.

This is why implementing protocols is powerful: your objects immediately work with all the code that was written for built-in types.

## 7. Abstract base classes: enforcing an interface

When you design a family of classes (say, models that must all have `fit` and `predict`), an **abstract base class** (ABC) makes the interface explicit and checked:

```python
from abc import ABC, abstractmethod


class Model(ABC):
    @abstractmethod
    def fit(self, X, y): ...

    @abstractmethod
    def predict(self, X): ...

    def score(self, X, y):
        correct = sum(p == t for p, t in zip(self.predict(X), y, strict=True))
        return correct / len(y)


class Incomplete(Model):
    def fit(self, X, y):
        return self
```

```pycon
>>> Incomplete()
Traceback (most recent call last):
  ...
TypeError: Can't instantiate abstract class Incomplete without an implementation for abstract method 'predict'
```

- A subclass that doesn't implement every `@abstractmethod` can't be instantiated, so mistakes show up immediately instead of when `predict` is first called.
- The base class can provide shared behaviour (`score`) built on the abstract methods.
- The capstone's `BaseModel` (Lectures 29-30) uses exactly this.

## Cheat sheet

| Goal | Implement |
|---|---|
| Developer display | `__repr__` |
| Value equality | `__eq__` (return `NotImplemented` for unknown types) |
| Use as dict key | `__hash__` too, only if immutable, consistent with `__eq__` |
| Sorting | `__eq__` + `__lt__` + `@functools.total_ordering` |
| `len()` and `[]` | `__len__`, `__getitem__` (receives ints, slices or tuples) |
| A full read-only sequence | inherit `collections.abc.Sequence` |
| Operators | `__add__`, `__mul__`, `__matmul__`, ... plus `__radd__`, `__rmul__`, ... |
| Callable objects | `__call__` |
| Required methods in subclasses | `abc.ABC` + `@abstractmethod` |

## Common mistakes

- Raising `TypeError` in `__add__` instead of returning `NotImplemented`.
- Defining `__eq__` on a mutable class and then adding a `__hash__`, so objects get lost in dicts after mutation.
- Forgetting `__rmul__`, so `v * 2` works but `2 * v` doesn't.
- A `__getitem__` that never raises `IndexError`, which makes iteration run forever.
- Calling `model.forward(x)` instead of `model(x)` in PyTorch.

## Read real code

`fractions.Fraction` (in the standard library) is a pure-Python number class that implements the full arithmetic protocol. Open its source and find `_operator_fallbacks`. How does it generate both `__add__` and `__radd__` from one function, and where does it return `NotImplemented`?

## Check yourself

1. Why does `2 * v` work for `Vector` even though `int` knows nothing about vectors?
2. A class defines `__eq__` but not `__hash__`. What happens when you put an instance in a set, and why does Python behave that way?
3. What does `obj[1:3, ::2]` pass to `__getitem__`?

<details>
<summary>Answers</summary>

1. `int.__mul__(2, v)` returns `NotImplemented`, so Python calls the reflected method `v.__rmul__(2)`.
2. `TypeError: unhashable type`. Defining `__eq__` sets `__hash__` to `None`, because the default identity hash would make equal objects hash differently, breaking the dict and set contract.
3. The tuple `(slice(1, 3, None), slice(None, None, 2))`.

</details>

## Problem set 19

Work in `psets/pset19/`.

### Problem 1: Matrix v2, with real operators (`matrix.py`)

Copy your `matrix.py` from pset 7 into `psets/pset19/` and upgrade it. Your Matrix never changes after it's created (every method returns a new Matrix), so it can be **immutable and hashable**. Make sure no public method or attribute lets a caller change its data.

| Syntax | Meaning |
|---|---|
| `A == B` | same shape and exactly equal entries (keep `equals` for tolerance comparisons); `NotImplemented` for non-matrices |
| `hash(A)` | consistent with `==`, so equal matrices are the same dict key |
| `len(A)` | number of rows |
| `A[i, j]` | one entry; negative indices work; `IndexError` when out of range |
| `A[i]` | row `i` as a **tuple** |
| `for row in A` | iterates over rows as tuples |
| `A + B`, `A - B` | element-wise; `ValueError` for different shapes |
| `-A` | negation |
| `A * k`, `k * A` | scaling by an `int` or `float` |
| `A @ B` | matrix product (`ValueError` for incompatible shapes) |
| anything else | `NotImplemented`, so Python raises a clean `TypeError` |

Tests (`test_matrix_v2.py`):

- every operator against NumPy on random matrices (convert with your `to_numpy` from pset 9, or `np.array(list(A))`)
- `2 * A == A * 2` and `A + (-A) == Matrix.zeros(*A.shape)`
- `A + "x"` and `"x" @ A` raise `TypeError`
- `{A: "first"}[Matrix(...same values...)] == "first"`
- `sum([A, B, C], start=Matrix.zeros(*A.shape))` works (think about which method `sum` uses)
- `A[5, 0]` raises `IndexError` and `A["x"]` raises `TypeError`

**Going further:** add `__array__(self, dtype=None, copy=None)` returning a NumPy array, and check that `np.asarray(A)` now works. This is the protocol NumPy uses to convert foreign objects into arrays.

### Problem 2: a next-token dataset (`dataset.py`)

Language models are trained on pairs: a block of tokens as input, and the same block shifted one position to the right as the target. For the token ids `[5, 8, 2, 9, 4]` and `block_size = 3`, the first example is `x = [5, 8, 2]` and `y = [8, 2, 9]`: at every position, the target is the next token.

```py
class TokenDataset:
    def __init__(self, ids: Sequence[int], block_size: int) -> None: ...
    def __len__(self) -> int: ...
    def __getitem__(self, i: int) -> tuple[np.ndarray, np.ndarray]: ...
    def get_batch(self, batch_size: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]: ...
```

- `ids` can be any sequence of ints, such as a list or a tuple. That's what the hint `Sequence[int]` says: it's the same `collections.abc.Sequence` as earlier in this lecture, used as a type hint (import it from `collections.abc`). Store the ids as a 1D `int64` array. Raise `ValueError` if `block_size < 1` or the data is too short to make even one example.
- `len(ds)` is the number of possible starting positions: `len(ids) - block_size`.
- `ds[i]` returns `(x, y)`, each of shape `(block_size,)`. Negative `i` counts from the end; out-of-range `i` raises `IndexError`; non-integer `i` raises `TypeError`.
- `get_batch` picks `batch_size` random starting positions and returns `X` and `Y` with shape `(batch_size, block_size)`. Build them with fancy indexing, not a Python loop over the batch. (Hint: an index array of shape `(batch_size, block_size)` made by broadcasting starting positions against `np.arange(block_size)`.)

Don't define `__iter__`. In a test, check that `for x, y in ds:` still loops exactly `len(ds)` times, and explain in a comment which protocol makes that work.

Tests (`test_dataset.py`): shapes; `y` equals `x` shifted by one for every example in a small dataset; `ds[-1]` is the last example; errors; `get_batch` is reproducible with a seed and every row of `Y` equals the matching row of `X` shifted by one (compare `X[:, 1:]` with `Y[:, :-1]`).

In `main()`, encode `alice.txt` with your pset 15 tokenizer and vocabulary (copy the functions for now), build a `TokenDataset` with `block_size = 8`, and print one decoded `(x, y)` pair to see the shift with real words.

### Read real code

Do the `fractions.Fraction` reading and answer in `NOTES.md`.

### Submit

```bash
$ uv run pytest psets/pset19 -v
$ git add psets/pset19
$ git commit -m "Solve pset 19: Matrix operators and next-token dataset"
```

Done when:

- [ ] Every operator in the table works and unknown types return `NotImplemented`
- [ ] Equal matrices are interchangeable as dict keys
- [ ] `TokenDataset` iterates without `__iter__`, and `get_batch` uses no loop over the batch
