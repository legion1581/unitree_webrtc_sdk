# Bash Runner · R1

Reads robot information (serial number, firmware and hardware version, remote pairing, IP addresses) and starts the self test.

| | |
|---|---|
| Service | `bashrunner` (`rt/api/bashrunner/request`) |
| Client | `unitree_webrtc_sdk.r1.bashrunner.bashrunner_client.BashRunnerClient` |
| Async twin | `AsyncBashRunnerClient` |
| Constants | `BASHRUNNER_SCRIPTS_INFO`, `BASHRUNNER_SELFTEST_TOPIC` in `bashrunner_client` |
| Self-test topic | `rt/selftest` |

The service runs named scripts on the robot. The client exposes only the read-only information scripts and the self test. The robot's other scripts recalibrate joints, the IMU and the remote; the SDK does not expose them.

## API overview

Every method sends api_id 1001 with `{"script": "<name>"}`. The reply is `{"type": str, "info": str}`; the getters return `info` with surrounding whitespace removed.

| Method | Script | Returns |
|---|---|---|
| `GetSerialNumber()` | `get_sn.sh` | `(code, str)` |
| `GetSoftwareVersion()` | `get_software_version.sh` | `(code, str)`: firmware package version |
| `GetHardwareVersion()` | `get_hardware_version.sh` | `(code, str)` |
| `GetMachineType()` | `get_machine_type.sh` | `(code, str)` |
| `GetCaliJointType()` | `get_calijoint_type.sh` | `(code, str)`: joint calibration type |
| `GetRfCode()` | `get_rfcode.sh` | `(code, str)`: id of the paired remote |
| `GetRfPower()` | `get_rfpower.sh` | `(code, str)`: RF power setting |
| `GetIpAddress()` | `get_ip_address.sh` | `(code, {"wlan0": ip, "wlan1": ip})` |
| `RunSelfTest()` | `run_test.sh` | code |

- `code` is the script's **exit status** (0 = success).
- A script name the robot does not know gets no reply (`3104`).
- Scripts can take several seconds. Use `SetTimeout(10)`.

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
from unitree_webrtc_sdk.r1.bashrunner.bashrunner_client import BashRunnerClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="R1").connect()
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
