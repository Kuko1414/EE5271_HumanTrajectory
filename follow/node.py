import sys
from time import perf_counter

import cv2
import numpy as np
import rclpy
from recovery_interfaces.srv import FollowFrame
from rclpy.node import Node

from .perception import PersonTracker
from .recovery import Recovery


class Follower(Node):
    def __init__(self, policy):
        super().__init__("follower")
        self.camera = PersonTracker()
        self.controller = Recovery(policy)
        self.create_service(FollowFrame, "follow_frame", self.on_frame)

    def on_frame(self, request, response):
        image = request.image
        stamp = image.header.stamp
        t = stamp.sec + stamp.nanosec * 1e-9
        bgra = np.frombuffer(image.data, np.uint8).reshape(image.height, image.width, 4)
        started = perf_counter()
        response.detected, track = self.camera.observe(cv2.cvtColor(bgra, cv2.COLOR_BGRA2BGR))
        response.inference_ms = (perf_counter() - started) * 1000
        state, linear, angular = self.controller.step(
            t, request.yaw, request.front_clearance, track, image.width, image.height)
        response.command.linear.x = linear
        response.command.angular.z = angular
        response.state = state
        response.track_id = -1 if track is None else int(track[4])
        if track is not None:
            response.box = [int(v) for v in track[:4]]
        return response


if __name__ == "__main__":
    rclpy.init()
    rclpy.spin(Follower(sys.argv[1]))
