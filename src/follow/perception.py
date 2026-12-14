import cv2
import numpy as np

from . import config
from .sort import Sort


class PersonTracker:
    def __init__(self):
        cv2.setNumThreads(2)
        self.net = cv2.dnn.readNetFromONNX(str(config.MODEL))
        self.reset_tracks()

    def reset_tracks(self):
        self.sort = Sort(max_age=config.SORT_MAX_AGE, min_hits=config.SORT_MIN_HITS,
                         iou_threshold=config.SORT_IOU)

    def observations(self, bgr):
        size = config.MODEL_INPUT_SIZE
        height, width = bgr.shape[:2]
        scale = size / max(height, width)
        w, h = round(width * scale), round(height * scale)
        left, top = (size-w)//2, (size-h)//2
        image = cv2.resize(bgr, (w, h))
        if (w, h) != (size, size):
            image = cv2.copyMakeBorder(image, top, size-h-top, left, size-w-left,
                                       cv2.BORDER_CONSTANT, value=(114, 114, 114))
        self.net.setInput(cv2.dnn.blobFromImage(image, 1 / 255, (size, size), swapRB=True))
        predictions = self.net.forward("output")[0]
        scores = predictions[:, 4] * predictions[:, 5]   # objectness × COCO person
        people = predictions[(scores >= config.CONFIDENCE) & (predictions[:, 5:].argmax(axis=1) == 0)]
        detections = np.empty((0, 5))
        if len(people):
            boxes = people[:, :4].copy()
            boxes[:, 0] -= left
            boxes[:, 1] -= top
            boxes[:, 0::2] *= width / w
            boxes[:, 1::2] *= height / h
            boxes[:, :2] -= boxes[:, 2:] / 2
            scores = people[:, 4] * people[:, 5]
            keep = np.asarray(cv2.dnn.NMSBoxes(boxes.tolist(), scores.tolist(),
                                               config.CONFIDENCE, config.NMS_IOU)).ravel()
            boxes[:, 2:] += boxes[:, :2]
            boxes = boxes[keep]
            boxes[:, 0::2] = boxes[:, 0::2].clip(0, width - 1)
            boxes[:, 1::2] = boxes[:, 1::2].clip(0, height - 1)
            valid = (boxes[:, 2] > boxes[:, 0]) & (boxes[:, 3] > boxes[:, 1])
            detections = np.column_stack((boxes[valid], scores[keep][valid]))
        tracks = self.sort.update(detections)
        return bool(len(detections) or len(tracks)), tracks

    def observe(self, bgr):
        detected, tracks = self.observations(bgr)
        return detected, max(tracks, key=box_area, default=None)


def box_area(row):
    return (row[2] - row[0]) * (row[3] - row[1])
