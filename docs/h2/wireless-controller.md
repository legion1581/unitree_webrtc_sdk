# Wireless Controller · H2

A virtual remote: publishes joystick and button state on `rt/wirelesscontroller`. Same message and helper as on Go2; the full reference (button bits, methods) is on [Go2 Wireless Controller](../go2/wireless-controller.md).

| | |
|---|---|
| Helper | `unitree_webrtc_sdk.h2.wireless_controller.wireless_controller.WirelessController` (same class as Go2) |
| Topic | `rt/wirelesscontroller`, publish |
| Message | `{"lx", "ly", "rx", "ry", "keys"}` |

## H2 specifics

The sticks drive the robot in the walking states (HybridWalk 601, WalkNew 701, PhaseWalk 703, see [Loco](loco.md)). WalkNew follows **only** the sticks; it ignores `LocoClient.Move`.

| Stick | Motion |
|---|---|
| `ly` | Forward (positive) / back (negative) |
| `lx` | Side step (negative = left) |
| `rx` | Turn (negative = right, positive = left) |

- Stick values are normalized to -1..1, not m/s. For velocities in m/s use `LocoClient.Move` ([Loco](loco.md)) in HybridWalk or PhaseWalk.
- The topic is shared with the physical remote: both act on the robot.
- Publish continuously (`Start()` with `Set()`); the robot treats a controller that stops sending as released.

## Example

```python
import time
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.h2.wireless_controller.wireless_controller import WirelessController

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="H2").connect()
ChannelFactoryInitialize(conn)

with WirelessController(rate_hz=20) as pad:      # robot walking (for example LocoClient.WalkNew())
    pad.Set(ly=0.5)          # forward
    time.sleep(2)
    pad.Set(lx=-0.5)         # side step left
    time.sleep(2)
                             # leaving the block sends neutral sticks
conn.close()
```
