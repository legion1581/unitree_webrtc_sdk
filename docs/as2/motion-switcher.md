# Motion Switcher · As2

Reports the robot's motion-control mode and controls whether it starts at boot. Same service and client as on Go2; the full method reference is on [Go2 Motion Switcher](../go2/motion-switcher.md).

| | |
|---|---|
| Service | `motion_switcher` (`rt/api/motion_switcher/request`) |
| Client | `unitree_webrtc_sdk.comm.motion_switcher.motion_switcher_client.MotionSwitcherClient` |
| Async twin | `AsyncMotionSwitcherClient` |
| Constants | `unitree_webrtc_sdk.comm.motion_switcher.motion_switcher_api` |
| API version | `1.0.0.1` |

## As2 specifics

As2 has **one** motion mode, reported as **`ai`**. It runs the `ai_sport` service, which serves `sport` ([Sport](sport.md)).

| Call | Result on As2 |
|---|---|
| `CheckMode()` | `(0, {"name": "ai", "form": "0"})` |
| `GetDefaultMode()` | `(0, {"name": "ai", "form": "0"})` |
| `GetSilent()` | `(0, False)` |
| `SelectMode("ai")` while active | `(0, None)`, nothing changes |
| `SelectMode("normal")` | `7004`: the mode does not exist on As2 |

**Safety:** `ReleaseMode()` releases the motion mode, which removes balance control; call it only with the robot lying down. `SetSilent(True)` keeps the motion mode from starting at boot. Shortly after a switch the service answers `7002` (busy); retry after a second.

## Example

```python
from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.comm.motion_switcher.motion_switcher_client import MotionSwitcherClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="As2").connect()
ms = MotionSwitcherClient(conn)
ms.Init()
print(ms.CheckMode())           # (0, {'name': 'ai', 'form': '0'})
conn.close()
```

Error codes (7001-7009) are listed on [Go2 Motion Switcher](../go2/motion-switcher.md#error-codes) and [Error Codes](error-codes.md#motion_switcher).
