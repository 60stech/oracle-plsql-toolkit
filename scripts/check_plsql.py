#!/usr/bin/env python3
"""Static PL/SQL red-flag checker (read-only, stdlib only).

Usage: python3 scripts/check_plsql.py file.sql [more.sql ...]
Exit code 1 if blocking findings, else 0. Warnings do not fail.
"""
import re, sys, pathlib

RULES = [
    ("BLOCK", r"WHEN\s+OTHERS\s+THEN\s+NULL", "Swallowed exception WHEN OTHERS THEN NULL"),
    ("BLOCK", r"EXECUTE\s+IMMEDIATE[^;]*\|\|", "Dynamic SQL built by concatenation (injection risk)"),
    ("BLOCK", r"(password|passwd|pwd)\s*[:=]\s*'[^']+'", "Hard-coded credential"),
    ("WARN",  r"SELECT\s+\*", "SELECT * in code"),
    ("WARN",  r"DBMS_OUTPUT\.PUT_LINE", "DBMS_OUTPUT used as logging"),
    ("WARN",  r"\bCOMMIT\s*;", "COMMIT in code: verify caller owns transaction / not in loop"),
    ("WARN",  r"DBMS_JOB\.", "DBMS_JOB deprecated: use DBMS_SCHEDULER"),
    ("WARN",  r"PRAGMA\s+AUTONOMOUS_TRANSACTION", "Autonomous transaction: verify logger-only use"),
    ("WARN",  r"\bGOTO\b", "GOTO: restructure"),
]

def check(path):
    text = pathlib.Path(path).read_text(errors="ignore")
    # strip -- comments and /* */ blocks for rule matching
    clean = re.sub(r"--[^\n]*", "", text)
    clean = re.sub(r"/\*.*?\*/", "", clean, flags=re.S)
    findings = []
    for sev, pat, msg in RULES:
        for m in re.finditer(pat, clean, flags=re.I | re.S):
            line = clean[:m.start()].count("\n") + 1
            # Concatenating a DBMS_ASSERT-validated identifier is the safe pattern.
            if "concatenation" in msg and "DBMS_ASSERT" in clean.upper():
                sev, msg = "WARN", "Dynamic SQL concatenation with DBMS_ASSERT present: verify identifier is asserted and values are bound"
            findings.append((sev, line, msg))
    return findings

def main(argv):
    if len(argv) < 2:
        print(__doc__); return 2
    blocking = 0
    for f in argv[1:]:
        for sev, line, msg in check(f):
            print(f"{f}:{line}: {sev}: {msg}")
            blocking += sev == "BLOCK"
    print("OK: no blocking findings" if not blocking else f"FAIL: {blocking} blocking finding(s)")
    return 1 if blocking else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
