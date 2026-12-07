# Remote Connection · Go2

The robot's cloud / remote-access switch: whether the robot can be reached through the Unitree cloud (the app's remote mode and the SDK's `Remote` method).

| | |
|---|---|
| Service | `rm_con` (`rt/api/rm_con/request`), answered by the WebRTC bridge itself |
| Client | `unitree_webrtc_sdk.go2.remote_connection.remote_connection_client.RemoteConnectionClient` |
| Async twin | `AsyncRemoteConnectionClient` |
| Constants | `RM_CON_ON = 2`, `RM_CON_OFF = 1` in `remote_connection_client` |

## API overview

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `GetEnabled()` | 1001 | – | `(code, bool)` (reply `{"enable_status": 2 \| 1}`) |
| `SetEnabled(enable)` | 1002 | `{"enable_status": 2 \| 1}` | code |

`enable_status` is **2 for on** and **1 for off**. The client converts it to and from `bool`.

### GetEnabled()

Returns `(0, True)` when remote access is enabled. If the setting cannot be read, the code is `-1`.

### SetEnabled(enable)

`SetEnabled(False)` disables remote access. The robot then cannot be reached in `Remote` mode, and the app shows it as offline when used over the cloud. Local connections (`LocalAP`, `LocalSTA`) are not affected. The setting is persistent.

The bridge accepts only 1 and 2. Any other value, or invalid JSON (sent with `CallApi`), gets no reply.

## Example

```python
from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.go2.remote_connection.remote_connection_client import RemoteConnectionClient

conn = RobotConnection.from_env().connect()          # a local connection
rc = RemoteConnectionClient(conn)
rc.Init()
code, enabled = rc.GetEnabled()
if code == 0 and not enabled:
    rc.SetEnabled(True)                              # allow cloud access again
conn.close()
```

**Do not disable remote access over a `Remote` connection** unless you can reach the robot locally afterwards.
