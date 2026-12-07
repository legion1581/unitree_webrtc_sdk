# UWB Tracking · Go2

UWB follow mode ("utrack"): the robot follows the UWB tag in the remote.

| | |
|---|---|
| Service | `uwbswitch` (`rt/api/uwbswitch/request`) |
| Client | `unitree_webrtc_sdk.go2.utrack.utrack_client.UtrackClient` |
| Async twin | `AsyncUtrackClient` |
| Constants | `unitree_webrtc_sdk.go2.utrack.utrack_api` |
| Topics | `rt/uwbstate`, `rt/uwbswitch` |
| API version | `1.0.0.1` (answers `GetServerApiVersion`) |

Every request returns code 0.

## API overview

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `SwitchSet(enable)` | 1001 | `{"enable": 0 \| 1}` | code |
| `SwitchGet()` | 1002 | – | `(code, bool)` (reply `{"enable": int}`) |
| `IsTracking()` | 1003 | – | `(code, bool)` (reply `{"enable": int}`) |

### SwitchSet(enable) / SwitchGet()

Turns UWB follow on or off, as the app's follow switch does. The switch state also appears in `rt/multiplestate` (`uwbSwitch`).

### IsTracking()

`True` while the robot is currently following the tag. The reply key is `enable`, not `is_tracking`.

## Topics

### rt/uwbstate

UWB tag state (`UwbState_`):

| Field | Type | Description |
|---|---|---|
| `version` | uint8[2] | 0: hardware, 1: software version |
| `channel` | uint8 | Radio channel |
| `joy_mode` | uint8 | 0 joystick control, 1 walk tracking, 2 run tracking, 3 stand up, 4 lie down, 5 damping, 6 roll, 7 trigger motion, 8 stand |
| `orientation_est` | float | Azimuth of the tag in the base-station frame, rad |
| `pitch_est` | float | Elevation of the tag in the base-station frame, rad |
| `distance_est` | float | Distance tag to base station, m |
| `yaw_est` | float | Yaw of the tag orientation in the base-station frame, rad |
| `tag_roll`, `tag_pitch`, `tag_yaw` | float | Tag IMU attitude, rad |
| `base_roll`, `base_pitch`, `base_yaw` | float | Robot body attitude, rad |
| `joystick` | float[2] | Remote stick: [0] x (up positive), [1] y (left positive), -1..1 |
| `error_state` | uint8 | 0x01 UWB serial port error, 0x02 robot state unavailable |
| `buttons` | uint8 | Key mode |
| `enabled_from_app` | uint8 | 1 = tracking enabled from the app |

### rt/uwbswitch

`UwbSwitch_`: `{"enabled": 0 | 1}`.

## Example

```python
from unitree_webrtc_sdk import RobotConnection, ChannelSubscriber
from unitree_webrtc_sdk.go2.utrack.utrack_client import UtrackClient

conn = RobotConnection.from_env().connect()
ut = UtrackClient(conn)
ut.Init()
print(ut.SwitchGet(), ut.IsTracking())

uwb = ChannelSubscriber("rt/uwbstate", connection=conn)
uwb.Init(lambda m: print(f"tag at {m.distance_est:.2f} m, azimuth {m.orientation_est:.2f} rad"))
```
