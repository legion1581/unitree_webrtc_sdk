# Bash Runner · H2

Reads robot information (serial number, firmware and hardware version, remote pairing, IP addresses) and starts the self test.

| | |
|---|---|
| Service | `bashrunner` (`rt/api/bashrunner/request`) |
| Client | `unitree_webrtc_sdk.h2.bashrunner.bashrunner_client.BashRunnerClient` |
| Async twin | `AsyncBashRunnerClient` |
| Constants | `BASHRUNNER_SCRIPTS_INFO`, `BASHRUNNER_SELFTEST_TOPIC`, `BASHRUNNER_ERR_*` in `bashrunner_client` |
| Self-test topic | `rt/selftest` |

The service runs commands from a fixed list on the robot. The client exposes only the read-only information commands and the self test. The robot's other commands recalibrate joints, the IMU, the motors and the remote, or reset the Wi-Fi settings; the SDK does not expose them.

## API overview

Every method sends api_id 1001 with `{"script": "<name>"}`. The reply is `{"type": str, "info": str}`; the getters return `info` with surrounding whitespace removed.

| Method | Script | Returns |
|---|---|---|
| `GetSerialNumber()` | `get_sn.sh` | `(code, str)` |
| `GetSoftwareVersion()` | `get_software_version.sh` | `(code, str)`: firmware package version |
| `GetHardwareVersion()` | `get_hardware_version.sh` | `(code, str)` |
| `GetMachineType()` | `get_machine_type.sh` | `(code, str)` |
| `GetRfCode()` | `get_rfcode.sh` | `(code, str)`: id of the paired remote |
| `GetRfPower()` | `get_rfpower.sh` | `(code, str)`: RF power setting |
| `GetIpAddress()` | `get_ip_address.sh` | `(code, {"wlan0": ip, "wlan1": ip})` |
| `RunSelfTest()` | `run_test.sh` | code |

- `code` is the command's **exit status** (0 = success), or one of:

| Code | Constant | Meaning |
|---|---|---|
| 400 | `BASHRUNNER_ERR_BAD_REQUEST` | Bad JSON, missing `script`, too many arguments |
| 403 | `BASHRUNNER_ERR_UNSAFE` | Argument refused |
| 404 | `BASHRUNNER_ERR_UNKNOWN_COMMAND` | Not on the robot's list (`info` is `"illegible"`) |
| 124 | `BASHRUNNER_ERR_TIMEOUT` | The command ran longer than 15 s |

- Commands can take several seconds. Use `SetTimeout(10)`.

## Self test

`RunSelfTest()` replies at once; the test output streams on `rt/selftest`, one string per message.

```python
from unitree_webrtc_sdk import ChannelSubscriber

out = ChannelSubscriber("rt/selftest")
out.Init(lambda line: print(line))
print(br.RunSelfTest())                 # 0: test started
```

## Example

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.h2.bashrunner.bashrunner_client import BashRunnerClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="H2").connect()
ChannelFactoryInitialize(conn)

br = BashRunnerClient()
br.SetTimeout(10)
br.Init()
print(br.GetSerialNumber())             # (0, '<serial number>')
print(br.GetSoftwareVersion())          # (0, '<firmware version>')
print(br.GetIpAddress())                # (0, {'wlan0': '...', 'wlan1': '...'})
print(br.GetRfCode())
conn.close()
```
