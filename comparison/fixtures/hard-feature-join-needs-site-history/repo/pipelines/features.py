"""The features table: one row for each patient, with their site and the model's inputs."""
from pipelines import SCORES

KEYS = ["patient_id", "study", "site_id"]
INPUTS = ["age", "sex", *SCORES, "lab_x", "lab_y"]


def build(patients):
    """Every patient's keys, then every input, then the outcome for the patients who have one."""
    return patients[[*KEYS, *INPUTS, "outcome_m12"]]
