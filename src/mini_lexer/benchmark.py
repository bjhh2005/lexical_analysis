from __future__ import annotations

import argparse
import time
from pathlib import Path

from .lexer import MiniLexer
from .paths import DEFAULT_SPEC_PATH
from .preprocessor import SourcePreprocessor
from .spec_loader import LanguageSpecLoader


def run_benchmark_cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Benchmark the Mini lexer on repeated input.")
    parser.add_argument("--input", required=True, help="Path to source file")
    parser.add_argument("--spec", default=str(DEFAULT_SPEC_PATH), help="Path to language specification JSON file")
    parser.add_argument("--repeat", type=int, default=100, help="Repeat the input N times")
    args = parser.parse_args(argv)

    spec = LanguageSpecLoader(Path(args.spec).resolve()).load()
    source = Path(args.input).resolve().read_text(encoding="utf-8")
    repeated_source = "\n".join(source.rstrip("# \n") for _ in range(args.repeat)) + "\n#"

    preprocessor = SourcePreprocessor(spec)
    lexer = MiniLexer(spec)

    started_at = time.perf_counter()
    preprocessed = preprocessor.preprocess(repeated_source)
    result = lexer.analyze(preprocessed)
    elapsed = time.perf_counter() - started_at

    throughput = len(repeated_source) / elapsed if elapsed else 0.0
    print(f"spec={spec.name}")
    print(f"repeat={args.repeat}")
    print(f"characters={len(repeated_source)}")
    print(f"tokens={len(result.tokens)}")
    print(f"errors={len(result.errors)}")
    print(f"elapsed_seconds={elapsed:.6f}")
    print(f"throughput_chars_per_second={throughput:.2f}")
    return 0
