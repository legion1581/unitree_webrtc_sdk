"""Play local audio files on the R1 speaker through the audio hub.

R1 plays your own audio from its audio library (``audiohub``): the file is
converted to a 16 kHz mono WAV, uploaded, played, and removed again.
:class:`AudioPlayer` does all of that in one call::

    from unitree_webrtc_sdk.r1.audiohub.audio_player import AudioPlayer

    player = AudioPlayer()
    player.Play("greeting.mp3")        # returns when the robot has finished playing

Files must be at most 10 MB as WAV and 3 minutes long.
"""

import asyncio
import hashlib
import io
import json
import wave
from typing import Optional

from ...core import runtime
from ...core.channel import ChannelSubscriber, resolve_connection
from ...core.connection import RobotConnection
from ..audio.r1_audio_api import AUDIO_PLAY_STATE_TOPIC
from .audiohub_api import AUDIOHUB_MAX_DURATION, AUDIOHUB_MAX_FILE_SIZE
from .audiohub_client import AsyncAudioHubClient, load_mono_wav

PLAY_START_TIMEOUT = 10.0   # seconds to wait for the robot to start playing


def wav_duration(wav: bytes) -> float:
    """Length of WAV bytes in seconds."""
    with wave.open(io.BytesIO(wav)) as w:
        return w.getnframes() / float(w.getframerate())


class AudioPlayer:
    """Play local files (wav, mp3, ... ) on the R1 speaker, one after another.

    Args:
        connection: robot (default: ``ChannelFactoryInitialize``).
        keep: keep uploaded files in the robot's audio library (they then show up
            in the app's player list and are not uploaded again). Default: remove
            each file after it has played.
    """

    def __init__(self, connection: Optional[RobotConnection] = None, keep: bool = False):
        self.__conn = resolve_connection(connection)
        self.__keep = keep
        self.__hub = AsyncAudioHubClient(self.__conn)
        self.__hub.Init()
        self.__sub: Optional[ChannelSubscriber] = None
        self.__state: Optional[asyncio.Queue] = None
        self.__lock: Optional[asyncio.Lock] = None

    async def play_async(self, path, name: Optional[str] = None) -> int:
        """Convert, upload and play ``path`` (path or bytes); return when playback ends.

        Returns 0, or the audio hub's error code. Raises ``ValueError`` when the
        audio is longer than 3 minutes or larger than 10 MB as 16 kHz mono WAV.
        """
        return await runtime.run_on(self.__conn.loop, self.__play(path, name))

    def Play(self, path, name: Optional[str] = None) -> int:
        """Blocking :meth:`play_async`."""
        return runtime.call_blocking(self.__conn.loop, self.__play(path, name))

    async def stop_async(self) -> int:
        """Stop the current playback."""
        return await runtime.run_on(self.__conn.loop, self.__hub.Stop())

    def Stop(self) -> int:
        """Blocking :meth:`stop_async`."""
        return runtime.call_blocking(self.__conn.loop, self.__hub.Stop())

    def Close(self) -> None:
        """Stop listening for the playback state."""
        if self.__sub is not None:
            self.__sub.Close()
            self.__sub = None

    async def __play(self, path, name: Optional[str]) -> int:
        wav = load_mono_wav(path)
        if len(wav) > AUDIOHUB_MAX_FILE_SIZE:
            raise ValueError("audio is larger than 10 MB as 16 kHz mono WAV")
        duration = wav_duration(wav)
        if duration > AUDIOHUB_MAX_DURATION:
            raise ValueError("audio is longer than 3 minutes")
        if self.__lock is None:
            self.__lock = asyncio.Lock()
            self.__state = asyncio.Queue()
            self.__sub = ChannelSubscriber(AUDIO_PLAY_STATE_TOPIC, connection=self.__conn)
            self.__sub.Init(self.__on_state)
        async with self.__lock:
            name = name or "sdk_" + hashlib.md5(wav).hexdigest()[:12]
            code, uid = await self.__find(name)
            if code != 0:
                return code
            if uid is None:
                code, uid = await self.__hub.UploadAudioFile(wav, name)
                if code != 0 or uid is None:
                    return code or 1
            while not self.__state.empty():
                self.__state.get_nowait()
            code = await self.__hub.PlayByUUID(uid)
            if code == 0:
                await self.__wait_state(1, PLAY_START_TIMEOUT)
                await self.__wait_state(0, duration + PLAY_START_TIMEOUT)
            if not self.__keep:
                await self.__hub.Delete(uid)
            return code

    async def __find(self, name: str):
        code, lst = await self.__hub.GetAudioList()
        if code != 0:
            return code, None
        return 0, next((a.get("UNIQUE_ID") for a in lst or [] if a.get("CUSTOM_NAME") == name), None)

    async def __wait_state(self, wanted: int, timeout: float) -> bool:
        loop = asyncio.get_running_loop()
        end = loop.time() + timeout
        while True:
            left = end - loop.time()
            if left <= 0:
                return False
            try:
                if await asyncio.wait_for(self.__state.get(), left) == wanted:
                    return True
            except asyncio.TimeoutError:
                return False

    def __on_state(self, msg) -> None:
        try:
            state = json.loads(msg) if isinstance(msg, str) else dict(msg)
            value = int(state["play_state"])
        except (ValueError, TypeError, KeyError):
            return
        runtime.call_soon(self.__conn.loop, self.__state.put_nowait, value)
