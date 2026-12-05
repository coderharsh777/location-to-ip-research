"""Benchmark CSV validation engines without importing data into a persistent DB."""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import os
import sys
import threading
import time
import tracemalloc
from pathlib import Path
from typing import Optional, Sequence

from location_ip_research.dataset_validator import FIELD_NAMES, RowValidator


def _working_set_bytes() -> Optional[int]:
    """Return current process working set on Windows, when available."""
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        process = kernel32.GetCurrentProcess()
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(ProcessMemoryCounters),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        if psapi.GetProcessMemoryInfo(
            process, ctypes.byref(counters), counters.cb
        ):
            return int(counters.WorkingSetSize)
    except (AttributeError, OSError, TypeError):
        return None
    return None


def _measure(engine: str, run):
    peak_working_set = [0]
    stop_sampling = threading.Event()

    def sample_memory():
        while not stop_sampling.is_set():
            current = _working_set_bytes()
            if current is not None:
                peak_working_set[0] = max(peak_working_set[0], current)
            stop_sampling.wait(0.05)

    sampler = threading.Thread(target=sample_memory, daemon=True)
    tracemalloc.start()
    started = time.perf_counter()
    sampler.start()
    try:
        report = run()
    finally:
        stop_sampling.set()
        sampler.join()
    elapsed = time.perf_counter() - started
    _, peak_python_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    sampled = _working_set_bytes()
    if sampled is not None:
        peak_working_set[0] = max(peak_working_set[0], sampled)
    result = report.as_dict()
    return {
        "engine": engine,
        "elapsed_seconds": round(elapsed, 3),
        "peak_python_traced_bytes": peak_python_bytes,
        "peak_working_set_bytes": peak_working_set[0] or None,
        "records_processed": result["records_read"],
        "error_count": result["malformed_rows"],
        "report": result,
    }


def _run_python_stream(path: Path, sample_limit: Optional[int]):
    def run():
        validator = RowValidator(str(path), sample_limit=sample_limit)
        with path.open("r", encoding="utf-8-sig", newline="") as source:
            reader = csv.reader(source, strict=True)
            for row in reader:
                if (
                    sample_limit is not None
                    and validator.report.records_read >= sample_limit
                ):
                    break
                validator.add_row(row)
            validator.report.reached_end_of_file = sample_limit is None or (
                validator.report.records_read < sample_limit
            )
        return validator.report

    return run


def _run_duckdb_stream(path: Path, sample_limit: Optional[int]):
    def run():
        import duckdb

        columns = ", ".join(f"'{name}': 'VARCHAR'" for name in FIELD_NAMES)
        escaped_path = str(path.resolve()).replace("'", "''")
        query = (
            f"SELECT * FROM read_csv('{escaped_path}', header=false, "
            f"columns={{{columns}}}, all_varchar=true, strict_mode=true)"
        )
        validator = RowValidator(str(path), sample_limit=sample_limit)
        connection = duckdb.connect(database=":memory:")
        try:
            cursor = connection.execute(query)
            while True:
                batch = cursor.fetchmany(4096)
                if not batch:
                    break
                for row in batch:
                    if (
                        sample_limit is not None
                        and validator.report.records_read >= sample_limit
                    ):
                        validator.report.reached_end_of_file = False
                        return validator.report
                    validator.add_row(row)
            validator.report.reached_end_of_file = True
            return validator.report
        finally:
            connection.close()

    return run


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument(
        "--engine",
        choices=("python", "duckdb", "both"),
        default="both",
        help="Select comparison engine(s); DuckDB is optional and never installed",
    )
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--sample-limit", type=int, default=100_000)
    scope.add_argument(
        "--full",
        action="store_true",
        help="Read to EOF; may take time and perform substantial disk I/O",
    )
    args = parser.parse_args(argv)
    if args.sample_limit is not None and args.sample_limit < 1:
        parser.error("--sample-limit must be greater than zero")
    sample_limit = None if args.full else args.sample_limit

    results = []
    if args.engine in ("python", "both"):
        results.append(
            _measure("python_streaming", _run_python_stream(args.input, sample_limit))
        )
    if args.engine in ("duckdb", "both"):
        if importlib.util.find_spec("duckdb") is None:
            results.append(
                {
                    "engine": "duckdb",
                    "status": "skipped",
                    "reason": "DuckDB is not installed; no package was installed.",
                }
            )
        else:
            results.append(
                _measure("duckdb_csv_reader", _run_duckdb_stream(args.input, sample_limit))
            )
    print(json.dumps({"input": str(args.input), "results": results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
