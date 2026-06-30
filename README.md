# ARR Schedule Tableau vs Excel Validation Framework

This repository contains a production-oriented starter framework to validate ARR schedule outputs between Tableau and Excel using a metadata-driven two-step resolution model:

1. Sheet resolver: map high-level filter intent (for example `sales_designation_new`) to workbook sheet.
2. Section resolver: within the selected sheet, detect and match a repeated report section using nearby `Filter Criteria` metadata.

## 1) Architecture Overview

- `config_loader`: Loads and validates YAML configuration.
- `sheet_resolver`: Applies routing rules from Tableau filter context to target sheet.
- `excel_workbook_client`: Opens workbook safely and discovers repeated sections.
- `section_detector`: Finds section anchors and table bounds.
- `filter_criteria_parser`: Parses key/value metadata near each anchor.
- `section_resolver`: Chooses best section match from parsed criteria.
- `models`: Shared typed dataclasses for config and domain entities.

Planned in next iteration:
- `tableau_client`: Playwright-driven filter application and extraction.
- `metric_table_extractor`: Convert section table into canonical rows.
- `normalizer` and `comparator`: Normalize and compare with tolerance.
- `report_generator`: CSV and markdown/HTML outputs.
- `cli_runner`: Scenario-driven CLI execution.

## 2) Repository Structure

```text
.
├── configs/
│   └── arr_schedule.yaml
├── example_excel/
│   └── LRP ARR Schedule Automation_Aleph (Formula Setup) (Prod) 2.xlsx
├── example_images/
├── examples/
├── reports/
├── src/
│   └── arr_validation/
│       ├── __init__.py
│       ├── config_loader.py
│       ├── excel_workbook_client.py
│       ├── filter_criteria_parser.py
│       ├── models.py
│       ├── section_detector.py
│       ├── section_resolver.py
│       └── sheet_resolver.py
└── tests/
    ├── integration/
    └── unit/
        ├── test_config_loader.py
        ├── test_section_detector_and_resolver.py
        └── test_sheet_resolver.py
```

## 3) Config Schema

See `configs/arr_schedule.yaml` for full sample using your concrete inputs:
- Tableau URL: `https://prod-useast-b.online.tableau.com/#/site/infoblox/views/SaaSARRMetrics/1_1ARRSchedulesinc_LateRenewals?:iid=1`
- Excel path: `example_excel/LRP ARR Schedule Automation_Aleph (Formula Setup) (Prod) 2.xlsx`

Top-level schema:

- `tableau`
  - `dashboard_url`
  - `selectors_profile`
  - `extraction_preference`
  - `timeout_ms`
- `excel`
  - `workbook_relative_path`
  - `sheet_name_allowlist`
  - `anchor`
  - `sheet_routing_rules`
  - `section_matching`
- `tolerance`
- `normalization`
- `report`
- `scenarios`

## 4) Starter Components Included

- Core models (`src/arr_validation/models.py`)
- Excel section parser (`src/arr_validation/filter_criteria_parser.py`)
- Sheet resolver (`src/arr_validation/sheet_resolver.py`)
- Section resolver (`src/arr_validation/section_resolver.py`)
- Section detector (`src/arr_validation/section_detector.py`)
- Workbook discovery client (`src/arr_validation/excel_workbook_client.py`)

## Assumptions

- Workbook contains repeated sections anchored by text containing `Filter Criteria`.
- Filter metadata appears in nearby rows as either `key: value` or adjacent key/value cells.
- Quarter/month period headers can be inferred with regex and may need pattern extension.
- Tableau selector details are not hardcoded yet and will be isolated in `tableau_client` config in next step.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install pyyaml openpyxl pytest
```

## Run Tests

```bash
pytest -q
```

## Generate Side-by-Side HTML Report

Use canonical CSV exports from Tableau and Excel to create a shareable side-by-side ARR comparison report.

```bash
PYTHONPATH=src .venv/bin/python -m arr_validation.main \
  --config configs/arr_schedule.yaml \
  --scenario enterprise_term_software \
  --tableau-csv examples/tableau_arr_sample.csv \
  --excel-csv examples/excel_arr_sample.csv \
  --output-html reports/arr_comparison_report.html
```

The report is written to `reports/arr_comparison_report.html`.
Rows with differences are highlighted in red.
