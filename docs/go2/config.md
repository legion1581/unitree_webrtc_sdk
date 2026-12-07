# Config · Go2

The robot's persistent key/value configuration store. Robot services read settings from it, for example the payload description `sport_payload_json` that gates the sport tricks.

| | |
|---|---|
| Service | `config` (`rt/api/config/request`) |
| Client | `unitree_webrtc_sdk.go2.config.config_client.ConfigClient` |
| Async twin | `AsyncConfigClient` |
| Constants | `unitree_webrtc_sdk.go2.config.config_api` |
| API version | `1.0.0.1` (answers `GetServerApiVersion`) |

Entry names are 1 to 64 characters of `[A-Za-z0-9._-]`. Content is a string of at most 8192 bytes, usually JSON. Every change is stored persistently and gets a new epoch.

## API overview

| Method | api_id | Parameter JSON | Returns |
|---|---|---|---|
| `Set(name, content)` | 1001 | `{"name": str, "content": str}` | code |
| `Get(name)` | 1002 | `{"name": str}` | `(code, str)` (reply `{"content": str}`) |
| `Del(name)` | 1003 | `{"name": str}` | code |
| `Meta(name)` | 1004 | `{"name": str}` | `(code, ConfigMeta)` |
| `SubscribeChangeStatus(name, callback)` | – | – | `None` |

### Set(name, content)

Creates or overwrites an entry. **Robot services act on some entries** (for example `sport_payload_json`). Only change entries you know, and write the value back if you change one for testing.

### Get(name)

Returns `(0, content)`, or `(8202, None)` if the entry does not exist.

### Del(name)

Deletes an entry.

### Meta(name)

Returns a `ConfigMeta` dataclass. The raw reply is `{"meta": {...}}`.

| Field | Type | Description |
|---|---|---|
| `name` | str | Entry name |
| `lastModified` | str | `"YYYY-MM-DD hh:mm:ss"` |
| `size` | int | Content size in bytes |
| `epoch` | int | Change counter |

### SubscribeChangeStatus(name, callback)

Registers `callback(name, content)` for changes of entry `name`, through the topic `rt/config_change_status`. **the bridge does not forward `rt/config_change_status`, so the callback is never called over WebRTC.** Poll `Meta(name).epoch` instead.

## Example

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.go2.config.config_client import ConfigClient

conn = RobotConnection.from_env().connect()
ChannelFactoryInitialize(conn)

cfg = ConfigClient()
cfg.Init()

print(cfg.Get("sport_payload_json"))      # (0, '{"mass": 0.0, ...}') or (8202, None)

cfg.Set("my_app_settings", '{"hello": 1}')
code, meta = cfg.Meta("my_app_settings")
print(meta.size, meta.lastModified, meta.epoch)
cfg.Del("my_app_settings")
conn.close()
```

## Error codes

| Code | Constant | Meaning |
|---|---|---|
| 8202 | `CONFIG_ERR_NOT_FOUND` | Entry not found |
| 8203 | `CONFIG_ERR_NAME_INVALID` | Invalid name (1..64 chars of `[A-Za-z0-9._-]`) |
| 8204 | `CONFIG_ERR_TOO_LONG` | Name or content too long (content max 8192 bytes) |
| 8205 | `CONFIG_ERR_LOCK` | Entry lock failed |
