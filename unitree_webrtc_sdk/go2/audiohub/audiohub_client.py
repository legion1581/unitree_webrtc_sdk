import base64
import io
import json
import os
import time
from typing import Callable, Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from ...rpc.internal import register_error_descriptions
from .audiohub_api import *

# Base64 characters per upload request, as the official app sends them.
UPLOAD_CHUNK_SIZE = 16384

register_error_descriptions({
    AUDIOHUB_ERR_REJECTED: "Request rejected (audiohub)",
    AUDIOHUB_ERR_FILE_TOO_BIG: "Audio file larger than 14 MiB (audiohub)",
    AUDIOHUB_ERR_NAME_NOT_UNIQUE: "An audio file with this name already exists (audiohub)",
})


def load_wav(path_or_bytes) -> bytes:
    """Return WAV bytes. WAV files pass through; other formats need pydub + ffmpeg."""
    if isinstance(path_or_bytes, (bytes, bytearray)):
        return bytes(path_or_bytes)
    path = str(path_or_bytes)
    if path.lower().endswith(".wav"):
        with open(path, "rb") as f:
            return f.read()
    from pydub import AudioSegment  # optional dependency for mp3/ogg/...
    buf = io.BytesIO()
    AudioSegment.from_file(path).export(buf, format="wav")
    return buf.getvalue()


class AsyncAudioHubClient(Client):
    """Robot speaker: audio library, megaphone and built-in clips (``audiohub``).

    Not part of the official Go2 Python SDK; method names follow the
    firmware handlers. Player state is published on ``rt/audiohub/player/state``.
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(AUDIOHUB_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(AUDIOHUB_API_VERSION)
        for api in (AUDIOHUB_API_ID_GET_AUDIO_LIST, AUDIOHUB_API_ID_SELECT_START_PLAY, AUDIOHUB_API_ID_PAUSE,
                    AUDIOHUB_API_ID_UNSUSPEND, AUDIOHUB_API_ID_SET_PLAY_MODE, AUDIOHUB_API_ID_SELECT_RENAME,
                    AUDIOHUB_API_ID_SELECT_DELETE, AUDIOHUB_API_ID_GET_PLAY_MODE, AUDIOHUB_API_ID_SELECT_PLAY_ONCE,
                    AUDIOHUB_API_ID_UPLOAD_AUDIO_FILE, AUDIOHUB_API_ID_ENTER_MEGAPHONE,
                    AUDIOHUB_API_ID_EXIT_MEGAPHONE, AUDIOHUB_API_ID_UPLOAD_MEGAPHONE,
                    AUDIOHUB_API_ID_LONG_CORPUS_PLAY, AUDIOHUB_API_ID_LONG_CORPUS_STOP):
            self._RegistApi(api, 0)
        for clip in range(AUDIOHUB_CORPUS_START_OBSTACLE_AVOIDANCE, AUDIOHUB_CORPUS_CHARGE_SUCCEEDED + 1):
            self._RegistApi(AUDIOHUB_INTERNAL_CORPUS_BASE + clip, 0)

    # ---- player ----------------------------------------------------------

    # 1001
    async def GetAudioList(self) -> Tuple[int, Optional[list]]:
        """``[{"UNIQUE_ID", "CUSTOM_NAME", "ADD_TIME"}, ...]``, newest first."""
        return await self._CallField(AUDIOHUB_API_ID_GET_AUDIO_LIST, "audio_list")

    # 1002
    async def PlayByUUID(self, unique_id: str) -> int:
        """Play a library file, following the play mode."""
        return await self._CallCode(AUDIOHUB_API_ID_SELECT_START_PLAY, {"unique_id": unique_id})

    # 1011
    async def PlayOnceByUUID(self, unique_id: str) -> int:
        """Play a library file once, ignoring the play mode."""
        return await self._CallCode(AUDIOHUB_API_ID_SELECT_PLAY_ONCE, {"unique_id": unique_id})

    # 1003
    async def Pause(self) -> int:
        return await self._CallCode(AUDIOHUB_API_ID_PAUSE)

    # 1004
    async def Resume(self) -> int:
        return await self._CallCode(AUDIOHUB_API_ID_UNSUSPEND)

    # 1007
    async def SetPlayMode(self, play_mode: str) -> int:
        """``"single_cycle"``, ``"no_cycle"`` or ``"list_loop"``."""
        return await self._CallCode(AUDIOHUB_API_ID_SET_PLAY_MODE, {"play_mode": play_mode})

    # 1010
    async def GetPlayMode(self) -> Tuple[int, Optional[str]]:
        return await self._CallField(AUDIOHUB_API_ID_GET_PLAY_MODE, "play_mode")

    # 1008
    async def Rename(self, unique_id: str, new_name: str) -> int:
        return await self._CallCode(AUDIOHUB_API_ID_SELECT_RENAME, {"unique_id": unique_id, "new_name": new_name})

    # 1009
    async def Delete(self, unique_id: str) -> int:
        """Delete a library file (stops it if playing)."""
        return await self._CallCode(AUDIOHUB_API_ID_SELECT_DELETE, {"unique_id": unique_id})

    # 2001
    async def UploadAudioFile(self, audio, name: Optional[str] = None,
                              progress: Optional[Callable[[int, int], None]] = None) -> Tuple[int, Optional[str]]:
        """Add a file to the library.

        Args:
            audio: path (``.wav`` as is; mp3/ogg/... converted with pydub) or WAV bytes.
            name: library name (must be unique); default = file name without extension.
            progress: ``progress(sent_chunks, total_chunks)``.

        Returns ``(code, unique_id)``; the id is looked up by name after upload.
        """
        wav = load_wav(audio)
        if len(wav) > AUDIOHUB_MAX_FILE_SIZE:
            return AUDIOHUB_ERR_FILE_TOO_BIG, None
        if name is None:
            name = os.path.splitext(os.path.basename(audio))[0] if isinstance(audio, str) else "audio_%d" % int(time.time())
        b64 = base64.b64encode(wav).decode("ascii")
        chunks = [b64[i:i + UPLOAD_CHUNK_SIZE] for i in range(0, len(b64), UPLOAD_CHUNK_SIZE)] or [""]
        create_time = int(time.time() * 1000)
        for index, chunk in enumerate(chunks, 1):
            p = {
                "file_name": name,
                "file_type": "wav",
                "file_size": len(wav),
                "create_time": create_time,
                "block_content": chunk,
                "current_block_index": index,
                "total_block_number": len(chunks),
            }
            code, _ = await self._Call(AUDIOHUB_API_ID_UPLOAD_AUDIO_FILE, json.dumps(p))
            if code != 0:
                return code, None
            if progress:
                progress(index, len(chunks))
        code, lst = await self._CallField(AUDIOHUB_API_ID_GET_AUDIO_LIST, "audio_list")
        uid = next((a.get("UNIQUE_ID") for a in lst or [] if a.get("CUSTOM_NAME") == name), None)
        return 0, uid

    # ---- built-in clips -------------------------------------------------

    # 3001..3018
    async def PlayInternalCorpus(self, clip: int) -> int:
        """Play built-in clip ``clip`` (``AUDIOHUB_CORPUS_*``, 1..18)."""
        return await self._CallCode(AUDIOHUB_INTERNAL_CORPUS_BASE + int(clip))

    # 5001
    async def PlayLongCorpus(self, corpus_name: str) -> int:
        """Play a built-in long clip by file name (e.g. ``"vui_cn_music_1.mp3"``).
        Completion is announced by an unsolicited api 5002 response."""
        return await self._CallCode(AUDIOHUB_API_ID_LONG_CORPUS_PLAY, {"corpus_name": corpus_name})

    # 5003
    async def StopLongCorpus(self) -> int:
        return await self._CallCode(AUDIOHUB_API_ID_LONG_CORPUS_STOP)

    # ---- megaphone ------------------------------------------------------

    # 4001
    async def EnterMegaphone(self) -> int:
        return await self._CallCode(AUDIOHUB_API_ID_ENTER_MEGAPHONE)

    # 4002
    async def ExitMegaphone(self) -> int:
        return await self._CallCode(AUDIOHUB_API_ID_EXIT_MEGAPHONE)

    # 4003
    async def UploadMegaphone(self, audio) -> int:
        """Play a clip through the megaphone (call :meth:`EnterMegaphone` first)."""
        b64 = base64.b64encode(load_wav(audio)).decode("ascii")
        chunks = [b64[i:i + UPLOAD_CHUNK_SIZE] for i in range(0, len(b64), UPLOAD_CHUNK_SIZE)] or [""]
        for index, chunk in enumerate(chunks, 1):
            p = {"current_block_index": index, "total_block_number": len(chunks), "block_content": chunk}
            code, _ = await self._Call(AUDIOHUB_API_ID_UPLOAD_MEGAPHONE, json.dumps(p))
            if code != 0:
                return code
        return 0


AudioHubClient = make_blocking(AsyncAudioHubClient,
                               doc="Robot speaker: audio library, megaphone and built-in clips (``audiohub``).")
