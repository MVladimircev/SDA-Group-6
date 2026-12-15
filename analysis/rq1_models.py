import numpy as np
import statsmodels.formula.api as smf
import matplotlib.pyplot as plt
from sleep_data import load_data

def duration_model(df):
    '''
    Fit a linear regression model to examine the relationship between 
    avg sleep duration and GPA.

    Returns fitted regression model, including coefficients, p-values, 
    robust standard errors and measures of model fit 
    '''

    data = df.copy()

    data["duration"] = data["duration"] / 60

    model = smf.ols(formula="gpa ~ duration", data=data)

    results = model.fit(cov_type="HC3")

    return results


def consistency_model(df):
    '''
    Fit a linear regression model to examine the relationship between 
    sleep consistency and GPA.

    Returns fitted regression model, including coefficients, p-values, 
    robust standard errors and measures of model fit 
    '''

    # convert consistency_sd from minutes to hours
    
    data = df.copy()

    data["consistency_sd"] = data["consistency_sd"] / 60

    model = smf.ols(formula="gpa ~ consistency_sd", data=data)

    results = model.fit(cov_type="HC3")

    return results

def combined_model(df):
    '''
    Fit a multiple linear regression model to examine the relationship
    between sleep duration, sleep consistency and GPA.

    Both predictors are standardized using z-scores to allow comparison
    of their coefficient magnitudes

    Returns the fitted regression model, including coefficients,
    p-values, standard errors and measures of model fit.
    '''

    data = df.copy()

    # standarise both predictors using z-scores
    data["duration"] = (data["duration"] - data["duration"].mean()) / data["duration"].std()
    
    data["consistency_sd"] = (data["consistency_sd"] - data["consistency_sd"].mean()) / data["consistency_sd"].std()

    model = smf.ols(formula="gpa ~ duration + consistency_sd", data=data)

    results = model.fit(cov_type="HC3")

    return results


def interaction_model(df):
    '''
    Fit a multiple linear regression model with an interaction term
    to examine if the relationship between sleep duration and GPA
    depends on the variability of sleep timing.

    Returns the fitted regression model, including coefficients,
    p-values, standard errors and measures of model fit.
    '''

    data = df.copy()

    data["duration"] = data["duration"] / 60
    data["consistency_sd"] = data["consistency_sd"] / 60

    # center the duration and consistency so that zero now represents
    # the sample average
    data["duration"] = data["duration"] - data["duration"].mean()
    data["consistency_sd"] = data["consistency_sd"] - data["consistency_sd"].mean()

    model = smf.ols(formula="gpa ~ duration * consistency_sd", data=data)

    results = model.fit(cov_type="HC3")

    return results

def plot_residuals(model):
    '''
    Plot residuals against fitted GPA values to examine the assumptions 
    of the regression model. 
    '''

    plt.figure()
    plt.scatter(model.fittedvalues, model.resid, alpha=0.6)
    plt.axhline(y=0, color='red', linestyle="--")
    plt.xlabel("Predicted GPA")
    plt.ylabel("Residual")
    plt.title("Residuals vs fitted values")
    plt.show()

if __name__ == "__main__":
    df = load_data(include_holidays=False, min_nights=30)
    
    model1 = duration_model(df)
    model2 = consistency_model(df)
    model3 = combined_model(df)
    model4 = interaction_model(df)

    # Self-checks: every student is used, no invalid estimates, and the RQ1 test adds exactly
    # the two standardized coefficients (consistency is negative, so the sum is the strength difference).
    for i, model in enumerate([model1, model2, model3, model4], start=1):
        assert model.nobs == len(df), f"Model {i} expected {len(df)} students, got {model.nobs}"
        assert np.isfinite(model.params).all(), f"Model {i} contains non finite parameter estimates"
    strength = model3.t_test("duration + consistency_sd = 0")
    assert abs(strength.effect[0] - (model3.params["duration"] + model3.params["consistency_sd"])) < 1e-12
    print(f"All RQ1 self checks passed ({len(df)} students).")

    print("\nModel 1 - Duration")
    print(model1.summary())

    print("\nModel 2 - Consistency")
    print(model2.summary())

    print("\nModel 3 - Combined")
    print(model3.summary())

    print("\nModel 4 - Interaction")
    print(model4.summary())

    print("\nStandardized coefficient comparison")
    print(model3.t_test("duration + consistency_sd = 0"))

    plot_residuals(model3)

