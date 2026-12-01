from scipy.stats import linregress
import statsmodels.formula.api as smf
from sleep_data import load_data

def duration_model(df):
    '''
    Fit a linear regression model to examine the relationship between 
    avg sleep duration and GPA.

    Returns fitted regression results: slope, intercept, 
    rvalue (correlation coefficient), pvalue and stderr.
    '''

    # convert duration from minutes to hours 
    x = df["duration"] / 60
    y = df["gpa"]

    model = linregress(x, y)

    return model


def consistency_model(df):
    '''
    Fit a linear regression model to examine the relationship between 
    sleep consistency and GPA.

    Returns fitted regression results: slope, intercept, 
    rvalue (correlation coefficient), pvalue and stderr.
    '''

    # convert consistency_sd from minutes to hours
    x = df["consistency_sd"] / 60
    y = df["gpa"]

    model = linregress(x, y)

    return model


def combined_model(df):
    '''
    Fit a multiple linear regression model to examine the relationship
    between sleep duration, sleep consistency and GPA.

    Returns the fitted regression model, including coefficients,
    p-values, standard errors and measures of model fit.
    '''

    data = df.copy()

    # convert both duration and consistency from minutes to hours
    data["duration"] = data["duration"] / 60
    data["consistency_sd"] = data["consistency_sd"] / 60

    model = smf.ols(formula="gpa ~ duration + consistency_sd", data=data)

    results = model.fit()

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

    results = model.fit()

    return results


if __name__ == "__main__":
    df = load_data(include_holidays=False, min_nights=30)
    
    model1 = duration_model(df)
    model2 = consistency_model(df)
    model3 = combined_model(df)
    model4 = interaction_model(df)



