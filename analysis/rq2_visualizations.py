from plots import plot_coefficients
from sleep_data import load_rq2_data
from rq2_models import (duration_change_model, consistency_change_model, combined_change_model, mixed_effects_model, fixed_effects_model, check_models)

# Same x-axis range for all RQ2 figures, so they can be compared side by side.
RQ2_XLIM = (-0.16, 0.16)


if __name__ == "__main__":
    panel, deltas = load_rq2_data(consecutive_only=True)

    model1 = duration_change_model(deltas)
    model2 = consistency_change_model(deltas)
    model3 = combined_change_model(deltas)
    model4 = mixed_effects_model(panel)
    model5 = fixed_effects_model(panel)
    check_models(panel, deltas, model1, model2, model3, model4, model5)
    
    duration_models = [
        (model1, "delta_duration", "M1 - Duration change (main test)"),
        (model3, "delta_duration", "M3 - Combined change"),
        (model4, "duration_within", "M4 - Mixed effects"),
        (model5, "duration", "M5 - Fixed effects")
    ]

    plot_coefficients(duration_models, "Estimated GPA difference per additional hour of sleep", "rq2_duration.png", xlim=RQ2_XLIM)

    consistency_models = [
    (model2, "delta_consistency_sd", "M2 - Consistency change"),
    (model3, "delta_consistency_sd", "M3 - Combined change"),
    (model4, "consistency_sd_within", "M4 - Mixed effects"),
    (model5, "consistency_sd", "M5 - Fixed effects")
]

    plot_coefficients(consistency_models, "Estimated GPA difference per additional hour of sleep timing variability", "rq2_consistency.png", xlim=RQ2_XLIM)

    within_between_models = [
    (model4, "duration_within", "Duration - Within"),
    (model4, "duration_mean", "Duration - Between"),
    (model4, "consistency_sd_within", "Variability - Within"),
    (model4, "consistency_sd_mean", "Variability - Between")
]

    plot_coefficients(within_between_models,"Estimated GPA difference per hour", "rq2_within_between.png", xlim=RQ2_XLIM)