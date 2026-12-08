# Robot State · H2

Service supervisor: list the robot's services, start and stop them, and get periodic status reports. Same service and client as on Go2; the full method reference is on [Go2 Robot State](../go2/robot-state.md).

| | |
|---|---|
| Service | `robot_state` (`rt/api/robot_state/request`) |
| Client | `unitree_webrtc_sdk.h2.robot_state.robot_state_client.RobotStateClient` (re-exports the Go2 client) |
| Async twin | `AsyncRobotStateClient` |
| Report topic | `rt/servicestate` |

| Method | api_id | Returns |
|---|---|---|
| `ServiceSwitch(name, switch)` | 1001 | code |
| `SetReportFreq(interval, duration)` | 1002 | code |
| `ServiceList()` | 1003 | `(code, [ServiceState(name, status, protect), ...])` |

## H2 specifics

Services on H2 include, among others:

| Name | Description |
|---|---|
| `ai_sport` | Motion control (`sport`) |
| `g1_arm_example` | Arm gestures (`arm`) |
| `vui_service` | Speech, volume, LED, voice assistant settings (`voice`) |
| `chat_go` | Voice assistant (`gpt`) |
| `robot_type_service` | Body variant (`robot_type_service`) |
| `motion_switcher`, `bashrunner` | The services of the same name |
| `basic_service`, `robot_state`, `webrtc_bridge`, `webrtc_signal_server` | Core services (protected) |

Call `ServiceList()` for the exact names on your robot.

**Side effect:** `ServiceSwitch` can stop core services. Stopping `ai_sport` while the robot stands removes its balance control. Protected services are only switched when the request carries `"force": true`, which `ServiceSwitch` does not send.

A request that cannot be parsed (sent with `CallApi`) returns `3204`.

## Example

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.h2.robot_state.robot_state_client import RobotStateClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="H2").connect()
ChannelFactoryInitialize(conn)

rsc = RobotStateClient()
rsc.Init()
code, services = rsc.ServiceList()
for s in services or []:
    print(f"{s.name:<30} {'running' if s.status == 0 else 'stopped':<8} protect={s.protect}")
conn.close()
```
