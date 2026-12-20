#!/usr/bin/env python3
"""Export a reviewed public source snapshot from a local release tag."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"v\d+\.\d+\.\d+", args.tag):
        parser.error("Select an explicit release tag")
    try:
        metadata = json.loads(subprocess.check_output([
            "git", "-C", str(ROOT), "show", f"{args.tag}:public-release.json"
        ], stderr=subprocess.DEVNULL))
        if not metadata.get("public_snapshot") or metadata["version"] != args.tag[1:] or metadata.get("license") != "MIT":
            raise ValueError("Release is not prepared for public snapshot distribution")
        payload = subprocess.check_output(["git", "-C", str(ROOT), "archive", "--format=tar.gz",
                                           f"--prefix=project-workspace-{args.tag}/", args.tag])
        output = args.output.resolve()
        output.mkdir(parents=True, exist_ok=True)
        archive = output / f"project-workspace-{args.tag}.tar.gz"
        checksum = output / f"{archive.name}.sha256"
        if archive.exists() or checksum.exists():
            raise ValueError("Release archive or checksum already exists")
        with archive.open("xb") as stream:
            stream.write(payload)
        with checksum.open("x", encoding="utf-8") as stream:
            stream.write(f"{hashlib.sha256(payload).hexdigest()}  {archive.name}\n")
        print(json.dumps({"archive": str(archive), "checksum": str(checksum)}))
        return 0
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        print(str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
