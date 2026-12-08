"""Head camera: a 1920x1072 JPEG snapshot (videohub RPC) and the live H.264 stream.

The camera looks forward and down at the floor in front of the robot.
Needs opencv-python for the live window (pip install opencv-python).
"""

from unitree_webrtc_sdk import ChannelFactoryInitialize, RobotConnection
from unitree_webrtc_sdk.g1.video.video_client import VideoClient
from unitree_webrtc_sdk.media import VideoStream

if __name__ == "__main__":
    conn = RobotConnection.from_env(robot="G1").connect()
    ChannelFactoryInitialize(conn)

    client = VideoClient()
    client.Init()
    code, jpeg = client.GetImageSample()
    if code == 0:
        open("snapshot.jpg", "wb").write(jpeg)
        print("saved snapshot.jpg", len(jpeg), "bytes")

    import cv2
    with VideoStream() as stream:
        while True:
            img = stream.Read(timeout=2)            # BGR numpy array, 1280x720
            if img is None:
                continue
            cv2.imshow("g1 head camera", img)
            if cv2.waitKey(1) & 0xFF == 27:         # Esc
                break
    cv2.destroyAllWindows()
    conn.close()
