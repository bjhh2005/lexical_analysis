from __future__ import annotations

from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parent
SRC_ROOT = PACKAGE_ROOT.parent
PROJECT_ROOT = SRC_ROOT.parent
CONFIG_ROOT = PROJECT_ROOT / "configs"
SPEC_ROOT = CONFIG_ROOT / "specs"
DOCS_ROOT = PROJECT_ROOT / "docs"
EXAMPLES_ROOT = PROJECT_ROOT / "examples"
TESTS_ROOT = PROJECT_ROOT / "tests"
DEFAULT_SPEC_PATH = SPEC_ROOT / "extended_mini_language_spec.json"

