from __future__ import annotations

from dataclasses import dataclass

from .models import SymbolEntry
from .spec_loader import LanguageSpec


@dataclass
class SymbolTable:
    name: str
    entries: list[SymbolEntry]

    def __post_init__(self) -> None:
        self._index_by_lexeme = {entry.lexeme: entry.index for entry in self.entries}

    def intern(self, lexeme: str, category_code: int) -> int:
        existing = self._index_by_lexeme.get(lexeme)
        if existing is not None:
            return existing
        index = len(self.entries)
        self.entries.append(SymbolEntry(index=index, lexeme=lexeme, category_code=category_code))
        self._index_by_lexeme[lexeme] = index
        return index

    def snapshot(self) -> list[SymbolEntry]:
        return list(self.entries)


class SymbolTableRegistry:
    """Repository object that owns all token tables used by the analyzer."""

    def __init__(self, spec: LanguageSpec) -> None:
        self._tables = {
            "keywords": SymbolTable(
                "keywords",
                [
                    SymbolEntry(item.index, item.lexeme, item.category_code)
                    for item in spec.static_tables["keywords"]
                ],
            ),
            "identifiers": SymbolTable("identifiers", []),
            "constants": SymbolTable("constants", []),
            "operators": SymbolTable(
                "operators",
                [
                    SymbolEntry(item.index, item.lexeme, item.category_code)
                    for item in spec.static_tables["operators"]
                ],
            ),
            "delimiters": SymbolTable(
                "delimiters",
                [
                    SymbolEntry(item.index, item.lexeme, item.category_code)
                    for item in spec.static_tables["delimiters"]
                ],
            ),
        }

    def intern_identifier(self, lexeme: str, category_code: int) -> int:
        return self._tables["identifiers"].intern(lexeme, category_code)

    def intern_constant(self, lexeme: str, category_code: int) -> int:
        return self._tables["constants"].intern(lexeme, category_code)

    def fixed_index(self, table_name: str, lexeme: str, category_code: int) -> int:
        return self._tables[table_name].intern(lexeme, category_code)

    def snapshot(self) -> dict[str, list[SymbolEntry]]:
        return {name: table.snapshot() for name, table in self._tables.items()}

