# Error Codes · G1

Every request method returns a status code (`0` = success), and getters return `(code, value)`. `rpc_error_description(code)` returns the text for every code below once the service module has been imported.

```python
from unitree_webrtc_sdk import rpc_error_description

code = arm.ExecuteAction(17)
if code:
    print(code, rpc_error_description(code))     # 7404 Arm actions need the walking state ...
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
| 3103 | `RPC_ERR_CLIENT_API_NOT_REG` | client | api_id not registered; `Init()` was not called or the id is not part of the client. Nothing is sent. The `arm` service also answers api_id 1 and unknown api_ids with this code. |
| 3104 | `RPC_ERR_CLIENT_API_TIMEOUT` | client | No reply within the timeout |
| 3105 | `RPC_ERR_CLIENT_API_NOT_MATCH` | client | Reply api_id differs from the request |
| 3106 | `RPC_ERR_CLIENT_API_DATA` | client | Reply could not be parsed |
| 3107 | `RPC_ERR_CLIENT_LEASE_INVALID` | client | Invalid lease |
| 3201 | `RPC_ERR_SERVER_SEND` | server | Reply could not be sent (never seen by the client) |
| 3202 | `RPC_ERR_SERVER_INTERNAL` | server | Internal server error |
| 3203 | `RPC_ERR_SERVER_API_NOT_IMPL` | server | api_id not implemented by this service |
| 3204 | `RPC_ERR_SERVER_API_PARAMETER` | server | Parameter error; from `sport`: `HandSdk` with an unknown `cmd`; from `robot_state`: request could not be parsed |
| 3205 | `RPC_ERR_SERVER_LEASE_DENIED` | server | Request rejected (lease) |
| 3206 | `RPC_ERR_SERVER_LEASE_NOT_EXIST` | server | Lease does not exist |
| 3207 | `RPC_ERR_SERVER_LEASE_EXIST` | server | Lease already exists |

`3203` from `sport` means an api_id that G1 does not have; the served ids are listed on [Loco](loco.md#api-overview).

## When a request gets no reply

These cases end in `3104` after the client timeout (default 5 s):

| Service | No reply for |
|---|---|
| any | The service is not running (for example `sport` after `MotionSwitcherClient.ReleaseMode()`), or it is not in the bridge's list |
| `voice` | api_id 1, unknown ids |
| `audiohub` | api_id 1, unknown ids |
| `videohub` | See [Video](video.md) |
| `rm_con` | `enable_status` other than 1 or 2, or invalid JSON |

Commands that need longer than the timeout (uploads, bashrunner commands) are not errors; call `SetTimeout`. The arm client raises its timeout for `ExecuteAction` to at least 10 s by itself.

## Service codes

### sport

`SetFsmId` and its helpers always return 0: a state change the robot does not allow is dropped without a code. Check the result on `rt/sportmodestate` ([LocoStateMonitor](loco.md#locostatemonitor)).

| Code | Constant | Meaning |
|---|---|---|
| 7301 | `LOCO_ERR_STATE_NOT_AVAILABLE` | Getter not available in the current state (balance mode, swing height, stand height, phase while walking) |
| 7302 | `LOCO_ERR_INVALID_FSM_ID` | Defined by the service: invalid FSM id |
| 7303 | `LOCO_ERR_INVALID_TASK_ID` | `SetTaskId` above 3 |
| 1005 | `LOCO_ERR_PARSE` | `SetFsmId(550)` without a motion id; use `PlayMimicMotion` |
| 3204 | | `HandSdk` with an unknown `cmd` |
| -1 | | `FsmApi` for a state that has no API |

### arm

| Code | Constant | Meaning |
|---|---|---|
| 3103 | | api_id 1 or an api_id the service does not have |
| 7399 | `ARM_ACTION_ERR_COMMON` | Common error (for example `TeachHeartbeat` while not teaching) |
| 7400 | `ARM_ACTION_ERR_ARMSDK_OCCUPIED` | Busy: another action or a teach is running |
| 7401 | `ARM_ACTION_ERR_ARM_HOLDING` | Holding another pose; send 99 or the same id to release (released automatically after 20 s) |
| 7402 | `ARM_ACTION_ERR_INVALID_ACTION_ID` | Invalid action id, or not on this arm build |
| 7403 | `ARM_ACTION_ERR_LOAD_ACTION_FILE` | Taught action not found |
| 7404 | `ARM_ACTION_ERR_FSM_UNAVAILABLE` | Not in a walking or running state (`LocoClient.Start()` / `Run()`) |
| 7405 | `ARM_ACTION_ERR_ACTION_FILE_EXIST` | An action with this name already exists |
| 7406 | `ARM_ACTION_ERR_LOW_BATTERY` | Battery below 6 % |
| 7407 | `ARM_ACTION_ERR_MOTOR` | Motor error |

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

### gpt

| Code | Constant | Meaning |
|---|---|---|
| 1 | `GPT_ERR_FAILED` | The service reported `"status": "failed"` (refused request or unknown api_id) |

### motion_switcher

| Code | Constant | Meaning |
|---|---|---|
| 7001 | `MOTION_SWITCHER_ERR_NAME_EMPTY` | Mode name empty / request parameter error |
| 7002 | `MOTION_SWITCHER_ERR_BUSY` | Switcher busy (a few seconds after a switch); retry |
| 7003 | `MOTION_SWITCHER_ERR_EVENT` | Event error |
| 7004 | `MOTION_SWITCHER_ERR_NAME_INVALID` | Mode name or alias not available (G1 has only `ai` / `ai_sport`) |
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
| `bashrunner` | exit status, 400, 403, 404, 124 | `0` success; see [Bash Runner](bash-runner.md#api-overview) |
| `robot_type_service` | reply `result` | `GetPeripheralVersion` returns the reply's `result` field as its code |
| `rm_con` | -1 | Remote-access setting could not be read or written |
