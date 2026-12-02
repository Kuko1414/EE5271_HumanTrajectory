from dataclasses import dataclass
from math import pi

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


FORMAL = {
    "left": Scenario(turn=1, duration=2.04),
    "right": Scenario(turn=-1, duration=2.04),
    "short": Scenario(duration=0.84),
    "long": Scenario(duration=2.4),
    "normal": Scenario(),
}
PILOTS = {"pilot": Scenario(duration=1.44), "pilot-turn": Scenario(turn=-1, duration=2.28)}
