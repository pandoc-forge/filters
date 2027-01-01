"""Check every recipe follows pandoc-forge's dependency convention.

Version constraints describe interfaces, not quality: a package constrains
pandoc only for something it can't work without, never to avoid a bug in some
pandoc release. So, for each recipe in recipes/:

- it depends on `pandoc-api ${{ pandoc_api }}`, the AST it speaks;
- an engine (`pandoc`, `pandoc-wasm`) in its run requirements is unversioned:
  pandoc-api picks the compatible engines;
- a minimum engine version (`>=` only) goes in the run constraints, for a Lua
  filter that needs a Lua API function added in that pandoc;
- no upper bound or exact version on an engine. Exact pins belong to packages
  that link the pandoc library (pandoc-crossref, in pandoc-feedstock).

NO_AST and NARROWER name the exceptions to the first rule.

Test requirements are exempt. Usage: python scripts/lint-recipes.py
"""

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
ENGINES = {"pandoc", "pandoc-wasm"}
PANDOC_API = "pandoc-api ${{ pandoc_api }}"
# Programs that neither read nor write pandoc's AST.
NO_AST = {"pandablack"}
# Programs that only speak a part of pandoc_api: pandadown writes API 1.24.
NARROWER = {"pandadown": "pandoc-api >=1.24,<1.25"}


def lint(name, recipe):
    api = NARROWER.get(name, PANDOC_API)
    reqs = recipe.get("requirements", {})
    run = reqs.get("run", [])
    constraints = reqs.get("run_constraints", [])
    errors = []
    if name not in NO_AST and api not in run:
        errors.append(f"run requirements lack `{api}`")
    for spec in run:
        name, _, version = spec.partition(" ")
        if name in ENGINES and version:
            errors.append(f"run requirement `{spec}`: an engine is unversioned, pandoc-api constrains it")
        if name == "pandoc-api" and spec != api:
            errors.append(f"run requirement `{spec}`: use `{api}`")
    for spec in constraints:
        name, _, version = spec.partition(" ")
        if name in ENGINES and not re.fullmatch(r">=[0-9][0-9.]*", version):
            errors.append(f"run constraint `{spec}`: only a minimum version (`>=x`) is allowed on an engine")
    # (`pandoc` alone is tested with every engine, `pandoc >=x` with what it admits)
    if name not in NO_AST and not any(spec.split()[0] == "pandoc"
                                      for test in recipe.get("tests", [])
                                      for spec in test.get("requirements", {}).get("run", [])):
        errors.append("declare pandoc in test requirements to run the compatibility matrix")
    return errors


def main():
    variants = yaml.safe_load((ROOT / "variants.yaml").read_text())
    ranges = variants.get("pandoc_api", [])
    if len(ranges) != 1 or not re.fullmatch(r">=\d+\.\d+,<\d+\.\d+", ranges[0]):
        sys.exit("pandoc_api must be one bounded range, e.g. >=1.23,<1.25")
    failed = False
    for path in sorted(ROOT.glob("recipes/*/recipe.yaml")):
        for error in lint(path.parent.name, yaml.safe_load(path.read_text())):
            print(f"{path.relative_to(ROOT)}: {error}")
            failed = True
    if failed:
        sys.exit("see the dependency convention in README.md")


if __name__ == "__main__":
    main()
