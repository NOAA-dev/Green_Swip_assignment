#!/usr/bin/env python3

import time

import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import Bool

DEADBAND = 0.08          # no steering if the target is within 8% of the centre
KP = 1.5                 # turn rate (rad/s) per unit of offset
WATCHDOG_TIMEOUT = 0.4   # seconds without a frame before the vehicle stops 
                         #as instructed 0.5 seconds = timeout + the time of the lopp which runs here i have 0.05s


class VisionControlNode(Node):
    def __init__(self):
        super().__init__('vision_control_node')

        self.declare_parameter('video_path', 'sample_path.mp4')
        self.declare_parameter('max_linear_vel', 0.5)
        self.declare_parameter('max_angular_vel', 0.8)

        self.max_lin = self.get_parameter('max_linear_vel').value
        self.max_ang = self.get_parameter('max_angular_vel').value
        self.prev_v = 0.0
        self.prev_w = 0.0

        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.create_subscription(Bool, '/manual_override', self.override_msg, 10)

        self.override = False
        self.last_frame_time = time.monotonic()

        video_path = self.get_parameter('video_path').value
        self.cap = cv2.VideoCapture(video_path)
        self.timer = self.create_timer(1.0 / 30.0, self.process_frame)
        self.watchdog = self.create_timer(0.05, self.watchdog_check)

    def stop(self):
        self.cmd_pub.publish(Twist())   # all zeros
        self.prev_v = 0.0
        self.prev_w = 0.0

    def override_msg(self, msg):
        self.override = msg.data
        if self.override:
            self.stop()   # halt immediately

    def watchdog_check(self):
        if time.monotonic() - self.last_frame_time > WATCHDOG_TIMEOUT:
            self.stop()

    def process_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            self.stop()
            return
        self.last_frame_time = time.monotonic()

        h, w, _ = frame.shape
        cmd = Twist()   # stays zero if overridden or the target is not found

        if not self.override:
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            mask = cv2.inRange(hsv, np.array([35, 60, 60]),
                               np.array([85, 255, 255]))

            moments = cv2.moments(mask)
            if moments['m00'] > 500:
                cx = int(moments['m10'] / moments['m00'])
                error = (cx - w // 2) / (w / 2)

                if abs(error) > DEADBAND:
                    turn = -KP * error
                    cmd.angular.z = max(-self.max_ang, min(self.max_ang, turn))

                turn_ratio = abs(cmd.angular.z) / self.max_ang          
                cmd.linear.x = self.max_lin * (1.0 - turn_ratio)    #this controls the linear speed -> slow when sharp turn otherwise fast
                                                                    # i am assuming diff-drive so v= 0 when sharp turn but if its ackerman then 
                                                                    # formula will be cmd.linear.x = self.max_lin * (1.0 - K * turn_ratio)
                                                                    # k is anything less than 1 , so it will still have some velocity even at sharp turns
                delta_vx = cmd.linear.x - self.prev_v
                delta_yaw = cmd.angular.z - self.prev_w
                cmd = Twist()
                cmd.linear.x = self.prev_v + np.clip(delta_vx,-0.5/3,0.5/3)
                cmd.angular.z = self.prev_w + np.clip(delta_yaw,-0.8/3,0.8/3)     #this ensures commands do no jump and smooth - 
                self.prev_v = cmd.linear.x                                        # -increment decrement in motion is done
                self.prev_w = cmd.angular.z                                      

        self.cmd_pub.publish(cmd)

        # Vizualization
        if cmd.angular.z > 0:
            txt = "Turning Left"
        elif cmd.angular.z < 0:
            txt = "Turning Right"
        elif cmd.angular.z == 0:
            if cmd.linear.x == 0:
                txt = "stopped"
            else:
                txt = "Going Straight"
        text = f'lin={cmd.linear.x:.2f} m/s  ang={cmd.angular.z:+.2f} rad/s  {txt}'
        if self.override:
            text = 'OVERRIDE  ' + text
        cv2.putText(frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                    (0, 0, 255), 2)
        cv2.imshow('vision_control', frame)
        cv2.waitKey(1)



def main():
    rclpy.init()
    node = VisionControlNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()