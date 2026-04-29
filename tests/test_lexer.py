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
from mini_lexer.state_graph import StateGraphGenerator


SPEC_PATH = PROJECT_ROOT / "configs" / "specs" / "extended_mini_language_spec.json"
BASIC_SPEC_PATH = PROJECT_ROOT / "configs" / "specs" / "basic_mini_language_spec.json"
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

        result = self.lexer.analyze(self.preprocessor.preprocess(source))
        ResultReporter().write(result, self.temp_dir)

        token_sequence = (self.temp_dir / "token_sequence.txt").read_text(encoding="utf-8")
        error_report = (self.temp_dir / "lexical_errors.txt").read_text(encoding="utf-8")
        identifiers = (self.temp_dir / "tables" / "identifiers.txt").read_text(encoding="utf-8")
        constants = (self.temp_dir / "tables" / "numeric_constants.txt").read_text(encoding="utf-8")

        self.assertIn("IF\tKEYWORD\tKEYWORD\tkeywords\t(101, 0)", token_sequence)
        self.assertIn("total\tIDENTIFIER\tIDENTIFIER\tidentifiers\t(201, 0)", token_sequence)
        self.assertIn("10\tCONSTANT\tINTEGER_CONSTANT\tnumeric_constants\t(301, 0)", token_sequence)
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

        self.assertIn("Error[InvalidNumericLiteral]: Invalid numeric literal '12abc' at line 1, column 4", rendered)
        self.assertIn("Error[UndefinedCharacter]: Undefined character '@' at line 2, column 20", rendered)
        self.assertIn("Error[InvalidOperator]: Invalid operator, expected := ':' at line 3, column 11", rendered)
        self.assertIn("Error[InvalidOperator]: Invalid operator, expected != '!' at line 4, column 11", rendered)
        self.assertIn("Total lexical errors: 4", rendered)
        self.assertIn("THEN", token_sequence)
        self.assertIn("END", token_sequence)

    def test_extended_language_tokens_are_supported_without_errors(self) -> None:
        source = (FIXTURE_ROOT / "inputs" / "extended_program.mini").read_text(encoding="utf-8")

        result = self.lexer.analyze(self.preprocessor.preprocess(source))
        ResultReporter().write(result, self.temp_dir)

        token_sequence = (self.temp_dir / "token_sequence.txt").read_text(encoding="utf-8")
        keywords_table = (self.temp_dir / "tables" / "keywords.txt").read_text(encoding="utf-8")
        operators_table = (self.temp_dir / "tables" / "operators.txt").read_text(encoding="utf-8")
        delimiters_table = (self.temp_dir / "tables" / "delimiters.txt").read_text(encoding="utf-8")

        self.assertEqual([], result.errors)
        self.assertIn("PROGRAM", token_sequence)
        self.assertIn("VAR", token_sequence)
        self.assertIn("BEGIN", token_sequence)
        self.assertIn("WHILE", token_sequence)
        self.assertIn("REPEAT", token_sequence)
        self.assertIn("UNTIL", token_sequence)
        self.assertIn("READ", token_sequence)
        self.assertIn("WRITE", token_sequence)
        self.assertIn("true\tCONSTANT\tBOOLEAN_CONSTANT\tboolean_constants\t(307, 0)", token_sequence)
        self.assertIn("NOT", token_sequence)
        self.assertIn("OR", token_sequence)
        self.assertIn("%", token_sequence)
        self.assertIn("+=", token_sequence)
        self.assertIn("-=", token_sequence)
        self.assertIn("[", token_sequence)
        self.assertIn("]", token_sequence)
        self.assertIn("3.14e-2\tCONSTANT\tFLOAT_CONSTANT", token_sequence)
        self.assertIn("0x1A\tCONSTANT\tHEX_CONSTANT", token_sequence)
        self.assertIn("0o77\tCONSTANT\tOCTAL_CONSTANT", token_sequence)
        self.assertIn("\"value:\\n\"\tCONSTANT\tSTRING_CONSTANT", token_sequence)
        self.assertIn("'A'\tCONSTANT\tCHARACTER_CONSTANT", token_sequence)
        self.assertIn("Demo", token_sequence)
        self.assertIn("buffer", token_sequence)
        self.assertIn("INT", keywords_table)
        self.assertIn("BOOL", keywords_table)
        self.assertIn("%\t416", operators_table)
        self.assertIn("+=\t412", operators_table)
        self.assertIn("-=\t413", operators_table)
        self.assertIn("[\t506", delimiters_table)
        self.assertIn("]\t507", delimiters_table)

    def test_preprocessor_removes_comments_but_preserves_hash_terminator(self) -> None:
        source = "// line comment\nvalue := 3; /* block comment */ #"

        preprocessed = self.preprocessor.preprocess(source)

        self.assertEqual("value := 3; #", preprocessed.text)
        self.assertEqual([], preprocessed.errors)

    def test_nested_block_comments_are_supported_in_extended_spec(self) -> None:
        source = "value := 1; /* outer /* inner */ still outer */ value += 2; #"

        preprocessed = self.preprocessor.preprocess(source)

        self.assertEqual("value := 1; value += 2; #", preprocessed.text)
        self.assertEqual([], preprocessed.errors)

    def test_basic_spec_can_be_loaded_without_changing_core_lexer(self) -> None:
        basic_spec = LanguageSpecLoader(BASIC_SPEC_PATH).load()
        source = (FIXTURE_ROOT / "inputs" / "valid_program.mini").read_text(encoding="utf-8")

        result = MiniLexer(basic_spec).analyze(SourcePreprocessor(basic_spec).preprocess(source))

        self.assertEqual([], result.errors)
        self.assertIn("numeric_constants", result.symbol_tables)
        self.assertNotIn("string_constants", result.symbol_tables)

    def test_literal_errors_include_context_lines(self) -> None:
        source = (FIXTURE_ROOT / "inputs" / "literal_error_program.mini").read_text(encoding="utf-8")

        result = self.lexer.analyze(self.preprocessor.preprocess(source))
        ResultReporter().write(result, self.temp_dir)
        rendered = (self.temp_dir / "lexical_errors.txt").read_text(encoding="utf-8")

        self.assertEqual(4, len(result.errors))
        self.assertIn("Error[UnterminatedString]", rendered)
        self.assertIn("text := \"unterminated", rendered)
        self.assertIn("^", rendered)
        self.assertIn("Error[InvalidNumericLiteral]: Invalid hexadecimal literal '0xG1'", rendered)
        self.assertIn("Error[InvalidNumericLiteral]: Invalid floating-point literal '3.1e+'", rendered)
        self.assertIn("Error[InvalidCharacterLiteral]: Invalid character literal ''ab''", rendered)

    def test_state_graph_generator_reflects_enabled_literal_types(self) -> None:
        dot = StateGraphGenerator().generate(self.spec)
        basic_dot = StateGraphGenerator().generate(LanguageSpecLoader(BASIC_SPEC_PATH).load())

        self.assertIn("string_open", dot)
        self.assertIn("char_open", dot)
        self.assertIn("nested", dot)
        self.assertNotIn("string_open", basic_dot)
        self.assertNotIn("char_open", basic_dot)


if __name__ == "__main__":
    unittest.main()
