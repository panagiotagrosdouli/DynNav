import numpy as np
from scipy.optimize import linprog, minimize
from bounded_sampled_shield import project_velocity


def main():
    rng = np.random.default_rng(180026)
    counts = dict(cases=240, feasible=0, infeasible=0, initial_uncertified=0,
                  oracle_mismatch=0, worst_objective_gap=0., min_bound_m=None)
    for i in range(counts['cases']):
        pos = np.zeros(2)
        desired = rng.uniform(-1.5, 1.5, 2)
        angles = rng.uniform(-np.pi, np.pi, 1 + i % 5)
        distance = rng.uniform(.25, 1.5, len(angles))
        if i % 6 == 0:
            angles = np.array([0., np.pi]) + rng.uniform(-.02, .02, 2)
            distance = rng.uniform(.431, .439, 2)
        obstacles = np.column_stack((np.cos(angles), np.sin(angles))) * distance[:, None]
        cfg = dict(radius=.4, dt=.2, max_axis_speed=.6, position_error=.03, obstacle_speed=.2)
        u, receipt = project_velocity(desired, pos, obstacles, **cfg)
        assert receipt['actuation_authorized'] is False
        if np.any(distance < .43):
            assert u is None and receipt['reason'] == 'initial_state_not_certified'
            counts['initial_uncertified'] += 1
            continue
        a = -obstacles / distance[:, None]
        b = (.43 - distance) / .2 + .2 + 1e-8
        lp = linprog(np.zeros(2), A_ub=-a, b_ub=-b, bounds=[(-.6,.6)]*2, method='highs')
        if not lp.success:
            assert lp.status == 2 and u is None
            counts['infeasible'] += 1
            continue
        assert u is not None and receipt['feasible']
        opt = minimize(lambda v: np.sum((v-desired)**2), lp.x,
                       jac=lambda v: 2*(v-desired), method='SLSQP', bounds=[(-.6,.6)]*2,
                       constraints=[dict(type='ineq',fun=lambda v:a@v-b,jac=lambda v:a)],
                       options=dict(ftol=1e-12,maxiter=300))
        assert opt.success, opt.message
        gap = abs(np.sum((u-desired)**2)-opt.fun)
        assert gap < 1e-7
        counts['worst_objective_gap'] = max(counts['worst_objective_gap'], float(gap))
        bound = receipt['min_separation_lower_bound_m']
        assert bound >= .4-1e-12 and np.max(np.abs(u)) <= .6
        counts['min_bound_m'] = bound if counts['min_bound_m'] is None else min(counts['min_bound_m'],bound)
        counts['feasible'] += 1
    # Explicit infeasibility: two opposite obstacles at the inflated boundary.
    u, r = project_velocity([0,0],[0,0],[[.43,0],[-.43,0]],radius=.4,dt=.2,max_axis_speed=.6,position_error=.03,obstacle_speed=.2)
    assert u is None and not r['feasible']
    for obstacles in ([1., 2.], [[1., 2., 3.]], [[float('nan'), 0.]]):
        try:
            project_velocity([0,0],[0,0],obstacles,**cfg)
        except ValueError:
            pass
        else:
            raise AssertionError('malformed obstacle accepted')
    print(counts)
    return counts


if __name__ == '__main__':
    main()
