"""Independent per-floor training and greedy replay."""
import numpy as np
from .env import Warehouse, WIDTH, HEIGHT, ACTIONS, LIMIT

ALPHA, GAMMA = 0.22, 0.97
TRAIN_EPISODES = 650
TRAIN_SEEDS = (7, 31, 73)
LAYOUT_SEEDS = (11, 23, 47)


def train(layout, seed=7, episodes=TRAIN_EPISODES):
    rng = np.random.default_rng(seed)
    env = Warehouse(layout)
    q = np.zeros((WIDTH * HEIGHT * 2, 4))
    history = []
    n = 0
    transitions = [[] for _ in range(WIDTH * HEIGHT * 2)]
    # Cache the deterministic environment kernel; limits are handled by the loop.
    for phase in (0, 1):
        for r, row in enumerate(layout.rows):
            for c, cell in enumerate(row):
                if cell == "#":
                    continue
                env.reset()
                env.pos, env.loaded = (r, c), bool(phase)
                i = env.state
                for act in range(4):
                    env.pos, env.loaded, env.done, env.steps = (r, c), bool(phase), False, 0
                    nxt, reward, end, _, _ = env.step(act)
                    transitions[i].append((nxt, reward, end))
    for ep in range(episodes):
        s, _ = env.reset()
        total = 0
        eps = max(0.04, 0.95 * np.exp(-4.5 * ep / max(1, episodes)))
        for t in range(1, LIMIT + 1):
            a = int(rng.integers(4)) if rng.random() < eps else int(q[s].argmax())
            nxt, reward, end = transitions[s][a]
            # Artificial horizon truncates the rollout, not the underlying process.
            target = reward if end else reward + GAMMA * q[nxt].max()
            q[s, a] += ALPHA * (target - q[s, a])
            total += reward
            s = nxt
            if end:
                break
        n += total
        if (ep + 1) % 25 == 0 or ep + 1 == episodes:
            divisor = (ep % 25) + 1
            history.append({"episode": ep + 1, "meanReturn": round(n / divisor, 3)})
            n = 0
    return q, history


def rollout(layout, kind, q=None, seed=100):
    env = Warehouse(layout)
    s, _ = env.reset()
    rng = np.random.default_rng(seed)
    if kind not in ("q", "bfs", "random") or (kind == "q" and q is None):
        raise ValueError("Unknown or untrained controller.")
    path = layout.reference()
    frames = [{"at": list(env.pos), "loaded": False, "action": None, "event": "start", "reward": 0}]
    total = 0
    while True:
        if kind == "bfs":
            a = path[env.steps]
        elif kind == "q":
            a = int(q[s].argmax())  # epsilon exactly zero, stable first tie
        else:
            a = int(rng.integers(4))
        s, reward, term, truncated, info = env.step(a)
        total += reward
        frames.append({"at": list(env.pos), "loaded": env.loaded, "action": ACTIONS[a], "event": info["event"], "reward": reward})
        if term or truncated:
            return {"frames": frames, "success": term, "steps": env.steps, "return": total, "excessSteps": env.steps - len(path) if term else None}


def session(layout, seed=7):
    q, curve = train(layout, seed)
    return {"rows": layout.rows, "curve": curve, "seed": seed,
            "limit": LIMIT, "episodes": TRAIN_EPISODES, "optimum": len(layout.reference()),
            "replays": {kind: rollout(layout, kind, q=q, seed=seed) for kind in ("q", "bfs", "random")}}
