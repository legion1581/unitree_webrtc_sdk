# Error Codes · As2

Every request method returns a status code (`0` = success), and getters return `(code, value)`. `rpc_error_description(code)` returns the text for every code below once the service module has been imported.

```python
from unitree_webrtc_sdk import rpc_error_description

code = sport.Greeting()
if code:
    print(code, rpc_error_description(code))     # -1 Refused in the current motion state (sport)
```

- [Generic RPC codes](#generic-rpc-codes)
- [When a request gets no reply](#when-a-request-gets-no-reply)
- [Service codes](#service-codes)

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
| 3202 | `RPC_ERR_SERVER_INTERNAL` | server | Internal server error; from `sport`: missing or wrongly typed parameter |
| 3203 | `RPC_ERR_SERVER_API_NOT_IMPL` | server | api_id not implemented by this service |
| 3204 | `RPC_ERR_SERVER_API_PARAMETER` | server | Parameter error; from `robot_state`: request could not be parsed |
| 3205 | `RPC_ERR_SERVER_LEASE_DENIED` | server | Request rejected (lease) |
| 3206 | `RPC_ERR_SERVER_LEASE_NOT_EXIST` | server | Lease does not exist |
| 3207 | `RPC_ERR_SERVER_LEASE_EXIST` | server | Lease already exists |

`3203` from `sport` means an api_id that As2 does not have; the served ids are listed on [Sport](sport.md#api-overview).

## When a request gets no reply

These cases end in `3104` after the client timeout (default 5 s):

| Service | No reply for |
|---|---|
| any | The service is not running (for example `sport` after `MotionSwitcherClient.ReleaseMode()`), or it is not in the bridge's list |
| `voice` | api_id 1, unknown ids; calls while the voice module is restarting |
| `vui` | api_id 1, unknown ids, `QuitLed` (sent without waiting) |
| `audiohub` | api_id 1, unknown ids; `PlayInternalCorpus` while another built-in prompt plays |
| `videohub` | api_id 1, see [Video](video.md) |
| `bashrunner` | scripts that are not on the robot's whitelist |
| `rm_con` | `enable_status` other than 1 or 2, or invalid JSON |

Commands that need longer than the timeout (uploads, bashrunner commands) are not errors; call `SetTimeout`. The sport client raises its timeout for the gestures and posture changes to their duration + 3 s by itself.

## Service codes

### sport

| Code | Constant | Meaning |
|---|---|---|
| -1 | `SPORT_ERR_REFUSED` | Not allowed in the current FSM state (for example a gesture while lying, `StopMove` during a gesture, `RecoveryStand` while standing), or a value out of range |
| 3202 | | Missing or wrongly typed parameter (for example `{"data": true}` where an integer is expected) |
| 3203 | | Unknown api_id |
| 4201 | `SPORT_ERR_SERVER_OVERTIME` | The action did not finish in time |
| 4205 | `SPORT_ERR_SERVER_NOT_INITIALIZED` | The controller has not finished starting |

### vui

| Code | Constant | Meaning |
|---|---|---|
| 100 | `VUI_ERR_FAILED` | Value out of range, unknown LED colour, or the request failed |

### voice

| Code | Constant | Meaning |
|---|---|---|
| 100 | `AUDIO_ERR_FAILED` | Any failure: bad JSON, missing key, value out of range, file cannot be played |

### audiohub

| Code | Constant | Meaning |
|---|---|---|
| 1 | `AUDIOHUB_ERR_REJECTED` | Request rejected (unknown unique_id, rename failed) |
| -1 | `AUDIOHUB_ERR_FILE_TOO_BIG` | Upload larger than 14 MiB |
| -2 | `AUDIOHUB_ERR_NAME_NOT_UNIQUE` | Upload name already exists |

`PlayByUUID` can also return codes of the `voice` service (`100`).

### motion_switcher

| Code | Constant | Meaning |
|---|---|---|
| 7001 | `MOTION_SWITCHER_ERR_NAME_EMPTY` | Mode name empty / request parameter error |
| 7002 | `MOTION_SWITCHER_ERR_BUSY` | Switcher busy (a few seconds after a switch); retry |
| 7003 | `MOTION_SWITCHER_ERR_EVENT` | Event error |
| 7004 | `MOTION_SWITCHER_ERR_NAME_INVALID` | Mode name or alias not available (As2 has only `ai`) |
| 7005 | | Internal command execution error |
| 7006 | `MOTION_SWITCHER_ERR_CHECK` | Check command failed |
| 7007 | `MOTION_SWITCHER_ERR_SELECT` | Select command failed |
| 7008 | `MOTION_SWITCHER_ERR_RELEASE` | Release command failed |
| 7009 | | Custom configuration error |

### robot_state

| Code | Constant | Meaning |
|---|---|---|
| 3204 | `RPC_ERR_SERVER_API_PARAMETER` | Request could not be parsed |
| 5201 | `ROBOT_STATE_ERR_SERVICE_SWITCH` | Service switch failed |
| 5202 | `ROBOT_STATE_ERR_SERVICE_PROTECTED` | Service is protected and cannot be switched |

### config

| Code | Constant | Meaning |
|---|---|---|
| 8201 | | Request could not be parsed |
| 8202 | `CONFIG_ERR_NOT_FOUND` | Entry not found |
| 8203 | `CONFIG_ERR_NAME_INVALID` | Invalid name (1..64 chars of `[A-Za-z0-9._-]`) |
| 8204 | `CONFIG_ERR_TOO_LONG` | Name or content too long (content max 8192 bytes) |
| 8205 | `CONFIG_ERR_LOCK` | Entry lock failed |

### Other services

| Service | Code | Meaning |
|---|---|---|
| `bashrunner` | exit status | The script's exit status, `0` = success; see [Bash Runner](bash-runner.md) |
| `robot_type_service` | reply `result` | `GetPeripheralVersion` returns the reply's `result` field as its code |
| `rm_con` | -1 | Remote-access setting could not be read or written |
