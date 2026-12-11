import numpy as np
import statsmodels.formula.api as smf

from rq4_models import standardize
from sleep_data import load_rq3_data


def fit_clustered(formula, data):
    """
    Fit an OLS model with standard errors clustered by student.

    Each student appears once per semester, so rows of the same student are not independent;
    clustering keeps the p-values from coming out too small.
    """
    groups = data.index.get_level_values('egoid')
    return smf.ols(formula, data=data).fit(cov_type='cluster', cov_kwds={'groups': groups})


def exam_teaching_duration_model(df):
    """
    Model 1: Compare exam vs teaching period sleep duration on GPA.
    Returns: fitted regression model, including coefficients,
    p-values, clustered standard errors and measures of model fit.
    """
    data = standardize(df, ['exam_duration', 'teaching_duration'])
    return fit_clustered('gpa ~ exam_duration + teaching_duration', data)


def exam_teaching_consistency_model(df):
    """
    Model 2: Compare exam vs teaching period sleep consistency on GPA
    Returns: fitted regression model, including coefficients,
    p-values, clustered standard errors and measures of model fit.
    """
    data = standardize(df, ['exam_consistency_sd', 'teaching_consistency_sd'])
    return fit_clustered('gpa ~ exam_consistency_sd + teaching_consistency_sd', data)


def combined_rq3_model(df):
    """
    Model 3: Control for both duration and consistency across exam and teaching periods
    Returns: fitted regression model, including coefficients,
    p-values, clustered standard errors and measures of model fit.
    """
    data = standardize(df, ['exam_duration', 'teaching_duration', 'exam_consistency_sd', 'teaching_consistency_sd'])
    return fit_clustered('gpa ~ exam_duration + teaching_duration + exam_consistency_sd + teaching_consistency_sd', data)


def wald_test_model(model3):
    """
    Run Wald tests comparing exam vs teaching period coefficients.
    The duration test is the main RQ3 test: is exam-period sleep more strongly associated with GPA?
    Returns: (duration_test, consistency_test) t-test results with the difference, its CI and p-value.
    """
    duration_test = model3.t_test('exam_duration = teaching_duration')
    consistency_sd_test = model3.t_test('exam_consistency_sd = teaching_consistency_sd')
    return duration_test, consistency_sd_test


if __name__ == "__main__":
    df = load_rq3_data(min_exam_nights=4, min_teaching_nights=30, study_weekend=False)

    model1 = exam_teaching_duration_model(df)
    model2 = exam_teaching_consistency_model(df)
    model3 = combined_rq3_model(df)
    duration_test, consistency_test = wald_test_model(model3)

    # Self-checks: every student-semester is used, one cluster per student, no invalid estimates,
    # and the Wald test compares exactly the two coefficients.
    n_students = df.index.get_level_values('egoid').nunique()
    for i, model in enumerate([model1, model2, model3], start=1):
        assert model.nobs == len(df), f"Model {i} expected {len(df)} rows, got {model.nobs}"
        assert np.isfinite(model.params).all(), f"Model {i} contains non finite parameter estimates"
    assert len(set(model3.model.data.row_labels.get_level_values('egoid'))) == n_students
    difference = model3.params['exam_duration'] - model3.params['teaching_duration']
    assert abs(duration_test.effect[0] - difference) < 1e-12
    print(f"All RQ3 self checks passed ({len(df)} student-semesters, {n_students} students).")

    print("\nModel 1 - Duration Only")
    print(model1.summary())

    print("\nModel 2 - Consistency Only")
    print(model2.summary())

    print("\nModel 3 - Combined: Exam vs Teaching")
    print(model3.summary())

    print("\nWald Test: exam_duration = teaching_duration (main RQ3 test)")
    print(duration_test)
    print("\nWald Test: exam_consistency_sd = teaching_consistency_sd")
    print(consistency_test)
