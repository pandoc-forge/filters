"""One conversion by pandoc in libpandoc, and one by pandadown."""
import libpandoc

for source in ("commonmark", "pfm"):
    html = libpandoc.convert("*hi*", **{"from": source}, to="html")
    assert html.replace("\r\n", "\n") == "<p><em>hi</em></p>\n", (source, html)
