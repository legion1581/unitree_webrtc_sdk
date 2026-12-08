import json
from typing import Any, List, Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from ...rpc.internal import register_error_descriptions
from .gpt_api import *

register_error_descriptions({GPT_ERR_FAILED: "Request rejected"})


class AsyncGptClient(Client):
    """Voice assistant: questions, persona, knowledge base and voices (``gpt``).
    Async twin of :class:`GptClient`.

    Answers stream on ``rt/gptflowfeedback``. Getters return ``(code, data)``;
    a request the assistant refuses returns ``GPT_ERR_FAILED``.
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(GPT_SERVICE_NAME, connection)

    def Init(self):
        for name, value in globals().items():
            if name.startswith("GPT_API_ID_"):
                self._RegistApi(value, 0)

    async def __request(self, api_id: int, parameter: Any = None) -> Tuple[int, Any]:
        code, data = await self._CallJson(api_id, {} if parameter is None else parameter)
        if code != 0:
            return code, None
        if isinstance(data, dict) and "status" in data:
            if data["status"] != "success":
                return GPT_ERR_FAILED, data.get("desc")
            return 0, data.get("data")
        return 0, data

    # 1001
    async def Ask(self, text: str) -> int:
        """Ask a question as if spoken; the answer streams on ``rt/gptflowfeedback``."""
        code, _ = await self.__request(GPT_API_ID_AUDIO_REQUEST, {"content": text})
        return code

    # 1001 + repeat_speaker
    async def Say(self, text: str) -> int:
        """Speak ``text`` word for word in the assistant's voice (no question to the
        assistant); the text is echoed on ``rt/gptflowfeedback``."""
        code, _ = await self.__request(GPT_API_ID_AUDIO_REQUEST, {"content": text, "repeat_speaker": 1})
        return code

    # 1026
    async def AskText(self, text: str) -> Tuple[int, Any]:
        """Ask a typed question; the answer streams on ``rt/gptflowfeedback``."""
        return await self.__request(GPT_API_ID_TEXT_QUESTION, {"content": text})

    # 1014
    async def GetRole(self) -> Tuple[int, Optional[str]]:
        """Assistant persona name."""
        code, data = await self.__request(GPT_API_ID_ROLE_GET)
        return code, data.get("name") if code == 0 and isinstance(data, dict) else None

    # 1013
    async def SetRole(self, name: str) -> int:
        code, _ = await self.__request(GPT_API_ID_ROLE_SET, {"name": name})
        return code

    # 1015
    async def SetGesture(self, enable: int) -> int:
        """Gestures while talking on (1) / off (0)."""
        code, _ = await self.__request(GPT_API_ID_GESTURE_SET, {"enable": int(enable)})
        return code

    # 1011
    async def GetAutoNav(self) -> Tuple[int, Optional[dict]]:
        """``{"enable": int, "auto_nav_interval": int}``"""
        return await self.__request(GPT_API_ID_AUTO_NAV_SWITCH_GET)

    # 1012
    async def SetAutoNav(self, enable: int, auto_nav_interval: Optional[int] = None) -> int:
        p = {"enable": int(enable)}
        if auto_nav_interval is not None:
            p["auto_nav_interval"] = int(auto_nav_interval)
        code, _ = await self.__request(GPT_API_ID_AUTO_NAV_SWITCH_UPDATE, p)
        return code

    # 1009
    async def GetLlmApi(self) -> Tuple[int, Optional[dict]]:
        """Custom LLM endpoint: ``{"enable", "websocket", "token", "api"}``."""
        return await self.__request(GPT_API_ID_GET_LLM_API)

    # 1010
    async def UpdateLlmApi(self, **fields) -> int:
        """Update some of ``enable``, ``websocket``, ``token``, ``api``."""
        code, _ = await self.__request(GPT_API_ID_UPDATE_LLM_API, fields)
        return code

    # 1005
    async def GetKnowledgeTemplate(self) -> Tuple[int, Any]:
        return await self.__request(GPT_API_ID_GET_KNOWLEDGE_TEMP)

    # 1007
    async def GetKnowledge(self) -> Tuple[int, Optional[list]]:
        """``[{"uid", "content"}, ...]``"""
        return await self.__request(GPT_API_ID_GET_KNOWLEDGE)

    # 1006
    async def UploadKnowledge(self, uid: str, content: str) -> int:
        """Add or replace a knowledge document (markdown text)."""
        code, _ = await self.__request(GPT_API_ID_UPLOAD_KNOWLEDGE, [{"uid": uid, "content": content}])
        return code

    # 1008
    async def DeleteKnowledge(self, uid: str) -> int:
        code, _ = await self.__request(GPT_API_ID_DELETE_KNOWLEDGE, [{"uid": uid}])
        return code

    # 1003
    async def QueryExhibition(self) -> Tuple[int, Any]:
        return await self.__request(GPT_API_ID_QUERY_EXHIBITION)

    # 1002
    async def AddExhibition(self, items: List[dict]) -> int:
        """Add or update exhibition entries (each with an ``id``)."""
        code, _ = await self.__request(GPT_API_ID_ADD_EXHIBITION, items)
        return code

    # 1004
    async def DeleteExhibition(self, ids: List[Any]) -> int:
        code, _ = await self.__request(GPT_API_ID_DELETE_EXHIBITION, [{"id": i} for i in ids])
        return code

    # 1022
    async def GetTuneList(self) -> Tuple[int, Optional[list]]:
        """Available assistant voices: ``[{"speaker_id", "name", "en_name", ...}]``."""
        return await self.__request(GPT_API_ID_GET_TUNE_LIST)

    # 1024
    async def GetTune(self) -> Tuple[int, Optional[str]]:
        """Selected voice ``speaker_id``."""
        code, data = await self.__request(GPT_API_ID_GET_TUNE_RESULT)
        return code, data.get("speaker_id") if code == 0 and isinstance(data, dict) else None

    # 1023
    async def SetTune(self, speaker_id: str) -> int:
        code, _ = await self.__request(GPT_API_ID_SAVE_SELECT_TUNE, {"speaker_id": speaker_id})
        return code


    # 1027
    async def SaveGuideConfig(self, waypoints: List[dict], role_define: Optional[str] = None) -> int:
        """Replace the tour-guide stops (each a dict with an ``id``, as in
        :meth:`AddExhibition`) and, optionally, the guide persona text."""
        p: dict = {"waypoints": list(waypoints)}
        if role_define is not None:
            p["role_define"] = role_define
        code, _ = await self.__request(GPT_API_ID_SAVE_GUIDE_CONFIG, p)
        return code

    # 1028
    async def NavigateTo(self, target_id: int) -> int:
        """Walk to a tour-guide stop on the robot's map. Moves the robot; needs a map
        and running navigation."""
        code, _ = await self.__request(GPT_API_ID_NAVIGATION_CONTROL, {"cmd": "navigate_to", "data": int(target_id)})
        return code

    async def PauseNavigation(self) -> int:
        code, _ = await self.__request(GPT_API_ID_NAVIGATION_CONTROL, {"cmd": "pause"})
        return code

    async def ResumeNavigation(self) -> int:
        code, _ = await self.__request(GPT_API_ID_NAVIGATION_CONTROL, {"cmd": "resume"})
        return code

    async def StopNavigation(self) -> int:
        code, _ = await self.__request(GPT_API_ID_NAVIGATION_CONTROL, {"cmd": "stop"})
        return code


GptClient = make_blocking(AsyncGptClient, doc="Voice assistant (``gpt``).")
