import asyncio
from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from ...rpc.internal import register_error_descriptions
from .g1_loco_api import *

register_error_descriptions({
    LOCO_ERR_STATE_NOT_AVAILABLE: "Not available in the current state (G1 loco)",
    LOCO_ERR_INVALID_FSM_ID: "Invalid FSM id (G1 loco)",
    LOCO_ERR_INVALID_TASK_ID: "Invalid task id: 0..3 (G1 loco)",
})

_LOWSTATE_TOPIC = "rt/lf/lowstate"


class AsyncLocoClient(Client):
    """G1 motion control (``sport``). Async twin of :class:`LocoClient`.

    Every mode change is a :meth:`SetFsmId`; the helpers (:meth:`Damp`,
    :meth:`StandUp`, :meth:`Start`, ...) are shortcuts for the common ids.
    Typical sequence: ``Damp()`` -> ``StandUp()`` -> ``Start()`` -> ``Move(...)``.

    ``SetFsmId`` answers 0 as soon as the request is queued: a state change the
    robot does not allow is dropped without an error code. Watch the result with
    :class:`~unitree_webrtc_sdk.g1.loco.g1_loco_state.LocoStateMonitor`.
    Upper-body gestures are in :class:`~unitree_webrtc_sdk.g1.arm.g1_arm_action_client.G1ArmActionClient`.
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(LOCO_SERVICE_NAME, connection)
        self.first_shake_hand_stage_ = -1
        self.__machine: Optional[int] = None

    def Init(self):
        self._SetApiVerson(LOCO_API_VERSION)
        for name, value in globals().items():
            if name.startswith("ROBOT_API_ID_LOCO_"):
                self._RegistApi(value, 0)

    # ------------------------------------------------------------------ getters
    # 7001
    async def GetFsmId(self) -> Tuple[int, Optional[int]]:
        """Current FSM id (``G1_FSM_*``)."""
        return await self._CallField(ROBOT_API_ID_LOCO_GET_FSM_ID, "data")

    # 7002
    async def GetFsmMode(self) -> Tuple[int, Optional[int]]:
        """0 = standing still, 1 = stepping."""
        return await self._CallField(ROBOT_API_ID_LOCO_GET_FSM_MODE, "data")

    # 7003
    async def GetBalanceMode(self) -> Tuple[int, Optional[int]]:
        return await self._CallField(ROBOT_API_ID_LOCO_GET_BALANCE_MODE, "data")

    # 7004
    async def GetSwingHeight(self) -> Tuple[int, Optional[float]]:
        return await self._CallField(ROBOT_API_ID_LOCO_GET_SWING_HEIGHT, "data")

    # 7005
    async def GetStandHeight(self) -> Tuple[int, Optional[float]]:
        return await self._CallField(ROBOT_API_ID_LOCO_GET_STAND_HEIGHT, "data")

    # 7006
    async def GetPhase(self) -> Tuple[int, Optional[list]]:
        """Deprecated."""
        return await self._CallField(ROBOT_API_ID_LOCO_GET_PHASE, "data")

    # 7007
    async def GetArmSdkStatus(self) -> Tuple[int, Optional[bool]]:
        """True while external arm control (``rt/arm_sdk``) is allowed."""
        return await self._CallField(ROBOT_API_ID_LOCO_GET_ARM_SDK_STATUS, "data")

    # ------------------------------------------------------------------ setters
    # helpers: private, so the blocking twin's overrides never run inside a coroutine
    async def __fsm(self, fsm_id: int) -> int:
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_FSM_ID, {"data": int(fsm_id)})

    async def __velocity(self, vx: float, vy: float, omega: float, duration: float) -> int:
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_VELOCITY,
                                    {"velocity": [float(vx), float(vy), float(omega)], "duration": float(duration)})

    async def __task(self, task_id: int) -> int:
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_ARM_TASK, {"data": int(task_id)})

    async def __stand_height(self, height: float) -> int:
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_STAND_HEIGHT, {"data": height})

    async def __fsm_api(self, fsm_id: int, api_id: int, **fields) -> Tuple[int, Optional[dict]]:
        return await self._CallJson(ROBOT_API_ID_LOCO_FSM_API, {"fsm_id": int(fsm_id), "api_id": int(api_id), **fields})

    async def __mode_machine(self, timeout: float = 3.0) -> Optional[int]:
        if self.__machine is None:
            loop = asyncio.get_running_loop()
            got = loop.create_future()

            def on_state(message):
                data = message.get("data") if isinstance(message, dict) else None
                if isinstance(data, dict) and "mode_machine" in data and not got.done():
                    got.set_result(int(data["mode_machine"]))

            unsubscribe = self.connection.subscribe(_LOWSTATE_TOPIC, on_state)
            try:
                self.__machine = await asyncio.wait_for(got, timeout)
            except asyncio.TimeoutError:
                return None
            finally:
                unsubscribe()
        return self.__machine

    # 7101
    async def SetFsmId(self, fsm_id: int) -> int:
        """Request an FSM state (``G1_FSM_*``). Returns 0 once queued; a change the
        robot does not allow from the current state is dropped silently."""
        return await self.__fsm(fsm_id)

    # 7102
    async def SetBalanceMode(self, balance_mode: int) -> int:
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_BALANCE_MODE, {"data": int(balance_mode)})

    # 7103
    async def SetSwingHeight(self, swing_height: float) -> int:
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_SWING_HEIGHT, {"data": float(swing_height)})

    # 7104
    async def SetStandHeight(self, stand_height: float) -> int:
        return await self.__stand_height(stand_height)

    # 7105
    async def SetVelocity(self, vx: float, vy: float, omega: float, duration: float = 1.0) -> int:
        """Velocity command held for ``duration`` seconds, then back to standing.

        ``vx`` forward and ``vy`` left in m/s, ``omega`` yaw rate in rad/s (positive = left).
        Acts in the walking and running states (``G1_LOCOMOTION_FSM_IDS``). A new
        command replaces the previous one.
        """
        return await self.__velocity(vx, vy, omega, duration)

    # 7106
    async def SetTaskId(self, task_id: int) -> int:
        """Upper-body task: 0 wave, 1 wave and turn, 2 / 3 shake hand (raise / lower).
        Larger ids return 7303."""
        return await self.__task(task_id)

    # 7107
    async def SetSpeedMode(self, speed_mode: int) -> int:
        """Top running speed in 801: 0 = 1.0, 1 = 2.0, 2 = 2.7, 3 = 3.0 m/s."""
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_SPEED_MODE, {"data": int(speed_mode)})

    # 7109
    async def SetArmSdkStatus(self, enable: bool) -> int:
        """Allow (True) or refuse (False) external arm control over ``rt/arm_sdk``."""
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_ARM_SDK_STATUS, {"data": bool(enable)})

    # 7110
    async def SwitchToUserCtrl(self) -> int:
        """Hand the motors to the user (FSM 1000): the robot then waits for low-level
        commands, which this SDK does not send. Keep the robot supported."""
        return await self._CallCode(ROBOT_API_ID_LOCO_SWITCH_TO_USER_CTRL, {"data": False})

    # 7111
    async def SwitchToInternalCtrl(self, mode: InternalFsmMode = InternalFsmMode.LAST) -> int:
        """Leave user control (FSM 1000): back to the previous state, Damp or running (801)."""
        return await self._CallCode(ROBOT_API_ID_LOCO_SWITCH_TO_INTERNAL_CTRL, {"data": int(InternalFsmMode(mode))})

    # 7112
    async def HandSdk(self, cmd: str) -> int:
        """Open or close the hands: ``"open"`` / ``"close"`` (3204 for anything else)."""
        return await self._CallCode(ROBOT_API_ID_LOCO_HAND_SDK, {"cmd": cmd})

    # ------------------------------------------------------------------ mimic motions (FSM 550)
    # 7100
    async def GetMimicMotions(self) -> Tuple[int, Optional[dict]]:
        """Whole-body motions: ``{motion_id: {"name": str, "duration": float}}``."""
        code, data = await self.__fsm_api(G1_FSM_MIMIC, G1_MIMIC_API_LIST)
        if code != 0 or not isinstance(data, dict):
            return code, None
        return 0, {int(k): v for k, v in (data.get("motion") or {}).items()}

    async def PlayMimicMotion(self, motion_id: int) -> int:
        """Play a whole-body motion from :meth:`GetMimicMotions` (from LockStand,
        walking or running). The robot must stand still (``fsm_mode`` 0, no
        velocity command, balance mode 0); otherwise the request is ignored. The
        robot switches to running (802) when the motion ends."""
        return await self.__fsm(G1_MIMIC_BASE + int(motion_id))

    async def PauseMimicMotion(self, paused: bool = True) -> int:
        code, _ = await self.__fsm_api(G1_FSM_MIMIC, G1_MIMIC_API_PAUSE, motion_paused=bool(paused))
        return code

    async def StopMimicMotion(self) -> int:
        """Stop the motion and return to the motion's default pose."""
        code, _ = await self.__fsm_api(G1_FSM_MIMIC, G1_MIMIC_API_STOP)
        return code

    async def FsmApi(self, fsm_id: int, api_id: int, **fields) -> Tuple[int, Optional[dict]]:
        """Raw state-specific API (7100): ``{"fsm_id", "api_id", **fields}``."""
        return await self.__fsm_api(fsm_id, api_id, **fields)

    # ------------------------------------------------------------------ helpers
    async def ZeroTorque(self) -> int:
        """All joints passive (no balance: only with the robot supported or lying)."""
        return await self.__fsm(G1_FSM_ZERO_TORQUE)

    async def Damp(self) -> int:
        """Damping: joints soft, the robot sinks if standing. Reachable from every state."""
        return await self.__fsm(G1_FSM_DAMP)

    async def Squat(self) -> int:
        return await self.__fsm(G1_FSM_SQUAT)

    async def Sit(self) -> int:
        """Seated posture (3) for a robot that sits on a seat. The robot does not lower
        itself onto the seat, and its hip pitch joints stay free until START on the
        remote locks them. From a standing robot this drops it forward."""
        return await self.__fsm(G1_FSM_SIT)

    async def StandUp(self) -> int:
        """Locked stand (FSM 4), no balance control: the start point for Start()."""
        return await self.__fsm(G1_FSM_LOCK_STAND)

    async def Start(self) -> int:
        """Walking with balance control, from StandUp: 501 on the 29-DoF G1, 500 on the
        23-DoF and 27-DoF (read from ``rt/lf/lowstate.mode_machine``)."""
        machine = await self.__mode_machine()
        return await self.__fsm(G1_FSM_LOCOMOTION_WBC if machine == G1_MODE_MACHINE_29DOF else G1_FSM_LOCOMOTION)

    async def Run(self) -> int:
        """Running controller (802), from StandUp or walking; SetSpeedMode sets its top speed."""
        return await self.__fsm(G1_FSM_WALK_RUN)

    async def Squat2StandUp(self) -> int:
        """Stand up from the squat that StandUp2Squat() ends in (706); the robot then
        balances in 802. Call it soon after the squat: the robot checks that it is
        still in the squat posture."""
        return await self.__fsm(G1_FSM_SQUAT_TOGGLE)

    async def StandUp2Squat(self) -> int:
        """Squat down from walking (706). The robot ends low on its heels in Damp (1)."""
        return await self.__fsm(G1_FSM_SQUAT_TOGGLE)

    async def Lie2StandUp(self) -> int:
        """Get up from lying on the back (702), from Damp."""
        return await self.__fsm(G1_FSM_LIE_TO_STAND)

    async def GetUp(self) -> int:
        """Get up from lying face up or face down (1001), from Damp; the robot then
        balances in 802."""
        return await self.__fsm(G1_FSM_ADAPTIVE_GET_UP)

    async def StopMove(self) -> int:
        return await self.__velocity(0.0, 0.0, 0.0, 1.0)

    async def Move(self, vx: float, vy: float, vyaw: float, continous_move: bool = False) -> int:
        """Walk for 1 s, or until changed with ``continous_move=True``."""
        return await self.__velocity(vx, vy, vyaw, LOCO_CONTINUOUS_DURATION if continous_move else 1.0)

    async def HighStand(self) -> int:
        return await self.__stand_height((1 << 32) - 1)

    async def LowStand(self) -> int:
        return await self.__stand_height(0)

    async def BalanceStand(self, balance_mode: int) -> int:
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_BALANCE_MODE, {"data": int(balance_mode)})

    async def WaveHand(self, turn_flag: bool = False) -> int:
        return await self.__task(1 if turn_flag else 0)

    async def ShakeHand(self, stage: int = -1) -> int:
        """Stage 0 raises the hand, 1 lowers it; without a stage the two alternate."""
        if stage == 0:
            self.first_shake_hand_stage_ = False
            return await self.__task(2)
        if stage == 1:
            self.first_shake_hand_stage_ = True
            return await self.__task(3)
        self.first_shake_hand_stage_ = not self.first_shake_hand_stage_
        return await self.__task(3 if self.first_shake_hand_stage_ else 2)


LocoClient = make_blocking(AsyncLocoClient, doc="G1 motion control (``sport``).")
