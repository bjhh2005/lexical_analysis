from __future__ import annotations

import argparse
from pathlib import Path

from .spec_loader import LanguageSpecLoader
from .state_graph import StateGraphGenerator


def run_dot_cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate Graphviz DOT for Mini lexer states")
    parser.add_argument("--spec", required=True, help="Path to language specification JSON file")
    parser.add_argument("--output", required=True, help="Path to DOT output file")
    parser.add_argument("--graph-name", default="MiniLexerStateGraph", help="DOT graph name")
    args = parser.parse_args(argv)

    spec = LanguageSpecLoader(Path(args.spec).resolve()).load()
    dot = StateGraphGenerator().generate(spec, graph_name=args.graph_name)
    output_path = Path(args.output).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(dot, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_dot_cli())
