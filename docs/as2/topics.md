# Topics · As2

Every topic the As2 `webrtc_bridge` forwards on the data channel, with its fields. For how to subscribe, see [Topics and Streams](../topics-and-streams.md).

```python
from unitree_webrtc_sdk import ChannelSubscriber

sub = ChannelSubscriber("rt/sportmodestate")     # DDS name; forwarded as rt/lf/sportmodestate
sub.Init(lambda msg: print(msg.mode, msg.position))
```

**Payload kinds.** *Struct* topics arrive as `Msg` objects with the DDS field names. *String* topics arrive as a Python `str`, usually JSON text; decode them with `json.loads`.

## Overview

| Topic (subscribe as) | Bridge name | Kind | Content | Rate | Details |
|---|---|---|---|---|---|
| `rt/sportmodestate` | `rt/lf/sportmodestate` | struct | FSM state, odometry, velocity, IMU | 20 Hz | [below](#rtsportmodestate) |
| `rt/lowstate` | `rt/lf/lowstate` | struct | IMU and motor states | about 1 Hz | [below](#rtlowstate) |
| `rt/lf/bmsstate` | | struct | Battery | 20 Hz | [below](#rtlfbmsstate) |
| `rt/lf/mainboardstate` | | struct | Main board temperatures and values | 20 Hz | [below](#rtlfmainboardstate) |
| `rt/audiohub/player/state` | | string (JSON) | Audio hub player state | 4 Hz | [below](#rtaudiohubplayerstate) |
| `rt/servicestate` | | string | Service status reports, when enabled | on request | [Robot State](robot-state.md) |
| `rt/selftest` | | string | Self-test output lines | while a test runs | [Bash Runner](bash-runner.md) |

`ChannelSubscriber("rt/lowstate")` and `ChannelSubscriber("rt/sportmodestate")` are translated to the `rt/lf/` names. Subscribe to the other `rt/lf/` topics by their bridge name.

Topics that clients publish:

| Topic | Payload | Helper |
|---|---|---|
| `rt/wirelesscontroller` | `{"lx", "ly", "rx", "ry", "keys"}` | [Wireless Controller](wireless-controller.md) |

The bridge also forwards `rt/lf/secondary_bmsstate`, `rt/uwbstate`, `rt/gas_sensor`, `rt/public_network_status` and `rt/multiplestate`. They carry data only when the matching accessory or service is present; a standard As2 does not publish them. Read volume and brightness with the [VUI](vui.md) getters.

## rt/sportmodestate

Subscribe as `rt/sportmodestate`; the bridge forwards `rt/lf/sportmodestate` at 20 Hz. The message has the Go2 layout; As2 fills the fields below, the others stay 0.

| Field | Type | Description |
|---|---|---|
| `mode` | int | Current FSM state, see [Sport: FSM states](sport.md#fsm-states) |
| `progress` | float | Progress of the current gesture or transition |
| `position` | float[3] | Odometry position x, y, z, m (z is the body height) |
| `velocity` | float[3] | Body velocity, m/s |
| `imu_state` | struct | See [IMU state](#imu-state) |
| `error_code` | int | 0 in normal operation |
| `stamp` | struct | `sec`, `nanosec` |
| `gait_type`, `body_height`, `foot_raise_height`, `yaw_speed`, `range_obstacle`, `foot_force`, `foot_position_body`, `foot_speed_body` | | Not filled on As2 |

`SportStateMonitor` ([Sport](sport.md#sportstatemonitor)) wraps this topic.

```python
def on_state(msg):
    x, y, z = msg.position
    print("fsm", msg.mode, "pos", round(x, 2), round(y, 2), "height", round(z, 3))

ChannelSubscriber("rt/sportmodestate").Init(on_state)
```

## rt/lowstate

Subscribe as `rt/lowstate`; the bridge forwards the low-rate copy `rt/lf/lowstate` (about 1 Hz).

| Field | Type | Description |
|---|---|---|
| `imu_state` | struct | Main IMU, see [IMU state](#imu-state) |
| `motor_state` | list of struct | 35 entries; the first 12 are the leg joints, the rest are unused |
| `motor_state[i].mode` | int | Motor mode (1 = enabled) |
| `motor_state[i].q` | float | Joint position, rad |
| `motor_state[i].dq` | float | Joint velocity, rad/s |
| `motor_state[i].ddq` | float | Joint acceleration, rad/s² |
| `motor_state[i].tau_est` | float | Estimated torque, N·m |
| `motor_state[i].temperature` | int[2] | Motor temperatures, °C |
| `motor_state[i].vol` | float | Motor voltage, V |
| `motor_state[i].sensor` | int[2] | Raw sensor values |
| `motor_state[i].motorstate` | int | Motor status (0 = no error) |
| `motor_state[i].reserve` | int[4] | Reserved |
| `mode_pr` | int | Control mode |
| `mode_machine` | int | Machine type |
| `tick` | int | Counter |
| `wireless_remote` | int[40] | Raw state of the physical remote |
| `version`, `reserve`, `crc` | | Header and checksum |

Leg joint order, three joints per leg (hip, thigh, calf):

| Index | 0-2 | 3-5 | 6-8 | 9-11 |
|---|---|---|---|---|
| Leg | front right (FR) | front left (FL) | rear right (RR) | rear left (RL) |

```python
LEGS = ["FR", "FL", "RR", "RL"]

def on_low(msg):
    for leg in range(4):
        q = [round(msg.motor_state[leg * 3 + j].q, 2) for j in range(3)]
        print(LEGS[leg], q)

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
| `current` | Current, mA (negative while discharging) |
| `bmsvoltage` | Battery voltage values, mV |
| `cell_vol` | Cell voltages, mV (unused entries are 0) |
| `temperature` | Battery temperatures, °C |
| `cycle` | Charge cycles |
| `version_high`, `version_low`, `fn`, `bmsstate`, `manufacturer_date`, `reserve` | Further battery-management fields |

```python
ChannelSubscriber("rt/lf/bmsstate").Init(lambda m: print("battery", m.soc, "%", m.current, "mA"))
```

## rt/lf/mainboardstate

| Field | Description |
|---|---|
| `fan_state` | Fan states |
| `temperature` | Main board temperatures, °C |
| `value` | Board measurement values |
| `state` | Board state flags |

## rt/audiohub/player/state

A JSON string, 4 times a second:

```json
{"play_state": "not_in_use", "is_playing": false, "current_audio_unique_id": "", "current_audio_custom_name": ""}
```

While the [Audio Hub](audio-hub.md) plays a file, `is_playing` is `true` and the two `current_audio_*` fields name the file.

## Not available over WebRTC

| DDS topic | Reason / alternative |
|---|---|
| `rt/lowcmd` | Not forwarded; low-level control needs DDS |
| `rt/lowstate`, `rt/sportmodestate` at full rate | Only the low-rate `lf` copies are forwarded |
| `rt/audio_msg` | Not forwarded; speech recognition results and the `voice` playback state are not available |
| Lidar and point-cloud topics | Not forwarded |

Camera and audio are media tracks: [Media](media.md).
