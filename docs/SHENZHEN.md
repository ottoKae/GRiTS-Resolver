# Shenzhen Bay through 12 GRiTS tools

[Series home](../README.md) · [简体中文](SHENZHEN.zh-CN.md) · [Notebook](../examples/shenzhen_bay.ipynb) · [Reader guide](READING.md)

The [overview figure](../assets/shenzhen-series.png) starts with four views of the coast. The mobile layout shows the first and last views. The cross locates a **270 m square** in MGRS `49QHE`, centred at 113.971149° E, 22.527422° N. A fixed patch, a grid cell containing its centre and a nearby weather node answer different questions. Each series keeps its own units and clock.

## What the local sample contains

The counts below come from the archived scenes and point queries for this example. A returned record can fail screening. An empty slot has no record to screen. The historical Landsat selection has no expected monthly calendar.

### The seven core sources

| Source and quantity | Accepted / returned | Empty slots |
| --- | ---: | --- |
| [Landsat](https://github.com/ottoKae/LandSat-GRiTS) · red and NIR coverage | 23 / 43 scenes in seven selected years | Irregular selection |
| [S2](https://github.com/ottoKae/S2-GRiTS) · scene NDVI | 58 / 72 dates | 36 of 108 months |
| [S1](https://github.com/ottoKae/S1-GRiTS) · monthly VV and VH in dB | 105 / 106 months | 2 of 108 months |
| [AEF](https://github.com/ottoKae/AEF-GRiTS) · cosine similarity to 2017 | 9 / 9 years | 0 of 9 years |
| [NTL](https://github.com/ottoKae/NTL-GRiTS) · night radiance in nW cm⁻² sr⁻¹ | 84 / 107 windows | 1 of 108 windows |
| [S3](https://github.com/ottoKae/S3-GRiTS) · daytime land surface temperature in °C | 41 / 90 windows | 2 of 92 windows |
| [ERA5](https://github.com/ottoKae/ERA5-GRiTS) · 2 m air temperature in °C | 108 / 108 windows | 0 of 108 windows |

**What coincides?** From January 2017 to December 2025, S1 radar and S2 optical data both passed in 55 months. Radar alone passed in 50, optical alone in three. Add NTL, S3 and ERA5 and restrict the calendar to May 2018 through December 2025. All five passed in **25 of 92 months**. In only **six** of those months did the selected optical image fall within days 1–5. Even then the times can differ. Keep annual features and irregular Landsat scenes out of this monthly intersection.

### Five additional checks

| Tool and spatial support | Records checked | Reading the figure |
| --- | --- | --- |
| [HLS-GRiTS](https://github.com/ottoKae/HLS-GRiTS) · same 270 m square | 241 of 766 scenes passed in 2017–2025 | Candidates in all 108 months, usable NDVI in 84 |
| [S5P-GRiTS](https://github.com/ottoKae/S5P-GRiTS) · cell containing the centre | 198 valid NO₂ readings among 6,261 candidate assets from July 2018 | 73 of 90 five-day windows yielded a median |
| [PS-GRiTS](https://github.com/ottoKae/PS-GRiTS) · same 270 m square | 23 local scenes selected across all 12 months of 2025 | Bars show the number of verified selections per month. Revisit frequency cannot be inferred |
| [LiDAR-GRiTS](https://github.com/ottoKae/LiDAR-GRiTS) · 15.36 km square | 11 days with GEDI and 5 with ATL08 in 2021 | Each cell counts UTC dates with records that month. Empty dark cells mean zero dates |
| [PhenoCam-GRiTS](https://github.com/ottoKae/PhenoCam-GRiTS) · same map extent | None of the 1,087 camera sites in the 2026-10-23 snapshot lay inside | The nearest was about 666 km from the sample centre. No off-site greenness curve is shown |

**Why 89 months?** Both optical samples passed in 53 months, S2 alone in 5 and HLS alone in 31. Neither passed in 19 months. HLS also uses Sentinel-2 scenes, so the rows can share input observations. Both use a 0–0.5 NDVI scale. The series stay separate, with no interpolation or cross-sensor averaging. Adding HLS and S5P to the five monthly sources above gives **22 of 90 months** with all seven passing from July 2018 through December 2025. A common month does not establish simultaneous acquisition.

<details>
<summary>Recheck the spatial windows, time labels and quality rules</summary>

**HLS reflectance.** Query NASA HLS v2.0 [L30](https://doi.org/10.5067/HLS/HLSL30.002) and [S30](https://doi.org/10.5067/HLS/HLSS30.002) through Earth Engine for identifiers starting with `T49QHE_`. Use the native 30 m grid in EPSG:32649, with the top left corner at (799980, 2500020). Read 9 × 9 cells from zero-based row 188, column 184. Use the returned red B4 and NIR B5 (L30) or B8A (S30) reflectances without rescaling.

Exclude missing values, Fmask 255 and pixels with the cloud, adjacent cloud or shadow bits set (bits 1, 2 and 3, counting from 0). Require finite, nonnegative red and NIR and a positive sum. Compute `(NIR − red) / (NIR + red)` per pixel. Take the spatial median only when at least 65 cells pass. L30 contributed 79 of 228 scenes and S30 contributed 162 of 538. Plot the median of accepted scene medians each month, counting distinct scenes separately even on the same day. Rechecked with the HLS-GRiTS [mask](https://github.com/ottoKae/HLS-GRiTS/blob/main/src/hlsgrits/cloud_mask.py) and [index](https://github.com/ottoKae/HLS-GRiTS/blob/main/src/hlsgrits/indices.py) functions. This example uses no scene-wide cloud limit.

**Atmospheric context.** Filter [Sentinel-5P OFFL L3 NO₂](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S5P_OFFL_L3_NO2) by UTC asset start time on days 1–5 of each month. Locate (113.975° E, 22.525° N) on the S5P-GRiTS 0.01° target grid. Take the median of finite, unmasked `tropospheric_NO2_column_number_density` readings across assets in each window, keeping valid zeros and negative values. Multiply mol m⁻² by 10⁶ for µmol m⁻². The grid spacing does not describe the instrument footprint. An asset bounding box can intersect without a valid retrieval. Only 1 of 71 candidates had a value here in December 2025.

**PlanetScope selections.** The local Planet Labs selection comprises 12 SR8 and 11 SR4 scenes. Check delivery manifests, file digests, acquisition dates and quality masks. Transform native pixel centres into the sample CRS, select centres inside the square and keep image values on their native grids. Verify red and NIR coverage with the [UDM2](https://docs.planet.com/data/imagery/udm/) clear flag and require at least 80% usable pixels per scene. The bars summarize the selected local archive. Imagery, reflectances, individual identifiers and asset links stay private.

**Laser observations.** Use the map edges `(799980, 2484660, 815340, 2500020)` in EPSG:32649 with west and south inclusive, east and north exclusive. Check active LiDAR-GRiTS partitions and unique observation IDs. In 2021 the view contained 12,875 [GEDI02_A V003](https://data.nasa.gov/dataset/gedi-l2a-elevation-and-height-metrics-data-global-footprint-level-v003) footprint centres and 2,229 [ATL08 V007](https://nsidc.org/data/atl08/versions/7) segment locations. Of those, 4,718 GEDI shots met `quality_flag=1` and `degrade_flag=0`, and 1,368 ATL08 segments had finite `h_canopy`. Count distinct observation days before height screening. Inside the 270 m square there were no GEDI centres and only 2 ATL08 segments, both on 2021-12-01. The 2006 [GLAH14 V034](https://nsidc.org/data/glah14/versions/34) archive had no observations in the map extent.

**Camera inventory.** Reconcile both cached pages of the [PhenoCam Network camera list](https://phenocam.nau.edu/api/cameras/) by site name. Test each camera location against the view and use WGS84 ellipsoidal distance to the sample centre. This coverage check applies to that inventory snapshot only.

</details>

## Run the example

The commands and notebook below cover the [seven core sources](../assets/shenzhen-seven.png) and their calendar overlap. The five additional checks above use separate archive or sampling procedures.

Start in a repository checkout with Python 3.12. The first two commands use the standard library, stay offline and need no accounts. The [bilingual notebook](../examples/shenzhen_bay.ipynb) also shows how to compare calendars. Its default values are **synthetic**.

```sh
python examples/series.py --find temperature
python examples/series.py --demo --month 2025-12
```

### Use local observations

The following commands require compatible archives or point exports. Install the relevant projects in their own environments as needed. Run from this checkout, substitute the paths and use a **fresh, private output directory** outside version control. The example uses a UTF-8 shell and a sibling directory. Run only the exporters for the inputs you have.

```sh
mkdir ../local-exports
python examples/shenzhen_bay/read_cubes.py --s1 S1_ROOT --s2 S2_ROOT --scl SCL_ROOT --aef AEF_ZARR > ../local-exports/fine.json
python examples/shenzhen_bay/read_landsat.py STORE_A STORE_B > ../local-exports/landsat.json
python examples/shenzhen_bay/read_context.py POINT_EXPORTS > ../local-exports/context.json
python examples/series.py --input ../local-exports
python examples/series.py --input ../local-exports --month 2025-12
```

**Check calendar overlap.** `expected` counts months in the shared calendar. `any_pass` counts months with at least one usable source. `all_pass` counts months in which every source passed. `months` lists only the latter. Missing inputs are reported by name.

```sh
python examples/series.py --input ../local-exports --overlap s1 s2
python examples/series.py --input ../local-exports --overlap s1 s2 ntl s3 era5
```

- [Read a patch](../examples/shenzhen_bay/read_cubes.py) with GRiTS-Resolver and optionally AEF-GRiTS. Supply the S1 and S2 catalog roots, the matching SCL companion root and optionally the annual Zarr path. For a relocated companion pair, supply `--old-roots OLD_S2 OLD_SCL` in the exact order and spelling recorded in `companion.json`.
- [Check Landsat coverage](../examples/shenzhen_bay/read_landsat.py) with LandSat-GRiTS. Supply one or more committed Zarr stores for this tile. Scene identity matters when adjacent rows share a date.
- [Screen point exports](../examples/shenzhen_bay/read_context.py) with the relevant NTL, S3 and ERA5 readers. This step reads local files. Add `--source s1 --records` to the December query for a single source. Omit `--month` to inspect all its records. The [agent guide](AGENT.md) explains the status fields.

**Expected check.** In December 2025 the S1 medians are +0.43 and −8.95 dB. ERA5 has five accepted samples with a median of 23.18 °C. All 11 SLSTR candidate passes failed the screen, so a surface–air temperature difference is unavailable. Matching the historical counts requires the same inputs and selection. This repository includes figures, methods and example code. It distributes no raw observations.

### Prepare the point inputs

The optional [query builders](../examples/shenzhen_bay/queries.py) describe one location. They do not submit requests. Use your own approved account, check service terms and quota first, and keep responses and credentials private.

- **Earth Engine.** Pass an initialized Earth Engine client to `earth_engine(ee, "ntl", 2017, 2020)`. Use consecutive three-year intervals for `ntl` and one-year intervals for `era` through 2025, with the stop year excluded. Only evaluate the lazy dictionary if authorized. Save its JSON result with `collection`, `projection` and `rows` under `POINT_EXPORTS/ntl/2017-01-01_2020-01-01.json` or `POINT_EXPORTS/era/2017-01-01_2018-01-01.json`, adjusting the dates for each interval.
- **Copernicus Data Space Ecosystem (CDSE).** `sentinel_hub("2025-12")` builds a single-cell Process API request. For each authorized month, save `{"request": body, "rows": userdata["pixels"][0]}` as JSON under `POINT_EXPORTS/s3/YYYY-MM.json`. Here `body` is the exact request and `userdata` is the returned JSON object. Keep empty results. Do not include HTTP headers.

## Historical Landsat views

The 20 local stores span **1973, 1978, 1979, 2001, 2010, 2011 and 2025**. Count cells with both red and near-infrared bands present, finite and valid in the archive. A scene passes at 80% coverage. This check alone cannot establish cloud-free conditions.

| Collection | Window in the 49QHE store | Accepted |
| --- | --- | ---: |
| MSS L1, 60 m | `94, 92, 4, 4` · centres strictly inside the square, covering the northwestern 240 m square | 19 / 30 |
| TM, ETM+ and OLI L2, 30 m | `188, 184, 9, 9` · the full 270 m square | 4 / 13 |

Each map is 15.36 km wide, north up, starting at row and column zero. **Display only.** Use NIR, red and green. Clip, normalize and raise to 0.82. The first scene uses digital numbers. The other three use per-asset reflectance scales and offsets with one shared stretch. The colours alone cannot measure a trend across those levels.

| Date | Collection 2 item | Display ranges in channel order |
| --- | --- | --- |
| 1973-12-25 | `LM01_L1TP_131044_19731225_02_T2` | 13–112, 28–90, 40–75 |
| 2001-11-20 | `LE07_L2SP_122044_20011120_02_T1` | 0.008–0.400, 0.016–0.260, 0.022–0.230 |
| 2010-12-23 | `LT05_L2SP_122044_20101223_02_T1` | Same L2 stretch |
| 2025-12-08 | `LC09_L2SP_122044_20251208_02_T1` | Same L2 stretch |

## Environmental context

Take the median of qualifying samples from **days 1–5 UTC** of each month, leaving an empty value if none qualifies. Keep the candidate count beside it. These short windows cannot stand in for full-month means. The environmental grids extend beyond the 270 m square.

- **Night lights.** Earth Engine `NASA/VIIRS/002/VNP46A2`, 15″ cell `h29v06`, row 1793, column 953. Use direct `DNB_BRDF_Corrected_NTL` in the supplied physical units, without gap filling or a second scale correction. Require valid radiance, mandatory quality 0 and snow 0. In `QF_Cloud_Mask` require bit 0 clear, bits 4–5 at least 2, and bits 6–10 clear. NTL-GRiTS checks the location and mandatory quality. **205 of 529** daily readings passed. August 2022 had no record.
- **Surface temperature.** CDSE Sentinel-3 SLSTR L2, `_NT_` products. Query one 0.01° target cell at `[113.97, 22.52, 113.98, 22.53]` in longitude and latitude with nearest sampling. S3-GRiTS parses the names. Within each window, group by platform, cycle and relative orbit. Per frame, prefer the highest processing baseline, then latest creation. Require exactly one covered frame, positive finite LST, finite nonnegative uncertainty, `CONFIDENCE` bit 10 set and bits 5, 8, 9, 11, 14 and 15 clear. This screen uses the service flags and omits full swath Bayesian quality layers. **1,005 rows** yielded **997 candidate passes** and **68 accepted passes**. March and April 2020 had no record.
- **Air temperature.** Earth Engine `ECMWF/ERA5/HOURLY`, 0.25° reanalysis node at 114° E, 22.5° N, global row 270 and column 456. Select `temperature_2m` at 06 UTC (14:00 in Shenzhen). ERA5-GRiTS checks the node, UTC time, unit and value by exporting the selected node to a temporary station-format CSV. **540 of 540** values passed. This is regional reanalysis. Both temperature series use K − 273.15 to obtain °C.

## Inside the 270 m square

The three columns use Sentinel-2 scenes and classification layers from S2-GRiTS, monthly radar backscatter from S1-GRiTS and annual vectors from AEF-GRiTS. Each project builds its own archive. The comparison holds a 270 m square fixed across all three time scales.

<p align="center">
  <a href="../assets/shenzhen-bay.png">
    <picture>
      <source media="(max-width: 600px)" srcset="../assets/shenzhen-bay-mobile.png">
      <img src="../assets/shenzhen-bay.png" width="100%" alt="The same 270 m square in Shenzhen Bay, 2017–2025. NDVI on 58 dates, VV and VH in 105 months and nine years of embedding similarity.">
    </picture>
  </a>
</p>

**Legend**　The white box marks the same ground area in each map. Rings mark the corresponding dates. Green dots show NDVI, blue and orange lines show VV and VH in dB, and purple bars compare each annual embedding to 2017.

### Observation calendar

<p align="center">
  <a href="../assets/shenzhen-bay.png">
    <picture>
      <source media="(max-width: 600px)" srcset="../assets/shenzhen-calendar-mobile.png">
      <img src="../assets/shenzhen-calendar.png" width="100%" alt="Shenzhen Bay, 2017–2025. The marked window has 58 optical dates, 105 radar months and 9 years of embeddings after quality checks. Open the three time series.">
    </picture>
  </a>
</p>

**Legend**　The white square marks the window. Bright cells pass screening, orange crosses mark rejected records and dark cells have no local record. Each month holds at most one selected optical scene and one radar composite. Embeddings are annual. The colors in the calendar show availability.

[Open the series](../assets/shenzhen-bay.png) · [Full calendar](../assets/shenzhen-calendar.png) · [Mobile calendar](../assets/shenzhen-calendar-mobile.png)

**Why distinguish two kinds of gap?** June 2025 has no local radar record. February 2025 has a record but no qualifying pixel. Check the catalog and archive coverage in the first case. Check masks, observation counts and quality rules in the second. Leave both values missing. A zero in dB is a measurement.

## Reproduce the figure

The [three time series](../assets/shenzhen-bay.png) use a **local selection**. The results do not establish how often a satellite revisits the site or whether other imagery is available.

### Locate the window

Use north-up UTM coordinates in metres, EPSG:32649. Bounds below are outer cell edges in west, south, east, north order. Windows use zero-based `(row, column, height, width)`.

| Layer | Sample | Map |
| --- | --- | --- |
| AEF and S2 at 10 m | `564, 552, 27, 27` | `342, 0, 1089, 861` |
| S1 at 30 m | `1197, 991, 9, 9` | `1123, 807, 363, 287` |

- The 10 m grid starts at `(799980, 2500020)` and the radar grid at `(775770, 2530290)`. Columns increase eastward and rows southward.
- The **sample** covers `(805500, 2494110, 805770, 2494380)`. Use the same edges for all readings. The **map** spans `(799980, 2485710, 808590, 2496600)`, 8.61 × 10.89 km. Map-wide pixels do not enter the time series.
- The sample uses optical pixels on their own grid. Only the SCL is sampled by nearest pixel centre. A 20 m class assigned to a 10 m pixel carries the support of the original 20 m cell.

### Map recipe

Use the channel order below in red, green, blue order. Clip each channel to the given range and map it linearly to 0–1. Apply the power only to the S2 result. These stretches affect display only.

- **S2 · 9 December 2025.** `S2C_T49QHE_20251209T030126_L2A`, catalogue UTC `2025-12-09T03:11:53.054Z`. B04, B03, B02 surface reflectance, each 0.021–0.265, power 0.63. SCL 4/5/6 and usable RGB yield 937,485 of 937,629 map pixels.
- **S1 · December 2025.** `49QHE_ASCENDING_TK11`, monthly RTC. VH [−24, 0], VV [−22, 4] and VV − VH [1, 14] in dB. All 104,181 map cells qualify with 2–4 observations. Each native radar pixel spans three screen samples along each axis in the full map.
- **AEF · 2025.** A02 [−0.19, 0.32], A16 [−0.25, 0.38], A09 [−0.23, 0.24]. All 937,629 map vectors qualify. Colour represents three components of the embedding. The time series uses all 64.

### Recover the numbers

1. **Optical.** Resolve the same collection, tile and item in each group. Reject source nodata, then read `scale` and `offset` from the red and NIR assets in `source_assets_json`. This snapshot uses `DN × 0.0001 − 0.1`. Require finite, nonnegative reflectances with a positive sum and SCL in 4/5/6. Take the median of per-cell NDVI for at least 584 of 729 cells. The map date gives **0.127** from 729 cells.
2. **Radar.** Require both dB channels to be finite, with `n_obs > 0` here. Take the two medians separately over the same mask, accepting at least 65 of 81 cells. December 2025 gives **+0.43 and −8.95 dB** from 81 cells. A monthly label covers a calendar month. It cannot identify a single overpass.
3. **AEF.** Each year covers 1 January through the start of the next year, exclusive. Pair finite, nonzero vectors with their 2017 counterparts at the same coordinates. For each pair divide its dot product by the product of its lengths. Take the median with the same 584-cell minimum. All years have 729 pairs. The median changes from **1.000** in 2017 to **0.624** in 2025.

## Reproduction notes

- Check the CRS, affine transforms and common edges. The odd-sized radar window is centered on row 1201, column 995, using zero-based indices.
- Keep a valid pixel count beside each value. Read observations with their masks and distinguish records missing from the archive from records rejected by screening.
- Use the [README example](../README.md#usage-examples) to check the radar window. Read annual vectors separately with [AEF-GRiTS](https://github.com/ottoKae/AEF-GRiTS), checking the native grid and A00–A63 order. Reproduction requires matching local archives. This repository supplies the figures and methods.

## Credits

Contains modified Copernicus Sentinel data 2017–2025. See the [Copernicus attribution guidance](https://documentation.dataspace.copernicus.eu/FAQ.html), [NASA OPERA RTC product guide](https://hyp3-docs.asf.alaska.edu/guides/opera_rtc_product_guide/) and [Sentinel-2 processing guide](https://sentiwiki.copernicus.eu/web/s2-processing).

The AlphaEarth Foundations Satellite Embedding dataset is produced by Google and Google DeepMind. The [dataset guide](https://developers.google.com/earth-engine/guides/aef_on_gcs_readme) specifies CC BY 4.0. For [Satellite Embedding V1](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_SATELLITE_EMBEDDING_V1_ANNUAL), the sample uses a cropped false-colour rendering and derived cosine statistics. The data providers’ terms apply separately to each input.

Historical images courtesy of the USGS. [Landsat Collection 2](https://www.usgs.gov/landsat-missions/landsat-collection-2-quality-assessment-bands) via Microsoft Planetary Computer. NASA Black Marble [VNP46A2 Collection 2](https://ladsweb.modaps.eosdis.nasa.gov/filespec/VIIRS/2/VNP46A2_v2.0.fs) via [Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/NASA_VIIRS_002_VNP46A2). Surface temperature from [CDSE SLSTR L2](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S3SLSTRL2.html). See the [SLSTR product guide](https://sentiwiki.copernicus.eu/web/slstr-products).

Air temperature from [Copernicus Climate Change Service ERA5 hourly data on single levels](https://doi.org/10.24381/cds.adbb2d47), sampled via [Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_HOURLY), converted and aggregated. Contains modified Copernicus Climate Change Service information 2017–2025. Neither the European Commission nor ECMWF is responsible for any use that may be made of this information.

[GRiTS Noncommercial Software License 1.0](../LICENSE) covers software authored in this repository. Other tools, data and derived imagery retain their applicable terms and attribution requirements.
