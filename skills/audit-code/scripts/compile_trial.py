"""Compile one reviewed batch of Python files without importing any target module."""

import json
import sys
import warnings
from pathlib import Path

if __name__ == "__main__":
    warnings.simplefilter("ignore")
    for i, relative in enumerate(json.load(sys.stdin)):
        try:
            compile(Path(relative).read_bytes(), relative, "exec")
        except (SyntaxError, ValueError, OverflowError) as error:
            result = ["FAIL", "Compile error line " + str(getattr(error, "lineno", 0) or 0)]
        except (OSError, MemoryError, RecursionError):
            result = ["BLOCKED", "Compile capacity or file unavailable"]
        else:
            result = ["PASS", "Syntax compiled"]
        print(json.dumps([i, *result]))
