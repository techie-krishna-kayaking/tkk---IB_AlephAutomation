from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from .models import DetectedSection, ExcelConfig
from .section_detector import SectionDetector


class ExcelWorkbookClient:
    """Workbook reader for section discovery and extraction preparation."""

    def __init__(self, excel_config: ExcelConfig, repo_root: Path) -> None:
        self.config = excel_config
        self.repo_root = repo_root

    def discover_sections(self) -> list[DetectedSection]:
        """Open workbook and return detected sections from eligible sheets."""
        workbook_path = self.config.workbook_path(self.repo_root)
        if not workbook_path.exists():
            raise FileNotFoundError(f"Workbook not found: {workbook_path}")

        workbook = load_workbook(workbook_path, data_only=False, read_only=True)
        detector = SectionDetector(self.config.anchor)

        allowed = {
            name.casefold() for name in self.config.sheet_name_allowlist
        } or {name.casefold() for name in workbook.sheetnames}

        sections: list[DetectedSection] = []
        for sheet_name in workbook.sheetnames:
            if sheet_name.casefold() not in allowed:
                continue
            sheet = workbook[sheet_name]
            sections.extend(detector.detect_sections(sheet))
        workbook.close()
        return sections
