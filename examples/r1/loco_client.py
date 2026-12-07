"""Interactive R1 motion menu (sport service).

Type an id or name; "list" shows the menu. From power-on: damp -> stance -> start.
Ctrl+C sends StopMove and exits.
"""

from unitree_webrtc_sdk import ChannelFactoryInitialize, RobotConnection, rpc_error_description
from unitree_webrtc_sdk.r1.loco.r1_loco_api import R1_DANCES, R1_FSM_NAMES
from unitree_webrtc_sdk.r1.loco.r1_loco_client import LocoClient
from unitree_webrtc_sdk.r1.loco.r1_loco_state import LocoStateMonitor

if __name__ == "__main__":
    print("WARNING: Please ensure there are no obstacles around the robot while running this example.")
    input("Press Enter to continue...")
    conn = RobotConnection.from_env(robot="R1").connect()
    ChannelFactoryInitialize(conn)          # DDS: ChannelFactoryInitialize(0, "eth0")

    loco = LocoClient()
    loco.SetTimeout(10.0)
    loco.Init()
    mon = LocoStateMonitor().Start(lambda fsm_id, name: print(f"  [fsm {fsm_id} {name}]"))

    options = {
        "damp": loco.Damp,
        "zero torque": loco.ZeroTorque,
        "stance": loco.Stance,
        "start": loco.Start,
        "move forward": lambda: loco.Move(0.4, 0, 0),           # 1 s
        "move backward": lambda: loco.Move(-0.6, 0, 0),
        "move lateral": lambda: loco.Move(0, 0.4, 0),
        "move rotate": lambda: loco.Move(0, 0, 1.0),
        "walk 3 s": lambda: loco.SetVelocity(0.4, 0, 0, 3.0),
        "stop_move": loco.StopMove,
        "sit down": loco.SitDown,
        "lie down": loco.StandUp2Lie,
        "get up": loco.Lie2StandUp,
        "get fsm id": loco.GetFsmId,
    }
    for fsm_id in R1_DANCES:
        options[f"dance {R1_FSM_NAMES[fsm_id]}"] = lambda fsm_id=fsm_id: loco.Dance(fsm_id)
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
        loco.StopMove()
    finally:
        mon.Stop()
        conn.close()
