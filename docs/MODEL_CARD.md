# Model card · per-layout tabular action values

**Question.** Can reward-based exploration recover a shortest pickup-and-delivery walk on a deterministic 7 × 10 grid? A teaching model, never a robot controller.

**Inputs and outputs.** The Q-table has shape (140, 4): `70 × loaded + 10 × row + column` maps state to four action values (north, east, south, west). Unreachable states and shelves do not provide useful estimates. At evaluation the largest value is selected; ties use the first action. No user data, opacity-prone pretrained representations, or external training samples.

**Training.** For each layout and seed, initialize zeros, simulate 650 episodes of up to 100 actions, update with alpha 0.22 and gamma 0.97. Training epsilon is `max(0.04, 0.95 × exp(−4.5 × episode / 650))`, with zero-based episode index. Evaluation epsilon is exactly 0. Training caches one-step environment transitions to avoid repeatedly rebuilding them; it updates visited state-action values only. Real delivery ends bootstrapping. Artificial time truncation ends the episode but leaves a next-state estimate in the update. Exploration and training repeat after a layout edit.

**Evaluation.** Known, separately trained layouts; fixed start and two-leg goal. Greedy policies won 9/9 with zero excess actions on all successful episodes. BFS won 3/3; random 0/300 in 100 steps. [Full trial records and seeds](../results/benchmark.json). A deterministic greedy episode is not repeated under different “evaluation seeds.” No held-out layout claim, confidence guarantee or claim of sample efficiency.

**Artifacts.** [Reference training trace and three replay sequences](../results/demo-session.json). Rebuild with `python -m routepilot.export`. The demo constructs its table locally in memory; it does not deserialize third-party model weights. In [learning.py](../routepilot/learning.py) use `q, trace = train(layout, seed)` for direct inspection.

**Interpretation.** Reward scale is arbitrary; report success and route length, not just total reward. A good training return can hide failure on edited layouts. The same position has different action values before and after pickup. Ties, exploration schedule and insufficient training can change a greedy route. Output does not generalize beyond the specific start, floor, endpoints and reward function.
