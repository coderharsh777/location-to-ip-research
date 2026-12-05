"""Bounded-memory validation for the headerless DB-IP City Lite CSV format."""

from __future__ import annotations

import argparse
import csv
import ipaddress
import json
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable, Optional, Sequence, TextIO


FIELD_NAMES = (
    "ip_start",
    "ip_end",
    "continent",
    "country",
    "region",
    "city",
    "lat",
    "lon",
)

ISO_3166_ALPHA2 = frozenset(
    """
    AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ
    BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR
    CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR
    GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU
    ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ
    LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ
    MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF
    PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI
    SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR
    TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW
    """.split()
)

SPECIAL_COUNTRY_CODES = frozenset({"A1", "A2", "AP", "EU", "O1", "XK", "UK"})
UNKNOWN_COUNTRY_CODES = frozenset({"ZZ"})
COUNTRY_CODE_PATTERN = re.compile(r"^[A-Z]{2}$")


@dataclass
class ValidationReport:
    source: str
    records_read: int = 0
    valid_records: int = 0
    malformed_rows: int = 0
    ipv4_records: int = 0
    ipv6_records: int = 0
    invalid_ip_addresses: int = 0
    mixed_address_families: int = 0
    reversed_ranges: int = 0
    invalid_coordinates: int = 0
    missing_coordinates: int = 0
    missing_geographic_values: Counter = field(default_factory=Counter)
    unknown_country_codes: Counter = field(default_factory=Counter)
    duplicate_ranges: int = 0
    overlapping_ranges: int = 0
    out_of_order_ranges: int = 0
    range_overlap_check_complete: bool = True
    sample_limit: Optional[int] = None
    reached_end_of_file: bool = False

    def as_dict(self) -> dict:
        result = asdict(self)
        result["missing_geographic_values"] = dict(
            sorted(self.missing_geographic_values.items())
        )
        result["unknown_country_codes"] = dict(
            sorted(self.unknown_country_codes.items())
        )
        result["full_file_read"] = self.reached_end_of_file
        result["full_dataset_integrity_claimed"] = False
        return result


class RowValidator:
    """Accumulate validation counts without retaining input rows."""

    def __init__(self, source: str, sample_limit: Optional[int] = None) -> None:
        if sample_limit is not None and sample_limit < 1:
            raise ValueError("sample_limit must be greater than zero")
        self.report = ValidationReport(source=source, sample_limit=sample_limit)
        self._previous_ranges = {}
        self._maximum_endpoints = {}
        self._ordered_families = {}

    def add_row(self, row: Sequence[str]) -> None:
        self.report.records_read += 1
        if len(row) != len(FIELD_NAMES):
            self.report.malformed_rows += 1
            return

        values = dict(zip(FIELD_NAMES, row))
        record_is_valid = True
        start = end = None
        family = None

        try:
            start = ipaddress.ip_address(values["ip_start"].strip())
            end = ipaddress.ip_address(values["ip_end"].strip())
        except ValueError:
            self.report.invalid_ip_addresses += 1
            record_is_valid = False
        else:
            if start.version != end.version:
                self.report.mixed_address_families += 1
                record_is_valid = False
            elif int(start) > int(end):
                self.report.reversed_ranges += 1
                record_is_valid = False
            else:
                family = start.version
                if family == 4:
                    self.report.ipv4_records += 1
                else:
                    self.report.ipv6_records += 1
                self._check_range_order(family, int(start), int(end))

        for field_name in ("continent", "country", "region", "city"):
            if not values[field_name].strip():
                self.report.missing_geographic_values[field_name] += 1

        country = values["country"].strip().upper()
        if country:
            if (
                country in UNKNOWN_COUNTRY_CODES
                or not COUNTRY_CODE_PATTERN.fullmatch(country)
                or (
                    country not in ISO_3166_ALPHA2
                    and country not in SPECIAL_COUNTRY_CODES
                )
            ):
                self.report.unknown_country_codes[country] += 1

        latitude = self._parse_coordinate(values["lat"], -90.0, 90.0)
        longitude = self._parse_coordinate(values["lon"], -180.0, 180.0)
        if latitude is None or longitude is None:
            if not values["lat"].strip() or not values["lon"].strip():
                self.report.missing_coordinates += 1
            if (
                values["lat"].strip()
                and latitude is None
                or values["lon"].strip()
                and longitude is None
            ):
                self.report.invalid_coordinates += 1
                record_is_valid = False

        if record_is_valid:
            self.report.valid_records += 1
        else:
            self.report.malformed_rows += 1

    def _check_range_order(self, family: int, start: int, end: int) -> None:
        previous = self._previous_ranges.get(family)
        if previous is not None:
            previous_start, previous_end = previous
            if start < previous_start:
                self.report.out_of_order_ranges += 1
                self.report.range_overlap_check_complete = False
                self._ordered_families[family] = False
            elif start == previous_start and end == previous_end:
                self.report.duplicate_ranges += 1
            if self._ordered_families.get(family, True):
                maximum_endpoint = self._maximum_endpoints[family]
                if start <= maximum_endpoint:
                    self.report.overlapping_ranges += 1
                self._maximum_endpoints[family] = max(maximum_endpoint, end)
        else:
            self._maximum_endpoints[family] = end
            self._ordered_families[family] = True
        self._previous_ranges[family] = (start, end)

    @staticmethod
    def _parse_coordinate(value: str, minimum: float, maximum: float):
        if not value.strip():
            return None
        try:
            coordinate = float(value)
        except ValueError:
            return None
        if not minimum <= coordinate <= maximum:
            return None
        return coordinate


def validate_rows(
    rows: Iterable[Sequence[str]],
    source: str,
    sample_limit: Optional[int] = None,
) -> ValidationReport:
    validator = RowValidator(source=source, sample_limit=sample_limit)
    for row in rows:
        if sample_limit is not None and validator.report.records_read >= sample_limit:
            break
        validator.add_row(row)
    validator.report.reached_end_of_file = sample_limit is None or (
        validator.report.records_read < sample_limit
    )
    return validator.report


def validate_csv(path: Path, sample_limit: Optional[int] = None) -> ValidationReport:
    path = Path(path)
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        report = validate_rows(
            csv.reader(source, strict=True),
            source=str(path),
            sample_limit=sample_limit,
        )
    return report


def _arguments(argv: Optional[Sequence[str]] = None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Headerless CSV file to validate")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument(
        "--sample-limit",
        type=int,
        default=100_000,
        help="Maximum CSV records to read (default: 100000)",
    )
    scope.add_argument(
        "--full",
        action="store_true",
        help="Read through end of file; this performs a full sequential scan",
    )
    args = parser.parse_args(argv)
    if args.sample_limit is not None and args.sample_limit < 1:
        parser.error("--sample-limit must be greater than zero")
    return args


def main(argv: Optional[Sequence[str]] = None, output: TextIO = sys.stdout) -> int:
    args = _arguments(argv)
    limit = None if args.full else args.sample_limit
    try:
        report = validate_csv(args.input, sample_limit=limit)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        print(f"Validation failed: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report.as_dict(), indent=2), file=output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
