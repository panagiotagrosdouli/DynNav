"""C27 Recoverability Theory — package re-export."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference"))

from research import evaluate, main  # noqa: E402

__all__ = ["evaluate", "main"]
