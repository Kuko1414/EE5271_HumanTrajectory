import cv2
import numpy as np
from sort import Sort

from .settings import CONFIDENCE, MODEL


class PersonTracker:
    def __init__(self):
        cv2.setNumThreads(2)
        self.net = cv2.dnn.readNetFromONNX(str(MODEL))
        self.sort = Sort(max_age=3, min_hits=1, iou_threshold=0.25)

    def observe(self, bgr):
        # The camera and model have square image planes.
        self.net.setInput(cv2.dnn.blobFromImage(bgr, 1 / 255, (160, 160), swapRB=True))
        predictions = self.net.forward("output")[0]
        scores = predictions[:, 4] * predictions[:, 5]   # objectness × COCO person
        people = predictions[(scores >= CONFIDENCE) & (predictions[:, 5:].argmax(axis=1) == 0)]
        detections = np.empty((0, 5))
        if len(people):
            boxes = people[:, :4] * (bgr.shape[0] / 160)
            boxes[:, :2] -= boxes[:, 2:] / 2
            scores = people[:, 4] * people[:, 5]
            keep = np.asarray(cv2.dnn.NMSBoxes(boxes.tolist(), scores.tolist(), CONFIDENCE, 0.45)).ravel()
            boxes[:, 2:] += boxes[:, :2]
            detections = np.column_stack((boxes[keep].clip(0, bgr.shape[0] - 1), scores[keep]))
        tracks = self.sort.update(detections)
        if len(tracks):
            track = max(tracks, key=lambda row: (row[2] - row[0]) * (row[3] - row[1]))
            return True, track
        return bool(len(detections)), None
