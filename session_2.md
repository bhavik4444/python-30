# Session 2 — Git like a team (about 50 min)

> Part of my **Python 30-session study plan**.
> **The goal:** make a branch, merge it, fix a conflict, and get a change into `main` through a pull request — the same way you would at an internship.

---

## Study first (15 min)

- [ ] **[Learn Git Branching](https://learngitbranching.js.org/)** — an interactive visual game. Do **Main → Introduction Sequence, levels 1–4** (commits, branches, merging, rebasing). You see the commit graph move as you type, which is the best way to build the picture in your head.
- [ ] Reread [Session 1 → Under the hood](session_1.md#under-the-hood-open-git-yourself), especially the big insight: a branch is just a text file holding one commit hash.

---

## The story of Git, told simply

Read this part like a story. Each idea comes first in plain words, then the command that does it.

### 1. Commits are save points

Think of a video game. Before a hard level, you **save**. If things go wrong, you can go back to that save.

A **commit** is a save point for your project. Each save remembers what *every* file looked like at that moment, and it also remembers which save came right before it. So your saves form a chain:

```text
save 1 ◄── save 2 ◄── save 3
```

The arrows point backwards because each save says "the one before me was…". That's how Git can walk back through history.

```bash
git add stats.py                 # put this file in the "next save" box
git commit -m "Add mean()"       # make the save point
```

| Flag | Meaning |
|------|---------|
| `-m "..."` | **m**essage. The note on the save point, written right in the command. Without `-m`, Git opens a text editor for you to type it. |

### 2. A branch is a bookmark

Imagine your saves are pages in a book. A **branch** is a **bookmark** stuck on one page. `main` is just the name of the first bookmark.

There's also a special marker called **`HEAD`**. It means **"you are here"** — the bookmark you're currently reading with.

```text
save 1 ◄── save 2 ◄── save 3
                        ▲
                       main  ◄── HEAD  (you are here)
```

The magic rule: **when you make a new save, the bookmark you're on moves forward to it.** Other bookmarks stay where they are.

### 3. Why make a new branch?

Say you want to try something new, like adding a `median()` function. You're not sure it'll work. If you do it straight on `main` and break things, `main` is broken.

So you put down a **new bookmark** and work there. `main` stays safe on its old page. If your experiment works, you bring it back to `main`. If not, you throw the bookmark away.

Making a branch is free: Git doesn't copy any files. It only writes a new bookmark.

```bash
git switch -c stats-mean     # make a new bookmark here AND jump onto it
```

| Flag | Meaning |
|------|---------|
| `-c` | **c**reate. Make the branch first, then switch to it. Without `-c`, `git switch` only moves to a branch that already exists. |

```text
save 1 ◄── save 2 ◄── save 3
                        ▲
                       main
                       stats-mean ◄── HEAD   (same page, two bookmarks)
```

Now you make a save on `stats-mean`. Only the bookmark you're on moves:

```text
save 1 ◄── save 2 ◄── save 3 ◄── save 4
                        ▲          ▲
                       main       stats-mean ◄── HEAD
```

### 4. Switching branches = flipping to another bookmark

```bash
git switch main
```

Git flips your folder back to how it looked at `main`'s page. Files you made on `stats-mean` **disappear from the folder**. Don't panic: they're safely stored in save 4. Switch back and they reappear.

> 💡 Commit (or stash) your work before switching. Git won't let you switch if it would overwrite changes you haven't saved.

### 5. Merging = bringing the work back

When the experiment works, you want `main` to have it too. That's a **merge**. You always stand on the branch that should *receive* the work, then name the branch to bring in:

```bash
git switch main          # stand on the receiver
git merge stats-mean     # bring stats-mean's saves into main
```

There are two kinds of merge, depending on what happened meanwhile.

**Fast-forward (the easy kind).** Nobody added saves to `main` while you were away. So `main` just slides its bookmark forward to where `stats-mean` is. No new save is made.

```text
before:  save 3 (main) ◄── save 4 (stats-mean)
after:   save 3 ◄── save 4 (main, stats-mean)
```

**Merge commit (the two-roads kind).** Both branches got new saves. The history split into two roads. Git can't just slide forward, so it makes a **new save that joins the two roads**. This save is special: it has **two parents** (two "the one before me" arrows).

```text
          ┌── A ◄── B   (main)
save 3 ◄──┤
          └── C ◄── D   (feature)

after git merge feature (while on main):

          ┌── A ◄── B ◄──┐
save 3 ◄──┤              M   (main)  ← merge commit, two parents
          └── C ◄── D ◄──┘
```

### 6. Throwing away the bookmark

After merging, the bookmark `stats-mean` isn't needed. Deleting it removes **only the bookmark**. The saves stay, because `main` now points to them.

```bash
git branch -d stats-mean
```

| Flag | Meaning |
|------|---------|
| `-d` | **d**elete, the safe way. Git refuses if the branch has saves that aren't in any other branch yet, so you can't lose work by accident. |
| `-D` | Delete **no matter what**. Use it only when you're sure (for example, after a squash merge — see below). |

### 7. Looking at the picture

```bash
git log --oneline --graph --all
```

| Flag | Meaning |
|------|---------|
| `--oneline` | Show each save on one short line: a short hash and the message. |
| `--graph` | Draw lines on the left showing where roads split and join. |
| `--all` | Show **every** branch, not just the one you're on. |

### 8. Conflicts = two people edited the same sentence

Git is good at combining changes. If you changed line 3 and the other branch changed line 10, Git merges both easily.

But if **both branches changed the same line in different ways**, Git doesn't know which one you want. It's like two friends each rewriting the same sentence in a shared essay. Git stops and asks **you** to decide. That's a **conflict**.

Git writes both versions into the file with markers:

```text
<<<<<<< HEAD
return total / count          ← what's on the branch you're standing on
=======
return sum(nums) / len(nums)  ← what's on the branch you're bringing in
>>>>>>> fix-b
```

You fix it in four steps:

1. Open the file and keep the version you want (one side, the other, or a mix).
2. **Delete all three marker lines** (`<<<<<<<`, `=======`, `>>>>>>>`).
3. Tell Git it's fixed: `git add stats.py`
4. Finish the merge: `git commit` (Git fills in a message like `Merge branch 'fix-b'`; save and close the editor).

If you get confused halfway, there's an undo button:

```bash
git merge --abort    # cancel the merge, go back to how things were before it
```

| Flag | Meaning |
|------|---------|
| `--abort` | Stop the merge in the middle and undo everything it did. |

### 9. GitHub = a copy of your book in the cloud

Your saves live on your laptop. **GitHub** keeps another copy online so others can see it and you can't lose it. Git calls that online copy a **remote**, and by habit it's named **`origin`**.

```bash
git push -u origin add-median    # send this branch up to GitHub
git pull                         # get new saves from GitHub
```

| Command / flag | Meaning |
|----------------|---------|
| `push` | Upload saves GitHub doesn't have yet. |
| `origin` | Which remote to upload to (your GitHub repo). |
| `add-median` | Which branch to upload. |
| `-u` | **u**pstream. Links your local branch to the GitHub one. After this, plain `git push` and `git pull` on this branch know where to go. You only need it the first time. |
| `pull` | Two steps in one: **fetch** (download new saves) + **merge** (bring them into your branch). |

### 10. Pull requests = "please check my work before it goes in"

At a company, you don't merge into `main` yourself. You push your branch and open a **pull request (PR)** on GitHub. It says: *"Here's my branch. Please look at it and, if it's good, merge it into `main`."* Teammates read the changes, leave comments, and then someone merges it.

**Squash and merge** is the most common button. It takes all the saves on your branch and squashes them into **one** neat save on `main`. So `main` reads like "Add median()" instead of "try 1", "fix typo", "oops".

One side effect: the squashed save is *new*, so it has a different hash from your original saves. Your laptop's branch then looks "not merged" to Git, and `git branch -d` refuses. That's why `-D` is safe right after a squash merge.

---

## Cheat sheet

| I want to… | Command |
|------------|---------|
| make a branch and go to it | `git switch -c name` |
| go to an existing branch | `git switch name` |
| see all branches | `git branch` (the `*` marks where you are) |
| bring a branch into the one I'm on | `git merge name` |
| cancel a merge with conflicts | `git merge --abort` |
| delete a merged branch | `git branch -d name` |
| delete a branch no matter what | `git branch -D name` |
| see the history picture | `git log --oneline --graph --all` |
| upload a new branch | `git push -u origin name` |
| download new saves | `git pull` |

---

## Practice in python-30 (35 min)

### 1. Branch and merge (fast-forward)

```bash
git switch -c stats-mean
# create stats.py with a mean() function, commit it
git switch main            # watch stats.py disappear from the folder
git merge stats-mean       # and come back
git branch -d stats-mean
git log --oneline --graph
```

The graph will be a straight line. That proves it was a fast-forward: `main` just slid forward.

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

Why this conflicts: `fix-a` and `fix-b` both start from the same save and change the same line. After `fix-a` is merged, `main` has moved, so merging `fix-b` can't fast-forward. Git has to join two roads, finds two different versions of one line, and asks you.

Fix it with the four steps from section 8. Then run `git log --oneline --graph` and look for the **merge commit with two parents**, where the two lines join.

### 3. Pull request flow

```bash
git switch -c add-median
# add a median() function, in 2 small commits
git push -u origin add-median
```

**On GitHub:**

1. Click **Compare & pull request**.
2. Write what the change does (a title and a short description).
3. Read your own diff in the **Files changed** tab, the way a teammate would.
4. Click **Squash and merge**. Your 2 saves become 1 on `main`.
5. **Delete the branch** on GitHub.

**Back on your laptop:**

```bash
git switch main            # your local main doesn't have median() yet
git pull                   # now it does
git branch -D add-median   # -D because the squash gave the save a new hash
```

---

> **Git ends here.** Now all you need to do is use it in real projects, and research and learn more as you realize you need it.

## Done when

- [ ] `git log --graph` shows your merge commit with **two parents**
- [ ] One PR merged with **squash** on GitHub
- [ ] You can explain in one sentence each:
  - fast-forward vs merge commit
  - why conflicts happen
  - why teams use PRs
