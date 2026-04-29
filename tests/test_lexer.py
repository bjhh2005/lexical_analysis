from __future__ import annotations

import shutil
import sys
import unittest
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"

if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from mini_lexer.lexer import MiniLexer
from mini_lexer.preprocessor import SourcePreprocessor
from mini_lexer.reporter import ResultReporter
from mini_lexer.spec_loader import LanguageSpecLoader


SPEC_PATH = PROJECT_ROOT / "data" / "mini_language_spec.json"
FIXTURE_ROOT = PROJECT_ROOT / "tests" / "fixtures"
TEST_OUTPUT_ROOT = PROJECT_ROOT / ".test_output"


class MiniLexerIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.spec = LanguageSpecLoader(SPEC_PATH).load()
        self.preprocessor = SourcePreprocessor(self.spec)
        self.lexer = MiniLexer(self.spec)
        TEST_OUTPUT_ROOT.mkdir(exist_ok=True)
        self.temp_dir = TEST_OUTPUT_ROOT / f"mini-lexer-tests-{uuid.uuid4().hex}"
        self.temp_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_valid_program_generates_expected_token_sequence(self) -> None:
        source = (FIXTURE_ROOT / "inputs" / "valid_program.mini").read_text(encoding="utf-8")
        expected = (FIXTURE_ROOT / "expected" / "valid_tokens.txt").read_text(encoding="utf-8")

        result = self.lexer.analyze(self.preprocessor.preprocess(source))
        ResultReporter().write(result, self.temp_dir)

        token_sequence = (self.temp_dir / "token_sequence.txt").read_text(encoding="utf-8")
        error_report = (self.temp_dir / "lexical_errors.txt").read_text(encoding="utf-8")
        identifiers = (self.temp_dir / "tables" / "identifiers.txt").read_text(encoding="utf-8")
        constants = (self.temp_dir / "tables" / "constants.txt").read_text(encoding="utf-8")

        self.assertEqual(expected, token_sequence)
        self.assertEqual("No lexical errors.\n", error_report)
        self.assertIn("0\ttotal\t201", identifiers)
        self.assertIn("1\tresult\t201", identifiers)
        self.assertIn("0\t10\t301", constants)
        self.assertIn("3\t2\t301", constants)

    def test_invalid_program_collects_multiple_errors_and_recovers(self) -> None:
        source = (FIXTURE_ROOT / "inputs" / "invalid_program.mini").read_text(encoding="utf-8")

        result = self.lexer.analyze(self.preprocessor.preprocess(source))
        ResultReporter().write(result, self.temp_dir)

        self.assertEqual(4, len(result.errors))
        rendered = (self.temp_dir / "lexical_errors.txt").read_text(encoding="utf-8")
        token_sequence = (self.temp_dir / "token_sequence.txt").read_text(encoding="utf-8")

        self.assertIn("Invalid numeric literal: '12abc' at line 1, column 4", rendered)
        self.assertIn("Undefined character: '@' at line 2, column 20", rendered)
        self.assertIn("Invalid operator, expected :=: ':' at line 3, column 11", rendered)
        self.assertIn("Invalid operator, expected !=: '!' at line 4, column 11", rendered)
        self.assertIn("THEN", token_sequence)
        self.assertIn("END", token_sequence)

    def test_preprocessor_removes_comments_but_preserves_hash_terminator(self) -> None:
        source = "// line comment\nvalue := 3; /* block comment */ #"

        preprocessed = self.preprocessor.preprocess(source)

        self.assertEqual("value := 3; #", preprocessed.text)
        self.assertEqual([], preprocessed.errors)


if __name__ == "__main__":
    unittest.main()
