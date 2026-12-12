# Lecture 15: Comprehensions, unpacking and collections

> Unit 5 · about 1.5 hours · Builds on: Lectures 3, 6, 8 · Used in: everything from here on (this is everyday Python)

## Why this matters

Unit 5 is about writing Python the way experienced developers do. This lecture covers the everyday toolkit: comprehensions instead of append loops, unpacking instead of indexing, and the `collections` module instead of hand-built counting and grouping code. These idioms make code shorter, faster and easier to read, and you'll see them on every page of every library you read. The problem set uses them to build a small statistical language model, the bigram model, the simplest ancestor of today's language models.

## Today

| Part | Time |
|---|---|
| 1-2: Comprehensions and generator expressions | 15 min |
| 3: Unpacking | 10 min |
| 4-6: `Counter`, `defaultdict`, `deque`, `namedtuple`, `heapq`, `bisect`, sorting | 15 min |
| 7: What each structure costs | 5 min |
| Problem set | 45 min |

## 1. Comprehensions

A list comprehension builds a list from another iterable in one expression:

```pycon
>>> nums = [3, 8, 1, 6, 4]
>>> [n * n for n in nums if n % 2 == 0]
[64, 36, 16]
```

Read it as "n squared, for each n in nums, if n is even". It's equivalent to:

```py
result = []
for n in nums:
    if n % 2 == 0:
        result.append(n * n)
```

The comprehension is shorter, states the intent (building a list) up front, and runs faster because Python uses a specialised instruction instead of looking up and calling `.append` every iteration.

The same syntax builds dicts and sets:

```pycon
>>> {w: len(w) for w in ["numpy", "pandas", "torch"]}
{'numpy': 5, 'pandas': 6, 'torch': 5}
>>> {len(w) for w in ["numpy", "pandas", "torch"]}
{5, 6}
```

### Nested loops read left to right

```pycon
>>> grid = [[1, 2], [3, 4], [5, 6]]
>>> [x for row in grid for x in row]
[1, 2, 3, 4, 5, 6]
>>> [[row[i] for row in grid] for i in range(2)]
[[1, 3, 5], [2, 4, 6]]
```

The `for` clauses appear in the same order as nested loops would: `for row in grid` is the outer loop. The second example is a comprehension *inside* a comprehension, which builds a list of lists (here, the transpose).

### Filter vs choose

```pycon
>>> ["even" if n % 2 == 0 else "odd" for n in nums]
['odd', 'even', 'odd', 'even', 'even']
```

An `if` **at the end** filters items out. An `if ... else` **at the start** chooses a value for every item. They're different features that happen to share a keyword.

### When not to use a comprehension

- When the loop's purpose is a side effect (printing, writing files). Comprehensions are for building collections.
- When it needs more than two `for` clauses or a complex condition. A plain loop or a helper function is clearer.

Comprehension variables don't leak out: after `[i for i in range(3)]`, the name `i` doesn't exist outside it.

## 2. Generator expressions

Replace the square brackets with parentheses and you get a **generator expression**: it produces items one at a time, on demand, without building a list.

```pycon
>>> sum(n * n for n in nums)
126
>>> squares = (n * n for n in nums)
>>> next(squares), next(squares)
(9, 64)
>>> list(squares)
[1, 36, 16]
>>> list(squares)
[]
```

- When a generator expression is the only argument to a function, you can drop its extra parentheses: `sum(n * n for n in nums)`.
- It's **lazy**: values are computed only when asked for. `sum`, `any`, `max` and `"".join` consume it one item at a time, so even a billion-item computation uses almost no memory.
- It's **one-shot**: once consumed, it's empty. The second `list(squares)` returns `[]`.

Use a list comprehension when you need the list itself (to index it, loop over it twice, or check its length). Use a generator expression when you only feed the values into a function. Lecture 17 explains how generators work underneath.

## 3. Unpacking

```pycon
>>> first, *middle, last = [1, 2, 3, 4, 5]
>>> first, middle, last
(1, [2, 3, 4], 5)
>>> a, b = 1, 2
>>> a, b = b, a
>>> a, b
(2, 1)
>>> (x, y), label = (0.5, 1.5), "cat"
>>> x, label
(0.5, 'cat')
```

- Any iterable can be unpacked into names, as long as the counts match. A **starred** name collects the rest as a list.
- `a, b = b, a` swaps without a temporary variable: the right side builds a tuple first, then unpacks it.
- Unpacking can be nested to match nested data.
- In loops, unpack directly: `for name, score in pairs:` instead of `pair[0]` and `pair[1]`.

### Unpacking to build collections

```pycon
>>> defaults = {"lr": 0.01, "epochs": 10}
>>> overrides = {"epochs": 50}
>>> {**defaults, **overrides}
{'lr': 0.01, 'epochs': 50}
>>> defaults | overrides
{'lr': 0.01, 'epochs': 50}
>>> [*range(3), *"ab"]
[0, 1, 2, 'a', 'b']
```

`**` spreads a dict's items, `*` spreads any iterable's items. When keys repeat, the **later** value wins, which makes "defaults, then overrides" a one-liner. `a | b` is the operator form (Python 3.9+). Lecture 16 covers `*` and `**` in function calls.

## 4. The `collections` module

### `Counter`: counting things

```pycon
>>> from collections import Counter, defaultdict, deque, namedtuple
>>> words = "the cat and the hat and the bat".split()
>>> counts = Counter(words)
>>> counts.most_common(2)
[('the', 3), ('and', 2)]
>>> counts["dog"]
0
>>> counts + Counter(["dog", "the"])
Counter({'the': 4, 'and': 2, 'cat': 1, 'hat': 1, 'bat': 1, 'dog': 1})
```

A `Counter` is a dict subclass that maps items to counts. Missing items count as 0 instead of raising `KeyError`. `most_common(k)` returns the top `k`. Counters can be added and subtracted, and `.update(more_items)` adds more counts.

### `defaultdict`: grouping without `if key not in d`

```pycon
>>> by_length = defaultdict(list)
>>> for w in ["ai", "ml", "gpu", "cuda"]:
...     by_length[len(w)].append(w)
...
>>> dict(by_length)
{2: ['ai', 'ml'], 3: ['gpu'], 4: ['cuda']}
```

A `defaultdict` calls the function you give it (`list`, `int`, `set`) to create a value the first time a missing key is accessed. Note that you pass the function `list` itself, not `list()`: it needs a way to make a **new** empty list for each key, which avoids the shared-list bug from Lecture 8.

### `deque`: fast at both ends, with an optional size limit

```pycon
>>> recent = deque(maxlen=3)
>>> for loss in [0.9, 0.7, 0.6, 0.55, 0.52]:
...     recent.append(loss)
...
>>> recent
deque([0.6, 0.55, 0.52], maxlen=3)
```

A `deque` ("deck", double-ended queue) adds and removes items at both ends in constant time. A list is slow at the front: `lst.pop(0)` shifts every other element. With `maxlen`, old items fall off automatically, which gives you a sliding window, such as "the last 100 losses" for a smoothed training curve, for free.

### `namedtuple`: a tuple with field names

```pycon
>>> Point = namedtuple("Point", ["x", "y"])
>>> p = Point(3, 4)
>>> p.x, p[1], p
(3, 4, Point(x=3, y=4))
```

A lightweight, immutable record that still unpacks and indexes like a tuple. Lecture 20 covers dataclasses, which are usually the better choice for records with more behaviour.

## 5. `heapq` and `bisect`

```pycon
>>> import heapq
>>> scores = {"ada": 91, "alan": 78, "grace": 95, "ken": 55}
>>> heapq.nlargest(2, scores.items(), key=lambda kv: kv[1])
[('grace', 95), ('ada', 91)]
>>> heap = []
>>> for x in [5, 1, 4]:
...     heapq.heappush(heap, x)
...
>>> heapq.heappop(heap)
1
```

`heapq` keeps a plain list arranged as a **min-heap**: the smallest item is always at index 0, and pushing or popping costs `O(log n)`. `nlargest(k, ...)` finds the top `k` without sorting everything, which matters when `k` is small and the data is large.

```pycon
>>> import bisect
>>> cutoffs = [60, 70, 80, 90]
>>> grades = "FDCBA"
>>> [grades[bisect.bisect_right(cutoffs, s)] for s in [55, 60, 89, 90]]
['F', 'D', 'B', 'A']
```

`bisect` does binary search on a **sorted** list. `bisect_right(cutoffs, s)` returns how many cutoffs are less than or equal to `s`, which is exactly the index of the grade. Compare this with the `if`/`elif` chain you wrote in pset 5.

## 6. Sorting with keys

```pycon
>>> from operator import itemgetter
>>> people = [("ada", 36), ("alan", 41), ("grace", 36)]
>>> sorted(people, key=itemgetter(1))
[('ada', 36), ('grace', 36), ('alan', 41)]
>>> sorted(people, key=lambda p: (-p[1], p[0]))
[('alan', 41), ('ada', 36), ('grace', 36)]
```

- `key` is a function applied to each item; items are sorted by its result. `itemgetter(1)` means "take element 1", like `lambda p: p[1]` but a little faster.
- Python's sort is **stable**: items with equal keys keep their original order (ada stays before grace).
- To sort by several criteria, return a tuple. Negate a number to reverse just that criterion.

## 7. What each structure costs

Here is what the common operations cost in Python. `n` is the number of items.

| Operation | `list` | `dict` / `set` | `deque` |
|---|---|---|---|
| index `x[i]` | O(1) | (key lookup) O(1) average | O(n) in the middle |
| append at the end | O(1) amortised | add O(1) average | O(1) |
| insert or remove at the front | **O(n)** | | O(1) |
| `item in x` | **O(n)** | O(1) average | O(n) |

The `in` row is the one from Lecture 3: `if item in some_list` inside a loop is the most common performance bug in Python. Convert the list to a `set` once and the loop goes from O(n²) to O(n).

## Cheat sheet

| Task | Idiom |
|---|---|
| Transform and filter | `[f(x) for x in xs if cond(x)]` |
| Build a dict | `{k: v for k, v in pairs}` |
| Invert a dict | `{v: k for k, v in d.items()}` |
| Flatten | `[x for row in rows for x in row]` |
| Feed a function lazily | `sum(x * x for x in xs)` |
| Head and tail | `first, *rest = xs` |
| Merge dicts | `defaults \| overrides` |
| Count | `Counter(items).most_common(k)` |
| Group | `d = defaultdict(list); d[key].append(x)` |
| Last N items | `deque(maxlen=N)` |
| Top k | `heapq.nlargest(k, items, key=...)` |
| Neighbours | `zip(xs, xs[1:])` |
| Membership in a loop | convert to a `set` first |

## Common mistakes

- `if x in big_list` inside a loop.
- `defaultdict(list())` instead of `defaultdict(list)`.
- Consuming a generator twice.
- Comprehensions with side effects, like `[print(x) for x in xs]`.
- `lst.pop(0)` in a loop instead of a `deque`.

## Read real code

`collections.Counter` is written in Python. Read `Counter.most_common` (`inspect.getsource(Counter.most_common)`). How does it get the top `k` without sorting everything, and what does it do when `k` is `None`? Which module from this lecture does it use?

## Check yourself

1. Rewrite `result = []; for w in words: if len(w) > 3: result.append(w.upper())` as one line.
2. What does `{k: v for k, v in [("a", 1), ("a", 2)]}` give?
3. Why is `defaultdict(list)` safe, when `dict.fromkeys(keys, [])` (from Lecture 8) isn't?

<details>
<summary>Answers</summary>

1. `result = [w.upper() for w in words if len(w) > 3]`.
2. `{'a': 2}`. The later value for a repeated key wins.
3. `defaultdict` calls `list()` to create a **new** list for each missing key. `fromkeys` puts the **same** list object under every key.

</details>

## Problem set 15

Work in `psets/pset15/`.

### Problem 1: idiom gym (`idioms.py`)

Each function below works, but is written with C habits. Copy them into `idioms.py` under a `# --- original ---` heading, then write an idiomatic version of each with the same name plus `_idiomatic`. Use comprehensions, unpacking, `zip`, `Counter`, `defaultdict`, `deque`, `heapq` or `sorted` with a key, whichever fits.

```python
def squares_of_evens(nums):
    out = []
    for i in range(len(nums)):
        if nums[i] % 2 == 0:
            out.append(nums[i] * nums[i])
    return out


def invert(d):
    out = {}
    for k in d.keys():
        out[d[k]] = k
    return out


def flatten(rows):
    out = []
    for row in rows:
        for x in row:
            out.append(x)
    return out


def word_counts(words):
    counts = {}
    for w in words:
        if w in counts:
            counts[w] = counts[w] + 1
        else:
            counts[w] = 1
    return counts


def group_by_first_letter(words):
    groups = {}
    for w in words:
        if w[0] not in groups:
            groups[w[0]] = []
        groups[w[0]].append(w)
    return groups


def top_three(scores):
    """scores is a dict of name -> score; return the 3 best (name, score) pairs."""
    items = list(scores.items())
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[j][1] > items[i][1]:
                items[i], items[j] = items[j], items[i]
    return items[:3]


def differences(xs):
    out = []
    for i in range(len(xs) - 1):
        out.append(xs[i + 1] - xs[i])
    return out


def last_n(stream, n):
    buffer = []
    for x in stream:
        buffer.append(x)
        if len(buffer) > n:
            buffer.pop(0)
    return buffer
```

In `test_idioms.py`, use `@pytest.mark.parametrize` to check that each idiomatic version returns the same result as the original on at least three inputs, including an empty one. (For `word_counts`, compare with `dict(...)`; for `last_n`, compare with `list(...)`. For `top_three`, use inputs whose scores are all different: the original's order for tied scores is arbitrary, so there's nothing to match.)

### Problem 2: a bigram language model (`bigram.py`)

A **bigram model** predicts the next word from the current word, using counts of which word followed which in a training text. It's the simplest language model, and it introduces the same steps GPT uses: tokenize, build a vocabulary, encode to ids, model what comes next, and sample.

Get a long public-domain text. *Alice's Adventures in Wonderland* from Project Gutenberg works well: download the plain-text version from <https://www.gutenberg.org/ebooks/11> and save it as `psets/pset15/alice.txt`. The file starts and ends with Project Gutenberg's license text; delete everything above the line beginning `*** START OF` and below the line beginning `*** END OF`, so only the story is left.

```py
def tokenize(text: str) -> list[str]: ...
def build_vocab(tokens: list[str], min_count: int = 1) -> tuple[dict[str, int], list[str]]: ...
def encode(tokens: list[str], stoi: dict[str, int]) -> list[int]: ...
def decode(ids: list[int], itos: list[str]) -> list[str]: ...
def bigram_counts(tokens: list[str]) -> dict[str, Counter]: ...
def generate(counts: dict[str, Counter], start: str, n_tokens: int, rng: random.Random) -> list[str]: ...
```

**Specification**

- `tokenize` lowercases the text and returns words and punctuation marks as tokens (the naive `\w+|[^\w\s]` pattern from Lecture 6 is fine here).
- `build_vocab` returns `(stoi, itos)`: `stoi` maps token to id, `itos` maps id to token (a list). Id 0 is the special token `"<unk>"`. The other tokens are those appearing at least `min_count` times, ordered by frequency (most common first), with ties broken alphabetically. Build `stoi` from `itos` with a dict comprehension.
- `encode` maps tokens to ids, using id 0 for unknown tokens. `decode` maps ids back.
- `bigram_counts` returns, for each token, a `Counter` of the tokens that followed it. One `defaultdict(Counter)` and one loop over `zip(tokens, tokens[1:])`.
- `generate` starts from `start` and repeatedly samples the next token in proportion to its count with `rng.choices(population, weights=...)`, returning `n_tokens` tokens including the start. If a token has no recorded successor, stop early.

`main()` prints:

1. the vocabulary size with `min_count=1` and with `min_count=5`
2. the 10 most common tokens and the 10 most common bigrams (pairs) with counts
3. three generated sequences of 25 tokens starting from `"alice"`, using `random.Random(seed)` for seeds 0, 1, 2, joined with spaces

**Tests** (`test_bigram.py`), using a tiny handmade text such as `"the cat sat. the cat ran. the dog sat."`:

- `bigram_counts(...)["the"]` is `Counter({"cat": 2, "dog": 1})`
- `build_vocab` puts `"<unk>"` at id 0, orders by frequency then alphabetically, and respects `min_count`
- `decode(encode(tokens, stoi), itos) == tokens` when every token is in the vocabulary, and unknown tokens become `"<unk>"`
- with a fixed seed, `generate` is reproducible, and every consecutive pair it produces appears in the training bigrams

In a comment at the top of `bigram.py`, answer: why does the generated text look locally plausible but make no sense over a whole sentence? What would a model need in order to do better? (This question is the reason transformers exist.)

### Read real code

Do the `Counter.most_common` reading and put your answer in `NOTES.md`.

### Submit

```bash
$ uv run pytest psets/pset15 -v
$ git add psets/pset15
$ git commit -m "Solve pset 15: idiom gym and bigram language model"
```

(Add `alice.txt` to Git only if you're comfortable committing a 150 KB text file; otherwise add `*.txt` under `psets/pset15/` to `.gitignore`.)

Done when:

- [ ] Every idiomatic version matches its original and contains no index-based loops
- [ ] The bigram model generates text, and the tests pass with fixed seeds
- [ ] You've answered why bigram text stops making sense
