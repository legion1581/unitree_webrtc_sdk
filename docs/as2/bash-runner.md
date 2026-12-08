# Bash Runner · As2

Reads robot information (serial number, hardware version, IP addresses) through the robot's whitelisted scripts (`BashRunnerClient`), and reads or writes the assistant's free-text note (`AssistantRecorderClient`). Same services, scripts and clients as on Go2; the full reference is on [Go2 Bash Runner](../go2/bash-runner.md).

| | |
|---|---|
| Services | `bashrunner`, `assistant_recorder` |
| Clients | `unitree_webrtc_sdk.as2.bashrunner.bashrunner_client.BashRunnerClient`, `AssistantRecorderClient` (re-export the Go2 clients) |
| Async twins | `AsyncBashRunnerClient`, `AsyncAssistantRecorderClient` |
| Self-test topic | `rt/selftest` |

## BashRunnerClient

| Method | Script | Returns |
|---|---|---|
| `Run(script)` | any whitelisted script | `(code, {"type": str, "info": str})` |
| `GetSerialNumber()` | `get_sn.sh` | `(code, str)` |
| `GetHardwareVersion()` | `get_hardware_version.sh` | `(code, str)` |
| `GetIpAddress()` | `get_ip_address.sh` | `(code, {"wlan0": ip, "wlan1": ip, "wwan0": ip})` |
| `GetBasicServiceErrorCode()` | `get_basic_service_error_code.sh` | `(code, str)`; `1` when the robot has no error record |
| `RunSelfTest()` | `run_test.sh` | code; output on `rt/selftest` |

Every call sends api_id 1001 with `{"script": "<name>"}`. `code` is the script's exit status (0 = success). A script that is not on the robot's whitelist gets no reply (`3104`). Scripts can take several seconds: use `SetTimeout(10)`.

The whitelist also holds joint and IMU calibration scripts (`demarcate_*.sh`), which rewrite the robot's calibration and cannot be undone; see [Go2 Bash Runner](../go2/bash-runner.md#whitelist) before calling anything other than the methods above.

## AssistantRecorderClient

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `Read()` | 1001 | – | `(code, str)` (reply `{"file_content": str}`) |
| `Write(content)` | 1002 | `{"write_content": str}` | code |

`Write` overwrites the whole note.

## Example

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.as2.bashrunner.bashrunner_client import BashRunnerClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="As2").connect()
ChannelFactoryInitialize(conn)

br = BashRunnerClient()
br.SetTimeout(10.0)
br.Init()
print(br.GetSerialNumber())       # (0, '<serial>')
print(br.GetIpAddress())          # (0, {'wlan0': '...', 'wlan1': '', 'wwan0': ''})
conn.close()
```
