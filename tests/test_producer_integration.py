"""Read real producer output contracts without downloading satellite imagery."""
from datetime import datetime

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import rasterio
from rasterio.transform import from_origin
import xarray as xr

pytest.importorskip("s1grits")
pytest.importorskip("s2grits")
from s1grits.canonical_catalog_schema import normalize_catalog_record
from s2grits.catalog import upsert_records
from s2grits.stac import S2Item
from s2grits.workflow import _catalog_records
from s2grits.zarr_writer import append_item_to_native_zarr

from grits_resolver import CatalogConsistencyError, MultiSensorResolver
from grits_resolver.spatial import TargetWindow


@pytest.fixture
def producer_archives(tmp_path, request):
    case = getattr(request, "param", {})
    s1_root, s2_root = tmp_path / "s1", tmp_path / "s2"
    s1_root.mkdir()
    s2_root.mkdir()
    target_transform = from_origin(500000, 2500000, 30, 30)
    times = np.array(["2024-01-15", "2024-02-15"], dtype="datetime64[ns]")
    xr.Dataset(
        {"VV": (("time", "y", "x"), np.ones((2, 4, 4), dtype="float32"))},
        coords={"time": times},
    ).to_zarr(s1_root / "monthly.zarr", zarr_format=3, consolidated=False)
    monthly_rows = []
    for month, representative, last_day in (
        ("2024-01", datetime(2024, 1, 15), datetime(2024, 1, 31)),
        ("2024-02", datetime(2024, 2, 15), datetime(2024, 2, 29)),
    ):
        monthly_rows.append(normalize_catalog_record({
            "item_id": f"49QHE_ASCENDING_TK18_{month}",
            "collection_id": "s1grits-smonthly", "product_type": "smonthly",
            "product_label": "smonthly_ASCENDING", "tile_id": "49QHE",
            "flight_direction": "ASCENDING", "geometry_group_id": "49QHE_ASCENDING_TK18",
            "track": 18, "crs": "EPSG:32649", "transform": list(target_transform)[:6],
            "width": 4, "height": 4, "datetime": representative,
            "start_datetime": representative.replace(day=1), "end_datetime": last_day,
            "month": month, "zarr_path": "monthly.zarr", "bands": ["VV"],
            "processing_signature": "pfixture", "processing_level": "hARDCp",
        }))
    pq.write_table(pa.Table.from_pylist(monthly_rows), s1_root / "catalog.parquet")

    jan_track_132 = "2024-01-15T00:00:00Z" if case.get("same_utc") else "2024-01-20T00:00:00Z"
    scenes = (
        ("jan-r032", "2024-01-15T00:00:00Z", 32, 1000),
        ("jan-r132", jan_track_132, 132, 2000),
        ("feb-r132", "2024-02-20T00:00:00Z", 132, 3000),
    )
    # Separate native stores are committed in different orders, so scene identity
    # rather than a shared numeric index must bind the requested bands.
    for group, band, resolution, order, band_offset in (
        ("10m", "blue", 10, (0, 1, 2), 0),
        ("20m", "nir08", 20, (2, 0, 1), 100),
        ("60m", "coastal", 60, (1, 2, 0), 200),
    ):
        store = s2_root / f"native-{group}.zarr"
        for scene_index in order:
            item_id, when, orbit, value = scenes[scene_index]
            if group == "10m" and item_id == "jan-r132":
                if case.get("blue_scene") == "missing":
                    continue
                if case.get("blue_scene") == "other_time":
                    when = "2024-01-21T00:00:00Z"
                if case.get("blue_scene") == "other_track":
                    orbit = 32
            source = tmp_path / f"{item_id}-{band}.tif"
            pixels = np.full((120 // resolution, 120 // resolution),
                             value + band_offset, dtype="uint16")
            with rasterio.open(
                source, "w", driver="GTiff", width=pixels.shape[1], height=pixels.shape[0],
                count=1, dtype=pixels.dtype, crs="EPSG:32649", nodata=0,
                transform=from_origin(500000, 2500000, resolution, resolution),
            ) as dataset:
                dataset.write(pixels, 1)
            item = S2Item(
                id=item_id, collection="sentinel-2-c1-l2a", datetime=when,
                tile_id="49QHE", cloud_cover=0, platform="sentinel-2a",
                bbox=None, geometry=None, links=[],
                properties={"sat:relative_orbit": orbit, "sat:orbit_state": "descending"},
                assets={band: {"href": str(source), "gsd": resolution,
                               "raster:bands": [{"data_type": "uint16", "nodata": 0,
                                                 "scale": 0.0001, "offset": 0}]}},
            )
            assert append_item_to_native_zarr(
                item=item, bands=[band], zarr_path=store, chunk_size=4,
                read_mode="remote_stream_first",
            )
            upsert_records(s2_root / "catalog.parquet", _catalog_records(
                item=item, band_groups={group: [band]}, zarr_path=store,
                preview_path=None, output_root=s2_root, stac_api="synthetic",
                provider="synthetic",
            ))
    return s1_root, s2_root


def test_real_producer_monthly_rows_validate_and_deduplicate_tracks(producer_archives):
    reader = MultiSensorResolver(*producer_archives)
    assert len(reader.s1_entries) == 2
    tracks = reader.s1_tracks("49QHE")
    assert len(tracks) == 1
    assert tracks[0].row["track"] == 18
    assert reader.s1_entry("49QHE").zarr_path == tracks[0].zarr_path


@pytest.mark.parametrize("selection", [{"s2_item_id": "jan-r132"}, {"s2_time_index": 2}])
def test_real_native_groups_read_same_item_at_independent_indices(producer_archives, selection):
    reader = MultiSensorResolver(*producer_archives)
    actual = reader.read_s2_variables_on_s1(
        "49QHE", ["blue", "nir_narrow", "coastal"],
        window=TargetWindow(0, 0, 4, 4), **selection,
    )
    for variable, expected in (("blue", 2000), ("nir_narrow", 2100), ("coastal", 2200)):
        np.testing.assert_array_equal(actual[variable], np.full((4, 4), expected))


def test_real_track_time_join_preserves_store_indices_and_scene_identity(producer_archives):
    reader = MultiSensorResolver(*producer_archives)
    matches = reader.time_join(
        "49QHE", left="s1", method="nearest", tolerance=np.timedelta64(6, "D"),
        s2_track=132,
    )
    assert [match.left_index for match in matches] == [0, 1]
    assert [match.right_index for match in matches] == [2, 0]
    assert [match.s2_entry.row["item_id"] for match in matches] == ["jan-r132", "feb-r132"]
    assert all(match.s2_entry.row["track"] == 132 for match in matches)
    for match, value in zip(matches, (2100, 3100)):
        actual = reader.read_s2_on_s1(
            "49QHE", "nir_narrow", resolution_group="20m", s2_track=132,
            s2_time_index=match.right_index, window=TargetWindow(0, 0, 4, 4),
        )
        np.testing.assert_array_equal(actual, np.full((4, 4), value))


def test_real_monthly_join_uses_calendar_month_and_retains_group_indices(producer_archives):
    reader = MultiSensorResolver(*producer_archives)
    matches = reader.time_join("49QHE", method="same_month", left="s2", s2_track=132)
    by_item = {match.s2_entry.row["item_id"]: match for match in matches}
    assert set(by_item) == {"jan-r132", "feb-r132"}
    for item, source_index, target_index, month in (
        ("jan-r132", 2, 0, "2024-01"), ("feb-r132", 0, 1, "2024-02"),
    ):
        match = by_item[item]
        assert (match.left_index, match.right_index) == (source_index, target_index)
        assert match.s1_entry.row["month"] == month
        assert match.left_time != match.right_time


@pytest.mark.parametrize("producer_archives", [{"same_utc": True}], indirect=True)
def test_real_reverse_join_requires_selection_for_same_utc_scenes(producer_archives):
    reader = MultiSensorResolver(*producer_archives)
    with pytest.raises(CatalogConsistencyError, match="[Aa]mbiguous"):
        reader.time_join("49QHE", method="exact", left="s1")
    for selection in ({"s2_track": 132}, {"s2_item_id": "jan-r132"}):
        matches = reader.time_join("49QHE", method="exact", left="s1", **selection)
        assert matches[0].right_index == 2
        assert matches[0].s2_entry.row["item_id"] == "jan-r132"


@pytest.mark.parametrize("producer_archives", [{"blue_scene": "missing"}], indirect=True)
def test_real_missing_scene_group_never_borrows_another_items_band(producer_archives):
    reader = MultiSensorResolver(*producer_archives)
    with pytest.raises(KeyError, match="blue.*missing for selected S2 scene"):
        reader.read_s2_variables_on_s1(
            "49QHE", ["blue", "nir_narrow"], s2_item_id="jan-r132",
            window=TargetWindow(0, 0, 4, 4),
        )


@pytest.mark.parametrize("producer_archives", [
    {"blue_scene": "other_time"}, {"blue_scene": "other_track"},
], indirect=True)
def test_real_native_groups_reject_inconsistent_scene_identity(producer_archives):
    reader = MultiSensorResolver(*producer_archives)
    with pytest.raises(CatalogConsistencyError, match="native groups disagree on selected scene"):
        reader.read_s2_variables_on_s1(
            "49QHE", ["blue", "nir_narrow"], s2_item_id="jan-r132",
            window=TargetWindow(0, 0, 4, 4),
        )
