# Lecture 5: Testing and files

> Unit 2 · about 1.5 hours · Builds on: Lectures 3-4 · Used in: every later problem set; deepened in Lecture 23

## Why this matters

Up to now you've checked your code by running it and looking at the output. That stops scaling the day you change one function and silently break three others. Automated tests check everything in a second, every time. They also force the habit from Lecture 4: logic in pure functions, because pure functions are easy to test.

The second half covers files, because almost every real program reads data from disk: datasets, configs, logs, model checkpoints.

## Today

| Part | Time |
|---|---|
| 1-4: pytest, what to test, parametrize, errors, floats | 20 min |
| 5-8: Files, `pathlib`, CSV, JSON, testing with temporary files | 20 min |
| Problem set | 50 min |

## 1. Your first pytest test

pytest finds files named `test_*.py`, runs every function in them whose name starts with `test_`, and reports which ones fail. A test is a function that uses plain `assert`.

```py
# psets/pset05/celsius.py
def to_celsius(fahrenheit: float) -> float:
    return (fahrenheit - 32) * 5 / 9
```

```py
# psets/pset05/test_celsius.py
from celsius import to_celsius


def test_freezing_point():
    assert to_celsius(32) == 0


def test_body_temperature():
    assert round(to_celsius(98.6), 1) == 37.0
```

```bash
$ uv run pytest psets/pset05                 # run the tests in one folder
$ uv run pytest psets/pset05 -v              # one line per test
$ uv run pytest psets/pset05 -x              # stop at the first failure
$ uv run pytest psets/pset05 -k freezing     # only tests whose name contains "freezing"
$ uv run pytest psets/pset05 --lf            # rerun only the tests that failed last time
```

When an assert fails, pytest rewrites it to show you the actual values:

```text
>       assert to_celsius(212) == 99
E       assert 100.0 == 99
E        +  where 100.0 = to_celsius(212)
```

You don't need special methods like `assertEqual`. Plain `assert` with a comparison is enough.

**How the import works:** when a test file is in a folder without an `__init__.py`, pytest adds that folder to the front of `sys.path` and imports the test file by its bare name, `test_celsius`. That's why `from celsius import to_celsius` finds the module next to it.

This has a consequence you need to know before you have twenty pset folders. Python caches every imported module by name in `sys.modules` (Lecture 4). If one pytest run collects `psets/pset07/test_matrix.py` and `psets/pset19/test_matrix_ops.py`, and both do `from matrix import Matrix`, the first `matrix.py` imported wins, and the second folder's tests silently run against the wrong code. Two test files with the same name in different folders are worse: pytest stops with an "import file mismatch" error.

The rule for this course: **test one pset folder at a time**, `uv run pytest psets/pset05`. You can list several folders in one command when their file names don't overlap. Lecture 22 turns your shared code into a package, which removes the problem for good.

## 2. What to test

A test suite should answer: "if someone breaks this function, will a test fail?" For every function, test:

1. **Normal cases**: a few typical inputs.
2. **Edge cases**: empty input, zero, one element, the exact boundary values, very large values.
3. **Error cases**: inputs that should raise, and that they raise the right exception.

Structure each test as **arrange, act, assert**: set up the input, call the function once, check the result. One behaviour per test, and a name that says which behaviour: `test_empty_list_raises` beats `test_3`.

## 3. Many cases, one test: `parametrize`

Writing ten nearly identical test functions is tedious. `parametrize` runs one test function once per row of data:

```py
import pytest
from celsius import to_celsius


@pytest.mark.parametrize(
    ("fahrenheit", "expected"),
    [
        (32, 0),
        (212, 100),
        (-40, -40),
    ],
)
def test_known_points(fahrenheit, expected):
    assert to_celsius(fahrenheit) == expected
```

pytest reports each row as a separate test, so you see exactly which case failed. The `@` line above the function is a **decorator**: it modifies the function below it. Lecture 18 explains how decorators work. For now, read it as "run this test once per row".

## 4. Testing errors and floats

**Errors.** `pytest.raises` passes only if the code inside raises that exception:

```py
def test_negative_size_raises():
    with pytest.raises(ValueError, match="negative"):
        human_size(-1)
```

`match` is a regular expression searched in the error message (Lecture 6), so `"negative"` passes if that word appears anywhere in the message.

**Floats.** Never compare computed floats with `==`. Use `pytest.approx`:

```pycon
>>> import pytest
>>> 0.1 + 0.2 == pytest.approx(0.3)
True
>>> [0.1 + 0.2, 0.7] == pytest.approx([0.3, 0.7])
True
```

By default it allows a relative error of one millionth. Pass `abs=1e-9` or `rel=1e-3` to change the tolerance.

## 5. Text files

```python
from pathlib import Path

path = Path("notes.txt")
path.write_text("first line\nsecond line\n", encoding="utf-8")

with open(path, encoding="utf-8") as f:
    for line in f:                     # a file is iterable, one line at a time
        print(line.rstrip("\n"))
```

Four things to know:

- **Always pass `encoding="utf-8"`.** Without it, Python uses your operating system's default encoding, which differs between Linux and Windows. Code that works on your computer then breaks on a teammate's.
- **`with` closes the file for you**, even if an exception happens inside the block. An unclosed file can lose buffered writes. Lecture 18 shows how `with` works underneath.
- **Iterating over a file reads one line at a time**, so you can process a 10 GB log without loading it into memory. Each line keeps its trailing `"\n"`.
- **Modes:** `"r"` read (default), `"w"` write (erases the file first), `"a"` append, `"x"` create (fails if the file exists), and add `"b"` for bytes (`"rb"`) for images and other binary data.

## 6. `pathlib`: paths as objects

`pathlib.Path` replaces string juggling with path objects:

```pycon
>>> from pathlib import Path
>>> p = Path("data") / "raw" / "scores.csv"
>>> p
PosixPath('data/raw/scores.csv')
>>> p.name, p.stem, p.suffix
('scores.csv', 'scores', '.csv')
>>> p.parent
PosixPath('data/raw')
>>> p.with_suffix(".json")
PosixPath('data/raw/scores.json')
```

| Task | Code |
|---|---|
| Join paths | `Path("data") / "file.csv"` |
| Exists? | `p.exists()`, `p.is_file()`, `p.is_dir()` |
| Read or write a whole file | `p.read_text(encoding="utf-8")`, `p.write_text(s, encoding="utf-8")` |
| Make folders | `p.mkdir(parents=True, exist_ok=True)` |
| Find files | `Path("data").glob("*.csv")`, `.rglob("*.csv")` for subfolders too |
| The folder this script is in | `Path(__file__).parent` |

**A classic bug:** a relative path like `Path("scores.csv")` is relative to the **current working directory** (where you ran the command), not to the script's folder. Run your script from the repo root and it looks for `python-30/scores.csv`. To find a file next to your script no matter where you run it from, use `Path(__file__).parent / "scores.csv"`.

## 7. CSV and JSON

### CSV

```python
import csv
from pathlib import Path

Path("people.csv").write_text("name,age\nada,36\nalan,41\n", encoding="utf-8")

with open("people.csv", encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
```

```pycon
>>> rows
[{'name': 'ada', 'age': '36'}, {'name': 'alan', 'age': '41'}]
```

- `DictReader` uses the header row as keys and gives one dict per row.
- **Every value is a string.** `'36'`, not `36`. Convert, and validate, yourself.
- Open CSV files with `newline=""`. The csv module handles line endings itself, including newlines inside quoted fields, and Python's own newline translation would interfere.

Writing:

```python
with open("out.csv", "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["name", "total"])
    writer.writeheader()
    writer.writerow({"name": "ada", "total": 91.7})
```

### JSON

JSON is the standard format for configs, API responses and reports.

```pycon
>>> import json
>>> text = json.dumps({"model": "knn", "k": 5, "scaled": True, "notes": None})
>>> text
'{"model": "knn", "k": 5, "scaled": true, "notes": null}'
>>> json.loads(text)["scaled"]
True
>>> json.loads('{"1": "a"}')
{'1': 'a'}
```

| JSON | Python |
|---|---|
| object `{}` | `dict` (keys are always strings) |
| array `[]` | `list` |
| string | `str` |
| number | `int` or `float` |
| `true` / `false` / `null` | `True` / `False` / `None` |

`json.dumps`/`json.loads` work with strings. `json.dump(obj, f, indent=2)` and `json.load(f)` work with open files. `indent=2` makes the output readable for humans.

## 8. Testing code that reads and writes files

Tests shouldn't write into your real folders. pytest gives any test that asks for it a fresh temporary folder: name a parameter `tmp_path`, and pytest passes in a `Path` to an empty directory that it cleans up later.

```py
def test_roundtrip(tmp_path):
    path = tmp_path / "report.json"
    save_report({"average": 80.5}, path)
    assert json.loads(path.read_text(encoding="utf-8")) == {"average": 80.5}
```

This "ask for it by parameter name" mechanism is called a **fixture**. Lecture 23 shows how to write your own.

## Cheat sheet

| Task | Code |
|---|---|
| Run tests | `uv run pytest psets/pset05 -v` |
| Many cases | `@pytest.mark.parametrize(("x", "expected"), [...])` |
| Expect an error | `with pytest.raises(ValueError, match="word"):` |
| Compare floats | `result == pytest.approx(expected)` |
| Temporary folder in a test | a `tmp_path` parameter |
| Read lines | `with open(p, encoding="utf-8") as f: for line in f:` |
| File next to the script | `Path(__file__).parent / "data.csv"` |
| CSV rows as dicts | `csv.DictReader(f)` (values are strings) |
| Pretty JSON to a file | `json.dump(obj, f, indent=2)` |

## Common mistakes

- Opening files without `encoding="utf-8"`.
- Forgetting that CSV values are strings, then "adding" `"36" + "41"`.
- Relative paths that only work from one folder.
- Tests that depend on each other or on the order they run in.
- Testing only the happy path.

## Check yourself

1. Why do two `test_utils.py` files in different pset folders cause trouble when you run `uv run pytest psets`?
2. You open `scores.csv` with a relative path and get `FileNotFoundError`, but the file is right next to your script. What happened?
3. What does `json.loads('{"x": 1}')["x"] + 1` return? And `json.loads('{"1": 2}')[1]`?

<details>
<summary>Answers</summary>

1. pytest inserts each test file's folder into `sys.path` and imports the file by its bare name, `test_utils`. The second file has the same module name as the first, already imported module, so pytest reports an import file mismatch. Test one pset folder at a time.
2. Relative paths resolve from the current working directory, which is wherever you ran the command (probably the repo root), not the script's folder. Use `Path(__file__).parent / "scores.csv"`.
3. `2`: JSON numbers become Python ints. The second raises `KeyError: 1`, because JSON keys are always strings: the key is `"1"`, not `1`.

</details>

## Problem set 5

Work in `psets/pset05/`.

### Problem 1: gradebook (`gradebook.py` and `test_gradebook.py`)

Save this as `psets/pset05/students.csv`:

```text
name,homework,midterm,final
Ada,95,88,92
Alan,78,85,80
Grace,88,91,95
Linus,60,55,70
Margaret,100,97,99
Dennis,72,68,74
Barbara,85,79,90
Ken,59,62,48
```

Write these functions:

```py
def load_scores(path: Path) -> list[dict]: ...
def weighted_total(row: dict, weights: dict[str, float]) -> float: ...
def letter_grade(total: float) -> str: ...
def build_report(rows: list[dict], weights: dict[str, float]) -> dict: ...
def save_report(report: dict, path: Path) -> None: ...
```

**Specification**

- `load_scores` reads the CSV with `csv.DictReader` and returns one dict per student with `name` as a string and each score as a float. If a score is missing, isn't a number, or is outside 0-100, raise `ValueError` naming the row number (the first student is row 2, because row 1 is the header) and the column.
- `weighted_total` multiplies each score by its weight and sums. If the weights don't add up to 1 (use `math.isclose`), raise `ValueError`.
- `letter_grade`: 90 and above is `A`, 80 and above `B`, 70 and above `C`, 60 and above `D`, below 60 `F`.
- `build_report` returns:

```json
{
  "students": [
    {"name": "Margaret", "total": 98.7, "grade": "A"},
    {"name": "Ada", "total": 91.7, "grade": "A"},
    {"name": "Grace", "total": 91.7, "grade": "A"}
  ],
  "class_average": 79.7,
  "grade_counts": {"A": 3, "B": 2, "C": 1, "D": 1, "F": 1}
}
```

(Only the first three students are shown above.) Totals are rounded to one decimal. Students are sorted by rounded total, highest first, and ties are broken alphabetically by name. `class_average` is the mean of the **unrounded** totals, rounded to one decimal. `grade_counts` always contains all five letters, even ones with a count of 0.

- `save_report` writes the report as JSON with `indent=2`.
- `main()`: `uv run python psets/pset05/gradebook.py psets/pset05/students.csv psets/pset05/report.json` builds the report with weights homework 0.3, midterm 0.3, final 0.4 and saves it. A missing input file or invalid data prints a one-line error to stderr and exits with code 1.

**Tests** in `test_gradebook.py`. At least:

- `letter_grade` at the boundaries, parametrized: `90 -> A`, `89.99 -> B`, `60 -> D`, `59.99 -> F`, and a few more
- `weighted_total` for Margaret compared with `pytest.approx(98.7)`. Then, in the REPL, compare `100 * 0.3 + 97 * 0.3 + 99 * 0.4` with `98.7`, and also `sum([100 * 0.3, 97 * 0.3, 99 * 0.4])`. The plain `+` version is off in the last digit, while `sum` (which uses a more accurate algorithm since Python 3.12) happens to land exactly. Whether `==` passes depends on how the code adds, which is exactly why tests compare floats with a tolerance.
- weights that add up to 0.9 raise `ValueError`
- a CSV with a non-numeric score, written to `tmp_path`, makes `load_scores` raise `ValueError` with the row number in the message
- `build_report` on the sample data gives the ordering and counts above (Ada before Grace)
- a save-then-load round trip through `tmp_path`

### Problem 2: test your past self

Add tests for your earlier problem sets, next to the code they test:

- `psets/pset03/test_sizes.py`: at least six parametrized cases for `human_size`, including `0`, `1023`, `1024` and `1048575`, plus the negative-input error
- `psets/pset03/test_rle.py`: parametrized round-trip tests (`decode(encode(s)) == s`) and the non-letter error
- `psets/pset04/test_dice.py`: every row of the `parse_dice` table, plus three invalid notations
- `psets/pset04/test_convert.py`: three conversions with `pytest.approx` and the unknown-unit error

If a test reveals a bug in your old code, fix the code and note it in the commit message. That's exactly what tests are for.

### Submit

```bash
$ uv run pytest psets/pset03 psets/pset04 psets/pset05 -v
$ git add psets
$ git commit -m "Solve pset 5: tested gradebook, tests for psets 3-4"
```

(These three folders share no file names, so one command is safe.)

Done when:

- [ ] The tests in `psets/pset03`, `psets/pset04` and `psets/pset05` pass
- [ ] `report.json` matches the specification
- [ ] Every error case in the specification has a test
- [ ] Every file is opened with `encoding="utf-8"` (and CSV files with `newline=""`)
