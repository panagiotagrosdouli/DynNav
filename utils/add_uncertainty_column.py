"""Create a labelled heuristic uncertainty proxy from a coverage CSV."""
import argparse

import numpy as np
import pandas as pd


def add_uncertainty(input_csv, output_csv):
    df = pd.read_csv(input_csv)
    if "covered" not in df:
        raise ValueError("missing covered column")
    values = pd.to_numeric(df["covered"], errors="raise").to_numpy()
    if not np.all(np.isfinite(values)) or np.any((values < 0) | (values > 1)):
        raise ValueError("coverage must be finite in [0,1]")
    df["uncertainty"] = np.where(values >= .5,.2,.8)
    df.to_csv(output_csv,index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",default="coverage_grid.csv")
    parser.add_argument("--output",default="coverage_grid_with_uncertainty.csv")
    args = parser.parse_args()
    add_uncertainty(args.input,args.output)
    print("Saved heuristic proxy, not calibrated uncertainty:",args.output)
