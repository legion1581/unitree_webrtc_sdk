from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from .utrack_api import *


class AsyncUtrackClient(Client):
    """UWB follow mode (``uwbswitch``), as the C++ ``UtrackClient``."""

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(UTRACK_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(UTRACK_API_VERSION)
        for api in (UTRACK_API_ID_SWITCH_SET, UTRACK_API_ID_SWITCH_GET, UTRACK_API_ID_IS_TRACKING):
            self._RegistApi(api, 0)

    # 1001
    async def SwitchSet(self, enable: bool) -> int:
        return await self._CallCode(UTRACK_API_ID_SWITCH_SET, {"enable": int(bool(enable))})

    # 1002
    async def SwitchGet(self) -> Tuple[int, Optional[bool]]:
        code, v = await self._CallField(UTRACK_API_ID_SWITCH_GET, "enable")
        return code, None if v is None else bool(v)

    # 1003
    async def IsTracking(self) -> Tuple[int, Optional[bool]]:
        code, v = await self._CallField(UTRACK_API_ID_IS_TRACKING, "enable")
        return code, None if v is None else bool(v)


UtrackClient = make_blocking(AsyncUtrackClient, doc="UWB follow mode (``uwbswitch``).")
