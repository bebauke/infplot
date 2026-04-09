from __future__ import annotations

import shutil
import subprocess
import sys
from dataclasses import dataclass


@dataclass
class CheckResult:
    name: str
    ok: bool
    message: str


def _which(executable: str) -> str | None:
    return shutil.which(executable)


def _is_git_link(path: str | None) -> bool:
    if not path:
        return False
    normalized = path.replace("\\", "/").lower()
    return normalized.endswith("/git/usr/bin/link.exe")


def collect_checks() -> list[CheckResult]:
    checks: list[CheckResult] = []

    cl_path = _which("cl")
    checks.append(
        CheckResult(
            name="MSVC compiler",
            ok=cl_path is not None,
            message=cl_path or "cl not found in PATH",
        )
    )

    rc_path = _which("rc")
    checks.append(
        CheckResult(
            name="Windows SDK rc",
            ok=rc_path is not None,
            message=rc_path or "rc not found in PATH",
        )
    )

    link_path = _which("link")
    checks.append(
        CheckResult(
            name="MSVC linker selection",
            ok=(link_path is not None) and (not _is_git_link(link_path)),
            message=link_path or "link not found in PATH",
        )
    )

    cargo_path = _which("cargo")
    checks.append(
        CheckResult(
            name="Rust cargo",
            ok=cargo_path is not None,
            message=cargo_path or "cargo not found in PATH",
        )
    )

    return checks


def summarize(checks: list[CheckResult]) -> int:
    print("infplot doctor")
    print("-" * 40)
    for item in checks:
        status = "OK" if item.ok else "FAIL"
        print(f"[{status}] {item.name}: {item.message}")

    failed = [c for c in checks if not c.ok]
    if failed:
        print("\nNext steps:")
        print("1. Install Microsoft C++ Build Tools with Windows 10/11 SDK.")
        print("2. Start VS Code from Developer PowerShell for VS.")
        print("3. Re-run: infplot-doctor")
        return 1

    print("\nEnvironment looks good for maturin develop.")
    return 0


def main() -> int:
    checks = collect_checks()
    return summarize(checks)


if __name__ == "__main__":
    raise SystemExit(main())
