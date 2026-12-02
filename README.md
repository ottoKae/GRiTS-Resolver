# GRiTS-Resolver

## 0.4.0rc1 candidate: S1/S2 product and scene alignment

Read current S1 per-month catalogs and historical store summaries, select scene
or monthly targets explicitly, and read one S2 scene across native 10/20/60 m
groups onto that target. Temporal matches preserve source identities and original
group indices. `same_month` is separate from UTC nearest-time matching.
See the [alignment guide](docs/S1_S2_ALIGNMENT_ZH.md) for selection rules and examples.

Read provenance release v1/v2 with `ProvenanceView` or the existing S1/MultiSensor
resolvers. Explanations bind historical statements and numeric receipts to the
selected output generation. Pending writes, changed releases and invalid scopes
are rejected; reopen after production completes. This does not alter pixel units.
See the [reading and relocation guide](docs/PROVENANCE_READING_ZH.md).

The candidate also validates independent SCL pairing, preserves scene identity
and raw optical DN, and keeps valid zero cloud probability inside SCL coverage.
Use Python 3.12. Producer-contract tests use S1-GRiTS 4.0.0 (`b645ebe`) and
S2-GRiTS 0.2.0 (`41f904c`), pinned in the test workflow. Existing historical
archives do not need republication merely to upgrade the reader. Concurrent
writing/reading and full-year incremental production are not accepted workloads.

```text
S1-GRiTS ── produces ──┐
                       ├── catalog + Zarr ──> GRiTS-Resolver ──> applications / models
S2-GRiTS ── produces ──┘
```

S1-GRiTS and S2-GRiTS are data producers. GRiTS-Resolver is the independent,
read-only consumer layer that discovers product instances, preserves sensor
and track identity, pairs related products, joins calendars, and performs
windowed spatial alignment for downstream applications.

Read-only resolvers for S1-GRiTS and S2-GRiTS canonical Parquet catalogs and
Zarr stores. Data production remains the responsibility of S1-GRiTS and
S2-GRiTS.

## Independent S2 quality companion

An optional `s2_quality_root` enables read-only pairing with an independent,
published SCL companion produced by S2-GRiTS `backfill_quality`:

```python
from grits_resolver import MultiSensorResolver

resolver = MultiSensorResolver(s1_root, s2_root, s2_quality_root=quality_root)
pair = resolver.s2_scene_quality(tile_id="17MPU", item_id=selected_item_id)
quality = resolver.read_s2_quality_on_s1(pair, window=target_window)
# quality: scl (uint8), quality_valid (bool), quality_available, reason
```

The three native groups have independent scene indices: spectral 10 m,
spectral 20 m and quality 20 m. Full scene identity, UTC, publication hashes,
accepted receipts and 20 m grid agreement are validated once at load; window
reads reuse those indices. A changed publication requires a new resolver.
Active or inconsistent publications are rejected; hot loading is unsupported.

Missing quality raises by default. Request `allow_missing=True` when creating
the pair to receive an explicit unavailable result instead. SCL zero stays
`uint8(0)` and has invalid quality coverage; an observed cloud retains its
class and valid coverage. Coverage is separate from a clear-sky decision.
SCL uses nearest-neighbour resampling in single and bulk reads; explicit
bilinear requests are rejected. Consolidated metadata and automatic fill-value
masking are disabled for this raw quality path. This API performs no cloud
masking, compositing, downloads or cleanup. The optional companion path is
tested with the producer's pinned Zarr/xarray/numcodecs environment.

The Ecuador frozen backfill is complete: 2,430 scenes across 39 tiles.
The producer's optional pipeline also passed a one-scene real download and
full-pixel comparison on 2026-10-14. See the public
[SCL usage guide](https://github.com/ottoKae/S2-GRiTS/blob/main/docs/SCL_USAGE_ZH.md)
for the environment lock, independent-store configuration and reading examples.
Operational reports and datasets are local evidence, not package dependencies.

## Installation

Offline tests use generated fixtures. Historical Ecuador data tests are skipped
unless `GRITS_TEST_S1_ROOT` (the expected 11-tile multitrack fixture) and, for
17MPU optical pairing, `GRITS_TEST_S2_ROOT` are explicitly provided. These tests
check specific historical fixtures, not arbitrary datasets. Use a dedicated
pytest `--basetemp` directory and `-p no:cacheprovider`.

```powershell
conda env create -f environment.yml
conda activate py312_grits_resolver
python -m pip install -e . --no-build-isolation
```

## S1 track semantics

An MGRS tile may contain multiple Sentinel-1 tracks for `scenes`, `smonthly`,
and `static`. The resolver never silently collapses them. Product instances
are deduplicated by Zarr store, while their track identity is preserved by the
catalogue `geometry_group_id`.

```python
monthly = resolver.product_tracks("17MNT", "smonthly")
scenes = resolver.product_tracks("17MNT", "scenes")
static = resolver.product_tracks("17MNT", "static")
```

For a dynamic product, `tracks()` returns every track together with the
geometry-correct RTC-STATIC companion. Pairing first uses the exact
`reference_zarr_path`; when one static product is shared by `scenes` and
`smonthly`, the other dynamic product is paired using the common
`geometry_group_id` and `grid_id`.

```python
from grits_resolver import S1GRiTSResolver

root = "data/s1"
resolver = S1GRiTSResolver(root)
pairs = resolver.tracks("17MNT", product_type="smonthly", require_static=True)

assert len(pairs) == 2                 # TK18 and TK91
for pair in pairs:
    print(pair.monthly.zarr_path)
    print(pair.static.zarr_path)
```

Scene stores use the same non-collapsing rule:

```python
scene_pairs = resolver.tracks(
    "17MNT", product_type="scenes", require_static=True,
)
```

For same-coordinate cross-track diagnostics, read every pair independently.
Because the monthly and static products share `grid_id`, transform and shape,
the same row/column denotes the same ground grid cell:

```python
row, col = 2000, 3000
observations = []
for pair in pairs:
    sar, valid, months = resolver.read_monthly(pair, row, col, patch_size=9)
    static, static_valid = resolver.read_static(pair, row, col, patch_size=9)
    observations.append((sar, valid, months, static, static_valid))

common = resolver.common_months(observations[0][2], observations[1][2])
```

The complete paired operation is available directly:

```python
paired = resolver.read_common_pair("17MNT", row=2000, col=3000, patch_size=9)
# paired["sar"]          -> two [2, common_time, 9, 9] arrays
# paired["common_valid"] -> one shared [common_time, 9, 9] mask
# paired["static"]       -> two [6, 9, 9] arrays
```

`sar` has shape `[2,time,9,9]`, `valid` has shape `[time,9,9]`, and
`static` has shape `[6,9,9]` in this order:

1. `local_inc_angle`
2. `inc_angle`
3. `ls_map`
4. `number_of_looks`
5. `rtc_anf_beta0`
6. `rtc_anf_sigma0`

The resolver does not combine months from different tracks. A downstream
best-track workflow may explicitly rank complete tracks, while a causal
cross-track experiment must retain all tracks and impose its own common-valid
calendar mask.

## S1/S2 virtual cube

`MultiSensorResolver` aligns selected S2 windows to an explicit S1 grid, including
10 m and 30 m scene or monthly products. Equal MGRS IDs do not imply equal extent,
origin or pixel alignment. Source stores remain on their original grids.

```python
import numpy as np
from grits_resolver import MultiSensorResolver
from grits_resolver.spatial import TargetWindow

resolver = MultiSensorResolver(s1_root, s2_root)
matches = resolver.time_join(
    "17MPU", s1_track=18, s2_track=32, method="same_month",
)
match = next(m for m in matches if m.right_index is not None)
bands = resolver.read_s2_variables_on_s1(
    "17MPU", ["blue", "green", "red", "nir_narrow", "swir_1", "swir_2"],
    s2_item_id=match.s2_entry.row["item_id"],
    s2_collection=match.s2_entry.row["source_collection"],
    target_entry=match.s1_entry,
    window=TargetWindow(1300, 2200, 256, 256),
)
```

Choose track IDs and a window that exist in your archive. An ambiguous store or
reverse join with equal-time candidates requires explicit selection. Each native
group uses its own scene index; returned optical values remain raw DN. Apply the
selected source's scale/offset explicitly when physical reflectance is needed.

`exact`, `nearest`, `backward`, and `forward` compare UTC labels. Set a tolerance
for nearest-time use; the Python API retains its historical unlimited default.
For S1 scenes use `s1_product_type="scenes"`. For monthly comparisons,
`same_month` maps each selected S2 scene to the S1 product in the same calendar
month; use `left="s2"` and omit tolerance. It does not composite or fill gaps.
Unmatched observations keep `right_index=None` and the absent side's entry is
`None`. `delta` remains the actual difference between stored representative times.

With automatic native groups, `s2_time_index` refers to the 20 m reference axis;
with an explicit `resolution_group` it refers to that group's axis. Prefer
`s2_item_id` for cross-group reads. A missing band fails explicitly, without
substituting another scene. Independent SCL companions retain their own identity
and coverage checks; SCL coverage is not a clear-sky decision.

Operations are windowed and do not modify source catalogs or Zarr stores. This
candidate does not publish `OpticalDailyResolver`, a GUI, or generic adapters for
S1 point/region/virtual-view products.
