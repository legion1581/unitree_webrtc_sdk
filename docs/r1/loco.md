# Loco · R1

Motion control: FSM states (damp, stand, walk), walking velocity, dances, sitting, lying down and getting up.

| | |
|---|---|
| Service | `sport` (`rt/api/sport/request`) |
| Served by | the `ai` motion mode (see [Motion Switcher](motion-switcher.md)) |
| Client | `unitree_webrtc_sdk.r1.loco.r1_loco_client.LocoClient` |
| Async twin | `AsyncLocoClient` |
| Constants | `unitree_webrtc_sdk.r1.loco.r1_loco_api` (`ROBOT_API_ID_LOCO_*`, `R1_FSM_*`, `R1_FSM_NAMES`, `R1_DANCES`, `R1_LOCOMOTION_FSM_IDS`, `LOCO_ERR_*`) |
| State tracking | `unitree_webrtc_sdk.r1.loco.r1_loco_state.LocoStateMonitor` |
| API version | `1.0.0.0` (answers `GetServerApiVersion`) |

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.r1.loco.r1_loco_client import LocoClient
from unitree_webrtc_sdk.r1.loco.r1_loco_state import LocoStateMonitor

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="R1").connect()
ChannelFactoryInitialize(conn)

loco = LocoClient()
loco.SetTimeout(5.0)
loco.Init()
mon = LocoStateMonitor().Start(lambda fsm_id, name: print("fsm:", fsm_id, name))

loco.Damp()                       # 1
loco.Stance()                     # 4, locked stand (robot still supported)
mon.WaitFor(4)
loco.Start()                      # 811 (Air: 830), balancing and walking
mon.WaitFor((811, 830))
loco.Move(0.4, 0.0, 0.0)          # forward for 1 s
loco.StopMove()
```

!!! warning "Safety"

    These calls move the robot. ZeroTorque, Damp and Stance have **no balance control**: keep the robot on a hoist or stand until it is walking (`Start()`), and keep clear space around it. `Damp()` works from every state.

## How it works

Every mode change is one request: `SetFsmId(id)` (api_id 7101). The helpers (`Damp`, `Stance`, `Start`, ...) are shortcuts for the common ids. The robot accepts a change only if the target can be reached from the current state; otherwise it answers `1001` and nothing happens.

### FSM states

| id | Constant | Name (`R1_FSM_NAMES`) | Helper | Description |
|---|---|---|---|---|
| 0 <span class="clip-open" data-robot="r1" data-clips="zero_torque:ZeroTorque"></span> | `R1_FSM_ZERO_TORQUE` | ZeroTorque | `ZeroTorque()` | All joints passive. State at power-on. |
| 1 <span class="clip-open" data-robot="r1" data-clips="damp:Damp"></span> | `R1_FSM_DAMP` | Damp | `Damp()` | Joints damped; the robot sinks if standing. Reachable from every state. |
| 4 <span class="clip-open" data-robot="r1" data-clips="stance:Stance → Start"></span> | `R1_FSM_STANCE` | Stance | `Stance()`, `StandUp()` | Locked stand, no balance control. Start point for `Start()`, the dances and `SitDown()`. |
| 5 | `R1_FSM_KEEP` | Keep | | Transitional |
| 6 | `R1_FSM_MOVE_TO` | MoveTo | | Transition into Stance (reported while `Stance()` runs) |
| 7 <span class="clip-open" data-robot="r1" data-clips="sit_chair:SitDown"></span> | `R1_FSM_SIT_DOWN` | SitDown | `SitDown()` | Sit down on a chair |
| 811 <span class="clip-open" data-robot="r1" data-clips="walk_forward:Forward,walk_left:Side step left,turn_left:Turn left"></span> | `R1_FSM_LOCOMOTION` | Locomotion | `Start()` | Balance controller: standing, walking and running. Air uses 830 automatically. |
| 816 <span class="clip-open" data-robot="r1" data-clips="arm_sdk_locomotion:gesture while walking"></span> | `R1_FSM_ARM_SDK_LOCOMOTION` | ArmSdkLocomotion | | Walking with the arms under gesture control. Entered automatically during a gesture, back to 811 afterwards (Air: 831 / 830). |
| 812, 813, 814, 815, 830, 831, 832, 833 | `R1_FSM_*` | see `R1_FSM_NAMES` | | Other locomotion variants |
| 701 <span class="clip-open" data-robot="r1" data-clips="get_up:Lie2StandUp"></span> | `R1_FSM_LIE_TO_STAND` | Lie2StandUp | `Lie2StandUp()` | Get up from lying, face up or face down |
| 702 <span class="clip-open" data-robot="r1" data-clips="stand_up_to_lie:StandUp2Lie"></span> | `R1_FSM_STAND_TO_LIE` | StandUp2Lie | `StandUp2Lie()` | Lie down on the back; ends in Damp |
| 602 <span class="clip-open" data-robot="r1" data-clips="dance1:Dance1"></span> | `R1_FSM_DANCE_1` | Dance1 | `Dance(602)` | |
| 603 <span class="clip-open" data-robot="r1" data-clips="dance2:Dance2"></span> | `R1_FSM_DANCE_2` | Dance2 | `Dance(603)` | Pro / EDU |
| 604 <span class="clip-open" data-robot="r1" data-clips="dance3:Dance3"></span> | `R1_FSM_DANCE_3` | Dance3 | `Dance(604)` | |
| 607 <span class="clip-open" data-robot="r1" data-clips="kungfu:KungFu"></span> | `R1_FSM_KUNG_FU` | KungFu | `Dance(607)` | |
| 608 <span class="clip-open" data-robot="r1" data-clips="dance5:Dance5"></span> | `R1_FSM_DANCE_5` | Dance5 | `Dance(608)` | Pro / EDU |

`R1_LOCOMOTION_FSM_IDS` = {811, 812, 813, 814, 815, 816, 830, 831, 832, 833}, the walking states. `R1_DANCES` = (602, 603, 604, 607, 608).

### Transitions

| To | From | Notes |
|---|---|---|
| Damp (1) | any state | |
| ZeroTorque (0) | Damp | From walking: `1001` |
| Stance (4) | Damp, walking, lying (after StandUp2Lie) | |
| Start (811) | Stance, SitDown | From Damp: `1001`. From SitDown the robot stands up off the chair and keeps balancing. |
| Dance (602 ... 608) | Stance | Call `Dance` right after `Stance`. From walking: `1001`. All five end with the robot standing. |
| SitDown (7) | Stance | From walking: `1001` |
| StandUp2Lie (702) | walking | Lays the robot on its back, then switches to Damp by itself |
| Lie2StandUp (701) | Stance, with the robot lying face up or face down | Get up: `Stance()`, then `Lie2StandUp()`. Ends in walking (811) by itself. From Damp: `1001`. |

Typical sequences:

```python
# power-on to walking (robot supported until Start)
loco.Damp(); loco.Stance(); loco.Start()

# dance
loco.Stance(); loco.Dance(R1_FSM_KUNG_FU)

# sit on a chair behind the robot and stand up again
loco.Stance(); loco.SitDown()
loco.Start()                       # stands up and walks

# lie down and get up again
loco.StandUp2Lie()                 # ends in Damp
loco.Stance(); loco.Lie2StandUp()  # ends in walking (811)
```

## API overview

| Method | api_id | Parameter JSON | Returns | Notes |
|---|---|---|---|---|
| `GetFsmId()` | 7001 | – | `(code, int)` (reply `{"data": id}`) | `7304` in states that do not report their id |
| `SetFsmId(fsm_id)` | 7101 | `{"data": int}` | code | `1001` / `1002` / `1003`, see below |
| `SetVelocity(vx, vy, omega, duration=1.0)` <span class="clip-open" data-robot="r1" data-clips="walk_forward:Forward,walk_back:Backward,walk_left:Side step left,turn_left:Turn left (+omega)"></span> | 7105 | `{"velocity": [vx, vy, omega], "duration": s}` | code | Robot answers `127` when it accepts; the client returns 0 |
| `Move(vx, vy, vyaw, continous_move=False)` <span class="clip-open" data-robot="r1" data-clips="walk_forward:Forward,walk_back:Backward,walk_left:Side step left,turn_left:Turn left (+omega)"></span> | 7105 | as above, `duration` 1 s or 864000 s | code | |
| `StopMove()` <span class="clip-open" data-robot="r1" data-clips="stop_move:StopMove"></span> | 7105 | `{"velocity": [0, 0, 0], "duration": 1.0}` | code | |
| `ZeroTorque()` <span class="clip-open" data-robot="r1" data-clips="zero_torque:ZeroTorque"></span> | 7101 | `{"data": 0}` | code | |
| `Damp()` <span class="clip-open" data-robot="r1" data-clips="damp:Damp"></span> | 7101 | `{"data": 1}` | code | |
| `Stance()` / `StandUp()` <span class="clip-open" data-robot="r1" data-clips="stance:Stance → Start"></span> | 7101 | `{"data": 4}` | code | |
| `Start()` <span class="clip-open" data-robot="r1" data-clips="stance:Stance → Start"></span> | 7101 | `{"data": 811}` | code | Air switches to 830 by itself |
| `SitDown()` <span class="clip-open" data-robot="r1" data-clips="sit_chair:SitDown → Start"></span> | 7101 | `{"data": 7}` | code | |
| `Lie2StandUp()` <span class="clip-open" data-robot="r1" data-clips="get_up:Stance → Lie2StandUp"></span> | 7101 | `{"data": 701}` | code | |
| `StandUp2Lie()` <span class="clip-open" data-robot="r1" data-clips="stand_up_to_lie:StandUp2Lie"></span> | 7101 | `{"data": 702}` | code | |
| `Dance(fsm_id)` <span class="clip-open" data-robot="r1" data-clips="dance1:Dance1 602,dance2:Dance2 603,dance3:Dance3 604,kungfu:KungFu 607,dance5:Dance5 608"></span> | 7101 | `{"data": fsm_id}` | code | `fsm_id` from `R1_DANCES` |

All other api_ids return `3203`, for example 7002 (GetFsmMode) and 7106.

## Methods

### SetFsmId(fsm_id)

Switches to the FSM state `fsm_id` (`R1_FSM_*`). The reply comes at once; the transition runs afterwards (watch it with [LocoStateMonitor](#locostatemonitor)).

| Code | Constant | Meaning |
|---|---|---|
| 0 | | Accepted |
| 1001 | `LOCO_ERR_TRANSITION_NOT_ALLOWED` | Target not reachable from the current state (for example `Start()` from Damp, `ZeroTorque()` or `Dance()` from walking) |
| 1002 | `LOCO_ERR_TRANSITION_BLOCKED` | Target blocked in the current state |
| 1003 | `LOCO_ERR_UNKNOWN_FSM_ID` | No such state on this robot |

### GetFsmId()

Returns `(0, fsm_id)`. States that do not report their id (Keep 5, MoveTo 6, SitDown 7, and while the controller boots) answer **`7304`**. `rt/sportmodestate` carries `fsm_id` in the other states, so prefer [LocoStateMonitor](#locostatemonitor).

### SetVelocity(vx, vy, omega, duration=1.0)

Velocity command held for `duration` seconds; then the robot stands. A new command replaces the previous one.

| Argument | Unit | Description |
|---|---|---|
| `vx` | m/s | Forward |
| `vy` | m/s | Lateral, positive = left |
| `omega` | rad/s | Yaw rate, positive = turn left (counter-clockwise) |
| `duration` | s | How long the command is held |

- The robot answers **`127`** when it accepts a command; the client returns **0** for that.
- It acts only in the walking states (`R1_LOCOMOTION_FSM_IDS`). In any other state it is accepted and ignored.
- A malformed request (for example a missing `duration`, sent with `CallApi`) returns `3202`.
- The robot clamps the values to its limits:

| Axis | Limit (walking) |
|---|---|
| Forward | about 0.9 m/s |
| Reverse | about 1.0 m/s |
| Lateral | about 0.6 m/s |
| Yaw rate | about 2.5 rad/s turning in place, 1.0 rad/s while moving |

Small reverse speeds (around -0.3 m/s) may not move the robot.

### Move(vx, vy, vyaw, continous_move=False)

`SetVelocity` with `duration` = 1 s, or with `continous_move=True` until the next command (`duration` 864000 s, `LOCO_CONTINUOUS_DURATION`). The argument name keeps the DDS spelling `continous_move`.

```python
loco.Move(0.5, 0, 0, True)        # walk forward until changed
time.sleep(3)
loco.Move(0, 0, 0.8, True)        # turn
time.sleep(2)
loco.StopMove()
```

### StopMove()

Sends zero velocity. The robot keeps balancing in the walking state.

### ZeroTorque() / Damp()

`Damp()` makes all joints soft and damped, from any state; a standing robot sinks. `ZeroTorque()` removes all torque and is reachable only from Damp. Use either only with the robot supported or lying.

### Stance() / StandUp()

Locked stand (4) without balance control. The robot reports MoveTo (6) while it moves into the pose, then 4. Do not let the robot stand on its own in Stance: follow with `Start()` or a dance.

### Start()

Enters the balance controller for walking and running (811; Air 830). From here the robot stands on its own, and `Move` / `SetVelocity` and the [Arm](arm.md) gestures work.

### Dance(fsm_id)

Starts a dance from Stance: 602 Dance1, 603 Dance2 (Pro / EDU), 604 Dance3, 607 KungFu, 608 Dance5 (Pro / EDU). Call it right after `Stance()`. Each dance ends with the robot standing.

### SitDown()

Sits the robot down on a chair placed behind it. Call it from Stance; from walking it returns `1001`. `Start()` stands the robot up from the chair straight into balanced walking.

While the robot sits, `rt/sportmodestate` sends no frames (the last one still shows Stance, 4) and `GetFsmId` answers `7304`. Use `LocoStateMonitor.age` to see the pause.

### StandUp2Lie() / Lie2StandUp()

`StandUp2Lie()` (from walking) lays the robot on its back and ends in Damp by itself.

`Lie2StandUp()` runs the get-up policy: it stands the robot up from lying face up or face down, for example after `StandUp2Lie()` or a fall. Call `Stance()` first, then `Lie2StandUp()`; from Damp it returns `1001`. The robot is up in about 4 s and switches to walking (811) by itself, so no `Start()` is needed.

## LocoStateMonitor

Tracks the current FSM state from `rt/sportmodestate`, which also reports the states `GetFsmId` hides. While the robot sits (SitDown) the topic sends no frames.

```python
LocoStateMonitor(connection=None)
```

| Member | Description |
|---|---|
| `Start(callback=None)` | Subscribe. `callback(fsm_id, name)` runs on every change, on the connection's event-loop thread. Returns the monitor. |
| `Stop()` | Unsubscribe. |
| `WaitFor(fsm_id_or_ids, timeout=10.0)` | Block until the robot reports the id (an int or a collection of ids). Returns `True` or `False` on timeout. |
| `fsm_id` | Last reported id, or `None` before the first message. |
| `name` | Name of `fsm_id` (`R1_FSM_NAMES`). |
| `state` | Last full message (`fsm_id`, `fsm_mode`, `task_id`, `task_time`). |
| `age` | Seconds since the last message, or `None` before the first. Grows while the robot sits. |
| `with LocoStateMonitor() as mon:` | `Start()` on enter, `Stop()` on exit. |

`fsm_name(fsm_id)` in the same module returns the name of any id (`"FSM<id>"` when unknown).

```python
from unitree_webrtc_sdk.r1.loco.r1_loco_api import R1_LOCOMOTION_FSM_IDS

with LocoStateMonitor() as mon:
    loco.Start()
    if not mon.WaitFor(R1_LOCOMOTION_FSM_IDS, timeout=10):
        print("not walking, current state:", mon.fsm_id, mon.name)
```

## Error codes

| Code | Constant | Meaning |
|---|---|---|
| 1001 | `LOCO_ERR_TRANSITION_NOT_ALLOWED` | Target not reachable from the current state |
| 1002 | `LOCO_ERR_TRANSITION_BLOCKED` | Target blocked in the current state |
| 1003 | `LOCO_ERR_UNKNOWN_FSM_ID` | Unknown FSM id |
| 3202 | `LOCO_ERR_BAD_PARAMETER` | Malformed request (missing key, wrong type) |
| 3203 | `RPC_ERR_SERVER_API_NOT_IMPL` | api_id not served |
| 7304 | `LOCO_ERR_FSM_ID_HIDDEN` | `GetFsmId` in a state that does not report its id; read `rt/sportmodestate` |
| 7301, 7302, 7303 | `LOCO_ERR_STATE_NOT_AVAILABLE`, `LOCO_ERR_INVALID_FSM_ID`, `LOCO_ERR_INVALID_TASK_ID` | Defined by the service |

`127` (`LOCO_VELOCITY_ACCEPTED`) is the robot's reply to an accepted `SetVelocity`; the client returns 0 instead.

## Wireless controller

The virtual remote ([Wireless Controller](wireless-controller.md)) also drives the robot while it walks: `ly` forward / back, `lx` side step, `rx` turn.
