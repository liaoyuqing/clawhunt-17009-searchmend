"""SearchMend recovery. Implement repair(), verify() and rollback() per docs/CONTRACT.md."""
from __future__ import annotations


def repair(root, *, dry_run: bool = False, now: str | None = None) -> dict:
    raise NotImplementedError("implement repair per docs/CONTRACT.md")


def verify(root) -> dict:
    raise NotImplementedError("implement verify per docs/CONTRACT.md")


def rollback(root, report: dict) -> dict:
    raise NotImplementedError("implement rollback per docs/CONTRACT.md")
