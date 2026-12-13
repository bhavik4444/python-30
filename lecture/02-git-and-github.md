# Lecture 2: Git and GitHub like a team

> Unit 1 · about 1.75 hours · Builds on: Lecture 1 · Used in: every problem set, and heavily in Lectures 24 and 29

## Why this matters

Git is how every software team shares and protects code. On a new team, your first week involves cloning a repo, making a branch, opening a pull request and responding to review comments. Most people learn Git as a list of magic commands and panic when something goes wrong. If you understand the three or four ideas underneath, every command becomes obvious, and you can get out of any mess.

## Today

| Part | Time |
|---|---|
| 1-3: Snapshots, staging, what's inside `.git` | 15 min |
| 4-6: Branches, merging, conflicts | 20 min |
| 7-10: GitHub, rebase, undoing, the team workflow, `.gitignore` | 20 min |
| Problem set | 45 min |

## 1. The one idea: Git stores snapshots

Git is a database of **snapshots** of your project folder. Each commit is a complete picture of every tracked file at one moment, plus a message, an author, a time, and a pointer to the commit before it (its **parent**). History is a chain of these snapshots:

```text
C1 <-- C2 <-- C3        each commit points back to its parent
```

Git does not store "the changes" between versions. When you ask for a diff, it compares two snapshots on the spot.

## 2. Three places your code lives

```text
 working folder        staging area            repository (.git)
 files you edit   -->  the next snapshot  -->  permanent history
              git add                git commit
```

- **Working folder:** your normal files.
- **Staging area** (also called the index): a draft of your next commit. `git add file.py` copies the file's *current* content into the draft.
- **Repository:** the `.git/` folder, where every commit lives forever.

**Why have a staging area?** You fixed a bug and also started a new feature in the same sitting. Staging lets you put only the bug fix in the draft and commit it, then commit the feature separately. Two clean commits, each with one purpose. Reviewers love this, and it makes undoing one change easy.

When both changes are in the **same file**, `git add -p` (p for patch) goes one step further: it shows each changed chunk ("hunk") of the file and asks whether to stage it. Answer `y` or `n` per hunk, `s` to split a hunk into smaller ones, `q` to stop, and `?` for the full list.

`git add` stages the file **as it is right now**. Edit it again afterwards and the new edit is not staged. `git status` then shows the file twice, under "staged" and "not staged". Nothing is broken: the draft holds the older version.

## 3. What's inside `.git`

Git stores three kinds of objects. Each object is named by a **hash**: a 40-character fingerprint computed from its content.

| Object | Holds |
|---|---|
| blob | the content of one file |
| tree | one folder: file names mapped to blob hashes and sub-tree hashes |
| commit | one tree (the whole project), parent commit(s), author, time, message |

Because an object's name is the fingerprint of its content, identical content always gets the same name. A file that hasn't changed across 100 commits is stored once, and every commit's tree points to the same blob.

A **branch** is a tiny text file containing one commit hash. **HEAD** is a file saying which branch you're on. Look for yourself after a commit:

```bash
$ cat .git/HEAD                  # ref: refs/heads/main
$ cat .git/refs/heads/main       # a commit hash
$ git cat-file -p HEAD           # the commit: tree hash, parent, author, message
$ git cat-file -p 'HEAD^{tree}'  # the tree: file names and blob hashes (quotes keep zsh happy)
$ git cat-file -p <blob-hash>    # the file content
```

So a branch is a sticky note on a commit. Creating a branch copies nothing: it writes one 41-byte file.

## 4. Branches

**Why branches exist:** `main` should always work. New work happens on a branch. When it's finished, you merge it into `main`. If the experiment fails, you delete the branch and `main` was never touched.

```bash
$ git switch -c add-stats      # create a branch and move onto it
$ git branch                   # list branches; * marks the current one
$ git switch main              # move back to main
```

Commit twice on `add-stats` and the picture becomes:

```text
C1 <-- C2                   main
         \
          C3 <-- C4         add-stats   <- HEAD
```

**The rule that explains everything:** a new commit moves forward only the branch HEAD points to. `main` stayed on C2 because you weren't on it.

When you switch branches, Git rewrites your working folder to match that branch's snapshot. Switch to `main` and the files you made on `add-stats` disappear from VS Code. Switch back and they return. They were in `.git` the whole time.

Git refuses to switch when you have uncommitted changes that the switch would overwrite. Commit them first, or put them aside with `git stash` (section 8).

## 5. Merging

You always merge another branch **into the branch you're on**:

```bash
$ git switch main
$ git merge add-stats
```

There are two cases, and recognising which one you're in is the whole skill.

**Fast-forward.** `main` hasn't moved since you branched. Git just slides the `main` note forward to C4. No new commit is created.

```text
before:  C1 <-- C2 (main) <-- C3 <-- C4 (add-stats)
after:   C1 <-- C2 <-- C3 <-- C4 (main, add-stats)
```

**Three-way merge.** Both branches have new commits. Git finds their common ancestor (C2), works out what each side changed since then, combines the two sets of changes, and records the result as a **merge commit** with two parents.

```text
          C3 <-- C4          add-stats
         /         \
C1 <-- C2           M        main
         \         /
          C5 ------
```

See the real graph any time with `git log --oneline --graph --all`.

After merging, delete the branch note with `git branch -d add-stats`. The commits stay, because `main` now includes them. `-d` refuses to delete a branch that isn't merged, which protects unfinished work.

## 6. Merge conflicts

A conflict happens only when both branches changed **the same lines** of the same file. Git won't guess which version is right, so it stops and asks you:

```text
<<<<<<< HEAD
def mean(xs): return sum(xs) / len(xs)
=======
def mean(xs): return sum(xs) / max(len(xs), 1)
>>>>>>> add-stats
```

The part above `=======` is your current branch (HEAD). The part below is the branch you're merging in.

To resolve:

1. Edit the file into what it should be. Keep one side, the other, or combine them. Delete the marker lines.
2. `git add stats.py` marks the file as resolved.
3. `git commit` creates the merge commit.

`git merge --abort` puts everything back to how it was before the merge. VS Code also shows buttons above each conflict: *Accept Current*, *Accept Incoming*, *Accept Both*.

A conflict is not an error. Git simply can't know what you meant. Small, short-lived branches merged often produce fewer conflicts, which is why teams keep branches small.

## 7. Remotes: your repository on GitHub

A remote is a full copy of your `.git` database on another computer. `origin` is the default name for the GitHub copy.

**Putting a repository on GitHub.** The simplest route is GitHub's command-line tool, `gh` ([install it](https://cli.github.com/)). It also sets up authentication, so `git push` doesn't ask for a password:

```bash
$ gh auth login                                   # once per computer; choose GitHub.com, HTTPS, log in with a browser
$ gh repo create python-30 --public --source=. --remote=origin --push
```

The second command creates an empty repository on GitHub, adds it as the remote `origin`, and pushes your current branch. Make it public unless you have a reason not to: on GitHub's free plan, the branch-protection rules you'll set up in Lecture 24 are only enforced on public repositories. (Without `gh`: create an empty repository on github.com, then `git remote add origin <its URL>` and `git push -u origin main`.)

| Command | What it does |
|---|---|
| `git push` | Upload commits GitHub doesn't have yet and move GitHub's branch note forward |
| `git push -u origin add-stats` | Push a new branch; `-u` links it so a plain `git push` works afterwards |
| `git fetch` | Download new commits from GitHub without touching your files |
| `git pull` | `fetch`, then merge the downloaded commits into your current branch |
| `git remote -v` | Show where `origin` points |

`origin/main` is your computer's memory of where GitHub's `main` was the last time you fetched. It only updates when you fetch or pull.

If a push is rejected, someone else pushed first. Run `git pull` to combine their commits with yours, then push again. Git refuses to overwrite commits it doesn't have.

When both sides have new commits, modern Git won't guess how to combine them: without a setting, `git pull` stops with "Need to specify how to reconcile divergent branches". The `pull.rebase false` setting from Lecture 1 tells it to merge, as described above. The next section shows the alternative.

### Rebase: replaying commits instead of merging

When you have local commits and `git pull` brings in new ones, the pull makes a small merge commit. Many teams prefer `git pull --rebase`: Git sets your local commits aside, moves your branch to the downloaded commits, then **replays** your commits on top, one by one. History stays a straight line.

```text
before:  C1 <-- C2 <-- C3          origin/main
                 \
                  C4               main (your local commit)

after:   C1 <-- C2 <-- C3 <-- C4'  main
```

`C4'` makes the same change as C4, but it has a different parent, so it's a new commit with a new hash. That's the catch: **rebase rewrites history**. Rebase only commits that exist only on your computer. `git rebase main`, run on a feature branch, does the same for the whole branch: it replays the branch's commits on top of the latest `main`. If a replayed commit conflicts, resolve it as in section 6, `git add` the file, and run `git rebase --continue` (or `git rebase --abort` to go back).

## 8. Undoing things safely

| Situation | Command | Safe after pushing? |
|---|---|---|
| Throw away edits to a file | `git restore file.py` | only affects local edits |
| Unstage a file but keep the edits | `git restore --staged file.py` | yes |
| Fix the last commit's message or add a forgotten file | `git commit --amend` | no |
| Undo a commit that's already pushed | `git revert <hash>` | **yes** |
| Move the branch back one commit, keep the changes | `git reset --soft HEAD~1` | no |
| Move the branch back one commit, delete the changes | `git reset --hard HEAD~1` | no, and it destroys work |
| Put unfinished work aside | `git stash`, later `git stash pop` | local only |

`revert` creates a new commit that does the opposite of an old one, so history only grows. `reset`, `amend` and `rebase` rewrite history: they create commits with new hashes. That's fine for commits that only exist on your computer. For pushed commits, GitHub rejects the normal push, and only `git push --force` would replace GitHub's history; anyone who already has the old commits then ends up with a confusing split history. **Rule: once it's pushed, use `revert`.** (`HEAD~1` means "the commit before HEAD".)

Your safety net is `git reflog`. It lists every commit HEAD has pointed to, even after a bad `reset --hard`. Find the hash and `git reset --hard <hash>` brings it back. Almost nothing in Git is truly lost.

## 9. How teams work: the GitHub flow

1. `git switch main && git pull` so you start from the latest code.
2. `git switch -c fix-empty-mean` to make one branch per task.
3. Make small commits with clear messages.
4. `git push -u origin fix-empty-mean`.
5. On GitHub, open a **pull request** (PR): a request to merge your branch into `main`. Teammates review the diff and comment. Automated tests run (Lecture 24).
6. Merge on GitHub, usually with **squash and merge**, which combines all of the branch's commits into one clean commit on `main`.
7. Locally: `git switch main && git pull --prune`, then delete the branch with `git branch -D fix-empty-mean`. (Capital `-D` is needed after a squash merge; problem 5 shows why.)

In a team, `main` only ever changes through reviewed pull requests.

**Commit messages:** write them as an instruction that completes the sentence "This commit will...": `Add median function`, `Fix crash on empty input`. Keep the first line under about 50 characters and one logical change per commit.

## 10. What Git should never see: `.gitignore`

Some files must never be committed: `.venv/` (rebuilt from the lockfile), caches such as `__pycache__/`, build output, and above all **secrets**, like a `.env` file holding API keys. `.gitignore` lists patterns Git pretends not to see. `uv init` created one with the Python basics; extend it so it reads:

```text
# Python
__pycache__/
*.py[oc]
build/
dist/
wheels/
*.egg-info

# Environment and tool caches
.venv/
.pytest_cache/
.ruff_cache/
.mypy_cache/
.coverage

# Secrets
.env
```

`name/` matches a folder anywhere in the repo, `*.log` matches by pattern, and a leading `/` matches only at the repo root (`/data/`).

Two things surprise everyone:

- `.gitignore` only affects **untracked** files. If a file was already committed, ignoring it changes nothing. Stop tracking it with `git rm --cached file` (the file stays on disk) and commit.
- When a file is ignored and you don't know why, `git check-ignore -v path` prints the rule and the file it came from.

## Cheat sheet

| Task | Command |
|---|---|
| What's going on? | `git status` |
| Unstaged changes | `git diff` |
| Staged changes (what will be committed) | `git diff --staged` |
| Stage part of a file, chunk by chunk | `git add -p` |
| Commit | `git commit -m "Add median function"` |
| History graph | `git log --oneline --graph --all` |
| One commit's changes | `git show <hash>` |
| New branch | `git switch -c name` |
| Merge into current branch | `git merge name` |
| Delete a merged branch | `git branch -d name` |
| Upload | `git push` |
| Download and merge | `git pull` |
| Download and replay your commits on top | `git pull --rebase` |
| Create the GitHub repo and push | `gh repo create name --public --source=. --remote=origin --push` |
| Why is this file ignored? | `git check-ignore -v path` |

## Common mistakes

- Committing on `main` when you meant to be on a branch. Check `git status` first; its first line shows the branch.
- Using `reset --hard`, `--amend` or `rebase` on commits you've already pushed.
- Committing `.env` or another file with a secret. Add it to `.gitignore` **before** the first commit; once pushed, treat the secret as leaked (Lecture 25).
- One huge commit called "changes". Use `git add -p` to split work into logical commits.
- Resolving a conflict but forgetting to delete the `<<<<<<<` markers. Search the file for them before committing.

## Check yourself

1. You create a branch, make no commits, and switch back to `main`. How many new objects did Git create?
2. When does a merge create a merge commit, and when doesn't it?
3. Your last commit is already on GitHub and it broke something. Which command undoes it safely, and why?

<details>
<summary>Answers</summary>

1. None. A branch is a ref file holding an existing commit hash, not an object.
2. A merge commit appears when both branches have commits the other lacks (a three-way merge). If the current branch hasn't moved since the other branch split off, Git fast-forwards instead and creates no commit.
3. `git revert `. It adds a new commit that reverses the change, so it doesn't rewrite history that others may already have.
</details>


## Problem set 2


Problems 1–4 happen in a throwaway repository so you can make a mess freely. Problem 5 uses your real `python-30` repo.

```bash
$ mkdir /tmp/git-lab && cd /tmp/git-lab && git init -b main
```

Keep notes as you go. You'll copy them into `psets/pset02/NOTES.md` in problem 5.

### Problem 1: follow the pointers

1. Create `stats.py` with a one-line `mean` function and `README.md` with one line. Commit both.
2. Edit only `stats.py` and make a second commit.
3. Starting from `.git/HEAD`, follow the chain to the actual content of `README.md` in **both** commits using `cat` and `git cat-file -p`. Write down the hashes you visit.
4. Show that `README.md` has the same blob hash in both commits. Explain in one sentence why.

### Problem 2: two kinds of merge

1. Create a branch `add-median`, add a `median` function in one commit, switch to `main` and merge it. Confirm with `git log --oneline --graph --all` that no merge commit was created. Note why.
2. Create a branch `add-mode` and commit a `mode` function. Switch to `main` and commit a change to `README.md`. Merge `add-mode` into `main`. Paste the graph into your notes and point out the commit with two parents (`git cat-file -p HEAD` shows two `parent` lines).
3. Delete both merged branches.

### Problem 3: conflict on purpose

1. From `main`, create branches `fix-a` and `fix-b`.
2. On `fix-a`, change the body of `mean` to handle empty lists by returning `0.0`. Commit.
3. On `fix-b`, change the same line to raise `ValueError` for empty lists. Commit.
4. Merge `fix-a` into `main` (it fast-forwards), then merge `fix-b`. Resolve the conflict by choosing the `ValueError` version, and commit.
5. Repeat the setup with two new branches, start a conflicting merge again, and this time use `git merge --abort`. Check with `git status` that nothing changed.

### Problem 4: undo lab

1. Make a commit with a typo in its message. Fix it with `git commit --amend`. Compare the hash before and after, and explain why it changed.
2. Stage a file, then unstage it with `git restore --staged`, keeping the edit.
3. Make a commit that deletes `median`. Undo it with `git revert`. Look at the history: what did `revert` add?
4. Run `git reset --hard HEAD~2`. Your last two commits seem gone. Use `git reflog` to find them and restore them with `git reset --hard <hash>`.
5. Rebase practice. Create a branch `add-range` from `main` and commit a `data_range` function. Switch to `main` and commit a change to `README.md`. Switch back to `add-range` and run `git rebase main`. Compare `git log --oneline --graph --all` with the graph from problem 2.2: where did the fork go, and why does your `add-range` commit now have a different hash?

### Problem 5: python-30 on GitHub, and a real pull request

In `python-30`:

1. Extend `.gitignore` to match section 10. Create a file `.env` containing `SECRET=abc` and confirm `git status` doesn't list it. Commit the `.gitignore` change on `main`.
2. Put the repository on GitHub with `gh` (section 7). Open the repository page and check that `.env` and `.venv/` are not there.
3. Run `git switch -c pset02-notes`.
4. Create `psets/pset02/NOTES.md` containing your notes and answers from problems 1–4. Write it in two separate commits (for example, problems 1–2, then 3–4). Make the second commit with `git add -p`. (It only works on files Git already tracks, which is why it can't be the first.)
5. Run `git push -u origin pset02-notes`.
6. On GitHub, open a pull request. Write a description of what it adds. Read your own diff in the *Files changed* tab.
7. Merge with **Squash and merge** and delete the branch on GitHub.
8. Locally: `git switch main && git pull --prune`. (`--prune` also removes `origin/pset02-notes`, your copy of the branch you deleted on GitHub.) Then run `git branch -d pset02-notes`: it **refuses**, saying the branch is not fully merged. Squash-merging created a brand-new commit on `main`, so your branch's commits are not in `main`'s history. Check that the content arrived (`git log -1 --stat`), then delete the branch with `git branch -D pset02-notes` (capital D forces it). Write this explanation in your own words at the end of `NOTES.md`, in a final small commit straight to `main`, and push it.

### Done when:

- [ ] `NOTES.md` traces HEAD to blob and explains the shared blob hash
- [ ] Your notes include a graph with a two-parent merge commit, and the rebased graph
- [ ] You resolved one conflict and aborted another
- [ ] You recovered commits with `reflog`
- [ ] `python-30` is on GitHub without `.env` or `.venv/`
- [ ] Pset 2 reached `main` through a squash-merged pull request
