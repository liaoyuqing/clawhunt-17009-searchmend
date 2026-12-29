"""Deterministic experiment bucketing (provided; do not change)."""
from __future__ import annotations

import hashlib


def stable_bucket(experiment_id: str, user_id: str, hash_version: str, bucket_count: int = 10) -> int:
    """Stable bucket for (experiment_id, user_id) under a hash version."""
    payload = "{}|{}|{}".format(hash_version, experiment_id, user_id)
    digest = hashlib.sha256(payload.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % int(bucket_count)
