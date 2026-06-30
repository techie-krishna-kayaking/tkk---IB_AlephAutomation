from __future__ import annotations

from dataclasses import dataclass

from .models import DetectedSection, SectionMatchingRule


@dataclass(frozen=True)
class SectionResolutionResult:
    """Result of matching requested filters to a detected section."""

    section: DetectedSection
    score: int
    matched_dimensions: list[str]
    missing_required_dimensions: list[str]


class SectionResolver:
    """Resolve the best matching section within a sheet using parsed filter metadata."""

    def __init__(self, rule: SectionMatchingRule) -> None:
        self.rule = rule

    @staticmethod
    def _normalize(value: object) -> str:
        return str(value).strip().casefold()

    def _expand_synonyms(self, dimension: str, requested: str) -> set[str]:
        normalized_dimension = self._normalize(dimension)
        synonyms_by_dim = self.rule.synonyms.get(normalized_dimension, {})
        normalized_requested = self._normalize(requested)
        expanded = {normalized_requested}
        expanded.update(self._normalize(item) for item in synonyms_by_dim.get(normalized_requested, []))
        return expanded

    def _score_section(
        self,
        section: DetectedSection,
        requested_filters: dict[str, object],
    ) -> SectionResolutionResult:
        criteria = {self._normalize(k): self._normalize(v) for k, v in section.filter_criteria.items()}
        score = 0
        matched: list[str] = []
        missing_required: list[str] = []

        dimensions = set(self.rule.required_dimensions) | set(self.rule.optional_dimensions)
        for dimension in dimensions:
            normalized_dimension = self._normalize(dimension)
            if normalized_dimension not in requested_filters:
                if dimension in self.rule.required_dimensions:
                    missing_required.append(dimension)
                continue

            requested_value = str(requested_filters[normalized_dimension])
            accepted_values = self._expand_synonyms(normalized_dimension, requested_value)
            actual_value = criteria.get(normalized_dimension)
            if actual_value and actual_value in accepted_values:
                score += 2 if dimension in self.rule.required_dimensions else 1
                matched.append(dimension)
            elif dimension in self.rule.required_dimensions:
                missing_required.append(dimension)

        return SectionResolutionResult(
            section=section,
            score=score,
            matched_dimensions=matched,
            missing_required_dimensions=missing_required,
        )

    def resolve(
        self,
        sections: list[DetectedSection],
        requested_filters: dict[str, object],
    ) -> SectionResolutionResult:
        """Pick the highest-confidence section match for requested filters."""
        normalized_requested = {
            self._normalize(key): value for key, value in requested_filters.items()
        }
        candidates = [
            self._score_section(section, normalized_requested) for section in sections
        ]
        candidates = [candidate for candidate in candidates if not candidate.missing_required_dimensions]

        if not candidates:
            raise LookupError("No section matched all required dimensions")

        candidates.sort(key=lambda item: item.score, reverse=True)
        return candidates[0]
