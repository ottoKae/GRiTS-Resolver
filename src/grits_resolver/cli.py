from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from .resolver import MultiSensorResolver


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--s1-root", required=True)
    parser.add_argument("--s2-root", required=True)
    parser.add_argument("--tile", default="17MPU")
    parser.add_argument("--s1-track", help="Explicit S1 track for multitrack tiles")
    parser.add_argument("--s1-store", help="Explicit S1 store")
    parser.add_argument("--s1-product-type", choices=["scenes", "smonthly"], default="smonthly")
    parser.add_argument("--s2-store", help="Explicit S2 store when several match")
    parser.add_argument("--s2-track", help="Select an S2 relative orbit")
    parser.add_argument("--s2-item-id", help="Select one S2 scene")
    parser.add_argument("--method", choices=["exact", "nearest", "backward", "forward", "same_month"], default="nearest")
    parser.add_argument("--tolerance-days", type=float, default=None)
    args = parser.parse_args(argv)
    resolver = MultiSensorResolver(Path(args.s1_root), Path(args.s2_root))
    days = args.tolerance_days if args.tolerance_days is not None else (None if args.method == "same_month" else 20)
    tolerance = None if days is None else np.timedelta64(round(days * 86400), "s")
    matches = resolver.time_join(args.tile, method=args.method, tolerance=tolerance,
                                 s1_track=args.s1_track, s1_store=args.s1_store,
                                 s1_product_type=args.s1_product_type, s2_store=args.s2_store,
                                 s2_track=args.s2_track, s2_item_id=args.s2_item_id)
    print(f"S1 entries: {len(resolver.entries('sentinel-1', args.tile))}")
    print(f"S2 entries: {len(resolver.entries('sentinel-2', args.tile))}")
    print(f"Temporal matches: {sum(match.right_index is not None for match in matches)}/{len(matches)}")
