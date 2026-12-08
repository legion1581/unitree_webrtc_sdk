# Loco · H2

Motion control: FSM states (damp, fixed stand, three walking controllers), walking velocity, lying down, getting up, the handshake task and whole-body dances.

| | |
|---|---|
| Service | `sport` (`rt/api/sport/request`) |
| Client | `unitree_webrtc_sdk.h2.loco.h2_loco_client.LocoClient` |
| Async twin | `AsyncLocoClient` |
| Constants | `unitree_webrtc_sdk.h2.loco.h2_loco_api` (`ROBOT_API_ID_LOCO_*`, `H2_FSM_*`, `H2_FSM_NAMES`, `H2_WALK_FSM_IDS`, `H2_VELOCITY_FSM_IDS`, `H2_MIMIC_*`, `LOCO_ERR_*`) |
| State tracking | `unitree_webrtc_sdk.h2.loco.h2_loco_state.LocoStateMonitor` |
| API version | `1.0.0.0` (answers `GetServerApiVersion`) |

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.h2.loco.h2_loco_client import LocoClient
from unitree_webrtc_sdk.h2.loco.h2_loco_state import LocoStateMonitor

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="H2").connect()
ChannelFactoryInitialize(conn)

loco = LocoClient()
loco.SetTimeout(5.0)
loco.Init()
mon = LocoStateMonitor().Start(lambda fsm_id, name: print("fsm:", fsm_id, name))

loco.Damp()                       # 1
loco.FixStand()                   # 4, fixed standing pose (robot still supported)
mon.WaitFor(4)
loco.HybridWalk()                 # 601, balancing and walking: lower the robot to the floor
mon.WaitFor(601)
loco.Move(0.6, 0.0, 0.0)          # forward for 1 s
loco.StopMove()
```

!!! warning "Safety"

    These calls move the robot. Passive, Protection, Sit and FixStand have **no balance control**: keep the robot on a hoist or gantry until it walks (`HybridWalk()`), and keep clear space around it. `Damp()` works from every state.

## How it works

Every mode change is one request: `SetFsmId(id)` (api_id 7101). The helpers (`Damp`, `FixStand`, `HybridWalk`, ...) are shortcuts for the common ids.

**`SetFsmId` always answers 0.** The robot queues the request and switches afterwards. A target that cannot be reached from the current state, or an unknown id, is dropped without an error. The only confirmation is the new `fsm_id` on `rt/sportmodestate`: use [LocoStateMonitor](#locostatemonitor).

**Switches wait for `fsm_mode` 0.** While a dance, a get-up or the handshake runs, `GetFsmMode()` (and `rt/sportmodestate.fsm_mode`) is 1 and a switch to another walking state or to a dance is dropped. `Damp()` and the other fixed states are always accepted.

### FSM states

| id | Constant | Name (`H2_FSM_NAMES`) | Helper | Description |
|---|---|---|---|---|
| 0 | `H2_FSM_INVALID` | Invalid | | State at power-on |
| 1 <span class="clip-open" data-robot="h2" data-clips="damp:Damp"></span> | `H2_FSM_PASSIVE` | Passive | `Damp()` | Joints damped; the robot sinks if standing. Reachable from every state. |
| 2 <span class="clip-open" data-robot="h2" data-clips="protection:Protection"></span> | `H2_FSM_PROTECTION` | Protection | | Fixed pose, no balance |
| 3 <span class="clip-open" data-robot="h2" data-clips="sit:Sit"></span> | `H2_FSM_SIT` | Sit | | Fixed seated pose, no balance |
| 4 <span class="clip-open" data-robot="h2" data-clips="fix_stand:FixStand → HybridWalk"></span> | `H2_FSM_FIX_STAND` | FixStand | `FixStand()` | Fixed standing pose, no balance. Start point for `HybridWalk()`. |
| 550 <span class="clip-open" data-robot="h2" data-clips="mimic_402:dance 402,mimic_405:dance 405"></span> | `H2_FSM_MIMIC` | HumanMimicGlobal | `PlayMimicMotion()` | Dances, see [Dances](#dances) |
| 601 <span class="clip-open" data-robot="h2" data-clips="hybrid_walk:HybridWalk,walk_forward:Forward,walk_left:Side step left,turn_left:Turn left"></span> | `H2_FSM_HYBRID_WALK` | HybridWalk | `HybridWalk()` | Walking, follows `Move` / `SetVelocity` and the remote |
| 701 <span class="clip-open" data-robot="h2" data-clips="walk_new:WalkNew (sticks)"></span> | `H2_FSM_WALK_NEW` | WalkNew | `WalkNew()` | Walking, follows **only** the remote sticks |
| 703 <span class="clip-open" data-robot="h2" data-clips="phase_walk:PhaseWalk,phase_walk_forward:Forward"></span> | `H2_FSM_PHASE_WALK` | PhaseWalk | `PhaseWalk()` | Walking, follows `Move` / `SetVelocity` and the remote; [Arm](arm.md) gestures and the handshake run here |
| 802 <span class="clip-open" data-robot="h2" data-clips="get_up:GetUp"></span> | `H2_FSM_GET_UP` | Getup | `GetUp()` | Get up from lying face up or face down; ends in 601 |
| 803 <span class="clip-open" data-robot="h2" data-clips="lie_down:LieDown"></span> | `H2_FSM_LIE_DOWN` | Liedown | `LieDown()` | Lie down on the floor; ends in Passive |
| 1100 <span class="clip-open" data-robot="h2" data-clips="inbox:Inbox"></span> | `H2_FSM_INBOX` | Inbox | | Steps in place, then waits for the remote, see [Inbox](#inbox-1100) |
| 1101 <span class="clip-open" data-robot="h2" data-clips="ready_box:ReadyBox"></span> | `H2_FSM_READY_BOX` | ReadyBox | | Packing pose, from Passive with the robot supported |

`H2_FSM_NAMES` also names the ids that the robot does not enter over this API (100, 502, 503, 504, 515). `H2_WALK_FSM_IDS` holds the walking states (601, 701, 703); `H2_VELOCITY_FSM_IDS` the ones that follow `SetVelocity` / `Move` (601, 703).

### Transitions

| To | From | Notes |
|---|---|---|
| Passive (1), Protection (2), Sit (3), FixStand (4) | any state | |
| HybridWalk (601) | FixStand, 701, 703, 550, 1100 | From Passive: dropped |
| PhaseWalk (703), WalkNew (701) | the other walking states; 550 → 703 | |
| Dance (550) | a walking state, standing still | See [Dances](#dances) |
| LieDown (803) | a walking state | Ends in Passive |
| GetUp (802) | Passive | Ends in 601 |
| Inbox (1100) | a walking state | |
| ReadyBox (1101) | Passive | |

After a fall the robot switches to Passive by itself.

Typical sequences:

```python
# power-on to walking (robot supported until HybridWalk)
loco.Damp(); loco.FixStand(); loco.HybridWalk()

# lie down and get up again
loco.LieDown()                     # ends in Passive, lying face up
loco.GetUp()                       # ends in 601

# get up after a fall
loco.Damp(); loco.GetUp()          # ends in 601
```

## API overview

| Method | api_id | Parameter JSON | Returns | Notes |
|---|---|---|---|---|
| `GetFsmId()` | 7001 | – | `(code, int)` (reply `{"data": id}`) | |
| `GetFsmMode()` | 7002 | – | `(code, int)` | 0 free for a switch, 1 busy |
| `GetBalanceMode()` / `GetSwingHeight()` / `GetStandHeight()` | 7003 ... 7005 | – | `(code, value)` | 0 in the walking states, `7301` outside them |
| `GetPhase()` | 7006 | – | `(code, list)` | |
| `GetArmSdkStatus()` *(extension)* | 7007 | – | `(code, bool)` | |
| `GetMimicMotions()` *(extension)* | 7100 | `{"fsm_id": 550, "api_id": 1}` | `(code, {id: {"name", "duration"}})` | |
| `FsmApi(fsm_id, api_id, **fields)` *(extension)* | 7100 | `{"fsm_id": int, "api_id": int, ...}` | `(code, dict)` | `-1` for a state without an API |
| `SetFsmId(fsm_id)` | 7101 | `{"data": int}` | code | Always 0, see [How it works](#how-it-works) |
| `PlayMimicMotion(motion_id)` *(extension)* <span class="clip-open" data-robot="h2" data-clips="mimic_402:dance 402,mimic_403:dance 403,mimic_404:dance 404,mimic_405:dance 405"></span> | 7101 | `{"data": 550000 + motion_id}` | code | |
| `SetBalanceMode(mode)` / `SetSwingHeight(h)` / `SetStandHeight(h)` / `SetSpeedMode(mode)` | 7102 / 7103 / 7104 / 7107 | `{"data": value}` | code | Answer 0; the H2 controllers do not use them |
| `SetVelocity(vx, vy, omega, duration=1.0)` <span class="clip-open" data-robot="h2" data-clips="walk_forward:Forward,walk_back:Backward,walk_left:Side step left,turn_left:Turn left (+omega),phase_walk_forward:PhaseWalk forward"></span> | 7105 | `{"velocity": [vx, vy, omega], "duration": s}` | code | |
| `Move(vx, vy, vyaw, continous_move=False)` <span class="clip-open" data-robot="h2" data-clips="walk_forward:Forward,walk_back:Backward,walk_left:Side step left,turn_left:Turn left (+omega),phase_walk_forward:PhaseWalk forward"></span> | 7105 | as above, `duration` 1 s or 864000 s | code | |
| `StopMove()` <span class="clip-open" data-robot="h2" data-clips="stop_move:StopMove"></span> | 7105 | `{"velocity": [0, 0, 0], "duration": 1.0}` | code | |
| `SetTaskId(task_id)`, `ShakeHand()` <span class="clip-open" data-robot="h2" data-clips="shake_hand:ShakeHand"></span> | 7106 | `{"data": 0..3}` | code | `7303` above 3; `ShakeHand(1)` also releases the arm |
| `SetPunchApi(ids)` *(extension)* <span class="clip-open" data-robot="h2" data-clips="mimic_403:dance 403"></span> | 7108 | `{"data": [int, ...]}` | code | Queue dances in 550 |
| `SetArmSdkStatus(enable)` *(extension)* | 7109 | `{"data": bool}` | code | |
| `MotionStop()`, `StopMimicMotion()` *(extension)* | 7202 | `{}` | code | Stops a dance |
| `Damp()`, `FixStand()` <span class="clip-open" data-robot="h2" data-clips="damp:Damp,fix_stand:FixStand → HybridWalk"></span> | 7101 | `{"data": 1 \| 4}` | code | |
| `HybridWalk()`, `WalkNew()`, `PhaseWalk()` <span class="clip-open" data-robot="h2" data-clips="hybrid_walk:HybridWalk,walk_new:WalkNew,phase_walk:PhaseWalk"></span> | 7101 | `{"data": 601 \| 701 \| 703}` | code | |
| `LieDown()` <span class="clip-open" data-robot="h2" data-clips="lie_down:LieDown"></span>, `GetUp()` <span class="clip-open" data-robot="h2" data-clips="get_up:GetUp"></span> | 7101 | `{"data": 803 \| 802}` | code | |

*Extension* = extra robot function. Other api_ids return `3203`.

## Methods

### SetFsmId(fsm_id)

Requests the FSM state `fsm_id` (`H2_FSM_*`) and answers 0 at once. The robot switches afterwards if the target is reachable from the current state ([Transitions](#transitions)) and `fsm_mode` is 0; otherwise nothing happens. Read the result from [LocoStateMonitor](#locostatemonitor) or `GetFsmId()`.

### GetFsmId() / GetFsmMode()

`GetFsmId()` returns `(0, fsm_id)`. `GetFsmMode()` returns `(0, 0)` while the robot is free for a state change and `(0, 1)` while a dance, a get-up or the handshake runs. Both values are also in every `rt/sportmodestate` frame.

### SetVelocity(vx, vy, omega, duration=1.0)

Velocity command held for `duration` seconds; then the robot stands. A new command replaces the previous one.

| Argument | Unit | Description |
|---|---|---|
| `vx` | m/s | Forward |
| `vy` | m/s | Lateral, positive = left |
| `omega` | rad/s | Yaw rate, positive = turn left (counter-clockwise) |
| `duration` | s | How long the command is held |

| State | Behaviour |
|---|---|
| HybridWalk (601) | Forward, back, side steps and turns. Below about 0.5 m/s the robot hardly steps. |
| PhaseWalk (703) | Forward, back and turns; side steps are not followed |
| WalkNew (701) | Ignored: follows the remote sticks only |
| other states | Accepted and ignored |

### Move(vx, vy, vyaw, continous_move=False)

`SetVelocity` with `duration` = 1 s, or with `continous_move=True` until the next command (`duration` 864000 s, `LOCO_CONTINUOUS_DURATION`). The argument name keeps the DDS spelling `continous_move`.

```python
loco.Move(0.6, 0, 0, True)        # walk forward until changed
time.sleep(3)
loco.Move(0, 0, 0.8, True)        # turn left
time.sleep(2)
loco.StopMove()
```

### StopMove()

Sends zero velocity. The robot keeps balancing.

### Damp()

Passive (1): all joints soft and damped, from any state; a standing robot sinks. Use only with the robot supported or lying.

### FixStand()

Fixed standing pose (4) without balance control. Do not let the robot stand on its own in FixStand: follow with `HybridWalk()`.

### HybridWalk() / PhaseWalk() / WalkNew()

The three walking controllers. `HybridWalk()` (601) is the entry from FixStand; from there the robot stands on its own. The robot switches between 601, 701 and 703 directly while `fsm_mode` is 0.

- **HybridWalk (601)**: velocity commands and the remote.
- **PhaseWalk (703)**: velocity commands and the remote; the [Arm](arm.md) gestures and the handshake task need this state.
- **WalkNew (701)**: the remote sticks only ([Wireless Controller](wireless-controller.md)).

### LieDown() / GetUp()

`LieDown()` (803), from a walking state, lowers the robot to the floor onto its back; it ends in Passive by itself.

`GetUp()` (802), from Passive, stands the robot up from lying on its back or on its front, for example after a fall or `LieDown()`. The robot is up in about 6 to 10 s and switches to HybridWalk (601) by itself.

### ShakeHand(stage) / SetTaskId(task_id)

The handshake, in PhaseWalk (703):

| Call | `task_id` |
|---|---|
| `ShakeHand(0)` | 2: raise the right hand for a handshake and hold it |
| `ShakeHand(1)` | 3, then an [arm](arm.md) release (99): lower it again |
| `ShakeHand()` | alternates the two |

The raised hand is the arm preset `shake hand` (27), held by the arm service. While it is held, `fsm_mode` is 1, other gestures answer `7401` and state changes other than Passive are dropped. Task 3 on its own does not lower the hand; `ShakeHand(1)` therefore also sends the arm release, and the robot is free again about 1 s later. Without a release the arm service lowers the hand after 20 s. Tasks 0 and 1 answer 0 and do nothing on H2; above 3 returns `7303`. The current task is in `rt/sportmodestate` (`task_id`, `task_time`).

### SetBalanceMode / SetSwingHeight / SetStandHeight / SetSpeedMode

Accepted with 0 for compatibility; the H2 walking controllers do not use these settings. The getters return 0 while walking and `7301` outside the walking states.

### SetArmSdkStatus(enable) / GetArmSdkStatus()

Allows (`True`) or refuses (`False`) external arm control over `rt/arm_sdk`. The topic itself is DDS-only.

## Dances

Whole-body dances from the robot's motion library, played in HumanMimicGlobal (550).

```python
code, motions = loco.GetMimicMotions()   # {402: {"name": "...", "duration": 19.9}, ...}
loco.PlayMimicMotion(402)                # ends in 601
```

| id | Duration (s) |
|---|---|
| 402 <span class="clip-open" data-robot="h2" data-clips="mimic_402:dance 402"></span> | 19.9 |
| 403 <span class="clip-open" data-robot="h2" data-clips="mimic_403:dance 403"></span> | 30.0 |
| 404 <span class="clip-open" data-robot="h2" data-clips="mimic_404:dance 404"></span> | 20.6 |
| 405 <span class="clip-open" data-robot="h2" data-clips="mimic_405:dance 405"></span> | 15.2 |

The list also has 560, the stance the robot holds in 550 between dances.

- Start a dance from a walking state **with `fsm_mode` 0** (no handshake or other dance running). Otherwise the request is dropped.
- The robot switches to HybridWalk (601) when the dance ends.
- `StopMimicMotion()` (`MotionStop`, 7202) stops it at once; the robot returns to 601.
- `SetFsmId(550)` enters 550 without a dance: the robot stands in the stance and `SetPunchApi([403])` starts a dance from there. From idle 550 the robot also switches to 601 or 703.
- Pause and resume are not available: `FsmApi(550, 2)` answers 0 and does nothing.
- Arm gestures ([Arm](arm.md)) are not available while a dance plays.

## Inbox (1100)

From a walking state, `SetFsmId(1100)` makes the robot step in place and then wait for a double-click of START on the remote. While it waits, `HybridWalk()` returns to walking.

## LocoStateMonitor

Tracks the current FSM state from `rt/sportmodestate`.

```python
LocoStateMonitor(connection=None)
```

| Member | Description |
|---|---|
| `Start(callback=None)` | Subscribe. `callback(fsm_id, name)` runs on every change, on the connection's event-loop thread. Returns the monitor. |
| `Stop()` | Unsubscribe. |
| `WaitFor(fsm_id_or_ids, timeout=10.0)` | Block until the robot reports the id (an int or a collection of ids). Returns `True` or `False` on timeout. |
| `fsm_id` | Last reported id, or `None` before the first message. |
| `name` | Name of `fsm_id` (`H2_FSM_NAMES`). |
| `state` | Last full message (`fsm_id`, `fsm_mode`, `task_id`, `task_time`). |
| `age` | Seconds since the last message, or `None` before the first. |
| `with LocoStateMonitor() as mon:` | `Start()` on enter, `Stop()` on exit. |

`fsm_name(fsm_id)` in the same module returns the name of any id (`"FSM<id>"` when unknown).

```python
with LocoStateMonitor() as mon:
    loco.GetUp()
    if not mon.WaitFor(601, timeout=20):
        print("not walking, current state:", mon.fsm_id, mon.name)
```

## Not exposed

The service also has a trajectory-following call (7201) and a teleoperation call (7204) for states that cannot be entered over this API, and a switch with a start pose (7203). The SDK does not expose them.

## Error codes

| Code | Constant | Meaning |
|---|---|---|
| 3203 | `RPC_ERR_SERVER_API_NOT_IMPL` | api_id not served |
| 3202 | | `SetPunchApi` with `data` that is not a list |
| 7301 | `LOCO_ERR_STATE_NOT_AVAILABLE` | Getter not available in the current state |
| 7303 | `LOCO_ERR_INVALID_TASK_ID` | `SetTaskId` above 3 |
| -1 | `LOCO_ERR_FSM_API` | `FsmApi` for a state that has no API |

## Wireless controller

The virtual remote ([Wireless Controller](wireless-controller.md)) drives the robot in all three walking states: `ly` forward / back, `lx` side step (negative = left), `rx` turn.
