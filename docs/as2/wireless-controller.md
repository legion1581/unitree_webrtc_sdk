# Wireless Controller · As2

A virtual remote: publishes joystick and button state on `rt/wirelesscontroller`. Same message and helper as on Go2; the full reference (button bits, methods) is on [Go2 Wireless Controller](../go2/wireless-controller.md).

| | |
|---|---|
| Helper | `unitree_webrtc_sdk.as2.wireless_controller.wireless_controller.WirelessController` (same class as Go2) |
| Topic | `rt/wirelesscontroller`, publish |
| Message | `{"lx", "ly", "rx", "ry", "keys"}` |

## As2 specifics

In the walking states the sticks drive the robot:

| Stick | Motion |
|---|---|
| `ly` | Forward (positive) / back (negative) |
| `lx` | Sideways: negative = left, positive = right |
| `rx` | Turn: positive = left (counter-clockwise), negative = right |

- Stick values are normalized to -1..1, not m/s. For velocities in m/s use `SportClient.Move` ([Sport](sport.md)).
- The topic is shared with the physical remote: both act on the robot. `SportClient.SwitchJoystick(False)` makes the robot ignore both; API `Move` commands still work.
- Publish continuously (`Start()` with `Set()`); the robot treats a controller that stops sending as released.

## Example

```python
import time
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.as2.wireless_controller.wireless_controller import WirelessController

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="As2").connect()
ChannelFactoryInitialize(conn)

with WirelessController(rate_hz=20) as pad:      # robot standing in NORMAL_WALK
    pad.Set(ly=0.5)          # forward
    time.sleep(2)
    pad.Set(lx=-0.5)         # sideways left
    time.sleep(2)
                             # leaving the block sends neutral sticks
conn.close()
```
