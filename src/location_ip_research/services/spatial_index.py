"""Derived SQLite spatial index for the DB-IP geographic dataset."""

from __future__ import annotations

import csv
import hashlib
import ipaddress
import json
import math
import os
import sqlite3
import argparse
import sys
import time
import tracemalloc
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional, Sequence


DEFAULT_INDEX_PATH = Path("data") / "dbip-worldwide.sqlite3"
MAX_RESULTS = 500


@dataclass(frozen=True)
class IndexBuildReport:
    indexed_records: int
    ipv4_records: int
    ipv6_records: int
    invalid_records: int
    invalid_coordinates: int
    missing_coordinates: int
    duplicate_rows: int
    omitted_records: int
    duration_seconds: float
    disk_size_bytes: int
    peak_memory_bytes: int

    def as_dict(self) -> dict:
        return {
            "indexed_records": self.indexed_records,
            "ipv4_records": self.ipv4_records,
            "ipv6_records": self.ipv6_records,
            "invalid_records": self.invalid_records,
            "invalid_coordinates": self.invalid_coordinates,
            "missing_coordinates": self.missing_coordinates,
            "duplicate_or_omitted_records": self.omitted_records + self.duplicate_rows,
            "duplicate_rows": self.duplicate_rows,
            "omitted_records": self.omitted_records,
            "build_duration_seconds": round(self.duration_seconds, 3),
            "disk_size_bytes": self.disk_size_bytes,
            "peak_memory_bytes": self.peak_memory_bytes,
        }


def validate_bbox(
    west: float,
    south: float,
    east: float,
    north: float,
) -> tuple[float, float, float, float]:
    values = (west, south, east, north)
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in values):
        raise ValueError("Bounding-box coordinates must be finite numbers")
    if any(not math.isfinite(value) for value in values):
        raise ValueError("Bounding-box coordinates must be finite numbers")
    if not -90 <= south <= 90 or not -90 <= north <= 90:
        raise ValueError("South and north must be between -90 and 90")
    if not -180 <= west <= 180 or not -180 <= east <= 180:
        raise ValueError("West and east must be between -180 and 180")
    if west >= east or south >= north:
        raise ValueError("Bounding box must have positive width and height")
    return float(west), float(south), float(east), float(north)


def grid_size_for_zoom(zoom: int) -> float:
    if isinstance(zoom, bool) or not isinstance(zoom, int):
        raise ValueError("Zoom must be an integer")
    if not 1 <= zoom <= 12:
        raise ValueError("Zoom must be between 1 and 12")
    if zoom >= 8:
        return 0.05
    if zoom >= 5:
        return 0.25
    if zoom >= 4:
        return 1.0
    if zoom >= 2:
        return 4.0
    return 10.0


class SpatialIndex:
    """Read-only bounded access to an immutable derived SQLite index."""

    def __init__(self, index_path: Path, dataset_path: Path, manifest_path: Optional[Path] = None) -> None:
        self.index_path = Path(index_path)
        self.dataset_path = Path(dataset_path)
        self.manifest_path = Path(manifest_path) if manifest_path else None

    def available(self) -> bool:
        if not self.index_path.is_file():
            return False
        connection = None
        try:
            connection = sqlite3.connect(f"file:{self.index_path}?mode=ro", uri=True)
            try:
                schema_version = connection.execute(
                    "SELECT value FROM metadata WHERE key = 'schema_version'"
                ).fetchone()
                if not schema_version or schema_version[0] != "2":
                    return False
                connection.execute("SELECT 1 FROM geographic_records LIMIT 1").fetchone()
                connection.execute("SELECT 1 FROM geographic_rtree LIMIT 1").fetchone()
                return True
            finally:
                connection.close()
        except sqlite3.Error:
            if connection is not None:
                connection.close()
            return False

    def build(self) -> IndexBuildReport:
        if not self.dataset_path.is_file():
            raise FileNotFoundError("Configured discovery dataset is unavailable")

        expected_sha256 = self._verify_source_checksum()
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = self.index_path.with_suffix(".sqlite3.tmp")
        lock_path = self.index_path.with_name(f"{self.index_path.name}.build.lock")
        started = time.perf_counter()
        tracemalloc.start()

        indexed_records = 0
        ipv4_records = 0
        ipv6_records = 0
        invalid_records = 0
        invalid_coordinates = 0
        missing_coordinates = 0
        duplicate_rows = 0
        omitted_records = 0

        with self._build_lock(lock_path):
            temporary_path.unlink(missing_ok=True)
            connection = sqlite3.connect(temporary_path)
            try:
                connection.execute("PRAGMA journal_mode=OFF")
                connection.execute("PRAGMA synchronous=OFF")
                connection.execute("PRAGMA temp_store=FILE")
                connection.executescript(
                    """
                    CREATE TABLE metadata (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL
                    );
                    CREATE TABLE geographic_records (
                        id INTEGER PRIMARY KEY,
                        source_row INTEGER NOT NULL,
                        ip_start TEXT NOT NULL,
                        ip_end TEXT NOT NULL,
                        address_family INTEGER NOT NULL,
                        continent TEXT,
                        country TEXT,
                        region TEXT,
                        city TEXT,
                        latitude REAL NOT NULL,
                        longitude REAL NOT NULL,
                        UNIQUE(ip_start, ip_end, latitude, longitude)
                    );
                    CREATE VIRTUAL TABLE geographic_rtree USING rtree(
                        id,
                        min_lat, max_lat,
                        min_lon, max_lon
                    );
                    CREATE TABLE geographic_aggregates (
                        grid_size REAL NOT NULL,
                        country TEXT NOT NULL,
                        grid_lat INTEGER NOT NULL,
                        grid_lon INTEGER NOT NULL,
                        total_count INTEGER NOT NULL,
                        ipv4_count INTEGER NOT NULL,
                        ipv6_count INTEGER NOT NULL,
                        PRIMARY KEY (grid_size, country, grid_lat, grid_lon)
                    );
                    """
                )
                connection.executemany(
                    "INSERT INTO metadata(key, value) VALUES (?, ?)",
                    (
                        ("schema_version", "2"),
                        ("dataset_path", str(self.dataset_path)),
                        ("source_sha256", expected_sha256),
                        ("build_started", str(started)),
                    ),
                )

                with self.dataset_path.open("r", encoding="utf-8-sig", newline="") as source:
                    for source_row, row in enumerate(csv.reader(source, strict=True), start=1):
                        if len(row) != 8:
                            invalid_records += 1
                            omitted_records += 1
                            continue
                        ip_start, ip_end, continent, country, region, city, lat_text, lon_text = row

                        if not lat_text.strip() or not lon_text.strip():
                            missing_coordinates += 1
                            omitted_records += 1
                            continue

                        try:
                            start = ipaddress.ip_address(ip_start.strip())
                            end = ipaddress.ip_address(ip_end.strip())
                            if start.version != end.version or int(start) > int(end):
                                raise ValueError
                        except ValueError:
                            invalid_records += 1
                            omitted_records += 1
                            continue

                        try:
                            latitude = float(lat_text)
                            longitude = float(lon_text)
                        except (TypeError, ValueError, OverflowError):
                            invalid_coordinates += 1
                            invalid_records += 1
                            omitted_records += 1
                            continue
                        if (
                            not math.isfinite(latitude)
                            or not math.isfinite(longitude)
                            or not -90 <= latitude <= 90
                            or not -180 <= longitude <= 180
                        ):
                            invalid_coordinates += 1
                            invalid_records += 1
                            omitted_records += 1
                            continue

                        family = start.version
                        try:
                            cursor = connection.execute(
                                """
                                INSERT INTO geographic_records(
                                    source_row, ip_start, ip_end, address_family, continent,
                                    country, region, city, latitude, longitude
                                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                """,
                                (
                                    source_row,
                                    ip_start.strip(),
                                    ip_end.strip(),
                                    family,
                                    continent or None,
                                    country or None,
                                    region or None,
                                    city or None,
                                    latitude,
                                    longitude,
                                ),
                            )
                        except sqlite3.IntegrityError:
                            duplicate_rows += 1
                            omitted_records += 1
                            continue
                        record_id = cursor.lastrowid
                        connection.execute(
                            "INSERT INTO geographic_rtree(id, min_lat, max_lat, min_lon, max_lon) "
                            "VALUES (?, ?, ?, ?, ?)",
                            (record_id, latitude, latitude, longitude, longitude),
                        )

                        indexed_records += 1
                        ipv4_records += 1 if family == 4 else 0
                        ipv6_records += 1 if family == 6 else 0
                        for grid_size in (10.0, 4.0, 1.0, 0.5, 0.25, 0.05):
                            grid_lat = math.floor(latitude / grid_size)
                            grid_lon = math.floor(longitude / grid_size)
                            connection.execute(
                                """
                                INSERT INTO geographic_aggregates(
                                    grid_size, country, grid_lat, grid_lon,
                                    total_count, ipv4_count, ipv6_count
                                ) VALUES (?, ?, ?, ?, 1, ?, ?)
                                ON CONFLICT(grid_size, country, grid_lat, grid_lon)
                                DO UPDATE SET
                                    total_count = total_count + 1,
                                    ipv4_count = ipv4_count + excluded.ipv4_count,
                                    ipv6_count = ipv6_count + excluded.ipv6_count
                                """,
                                (
                                    grid_size,
                                    country.strip(),
                                    grid_lat,
                                    grid_lon,
                                    1 if family == 4 else 0,
                                    1 if family == 6 else 0,
                                ),
                            )

                        if indexed_records % 10000 == 0:
                            connection.commit()

                connection.execute(
                    "CREATE INDEX geographic_records_family_lat_lon "
                    "ON geographic_records(address_family, latitude, longitude)"
                )
                connection.execute(
                    "CREATE INDEX geographic_records_country "
                    "ON geographic_records(country)"
                )
                connection.commit()
                connection.execute("PRAGMA optimize")
                self._validate_temporary_schema(connection)
            finally:
                connection.close()

            temporary_path.replace(self.index_path)

        duration = time.perf_counter() - started
        _, peak_memory_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        return IndexBuildReport(
            indexed_records=indexed_records,
            ipv4_records=ipv4_records,
            ipv6_records=ipv6_records,
            invalid_records=invalid_records,
            invalid_coordinates=invalid_coordinates,
            missing_coordinates=missing_coordinates,
            duplicate_rows=duplicate_rows,
            omitted_records=omitted_records,
            duration_seconds=duration,
            disk_size_bytes=self.index_path.stat().st_size,
            peak_memory_bytes=peak_memory_bytes,
        )

    def _manifest_sha256(self) -> str:
        if self.manifest_path is None or not self.manifest_path.is_file():
            return ""
        try:
            manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            value = manifest.get("sha256", {}).get("value")
            return str(value) if value else ""
        except (OSError, json.JSONDecodeError):
            return ""

    def _verify_source_checksum(self) -> str:
        expected = self._manifest_sha256().strip().lower()
        if not expected:
            raise ValueError("A manifest SHA-256 is required before building the spatial index")
        digest = hashlib.sha256()
        with self.dataset_path.open("rb") as source:
            for chunk in iter(lambda: source.read(8 * 1024 * 1024), b""):
                digest.update(chunk)
        actual = digest.hexdigest()
        if actual != expected:
            raise ValueError("The source CSV checksum does not match the manifest")
        return actual

    @contextmanager
    def _build_lock(self, lock_path: Path) -> Iterator[object]:
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        handle = open(lock_path, "a+b")
        locked = False
        try:
            handle.seek(0)
            handle.write(b"\0")
            handle.flush()
            try:
                if os.name == "nt":
                    import msvcrt
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except (OSError, BlockingIOError) as error:
                raise RuntimeError(
                    "Another spatial-index build is already in progress"
                ) from error
            locked = True
            yield handle
        finally:
            if locked and os.name == "nt":
                try:
                    import msvcrt
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
            elif locked:
                try:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
                except OSError:
                    pass
            handle.close()

    def _validate_temporary_schema(self, connection: sqlite3.Connection) -> None:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise sqlite3.DatabaseError("Temporary spatial index failed SQLite integrity validation")

        required_tables = {
            "metadata",
            "geographic_records",
            "geographic_rtree",
            "geographic_aggregates",
        }
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table', 'virtual')"
            )
        }
        if not required_tables.issubset(tables):
            raise sqlite3.DatabaseError("Temporary spatial index is missing required tables")

        record_count = connection.execute(
            "SELECT COUNT(*) FROM geographic_records"
        ).fetchone()[0]
        rtree_count = connection.execute(
            "SELECT COUNT(*) FROM geographic_rtree"
        ).fetchone()[0]
        if record_count != rtree_count:
            raise sqlite3.DatabaseError("Temporary spatial index R*Tree record counts differ")

        unmatched_rtree_rows = connection.execute(
            """
            SELECT COUNT(*)
            FROM geographic_records AS records
            LEFT JOIN geographic_rtree AS rtree ON rtree.id = records.id
            WHERE rtree.id IS NULL
            """
        ).fetchone()[0]
        unmatched_record_rows = connection.execute(
            """
            SELECT COUNT(*)
            FROM geographic_rtree AS rtree
            LEFT JOIN geographic_records AS records ON records.id = rtree.id
            WHERE records.id IS NULL
            """
        ).fetchone()[0]
        mismatched_coordinates = connection.execute(
            """
            SELECT COUNT(*)
            FROM geographic_records AS records
            JOIN geographic_rtree AS rtree ON rtree.id = records.id
            WHERE rtree.min_lat > records.latitude
               OR rtree.max_lat < records.latitude
               OR rtree.min_lon > records.longitude
               OR rtree.max_lon < records.longitude
            """
        ).fetchone()[0]
        if unmatched_rtree_rows or unmatched_record_rows or mismatched_coordinates:
            raise sqlite3.DatabaseError("Temporary spatial index R*Tree rows are inconsistent")

        metadata = dict(connection.execute(
            "SELECT key, value FROM metadata"
        ).fetchall())
        if metadata.get("schema_version") != "2":
            raise sqlite3.DatabaseError("Temporary spatial index has an invalid schema version")

    def aggregates(
        self,
        west: float,
        south: float,
        east: float,
        north: float,
        zoom: int,
        family: str = "all",
        limit: int = MAX_RESULTS,
        country: Optional[str] = None,
    ) -> list[dict]:
        west, south, east, north = validate_bbox(west, south, east, north)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= MAX_RESULTS:
            raise ValueError("Limit must be an integer between 1 and 500")
        if family not in ("all", "ipv4", "ipv6"):
            raise ValueError("Family must be all, ipv4, or ipv6")
        if country is not None and not isinstance(country, str):
            raise ValueError("Country must be a string")
        grid_size = grid_size_for_zoom(zoom)

        connection = sqlite3.connect(f"file:{self.index_path}?mode=ro", uri=True)
        try:
            connection.row_factory = sqlite3.Row
            lat_min = math.floor(south / grid_size)
            lat_max = math.floor(north / grid_size)
            lon_min = math.floor(west / grid_size)
            lon_max = math.floor(east / grid_size)
            count_column = "total_count" if family == "all" else (
                "ipv4_count" if family == "ipv4" else "ipv6_count"
            )
            rows = connection.execute(
                """
                SELECT grid_lat, grid_lon, SUM(total_count) AS total_count,
                       SUM(ipv4_count) AS ipv4_count, SUM(ipv6_count) AS ipv6_count
                FROM geographic_aggregates
                WHERE grid_size = ?
                  AND grid_lat BETWEEN ? AND ?
                  AND grid_lon BETWEEN ? AND ?
                  AND """ + count_column + """ > 0
                  AND (? IS NULL OR country = ?)
                GROUP BY grid_lat, grid_lon
                ORDER BY """ + count_column + """ DESC, grid_lat, grid_lon
                LIMIT ?
                """,
                (
                    grid_size,
                    lat_min,
                    lat_max,
                    lon_min,
                    lon_max,
                    country,
                    country,
                    limit,
                ),
            ).fetchall()
            return [
                {
                    "latitude": (row["grid_lat"] + 0.5) * grid_size,
                    "longitude": (row["grid_lon"] + 0.5) * grid_size,
                    "total_count": row["total_count"] if family == "all" else
                        (row["ipv4_count"] if family == "ipv4" else row["ipv6_count"]),
                    "ipv4_count": row["ipv4_count"] if family != "ipv6" else 0,
                    "ipv6_count": row["ipv6_count"] if family != "ipv4" else 0,
                    "grid_size": grid_size,
                }
                for row in rows
            ]
        finally:
            connection.close()

    def records(
        self,
        west: float,
        south: float,
        east: float,
        north: float,
        family: str = "all",
        limit: int = 500,
        offset: int = 0,
        country: Optional[str] = None,
    ) -> tuple[list[dict], int]:
        records, total, _ = self.records_with_counts(
            west,
            south,
            east,
            north,
            family,
            limit,
            offset,
            country,
        )
        return records, total

    def records_with_counts(
        self,
        west: float,
        south: float,
        east: float,
        north: float,
        family: str = "all",
        limit: int = 500,
        offset: int = 0,
        country: Optional[str] = None,
    ) -> tuple[list[dict], int, dict[str, int]]:
        """Return bounded records and exact per-family totals for the viewport."""
        west, south, east, north = validate_bbox(west, south, east, north)
        if family not in ("all", "ipv4", "ipv6"):
            raise ValueError("Family must be all, ipv4, or ipv6")
        if country is not None and not isinstance(country, str):
            raise ValueError("Country must be a string")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("Limit must be an integer between 1 and 500")
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            raise ValueError("Offset must be a non-negative integer")

        connection = sqlite3.connect(f"file:{self.index_path}?mode=ro", uri=True)
        try:
            connection.row_factory = sqlite3.Row
            family_clause = ""
            if family != "all":
                family_clause = " AND address_family = ?"
            if country is not None:
                family_clause += " AND country = ?"
            family_rows = connection.execute(
                """
                SELECT address_family, COUNT(*) AS family_count
                FROM geographic_records
                WHERE id IN (
                    SELECT id FROM geographic_rtree
                    WHERE min_lat <= ? AND max_lat >= ?
                      AND min_lon <= ? AND max_lon >= ?
                )
                  AND latitude >= ? AND latitude <= ?
                  AND longitude >= ? AND longitude <= ?
                """ + family_clause + " GROUP BY address_family",
                tuple([north, south, east, west, south, north, west, east] + (
                    [4 if family == "ipv4" else 6] if family != "all" else []
                ) + ([country] if country is not None else [])),
            ).fetchall()
            family_counts = {"ipv4": 0, "ipv6": 0}
            for row in family_rows:
                family_counts["ipv4" if row["address_family"] == 4 else "ipv6"] = row[
                    "family_count"
                ]
            total = sum(family_counts.values())
            rows = connection.execute(
                """
                SELECT id, source_row, ip_start, ip_end, address_family, continent,
                       country, region, city, latitude, longitude
                FROM geographic_records
                WHERE id IN (
                    SELECT id FROM geographic_rtree
                    WHERE min_lat <= ? AND max_lat >= ?
                      AND min_lon <= ? AND max_lon >= ?
                )
                  AND latitude >= ? AND latitude <= ?
                  AND longitude >= ? AND longitude <= ?
                """ + family_clause + """
                ORDER BY id
                LIMIT ? OFFSET ?
                """,
                tuple(
                    [north, south, east, west]
                    + [south, north, west, east]
                    + ([4 if family == "ipv4" else 6] if family != "all" else [])
                    + ([country] if country is not None else [])
                    + [limit, offset]
                ),
            ).fetchall()
            records = [
                {
                    "id": row["id"],
                    "source_row": row["source_row"],
                    "ip_start": row["ip_start"],
                    "ip_end": row["ip_end"],
                    "address_family": row["address_family"],
                    "continent": row["continent"],
                    "country": row["country"],
                    "region": row["region"],
                    "city": row["city"],
                    "latitude": row["latitude"],
                    "longitude": row["longitude"],
                    "matching_method": "DBIP_SOURCE_RECORD_COORDINATE",
                    "result_label": "CANDIDATE_GEOGRAPHIC_ASSOCIATION",
                    "geographic_accuracy_verified": False,
                }
                for row in rows
            ]
            return records, total, family_counts
        finally:
            connection.close()

    def iter_records_in_bounds(
        self,
        south: float,
        north: float,
        longitude_ranges: Sequence[tuple[float, float]],
    ) -> Iterator[dict]:
        """Stream read-only records intersecting one or more geographic bounds."""
        if (
            isinstance(south, bool)
            or not isinstance(south, (int, float))
            or isinstance(north, bool)
            or not isinstance(north, (int, float))
            or not math.isfinite(south)
            or not math.isfinite(north)
            or not -90 <= south <= north <= 90
        ):
            raise ValueError("Latitude bounds must be finite and within -90 to 90")
        if (
            not isinstance(longitude_ranges, Sequence)
            or not longitude_ranges
            or isinstance(longitude_ranges, (str, bytes))
        ):
            raise ValueError("At least one longitude range is required")
        for bounds in longitude_ranges:
            if (
                not isinstance(bounds, Sequence)
                or isinstance(bounds, (str, bytes))
                or len(bounds) != 2
                or any(
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    for value in bounds
                )
                or not -180 <= bounds[0] <= bounds[1] <= 180
            ):
                raise ValueError("Longitude bounds must be finite and within -180 to 180")

        rtree_longitude_clause = " OR ".join(
            "(min_lon <= ? AND max_lon >= ?)" for _ in longitude_ranges
        )
        record_longitude_clause = " OR ".join(
            "(longitude >= ? AND longitude <= ?)" for _ in longitude_ranges
        )
        parameters: list[float] = [north, south]
        for west, east in longitude_ranges:
            parameters.extend((east, west))
        parameters.extend((south, north))
        for west, east in longitude_ranges:
            parameters.extend((west, east))

        connection = sqlite3.connect(f"file:{self.index_path}?mode=ro", uri=True)
        try:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                """
                SELECT id, source_row, ip_start, ip_end, address_family, continent,
                       country, region, city, latitude, longitude
                FROM geographic_records
                WHERE id IN (
                    SELECT id FROM geographic_rtree
                    WHERE min_lat <= ? AND max_lat >= ?
                      AND (
                """ + rtree_longitude_clause + """
                      )
                )
                  AND latitude >= ? AND latitude <= ?
                  AND (
                """ + record_longitude_clause + """
                  )
                ORDER BY id
                """,
                tuple(parameters),
            )
            for row in rows:
                yield dict(row)
        finally:
            connection.close()

    def lookup_ip(self, address: str) -> Optional[dict]:
        """Resolve one IP using read-only, streaming DB-IP range matching.

        The current index has no numeric IP-range index, so this scans records
        for the matching address family without loading them into memory.
        """
        if (
            not isinstance(address, str)
            or not address
            or address != address.strip()
            or "%" in address
        ):
            raise ValueError("Address must be a valid IPv4 or IPv6 address")
        try:
            target = ipaddress.ip_address(address)
        except ValueError as error:
            raise ValueError("Address must be a valid IPv4 or IPv6 address") from error

        target_value = int(target)
        best_width: Optional[int] = None
        best_matches: dict[tuple, dict] = {}
        connection = sqlite3.connect(f"file:{self.index_path}?mode=ro", uri=True)
        try:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                """
                SELECT ip_start, ip_end, address_family, continent, country,
                       region, city, latitude, longitude
                FROM geographic_records
                WHERE address_family = ?
                """,
                (target.version,),
            )
            for row in rows:
                try:
                    start = ipaddress.ip_address(row["ip_start"])
                    end = ipaddress.ip_address(row["ip_end"])
                except ValueError as error:
                    raise sqlite3.DatabaseError(
                        "The spatial index contains an invalid IP range"
                    ) from error
                if (
                    start.version != target.version
                    or end.version != target.version
                    or start.version != end.version
                    or int(start) > int(end)
                ):
                    raise sqlite3.DatabaseError(
                        "The spatial index contains an invalid IP range"
                    )

                start_value = int(start)
                end_value = int(end)
                if not start_value <= target_value <= end_value:
                    continue

                latitude = row["latitude"]
                longitude = row["longitude"]
                if latitude is None or longitude is None:
                    continue
                try:
                    latitude = float(latitude)
                    longitude = float(longitude)
                except (TypeError, ValueError):
                    continue
                if (
                    not math.isfinite(latitude)
                    or not math.isfinite(longitude)
                    or not -90 <= latitude <= 90
                    or not -180 <= longitude <= 180
                ):
                    continue

                width = end_value - start_value
                if best_width is not None and width > best_width:
                    continue
                match = {
                    "status": "resolved",
                    "source": "DB-IP",
                    "ip_start": row["ip_start"],
                    "ip_end": row["ip_end"],
                    "continent": row["continent"],
                    "country": row["country"],
                    "region": row["region"],
                    "city": row["city"],
                    "latitude": latitude,
                    "longitude": longitude,
                    "coordinate_interpretation": (
                        "Approximate IP geographic association; not physical device location."
                    ),
                    "geographic_accuracy_verified": False,
                }
                key = tuple(match.values())
                if best_width is None or width < best_width:
                    best_width = width
                    best_matches.clear()
                best_matches[key] = match
        finally:
            connection.close()

        if len(best_matches) != 1:
            return None
        return next(iter(best_matches.values()))

    def countries(self) -> list[str]:
        connection = sqlite3.connect(f"file:{self.index_path}?mode=ro", uri=True)
        try:
            return [
                row[0]
                for row in connection.execute(
                    """
                    SELECT DISTINCT country
                    FROM geographic_records
                    WHERE country IS NOT NULL AND country != ''
                    ORDER BY country
                    """
                )
            ]
        finally:
            connection.close()

    def country_summaries(self, country: Optional[str] = None) -> list[dict]:
        if country is not None and not isinstance(country, str):
            raise ValueError("Country must be a string")

        connection = sqlite3.connect(f"file:{self.index_path}?mode=ro", uri=True)
        try:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                """
                SELECT country, SUM(total_count) AS total_count,
                       SUM(ipv4_count) AS ipv4_count,
                       SUM(ipv6_count) AS ipv6_count
                FROM geographic_aggregates
                WHERE grid_size = 10.0
                  AND country IS NOT NULL AND country != ''
                  AND (? IS NULL OR country = ?)
                GROUP BY country
                ORDER BY country
                """,
                (country, country),
            ).fetchall()
            return [
                {
                    "country_code": row["country"],
                    "total_count": row["total_count"],
                    "ipv4_count": row["ipv4_count"],
                    "ipv6_count": row["ipv6_count"],
                }
                for row in rows
            ]
        finally:
            connection.close()


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("data/dbip-city-lite-2026-10.csv"))
    parser.add_argument("--manifest", type=Path, default=Path("dataset_manifest.json"))
    parser.add_argument("--index", type=Path, default=DEFAULT_INDEX_PATH)
    args = parser.parse_args(argv)
    index = SpatialIndex(args.index, args.dataset, args.manifest)
    try:
        report = index.build()
    except (OSError, sqlite3.Error, csv.Error, ValueError, RuntimeError) as error:
        print(f"Index build failed: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report.as_dict(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
