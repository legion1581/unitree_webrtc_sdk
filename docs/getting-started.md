# Getting Started

This page covers how to open a connection to a robot and make your first calls. For the API of a given robot, see its pages, for example [Go2](go2/index.md).

- [Connection methods](#connection-methods)
- [RobotConnection](#robotconnection)
- [Configuration from environment variables](#configuration-from-environment-variables)
- [The AES key](#the-aes-key)
- [Default connection: ChannelFactoryInitialize](#default-connection-channelfactoryinitialize)
- [Blocking clients and Async clients](#blocking-clients-and-async-clients)
- [Context managers](#context-managers)
- [Robot fault reports](#robot-fault-reports)
- [Logging](#logging)
- [Connection errors](#connection-errors)

## Connection methods

The robot accepts **one WebRTC peer at a time**. Close the Unitree app (or any other WebRTC client) before you connect.

| Method | When to use | Required arguments |
|---|---|---|
| `LocalAP` | Your computer is on the robot's own Wi-Fi hotspot. The robot is at `192.168.12.1`. | `aes_key` |
| `LocalSTA` (default) | Robot and computer are on the same LAN. | `ip`, or `serial_number` for multicast discovery; `aes_key` |
| `Remote` | The robot is on another network. Traffic is relayed through Unitree's cloud (TURN). | `serial_number`, `username`, `password` (your Unitree account); optional `region` |

```python
from unitree_webrtc_sdk import RobotConnection

# Robot's hotspot (AP mode)
conn = RobotConnection(method="LocalAP", aes_key="<32 hex chars>")

# Same LAN, by IP
conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>")

# Same LAN, IP found by multicast discovery from the serial number
conn = RobotConnection(serial_number="B42D2000XXXXXXXX", aes_key="<32 hex chars>")

# Remote, through the Unitree cloud
conn = RobotConnection(serial_number="B42D2000XXXXXXXX", method="Remote",
                       username="<account e-mail>", password="<password>", region="global")

conn.connect()
```

`method` accepts the names above (case-insensitive), the short forms `"ap"`, `"sta"`, `"sta-l"`, `"remote"`, `"sta-t"`, or a `unitree_webrtc_connect.WebRTCConnectionMethod` value.

## RobotConnection

```python
RobotConnection(
    ip=None,                  # robot IP (LocalSTA). Optional when serial_number is given.
    serial_number=None,       # needed for Remote and for discovery; default log name
    *,
    method=None,              # "LocalSTA" (default) | "LocalAP" | "Remote"
    aes_key=None,             # 32 hex chars, see "The AES key"
    username=None,            # Unitree account (Remote only)
    password=None,
    region="global",          # "global" or "cn" cloud (Remote only)
    robot="Go2",              # RobotType or its name: Go2, As2, R1, G1, H2
    name=None,                # label used in logs; default: serial number or IP
    connect_timeout=15.0,     # seconds to wait for the data channel to open
    request_timeout=5.0,      # default RPC timeout of every client bound to it
)
```

The constructor validates the arguments: `LocalSTA` without `ip` or `serial_number`, and `Remote` without `serial_number`, `username` and `password`, raise `ValueError`.

Main members (full list in [Core API](core-api.md#robotconnection)):

| Member | Description |
|---|---|
| `connect()` / `await connect_async()` | Open the session. Returns the connection, so `RobotConnection(...).connect()` can be chained. |
| `close()` / `await close_async()` | Close the session. |
| `reconnect()` / `await reconnect_async()` | Close and open again. Subscriptions are restored automatically. |
| `is_connected` | `True` while the data channel is open. |
| `ip` | After a discovery connect, holds the IP that was found. |
| `on_error(callback)`, `active_errors` | Robot fault reports, see below. |

## Configuration from environment variables

`RobotConnection.from_env(**overrides)` builds a connection from `UNITREE_*` variables. Keyword arguments override the environment. All examples in the repository use it.

| Variable | Argument | Default |
|---|---|---|
| `UNITREE_ROBOT_IP` | `ip` | |
| `UNITREE_SERIAL_NUMBER` | `serial_number` | |
| `UNITREE_CONNECTION_METHOD` | `method` | `LocalSTA` |
| `UNITREE_AES_KEY` (or `UNITREE_AES_128_KEY`) | `aes_key` | |
| `UNITREE_USERNAME` | `username` | |
| `UNITREE_PASSWORD` | `password` | |
| `UNITREE_REGION` | `region` | `global` |
| `UNITREE_ROBOT` | `robot` | `Go2` |

```sh
export UNITREE_ROBOT_IP=192.168.123.161
export UNITREE_AES_KEY=<32 hex chars>
python examples/go2/vui_client.py
```

```python
conn = RobotConnection.from_env(request_timeout=10.0).connect()
```

## The AES key

On every robot the local WebRTC handshake is encrypted with a **per-robot AES-128 key**. Pass it as `aes_key`: 16 bytes written as 32 hex characters. The key is needed for `LocalAP` and `LocalSTA`. `Remote` connections do not use it. Older firmware uses a fixed key that the transport handles on its own, so `aes_key` is ignored there.

The key belongs to the robot and does not change when the robot is paired again. Unitree's cloud stores it for the account the robot is bound to. The transport package includes a command that reads it with your Unitree account:

```sh
unitree-fetch-aes-key --email <account e-mail> --password '<password>' --device-type Go2
unitree-fetch-aes-key --email <account e-mail> --sn B42D2000XXXXXXXX --device-type Go2 --quiet
```

`--device-type` is the robot family the account is signed as: `Go2` for a Go2; `As2`, `R1`, `G1` or `H2` for the robots of the Unitree Explorer app (one account lists all of them).

Fetch it once and keep it locally (for example in `UNITREE_AES_KEY`).

A missing key raises `AesKeyRequiredError`. A wrong key raises `AesKeyRejectedError`. Both are exported by `unitree_webrtc_connect`.

## Default connection: ChannelFactoryInitialize

DDS programs call `ChannelFactoryInitialize(0, "eth0")` once, and every client and channel then uses that DDS participant. The WebRTC equivalent registers a **default connection**:

```python
from unitree_webrtc_sdk import ChannelFactoryInitialize, RobotConnection
from unitree_webrtc_sdk.go2.sport.sport_client import SportClient

conn = RobotConnection.from_env().connect()
ChannelFactoryInitialize(conn)     # returns conn; extra positional arguments are ignored

sport = SportClient()              # uses the default connection
sport.SetTimeout(10.0)
sport.Init()
sport.StandUp()
```

Every client, `ChannelSubscriber`, `ChannelPublisher` and helper class also accepts `connection=` (as the first positional argument for clients). An explicit connection always wins over the default. Programs that talk to more than one robot should pass it explicitly. See [Multi-Robot](multi-robot.md).

A client created without a connection, used before `ChannelFactoryInitialize`, raises `RuntimeError("no connection: ...")` on its first call.

`Init()` must be called on every client before use: it registers the api_ids. Calling an api_id that is not registered returns `3103` without sending anything.

## Blocking clients and Async clients

Every service client exists in two forms with identical method names, arguments and return values:

| Class | Methods | Use from |
|---|---|---|
| `SportClient`, `VuiClient`, ... | blocking | normal scripts and threads (DDS style) |
| `AsyncSportClient`, `AsyncVuiClient`, ... | coroutines (`await`) | asyncio programs |

The blocking class is derived from the async class. Methods that do not wait for a reply (for example `SportClient.Move`, `VuiClient.QuitLed`, `ObstaclesAvoidClient.Move`) are plain functions in **both** classes, so you do not `await` them on the async client either.

**Blocking use.** `connect()` starts one shared background event-loop thread (named `unitree-webrtc-loop`) the first time it is needed. Every connection opened with `connect()` lives on that loop. Blocking calls hand their coroutine to that loop and wait for the result.

**Async use.** A connection opened with `await connect_async()` (or `async with`) lives on **your** running loop. Async clients can be awaited from any loop. The SDK moves each call to the connection's loop when needed.

```python
import asyncio
from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.go2.robot_state.robot_state_client import AsyncRobotStateClient
from unitree_webrtc_sdk.go2.vui.vui_client import AsyncVuiClient

async def main():
    async with RobotConnection.from_env() as conn:
        vui, rsc = AsyncVuiClient(conn), AsyncRobotStateClient(conn)
        vui.Init()
        rsc.Init()
        (c1, volume), (c2, services) = await asyncio.gather(vui.GetVolume(), rsc.ServiceList())
        print(volume, len(services or []))

asyncio.run(main())
```

**Do not make blocking calls on the connection's loop thread.** Subscriber callbacks, frame listeners and error callbacks run on that thread. A blocking client call made there would deadlock, so the SDK raises `RuntimeError("blocking call made on the connection's own event loop ...")` instead. Inside callbacks, either hand the work to another thread or schedule the Async client:

```python
import asyncio
from unitree_webrtc_sdk.go2.sport.sport_client import AsyncSportClient

asport = AsyncSportClient(conn); asport.Init()

def on_state(msg):                      # runs on the connection's loop thread
    if msg.imu_state.rpy[0] > 0.5:
        asyncio.ensure_future(asport.StopMove())
```

Likewise, `connect()` and `close()` cannot be called from the connection's own loop. Use `connect_async()` and `close_async()` there.

## Context managers

| Object | `with` | `async with` |
|---|---|---|
| `RobotConnection` | `connect()` / `close()` | `connect_async()` / `close_async()` |
| `ChannelSubscriber` | `Close()` on exit (call `Init` inside) | |
| `VideoStream`, `WirelessController`, `SportModeMonitor` | `Start()` / `Stop()` | |

```python
with RobotConnection.from_env() as conn:
    ChannelFactoryInitialize(conn)
    ...
```

## Robot fault reports

The robot sends its fault list (the list the app shows as errors) over the data channel. The connection turns it into callbacks:

```python
conn = RobotConnection.from_env()
conn.on_error(lambda ev: print(ev["type"], ev["errors"]))   # register before connect() to get the initial list
conn.connect()
...
print(conn.active_errors)    # [[timestamp, source, code], ...]
```

`ev["type"]` is `"errors"` (the full list, sent after connect), `"add_error"` or `"rm_error"`. Each error is `[timestamp, source, code]`. `on_error` returns a function that unregisters the callback. Source and code meanings are on each robot's Error Codes page, for example [Go2 Error Codes](go2/error-codes.md#robot-fault-reports).

## Logging

The library never configures logging on its own. Its loggers are under `unitree_webrtc_sdk`. Status lines that the transport would otherwise print go to the `unitree_webrtc_connect` logger. To print both to stderr:

```python
import logging
from unitree_webrtc_sdk import enable_logging

enable_logging()                                   # SDK at INFO, transport/aiortc/aioice at WARNING
enable_logging(logging.DEBUG, transport_level=logging.INFO)
```

At `DEBUG`, every RPC timeout and send failure is logged with its service name and api_id.

## Connection errors

`connect()` raises the transport's exceptions. All of them are exported by `unitree_webrtc_connect`:

| Exception | Meaning |
|---|---|
| `AesKeyRequiredError` | The robot needs `aes_key` and none was given. |
| `AesKeyRejectedError` | The key does not belong to this robot. |
| `RobotBusyError` | Another WebRTC client (usually the Unitree app) is connected. |
| `LocalSignalingPortError` | The robot's signaling ports (9991 / 8081) are not reachable at that IP. |
| `NoSdpAnswerError` | The robot answered the signaling request without a usable SDP. |
| `DataChannelTimeoutError` | The data channel did not open in time. |
| `UnitreeCloudError`, `UnitreeCloudBlockedError` | Remote login or cloud request failed. |

Calls on a closed connection do not raise. Request methods return `3102` (send error), and `ChannelPublisher.Write` raises the SDK's `ConnectionError` (`unitree_webrtc_sdk.core.connection.ConnectionError`).

## Next steps

- [Go2](go2/index.md): Go2 services and topics.
- [Porting from DDS](porting-from-dds.md): if you have DDS code already.
- The `examples/` folder of the repository: one script per service.
