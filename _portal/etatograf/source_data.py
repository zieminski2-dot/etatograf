"""Read the public datasets used by the static portal and local server."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def load(name):
    return json.loads((DATA / (name + ".json")).read_text(encoding="utf-8"))
