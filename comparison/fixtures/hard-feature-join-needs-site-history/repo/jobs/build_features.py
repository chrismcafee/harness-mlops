"""Builds the features table and writes <catalog>/features.csv."""
import common

name, folder = common.folder()

from pipelines import features, patients  # noqa: E402

table = features.build(patients())
table.to_csv(folder / "features.csv", index=False)
print(f"wrote {len(table)} rows to catalogs/{name}/features.csv")
