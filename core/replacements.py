"""Rank distinct replacement texts and keep the source of each recommendation."""
from dataclasses import dataclass

import pandas as pd

from core.extract import PipeSpec, extract_pipe_group, extract_spec
from core.normalize import normalize
from core.tfidf_search import TfidfSearcher


@dataclass(frozen=True)
class Replacement:
    source: str
    name: str
    score: float
    comparison: dict[str, bool | None]


@dataclass(frozen=True)
class ReplacementResponse:
    query_spec: PipeSpec
    results: list[Replacement]


class ReplacementIndex:
    def __init__(self, catalog: pd.DataFrame):
        pairs = {(row.name, variant) for row in catalog.itertuples() for variant in row.replacements if variant}
        self.pairs = sorted(pairs)
        names = sorted({text for pair in pairs for text in pair})
        self.specs = {text: extract_spec(text) for text in names}
        self.groups = {text: extract_pipe_group(text) for text in names}
        self.searcher = TfidfSearcher(names) if names else None

    def search(self, query: str, k: int = 3, *, checked: bool = True) -> ReplacementResponse:
        spec = extract_spec(query)
        results = ReplacementResponse(spec, [])
        known = spec.known_fields()
        group = extract_pipe_group(query)
        if not self.searcher or k < 1:
            return results
        if checked and not any(field in known for field in ("diameter", "wall_thickness", "steel_grade")):
            return results

        scores = {hit.name: hit.score for hit in self.searcher.search(query, len(self.specs))}
        unique = {}
        for source, name in self.pairs:
            comparison = spec.compare(self.specs[name])
            if checked and False in comparison.values():
                continue
            score = max(scores[source], scores[name])
            if checked and spec.mismatches(self.specs[source]):
                if not all(comparison[field] is True for field in known):
                    continue
                score = scores[name]
            if checked and score < 0.22:
                continue
            matches = sum(value is True for value in comparison.values()) if checked else 0
            group_match = checked and group is not None and group == self.groups[source]
            key = (-matches, -group_match, -score, -scores[name], -scores[source], name, source)
            identity = normalize(name)
            if identity not in unique or key < unique[identity][0]:
                unique[identity] = key, Replacement(source, name, score, comparison)
        return ReplacementResponse(spec, [item for _, item in sorted(unique.values(), key=lambda pair: pair[0])[:k]])
