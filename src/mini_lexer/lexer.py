from __future__ import annotations

from .models import AnalysisResult, LexicalError, PreprocessedSource, Token, TokenFamily
from .spec_loader import LanguageSpec
from .symbol_table import SymbolTableRegistry


class MiniLexer:
    """Coordinates scanning, symbol-table construction and error recovery."""

    def __init__(self, spec: LanguageSpec) -> None:
        self._spec = spec

    def analyze(self, preprocessed: PreprocessedSource) -> AnalysisResult:
        tables = SymbolTableRegistry(self._spec)
        tokens: list[Token] = []
        errors = list(preprocessed.errors)
        index = 0
        text = preprocessed.text

        while index < len(text):
            char = text[index]

            if char.isspace():
                index += 1
                continue

            if char.isalpha() or char == "_":
                lexeme, index = self._consume_identifier(text, index)
                fixed_keyword = self._spec.resolve_keyword(lexeme)
                position = preprocessed.positions[index - len(lexeme)]
                if fixed_keyword is not None:
                    attribute = tables.fixed_index("keywords", fixed_keyword.lexeme, fixed_keyword.category_code)
                    tokens.append(
                        Token(
                            lexeme=lexeme,
                            family=TokenFamily.KEYWORD,
                            category_code=fixed_keyword.category_code,
                            attribute_value=attribute,
                            position=position,
                        )
                    )
                else:
                    attribute = tables.intern_identifier(lexeme, self._spec.identifier_code)
                    tokens.append(
                        Token(
                            lexeme=lexeme,
                            family=TokenFamily.IDENTIFIER,
                            category_code=self._spec.identifier_code,
                            attribute_value=attribute,
                            position=position,
                        )
                    )
                continue

            if char.isdigit():
                token_or_error, index = self._consume_number(text, preprocessed, index, tables)
                if isinstance(token_or_error, Token):
                    tokens.append(token_or_error)
                else:
                    errors.append(token_or_error)
                continue

            fixed = self._match_fixed_symbol(text, index)
            if fixed is not None:
                position = preprocessed.positions[index]
                table_name = "operators" if fixed.family == TokenFamily.OPERATOR else "delimiters"
                attribute = tables.fixed_index(table_name, fixed.lexeme, fixed.category_code)
                tokens.append(
                    Token(
                        lexeme=fixed.lexeme,
                        family=fixed.family,
                        category_code=fixed.category_code,
                        attribute_value=attribute,
                        position=position,
                    )
                )
                index += len(fixed.lexeme)
                if fixed.lexeme == "#":
                    break
                continue

            error, index = self._consume_invalid(text, preprocessed, index)
            errors.append(error)

        return AnalysisResult(tokens=tokens, symbol_tables=tables.snapshot(), errors=errors)

    def _consume_identifier(self, text: str, start: int) -> tuple[str, int]:
        index = start
        while index < len(text) and (text[index].isalnum() or text[index] == "_"):
            index += 1
        return text[start:index], index

    def _consume_number(
        self,
        text: str,
        preprocessed: PreprocessedSource,
        start: int,
        tables: SymbolTableRegistry,
    ) -> tuple[Token | LexicalError, int]:
        index = start
        while index < len(text) and text[index].isdigit():
            index += 1

        if index < len(text) and (text[index].isalpha() or text[index] == "_"):
            while index < len(text) and (text[index].isalnum() or text[index] == "_"):
                index += 1
            invalid_lexeme = text[start:index]
            return (
                LexicalError(
                    message="Invalid numeric literal",
                    lexeme=invalid_lexeme,
                    position=preprocessed.positions[start],
                ),
                index,
            )

        lexeme = text[start:index]
        attribute = tables.intern_constant(lexeme, self._spec.constant_code)
        return (
            Token(
                lexeme=lexeme,
                family=TokenFamily.CONSTANT,
                category_code=self._spec.constant_code,
                attribute_value=attribute,
                position=preprocessed.positions[start],
            ),
            index,
        )

    def _match_fixed_symbol(self, text: str, index: int):
        for symbol in self._spec.ordered_symbols:
            if text.startswith(symbol, index):
                return self._spec.fixed_lexemes[symbol]
        return None

    def _consume_invalid(
        self, text: str, preprocessed: PreprocessedSource, start: int
    ) -> tuple[LexicalError, int]:
        position = preprocessed.positions[start]
        char = text[start]

        if char == ":":
            return (
                LexicalError(
                    message="Invalid operator, expected :=",
                    lexeme=char,
                    position=position,
                ),
                start + 1,
            )

        if char == "!":
            return (
                LexicalError(
                    message="Invalid operator, expected !=",
                    lexeme=char,
                    position=position,
                ),
                start + 1,
            )

        return (
            LexicalError(
                message="Undefined character",
                lexeme=char,
                position=position,
            ),
            start + 1,
        )

