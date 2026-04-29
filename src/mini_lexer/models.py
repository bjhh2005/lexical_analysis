from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class TokenFamily(str, Enum):
    KEYWORD = "KEYWORD"
    IDENTIFIER = "IDENTIFIER"
    CONSTANT = "CONSTANT"
    OPERATOR = "OPERATOR"
    DELIMITER = "DELIMITER"


@dataclass(frozen=True)
class SourcePosition:
    line: int
    column: int
    offset: int

    def display(self) -> str:
        return f"line {self.line}, column {self.column}"


@dataclass(frozen=True)
class Token:
    lexeme: str
    family: TokenFamily
    token_type: str
    table_name: str
    category_code: int
    attribute_value: int
    position: SourcePosition


@dataclass(frozen=True)
class LexicalError:
    error_type: str
    message: str
    lexeme: str
    position: SourcePosition
    length: int = 1

    def render(self, source_text: str | None = None) -> str:
        rendered_lexeme = self.lexeme.replace("\n", "\\n")
        base = (
            f"Error[{self.error_type}]: {self.message} "
            f"'{rendered_lexeme}' at {self.position.display()}"
        )
        if source_text is None:
            return base

        source_lines = source_text.splitlines()
        if not 1 <= self.position.line <= len(source_lines):
            return base

        source_line = source_lines[self.position.line - 1]
        pointer = " " * max(self.position.column - 1, 0) + "^" + "~" * max(self.length - 1, 0)
        return f"{base}:\n    {source_line}\n    {pointer}"


@dataclass(frozen=True)
class SymbolEntry:
    index: int
    lexeme: str
    category_code: int


@dataclass
class PreprocessedSource:
    text: str
    positions: list[SourcePosition]
    original_source: str
    errors: list[LexicalError] = field(default_factory=list)


@dataclass
class AnalysisResult:
    tokens: list[Token]
    symbol_tables: dict[str, list[SymbolEntry]]
    errors: list[LexicalError]
    source_text: str
