"""Measure local Landsat coverage with LandSat-GRiTS, keeping scene and track IDs."""

import argparse
import json
from pathlib import Path

import numpy as np
from landsat_grits.reader import list_scenes, open_track


def read_store(path):
    """Test red and NIR data presence only. These counts do not screen clouds."""
    scenes = list_scenes(path)
    if not scenes:
        return []
    groups = {r["collection"] for r in scenes}
    if groups == {"landsat-c2-l1"} and all(str(r["item_id"]).startswith("LM") for r in scenes):
        step, size, row, col = 60, 4, 94, 92
    elif groups == {"landsat-c2-l2"}:
        step, size, row, col = 30, 9, 188, 184
    else:
        raise ValueError("Expected a single MSS L1 or TM/ETM+/OLI L2 archive")
    if not all(r["track"] for r in scenes):
        raise ValueError("Missing WRS path")
    rows = []
    for track in sorted({r["track"] for r in scenes}):
        expected = [r for r in scenes if r["track"] == track]
        with open_track(path, track, window=(row, col, size, size), chunks=None) as ds:
            if ds.attrs["crs"] != "EPSG:32649" or tuple(ds.attrs["transform"]) != (
                step, 0, 805500, 0, -step, 2494380
            ):
                raise ValueError("This example requires the 49QHE archive grid")
            if ds.scene_id.values.tolist() != [r["scene_id"] for r in expected]:
                raise ValueError("Archive changed during selection")
            # The archive stores x before y. Select by dimension name, never by position.
            chosen = ds.sel(bands=["red", "nir08"])
            present = chosen["valid"] & chosen["present"] & np.isfinite(chosen["data"])
            counts = present.all("bands").sum(("x", "y")).values
            for scene, count in zip(expected, counts, strict=True):
                rows.append(dict(utc=scene["time"], scene=scene["scene_id"], track=track,
                                 step_m=step, count=int(count), total=size * size))
    return rows


def coverage(stores):
    rows = [record for path in stores for record in read_store(path)]
    if len({r["scene"] for r in rows}) != len(rows):
        raise ValueError("Duplicate collection-scoped scene ID across stores")
    return sorted(rows, key=lambda r: (r["utc"], r["scene"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stores", type=Path, nargs="+", help="Committed 49QHE Zarr stores")
    print(json.dumps(coverage(parser.parse_args().stores), allow_nan=False))
