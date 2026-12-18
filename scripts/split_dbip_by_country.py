"""Split a headerless DB-IP City Lite CSV into country-specific CSV files."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Dict, Iterable, Optional, Sequence, TextIO


FIELD_COUNT = 8
COUNTRY_CODE_PATTERN = re.compile(r"^[A-Z0-9]{2}$")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = PROJECT_ROOT / "data" / "dbip-city-lite-2026-10.csv"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "country_wise"
DEFAULT_REPORT = PROJECT_ROOT / "reports" / "country_wise_validation_report.json"
MANIFEST_NAME = "country_wise_manifest.json"
REJECTS_NAME = "malformed_rows.jsonl"


class SplitError(Exception):
    """Raised when splitting or validating the source cannot be completed."""


def _update_record_digest(digest, row: Sequence[str]) -> None:
    for value in row:
        encoded = value.encode("utf-8")
        digest.update(len(encoded).to_bytes(8, byteorder="big"))
        digest.update(encoded)


def _family_index(row: Sequence[str]) -> Optional[int]:
    if not row:
        return None
    return 1 if ":" in row[0] else 0


def _raw_family_index(raw_line: str) -> Optional[int]:
    start = raw_line.split(",", 1)[0]
    return 1 if ":" in start else 0 if start else None


def _update_reject_digest(digest, line_number: int, raw_line: str) -> None:
    digest.update(line_number.to_bytes(8, byteorder="big"))
    digest.update(raw_line.encode("utf-8"))


def _write_json_exclusive(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as destination:
        json.dump(value, destination, indent=2, sort_keys=True)
        destination.write("\n")


def split_dataset(
    input_path: Path,
    output_dir: Path,
    report_path: Optional[Path] = None,
) -> dict:
    """Partition a one-record-per-line, eight-column CSV using bounded memory."""
    input_path = Path(input_path)
    output_dir = Path(output_dir)
    report_path = Path(report_path) if report_path is not None else None
    manifest_path = output_dir / MANIFEST_NAME
    rejects_path = output_dir / REJECTS_NAME

    if not input_path.is_file():
        raise SplitError("Input file does not exist: {}".format(input_path))
    if output_dir.exists() and any(output_dir.iterdir()):
        raise SplitError(
            "Output directory is not empty; refusing to overwrite files: {}".format(
                output_dir
            )
        )
    if report_path is not None and report_path.exists():
        raise SplitError(
            "Validation report already exists; refusing to overwrite: {}".format(
                report_path
            )
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    writers = {}
    handles = {}
    source_counts: Dict[str, int] = {}
    source_digests = {}
    source_family_counts = [0, 0]
    malformed_family_counts = [0, 0]
    malformed_digest = hashlib.sha256()
    source_records = 0
    malformed_records = 0
    created_paths = []
    rejects_handle = None

    try:
        with input_path.open(
            "r", encoding="utf-8", newline="", buffering=1024 * 1024
        ) as source:
            for line_number, raw_line in enumerate(source, start=1):
                source_records += 1
                try:
                    row = next(csv.reader([raw_line], strict=True))
                except (csv.Error, StopIteration) as error:
                    family = _raw_family_index(raw_line)
                    if family is not None:
                        source_family_counts[family] += 1
                        malformed_family_counts[family] += 1
                    rejects_handle = _write_reject(
                        rejects_path,
                        created_paths,
                        rejects_handle,
                        line_number,
                        raw_line,
                        str(error) or "empty CSV record",
                    )
                    _update_reject_digest(malformed_digest, line_number, raw_line)
                    malformed_records += 1
                    continue

                family = _family_index(row)
                if family is not None:
                    source_family_counts[family] += 1
                if (
                    len(row) != FIELD_COUNT
                    or not COUNTRY_CODE_PATTERN.fullmatch(row[3])
                ):
                    if family is not None:
                        malformed_family_counts[family] += 1
                    rejects_handle = _write_reject(
                        rejects_path,
                        created_paths,
                        rejects_handle,
                        line_number,
                        raw_line,
                        "expected eight columns and a two-character uppercase country code",
                    )
                    _update_reject_digest(malformed_digest, line_number, raw_line)
                    malformed_records += 1
                    continue

                country_code = row[3]
                if country_code not in writers:
                    country_path = output_dir / (country_code + ".csv")
                    handle = country_path.open(
                        "x", encoding="utf-8", newline="", buffering=64 * 1024
                    )
                    created_paths.append(country_path)
                    handles[country_code] = handle
                    writers[country_code] = csv.writer(handle)
                    source_counts[country_code] = 0
                    source_digests[country_code] = hashlib.sha256()

                writers[country_code].writerow(row)
                source_counts[country_code] += 1
                _update_record_digest(source_digests[country_code], row)
        if rejects_handle is not None:
            rejects_handle.close()
            rejects_handle = None
    except Exception:
        if rejects_handle is not None:
            rejects_handle.close()
        for handle in handles.values():
            if not handle.closed:
                handle.close()
        for path in created_paths:
            path.unlink(missing_ok=True)
        raise
    finally:
        for handle in handles.values():
            if not handle.closed:
                handle.close()

    country_counts = {}
    country_family_counts = [0, 0]
    manifest_countries = []
    for country_code in sorted(source_counts):
        country_path = output_dir / (country_code + ".csv")
        output_count = 0
        output_digest = hashlib.sha256()
        file_digest = hashlib.sha256()
        with country_path.open("rb") as country_file:
            for chunk in iter(lambda: country_file.read(1024 * 1024), b""):
                file_digest.update(chunk)
        with country_path.open(
            "r", encoding="utf-8", newline="", buffering=1024 * 1024
        ) as country_file:
            for row in csv.reader(country_file, strict=True):
                if len(row) != FIELD_COUNT:
                    raise SplitError(
                        "Generated country file has an invalid row: {}".format(
                            country_path
                        )
                    )
                output_count += 1
                family = _family_index(row)
                if family is not None:
                    country_family_counts[family] += 1
                _update_record_digest(output_digest, row)

        if output_count != source_counts[country_code]:
            raise SplitError(
                "Record count mismatch for {}: wrote {}, read {}".format(
                    country_code, source_counts[country_code], output_count
                )
            )
        if output_digest.digest() != source_digests[country_code].digest():
            raise SplitError(
                "Record content or ordering mismatch for {}".format(country_code)
            )

        country_counts[country_code] = output_count
        manifest_countries.append(
            {
                "country_code": country_code,
                "filename": country_path.name,
                "record_count": output_count,
                "file_size_bytes": country_path.stat().st_size,
                "sha256": file_digest.hexdigest(),
            }
        )

    output_records = sum(country_counts.values())
    rejects_count = 0
    verified_reject_digest = hashlib.sha256()
    if malformed_records:
        with rejects_path.open(
            "r", encoding="utf-8", newline="", buffering=1024 * 1024
        ) as rejects_file:
            for reject_line in rejects_file:
                reject = json.loads(reject_line)
                _update_reject_digest(
                    verified_reject_digest,
                    reject["line_number"],
                    reject["raw_line"],
                )
                rejects_count += 1
        if rejects_count != malformed_records:
            raise SplitError(
                "Malformed row preservation mismatch: read {}, expected {}".format(
                    rejects_count, malformed_records
                )
            )
        if verified_reject_digest.digest() != malformed_digest.digest():
            raise SplitError("Malformed source rows were not preserved exactly")

    if output_records + malformed_records != source_records:
        raise SplitError(
            "Record accounting mismatch: source {}, country files {}, malformed {}".format(
                source_records, output_records, malformed_records
            )
        )

    source_ipv4, source_ipv6 = source_family_counts
    output_ipv4, output_ipv6 = country_family_counts
    malformed_ipv4, malformed_ipv6 = malformed_family_counts
    ipv4_preserved = source_ipv4 == output_ipv4 + malformed_ipv4
    ipv6_preserved = source_ipv6 == output_ipv6 + malformed_ipv6
    if not ipv4_preserved or not ipv6_preserved:
        raise SplitError("IPv4 or IPv6 record accounting mismatch")

    report = {
        "source": str(input_path),
        "source_record_count": source_records,
        "country_record_count": output_records,
        "malformed_record_count": malformed_records,
        "records_accounted_for": output_records + malformed_records,
        "country_counts_sum_matches_source": output_records == source_records,
        "all_source_records_accounted_for": output_records + malformed_records
        == source_records,
        "ipv4": {
            "source": source_ipv4,
            "country_files": output_ipv4,
            "malformed": malformed_ipv4,
            "preserved": ipv4_preserved,
        },
        "ipv6": {
            "source": source_ipv6,
            "country_files": output_ipv6,
            "malformed": malformed_ipv6,
            "preserved": ipv6_preserved,
        },
        "country_counts": country_counts,
        "record_content_and_order_verified": True,
        "malformed_rows_file": REJECTS_NAME if malformed_records else None,
        "malformed_rows_preserved": rejects_count == malformed_records,
        "manifest": MANIFEST_NAME,
    }

    _write_json_exclusive(
        manifest_path,
        {
            "source": str(input_path),
            "countries": manifest_countries,
        },
    )
    if report_path is not None:
        _write_json_exclusive(report_path, report)
    return report


def _write_reject(
    rejects_path: Path,
    created_paths: list,
    rejects_handle,
    line_number: int,
    raw_line: str,
    reason: str,
) -> TextIO:
    if rejects_handle is None:
        rejects_handle = rejects_path.open(
            "x", encoding="utf-8", newline="\n", buffering=64 * 1024
        )
        created_paths.append(rejects_path)
    rejects_handle.write(
        json.dumps(
            {
                "line_number": line_number,
                "reason": reason,
                "raw_line": raw_line,
            },
            ensure_ascii=False,
        )
        + "\n"
    )
    return rejects_handle


def _arguments(argv: Optional[Sequence[str]] = None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None, output: TextIO = sys.stdout) -> int:
    args = _arguments(argv)
    try:
        report = split_dataset(args.input, args.output_dir, args.report)
    except (OSError, UnicodeError, csv.Error, SplitError, ValueError) as error:
        print("Country split failed: {}".format(error), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True), file=output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
