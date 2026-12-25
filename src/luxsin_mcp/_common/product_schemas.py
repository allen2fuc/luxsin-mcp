"""Public MCP only needs the JSON reader, not Common's dynamic model builder."""
import json
from functools import cache
from importlib.resources import files


@cache
def load_schema(name: str) -> dict:
    resource = files(__package__) / 'schemas' / f'{name}.json'
    return json.loads(resource.read_text(encoding='utf-8'))
