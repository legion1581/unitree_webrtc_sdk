# Bash Runner · Go2

Runs whitelisted maintenance scripts on the robot (`BashRunnerClient`), and reads or writes the assistant's free-text note (`AssistantRecorderClient`). One robot service serves both.

| | |
|---|---|
| Services | `bashrunner`, `assistant_recorder` |
| Clients | `unitree_webrtc_sdk.go2.bashrunner.bashrunner_client.BashRunnerClient`, `AssistantRecorderClient` |
| Async twins | `AsyncBashRunnerClient`, `AsyncAssistantRecorderClient` |
| Constants | `unitree_webrtc_sdk.go2.bashrunner.bashrunner_api` |
| Self-test topic | `rt/selftest` |

## BashRunnerClient

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `Run(script)` | 1001 | `{"script": "<name> [args...]"}` | `(code, {"type": str, "info": str})` |
| `GetSerialNumber()` | 1001 | `{"script": "get_sn.sh"}` | `(code, str)` |
| `GetHardwareVersion()` | 1001 | `{"script": "get_hardware_version.sh"}` | `(code, str)` |
| `GetIpAddress()` | 1001 | `{"script": "get_ip_address.sh"}` | `(code, {"wlan0": ip, "wlan1": ip, "wwan0": ip})` |
| `GetBasicServiceErrorCode()` | 1001 | `{"script": "get_basic_service_error_code.sh"}` | `(code, str)` |
| `RunSelfTest()` | 1001 | `{"script": "run_test.sh"}` | code |

The service ignores the api_id (any id works and is echoed back). The client uses 1001, as the C++ `BashRunnerClient` does.

### Run(script)

Runs `<name>` with the given arguments, but only if `<name>` is in the whitelist below.

- `code` is the script's **exit status** (0 = success). For `stop_sport_mode.sh` the status is inverted.
- `type` is `"content acquisition"` for information scripts and `"command execution"` for actions.
- `info` is the script's output (stripped by the helper methods).
- **A name that is not in the whitelist gets no reply.** The client times out and returns `3104`.

Scripts can take several seconds. Use `SetTimeout(10)`.

### Whitelist

Information (`BASHRUNNER_SCRIPTS_INFO`):

| Script | Returns |
|---|---|
| `get_sn.sh` | Robot serial number |
| `get_hardware_version.sh` | Hardware version |
| `get_rfid.sh` | RF code of the remote link |
| `get_rfpower.sh` | RF power setting |
| `get_whole_packet_version.sh` | Firmware package version |
| `get_basic_service_error_code.sh` | Low-level service error code |
| `get_ip_address.sh` | `info` is a dict `{"wlan0", "wlan1", "wwan0"}` |

Actions (`BASHRUNNER_SCRIPTS_ACTION`):

| Script | Effect |
|---|---|
| `run_test.sh` | Starts the self test. Replies at once with `{"type": "command execution", "info": "test is running"}`; the output streams on `rt/selftest`. |
| `start_sport_mode.sh`, `stop_sport_mode.sh` | Start or stop the `sport_mode` service |
| `set_remote_id.sh <id>` | Change the remote (clicker) id |
| `demarcate_turnon_clicker.sh`, `demarcate_turnoff_clicker.sh` | Turn the remote (clicker) link on or off |
| `demarcate_all_joints_0.sh`, `demarcate_all_joint_zerotorque.sh`, `demarcate_front_joints_12.sh`, `demarcate_rear_joints_12.sh`, `demarcate_imu.sh`, `demarcate_imu_zerotorque.sh`, `demarcate_save.sh` | **Joint and IMU calibration.** These rewrite the robot's calibration and cannot be undone. Run them only as part of a proper calibration procedure. |
| `test_error.sh`, `test_success.sh` | Return an error / success exit status |

### Self test

```python
from unitree_webrtc_sdk import ChannelSubscriber

out = ChannelSubscriber("rt/selftest")
out.Init(lambda line: print(line))      # each message is a str with test output
print(br.RunSelfTest())                 # 0: test started
```

### Example

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.go2.bashrunner.bashrunner_client import BashRunnerClient

conn = RobotConnection.from_env().connect()
ChannelFactoryInitialize(conn)

br = BashRunnerClient()
br.SetTimeout(10)
br.Init()
print(br.GetSerialNumber())             # (0, 'B42D2000XXXXXXXX')
print(br.GetHardwareVersion())
print(br.GetIpAddress())                # (0, {'wlan0': '...', 'wlan1': '...', 'wwan0': '...'})
print(br.Run("get_rfid.sh"))            # (0, {'type': 'content acquisition', 'info': '...'})
conn.close()
```

## AssistantRecorderClient

A free-text note stored on the robot. Initial content: `"No Content Yet"`.

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `Read()` | 1001 | – | `(code, str)` (reply `{"file_content": str}`) |
| `Write(content)` | 1002 | `{"write_content": str}` | code |

`Write` overwrites the whole note. Other api_ids get no reply.

```python
from unitree_webrtc_sdk.go2.bashrunner.bashrunner_client import AssistantRecorderClient

rec = AssistantRecorderClient(conn)
rec.Init()
code, note = rec.Read()
rec.Write("Battery swapped on Monday")
```
