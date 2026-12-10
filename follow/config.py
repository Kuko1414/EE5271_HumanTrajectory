import os
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
_values = {**dotenv_values(ROOT / ".env.example"), **dotenv_values(ROOT / ".env"), **os.environ}

MODEL = ROOT / _values["MODEL_PATH"]
MODEL_INPUT_SIZE = int(_values["MODEL_INPUT_SIZE"])
CONFIDENCE = float(_values["DETECTION_CONFIDENCE"])
NMS_IOU = float(_values["NMS_IOU"])
SORT_MAX_AGE = int(_values["SORT_MAX_AGE"])
SORT_MIN_HITS = int(_values["SORT_MIN_HITS"])
SORT_IOU = float(_values["SORT_IOU"])
TARGET_HEIGHT = float(_values["TARGET_HEIGHT"])
FRONT_STOP = float(_values["FRONT_STOP"])
DESIRED_RANGE = float(_values["DESIRED_RANGE"])
UNSAFE_RANGE = float(_values["UNSAFE_RANGE"])

# Sensor timing and geometry of sim/worlds/follow.wbt.
FRAME_MS = 120
HORIZONTAL_FOV = float(_values.get("HORIZONTAL_FOV", 1.04))
WHEEL_RADIUS = 0.045
AXLE_LENGTH = 0.19
POLICIES = ("M0", "M1", "M2")
