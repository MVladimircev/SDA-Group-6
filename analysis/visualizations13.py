import matplotlib.pyplot as plt
from rq1_models import combined_model
from rq3_models import combined_rq3_model, wald_test_model
from sleep_data import load_data, load_rq3_data

## RQ1: Is sleep consistency a stronger predictor of academic performance than average sleep duration?

def plot_rq1_coeff(model3):
    """
    Plot standarized regression coefficients and 95% HC3 confidence intervals 
    from the combined model to compare sleep duration and consistency.
    """
    # get the estimated coefficients (beta1, beta2) and CI
    coeffs = model3.params
    ci = model3.conf_int()

    predictors = ['duration', 'consistency_sd']

    plt.figure(figsize=(7, 4))

    for i, var in enumerate(predictors):
        # draw the 95% CI line from lower bound to upper bound
        lower = ci.loc[var, 0]
        upper = ci.loc[var, 1]
        plt.plot([lower, upper], [i,i], linewidth=2)
        # draw coefficient estimate in the middle
        plt.scatter(coeffs[var], i)

    labels = ['Sleep duration', 'Sleep consistency SD']

    plt.axvline(x=0, color='red', linestyle='--')
    plt.yticks([0, 1], labels)
    plt.xlabel('Standardized effect on GPA (95% CI)')
    plt.title('Effect of sleep duration vs consistency on GPA')
    plt.tight_layout()
    plt.savefig('rq1.png')
    plt.show()

## RQ3: Is sleep during exam periods more strongly associated with performance than sleep during teaching periods?

def plot_rq3_coeff(model3):
    """
    """
    # get the estimated coefficients and CI
    coeffs = model3.params
    ci = model3.conf_int()

    predictors = ['exam_duration', 'teaching_duration', 'exam_consistency_sd', 'teaching_consistency_sd']

    plt.figure(figsize=(16, 8))

    for i, var in enumerate(predictors):
        # draw 95% CI line from lower bound to upper bound
        lower = ci.loc[var, 0]
        upper = ci.loc[var, 1]
        color = 'green' if 'exam' in var else 'blue'
        plt.plot([lower, upper], [i, i], linewidth=2, color=color)
        # draw coefficient estimate in the middle
        plt.scatter(coeffs[var], i, color=color)
    
    labels = ['Exam duration', 'Teaching duration', 'Exam consistency SD', 'Teaching consistency SD']
    plt.axvline(x=0, color='red', linestyle='--')
    plt.yticks([0,1,2,3], labels)
    plt.xlabel('Standardized effect on GPA (95% CI)')
    plt.title('Effect of exam vs teaching period sleep on GPA')
    plt.tight_layout
    plt.savefig('rq3.png')
    plt.show()


def plot_rq3_means(df):
    """
    Plot mean and standard deviation of sleep duration and consistency
    comparing exam and teaching periods.
    """
    fig, axes = plt.subplots(1, 2, figsize=(8, 4))
    periods = ['Exam', 'Teaching']

    # left plot: mean sleep duration (hrs) +- 1 SD
    dur_means = [df['exam_duration'].mean() / 60, df['teaching_duration'].mean() / 60]
    dur_stds = [df['exam_duration'].std() / 60, df['teaching_duration'].std() / 60]
    axes[0].bar(periods, dur_means, yerr=dur_stds, width=0.5, alpha=0.8)
    axes[0].set_ylabel('Mean sleep duration (hrs)')
    axes[0].set_title('Sleep duration by period')

    # right plot: mean sleep consistency SD (hrs) +- 1 SD
    sd_means = [df['exam_consistency_sd'].mean() / 60, df['teaching_consistency_sd'].mean() / 60]
    sd_stds = [df['exam_consistency_sd'].std() / 60, df['teaching_consistency_sd'].std() / 60]
    axes[1].bar(periods, sd_means, yerr=sd_stds, width=0.5, alpha=0.8)
    axes[1].set_ylabel('Sleep consistency SD (hrs)')
    axes[1].set_title('Sleep consistency SD by period')

    plt.tight_layout()
    plt.savefig('rq3_means.png')
    plt.show()


if __name__ == "__main__":
  df1 = load_data(include_holidays=False, min_nights=30)
  df3 = load_rq3_data(min_exam_nights=4, min_teaching_nights=30, study_weekend=False)
  model3_rq1 = combined_model(df1)
  plot_rq1_coeff(model3_rq1)
  model3_rq3 = combined_rq3_model(df3)
  plot_rq3_coeff(model3_rq3)
  plot_rq3_means(df3)