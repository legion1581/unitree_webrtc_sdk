"""As2 speaker volume, searchlight and LED (``vui``).

The same requests as on Go2 for volume, brightness and the LED; As2 has no voice
module switch or GPS switch in this service (speech and the voice assistant are in
:mod:`unitree_webrtc_sdk.as2.audio.audio_client`).
"""
from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...go2.vui.vui_api import *  # noqa: F401,F403
from ...go2.vui.vui_api import (VUI_ERR_FAILED, VUI_API_ID_GETBRIGHTNESS, VUI_API_ID_GETVOLUME, VUI_API_ID_QUITLED,
                                VUI_API_ID_SETBRIGHTNESS, VUI_API_ID_SETLED, VUI_API_ID_SETVOLUME,
                                VUI_API_VERSION, VUI_SERVICE_NAME)
from ...go2.vui import vui_client as _go2  # noqa: F401  (registers the error descriptions)
from ...rpc.client import Client, make_blocking


class AsyncVuiClient(Client):
    """Speaker volume, searchlight brightness and LED (``vui``). Async twin of :class:`VuiClient`."""

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(VUI_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(VUI_API_VERSION)
        for api in (VUI_API_ID_SETVOLUME, VUI_API_ID_GETVOLUME, VUI_API_ID_SETBRIGHTNESS,
                    VUI_API_ID_GETBRIGHTNESS, VUI_API_ID_SETLED, VUI_API_ID_QUITLED):
            self._RegistApi(api, 0)

    # 1003
    async def SetVolume(self, level: int) -> int:
        """Speaker volume 0..10 (the ``voice`` volume / 10). Out of range returns 100 without sending:
        the robot answers 100 for such values but still applies them."""
        if not 0 <= int(level) <= 10:
            return VUI_ERR_FAILED
        return await self._CallCode(VUI_API_ID_SETVOLUME, {"volume": int(level)})

    # 1004
    async def GetVolume(self) -> Tuple[int, Optional[int]]:
        return await self._CallField(VUI_API_ID_GETVOLUME, "volume")

    # 1005
    async def SetBrightness(self, level: int) -> int:
        """Searchlight brightness 0..10 (0 = off). Out of range returns 100 without sending."""
        if not 0 <= int(level) <= 10:
            return VUI_ERR_FAILED
        return await self._CallCode(VUI_API_ID_SETBRIGHTNESS, {"brightness": int(level)})

    # 1006
    async def GetBrightness(self) -> Tuple[int, Optional[int]]:
        return await self._CallField(VUI_API_ID_GETBRIGHTNESS, "brightness")

    # 1007
    async def SetLed(self, color: str, time: int = 5, flash_cycle: Optional[int] = None) -> int:
        """Light the LED.

        Args:
            color: one of :data:`VUI_LED_COLORS`.
            time: duration in seconds.
            flash_cycle: blink period in ms (500 .. time*1000); omit for a solid light.
        """
        p = {"color": str(color), "time": int(time)}
        if flash_cycle is not None:
            p["flash_cycle"] = int(flash_cycle)
        return await self._CallCode(VUI_API_ID_SETLED, p)

    # 1008 -- the robot never replies, so this is fire-and-forget
    def QuitLed(self) -> int:
        """Stop the effect started by :meth:`SetLed`."""
        return self._CallNoReply(VUI_API_ID_QUITLED, "{}")


VuiClient = make_blocking(AsyncVuiClient, doc="Speaker volume, searchlight and LED (``vui``).")
