from pathlib import Path

import matplotlib.pyplot as plt

from sleep_data import load_data
from rq1_models import combined_model
from rq4_models import onset_wake_model, single_timing_model, controls_model, sensitivity_models

FIGURES = Path(__file__).resolve().parent.parent / 'figures'


# shortcut: same helpers as rq2_visualizations.py (not on main yet), move both into one shared file once it is merged
def extract_coefficient(model, predictor):
    '''
    Helper function that accepts a fitted regression model and the name of the predictor that will get visualised.
    The predictor can also be a sum of predictors, e.g. 'onset_sd + wake_sd', to plot their combined effect.

    Returns the coefficient as well as lower and upper error distances.
    '''

    test = model.t_test(predictor)
    coefficient = test.effect[0]
    ci_lower, ci_upper = test.conf_int()[0]

    return coefficient, coefficient - ci_lower, ci_upper - coefficient


def plot_coefficients(models, xlabel, filename):
    '''
    Plot regression coefficients and their 95% confidence intervals for supplied fitted models and predictors.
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
    plt.xlabel(xlabel)

    # reverse the order the models are shown so that the first model is at the top
    plt.gca().invert_yaxis()
    plt.tight_layout()
    FIGURES.mkdir(exist_ok=True)
    plt.savefig(FIGURES / filename, dpi=300)
    plt.show()


if __name__ == "__main__":
    df = load_data(include_holidays=False, min_nights=30)

    main = combined_model(df)
    gender_race = controls_model(df)
    income = controls_model(df, with_income=True)
    sensitivity = sensitivity_models()

    # Self-check: the plotted error bars are the model's own 95% confidence interval.
    coefficient, lower_error, upper_error = extract_coefficient(main, 'consistency_sd')
    ci_lower, ci_upper = main.conf_int().loc['consistency_sd']
    assert abs((coefficient - lower_error) - ci_lower) < 1e-12 and abs((coefficient + upper_error) - ci_upper) < 1e-12

    # 1. Does the consistency effect survive control variables and different data choices?
    robustness = [
        (main, "consistency_sd", "Main model"),
        (gender_race, "consistency_sd", "+ gender, race"),
        (income, "consistency_sd", "+ gender, race, income"),
        (sensitivity['holidays included'], "consistency_sd", "Holidays included"),
        (sensitivity['min_nights = 15'], "consistency_sd", "Min. 15 nights"),
        (sensitivity['min_nights = 60'], "consistency_sd", "Min. 60 nights"),
        (sensitivity['longest sleep per day'], "consistency_sd", "Longest sleep per day"),
    ]
    plot_coefficients(robustness, "Estimated GPA difference per SD more sleep timing variability",
                      "rq4_consistency_robustness.png")

    # 2. The same models for duration: it loses significance once background is controlled for.
    duration = [(model, "duration", label) for model, _, label in robustness]
    plot_coefficients(duration, "Estimated GPA difference per SD more sleep duration",
                      "rq4_duration_robustness.png")

    # 3. Bedtime vs. wake-time variability: correlated 0.95, so together the model can't split the effect
    #    between them (wide bars), but their combined effect is as clear as consistency_sd.
    onset_wake = onset_wake_model(df)
    timing = [
        (single_timing_model(df, "onset_sd"), "onset_sd", "Bedtime variability (alone)"),
        (single_timing_model(df, "wake_sd"), "wake_sd", "Wake-time variability (alone)"),
        (onset_wake, "onset_sd", "Bedtime variability (both)"),
        (onset_wake, "wake_sd", "Wake-time variability (both)"),
        (onset_wake, "onset_sd + wake_sd", "Bedtime + wake-time (combined effect)"),
    ]
    plot_coefficients(timing, "GPA difference per SD more variability (at equal duration)",
                      "rq4_onset_vs_wake.png")
