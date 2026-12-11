import matplotlib.pyplot as plt
from rq1_models import combined_model
from sleep_data import load_data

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


if __name__ == "__main__":
  df1 = load_data(include_holidays=False, min_nights=30)
  model3_rq1 = combined_model(df1)
  plot_rq1_coeff(model3_rq1)
