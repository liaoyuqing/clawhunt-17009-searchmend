"""SearchMend diagnosis (docs/CONTRACT.md)."""
from __future__ import annotations

from .archive import load_manifest, utcnow
from .checks import run_checks
from .contract import AREA_BY_CHECK, AREA_CATEGORY, AREA_ORDER, AREA_REPAIR_ACTION, CHECK_IDS


def diagnose(root) -> dict:
    """Return checks, failed_checks, root_causes, repair_plan and generated_at."""
    manifest = load_manifest(root)
    checks = run_checks(root)
    by_id = {item["id"]: item for item in checks}
    failed_checks = [check_id for check_id in CHECK_IDS if not by_id[check_id]["passed"]]

    failed_by_area = {}
    for check_id in failed_checks:
        failed_by_area.setdefault(AREA_BY_CHECK[check_id], []).append(check_id)

    root_causes = []
    repair_plan = []
    for area in AREA_ORDER:
        area_failed = failed_by_area.get(area)
        if not area_failed:
            continue
        evidence = []
        for check_id in area_failed:
            item = by_id[check_id]
            detail = str(item.get("detail", "")).strip()
            evidence.append(
                "{}: {}".format(check_id, detail) if detail else "{} failed".format(check_id)
            )
        root_causes.append({
            "category": AREA_CATEGORY[area],
            "area": area,
            "confidence": 0.95,
            "evidence": evidence,
            "repair_action": AREA_REPAIR_ACTION[area],
        })
        repair_plan.append({
            "step": len(repair_plan) + 1,
            "area": area,
            "action": AREA_REPAIR_ACTION[area],
        })

    incident_id = manifest.get("incident_id")
    return {
        "incident_id": incident_id,
        "checks": checks,
        "failed_checks": failed_checks,
        "root_causes": root_causes,
        "repair_plan": repair_plan,
        "generated_at": utcnow(),
    }
