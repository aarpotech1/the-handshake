"""THE HANDSHAKE — the Verifier: the second gate before the vault opens.

After the master password, an owner who set a second gate must answer it
before the vault opens: a security question set, a one-time code list, or a
local confirm code for a second device.

The gate's secrets live inside the encrypted vault file, stored as salted
PBKDF2 hashes — never in plain text on disk. A refused answer says only that
the gate did not open, never which part was wrong. The gate can only be set,
changed or removed from inside the open vault.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

import vault

HASH_ITERATIONS = 120_000
SALT_BYTES = 16

GATE_SECURITY = "security"
GATE_CODES = "codes"
GATE_LOCAL = "local"


class VerifierError(Exception):
    """Something is wrong with the Verifier or its gate."""


def _normalize(text: str) -> str:
    return str(text).strip().lower()


def _new_salt() -> str:
    return secrets.token_bytes(SALT_BYTES).hex()


def _hash_secret(secret: str, salt_hex: str) -> str:
    salt = bytes.fromhex(salt_hex)
    return hashlib.pbkdf2_hmac(
        "sha256", _normalize(secret).encode("utf-8"), salt, HASH_ITERATIONS
    ).hex()


def _matches(secret: str, salt_hex: str, digest: str) -> bool:
    if not salt_hex or not digest:
        return False
    try:
        candidate = _hash_secret(secret, salt_hex)
    except ValueError:
        return False
    return hmac.compare_digest(candidate, digest)


class Verifier:
    """The gate between the master password and the open vault."""

    def __init__(self, vault_obj: vault.Vault):
        self.vault = vault_obj
        self._pending: dict | None = None

    # -- the gate as it stands -------------------------------------------

    def gate(self) -> dict:
        state = self.vault.verifier
        if not isinstance(state, dict):
            return {"type": None}
        return state

    def gate_type(self) -> str | None:
        return self.gate().get("type")

    def has_gate(self) -> bool:
        return self.gate_type() is not None

    def description(self) -> str:
        """The gate in plain words, for the face."""
        gate = self.gate()
        kind = gate.get("type")
        if kind == GATE_SECURITY:
            count = len(gate.get("questions", []))
            return f"security questions ({count})"
        if kind == GATE_CODES:
            codes = gate.get("codes", [])
            left = sum(1 for code in codes if not code.get("used"))
            return f"one-time code list ({left} left of {len(codes)})"
        if kind == GATE_LOCAL:
            return "local confirm code for a second device"
        return "no second gate"

    # -- opening: master password, then the gate -------------------------

    @property
    def awaiting_gate(self) -> bool:
        return self._pending is not None

    def begin(self, master_password: str) -> dict | None:
        """Check the master password.

        If a second gate is set, return its challenge and keep the vault
        sealed until verify() answers it. If no gate is set, the vault opens
        and None is returned.
        """
        self._pending = None
        state = self.vault.decrypt(master_password)
        gate = state.get("verifier") or {"type": None}
        if not gate.get("type"):
            self.vault.open_decrypted(state)
            return None
        self._pending = state
        if gate["type"] == GATE_SECURITY:
            return {"type": GATE_SECURITY, "questions": list(gate.get("questions", []))}
        if gate["type"] == GATE_CODES:
            return {"type": GATE_CODES}
        return {"type": GATE_LOCAL}

    def verify(self, answer) -> bool:
        """Answer the waiting gate. True opens the vault; False refuses it plainly."""
        if self._pending is None:
            raise VerifierError("No gate is waiting. Enter the master password first.")
        state = self._pending
        gate = dict(state["verifier"])
        kind = gate.get("type")
        ok = False
        if kind == GATE_SECURITY:
            given = answer if isinstance(answer, (list, tuple)) else [answer]
            expected = gate.get("answers", [])
            salt_hex = gate.get("salt", "")
            if len(given) == len(expected) and expected:
                # Check every answer, so a half-right set reveals nothing.
                ok = True
                for secret, digest in zip(given, expected):
                    if not _matches(str(secret), salt_hex, digest):
                        ok = False
        elif kind == GATE_CODES:
            given = str(answer)
            salt_hex = gate.get("salt", "")
            codes = [dict(code) for code in gate.get("codes", [])]
            for code in codes:
                if not code.get("used") and _matches(given, salt_hex, code.get("hash", "")):
                    code["used"] = True
                    gate["codes"] = codes
                    ok = True
                    break
        elif kind == GATE_LOCAL:
            ok = _matches(str(answer), gate.get("salt", ""), gate.get("hash", ""))
        if not ok:
            return False
        new_state = dict(state)
        new_state["verifier"] = gate
        self.vault.open_decrypted(new_state)
        self._pending = None
        if kind == GATE_CODES:
            # Persist the used-up mark for the one-time code, encrypted.
            self.vault.save()
        return True

    def cancel(self) -> None:
        """Drop the waiting gate; the vault stays sealed."""
        self._pending = None

    # -- setting, changing, removing the gate (open vault only) ----------

    def _require_open(self) -> None:
        if not self.vault.is_open:
            raise VerifierError(
                "The second gate can only be changed from inside the open vault."
            )

    def set_security_questions(self, pairs) -> None:
        self._require_open()
        clean = []
        for item in pairs:
            question = str(item[0]).strip() if item and len(item) > 0 else ""
            answer = str(item[1]).strip() if item and len(item) > 1 else ""
            if not question:
                raise VerifierError("Every security question needs its question written out.")
            if not answer:
                raise VerifierError("Every security question needs an answer.")
            clean.append((question, answer))
        if not clean:
            raise VerifierError("Add at least one security question.")
        salt = _new_salt()
        self.vault.set_verifier(
            {
                "type": GATE_SECURITY,
                "salt": salt,
                "questions": [question for question, _ in clean],
                "answers": [_hash_secret(answer, salt) for _, answer in clean],
            }
        )

    def set_one_time_codes(self, codes) -> None:
        self._require_open()
        cleaned = []
        seen = set()
        for raw in codes:
            code = str(raw).strip()
            if not code:
                continue
            key = _normalize(code)
            if key in seen:
                raise VerifierError("Every code in the list must be different.")
            seen.add(key)
            cleaned.append(code)
        if not cleaned:
            raise VerifierError("Write at least one one-time code.")
        salt = _new_salt()
        self.vault.set_verifier(
            {
                "type": GATE_CODES,
                "salt": salt,
                "codes": [
                    {"hash": _hash_secret(code, salt), "used": False} for code in cleaned
                ],
            }
        )

    def set_local_code(self, code) -> None:
        self._require_open()
        code = str(code).strip()
        if not code:
            raise VerifierError("Write the local confirm code that lives on your second device.")
        salt = _new_salt()
        self.vault.set_verifier(
            {
                "type": GATE_LOCAL,
                "salt": salt,
                "hash": _hash_secret(code, salt),
            }
        )

    def remove_gate(self) -> None:
        self._require_open()
        self.vault.set_verifier({"type": None})

    # -- outward: the road a code takes, before a code is requested ------

    @staticmethod
    def _site_key(entry: dict) -> str:
        site = str(entry.get("site", "")).strip().lower()
        if site:
            return site
        username = str(entry.get("username", "")).strip().lower()
        return username or "(unnamed)"

    def road_for(self, entry: dict) -> str:
        """The exact road this account's code takes, in plain words."""
        recorded = str(entry.get("code_road", "")).strip()
        if recorded:
            return recorded
        sign_in = str(entry.get("sign_in", "")).strip()
        email = str(entry.get("email", "")).strip()
        if sign_in == "code by email":
            if email:
                return f"the code goes to the email {email}"
            return "the code goes by email — the email is not recorded"
        if sign_in == "code by text":
            return "the code goes by text to the phone on file — no phone is recorded"
        if sign_in in ("Google", "passkey", "app approval"):
            return f"this account signs in by {sign_in} — no emailed or texted code on record"
        return "no road recorded — write down where this site's code goes"

    def code_limit(self, entry: dict) -> int | None:
        """The owner's daily request limit for this site, or None when unset."""
        text = str(entry.get("code_limit", "")).strip()
        if not text:
            return None
        try:
            limit = int(text)
        except ValueError:
            return None
        return limit if limit > 0 else None

    def code_state(self, entry: dict) -> dict:
        """Today's code requests for this site, against the owner's daily limit."""
        key = self._site_key(entry)
        limit = self.code_limit(entry)
        log = self.vault.code_log.get(key) or {}
        count = int(log.get("count", 0)) if log.get("date") == vault.today() else 0
        return {
            "site": key,
            "date": vault.today(),
            "count": count,
            "limit": limit,
            "left": None if limit is None else max(limit - count, 0),
        }

    def preview_code_request(self, entry: dict, date: str | None = None) -> dict:
        """What a code request would cost, BEFORE it is logged: road, count, warning."""
        key = self._site_key(entry)
        limit = self.code_limit(entry)
        day = date or vault.today()
        log = self.vault.code_log.get(key) or {}
        count = int(log.get("count", 0)) if log.get("date") == day else 0
        after = count + 1
        tripped = bool(limit is not None and after > limit)
        road = self.road_for(entry)
        if tripped:
            warning = (
                f"Today {count} code request(s) are already logged for this site and the daily "
                f"limit is {limit} — this request would be number {after} and trip it."
            )
        elif limit is not None:
            warning = (
                f"This would be request {after} of {limit} today for this site — "
                f"{max(limit - after, 0)} left after it."
            )
        else:
            warning = f"This would be request {after} today for this site — no daily limit set."
        return {
            "site": key,
            "date": day,
            "road": road,
            "count": count,
            "after": after,
            "limit": limit,
            "tripped": tripped,
            "warning": warning,
        }

    def record_code_request(self, entry: dict, date: str | None = None) -> dict:
        """Log a code request for this site today, encrypted in the vault."""
        self._require_open()
        preview = self.preview_code_request(entry, date)
        log = self.vault.code_log
        log[preview["site"]] = {"date": preview["date"], "count": preview["after"]}
        self.vault.set_code_log(log)
        return preview
