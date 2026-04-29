from __future__ import annotations

from .spec_loader import LanguageSpec


class StateGraphGenerator:
    """Builds a Graphviz DOT description from the active lexical specification."""

    def generate(self, spec: LanguageSpec, graph_name: str = "MiniLexerStateGraph") -> str:
        lines = [
            f"digraph {graph_name} {{",
            "  rankdir=LR;",
            '  node [shape=circle, fontname="Consolas"];',
            "  start [shape=point];",
            '  accept [shape=doublecircle, label="accept"];',
            "  start -> scan;",
            '  scan [label="scan"];',
            '  scan -> identifier [label="letter | _"];',
            '  identifier [label="identifier / keyword / bool"];',
            "  identifier -> accept;",
            '  scan -> number [label="digit"];',
            '  number [label="numeric literal"];',
            "  number -> accept;",
        ]

        if spec.has_dynamic_token("string_constant"):
            lines.extend(
                [
                    '  scan -> string_open [label="\\""];',
                    '  string_open [label="string literal"];',
                    "  string_open -> accept;",
                ]
            )

        if spec.has_dynamic_token("character_constant"):
            lines.extend(
                [
                    "  scan -> char_open [label=\"'\"];",
                    '  char_open [label="character literal"];',
                    "  char_open -> accept;",
                ]
            )

        if spec.block_comments:
            for index, style in enumerate(spec.block_comments):
                label = f"block comment {style.start}...{style.end}"
                if style.nestable:
                    label += " (nested)"
                lines.extend(
                    [
                        f'  scan -> block_comment_{index} [label="{self._escape(style.start)}"];',
                        f'  block_comment_{index} [label="{self._escape(label)}"];',
                        f"  block_comment_{index} -> scan [label=\"{self._escape(style.end)}\"];",
                    ]
                )

        for prefix in spec.line_comments:
            lines.extend(
                [
                    f'  scan -> line_comment_{self._node_name(prefix)} [label="{self._escape(prefix)}"];',
                    f'  line_comment_{self._node_name(prefix)} [label="line comment {self._escape(prefix)}"];',
                    f'  line_comment_{self._node_name(prefix)} -> scan [label="newline"];',
                ]
            )

        lines.extend(
            [
                '  scan -> operator [label="operator"];',
                '  operator [label="fixed lexeme longest-match"];',
                "  operator -> accept;",
                '  scan -> error [label="invalid char"];',
                '  error [shape=diamond, label="error + recover"];',
            ]
        )
        lines.append("}")
        return "\n".join(lines) + "\n"

    @staticmethod
    def _node_name(lexeme: str) -> str:
        return "".join(char if char.isalnum() else "_" for char in lexeme)

    @staticmethod
    def _escape(text: str) -> str:
        return text.replace("\\", "\\\\").replace('"', '\\"')
