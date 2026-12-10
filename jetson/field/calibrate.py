"""Estimate hardware image parameters from a ruler and a stationary FOLLOW clip."""
import argparse
import csv
import math
import statistics


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("decisions", help="CSV from overlay")
    p.add_argument("--distance", type=float, required=True, help="lens to marker plane, metres")
    p.add_argument("--separation", type=float, required=True, help="horizontal marker spacing, metres")
    p.add_argument("--pixels", type=float, required=True, help="same spacing in the 640px source image")
    p.add_argument("--start", type=float, required=True, help="first second of stationary person at 2.65 m")
    p.add_argument("--end", type=float, required=True)
    args = p.parse_args()
    fx = args.distance * args.pixels / args.separation
    with open(args.decisions, newline="") as stream:
        heights = [(int(r["y2"])-int(r["y1"]))/480 for r in csv.DictReader(stream)
                   if r["state"] == "FOLLOW" and args.start <= float(r["capture_s"]) <= args.end]
    if not heights:
        p.error("Selected interval has no FOLLOW boxes at the calibration distance")
    print(f"HORIZONTAL_FOV={2*math.atan(320/fx):.5f}")
    print(f"TARGET_HEIGHT={statistics.median(heights):.5f}")


if __name__ == "__main__":
    main()
