"""Lab results by patient."""


def latest(labs, name):
    found = {}
    for row in sorted(labs, key=lambda row: row["drawn_on"]):
        if row["lab"] == name:
            found[row["patient_id"]] = row
    return found
