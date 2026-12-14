"""Following, confirmation and search behavior shared by all policies."""
from collections import deque
from math import atan, tan

from .config import FRONT_STOP, HORIZONTAL_FOV, TARGET_HEIGHT

LOSS_TIMEOUT_S = 8.0


def bearing(error):
    """Horizontal angle from the camera center, positive to the left."""
    return atan(2 * error * tan(HORIZONTAL_FOV / 2))


class Recovery:
    def __init__(self, policy):
        self.policy = policy
        self.history = deque(maxlen=6)
        self.state = "WAIT"
        self.acquired = False
        self.missing_since = None
        self.confirm_frames = 0
        self.confirm_id = None

    def projected_bearing(self):
        first_t, first = self.history[0]
        last_t, last = self.history[-1]
        velocity = (last - first) / (last_t - first_t) if last_t > first_t else 0
        return last + 0.4 * velocity

    def step(self, t, yaw, clearance, track, width, height):
        if track is None:
            return self.search(t, yaw)

        x1, y1, x2, y2, identity = track
        if self.state != "FOLLOW":
            if not self.confirm_frames or identity != self.confirm_id:
                self.confirm_start = t
                self.confirm_frames = 0
            self.confirm_id = identity
            self.confirm_frames += 1
            if self.confirm_frames < 3 or t - self.confirm_start < 0.2:
                self.state = "CONFIRM"
                return self.state, 0.0, 0.0
            self.state = "FOLLOW"
            self.acquired = True
            self.missing_since = None
            self.history.clear()

        error = 0.5 - (x1 + x2) / (2 * width)
        angle = bearing(error)
        if self.policy != "M0":
            self.history.append((t, yaw + angle))
        angular = max(-0.16, min(0.16, 1.3 * angle))
        size_error = TARGET_HEIGHT - (y2 - y1) / height
        linear = 0.0
        if size_error > 0.015 and abs(error) < 0.25 and clearance >= FRONT_STOP:
            linear = min(0.22, 3.2 * size_error)
        return self.state, linear, angular

    def search(self, t, yaw):
        self.confirm_frames = 0
        self.state = "WAIT"
        if not self.acquired:
            return self.state, 0.0, 0.0
        if self.missing_since is None:
            self.missing_since = t
            self.origin = yaw
            self.first_sign = -1 if self.policy == "M2" and self.projected_bearing() < yaw else 1
            self.reversed = self.finished_scan = False

        age = t - self.missing_since
        angular = 0.0
        if age >= LOSS_TIMEOUT_S:
            self.state = "TIMEOUT"
        elif age >= 0.36 and self.policy != "M0":
            offset = (yaw - self.origin) * self.first_sign
            self.reversed |= offset >= 0.88
            self.finished_scan |= self.reversed and offset <= -0.88
            if self.finished_scan:
                self.state = "TIMEOUT"
            else:
                self.state = "SEARCH"
                angular = 0.55 * self.first_sign * (-1 if self.reversed else 1)
        return self.state, 0.0, angular
