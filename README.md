<p align="center">
  <img src="assets/grits-data-cubes.svg" width="313" alt="GRiTS Data Cubes">
</p>
<p align="center">
  <strong>Track one place over time with satellite, weather and field data.</strong><br>
  <em>Gridded Time Series · Local data cubes</em>
</p>
<p align="center"><a href="README.zh-CN.md">简体中文</a> · <strong>English</strong></p>

<p align="center"><a href="#shenzhen-bay-time-series">Shenzhen Bay</a> · <a href="#choose-a-data-tool">12 tools</a> · <a href="#quick-start">Quick start</a></p>

---

🛰️ The **[GRiTS Data Cubes](#choose-a-data-tool)** series organizes local observations by place and time.<br>
📦 **[GRiTS-Resolver](#grits-resolver)** reads and aligns Sentinel-1 and Sentinel-2 cubes.

## Shenzhen Bay time series

How does the same **270 m × 270 m** patch look across nine years? Sentinel-2 records individual dates, Sentinel-1 tracks monthly backscatter, and AlphaEarth summarizes each year.

<p align="center">
  <a href="assets/shenzhen-bay.png">
    <picture>
      <source media="(max-width: 600px)" srcset="assets/shenzhen-bay-mobile.png">
      <img src="assets/shenzhen-bay.png" width="100%" alt="The same 270 m square in Shenzhen Bay, 2017–2025. NDVI on 58 dates, VV and VH in 105 months and nine years of embedding similarity.">
    </picture>
  </a>
</p>

**Legend**　The white box marks the same ground area in each map. Rings mark the corresponding dates. Green dots show NDVI, blue and orange lines show VV and VH in dB, and purple bars compare each annual embedding to 2017.

Of the local observations selected for 2017–2025, **58 optical dates, 105 radar months and 9 years of embeddings** passed screening. AEF-GRiTS supplies the annual vectors separately.

[Observation calendar](docs/SHENZHEN.md) · [Window and map settings](docs/SHENZHEN.md#locate-the-window) · [Full size](assets/shenzhen-bay.png) · [Mobile](assets/shenzhen-bay-mobile.png)

Contains modified Copernicus Sentinel data 2017–2025. Radar processing by NASA OPERA. The AlphaEarth Foundations Satellite Embedding dataset is produced by Google and Google DeepMind. [Data credits and terms](docs/SHENZHEN.md#credits)

## Choose a data tool

Each of the 12 tools works on its own. Choose a variable, time scale and spatial unit, then follow the project link for access requirements and examples.

[Imagery](#surface-imagery) · [Environment](#temperature-and-environment) · [Land features](#phenology-height-and-embeddings)

### Surface imagery

| Tool and task | Data, grid and access |
| --- | --- |
| [S1-GRiTS](https://github.com/ottoKae/S1-GRiTS/blob/main/README.md)<br>Radar | Group OPERA RTC-S1 by MGRS tile and track. Read scene or monthly VV and VH from Zarr. Public ASF access. |
| [S2-GRiTS](https://github.com/ottoKae/S2-GRiTS/blob/main/README.md)<br>Multispectral scenes | Sentinel-2 L2A by MGRS tile. Keep 10, 20 and 60 m groups and SCL in Zarr. Earth Search needs no login. |
| [LandSat-GRiTS](https://github.com/ottoKae/LandSat-GRiTS/blob/main/README.md)<br>Long image records | Archive Landsat scenes in Zarr by MGRS extent. Distinguish 60 m MSS L1 from 30 m multispectral L2. Planetary Computer is available. Optional AWS access may incur fees. |
| [HLS-GRiTS](https://github.com/ottoKae/HLS-GRiTS/blob/main/README.md)<br>Harmonized optical data | NASA HLS L30 and S30 harmonize Landsat and Sentinel-2 at 30 m. Read MGRS scenes or monthly composites as GeoTIFF or Zarr. Earthdata Login required. |
| [PS-GRiTS](https://github.com/ottoKae/PS-GRiTS/blob/main/README_EN.md)<br>PlanetScope | Archive PSScene TIFFs by acquisition and Basemaps by period and native quad. Planet credentials are required. Check licenses and quotas. |

### Temperature and environment

| Tool and task | Data, grid and access |
| --- | --- |
| [S3-GRiTS](https://github.com/ottoKae/S3-GRiTS/blob/main/README.md)<br>Surface temperature | Track Sentinel-3 SLSTR by pass. Keep ~1 km swath records in Parquet and 0.01° target cells in Zarr. Anonymous Planetary Computer downloads. |
| [ERA5-GRiTS](https://github.com/ottoKae/ERA5-GRiTS/blob/main/README_EN.md)<br>Hourly weather | Read ERA5 reanalysis from NSF NCAR GDEX at 0.25° in Zarr. Query 2 m air temperature or wind by UTC hour. No CDS account required. |
| [NTL-GRiTS](https://github.com/ottoKae/NTL-GRiTS/blob/main/README.md)<br>Nighttime lights | Keep NASA Black Marble A1–A4 on the native 15″ grid in Zarr. Choose daily at-sensor or corrected radiance, monthly or annual composites. Earthdata Login for downloads. |
| [S5P-GRiTS](https://github.com/ottoKae/S5P-GRiTS/blob/main/README.md)<br>Atmosphere and clouds | Archive Sentinel-5P L3 passes as 1° windows in Zarr with 0.01° sampling. NO₂, SO₂, CO, absorbing aerosol index and cloud fraction. Requires an authorized Earth Engine project. |

### Phenology, height and embeddings

| Tool and task | Data, grid and access |
| --- | --- |
| [PhenoCam-GRiTS](https://github.com/ottoKae/PhenoCam-GRiTS/blob/main/README.md)<br>Ground phenology | Follow daily greenness by site, camera view and ROI. Link photos and masks. Network is open. Protected ORNL files require Earthdata Login. |
| [LiDAR-GRiTS](https://github.com/ottoKae/LiDAR-GRiTS/blob/main/README.md)<br>Canopy and terrain | Select by MGRS. Keep GEDI footprints, ATL08 segments and GLAS shots in annual GeoParquet. Public CMR search, Earthdata Login for downloads. |
| [AEF-GRiTS](https://github.com/ottoKae/AEF-GRiTS/blob/main/README.md)<br>Surface features | Google Satellite Embedding V1 encodes 64 features per 10 m UTM pixel per year. Use Parquet points or Zarr and GeoTIFF grids. Requires an authorized Earth Engine project for retrieval. |

---

## GRiTS-Resolver

<p align="center"><img src="assets/logo.svg" width="146" alt="GRiTS-Resolver"></p>

<p align="center">
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&amp;logoColor=white" width="95" alt="Python 3.12"></a>
  <a href="#quick-start"><img src="https://img.shields.io/badge/mode-read--only-117971" width="100" alt="read-only"></a>
  <a href="#data-cube-structure"><img src="https://img.shields.io/badge/MGRS-355977" width="49" alt="MGRS"></a>
</p>
<p align="center">
  <a href="#data-products-and-bands"><img src="https://img.shields.io/badge/Parquet-117971" width="56" alt="Parquet"></a>
  <a href="#data-cube-structure"><img src="https://img.shields.io/badge/Zarr-v3-117971" width="61" alt="Zarr v3"></a>
  <a href="#usage-examples"><img src="https://img.shields.io/badge/xarray-355977" width="52" alt="xarray"></a>
</p>

This repository hosts the series guide and **GRiTS-Resolver 0.4.0rc1**. The Python package reads windows from compatible S1 and S2 catalogs and Zarr stores, preserving tracks, scene identities, time offsets and quality flags. Other products use their own readers.

[Try offline](#quick-start) · [Radar window](#usage-examples) · [Align S1 and S2](docs/READING.md#virtual-reads) · [AI Agent](#ai-agent)

## Data products and bands

| Field | Meaning and units |
| --- | --- |
| `VV_dB`, `VH_dB` | Co- and cross-polarised radar backscatter in dB. `n_obs` counts observations. |
| S1 `static` | Incidence angles, layover and shadow, looks and RTC factors. [Six fields in order](docs/READING.md#radar-tracks) |
| S2 B02–B04, B08 | Blue, green, red and broad NIR at 10 m. Use the scene’s scale and offset to convert DN to reflectance. |
| S2 B05–B07, B8A, B11, B12 | Red edge, narrow NIR and two SWIR bands at 20 m. B01 (coastal aerosol) and B09 (water vapour) are 60 m where present. |
| S2 `scl` | Scene classes at 20 m. Class 0 has no coverage. Cloud probability can be 0% and uses 255 for missing coverage. |

## Data cube structure

**Target grid reference**　For Shenzhen Bay, start on the native 10 m AlphaEarth grid in UTM zone 49N (`EPSG:32649`). The MGRS code `49QHE` selects the tile. Its grid transform places the sample.

<p align="center">
  <a href="assets/native-windows.svg">
    <picture>
      <source media="(max-width: 600px)" srcset="assets/native-windows-mobile.svg">
      <img src="assets/native-windows.svg" width="100%" alt="One footprint covers 27 × 27 cells at 10 m or 9 × 9 cells at 30 m. Each source keeps its time labels and quality mask.">
    </picture>
  </a>
</p>

The same bounds span **27 × 27** S2 and AEF cells or **9 × 9** S1 cells. The sample keeps these grids and their independent time axes. Only the 20 m SCL classes are sampled onto the optical 10 m grid by nearest neighbour.

For a pixel-by-pixel comparison on a single grid, select an S1 track as the target instead. [Virtual reads](docs/READING.md#virtual-reads) align an S2 window on demand. Source Parquet catalogues and Zarr arrays stay unchanged. Reopen the reader after an archive update.

## Data quality and time series

Each point in the Shenzhen Bay figure is the median of valid cells in the patch. This example requires at least 80% valid cells per observation. Choose a threshold for your own use case.

- **By scene**　58 of 72 optical dates passed. Screen with SCL and compute per-pixel NDVI from calibrated B08 and B04.
- **By month**　Of 108 calendar months, 106 have ascending TK11 records and 105 passed. July 2024 and June 2025 have no local records. February 2025 has a record with zero valid cells. The lines break at all three gaps.
- **By year**　All nine years have 64-component vectors paired with 2017 at the same pixels. The median cosine similarity in 2025 was **0.624**. This score cannot tell us the probability of surface change.

[Check the numbers and thresholds](docs/SHENZHEN.md#recover-the-numbers) · [Quality, time and provenance](docs/READING.md)

<a name="installation"></a>

## Quick start

Use **Python 3.12** in a fresh environment at the repository root. Installation may fetch dependencies. The following date match runs offline without data, login or output files.

```sh
python -m pip install .
grits-resolver --help
```

Try these **synthetic dates** in Python.

```python
import numpy as np
from grits_resolver import join_times

left = np.array(["2025-01-04", "2025-02-20", "2025-03-08"], dtype="datetime64[D]")
right = np.array(["2025-01-02", "2025-02-06", "2025-03-10"], dtype="datetime64[D]")
pairs = join_times(left, right, method="nearest", tolerance=np.timedelta64(5, "D"))
print([m.right_index for m in pairs])
```

The output is `[0, None, 2]`. The nearest February observation falls outside the five-day window. The left-hand date stays in the result.

## Usage examples

**Check the time offset.** In the same session, subtract each left date from its match.

```python
day = np.timedelta64(1, "D")
print([None if m.delta is None else int(m.delta / day) for m in pairs])
```

`[-2, None, 2]` means two days earlier, unmatched and two days later. Choose `backward` when a future observation would be inappropriate.

**Recover the December 2025 radar point.** Set `GRITS_S1` to the S1 archive directory containing `catalog.parquet`. The row and column below are specific to this grid.

```python
import os
import numpy as np
from grits_resolver import S1GRiTSResolver

reader = S1GRiTSResolver(os.environ["GRITS_S1"])
tracks = reader.tracks("49QHE", product_type="smonthly")
track, = (p for p in tracks if p.track_key == "49QHE_ASCENDING_TK11")
sar, valid, months = reader.read_monthly(track, 1201, 995, patch_size=9)
i, = np.flatnonzero(months == "2025-12")
keep = valid[i]
if keep.sum() >= 65:
    vv, vh = np.median(sar[:, i][:, keep], axis=1)
    print(int(keep.sum()), f"{vv:.2f}", f"{vh:.2f}")
else:
    print(int(keep.sum()), None, None)
```

The output `81 0.43 -8.95` gives the valid count and median VV and VH in dB. The reader fills invalid positions with zeros, so apply the mask before computing statistics.

## AI Agent

An agent with access to local Python and permission to read the archive can run the same examples.

> Read tile 49QHE on ascending track TK11 for December 2025. Use a 9 × 9 patch centred at row 1201, column 995. Report the track, month, valid count and median VV and VH in dB. If fewer than 65 cells pass, return the count and leave the medians empty. If the archive is unavailable, report the missing input. Work offline and leave the files unchanged.

## Documentation and citation

- [Reading guide](docs/READING.md) · [Environment](environment.yml) · [Changelog](CHANGELOG.md)
- Technical notes in Chinese cover [scene alignment](docs/S1_S2_ALIGNMENT_ZH.md), [cross-tile quality](docs/CROSS_TILE_QUALITY_20261016_ZH.md) and [provenance and relocation](docs/PROVENANCE_READING_ZH.md).
- [Shenzhen Bay data credits](docs/SHENZHEN.md#credits). Cite the reader version, input collections, grid, track, dates and screening criteria. Each project has its own terms. [This package](pyproject.toml) has no declared software license.
