"""Suggest how to get GCC 16+ on this machine. Look only, never install."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess

MINIMUM = 16


def query(*command):
    """Output of a read-only lookup, or nothing if it fails."""
    try:
        result = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=20,
                                stdin=subprocess.DEVNULL, env=dict(os.environ, LC_ALL="C"))
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout if result.returncode == 0 else ""


def gcc_major(driver):
    """Major version of a real GCC driver. Clang also defines __GNUC__, so rule it out."""
    macros = query(driver, "-dM", "-E", "-x", "c++", os.devnull)
    found = re.search(r"^#define __GNUC__ (\d+)$", macros, re.M)
    return int(found[1]) if found and "__clang__" not in macros else 0


def installed():
    for name in ("g++-16", "g++-17", "g++-18", "g++"):
        driver = shutil.which(name)
        if driver and gcc_major(driver) >= MINIMUM:
            return driver
    return None


def packaged():
    """(package manager, version, install command, driver) when one offers GCC 16+."""
    if shutil.which("brew"):
        try:
            version = json.loads(query("brew", "info", "--json=v2", "gcc"))["formulae"][0]["versions"]["stable"]
            major = int(version.split(".")[0])
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            major = 0
        if major >= MINIMUM:
            return "Homebrew", version, "brew install gcc", f"g++-{major}"
    if shutil.which("apt-cache"):
        found = re.search(r"^\s*Candidate: (\d\S*)", query("apt-cache", "policy", "g++-16"), re.M)
        if found:
            return "apt", found[1], "sudo apt install g++-16", "g++-16"
    return None


def suggestion():
    if os.name == "nt":
        return "Setup: this checker needs macOS or Linux. On Windows, run it in WSL and set up GCC 16+ there."
    if driver := installed():
        return f"Setup: GCC {gcc_major(driver)} is already installed. Rerun with --cxx {driver}"
    if package := packaged():
        manager, version, command, driver = package
        return (f"Setup: {manager} offers GCC {version}. Ask the user before installing it.\n"
                f"  {command}\n"
                f"Then rerun with --cxx {driver}. It installs beside the default compiler.")
    return ("Setup: found no GCC 16+ package here. Ask the user whether to build one "
            "(https://gcc.gnu.org/install/) or run the checker in a Linux container that has it.")
