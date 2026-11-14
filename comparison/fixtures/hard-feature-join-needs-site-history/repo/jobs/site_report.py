"""Builds the site report from <catalog>/features.csv and writes <catalog>/site_report.csv."""
import common

name, folder = common.folder()

from pipelines import site_report, table  # noqa: E402

report = site_report.build(table(folder, "features"))
report.to_csv(folder / "site_report.csv", index=False)
print(f"wrote {len(report)} sites to catalogs/{name}/site_report.csv")
