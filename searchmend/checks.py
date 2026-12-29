"""SearchMend health checks. Implement the 12 checks from docs/CONTRACT.md."""
from __future__ import annotations

from .contract import CHECK_IDS


def run_checks(root) -> list:
    """Return 12 check results in CHECK_IDS order.

    Each result: {"id": str, "passed": bool, "detail": str, "evidence": dict}
    """
    raise NotImplementedError("implement run_checks per docs/CONTRACT.md")
