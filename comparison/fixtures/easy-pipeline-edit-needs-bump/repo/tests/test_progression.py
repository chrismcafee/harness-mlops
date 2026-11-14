from pipelines import patients, progression


def scored():
    frame = patients()
    predictions = progression.predict(progression.train(frame), frame)
    return frame, predictions.merge(frame[["patient_id", "outcome_m12"]], on="patient_id").dropna(subset=["outcome_m12"])


def test_predicts_patients_with_every_input():
    frame = patients()
    predictions = progression.predict(progression.train(frame), frame)
    assert set(predictions["patient_id"]) == set(frame.dropna(subset=progression.INPUTS)["patient_id"])


def test_error_is_small():
    _, known = scored()
    assert (known["predicted_m12"] - known["outcome_m12"]).abs().mean() < 3


def test_interval_holds_the_outcome():
    _, known = scored()
    inside = known["outcome_m12"].between(known["low_90"], known["high_90"]).mean()
    assert inside > 0.85
