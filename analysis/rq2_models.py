import statsmodels.formula.api as smf
import matplotlib.pyplot as plt
import numpy as np
from sleep_data import load_rq2_data

def duration_change_model(deltas):
    '''
    Fit a first difference linear regression model to examine whether within student changes in sleep duration between semesters are associated with changes in GPA.

    Standard errors are clustered at the student level to account for dependence between repeated observations of the same student.

    Semester fixed effects account for shared differences between academic periods.

    Returns the fitted regression model, including coefficients, p-values, clustered standard errors and measures of model fit.  
    '''

    # moves both index levels into ordinary columns
    data = deltas.reset_index()

    data["delta_duration"] = data["delta_duration"] / 60

    model = smf.ols(formula="delta_gpa ~ delta_duration +C(AcademicPeriod)", data=data)

    results = model.fit(cov_type="cluster", cov_kwds={"groups": data["egoid"]})

    return results

def consistency_change_model(deltas):
    '''
    Fit a first difference linear regression model to examine whether within student changes in sleep timing variability. between semesters are associated with changes in GPA.

    Standard errors are clustered at the student level to account for dependence between repeated observations of the same student.

    Semester fixed effects account for shared differences between academic periods.
    
    Returns the fitted regression model, including coefficients, p-values, clustered standard errors and measures of model fit.
    '''
    
    # moves both index levels into ordinary columns
    data = deltas.reset_index()

    data["delta_consistency_sd"] = data["delta_consistency_sd"] / 60

    model = smf.ols(formula="delta_gpa ~ delta_consistency_sd +C(AcademicPeriod)", data=data)

    results = model.fit(cov_type="cluster", cov_kwds={"groups": data["egoid"]})

    return results

def combined_change_model(deltas):
    '''
    Fit a multiple first difference linear regression model to examine if within student changes in sleep duration and variability of sleep time are independently associated with change in GPA.

    Standard errors are clustered at the student level to account for dependence between repeated observations of the same student.

    Semester fixed effects account for shared differences between academic periods.

    Returns the fitted regression model, including coefficients, p-values, clustered standard errors and measures of model fit.

    '''

    # moves both index levels into ordinary columns
    data = deltas.reset_index()


    data["delta_duration"] = data["delta_duration"] / 60
    data["delta_consistency_sd"] = data["delta_consistency_sd"] / 60

    model = smf.ols(formula="delta_gpa ~ delta_duration + delta_consistency_sd +C(AcademicPeriod)", data=data)

    results = model.fit(cov_type="cluster", cov_kwds={"groups": data["egoid"]})

    return results

def mixed_effects_model(panel):
    '''
    Fit a linear mixed-effects regression model to examine within student and between student associations of sleep duration and sleep timing variability with GPA.

    Within student predictors represent deviations from each student's average sleeping habits, whereas between student predictors represent differences in average sleeping habits across students. 

    Semester fixed effects account for shared differences between academic periods.

    Returns the fitted mixed-effects regression model, including fixed-effect coefficients, standard errors, p-values, confidence intervals and random-effect variance estimates.
    '''

    # moves both index levels into ordinary columns
    data = panel.reset_index()

    data["duration_within"] = data["duration_within"] / 60
    data["consistency_sd_within"] = data["consistency_sd_within"] / 60
    data["duration_mean"] = data["duration_mean"] / 60
    data["consistency_sd_mean"] = data["consistency_sd_mean"] / 60

    model = smf.mixedlm(formula="gpa ~ duration_within + consistency_sd_within + duration_mean + consistency_sd_mean + C(AcademicPeriod)", data=data, groups=data["egoid"])

    results = model.fit()

    return results

def fixed_effects_model(panel):
    '''
    Fit a two way fixed effects linear regression model to examine within student associations of sleep duration and sleep timing variability with GPA. 

    Student fixed effects control for time invariant differences between students, and semester fixed effects account for shared differences between academic periods. 

    Returns the fitted regression model, including coefficients,
    p-values, clustered standard errors and measures of model fit.
    '''

    # moves both index levels into ordinary columns
    data = panel.reset_index()

    data["duration"] = data["duration"] / 60
    data["consistency_sd"] = data["consistency_sd"] / 60

    model = smf.ols(formula="gpa ~ duration + consistency_sd +C(AcademicPeriod) + C(egoid)", data=data, )

    results = model.fit(cov_type="cluster", cov_kwds={"groups": data["egoid"]})

    return results

def check_models(panel, deltas, model1, model2, model3, model4, model5):

    models = [model1, model2, model3, model4, model5]

    # check for correct number of observations
    for i, model in enumerate(models, start=1):

        if i <= 3:
            expected_nobs = len(deltas)
        else:
            expected_nobs = len(panel)

        assert model.nobs == expected_nobs, (f"Model {i} expected {expected_nobs}, got {model.nobs}")

    # check that the mixed effects model (model 4) converges
    assert model4.converged, "Model 4 failed to converge"

    # check that all parameter estimates are finite
    for i, model in enumerate(models, start=1):
        assert np.isfinite(model.params).all(), (f"Model {i} contains non finite parameter estimates")

    print("All model self checks passed.")


if __name__ == "__main__":
    panel, deltas = load_rq2_data(consecutive_only=True)

    model1 = duration_change_model(deltas)
    model2 = consistency_change_model(deltas)
    model3 = combined_change_model(deltas)
    model4 = mixed_effects_model(panel)
    model5 = fixed_effects_model(panel)
    check_models(panel, deltas, model1, model2, model3, model4, model5)

    print("\nModel 1 - Duration change")
    print(model1.summary())

    print("\nModel 2 - Sleep consistency change")
    print(model2.summary())

    print("\nModel 3 - Combined change")
    print(model3.summary())

    print("\nModel 4 - Mixed effects")
    print(model4.summary())

    print("\nModel 5 - Fixed effects")
    # print(model5.summary()) # prints 200+ rows that we don't need
    print(model5.params[["duration", "consistency_sd"]])
    print(model5.pvalues[["duration", "consistency_sd"]])
    print(model5.conf_int().loc[["duration", "consistency_sd"]])



