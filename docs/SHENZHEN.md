# Nine years in Shenzhen Bay

[Series home](../README.md) · [Reading guide](READING.md) · [简体中文](SHENZHEN.zh-CN.md)

The three columns use Sentinel-2 scenes and classification layers from S2-GRiTS, monthly radar backscatter from S1-GRiTS and annual vectors from AEF-GRiTS. Each project builds its own archive. The comparison holds a 270 m square fixed across all three time scales.

<p align="center">
  <a href="../README.md#shenzhen-bay-time-series">
    <picture>
      <source media="(max-width: 600px)" srcset="../assets/shenzhen-calendar-mobile.png">
      <img src="../assets/shenzhen-calendar.png" width="100%" alt="Shenzhen Bay, 2017–2025. The marked window has 58 optical dates, 105 radar months and 9 years of embeddings after quality checks. Open the three time series.">
    </picture>
  </a>
</p>

**Legend**　The white square marks the window. Bright cells pass screening, orange crosses mark rejected records and dark cells have no local record. Each month holds at most one selected optical scene and one radar composite. Embeddings are annual. The colors in the calendar show availability.

[Open the series](../README.md#shenzhen-bay-time-series) · [Full calendar](../assets/shenzhen-calendar.png) · [Mobile calendar](../assets/shenzhen-calendar-mobile.png)

**Why distinguish two kinds of gap?** June 2025 has no local radar record. February 2025 has a record but no qualifying pixel. Check the catalog and archive coverage in the first case. Check masks, observation counts and quality rules in the second. Leave both values missing. A zero in dB is a measurement.

## Reproduce the figure

The [three time series](../README.md#shenzhen-bay-time-series) use a **local selection**. The results do not establish how often a satellite revisits the site or whether other imagery is available.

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

The AlphaEarth Foundations Satellite Embedding dataset is produced by Google and Google DeepMind. The [dataset guide](https://developers.google.com/earth-engine/guides/aef_on_gcs_readme) specifies CC BY 4.0. For [Satellite Embedding V1](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_SATELLITE_EMBEDDING_V1_ANNUAL), the sample uses a cropped false-colour rendering and derived cosine statistics. The data providers’ terms apply separately to each input. The [package metadata](../pyproject.toml) does not declare a software licence.
