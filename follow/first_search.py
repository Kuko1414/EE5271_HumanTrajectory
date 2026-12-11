"""Keep the first search direction until the next confirmed track or timeout."""


class FirstSearch:
    def __init__(self):
        self.seen = False
        self.loss = None
        self.side = ""

    def update(self, state, w, capture):
        if state in ("FOLLOW", "TIMEOUT", "STOPPED"):
            self.seen, self.loss, self.side = state == "FOLLOW", None, ""
        elif state not in ("WAIT", "CONFIRM", "SEARCH", "HOLD_ID"):
            # Missing telemetry hides the arrow without starting a new episode.
            return "", False
        if self.seen and self.loss is None and state == "WAIT":
            self.loss = capture
        first = self.seen and state == "SEARCH" and not self.side and w != 0
        if first:
            self.side = "LEFT" if w > 0 else "RIGHT"
        return self.side, first
