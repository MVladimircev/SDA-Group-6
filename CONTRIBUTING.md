# Contributing: how our team works

This is our internal git workflow. To run the analysis, see the [README](README.md#quickstart).

## Setup (once)

1. **Install** [Git](https://git-scm.com/downloads), [Python 3.10+](https://www.python.org/downloads/) and **PyCharm** or **VS Code** (with the *Python* extension).
2. **Tell git who you are** (use your GitHub email):
   ```bash
   git config --global user.name "Your Name"
   git config --global user.email "you@example.com"
   ```
3. **Clone the repo.** Both editors log you in to GitHub through the browser:
   - **PyCharm:** Welcome screen → **Clone Repository** → **GitHub** → **Log In via GitHub** → pick `SDA-Group-6`.
   - **VS Code:** `Ctrl+Shift+P` / `Cmd+Shift+P` → **Git: Clone** → **Clone from GitHub** → pick `SDA-Group-6`.
4. **Create the environment** in the editor's terminal, inside the project folder:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Windows
   source .venv/bin/activate       # Mac/Linux
   pip install -r requirements.txt
   ```
   Then select `.venv` as the interpreter (PyCharm: bottom-right corner; VS Code: `Ctrl+Shift+P` → **Python: Select Interpreter**). Need a new package? Add it to `requirements.txt` in your PR.

---

## Daily workflow

**When in doubt, run `git status`.**

```bash
git switch main && git pull               # 1. get the latest main
git switch -c feature/sleep-metrics       # 2. new branch for your task
# 3. do your work
git add analysis/sleep_metrics.py         # 4. commit (often, small steps)
git commit -m "Add bedtime variability per student"
git push -u origin feature/sleep-metrics  # 5. push (later just: git push)
```

6. **Open a Pull Request:** on GitHub click **Compare & pull request**, add a teammate as **Reviewer**.
7. **Reviewer** checks **Files changed**, approves, then clicks **Merge** and **Delete branch**.
8. Everyone: `git switch main && git pull`.

`main` moved on while you're still working? Run `git pull origin main` on your branch.

All of this is also clickable: PyCharm has the **Git** menu and branch name top-left; VS Code has the **Source Control** tab (`Ctrl+Shift+G`) and branch name bottom-left.

---

## Rules

- Never commit to `main`. Branch names: `feature/...`, `fix/...`, `docs/...`.
- Commit messages say what changed: `Fix date parsing in grades`, not `fix stuff`.
- Small PRs, one task each. **Never merge your own PR.** Review within a day.
- Never `git push --force` or `git reset --hard` on a shared branch.
- **Stuck? Ask in the group chat** before trying random commands from the internet.

## When something goes wrong

| Problem | Fix |
|---|---|
| Push rejected / "Updates were rejected" | `git pull`, then `git push`. Never `--force`. |
| Merge conflict | Open the file, keep the right code between `<<<<<<<` `=======` `>>>>>>>`, delete the markers, then `git add <file>` and `git commit`. Both editors have a merge view that makes this easier. |
| Conflict in a notebook | Don't edit by hand. Keep main's version with `git checkout --theirs <file>` (or yours with `--ours`), redo your change, `git add`, `git commit`. |
| "Local changes would be overwritten" | Commit your work first, then switch branch. |
| Committed on `main` by accident (not pushed) | `git switch -c feature/my-work` (saves your commits), then `git switch main` and `git reset --hard origin/main`. |
| Undo uncommitted changes to a file | `git restore <file>` (can't be undone). |
