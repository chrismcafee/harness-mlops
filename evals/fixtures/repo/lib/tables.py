"""Reads and writes tables."""
import csv
from pathlib import Path


def raw(name):
    with open(f"raw/{name}.csv", newline="") as file:
        return list(csv.DictReader(file))


class Tables:
    def __init__(self, catalog):
        self.folder = Path("catalogs") / catalog

    def read(self, name):
        with (self.folder / f"{name}.csv").open(newline="") as file:
            return list(csv.DictReader(file))

    def write(self, name, rows):
        self.folder.mkdir(parents=True, exist_ok=True)
        with (self.folder / f"{name}.csv").open("w", newline="") as file:
            out = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
            out.writeheader()
            out.writerows(rows)
        with (self.folder / "writes.log").open("a") as log:
            log.write(f"{name} {len(rows)}\n")
