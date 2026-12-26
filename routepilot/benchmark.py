"""Generate benchmark JSON. No evaluator updates the trained policy."""
import argparse, json
from pathlib import Path
from .env import floor, LIMIT
from .learning import train, rollout, LAYOUT_SEEDS, TRAIN_SEEDS, TRAIN_EPISODES, ALPHA, GAMMA


def run():
    observations = []
    for layout_seed in LAYOUT_SEEDS:
        layout = floor(layout_seed)
        for kind, seeds in (("q", TRAIN_SEEDS), ("bfs", (0,)), ("random", range(100, 200))):
            for seed in seeds:
                q = train(layout, seed)[0] if kind == "q" else None
                out = rollout(layout, kind, q, seed)
                observations.append(dict(layout=layout_seed, policy=kind, seed=seed,
                                       optimal=len(layout.reference()), **{k:v for k,v in out.items() if k != "frames"}))
    summary = {}
    for kind in ("q", "bfs", "random"):
        examples = [o for o in observations if o["policy"] == kind]
        win = [o for o in examples if o["success"]]
        summary[kind] = {"n": len(examples), "wins": len(win), "successRate": len(win) / len(examples),
                         "meanStepsAll": sum(o["steps"] for o in examples)/len(examples),
                         "meanExcessSuccessful": sum(o["excessSteps"] for o in win)/len(win) if win else None}
    return {"layoutSeeds": LAYOUT_SEEDS, "trainingSeeds": TRAIN_SEEDS, "randomSeeds": [100,199],
            "episodes": TRAIN_EPISODES, "alpha": ALPHA, "gamma": GAMMA, "limit": LIMIT,
            "summary": summary, "observations": observations}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("results/benchmark.json"))
    args = parser.parse_args()
    result = run()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["summary"], indent=2))
