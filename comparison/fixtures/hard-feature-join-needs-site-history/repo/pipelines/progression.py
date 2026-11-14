"""The progression model: a random forest that predicts the 12-month outcome from a patient's baseline."""
from sklearn.ensemble import RandomForestRegressor

from pipelines import CONFIG
from pipelines.features import INPUTS

# A 90% interval is the prediction plus or minus this many standard deviations of the error.
WIDTH = 1.645


def train(features):
    """Fits on the patients who have an outcome. The forest splits on a missing lab itself."""
    known = features.dropna(subset=["outcome_m12"])
    forest = RandomForestRegressor(n_estimators=200, min_samples_leaf=5, oob_score=True, random_state=CONFIG["seed"])
    forest.fit(known[INPUTS], known["outcome_m12"])
    # The error is measured on the trees that didn't see the patient, so it isn't flattered by the fit.
    forest.error_ = float((known["outcome_m12"] - forest.oob_prediction_).std())
    return forest


def predict(forest, features):
    """A prediction and a 90% interval for each row of the features table, stamped with the model's version."""
    predicted = forest.predict(features[INPUTS])
    return features[["patient_id", "study"]].assign(
        predicted_m12=predicted.round(6), low_90=(predicted - WIDTH * forest.error_).round(6), high_90=(predicted + WIDTH * forest.error_).round(6),
        model_version=CONFIG["model_version"],
    )
