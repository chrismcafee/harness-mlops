import tomllib
import unittest
from pathlib import Path

from jobs import dropout, features
from lib.tables import Tables

CONFIG = tomllib.loads(Path("jobs.toml").read_text())


class Jobs(unittest.TestCase):
    def test_features_has_one_row_for_each_patient(self):
        rows = features.run(CONFIG["features"], Tables("unused"))
        self.assertEqual(len({row["patient_id"] for row in rows}), len(rows))

    def test_a_risk_is_between_0_and_1(self):
        rows = dropout.run(CONFIG["dropout"], Tables("unused"))
        self.assertTrue(all(0 <= row["risk"] <= 1 for row in rows))
