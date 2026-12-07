from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking

ROBOT_TYPE_SERVICE_NAME = "robot_type_service"
ROBOT_TYPE_API_VERSION = "1.0.0"
ROBOT_TYPE_API_ID_GET_ROBOT_TYPE = 1001
ROBOT_TYPE_API_ID_GET_PERIPHERAL_VERSION = 1003


class AsyncRobotTypeClient(Client):
    """Robot body variant (``robot_type_service``). Async twin of :class:`RobotTypeClient`.
    Read-only: the setters of this service rewrite the motor configuration and are not exposed."""

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(ROBOT_TYPE_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(ROBOT_TYPE_API_VERSION)
        self._RegistApi(ROBOT_TYPE_API_ID_GET_ROBOT_TYPE, 0)
        self._RegistApi(ROBOT_TYPE_API_ID_GET_PERIPHERAL_VERSION, 0)

    # 1001
    async def GetRobotType(self) -> Tuple[int, Optional[str]]:
        """Body variant id as a string (``"1"`` = full joint set)."""
        return await self._CallField(ROBOT_TYPE_API_ID_GET_ROBOT_TYPE, "robot_type", {"version": ""})

    # 1003
    async def GetPeripheralVersion(self) -> Tuple[int, Optional[str]]:
        """Peripheral / edition string stored on the robot (empty when unset)."""
        code, data = await self._CallJson(ROBOT_TYPE_API_ID_GET_PERIPHERAL_VERSION, {"version": ""})
        if code != 0 or not isinstance(data, dict):
            return code, None
        return (data.get("result") or 0), data.get("message")


RobotTypeClient = make_blocking(AsyncRobotTypeClient, doc="Robot body variant (``robot_type_service``).")
