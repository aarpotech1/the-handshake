# THE HANDSHAKE

**By AARPOTECH 1** — Captain Rick's password manager and verification system, sold as one VIP package.

One line: *The Handshake remembers every door, every key, and which key fits — so a man never stands locked out of his own house.*

## The package
- **The Vault** — every password under one master password, encrypted, on the owner's own device. No cloud, no account, nothing phones home. The master password is never stored; it IS the key.
- **The Verifier** — proves it is the owner before the vault opens, and shows which road each site uses (which email, which phone, which linked account) BEFORE a code is ever requested, with code discipline so a day's limit is never burned by accident.
- **The Health Check** — the stale-key alarm (one tap marks a refused password until it's replaced) and the Account Map: every account drawn on its spoke from the owner's email, exact usernames shown, so near-identical account names can never be confused again.

## Status
ROUGH DRAFT — the design paper is in this repo (`THE-HANDSHAKE-DESIGN.md`), project brief in `PROJECT-BRIEF.md`. Built so far: the Vault (`vault.py`, AES-256-GCM with the master password derived in memory only, never stored, on-device) with its Tkinter window (`face.py`), the Verifier's second gate (`verifier.py` — security question set, one-time code list, or local confirm code, stored hashed inside the encrypted vault), and the counted tests (`tests/`). Sent to FluidMilk as a project 2026-12-29 through the Grok Transfer road. Price is the Captain's to set; updates free forever on the same product (house law).

To run: `pip install -r requirements.txt`, then `python3 face.py`. Tests: `python3 tests/test_vault.py` and `python3 tests/test_verifier.py`.

## House law carried in this repo
Master ON/OFF switch on the face · readable source · FCC NOTICE — RECEIVE-ONLY SOFTWARE in the paperwork (`FCC-NOTICE.txt`) · share-cookie with `COOKIE-CONSENT.txt` (an invitation, never data — vault contents never travel) · every maker thanked in `CREDITS.txt` · written for AI and human learning, to harm neither.

*The Handshake opens only the owner's own doors, with the owner's own keys, on the owner's own word.*
