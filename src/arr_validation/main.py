from __future__ import annotations

import argparse
import csv
from pathlib import Path

from .comparator import compare_canonical_records
from .config_loader import load_framework_config
from .models import CanonicalRecord
from .report_generator import generate_html_report


def _parse_filters(raw: str) -> dict[str, str]:
    if not raw:
        return {}
    result: dict[str, str] = {}
    for pair in raw.split("|"):
        if "=" in pair:
            key, value = pair.split("=", 1)
            result[key.strip()] = value.strip()
    return result


def _load_canonical_csv(path: Path, source_name: str) -> list[CanonicalRecord]:
    rows: list[CanonicalRecord] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            raw_value = row.get("value", "")
            rows.append(
                CanonicalRecord(
                    source=source_name,
                    sheet_name=row.get("sheet_name") or None,
                    section_id=row.get("section_id") or None,
                    metric_group=row.get("metric_group") or None,
                    metric_name=row["metric_name"],
                    period=row["period"],
                    filters=_parse_filters(row.get("filters", "")),
                    value=float(raw_value) if raw_value not in ("", None) else None,
                )
            )
    return rows


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate ARR Tableau vs Excel HTML comparison report")
    parser.add_argument("--config", required=True, help="Path to framework YAML config")
    parser.add_argument("--scenario", required=True, help="Scenario name for report title")
    parser.add_argument("--tableau-csv", required=True, help="Canonical Tableau CSV path")
    parser.add_argument("--excel-csv", required=True, help="Canonical Excel CSV path")
    parser.add_argument(
        "--output-html",
        default="reports/arr_comparison_report.html",
        help="Output HTML report path",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    config = load_framework_config(args.config)

    tableau_records = _load_canonical_csv(Path(args.tableau_csv), source_name="tableau")
    excel_records = _load_canonical_csv(Path(args.excel_csv), source_name="excel")

    rows = compare_canonical_records(tableau_records, excel_records, config.tolerance)
    output_path = generate_html_report(rows, args.scenario, args.output_html)

    mismatches = sum(1 for row in rows if row.status != "match")
    print(f"Generated HTML report: {output_path}")
    print(f"Rows: {len(rows)}, mismatches: {mismatches}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
