

import math
from urllib.parse import parse_qs

import base64
import json
from typing import Any

STANDARD = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
CUSTOM = "KLMPQRSTUVWXYZABCGHdefIJjkNOlmnopqrstuvwxyzabcghiDEF34501289+67/"
ENCODE = str.maketrans(STANDARD, CUSTOM)
DECODE = str.maketrans(CUSTOM, STANDARD)


def finite_float(value) -> float:  
    result = float(value) 
    if not math.isfinite(result):
        raise ValueError("Non-finite number")
    return result

def encoded_response(data: dict) -> str:
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    return base64.b64encode(raw).decode().translate(ENCODE)


def decode_form(body: bytes) -> Any:
    values = parse_qs(body.decode("ascii"), strict_parsing=True).get("json", [])
    if len(values) != 1:
        raise ValueError("Expected one URL-encoded json field")
    return decode_response(values[0])


def decode_response(encoded: str) -> Any:
    encoded = "".join(encoded.split()).translate(DECODE)
    raw = base64.b64decode(encoded + "=" * (-len(encoded) % 4), validate=True)
    return json.loads(
        raw.decode("utf-8"), parse_float=finite_float, parse_constant=finite_float
    )