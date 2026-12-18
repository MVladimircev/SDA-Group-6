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


# Same colours on every slide: green = sleep timing variability, blue = sleep duration.
SERIES = [('variability', 'Sleep timing variability', '#0e7a46'), ('duration', 'Sleep duration', '#1f6fa8')]


def p_value(model, predictor):
    '''
    p-value of a predictor, or of a sum or difference like 'exam_duration - teaching_duration'.
    '''

    if predictor in model.params.index:
        return model.pvalues[predictor]
    return float(model.t_test(predictor).pvalue)


def plot_paired_coefficients(rows, xlabel, filename, height=6):
    '''
    Plot sleep timing variability (green) and sleep duration (blue) side by side per row, with 95% CIs.
    Filled dot = significant (p < 0.05), open dot = not significant.

    rows: list of (label, fitted model, {'variability': predictor, 'duration': predictor}), shown top to bottom.
    Saves the figure to figures/<filename>.
    '''

    with plt.rc_context({'font.size': 13}):
        fig, ax = plt.subplots(figsize=(10, height))
        for offset, (key, label, color) in zip((-0.17, 0.17), SERIES):
            # Invisible point that only provides a filled legend entry, whatever the first row's significance.
            ax.errorbar(float('nan'), float('nan'), xerr=[[0], [0]], fmt='o', color=color, markersize=8, capsize=4,
                        label=label)
            for i, (_, model, predictors) in enumerate(rows):
                coefficient, lower_error, upper_error = extract_coefficient(model, predictors[key])
                filled = p_value(model, predictors[key]) < 0.05
                ax.errorbar(coefficient, i + offset, xerr=[[lower_error], [upper_error]], fmt='o', color=color,
                            markerfacecolor=color if filled else 'white', markersize=8, capsize=4)
        ax.axvline(x=0, color='grey', linestyle='--')
        ax.set_yticks(range(len(rows)), [label for label, _, _ in rows])
        ax.invert_yaxis()
        ax.set_xlabel(xlabel)
        ax.legend(loc='lower center', bbox_to_anchor=(0.5, 1), ncol=2, frameon=False)
        plt.tight_layout()
        FIGURES.mkdir(exist_ok=True)
        plt.savefig(FIGURES / filename, dpi=300, bbox_inches='tight')
        plt.show()
