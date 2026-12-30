"""Screen local point exports. No login, download, interpolation or map resampling."""

import argparse
import csv
import json
import math
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

POINT = (113.97114935026293, 22.52742170030771)
BOX = [113.97, 22.52, 113.98, 22.53]
LAYERS = {
    "ntl": ("NASA/VIIRS/002/VNP46A2", ["DNB_BRDF_Corrected_NTL", "Mandatory_Quality_Flag",
                                      "Snow_Flag", "QF_Cloud_Mask"]),
    "era": ("ECMWF/ERA5/HOURLY", ["temperature_2m"]),
}
GRIDS = {
    "ntl": (1 / 240, -180, 80, 113.9729166667, 22.5270833333),
    "era": (0.25, -180.125, 90.125, 114.0, 22.5),
}


def earth_engine_rows(files, source):
    """Read one native cell from nonoverlapping Earth Engine getRegion exports."""
    collection, bands = LAYERS[source]
    step, west, north, x, y = GRIDS[source]
    expected = [step, 0, west, 0, -step, north]
    seen = {}
    for path in files:
        sample = json.loads(path.read_text(encoding="utf-8"))
        grid = sample["projection"]
        if (
            sample["collection"] != collection or grid["crs"] != "EPSG:4326"
            or len(grid["transform"]) != 6
            or not all(abs(a - b) < 1e-10 for a, b in zip(grid["transform"], expected))
            or sample["rows"][0] != ["id", "longitude", "latitude", "time", *bands]
        ):
            raise ValueError(f"Unexpected {source} collection, grid or band list")
        for identifier, lon, lat, ms, *values in sample["rows"][1:]:
            dt = datetime.fromtimestamp(ms / 1000, timezone.utc)
            fmt = "%Y_%m_%d" if source == "ntl" else "%Y%m%dT%H"
            if (
                not (abs(lon - x) <= 1e-6 and abs(lat - y) <= 1e-6) or len(values) != len(bands)
                or dt.strftime(fmt) != identifier or dt.day > 5 or not 2017 <= dt.year <= 2025
                or dt.hour != (0 if source == "ntl" else 6)
                or dt.minute or dt.second or dt.microsecond or dt in seen
            ):
                raise ValueError(f"Unexpected or duplicate {source} sample")
            seen[dt] = values
    return sorted(seen.items())


def night_lights(rows):
    """Use direct retrievals only. No scale is reapplied to Earth Engine values."""
    from nltgrits.blackmarble import high_quality, locate

    if locate(*POINT) != ("h29v06", 1793, 953):
        raise ValueError("Black Marble grid mismatch")
    for stamp, (value, quality, snow, cloud) in rows:
        valid = (
            value is not None and high_quality(value, quality) and value <= 6553.4
            and snow == 0 and isinstance(cloud, int) and 0 <= cloud < 65535
            and (cloud & 1) == 0 and ((cloud >> 4) & 3) >= 2
            and ((cloud >> 6) & 3) == 0 and (cloud & (7 << 8)) == 0
        )
        yield stamp.strftime("%Y-%m"), value if valid else None


def air_temperature(rows):
    """Round-trip the selected ERA5 node through the ERA5-GRiTS station writer."""
    import numpy as np
    import xarray as xr
    from era5grits.spatial import extract_stations_csv

    if not rows:
        return
    times = [t.replace(tzinfo=None) for t, _ in rows]
    data = np.asarray([v[0] for _, v in rows], dtype=float)[:, None, None]
    # The upstream extraction selected the native node. Do not claim a station
    # at the fine footprint or manufacture values at neighbouring nodes.
    cube = xr.Dataset(
        {"t2m": (("time", "latitude", "longitude"), data, {"units": "K"})},
        coords={"time": times, "longitude": [114.0], "latitude": [22.5]},
    )
    with tempfile.TemporaryDirectory() as folder:
        node, out = Path(folder) / "node.csv", Path(folder) / "series.csv"
        node.write_text("station_id,longitude,latitude\nnode,114,22.5\n", encoding="utf-8")
        extract_stations_csv(cube, node, out, variables=["t2m"])
        with out.open(encoding="utf-8-sig", newline="") as stream:
            for row, (t, values) in zip(csv.DictReader(stream), rows, strict=True):
                if (row["global_row"], row["global_col"], row["unit"]) != ("270", "456", "K"):
                    raise ValueError("ERA5 coordinate or unit mismatch")
                if row["time_utc"] != t.strftime("%Y-%m-%dT%H:%M:%SZ"):
                    raise ValueError("ERA5 time mismatch")
                kelvin = float(row["value"]) if row["value"] else None
                if kelvin != values[0] or (kelvin is not None and kelvin <= 0):
                    raise ValueError("Invalid or changed ERA5 value")
                yield row["time_utc"][:7], kelvin - 273.15 if kelvin is not None else None


def surface_temperature(files):
    """Count one pass per spacecraft, cycle and relative orbit, within each window."""
    from s3_grits.cdse import parse_name

    for path in files:
        month = path.stem
        if datetime.strptime(month, "%Y-%m").strftime("%Y-%m") != month:
            raise ValueError("Expected a YYYY-MM file")
        sample = json.loads(path.read_text(encoding="utf-8"))
        query = sample["request"]
        bounds = query["input"]["bounds"]
        layer, = query["input"]["data"]
        interval = layer["dataFilter"]["timeRange"]
        if (
            bounds["bbox"] != BOX or not bounds["properties"]["crs"].endswith("/CRS84")
            or query["output"]["width"] != 1 or query["output"]["height"] != 1
            or layer["type"] != "sentinel-3-slstr-l2" or layer["processing"]["upsampling"] != "NEAREST"
            or interval != {"from": month + "-01T00:00:00Z", "to": month + "-05T23:59:59.999Z"}
            or not "2018-05" <= month <= "2025-12"
        ):
            raise ValueError("Wrong SLSTR footprint, layer or interval")
        orbits = defaultdict(dict)
        seen = {}
        for row in sample["rows"]:
            name, temp, err, conf, covered = row
            info = parse_name(name)
            if not month + "-01" <= info["start"][:10] <= month + "-05":
                raise ValueError("SLSTR product outside the sampling window")
            if covered not in (0, 1) or seen.setdefault(name, row) != row:
                raise ValueError("Bad mask or inconsistent repeated SLSTR product")
            key = info["platform"], info["cycle"], info["relative_orbit"]
            frame = info["frame"]
            ranking = int(info["baseline"]), info["created"], name
            orbits[key][frame] = max(orbits[key].get(frame, ()), (ranking, row))
        for frames in orbits.values():
            covered = [r for _, r in frames.values() if r[-1] == 1]
            value = None
            if len(covered) == 1:
                _, temp, err, conf, _ = covered[0]
                if not all(math.isfinite(v) for v in (temp, err, conf)) or int(conf) != conf:
                    raise ValueError("Invalid SLSTR measurement")
                flags = int(conf)
                reject = sum(1 << bit for bit in (5, 8, 9, 11, 14, 15))
                if temp > 0 and err >= 0 and 0 < flags <= 65535 and flags & 1024 and not flags & reject:
                    value = temp - 273.15
            yield month, value


def summarize(rows):
    grouped = defaultdict(list)
    for month, value in rows:
        grouped[month].append(value)
    result = []
    for month, samples in sorted(grouped.items()):
        valid = [v for v in samples if v is not None and math.isfinite(v)]
        result.append(dict(month=month, total=len(samples), count=len(valid),
                           value=median(valid) if valid else None))
    return result


def read_context(folder):
    def exports(key):
        return sorted((folder / key).glob("????-01-01_????-01-01.json"))

    result = {}
    for key, reader in (("ntl", night_lights), ("era", air_temperature)):
        paths = exports(key)
        if paths:
            result[key] = summarize(reader(earth_engine_rows(paths, key)))
    thermal = sorted((folder / "s3").glob("????-??.json"))
    if thermal:
        result["s3"] = summarize(surface_temperature(thermal))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error("Local export directory not found")
    print(json.dumps(read_context(args.folder), allow_nan=False))
