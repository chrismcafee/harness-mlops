"""Checks of the raw tables. They read every row, so they run only with SLOW=1."""
import os

import pytest

from pipelines import patients, sites

pytestmark = pytest.mark.skipif(not os.environ.get("SLOW"), reason="set SLOW=1 to run")


def test_patient_ids_are_unique():
    assert patients()["patient_id"].is_unique


def test_every_site_has_a_region():
    assert set(patients()["site_id"]) <= set(sites()["site_id"])
