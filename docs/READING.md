# Reading local S1 and S2 cubes

[Home](../README.md) · [Shenzhen Bay](SHENZHEN.md) · [简体中文](READING.zh-CN.md)

This guide covers **GRiTS-Resolver 0.4.0rc1**. Start with the [offline date example](../README.md#quick-start). The archive examples use a Greater Bay Area (GBA) sample. Substitute a tile, track, scene, window and dates from your own archive.

## Installation and inputs

Install from the repository root with Python 3.12. You can also use the [Conda environment](../environment.yml).

```powershell
conda env create -f environment.yml
conda activate py312_grits_resolver
python -m pip install -e . --no-build-isolation
```

The examples use these environment variables for paths. Point them at completed archives. Keep the original catalogs, Parquet tables, Zarr arrays and publication records intact.

| Variable | Existing archive |
| --- | --- |
| `GRITS_S1` | S1 radar root with `catalog.parquet` |
| `GRITS_S2` | S2 spectral root with `catalog.parquet` |
| `GRITS_SCL` | Published SCL companion, only for the pairing example |

If both paths in a legacy SCL binding have moved, set `OLD_S2` and `OLD_SCL` together to the original spectral and quality paths. Leave both unset for an unchanged binding. See the [relocation and provenance guide in Chinese](PROVENANCE_READING_ZH.md).

## Radar tracks

List the products before reading one. The GBA example has monthly and static stores for ascending TK11 and TK113. The scene list is empty in this archive.

```python
import os
from grits_resolver import S1GRiTSResolver

reader = S1GRiTSResolver(os.environ["GRITS_S1"])
for product in ("scenes", "smonthly", "static"):
    print(product, [p.track_key for p in reader.product_tracks("49QHE", product)])
```

`product_tracks` deduplicates by store and retains `geometry_group_id`. `tracks("49QHE", product_type="smonthly")` returns a dynamic product with its RTC-STATIC companion when available. Use `product_type="scenes"` for scene stores. The reader looks for an exact `reference_zarr_path` first. Where scenes and monthly stacks share static geometry, the legacy fallback checks both the geometry group and `grid_id`. To require one exact reference, pass `require_static=True, strict_static_reference=True`.

Check CRS, transform, extent and shape before reusing row and column numbers. The historical GBA radar store and its catalogue carry different grid identifiers. The sample uses the catalogue transform after verifying their spatial metadata. Never infer that tracks are interchangeable from the tile name alone.

- `read_monthly` returns `sar[bands,time,y,x]` in VV, VH order, `valid[time,y,x]` and month labels. Apply the mask even when a stored value is zero.
- `read_static` returns six layers plus a validity mask. The channel order is `local_inc_angle`, `inc_angle`, `ls_map`, `number_of_looks`, `rtc_anf_beta0`, `rtc_anf_sigma0`. These are local and ellipsoid incidence angles, layover/shadow classes, looks and two RTC area-normalisation factors.
- Compare calendars with `common_months`. For exactly two compatible tracks, `read_common_pair(tile_id, row, col, patch_size=9)` intersects their month labels and valid masks. Keep both `sar` arrays, `common_valid` and the two `static` arrays. Select tracks explicitly for other combinations.

Set `require_static=True` to require a static companion for each dynamic product. For two tracks, `common_valid` has shape `[shared_months, height, width]`. Keep both time series and their identities when comparing tracks.

## Optical bands

The S2 L2A store defines the available subset. These are source variable names. B8A and B08 sample different parts of the near infrared.

| Band | Variable |
| --- | --- |
| B02, B03, B04 | `blue`, `green`, `red` |
| B08 | `nir_broad` |
| B05, B06, B07 | `red_edge_1`, `red_edge_2`, `red_edge_3` |
| B8A | `nir_narrow` |
| B11, B12 | `swir_1`, `swir_2` |
| B01, B09 | `coastal`, `water_vapor` |
| Quality | `scl`, `cloud_probability` |

The aligned-variable API keeps raw digital numbers even if the request includes SCL. Apply each asset’s own calibration after excluding nodata. Cloud probability ranges from 0 to 100% and uses 255 for missing coverage. Its valid zero must survive reading. Check the same scene’s SCL or its paired quality layer. A cloud may have a valid class, so `quality_valid` alone cannot identify clear pixels.

### Pair an independent SCL companion

The Shenzhen Bay archive uses a separate S2-GRiTS `backfill_quality` publication. This example reads its 20 m classes on the selected 30 m radar grid for inspection. The figure uses the S2 grid for NDVI.

```python
import os
from pathlib import Path
from grits_resolver import MultiSensorResolver
from grits_resolver.spatial import TargetWindow

root_map = {}
if "OLD_S2" in os.environ or "OLD_SCL" in os.environ:
    root_map = {
        Path(os.environ[old]).resolve(): Path(os.environ[new]).resolve()
        for old, new in (("OLD_S2", "GRITS_S2"), ("OLD_SCL", "GRITS_SCL"))
    }
reader = MultiSensorResolver(
    os.environ["GRITS_S1"], os.environ["GRITS_S2"],
    s2_quality_root=os.environ["GRITS_SCL"],
    s2_quality_pairing="legacy", root_map=root_map,
)
pair = reader.s2_scene_quality("49QHE", "S2C_T49QHE_20251209T030126_L2A")
track, = (p for p in reader.s1_tracks("49QHE") if p.track_key == "49QHE_ASCENDING_TK11")
quality = reader.read_s2_quality_on_s1(
    pair, window=TargetWindow(1197, 991, 9, 9), target_entry=track
)
print(pair.spectral_10m_index, pair.quality_20m_index)
print(quality["scl"].shape, int(quality["quality_valid"].sum()))
```

Both indices happen to be 71 here and the 9 × 9 target has 81 cells with SCL coverage. Resolve 10 m spectra, 20 m spectra and 20 m quality independently by full scene identity, UTC and collection. Each group may have a different ordering. The reader checks the 20 m grid, hashes and accepted receipts on load. It reuses the indices only within that publication.

Missing quality raises by default. With `allow_missing=True` on `s2_scene_quality`, inspect `quality_available` and `reason` before using the returned mask. Zero stays `uint8(0)` and denotes no SCL coverage. The raw path disables consolidated metadata and automatic fill-value masking. SCL requires nearest neighbour. See the [S2 quality guide](https://github.com/ottoKae/S2-GRiTS/blob/main/docs/SCL_USAGE_ZH.md) and [cross-tile notes](CROSS_TILE_QUALITY_20261016_ZH.md).

## Virtual reads

The CLI reads catalogs and time coordinates. For nearest UTC matching, the CLI defaults to 20 days. The Python API has no default limit. Choose the tolerance explicitly.

```bash
grits-resolver --s1-root "$GRITS_S1" --s2-root "$GRITS_S2" \
  --tile 49QHE --s1-track 49QHE_ASCENDING_TK11
```

For the full local catalogue this prints **4 S1 entries, 156 S2 entries and 74/78 temporal matches**. S2 20 m timestamps are on the left. They are matched to TK11 monthly timestamps within 20 days. The CLI includes dates outside 2017–2025 and does no sample-level cloud screening. The 58/72 optical result applies to the separate 10 m selection in the figure.

```python
import os
import numpy as np
from grits_resolver import MultiSensorResolver
from grits_resolver.spatial import TargetWindow

reader = MultiSensorResolver(os.environ["GRITS_S1"], os.environ["GRITS_S2"])
track = "49QHE_ASCENDING_TK11"
pairs = reader.time_join(
    "49QHE", s1_track=track, method="nearest", tolerance=np.timedelta64(20, "D")
)
print(sum(m.right_index is not None for m in pairs), len(pairs))
nir = reader.read_s2_on_s1(
    "49QHE", "nir_narrow", s2_time_index=0, s1_track=track,
    window=TargetWindow(1197, 991, 9, 9),
)
print(nir.shape)
```

The first print gives `74 78`. The second returns `(9, 9)` for the first 20 m B8A observation aligned to the S1 target. Continuous bands use bilinear interpolation by default. SCL uses nearest neighbour. Use `s1_track` or `s1_store` to select a radar source and `s2_item_id`, `s2_track`, `s2_store` or `s2_collection` to disambiguate optical sources where supported. If an item ID and index are both given they must agree. Different scenes may share a UTC timestamp.

Choose `exact`, `nearest`, `backward` or `forward` according to the question. A match records the right minus left time difference. A missing match retains the left index. A date match alone establishes neither signal quality nor simultaneous acquisition.

### Compare the same calendar month

Use `method="same_month"` with `left="s2"` and no tolerance to pair each optical scene with the corresponding monthly S1 product. The `delta` preserves the offset between the stored timestamps. Matching neither composites nor fills data. For scene-to-scene comparisons, set `s1_product_type="scenes"` and choose a UTC matching method.

For a multiresolution read, select by scene ID across native groups. With automatic groups, `s2_time_index` refers to the 20 m reference axis. An explicit `resolution_group` uses that group’s index. Resolve ambiguous stores, tracks and scenes explicitly. Missing bands raise an error. The following example reuses `reader` and `track` from the previous section and expects all six bands in the selected scene.

```python
monthly = reader.time_join(
    "49QHE", left="s2", s1_track=track, method="same_month",
)
matched = next((m for m in monthly if m.right_index is not None), None)
if matched is not None:
    bands = reader.read_s2_variables_on_s1(
        "49QHE", ["blue", "green", "red", "nir_narrow", "swir_1", "swir_2"],
        s2_item_id=matched.s2_entry.row["item_id"],
        s2_collection=matched.s2_entry.row["source_collection"],
        target_entry=matched.s1_entry,
        window=TargetWindow(1197, 991, 9, 9),
    )
    days = matched.delta / np.timedelta64(1, "D")
    print(round(float(days), 2), {name: a.shape for name, a in bands.items()})
```

In this archive, the radar timestamp for the first pair is **12.31 days later** than the optical timestamp. All six bands have shape `(9, 9)`. Both records fall in the same month even though their timestamps differ by almost two weeks. Check `delta` before using a pair for an event study.

## Publication checks

`S1GRiTSResolver` and `MultiSensorResolver` read publication metadata v1 and v2 over the v1 Parquet contract. With `provenance/current.json`, the materialised readers check for pending work or generation changes around reads. Legacy archives without records report the absence of provenance. A v2 record scopes historical statements to specific outputs and generations. Inspect `ProvenanceView.explain` or `resolver.explain_output` for the selected layer.

Use `s2_quality_pairing="current"` for newer companion publications. The default `"legacy"` matches the old GBA binding. After a change, recreate the resolver. If an old client rejects a publication, upgrade it and preserve the evidence files.

Offline tests use generated fixtures. Three optional tests expect historical Ecuador archives supplied by `GRITS_TEST_S1_ROOT` (11 tiles) and, for 17MPU, `GRITS_TEST_S2_ROOT`. They are separate from the 39-tile, 2,430-scene Ecuador SCL backfill. Use a short, dedicated, unused `--basetemp` on Windows and `-p no:cacheprovider` with pytest. Keep it separate from archives.

The raw quality path disables consolidated metadata and automatic fill-value masking. Spectral and quality indices are resolved independently. SCL requires nearest-neighbor sampling and rejects explicit bilinear requests. Reopen after publication. Avoid reading while a producer writes.

### Tests and compatibility

The [test workflow](../.github/workflows/tests.yml) pins S1-GRiTS 4.0.0 and S2-GRiTS 0.2.0 for producer compatibility. Upgrading the reader alone does not require republishing a historical archive. Daily compositing, a GUI and generic S1 point, region and virtual-view adapters are outside this candidate. See the [product and scene alignment notes in Chinese](S1_S2_ALIGNMENT_ZH.md).
