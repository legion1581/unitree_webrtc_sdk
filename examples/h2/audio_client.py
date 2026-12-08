"""H2 speech, volume, LED and WAV playback (voice service).

    python audio_client.py [/path/on/robot.wav]     # plays a mono WAV stored on the robot
"""

import sys
import time

from unitree_webrtc_sdk import ChannelFactoryInitialize, ChannelSubscriber, RobotConnection
from unitree_webrtc_sdk.h2.audio.h2_audio_api import TTS_SPEAKER_CHINESE, TTS_SPEAKER_ENGLISH
from unitree_webrtc_sdk.h2.audio.h2_audio_client import AudioClient

if __name__ == "__main__":
    conn = RobotConnection.from_env(robot="H2").connect()
    ChannelFactoryInitialize(conn)

    play_state = ChannelSubscriber("rt/audio_msg/filter")
    play_state.Init(lambda msg: print("  [play_state]", msg))

    audio = AudioClient()
    audio.SetTimeout(5.0)
    audio.Init()

    code, vol = audio.GetVolume()
    print("volume:", vol)
    audio.SetVolume(60)
    audio.TtsMaker("Hello, I am H2. Nice to meet you.", TTS_SPEAKER_ENGLISH)
    time.sleep(4)
    audio.TtsMaker("你好，我是H2。", TTS_SPEAKER_CHINESE)
    time.sleep(3)

    for rgb in ((255, 0, 0), (0, 255, 0), (0, 0, 255), (0, 0, 0)):
        audio.LedControl(*rgb)
        time.sleep(0.5)

    if len(sys.argv) > 1:
        print("playing", sys.argv[1], "->", audio.PlayWavFile(sys.argv[1]))
        time.sleep(3)

    print("wake-up names:", audio.GetWakeupName())
    audio.SetVolume(vol["volume"])
    play_state.Close()
    conn.close()
