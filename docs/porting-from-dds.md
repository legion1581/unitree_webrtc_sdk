# Porting from DDS

Existing Python DDS client code ports with three edits:

1. Change the import prefix to `unitree_webrtc_sdk` (clients live under `unitree_webrtc_sdk.<robot>.<service>`, shared ones under `unitree_webrtc_sdk.comm`).
2. Replace `ChannelFactoryInitialize(0, "eth0")` with a `RobotConnection` and `ChannelFactoryInitialize(conn)`.
3. Drop the IDL type imports. Messages are dicts with attribute access, and the type argument is ignored.

## Example

```python
import time
from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.core.channel import ChannelFactoryInitialize, ChannelSubscriber
from unitree_webrtc_sdk.go2.sport.sport_client import SportClient

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>").connect()
ChannelFactoryInitialize(conn)

def on_state(msg):                                   # msg is a Msg (dict + attributes)
    print(msg.position, msg.imu_state.rpy)

sub = ChannelSubscriber("rt/sportmodestate")         # forwarded as rt/lf/sportmodestate
sub.Init(on_state, 10)

sport = SportClient()
sport.SetTimeout(10.0)
sport.Init()
sport.StandUp()
for _ in range(40):
    sport.Move(0.3, 0, 0)
    time.sleep(0.05)
sport.StopMove()

conn.close()
```

## Topic names

| DDS topic | Over WebRTC |
|---|---|
| `rt/lowstate` | Translated to `rt/lf/lowstate`, a low-rate copy of `LowState_` |
| `rt/sportmodestate` | Translated to `rt/lf/sportmodestate`, a low-rate copy of `SportModeState_` |
| `rt/wirelesscontroller` | Same name. Publishing works (virtual remote). |
| `rt/utlidar/switch`, `rt/uwbstate`, `rt/servicestate`, ... | Same name, if the bridge forwards it |
| `rt/lowcmd` | Not available |

Only topics the robot's bridge forwards are reachable. The full list for a robot is on its Topics page, for example [Go2 Topics](go2/topics.md).

## Behaviour differences

| Topic | DDS | WebRTC |
|---|---|---|
| Setup | `ChannelFactoryInitialize(domain, interface)` | `ChannelFactoryInitialize(conn)`, or pass `connection=` to each object |
| Default RPC timeout | 1 s | 5 s (`RobotConnection(request_timeout=...)`, or `SetTimeout` per client) |
| Long actions | Client times out unless you raise the timeout | Clients raise the timeout for actions the robot answers late (gestures, dances) |
| Message type | IDL dataclass | `Msg` (dict with attribute access) |
| State topic rate | `rt/sportmodestate` and `rt/lowstate` at full rate | Low-rate `lf` copies |
| Handler thread | DDS listener thread | Connection's event-loop thread; no blocking client calls inside it |
| Async API | none | `Async*Client` twins of every client |
| Several robots | one DDS domain per process | one `RobotConnection` per robot, see [Multi-Robot](multi-robot.md) |
| Lease (`enableLease`) | supported | Accepted and ignored |

## What is not available over WebRTC

- **Low-level control.** `rt/lowcmd` is not forwarded, so `LowCmd_` motor control cannot be done over WebRTC. Use DDS on the robot's Ethernet for that.
- **Full-rate state.** `rt/lowstate` and `rt/sportmodestate` arrive only as their low-rate `lf` copies.
- **Services outside the bridge's list.** The bridge forwards a fixed set of RPC services. Others, for example `slam_operate`, cannot be reached. The robot overview page lists the reachable services, for example [Go2](go2/index.md#services).
- **Raw point clouds.** `rt/utlidar/cloud` and similar DDS topics are not forwarded. The lidar is available as the compressed voxel map (see [Go2 Lidar](go2/lidar.md)).
- **Leases.** `WaitLeaseApplied` and lease ids are not used.

## Go2 sport differences you will meet when porting

These are robot facts, not WebRTC limits, but they affect old Go2 sport code:

- The only Go2 motion mode is `mcf`. `MotionSwitcherClient().SelectMode("normal")` returns `7004`.
- The `SwitchGait`, `BodyHeight`, `FootRaiseHeight`, `TrajectoryFollow` and `GetState` calls do not exist or do nothing on `mcf`. Read state from `rt/sportmodestate` instead. See [Go2 Sport](go2/sport.md).
- Flips and AI modes use the `20xx` api_ids on `mcf` (for example `BackFlip` is 2043).

## Extensions

Methods marked *extension* on the robot pages are extra robot functions, for example `SportClient.RageMode`, `VuiClient.SetLed` and `MotionSwitcherClient.SetDefaultMode`. Every client also has `CallApi(apiId, parameter)` for raw api_ids.
