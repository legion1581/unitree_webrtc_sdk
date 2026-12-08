# Robot Type · G1

Reads the robot's body variant and its edition / peripheral string.

| | |
|---|---|
| Service | `robot_type_service` (`rt/api/robot_type_service/request`) |
| Client | `unitree_webrtc_sdk.g1.robot_type.robot_type_client.RobotTypeClient` |
| Async twin | `AsyncRobotTypeClient` |

The client is read-only. The service's setters (api_ids 1002 and 1004) rewrite the robot's motor configuration and are not exposed.

## API overview

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `GetRobotType()` | 1001 | `{"version": ""}` | `(code, str)` (reply `{"robot_type": str}`) |
| `GetPeripheralVersion()` | 1003 | `{"version": ""}` | `(code, str)` (reply `{"result": int, "message": str}`) |

### GetRobotType()

Returns the body variant id as a string, for example `"18"`. It selects the robot's motor configuration. The arm build (23, 27 or 29 joints) is in `rt/lowstate.mode_machine`: 4 = 23-DoF, 5 = 29-DoF, 6 = 27-DoF.

### GetPeripheralVersion()

Returns the edition / peripheral string stored on the robot, or `""` when it is not set. The code is the reply's `result` (0 = success).

## Example

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.g1.robot_type.robot_type_client import RobotTypeClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="G1").connect()
ChannelFactoryInitialize(conn)

rt = RobotTypeClient()
rt.Init()
print(rt.GetRobotType())                # (0, '18')
print(rt.GetPeripheralVersion())        # (0, '')
conn.close()
```
