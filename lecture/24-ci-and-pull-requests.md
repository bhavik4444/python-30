# Lecture 24: CI and the pull-request workflow

> Unit 6 · about 1.5 hours · Builds on: Lectures 2, 22, 23 · Used in: Lecture 29-30 (the capstone runs on this workflow)

## Why this matters

Tests only protect you if they run. On a team, nobody can be trusted to remember to run every check before every merge, including you at 2 a.m. **Continuous integration (CI)** runs your linting, type checks and tests automatically on a fresh machine for every push and every pull request, and blocks merging when anything fails. Together with pull requests, code review, issues and versioned releases, this is the daily workflow of almost every software team, and it's what reviewers of your GitHub profile look for.

## Today

| Part | Time |
|---|---|
| 1-3: What CI is, a GitHub Actions workflow line by line | 20 min |
| 4: Protecting `main` | 5 min |
| 5-6: Issues, pull requests and code review | 10 min |
| 7: Versions, tags and releases | 10 min |
| Problem set | 45 min |

## 1. What CI does

On every push and pull request, GitHub starts a fresh virtual machine, checks out your code, installs exactly the locked dependencies, and runs your checks. The result appears as a green tick or red cross next to the commit and on the pull request.

Why a **fresh** machine matters: it has none of the files, packages or environment variables that happen to be on your computer. If CI passes, the project really works from a clean clone. "Works on my machine" stops being an argument.

## 2. GitHub Actions: the vocabulary

| Term | Meaning |
|---|---|
| **Workflow** | a YAML file in `.github/workflows/` describing an automated process |
| **Trigger** (`on:`) | which events start it: a push, a pull request, a schedule, a manual button |
| **Job** | a group of steps that runs on one fresh machine (a **runner**); jobs run in parallel |
| **Step** | one command (`run:`) or one reusable **action** (`uses:`) |
| **Action** | a packaged step someone published, like `actions/checkout` |
| **Matrix** | run the same job several times with different settings, such as Python versions |

## 3. The workflow, line by line

Create `.github/workflows/ci.yml`:

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:

jobs:
  check:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.12", "3.13"]
    steps:
      - uses: actions/checkout@v6

      - uses: astral-sh/setup-uv@v7
        with:
          python-version: ${{ matrix.python-version }}
          enable-cache: true

      - name: Install locked dependencies
        run: uv sync --locked

      - name: Lint
        run: uv run ruff check .

      - name: Check formatting
        run: uv run ruff format --check .

      - name: Type check
        run: uv run mypy src

      - name: Test
        run: uv run pytest --cov=python_30 --cov-branch -m "not slow"
```

- `on:` runs the workflow for pushes to `main` and for every pull request.
- `runs-on: ubuntu-latest` picks a Linux runner.
- The **matrix** creates two jobs, one per Python version, so you find out if your code breaks on the next Python release. `${{ ... }}` inserts a value from the workflow's context.
- `actions/checkout` clones your repository onto the runner. `astral-sh/setup-uv` installs uv and the requested Python, and caches downloaded packages between runs. Actions are pinned to a major version (`@v6`); check each action's README on GitHub for the current one.
- `uv sync --locked` installs exactly what's in `uv.lock`, and **fails** if `uv.lock` is out of date with `pyproject.toml`. That catches "I added a dependency but forgot to commit the lockfile".
- Every `run:` step must exit with code 0 (Lecture 4). Any non-zero exit fails the job, and the job's log shows which step failed and why.
- `ruff format --check` only reports; CI never changes code. Formatting is fixed locally, ideally by pre-commit before you even push.

Push the file, then open the **Actions** tab of your repository on GitHub to watch it run. Click into a failed step to read its log.

## 4. Protecting `main`

A CI result is only advice until GitHub enforces it. In your repository: **Settings → Rules → Rulesets** (or **Settings → Branches** for the older "branch protection rules"), create a rule for `main` that:

- **requires a pull request** before merging (no direct pushes to `main`)
- **requires status checks to pass**, choosing your CI jobs as required checks
- **blocks force pushes** (so history can't be rewritten, Lecture 2)

Now even you can't put broken code on `main`. That feels restrictive for a solo project, but it's exactly how team repos work, and it builds the habit.

## 5. Issues and pull requests

**Issues** track work: bugs, features, questions. A good bug report says what you did, what you expected, what happened instead, and the smallest code that reproduces it. Each issue gets a number.

**Linking:** writing `Closes #12` (or `Fixes #12`) in a pull request description makes GitHub close issue 12 automatically when the PR is merged, and links the two forever.

**A pull request template** pre-fills every new PR's description. Create `.github/pull_request_template.md`:

```markdown
## What this changes

## Why

## How I tested it

- [ ] Tests added or updated
- [ ] `uv run pytest` passes locally
- [ ] Docs or README updated if behaviour changed

Closes #
```

**Small pull requests** get reviewed faster and more carefully. One PR should do one thing. A 2,000-line PR gets "looks good to me"; a 100-line PR gets a real review.

## 6. Code review

What reviewers check, roughly in order of importance:

1. **Correctness:** does it do what it claims, including edge cases (empty input, `None`, huge values)?
2. **Tests:** is the new behaviour tested, and would the tests fail if the code were wrong?
3. **Design:** is the code in the right place? Is anything duplicated? Is the API easy to use correctly?
4. **Readability:** clear names, small functions, comments explaining *why* rather than *what*.
5. **Scope:** does the PR do one thing, or does it sneak in unrelated changes?

Style isn't on the list because Ruff handles it.

**When you're the author:** review your own diff in the *Files changed* tab before asking anyone, reply to every comment (with a fix or a reason), and don't take comments personally; the review is about the code. **When you're the reviewer:** ask questions rather than issuing orders ("What happens if `rows` is empty?"), and say what's good too.

### Commit message conventions

Many projects use **Conventional Commits**: a type prefix on each message, such as `feat: add TokenDataset.get_batch`, `fix: handle empty input in pretokenize`, `docs:`, `test:`, `refactor:`, `chore:`. It makes history scannable and lets tools generate changelogs. It's optional; consistency is what matters.

## 7. Versions, tags and releases

**Semantic versioning** (SemVer): `MAJOR.MINOR.PATCH`, the same scheme you read in Lecture 1, now from the author's side.

| Change | Bump | Example |
|---|---|---|
| Bug fix, no API change | PATCH | 0.1.0 → 0.1.1 |
| New feature, backwards compatible | MINOR | 0.1.1 → 0.2.0 |
| Breaking change | MAJOR | 0.2.0 → 1.0.0 |

Versions below `1.0.0` signal "the API may still change". The version lives in `pyproject.toml`; `uv version --bump minor` updates it for you.

A **tag** is a permanent, named pointer to one commit (unlike a branch, it never moves):

```bash
$ git tag -a v0.1.0 -m "First release of python_30"
$ git push origin v0.1.0
```

On GitHub, **Releases → Draft a new release**, choose the tag, and click *Generate release notes* to list the merged PRs since the last release. A `CHANGELOG.md` with a short, human-written section per version ("Added", "Changed", "Fixed") is the readable history of your project for users.

## Cheat sheet

| Task | How |
|---|---|
| CI workflow | `.github/workflows/ci.yml` |
| Reproducible install in CI | `uv sync --locked` |
| Format check without changing files | `uv run ruff format --check .` |
| Block bad merges | a ruleset on `main`: require PR and passing checks |
| Auto-close an issue | `Closes #12` in the PR description |
| PR template | `.github/pull_request_template.md` |
| Bump the version | `uv version --bump patch` |
| Release | `git tag -a v0.1.0 -m "..."`, `git push origin v0.1.0`, then a GitHub Release |

## Common mistakes

- CI that passes because it doesn't run the tests you think it runs. Read the log once.
- Forgetting to commit `uv.lock`, then CI fails at `uv sync --locked`.
- Required checks configured, but "require a pull request" off, so pushes to `main` skip it all.
- Giant PRs mixing a refactor, a feature and formatting changes.
- Moving or deleting tags after they're pushed.

## Read real code

Open the CI workflow of a project you use, for example the `.github/workflows/` folder of `pallets/flask`, `pydantic/pydantic` or `astral-sh/uv` on GitHub. Find: what triggers it, which Python versions and operating systems are in the matrix, which steps run, and one thing they do that your workflow doesn't. Write it in `NOTES.md`.

## Check yourself

1. Why does CI run `ruff format --check` instead of `ruff format`?
2. What does `uv sync --locked` protect against?
3. You fixed a bug without changing the API. The current version is 0.3.1. What's the next version?

<details>
<summary>Answers</summary>

1. CI must verify, never modify. If formatting is wrong, the job fails and the author fixes it locally, so the fix is part of the reviewed commit history.
2. A `uv.lock` that doesn't match `pyproject.toml`, which would mean CI (and other developers) install something different from what the author tested.
3. 0.3.2.

</details>

## Problem set 24

Work in your python-30 repository on GitHub.

### Part 1: CI

1. On a branch `add-ci`, add `.github/workflows/ci.yml` from the lecture, adjusted to your project. Push the branch and open a pull request.
2. Watch the workflow run in the **Actions** tab. If it fails, read the log, fix it on the branch, and push again until both Python versions pass.
3. Add a CI status badge to the top of `README.md`: copy the Markdown from the workflow page (the "..." menu, *Create status badge*).
4. Squash-merge the pull request.

### Part 2: protect `main`

Create a ruleset for `main` (Settings → Rules → Rulesets) requiring a pull request, requiring both CI jobs to pass, and blocking force pushes. Test it: try `git push` directly to `main` and confirm GitHub rejects it.

On GitHub's free plan, rulesets are enforced only on **public** repositories. If your python-30 repository is private, either make it public (Settings → General → Danger Zone) or create the ruleset anyway and note in `NOTES.md` that it isn't enforced.

### Part 3: a red build, on purpose

1. Open an issue describing a small improvement to the package, for example "`softmax` should also accept a single 1D vector of logits", or anything real you've noticed in your code.
2. On a branch, implement it, but first push a commit with a **failing test** (write the test before the code). Watch CI go red on the pull request, and notice the merge button is blocked.
3. Push the implementation, watch CI go green, and squash-merge with `Closes #N` in the description. Confirm the issue closed itself.

### Part 4: team files

Add, through a pull request:

- `.github/pull_request_template.md` (from the lecture, or your own version)
- `CHANGELOG.md` with a `## 0.1.0` section summarising what `python_30` contains
- a "Development" section in `README.md`: how to clone, `uv sync`, run tests, run Ruff, and install pre-commit

### Part 5: release v0.1.0

1. Make sure `main` is green and `pyproject.toml` says `version = "0.1.0"`.
2. Tag `v0.1.0`, push the tag, and create a GitHub Release with generated notes plus one paragraph of your own.

### Part 6: review

Open one of your merged pull requests from this problem set and review it as if a teammate had written it: leave at least three review comments on specific lines using the checklist from section 6 (even "this is good because ..." counts for one). Write what you'd do differently now in `NOTES.md`.

### Read real code

Do the CI workflow reading and write your findings in `NOTES.md`.

Done when:

- [ ] CI runs on every pull request for two Python versions and has a badge
- [ ] `main` can only change through a pull request with passing checks
- [ ] One issue was closed automatically by a merged PR
- [ ] Release v0.1.0 exists on GitHub
