"""M2 with track identity during following and clothing-based reacquisition."""
from .association import Association, clothing_features
from .recovery import LOSS_TIMEOUT_S, Recovery


class TargetLock(Recovery):
    def __init__(self, template=None):
        super().__init__("M2", confirm_switch=True)
        self.active_id = None
        self.appearance = Association("shirt-pants")
        self.appearance.template = template
        self.recognizing = template is not None  # New SORT tracks after a camera gap.

    def step_tracks(self, t, yaw, clearance, tracks, width, height, features):
        if self.recognizing:
            bearing = self.projected_bearing() if self.history else None
            track, _, _ = self.appearance.select_features(tracks, features(), width, yaw, bearing)
        elif self.active_id is None:
            track = tracks[0] if len(tracks) == 1 else None
        else:
            track = next((tr for tr in tracks if tr[4] == self.active_id), None)

        decision = self.step(t, yaw, clearance, track, width, height)
        if self.state == "CONFIRM" and self.missing_since is not None and t-self.missing_since >= LOSS_TIMEOUT_S:
            self.state = "TIMEOUT"
            decision = self.state, 0., 0.
        if self.state == "FOLLOW":
            if self.appearance.template is None:
                self.appearance.template = next(feat for tr, feat in zip(tracks, features())
                                                if tr[4] == track[4])
            self.active_id = int(track[4])
            self.recognizing = False
        elif self.state in ("SEARCH", "TIMEOUT"):
            self.recognizing = True
        return track, decision


def frame_decision(controller, camera, bgr, t, yaw, clearance):
    height, width = bgr.shape[:2]
    if isinstance(controller, TargetLock):
        detected, tracks = camera.observations(bgr)
        track, decision = controller.step_tracks(t, yaw, clearance, tracks, width, height,
                                                lambda: clothing_features(bgr, tracks))
    else:
        detected, track = camera.observe(bgr)
        decision = controller.step(t, yaw, clearance, track, width, height)
    return detected, track, decision
