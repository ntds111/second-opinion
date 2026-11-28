"""Lets the eval tests import eval/ modules and src/tofu_redact without an installed package."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for p in (ROOT / "src", ROOT / "eval"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
