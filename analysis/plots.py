"""Shared plotting helpers for the rq*_visualizations.py scripts, so all figures share one style."""
from pathlib import Path

import matplotlib.pyplot as plt

FIGURES = Path(__file__).resolve().parent.parent / 'figures'


def extract_coefficient(model, predictor):
    '''
    Helper function that accepts a fitted regression model and the name of the predictor that will get visualised.
    The predictor can also be a sum or difference of predictors, e.g. 'onset_sd + wake_sd' or
    'exam_duration - teaching_duration', to plot their combined effect or their difference.

    Returns the coefficient as well as lower and upper error distances.
    '''

    if predictor in model.params.index:
        coefficient = model.params[predictor]
        ci_lower, ci_upper = model.conf_int().loc[predictor]
    else:
        # A sum or difference like 'onset_sd + wake_sd' (not supported by mixed models, whose t_test needs a matrix).
        test = model.t_test(predictor)
        coefficient = test.effect[0]
        ci_lower, ci_upper = test.conf_int()[0]

    return coefficient, coefficient - ci_lower, ci_upper - coefficient


def plot_coefficients(models, xlabel, filename, xlim=None):
    '''
    Plot regression coefficients and their 95% confidence intervals for supplied fitted models and predictors.

    models: list of (fitted model, predictor, label) tuples, shown top to bottom.
    xlim: optional (min, max) for the x-axis, e.g. to give several figures the same scale.
    Saves the figure to figures/<filename> (relative to the project, not the working directory).
    '''

    coefficients, lower_errors, upper_errors, labels = [], [], [], []

    for model, predictor, label in models:
        coefficient, lower_error, upper_error = extract_coefficient(model, predictor)
        coefficients.append(coefficient)
        lower_errors.append(lower_error)
        upper_errors.append(upper_error)
        labels.append(label)

    plt.figure(figsize=(8, 0.6 * len(models) + 1.2))
    plt.errorbar(x=coefficients, y=labels, xerr=[lower_errors, upper_errors], fmt='o', capsize=5)
    plt.axvline(x=0, color='grey', linestyle='--')
    if xlim:
        plt.xlim(*xlim)
    plt.xlabel(xlabel)

    # reverse the order the models are shown so that the first model is at the top
    plt.gca().invert_yaxis()
    plt.tight_layout()
    FIGURES.mkdir(exist_ok=True)
    plt.savefig(FIGURES / filename, dpi=300)
    plt.show()
