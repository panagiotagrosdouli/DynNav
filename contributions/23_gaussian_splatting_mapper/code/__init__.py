"""C23 Gaussian splatting mapper — package re-export."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gaussian_splatting_map import (  # noqa: E402
    Gaussian3D,
    GSMapConfig,
    GaussianSplattingMap,
)

__all__ = [
    "Gaussian3D",
    "GSMapConfig",
    "GaussianSplattingMap",
]
