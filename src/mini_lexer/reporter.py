from __future__ import annotations

from pathlib import Path

from .models import AnalysisResult, SymbolEntry, Token


class ResultReporter:
    """Serializes lexical analysis results to files for the experiment deliverables."""

    def write(self, result: AnalysisResult, output_dir: Path) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)
        tables_dir = output_dir / "tables"
        tables_dir.mkdir(parents=True, exist_ok=True)

        (output_dir / "token_sequence.txt").write_text(
            self._render_tokens(result.tokens),
            encoding="utf-8",
        )
        (output_dir / "lexical_errors.txt").write_text(
            self._render_errors(result),
            encoding="utf-8",
        )

        for name, entries in result.symbol_tables.items():
            (tables_dir / f"{name}.txt").write_text(
                self._render_table(name, entries),
                encoding="utf-8",
            )

    @staticmethod
    def _render_tokens(tokens: list[Token]) -> str:
        lines = ["index\tlexeme\tfamily\ttoken_type\ttable\t(category_code, attribute)\tposition"]
        for index, token in enumerate(tokens):
            lines.append(
                f"{index}\t{token.lexeme}\t{token.family.value}\t{token.token_type}\t"
                f"{token.table_name}\t({token.category_code}, {token.attribute_value})\t"
                f"{token.position.display()}"
            )
        return "\n".join(lines) + "\n"

    @staticmethod
    def _render_errors(result: AnalysisResult) -> str:
        if not result.errors:
            return "No lexical errors.\n"
        rendered_errors = [error.render(result.source_text) for error in result.errors]
        rendered_errors.append(f"Total lexical errors: {len(result.errors)}")
        return "\n\n".join(rendered_errors) + "\n"

    @staticmethod
    def _render_table(name: str, entries: list[SymbolEntry]) -> str:
        lines = [f"{name}", "index\tlexeme\tcategory_code"]
        for entry in entries:
            lines.append(f"{entry.index}\t{entry.lexeme}\t{entry.category_code}")
        return "\n".join(lines) + "\n"
