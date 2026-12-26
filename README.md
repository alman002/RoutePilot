# RoutePilot

[![Verify on Linux](https://github.com/alman002/RoutePilot/actions/workflows/ci.yml/badge.svg)](https://github.com/alman002/RoutePilot/actions/workflows/ci.yml)

**Can a cart learn the shortest delivery route from rewards alone?** Train a tabular controller on a small warehouse, follow each decision, then put a shelf in its way and train again. Designed for learning how reinforcement learning behaves, not for controlling hardware.

![RoutePilot running locally: Warehouse A, partially completed route, policy inspector and measured training-return curve](docs/studio.png)

### Run the lab

Python 3.11–3.14 on Linux CPU or Apple Silicon. The release benchmark and tests were run on Linux with Python 3.12.16 and on Apple Silicon with Python 3.14.11; CI targets Python 3.12. No account, external service, model download or GPU is needed. First launch installs NumPy and Gymnasium in a local virtual environment (wheel sizes depend on platform). Subsequent playback is local.

```bash
git clone https://github.com/alman002/RoutePilot.git
cd RoutePilot
./run.sh
```

Open **http://127.0.0.1:8775**. Override the interpreter with `PYTHON=python3.12 ./run.sh`, or the port with `./run.sh --port 8780`. Pick a floor and a controller. Play, step one action, or drag the scrubber. Choose **Edit shelves**, toggle tiles, then **Train this floor**. Start, pickup and delivery stay fixed; unreachable layouts are rejected. Playback never changes the learned policy.

### The experiment

A cart first collects **P**, then delivers at **D**. Each layout has three shelf banks with seeded openings. The deterministic state is `(row, column, loaded)`: 140 table rows, four cardinal actions, no diagonals. A move earns −1, a blocked move −2, first pickup +8 and delivery +25 (special rewards replace the move cost). Delivery terminates; 100 actions truncate. The training target bootstraps at artificial time limits but not at delivery. In evaluation a timeout is a failure. BFS uses the known static floor to give an exact reference, not a learned policy.

```mermaid
flowchart LR
  L[Seeded or edited floor] --> V[Validate reachability]
  V --> E[Gymnasium dynamics]
  E --> Q[Train Q-table per floor]
  E --> B[Two-leg breadth-first search]
  E --> R[Uniform random actions]
  Q --> G[Greedy replay]
  B --> U[Local browser studio]
  R --> U
  G --> U
  G --> M[Benchmark JSON]
  B --> M
  R --> M
```

### Measured comparison

The benchmark trains from scratch for 650 episodes per **(layout, learner seed)**; seeds 7, 31 and 73 on each of floor seeds 11, 23 and 47. Evaluation uses a fixed start and zero exploration; repeated greedy rollouts of the same table would not add independent evidence. BFS needs only one episode per floor. The random policy uses 100 seeds per floor (100–199). These are same-floor comparisons, **not** generalization to unseen warehouses.

| Controller | Successful trials | Success | Mean actions, all trials | Mean excess, successes only |
| --- | ---: | ---: | ---: | ---: |
| Greedy Q-table | 9 / 9 | 100% | 21.67 | 0.00 |
| Map-aware BFS | 3 / 3 | 100% | 21.67 | 0.00 |
| Uniform random | 0 / 300 | 0% | 100.00 | undefined |

The optimal lengths are **20, 23 and 22** actions respectively. A failed random walk contributes 100 actions to the all-trial mean, but it has no completed route and thus no excess-step value. A return curve describes exploratory *training* episodes; it is not a held-out accuracy curve. See [all 312 measured trials](results/benchmark.json), [the reference replay and return curve](results/demo-session.json), and [model card](docs/MODEL_CARD.md).

### Reproduce and inspect

After the initial launch, the full experiment and tests run separately from the UI:

```bash
.venv/bin/python -m routepilot.benchmark --out /tmp/routepilot.json
diff results/benchmark.json /tmp/routepilot.json
.venv/bin/python -m routepilot.export
.venv/bin/python -m unittest discover -s tests -v
```

CI repeats tests, benchmark verification, a fresh launch and artifact upload on Linux. Hosted macOS verification is available as an opt-in manual Actions run; the initial hosted macOS job stayed in the runner queue, so it is not required for ordinary pushes. Independently, the native Apple Silicon fresh-clone launch and all 18 tests passed on Python 3.14.11, and the full benchmark JSON matched the Linux result byte for byte. Optional browser regression and real screenshot: install Playwright in a development environment (`python -m pip install playwright && python -m playwright install chromium`); with the app running, execute `python tools/visual_check.py --screenshot docs/studio.png`. The script steps through an actual trained replay, switches policies, modifies a shelf, retrains and checks a mobile viewport. A system Chromium binary can be selected via `CHROMIUM_PATH`.

| File | What to investigate |
| --- | --- |
| [env.py](routepilot/env.py) | Fixed-seed layout, discrete Gymnasium state, BFS, collision, rewards and episode semantics |
| [learning.py](routepilot/learning.py) | Q updates, exploration schedule, simulation kernel and greedy evaluation |
| [benchmark.py](routepilot/benchmark.py) | Trial design, denominators and raw results |
| [server.py](routepilot/server.py), [web/](web/) | Bounded loopback API, editor, playback and chart |
| [Русский практикум](docs/LEARNING_RU.md) | Разбор настоящего маршрута и три самостоятельных упражнения |

### Scope and provenance

All warehouse layouts are generated by this repository; external dataset size **0 bytes**. No private inputs, network map tiles or third-party media are required. UI, warehouse dynamics and training code are original and MIT licensed. [Gymnasium](https://gymnasium.farama.org/) provides the environment contract; [NumPy](https://numpy.org/) provides the Q-table and random generator; their own licenses apply. Tabular Q-learning follows Watkins & Dayan, [Q-learning (1992)](https://doi.org/10.1007/BF00992698).

The replay has no travel time, acceleration, congestion, battery, sensor uncertainty, moving inventory, other carts, or hardware interface. Fixed start and pickup simplify exploration. Changing a shelf requires retraining; a learned policy is not an optimality certificate. BFS is the simpler choice when the full static map is known.
