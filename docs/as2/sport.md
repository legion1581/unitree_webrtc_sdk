# Sport · As2

High-level locomotion: standing and lying down, walking, running and climbing gaits, body height and attitude, side gaits, handstand, biped stand and gestures.

| | |
|---|---|
| Service | `sport` (`rt/api/sport/request`) |
| Served by | `ai_sport`, the only motion mode (see [Motion Switcher](motion-switcher.md)) |
| Client | `unitree_webrtc_sdk.as2.sport.sport_client.SportClient` |
| Async twin | `AsyncSportClient` (same methods as coroutines; `Move` is a plain method in both) |
| Constants | `unitree_webrtc_sdk.as2.sport.sport_api` (`SPORT_API_ID_*`, `AS2_FSM_*`, `AS2_GAIT_*`, `AS2_SPEED_*`, `SPORT_API_DURATION`, `SPORT_ERR_*`) |
| State | `unitree_webrtc_sdk.as2.sport.sport_state` (`SportStateMonitor`) |
| API version | `1.0.0.1` |

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.as2.sport.sport_client import SportClient

conn = RobotConnection.from_env(robot="As2").connect()
ChannelFactoryInitialize(conn)

sport = SportClient()          # or SportClient(conn)
sport.SetTimeout(10.0)
sport.Init()

sport.RecoveryStand()          # from lying: stand up into the walking stand
sport.Greeting()               # returns when the gesture is finished
```

!!! warning "Safety"

    These calls move the robot. Keep clear space around it. `Damp()` is the stop button: it drops the robot from any state, also during a gesture (see [Priority](#priority-damp)).

## FSM states

Every API moves the robot between FSM states. The current state is `mode` in [`rt/sportmodestate`](topics.md#rtsportmodestate) and `fsm_id` in [`GetState()`](#getstate). Constants: `AS2_FSM_*`, names in `AS2_FSM_NAMES`.

| ID | Name | Entered by | Leaves to |
|---|---|---|---|
| 0 <span class="clip-open" data-robot="as2" data-clips="damp:Damp"></span> | PASSIVE | `Damp()`, a fall with auto-recovery off | `RecoveryStand()` → 3, `StandUp()` → 2 |
| 1 <span class="clip-open" data-robot="as2" data-clips="stand_down_up:StandDown → StandUp"></span> | STAND_DOWN | `StandDown()` | `StandUp()` → 2, `RecoveryStand()` → 3, `Damp()` |
| 2 <span class="clip-open" data-robot="as2" data-clips="stand_down_up:StandDown → StandUp,balance_stand:BalanceStand"></span> | STAND_UP | `StandUp()` | `BalanceStand()` → 3, `StandDown()` |
| 3 <span class="clip-open" data-robot="as2" data-clips="walk_forward:Forward,walk_left:Side step left,turn_right:Turn right"></span> | NORMAL_WALK | `BalanceStand()`, `SwitchGait(0)`, end of every gesture | the default walking state |
| 4 <span class="clip-open" data-robot="as2" data-clips="run:Run gait"></span> | SPORT_MODE | `SwitchGait(1)` | run gait |
| 5 <span class="clip-open" data-robot="as2" data-clips="climb:Climb gait"></span> | CLIMB_MODE | `SwitchGait(2)` | climb gait |
| 6 <span class="clip-open" data-robot="as2" data-clips="left_side_gait:LeftSideGait"></span> | LEFT_SIDE_GAIT | `LeftSideGait(True)` | `LeftSideGait(False)` → 3 |
| 7 <span class="clip-open" data-robot="as2" data-clips="right_side_gait:RightSideGait"></span> | RIGHT_SIDE_GAIT | `RightSideGait(True)` | `RightSideGait(False)` → 3 |
| 8 <span class="clip-open" data-robot="as2" data-clips="hand_stand:HandStand"></span> | HANDSTAND | `HandStand(True)` | `HandStand(False)` → 3 |
| 9 <span class="clip-open" data-robot="as2" data-clips="biped_stand:BipedStand"></span> | BIPED_STAND | `BipedStand(True)` | `BipedStand(False)` → 3 |
| 10, 11 | FRONT_FLIP, BACK_FLIP | not reachable through the API | |
| 12 <span class="clip-open" data-robot="as2" data-clips="recovery_stand:RecoveryStand"></span> | RECOVERY | `RecoveryStand()`, a fall with auto-recovery on | 3 when standing |
| 13 <span class="clip-open" data-robot="as2" data-clips="body_height:BodyHeight"></span> | BASE_HEIGHT | `BodyHeight(h)` | `BalanceStand()` → 3 |
| 14 | POSE | not reachable through the API | |
| 15 <span class="clip-open" data-robot="as2" data-clips="euler:Euler"></span> | EULER | `Euler(r, p, y)` | `BalanceStand()` → 3 |
| 16 <span class="clip-open" data-robot="as2" data-clips="greeting:Greeting"></span> | BAI_NIAN | `Greeting()` | 3 when done |
| 17 <span class="clip-open" data-robot="as2" data-clips="heart:Heart"></span> | BI_XIN | `Heart()` | 3 when done |
| 18 <span class="clip-open" data-robot="as2" data-clips="content:Content"></span> | CONTENT | `Content()` | 3 when done |
| 19 <span class="clip-open" data-robot="as2" data-clips="dance1:Dance1"></span> | DANCE1 | `Dance1()` | 3 when done |
| 20 <span class="clip-open" data-robot="as2" data-clips="dance2:Dance2"></span> | DANCE2 | `Dance2()` | 3 when done |
| 21 <span class="clip-open" data-robot="as2" data-clips="handshake:HandShake"></span> | HANDSHAKE | `HandShake()` | 3 when done |
| 22 <span class="clip-open" data-robot="as2" data-clips="stretch:Stretch"></span> | STRETCH | `Stretch()` | 3 when done |
| 23 <span class="clip-open" data-robot="as2" data-clips="sit:Sit"></span> | SIT | `Sit(True)` | `Sit(False)` → 3 |
| 24 <span class="clip-open" data-robot="as2" data-clips="front_jump:FrontJump"></span> | FRONT_JUMP | `FrontJump()` | 3 when done |
| 25 <span class="clip-open" data-robot="as2" data-clips="push_up:PushUp"></span> | PUSHUP | `PushUp()` | 3 when done |
| 26 <span class="clip-open" data-robot="as2" data-clips="up_jump:UpJump"></span> | UP_JUMP | `UpJump()` | 3 when done |

`progress` in `rt/sportmodestate` is `1` while a transition or gesture runs and `0` otherwise.

**Allowed states.** Walking, gaits, body height, Euler, the special gaits, sit and the gestures are accepted only while the robot stands in a walking state (3, 4 or 5). Elsewhere, for example lying in STAND_DOWN, they return **`-1`** and nothing moves; `Euler` in BASE_HEIGHT also returns `-1`, and `SwitchGait` there answers 0 without switching. `RecoveryStand()` is accepted only from PASSIVE or STAND_DOWN; while standing it returns `-1`.

## Reply timing

| Kind | APIs | Reply |
|---|---|---|
| Gestures | `Greeting`, `Heart`, `Content`, `Dance1`, `Dance2`, `HandShake`, `Stretch`, `FrontJump`, `PushUp`, `UpJump` | **When the motion has finished** and the robot is back in NORMAL_WALK. |
| Posture changes | `StandUp`, `StandDown`, `RecoveryStand` | When the posture is reached. |
| Everything else | | Immediately; the state changes within about 0.1 s. |
| `Move` | | Sent without waiting for the reply; the method returns 0 once the command is queued. |

Measured durations (the client raises its timeout for these api_ids to the duration + 3 s, see `SPORT_API_DURATION`):

| API | Seconds | API | Seconds |
|---|---|---|---|
| `StandUp` | 2.8 | `Dance1` | 19 |
| `StandDown` | 1.2 | `Dance2` | 38.6 |
| `RecoveryStand` | 3.1 | `HandShake` | 3.3 |
| `Greeting` | 7.3 | `Stretch` | 4.1 |
| `Heart` | 6.5 | `FrontJump` | 1.2 |
| `Content` | 5.5 | `PushUp` | 5.8 |
| | | `UpJump` | 1.4 |

A request sent while a gesture is running waits on the robot and runs after the gesture.

### Priority: Damp

`StopMove` and `Damp` are sent with `policy.priority = 1`. A running gesture cannot be stopped with `StopMove` (it returns `-1`), but **`Damp()` interrupts it**: the robot drops at once into PASSIVE. The interrupted gesture's call still returns when the gesture would have ended. Use `RecoveryStand()` to get up again.

```python
import threading, time
t = threading.Thread(target=sport.Dance1); t.start()
time.sleep(3)
sport.Damp()             # robot drops; Dance1() returns at the dance's normal end
t.join()
sport.RecoveryStand()
```

## API overview

All methods return the RPC code (`0` = accepted, `-1` = not allowed in the current state). A dash in *Parameter* means the client sends `{}`.

| Method | api_id | Parameter JSON | Returns | Notes |
|---|---|---|---|---|
| `Damp()` <span class="clip-open" data-robot="as2" data-clips="damp:Damp"></span> | 1001 | – | code | Motors passive, robot drops. Priority 1. |
| `BalanceStand()` <span class="clip-open" data-robot="as2" data-clips="balance_stand:BalanceStand"></span> | 1002 | – | code | Back to NORMAL_WALK from stand-up, run / climb gait, body height or Euler. |
| `StopMove()` <span class="clip-open" data-robot="as2" data-clips="stop_move:StopMove"></span> | 1003 | – | code | Stop walking. Priority 1. |
| `StandUp()` <span class="clip-open" data-robot="as2" data-clips="stand_down_up:StandDown → StandUp"></span> | 1004 | – | code | Stand with locked joints (STAND_UP). |
| `StandDown()` <span class="clip-open" data-robot="as2" data-clips="stand_down_up:StandDown → StandUp"></span> | 1005 | – | code | Lie down with locked joints. |
| `RecoveryStand()` <span class="clip-open" data-robot="as2" data-clips="recovery_stand:RecoveryStand from the back"></span> | 1006 | – | code | Get up from lying (also on the back) into NORMAL_WALK. |
| `Euler(roll, pitch, yaw)` <span class="clip-open" data-robot="as2" data-clips="euler:Euler roll + pitch"></span> | 1007 | `{"x": roll, "y": pitch, "z": yaw}` | code | Body attitude, rad, each within ±0.6. |
| `Move(vx, vy, vyaw)` <span class="clip-open" data-robot="as2" data-clips="walk_forward:Forward 0.5 m/s,walk_left:Sideways left,turn_right:Turn right (-vyaw)"></span> | 1008 | `{"x": vx, "y": vy, "z": vyaw}` | code | Each command lasts about 1 s; resend at 10 Hz or more. |
| `SwitchGait(gait)` <span class="clip-open" data-robot="as2" data-clips="run:Run 1.5 m/s,climb:Climb"></span> | 1011 | `{"data": 0 \| 1 \| 2}` | code | Walk, run, climb. |
| `BodyHeight(height)` <span class="clip-open" data-robot="as2" data-clips="body_height:BodyHeight 0.45 → 0.30"></span> | 1013 | `{"data": float}` | code | Standing height, m. |
| `SpeedLevel(level)` <span class="clip-open" data-robot="as2" data-clips="speed_level:SpeedLevel 0 then 1"></span> | 1015 | `{"data": 0 \| 1}` | code | Low / high speed range. |
| `LeftSideGait(enter=True)` <span class="clip-open" data-robot="as2" data-clips="left_side_gait:LeftSideGait"></span> | 1016 | `{"data": 1 \| 0}` | code | |
| `RightSideGait(enter=True)` <span class="clip-open" data-robot="as2" data-clips="right_side_gait:RightSideGait"></span> | 1017 | `{"data": 1 \| 0}` | code | |
| `HandStand(enter=True)` <span class="clip-open" data-robot="as2" data-clips="hand_stand:HandStand"></span> | 1018 | `{"data": 1 \| 0}` | code | On the front legs. |
| `BipedStand(enter=True)` <span class="clip-open" data-robot="as2" data-clips="biped_stand:BipedStand + Move"></span> | 1019 | `{"data": 1 \| 0}` | code | On the hind legs. |
| `Greeting()` <span class="clip-open" data-robot="as2" data-clips="greeting:Greeting"></span> | 1022 | – | code | About 7 s. |
| `Heart()` <span class="clip-open" data-robot="as2" data-clips="heart:Heart"></span> | 1023 | – | code | About 6.5 s. |
| `Content()` <span class="clip-open" data-robot="as2" data-clips="content:Content"></span> | 1024 | – | code | "Happy" gesture, about 5.5 s. |
| `Dance1()` <span class="clip-open" data-robot="as2" data-clips="dance1:Dance1"></span> | 1025 | – | code | About 19 s. |
| `Dance2()` <span class="clip-open" data-robot="as2" data-clips="dance2:Dance2"></span> | 1026 | – | code | About 39 s. |
| `HandShake()` <span class="clip-open" data-robot="as2" data-clips="handshake:HandShake"></span> | 1027 | – | code | About 3.3 s. |
| `Stretch()` <span class="clip-open" data-robot="as2" data-clips="stretch:Stretch"></span> | 1028 | – | code | About 4 s. |
| `Sit(enter=True)` <span class="clip-open" data-robot="as2" data-clips="sit:Sit → stand"></span> | 1029 | `{"data": 1 \| 0}` | code | Sit; `Sit(False)` stands up. |
| `FrontJump()` <span class="clip-open" data-robot="as2" data-clips="front_jump:FrontJump"></span> | 1030 | – | code | About 1.2 s. |
| `PushUp()` <span class="clip-open" data-robot="as2" data-clips="push_up:PushUp"></span> | 1031 | – | code | About 6 s. |
| `UpJump()` <span class="clip-open" data-robot="as2" data-clips="up_jump:UpJump"></span> | 1032 | – | code | Jump straight up, about 1.4 s. |
| `GetState()` | 1034 | – | `(code, dict)` | See [GetState](#getstate). |
| `SetAutoRecover(enabled)` | 1040 | `{"data": 1 \| 0}` | code | Alias `SetAutoRecovery`. |
| `SwitchJoystick(enabled)` | 1041 | `{"data": 1 \| 0}` | code | `False`: ignore the remote's sticks. |

The `enter` and `enabled` parameters must be integers on the wire (`1` / `0`); the client converts booleans. A missing or wrongly typed parameter returns **`3202`**. Other api_ids return `3203`.

## Details

### Damp

Motors go passive and the robot drops to the floor (PASSIVE). Accepted in every state, also during a gesture. Get up with `RecoveryStand()`.

### BalanceStand

Returns to NORMAL_WALK from STAND_UP, SPORT_MODE, CLIMB_MODE, BASE_HEIGHT or EULER (up to about 0.9 s). Body height and attitude return to their defaults.

### StopMove

Stops walking. The state stays as it is: the gait, a body height or an attitude are kept (use `BalanceStand()` to leave them). It does not stop a gesture (`-1`); use `Damp()` for that.

### StandUp / StandDown

`StandDown()` lowers the body to the floor with locked joints (STAND_DOWN, about 1.2 s). `StandUp()` raises it to standing height with locked joints (STAND_UP, about 2.8 s). STAND_UP does not balance or walk: call `BalanceStand()` next.

### RecoveryStand

From PASSIVE or STAND_DOWN: stands the robot up into NORMAL_WALK in about 3 s, also when it lies on its side or on its back (it rolls over first). While standing it returns `-1`.

### Move(vx, vy, vyaw)

Velocity in the body frame: `vx` forward (m/s), `vy` left (m/s), `vyaw` turn rate (rad/s, positive = left). Limits: `|vx| <= 3.5`, `|vy| <= 0.5`, `|vyaw| <= 2.5` (`AS2_MOVE_LIMITS`). The reachable speed depends on the gait and [speed level](#speedlevellevel).

**One command lasts about 1 s.** For steady walking, send `Move` continuously at 10 Hz or more; when the commands stop, the robot stops within a second.

```python
import time
t0 = time.time()
while time.time() - t0 < 3:          # walk forward 0.5 m/s for 3 s
    sport.Move(0.5, 0, 0)
    time.sleep(0.1)
sport.StopMove()
```

`Move` drives the robot in the walking gaits (3, 4, 5) and also in LEFT_SIDE_GAIT, RIGHT_SIDE_GAIT, HANDSTAND and BIPED_STAND (`AS2_MOVE_FSM_IDS`). It is ignored in BASE_HEIGHT, EULER, SIT and while lying.

### SwitchGait(gait)

| `gait` | Constant | State |
|---|---|---|
| 0 | `AS2_GAIT_WALK` | NORMAL_WALK (3) |
| 1 | `AS2_GAIT_RUN` | SPORT_MODE (4) |
| 2 | `AS2_GAIT_CLIMB` | CLIMB_MODE (5) |

Accepted from a walking state. Other values return `-1`. The run gait reaches the higher speeds: `Move(1.5, 0, 0)` for 2 s covers about 3.5 m.

### SpeedLevel(level)

`0` (`AS2_SPEED_LOW`) or `1` (`AS2_SPEED_HIGH`, the default). The current level is `speed_level` in [`GetState()`](#getstate).

### BodyHeight(height)

Sets the standing height of the body in metres and enters BASE_HEIGHT (13); the robot holds the height while standing still. The range is 0.3 to 0.5 m (`AS2_BODY_HEIGHT_RANGE`); the body stops at the legs' reach. `BalanceStand()` returns to NORMAL_WALK at the default height.

```python
sport.BodyHeight(0.45)       # raise
sport.BodyHeight(0.30)       # lower
sport.BalanceStand()         # default height, walking again
```

### Euler(roll, pitch, yaw)

Tilts the standing body (EULER, 15): roll and pitch in radians, each within ±0.6 (`AS2_EULER_LIMIT`); 0.3 rad gives about 17° of roll or pitch. Positive pitch lowers the nose. The robot holds the attitude until `BalanceStand()`.

### Special gaits: LeftSideGait, RightSideGait, HandStand, BipedStand

`enter=True` enters the gait from a walking state; `enter=False` returns to NORMAL_WALK (about 1 s). `Move` drives the robot in these gaits, for example walking on the hind legs in BIPED_STAND. The robot's documentation asks for more than one battery bar for them.

| Method | State | Body |
|---|---|---|
| `LeftSideGait` | 6 | Rolled about 20° to the left |
| `RightSideGait` | 7 | Rolled about 20° to the right |
| `HandStand` | 8 | On the front legs, pitched about 70° nose down |
| `BipedStand` | 9 | On the hind legs, pitched about 70° nose up |

### Sit(enter)

`Sit(True)` sits down on the hind legs (SIT, 23); `Sit(False)` stands up into NORMAL_WALK.

### Gestures

`Greeting`, `Heart`, `Content`, `Dance1`, `Dance2`, `HandShake`, `Stretch`, `FrontJump`, `PushUp` and `UpJump` run from a walking state, reply when finished and end in NORMAL_WALK. See [Reply timing](#reply-timing) for the durations.

### GetState

Returns the controller state as a dict of strings:

```python
code, st = sport.GetState()
# (0, {"auto_recovery_switch": "1", "fsm_id": "3", "fsm_name": "NORMAL_WALK",
#      "process_state": "0", "speed_level": "1"})
```

| Key | Content |
|---|---|
| `fsm_id`, `fsm_name` | Current FSM state ([table](#fsm-states)) |
| `speed_level` | `"0"` low, `"1"` high |
| `auto_recovery_switch` | `"1"` auto-recovery on |
| `process_state` | `"0"` when no action is running |

### SetAutoRecover(enabled)

With auto-recovery on (the default) the robot gets up by itself after a fall: it goes from the walking state through RECOVERY (12) back to NORMAL_WALK in about 3 s. With it off, a fall ends in PASSIVE (0) and the robot stays down until `RecoveryStand()`. Turn it off when a payload is mounted on the back or head: the recovery motion can roll the robot over it. The setting shows as `auto_recovery_switch` in `GetState()`. `Damp()` is not a fall: a damped robot stays down until `RecoveryStand()`.

### SwitchJoystick(enabled)

`False` makes the robot ignore the remote's sticks, the physical remote and the [virtual remote](wireless-controller.md) alike. `True` (the default) enables them again. API `Move` commands work in both cases.

## SportStateMonitor

Follows the FSM id from `rt/sportmodestate` (20 Hz):

```python
from unitree_webrtc_sdk.as2.sport.sport_api import AS2_FSM_HANDSTAND, AS2_FSM_NORMAL_WALK
from unitree_webrtc_sdk.as2.sport.sport_state import SportStateMonitor

mon = SportStateMonitor().Start(lambda fsm_id, name: print("fsm:", fsm_id, name))
sport.HandStand(True)
mon.WaitFor(AS2_FSM_HANDSTAND, timeout=3)
sport.HandStand(False)
mon.WaitFor(AS2_FSM_NORMAL_WALK, timeout=3)
print(mon.fsm_id, mon.name, mon.progress, mon.position)
mon.Stop()
```

| Member | Meaning |
|---|---|
| `Start(callback=None)` | Subscribe; `callback(fsm_id, name)` runs on every change |
| `Stop()` | Unsubscribe |
| `WaitFor(fsm_id, timeout=10)` | Block until the robot reports `fsm_id` (an id or a collection); returns `bool` |
| `WaitIdle(timeout=10)` | Block until `progress` is 0 |
| `fsm_id`, `name` | Current state |
| `progress` | `1` while a transition or gesture runs |
| `position` | Odometry `[x, y, z]` in m |
| `state` | Last full message ([fields](topics.md#rtsportmodestate)) |
| `age` | Seconds since the last frame |

The monitor is also a context manager (`with SportStateMonitor() as mon:`).

## Error codes

| Code | Constant | Meaning |
|---|---|---|
| -1 | `SPORT_ERR_REFUSED` | Not allowed in the current state, or a value out of range (for example `SwitchGait(5)`) |
| 3202 | | Missing or wrongly typed parameter |
| 3203 | | Unknown api_id |
| 4201 | `SPORT_ERR_SERVER_OVERTIME` | The action did not finish in time |
| 4205 | `SPORT_ERR_SERVER_NOT_INITIALIZED` | The controller has not finished starting |
| 3104 | | No reply in time (client timeout) |

The full list is on [Error Codes](error-codes.md).
