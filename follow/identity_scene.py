"""Scripted two-walker swap and evaluator-only identity metrics."""
from dataclasses import dataclass
from itertools import groupby
from math import atan2, hypot

from .config import FRAME_MS
from .scenarios import START

GREEN, BLUE = (0.25, 0.55, 0.20), (0.24, 0.25, 0.50)
RUST, GOLD = (0.75, 0.13, 0.09), (0.72, 0.47, 0.08)
OUTFITS = {"different": (RUST, GOLD), "same-shirt": (GREEN, GOLD), "identical": (GREEN, BLUE)}
METHODS = ("largest", "shirt", "shirt-pants")


def path_pose(waypoints, t, side):
    walked = 0.
    for (start, x0, y0), (end, x1, y1) in zip(waypoints, waypoints[1:]):
        dx, dy = x1-x0, side*(y1-y0)
        length = hypot(dx, dy)
        if t <= end:
            f = (t-start)/(end-start)
            return x0+dx*f, side*y0+dy*f, atan2(dy, dx), walked+length*f
        walked += length
    return x1, side*y1, 0., walked


@dataclass(frozen=True)
class Swap:
    outfit: str
    side: int                 # B exits on the left for +1
    end: float = 5.40         # scripted screen removal, A's reference time

    def pose(self, t):
        return path_pose(((0,2.65,0), (2.64,2.97,0), (3.60,3.08,.30),
                          (4.56,3.20,-.42), (20,5.05,-.42)), t, self.side)

    def other_pose(self, t):
        return path_pose(((0,2.30,-2.70), (2.52,2.30,-2.70),
                          (4.44,2.30,.62), (20,4.17,.62)), t, self.side)

    def screen_y(self, t):
        if START <= t < 4.32:
            return 0.
        if 4.32 <= t < self.end:
            return -self.side*.60
        return 5.


SWAPS = {f"swap-{outfit}-{direction}": Swap(outfit, side)
         for outfit in OUTFITS for direction, side in (("left",1), ("right",-1))}
SWAP_PILOTS = {f"pilot-{name}": Swap(route.outfit, route.side, 5.16) for name, route in SWAPS.items()}


def overlap(box, truth):
    if truth is None:
        return 0.
    l, t, r, b = box
    x, y, x2, y2 = truth
    inter = max(0,min(r,x2)-max(l,x)) * max(0,min(b,y2)-max(t,y))
    return inter / ((r-l)*(b-t) + (x2-x)*(y2-y) - inter) if inter else 0.


def match_person(box, a, b):
    ia, ib = overlap(box, a), overlap(box, b)
    if max(ia, ib) < .25 or abs(ia-ib) < .10:
        return "unknown"
    return "A" if ia > ib else "B"


def identity_score(rows, route):
    window = [r for r in rows if START <= r["t"] <= round(route.end+12, 2)]
    def first_confirmed(actor, start):
        samples = (r for r in window if r["t"] >= start)
        for valid, block in groupby(samples, lambda r: r["state"]=="FOLLOW" and r["actor"]==actor):
            if valid:
                block = list(block)
                if len(block) >= 3 and block[2]["t"]-block[0]["t"] >= .2:
                    return block[0]["t"]
        return None
    wrong = first_confirmed("B", START)
    correct = first_confirmed("A", route.end)
    outcome = "wrong" if wrong is not None else "correct" if correct is not None else "unconfirmed"
    return dict(outcome=outcome, delay_s=round(correct-route.end, 2) if outcome=="correct" else None,
                first_a_s=correct, first_b_s=wrong, hold_s=round(sum(r["state"]=="HOLD_ID" for r in window)*FRAME_MS/1000,2),
                collision=any(r["collision"] for r in rows), unsafe=any(r["unsafe"] for r in rows))
