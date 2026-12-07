"""Speaker: upload a file to the robot's audio library, play it, delete it.

    python examples/go2/audiohub_client.py song.mp3     (mp3 needs pydub + ffmpeg)
"""

import sys
import time

from unitree_webrtc_sdk import ChannelFactoryInitialize, ChannelSubscriber, RobotConnection
from unitree_webrtc_sdk.go2.audiohub.audiohub_api import AUDIOHUB_PLAYER_STATE_TOPIC
from unitree_webrtc_sdk.go2.audiohub.audiohub_client import AudioHubClient

if __name__ == "__main__":
    conn = RobotConnection.from_env().connect()
    ChannelFactoryInitialize(conn)

    hub = AudioHubClient()
    hub.SetTimeout(10.0)
    hub.Init()

    code, files = hub.GetAudioList()
    for f in files or []:
        print(f["UNIQUE_ID"], f["CUSTOM_NAME"])

    if len(sys.argv) > 1:
        code, uid = hub.UploadAudioFile(sys.argv[1], progress=lambda i, n: print(f"\rupload {i}/{n}", end=""))
        print("\nupload", code, uid)
        state = ChannelSubscriber(AUDIOHUB_PLAYER_STATE_TOPIC)
        state.Init(None, 1)
        hub.PlayOnceByUUID(uid)
        time.sleep(1)
        while (s := state.Read(2)) and '"is_playing": true' in str(s):
            time.sleep(0.5)
        hub.Delete(uid)
    conn.close()
