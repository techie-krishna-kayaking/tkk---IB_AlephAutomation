from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TableauConfig:
    """Tableau connection and extraction behavior."""

    dashboard_url: str
    selectors_profile: str = "default"
    extraction_preference: list[str] = field(
        default_factory=lambda: ["download_crosstab", "tableau_api", "ui_table"]
    )
    timeout_ms: int = 60000


@dataclass(frozen=True)
class AnchorConfig:
    """Anchor detection settings for report section discovery in Excel sheets."""

    keywords: list[str] = field(default_factory=lambda: ["filter criteria"])
    criteria_scan_rows: int = 20
    table_search_rows: int = 80
    max_consecutive_blank_rows: int = 3
    min_period_columns: int = 2


@dataclass(frozen=True)
class SheetRoutingRule:
    """Maps high-level filter intent to a target Excel sheet name."""

    name: str
    target_sheet: str
    when: dict[str, list[str]]
    priority: int = 100


@dataclass(frozen=True)
class SectionMatchingRule:
    """Controls matching behavior between requested filters and section metadata."""

    required_dimensions: list[str] = field(default_factory=list)
    optional_dimensions: list[str] = field(default_factory=list)
    synonyms: dict[str, dict[str, list[str]]] = field(default_factory=dict)


@dataclass(frozen=True)
class ExcelConfig:
    """Excel workbook-specific settings and routing metadata."""

    workbook_relative_path: str
    sheet_name_allowlist: list[str] = field(default_factory=list)
    anchor: AnchorConfig = field(default_factory=AnchorConfig)
    sheet_routing_rules: list[SheetRoutingRule] = field(default_factory=list)
    section_matching: SectionMatchingRule = field(default_factory=SectionMatchingRule)

    def workbook_path(self, repo_root: Path) -> Path:
        """Resolve workbook path relative to repo root."""
        return (repo_root / self.workbook_relative_path).resolve()


@dataclass(frozen=True)
class ToleranceRules:
    """Numeric comparison tolerances."""

    absolute: float = 0.0
    relative: float = 0.0
    null_equals_zero: bool = False


@dataclass(frozen=True)
class NormalizationRules:
    """Normalization behavior before comparison."""

    casefold_labels: bool = True
    trim_whitespace: bool = True
    collapse_internal_whitespace: bool = True
    label_aliases: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ReportSettings:
    """Controls report output formats and locations."""

    output_dir: str = "reports"
    write_csv: bool = True
    write_markdown: bool = True


@dataclass(frozen=True)
class Scenario:
    """A single validation run profile with concrete filter values."""

    name: str
    filters: dict[str, Any]


@dataclass(frozen=True)
class FrameworkConfig:
    """Root configuration object for the ARR validation framework."""

    tableau: TableauConfig
    excel: ExcelConfig
    tolerance: ToleranceRules = field(default_factory=ToleranceRules)
    normalization: NormalizationRules = field(default_factory=NormalizationRules)
    report: ReportSettings = field(default_factory=ReportSettings)
    scenarios: list[Scenario] = field(default_factory=list)


@dataclass(frozen=True)
class DetectedSection:
    """A discovered report section within a workbook sheet."""

    section_id: str
    sheet_name: str
    anchor_cell: str
    anchor_row: int
    anchor_col: int
    filter_criteria: dict[str, str]
    table_header_row: int | None = None
    table_start_row: int | None = None
    table_end_row: int | None = None


@dataclass(frozen=True)
class CanonicalRecord:
    """Canonical metric row used for cross-source comparisons."""

    source: str
    sheet_name: str | None
    section_id: str | None
    metric_group: str | None
    metric_name: str
    period: str
    filters: dict[str, Any]
    value: float | None
