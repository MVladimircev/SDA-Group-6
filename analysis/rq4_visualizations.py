import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import pearsonr

from sleep_data import load_data
from rq1_models import combined_model
from rq4_models import onset_wake_model, single_timing_model, controls_model, sensitivity_models
from plots import FIGURES, extract_coefficient, plot_coefficients, plot_paired_coefficients


def plot_duration_vs_variability(df, filename):
    '''
    Scatter of sleep duration (hours/night) against sleep timing variability (min), one dot per student,
    with a least-squares line and Pearson r, to show whether irregular sleepers sleep less.
    '''

    x, y = df['consistency_sd'], df['duration'] / 60
    r, p = pearsonr(x, y)
    slope, intercept = np.polyfit(x, y, 1)

    with plt.rc_context({'font.size': 13}):
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.scatter(x, y, color='#444444', alpha=0.6)
        xs = np.array([x.min(), x.max()])
        ax.plot(xs, intercept + slope * xs, color='#0e7a46', linewidth=2)
        ax.set_xlabel('Sleep timing variability (min, higher = less regular)')
        ax.set_ylabel('Sleep duration (hours/night)')
        ax.set_title(f'r = {r:.2f}, p = {p:.3f}, N = {len(df)}')
        plt.tight_layout()
        FIGURES.mkdir(exist_ok=True)
        plt.savefig(FIGURES / filename, dpi=300, bbox_inches='tight')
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

    # 4. Figures 1 and 2 in one graph for the slides, on one scale: variability stays below 0, duration doesn't.
    paired = [(label, model, {'variability': 'consistency_sd', 'duration': 'duration'}) for model, _, label in robustness]
    plot_paired_coefficients(paired, 'Estimated GPA difference per SD (95% CI), open dot = not significant',
                             'rq4_variability_vs_duration.png')

    # 5. Do irregular sleepers sleep less? Only slightly, so duration and timing are largely separate measures.
    plot_duration_vs_variability(df, 'rq4_duration_vs_variability.png')
