"""THE HANDSHAKE — the Health Check: stale-key alarm and Account Map data.

A password that no longer works is worse than none, so when a site refuses
a password the owner marks it rejected in one tap and the entry stays
flagged until the password is replaced. A key untouched for a year is
marked for a test opening before the day it is needed.

The Account Map draws every account on its spoke from the owner's main
email, with each linked account shown by its exact username.
"""

from __future__ import annotations

import datetime

import vault

STALE_DAYS = 365


class HealthError(Exception):
    """Something is wrong with the Health Check or the action asked of it."""


def _parse_date(text) -> datetime.date | None:
    try:
        return datetime.date.fromisoformat(str(text).strip())
    except ValueError:
        return None


class Health:
    """Stale flags, aged keys, and the data behind the Account Map."""

    def __init__(self, vault_obj: vault.Vault):
        self.vault = vault_obj

    def _require_open(self) -> None:
        if not self.vault.is_open:
            raise HealthError("The vault is sealed — the Health Check needs the open vault.")

    # -- stale-key alarm -------------------------------------------------

    def mark_rejected(self, index: int) -> None:
        """One tap: this site refused the password; flagged until it is replaced."""
        self._require_open()
        entries = self.vault.entries
        if not 0 <= index < len(entries):
            raise IndexError("No such entry.")
        entry = entries[index]
        entry["rejected"] = vault.today()
        self.vault.update_entry(index, entry)

    def mark_verified_today(self, index: int) -> None:
        """One tap: this key opened its door today."""
        self._require_open()
        entries = self.vault.entries
        if not 0 <= index < len(entries):
            raise IndexError("No such entry.")
        entry = entries[index]
        entry["last_verified"] = vault.today()
        self.vault.update_entry(index, entry)

    @staticmethod
    def is_rejected(entry: dict) -> bool:
        return bool(str(entry.get("rejected", "")).strip())

    @staticmethod
    def needs_test_opening(entry: dict, day: datetime.date | None = None) -> bool:
        """True when the key has not been verified within a year."""
        if Health.is_rejected(entry):
            return False
        day = day or datetime.date.today()
        verified = _parse_date(entry.get("last_verified", ""))
        if verified is None:
            return True
        return (day - verified).days > STALE_DAYS

    def stale_keys(self) -> list[dict]:
        """Every flagged or aged key, so none is missed."""
        self._require_open()
        found = []
        for index, entry in enumerate(self.vault.entries):
            if self.is_rejected(entry):
                found.append({"index": index, "kind": "rejected", "entry": entry})
            elif self.needs_test_opening(entry):
                found.append({"index": index, "kind": "untested", "entry": entry})
        return found

    def stale_banner(self) -> str:
        """The one-line summary for the top of the face; empty while sealed."""
        if not self.vault.is_open:
            return ""
        items = self.stale_keys()
        if not items:
            return "No stale keys — every password in the vault is live and remembered."
        parts = []
        for item in items:
            entry = item["entry"]
            name = entry["site"] or entry["username"] or "(unnamed)"
            if item["kind"] == "rejected":
                parts.append(f"{name} — REJECTED {entry['rejected']}, replace the password")
            else:
                parts.append(f"{name} — not verified in over a year, test opening due")
        return "STALE KEYS: " + "; ".join(parts)

    # -- account map -----------------------------------------------------

    def account_map(self, owner_email: str | None = None) -> dict:
        """The data for the Account Map: every account and what it hangs on."""
        self._require_open()
        entries = self.vault.entries
        emails = [entry["email"].strip().lower() for entry in entries if entry["email"].strip()]
        if owner_email:
            center = owner_email
        elif emails:
            center = max(set(emails), key=emails.count)
        else:
            center = ""
        nodes = []
        missing = []
        for index, entry in enumerate(entries):
            site = entry["site"].strip()
            username = entry["username"].strip()
            if not site and not username:
                missing.append(f"account {index + 1} has no site or username written down")
            elif not site:
                missing.append(f"{username} has no site written down")
            nodes.append(
                {
                    "index": index,
                    "site": site,
                    "username": username,
                    "email": entry["email"].strip(),
                    "linked": entry["linked_accounts"].strip(),
                    "sign_in": entry["sign_in"],
                }
            )
        if not entries:
            missing.insert(0, "no accounts entered yet")
        if not center:
            missing.insert(0, "no main email recorded")
        return {"center": center, "nodes": nodes, "missing": missing}
