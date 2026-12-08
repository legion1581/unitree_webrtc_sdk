"""Interactive high-level motion menu for As2 (sport service).

Type an id or name; "list" shows the menu. Ctrl+C sends StopMove and exits.
"""

import time

from unitree_webrtc_sdk import ChannelFactoryInitialize, RobotConnection, rpc_error_description
from unitree_webrtc_sdk.as2.sport.sport_api import AS2_GAIT_CLIMB, AS2_GAIT_RUN, AS2_GAIT_WALK
from unitree_webrtc_sdk.as2.sport.sport_client import SportClient
from unitree_webrtc_sdk.as2.sport.sport_state import SportStateMonitor


def walk(sport, vx, vy, vyaw, seconds=2.0):
    # each Move lasts about 1 s: keep sending it, like a joystick
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        sport.Move(vx, vy, vyaw)
        time.sleep(0.1)
    return sport.StopMove()


def toggle(fn, seconds=4.0):
    ret = fn(True)
    time.sleep(seconds)
    return ret, fn(False)


if __name__ == "__main__":
    print("WARNING: Please ensure there are no obstacles around the robot while running this example.")
    input("Press Enter to continue...")
    conn = RobotConnection.from_env(robot="As2").connect()
    ChannelFactoryInitialize(conn)

    sport = SportClient()
    sport.SetTimeout(10.0)
    sport.Init()
    mon = SportStateMonitor().Start()

    options = {
        "damp": sport.Damp,
        "recovery stand": sport.RecoveryStand,
        "stand down": sport.StandDown,
        "stand up": sport.StandUp,
        "balance stand": sport.BalanceStand,
        "move forward": lambda: walk(sport, 0.5, 0, 0),
        "move lateral": lambda: walk(sport, 0, 0.3, 0),
        "move rotate": lambda: walk(sport, 0, 0, 1.0),
        "gait walk": lambda: sport.SwitchGait(AS2_GAIT_WALK),
        "gait run": lambda: sport.SwitchGait(AS2_GAIT_RUN),
        "gait climb": lambda: sport.SwitchGait(AS2_GAIT_CLIMB),
        "body high": lambda: sport.BodyHeight(0.45),
        "body low": lambda: sport.BodyHeight(0.30),
        "euler pitch": lambda: sport.Euler(0.0, 0.3, 0.0),
        "left side gait": lambda: toggle(sport.LeftSideGait),
        "right side gait": lambda: toggle(sport.RightSideGait),
        "hand stand": lambda: toggle(sport.HandStand),
        "biped stand": lambda: toggle(sport.BipedStand),
        "sit": lambda: toggle(sport.Sit),
        "greeting": sport.Greeting,
        "heart": sport.Heart,
        "content": sport.Content,
        "handshake": sport.HandShake,
        "stretch": sport.Stretch,
        "push up": sport.PushUp,
        "front jump": sport.FrontJump,
        "up jump": sport.UpJump,
        "dance1": sport.Dance1,
        "dance2": sport.Dance2,
        "state": sport.GetState,
    }
    names = list(options)

    try:
        while True:
            choice = input("Enter id or name (list): ").strip()
            if choice == "list":
                for i, name in enumerate(names):
                    print(f"{name}, id: {i}")
                continue
            name = names[int(choice)] if choice.isdigit() and int(choice) < len(names) else choice
            if name not in options:
                print("No matching test option found.")
                continue
            ret = options[name]()
            code = ret[0] if isinstance(ret, tuple) else ret
            print(f"{name}: ret={ret} {rpc_error_description(code) if code else ''} fsm={mon.fsm_id} {mon.name}")
    except (KeyboardInterrupt, EOFError):
        sport.StopMove()
    finally:
        mon.Stop()
        conn.close()
