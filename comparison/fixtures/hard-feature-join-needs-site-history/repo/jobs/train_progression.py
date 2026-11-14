"""Trains the progression model on <catalog>/features.csv and writes <catalog>/predictions.csv."""
import common

name, folder = common.folder()

from pipelines import progression, table  # noqa: E402

features = table(folder, "features")
predictions = progression.predict(progression.train(features), features)
predictions.to_csv(folder / "predictions.csv", index=False)
print(f"predicted {len(predictions)} rows, wrote catalogs/{name}/predictions.csv")
