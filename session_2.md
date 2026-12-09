# Session 2 — Git like a team (about 50 min)

> Part of my **Python 30-session study plan**.
> **The goal:** make a branch, merge it, fix a conflict, and get a change into `main` through a pull request — the same way you would at an internship.

---

## Study first (15 min)

- [ ] **[Learn Git Branching](https://learngitbranching.js.org/)** — an interactive visual game. Do **Main → Introduction Sequence, levels 1–4** (commits, branches, merging, rebasing). You see the commit graph move as you type, which is the best way to build the picture in your head.
- [ ] Reread [Session 1 → Under the hood](session_1.md#under-the-hood-open-git-yourself), especially the big insight: a branch is just a text file holding one commit hash.

---

## Key ideas to hold onto

| Idea | What it means |
|------|---------------|
| **Branch** | A sticky note on a commit. Commits move forward only the branch you're on. |
| **Merge** | Bring one branch's commits into the branch you're on. If `main` didn't move, Git just slides it forward (**fast-forward**). If both moved, Git makes a **merge commit**. |
| **Conflict** | Both sides changed the same line. You pick the final version, then `add` + `commit`. |
| **Pull request (PR)** | A request to merge your branch into `main` on GitHub, so it can be reviewed first. |
| **Squash and merge** | All of a branch's commits become **one** clean commit on `main`. This is what most teams use. |

---

## Practice in python-30 (35 min)

### 1. Branch and merge (fast-forward)

```bash
git switch -c stats-mean
# create stats.py with a mean() function, commit it
git switch main
git merge stats-mean
git branch -d stats-mean
git log --oneline --graph
```

What each command does:

- **`git switch -c stats-mean`** — `-c` means *create*. Makes a new branch (a new sticky note) on the commit you're on, then moves `HEAD` onto it. Your files don't change; only where new commits will go.
- **`git switch main`** — moves `HEAD` back to `main`. Git rewrites your folder to match `main`'s snapshot, so `stats.py` *disappears* from the folder. It isn't lost — it lives in the `stats-mean` commits.
- **`git merge stats-mean`** — brings `stats-mean`'s commits into the branch you're on (`main`). Since `main` hasn't moved since you branched, this is a **fast-forward**: Git slides the `main` sticky note forward. No new commit is made.
- **`git branch -d stats-mean`** — deletes the sticky note only. The commits stay because `main` now points at them. `-d` refuses if the branch has unmerged work (`-D` forces it — be careful).
- **`git log --oneline --graph`** — shows history one line per commit, with a drawn graph of how branches split and join. Here it'll be a straight line, which proves it was a fast-forward.

### 2. Create a conflict on purpose

```bash
git switch -c fix-a
# change the return line of mean(), commit
git switch main
git switch -c fix-b
# change the SAME line differently, commit
git switch main
git merge fix-a        # fast-forward, no problem
git merge fix-b        # CONFLICT
```

What's happening:

- **`fix-a` and `fix-b`** both start from the same `main` commit, then each changes the same line in its own way. Now history has two branches that disagree.
- **`git merge fix-a`** — `main` hasn't moved, so this is a fast-forward again.
- **`git merge fix-b`** — now `main` *has* moved (it includes `fix-a`), and `fix-b` changed the same line. Git can't choose for you, so it stops and marks the conflict in `stats.py`:

  ```text
  <<<<<<< HEAD
  main's version (from fix-a)
  =======
  fix-b's version
  >>>>>>> fix-b
  ```

To resolve it:

1. Open `stats.py` and edit it to the final version you want (one side, the other, or a mix).
2. **Delete all three marker lines** (`<<<<<<<`, `=======`, `>>>>>>>`).
3. `git add stats.py` — tells Git "this conflict is resolved".
4. `git commit` — finishes the merge. Git pre-fills a message like `Merge branch 'fix-b'`; save and close the editor.

Then run `git log --oneline --graph`: you'll see a **merge commit with two parents**, where the two lines of the graph join back together.

> 💡 Stuck halfway? `git merge --abort` cancels the merge and puts everything back the way it was before.

### 3. Pull request flow

```bash
git switch -c add-median
# add a median() function, in 2 small commits
git push -u origin add-median
```

- **`git push -u origin add-median`** — uploads the branch to GitHub (`origin`). `-u` (*upstream*) links your local branch to the GitHub one, so later you can just type `git push` or `git pull` on this branch without naming it.

**On GitHub:**

1. Click **Compare & pull request**.
2. Write what the change does (title + short description).
3. Read your own diff in the **Files changed** tab — review it like a teammate would.
4. **Squash and merge** — your 2 commits become 1 clean commit on `main`.
5. **Delete the branch** on GitHub.

**Back on your laptop:**

```bash
git switch main
git pull
git branch -d add-median
```

- **`git switch main`** — go back to `main`. Your local `main` doesn't have the median change yet; it only exists on GitHub.
- **`git pull`** — downloads new commits from GitHub (`fetch`) and brings them into your branch (`merge`). Now your `main` has the squashed commit.
- **`git branch -d add-median`** — deletes the local sticky note. Because of the squash, Git may say the branch is "not fully merged" (the squashed commit has a new hash, different from your 2 original commits). Since you know it was merged on GitHub, `git branch -D add-median` is safe here.

---

> **Git ends here.** Now all you need to do is use it in real projects, and research and learn more as you realize you need it.

## Done when

- [ ] `git log --graph` shows your merge commit with **two parents**
- [ ] One PR merged with **squash** on GitHub
- [ ] You can explain in one sentence each:
  - fast-forward vs merge commit
  - why conflicts happen
  - why teams use PRs
