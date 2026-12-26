"""Gymnasium environment. Coordinates in code are (row, column)."""
from collections import deque
from dataclasses import dataclass
import random

import gymnasium as gym
from gymnasium import spaces

HEIGHT, WIDTH, LIMIT = 7, 10, 100
DIRECTIONS = ((-1, 0), (0, 1), (1, 0), (0, -1))
ACTIONS = ("north", "east", "south", "west")


@dataclass(frozen=True)
class Layout:
    rows: tuple[str, ...]

    def __post_init__(self):
        if len(self.rows) != HEIGHT or any(len(row) != WIDTH for row in self.rows):
            raise ValueError("The floor must be 7 rows by 10 columns.")
        chars = "".join(self.rows)
        if set(chars) - set(".#SPD") or any(chars.count(k) != 1 for k in "SPD"):
            raise ValueError("Use one each of S, P and D; other tiles must be . or #.")
        if self.path(self.mark("S"), self.mark("P")) is None or self.path(self.mark("P"), self.mark("D")) is None:
            raise ValueError("Unreachable mission: connect start, pickup and delivery.")

    def mark(self, char):
        for r, row in enumerate(self.rows):
            if char in row:
                return r, row.index(char)
        raise ValueError(char)

    def move(self, pos, action):
        dr, dc = DIRECTIONS[action]
        r, c = pos[0] + dr, pos[1] + dc
        return (r, c) if 0 <= r < HEIGHT and 0 <= c < WIDTH and self.rows[r][c] != "#" else pos

    def path(self, origin, target):
        queue, parent = deque([origin]), {origin: None}
        while queue:
            p = queue.popleft()
            if p == target:
                actions = []
                while parent[p] is not None:
                    p, action = parent[p]
                    actions.append(action)
                return actions[::-1]
            for a in range(4):
                q = self.move(p, a)
                if q not in parent:
                    parent[q] = p, a
                    queue.append(q)
        return None

    def reference(self):
        return self.path(self.mark("S"), self.mark("P")) + self.path(self.mark("P"), self.mark("D"))


def floor(seed=11):
    """Three rack banks; one random cross-aisle per bank, open perimeter."""
    rng = random.Random(seed)
    grid = [["."] * WIDTH for _ in range(HEIGHT)]
    for col in (2, 5, 7):
        gate = rng.choice((1, 2, 3, 4, 5))
        for row in range(1, HEIGHT - 1):
            if row != gate:
                grid[row][col] = "#"
    grid[rng.choice((1, 3, 5))][0] = "S"
    grid[rng.choice((1, 3, 5))][9] = "P"
    grid[6][rng.choice((1, 2, 3))] = "D"
    return Layout(tuple("".join(x) for x in grid))


class Warehouse(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, layout, limit=LIMIT):
        self.layout, self.limit = layout, limit
        if limit <= 0:
            raise ValueError("The episode limit must be positive.")
        self.action_space = spaces.Discrete(4)
        self.observation_space = spaces.Discrete(2 * HEIGHT * WIDTH)
        self.start, self.pickup, self.delivery = (layout.mark(m) for m in "SPD")
        self.done = True

    @property
    def state(self):
        return int(self.loaded) * WIDTH * HEIGHT + self.pos[0] * WIDTH + self.pos[1]

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self.pos, self.loaded, self.steps, self.done = self.start, False, 0, False
        return self.state, {}

    def step(self, action):
        if self.done:
            raise RuntimeError("Reset before stepping a finished episode.")
        if not self.action_space.contains(action):
            raise ValueError("Unknown action.")
        old = self.pos
        self.pos = self.layout.move(old, action)
        self.steps += 1
        event, reward = ("collision", -2) if self.pos == old else ("move", -1)
        if not self.loaded and self.pos == self.pickup:
            self.loaded, event, reward = True, "pickup", 8
        terminal = self.loaded and self.pos == self.delivery
        if terminal:
            event, reward = "deliver", 25
        truncated = self.steps >= self.limit and not terminal
        self.done = bool(terminal or truncated)
        return self.state, reward, bool(terminal), truncated, {"event": event}
