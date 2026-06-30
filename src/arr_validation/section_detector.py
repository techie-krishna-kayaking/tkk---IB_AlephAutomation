from __future__ import annotations

import re
from typing import Iterable

from openpyxl.utils.cell import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from .filter_criteria_parser import FilterCriteriaParser
from .models import AnchorConfig, DetectedSection

_PERIOD_PATTERN = re.compile(r"^(Q[1-4]-\d{2}[A-Z]?)|(\d{4}-\d{2})$", re.IGNORECASE)


class SectionDetector:
    """Detect repeated report sections in a sheet using anchor metadata and table headers."""

    def __init__(self, anchor_config: AnchorConfig, parser: FilterCriteriaParser | None = None) -> None:
        self.anchor_config = anchor_config
        self.criteria_parser = parser or FilterCriteriaParser(
            max_rows=anchor_config.criteria_scan_rows,
            max_blank_rows=anchor_config.max_consecutive_blank_rows,
        )

    @staticmethod
    def _normalize(value: object) -> str:
        return str(value).strip().casefold()

    def _is_anchor(self, value: object) -> bool:
        if value is None:
            return False
        text = self._normalize(value)
        return any(keyword.casefold() in text for keyword in self.anchor_config.keywords)

    def _find_anchor_cells(self, sheet: Worksheet) -> Iterable[tuple[int, int]]:
        for row in range(1, sheet.max_row + 1):
            for col in range(1, sheet.max_column + 1):
                if self._is_anchor(sheet.cell(row=row, column=col).value):
                    yield row, col

    def _find_table_header_row(self, sheet: Worksheet, anchor_row: int, anchor_col: int) -> int | None:
        start_row = anchor_row + 1
        end_row = min(sheet.max_row, anchor_row + self.anchor_config.table_search_rows)

        for row in range(start_row, end_row + 1):
            period_hits = 0
            for col in range(max(1, anchor_col - 2), min(sheet.max_column, anchor_col + 80) + 1):
                cell_value = sheet.cell(row=row, column=col).value
                if cell_value is None:
                    continue
                if _PERIOD_PATTERN.match(str(cell_value).strip()):
                    period_hits += 1
            if period_hits >= self.anchor_config.min_period_columns:
                return row
        return None

    def _estimate_table_end(self, sheet: Worksheet, table_start: int, metric_col: int) -> int:
        blank_streak = 0
        current = table_start
        while current <= sheet.max_row:
            metric_value = sheet.cell(row=current, column=metric_col).value
            if metric_value is None or str(metric_value).strip() == "":
                blank_streak += 1
                if blank_streak >= self.anchor_config.max_consecutive_blank_rows:
                    return current - blank_streak
            else:
                blank_streak = 0
            current += 1
        return sheet.max_row

    def detect_sections(self, sheet: Worksheet) -> list[DetectedSection]:
        """Detect all report sections anchored by configured keywords in a sheet."""
        sections: list[DetectedSection] = []
        for index, (anchor_row, anchor_col) in enumerate(self._find_anchor_cells(sheet), start=1):
            parsed = self.criteria_parser.parse(sheet, anchor_row, anchor_col)
            header_row = self._find_table_header_row(sheet, anchor_row, anchor_col)
            table_start = header_row + 1 if header_row else None
            table_end = (
                self._estimate_table_end(sheet, table_start, anchor_col)
                if table_start is not None
                else None
            )

            section_id = f"{sheet.title}:{get_column_letter(anchor_col)}{anchor_row}:{index}"
            sections.append(
                DetectedSection(
                    section_id=section_id,
                    sheet_name=sheet.title,
                    anchor_cell=f"{get_column_letter(anchor_col)}{anchor_row}",
                    anchor_row=anchor_row,
                    anchor_col=anchor_col,
                    filter_criteria=parsed.filters,
                    table_header_row=header_row,
                    table_start_row=table_start,
                    table_end_row=table_end,
                )
            )
        return sections
