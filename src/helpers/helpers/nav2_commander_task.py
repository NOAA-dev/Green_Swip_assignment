#!/usr/bin/env python3
import math

import rclpy
from geometry_msgs.msg import PoseStamped
from std_msgs.msg import Bool
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult


def make_pose(navigator, x, y, yaw):
    pose = PoseStamped()
    pose.header.frame_id = 'map'
    pose.header.stamp = navigator.get_clock().now().to_msg()
    pose.pose.position.x = x
    pose.pose.position.y = y
    pose.pose.orientation.z = math.sin(yaw / 2.0)
    pose.pose.orientation.w = math.cos(yaw / 2.0)
    return pose


def main():
    rclpy.init()
    navigator = BasicNavigator()
    log = navigator.get_logger()

    # Waypoints come from launch parameters: waypoint_N = [x, y, yaw]
    waypoints = []
    for i in (1, 2, 3):
        navigator.declare_parameter(f'waypoint_{i}', [0.0, 0.0, 0.0])
        x, y, yaw = navigator.get_parameter(f'waypoint_{i}').value
        waypoints.append(make_pose(navigator, x, y, yaw))
        log.info(f'Waypoint {i}: x={x:.2f}, y={y:.2f}, yaw={yaw:.2f}')

    pause_requested = False

    def pause_cb(msg):
        nonlocal pause_requested
        if msg.data:
            pause_requested = True

    navigator.create_subscription(Bool, '/pause_nav', pause_cb, 10)

    # No waitUntilNav2Active(): the mock server has no lifecycle nodes, so it
    # would wait forever. followWaypoints() waits for the action server itself.
    pause_requested = False   # ignore anything sent before the mission
    navigator.followWaypoints(waypoints)
    log.info(f'Mission started: {len(waypoints)} waypoints')

    aborted = False
    while not navigator.isTaskComplete():
        if pause_requested and not aborted:
            log.warning('/pause_nav is True: aborting active navigation task!')
            navigator.cancelTask()
            aborted = True

    result = navigator.getResult()
    if result == TaskResult.SUCCEEDED:
        log.info('All waypoints reached.')
    elif result == TaskResult.CANCELED:
        log.warning('Mission canceled.')
    else:
        log.error('Mission failed.')

    navigator.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()