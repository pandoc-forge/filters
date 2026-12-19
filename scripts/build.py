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
        for path in recipes.glob("*/recipe.yaml"):
            recipe = yaml.safe_load(path.read_text())
            expand_tests(recipe)
            path.write_text(yaml.safe_dump(recipe, sort_keys=False, width=1000))
        selection = (["--recipe", recipes / args.package] if args.package else
                     ["--recipe-dir", recipes, "--skip-existing", "all"])
        subprocess.run(["rattler-build", "build", *selection,
                        "--variant-config", "variants.yaml",
                        "-c", f"https://prefix.dev/{args.channel}", "-c", "conda-forge",
                        "--output-dir", "output"], check=True)


if __name__ == "__main__":
    main()
