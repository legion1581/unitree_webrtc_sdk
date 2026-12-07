import json
from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from ...rpc.internal import register_error_descriptions
from .vui_api import *

register_error_descriptions({VUI_ERR_FAILED: "Request rejected (vui: bad value, busy or not acknowledged)"})


class AsyncVuiClient(Client):
    """Voice module, speaker volume, head light and LED (``vui``). Async twin of :class:`VuiClient`."""

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(VUI_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(VUI_API_VERSION)
        for api in (VUI_API_ID_SETSWITCH, VUI_API_ID_GETSWITCH, VUI_API_ID_SETVOLUME, VUI_API_ID_GETVOLUME,
                    VUI_API_ID_SETBRIGHTNESS, VUI_API_ID_GETBRIGHTNESS, VUI_API_ID_SETLED, VUI_API_ID_QUITLED,
                    VUI_API_ID_GETGPSSWITCH, VUI_API_ID_SETGPSSWITCH):
            self._RegistApi(api, 0)

    # 1001
    async def SetSwitch(self, enable: int) -> int:
        """Voice module power: 1 on, 0 off."""
        return await self._CallCode(VUI_API_ID_SETSWITCH, {"enable": int(enable)})

    # 1002
    async def GetSwitch(self) -> Tuple[int, Optional[int]]:
        return await self._CallField(VUI_API_ID_GETSWITCH, "enable")

    # 1003
    async def SetVolume(self, level: int) -> int:
        """Speaker volume 0..10."""
        return await self._CallCode(VUI_API_ID_SETVOLUME, {"volume": int(level)})

    # 1004
    async def GetVolume(self) -> Tuple[int, Optional[int]]:
        return await self._CallField(VUI_API_ID_GETVOLUME, "volume")

    # 1005
    async def SetBrightness(self, level: int) -> int:
        """Head light brightness 0..10 (the reply waits for the MCU, up to 1 s)."""
        return await self._CallCode(VUI_API_ID_SETBRIGHTNESS, {"brightness": int(level)})

    # 1006
    async def GetBrightness(self) -> Tuple[int, Optional[int]]:
        return await self._CallField(VUI_API_ID_GETBRIGHTNESS, "brightness")

    # 1007 (extension)
    async def SetLed(self, color: str, time: int = 5, flash_cycle: Optional[int] = None) -> int:
        """Light the body LED.

        Args:
            color: one of :data:`VUI_LED_COLORS`.
            time: duration in seconds.
            flash_cycle: blink period in ms (500 .. time*1000); omit for a solid light.
        """
        p = {"color": str(color), "time": int(time)}
        if flash_cycle is not None:
            p["flash_cycle"] = int(flash_cycle)
        return await self._CallCode(VUI_API_ID_SETLED, p)

    # 1008 (extension) -- the robot never replies, so this is fire-and-forget
    def QuitLed(self) -> int:
        """Stop the effect started by :meth:`SetLed`."""
        return self._CallNoReply(VUI_API_ID_QUITLED, "{}")

    # 1010 (extension)
    async def GetGpsSwitch(self) -> Tuple[int, Optional[int]]:
        return await self._CallField(VUI_API_ID_GETGPSSWITCH, "enable")

    # 1011 (extension)
    async def SetGpsSwitch(self, enable: int) -> int:
        return await self._CallCode(VUI_API_ID_SETGPSSWITCH, {"enable": int(enable)})


VuiClient = make_blocking(AsyncVuiClient, doc="Voice module, volume, head light and LED (``vui``), as in unitree_sdk2py.")
