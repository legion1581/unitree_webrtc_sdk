"""
" service names (both served by bashrunner/bashrunner.py)
"""
BASHRUNNER_SERVICE_NAME = "bashrunner"
ASSISTANT_RECORDER_SERVICE_NAME = "assistant_recorder"

"""
" service api version
"""
BASHRUNNER_API_VERSION = "1.0.0.1"

"""
" api id (bashrunner ignores the id; the C++ BashRunnerClient uses 1001)
"""
BASHRUNNER_API_ID_RUN = 1001
ASSISTANT_RECORDER_API_ID_READ = 1001
ASSISTANT_RECORDER_API_ID_WRITE = 1002

"""
" whitelisted scripts on Go2 1.1.15 (anything else gets no reply)
"""
# read-only information
BASHRUNNER_SCRIPTS_INFO = (
    "get_sn.sh", "get_hardware_version.sh", "get_rfid.sh", "get_rfpower.sh",
    "get_whole_packet_version.sh", "get_basic_service_error_code.sh", "get_ip_address.sh",
)
# actions; the demarcate_* scripts REWRITE joint/IMU calibration
BASHRUNNER_SCRIPTS_ACTION = (
    "run_test.sh", "start_sport_mode.sh", "stop_sport_mode.sh", "set_remote_id.sh",
    "demarcate_turnon_clicker.sh", "demarcate_turnoff_clicker.sh",
    "demarcate_all_joints_0.sh", "demarcate_all_joint_zerotorque.sh", "demarcate_front_joints_12.sh",
    "demarcate_rear_joints_12.sh", "demarcate_imu.sh", "demarcate_imu_zerotorque.sh", "demarcate_save.sh",
    "test_error.sh", "test_success.sh",
)

"""
" self-test output topic (run_test.sh)
"""
BASHRUNNER_SELFTEST_TOPIC = "rt/selftest"
