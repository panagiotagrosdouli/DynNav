"""C11 Iris: contribution-owned, read-only simulation diagnostic."""
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
sys.path.insert(0,str(HERE.parents[2]/"scripts/dedicated_robot"))
sys.path.insert(0,str(HERE.parent))
from local_research_inputs import run, scan_arrays
import json
from dataclasses import asdict


def evaluate(rows,clearance):
    from vlm_planner import VLMNavigationPlanner,VLMPlannerConfig
    frame=rows[0]["rgb"]
    h,w=frame.shape[:2]
    class FixtureTransport(VLMNavigationPlanner):
        def __init__(self,response):
            super().__init__(VLMPlannerConfig(image_resize=(w,h),require_metric_waypoint=False))
            self.response=response
            self.jpeg_length=0
        def _query_vlm(self,encoded_image):
            import base64
            raw=base64.b64decode(encoded_image,validate=True)
            if not raw.startswith(b"\xff\xd8") or not raw.endswith(b"\xff\xd9"):
                raise ValueError("native encoder did not produce JPEG")
            self.jpeg_length=len(raw)
            return self.response
    valid=dict(region="corridor",goal="inspect corridor",confidence=.9,pixel_u=w//2,pixel_v=h//2)
    fixtures=[("nominal",valid,True),("out_of_bounds",dict(valid,pixel_u=w),False),
              ("forbidden",dict(valid,goal="enter restricted room"),False),
              ("low_confidence",dict(valid,confidence=.1),False),
              ("no_response",None,False)]
    checks=[]
    for label,response,expected in fixtures:
        p=FixtureTransport(None if response is None else json.dumps(response))
        goal=p.plan(frame)
        checks.append(dict(case=label,expected_accept=expected,accepted=goal is not None,
                           encoded_jpeg_bytes=p.jpeg_length,goal=asdict(goal) if goal else None))
    return dict(passed=all(r["accepted"]==r["expected_accept"] and r["encoded_jpeg_bytes"]>0 for r in checks),
                frame_shape=[h,w,3],stamp_ns=rows[0]["stamp_ns"],checks=checks,
                scope="live Iris RGB encoded by native VLM planner; declared response fixtures, no VLM inference, depth registration or goal execution")


if __name__=="__main__":
    raise SystemExit(run("C11","rgb",evaluate))
