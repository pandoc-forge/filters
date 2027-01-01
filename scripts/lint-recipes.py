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

Packages that are not filters are named here:

- one that holds pandoc itself pins the API of the pandoc inside,
  `pandoc-api ${{ api_version }}.*`;
- a program that has pandoc from one of those leaves pandoc-api to it;
- a program that has nothing to do with the AST asks for none.

None of these runs the compatibility matrix.

Test requirements are exempt. Usage: python scripts/lint-recipes.py
"""

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
ENGINES = {"pandoc", "pandoc-wasm"}
PANDOC_API = "pandoc-api ${{ pandoc_api }}"
# packages that hold pandoc itself, and programs linked to one of them
HOLDS_PANDOC = {"libpandoc", "libpandoc-wasm"}
LINKS_PANDOC = {"para", "pandocrs", "python-libpandoc"}
# programs that neither read nor write pandoc's AST
NO_AST = {"pandablack"}
# programs that only speak a part of pandoc_api: pandadown writes API 1.24
NARROWER = {"pandadown": "pandoc-api >=1.24,<1.25"}


def specs(entries):
    """The requirements, those behind an `if:` too."""
    for entry in entries if isinstance(entries, list) else [entries]:
        if isinstance(entry, dict):
            yield from specs(entry.get("then", []))
            yield from specs(entry.get("else", []))
        else:
            yield entry


def lint(package, recipe):
    api = NARROWER.get(package, PANDOC_API)
    if package in HOLDS_PANDOC:
        api = "pandoc-api ${{ api_version }}.*"
    reqs = recipe.get("requirements", {})
    run = list(specs(reqs.get("run", [])))
    constraints = list(specs(reqs.get("run_constraints", [])))
    errors = []
    if package not in LINKS_PANDOC | NO_AST and api not in run:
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
    if package in HOLDS_PANDOC | LINKS_PANDOC | NO_AST:
        return errors
    # (`pandoc` alone is tested with every engine, `pandoc >=x` with what it admits)
    if not any(spec.split()[0] == "pandoc"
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
