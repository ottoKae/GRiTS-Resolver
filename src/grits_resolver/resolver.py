from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Literal

import numpy as np
from affine import Affine
from rasterio.enums import Resampling
from rasterio.transform import array_bounds
from rasterio.warp import transform_bounds
from rasterio.windows import transform as window_transform

from .catalog import CatalogConsistencyError, CatalogEntry, load_catalog
from .provenance import ProvenanceView
from .s2_quality import group_scene_indices
from .s1 import unique_products
from .spatial import (
    TargetWindow,
    open_dataset,
    read_aligned_variables,
    read_aligned_window,
)
from .temporal import JoinMethod, TemporalMatch, join_times


class MultiSensorResolver:
    def __init__(self, s1_root: str | Path, s2_root: str | Path, *, validate: bool = True,
                 s2_quality_root: str | Path | None = None,
                 s1_metadata_root: str | Path | None = None,
                 s2_metadata_root: str | Path | None = None,
                 require_provenance: bool = False, root_map=None,
                 s2_quality_pairing: str = "legacy"):
        self.s1_root = Path(s1_root).resolve()
        self.s2_root = Path(s2_root).resolve()
        self.provenance = {
            "sentinel-1": ProvenanceView(self.s1_root, metadata_root=s1_metadata_root, required=require_provenance),
            "sentinel-2": ProvenanceView(self.s2_root, metadata_root=s2_metadata_root, required=require_provenance),
        }
        self.quality_companion = None
        self._scene_cache = {}
        self._versioned_s2_stores = {
            (self.s2_root / row["store_path"]).resolve()
            for row in self.provenance["sentinel-2"].snapshot["outputs"]
        }
        self.s1_entries = load_catalog(self.s1_root, "sentinel-1", root_map=root_map)
        self.s2_entries = load_catalog(self.s2_root, "sentinel-2", root_map=root_map)
        if validate:
            self.validate_catalogs()
        if s2_quality_root is not None:
            from .s2_quality import QualityCompanion
            self.quality_companion = QualityCompanion(self.s2_root, s2_quality_root, self.s2_entries,
                                                     pairing=s2_quality_pairing, root_map=root_map)
        elif s2_quality_pairing != "legacy":
            raise ValueError("s2_quality_pairing requires s2_quality_root")
        self._assert_current()

    def _assert_current(self, entries=(), pair=None):
        for sensor, view in getattr(self, "provenance", {}).items():
            view.assert_current(stores=[entry.zarr_path for entry in entries if entry.sensor == sensor])
        companion = getattr(self, "quality_companion", None)
        if companion is not None:
            if pair is None:
                companion.ensure_current()
            else:
                companion.ensure_current(pair)

    @contextmanager
    def _reading(self, *entries, pair=None):
        self._assert_current(entries, pair)
        try:
            yield
        finally:
            self._assert_current(entries, pair)

    def _group_scene_indices(self, entry):
        if entry.zarr_path.resolve() not in getattr(self, "_versioned_s2_stores", set()):
            return group_scene_indices(entry)
        self.provenance["sentinel-2"].assert_current(stores=[entry.zarr_path])
        key = (entry.zarr_path, entry.zarr_group)
        if key not in self._scene_cache:
            self._scene_cache[key] = group_scene_indices(entry)
        return self._scene_cache[key]

    def explain_output(self, sensor: str, **selection):
        """Explain recorded sources and processing without changing stored values."""
        if sensor not in self.provenance:
            raise ValueError("sensor must be sentinel-1 or sentinel-2")
        return self.provenance[sensor].explain(**selection)

    def s2_scene_quality(self, tile_id, item_id, *, collection=None, allow_missing=False):
        self._assert_current()
        if self.quality_companion is None:
            raise CatalogConsistencyError("No S2 quality companion configured")
        return self.quality_companion.scene(tile_id, item_id, collection=collection, allow_missing=allow_missing)

    def s2_quality_candidates_on_target(self, target_entry, *, window, start, end,
                                        allow_missing=True):
        """Return stable scene pairs intersecting a target window, across tiles.

        Dates use [start, end). Raster bounds deliberately give a conservative
        candidate set, not a guarantee of scene footprint, clear or valid data.
        This does not mosaic, deduplicate acquisitions or change source weights.
        """
        if self.quality_companion is None:
            raise CatalogConsistencyError("No S2 quality companion configured")
        if target_entry.sensor != "sentinel-1":
            raise ValueError("Explicit target must be a Sentinel-1 grid entry")
        begin, stop = self._datetime64(start), self._datetime64(end)
        if np.isnat(begin) or np.isnat(stop) or begin >= stop:
            raise ValueError("Expected finite start < end (exclusive)")
        self.quality_companion.ensure_current()
        tf = window_transform(window.rasterio_window(), Affine(*target_entry.transform))
        bounds = array_bounds(window.height, window.width, tf)
        projected = {}
        selected = {}
        for source in self.s2_entries:
            if source.zarr_group != "10m":
                continue
            when = self._datetime64(source.row["datetime"])
            if not begin <= when < stop:
                continue
            if source.crs not in projected:
                projected[source.crs] = transform_bounds(target_entry.crs, source.crs, *bounds)
            left, bottom, right, top = projected[source.crs]
            sl, sb, sr, st = array_bounds(source.height, source.width, Affine(*source.transform))
            if min(right, sr) <= max(left, sl) or min(top, st) <= max(bottom, sb):
                continue
            identity = (str(source.row["source_collection"]), source.tile_id, str(source.row["item_id"]))
            selected[identity] = when
        return [self.quality_companion.scene(tile, item, collection=collection,
                    allow_missing=allow_missing)
                for (collection, tile, item), _ in sorted(selected.items(), key=lambda v: (v[1], v[0]))]

    def read_s2_quality_on_s1(self, pair, *, variable="scl", window,
                             target_entry: CatalogEntry | None = None):
        """Read categorical SCL onto an explicit target, or legacy same-tile grid.

        Nonzero quality_valid means source coverage, not clear-sky acceptance.
        Nearest output does not implement full-footprint cloud screening.
        """
        self._assert_current()
        if self.quality_companion is None:
            raise CatalogConsistencyError("No S2 quality companion configured")
        canonical = self.quality_companion.scene(pair.tile_id, pair.item_id,
                    collection=pair.source_collection, allow_missing=True)
        if pair != canonical:
            raise CatalogConsistencyError("Quality pair differs from this published generation")
        if variable != "scl":
            raise KeyError(variable)
        if target_entry is not None and target_entry.sensor != "sentinel-1":
            raise ValueError("Explicit target must be a Sentinel-1 grid entry")
        if not pair.quality_available:
            with self._reading(pair=pair):
                return {"scl": np.zeros((window.height, window.width), dtype="uint8"),
                        "quality_valid": np.zeros((window.height, window.width), dtype=bool),
                        "quality_available": False, "reason": "QUALITY_MISSING"}
        target = target_entry if target_entry is not None else self.s1_entry(pair.tile_id)
        guarded_targets = (target,) if target_entry is None or target in getattr(self, "s1_entries", ()) else ()
        with self._reading(*guarded_targets, pair=pair):
            result = read_aligned_window(pair.quality_20m, target, "scl",
                time_index=pair.quality_20m_index, window=window, resampling=Resampling.nearest)
            if result.dtype != np.dtype("uint8"):
                raise CatalogConsistencyError("SCL raw dtype is not uint8")
            return {"scl": result, "quality_valid": result != 0,
                    "quality_available": True, "reason": "AVAILABLE"}

    @staticmethod
    def _datetime64(value) -> np.datetime64:
        return np.datetime64(str(value).replace("+00:00", "").replace("Z", ""), "ns")

    @classmethod
    def _store_summary(cls, entries, times):
        # S1 catalog resync also writes datetime on a single whole-store row.
        if len(entries) != 1 or times.size <= 1:
            return False
        start, end = (entries[0].row.get(name) for name in ("start_datetime", "end_datetime"))
        return (start is not None and end is not None
                and cls._datetime64(start) == times.min()
                and cls._datetime64(end) == times.max())

    def validate_catalogs(self) -> None:
        """Require catalog rows and Zarr time axes to describe the same commits."""
        s1_groups = {}
        for entry in self.s1_entries:
            if not entry.zarr_path.exists():
                raise CatalogConsistencyError(f"Missing S1 Zarr: {entry.zarr_path}")
            if entry.product_type not in {"smonthly", "scenes"}:
                continue
            s1_groups.setdefault((entry.zarr_path, entry.zarr_group), []).append(entry)
        for entries in s1_groups.values():
            entry, = unique_products(entries)
            dataset = open_dataset(entry)
            try:
                times = np.asarray(dataset.time.values).astype("datetime64[ns]")
            finally:
                dataset.close()
            if times.size == 0:
                raise CatalogConsistencyError(f"Empty S1 time axis: {entry.zarr_path}")
            dated = [e for e in entries if e.row.get("datetime") is not None]
            if dated and not self._store_summary(entries, times):
                catalog_times = np.asarray([self._datetime64(e.row["datetime"]) for e in dated])
                if len(dated) != len(entries) or not np.array_equal(np.sort(times), np.sort(catalog_times)):
                    raise CatalogConsistencyError(f"S1 catalog/Zarr time mismatch: {entry.zarr_path}")
                if entry.product_type == "smonthly":
                    months = times.astype("datetime64[M]")
                    if len(np.unique(months)) != len(months):
                        raise CatalogConsistencyError(f"Duplicate S1 monthly period: {entry.zarr_path}")
                    for row, timestamp in zip(dated, catalog_times):
                        for name in ("start_datetime", "end_datetime"):
                            bound = row.row.get(name)
                            if bound is not None and self._datetime64(bound).astype("datetime64[M]") != timestamp.astype("datetime64[M]"):
                                raise CatalogConsistencyError(f"S1 monthly interval differs from representative month: {entry.zarr_path}")
            else:
                # Historical catalogs may describe a whole store instead of each acquisition.
                for row in entries:
                    start, end = row.row.get("start_datetime"), row.row.get("end_datetime")
                    if start is not None and times.min() != self._datetime64(start):
                        raise CatalogConsistencyError(f"S1 catalog/Zarr start time mismatch: {entry.zarr_path}")
                    if end is not None and times.max() != self._datetime64(end):
                        raise CatalogConsistencyError(f"S1 catalog/Zarr end time mismatch: {entry.zarr_path}")

        groups: dict[tuple[Path, str | None], list[CatalogEntry]] = {}
        for entry in self.s2_entries:
            groups.setdefault((entry.zarr_path, entry.zarr_group), []).append(entry)
        for (path, group), entries in groups.items():
            if not path.exists():
                raise CatalogConsistencyError(f"Missing S2 Zarr: {path}")
            times, identities = self._group_scene_indices(entries[0])
            zarr_times = np.sort(times)
            keys = [(entry.row.get("source_collection"), entry.row.get("item_id")) for entry in entries]
            if len(set(keys)) != len(keys):
                raise CatalogConsistencyError(f"Duplicate S2 catalog scene identity: {path} group={group}")
            catalog_times = np.sort([
                self._datetime64(entry.row["datetime"]) for entry in entries
            ])
            if not np.array_equal(zarr_times, catalog_times):
                raise CatalogConsistencyError(
                    f"S2 catalog/Zarr time mismatch: {path} group={group}; "
                    f"catalog={len(catalog_times)} zarr={len(zarr_times)}"
                )
            if identities is not None:
                if {entry.row["item_id"] for entry in entries} != set(identities):
                    raise CatalogConsistencyError(f"S2 catalog/commit identities differ: {path} group={group}")
                for entry in entries:
                    index, witness = identities[entry.row["item_id"]]
                    if (times[index] != self._datetime64(entry.row["datetime"]) or
                            witness.get("collection", entry.row.get("source_collection")) != entry.row.get("source_collection") or
                            (witness.get("relative_orbit") is not None and witness["relative_orbit"] != entry.row.get("track"))):
                        raise CatalogConsistencyError(f"S2 catalog/commit identity/UTC differs: {entry.row['item_id']}")

    def entries(self, sensor: str, tile_id: str) -> list[CatalogEntry]:
        self._assert_current()
        source = self.s1_entries if sensor == "sentinel-1" else self.s2_entries
        return [entry for entry in source if entry.tile_id == tile_id]

    @staticmethod
    def _select(entries, *, track=None, store=None, item_id=None, collection=None):
        def track_matches(entry):
            values = (entry.row.get("track"), entry.row.get("relative_orbit"), entry.track_key)
            return any(str(value) == str(track) or
                       (str(value).lstrip("R0") == str(track).lstrip("R0")) for value in values if value is not None)
        return [entry for entry in entries
                if (track is None or track_matches(entry))
                and (store is None or entry.zarr_path.resolve() == Path(store).resolve()
                     or entry.zarr_path.name == str(store))
                and (item_id is None or entry.row.get("item_id") == item_id)
                and (collection is None or entry.row.get("source_collection") == collection)]

    @staticmethod
    def _one_store(matches, label):
        if not matches:
            raise KeyError(f"No {label} entry matches the selection")
        stores = {(entry.zarr_path, entry.zarr_group) for entry in matches}
        if len(stores) != 1:
            raise CatalogConsistencyError(f"Ambiguous {label} stores; select track, item_id or store explicitly")

    def s1_entry(self, tile_id: str, *, product_type="smonthly", track=None, store=None,
                 item_id=None, direction=None, grid_id=None, processing_signature=None) -> CatalogEntry:
        if product_type not in {"scenes", "smonthly"}:
            raise ValueError("S1 product_type must be scenes or smonthly")
        matches = [
            entry for entry in self.entries("sentinel-1", tile_id)
            if entry.product_type == product_type
            and (direction is None or entry.row.get("flight_direction") == direction)
            and (grid_id is None or entry.grid_id == grid_id)
            and (processing_signature is None or entry.row.get("processing_signature") == processing_signature)
        ]
        matches = self._select(matches, track=track, store=store, item_id=item_id)
        self._one_store(matches, f"S1 {tile_id}")
        return matches[0]

    def s1_tracks(self, tile_id: str, *, product_type="smonthly") -> list[CatalogEntry]:
        """Return unique S1 products, preserving tracks and processing variants."""
        if product_type not in {"scenes", "smonthly"}:
            raise ValueError("S1 product_type must be scenes or smonthly")
        return unique_products([entry for entry in self.entries("sentinel-1", tile_id)
                                if entry.product_type == product_type])

    def _s2_scenes(self, tile_id, resolution_group="20m", *, item_id=None, track=None,
                  store=None, collection=None, time_index=None):
        matches = [
            entry for entry in self.entries("sentinel-2", tile_id)
            if entry.zarr_group == resolution_group
        ]
        matches = self._select(matches, track=track, store=store, item_id=item_id, collection=collection)
        self._one_store(matches, f"S2 {tile_id}/{resolution_group}")
        times, identities = self._group_scene_indices(matches[0])
        if time_index is not None and not 0 <= time_index < len(times):
            raise IndexError(f"S2 time_index {time_index} outside committed time axis")
        located = []
        for entry in matches:
            if identities is not None:
                found = identities.get(entry.row.get("item_id"))
                if found is None:
                    raise CatalogConsistencyError("S2 catalog item absent from commit identities")
                index, witness = found
                if (times[index] != self._datetime64(entry.row["datetime"]) or
                        witness.get("collection", entry.row.get("source_collection")) != entry.row.get("source_collection") or
                        (witness.get("relative_orbit") is not None and witness["relative_orbit"] != entry.row.get("track"))):
                    raise CatalogConsistencyError("S2 selected catalog identity/UTC differs from commit")
            elif "datetime" in entry.row:
                indices = np.flatnonzero(times == self._datetime64(entry.row["datetime"]))
                if len(indices) != 1:
                    raise CatalogConsistencyError("S2 UTC is absent or ambiguous; scene commit identities required")
                index = int(indices[0])
            elif len(matches) == 1:
                index = 0 if time_index is None else time_index
            else:
                raise CatalogConsistencyError("S2 scene metadata lacks identity/UTC")
            if time_index is None or index == time_index:
                located.append((index, entry))
        if not located:
            raise CatalogConsistencyError("Selected S2 item/track does not match time_index")
        if len({index for index, _ in located}) != len(located):
            raise CatalogConsistencyError("Ambiguous S2 scene identity at time_index")
        return sorted(located, key=lambda value: value[0])

    def _s2_scene(self, tile_id, resolution_group="20m", **selection):
        located = self._s2_scenes(tile_id, resolution_group, **selection)
        if all(selection.get(name) is None for name in ("time_index", "item_id", "track")):
            tracks = {entry.row.get("track", entry.row.get("relative_orbit")) for _, entry in located}
            if len(tracks) > 1:
                raise CatalogConsistencyError("Ambiguous S2 tracks; select time_index, item_id or track explicitly")
        index, entry = located[0]
        return entry, index

    def s2_entry(self, tile_id: str, resolution_group: str = "20m", *, item_id=None,
                 track=None, store=None, collection=None, time_index=None) -> CatalogEntry:
        """Return metadata for the selected committed scene, never another row."""
        return self._s2_scene(tile_id, resolution_group, item_id=item_id, track=track,
                              store=store, collection=collection, time_index=time_index)[0]

    @staticmethod
    def spatial_alignment_mode(source: CatalogEntry, target: CatalogEntry) -> str:
        return "exact" if source.grid_id == target.grid_id else "virtual_reprojection"

    def time_join(
        self,
        tile_id: str,
        *,
        resolution_group: str = "20m",
        method: JoinMethod | Literal["same_month"] = "nearest",
        tolerance: np.timedelta64 | None = None,
        left: str = "s2",
        s1_track=None,
        s1_store=None,
        s2_store=None,
        s1_product_type="smonthly", s1_item_id=None,
        s1_direction=None, s1_grid_id=None, s1_processing_signature=None,
        s2_track=None, s2_item_id=None, s2_collection=None,
    ) -> list[TemporalMatch]:
        """Match selected observations, retaining original group indices and identities.

        same_month maps each selected S2 scene to its S1 calendar-month product;
        it does not aggregate optical scenes. Other methods compare UTC labels.
        """
        if left not in {"s1", "s2"}:
            raise ValueError("left must be s1 or s2")
        if method == "same_month" and (left != "s2" or s1_product_type != "smonthly" or tolerance is not None):
            raise ValueError("same_month requires left='s2', S1 smonthly, and no tolerance")
        s1 = self.s1_entry(tile_id, product_type=s1_product_type, track=s1_track, store=s1_store,
                           item_id=s1_item_id, direction=s1_direction, grid_id=s1_grid_id,
                           processing_signature=s1_processing_signature)
        selected = self._s2_scenes(tile_id, resolution_group, store=s2_store, track=s2_track,
                                    item_id=s2_item_id, collection=s2_collection)
        s2 = selected[0][1]
        with self._reading(s1, s2):
            ds1 = open_dataset(s1)
            try:
                t1 = np.asarray(ds1.time.values).astype("datetime64[ns]")
            finally:
                ds1.close()
            store_rows = [e for e in self.s1_entries
                          if e.zarr_path == s1.zarr_path and e.zarr_group == s1.zarr_group]
            summary = self._store_summary(store_rows, t1)
            s1_rows = {} if summary else {self._datetime64(e.row["datetime"]): e for e in store_rows
                                         if e.row.get("datetime") is not None}
            indices1 = np.arange(len(t1))
            if s1_item_id is not None and not summary:
                if s1.row.get("datetime") is None:
                    raise CatalogConsistencyError("S1 item selection requires a catalog datetime")
                indices1 = np.flatnonzero(t1 == self._datetime64(s1.row["datetime"]))
            entries1 = [s1_rows.get(t1[i], s1) for i in indices1]
            indices2 = np.asarray([index for index, _ in selected])
            entries2 = [entry for _, entry in selected]
            times2, _ = self._group_scene_indices(s2)
            t1, t2 = t1[indices1], times2[indices2]
            lt, rt = (t2, t1) if left == "s2" else (t1, t2)
            li, ri = (indices2, indices1) if left == "s2" else (indices1, indices2)
            if method == "same_month":
                if len(np.unique(t1.astype("datetime64[M]"))) != len(t1):
                    raise CatalogConsistencyError("Ambiguous S1 monthly periods")
                matches = join_times(lt.astype("datetime64[M]"), rt.astype("datetime64[M]"), method="exact")
            else:
                if len(np.unique(rt)) != len(rt):
                    raise CatalogConsistencyError("Ambiguous equal-time candidates; select a track or item explicitly")
                matches = join_times(lt, rt, method=method, tolerance=tolerance)
            result = []
            for match in matches:
                a, b = match.left_index, match.right_index
                first = entries2[a] if left == "s2" else entries1[a]
                second = None if b is None else (entries1[b] if left == "s2" else entries2[b])
                result.append(TemporalMatch(int(li[a]), None if b is None else int(ri[b]),
                    lt[a], None if b is None else rt[b], None if b is None else rt[b] - lt[a],
                    second if left == "s2" else first, first if left == "s2" else second))
            return result

    def read_s2_on_s1(
        self,
        tile_id: str,
        variable: str,
        *,
        s2_time_index: int | None = None,
        window: TargetWindow,
        resolution_group: str | None = None,
        resampling: Resampling | None = None,
        s1_track=None, s1_store=None,
        s2_item_id=None, s2_track=None, s2_store=None, s2_collection=None,
        target_entry: CatalogEntry | None = None,
        s1_product_type="smonthly",
    ) -> np.ndarray:
        return self.read_s2_variables_on_s1(tile_id, [variable], s2_time_index=s2_time_index,
            window=window, resolution_group=resolution_group,
            resampling={variable: resampling} if resampling is not None else None,
            s1_track=s1_track, s1_store=s1_store, s2_item_id=s2_item_id, s2_track=s2_track,
            s2_store=s2_store, s2_collection=s2_collection,
            target_entry=target_entry, s1_product_type=s1_product_type)[variable]

    def read_s2_variables_on_s1(
        self,
        tile_id: str,
        variables: list[str],
        *,
        s2_time_index: int | None = None,
        window: TargetWindow,
        resolution_group: str | None = None,
        resampling: dict[str, Resampling] | None = None,
        s1_track=None, s1_store=None,
        s2_item_id=None, s2_track=None, s2_store=None, s2_collection=None,
        target_entry: CatalogEntry | None = None,
        s1_product_type="smonthly",
    ) -> dict[str, np.ndarray]:
        """Read one scene's native groups on a selected S1 grid, preserving raw DN.

        With automatic groups, an index selects a scene on the legacy 20m axis;
        all other group indices are resolved by item and collection, never reused.
        Prefer s2_item_id when reading across native groups or separate stores.
        """
        if s2_time_index is None and s2_item_id is None:
            raise ValueError("Select s2_item_id or s2_time_index explicitly")
        if target_entry is not None:
            if target_entry.sensor != "sentinel-1":
                raise ValueError("Explicit target must be a Sentinel-1 grid entry")
            if s1_track is not None or s1_store is not None or s1_product_type != "smonthly":
                raise ValueError("Use target_entry or S1 selection arguments, not both")
        target = target_entry if target_entry is not None else self.s1_entry(
            tile_id, product_type=s1_product_type, track=s1_track, store=s1_store)
        candidates = self._select(self.entries("sentinel-2", tile_id), item_id=s2_item_id,
                                  track=s2_track, store=s2_store, collection=s2_collection)
        if resolution_group is not None or s2_time_index is not None:
            anchor_group = resolution_group or "20m"
        else:
            groups = {entry.zarr_group for entry in candidates}
            if not groups:
                raise KeyError("No S2 entry matches the selection")
            anchor_group = "20m" if "20m" in groups else sorted(groups)[0]
        source, index = self._s2_scene(tile_id, anchor_group, item_id=s2_item_id,
            track=s2_track, store=s2_store, collection=s2_collection, time_index=s2_time_index)
        with self._reading(source, target):
            pair, coverage = None, None
            if {"scl", "cloud_probability"}.intersection(variables) and self.quality_companion is not None:
                pair = self.quality_companion.scene(tile_id, source.row["item_id"],
                                                   collection=source.row["source_collection"])
                coverage = (pair.quality_20m, pair.quality_20m_index)
            ordinary = [name for name in variables if name != "scl" or pair is None]
            routed = {}
            for name in ordinary:
                groups = {entry.zarr_group for entry in candidates if name in entry.bands
                          and entry.row.get("item_id") == source.row.get("item_id")
                          and entry.row.get("source_collection") == source.row.get("source_collection")}
                if resolution_group is not None:
                    group = resolution_group
                elif len(groups) == 1:
                    group = groups.pop()
                elif not groups:
                    raise KeyError(f"Variable {name!r} missing for selected S2 scene")
                else:
                    raise CatalogConsistencyError(f"Variable {name!r} has multiple native groups; select resolution_group")
                routed.setdefault(group, []).append(name)
            result = {}
            for group, names in routed.items():
                entry, group_index = (source, index) if group == anchor_group else self._s2_scene(
                    tile_id, group, item_id=source.row["item_id"], track=s2_track, store=s2_store,
                    collection=source.row["source_collection"])
                if group != anchor_group:
                    if self._datetime64(entry.row["datetime"]) != self._datetime64(source.row["datetime"]):
                        raise CatalogConsistencyError("S2 native groups disagree on selected scene UTC")
                    if entry.row.get("track") != source.row.get("track"):
                        raise CatalogConsistencyError("S2 native groups disagree on selected scene track")
                with self._reading(entry, pair=pair):
                    result.update(read_aligned_variables(entry, target, names, time_index=group_index,
                        window=window, resampling=resampling, quality_coverage=coverage))
            if "scl" in variables and pair is not None:
                if (resampling or {}).get("scl", Resampling.nearest) != Resampling.nearest:
                    raise ValueError("SCL requires nearest resampling")
                result["scl"] = self.read_s2_quality_on_s1(pair, window=window, target_entry=target)["scl"]
            return result
