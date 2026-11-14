"""Counts the patients who start each month."""
from collections import Counter

from lib.tables import raw


def run(job, tables):
    counts = Counter((row["study"], row["start_date"][:7]) for row in raw("patients"))
    return [{"study": study, "month": month, "started": counts[study, month]} for study, month in sorted(counts)]
