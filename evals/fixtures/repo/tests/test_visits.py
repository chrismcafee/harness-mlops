import unittest

from lib.visits import baseline_visit, by_patient


def visit(day):
    return {"patient_id": "p1", "visit_date": day}


class Visits(unittest.TestCase):
    def test_visits_are_in_date_order(self):
        rows = by_patient([visit("2025-03-02"), visit("2025-01-05")])["p1"]
        self.assertEqual([row["visit_date"] for row in rows], ["2025-01-05", "2025-03-02"])

    def test_no_visit_by_the_start_has_no_baseline(self):
        self.assertIsNone(baseline_visit([visit("2025-03-02")], "2025-02-01"))

    def test_one_visit_by_the_start_is_the_baseline(self):
        self.assertEqual(baseline_visit([visit("2025-01-05")], "2025-02-01")["visit_date"], "2025-01-05")
