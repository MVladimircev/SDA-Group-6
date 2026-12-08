"""Per student sleep and grade measures across research questions.
"""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / 'data'

# Notre Dame 4.0 GPA scale. P/S/U/V (pass/fail, withdrawn) and blanks have no grade points.
GRADE_POINTS = {'A': 4.0, 'A-': 11 / 3, 'B+': 10 / 3, 'B': 3.0, 'B-': 8 / 3,
                'C+': 7 / 3, 'C': 2.0, 'C-': 5 / 3, 'D': 1.0, 'F': 0.0}


def in_term(dates, calendar):
    """True for dates from first day of classes to last exam day, excluding breaks."""
    event = calendar['Event'].str.lower()
    date = calendar[['Beginning event date', 'End event date']].apply(pd.to_datetime, format='%Y%m%d')
    starts = date.loc[event.str.contains('begin', na=False), 'Beginning event date']
    ends = date.loc[event.str.contains('final', na=False), 'End event date']
    breaks = date[event.str.contains('break|thanksgiving|easter', na=False)]
    assert len(starts) == len(ends), 'every semester needs a start and a final-exam end'
    night = pd.to_datetime(dates)
    keep = pd.Series(False, index=night.index)
    for start, end in zip(starts, ends):
        keep |= night.between(start, end)
    for start, end in breaks.itertuples(index=False):
        keep &= ~night.between(start, end)
    return keep


def assign_academic_period(dates, calendar, include_holidays=False):
    """Map dates to Banner AcademicPeriod codes (e.g. 201510=Fall 2015, 201520=Spring 2016).

    Nights outside semester bounds (before first day of classes or after last final exam, such as
    summer and Christmas/winter breaks) always receive pd.NA because they do not belong to a
    graded Fall/Spring semester. When include_holidays=False, mid-semester breaks (Mid-term/Fall/
    Spring break, Thanksgiving, Easter) also receive pd.NA; when True, mid-semester breaks are kept.
    """
    event = calendar['Event'].str.lower()
    date = calendar[['Beginning event date', 'End event date']].apply(pd.to_datetime, format='%Y%m%d')
    starts = date.loc[event.str.contains('begin', na=False), 'Beginning event date'].reset_index(drop=True)
    ends = date.loc[event.str.contains('final', na=False), 'End event date'].reset_index(drop=True)
    breaks = date[event.str.contains('break|thanksgiving|easter', na=False)]
    assert len(starts) == len(ends), 'every semester needs a start and a final-exam end'

    night = pd.to_datetime(dates)
    period = pd.Series(pd.NA, index=night.index, dtype='Int64')

    for start, end in zip(starts, ends):
        # Fall semesters start in Aug -> YYYY10; Spring semesters start in Jan -> (YYYY-1)20
        code = start.year * 100 + 10 if start.month >= 7 else (start.year - 1) * 100 + 20
        period = period.mask(night.between(start, end), code)

    if not include_holidays:
        for start, end in breaks.itertuples(index=False):
            period = period.mask(night.between(start, end), pd.NA)

    return period


def parse_times(timetobed, timeoutofbed):
    """Bedtime in minutes counted from noon (so 23:30 and 00:30 are 60 min apart) and minutes in bed."""
    bed = pd.to_timedelta(timetobed).dt.total_seconds() / 60
    out = pd.to_timedelta(timeoutofbed).dt.total_seconds() / 60
    return bed.where(bed >= 720, bed + 1440), (out - bed) % 1440


def _aggregate_sleep(sleep, group_cols):
    """Compute duration (min/day), onset_sd, wake_sd, consistency_sd (min), and nights per group."""
    sleep = sleep.copy()
    sleep['bed'], sleep['inbed'] = parse_times(sleep['timetobed'], sleep['timeoutofbed'])

    # --- Sleep duration: total minutes asleep per day (naps included), mean per group ---
    # Assumption: a day with only a nap recorded means the student didn't sleep that night (Fitbit was worn).
    # Days with no record at all are treated as unknown (Fitbit not worn), not as zero sleep.
    # This still needs to be discussed.
    duration = (
        sleep.groupby(group_cols + ['dataDate'])['minsasleep']
        .sum()
        .groupby(group_cols)
        .mean()
    )

    # --- Naps: for timing, per day keep only the sleep whose midpoint is closest to midnight ---
    midpoint = sleep['bed'] + sleep['inbed'] / 2
    sleep['from_midnight'] = (midpoint - 1440).abs()
    sleep = sleep.loc[sleep.groupby(group_cols + ['dataDate'])['from_midnight'].idxmin()]
    nights = sleep.groupby(group_cols).size()

    # --- Sleep consistency: SD of falling-asleep time and of wake time ---
    sleep['onset'] = sleep['bed'] + sleep['minstofallasleep']
    sleep['wake'] = sleep['bed'] + sleep['inbed'] - sleep['minsafterwakeup']
    onset_sd = sleep.groupby(group_cols)['onset'].std()
    wake_sd = sleep.groupby(group_cols)['wake'].std()

    out = pd.DataFrame({
        'duration': duration,
        'onset_sd': onset_sd,
        'wake_sd': wake_sd,
        'nights': nights,
    })
    out['consistency_sd'] = (out['onset_sd'] + out['wake_sd']) / 2  # higher = less consistent
    return out


# =============================================================================
# RQ1 & RQ4: Cross-sectional per-student averages across all semesters
# =============================================================================

def load_data(include_holidays=False, min_nights=30):
    """One row per student: gpa, duration (min/day), onset_sd, wake_sd, consistency_sd (min), nights.

    include_holidays=False keeps only nights from first day of classes to last exam day, minus breaks.
    include_holidays=True keeps all recorded nights year-round (including summer and winter breaks).
    min_nights: drop students with fewer valid nights (default 30).
    """
    grades = pd.read_csv(DATA / 'CourseGrades(3-6-20).csv')
    sleep = pd.read_csv(DATA / 'FitbitSleep(1-30-20).csv').dropna(subset=['timeoutofbed'])
    calendar = pd.read_csv(DATA / 'Calendar.csv', dtype={'Beginning event date': str, 'End event date': str})

    # --- Academic performance: mean grade points per student ---
    grades['points'] = grades['FinalGrade'].map(GRADE_POINTS)
    gpa = grades.dropna(subset=['points']).groupby('egoid')['points'].mean()

    # --- Holidays: keep nights from first day of classes to last exam day, minus breaks ---
    if not include_holidays:
        sleep = sleep[in_term(sleep['dataDate'], calendar)].copy()

    sleep_agg = _aggregate_sleep(sleep, ['egoid'])

    # Students without grades or sleep data drop out here (NaN in gpa or the sleep columns).
    df = sleep_agg.join(gpa.rename('gpa'), how='inner').dropna()
    cols = ['gpa', 'duration', 'onset_sd', 'wake_sd', 'nights', 'consistency_sd']
    return df.loc[df['nights'] >= min_nights, cols]


# =============================================================================
# RQ2: Within-student changes across semesters (mixedlm & semester-to-semester diffs)
# =============================================================================

def load_rq2_data(include_holidays=False, min_nights=30, min_semesters=2, consecutive_only=False):
    """Per-student, per-semester sleep and GPA for RQ2 (within-student changes over time).

    include_holidays : bool, default False
        Unlike load_data(), where True keeps all nights year-round, here True only adds
        mid-semester breaks (Mid-term/Fall/Spring break, Thanksgiving, Easter) back into their
        semester. Summer and Christmas/winter breaks always remain excluded because they do not
        belong to a graded Fall/Spring AcademicPeriod.
    min_nights : int, default 30
        Minimum valid sleep nights required within a semester to retain that student-semester
        (matches load_data's 30-night threshold so within-semester SDs are reliably estimated).
    min_semesters : int, default 2
        Minimum valid semesters required per student (must be >= 2 to observe changes over time).
    consecutive_only : bool, default False
        If True, filters `deltas` to directly consecutive semesters (e.g., Fall -> Spring or
        Spring -> next Fall), dropping transitions that skip one or more semesters. Even when
        False, `deltas['is_consecutive']` flags consecutive transitions so you can filter or
        run sensitivity checks.

    Returns
    -------
    panel : pd.DataFrame
        Indexed by (egoid, AcademicPeriod) with gpa, duration, onset_sd, wake_sd,
        consistency_sd, nights, plus student baselines (*_mean) and within-student
        deviations (*_within = value - student_mean) ready for statsmodels mixedlm.
    deltas : pd.DataFrame
        Indexed by (egoid, AcademicPeriod) with semester-to-semester first differences
        (delta_gpa, delta_duration, delta_onset_sd, delta_wake_sd, delta_consistency_sd)
        from each student's previous observed semester, plus prev_period, is_consecutive,
        nights_prev, and nights_curr.
    """
    grades = pd.read_csv(DATA / 'CourseGrades(3-6-20).csv')
    sleep = pd.read_csv(DATA / 'FitbitSleep(1-30-20).csv').dropna(subset=['timeoutofbed'])
    calendar = pd.read_csv(DATA / 'Calendar.csv', dtype={'Beginning event date': str, 'End event date': str})

    # --- Academic performance: semester GPA per (egoid, AcademicPeriod) ---
    grades['points'] = grades['FinalGrade'].map(GRADE_POINTS)
    gpa = grades.dropna(subset=['points']).groupby(['egoid', 'AcademicPeriod'])['points'].mean()

    # --- Map each sleep night to a semester (AcademicPeriod) ---
    sleep['AcademicPeriod'] = assign_academic_period(
        sleep['dataDate'], calendar, include_holidays=include_holidays
    )
    sleep = sleep.dropna(subset=['AcademicPeriod']).copy()
    sleep['AcademicPeriod'] = sleep['AcademicPeriod'].astype('int64')

    sleep_agg = _aggregate_sleep(sleep, ['egoid', 'AcademicPeriod'])

    panel = sleep_agg.join(gpa.rename('gpa'), how='inner').dropna()
    cols = ['gpa', 'duration', 'onset_sd', 'wake_sd', 'nights', 'consistency_sd']
    panel = panel.loc[panel['nights'] >= min_nights, cols].sort_index()

    # Keep students with at least `min_semesters` valid semesters to observe within-student changes
    sem_counts = panel.groupby(level='egoid').size()
    panel = panel.loc[sem_counts[sem_counts >= min_semesters].index].copy()

    # Within-student centering (deviations from each student's own multi-semester average) for mixedlm
    metric_cols = ['gpa', 'duration', 'onset_sd', 'wake_sd', 'consistency_sd']
    student_means = panel.groupby(level='egoid')[metric_cols].transform('mean')
    for col in metric_cols:
        panel[f'{col}_mean'] = student_means[col]
        panel[f'{col}_within'] = panel[col] - student_means[col]

    # Semester-to-semester first differences (simpler alternative: change from prior observed semester)
    deltas = panel.groupby(level='egoid')[metric_cols].diff().dropna()
    deltas = deltas.rename(columns={col: f'delta_{col}' for col in metric_cols})

    prev_period = (
        panel.index.get_level_values('AcademicPeriod')
        .to_series(index=panel.index)
        .groupby(level='egoid')
        .shift(1)
    )
    deltas.insert(0, 'prev_period', prev_period.loc[deltas.index].astype('int64'))

    # Flag directly consecutive Fall/Spring transitions: YYYY10 -> YYYY20 (+10) or YYYY20 -> (YYYY+1)10 (+90)
    curr_period = deltas.index.get_level_values('AcademicPeriod').to_numpy()
    prev_p = deltas['prev_period'].to_numpy()
    expected_next = prev_p + np.where(prev_p % 100 == 10, 10, 90)
    deltas.insert(1, 'is_consecutive', curr_period == expected_next)

    deltas['nights_prev'] = panel.groupby(level='egoid')['nights'].shift(1).loc[deltas.index].astype('int64')
    deltas['nights_curr'] = panel.loc[deltas.index, 'nights'].astype('int64')

    if consecutive_only:
        deltas = deltas[deltas['is_consecutive']].copy()

    return panel, deltas


# =============================================================================
# RQ3: Exam periods vs. regular teaching periods (TO BE IMPLEMENTED)
# =============================================================================

def is_exam_period(dates, calendar):
    """TODO (RQ3): Return boolean Series identifying nights within final exam windows.

    Planned implementation:
    - Filter `calendar['Event'].str.lower().str.contains('final', na=False)`.
    - Parse `Beginning event date` and `End event date` (`%Y%m%d`) and return a boolean Series
      True when `pd.to_datetime(dates)` falls between any `(start, end)` final exam window.
    """
    raise NotImplementedError('RQ3 period classification not implemented yet.')


def load_rq3_data(min_exam_nights=5, min_teaching_nights=20):
    """TODO (RQ3): Compare sleep behavior during exam periods vs. regular teaching periods.

    Planned implementation:
    1. Keep term-time nights via `in_term(sleep['dataDate'], calendar)`.
    2. Split nights into `exam` (`is_exam_period`) vs. `teaching` (`~is_exam_period`).
    3. Aggregate sleep metrics (`_aggregate_sleep`) separately for `exam` and `teaching` periods
       (per `egoid` across all semesters, or per `(egoid, AcademicPeriod)`).
    4. Join with `gpa` from `CourseGrades(3-6-20).csv` and filter by `min_exam_nights` and
       `min_teaching_nights`.
    """
    raise NotImplementedError('RQ3 data loader not implemented yet.')


if __name__ == '__main__':
    # Self-check time parsing: 23:30 and 00:30 are 60 min apart, a night crossing midnight is positive.
    bed, inbed = parse_times(pd.Series(['23:30:00', '00:30:00', '14:00:00']),
                             pd.Series(['07:30:00', '08:00:00', '15:30:00']))
    assert bed.tolist() == [1410, 1470, 840], bed.tolist()
    assert inbed.tolist() == [480, 450, 90], inbed.tolist()

    # Self-check calendar filtering on known 2015/16 dates.
    calendar = pd.read_csv(DATA / 'Calendar.csv', dtype={'Beginning event date': str, 'End event date': str})
    checks = {'2015-07-28': False,  # summer
              '2015-08-25': True,   # first day of classes
              '2015-09-15': True,   # normal teaching week
              '2015-10-20': False,  # mid-term break
              '2015-11-26': False,  # Thanksgiving
              '2015-12-16': True,   # final exams
              '2015-12-25': False,  # Christmas
              '2016-03-26': False}  # Easter
    got = in_term(pd.Series(list(checks)), calendar)
    assert got.tolist() == list(checks.values()), dict(zip(checks, got))

    # Self-check semester code mapping on known dates (RQ2).
    period_checks = {
        '2015-07-28': pd.NA,   # summer
        '2015-08-25': 201510,  # Fall 2015 first day of classes
        '2015-10-20': pd.NA,   # Fall 2015 mid-term break
        '2015-12-16': 201510,  # Fall 2015 final exams
        '2015-12-25': pd.NA,   # Christmas break
        '2016-01-15': 201520,  # Spring 2016 classes
        '2016-05-05': 201520,  # Spring 2016 final exams
    }
    got_periods = assign_academic_period(pd.Series(list(period_checks)), calendar)
    for dt, expected, actual in zip(period_checks, period_checks.values(), got_periods):
        if pd.isna(expected):
            assert pd.isna(actual), f'{dt}: expected NA, got {actual}'
        else:
            assert actual == expected, f'{dt}: expected {expected}, got {actual}'

    # RQ1 / RQ4 summary
    for holidays in (False, True):
        df = load_data(include_holidays=holidays)
        print(f'[RQ1/RQ4] {len(df)} students ({"incl." if holidays else "excl."} holidays)')
        print(df.describe().round(2))

    # RQ2 summary
    panel, deltas = load_rq2_data()
    n_consec = int(deltas['is_consecutive'].sum())
    print(f'\n[RQ2] Panel: {len(panel)} student-semesters across {panel.index.get_level_values(0).nunique()} students')
    print(panel[['gpa', 'duration', 'onset_sd', 'wake_sd', 'consistency_sd', 'nights']].describe().round(2))
    print(f'\n[RQ2] Deltas: {len(deltas)} transitions ({n_consec} consecutive, {len(deltas) - n_consec} skipped-semester)')
    print(deltas.describe().round(2))