# pandoc-forge filters

pandoc filters, and the packages of the projects around them, for the [pandoc-forge](https://github.com/pandoc-forge) conda channel, one recipe per package. pandoc itself is built in [pandoc-feedstock](https://github.com/pandoc-forge/pandoc-feedstock).

| Package | Upstream |
|---|---|
| `csv-table` | [ickc/csv-table](https://github.com/ickc/csv-table): CSV as tables |
| `libpandoc` | [ickc/libpandoc](https://github.com/ickc/libpandoc): pandoc as a C library |
| `libpandoc-wasm` | [ickc/libpandoc](https://github.com/ickc/libpandoc): the same, as WebAssembly, in `share/libpandoc/` |
| `list-table` | [pandoc-ext/list-table](https://github.com/pandoc-ext/list-table), as WebAssembly: the port in [ickc/panir-filters](https://github.com/ickc/panir-filters) |
| `panclude` | [ickc/panclude](https://github.com/ickc/panclude): the `include` attribute, a Lua filter. A pre-release, from a commit |
| `pandoc-amsthm` | [ickc/pandoc-amsthm](https://github.com/ickc/pandoc-amsthm) |
| `panir` | [ickc/panir](https://github.com/ickc/panir): pandoc's AST as checked Python types. A pre-release, from a commit |
| `para` | [ickc/parasite](https://github.com/ickc/parasite): the static site generator `para`, on the `libpandoc` package |
| `panflute` | [sergiocorreia/panflute](https://github.com/sergiocorreia/panflute) |
| `pandoc-xref` | [ickc/pandoc-xref](https://github.com/ickc/pandoc-xref) |
| `pantable` | [ickc/pantable](https://github.com/ickc/pantable) |
| `pandadown` | [ickc/pandadown](https://github.com/ickc/pandadown), compiled |
| `pandablack` | [ickc/pandablack](https://github.com/ickc/pandablack), compiled |
| `pandocrs` | [ickc/libpandoc-rs](https://github.com/ickc/libpandoc-rs): the programs `pandocrs` and `wasm-filter`, compiled, on the `libpandoc` package. A pre-release, from a commit |
| `python-libpandoc` | [ickc/libpandoc-python](https://github.com/ickc/libpandoc-python): the Python package `libpandoc`, compiled, on the `libpandoc` package. A pre-release, from a commit |

## Install

From the dev channel, with pandoc-forge's pandoc:

```sh
pixi workspace channel add --prepend https://prefix.dev/pandoc-forge/dev
pixi add pandoc pandoc-amsthm
```

A Lua filter installs to `$CONDA_PREFIX/share/pandoc/filters/`. The environment's activation adds `$CONDA_PREFIX/share/pandoc` to `PANDOC_DATA_DIRS`, which pandoc 3.14 and later search for data files ([jgm/pandoc#12010](https://github.com/jgm/pandoc/pull/12010)), so the filter works by name:

```sh
pandoc -L amsthm.lua ...
```

Older pandoc versions ignore `PANDOC_DATA_DIRS`. With them, give the full path:

```sh
pandoc -L "$CONDA_PREFIX/share/pandoc/filters/amsthm.lua" ...
```

A Lua filter doesn't install an engine. Add `pandoc`, `pandoc-wasm` or both.

A JSON filter such as pantable installs pandoc, and is used as on conda-forge:

```sh
pixi add pantable
pandoc -F pantable ...
```

pandoc-xref and csv-table, compiled, are there for each platform, Windows too. Their packages also have the filter as WebAssembly in `share/pandoc/filters/`, for hosts that run filters in a sandbox.

list-table is WebAssembly alone, for the same hosts. pandoc does not run it: with pandoc itself, use the original, a Lua filter.

Its other dependencies (Python, numpy, pyyaml, ...) come from conda-forge.

## Dependencies

These are the filters' rules. `libpandoc` and `libpandoc-wasm` hold a pandoc of their own, so they pin the `pandoc-api` of that one and run no matrix. `para`, `pandocrs` and `python-libpandoc` link `libpandoc`, and pin that package. For conversions in a directory sandbox, `pandocrs` needs `libpandoc-wasm` too, and `LIBPANDOC_WASM=$CONDA_PREFIX/share/libpandoc/libpandoc.wasm`.

**Version constraints describe interfaces, not quality.** A package constrains pandoc only for something it can't work without. A bug in some pandoc release is never a reason to refuse that pandoc: users should upgrade, but whatever pandoc they have, an environment that installs works at the API level. Its output is pandoc's responsibility. Note such bugs in a recipe comment or upstream's README instead.

The filters support `pandoc-api >=1.23,<1.25`, set in [variants.yaml](variants.yaml). Each engine still requires its own API series. A single filter build can therefore work with both Quarto’s pandoc 3.10 and pandoc 3.15. The range applies to filters tested here. A compiled JSON filter that always writes API 1.24 would fail with a 1.23 reader.

List unversioned `pandoc` in the upstream suite’s test requirements. [scripts/build.py](scripts/build.py) expands that test into three environments for the same artifact, on dev and release builds. Pandoc 3.10 covers Quarto, 3.14 covers the last 1.23 engine and 3.15 covers 1.24. Python filters must preserve the engine’s API version and metadata order on a pass-through document.

For a new API, test each filter on the new engine and the older supported engines before widening the range. Update the matrix and bump build numbers for changed dependencies. Keep a narrower range for any incompatible package and adjust the matrix and lint for that recipe: pandadown writes API 1.24, so it requires `pandoc-api >=1.24,<1.25` and is tested with `pandoc >=3.15`. pandablack neither reads nor writes pandoc's AST and requires none ([scripts/lint-recipes.py](scripts/lint-recipes.py)).

| Kind | Example | Engine dependencies |
|---|---|---|
| Lua filter | pandoc-amsthm | At most a minimum pandoc version, as run constraints on `pandoc` and `pandoc-wasm`, when the filter uses a Lua API function added in that pandoc (upstream's `pandoc-required`; best checked in the filter with `PANDOC_VERSION:must_be_at_least`). A run constraint checks whichever engine is installed, and installs none. |
| JSON filter | pantable | `pandoc`, unversioned. pandoc runs it as a subprocess, which pandoc.wasm can't do. |
| WebAssembly filter | list-table | None: `pandoc-api` alone. A host runs it, with its own pandoc or none. |
| Filter library | panflute | None: `pandoc-api` alone. It reads and writes the AST without pandoc, and a filter built on it brings the engine. |

No recipe here has an upper bound or an exact version on an engine: an exact pin is only for code linking the pandoc library, like pandoc-crossref in pandoc-feedstock. A minimum that only upstream's tests need (reference outputs from a newer pandoc) goes in the test's requirements, never the package's. `pixi run lint` checks these rules, and CI runs it.

Python packages are `noarch: python`, built and tested with `python_min` from `variants.yaml`, which is kept equal to conda-forge's.

## Adding a Lua filter

The upstream repository must be a Quarto extension: `_extensions/<name>/_extension.yml` lists its filters under `contributes.filters`. It declares two more keys, which Quarto ignores:

```yaml
pandoc-required: ">=3.1.1"            # the oldest pandoc whose Lua API the filter needs
pandoc-test: pandoc lua spec/run.lua  # the command that tests it, run from the repository root
```

Add an entry to [`filters.yaml`](filters.yaml), then generate its recipe:

```sh
pixi run gen      # write recipes/ from filters.yaml and the upstream tag
pixi run build    # build and test into output/
```

The generated recipe installs each filter. Its test copies the installed filter over the repository's own copy and runs `pandoc-test` against pandoc-forge's pandoc, so upstream's suite tests the file that ships. Don't edit `recipes/`: CI runs `pixi run check` and fails if a recipe differs from what `pixi run gen` writes.

For a new upstream tag, update `tag` and reset `build` to 0. For a packaging fix, bump `build`.

## Adding a Python filter

Python packages aren't generated: write `recipes/<package>/recipe.yaml` by hand, starting from [`recipes/pantable/recipe.yaml`](recipes/pantable/recipe.yaml). `pixi run check` ignores recipes not listed in `filters.yaml`. Keep to the dependencies above, use the build string `pandoc_forge_${{ build_number }}`, and run upstream's own test suite against the installed package, with `src/` left out of the test files. Prefer the tag archive to the sdist when the sdist leaves out test fixtures.

## Adding a compiled filter

Write `recipes/<package>/recipe.yaml` by hand, starting from [`recipes/pandoc-xref/recipe.yaml`](recipes/pandoc-xref/recipe.yaml), which repackages upstream's release archives. A recipe that isn't `noarch` is built for every platform in [scripts/build.py](scripts/build.py), all on Linux, so its script may only copy files. Only the Linux x86-64 package is tested here: upstream tests its binaries on their own platforms.

For a new release, update the version and every `sha256`, from the release's `SHA256SUMS`.

## Adding a program compiled from source

Write `recipes/<package>/recipe.yaml` by hand, starting from [`recipes/pandadown/recipe.yaml`](recipes/pandadown/recipe.yaml), and say that it is compiled:

```yaml
extra:
  compiled: true
```

It is built and tested natively, on a GitHub runner of each platform ([scripts/build.py](scripts/build.py) names them), so its test has to run on Windows too: a Python script does. Compilers are conda-forge's, with the oldest glibc and macOS in [variants.yaml](variants.yaml). `pixi run build` leaves these recipes out; `pixi run python scripts/build.py pandoc-forge/dev --compiled` builds them for your machine.

What is not released upstream is a pre-release of the version in its source (`0.1.0a1`), built from a commit.

## Adding a WebAssembly filter

One in Rust is built here from its sources, once for every platform (`noarch: generic`): start from [`recipes/list-table/recipe.yaml`](recipes/list-table/recipe.yaml). conda-forge's Rust has no standard library for `wasm32-wasip1`, so the recipe takes Rust's own archive of it, of the same version. Its test runs the filter in wasmer between two pandocs, and compares it with the original where there is one.

## Publishing

Every push to `main` builds (compiled packages, on each platform) what isn't already in the dev channel (`pandoc-forge/dev`, or the repository variable `PREFIX_DEV_CHANNEL`) and uploads it with prefix.dev trusted publishing. Before that, what Linux repackaged for macOS, Windows and ARM is tested on a machine of each. Upstream test code runs in a job with no publishing token.

Releases go to the release channel (`pandoc-forge`, or the repository variable `PREFIX_RELEASE_CHANNEL`) one package at a time, from a tag `<package>-v<version>`, or `<package>-v<version>-<build>` for a build number above 0:

```sh
git tag pandoc-amsthm-v3.1.1 && git push origin pandoc-amsthm-v3.1.1
```

Release a dependency before what needs it (panflute before pantable; `libpandoc` and `libpandoc-wasm` before `para`; `libpandoc` before `pandocrs`; `libpandoc` and `panir` before `python-libpandoc`): the tag's package is built and tested against the release channel's pandoc and packages, and the build fails unless the recipe's version and build number match the tag. A compiled package is built on all five platforms, and nothing is uploaded unless each of them passes. The upload runs in the `release` GitHub environment, which only admits `*-v*` tags, and never overwrites a package.
