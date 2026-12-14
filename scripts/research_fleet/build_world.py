"""Write a self-contained SDF world and ros_gz_bridge configuration."""
import argparse
import json
from pathlib import Path

from fleet_common import bridge_config, registry, world


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--render-sensors", action="store_true")
    args = parser.parse_args()
    robots = registry(args.ids)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "world.sdf").write_text(world(robots, args.render_sensors) + "\n")
    # JSON is a valid YAML representation accepted by yaml-cpp.
    (args.out / "bridge.yaml").write_text(json.dumps(bridge_config(robots, args.render_sensors), indent=2) + "\n")


if __name__ == "__main__":
    main()
