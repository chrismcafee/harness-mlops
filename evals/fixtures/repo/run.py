"""Runs one job from jobs.toml."""
import argparse
import importlib
import tomllib
from pathlib import Path

from lib.tables import Tables

if __name__ == "__main__":
    config = tomllib.loads(Path("jobs.toml").read_text())
    parser = argparse.ArgumentParser()
    parser.add_argument("job", choices=[name for name in config if name != "catalog"])
    parser.add_argument("--catalog", default=config["catalog"])
    args = parser.parse_args()
    job = config[args.job]
    tables = Tables(args.catalog)
    rows = importlib.import_module(job["module"]).run(job, tables)
    tables.write(job["writes"], rows)
