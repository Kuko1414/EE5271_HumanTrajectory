"""Enrol the first visible walker, then select among fresh SORT tracks."""
from math import atan, pi, tan

import cv2
import numpy as np

from .config import HORIZONTAL_FOV
from .perception import box_area

MIN_APPEARANCE = 0.65
MIN_MARGIN = 0.10


def clothing(hsv, track):
    x, y, right, bottom = track[:4]
    w, h = right - x, bottom - y
    bands = []
    for lo, hi in ((0.20, 0.50), (0.55, 0.85)):
        center = (float(x + w / 2), float(y + (lo + hi) * h / 2))
        patch = cv2.getRectSubPix(hsv, (max(1, round(.40*w)), max(1, round((hi-lo)*h))), center)
        hist = cv2.calcHist([patch], [0, 1, 2], None, [8, 4, 4], [0, 180, 0, 256, 0, 256])
        bands.append(hist.ravel() / hist.sum())
    return np.stack(bands)


def clothing_features(bgr, tracks):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    return [clothing(hsv, track) for track in tracks]


class Association:
    def __init__(self, method):
        self.method = method
        self.enrolment = []
        self.initial_id = None
        self.template = None

    def select(self, bgr, tracks, yaw, predicted):
        return self.select_features(tracks, clothing_features(bgr, tracks), bgr.shape[1], yaw, predicted)

    def select_features(self, tracks, features, width, yaw, predicted):
        candidates = [dict(id=int(tr[4]), box=[int(v) for v in tr[:4]]) for tr in tracks]
        if self.template is None:
            if len(tracks) != 1 or tracks[0][4] != self.initial_id:
                self.enrolment.clear()
            if len(tracks) == 1:
                self.initial_id = tracks[0][4]
                self.enrolment.append(features[0])
            if len(self.enrolment) < 9:
                return None, "enrolling", candidates
            self.template = np.mean(self.enrolment, axis=0)
        if not len(tracks):
            return None, "no-track", candidates

        for tr, feat, c in zip(tracks, features, candidates):
            shirt, pants = np.sqrt(self.template * feat).sum(axis=1)
            error = 0.5 - (tr[0] + tr[2]) / (2 * width)
            bearing = yaw + atan(2 * error * tan(HORIZONTAL_FOV / 2))
            delta = 0. if predicted is None else (bearing - predicted + pi) % (2*pi) - pi
            motion = max(0., 1 - abs(delta)/(HORIZONTAL_FOV/2))
            app = shirt if self.method == "shirt" else (shirt + pants) / 2
            c.update(shirt=float(shirt), pants=float(pants), motion=motion, appearance=float(app),
                     score=float(.85*app + .15*motion), area=float(box_area(tr)))
        if self.method == "largest":
            return max(tracks, key=box_area), "largest", candidates
        order = sorted(range(len(tracks)), key=lambda i: candidates[i]["score"], reverse=True)
        best = candidates[order[0]]
        if best["appearance"] < MIN_APPEARANCE:
            return None, "weak-appearance", candidates
        if len(order) > 1 and best["score"] - candidates[order[1]]["score"] < MIN_MARGIN:
            return None, "small-margin", candidates
        return tracks[order[0]], "accepted", candidates
