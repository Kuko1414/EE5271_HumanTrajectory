import json
import os
import sys
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np
import rclpy
from recovery_interfaces.srv import FollowFrame
from rclpy.node import Node

from .association import Association
from .identity_scene import METHODS
from .perception import PersonTracker
from .recovery import Recovery


class Follower(Node):
    def __init__(self, policy):
        super().__init__("follower")
        self.camera = PersonTracker()
        self.selector = Association(policy) if policy in METHODS else None
        self.controller = Recovery("M2" if self.selector else policy, confirm_switch=bool(self.selector))
        if self.selector:
            self.decisions = (Path(os.environ["RUN_DIR"]) / "candidates.jsonl").open("w", buffering=1)
        self.create_service(FollowFrame, "follow_frame", self.on_frame)

    def on_frame(self, request, response):
        image = request.image
        stamp = image.header.stamp
        t = stamp.sec + stamp.nanosec * 1e-9
        bgra = np.frombuffer(image.data, np.uint8).reshape(image.height, image.width, 4)
        started = perf_counter()
        bgr = cv2.cvtColor(bgra, cv2.COLOR_BGRA2BGR)
        hold = False
        if self.selector:
            response.detected, tracks = self.camera.observations(bgr)
            predicted = self.controller.projected_bearing() if self.controller.history else None
            track, reason, candidates = self.selector.select(bgr, tracks, request.yaw, predicted)
            hold = reason in ("weak-appearance", "small-margin")
            self.decisions.write(json.dumps(dict(t=round(t, 3), reason=reason, predicted_bearing=predicted, candidates=candidates,
                                                 selected=int(track[4]) if track is not None else -1)) + "\n")
        else:
            response.detected, track = self.camera.observe(bgr)
        response.inference_ms = (perf_counter() - started) * 1000
        state, linear, angular = self.controller.step(
            t, request.yaw, request.front_clearance, track, image.width, image.height, hold)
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
