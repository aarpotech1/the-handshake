"""THE HANDSHAKE — package the VIP build.

Produces dist/TheHandshake.zip ready for the Gumroad and Microsoft Store road:
the program files, README, FCC-NOTICE.txt verbatim, COOKIE-CONSENT.txt,
invite-SAMPLE.cookie, CREDITS.txt, and the counted test report.

The vault's own file (handshake.vault) is never packaged — a man's passwords
stay on his own device.

Run:  python3 build_package.py
"""

from __future__ import annotations

import io
import os
import sys
import unittest
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")
PACKAGE_NAME = "TheHandshake"

PROGRAM_FILES = [
    "face.py",
    "vault.py",
    "verifier.py",
    "health.py",
    "requirements.txt",
]

PAPERWORK_FILES = [
    "README.md",
    "FCC-NOTICE.txt",
    "COOKIE-CONSENT.txt",
    "invite-SAMPLE.cookie",
    "CREDITS.txt",
]


def run_tests() -> tuple[str, bool]:
    """Run every counted test suite and return the printed report."""
    tests_dir = os.path.join(ROOT, "tests")
    loader = unittest.TestLoader()
    suite = loader.discover(tests_dir, pattern="test_*.py", top_level_dir=tests_dir)
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    total = result.testsRun
    failed = len(result.failures)
    errors = len(result.errors)
    passed = total - failed - errors
    lines = [
        "THE HANDSHAKE — COUNTED TEST REPORT",
        "Per the test law: verify what changed, count it, report it before listing.",
        "",
        stream.getvalue(),
        f"TESTS: {total} run, {passed} passed, {failed} failed, {errors} errors.",
        "RESULT: " + ("PASS" if result.wasSuccessful() else "FAIL"),
    ]
    return "\n".join(lines), result.wasSuccessful()


def build_package(test_report: str) -> str:
    os.makedirs(DIST, exist_ok=True)
    target = os.path.join(DIST, PACKAGE_NAME + ".zip")
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for name in PROGRAM_FILES + PAPERWORK_FILES:
            source = os.path.join(ROOT, name)
            if not os.path.isfile(source):
                raise FileNotFoundError(f"Package file missing: {name}")
            bundle.write(source, arcname=f"{PACKAGE_NAME}/{name}")
        bundle.writestr(f"{PACKAGE_NAME}/tests-report.txt", test_report)
    return target


def main() -> int:
    report, passed = run_tests()
    print(report)
    target = build_package(report)
    print(f"\nPackage written: {target}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
