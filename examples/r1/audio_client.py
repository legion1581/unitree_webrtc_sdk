"""R1 speech, volume, head LED, file playback and audio library (voice + audiohub services).

    python audio_client.py [audio_file]      # plays audio_file (wav, mp3, ...) when given
"""

import sys
import time

from unitree_webrtc_sdk import ChannelFactoryInitialize, ChannelSubscriber, RobotConnection
from unitree_webrtc_sdk.r1.audio.r1_audio_api import TTS_SPEAKER_CHINESE, TTS_SPEAKER_ENGLISH
from unitree_webrtc_sdk.r1.audio.r1_audio_client import AudioClient
from unitree_webrtc_sdk.r1.audiohub.audio_player import AudioPlayer
from unitree_webrtc_sdk.r1.audiohub.audiohub_client import AudioHubClient

if __name__ == "__main__":
    conn = RobotConnection.from_env(robot="R1").connect()
    ChannelFactoryInitialize(conn)

    play_state = ChannelSubscriber("rt/audio_msg/filter")
    play_state.Init(lambda msg: print("  [play_state]", msg))

    audio = AudioClient()
    audio.SetTimeout(5.0)
    audio.Init()

    code, vol = audio.GetVolume()
    print("volume:", vol)
    audio.SetVolume(60)
    audio.TtsMaker("Hello, I am R1. Nice to meet you.", TTS_SPEAKER_ENGLISH)
    time.sleep(4)
    audio.TtsMaker("你好，我是R1。", TTS_SPEAKER_CHINESE)
    time.sleep(3)

    for rgb in ((255, 0, 0), (0, 255, 0), (0, 0, 255), (0, 0, 0)):
        audio.LedControl(*rgb)
        time.sleep(0.5)

    if len(sys.argv) > 1:
        print("playing", sys.argv[1])
        print("done:", AudioPlayer().Play(sys.argv[1]))

    hub = AudioHubClient()
    hub.Init()
    code, files = hub.GetAudioList()
    print("library:", [f["CUSTOM_NAME"] for f in files or []])
    if files:
        hub.PlayByUUID(files[0]["UNIQUE_ID"])
        time.sleep(3)
        hub.Stop()

    audio.SetVolume(vol["volume"])
    play_state.Close()
    conn.close()
