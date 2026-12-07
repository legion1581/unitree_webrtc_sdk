# Topics · Go2

Every topic the Go2 `webrtc_bridge` forwards on the data channel, with its fields. For how to subscribe, see [Topics and Streams](../topics-and-streams.md).

```python
from unitree_webrtc_sdk import ChannelSubscriber

sub = ChannelSubscriber("rt/sportmodestate")     # DDS name; forwarded as rt/lf/sportmodestate
sub.Init(lambda msg: print(msg.position, msg.error_code))
```

**Payload kinds.** *Struct* topics arrive as `Msg` objects with the DDS field names. *String* topics arrive as a Python `str`, usually JSON text; decode them with `json.loads`.

## Overview

| Topic (subscribe as) | Bridge name | Kind | Content | Details |
|---|---|---|---|---|
| `rt/lowstate` | `rt/lf/lowstate` | struct | IMU, motors, battery, foot force | [below](#rtlowstate) |
| `rt/sportmodestate` | `rt/lf/sportmodestate` | struct | Body state, odometry, motion mode | [below](#rtsportmodestate) |
| `rt/multiplestate` | | string (JSON) | Volume, brightness, speed level, switches | [below](#rtmultiplestate) |
| `rt/servicestate` | | string | Service status reports | [Robot State](robot-state.md#setreportfreqinterval-duration) |
| `rt/utlidar/voxel_map_compressed` | | struct (decoded) | Lidar voxel map | [Lidar](lidar.md) |
| `rt/utlidar/robot_pose` | | struct | Lidar odometry pose | [Lidar](lidar.md#rtutlidarrobot_pose) |
| `rt/utlidar/lidar_state` | | struct | Lidar status | [Lidar](lidar.md#rtutlidarlidar_state) |
| `rt/uwbstate` | | struct | UWB tag state | [UWB Tracking](uwb-tracking.md#rtuwbstate) |
| `rt/uwbswitch` | | struct | UWB follow switch | [UWB Tracking](uwb-tracking.md#rtuwbswitch) |
| `rt/audiohub/player/state` | | string (JSON) | Audio player state, every 250 ms | [Audio Hub](audio-hub.md#player-state-topic) |
| `rt/selftest` | | string | Self-test output lines | [Bash Runner](bash-runner.md#self-test) |
| `rt/gptflowfeedback` | | string (JSON) | Voice assistant answers | [GPT](gpt.md#rtgptflowfeedback) |
| `rt/pet/flowfeedback` | | string (JSON) | AI pet answers | [Pet](pet.md#rtpetflowfeedback) |
| `rt/public_network_status` | | string (JSON) | Internet uplink status | [4G](4g.md#network-status-topic) |
| `rt/lf/battery_alarm` | | struct | Battery alarm state; also reported in the fault list | [Error Codes](error-codes.md#robot-fault-reports) |

Topics that clients publish:

| Topic | Payload | Helper |
|---|---|---|
| `rt/wirelesscontroller` | `{"lx", "ly", "rx", "ry", "keys"}` | [Wireless Controller](wireless-controller.md) |
| `rt/utlidar/switch` | `"on"` / `"off"` | [`LidarClient.SwitchSet`](lidar.md#lidarclient) |

## rt/lowstate

Subscribe as `rt/lowstate`; the bridge forwards the low-rate copy `rt/lf/lowstate`. The message has the field names of `unitree_go::msg::dds_::LowState_`. The low-rate copy carries the monitoring fields below.

| Field | Type | Description |
|---|---|---|
| `imu_state` | struct | See [IMU state](#imu-state) |
| `motor_state` | list of struct | One entry per joint, order: FR_0, FR_1, FR_2, FL_0, FL_1, FL_2, RR_0, RR_1, RR_2, RL_0, RL_1, RL_2 (hip, thigh, calf per leg) |
| `motor_state[i].q` | float | Joint position, rad |
| `motor_state[i].temperature` | int | Motor temperature, °C |
| `motor_state[i].lost` | int | Lost-packet counter |
| `bms_state.version_high`, `bms_state.version_low` | int | Battery firmware version |
| `bms_state.soc` | int | Charge, 1..100 % |
| `bms_state.current` | int | Current, mA (positive charging, negative discharging) |
| `bms_state.cycle` | int | Charge cycles |
| `bms_state.bq_ntc` | int[2] | Battery cell temperatures (BAT1, BAT2), °C |
| `bms_state.mcu_ntc` | int[2] | Battery board temperatures (RES, MOS), °C |
| `foot_force` | int[4] | Foot contact force, raw 0..4095, order FR, FL, RR, RL |
| `temperature_ntc1` | int | Main board temperature, °C |
| `power_v` | float | Battery voltage, V |

Use `msg.keys()` to see everything a message carries.

```python
def on_low(msg):
    print("rpy", msg.imu_state.rpy, "soc", msg.bms_state.soc, "%",
          "temps", [m.temperature for m in msg.motor_state])

ChannelSubscriber("rt/lowstate").Init(on_low)
```

### IMU state

| Field | Type | Description |
|---|---|---|
| `quaternion` | float[4] | Orientation (w, x, y, z) |
| `gyroscope` | float[3] | Angular velocity, rad/s |
| `accelerometer` | float[3] | Acceleration, m/s² |
| `rpy` | float[3] | Roll, pitch, yaw, rad |
| `temperature` | int | IMU temperature, °C |

## rt/sportmodestate

Subscribe as `rt/sportmodestate`; the bridge forwards the low-rate copy `rt/lf/sportmodestate`. Fields of `unitree_go::msg::dds_::SportModeState_`:

| Field | Type | Description |
|---|---|---|
| `stamp` | struct | Time stamp (`sec`, `nanosec`) |
| `error_code` | int | **Current motion mode code under mcf.** See [Sport: current motion mode](sport.md#current-motion-mode) |
| `imu_state` | struct | See [IMU state](#imu-state) |
| `mode` | int | Always 0; the current mode is in `error_code` |
| `progress` | float | Not used |
| `gait_type` | int | Not used |
| `foot_raise_height` | float | Foot raise height, m |
| `position` | float[3] | Odometry position x, y, z, m |
| `body_height` | float | Body height, m |
| `velocity` | float[3] | Body velocity vx, vy, vz, m/s |
| `yaw_speed` | float | Yaw rate, rad/s |
| `range_obstacle` | float[4] | Obstacle distances, m |
| `foot_force` | int[4] | Foot contact force, FR, FL, RR, RL |
| `foot_position_body` | float[12] | Foot positions in the body frame (x, y, z per foot), m |
| `foot_speed_body` | float[12] | Foot velocities in the body frame, m/s |

Decode the motion mode with `SportModeMonitor` (see [Sport](sport.md#sportmodemonitor)):

```python
from unitree_webrtc_sdk.go2.sport.sport_state import SportModeMonitor

mon = SportModeMonitor().Start(lambda mode: print("mode:", mode))
```

## rt/multiplestate

A JSON string with settings the app shows:

```json
{"bodyHeight": 0.32, "brightness": 0, "footRaiseHeight": 0.09, "obstaclesAvoidSwitch": true,
 "speedLevel": 1, "uwbSwitch": false, "volume": 5}
```

| Field | Description | Set with |
|---|---|---|
| `bodyHeight` | Body height, m | |
| `brightness` | Head-light brightness 0..10 | `VuiClient.SetBrightness` |
| `footRaiseHeight` | Foot raise height, m | |
| `obstaclesAvoidSwitch` | Obstacle avoidance on/off | `ObstaclesAvoidClient.SwitchSet` |
| `speedLevel` | Speed level | `SportClient.SpeedLevel` |
| `uwbSwitch` | UWB follow on/off | `UtrackClient.SwitchSet` |
| `volume` | Speaker volume 0..10 | `VuiClient.SetVolume` |

```python
import json
ChannelSubscriber("rt/multiplestate").Init(lambda s: print(json.loads(s)["volume"]))
```

## Other forwarded topics

The bridge also forwards these. The SDK has no wrapper for them, and their payloads are delivered unchanged.

| Topics | Used for |
|---|---|
| `rt/uslam/client_command`, `rt/uslam/server_log`, `rt/uslam/frontend/cloud_world_ds`, `rt/uslam/frontend/odom`, `rt/uslam/localization/odom`, `rt/uslam/localization/cloud_world`, `rt/uslam/navigation/global_path`, `rt/qt_command`, `rt/qt_notice`, `rt/qt_add_node`, `rt/qt_add_edge`, `rt/query_result_node`, `rt/query_result_edge`, `rt/lio_sam_ros2/mapping/odometry`, `rt/pctoimage_local` | The app's lidar mapping, localisation and navigation features |
| `rt/arm_Command`, `rt/arm_Feedback` | D1 arm accessory |
| `rt/programming_actuator/command`, `rt/programming_actuator/feedback` | Not used by the programming service |
| `rt/gas_sensor` | Gas sensor accessory; nothing publishes it |

Topics the bridge uses internally (camera and audio streams, session state) are carried as media tracks or handled by the bridge itself. Use [Media](media.md) for camera and audio.

## Not available over WebRTC

| DDS topic | Reason / alternative |
|---|---|
| `rt/lowcmd` | Not forwarded; low-level control needs DDS |
| `rt/lowstate`, `rt/sportmodestate` at full rate | Only the low-rate `lf` copies are forwarded |
| `rt/utlidar/cloud`, `rt/utlidar/cloud_deskewed`, `rt/utlidar/height_map_array`, `rt/utlidar/range_info` | Not forwarded; use the voxel map |
| `rt/config_change_status` | Not forwarded; poll `ConfigClient.Meta` |
| `rt/errorlist` | Not forwarded as a topic; faults arrive through `RobotConnection.on_error` ([Error Codes](error-codes.md#robot-fault-reports)) |
