# ================================================================
# Real World Dataset Loader
# Υποστηρίζει raw CSV logs -> standardized drift dataset
# ================================================================

import os
import pandas as pd
import numpy as np


class RealWorldDatasetLoader:

    def __init__(self, csv_path: str):
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Dataset not found: {csv_path}")

        self.df = pd.read_csv(csv_path)
        print(f"[RW-INFO] Loaded dataset: {self.df.shape[0]} samples, {len(self.df.columns)} columns")

    def normalize_column(self, col, fit_rows):
        if type(fit_rows) is not int or not 0 < fit_rows < len(self.df):
            raise ValueError("fit_rows must leave nonempty reference and evaluation partitions")
        values = self.df[col].values.astype(np.float64)
        if not np.isfinite(values).all():
            raise ValueError(f"Nonfinite feature: {col}")
        reference = values[:fit_rows]
        with np.errstate(over='ignore', invalid='ignore', divide='ignore'):
            m = np.mean(reference)
            s = np.std(reference) + 1e-8
            normalized = ((values - m) / s).astype(np.float32)
        if not np.isfinite(m) or not np.isfinite(s) or not np.isfinite(normalized).all():
            raise ValueError(f'Nonfinite normalization: {col}')
        return normalized

    def build_feature_matrix(
        self,
        feature_cols,
        target_col,
        *,
        fit_rows=None,
    ):
        if fit_rows is None:
            fit_rows = int(0.4 * len(self.df))
        if type(fit_rows) is not int or not 0 < fit_rows < len(self.df):
            raise ValueError("fit_rows must leave nonempty reference and evaluation partitions")
        if target_col not in self.df.columns:
            raise ValueError(f"Target column {target_col} not found")

        feature_cols = tuple(feature_cols)
        if not feature_cols or len(set(feature_cols)) != len(feature_cols):
            raise ValueError('Features must be nonempty and unique')
        if target_col in feature_cols:
            raise ValueError('Target column must not be used as a feature')

        for c in feature_cols:
            if c not in self.df.columns:
                raise ValueError(f"Missing feature column: {c}")

        X = np.stack([self.normalize_column(c, fit_rows) for c in feature_cols], axis=1)
        y = self.df[target_col].values.astype(np.float32)

        if not np.isfinite(y).all():
            raise ValueError("Nonfinite target")

        print(f"[RW-INFO] Built dataset: X={X.shape}, y={y.shape}")
        return X, y
