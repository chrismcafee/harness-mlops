"""Shared by the jobs: the config, the raw tables, and the catalog folders."""
import json
import pathlib

import pandas

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config.json").read_text())
SCORES = ["base_a", "base_b", "base_c", "base_d", "base_e"]


def patients():
    return pandas.read_csv(ROOT / "data" / "patients.csv", dtype={"patient_id": str})


def sites():
    return pandas.read_csv(ROOT / "data" / "sites.csv")


def catalog(name):
    folder = ROOT / "catalogs" / name
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def table(folder, name):
    return pandas.read_csv(folder / f"{name}.csv", dtype={"patient_id": str})
