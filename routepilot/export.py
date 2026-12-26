"""Export the replay and learning trace of the reference trained policy."""
import json
from pathlib import Path
from .env import floor
from .learning import session
if __name__ == "__main__":
    dst=Path("results/demo-session.json")
    dst.parent.mkdir(exist_ok=True)
    dst.write_text(json.dumps(session(floor(11)),indent=2)+"\n")
    print(dst)
