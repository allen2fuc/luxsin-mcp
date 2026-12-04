import json
import sys
from functools import cache
from pathlib import Path


@cache
def load_schema(name: str) -> dict:
    checkout = Path(__file__).resolve().parents[2] / "static" / "schemas"
    file = checkout / f"{name}.json"
    if not file.is_file():
        file = Path(sys.prefix) / "schemas" / f"{name}.json"
    return json.loads(file.read_text(encoding="utf-8"))
