"""VUI: volume, head-light brightness and the (undocumented) body LED.

DDS original: unitree_sdk2py/example/vui_client/vui_client_example.py
"""

import time

from unitree_webrtc_sdk import ChannelFactoryInitialize, RobotConnection
from unitree_webrtc_sdk.go2.vui.vui_api import VUI_COLOR
from unitree_webrtc_sdk.go2.vui.vui_client import VuiClient

if __name__ == "__main__":
    conn = RobotConnection.from_env().connect()
    ChannelFactoryInitialize(conn)          # DDS: ChannelFactoryInitialize(0, "eth0")

    client = VuiClient()
    client.SetTimeout(3.0)
    client.Init()

    code, volume = client.GetVolume()
    print("volume", code, volume)
    code, brightness = client.GetBrightness()
    print("brightness", code, brightness)

    for level in range(0, 11, 5):
        print("SetBrightness", level, client.SetBrightness(level))
        time.sleep(0.5)
    client.SetBrightness(brightness or 0)

    print("blink cyan for 4 s:", client.SetLed(VUI_COLOR.CYAN, time=4, flash_cycle=500))
    time.sleep(2)
    print("solid purple for 2 s:", client.SetLed(VUI_COLOR.PURPLE, time=2))
    time.sleep(2)
    client.QuitLed()

    conn.close()
