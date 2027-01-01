"""pandadown converts a small document: to HTML, and to pandoc's AST."""
import json
import subprocess

SOURCE = b"# Hi {#top}\n\nSome *text* and a footnote.[^a]\n\n- [x] done\n\n[^a]: Here.\n"


def run(*command, stdin=SOURCE):
    return subprocess.run(command, input=stdin, capture_output=True, check=True).stdout


html = run("pandadown", "-f", "commonmark", "-t", "html", stdin=b"# Hi\n\nSome *text*.\n")
assert html.replace(b"\r\n", b"\n") == b"<h1>Hi</h1>\n<p>Some <em>text</em>.</p>\n", html

ours = run("pandadown", "-f", "commonmark_x", "-t", "json")
theirs = run("pandoc", "-f", "commonmark_x", "-t", "json")
# pandoc reads pandadown's AST, and it is the AST pandoc gives itself
assert json.loads(run("pandoc", "-f", "json", "-t", "json", stdin=ours)) == json.loads(theirs), ours
