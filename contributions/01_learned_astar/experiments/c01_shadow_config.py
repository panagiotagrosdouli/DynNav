"""Generate a separate Nav2 configuration with explicit planning-only C01 IDs.

No ROS connection, no launch, no actuation. The existing default planner remains.
"""
import argparse
from copy import deepcopy
from pathlib import Path

import yaml


def add_shadow_plugins(base):
    result=deepcopy(base)
    params=result["planner_server"]["ros__parameters"]
    ids=params["planner_plugins"]
    if not isinstance(ids,list) or not ids or any(not isinstance(i,str) for i in ids):
        raise ValueError("invalid existing planner_plugins")
    for name,learned in (("C01",True),("C01Manhattan",False)):
        if name in ids or name in params:
            raise ValueError(f"planner ID already configured: {name}")
        ids.append(name)
        params[name]={"plugin":"dynnav_nav2_cpp::C01ErgoPlanner","learned":learned}
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    if args.base.resolve()==args.output.resolve():
        parser.error("refusing to overwrite original configuration")
    result=add_shadow_plugins(yaml.safe_load(args.base.read_text()))
    with args.output.open("x") as stream:
        yaml.safe_dump(result,stream,sort_keys=False)

if __name__=="__main__":
    main()
