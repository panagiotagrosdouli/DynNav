import math


class AbstractPlanner:
    def __init__(self):
        self.max_linear_velocity = 0.6
        self.max_angular_velocity = 1.0
        self.obstacle_inflation_radius = 0.4
        self.goal_tolerance = 0.15
        self.lambda_risk = 1.0
        self.safe_mode = False

    def update_parameters(self, risk_scale, uncertainty_scale, lambda_risk, safe_mode):
        if not isinstance(safe_mode, bool):
            raise ValueError("safe_mode must be boolean")
        if not all(math.isfinite(v) for v in (risk_scale, uncertainty_scale, lambda_risk)) or risk_scale <= 0 or uncertainty_scale <= 0 or lambda_risk < 0:
            raise ValueError("invalid planner parameter scale")
        self.obstacle_inflation_radius = min(0.4 * risk_scale, 1.0)

        self.max_linear_velocity = min(0.6, max(0.1, 0.6 / risk_scale))
        self.max_angular_velocity = min(1.0, max(0.2, 1.0 / risk_scale))

        self.goal_tolerance = min(0.15 * uncertainty_scale, 0.5)

        self.lambda_risk = lambda_risk
        self.safe_mode = safe_mode

        if safe_mode:
            self.max_linear_velocity = min(self.max_linear_velocity, 0.2)
            self.max_angular_velocity = min(self.max_angular_velocity, 0.5)
            self.obstacle_inflation_radius = max(self.obstacle_inflation_radius, 0.6)

    def debug_state(self):
        return dict(
            max_linear_velocity=self.max_linear_velocity,
            max_angular_velocity=self.max_angular_velocity,
            obstacle_inflation_radius=self.obstacle_inflation_radius,
            goal_tolerance=self.goal_tolerance,
            lambda_risk=self.lambda_risk,
            safe_mode=self.safe_mode,
        )
