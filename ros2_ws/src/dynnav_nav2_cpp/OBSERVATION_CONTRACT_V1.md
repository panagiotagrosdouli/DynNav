# How the planner learns where the robot drove

The topic `dynnav/executed_transition` takes one step per message, in one of two forms:

```
v1|map|measurement_stamp_ns|sx:sy>tx:ty     checked
sx:sy>tx:ty                                 plain
```

**Use the checked form for new work.** The planner refuses a message with the wrong frame, a stamp that is zero, repeated, older than 1.5 s or more than 50 ms in the future, and a step between cells that do not touch. The stamp is the time of the measurement, on the same ROS clock as the planner.

The plain form stays, because the kept Gazebo experiments used it. It carries no time, so the planner cannot see that a message is old.

In both forms:

- Numbers must be plain digits. `-1:0` or `2:0junk` is refused.
- If the map changes its size, origin or resolution, the planner refuses to plan with hazards until it is configured again. The hazard cells would otherwise name other places.
- Planning again and refused messages never clear an active hazard. Only `dynnav/reset_history` does, and it has no access control.

These checks show that messages fit together. They do not show that the robot really moved.
