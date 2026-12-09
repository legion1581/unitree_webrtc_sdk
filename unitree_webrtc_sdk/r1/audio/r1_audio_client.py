import itertools
from typing import Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from ...rpc.internal import register_error_descriptions
from .r1_audio_api import *

register_error_descriptions({AUDIO_ERR_FAILED: "Request rejected (bad value, busy or failed)"})


class AsyncAudioClient(Client):
    """Speech, volume, voice assistant settings and head LED (``voice``).
    Async twin of :class:`AudioClient`."""

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(AUDIO_SERVICE_NAME, connection)
        self.__tts_index = itertools.count(1)

    def Init(self):
        self._SetApiVerson(AUDIO_API_VERSION)
        for api in (ROBOT_API_ID_AUDIO_TTS, ROBOT_API_ID_AUDIO_STOP_PLAY, ROBOT_API_ID_AUDIO_GET_VOLUME,
                    ROBOT_API_ID_AUDIO_SET_VOLUME, ROBOT_API_ID_AUDIO_SET_RGB_LED,
                    ROBOT_API_ID_AUDIO_GET_VUI_MODE, ROBOT_API_ID_AUDIO_SET_VUI_MODE,
                    ROBOT_API_ID_AUDIO_PLAY_WAV_FILE, ROBOT_API_ID_AUDIO_GET_WAKEUP_NAME,
                    ROBOT_API_ID_AUDIO_SET_WAKEUP_NAME, ROBOT_API_ID_AUDIO_GET_ASR_ENABLE,
                    ROBOT_API_ID_AUDIO_SET_ASR_ENABLE, ROBOT_API_ID_AUDIO_GET_OFFLINE_VOICE_ENABLE,
                    ROBOT_API_ID_AUDIO_SET_OFFLINE_VOICE_ENABLE):
            self._RegistApi(api, 0)

    # 1001
    async def TtsMaker(self, text: str, speaker_id: int = TTS_SPEAKER_ENGLISH) -> int:
        """Speak ``text`` (offline TTS). ``speaker_id`` 0 = Chinese, 1 = English.
        Returns as soon as the text is queued."""
        return await self._CallCode(ROBOT_API_ID_AUDIO_TTS,
                                    {"index": next(self.__tts_index), "speaker_id": int(speaker_id), "text": text})

    # 1004
    async def PlayStop(self, app_name: str = "") -> int:
        """Stop whatever is playing."""
        return await self._CallCode(ROBOT_API_ID_AUDIO_STOP_PLAY, {"app_name": app_name})

    # 1005
    async def GetVolume(self) -> Tuple[int, Optional[dict]]:
        """``{"volume": 0..100}``"""
        return await self._CallJson(ROBOT_API_ID_AUDIO_GET_VOLUME)

    # 1006
    async def SetVolume(self, volume: int) -> int:
        """Speaker volume 0..100 (kept across reboots)."""
        return await self._CallCode(ROBOT_API_ID_AUDIO_SET_VOLUME, {"volume": int(volume)})

    # 1010
    async def LedControl(self, R: int, G: int, B: int) -> int:
        """Head LED colour, 0..255 per channel. Leave >= 200 ms between calls."""
        return await self._CallCode(ROBOT_API_ID_AUDIO_SET_RGB_LED, {"R": int(R), "G": int(G), "B": int(B)})

    # 1009 (extension)
    async def PlayWavFile(self, path: str) -> int:
        """Play a mono WAV file stored on the robot (absolute path)."""
        return await self._CallCode(ROBOT_API_ID_AUDIO_PLAY_WAV_FILE, {"path": path})

    # 1007 (extension)
    async def GetVuiMode(self) -> Tuple[int, Optional[int]]:
        """Voice assistant mode: ``VUI_MODE_WAKE_WORD`` / ``_PUSH_TO_TALK`` / ``_OFF``."""
        return await self._CallField(ROBOT_API_ID_AUDIO_GET_VUI_MODE, "mode")

    # 1008 (extension)
    async def SetVuiMode(self, mode: int) -> int:
        """Change the voice assistant mode (plays a short prompt, kept across reboots)."""
        return await self._CallCode(ROBOT_API_ID_AUDIO_SET_VUI_MODE, {"mode": int(mode)})

    # 1011 (extension)
    async def GetWakeupName(self) -> Tuple[int, Optional[dict]]:
        """``{"cn_name": str, "en_name": str}``"""
        return await self._CallJson(ROBOT_API_ID_AUDIO_GET_WAKEUP_NAME)

    # 1012 (extension)
    async def SetWakeupName(self, cn_name: Optional[str] = None, en_name: Optional[str] = None) -> int:
        p = {}
        if cn_name is not None:
            p["cn_name"] = cn_name
        if en_name is not None:
            p["en_name"] = en_name
        return await self._CallCode(ROBOT_API_ID_AUDIO_SET_WAKEUP_NAME, p)

    # 1013 (extension)
    async def GetAsrEnable(self) -> Tuple[int, Optional[int]]:
        return await self._CallField(ROBOT_API_ID_AUDIO_GET_ASR_ENABLE, "enable")

    # 1014 (extension)
    async def SetAsrEnable(self, enable: int) -> int:
        """Speech recognition on (1) / off (0) until the next reboot."""
        return await self._CallCode(ROBOT_API_ID_AUDIO_SET_ASR_ENABLE, {"enable": int(enable)})

    # 1015 (extension)
    async def GetOfflineVoiceEnable(self) -> Tuple[int, Optional[int]]:
        return await self._CallField(ROBOT_API_ID_AUDIO_GET_OFFLINE_VOICE_ENABLE, "enable")

    # 1016 (extension)
    async def SetOfflineVoiceEnable(self, enable: int) -> int:
        """Offline voice commands on (1) / off (0), kept across reboots."""
        return await self._CallCode(ROBOT_API_ID_AUDIO_SET_OFFLINE_VOICE_ENABLE, {"enable": int(enable)})


AudioClient = make_blocking(AsyncAudioClient, doc="Speech, volume, voice assistant settings and head LED (``voice``).")

# VUI (voice user interface) names for the same client: this is the robot's voice user interface service.
AsyncVuiClient = AsyncAudioClient
VuiClient = AudioClient
