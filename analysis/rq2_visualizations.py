import matplotlib.pyplot as plt

from sleep_data import load_rq2_data
from rq2_models import (duration_change_model, consistency_change_model, combined_change_model, mixed_effects_model, fixed_effects_model, check_models)

def extract_coefficient(model, predictor):
    '''
    Helper function that accepts a fitted regression model and the name of the predictor that will get visualised. 

    Returns the coefficient as well as lower and upper error distances.
    '''

    coefficient = model.params[predictor]
    ci_lower, ci_upper = model.conf_int().loc[predictor]

    lower_error = coefficient - ci_lower
    upper_error = ci_upper - coefficient

    return coefficient, lower_error, upper_error

def plot_coefficients(models, xlabel, filename):
    '''
    Plot regression coefficients and their 95% confidence intervals for supplied fitted models and predictors.
    '''

    coefficients = []
    lower_errors = []
    upper_errors = []
    labels = []

    # store the coeficients, lower and upper errors, and labels to use for plotting
    for model, predictor, label in models:
        coefficient, lower_error, upper_error = extract_coefficient(model, predictor)

        coefficients.append(coefficient)
        lower_errors.append(lower_error)
        upper_errors.append(upper_error)
        labels.append(label)

    plt.figure(figsize=(8, 3.5))
    plt.errorbar(x=coefficients, y=labels, xerr=[lower_errors, upper_errors], fmt='o', capsize=5)
    plt.xlim(-0.16, 0.16)
    plt.axvline(x=0, color='grey', linestyle='--')
    plt.xlabel(xlabel)
    
    # reverse the order the models are shown so that model 1 is at the top
    plt.gca().invert_yaxis()
    plt.tight_layout()
    plt.savefig(filename, dpi=300)
    plt.show()


if __name__ == "__main__":
    panel, deltas = load_rq2_data(consecutive_only=True)

    model1 = duration_change_model(deltas)
    model2 = consistency_change_model(deltas)
    model3 = combined_change_model(deltas)
    model4 = mixed_effects_model(panel)
    model5 = fixed_effects_model(panel)
    check_models(panel, deltas, model1, model2, model3, model4, model5)
    
    duration_models = [
        (model1, "delta_duration", "M1 - Duration change"),
        (model3, "delta_duration", "M3 - Combined change"),
        (model4, "duration_within", "M4 - Mixed effects"),
        (model5, "duration", "M5 - Fixed effects")
    ]

    plot_coefficients(duration_models, "Estimated GPA difference per additional hour of sleep", "figures/rq2_duration.png")

    consistency_models = [
    (model2, "delta_consistency_sd", "M2 - Consistency change"),
    (model3, "delta_consistency_sd", "M3 - Combined change"),
    (model4, "consistency_sd_within", "M4 - Mixed effects"),
    (model5, "consistency_sd", "M5 - Fixed effects")
]

    plot_coefficients(consistency_models, "Estimated GPA difference per additional hour of sleep timing variability", "figures/rq2_consistency.png")

    within_between_models = [
    (model4, "duration_within", "Duration - Within"),
    (model4, "duration_mean", "Duration - Between"),
    (model4, "consistency_sd_within", "Variability - Within"),
    (model4, "consistency_sd_mean", "Variability - Between")
]

    plot_coefficients(within_between_models,"Estimated GPA difference per hour", "figures/rq2_within_between.png")