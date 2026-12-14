"""ROS 2 service shared by Webots and the Jetson camera client."""
import sys
from math import isfinite
from time import perf_counter

import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from recovery_interfaces.srv import FollowFrame

from .perception import PersonTracker
from .recovery import Recovery
from .target_lock import TargetLock, frame_decision


def to_bgr(image):
    formats = {"bgra8": (4, cv2.COLOR_BGRA2BGR), "rgba8": (4, cv2.COLOR_RGBA2BGR),
               "rgb8": (3, cv2.COLOR_RGB2BGR), "bgr8": (3, None)}
    channels, conversion = formats[image.encoding]
    rows = np.frombuffer(image.data, np.uint8).reshape(image.height, image.step)
    pixels = rows[:, :image.width * channels].reshape(image.height, image.width, channels)
    return cv2.cvtColor(pixels, conversion) if conversion is not None else pixels


class Follower(Node):
    def __init__(self, policy):
        super().__init__("follower")
        self.camera = PersonTracker()
        self.controller = TargetLock() if policy == "M2-lock" else Recovery(policy)
        self.gap = self.declare_parameter("image_gap_s", 0.0).value
        self.last_stamp = None
        self.create_service(FollowFrame, "follow_frame", self.on_frame)

    def reset_controller(self):
        if isinstance(self.controller, TargetLock):
            self.controller = TargetLock(template=self.controller.template)
        else:
            self.controller = Recovery(self.controller.policy)

    def on_frame(self, request, response):
        stamp = request.image.header.stamp
        t = stamp.sec + stamp.nanosec * 1e-9
        if self.gap and self.last_stamp is not None and not 0 < t - self.last_stamp <= self.gap:
            self.camera.reset_tracks()
            self.reset_controller()
        self.last_stamp = t
        response.track_id = -1
        if self.controller.policy != "M0" and not isfinite(request.yaw):
            self.reset_controller()
            response.state = "WAIT_YAW"
            return response

        started = perf_counter()
        detected, track, decision = frame_decision(
            self.controller, self.camera, to_bgr(request.image), t, request.yaw, request.front_clearance)
        response.inference_ms = (perf_counter() - started) * 1000
        response.detected = detected
        response.state, response.command.linear.x, response.command.angular.z = decision
        if track is not None:
            response.track_id = int(track[4])
            response.box = [int(v) for v in track[:4]]
        return response


if __name__ == "__main__":
    rclpy.init()
    rclpy.spin(Follower(sys.argv[1]))
