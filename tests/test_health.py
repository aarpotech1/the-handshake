"""Tests for the Health Check (stale keys and Account Map data) — counted and reported.

Run:  python3 tests/test_health.py
"""

from __future__ import annotations

import datetime
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import health  # noqa: E402
import vault  # noqa: E402


class HealthTests(unittest.TestCase):
    MASTER = "master-password-1"

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._tmp.name, "handshake.vault")
        self.v = vault.Vault(self.path)
        self.v.create(self.MASTER)
        self.h = health.Health(self.v)
        self.entry = vault.blank_entry()
        self.entry.update(
            {
                "site": "github.com",
                "username": "aarpotech1",
                "password": "old-password",
                "email": "rick@example.com",
                "sign_in": "password",
                "last_verified": vault.today(),
            }
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # -- stale-key alarm -------------------------------------------------

    def test_mark_rejected_flags_until_password_replaced(self) -> None:
        self.v.add_entry(self.entry)
        self.h.mark_rejected(0)
        self.assertTrue(health.Health.is_rejected(self.v.entries[0]))
        self.assertEqual(self.v.entries[0]["rejected"], vault.today())
        self.assertEqual(self.h.stale_keys()[0]["kind"], "rejected")
        self.assertIn("REJECTED", self.h.stale_banner())
        # Another save that does not replace the password keeps the flag.
        entry = dict(self.v.entries[0], notes="still broken")
        self.v.update_entry(0, entry)
        self.assertTrue(health.Health.is_rejected(self.v.entries[0]))
        # Replacing the password clears the flag and counts as verified today.
        entry = dict(self.v.entries[0], password="new-password")
        self.v.update_entry(0, entry)
        self.assertFalse(health.Health.is_rejected(self.v.entries[0]))
        self.assertEqual(self.v.entries[0]["last_verified"], vault.today())
        self.assertEqual(self.h.stale_keys(), [])

    def test_key_untouched_for_a_year_needs_test_opening(self) -> None:
        old = datetime.date.today() - datetime.timedelta(days=400)
        entry = dict(self.entry, last_verified=old.isoformat())
        self.assertTrue(health.Health.needs_test_opening(entry))
        recent = dict(self.entry, last_verified=vault.today())
        self.assertFalse(health.Health.needs_test_opening(recent))
        blank = dict(self.entry, last_verified="")
        self.assertTrue(health.Health.needs_test_opening(blank))

    def test_verified_today_resets_the_age(self) -> None:
        old = datetime.date.today() - datetime.timedelta(days=400)
        self.v.add_entry(dict(self.entry, last_verified=old.isoformat()))
        self.assertEqual(self.h.stale_keys()[0]["kind"], "untested")
        self.assertIn("test opening due", self.h.stale_banner())
        self.h.mark_verified_today(0)
        self.assertEqual(self.v.entries[0]["last_verified"], vault.today())
        self.assertEqual(self.h.stale_keys(), [])
        self.assertIn("No stale keys", self.h.stale_banner())

    def test_health_needs_open_vault(self) -> None:
        self.v.add_entry(self.entry)
        self.v.seal()
        with self.assertRaises(health.HealthError):
            self.h.mark_rejected(0)
        with self.assertRaises(health.HealthError):
            self.h.stale_keys()
        with self.assertRaises(health.HealthError):
            self.h.account_map()
        self.assertEqual(self.h.stale_banner(), "")

    # -- account map -----------------------------------------------------

    def test_account_map_draws_every_account_from_main_email(self) -> None:
        self.v.add_entry(self.entry)
        self.v.add_entry(
            dict(
                self.entry,
                site="itch.io",
                username="aarpoman1",
                linked_accounts="itch.io signs in through GitHub aarpotech1",
            )
        )
        data = self.h.account_map()
        self.assertEqual(data["center"], "rick@example.com")
        self.assertEqual(len(data["nodes"]), 2)
        sites = [node["site"] for node in data["nodes"]]
        self.assertEqual(sites, ["github.com", "itch.io"])
        usernames = [node["username"] for node in data["nodes"]]
        self.assertEqual(usernames, ["aarpotech1", "aarpoman1"])
        self.assertIn("GitHub aarpotech1", data["nodes"][1]["linked"])
        self.assertEqual(data["missing"], [])

    def test_account_map_says_honestly_what_is_missing(self) -> None:
        empty = self.h.account_map()
        self.assertEqual(empty["nodes"], [])
        self.assertEqual(empty["center"], "")
        self.assertIn("no accounts entered yet", empty["missing"])
        self.assertIn("no main email recorded", empty["missing"])
        self.v.add_entry(
            {
                "site": "itch.io",
                "username": "aarpoman1",
                "email": "",
            }
        )
        data = self.h.account_map()
        self.assertEqual(data["center"], "")
        self.assertIn("no main email recorded", data["missing"])
        self.assertEqual(data["nodes"][0]["username"], "aarpoman1")

    def test_rejected_entries_are_not_also_counted_as_untested(self) -> None:
        old = datetime.date.today() - datetime.timedelta(days=400)
        self.v.add_entry(dict(self.entry, last_verified=old.isoformat()))
        self.h.mark_rejected(0)
        items = self.h.stale_keys()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["kind"], "rejected")


if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(HealthTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    total = result.testsRun
    failed = len(result.failures)
    errors = len(result.errors)
    passed = total - failed - errors
    print(
        f"\nTHE HANDSHAKE — Health Check tests: {total} run, {passed} passed, "
        f"{failed} failed, {errors} errors."
    )
    sys.exit(0 if result.wasSuccessful() else 1)
