"""Independent reproducible streams keyed by business event, not execution order."""
import hashlib
import json
import numpy as np


def event_rng(seed: int, *key: object) -> np.random.Generator:
    payload = json.dumps([seed, *key], separators=(",", ":"), ensure_ascii=True).encode()
    digest = hashlib.sha256(payload).digest()
    return np.random.default_rng(int.from_bytes(digest[:16], "big"))
