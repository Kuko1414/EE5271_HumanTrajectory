from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models/yolov5s-v6-160.onnx"
FRAME_MS = 120
HORIZONTAL_FOV = 1.04
WHEEL_RADIUS = 0.045
AXLE_LENGTH = 0.19
CONFIDENCE = 0.15
TARGET_HEIGHT = 0.65       # Fraction of the image height at the desired range
DESIRED_RANGE = 2.65       # Evaluator only, metres between base and pedestrian
UNSAFE_RANGE = 0.85
FRONT_STOP = 0.38
POLICIES = ("M0", "M1", "M2")
