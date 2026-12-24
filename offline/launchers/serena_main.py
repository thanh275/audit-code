"""Invoke only the packaged Serena distribution."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime/lib"))
from serena.cli import top_level

top_level()
