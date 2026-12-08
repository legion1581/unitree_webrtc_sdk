# Config · As2

The robot's persistent key/value configuration store. Same service and client as on Go2; the full method reference is on [Go2 Config](../go2/config.md).

| | |
|---|---|
| Service | `config` (`rt/api/config/request`) |
| Client | `unitree_webrtc_sdk.as2.config.config_client.ConfigClient` (re-exports the Go2 client) |
| Async twin | `AsyncConfigClient` |

| Method | api_id | Returns |
|---|---|---|
| `Set(name, content)` | 1001 | code |
| `Get(name)` | 1002 | `(code, str)` |
| `Del(name)` | 1003 | code |
| `Meta(name)` | 1004 | `(code, ConfigMeta)` |

## As2 specifics

**The robot keeps its own calibration and settings in this store** (entries such as `*_offset_json`). Do not overwrite or delete entries your application did not create.

Use your own entry names for application data. `Get` of a missing name returns `(8202, None)`. A request that cannot be parsed (sent with `CallApi`) returns `8201`.

`SubscribeChangeStatus` is not usable over WebRTC (the change topic is not forwarded); poll `Meta(name).epoch` instead.

## Example

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.as2.config.config_client import ConfigClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="As2").connect()
ChannelFactoryInitialize(conn)

cfg = ConfigClient()
cfg.Init()
cfg.Set("my_app_settings", '{"hello": 1}')
print(cfg.Get("my_app_settings"))          # (0, '{"hello": 1}')
code, meta = cfg.Meta("my_app_settings")
print(meta.size, meta.lastModified, meta.epoch)
cfg.Del("my_app_settings")
conn.close()
```
