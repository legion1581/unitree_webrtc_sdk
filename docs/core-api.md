# Core API

Reference for the robot-independent part of the package. Names exported from the package root:

```python
from unitree_webrtc_sdk import (
    RobotConnection, RobotType,
    ChannelFactoryInitialize, ChannelSubscriber, ChannelPublisher, Msg,
    rpc_error_description, enable_logging, __version__,
)
```

| Module | Contents |
|---|---|
| `unitree_webrtc_sdk.core.connection` | `RobotConnection`, `ConnectionError` |
| `unitree_webrtc_sdk.core.channel` | `ChannelFactoryInitialize`, `ChannelSubscriber`, `ChannelPublisher`, `TOPIC_ALIASES` |
| `unitree_webrtc_sdk.core.msg` | `Msg`, `MsgList`, `to_msg` |
| `unitree_webrtc_sdk.core.robot_type` | `RobotType` |
| `unitree_webrtc_sdk.rpc.client` | `Client` (async base of every service client), `make_blocking` |
| `unitree_webrtc_sdk.rpc.internal` | RPC constants (`RPC_ERR_*`), `rpc_error_description` |
| `unitree_webrtc_sdk.media` | `VideoStream`, `AudioReceiver`, `AudioPlayer` |
| `unitree_webrtc_sdk.comm.motion_switcher` | `MotionSwitcherClient` |
| `unitree_webrtc_sdk.go2.*` | Go2 service clients and helpers |

## RobotConnection

One WebRTC session to one robot. The constructor arguments are documented in [Getting Started](getting-started.md#robotconnection).

### Lifecycle

| Member | Description |
|---|---|
| `connect() -> RobotConnection` | Connect and block until the data channel is open, on the shared background loop. Raises `RuntimeError` if called on the connection's own loop. |
| `await connect_async() -> RobotConnection` | Connect from a running asyncio loop. The connection then lives on that loop. |
| `close()` / `await close_async()` | Disconnect. Does nothing if not connected. |
| `reconnect()` / `await reconnect_async()` | `close` followed by `connect`. Topic subscriptions are restored after reconnecting. |
| `from_env(**overrides)` *(classmethod)* | Build from `UNITREE_*` environment variables. |
| `with` / `async with` | Connect on enter, close on exit. |

### Properties

| Property | Description |
|---|---|
| `is_connected` | `True` while the data channel is open. |
| `name` | Label used in log lines. |
| `ip`, `serial_number`, `method`, `aes_key`, `region`, `robot` | Constructor values. `ip` is filled in after a discovery connect. |
| `request_timeout` | Default RPC timeout (seconds) of every client bound to this connection. You can assign to it. |
| `connect_timeout` | Seconds to wait for the data channel during connect. |
| `loop` | The asyncio loop the connection lives on. Raises `ConnectionError` before the first connect. |
| `raw` | The underlying `unitree_webrtc_connect.UnitreeWebRTCConnection` (peer connection, data channel, lidar decoder). |
| `datachannel` | `raw.datachannel`, or `None`. |
| `active_errors` | Robot faults currently active, as `[[timestamp, source, code], ...]`. |

### Topics and requests (low level)

Service clients and `ChannelSubscriber` are built on these methods. You rarely need them directly.

| Method | Description |
|---|---|
| `subscribe(topic, callback) -> unsubscribe` | Register `callback(message)` for a topic. Use the bridge name here, for example `rt/lf/lowstate`; aliases are not applied. The callback receives the full transport message `{"type", "topic", "data"}` on the loop thread. Several callbacks can share a topic: the robot is subscribed only once. |
| `publish(topic, data=None, msg_type=None)` | Fire-and-forget publish. Thread-safe. Raises `ConnectionError` when the data channel is closed. |
| `await request(topic, payload, timeout=None) -> dict` | Send a `req` message and wait for the matching response message. Raises `asyncio.TimeoutError`. |
| `publish_request_noreply(topic, payload)` | Send a `req` message without waiting for a reply. |
| `next_request_id() -> int` | Unique request id for this connection. |
| `await set_traffic_saving(on) -> bool` | Turn the bridge's traffic-saving mode on or off. It must be off for high-rate topics such as the lidar voxel map. `LidarClient` does this for you. |

### Media (low level)

| Method | Description |
|---|---|
| `add_frame_listener(kind, callback) -> remove` | Receive decoded frames: `"video"` gives `av.VideoFrame`, `"audio"` gives `av.AudioFrame`. The callback runs on the loop thread. |
| `set_media_channel(kind, on)` | Ask the robot to start or stop sending `"video"` or `"audio"`. |
| `add_track(track)` | Send a local aiortc audio `MediaStreamTrack` to the robot. |

`VideoStream`, `AudioReceiver` and `AudioPlayer` wrap these. See each robot's Media page, for example [Go2 Media](go2/media.md).

### Robot faults

| Method | Description |
|---|---|
| `on_error(callback) -> remove` | `callback(event)` with `event = {"type": "errors" \| "add_error" \| "rm_error", "errors": [[ts, source, code], ...]}`. |
| `active_errors` | The current list, updated from those events. |

## Service clients (common methods)

Every service client derives from `Client` and has these methods in addition to its service API:

| Method | Returns | Description |
|---|---|---|
| `Init()` | `None` | Register the client's api_ids. Call once before any request. |
| `SetTimeout(seconds)` | `None` | RPC timeout for this client. Default: the connection's `request_timeout` (5 s). |
| `GetTimeout()` | `float` | Current timeout. |
| `GetApiVersion()` | `str` | Client API version (set by `Init`). |
| `GetServerApiVersion()` | `(code, str)` | Ask the service for its API version (api_id 1). Only some services answer. See each robot's overview page. |
| `IsApiRegistered(apiId)` | `bool` | |
| `CallApi(apiId, parameter=None, noReply=False)` | `(code, reply)` | Call **any** api_id of the service, registered or not. `parameter` is a dict, a list or a ready JSON string. A dict or list is JSON-encoded, and the reply is JSON-decoded when possible. With `noReply=True` it returns `(code, None)` without waiting. |
| `connection` | `RobotConnection` | The robot this client talks to (property). |
| `service_name` | `str` | The service name (property). |

Some actions answer only when they have finished (for example sport gestures). Clients raise the timeout for those api_ids automatically: the effective timeout is `max(SetTimeout value, action duration + 2 s)`.

`CallApi` is the way to reach api_ids that have no wrapper method:

```python
from unitree_webrtc_sdk.go2.robot_state.robot_state_client import RobotStateClient

rsc = RobotStateClient(); rsc.Init()
code, reply = rsc.CallApi(1003)               # same as ServiceList(), but returns raw JSON
```

### Request methods vs no-reply methods

Request methods wait for the robot's response and return its status code. No-reply methods (`Move`, `QuitLed`, ...) send the request with `policy.noreply = true` and return `0` once it is queued, or `3102` if it could not be sent. They never report a server-side refusal.

### Writing your own client

A client for a service the package does not wrap:

```python
from unitree_webrtc_sdk.rpc.client import Client, make_blocking

class AsyncMyClient(Client):
    def __init__(self, connection=None):
        super().__init__("my_service", connection)     # rt/api/my_service/request

    def Init(self):
        self._RegistApi(1001, 0)                       # api_id, priority

    async def GetThing(self):
        return await self._CallField(1001, "thing")    # -> (code, reply["thing"])

MyClient = make_blocking(AsyncMyClient)                # blocking twin, same method names
```

Helpers available to subclasses: `_CallJson(api, param)` returns `(code, decoded)`, `_CallCode(api, param)` returns `code`, `_CallField(api, field, param)` returns `(code, value)`, `_CallNoReply(api, json_str)` returns `code`, and `_SetApiMinTimeout(api, seconds)`. The robot's `webrtc_bridge` forwards only the services in its own list, so a client for a service outside that list gets no reply.

## Wire format

A request is the `unitree_api::msg::dds_::Request_` structure as JSON:

```json
{"type": "req", "topic": "rt/api/vui/request",
 "data": {"header": {"identity": {"id": 123456, "api_id": 1004},
                     "policy": {"priority": 0, "noreply": false}},
          "parameter": "{}"}}
```

The response:

```json
{"type": "res", "topic": "rt/api/vui/response",
 "data": {"header": {"identity": {"id": 123456, "api_id": 1004}, "status": {"code": 0}},
          "data": "{\"volume\": 5}"}}
```

`parameter` and `data` are JSON strings, as in DDS. If a response carries an api_id different from the request's, the client returns `3105`. A response without a valid header returns `3106`.

## Msg

Topic messages are delivered as `Msg`: a `dict` subclass whose keys are also attributes, recursively. Lists are `MsgList`, whose dict items are also `Msg`.

```python
msg.imu_state.rpy[0]            # same as msg["imu_state"]["rpy"][0]
[m.q for m in msg.motor_state]
msg.get("foot_force")
```

Accessing an unknown attribute raises `AttributeError`. Strings and numbers are delivered unchanged. Topics that carry a JSON **string** must be decoded with `json.loads` first; each robot's Topics page says which ones do.

## Errors and descriptions

```python
from unitree_webrtc_sdk import rpc_error_description

code = sport.Hello()
if code != 0:
    print(code, rpc_error_description(code))    # e.g. 3203 API not implemented on the server (server)
```

`rpc_error_description` knows the generic RPC codes and the codes of every service module that has been imported. Unknown codes give `"Unknown error code (<code>)"`.

| Code | Constant | Meaning |
|---|---|---|
| 0 | `RPC_OK` | OK |
| 3001 | `RPC_ERR_UNKNOWN` | Unknown error |
| 3102 | `RPC_ERR_CLIENT_SEND` | Request could not be sent (not connected, channel closed) |
| 3103 | `RPC_ERR_CLIENT_API_NOT_REG` | api_id not registered (forgot `Init()`) |
| 3104 | `RPC_ERR_CLIENT_API_TIMEOUT` | No reply within the timeout |
| 3105 | `RPC_ERR_CLIENT_API_NOT_MATCH` | Reply api_id does not match the request |
| 3106 | `RPC_ERR_CLIENT_API_DATA` | Reply could not be parsed |
| 3107 | `RPC_ERR_CLIENT_LEASE_INVALID` | Invalid lease (client) |
| 3201 | `RPC_ERR_SERVER_SEND` | Server could not send the reply |
| 3202 | `RPC_ERR_SERVER_INTERNAL` | Internal server error |
| 3203 | `RPC_ERR_SERVER_API_NOT_IMPL` | api_id not implemented by the service |
| 3204 | `RPC_ERR_SERVER_API_PARAMETER` | Parameter error |
| 3205 | `RPC_ERR_SERVER_LEASE_DENIED` | Request rejected (lease) |
| 3206 | `RPC_ERR_SERVER_LEASE_NOT_EXIST` | Lease does not exist |
| 3207 | `RPC_ERR_SERVER_LEASE_EXIST` | Lease already exists |

Service-specific codes are listed per robot, for example [Go2 Error Codes](go2/error-codes.md).

## RobotType

`RobotType.GO2`, `G1`, `R1`, `H2`, `AS2` (values `"Go2"`, `"G1"`, `"R1"`, `"H2"`, `"As2"`). `RobotType.parse(value)` accepts a member or a name in any case. The robot type selects the cloud application headers and the multicast discovery group. Go2, R1, G1, H2 and As2 clients are implemented in this release.

## enable_logging

```python
enable_logging(level=logging.INFO, transport_level=logging.WARNING)
```

Adds a stderr handler to the `unitree_webrtc_sdk` logger at `level`, and sets `unitree_webrtc_connect`, `aiortc`, `aioice` and the root logger to `transport_level`.
