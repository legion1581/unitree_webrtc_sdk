"""As2 speech, volume, searchlight, LED and audio library (voice, vui and audiohub services).

    python audio_client.py [audio_file]      # uploads and plays audio_file (wav, mp3, ...) when given
"""

import sys
import time

from unitree_webrtc_sdk import ChannelFactoryInitialize, RobotConnection
from unitree_webrtc_sdk.as2.audio.audio_api import TTS_SPEAKER_CHINESE, TTS_SPEAKER_ENGLISH
from unitree_webrtc_sdk.as2.audio.audio_client import AudioClient
from unitree_webrtc_sdk.as2.audiohub.audiohub_client import AudioHubClient
from unitree_webrtc_sdk.as2.vui.vui_client import VuiClient

if __name__ == "__main__":
    conn = RobotConnection.from_env(robot="As2").connect()
    ChannelFactoryInitialize(conn)

    audio = AudioClient()
    audio.SetTimeout(5.0)
    audio.Init()
    code, vol = audio.GetVolume()
    print("volume:", vol)
    audio.SetVolume(60)
    audio.TtsMaker("Hello, I am As2. Nice to meet you.", TTS_SPEAKER_ENGLISH)
    time.sleep(4)
    audio.TtsMaker("你好，我是As2。", TTS_SPEAKER_CHINESE)
    time.sleep(3)

    vui = VuiClient()
    vui.Init()
    code, bri = vui.GetBrightness()
    vui.SetBrightness(5)                       # searchlight on
    vui.SetLed("cyan", time=3, flash_cycle=500)
    time.sleep(3)
    vui.SetBrightness(bri)

    hub = AudioHubClient()
    hub.SetTimeout(10.0)
    hub.Init()
    if len(sys.argv) > 1:
        code, uid = hub.UploadAudioFile(sys.argv[1])
        print("uploaded:", code, uid)
        if code == 0:
            hub.PlayByUUID(uid)
    else:
        code, files = hub.GetAudioList()
        print("library:", [f["CUSTOM_NAME"] for f in files or []])

    audio.SetVolume(vol["volume"])
    conn.close()
