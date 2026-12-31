"""Write the window layouts used only while a mission is recorded.

Gazebo shows the scene without panels, from a camera that sees the whole arena.
RViz shows the robot's own configuration without docks and frame labels.
"""
import argparse
from pathlib import Path

import yaml

HIDDEN = """<gz-gui>
      <property key="state" type="string">floating</property>
      <property key="showTitleBar" type="bool">false</property>
      <property key="resizable" type="bool">false</property>
      <property key="width" type="double">5</property>
      <property key="height" type="double">5</property>
    </gz-gui>"""
GAZEBO = f"""<?xml version="1.0"?>
<window>
  <width>640</width><height>660</height>
  <menus><drawer default="false"></drawer></menus>
  <dialog_on_exit>false</dialog_on_exit>
</window>
<plugin filename="MinimalScene" name="3D View">
  <gz-gui>
    <title>3D View</title>
    <property type="bool" key="showTitleBar">false</property>
    <property type="string" key="state">docked</property>
  </gz-gui>
  <engine>ogre2</engine>
  <scene>scene</scene>
  <ambient_light>0.4 0.4 0.4</ambient_light>
  <background_color>0.8 0.8 0.8</background_color>
  <camera_pose>0 -3.5 4.9 0 0.98 1.5708</camera_pose>
</plugin>
<plugin filename="GzSceneManager" name="Scene Manager">{HIDDEN}</plugin>
"""


def rviz_view(config):
    """Return a copy of a robot's RViz configuration with only the map view visible."""
    manager = config["Visualization Manager"]
    for display in manager["Displays"]:
        if display["Class"].endswith("/TF"):
            display["Enabled"] = False
    manager["Views"]["Current"].update({"Scale": 95, "X": 0, "Y": 0, "Angle": 0})
    config["Panels"] = []
    config["Window Geometry"] = {"Hide Left Dock": True, "Hide Right Dock": True, "Width": 640, "Height": 660, "X": 640, "Y": 0}
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rviz", type=Path, required=True, help="the robot's own robot.rviz")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "gazebo.config").write_text(GAZEBO)
    (args.out / "recording.rviz").write_text(yaml.safe_dump(rviz_view(yaml.safe_load(args.rviz.read_text())), sort_keys=False))


if __name__ == "__main__":
    main()
