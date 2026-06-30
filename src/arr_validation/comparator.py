from __future__ import annotations

from dataclasses import dataclass
from math import isclose

from .models import CanonicalRecord, ToleranceRules


@dataclass(frozen=True)
class ComparisonRow:
    """Side-by-side comparison row for Tableau and Excel values."""

    metric_name: str
    period: str
    filter_key: str
    tableau_value: float | None
    excel_value: float | None
    status: str
    reason: str


def _filters_key(filters: dict[str, object]) -> str:
    if not filters:
        return ""
    parts = [f"{k}={filters[k]}" for k in sorted(filters.keys())]
    return "|".join(parts)


def _index_records(records: list[CanonicalRecord]) -> dict[tuple[str, str, str], CanonicalRecord]:
    index: dict[tuple[str, str, str], CanonicalRecord] = {}
    for record in records:
        key = (record.metric_name.strip().casefold(), record.period.strip().casefold(), _filters_key(record.filters))
        index[key] = record
    return index


def _status_for_values(
    tableau_value: float | None,
    excel_value: float | None,
    tolerance: ToleranceRules,
) -> tuple[str, str]:
    if tableau_value is None and excel_value is None:
        return "match", "both_missing"

    if tableau_value is None or excel_value is None:
        if tolerance.null_equals_zero and ((tableau_value in (None, 0.0)) and (excel_value in (None, 0.0))):
            return "match", "null_equals_zero"
        return "mismatch", "missing_on_one_side"

    if isclose(tableau_value, excel_value, rel_tol=tolerance.relative, abs_tol=tolerance.absolute):
        return "match", "within_tolerance"
    return "mismatch", "value_difference"


def compare_canonical_records(
    tableau_records: list[CanonicalRecord],
    excel_records: list[CanonicalRecord],
    tolerance: ToleranceRules,
) -> list[ComparisonRow]:
    """Compare canonical records and return side-by-side rows with status."""
    t_index = _index_records(tableau_records)
    e_index = _index_records(excel_records)
    keys = sorted(set(t_index.keys()) | set(e_index.keys()))

    output: list[ComparisonRow] = []
    for metric_key, period_key, filter_key in keys:
        t_row = t_index.get((metric_key, period_key, filter_key))
        e_row = e_index.get((metric_key, period_key, filter_key))

        t_val = t_row.value if t_row else None
        e_val = e_row.value if e_row else None
        status, reason = _status_for_values(t_val, e_val, tolerance)

        output.append(
            ComparisonRow(
                metric_name=t_row.metric_name if t_row else e_row.metric_name,
                period=t_row.period if t_row else e_row.period,
                filter_key=filter_key,
                tableau_value=t_val,
                excel_value=e_val,
                status=status,
                reason=reason,
            )
        )
    return output
