"""Optional M2 identity lock using the target's track ID and clothing colors."""
from math import pi

import cv2
import numpy as np

from .config import HORIZONTAL_FOV
from .recovery import LOSS_TIMEOUT_S, Recovery, bearing


def clothing(hsv, track):
    """Normalized color histograms for the shirt and trousers."""
    x, y, right, bottom = track[:4]
    w, h = right - x, bottom - y
    patches = []
    for lo, hi in ((0.20, 0.50), (0.55, 0.85)):
        center = (float(x + w / 2), float(y + (lo + hi) * h / 2))
        size = (max(1, round(0.40 * w)), max(1, round((hi - lo) * h)))
        patch = cv2.getRectSubPix(hsv, size, center)
        hist = cv2.calcHist([patch], [0, 1, 2], None, [8, 4, 4], [0, 180, 0, 256, 0, 256])
        patches.append(hist.ravel() / hist.sum())
    return np.stack(patches)


class TargetLock(Recovery):
    def __init__(self, template=None):
        super().__init__("M2")
        self.active_id = None
        self.template = template
        self.recognizing = template is not None

    def select(self, bgr, tracks, yaw):
        if not len(tracks):
            return None
        if not self.recognizing:
            if self.active_id is None:
                return tracks[0] if len(tracks) == 1 else None
            return next((tr for tr in tracks if tr[4] == self.active_id), None)

        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        prediction = self.projected_bearing() if self.history else None
        scores = []
        for i, tr in enumerate(tracks):
            colors = np.sqrt(self.template * clothing(hsv, tr)).sum(axis=1)
            appearance = (colors[0] + colors[1]) / 2
            angle = yaw + bearing(0.5 - (tr[0] + tr[2]) / (2 * bgr.shape[1]))
            delta = 0 if prediction is None else (angle - prediction + pi) % (2 * pi) - pi
            motion = max(0.0, 1 - abs(delta) / (HORIZONTAL_FOV / 2))
            scores.append((0.85 * appearance + 0.15 * motion, appearance, i))
        scores.sort(reverse=True)
        best, appearance, index = scores[0]
        if appearance < 0.65 or (len(scores) > 1 and best - scores[1][0] < 0.10):
            return None
        return tracks[index]

    def step_tracks(self, bgr, tracks, t, yaw, clearance):
        track = self.select(bgr, tracks, yaw)
        decision = self.step(t, yaw, clearance, track, bgr.shape[1], bgr.shape[0])
        if self.state == "CONFIRM" and self.missing_since is not None and t - self.missing_since >= LOSS_TIMEOUT_S:
            self.state = "TIMEOUT"
            decision = self.state, 0.0, 0.0
        if self.state == "FOLLOW":
            if self.template is None:
                self.template = clothing(cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV), track)
            self.active_id = int(track[4])
            self.recognizing = False
        elif self.state in ("SEARCH", "TIMEOUT"):
            self.recognizing = True
        return track, decision


def frame_decision(controller, camera, bgr, t, yaw, clearance):
    if isinstance(controller, TargetLock):
        detected, tracks = camera.observations(bgr)
        track, decision = controller.step_tracks(bgr, tracks, t, yaw, clearance)
    else:
        detected, track = camera.observe(bgr)
        decision = controller.step(t, yaw, clearance, track, bgr.shape[1], bgr.shape[0])
    return detected, track, decision
