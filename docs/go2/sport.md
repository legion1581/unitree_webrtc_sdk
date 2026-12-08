# Sport · Go2

High-level locomotion: postures, walking, gaits, gestures, flips and AI modes.

| | |
|---|---|
| Service | `sport` (`rt/api/sport/request`) |
| Served by | `mcf`, the only motion mode (see [Motion Switcher](motion-switcher.md)) |
| Client | `unitree_webrtc_sdk.go2.sport.sport_client.SportClient` |
| Async twin | `AsyncSportClient` (same methods as coroutines; `Move` is a plain method in both) |
| Constants | `unitree_webrtc_sdk.go2.sport.sport_api` (`SPORT_API_ID_*`, `SPORT_ERR_*`, `SPORT_API_IDS_TRICK_GATED`, `SPORT_API_DURATION`) |
| Mode tracking | `unitree_webrtc_sdk.go2.sport.sport_state` (`SportModeMonitor`, `SportModeTracker`) |
| API version | `1.0.0.1` |

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.go2.sport.sport_client import SportClient

conn = RobotConnection.from_env().connect()
ChannelFactoryInitialize(conn)

sport = SportClient()          # or SportClient(conn)
sport.SetTimeout(10.0)
sport.Init()

sport.RecoveryStand()
sport.Hello()                  # returns when the wave is finished
sport.StopMove()
```

!!! warning "Safety"

    These calls move the robot. Keep clear space around it. `StopMove()` and `Damp()` are your stop buttons (see [Priority](#priority-stopmove-and-damp)).

## How mcf works

`mcf` hosts two motion modules behind one `sport` service:

| Module | Default | Provides |
|---|---|---|
| **AI** | yes; active after boot and after every `StopMove` | `FreeWalk` and the AI modes (`FreeBound`, `FreeJump`, `FreeAvoid`, `ClassicWalk`, `HandStand`, `WalkUpright`, `CrossStep`, `ForceFollow`, `RageMode`), flips, `RecoveryStand`, `SpeedLevel`, auto-recovery |
| **Classic** | no | `Pose`/`Euler`, `Sit`/`RiseSit`, gestures (`Hello`, `Stretch`, `Content`, `Scrape`, `Heart`, `Dance1`, `Dance2`, `FrontJump`, `FrontPounce`), `StaticWalk`, `TrotRun`, `EconomicGait`, `ContinuousGait` |

`Damp`, `BalanceStand`, `StopMove`, `StandUp`, `StandDown`, `Move`, `SwitchJoystick` and `GetState` exist in both modules and go to the module that is **active**. Calling an API of the inactive module switches modules first:

- Switching from AI to classic brings the robot to `FreeWalk` first (within 2 s). It fails with **`401001`** while the robot is in `HandStand` or `WalkUpright`, or when it moves too fast to settle within 2 s.
- `StopMove()` always returns to the AI module in `FreeWalk`.

"Standing" in the conditions below means: in BalanceStand, StandUp (joint lock) or FreeWalk, or walking slower than 0.7 m/s.

## Reply timing

| Kind | APIs | Reply |
|---|---|---|
| Gestures and posture changes | `Hello`, `Stretch`, `Content`, `Scrape`, `Heart`, `Sit`, `RiseSit`, `FrontJump`, `FrontPounce`, `Dance1`, `Dance2`, `StandUp`, `StandDown`, `Damp` | **When the motion has finished.** Hello returns after about 5 s, Dance1 after about 18 s. The client raises its timeout for these api_ids to the motion length + 2 s (see `SPORT_API_DURATION`). |
| `Dance1`, `Dance2` | | The robot stops waiting after about 18 s (`Dance1`) or 40 s (`Dance2`) and can answer **`4201`** while the dance is still finishing. The motion is not cancelled. |
| Flips | `FrontFlip`, `BackFlip`, `LeftFlip` | **Immediately.** The flip runs afterwards and takes about 3 s. |
| Mode switches and settings | everything else | Immediately |
| `Move` | | No reply; the method returns 0 once the command is queued |

### Priority: StopMove and Damp

`StopMove` and `Damp` are sent with `policy.priority = 1`. `mcf` handles priority requests on a separate queue, so they **interrupt a gesture that is still running** (for example a `Dance1` that is blocking another thread). The interrupted call then returns early.

```python
import threading, time
t = threading.Thread(target=sport.Dance1); t.start()
time.sleep(3)
sport.StopMove()        # dance stops; Dance1() returns early
t.join()
```

## API overview

All methods return the RPC code (`0` = accepted). Getters return `(code, value)`. A dash in *Parameter* means the robot ignores the parameter, and the client sends `{}`.

| Method | api_id | Parameter JSON | Returns | Module | Notes |
|---|---|---|---|---|---|
| `Damp()` <span class="clip-open" data-robot="go2" data-clips="damp:Damp"></span> | 1001 | – | code | both | Motors passive. Priority 1. |
| `BalanceStand()` <span class="clip-open" data-robot="go2" data-clips="balance_stand:BalanceStand"></span> | 1002 | – | code | both | See [details](#balancestand). |
| `StopMove()` <span class="clip-open" data-robot="go2" data-clips="stop_move:StopMove"></span> | 1003 | – | code | both | Back to `FreeWalk`. Priority 1. |
| `StandUp()` <span class="clip-open" data-robot="go2" data-clips="stand_down_up:StandDown → StandUp"></span> | 1004 | – | code | both | Stand with locked joints. |
| `StandDown()` <span class="clip-open" data-robot="go2" data-clips="stand_down_up:StandDown → StandUp"></span> | 1005 | – | code | both | Lie down. |
| `RecoveryStand()` <span class="clip-open" data-robot="go2" data-clips="recovery_stand:RecoveryStand from the back"></span> | 1006 | – | code | AI | Get up into `FreeWalk`, also from lying on the back. |
| `Euler(roll, pitch, yaw)` <span class="clip-open" data-robot="go2" data-clips="pose:Pose + Euler"></span> | 1007 | `{"x": roll, "y": pitch, "z": yaw}` | code | classic | Body attitude in pose, rad. |
| `Move(vx, vy, vyaw)` <span class="clip-open" data-robot="go2" data-clips="walk_forward:Forward 0.6 m/s,walk_back:Backward,walk_left:Sideways left,turn_left:Turn left (+vyaw)"></span> | 1008 | `{"x": vx, "y": vy, "z": vyaw}` | code | both | No reply. Resend at >= 20 Hz. |
| `Sit()` <span class="clip-open" data-robot="go2" data-clips="sit:Sit → RiseSit"></span> | 1009 | – | code | classic | Replies when seated (<= 5 s). |
| `RiseSit()` <span class="clip-open" data-robot="go2" data-clips="sit:Sit → RiseSit"></span> | 1010 | – | code | classic | Replies when up (<= 5 s). |
| `SpeedLevel(level)` <span class="clip-open" data-robot="go2" data-clips="speed_level:SpeedLevel -1 then 1"></span> | 1015 | `{"data": int}` | code | AI | Only `1` (fast) or `-1` (slow). |
| `Hello()` <span class="clip-open" data-robot="go2" data-clips="hello:Hello"></span> | 1016 | – | code | classic | Wave; about 5 s. |
| `Stretch()` <span class="clip-open" data-robot="go2" data-clips="stretch:Stretch"></span> | 1017 | – | code | classic | <= 7 s. |
| `ContinuousGait(flag)` *(extension)* <span class="clip-open" data-robot="go2" data-clips="continuous_gait:ContinuousGait"></span> | 1019 | `{"data": bool}` | code | classic | Sets the continuous-gait flag. |
| `Content()` <span class="clip-open" data-robot="go2" data-clips="content:Content"></span> | 1020 | – | code | classic | "Happy" gesture, <= 6 s. |
| `Dance1()` <span class="clip-open" data-robot="go2" data-clips="dance1:Dance1"></span> | 1022 | – | code | classic | About 18 s; can answer `4201`, see above. |
| `Dance2()` <span class="clip-open" data-robot="go2" data-clips="dance2:Dance2"></span> | 1023 | – | code | classic | Answers `4201` after 40 s, see above. |
| `GetSpeedLevel()` *(extension)* | 1026 | – | `(code, 1 \| -1)` | AI | |
| `SwitchJoystick(on)` | 1027 | `{"data": bool}` | code | both | `False`: ignore the physical remote's sticks. |
| `Pose(flag)` <span class="clip-open" data-robot="go2" data-clips="pose:Pose + Euler"></span> | 1028 | `{"data": bool}` (flag ignored) | code | classic | Always enters pose. Leave with `StopMove`. |
| `Scrape()` <span class="clip-open" data-robot="go2" data-clips="scrape:Scrape"></span> | 1029 | – | code | classic | Bow; <= 8 s. |
| `FrontFlip()` <span class="clip-open" data-robot="go2" data-clips="front_flip:FrontFlip"></span> | 1030 | – | code | AI | Gated. Replies at once; flip about 3 s. |
| `FrontJump()` <span class="clip-open" data-robot="go2" data-clips="front_jump:FrontJump"></span> | 1031 | – | code | classic | <= 4 s. |
| `FrontPounce()` <span class="clip-open" data-robot="go2" data-clips="front_pounce:FrontPounce"></span> | 1032 | – | code | classic | "Lean on wall" motion on mcf, <= 4 s. |
| `GetState(keys=None)` *(extension)* | 1034 | `[keys...]` | `(0, None)` | both | Returns no data on mcf. |
| `Heart()` | 1036 | – | code | classic | Paw heart; <= 9 s. |
| `StaticWalk()` <span class="clip-open" data-robot="go2" data-clips="static_walk:StaticWalk"></span> | 1061 | – | code | classic | Regular walking gait. |
| `TrotRun()` <span class="clip-open" data-robot="go2" data-clips="trot_run:TrotRun"></span> | 1062 | – | code | classic | Regular running gait. |
| `EconomicGait()` <span class="clip-open" data-robot="go2" data-clips="economic_gait:EconomicGait"></span> | 1063 | – | code | classic | Endurance gait. |
| `LeftFlip()` <span class="clip-open" data-robot="go2" data-clips="left_flip:LeftFlip"></span> | 2041 | – | code | AI | Gated. Replies at once; flip about 3 s. |
| `BackFlip()` <span class="clip-open" data-robot="go2" data-clips="back_flip:BackFlip"></span> | 2043 | – | code | AI | Gated. Replies at once; flip about 3 s. |
| `HandStand(flag)` <span class="clip-open" data-robot="go2" data-clips="hand_stand:HandStand"></span> | 2044 | `{"data": bool}` | code | AI | Gated. |
| `FreeWalk()` <span class="clip-open" data-robot="go2" data-clips="free_walk:FreeWalk"></span> | 2045 | – | code | AI | Default AI walking ("agile" mode). |
| `FreeBound(flag)` <span class="clip-open" data-robot="go2" data-clips="free_bound:FreeBound"></span> | 2046 | `{"data": bool}` | code | AI | Gated. Bounding gait. |
| `FreeJump(flag)` <span class="clip-open" data-robot="go2" data-clips="free_jump:FreeJump"></span> | 2047 | `{"data": bool}` | code | AI | Gated. Jumping gait. |
| `FreeAvoid(flag)` <span class="clip-open" data-robot="go2" data-clips="free_avoid:FreeAvoid"></span> | 2048 | `{"data": bool}` | code | AI | Gated. Avoidance mode. |
| `ClassicWalk(flag)` <span class="clip-open" data-robot="go2" data-clips="classic_walk:ClassicWalk"></span> | 2049 | `{"data": bool}` | code | AI | "Walk Stair" in the app. |
| `WalkUpright(flag)` <span class="clip-open" data-robot="go2" data-clips="walk_upright:WalkUpright"></span> | 2050 | `{"data": bool}` | code | AI | Gated. Walk on the hind legs. |
| `CrossStep(flag)` <span class="clip-open" data-robot="go2" data-clips="cross_step:CrossStep"></span> | 2051 | `{"data": bool}` | code | AI | Gated. |
| `AutoRecoverySet(enabled)` | 2054 | `{"data": bool}` | code | AI | Also `AutoRecoverSet(flag)` (C++ spelling). |
| `AutoRecoveryGet()` | 2055 | – | `(code, bool)` | AI | Also `AutoRecoverGet()`. |
| `ForceFollow(flag)` *(extension)* | 2056 | `{"data": bool}` | code | AI | Leash mode. Alias `LeadFollow(flag)`. |
| `SwitchAvoidMode()` | 2058 | – | code | AI | Gated. Enables avoidance in AI modes; not a toggle. |
| `RageMode(flag)` *(extension)* <span class="clip-open" data-robot="go2" data-clips="rage_mode:RageMode (sticks)"></span> | 2059 | `{"data": bool}` | code | AI | Gated. |

**Gated** = listed in `SPORT_API_IDS_TRICK_GATED`; see [Trick gating](#trick-gating).

*Extension* = extra robot function.

### Other api_ids on mcf

Reachable with `sport.CallApi(api_id, parameter)`:

| api_id | Name | Behaviour |
|---|---|---|
| 1018 | TrajectoryFollow | Accepted (code 0), does nothing. |
| 2042 | RightFlip | Gated. Accepted (code 0), does nothing. |
| 1011, 1012, 1013, 1014, 1021, 1024, 1025, 1033, 1035 | SwitchGait, Trigger, BodyHeight, FootRaiseHeight, Wallow, GetBodyHeight, GetFootRaiseHeight, WiggleHips, EconomicGait (old id) | `3203`. These do not exist on mcf. |
| any other | | `3203` |

## Details

### Damp

Puts all joint motors in a passive (damping) state: the robot sinks to the ground. Use it as an emergency stop. It is accepted in every state and sent with priority 1.

### BalanceStand

The result depends on the active module:

- **AI module** (default, and after `StopMove`): returns to `FreeWalk`.
- **Classic module** (after `StaticWalk`, `TrotRun`, `EconomicGait`, `Pose` or a gesture): balance stand, the same as `Pose()`. Accepted from StandUp, FreeWalk and slow walking. Already in balance stand: returns 0 and does nothing. Other states: `-1`.

### StopMove

Cancels a gesture that is waiting to finish, resets the move/Euler/pose set-points, and returns the robot to the AI module in `FreeWalk`. It returns 0 in every state. Sent with priority 1.

### StandUp / StandDown

- `StandUp()`: stand with joints locked (from lying, damping or standing). Already in StandUp: returns 0. Replies when done (<= 3 s).
- `StandDown()`: lie down. In the AI module, from walking the robot first returns to FreeWalk (<= 2 s) and lies down only if the remote's sticks are released (< 0.5). Otherwise it returns `-1`. Already lying or damping: does nothing. Replies when done (<= 3 s).

### RecoveryStand

Gets the robot up from lying or fallen into `FreeWalk`. Flipped onto its back, the robot first rolls over onto its feet, then stands. Already in FreeWalk: returns 0. It belongs to the AI module, so calling it in the classic module switches modules.

### Euler(roll, pitch, yaw)

Sets the body attitude set-point (radians) used in pose / balance stand. Official ranges: roll and pitch ±0.75 rad, yaw ±0.6 rad. Accepted in any state. It has a visible effect only in pose (`Pose()` or classic-module `BalanceStand()`).

Gestures check the posture: while an Euler set-point is larger than 0.05 rad, `Sit`, `RiseSit`, `Hello`, `FrontJump` and `FrontPounce` return **`4206`**. Reset with `Euler(0, 0, 0)` or `StopMove()` first.

### Move(vx, vy, vyaw)

Velocity command in the body frame: m/s, m/s, rad/s. Official ranges: vx -2.5 to 3.8 m/s, vy ±1.0 m/s, vyaw ±4 rad/s.

- **No reply.** `Move` returns 0 as soon as the command is queued, or `3102` if it could not be sent. A refusal is never reported.
- **Send it continuously at 20 Hz or faster**, like a joystick. Each command is a short-lived set-point. When the commands stop, the robot stops.
- In the AI module, `Move` acts only in FreeWalk, FreeAvoid, FreeBound, FreeJump, ClassicWalk, HandStand, CrossStep and WalkUpright. In other states it is silently refused. **RageMode ignores `Move`**: it is driven by the remote's sticks only.
- In the classic module (after `StaticWalk` / `TrotRun` / `EconomicGait`) it drives that gait.

```python
import time

def walk(sport, vx, vy, vyaw, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        sport.Move(vx, vy, vyaw)
        time.sleep(0.05)              # 20 Hz
    sport.StopMove()

walk(sport, 0.4, 0.0, 0.0, 2.0)       # 0.4 m/s forward for 2 s
```

### Sit / RiseSit

`Sit()` sits down from standing. `RiseSit()` stands up from sitting. Both need a level body (Euler set-points within 0.05 rad, else `4206`) and reply when finished (<= 5 s). `RiseSit` outside the sitting state returns `-1`.

### SpeedLevel(level) / GetSpeedLevel()

Speed range of the AI walking modes: **`1` = fast, `-1` = slow.** Any other value, including `0`, returns `-1`. The official docs list `0` as "normal", but mcf refuses it. `GetSpeedLevel()` returns `(0, 1)` for fast and `(0, -1)` for slow or when the robot is not walking.

### Gestures

`Hello`, `Stretch`, `Content`, `Scrape`, `Heart`, `Dance1`, `Dance2`, `FrontJump`, `FrontPounce` run a scripted motion in the classic module and reply when it is finished.

| Gesture | Extra condition | Reply after (max) |
|---|---|---|
| `Hello` | level body and nominal height | about 5 s (6 s) |
| `Stretch` | | 7 s |
| `Content` | nominal height | 6 s |
| `Scrape` | nominal height | 8 s |
| `Heart` | nominal height | 9 s |
| `FrontJump` | level body and nominal height | 4 s |
| `FrontPounce` | level body | 4 s |
| `Dance1` | | about 18 s (can be `4201`) |
| `Dance2` | | `4201` after 40 s |

All of them need the robot standing (else `-1`). "Level body" means Euler set-points within 0.05 rad. "Nominal height" means the body-height offset is within 0.08 m. A failed posture check returns `4206`.

On mcf, `FrontPounce` (1032) performs the "lean on wall" motion.

### Pose(flag)

Enters pose mode (balance stand with attitude control through `Euler`). **On mcf the flag is ignored: `Pose(False)` also enters pose.** Leave pose with `StopMove()` (or a gait or AI-mode call). Accepted from StandUp, FreeWalk and slow walking. In pose already: returns 0. Other states: `-1`.

```python
sport.Pose(True)
sport.Euler(0.0, 0.2, 0.3)      # look down and to the side
time.sleep(2)
sport.Euler(0.0, 0.0, 0.0)
sport.StopMove()                # leave pose
```

### StaticWalk / TrotRun / EconomicGait

Switch to the classic walking gaits: regular walk, regular run and endurance gait. They need the robot standing. Drive them with `Move`. On `rt/sportmodestate` all three report BalanceStand (1013). See [Current motion mode](#current-motion-mode).

### ContinuousGait(flag)

Sets the classic module's continuous-gait flag (keep stepping while standing still). It changes no state by itself.

### SwitchJoystick(on)

`SwitchJoystick(False)` makes the robot ignore the physical remote's sticks. `True` restores them. Applies to both modules.

### Flips: FrontFlip, BackFlip, LeftFlip

Gated. Accepted directly from StandUp, FreeWalk, ClassicWalk and RageMode. From another AI mode, the robot first returns to FreeWalk (<= 2 s, then 0.5 s settle). The call **replies immediately** and the flip takes about 3 s. Wait at least that long before the next command. `RightFlip` (2042) is accepted but does nothing on mcf.

### AI modes

`HandStand`, `FreeBound`, `FreeJump`, `FreeAvoid`, `ClassicWalk`, `WalkUpright`, `CrossStep`, `ForceFollow`, `RageMode` take a flag:

- `True`: enter the mode.
- `False`: return to `FreeWalk`.

All except `ClassicWalk` and `ForceFollow` are gated. Most AI modes (all except RageMode and ForceFollow) are driven with `Move`.

| Method | Mode |
|---|---|
| `FreeWalk()` <span class="clip-open" data-robot="go2" data-clips="free_walk:FreeWalk"></span> | Default AI walking (no flag) |
| `FreeBound(flag)` <span class="clip-open" data-robot="go2" data-clips="free_bound:FreeBound"></span> | Bounding gait |
| `FreeJump(flag)` <span class="clip-open" data-robot="go2" data-clips="free_jump:FreeJump"></span> | Jumping gait |
| `FreeAvoid(flag)` <span class="clip-open" data-robot="go2" data-clips="free_avoid:FreeAvoid"></span> | Walking with obstacle avoidance |
| `ClassicWalk(flag)` <span class="clip-open" data-robot="go2" data-clips="classic_walk:ClassicWalk"></span> | Stair-capable gait ("Walk Stair" in the app) |
| `HandStand(flag)` <span class="clip-open" data-robot="go2" data-clips="hand_stand:HandStand"></span> | Hand stand (front legs). Entered from StandUp, FreeWalk, ClassicWalk or RageMode with the sticks idle. |
| `WalkUpright(flag)` <span class="clip-open" data-robot="go2" data-clips="walk_upright:WalkUpright"></span> | Stand and walk on the hind legs ("BackStand") |
| `CrossStep(flag)` <span class="clip-open" data-robot="go2" data-clips="cross_step:CrossStep"></span> | Cross-step gait |
| `ForceFollow(flag)` / `LeadFollow(flag)` | Leash mode: the robot follows when pulled ("Leash" in the app) |
| `RageMode(flag)` <span class="clip-open" data-robot="go2" data-clips="rage_mode:RageMode (sticks)"></span> | Aggressive fast walking, driven only by the remote's sticks |

While in `HandStand` or `WalkUpright`, classic-module APIs return `401001`. Call the mode with `False` or `StopMove()` first.

### SwitchAvoidMode()

Gated. Enables obstacle avoidance inside the AI walking modes. It takes no parameter and is not a toggle: every call enables it, and mcf has no call that turns it off again.

### AutoRecoverySet(enabled) / AutoRecoveryGet()

Enable or disable automatic getting-up after a fall in the AI walking modes. `AutoRecoveryGet()` returns `(0, True|False)`. The C++ spellings `AutoRecoverSet` / `AutoRecoverGet` are aliases.

### GetState(keys)

Kept so existing code keeps running. On mcf it returns `(0, None)`. Read `rt/sportmodestate` instead.

## Trick gating

The api_ids in `SPORT_API_IDS_TRICK_GATED` are:

FrontFlip 1030, LeftFlip 2041, RightFlip 2042, BackFlip 2043, HandStand 2044, FreeBound 2046, FreeJump 2047, FreeAvoid 2048, WalkUpright 2050, CrossStep 2051, SwitchAvoidMode 2058, RageMode 2059.

The robot registers them only when both conditions hold:

- the robot is **not a Go2 Air**, and
- the configured payload mass is within (-1, 1] kg, which means no payload is configured. The value is the `mass` field of the config entry `sport_payload_json` (see [Config](config.md)). It is read once when `mcf` starts.

Otherwise each of them answers **`3203`** (API not implemented).

```python
from unitree_webrtc_sdk.go2.sport.sport_api import SPORT_API_IDS_TRICK_GATED, SPORT_API_ID_BACKFLIP

code = sport.BackFlip()
if code == 3203 and SPORT_API_ID_BACKFLIP in SPORT_API_IDS_TRICK_GATED:
    print("tricks are disabled on this robot (Air, or payload configured)")
```

## Current motion mode

The robot publishes its state on `rt/sportmodestate` (forwarded as `rt/lf/sportmodestate`). Under mcf:

- **`mode` stays 0.** It does not carry the motion mode.
- **`error_code` carries the mode code** listed below.

`unitree_webrtc_sdk.go2.sport.sport_state` decodes it. The names are the `SportClient` methods that enter each mode.

### mcf mode codes (`MCF_MODE_CODES`)

| `error_code` | Mode | `error_code` | Mode |
|---|---|---|---|
| 0 | Idle | 1091 | Pose |
| 100 | FreeWalk | 2006 | StandDown (lowering, before the motors go passive) |
| 1001 | Damp | 2007 | FreeAvoid |
| 1002 | StandUp (joint lock) | 2008 | FreeBound |
| 1004 | StandDown | 2009 | FreeJump |
| 1005 | Move | 2010 | ClassicWalk |
| 1006 | Hello | 2011 | HandStand |
| 1007 | Sit | 2016 | CrossStep |
| 1013 | BalanceStand | 2017 | WalkUpright |
| 1015 | StaticWalk | 2019 | ForceFollow |
| 1016 | TrotRun | 2021 | RageMode |
| 1017 | EconomicGait | | |

### Sticky BalanceStand

Under mcf, `StaticWalk`, `TrotRun` and `EconomicGait` frames are reported as **BalanceStand (1013)**, and BalanceStand or idle frames do not end the mode that was selected before. The tracker handles this:

| Frame | Tracker result |
|---|---|
| `error_code` 0, or Hello (1006) | `FreeWalk` |
| 1013 (BalanceStand), or an unknown code | Keeps the last real mode |
| any other known code | That mode, which also becomes the new "last real mode" |

The tracker starts with `FreeWalk` as its last real mode.

### Seeding

Because `StaticWalk`, `TrotRun` and `EconomicGait` all report 1013, the tracker cannot tell them apart. After a **successful** call to one of them (or to `StandUp`, as the Unitree app does), call `seed(name)` so the tracker knows which one was selected:

```python
if sport.TrotRun() == 0:
    monitor.seed("TrotRun")
```

### SportModeMonitor

Live current mode of one robot. It subscribes to `rt/sportmodestate` and calls back on every change.

```python
from unitree_webrtc_sdk.go2.sport.sport_state import SportModeMonitor

monitor = SportModeMonitor()                       # default connection
monitor.Start(lambda mode: print("now", mode))     # callback runs on the connection's loop thread

sport.FreeBound(True)                              # -> "now FreeBound"
print(monitor.mode)                                # "FreeBound"
print(monitor.state.body_height)                   # last raw rt/sportmodestate message

if sport.StaticWalk() == 0:
    monitor.seed("StaticWalk")                     # -> "now StaticWalk"
monitor.Stop()
```

| Member | Description |
|---|---|
| `SportModeMonitor(connection=None)` | Monitor for one robot (default: the `ChannelFactoryInitialize` connection). |
| `Start(callback=None)` | Subscribe. `callback(mode_name)` is called when the mode changes. Returns the monitor. |
| `Stop()` | Unsubscribe. |
| `mode` | Current mode name, or `None` before the first message. |
| `state` | Last raw `rt/sportmodestate` message (`Msg`). |
| `seed(mode)` | Record a mode entered by a successful command. Fires the callback if the mode changes. |
| `with SportModeMonitor() as m:` | `Start()` on enter, `Stop()` on exit. |

For offline decoding there is `SportModeTracker()`, with `update(state) -> mode`, `seed(mode)` and `current`. `decode_mcf_code(error_code)` decodes one frame without any memory.

## Error codes

| Code | Constant | Meaning |
|---|---|---|
| -1 | `SPORT_ERR_REFUSED` | Refused in the current state, or bad value (for example `SpeedLevel(0)`) |
| 3203 | | api_id not available: gated trick on Air or with a payload, or not an mcf api_id |
| 4101 | `SPORT_ERR_CLIENT_POINT_PATH` | Invalid path point |
| 4201 | `SPORT_ERR_SERVER_OVERTIME` | Motion did not finish in time (`Dance1` at about 18 s, `Dance2` after 40 s) |
| 4202 | `SPORT_ERR_SERVER_NOT_INIT` | Sport server not initialised |
| 4205 | `SPORT_ERR_SERVER_NOT_INITIALIZED` | Controller not initialised |
| 4206 | `SPORT_ERR_SERVER_POSTURE` | Posture check failed: level the body (`Euler(0,0,0)`) or reset the height first |
| 401001 | `SPORT_ERR_MODULE_SWITCH` | Cannot switch between the AI and classic modules now (HandStand, WalkUpright, or moving fast) |
| 401003 | `SPORT_ERR_PRECONDITION` | Precondition failed |

All codes: [Error Codes](error-codes.md).

## Notes

- `SportClient(connection=None, enableLease=False)`: `enableLease` is accepted and ignored.
- `PathPoint` and `SPORT_PATH_POINT_SIZE` exist so existing imports keep working. There is no `TrajectoryFollow` method, because api_id 1018 does nothing on mcf.
- The sport service answers only while motion mode `mcf` is active. After `MotionSwitcherClient.ReleaseMode()`, every sport call times out (`3104`) until `SelectMode("mcf")`.
