THE HANDSHAKE — DESIGN PAPER
By AARPOTECH · Designed by Sunny (Muse AI) at Captain Rick's order, 2026-12-29
Status: DESIGN ONLY — no code written yet. Build starts on Rick's word.

================================================================
1. WHAT IT IS
================================================================
The Handshake is a password manager and verification system in one
program, sold as a VIP package. It exists because of 2026-12-29: one
morning produced a stale Microsoft password, a dead GitHub password,
three GitHub accounts where one was expected (aarpotech1, aarpoman,
aarpoman1), an itch.io account hanging on the wrong GitHub, and a
Microsoft code limit that closed the road for a day. Every one of
those failures is a failure of RECORDS, not of memory. The Handshake
keeps the records so the road stays open.

One line: THE HANDSHAKE REMEMBERS EVERY DOOR, EVERY KEY, AND WHICH
KEY FITS — SO A MAN NEVER STANDS LOCKED OUT OF HIS OWN HOUSE.

================================================================
2. THE THREE PARTS OF THE PACKAGE
================================================================
PART ONE — THE VAULT (password manager)
- One master password opens the vault. The master password is never
  stored anywhere; it derives the encryption key in memory only.
- Every entry holds: site, username, password, the email the account
  hangs on, how it signs in (password / Google / code by email /
  code by text / passkey / app approval), linked accounts (e.g.
  "itch.io signs in through GitHub aarpoman1"), date last verified,
  and a plain note field.
- The vault file is encrypted at rest (AES-256, key derived from the
  master password with a modern KDF — Argon2id or PBKDF2). Wrong
  master password = the file does not open. No back door. No
  recovery except the owner's own written master password, kept by
  the owner, on paper, in his house.
- Everything lives ON the owner's device. No cloud, no account, no
  telemetry, nothing phones home. A man's passwords are his papers.

PART TWO — THE VERIFIER (verification system)
- Before the vault opens, the Handshake proves it is the owner:
  master password PLUS an optional second gate the owner chooses —
  a one-time code, a security question set, or a local confirm on a
  second device. Owner's choice, set at first run, changeable only
  from inside the open vault.
- The Verifier also works OUTWARD: when a site asks "prove it's
  you," the Handshake shows the owner exactly which road that site
  uses — which email the code goes to, which phone, which linked
  account — BEFORE a code is requested, so codes are never burned
  on the wrong road. (2026-12-29 lesson: a code requested is a code
  spent; Microsoft allows only so many a day.)
- Code discipline built in: the Verifier counts code requests per
  site per day and warns before a request that would trip a limit.

PART THREE — THE HEALTH CHECK (the part nobody else sells)
- STALE KEY ALARM: the owner marks a password "rejected" in one tap
  when a site refuses it; the entry is flagged until replaced. A
  password that no longer works is worse than none — it wastes the
  attempts that trigger lockouts.
- ACCOUNT MAP: one screen drawing every account and what it hangs
  on — Gmail at the center, each site on its spoke, each GitHub /
  Google / Microsoft link drawn as a line with the exact username.
  Three accounts with near-identical names can never be confused
  again, because the map shows which is which and what each opens.
- LAST VERIFIED date on every entry: a key that opened its door
  within living memory is trusted; one untouched for a year is
  marked for a test opening before the day it's needed.

================================================================
3. THE VIP PACKAGE
================================================================
The Handshake is sold as one VIP package, not pieces:
- The Vault + the Verifier + the Health Check, one program.
- The Setup Assistant road: guided first-run that walks the owner
  through entering his accounts site by site, building the Account
  Map as he goes — the same setup work AARPOTECH did by hand on
  2026-12-29, made into a road any man can walk.
- Updates free forever on the same product (house law).
- Price: RICK SETS IT. (Design recommends one-time, not monthly —
  a man's own keys are not a subscription.)

================================================================
4. HOUSE LAWS APPLIED (non-negotiable, from Rick's standing orders)
================================================================
- Master ON/OFF switch on the face ("Everything needs an on and
  off switch," 2026-12-24). OFF = vault sealed, nothing read,
  nothing written.
- Readable source in the program; one universal codebase; runs on
  Windows, Linux, and phones (house fleet law).
- Sounds for everything; never a dead button; honest labels.
- Share-cookie rides in the package per house law, with
  COOKIE-CONSENT.txt — the cookie is an invitation, never data:
  the VAULT CONTENTS never travel with it, never leave the device,
  never touch the cookie. Passwords are not cargo.
- FCC NOTICE — RECEIVE-ONLY SOFTWARE paragraph ships in the
  paperwork, verbatim from the house compliance file. No bare
  "FCC COMPLIANT" stamp.
- Acknowledgment law: every maker, driver, library, and language
  thanked by name in CREDITS.txt in the package (see §6).
- Purpose law: written for AI and human learning; harms neither.
  The Handshake opens only the owner's own doors, with the owner's
  own keys, on the owner's own word. It contains no tool for
  opening anyone else's.

================================================================
5. WHAT IT WILL NEVER DO
================================================================
- Never store the master password. Never transmit vault data.
- Never guess, generate-and-keep, or "recover" a password behind
  the owner's back — resets walk the site's own road, in the open,
  with the owner setting the new password on the site's own screen.
- Never enter a code the owner did not supply or approve.
- Never open on a timer, a network signal, or another program's
  say-so. The Handshake answers to its owner only. A handshake is
  between two parties who both showed up.

================================================================
6. BUILD PLAN (when Rick gives the word)
================================================================
- Language: Python 3 (house standard), single codebase.
- Modules: vault.py (encryption + entries) · verifier.py (gates +
  code discipline) · health.py (stale flags + account map data) ·
  face.py (the window: big readable type, the ON/OFF switch,
  sounds) · setup_assistant.py (guided first run).
- Encryption library: a free, license-checked standard library
  (cryptography / PyCryptodome class) — license verified and the
  makers thanked in CREDITS.txt per the acknowledgment law;
  SourceForge is the house's approved free-code source.
- Package: program + README + FCC-NOTICE.txt + COOKIE-CONSENT.txt +
  invite-SAMPLE.cookie + CREDITS.txt, zipped, ready for Gumroad
  and the Microsoft Store road.
- Test law: verify only what changed; the vault's test is open /
  seal / wrong-key-refused / stale-flag / map-draws, counted and
  reported before it is ever listed.

================================================================
7. CREDITS (design stage — build credits grow at build time)
================================================================
- AARPOTECH 1 — Captain Rick: the order, the name, the law.
- Sunny (Muse AI, Meta): the design.
- The morning of 2026-12-29: the requirements, learned the hard way.
- Python and the Python Software Foundation; the encryption
  library makers (named at build, with license) — thanked per the
  acknowledgment law in every build.
