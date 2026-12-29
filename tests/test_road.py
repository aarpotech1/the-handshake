"""Tests for the code road and code discipline — counted and reported.

Run:  python3 tests/test_road.py
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import vault  # noqa: E402
import verifier  # noqa: E402


class CodeRoadTests(unittest.TestCase):
    MASTER = "master-password-1"

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._tmp.name, "handshake.vault")
        self.v = vault.Vault(self.path)
        self.v.create(self.MASTER)
        self.ver = verifier.Verifier(self.v)
        self.entry = vault.blank_entry()
        self.entry.update(
            {
                "site": "microsoft.com",
                "username": "rick@example.com",
                "email": "rick@example.com",
                "sign_in": "code by email",
                "code_road": "code goes to rick@example.com, never the work email",
                "code_limit": "3",
            }
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # -- road shown before any code is requested -------------------------

    def test_road_shown_in_plain_words(self) -> None:
        self.assertEqual(
            self.ver.road_for(self.entry),
            "code goes to rick@example.com, never the work email",
        )
        # Without a recorded road, the road is worked out from the entry's own fields.
        entry = dict(self.entry, code_road="")
        self.assertEqual(self.ver.road_for(entry), "the code goes to the email rick@example.com")
        entry = dict(self.entry, code_road="", sign_in="code by text")
        self.assertIn("by text", self.ver.road_for(entry))
        entry = dict(self.entry, code_road="", sign_in="passkey")
        self.assertIn("passkey", self.ver.road_for(entry))
        entry = dict(self.entry, code_road="", sign_in="password", email="")
        self.assertIn("no road recorded", self.ver.road_for(entry))

    def test_preview_shows_road_and_warning_without_logging(self) -> None:
        preview = self.ver.preview_code_request(self.entry)
        self.assertEqual(preview["road"], self.entry["code_road"])
        self.assertEqual(preview["count"], 0)
        self.assertFalse(preview["tripped"])
        self.assertIn("1 of 3", preview["warning"])
        # Nothing was logged by the preview.
        self.assertEqual(self.v.code_log, {})

    # -- code discipline: counter, warning, reset ------------------------

    def test_code_request_logged_and_counted(self) -> None:
        self.ver.record_code_request(self.entry)
        self.assertEqual(self.ver.code_state(self.entry)["count"], 1)
        self.assertEqual(self.ver.code_state(self.entry)["left"], 2)
        self.ver.record_code_request(self.entry)
        self.assertEqual(self.ver.code_state(self.entry)["count"], 2)
        # The log survives a seal and reopen, encrypted at rest.
        raw = open(self.path, "r", encoding="utf-8").read()
        self.assertNotIn("microsoft.com", raw)
        self.v.seal()
        fresh = vault.Vault(self.path)
        fresh.open(self.MASTER)
        self.assertEqual(
            verifier.Verifier(fresh).code_state(self.entry)["count"], 2
        )

    def test_limit_warned_before_request_trips(self) -> None:
        for _ in range(3):
            self.ver.record_code_request(self.entry)
        preview = self.ver.preview_code_request(self.entry)
        self.assertTrue(preview["tripped"])
        self.assertEqual(preview["count"], 3)
        self.assertEqual(preview["after"], 4)
        self.assertIn("trip", preview["warning"])
        # The warning came before logging: the count is still 3.
        self.assertEqual(self.ver.code_state(self.entry)["count"], 3)

    def test_no_limit_means_no_trip(self) -> None:
        entry = dict(self.entry, code_limit="")
        for _ in range(5):
            self.ver.record_code_request(entry)
        preview = self.ver.preview_code_request(entry)
        self.assertFalse(preview["tripped"])
        self.assertIn("no daily limit set", preview["warning"])

    def test_counter_resets_next_day(self) -> None:
        self.v.set_code_log({"microsoft.com": {"date": "2000-01-01", "count": 9}})
        self.assertEqual(self.ver.code_state(self.entry)["count"], 0)
        preview = self.ver.preview_code_request(self.entry)
        self.assertFalse(preview["tripped"])
        self.assertEqual(preview["count"], 0)
        self.ver.record_code_request(self.entry)
        self.assertEqual(self.ver.code_state(self.entry)["count"], 1)
        self.assertEqual(self.v.code_log["microsoft.com"]["date"], vault.today())

    def test_code_log_only_changed_inside_open_vault(self) -> None:
        sealed = vault.Vault(self.path)
        with self.assertRaises(vault.VaultError):
            sealed.set_code_log({"microsoft.com": {"date": "2026-12-29", "count": 1}})
        with self.assertRaises(verifier.VerifierError):
            verifier.Verifier(sealed).record_code_request(self.entry)


if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(CodeRoadTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    total = result.testsRun
    failed = len(result.failures)
    errors = len(result.errors)
    passed = total - failed - errors
    print(
        f"\nTHE HANDSHAKE — Code road tests: {total} run, {passed} passed, "
        f"{failed} failed, {errors} errors."
    )
    sys.exit(0 if result.wasSuccessful() else 1)
