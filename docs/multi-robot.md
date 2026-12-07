# Multi-Robot

One `RobotConnection` is one WebRTC session to one robot. Open one connection per robot and bind every client, subscriber and helper to its robot with `connection=`. Connections are fully independent. Each has its own request ids, subscriptions, timeouts and fault list.

## Blocking style

```python
from concurrent.futures import ThreadPoolExecutor
from unitree_webrtc_sdk import RobotConnection, ChannelSubscriber
from unitree_webrtc_sdk.go2.vui.vui_client import VuiClient

robots = [
    RobotConnection("192.168.123.161", aes_key="<32 hex chars>", name="dog-a"),
    RobotConnection("192.168.123.162", aes_key="<32 hex chars>", name="dog-b"),
]

with ThreadPoolExecutor() as pool:                 # connect in parallel
    list(pool.map(RobotConnection.connect, robots))

for conn in robots:
    vui = VuiClient(conn)                          # bound to this robot
    vui.Init()
    print(conn.name, vui.GetVolume())

subs = [ChannelSubscriber("rt/lowstate", connection=c) for c in robots]
for conn, sub in zip(robots, subs):
    sub.Init(lambda msg, n=conn.name: print(n, msg.bms_state.soc))

...
for conn in robots:
    conn.close()
```

All blocking connections share one background event-loop thread. A blocking call waits only for its own reply, so calls to different robots from different threads run concurrently.

## asyncio style

With `Async*` clients, requests to many robots run concurrently from a single coroutine:

```python
import asyncio
from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.go2.sport.sport_client import AsyncSportClient

async def main(ips, key):
    conns = [RobotConnection(ip, aes_key=key) for ip in ips]
    await asyncio.gather(*(c.connect_async() for c in conns))
    try:
        sports = [AsyncSportClient(c) for c in conns]
        for s in sports:
            s.Init()
        codes = await asyncio.gather(*(s.Hello() for s in sports))   # all wave at once
        print(codes)
    finally:
        await asyncio.gather(*(c.close_async() for c in conns))

asyncio.run(main(["192.168.123.161", "192.168.123.162"], "<32 hex chars>"))
```

Connections opened with `connect_async()` live on the loop that opened them. Async clients can be awaited from any loop.

## Rules

- **Pass `connection=` everywhere.** `ChannelFactoryInitialize(conn)` sets one process-wide default. With several robots, a client created without `connection=` silently talks to whichever robot was registered last.
- **No-reply commands are per connection.** `Move` and the virtual remote must be sent to each robot continuously, at their required rate. Use one `WirelessController(conn)` or one `Move` loop per robot.
- **Name your connections.** `name=` appears in every log line and in `repr(conn)`. The default is the serial number or IP.
- **Per-robot timeouts.** `RobotConnection(request_timeout=...)` sets the default for that robot's clients. `client.SetTimeout()` overrides it per client.
- **Faults per robot.** Register `conn.on_error(...)` on each connection. `conn.active_errors` is per robot.
- **One peer per robot.** Each robot accepts a single WebRTC client. Two programs, or a program and the Unitree app, cannot hold the same robot at the same time.
- **Reconnects are independent.** `conn.reconnect()` affects one robot and restores its topic subscriptions.
