from pipelines import features, patients


def test_features_are_for_known_patients():
    table = features.build(patients())
    assert set(table["patient_id"]) <= set(patients()["patient_id"])


def test_features_have_the_keys_then_the_inputs():
    table = features.build(patients())
    assert list(table.columns[:3]) == features.KEYS and set(features.INPUTS) <= set(table.columns)
