from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .models import (
    AnchorConfig,
    ExcelConfig,
    FrameworkConfig,
    NormalizationRules,
    ReportSettings,
    Scenario,
    SectionMatchingRule,
    SheetRoutingRule,
    TableauConfig,
    ToleranceRules,
)


class ConfigError(ValueError):
    """Raised for invalid framework configuration payloads."""


def _as_list_str(value: Any, field_name: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ConfigError(f"Expected '{field_name}' to be a list of strings")
    return value


def _sheet_routing_rules(payload: list[dict[str, Any]]) -> list[SheetRoutingRule]:
    rules: list[SheetRoutingRule] = []
    for item in payload:
        when = item.get("when", {})
        if not isinstance(when, dict):
            raise ConfigError("sheet routing rule 'when' must be a dictionary")
        normalized_when: dict[str, list[str]] = {}
        for key, raw_values in when.items():
            if isinstance(raw_values, str):
                normalized_when[key] = [raw_values]
            elif isinstance(raw_values, list) and all(isinstance(v, str) for v in raw_values):
                normalized_when[key] = raw_values
            else:
                raise ConfigError(
                    f"sheet routing rule values for '{key}' must be str or list[str]"
                )

        rules.append(
            SheetRoutingRule(
                name=item["name"],
                target_sheet=item["target_sheet"],
                when=normalized_when,
                priority=int(item.get("priority", 100)),
            )
        )
    return rules


def load_framework_config(config_path: str | Path) -> FrameworkConfig:
    """Load, validate, and parse framework configuration YAML."""
    path = Path(config_path)
    with path.open("r", encoding="utf-8") as file_handle:
        payload = yaml.safe_load(file_handle)

    if not isinstance(payload, dict):
        raise ConfigError("Config root must be a mapping")

    tableau_raw = payload.get("tableau", {})
    excel_raw = payload.get("excel", {})
    tolerance_raw = payload.get("tolerance", {})
    normalization_raw = payload.get("normalization", {})
    report_raw = payload.get("report", {})

    if "dashboard_url" not in tableau_raw:
        raise ConfigError("tableau.dashboard_url is required")
    if "workbook_relative_path" not in excel_raw:
        raise ConfigError("excel.workbook_relative_path is required")

    anchor_raw = excel_raw.get("anchor", {})
    anchor = AnchorConfig(
        keywords=_as_list_str(anchor_raw.get("keywords"), "excel.anchor.keywords")
        or ["filter criteria"],
        criteria_scan_rows=int(anchor_raw.get("criteria_scan_rows", 20)),
        table_search_rows=int(anchor_raw.get("table_search_rows", 80)),
        max_consecutive_blank_rows=int(anchor_raw.get("max_consecutive_blank_rows", 3)),
        min_period_columns=int(anchor_raw.get("min_period_columns", 2)),
    )

    section_matching_raw = excel_raw.get("section_matching", {})
    section_matching = SectionMatchingRule(
        required_dimensions=_as_list_str(
            section_matching_raw.get("required_dimensions"),
            "excel.section_matching.required_dimensions",
        ),
        optional_dimensions=_as_list_str(
            section_matching_raw.get("optional_dimensions"),
            "excel.section_matching.optional_dimensions",
        ),
        synonyms=section_matching_raw.get("synonyms", {}),
    )

    routing_payload = excel_raw.get("sheet_routing_rules", [])
    if routing_payload and not isinstance(routing_payload, list):
        raise ConfigError("excel.sheet_routing_rules must be a list")

    excel = ExcelConfig(
        workbook_relative_path=excel_raw["workbook_relative_path"],
        sheet_name_allowlist=_as_list_str(
            excel_raw.get("sheet_name_allowlist"), "excel.sheet_name_allowlist"
        ),
        anchor=anchor,
        sheet_routing_rules=_sheet_routing_rules(routing_payload),
        section_matching=section_matching,
    )

    tableau = TableauConfig(
        dashboard_url=tableau_raw["dashboard_url"],
        selectors_profile=str(tableau_raw.get("selectors_profile", "default")),
        extraction_preference=_as_list_str(
            tableau_raw.get("extraction_preference"), "tableau.extraction_preference"
        )
        or ["download_crosstab", "tableau_api", "ui_table"],
        timeout_ms=int(tableau_raw.get("timeout_ms", 60000)),
    )

    tolerance = ToleranceRules(
        absolute=float(tolerance_raw.get("absolute", 0.0)),
        relative=float(tolerance_raw.get("relative", 0.0)),
        null_equals_zero=bool(tolerance_raw.get("null_equals_zero", False)),
    )

    normalization = NormalizationRules(
        casefold_labels=bool(normalization_raw.get("casefold_labels", True)),
        trim_whitespace=bool(normalization_raw.get("trim_whitespace", True)),
        collapse_internal_whitespace=bool(
            normalization_raw.get("collapse_internal_whitespace", True)
        ),
        label_aliases=dict(normalization_raw.get("label_aliases", {})),
    )

    report = ReportSettings(
        output_dir=str(report_raw.get("output_dir", "reports")),
        write_csv=bool(report_raw.get("write_csv", True)),
        write_markdown=bool(report_raw.get("write_markdown", True)),
    )

    scenario_payload = payload.get("scenarios", [])
    if scenario_payload and not isinstance(scenario_payload, list):
        raise ConfigError("scenarios must be a list")
    scenarios = [
        Scenario(name=item["name"], filters=dict(item.get("filters", {})))
        for item in scenario_payload
    ]

    return FrameworkConfig(
        tableau=tableau,
        excel=excel,
        tolerance=tolerance,
        normalization=normalization,
        report=report,
        scenarios=scenarios,
    )
