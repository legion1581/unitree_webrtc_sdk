# Robot Type · H2

Reads the robot's body variant.

| | |
|---|---|
| Service | `robot_type_service` (`rt/api/robot_type_service/request`) |
| Client | `unitree_webrtc_sdk.h2.robot_type.robot_type_client.RobotTypeClient` |
| Async twin | `AsyncRobotTypeClient` |

The client is read-only. The service's setters (api_ids 1002 and 1004) rewrite the robot's motor configuration and are not exposed.

## API overview

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `GetRobotType()` | 1001 | `{"version": ""}` | `(code, str)` (reply `{"robot_type": str}`) |

### GetRobotType()

Returns the body variant id as a string, for example `"1"`. It selects the robot's motor configuration. `rt/lowstate.mode_machine` is 1 on H2.

The peripheral-version request of G1 and R1 (api_id 1003) is not served on H2 (`3203`).

## Example

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.h2.robot_type.robot_type_client import RobotTypeClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="H2").connect()
ChannelFactoryInitialize(conn)

rt = RobotTypeClient()
rt.Init()
print(rt.GetRobotType())                # (0, '1')
conn.close()
```
