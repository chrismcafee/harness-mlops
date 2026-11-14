"""Counts each site's patients and visits."""
from collections import Counter

from lib import visits
from lib.tables import raw


def run(job, tables):
    seen = visits.by_patient(raw("visits"))
    patients, total = Counter(), Counter()
    for patient in raw("patients"):
        patients[patient["site"]] += 1
        total[patient["site"]] += len(seen[patient["patient_id"]])
    return [{"site": site, "patients": patients[site], "visits": total[site]} for site in sorted(patients)]
