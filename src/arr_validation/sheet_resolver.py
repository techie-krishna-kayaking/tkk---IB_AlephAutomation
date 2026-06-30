from __future__ import annotations

from dataclasses import dataclass

from .models import SheetRoutingRule


@dataclass(frozen=True)
class SheetResolutionResult:
    """Result of mapping requested filters to an Excel sheet."""

    sheet_name: str
    rule_name: str
    score: int


class SheetResolver:
    """Resolve workbook sheet from high-level filters using ordered routing rules."""

    def __init__(self, rules: list[SheetRoutingRule]) -> None:
        self._rules = sorted(rules, key=lambda rule: rule.priority)

    @staticmethod
    def _normalize(value: object) -> str:
        return str(value).strip().casefold()

    def _rule_match_score(self, rule: SheetRoutingRule, filters: dict[str, object]) -> int:
        score = 0
        for key, expected_values in rule.when.items():
            if key not in filters:
                return -1

            actual_value = self._normalize(filters[key])
            normalized_expected = {self._normalize(item) for item in expected_values}
            if actual_value not in normalized_expected:
                return -1
            score += 1
        return score

    def resolve(self, filters: dict[str, object]) -> SheetResolutionResult:
        """Return the best-matching sheet for the given filters."""
        matches: list[SheetResolutionResult] = []
        for rule in self._rules:
            score = self._rule_match_score(rule, filters)
            if score >= 0:
                matches.append(
                    SheetResolutionResult(
                        sheet_name=rule.target_sheet,
                        rule_name=rule.name,
                        score=score,
                    )
                )

        if not matches:
            known_keys = sorted({key for rule in self._rules for key in rule.when.keys()})
            raise LookupError(
                "No sheet routing rule matched filters. "
                f"Provided keys: {sorted(filters.keys())}. Known keys: {known_keys}"
            )

        matches.sort(key=lambda item: item.score, reverse=True)
        return matches[0]
