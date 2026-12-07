# Robot State · Go2

Service supervisor: list the robot's services, start and stop them, and get periodic status reports.

| | |
|---|---|
| Service | `robot_state` (`rt/api/robot_state/request`) |
| Client | `unitree_webrtc_sdk.go2.robot_state.robot_state_client.RobotStateClient` |
| Async twin | `AsyncRobotStateClient` |
| Constants | `unitree_webrtc_sdk.go2.robot_state.robot_state_api` |
| Report topic | `rt/servicestate` |
| API version | Server reports `1.0.0.2` (answers `GetServerApiVersion`) |

## API overview

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `ServiceSwitch(name, switch)` | 1001 | `{"name": str, "switch": 0 \| 1}` | code |
| `SetReportFreq(interval, duration)` | 1002 | `{"interval": int, "duration": int}` | code |
| `ServiceList()` | 1003 | – | `(code, [ServiceState, ...])` |

### ServiceList()

```python
code, services = rsc.ServiceList()
for s in services:
    print(s.name, "running" if s.status == 0 else "stopped", s.protect)
```

Returns a list of `ServiceState(name: str, status: int, protect: bool)`. `status` is `0` for running and `1` for stopped. `protect=True` marks services that cannot be switched. The raw reply is a JSON array `[{"name", "status", "protect"}, ...]`. The internal services `iox-roudi` and `upper_bluetooth` are not listed.

### ServiceSwitch(name, switch)

Starts (`True` / `1`) or stops (`False` / `0`) a service by name.

**Side effect:** you can stop core services this way, for example `mcf` (no locomotion) or `vui_service`. Stopping a service the robot needs leaves it without that function until you start it again or reboot.

The robot replies `{"name": str, "status": int}`. The client maps it to one code:

| Reply `status` | Client returns |
|---|---|
| 0 or 1 | 0 |
| 5 | `5202` (service is protected) |
| anything else | `5201` (switch failed) |

Protected services: `master_service`, `4gcm`, `webrtc_bridge`, `webrtc_signal_server`, `basic_service`, `iox-roudi`, `network_manager`, `robot_state`.

Common service names, as used by `ServiceSwitch`:

| Name | Description |
|---|---|
| `mcf` | Main motion control |
| `basic_service` | Low-level service |
| `chat_go` | Voice assistant (GPT) |
| `net_switcher` | Network switch |
| `obstacles_avoid` | Obstacle avoidance |
| `ota_box` | Firmware update |
| `unitree_lidar` | Lidar |
| `utrack` | UWB follow |
| `video_hub` | Camera |
| `webrtc_bridge` | WebRTC communication |
| `vui_service` | Offline voice |

Call `ServiceList()` for the exact names on your robot.

### SetReportFreq(interval, duration)

Makes the service publish its status on `rt/servicestate` every `interval` seconds for `duration` seconds. After that, it returns to its normal interval. `interval <= 0` is treated as 1, and `duration <= 0` as 300 s.

```python
from unitree_webrtc_sdk import ChannelSubscriber

sub = ChannelSubscriber("rt/servicestate")
sub.Init(lambda msg: print("report:", str(msg)[:100]))
rsc.SetReportFreq(1, 5)          # one report per second for 5 s
```

## Other api_ids

Reachable with `rsc.CallApi(...)`. They are not functional:

| api_id | Name | Parameter | Behaviour |
|---|---|---|---|
| 1004 | LowPowerSwitch | `{"switch": 0 \| 1}` | Times out after about 10 s; the low-power scripts are not present on the robot |
| 1005 | LowPowerStatus | – | Same |

## Example

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.go2.robot_state.robot_state_client import RobotStateClient

conn = RobotConnection.from_env().connect()
ChannelFactoryInitialize(conn)

rsc = RobotStateClient()
rsc.Init()
code, services = rsc.ServiceList()
for s in services or []:
    print(f"{s.name:<30} {'running' if s.status == 0 else 'stopped':<8} protect={s.protect}")
conn.close()
```

## Error codes

| Code | Constant | Meaning |
|---|---|---|
| 5201 | `ROBOT_STATE_ERR_SERVICE_SWITCH` | Service switch failed |
| 5202 | `ROBOT_STATE_ERR_SERVICE_PROTECTED` | Service is protected and cannot be switched |

The [Config](config.md) service is served by the same program.
