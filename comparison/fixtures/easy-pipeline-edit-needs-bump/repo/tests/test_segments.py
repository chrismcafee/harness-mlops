from pipelines import patients, segments


def test_three_components_for_every_patient():
    frame = patients()
    placed = segments.components(frame)
    assert len(placed) == len(frame)
    assert list(placed.columns[-3:]) == segments.COMPONENTS
    # The components are ordered by how much they vary, and don't move together.
    spread = placed[segments.COMPONENTS].var()
    assert spread["pc1"] > spread["pc2"] > spread["pc3"]
    assert abs(placed["pc1"].corr(placed["pc2"])) < 1e-6


def test_four_segments_of_a_fair_size():
    placed = segments.components(patients())
    sizes = segments.segment(placed)["segment"].value_counts()
    assert sorted(sizes.index) == [0, 1, 2, 3]
    assert sizes.min() > 0.1 * len(placed)


def test_site_report_shares_add_up():
    placed = segments.components(patients())
    report = segments.site_report(placed, segments.segment(placed))
    assert report["patients"].sum() == len(placed)
    assert ((report[[f"share_segment_{label}" for label in range(4)]].sum(axis=1) - 1).abs() < 1e-4).all()
