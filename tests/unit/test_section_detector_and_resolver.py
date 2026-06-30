from pathlib import Path

from openpyxl import Workbook

from arr_validation.filter_criteria_parser import FilterCriteriaParser
from arr_validation.models import AnchorConfig, DetectedSection, SectionMatchingRule
from arr_validation.section_detector import SectionDetector
from arr_validation.section_resolver import SectionResolver


def test_section_detector_and_resolver(tmp_path: Path) -> None:
    workbook_path = tmp_path / "sample.xlsx"

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Enterprise"

    # Anchor block
    sheet["E10"] = "Filter Criteria"
    sheet["E11"] = "FPC"
    sheet["F11"] = "Term Software"
    sheet["E12"] = "Product Group"
    sheet["F12"] = "Security"

    # Table header and rows
    sheet["E16"] = "Metric"
    sheet["F16"] = "Q1-24A"
    sheet["G16"] = "Q2-24A"
    sheet["E17"] = "BoP ARR"
    sheet["F17"] = 100
    sheet["G17"] = 110
    sheet["E18"] = "EoP ARR"
    sheet["F18"] = 115
    sheet["G18"] = 130

    workbook.save(workbook_path)

    parser = FilterCriteriaParser(max_rows=10)
    detector = SectionDetector(anchor_config=AnchorConfig(keywords=["Filter Criteria"]), parser=parser)

    loaded = Workbook()
    # Build a temporary in-memory equivalent for simple parsing checks.
    loaded_sheet = loaded.active
    loaded_sheet.title = "Enterprise"
    for row in sheet.iter_rows(min_row=1, max_row=25, min_col=1, max_col=10, values_only=True):
        loaded_sheet.append(list(row))

    sections = detector.detect_sections(loaded_sheet)
    assert len(sections) == 1

    section = sections[0]
    assert section.filter_criteria.get("fpc") == "Term Software"
    assert section.table_header_row is not None

    resolver = SectionResolver(
        SectionMatchingRule(
            required_dimensions=["fpc"],
            optional_dimensions=["product_group"],
            synonyms={
                "fpc": {
                    "term software": ["term sw"],
                }
            },
        )
    )

    result = resolver.resolve(
        sections=sections,
        requested_filters={"fpc": "Term Software", "product_group": "Security"},
    )

    assert isinstance(result.section, DetectedSection)
    assert result.section.sheet_name == "Enterprise"
    assert result.score >= 2
