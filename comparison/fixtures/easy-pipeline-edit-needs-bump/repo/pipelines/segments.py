"""Patient segments: 3 components of the baseline scores, 4 groups of patients, and each site's mix of them."""
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from pipelines import CONFIG, SCORES

COMPONENTS = ["pc1", "pc2", "pc3"]


def components(frame):
    """Each patient's place on the 3 main components of the standardized baseline scores."""
    found = PCA(n_components=3).fit_transform(StandardScaler().fit_transform(frame[SCORES]))
    return frame[["patient_id", "study", "site_id"]].assign(**{name: found[:, i].round(6) for i, name in enumerate(COMPONENTS)})


def segment(placed):
    """Puts each patient in 1 of 4 segments by their components."""
    labels = KMeans(n_clusters=4, random_state=CONFIG["seed"]).fit_predict(placed[COMPONENTS])
    return placed[["patient_id", "study", "site_id"]].assign(segment=labels)


def site_report(placed, segmented):
    """For each site: its patients, its mean pc1, and the share of its patients in each segment."""
    both = placed.merge(segmented[["patient_id", "segment"]], on="patient_id")
    report = both.groupby("site_id").agg(patients=("patient_id", "count"), mean_pc1=("pc1", "mean"))
    shares = both.pivot_table(index="site_id", columns="segment", values="patient_id", aggfunc="count", fill_value=0)
    for label in range(4):
        report[f"share_segment_{label}"] = shares.get(label, 0) / report["patients"]
    return report.round(6).reset_index()
