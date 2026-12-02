"""Public selection and temporal contracts against real small Catalog/Zarr stores."""
import json

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import xarray as xr
import zarr

from grits_resolver import CatalogConsistencyError, MultiSensorResolver
from grits_resolver.spatial import TargetWindow


TILE = "17AAA"


def _catalog(root, rows):
    pq.write_table(pa.Table.from_pylist(rows), root / "catalog.parquet")


def _s1_product(root, name, product, times, *, direction="ASCENDING", grid_id="s1-grid", signature="raw"):
    path = root / f"{name}.zarr"
    times = np.asarray(times, dtype="datetime64[ns]")
    values = np.full((len(times), 4, 4), -10, dtype="float32")
    xr.Dataset({"VV_dB": (("time", "y", "x"), values)}, coords={
        "time": times, "x": [15., 45., 75., 105.], "y": [105., 75., 45., 15.],
    }).to_zarr(path, consolidated=False)
    rows = []
    for index, when in enumerate(times):
        stamp = pd.Timestamp(when)
        rows.append({
            "item_id": f"{name}-{index}", "status": "complete", "tile_id": TILE,
            "product_type": product, "zarr_path": path.name, "zarr_group": None,
            "grid_id": grid_id, "crs": "EPSG:32717", "width": 4, "height": 4,
            "transform": [30., 0., 0., 0., -30., 120.], "resolution_x": 30., "resolution_y": 30.,
            "bands": json.dumps(["VV_dB"]), "track": 18, "flight_direction": direction,
            "processing_signature": signature, "datetime": str(stamp),
            "month": stamp.strftime("%Y-%m"),
            "start_datetime": str(stamp.to_period("M").start_time if product == "smonthly" else stamp),
            "end_datetime": str(stamp.to_period("M").end_time if product == "smonthly" else stamp),
        })
    return rows


@pytest.fixture
def archives(tmp_path):
    s1, s2 = tmp_path / "s1", tmp_path / "s2"
    s1.mkdir()
    s2.mkdir()
    monthly = _s1_product(s1, "monthly", "smonthly", ["2025-01-15", "2025-03-15"])
    scene_times = np.asarray(["2025-01-16", "2025-02-12", "2025-03-16"], dtype="datetime64[ns]")
    scenes = _s1_product(s1, "scenes", "scenes", scene_times)
    _catalog(s1, monthly + scenes)
    path = s2 / "native.zarr"
    values = np.broadcast_to(np.asarray([100, 200, 300], dtype="uint16")[:, None, None], (3, 6, 6)).copy()
    native = zarr.open_group(path, mode="w", zarr_format=3)
    native.create_array("time", data=scene_times, dimension_names=["time"])
    group = native.create_group("20m")
    group.create_array("time", data=scene_times, dimension_names=["time"])
    red = group.create_array("red", data=values, dimension_names=["time", "y", "x"], fill_value=0)
    red.attrs["nodata"] = 0
    rows, commits = [], []
    for index, when in enumerate(scene_times):
        item = f"optical-{index}"
        track = 132 if index == 1 else 32
        rows.append({
            "item_id": item, "status": "complete", "tile_id": TILE, "product_type": "scenes",
            "zarr_path": path.name, "zarr_group": "20m", "grid_id": "s2-grid", "crs": "EPSG:32717",
            "width": 6, "height": 6, "transform": [20., 0., 0., 0., -20., 120.],
            "resolution_x": 20., "resolution_y": 20., "bands": json.dumps(["red"]),
            "datetime": str(when), "source_collection": "test", "track": track,
        })
        commits.append({"item_id": item, "datetime": str(when), "collection": "test",
                        "relative_orbit": track, "resolution_groups": {"20m": ["red"]}})
    (path / "s2grits_resume_state.json").write_text(json.dumps({"items": commits}), encoding="utf-8")
    _catalog(s2, rows)
    return s1, s2, monthly, scenes


def test_scene_product_and_explicit_target_read(archives):
    s1, s2, _, _ = archives
    resolver = MultiSensorResolver(s1, s2)
    target = resolver.s1_entry(TILE, product_type="scenes", item_id="scenes-1")
    by_product = resolver.read_s2_on_s1(TILE, "red", s2_item_id="optical-2", s1_product_type="scenes",
                                       window=TargetWindow(0, 0, 4, 4))
    by_entry = resolver.read_s2_on_s1(TILE, "red", s2_item_id="optical-1", target_entry=target,
                                     window=TargetWindow(0, 0, 4, 4))
    np.testing.assert_array_equal(by_product, np.full((4, 4), 300))
    np.testing.assert_array_equal(by_entry, np.full((4, 4), 200))
    with pytest.raises(ValueError, match="not both"):
        resolver.read_s2_on_s1(TILE, "red", s2_item_id="optical-1", target_entry=target,
                               s1_track=18, window=TargetWindow(0, 0, 1, 1))


def test_direction_grid_and_processing_selection_preserve_variants(archives):
    s1, s2, monthly, scenes = archives
    rows = monthly + scenes
    rows += _s1_product(s1, "descending", "smonthly", ["2025-01-15"], direction="DESCENDING")
    rows += _s1_product(s1, "different-grid", "smonthly", ["2025-01-15"], grid_id="other", signature="filtered")
    rows += _s1_product(s1, "filtered", "smonthly", ["2025-01-15"], signature="filtered")
    _catalog(s1, rows)
    resolver = MultiSensorResolver(s1, s2)
    assert len(resolver.s1_tracks(TILE)) == 4
    assert resolver.s1_entry(TILE, direction="DESCENDING").row["item_id"] == "descending-0"
    assert resolver.s1_entry(TILE, grid_id="other").row["item_id"] == "different-grid-0"
    with pytest.raises(CatalogConsistencyError, match="Ambiguous S1"):
        resolver.s1_entry(TILE, direction="ASCENDING", grid_id="s1-grid")
    selected = resolver.s1_entry(TILE, direction="ASCENDING", grid_id="s1-grid", processing_signature="filtered")
    assert selected.row["item_id"] == "filtered-0"


def test_wrong_monthly_datetime_is_rejected(archives):
    s1, s2, monthly, scenes = archives
    monthly[0]["datetime"] = "2025-01-16"
    _catalog(s1, monthly + scenes)
    with pytest.raises(CatalogConsistencyError, match="S1 catalog/Zarr time mismatch"):
        MultiSensorResolver(s1, s2)


@pytest.mark.parametrize("representative_datetime", [None, "2025-03-15"])
def test_store_summary_catalog_keeps_full_time_axis(archives, representative_datetime):
    s1, s2, monthly, _ = archives
    summary = dict(monthly[0], item_id="monthly-summary", datetime=representative_datetime,
                   start_datetime="2025-01-15", end_datetime="2025-03-15")
    _catalog(s1, [summary])
    resolver = MultiSensorResolver(s1, s2)
    matches = resolver.time_join(TILE, method="same_month", s2_track=32, s1_item_id="monthly-summary")
    assert [match.right_index for match in matches] == [0, 1]


def test_same_month_keeps_unmatched_month_and_original_scene_indices(archives):
    s1, s2, _, _ = archives
    resolver = MultiSensorResolver(s1, s2)
    all_matches = resolver.time_join(TILE, method="same_month")
    assert [match.right_index for match in all_matches] == [0, None, 1]
    assert all_matches[1].s1_entry is None
    assert all_matches[1].s2_entry.row["item_id"] == "optical-1"
    selected = resolver.time_join(TILE, method="same_month", s2_track=32)
    assert [match.left_index for match in selected] == [0, 2]
    assert [match.right_index for match in selected] == [0, 1]
    assert [match.s1_entry.row["item_id"] for match in selected] == ["monthly-0", "monthly-1"]
    assert [match.s2_entry.row["item_id"] for match in selected] == ["optical-0", "optical-2"]
    assert selected[1].left_time == np.datetime64("2025-03-16")
    assert selected[1].right_time == np.datetime64("2025-03-15")
    assert selected[1].delta == np.timedelta64(-1, "D")


def test_item_selection_and_scene_join_retain_original_indices(archives):
    s1, s2, _, _ = archives
    resolver = MultiSensorResolver(s1, s2)
    selected, = resolver.time_join(TILE, left="s1", s1_item_id="monthly-1", s2_track=32)
    assert (selected.left_index, selected.right_index) == (1, 2)
    assert selected.s1_entry.row["item_id"] == "monthly-1"
    assert selected.s2_entry.row["item_id"] == "optical-2"
    exact, = resolver.time_join(TILE, s1_product_type="scenes", method="exact", s2_item_id="optical-2")
    assert (exact.left_index, exact.right_index) == (2, 2)
    assert exact.s1_entry.row["item_id"] == "scenes-2"


@pytest.mark.parametrize("selection", [
    {"left": "s1"}, {"s1_product_type": "scenes"}, {"tolerance": np.timedelta64(5, "D")},
])
def test_same_month_rejects_incompatible_options(archives, selection):
    s1, s2, _, _ = archives
    with pytest.raises(ValueError, match="same_month requires"):
        MultiSensorResolver(s1, s2).time_join(TILE, method="same_month", **selection)
