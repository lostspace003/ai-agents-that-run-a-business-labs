"""Shared code for every Harbor agent."""
import sys

# The cost meter prints "·"; make sure a Windows console can show it.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")
