from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .models import TokenFamily


@dataclass(frozen=True)
class FixedLexeme:
    lexeme: str
    category_code: int
    index: int
    family: TokenFamily


@dataclass(frozen=True)
class LanguageSpec:
    keywords: dict[str, FixedLexeme]
    operators: dict[str, FixedLexeme]
    delimiters: dict[str, FixedLexeme]
    identifier_code: int
    constant_code: int
    line_comments: tuple[str, ...]
    block_comments: tuple[tuple[str, str], ...]

    @property
    def fixed_lexemes(self) -> dict[str, FixedLexeme]:
        combined = {}
        combined.update(self.keywords)
        combined.update(self.operators)
        combined.update(self.delimiters)
        return combined

    @property
    def ordered_symbols(self) -> tuple[str, ...]:
        return tuple(sorted(self.fixed_lexemes, key=len, reverse=True))

    @property
    def static_tables(self) -> dict[str, list[FixedLexeme]]:
        return {
            "keywords": list(self.keywords.values()),
            "operators": list(self.operators.values()),
            "delimiters": list(self.delimiters.values()),
        }

    def resolve_keyword(self, lexeme: str) -> FixedLexeme | None:
        return self.keywords.get(lexeme.upper())


class LanguageSpecLoader:
    """Factory that builds an immutable language specification from JSON data."""

    def __init__(self, spec_path: Path) -> None:
        self._spec_path = spec_path

    def load(self) -> LanguageSpec:
        raw = json.loads(self._spec_path.read_text(encoding="utf-8"))
        keywords = self._build_fixed_map(raw["keywords"], TokenFamily.KEYWORD)
        operators = self._build_fixed_map(raw["operators"], TokenFamily.OPERATOR)
        delimiters = self._build_fixed_map(raw["delimiters"], TokenFamily.DELIMITER)
        return LanguageSpec(
            keywords=keywords,
            operators=operators,
            delimiters=delimiters,
            identifier_code=raw["dynamic_tokens"]["identifier"]["code"],
            constant_code=raw["dynamic_tokens"]["constant"]["code"],
            line_comments=tuple(raw["comments"]["line"]),
            block_comments=tuple(
                (item["start"], item["end"]) for item in raw["comments"]["block"]
            ),
        )

    @staticmethod
    def _build_fixed_map(
        entries: list[dict[str, int | str]], family: TokenFamily
    ) -> dict[str, FixedLexeme]:
        return {
            str(item["lexeme"]): FixedLexeme(
                lexeme=str(item["lexeme"]),
                category_code=int(item["code"]),
                index=index,
                family=family,
            )
            for index, item in enumerate(entries)
        }

