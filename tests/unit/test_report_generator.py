from pathlib import Path

from arr_validation.comparator import ComparisonRow
from arr_validation.report_generator import generate_html_report


def test_generate_html_report_marks_mismatch(tmp_path: Path) -> None:
    output = tmp_path / "report.html"
    rows = [
        ComparisonRow(
            metric_name="EoP ARR",
            period="Q1-24A",
            filter_key="sales_designation_new=Enterprise|fpc=Term Software",
            tableau_value=121.5,
            excel_value=120.0,
            status="mismatch",
            reason="value_difference",
        )
    ]

    generated = generate_html_report(rows=rows, scenario="enterprise_term_software", output_path=output)
    html = generated.read_text(encoding="utf-8")

    assert generated.exists()
    assert "ARR (Tableau)" in html
    assert "ARR (Excel)" in html
    assert "class=\"mismatch\"" in html
    assert "Mismatches: 1" in html
