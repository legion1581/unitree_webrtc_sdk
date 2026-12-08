# Loco · G1

Motion control: FSM states (damp, stand, walk, run), walking velocity, squatting, getting up, upper-body tasks and whole-body mimic motions.

| | |
|---|---|
| Service | `sport` (`rt/api/sport/request`) |
| Served by | the `ai` motion mode (see [Motion Switcher](motion-switcher.md)) |
| Client | `unitree_webrtc_sdk.g1.loco.g1_loco_client.LocoClient` |
| Async twin | `AsyncLocoClient` |
| Constants | `unitree_webrtc_sdk.g1.loco.g1_loco_api` (`ROBOT_API_ID_LOCO_*`, `G1_FSM_*`, `G1_FSM_NAMES`, `G1_LOCOMOTION_FSM_IDS`, `G1_MIMIC_*`, `G1_MODE_MACHINE_*`, `InternalFsmMode`, `LOCO_ERR_*`) |
| State tracking | `unitree_webrtc_sdk.g1.loco.g1_loco_state.LocoStateMonitor` |
| API version | `1.0.0.0` (answers `GetServerApiVersion`) |

```python
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize
from unitree_webrtc_sdk.g1.loco.g1_loco_client import LocoClient
from unitree_webrtc_sdk.g1.loco.g1_loco_state import LocoStateMonitor

conn = RobotConnection("192.168.123.161", aes_key="<32 hex chars>", robot="G1").connect()
ChannelFactoryInitialize(conn)

loco = LocoClient()
loco.SetTimeout(5.0)
loco.Init()
mon = LocoStateMonitor().Start(lambda fsm_id, name: print("fsm:", fsm_id, name))

loco.Damp()                       # 1
loco.StandUp()                    # 4, locked stand (robot still supported)
mon.WaitFor(4)
loco.Start()                      # 501 (29 joints) or 500, balancing and walking
mon.WaitFor((500, 501))
loco.Move(0.3, 0.0, 0.0)          # forward for 1 s
loco.StopMove()
```

!!! warning "Safety"

    These calls move the robot. ZeroTorque, Damp, StandUp (LockStand), Squat and Sit have **no balance control**: keep the robot on a hoist or stand until it walks (`Start()`), and keep clear space around it. `Damp()` works from every state.

## How it works

Every mode change is one request: `SetFsmId(id)` (api_id 7101). The helpers (`Damp`, `StandUp`, `Start`, ...) are shortcuts for the common ids.

**`SetFsmId` always answers 0.** The robot queues the request and switches afterwards. A target that cannot be reached from the current state, or an unknown id, is dropped without an error. The only confirmation is the new `fsm_id` on `rt/sportmodestate`: use [LocoStateMonitor](#locostatemonitor).

### FSM states

| id | Constant | Name (`G1_FSM_NAMES`) | Helper | Description |
|---|---|---|---|---|
| 0 <span class="clip-open" data-robot="g1" data-clips="zero_torque:ZeroTorque"></span> | `G1_FSM_ZERO_TORQUE` | ZeroTorque | `ZeroTorque()` | All joints passive. State at power-on. |
| 1 <span class="clip-open" data-robot="g1" data-clips="damp:Damp"></span> | `G1_FSM_DAMP` | Damp | `Damp()` | Joints damped; the robot sinks if standing. Reachable from every state. |
| 2 <span class="clip-open" data-robot="g1" data-clips="squat_pose:Squat"></span> | `G1_FSM_SQUAT` | Squat | `Squat()` | Position-controlled crouch, no balance |
| 3 <span class="clip-open" data-robot="g1" data-clips="sit:Sit"></span> | `G1_FSM_SIT` | Sit | `Sit()` | Seated posture, see [Sit()](#sit) |
| 4 <span class="clip-open" data-robot="g1" data-clips="lock_stand:StandUp → Start"></span> | `G1_FSM_LOCK_STAND` | LockStand | `StandUp()` | Locked stand, no balance control. Start point for `Start()`, `Run()` and mimic motions. |
| 500 <span class="clip-open" data-robot="g1" data-clips="walk_forward:Forward,walk_left:Side step left,turn_left:Turn left"></span> | `G1_FSM_LOCOMOTION` | Locomotion | `Start()` | Walking, 23- and 27-joint robots |
| 501 <span class="clip-open" data-robot="g1" data-clips="walk_forward:Forward,walk_back:Backward,walk_left:Side step left,turn_left:Turn left"></span> | `G1_FSM_LOCOMOTION_WBC` | LocomotionWBC | `Start()` | Walking, 29-joint robots (with waist) |
| 550 <span class="clip-open" data-robot="g1" data-clips="mimic_516:bow,mimic_601:dance 601"></span> | `G1_FSM_MIMIC` | Mimic | `PlayMimicMotion()` | Whole-body motion playing, see [Mimic motions](#mimic-motions) |
| 702 <span class="clip-open" data-robot="g1" data-clips="lie2standup:Lie2StandUp"></span> | `G1_FSM_LIE_TO_STAND` | Lie2StandUp | `Lie2StandUp()` | Get up from lying face up |
| 706 <span class="clip-open" data-robot="g1" data-clips="squat:StandUp2Squat → Squat2StandUp"></span> | `G1_FSM_SQUAT_TOGGLE` | SquatToggle | `StandUp2Squat()`, `Squat2StandUp()` | Squat down / stand up again |
| 801 | `G1_FSM_RUN` | Run | | Running controller; switches to 802 by itself |
| 802 <span class="clip-open" data-robot="g1" data-clips="run:Run"></span> | `G1_FSM_WALK_RUN` | WalkRun | `Run()` | Walking and running, speed set by `SetSpeedMode` |
| 812 <span class="clip-open" data-robot="g1" data-clips="stair_loco:StairLoco"></span> | `G1_FSM_STAIR_LOCO` | StairLoco | | Stair walking |
| 1000 | `G1_FSM_USER_CTRL` | UserCtrl | `SwitchToUserCtrl()` | Low-level control by the user, see [below](#switchtouserctrl--switchtointernalctrlmode) |
| 1001 <span class="clip-open" data-robot="g1" data-clips="get_up_face_up:face up,get_up_face_down:face down"></span> | `G1_FSM_ADAPTIVE_GET_UP` | AdaptiveGetUp | `GetUp()` | Get up from lying face up or face down |

`G1_FSM_NAMES` also names the other ids the robot may report. `G1_LOCOMOTION_FSM_IDS` holds the states in which `SetVelocity` / `Move` act.

### Transitions

| To | From | Notes |
|---|---|---|
| Damp (1), ZeroTorque (0), Squat (2), Sit (3), LockStand (4) | any state | |
| Start (500 / 501) | LockStand, the other walking states, 802 | From Damp: dropped |
| Run (802) | LockStand, walking, 801 | |
| Mimic (550) | LockStand, walking, 801, 802 | The robot must stand still |
| StandUp2Squat (706) | walking | Ends squatting in Damp |
| Squat2StandUp (706) | Damp, right after the squat | Ends in 802 |
| GetUp (1001) | Damp, lying face up or face down | Ends in 802 |
| Lie2StandUp (702) | Damp, lying face up | |
| UserCtrl (1000) | Damp, 801, 802 | |

Typical sequences:

```python
# power-on to walking (robot supported until Start)
loco.Damp(); loco.StandUp(); loco.Start()

# run
loco.SetSpeedMode(0); loco.Run()

# squat down and stand up again
loco.StandUp2Squat()               # ends in Damp, squatting
loco.Squat2StandUp()               # ends in 802

# get up after a fall
loco.Damp(); loco.GetUp()          # ends in 802
```

## API overview

| Method | api_id | Parameter JSON | Returns | Notes |
|---|---|---|---|---|
| `GetFsmId()` | 7001 | – | `(code, int)` (reply `{"data": id}`) | |
| `GetFsmMode()` | 7002 | – | `(code, int)` | 0 standing still, 1 stepping |
| `GetBalanceMode()` / `GetSwingHeight()` / `GetStandHeight()` / `GetPhase()` | 7003 ... 7006 | – | `(code, value)` | `7301` in the walking states |
| `GetArmSdkStatus()` *(extension)* | 7007 | – | `(code, bool)` | |
| `GetMimicMotions()` *(extension)* | 7100 | `{"fsm_id": 550, "api_id": 1}` | `(code, {id: {"name", "duration"}})` | |
| `PlayMimicMotion(motion_id)` *(extension)* <span class="clip-open" data-robot="g1" data-clips="mimic_507:hello left hand,mimic_508:hello right hand,mimic_509:hello both hand,mimic_510:shrug,mimic_511:emphasize left,mimic_512:emphasize front,mimic_513:emphasize right,mimic_514:gesture to left,mimic_515:gesture to right,mimic_516:bow,mimic_517:hands gesture something,mimic_518:akimbo,mimic_519:scratch right head,mimic_520:hands cross front,mimic_521:hands cross back,mimic_522:rest chin,mimic_523:make heart upon head,mimic_524:make left kiss,mimic_525:shake right hand,mimic_601:dance 601,mimic_602:dance 602,mimic_603:dance 603,mimic_604:dance 604,mimic_605:dance 605,mimic_502:dance 502,mimic_503:dance 503,mimic_504:dance 504,mimic_506:dance 506"></span> | 7101 | `{"data": 550000 + motion_id}` | code | |
| `PauseMimicMotion(paused=True)` *(extension)* | 7100 | `{"fsm_id": 550, "api_id": 2, "motion_paused": bool}` | code | |
| `StopMimicMotion()` *(extension)* | 7100 | `{"fsm_id": 550, "api_id": 6}` | code | |
| `FsmApi(fsm_id, api_id, **fields)` *(extension)* | 7100 | `{"fsm_id": int, "api_id": int, ...}` | `(code, dict)` | `-1` for a state without an API |
| `SetFsmId(fsm_id)` | 7101 | `{"data": int}` | code | Always 0, see [How it works](#how-it-works) |
| `SetBalanceMode(mode)` / `BalanceStand(mode)` <span class="clip-open" data-robot="g1" data-clips="balance_mode:SetBalanceMode 1 → 0"></span> | 7102 | `{"data": int}` | code | 0 stand still, 1 step continuously |
| `SetSwingHeight(height)` | 7103 | `{"data": float}` | code | |
| `SetStandHeight(height)`, `HighStand()`, `LowStand()` <span class="clip-open" data-robot="g1" data-clips="stand_height:LowStand → HighStand"></span> | 7104 | `{"data": float}` | code | |
| `SetVelocity(vx, vy, omega, duration=1.0)` <span class="clip-open" data-robot="g1" data-clips="walk_forward:Forward,walk_back:Backward,walk_left:Side step left,turn_left:Turn left (+omega)"></span> | 7105 | `{"velocity": [vx, vy, omega], "duration": s}` | code | |
| `Move(vx, vy, vyaw, continous_move=False)` <span class="clip-open" data-robot="g1" data-clips="walk_forward:Forward,walk_back:Backward,walk_left:Side step left,turn_left:Turn left (+omega)"></span> | 7105 | as above, `duration` 1 s or 864000 s | code | |
| `StopMove()` <span class="clip-open" data-robot="g1" data-clips="stop_move:StopMove"></span> | 7105 | `{"velocity": [0, 0, 0], "duration": 1.0}` | code | |
| `SetTaskId(task_id)`, `WaveHand()` <span class="clip-open" data-robot="g1" data-clips="wave_hand:WaveHand,wave_hand_turn:WaveHand(True)"></span>, `ShakeHand()` <span class="clip-open" data-robot="g1" data-clips="shake_hand:ShakeHand"></span> | 7106 | `{"data": 0..3}` | code | `7303` above 3 |
| `SetSpeedMode(mode)` <span class="clip-open" data-robot="g1" data-clips="speed_mode:Run, speed mode 0 then 1"></span> | 7107 | `{"data": 0..3}` | code | |
| `SetArmSdkStatus(enable)` *(extension)* | 7109 | `{"data": bool}` | code | |
| `SwitchToUserCtrl()` | 7110 | `{"data": false}` | code | |
| `SwitchToInternalCtrl(mode=InternalFsmMode.LAST)` | 7111 | `{"data": 0 \| 1 \| 2}` | code | |
| `HandSdk(cmd)` *(extension)* | 7112 | `{"cmd": "open" \| "close"}` | code | `3204` for another `cmd` |
| `ZeroTorque()`, `Damp()`, `Squat()`, `Sit()`, `StandUp()` <span class="clip-open" data-robot="g1" data-clips="zero_torque:ZeroTorque,damp:Damp,lock_stand:StandUp → Start"></span> | 7101 | `{"data": 0 \| 1 \| 2 \| 3 \| 4}` | code | |
| `Start()` <span class="clip-open" data-robot="g1" data-clips="lock_stand:StandUp → Start"></span> | 7101 | `{"data": 501}` or `{"data": 500}` | code | |
| `Run()` <span class="clip-open" data-robot="g1" data-clips="run:Run"></span> | 7101 | `{"data": 802}` | code | |
| `StandUp2Squat()` / `Squat2StandUp()` <span class="clip-open" data-robot="g1" data-clips="squat:StandUp2Squat → Squat2StandUp"></span> | 7101 | `{"data": 706}` | code | |
| `GetUp()` *(extension)* <span class="clip-open" data-robot="g1" data-clips="get_up_face_up:face up,get_up_face_down:face down"></span> | 7101 | `{"data": 1001}` | code | |
| `Lie2StandUp()` <span class="clip-open" data-robot="g1" data-clips="lie2standup:Lie2StandUp"></span> | 7101 | `{"data": 702}` | code | |

*Extension* = extra robot function. Other api_ids return `3203`.

## Methods

### SetFsmId(fsm_id)

Requests the FSM state `fsm_id` (`G1_FSM_*`) and answers 0 at once. The robot switches afterwards if the target is reachable from the current state ([Transitions](#transitions)); otherwise nothing happens. Read the result from [LocoStateMonitor](#locostatemonitor) or `GetFsmId()`.

### GetFsmId() / GetFsmMode()

`GetFsmId()` returns `(0, fsm_id)`. `GetFsmMode()` returns `(0, 0)` while the robot stands still and `(0, 1)` while it steps. Both values are also in every `rt/sportmodestate` frame.

### SetVelocity(vx, vy, omega, duration=1.0)

Velocity command held for `duration` seconds; then the robot stands. A new command replaces the previous one.

| Argument | Unit | Description |
|---|---|---|
| `vx` | m/s | Forward |
| `vy` | m/s | Lateral, positive = left |
| `omega` | rad/s | Yaw rate, positive = turn left (counter-clockwise) |
| `duration` | s | How long the command is held |

It acts only in the walking and running states (`G1_LOCOMOTION_FSM_IDS`). In any other state it is accepted and ignored. The robot clamps the values to its limits:

| State | Forward | Lateral | Yaw rate |
|---|---|---|---|
| Walking (500 / 501) | about 0.95 m/s | about 0.2 m/s | about 1.4 rad/s |
| Running (802) | `SetSpeedMode` | about 0.6 m/s | about 1.0 rad/s |

### Move(vx, vy, vyaw, continous_move=False)

`SetVelocity` with `duration` = 1 s, or with `continous_move=True` until the next command (`duration` 864000 s, `LOCO_CONTINUOUS_DURATION`). The argument name keeps the DDS spelling `continous_move`.

```python
loco.Move(0.4, 0, 0, True)        # walk forward until changed
time.sleep(3)
loco.Move(0, 0, 0.8, True)        # turn
time.sleep(2)
loco.StopMove()
```

### StopMove()

Sends zero velocity. The robot keeps balancing.

### ZeroTorque() / Damp()

`Damp()` makes all joints soft and damped, from any state; a standing robot sinks. `ZeroTorque()` removes all torque. Use either only with the robot supported or lying.

### StandUp()

Locked stand (4) without balance control. Do not let the robot stand on its own in LockStand: follow with `Start()` or `Run()`.

### Start()

Enters the walking controller. It reads the arm build from `rt/lowstate.mode_machine` once and sends **501** on 29-joint robots and **500** on 23- and 27-joint robots (each robot drops the other id). From here the robot stands on its own, and `Move` / `SetVelocity` and the [Arm](arm.md) gestures work.

### Run() / SetSpeedMode(mode)

`Run()` enters the walking and running controller (802). `SetSpeedMode` sets its top forward speed:

| `mode` | Top speed |
|---|---|
| 0 | 1.0 m/s |
| 1 | 2.0 m/s |
| 2 | 2.7 m/s |
| 3 | 3.0 m/s |

`Start()` returns to normal walking.

### SetBalanceMode(mode) / SetSwingHeight(height) / SetStandHeight(height)

Walking parameters. `SetBalanceMode(1)` makes the robot step continuously in place (`fsm_mode` 1); `SetBalanceMode(0)` lets it stand still. `HighStand()` and `LowStand()` send the highest and lowest stand height. The setters answer 0; the matching getters answer `7301` while the robot walks.

### StandUp2Squat() / Squat2StandUp()

Both send 706. From walking, `StandUp2Squat()` lowers the robot into a deep squat; it ends in Damp (1) by itself, crouched on its heels. `Squat2StandUp()` stands it up again and ends in 802. Call it soon after the squat: the robot checks that its posture is still the squat posture and otherwise drops back to Damp.

### GetUp() / Lie2StandUp()

`GetUp()` (1001) stands the robot up from lying on its back or on its front, for example after a fall. Call `Damp()` first. The robot is up in about 15 s and switches to 802 by itself, so no `Start()` is needed.

`Lie2StandUp()` (702) is the older get-up from lying on the back. Prefer `GetUp()`.

### Squat()

Position-controlled crouch (2) without balance. Reachable from every state; use only with the robot supported.

### Sit()

Seated posture (3) for a robot that sits on a seat. The robot does not lower itself: from standing it folds at the hips and falls forward. Its hip pitch joints stay free until START on the remote locks them.

### WaveHand() / ShakeHand()

Short upper-body tasks while walking, through `SetTaskId`:

| Call | `task_id` |
|---|---|
| `WaveHand()` <span class="clip-open" data-robot="g1" data-clips="wave_hand:WaveHand"></span> | 0, wave |
| `WaveHand(True)` <span class="clip-open" data-robot="g1" data-clips="wave_hand_turn:WaveHand(True)"></span> | 1, wave and turn around |
| `ShakeHand(0)` <span class="clip-open" data-robot="g1" data-clips="shake_hand:ShakeHand"></span> | 2, raise the hand for a handshake |
| `ShakeHand(1)` | 3, lower it again |
| `ShakeHand()` | alternates 2 and 3 |

`task_id` above 3 returns `7303`. The current task is in `rt/sportmodestate` (`task_id`, `task_time`). For the full gesture set, use the [Arm](arm.md) service.

### SetArmSdkStatus(enable) / GetArmSdkStatus()

Allows (`True`) or refuses (`False`) external arm control over `rt/arm_sdk`. The topic itself is DDS-only.

### SwitchToUserCtrl() / SwitchToInternalCtrl(mode)

`SwitchToUserCtrl()` hands the motors to the user (1000), from Damp, 801 or 802. The robot then expects a continuous stream of low-level commands on `rt/user_lowcmd`, which only DDS clients on the robot's network can send. Without that stream it switches straight back to Damp.

`SwitchToInternalCtrl(mode)` leaves user control: `InternalFsmMode.LAST` (the previous state), `PASSIVE` (Damp) or `WALKRUN` (801).

### HandSdk(cmd)

Opens (`"open"`) or closes (`"close"`) the hands on robots with hands. Any other `cmd` returns `3204`.

## Mimic motions

Whole-body motions: greetings, gestures and dances, played by the robot's motion library (FSM 550).

```python
code, motions = loco.GetMimicMotions()   # {507: {"name": "hello_left_hand", "duration": 4.1}, ...}
loco.PlayMimicMotion(507)                # ends in 802
```

- Start a motion from LockStand, walking or running, **with the robot standing still** (`fsm_mode` 0: no velocity command, balance mode 0). Otherwise the request is dropped.
- The robot switches to 802 when the motion ends. `Start()` returns to normal walking.
- `PauseMimicMotion(True)` / `PauseMimicMotion(False)` pause and resume; `StopMimicMotion()` stops the motion.
- Arm gestures ([Arm](arm.md)) are not available while a motion plays: the arm service answers `7404`.

`GetMimicMotions()` lists every motion on the robot. On a 29-joint robot:

### Interactions

| id | Name | Duration (s) |
|---|---|---|
| 507 | `hello_left_hand` <span class="clip-open" data-robot="g1" data-clips="mimic_507:hello left hand"></span> | 4.1 |
| 508 | `hello_right_hand` <span class="clip-open" data-robot="g1" data-clips="mimic_508:hello right hand"></span> | 4.9 |
| 509 | `hello_both_hand` <span class="clip-open" data-robot="g1" data-clips="mimic_509:hello both hand"></span> | 5.0 |
| 510 | `shrug` <span class="clip-open" data-robot="g1" data-clips="mimic_510:shrug"></span> | 3.5 |
| 511 | `emphasize_left` <span class="clip-open" data-robot="g1" data-clips="mimic_511:emphasize left"></span> | 4.2 |
| 512 | `emphasize_front` <span class="clip-open" data-robot="g1" data-clips="mimic_512:emphasize front"></span> | 3.7 |
| 513 | `emphasize_right` <span class="clip-open" data-robot="g1" data-clips="mimic_513:emphasize right"></span> | 5.0 |
| 514 | `gesture_to_left` <span class="clip-open" data-robot="g1" data-clips="mimic_514:gesture to left"></span> | 5.4 |
| 515 | `gesture_to_right` <span class="clip-open" data-robot="g1" data-clips="mimic_515:gesture to right"></span> | 4.7 |
| 516 | `bow` <span class="clip-open" data-robot="g1" data-clips="mimic_516:bow"></span> | 4.9 |
| 517 | `hands_gesture_something` <span class="clip-open" data-robot="g1" data-clips="mimic_517:hands gesture something"></span> | 10.6 |
| 518 | `akimbo` <span class="clip-open" data-robot="g1" data-clips="mimic_518:akimbo"></span> | 6.8 |
| 519 | `scratch_right_head` <span class="clip-open" data-robot="g1" data-clips="mimic_519:scratch right head"></span> | 7.0 |
| 520 | `hands_cross_front` <span class="clip-open" data-robot="g1" data-clips="mimic_520:hands cross front"></span> | 7.5 |
| 521 | `hands_cross_back` <span class="clip-open" data-robot="g1" data-clips="mimic_521:hands cross back"></span> | 7.9 |
| 522 | `rest_chin` <span class="clip-open" data-robot="g1" data-clips="mimic_522:rest chin"></span> | 8.2 |
| 523 | `make_heart_upon_head` <span class="clip-open" data-robot="g1" data-clips="mimic_523:make heart upon head"></span> | 5.1 |
| 524 | `make_left_kiss` <span class="clip-open" data-robot="g1" data-clips="mimic_524:make left kiss"></span> | 5.7 |
| 525 | `shake_right_hand` <span class="clip-open" data-robot="g1" data-clips="mimic_525:shake right hand"></span> | 5.9 |

### Dances

| id | | Duration (s) |
|---|---|---|
| 601 | <span class="clip-open" data-robot="g1" data-clips="mimic_601:dance 601"></span> | 27.8 |
| 602 | <span class="clip-open" data-robot="g1" data-clips="mimic_602:dance 602"></span> | 18.3 |
| 603 | <span class="clip-open" data-robot="g1" data-clips="mimic_603:dance 603"></span> | 21.0 |
| 604 | <span class="clip-open" data-robot="g1" data-clips="mimic_604:dance 604"></span> | 17.9 |
| 605 | <span class="clip-open" data-robot="g1" data-clips="mimic_605:dance 605"></span> | 31.2 |
| 502 | <span class="clip-open" data-robot="g1" data-clips="mimic_502:dance 502"></span> | 38.6 |
| 503 | <span class="clip-open" data-robot="g1" data-clips="mimic_503:dance 503"></span> | 25.8 |
| 504 | <span class="clip-open" data-robot="g1" data-clips="mimic_504:dance 504"></span> | 30.0 |
| 506 | <span class="clip-open" data-robot="g1" data-clips="mimic_506:dance 506"></span> | 32.0 |

The list also has 101 (stance), 401 to 403 (lying down and getting up again), 526 to 573 (gestures, many like the [Arm](arm.md) presets) and 574 (a 42 s welcome routine).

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
| `name` | Name of `fsm_id` (`G1_FSM_NAMES`). |
| `state` | Last full message (`fsm_id`, `fsm_mode`, `task_id`, `task_time`). |
| `age` | Seconds since the last message, or `None` before the first. |
| `with LocoStateMonitor() as mon:` | `Start()` on enter, `Stop()` on exit. |

`fsm_name(fsm_id)` in the same module returns the name of any id (`"FSM<id>"` when unknown).

```python
with LocoStateMonitor() as mon:
    loco.Start()
    if not mon.WaitFor((500, 501), timeout=10):
        print("not walking, current state:", mon.fsm_id, mon.name)
```

## Error codes

| Code | Constant | Meaning |
|---|---|---|
| 3203 | `RPC_ERR_SERVER_API_NOT_IMPL` | api_id not served |
| 3204 | | `HandSdk` with an unknown `cmd` |
| 7301 | `LOCO_ERR_STATE_NOT_AVAILABLE` | Getter not available in the current state |
| 7303 | `LOCO_ERR_INVALID_TASK_ID` | `SetTaskId` above 3 |
| 1005 | `LOCO_ERR_PARSE` | `SetFsmId(550)` without a motion id; use `PlayMimicMotion` |
| -1 | | `FsmApi` for a state that has no API |

## Wireless controller

The virtual remote ([Wireless Controller](wireless-controller.md)) also drives the robot while it walks or runs: `ly` forward / back, `lx` side step, `rx` turn.
