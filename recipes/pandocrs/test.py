"""pandocrs converts a document by pandoc in libpandoc, and one by pandadown."""
import subprocess


def run(*command):
    out = subprocess.run(command, input=b"*hi*", capture_output=True, check=True).stdout
    return out.replace(b"\r\n", b"\n")


assert run("pandocrs", "-f", "commonmark", "-t", "html") == b"<p><em>hi</em></p>\n"
# pfm is pandadown's alone
assert run("pandocrs", "-f", "pfm", "-t", "html") == b"<p><em>hi</em></p>\n"
