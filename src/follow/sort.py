"""
    SORT: A Simple, Online and Realtime Tracker
    Copyright (C) 2016-2020 Alex Bewley alex@bewley.ai

    This program is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.

    This program is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
    GNU General Public License for more details.

    You should have received a copy of the GNU General Public License
    along with this program.  If not, see <http://www.gnu.org/licenses/>.
"""
# Adapted from https://github.com/abewley/sort/blob/2236dff/sort.py
# Course version keeps the Kalman model and IoU assignment for person boxes.
import numpy as np
from filterpy.kalman import KalmanFilter
from scipy.optimize import linear_sum_assignment


def measurement(box):
    """Convert corner coordinates to center, area and aspect ratio."""
    x1, y1, x2, y2 = box[:4]
    w, h = x2 - x1, y2 - y1
    return np.array([x1 + w / 2, y1 + h / 2, w * h, w / h]).reshape(4, 1)


class Track:
    def __init__(self, identity, box):
        self.id = identity
        self.missed = self.streak = 0
        # Constant velocity in x, y and area, with a fixed aspect ratio.
        kf = self.filter = KalmanFilter(dim_x=7, dim_z=4)
        kf.F[:3, 4:] = np.eye(3)
        kf.H[:, :4] = np.eye(4)
        kf.R[2:, 2:] *= 10
        kf.P[4:, 4:] *= 1000
        kf.P *= 10
        kf.Q[6, 6] *= 0.01
        kf.Q[4:, 4:] *= 0.01
        kf.x[:4] = measurement(box)

    def box(self):
        x, y, area, ratio = self.filter.x[:4, 0]
        w = np.sqrt(area * ratio)
        h = area / w
        return [x - w / 2, y - h / 2, x + w / 2, y + h / 2]

    def predict(self):
        state = self.filter.x
        if state[6, 0] + state[2, 0] <= 0:
            state[6, 0] = 0
        self.filter.predict()
        if self.missed:
            self.streak = 0
        self.missed += 1
        return self.box()

    def update(self, box):
        self.filter.update(measurement(box))
        self.missed = 0
        self.streak += 1


def match(detections, predictions, threshold):
    """Assign detections to predicted boxes by intersection over union."""
    if not len(detections) or not predictions:
        return []
    a = detections[:, None, :4]
    b = np.asarray(predictions)[None, :, :]
    overlap = np.minimum(a[:, :, 2:], b[:, :, 2:]) - np.maximum(a[:, :, :2], b[:, :, :2])
    intersection = np.maximum(overlap, 0).prod(axis=2)
    area_a = (a[:, :, 2:] - a[:, :, :2]).prod(axis=2)
    area_b = (b[:, :, 2:] - b[:, :, :2]).prod(axis=2)
    iou = intersection / (area_a + area_b - intersection)
    pairs = iou > threshold
    if pairs.sum(axis=1).max() == pairs.sum(axis=0).max() == 1:
        return list(zip(*np.where(pairs)))
    return [(i, j) for i, j in zip(*linear_sum_assignment(-iou)) if iou[i, j] >= threshold]


class Sort:
    def __init__(self, max_age, min_hits, iou_threshold):
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        self.tracks = []
        self.frame = 0
        self.next_id = 1

    def update(self, detections):
        self.frame += 1
        predictions = [track.predict() for track in self.tracks]
        assigned = set()
        for i, j in match(detections, predictions, self.iou_threshold):
            self.tracks[j].update(detections[i])
            assigned.add(i)
        for i, box in enumerate(detections):
            if i not in assigned:
                self.tracks.append(Track(self.next_id, box))
                self.next_id += 1
        self.tracks = [tr for tr in self.tracks if tr.missed <= self.max_age]
        visible = [[*tr.box(), tr.id] for tr in reversed(self.tracks)
                   if tr.missed == 0 and (tr.streak >= self.min_hits or self.frame <= self.min_hits)]
        return np.asarray(visible, dtype=float).reshape(-1, 5)
