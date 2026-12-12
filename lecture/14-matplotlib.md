# Lecture 14: Matplotlib: seeing your data

> Unit 4 · about 1.5 hours · Builds on: Lectures 9-13 · Used in: every later lecture that plots

## Why this matters

You can't debug what you can't see. A loss curve tells you instantly whether training works; a scatter plot shows whether classes are separable; a decision-boundary plot shows what your model actually learned. Most ML tutorials, courses and papers' code are full of Matplotlib. This lecture gives you the mental model behind it, so you can read any plotting code and write your own cleanly.

## Today

| Part | Time |
|---|---|
| 1-2: Two interfaces, Figure and Axes | 10 min |
| 3: The plots ML uses most | 15 min |
| 4: Decision regions with `meshgrid` and `contourf` | 10 min |
| 5-6: Subplot grids, saving, style habits | 5 min |
| Problem set | 50 min |

Setup: `uv add matplotlib`.

## 1. Two ways to use Matplotlib

Matplotlib has two interfaces, and most confusion comes from mixing them:

```py
import matplotlib.pyplot as plt

# 1. pyplot ("state machine"): functions act on an invisible "current" plot
plt.plot(x, y)
plt.title("Loss")
plt.show()

# 2. Object-oriented: you hold the objects and call their methods
fig, ax = plt.subplots()
ax.plot(x, y)
ax.set_title("Loss")
fig.savefig("loss.png")
```

The pyplot style is fine for a quick look in a notebook. For anything with more than one plot, or any function that draws something, use the **object-oriented** style: you always know which plot you're drawing on. This course uses it everywhere.

## 2. Figure and Axes

- A **Figure** is the whole canvas: the window or image file.
- An **Axes** (yes, singular) is one plot inside it, with its own x-axis, y-axis, title and data. A figure can contain many Axes.
- Everything drawn (lines, points, text) is an **Artist** attached to an Axes.

```python
import matplotlib.pyplot as plt
import numpy as np

x = np.linspace(0, 2 * np.pi, 100)
fig, ax = plt.subplots(figsize=(6, 4))
ax.plot(x, np.sin(x), label="sin")
ax.plot(x, np.cos(x), label="cos", linestyle="--")
ax.set(xlabel="x", ylabel="value", title="Two curves")
ax.legend()
fig.savefig("curves.png", dpi=150, bbox_inches="tight")
```

```pycon
>>> type(fig).__name__, type(ax).__name__
('Figure', 'Axes')
>>> len(ax.lines)
2
>>> plt.close(fig)
```

- `plt.subplots()` creates a figure and one Axes. `figsize` is in inches.
- `ax.set(...)` sets several properties at once. The long form is `ax.set_xlabel(...)`, `ax.set_title(...)`.
- `fig.savefig` writes an image. `bbox_inches="tight"` trims empty margins.
- `plt.close(fig)` frees the memory. Scripts that create many figures in a loop without closing them slowly fill up your RAM.
- In a script, `plt.show()` opens a window and waits. In a notebook, figures display automatically.

### Write plotting functions that take an Axes

The most useful habit in this lecture:

```python
def plot_curve(ax, x: np.ndarray, y: np.ndarray, title: str) -> None:
    ax.plot(x, y)
    ax.set(title=title, xlabel="x", ylabel="y")
```

A function that draws on an Axes you pass in, instead of creating its own figure, can be used in a single plot, in any panel of a grid, or in a test. Seaborn and pandas' plotting functions follow the same pattern with their `ax=` parameter.

## 3. The plots ML uses most

### Line plots: training curves

```py
fig, ax = plt.subplots()
ax.plot(train_loss, label="train")
ax.plot(val_loss, label="validation")
ax.set(xlabel="epoch", ylabel="loss", yscale="log")
ax.legend()
ax.grid(alpha=0.3)
```

A log scale on the y-axis shows the shape of a loss curve much better than a linear one, because losses often fall by orders of magnitude.

### Scatter plots: points coloured by class

```py
for label in np.unique(y):
    mask = y == label
    ax.scatter(X[mask, 0], X[mask, 1], s=15, alpha=0.7, label=f"class {label}")
ax.legend()
```

The loop runs over the handful of **classes**, not over points: each call draws all of one class's points at once. That's what gives each class its own legend entry. Passing `c=y` to a single `scatter` call also colours points by class, but gives no automatic legend.

### Histograms: distributions

```py
ax.hist(before, bins=40, alpha=0.5, density=True, label="before")
ax.hist(after, bins=40, alpha=0.5, density=True, label="after")
```

`density=True` scales each histogram so its area is 1, which lets you compare distributions with different numbers of points. `alpha` makes overlapping bars see-through.

### Images and matrices: `imshow`

```py
im = ax.imshow(confusion, cmap="Blues")
fig.colorbar(im, ax=ax)
for i in range(n_classes):
    for j in range(n_classes):
        ax.text(j, i, confusion[i, j], ha="center", va="center")
```

`imshow` draws a 2D array as a grid of coloured cells: images, confusion matrices, attention maps, weight matrices. Row 0 is drawn at the **top**, like a matrix. For a grayscale image, pass `cmap="gray", vmin=0, vmax=255` so the colours map to the real brightness range. (The double loop above writes one label per cell; there are only `n_classes²` cells, so that's fine.)

## 4. Decision regions

To see what a classifier learned, predict on a dense grid of points covering the plot and colour each grid cell by its predicted class.

`np.meshgrid` builds the grid:

```pycon
>>> xs = np.linspace(0, 1, 3)
>>> ys = np.linspace(0, 2, 2)
>>> xx, yy = np.meshgrid(xs, ys)
>>> xx
array([[0. , 0.5, 1. ],
       [0. , 0.5, 1. ]])
>>> yy
array([[0., 0., 0.],
       [2., 2., 2.]])
>>> np.column_stack([xx.ravel(), yy.ravel()]).shape
(6, 2)
```

`xx[i, j]` and `yy[i, j]` are the coordinates of grid point `(i, j)`. Flattening both and stacking them as columns gives an `(n_points, 2)` array that any classifier can take as input. Predict, then reshape the predictions back to the grid's shape:

```python
def predict_quadrant(points: np.ndarray) -> np.ndarray:
    """A toy 'classifier': which quadrant is each point in?"""
    return (points[:, 0] > 0).astype(int) + 2 * (points[:, 1] > 0)


xx, yy = np.meshgrid(np.linspace(-3, 3, 200), np.linspace(-3, 3, 200))
grid = np.column_stack([xx.ravel(), yy.ravel()])
Z = predict_quadrant(grid).reshape(xx.shape)

fig, ax = plt.subplots()
ax.contourf(xx, yy, Z, levels=[-0.5, 0.5, 1.5, 2.5, 3.5], alpha=0.3)
ax.set(xlabel="feature 1", ylabel="feature 2", title="Decision regions")
plt.close(fig)
```

`contourf` fills the regions between contour levels. With integer class predictions, levels halfway between the classes give one colour per class. Draw the data points on top with `scatter` afterwards.

## 5. Grids of plots

```pycon
>>> fig, axes = plt.subplots(2, 3, figsize=(12, 7))
>>> axes.shape
(2, 3)
>>> plt.close(fig)
```

With several rows and columns, `axes` is a NumPy array of Axes objects: `axes[0, 1]` is the first row, second column. To loop over all of them, use `axes.flat`. Options worth knowing:

- `layout="constrained"` (an argument to `plt.subplots`) spaces the panels so labels don't overlap.
- `sharex=True` / `sharey=True` makes panels use the same axis range.
- `fig.suptitle("...")` sets a title for the whole figure.

## 6. Habits for plots people can read

- Every axis has a label, with units where they exist.
- Every plot with more than one series has a legend.
- The title says what the plot shows, not "Plot 1".
- Use transparency (`alpha`) when points or bars overlap.
- Save with `dpi=150` or more for anything you'll share.

## Cheat sheet

| Task | Code |
|---|---|
| One plot | `fig, ax = plt.subplots(figsize=(6, 4))` |
| Grid | `fig, axes = plt.subplots(2, 2, layout="constrained")` |
| Line | `ax.plot(x, y, label="...")` |
| Points | `ax.scatter(x, y, s=10, alpha=0.6)` |
| Histogram | `ax.hist(v, bins=30, density=True, alpha=0.5)` |
| Image or matrix | `im = ax.imshow(M, cmap="Blues")`, then `fig.colorbar(im, ax=ax)` |
| Filled regions | `ax.contourf(xx, yy, Z, alpha=0.3)` |
| Labels and title | `ax.set(xlabel=..., ylabel=..., title=...)` |
| Log scale | `ax.set_yscale("log")` |
| Legend, grid | `ax.legend()`, `ax.grid(alpha=0.3)` |
| Save and free | `fig.savefig("out.png", dpi=150, bbox_inches="tight")`, `plt.close(fig)` |

## Common mistakes

- Mixing `plt.title(...)` with `ax.plot(...)`, and the title ends up on a different panel.
- Forgetting `plt.close(fig)` in loops.
- `imshow` on a uint8 image without `vmin=0, vmax=255`, so the contrast is stretched.
- Passing grid predictions to `contourf` without reshaping them back to the grid's shape.
- Plots without axis labels.

## Read real code

`pyplot` is a thin layer over the object-oriented interface, and its source shows exactly how. Open it (`import inspect; print(inspect.getsourcefile(plt.plot))`, or Ctrl+click `plot` in VS Code) and read the functions `plot`, `title`, `gca` and `gcf`. What does `plt.title("Loss")` actually call? Where does the "current" figure come from, and what happens when there isn't one yet?

## Check yourself

1. You call `plt.subplots(3, 2)`. How do you get the plot in the bottom-right corner?
2. Why should a plotting function take `ax` as a parameter?
3. `Z = model.predict(grid)` has shape `(40000,)` and `xx` has shape `(200, 200)`. What must you do before calling `contourf`?

<details>
<summary>Answers</summary>

1. `axes[2, 1]`, or `axes[-1, -1]`.
2. So the caller decides where it's drawn: a single figure, any panel in a grid, or a test. A function that creates its own figure can only ever make that one figure.
3. Reshape it: `Z.reshape(xx.shape)`.

</details>

## Problem set 14: an ML dashboard

Work in `psets/pset14/`. You'll build one figure that summarises your work from psets 10-13.

```text
psets/pset14/
├── dashboard.py
├── test_dashboard.py
└── dashboard.png       (generated)
```

For panels that need code from earlier psets, copy the functions you need into `dashboard.py` (or a helper file next to it) for now. Lecture 22 removes this duplication by turning your code into a package. Load the `.npy` files that pset 13 saved with `np.load` (Lecture 13), using paths built from the script's own location so it works from any folder: `Path(__file__).parent.parent / "pset13" / "loss_history.npy"`.

### Panel functions

Write one function per panel. Each takes an `ax` as its first parameter, draws on it, and returns nothing. Use only the object-oriented interface; the only `plt.` calls allowed are `plt.subplots` and `plt.close`.

```py
def plot_loss(ax, loss_history: np.ndarray) -> None: ...
def plot_decision_regions(ax, X_train, y_train, X_test, y_test, k: int) -> None: ...
def plot_projection(ax, Z: np.ndarray, labels: np.ndarray) -> None: ...
def plot_before_after(ax, before: np.ndarray, after: np.ndarray, name: str) -> None: ...
```

1. **`plot_loss`**: the gradient descent loss history from pset 13, log-scaled y-axis, labelled axes, and a title that includes the final loss value.
2. **`plot_decision_regions`**: the kNN decision regions from pset 11 for the given `k` (predict on a 300×300 grid covering the data with a small margin), the training points on top coloured by class, and the test points drawn with a different marker. Put the test accuracy in the title.
3. **`plot_projection`**: the 2D PCA projection from pset 13, coloured by class, with a legend.
4. **`plot_before_after`**: overlaid density histograms of one sensor column from pset 10, before and after `clip_outliers` (drop NaNs first with a mask).

### The figure

`main()` creates a 2×2 grid with `layout="constrained"` and `figsize=(12, 10)`, calls the four functions, adds a figure title, saves `dashboard.png` next to the script at `dpi=150`, and closes the figure. Open the image and look at it critically: could someone who's never seen your code understand each panel?

### Tests (`test_dashboard.py`)

Plotting can be tested too. At the top of the test file, select the non-interactive backend so no windows open:

```py
import matplotlib

matplotlib.use("Agg")
```

Then, for each panel function, create a figure with `plt.subplots()`, call the function on small fake data, and assert something about what was drawn. For example, `plot_loss` adds exactly one line and sets the y-scale to `"log"` (`ax.get_yscale()`), and `plot_projection` creates one legend entry per class (`len(ax.get_legend().get_texts())`). Close each figure at the end of its test.

### Going further

Add a fifth function, `plot_confusion(ax, cm, class_names)`, that draws a confusion matrix (from your pset 12 `confusion_matrix`) with `imshow`, a count written in every cell, and class names as tick labels.

### Read real code

Do the pyplot reading above. In `NOTES.md`, answer its questions, then predict which panel gets the title in this snippet, run it to check, and explain in two sentences:

```py
fig, axes = plt.subplots(2, 2)
plt.title("Loss")
```

### Submit

```bash
$ uv run pytest psets/pset14 -v
$ git add psets/pset14
$ git commit -m "Solve pset 14: ML dashboard"
```

Done when:

- [ ] `dashboard.png` shows four labelled panels
- [ ] Every panel function takes an `ax` and creates no figures
- [ ] The tests run without opening any windows
