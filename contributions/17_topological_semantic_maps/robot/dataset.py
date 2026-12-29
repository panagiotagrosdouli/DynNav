"""C17 Cartographer: verify recorded-data and measured-calibration evidence."""
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/"scripts/dedicated_robot"))
from local_dataset import main

if __name__=="__main__":
    raise SystemExit(main("C17",HERE))
