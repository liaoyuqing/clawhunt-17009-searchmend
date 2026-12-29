"""AC2: state is persisted with exactly one atomic whole-state write."""
from __future__ import annotations

import contextlib
import sys
import unittest
from unittest import mock

from tests.hidden.support import ensure_data, fresh_copy
from searchmend import archive as archive_module
from searchmend import repair as repair_module
from searchmend.archive import load_state


class AtomicityTests(unittest.TestCase):
    def test_single_state_write_before_any_verification_failure(self):
        ensure_data()
        root = fresh_copy("inc-04", "atomic")

        # Add a second independent fault so a partial (ranking-only) write is observable.
        state = load_state(root)
        state["synonyms"]["entries"] = dict(list(sorted(state["synonyms"]["entries"].items()))[:5])
        archive_module.save_state(root, state)

        real_save = archive_module.save_state
        calls = []

        def flaky_save(target_root, state_arg):
            calls.append(1)
            if len(calls) >= 2:
                raise SystemExit("simulated crash before a second state write")
            return real_save(target_root, state_arg)

        targets = [(archive_module, "save_state")]
        repair_mod = sys.modules.get("searchmend.repair")
        if repair_mod is not None:
            # Support any import style: "from .archive import save_state as _save"
            # binds the original function object under an arbitrary module name.
            for attr, value in list(vars(repair_mod).items()):
                if value is real_save:
                    targets.append((repair_mod, attr))
        stack = contextlib.ExitStack()
        for module, attr in targets:
            stack.enter_context(mock.patch.object(module, attr, flaky_save))
        try:
            report = repair_module.repair(root)
        finally:
            stack.close()
        self.assertEqual(len(calls), 1, "repair must persist state with one save_state call")
        self.assertTrue(report["success"], report.get("error"))
        self.assertEqual(report["failed_after"], [])
        checks = repair_module.verify(root)["checks"]
        self.assertTrue(all(item["passed"] for item in checks))


if __name__ == "__main__":
    unittest.main()
