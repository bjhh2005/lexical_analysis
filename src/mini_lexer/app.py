from __future__ import annotations

import argparse
from pathlib import Path

from .lexer import MiniLexer
from .preprocessor import SourcePreprocessor
from .reporter import ResultReporter
from .spec_loader import LanguageSpecLoader


def run_cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mini language lexical analyzer")
    parser.add_argument("--input", required=True, help="Path to source file")
    parser.add_argument("--output-dir", required=True, help="Directory for analysis outputs")
    parser.add_argument(
        "--spec",
        default=str(Path(__file__).resolve().parents[2] / "data" / "mini_language_spec.json"),
        help="Path to language specification JSON file",
    )
    args = parser.parse_args(argv)

    input_path = Path(args.input).resolve()
    output_dir = Path(args.output_dir).resolve()
    spec_path = Path(args.spec).resolve()

    spec = LanguageSpecLoader(spec_path).load()
    source = input_path.read_text(encoding="utf-8")

    preprocessed = SourcePreprocessor(spec).preprocess(source)
    result = MiniLexer(spec).analyze(preprocessed)
    ResultReporter().write(result, output_dir)

    return 0 if not result.errors else 1

