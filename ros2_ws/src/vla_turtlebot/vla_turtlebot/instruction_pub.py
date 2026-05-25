#!/usr/bin/env python3
"""Publica una instrucción NL en /vla/instruction.
Uso:
  ros2 run vla_turtlebot instruction_pub "go to the red box"
"""
import sys
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


def main():
    rclpy.init()
    node = Node("instruction_pub")
    pub = node.create_publisher(String, "/vla/instruction", 10)
    text = " ".join(sys.argv[1:]) or "explore and avoid obstacles"
    # publicar varias veces para asegurar entrega
    msg = String(data=text)
    for _ in range(5):
        pub.publish(msg)
        rclpy.spin_once(node, timeout_sec=0.1)
    node.get_logger().info(f"Published instruction: {text!r}")
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
