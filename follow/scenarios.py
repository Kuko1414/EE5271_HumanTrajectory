from dataclasses import dataclass
from math import atan2, hypot, pi

START = 3.6


@dataclass(frozen=True)
class Scenario:
    turn: int = 0             # +1 left, -1 right
    duration: float = 0.0
    lateral_speed: float = 1.75

    @property
    def end(self):
        return round(START + self.duration, 2)

    def pose(self, t):
        side_time = min(max(t - START, 0.0), self.duration) if self.turn else 0.0
        x = 2.65 + 0.12 * (t - side_time)
        if self.turn:
            x -= 0.07 * max(0.0, t - self.end)
        y = self.turn * self.lateral_speed * side_time
        heading = self.turn * pi / 2 if self.turn and START <= t < self.end else 0.0
        travelled = x - 2.65 + abs(y)
        return x, y, heading, travelled

    def screen_y(self, t):
        return 0.0 if not self.turn and START <= t < self.end else 5.0


@dataclass(frozen=True)
class Crossing(Scenario):
    start_side: int = 1       # +1 starts on the left, then crosses to the right
    offset: float = 0.98

    def pose(self, t):
        outward_speed = self.offset / 0.72
        outward = min(max(t - 2.16, 0.0), 0.72)
        across = min(max(t - 2.88, 0.0), 1.92)
        y = self.start_side * (outward_speed * outward - 0.90 * across)
        vy = 0.0
        if 2.16 <= t < 2.88:
            vy = self.start_side * outward_speed
        elif 2.88 <= t < 4.80:
            vy = -self.start_side * 0.90
        travelled = (0.12 * (t - outward - across) + hypot(0.12, outward_speed) * outward
                     + hypot(0.12, 0.90) * across)
        return 2.65 + 0.12 * t, y, atan2(vy, 0.12), travelled


FORMAL = {
    "left": Scenario(turn=1, duration=2.04),
    "right": Scenario(turn=-1, duration=2.04),
    "short": Scenario(duration=0.84),
    "long": Scenario(duration=2.4),
    "normal": Scenario(),
}
PILOTS = {"pilot": Scenario(duration=1.44), "pilot-turn": Scenario(turn=-1, duration=2.28)}
CROSSINGS = {"cross-right": Crossing(duration=1.20), "cross-left": Crossing(duration=1.20, start_side=-1)}
CROSSING_PILOTS = {"pilot-cross-right": Crossing(duration=0.96),
                   "pilot-cross-left": Crossing(duration=0.96, start_side=-1)}
