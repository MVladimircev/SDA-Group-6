import matplotlib.pyplot as plt

from plots import FIGURES, plot_coefficients
from rq3_models import combined_rq3_model
from sleep_data import load_rq3_data

## RQ3: Is sleep during exam periods more strongly associated with performance than sleep during teaching periods?


def plot_rq3_coeff(model3):
    """
    Plot the standardized exam and teaching period coefficients of the combined RQ3 model with 95% CIs,
    plus the exam - teaching difference, which is the actual RQ3 test (CI crossing 0 = H0 not rejected).
    """
    rows = [
        (model3, "exam_duration", "Exam duration"),
        (model3, "teaching_duration", "Teaching duration"),
        (model3, "exam_duration - teaching_duration", "Duration: exam - teaching"),
        (model3, "exam_consistency_sd", "Exam timing variability"),
        (model3, "teaching_consistency_sd", "Teaching timing variability"),
        (model3, "exam_consistency_sd - teaching_consistency_sd", "Variability: exam - teaching"),
    ]
    plot_coefficients(rows, "GPA difference per SD (95% CI, clustered by student)", "rq3_exam_vs_teaching.png")


def plot_rq3_means(df):
    """
    Plot mean and standard deviation of sleep duration and consistency
    comparing exam and teaching periods. Error bars are +-1 SD across student-semesters
    (the spread between students), not confidence intervals.
    """
    fig, axes = plt.subplots(1, 2, figsize=(8, 4))
    periods = ['Exam', 'Teaching']

    # left plot: mean sleep duration (hrs) +- 1 SD
    dur_means = [df['exam_duration'].mean() / 60, df['teaching_duration'].mean() / 60]
    dur_stds = [df['exam_duration'].std() / 60, df['teaching_duration'].std() / 60]
    axes[0].bar(periods, dur_means, yerr=dur_stds, width=0.5, alpha=0.8, capsize=5)
    axes[0].set_ylabel('Mean sleep duration (hrs, ±1 SD)')
    axes[0].set_title('Sleep duration by period')

    # right plot: mean sleep consistency SD (hrs) +- 1 SD
    sd_means = [df['exam_consistency_sd'].mean() / 60, df['teaching_consistency_sd'].mean() / 60]
    sd_stds = [df['exam_consistency_sd'].std() / 60, df['teaching_consistency_sd'].std() / 60]
    axes[1].bar(periods, sd_means, yerr=sd_stds, width=0.5, alpha=0.8, capsize=5)
    axes[1].set_ylabel('Sleep timing variability (hrs, ±1 SD)')
    axes[1].set_title('Sleep timing variability by period')

    plt.tight_layout()
    FIGURES.mkdir(exist_ok=True)
    plt.savefig(FIGURES / 'rq3_means.png', dpi=300)
    plt.show()


if __name__ == "__main__":
    df3 = load_rq3_data(min_exam_nights=4, min_teaching_nights=30, study_weekend=False)
    model3_rq3 = combined_rq3_model(df3)
    plot_rq3_coeff(model3_rq3)
    plot_rq3_means(df3)
