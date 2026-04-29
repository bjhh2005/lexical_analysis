from __future__ import annotations

from .models import LexicalError, PreprocessedSource, SourcePosition
from .spec_loader import LanguageSpec


class SourcePreprocessor:
    """Normalizes input while keeping a character-to-source-position mapping."""

    def __init__(self, spec: LanguageSpec) -> None:
        self._spec = spec

    def preprocess(self, source: str) -> PreprocessedSource:
        chars: list[str] = []
        positions: list[SourcePosition] = []
        errors: list[LexicalError] = []
        line = 1
        column = 1
        offset = 0
        index = 0
        terminated = False

        while index < len(source):
            current_position = SourcePosition(line=line, column=column, offset=offset)

            if source[index] == "#":
                self._append(chars, positions, "#", current_position)
                terminated = True
                break

            matched_comment = self._consume_line_comment(source, index)
            if matched_comment is not None:
                index, line, column, offset = self._advance_many(
                    source, index, matched_comment, line, column, offset
                )
                continue

            matched_block = self._match_block_comment(source, index)
            if matched_block is not None:
                end_index = source.find(matched_block[1], index + len(matched_block[0]))
                if end_index == -1:
                    errors.append(
                        LexicalError(
                            message="Unterminated block comment",
                            lexeme=matched_block[0],
                            position=current_position,
                        )
                    )
                    break
                comment_text = source[index : end_index + len(matched_block[1])]
                index, line, column, offset = self._advance_many(
                    source, index, comment_text, line, column, offset
                )
                continue

            if source[index].isspace():
                run_start = current_position
                while index < len(source) and source[index].isspace():
                    line, column, offset = self._advance_one(source[index], line, column, offset)
                    index += 1
                if chars and chars[-1] != " ":
                    self._append(chars, positions, " ", run_start)
                continue

            self._append(chars, positions, source[index], current_position)
            line, column, offset = self._advance_one(source[index], line, column, offset)
            index += 1

        if chars and chars[-1] == " ":
            chars.pop()
            positions.pop()

        if not terminated:
            synthetic_position = SourcePosition(line=line, column=column, offset=offset)
            errors.append(
                LexicalError(
                    message="Missing end marker",
                    lexeme="#",
                    position=synthetic_position,
                )
            )
            self._append(chars, positions, "#", synthetic_position)

        return PreprocessedSource(text="".join(chars), positions=positions, errors=errors)

    def _consume_line_comment(self, source: str, index: int) -> str | None:
        for prefix in self._spec.line_comments:
            if source.startswith(prefix, index):
                end_index = source.find("\n", index)
                return source[index:] if end_index == -1 else source[index:end_index]
        return None

    def _match_block_comment(self, source: str, index: int) -> tuple[str, str] | None:
        for start, end in self._spec.block_comments:
            if source.startswith(start, index):
                return start, end
        return None

    @staticmethod
    def _append(
        chars: list[str], positions: list[SourcePosition], char: str, position: SourcePosition
    ) -> None:
        chars.append(char)
        positions.append(position)

    @staticmethod
    def _advance_many(
        source: str,
        index: int,
        text: str,
        line: int,
        column: int,
        offset: int,
    ) -> tuple[int, int, int, int]:
        for char in text:
            line, column, offset = SourcePreprocessor._advance_one(char, line, column, offset)
            index += 1
        return index, line, column, offset

    @staticmethod
    def _advance_one(char: str, line: int, column: int, offset: int) -> tuple[int, int, int]:
        if char == "\n":
            return line + 1, 1, offset + 1
        return line, column + 1, offset + 1

