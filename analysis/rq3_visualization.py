import matplotlib.pyplot as plt

from plots import FIGURES, SERIES, plot_paired_coefficients
from rq3_models import combined_rq3_model
from sleep_data import load_rq3_data

## RQ3: Is sleep during exam periods more strongly associated with performance than sleep during teaching periods?


def plot_rq3_coeff(model3):
    """
    Plot the standardized exam and teaching period coefficients of the combined RQ3 model with 95% CIs,
    plus the exam - teaching difference, which is the actual RQ3 test (CI crossing 0 = H0 not rejected).
    Same style as the RQ4 slide figure: green = timing variability, blue = duration, open dot = not significant.
    """
    rows = [
        ("Exam period", model3, {'variability': 'exam_consistency_sd', 'duration': 'exam_duration'}),
        ("Teaching period", model3, {'variability': 'teaching_consistency_sd', 'duration': 'teaching_duration'}),
        ("Exam - teaching\n(RQ3 test)", model3, {'variability': 'exam_consistency_sd - teaching_consistency_sd',
                                                'duration': 'exam_duration - teaching_duration'}),
    ]
    plot_paired_coefficients(rows, "Estimated GPA difference per SD (95% CI, clustered by student),\nopen dot = not significant",
                             "rq3_exam_vs_teaching.png", height=4.5)


def plot_rq3_means(df):
    """
    Plot mean and standard deviation of sleep duration and consistency
    comparing exam and teaching periods. Error bars are +-1 SD across student-semesters
    (the spread between students), not confidence intervals.
    """
    fig, axes = plt.subplots(1, 2, figsize=(8, 4))
    periods = ['Exam', 'Teaching']
    colors = {key: color for key, _, color in SERIES}

    # left plot: mean sleep duration (hrs) +- 1 SD
    dur_means = [df['exam_duration'].mean() / 60, df['teaching_duration'].mean() / 60]
    dur_stds = [df['exam_duration'].std() / 60, df['teaching_duration'].std() / 60]
    axes[0].bar(periods, dur_means, yerr=dur_stds, width=0.5, alpha=0.8, capsize=5, color=colors['duration'])
    axes[0].set_ylabel('Mean sleep duration (hrs, ±1 SD)')
    axes[0].set_title('Sleep duration by period')

    # right plot: mean sleep consistency SD (hrs) +- 1 SD
    sd_means = [df['exam_consistency_sd'].mean() / 60, df['teaching_consistency_sd'].mean() / 60]
    sd_stds = [df['exam_consistency_sd'].std() / 60, df['teaching_consistency_sd'].std() / 60]
    axes[1].bar(periods, sd_means, yerr=sd_stds, width=0.5, alpha=0.8, capsize=5, color=colors['variability'])
    axes[1].set_ylabel('Sleep timing variability (hrs, ±1 SD)')
    axes[1].set_title('Sleep timing variability by period')

    plt.tight_layout()
    FIGURES.mkdir(exist_ok=True)
    plt.savefig(FIGURES / 'rq3_means.png', dpi=300)
    plt.show()


if __name__ == "__main__":
    df3 = load_rq3_data(min_exam_nights=4, min_teaching_nights=30, study_weekend=True)
    model3_rq3 = combined_rq3_model(df3)
    plot_rq3_coeff(model3_rq3)
    plot_rq3_means(df3)
