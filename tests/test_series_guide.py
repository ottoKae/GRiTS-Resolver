"""Exercise the public, offline series guide against its actual catalog and readers."""

import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

from affine import Affine
from jsonschema import Draft202012Validator, ValidationError
import numpy as np
import pytest

from examples import series
from examples.shenzhen_bay import queries, read_context, read_cubes

ROOT = Path(__file__).resolve().parents[1]


def test_catalog_and_published_links():
    schema = json.loads((series.CATALOG.parent / "cube.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    profiles = series.tools()
    assert len(profiles) == len({p["id"] for p in profiles}) == len({p["repository"] for p in profiles}) == 12
    assert set(series.SERIES) <= {p["id"] for p in profiles}
    for profile in profiles:
        validator.validate(profile)
        for filename in ("README.md", "README.zh-CN.md"):
            assert profile["repository"] + "/blob/main/" in (ROOT / filename).read_text(encoding="utf-8")
    incomplete = dict(profiles[0])
    del incomplete["spatial"]
    with pytest.raises(ValidationError):
        validator.validate(incomplete)
    assert {p["id"] for p in series.tools("temperature")} == {"s3", "era5"}
    assert not series.tools("imaginary instrument")


def test_cli_from_arbitrary_directory(tmp_path):
    def run(*args):
        return subprocess.run(
            [sys.executable, "-I", "-B", str(ROOT / "examples/series.py"), *args],
            cwd=tmp_path, capture_output=True, encoding="utf-8", check=True,
        ).stdout

    assert json.loads(run("--find", "VIIRS"))[0]["id"] == "ntl"
    demo = json.loads(run("--demo", "--month", "2025-12"))
    assert demo["mode"] == "synthetic"
    assert json.loads(run("--demo", "--overlap", "s1", "s2"))["months"] == ["2025-12"]
    assert len(demo["series"]) == 7
    (tmp_path / "fine.json").write_text(json.dumps(series.synthetic()["fine"]), encoding="utf-8")
    state = json.loads(run("--input", str(tmp_path), "--month", "2025-12"))
    assert state["series"]["ntl"]["status"] == "missing_input"
    assert state["series"]["s1"]["records"][0]["value"] == [0.0, -12.0]
    assert str(tmp_path) not in json.dumps(state)
    assert [p.name for p in tmp_path.iterdir()] == ["fine.json"]


def test_demo_preserves_status_and_annual_support():
    data = series.synthetic()
    report = series.report(data, mode="synthetic")["series"]
    assert report["s1"]["status"] == "partial"
    assert report["aef"]["expected_slots"] == 1
    assert report["s2"]["empty_slots"] == ["2025-11"]
    assert "expected_slots" not in report["landsat"]
    nov = series.report(data, mode="synthetic", month="2025-11")["series"]
    assert nov["s2"]["status"] == "no_record"
    assert nov["s1"]["status"] == "rejected"
    assert nov["s1"]["records"][0]["value"] is None
    assert nov["aef"]["records"][0]["label"] == "2025"
    dec = series.report(data, mode="synthetic", month="2025-12")["series"]
    assert dec["ntl"]["records"][0]["value"] == 0
    assert dec["s3"]["records"][0]["value"] is None
    older = series.report(data, mode="synthetic", month="2018-02")["series"]
    assert all(r["status"] == "outside_sample" for r in older.values())


def test_multiple_scenes_remain_separate_and_duplicates_fail():
    data = series.synthetic()
    data["landsat"].append({**data["landsat"][0], "scene": "another-scene", "track": "another-path"})
    rows = series.observations(data)
    assert len(rows["landsat"]) == 2
    data["landsat"].append(data["landsat"][0])
    with pytest.raises(ValueError, match="duplicate"):
        series.observations(data)


@pytest.mark.parametrize("change", [
    {"count": -1}, {"count": 82}, {"count": True}, {"count": 64},
    {"vh": float("inf")}, {"vv": None}, {"month": "2025-13"},
])
def test_invalid_radar_rows_fail_closed(change):
    data = series.synthetic()
    data["fine"]["radar"][1].update(change)
    with pytest.raises(ValueError):
        series.observations(data)


def test_geometry_and_sparse_source_boundaries():
    data = series.synthetic()
    data["fine"]["bounds"][1] -= 10
    with pytest.raises(ValueError, match="footprint"):
        series.observations(data)
    with pytest.raises(ValueError, match="time zone"):
        series.utc_day("2025-12-01")
    assert series.utc_day("2025-12-01T00:15+08:00") == "2025-11-30"
    spans = series.calendar("s3", "2017-01", "2026-01")
    assert len(spans) == 92 and spans[0] == "2018-05"
    assert series.calendar("landsat", "1973-01", "2026-01") == []


@pytest.mark.parametrize("n,threshold", [(81, 65), (729, 584)])
def test_quality_threshold_and_zero(n, threshold):
    values = np.zeros(n)
    valid = np.arange(n) < threshold
    assert read_cubes.summarize(values, valid) == (threshold, 0)
    values[0] = np.nan
    assert read_cubes.summarize(values, valid) == (threshold - 1, None)


def test_ndvi_applies_metadata_and_screening():
    # A scaled zero can be a valid value. A zero denominator and nodata are invalid.
    raw = {"red": np.full(10, 12), "nir_broad": np.full(10, 16)}
    raw["red"][0] = 0
    classes = np.array([4] * 8 + [6, 9])
    assets = {k: {"raster:bands": [{"scale": 0.1, "offset": -1, "nodata": 0}]} for k in ("red", "nir")}
    count, value = read_cubes.optical_value(raw, classes, assets)
    assert count == 8 and value == pytest.approx(0.5)
    raw["red"][1] = raw["nir_broad"][1] = 10
    assert read_cubes.optical_value(raw, classes, assets) == (7, None)


def test_projected_windows_share_exact_outer_edges():
    fine = SimpleNamespace(crs="EPSG:32649", width=10980, height=10980,
                           transform=Affine(10, 0, 799980, 0, -10, 2500020))
    radar = SimpleNamespace(crs=fine.crs, width=7387, height=4670,
                            transform=(30, 0, 775770, 0, -30, 2530290))
    read_cubes.check_grid(fine, read_cubes.FINE, 10)
    read_cubes.check_grid(radar, read_cubes.RADAR, 30)
    radar.transform = (30, 0, 775785, 0, -30, 2530290)
    with pytest.raises(ValueError, match="grid"):
        read_cubes.check_grid(radar, read_cubes.RADAR, 30)


def test_context_checks_source_grid_clock_and_duplicate_days(tmp_path):
    assert read_context.read_context(tmp_path) == {}
    file = tmp_path / "era.json"
    t = datetime(2025, 12, 1, 6, tzinfo=timezone.utc)
    row = ["20251201T06", 114, 22.5, t.timestamp() * 1000, 285]
    payload = {
        "collection": "ECMWF/ERA5/HOURLY",
        "rows": [["id", "longitude", "latitude", "time", "temperature_2m"], row],
        "projection": {"crs": "EPSG:4326", "transform": [0.25, 0, -180.125, 0, -0.25, 90.125]},
    }
    file.write_text(json.dumps(payload), encoding="utf-8")
    assert read_context.earth_engine_rows([file], "era") == [(t, [285])]
    with pytest.raises(ValueError, match="duplicate"):
        read_context.earth_engine_rows([file, file], "era")
    for idx, replacement in ((0, "20251201T07"), (1, 113.9), (3, t.timestamp() * 1000 + 3600000)):
        altered = copy.deepcopy(payload)
        altered["rows"][1][idx] = replacement
        file.write_text(json.dumps(altered), encoding="utf-8")
        with pytest.raises(ValueError):
            read_context.earth_engine_rows([file], "era")


def test_plans_and_temporal_reduction_are_offline():
    plan = queries.sentinel_hub("2025-12")
    assert plan["input"]["bounds"]["bbox"] == [113.97, 22.52, 113.98, 22.53]
    assert plan["output"]["width"] == plan["output"]["height"] == 1
    with pytest.raises(ValueError):
        queries.sentinel_hub("2018-04")
    with pytest.raises(ValueError):
        queries.earth_engine(None, "era", 2019, 2021)
    results = read_context.summarize([("2025-01", 0), ("2025-01", 4), ("2025-02", None)])
    assert results == [
        {"month": "2025-01", "total": 2, "count": 2, "value": 2},
        {"month": "2025-02", "total": 1, "count": 0, "value": None},
    ]


def test_intersection_preserves_support_and_missing_inputs():
    data = series.synthetic()
    group = series.MONTHLY
    assert series.overlap(data, group, mode="synthetic")["all_pass"] == 0
    monthly = series.overlap(data, group, mode="local")
    assert monthly["expected"] == 92
    assert monthly["any_pass"] == 1
    data["fine"]["optical"].append({**data["fine"]["optical"][0], "item": "second"})
    pair = series.overlap(data, ["s1", "s2"], mode="synthetic")
    assert pair["months"] == ["2025-12"] and pair["all_pass"] == 1
    assert pair["expected"] == 2 and pair["any_pass"] == 1
    del data["context"]["s3"]
    partial = series.overlap(data, group, mode="synthetic")
    assert partial["missing"] == ["s3"] and "all_pass" not in partial
    for names in [["s1"], ["s1", "s1"], ["s1", "aef"], ["s2", "landsat"]]:
        with pytest.raises(ValueError):
            series.overlap(data, names, mode="synthetic")


def test_notebook_runs_offline_without_stored_outputs(monkeypatch):
    monkeypatch.chdir(ROOT / "examples")
    notebook = json.loads((ROOT / "examples/shenzhen_bay.ipynb").read_text(encoding="utf-8"))
    scope = {}
    monkeypatch.syspath_prepend(str(ROOT / "examples"))
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            assert cell["execution_count"] is None and not cell["outputs"]
            exec("".join(cell["source"]), scope)
    assert scope["export_folder"] is None and scope["dec"]["mode"] == "synthetic"
