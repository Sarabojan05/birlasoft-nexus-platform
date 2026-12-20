import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

def load(name: str):
    path = DATA_DIR / f"{name}.json"
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)

def save(name: str, data):
    path = DATA_DIR / f"{name}.json"
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
