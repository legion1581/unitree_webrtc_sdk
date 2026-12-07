# Motion Switcher · Go2

Selects which locomotion stack runs on the robot, and controls auto-stand at boot.

| | |
|---|---|
| Service | `motion_switcher` (`rt/api/motion_switcher/request`) |
| Client | `unitree_webrtc_sdk.comm.motion_switcher.motion_switcher_client.MotionSwitcherClient` |
| Async twin | `AsyncMotionSwitcherClient` |
| Constants | `unitree_webrtc_sdk.comm.motion_switcher.motion_switcher_api` |
| API version | `1.0.0.1` (answers `GetServerApiVersion`) |

## Modes

Go2 has **one** motion mode: **`mcf`** (name and alias). It is the default mode. Selecting it starts the `mcf`, `obstacles_avoid` and `utrack` services. The `sport` service is served by `mcf`; see [Sport](sport.md).

The names `normal`, `ai` and `advanced` are not available: `SelectMode("normal")` returns **`7004`**.

`CheckMode()` also reports the robot **form**: `"0"` is the standard Go2. Form `"1"` is the wheeled Go2-W, whose mode is `wheeled_sport` (alias `ai-w`).

## API overview

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `CheckMode()` | 1001 | – | `(code, {"name": str, "form": str})` |
| `SelectMode(nameOrAlias)` | 1002 | `{"name": str}` | `(code, None)` |
| `ReleaseMode(simple=True)` | 1003 | `{"simple": bool}` | `(code, None)` |
| `SetSilent(silent)` | 1004 | `{"silent": bool}` | code |
| `GetSilent()` | 1005 | – | `(code, bool)` |
| `SetDefaultMode(name)` *(extension)* | 1006 | `{"name": str}` | code |
| `GetDefaultMode()` *(extension)* | 1007 | – | `(code, {"name": str, "form": str})` |

*Extension* = extra robot function. `SelectMode` and `ReleaseMode` return a tuple `(code, None)`.

## Methods

### CheckMode()

```python
code, mode = ms.CheckMode()      # (0, {"name": "mcf", "form": "0"})
```

`name` is the alias of the active mode, or `""` when no mode is active (after `ReleaseMode`).

### SelectMode(nameOrAlias)

Releases the current mode, then starts the requested one. The only valid value is `"mcf"`. Selecting the mode that is already active returns 0 and changes nothing.

For a few seconds after a switch the service answers **`7002`** (busy). Retry after a second:

```python
import time
for _ in range(10):
    code, _ = ms.SelectMode("mcf")
    if code != 7002:
        break
    time.sleep(1)
```

### ReleaseMode(simple=True)

Stops the active motion mode. The robot then has no locomotion control and cannot keep a stance, so release only with the robot lying down. `sport` requests time out until a mode is selected again.

- `simple=True` (default): stops the motion service only.
- `simple=False`: also drives every joint to the **zero (calibration) pose**. **Safety:** do this only with the robot hung up, legs free.

### SetSilent(silent) / GetSilent()

`SetSilent(True)`: the robot does not start its motion mode at boot, so it does not stand up by itself. The setting is persistent. `GetSilent()` returns `(0, True|False)`.

### SetDefaultMode(name) / GetDefaultMode()

The mode started at boot, stored per form. Only `"mcf"` is valid. An empty name returns `7001`, an unknown name `7004`.

## Example

```python
from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.comm.motion_switcher.motion_switcher_client import MotionSwitcherClient

conn = RobotConnection.from_env().connect()
ms = MotionSwitcherClient(conn)
ms.Init()

print(ms.CheckMode())           # (0, {'name': 'mcf', 'form': '0'})
print(ms.GetSilent())           # (0, False)
print(ms.SelectMode("normal"))  # (7004, None)
conn.close()
```

## Error codes

| Code | Constant | Meaning |
|---|---|---|
| 7001 | `MOTION_SWITCHER_ERR_NAME_EMPTY` | Mode name is empty (official list: request parameter error) |
| 7002 | `MOTION_SWITCHER_ERR_BUSY` | Switcher busy (shortly after a switch); retry later |
| 7003 | `MOTION_SWITCHER_ERR_EVENT` | Event error |
| 7004 | `MOTION_SWITCHER_ERR_NAME_INVALID` | Mode name or alias not available on this robot |
| 7005 | | Internal command execution error (official list) |
| 7006 | `MOTION_SWITCHER_ERR_CHECK` | Check command failed |
| 7007 | `MOTION_SWITCHER_ERR_SELECT` | Select command failed |
| 7008 | `MOTION_SWITCHER_ERR_RELEASE` | Release command failed |
| 7009 | | Custom configuration error (official list) |
