# Wireless Controller · Go2

A virtual remote: publishes joystick and button state on `rt/wirelesscontroller`, like the app's on-screen joystick. The robot reacts to it as it reacts to the physical remote.

| | |
|---|---|
| Helper | `unitree_webrtc_sdk.go2.wireless_controller.wireless_controller.WirelessController` |
| Topic | `rt/wirelesscontroller` (`WIRELESS_CONTROLLER_TOPIC`), publish |
| DDS equivalent | `ChannelPublisher("rt/wirelesscontroller", WirelessController_)` |

## Message

| Field | Type | Description |
|---|---|---|
| `lx`, `ly` | float -1..1 | Left stick (x right, y forward) |
| `rx`, `ry` | float -1..1 | Right stick |
| `keys` | uint16 | Button bit mask (`KEY_*`) |

The helper clips stick values to -1..1.

### Button bits

| Constant | Bit | Constant | Bit |
|---|---|---|---|
| `KEY_R1` | `1 << 0` | `KEY_A` | `1 << 8` |
| `KEY_L1` | `1 << 1` | `KEY_B` | `1 << 9` |
| `KEY_START` | `1 << 2` | `KEY_X` | `1 << 10` |
| `KEY_SELECT` | `1 << 3` | `KEY_Y` | `1 << 11` |
| `KEY_R2` | `1 << 4` | `KEY_UP` | `1 << 12` |
| `KEY_L2` | `1 << 5` | `KEY_RIGHT` | `1 << 13` |
| `KEY_F1` | `1 << 6` | `KEY_DOWN` | `1 << 14` |
| `KEY_F2` | `1 << 7` | `KEY_LEFT` | `1 << 15` |

Combine with `|`, for example `KEY_L1 | KEY_A`.

## WirelessController

```python
WirelessController(connection=None, rate_hz=20.0)
```

| Method | Description |
|---|---|
| `Write(lx=0, ly=0, rx=0, ry=0, keys=0)` | Publish one sample now. |
| `Set(lx=0, ly=0, rx=0, ry=0, keys=0)` | Change the state sent by the background loop. |
| `Start()` | Publish the current state at `rate_hz` from a background thread. |
| `Stop()` | Stop the loop and send one neutral sample (sticks released, no keys). |
| `with WirelessController() as pad:` | `Start()` on enter, `Stop()` on exit. |

**Publish continuously.** The robot treats a controller that stops sending as released. The app sends 20 to 50 Hz. Use `Start()` with `Set()` rather than single `Write()` calls.

## Example

```python
import time
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.go2.wireless_controller.wireless_controller import WirelessController

conn = RobotConnection.from_env().connect()
ChannelFactoryInitialize(conn)

with WirelessController(rate_hz=20) as pad:
    pad.Set(ly=0.5)          # walk forward at half stick
    time.sleep(2)
    pad.Set(rx=0.5)          # turn
    time.sleep(1)
                             # leaving the block sends neutral sticks
conn.close()
```

## Notes

- The robot must be standing in a walking mode. Obstacle avoidance, if on, still applies.
- `SportClient.RageMode` is driven only by the sticks, so use this helper rather than `Move` for it.
