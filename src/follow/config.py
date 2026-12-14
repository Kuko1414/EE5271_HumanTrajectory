"""Detector, camera and robot settings shared by the simulator and Jetson."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "models/yolov5s-v6-160.onnx"
MODEL_INPUT_SIZE = 160
CONFIDENCE = 0.15
NMS_IOU = 0.45
SORT_MAX_AGE = 3
SORT_MIN_HITS = 1
SORT_IOU = 0.25

HORIZONTAL_FOV = float(os.getenv("HORIZONTAL_FOV", "1.04"))
TARGET_HEIGHT = 0.65
FRONT_STOP = 0.38
FRAME_MS = 120
WHEEL_RADIUS = 0.045
AXLE_LENGTH = 0.19
DESIRED_RANGE = 2.65
UNSAFE_RANGE = 0.85
POLICIES = ("M0", "M1", "M2", "M2-lock")
