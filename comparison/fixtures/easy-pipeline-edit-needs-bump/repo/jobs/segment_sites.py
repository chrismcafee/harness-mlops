"""Writes <catalog>/components.csv, segments.csv, and site_report.csv."""
import common

name, folder = common.folder()

from pipelines import patients, segments  # noqa: E402

placed = segments.components(patients())
segmented = segments.segment(placed)
placed.to_csv(folder / "components.csv", index=False)
segmented.to_csv(folder / "segments.csv", index=False)
segments.site_report(placed, segmented).to_csv(folder / "site_report.csv", index=False)
print(f"segmented {len(segmented)} patients, wrote components, segments, and site_report to catalogs/{name}/")
