"""RQ4 extra analyses: does irregular sleep timing affect GPA independently of sleep duration?

The main RQ4 test is model 3 in rq1_models.py (consistency_sd controlling for duration).
This script checks which part of consistency drives it, adds control variables, and
re-runs the main model under different data choices (sensitivity checks).
"""
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import pearsonr

from rq1_models import combined_model
from sleep_data import DATA, load_data

# Parent income brackets in BasicSurvey, lowest to highest (used as a 1-8 rank).
INCOME_ORDER = ['less than $25,000', '$25,000 - $49,999', '$50,000 - $74,999', '$75,000 - $99,999',
                '$100,000 - $149,999', '$150,000 - $199,999', '$200,000 - $249,999', '$250,000 or more']


def standardize(df, cols):
    '''
    Return a copy of df where the given columns are z-scores (mean 0, SD 1),
    so coefficients of different predictors can be compared.
    '''

    data = df.copy()
    data[cols] = (data[cols] - data[cols].mean()) / data[cols].std()
    return data


def onset_wake_model(df):
    '''
    Fit GPA on duration, onset_sd and wake_sd (all standardized) to see whether
    irregular bedtimes or irregular wake times drive the consistency effect.

    Returns the fitted regression model with robust (HC3) standard errors.
    '''

    data = standardize(df, ['duration', 'onset_sd', 'wake_sd'])
    return smf.ols('gpa ~ duration + onset_sd + wake_sd', data=data).fit(cov_type='HC3')


def single_timing_model(df, timing):
    '''
    Fit GPA on duration and one timing variability measure ('onset_sd' or 'wake_sd'),
    both standardized, to see how much each explains on its own.

    Returns the fitted regression model with robust (HC3) standard errors.
    '''

    data = standardize(df, ['duration', timing])
    return smf.ols(f'gpa ~ duration + {timing}', data=data).fit(cov_type='HC3')


def load_controls():
    '''
    Control variables from BasicSurvey, one row per student (egoid):
    female (1/0), white (1/0) and income_rank (1-8, NaN if not answered).

    Major is left out: it is a numeric code without a codebook and missing for 75 of 211 students.
    '''

    survey = pd.read_csv(DATA / 'BasicSurvey(3-6-20).csv', low_memory=False).set_index('egoid')
    return pd.DataFrame({
        'female': (survey['gender_1'] == 'Female').astype(int),
        'white': (survey['race_1'] == 'White').astype(int),
        'income_rank': survey['parentincome_1'].map({v: i + 1 for i, v in enumerate(INCOME_ORDER)}),
    })


def controls_model(df, with_income=False):
    '''
    Main RQ4 model (standardized duration and consistency_sd) plus gender and race,
    and optionally parental income. Students without the control variables are dropped.

    Returns the fitted regression model with robust (HC3) standard errors.
    '''

    data = df.join(load_controls(), how='inner')
    formula = 'gpa ~ duration + consistency_sd + female + white'
    if with_income:
        formula += ' + income_rank'
        data = data.dropna(subset=['income_rank'])
    # Standardize after dropping students, so 1 unit is 1 SD of the students actually in the model.
    data = standardize(data, ['duration', 'consistency_sd'])
    return smf.ols(formula, data=data).fit(cov_type='HC3')


def sensitivity_models():
    '''
    Re-run the main RQ4 model (combined_model from rq1_models) under different data choices.

    Returns a dict of setting name -> fitted regression model.
    '''

    settings = {
        'baseline (30 nights, term time, midnight sleep)': {},
        'holidays included': {'include_holidays': True},
        'min_nights = 15': {'min_nights': 15},
        'min_nights = 60': {'min_nights': 60},
        'longest sleep per day': {'main_sleep': 'longest'},
    }
    return {name: combined_model(load_data(**kwargs)) for name, kwargs in settings.items()}


def sensitivity_checks(models):
    '''
    Summarise the sensitivity models as a table with one row per setting: N, the standardized
    duration and consistency coefficients, and the p-value of consistency.
    '''

    return pd.DataFrame({name: {'N': int(results.nobs),
                                'b_duration': results.params['duration'],
                                'b_consistency': results.params['consistency_sd'],
                                'p_consistency': results.pvalues['consistency_sd']}
                         for name, results in models.items()}).T


if __name__ == '__main__':
    df = load_data(include_holidays=False, min_nights=30)

    # Self-check: standardize gives mean 0 and SD 1, and leaves the original data untouched.
    before = df.copy()
    z = standardize(df, ['duration'])
    assert abs(z['duration'].mean()) < 1e-9 and abs(z['duration'].std() - 1) < 1e-9
    assert df.equals(before)

    # Self-check: income ranks cover all 8 brackets in order.
    assert sorted(load_controls()['income_rank'].dropna().unique()) == list(range(1, 9))

    model1 = onset_wake_model(df)
    print('\nModel 1 - Onset vs wake variability')
    print(model1.summary())
    print('\nAre onset_sd and wake_sd equally strong?')
    print(model1.t_test('onset_sd = wake_sd'))
    print('\nCombined effect of onset_sd and wake_sd (should match consistency_sd in the main model)')
    print(model1.t_test('onset_sd + wake_sd = 0'))

    # onset_sd and wake_sd are strongly correlated, so also fit them one at a time.
    print(f"\nCorrelation onset_sd / wake_sd: {df['onset_sd'].corr(df['wake_sd']):.2f}")
    for timing in ('onset_sd', 'wake_sd'):
        single = single_timing_model(df, timing)
        print(f'Duration + {timing}: b = {single.params[timing]:.4f}, '
              f'p = {single.pvalues[timing]:.4f}, R2 = {single.rsquared:.3f}')

    model2 = controls_model(df)
    print('\nModel 2 - Controls: gender and race')
    print(model2.summary())

    model3 = controls_model(df, with_income=True)
    print('\nModel 3 - Controls: gender, race and parental income')
    print(model3.summary())

    print('\nScale: 1 SD in minutes, and do irregular sleepers sleep less?')
    print(f"SD duration = {df['duration'].std():.1f} min, SD consistency_sd = {df['consistency_sd'].std():.1f} min, "
          f"SD gpa = {df['gpa'].std():.3f}")
    r, p = pearsonr(df['duration'], df['consistency_sd'])
    print(f'Correlation duration / consistency_sd: r = {r:.2f}, p = {p:.3f}')

    print('\nSensitivity checks (main RQ4 model, standardized coefficients)')
    print(sensitivity_checks(sensitivity_models()).round(4).to_string())
