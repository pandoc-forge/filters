// The installed module converts, loaded by the release's own Node host.
import assert from "node:assert/strict";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { load } from "./upstream/wasm/node.mjs";

const share = join(process.env.PREFIX, "share", "libpandoc");
using pandoc = await load(join(share, "libpandoc.wasm"));
assert.equal(pandoc.convert({ from: "markdown", to: "html" }, "*hi*"), "<p><em>hi</em></p>\n");
assert.deepEqual(pandoc.read("x")["pandoc-api-version"].slice(0, 2), [1, 24]);

// (loads only in Pyodide: that it parses and exports its loader)
const pyodide = await import(pathToFileURL(join(share, "libpandoc-pyodide.mjs")));
assert.equal(typeof pyodide.loadForPyodide, "function");
console.log("ok");
