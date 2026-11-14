from pipelines import features, patients, site_report


def test_one_row_for_each_site():
    report = site_report.build(features.build(patients()))
    assert report["site_id"].is_unique and set(report["site_id"]) == set(patients()["site_id"])


def test_recorded_inputs_are_counted():
    report = site_report.build(features.build(patients()))
    assert report["inputs_recorded"].gt(0).all()
