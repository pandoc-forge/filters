"""Build each filter once and run its packaged tests with each supported engine."""
import argparse
import copy
import shutil
import subprocess
import tempfile
from pathlib import Path

import yaml

# Quarto's pin, the last 1.23 engine, and the first 1.24 engine.
ENGINES = ("3.10", "3.14", "3.15")
# A recipe that isn't noarch repackages upstream's binaries: all of its
# platforms are built here, on Linux, and tested where the package can run.
PLATFORMS = ("linux-64", "linux-aarch64", "osx-64", "osx-arm64", "win-64")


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
    parser.add_argument("channel")
    parser.add_argument("--package", help="Build one release tag, even if already published")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        recipes = Path(tmp) / "recipes"
        shutil.copytree("recipes", recipes)
        runs = []
        for path in sorted(recipes.glob("*/recipe.yaml")):
            recipe = yaml.safe_load(path.read_text())
            expand_tests(recipe)
            path.write_text(yaml.safe_dump(recipe, sort_keys=False, width=1000))
            if args.package in (None, path.parent.name):
                noarch = "noarch" in recipe["build"]
                runs.append((noarch, path))
        common = ["--variant-config", "variants.yaml",
                  "-c", f"https://prefix.dev/{args.channel}", "-c", "conda-forge",
                  "--output-dir", "output"]
        if not args.package:
            common += ["--skip-existing", "all"]
        # in one run: panflute is built before pantable, which needs it
        together = [part for noarch, path in runs if noarch for part in ("--recipe", path)]
        if together:
            subprocess.run(["rattler-build", "build", *together, *common], check=True)
        for noarch, path in runs:
            for platform in () if noarch else PLATFORMS:
                subprocess.run(["rattler-build", "build", "--recipe", path, *common,
                                "--target-platform", platform, "--test", "native"], check=True)


if __name__ == "__main__":
    main()
