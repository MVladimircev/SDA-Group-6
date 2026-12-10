import statsmodels.formula.api as smf
from sleep_data import load_rq3_data

def standardize(df, cols):
    """Convert raw data (min) into z-score standardized"""
    data = df.copy()
    for col in cols:
        data[col] = (data[col] - data[col].mean()) / data[col].std()
    return data

def exam_teaching_duration_model(df):
    """
    Model 1: Compare exam vs teaching period sleep duration on GPA.
    Returns: fitted regression model, including coefficients,
    p-values, standard errors and measures of model fit.
    """
    data = standardize(df, ['exam_duration', 'teaching_duration'])
    model = smf.ols(formula='gpa ~ exam_duration + teaching_duration', data=data)
    results = model.fit(cov_type='HC3')
    return results

def exam_teaching_consistency_model(df):
    """
    Model 2: Compare exam vs teaching period sleep consistency on GPA
    Returns: fitted regression model, including coefficients,
    p-values, standard errors and measures of model fit.
    """
    data = standardize(df, ['exam_consistency_sd', 'teaching_consistency_sd'])
    model = smf.ols(formula='gpa ~ exam_consistency_sd + teaching_consistency_sd', data=data)
    results = model.fit(cov_type='HC3')
    return results

def combined_rq3_model(df):
    """
    Model 3: Control for both duration and consistency across exam and teaching periods
    Returns: fitted regression model, including coefficients,
    p-values, standard errors and measures of model fit.
    """
    data = standardize(df, ['exam_duration', 'teaching_duration', 'exam_consistency_sd', 'teaching_consistency_sd'])
    model = smf.ols(formula='gpa ~ exam_duration + teaching_duration + exam_consistency_sd + teaching_consistency_sd', data=data)
    results = model.fit(cov_type='HC3')
    return results

def wald_test_model(model3):
    """
    Run Wald tests comparing exam vs teaching period coefficients
    Returns: 
    """
    duration_test = model3.t_test('exam_duration = teaching_duration')
    consistency_sd_test = model3.t_test('exam_consistency_sd = teaching_consistency_sd')
    return duration_test, consistency_sd_test

if __name__ == "__main__":
    df = load_rq3_data(min_exam_nights=4, min_teaching_nights=30, study_weekend=False)
    
    model1 = exam_teaching_duration_model(df)
    model2 = exam_teaching_consistency_model(df)
    model3 = combined_rq3_model(df)

    print("\nModel 1 - Duration Only")
    print(model1.summary())

    print("\nModel 2 - Consistency Only")
    print(model2.summary())

    print("\nModel 3 - Combined: Exam vs Teaching")
    print(model3.summary())

    duration_test, consistency_test = wald_test_model(model3)
    print("\nWald Test: exam_duration = teaching_duration")
    print(duration_test)
    print("\nWald Test: exam_consistency_sd = teaching_consistency_sd")
    print(consistency_test)