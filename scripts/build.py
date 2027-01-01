"""Build each package once and run its packaged tests with each supported engine.

A recipe that says `extra: compiled: true` is compiled from source: it is built
natively, once on a machine of each platform (--compiled). The others are built
together on Linux.
"""
import argparse
import copy
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import yaml

# Quarto's pin, the last 1.23 engine, and the first 1.24 engine.
ENGINES = ("3.10", "3.14", "3.15")
# The platforms, and the GitHub runner that is each one.
RUNNERS = {"linux-64": "ubuntu-24.04", "linux-aarch64": "ubuntu-24.04-arm",
           "osx-64": "macos-15-intel", "osx-arm64": "macos-15", "win-64": "windows-2022"}
# A recipe that is neither noarch nor compiled repackages upstream's binaries:
# all of its platforms are built on Linux, and tested where the package can run.
PLATFORMS = tuple(RUNNERS)


def is_compiled(recipe):
    return recipe.get("extra", {}).get("compiled", False)


def plan(package):
    """The workflow's outputs: which machines build the compiled recipes, or a release tag's package."""
    compiled = True
    if package:
        path = Path("recipes") / package / "recipe.yaml"
        if not path.is_file():
            raise SystemExit(f"No recipe for {package}")
        compiled = is_compiled(yaml.safe_load(path.read_text(encoding="utf-8")))
    machines = [{"platform": platform, "runner": runner} for platform, runner in RUNNERS.items()
                if compiled or platform == "linux-64"]
    print(f"compiled={str(compiled).lower()}")
    print(f"matrix={json.dumps(machines)}")


def expand_tests(recipe):
    tests = []
    for test in recipe["tests"]:
        run = test.get("requirements", {}).get("run", [])
        if "pandoc" not in run:
            tests.append(test)
            continue
        for version in ENGINES:
            case = copy.deepcopy(test)
            case["requirements"]["run"][run.index("pandoc")] = f"pandoc =={version}"
            tests.append(case)
    recipe["tests"] = tests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("channel", nargs="?")
    parser.add_argument("--package", help="Build one release tag, even if already published")
    parser.add_argument("--compiled", action="store_true",
                        help="Build the compiled recipes, for this machine, instead of the others")
    parser.add_argument("--local", type=Path,
                        help="A folder of packages just built, as in output/, to take before the channel's")
    parser.add_argument("--plan", action="store_true",
                        help="Print the machines that build --package, or the compiled recipes")
    args = parser.parse_args()
    if args.plan:
        return plan(args.package)
    if not args.channel:
        parser.error("the following arguments are required: channel")
    with tempfile.TemporaryDirectory() as tmp:
        recipes = Path(tmp) / "recipes"
        shutil.copytree("recipes", recipes)
        runs = []
        for path in sorted(recipes.glob("*/recipe.yaml")):
            recipe = yaml.safe_load(path.read_text(encoding="utf-8"))
            expand_tests(recipe)
            path.write_text(yaml.safe_dump(recipe, sort_keys=False, width=1000), encoding="utf-8")
            compiled = is_compiled(recipe)
            if path.parent.name == args.package if args.package else compiled == args.compiled:
                # where it is built: one run for all platforms, or one each
                together = compiled or "noarch" in recipe["build"]
                runs.append((together, path))
        local = []
        # a compiled package may need one that no channel has yet
        if args.local and any(args.local.glob("*/*.conda")):
            subprocess.run(["rattler-index", "fs", args.local], check=True)
            local = ["-c", args.local.resolve().as_uri()]
        common = ["--variant-config", "variants.yaml", *local,
                  "-c", f"https://prefix.dev/{args.channel}", "-c", "conda-forge",
                  "--output-dir", "output"]
        if not args.package:
            common += ["--skip-existing", "all"]
        # in one run: panflute is built before pantable, which needs it
        together = [part for one, path in runs if one for part in ("--recipe", path)]
        if together:
            subprocess.run(["rattler-build", "build", *together, *common], check=True)
        for one, path in runs:
            for platform in () if one else PLATFORMS:
                subprocess.run(["rattler-build", "build", "--recipe", path, *common,
                                "--target-platform", platform, "--test", "native"], check=True)


if __name__ == "__main__":
    main()
