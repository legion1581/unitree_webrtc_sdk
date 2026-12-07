"""Front camera: a full-HD JPEG snapshot (videohub RPC) and the live H.264 stream.

DDS original: unitree_sdk2py/example/go2/front_camera/camera_opencv.py
Needs opencv-python for the live window (pip install opencv-python).
"""

from unitree_webrtc_sdk import ChannelFactoryInitialize, RobotConnection
from unitree_webrtc_sdk.go2.video.video_client import VideoClient
from unitree_webrtc_sdk.media import VideoStream

if __name__ == "__main__":
    conn = RobotConnection.from_env().connect()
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
            cv2.imshow("go2 front camera", img)
            if cv2.waitKey(1) & 0xFF == 27:         # Esc
                break
    cv2.destroyAllWindows()
    conn.close()
