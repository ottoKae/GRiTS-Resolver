# Changelog

## Unreleased

- Apply the [GRiTS Noncommercial Software License 1.0](LICENSE) to project-owned
  code starting with `0.4.0rc2`. Commercial use and paid delivery are
  prohibited. Prior grants and third-party terms remain in force.

- Link the twelve GRiTS data tools through machine-readable product profiles and
  a draft v0.1 specification. The Python package still resolves S1 and S2.
- Add an offline directory search, a synthetic notebook and a seven-source
  example for comparing calendar coverage at Shenzhen Bay.
- Extend both overview figures to all 12 tools with HLS, Sentinel-5P,
  PlanetScope, laser observations and a camera inventory check.
- Record the previous MIT terms at commit `cdced77121`. Previous copies keep
  their grants. Data providers and separately licensed components retain their terms.

## 0.4.0rc1 — 2026-12-03 (candidate)

- Validate S1 acquisition/month rows against their Zarr time axis while retaining
  whole-store catalog summaries; enumerate each track product once.
- Resolve Static references with the same tile/global/root-map rules as data paths.
- Select S1 scenes or monthly products by track, store, item, direction, grid and
  processing signature; accept an explicit S1 target entry for optical reads.
- Read the same S2 item across native resolution groups using independent indices.
- Apply S2 track/item/collection selection to time joins, retain source entries and
  original indices, and reject ambiguous equal-time reverse matches.
- Add explicit same-calendar-month matching without changing UTC join semantics.
- Run producer-contract regressions against pinned public S1/S2 source versions.

## 0.3.1rc1 — 2026-10-28 (candidate)

- Read provenance release v1/v2 and explain exact output/generation evidence.
- Guard S1/S2 reads against pending writes, changed releases and stale Catalogs;
  validate independent SCL pairing and explicit root mappings after relocation.
- Preserve scene identity and raw optical DN; retain valid zero cloud probability
  inside SCL coverage and consistent point/window reprojection.
- Historical evidence stays historical. Readers never infer missing production
  steps or apply numeric corrections merely because metadata describes them.
- Candidate delivery only; concurrent production/reading and full-year
  incremental producer performance are not accepted workloads.

## 0.1.0 — 2026-08-11

- Added strict S1-GRiTS and S2-GRiTS canonical catalog adapters.
- Added legacy S1 tile-relative path normalization.
- Added explicit exact/nearest/backward/forward temporal joins.
- Added lazy S2-to-S1 window reprojection.
- Added single-open batch variable reads.
- Added bilinear reflectance and nearest categorical/mask policies.
- Added catalog atomic-generation checks and catalog/Zarr time validation.
- Added automatic GDAL_DATA discovery for Python 3.12 conda environments.
# 0.2.0 - 2026-08-12

- Preserve all Sentinel-1 track stores for `scenes`, `smonthly`, and `static`.
- Pair dynamic tracks with RTC-STATIC by exact reference or shared track-level
  geometry identity without best-track arbitration.
- Add same-coordinate, common-calendar paired-track reads for causal sensor
  diagnostics.
- Document the S1-GRiTS/S2-GRiTS producer and GRiTS-Resolver consumer boundary.
