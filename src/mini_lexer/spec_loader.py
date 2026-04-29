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
class DynamicTokenDefinition:
    name: str
    category_code: int
    table_name: str
    family: TokenFamily


@dataclass(frozen=True)
class BlockCommentStyle:
    start: str
    end: str
    nestable: bool = False


@dataclass(frozen=True)
class LanguageSpec:
    name: str
    description: str
    keywords: dict[str, FixedLexeme]
    operators: dict[str, FixedLexeme]
    delimiters: dict[str, FixedLexeme]
    dynamic_tokens: dict[str, DynamicTokenDefinition]
    boolean_literals: dict[str, DynamicTokenDefinition]
    line_comments: tuple[str, ...]
    block_comments: tuple[BlockCommentStyle, ...]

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

    @property
    def dynamic_table_names(self) -> tuple[str, ...]:
        names = {definition.table_name for definition in self.dynamic_tokens.values()}
        names.update(definition.table_name for definition in self.boolean_literals.values())
        return tuple(sorted(names))

    def dynamic_token(self, name: str) -> DynamicTokenDefinition:
        return self.dynamic_tokens[name]

    def has_dynamic_token(self, name: str) -> bool:
        return name in self.dynamic_tokens

    def resolve_keyword(self, lexeme: str) -> FixedLexeme | None:
        return self.keywords.get(lexeme.upper())

    def resolve_boolean_literal(self, lexeme: str) -> DynamicTokenDefinition | None:
        return self.boolean_literals.get(lexeme.lower())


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
            name=raw.get("name", self._spec_path.stem),
            description=raw.get("description", ""),
            keywords=keywords,
            operators=operators,
            delimiters=delimiters,
            dynamic_tokens=self._build_dynamic_tokens(raw["dynamic_tokens"]),
            boolean_literals=self._build_boolean_literals(raw.get("boolean_literals", [])),
            line_comments=tuple(raw["comments"]["line"]),
            block_comments=tuple(
                BlockCommentStyle(
                    start=item["start"],
                    end=item["end"],
                    nestable=bool(item.get("nestable", False)),
                )
                for item in raw["comments"]["block"]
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

    @staticmethod
    def _build_dynamic_tokens(
        raw_tokens: dict[str, dict[str, int | str]]
    ) -> dict[str, DynamicTokenDefinition]:
        dynamic_tokens: dict[str, DynamicTokenDefinition] = {}
        for name, payload in raw_tokens.items():
            table_name = str(payload["table"])
            family = TokenFamily.IDENTIFIER if table_name == "identifiers" else TokenFamily.CONSTANT
            dynamic_tokens[name] = DynamicTokenDefinition(
                name=name,
                category_code=int(payload["code"]),
                table_name=table_name,
                family=family,
            )
        return dynamic_tokens

    @staticmethod
    def _build_boolean_literals(
        entries: list[dict[str, int | str]]
    ) -> dict[str, DynamicTokenDefinition]:
        boolean_literals: dict[str, DynamicTokenDefinition] = {}
        for item in entries:
            lexeme = str(item["lexeme"]).lower()
            boolean_literals[lexeme] = DynamicTokenDefinition(
                name="boolean_constant",
                category_code=int(item["code"]),
                table_name=str(item.get("table", "boolean_constants")),
                family=TokenFamily.CONSTANT,
            )
        return boolean_literals
