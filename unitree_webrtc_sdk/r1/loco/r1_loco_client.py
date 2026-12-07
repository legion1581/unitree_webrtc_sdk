import json
from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from ...rpc.internal import register_error_descriptions
from .r1_loco_api import *

register_error_descriptions({
    LOCO_ERR_TRANSITION_NOT_ALLOWED: "FSM change not allowed from the current state (R1 loco)",
    LOCO_ERR_TRANSITION_BLOCKED: "FSM change blocked from the current state (R1 loco)",
    LOCO_ERR_UNKNOWN_FSM_ID: "Unknown FSM id (R1 loco)",
    LOCO_ERR_STATE_NOT_AVAILABLE: "Locomotion state not available (R1 loco)",
    LOCO_ERR_INVALID_FSM_ID: "Invalid FSM id (R1 loco)",
    LOCO_ERR_INVALID_TASK_ID: "Invalid task id (R1 loco)",
    LOCO_ERR_FSM_ID_HIDDEN: "The current state does not report its FSM id; read rt/sportmodestate (R1 loco)",
})


class AsyncLocoClient(Client):
    """R1 motion control (``sport``). Async twin of :class:`LocoClient`.

    Every mode change is a :meth:`SetFsmId`; the helpers (:meth:`Damp`,
    :meth:`Stance`, :meth:`Start`, ...) are shortcuts for the common ids.
    Typical sequence: ``Damp()`` -> ``Stance()`` -> ``Start()`` -> ``Move(...)``.
    Upper-body gestures are in :class:`~unitree_webrtc_sdk.r1.arm.r1_arm_action_client.R1ArmActionClient`.
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(LOCO_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(LOCO_API_VERSION)
        self._RegistApi(ROBOT_API_ID_LOCO_GET_FSM_ID, 0)
        self._RegistApi(ROBOT_API_ID_LOCO_SET_FSM_ID, 0)
        self._RegistApi(ROBOT_API_ID_LOCO_SET_VELOCITY, 0)

    # 7001
    async def GetFsmId(self) -> Tuple[int, Optional[int]]:
        """Current FSM id. Transitional states (Keep, MoveTo, SitDown, ...) answer
        7304; :class:`~unitree_webrtc_sdk.r1.loco.r1_loco_state.LocoStateMonitor`
        reports the others (SitDown pauses the topic)."""
        return await self._CallField(ROBOT_API_ID_LOCO_GET_FSM_ID, "data")

    # helpers: private, so the blocking twin's overrides never run inside a coroutine
    async def __fsm(self, fsm_id: int) -> int:
        return await self._CallCode(ROBOT_API_ID_LOCO_SET_FSM_ID, {"data": int(fsm_id)})

    async def __velocity(self, vx: float, vy: float, omega: float, duration: float) -> int:
        code = await self._CallCode(ROBOT_API_ID_LOCO_SET_VELOCITY,
                                    {"velocity": [float(vx), float(vy), float(omega)], "duration": float(duration)})
        return 0 if code == LOCO_VELOCITY_ACCEPTED else code

    # 7101
    async def SetFsmId(self, fsm_id: int) -> int:
        """Switch state (``R1_FSM_*``). 1001 = not reachable from the current state."""
        return await self.__fsm(fsm_id)

    # 7105
    async def SetVelocity(self, vx: float, vy: float, omega: float, duration: float = 1.0) -> int:
        """Velocity command held for ``duration`` seconds, then back to standing.

        ``vx`` forward and ``vy`` left in m/s, ``omega`` yaw rate in rad/s (positive = left). Acts
        in the walking states (``R1_LOCOMOTION_FSM_IDS``), elsewhere it is
        ignored; the robot clamps the values to its limits. A new command
        replaces the previous one.
        """
        return await self.__velocity(vx, vy, omega, duration)

    async def Move(self, vx: float, vy: float, vyaw: float, continous_move: bool = False) -> int:
        """Walk for 1 s, or until changed with ``continous_move=True``."""
        return await self.__velocity(vx, vy, vyaw, LOCO_CONTINUOUS_DURATION if continous_move else 1.0)

    async def StopMove(self) -> int:
        return await self.__velocity(0.0, 0.0, 0.0, 1.0)

    async def ZeroTorque(self) -> int:
        """All joints passive (no balance: only with the robot supported or lying)."""
        return await self.__fsm(R1_FSM_ZERO_TORQUE)

    async def Damp(self) -> int:
        """Damping: joints soft, the robot sinks if standing (no balance). Reachable from every state."""
        return await self.__fsm(R1_FSM_DAMP)

    async def Stance(self) -> int:
        """Locked stand (FSM 4) without balance control: the start point for
        Start(), the dances and SitDown. Let the robot stand on its own only in
        Start() or a dance."""
        return await self.__fsm(R1_FSM_STANCE)

    async def StandUp(self) -> int:
        """Same as :meth:`Stance`."""
        return await self.__fsm(R1_FSM_STANCE)

    async def Start(self) -> int:
        """Balance controller for walking and running (from Stance)."""
        return await self.__fsm(R1_FSM_LOCOMOTION)

    async def Lie2StandUp(self) -> int:
        """Get up from lying face up or face down: Stance() first, then this (from Damp: 1001).
        Ends in walking (811) by itself."""
        return await self.__fsm(R1_FSM_LIE_TO_STAND)

    async def StandUp2Lie(self) -> int:
        """Lie down on the back (from walking); ends in Damp."""
        return await self.__fsm(R1_FSM_STAND_TO_LIE)

    async def SitDown(self) -> int:
        """Sit down on a chair placed behind the robot, from Stance (from walking: 1001).
        Start() stands the robot up from the chair into walking.
        While sitting, rt/sportmodestate sends no frames and GetFsmId answers 7304."""
        return await self.__fsm(R1_FSM_SIT_DOWN)

    async def Dance(self, fsm_id: int) -> int:
        """Start a dance (``R1_DANCES``) from Stance."""
        return await self.__fsm(fsm_id)


LocoClient = make_blocking(AsyncLocoClient, doc="R1 motion control (``sport``).")
