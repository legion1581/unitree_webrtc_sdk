from typing import Optional

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking

GPT_SERVICE_NAME = "gpt"
GPT_API_ID_ASK = 1001          # the robot ignores the id and always answers as 1001
GPT_FEEDBACK_TOPIC = "rt/gptflowfeedback"


class AsyncGptClient(Client):
    """Cloud voice assistant (``gpt``, chat_go; Pro/EDU with a cloud account).

    :meth:`Ask` only queues the question (reply ``"ack"``); the streamed answer
    and TTS state arrive on ``rt/gptflowfeedback``.
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(GPT_SERVICE_NAME, connection)

    def Init(self):
        self._RegistApi(GPT_API_ID_ASK, 0)

    async def Ask(self, text: str) -> int:
        code, _ = await self._Call(GPT_API_ID_ASK, text)   # raw text, not JSON
        return code


GptClient = make_blocking(AsyncGptClient, doc="Cloud voice assistant (``gpt``).")
