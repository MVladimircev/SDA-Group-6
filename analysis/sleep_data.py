"""Per student sleep and grade measures across research questions.
"""
from pathlib import Path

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

    Nights outside semester bounds (before first day of classes or after last final exam) get pd.NA.
    When include_holidays=False, mid-semester breaks also receive pd.NA.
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
    min_nights: drop students with fewer nights (default still needs to be discussed).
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

def load_rq2_data(include_holidays=False, min_nights=15, min_semesters=2):
    """Per-student, per-semester sleep and GPA for RQ2 (within-student changes over time).

    Returns (panel, deltas):
      panel: indexed by (egoid, AcademicPeriod) with gpa, duration, onset_sd, wake_sd,
             consistency_sd, nights, plus student baselines (*_mean) and within-student
             deviations (*_within = value - student_mean) ready for statsmodels mixedlm.
      deltas: indexed by (egoid, AcademicPeriod) with semester-to-semester first differences
              (delta_gpa, delta_duration, delta_onset_sd, delta_wake_sd, delta_consistency_sd)
              from each student's previous observed semester.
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
    deltas['nights_prev'] = panel.groupby(level='egoid')['nights'].shift(1).loc[deltas.index].astype('int64')
    deltas['nights_curr'] = panel.loc[deltas.index, 'nights'].astype('int64')

    return panel, deltas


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
    print(f'\n[RQ2] Panel: {len(panel)} student-semesters across {panel.index.get_level_values(0).nunique()} students')
    print(panel[['gpa', 'duration', 'onset_sd', 'wake_sd', 'consistency_sd', 'nights']].describe().round(2))
    print(f'\n[RQ2] Deltas: {len(deltas)} semester-to-semester transitions')
    print(deltas.describe().round(2))