from plots import plot_coefficients
from rq1_models import combined_model
from sleep_data import load_data

## RQ1: Is sleep consistency a stronger predictor of academic performance than average sleep duration?


if __name__ == "__main__":
    df1 = load_data(include_holidays=False, min_nights=30)
    model3_rq1 = combined_model(df1)

    # Consistency has a negative effect, so 'duration + consistency_sd' is the difference in strength:
    # below 0 means consistency is the stronger predictor. Its CI crossing 0 means H0 is not rejected.
    rq1_rows = [
        (model3_rq1, "duration", "Sleep duration"),
        (model3_rq1, "consistency_sd", "Sleep timing variability"),
        (model3_rq1, "duration + consistency_sd", "Strength difference (0 = equal)"),
    ]
    plot_coefficients(rq1_rows, "GPA difference per SD (95% CI)", "rq1_duration_vs_consistency.png")
