import numpy as np


class ICP:
    def run(self, A, B, iterations=20):
        """
        A: source points (Nx2)
        B: target points (Nx2)
        """
        A, B = np.asarray(A, dtype=float), np.asarray(B, dtype=float)
        if any(p.ndim != 2 or p.shape[1] != 2 or len(p) < 2 or not np.all(np.isfinite(p)) for p in (A, B)):
            raise ValueError("expected finite point clouds with at least two 2-D points")
        T = np.eye(3)

        for _ in range(iterations):
            # manual nearest neighbors (χωρίς sklearn)
            B_matched = []
            for a in A:
                dists = np.linalg.norm(B - a, axis=1)
                j = np.argmin(dists)
                B_matched.append(B[j])
            B_matched = np.array(B_matched)

            A_mean = A.mean(axis=0)
            B_mean = B_matched.mean(axis=0)

            H = (A - A_mean).T @ (B_matched - B_mean)
            U, _, Vt = np.linalg.svd(H)
            R = Vt.T @ U.T
            if np.linalg.det(R) < 0:
                Vt[-1, :] *= -1
                R = Vt.T @ U.T
            t = B_mean - R @ A_mean

            step = np.eye(3)
            step[:2,:2] = R
            step[:2, 2] = t
            T = step @ T

            # apply transform
            A = (R @ A.T).T + t

        return T
