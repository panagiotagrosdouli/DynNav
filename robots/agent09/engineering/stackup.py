"""R1 axial packaging sensitivity, not assigned manufacturing tolerances."""
import itertools
import json
import math

# Absolute interface coordinates in mm, nominal from drivetrain_r1.py.
NOMINAL = (78.0, 94.0, 81.0, 111.0, 98.0, 118.5)


def evaluate(coords):
    face, motor_tip, coupling_in, coupling_out, axle_tip, bearing_in = coords
    return {
        'motor_engagement_mm': motor_tip-coupling_in,
        'axle_engagement_mm': coupling_out-axle_tip,
        'shaft_gap_mm': axle_tip-motor_tip,
        'face_clearance_mm': coupling_in-face,
        'bearing_clearance_mm': bearing_in-coupling_out,
    }


def screen(delta):
    if not math.isfinite(delta) or delta < 0:
        raise ValueError('finite nonnegative uncertainty required')
    rows = [evaluate(tuple(x+s*delta for x,s in zip(NOMINAL,signs)))
            for signs in itertools.product((-1,1), repeat=len(NOMINAL))]
    bounds = {k:[min(r[k] for r in rows),max(r[k] for r in rows)] for k in rows[0]}
    # Supplier maximum insertion 14.2 mm; minimum grip not verified.
    upper_insertion_ok = all(0 < bounds[k][0] and bounds[k][1] <= 14.2
                             for k in ('motor_engagement_mm','axle_engagement_mm'))
    clearances_ok = all(bounds[k][0]>0 for k in ('shaft_gap_mm','face_clearance_mm','bearing_clearance_mm'))
    return dict(assumed_independent_coordinate_error_mm=delta, corners=len(rows), bounds=bounds,
                upper_insertion_and_positive_overlap_pass=upper_insertion_ok,
                positive_clearance_pass=clearances_ok, minimum_grip='UNVERIFIED',
                manufacturing_acceptance='UNDETERMINED')


if __name__ == '__main__':
    results=[screen(d) for d in (0,.25,.5,.6,.75,1)]
    assert results[2]['upper_insertion_and_positive_overlap_pass']
    assert results[3]['upper_insertion_and_positive_overlap_pass']
    assert not results[4]['upper_insertion_and_positive_overlap_pass']
    assert results[5]['bounds']['shaft_gap_mm']==[2,6]
    assert all(r['positive_clearance_pass'] for r in results)
    print(json.dumps(results,indent=2))
