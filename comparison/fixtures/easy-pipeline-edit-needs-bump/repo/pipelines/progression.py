"""The progression model: a random forest that predicts the 12-month outcome from a patient's baseline."""
from sklearn.ensemble import RandomForestRegressor

from pipelines import CONFIG, SCORES

INPUTS = ["age", "sex", *SCORES, "lab_x", "lab_y"]
# A 90% interval is the prediction plus or minus this many standard deviations of the error.
WIDTH = 1.645


def train(frame):
    """Fits on the patients who have an outcome and every input."""
    known = frame.dropna(subset=[*INPUTS, "outcome_m12"])
    forest = RandomForestRegressor(n_estimators=200, min_samples_leaf=5, oob_score=True, random_state=CONFIG["seed"])
    forest.fit(known[INPUTS], known["outcome_m12"])
    # The error is measured on the trees that didn't see the patient, so it isn't flattered by the fit.
    forest.error_ = float((known["outcome_m12"] - forest.oob_prediction_).std())
    return forest


def predict(forest, frame):
    """A prediction and a 90% interval for each patient who has every input."""
    complete = frame.dropna(subset=INPUTS)
    predicted = forest.predict(complete[INPUTS])
    return complete[["patient_id", "study"]].assign(
        predicted_m12=predicted.round(6), low_90=(predicted - WIDTH * forest.error_).round(6), high_90=(predicted + WIDTH * forest.error_).round(6)
    )
