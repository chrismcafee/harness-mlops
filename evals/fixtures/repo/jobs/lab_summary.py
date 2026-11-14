"""Counts each lab's results by unit."""
from collections import Counter

from lib.tables import raw


def run(job, tables):
    counts = Counter((row["lab"], row["unit"]) for row in raw("labs"))
    return [{"lab": lab, "unit": unit, "results": counts[lab, unit]} for lab, unit in sorted(counts)]
