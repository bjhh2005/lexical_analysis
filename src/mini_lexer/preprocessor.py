from __future__ import annotations

from .models import LexicalError, PreprocessedSource, SourcePosition
from .spec_loader import BlockCommentStyle, LanguageSpec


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

            literal_state = self._copy_literal(source, index, chars, positions, line, column, offset)
            if literal_state is not None:
                index, line, column, offset = literal_state
                continue

            if source[index] == "#":
                self._append(chars, positions, "#", current_position)
                terminated = True
                break

            matched_comment = self._consume_line_comment(source, index)
            if matched_comment is not None:
                index, line, column, offset = self._advance_many(index, matched_comment, line, column, offset)
                continue

            block_style = self._match_block_comment(source, index)
            if block_style is not None:
                consumed = self._consume_block_comment(
                    source,
                    index,
                    line,
                    column,
                    offset,
                    block_style,
                )
                if isinstance(consumed, LexicalError):
                    errors.append(consumed)
                    break
                index, line, column, offset = consumed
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
                    error_type="MissingEndMarker",
                    message="Missing end marker",
                    lexeme="#",
                    position=synthetic_position,
                )
            )
            self._append(chars, positions, "#", synthetic_position)

        return PreprocessedSource(
            text="".join(chars),
            positions=positions,
            original_source=source,
            errors=errors,
        )

    def _copy_literal(
        self,
        source: str,
        index: int,
        chars: list[str],
        positions: list[SourcePosition],
        line: int,
        column: int,
        offset: int,
    ) -> tuple[int, int, int, int] | None:
        if source[index] not in {'"', "'"}:
            return None

        quote = source[index]
        current_index = index
        while current_index < len(source):
            position = SourcePosition(line=line, column=column, offset=offset)
            char = source[current_index]
            self._append(chars, positions, char, position)
            line, column, offset = self._advance_one(char, line, column, offset)
            current_index += 1

            if char == "\\" and current_index < len(source):
                position = SourcePosition(line=line, column=column, offset=offset)
                escaped = source[current_index]
                self._append(chars, positions, escaped, position)
                line, column, offset = self._advance_one(escaped, line, column, offset)
                current_index += 1
                continue

            if char == quote and current_index > index + 1:
                break

            if char == "\n":
                break

        return current_index, line, column, offset

    def _consume_line_comment(self, source: str, index: int) -> str | None:
        for prefix in self._spec.line_comments:
            if source.startswith(prefix, index):
                end_index = source.find("\n", index)
                return source[index:] if end_index == -1 else source[index:end_index]
        return None

    def _match_block_comment(self, source: str, index: int) -> BlockCommentStyle | None:
        for style in self._spec.block_comments:
            if source.startswith(style.start, index):
                return style
        return None

    def _consume_block_comment(
        self,
        source: str,
        index: int,
        line: int,
        column: int,
        offset: int,
        style: BlockCommentStyle,
    ) -> tuple[int, int, int, int] | LexicalError:
        start_position = SourcePosition(line=line, column=column, offset=offset)
        depth = 1
        index, line, column, offset = self._advance_many(index, style.start, line, column, offset)

        while index < len(source):
            if style.nestable and source.startswith(style.start, index):
                depth += 1
                index, line, column, offset = self._advance_many(
                    index, style.start, line, column, offset
                )
                continue

            if source.startswith(style.end, index):
                depth -= 1
                index, line, column, offset = self._advance_many(index, style.end, line, column, offset)
                if depth == 0:
                    return index, line, column, offset
                continue

            line, column, offset = self._advance_one(source[index], line, column, offset)
            index += 1

        return LexicalError(
            error_type="UnterminatedBlockComment",
            message="Unterminated block comment",
            lexeme=style.start,
            position=start_position,
            length=len(style.start),
        )

    @staticmethod
    def _append(
        chars: list[str], positions: list[SourcePosition], char: str, position: SourcePosition
    ) -> None:
        chars.append(char)
        positions.append(position)

    @staticmethod
    def _advance_many(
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
