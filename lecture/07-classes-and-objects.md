# Lecture 7: Classes and objects

> Unit 2 · about 1.5 hours · Builds on: Lectures 3-6 · Used in: Lecture 8, the Matrix thread (9, 19), and every ML library you'll touch

## Why this matters

ML code is built from objects. A scikit-learn model is an object that stores learned weights and has `fit` and `predict` methods. A PyTorch model is an object, a dataset is an object, a NumPy array is an object with attributes like `.shape` and methods like `.sum()`. To read that code fluently, you need to know what a class really is, what `self` means, and why some things look like attributes but compute values.

## Today

| Part | Time |
|---|---|
| 1-3: Classes, instances, what `self` really is | 15 min |
| 4-5: Class vs instance attributes, `__repr__` and `__str__` | 10 min |
| 6-8: Properties, class methods, inheritance vs composition | 15 min |
| Problem set | 50 min |

## 1. A class bundles data and behaviour

A class describes a kind of object: what data each object holds and what it can do. Here's an object that tracks a mean as numbers stream in, without storing them all:

```python
class RunningMean:
    """Track the mean of the numbers seen so far."""

    def __init__(self) -> None:
        self.count = 0
        self.total = 0.0

    def add(self, x: float) -> None:
        self.count += 1
        self.total += x

    def mean(self) -> float:
        if self.count == 0:
            raise ValueError("no values yet")
        return self.total / self.count
```

```pycon
>>> rm = RunningMean()
>>> rm.add(3)
>>> rm.add(5)
>>> rm.mean()
4.0
```

- `class RunningMean:` creates a **class object** named `RunningMean`. Classes are objects too.
- Calling the class, `RunningMean()`, creates a new **instance** and then runs `__init__` on it to set up its starting data. `__init__` doesn't create the object; it initialises one that already exists.
- `self.count = 0` creates an **attribute** on that particular instance.

## 2. What `self` really is

There's no magic keyword here. When you write `rm.add(10)`, Python looks up `add` on the class and calls it with the instance as the first argument:

```pycon
>>> RunningMean.add(rm, 10)
>>> rm.mean()
6.0
>>> type(rm.add)
<class 'method'>
>>> rm.add.__self__ is rm
True
```

`rm.add` is a **bound method**: the function `add` packaged together with the object `rm`. Calling it passes `rm` as the first parameter, which by convention is named `self`. That's all `self` is: the object the method was called on.

## 3. Attributes live in a dictionary

Each instance stores its attributes in a dictionary called `__dict__`:

```pycon
>>> rm.__dict__
{'count': 3, 'total': 18.0}
```

You can add attributes from outside (`rm.label = "x"` works), but don't. Setting every attribute in `__init__` makes the shape of your objects predictable, and tools like Pylance can then warn you about typos.

## 4. Class attributes vs instance attributes

```python
class Dog:
    species = "Canis familiaris"   # class attribute: one value, shared

    def __init__(self, name: str) -> None:
        self.name = name           # instance attribute: one per object
```

```pycon
>>> a, b = Dog("Rex"), Dog("Fido")
>>> a.species, b.species
('Canis familiaris', 'Canis familiaris')
>>> a.__dict__
{'name': 'Rex'}
>>> a.species = "wolf"
>>> a.species, b.species, Dog.species
('wolf', 'Canis familiaris', 'Canis familiaris')
```

**Lookup order:** `a.species` first checks `a.__dict__`, then the class. `species` isn't in the instance dictionary, so Python finds it on the class. Assigning `a.species = "wolf"` creates an instance attribute that **hides** the class attribute for `a` only.

The trap is a **mutable** class attribute:

```python
class Basket:
    items = []   # one list, shared by every basket

    def add(self, item: str) -> None:
        self.items.append(item)
```

```pycon
>>> b1, b2 = Basket(), Basket()
>>> b1.add("apple")
>>> b2.items
['apple']
```

`self.items.append(...)` doesn't assign anything; it finds the single class-level list and changes it. Put per-object data in `__init__`. Use class attributes only for constants shared by every instance. Lecture 8 explains the general rule behind this bug.

## 5. `__repr__` and `__str__`

Methods with double underscores on both sides ("dunder" methods) are hooks that Python calls for you. Two of them control how your object prints:

```python
class Point:
    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y

    def __repr__(self) -> str:
        return f"Point(x={self.x!r}, y={self.y!r})"

    def __str__(self) -> str:
        return f"({self.x}, {self.y})"
```

```pycon
>>> p = Point(1, 2)
>>> p
Point(x=1, y=2)
>>> print(p)
(1, 2)
>>> [p]
[Point(x=1, y=2)]
```

- `__repr__` is for **developers**: it's what the REPL, the debugger and containers show. Make it unambiguous; ideally it looks like the code that recreates the object.
- `__str__` is for **users**: `print()` and `str()` use it. If you don't define it, Python falls back to `__repr__`.

Always write a `__repr__`. Without it, you see `<__main__.Point object at 0x7f...>` in every debugging session. Lecture 19 covers dunder methods in depth.

## 6. Properties: attributes that compute or check

Start with plain attributes. When you later need validation or a computed value, a **property** lets you add it without changing how callers use the attribute:

```python
class Circle:
    def __init__(self, radius: float) -> None:
        self.radius = radius   # this line already goes through the setter below

    @property
    def radius(self) -> float:
        return self._radius

    @radius.setter
    def radius(self, value: float) -> None:
        if value < 0:
            raise ValueError(f"radius must be non-negative, got {value}")
        self._radius = value

    @property
    def area(self) -> float:
        return 3.141592653589793 * self._radius**2
```

```pycon
>>> c = Circle(2)
>>> c.radius, round(c.area, 2)
(2, 12.57)
>>> c.radius = -1
Traceback (most recent call last):
  ...
ValueError: radius must be non-negative, got -1
>>> c.area = 5
Traceback (most recent call last):
  ...
AttributeError: property 'area' of 'Circle' object has no setter
```

- `@property` turns a method into something you read like an attribute: `c.area`, no parentheses.
- `@radius.setter` runs whenever someone assigns `c.radius = ...`, so the object can never hold an invalid radius. Keeping an object's data valid at all times is called maintaining an **invariant**.
- The real value is stored in `_radius`. A leading underscore means "internal, please don't touch". Python doesn't enforce it; it's a convention everyone respects.
- A property with no setter is read-only.

This is why Python code doesn't use Java-style `get_radius()`/`set_radius()` methods. You can always switch from a plain attribute to a property later, and no caller has to change.

The `@` lines are **decorators**, which modify the function defined below them. You've seen `@pytest.mark.parametrize` already. Lecture 18 shows how to write your own.

NumPy uses properties everywhere: `arr.shape`, `arr.T` and `arr.ndim` look like data, but they're properties.

## 7. Class methods and static methods

A **class method** receives the class instead of an instance. Its main use is **alternative constructors**: other ways to create an object.

```python
class Vector2:
    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y

    @classmethod
    def from_string(cls, text: str) -> "Vector2":
        x_text, y_text = text.split(",")
        return cls(float(x_text), float(y_text))

    @staticmethod
    def dot(a: "Vector2", b: "Vector2") -> float:
        return a.x * b.x + a.y * b.y

    def __repr__(self) -> str:
        return f"Vector2({self.x}, {self.y})"
```

```pycon
>>> v = Vector2.from_string("3, 4")
>>> v
Vector2(3.0, 4.0)
>>> Vector2.dot(v, Vector2(1, 0))
3.0
```

- `cls` is the class itself, so `cls(...)` calls the normal constructor. Using `cls` instead of writing `Vector2` means a subclass calling `from_string` gets an instance of the subclass.
- A **static method** is a plain function stored inside the class's namespace. It gets neither `self` nor `cls`. Use it rarely, only when the function clearly belongs with the class.
- The quotes in `-> "Vector2"` are needed because the class doesn't exist yet while its body is running.

You've probably used class methods already without noticing: `dict.fromkeys(...)` and `Path.home()` are both class methods.

## 8. Inheritance vs composition

**Inheritance** creates a class that extends another ("is a"):

```python
class Animal:
    def __init__(self, name: str) -> None:
        self.name = name

    def speak(self) -> str:
        return "..."


class Cat(Animal):
    def __init__(self, name: str, indoor: bool) -> None:
        super().__init__(name)   # let Animal set up its part
        self.indoor = indoor

    def speak(self) -> str:      # override the parent's method
        return f"{self.name} says meow"
```

```pycon
>>> c = Cat("Tom", indoor=True)
>>> c.speak(), isinstance(c, Animal)
('Tom says meow', True)
```

**Composition** builds an object out of other objects ("has a"): a `Trainer` has a model and an optimizer, a `Dataset` has a tokenizer. Most of the time composition is simpler and more flexible, because each part can be swapped or tested on its own. Use inheritance when the subclass truly is a specialised version of the parent and can be used anywhere the parent is expected.

## Cheat sheet

| Idea | Code |
|---|---|
| Define | `class Name:` with `def __init__(self, ...)` |
| Create | `obj = Name(...)` |
| Method call | `obj.method(x)` means `Name.method(obj, x)` |
| Per-object data | `self.x = ...` inside `__init__` |
| Shared constant | class attribute `LIMIT = 10` |
| Developer display | `def __repr__(self) -> str` |
| Computed or validated attribute | `@property` (plus `@x.setter`) |
| Alternative constructor | `@classmethod def from_x(cls, ...)` |
| Subclass | `class B(A):` with `super().__init__(...)` |

## Common mistakes

- Forgetting `self` as the first parameter, then getting "takes 1 positional argument but 2 were given".
- Mutable class attributes (`items = []`) shared by accident.
- Creating attributes outside `__init__`.
- Writing `get_x`/`set_x` methods instead of a plain attribute or a property.
- Deep inheritance trees where composition would do.

## Check yourself

1. `obj.method(5)` raises `TypeError: method() takes 1 positional argument but 2 were given`. What's wrong with the definition?
2. Why does assigning `a.species = "wolf"` not change `b.species`, while `self.items.append(...)` in `Basket` affects every basket?
3. When should you turn an attribute into a property?

<details>
<summary>Answers</summary>

1. The method was defined without `self`. Python passes the object as the first argument, so the call actually sends two arguments: `obj` and `5`.
2. Assignment to `a.species` creates a new entry in `a.__dict__`. `append` doesn't assign; it finds the one list stored on the class and modifies it.
3. When reading or writing it needs logic: validation that protects an invariant, or a value computed from other attributes. Until then, a plain attribute is better.

</details>

## Problem set 7

Work in `psets/pset07/`.

### Problem 1: temperature (`temperature.py`)

```py
class Temperature: ...
```

- `Temperature(36.6)` stores degrees Celsius.
- `celsius` is a property with a setter. Values below absolute zero (-273.15 °C) raise `ValueError`, whether given to the constructor or assigned later.
- `fahrenheit` and `kelvin` are properties with getters **and** setters. Setting `t.fahrenheit = 212` changes the stored temperature to 100 °C. Validation happens in one place only.
- Class methods `from_fahrenheit(f)` and `from_kelvin(k)`.
- `__repr__` returns `Temperature(celsius=36.6)`; `__str__` returns `36.6 °C`.
- A method `warmer_than(other: "Temperature") -> bool`.

Write `test_temperature.py` covering conversions (with `pytest.approx`), the setters, both invalid paths, and the two string forms.

### Problem 2: a pure-Python Matrix (`matrix.py`)

This class starts the Matrix thread. In Lecture 9 you'll race it against NumPy, and in Lecture 19 you'll give it real operators like `A @ B`.

```py
class Matrix: ...
```

**Construction and data**

- `Matrix(rows)` takes a list of lists of numbers. Raise `ValueError` if it's empty, if any row is empty, or if rows have different lengths.
- Store **your own copy** of the data, so that changing the caller's lists afterwards doesn't change the matrix. Lecture 8 explains exactly why this matters.
- `shape` is a read-only property returning `(n_rows, n_cols)`.

**Alternative constructors** (class methods)

- `Matrix.zeros(n_rows, n_cols)`
- `Matrix.identity(n)`
- `Matrix.from_string("1 2; 3 4")`: rows separated by `;`, numbers by spaces. Numbers become floats.

**Methods** (each returns a **new** Matrix and leaves the original unchanged)

- `transpose()`
- `matmul(other)`: raise `ValueError` if the shapes don't fit, with both shapes in the message, for example `cannot multiply (2, 3) by (2, 3)`
- `scale(k)`: multiply every entry by `k`

**Access**

- `get(i, j)`, `row(i)` (returns a new list) and `col(j)` (returns a new list)
- `equals(other, tol=1e-9) -> bool`: same shape and every pair of entries within `tol`. (Lecture 19 replaces this with `==`.)

**Display**

- `__repr__` returns `Matrix([[1, 2], [3, 4]])`
- `__str__` returns the rows on separate lines. Each column is right-aligned to the width of its own widest entry, and entries are separated by one space:

```text
[ 1   2]
[10 200]
```

**Tests** (`test_matrix.py`), at least:

- the shape of a 2×3 matrix, and each invalid constructor input
- `A.matmul(Matrix.identity(n)).equals(A)`
- `A.transpose().transpose().equals(A)`
- the identity (AB)ᵀ = BᵀAᵀ on a 2×3 and a 3×2 matrix
- a shape mismatch raises `ValueError` with both shapes in the message
- modifying the list you passed in doesn't change the matrix
- `from_string` and `__repr__` round-trip: `repr(Matrix.from_string("1 2; 3 4"))` is `Matrix([[1.0, 2.0], [3.0, 4.0]])`

**Hint for `matmul`:** entry `(i, j)` of the result is the dot product of row `i` of the left matrix with column `j` of the right one. Write it with the methods you already have before worrying about speed.

### Submit

```bash
$ uv run pytest psets/pset07 -v
$ git add psets/pset07
$ git commit -m "Solve pset 7: Temperature and Matrix classes"
```

Done when:

- [ ] All tests pass
- [ ] No method mutates the matrix it was called on
- [ ] Invalid states are impossible: every path that sets data validates it
- [ ] Both classes have a `__repr__` that looks like the code to recreate the object
