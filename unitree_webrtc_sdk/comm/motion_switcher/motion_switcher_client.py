import json
from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from ...rpc.internal import register_error_descriptions
from .motion_switcher_api import *

register_error_descriptions({
    MOTION_SWITCHER_ERR_NAME_EMPTY: "Mode name is empty (motion_switcher)",
    MOTION_SWITCHER_ERR_BUSY: "Switcher busy, retry later (motion_switcher)",
    MOTION_SWITCHER_ERR_EVENT: "Event error (motion_switcher)",
    MOTION_SWITCHER_ERR_NAME_INVALID: "Mode name/alias not available on this robot (motion_switcher)",
    MOTION_SWITCHER_ERR_CHECK: "Check command failed (motion_switcher)",
    MOTION_SWITCHER_ERR_SELECT: "Select command failed (motion_switcher)",
    MOTION_SWITCHER_ERR_RELEASE: "Release command failed (motion_switcher)",
})


class AsyncMotionSwitcherClient(Client):
    """Select the locomotion stack (``motion_switcher``). Async twin of :class:`MotionSwitcherClient`.

    Go2 1.1.15 has a single mode, ``"mcf"``; older firmware also had ``"normal"`` and ``"ai"``.
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(MOTION_SWITCHER_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(MOTION_SWITCHER_API_VERSION)
        for api in range(MOTION_SWITCHER_API_ID_CHECK_MODE, MOTION_SWITCHER_API_ID_GET_DEFAULT_MODE + 1):
            self._RegistApi(api, 0)

    # 1001
    async def CheckMode(self) -> Tuple[int, Optional[dict]]:
        """Returns ``(code, {"name": active_mode_or_"", "form": "0"})``."""
        return await self._CallJson(MOTION_SWITCHER_API_ID_CHECK_MODE)

    # 1002
    async def SelectMode(self, nameOrAlias: str):
        code = await self._CallCode(MOTION_SWITCHER_API_ID_SELECT_MODE, {"name": nameOrAlias})
        return code, None

    # 1003
    async def ReleaseMode(self, simple: bool = True):
        """Stop the active mode. ``simple=False`` also drives the joints to the
        zero pose (calibration posture) -- only with the robot hung up."""
        code = await self._CallCode(MOTION_SWITCHER_API_ID_RELEASE_MODE, {"simple": bool(simple)})
        return code, None

    # 1004
    async def SetSilent(self, silent: bool) -> int:
        """True: do not stand up automatically at boot."""
        return await self._CallCode(MOTION_SWITCHER_API_ID_SET_SILENT, {"silent": bool(silent)})

    # 1005
    async def GetSilent(self) -> Tuple[int, Optional[bool]]:
        return await self._CallField(MOTION_SWITCHER_API_ID_GET_SILENT, "silent")

    # 1006 (extension)
    async def SetDefaultMode(self, name: str) -> int:
        """Mode started at boot (persisted)."""
        return await self._CallCode(MOTION_SWITCHER_API_ID_SET_DEFAULT_MODE, {"name": name})

    # 1007 (extension)
    async def GetDefaultMode(self) -> Tuple[int, Optional[dict]]:
        """Returns ``(code, {"name": ..., "form": ...})``."""
        return await self._CallJson(MOTION_SWITCHER_API_ID_GET_DEFAULT_MODE)


MotionSwitcherClient = make_blocking(AsyncMotionSwitcherClient,
                                     doc="Select the locomotion stack (``motion_switcher``), as in unitree_sdk2py.")
