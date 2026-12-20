"""Configuration loading for deterministic DynNav experiments."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True, slots=True)
class DynNavConfig:
    """Runtime configuration for planning and benchmarking."""

    seed: int = 0
    width: int = 48
    height: int = 48
    obstacle_density: float = 0.18
    unknown_fraction: float = 0.25
    risk_weight: float = 4.0
    cvar_alpha: float = 0.9
    returnability_weight: float = 1.5
    max_expansions: int = 10000
    n_scenarios: int = 20

    @classmethod
    def from_yaml(cls, path: str | Path) -> DynNavConfig:
        """Load configuration from a YAML file."""
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        if data is None:
            data = {}
        if not isinstance(data, dict):
            raise ValueError("configuration root must be a mapping")
        unsupported_hazard_keys = [
            key
            for key in data
            if isinstance(key, str)
            and ("correlated" in key.lower() or "joint" in key.lower())
            and ("hazard" in key.lower() or "closure" in key.lower())
        ]
        if unsupported_hazard_keys:
            raise ValueError(
                "correlated hazard configuration is not supported by DynNavConfig: "
                f"{sorted(unsupported_hazard_keys)}"
            )
        return cls(
            **{key: value for key, value in data.items() if key in cls.__annotations__}
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a serializable dictionary representation."""
        return {field: getattr(self, field) for field in self.__annotations__}
