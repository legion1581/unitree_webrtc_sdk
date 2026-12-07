import json
from dataclasses import dataclass
from typing import List, Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from ...rpc.internal import register_error_descriptions
from .robot_state_api import *

register_error_descriptions({
    ROBOT_STATE_ERR_SERVICE_SWITCH: "Service switch failed (robot_state)",
    ROBOT_STATE_ERR_SERVICE_PROTECTED: "Service is protected and cannot be switched (robot_state)",
})


@dataclass
class ServiceState:
    name: str = None
    status: int = None   # 0 = running, 1 = stopped
    protect: bool = None


class AsyncRobotStateClient(Client):
    """Service supervisor (``robot_state``). Async twin of :class:`RobotStateClient`."""

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(ROBOT_STATE_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(ROBOT_STATE_API_VERSION)
        self._RegistApi(ROBOT_STATE_API_ID_SERVICE_SWITCH, 0)
        self._RegistApi(ROBOT_STATE_API_ID_REPORT_FREQ, 0)
        self._RegistApi(ROBOT_STATE_API_ID_SERVICE_LIST, 0)

    # 1003
    async def ServiceList(self) -> Tuple[int, Optional[List[ServiceState]]]:
        code, data = await self._Call(ROBOT_STATE_API_ID_SERVICE_LIST, "{}")
        if code != 0:
            return code, None
        return code, [ServiceState(t["name"], t["status"], bool(t["protect"])) for t in json.loads(data)]

    # 1001
    async def ServiceSwitch(self, name: str, switch: bool) -> int:
        code, data = await self._Call(ROBOT_STATE_API_ID_SERVICE_SWITCH,
                                      json.dumps({"name": name, "switch": int(switch)}))
        if code != 0:
            return code
        status = json.loads(data)["status"]
        if status == 5:
            return ROBOT_STATE_ERR_SERVICE_PROTECTED
        if status not in (0, 1):
            return ROBOT_STATE_ERR_SERVICE_SWITCH
        return code

    # 1002
    async def SetReportFreq(self, interval: int, duration: int) -> int:
        """Publish the service list on ``rt/servicestate`` every ``interval`` s for ``duration`` s."""
        return await self._CallCode(ROBOT_STATE_API_ID_REPORT_FREQ, {"interval": interval, "duration": duration})


RobotStateClient = make_blocking(AsyncRobotStateClient, doc="Service supervisor (``robot_state``), as in unitree_sdk2py.")
