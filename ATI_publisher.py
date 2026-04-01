import argparse
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import WrenchStamped

from LabjackATIReader import LabjackATIReader


class LabjackATINode(Node):
    def __init__(
        self,
        sensor_num: int = 44298,
        scan_rate: int = 500,
        node_name: str = 'ati_node',
        topic: str = 'ati_data',
    ) -> None:
        super().__init__(node_name)
        self.ati_reader = LabjackATIReader(
            sensor_num=sensor_num,
            scan_rate=scan_rate)
        self.publisher_ = self.create_publisher(WrenchStamped, topic, 10)
        self.get_logger().info(
            f"Initialized LabjackATIReader with sensor number {sensor_num} at {scan_rate} Hz scan rate; publishing on {topic}")


def parse_cli_args(args=None):
    parser = argparse.ArgumentParser(
        description='Publish ATI force/torque data as geometry_msgs/WrenchStamped.')
    parser.add_argument('-n', '--num', type=int, default=44298,
                        help='ATI sensor serial number.')
    parser.add_argument('-r', '--rate', type=int, default=500,
                        help='LabJack scan rate in Hz.')
    parser.add_argument('--node-name', default='ati_node',
                        help='ROS node name.')
    parser.add_argument('--topic', default='ati_data',
                        help='ROS topic name for output.')
    return parser.parse_known_args(args=args)


def main(args=None):
    cli_args, ros_args = parse_cli_args(args=args)
    rclpy.init(args=ros_args)
    node = LabjackATINode(
        sensor_num=cli_args.num,
        scan_rate=cli_args.rate,
        node_name=cli_args.node_name,
        topic=cli_args.topic,
    )
    try:
        while rclpy.ok():
            # Keep ROS responsive without blocking this publish loop.
            rclpy.spin_once(node, timeout_sec=0.0)
            force, torque = node.ati_reader.bias_ft()
            msg = WrenchStamped()
            msg.header.stamp = node.get_clock().now().to_msg()
            msg.wrench.force.x = float(force[0])
            msg.wrench.force.y = float(force[1])
            msg.wrench.force.z = float(force[2])
            msg.wrench.torque.x = float(torque[0])
            msg.wrench.torque.y = float(torque[1])
            msg.wrench.torque.z = float(torque[2])
            node.publisher_.publish(msg)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
