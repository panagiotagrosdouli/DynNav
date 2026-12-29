import numpy as np


def _wrap_angle(angle):
    return (angle + np.pi) % (2 * np.pi) - np.pi


def _covariance_psd(matrix, scale=None):
    """Repair roundoff-level negative eigenvalues; reject invalid covariance."""
    if not np.all(np.isfinite(matrix)):
        raise ValueError("covariance must be finite")
    symmetric = matrix * 0.5 + matrix.T * 0.5
    values, vectors = np.linalg.eigh(symmetric)
    magnitude = max(float(np.max(np.abs(values))), scale or 0.0)
    tolerance = 128 * np.finfo(float).eps * magnitude
    if values[0] < -tolerance:
        raise ValueError("covariance is materially indefinite")
    if values[0] < 0:
        symmetric = (vectors * np.maximum(values, 0.0)) @ vectors.T
        symmetric = symmetric * 0.5 + symmetric.T * 0.5
    return symmetric


class UKFStateEstimator:
    """
    UKF για διαφορικό / unicycle ρομπότ με state:
    x = [x, y, theta, v, omega]^T

    - predict(): prediction βήμα με motion model
    - update_vo(z): VO μέτρηση [x, y, theta]
    - update_imu(z): IMU μέτρηση [theta, omega]
    - update_odom(z): odom μέτρηση [v, omega]
    """

    def __init__(self, dt,
                 process_noise_std,  # dict: pos, theta, v, omega
                 vo_noise_std,       # dict: x, y, theta
                 imu_noise_std,      # dict: theta, omega
                 odom_noise_std):    # dict: v, omega
        if not np.isfinite(dt) or dt < 0:
            raise ValueError("dt must be finite and nonnegative")
        for noise, keys in (
            (process_noise_std, ("pos", "theta", "v", "omega")),
            (vo_noise_std, ("x", "y", "theta")),
            (imu_noise_std, ("theta", "omega")),
            (odom_noise_std, ("v", "omega")),
        ):
            for key in keys:
                value = float(noise[key])
                if not np.isfinite(value) or value < 0 or value > np.sqrt(np.finfo(float).max):
                    raise ValueError(f"invalid noise standard deviation: {key}")
        self.dt = dt

        # State: [x, y, theta, v, omega]^T
        self.n = 5
        self.x = np.zeros((self.n, 1))   # αρχική κατάσταση
        self.P = np.eye(self.n) * 1e-3   # μικρή αρχική διασπορά

        # Process noise covariance Q
        q_pos   = process_noise_std["pos"]**2
        q_theta = process_noise_std["theta"]**2
        q_v     = process_noise_std["v"]**2
        q_omega = process_noise_std["omega"]**2
        self.Q = np.diag([q_pos, q_pos, q_theta, q_v, q_omega])

        # Measurement noise matrices
        self.R_vo = np.diag([
            vo_noise_std["x"]**2,
            vo_noise_std["y"]**2,
            vo_noise_std["theta"]**2,
        ])

        self.R_imu = np.diag([
            imu_noise_std["theta"]**2,
            imu_noise_std["omega"]**2,
        ])

        self.R_odom = np.diag([
            odom_noise_std["v"]**2,
            odom_noise_std["omega"]**2,
        ])

        # UKF parameters (scaled unscented transform)
        self.alpha = 1e-3
        self.beta = 2.0
        self.kappa = 0

        self.lam = self.alpha**2 * (self.n + self.kappa) - self.n

        # Weights for sigma points
        self.Wm = np.full(2 * self.n + 1, 1.0 / (2 * (self.n + self.lam)))
        self.Wc = np.full(2 * self.n + 1, 1.0 / (2 * (self.n + self.lam)))
        self.Wm[0] = self.lam / (self.n + self.lam)
        self.Wc[0] = self.lam / (self.n + self.lam) + (1 - self.alpha**2 + self.beta)

    # ----------------- Μοντέλο κίνησης -----------------

    def _motion_model(self, x, dt):
        """
        Unicycle model:
        x_{k+1} = x_k + v cos(theta) dt
        y_{k+1} = y_k + v sin(theta) dt
        theta_{k+1} = theta_k + omega dt
        v, omega constant
        """
        x_pos, y_pos, theta, v, omega = x.flatten()

        x_pos_new = x_pos + v * np.cos(theta) * dt
        y_pos_new = y_pos + v * np.sin(theta) * dt
        theta_new = theta + omega * dt

        # wrap angle στο [-pi, pi]
        theta_new = (theta_new + np.pi) % (2 * np.pi) - np.pi

        return np.array([[x_pos_new],
                         [y_pos_new],
                         [theta_new],
                         [v],
                         [omega]])

    # --------------- Sigma points generation ---------------

    def _sigma_points(self, x, P):
        n = self.n
        lam = self.lam
        P = _covariance_psd(P)
        try:
            S = np.linalg.cholesky((n + lam) * P)
        except np.linalg.LinAlgError:
            # Singular PSD covariance has a valid spectral square root.
            values, vectors = np.linalg.eigh(P)
            S = vectors * np.sqrt((n + lam) * np.maximum(values, 0.0))

        sigma_points = np.zeros((2 * n + 1, n))
        sigma_points[0] = x.flatten()
        for i in range(n):
            sigma_points[i + 1]     = x.flatten() + S[:, i]
            sigma_points[i + 1 + n] = x.flatten() - S[:, i]

        return sigma_points

    # ----------------- Prediction step -----------------

    def predict(self):
        if not np.isfinite(self.dt) or self.dt < 0:
            raise ValueError("dt must be finite and nonnegative")
        if self.dt == 0:
            return
        sigma_points = self._sigma_points(self.x, self.P)

        # προώθηση sigma points μέσα από το motion model
        sigma_points_pred = np.zeros_like(sigma_points)
        for i, sp in enumerate(sigma_points):
            sigma_points_pred[i] = self._motion_model(sp.reshape(-1, 1), self.dt).flatten()

        # predicted mean
        x_pred = np.sum(self.Wm.reshape(-1, 1) * sigma_points_pred, axis=0).reshape(-1, 1)

        reference = sigma_points_pred[0, 2]
        x_pred[2, 0] = _wrap_angle(reference + self.Wm @ _wrap_angle(sigma_points_pred[:, 2] - reference))

        # predicted covariance
        P_pred = np.zeros((self.n, self.n))
        for i, sp in enumerate(sigma_points_pred):
            dx = (sp.reshape(-1, 1) - x_pred)
            # wrap για theta
            dx[2, 0] = (dx[2, 0] + np.pi) % (2 * np.pi) - np.pi
            P_pred += self.Wc[i] * (dx @ dx.T)

        P_pred += self.Q

        P_pred = _covariance_psd(P_pred)
        self.x = x_pred
        self.P = P_pred

    # ----------------- Generic update -----------------

    def _update_generic(self, z, h_func, R, m, angle_index=None):
        """
        Γενικό update για οποιοδήποτε αισθητήρα.
        z: measurement (m x 1)
        h_func: h(x) measurement model
        R: measurement covariance (m x m)
        m: dimension μέτρησης
        """
        z = np.asarray(z, dtype=float).reshape(m, 1)
        if not np.all(np.isfinite(z)):
            raise ValueError("measurement must be finite")
        sigma_points = self._sigma_points(self.x, self.P)

        # prediction στο measurement space
        Z_sigma = np.zeros((2 * self.n + 1, m))
        for i, sp in enumerate(sigma_points):
            Z_sigma[i] = h_func(sp.reshape(-1, 1)).flatten()

        # predicted measurement mean
        z_pred = np.sum(self.Wm.reshape(-1, 1) * Z_sigma, axis=0).reshape(-1, 1)

        if angle_index is not None:
            reference = Z_sigma[0, angle_index]
            z_pred[angle_index, 0] = _wrap_angle(reference + self.Wm @ _wrap_angle(Z_sigma[:, angle_index] - reference))

        # innovation covariance
        S = np.zeros((m, m))
        for i, zp in enumerate(Z_sigma):
            dz = zp.reshape(-1, 1) - z_pred
            if angle_index is not None:
                dz[angle_index, 0] = _wrap_angle(dz[angle_index, 0])
            S += self.Wc[i] * (dz @ dz.T)
        S += R

        # cross-covariance
        Pxz = np.zeros((self.n, m))
        for i, sp in enumerate(sigma_points):
            dx = sp.reshape(-1, 1) - self.x
            dz = Z_sigma[i].reshape(-1, 1) - z_pred
            dx[2, 0] = _wrap_angle(dx[2, 0])
            if angle_index is not None:
                dz[angle_index, 0] = _wrap_angle(dz[angle_index, 0])
            Pxz += self.Wc[i] * (dx @ dz.T)

        # Kalman gain
        K = np.linalg.solve(S.T, Pxz.T).T

        # update
        y = z - z_pred
        if angle_index is not None:
            y[angle_index, 0] = _wrap_angle(y[angle_index, 0])
        x_new = self.x + K @ y
        x_new[2, 0] = _wrap_angle(x_new[2, 0])
        P_new = _covariance_psd(
            self.P - K @ S @ K.T, scale=float(np.linalg.norm(self.P, ord=2))
        )
        self.x = x_new
        self.P = P_new

    # ----------------- Ειδικά updates ανά αισθητήρα -----------------

    def update_vo(self, z_vo):
        """
        VO μέτρηση: z_vo = [x, y, theta]
        """
        def h_vo(x):
            return np.array([[x[0, 0]],
                             [x[1, 0]],
                             [x[2, 0]]])
        self._update_generic(z_vo, h_vo, self.R_vo, 3, angle_index=2)

    def update_imu(self, z_imu):
        """
        IMU μέτρηση: z_imu = [theta, omega]
        """
        def h_imu(x):
            return np.array([[x[2, 0]],
                             [x[4, 0]]])
        self._update_generic(z_imu, h_imu, self.R_imu, 2, angle_index=0)

    def update_odom(self, z_odom):
        """
        Odometry μέτρηση: z_odom = [v, omega]
        """
        def h_odom(x):
            return np.array([[x[3, 0]],
                             [x[4, 0]]])
        self._update_generic(z_odom, h_odom, self.R_odom, 2)
