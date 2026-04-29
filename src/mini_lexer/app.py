from __future__ import annotations

import argparse
from pathlib import Path

from .lexer import MiniLexer
from .paths import DEFAULT_SPEC_PATH
from .preprocessor import SourcePreprocessor
from .reporter import ResultReporter
from .spec_loader import LanguageSpecLoader
from .state_graph import StateGraphGenerator


def run_cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mini language lexical analyzer")
    parser.add_argument("--input", required=True, help="Path to source file")
    parser.add_argument("--output-dir", required=True, help="Directory for analysis outputs")
    parser.add_argument(
        "--spec",
        default=str(DEFAULT_SPEC_PATH),
        help="Path to language specification JSON file",
    )
    parser.add_argument(
        "--emit-dot",
        help="Optional path to write the auto-generated Graphviz DOT state graph",
    )
    args = parser.parse_args(argv)

    input_path = Path(args.input).resolve()
    output_dir = Path(args.output_dir).resolve()
    spec_path = Path(args.spec).resolve()

    spec = LanguageSpecLoader(spec_path).load()
    source = input_path.read_text(encoding="utf-8")

    if args.emit_dot:
        dot_path = Path(args.emit_dot).resolve()
        dot_path.parent.mkdir(parents=True, exist_ok=True)
        dot_path.write_text(StateGraphGenerator().generate(spec), encoding="utf-8")

    preprocessed = SourcePreprocessor(spec).preprocess(source)
    result = MiniLexer(spec).analyze(preprocessed)
    ResultReporter().write(result, output_dir)

    return 0 if not result.errors else 1
