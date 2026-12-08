# Motion Switcher · G1

Starts and stops the robot's motion-control mode, and controls whether it starts at boot. Same service and client as on Go2; the full method reference is on [Go2 Motion Switcher](../go2/motion-switcher.md).

| | |
|---|---|
| Service | `motion_switcher` (`rt/api/motion_switcher/request`) |
| Client | `unitree_webrtc_sdk.comm.motion_switcher.motion_switcher_client.MotionSwitcherClient` |
| Async twin | `AsyncMotionSwitcherClient` |
| Constants | `unitree_webrtc_sdk.comm.motion_switcher.motion_switcher_api` |

## G1 specifics

G1 has **one** motion mode, reported as **`ai`**. `SelectMode` accepts `"ai"` and `"ai_sport"`. The mode runs the `ai_sport` service, which serves `sport` ([Loco](loco.md)).

| Call | Result on G1 |
|---|---|
| `CheckMode()` | `(0, {"name": "ai", "form": "0"})` |
| `GetDefaultMode()` | `(0, {"name": "ai", "form": "0"})` |
| `SelectMode("ai")` while active | `(0, None)`, nothing changes |
| `ReleaseMode()` / `ReleaseMode(simple=False)` | Both stop the motion service. Neither moves the joints. |

After `ReleaseMode`, `sport` requests get no reply (`3104`) until `SelectMode("ai")`. **Safety:** releasing the mode removes balance control, so release only with the robot supported or lying.

`SetSilent(True)` keeps the motion mode from starting at boot; `sport` is then unavailable until `SelectMode("ai")`. `GetSilent()` returns the setting. Shortly after a switch the service answers `7002` (busy); retry after a second.

## Example

```python
from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.comm.motion_switcher.motion_switcher_client import MotionSwitcherClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="G1").connect()
ms = MotionSwitcherClient(conn)
ms.Init()
print(ms.CheckMode())           # (0, {'name': 'ai', 'form': '0'})
print(ms.GetSilent())           # (0, False)
conn.close()
```

Error codes (7001-7009) are listed on [Go2 Motion Switcher](../go2/motion-switcher.md#error-codes) and [Error Codes](error-codes.md#motion_switcher).
