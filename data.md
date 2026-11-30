# Dataset & Data Loading (`sleep_data.py`)

This document describes the NetHealth dataset files used in **SDA-Group-6** and how to load the processed per-student variables in your analysis scripts.

---

## Obtaining the Data

> For download and local setup instructions, see [README.md](README.md#setup-once).

---

## Dataset Overview

| File | Description | Key Columns Used |
|---|---|---|
| `FitbitSleep(1-30-20).csv` | Session-level Fitbit sleep records across the study. | `egoid`, `dataDate`, `timetobed`, `timeoutofbed`, `minsasleep`, `bedtimedur`, `minstofallasleep`, `minsafterwakeup` |
| `CourseGrades(3-6-20).csv` | Course-level academic grades per student across semesters. | `egoid`, `FinalGrade` *(plus `AcademicPeriod` for period-level analyses)* |
| `Calendar.csv` | The Notre Dame academic calendar(Fall 2015 – Spring 2019). | `Event`, `Beginning event date`, `End event date` (`YYYYMMDD`) |
| `BasicSurvey(3-6-20).csv` | Baseline survey and demographic information per student. | `egoid` |

### Important Data Conventions
- **Wake-up date (`dataDate`):** Fitbit logs each sleep episode under the morning wake-up date (e.g., going to bed at `23:30` on Aug 24 and waking up at `07:30` on Aug 25 is recorded under `2015-08-25`).
- **GPA scale (`FinalGrade`):** Mapped to the Notre Dame 4.0 scale (`A` = `4.0`, `A-` = `3.67`, `B+` = `3.33`, `B` = `3.0`, ..., `D` = `1.0`, `F` = `0.0`). Non-graded statuses (`P`, `S`, `U`, `V`, and blanks) carry no grade points and are excluded from GPA averages.

---

## Usage in Analysis Scripts

Import `load_data` from `analysis/sleep_data.py` in any script inside `analysis/`:

```python
from sleep_data import load_data

# Default: term-time nights only (excludes breaks/holidays), minimum 30 nights
df = load_data(include_holidays=False, min_nights=30)
```

If you are running a script from the repository root rather than inside `analysis/`, use:

```python
from analysis.sleep_data import load_data

df = load_data(include_holidays=False, min_nights=30)
```

### Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `include_holidays` | `bool` | `False` | When `False`, keeps only nights from the first day of classes through the last final-exam day of each semester, excluding mid-semester breaks (`Mid-term break`, `Fall break`, `Spring break`, `Thanksgiving`, and `Easter`). When `True`, keeps all recorded nights year-round. |
| `min_nights` | `int` | `30` | Drops students with fewer than `min_nights` valid sleep nights. |

### Output Columns

`load_data()` returns a `pandas.DataFrame` indexed by `egoid`:

| Column | Unit | Definition |
|---|---|---|
| `gpa` | `0.0 – 4.0` | Mean grade points across all graded courses for the student. |
| `duration` | `min/day` | Mean daily total minutes asleep (`minsasleep` summed per `dataDate`, including naps, then averaged across recorded days). |
| `onset_sd` | `min` | Standard deviation of sleep onset time (`bed + minstofallasleep`), shifted from noon (`12:00`) so bedtimes before and after midnight wrap continuously (e.g., `23:30` and `00:30` are `60` minutes apart). |
| `wake_sd` | `min` | Standard deviation of wake-up time (`bed + inbed - minsafterwakeup`). |
| `consistency_sd` | `min` | Mean of `onset_sd` and `wake_sd` (`(onset_sd + wake_sd) / 2`). Higher values indicate more irregular sleep timing. |
| `nights` | `count` | Number of valid nights included for the student after filtering. |

---

## Methodological Notes & Limitations

- **Missing days vs. nap-only days:** Days with no Fitbit record at all are treated as missing (device not worn), not as zero sleep. Days where only a nap was recorded are included in daily `duration`.
- **Multiple sleep records on the same day:** For sleep timing (`onset_sd`, `wake_sd`), only the session whose midpoint is closest to midnight is kept per `(egoid, dataDate)`. Note that split nighttime recordings (e.g., waking briefly around `01:30` and returning to sleep) can cause the shorter segment to be selected; sensitivity checks comparing against the longest daily sleep bout are recommended.
- **Scope across research questions:** `load_data()` aggregates across all semesters into a single cross-sectional row per student, which directly supports **RQ1** and **RQ4**. For **RQ2** (within-student changes over time) and **RQ3** (exam periods vs. teaching periods), use a separate semester- or period-grouped loader.

---

## Verifying the Data Pipeline

Run `sleep_data.py` directly from the project root to execute built-in assertions (verifying noon-shifted time math, midnight wrap-around, and academic calendar date filtering) and print summary statistics:

```bash
python analysis/sleep_data.py
```