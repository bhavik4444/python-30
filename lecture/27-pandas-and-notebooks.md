# Lecture 27: pandas and notebooks

> Unit 7 · about 1.5 hours · Builds on: Lectures 5, 8, 10, 12, 14 · Used in: Lectures 28-30 and nearly every data project

## Why this matters

Real datasets arrive as tables with names, mixed types and holes: strings next to numbers, missing values, categories that need encoding. NumPy is built for uniform numeric arrays; **pandas** is built for these messy labelled tables. The workflow in almost every ML project is: load and clean with pandas, then convert to NumPy arrays for the model. This lecture also covers Jupyter notebooks, where most data exploration happens, and the habits that keep them from turning into a mess.

Set up: `uv add pandas` and `uv add --dev ipykernel`. You'll use pandas 3, which changed some old behaviour; this lecture teaches the current rules.

## Today

| Part | Time |
|---|---|
| 1-2: Series, DataFrames, index alignment | 10 min |
| 3-4: Loading, inspecting, selecting | 10 min |
| 5-6: Missing data, `groupby` | 10 min |
| 7: Copy-on-write and method chaining | 5 min |
| 8: From DataFrame to NumPy | 5 min |
| 9: Notebooks done right | 5 min |
| Problem set | 45 min |

## 1. Series and DataFrames

```python
import io

import numpy as np
import pandas as pd

CSV = """species,island,bill_length_mm,body_mass_g,sex
Adelie,Torgersen,39.1,3750,MALE
Adelie,Torgersen,,,
Gentoo,Biscoe,47.5,5200,FEMALE
Chinstrap,Dream,49.0,3800,MALE
Gentoo,Biscoe,50.0,5550,MALE
"""

df = pd.read_csv(io.StringIO(CSV))
```

```pycon
>>> df
     species     island  bill_length_mm  body_mass_g     sex
0     Adelie  Torgersen            39.1       3750.0    MALE
1     Adelie  Torgersen             NaN          NaN     NaN
2     Gentoo     Biscoe            47.5       5200.0  FEMALE
3  Chinstrap      Dream            49.0       3800.0    MALE
4     Gentoo     Biscoe            50.0       5550.0    MALE
>>> df.dtypes
species               str
island                str
bill_length_mm    float64
body_mass_g       float64
sex                   str
dtype: object
```

(`io.StringIO` makes a string behave like a file, so these examples need no download. Normally you pass a path or URL to `pd.read_csv`.)

- A **DataFrame** is a table: named columns, each with its own dtype, sharing one **index** (the row labels on the left).
- Each column is a **Series**: a 1D array of values plus the index.
- Text columns have the dtype `str` in pandas 3. Empty fields became `NaN` (Lecture 10), which is also why `body_mass_g` became `float64` even though the values look like integers: NaN is a float.

```pycon
>>> mass = df["body_mass_g"]
>>> type(mass).__name__, mass.index.tolist()
('Series', [0, 1, 2, 3, 4])
>>> mass.to_numpy()
array([3750.,   nan, 5200., 3800., 5550.])
```

Underneath, a numeric column is a NumPy array. Everything from Unit 4 (vectorization, masks, reductions) applies.

## 2. The big difference from NumPy: labels align

```pycon
>>> a = pd.Series([1, 2, 3], index=["x", "y", "z"])
>>> b = pd.Series([10, 20, 30], index=["z", "y", "x"])
>>> a + b
x    31
y    22
z    13
dtype: int64
```

pandas matches values by **label**, not by position. NumPy would add element 0 to element 0; pandas adds `"x"` to `"x"`. This protects you when rows are in different orders, but it surprises people when two Series have different indexes and the result fills with NaN. When you want positional arithmetic, convert with `.to_numpy()`.

## 3. Loading and inspecting

| Code | Tells you |
|---|---|
| `pd.read_csv(path_or_url)` | loads a CSV (also `read_json`, `read_parquet`, `read_excel`) |
| `df.head()`, `df.tail()` | the first and last rows |
| `df.shape` | `(rows, columns)` |
| `df.info()` | column names, dtypes, non-null counts, memory |
| `df.describe()` | count, mean, std, min, quartiles, max for numeric columns |
| `df["col"].value_counts()` | how often each value appears |
| `df.isna().sum()` | missing values per column |

Run these five or six lines first on **any** new dataset, before doing anything else.

```pycon
>>> df["species"].value_counts()
species
Adelie       2
Gentoo       2
Chinstrap    1
Name: count, dtype: int64
```

## 4. Selecting rows and columns

```pycon
>>> df.loc[df["body_mass_g"] > 4000, ["species", "body_mass_g"]]
  species  body_mass_g
2  Gentoo       5200.0
4  Gentoo       5550.0
>>> df.iloc[0, :2].tolist()
['Adelie', 'Torgersen']
>>> df[(df["species"] == "Gentoo") & (df["sex"] == "MALE")].index.tolist()
[4]
```

| Code | Selects |
|---|---|
| `df["col"]` | one column as a Series |
| `df[["a", "b"]]` | several columns as a DataFrame (note the inner list) |
| `df[mask]` | rows where a boolean Series is true |
| `df.loc[rows, cols]` | by **label**: index labels, a boolean mask, column names |
| `df.iloc[rows, cols]` | by **position**: integers and slices, like NumPy |

Combining conditions works exactly as in NumPy (Lecture 10): `&`, `|`, `~`, with parentheses. The `.str` accessor applies string methods to a whole column: `df["sex"].str.lower()`, `df["name"].str.contains("ada")`.

## 5. Missing data

```pycon
>>> df.isna().sum()
species           0
island            0
bill_length_mm    1
body_mass_g       1
sex               1
dtype: int64
>>> df.dropna(subset=["body_mass_g"]).shape
(4, 5)
```

| Choice | Code | When |
|---|---|---|
| drop rows | `df.dropna(subset=[...])` | few rows affected, and they're missing what you need |
| fill with a constant | `df["sex"].fillna("unknown")` | "missing" is itself informative |
| fill with a statistic | `df["x"].fillna(df["x"].mean())` | numeric data, randomly missing |
| fill per group | `groupby(...).transform("mean")` (next section) | groups differ a lot |

Whatever you choose, decide deliberately and write it down: filling changes the data your model learns from.

## 6. `groupby`: split, apply, combine

```pycon
>>> df.groupby("species")["body_mass_g"].mean()
species
Adelie       3750.0
Chinstrap    3800.0
Gentoo       5375.0
Name: body_mass_g, dtype: float64
>>> df.groupby("species").agg(n=("body_mass_g", "count"), heaviest=("body_mass_g", "max"))
           n  heaviest
species
Adelie     1    3750.0
Chinstrap  1    3800.0
Gentoo     2    5550.0
```

`groupby` **splits** the rows into groups by a key, **applies** a function to each group, and **combines** the results into one table. With `agg`, each output column is named and computed separately: `name=(column, function)`. Group by several keys with a list: `df.groupby(["species", "sex"])`. Note that `count` counts non-missing values, while `size` counts rows.

`transform` returns a result with the **same shape as the input**, one value per original row, which makes "fill each missing value with its group's mean" one line:

```pycon
>>> filled = df["body_mass_g"].fillna(df.groupby("species")["body_mass_g"].transform("mean"))
>>> filled.tolist()
[3750.0, 3750.0, 5200.0, 3800.0, 5550.0]
```

## 7. Copy-on-write and method chaining

In pandas 3, **every selection behaves like a copy**. Modifying a selected piece never changes the original DataFrame. This is "copy-on-write": pandas only copies data when you actually modify something, so it stays fast.

```pycon
>>> gentoo = df[df["species"] == "Gentoo"]
>>> gentoo.loc[:, "body_mass_g"] = 0
>>> df["body_mass_g"].tolist()
[3750.0, nan, 5200.0, 3800.0, 5550.0]
>>> fixed = df.copy()
>>> fixed.loc[fixed["species"] == "Gentoo", "body_mass_g"] = 5000.0
>>> fixed["body_mass_g"].tolist()
[3750.0, nan, 5000.0, 3800.0, 5000.0]
```

To change a DataFrame, select **and** assign in one `.loc[...]` call on that DataFrame, as in the last example (done on a copy here, so `df` stays the same for the rest of the lecture). **Chained assignment**, `df[mask]["col"] = value`, never works in pandas 3: the first step makes a temporary copy, the assignment changes that copy, and pandas warns with `ChainedAssignmentError`. It's the same trap as chained NumPy indexing (Lecture 10). (Older pandas versions sometimes did change the original here, so you'll see this pattern in old tutorials.)

### Method chaining

Since operations return new objects, a whole cleaning pipeline can be one readable expression:

```pycon
>>> (
...     df.dropna(subset=["body_mass_g"])
...     .assign(mass_kg=lambda d: d["body_mass_g"] / 1000)
...     .sort_values("mass_kg", ascending=False)
...     .head(2)[["species", "mass_kg"]]
... )
  species  mass_kg
4  Gentoo     5.55
2  Gentoo     5.20
```

`assign` adds or replaces columns and returns a new DataFrame; a `lambda d: ...` receives the DataFrame at that point in the chain. Each line is one step, and you can comment out a step to debug.

## 8. From DataFrame to NumPy for ML

Models need numbers. Two conversions cover most cases:

- **Categorical features** become one 0/1 column per category (**one-hot encoding**, Lecture 11), with `pd.get_dummies`.
- **Labels** become integer codes with `pd.factorize`.

```pycon
>>> clean = df.dropna()
>>> encoded = pd.get_dummies(clean, columns=["island"], dtype=float)
>>> encoded.columns.tolist()
['species', 'bill_length_mm', 'body_mass_g', 'sex', 'island_Biscoe', 'island_Dream', 'island_Torgersen']
>>> X = encoded.drop(columns=["species", "sex"]).to_numpy()
>>> X.shape, X.dtype
((4, 5), dtype('float64'))
>>> codes, names = pd.factorize(clean["species"], sort=True)
>>> codes, names.tolist()
(array([0, 2, 1, 2]), ['Adelie', 'Chinstrap', 'Gentoo'])
```

`sort=True` makes the codes follow alphabetical order, so the mapping from code to class name is stable no matter which rows come first. Keep `names` (and the feature column names) next to your arrays: once you're in NumPy, the labels are gone.

## 9. Notebooks done right

Jupyter notebooks mix code, output, plots and text, which makes them ideal for **exploring** data and **explaining** results. In VS Code: create a `.ipynb` file, click *Select Kernel*, and choose your project's `.venv`.

The danger is **hidden state**. Cells can run in any order, and a variable defined in a cell you later deleted still exists in memory. A notebook can "work" for you and fail for everyone else.

Habits that prevent this:

- **Restart the kernel and run all cells** before you trust a result, and always before committing.
- **Keep reusable code in modules** (`python_30`) and import it. A notebook should mostly call functions, not define them. Tested functions in a package, explored in a notebook, is the professional split.
- While developing those modules, `%load_ext autoreload` and `%autoreload 2` in the first cell make the notebook pick up your edits without restarting.
- **Clear large outputs before committing.** Notebooks are JSON files, and embedded images and tables make diffs unreadable. (Tools like `nbstripout` can strip outputs automatically.)
- Notebooks for exploring and communicating; scripts and packages for anything that runs regularly or must be tested.

## Cheat sheet

| Task | Code |
|---|---|
| Load | `pd.read_csv(path_or_url)` |
| First look | `df.head()`, `df.info()`, `df.describe()`, `df.isna().sum()` |
| Filter rows and pick columns | `df.loc[mask, ["a", "b"]]` |
| By position | `df.iloc[:5, :3]` |
| Count categories | `df["col"].value_counts()` |
| Per-group statistics | `df.groupby("key").agg(name=("col", "mean"))` |
| Same shape, per group | `df.groupby("key")["col"].transform("mean")` |
| Modify the original | `df.loc[mask, "col"] = value` |
| New column in a chain | `.assign(new=lambda d: ...)` |
| One-hot encode | `pd.get_dummies(df, columns=[...], dtype=float)` |
| Labels to integers | `codes, names = pd.factorize(s, sort=True)` |
| To NumPy | `df[cols].to_numpy(dtype=float)` |

## Common mistakes

- Chained assignment `df[mask]["col"] = x` (does nothing in pandas 3).
- Forgetting that operations align on index labels.
- `df["a", "b"]` instead of `df[["a", "b"]]`.
- Filling missing values without thinking about what that does to the data.
- Notebooks that only work when cells run in a particular order.
- Comparing pandas' `std` (`ddof=1`) with NumPy's (`ddof=0`) and thinking one is wrong (Lecture 12).

## Read real code

`DataFrame.pipe` is a short method that lets you put your own functions into a method chain: `df.pipe(clean_names).pipe(add_features)`. Read its source (`inspect.getsource(pd.DataFrame.pipe)`) and follow it to the helper it calls. How does it handle a function that expects the DataFrame as a keyword argument instead of the first one?

## Check yourself

1. Why is `body_mass_g` a float column even though every value in the file is a whole number?
2. `df[df["x"] > 0]["y"] = 1` doesn't change `df`. Why, and what's the correct line?
3. What's the difference between `groupby(...).agg("mean")` and `groupby(...).transform("mean")`?

<details>
<summary>Answers</summary>

1. The column has a missing value, stored as NaN, and NaN is a float. An int64 column can't hold it.
2. The first indexing step returns a new object (copy-on-write), and the assignment changes that copy. Use `df.loc[df["x"] > 0, "y"] = 1`.
3. `agg` returns one row per group. `transform` returns one value per original row (each row gets its group's mean), so the result lines up with the original DataFrame.

</details>

## Problem set 27

Work in `psets/pset27/`. The dataset is the Palmer penguins data, 344 penguins of three species measured in Antarctica:

```py
URL = "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/penguins.csv"
```

Download it once to `psets/pset27/penguins.csv` (with `pd.read_csv(URL).to_csv(...)`, or your browser) so your work doesn't depend on the network.

### Problem 1: explore in a notebook (`penguins.ipynb`)

Answer each question in its own section: a Markdown cell with the question, then the code, then a one-sentence written answer. Use the inspection steps from section 3 first.

1. How many rows and columns are there, and what are the dtypes?
2. How many values are missing in each column, and how many rows have **any** missing value?
3. How many penguins of each species are there, and on which islands does each species live? (`pd.crosstab(df["species"], df["island"])`)
4. What's the mean body mass for each combination of species and sex? Show it as a small table with species as rows and sex as columns (`.unstack()`).
5. Which species has the longest flippers on average, and which penguin (species, island, mass) is the heaviest? (`idxmax`)
6. Fill the missing numeric measurements with their **species** mean using `transform`, and show that no numeric NaNs remain.
7. Two plots using Lecture 14's habits: bill length against flipper length, coloured by species with a legend; and overlaid histograms of body mass per species.

Before committing, **restart the kernel and run all cells**, and make sure the notebook runs top to bottom without errors.

Check your work: 344 rows; 2 rows are missing all measurements and 11 are missing `sex`; Gentoo penguins have the longest average flippers (about 217 mm); the heaviest penguin is a 6,300 g Gentoo from Biscoe.

### Problem 2: a tested loader (`src/python_30/data.py`)

Add to your package:

```py
def load_penguins(path: str | Path) -> tuple[np.ndarray, np.ndarray, list[str], list[str]]: ...
```

It returns `(X, y, feature_names, class_names)`:

- Rows missing any of the four numeric measurements (`bill_length_mm`, `bill_depth_mm`, `flipper_length_mm`, `body_mass_g`) are dropped.
- A missing `sex` becomes the category `"unknown"`.
- `island` and `sex` are one-hot encoded as float columns, after the four numeric columns, named the way `pd.get_dummies` names them (`island_Biscoe`, ..., `sex_unknown`), sorted alphabetically within each group. Note that `get_dummies` only creates columns for categories that actually appear, so the small CSV in your tests gives fewer columns than the full file; write the tests with that in mind. (Lecture 28's `OneHotEncoder` solves this properly.)
- `X` is a `float64` array with no NaNs; `y` holds integer species codes in alphabetical order (`Adelie` = 0, `Chinstrap` = 1, `Gentoo` = 2); `feature_names` lists the columns of `X` in order; `class_names` is `["Adelie", "Chinstrap", "Gentoo"]`.
- Write it as a method chain where it reads well.

On the full dataset you should get `X.shape == (342, 10)`.

Tests (in `tests/test_data.py`) use a **small CSV written to `tmp_path`**, never the network or the real file: shapes and dtypes; no NaNs; the label codes for a known species; the one-hot column names; a row with missing `sex` gets `sex_unknown == 1.0`; a row with a missing measurement is dropped.

In the notebook, add a final cell that calls `load_penguins` and prints the shapes, showing that the package function and your exploration agree.

### Read real code

Do the `DataFrame.pipe` reading and answer in `NOTES.md`.

### Submit

```bash
$ uv run pytest tests -v
$ git add psets/pset27 src tests
$ git commit -m "Solve pset 27: penguins exploration and tested loader"
```

Done when:

- [ ] The notebook runs top to bottom after a kernel restart, and answers all seven questions
- [ ] `load_penguins` returns `(342, 10)` features on the real data and is tested offline
- [ ] No chained assignment anywhere
