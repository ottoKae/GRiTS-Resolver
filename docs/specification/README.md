# GRiTS Data Cube Specification v0.1

[Series guide](../../README.md) · [简体中文](README.zh-CN.md) · [JSON Schema](cube.schema.json) · [12 product profiles](tools.json)

**Working draft.** A product profile tells a reader how a collection organizes place, time and measurements. The schema validates one profile. The directory contains one representative profile per tool. It describes the data families, not every product variant or a particular user's inventory.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="../../assets/series-flow-mobile.svg">
    <img src="../../assets/series-flow.svg" width="100%" alt="Data tools retain distinct spatial references, time axes and quality information. S1 and S2 have a paired reader.">
  </picture>
</p>

## What a profile describes

Every profile declares `version`, `id`, `repository` and `access`, plus seven sections.

| Section | Required in a profile | Check in a concrete archive |
| --- | --- | --- |
| `spatial` | Reference and observation support | For grids, CRS, affine transform, axis order, shape and cell edges or centers. For sites, beams and swaths, native geometry, ID and location uncertainty where known. |
| `temporal` | Period and clock | Timestamp or interval, calendar and zone. Preserve the acquisition time as well as the selection or composite label. |
| `variables` | At least one name and unit | Band order, dtype, fill, scale, offset, units after decoding and the order of transformations. |
| `quality` | Screening rule and missing-value convention | Retain masks, flag meanings, eligible counts, denominators and reasons for exclusion. |
| `provenance` | Product and source identity | Collection version, scene or granule IDs, processing version, selection settings and checksums where available. |
| `storage` | Representation | Read the source catalog, keys, group names, chunking and completion markers before selecting a window. |
| `update` | Logical key and revision policy | Verify the source revision. Keep an audit record when substituting a revised observation. Check for incomplete writes and duplicate keys. |

A **profile** helps select a product. An **archive** supplies the exact coordinates, values and source records. Passing the schema check alone cannot certify data integrity, physical units or co-registration. The draft does not require an extra file in any existing archive.

## Comparing records

1. Locate a footprint or point in the declared reference. For north-up raster windows, document `(row, column, height, width)` from zero and outer edges in west, south, east, north order. Check all four edges before claiming equal spatial support.
2. Keep separate time axes. Use explicit half-open intervals `[start, end)` for queries. Convert source-specific inclusive bounds at the service boundary. Preserve a camera's local standard time and the year support of an embedding.
3. Apply per-product quality rules before reduction. If a comparison requires a common pixel set, state how it is constructed. Return the number of qualifying cells and the denominator even when no value is reported.
4. Join only under an explicit rule, such as the same scene ID, overlap of periods, or a nearest time with a tolerance. Report the original IDs, times and offsets. Record any resampling method.
5. Retain the source representation. An MGRS tile can index a lidar shot without turning it into a raster pixel. A 0.25° air temperature node can provide regional context without acquiring a 10 m footprint.

## Validate the directory

Run from the repository root in a Python 3.12 environment with the development dependencies.

```sh
python -m pip install ".[dev]"
python examples/series.py --find temperature
```

```python
import json
from pathlib import Path
from jsonschema import Draft202012Validator

folder = Path("docs/specification")
schema = json.loads((folder / "cube.schema.json").read_text(encoding="utf-8"))
profiles = json.loads((folder / "tools.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema)
for profile in profiles:
    validator.validate(profile)
print(len(profiles))
```

The [offline checks](../../tests/test_series_guide.py) also verify unique IDs, bilingual project links, example windows and gap handling. The [Shenzhen Bay case](../SHENZHEN.md) uses seven of the twelve profiles. Access and reuse conditions remain with the individual projects and providers.
