"""Check GitHub on request or verify a downloaded release offline."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import urllib.request
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parent
REPO = "Kuba0517/atlas-learn"
CURRENT = (ROOT / "VERSION").read_text().strip()


def version(text):
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", text):
        raise ValueError("Invalid Atlas version.")
    return tuple(map(int, text.split(".")))


def check():
    url = f"https://api.github.com/repos/{REPO}/releases/latest"
    with urllib.request.urlopen(url, timeout=10) as response:
        tag = json.load(response)["tag_name"]
    if version(tag.removeprefix("v")) > version(CURRENT):
        print(f"Update available. Review https://github.com/{REPO}/releases/tag/{tag}")
    else:
        print(f"Atlas {CURRENT}. No newer stable release found.")


def verify(path):
    command = ["ssh-keygen", "-Y", "verify", "-f", str(ROOT / "release_signers"),
               "-I", "atlas", "-n", "atlas-release", "-s", str(path) + ".sig"]
    with path.open("rb") as package:
        subprocess.run(command, stdin=package, check=True)
        package.seek(0)
        with ZipFile(package) as archive:
            candidate = archive.read("atlas/VERSION").decode("ascii").strip()
    if version(candidate) < version(CURRENT):
        raise ValueError("This package is older than the installed release.")
    if path.name != f"atlas-{candidate}.zip":
        raise ValueError("Filename must match the signed version.")
    print(f"Verified Atlas {candidate}. Installation is a separate manual step.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="contact the public releases endpoint")
    action.add_argument("--verify", type=Path, help="check a local ZIP and its adjacent .sig")
    args = parser.parse_args()
    try:
        if args.check:
            check()
        else:
            verify(args.verify)
    except (OSError, ValueError, KeyError, TypeError, BadZipFile, subprocess.CalledProcessError) as exc:
        sys.exit(f"Release check failed. {exc}")
