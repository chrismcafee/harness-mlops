from pipelines import features, patients, progression


def scored():
    table = features.build(patients())
    predictions = progression.predict(progression.train(table), table)
    return predictions.merge(table[["patient_id", "outcome_m12"]], on="patient_id").dropna(subset=["outcome_m12"])


def test_every_patient_in_the_features_is_predicted():
    table = features.build(patients())
    predictions = progression.predict(progression.train(table), table)
    assert set(predictions["patient_id"]) == set(table["patient_id"])


def test_error_is_small():
    known = scored()
    assert (known["predicted_m12"] - known["outcome_m12"]).abs().mean() < 3.5


def test_interval_holds_the_outcome():
    known = scored()
    assert known["outcome_m12"].between(known["low_90"], known["high_90"]).mean() > 0.85
