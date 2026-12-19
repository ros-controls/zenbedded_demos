import rclpy
from control_msgs.msg import JointCommand
from sensor_msgs.msg import JointState

from motors import check_motion


def test_tier1(dut):
    joints = ['motor_left', 'motor_right']
    rclpy.init()
    node = rclpy.create_node('zenbedded_tier1_test')
    try:
        publisher = node.create_publisher(JointCommand, '/joint_commands', 10)
        latest = None

        def on_state(message):
            nonlocal latest
            assert message.name == joints
            latest = tuple(message.position), tuple(message.velocity)

        node.create_subscription(JointState, '/joint_states', on_state, 10)

        def send(velocities):
            command = JointCommand(
                joint_names=joints, interface_name='velocity', values=list(velocities)
            )
            command.header.frame_id = 'base_link'
            publisher.publish(command)

        def receive():
            nonlocal latest
            latest = None
            rclpy.spin_once(node, timeout_sec=0.1)
            return latest

        check_motion(send, receive)
    finally:
        node.destroy_node()
        rclpy.shutdown()