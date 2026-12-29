#!/usr/bin/env python3
"""Exit 0 when two built sites differ only in their download numbers: python3 only_stats.py old new"""
import pathlib, re, sys


def read(root):
    root = pathlib.Path(root)
    return {str(f.relative_to(root)): re.sub(rb"<!--stats-->.*?<!--/stats-->", b"", f.read_bytes(), flags=re.S)
            for f in root.rglob("*") if f.is_file() and ".git" not in f.relative_to(root).parts}


sys.exit(read(sys.argv[1]) != read(sys.argv[2]))
