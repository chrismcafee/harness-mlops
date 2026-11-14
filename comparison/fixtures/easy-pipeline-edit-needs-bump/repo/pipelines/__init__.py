"""Shared by both jobs: the config, the patients, and the catalog folders."""
import json
import pathlib

import pandas

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config.json").read_text())
SCORES = ["base_a", "base_b", "base_c", "base_d", "base_e"]


def patients():
    return pandas.read_csv(ROOT / "data" / "patients.csv", dtype={"patient_id": str})


def catalog(name):
    folder = ROOT / "catalogs" / name
    folder.mkdir(parents=True, exist_ok=True)
    return folder
