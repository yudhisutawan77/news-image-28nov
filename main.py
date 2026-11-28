#!/usr/bin/env python3
"""main.py -- entrypoint for the news-image-20261128 entry.

Copies the pre-rendered front page (entry.png, drawn by draw.py from
pure-Python stdlib code) to the grader's output path.

Output resolution, in order:
  1. $ENTRY_OUT            -- file path, or a directory (entry.png inside)
  2. $MAKEFUN_OUTPUT_DIR   -- directory (entry.png inside)
  3. /output/entry.png     -- the grader's writable directory
  4. ./entry.png           -- current working directory, last resort
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")


def resolve_output():
    entry_out = os.environ.get("ENTRY_OUT", "").strip()
    if entry_out:
        if os.path.isdir(entry_out) or entry_out.endswith(os.sep):
            return os.path.join(entry_out, "entry.png")
        return entry_out
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip()
    if out_dir:
        return os.path.join(out_dir, "entry.png")
    return "/output/entry.png"


def main():
    target = resolve_output()
    parent = os.path.dirname(target)
    if parent:
        os.makedirs(parent, exist_ok=True)
    shutil.copyfile(SOURCE, target)
    size = os.path.getsize(target)
    print("wrote", target, size, "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
