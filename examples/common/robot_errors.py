"""Robot fault reports (the app's error list) as callbacks."""

import time

from unitree_webrtc_sdk import RobotConnection

if __name__ == "__main__":
    conn = RobotConnection.from_env()
    conn.on_error(lambda ev: print(ev["type"], ev["errors"]))   # [[timestamp, source, code], ...]
    conn.connect()
    time.sleep(10)
    print("active:", conn.active_errors)
    conn.close()
