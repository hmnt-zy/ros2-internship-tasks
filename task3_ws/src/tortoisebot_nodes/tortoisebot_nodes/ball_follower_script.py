

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import Twist
from math import pi, exp


class BallFollowNode(Node):
    # ROS2 node that makes a robot follow the closest detected object using LaserScan data.
    # Subscribes /scan_filtered
    # Publishes /cmd_vel


    def __init__(self):
        super().__init__('ball_follow_node')

        self.safe_distance = 1.05  # target distance to object

        # subscribes to /scan
        self.subscription = self.create_subscription(
            LaserScan,
            'scan_filtered',
            self.scan_callback,
            10
        )
        self.publisher = self.create_publisher(
            Twist,
            'cmd_vel',
            10
        )

        self.get_logger().info('[BALL_FOLLOW_NODE] Started')
        

    def find_closest_object(self, ranges, angle_min, angle_increment):
        # Find the closest object from laser scan data.
        
        closest_distance = min(ranges)
        closest_index = ranges.index(closest_distance)
        angle = angle_min + closest_index * angle_increment
        return angle, closest_distance

    def moveRobot(self, target_angle, target_distance):
        # Compute linear and angular velocity commands.
        
        angular_gain = 5.0
        linear_gain = 2.5

        distance_error = target_distance - self.safe_distance

        # Angular velocity 
        angular_z = angular_gain * (target_angle / pi)

        # Linear velocity - sigmoid for smooth approach
        linear_x = linear_gain * (
            (2 / (1 + exp(-4 * distance_error))) - 1
        ) * max(0.0, 0.8 - abs(target_angle))

        # Deadband to reduce jittery movements
        if abs(linear_x) < 0.05:
            linear_x = 0.0
        if abs(angular_z) < 0.05:
            angular_z = 0.0

        # Velocity limits
        linear_x = max(min(linear_x, 2.0), -2.0)
        angular_z = max(min(angular_z, 2.0), -2.0)

        return angular_z, linear_x

    def stop_robot(self):
        """Immediately stop the robot."""
        msg = Twist()
        self.publisher.publish(msg)
        

    def scan_callback(self, msg):
        # Process incoming scan data and publish velocity commands.

        ranges = list(msg.ranges)

        # If no valid object detected
        if all(r == float('inf') for r in ranges):
            self.stop_robot()
            return

        # Find closest object
        angle, distance = self.find_closest_object(ranges,msg.angle_min,msg.angle_increment)

        # Compute movement
        angular_z, linear_x = self.moveRobot(angle, distance)

        # Publish command
        cmd = Twist()
        cmd.angular.z = angular_z
        cmd.linear.x = linear_x
        self.publisher.publish(cmd)


def main(args=None):
    rclpy.init(args=args)
    node = BallFollowNode()
    import subprocess
    cmd = [
    "ros2", "topic", "pub", "--once", "/cmd_vel","-w 0", "geometry_msgs/msg/Twist",
    "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
    ]

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        subprocess.run(cmd)
    finally:
        node.stop_robot()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
