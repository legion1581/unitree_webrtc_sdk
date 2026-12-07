# Obstacles Avoid · Go2

Lidar-based obstacle avoidance, and driving the robot through the avoidance planner.

| | |
|---|---|
| Service | `obstacles_avoid` (`rt/api/obstacles_avoid/request`) |
| Client | `unitree_webrtc_sdk.go2.obstacles_avoid.obstacles_avoid_client.ObstaclesAvoidClient` |
| Async twin | `AsyncObstaclesAvoidClient` (the `Move*` methods are plain methods in both) |
| Constants | `unitree_webrtc_sdk.go2.obstacles_avoid.obstacles_avoid_api` |
| API version | `1.0.0.2` (answers `GetServerApiVersion`) |

Every request returns code 0. The robot must be standing in a walking mode for the `Move*` commands to have an effect.

## API overview

| Method | api_id | Parameter JSON | Returns | Reply |
|---|---|---|---|---|
| `SwitchSet(on)` | 1001 | `{"enable": bool}` | code | yes |
| `SwitchGet()` | 1002 | – | `(code, bool)` | yes |
| `Move(vx, vy, vyaw)` | 1003 | `{"x": vx, "y": vy, "yaw": vyaw, "mode": 0}` | code | no |
| `MoveToIncrementPosition(x, y, yaw)` | 1003 | `{"x", "y", "yaw", "mode": 1}` | code | no |
| `MoveToAbsolutePosition(x, y, yaw)` | 1003 | `{"x", "y", "yaw", "mode": 2}` | code | no |
| `UseRemoteCommandFromApi(isRemoteCommandsFromApi)` | 1004 | `{"is_remote_commands_from_api": bool}` | code | yes |

The service reads every key of the parameter, so all of them must be present. The client always sends the full set.

## Methods

### SwitchSet(on) / SwitchGet()

Turns obstacle avoidance on or off, and reads the switch. The state is also published in `rt/multiplestate` (`obstaclesAvoidSwitch`).

### UseRemoteCommandFromApi(isRemoteCommandsFromApi)

`True`: the avoidance planner takes its motion from the `Move*` commands below instead of the remote's sticks. `Move*` commands have no effect until this is `True`. Set it back to `False` when you are done, so the remote works again.

### Move(vx, vy, vyaw)

Velocity command through the avoidance planner (body frame). Official limits: x ±1.5 m/s, y ±1.0 m/s, yaw ±1.57 rad/s. The planner slows down and steers around obstacles. No reply. **Send it continuously** (the example uses 50 Hz). Send `Move(0, 0, 0)` to stop.

### MoveToIncrementPosition(x, y, yaw)

Relative goal in the body frame. Official limits: x and y ±2.0 m, yaw ±1.57 rad. No reply.

### MoveToAbsolutePosition(x, y, yaw)

Absolute goal (m, m, rad) in the odometry (world) frame, the frame of `rt/utlidar/robot_pose`. No reply.

The constants `OBSTACLES_AVOID_MOVE_MODE_VELOCITY` (0), `..._INCREMENT_POSITION` (1) and `..._ABSOLUTE_POSITION` (2) are the `mode` values.

## Example

```python
import time
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.go2.obstacles_avoid.obstacles_avoid_client import ObstaclesAvoidClient

conn = RobotConnection.from_env().connect()
ChannelFactoryInitialize(conn)

oa = ObstaclesAvoidClient()
oa.SetTimeout(3.0)
oa.Init()

oa.SwitchSet(True)
print(oa.SwitchGet())                  # (0, True)
oa.UseRemoteCommandFromApi(True)       # follow Move() instead of the remote
try:
    t0 = time.time()
    while time.time() - t0 < 3.0:      # 0.3 m/s forward for 3 s, avoiding obstacles
        oa.Move(0.3, 0.0, 0.0)
        time.sleep(0.02)
    oa.Move(0.0, 0.0, 0.0)
finally:
    oa.UseRemoteCommandFromApi(False)
conn.close()
```

## Related

- `SportClient.FreeAvoid(True)` and `SportClient.SwitchAvoidMode()` control avoidance inside the AI walking modes ([Sport](sport.md#ai-modes)).
- Selecting the motion mode `mcf` starts this service ([Motion Switcher](motion-switcher.md)).
