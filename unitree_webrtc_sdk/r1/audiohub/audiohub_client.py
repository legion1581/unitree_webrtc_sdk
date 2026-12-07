import base64
import io
import json
import os
import time
import wave
from typing import Callable, Optional, Tuple

from ...core.connection import RobotConnection
from ...rpc.client import Client, make_blocking
from ...rpc.internal import register_error_descriptions
from .audiohub_api import *

UPLOAD_CHUNK_SIZE = 16384   # base64 characters per upload request

register_error_descriptions({
    AUDIOHUB_ERR_REJECTED: "Request rejected",
    AUDIOHUB_ERR_FILE_TOO_BIG: "Audio file larger than 10 MB (audiohub)",
    AUDIOHUB_ERR_NAME_NOT_UNIQUE: "An audio file with this name already exists (audiohub)",
})


def load_mono_wav(path_or_bytes, sample_rate: int = AUDIOHUB_SAMPLE_RATE) -> bytes:
    """Return 16-bit mono WAV bytes at ``sample_rate`` Hz, the format R1 plays.
    A WAV already in that format passes through; anything else is converted with
    pydub (needs ffmpeg for mp3/ogg/...)."""
    if isinstance(path_or_bytes, (bytes, bytearray)):
        data = bytes(path_or_bytes)
    else:
        with open(str(path_or_bytes), "rb") as f:
            data = f.read()
    try:
        with wave.open(io.BytesIO(data)) as w:
            if w.getnchannels() == 1 and w.getsampwidth() == 2 and w.getframerate() == sample_rate:
                return data
    except (wave.Error, EOFError):
        pass
    from pydub import AudioSegment  # optional dependency
    seg = AudioSegment.from_file(io.BytesIO(data)).set_channels(1).set_frame_rate(sample_rate).set_sample_width(2)
    buf = io.BytesIO()
    seg.export(buf, format="wav")
    return buf.getvalue()


class AsyncAudioHubClient(Client):
    """Audio library on the robot (``audiohub``). Async twin of :class:`AudioHubClient`.

    Playback start / end is published on ``rt/audio_msg/filter``
    (``{"play_state": 1 | 0}``).
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        super().__init__(AUDIOHUB_SERVICE_NAME, connection)

    def Init(self):
        self._SetApiVerson(AUDIOHUB_API_VERSION)
        for api in (AUDIOHUB_API_ID_GET_AUDIO_LIST, AUDIOHUB_API_ID_SELECT_START_PLAY, AUDIOHUB_API_ID_SELECT_RENAME,
                    AUDIOHUB_API_ID_SELECT_DELETE, AUDIOHUB_API_ID_STOP_PLAY, AUDIOHUB_API_ID_UPLOAD_AUDIO_FILE):
            self._RegistApi(api, 0)

    # 1001
    async def GetAudioList(self) -> Tuple[int, Optional[list]]:
        """``[{"UNIQUE_ID", "CUSTOM_NAME", "ADD_TIME"}, ...]``, newest first."""
        return await self._CallField(AUDIOHUB_API_ID_GET_AUDIO_LIST, "audio_list")

    # 1002
    async def PlayByUUID(self, unique_id: str) -> int:
        """Play a library file once. 1 = unknown id; other codes come from the speaker
        (``voice`` service)."""
        return await self._CallCode(AUDIOHUB_API_ID_SELECT_START_PLAY, {"unique_id": unique_id})

    # 1005
    async def Stop(self) -> int:
        return await self._CallCode(AUDIOHUB_API_ID_STOP_PLAY)

    # 1003
    async def Rename(self, unique_id: str, new_name: str) -> int:
        return await self._CallCode(AUDIOHUB_API_ID_SELECT_RENAME, {"unique_id": unique_id, "new_name": new_name})

    # 1004
    async def Delete(self, unique_id: str) -> int:
        """Delete a library file."""
        return await self._CallCode(AUDIOHUB_API_ID_SELECT_DELETE, {"unique_id": unique_id})

    # 2001
    async def UploadAudioFile(self, audio, name: Optional[str] = None,
                              progress: Optional[Callable[[int, int], None]] = None) -> Tuple[int, Optional[str]]:
        """Add a file to the library.

        Args:
            audio: path or bytes; stored as 16 kHz mono WAV (see :func:`load_mono_wav`), at most 10 MB.
            name: library name (must be unique); default = file name without extension.
            progress: ``progress(sent_chunks, total_chunks)``.

        Returns ``(code, unique_id)``.
        """
        wav = load_mono_wav(audio)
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


AudioHubClient = make_blocking(AsyncAudioHubClient, doc="Audio library on the robot (``audiohub``).")
