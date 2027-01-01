import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

# The original monitoring adapter imported an unqualified module that lives
# under utils/, so it failed when C08 was imported from the repository root.
_REPO = Path(__file__).resolve().parents[3]
if str(_REPO) not in sys.path:
    sys.path.insert(0,str(_REPO))
from utils.sequential_ids import CUSUMConfig, CUSUMDetector, EWMAConfig, EWMADetector, nis_from_innovation


@dataclass
class IDSState:
    nis: float
    ewma: float
    cusum: float
    alarm: bool


class SecurityMonitorCUSUM:
    """
    Wraps sequential detectors for each sensor stream.
    You provide either:
      - nis directly, OR
      - innovation nu and covariance S to compute nis.
    """

    def __init__(
        self,
        sensors: list | None = None,
        ewma_cfg: EWMAConfig | None = None,
        cusum_cfg: CUSUMConfig | None = None,
    ):
        ewma_cfg = ewma_cfg or EWMAConfig(lam=0.05)
        cusum_cfg = cusum_cfg or CUSUMConfig(k=1.5, h=20.0)
        if sensors is None:
            sensors = ["vo", "wheel"]

        self.detectors: dict[str, dict[str, object]] = {}
        for s in sensors:
            self.detectors[s] = {
                "ewma": EWMADetector(ewma_cfg),
                "cusum": CUSUMDetector(cusum_cfg),
            }

    def reset(self, sensor: str | None = None):
        if sensor is None:
            for s in self.detectors:
                self.detectors[s]["ewma"].reset()
                self.detectors[s]["cusum"].reset()
        else:
            self.detectors[sensor]["ewma"].reset()
            self.detectors[sensor]["cusum"].reset()

    def update_from_nis(self, sensor: str, nis: float) -> IDSState:
        ew = self.detectors[sensor]["ewma"].update(nis)
        cu = self.detectors[sensor]["cusum"].update(nis)
        alarm = self.detectors[sensor]["cusum"].is_alarm()
        return IDSState(nis=float(nis), ewma=float(ew), cusum=float(cu), alarm=bool(alarm))

    def update_from_innovation(self, sensor: str, nu: np.ndarray, S: np.ndarray) -> IDSState:
        # Invalid covariance must not become a low score via pseudoinverse.
        nis = nis_from_innovation(nu, S)
        return self.update_from_nis(sensor, nis)
