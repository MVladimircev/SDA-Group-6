# Dataset & Data Loading (`sleep_data.py`)

This document describes the NetHealth dataset files used in **SDA-Group-6** and how to load the processed per-student and per-semester variables in your analysis scripts.

---

## Obtaining the Data

> The four files below are included in `data/` (requested by the TAs), so no download is needed. Source: [NetHealth Project Data on Zenodo](https://zenodo.org/records/21904040) (CC BY 4.0, credit the creators). For the rest of the setup, see [README.md](README.md#setup-once).

---

## Dataset Overview

| File | Description | Key Columns Used |
|---|---|---|
| `FitbitSleep(1-30-20).csv` | Session-level Fitbit sleep records across the study. | `egoid`, `dataDate`, `timetobed`, `timeoutofbed`, `minsasleep`, `bedtimedur`, `minstofallasleep`, `minsafterwakeup` |
| `CourseGrades(3-6-20).csv` | Course-level academic grades per student across semesters. | `egoid`, `AcademicPeriod`, `FinalGrade` |
| `Calendar.csv` | The Notre Dame academic calendar (Fall 2015 – Spring 2019). | `Event`, `Beginning event date`, `End event date` (`YYYYMMDD`) |
| `BasicSurvey(3-6-20).csv` | Baseline survey and demographic information per student. | `egoid` |

### Important Data Conventions
- **Wake-up date (`dataDate`):** Fitbit logs each sleep episode under the morning wake-up date (e.g., going to bed at `23:30` on Aug 24 and waking up at `07:30` on Aug 25 is recorded under `2015-08-25`).
- **GPA scale (`FinalGrade`):** Mapped to the Notre Dame 4.0 scale (`A` = `4.0`, `A-` = `3.67`, `B+` = `3.33`, `B` = `3.0`, ..., `D` = `1.0`, `F` = `0.0`). Non-graded statuses (`P`, `S`, `U`, `V`, and blanks) carry no grade points and are excluded from GPA averages.
- **Academic period codes (`AcademicPeriod`):** Banner semester identifiers where `YYYY10` denotes Fall of year `YYYY` and `YYYY20` denotes the following Spring (e.g., `201510` = Fall 2015, `201520` = Spring 2016). `assign_academic_period()` maps each `dataDate` between the first day of classes and the last final-exam day to its corresponding `AcademicPeriod`.

---

## Usage in Analysis Scripts

### RQ1 & RQ4: Cross-Sectional Loader (`load_data`)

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

#### Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `include_holidays` | `bool` | `False` | When `False`, keeps only nights from the first day of classes through the last final-exam day of each semester, excluding mid-semester breaks (`Mid-term break`, `Fall break`, `Spring break`, `Thanksgiving`, and `Easter`). When `True`, keeps all recorded nights year-round (including summer and winter breaks). |
| `min_nights` | `int` | `30` | Drops students with fewer than `min_nights` valid sleep nights. |
| `main_sleep` | `str` | `'midnight'` | Which sleep record per day is used for timing (`onset_sd`, `wake_sd`): `'midnight'` keeps the record whose midpoint is closest to midnight, `'longest'` keeps the record with the most minutes asleep. `'longest'` is a sensitivity check (see `analysis/rq4_models.py`). Duration always includes all records. |

#### Output Columns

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

### RQ2: Longitudinal Semester Loader (`load_rq2_data`)

Import `load_rq2_data` from `analysis/sleep_data.py` inside `analysis/` (or `from analysis.sleep_data import load_rq2_data` from the repository root):

```python
from sleep_data import load_rq2_data

# Default: excludes mid-semester breaks, >= 30 nights/semester, >= 2 semesters/student
panel, deltas = load_rq2_data(
    include_holidays=False,
    min_nights=30,
    min_semesters=2,
    consecutive_only=False,
)
```

#### Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `include_holidays` | `bool` | `False` | Unlike `load_data()`, where `True` keeps all nights year-round, here `True` only restores mid-semester breaks (`Mid-term break`, `Fall break`, `Spring break`, `Thanksgiving`, `Easter`) into their semester. Summer and Christmas/winter breaks always remain excluded because they do not belong to a graded Fall/Spring `AcademicPeriod`. |
| `min_nights` | `int` | `30` | Minimum valid sleep nights required within a semester to retain that `(egoid, AcademicPeriod)` row (matches `load_data()` so within-semester timing SDs are reliably estimated). |
| `min_semesters` | `int` | `2` | Minimum valid semesters required per student (`>= 2` is required to observe within-student changes over time). |
| `consecutive_only` | `bool` | `False` | When `True`, filters `deltas` to directly consecutive Fall/Spring transitions (`YYYY10 -> YYYY20` or `YYYY20 -> (YYYY+1)10`), dropping transitions that skip one or more semesters. Even when `False`, `deltas['is_consecutive']` flags consecutive rows for filtering or sensitivity checks. |

#### Output DataFrames & Columns

`load_rq2_data()` returns a `(panel, deltas)` tuple of `pandas.DataFrame` objects, both indexed by `(egoid, AcademicPeriod)`:

1. **`panel`** — Student-semester observations (`1,191` rows across `204` students under default settings), formatted for mixed-effects models (`statsmodels` `mixedlm`):

| Column | Unit | Definition |
|---|---|---|
| `gpa` | `0.0 – 4.0` | Mean grade points across graded courses for the student in that `AcademicPeriod`. |
| `duration` | `min/day` | Mean daily total minutes asleep (`minsasleep` summed per `dataDate`, naps included) within that semester. |
| `onset_sd` | `min` | Standard deviation of noon-shifted sleep onset time within that semester. |
| `wake_sd` | `min` | Standard deviation of noon-shifted wake-up time within that semester. |
| `consistency_sd` | `min` | Mean of `onset_sd` and `wake_sd` (`(onset_sd + wake_sd) / 2`) within that semester. Higher values indicate more irregular sleep timing. |
| `nights` | `count` | Number of valid sleep nights recorded for the student in that semester. |
| `*_mean` | *(same as base)* | Student-level multi-semester baseline (`gpa_mean`, `duration_mean`, `onset_sd_mean`, `wake_sd_mean`, `consistency_sd_mean`) averaged across all retained semesters for that student. |
| `*_within` | *(same as base)* | Within-student deviation from their own baseline (`value - value_mean` for `gpa`, `duration`, `onset_sd`, `wake_sd`, `consistency_sd`), measuring whether a student slept better or worse than their personal average in that semester. |

2. **`deltas`** — Semester-to-semester first differences (`987` transitions under default settings: `934` consecutive and `53` skipped-semester transitions), formatted for change-score regressions:

| Column | Unit | Definition |
|---|---|---|
| `prev_period` | `int` | The student's previous observed `AcademicPeriod` code. |
| `is_consecutive` | `bool` | `True` when `AcademicPeriod` directly follows `prev_period` in the regular Fall/Spring sequence (`YYYY10 -> YYYY20` or `YYYY20 -> (YYYY+1)10`); `False` when one or more semesters were skipped. |
| `delta_gpa` | `grade points` | Change in semester GPA from `prev_period` to `AcademicPeriod` ($\text{GPA}_t - \text{GPA}_{t-1}$). |
| `delta_duration` | `min/day` | Change in mean daily sleep duration ($\text{duration}_t - \text{duration}_{t-1}$; positive = sleeping longer). |
| `delta_onset_sd`, `delta_wake_sd`, `delta_consistency_sd` | `min` | Change in sleep timing variability ($\text{SD}_t - \text{SD}_{t-1}$; negative = improved sleep consistency). |
| `nights_prev`, `nights_curr` | `count` | Number of valid sleep nights in `prev_period` and the current `AcademicPeriod`, respectively. |

### RQ3: Exam vs. Teaching Period Loader (`load_rq3_data`)

Import `load_rq3_data` from `analysis/sleep_data.py` inside `analysis/` (or `from analysis.sleep_data import load_rq3_data` from the repository root):

```python
from sleep_data import load_rq3_data

# Default: official Mon-Fri exam window, >= 4 exam nights and >= 30 teaching nights per semester
df = load_rq3_data(min_exam_nights=4, min_teaching_nights=30, study_weekend=False)
```

Each night in a semester is labelled **exam** (inside the `Final exams` window of `Calendar.csv`) or **teaching** (all other term-time nights, mid-semester breaks excluded). Because `dataDate` is the wake-up date, the night before Monday's first exam counts as exam period.

#### Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `min_exam_nights` | `int` | `4` | Minimum exam-period nights per semester. The exam window has at most `5` nights (`7` with `study_weekend=True`), so the default allows one missing night. |
| `min_teaching_nights` | `int` | `30` | Minimum teaching-period nights per semester (matches `load_data()` and `load_rq2_data()`). |
| `study_weekend` | `bool` | `False` | When `True`, the Saturday and Sunday before the exams also count as exam period. Intended as a sensitivity check next to the official Mon–Fri window. |

#### Output Columns

`load_rq3_data()` returns a `pandas.DataFrame` indexed by `(egoid, AcademicPeriod)` (`899` rows across `195` students under default settings; `969` rows with `study_weekend=True`):

| Column | Unit | Definition |
|---|---|---|
| `gpa` | `0.0 – 4.0` | Mean grade points across graded courses for the student in that `AcademicPeriod`. |
| `exam_duration`, `teaching_duration` | `min/day` | Mean daily total minutes asleep (naps included) during the exam / teaching period of that semester. |
| `exam_onset_sd`, `teaching_onset_sd` | `min` | Standard deviation of noon-shifted sleep onset time during that period. |
| `exam_wake_sd`, `teaching_wake_sd` | `min` | Standard deviation of noon-shifted wake-up time during that period. |
| `exam_consistency_sd`, `teaching_consistency_sd` | `min` | Mean of the onset and wake SDs for that period. Higher values indicate more irregular sleep timing. |
| `exam_nights`, `teaching_nights` | `count` | Number of valid sleep nights in that period of the semester. |

---

## Methodological Notes & Limitations

- **Missing days vs. nap-only days:** Days with no Fitbit record at all are treated as missing (device not worn), not as zero sleep. Days where only a nap was recorded are included in daily `duration`.
- **Multiple sleep records on the same day:** For sleep timing (`onset_sd`, `wake_sd`), only the session whose midpoint is closest to midnight is kept per `(egoid, dataDate)`. Note that split nighttime recordings (e.g., waking briefly around `01:30` and returning to sleep) can cause the shorter segment to be selected; a sensitivity check with `load_data(main_sleep='longest')` gives the same conclusion for RQ4 (consistency coefficient `-0.079` vs. `-0.089`, both `p < 0.01`).
- **Skipped semesters in RQ2 `deltas`:** Under default filters (`min_nights=30`), `53` of `987` transitions skip one or more semesters (most commonly `201620 -> 201720`, typical of junior-year study abroad where courses are graded `S` or Fitbit wear drops). Use `consecutive_only=True` (or filter on `deltas['is_consecutive']`) for the primary first-difference regression and all transitions as a sensitivity check; `panel` models (`mixedlm`) are unaffected because each semester is centered against the student's own multi-semester mean.
- **Scope across research questions:** `load_data()` aggregates across all semesters into a single cross-sectional row per student for **RQ1** and **RQ4**, while `load_rq2_data()` aggregates per `(egoid, AcademicPeriod)` for **RQ2**, and `load_rq3_data()` aggregates per `(egoid, AcademicPeriod)` split into exam and teaching periods for **RQ3**.
- **RQ3 exam-period sleep:** With at most `5` (or `7`) exam nights per semester, `exam_onset_sd`, `exam_wake_sd` and `exam_consistency_sd` are rough estimates; rely mainly on `exam_duration`. The exam-period definition matters: the duration–GPA correlation for exam vs. teaching periods is `0.20` vs. `0.16` with the official Mon–Fri window, but `0.16` vs. `0.18` with `study_weekend=True`. The team uses `study_weekend=True` as the primary definition (the weekend before exams is study time); the official Mon–Fri window is the sensitivity check and gives the same conclusion for RQ3.

---

## Verifying the Data Pipeline

Run `sleep_data.py` directly from the project root to execute built-in assertions (verifying noon-shifted time math, midnight wrap-around, academic calendar filtering, `AcademicPeriod` mapping, and exam-window classification) and print summary statistics for RQ1/RQ4, RQ2 and RQ3:

```bash
python analysis/sleep_data.py
```