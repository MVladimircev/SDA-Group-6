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


def pick_main_sleep(sleep, group_cols, main_sleep='midnight'):
    """Keep one sleep record per group and day (needs 'bed' and 'inbed' from parse_times).

    main_sleep='midnight': the record whose midpoint is closest to midnight (default, naps dropped).
    main_sleep='longest': the record with the most minutes asleep (sensitivity check).
    """
    assert main_sleep in ('midnight', 'longest'), main_sleep
    keys = group_cols + ['dataDate']
    if main_sleep == 'longest':
        return sleep.loc[sleep.groupby(keys)['minsasleep'].idxmax()]
    from_midnight = (sleep['bed'] + sleep['inbed'] / 2 - 1440).abs()
    return sleep.loc[sleep.assign(from_midnight=from_midnight).groupby(keys)['from_midnight'].idxmin()]


def _aggregate_sleep(sleep, group_cols, main_sleep='midnight'):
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

    # --- Naps: for timing, per day keep only the main sleep (closest to midnight by default) ---
    sleep = pick_main_sleep(sleep, group_cols, main_sleep)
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

def load_data(include_holidays=False, min_nights=30, main_sleep='midnight'):
    """One row per student: gpa, duration (min/day), onset_sd, wake_sd, consistency_sd (min), nights.

    include_holidays=False keeps only nights from first day of classes to last exam day, minus breaks.
    include_holidays=True keeps all recorded nights year-round (including summer and winter breaks).
    min_nights: drop students with fewer valid nights (default 30).
    main_sleep: which record per day is used for timing, 'midnight' (default) or 'longest'.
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

    sleep_agg = _aggregate_sleep(sleep, ['egoid'], main_sleep)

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
# RQ3: Exam periods vs. regular teaching periods
# =============================================================================

def is_exam_period(dates, calendar, study_weekend=False):
    """True for dates inside a final-exam window from Calendar.csv (Mon-Fri, 5 days per semester).

    dataDate is the wake-up date, so the night before Monday's first exam counts as exam period.
    study_weekend=True also counts the Saturday and Sunday before the exams (7 days per semester);
    otherwise that weekend counts as teaching period.
    """
    event = calendar['Event'].str.lower()
    date = calendar[['Beginning event date', 'End event date']].apply(pd.to_datetime, format='%Y%m%d')
    exams = date[event.str.contains('final', na=False)]
    night = pd.to_datetime(dates)
    exam = pd.Series(False, index=night.index)
    for start, end in exams.itertuples(index=False):
        if study_weekend:
            start -= pd.Timedelta(days=2)
        exam |= night.between(start, end)
    return exam


def load_rq3_data(min_exam_nights=4, min_teaching_nights=30, study_weekend=False):
    """Per-student, per-semester sleep in exam vs. teaching periods, with that semester's GPA (RQ3).

    min_exam_nights : int, default 4
        Exam windows are only 5 nights, so allow one missing night. SDs over 4-5 nights are
        rough estimates: rely mainly on exam_duration.
    min_teaching_nights : int, default 30
        Same threshold as load_data() and load_rq2_data().
    study_weekend : bool, default False
        If True, the Saturday and Sunday before the exams count as exam period (max 7 exam nights
        instead of 5). Use it as a sensitivity check next to the official Mon-Fri exam window.

    Returns
    -------
    pd.DataFrame indexed by (egoid, AcademicPeriod) with gpa and, for each of the prefixes
    exam_ and teaching_: duration, onset_sd, wake_sd, consistency_sd, nights.
    Teaching period = term-time nights (breaks excluded) outside the exam window.
    """
    grades = pd.read_csv(DATA / 'CourseGrades(3-6-20).csv')
    sleep = pd.read_csv(DATA / 'FitbitSleep(1-30-20).csv').dropna(subset=['timeoutofbed'])
    calendar = pd.read_csv(DATA / 'Calendar.csv', dtype={'Beginning event date': str, 'End event date': str})

    # --- Academic performance: semester GPA per (egoid, AcademicPeriod) ---
    grades['points'] = grades['FinalGrade'].map(GRADE_POINTS)
    gpa = grades.dropna(subset=['points']).groupby(['egoid', 'AcademicPeriod'])['points'].mean()

    # --- Term-time nights only (breaks excluded), labelled by semester and exam/teaching period ---
    sleep['AcademicPeriod'] = assign_academic_period(sleep['dataDate'], calendar)
    sleep = sleep.dropna(subset=['AcademicPeriod']).copy()
    sleep['AcademicPeriod'] = sleep['AcademicPeriod'].astype('int64')
    sleep['period'] = np.where(is_exam_period(sleep['dataDate'], calendar, study_weekend), 'exam', 'teaching')

    # One row per (egoid, AcademicPeriod), columns like exam_duration and teaching_duration.
    sleep_agg = _aggregate_sleep(sleep, ['egoid', 'AcademicPeriod', 'period']).unstack('period')
    sleep_agg.columns = [f'{period}_{metric}' for metric, period in sleep_agg.columns]

    df = sleep_agg.join(gpa.rename('gpa'), how='inner').dropna()
    df = df[(df['exam_nights'] >= min_exam_nights) & (df['teaching_nights'] >= min_teaching_nights)]
    metrics = ['duration', 'onset_sd', 'wake_sd', 'consistency_sd', 'nights']
    return df[['gpa'] + [f'{p}_{m}' for p in ('exam', 'teaching') for m in metrics]].sort_index()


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

    # Self-check main-sleep choice: a split night (22:00-01:00 and 02:00-10:00) on one day.
    split = pd.DataFrame({'egoid': [1, 1], 'dataDate': ['2015-09-15'] * 2, 'minsasleep': [170, 470]})
    split['bed'], split['inbed'] = parse_times(pd.Series(['22:00:00', '02:00:00']), pd.Series(['01:00:00', '10:00:00']))
    assert pick_main_sleep(split, ['egoid'])['minsasleep'].tolist() == [170]  # midpoint 23:30 is closest
    assert pick_main_sleep(split, ['egoid'], 'longest')['minsasleep'].tolist() == [470]

    # Self-check exam windows: Fall 2015 finals were Mon 14 - Fri 18 Dec, Spring 2016 Mon 2 - Fri 6 May.
    exam_checks = {'2015-12-13': False,  # Sunday before finals (study weekend)
                   '2015-12-14': True,   # first exam day
                   '2015-12-18': True,   # last exam day
                   '2015-12-19': False,  # after finals
                   '2016-05-04': True,   # Spring 2016 finals
                   '2016-04-20': False}  # Spring 2016 teaching week
    got_exam = is_exam_period(pd.Series(list(exam_checks)), calendar)
    assert got_exam.tolist() == list(exam_checks.values()), dict(zip(exam_checks, got_exam))
    # With the study weekend, Sat 12 and Sun 13 Dec also count, Fri 11 Dec still doesn't.
    weekend = is_exam_period(pd.Series(['2015-12-11', '2015-12-12', '2015-12-13', '2015-12-14']),
                             calendar, study_weekend=True)
    assert weekend.tolist() == [False, True, True, True], weekend.tolist()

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

    # RQ3 summary
    rq3 = load_rq3_data()
    # Self-check: an exam window has 5 days (7 with the study weekend), so more nights means the split is wrong.
    assert rq3['exam_nights'].between(4, 5).all(), rq3['exam_nights'].value_counts()
    rq3_weekend = load_rq3_data(study_weekend=True)
    assert rq3_weekend['exam_nights'].between(4, 7).all(), rq3_weekend['exam_nights'].value_counts()
    print(f'\n[RQ3] {len(rq3)} student-semesters across {rq3.index.get_level_values(0).nunique()} students')
    print(rq3.describe().round(2))
    print(f'[RQ3] with study weekend: {len(rq3_weekend)} student-semesters')
