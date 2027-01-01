"""Run the tests inside the built packages of one platform, on a machine that is it.

Usage: python scripts/test-built.py CHANNEL PACKAGES PLATFORM
PACKAGES is a folder with a folder for each platform, as in output/. What is in
it is a channel too, as one new package may need another.
"""
import subprocess
import sys
from pathlib import Path

channel, packages, platform = sys.argv[1:]
packages = Path(packages).resolve()
built = sorted((packages / platform).glob("*.conda"))
if not built:
    print("nothing new for", platform)
    sys.exit()
subprocess.run(["rattler-index", "fs", packages], check=True)
for package in built:
    print("==", package.name, flush=True)
    subprocess.run(["rattler-build", "test", "--package-file", package, "-c", packages.as_uri(),
                    "-c", f"https://prefix.dev/{channel}", "-c", "conda-forge"], check=True)
