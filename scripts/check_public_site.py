"""Public-site hygiene guard: blocks Microsoft-internal tools, personal IDs, and secrets."""
from __future__ import annotations

from pathlib import Path
import re
import sys

SITE_DIR = Path(__file__).resolve().parents[1] / "site"

# Strict denylist for this public GitHub Pages site.
BANNED_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("personal instance name", re.compile(r"\bsoren\b", re.IGNORECASE)),
    ("personal machine username", re.compile(r"\bbrkrabac\b", re.IGNORECASE)),
    ("internal tool name (Team Pulse)", re.compile(r"team\s*pulse|teampulse", re.IGNORECASE)),
    ("internal ADO org", re.compile(r"\bmsctoproj\b", re.IGNORECASE)),
    ("internal hostnames", re.compile(r"\bspark-1\b|\bdeckbox\b", re.IGNORECASE)),
    ("internal corp domains", re.compile(r"\.corp\.microsoft\.com\b", re.IGNORECASE)),
    ("hardcoded token/secret", re.compile(r"\b(ghp_|gho_|xoxb-|xapp-|sk-[A-Za-z0-9]{20,})", re.IGNORECASE)),
]


def main() -> int:
    failures: list[str] = []
    files = sorted(p for p in SITE_DIR.rglob("*") if p.is_file())
    if not files:
        print("ERROR: site/ directory is empty", file=sys.stderr)
        return 1

    for path in files:
        text = path.read_text(encoding="utf-8", errors="ignore")
        rel = path.relative_to(SITE_DIR.parent)
        for label, pattern in BANNED_PATTERNS:
            for match in pattern.finditer(text):
                failures.append(f"{rel}: matched forbidden {label!r}: {match.group(0)!r}")

    required = [SITE_DIR / "index.html", SITE_DIR / "style.css", SITE_DIR / "setup-for-agents.md"]
    for req in required:
        if not req.is_file():
            failures.append(f"Missing required site file: {req.relative_to(SITE_DIR.parent)}")

    if failures:
        print("PUBLIC SITE AUDIT FAILED:", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return 1

    print(f"Public site audit PASSED ({len(files)} file(s) checked, 0 internal/personal leaks).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
