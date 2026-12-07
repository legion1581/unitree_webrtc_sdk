"""Interactive high-level motion menu (sport service).

DDS original: unitree_sdk2py/example/go2/high_level/go2_sport_client.py
Type an id or name; "list" shows the menu. Ctrl+C sends StopMove and exits.
"""

import time

from unitree_webrtc_sdk import ChannelFactoryInitialize, ChannelSubscriber, RobotConnection, rpc_error_description
from unitree_webrtc_sdk.go2.sport.sport_client import SportClient


def walk(sport, vx, vy, vyaw, seconds=2.0):
    # Move is a velocity command: keep sending it, like a joystick
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        sport.Move(vx, vy, vyaw)
        time.sleep(0.05)
    return sport.StopMove()


def toggle(fn, seconds=4.0):
    ret = fn(True)
    time.sleep(seconds)
    return ret, fn(False)


if __name__ == "__main__":
    print("WARNING: Please ensure there are no obstacles around the robot while running this example.")
    input("Press Enter to continue...")
    conn = RobotConnection.from_env().connect()
    ChannelFactoryInitialize(conn)          # DDS: ChannelFactoryInitialize(0, "eth0")

    sport = SportClient()
    sport.SetTimeout(10.0)
    sport.Init()

    state = ChannelSubscriber("rt/sportmodestate")
    state.Init()

    options = {
        "damp": sport.Damp,
        "stand_up": sport.StandUp,
        "stand_down": sport.StandDown,
        "move forward": lambda: walk(sport, 0.3, 0, 0),
        "move lateral": lambda: walk(sport, 0, 0.3, 0),
        "move rotate": lambda: walk(sport, 0, 0, 0.5),
        "stop_move": sport.StopMove,
        "hand stand": lambda: toggle(sport.HandStand),
        "balanced stand": sport.BalanceStand,
        "recovery": sport.RecoveryStand,
        "left flip": sport.LeftFlip,
        "back flip": sport.BackFlip,
        "free walk": sport.FreeWalk,
        "free bound": lambda: toggle(sport.FreeBound),
        "free avoid": lambda: toggle(sport.FreeAvoid),
        "walk upright": lambda: toggle(sport.WalkUpright),
        "cross step": lambda: toggle(sport.CrossStep),
        "free jump": lambda: toggle(sport.FreeJump),
        "hello": sport.Hello,
        "dance1": sport.Dance1,
        "heart": sport.Heart,
        "sit": sport.Sit,
        "rise sit": sport.RiseSit,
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
            m = state.Read(0.5) or {}
            print(f"{name}: ret={ret} {rpc_error_description(code) if code else ''} mode={m.get('mode')}")
    except (KeyboardInterrupt, EOFError):
        sport.StopMove()
    finally:
        conn.close()
