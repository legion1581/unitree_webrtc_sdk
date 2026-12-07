# Error Codes · Go2

Every request method returns a status code (`0` = success), and getters return `(code, value)`. `rpc_error_description(code)` returns the text for every code below once the service module has been imported.

```python
from unitree_webrtc_sdk import rpc_error_description

code = sport.FrontFlip()
if code:
    print(code, rpc_error_description(code))
```

- [Generic RPC codes](#generic-rpc-codes)
- [When a request gets no reply](#when-a-request-gets-no-reply)
- [Service codes](#service-codes)
- [Robot fault reports](#robot-fault-reports)

## Generic RPC codes

Constants in `unitree_webrtc_sdk.rpc.internal`.

| Code | Constant | Raised by | Meaning |
|---|---|---|---|
| 0 | `RPC_OK` | | Success |
| 3001 | `RPC_ERR_UNKNOWN` | client/server | Unknown error |
| 3102 | `RPC_ERR_CLIENT_SEND` | client | Request could not be sent (not connected, data channel closed) |
| 3103 | `RPC_ERR_CLIENT_API_NOT_REG` | client | api_id not registered; `Init()` was not called or the id is not part of the client. Nothing is sent. |
| 3104 | `RPC_ERR_CLIENT_API_TIMEOUT` | client | No reply within the timeout |
| 3105 | `RPC_ERR_CLIENT_API_NOT_MATCH` | client | Reply api_id differs from the request |
| 3106 | `RPC_ERR_CLIENT_API_DATA` | client | Reply could not be parsed |
| 3107 | `RPC_ERR_CLIENT_LEASE_INVALID` | client | Invalid lease |
| 3201 | `RPC_ERR_SERVER_SEND` | server | Reply could not be sent (never seen by the client) |
| 3202 | `RPC_ERR_SERVER_INTERNAL` | server | Internal server error |
| 3203 | `RPC_ERR_SERVER_API_NOT_IMPL` | server | api_id not implemented by this service |
| 3204 | `RPC_ERR_SERVER_API_PARAMETER` | server | Parameter error |
| 3205 | `RPC_ERR_SERVER_LEASE_DENIED` | server | Request rejected (lease) |
| 3206 | `RPC_ERR_SERVER_LEASE_NOT_EXIST` | server | Lease does not exist |
| 3207 | `RPC_ERR_SERVER_LEASE_EXIST` | server | Lease already exists |

`3203` from `sport` usually means a gated trick on a Go2 Air or with a payload configured ([Sport: trick gating](sport.md#trick-gating)), or an api_id that `mcf` does not have.

## When a request gets no reply

These cases end in `3104` after the client timeout (default 5 s):

| Service | No reply for |
|---|---|
| any | The service is not running (for example `sport` after `MotionSwitcherClient.ReleaseMode()`), or it is not in the bridge's list |
| `vui` | api_id 1, 1009, unknown ids; `QuitLed` (1008), which the client sends no-reply |
| `audiohub` | api_id 1, 1005, 1006, 5002, ids outside 1xxx-5xxx; `PlayInternalCorpus` while another built-in prompt plays |
| `videohub` | Any api_id except 1001 (api_id 1 is answered but not forwarded to WebRTC clients) |
| `bashrunner` | Script names that are not in the whitelist |
| `assistant_recorder`, `programming_actuator`, `fourg_agent` | Unknown api_ids; `fourg_agent` 1002 when the setting cannot be read |
| `rm_con` | `enable_status` other than 1 or 2, or invalid JSON |
| `gas_sensor` | Everything (no service answers it) |

Commands that need longer than the timeout (gestures, dances, uploads, scripts) are not errors. The sport client raises its timeout for gestures automatically; for the others, call `SetTimeout`.

## Service codes

### sport

| Code | Constant | Meaning |
|---|---|---|
| -1 | `SPORT_ERR_REFUSED` | Refused in the current motion state, or bad value (for example `SpeedLevel(0)`) |
| 4101 | `SPORT_ERR_CLIENT_POINT_PATH` | Invalid path point |
| 4201 | `SPORT_ERR_SERVER_OVERTIME` | Motion did not finish in time (`Dance1` can answer it at about 18 s, `Dance2` after 40 s, while still dancing) |
| 4202 | `SPORT_ERR_SERVER_NOT_INIT` | Sport server not initialised |
| 4205 | `SPORT_ERR_SERVER_NOT_INITIALIZED` | Controller not initialised |
| 4206 | `SPORT_ERR_SERVER_POSTURE` | Posture check failed: level the body (`Euler(0, 0, 0)`) or reset the height first |
| 401001 | `SPORT_ERR_MODULE_SWITCH` | Cannot switch between the AI and classic motion modules now (HandStand, WalkUpright, or moving fast) |
| 401003 | `SPORT_ERR_PRECONDITION` | Precondition failed |

### motion_switcher

| Code | Constant | Meaning |
|---|---|---|
| 7001 | `MOTION_SWITCHER_ERR_NAME_EMPTY` | Mode name empty / request parameter error |
| 7002 | `MOTION_SWITCHER_ERR_BUSY` | Switcher busy (a few seconds after a switch); retry |
| 7003 | `MOTION_SWITCHER_ERR_EVENT` | Event error |
| 7004 | `MOTION_SWITCHER_ERR_NAME_INVALID` | Mode name or alias not available (for example `"normal"`) |
| 7005 | | Internal command execution error |
| 7006 | `MOTION_SWITCHER_ERR_CHECK` | Check command failed |
| 7007 | `MOTION_SWITCHER_ERR_SELECT` | Select command failed |
| 7008 | `MOTION_SWITCHER_ERR_RELEASE` | Release command failed |
| 7009 | | Custom configuration error |

### robot_state

| Code | Constant | Meaning |
|---|---|---|
| 5201 | `ROBOT_STATE_ERR_SERVICE_SWITCH` | Service switch failed |
| 5202 | `ROBOT_STATE_ERR_SERVICE_PROTECTED` | Service is protected and cannot be switched |

### config

| Code | Constant | Meaning |
|---|---|---|
| 8202 | `CONFIG_ERR_NOT_FOUND` | Entry not found |
| 8203 | `CONFIG_ERR_NAME_INVALID` | Invalid name (1..64 chars of `[A-Za-z0-9._-]`) |
| 8204 | `CONFIG_ERR_TOO_LONG` | Name or content too long (content max 8192 bytes) |
| 8205 | `CONFIG_ERR_LOCK` | Entry lock failed |

### vui

| Code | Constant | Meaning |
|---|---|---|
| 100 | `VUI_ERR_FAILED` | Any failure: value out of range, unknown LED colour, busy, or not acknowledged by the hardware |

### audiohub

| Code | Constant | Meaning |
|---|---|---|
| 1 | `AUDIOHUB_ERR_REJECTED` | Request rejected (unknown unique_id, rename failed, bad parameter) |
| -1 | `AUDIOHUB_ERR_FILE_TOO_BIG` | Upload larger than 14 MiB |
| -2 | `AUDIOHUB_ERR_NAME_NOT_UNIQUE` | Upload name already exists |

### Other services

| Service | Code | Meaning |
|---|---|---|
| `bashrunner` | script exit status | `0` success; any other value is the script's exit status (inverted for `stop_sport_mode.sh`) |
| `programming_actuator` | 1 | Malformed parameter, missing key, or unknown hotkey |
| `pet` | 1 (`PET_ERR_FAILED`) | The service reported `"status": "failed"`; the value is the reason text |
| `rm_con` | -1 | Remote-access setting could not be read or written |

## Robot fault reports

Faults are not RPC codes. The robot sends its fault list (what the app shows as errors) over the data channel, and `RobotConnection` delivers it:

```python
conn.on_error(lambda ev: print(ev["type"], ev["errors"]))
print(conn.active_errors)          # [[timestamp, source, code], ...]
```

Each fault is `[timestamp, source, code]`. `code` is a **bit mask**: several faults of one source can be set at once.

| Source | Component | Bit | Fault |
|---|---|---|---|
| 100 | Communication firmware | 0x01 | Motion-control DDS message timeout |
| | | 0x02 | Power distribution switch abnormal |
| | | 0x10 | Battery communication error |
| | | 0x20 | Remote control communication error |
| | | 0x40 | MCU communication error |
| | | 0x80 | Motor communication error |
| 200 | Fans | 0x01 | Rear left fan jammed |
| | | 0x02 | Rear right fan jammed |
| | | 0x04 | Front fan jammed |
| 300 | Motor | 0x01 | Overcurrent |
| | | 0x02 | Overvoltage |
| | | 0x04 | Driver overheating |
| | | 0x08 | Bus undervoltage |
| | | 0x10 | Winding overheating |
| | | 0x20 | Encoder abnormal |
| | | 0x100 | Motor communication interrupted |
| 400 | Lidar | 0x01 | Rotation speed abnormal |
| | | 0x02 | Point cloud data abnormal |
| | | 0x04 | Serial port data abnormal |
| | | 0x10 | Dirt index abnormal (window dirty) |
| 500 | UWB | 0x01 | UWB serial port could not be opened |
| | | 0x02 | Robot state information unavailable |
| 600 | Motion control | 0x04 | Overheating software protection |
| | | 0x08 | Low-battery software protection |
| 700 | Battery | 0x01 | Battery alarm (`rt/lf/battery_alarm`) |

Normal warnings clear themselves (`rm_error`) when the condition ends. Motor protection and main-board communication faults need a robot restart.

```python
FAULTS = {(300, 0x04): "motor driver overheating", (600, 0x08): "low battery protection"}

def on_error(ev):
    if ev["type"] == "rm_error":
        return
    for ts, source, code in ev["errors"]:
        for (src, bit), text in FAULTS.items():
            if source == src and code & bit:
                print("fault:", text)

conn.on_error(on_error)
```
