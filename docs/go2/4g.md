# 4G · Go2

Switches the 4G modem connection on or off (robots with the 4G module).

| | |
|---|---|
| Service | `fourg_agent` (`rt/api/fourg_agent/request`) |
| Client | `unitree_webrtc_sdk.go2.fourg.fourg_client.FourGClient` |
| Async twin | `AsyncFourGClient` |
| Constants | `FOURG_SERVICE_NAME`, `FOURG_API_ID_*` in `fourg_client` |

## API overview

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `SetSwitch(enable)` | 1001 | `{"enable": 0 \| 1}` | code |
| `GetSwitch()` | 1002 | – | `(code, bool)` (reply `{"enable": int}`) |

### SetSwitch(enable)

Enables (`True`) or disables (`False`) 4G. The setting is persistent.

### GetSwitch()

Returns `(0, True|False)`. If the robot cannot read the setting, it does not reply and the client returns `(3104, None)`.

Other api_ids get no reply.

## Network status topic

`rt/public_network_status` reports the robot's Internet uplink as a JSON **string**:

```json
{"network_status": "NetworkStatus.ON_WIFI_CONNECTED"}
```

Values: `NetworkStatus.DISCONNECTED`, `NetworkStatus.ON_WIFI_CONNECTED`, `NetworkStatus.ON_4G_CONNECTED`. It is published when the status changes.

## Example

```python
from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.go2.fourg.fourg_client import FourGClient

conn = RobotConnection.from_env().connect()
fg = FourGClient(conn)
fg.Init()
print(fg.GetSwitch())       # (0, True)
conn.close()
```
