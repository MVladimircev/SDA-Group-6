"""Main test per research question, corrected for multiple testing (Holm).

One pre-agreed main test per RQ answers its H0. Everything else in the rq*_models.py
scripts (extra models, sensitivity checks) is exploratory and not corrected here.
"""
import pandas as pd
from statsmodels.stats.multitest import multipletests

from rq1_models import combined_model
from rq2_models import duration_change_model
from rq3_models import combined_rq3_model, wald_test_model
from sleep_data import load_data, load_rq2_data, load_rq3_data

ALPHA = 0.05


def main_tests():
    '''
    Fit the main model of each RQ and return one row per RQ with the tested effect,
    its 95% CI, the raw p-value and the number of observations.
    '''

    rows = {}

    # RQ1: is consistency a stronger predictor than duration? Consistency has a negative effect,
    # so duration + consistency_sd = 0 means equally strong (standardized coefficients).
    rq1 = combined_model(load_data())
    test = rq1.t_test('duration + consistency_sd = 0')
    rows['RQ1 consistency stronger than duration'] = (test, rq1.nobs, 'per SD')

    # RQ2: when a student sleeps more than in the previous semester, does their GPA improve too?
    # (first-difference model, per extra hour of sleep; matches the "improvements" wording of RQ2.
    # The mixed and fixed effects models in rq2_models.py are sensitivity checks.)
    _, deltas = load_rq2_data(consecutive_only=True)
    rq2 = duration_change_model(deltas)
    rows['RQ2 change in sleep duration'] = (rq2, rq2.nobs, 'per hour', 'delta_duration')

    # RQ3: is exam-period sleep duration more strongly associated with GPA than teaching-period sleep?
    # The exam period includes the study weekend before the exams (the Mon-Fri window gives the same conclusion).
    rq3 = combined_rq3_model(load_rq3_data(study_weekend=True))
    duration_test, _ = wald_test_model(rq3)
    rows['RQ3 exam vs teaching duration'] = (duration_test, rq3.nobs, 'per SD')

    # RQ4: does sleep timing variability affect GPA when controlling for duration?
    rq4 = combined_model(load_data())
    rows['RQ4 consistency controlling for duration'] = (rq4, rq4.nobs, 'per SD', 'consistency_sd')

    table = {}
    for name, (result, nobs, unit, *predictor) in rows.items():
        if predictor:
            effect = result.params[predictor[0]]
            ci_lower, ci_upper = result.conf_int().loc[predictor[0]]
            p = result.pvalues[predictor[0]]
        else:
            effect = result.effect[0]
            ci_lower, ci_upper = result.conf_int()[0]
            p = float(result.pvalue)
        table[name] = {'effect': effect, 'ci_lower': ci_lower, 'ci_upper': ci_upper,
                       'unit': unit, 'N': int(nobs), 'p': p}
    numeric = ['effect', 'ci_lower', 'ci_upper', 'N', 'p']
    return pd.DataFrame(table).T.astype({col: float for col in numeric}).astype({'N': int})


def holm_correction(table):
    '''
    Add Holm-adjusted p-values and the decision on each H0 to the main-test table.
    '''

    table = table.copy()
    reject, p_holm, _, _ = multipletests(table['p'], alpha=ALPHA, method='holm')
    table['p_holm'] = p_holm
    table['H0'] = ['rejected' if r else 'not rejected' for r in reject]
    return table


if __name__ == "__main__":
    # Self-check Holm on a textbook example: sorted p-values are compared to 0.05/4, 0.05/3, 0.05/2, 0.05/1.
    check = holm_correction(pd.DataFrame({'p': [0.001, 0.02, 0.03, 0.12]}))
    assert check['H0'].tolist() == ['rejected', 'not rejected', 'not rejected', 'not rejected']
    assert abs(check['p_holm'].iloc[0] - 0.004) < 1e-12

    results = holm_correction(main_tests())
    assert len(results) == 4 and results['p_holm'].ge(results['p']).all()

    pd.set_option('display.width', 200)
    print(results.round({'effect': 3, 'ci_lower': 3, 'ci_upper': 3, 'p': 4, 'p_holm': 4}).to_string())
