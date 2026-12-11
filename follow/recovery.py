from collections import deque
from math import atan, tan

from .config import FRONT_STOP, HORIZONTAL_FOV, TARGET_HEIGHT

LOSS_TIMEOUT_S = 8.0


class Recovery:
    def __init__(self, policy, confirm_switch=False):
        self.policy = policy
        self.confirm_switch = confirm_switch
        self.history = deque(maxlen=6)
        self.state = "WAIT"
        self.acquired = False
        self.missing_since = None
        self.confirm_frames = 0
        self.confirm_id = None
        self.first_sign = 1
        self.reversed = False

    def projected_bearing(self):
        last_t, last_bearing = self.history[-1]
        if self.policy == "M2-last":
            return last_bearing
        first_t, first_bearing = self.history[0]
        velocity = (last_bearing - first_bearing) / (last_t - first_t) if last_t > first_t else 0
        return last_bearing + 0.4 * velocity

    def search_direction(self, yaw):
        if self.policy == "M1":
            return 1
        return 1 if self.projected_bearing() >= yaw else -1

    def step(self, t, yaw, clearance, track, width, height, hold=False):
        linear = angular = 0.0
        if track is not None:
            x1, y1, x2, y2, identity = track
            error = 0.5 - (x1 + x2) / (2 * width)     # Left of centre is positive.
            bearing = atan(2 * error * tan(HORIZONTAL_FOV / 2))
            if self.state != "FOLLOW" or (self.confirm_switch and identity != self.confirm_id):
                if self.confirm_frames == 0 or identity != self.confirm_id:
                    self.confirm_start = t
                    self.confirm_frames = 0
                self.confirm_id = identity
                self.confirm_frames += 1
                self.state = "CONFIRM"
                if self.confirm_frames >= 3 and t - self.confirm_start >= 0.2:
                    self.state = "FOLLOW"
                    self.acquired = True
                    self.missing_since = None
                    self.history.clear()
            if self.state == "FOLLOW":
                if self.policy != "M0":
                    self.history.append((t, yaw + bearing))
                angular = max(-0.16, min(0.16, 1.3 * bearing))
                size_error = TARGET_HEIGHT - (y2 - y1) / height
                if size_error > 0.015 and abs(error) < 0.25 and clearance >= FRONT_STOP:
                    linear = min(0.22, 3.2 * size_error)
            return self.state, linear, angular

        self.confirm_frames = 0
        self.state = "HOLD_ID" if hold else "WAIT"
        if not self.acquired:
            return self.state, linear, angular
        if self.missing_since is None:
            self.missing_since = t
            self.origin = yaw
            if self.policy != "M0":
                self.first_sign = self.search_direction(yaw)
            self.reversed = False
            self.finished_scan = False
        age = t - self.missing_since
        if hold:
            self.state = "HOLD_ID"
        elif age >= LOSS_TIMEOUT_S:
            self.state = "TIMEOUT"
        elif age >= 0.36 and self.policy != "M0":
            offset = (yaw - self.origin) * self.first_sign
            if offset >= 0.88:
                self.reversed = True
            self.finished_scan |= self.reversed and offset <= -0.88
            if self.finished_scan:
                self.state = "TIMEOUT"
            else:
                self.state = "SEARCH"
                angular = 0.55 * self.first_sign * (-1 if self.reversed else 1)
        return self.state, linear, angular
