"""Look up GRiTS tools and inspect the Shenzhen Bay example without network access."""

import argparse
import sys
from datetime import date, datetime, timedelta, timezone
import json
import math
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[1] / "docs/specification/tools.json"
FILES = {"fine": "fine.json", "landsat": "landsat.json", "context": "context.json"}
SERIES = {
    "landsat": ("scene", "red and NIR coverage", "cells"),
    "s2": ("scene", "NDVI", "1"),
    "s1": ("month", "VV, VH", "dB"),
    "aef": ("year", "cosine vs 2017", "1"),
    "ntl": ("days 1–5 UTC", "direct night radiance", "nW cm-2 sr-1"),
    "s3": ("days 1–5 UTC", "daytime land surface temperature", "degC"),
    "era5": ("days 1–5, 06 UTC", "2 m air temperature", "degC"),
}


SAMPLING = {
    "landsat": "49QHE, 4 x 4 at 60 m (MSS) or 9 x 9 at 30 m (L2)",
    "s2": "49QHE, 27 x 27 at 10 m, SCL at 20 m",
    "s1": "49QHE, ascending TK11, 9 x 9 at 30 m",
    "aef": "49QHE, 27 x 27 at 10 m",
    "ntl": "h29v06, 15 arcseconds, row 1793, column 953",
    "s3": "0.01 degree target cell, [113.97, 22.52, 113.98, 22.53]",
    "era5": "0.25 degree node at 114 E, 22.5 N",
}
MONTHLY = ("s1", "s2", "ntl", "s3", "era5")


def tools(term="", source=None):
    """Return matching profiles. Listing a tool makes no claim about installed data."""
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    return [v for v in catalog if (source is None or v["id"] == source)
            and term.casefold() in json.dumps(v, ensure_ascii=False).casefold()]


def synthetic():
    """Deliberately small, artificial records for November and December."""
    return {
        "fine": {
            "tile": "49QHE", "bounds": [805500, 2494110, 805770, 2494380],
            "track": "49QHE_ASCENDING_TK11",
            "radar": [{"month": "2025-11", "count": 64, "vv": None, "vh": None},
                      {"month": "2025-12", "count": 65, "vv": 0.0, "vh": -12.0}],
            "optical": [{"utc": "2025-12-08T03:15:00Z", "count": 700,
                         "item": "demo-optical", "ndvi": 0.42}],
            "annual": [{"year": 2025, "count": 729, "cosine": 0.8}],
        },
        "landsat": [{"utc": "2025-12-07T02:00:00Z", "count": 81, "total": 81,
                     "step_m": 30, "track": "demo", "scene": "demo-landsat"}],
        "context": {
            "ntl": [{"month": "2025-12", "count": 1, "total": 5, "value": 0.0}],
            "s3": [{"month": "2025-12", "count": 0, "total": 6, "value": None}],
            "era": [{"month": "2025-12", "count": 5, "total": 5, "value": 21.0}],
        },
    }


def local_inputs(folder):
    """Read three named exports directly inside the user's directory."""
    if str(folder).startswith(("//", "\\\\")) or not folder.is_dir():
        raise ValueError("Local input directory missing")
    folder = folder.resolve()
    result = {}
    for key, filename in FILES.items():
        path = folder / filename
        if path.resolve().parent != folder:
            raise ValueError("An input resolves outside the selected folder")
        if path.is_file():
            result[key] = json.loads(path.read_text(encoding="utf-8-sig"))
    return result


def utc_day(stamp):
    dt = datetime.fromisoformat(stamp)
    if dt.tzinfo is None:
        raise ValueError("An acquisition must include its time zone")
    return dt.astimezone(timezone.utc).date().isoformat()


def record(source, label, count, total, value, **metadata):
    """Keep acquisition counts, cell counts and the zero value distinct."""
    if type(count) is not int or type(total) is not int or not 0 <= count <= total or total < 1:
        raise ValueError("Invalid sample counts")
    passed = count > 0 if source in ("era5", "ntl", "s3") else 5 * count >= 4 * total
    values = value if isinstance(value, list) else [value]
    for v in values:
        if passed and (type(v) not in (int, float) or not math.isfinite(v)):
            raise ValueError("Missing or nonfinite value in an accepted record")
        if not passed and v is not None:
            raise ValueError("Rejected records must have null values")
    return dict(label=label, status="pass" if passed else "rejected", valid=count, total=total,
                value=value if passed else None, **metadata)


def observations(inputs):
    """Keep observations at their original support. No cross-sensor averaging."""
    collected = {}
    fine = inputs.get("fine")
    if fine is not None:
        if (fine["tile"] != "49QHE" or fine["bounds"] != [805500, 2494110, 805770, 2494380]
                or fine["track"] != "49QHE_ASCENDING_TK11"):
            raise ValueError("Unexpected 49QHE footprint or radar track")
        collected["s1"] = [
            record("s1", r["month"], r["count"], 81, [r["vv"], r["vh"]], track=fine["track"])
            for r in fine["radar"]
        ]
        collected["s2"] = [
            record("s2", utc_day(r["utc"]), r["count"], 729, r["ndvi"], utc=r["utc"], item=r["item"])
            for r in fine["optical"]
        ]
        if fine.get("annual"):
            collected["aef"] = [
                record("aef", str(r["year"]), r["count"], 729, r["cosine"]) for r in fine["annual"]
            ]
    if "landsat" in inputs:
        collected["landsat"] = []
        for r in inputs["landsat"]:
            n, capacity = r["count"], r["total"]
            if (r["step_m"], capacity) not in ((30, 81), (60, 16)):
                raise ValueError("Unexpected Landsat footprint")
            value = n if 5 * n >= 4 * capacity else None
            collected["landsat"].append(record(
                "landsat", utc_day(r["utc"]), n, capacity, value, utc=r["utc"],
                scene=r["scene"], track=r["track"], step_m=r["step_m"],
            ))
    context = inputs.get("context", {})
    for source, key in (("ntl", "ntl"), ("era5", "era"), ("s3", "s3")):
        if key in context:
            collected[source] = [
                record(source, r["month"], r["count"], r["total"], r["value"])
                for r in context[key]
            ]
    for source, rows in collected.items():
        seen = set()
        for row in rows:
            key = row.get("scene", row.get("item", row["label"]))
            if not key or key in seen:
                raise ValueError(f"Empty or duplicate {source} record identity")
            seen.add(key)
            label = row["label"]
            if SERIES[source][0] != "scene":
                suffix = "-01-01" if source == "aef" else "-01"
                start = date.fromisoformat(label + suffix)
                if start.isoformat() != label + suffix:
                    raise ValueError("Use calendar labels in ISO format")
            if source != "landsat" and not "2017" <= label[:4] <= "2025":
                raise ValueError("Observation outside the case interval")
            if source == "s3" and label < "2018-05":
                raise ValueError("Observation before the first SLSTR query")
        rows.sort(key=lambda r: (r["label"], r.get("utc", "")))
    return collected


def calendar(source, first, stop):
    """Requested slots, without fabricating acquisition days for scene archives."""
    if source == "landsat":
        return []  # Sparse historical selection with no regular sampling design.
    if source == "aef":
        return list(dict.fromkeys(m[:4] for m in calendar("s1", first, stop)))
    return [f"{y}-{m:02d}" for y in range(2017, 2026) for m in range(1, 13)
            if first <= f"{y}-{m:02d}" < stop and (source != "s3" or f"{y}-{m:02d}" >= "2018-05")]


def report(inputs, *, mode, month=None, source=None, details=False):
    """Count returned records, rejected records and empty calendar slots separately."""
    first = "2025-11" if mode == "synthetic" else "2017-01"
    stop = "2026-01"
    if mode not in {"local", "synthetic"}:
        raise ValueError("Expected local or synthetic mode")
    if month:
        begin = date.fromisoformat(month + "-01")
        if month != begin.isoformat()[:7]:
            raise ValueError("Use YYYY-MM")
        first, stop = month, (begin + timedelta(days=32)).isoformat()[:7]
    data = observations(inputs)
    output = {"mode": mode, "month_filter": month, "series": {}}
    for key, (support, variable, unit) in SERIES.items():
        if source and key != source:
            continue
        result = output["series"][key] = dict(spatial=SAMPLING[key], support=support, variable=variable, unit=unit)
        if key not in data:
            result.update(status="missing_input")
            continue
        expected = calendar(key, first, stop)
        outside_demo = mode == "synthetic" and month not in {"2025-11", "2025-12"}
        if month and ((key != "landsat" and not expected) or outside_demo):
            result.update(status="outside_sample")
            continue
        rows = data[key]
        if month:
            rows = [r for r in rows if r["label"] == month[:4]] if key == "aef" else [
                r for r in rows if r["label"][:7] == month
            ]
        present = {r["label"][:7] for r in rows}
        empty = [m for m in expected if m not in present]
        n = sum(r["status"] == "pass" for r in rows)
        if n:
            state = "pass" if n == len(rows) and not empty else "partial"
        else:
            state = "rejected" if rows else "no_record"
        result.update(status=state, accepted=n, rejected=len(rows) - n, returned=len(rows))
        if key != "landsat":
            result.update(empty_slots=empty, expected_slots=len(expected))
        if month or details:
            result.update(records=rows)
    return output


def overlap(inputs, sources, *, mode):
    """Compare calendar availability only. Never substitute one sensor's values for another."""
    unique = set(sources)
    if len(unique) < 2 or len(unique) != len(sources) or not unique.issubset(MONTHLY):
        raise ValueError("Select two or more distinct monthly calendars")
    data = report(inputs, mode=mode, details=True)["series"]
    missing = [s for s in sources if data[s]["status"] == "missing_input"]
    result = {"mode": mode, "rule": "same UTC month, at least one pass per source", "sources": list(sources)}
    if missing:
        return dict(result, status="missing_input", missing=missing)
    first = "2025-11" if mode == "synthetic" else "2017-01"
    common = set.intersection(*(set(calendar(s, first, "2026-01")) for s in sources))
    passes = [{r["label"][:7] for r in data[s]["records"] if r["status"] == "pass"} for s in sources]
    shared = sorted(common.intersection(*passes))
    return dict(result, expected=len(common), any_pass=len(common & set.union(*passes)),
                all_pass=len(shared), months=shared)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--demo", action="store_true", help="Run the synthetic two-month example")
    modes.add_argument("--input", type=Path, help="Local folder of normalized Shenzhen Bay exports")
    modes.add_argument("--find", help="Find tools by product, unit, grid or variable")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--source", choices=[t["id"] for t in tools()])
    scope.add_argument("--overlap", nargs="+", choices=MONTHLY,
                       help="Compare two or more distinct calendars by UTC month")
    parser.add_argument("--month", help="Inspect one YYYY-MM slot and its separate annual context")
    parser.add_argument("--records", action="store_true", help="Include the individual records")
    args = parser.parse_args(argv)
    try:
        if args.demo or args.input:
            if args.source and args.source not in SERIES:
                parser.error("This tool is in the directory but outside the seven-source example")
            data = synthetic() if args.demo else local_inputs(args.input)
            mode = "synthetic" if args.demo else "local"
            if args.overlap:
                if args.month or args.records:
                    parser.error("Use --overlap without --month or --records")
                result = overlap(data, args.overlap, mode=mode)
            else:
                result = report(data, mode=mode, month=args.month, source=args.source, details=args.records)
        else:
            if args.month or args.records or args.overlap:
                parser.error("Select --demo or --input to inspect observations")
            result = tools(args.find or "", args.source)
        print(json.dumps(result, indent=2, allow_nan=False, ensure_ascii=False))
    except (KeyError, TypeError, ValueError, OSError) as exc:
        parser.error(f"Invalid or unavailable input ({type(exc).__name__}). Check the example guide.")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
