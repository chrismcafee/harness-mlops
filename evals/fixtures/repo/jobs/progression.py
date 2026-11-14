"""Predicts each patient's change in score_a over 12 months."""
from lib import visits
from lib.model import bagged
from lib.tables import raw

COLUMNS = ("age", "score_a", "score_b", "glucose")


def run(job, tables):
    seen = visits.by_patient(raw("visits"))
    starts = {row["patient_id"]: row["start_date"] for row in raw("patients")}
    features = tables.read("features")
    known = [float(row["glucose"]) for row in features if row["glucose"]]
    middle = sorted(known)[len(known) // 2]
    xs = [[1.0] + [float(row[name] or middle) for name in COLUMNS] for row in features]
    ys = [float(visits.follow_up(seen[row["patient_id"]], starts[row["patient_id"]], 365)["score_a"]) - float(row["score_a"]) for row in features]
    weights = bagged(xs, ys, job["rounds"])
    return [{"patient_id": row["patient_id"], "study": row["study"], "change_m12": round(sum(w * v for w, v in zip(weights, x, strict=True)), 4)}
            for row, x in zip(features, xs, strict=True)]
