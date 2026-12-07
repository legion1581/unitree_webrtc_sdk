# Programming Actuator · Go2

Runs the app's "graphical programming" programs: Python programs bound to remote hotkeys and run on the robot when the hotkey is pressed.

| | |
|---|---|
| Service | `programming_actuator` (`rt/api/programming_actuator/request`) |
| Client | `unitree_webrtc_sdk.go2.programming_actuator.programming_actuator_client.ProgrammingActuatorClient` |
| Async twin | `AsyncProgrammingActuatorClient` |
| Constants | `unitree_webrtc_sdk.go2.programming_actuator.programming_actuator_api` |

## API overview

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `GetHotkeyList()` | 1001 | – | `(code, [{"hotkey": str, "program_uuid": str}, ...])` |
| `UploadProgram(program_uuid, source, hotkey)` | 1002 | chunked, see below | code |

Other api_ids get no reply.

### GetHotkeyList()

```python
code, keys = pa.GetHotkeyList()
# [{"hotkey": "L1+Y", "program_uuid": ""}, {"hotkey": "L2+Y", "program_uuid": "1234567890"}, ...]
```

`program_uuid` is `""` when no program is bound. The bindable hotkeys are `L1+Y`, `L2+Y` and `R1+Y` (`PROGRAMMING_ACTUATOR_HOTKEYS`).

### UploadProgram(program_uuid, source, hotkey)

Uploads Python `source` and binds it to `hotkey`. `program_uuid=""` unbinds the hotkey. The source is sent in chunks of 16384 characters:

```json
{"program_content": {"chunk_index": 1, "total_chunk_num": 1, "chunk_content": "<python source>"},
 "program_uuid": "1234567890", "bind_hotkey": "L1+Y"}
```

- Every chunk is answered with code 0. A malformed parameter, a missing key or an unknown hotkey returns `1`.
- The program is checked when the last chunk arrives. **A rejected program is not reported: the reply is still 0.** It is rejected when:
  - `program_uuid` is not exactly 10 digits (or `""`), or
  - the source contains a blacklisted keyword such as `import`, `open`, `exec` or `socket`.
- Check the result with `GetHotkeyList()` after the upload.

## Running programs

Pressing the bound hotkey on the physical remote runs the program on the robot, in a restricted Python environment. Programs control the robot through the same high-level services as the app (sport, vui, camera). **Y+B** or **L2+B** on the remote stops a running program.

## Example

```python
from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.go2.programming_actuator.programming_actuator_client import ProgrammingActuatorClient

conn = RobotConnection.from_env().connect()
pa = ProgrammingActuatorClient(conn)
pa.SetTimeout(10)
pa.Init()

print(pa.GetHotkeyList())
pa.UploadProgram("1234567890", source_text, "L1+Y")   # source_text: program from the app's format
print(pa.GetHotkeyList())                              # L1+Y now bound to 1234567890
pa.UploadProgram("", "", "L1+Y")                       # unbind
conn.close()
```

## Topics

`rt/programming_actuator/command` and `rt/programming_actuator/feedback` (`PROGRAMMING_ACTUATOR_COMMAND_TOPIC`, `PROGRAMMING_ACTUATOR_FEEDBACK_TOPIC`) are forwarded by the bridge. The programming service does not publish on them.
