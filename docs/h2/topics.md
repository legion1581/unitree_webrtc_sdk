# Topics · H2

Every topic the H2 `webrtc_bridge` forwards on the data channel, with its fields. For how to subscribe, see [Topics and Streams](../topics-and-streams.md).

```python
from unitree_webrtc_sdk import ChannelSubscriber

sub = ChannelSubscriber("rt/sportmodestate")     # DDS name; forwarded as rt/lf/sportmodestate
sub.Init(lambda msg: print(msg.fsm_id))
```

**Payload kinds.** *Struct* topics arrive as `Msg` objects with the DDS field names. *String* topics arrive as a Python `str`, usually JSON text; decode them with `json.loads`.

## Overview

| Topic (subscribe as) | Bridge name | Kind | Content | Details |
|---|---|---|---|---|
| `rt/sportmodestate` | `rt/lf/sportmodestate` | struct | Current FSM state | [below](#rtsportmodestate) |
| `rt/lowstate` | `rt/lf/lowstate` | struct | IMU and motor states | [below](#rtlowstate) |
| `rt/lf/bmsstate` | | struct | Battery | [below](#rtlfbmsstate) |
| `rt/lf/mainboardstate` | | struct | Main board temperature, fans | [below](#rtlfmainboardstate) |
| `rt/lf/secondary_imu` | | struct | Second IMU | [below](#rtlfsecondary_imu) |
| `rt/lf/battery_alarm` | | string | Battery alarm text | |
| `rt/arm/action/state` | | string (JSON) | Current gesture, 10 Hz while one runs | [Arm](arm.md#action-state-topic) |
| `rt/audio_msg/filter` | | string (JSON) | Speaker playback start / end | [Audio & VUI](audio.md#playback-state-topic) |
| `rt/gptflowfeedback` | | string (JSON) | Voice assistant answers | [GPT](gpt.md#rtgptflowfeedback) |
| `rt/servicestate` | | string | Service status reports | [Robot State](robot-state.md) |
| `rt/selftest` | | string | Self-test output lines | [Bash Runner](bash-runner.md#self-test) |

`ChannelSubscriber("rt/lowstate")` and `ChannelSubscriber("rt/sportmodestate")` are translated to the `rt/lf/` names. Subscribe to the other `rt/lf/` topics by their bridge name.

Topics that clients publish:

| Topic | Payload | Helper |
|---|---|---|
| `rt/wirelesscontroller` | `{"lx", "ly", "rx", "ry", "keys"}` | [Wireless Controller](wireless-controller.md) |

## rt/sportmodestate

Subscribe as `rt/sportmodestate`; the bridge forwards `rt/lf/sportmodestate` at about 15 Hz. It is the only confirmation of a `SetFsmId`, which always answers 0.

| Field | Type | Description |
|---|---|---|
| `fsm_id` | int | Current FSM state, see [Loco: FSM states](loco.md#fsm-states) |
| `fsm_mode` | int | 0 free for a state change, 1 busy (dance, get-up, handshake) |
| `task_id` | int | Current upper-body task (`SetTaskId`, handshake) |
| `task_time` | float | Time of the current task |

`LocoStateMonitor` ([Loco](loco.md#locostatemonitor)) wraps this topic.

## rt/lowstate

Subscribe as `rt/lowstate`; the bridge forwards the low-rate copy `rt/lf/lowstate` (about 1 Hz).

| Field | Type | Description |
|---|---|---|
| `imu_state` | struct | Main IMU, see [IMU state](#imu-state) |
| `motor_state` | list of struct | 35 entries; the first 31 are the joints in the robot's joint order (legs, waist, arms, head last) |
| `motor_state[i].mode` | int | Motor mode |
| `motor_state[i].q` | float | Joint position, rad |
| `motor_state[i].dq` | float | Joint velocity, rad/s |
| `motor_state[i].ddq` | float | Joint acceleration, rad/s² |
| `motor_state[i].tau_est` | float | Estimated torque, N·m |
| `motor_state[i].temperature` | | Motor temperature, °C |
| `motor_state[i].vol` | float | Motor voltage, V |
| `motor_state[i].sensor` | | Raw sensor values |
| `motor_state[i].motorstate` | int | Motor status (0 = no error) |
| `mode_pr` | int | Ankle control mode |
| `mode_machine` | int | Body variant; 1 on H2 |
| `tick` | int | Counter |
| `wireless_remote` | list of int | Raw state of the physical remote |

Use `msg.keys()` to see everything a message carries.

```python
def on_low(msg):
    print("rpy", msg.imu_state.rpy, "temps", [m.temperature for m in msg.motor_state[:6]])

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

## rt/lf/bmsstate

| Field | Description |
|---|---|
| `soc` | Charge, % |
| `soh` | Battery health, % |
| `current` | Current, mA |
| `bmsvoltage` | Battery voltage values |
| `cell_vol` | Cell voltages |
| `temperature` | Battery temperatures |
| `cycle` | Charge cycles |
| `version_high`, `version_low`, `bmsstate`, ... | Further battery-management fields |

```python
ChannelSubscriber("rt/lf/bmsstate").Init(lambda m: print("battery", m.soc, "%", m.current, "mA"))
```

## rt/lf/mainboardstate

| Field | Description |
|---|---|
| `fan_state` | Fan states |
| `temperature` | Main board temperatures |
| `value` | Board measurement values |
| `state` | Board state flags |

## rt/lf/secondary_imu

The second IMU, with the fields of [IMU state](#imu-state).

## Not available over WebRTC

| DDS topic | Reason / alternative |
|---|---|
| `rt/lowcmd` | Not forwarded; low-level control needs DDS |
| `rt/arm_sdk`, `rt/user_lowcmd` | Not forwarded; use the [Arm](arm.md) gestures |
| `rt/lowstate`, `rt/sportmodestate` at full rate | Only the low-rate `lf` copies are forwarded |
| Lidar and point-cloud topics | Not forwarded |
| Dex3 hand commands (`rt/dex3/*/cmd`) | Not forwarded |
| `rt/audiohub/player/state` | Does not exist on H2; use `rt/audio_msg/filter` |
| `rt/multiplestate` | Does not exist on H2; read the values with the [Audio & VUI](audio.md) getters |
| `rt/config_change_status` | Not forwarded; poll `ConfigClient.Meta` |

H2 has no camera or audio tracks over WebRTC.
