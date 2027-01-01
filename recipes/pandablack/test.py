"""pandablack formats an untidy document, and then leaves it as it is."""
import pathlib
import subprocess

UNTIDY = b"Title\n=====\n\n\n\n*   one\n*   two\n\nSome   __strong__ text.   \n"
TIDY = b"# Title\n\n- one\n- two\n\nSome **strong** text.\n"


def run(*command, stdin=None):
    return subprocess.run(command, input=stdin, capture_output=True, check=True).stdout


assert run("pandablack", "-", stdin=UNTIDY) == TIDY, run("pandablack", "-", stdin=UNTIDY)
assert run("pandablack", "-", stdin=TIDY) == TIDY

# and a file, in place
note = pathlib.Path("note.md")
note.write_bytes(UNTIDY)
run("pandablack", "--no-cache", "note.md")
assert note.read_bytes() == TIDY, note.read_bytes()
run("pandablack", "--no-cache", "--check", "note.md")

# a reference link within a filled line (an internal error in 0.1.0a1)
pathlib.Path(".panblack.yaml").write_text("- paths: [.]\n  pandoc: {from: pfm, wrap: auto}\n")
note.write_bytes(b"one two [x] three\n\n[x]: /u\n")
run("pandablack", "--no-cache", "note.md")
