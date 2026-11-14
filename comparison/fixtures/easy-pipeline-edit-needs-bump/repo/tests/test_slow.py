"""Slower checks on the tables a job wrote. Run with SLOW=1."""
import os

import pandas
import pytest

from pipelines import CONFIG, ROOT

pytestmark = pytest.mark.skipif(not os.environ.get("SLOW"), reason="set SLOW=1")
released = ROOT / "catalogs" / CONFIG["catalog"]


def test_one_segment_for_each_patient():
    assert pandas.read_csv(released / "segments.csv")["patient_id"].is_unique


def test_site_report_has_region():
    assert "region" in pandas.read_csv(released / "site_report.csv").columns
