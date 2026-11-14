"""Puts the repo root on the path and reads the job's --catalog."""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))


def folder():
    from pipelines import CONFIG, catalog

    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", default=CONFIG["catalog"])
    name = parser.parse_args().catalog
    return name, catalog(name)
