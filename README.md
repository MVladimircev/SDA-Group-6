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

## Quickstart

Needs Python 3.10+. The data is included in `data/`, so there is nothing to download.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Mac/Linux
pip install -r requirements.txt

python analysis/run_all.py      # everything: self-checks, all models, all figures (~1 min)
```

`run_all.py` ends with the table of the 4 main results (one pre-agreed test per RQ, Holm-corrected) and saves all figures to `figures/` without opening plot windows. To run one part, run its script on its own, from any folder:

| Command | What it does |
|---|---|
| `python analysis/results_summary.py` | The 4 main results only, Holm-corrected |
| `python analysis/sleep_data.py` | Data pipeline self-checks and sample sizes per RQ |
| `python analysis/rq1_models.py` (or `rq2`, `rq3`, `rq4`) | Full model output for one research question |
| `python analysis/rq1_visualization.py` | `figures/rq1_duration_vs_consistency.png` |
| `python analysis/rq2_visualizations.py` | `figures/rq2_duration.png`, `rq2_consistency.png`, `rq2_within_between.png` |
| `python analysis/rq3_visualization.py` | `figures/rq3_exam_vs_teaching.png`, `rq3_means.png` |
| `python analysis/rq4_visualizations.py` | `figures/rq4_consistency_robustness.png`, `rq4_duration_robustness.png`, `rq4_onset_vs_wake.png`, `rq4_variability_vs_duration.png`, `rq4_duration_vs_variability.png` |

The data, model and summary scripts run built-in self-checks (`assert`) before printing results.

## Project structure

```
data/                       # the 4 dataset files we use (in git, requested by the TAs)
analysis/sleep_data.py      # loads the data and computes the sleep measures for all RQs
analysis/rqN_models.py      # the models per research question (RQ1-RQ4)
analysis/rqN_visualization*.py  # the figures per research question
analysis/plots.py           # shared plot helpers, so all figures look the same
analysis/results_summary.py # main test per RQ, Holm-corrected
analysis/run_all.py         # runs all of the above in order
figures/                    # the generated figures (300 dpi)
presentation/               # the slides
data.md                     # what the data is, all choices, and how to use the loaders
CONTRIBUTING.md             # how our team works with git (setup, branches, reviews)
```

## Data

We use four files from the NetHealth study (University of Notre Dame, Fall 2015 to Spring 2019): `FitbitSleep(1-30-20).csv`, `CourseGrades(3-6-20).csv`, `Calendar.csv` and `BasicSurvey(3-6-20).csv`. Source: [NetHealth Project Data on Zenodo](https://zenodo.org/records/21904040), CC BY 4.0. See [data.md](data.md) for what every column means and which choices we made.

**Citation:** Hachen, D. S., Lizardo, O., Striegel, A., Poellabauer, C., Milenkovic, T., Chawla, N. V., & Payne, J. (2026). *NetHealth Project Data* [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.21904040
