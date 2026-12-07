Every example reads the robot from the environment:

    export UNITREE_ROBOT_IP=192.168.123.161      # or UNITREE_SERIAL_NUMBER for discovery
    export UNITREE_AES_KEY=<32 hex chars>         # Go2, G1, R1
    export UNITREE_ROBOT=R1                       # model, default Go2
    python examples/go2/vui_client.py
