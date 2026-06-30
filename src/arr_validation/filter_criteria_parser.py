from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from openpyxl.worksheet.worksheet import Worksheet


@dataclass(frozen=True)
class ParsedFilterCriteria:
    """Filter key-value metadata parsed from a section's criteria area."""

    filters: dict[str, str]


class FilterCriteriaParser:
    """Parse a 'Filter Criteria' metadata block near an anchor cell."""

    def __init__(self, max_rows: int = 20, max_blank_rows: int = 3) -> None:
        self.max_rows = max_rows
        self.max_blank_rows = max_blank_rows

    @staticmethod
    def _clean(raw: object) -> str:
        return str(raw).strip()

    @staticmethod
    def _normalize_key(raw_key: str) -> str:
        return raw_key.strip().casefold().replace(" ", "_")

    def _iter_candidate_rows(
        self,
        sheet: Worksheet,
        anchor_row: int,
        anchor_col: int,
    ) -> Iterable[tuple[int, list[str]]]:
        start_row = anchor_row + 1
        end_row = anchor_row + self.max_rows
        for row in range(start_row, end_row + 1):
            # Nearby columns tend to store key/value labels around Filter Criteria anchors.
            values: list[str] = []
            for col in range(max(1, anchor_col - 1), anchor_col + 5):
                val = sheet.cell(row=row, column=col).value
                values.append(self._clean(val) if val is not None else "")
            yield row, values

    def parse(
        self,
        sheet: Worksheet,
        anchor_row: int,
        anchor_col: int,
    ) -> ParsedFilterCriteria:
        """Parse filter criteria key/value data adjacent to a section anchor."""
        criteria: dict[str, str] = {}
        blank_rows = 0

        for _row_index, cells in self._iter_candidate_rows(sheet, anchor_row, anchor_col):
            non_blank_cells = [cell for cell in cells if cell]
            if not non_blank_cells:
                blank_rows += 1
                if blank_rows >= self.max_blank_rows:
                    break
                continue

            blank_rows = 0

            if len(non_blank_cells) == 1 and ":" in non_blank_cells[0]:
                key, value = non_blank_cells[0].split(":", 1)
                criteria[self._normalize_key(key)] = value.strip()
                continue

            if len(non_blank_cells) >= 2:
                key = self._normalize_key(non_blank_cells[0].rstrip(":"))
                value = non_blank_cells[1]
                criteria[key] = value
                continue

        return ParsedFilterCriteria(filters=criteria)
