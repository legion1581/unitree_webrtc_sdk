# Remote Connection · G1

The robot's cloud / remote-access switch: whether the robot can be reached through the Unitree cloud (the app's remote mode and the SDK's `Remote` method). Same as on Go2; the full reference is on [Go2 Remote Connection](../go2/remote-connection.md).

| | |
|---|---|
| Service | `rm_con` (`rt/api/rm_con/request`), answered by the WebRTC bridge itself |
| Client | `unitree_webrtc_sdk.g1.remote_connection.remote_connection_client.RemoteConnectionClient` (re-exports the Go2 client) |
| Async twin | `AsyncRemoteConnectionClient` |
| Constants | `RM_CON_ON = 2`, `RM_CON_OFF = 1` |

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `GetEnabled()` | 1001 | – | `(code, bool)` (reply `{"enable_status": 2 \| 1}`) |
| `SetEnabled(enable)` | 1002 | `{"enable_status": 2 \| 1}` | code |

`SetEnabled(False)` disables remote access; local connections are not affected. The setting is persistent. **Do not disable remote access over a `Remote` connection** unless you can reach the robot locally afterwards.

```python
from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.g1.remote_connection.remote_connection_client import RemoteConnectionClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="G1").connect()
rc = RemoteConnectionClient(conn)
rc.Init()
print(rc.GetEnabled())                     # (0, True)
conn.close()
```
