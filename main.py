#!/usr/bin/env python3
"""Fortune Cookie Funnies for Engineers — make.fun entry.

Writes one fortune cookie message for a software engineer to
/output/entry.txt (or the path the environment requests).

Gate (sealed scorer): /output/entry.txt must be UTF-8 text of 1 to 120
characters, not only white space, a single line. This program enforces
that gate itself and fails loudly if the line ever stops satisfying it.
"""

import hashlib
import os
import stat
import sys

ENTRY = "You will ship on Friday, the tests will pass, and the one line you did not review will page you at dinner."

MAX_CHARS = 120


def candidate_paths():
    """Output locations in priority order.

    ENTRY_OUTPUT wins; else OUTPUT_DIR / MAKEFUN_OUTPUT_DIR + entry.txt;
    else /output/entry.txt.
    """
    paths = []
    entry_output = os.environ.get("ENTRY_OUTPUT")
    if entry_output:
        paths.append(entry_output)
    for var in ("OUTPUT_DIR", "MAKEFUN_OUTPUT_DIR"):
        out_dir = os.environ.get(var)
        if out_dir:
            paths.append(os.path.join(out_dir, "entry.txt"))
    paths.append("/output/entry.txt")
    return paths


def check_line(line):
    """Gate-check the entry line; raise ValueError with a clear reason."""
    if not isinstance(line, str):
        raise ValueError("entry is not text")
    if not (1 <= len(line) <= MAX_CHARS):
        raise ValueError(
            "entry is %d characters, gate needs 1-%d" % (len(line), MAX_CHARS)
        )
    if not line.strip():
        raise ValueError("entry is blank / whitespace only")
    if "\n" in line or "\r" in line:
        raise ValueError("entry must be a single line")
    for ch in line:
        if ord(ch) < 0x20 and ch not in ("\t",):
            raise ValueError("entry contains control character U+%04X" % ord(ch))
    return line


def write_and_verify(path, line):
    """Write the line, then read it back and verify bytes, text and mode."""
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    data = line.encode("utf-8")
    with open(path, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(path, 0o644)
    with open(path, "rb") as handle:
        back_bytes = handle.read()
    if back_bytes != data:
        raise ValueError("read-back bytes differ from entry bytes")
    if b"\n" in back_bytes or b"\r" in back_bytes:
        raise ValueError("read-back bytes contain a line break")
    back_text = back_bytes.decode("utf-8")
    if back_text != line:
        raise ValueError("read-back text differs from entry text")
    check_line(back_text)
    mode = stat.S_IMODE(os.stat(path).st_mode)
    if mode != 0o644:
        raise ValueError("entry.txt mode is %o, expected 0644" % mode)
    return len(line), len(data)


def main():
    line = check_line(ENTRY)
    errors = []
    for path in candidate_paths():
        try:
            chars, nbytes = write_and_verify(path, line)
        except Exception as exc:  # try the next candidate location
            errors.append("%s: %s" % (path, exc))
            continue
        print(
            "wrote %d chars (%d bytes) to %s sha256=%s"
            % (chars, nbytes, path, hashlib.sha256(line.encode("utf-8")).hexdigest())
        )
        return 0
    print("failed to write a verified entry:", file=sys.stderr)
    for error in errors:
        print("  " + error, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
