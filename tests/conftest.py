"""Some tests read tables that only a rebuild makes. In a fresh copy of the repository they are skipped, not failed."""
import pytest

from closecalls.geo import GOVS, ROOT

needs_govs = pytest.mark.skipif(not GOVS.exists(), reason="run `python -m closecalls.rebuild govs` first")
needs_outcomes = pytest.mark.skipif(not (GOVS.exists() and (ROOT / "data" / "interim" / "outcomes" / "traits.parquet").exists()),
                                    reason="run `python -m closecalls.rebuild outcomes` first")
