import cv2
import numpy as np
from sort import Sort

from . import config


class PersonTracker:
    def __init__(self):
        cv2.setNumThreads(2)
        self.net = cv2.dnn.readNetFromONNX(str(config.MODEL))
        self.sort = Sort(max_age=config.SORT_MAX_AGE, min_hits=config.SORT_MIN_HITS,
                         iou_threshold=config.SORT_IOU)

    def observations(self, bgr):
        # The camera and model have square image planes.
        size = config.MODEL_INPUT_SIZE
        self.net.setInput(cv2.dnn.blobFromImage(bgr, 1 / 255, (size, size), swapRB=True))
        predictions = self.net.forward("output")[0]
        scores = predictions[:, 4] * predictions[:, 5]   # objectness × COCO person
        people = predictions[(scores >= config.CONFIDENCE) & (predictions[:, 5:].argmax(axis=1) == 0)]
        detections = np.empty((0, 5))
        if len(people):
            boxes = people[:, :4] * (bgr.shape[0] / size)
            boxes[:, :2] -= boxes[:, 2:] / 2
            scores = people[:, 4] * people[:, 5]
            keep = np.asarray(cv2.dnn.NMSBoxes(boxes.tolist(), scores.tolist(),
                                               config.CONFIDENCE, config.NMS_IOU)).ravel()
            boxes[:, 2:] += boxes[:, :2]
            detections = np.column_stack((boxes[keep].clip(0, bgr.shape[0] - 1), scores[keep]))
        tracks = self.sort.update(detections)
        return bool(len(detections) or len(tracks)), tracks

    def observe(self, bgr):
        detected, tracks = self.observations(bgr)
        return detected, max(tracks, key=box_area, default=None)


def box_area(row):
    return (row[2] - row[0]) * (row[3] - row[1])
