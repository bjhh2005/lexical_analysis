from __future__ import annotations

import re

from .models import AnalysisResult, LexicalError, PreprocessedSource, Token
from .spec_loader import DynamicTokenDefinition, FixedLexeme, LanguageSpec
from .symbol_table import SymbolTableRegistry


HEX_PATTERN = re.compile(r"0[xX][0-9A-Fa-f]+")
OCTAL_PATTERN = re.compile(r"0[oO][0-7]+")
FLOAT_PATTERN = re.compile(r"(?:\d+\.\d*|\d+[eE][+-]?\d+)(?:[eE][+-]?\d+)?|\d+\.\d*(?:[eE][+-]?\d+)?")
INTEGER_PATTERN = re.compile(r"\d+")
VALID_ESCAPES = {"n", "t", "r", "0", "\\", '"', "'"}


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
                token, index = self._consume_identifier_or_reserved(text, preprocessed, index, tables)
                tokens.append(token)
                continue

            if char.isdigit():
                token_or_error, index = self._consume_number(text, preprocessed, index, tables)
                if isinstance(token_or_error, Token):
                    tokens.append(token_or_error)
                else:
                    errors.append(token_or_error)
                continue

            if char == '"':
                token_or_error, index = self._consume_string(text, preprocessed, index, tables)
                if isinstance(token_or_error, Token):
                    tokens.append(token_or_error)
                else:
                    errors.append(token_or_error)
                continue

            if char == "'":
                token_or_error, index = self._consume_character(text, preprocessed, index, tables)
                if isinstance(token_or_error, Token):
                    tokens.append(token_or_error)
                else:
                    errors.append(token_or_error)
                continue

            fixed = self._match_fixed_symbol(text, index)
            if fixed is not None:
                tokens.append(self._build_fixed_token(fixed, tables, preprocessed, index))
                index += len(fixed.lexeme)
                if fixed.lexeme == "#":
                    break
                continue

            error, index = self._consume_invalid(text, preprocessed, index)
            errors.append(error)

        return AnalysisResult(
            tokens=tokens,
            symbol_tables=tables.snapshot(),
            errors=errors,
            source_text=preprocessed.original_source,
        )

    def _consume_identifier_or_reserved(
        self,
        text: str,
        preprocessed: PreprocessedSource,
        start: int,
        tables: SymbolTableRegistry,
    ) -> tuple[Token, int]:
        lexeme, index = self._consume_identifier(text, start)
        position = preprocessed.positions[start]
        fixed_keyword = self._spec.resolve_keyword(lexeme)
        if fixed_keyword is not None:
            return self._build_fixed_token(fixed_keyword, tables, preprocessed, start), index

        boolean_literal = self._spec.resolve_boolean_literal(lexeme)
        if boolean_literal is not None:
            return self._build_dynamic_token(lexeme, boolean_literal, tables, position), index

        return (
            self._build_dynamic_token(
                lexeme,
                self._spec.dynamic_token("identifier"),
                tables,
                position,
            ),
            index,
        )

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
        remainder = text[start:]
        position = preprocessed.positions[start]

        if remainder.startswith(("0x", "0X")):
            return self._match_numeric_pattern(
                text,
                preprocessed,
                start,
                tables,
                HEX_PATTERN,
                "hex_constant",
                "Invalid hexadecimal literal",
            )

        if remainder.startswith(("0o", "0O")):
            return self._match_numeric_pattern(
                text,
                preprocessed,
                start,
                tables,
                OCTAL_PATTERN,
                "octal_constant",
                "Invalid octal literal",
            )

        float_match = FLOAT_PATTERN.match(remainder)
        integer_match = INTEGER_PATTERN.match(remainder)
        if float_match is not None and (
            integer_match is None or float_match.end() > integer_match.end()
        ):
            end = start + float_match.end()
            if self._starts_invalid_numeric_tail(text, end):
                end = self._consume_invalid_numeric_tail(text, end)
                return (
                    self._error(
                        "InvalidNumericLiteral",
                        "Invalid floating-point literal",
                        text[start:end],
                        preprocessed,
                        start,
                        end,
                    ),
                    end,
                )
            return (
                self._build_dynamic_token(
                    text[start:end],
                    self._spec.dynamic_token("float_constant"),
                    tables,
                    position,
                ),
                end,
            )

        if integer_match is not None:
            end = start + integer_match.end()
            if self._starts_invalid_numeric_tail(text, end):
                end = self._consume_invalid_numeric_tail(text, end)
                return (
                    self._error(
                        "InvalidNumericLiteral",
                        "Invalid numeric literal",
                        text[start:end],
                        preprocessed,
                        start,
                        end,
                    ),
                    end,
                )
            return (
                self._build_dynamic_token(
                    text[start:end],
                    self._spec.dynamic_token("integer_constant"),
                    tables,
                    position,
                ),
                end,
            )

        end = self._consume_invalid_numeric_tail(text, start)
        return (
            self._error(
                "InvalidNumericLiteral",
                "Invalid numeric literal",
                text[start:end],
                preprocessed,
                start,
                end,
            ),
            end,
        )

    def _match_numeric_pattern(
        self,
        text: str,
        preprocessed: PreprocessedSource,
        start: int,
        tables: SymbolTableRegistry,
        pattern: re.Pattern[str],
        token_name: str,
        error_message: str,
    ) -> tuple[Token | LexicalError, int]:
        remainder = text[start:]
        match = pattern.match(remainder)
        if match is None:
            end = self._consume_invalid_numeric_tail(text, start)
            return (
                self._error(
                    "InvalidNumericLiteral",
                    error_message,
                    text[start:end],
                    preprocessed,
                    start,
                    end,
                ),
                end,
            )

        end = start + match.end()
        if self._starts_invalid_numeric_tail(text, end):
            end = self._consume_invalid_numeric_tail(text, end)
            return (
                self._error(
                    "InvalidNumericLiteral",
                    error_message,
                    text[start:end],
                    preprocessed,
                    start,
                    end,
                ),
                end,
            )

        return (
            self._build_dynamic_token(
                text[start:end],
                self._spec.dynamic_token(token_name),
                tables,
                preprocessed.positions[start],
            ),
            end,
        )

    def _consume_string(
        self,
        text: str,
        preprocessed: PreprocessedSource,
        start: int,
        tables: SymbolTableRegistry,
    ) -> tuple[Token | LexicalError, int]:
        if not self._spec.has_dynamic_token("string_constant"):
            return self._consume_unsupported_literal(
                "UnsupportedToken",
                "String literals are not enabled in the current spec",
                text,
                preprocessed,
                start,
            )

        index = start + 1
        invalid_escape = None
        while index < len(text):
            char = text[index]
            if char == "\n":
                return (
                    self._error(
                        "UnterminatedString",
                        "Unterminated string literal",
                        text[start:index],
                        preprocessed,
                        start,
                        index,
                    ),
                    index,
                )
            if char == "\\":
                index += 1
                if index >= len(text):
                    return (
                        self._error(
                            "UnterminatedString",
                            "Unterminated string literal",
                            text[start:index],
                            preprocessed,
                            start,
                            index,
                        ),
                        index,
                    )
                if text[index] not in VALID_ESCAPES and invalid_escape is None:
                    invalid_escape = index
                index += 1
                continue
            if char == '"':
                end = index + 1
                if invalid_escape is not None:
                    return (
                        self._error(
                            "InvalidEscapeSequence",
                            "Invalid escape sequence in string literal",
                            text[start:end],
                            preprocessed,
                            start,
                            end,
                        ),
                        end,
                    )
                return (
                    self._build_dynamic_token(
                        text[start:end],
                        self._spec.dynamic_token("string_constant"),
                        tables,
                        preprocessed.positions[start],
                    ),
                    end,
                )
            index += 1

        return (
            self._error(
                "UnterminatedString",
                "Unterminated string literal",
                text[start:index],
                preprocessed,
                start,
                index,
            ),
            index,
        )

    def _consume_character(
        self,
        text: str,
        preprocessed: PreprocessedSource,
        start: int,
        tables: SymbolTableRegistry,
    ) -> tuple[Token | LexicalError, int]:
        if not self._spec.has_dynamic_token("character_constant"):
            return self._consume_unsupported_literal(
                "UnsupportedToken",
                "Character literals are not enabled in the current spec",
                text,
                preprocessed,
                start,
            )

        index = start + 1
        while index < len(text):
            char = text[index]
            if char == "\n":
                return (
                    self._error(
                        "UnterminatedCharacter",
                        "Unterminated character literal",
                        text[start:index],
                        preprocessed,
                        start,
                        index,
                    ),
                    index,
                )
            if char == "\\":
                index += 2
                continue
            if char == "'":
                end = index + 1
                lexeme = text[start:end]
                if not self._is_valid_character_literal(lexeme):
                    return (
                        self._error(
                            "InvalidCharacterLiteral",
                            "Invalid character literal",
                            lexeme,
                            preprocessed,
                            start,
                            end,
                        ),
                        end,
                    )
                return (
                    self._build_dynamic_token(
                        lexeme,
                        self._spec.dynamic_token("character_constant"),
                        tables,
                        preprocessed.positions[start],
                    ),
                    end,
                )
            index += 1

        return (
            self._error(
                "UnterminatedCharacter",
                "Unterminated character literal",
                text[start:index],
                preprocessed,
                start,
                index,
            ),
            index,
        )

    def _is_valid_character_literal(self, lexeme: str) -> bool:
        if len(lexeme) < 3 or lexeme[0] != "'" or lexeme[-1] != "'":
            return False
        content = lexeme[1:-1]
        if len(content) == 1 and content not in {"\\", "\n"}:
            return True
        if len(content) == 2 and content[0] == "\\" and content[1] in VALID_ESCAPES:
            return True
        return False

    def _consume_unsupported_literal(
        self,
        error_type: str,
        message: str,
        text: str,
        preprocessed: PreprocessedSource,
        start: int,
    ) -> tuple[LexicalError, int]:
        end = self._consume_invalid_literal_tail(text, start)
        return (
            self._error(
                error_type,
                message,
                text[start:end],
                preprocessed,
                start,
                end,
            ),
            end,
        )

    def _consume_invalid(self, text: str, preprocessed: PreprocessedSource, start: int) -> tuple[LexicalError, int]:
        char = text[start]
        if char == ":":
            return (
                self._error(
                    "InvalidOperator",
                    "Invalid operator, expected :=",
                    char,
                    preprocessed,
                    start,
                    start + 1,
                ),
                start + 1,
            )

        if char == "!":
            return (
                self._error(
                    "InvalidOperator",
                    "Invalid operator, expected !=",
                    char,
                    preprocessed,
                    start,
                    start + 1,
                ),
                start + 1,
            )

        return (
            self._error(
                "UndefinedCharacter",
                "Undefined character",
                char,
                preprocessed,
                start,
                start + 1,
            ),
            start + 1,
        )

    def _build_fixed_token(
        self,
        fixed: FixedLexeme,
        tables: SymbolTableRegistry,
        preprocessed: PreprocessedSource,
        start: int,
    ) -> Token:
        table_name = "keywords" if fixed.family.value == "KEYWORD" else "operators" if fixed.family.value == "OPERATOR" else "delimiters"
        attribute = tables.intern(table_name, fixed.lexeme, fixed.category_code)
        return Token(
            lexeme=fixed.lexeme,
            family=fixed.family,
            token_type=fixed.family.value,
            table_name=table_name,
            category_code=fixed.category_code,
            attribute_value=attribute,
            position=preprocessed.positions[start],
        )

    def _build_dynamic_token(
        self,
        lexeme: str,
        definition: DynamicTokenDefinition,
        tables: SymbolTableRegistry,
        position,
    ) -> Token:
        attribute = tables.intern(definition.table_name, lexeme, definition.category_code)
        return Token(
            lexeme=lexeme,
            family=definition.family,
            token_type=definition.name.upper(),
            table_name=definition.table_name,
            category_code=definition.category_code,
            attribute_value=attribute,
            position=position,
        )

    def _match_fixed_symbol(self, text: str, index: int) -> FixedLexeme | None:
        for symbol in self._spec.ordered_symbols:
            if text.startswith(symbol, index):
                return self._spec.fixed_lexemes[symbol]
        return None

    def _starts_invalid_numeric_tail(self, text: str, index: int) -> bool:
        if index >= len(text):
            return False
        if text[index] in "+-" and index > 0 and text[index - 1] in "eE":
            return True
        return text[index].isalnum() or text[index] in {"_", "."}

    def _consume_invalid_numeric_tail(self, text: str, index: int) -> int:
        while index < len(text):
            if text[index] in "+-" and index > 0 and text[index - 1] in "eE":
                index += 1
                continue
            if self._is_recovery_boundary(text, index):
                break
            index += 1
        return index

    def _consume_invalid_literal_tail(self, text: str, index: int) -> int:
        quote = text[index]
        index += 1
        while index < len(text):
            if text[index] == "\\":
                index += 2
                continue
            if text[index] == quote:
                return index + 1
            if text[index] == "\n":
                return index
            index += 1
        return index

    def _is_recovery_boundary(self, text: str, index: int) -> bool:
        if text[index].isspace() or text[index] in {'"', "'"}:
            return True
        return self._match_fixed_symbol(text, index) is not None

    def _error(
        self,
        error_type: str,
        message: str,
        lexeme: str,
        preprocessed: PreprocessedSource,
        start: int,
        end: int,
    ) -> LexicalError:
        return LexicalError(
            error_type=error_type,
            message=message,
            lexeme=lexeme,
            position=preprocessed.positions[start],
            length=max(end - start, 1),
        )
