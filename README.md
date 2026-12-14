# SDA-Group-6: Sleep and Academic Performance

We compare **sleep consistency** and **sleep duration** in university students, using grades as a measure of how well-rested they are. We test how well grades can be predicted from sleep, and whether irregular habits (like a varying bedtime) hurt performance even for students who sleep long enough.

## Research questions

| # | Question | H0 |
|---|---|---|
| 1 | Is sleep consistency a stronger predictor of academic performance than average sleep duration? | Consistency is not a stronger predictor than duration. |
| 2 | Are improvements in sleeping habits associated with improvements in academic performance? | No association between the two. |
| 3 | Is sleep during exam periods more strongly associated with performance than sleep during teaching periods? | Exam-period sleep is not more strongly associated. |
| 4 | Does irregular sleep timing affect performance independently of sleep duration? | No association after controlling for duration. |

---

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
5. **The data is included** in `data/` (requested by the TAs), so there's nothing to download: `FitbitSleep(1-30-20).csv`, `CourseGrades(3-6-20).csv`, `Calendar.csv`, `BasicSurvey(3-6-20).csv`. Source: [NetHealth on Zenodo](https://zenodo.org/records/21904040), CC BY 4.0 (see References). Other `.csv` files stay ignored by git, so `CommEvents` (6.2 GB) or your own exports can't be committed by accident.

```
data/       # the 4 dataset files we use (in git, requested by the TAs)
analysis/   # our code: .py scripts (and notebooks if you want)
```

### Scripts or notebooks?

Write shared code as **`.py` scripts** in `analysis/`: git merges them line by line, no problem. Notebooks (`.ipynb`) are fine for exploring and plots, but git can't merge them, so we'll have to be careful with that. Load data with:

```python
import pandas as pd
sleep = pd.read_csv("data/FitbitSleep(1-30-20).csv")  # run from the project folder
```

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
