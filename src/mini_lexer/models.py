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
    category_code: int
    attribute_value: int
    position: SourcePosition


@dataclass(frozen=True)
class LexicalError:
    message: str
    lexeme: str
    position: SourcePosition

    def render(self) -> str:
        return f"{self.message}: '{self.lexeme}' at {self.position.display()}"


@dataclass(frozen=True)
class SymbolEntry:
    index: int
    lexeme: str
    category_code: int


@dataclass
class PreprocessedSource:
    text: str
    positions: list[SourcePosition]
    errors: list[LexicalError] = field(default_factory=list)


@dataclass
class AnalysisResult:
    tokens: list[Token]
    symbol_tables: dict[str, list[SymbolEntry]]
    errors: list[LexicalError]

