# Lecture 20: Dataclasses, enums and type hints

> Unit 5 · about 1.5 hours · Builds on: Lectures 7, 8, 18, 19 · Used in: Lectures 21-30 (configs, results, typed packages)

## Why this matters

ML projects are full of small data-holding objects: training configs, experiment results, dataset samples. Writing `__init__`, `__repr__` and `__eq__` by hand for each is tedious and error-prone; dataclasses generate them. Enums replace "magic strings" like `"adam"` that break silently when misspelled. And type hints, checked by mypy, catch whole classes of bugs before you run anything, which matters more as your code grows into a package (Unit 6).

## Today

| Part | Time |
|---|---|
| 1-3: Dataclasses: generated methods, defaults, frozen, validation | 20 min |
| 4: Enums | 5 min |
| 5-7: Type hints, generics, `Protocol`, mypy | 20 min |
| Problem set | 45 min |

## 1. `@dataclass` writes the boring methods for you

```python
from dataclasses import FrozenInstanceError, asdict, dataclass, field, replace


@dataclass
class Sample:
    text: str
    label: int
    weight: float = 1.0
```

```pycon
>>> s = Sample("great movie", 1)
>>> s
Sample(text='great movie', label=1, weight=1.0)
>>> s == Sample("great movie", 1)
True
>>> asdict(s)
{'text': 'great movie', 'label': 1, 'weight': 1.0}
>>> import inspect
>>> inspect.signature(Sample)
<Signature (text: str, label: int, weight: float = 1.0) -> None>
```

`@dataclass` is a **class decorator** (Lecture 18): it reads the annotated class attributes and writes `__init__`, `__repr__` and `__eq__` for you, as if you had typed them. Fields with defaults must come after fields without, exactly like function parameters.

## 2. Defaults that are safe

Dataclasses refuse the mutable-default bug from Lecture 8:

```pycon
>>> @dataclass
... class Bad:
...     tags: list[str] = []
...
Traceback (most recent call last):
  ...
ValueError: mutable default <class 'list'> for field tags is not allowed: use default_factory
```

Use `field(default_factory=...)`, which calls the factory to make a **new** default for every instance:

```python
@dataclass
class Batch:
    name: str
    items: list[int] = field(default_factory=list)
```

```pycon
>>> a, b = Batch("a"), Batch("b")
>>> a.items.append(1)
>>> b.items
[]
```

## 3. Frozen dataclasses and validation

```python
@dataclass(frozen=True)
class Range:
    low: float
    high: float

    def __post_init__(self) -> None:
        if self.low > self.high:
            raise ValueError(f"low ({self.low}) must not exceed high ({self.high})")

    @property
    def width(self) -> float:
        return self.high - self.low
```

```pycon
>>> r = Range(0.0, 2.5)
>>> r.width, hash(r) == hash(Range(0.0, 2.5))
(2.5, True)
>>> r.low = 1.0
Traceback (most recent call last):
  ...
dataclasses.FrozenInstanceError: cannot assign to field 'low'
>>> replace(r, high=4.0)
Range(low=0.0, high=4.0)
>>> replace(r, high=-1.0)
Traceback (most recent call last):
  ...
ValueError: low (0.0) must not exceed high (-1.0)
```

- `frozen=True` makes instances immutable. Because they can't change, the dataclass also generates a `__hash__` consistent with `__eq__` (the contract from Lecture 19), so frozen instances can be dict keys.
- `__post_init__` runs right after the generated `__init__`. Put validation there, so an invalid object can never exist.
- `replace(obj, **changes)` returns a **copy** with some fields changed. It calls `__init__` again, so validation runs again. This "copy with changes" style is how you work with immutable objects.

### Other options

| Option | Effect |
|---|---|
| `@dataclass(order=True)` | generates `<`, `<=`, `>`, `>=`, comparing fields in order |
| `@dataclass(kw_only=True)` | every field must be passed by name (good for configs) |
| `@dataclass(slots=True)` | uses `__slots__`: less memory, faster attribute access, no accidental new attributes |
| `field(init=False)` | a field that's computed (for example in `__post_init__`), not passed in |
| `field(repr=False)` | hide a field from the repr (big arrays, secrets) |

Use a dataclass when a class is mostly **data**. Use a regular class when it's mostly **behaviour** with internal state you want to protect.

## 4. Enums: named constants instead of magic strings

```python
from enum import Enum, StrEnum, auto


class Split(Enum):
    TRAIN = auto()
    VALID = auto()
    TEST = auto()


class Activation(StrEnum):
    RELU = "relu"
    TANH = "tanh"
```

```pycon
>>> Split.TRAIN, Split.TRAIN.name, Split.TRAIN.value
(<Split.TRAIN: 1>, 'TRAIN', 1)
>>> [s.name for s in Split]
['TRAIN', 'VALID', 'TEST']
>>> Activation("relu") is Activation.RELU, Activation.RELU == "relu"
(True, True)
>>> Activation("gelu")
Traceback (most recent call last):
  ...
ValueError: 'gelu' is not a valid Activation
```

With plain strings, `if activation == "rleu":` is a silent bug. With an enum, `Activation.RLEU` fails immediately, your editor autocompletes the valid options, and converting user input with `Activation(text)` validates it. A `StrEnum` member also **is** a string, so it compares equal to `"relu"` and writes cleanly to JSON. Enums work well with `match` (Lecture 3): `case Activation.RELU:`.

## 5. Type hints, properly

Type hints have three jobs: documentation for readers, autocomplete and warnings in your editor, and static checking by tools like mypy. Python itself still ignores them at runtime (Lecture 3).

### The vocabulary

| Hint | Means |
|---|---|
| `int`, `str`, `float`, `bool`, `None` | the obvious |
| `list[int]`, `dict[str, float]`, `set[str]` | containers with element types |
| `tuple[int, str]`, `tuple[int, ...]` | fixed-length tuple / any length of ints |
| `int \| None` | "an int or None" (older code writes `Optional[int]`) |
| `Callable[[int, str], bool]` | a function taking an int and a str, returning a bool |
| `Iterable[T]`, `Iterator[T]`, `Sequence[T]`, `Mapping[K, V]` | abstract containers, from `collections.abc` |
| `Any` | "don't check this" (use sparingly) |
| `Literal["train", "test"]` | only these exact values |
| `npt.NDArray[np.float64]` | a NumPy array of float64 (`import numpy.typing as npt`) |

**Accept general types, return specific ones.** A function that only loops over its input should accept `Iterable[int]`, so it works with lists, tuples, sets and generators. A function that returns a list should say `list[int]`, so callers know they can index it.

### Generics and type aliases (Python 3.12 syntax)

```python
from collections.abc import Callable, Iterable, Sequence


def apply_all(funcs: Iterable[Callable[[float], float]], x: float) -> list[float]:
    return [f(x) for f in funcs]


def first[T](items: Sequence[T]) -> T:
    return items[0]


type Vector = list[float]


def norm(v: Vector) -> float:
    return sum(x * x for x in v) ** 0.5
```

`def first[T](...)` declares a **type variable** `T`: whatever element type the input sequence has, the result has the same type. mypy knows `first(["a", "b"])` is a `str` and `first([1, 2])` is an `int`. `type Vector = list[float]` creates a readable **alias**. (Older code writes `T = TypeVar("T")` and `Vector: TypeAlias = list[float]`.)

## 6. `Protocol`: duck typing that a checker understands

Lecture 19's duck typing says "anything with a `predict` method will do". `Protocol` lets you write that down as a type, **without requiring inheritance**:

```python
from typing import Protocol

import numpy as np


class Predictor(Protocol):
    def predict(self, X: np.ndarray) -> np.ndarray: ...


class AlwaysZero:
    def predict(self, X: np.ndarray) -> np.ndarray:
        return np.zeros(len(X), dtype=int)


def accuracy(model: Predictor, X: np.ndarray, y: np.ndarray) -> float:
    return float((model.predict(X) == y).mean())
```

```pycon
>>> accuracy(AlwaysZero(), np.ones((4, 2)), np.array([0, 0, 1, 0]))
0.75
```

`AlwaysZero` never mentions `Predictor`, but it has a matching `predict`, so mypy accepts it. Pass an object without `predict`, and mypy reports an error before the code ever runs. This is **structural typing**: types match by shape, not by family tree. ABCs (Lecture 19) are the opposite, **nominal** typing: a class must explicitly inherit. Use a `Protocol` when you want to accept other people's classes; use an ABC when you control the family and want to share code.

## 7. Running mypy

```bash
$ uv add --dev mypy
$ uv run mypy psets/pset20
```

A typical error:

```text
config.py:31: error: Argument "epochs" to "TrainConfig" has incompatible type "str"; expected "int"  [arg-type]
```

How to work with it:

- Read the error code in brackets (`arg-type`, `return-value`, `union-attr`); each one names a kind of mistake.
- `union-attr` errors usually mean "this might be `None` and you didn't check". That's mypy finding a real bug.
- `reveal_type(expr)` in your code makes mypy print the type it inferred for `expr`. Remove it afterwards.
- `uv run mypy --strict` also requires hints everywhere and forbids implicit `Any`. Use it on new, small modules.
- `# type: ignore[code]` silences one line. Use it only when you're sure and the checker can't know, and always include the code.

Pylance in VS Code runs a similar checker as you type (Lecture 1's `"python.analysis.typeCheckingMode": "basic"`).

## Cheat sheet

| Goal | Code |
|---|---|
| Data class | `@dataclass` with annotated fields |
| Mutable default | `field(default_factory=list)` |
| Immutable and hashable | `@dataclass(frozen=True)` |
| Validate | `def __post_init__(self): ...` |
| Copy with changes | `dataclasses.replace(obj, x=1)` |
| To a dict | `dataclasses.asdict(obj)` |
| Fixed set of options | `class Mode(StrEnum): ...` |
| Parse and validate an option | `Mode(text)` |
| Generic function | `def f[T](xs: Sequence[T]) -> T:` |
| Interface without inheritance | `class P(Protocol): def method(...) -> ...: ...` |
| Check types | `uv run mypy path` |

## Common mistakes

- Field order errors: a field without a default after one with a default.
- Mutable defaults without `default_factory`.
- Expecting type hints to be enforced at runtime.
- Annotating parameters as `list[int]` when any iterable would do.
- Silencing mypy with `# type: ignore` instead of fixing the `None` case it found.

## Read real code

`dataclasses.asdict` is written in Python. Read it and the helper it calls (`_asdict_inner`). How does it handle a field whose value is a list of other dataclasses? Why does it use `copy.deepcopy` for values it doesn't recognise? (Lecture 8 is the reason.)

## Check yourself

1. Why does a frozen dataclass get a `__hash__`, while a regular one with `eq=True` doesn't?
2. What's the difference between `list[int]` and `Iterable[int]` as a parameter type, and when would you choose each?
3. Your class has a `predict` method but never inherits from `Predictor`. Why does mypy accept it where a `Predictor` is expected?

<details>
<summary>Answers</summary>

1. Hashing requires that the hash never changes and that equal objects hash equally. A frozen instance can't change, so a value-based hash is safe. A mutable instance could change after being put in a dict, so its hash is set to `None`.
2. `list[int]` requires an actual list (supporting indexing, `len`, appending). `Iterable[int]` accepts anything you can loop over. Choose `Iterable` when the function only loops; it works with more inputs.
3. `Predictor` is a `Protocol`, so mypy checks structure: having a `predict` method with a compatible signature is enough.

</details>

## Problem set 20

Work in `psets/pset20/`. First: `uv add --dev mypy`.

### Problem 1: a validated training config (`config.py`)

```py
class Optimizer(StrEnum): ...

@dataclass(frozen=True, kw_only=True)
class TrainConfig: ...
```

- `Optimizer` has members `SGD = "sgd"`, `MOMENTUM = "momentum"`, `ADAM = "adam"`.
- `TrainConfig` fields and defaults: `lr: float = 1e-3`, `epochs: int = 10`, `batch_size: int = 32`, `optimizer: Optimizer = Optimizer.ADAM`, `hidden_sizes: tuple[int, ...] = (64, 64)`, `seed: int = 0`.
- `__post_init__` validation: `0 < lr <= 1`, `epochs >= 1`, `batch_size >= 1`, every hidden size `>= 1`. Each failure raises `ValueError` naming the field and the bad value.
- If `optimizer` is given as a string, convert it to `Optimizer` (an unknown string raises `ValueError`). The instance is frozen, so normal assignment fails inside `__post_init__`; use `object.__setattr__(self, "optimizer", ...)`, which is the documented way around it. Likewise, convert a `hidden_sizes` list to a tuple.
- `to_dict()` returns plain JSON-compatible values (the optimizer as its string value, `hidden_sizes` as a list).
- `to_json(path)` and a class method `from_json(path)`. Unknown keys in the file raise `ValueError` listing them.
- `with_overrides(**changes)` returns a new config with validation applied (one line with `replace`).

Tests (`test_config.py`): defaults; every validation error; assignment raises `FrozenInstanceError`; equal configs hash equally and work as dict keys; a string optimizer, as it arrives from a JSON file, is converted: with `data: dict[str, Any] = {"optimizer": "sgd"}`, `TrainConfig(**data).optimizer is Optimizer.SGD` (writing `TrainConfig(optimizer="sgd")` directly would work at runtime, but mypy flags it in Problem 3, because the hint promises an `Optimizer`; typing `data` as `dict[str, Any]` says the values come from outside, which is exactly the case the conversion exists for); a JSON round trip through `tmp_path` gives an equal config; `with_overrides(lr=5)` raises `ValueError`.

### Problem 2: an experiment record (`experiment.py`)

```py
@dataclass
class Experiment:
    name: str
    config: TrainConfig
    metrics: dict[str, list[float]] = ...   # use default_factory
    def log(self, metric: str, value: float) -> None: ...
    def best(self, metric: str, mode: Literal["min", "max"] = "min") -> float: ...
```

`log` appends a value to the list for `metric`, creating the list if needed. `best` returns the best value logged so far and raises `KeyError` with a helpful message for an unknown metric. Test that two experiments never share their `metrics`.

### Problem 3: make mypy happy (`predictors.py` and earlier psets)

1. Write a `Predictor` protocol with `fit(X, y) -> Self` and `predict(X) -> np.ndarray` (`from typing import Self`), and `evaluate(model: Predictor, X, y) -> float` returning accuracy.
2. Write two unrelated classes that satisfy it **without inheriting from it**: `MajorityClassifier` (always predicts the most common training label) and `NearestCentroid` (predicts the class whose training mean is closest, with broadcasting). Test both.
3. In a scratch file `mypy_demo.py`, write a class `Broken` with `fit` but no `predict` and pass an instance to `evaluate`. Run `uv run mypy psets/pset20/mypy_demo.py`, paste the error into `NOTES.md`, then delete the scratch file.
4. Add full type hints to your pset 17 `batching.py` and `windows.py` and pset 18 `utils.py`. For `ngrams` and `chunks`, use a type variable: `def ngrams[T](iterable: Iterable[T], n: int) -> Iterator[tuple[T, ...]]`.
5. Run `uv run mypy psets/pset17 psets/pset18 psets/pset20` and fix every error (not with `# type: ignore`). Then run strict mode on the three pset 20 modules, `uv run mypy --strict psets/pset20/config.py psets/pset20/experiment.py psets/pset20/predictors.py`, and fix what it reports. (Strict mode is mainly for library code; tests are usually checked less strictly.)

### Read real code

Do the `dataclasses.asdict` reading and answer in `NOTES.md`.

### Submit

```bash
$ uv run pytest psets/pset20 -v
$ uv run mypy psets/pset17 psets/pset18 psets/pset20
$ git add psets
$ git commit -m "Solve pset 20: typed config, experiment record, mypy-clean modules"
```

Done when:

- [ ] An invalid `TrainConfig` can't be created, including through `with_overrides`
- [ ] `mypy` reports no errors on psets 17, 18 and 20, and `--strict` passes on the pset 20 modules
- [ ] Your `NOTES.md` contains the mypy error for the class without `predict`
