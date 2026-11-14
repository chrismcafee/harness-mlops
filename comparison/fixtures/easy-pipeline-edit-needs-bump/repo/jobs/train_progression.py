"""Trains the progression model and writes <catalog>/predictions.csv."""
import common

name, folder = common.folder()

from pipelines import patients, progression  # noqa: E402

frame = patients()
predictions = progression.predict(progression.train(frame), frame)
predictions.to_csv(folder / "predictions.csv", index=False)
print(f"predicted {len(predictions)} of {len(frame)} patients, wrote catalogs/{name}/predictions.csv")
