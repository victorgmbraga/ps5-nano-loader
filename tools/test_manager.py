#!/usr/bin/env python3
"""Compile and run host unit tests for PS5 Nano Loader Manager C modules."""

import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    sources = [
        os.path.join(ROOT, "tools", "test_manager.c"),
        os.path.join(ROOT, "manager", "sha256.c"),
        os.path.join(ROOT, "manager", "manifest_parse.c"),
        os.path.join(ROOT, "manager", "installed_scan.c"),
        os.path.join(ROOT, "manager", "dns_fallback.c"),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        bin_path = os.path.join(tmp, "test_manager")
        cmd = [
            "cc",
            "-O2",
            "-Wall",
            "-Wextra",
            "-Werror",
            f"-I{os.path.join(ROOT, 'manager')}",
            *sources,
            "-o",
            bin_path,
        ]
        subprocess.run(cmd, check=True)
        subprocess.run([bin_path, tmp], check=True)

    print("Manager checks passed: SHA-256, manifest security, request parsers, scan/update planner and DNS fallback.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
