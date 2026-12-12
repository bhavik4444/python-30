# Lecture 17: Iterators and generators

> Unit 5 · about 1.5 hours · Builds on: Lectures 15-16 · Used in: Lecture 18 (context managers are built on generators), data loading in every ML project

## Why this matters

A `for` loop works on lists, strings, dicts, files, `range`, `zip` and NumPy arrays. That's because all of them follow one small protocol. Understanding that protocol explains why a file can be read only once, why `zip` returns something you can't index, and how a PyTorch `DataLoader` feeds batches to a training loop without loading the whole dataset into memory. Generators let you write that kind of lazy, streaming code in a few lines.

## Today

| Part | Time |
|---|---|
| 1-2: The iteration protocol, iterables vs iterators | 10 min |
| 3-4: Generator functions and how `yield` pauses | 15 min |
| 5: Lazy pipelines and memory | 10 min |
| 6: `itertools` | 10 min |
| Problem set | 45 min |

## 1. What a `for` loop really does

```pycon
>>> nums = [10, 20, 30]
>>> it = iter(nums)
>>> next(it), next(it), next(it)
(10, 20, 30)
>>> next(it)
Traceback (most recent call last):
  ...
StopIteration
```

`for x in nums:` is shorthand for:

```py
it = iter(nums)            # ask the object for an iterator
while True:
    try:
        x = next(it)       # ask the iterator for the next item
    except StopIteration:  # the iterator signals that it's finished
        break
    ...                    # the loop body
```

Two roles:

- An **iterable** is anything you can call `iter()` on: lists, strings, dicts, files, `range`. It has an `__iter__` method that returns an iterator.
- An **iterator** produces items one at a time through `next()`, and raises `StopIteration` when it runs out. It has `__next__`, and also `__iter__` returning itself, so iterators can be used in `for` loops too.

## 2. Iterables can restart; iterators can't

```pycon
>>> it = iter(nums)
>>> iter(it) is it
True
>>> iter(nums) is iter(nums)
False
>>> pairs = zip([1, 2], "ab")
>>> list(pairs), list(pairs)
([(1, 'a'), (2, 'b')], [])
```

A list hands out a **fresh** iterator every time you loop over it, so you can loop over it again. An iterator is **one-shot**: once it has produced its items, it's empty. `zip`, `map`, `enumerate`, `filter`, generator expressions and open files are all iterators. That's why a second loop over the same file prints nothing: the file's position is already at the end.

## 3. Writing an iterator by hand

```python
class Countdown:
    """Iterate from start down to 1."""

    def __init__(self, start: int) -> None:
        self.current = start

    def __iter__(self) -> "Countdown":
        return self

    def __next__(self) -> int:
        if self.current <= 0:
            raise StopIteration
        value = self.current
        self.current -= 1
        return value
```

```pycon
>>> list(Countdown(3))
[3, 2, 1]
```

It works, but you have to store the state in attributes and remember where you are between calls yourself. Generators do all of that for you.

## 4. Generator functions

A function containing `yield` is a **generator function**. Calling it doesn't run its body. It returns a **generator object**, which is an iterator:

```python
def countdown(start: int):
    while start > 0:
        yield start
        start -= 1
```

```pycon
>>> gen = countdown(3)
>>> gen
<generator object countdown at 0x...>
>>> next(gen)
3
>>> list(gen)
[2, 1]
```

The same behaviour as `Countdown`, in four lines. Watch the execution order:

```python
def noisy():
    print("start")
    yield 1
    print("between")
    yield 2
    print("end")
```

```pycon
>>> g = noisy()
>>> next(g)
start
1
>>> next(g)
between
2
>>> next(g, "done")
end
'done'
```

- Nothing runs when you call `noisy()`.
- Each `next()` runs the body **until the next `yield`**, hands out that value, and **pauses** there. All local variables and the current position are frozen inside the generator object.
- The next `next()` resumes right after the `yield`.
- When the function ends, the generator raises `StopIteration`. (`next(g, default)` returns the default instead of raising.)

That paused state is the key idea: a generator is a function that can stop in the middle and continue later, keeping its local variables.

### `yield from`: delegate to another iterable

```python
def flatten(nested):
    for item in nested:
        if isinstance(item, list):
            yield from flatten(item)
        else:
            yield item
```

```pycon
>>> list(flatten([1, [2, [3, 4]], 5]))
[1, 2, 3, 4, 5]
```

`yield from it` yields every item of `it` in turn, which makes recursive generators short.

## 5. Lazy pipelines

Generators connect into **pipelines** where each stage pulls one item at a time from the previous stage:

```python
def read_numbers(lines):
    for line in lines:
        line = line.strip()
        if line and not line.startswith("#"):
            yield float(line)


def running_total(values):
    total = 0.0
    for v in values:
        total += v
        yield total
```

```pycon
>>> raw = ["1.5", "# comment", "", "2.5", "4"]
>>> list(running_total(read_numbers(raw)))
[1.5, 4.0, 8.0]
```

Pass an open file instead of `raw`, and the pipeline processes a 50 GB file while holding one line in memory at a time. No stage ever builds a full list.

```pycon
>>> import sys
>>> big_list = [x * x for x in range(1_000_000)]
>>> big_gen = (x * x for x in range(1_000_000))
>>> sys.getsizeof(big_list) > 8_000_000, sys.getsizeof(big_gen) < 500
(True, True)
```

The list stores a million results (and the list object alone takes over 8 MB, before counting the int objects). The generator stores only its paused state.

**Where you'll see this in ML:** a data loader is a generator-like object that yields one batch at a time, reading and preprocessing samples on demand. Training loops are `for batch in loader:`, and the dataset never has to fit in memory.

### One-shot gotchas

```pycon
>>> squares = (x * x for x in range(5))
>>> 9 in squares
True
>>> list(squares)
[16]
```

`in` consumed items until it found 9. Generators also have no `len()` and can't be indexed. If you need to go over the data twice or know its size, convert it with `list(...)` once, or create a new generator.

## 6. `itertools`: building blocks for iteration

```pycon
>>> from itertools import accumulate, batched, chain, combinations, count, cycle, groupby, islice, pairwise, product
>>> list(islice(count(start=10, step=5), 4))
[10, 15, 20, 25]
>>> list(chain([1, 2], (3,), "ab"))
[1, 2, 3, 'a', 'b']
>>> list(islice(cycle("AB"), 5))
['A', 'B', 'A', 'B', 'A']
>>> list(product([0, 1], repeat=2))
[(0, 0), (0, 1), (1, 0), (1, 1)]
>>> list(combinations("abc", 2))
[('a', 'b'), ('a', 'c'), ('b', 'c')]
>>> list(accumulate([1, 2, 3, 4]))
[1, 3, 6, 10]
>>> list(pairwise([1, 4, 9, 16]))
[(1, 4), (4, 9), (9, 16)]
>>> list(batched(range(7), 3))
[(0, 1, 2), (3, 4, 5), (6,)]
```

| Tool | Does |
|---|---|
| `count`, `cycle`, `repeat` | infinite streams; always pair with `islice` or a `break` |
| `islice(it, n)` | the first `n` items of any iterator (slicing for iterators) |
| `chain(a, b)`, `chain.from_iterable(xs)` | one iterator after another |
| `product`, `combinations`, `permutations` | combinatorics, e.g. hyperparameter grids |
| `accumulate` | running totals (or running max with `func=max`) |
| `pairwise` | neighbouring pairs |
| `batched(it, n)` | chunks of size `n` (Python 3.12+) |
| `groupby(it, key)` | runs of consecutive items with the same key |

`groupby` groups only **consecutive** items, so sort by the same key first:

```pycon
>>> words = ["apple", "avocado", "banana", "blueberry", "cherry"]
>>> [(letter, list(group)) for letter, group in groupby(words, key=lambda w: w[0])]
[('a', ['apple', 'avocado']), ('b', ['banana', 'blueberry']), ('c', ['cherry'])]
```

`product` is how you write a hyperparameter grid search without nested loops: `for lr, batch_size in product([0.1, 0.01], [32, 64]):`.

## Cheat sheet

| Goal | Code |
|---|---|
| Step through any iterable | `it = iter(x)`, `next(it)` |
| Next item or a default | `next(it, None)` |
| Generator function | a `def` containing `yield` |
| Delegate | `yield from other` |
| First n items | `itertools.islice(it, n)` |
| Chunks | `itertools.batched(it, n)` |
| Neighbours | `itertools.pairwise(it)` |
| Grid of combinations | `itertools.product(a, b)` |
| Materialise once | `items = list(gen)` |

## Common mistakes

- Looping over the same generator or file twice and getting nothing the second time.
- Calling `len()` on a generator.
- Forgetting that calling a generator function runs nothing until you iterate.
- `groupby` on unsorted data.
- Infinite iterators without `islice` or a `break`.

## Read real code

`csv.DictReader` is an iterator class written in Python. Read it with `inspect.getsource(csv.DictReader)`. Find its `__iter__` and `__next__` methods. Where does it read the header row, and how does `__next__` turn each raw row into a dict? Later, **after** you've written your own `chunks` in the problem set (not before, or you'll have read the answer), compare it with the "roughly equivalent" Python code for `itertools.batched` in the official documentation (docs.python.org, the `itertools` page).

## Check yourself

1. Why does `for line in f:` print nothing the second time you run it over the same open file?
2. What does `gen = countdown(5)` execute?
3. You need the number of items a generator produces, and then the items. What do you do?

<details>
<summary>Answers</summary>

1. A file object is an iterator. The first loop moved its position to the end, so the second loop immediately gets `StopIteration`. Reopen the file or call `f.seek(0)`.
2. Nothing in the function body. It creates a generator object; the body starts running on the first `next()`.
3. Materialise it once, `items = list(gen)`, then use `len(items)` and loop over `items`.

</details>

## Problem set 17

Work in `psets/pset17/`. The type hints `Iterator[X]` ("produces X values when you call `next`", the return type of every generator function) and `Iterable[X]` ("anything you can loop over") come from `collections.abc`: `from collections.abc import Iterable, Iterator`. Lecture 20 covers these hints properly.

### Problem 1: a minibatch generator (`batching.py`)

Training with minibatches means splitting the data into small random groups and updating the model after each group. Write the generator every training loop needs:

```py
def minibatches(
    X: np.ndarray,
    y: np.ndarray,
    batch_size: int,
    *,
    shuffle: bool = True,
    drop_last: bool = False,
    rng: np.random.Generator | None = None,
) -> Iterator[tuple[np.ndarray, np.ndarray]]: ...

def epochs(X, y, batch_size: int, n_epochs: int, *, rng: np.random.Generator) -> Iterator[tuple[int, int, np.ndarray, np.ndarray]]: ...
```

- `minibatches` yields `(X_batch, y_batch)` pairs that cover every sample exactly once. With `shuffle=True`, it uses a fresh permutation from `rng` (create `np.random.default_rng()` if none is given). The last batch may be smaller, unless `drop_last=True`, which skips it.
- Raise `ValueError` if `X` and `y` have different lengths or `batch_size < 1`. Note that a generator's body doesn't run until the first `next()`, so think about when your error should appear. (One clean answer: validate in a normal function that then returns a generator.)
- `epochs` yields `(epoch, batch_index, X_batch, y_batch)` for `n_epochs` passes, reshuffling every epoch. Use `yield from` or a loop over `minibatches`.

Tests (`test_batching.py`):

- the concatenated `y` batches from one epoch, sorted, equal sorted `y` (every sample appears exactly once)
- batch shapes are correct, including the smaller last batch and `drop_last=True`
- `shuffle=False` preserves the original order
- with the same seed, two runs give identical batches; two consecutive epochs give different orders
- invalid inputs raise `ValueError` at the moment you call `minibatches(...)`

### Problem 2: a streaming token counter (`stream.py`)

```py
def read_lines(path: Path) -> Iterator[str]: ...
def tokens(lines: Iterable[str]) -> Iterator[str]: ...
def count_tokens_streaming(path: Path) -> Counter: ...
def count_tokens_eager(path: Path) -> Counter: ...
```

- `read_lines` opens the file with `encoding="utf-8"` and yields lines one at a time. The file must be closed when the generator finishes (put the `with` inside the generator).
- `tokens` yields lowercase tokens from each line using `re.finditer` with the naive `\w+|[^\w\s]` pattern, without building a list of a line's tokens.
- `count_tokens_streaming` connects the pipeline into a `Counter`.
- `count_tokens_eager` does the same thing the memory-hungry way: `read()` the whole file, tokenize with `findall`, then count.

In `main()`, build a big test file by writing `alice.txt` from pset 15 fifty times into `big.txt` next to the script (about 7 MB). Build both paths from `Path(__file__)`, as in Lecture 14. Measure the **peak memory** of each counting function with `tracemalloc`:

```py
import tracemalloc

tracemalloc.start()
result = count_tokens_streaming(path)
_, peak = tracemalloc.get_traced_memory()
tracemalloc.stop()
```

Check that both functions give the same counts, and write the two peak-memory numbers in `NOTES.md` with a sentence explaining the difference. Don't commit `big.txt`: add `psets/pset17/big.txt` to `.gitignore`.

### Problem 3: windows and chunks (`windows.py`)

```py
def ngrams(iterable: Iterable, n: int) -> Iterator[tuple]: ...
def chunks(iterable: Iterable, size: int) -> Iterator[tuple]: ...
```

(Lecture 20 shows how to say "a tuple of whatever type the input contains" in a type hint.)

- `ngrams` yields every window of `n` consecutive items, using a `deque(maxlen=n)`: `ngrams("abcd", 2)` gives `('a', 'b')`, `('b', 'c')`, `('c', 'd')`. It must work on **infinite** iterables: `list(islice(ngrams(count(), 3), 2))` gives `[(0, 1, 2), (1, 2, 3)]`.
- `chunks` yields consecutive tuples of `size` items, the last one possibly shorter, without using `itertools.batched`. Test that it matches `batched` on several inputs.
- Both must accept any iterable (lists, strings, generators, files), not just sequences, so you can't use slicing or `len()`.

### Read real code

Do the `csv.DictReader` reading. In `NOTES.md`, answer: is a `DictReader` an iterator or just an iterable? How can you tell from its code?

### Submit

```bash
$ uv run pytest psets/pset17 -v
$ git add psets/pset17
$ git commit -m "Solve pset 17: minibatches, streaming counter, windows"
```

Done when:

- [ ] `minibatches` passes every test, including errors raised at call time
- [ ] The streaming counter's peak memory is measured and explained
- [ ] `ngrams` and `chunks` work on infinite iterators
