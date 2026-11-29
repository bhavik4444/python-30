# Session 1 — Project setup + how Git really works

> Part of my **Python 30-session study plan**.
> Goal for today: understand virtual environments and `uv`, then learn what Git actually is under the hood.

---

## Part A: Environments and `uv` (the short version)

### The problem

`import numpy` searches a list of folders (`sys.path`) and uses the **first** `numpy` it finds. If all your projects share one folder, they fight over versions.

### The fix: virtual environments

A virtual environment (`.venv`) is just a folder with its own Python link and its own package folder. Nothing magic happens — it only changes **where Python looks**.

### `uv` manages all of this for you

| Command | What it does |
|---------|--------------|
| `uv init` | Creates `pyproject.toml` (your project's ID card: name, Python version, dependencies) |
| `uv add numpy` | Installs numpy into `.venv` and records it in `pyproject.toml` + `uv.lock` |
| `uv add --dev pytest ruff` | Adds tools only *you* need, not users of your code |
| `uv run main.py` | Runs inside `.venv` (and fixes `.venv` first if it's out of date) |
| `uv sync` | Makes `.venv` exactly match the lockfile |

### `pyproject.toml` vs `uv.lock`

- **`pyproject.toml`** says what you *want* — e.g. "numpy 2.1 or newer".
- **`uv.lock`** records exactly what you *got* — numpy 2.1.3, plus every hidden dependency, with hashes.

**Commit both**, and anyone gets an identical setup with `uv sync`.
**Never commit `.venv`** — it can be rebuilt in a second.

> **Try it:** `rm -rf .venv && uv run main.py` — it rebuilds immediately.

### `.gitignore`

Just a list of things Git should never track. For now, this is all you need:

```gitignore
.venv/
__pycache__/
.env
```

---

## Part B: Git — what it actually is

### The one idea that explains everything

Git is a **database of snapshots** of your project folder. Each time you commit, Git takes a photo of every tracked file and stores it forever. History is a chain of these photos, each one pointing back to the one before it.

```text
C1 ◄── C2 ◄── C3      (each commit points to its parent)
                ▲
               main   (a branch = a sticky note on one commit)
                ▲
               HEAD   ("you are here")
```

### The three places your code lives

```text
 WORKING FOLDER          STAGING AREA            REPOSITORY (.git)
 the files you edit  →   the next snapshot   →   permanent history
                 git add              git commit
```

- **Working folder** — your normal files. Git watches them but doesn't save anything yet.
- **Staging area** (the "index") — a draft of your next commit. `git add` copies a file's *current* content into this draft.
- **Repository** — the `.git/` folder. Every commit ever made lives here.

#### Why does staging exist?

Say you fixed a bug **and** added a feature in the same sitting. Staging lets you put just the bug fix in the draft, commit it, then stage and commit the feature separately. Two clean commits, each with one purpose — which is what code reviewers want to see.

#### Key point: `git add` is a snapshot of *right now*

`git add` stages the file as it is at that moment. If you edit it again afterwards, the new edit is **not** staged. `git status` will show the file as both "staged" **and** "modified". That isn't a bug: the draft holds the old version, and your folder has a newer one.

---

### Under the hood: open `.git` yourself

Git stores three kinds of objects, each named by a **hash** (a 40-character fingerprint of its content):

| Object | What it holds | Analogy |
|--------|---------------|---------|
| **blob** | The content of one file | A page of text |
| **tree** | A folder: names → blobs/trees | A table of contents |
| **commit** | One tree + parent commit + author + message | A dated, signed photo |

Because the name *is* the fingerprint of the content, a file that hasn't changed across 100 commits is stored **once**. That's why Git is small and fast.

After your first commit, look inside:

```bash
cat .git/HEAD                    # → ref: refs/heads/main   (HEAD points to a branch)
cat .git/refs/heads/main         # → a3f9c21...             (the branch is just a hash in a text file!)
git cat-file -p HEAD             # the commit: tree hash, author, message
git cat-file -p HEAD^{tree}      # the tree: your filenames → blob hashes
git cat-file -p <a blob hash>    # the actual file content
```

> **The big insight:** a branch is a 41-byte text file holding one commit hash. Creating a branch copies nothing — it just writes a new sticky note. When you commit, Git moves the sticky note that `HEAD` is on forward to the new commit. That's the whole mechanism. Session 2 builds on this.

---

### Every command, and what it actually does

#### Setup (once)

```bash
git config --global user.name "Bhavik"          # stamped on every commit you make
git config --global user.email "you@mail.com"   # must match GitHub to link commits to you
git config --global init.defaultBranch main     # first branch is called main
git init                                        # creates the empty .git/ database
```

#### Looking (safe — changes nothing)

| Command | Shows |
|---------|-------|
| `git status` | What's changed, what's staged, which branch you're on. **Run it constantly.** |
| `git diff` | Changes in your folder not yet staged (folder vs draft) |
| `git diff --staged` | What's in the draft (draft vs last commit). **Check this before every commit.** |
| `git log --oneline --graph` | The chain of commits, one line each |
| `git show <hash>` | What one commit changed |

#### Saving

| Command | Does |
|---------|------|
| `git add file.py` | Copies the file's current content into the draft |
| `git add -p` | Goes through every change chunk by chunk and asks "stage this? y/n". This is how you split work into clean commits. |
| `git commit -m "Add numpy dependency"` | Turns the draft into a permanent snapshot and moves the branch forward |

#### Undoing

| Command | Does |
|---------|------|
| `git restore --staged file.py` | Removes the file from the draft; your edits stay in the folder |
| `git restore file.py` | Throws away unstaged edits; the file goes back to the draft/last commit. ⚠️ **Can't be undone.** |
| `git commit --amend` | Replaces the last commit with a fixed one (new message or a forgotten file). ⚠️ **Only before pushing** — it creates a new hash, and anyone who had the old one gets confused. |

### Branching

#### Branches in 5 commands

**The idea:** a branch is a sticky note on a commit. You work on a branch so `main` stays safe, then merge it back once the work is done.

```bash
git switch -c add-stats    # make a branch and move onto it
# ...edit, add, commit as usual...
git switch main            # go back (your folder changes to main's version)
git merge add-stats        # bring the branch's commits into main
git branch -d add-stats    # delete the sticky note (the commits stay)
```

> **The one rule:** a commit moves forward only the branch you're on.

#### Two kinds of merge

| Situation | What Git does |
|-----------|---------------|
| `main` didn't change since you branched | **Fast-forward** — Git just slides `main` forward, and no new commit is made |
| Both branches changed | Git combines the changes into a **merge commit** |

#### Conflicts

A conflict happens when both branches changed the **same line**. Git marks it in the file:

```text
<<<<<<< HEAD
main's version
=======
branch's version
>>>>>>> add-stats
```

Edit the file to the version you want, **delete the markers**, then run `git add` and `git commit`.

#### GitHub

A **remote** is just a copy of your `.git` database on another computer.

```bash
gh auth login                                        # log in once (choose SSH)
gh repo create python-30 --public --source=. --push  # make the GitHub repo, link it as "origin", upload
git remote -v                                        # shows origin → GitHub URL
git push                                             # send new commits to origin
```

`git push` uploads only the commits GitHub doesn't have yet. Since everything is named by hash, Git knows exactly which ones are missing.

**Branches with GitHub:**

1. `git push -u origin add-stats` — upload the branch
2. Open a **pull request** on GitHub
3. Merge it there
4. Back on your laptop: `git switch main` and `git pull`

#### Commit messages

- Write each one as an **instruction** saying what the commit does: `Add uv project with numpy`, not `changes`.
- Keep it to **one logical change per commit**.

---

## Exercises (you type everything)

- [ ] **1.** Run `uv init` (already done), then `uv add numpy` and `uv add --dev pytest ruff`. Open `pyproject.toml` and find each one.
- [ ] **2.** Write the 3-line `.gitignore` and run `git status`. `.venv` must **not** appear.
- [ ] **3.** Stage and commit the setup files. Then run the under-the-hood commands above and follow the chain: **HEAD → branch → commit → tree → blob**.
- [ ] **4.** *The staging experiment:* edit `main.py`, `git add` it, edit it again, then run `git status`, `git diff` and `git diff --staged`. Explain to yourself why it shows up twice.
- [ ] **5.** Make 2 unrelated edits in one file and use `git add -p` to commit them as 2 separate commits. Check with `git log --oneline`.
- [ ] **6.** Make a commit with a typo in the message and fix it with `--amend`. Compare the hash before and after.
- [ ] **7.** Push to GitHub and confirm on the website that there's no `.venv`.
- [ ] **8.** *VS Code:* select the `.venv` interpreter, set a breakpoint in `main.py`, press **F5** and step through with **F10**.
