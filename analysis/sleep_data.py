"""Per student sleep and grade measures.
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


def parse_times(timetobed, timeoutofbed):
    """Bedtime in minutes counted from noon (so 23:30 and 00:30 are 60 min apart) and minutes in bed."""
    bed = pd.to_timedelta(timetobed).dt.total_seconds() / 60
    out = pd.to_timedelta(timeoutofbed).dt.total_seconds() / 60
    return bed.where(bed >= 720, bed + 1440), (out - bed) % 1440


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

    sleep['bed'], sleep['inbed'] = parse_times(sleep['timetobed'], sleep['timeoutofbed'])

    # --- Sleep duration: total minutes asleep per day (naps included), mean per student ---
    # Assumption: a day with only a nap recorded means the student didn't sleep that night (Fitbit was worn).
    # Days with no record at all are treated as unknown (Fitbit not worn), not as zero sleep.
    # This still needs to be discussed.
    duration = sleep.groupby(['egoid', 'dataDate'])['minsasleep'].sum().groupby('egoid').mean()

    # --- Naps: for timing, per day keep only the sleep whose midpoint is closest to midnight ---
    midpoint = sleep['bed'] + sleep['inbed'] / 2
    sleep['from_midnight'] = (midpoint - 1440).abs()
    sleep = sleep.loc[sleep.groupby(['egoid', 'dataDate'])['from_midnight'].idxmin()]
    nights = sleep.groupby('egoid').size()

    # --- Sleep consistency: SD of falling-asleep time and of wake time ---
    sleep['onset'] = sleep['bed'] + sleep['minstofallasleep']
    sleep['wake'] = sleep['bed'] + sleep['inbed'] - sleep['minsafterwakeup']
    onset_sd = sleep.groupby('egoid')['onset'].std()
    wake_sd = sleep.groupby('egoid')['wake'].std()

    # Students without grades or sleep data drop out here (NaN in gpa or the sleep columns).
    df = pd.DataFrame({'gpa': gpa, 'duration': duration, 'onset_sd': onset_sd,
                       'wake_sd': wake_sd, 'nights': nights}).dropna()
    df['consistency_sd'] = (df['onset_sd'] + df['wake_sd']) / 2  # higher = less consistent
    return df[df['nights'] >= min_nights]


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

    for holidays in (False, True):
        df = load_data(include_holidays=holidays)
        print(f'{len(df)} students ({"incl." if holidays else "excl."} holidays)')
        print(df.describe().round(2))
