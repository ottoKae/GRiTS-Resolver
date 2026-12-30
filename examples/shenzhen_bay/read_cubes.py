"""Read an exact Shenzhen Bay footprint using the public S1, S2 and AEF readers."""

import argparse
import json
from pathlib import Path

import numpy as np
from affine import Affine
from rasterio.crs import CRS
from rasterio.enums import Resampling
from rasterio.transform import array_bounds

from grits_resolver import MultiSensorResolver, S1GRiTSResolver
from grits_resolver.spatial import TargetWindow, read_aligned_variables, read_aligned_window

TILE = "49QHE"
TRACK = "49QHE_ASCENDING_TK11"
BOUNDS = (805500, 2494110, 805770, 2494380)  # W, S, E, N in EPSG:32649
YEARS = list(range(2017, 2026))
FINE = TargetWindow(564, 552, 27, 27)
RADAR = TargetWindow(1197, 991, 9, 9)


def check_grid(grid, window, step):
    """Require exact outer edges before any spatial reduction."""
    transform = grid.transform
    if not isinstance(transform, Affine):
        transform = Affine(*transform)
    r, c = window.row_off, window.col_off
    transform *= Affine.translation(c, r)
    if (
        CRS.from_user_input(grid.crs).to_epsg() != 32649
        or (transform.a, transform.b, transform.d, transform.e) != (step, 0, 0, -step)
        or r + window.height > grid.height
        or c + window.width > grid.width
        or tuple(array_bounds(window.height, window.width, transform)) != BOUNDS
    ):
        raise ValueError(f"Expected the published {step} m grid for {TILE}")


def summarize(values, valid):
    """Keep the denominator fixed, including cells rejected by quality checks."""
    if values.shape != valid.shape or not values.size or valid.dtype != np.bool_:
        raise ValueError("Expected a nonempty measurement and a matching boolean mask")
    usable = valid & np.isfinite(values)
    count = int(usable.sum())
    return count, float(np.median(values[usable])) if 5 * count >= 4 * values.size else None


def read_radar(s1):
    reader = S1GRiTSResolver(s1)
    (track,) = (tr for tr in reader.tracks(TILE, product_type="smonthly") if tr.track_key == TRACK)
    check_grid(track.dynamic, RADAR, 30)
    data, valid, months = reader.read_monthly(
        track, RADAR.row_off + 4, RADAR.col_off + 4, patch_size=9, bands=("VV_dB", "VH_dB")
    )
    if len(months) != len(set(months)):
        raise ValueError("More than one monthly record on the selected track")
    rows = []
    for i, month in enumerate(months):
        if int(month[:4]) in YEARS:
            count, vv = summarize(data[0, i], valid[i])
            _, vh = summarize(data[1, i], valid[i])
            rows.append(dict(month=str(month), count=count, vv=vv, vh=vh))
    return sorted(rows, key=lambda r: r["month"])


def optical_value(raw, scl, assets):
    valid = np.isin(scl, [4, 5, 6])
    bands = []
    for name, asset in (("red", "red"), ("nir_broad", "nir")):
        info = assets[asset]["raster:bands"][0]
        dn = raw[name].astype(float)
        signal = dn * info["scale"] + info["offset"]
        valid &= (dn != info["nodata"]) & np.isfinite(signal) & (signal >= 0)
        bands.append(signal)
    red, nir = bands
    valid &= nir + red > 0
    ndvi = np.divide(nir - red, nir + red, out=np.full_like(red, np.nan), where=valid)
    return summarize(ndvi, valid)


def read_optical(reader):
    rows = []
    for entry in reader.entries("sentinel-2", TILE):
        item = entry.row
        stamp = str(item["datetime"])
        if entry.zarr_group != "10m" or int(stamp[:4]) not in YEARS:
            continue
        pair = reader.s2_scene_quality(TILE, item["item_id"], collection=item["source_collection"])
        grid = pair.spectral_10m
        check_grid(grid, FINE, 10)
        names = ["red", "nir_broad"]
        raw = read_aligned_variables(
            grid, grid, names, time_index=pair.spectral_10m_index, window=FINE,
            resampling={name: Resampling.nearest for name in names},
        )
        scl = read_aligned_window(
            pair.quality_20m, grid, "scl", time_index=pair.quality_20m_index, window=FINE,
            resampling=Resampling.nearest,
        )
        count, ndvi = optical_value(raw, scl, json.loads(item["source_assets_json"]))
        rows.append(dict(utc=stamp, item=item["item_id"], count=count, ndvi=ndvi))
    return sorted(rows, key=lambda r: (r["utc"], r["item"]))


def read_annual(path):
    """Open the optional AEF-GRiTS product directly. Keep whole-year support."""
    from aef_grits.store import AEFZarr

    marker = Path(path) / "AEF_COMPLETE.json"
    before = marker.read_bytes()
    receipt = json.loads(before)
    store = AEFZarr(path)
    attrs = store.group.attrs
    if (
        receipt["grid_id"] != store.grid_id or store.grid_id != store.tile_id or store.tile_id != TILE
        or receipt["native_protocol"] != "native-utm-v1"
        or receipt["years"] != store.years or len(set(store.years)) != len(store.years)
        or any(not receipt[k] or receipt[k] != attrs["aef:" + k]
               for k in ("signature", "native_source_signature", "native_protocol"))
    ):
        raise ValueError("AEF receipt does not match the requested native tile")
    check_grid(store, FINE, 10)
    r, c = FINE.row_off, FINE.col_off
    for axis, start, origin, step in (("x", c, BOUNDS[0], 10), ("y", r, BOUNDS[3], -10)):
        coords = store.group[axis][start:start + 27]
        if not np.allclose(coords, origin + (np.arange(27) + 0.5) * step, atol=1e-6, rtol=0):
            raise ValueError("AEF pixel centers do not match the projected window")
    years = [y for y in YEARS if y in store.years]
    if 2017 not in years:
        raise ValueError("Missing 2017 reference vectors")
    vectors = store.read_window(r, r + 27, c, c + 27, years=years).astype(float)
    if vectors.shape != (len(years), 64, 27, 27) or before != marker.read_bytes():
        raise ValueError("Unexpected AEF dimensions or changed receipt")
    lengths = np.linalg.norm(vectors, axis=1)
    valid = np.isfinite(lengths) & (lengths > 0)
    rows = []
    for i, year in enumerate(years):
        pair = valid[i] & valid[0]
        dot = np.sum(vectors[i] * vectors[0], axis=0)
        cosine = np.divide(dot, lengths[i] * lengths[0], out=np.full_like(dot, np.nan), where=pair)
        count, value = summarize(cosine, pair)
        rows.append(dict(year=year, count=count, cosine=value))
    return rows


def read_case(s1, s2, scl, aef=None, *, root_map=None):
    reader = MultiSensorResolver(s1, s2, s2_quality_root=scl, root_map=root_map)
    return {
        "tile": TILE, "bounds": BOUNDS, "track": TRACK,
        "radar": read_radar(s1), "optical": read_optical(reader),
        "annual": read_annual(aef) if aef is not None else [],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("s1", "s2", "scl", "aef"):
        parser.add_argument("--" + key, type=Path, required=key != "aef")
    parser.add_argument("--old-roots", nargs=2, metavar=("OLD_S2", "OLD_SCL"),
                        help="Original S2 and SCL roots only for a relocated pair")
    args = parser.parse_args()
    roots = {}
    if args.old_roots:
        binding = json.loads((args.scl / "companion.json").read_text(encoding="utf-8"))["binding"]
        if args.old_roots != [binding["spectral_root"], binding["quality_root"]]:
            parser.error("Former roots must exactly match the published companion binding")
        roots = {Path(old).resolve(): new.resolve()
                 for old, new in zip(args.old_roots, (args.s2, args.scl), strict=True)}
    print(json.dumps(read_case(args.s1, args.s2, args.scl, args.aef, root_map=roots), allow_nan=False))


if __name__ == "__main__":
    main()
