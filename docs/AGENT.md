# Read a series with an AI agent

[Series guide](../README.md) · [简体中文](AGENT.zh-CN.md) · [Product directory](specification/tools.json)

Use the same commands with a person, a script or an agent. The offline guide has no model dependency and sends no requests. Run it from a repository checkout using Python 3.12.

> Compare surface temperature and air temperature for Shenzhen Bay in December 2025. Inspect only the local exports I specify. Report the product, grid, sampling window, units, number of usable samples and any gap. Keep the two measurements separate. Stay offline and leave input files unchanged.

## From a request to a check

1. **Select a measurement.** Search product profiles, then confirm the variable and spatial support. The sample uses S3 for daytime land surface temperature and ERA5 for 2 m air temperature. A directory match cannot establish local availability.
2. **Choose inputs.** Use the demo to learn the format. For observations, replace `local-exports` with the approved folder of [prepared summaries](SHENZHEN.md#run-the-example). The last two commands need that folder. They read only `fine.json`, `landsat.json` and `context.json`.
3. **Return evidence.** Include the `mode`, `spatial`, temporal `support`, `unit` and all counts. Keep the original date, track or item when available. The output contains local scene IDs, so review it before sharing. A missing file is a reason to request an input, never permission to order or download imagery.

```sh
python examples/series.py --find temperature
python examples/series.py --source s3
python examples/series.py --demo --month 2025-12
python examples/series.py --demo --overlap s1 s2
python examples/series.py --input local-exports --month 2025-12
python examples/series.py --input local-exports --source s1 --records
```

## Interpret the JSON

| Status | Meaning |
| --- | --- |
| `missing_input` | No export was supplied for this source. |
| `outside_sample` | The requested month is outside the defined demonstration period. |
| `no_record` | The input contains no record in the selected period. Check the sampling design and export. |
| `rejected` | Records exist, but no value passed the display rule. Values remain `null`. |
| `partial` | At least one record passed, with other records rejected or expected slots empty. |
| `pass` | Every returned record passed and no expected slot is empty. Sparse Landsat coverage has no expected calendar. |

`accepted` and `rejected` count records. `empty_slots` lists absent labels on the requested calendar. Each record's `valid` and `total` count cells for the fine grids and candidate observations for the five-day windows. A zero value can be valid. A year selected alongside a month retains annual support.

**Example answer from the historical run.** The December 1–5 window returned 11 candidate Sentinel-3 passes. No daytime value passed. ERA5 had five of five valid 06 UTC samples at the 0.25° node, with a median of **23.18 °C**. A surface–air difference cannot be computed for that window. The synthetic demo uses different values.

Use the [reader guide](READING.md) for raw S1 and S2 cubes. The other projects own their authentication, access costs and processing. Keep credentials and absolute paths out of prompts, reports and commits.
