from typing import List, Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from ...rpc.internal import register_error_descriptions
from .h2_loco_api import *

register_error_descriptions({
    LOCO_ERR_STATE_NOT_AVAILABLE: "Not available in the current state (loco)",
    LOCO_ERR_INVALID_TASK_ID: "Invalid task id: 0..3 (loco)",
})


class AsyncLocoClient(Client):
    """H2 motion control (``sport``). Async twin of :class:`LocoClient`.

    Every mode change is a :meth:`SetFsmId`; the helpers (:meth:`Damp`,
    :meth:`FixStand`, :meth:`HybridWalk`, ...) are shortcuts for the common ids.
    Typical start: ``Damp()`` -> ``FixStand()`` (robot on its support) ->
    ``HybridWalk()`` -> lower the robot to the floor -> ``Move(...)``.

    ``SetFsmId`` answers 0 as soon as the request is queued: a state change the
    robot does not allow is dropped without an error code. Watch the result with
    :class:`~unitree_webrtc_sdk.h2.loco.h2_loco_state.LocoStateMonitor`.
    Upper-body gestures are in :class:`~unitree_webrtc_sdk.h2.arm.h2_arm_action_client.H2ArmActionClient`.
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(LOCO_SERVICE_NAME, connection)
        self.first_shake_hand_stage_ = -1
        self.__arm = None

    def Init(self):
        self._SetApiVerson(LOCO_API_VERSION)
        for name, value in globals().items():
            if name.startswith("ROBOT_API_ID_LOCO_"):
                self._RegistApi(value, 0)

    # ------------------------------------------------------------------ getters
    # 7001
    async def GetFsmId(self) -> Tuple[int, Optional[int]]:
        """Current FSM id (``H2_FSM_*``)."""
        return await self._CallField(ROBOT_API_ID_LOCO_GET_FSM_ID, "data")

    # 7002
    async def GetFsmMode(self) -> Tuple[int, Optional[int]]:
        """0 = free for a state change; 1 = busy (a dance, a get-up, a holding gesture)."""
        return await self._CallField(ROBOT_API_ID_LOCO_GET_FSM_MODE, "data")

    # 7003
    async def GetBalanceMode(self) -> Tuple[int, Optional[int]]:
        """0 in the walking states; 7301 before the robot walks."""
        return await self._CallField(ROBOT_API_ID_LOCO_GET_BALANCE_MODE, "data")

    # 7004
    async def GetSwingHeight(self) -> Tuple[int, Optional[float]]:
        return await self._CallField(ROBOT_API_ID_LOCO_GET_SWING_HEIGHT, "data")

    # 7005
    async def GetStandHeight(self) -> Tuple[int, Optional[float]]:
        return await self._CallField(ROBOT_API_ID_LOCO_GET_STAND_HEIGHT, "data")

    # 7006
    async def GetPhase(self) -> Tuple[int, Optional[list]]:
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

    async def __fsm_api(self, fsm_id: int, api_id: int, **fields) -> Tuple[int, Optional[dict]]:
        return await self._CallJson(ROBOT_API_ID_LOCO_FSM_API, {"fsm_id": int(fsm_id), "api_id": int(api_id), **fields})

    async def __motion_stop(self) -> int:
        return await self._CallCode(ROBOT_API_ID_LOCO_MOTION_STOP, {})

    async def __arm_release(self) -> int:
        # the handshake pose is held by the arm service; task 3 alone leaves it up until its 20 s timeout
        if self.__arm is None:
            from ..arm.h2_arm_action_client import AsyncH2ArmActionClient
            self.__arm = AsyncH2ArmActionClient(self.connection)
            self.__arm.SetTimeout(self.GetTimeout())
            self.__arm.Init()
        return await self.__arm.ExecuteAction(H2_ARM_RELEASE)

    # 7101
    async def SetFsmId(self, fsm_id: int) -> int:
        """Request an FSM state (``H2_FSM_*``). Returns 0 once queued; a change the
        robot does not allow from the current state is dropped silently."""
        return await self.__fsm(fsm_id)

    # 7102
    async def SetBalanceMode(self, balance_mode: int) -> int:
        """Answers 0; the H2 walking states keep balance mode 0."""
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_BALANCE_MODE, {"data": int(balance_mode)})

    # 7103
    async def SetSwingHeight(self, swing_height: float) -> int:
        """Answers 0; the H2 walking states do not use it."""
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_SWING_HEIGHT, {"data": float(swing_height)})

    # 7104
    async def SetStandHeight(self, stand_height: float) -> int:
        """Answers 0; the H2 walking states do not use it."""
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_STAND_HEIGHT, {"data": float(stand_height)})

    # 7105
    async def SetVelocity(self, vx: float, vy: float, omega: float, duration: float = 1.0) -> int:
        """Velocity command held for ``duration`` seconds, then back to standing.

        ``vx`` forward and ``vy`` left in m/s, ``omega`` yaw rate in rad/s (positive = left).
        Acts in HybridWalk (601) and PhaseWalk (703); WalkNew (701) follows the
        remote sticks only. A new command replaces the previous one.
        """
        return await self.__velocity(vx, vy, omega, duration)

    # 7106
    async def SetTaskId(self, task_id: int) -> int:
        """Upper-body task: 2 / 3 raise / lower the hand for a handshake (PhaseWalk 703).
        Larger ids return 7303."""
        return await self.__task(task_id)

    # 7107
    async def SetSpeedMode(self, speed_mode: int) -> int:
        """Answers 0; the H2 walking states do not use it."""
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_SPEED_MODE, {"data": int(speed_mode)})

    # 7108
    async def SetPunchApi(self, api_ids: List[int]) -> int:
        """Queue motions by id in the current mimic state: in 550 the dance ids of
        :meth:`GetMimicMotions` (the robot must stand in 550 first)."""
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_PUNCH_API, {"data": [int(i) for i in api_ids]})

    # 7109
    async def SetArmSdkStatus(self, enable: bool) -> int:
        """Allow (True) or refuse (False) external arm control over ``rt/arm_sdk``."""
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_ARM_SDK_STATUS, {"data": bool(enable)})

    # 7202
    async def MotionStop(self) -> int:
        """Stop the running dance; the robot returns to HybridWalk (601)."""
        return await self.__motion_stop()

    # 7100
    async def FsmApi(self, fsm_id: int, api_id: int, **fields) -> Tuple[int, Optional[dict]]:
        """Raw state-specific API (7100): ``{"fsm_id", "api_id", **fields}``; -1 for a
        state without that API."""
        return await self.__fsm_api(fsm_id, api_id, **fields)

    # ------------------------------------------------------------------ mimic dances (FSM 550)
    async def GetMimicMotions(self) -> Tuple[int, Optional[dict]]:
        """Dances: ``{motion_id: {"name": str, "duration": float}}`` (560 is the idle stance)."""
        code, data = await self.__fsm_api(H2_FSM_MIMIC, H2_MIMIC_API_LIST)
        if code != 0 or not isinstance(data, dict):
            return code, None
        return 0, {int(k): v for k, v in (data.get("motion") or {}).items()}

    async def PlayMimicMotion(self, motion_id: int) -> int:
        """Play a dance from :meth:`GetMimicMotions`, from a walking state. The robot
        returns to HybridWalk (601) when it ends."""
        return await self.__fsm(H2_MIMIC_BASE + int(motion_id))

    async def StopMimicMotion(self) -> int:
        """Stop the dance (:meth:`MotionStop`)."""
        return await self.__motion_stop()

    # ------------------------------------------------------------------ helpers
    async def Damp(self) -> int:
        """Passive (1): damping, the robot sinks if standing. Reachable from every state."""
        return await self.__fsm(H2_FSM_PASSIVE)

    async def FixStand(self) -> int:
        """Fixed standing pose (4), no balance: only with the robot on its support.
        The start point for :meth:`HybridWalk`."""
        return await self.__fsm(H2_FSM_FIX_STAND)

    async def HybridWalk(self) -> int:
        """Walking state 601, follows :meth:`Move`. From FixStand or another walking state."""
        return await self.__fsm(H2_FSM_HYBRID_WALK)

    async def PhaseWalk(self) -> int:
        """Walking state 703, follows :meth:`Move`; arm gestures run here."""
        return await self.__fsm(H2_FSM_PHASE_WALK)

    async def WalkNew(self) -> int:
        """Walking state 701, follows the remote sticks only (``rt/wirelesscontroller``)."""
        return await self.__fsm(H2_FSM_WALK_NEW)

    async def LieDown(self) -> int:
        """Lie down on the floor from a walking state (803); ends in Passive (1)."""
        return await self.__fsm(H2_FSM_LIE_DOWN)

    async def GetUp(self) -> int:
        """Get up from lying face up or face down (802), from Passive; the robot then
        walks in HybridWalk (601)."""
        return await self.__fsm(H2_FSM_GET_UP)

    async def StopMove(self) -> int:
        return await self.__velocity(0.0, 0.0, 0.0, 1.0)

    async def Move(self, vx: float, vy: float, vyaw: float, continous_move: bool = False) -> int:
        """Walk for 1 s, or until changed with ``continous_move=True``."""
        return await self.__velocity(vx, vy, vyaw, LOCO_CONTINUOUS_DURATION if continous_move else 1.0)

    async def ShakeHand(self, stage: int = -1) -> int:
        """Stage 0 raises the right hand for a handshake and holds it (task 2); stage 1
        lowers it again (task 3 plus an arm release). Without a stage the two alternate.
        In PhaseWalk (703)."""
        if stage == -1:
            stage = 1 if not self.first_shake_hand_stage_ else 0
        if stage == 0:
            self.first_shake_hand_stage_ = False
            return await self.__task(2)
        self.first_shake_hand_stage_ = True
        code = await self.__task(3)
        return code or await self.__arm_release()

LocoClient = make_blocking(AsyncLocoClient, doc="H2 motion control (``sport``).")
