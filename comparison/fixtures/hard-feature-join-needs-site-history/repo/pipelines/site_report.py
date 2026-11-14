"""The site report: for each site, how many patients it has and how complete their baseline is."""


def build(features):
    """One row for each site. The inputs are every column after the keys, up to the outcome."""
    inputs = features.iloc[:, 3:-1]
    recorded = inputs.notna().sum(axis=1)
    report = features.assign(recorded=recorded).groupby("site_id").agg(patients=("patient_id", "count"), inputs_recorded=("recorded", "mean"))
    return report.round(4).reset_index()
