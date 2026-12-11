import json
import os
import sys
from math import isfinite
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
from .target_lock import TargetLock, frame_decision


def to_bgr(image):
    conversions = {"bgra8": (4, cv2.COLOR_BGRA2BGR), "rgba8": (4, cv2.COLOR_RGBA2BGR),
                   "rgb8": (3, cv2.COLOR_RGB2BGR), "bgr8": (3, None)}
    channels, conversion = conversions[image.encoding]
    rows = np.frombuffer(image.data, np.uint8).reshape(image.height, image.step)
    pixels = rows[:, :image.width*channels].reshape(image.height, image.width, channels)
    return cv2.cvtColor(pixels, conversion) if conversion is not None else pixels


class Follower(Node):
    def __init__(self, policy):
        super().__init__("follower")
        self.camera = PersonTracker()
        self.selector = Association(policy) if policy in METHODS else None
        if policy == "M2-lock":
            self.controller = TargetLock()
        else:
            self.controller = Recovery("M2" if self.selector else policy, confirm_switch=bool(self.selector))
        self.gap = self.declare_parameter("image_gap_s", 0.0).value
        self.last_stamp = None
        if self.selector:
            self.decisions = (Path(os.environ["RUN_DIR"]) / "candidates.jsonl").open("w", buffering=1)
        self.create_service(FollowFrame, "follow_frame", self.on_frame)

    def reset_controller(self):
        if isinstance(self.controller, TargetLock):
            self.controller = TargetLock(template=self.controller.appearance.template)
        else:
            self.controller = Recovery(self.controller.policy, confirm_switch=bool(self.selector))

    def on_frame(self, request, response):
        image = request.image
        stamp = image.header.stamp
        t = stamp.sec + stamp.nanosec * 1e-9
        if self.gap and self.last_stamp is not None and not 0 < t-self.last_stamp <= self.gap:
            self.camera.reset_tracks()
            self.reset_controller()
        self.last_stamp = t
        started = perf_counter()
        bgr = to_bgr(image)
        if self.controller.policy != "M0" and not isfinite(request.yaw):
            self.reset_controller()
            response.state, response.track_id = "WAIT_YAW", -1
            return response
        if self.selector:
            response.detected, tracks = self.camera.observations(bgr)
            predicted = self.controller.projected_bearing() if self.controller.history else None
            track, reason, candidates = self.selector.select(bgr, tracks, request.yaw, predicted)
            hold = reason in ("weak-appearance", "small-margin")
            self.decisions.write(json.dumps(dict(t=round(t, 3), reason=reason, predicted_bearing=predicted, candidates=candidates,
                                                 selected=int(track[4]) if track is not None else -1)) + "\n")
            decision = self.controller.step(t, request.yaw, request.front_clearance, track, image.width, image.height, hold)
        else:
            response.detected, track, decision = frame_decision(
                self.controller, self.camera, bgr, t, request.yaw, request.front_clearance)
        response.inference_ms = (perf_counter() - started) * 1000
        state, linear, angular = decision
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
